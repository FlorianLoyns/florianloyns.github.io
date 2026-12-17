/* site.js – gemeinsames Verhalten aller Seiten von florianloyns.com
   1. Hell/Dunkel-Schalter (#themeBtn). Gespeicherte Wahl in localStorage
      „fl-theme“ gewinnt, sonst gilt die Systemeinstellung. Das Setzen vor
      dem ersten Zeichnen erledigt das Inline-Skript im <head> jeder Seite:
      <script>try{var t=localStorage.getItem('fl-theme');if(t==='dark'||t==='light')document.documentElement.setAttribute('data-theme',t)}catch(e){}</script>
   2. Lesefortschritt (#progress, nur Werkstattberichte): 3 px, ab 80 % 6 px.
   Keine externen Aufrufe. */
(function () {
  'use strict';
  var KEY = 'fl-theme';
  var root = document.documentElement;
  var mq = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;

  function isDark() {
    var t = root.getAttribute('data-theme');
    if (t) return t === 'dark';
    return !!(mq && mq.matches);
  }

  function sync() {
    var dark = isDark();
    var btn = document.getElementById('themeBtn');
    if (btn) btn.setAttribute('aria-pressed', dark ? 'true' : 'false');
    /* Browserleiste nur umfärben, wenn eine Wahl getroffen wurde –
       sonst regeln die media-Attribute der Meta-Tags das selbst. */
    if (root.getAttribute('data-theme')) {
      document.querySelectorAll('meta[name="theme-color"]').forEach(function (m) {
        m.setAttribute('content', dark ? '#0f172a' : '#127878');
      });
    }
  }

  var btn = document.getElementById('themeBtn');
  if (btn) {
    btn.addEventListener('click', function () {
      var next = isDark() ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem(KEY, next); } catch (e) {}
      sync();
    });
  }
  if (mq) {
    var onChange = function () { sync(); };
    if (mq.addEventListener) mq.addEventListener('change', onChange);
    else if (mq.addListener) mq.addListener(onChange);
  }
  sync();

  /* Lesefortschritt */
  var bar = document.getElementById('progress');
  if (bar) {
    var ticking = false;
    var update = function () {
      ticking = false;
      var h = document.documentElement;
      var total = h.scrollHeight - h.clientHeight;
      var p = total > 0 ? Math.min(1, Math.max(0, h.scrollTop / total)) : 0;
      bar.style.width = (p * 100) + '%';
      bar.classList.toggle('near-end', p >= 0.8);
    };
    window.addEventListener('scroll', function () {
      if (!ticking) { ticking = true; requestAnimationFrame(update); }
    }, { passive: true });
    window.addEventListener('resize', update, { passive: true });
    update();
  }
})();

/* Kopf mobil teil-persistent (Designanalyse 8.4 E3) */
(function () {
  var head = document.querySelector('.site-head'); if (!head) return;
  var mq = window.matchMedia('(max-width: 640px)'), last = window.scrollY, tick = false;
  window.addEventListener('scroll', function () {
    if (tick) return; tick = true;
    requestAnimationFrame(function () {
      var y = window.scrollY, d = y - last;
      if (!mq.matches || y < 80) head.classList.remove('is-away');
      else if (d > 6) head.classList.add('is-away');
      else if (d < -4) head.classList.remove('is-away');
      last = y; tick = false;
    });
  }, { passive: true });
  head.addEventListener('focusin', function () { head.classList.remove('is-away'); });
})();
