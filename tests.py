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
        assert 'Médico' in pg.inner_text('header')
        sw = pg.evaluate('document.documentElement.scrollWidth'); assert sw <= W, sw
        pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.click('.tab[data-v=dict]'); pg.screenshot(path=f'/tmp/dark_{W}.png', full_page=True)
        # reload keeps the case
        pg.reload(); assert pg.locator('.list-case').count() >= 1
        pg.close()
    b.close()
assert not errs, errs
print('TODO OK')
