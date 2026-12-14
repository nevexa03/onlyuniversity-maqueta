# Only University · contexto del proyecto (léelo antes de trabajar)

Pablo es diseñador web freelance. Este repo es la **maqueta** de la nueva web de **Only University**
(agencia de viajes de fin de carrera de Elche, OCIOGRUPO INFINITY TRAVEL S.L.). Sustituye a la web actual en WordPress + Elementor
(https://onlyuniversity.es), que carga muy lento (TTFB de 1 a 10 s, vídeo de portada de 7 MB).

- Vista previa (GitHub Pages, repo `nevexa03/onlyuniversity-maqueta`): https://nevexa03.github.io/onlyuniversity-maqueta/
  Dominio previsto: `pablo.onlyuniversity.es`. El archivo `CNAME` se quitó (14 dic 2026) hasta que exista el registro DNS
  (CNAME `pablo` → `nevexa03.github.io`); al volver a ponerlo, GitHub redirige allí.

## Reglas que no se rompen
1. Mismo contenido y mismas URLs que la web actual (`top-destino/<slug>/`, entradas del blog en la raíz…), para no perder posicionamiento.
2. La maqueta lleva `noindex` y `robots.txt` con `Disallow: /` (`NOINDEX = True` en `build.py`). Solo se quita al publicarla en onlyuniversity.es.
3. Nada de datos personales privados en el repo (puede ser público). Los datos legales de la empresa (S.L., CIF, licencia) sí son públicos.
4. No pidas contraseñas por chat: si hace falta una clave, que vaya por el formulario seguro de credenciales.
5. No aceptes cookies ni rellenes formularios en la web actual al revisarla.
6. Commits: autor `Pablo <nevexa03@users.noreply.github.com>`, rama `main`.

## Cómo se construye
- `python3 -I build.py` genera todas las páginas (37) desde `src/`. `python3 -I tools/check_links.py` comprueba los enlaces.
- Textos: `src/data.py` (destinos, precios, FAQ, Open Groups, historia), `src/reviews.json`, `src/content/blog|legal/*.html`
  (1.ª línea JSON con título y meta).
- Imágenes: `assets/img/NOMBRE.webp` + `-1000` y `-600`; `src/media_map.json` traduce el nombre original de WordPress al nuevo.
  En `build.py`, `img(clave_original, alt, sizes)` pone srcset, tamaños y lazy solo.
- Fotos para compartir (WhatsApp, redes): JPG 1200×630 en `assets/og/`, se crean al generar si no existen.
- Vídeo de portada: `assets/video/hero-1280.mp4` (escritorio) y `hero-movil.mp4` (vertical), se cargan después de la página.
- Formulario de presupuesto: sin `FORM_ENDPOINT` envía el resumen por WhatsApp y lleva a `gracias-formulario/`.
- Prueba local: `python3 -m http.server 8765` y Playwright (Chromium ya instalado en las sesiones en la nube).

## Estado (diciembre 2026)
- Hecho: 37 páginas (inicio, 8 destinos, top destinos con comparador, Open Groups, cómo reservar, conócenos, toda la info,
  contacto, gracias, blog con 15 entradas, 3 legales, 404). Lighthouse móvil 92–98, ordenador 100, accesibilidad 97–98.
- Pendiente de confirmar con el cliente: precios (la web actual tiene precios distintos en la portada y en cada destino;
  se han usado los de cada destino), extras del crucero, dónde está la oficina hoy, servicio para recibir el formulario,
  enlace al perfil de Google con la nota media.
