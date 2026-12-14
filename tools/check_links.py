"""Comprueba que todos los enlaces, fotos, fuentes y demás archivos internos de la réplica existen."""
import glob, html, os, re, sys, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SKIP = ('http', '//', '#', 'mailto:', 'tel:', 'data:', 'javascript:', 'whatsapp:')
bad = {}
pages = [p for p in glob.glob('**/index.html', recursive=True) if not p.startswith(('tools', 'origen', 'node_modules'))]
for f in pages:
    h = open(f, encoding='utf-8').read()
    refs = re.findall(r'(?:href|src|poster|data-thumbnail)="([^"]+)"', h)
    refs += [x.strip().split(' ')[0] for ss in re.findall(r'srcset="([^"]+)"', h) for x in ss.split(',')]
    refs += re.findall(r'url\((?:&quot;|["\'])?([^)"\'&]+)', h)
    for r in refs:
        r = html.unescape(r).strip()
        if not r or r.startswith(SKIP):
            continue
        p = os.path.normpath(os.path.join(os.path.dirname(f), urllib.parse.unquote(r.split('#')[0].split('?')[0])))
        if os.path.isdir(p):
            p = os.path.join(p, 'index.html')
        if not os.path.exists(p):
            bad.setdefault(f, set()).add(r)
for c in glob.glob('assets/css/p/*.css'):
    for r in set(re.findall(r'url\(["\']?([^)"\']+)', open(c, encoding='utf-8').read())):
        if r.startswith(SKIP):
            continue
        if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(c), r.split('?')[0].split('#')[0]))):
            bad.setdefault(c, set()).add(r)
for k, v in sorted(bad.items()):
    print(k, sorted(v))
print(f'{len(pages)} páginas revisadas; con enlaces rotos: {len(bad)}')
sys.exit(1 if bad else 0)
