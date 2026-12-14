/* Only University · sustituye al JS de WordPress/Elementor (≈1 MB) con lo mínimo para que todo funcione igual. */
(function () {
  'use strict';
  var d = document, W = window;
  var $$ = function (s, c) { return Array.prototype.slice.call((c || d).querySelectorAll(s)); };
  var dev = function () { var w = W.innerWidth; return w <= 767 ? 'mobile' : (w <= 1024 ? 'tablet' : 'desktop'); };
  var settings = function (el) { try { return JSON.parse(el.getAttribute('data-settings') || '{}'); } catch (e) { return {}; } };
  var has = function (v) { return v !== undefined && v !== null && v !== ''; };
  function devSet(s, k) {
    var dv = dev();
    if (dv === 'mobile' && has(s[k + '_mobile'])) return s[k + '_mobile'];
    if (dv !== 'desktop' && has(s[k + '_tablet'])) return s[k + '_tablet'];
    return s[k];
  }
  var reduce = W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var root = (d.querySelector('script[src*="assets/js/replica.js"]').getAttribute('src') || '').replace(/assets\/js\/replica\.js.*$/, '');

  /* ---------- fondos con carga diferida de Elementor ---------- */
  (function () {
    var els = $$('.e-con.e-parent:not(.e-lazyloaded)');
    if (!('IntersectionObserver' in W)) { els.forEach(function (e) { e.classList.add('e-lazyloaded'); }); return; }
    var io = new IntersectionObserver(function (en) {
      en.forEach(function (x) { if (x.isIntersecting) { x.target.classList.add('e-lazyloaded'); io.unobserve(x.target); } });
    }, { rootMargin: '200px 0px 200px 0px' });
    els.forEach(function (e) { io.observe(e); });
  })();

  /* ---------- animaciones de entrada ---------- */
  (function () {
    var els = $$('.elementor-invisible');
    var run = function (el) {
      var s = settings(el), name = devSet(s, '_animation') || devSet(s, 'animation');
      if (!name || name === 'none' || reduce) { el.classList.remove('elementor-invisible'); return; }
      var delay = +(s._animation_delay || s.animation_delay || 0);
      setTimeout(function () {
        el.classList.remove('elementor-invisible');
        el.classList.add('animated', name);
        var dur = s._animation_duration || s.animation_duration;
        if (dur) el.classList.add('animated-' + dur);
      }, delay);
    };
    if (!('IntersectionObserver' in W)) { els.forEach(run); return; }
    var io = new IntersectionObserver(function (en) {
      en.forEach(function (x) { if (x.isIntersecting) { io.unobserve(x.target); run(x.target); } });
    }, { rootMargin: '0px 0px -5% 0px' });
    els.forEach(function (e) { io.observe(e); });
  })();

  /* ---------- elementos fijos (cabecera y otros "sticky") ---------- */
  (function () {
    $$('[data-settings*="sticky"]').forEach(function (el) {
      var s = settings(el);
      if (s.sticky !== 'top') return;
      var on = s.sticky_on || ['desktop', 'tablet', 'mobile'];
      var off = +(devSet(s, 'sticky_offset') || 0), eff = +(devSet(s, 'sticky_effects_offset') || 0);
      if (el.closest('[data-elementor-type="header"]')) {
        var spacer = null;
        var place = function () {
          var active = on.indexOf(dev()) > -1;
          if (!active) {
            if (spacer) { spacer.remove(); spacer = null; }
            el.classList.remove('elementor-sticky', 'elementor-sticky--active', 'elementor-sticky--effects');
            el.style.position = el.style.top = el.style.width = ''; return;
          }
          if (!spacer) {
            // igual que Elementor: una copia invisible ocupa el sitio de la cabecera
            spacer = el.cloneNode(true);
            spacer.classList.add('elementor-sticky__spacer');
            spacer.setAttribute('aria-hidden', 'true'); spacer.setAttribute('inert', '');
            spacer.style.visibility = 'hidden'; spacer.style.transition = 'none'; spacer.style.animation = 'none';
            $$('[id]', spacer).forEach(function (n) { n.removeAttribute('id'); });
            el.parentNode.insertBefore(spacer, el.nextSibling);
          }
          el.classList.add('elementor-sticky', 'elementor-sticky--active');
          el.style.position = 'fixed'; el.style.top = off + 'px'; el.style.width = el.parentNode.clientWidth + 'px';
          el.style.marginTop = el.style.marginBottom = '0px';
        };
        var scroll = function () { el.classList.toggle('elementor-sticky--effects', W.scrollY > eff && on.indexOf(dev()) > -1); };
        place(); scroll();
        W.addEventListener('scroll', scroll, { passive: true });
        var t; W.addEventListener('resize', function () { clearTimeout(t); t = setTimeout(place, 100); });
      } else {
        var apply = function () {
          var a = on.indexOf(dev()) > -1;
          el.style.position = a ? 'sticky' : ''; el.style.top = a ? off + 'px' : '';
          el.style.alignSelf = a ? 'flex-start' : '';
        };
        apply(); W.addEventListener('resize', apply);
      }
    });
  })();

  /* ---------- menús ---------- */
  (function () {
    // menú vertical (panel lateral del móvil): el primer toque abre el submenú
    $$('.elementor-nav-menu--layout-vertical .menu-item-has-children > a').forEach(function (a) {
      var sub = a.nextElementSibling;
      if (!sub) return;
      a.classList.add('has-submenu');
      a.setAttribute('aria-haspopup', 'true'); a.setAttribute('aria-expanded', 'false');
      a.addEventListener('click', function (e) {
        var open = sub.classList.contains('ou-open');
        var arrow = e.target.closest('.sub-arrow');
        if (!open || arrow) {
          e.preventDefault();
          sub.classList.toggle('ou-open', !open);
          a.classList.toggle('highlighted', !open);
          a.setAttribute('aria-expanded', String(!open));
        }
      });
    });
    // menú horizontal: teclado
    $$('.elementor-nav-menu--layout-horizontal .menu-item-has-children > a').forEach(function (a) {
      a.classList.add('has-submenu'); a.setAttribute('aria-haspopup', 'true');
    });
    // botón hamburguesa del widget de menú (tablet)
    $$('.elementor-menu-toggle').forEach(function (t) {
      t.addEventListener('click', function () {
        var on = !t.classList.contains('elementor-active');
        t.classList.toggle('elementor-active', on); t.setAttribute('aria-expanded', String(on));
        var dd = t.parentNode.querySelector('.elementor-nav-menu--dropdown.elementor-nav-menu__container');
        if (dd) dd.setAttribute('aria-hidden', String(!on));
      });
    });
  })();

  /* ---------- panel lateral (off-canvas) ---------- */
  (function () {
    function parse(href) {
      var h = decodeURIComponent(href || '');
      var m = h.match(/action=off_canvas:(open|close|toggle)(?:&settings=([^&#]+))?/);
      if (!m) return null;
      var st = {};
      try { st = m[2] ? JSON.parse(atob(m[2])) : {}; } catch (e) { }
      return { mode: m[1], id: st.id };
    }
    var current = null;
    function open(id, trigger) {
      var oc = d.getElementById('off-canvas-' + id); if (!oc) return;
      oc.removeAttribute('inert'); oc.setAttribute('aria-hidden', 'false');
      d.body.classList.add('e-off-canvas__no-scroll');
      current = { el: oc, trigger: trigger };
      $$('a[href*="off_canvas"]').forEach(function (a) { var p = parse(a.getAttribute('href')); if (p && p.id === id) a.setAttribute('aria-expanded', 'true'); });
      var f = oc.querySelector('a, button'); if (f) setTimeout(function () { f.focus({ preventScroll: true }); }, 50);
    }
    function close() {
      if (!current) return;
      var oc = current.el;
      oc.setAttribute('aria-hidden', 'true'); oc.setAttribute('inert', '');
      d.body.classList.remove('e-off-canvas__no-scroll');
      $$('a[href*="off_canvas"][aria-expanded="true"]').forEach(function (a) { a.setAttribute('aria-expanded', 'false'); });
      if (current.trigger) current.trigger.focus({ preventScroll: true });
      current = null;
    }
    d.addEventListener('click', function (e) {
      var a = e.target.closest('a[href*="elementor-action"]');
      if (a) {
        var p = parse(a.getAttribute('href'));
        if (p) {
          e.preventDefault();
          if (p.mode === 'close' || (p.mode === 'toggle' && current)) close(); else if (p.id) open(p.id, a);
          return;
        }
      }
      if (current && e.target.classList.contains('e-off-canvas__overlay')) close();
      if (current && e.target.closest('.e-off-canvas a[href]:not([href*="elementor-action"])')) close();
    });
    d.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
  })();

  /* ---------- acordeones de Elementor (<details>) ---------- */
  $$('.elementor-widget-n-accordion').forEach(function (w) {
    var s = settings(w), items = $$('details.e-n-accordion-item', w);
    items.forEach(function (it) {
      var sum = it.querySelector('summary');
      it.addEventListener('toggle', function () {
        if (sum) sum.setAttribute('aria-expanded', String(it.open));
        if (it.open && s.max_items_expended === 'one') items.forEach(function (o) { if (o !== it && o.open) o.open = false; });
      });
    });
  });

  /* ---------- índice de contenidos ---------- */
  $$('.elementor-widget-table-of-contents').forEach(function (w) {
    var s = settings(w), body = w.querySelector('.elementor-toc__body');
    var set = function (collapsed) {
      w.classList.toggle('elementor-toc--collapsed', collapsed);
      if (body) body.style.display = collapsed ? 'none' : '';
      $$('.elementor-toc__toggle-button', w).forEach(function (b) { b.setAttribute('aria-expanded', String(!collapsed)); });
    };
    var min = s.minimized_on === 'tablet' ? dev() !== 'desktop' : (s.minimized_on === 'mobile' ? dev() === 'mobile' : false);
    if (s.minimize_box === 'yes' && min) set(true);
    $$('.elementor-toc__toggle-button', w).forEach(function (b) {
      var go = function () { set(!w.classList.contains('elementor-toc--collapsed')); };
      b.addEventListener('click', go);
      b.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } });
    });
  });

  /* ---------- galería de Elementor Pro (cuadrícula) ---------- */
  $$('.elementor-widget-gallery').forEach(function (w) {
    var s = settings(w), c = w.querySelector('.elementor-gallery__container');
    if (!c) return;
    var items = $$('.e-gallery-item', c);
    var layout = function () {
      var cols = +(devSet(s, 'columns') || 4), gap = devSet(s, 'gap') || { size: 10 };
      var ar = (s.aspect_ratio || '3:2').split(':');
      c.classList.add('e-gallery-container', 'e-gallery-grid', 'e-gallery--ltr', 'e-gallery--lazyload');
      c.style.setProperty('--hgap', (gap.size || 0) + 'px'); c.style.setProperty('--vgap', (gap.size || 0) + 'px');
      c.style.setProperty('--animation-duration', '350ms'); c.style.setProperty('--columns', cols);
      var rows = Math.ceil(items.length / cols);
      c.style.setProperty('--rows', rows);
      c.style.setProperty('--aspect-ratio', (ar[1] / ar[0] * 100) + '%');
      c.style.setProperty('--container-aspect-ratio', (ar[1] / ar[0] * 100 * rows / cols) + '%');
      items.forEach(function (it, i) { it.style.setProperty('--column', i % cols); it.style.setProperty('--row', Math.floor(i / cols)); });
    };
    layout(); W.addEventListener('resize', layout);
    var load = function (img) {
      img.style.backgroundImage = 'url("' + img.getAttribute('data-thumbnail') + '")';
      img.classList.add('e-gallery-image-loaded');
    };
    var imgs = $$('.e-gallery-image[data-thumbnail]', c);
    if ('IntersectionObserver' in W) {
      var io = new IntersectionObserver(function (en) { en.forEach(function (x) { if (x.isIntersecting) { load(x.target); io.unobserve(x.target); } }); }, { rootMargin: '300px' });
      imgs.forEach(function (i) { io.observe(i); });
    } else imgs.forEach(load);
  });

  /* ---------- visor de fotos (sustituye al lightbox de Elementor) ---------- */
  (function () {
    var lb, img, count, list = [], idx = 0, last;
    function build() {
      lb = d.createElement('div');
      lb.className = 'ou-lb'; lb.setAttribute('role', 'dialog'); lb.setAttribute('aria-modal', 'true'); lb.setAttribute('aria-label', 'Galería de fotos');
      lb.innerHTML = '<div class="ou-lb__count"></div><button type="button" class="ou-lb__close" aria-label="Cerrar">×</button>' +
        '<button type="button" class="ou-lb__prev" aria-label="Foto anterior">‹</button><img alt=""><button type="button" class="ou-lb__next" aria-label="Foto siguiente">›</button>';
      d.body.appendChild(lb);
      img = lb.querySelector('img'); count = lb.querySelector('.ou-lb__count');
      lb.querySelector('.ou-lb__close').onclick = hide;
      lb.querySelector('.ou-lb__prev').onclick = function () { show(idx - 1); };
      lb.querySelector('.ou-lb__next').onclick = function () { show(idx + 1); };
      lb.addEventListener('click', function (e) { if (e.target === lb) hide(); });
      var x0 = null;
      lb.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; }, { passive: true });
      lb.addEventListener('touchend', function (e) { if (x0 === null) return; var dx = e.changedTouches[0].clientX - x0; if (Math.abs(dx) > 40) show(idx + (dx < 0 ? 1 : -1)); x0 = null; });
      d.addEventListener('keydown', function (e) {
        if (!lb.classList.contains('is-open')) return;
        if (e.key === 'Escape') hide(); if (e.key === 'ArrowRight') show(idx + 1); if (e.key === 'ArrowLeft') show(idx - 1);
      });
    }
    function show(i) {
      idx = (i + list.length) % list.length;
      img.src = list[idx].getAttribute('href');
      img.alt = list[idx].getAttribute('data-elementor-lightbox-title') || '';
      count.textContent = list.length > 1 ? (idx + 1) + ' / ' + list.length : '';
      lb.querySelector('.ou-lb__prev').hidden = lb.querySelector('.ou-lb__next').hidden = list.length < 2;
    }
    function hide() { lb.classList.remove('is-open'); d.body.style.overflow = ''; if (last) last.focus({ preventScroll: true }); }
    d.addEventListener('click', function (e) {
      var a = e.target.closest('a[data-elementor-open-lightbox="yes"], a[data-elementor-open-lightbox="default"]');
      if (!a || !/\.(webp|jpe?g|png|gif|avif)(\?|$)/i.test(a.getAttribute('href') || '')) return;
      e.preventDefault();
      if (!lb) build();
      var g = a.getAttribute('data-elementor-lightbox-slideshow');
      list = g ? $$('a[data-elementor-lightbox-slideshow="' + g + '"]').filter(function (x) { return !x.closest('[aria-hidden="true"], .swiper-slide-duplicate'); }) : [a];
      last = a; lb.classList.add('is-open'); d.body.style.overflow = 'hidden';
      show(Math.max(0, list.indexOf(a)));
      lb.querySelector('.ou-lb__close').focus({ preventScroll: true });
    });
  })();

  /* ---------- vídeo de fondo (fotograma al instante, vídeo comprimido después de cargar la página) ---------- */
  var bgList = [];
  $$('[data-settings*="background_video_link"]').forEach(function (el) {
    var s = settings(el), box = el.querySelector(':scope > .elementor-background-video-container, :scope > .e-con-inner > .elementor-background-video-container');
    if (!box) return;
    if (dev() === 'mobile' && s.background_play_on_mobile !== 'yes') return;
    var mobile = W.innerWidth <= 767;
    var v = box.querySelector('video');
    if (!v) { v = d.createElement('video'); v.className = 'elementor-background-video-hosted'; v.setAttribute('role', 'presentation'); box.appendChild(v); }
    v.muted = true; v.playsInline = true; v.loop = s.background_play_once !== 'yes'; v.preload = 'none';
    v.poster = root + 'assets/video/' + (mobile ? 'hero-poster-movil.webp' : 'hero-poster.webp');
    var size = function () {
      var w = box.clientWidth, h = box.clientHeight, r = (v.videoWidth / v.videoHeight) || (mobile ? 9 / 16 : 16 / 9);
      if (w / h > r) { v.style.width = w + 'px'; v.style.height = Math.ceil(w / r) + 'px'; } else { v.style.height = h + 'px'; v.style.width = Math.ceil(h * r) + 'px'; }
    };
    v.addEventListener('loadedmetadata', size); W.addEventListener('resize', size); size();
    bgList.push({ v: v, src: root + 'assets/video/' + (mobile ? 'hero-movil.mp4' : 'hero-1280.mp4') });
  });
  function bgVideos() {
    var c = navigator.connection;
    if (reduce || (c && (c.saveData || /2g/.test(c.effectiveType || '')))) return;
    bgList.forEach(function (o) {
      o.v.preload = 'auto'; o.v.autoplay = true; o.v.src = o.src;
      var p = o.v.play(); if (p && p.catch) p.catch(function () { });
    });
  }

  /* ---------- vídeos de YouTube del widget de vídeo ---------- */
  function youtube() {
    $$('[data-yt]').forEach(function (w) {
      var box = w.querySelector('.elementor-video'); if (!box) return;
      var s = settings(w), id = w.getAttribute('data-yt');
      var q = ['rel=0', 'playsinline=1', 'modestbranding=1'];
      if (s.autoplay === 'yes') q.push('autoplay=1');
      if (s.mute === 'yes' || s.autoplay === 'yes') q.push('mute=1');
      if (s.loop === 'yes') q.push('loop=1', 'playlist=' + id);
      q.push('controls=' + (s.controls === 'yes' ? 1 : 0));
      var f = d.createElement('iframe');
      f.className = 'elementor-video';
      f.src = 'https://www.youtube-nocookie.com/embed/' + id + '?' + q.join('&');
      f.title = 'Vídeo de Only University'; f.setAttribute('frameborder', '0');
      f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen'; f.allowFullscreen = true;
      box.parentNode.replaceChild(f, box);
    });
  }

  /* ---------- carruseles de imágenes (Swiper, como Elementor) ---------- */
  function carousels() {
    if (!W.Swiper) return;
    $$('.elementor-widget-image-carousel').forEach(function (w) {
      var el = w.querySelector('.swiper'); if (!el || el.swiper) return;
      w.classList.add('e-widget-swiper');
      var s = settings(w);
      var show = +s.slides_to_show || 3, single = show === 1;
      var sp = function (k) { var v = s[k]; return v && has(v.size) ? +v.size : undefined; };
      var o = {
        slidesPerView: +s.slides_to_show_mobile || 1, slidesPerGroup: +s.slides_to_scroll_mobile || 1,
        loop: s.infinite === 'yes', speed: +s.speed || 500, breakpoints: {}
      };
      var space = sp('image_spacing_custom');
      if (s.image_spacing === 'custom' || has(space)) o.spaceBetween = sp('image_spacing_custom_mobile') !== undefined ? sp('image_spacing_custom_mobile') : (space || 0);
      o.breakpoints[768] = { slidesPerView: +s.slides_to_show_tablet || (single ? 1 : 2), slidesPerGroup: +s.slides_to_scroll_tablet || 1 };
      o.breakpoints[1025] = { slidesPerView: show, slidesPerGroup: +s.slides_to_scroll || 1 };
      if (has(space)) { o.breakpoints[768].spaceBetween = sp('image_spacing_custom_tablet') !== undefined ? sp('image_spacing_custom_tablet') : space; o.breakpoints[1025].spaceBetween = space; }
      if (single) { o.effect = s.effect || 'slide'; if (o.effect === 'fade') o.fadeEffect = { crossFade: true }; }
      if (s.autoplay === 'yes') o.autoplay = { delay: +s.autoplay_speed || 5000, disableOnInteraction: s.pause_on_interaction === 'yes' };
      var nav = s.navigation || 'both';
      if (nav === 'arrows' || nav === 'both') o.navigation = { prevEl: w.querySelector('.elementor-swiper-button-prev'), nextEl: w.querySelector('.elementor-swiper-button-next') };
      if (nav === 'dots' || nav === 'both') o.pagination = { el: w.querySelector('.swiper-pagination'), type: s.pagination || 'bullets', clickable: true };
      var sw = new W.Swiper(el, o);
      if (s.autoplay === 'yes' && s.pause_on_hover === 'yes') {
        el.addEventListener('mouseenter', function () { sw.autoplay.stop(); });
        el.addEventListener('mouseleave', function () { sw.autoplay.start(); });
      }
    });
  }

  /* ---------- reseñas de Google (Trustindex) ---------- */
  $$('.ti-widget[data-layout-category="slider"]').forEach(function (w) {
    var cont = w.querySelector('.ti-widget-container'), wrap = w.querySelector('.ti-reviews-container-wrapper');
    if (!cont || !wrap) return;
    var items = $$('.ti-review-item', wrap), target = +(w.getAttribute('data-review-target-width') || 300), cols = 1, pos = 0, timer;
    var ctr = w.querySelector('.ti-controls');
    var setCols = function () {
      cols = Math.max(1, Math.min(items.length, Math.floor(cont.clientWidth / target) || 1));
      cont.className = cont.className.replace(/\bti-col-\d+\b/g, '').trim() + ' ti-col-' + cols;
      if (ctr) ctr.style.display = items.length > cols ? 'block' : 'none';
      go(pos, true);
    };
    var go = function (i, instant) {
      var max = Math.max(0, items.length - cols);
      pos = i > max ? 0 : (i < 0 ? max : i);
      var x = items[pos] ? items[pos].offsetLeft - items[0].offsetLeft : 0;
      wrap.scrollTo({ left: x, behavior: instant || reduce ? 'auto' : 'smooth' });
    };
    var auto = function () {
      clearInterval(timer);
      var t = +(w.getAttribute('data-pager-autoplay-timeout') || 0);
      if (t) timer = setInterval(function () { go(pos + 1); }, t * 1000);
    };
    $$('.ti-next', w).forEach(function (b) { b.addEventListener('click', function () { go(pos + 1); auto(); }); });
    $$('.ti-prev', w).forEach(function (b) { b.addEventListener('click', function () { go(pos - 1); auto(); }); });
    w.addEventListener('mouseenter', function () { clearInterval(timer); });
    w.addEventListener('mouseleave', auto);
    var x0 = null;
    wrap.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    wrap.addEventListener('touchend', function (e) { if (x0 === null) return; var dx = e.changedTouches[0].clientX - x0; if (Math.abs(dx) > 40) { go(pos + (dx < 0 ? 1 : -1)); auto(); } x0 = null; });
    // "Leer más"
    $$('.ti-read-more', w).forEach(function (rm) {
      var c = rm.parentNode.querySelector(rm.getAttribute('data-container') || '.ti-review-content');
      if (!c) return;
      var sp = d.createElement('span'); sp.setAttribute('role', 'button'); sp.tabIndex = 0;
      sp.textContent = rm.getAttribute('data-open-text') || 'Leer más';
      rm.appendChild(sp);
      var h0 = null;
      sp.addEventListener('click', function () {
        var open = c.classList.toggle('ou-ti-open');
        if (open) { h0 = c.style.height; c.style.height = 'auto'; c.style.webkitLineClamp = 'unset'; c.style.display = 'block'; }
        else { c.style.height = h0 || ''; c.style.webkitLineClamp = ''; c.style.display = ''; }
        sp.textContent = open ? (rm.getAttribute('data-collapse-text') || 'Ocultar') : (rm.getAttribute('data-open-text') || 'Leer más');
      });
      var check = function () { rm.style.visibility = (c.classList.contains('ou-ti-open') || c.scrollHeight > c.clientHeight + 2) ? '' : 'hidden'; };
      check(); W.addEventListener('resize', check);
    });
    setCols(); auto();
    var t; W.addEventListener('resize', function () { clearTimeout(t); t = setTimeout(setCols, 150); });
  });

  /* ---------- formulario de contacto (Elementor Pro) ---------- */
  $$('form.elementor-form').forEach(function (f) {
    f.setAttribute('novalidate', '');
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      $$('.elementor-message', f).forEach(function (m) { m.remove(); });
      $$('.elementor-error', f).forEach(function (g) { g.classList.remove('elementor-error'); });
      var bad = $$('[required]', f).filter(function (i) { return !i.checkValidity(); });
      if (bad.length) {
        bad.forEach(function (i) { var g = i.closest('.elementor-field-group'); if (g) g.classList.add('elementor-error'); });
        bad[0].reportValidity(); bad[0].focus(); return;
      }
      var lines = [];
      $$('.elementor-field-group', f).forEach(function (g) {
        var lab = g.querySelector('.elementor-field-label'), name = lab ? lab.textContent.trim() : '';
        var vals = $$('input, select, textarea', g).filter(function (i) {
          return i.type !== 'hidden' && i.type !== 'submit' && ((i.type !== 'checkbox' && i.type !== 'radio') || i.checked);
        }).map(function (i) { return i.type === 'checkbox' && !lab ? 'Sí' : (i.value || '').trim(); }).filter(Boolean);
        if (vals.length && name) lines.push(name + ': ' + vals.join(', '));
      });
      var endpoint = f.getAttribute('data-endpoint') || W.OU_FORM_ENDPOINT;
      var ok = function () {
        var m = d.createElement('div'); m.className = 'elementor-message elementor-message-success'; m.setAttribute('role', 'alert');
        m.textContent = 'El formulario se ha enviado correctamente.';
        f.appendChild(m);
        setTimeout(function () { location.href = root + 'gracias-formulario/'; }, 900);
      };
      if (endpoint) {
        fetch(endpoint, { method: 'POST', body: new FormData(f), headers: { Accept: 'application/json' } }).then(function (r) { if (r.ok) ok(); else throw 0; })
          .catch(function () { var m = d.createElement('div'); m.className = 'elementor-message elementor-message-danger'; m.textContent = 'Ha ocurrido un error. Inténtalo de nuevo o escríbenos por WhatsApp.'; f.appendChild(m); });
      } else {
        W.open('https://wa.me/' + d.body.getAttribute('data-wa') + '?text=' + encodeURIComponent('Solicitud de presupuesto (web)\n' + lines.join('\n')), '_blank', 'noopener');
        ok();
      }
    });
  });

  /* ---------- código propio de la web actual (copiado tal cual de onlyuniversity.es) ---------- */
  // Arreglos de accesibilidad de enlaces
  (function () {
    $$('a[aria-labe]').forEach(function (a) { a.removeAttribute('aria-labe'); a.setAttribute('aria-label', a.href.indexOf('whatsapp.com') > -1 ? 'Contactar por WhatsApp' : 'Abrir enlace'); });
    $$('a[aria-labelcontacto]').forEach(function (a) { a.removeAttribute('aria-labelcontacto'); a.setAttribute('aria-label', 'Contacto'); });
    $$('a[href*="whatsapp.com"], a[href*="wa.me"]').forEach(function (a) { if (!a.hasAttribute('aria-label')) a.setAttribute('aria-label', 'Contactar por WhatsApp'); });
    $$('a.elementor-icon[href*="off_canvas"]').forEach(function (a) {
      var upd = function () { var o = a.getAttribute('aria-expanded') === 'true'; var n = o ? 'Cerrar menú de navegación' : 'Abrir menú de navegación'; a.setAttribute('aria-label', n); a.setAttribute('title', n); };
      upd(); new MutationObserver(upd).observe(a, { attributes: true, attributeFilter: ['aria-expanded'] });
    });
  })();

  // Cabecera azul al bajar
  (function () {
    var h = d.querySelector('.ou-header-scroll'); if (!h) return;
    var f = function () { h.classList.toggle('ou-header-azul', W.scrollY > 40); };
    f(); W.addEventListener('scroll', f, { passive: true });
  })();

  // Carrusel de fotos propio (.ou-gallery-code / .ou-acf-carousel)
  function marquee(g, pre, defSpeed, byWindow) {
    if (g.dataset.ouReady === 'true') return;
    var vp = g.querySelector('.' + pre + '__viewport'), tr = g.querySelector('.' + pre + '__track'), grp = g.querySelector('.' + pre + '__group');
    var prev = g.querySelector('.' + pre + '__arrow--prev'), next = g.querySelector('.' + pre + '__arrow--next');
    if (!vp || !tr || !grp || !prev || !next) return;
    var cards = $$('.' + pre + '__card', grp); if (!cards.length) return;
    g.dataset.ouReady = 'true';
    var a = grp.cloneNode(true), b = grp.cloneNode(true);
    [a, b].forEach(function (x) { x.setAttribute('aria-hidden', 'true'); $$('img', x).forEach(function (i) { i.loading = 'lazy'; i.alt = ''; }); });
    tr.insertBefore(a, grp); tr.appendChild(b);
    var pos = 0, gw = 0, cw = 0, gap = 16, hover = false, anim = false, t0 = performance.now();
    var speed = Number(g.dataset.speed) || defSpeed, dur = 480;
    var apply = function () { tr.style.transform = 'translate3d(' + pos + 'px,0,0)'; };
    var measure = function () {
      var vw = vp.getBoundingClientRect().width; if (vw < 50) { setTimeout(measure, 250); return; }
      var ref = byWindow ? W.innerWidth : vw, n = 4;
      if (ref <= 767) { n = 1; gap = 10; } else if (ref <= 1024) { n = 2; gap = 12; } else { n = 4; gap = 16; }
      cw = (vw - gap * (n - 1)) / n;
      g.style.setProperty(byWindow ? '--ou-acf-gap' : '--ou-gallery-gap', gap + 'px');
      $$('.' + pre + '__card', g).forEach(function (c) { c.style.width = cw + 'px'; c.style.flexBasis = cw + 'px'; });
      gw = byWindow ? cards.length * (cw + gap) : grp.getBoundingClientRect().width;
      pos = -gw; apply();
    };
    var norm = function () { if (!gw) return; while (pos <= -(gw * 2)) pos += gw; while (pos >= 0) pos -= gw; };
    var tick = function (t) {
      var dt = Math.min((t - t0) / 1000, 0.05); t0 = t;
      if (!hover && !anim && !d.hidden && !reduce) { pos -= speed * dt; norm(); apply(); }
      requestAnimationFrame(tick);
    };
    g.addEventListener('mouseenter', function () { hover = true; });
    g.addEventListener('mouseleave', function () { hover = false; t0 = performance.now(); });
    var move = function (dir) {
      if (anim || !gw) return; anim = true;
      if (!byWindow) {
        if (dir > 0 && pos > -(cw + gap)) { pos -= gw; apply(); }
        if (dir < 0 && pos < -(gw * 2) + cw + gap) { pos += gw; apply(); }
      }
      var p0 = pos, p1 = p0 + dir * (cw + gap), s0 = performance.now();
      var step = function (t) {
        var k = Math.min((t - s0) / dur, 1), e = 1 - Math.pow(1 - k, 3);
        pos = p0 + (p1 - p0) * e; apply();
        if (k < 1) requestAnimationFrame(step); else { pos = p1; norm(); apply(); anim = false; t0 = performance.now(); }
      };
      requestAnimationFrame(step);
    };
    prev.addEventListener('click', function () { move(1); });
    next.addEventListener('click', function () { move(-1); });
    var rt; W.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(measure, 150); });
    d.addEventListener('visibilitychange', function () { t0 = performance.now(); });
    measure(); requestAnimationFrame(tick);
  }
  $$('.ou-gallery-code').forEach(function (g) { marquee(g, 'ou-gallery-code', 35, false); });
  W.addEventListener('load', function () { $$('.ou-acf-carousel').forEach(function (g) { marquee(g, 'ou-acf-carousel', 32, true); }); });
  $$('.ou-acf-carousel').forEach(function (g) { marquee(g, 'ou-acf-carousel', 32, true); });

  // Preguntas frecuentes de la portada
  $$('.ou-faq-only').forEach(function (wr) {
    var items = $$('.ou-faq-item', wr);
    items.forEach(function (it) {
      var b = it.querySelector('.ou-faq-question'), an = it.querySelector('.ou-faq-answer');
      if (!b || !an) return;
      b.addEventListener('click', function () {
        var open = b.getAttribute('aria-expanded') === 'true';
        items.forEach(function (o) {
          var ob = o.querySelector('.ou-faq-question'), oa = o.querySelector('.ou-faq-answer');
          if (!ob || !oa) return; o.classList.remove('is-open'); ob.setAttribute('aria-expanded', 'false'); oa.hidden = true;
        });
        if (!open) { it.classList.add('is-open'); b.setAttribute('aria-expanded', 'true'); an.hidden = false; }
      });
    });
  });

  // En Tenerife se oculta el carrusel (igual que en la web actual)
  if (/\/top-destino\/viaje-fin-carrera-tenerife\/?$/.test(location.pathname.replace(/index\.html$/, ''))) {
    $$('.ou-ocultar-en-tenerife').forEach(function (c) { c.classList.add('ou-contenedor-oculto'); });
  }

  // Historia (Conócenos)
  (function(){const section=document.querySelector('#ouStory');if(!section)return;const panels=section.querySelectorAll('.ou-story-panel');const years=section.querySelectorAll('.ou-story-year');const steps=section.querySelectorAll('.ou-story-step');const arrow=section.querySelector('.ou-story-arrow');const progress=section.querySelector('.ou-story-progress');const nav=section.querySelector('.ou-story-nav');let currentIndex=0;function activate(index){index=parseInt(index);if(index<0){index=0}
if(index>=panels.length){index=panels.length-1}
currentIndex=index;panels.forEach((panel,i)=>{panel.classList.toggle('active',i===index)});years.forEach((year,i)=>{year.classList.toggle('active',i===index)});updateArrow(index)}
function updateArrow(index){if(window.innerWidth<=700){return}
const activeYear=years[index];if(!activeYear||!nav||!arrow||!progress){return}
const navRect=nav.getBoundingClientRect();const yearRect=activeYear.getBoundingClientRect();const center=yearRect.top-navRect.top+yearRect.height/2;arrow.style.top=center+'px';const maxHeight=nav.clientHeight-30;const progressHeight=Math.max(0,Math.min(center-15,maxHeight));progress.style.height=progressHeight+'px'}
const observer=new IntersectionObserver(entries=>{entries.forEach(entry=>{if(entry.isIntersecting){activate(entry.target.dataset.index)}})},{root:null,rootMargin:'-43% 0px -43% 0px',threshold:0});steps.forEach(step=>{observer.observe(step)});years.forEach(year=>{year.addEventListener('click',function(){const index=parseInt(this.dataset.index);const step=steps[index];if(step){step.scrollIntoView({behavior:'smooth',block:'center'})}})});window.addEventListener('resize',function(){updateArrow(currentIndex)});updateArrow(0)})();

  // Carrusel "marquee" infinito (sobre Swiper)
  function marqueeSwiper() {
    $$('.ou-marquee-infinito').forEach(function (w) {
      if (w.dataset.ouReady === 'true') return;
      var el = w.querySelector('.swiper'), sw = el && el.swiper; if (!sw) return;
      w.dataset.ouReady = 'true';
      var M = 7000, F = 500, wrapper = sw.wrapperEl, hover = false, arrow = false;
      var stop = function () { if (sw.autoplay) sw.autoplay.stop(); var p = sw.getTranslate(); sw.setTransition(0); sw.setTranslate(p); };
      var start = function () {
        if (hover || arrow) return;
        sw.params.speed = M; sw.params.autoplay = Object.assign({}, sw.params.autoplay || {}, { delay: 0, disableOnInteraction: false, pauseOnMouseEnter: false, stopOnLastSlide: false, waitForTransition: true });
        wrapper.style.transitionTimingFunction = 'linear'; if (sw.autoplay) sw.autoplay.start();
      };
      w.addEventListener('mouseenter', function () { hover = true; stop(); });
      w.addEventListener('mouseleave', function () { hover = false; if (!arrow) start(); });
      var prep = function () {
        arrow = true; stop(); sw.params.speed = F; wrapper.style.transitionTimingFunction = 'cubic-bezier(0.25, 0.46, 0.45, 0.94)';
        setTimeout(function () { arrow = false; sw.params.speed = M; wrapper.style.transitionTimingFunction = 'linear'; if (!hover) start(); }, F + 120);
      };
      $$('.elementor-swiper-button-next, .swiper-button-next, .elementor-swiper-button-prev, .swiper-button-prev', w).forEach(function (b) { b.addEventListener('pointerdown', prep, true); });
      stop(); sw.update(); setTimeout(start, 300);
    });
  }

  /* ---------- lo que espera a que la página termine de cargar ---------- */
  function late() { carousels(); marqueeSwiper(); bgVideos(); setTimeout(youtube, 1500); }
  if (d.readyState === 'complete') late(); else W.addEventListener('load', late);
})();
