"""Comprueba que todos los enlaces y recursos internos de las páginas generadas existen."""
import json, os, re, sys, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
bad = {}
for pg in json.load(open('src/pages.json')):
    f = pg if pg.endswith('.html') else pg + 'index.html'
    h = open(f, encoding='utf-8').read()
    urls = re.findall(r'(?:href|src|data-full|data-src|data-src-mobile)="([^"#]+)', h)
    urls += [x.split()[0] for ss in re.findall(r'srcset="([^"]+)"', h) for x in ss.split(',')]
    for u in urls:
        u = u.strip()
        if u.startswith(('http', 'mailto:', 'tel:', 'data:')):
            continue
        p = os.path.normpath(os.path.join(os.path.dirname(f), urllib.parse.unquote(u.split('?')[0])))
        if os.path.isdir(p):
            p = os.path.join(p, 'index.html')
        if not os.path.exists(p):
            bad.setdefault(f, set()).add(u)
for k, v in bad.items():
    print(k, sorted(v))
print('Páginas con enlaces rotos:', len(bad))
sys.exit(1 if bad else 0)
