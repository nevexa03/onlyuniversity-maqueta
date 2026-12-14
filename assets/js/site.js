/* Only University · maqueta 2026 · interacciones (sin librerías) */
(function () {
  'use strict';
  var $ = function (s, c) { return (c || document).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };
  var WA = document.documentElement.getAttribute('data-wa') || '34691395742';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---- cabecera: fondo al hacer scroll ---- */
  var hdr = $('.hdr');
  if (hdr && !hdr.classList.contains('hdr--solid')) {
    var onScroll = function () { hdr.classList.toggle('is-scrolled', window.scrollY > 40); };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  /* ---- submenús de escritorio (clic y teclado) ---- */
  $$('.nav [aria-haspopup]').forEach(function (b) {
    var li = b.parentNode;
    b.addEventListener('click', function () {
      var open = !li.classList.contains('open');
      $$('.nav li.open').forEach(function (o) { o.classList.remove('open'); o.firstElementChild.setAttribute('aria-expanded', 'false'); });
      li.classList.toggle('open', open);
      b.setAttribute('aria-expanded', String(open));
    });
  });
  document.addEventListener('click', function (e) {
    if (!e.target.closest('.nav')) $$('.nav li.open').forEach(function (o) { o.classList.remove('open'); o.firstElementChild.setAttribute('aria-expanded', 'false'); });
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      $$('.nav li.open').forEach(function (o) { o.classList.remove('open'); });
      closeMenu();
    }
  });

  /* ---- menú móvil ---- */
  var mnav = $('#mnav'), burger = $('.burger');
  function closeMenu() {
    if (!mnav || !mnav.classList.contains('open')) return;
    mnav.classList.remove('open'); document.body.classList.remove('noscroll');
    burger.setAttribute('aria-expanded', 'false'); burger.focus();
  }
  if (burger && mnav) {
    burger.addEventListener('click', function () {
      mnav.classList.add('open'); document.body.classList.add('noscroll');
      burger.setAttribute('aria-expanded', 'true');
      setTimeout(function () { $('.mnav__close').focus(); }, 50);
    });
    $('.mnav__close').addEventListener('click', closeMenu);
    $$('a', mnav).forEach(function (a) { a.addEventListener('click', closeMenu); });
  }

  /* ---- vídeo de portada: se carga después de la página y no con ahorro de datos ---- */
  var hv = $('.hero video');
  if (hv) {
    var conn = navigator.connection || {};
    var slow = conn.saveData || /(^|-)2g/.test(conn.effectiveType || '');
    if (!reduce && !slow) {
      var start = function () {
        var mobile = window.matchMedia('(max-width: 700px)').matches;
        hv.src = hv.getAttribute(mobile ? 'data-src-mobile' : 'data-src');
        hv.addEventListener('playing', function () { hv.classList.add('ready'); }, { once: true });
        var p = hv.play(); if (p && p.catch) p.catch(function () {});
      };
      if (document.readyState === 'complete') setTimeout(start, 300);
      else window.addEventListener('load', function () { setTimeout(start, 300); });
    }
  }

  /* ---- filtros de destinos ---- */
  $$('[data-filter-group]').forEach(function (group) {
    var target = $(group.getAttribute('data-filter-group'));
    $$('.chip', group).forEach(function (chip) {
      chip.addEventListener('click', function () {
        var f = chip.getAttribute('data-filter');
        $$('.chip', group).forEach(function (c) { c.setAttribute('aria-pressed', String(c === chip)); });
        $$('[data-region]', target).forEach(function (card) {
          card.hidden = !(f === 'todos' || (' ' + card.getAttribute('data-region') + ' ').indexOf(' ' + f + ' ') > -1);
        });
      });
    });
  });

  /* ---- carruseles ---- */
  $$('.rail').forEach(function (rail) {
    var track = $('.rail__track', rail);
    $$('.rail__btn', rail).forEach(function (b) {
      b.addEventListener('click', function () {
        var dir = b.classList.contains('rail__btn--prev') ? -1 : 1;
        track.scrollBy({ left: dir * track.clientWidth * 0.8, behavior: reduce ? 'auto' : 'smooth' });
      });
    });
  });

  /* ---- reseñas: leer más ---- */
  $$('.review').forEach(function (r) {
    var t = $('.review__text', r), b = $('.review__more', r);
    if (!b) return;
    requestAnimationFrame(function () { if (t.scrollHeight <= t.clientHeight + 4) b.hidden = true; });
    b.addEventListener('click', function () {
      var open = r.classList.toggle('open');
      b.textContent = open ? 'Leer menos' : 'Leer más';
      b.setAttribute('aria-expanded', String(open));
    });
  });

  /* ---- calculadora de plazos ---- */
  var calc = $('#calc');
  if (calc) {
    var sel = $('#calc-dest', calc), months = $('#calc-meses', calc), people = $('#calc-personas', calc);
    var outM = $('#calc-mes', calc), outN = $('#calc-n', calc), outP = $('#calc-precio', calc), wa = $('#calc-wa', calc);
    var mv = $('#calc-meses-v', calc), pv = $('#calc-personas-v', calc);
    var fmt = function (n) { return n.toLocaleString('es-ES', { maximumFractionDigits: 0 }); };
    var upd = function () {
      var opt = sel.options[sel.selectedIndex];
      var price = +opt.value, n = +months.value, pp = +people.value;
      var cuota = Math.ceil(price / n);
      outM.textContent = fmt(cuota) + ' €';
      outN.textContent = n;
      outP.textContent = fmt(price) + ' €';
      mv.textContent = n + (n === 1 ? ' mes' : ' meses');
      pv.textContent = pp + (pp === 1 ? ' persona' : ' personas');
      var msg = '¡Hola Only University! Me interesa ' + opt.text.replace(/ ·.*/, '') + ' para un grupo de ' + pp + ' personas y pagarlo en unos ' + n + ' plazos. ¿Me pasáis presupuesto?';
      wa.href = 'https://wa.me/' + WA + '?text=' + encodeURIComponent(msg);
    };
    [sel, months, people].forEach(function (el) { el.addEventListener('input', upd); });
    upd();
  }

  /* ---- excursiones (pestañas) ---- */
  $$('.exc').forEach(function (box) {
    var tabs = $$('[role=tab]', box);
    var select = function (tab, focus) {
      tabs.forEach(function (t) {
        var on = t === tab;
        t.setAttribute('aria-selected', String(on)); t.tabIndex = on ? 0 : -1;
        $('#' + t.getAttribute('aria-controls')).hidden = !on;
        var img = $('#' + t.getAttribute('aria-controls') + '-img'); if (img) img.hidden = !on;
      });
      if (focus) tab.focus();
    };
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { select(t); });
      t.addEventListener('keydown', function (e) {
        var k = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
        if (k) { e.preventDefault(); select(tabs[(i + k + tabs.length) % tabs.length], true); }
      });
    });
  });

  /* ---- línea de tiempo (Conócenos) ---- */
  $$('.tl').forEach(function (tl) {
    var tabs = $$('[role=tab]', tl);
    var cur = tabs.findIndex(function (t) { return t.getAttribute('aria-selected') === 'true'; });
    var select = function (i, focus) {
      cur = (i + tabs.length) % tabs.length;
      tabs.forEach(function (t, j) {
        t.setAttribute('aria-selected', String(j === cur)); t.tabIndex = j === cur ? 0 : -1;
        $('#' + t.getAttribute('aria-controls')).hidden = j !== cur;
      });
      tabs[cur].scrollIntoView({ block: 'nearest', inline: 'center', behavior: reduce ? 'auto' : 'smooth' });
      if (focus) tabs[cur].focus();
    };
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { select(i); });
      t.addEventListener('keydown', function (e) {
        var k = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
        if (k) { e.preventDefault(); select(i + k, true); }
      });
    });
    $$('[data-tl]', tl).forEach(function (b) {
      b.addEventListener('click', function () { select(cur + (+b.getAttribute('data-tl'))); });
    });
  });

  /* ---- galería con visor ---- */
  var lb = $('#lb');
  $$('.gal').forEach(function (gal) {
    var items = $$('button', gal), idx = 0;
    var more = gal.nextElementSibling && gal.nextElementSibling.classList.contains('gal-more') ? $('button', gal.nextElementSibling) : null;
    if (more) more.addEventListener('click', function () {
      var all = gal.classList.toggle('all');
      more.textContent = all ? 'Ver menos fotos' : 'Ver todas las fotos (' + items.length + ')';
    });
    if (!lb || !lb.showModal) return;
    var img = $('img', lb), count = $('.lb__count', lb);
    var show = function (i) {
      idx = (i + items.length) % items.length;
      var b = items[idx];
      img.src = b.getAttribute('data-full'); img.alt = $('img', b).alt;
      count.textContent = (idx + 1) + ' / ' + items.length;
    };
    items.forEach(function (b, i) {
      b.addEventListener('click', function () { lb.dataset.owner = gal.id; show(i); lb.showModal(); });
    });
    gal._show = function (d) { show(idx + d); };
  });
  if (lb && lb.showModal) {
    var cur = function () { return document.getElementById(lb.dataset.owner); };
    $('.lb__close', lb).addEventListener('click', function () { lb.close(); });
    $('.lb__prev', lb).addEventListener('click', function () { cur()._show(-1); });
    $('.lb__next', lb).addEventListener('click', function () { cur()._show(1); });
    lb.addEventListener('click', function (e) { if (e.target.classList.contains('lb__in')) lb.close(); });
    lb.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowRight') cur()._show(1);
      if (e.key === 'ArrowLeft') cur()._show(-1);
    });
    var sx = 0;
    lb.addEventListener('touchstart', function (e) { sx = e.touches[0].clientX; }, { passive: true });
    lb.addEventListener('touchend', function (e) {
      var dx = e.changedTouches[0].clientX - sx;
      if (Math.abs(dx) > 50) cur()._show(dx < 0 ? 1 : -1);
    });
  }

  /* ---- formulario de presupuesto ---- */
  var form = $('#presupuesto');
  if (form) {
    var params = new URLSearchParams(location.search);
    var d = params.get('destino');
    if (d && form.destino) {
      $$('option', form.destino).forEach(function (o) { if (o.getAttribute('data-slug') === d) o.selected = true; });
    }
    if (params.get('open') === 'si') { var r = $('input[name=open][value="Sí"]', form); if (r) r.checked = true; }

    var showErr = function (el, msg) {
      var f = el.closest('.field') || el.closest('.check');
      if (!f) return;
      f.classList.toggle('invalid', !!msg);
      var e = $('.err', f); if (e) e.textContent = msg || '';
    };
    var validate = function () {
      var ok = true, first = null;
      $$('[required]', form).forEach(function (el) {
        var msg = '';
        if (el.type === 'checkbox' && !el.checked) msg = 'Tienes que aceptar para poder enviarlo.';
        else if (el.type !== 'checkbox' && !el.value.trim()) msg = 'Este campo es obligatorio.';
        else if (el.type === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(el.value)) msg = 'Revisa el email.';
        else if (el.type === 'tel' && el.value.replace(/\D/g, '').length < 9) msg = 'Revisa el móvil (9 cifras).';
        showErr(el, msg);
        if (msg) { ok = false; first = first || el; }
      });
      if (first) first.focus();
      return ok;
    };
    $$('input,select,textarea', form).forEach(function (el) {
      el.addEventListener('blur', function () { if (el.closest('.invalid')) validate(); });
    });
    var summary = function () {
      var fd = new FormData(form), out = ['¡Hola Only University! Quiero pedir presupuesto:'];
      [['nombre', 'Nombre'], ['apellidos', 'Apellidos'], ['email', 'Email'], ['movil', 'Móvil'], ['universidad', 'Universidad'], ['carrera', 'Carrera'],
       ['destino', 'Destino'], ['fecha', 'Fecha aproximada'], ['viajeros', 'Nº de viajeros'], ['open', '¿Unirnos a otros grupos?'], ['comentarios', 'Comentarios'], ['origen', 'Cómo nos has conocido']]
        .forEach(function (p) { var v = (fd.get(p[0]) || '').toString().trim(); if (v) out.push('• ' + p[1] + ': ' + v); });
      return out.join('\n');
    };
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!validate()) return;
      var endpoint = form.getAttribute('data-endpoint');
      var btn = $('[type=submit]', form); btn.disabled = true; btn.textContent = 'Enviando…';
      var done = function () { location.href = form.getAttribute('data-thanks'); };
      if (endpoint) {
        fetch(endpoint, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } })
          .then(function (r) { if (!r.ok) throw new Error(); done(); })
          .catch(function () { btn.disabled = false; btn.textContent = 'Enviar solicitud'; alert('No se ha podido enviar. Escríbenos por WhatsApp al 691 395 742.'); });
      } else {
        /* Maqueta sin servidor: la solicitud se envía por WhatsApp ya rellenada */
        window.open('https://wa.me/' + WA + '?text=' + encodeURIComponent(summary()), '_blank', 'noopener');
        done();
      }
    });
    var waBtn = $('#form-wa');
    if (waBtn) waBtn.addEventListener('click', function () {
      waBtn.href = 'https://wa.me/' + WA + '?text=' + encodeURIComponent(summary());
    });
  }

  /* ---- aparición suave al hacer scroll ---- */
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { rootMargin: '0px 0px -8% 0px' });
    $$('.reveal').forEach(function (el) { io.observe(el); });
  } else {
    $$('.reveal').forEach(function (el) { el.classList.add('in'); });
  }
})();
