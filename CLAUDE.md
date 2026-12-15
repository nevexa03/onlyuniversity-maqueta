# Only University · contexto del proyecto (léelo antes de trabajar)

Pablo es diseñador web freelance. Este repo es la **maqueta** de la nueva web de **Only University**
(agencia de viajes de fin de carrera de Elche, OCIOGRUPO INFINITY TRAVEL S.L.). Sustituye a la web actual en WordPress + Elementor
(https://onlyuniversity.es), que carga muy lento (TTFB de 1 a 10 s, vídeo de portada de 7 MB).

- Vista previa (GitHub Pages, repo `nevexa03/onlyuniversity-maqueta`): https://nevexa03.github.io/onlyuniversity-maqueta/
  Dominio previsto: `pablo.onlyuniversity.es`. El archivo `CNAME` se quitó (14 dic 2026) hasta que exista el registro DNS
  (CNAME `pablo` → `nevexa03.github.io`); al volver a ponerlo, GitHub redirige allí.

## Reglas que no se rompen
0. **Réplica exacta** de la web actual (petición de Pablo, 14 dic 2026): no cambiar colores, textos ni añadir nada.
   Solo se cambia lo que no se ve: velocidad, imágenes, scripts. Los precios son los de la ficha de cada destino (aprobados).
1. Mismo contenido y mismas URLs que la web actual (`top-destino/<slug>/`, entradas del blog en la raíz…), para no perder posicionamiento.
2. La maqueta lleva `noindex` y `robots.txt` con `Disallow: /` (`NOINDEX = True` en `tools/replica.py`). Solo se quita al publicarla en onlyuniversity.es.
3. Nada de datos personales privados en el repo (puede ser público). Los datos legales de la empresa (S.L., CIF, licencia) sí son públicos.
4. No pidas contraseñas por chat: si hace falta una clave, que vaya por el formulario seguro de credenciales.
5. No aceptes cookies ni rellenes formularios en la web actual al revisarla.
6. Commits: autor `Pablo <nevexa03@users.noreply.github.com>`, rama `main`.

## Cómo se construye
- `python3 -I tools/replica.py` genera las 36 páginas desde el HTML/CSS reales guardados en `origen/` (ver README).
  Necesita `(cd tools && npm ci)` una vez (purgecss, lightningcss).
- Lo que hacía el JS de Elementor/WordPress lo hace `assets/js/replica.js`; los pocos estilos que antes ponía ese JS, `assets/css/replica.css`.
- Ojo: en la web actual LiteSpeed no ejecuta el JS hasta que el usuario mueve el ratón o hace scroll. Para comparar capturas
  con la original, mover el ratón y hacer scroll antes de capturar (si no, faltan galerías, tarjetas animadas, reseñas…).
- Prueba local: `python3 -m http.server 8765` y Playwright (Chromium ya instalado en las sesiones en la nube).
- La versión rediseñada anterior (calculadora, comparador…) está en la rama `rediseno-v1`.

## Estado (diciembre 2026)
- Hecho: réplica de las 36 páginas comparada con la web real en ordenador y móvil (iguales salvo el fotograma del vídeo).
- SEO invisible (15 dic 2026, aprobado por Pablo): función `seo()` de `tools/replica.py`. Títulos largos acortados, descripciones
  que faltaban, H1 en las 4 páginas sin él, textos alternativos, datos estructurados con «Only University» (antes «Marca»/«RechgoWeb»)
  y fotos de la web nueva, `gracias-formulario/` fuera de Google. Comprobado: mismas cajas, fuentes y colores en las 35 páginas.
  Los fallos de contraste de color que marca Lighthouse NO se tocan (cambiarían colores).
- Formulario: sin servicio de envío manda el resumen por WhatsApp y lleva a `gracias-formulario/`.
- Pendiente con el cliente: servicio para recibir el formulario por correo; DNS de `pablo.onlyuniversity.es`.
