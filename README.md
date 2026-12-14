# Only University · maqueta nueva

Web estática de [onlyuniversity.es](https://onlyuniversity.es) rehecha desde cero: mismo contenido, mismas fotos y mismas URLs, sin WordPress ni Elementor.

## Cómo se genera

```bash
python3 -I build.py            # enlaces limpios (carpeta/), para servidor web o GitHub Pages
OU_INDEX=1 python3 -I build.py # enlaces con index.html, para abrir los archivos sin servidor
python3 -I tools/check_links.py
python3 -m http.server 8000    # y abrir http://localhost:8000
```

- `src/data.py`: textos de destinos, precios, ventajas, preguntas frecuentes, Open Groups, historia, datos de contacto.
- `src/reviews.json`: reseñas de Google.
- `src/content/blog/` y `src/content/legal/`: entradas del blog y textos legales importados de la web actual.
- `src/media_map.json`: nombre original de cada foto → nombre nuevo optimizado.
- `assets/`: CSS, JS, fuentes (Permanent Marker y Poppins, alojadas aquí), imágenes WebP (3 tamaños), vídeo de portada (escritorio y móvil) e imágenes para compartir (`assets/og/`).
- `tools/images.py` y `tools/import_content.py`: scripts que convirtieron las fotos y el contenido de la web actual (necesitan la copia `_origen/`, que no está en el repositorio).

## Antes de publicarla en onlyuniversity.es

En `build.py`:

- `NOINDEX = False` (ahora es una maqueta y no se deja indexar).
- `FORM_ENDPOINT`: dirección a la que el formulario envía las solicitudes. Vacío = se envían por WhatsApp.
- Añadir el banner de cookies si se instala Google Analytics o Tag Manager.
