# Only University · réplica rápida de la web

Copia exacta de [onlyuniversity.es](https://onlyuniversity.es) (mismo diseño, colores, textos, fotos y URLs) convertida en web
estática: sin WordPress, Elementor, jQuery ni plugins, para que cargue rápido.

## Cómo se genera

```bash
(cd tools && npm ci)                 # una vez: purgecss y lightningcss
python3 -I tools/replica.py          # genera las 36 páginas, su CSS, 404, sitemap y robots
python3 -I tools/replica.py home     # solo una página (nombre del archivo en origen/html)
python3 -m http.server 8000          # y abrir http://localhost:8000
```

- `origen/html/` y `origen/css/`: el HTML y el CSS reales de cada página de la web actual (comprimidos), punto de partida de la réplica.
- `origen/ext/`: CSS de Google Fonts, Trustindex (reseñas) y Swiper que la web actual carga aparte; y el JS propio de la web, como referencia.
- `tools/replica.py`: limpia cada página (quita scripts de WordPress, LiteSpeed, Complianz, GTM…), cambia cada foto por su WebP
  optimizado en 3 tamaños, deja en cada página solo el CSS que usa (`assets/css/p/<página>.css`) y aloja las fuentes en la web.
- `assets/js/replica.js`: hace lo que hacía el JS de Elementor (menús, panel lateral del móvil, cabecera fija, animaciones,
  carruseles, galerías y visor de fotos, índice de contenidos, reseñas, acordeones, formulario) y el código propio de la web
  (cabecera azul al bajar, galería que se mueve sola, preguntas frecuentes, historia de Conócenos).
- `assets/js/swiper-bundle.min.js`: Swiper 8.4.5 (el mismo que usa Elementor), solo en páginas con carrusel.
- `assets/video/`: vídeo de portada comprimido (1,9 MB escritorio / 0,9 MB móvil, antes 7,2 MB) con fotograma inicial.
- `src/media_map.json` y `src/media_map_extra.json`: nombre de cada foto de WordPress → su WebP. Las fotos nuevas se convierten solas
  si está la carpeta `_origen/media` con los originales (no va al repositorio).

## Antes de publicarla en onlyuniversity.es

En `tools/replica.py`:

- `NOINDEX = False` (ahora es una maqueta: lleva `noindex` y `robots.txt` lo bloquea todo).
- El formulario de contacto, sin servicio de envío, manda el resumen por WhatsApp. Para recibirlo por correo, poner la dirección del
  servicio (Formspree, Getform…) en `data-endpoint` del formulario o en `window.OU_FORM_ENDPOINT`.
- La web actual no carga Google Analytics/Tag Manager hasta aceptar cookies; si se van a usar, añadir el banner de cookies.

La versión anterior rediseñada (con calculadora, comparador, etc.) está guardada en la rama `rediseno-v1`.
