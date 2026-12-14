# -*- coding: utf-8 -*-
"""Genera la maqueta estática de Only University.

    python3 -I build.py            -> páginas con enlaces limpios (carpeta/), para un servidor web o GitHub Pages
    OU_INDEX=1 python3 -I build.py -> enlaces terminados en index.html (para abrir sin servidor o en el visor de artifacts)

Las URLs son las mismas que en onlyuniversity.es (top-destino/..., open-groups/, blog/...), así no se pierde posicionamiento.
"""
import hashlib, html, json, math, os, re, shutil, sys
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src')
sys.path.insert(0, SRC)
import data as D  # noqa: E402

MEDIA = json.load(open(os.path.join(SRC, 'media_map.json'), encoding='utf-8'))
REVIEWS = json.load(open(os.path.join(SRC, 'reviews.json'), encoding='utf-8'))
INDEX_LINKS = os.environ.get('OU_INDEX') == '1'
NOINDEX = True            # maqueta: que Google no la indexe (quitar al publicar en onlyuniversity.es)
FORM_ENDPOINT = ''        # p. ej. el endpoint de Formspree/servidor propio; vacío = se envía por WhatsApp
BASE = D.SITE['url']
YEAR = date.today().year
S = D.SITE
DEST = {d['slug']: d for d in D.DESTINOS}

PAGES = {}   # ruta -> html
SITEMAP = []
DEPTH = 0


def esc(s):
    return html.escape(str(s), quote=True)


def L(target=''):
    """Enlace relativo a la ruta interna target ('' = inicio, 'blog/', 'assets/css/site.css')."""
    target = target.lstrip('/')
    p = '../' * DEPTH + target
    if INDEX_LINKS and (target == '' or target.endswith('/')):
        p += 'index.html'
    return p or './'


def wa_link(msg=None):
    return f'https://wa.me/{S["whatsapp"]}' + (f'?text={html.escape(__import__("urllib.parse").parse.quote(msg))}' if msg else '')


def price(n):
    return f'{n:,.0f}'.replace(',', '.')


# ------------------------------------------------------------------ imágenes
def _file(name, w, widths):
    return f'{name}.webp' if w == widths[0] else f'{name}-{w}.webp'


def img(key, alt, sizes='100vw', cls='', lazy=True, prio=False, attrs=''):
    m = MEDIA[key]
    ws = sorted(m['widths'])
    srcset = ', '.join(f"{L('assets/img/' + _file(m['name'], w, m['widths']))} {w}w" for w in ws)
    default = next((w for w in ws if w >= 1000), ws[-1])
    a = [f'src="{L("assets/img/" + _file(m["name"], default, m["widths"]))}"']
    if len(ws) > 1:
        a.append(f'srcset="{srcset}" sizes="{sizes}"')
    a.append(f'width="{m["w"]}" height="{m["h"]}" alt="{esc(alt)}"')
    if cls:
        a.append(f'class="{cls}"')
    if prio:
        a.append('fetchpriority="high"')
    elif lazy:
        a.append('loading="lazy"')
    a.append('decoding="async"')
    if attrs:
        a.append(attrs)
    return '<img ' + ' '.join(a) + '>'


def full(key):
    m = MEDIA[key]
    return L('assets/img/' + _file(m['name'], m['widths'][0], m['widths']))


def ui(name, alt='', w=None, h=None, cls='', lazy=True):
    m = next(v for v in MEDIA.values() if v['name'] == name)
    return (f'<img src="{L("assets/img/" + name + ".webp")}" width="{w or m["w"]}" height="{h or round(m["h"] * (w or m["w"]) / m["w"])}" '
            f'alt="{esc(alt)}"' + (f' class="{cls}"' if cls else '') + (' loading="lazy"' if lazy else '') + ' decoding="async">')


# ------------------------------------------------------------------ iconos
ICONS = {
    'wa': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38a9.9 9.9 0 0 0 4.74 1.21h.01c5.46 0 9.9-4.45 9.9-9.91A9.85 9.85 0 0 0 12.04 2Zm0 18.15h-.01a8.2 8.2 0 0 1-4.19-1.15l-.3-.18-3.12.82.83-3.04-.2-.31a8.23 8.23 0 0 1-1.26-4.38c0-4.54 3.7-8.24 8.25-8.24a8.24 8.24 0 0 1 8.24 8.25c0 4.54-3.7 8.23-8.24 8.23Zm4.52-6.16c-.25-.12-1.47-.72-1.69-.81-.23-.08-.39-.12-.56.13-.16.24-.64.8-.78.97-.15.16-.29.18-.54.06-.25-.12-1.05-.39-1.99-1.23-.74-.66-1.23-1.47-1.38-1.72-.14-.25-.01-.38.11-.5.11-.11.25-.29.37-.43.12-.15.16-.25.25-.42.08-.16.04-.31-.02-.43-.06-.12-.56-1.34-.76-1.84-.2-.48-.41-.42-.56-.43h-.48a.92.92 0 0 0-.66.31c-.23.25-.87.85-.87 2.07 0 1.22.89 2.4 1.01 2.56.12.17 1.75 2.67 4.24 3.74.59.26 1.05.41 1.41.52.59.19 1.13.16 1.56.1.48-.07 1.47-.6 1.67-1.18.21-.58.21-1.07.15-1.18-.06-.1-.23-.16-.48-.28Z"/></svg>',
    'arrow': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    'prev': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg>',
    'next': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>',
    'down': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>',
    'menu': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h10"/></svg>',
    'close': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
    'phone': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2Z"/></svg>',
    'mail': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
    'ig': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1.2" fill="currentColor" stroke="none"/></svg>',
    'yt': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M23 7.2a3 3 0 0 0-2.1-2.1C19 4.6 12 4.6 12 4.6s-7 0-8.9.5A3 3 0 0 0 1 7.2 31 31 0 0 0 .5 12 31 31 0 0 0 1 16.8a3 3 0 0 0 2.1 2.1c1.9.5 8.9.5 8.9.5s7 0 8.9-.5a3 3 0 0 0 2.1-2.1 31 31 0 0 0 .5-4.8 31 31 0 0 0-.5-4.8ZM9.8 15.1V8.9l5.4 3.1-5.4 3.1Z"/></svg>',
    'tt': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M16.6 5.8A4.3 4.3 0 0 1 15.5 3h-3.1v12.4a2.6 2.6 0 1 1-2.6-2.6c.3 0 .5 0 .8.1V9.7a5.7 5.7 0 1 0 4.9 5.7V9.1a7.3 7.3 0 0 0 4.3 1.4V7.4a4.3 4.3 0 0 1-3.2-1.6Z"/></svg>',
    'cal': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><rect x="3" y="4.5" width="18" height="17" rx="2.5"/><path d="M3 9.5h18M8 2.5v4M16 2.5v4"/></svg>',
    'bed': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 18V7M3 13h18v5M21 13a3 3 0 0 0-3-3h-7v3"/><circle cx="7" cy="10.5" r="1.8"/></svg>',
    'plane': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2Z"/></svg>',
    'before': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8Z"/><path d="M14 3v5h5M9 13l2 2 4-4"/></svg>',
    'sun': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
    'plus': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/></svg>',
    'google': '<svg class="g" viewBox="0 0 48 48" aria-hidden="true"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"/><path fill="#FF3D00" d="m6.3 14.7 6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2A11.9 11.9 0 0 1 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/><path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3a12 12 0 0 1-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z"/></svg>',
}


def ico(n):
    return ICONS[n]


WAVE = '<svg class="wave{cls}" viewBox="0 0 1440 46" preserveAspectRatio="none" aria-hidden="true" focusable="false"><path fill="currentColor" d="M0 26c120-14 240-20 360-12s240 26 360 22 240-26 360-28 240 14 360 18v20H0z"/><path fill="currentColor" opacity=".45" d="M0 18c160 10 320 20 480 12S800 6 960 8s320 22 480 16v4c-160 6-320-12-480-14s-320 12-480 20S160 32 0 26z"/></svg>'


def wave(cls=''):
    return WAVE.replace('{cls}', (' ' + cls) if cls else '')


# ------------------------------------------------------------------ bloques comunes
NAV_INFO = [('toda-la-info/', 'Toda la info'), ('como-reservar/', 'Cómo reservar'), ('conocenos/', 'Conócenos')]


def header(cur, solid):
    dest_items = ''.join(f'<li><a href="{L("top-destino/" + d["slug"] + "/")}">{esc(d["name"])} <small>desde {price(d["price"])} €</small></a></li>' for d in D.DESTINOS)
    dest_items += f'<li><a href="{L("top-destinos/")}"><b>Ver todos y comparar</b></a></li>'
    info_items = ''.join(f'<li><a href="{L(p)}">{t}</a></li>' for p, t in NAV_INFO)

    def cur_attr(paths):
        return ' aria-current="page"' if cur in paths else ''
    m_dest = ''.join(f'<li><a href="{L("top-destino/" + d["slug"] + "/")}">{esc(d["name"])} · desde {price(d["price"])} €</a></li>' for d in D.DESTINOS)
    return f'''<a class="skip" href="#main">Saltar al contenido</a>
<header class="hdr{' hdr--solid' if solid else ''}">
 <div class="hdr__in">
  <a class="hdr__logo" href="{L()}" aria-label="Only University, ir al inicio">{ui('logo-only-university', 'Only University', 224, 224, lazy=False)}</a>
  <nav class="nav" aria-label="Principal">
   <ul>
    <li><a href="{L()}"{cur_attr([''])}>Inicio</a></li>
    <li><button type="button" aria-haspopup="true" aria-expanded="false"{' aria-current="page"' if cur.startswith('top-destino') else ''}>Top destinos {ico('down')}</button><ul class="nav__sub">{dest_items}</ul></li>
    <li><a href="{L('open-groups/')}"{cur_attr(['open-groups/'])}>Open Groups</a></li>
    <li><button type="button" aria-haspopup="true" aria-expanded="false"{' aria-current="page"' if cur in [p for p, _ in NAV_INFO] else ''}>Toda la info {ico('down')}</button><ul class="nav__sub">{info_items}</ul></li>
    <li><a href="{L('blog/')}"{cur_attr(['blog/'])}>Blog</a></li>
   </ul>
  </nav>
  <a class="btn btn--sm hdr__cta" href="{L('contacto/')}">Presupuesto</a>
  <a class="hdr__wa" href="{wa_link('¡Hola Only University! Quiero información sobre un viaje de fin de carrera.')}" target="_blank" rel="noopener" aria-label="Escríbenos por WhatsApp">{ico('wa')}</a>
  <button class="burger" type="button" aria-controls="mnav" aria-expanded="false" aria-label="Abrir menú">{ico('menu')}</button>
 </div>
</header>
<div class="mnav" id="mnav" role="dialog" aria-modal="true" aria-label="Menú">
 <button class="mnav__close" type="button" aria-label="Cerrar menú">{ico('close')}</button>
 <ul>
  <li><a href="{L()}">Inicio</a></li>
  <li><details><summary>Top destinos {ico('down')}</summary><ul>{m_dest}<li><a href="{L('top-destinos/')}">Ver todos y comparar</a></li></ul></details></li>
  <li><a href="{L('open-groups/')}">Open Groups</a></li>
  <li><details><summary>Toda la info {ico('down')}</summary><ul>{info_items}</ul></details></li>
  <li><a href="{L('blog/')}">Blog</a></li>
  <li><a href="{L('contacto/')}">Contacto</a></li>
 </ul>
 <div class="btns"><a class="btn" href="{L('contacto/')}">Pedir presupuesto</a><a class="btn btn--wa" href="{wa_link('¡Hola Only University! Quiero información sobre un viaje de fin de carrera.')}" target="_blank" rel="noopener">{ico('wa')} WhatsApp</a></div>
</div>'''


def footer():
    dests = ''.join(f'<li><a href="{L("top-destino/" + d["slug"] + "/")}">{esc(d["name"])}</a></li>' for d in D.DESTINOS)
    return f'''<footer class="ftr">
 <div class="wrap ftr__grid">
  <div>
   {ui('logo-only-university', 'Only University', 110, 110, cls='ftr__logo')}
   <h2>Información de contacto</h2>
   <p>Contacta con nosotros por WhatsApp, teléfono o correo electrónico.</p>
   <ul class="ftr__contact">
    <li><a href="{wa_link()}" target="_blank" rel="noopener">{ico('wa')} {S['phone']} (WhatsApp)</a></li>
    <li><a href="tel:{S['phone_intl']}">{ico('phone')} {S['phone']}</a></li>
    <li><a href="mailto:{S['email']}">{ico('mail')} {S['email']}</a></li>
   </ul>
   <div class="social">
    <a href="{S['instagram']}" target="_blank" rel="noopener" aria-label="Instagram de Only University">{ico('ig')}</a>
    <a href="{S['youtube']}" target="_blank" rel="noopener" aria-label="YouTube de Only University">{ico('yt')}</a>
    <a href="{S['tiktok']}" target="_blank" rel="noopener" aria-label="TikTok de Only University">{ico('tt')}</a>
   </div>
  </div>
  <div>
   <h2>Presupuesto</h2>
   <p>¿Te interesa alguno de nuestros viajes? Nuestro objetivo es convertir tu viaje de fin de carrera en una experiencia única e inolvidable. Contacta con nosotros para que podamos ayudarte.</p>
   <a class="btn btn--tinta btn--sm" href="{L('contacto/')}">Pedir presupuesto {ico('arrow')}</a>
   <ul class="mt">{''.join(f'<li><a href="{L(p)}">{t}</a></li>' for p, t in NAV_INFO)}<li><a href="{L('open-groups/')}">Open Groups</a></li><li><a href="{L('blog/')}">Blog</a></li></ul>
  </div>
  <div>
   <h2>Nuestros destinos</h2>
   <ul>{dests}</ul>
   <p class="mt">¿Buscas otro destino que no aparece en la lista? <a href="{L('contacto/')}">Contacta con nosotros</a> y te ayudaremos.</p>
  </div>
  <div>
   <h2>¿Dónde estamos?</h2>
   <a class="ftr__map" href="{S['maps']}" target="_blank" rel="noopener" aria-label="Ver Only University en Google Maps">{ui('mapa-elche-alicante', 'Mapa de España con Elche (Alicante) marcado', 236)}</a>
   <p class="mt">Elche (Alicante) · Atendemos a grupos de todas las universidades de España.</p>
   <div class="ftr__eu">
    <img src="{L('assets/img/logo-plan-recuperacion.svg')}" width="139" height="46" alt="Plan de Recuperación, Transformación y Resiliencia" loading="lazy">
    <img src="{L('assets/img/logo-financiado-ue-nextgeneration.svg')}" width="191" height="46" alt="Financiado por la Unión Europea · NextGenerationEU" loading="lazy">
   </div>
  </div>
 </div>
 <div class="ftr__bottom"><div class="wrap">
  <span>© {YEAR} Only University · {S['company']} · Agencia de viajes con licencia {S['licence']}</span>
  <a href="{L('aviso-legal/')}">Aviso legal</a><a href="{L('politica-de-cookies/')}">Política de cookies</a><a href="{L('politica-privacidad/')}">Política de privacidad</a>
 </div></div>
</footer>
<a class="wa-float" href="{wa_link('¡Hola Only University! Quiero información sobre un viaje de fin de carrera.')}" target="_blank" rel="noopener" aria-label="Escríbenos por WhatsApp">{ico('wa')}</a>'''


LIGHTBOX = f'''<dialog class="lb" id="lb" aria-label="Foto ampliada"><div class="lb__in">
 <img src="data:," alt="">
 <button class="lb__btn lb__close" type="button" aria-label="Cerrar">{ICONS['close']}</button>
 <button class="lb__btn lb__prev" type="button" aria-label="Foto anterior">{ICONS['prev']}</button>
 <button class="lb__btn lb__next" type="button" aria-label="Foto siguiente">{ICONS['next']}</button>
 <p class="lb__count" aria-live="polite"></p>
</div></dialog>'''

ORG = {
    '@type': 'TravelAgency', '@id': BASE + '/#org', 'name': 'Only University', 'url': BASE + '/',
    'logo': BASE + '/assets/img/logo-only-university.webp', 'image': BASE + '/assets/og/inicio.jpg',
    'telephone': '+34 691 395 742', 'email': S['email'], 'legalName': S['company'], 'foundingDate': '2015',
    'address': {'@type': 'PostalAddress', 'addressLocality': 'Elche', 'addressRegion': 'Alicante', 'addressCountry': 'ES'},
    'areaServed': 'ES', 'sameAs': [S['instagram'], S['youtube'], S['tiktok']],
    'description': 'Agencia de viajes de fin de carrera para universitarios: Punta Cana, Riviera Maya, cruceros, Malta, Tenerife, Tailandia y Cuba.',
}


def og_image(key, name):
    """JPG 1200x630 para compartir (WhatsApp y Facebook no leen bien AVIF/WebP)."""
    from PIL import Image
    out = os.path.join(ROOT, 'assets', 'og', name + '.jpg')
    if not os.path.exists(out):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        m = MEDIA[key]
        im = Image.open(os.path.join(ROOT, 'assets', 'img', _file(m['name'], m['widths'][0], m['widths']))).convert('RGB')
        r = max(1200 / im.width, 630 / im.height)
        im = im.resize((math.ceil(im.width * r), math.ceil(im.height * r)), Image.LANCZOS)
        x, y = (im.width - 1200) // 2, (im.height - 630) // 2
        im.crop((x, y, x + 1200, y + 630)).save(out, quality=78, optimize=True, progressive=True)
    return 'assets/og/' + name + '.jpg'


def page(path, title, desc, body, og=None, schema=None, solid=False, lightbox=False, noindex=False, changefreq='monthly', prio='0.7'):
    global DEPTH
    canonical = BASE + '/' + path
    og = og or 'assets/og/inicio.jpg'
    graph = [ORG] + (schema or [])
    ld = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    robots = 'noindex, nofollow' if (NOINDEX or noindex) else 'index, follow, max-image-preview:large'
    doc = f'''<!DOCTYPE html>
<html lang="es" data-wa="{S['whatsapp']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{canonical}">
<meta name="theme-color" content="#2AB8EA">
<meta property="og:locale" content="es_ES">
<meta property="og:type" content="{'article' if 'BlogPosting' in str(schema) else 'website'}">
<meta property="og:site_name" content="Only University">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{BASE}/{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:type" content="image/jpeg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{L('assets/favicon-32.png')}" sizes="32x32">
<link rel="icon" href="{L('favicon.ico')}" sizes="any">
<link rel="apple-touch-icon" href="{L('assets/apple-touch-icon.png')}">
<link rel="preload" href="{L('assets/fonts/permanent-marker-400.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{L('assets/fonts/poppins-400.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{L('assets/css/site.css')}">
<script type="application/ld+json">{ld}</script>
</head>
<body>
{header(path, solid)}
<main id="main">
{body}
</main>
{footer()}
{LIGHTBOX if lightbox else ''}
{'<p class="maqueta" aria-hidden="true">Maqueta · Only University 2027</p>' if NOINDEX else ''}
<script src="{L('assets/js/site.js')}" defer></script>
</body>
</html>
'''
    PAGES[path] = doc
    if not noindex:
        SITEMAP.append((path, changefreq, prio))


def set_path(path):
    global DEPTH
    DEPTH = path.count('/')


# ------------------------------------------------------------------ piezas
def dcard(d, heading='h3', lazy=True):
    tagmap = {'Caribe': 'caribe', 'Crucero': 'crucero', 'Europa': 'europa', 'España': 'espana', 'Aventura': 'aventura'}
    regs = ' '.join(dict.fromkeys([d['region']] + [tagmap[t] for t in d['tags'] if t in tagmap]))
    return f'''<article class="dcard reveal" data-region="{regs}">
 {img(d['card'], f"Grupo de universitarios en su viaje fin de carrera a {d['name']}", '(max-width:600px) 92vw, (max-width:1100px) 46vw, 300px', lazy=lazy)}
 <span class="dcard__more" aria-hidden="true">{ico('arrow')}</span>
 <div class="dcard__body">
  <{heading}><a href="{L('top-destino/' + d['slug'] + '/')}">{esc(d['name'])}</a></{heading}>
  <span class="dcard__price"><small>desde</small> {price(d['price'])} €</span>
  <div class="dcard__tags">{''.join(f'<span>{esc(t)}</span>' for t in d['tags'])}</div>
 </div>
</article>'''


def chips(target):
    return f'<div class="chips" data-filter-group="{target}" role="group" aria-label="Filtrar destinos">' + ''.join(
        f'<button class="chip" type="button" data-filter="{k}" aria-pressed="{str(k == "todos").lower()}">{v}</button>' for k, v in D.REGIONES) + '</div>'


AV_COLORS = ['#0B78AD', '#B85A00', '#0B2540', '#1F7A4D', '#7A3E9D', '#A8326E']


def review_card(r):
    name = r['name']
    initials = ''.join(p[0] for p in name.split()[:2]).upper()
    color = AV_COLORS[int(hashlib.md5(name.encode()).hexdigest(), 16) % len(AV_COLORS)]
    dest = D.RESENAS_DEST.get(name)
    dest_html = f'<a class="review__dest" href="{L("top-destino/" + dest + "/")}">Viaje: {esc(DEST[dest]["name"])}</a>' if dest else '<span class="review__dest">Viaje fin de carrera</span>'
    return f'''<article class="review">
 <div class="review__top"><span class="avatar" style="background:{color}" aria-hidden="true">{esc(initials)}</span>
  <div><div class="review__name">{esc(name.title() if name.islower() else name)}</div><div class="review__src">{ico('google')} Reseña en Google · <span class="stars" aria-label="5 de 5 estrellas">★★★★★</span></div></div></div>
 <p class="review__text">{esc(r['text'])}</p>
 <button class="review__more" type="button" aria-expanded="false">Leer más</button>
 {dest_html}
</article>'''


def reviews_section(first_dest=None, title='Otros universitarios <span>ya lo han vivido</span>', bg='sec--claro'):
    rs = sorted(REVIEWS, key=lambda r: 0 if (first_dest and D.RESENAS_DEST.get(r['name']) == first_dest) else 1)
    cards = ''.join(review_card(r) for r in rs)
    return f'''<section class="sec {bg} reviews" aria-labelledby="opiniones">
 <div class="wrap"><div class="sec-head reveal"><h2 class="tit" id="opiniones">{title}</h2>
  <p class="lead">Sus opiniones reflejan la organización, el ambiente y la experiencia completa del viaje.</p></div>
  <p class="rating">{ico('google')} <span>Reseñas de Google</span> <span class="stars" aria-label="5 de 5 estrellas">★★★★★</span></p>
 </div>
 <div class="rail">
  <button class="rail__btn rail__btn--prev" type="button" aria-label="Opiniones anteriores">{ico('prev')}</button>
  <div class="rail__track" tabindex="0" aria-label="Opiniones de universitarios">{cards}</div>
  <button class="rail__btn rail__btn--next" type="button" aria-label="Más opiniones">{ico('next')}</button>
 </div>
</section>'''


def marquee():
    items = ''.join(f'<a href="{L("top-destino/" + d["slug"] + "/")}">{esc(d["short"])}</a>' for d in D.DESTINOS)
    return f'<div class="marquee" aria-label="Destinos"><div class="marquee__in">{items}<span aria-hidden="true" style="display:contents">{items.replace("<a ", "<a tabindex=\"-1\" ")}</span></div></div>'


def faq_section(items, title='Preguntas sobre <span>viajes fin de carrera</span>', intro='Resolvemos las dudas más habituales antes de organizar vuestro viaje universitario.', bg=''):
    rep = {'{top}': L('top-destinos/'), '{og}': L('open-groups/')}

    def fill(t):
        for k, v in rep.items():
            t = t.replace(k, v)
        return t
    half = math.ceil(len(items) / 2)
    cols = [items[:half], items[half:]]
    html_cols = ''.join('<div class="faq">' + ''.join(
        f'<details class="reveal"><summary>{esc(q)}</summary><div class="ans"><p>{fill(a)}</p></div></details>' for q, a in col) + '</div>' for col in cols)
    return f'''<section class="sec {bg}" aria-labelledby="faq">
 <div class="wrap"><div class="sec-head reveal"><h2 class="tit" id="faq">{title}</h2><p class="lead">{intro}</p></div>
 <div class="faq faq--2">{html_cols}</div></div>
</section>'''


def faq_schema(items):
    clean = lambda a: re.sub(r'<[^>]+>', '', a.replace('{top}', '').replace('{og}', ''))
    return {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': clean(a)}} for q, a in items]}


def cta_band(title='¡Quiero <span>saber más!</span>', text='Cuéntanos qué viaje tenéis en mente y os preparamos un presupuesto personalizado, sin compromiso.', key='2026_05_excursion-viaje-universitario-roma.jpg', dest_slug=None):
    href = L('contacto/') + (f'?destino={dest_slug}' if dest_slug else '')
    return f'''<section class="cta" aria-labelledby="cta-t">
 <div class="cta__bg">{img(key, '', '100vw')}</div>
 <div class="wrap reveal">
  <h2 class="tit" id="cta-t">{title}</h2>
  <p>{text}</p>
  <div class="btns"><a class="btn" href="{href}">Solicita presupuesto ahora {ico('arrow')}</a>
  <a class="btn btn--wa" href="{wa_link('¡Hola Only University! Quiero información sobre un viaje de fin de carrera.')}" target="_blank" rel="noopener">{ico('wa')} Escríbenos por WhatsApp</a></div>
 </div>
</section>'''


def crumbs(items):
    lis = ''.join(f'<li><a href="{L(p)}">{esc(t)}</a></li>' if p is not None else f'<li aria-current="page">{esc(t)}</li>' for t, p in items)
    return f'<nav class="crumbs" aria-label="Migas de pan"><ol>{lis}</ol></nav>'


def crumbs_schema(items):
    return {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': t, **({'item': BASE + '/' + p} if p is not None else {})} for i, (t, p) in enumerate(items)]}


def phero(h1, sub='', crumb=None, key=None, alt=''):
    bg = f'<div class="phero__bg">{img(key, alt, "100vw", lazy=False, prio=True)}</div>' if key else ''
    return f'''<section class="phero{' phero--img' if key else ''}">{bg}
 <div class="wrap">{crumbs(crumb) if crumb else ''}<h1>{h1}</h1>{f'<p>{sub}</p>' if sub else ''}</div>
 {wave()}
</section>'''


# ------------------------------------------------------------------ INICIO
def build_home():
    set_path('')
    cards = ''.join(dcard(d) for d in D.DESTINOS)
    vent = ''.join(f'<li class="reveal"><span class="num">{i + 1}</span><div><h3>{esc(t)}</h3><p>{esc(x)}</p></div></li>' for i, (t, x) in enumerate(D.VENTAJAS))
    collage = ''.join(f'<figure>{img(k, a, "(max-width:900px) 70vw, 380px")}</figure>' for k, a in zip(D.VENTAJAS_FOTOS, ['Universitarios en una playa del Caribe', 'Fiesta universitaria en la piscina del hotel', 'Amigas en el agua cristalina del Caribe']))
    strip = ''.join(f'<figure>{img(k, "Viaje de fin de carrera con Only University", "(max-width:600px) 78vw, 330px")}</figure>' for k in D.TIRA_FOTOS)
    opts = ''.join(f'<option value="{d["price"]}" data-slug="{d["slug"]}"{" selected" if i == 0 else ""}>{esc(d["name"])} · desde {price(d["price"])} €</option>' for i, d in enumerate(D.DESTINOS))
    body = f'''
<section class="hero" aria-labelledby="h1">
 <div class="hero__media">
  <picture><source media="(max-width:700px)" srcset="{L('assets/video/hero-poster-movil.webp')}"><img src="{L('assets/video/hero-poster.webp')}" width="1280" height="720" alt="" fetchpriority="high"></picture>
  <video muted loop playsinline preload="none" aria-hidden="true" data-src="{L('assets/video/hero-1280.mp4')}" data-src-mobile="{L('assets/video/hero-movil.mp4')}"></video>
 </div>
 {ui('sello-el-mejor-viaje-de-tu-vida', 'El mejor viaje de tu vida', 140, cls='sello', lazy=False)}
 <div class="wrap hero__in">
  <p class="hero__kicker">Only University</p>
  <h1 id="h1"><span class="brush">Viajes <em>fin de carrera</em></span></h1>
  <p class="hero__sub">Punta Cana, Riviera Maya, cruceros, Malta y mucho más. Gestor personal por WhatsApp, pago a plazos individual y financiación con papeletas.</p>
  <div class="btns"><a class="btn" href="{L('contacto/')}">Reserva ya tu viaje {ico('arrow')}</a><a class="btn btn--ghost" href="#destinos">Ver destinos</a></div>
  <div class="hero__trust"><span>+10.000 universitarios desde 2015</span><span><span class="stars" aria-hidden="true">★★★★★</span> Reseñas en Google</span><span>Contrato con precio cerrado</span></div>
 </div>
 {wave()}
</section>

<section class="sec" id="destinos" aria-labelledby="destinos-t">
 <div class="wrap">
  <div class="sec-head reveal"><h2 class="tit" id="destinos-t">Destinos top <span>para tu viaje fin de carrera</span></h2>
   <p class="lead">Descubre nuestros destinos de viaje fin de grado perfectos para vuestro grupo.</p></div>
  {chips('#cards-home')}
  <div class="cards" id="cards-home">{cards}</div>
  <p class="center mt"><a class="btn btn--azul" href="{L('top-destinos/')}">Comparar todos los destinos {ico('arrow')}</a></p>
 </div>
</section>

{wave('wave--azul')}
<section class="sec sec--azul" aria-labelledby="ventajas-t">
 <div class="wrap">
  <div class="sec-head reveal"><h2 class="tit tit--blanco" id="ventajas-t"><span class="brush brush--blanco"><span style="color:var(--naranja-t)">Ventajas de viajar con</span> <span style="color:var(--azul-osc)">Only University</span></span></h2></div>
  <div class="ventajas"><div class="collage reveal">{collage}</div><ol class="vlist">{vent}</ol></div>
 </div>
</section>
{wave('wave--azul wave--flip')}

<section class="sec" aria-labelledby="og-t">
 <div class="wrap split">
  <div class="reveal">
   <h2 class="tit" id="og-t"><span class="brush on-blue" style="color:#fff">Open Groups</span></h2>
   <h3>¿Buscáis compañeros de viaje?</h3>
   <p>Si sois un grupo pequeño o simplemente queréis uniros a una salida con otros estudiantes, nosotros tenemos la solución. Os unimos a otros grupos de universitarios que viajen al mismo destino para que podáis conseguir mayores ventajas: mejores precios, más diversión y conocer gente nueva.</p>
   <p><b>¿Te atreves?</b></p>
   <a class="btn" href="{L('open-groups/')}">Ver Open Groups {ico('arrow')}</a>
  </div>
  <div class="split__img reveal">{img('2026_05_open-groups-crucero-cubierta.avif', 'Cientos de universitarios en la cubierta del crucero con la bandera de Only University', '(max-width:860px) 92vw, 560px')}</div>
 </div>
</section>

<section class="sec sec--tight" aria-label="Fotos de nuestros viajes">
 <div class="rail strip">
  <button class="rail__btn rail__btn--prev" type="button" aria-label="Fotos anteriores">{ico('prev')}</button>
  <div class="rail__track" tabindex="0" aria-label="Fotos de nuestros viajes">{strip}</div>
  <button class="rail__btn rail__btn--next" type="button" aria-label="Más fotos">{ico('next')}</button>
 </div>
</section>

{reviews_section()}
{marquee()}

<section class="sec" aria-labelledby="calc-t">
 <div class="wrap">
  <div class="sec-head reveal"><h2 class="tit" id="calc-t">¿Cuánto pagarías <span>al mes?</span></h2>
   <p class="lead">Cada uno paga su parte en plazos, sin adelantar el dinero del grupo. Haz la cuenta en 10 segundos.</p></div>
  <form class="calc reveal" id="calc" onsubmit="return false">
   <div>
    <div class="field"><label for="calc-dest">Destino</label><select id="calc-dest">{opts}</select></div>
    <div class="field"><label for="calc-meses">¿En cuántos plazos? <span class="range-val" id="calc-meses-v">8 meses</span></label><input type="range" id="calc-meses" min="2" max="12" value="8"></div>
    <div class="field"><label for="calc-personas">¿Cuántos sois? <span class="range-val" id="calc-personas-v">15 personas</span></label><input type="range" id="calc-personas" min="2" max="60" value="15"></div>
   </div>
   <div class="calc__out" aria-live="polite">
    <p><b>Cuota aproximada por persona</b></p>
    <p class="calc__big" id="calc-mes">125 €</p>
    <p>al mes durante <b id="calc-n">8</b> plazos, sobre un precio desde <b id="calc-precio">999 €</b></p>
    <p class="calc__note">Cálculo orientativo con el precio «desde». Las fechas y cantidades de cada plazo se fijan en vuestro contrato de viaje. Y con las papeletas de regalo, os sale aún más barato.</p>
    <a class="btn btn--wa" id="calc-wa" href="{wa_link()}" target="_blank" rel="noopener">{ico('wa')} Pedir mi presupuesto exacto</a>
   </div>
  </form>
 </div>
</section>

{faq_section(D.FAQ, bg='sec--claro')}
{cta_band()}
'''
    page('', 'Viajes fin de carrera 2027 para universitarios | Only University',
         'Viajes de fin de carrera para universitarios a Punta Cana, Riviera Maya, cruceros, Malta, Tenerife, Tailandia y Cuba. Gestor personal, pago a plazos y financiación. ¡Pide presupuesto!',
         body, og=og_image('2026_06_Fiesta-universitaria-barco.webp', 'inicio'),
         schema=[{'@type': 'WebSite', '@id': BASE + '/#web', 'url': BASE + '/', 'name': 'Only University', 'inLanguage': 'es', 'publisher': {'@id': BASE + '/#org'}},
                 faq_schema(D.FAQ),
                 {'@type': 'ItemList', 'name': 'Destinos de viaje fin de carrera', 'itemListElement': [
                     {'@type': 'ListItem', 'position': i + 1, 'url': f'{BASE}/top-destino/{d["slug"]}/', 'name': d['name']} for i, d in enumerate(D.DESTINOS)]}],
         prio='1.0', changefreq='weekly')


# ------------------------------------------------------------------ TOP DESTINOS
def doc_of(d):
    return next(v for k, t, v in d['datos'] if k == 'documentacion')


def build_top():
    set_path('top-destinos/')
    cards = ''.join(dcard(d, 'h2', lazy=i > 1) for i, d in enumerate(D.DESTINOS))
    rows = ''.join(f'''<tr><th scope="row"><a href="{L('top-destino/' + d['slug'] + '/')}">{esc(d['name'])}</a></th><td class="p">desde {price(d['price'])} €</td>
<td>{esc(d['facts_short'][0])}</td><td>{esc(d['facts_short'][1])}</td><td>{esc(d['facts_short'][2])}</td><td>{esc(doc_of(d))}</td><td>{esc(' · '.join(d['tags']))}</td></tr>''' for d in sorted(D.DESTINOS, key=lambda x: x['price']))
    cr = [('Inicio', ''), ('Top destinos', None)]
    body = f'''{phero('Destinos <span>viaje fin de carrera</span>', '¿Dónde queréis ir? Nosotros crearemos el mejor viaje de vuestra vida.', cr)}
<section class="sec" aria-label="Destinos">
 <div class="wrap">{chips('#cards-top')}<div class="cards" id="cards-top">{cards}</div></div>
</section>
<section class="sec sec--claro" aria-labelledby="comp">
 <div class="wrap"><div class="sec-head reveal"><h2 class="tit" id="comp">Compara <span>los destinos</span></h2><p class="lead">Precio, duración, alojamiento y documentación de cada viaje, de un vistazo. Ordenados de más económico a más caro.</p></div>
 <div class="compare reveal"><table><caption class="sr">Comparativa de destinos de viaje fin de carrera</caption>
 <thead><tr><th scope="col">Destino</th><th scope="col">Precio</th><th scope="col">Duración</th><th scope="col">Alojamiento</th><th scope="col">Vuelo</th><th scope="col">Documentación</th><th scope="col">Ideal para</th></tr></thead>
 <tbody>{rows}</tbody></table></div>
 <p class="center mt">¿Buscáis otro destino? Lo organizamos a medida: <a href="{L('contacto/')}">cuéntanoslo</a>.</p></div>
</section>
{faq_section(D.FAQ[:4])}
{cta_band()}'''
    page('top-destinos/', 'Destinos de viaje fin de carrera para universitarios | Only University',
         'Destinos de viaje fin de carrera: Punta Cana, Riviera Maya, crucero por el Mediterráneo, Malta, islas griegas, Tenerife, Tailandia y Cuba. Compara precios y elige el vuestro.',
         body, og=og_image('2026_07_Viaje-universitario-a-roma.avif', 'top-destinos'), schema=[crumbs_schema([('Inicio', ''), ('Top destinos', None)]), faq_schema(D.FAQ[:4])], prio='0.9')
    # la web actual redirige /top-destino/ a /top-destinos/
    set_path('top-destino/')
    PAGES['top-destino/'] = f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Top destinos</title><meta name="robots" content="noindex"><link rel="canonical" href="{BASE}/top-destinos/"><meta http-equiv="refresh" content="0; url={L("top-destinos/")}"></head><body><a href="{L("top-destinos/")}">Ver los destinos</a></body></html>'


# ------------------------------------------------------------------ DESTINO
DATO_ICON = {'reloj': 'icono-reloj', 'moneda': 'icono-moneda', 'avion': 'icono-avion', 'vacuna': 'icono-vacuna', 'documentacion': 'icono-documentacion', 'temperatura': 'icono-temperatura'}


def build_dest(d, i):
    path = f'top-destino/{d["slug"]}/'
    set_path(path)
    name = d['name']
    pre = d.get('h1_pre', 'Viaje fin de carrera')
    cr = [('Inicio', ''), ('Top destinos', 'top-destinos/'), (name, None)]
    alt_base = f'Viaje fin de carrera {name} con Only University'
    trio = ''.join(f'<figure>{img(k, alt_base, "(max-width:960px) 70vw, 420px", lazy=j > 0, prio=j == 0)}</figure>' for j, k in enumerate(d['hero']))
    msg = f'¡Hola Only University! Quiero información del viaje de fin de carrera a {name}.'
    facts_icons = ['cal', 'bed', 'plane']
    facts = ''.join(f'<li>{ico(facts_icons[j % 3])} {esc(f)}</li>' for j, f in enumerate(d['facts_short']))
    gal = ''.join(f'<button type="button" class="{"extra" if j >= 8 else ""}" data-full="{full(k)}">{img(k, f"{alt_base} · foto {j + 1}", "(max-width:760px) 46vw, (max-width:1100px) 31vw, 280px")}</button>' for j, k in enumerate(d['gallery']))
    more = f'<div class="gal-more"><button class="btn btn--azul btn--sm" type="button">Ver todas las fotos ({len(d["gallery"])})</button></div>' if len(d['gallery']) > 8 else ''
    tabs, panels, imgs = '', '', ''
    for j, (t, k, txt) in enumerate(d['excursiones']):
        sel = j == 0
        pid = f'exc-{j}'
        tabs += f'<button class="exc__tab" role="tab" id="tab-{j}" aria-controls="{pid}" aria-selected="{str(sel).lower()}" tabindex="{0 if sel else -1}">{esc(t)}</button>'
        panels += f'<div class="exc__panel" role="tabpanel" id="{pid}" aria-labelledby="tab-{j}"{"" if sel else " hidden"}><h3>{esc(t)}</h3><p>{esc(txt)}</p></div>'
        imgs += f'<div class="exc__img" id="{pid}-img"{"" if sel else " hidden"}>{img(k, f"Excursión {t} en el viaje fin de carrera a {name}", "(max-width:900px) 92vw, 580px")}</div>'
    datos = ''.join(f'<li>{ui(DATO_ICON[k], "", 58, 58)}<b>{esc(t)}</b><span>{esc(v)}</span></li>' for k, t, v in d['datos'])
    otros = [D.DESTINOS[(i + k) % len(D.DESTINOS)] for k in (1, 2, 3)]
    body = f'''
<section class="dhero" aria-labelledby="h1">
 <div class="wrap dhero__grid">
  <div>
   {crumbs(cr)}
   <h1 id="h1">{esc(pre)} <span>{esc(name)}</span></h1>
   <p class="price">desde <b>{price(d['price'])} €</b></p>
   <ul class="facts">{facts}</ul>
   <div class="btns"><a class="btn btn--tinta" href="{L('contacto/')}?destino={d['slug']}">Pedir presupuesto {ico('arrow')}</a>
   <a class="btn btn--wa" href="{wa_link(msg)}" target="_blank" rel="noopener">{ico('wa')} Preguntar por WhatsApp</a></div>
  </div>
  <div class="trio">{trio}</div>
 </div>
 {wave()}
</section>

<section class="sec" aria-labelledby="intro-t">
 <div class="wrap intro">
  <div class="reveal"><h2 class="tit" id="intro-t">{esc(d['h2'])}</h2><p class="intro__tag">{esc(d['tagline'])}</p></div>
  <div class="reveal">{''.join(f'<p>{esc(p)}</p>' for p in d['intro'])}</div>
 </div>
 <div class="wrap mt-l"><div class="gal" id="gal">{gal}</div>{more}</div>
</section>

<section class="sec sec--claro" aria-labelledby="incl-t">
 <div class="wrap">
  <div class="sec-head reveal"><h2 class="tit" id="incl-t">Qué <span>incluye</span></h2><p class="lead">Precio cerrado y por escrito en vuestro contrato de viaje.</p></div>
  <div class="incl">
   <div class="incl__card reveal"><h3>{ico('before')} Antes del viaje</h3><ul class="checks">{''.join(f'<li>{esc(x)}</li>' for x in d['antes'])}</ul></div>
   <div class="incl__card reveal"><h3>{ico('sun')} Durante el viaje</h3><ul class="checks">{''.join(f'<li>{esc(x)}</li>' for x in d['durante'])}</ul></div>
   <div class="incl__card reveal"><h3>{ico('plus')} Extras a elegir</h3><ul class="checks checks--plus">{''.join(f'<li>{esc(x)}</li>' for x in d['extras'])}</ul></div>
  </div>
 </div>
</section>

<section class="sec" aria-labelledby="exc-t">
 <div class="wrap">
  <div class="sec-head reveal"><h2 class="tit" id="exc-t">{esc(d['exc_title'])}</h2>{''.join(f'<p class="lead">{esc(p)}</p>' for p in d['exc_intro'])}</div>
  <div class="exc">
   <div>
    <div class="exc__tabs" role="tablist" aria-label="Excursiones más reservadas">{tabs}</div>
    {panels}
    <div class="exc__other"><h3>¿Otras excursiones?</h3><p>¿No encuentras la excursión que buscas? ¿Quieres personalizar tu viaje universitario? Podemos adaptar el viaje a vuestros gustos y necesidades. ¡Pregúntanos!</p>
     <a class="btn btn--wa btn--sm" href="{wa_link(f'¡Hola! Quiero personalizar las excursiones del viaje a {name}.')}" target="_blank" rel="noopener">{ico('wa')} Reserva ya tu viaje</a></div>
   </div>
   {imgs}
  </div>
 </div>
</section>

<section class="sec sec--claro" aria-labelledby="datos-t">
 <div class="wrap"><div class="sec-head reveal"><h2 class="tit" id="datos-t">Datos <span>de interés</span></h2></div>
 <ul class="datos reveal">{datos}</ul></div>
</section>

{reviews_section(d['slug'], bg='')}

<section class="sec sec--claro" aria-labelledby="otros-t">
 <div class="wrap"><div class="sec-head reveal"><h2 class="tit" id="otros-t">Otros <span>destinos top</span></h2></div>
 <div class="cards cards--3">{''.join(dcard(o) for o in otros)}</div></div>
</section>
{marquee()}
{cta_band('Solicita tu presupuesto <span>¡ahora!</span>', f'Os preparamos el viaje a {name} a vuestra medida: fechas, número de personas y pack de actividades.', d['hero'][0], d['slug'])}
'''
    schema = [crumbs_schema(cr), {
        '@type': 'TouristTrip', 'name': f'{pre} {name}', 'description': d['description'],
        'touristType': 'Estudiantes universitarios', 'image': [BASE + '/' + og_image(d['card'], d['slug'])],
        'provider': {'@id': BASE + '/#org'},
        'offers': {'@type': 'Offer', 'price': str(d['price']), 'priceCurrency': 'EUR', 'availability': 'https://schema.org/InStock',
                   'url': f'{BASE}/{path}', 'description': f'Precio desde, por persona'},
        'itinerary': {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': j + 1, 'item': {'@type': 'TouristAttraction', 'name': t}} for j, (t, _, _) in enumerate(d['excursiones'])]},
    }]
    page(path, d['title'], d['description'], body, og=og_image(d['card'], d['slug']), schema=schema, lightbox=True, prio='0.9')


# ------------------------------------------------------------------ OPEN GROUPS
def build_open_groups():
    path = 'open-groups/'
    set_path(path)
    cr = [('Inicio', ''), ('Open Groups', None)]
    cards = ''
    for slug, t, when, txt in D.OPEN_GROUPS:
        d = DEST[slug]
        cards += f'''<article class="og reveal">{img(d['card'], f'Open Group {t}', '(max-width:760px) 92vw, 580px')}
<div class="og__body"><h3>{esc(t)}</h3><span class="og__when">{esc(when)}</span><p>{esc(txt)}</p>
<div class="btns"><a class="btn btn--sm" href="{L('contacto/')}?destino={slug}&amp;open=si">Presupuestos y fechas</a><a class="btn btn--sm btn--azul" href="{L('top-destino/' + slug + '/')}">Ver el viaje</a></div></div></article>'''
    body = f'''{phero('Únete a otros grupos <span>de universitarios</span>', 'Disfruta de las ventajas de los grandes grupos.', cr, '2026_06_873B0551footoo-scaled.avif', 'Universitarios de distintos grupos en la cubierta del crucero')}
<section class="sec" aria-labelledby="og1">
 <div class="wrap split">
  <div class="reveal"><h2 class="tit" id="og1">¡Cuántos más seáis, <span>mejor os lo pasaréis!</span></h2>
   <p>Con Only University no necesitas llegar a un número mínimo de personas para reservar tu viaje de fin de carrera y conseguir la tarifa de grupo. Si vuestro grupo no es muy numeroso, nosotros tenemos la solución.</p>
   <p>Hemos diseñado el sistema <b>Open Groups</b> para que os podáis unir a otros grupos de universitarios que viajen al mismo destino que vosotros. Interesante, ¿verdad? Así podréis disfrutar de todas las ventajas que tienen los grandes grupos.</p>
   <p>Podréis conocer a más gente con la que coincidir en vuestro viaje fin de carrera, hacer nuevas amistades y generar un ambiente increíble que haga de esta una experiencia única e irrepetible.</p>
   <a class="btn" href="{L('contacto/')}?open=si">¿Te atreves? {ico('arrow')}</a></div>
  <div class="split__img reveal">{img('2026_05_open-groups-crucero-cubierta.avif', 'Grupos de universitarios juntos en la cubierta del crucero', '(max-width:860px) 92vw, 560px')}</div>
 </div>
</section>
<section class="sec sec--claro" aria-labelledby="og2">
 <div class="wrap"><div class="sec-head reveal"><h2 class="tit" id="og2">Próximas <span>salidas</span></h2><p class="lead">Pide fechas y precio de grupo. Si no ves vuestro destino, pregúntanos: abrimos nuevos Open Groups cada temporada.</p></div>
 <div class="ogs">{cards}</div></div>
</section>
{reviews_section(bg='')}
{cta_band()}'''
    page(path, 'Open Groups: viaja aunque seáis pocos | Only University',
         'Con Only University no necesitas un número mínimo de personas: uníos a otros grupos de universitarios que viajan al mismo destino y conseguid la tarifa de grupo.',
         body, og=og_image('2026_05_open-groups-crucero-cubierta.avif', 'open-groups'), schema=[crumbs_schema(cr)])


# ------------------------------------------------------------------ CÓMO RESERVAR
def build_como():
    path = 'como-reservar/'
    set_path(path)
    cr = [('Inicio', ''), ('Cómo reservar', None)]
    steps = ''.join(f'<li class="reveal"><h3>{esc(t)}</h3><p>{esc(x)}</p></li>' for t, x in D.PASOS)
    body = f'''{phero('Cómo <span>reservar</span>', 'Organiza tu viaje de fin de carrera en cuatro pasos, de forma fácil y segura.', cr)}
<section class="sec" aria-labelledby="p4"><div class="wrap">
 <div class="sec-head reveal"><h2 class="tit" id="p4">Cómo reservar <span>en cuatro pasos</span></h2></div>
 <ol class="steps">{steps}</ol></div>
</section>
<section class="sec sec--claro" aria-labelledby="pago"><div class="wrap split">
 <div class="reveal"><h2 class="tit" id="pago">¿Cómo puedes <span>pagar tu viaje?</span></h2>
  <p class="intro__tag">Cada uno escoge la forma de pago que mejor se adapte a sus necesidades</p>
  <p>Todos nuestros viajes de fin de carrera se pagan en cómodos plazos, para que podáis pagarlo poco a poco. Nuestra cuenta bancaria pertenece al Banco Santander, por lo que os garantizamos la máxima seguridad y garantías legales.</p>
  <p>En el contrato de viaje podréis comprobar de forma detallada las fechas de cada pago y las cantidades a abonar en cada plazo. Para cualquier duda en el proceso de pago, os podéis poner en contacto con vuestro gestor personal, que os ayudará en todo momento.</p></div>
 <div class="reveal"><h3>Métodos de pago disponibles</h3>
  <div class="contact-cards" style="grid-template-columns:1fr 1fr">
   <div class="ccard">{ui('icono-banco', '', 52, 52)}<div><b>Pago</b><span>Transferencia bancaria</span></div></div>
   <div class="ccard">{ui('icono-efectivo', '', 52, 52)}<div><b>Pago</b><span>Ingreso en efectivo</span></div></div>
  </div>
  <p class="mt"><a href="{L('toda-la-info/')}">Ideas para ahorrar y financiar tu viaje →</a></p></div>
</div></section>
{faq_section([D.FAQ[5], D.FAQ[6], D.FAQ[0], D.FAQ[4]], 'Dudas <span>sobre la reserva</span>', 'Lo que más nos preguntan antes de reservar.')}
{cta_band('Solicita tu presupuesto <span>¡ahora!</span>')}'''
    page(path, 'Cómo reservar tu viaje fin de carrera: pasos y pagos | Only University',
         'Cómo reservar tu viaje de fin de carrera con Only University: presupuesto, contrato con precio cerrado, plazos de pago individuales, transferencia o efectivo.',
         body, og=og_image('2026_06_Foto-grupal-viaje-universitaria.webp', 'como-reservar'),
         schema=[crumbs_schema(cr), {'@type': 'HowTo', 'name': 'Cómo reservar un viaje de fin de carrera con Only University',
                                     'step': [{'@type': 'HowToStep', 'position': i + 1, 'name': t, 'text': x} for i, (t, x) in enumerate(D.PASOS)]}])


# ------------------------------------------------------------------ CONÓCENOS
def build_conocenos():
    path = 'conocenos/'
    set_path(path)
    cr = [('Inicio', ''), ('Conócenos', None)]
    tabs, panels = '', ''
    for j, h in enumerate(D.HISTORIA):
        year, title, paras, links, kick = h[:5]
        quotes = h[5] if len(h) > 5 else []
        sel = j == 0
        tabs += f'<button class="tl__year" role="tab" id="y{j}" aria-controls="yp{j}" aria-selected="{str(sel).lower()}" tabindex="{0 if sel else -1}">{year}</button>'
        q = ''.join(f'<blockquote class="q">“{esc(t)}”<cite>{esc(c)}</cite></blockquote>' for t, c in quotes)
        ln = ('<div class="tl__links">' + ''.join(f'<a href="{u}" target="_blank" rel="noopener">{esc(t)} ↗</a>' for t, u in links) + '</div>') if links else ''
        sign = '<p class="mt"><b>Carlos Ausín</b> · Fundador de Only University</p>' if j == len(D.HISTORIA) - 1 else ''
        panels += f'<div class="tl__panel" role="tabpanel" id="yp{j}" aria-labelledby="y{j}"{"" if sel else " hidden"}><span class="tl__big" aria-hidden="true">{year}</span><span class="kicker">{esc(kick)}</span><h3>{esc(title)}</h3>{"".join(f"<p>{esc(p)}</p>" for p in paras)}{q}{ln}{sign}</div>'
    body = f'''{phero('Creamos viajes fin de carrera <span>personalizados e inolvidables</span>', 'Más de 10.000 universitarios de toda España han viajado con nosotros desde 2015.', cr, '2026_06_WFT7862.webp', 'Grupo de universitarios de Only University en la playa')}
<section class="sec sec--azul" aria-labelledby="hist">
 <div class="wrap"><div class="sec-head reveal"><h2 class="tit tit--blanco" id="hist">Cómo nació <span>Only University</span></h2><p class="lead">Nuestra historia, año a año.</p></div>
 <div class="tl reveal"><div class="tl__years" role="tablist" aria-label="Años">{tabs}</div>{panels}
  <div class="tl__nav"><button class="btn btn--blanco btn--sm" type="button" data-tl="-1">{ico('prev')} Anterior</button><button class="btn btn--tinta btn--sm" type="button" data-tl="1">Siguiente {ico('next')}</button></div></div>
 </div>
</section>
<section class="sec" aria-labelledby="como"><div class="wrap split">
 <div class="reveal"><h2 class="tit" id="como">Cómo trabajamos <span>con cada grupo</span></h2>
  <p>En Only University trabajamos para que cada viaje sea una experiencia única e inolvidable. Hemos estado en los principales destinos, así que los conocemos de primera mano, y eso nos permite diseñar cada viaje ofreciendo lo mejor de cada lugar.</p>
  <p>Cada grupo dispone de atención personalizada, condiciones claras y el asesoramiento de un gestor especializado en el destino elegido.</p>
  <h3 class="mt">Nuestro equipo</h3>
  <p>Somos un equipo joven con más de 10 años de experiencia organizando viajes de fin de carrera. Miles de universitarios de toda España ya han confiado en nosotros y su viaje ha sido increíble e inolvidable, tal y como podéis comprobar en nuestras reseñas.</p>
  <p>En todos nuestros viajes elaboramos un contrato firmado en el que quedan detalladas todas las condiciones, servicios y características del viaje contratado, para que tengáis la tranquilidad de que todo queda por escrito.</p></div>
 <div class="split__img reveal">{img('2026_07_oficina-onlyuniversity.avif', 'Oficina de Only University', '(max-width:860px) 92vw, 560px')}</div>
</div></section>
<section class="sec sec--claro" aria-labelledby="ofi"><div class="wrap split split--rev">
 <div class="reveal"><h2 class="tit" id="ofi">Oficina <span>Only University</span></h2>
  <p>Only University nació en el Parque Científico Empresarial de la Universidad Miguel Hernández de Elche (Alicante). Somos una de las agencias de referencia de toda España en la organización de viajes para universitarios.</p>
  <p>Nuestro equipo estará encantado de atenderte, resolver tus dudas y ayudarte a preparar el viaje de fin de carrera que mejor se adapte a vuestro grupo, sin importar la universidad donde estudies.</p>
  <div class="contact-cards cc-split mt">
   <a class="ccard" href="tel:{S['phone_intl']}">{ui('icono-telefono', '', 52, 52)}<div><b>Teléfono</b><span>{S['phone']}</span></div></a>
   <a class="ccard" href="{wa_link()}" target="_blank" rel="noopener">{ui('icono-whatsapp', '', 52, 52)}<div><b>WhatsApp</b><span>{S['phone']}</span></div></a>
   <a class="ccard" href="mailto:{S['email']}">{ui('icono-email', '', 52, 27)}<div><b>Email</b><span>{S['email']}</span></div></a>
  </div></div>
 <div class="split__img reveal">{img('2026_07_0-universidad-miguel-hernandez-edifcio-altabix.avif', 'Edificio Altabix de la Universidad Miguel Hernández de Elche', '(max-width:860px) 92vw, 560px')}</div>
</div></section>
{reviews_section(bg='')}
{cta_band()}'''
    page(path, 'Conócenos: la historia de Only University desde 2015 | Only University',
         'Conoce la historia de Only University: quiénes somos, cómo trabajamos y por qué más de 10.000 universitarios han confiado en nosotros desde 2015.',
         body, og=og_image('2026_06_WFT7862.webp', 'conocenos'), schema=[crumbs_schema(cr), {'@type': 'AboutPage', 'name': 'Conócenos', 'about': {'@id': BASE + '/#org'}}])


# ------------------------------------------------------------------ TODA LA INFO
def build_info():
    path = 'toda-la-info/'
    set_path(path)
    cr = [('Inicio', ''), ('Toda la info', None)]
    steps = ''.join(f'<li class="reveal"><h3>{esc(t)}</h3><p>{esc(x.split(". ")[0])}.</p></li>' for t, x in D.PASOS)
    body = f'''{phero('Toda <span>la info</span>', '¿Cómo creamos el mejor viaje de fin de carrera? Todo lo que necesitas saber antes de reservar.', cr)}
<section class="sec" aria-labelledby="conf"><div class="wrap split">
 <div class="reveal"><span class="kicker">#Conócenos</span><h2 class="tit" id="conf">De total <span>confianza</span></h2>
  <p>Only University es una agencia de viajes de Elche nacida en el Parque Científico Empresarial de la Universidad Miguel Hernández, con título-licencia nº <b>{S['licence']}</b> de la Generalitat Valenciana.</p>
  <p>Cuenta con los seguros de responsabilidad civil y los avales frente a la administración que exige la ley. Además, en todos nuestros viajes realizamos un contrato para que tengáis todas las condiciones del viaje por escrito antes de realizar la reserva.</p>
  <p class="btns"><span class="badge-ok" style="background:var(--azul-claro)">✔ Licencia {S['licence']}</span><span class="badge-ok" style="background:var(--azul-claro)">✔ Seguro de RC y avales</span><span class="badge-ok" style="background:var(--azul-claro)">✔ Contrato con precio cerrado</span></p>
  <a class="btn btn--azul" href="{L('conocenos/')}">Nuestra historia {ico('arrow')}</a></div>
 <div class="split__img reveal">{img('2026_07_oficina-onlyuniversity.avif', 'Oficina de Only University', '(max-width:860px) 92vw, 560px')}</div>
</div></section>
<section class="sec sec--claro" aria-labelledby="p4"><div class="wrap">
 <div class="sec-head reveal"><h2 class="tit" id="p4">Cómo reservar <span>en 4 pasos</span></h2><p class="lead">Así de sencillo. <a href="{L('como-reservar/')}">Ver el proceso completo y las formas de pago</a>.</p></div>
 <ol class="steps">{steps}</ol></div>
</section>
<section class="sec" id="financiacion" aria-labelledby="ahorro"><div class="wrap">
 <div class="sec-head reveal"><span class="kicker">#Financiación</span><h2 class="tit" id="ahorro">Ideas para ahorrar <span>en tu viaje</span></h2>
  <p class="lead">Sabemos que conseguir el dinero para tu viaje no es fácil, pero no puedes dejar pasar la oportunidad de vivir la mejor experiencia de tu vida. Aquí tienes dos formas de conseguirlo, y las dos son compatibles.</p></div>
 <div class="tiles">
  <article class="tile reveal">{ui('papeletas-rifa-viaje-fin-de-carrera', 'Talonario de papeletas para la rifa del viaje fin de carrera', 455)}<h3>Venta de papeletas</h3>
   <p>Con la reserva de tu viaje te regalamos el primer talonario de papeletas. Este talonario será íntegro para ti y te ayudará a conseguir una importante cantidad de dinero. Es una de las formas de financiación más rápidas y con la que más dinero se obtiene para vuestro viaje de fin de carrera. Consulta toda la información, incluidas las bases del sorteo, con tu gestor personal.</p></article>
  <article class="tile reveal">{ui('colonias-merchandising-financiacion', 'Colonias y artículos de merchandising para financiar el viaje', 455)}<h3>Colonias y merchandising</h3>
   <p>Only University te facilitará el contacto y el acceso web de nuestro colaborador para que puedas hacer todo tipo de pedidos, a elegir entre una gran variedad de colonias y artículos de merchandising. Podrás obtener importantes beneficios para autofinanciar el mejor viaje de tu vida.</p></article>
 </div></div>
</section>
{faq_section(D.FAQ, bg='sec--claro')}
{cta_band()}'''
    page(path, 'Toda la info sobre tu viaje fin de carrera: confianza y financiación | Only University',
         'Agencia con licencia CV-Mm2381-A, seguros de RC, avales y contrato con precio cerrado. Cómo reservar en 4 pasos e ideas para financiar tu viaje de fin de carrera.',
         body, og=og_image('2026_07_Viaje-universitario-a-roma.avif', 'toda-la-info'), schema=[crumbs_schema(cr), faq_schema(D.FAQ)])


# ------------------------------------------------------------------ CONTACTO
def build_contacto():
    path = 'contacto/'
    set_path(path)
    cr = [('Inicio', ''), ('Contacto', None)]
    dests = ''.join(f'<option data-slug="{d["slug"]}">{esc(d["name"])}</option>' for d in D.DESTINOS) + '<option data-slug="otros">Otros destinos</option>'
    origen = ''.join(f'<option>{o}</option>' for o in ['Amigos', 'Google', 'Instagram', 'TikTok', 'Carteles / flyer', 'Otro'])
    body = f'''{phero('Contacta <span>con nosotros</span>', 'Pide presupuesto sin compromiso. Te respondemos en menos de 24 horas laborables, casi siempre por WhatsApp.', cr)}
<section class="sec" aria-labelledby="dudas"><div class="wrap">
 <div class="sec-head reveal"><h2 class="tit" id="dudas">Resolvemos <span>tus dudas</span></h2>
  <p class="lead">Tienes toda la información en nuestra web. Y si no encuentras lo que buscas, llámanos, escríbenos o completa el formulario.</p></div>
 <div class="contact-cards reveal">
  <a class="ccard" href="{wa_link('¡Hola Only University! Quiero información sobre un viaje de fin de carrera.')}" target="_blank" rel="noopener">{ui('icono-whatsapp', '', 52, 52)}<div><b>WhatsApp</b><span>{S['phone']}</span></div></a>
  <a class="ccard" href="tel:{S['phone_intl']}">{ui('icono-telefono', '', 52, 52)}<div><b>Teléfono</b><span>{S['phone']}</span></div></a>
  <a class="ccard" href="mailto:{S['email']}">{ui('icono-email', '', 52, 27)}<div><b>Email</b><span>{S['email']}</span></div></a>
 </div>
</div></section>
<section class="sec sec--claro" aria-labelledby="form-t"><div class="wrap--narrow">
 <div class="sec-head reveal"><h2 class="tit" id="form-t">O completa <span>nuestro formulario</span></h2></div>
 <form class="form reveal" id="presupuesto" novalidate data-endpoint="{FORM_ENDPOINT}" data-thanks="{L('gracias-formulario/')}" method="post">
  <div class="form__grid">
   <div class="field"><label for="f-nombre">Nombre <span class="req">*</span></label><input id="f-nombre" name="nombre" type="text" autocomplete="given-name" required><span class="err"></span></div>
   <div class="field"><label for="f-apellidos">Apellidos</label><input id="f-apellidos" name="apellidos" type="text" autocomplete="family-name"><span class="err"></span></div>
   <div class="field"><label for="f-email">Email <span class="req">*</span></label><input id="f-email" name="email" type="email" autocomplete="email" required><span class="err"></span></div>
   <div class="field"><label for="f-movil">Móvil <span class="req">*</span></label><input id="f-movil" name="movil" type="tel" autocomplete="tel" inputmode="tel" required><span class="err"></span></div>
   <div class="field"><label for="f-uni">Universidad</label><input id="f-uni" name="universidad" type="text"><span class="err"></span></div>
   <div class="field"><label for="f-carrera">Carrera</label><input id="f-carrera" name="carrera" type="text"><span class="err"></span></div>
   <div class="field"><label for="f-destino">Destino <span class="req">*</span></label><select id="f-destino" name="destino" required><option value="">Selecciona destino</option>{dests}</select><span class="err"></span></div>
   <div class="field"><label for="f-fecha">Fecha aproximada</label><input id="f-fecha" name="fecha" type="text" placeholder="Ej.: julio 2027"><span class="err"></span></div>
   <div class="field"><label for="f-viajeros">Nº de viajeros</label><input id="f-viajeros" name="viajeros" type="number" min="1" inputmode="numeric"><span class="err"></span></div>
   <fieldset class="field"><legend>¿Os queréis unir a otros grupos de universitarios?</legend><div class="radios"><label><input type="radio" name="open" value="Sí"> Sí</label><label><input type="radio" name="open" value="No"> No</label></div></fieldset>
   <div class="field full"><label for="f-com">Observaciones y comentarios</label><textarea id="f-com" name="comentarios" rows="4"></textarea></div>
   <div class="field full"><label for="f-origen">¿Cómo nos has conocido?</label><select id="f-origen" name="origen"><option value="">Selecciona una opción</option>{origen}</select></div>
   <div class="full">
    <div class="check"><input type="checkbox" id="f-priv" name="privacidad" value="Sí" required><label for="f-priv">He leído y acepto la <a href="{L('politica-privacidad/')}" target="_blank">política de privacidad</a>. <span class="req">*</span><span class="err" style="display:block"></span></label></div>
    <div class="check"><input type="checkbox" id="f-cons" name="consentimiento" value="Sí" required><label for="f-cons">Autorizo a Only University a tratar mis datos personales para atender mi solicitud de presupuesto, responder a mi consulta y contactar conmigo por correo electrónico, teléfono o WhatsApp en relación con los servicios solicitados. <span class="req">*</span><span class="err" style="display:block"></span></label></div>
   </div>
  </div>
  <div class="btns mt"><button class="btn" type="submit">Enviar solicitud {ico('arrow')}</button><a class="btn btn--wa" id="form-wa" href="{wa_link()}" target="_blank" rel="noopener">{ico('wa')} Enviar por WhatsApp</a></div>
  <p class="form__note">Los campos con <span class="req">*</span> son obligatorios. Responsable: {S['company']}. Finalidad: atender tu solicitud de presupuesto. Más información en la <a href="{L('politica-privacidad/')}">política de privacidad</a>.</p>
 </form>
</div></section>
{faq_section(D.FAQ[:4], bg='')}'''
    page(path, 'Contacto y presupuesto de viaje fin de carrera | Only University',
         'Pide presupuesto para vuestro viaje de fin de carrera: WhatsApp y teléfono 691 395 742, email info@onlyuniversity.es o formulario. Respondemos en menos de 24 h.',
         body, og=og_image('2026_06_Punta-cana-nuevos-amigos.webp', 'contacto'), schema=[crumbs_schema(cr), {'@type': 'ContactPage', 'name': 'Contacto', 'about': {'@id': BASE + '/#org'}}], prio='0.8')


def build_gracias():
    path = 'gracias-formulario/'
    set_path(path)
    body = f'''<section class="thanks"><div class="wrap--narrow">
 <p class="hero__kicker" style="color:var(--tinta);text-shadow:none">¡Gracias!</p>
 <h1>Hemos recibido <span style="color:var(--tinta)">tu solicitud</span></h1>
 <p class="lead" style="margin-inline:auto;color:var(--tinta)">Nuestro equipo ya está trabajando en ella. En breve nos pondremos en contacto contigo para ayudarte a organizar el viaje de fin de carrera que siempre has soñado.</p>
 <div class="btns mt"><a class="btn btn--tinta" href="{L()}">Volver al inicio</a><a class="btn btn--blanco" href="{L('top-destinos/')}">Ver destinos top</a></div>
</div></section>'''
    page(path, 'Gracias por tu solicitud | Only University', 'Hemos recibido tu solicitud de presupuesto. En breve nos pondremos en contacto contigo.', body, solid=True, noindex=True)


# ------------------------------------------------------------------ BLOG
def orig_key(url):
    m = re.search(r'uploads/(\d{4})/(\d{2})/([^"?]+)', url or '')
    if not m:
        return None
    base = re.sub(r'-\d+x\d+(\.[a-z]+)$', r'\1', m.group(3))
    k = f'{m.group(1)}_{m.group(2)}_{base}'
    if k in MEDIA:
        return k
    k2 = k.replace('.avif', '-scaled.avif').replace('.webp', '-scaled.webp')
    return k2 if k2 in MEDIA else None


def load(folder):
    out = []
    for f in sorted(os.listdir(os.path.join(SRC, 'content', folder))):
        raw = open(os.path.join(SRC, 'content', folder, f), encoding='utf-8').read()
        meta, body = raw.split('\n', 1)
        meta = json.loads(meta)
        meta['slug'] = f[:-5]
        meta['body'] = body
        out.append(meta)
    return out


POSTS = sorted(load('blog'), key=lambda p: p['published'], reverse=True)
COVER_FALLBACK = '2026_06_Fiesta-universitaria-barco.webp'


def post_cover(p):
    return orig_key(p['og_image']) or COVER_FALLBACK


def fix_links(h):
    def rep(m):
        href = m.group(1)
        if href.startswith('/wp-content/uploads/'):
            return m.group(0)
        if href.startswith('/'):
            p = href.lstrip('/').split('#')[0]
            anchor = '#' + href.split('#')[1] if '#' in href else ''
            p = p if (p == '' or p.endswith('/')) else p + '/'
            p = p.replace('.php/', '/')
            p = {'viajes-fin-de-carrera/': 'toda-la-info/', 'destinos/': 'top-destinos/', 'politica-de-privacidad/': 'politica-privacidad/',
                 'blog/viaje-universitario-riviera-maya/': 'viaje-universitario-a-riviera-maya/'}.get(p, p)
            p = re.sub(r'^destinos/(.+)$', r'top-destino/\1', p)
            return f'href="{L(p)}{anchor}"'
        return m.group(0)
    return re.sub(r'href="([^"]+)"', rep, h)


def render_content(h, alt):
    # galerías de Elementor: enlaces vacíos a imágenes -> rejilla de fotos
    def gal(m):
        keys = [orig_key(u) for u in re.findall(r'href="(/wp-content/uploads/[^"]+)"', m.group(0))]
        return '<div class="pgal">' + ''.join(img(k, alt, '(max-width:700px) 46vw, 220px') for k in keys if k) + '</div>'
    h = re.sub(r'(?:<a href="/wp-content/uploads/[^"]+">\s*</a>\s*)+', gal, h)
    h = re.sub(r'<img data-orig="([^"]+)" alt="([^"]*)">', lambda m: img(m.group(1), m.group(2) or alt, '(max-width:1000px) 92vw, 760px') if m.group(1) in MEDIA else '', h)
    h = fix_links(h)
    h = re.sub(r'<p>\s*Encuentra aquí las ofertas más interesantes de Vuelo\+Hotel:\s*</p>', '', h)
    return h


def excerpt(p, n=150):
    t = re.sub(r'<[^>]+>', '', (re.search(r'<p>(.*?)</p>', p['body'], re.S) or re.search('(.*)', p['body'])).group(1))
    t = html.unescape(t).strip()
    return (t[:n].rsplit(' ', 1)[0] + '…') if len(t) > n else t


def fecha(iso):
    meses = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
    y, m, d = iso.split('-')
    return f'{int(d)} de {meses[int(m) - 1]} de {y}'


def pcard(p, h='h2'):
    return f'''<article class="pcard reveal"><div class="pcard__img">{img(post_cover(p), p['h1'], '(max-width:700px) 92vw, 380px')}</div>
<div class="pcard__body"><time datetime="{p['published']}">{fecha(p['published'])}</time><{h}><a href="{L(p['slug'] + '/')}">{esc(p['h1'])}</a></{h}><p>{esc(excerpt(p))}</p></div></article>'''


def build_blog():
    path = 'blog/'
    set_path(path)
    cr = [('Inicio', ''), ('Blog', None)]
    body = f'''{phero('Blog de <span>viajes fin de carrera</span>', 'Guías, consejos y experiencias para preparar el mejor viaje de vuestra vida.', cr)}
<section class="sec"><div class="wrap"><div class="posts">{''.join(pcard(p) for p in POSTS)}</div></div></section>
{cta_band()}'''
    page(path, 'Blog de viajes fin de carrera: guías y consejos | Only University',
         'Consejos para tu viaje de fin de carrera: roaming, moneda, enchufes, jet lag, discotecas, qué destino elegir y experiencias de otros universitarios.',
         body, og=og_image(post_cover(POSTS[0]), 'blog'), schema=[crumbs_schema(cr), {'@type': 'Blog', 'name': 'Blog de Only University', 'url': BASE + '/blog/'}], changefreq='weekly')
    for p in POSTS:
        build_post(p)


def build_post(p):
    path = p['slug'] + '/'
    set_path(path)
    cr = [('Inicio', ''), ('Blog', 'blog/'), (p['h1'], None)]
    content = render_content(p['body'], p['h1'])
    words = len(re.sub(r'<[^>]+>', ' ', content).split())
    mins = max(2, round(words / 200))
    related = [q for q in POSTS if q['slug'] != p['slug']][:3]
    dlist = ''.join(f'<li><a href="{L("top-destino/" + d["slug"] + "/")}">{esc(d["name"])} <span>{price(d["price"])} €</span></a></li>' for d in D.DESTINOS)
    desc = p['description'] or excerpt(p, 155)
    title = p['title'].replace(' - Only University', '') + (' | Only University' if 'Only University' not in p['title'] else '')
    body = f'''<section class="phero"><div class="wrap--narrow">{crumbs(cr)}<h1 style="font-size:clamp(1.8rem,1.2rem + 2.4vw,3rem)">{esc(p['h1'])}</h1>
 <p class="post-meta"><time datetime="{p['published']}">{fecha(p['published'])}</time><span>{mins} min de lectura</span></p></div>{wave()}</section>
<section class="sec" style="padding-top:30px"><div class="wrap">
 <div class="article">
  <article class="prose">
   <div class="post-cover">{img(post_cover(p), p['h1'], '(max-width:1000px) 92vw, 840px', lazy=False, prio=True)}</div>
   {content}
  </article>
  <aside class="aside">
   <div class="aside__box"><h2>¿Organizamos vuestro viaje?</h2><p>Gestor personal por WhatsApp, pago a plazos y precio cerrado por contrato.</p>
    <a class="btn btn--tinta" href="{L('contacto/')}">Pedir presupuesto</a><a class="btn btn--wa" href="{wa_link('¡Hola! Vengo del blog y quiero información sobre un viaje de fin de carrera.')}" target="_blank" rel="noopener">{ico('wa')} WhatsApp</a></div>
   <div><h2 style="font-size:1.1rem">Destinos top</h2><ul class="aside__list">{dlist}</ul></div>
  </aside>
 </div>
</div></section>
<section class="sec sec--claro"><div class="wrap"><div class="sec-head"><h2 class="tit">Sigue <span>leyendo</span></h2></div><div class="posts">{''.join(pcard(q, 'h3') for q in related)}</div></div></section>'''
    schema = [crumbs_schema(cr), {'@type': 'BlogPosting', 'headline': p['h1'], 'description': desc, 'datePublished': p['published'],
                                  'dateModified': p['modified'] or p['published'], 'inLanguage': 'es', 'author': {'@id': BASE + '/#org'}, 'publisher': {'@id': BASE + '/#org'},
                                  'mainEntityOfPage': BASE + '/' + path, 'image': BASE + '/' + og_image(post_cover(p), 'blog-' + p['slug'][:60])}]
    page(path, title, desc, body, og=og_image(post_cover(p), 'blog-' + p['slug'][:60]), schema=schema, prio='0.6')


# ------------------------------------------------------------------ LEGALES Y 404
LEGAL_T = {'aviso-legal': 'Aviso legal', 'politica-privacidad': 'Política de privacidad', 'politica-de-cookies': 'Política de cookies'}


def build_legal():
    for p in load('legal'):
        path = p['slug'] + '/'
        set_path(path)
        t = LEGAL_T[p['slug']]
        content = re.sub(r'^\s*<h2>\s*' + re.escape(t) + r'\s*</h2>', '', p['body'], flags=re.I)
        content = render_content(content, t)
        body = f'''{phero(esc(t), '', [('Inicio', ''), (t, None)])}
<section class="sec"><div class="wrap--narrow legal prose">{content}</div></section>'''
        page(path, f'{t} | Only University', f'{t} de onlyuniversity.es, web de {S["company"]} (Only University).', body, prio='0.2', changefreq='yearly')


def build_404():
    set_path('')
    body = f'''<section class="thanks"><div class="wrap--narrow"><p class="hero__kicker" style="color:var(--tinta);text-shadow:none">Error 404</p>
<h1>Esta página <span style="color:var(--tinta)">se ha ido de viaje</span></h1>
<p class="lead" style="margin-inline:auto;color:var(--tinta)">No la encontramos, pero seguro que vuestro próximo destino sí.</p>
<div class="btns mt"><a class="btn btn--tinta" href="{L('top-destinos/')}">Ver destinos</a><a class="btn btn--blanco" href="{L()}">Ir al inicio</a></div></div></section>'''
    page('404.html', 'Página no encontrada | Only University', 'La página que buscas no existe.', body, solid=True, noindex=True)


# ------------------------------------------------------------------ escritura
def favicons():
    from PIL import Image
    logo = Image.open(os.path.join(ROOT, 'assets', 'img', 'logo-only-university.webp')).convert('RGBA')
    logo.resize((32, 32), Image.LANCZOS).save(os.path.join(ROOT, 'assets', 'favicon-32.png'))
    bg = Image.new('RGBA', (180, 180), (42, 184, 234, 255))
    bg.alpha_composite(logo.resize((172, 172), Image.LANCZOS), (4, 4))
    bg.convert('RGB').save(os.path.join(ROOT, 'assets', 'apple-touch-icon.png'))
    logo.save(os.path.join(ROOT, 'favicon.ico'), sizes=[(16, 16), (32, 32), (48, 48)])


def write():
    # borrar páginas generadas antes (carpetas con index.html generado)
    for path, doc in PAGES.items():
        out = os.path.join(ROOT, path if path.endswith('.html') else path + 'index.html')
        os.makedirs(os.path.dirname(out) or ROOT, exist_ok=True)
        open(out, 'w', encoding='utf-8').write(doc)
    sm = ''.join(f'<url><loc>{BASE}/{p}</loc><changefreq>{c}</changefreq><priority>{pr}</priority></url>' for p, c, pr in SITEMAP)
    open(os.path.join(ROOT, 'sitemap.xml'), 'w').write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    robots = 'User-agent: *\nDisallow: /\n' if NOINDEX else f'User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n'
    open(os.path.join(ROOT, 'robots.txt'), 'w').write(robots)
    json.dump(sorted(PAGES), open(os.path.join(ROOT, 'src', 'pages.json'), 'w'), indent=0)


def main():
    favicons()
    build_home()
    build_top()
    for i, d in enumerate(D.DESTINOS):
        build_dest(d, i)
    build_open_groups()
    build_como()
    build_conocenos()
    build_info()
    build_contacto()
    build_gracias()
    build_blog()
    build_legal()
    build_404()
    write()
    print(len(PAGES), 'páginas generadas', '(enlaces con index.html)' if INDEX_LINKS else '')


if __name__ == '__main__':
    main()
