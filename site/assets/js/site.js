/* Coolmax Wholesale: language choice, geo banner, product gallery, sizing calculator, inquiry form. No dependencies. */
(function () {
  var body = document.body;
  var lang = body.getAttribute('data-lang');
  var WA = body.getAttribute('data-wa');
  var store = {
    get: function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  };

  // Google Sheets tracker (google-apps-script/Code.gs). Off when data-sheet is empty.
  // City/country come from ipwho.is, looked up once per browser session; no IP address is stored.
  // Visit any page with ?notrack=1 once to stop counting your own visits on that browser (?notrack=0 undoes it).
  var SHEET = body.getAttribute('data-sheet');
  var sess = {
    get: function (k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } },
    set: function (k, v) { try { sessionStorage.setItem(k, v); } catch (e) {} }
  };
  var nt = new URLSearchParams(location.search).get('notrack');
  if (nt === '1') store.set('cm_notrack', '1');
  if (nt === '0') { try { localStorage.removeItem('cm_notrack'); } catch (e) {} }
  var vid = store.get('cm_vid'), returning = !!vid;
  if (!vid) { vid = Math.random().toString(36).slice(2, 10) + Date.now().toString(36); store.set('cm_vid', vid); }
  var geo = null;
  function getGeo() {
    if (geo) return geo;
    var cached = sess.get('cm_geo');
    if (cached) { try { return (geo = Promise.resolve(JSON.parse(cached))); } catch (e) {} }
    geo = fetch('https://ipwho.is/?fields=success,city,region,country')
      .then(function (r) { return r.json(); })
      .then(function (j) {
        var g = j && j.success ? { city: j.city || '', region: j.region || '', country: j.country || '' } : {};
        sess.set('cm_geo', JSON.stringify(g));
        return g;
      })
      .catch(function () {
        var tz = ''; try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone; } catch (e) {}
        return { city: '', region: tz ? 'Time zone ' + tz : '', country: '' };
      });
    return geo;
  }
  function sendSheet(payload) {
    payload.vid = vid;
    payload.page = location.pathname + location.search;
    // text/plain + no-cors: a "simple" request, so the browser sends it straight to Apps Script without a CORS check.
    return fetch(SHEET, { method: 'POST', mode: 'no-cors', keepalive: true, body: JSON.stringify(payload) });
  }
  var bot = /bot|crawl|spider|slurp|lighthouse|headless|preview/i.test(navigator.userAgent) || navigator.webdriver;
  if (SHEET && !bot && store.get('cm_notrack') !== '1') {
    getGeo().then(function (g) {
      var ref = document.referrer && document.referrer.indexOf(location.origin) !== 0 ? document.referrer : '';
      sendSheet({
        type: 'visit', visitor: g, title: document.title, referrer: ref, returning: returning,
        lang: lang + ' (' + (navigator.language || '') + ')',
        device: /Mobi|Android|iPhone|iPad/i.test(navigator.userAgent) ? 'Phone / tablet' : 'Computer',
        screen: screen.width + 'x' + screen.height
      }).catch(function () {});
    });
  }

  // Remember an explicit language choice so auto-detection never overrides it.
  document.querySelectorAll('[data-setlang]').forEach(function (a) {
    a.addEventListener('click', function () { store.set('cm_lang', a.getAttribute('data-setlang')); });
  });

  // Arabic page reached by auto-detection: offer English once (useful for English-speaking expats in the Gulf).
  var banner = document.getElementById('geo-banner');
  if (banner && lang === 'ar' && !store.get('cm_lang') && !store.get('cm_banner')) {
    banner.hidden = false;
    banner.querySelector('.geo-x').addEventListener('click', function () { banner.hidden = true; store.set('cm_banner', '1'); });
  }

  // Header turns solid once the page scrolls past the dark hero
  var header = document.querySelector('.site-header');
  function onScroll() { header.classList.toggle('scrolled', window.scrollY > 40); }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  // Range list: hovering or focusing an item previews its picture and description
  var svcImg = document.querySelector('.svc-media img');
  var svcCap = document.querySelector('.svc-media figcaption');
  document.querySelectorAll('.svc-list a').forEach(function (a, i) {
    if (i === 0) a.classList.add('on');
    function show() {
      if (svcImg.getAttribute('src') !== a.getAttribute('data-img')) { svcImg.src = a.getAttribute('data-img'); svcImg.alt = a.querySelector('.svc-t').textContent; }
      svcCap.textContent = a.getAttribute('data-desc');
      document.querySelectorAll('.svc-list a').forEach(function (x) { x.classList.toggle('on', x === a); });
    }
    a.addEventListener('mouseenter', show);
    a.addEventListener('focus', show);
  });

  // Product gallery thumbnails
  var main = document.querySelector('.pmain img');
  document.querySelectorAll('.thumbs button').forEach(function (b, i) {
    if (i === 0) b.setAttribute('aria-pressed', 'true');
    b.addEventListener('click', function () {
      main.src = b.getAttribute('data-src');
      main.removeAttribute('srcset');
      main.classList.toggle('cut', b.querySelector('img').classList.contains('cut'));
      document.querySelectorAll('.thumbs button').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
    });
  });

  // Sizing calculator: units = area × height × air changes per hour ÷ airflow
  document.querySelectorAll('.calc').forEach(function (calc) {
    var models = JSON.parse(calc.getAttribute('data-models'));
    var units = calc.querySelector('[data-units]').getAttribute('data-units');
    var nf = new Intl.NumberFormat('en-US');
    function run() {
      var area = parseFloat(calc.querySelector('[name=area]').value) || 0;
      var h = parseFloat(calc.querySelector('[name=height]').value) || 0;
      var achSel = calc.querySelector('[name=ach]');
      var need = Math.round(area * h * parseFloat(achSel.value));
      calc.querySelector('[data-out=need]').textContent = nf.format(need) + ' m³/h';
      var rows = models.map(function (m) {
        var n = need > 0 ? Math.max(1, Math.ceil(need / m.airflow)) : 0;
        return '<tr><td><a href="' + m.href + '">' + m.name + '</a></td><td dir="ltr">' + nf.format(m.airflow) + '</td><td>' + n + '</td></tr>';
      });
      calc.querySelector('[data-out=rows]').innerHTML = rows.join('');
      var msg = area + ' m², h ' + h + ' m, ' + achSel.options[achSel.selectedIndex].text + ' → ' + nf.format(need) + ' m³/h';
      var send = calc.querySelector('[data-out=send]');
      send.href = calc.getAttribute('data-contact') + '?message=' + encodeURIComponent(msg);
    }
    calc.addEventListener('input', run);
    run();
    void units;
  });

  // Prefill the inquiry form from ?model=&brand=&message=
  var form = document.querySelector('form.inq');
  if (!form) return;
  var params = new URLSearchParams(location.search);
  ['model', 'message'].forEach(function (k) { if (params.get(k)) form.elements[k].value = params.get(k); });
  var b = (params.get('brand') || '').toLowerCase();
  if (b) Array.prototype.forEach.call(form.elements.brand.options, function (o) { if (o.value.toLowerCase() === b) o.selected = true; });
  try {
    var tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
    var map = { 'Asia/Karachi': 'Pakistan', 'Asia/Riyadh': 'Saudi Arabia', 'Asia/Dubai': 'UAE', 'Asia/Qatar': 'Qatar', 'Asia/Kuwait': 'Kuwait', 'Asia/Muscat': 'Oman', 'Asia/Bahrain': 'Bahrain', 'Asia/Baghdad': 'Iraq' };
    if (map[tz]) form.elements.country.value = map[tz];
  } catch (e) {}

  var status = form.querySelector('.form-status');
  var lastVia = 'form';
  form.querySelectorAll('button[name=via]').forEach(function (b) {
    b.addEventListener('click', function () { lastVia = b.value; });
  });
  function waText(data) {
    var labels = {};
    form.querySelectorAll('label').forEach(function (l) {
      var el = l.querySelector('input,select,textarea');
      if (el && el.name !== 'website') labels[el.name] = l.firstChild.textContent.replace('*', '').trim();
    });
    var lines = [];
    data.forEach(function (v, k) { if (v && labels[k]) lines.push(labels[k] + ': ' + v); });
    return 'https://wa.me/' + WA + '?text=' + encodeURIComponent(lines.join('\n'));
  }
  function show(ok) {
    status.className = 'form-status ' + (ok ? 'ok' : 'err');
    status.textContent = status.getAttribute(ok ? 'data-ok' : 'data-err');
  }
  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var bad = Array.prototype.filter.call(form.querySelectorAll('[required]'), function (el) { return !el.value.trim(); });
    if (bad.length) { bad[0].focus(); bad[0].reportValidity && bad[0].reportValidity(); return; }
    var via = (ev.submitter && ev.submitter.value) || lastVia;
    var endpoint = body.getAttribute('data-form');
    var data = new FormData(form);
    if (endpoint) {
      fetch(endpoint, { method: 'POST', body: data, headers: { Accept: 'application/json' } })
        .then(function (r) { if (!r.ok) throw 0; show(true); form.reset(); })
        .catch(function () { show(false); });
      return;
    }
    var wa = waText(data);
    if (SHEET) {
      var fields = {};
      data.forEach(function (v, k) { if (k !== 'via') fields[k] = v; });
      // WhatsApp must open inside the click, or phones block the new tab.
      if (via === 'whatsapp') window.open(wa, '_blank', 'noopener');
      var btns = form.querySelectorAll('button[type=submit]');
      btns.forEach(function (b) { b.disabled = true; });
      getGeo().then(function (g) { return sendSheet({ type: 'inquiry', via: via, visitor: g, fields: fields }); })
        .then(function () { show(true); form.reset(); }, function () { show(via === 'whatsapp'); })
        .then(function () { btns.forEach(function (b) { b.disabled = false; }); });
      return;
    }
    window.open(wa, '_blank', 'noopener');
    show(true);
  });
})();

// Phone action bar: hidden while the home hero (which has the same buttons) is on screen.
(function () {
  var bar = document.querySelector('.mbar'), hero = document.querySelector('.hero');
  if (!bar || !hero || !('IntersectionObserver' in window)) return;
  new IntersectionObserver(function (e) { bar.classList.toggle('mbar-off', e[0].isIntersecting); }, { rootMargin: '-40% 0px 0px 0px' }).observe(hero);
})();

// Brands mega menu and phone menu: close on outside click, Escape or link tap; lock page scroll under the phone menu.
(function () {
  var menus = document.querySelectorAll('.dd, .mnav');
  function closeAll(except) { menus.forEach(function (d) { if (d !== except) d.open = false; }); }
  menus.forEach(function (d) {
    d.addEventListener('toggle', function () {
      if (d.open) closeAll(d);
      if (d.classList.contains('mnav')) document.documentElement.classList.toggle('menu-open', d.open);
    });
    d.querySelectorAll('a').forEach(function (a) { a.addEventListener('click', function () { d.open = false; }); });
  });
  document.addEventListener('click', function (e) { menus.forEach(function (d) { if (d.open && !d.contains(e.target)) d.open = false; }); });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    menus.forEach(function (d) { if (d.open) { d.open = false; d.querySelector('summary').focus(); } });
  });
  // Desktop pointer: open on hover too
  var dd = document.querySelector('.dd'), t;
  if (dd && window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
    var hoverAt = 0;
    dd.addEventListener('mouseenter', function () { clearTimeout(t); if (!dd.open) { dd.open = true; hoverAt = Date.now(); } });
    // a click right after hover-open should not close the panel again
    dd.querySelector('summary').addEventListener('click', function (e) { if (Date.now() - hoverAt < 600) e.preventDefault(); });
    dd.addEventListener('mouseleave', function () { t = setTimeout(function () { dd.open = false; }, 250); });
  }
})();

// Home hero: slide and fade between the Canton Fair 2026 launches. The current bar's fill animation is the timer, so
// pausing it (hover, keyboard focus) pauses the slideshow; with reduced motion the bars do not animate and there is no autoplay.
(function () {
  var art = document.querySelector('[data-hc-slides]');
  if (!art) return;
  var slides = art.querySelectorAll('.hc-slide'), dots = art.querySelectorAll('.hc-dot'), cur = 0;
  function show(n) {
    if (n === cur) return;
    slides[cur].classList.remove('is-on'); slides[cur].classList.add('is-out'); slides[cur].setAttribute('aria-hidden', 'true');
    dots[cur].removeAttribute('aria-current');
    var old = slides[cur];
    setTimeout(function () { old.classList.remove('is-out'); }, 1300);
    cur = n;
    slides[cur].classList.remove('is-out'); slides[cur].classList.add('is-on'); slides[cur].removeAttribute('aria-hidden');
    dots[cur].setAttribute('aria-current', 'true');
  }
  dots.forEach(function (d, i) { d.addEventListener('click', function () { show(i); }); });
  art.addEventListener('animationend', function (e) { if (e.animationName === 'hc-prog') show((cur + 1) % slides.length); });
  function pause(on) { art.classList.toggle('is-paused', on); }
  art.addEventListener('mouseenter', function () { pause(true); });
  art.addEventListener('mouseleave', function () { pause(false); });
  art.addEventListener('focusin', function () { pause(true); });
  art.addEventListener('focusout', function () { pause(false); });
})();
