"""Compila src.html + nn.json -> index.html (un solo archivo)."""
import pathlib
d = pathlib.Path(__file__).parent
src = (d / 'src.html').read_text(encoding='utf-8')
nn = (d / 'nn.json').read_text(encoding='utf-8').replace('<', '\\u003c')
assert src.count('__NN__') == 1
(d / 'index.html').write_text(src.replace('__NN__', nn), encoding='utf-8')
print('index.html listo')
