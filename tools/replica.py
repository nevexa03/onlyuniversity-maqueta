# -*- coding: utf-8 -*-
"""Réplica exacta de onlyuniversity.es como web estática y rápida.

Parte del HTML y el CSS reales de cada página (carpeta origen/) y:
- quita WordPress, jQuery, Elementor JS, LiteSpeed, Complianz, GTM y demás scripts;
- cambia cada imagen por su versión WebP optimizada (3 tamaños) y el vídeo por el comprimido;
- deja en cada página solo el CSS que usa (PurgeCSS) y lo minimiza;
- aloja las fuentes en la propia web;
- sustituye lo que hacía Elementor con JS (animaciones, cabecera fija, menús, carruseles,
  galería, índice, formulario…) por assets/js/replica.js, que pesa unos pocos KB.

Uso:  (cd tools && npm ci)   una vez, instala purgecss y lightningcss
      python3 -I tools/replica.py            todas las páginas
      python3 -I tools/replica.py home blog  solo esas (nombre del archivo en origen/html)
"""
import base64, gzip, hashlib, html as htmlmod, json, os, re, shutil, subprocess, sys, urllib.parse
from bs4 import BeautifulSoup, NavigableString, Comment
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, 'origen')
NODE = os.environ.get('OU_NODE', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'node_modules', '.bin'))
IMG = os.path.join(ROOT, 'assets', 'img')
MEDIA_SRC = os.path.join(ROOT, '_origen', 'media')  # originales descargados de la web (no van al repo)
MAP = json.load(open(os.path.join(ROOT, 'src', 'media_map.json'), encoding='utf-8'))
EXTRA_MAP_FILE = os.path.join(ROOT, 'src', 'media_map_extra.json')
EXTRA = json.load(open(EXTRA_MAP_FILE, encoding='utf-8')) if os.path.exists(EXTRA_MAP_FILE) else {}
SITE = 'https://onlyuniversity.es'
NOINDEX = True
WA = '34691395742'

PAGES = {  # archivo de origen -> ruta publicada (las mismas URLs que la web actual)
    'home': '', 'top-destino': 'top-destino/',
}


def out_path(stem):
    if stem in PAGES:
        return PAGES[stem]
    return stem.replace('__', '/') + '/'


def read(rel):
    p = os.path.join(ORIG, rel)
    if os.path.exists(p + '.gz'):
        return gzip.open(p + '.gz', 'rt', encoding='utf-8').read()
    return open(p, encoding='utf-8').read()


# ------------------------------------------------------------------ imágenes
def media_key(url):
    """URL de wp-content/uploads -> clave del archivo original (AAAA_MM_nombre)."""
    m = re.search(r'/wp-content/uploads/(\d{4})/(\d{2})/([^?#"\s]+)', url)
    if not m:
        return None
    y, mo, name = m.groups()
    name = urllib.parse.unquote(name)
    cands = [name, re.sub(r'-\d+x\d+(\.\w+)$', r'\1', name)]
    out = []
    for n in cands:
        k = f'{y}_{mo}_{n}'
        out += [k, re.sub(r'(\.\w+)$', r'-scaled\1', k), k.replace('-scaled', '')]
    for k in out:
        if k in MAP or k in EXTRA:
            return k
    for k in out:  # convertir al vuelo si tenemos el original
        if os.path.exists(os.path.join(MEDIA_SRC, k)):
            return convert(k)
    return None


def slug(s):
    s = re.sub(r'\.\w+$', '', s.lower())
    s = re.sub(r'^\d{4}_\d{2}_', '', s)
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')[:70]


def convert(key):
    src = os.path.join(MEDIA_SRC, key)
    try:
        im = Image.open(src)
        im.load()
    except Exception:
        return None
    name = 'o-' + slug(key)
    w, h = im.size
    alpha = im.mode in ('RGBA', 'LA', 'P')
    im = im.convert('RGBA' if alpha else 'RGB')
    widths = [min(w, 1600)] + [x for x in (1000, 600) if x < min(w, 1600) - 100]
    for i, tw in enumerate(widths):
        th = round(h * tw / w)
        fn = f'{name}.webp' if i == 0 else f'{name}-{tw}.webp'
        out = os.path.join(IMG, fn)
        if not os.path.exists(out):
            im.resize((tw, th), Image.LANCZOS).save(out, 'WEBP', quality=72 if alpha else 68, method=6)
    EXTRA[key] = {'name': name, 'w': widths[0], 'h': round(h * widths[0] / w), 'widths': widths}
    return key


def info(key):
    return MAP.get(key) or EXTRA.get(key)


def file_for(key, width):
    m = info(key)
    ws = m['widths']
    return f"{m['name']}.webp" if width == ws[0] else f"{m['name']}-{width}.webp"


def best(key, target=1000):
    m = info(key)
    ws = sorted(m['widths'])
    w = next((x for x in ws if x >= target), ws[-1])
    return file_for(key, w)


def srcset(key, rel):
    m = info(key)
    return ', '.join(f"{rel}assets/img/{file_for(key, w)} {w}w" for w in sorted(m['widths']))


# ------------------------------------------------------------------ enlaces
def rel_prefix(path):
    return '../' * path.count('/')


# Enlaces viejos que la web actual redirige (301): se enlaza directamente al destino final (sin pasar por un 404)
REDIRECTS = {
    'politica-de-privacidad/': 'politica-privacidad/',
    'viajes-fin-de-carrera/': '',
    'top-destino/viaje-fin-carrera-riviera-maya.php': 'top-destino/viaje-fin-carrera-riviera-maya/',
    'top-destino/crucero-universitario.php': 'top-destino/crucero-universitario/',
    'blog/viaje-universitario-riviera-maya/': 'viaje-universitario-a-riviera-maya/',
    'top-destino/': 'top-destinos/',
}


def fix_url(u, rel, kind='link'):
    """Convierte URLs absolutas de onlyuniversity.es en relativas; imágenes a WebP."""
    if not u:
        return u
    u = u.strip()
    if re.match(r'^https?://(www\.)?onlyuniversity\.es', u) or u.startswith('/'):
        if '/wp-content/uploads/' in u:
            k = media_key(u)
            if k:
                return rel + 'assets/img/' + (best(k, 1600) if kind == 'full' else best(k))
            return u if u.startswith('http') else SITE + u
        p = re.sub(r'^https?://(www\.)?onlyuniversity\.es', '', u)
        if p.startswith('/wp-') or p.startswith('/feed'):
            return SITE + p
        path, _, frag = p.partition('#')
        path, _, query = path.partition('?')
        path = path.lstrip('/')
        if path and not path.endswith('/') and '.' not in path.split('/')[-1]:
            path += '/'
        path = re.sub(r'^destinos/', 'top-destino/', path)
        if path in REDIRECTS:
            path = REDIRECTS[path]
            frag = '' if not path else frag
        out = rel + path if path else (rel or './')
        if query:
            out += '?' + query
        if frag:
            out += '#' + frag
        return out
    return u


# ------------------------------------------------------------------ CSS
def rewrite_css(css, rel_css):
    """rel_css: prefijo desde assets/css/p/ hasta la raíz ('../../../')."""
    def url_rep(m):
        q, u = m.group(1), m.group(2)
        if u.startswith('data:'):
            return m.group(0)
        base = u.split('?')[0].split('#')[0]
        if re.search(r'\.(woff2?|ttf|otf|eot)$', base):
            fn = base.split('/')[-1]
            if os.path.exists(os.path.join(ROOT, 'assets', 'fonts', 'wp', fn)):
                return f'url({rel_css}assets/fonts/wp/{fn})'
            return m.group(0) if base.startswith('http') else f'url({SITE}{base})'
        if '/wp-content/uploads/' in base:
            k = media_key(base)
            if k:
                return f'url({rel_css}assets/img/{best(k, 1600)})'
        if base.startswith('/'):
            return f'url({SITE}{base})'
        return m.group(0)
    # fondos de tarjetas del blog/listados (e-loop-item): se ven a ~400 px, basta la versión de 600 px
    def loop_rule(m):
        return re.sub(r'url\(\s*(["\']?)([^"\')]+wp-content/uploads/[^"\')]+)\1\s*\)',
                      lambda u: f'url({rel_css}assets/img/{best(media_key(u.group(2)), 600)})' if media_key(u.group(2)) else u.group(0),
                      m.group(0))
    css = re.sub(r'[^{}]*\.e-loop-item-\d+[^{}]*\{[^{}]*\}', loop_rule, css)

    # en móvil, la misma foto de fondo en 1000 px (justo detrás de su regla: misma cascada, mismo aspecto)
    def mobile_bg(m):
        sel, decl = m.group(1), m.group(2)
        if sel.strip().startswith('@') or 'e-loop-item' in sel:
            return m.group(0)
        u = re.search(r'url\(\s*["\']?([^"\')]+wp-content/uploads/[^"\')]+?)["\']?\s*\)', decl)
        k = media_key(u.group(1)) if u else None
        if not k or best(k, 1000) == best(k, 1600):
            return m.group(0)
        imp = '!important' if re.search(r'background(-image)?:[^;}]*url\([^)]*\)[^;}]*!important', decl) else ''
        return (m.group(0) + '@media (max-width:767px){%s{background-image:url(%sassets/img/%s)%s}}'
                % (sel.strip(), rel_css, best(k, 1000), imp))
    css = re.sub(r'([^{}]+)\{([^{}]*background(?:-image)?:[^{}]*wp-content/uploads[^{}]*)\}', mobile_bg, css)
    css = re.sub(r'url\(\s*(["\']?)([^"\')]+)\1\s*\)', url_rep, css)
    css = re.sub(r'@import url\(https://fonts\.googleapis\.com[^)]*\);', '', css)
    return css


SAFELIST = {
    'standard': ['animated', 'animated-slow', 'animated-fast', 'fadeIn', 'fadeInUp', 'fadeInDown', 'rollIn', 'slideInDown',
                 'elementor-invisible', 'e-lazyloaded', 'ou-header-azul', 'elementor-sticky', 'elementor-sticky--active',
                 'elementor-sticky--effects', 'elementor-sticky__spacer', 'is-open', 'highlighted', 'has-submenu',
                 'e-off-canvas__no-scroll', 'ou-contenedor-oculto', 'elementor-toc--collapsed', 'elementor-active',
                 'elementor-item-active', 'e-gallery-container', 'e-gallery-grid', 'e-gallery--ltr', 'e-gallery--lazyload',
                 'e-gallery-image-loaded', 'e-widget-swiper', 'ou-lb', 'active', 'done', 'ready', 'sent', 'error'],
    'greedy': [r'^swiper', r'^ti-', r'^e-gallery', r'^elementor-toc', r'^ou-story', r'^ou-faq', r'^ou-gallery', r'^ou-acf',
               r'^elementor-lightbox', r'^dialog', r'^elementor-message', r'^elementor-error', r'^e-off-canvas',
               r'^elementor-background-video', r'^elementor-video', r'^elementor-swiper', r'^elementor-nav-menu',
               r'^sub-', r'^sm-', r'^ou-lb'],
}


def purge(html_file, css_file, out_file):
    cfg = os.path.join(ROOT, 'tools', '.tmp', 'purgecss.config.cjs')
    greedy = ', '.join('/' + g.replace('/', r'\/') + '/' for g in SAFELIST['greedy'])
    std = json.dumps(SAFELIST['standard'])
    open(cfg, 'w').write('module.exports = {fontFace: true, keyframes: true, safelist: {standard: %s, greedy: [%s]}};\n' % (std, greedy))
    tmp = os.path.join(ROOT, 'tools', '.tmp', 'out', 'x')
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    # primero se lee el CSS como lo lee un navegador (la web actual tiene alguna llave suelta que el navegador ignora)
    subprocess.run([os.path.join(NODE, 'lightningcss'), '--error-recovery', css_file, '-o', css_file],
                   check=True, capture_output=True)
    subprocess.run([os.path.join(NODE, 'purgecss'), '--css', css_file, '--content', html_file,
                    os.path.join(ROOT, 'assets', 'js', 'replica.js'), '--config', cfg, '--output', os.path.dirname(tmp)],
                   check=True, capture_output=True)
    purged = os.path.join(os.path.dirname(tmp), os.path.basename(css_file))
    subprocess.run([os.path.join(NODE, 'lightningcss'), '--minify', '--targets', '>= 0.25%', purged, '-o', out_file],
                   check=True, capture_output=True)
    os.remove(purged)


# ------------------------------------------------------------------ HTML
KEEP_META = re.compile(r'^(description|robots|viewport|twitter:.*)$')


def clean_head(soup, rel, path):
    head = soup.head
    keep = []
    for el in list(head.children):
        if isinstance(el, NavigableString):
            continue
        n = el.name
        if n == 'meta' and (el.get('charset') or KEEP_META.match(el.get('name', '') or '') or (el.get('property', '') or '').startswith(('og:', 'article:'))):
            keep.append(el)
        elif n == 'title':
            keep.append(el)
        elif n == 'link' and el.get('rel') and ('canonical' in el['rel'] or 'icon' in el['rel'] or 'apple-touch-icon' in el['rel']):
            keep.append(el)
        elif n == 'script' and el.get('type') == 'application/ld+json':
            keep.append(el)
        el.extract()
    for el in keep:
        if el.name == 'meta' and el.get('name') == 'robots' and NOINDEX:
            el['content'] = 'noindex, nofollow'
        if el.name == 'link' and ('icon' in el['rel'] or 'apple-touch-icon' in el['rel']):
            el['href'] = fix_url(el['href'], rel)
        if el.name == 'meta' and el.get('property') in ('og:image', 'og:image:secure_url', 'twitter:image') \
                or (el.name == 'meta' and el.get('name') == 'twitter:image'):
            # la foto para compartir apunta a la copia WebP de la web nueva (las rutas de WordPress desaparecerán)
            k = media_key(el.get('content', ''))
            if k:
                el['content'] = SITE + '/assets/img/' + best(k, 1600)
        head.append(el)
        head.append('\n')
    if NOINDEX and not head.find('meta', attrs={'name': 'robots'}):
        m = soup.new_tag('meta', attrs={'name': 'robots', 'content': 'noindex, nofollow'})
        head.append(m)
    return head


def lazy_imgs(soup):
    # LiteSpeed: <img data-lazyloaded data-src=...> + <noscript><img src=...></noscript>
    for ns in soup.find_all('noscript'):
        ns.decompose()
    for img in soup.find_all('img'):
        if img.get('data-lazyloaded') or img.get('data-src'):
            for a in ('src', 'srcset', 'sizes'):
                if img.get('data-' + a):
                    img[a] = img['data-' + a]
                    del img['data-' + a]
            img.attrs.pop('data-lazyloaded', None)
            if not img.get('fetchpriority') and img.get('loading') != 'eager':
                img['loading'] = 'lazy'
    for fr in soup.find_all('iframe'):
        if fr.get('data-litespeed-src') or fr.get('data-src-cmplz'):
            fr['src'] = fr.get('data-src-cmplz') or fr['data-litespeed-src']
            for a in ('data-litespeed-src', 'data-src-cmplz', 'data-lazyloaded', 'data-deferlazy', 'data-placeholder-image',
                      'data-cmplz-target', 'data-category', 'data-service'):
                fr.attrs.pop(a, None)
            fr['class'] = [c for c in fr.get('class', []) if not c.startswith('cmplz')]
            fr['loading'] = 'lazy'
            fr['title'] = fr.get('title') or 'Mapa de Only University en Google Maps'
            par = fr.find_parent(class_='cmplz-placeholder-parent')
            if par:
                par['class'] = [c for c in par['class'] if not c.startswith('cmplz')]


def rewrite_imgs(soup, rel):
    first = True
    for img in soup.find_all('img'):
        src = img.get('src', '')
        k = media_key(src) if '/wp-content/uploads/' in src else None
        if not k:
            if src.startswith(('http', '/')):
                img['src'] = fix_url(src, rel)
            continue
        m = info(k)
        img['src'] = rel + 'assets/img/' + best(k)
        if len(m['widths']) > 1:
            img['srcset'] = srcset(k, rel)
            if not img.get('sizes'):
                w = img.get('width')
                img['sizes'] = f'(max-width: {w}px) 100vw, {w}px' if w and str(w).isdigit() else '100vw'
        else:
            img.attrs.pop('srcset', None)
            img.attrs.pop('sizes', None)
        if not img.get('width') or not img.get('height'):
            img['width'], img['height'] = str(m['w']), str(m['h'])
        img['decoding'] = 'async'


def _settings(el):
    try:
        return json.loads(el.get('data-settings') or '{}')
    except ValueError:
        return {}


def tune_imgs(soup):
    """Solo carga: tamaño real de cada foto en carruseles y prioridad para la primera foto visible."""
    for w in soup.select('.elementor-widget-image-carousel'):
        st = _settings(w)
        d = int(st.get('slides_to_show') or 3)
        t = int(st.get('slides_to_show_tablet') or (1 if d == 1 else 2))
        m = int(st.get('slides_to_show_mobile') or 1)
        for img in w.select('img[srcset]'):
            img['sizes'] = f'(max-width: 767px) {100 // m}vw, (max-width: 1024px) {100 // t}vw, {100 // d}vw'
    for img in soup.select('.ou-gallery-code__card img[srcset], .ou-acf-carousel__card img[srcset]'):
        img['sizes'] = '(max-width: 767px) 100vw, (max-width: 1024px) 50vw, 25vw'
    # primera sección de la página (no la cabecera): sus fotos no esperan, y la primera va con prioridad
    doc = soup.select_one('[data-elementor-type="wp-page"], [data-elementor-type="single-post"], [data-elementor-type="single-page"], [data-elementor-type="wp-post"]')
    first = doc.select_one('.e-con.e-parent') if doc else None
    for img in soup.select('img[loading="eager"]'):
        if not (first and first in img.parents):
            img['loading'] = 'lazy'
    if first:
        imgs = [i for i in first.find_all('img') if not i.find_parent(class_='swiper-slide') or
                i.find_parent(class_='swiper-slide') is first.select_one('.swiper-slide')]
        for n, img in enumerate(imgs):
            img.attrs.pop('loading', None)
            if n == 0:
                img['fetchpriority'] = 'high'


def hero_poster(soup, rel):
    """Vídeo de portada: su primer fotograma se ve al instante (antes, hueco gris hasta que cargaba el vídeo)."""
    box = None
    for el in soup.select('[data-settings*="background_video_link"]'):
        box = el.select_one('.elementor-background-video-container')
        if box:
            break
    if not box:
        return
    box['class'] = box.get('class', []) + ['ou-hero-poster']
    d, m = f'{rel}assets/video/hero-poster.webp', f'{rel}assets/video/hero-poster-movil.webp'
    soup.head.append(BeautifulSoup(
        f'<link rel="preload" as="image" href="{m}" media="(max-width: 767px)" fetchpriority="high">'
        f'<link rel="preload" as="image" href="{d}" media="(min-width: 768px)" fetchpriority="high">'
        f'<style>.ou-hero-poster{{background:url({d}) center/cover no-repeat}}'
        f'@media (max-width:767px){{.ou-hero-poster{{background-image:url({m})}}}}</style>', 'html.parser'))


def css_rules(css):
    """(media, selector, declaraciones) de cada regla, con la @media que la envuelve."""
    out, stack, i, n = [], [], 0, len(css)
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    n = len(css)
    while i < n:
        j = css.find('{', i)
        k = css.find('}', i)
        if j == -1 and k == -1:
            break
        if k != -1 and (j == -1 or k < j):
            if stack:
                stack.pop()
            i = k + 1
            continue
        prelude = css[i:j].strip()
        if prelude.startswith('@media') or prelude.startswith('@supports') or prelude.startswith('@layer'):
            stack.append(prelude)
            i = j + 1
            continue
        end = css.find('}', j)
        if prelude.startswith('@'):  # @font-face, @keyframes…: se saltan
            depth, m = 0, j
            while m < n:
                if css[m] == '{':
                    depth += 1
                elif css[m] == '}':
                    depth -= 1
                    if depth == 0:
                        break
                m += 1
            i = m + 1
            continue
        out.append((' '.join(x for x in stack if x.startswith('@media')), prelude, css[j + 1:end]))
        i = end + 1
    return out


def hero_bg_preload(soup, css):
    """Si la primera sección tiene foto de fondo (CSS), se pide al principio: es lo primero que se ve."""
    doc = soup.select_one('[data-elementor-type="wp-page"], [data-elementor-type="single-post"], [data-elementor-type="single-page"], [data-elementor-type="wp-post"]')
    first = doc.select_one('.e-con.e-parent') if doc else None
    if not first or first.select_one('.ou-hero-poster'):
        return
    ident = first.get('data-id')
    found = {}
    for media, sel, decl in css_rules(css):
        if f'.elementor-element-{ident}' not in sel or 'background-image' not in decl:
            continue
        if not any(re.search(rf'\.elementor-element-{ident}(?![\w-])(:not\([^)]*\))?\s*$', x.strip()) for x in sel.split(',')):
            continue
        m = re.search(r'background-image:\s*url\(["\']?([^)"\']+)', decl)
        if not m:
            continue
        dev = 'mobile' if '767' in media else ('tablet' if '1024' in media else ('desktop' if not media else None))
        if dev:
            found[dev] = m.group(1)
    if not found:
        return
    d = found.get('desktop'); t = found.get('tablet', d); mo = found.get('mobile', t)
    links = []
    if mo == t == d:
        links.append((d, None))
    else:
        if mo: links.append((mo, '(max-width: 767px)'))
        if t: links.append((t, '(min-width: 768px) and (max-width: 1024px)' if d else '(min-width: 768px)'))
        if d and d != t: links.append((d, '(min-width: 1025px)'))
    for href, media in links:
        a = f' media="{media}"' if media else ''
        soup.head.append(BeautifulSoup(f'<link rel="preload" as="image" href="{href}"{a} fetchpriority="high">', 'html.parser'))


def rewrite_links(soup, rel):
    for tag, attr in (('a', 'href'), ('form', 'action'), ('link', 'href')):
        for el in soup.find_all(tag):
            if tag == 'link' and 'canonical' in (el.get('rel') or []):
                continue  # el canonical se queda absoluto (https://onlyuniversity.es/...), como en la web actual
            if el.get(attr):
                kind = 'full' if tag == 'a' and '/wp-content/uploads/' in el[attr] else 'link'
                el[attr] = fix_url(el[attr], rel, kind)
    for el in soup.select('[data-thumbnail]'):
        k = media_key(el['data-thumbnail'])
        if k:
            el['data-thumbnail'] = rel + 'assets/img/' + best(k, 600)
    for el in soup.select('[style*="wp-content/uploads"]'):
        el['style'] = re.sub(r'url\((["\']?)([^)"\']+)\1\)', lambda m: 'url(%s)' % fix_url(m.group(2), rel, 'full'), el['style'])


def strip_junk(soup):
    for s in soup.find_all('script'):
        if s.get('type') != 'application/ld+json':
            s.decompose()
    for sel in ['#cmplz-cookiebanner-container', '#cmplz-manage-consent', '.cmplz-cookiebanner', '#wpadminbar',
                'link[rel=stylesheet]', '.elementor-shortcode > link', '[data-service="Trustindex-reseas"]']:
        for el in soup.select(sel):
            el.decompose()
    for c in soup.find_all(string=lambda t: isinstance(t, Comment)):
        c.extract()
    for el in soup.select('[style*="opacity: 0;height: 0"]'):  # Trustindex lo muestra con su JS
        el['style'] = ''
    for pre in soup.select('pre.ti-widget'):
        pre.name = 'div'


def youtube(soup):
    """Vídeos de YouTube (bloqueados por Complianz en la web actual): se insertan al cargar con youtube-nocookie."""
    for w in soup.select('[data-cmplz-elementor-settings]'):
        try:
            st = json.loads(w['data-cmplz-elementor-settings'])
        except Exception:
            continue
        url = st.get('youtube_url', '')
        m = re.search(r'(?:v=|youtu\.be/|embed/)([\w-]{11})', url)
        if m:
            w['data-yt'] = m.group(1)
            w['data-settings'] = w['data-cmplz-elementor-settings']
        for a in ('data-cmplz-elementor-settings', 'data-placeholder-image', 'data-category', 'data-service'):
            w.attrs.pop(a, None)
        w['class'] = [c for c in w.get('class', []) if not c.startswith('cmplz')]


def toc(soup):
    """Índice de contenidos de Elementor, generado aquí en vez de con JS."""
    for w in soup.select('.elementor-widget-table-of-contents'):
        st = json.loads(w.get('data-settings', '{}'))
        tags = st.get('headings_by_tags', ['h2', 'h3', 'h4', 'h5', 'h6'])
        scope = soup.select_one('[data-elementor-type="wp-post"], [data-elementor-type="single-post"]') or soup.body
        heads = [h for h in scope.find_all(tags) if not h.find_parent(class_='elementor-widget-table-of-contents')
                 and not h.find_parent(['header', 'footer']) and not h.find_parent(attrs={'data-elementor-type': ['header', 'footer']})
                 and h.get_text(strip=True)]
        body = w.select_one('.elementor-toc__body')
        if not body:
            continue
        body.clear()
        ul_html, stack = '', []
        levels = [int(h.name[1]) for h in heads]
        top = min(levels) if levels else 2
        out, cur = [], None
        tag = 'ol' if st.get('marker_view') == 'numbers' else 'ul'
        depth = 0
        html_parts = [f'<{tag} class="elementor-toc__list-wrapper">']
        prev = top
        for i, h in enumerate(heads):
            lvl = int(h.name[1]) if st.get('hierarchical_view') == 'yes' else top
            anchor = soup.new_tag('span', attrs={'id': f'elementor-toc__heading-anchor-{i}', 'class': 'elementor-menu-anchor '})
            h.insert_before(anchor)
            if i:
                if lvl > prev:
                    html_parts.append(f'<{tag} class="elementor-toc__list-wrapper">' * (lvl - prev))
                elif lvl < prev:
                    html_parts.append(f'</li></{tag}>' * (prev - lvl) + '</li>')
                else:
                    html_parts.append('</li>')
            cls = 'elementor-toc__list-item-text elementor-toc__top-level-heading' if lvl == top else 'elementor-toc__list-item-text'
            html_parts.append(f'<li class="elementor-toc__list-item"><div class="elementor-toc__list-item-text-wrapper">'
                              f'<a href="#elementor-toc__heading-anchor-{i}" class="{cls}">{htmlmod.escape(h.get_text(" ", strip=True))}</a></div>')
            prev = lvl
        if heads:
            html_parts.append(f'</li></{tag}>' * (prev - top) + f'</li></{tag}>')
        body.append(BeautifulSoup(''.join(html_parts), 'html.parser'))


def marker_font(css):
    """Fichero de Permanent Marker (latino) que usa de verdad el navegador: el último @font-face declarado."""
    faces = [m.group(0) for m in re.finditer(r'@font-face\s*\{[^}]*\}', css)
             if re.search(r'font-family:\s*["\']?Permanent Marker', m.group(0)) and re.search(r'unicode-range:\s*U\+0000', m.group(0))]
    src = re.search(r'url\(["\']?([^)"\']+)', faces[-1]).group(1) if faces else ''
    return src.split('/')[-1] or 'permanentmarker-02e1c347.woff2'


def extra_head(soup, rel, css_href, has_swiper, font='permanentmarker-02e1c347.woff2'):
    head = soup.head
    for f in [font]:
        head.append(BeautifulSoup(f'<link rel="preload" href="{rel}assets/fonts/wp/{f}" as="font" type="font/woff2" crossorigin>', 'html.parser'))
    head.append(BeautifulSoup(f'<link rel="stylesheet" href="{css_href}">', 'html.parser'))
    hero_poster(soup, rel)
    body = soup.body
    if has_swiper:
        body.append(BeautifulSoup(f'<script src="{rel}assets/js/swiper-bundle.min.js" defer></script>', 'html.parser'))
    body.append(BeautifulSoup(f'<script src="{rel}assets/js/replica.js" defer></script>', 'html.parser'))
    body['data-wa'] = WA


def page_css(stem, soup):
    """CSS de la página: el combinado de LiteSpeed + lo que Elementor cargaba aparte."""
    h = read(f'html/{stem}.html')
    parts = []
    for href in re.findall(r'<link[^>]+rel=["\']stylesheet["\'][^>]*href=["\']([^"\']+)', h) + \
                re.findall(r'<link[^>]+href=["\']([^"\']+)["\'][^>]*rel=["\']stylesheet', h):
        fn = href.split('?')[0].split('/')[-1]
        if 'litespeed/css' in href:
            parts.append(read('css/' + fn))
    parts.append(read('ext/google-fonts.css').replace('__FONTS__', '/__ROOT__/assets/fonts/wp'))
    if soup.select('.ti-widget'):
        parts.append(read('ext/trustindex.css'))
    if soup.select('.swiper'):
        parts.append(read('ext/swiper.css'))
    parts.append(open(os.path.join(ROOT, 'assets', 'css', 'replica.css'), encoding='utf-8').read())
    css = '\n'.join(dict.fromkeys(parts))
    # solo los juegos de letras latinos (el resto nunca se usa en la web) y fuera el visor de Trustindex (no se usa)
    def keep_face(m):
        r = re.search(r'unicode-range:\s*([^;}]+)', m.group(0))
        return m.group(0) if not r or re.match(r'U\+0(000|100)-', r.group(1).strip()) else ''
    css = re.sub(r'@font-face\s*\{[^}]*\}', keep_face, css)
    css = local_trustindex_fonts(css)
    css = re.sub(r'[^{}]*\.ti-widget-lightbox[^{}]*\{[^{}]*\}', '', css)
    return css


def _face_key(block):
    g = lambda k, d='': (re.search(k + r':\s*([^;}]+)', block) or [None, d])[1].strip().strip('"\'')
    return (g('font-style', 'normal'), g('font-weight', '400'), g('unicode-range', '')[:11])


def local_trustindex_fonts(css):
    """Las reseñas usan Poppins desde cdn.trustindex.io: se apuntan a los mismos Poppins que ya sirve la web."""
    local = {}
    for m in re.finditer(r'@font-face\s*\{[^}]*\}', css):
        b = m.group(0)
        if re.search(r'font-family:\s*["\']?Poppins["\']?\s*;', b):
            local.setdefault(_face_key(b), re.search(r'src:\s*([^;}]+)', b).group(1))

    def fix(m):
        b = m.group(0)
        if 'Trustindex Poppins' not in b:
            return b
        src = local.get(_face_key(b))
        return re.sub(r'src:\s*[^;}]+', 'src:' + src, b) if src else b
    return re.sub(r'@font-face\s*\{[^}]*\}', fix, css)


# Precios: los de la ficha de cada destino (la portada y "Top destinos" de la web actual tenían otros; Pablo los aprobó así)
PRECIOS = {'malta': 'desde 549 €', 'crucero islas griegas': 'desde 949 €', 'tailandia': 'desde 1.849 €', 'cuba': 'desde 1.049 €'}


def precios(soup):
    for h in soup.select('.elementor-heading-title'):
        nombre = h.get_text(' ', strip=True).lower()
        if nombre not in PRECIOS:
            continue
        w = h.find_parent(class_='elementor-widget')
        nxt = w.find_next_sibling(class_='elementor-widget') if w else None
        t = nxt.select_one('.elementor-heading-title') if nxt else None
        if t and re.fullmatch(r'desde [\d.]+ €', t.get_text(strip=True)):
            t.string = PRECIOS[nombre]


# ---------------------------------------------------------------- SEO invisible
# Nada de esto se ve en la página: textos para Google (título de pestaña y descripción), datos estructurados,
# textos alternativos de fotos y nombres accesibles de enlaces. Los textos visibles siguen siendo los de la web actual.
TITULOS = {  # solo los que pasaban de ~65 caracteres o llevaban adornos (▷ ☀ >☀>)
    'contacto/': 'Contacto | Only University, viajes fin de carrera',
    'crucero-universitario-2019-una-experiencia-unica/': 'Crucero Universitario 2019 | Only University',
    'las-5-mejores-discotecas-para-salir-por-alicante-en-verano/': 'Las 5 mejores discotecas de Alicante en verano',
    'punta-cana-o-riviera-maya-que-destino-elegir-para-tu-viaje-fin-de-carrera/': 'Punta Cana o Riviera Maya: ¿cuál elegir? | Only University',
    'open-groups/': 'Open Groups: viaja con otros universitarios | Only University',
    'top-destino/crucero-universitario/': 'Crucero universitario por el Mediterráneo | Only University',
    'top-destino/viaje-fin-carrera-islas-griegas/': 'Viaje fin de carrera Islas Griegas | Only University',
    'top-destino/viaje-fin-carrera-malta/': 'Viaje fin de carrera Malta | Only University',
    'top-destino/viaje-fin-carrera-punta-cana/': 'Viaje fin de carrera Punta Cana | Only University',
    'top-destino/viaje-fin-carrera-riviera-maya/': 'Viaje fin de carrera Riviera Maya | Only University',
    'top-destino/viaje-fin-carrera-tailandia/': 'Viaje fin de carrera Tailandia | Only University',
}
DESCRIPCIONES = {  # las que faltaban, eran de relleno («¡GRACIAS!», «Queda expresamente prohibido:») o pasaban de 160
    '': 'Viajes de fin de carrera para universitarios. Organizamos vuestro viaje de estudios con financiación y plazos flexibles. ¡Pide presupuesto!',
    '6-destinos-top-para-viajar-mientras-estudias/': 'La universidad es la mejor época para viajar: te damos 5 razones y 6 destinos top para aprovechar al máximo tus años de estudiante.',
    'crucero-universitario-2019-una-experiencia-unica/': 'Así es el Crucero Universitario: una semana por el Mediterráneo con más de 1.000 universitarios, todo incluido, excursiones y fiestas a bordo.',
    'crucero-universitario-2020/': 'Toda la información del Crucero Universitario 2020: fiesta a bordo, todo incluido y las ciudades más emblemáticas del Mediterráneo.',
    'las-5-mejores-discotecas-para-salir-por-alicante-en-verano/': 'Las 5 mejores discotecas para salir por Alicante en verano: locales al aire libre, tardeo y fiesta hasta que salga el sol.',
    'malta-el-viaje-universitario-mas-barato/': 'Malta, el viaje universitario más barato: 7 noches con pulsera todo incluido, playas de agua cristalina, discotecas y actividades.',
    'punta-cana-o-riviera-maya-que-destino-elegir-para-tu-viaje-fin-de-carrera/': '¿Dudas entre Punta Cana y Riviera Maya para tu viaje fin de carrera? Te contamos qué tienen en común y en qué se diferencian.',
    'viaje-universitario-a-punta-cana/': 'Viaje universitario a Punta Cana: hotel 5* con pulsera todo incluido, vuelo directo desde España, traslados, seguro médico y actividades.',
    'viaje-universitario-a-riviera-maya/': 'Viaje universitario a Riviera Maya: resort 5* con pulsera todo incluido, playas paradisiacas, piscinas naturales y cultura maya.',
    'que-hacer-si-te-pones-enfermo-en-punta-cana-riviera-maya-o-malta-protocolo-y-a-quien-avisar-primero/': 'Qué hacer si te pones enfermo en tu viaje fin de carrera a Punta Cana, Riviera Maya o Malta: a quién avisar primero y qué hospitales usar.',
    'roaming-y-conexion-a-internet-en-malta-punta-cana-y-riviera-maya-como-no-quedarte-sin-datos/': 'Roaming, eSIM o wifi del hotel: qué compensa en tu viaje fin de carrera a Malta, Punta Cana o Riviera Maya para no quedarte sin datos.',
    'aviso-legal/': 'Aviso legal de Only University (OCIOGRUPO INFINITY TRAVEL S.L.): datos identificativos y condiciones de uso de onlyuniversity.es.',
    'blog/': 'Blog de Only University: guías, consejos y destinos para organizar tu viaje fin de carrera a Punta Cana, Riviera Maya, Malta y más.',
    'politica-privacidad/': 'Política de privacidad de Only University: quién trata tus datos, con qué finalidad y cómo ejercer tus derechos.',
}
SIN_INDEXAR = {'gracias-formulario/'}  # la página de «gracias» del formulario no debe salir en Google
PRIMER_H1 = {'aviso-legal/', 'politica-privacidad/', 'politica-de-cookies/', 'top-destinos/'}  # no tenían H1
DESTINOS_ALT = {'punta-cana': 'Punta Cana', 'riviera-maya': 'Riviera Maya', 'malta': 'Malta', 'cuba': 'Cuba',
                'tailandia': 'Tailandia', 'tenerife': 'Tenerife'}
EMPRESA = {
    '@type': 'Organization', '@id': SITE + '/#organization', 'name': 'Only University',
    'legalName': 'OCIOGRUPO INFINITY TRAVEL S.L.', 'taxID': 'B26621565', 'url': SITE + '/',
    'email': 'info@onlyuniversity.es', 'telephone': '+34 691 395 742',
    'address': {'@type': 'PostalAddress', 'streetAddress': 'Avda. Comunitat Valenciana 53, 7-2', 'postalCode': '03201',
                'addressLocality': 'Elche', 'addressRegion': 'Alicante', 'addressCountry': 'ES'},
    'sameAs': ['https://www.instagram.com/onlyuniversity/', 'https://www.tiktok.com/@only_university',
               'https://www.youtube.com/channel/UCQtXW2g7dRc-jrLkgstJ9SA'],
}

ALT_BASURA = re.compile(r'ChatGPT Image|^IMG_|^PXL_|^Copia de|\(\d+\)|_\d{3,}|^[a-z0-9]+(-[a-z0-9]+)+-\d+$')


def alt_foto(src):
    """Texto alternativo a partir del nombre de la foto (los nombres ya describen lo que sale). '' = decorativa."""
    n = re.sub(r'(-\d{3,4})?\.webp$', '', os.path.basename(src))
    n = re.sub(r'-\d{2}$', '', n)
    if n in ('o-logo', 'logo-only-university'):
        return 'Only University'
    for k, v in DESTINOS_ALT.items():
        if n == 'viaje-fin-de-carrera-' + k:
            return f'Viaje fin de carrera a {v}'
    return {
        'viaje-fin-de-carrera-only-university': 'Grupo de universitarios en su viaje fin de carrera con Only University',
        'viaje-fin-de-carrera-blog': 'Viaje fin de carrera con Only University',
        'crucero-universitario-mediterraneo': 'Crucero universitario por el Mediterráneo',
        'crucero-islas-griegas-fin-de-carrera': 'Crucero fin de carrera por las Islas Griegas',
        'only-university-equipo': 'Universitarios viajando con Only University',
        'sello-el-mejor-viaje-de-tu-vida': 'El mejor viaje de tu vida',
        'mapa-elche-alicante': 'Mapa de España con Only University en Elche (Alicante)',
        'papeletas-rifa-viaje-fin-de-carrera': 'Papeletas de rifa para financiar el viaje fin de carrera',
        'colonias-merchandising-financiacion': 'Colonias para vender y financiar el viaje fin de carrera',
    }.get(n, '')  # pinceladas, flechas, dibujos e iconos junto a un texto: decorativos, alt vacío es lo correcto


def img_size(web):
    """Ancho y alto de una imagen de assets/img a partir de su URL pública."""
    f = os.path.join(IMG, web.rsplit('/assets/img/', 1)[-1])
    if os.path.exists(f):
        with Image.open(f) as im:
            return im.size
    return None


def seo(soup, path):
    head = soup.head
    title = soup.title
    old_title = title.get_text(strip=True)
    new_title = TITULOS.get(path, old_title)
    title.string = new_title
    desc = head.find('meta', attrs={'name': 'description'})
    if path in DESCRIPCIONES:
        if not desc:
            desc = soup.new_tag('meta', attrs={'name': 'description'})
            title.insert_after(desc)
        desc['content'] = DESCRIPCIONES[path]
    d = desc['content'] if desc else ''
    if path in SIN_INDEXAR and not NOINDEX:
        head.find('meta', attrs={'name': 'robots'})['content'] = 'noindex, follow'

    def meta(attr, key, value, after=None):
        m = head.find('meta', attrs={attr: key})
        if value is None:
            if m:
                m.decompose()
            return
        if not m:
            m = soup.new_tag('meta', attrs={attr: key})
            (after or head.find('meta', attrs={'property': 'og:title'}) or title).insert_after(m)
        m['content'] = value
    for attr, key in (('property', 'og:title'), ('name', 'twitter:title')):
        m = head.find('meta', attrs={attr: key})
        if m and m.get('content') == old_title:
            m['content'] = new_title
    if d:
        meta('property', 'og:description', d)
        meta('name', 'twitter:description', d, head.find('meta', attrs={'name': 'twitter:title'}))
    meta('property', 'og:site_name', 'Only University')
    sec = head.find('meta', attrs={'property': 'article:section'})
    if sec and sec.get('content') == 'Uncategorized':
        sec.decompose()
    og = head.find('meta', attrs={'property': 'og:image'})
    size = img_size(og['content']) if og else None
    if size:
        meta('property', 'og:image:width', str(size[0]))
        meta('property', 'og:image:height', str(size[1]))
    if head.find('meta', attrs={'name': 'twitter:data1'}):
        meta('name', 'twitter:data1', 'Only University')
    main = soup.select_one('[data-elementor-type=wp-page], [data-elementor-type=single-post]')
    if head.find('meta', attrs={'name': 'twitter:data2'}) and main:
        mins = max(1, round(len(re.findall(r'\w+', main.get_text(' '))) / 200))
        meta('name', 'twitter:data2', f'{mins} minuto' + ('s' if mins > 1 else ''))

    # datos estructurados: los de Rank Math decían «Marca», autor «RechgoWeb» con enlace «#» y fotos de wp-content
    ld_old = head.find('script', type='application/ld+json')
    graph = json.loads(ld_old.string).get('@graph', []) if ld_old and ld_old.string else []
    types = {str(e.get('@type')) for e in graph}
    page_ld = next((e for e in graph if e.get('@type') == 'WebPage'), {})
    url = SITE + '/' + path
    img = og['content'] if og else None
    org = dict(EMPRESA)
    if os.path.exists(os.path.join(IMG, 'logo-only-university.webp')):
        org['logo'] = {'@type': 'ImageObject', 'url': SITE + '/assets/img/logo-only-university.webp', 'width': 400, 'height': 400}
    kind = {'blog/': 'CollectionPage', 'contacto/': 'ContactPage', 'conocenos/': 'AboutPage'}.get(path, 'WebPage')
    webpage = {'@type': kind, '@id': url + '#webpage', 'url': url, 'name': new_title, 'inLanguage': 'es',
               'isPartOf': {'@id': SITE + '/#website'}, 'about': {'@id': SITE + '/#organization'}}
    if d:
        webpage['description'] = d
    for k in ('datePublished', 'dateModified'):
        if page_ld.get(k):
            webpage[k] = page_ld[k]
    if img:
        im = {'@type': 'ImageObject', 'url': img}
        if size:
            im.update(width=size[0], height=size[1])
        webpage['primaryImageOfPage'] = im
    new = [org, {'@type': 'WebSite', '@id': SITE + '/#website', 'url': SITE + '/', 'name': 'Only University',
                 'inLanguage': 'es', 'publisher': {'@id': SITE + '/#organization'}}, webpage]
    if 'BlogPosting' in types:
        h1 = soup.find('h1')
        post = {'@type': 'BlogPosting', '@id': url + '#article', 'headline': (h1.get_text(' ', strip=True) if h1 else new_title)[:110],
                'mainEntityOfPage': {'@id': url + '#webpage'}, 'author': {'@id': SITE + '/#organization'},
                'publisher': {'@id': SITE + '/#organization'}, 'inLanguage': 'es'}
        if d:
            post['description'] = d
        if img:
            post['image'] = webpage['primaryImageOfPage']
        for k in ('datePublished', 'dateModified'):
            if page_ld.get(k):
                post[k] = page_ld[k]
        new.append(post)
    if ld_old:
        ld_old.string = json.dumps({'@context': 'https://schema.org', '@graph': new}, ensure_ascii=False, separators=(',', ':'))

    # cuerpo: solo atributos que no se ven
    if path in PRIMER_H1 and not soup.find('h1') and main:
        h = main.select_one('h2.elementor-heading-title')
        if h:
            h.name = 'h1'
    for i in soup.find_all('img'):
        # vacío, o el nombre del archivo de la cámara/móvil («IMG_8792», «PXL_2024…», «1 (4)», «ChatGPT Image…»)
        if not i.get('alt') or ALT_BASURA.search(i['alt']):
            i['alt'] = alt_foto(i.get('src', ''))
    for a in soup.find_all('a', href=True):
        if a.get_text(strip=True) or a.get('aria-label') or any(im.get('alt') for im in a.find_all('img')):
            continue
        if 'whatsapp.com' in a['href']:
            a['aria-label'] = 'WhatsApp'
        elif 'off_canvas' in urllib.parse.unquote(a['href']):
            a['aria-label'] = 'Menú'
        elif 'e-gallery-item' in (a.get('class') or []):
            a['aria-label'] = 'Ampliar foto'
    for v in soup.find_all('video', attrs={'role': 'presentation'}):
        del v['role']
        v['aria-hidden'] = 'true'
    for c in soup.select('.elementor-loop-container[role=list]'):
        if any(ch.name == 'a' or ch.get('role') != 'listitem' for ch in c.find_all(True, recursive=False)):
            del c['role']  # sus hijos no son elementos de lista: el rol estaba mal puesto
    skip = soup.select_one('a.skip-link[href="#content"]')
    if skip and not soup.find(id='content') and main and not main.get('id'):
        main['id'] = 'content'


def build_page(stem):
    path = out_path(stem)
    rel = rel_prefix(path)
    soup = BeautifulSoup(read(f'html/{stem}.html'), 'html.parser')
    lazy_imgs(soup)
    strip_junk(soup)
    youtube(soup)
    toc(soup)
    precios(soup)
    clean_head(soup, rel, path)
    rewrite_imgs(soup, rel)
    tune_imgs(soup)
    seo(soup, path)
    rewrite_links(soup, rel)
    has_swiper = bool(soup.select('.swiper'))
    css_name = (path.strip('/').replace('/', '--') or 'inicio') + '.css'
    css = page_css(stem, soup)
    extra_head(soup, rel, f'{rel}assets/css/p/{css_name}', has_swiper, marker_font(css))
    hero_bg_preload(soup, rewrite_css(css, rel).replace('/__ROOT__/', rel))
    doc = str(soup)
    if not doc.lstrip().lower().startswith('<!doctype'):
        doc = '<!DOCTYPE html>\n' + doc
    out = os.path.join(ROOT, path, 'index.html')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(doc)
    # CSS purgado para esta página
    pdir = os.path.join(ROOT, 'assets', 'css', 'p')
    os.makedirs(pdir, exist_ok=True)
    raw = os.path.join(ROOT, 'tools', '.tmp', css_name)
    os.makedirs(os.path.dirname(raw), exist_ok=True)
    open(raw, 'w', encoding='utf-8').write(rewrite_css(css, '../../../').replace('/__ROOT__/', '../../../'))
    purge(out, raw, os.path.join(pdir, css_name))
    return path


def main(only=None):
    stems = sorted(re.sub(r'\.html(\.gz)?$', '', f) for f in os.listdir(os.path.join(ORIG, 'html')))
    done = []
    for s in stems:
        if only and s not in only:
            continue
        if not read(f'html/{s}.html').strip():
            # en la web actual /top-destino/ redirige (301) a /top-destinos/
            path = out_path(s)
            os.makedirs(os.path.join(ROOT, path), exist_ok=True)
            open(os.path.join(ROOT, path, 'index.html'), 'w', encoding='utf-8').write(
                '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Top destinos</title>'
                '<meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url=../top-destinos/">'
                '<link rel="canonical" href="' + SITE + '/top-destinos/"></head><body><a href="../top-destinos/">Top destinos</a></body></html>\n')
            print('redirect', s)
            continue
        done.append(build_page(s))
        print('ok', s)
    json.dump(EXTRA, open(EXTRA_MAP_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    if not only:
        extras()
    return done


def extras():
    """404 (como la web actual: cualquier dirección que no existe lleva a la portada), sitemap y robots."""
    open(os.path.join(ROOT, '404.html'), 'w', encoding='utf-8').write(
        '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Only University</title>'
        '<meta name="robots" content="noindex"><meta name="viewport" content="width=device-width, initial-scale=1">'
        '<script>(function(){var p=location.pathname.split("/");'
        'var base=/\\.github\\.io$/.test(location.hostname)&&p[1]?"/"+p[1]+"/":"/";location.replace(base);})();</script>'
        '</head><body><a href="/">Only University</a></body></html>\n')
    urls = []
    for dp, dn, fn in os.walk(ROOT):
        rp = os.path.relpath(dp, ROOT)
        if rp.split(os.sep)[0] in ('assets', 'origen', 'tools', 'src', '_origen', '.git', 'node_modules'):
            dn[:] = []
            continue
        u = '' if rp == '.' else rp.replace(os.sep, '/') + '/'
        if 'index.html' in fn and u not in SIN_INDEXAR \
                and 'http-equiv="refresh"' not in open(os.path.join(dp, 'index.html'), encoding='utf-8').read(3000):
            urls.append(u)
    urls.sort(key=lambda u: (u != '', u))
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + ''.join(f'  <url><loc>{SITE}/{u}</loc></url>\n' for u in urls) + '</urlset>\n')
    open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8').write(
        'User-agent: *\nDisallow: /\n' if NOINDEX else f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')


if __name__ == '__main__':
    main(sys.argv[1:] or None)
