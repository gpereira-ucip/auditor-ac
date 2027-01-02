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
        # v0.25 (mejora 15): contador de documentación sin tildar en la pestaña Caso
        tc = '.tab[data-v=caso]'; pg.evaluate("(()=>{let x;while((x=document.querySelector('#ficha [data-fi]:checked')))x.click()})()"); pg.wait_for_timeout(100); nT = pg.locator('#ficha [data-fi]').count(); assert nT >= 2, nT
        assert pg.get_attribute(tc, 'data-n') == str(nT) and 'pend' in pg.get_attribute(tc, 'class') and 'done' not in pg.get_attribute(tc, 'class'), pg.get_attribute(tc, 'class')
        assert pg.get_attribute(tc, 'aria-label') == f'Caso: {nT} documentos faltantes', pg.get_attribute(tc, 'aria-label')
        ac = pg.evaluate("getComputedStyle(document.querySelector('.tab[data-v=caso]'),'::after').content")
        assert ac == f'"{nT}"', ac
        pg.check('#ficha [data-fi="0"]'); pg.wait_for_timeout(100)
        assert pg.get_attribute(tc, 'data-n') == str(nT - 1)
        if nT - 1 == 1: assert pg.get_attribute(tc, 'aria-label') == 'Caso: 1 documento faltante'
        pg.click('.tab[data-v=mail]'); pg.wait_for_timeout(100); assert pg.get_attribute(tc, 'data-n') == str(nT - 1)
        pg.click(tc); pg.wait_for_timeout(100)
        for i in range(nT): pg.check(f'#ficha [data-fi="{i}"]')
        pg.wait_for_timeout(100); cl = pg.get_attribute(tc, 'class')
        assert 'pend' not in cl and 'done' in cl and pg.get_attribute(tc, 'data-n') is None and pg.get_attribute(tc, 'aria-label') is None, cl
        pg.reload(); pg.wait_for_timeout(300)
        if pg.locator('#ficha [data-fi]').count() == 0: pg.locator('#caseList [data-id]').first.click(); pg.wait_for_timeout(200)
        assert pg.get_attribute(tc, 'data-n') is None, 'tildado sobrevive a recargar'
        for i in range(nT): pg.uncheck(f'#ficha [data-fi="{i}"]')
        pg.wait_for_timeout(100); assert pg.get_attribute(tc, 'data-n') == str(nT)
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(100); pg.locator('.tabs, nav').last.screenshot(path=f'/tmp/v25dark_{W}.png'); pg.evaluate("delete document.documentElement.dataset.theme")
        pg.locator('.tabs, nav').last.screenshot(path=f'/tmp/v25_{W}.png')
        assert pg.evaluate('document.documentElement.scrollWidth') == W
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
        # v0.16 (mejora 2): latas por mes con datos cargados por el auditor (valores inventados)
        assert pg.is_visible('#latCard') and pg.input_value('#lLata') == '400', pg.input_value('#lLata')
        assert 'Falta: volumen diario, polvo cada 100 ml' in pg.inner_text('#latOut'), pg.inner_text('#latOut')
        pg.fill('#lMl', '900'); pg.fill('#lConc', '15'); pg.press('#lConc', 'Tab'); pg.wait_for_timeout(150)
        lo = pg.inner_text('#latOut')
        assert pg.inner_text('#latN') == '11' and '135 g/día' in lo and '4050 g' in lo.replace('.', '') and 'Pedido: 8 latas · diferencia -3' in lo and '132 ml/kg/día' in lo, lo
        d = pg.input_value('#dText'); assert 'Cálculo de cantidad: 900 ml/día × 15 g de polvo cada 100 ml = 135 g/día' in d and '11 latas de 400 g' in d, d
        # v0.24 (mejora 14): deshacer el último cambio del dictamen
        assert pg.is_visible('#btnUndo'), 'hay cambios previos para deshacer'
        assert pg.locator('#btnUndo').bounding_box()['height'] >= 44
        d0 = pg.input_value('#dText'); n0 = pg.evaluate('UNDO.get(aacCur().id).st.length')
        pg.click('.seal button[data-v=NEG]'); pg.wait_for_timeout(100)
        assert pg.input_value('#dText') != d0 and pg.inner_text('#undoLbl') == 'Deshacer: sentido', pg.inner_text('#undoLbl')
        pg.click('#btnUndo'); pg.wait_for_timeout(100)
        assert pg.evaluate('aacCur().verdict') == 'PAR' and pg.input_value('#dText') == d0 and pg.get_attribute('.seal button[data-v=PAR]', 'aria-pressed') == 'true'
        assert pg.evaluate('UNDO.get(aacCur().id).st.length') == n0, 'deshacer no apila'
        L = pg.evaluate("JSON.parse(localStorage.getItem('aac.cases'))"); assert [x for x in L if x['id'] == pg.evaluate('aacCur().id')][0]['verdict'] == 'PAR'
        pg.fill('#cVig', '4 meses inventados'); pg.press('#cVig', 'Tab'); pg.wait_for_timeout(100)
        assert pg.inner_text('#undoLbl') == 'Deshacer: vigencia', pg.inner_text('#undoLbl')
        pg.click('#v-dict h1'); pg.keyboard.press('Control+z'); pg.wait_for_timeout(100)
        assert pg.input_value('#cVig') != '4 meses inventados' and pg.input_value('#dText') == d0
        nn = pg.locator('#normChips > [data-n]').first; nid = nn.get_attribute('data-n'); nn.click(); pg.wait_for_timeout(100)
        assert pg.inner_text('#undoLbl') == 'Deshacer: normativa'; pg.click('#btnUndo'); pg.wait_for_timeout(100)
        assert pg.locator(f'#normChips > [data-n="{nid}"]').count() == 1 and pg.input_value('#dText') == d0
        pg.click('#dText'); pg.keyboard.press('End'); pg.keyboard.type(' Texto agregado.'); pg.wait_for_timeout(100)
        assert pg.inner_text('#undoLbl') == 'Deshacer: texto'
        pg.click('#v-dict h1'); pg.keyboard.press('Control+z'); pg.wait_for_timeout(100)
        assert pg.input_value('#dText') == d0, 'el tipeo seguido se deshace de una vez'
        pg.click('.seal button[data-v=AUT]'); pg.click('.seal button[data-v=INF]'); pg.wait_for_timeout(100)
        pg.click('#btnUndo'); pg.click('#btnUndo'); pg.wait_for_timeout(100)
        assert pg.evaluate('aacCur().verdict') == 'PAR' and pg.input_value('#dText') == d0, 'dos cambios, dos deshacer'
        if W == 390: pg.locator('#undoBar').scroll_into_view_if_needed(); pg.click('.seal button[data-v=NEG]'); pg.wait_for_timeout(100); pg.screenshot(path='/tmp/v24_390.png'); pg.click('#btnUndo'); pg.wait_for_timeout(100)
        pg.click('#btnLatUse'); pg.wait_for_timeout(150); assert pg.input_value('#cCant') == '11 latas x 400 g / mes', pg.input_value('#cCant')
        assert pg.evaluate("JSON.parse(localStorage.getItem('aac.cases')).find(c=>c.id===aacCur().id).latas.ml") == '900'
        pg.fill('#lConc', '13,5'); pg.press('#lConc', 'Tab'); pg.wait_for_timeout(150); assert pg.inner_text('#latN') == '10', pg.inner_text('#latOut')
        bb = pg.locator('#btnLatUse').bounding_box(); assert bb['height'] >= 44, bb
        for bad in ['undefined', 'NaN', '[object']: assert bad not in pg.inner_text('#latOut'), bad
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
        assert pg.is_hidden('#latCard')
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
    # ===== v0.15: las 10 funciones nuevas (casos inventados) =====
    import datetime, base64
    hoy = datetime.date.today()
    PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==')
    for W, H in [(390, 844), (1280, 900)]:
        pg = b.new_page(viewport={'width': W, 'height': H})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and 'Failed to load' not in m.text and errs.append(m.text))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.goto(f.as_uri() + '#demo')
        # 2 y 3: Leer y resolver -> pre-dictamen con sentido sugerido explicado
        pg.click('#btnSolve'); pg.wait_for_selector('#solveBox .solve', timeout=20000)
        assert pg.is_visible('#v-dict'), 'no fue al dictamen'
        sb = pg.inner_text('#solveBox'); assert 'SOLICITO INFORMACIÓN' in sb and 'Antes de autorizar' in sb and 'No autorizo' in sb, sb[:400]
        assert 'Sugerido por la app' in pg.inner_text('#stamp')
        assert '38374567' in pg.input_value('#cEvid'), 'evidencia automatica'
        # 4: nota al prescriptor con iniciales, sin nombre completo
        nota = pg.inner_text('#notaTxt'); assert 'Estimado/a Dra. Ana Gómez' in nota and 'J.P.' in nota and 'Juan Pérez' not in nota and 'cartilla' not in nota, nota
        pg.click('#btnSugApply'); pg.wait_for_timeout(150); assert 'Coincide con tu dictamen' in pg.inner_text('#solveBox')
        # tildar todo -> pasa a autorizo con condiciones (leche, tratamiento prolongado)
        pg.click('.tab[data-v=caso]')
        n = pg.locator('#ficha [data-fi]').count()
        for i in range(n): pg.check(f'#ficha [data-fi="{i}"]')
        pg.click('.tab[data-v=dict]')
        n = pg.locator('#tplChk [data-ti]').count()
        for i in range(n): pg.check(f'#tplChk [data-ti="{i}"]')
        sb = pg.inner_text('#solveBox'); assert 'AUTORIZO CON CONDICIONES' in sb and 'período definido' in sb, sb[:300]
        pg.click('#btnSugApply'); pg.fill('#cVig', '6 meses'); pg.fill('#cCant', '8 latas por mes'); pg.press('#cCant', 'Tab'); pg.wait_for_timeout(150)
        # 9: fechas, vencimiento y renovacion
        pg.click('.tab[data-v=caso]'); pg.wait_for_timeout(150)
        assert pg.input_value('#dIng') == hoy.isoformat(), pg.input_value('#dIng')
        ven = pg.input_value('#dVen'); assert ven[:4] in (str(hoy.year), str(hoy.year + 1)) and ven > hoy.isoformat(), ven
        assert '0 días de respuesta' in pg.inner_text('#ficha')
        pg.fill('#dVen', (hoy + datetime.timedelta(days=10)).isoformat()); pg.dispatch_event('#dVen', 'change'); pg.wait_for_timeout(150)
        assert pg.is_visible('#dueCard') and 'En 10 días' in pg.inner_text('#dueList'), pg.inner_text('#dueCard')
        # 10: revision antes de enviar
        pg.click('.tab[data-v=mail]'); pg.wait_for_timeout(150)
        mc = pg.inner_text('#mailCheck'); assert 'Revisión antes de enviar' in mc and 'Falta el destinatario' in mc and 'Cantidad y vigencia autorizadas cargadas' in mc, mc
        pg.click('#btnCopyMail'); assert 'para revisar' in pg.inner_text('#toast'), pg.inner_text('#toast')
        pg.click('.tab[data-v=caso]'); pg.click('#btnRenew'); pg.wait_for_timeout(200)
        assert 'Renovación del pedido del' in pg.inner_text('#ficha')
        pg.click('.tab[data-v=dict]'); assert 'Renovación: el pedido anterior' in pg.input_value('#dText'), pg.input_value('#dText')[:500]
        # v0.17 (mejora 6): numero de expediente / tramite (valores inventados)
        for txt, exp in [('Expte. N° 2026-00123. Paciente: X', '2026-00123'), ('Trámite: AUT-55871/26\nDx: algo', 'AUT-55871/26'),
                         ('Solicitud N.º 778812.', '778812'), ('Ticket #A1234', 'A1234'), ('Se solicita fórmula por 6 meses', ''),
                         ('trámite 12/11/2026', ''), ('expediente nro 4455', '4455')]:
            got = pg.evaluate('t=>localRead(t).ficha.expte', txt); assert got == exp, (txt, got)
        assert pg.evaluate("isOtherCase('Expte. 1001\\nPaciente: Caso Uno','Expte. 1002\\nPaciente: Caso Uno')") == 'otro expediente'
        # v0.26 (mejora 17): lectura local de nombres, edad, fecha de nacimiento, CIE-10 y prescriptor (datos inventados)
        LR = [
            ('Paciente: GÓMEZ PAZ, María Laura\nDNI 40.111.222\nEdad: 4 años', {'paciente': 'GÓMEZ PAZ, María Laura', 'edad': '4 años'}),
            ('Apellido y nombre: Pérez, Juan Ignacio - DNI 45.000.001', {'paciente': 'Pérez, Juan Ignacio'}),
            ('Nombre y apellido: Lucía Fernández DNI 50.123.456', {'paciente': 'Lucía Fernández'}),
            ('PACIENTE: RODRIGUEZ JUAN CRUZ\nF. Nac.: 03/05/2020', {'paciente': 'RODRIGUEZ JUAN CRUZ', 'fnac': '03/05/2020'}),
            ("Paciente: Tomás D'Alessandro, 4 años. Se solicita X por 6 meses", {'paciente': "Tomás D'Alessandro", 'edad': '4 años'}),
            ('Se solicita somatropina por 6 meses. Paciente: Ana Ruiz', {'paciente': 'Ana Ruiz', 'edad': ''}),
            ('Paciente de 2 años y 3 meses. Dx: APLV', {'edad': '2 años y 3 meses'}),
            ('Edad: 1 año y 2 meses', {'edad': '1 año y 2 meses'}),
            ('Tratamiento por 12 meses, vigencia 6 meses. Niña de 7 años', {'edad': '7 años'}),
            ('Sra. Laura Sosa, FN: 3-5-20, peso 12 kg', {'paciente': 'Laura Sosa', 'fnac': '03/05/2020'}),
            ('Fecha de nacimiento: 3 de mayo de 2021', {'fnac': '03/05/2021'}),
            ('Nacido el 07/08/2019. Dx: AME tipo 1 (G12.0)', {'fnac': '07/08/2019', 'cie': 'G12.0'}),
            ('Fecha nac.: 2019-08-07', {'fnac': '07/08/2019'}),
            ('Fecha de nac: 31/02/2020', {'fnac': ''}),
            ('CIE-10: Q909', {'cie': 'Q90.9'}),
            ('Dx: déficit de GH. CIE10 E23.0 / E34.3', {'cie': 'E23.0, E34.3'}),
            ('Plan S30. Indico vitamina B12. Dx: anemia D51.0', {'cie': 'D51.0'}),
            ('Expte. A12-334. Dx K50.9', {'cie': 'K50.9'}),
            ('Médico tratante: Martín Sosa MP 4455', {'medico': 'Martín Sosa', 'matricula': '4455'}),
            ('DR. JUAN PEREZ - MN 123456', {'medico': 'Dr. JUAN PEREZ', 'matricula': '123456'}),
            ('Dra. Ana María López (M.N. 99.887)', {'medico': 'Dra. Ana María López'}),
            ('Dr. Pablo Gil. MN 1234', {'medico': 'Dr. Pablo Gil'}),
            ('Paciente: Ana M. Ruiz. Edad 4 años', {'paciente': 'Ana M. Ruiz'}),
            ('Paciente: Telma Planes, 3 años', {'paciente': 'Telma Planes'}),
            ('Paciente: femenino de 4 años', {'paciente': ''}),
            ('Datos del paciente:\nNombre: María de los Ángeles Pérez\nDNI 1', {'paciente': 'María de los Ángeles Pérez'}),
            ('Afiliado: 33333333/01\nPaciente: Caso Prueba', {'paciente': 'Caso Prueba'})]
        for txt, exp in LR:
            got = pg.evaluate('t=>localRead(t).ficha', txt)
            for k, v in exp.items(): assert (got.get(k) or '') == v, (txt, k, got.get(k))
        assert pg.evaluate("edadMeses('2 años y 3 meses')") == 27 and pg.evaluate("edadMeses('8 meses')") == 8
        an = pg.evaluate("aacAnon('Apellido y nombre: Pérez, Juan Ignacio - DNI 45.000.001')"); assert 'Pérez' not in an and 'Juan' not in an and '[DNI]' in an, an
        pg.click('.tab[data-v=caso]'); pg.click('#btnNew'); pg.fill('#txt', 'Expte. N° 2026-00999\nPaciente: Caso Expte, 9 años, peso 22 kg. Afiliado N° 99999998/01.\nDx: déficit de hormona de crecimiento.\nSe solicita somatropina por 6 meses.\nDr. Ejemplo MN 111112.')
        pg.click('#btnRead'); pg.wait_for_timeout(400)
        assert pg.input_value('[data-k=expte]') == '2026-00999' and 'Expte. 2026-00999' in pg.inner_text('#caseList')
        pg.click('.tab[data-v=dict]'); pg.click('.seal button[data-v=AUT]'); pg.wait_for_timeout(150)
        assert 'Expediente / trámite N.º 2026-00999' in pg.input_value('#dText')
        pg.click('.tab[data-v=mail]'); pg.wait_for_timeout(150)
        assert pg.input_value('#mSub').startswith('Auditoría AC · Expte. 2026-00999 · '), pg.input_value('#mSub')
        assert '(expediente / trámite N.º 2026-00999)' in pg.inner_text('#mBody')
        pg.click('.tab[data-v=caso]'); pg.fill('[data-k=expte]', 'B-77'); pg.dispatch_event('[data-k=expte]', 'change'); pg.wait_for_timeout(150)
        pg.click('.tab[data-v=mail]'); pg.wait_for_timeout(150); assert 'Expte. B-77' in pg.input_value('#mSub'), pg.input_value('#mSub')
        pg.click('.tab[data-v=caso]'); pg.click('#btnRenew'); pg.wait_for_timeout(200)
        assert pg.input_value('[data-k=expte]') == '' and pg.input_value('[data-k=paciente]') == 'Caso Expte'
        # v0.27 (mejora 18): edad desde la fecha de nacimiento (datos inventados)
        for fn, ref, exp in [('03/05/2020', '2026-12-22', '6 años y 7 meses'), ('10/12/2026', '2026-12-22', '12 días'), ('22/12/2025', '2026-12-22', '12 meses'),
                             ('23/12/2024', '2026-12-22', '23 meses'), ('22/12/2024', '2026-12-22', '2 años'), ('31/01/2026', '2026-02-28', '28 días'),
                             ('01/01/2000', '2026-12-22', '26 años'), ('2021-05-03', '2026-12-22', '5 años y 7 meses'), ('3 de mayo de 2021', '2026-06-03', '5 años y 1 mes'),
                             ('22/11/2026', '2026-12-22', '1 mes'), ('21/12/2026', '2026-12-22', '1 día')]:
            got = pg.evaluate('([f,r])=>(ageFrom(f,r)||{}).txt', [fn, ref]); assert got == exp, (fn, ref, got)
        assert pg.evaluate("ageFrom('01/01/2027','2026-12-22')") is None and pg.evaluate("ageFrom('31/02/2020','2026-12-22')") is None
        for ed, fn, ref, exp in [('4 años', '03/05/2020', '2026-12-22', True), ('6 años', '03/05/2020', '2026-12-22', False), ('6 años y 7 meses', '03/05/2020', '2026-12-22', False),
                                 ('8 meses', '22/04/2026', '2026-12-22', False), ('3 meses', '22/04/2026', '2026-12-22', True), ('7 años', '03/05/2020', '2026-12-22', True),
                                 ('6 años', '10/12/2020', '2026-12-22', False), ('15 días', '01/12/2026', '2026-12-22', False)]:
            got = pg.evaluate('([e,f,r])=>ageMismatch(e,ageFrom(f,r))', [ed, fn, ref]); assert got == exp, (ed, fn, ref, got)
        assert pg.evaluate("(()=>{const c={ficha:{edad:'2 años',fnac:'15/03/2024'},ingreso:'2027-06-01'};fixAge(c,true);return c.ficha.edad+'|'+c.edadCalc})()") == '3 años y 2 meses|true'
        assert pg.evaluate("(()=>{const c={ficha:{edad:'5 años',fnac:'15/03/2024'},ingreso:'2027-06-01'};const k=fixAge(c);return c.ficha.edad+'|'+!!k.mis+'|'+!!c.edadCalc})()") == '5 años|true|false'
        pg.click('#btnNew'); pg.fill('#txt', 'Paciente: Caso Edad. FN: 15/03/2024. Peso 12 kg. Afiliado N° 99999997/01.\nDx: APLV.\nSe solicita fórmula de aminoácidos, 8 latas por mes, por 6 meses.\nDr. Ejemplo MN 111113.')
        pg.click('#btnRead'); pg.wait_for_timeout(400)
        exp_age = pg.evaluate("ageFrom('15/03/2024').txt"); assert pg.input_value('[data-k=edad]') == exp_age, (pg.input_value('[data-k=edad]'), exp_age)
        assert 'al ingreso' in pg.inner_text('#fnacAge') and 'es la edad de la ficha' in pg.inner_text('#fnacAge')
        if pg.evaluate("ageFrom('15/03/2024').mo") < 36: assert pg.evaluate("aacC().normas.includes('pmi')")
        pg.fill('#dIng', '2027-06-01'); pg.dispatch_event('#dIng', 'change'); pg.wait_for_timeout(150)
        assert pg.input_value('[data-k=edad]') == '3 años y 2 meses', pg.input_value('[data-k=edad]')
        pg.fill('[data-k=fnac]', '15/03/2025'); pg.wait_for_timeout(100)
        assert pg.input_value('[data-k=edad]') == '2 años y 2 meses' and '2 años y 2 meses al ingreso (01/06/2027)' in pg.inner_text('#fnacAge'), pg.inner_text('#fnacAge')
        pg.fill('[data-k=fnac]', '15/13/2025'); pg.wait_for_timeout(100); assert 'no reconocida' in pg.inner_text('#fnacAge') and pg.input_value('[data-k=edad]') == '2 años y 2 meses'
        pg.fill('[data-k=edad]', '30 meses'); pg.fill('[data-k=fnac]', '15/03/2025'); pg.wait_for_timeout(100)
        assert pg.input_value('[data-k=edad]') == '30 meses' and 'no coincide con la edad escrita' in pg.inner_text('#fnacAge') and not pg.evaluate('aacC().edadCalc')
        pg.reload(); pg.locator('#caseList [data-id]').first.click(); pg.wait_for_timeout(200); assert pg.input_value('[data-k=edad]') == '30 meses' and pg.input_value('[data-k=fnac]') == '15/03/2025'
        pg.click('#btnNew'); pg.fill('#txt', 'Paciente: Caso Discordante. Edad: 4 años. FN: 03/05/2020. Afiliado N° 99999996/01.\nDx: déficit de GH.\nSe solicita somatropina por 6 meses.\nDr. Ejemplo MN 111114.')
        pg.click('#btnRead'); pg.wait_for_timeout(400); assert pg.input_value('[data-k=edad]') == '4 años' and 'no coincide con la fecha de nacimiento' in pg.inner_text('#ficha')
        pg.click('#btnNew'); pg.fill('#txt', 'Paciente: Caso Futuro. FN: 01/01/2099. Dx: APLV. Se solicita fórmula.'); pg.click('#btnRead'); pg.wait_for_timeout(400)
        assert 'posterior a la fecha de ingreso' in pg.inner_text('#ficha') and pg.input_value('[data-k=edad]') == ''
        pg.screenshot(path=f'/tmp/v27_{W}.png', full_page=True)
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(100); pg.screenshot(path=f'/tmp/v27dark_{W}.png', full_page=True); pg.evaluate("delete document.documentElement.dataset.theme")
        # v0.28 (mejora 19): marca comercial → principio activo (datos inventados)
        assert pg.evaluate("aacMarcas().length") == 16 and pg.evaluate("aacMarcas().every(b=>/^https:\\/\\/(boletin\\.anmat\\.gob\\.ar|www\\.argentina\\.gob\\.ar)\\//.test(b.url))")
        assert pg.evaluate("brandsIn('Se solicita HUMIRA® 40 mg').map(b=>b.pa+'|'+b.ya).join()") == 'adalimumab|false'
        assert pg.evaluate("brandsIn('adalimumab (Humira) 40 mg')[0].ya") is True and pg.evaluate("brandsIn('Humirax y Synagisol').length") == 0
        assert pg.evaluate("brandsIn('Trilexa y Zolgensma').map(b=>b.m).join()") == 'Zolgensma,Trilexa'
        assert pg.evaluate("localRead('Se solicita Dupixent por 6 meses').tags.includes('biologico')") and pg.evaluate("localRead('Se solicita Genotropin').tags.includes('hormona')")
        assert pg.evaluate("localRead('Se solicita Evrysdi').tags.includes('epf')") and pg.evaluate("!localRead('Se solicita paracetamol').tags.includes('biologico')")
        assert pg.evaluate("dupQue(dupKey({ficha:{medicamento:'Spinraza 12 mg'}}),dupKey({ficha:{medicamento:'nusinersen 12 mg'}}))") == 'mismo medicamento'
        assert pg.evaluate("dupQue(dupKey({ficha:{medicamento:'Synagis 50 mg'}}),dupKey({ficha:{medicamento:'Beyfortus'}}))") == 'otro anticuerpo VSR'
        assert pg.evaluate("(()=>{const c={ficha:{medicamento:'Synagis® 50 mg x 2 viales y Hemlibra'},tags:[],faltan:[]};applyPA(c);return c.ficha.medicamento+'|'+c.tags.join()})()") == 'palivizumab (Synagis) 50 mg x 2 viales y emicizumab (Hemlibra)|epf,palivizumab'
        pg.click('.tab[data-v=caso]'); pg.click('#btnNew'); pg.fill('#txt', 'Paciente: Caso Marca, 12 años, peso 40 kg. Afiliado N° 99999995/01.\nDx: artritis idiopática juvenil.\nSe solicita Humira 40 mg, 2 jeringas por mes, por 6 meses.\nDr. Ejemplo MN 111115.')
        pg.click('#btnRead'); pg.wait_for_timeout(400)
        assert 'Biológico' in pg.inner_text('#ficha') and pg.evaluate("aacC().tags.includes('biologico')")
        mb = pg.inner_text('#medBrand'); assert 'Humira = adalimumab' in mb and 'Disp. ANMAT 5126/2023' in mb, mb
        assert pg.get_attribute('#medBrand a', 'href').startswith('https://boletin.anmat.gob.ar/') and pg.get_attribute('#medBrand a', 'target') == '_blank'
        assert pg.evaluate("document.querySelector('#btnPA').getBoundingClientRect().height") >= 44
        pg.click('#btnPA'); pg.wait_for_timeout(200)
        assert pg.input_value('[data-k=medicamento]').startswith('adalimumab (Humira) 40 mg'), pg.input_value('[data-k=medicamento]')
        assert 'ya figura' in pg.inner_text('#medBrand') and pg.locator('#btnPA').count() == 0
        pg.screenshot(path=f'/tmp/v28_{W}.png', full_page=True)
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(100); pg.screenshot(path=f'/tmp/v28dark_{W}.png', full_page=True); pg.evaluate("delete document.documentElement.dataset.theme")
        pg.fill('[data-k=medicamento]', 'Xolair 150 mg'); pg.wait_for_timeout(100); assert 'Xolair = omalizumab' in pg.inner_text('#medBrand') and pg.locator('#btnPA').count() == 1
        pg.fill('[data-k=medicamento]', 'adalimumab (Humira) 40 mg, 2 jeringas por mes, por 6 meses.'); pg.wait_for_timeout(100)
        pg.reload(); pg.locator('#caseList [data-id]').first.click(); pg.wait_for_timeout(200)
        assert pg.input_value('[data-k=medicamento]').startswith('adalimumab (Humira)') and 'ya figura' in pg.inner_text('#medBrand')
        assert pg.evaluate('document.documentElement.scrollWidth') == W
        # v0.29 (mejora 20): correo pegado desde Outlook o .eml (datos inventados)
        FW = 'De: Laura Inventada <autoriz.prueba@ejemplo.com.ar>\nEnviado el: lunes, 21 de diciembre de 2026 10:15\nPara: Auditoría Médica <auditoria@ejemplo.com.ar>\nCC: Dra. Copia Ficticia <copia@ejemplo.com.ar>\nAsunto: RE: RV: Solicitud N° 4567 - adalimumab\n\nBuenos días, adjunto el pedido.\nPaciente: Caso Correo, 12 años. Afiliado N° 99999994/01.\nDx: artritis idiopática juvenil.\nSe solicita adalimumab 40 mg, 2 jeringas por mes, por 6 meses.\nDr. Ejemplo Tratante MN 111116.'
        h = pg.evaluate("t=>mailHead(t)", FW)
        assert h['de'] == 'Laura Inventada' and h['mail'] == 'autoriz.prueba@ejemplo.com.ar' and h['asunto'] == 'Solicitud N° 4567 - adalimumab' and h['fecha'] == '2026-12-21', h
        r = pg.evaluate("t=>localRead(t).ficha", FW)
        assert r['medico'] == 'Dr. Ejemplo Tratante' and r['expte'] == '4567' and r['afiliado'] == '99999994/01', r
        en = pg.evaluate("t=>mailHead(t)", 'From: Pérez, Laura <LP@Ejemplo.org>\nSent: Monday, December 21, 2026 9:05 AM\nTo: Auditoria\nSubject: FW: Pedido urgente\n\ntexto')
        assert en['de'] == 'Laura Pérez' and en['mail'] == 'lp@ejemplo.org' and en['asunto'] == 'Pedido urgente' and en['fecha'] == '2026-12-21', en
        web = pg.evaluate("t=>mailHead(t)", 'Pedido de Spinraza - trámite 88\n\nMesa Ficticia <mesa@ejemplo.com>\nlun 21/12/2026 10:15\nPara: Auditoría Médica\n\nPaciente: Otro Caso.')
        assert web['de'] == 'Mesa Ficticia' and web['asunto'] == 'Pedido de Spinraza - trámite 88' and web['fecha'] == '2026-12-21', web
        assert pg.evaluate("mailHead('Paciente: Sin Correo. Fecha: 01/12/2026. Dx: APLV.')") is None
        assert pg.evaluate("mailHead('De: la consulta del 3/12 surge que...\\nDx: APLV')") is None
        st = pg.evaluate("t=>stripHead(t)", FW); assert 'Laura' not in st and 'Copia Ficticia' not in st and 'Asunto: RE: RV: Solicitud N° 4567' in st and 'Dr. Ejemplo Tratante' in st, st
        pg.evaluate("(C=>{C.aut='autorizaciones@ejemplo.com.ar';C.coord='coordinacion@ejemplo.com.ar'})(aacCfg())")
        pg.click('.tab[data-v=caso]'); pg.click('#btnNew'); pg.fill('#txt', FW); pg.click('#btnRead'); pg.wait_for_timeout(400)
        ol = pg.inner_text('#origLine'); assert 'Correo de Laura Inventada' in ol and 'autoriz.prueba@ejemplo.com.ar' in ol and '21/12/2026' in ol and '«Solicitud N° 4567 - adalimumab»' in ol, ol
        assert pg.input_value('#dIng') == '2026-12-21' and pg.input_value('[data-k=medico]') == 'Dr. Ejemplo Tratante'
        pg.click('.tab[data-v=mail]'); pg.wait_for_timeout(200)
        assert pg.input_value('#mSub') == 'RE: Solicitud N° 4567 - adalimumab' and pg.input_value('#mTo') == 'autorizaciones@ejemplo.com.ar', (pg.input_value('#mSub'), pg.input_value('#mTo'))
        assert 'misma conversación' in pg.inner_text('#wSub') and 'Responder a autoriz.prueba@ejemplo.com.ar' in pg.inner_text('#wTo')
        pg.wait_for_timeout(300)  # que termine la animación de entrada antes de medir
        for sel in ['#btnReplyTo', '#btnSubOwn']: assert pg.locator(sel).bounding_box()['height'] >= 44, sel
        pg.click('#btnReplyTo'); pg.wait_for_timeout(150)
        assert pg.input_value('#mTo') == 'autoriz.prueba@ejemplo.com.ar' and pg.input_value('#mCc').startswith('autorizaciones@ejemplo.com.ar, coordinacion@'), pg.input_value('#mCc')
        assert 'Respondés a quien te mandó el correo' in pg.inner_text('#wTo') and 'Mandarlo a Autorizaciones' in pg.inner_text('#wTo')
        pg.screenshot(path=f'/tmp/v29_{W}.png', full_page=True)
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(100); pg.screenshot(path=f'/tmp/v29dark_{W}.png', full_page=True); pg.evaluate("delete document.documentElement.dataset.theme")
        assert pg.evaluate('document.documentElement.scrollWidth') == W
        pg.click('#btnSubOwn'); pg.wait_for_timeout(150); assert pg.input_value('#mSub').startswith('Auditoría AC · Expte. 4567'), pg.input_value('#mSub')
        pg.click('#btnSubOwn'); pg.wait_for_timeout(150)
        pg.reload(); pg.wait_for_function("typeof aacC==='function'&&typeof aacCfg==='function'"); pg.wait_for_timeout(200); pg.evaluate("(C=>{C.aut='autorizaciones@ejemplo.com.ar';C.coord='coordinacion@ejemplo.com.ar'})(aacCfg())")
        pg.locator('#caseList [data-id]').first.click(); pg.wait_for_timeout(200); assert 'Correo de Laura Inventada' in pg.inner_text('#ficha')
        pg.click('.tab[data-v=mail]'); pg.wait_for_timeout(200)
        assert pg.input_value('#mTo') == 'autoriz.prueba@ejemplo.com.ar' and pg.input_value('#mSub') == 'RE: Solicitud N° 4567 - adalimumab'
        pg.click('#btnReplyTo'); pg.wait_for_timeout(150); assert pg.input_value('#mTo') == 'autorizaciones@ejemplo.com.ar' and not pg.input_value('#mCc').startswith('autorizaciones')
        # sin casilla de Autorizaciones cargada, responde al remitente
        pg.evaluate("(C=>{C.aut=''})(aacCfg())"); pg.click('.tab[data-v=caso]'); pg.click('.tab[data-v=mail]'); pg.wait_for_timeout(150)
        assert pg.input_value('#mTo') == 'autoriz.prueba@ejemplo.com.ar' and pg.locator('#btnReplyTo').count() == 0
        # .eml: encabezados codificados, multiparte y quoted-printable
        EML = ('From: =?utf-8?Q?Mesa_de_Entradas_Ficticia?= <mesa@ejemplo.com.ar>\r\nTo: auditoria@ejemplo.com.ar\r\nSubject: =?utf-8?B?' + __import__('base64').b64encode('Pedido de Spinraza · trámite 991'.encode()).decode() + '?=\r\n'
               'Date: Tue, 22 Dec 2026 11:30:00 -0300\r\nMessage-ID: <abc123@ejemplo.com.ar>\r\nMIME-Version: 1.0\r\nContent-Type: multipart/alternative; boundary="XYZ"\r\n\r\n'
               '--XYZ\r\nContent-Type: text/plain; charset="utf-8"\r\nContent-Transfer-Encoding: quoted-printable\r\n\r\nPaciente: Caso Eml, 3 a=C3=B1os. Afiliado N=C2=B0 99999993/01.\r\nDx: atrofia muscular =\r\nespinal tipo 2.\r\nSe solicita nusinersen.\r\nDr. Ejemplo MN 111117.\r\n'
               '--XYZ\r\nContent-Type: text/html; charset="utf-8"\r\n\r\n<p>HTML</p>\r\n--XYZ--\r\n')
        pg.click('.tab[data-v=caso]'); pg.click('#btnNew')
        pg.set_input_files('#file', [{'name': 'pedido.eml', 'mimeType': 'message/rfc822', 'buffer': EML.encode()}, {'name': 'otro.msg', 'mimeType': 'application/vnd.ms-outlook', 'buffer': b'\xd0\xcf\x11\xe0'}])
        pg.wait_for_function("document.querySelectorAll('#docs .doc').length===2"); pg.wait_for_timeout(200)
        dt = pg.inner_text('#docs'); assert 'Correo (.eml)' in dt and 'Guardar como .eml' in dt and 'Las fotos y los PDF escaneados' not in dt, dt
        tx = pg.input_value('#txt'); assert 'De: Mesa de Entradas Ficticia <mesa@ejemplo.com.ar>' in tx and 'Asunto: Pedido de Spinraza · trámite 991' in tx and '3 años' in tx and 'atrofia muscular espinal tipo 2' in tx and 'HTML' not in tx, tx
        pg.click('#btnRead'); pg.wait_for_timeout(400)
        o = pg.evaluate("aacC().orig"); assert o['mid'] == '<abc123@ejemplo.com.ar>' and o['fecha'] == '2026-12-22' and o['asunto'] == 'Pedido de Spinraza · trámite 991', o
        assert pg.input_value('[data-k=edad]') == '3 años' and pg.input_value('#dIng') == '2026-12-22'
        pg.click('.tab[data-v=mail]'); pg.wait_for_timeout(150)
        with pg.expect_download() as dl: pg.click('#btnEml')
        e = open(dl.value.path(), encoding='utf-8', newline='').read(); assert 'Subject: RE: Pedido de Spinraza · trámite 991\r\nIn-Reply-To: <abc123@ejemplo.com.ar>\r\nReferences: <abc123@ejemplo.com.ar>' in e, e[:400]
        pg.evaluate("(C=>{C.aut='';C.coord=''})(aacCfg())")
        pg.click('.tab[data-v=caso]'); pg.click('#btnNew'); pg.wait_for_function("!document.querySelectorAll('#docs .doc').length")
        # 1: varios archivos juntos (sin Claude: la foto queda pendiente)
        pg.click('.tab[data-v=caso]'); pg.click('#btnNew')
        pg.set_input_files('#file', [{'name': 'orden.txt', 'mimeType': 'text/plain', 'buffer': 'Paciente: Caso Docs, 10 años. Afiliado N° 44444444/01.\nSe solicita omalizumab.'.encode()},
                                     {'name': 'resumen-hc.txt', 'mimeType': 'text/plain', 'buffer': 'Dx: asma grave alérgica.\nDr. Ejemplo MN 444445.'.encode()},
                                     {'name': 'receta.png', 'mimeType': 'image/png', 'buffer': PNG}])
        pg.wait_for_function("document.querySelectorAll('#docs .doc').length===3")
        dt = pg.inner_text('#docs'); assert 'Documentos (3)' in dt and 'Necesita Claude' in dt, dt
        tx = pg.input_value('#txt'); assert '── orden.txt ──' in tx and '── resumen-hc.txt ──' in tx and 'asma grave' in tx, tx
        # 5 y 6: antecedentes importados, anonimizados y con vigencia normativa
        pg.click('.tab[data-v=lib]'); pg.click('#libSeg [data-l=ant]')
        pg.click('#antPasteBtn'); pg.fill('#antPaste', 'fecha;medicamento;diagnostico;edad;sentido;fundamento;normas\n10/02/2025;omalizumab;asma grave alérgica;11 años;Autorizo con condiciones;Paciente: Pedro Inventado DNI 12.345.678, score de control documentado;PMO\n05/06/2015;fórmula de aminoácidos;APLV;5 meses;Autorizo;Reintegro por Res. 1200/2012;Ley 27.305\n20/05/2025;palivizumab;prematuro de 30 semanas;2 meses;Autorizo;Temporada 2025;')
        pg.click('#antPasteBtn'); pg.wait_for_timeout(200)
        al = pg.inner_text('#antList'); assert 'omalizumab' in al and 'Paciente: [—]' in al and 'Pedro Inventado' not in al and '12.345.678' not in al, al[:600]
        assert 'reemplazada por la Res. SSSalud 731/2023 (SURGE) desde el 01/04/2023: esa parte ya no corre' in al and 'Es anterior a Ley 27.305' in al and 'Nirsevimab 2026' in al and 'revisá si el criterio' in al, al
        assert '3 importados' in pg.inner_text('#antCount'), pg.inner_text('#antCount')
        # 7: evaluacion de tecnologia (informe inventado) cruzada con el caso
        pg.click('#libSeg [data-l=ets]'); pg.click('#etsPasteBtn')
        pg.fill('#etsPaste', 'Informe de evaluación de tecnología sanitaria (ejemplo inventado para pruebas)\nCONETEC · 01/03/2026\nTecnología: omalizumab en asma grave.\nConclusión: se recomienda su cobertura con condiciones de seguimiento.')
        pg.click('#etsPasteBtn'); pg.wait_for_timeout(200)
        el = pg.inner_text('#etsList'); assert 'CONETEC' in el and '01/03/2026' in el and 'omalizumab' in el, el
        pg.click('#libSeg [data-l=norm]'); nl = pg.inner_text('#libBody'); assert 'Normas reemplazadas' in nl and 'Ya no corre desde el 01/04/2023' in nl and 'Vigencia o publicación: 30/04/2026' in nl, nl[-600:]
        pg.click('.tab[data-v=caso]'); pg.click('#btnSolve'); pg.wait_for_selector('#solveBox .solve', timeout=20000)
        sb = pg.inner_text('#solveBox'); assert 'Antecedentes parecidos' in sb and '1 antecedente parecido: 1 con condiciones' in sb and 'Evaluaciones de tecnología cargadas' in sb and 'CONETEC' in sb, sb
        pg.click('#solveBox [data-etsuse]'); assert 'ETS: Informe de evaluación' in pg.input_value('#cEvid')
        # 8: novedades (sin red: avisa sin romper)
        pg.click('.tab[data-v=lib]'); pg.click('#libSeg [data-l=evid]'); pg.click('#btnNovAll'); pg.wait_for_selector('#novAll .warn, #novAll h3', timeout=20000)
        sw = pg.evaluate('document.documentElement.scrollWidth'); assert sw <= W, sw
        pg.screenshot(path=f'/tmp/v15lib_{W}.png', full_page=True)
        pg.click('.tab[data-v=dict]'); pg.screenshot(path=f'/tmp/v15dict_{W}.png', full_page=True)
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.screenshot(path=f'/tmp/v15dark_{W}.png', full_page=True)
        sw = pg.evaluate('document.documentElement.scrollWidth'); assert sw <= W, sw
        # migracion: un caso viejo sin fecha de ingreso la toma de su fecha
        if W == 390:
            pg.evaluate("""()=>{const cs=JSON.parse(localStorage.getItem('aac.cases'));cs.unshift({id:'viejo1',fecha:'2026-11-20T10:00:00.000Z',texto:'Paciente: Caso Viejo, 3 años. Se solicita somatropina.',ficha:{medicamento:'somatropina',edad:'3 años'},faltan:[],normas:[],tags:['hormona'],verdict:'AUT',vig:'',dict:''});localStorage.setItem('aac.cases',JSON.stringify(cs))}""")
            pg.reload(); pg.click('.list-case[data-id=viejo1]'); pg.wait_for_timeout(200)
            assert pg.input_value('#dIng') == '2026-11-20', pg.input_value('#dIng')
        # v0.18 (mejora 7): atajos de teclado
        pg.keyboard.press('Alt+2'); pg.wait_for_timeout(150); assert pg.is_visible('#v-dict'), 'Alt+2'
        pg.keyboard.press('Alt+3'); pg.wait_for_timeout(150); assert pg.is_visible('#v-mail'), 'Alt+3'
        pg.keyboard.press('Alt+4'); pg.wait_for_timeout(150); assert pg.is_visible('#v-lib'), 'Alt+4'
        pg.keyboard.press('Control+Enter'); pg.wait_for_timeout(150); assert pg.is_visible('#v-lib'), 'Ctrl+Enter fuera de Caso no hace nada'
        pg.keyboard.press('Alt+1'); pg.wait_for_timeout(150); assert pg.is_visible('#v-caso'), 'Alt+1'
        assert pg.get_attribute('.tab[data-v=caso]', 'aria-current') == 'page'
        n0 = pg.evaluate("JSON.parse(localStorage.getItem('aac.cases')||'[]').length")
        pg.fill('#txt', 'Expte. 990011. Paciente: Prueba Atajo, 2 años, peso 11 kg. Afiliado N° 99001122/01. Dx: alergia a la proteína de leche de vaca. Se solicita fórmula extensamente hidrolizada, 6 latas por mes. Dra. Inventada MN 778899.')
        pg.focus('#txt'); pg.keyboard.press('Control+Enter'); pg.wait_for_timeout(500)
        assert pg.input_value('[data-k=matricula]') == '778899', pg.input_value('[data-k=matricula]')
        assert pg.input_value('[data-k=expte]') == '990011', pg.input_value('[data-k=expte]')
        # con una ventana abierta los atajos no actúan; en un campo, Alt+número que escribe otro carácter no se toca
        pg.click('#btnCfg') if pg.locator('#btnCfg').count() else pg.evaluate("document.getElementById('dlgCfg').showModal()")
        pg.wait_for_timeout(150); pg.keyboard.press('Alt+2'); pg.wait_for_timeout(100)
        assert pg.is_visible('#v-caso'), 'Alt+2 con Ajustes abierto'
        if W == 1280: assert pg.is_visible('#kbdList') and 'Alt' in pg.inner_text('#kbdList')
        pg.keyboard.press('Escape'); pg.wait_for_timeout(150)
        prevented = pg.evaluate("(()=>{const t=document.querySelector('#txt');t.focus();const ev=new KeyboardEvent('keydown',{key:'@',code:'Digit2',altKey:true,bubbles:true,cancelable:true});t.dispatchEvent(ev);return ev.defaultPrevented})()")
        assert prevented is False and pg.is_visible('#v-caso'), 'Opción+2 (@ en Mac) no debe cambiar de pestaña'
        pg.screenshot(path=f'/tmp/v18_{W}.png', full_page=True)
        pg.close()
    # v0.19 (mejora 8): buscar en casos guardados (casos inventados)
    for W in (390, 1280):
        pg = b.new_page(viewport={'width': W, 'height': 900})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.add_init_script("""(()=>{if(sessionStorage.getItem('seed'))return;sessionStorage.setItem('seed','1');const cs=[];const V=['AUT','PAR','INF','NEG',''];
          for(let i=0;i<14;i++)cs.push({id:'r'+i,fecha:'2026-11-'+String(10+i).padStart(2,'0')+'T10:00:00.000Z',ingreso:'2026-11-'+String(10+i).padStart(2,'0'),texto:'Caso de relleno '+i+'. Se solicita fórmula aminoacídica.',ficha:{medicamento:'Fórmula aminoacídica',afiliado:'5000'+i+'/01',edad:'1 año'},faltan:[],normas:[],tags:['leche'],verdict:V[i%5]});
          cs.push({id:'viejoBuscar',fecha:'2026-10-01T10:00:00.000Z',ingreso:'2026-10-01',texto:'Paciente inventado. Se solicita dupilumab.',ficha:{medicamento:'Dupilumab',afiliado:'77.123.456/02',dx:'Dermatitis atópica severa',expte:'TR-4455'},faltan:[],normas:[],tags:['biologico'],verdict:'NEG'});
          localStorage.setItem('aac.cases',JSON.stringify(cs))})()""")
        pg.goto(f.as_uri()); pg.wait_for_timeout(300)
        assert pg.is_visible('#caseQ')
        assert pg.locator('#caseList .list-case').count() == 12
        assert 'de 15' in pg.inner_text('#caseCount'), pg.inner_text('#caseCount')
        assert pg.locator('#caseList [data-id=viejoBuscar]').count() == 0
        def q(t):
            pg.fill('#caseQ', t); pg.wait_for_timeout(250)
            return [x.get_attribute('data-id') for x in pg.locator('#caseList .list-case').all()]
        assert q('DUPILUMAB') == ['viejoBuscar']
        assert q('atopica') == ['viejoBuscar'], 'sin tildes'
        assert q('77123456') == ['viejoBuscar'], 'afiliado sin puntos'
        assert q('tr-4455') == ['viejoBuscar'], 'expediente'
        r = q('no autorizado'); assert 'viejoBuscar' in r and len(r) == 4, r
        assert q('dupilumab autorizado') == [], 'autorizado no incluye no autorizado'
        r = q('autorizado'); assert len(r) == 6 and 'viejoBuscar' not in r, r
        r = q('pide informacion'); assert len(r) == 3, r
        r = q('en curso'); assert len(r) == 2, r
        r = q('aminoacidica 50003'); assert r == ['r3'], r
        assert q('nada-que-ver-xyz') == [] and 'Ningún caso' in pg.inner_text('#caseList')
        q('dupi'); pg.click('#caseList [data-id=viejoBuscar]'); pg.wait_for_timeout(200)
        assert pg.input_value('[data-k=medicamento]') == 'Dupilumab'
        pg.focus('#caseQ'); pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
        assert pg.input_value('#caseQ') == '' and pg.locator('#caseList .list-case').count() == 12
        bb = pg.locator('#caseQ').bounding_box(); assert bb['height'] >= 44, bb
        sw = pg.evaluate('document.documentElement.scrollWidth'); assert sw <= W, sw
        q('fórmula')
        pg.locator('#recents').screenshot(path=f'/tmp/v19_{W}.png')
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.locator('#recents').screenshot(path=f'/tmp/v19dark_{W}.png')
        assert pg.evaluate("JSON.parse(localStorage.getItem('aac.cases')).length") == 15, 'la búsqueda no toca los casos'
        pg.close()
    # v0.20 (mejora 9): filtros de casos por sentido (casos inventados)
    for W in (390, 1280):
        pg = b.new_page(viewport={'width': W, 'height': 900})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.add_init_script("""(()=>{if(sessionStorage.getItem('seed'))return;sessionStorage.setItem('seed','1');const cs=[];const V=['AUT','PAR','INF',''];
          for(let i=0;i<16;i++)cs.push({id:'r'+i,fecha:'2026-11-'+String(10+i).padStart(2,'0')+'T10:00:00.000Z',ingreso:'2026-11-'+String(10+i).padStart(2,'0'),texto:'Caso de relleno '+i+'.',ficha:{medicamento:i%2?'Omalizumab':'Fórmula aminoacídica',edad:'1 año'},faltan:[],normas:[],tags:[],verdict:V[i%4]});
          cs.push({id:'sug',fecha:'2026-10-01T10:00:00.000Z',ingreso:'2026-10-01',texto:'Caso inventado.',ficha:{medicamento:'Dupilumab'},faltan:[],normas:[],tags:[],verdict:'AUT',_autoV:true});
          localStorage.setItem('aac.cases',JSON.stringify(cs))})()""")
        pg.goto(f.as_uri()); pg.wait_for_timeout(300)
        ids = lambda: [x.get_attribute('data-id') for x in pg.locator('#caseList .list-case').all()]
        cant = lambda: pg.locator('#caseSeg i').all_inner_texts()
        def cf(k):
            pg.click(f'#caseSeg [data-cf="{k}"]'); return ids()
        assert cant() == ['17', '5', '8', '4', '0'], cant()
        assert len(ids()) == 12
        r = cf('CUR'); assert len(r) == 5 and 'sug' in r, r
        assert 'En curso' in pg.inner_text('#caseList [data-id=sug]'), 'sugerido sin confirmar = en curso'
        assert pg.locator('#caseSeg [aria-pressed=true]').count() == 1
        assert '5 de 17' in pg.inner_text('#caseCount')
        r = cf('AUT'); assert len(r) == 8 and 'sug' not in r, r
        assert len(cf('INF')) == 4
        assert cf('NEG') == [] and 'No hay casos no autorizados' in pg.inner_text('#caseList')
        cf('AUT'); pg.fill('#caseQ', 'omalizumab'); pg.wait_for_timeout(250)
        assert len(ids()) == 4 and cant() == ['8', '4', '4', '0', '0'], (ids(), cant())
        cf('INF'); assert 'coincide con «omalizumab»' in pg.inner_text('#caseList')
        pg.fill('#caseQ', 'en curso'); pg.wait_for_timeout(250); cf(''); assert len(ids()) == 5 and 'sug' in ids()
        pg.fill('#caseQ', 'autorizado'); pg.wait_for_timeout(250); assert len(ids()) == 8 and 'sug' not in ids()
        pg.fill('#caseQ', ''); pg.wait_for_timeout(250)
        cf('CUR'); assert len(cf('CUR')) == 12, 'segundo toque vuelve a Todos'
        # al confirmar el sentido, el caso pasa de «En curso» a «No autorizados»
        cf('CUR'); pg.click('#caseList [data-id=sug]'); pg.click('.tab[data-v=dict]'); pg.click('.seal button[data-v=NEG]'); pg.click('.tab[data-v=caso]')
        assert 'sug' not in ids() and cant() == ['17', '4', '8', '4', '1'], (ids(), cant())
        assert cf('NEG') == ['sug']
        for bt in pg.locator('#caseSeg button').all():
            assert bt.bounding_box()['height'] >= 44
        sw = pg.evaluate('document.documentElement.scrollWidth'); assert sw <= W, sw
        cf('INF')
        pg.locator('#recents').screenshot(path=f'/tmp/v20_{W}.png')
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(300); pg.locator('#recents').screenshot(path=f'/tmp/v20dark_{W}.png')
        assert pg.evaluate("JSON.parse(localStorage.getItem('aac.cases')).length") == 17
        pg.close()
    # v0.20: el sentido que propone Claude al leer queda «sugerido» (en curso, sin fecha de resolución) hasta confirmarlo
    pg = b.new_page(viewport={'width': 390, 'height': 844})
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
    pg.add_init_script("""window.claude={use:async n=>{if(n==='sample'){const f=async()=>({text:'x'});f.json=async()=>({ficha:{medicamento:'Omalizumab',dx:'Asma grave'},sentido:'AUT',faltan:[],alertas:[],preguntas:[],resumen:'',fundamento:'Texto de prueba.'});return f}throw new Error('no')}};""")
    pg.goto(f.as_uri()); pg.wait_for_timeout(300)
    pg.fill('#txt', 'Paciente inventado, 10 años. Dx: asma grave. Se solicita omalizumab por 6 meses.')
    pg.click('#btnRead'); pg.wait_for_timeout(1200)
    c = pg.evaluate("JSON.parse(localStorage.getItem('aac.cases'))[0]")
    assert c['verdict'] == 'AUT' and c.get('_autoV') is True and not c.get('resuelto'), c
    assert 'En curso' in pg.inner_text('#caseList')
    pg.click('.tab[data-v=dict]'); assert 'sugerido por la app' in pg.inner_text('#stamp').lower()
    pg.click('.seal button[data-v=AUT]')
    c = pg.evaluate("JSON.parse(localStorage.getItem('aac.cases'))[0]")
    assert c['_autoV'] is False and c.get('resuelto'), c
    pg.close()
    # v0.21 (mejora 11): pedidos duplicados del mismo afiliado y medicamento (casos inventados)
    for W in (390, 1280):
        pg = b.new_page(viewport={'width': W, 'height': 900})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        # la semilla va con evaluate y una sola vez: en file://, add_init_script a veces ve el almacenamiento vacío al recargar y la repite
        pg.goto(f.as_uri()); pg.evaluate("""(()=>{
          const dia=n=>{const d=new Date();d.setDate(d.getDate()+n);return d.toISOString().slice(0,10)};
          const c=(id,n,f,v,o)=>Object.assign({id,fecha:dia(n)+'T10:00:00.000Z',ingreso:dia(n),texto:'Caso inventado '+id+'.',ficha:f,faltan:[],normas:[],tags:[],verdict:v||''},v?{resuelto:dia(n)}:{},o||{});
          const P='Prueba Duplicada';
          const cs=[c('vig',-40,{paciente:P,afiliado:'70.111.222/01',medicamento:'Adalimumab 40 mg, jeringa prellenada',expte:'A-5001'},'AUT',{vence:dia(140),vig:'6 meses',venceManual:true}),
           c('cur',-5,{paciente:P,afiliado:'70111222/01',medicamento:'Humira (adalimumab) jeringas'}),
           c('sug',-6,{paciente:P,afiliado:'70111222/01',medicamento:'adalimumab'},'AUT',{_autoV:true,resuelto:''}),
           c('venc',-300,{paciente:P,afiliado:'70111222/01',medicamento:'Adalimumab'},'AUT',{vence:dia(-100),venceManual:true}),
           c('otroMed',-5,{paciente:P,afiliado:'70111222/01',medicamento:'Omalizumab jeringa prellenada'}),
           c('flia',-5,{paciente:'Hermana Distinta',afiliado:'70111222/02',medicamento:'Adalimumab'}),
           c('negV',-30,{paciente:'Leche Inventada',afiliado:'80222333/01',medicamento:'fórmula extensamente hidrolizada'},'NEG'),
           c('sinNum',-3,{paciente:'Nombre Solo',medicamento:'Dupilumab'}),
           c('dniDif',-3,{paciente:'Nombre Solo',dni:'11.111.111',medicamento:'Dupilumab'})];
          localStorage.setItem('aac.cases',JSON.stringify(cs))})()""")
        pg.reload(); pg.wait_for_timeout(300)
        dup = lambda: [x.get_attribute('data-dx') for x in pg.locator('#dupBox [data-dup=no]').all()]
        def leer(t):
            pg.click('.tab[data-v=caso]'); pg.click('#btnNew'); pg.fill('#txt', t); pg.click('#btnRead'); pg.wait_for_timeout(400)
        guard = lambda: pg.evaluate("JSON.parse(localStorage.getItem('aac.cases'))")
        assert dup() == [] and 'Posible duplicado' in pg.inner_text('#caseList [data-id=cur]')
        for i in ('vig', 'venc', 'otroMed', 'flia', 'negV'): assert 'Posible duplicado' not in pg.inner_text(f'#caseList [data-id={i}]'), i
        base = 'Expte. A-6002. Paciente: Prueba Duplicada, 9 años. Afiliado N° 70111222/01.\nDx: artritis idiopática juvenil.\nSe solicita autorización de adalimumab 40 mg, 2 jeringas por mes.\nDr. Ejemplo MN 444444.'
        leer(base)
        assert sorted(dup()) == ['cur', 'sug', 'vig'], dup()
        t = pg.inner_text('#dupBox'); assert 'Posibles pedidos duplicados (3)' in t and 'vigente hasta el' in t and 'sin resolver' in t and 'mismo afiliado · mismo medicamento' in t, t
        assert pg.locator('#dupBox [data-dup=renov]').count() == 1, 'renovación solo con uno autorizado'
        for bad in ['undefined', 'NaN', '[object', 'null']: assert bad not in t, bad
        for bt in pg.locator('#dupBox button').all(): assert bt.bounding_box()['height'] >= 44
        sw = pg.evaluate('document.documentElement.scrollWidth'); assert sw <= W, sw
        pg.screenshot(path=f'/tmp/v21_{W}.png')
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(300); pg.screenshot(path=f'/tmp/v21dark_{W}.png'); pg.evaluate("delete document.documentElement.dataset.theme")
        # también se ve en Dictamen y en la revisión del correo; el sentido no cambia solo
        pg.click('.tab[data-v=dict]'); assert 'duplicados (3)' in pg.inner_text('#solveBox')
        sw = pg.evaluate('document.documentElement.scrollWidth'); assert sw <= W, sw
        pg.click('.tab[data-v=mail]'); pg.wait_for_timeout(150); assert '3 posibles pedidos duplicados' in pg.inner_text('#mailCheck'), pg.inner_text('#mailCheck')
        pg.click('.tab[data-v=caso]'); cid = pg.evaluate('aacCur().id'); assert pg.evaluate('aacCur().verdict') == ''
        # descartar, marcar renovación y abrir el otro
        pg.click('#dupBox [data-dup=no][data-dx=sug]'); pg.wait_for_timeout(150); assert sorted(dup()) == ['cur', 'vig']
        pg.click('#dupBox [data-dup=renov]'); pg.wait_for_timeout(150); assert dup() == ['cur']
        c = [x for x in guard() if x['id'] == cid][0]; assert c['prev'] == 'vig' and c['renov']['vig'] == '6 meses' and c['dupNo'] == ['sug'], c
        assert 'Renovación: el pedido anterior' in pg.input_value('#dText') and 'Renovación del pedido del' in pg.inner_text('#ficha')
        pg.click('#btnRead'); pg.wait_for_timeout(400); assert dup() == ['cur'], 'releer no vuelve a avisar lo descartado'
        pg.click('#dupBox [data-dup=ver]'); pg.wait_for_timeout(200); assert pg.evaluate('aacCur().id') == 'cur' and cid in dup()
        pg.reload(); pg.wait_for_timeout(300); pg.click(f'#caseList [data-id="{cid}"]'); pg.wait_for_timeout(200); assert dup() == ['cur'], 'el descarte queda guardado'
        # no autorizado reciente y otra fórmula
        leer('Paciente: Leche Inventada, 5 meses. Afiliado N° 80222333/01.\nDx: APLV.\nSe solicita fórmula a base de aminoácidos, 8 latas por mes.\nDr. Ejemplo MN 444444.')
        assert dup() == ['negV'] and 'reconsideración' in pg.inner_text('#dupBox') and 'otra leche medicamentosa' in pg.inner_text('#dupBox')
        # sin número de afiliado: por nombre, con aviso; el DNI distinto separa
        leer('Paciente: Nombre Solo, 12 años. DNI 22.222.222.\nDx: dermatitis atópica.\nSe solicita dupilumab.\nDr. Ejemplo MN 444444.')
        assert dup() == ['sinNum'] and 'confirmá el número de afiliado' in pg.inner_text('#dupBox'), dup()
        # otro medicamento u otro familiar: no avisa
        leer('Paciente: Hermana Distinta, 12 años. Afiliado N° 70111222/02.\nDx: asma grave.\nSe solicita mepolizumab jeringa prellenada.\nDr. Ejemplo MN 444444.')
        assert dup() == [] and not pg.inner_text('#dupBox').strip()
        pg.click('#btnNew'); assert dup() == []
        ids = [x['id'] for x in guard()]; assert len(ids) == 13 and len(set(ids)) == 13, ids
        # renovación armada desde el caso: al pegar el pedido con su expediente sigue siendo el mismo caso y no se avisa
        pg.evaluate("(()=>{const L=JSON.parse(localStorage.getItem('aac.cases')).filter(c=>c.id==='vig');L[0].texto=" + repr(base.replace('A-6002', 'A-5001')) + ";localStorage.setItem('aac.cases',JSON.stringify(L))})()")
        pg.reload(); pg.wait_for_timeout(300); pg.click('#caseList [data-id=vig]'); pg.click('#btnRenew'); pg.wait_for_timeout(200); assert dup() == []
        pg.fill('#txt', base.replace('A-6002', 'A-7003')); pg.click('#btnRead'); pg.wait_for_timeout(400)
        assert len(guard()) == 2 and pg.input_value('[data-k=expte]') == 'A-7003' and dup() == [] and pg.is_hidden('#splitNote'), [x['ficha'] for x in guard()]
        # pero otro expediente sobre un caso ya numerado sigue separándose, y se avisa
        pg.fill('#txt', base.replace('A-6002', 'A-8004')); pg.click('#btnRead'); pg.wait_for_timeout(400)
        assert len(guard()) == 3 and pg.is_visible('#splitNote') and len(dup()) == 2, dup()
        pg.close()
    # v0.22 (mejora 12): resultado en grande en Caso cuando está resuelto (casos inventados)
    for W, H in [(390, 844), (1280, 900)]:
        ctx = b.new_context(viewport={'width': W, 'height': H}, timezone_id='America/Argentina/Buenos_Aires')
        pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.clock.install(time='2026-12-11T01:30:00Z')  # 22:30 del 10/12 en Buenos Aires
        pg.goto(f.as_uri())
        guard = lambda: pg.evaluate("JSON.parse(localStorage.getItem('aac.cases')||'[]')")
        ver = lambda: pg.inner_text('#verBox') if pg.is_visible('#verBox') else ''
        ped = 'Expte. N° A-9101. Paciente: Prueba Inventada, 12 años. Afiliado N° 70999888/01.\nDx: asma grave.\nSe solicita mepolizumab jeringa prellenada, por 6 meses.\nDr. Ejemplo MN 444444.'
        pg.fill('#txt', ped); pg.click('#btnRead'); pg.clock.run_for(500)
        assert ver() == '', 'sin resolver no se muestra'
        pg.evaluate("(()=>{const L=JSON.parse(localStorage.getItem('aac.cases'));Object.assign(L[0],{verdict:'PAR',_autoV:true});localStorage.setItem('aac.cases',JSON.stringify(L))})()")
        pg.reload(); pg.click('#caseList [data-id]'); pg.clock.run_for(300); assert ver() == '', 'sugerido no es resuelto'
        pg.click('.tab[data-v=dict]'); pg.click('.seal button[data-v=INF]'); pg.click('.tab[data-v=caso]'); pg.clock.run_for(300)
        t = ver(); assert 'SOLICITO INFORMACIÓN' in t and 'Pedido el 10/12/2026' in t and 'COMPLEMENTARIA' not in t and 'Falta:' in t and 'Vence' not in t, t
        # llega la información cinco días después: la resolución y el vencimiento corren desde el cambio
        pg.clock.set_system_time('2026-12-15T15:00:00Z')
        pg.click('.tab[data-v=dict]'); pg.click('.seal button[data-v=PAR]')
        pg.fill('#cCant', '1 jeringa por mes'); pg.fill('#cVig', '6 meses'); pg.fill('#cCond', 'Control <b>clínico</b> a los 3 meses'); pg.press('#cCond', 'Tab')
        pg.click('.tab[data-v=caso]'); pg.clock.run_for(300)
        t = ver(); assert 'AUTORIZO CON CONDICIONES' in t and 'Resuelto el 15/12/2026 · en 5 días' in t and 'mepolizumab' in t and '1 jeringa por mes · Vigencia: 6 meses' in t and 'Vence el 15/06/2027' in t and 'Condiciones: Control <b>clínico</b>' in t and 'A-9101' in t, t
        for bad in ['undefined', 'NaN', '[object', 'null']: assert bad not in t, bad
        assert pg.locator('#verBox .stamp b').bounding_box()['y'] < H / 2 and pg.evaluate("parseFloat(getComputedStyle(document.querySelector('#verBox .stamp b')).fontSize)") >= 28
        for bt in pg.locator('#verBox button').all(): assert bt.bounding_box()['height'] >= 44
        sw = pg.evaluate('document.documentElement.scrollWidth'); assert sw <= W, sw
        pg.evaluate('scrollTo(0,0)'); pg.screenshot(path=f'/tmp/v22_{W}.png')
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.clock.run_for(300); pg.screenshot(path=f'/tmp/v22dark_{W}.png'); pg.evaluate("delete document.documentElement.dataset.theme")
        # tocar el mismo sentido otro día no mueve la fecha
        pg.clock.set_system_time('2026-12-20T15:00:00Z'); pg.click('#verBox [data-go=dict]'); assert pg.is_visible('#dText')
        pg.click('.seal button[data-v=PAR]'); pg.click('.tab[data-v=caso]'); pg.clock.run_for(300); assert 'Resuelto el 15/12/2026' in ver(), ver()
        pg.click('#verBox [data-go=mail]'); assert pg.is_visible('#mBody'); pg.click('.tab[data-v=caso]')
        # al pegar otro caso se oculta; si se vuelve al texto original, reaparece; releer no lo pierde
        otro = ped.replace('70999888/01', '70111000/01').replace('A-9101', 'A-9102').replace('Prueba Inventada', 'Otra Inventada')
        pg.fill('#txt', otro); pg.clock.run_for(400); assert ver() == '', 'otro texto'
        pg.fill('#txt', ped); pg.clock.run_for(400); assert 'AUTORIZO' in ver()
        pg.fill('#txt', otro); pg.click('#btnRead'); pg.clock.run_for(500); assert ver() == '' and len(guard()) == 2
        pg.locator('#caseList [data-id]').nth(1).click(); pg.clock.run_for(300); assert 'A-9101' in ver()
        pg.clock.set_system_time('2027-07-01T15:00:00Z'); pg.reload(); pg.locator('#caseList [data-id]').nth(1).click(); pg.clock.run_for(300); assert 'Venció el 15/06/2027' in ver(), ver()
        pg.click('.tab[data-v=dict]'); pg.click('.seal button[data-v=NEG]'); pg.click('.tab[data-v=caso]'); pg.clock.run_for(300)
        t = ver(); assert 'NO AUTORIZO' in t and 'Alternativa propuesta: Control' in t and 'Venc' not in t and 'jeringa por mes' not in t, t
        pg.click('#btnRenew'); pg.clock.run_for(300); assert ver() == '', 'la renovación arranca sin resolver'
        pg.click('#btnNew'); assert ver() == ''
        ctx.close()
    # v0.23 (mejora 13): guardia corta, caso + sentido + correo en una sola pantalla (casos inventados)
    for W, H in [(390, 844), (1280, 900)]:
        ctx = b.new_context(viewport={'width': W, 'height': H}, timezone_id='America/Argentina/Buenos_Aires')
        pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.goto(f.as_uri())
        # un caso guardado antes de la versión no se pierde al activar el modo
        pg.evaluate("localStorage.setItem('aac.cases',JSON.stringify([{id:'old1',fecha:'2026-11-30T10:00:00Z',texto:'Paciente: Vieja Inventada. Afiliado N° 10000001/01. Dx: AME. Se solicita nusinersen.',ficha:{medicamento:'nusinersen',afiliado:'10000001/01'},tags:['epf'],faltan:[],normas:[],verdict:'AUT',cant:'1 vial',vig:'4 meses'}]))")
        pg.reload(); pg.wait_for_timeout(400)  # que termine la animación de entrada antes de medir
        assert not pg.is_visible('#qBox') and pg.get_attribute('#btnQuick', 'aria-pressed') == 'false'
        assert pg.locator('#btnQuick').bounding_box()['height'] >= 44
        pg.click('#btnQuick'); pg.wait_for_timeout(100)
        assert pg.get_attribute('#btnQuick', 'aria-pressed') == 'true' and pg.evaluate("JSON.parse(localStorage.getItem('aac.cfg')).quick") is True
        for sel in ['#btnRead', '#btnPract', '#btnPrompt', '#ficha']: assert not pg.is_visible(sel), sel
        assert pg.is_visible('#btnSolve') and pg.is_visible('#txt') and pg.is_visible('#recents')
        ped = 'Expte. N° G-2301. Paciente: Guardia Inventada, 9 años. Afiliado N° 70555444/01.\nDx: artritis idiopática juvenil poliarticular.\nSe solicita adalimumab jeringa prellenada, 2 por mes, por 6 meses.\nDr. Ejemplo MN 555555.'
        pg.fill('#txt', ped); pg.click('#btnSolve'); pg.wait_for_selector('#qBox .q', timeout=20000); pg.wait_for_timeout(300)
        pg.wait_for_function("document.querySelector('#qBox').innerText.includes('Sugerido por la app')", timeout=20000)  # la sugerencia llega después de PubMed (sin red tarda)
        assert pg.is_visible('#v-caso') and not pg.is_visible('#v-dict'), 'se queda en Caso'
        q = pg.inner_text('#qBox'); assert 'adalimumab' in q and 'Af. 70555444/01' in q and 'Expte. G-2301' in q and 'Sentido' in q and 'Correo' in q, q
        assert 'Sugerido por la app' in q and 'El sentido lo sugirió la app' in q, q
        for bt in pg.locator('#qBox button, #qBox a.btn').all(): assert bt.bounding_box()['height'] >= 44
        sw = pg.evaluate('document.documentElement.scrollWidth'); assert sw <= W, sw
        # copiar con puntos pendientes pide un segundo toque
        pg.evaluate("window._cp=[];navigator.clipboard.writeText=async t=>{window._cp.push(t)};0")
        pg.click('#qCopy'); pg.wait_for_timeout(100); assert pg.evaluate('window._cp.length') == 0
        # confirmar el sentido y cargar cantidad, vigencia y condiciones desde esta pantalla
        pg.click('#qBox [data-qv=PAR]'); pg.wait_for_timeout(100)
        assert pg.evaluate('aacCur().verdict') == 'PAR' and 'Sugerido por la app' not in pg.inner_text('#qBox')
        pg.fill('#qCant', '2 jeringas por mes'); pg.press('#qCant', 'Tab'); pg.wait_for_timeout(100)
        assert pg.evaluate("document.activeElement.id") == 'qVig', pg.evaluate("document.activeElement.id")
        pg.keyboard.type('6 meses'); pg.press('#qVig', 'Tab'); pg.fill('#qCond', 'Control <b>reumatológico</b> trimestral'); pg.press('#qCond', 'Tab'); pg.wait_for_timeout(150)
        body = pg.inner_text('#qBody'); assert 'Resultado: AUTORIZO CON CONDICIONES' in body and '2 jeringas por mes' in body and 'Control <b>reumatológico</b>' in body, body
        for bad in ['undefined', 'NaN', '[object', 'null']: assert bad not in pg.inner_text('#qBox'), bad
        L = pg.evaluate("JSON.parse(localStorage.getItem('aac.cases'))"); c = [x for x in L if x.get('ficha', {}).get('expte') == 'G-2301'][0]
        assert c['cant'] == '2 jeringas por mes' and c['vig'] == '6 meses' and c['verdict'] == 'PAR' and not c.get('_autoV'), c
        assert any(x['id'] == 'old1' for x in L), 'el caso viejo sigue'
        # el dictamen de la pestaña quedó igual
        pg.click('#qBox [data-go=dict]'); assert pg.input_value('#cCant') == '2 jeringas por mes' and 'AUTORIZA CON CONDICIONES' in pg.input_value('#dText')
        assert pg.get_attribute('.seal button[data-v=PAR]', 'aria-pressed') == 'true'
        pg.click('.tab[data-v=caso]'); pg.wait_for_timeout(100)
        pg.click('#qCopy'); pg.wait_for_timeout(100)
        if pg.evaluate('window._cp.length') == 0: pg.click('#qCopy'); pg.wait_for_timeout(100)
        cp = pg.evaluate('window._cp[0]'); assert cp.startswith('Para:') and 'Asunto: Auditoría AC · Expte. G-2301' in cp and 'AUTORIZO CON CONDICIONES' in cp, cp[:300]
        assert pg.get_attribute('#qBox [data-qv=PAR]', 'aria-pressed') == 'true' and pg.get_attribute('#qBox [data-qv=AUT]', 'aria-pressed') == 'false'
        pg.evaluate('scrollTo(0,0)'); pg.screenshot(path=f'/tmp/v23_{W}.png', full_page=True)
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(100); pg.screenshot(path=f'/tmp/v23dark_{W}.png', full_page=True); pg.evaluate("delete document.documentElement.dataset.theme")
        # pedir información: sin cantidad ni vigencia, con aclaración
        pg.click('#qBox [data-qv=INF]'); pg.wait_for_timeout(100); assert not pg.is_visible('#qCant') and 'Aclaración para el prescriptor' in pg.inner_text('#qBox')
        # otro texto pegado oculta el cuadro; se recuerda al recargar
        pg.fill('#txt', ped.replace('70555444/01', '70111222/01').replace('G-2301', 'G-2302')); pg.wait_for_timeout(400); assert not pg.is_visible('#qBox')
        pg.reload(); assert pg.get_attribute('#btnQuick', 'aria-pressed') == 'true' and not pg.is_visible('#ficha')
        pg.locator('#caseList [data-id]').first.click(); pg.wait_for_timeout(200); assert pg.is_visible('#qBox') and 'G-2301' in pg.inner_text('#qBox')
        # apagarlo vuelve a la vista completa
        pg.click('#btnQuick'); pg.wait_for_timeout(100); assert not pg.is_visible('#qBox') and pg.is_visible('#ficha') and pg.is_visible('#btnRead')
        ctx.close()
    # v0.30 (mejora 22): dosis por peso contra la posología pegada (texto y valores inventados)
    PRO = 'Posología (texto inventado para la prueba).\nNiños de 2 a 11 años: 10 a 15 mg/kg por toma cada 12 horas.\nLa dosis máxima es de 600 mg por día.\nAdultos: 400 mg cada 12 horas.'
    for W in [390, 1280]:
        pg = b.new_page(viewport={'width': W, 'height': 900})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.goto(f.as_uri())
        pg.fill('#txt', 'Paciente: Dosis Inventada, 8 años, peso 25 kg. Afiliado N° 99887766/01.\nDx: artritis idiopática juvenil.\nSe solicita droga inventada 300 mg cada 12 h por 6 meses.\nDr. Ejemplo MN 121212.')
        pg.click('#btnRead'); pg.wait_for_timeout(300); pg.click('.tab[data-v=dict]'); pg.wait_for_timeout(200)
        assert pg.is_visible('#dosCard') and not pg.is_visible('#latCard')
        assert (pg.input_value('#dsInd'), pg.input_value('#dsPeso'), pg.input_value('#dsFreq')) == ('300 mg', '25', '12')
        assert pg.inner_text('#dsN') == '12 mg/kg' and '24 mg/kg por día · 600 mg por día' in pg.inner_text('#dsSum'), pg.inner_text('#dsOut')
        assert not pg.is_visible('#btnDsAI'), 'sin Claude no hay comparar con Claude'
        pg.fill('#dsPro', PRO); pg.press('#dsPro', 'Tab'); pg.wait_for_timeout(150); o = pg.inner_text('#dsOut')
        assert 'Dentro de 10 a 15 mg/kg por toma' in o and 'No supera el máximo de 600 mg por día' in o and 'Adultos' not in o, o
        assert pg.locator('#dsOut mark').count() == 1
        d = pg.input_value('#dText'); assert 'Control de dosis' not in d, 'solo entra al tocar Usar en el dictamen'
        pg.click('#btnDsUse'); pg.wait_for_timeout(150); d = pg.input_value('#dText')
        assert 'Control de dosis por peso: indicada 300 mg cada 12 h, con 25 kg (12 mg/kg por toma · 24 mg/kg por día · 600 mg por día)' in d and 'queda dentro de ese rango' in d, d
        assert pg.get_attribute('#btnDsUse', 'aria-pressed') == 'true'
        bb = pg.locator('#btnDsUse').bounding_box(); assert bb['height'] >= 44, bb
        # por encima: 450 mg → 18 mg/kg y 900 mg/día
        pg.fill('#dsInd', '450 mg'); pg.press('#dsInd', 'Tab'); pg.wait_for_timeout(150); o = pg.inner_text('#dsOut')
        assert 'Por encima de 10 a 15 mg/kg por toma' in o and 'Supera el máximo de 600 mg por día: indicada 900 mg por día' in o, o
        assert 'queda por encima de ese rango' in pg.input_value('#dText')
        # indicación por kilo: total por toma con el peso
        pg.fill('#dsInd', '10 mg/kg'); pg.press('#dsInd', 'Tab'); pg.wait_for_timeout(150); o = pg.inner_text('#dsOut')
        assert pg.inner_text('#dsN') == '10 mg/kg' and '250 mg por toma con 25 kg' in o and '500 mg por día' in o and 'Dentro de 10 a 15' in o, o
        # por m²: no se calcula
        pg.fill('#dsInd', '100 mg/m2'); pg.press('#dsInd', 'Tab'); pg.wait_for_timeout(150); assert 'superficie corporal' in pg.inner_text('#dsOut')
        pg.fill('#dsInd', '10 mg/kg'); pg.press('#dsInd', 'Tab'); pg.wait_for_timeout(150)
        for bad in ['undefined', 'NaN', '[object']: assert bad not in pg.inner_text('#dsOut') + pg.input_value('#dText'), bad
        assert pg.evaluate('document.documentElement.scrollWidth') == W
        pg.locator('#dosCard').screenshot(path=f'/tmp/v30_{W}.png')
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(100); pg.locator('#dosCard').screenshot(path=f'/tmp/v30dark_{W}.png'); pg.evaluate("delete document.documentElement.dataset.theme")
        # se guarda y sobrevive a recargar; tocarlo de nuevo lo saca del dictamen
        pg.reload(); pg.wait_for_timeout(300)
        if not pg.is_visible('#dosCard'):
            pg.click('.tab[data-v=caso]'); pg.locator('#caseList [data-id]').first.click(); pg.wait_for_timeout(200); pg.click('.tab[data-v=dict]'); pg.wait_for_timeout(150)
        assert pg.input_value('#dsInd') == '10 mg/kg' and PRO.split('\n')[1] in pg.input_value('#dsPro') and 'Control de dosis' in pg.input_value('#dText')
        pg.click('#btnDsUse'); pg.wait_for_timeout(150); assert 'Control de dosis' not in pg.input_value('#dText')
        # un caso de leche muestra latas y no dosis
        pg.click('.tab[data-v=caso]'); pg.click('#btnNew'); pg.fill('#txt', 'Paciente: Leche Dosis, 5 meses, peso 6 kg. Afiliado N° 80222999/01.\nDx: APLV.\nSe solicita fórmula a base de aminoácidos, 8 latas por mes.\nDr. Ejemplo MN 444445.')
        pg.click('#btnRead'); pg.wait_for_timeout(300); pg.click('.tab[data-v=dict]'); pg.wait_for_timeout(150)
        assert pg.is_visible('#latCard') and not pg.is_visible('#dosCard')
        pg.close()
    # v0.30 con Claude simulado: la cita se verifica contra el texto pegado
    for cita, ok in [('Niños de 2 a 11 años: 10 a 15 mg/kg por toma cada 12 horas.', True), ('Niños: hasta 20 mg/kg por toma.', False)]:
        pg = b.new_page(viewport={'width': 390, 'height': 844})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.add_init_script("window._ds=[];window.claude={use:async n=>{if(n==='sample'){const f=async()=>({text:''});f.json=async(p)=>{window._ds.push(p);return {estado:'dentro del rango',cita:%s,cuenta:'300 mg / 25 kg = 12 mg/kg',dudas:['Confirmar que la indicación es la aprobada']}};return f}if(n==='tts')return {speak:async()=>{},stop(){},pause(){},resume(){}};throw new Error('no')}};" % repr(cita).replace("'", '"'))
        pg.goto(f.as_uri())
        pg.fill('#txt', 'Paciente: Dosis Claude, 8 años, peso 25 kg. Afiliado N° 99887755/01.\nDx: artritis idiopática juvenil.\nSe solicita droga inventada 300 mg cada 12 h.\nDr. Ejemplo MN 121213.')
        pg.click('#btnRead'); pg.wait_for_timeout(600); pg.click('.tab[data-v=dict]'); pg.wait_for_timeout(200)
        pg.fill('#dsPro', PRO); pg.press('#dsPro', 'Tab'); pg.wait_for_timeout(150)
        pg.click('#btnDsAI'); pg.wait_for_selector('#dsAI', timeout=5000); a = pg.inner_text('#dsAI')
        pr = pg.evaluate('window._ds[window._ds.length-1]'); assert 'SOLO ese texto' in pr and 'Dosis Claude' not in pr and '12 mg/kg por toma' in pr, pr[:500]
        if ok:
            assert 'la dosis queda dentro del rango' in a and 'Confirmar que la indicación' in a, a
            pg.click('#btnDsUse'); pg.wait_for_timeout(150); assert 'Según el prospecto aprobado («Niños de 2 a 11 años' in pg.input_value('#dText')
        else:
            assert 'no uses esta comparación' in a, a
            pg.click('#btnDsUse'); pg.wait_for_timeout(150); d = pg.input_value('#dText'); assert 'Según el prospecto' not in d and 'queda dentro de ese rango' in d, d
        pg.fill('#dsPeso', '30'); pg.wait_for_timeout(100); assert not pg.is_visible('#dsAI'), 'cambiar un dato borra la comparación vieja'
        pg.close()
    # 1 con Claude simulado: la foto se transcribe y las dudas quedan marcadas
    pg = b.new_page(viewport={'width': 390, 'height': 844})
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
    pg.add_init_script("""window.claude={use:async n=>{if(n==='sample'){const f=async(p,o)=>{if(o&&o.images)return {text:'ORDEN MÉDICA\\nPaciente: Ana [¿Ruiz?] Inventada, 10 años. Afiliado N° 33333333/01.\\nDx: asma grave alérgica.\\nSe solicita omalizumab [ilegible] por 6 meses.\\nDr. Ejemplo MN 333334.'};return {text:'omalizumab asthma'}};f.json=async()=>{throw new Error('sin red')};return f}if(n==='tts')return {speak:async()=>{},stop(){},pause(){},resume(){}};throw new Error('no')}};""")
    pg.goto(f.as_uri())
    pg.set_input_files('#file', [{'name': 'receta-manuscrita.jpg', 'mimeType': 'image/jpeg', 'buffer': PNG}])
    pg.wait_for_selector('#btnDuda', timeout=10000)
    assert 'Listo · 2 dudas' in pg.inner_text('#docs'), pg.inner_text('#docs')
    pg.click('#btnDuda'); sel = pg.evaluate("(()=>{const t=document.querySelector('#txt');return t.value.slice(t.selectionStart,t.selectionEnd)})()"); assert sel == '[¿Ruiz?]', sel
    pg.click('#btnSolve'); pg.wait_for_selector('#solveBox .solve', timeout=20000)
    assert 'lecturas dudosas del manuscrito' in pg.inner_text('#solveBox'), pg.inner_text('#solveBox')[:400]
    pg.click('.tab[data-v=caso]'); assert '2 lecturas dudosas' in pg.inner_text('#ficha')
    pg.screenshot(path='/tmp/v15claude_390.png', full_page=True)
    pg.close()
    # v0.31 (mejora 23): de dónde salió cada dato de la ficha
    for W in (390, 1280):
        pg = b.new_page(viewport={'width': W, 'height': 900})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.goto(f.as_uri() + '#demo'); pg.click('#btnRead'); pg.wait_for_timeout(300)
        assert not pg.is_visible('#srcBox')
        pg.click('#srcDet summary'); pg.wait_for_timeout(150)
        mk = pg.evaluate("Object.fromEntries([...document.querySelectorAll('#srcBox mark')].map(m=>[m.dataset.src,m.textContent]))")
        assert mk.get('peso') == '6,8 kg' and mk.get('afiliado') == '12345678/01' and mk.get('matricula') == '123456', mk
        assert mk.get('cantidad') == '8 latas por mes' and mk.get('duracion') == '6 meses' and mk.get('edad') == '7 meses', mk
        assert mk.get('medicamento', '').startswith('fórmula a base de aminoácidos'), mk
        assert pg.locator('#srcMiss').count() == 0
        pg.click('[data-k=edad]'); pg.wait_for_timeout(100)
        assert pg.locator('#srcBox mark.cur').count() == 1 and pg.get_attribute('#srcBox mark.cur', 'data-src') == 'edad'
        assert pg.inner_text('#srcInfo') == 'Edad: «7 meses»', pg.inner_text('#srcInfo')
        pg.click('#srcBox mark[data-src=matricula]'); pg.wait_for_timeout(100)
        assert pg.evaluate('document.activeElement.dataset.k') == 'matricula'
        # dato corregido a mano: queda sin origen
        pg.fill('[data-k=plan]', 'Otro plan'); pg.wait_for_timeout(400)
        assert 'Plan' in pg.inner_text('#srcMiss') and pg.locator('#srcBox mark[data-src=plan]').count() == 0, pg.inner_text('#srcMiss')
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(80); pg.locator('#srcDet').screenshot(path=f'/tmp/v31dark_{W}.png')
        assert pg.evaluate('document.documentElement.scrollWidth') == W
        # fecha de nacimiento en otro formato, CIE sin punto y edad calculada
        pg.click('#btnNew'); pg.fill('#txt', 'Apellido y nombre: Fecha Prueba. F. Nac. 3-5-21. Peso 12 kg. Afiliado N° 70000111/01.\nDx: fibrosis quística. CIE-10: E849.\nSe solicita droga inventada por 6 meses.\nDr. Ejemplo MN 555556.')
        pg.click('#btnRead'); pg.wait_for_timeout(300)
        assert pg.is_visible('#srcBox'), 'queda abierto en el caso siguiente'
        mk = pg.evaluate("Object.fromEntries([...document.querySelectorAll('#srcBox mark')].map(m=>[m.dataset.src,m.textContent]))")
        assert mk.get('fnac') == '3-5-21' and mk.get('cie') == 'E849' and mk.get('peso') == '12 kg', mk
        assert 'calculada desde la fecha de nacimiento' in pg.inner_text('#srcMiss'), pg.inner_text('#srcMiss')
        pg.close()
    # v0.32 (mejora 24): receta con más de 30 días (Decreto 98/2023, Anexo, art. 1, inc. 3)
    for W in (390, 1280):
        pg = b.new_page(viewport={'width': W, 'height': 900})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.goto(f.as_uri())
        for txt, exp in [('Fecha de receta: 01/10/2026', '01/10/2026'), ('Receta del 3 de noviembre de 2026.', '03/11/2026'),
                         ('Fecha de prescripción: 20/11/2026\nFecha de inicio de vigencia: 2026-12-01', '01/12/2026'),
                         ('Rp/ droga inventada\nFecha: 05/12/26', '05/12/2026'), ('Pedido de droga inventada\nFecha: 05/12/26', ''),
                         ('Fecha de nacimiento: 01/01/2020. Rp/ droga', ''), ('Receta de Humira x 2. Fecha de emisión 10/12/2026', '10/12/2026'),
                         ('Receta de fecha 31-10-2026', '31/10/2026'), ('Fecha de receta: 31/02/2026', '')]:
            got = pg.evaluate('t=>readRx(t)', txt); assert got == exp, (txt, got)
        r = pg.evaluate("rxInfo({ficha:{frec:'01/11/2026'},ingreso:'2026-12-01'})"); assert r['days'] == 30 and not r['old'] and r['until'] == '2026-12-01', r
        r = pg.evaluate("rxInfo({ficha:{frec:'31/10/2026'},ingreso:'2026-12-01'})"); assert r['days'] == 31 and r['old'], r
        assert pg.evaluate("rxInfo({ficha:{frec:''}})") is None and pg.evaluate("rxAlert({ficha:{frec:'15/11/2026'},ingreso:'2026-12-01'})") == ''
        assert 'Decreto 98/2023' in pg.evaluate("rxAlert({ficha:{frec:'15/10/2026'},ingreso:'2026-12-01'})")
        pg.fill('#txt', 'Paciente: Receta Vieja. Edad: 9 años. Peso 30 kg. Afiliado N° 70000222/01.\nDx: asma grave. CIE-10: J45.5.\nSe solicita droga inventada 1 frasco por mes, por 6 meses.\nDr. Ejemplo MN 555557.\nFecha de receta: 02/01/2020')
        pg.click('#btnRead'); pg.wait_for_timeout(400)
        assert pg.input_value('[data-k=frec]') == '02/01/2020'
        assert 'Vencida al ingreso' in pg.inner_text('#frecHint') and 'Vale hasta 01/02/2020' in pg.inner_text('#frecHint'), pg.inner_text('#frecHint')
        assert pg.get_attribute('#frecHint a', 'href').endswith('/380005/texto')
        assert 'Una receta de medicamentos vale 30 días corridos' in pg.inner_text('#ficha')
        assert 'Receta vigente: la presentada tenía' in pg.inner_text('#ficha')
        sg = pg.evaluate('suggest(aacC())'); assert sg['v'] == 'INF' and any('Receta vigente' in x for x in sg['falta']), sg
        assert pg.evaluate("(()=>{const c=aacC();c.verdict='AUT';c._autoV=false;return mailChecks().some(x=>!x.ok&&/receta tenía/.test(x.t))})()")
        pg.screenshot(path=f'/tmp/v32_{W}.png', full_page=True)
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(80); pg.screenshot(path=f'/tmp/v32dark_{W}.png', full_page=True); pg.evaluate("delete document.documentElement.dataset.theme")
        assert pg.evaluate('document.documentElement.scrollWidth') == W
        hoy = pg.evaluate("(()=>{const d=new Date();return String(d.getDate()).padStart(2,'0')+'/'+String(d.getMonth()+1).padStart(2,'0')+'/'+d.getFullYear()})()"); pg.fill('[data-k=frec]', hoy); pg.wait_for_timeout(100)
        h = pg.inner_text('#frecHint'); assert 'Vencida' not in h and '0 días al ingreso' in h, h
        assert pg.evaluate("(()=>{const c=aacC();return mailChecks().some(x=>x.ok&&x.t==='Receta vigente al ingreso')})()")
        pg.fill('[data-k=frec]', '40/01/2020'); pg.wait_for_timeout(100); assert 'no reconocida' in pg.inner_text('#frecHint')
        pg.fill('[data-k=frec]', '02/01/2020'); pg.wait_for_timeout(500)
        pg.reload(); pg.wait_for_timeout(300)
        if pg.locator('[data-k=frec]').count() == 0: pg.locator('#caseList [data-id]').first.click(); pg.wait_for_timeout(200)
        assert pg.input_value('[data-k=frec]') == '02/01/2020'
        # renovación: la fecha de receta queda en blanco
        pg.evaluate("(()=>{const c=aacC();c.verdict='AUT';c._autoV=false;c.resuelto=c.ingreso;renderFicha()})()"); pg.click('#btnRenew'); pg.wait_for_timeout(200)
        assert pg.evaluate("aacC().ficha.frec") == '' and pg.evaluate("aacC().ficha.paciente") == 'Receta Vieja'
        # sin fecha de receta: nada nuevo
        pg.click('#btnNew'); pg.fill('#txt', 'Paciente: Sin Fecha. Edad: 5 años. Dx: asma. Se solicita droga inventada por 3 meses. Dr. Ejemplo MN 555558.'); pg.click('#btnRead'); pg.wait_for_timeout(300)
        assert pg.input_value('[data-k=frec]') == '' and 'Receta vigente' not in pg.inner_text('#ficha') and pg.inner_text('#frecHint') == ''
        pg.close()
    # v0.33 (mejora 25): firma, sello y matrícula (Ley 27.553, art. 5)
    for W in (390, 1280):
        pg = b.new_page(viewport={'width': W, 'height': 900})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.goto(f.as_uri())
        for txt, exp in [('Firmado digitalmente por Dr. Ejemplo', 'Firma digital'), ('Receta sin firma', 'Sin firma'), ('[firma y sello]', 'Firmada, con sello'),
                         ('Firma y sello del médico: ________', ''), ('No está firmada y sin sello', 'Sin firma ni sello'), ('Firmada, sin sello', 'Firmada, sin sello'),
                         ('Receta con firma electrónica', 'Firma electrónica'), ('Pedido de droga inventada', ''), ('Firma manuscrita. Sello MN 555555', 'Firma manuscrita, con sello')]:
            got = pg.evaluate('t=>readFirma(t)', txt); assert got == exp, (txt, got)
        fi = lambda v, m='1': pg.evaluate("([v,m])=>firmaInfo({ficha:{firma:v,matricula:m,medico:'Dr. X'}})", [v, m])
        assert fi('Firma manuscrita, con sello') == {'firma': True, 'sello': True, 'mat': True, 'med': True}
        assert fi('sin firma ni sello')['firma'] is False and fi('sin firma ni sello')['sello'] is False and fi('xx')['firma'] is None
        assert len(pg.evaluate("firmaAlert({ficha:{firma:'Firma digital',matricula:'1',medico:'Dr. X'}})")) == 0
        al = pg.evaluate("firmaAlert({ficha:{firma:'Sin firma',matricula:'',medico:'Dr. X'}})"); assert len(al) == 2 and 'Ley 27.553, art. 5' in al[0] and 'No figura la matrícula' in al[1], al
        assert pg.evaluate("firmaAlert({ficha:{firma:''},alertas:['Prescriptor sin matrícula']})") == []
        # receta sin firma y sin matrícula
        pg.fill('#txt', 'Paciente: Firma Faltante. Edad: 7 años. Peso 22 kg. Afiliado N° 70000333/01.\nDx: asma grave. CIE-10: J45.5.\nSe solicita droga inventada 1 frasco por mes, por 6 meses.\nDr. Ejemplo Sinmat.\nReceta sin firma ni sello.')
        pg.click('#btnRead'); pg.wait_for_timeout(400)
        assert pg.input_value('[data-k=firma]') == 'Sin firma ni sello', pg.input_value('[data-k=firma]')
        h = pg.inner_text('#firmaHint'); assert 'Sin firma' in h and 'falta la matrícula' in h and 'sin sello' in h, h
        assert pg.get_attribute('#firmaHint a', 'href').endswith('/340919/texto')
        tx = pg.inner_text('#ficha'); assert 'La receta figura sin firma' in tx and 'No figura la matrícula del prescriptor' in tx, tx
        assert 'Receta firmada por el prescriptor' in tx
        sg = pg.evaluate('suggest(aacC())'); assert sg['v'] == 'INF' and any('Receta firmada' in x for x in sg['falta']), sg
        assert 'Receta firmada' in pg.evaluate('notaPresc()')
        assert pg.evaluate("(()=>{const c=aacC();c.verdict='AUT';c._autoV=false;const L=mailChecks();return L.some(x=>!x.ok&&/sin firma/.test(x.t))&&L.some(x=>!x.ok&&/matrícula/.test(x.t))})()")
        pg.screenshot(path=f'/tmp/v33_{W}.png', full_page=True)
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(80); pg.screenshot(path=f'/tmp/v33dark_{W}.png', full_page=True); pg.evaluate("delete document.documentElement.dataset.theme")
        assert pg.evaluate('document.documentElement.scrollWidth') == W
        # el auditor corrige: firmada y con matrícula -> se tilda sola y el hint cambia
        i = pg.evaluate("aacC().faltan.findIndex(x=>/^Receta firmada/.test(x.txt))"); assert i >= 0 and not pg.is_checked(f'#ficha [data-fi="{i}"]')
        pg.fill('[data-k=firma]', 'Firma manuscrita, con sello'); pg.wait_for_timeout(100)
        assert pg.is_checked(f'#ficha [data-fi="{i}"]') and 'Firmada' in pg.inner_text('#firmaHint')
        pg.evaluate("document.querySelectorAll('#ficha details').forEach(d=>{if(d.id!=='srcDet')d.open=true})"); pg.fill('#ficha [data-k=matricula]', '555559'); pg.wait_for_timeout(100); assert 'falta la matrícula' not in pg.inner_text('#firmaHint')
        assert pg.evaluate("(()=>{const L=mailChecks();return !L.some(x=>/sin firma|matrícula/.test(x.t))})()")
        pg.wait_for_timeout(500); pg.reload(); pg.wait_for_timeout(300)
        if pg.locator('[data-k=firma]').count() == 0: pg.locator('#caseList [data-id]').first.click(); pg.wait_for_timeout(200)
        assert pg.input_value('[data-k=firma]') == 'Firma manuscrita, con sello' and pg.is_checked(f'#ficha [data-fi="{i}"]')
        # origen en el texto
        pg.click('#srcDet summary'); pg.wait_for_timeout(100)
        # renovación: firma en blanco
        pg.evaluate("(()=>{const c=aacC();c.verdict='AUT';c._autoV=false;c.resuelto=c.ingreso;renderFicha()})()"); pg.click('#btnRenew'); pg.wait_for_timeout(200)
        assert pg.evaluate("aacC().ficha.firma") == '' and pg.evaluate("aacC().ficha.matricula") == '555559'
        # firma digital leída y marcada en el texto
        pg.click('#btnNew'); pg.fill('#txt', 'Paciente: Con Firma. Edad: 5 años. Dx: asma. Se solicita droga inventada por 3 meses. Dr. Ejemplo MN 555558.\nFirmado digitalmente por Dr. Ejemplo.'); pg.click('#btnRead'); pg.wait_for_timeout(300)
        assert pg.input_value('[data-k=firma]') == 'Firma digital'
        i = pg.evaluate("aacC().faltan.findIndex(x=>/^Receta firmada/.test(x.txt))"); assert pg.is_checked(f'#ficha [data-fi="{i}"]')
        tx = pg.inner_text('#ficha'); assert 'figura sin firma' not in tx and 'No figura la matrícula' not in tx
        if not pg.is_visible('#srcBox'): pg.click('#srcDet summary'); pg.wait_for_timeout(100)
        assert pg.locator('#srcBox mark[data-src=firma]').count() == 1, pg.inner_html('#srcWrap')[:400]
        # caso viejo sin el campo firma: abre sin errores
        pg.evaluate("(()=>{const c=aacC();delete c.ficha.firma;renderFicha()})()"); assert pg.locator('[data-k=firma]').count() == 1
        pg.close()
    # v0.34 (mejora 26): mis párrafos
    for W, H in [(390, 844), (1280, 900)]:
        pg = b.new_page(viewport={'width': W, 'height': H})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.goto(f.as_uri() + '#demo')
        pg.click('#btnRead'); pg.wait_for_timeout(400)
        pg.click('.tab[data-v=dict]'); pg.click('.seal button[data-v=AUT]'); pg.wait_for_timeout(200)
        pg.evaluate("document.querySelector('#parCard').open=true"); pg.wait_for_timeout(50)
        assert 'Todavía no guardaste' in pg.inner_text('#parList')
        pg.click('#btnParSave'); pg.wait_for_timeout(50); assert 'Todavía no guardaste' in pg.inner_text('#parList')  # vacío: no guarda
        pg.fill('#parNew', 'Se autoriza {medicamento} para {paciente} con reevaluación a los 3 meses. Dato: {nada} {vigencia}.')
        pg.click('#btnParSave'); pg.wait_for_timeout(50)
        assert pg.locator('#parList [data-pi]').count() == 1 and pg.input_value('#parNew') == '' and pg.inner_text('#parN') == '(1)'
        assert pg.locator('#parList .parins b').count() == 4
        pg.fill('#parNew', 'se autoriza {medicamento} para {paciente} con reevaluacion a los 3 meses. dato: {nada} {vigencia}'); pg.click('#btnParSave'); pg.wait_for_timeout(50)
        assert pg.locator('#parList [data-pi]').count() == 1  # duplicado
        pg.fill('#parNew', '')
        # guardar desde la selección del dictamen
        d0 = pg.input_value('#dText'); assert len(d0) > 40
        pg.evaluate("(()=>{const t=document.querySelector('#dText');t.focus();t.setSelectionRange(0,20);t.dispatchEvent(new Event('select'));t.blur()})()")
        pg.click('#btnParSave'); pg.wait_for_timeout(50)
        assert pg.locator('#parList [data-pi]').count() == 2 and pg.evaluate('t=>PARS.some(x=>x.t===t)', d0[:20].strip()), pg.evaluate('PARS')
        # insertar en el cursor
        pg.evaluate("(()=>{const t=document.querySelector('#dText');t.focus();const i=t.value.indexOf('\\n');t.setSelectionRange(i,i);t.blur()})()")
        pi = pg.evaluate("PARS.find(x=>/\\{medicamento\\}/.test(x.t)).id")
        pg.click(f'#parList [data-pi="{pi}"]'); pg.wait_for_timeout(100)
        d1 = pg.input_value('#dText')
        assert 'Se autoriza ' + pg.evaluate('aacC().ficha.medicamento') in d1 and '{nada}' in d1 and '{medicamento}' not in d1, d1
        assert pg.evaluate('aacC().dict') == d1 and pg.evaluate('aacC()._edited') is True
        k = d0.index('\n'); assert d1.startswith(d0[:k] + '\nSe autoriza ') and d1.endswith(d0[k:]), (d0[:k+5], d1[:k+40])
        assert pg.evaluate("PARS.find(x=>x.id===%r).n" % pi) == 1
        assert pg.evaluate("parFill('{vigencia}',{ficha:{},vig:''})") == '[vigencia]' and pg.evaluate("parFill('{Diagnóstico}',{ficha:{dx:'APLV'}})") == 'APLV'
        # sin cursor conocido: va al final
        pg.evaluate("PAR_POS=null"); pg.click(f'#parList [data-pi="{pi}"]'); pg.wait_for_timeout(100)
        assert pg.input_value('#dText').rstrip().endswith('.') and pg.input_value('#dText').count('Se autoriza ') >= 2
        # deshacer revierte la inserción
        pg.click('#btnUndo'); pg.wait_for_timeout(100); assert pg.input_value('#dText') == d1, 'deshacer'
        assert pg.evaluate('document.documentElement.scrollWidth') == W
        pg.screenshot(path=f'/tmp/v34_{W}.png', full_page=True)
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(80); pg.screenshot(path=f'/tmp/v34dark_{W}.png', full_page=True); pg.evaluate("delete document.documentElement.dataset.theme")
        # búsqueda con 6 o más
        for i in range(5): pg.fill('#parNew', f'Frase de prueba número {i} sobre fórmula'); pg.click('#btnParSave')
        pg.wait_for_timeout(50); assert pg.is_visible('#parQ')
        pg.fill('#parQ', 'formula numero 3'); pg.wait_for_timeout(50); assert pg.locator('#parList [data-pi]').count() == 1
        pg.fill('#parQ', 'zzzz'); assert 'Ninguna frase' in pg.inner_text('#parList'); pg.fill('#parQ', '')
        # quitar con dos toques
        n = pg.locator('#parList [data-pi]').count(); dl = pg.locator('#parList [data-pdel]').last
        did = dl.get_attribute('data-pdel'); dl.click(); pg.wait_for_timeout(50)
        assert pg.locator('#parList [data-pi]').count() == n and '¿Quitar?' in pg.inner_text(f'#parList [data-pdel="{did}"]')
        pg.click(f'#parList [data-pdel="{did}"]'); pg.wait_for_timeout(50); assert pg.locator('#parList [data-pi]').count() == n - 1
        # persiste al recargar y entra en el respaldo
        pg.reload(); pg.wait_for_timeout(300); assert pg.evaluate("JSON.parse(localStorage.getItem('aac.par')).length") == n - 1
        bk = pg.evaluate("JSON.stringify({par:[{t:'Frase importada {peso}'},{t:PARS[0].t}]})")
        pg.evaluate("localStorage.removeItem('aac.par')"); pg.reload(); pg.wait_for_timeout(300); assert pg.evaluate('PARS.length') == 0
        pg.evaluate("localStorage.setItem('aac.par','{\"roto\":1}')"); pg.reload(); pg.wait_for_timeout(300)
        pg.evaluate("localStorage.setItem('aac.par','[null,{\"t\":5},{\"t\":\"Vieja\"}]')"); pg.reload(); pg.wait_for_timeout(300); assert pg.evaluate('PARS.length') == 1
        pg.evaluate("document.querySelector('#dlgCfg')&&document.querySelector('#dlgCfg').showModal()")
        pg.evaluate("document.querySelector('#bak').style.display='block'"); pg.fill('#bak', bk); pg.click('#btnImport'); pg.wait_for_timeout(100)
        assert pg.evaluate('PARS.length') == 3, pg.evaluate('PARS')
        pg.close()
    # v0.35 (mejora 27): mis citas
    for W, H in [(390, 844), (1280, 900)]:
        pg = b.new_page(viewport={'width': W, 'height': H})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.goto(f.as_uri() + '#demo')
        pg.click('#btnRead'); pg.wait_for_timeout(400)
        pg.click('.tab[data-v=dict]'); pg.click('.seal button[data-v=AUT]'); pg.wait_for_timeout(200)
        pg.evaluate("document.querySelector('#citCard').open=true"); pg.wait_for_timeout(50)
        assert 'Todavía no guardaste citas' in pg.inner_text('#citList') and pg.inner_text('#citN') == ''
        pg.click('#btnCitSave'); pg.wait_for_timeout(50); assert pg.evaluate('CITS.length') == 0  # vacío
        pg.fill('#citT', 'Autor Inventado A et al. Consenso de prueba sobre fórmulas. Rev Ejemplo'); pg.fill('#citY', '20'); pg.click('#btnCitSave'); pg.wait_for_timeout(50)
        assert pg.evaluate('CITS.length') == 0  # año mal
        pg.fill('#citY', '2024'); pg.fill('#citU', 'javascript:alert(1)'); pg.click('#btnCitSave'); pg.wait_for_timeout(50); assert pg.evaluate('CITS.length') == 0  # enlace mal
        pg.fill('#citU', 'https://pubmed.ncbi.nlm.nih.gov/11111111/'); pg.click('#btnCitSave'); pg.wait_for_timeout(50)
        assert pg.evaluate('CITS.length') == 1 and pg.input_value('#citT') == '' and pg.inner_text('#citN') == '(1)'
        assert pg.locator('#citList a[href="https://pubmed.ncbi.nlm.nih.gov/11111111/"]').count() == 1
        pg.fill('#citT', 'autor inventado a et al. consenso de prueba sobre formulas. rev ejemplo'); pg.click('#btnCitSave'); pg.wait_for_timeout(50); assert pg.evaluate('CITS.length') == 1  # duplicado
        pg.fill('#citT', '')
        # sumar a la evidencia
        ev0 = pg.input_value('#cEvid'); ci = pg.evaluate('CITS[0].id')
        pg.click(f'#citList [data-ci="{ci}"]'); pg.wait_for_timeout(100)
        ev1 = pg.input_value('#cEvid'); assert ev1.endswith('Consenso de prueba sobre fórmulas. Rev Ejemplo (2024). https://pubmed.ncbi.nlm.nih.gov/11111111/'), ev1
        assert pg.evaluate('aacC().evid') == ev1 and 'Consenso de prueba' in pg.input_value('#dText') and ev1.startswith(ev0.rstrip())
        assert pg.get_attribute(f'#citList [data-ci="{ci}"]', 'aria-pressed') == 'true' and pg.evaluate('CITS[0].n') == 1
        pg.click(f'#citList [data-ci="{ci}"]'); pg.wait_for_timeout(100); assert pg.input_value('#cEvid') == ev1  # no duplica
        pg.click('#btnUndo'); pg.wait_for_timeout(100); assert pg.input_value('#cEvid') == ev0, 'deshacer'
        # guardar desde las fuentes de «Sugerir resolución»
        pg.evaluate("(()=>{const c=aacC();c._ev={sug:'Prueba [1]',sentido:'',refs:[{pmid:'22222222',doi:'10.1000/x1',titulo:'Revisión inventada de prueba',revista:'J Ejemplo',anio:'2021',autor:'Otro B'},{cita:'Guía inventada C. Lancet Ejemplo 2019',pmid:'33333333'}],q:''};renderEv()})()")
        pg.wait_for_timeout(100); assert pg.locator('#evBox [data-csv]').count() == 2
        pg.click('#evBox [data-csv="0"]'); pg.wait_for_timeout(100)
        assert pg.evaluate('CITS.length') == 2 and pg.evaluate("CITS[0].u") == 'https://pubmed.ncbi.nlm.nih.gov/22222222/' and pg.evaluate('CITS[0].y') == '2021'
        assert 'En mis citas' in pg.inner_text('#evBox [data-csv="0"]')
        pg.click('#evBox [data-csv="0"]'); pg.wait_for_timeout(50); assert pg.evaluate('CITS.length') == 2
        # guardar todas las de la evidencia del caso (formato de «Usar en el dictamen»)
        pg.click('#btnEvUse'); pg.wait_for_timeout(150)
        pg.evaluate("document.querySelector('#citCard').open=true")
        pg.click('#btnCitEv'); pg.wait_for_timeout(100)
        cs = pg.evaluate('CITS'); assert len(cs) == 3, cs
        g = [c for c in cs if 'Guía inventada C' in c['t']][0]; assert g['u'] == 'https://pubmed.ncbi.nlm.nih.gov/33333333/' and g['y'] == '2019' and 'PubMed' not in g['t'] and not g['t'].startswith('['), g
        assert pg.evaluate("citFromLine('[2] Autor Z. Título largo de prueba. Rev 2018. PubMed 44444444: https://pubmed.ncbi.nlm.nih.gov/44444444/ · DOI: https://doi.org/10.1/abc')") == {'t': 'Autor Z. Título largo de prueba. Rev 2018', 'y': '2018', 'u': 'https://pubmed.ncbi.nlm.nih.gov/44444444/'}
        assert pg.evaluate("citFromLine('corto')") is None
        assert pg.evaluate('document.documentElement.scrollWidth') == W
        pg.locator('#citCard').screenshot(path=f'/tmp/v35_{W}.png')
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(80); pg.locator('#citCard').screenshot(path=f'/tmp/v35dark_{W}.png'); pg.evaluate("delete document.documentElement.dataset.theme")
        # búsqueda con 6 o más y quitar con dos toques
        for i in range(4): pg.fill('#citT', f'Cita de prueba número {i} sobre hormona'); pg.click('#btnCitSave')
        pg.wait_for_timeout(50); assert pg.is_visible('#citQ')
        pg.fill('#citQ', 'hormona numero 2'); pg.wait_for_timeout(50); assert pg.locator('#citList [data-ci]').count() == 1
        pg.fill('#citQ', 'zzzz'); assert 'Ninguna cita' in pg.inner_text('#citList'); pg.fill('#citQ', '')
        n = pg.locator('#citList [data-ci]').count(); dl = pg.locator('#citList [data-cdel]').last; did = dl.get_attribute('data-cdel'); dl.click(); pg.wait_for_timeout(50)
        assert pg.locator('#citList [data-ci]').count() == n and '¿Quitar?' in pg.inner_text(f'#citList [data-cdel="{did}"]')
        pg.click(f'#citList [data-cdel="{did}"]'); pg.wait_for_timeout(50); assert pg.locator('#citList [data-ci]').count() == n - 1
        # persiste, respaldo, datos rotos; los casos no se tocan
        nc = pg.evaluate("JSON.parse(localStorage.getItem('aac.cases')).length")
        pg.reload(); pg.wait_for_timeout(300); assert pg.evaluate("JSON.parse(localStorage.getItem('aac.cit')).length") == n - 1
        assert 'cit:CITS' in pg.evaluate("document.querySelector('script:not([type])')?[...document.scripts].map(x=>x.textContent).join(''):''")
        bk = pg.evaluate("JSON.stringify({cit:[{t:'Cita importada de prueba',y:'2022',u:'https://doi.org/10.1/z'},{t:CITS[0].t,u:CITS[0].u},{t:'Mala',u:'javascript:x'}]})")
        pg.evaluate("localStorage.setItem('aac.cit','{\"roto\":1}')"); pg.reload(); pg.wait_for_timeout(300); assert pg.evaluate('CITS.length') == 0
        pg.evaluate("localStorage.setItem('aac.cit','[null,{\"t\":5},{\"t\":\"Vieja de prueba\",\"u\":\"javascript:x\",\"y\":\"abc\"}]')"); pg.reload(); pg.wait_for_timeout(300)
        assert pg.evaluate('CITS.length') == 1 and pg.evaluate('CITS[0].u') == '' and pg.evaluate('CITS[0].y') == ''
        pg.evaluate("document.querySelector('#dlgCfg')&&document.querySelector('#dlgCfg').showModal()")
        pg.evaluate("document.querySelector('#bak').style.display='block'"); pg.fill('#bak', bk); pg.click('#btnImport'); pg.wait_for_timeout(100)
        assert pg.evaluate('CITS.length') == 4 and pg.evaluate("CITS.some(c=>c.t==='Mala'&&c.u==='')"), pg.evaluate('CITS')
        assert pg.evaluate("JSON.parse(localStorage.getItem('aac.cases')).length") == nc
        pg.close()
        # v0.36 (mejora 28): «Buscar en PubMed» con la consulta armada
        pg = b.new_page(viewport={'width': W, 'height': H})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.goto(f.as_uri() + '#demo')
        pg.click('#btnRead'); pg.wait_for_timeout(400)
        pg.click('.tab[data-v=dict]'); pg.wait_for_timeout(150)
        from urllib.parse import unquote
        href = lambda: unquote(pg.get_attribute('#pmGo', 'href'))
        assert pg.input_value('#pmQ') == "cow's milk allergy infant formula", pg.input_value('#pmQ')
        assert 'guideline[pt]' in href() and 'child[mh]' in href() and pg.get_attribute('#pmGo', 'target') == '_blank'
        pg.click('#pmDet summary'); pg.wait_for_timeout(50); assert 'guideline[pt]' in pg.inner_text('#pmDet')
        assert pg.is_hidden('#pmReset') and 'tipo de pedido' in pg.inner_text('#pmFull') and 'nunca datos del paciente' in pg.inner_text('#pmFull')
        pmc = lambda: pg.evaluate("JSON.parse(localStorage.getItem('aac.cases'))[0].pm||{}")
        nm = pg.input_value('[data-k=paciente]') if pg.locator('[data-k=paciente]').count() else ''
        if nm: assert nm not in href()
        pg.uncheck('#pmEv'); pg.wait_for_timeout(50); assert 'guideline[pt]' not in href() and pmc().get('ev') is False
        pg.uncheck('#pmPed'); pg.wait_for_timeout(50); assert href().endswith("term=cow's milk allergy infant formula"), href()
        pg.fill('#pmQ', 'extensively hydrolysed formula'); pg.wait_for_timeout(50)
        assert 'extensively hydrolysed formula' in href() and pg.is_visible('#pmReset')
        pg.locator('#pmQ').blur(); pg.wait_for_timeout(50)
        pg.reload(); pg.wait_for_timeout(300); pg.click('.tab[data-v=caso]'); pg.locator('#caseList [data-id]').first.click(); pg.wait_for_timeout(200); pg.click('.tab[data-v=dict]'); pg.wait_for_timeout(100)
        assert pg.input_value('#pmQ') == 'extensively hydrolysed formula' and not pg.is_checked('#pmEv') and not pg.is_checked('#pmPed')
        pg.click('#pmReset'); pg.wait_for_timeout(50); assert pg.input_value('#pmQ') == "cow's milk allergy infant formula" and pg.is_hidden('#pmReset') and 'q' not in pmc()
        pg.fill('#pmQ', ''); pg.wait_for_timeout(50); assert pg.get_attribute('#pmGo', 'aria-disabled') == 'true'
        pg.click('#pmGo', force=True); pg.wait_for_timeout(50); assert len(pg.context.pages) == 1
        pg.click('#pmReset'); pg.wait_for_timeout(50)
        # principio activo: marca → denominación en inglés; sin marca, primera palabra útil; adulto sin filtro de pediatría
        assert pg.evaluate("pmDrug('Humira 40 mg, 2 jeringas')") == 'adalimumab'
        assert pg.evaluate("pmDrug('Genotropin 12 mg')") == 'somatropin'
        assert pg.evaluate("pmDrug('Zolgensma')") == 'onasemnogene abeparvovec'
        assert pg.evaluate("pmDrug('Trilexa comprimidos')") == 'elexacaftor tezacaftor ivacaftor'
        assert pg.evaluate("pmDrug('Somatropina 5 mg lapicera')") == 'somatropin'
        assert pg.evaluate("pmDrug('Frasco ampolla de tocilizumab 162 mg')") == 'tocilizumab'
        assert pg.evaluate("pmDrug('')") == ''
        assert pg.evaluate("pmPedDef({ficha:{edad:'34 años'}})") is False and pg.evaluate("pmPedDef({ficha:{edad:'7 años'}})") is True and pg.evaluate("pmPedDef({ficha:{}})") is True
        pg.click('.tab[data-v=caso]'); pg.click('#btnNew'); pg.fill('#txt', 'Paciente: Prueba PubMed, 9 años. Afiliado N° 70999888/01.\nDx: artritis idiopática juvenil.\nSe solicita Humira 40 mg, 2 jeringas por mes.\nDr. Ejemplo MN 444444.'); pg.click('#btnRead'); pg.wait_for_timeout(400)
        pg.click('.tab[data-v=dict]'); pg.wait_for_timeout(150)
        assert pg.input_value('#pmQ') == 'adalimumab' and pg.is_checked('#pmEv') and pg.is_checked('#pmPed') and 'principio activo' in pg.inner_text('#pmFull')
        assert 'Prueba' not in href() and '70999888' not in href()
        pg.click('#pmDet summary'); pg.uncheck('#pmEv'); pg.wait_for_timeout(50); assert pg.locator('#pmDet[open]').count() == 1; pg.check('#pmEv')
        assert pg.evaluate('document.documentElement.scrollWidth') == W
        pg.locator('#pmBox').screenshot(path=f'/tmp/v36_{W}.png')
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(80); pg.locator('#pmBox').screenshot(path=f'/tmp/v36dark_{W}.png'); pg.evaluate("delete document.documentElement.dataset.theme")
        assert pg.evaluate("[...document.querySelectorAll('#pmBox .btn:not([hidden]),#pmBox .pmf label')].every(e=>e.getBoundingClientRect().height>=44)")
        # v0.37 (mejora 29): «Buscar acá» con resultados de PubMed dentro de la app
        import json as _j
        pg = b.new_page(viewport={'width': W, 'height': H})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        urls = []
        def eut(route):
            u = route.request.url; urls.append(u)
            if 'esearch' in u:
                ids = ['90000003', '90000004'] if 'retstart=8' in u else ['90000001', '90000002']
                route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=_j.dumps({'esearchresult': {'count': '10', 'idlist': ids}}))
            else:
                res = {i: {'title': f'Inventada guia {i}.', 'source': 'Rev Inv', 'pubdate': '2024 Mar', 'authors': [{'name': 'Pérez AB'}], 'volume': '12', 'pages': '1-9', 'pubtype': ['Journal Article', 'Practice Guideline' if i.endswith('1') else 'Review'], 'articleids': [{'idtype': 'doi', 'value': f'10.9999/inv.{i}'}]} for i in ['90000001', '90000002', '90000003', '90000004']}
                route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=_j.dumps({'result': res}))
        pg.route('**/eutils.ncbi.nlm.nih.gov/**', eut)
        pg.goto(f.as_uri() + '#demo')
        pg.click('#btnRead'); pg.wait_for_timeout(400)
        pg.click('.tab[data-v=dict]'); pg.wait_for_timeout(150)
        nm = pg.input_value('#cEvid')
        pg.fill('#cEvid', '[1] Cita previa inventada. https://example.org/x'); pg.locator('#cEvid').dispatch_event('input'); pg.wait_for_timeout(50)
        pg.click('#pmRun'); pg.wait_for_selector('#pmRes .pmit'); pg.wait_for_timeout(100)
        assert pg.locator('#pmRes .pmit').count() == 2 and 'Primeros 2 de 10' in pg.inner_text('#pmRes'), pg.inner_text('#pmRes')
        assert 'Guía' in pg.inner_text('#pmRes .pmit >> nth=0') and 'Revisión' in pg.inner_text('#pmRes .pmit >> nth=1')
        assert pg.locator('#pmRes a[href="https://pubmed.ncbi.nlm.nih.gov/90000001/"]').count() == 1 and pg.locator('#pmRes a[href="https://doi.org/10.9999/inv.90000001"]').count() == 1
        assert 'guideline' in unquote(urls[0]) and 'Prueba' not in unquote(' '.join(urls)) and '20123456' not in ' '.join(urls)
        pg.click('[data-pmev="0"]'); pg.wait_for_timeout(100)
        ev = pg.input_value('#cEvid'); assert '[2] Pérez et al. Inventada guia 90000001. Rev Inv. 2024;12:1-9. PubMed 90000001: https://pubmed.ncbi.nlm.nih.gov/90000001/ · DOI: https://doi.org/10.9999/inv.90000001' in ev, ev
        assert pg.get_attribute('[data-pmev="0"]', 'aria-pressed') == 'true'
        pg.click('[data-pmev="0"]'); pg.wait_for_timeout(50); assert pg.input_value('#cEvid').count('90000001/') == 1
        assert 'Inventada guia 90000001' in pg.input_value('#dText')
        pg.click('[data-pmcit="1"]'); pg.wait_for_timeout(50)
        assert pg.evaluate("CITS.some(c=>c.u==='https://pubmed.ncbi.nlm.nih.gov/90000002/'&&c.y==='2024')") and pg.get_attribute('[data-pmcit="1"]', 'aria-pressed') == 'true'
        pg.click('[data-pmcit="1"]'); pg.wait_for_timeout(50); assert pg.evaluate("CITS.filter(c=>c.u==='https://pubmed.ncbi.nlm.nih.gov/90000002/').length") == 1
        pg.click('#pmMore'); pg.wait_for_timeout(300); assert pg.locator('#pmRes .pmit').count() == 4 and any('retstart=8' in u for u in urls)
        assert pg.evaluate('document.documentElement.scrollWidth') == W
        assert pg.evaluate("[...document.querySelectorAll('#pmRes .btn,#pmRun')].every(e=>e.getBoundingClientRect().height>=44)")
        pg.locator('#pmBox').screenshot(path=f'/tmp/v37_{W}.png')
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(80); pg.locator('#pmBox').screenshot(path=f'/tmp/v37dark_{W}.png'); pg.evaluate("delete document.documentElement.dataset.theme")
        # cambiar la consulta borra los resultados; Enter busca
        pg.fill('#pmQ', 'otra consulta'); pg.wait_for_timeout(50); assert pg.locator('#pmRes .pmit').count() == 0
        pg.press('#pmQ', 'Enter'); pg.wait_for_selector('#pmRes .pmit'); assert 'otra' in unquote(urls[-2])
        # la evidencia sumada sobrevive a recargar
        pg.locator('#pmQ').blur(); pg.wait_for_timeout(50)
        pg.reload(); pg.wait_for_timeout(300); pg.click('.tab[data-v=caso]'); pg.locator('#caseList [data-id]').first.click(); pg.wait_for_timeout(200); pg.click('.tab[data-v=dict]'); pg.wait_for_timeout(100)
        assert '90000001/' in pg.input_value('#cEvid') and pg.locator('#pmRes .pmit').count() == 0
        # sin conexión: aviso, sin romper
        pg.unroute('**/eutils.ncbi.nlm.nih.gov/**'); pg.route('**/eutils.ncbi.nlm.nih.gov/**', lambda r: r.abort())
        pg.click('#pmRun'); pg.wait_for_timeout(300); assert 'Abrir en PubMed' in pg.inner_text('#pmRes') and pg.locator('#pmRes .pmit').count() == 0
        pg.close()
        # con el conector de Claude (MCP simulado): sin comodines, abstract plegado, aviso si no está conectado
        pg = b.new_page(viewport={'width': W, 'height': H})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.route('**/eutils.ncbi.nlm.nih.gov/**', lambda r: r.abort())
        pg.add_init_script("""window._mc=[];window._mcErr=false;window.claude={use:async n=>{if(n==='sample'){const f=async()=>({text:'omalizumab asthma'});f.json=async()=>({ficha:{medicamento:'Omalizumab',dx:'Asma grave'},sentido:'AUT',faltan:[],alertas:[],preguntas:[],resumen:'',fundamento:'Texto de prueba.'});return f}if(n==='tts')return {speak:async()=>{},stop(){},pause(){},resume(){}};if(n==='mcp')return {callTool:async(s,t,a)=>{_mc.push([s,t,a]);if(_mcErr){const e=new Error('x');e.code='server_not_connected';throw e}if(t==='search_articles')return{payload:{pmids:['91000001'],total_count:1}};return{payload:{articles:[{identifiers:{pmid:'91000001',doi:'10.9999/mcp.1'},title:'Consenso inventado.',abstract:'Texto del resumen inventado.',journal:{iso_abbreviation:'J Inv'},authors:[{last_name:'Gómez'}],publication_date:{year:'2025'},article_types:['Journal Article','Consensus Development Conference'],citation:{volume:'3',pages:'10-20'}}]}}}};throw new Error('no')}};""")
        pg.goto(f.as_uri() + '#demo'); pg.wait_for_timeout(300)
        pg.click('#btnRead'); pg.wait_for_timeout(800)
        pg.click('.tab[data-v=dict]'); pg.wait_for_timeout(150)
        pg.click('#pmRun'); pg.wait_for_selector('#pmRes .pmit'); pg.wait_for_timeout(50)
        mc = pg.evaluate('_mc'); assert mc[0][0] == 'PubMed' and mc[0][1] == 'search_articles' and '*' not in mc[0][2]['query'] and 'child[tiab]' in mc[0][2]['query'] and mc[1][2]['pmids'] == ['91000001'], mc
        assert 'conector de Claude' in pg.inner_text('#pmRes') and 'Consenso' in pg.inner_text('#pmRes .pmty') and pg.locator('#pmRes details').count() == 1
        pg.click('#pmRes details summary'); pg.wait_for_timeout(50); assert 'Texto del resumen inventado' in pg.inner_text('#pmRes')
        pg.click('[data-pmev="0"]'); pg.wait_for_timeout(100); assert 'Gómez et al. Consenso inventado. J Inv. 2025;3:10-20. PubMed 91000001' in pg.input_value('#cEvid')
        assert pg.evaluate('document.documentElement.scrollWidth') == W
        pg.evaluate('_mcErr=true'); pg.fill('#pmQ', 'x y'); pg.click('#pmRun'); pg.wait_for_timeout(200); assert 'Conectores' in pg.inner_text('#pmRes')
        pg.fill('#pmQ', ''); pg.wait_for_timeout(50); pg.click('#pmRun', force=True); pg.wait_for_timeout(50); assert pg.locator('#pmRes .pmit').count() == 0 and pg.get_attribute('#pmRun', 'aria-disabled') == 'true'
        pg.close()
        # v0.38 (mejora 30): calidad de la evidencia (GRADE simple)
        pg = b.new_page(viewport={'width': W, 'height': H})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and errs.append(m.text))
        pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg.route('**/eutils.ncbi.nlm.nih.gov/**', lambda r: r.abort())
        pg.goto(f.as_uri() + '#demo'); pg.wait_for_timeout(300)
        pg.click('#btnRead'); pg.wait_for_timeout(500)
        pg.click('.tab[data-v=dict]'); pg.wait_for_timeout(150)
        assert pg.locator('#grLv [data-gr]').count() == 4 and pg.locator('#grWhy').is_hidden() and 'Balshem' in pg.inner_text('#grHint')
        assert 'GRADE' not in pg.input_value('#dText')
        pg.click('[data-gr="moderada"]'); pg.wait_for_timeout(80)
        assert pg.get_attribute('[data-gr="moderada"]', 'aria-pressed') == 'true' and pg.get_attribute('[data-gr="alta"]', 'aria-pressed') == 'false'
        t = pg.input_value('#dText'); sec5 = t.split('5. Evidencia consultada')[1].split('6. Dictamen')[0]
        assert 'Calidad de la evidencia (GRADE): MODERADA' in sec5 and 'pubmed.ncbi.nlm.nih.gov/21208779/' in sec5, sec5
        assert pg.locator('#grWhy').is_visible()
        pg.click('#grWhy summary'); pg.click('[data-grw="dn:indirecta"]'); pg.wait_for_timeout(60); pg.click('[data-grw="dn:imprec"]'); pg.wait_for_timeout(60)
        t = pg.input_value('#dText'); assert 'Baja por: evidencia indirecta' in t and 'imprecisión' in t and pg.inner_text('#grWhyN') == '(2)'
        pg.click('[data-grw="dn:imprec"]'); pg.wait_for_timeout(60); assert 'imprecisión' not in pg.input_value('#dText')
        # Deshacer revierte la calificación
        pg.click('[data-gr="baja"]'); pg.wait_for_timeout(80); assert 'GRADE): BAJA' in pg.input_value('#dText')
        assert 'calidad de la evidencia' in pg.inner_text('#undoLbl')
        pg.click('#undoBar button'); pg.wait_for_timeout(100); assert 'GRADE): MODERADA' in pg.input_value('#dText') and pg.get_attribute('[data-gr="moderada"]', 'aria-pressed') == 'true'
        assert pg.evaluate("[...document.querySelectorAll('#grBox button')].filter(e=>e.offsetParent).every(e=>e.getBoundingClientRect().height>=44)")
        assert pg.evaluate('document.documentElement.scrollWidth') == W
        pg.locator('#grBox').screenshot(path=f'/tmp/v38_{W}.png')
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(80); pg.locator('#grBox').screenshot(path=f'/tmp/v38dark_{W}.png'); pg.evaluate("delete document.documentElement.dataset.theme")
        # sobrevive a recargar
        pg.wait_for_timeout(200); pg.reload(); pg.wait_for_timeout(300); pg.click('.tab[data-v=caso]'); pg.locator('#caseList [data-id]').first.click(); pg.wait_for_timeout(200); pg.click('.tab[data-v=dict]'); pg.wait_for_timeout(100)
        assert pg.get_attribute('[data-gr="moderada"]', 'aria-pressed') == 'true' and 'Baja por: evidencia indirecta' in pg.input_value('#dText')
        # quitarla: tocar de nuevo el mismo nivel
        pg.click('[data-gr="moderada"]'); pg.wait_for_timeout(80); assert 'GRADE' not in pg.input_value('#dText') and pg.locator('#grWhy').is_hidden()
        pg.wait_for_timeout(200); assert pg.evaluate("!('grade' in JSON.parse(localStorage.getItem('aac.cases')).find(c=>c.id===aacCur().id))")
        # caso con un valor desconocido (versión futura o dato roto): se ignora sin errores
        pg.evaluate("(()=>{const L=JSON.parse(localStorage.getItem('aac.cases'));const c=L.find(x=>x.id===aacCur().id);c.grade={lv:'rara',dn:'x'};localStorage.setItem('aac.cases',JSON.stringify(L))})()")
        pg.reload(); pg.wait_for_timeout(300); pg.click('.tab[data-v=caso]'); pg.locator('#caseList [data-id]').first.click(); pg.wait_for_timeout(200); pg.click('.tab[data-v=dict]'); pg.wait_for_timeout(100)
        assert pg.locator('#grLv [aria-pressed=true]').count() == 0 and pg.locator('#grWhy').is_hidden()
        pg.click('[data-gr="alta"]'); pg.wait_for_timeout(80); assert 'GRADE): ALTA' in pg.input_value('#dText')
        pg.close()
    b.close()
assert not errs, errs
print('TODO OK')
