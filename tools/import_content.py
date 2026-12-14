"""Importa los artículos del blog y los textos legales de la web actual (_origen/html) a src/content/.

Cada archivo resultante empieza con una línea JSON (título, descripción, fecha, imagen) y sigue con HTML limpio
(solo h2-h4, p, ul, ol, li, strong, em, a, br, table). Las imágenes se referencian por su archivo original.
Uso: python3 -I tools/import_content.py
"""
import html as H, json, os, re
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, '_origen', 'html')
OUT = os.path.join(ROOT, 'src', 'content')
ALLOWED = {'h2', 'h3', 'h4', 'p', 'ul', 'ol', 'li', 'strong', 'b', 'em', 'i', 'a', 'br', 'table', 'thead', 'tbody', 'tr', 'th', 'td', 'blockquote'}
RENAME = {'b': 'strong', 'i': 'em'}
SKIP_CLS = ('elementor-widget-button', 'table-of-contents', 'theme-post-title', 'elementor-widget-divider',
            'elementor-widget-icon', 'nav-menu', 'elementor-widget-off-canvas', 'elementor-share', 'post-navigation', 'ti-widget')

POSTS = [
    'mejores-discotecas-en-el-caribe-playa-y-fiesta-durante-todos-los-dias',
    'que-hacer-si-te-pones-enfermo-en-punta-cana-riviera-maya-o-malta-protocolo-y-a-quien-avisar-primero',
    'jet-lag-y-cambio-de-horario-al-viajar-a-punta-cana-o-riviera-maya-como-adaptarte-los-primeros-dias',
    'enchufes-voltaje-y-adaptadores-en-punta-cana-riviera-maya-y-malta-guia-por-destino',
    'moneda-y-cambio-de-divisa-cuanto-cuestan-las-cosas-en-punta-cana-riviera-maya-y-malta',
    'roaming-y-conexion-a-internet-en-malta-punta-cana-y-riviera-maya-como-no-quedarte-sin-datos',
    'crucero-universitario-2019-una-experiencia-unica',
    'viaje-universitario-a-riviera-maya',
    'malta-el-viaje-universitario-mas-barato',
    'viaje-universitario-a-punta-cana',
    '6-destinos-top-para-viajar-mientras-estudias',
    'crucero-universitario-islas-griegas',
    'las-5-mejores-discotecas-para-salir-por-alicante-en-verano',
    'crucero-universitario-2020',
    'punta-cana-o-riviera-maya-que-destino-elegir-para-tu-viaje-fin-de-carrera',
]
LEGAL = ['aviso-legal', 'politica-privacidad', 'politica-de-cookies']


class Clean(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.skip = 0
        self.stack = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get('class') or ''
        if tag in ('script', 'style', 'svg', 'noscript', 'button', 'nav', 'h1', 'form') or any(k in cls for k in SKIP_CLS):
            self.skip += 1
            self.stack.append(('skip', tag))
            return
        if self.skip:
            self.stack.append(('in', tag))
            return
        if tag == 'img':
            src = a.get('data-src') or a.get('src') or ''
            m = re.search(r'uploads/(\d{4})/(\d{2})/([^"?]+)', src)
            if m and 'removebg' not in src and 'ChatGPT-Image-18-may' not in src and 'pincel' not in src:
                base = re.sub(r'-\d+x\d+(\.[a-z]+)$', r'\1', m.group(3))
                self.out.append(f'<img data-orig="{m.group(1)}_{m.group(2)}_{base}" alt="{H.escape(a.get("alt") or "")}">')
            return
        if tag == 'br':
            self.out.append('<br>')
            return
        if tag in ALLOWED:
            t = RENAME.get(tag, tag)
            if t == 'a':
                href = a.get('href') or '#'
                href = href.replace('https://onlyuniversity.es', '').replace('http://onlyuniversity.es', '') or '/'
                ext = href.startswith('http')
                self.out.append(f'<a href="{H.escape(href)}"' + (' target="_blank" rel="noopener"' if ext else '') + '>')
            else:
                self.out.append(f'<{t}>')
            self.stack.append(('tag', t))
        else:
            self.stack.append(('none', tag))

    def handle_endtag(self, tag):
        if tag in ('img', 'br'):
            return
        while self.stack:
            kind, t = self.stack.pop()
            if kind == 'skip':
                self.skip -= 1
            elif kind == 'tag' and not self.skip:
                self.out.append(f'</{t}>')
            if t == RENAME.get(tag, tag) or t == tag:
                break

    def handle_data(self, d):
        if not self.skip:
            self.out.append(H.escape(d, quote=False))


def widgets(h, kind):
    """HTML del documento principal (sin cabecera, pie ni popup)."""
    start = h.find(f'data-elementor-type="{kind}"')
    start = h.rfind('<', 0, start)
    end = h.find('data-elementor-type="footer"', start)
    end = h.rfind('<', 0, end)
    return [h[start:end]]


def tidy(s):
    s = re.sub(r'\s+', ' ', s)
    s = re.sub(r'<(p|li|h2|h3|h4|strong|em)>\s*</\1>', '', s)
    s = re.sub(r'<p>\s*(<br>\s*)+', '<p>', s)
    s = re.sub(r'(\s*<br>)+\s*</p>', '</p>', s)
    s = re.sub(r'\s*(</?(p|h2|h3|h4|ul|ol|li|table|tr|blockquote)>)\s*', r'\1', s)
    s = re.sub(r'(</(p|h2|h3|h4|ul|ol|table|blockquote)>)', r'\1\n', s)
    return s.strip()


def meta(h):
    g = lambda rx: (lambda m: H.unescape(m.group(1)).strip() if m else '')(re.search(rx, h, re.S))
    return {
        'title': g(r'<title>(.*?)</title>'),
        'description': g(r'<meta name="description" content="([^"]*)"'),
        'h1': g(r'<h1[^>]*>(.*?)</h1>'),
        'published': g(r'article:published_time" content="([^"]+)"')[:10],
        'modified': g(r'article:modified_time" content="([^"]+)"')[:10],
        'og_image': g(r'og:image" content="([^"]+)"'),
    }


def run(slug, kind, folder):
    h = open(os.path.join(SRC, slug + '.html'), encoding='utf-8').read()
    m = meta(h)
    m['h1'] = re.sub(r'<[^>]+>', '', m['h1'])
    c = Clean()
    for part in widgets(h, kind):
        c.feed(part)
    body = tidy(''.join(c.out))
    os.makedirs(os.path.join(OUT, folder), exist_ok=True)
    with open(os.path.join(OUT, folder, slug + '.html'), 'w', encoding='utf-8') as f:
        f.write(json.dumps(m, ensure_ascii=False) + '\n' + body + '\n')
    return len(body)


if __name__ == '__main__':
    for s in POSTS:
        print('blog ', run(s, 'single-post', 'blog'), s)
    for s in LEGAL:
        print('legal', run(s, 'wp-page', 'legal'), s)
