"""Pruebas de humo de Auditor AC. Uso: python3 tests.py index.html"""
import sys, pathlib
from playwright.sync_api import sync_playwright
f = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'index.html').resolve()
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for W, H in [(390, 844), (1280, 900)]:
        pg = b.new_page(viewport={'width': W, 'height': H})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.goto(f.as_uri() + '#demo')
        pg.click('#btnRead'); pg.wait_for_timeout(400)
        assert '6,8 kg' in pg.input_value('[data-k=peso]'), pg.input_value('[data-k=peso]')
        assert pg.input_value('[data-k=matricula]') == '123456'
        assert 'Leche' in pg.inner_text('#ficha')
        pg.screenshot(path=f'/tmp/caso_{W}.png', full_page=True)
        pg.click('.tab[data-v=dict]'); pg.click('.seal button[data-v=PAR]'); pg.wait_for_timeout(200)
        d = pg.input_value('#dText')
        assert 'AUTORIZA CON CONDICIONES' in d and 'Ley 27.305' in d and 'Ley 27.611' in d, d
        for bad in ['undefined', 'NaN', '[object']: assert bad not in d, bad
        # plantillas (v0.6): se elige sola por el caso de leche y suma puntos de control
        assert '✓ Leche medicamentosa' in pg.inner_text('#tplChips'), pg.inner_text('#tplChips')
        assert 'Pendiente de verificar:' in d, d
        pg.check('#tplChk [data-ti="0"]'); pg.wait_for_timeout(150)
        d = pg.input_value('#dText'); assert 'Verificado: Indicación fundada' in d, d
        pg.click('#tplMore summary'); pg.click('#tplChips [data-tpl=judicial]'); pg.wait_for_timeout(150)
        d = pg.input_value('#dText'); assert 'Declaración jurada del médico tratante' in d and 'Res. MS 4912/2024' in d, d
        assert 'Elegida por vos' in pg.inner_text('#tplAuto')
        for bad in ['undefined', 'NaN', '[object']: assert bad not in d, bad
        pg.click('#tplMore summary'); pg.click('#tplChips [data-tpl=leche]'); pg.wait_for_timeout(150)
        bb = pg.locator('#tplChips button').first.bounding_box(); assert bb['height'] >= 44, bb
        pg.screenshot(path=f'/tmp/dict_{W}.png', full_page=True)
        pg.click('.tab[data-v=mail]'); pg.wait_for_timeout(200)
        body = pg.inner_text('#mBody'); assert 'Resultado: AUTORIZO CON CONDICIONES' in body
        assert 'Ajustes' in pg.inner_text('#wTo')
        pg.screenshot(path=f'/tmp/mail_{W}.png', full_page=True)
        pg.click('.tab[data-v=lib]'); pg.click('#libSeg [data-l=nn]'); pg.fill('#nnq', 'desfibrilador'); pg.wait_for_timeout(200)
        assert 'DESFIBRILADOR' in pg.inner_text('#nnr') and '07.01.15' in pg.inner_text('#nnr'), pg.inner_text('#nnr')[:300]
        pg.screenshot(path=f'/tmp/lib_{W}.png', full_page=True)
        pg.click('#libSeg [data-l=curso]'); assert 'Donabedian' in pg.inner_text('#libBody') and 'PICO' in pg.inner_text('#libBody')
        # sugerencia con evidencia (sin red: usa la bibliografía local)
        pg.click('.tab[data-v=dict]'); pg.click('#btnEvid'); pg.wait_for_selector('#evBox .ref', timeout=15000)
        ev = pg.inner_text('#evBox'); assert '38374567' in ev and 'extensamente hidrolizada' in ev, ev[:300]
        pg.click('#btnEvUse'); assert 'pubmed.ncbi.nlm.nih.gov/38706757' in pg.input_value('#cEvid')
        # velocidad
        pg.click('#btnHear'); pg.click('#rateSeg [data-r="1.5"]'); assert pg.get_attribute('#rateSeg [data-r="1.5"]','aria-pressed')=='true'; pg.keyboard.press('Escape')
        assert pg.is_visible('#brandImg') and pg.eval_on_selector('#brandImg','e=>e.naturalWidth')>0
        # v0.8: bibliografia de hormona de crecimiento (caso inventado) y no mezclarla con analogos de GnRH
        pg.click('.tab[data-v=caso]'); pg.click('#btnNew'); pg.fill('#txt', 'Paciente: Caso Prueba, 9 años, peso 22 kg. Afiliado N° 99999999/01.\nDx: déficit de hormona de crecimiento.\nSe solicita somatropina por 6 meses.\nDr. Ejemplo MN 111111.')
        pg.click('#btnRead'); pg.wait_for_timeout(400); pg.click('.tab[data-v=dict]'); pg.click('#btnEvid'); pg.wait_for_selector('#evBox .ref', timeout=15000)
        ev = pg.inner_text('#evBox'); assert '27884013' in ev and '36635911' in ev and 'auxológico' in ev and '38374567' not in ev, ev[:400]
        assert pg.get_attribute('#evBox a[href*="42676236"]', 'href') == 'https://pubmed.ncbi.nlm.nih.gov/42676236/'
        for bad in ['undefined', 'NaN', '[object']: assert bad not in ev, bad
        pg.screenshot(path=f'/tmp/gh_{W}.png', full_page=True)
        # v0.9: pegar OTRO caso sobre uno abierto (sin «Caso nuevo") no lo pisa
        pg.click('.seal button[data-v=NEG]'); pg.wait_for_timeout(150)
        gh_id = pg.evaluate('aacCur().id'); n0 = pg.evaluate("JSON.parse(localStorage.getItem('aac.cases')).length")
        pg.click('.tab[data-v=caso]'); assert pg.is_hidden('#splitNote')
        otro = 'Paciente: Otra Prueba, 7 años. Afiliado N° 88888888/01.\nDx: pubertad precoz central.\nSe solicita leuprolide trimestral por 6 meses.\nDra. Ejemplo MN 222222.'
        pg.fill('#txt', otro)
        # tocar el sentido antes de leer no debe pisar el texto del caso abierto
        pg.click('.tab[data-v=dict]'); pg.click('.seal button[data-v=NEG]'); pg.wait_for_timeout(150); pg.click('.tab[data-v=caso]')
        cs = pg.evaluate("JSON.parse(localStorage.getItem('aac.cases'))"); old = [c for c in cs if c['id'] == gh_id][0]
        assert 'somatropina' in old['texto'] and 'leuprolide' not in old['texto'], old['texto']
        pg.click('#btnRead'); pg.wait_for_timeout(400)
        assert pg.is_visible('#splitNote') and 'otro afiliado' in pg.inner_text('#splitNote') and 'con su dictamen' in pg.inner_text('#splitNote'), pg.inner_text('#splitNote')
        bb = pg.locator('#btnSame').bounding_box(); assert bb['height'] >= 44, bb
        cs = pg.evaluate("JSON.parse(localStorage.getItem('aac.cases'))"); assert len(cs) == n0 + 1, (len(cs), n0)
        old = [c for c in cs if c['id'] == gh_id][0]; assert old['verdict'] == 'NEG' and 'somatropina' in old['texto'], old
        assert pg.evaluate('aacCur().id') != gh_id and pg.evaluate('aacCur().verdict') == ''
        pg.screenshot(path=f'/tmp/split_{W}.png', full_page=True)
        # «Era el mismo caso» deshace: un solo caso, el anterior con el texto nuevo
        pg.click('#btnSame'); pg.wait_for_timeout(400); assert pg.is_hidden('#splitNote')
        cs = pg.evaluate("JSON.parse(localStorage.getItem('aac.cases'))"); assert len(cs) == n0 and pg.evaluate('aacCur().id') == gh_id
        assert 'leuprolide' in [c for c in cs if c['id'] == gh_id][0]['texto']
        # releer el mismo caso con un retoque no crea otro
        pg.fill('#txt', otro + ' Adjunta resumen de HC.'); pg.click('#btnRead'); pg.wait_for_timeout(300); assert pg.is_hidden('#splitNote') and pg.evaluate('aacCur().id') == gh_id
        # caso de prueba vuelve a separarse para seguir: GnRH como caso propio
        pg.click('#btnNew'); pg.fill('#txt', otro)
        pg.click('#btnRead'); pg.wait_for_timeout(400); pg.click('.tab[data-v=dict]'); pg.click('#btnEvid'); pg.wait_for_function("!document.querySelector('#btnEvid').disabled", timeout=15000)
        assert '27884013' not in pg.inner_text('#evBox'), 'GnRH mezclado con GH'
        # v0.10: bibliografia de anticuerpo VSR (caso inventado) y Res. MS 4218/2023
        pg.click('.tab[data-v=caso]'); pg.click('#btnNew'); pg.fill('#txt', 'Paciente: Caso Vsr, 3 meses, peso 5,2 kg. Afiliado N° 77777777/01.\nDx: prematuro de 32 semanas.\nSe solicita nirsevimab para la temporada de VSR.\nDra. Ejemplo MN 333333.')
        pg.click('#btnRead'); pg.wait_for_timeout(400); pg.click('.tab[data-v=dict]'); pg.click('#btnEvid'); pg.wait_for_selector('#evBox .ref', timeout=15000)
        ev = pg.inner_text('#evBox'); assert '34783356' in ev and '38157500' in ev and '36634694' in ev and '4218/2023' in ev and '27884013' not in ev and '38374567' not in ev, ev[:500]
        assert pg.get_attribute('#evBox a[href*="35235726"]', 'href') == 'https://pubmed.ncbi.nlm.nih.gov/35235726/'
        assert pg.get_attribute('#evBox a[href*="doi.org/10.1542"]', 'href') == 'https://doi.org/10.1542/peds.2014-1665'
        for bad in ['undefined', 'NaN', '[object']: assert bad not in ev, bad
        assert '✓ Anticuerpo VSR' in pg.inner_text('#tplChips') and 'Res. MS 4218/2023' in pg.inner_text('#normChips'), pg.inner_text('#normChips')
        pg.click('.seal button[data-v=PAR]'); pg.wait_for_timeout(150); d = pg.input_value('#dText'); assert 'Res. MS 4218/2023' in d, d
        # v0.11: grupos del MS para nirsevimab (Campaña de Invierno 2026, comunicado del 30/04/2026)
        assert 'Campaña de Invierno 2026' in ev and 'hiperflujo pulmonar' in ev, ev[:800]
        assert 'Nirsevimab 2026 (MS)' in pg.inner_text('#normChips'), pg.inner_text('#normChips')
        assert 'comunicado del 30/04/2026' in d, d
        assert 'Grupo de riesgo de la Campaña de Invierno 2026' in pg.inner_text('#tplChk') and pg.inner_text('#tplChk').strip().endswith('(dosis del Ministerio a las jurisdicciones)'), 'punto de control VSR 2026'
        pg.click('#btnEvUse'); assert 'pubmed.ncbi.nlm.nih.gov/34783356' in pg.input_value('#cEvid')
        # v0.12: bibliografia de biologicos (caso inventado)
        pg.click('.tab[data-v=caso]'); pg.click('#btnNew'); pg.fill('#txt', 'Paciente: Caso Biologico, 11 años, peso 34 kg. Afiliado N° 66666666/02.\nDx: artritis idiopática juvenil poliarticular.\nSe solicita adalimumab.\nDr. Ejemplo MN 444444.')
        pg.click('#btnRead'); pg.wait_for_timeout(400); pg.click('.tab[data-v=dict]'); pg.click('#btnEvid'); pg.wait_for_selector('#evBox .ref', timeout=15000)
        eb = pg.inner_text('#evBox'); assert all(x in eb for x in ['31021516','35233993','42618885','31558662','29500555','biosimilar']) and '34783356' not in eb and '27884013' not in eb, eb[:600]
        assert pg.get_attribute('#evBox a[href*="doi.org/10.1093"]', 'href') == 'https://doi.org/10.1093/ecco-jcc/jjag084'
        for bad in ['undefined', 'NaN', '[object']: assert bad not in eb, bad
        assert '✓ Biológico' in pg.inner_text('#tplChips'), pg.inner_text('#tplChips')
        pg.click('#btnEvUse'); assert 'pubmed.ncbi.nlm.nih.gov/29500555' in pg.input_value('#cEvid')
        # v0.13: bibliografia de enfermedades poco frecuentes por grupo (casos inventados)
        def epf_case(txt):
            pg.click('.tab[data-v=caso]'); pg.click('#btnNew'); pg.fill('#txt', txt)
            pg.click('#btnRead'); pg.wait_for_timeout(400); pg.click('.tab[data-v=dict]'); pg.click('#btnEvid'); pg.wait_for_selector('#evBox .ref', timeout=15000)
            t = pg.inner_text('#evBox')
            for bad in ['undefined', 'NaN', '[object']: assert bad not in t, bad
            return t
        eb = epf_case('Paciente: Caso AME, 5 meses, peso 6 kg. Afiliado N° 55555555/03.\nDx: atrofia muscular espinal tipo 1, 2 copias de SMN2.\nSe solicita nusinersen.\nDr. Ejemplo MN 555555.')
        assert all(x in eb for x in ['31825542','29614695','36136906','37574770','SMN2']) and '37983082' not in eb and '41388283' not in eb and '31021516' not in eb, eb[:600]
        assert '✓ Enfermedad poco frecuente' in pg.inner_text('#tplChips'), pg.inner_text('#tplChips')
        assert pg.get_attribute('#evBox a[href*="doi.org/10.1002/14651858.CD006281"]', 'href') == 'https://doi.org/10.1002/14651858.CD006281.pub5'
        pg.click('#btnEvUse'); assert 'pubmed.ncbi.nlm.nih.gov/31825542' in pg.input_value('#cEvid')
        eb = epf_case('Paciente: Caso FQ, 13 años, peso 40 kg. Afiliado N° 55555556/01.\nDx: fibrosis quística F508del/F508del.\nSe solicita elexacaftor/tezacaftor/ivacaftor.\nDr. Ejemplo MN 555556.')
        assert '37983082' in eb and '31825542' not in eb and '41388283' not in eb and 'F508del' in eb, eb[:600]
        eb = epf_case('Paciente: Caso Hemofilia, 4 años, peso 17 kg. Afiliado N° 55555557/01.\nDx: hemofilia A grave.\nSe solicita emicizumab.\nDr. Ejemplo MN 555557.')
        assert '41388283' in eb and '37983082' not in eb and '31825542' not in eb, eb[:600]
        eb = epf_case('Paciente: Caso Gaucher, 8 años, peso 25 kg. Afiliado N° 55555558/01.\nDx: enfermedad de Gaucher tipo 1.\nSe solicita imiglucerasa.\nDr. Ejemplo MN 555558.')
        assert all(x in eb for x in ['31825542','37983082','41388283','Para otra enfermedad']), eb[:600]
        pg.screenshot(path=f'/tmp/epf_{W}.png', full_page=True)
        # v0.14: bibliografia de oncologicos (caso inventado)
        eb = epf_case('Paciente: Caso Oncologico, 15 años, peso 52 kg. Afiliado N° 77777777/01.\nDx: linfoma no Hodgkin B difuso de células grandes, estadio III.\nSe solicita rituximab, quimioterapia R-CHOP.\nDr. Ejemplo MN 777777.')
        assert all(x in eb for x in ['28945867','28978555','30528804','30137196','39607013','ESMO-MCBS','ESCAT']) and '31021516' not in eb and '31825542' not in eb, eb[:600]
        assert '✓ Oncológico' in pg.inner_text('#tplChips'), pg.inner_text('#tplChips')
        assert pg.get_attribute('#evBox a[href*="doi.org/10.1002/14651858.CD013539"]', 'href') == 'https://doi.org/10.1002/14651858.CD013539.pub2'
        pg.click('#btnEvUse'); assert 'pubmed.ncbi.nlm.nih.gov/28945867' in pg.input_value('#cEvid')
        pg.screenshot(path=f'/tmp/onco_{W}.png', full_page=True)
        pg.screenshot(path=f'/tmp/bio_{W}.png', full_page=True)
        pg.screenshot(path=f'/tmp/vsr_{W}.png', full_page=True)
        sw = pg.evaluate('document.documentElement.scrollWidth'); assert sw <= W, sw
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.click('.tab[data-v=dict]'); pg.screenshot(path=f'/tmp/dark_{W}.png', full_page=True)
        # reload keeps the case
        pg.reload(); assert pg.locator('.list-case').count() >= 1
        if W == 390:
            pg.evaluate("""()=>{const cs=JSON.parse(localStorage.getItem('aac.cases'));cs.forEach(c=>{delete c.tpl;delete c.tplChk});localStorage.setItem('aac.cases',JSON.stringify(cs))}""")
            pg.reload(); pg.locator('.list-case', has_text='7 meses').first.click(); pg.wait_for_timeout(200); pg.click('.tab[data-v=dict]'); pg.wait_for_timeout(200)
            assert '✓ Leche medicamentosa' in pg.inner_text('#tplChips'), 'migracion'
            pg.screenshot(path='/tmp/tpl_390.png', full_page=True)
        pg.close()
    b.close()
assert not errs, errs
print('TODO OK')
