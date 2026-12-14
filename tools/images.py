"""Convierte las imágenes originales de la web actual (carpeta _origen/media) a WebP optimizado.

- Fotos: nombre descriptivo según la página donde se usan, tamaños 1600/1000/600 px de ancho (sin ampliar).
- Elementos gráficos (logo, pinceladas, iconos): nombre fijo (UI), un solo tamaño con transparencia.
Genera src/media_map.json: archivo original -> {name, w, h, widths}.

Uso: python3 -I tools/images.py
"""
import json, os, re, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, '_origen', 'media')
HTML = os.path.join(ROOT, '_origen', 'html')
OUT = os.path.join(ROOT, 'assets', 'img')
MAP = os.path.join(ROOT, 'src', 'media_map.json')

# Gráficos de marca: original -> (nombre, ancho máximo)
UI = {
    '2026_05_ChatGPT-Image-18-may-2026-13_57_41-2.avif': ('logo-only-university', 400),
    '2026_07_Imagen-portada-destacada.avif': ('sello-el-mejor-viaje-de-tu-vida', 320),
    '2026_05_ChatGPT_Image_19_may_2026__11_50_47-removebg-preview-1.avif': ('pincel-azul', 866),
    '2026_05_ChatGPT_Image_19_may_2026__13_49_43__1_-removebg-preview.avif': ('pincel-blanco', 1000),
    '2026_06_pincel.avif': ('pincel-naranja', 1200),
    '2026_05_ChatGPT_Image_19_may_2026__13_49_44__2_-removebg-preview.avif': ('flecha-azul', 240),
    '2026_05_ChatGPT-Image-20-may-2026-10_26_58-1.avif': ('avion-dibujo', 480),
    '2026_05_ChatGPT-Image-20-may-2026-09_38_08-1.avif': ('mundo-dibujo', 480),
    '2026_06_horario.avif': ('icono-reloj', 160),
    '2026_06_ChatGPT-Image-30-jun-2026-09_49_44-2-1.avif': ('icono-moneda', 160),
    '2026_06_ChatGPT-Image-30-jun-2026-09_49_44-3-1.avif': ('icono-avion', 160),
    '2026_06_ChatGPT-Image-30-jun-2026-09_49_45-4-1.avif': ('icono-vacuna', 160),
    '2026_06_dni.avif': ('icono-documentacion', 160),
    '2026_06_temperatura.avif': ('icono-temperatura', 160),
    '2026_07_ChatGPT-Image-1-jul-2026-09_06_30-2-1.avif': ('icono-whatsapp', 160),
    '2026_07_ChatGPT-Image-1-jul-2026-09_06_31-3-1.png': ('icono-telefono', 160),
    '2026_07_ChatGPT-Image-28-jul-2026-15_05_58-1.png': ('icono-email', 200),
    '2026_07_ChatGPT-Image-1-jul-2026-10_39_24-2.avif': ('mapa-elche-alicante', 600),
    '2026_06_Captura-de-pantalla-2026-06-30-102204.avif': ('icono-banco', 200),
    '2026_06_Captura-de-pantalla-2026-06-30-102305.avif': ('icono-efectivo', 200),
    '2026_07_rifa-para-viaje-fin-de-curso.avif': ('papeletas-rifa-viaje-fin-de-carrera', 455),
    '2026_07_perfume.avif': ('colonias-merchandising-financiacion', 455),
    '2026_07_fondo-circulo.avif': ('circulo-blanco', 600),
    '2026_06_ee52e7f1-9e38-4d5a-9a64-b7f3615af577-removebg-preview.avif': ('ruinas-tulum-recorte', 666),
}

SKIP = {
    '2026_05_Captura-de-pantalla-2026-08-04-105203.png', '2026_08_Captura-de-pantalla-2026-08-04-105917.png',
    '2026_08_Captura-de-pantalla-2026-08-04-110149.png', '2026_09_Screenshot-2026-09-21-133902.jpg',
    '2026_06_horario.png', '2026_06_pincel.png', '2026_06_temperatura.png', '2026_07_ChatGPT-Image-1-jul-2026-09_06_30-2-1.png',
    '2026_07_Viaje-universitario-ribera-maya.jpg', '2026_05_ChatGPT-Image-18-may-2026-13_57_41-1.avif', '2026_05_logo.avif',
    '2026_08_favicon-32x32-1.png', '2026_10_Video-Project-6-comprimido.mp4',
}

# Prefijo descriptivo según la página donde aparece la foto (por orden de prioridad)
PAGES = [
    ('top-destino__viaje-fin-carrera-punta-cana', 'viaje-fin-de-carrera-punta-cana'),
    ('top-destino__viaje-fin-carrera-riviera-maya', 'viaje-fin-de-carrera-riviera-maya'),
    ('top-destino__crucero-universitario', 'crucero-universitario-mediterraneo'),
    ('top-destino__viaje-fin-carrera-malta', 'viaje-fin-de-carrera-malta'),
    ('top-destino__viaje-fin-carrera-islas-griegas', 'crucero-islas-griegas-fin-de-carrera'),
    ('top-destino__viaje-fin-carrera-tenerife', 'viaje-fin-de-carrera-tenerife'),
    ('top-destino__viaje-fin-carrera-tailandia', 'viaje-fin-de-carrera-tailandia'),
    ('top-destino__viaje-fin-carrera-cuba', 'viaje-fin-de-carrera-cuba'),
    ('home', 'viaje-fin-de-carrera-only-university'),
    ('conocenos', 'only-university-equipo'),
    ('blog', 'blog-viajes-universitarios'),
]
KEYWORDS = [  # si el nombre original ya dice el destino, manda el nombre
    (r'punta.?cana|saona|coco.?bongo', 'viaje-fin-de-carrera-punta-cana'),
    (r'riviera|rivera|ribera|chichen', 'viaje-fin-de-carrera-riviera-maya'),
    (r'tenerife|teide', 'viaje-fin-de-carrera-tenerife'),
    (r'tailandia', 'viaje-fin-de-carrera-tailandia'),
    (r'cuba|habana|varadero|vinales|cayo|lanchas', 'viaje-fin-de-carrera-cuba'),
    (r'malta', 'viaje-fin-de-carrera-malta'),
    (r'griegas|mikonos|chania', 'crucero-islas-griegas-fin-de-carrera'),
    (r'crucero|msc|genova|roma', 'crucero-universitario-mediterraneo'),
]
WIDTHS = [1600, 1000, 600]


def page_usage():
    usage = {}
    for f in sorted(os.listdir(HTML)):
        h = open(os.path.join(HTML, f), encoding='utf-8', errors='replace').read()
        for m in set(re.findall(r'uploads/(\d{4})/(\d{2})/([^"\'\s)\\,?]+)', h)):
            base = re.sub(r'-\d+x\d+(\.[a-z]+)$', r'\1', m[2])
            usage.setdefault(f'{m[0]}_{m[1]}_{base}', []).append(f[:-5])
    return usage


def main():
    os.makedirs(OUT, exist_ok=True)
    usage = page_usage()
    counters = {}
    result = {}
    for f in sorted(os.listdir(SRC)):
        if f in SKIP:
            continue
        try:
            im = Image.open(os.path.join(SRC, f))
            im.load()
        except Exception:
            print('no se puede leer, se omite:', f)
            continue
        if f in UI:
            name, maxw = UI[f]
            im = im.convert('RGBA')
            if im.width > maxw:
                im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
            im.save(os.path.join(OUT, name + '.webp'), quality=88, method=6)
            result[f] = {'name': name, 'w': im.width, 'h': im.height, 'widths': [im.width], 'ui': True}
            continue
        low = f.lower()
        prefix = next((p for rx, p in KEYWORDS if re.search(rx, low)), None)
        if not prefix:
            pages = usage.get(f, [])
            prefix = next((p for key, p in PAGES if key in pages), None)
        if not prefix:
            prefix = 'viaje-fin-de-carrera-blog' if any(p for p in usage.get(f, [])) else 'viaje-fin-de-carrera'
        counters[prefix] = counters.get(prefix, 0) + 1
        name = f'{prefix}-{counters[prefix]:02d}'
        im = im.convert('RGB')
        widths = []
        for w in WIDTHS:
            if w > im.width and widths:
                continue
            tw = min(w, im.width)
            if tw in widths:
                continue
            r = im.resize((tw, round(im.height * tw / im.width)), Image.LANCZOS) if tw < im.width else im
            suffix = '' if not widths else f'-{tw}'
            r.save(os.path.join(OUT, f'{name}{suffix}.webp'), quality=68, method=6)
            widths.append(tw)
        result[f] = {'name': name, 'w': widths[0], 'h': round(im.height * widths[0] / im.width), 'widths': widths}
    json.dump(result, open(MAP, 'w'), indent=1, ensure_ascii=False)
    print(len(result), 'imágenes')


if __name__ == '__main__':
    main()
