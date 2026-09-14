document.addEventListener('DOMContentLoaded', function () {
  // ---------- Mobile menu ----------
  var menuBtn = document.getElementById('mobile-menu-btn');
  var menu = document.getElementById('mobile-menu');
  var iconOpen = document.getElementById('icon-open');
  var iconClose = document.getElementById('icon-close');

  if (menuBtn && menu) {
    menuBtn.addEventListener('click', function () {
      var isHidden = menu.classList.contains('hidden');
      menu.classList.toggle('hidden');
      iconOpen.classList.toggle('hidden');
      iconClose.classList.toggle('hidden');
      menuBtn.setAttribute('aria-expanded', String(isHidden));
    });
  }

  // ---------- Desktop nav dropdowns (click/tap, in addition to hover) ----------
  var navToggles = document.querySelectorAll('.nav-toggle');
  navToggles.forEach(function (btn) {
    btn.addEventListener('click', function (e) {
      var item = btn.closest('.nav-item');
      var wasOpen = item.classList.contains('is-open');
      document.querySelectorAll('.nav-item.is-open').forEach(function (openItem) {
        openItem.classList.remove('is-open');
      });
      if (!wasOpen) {
        item.classList.add('is-open');
        btn.setAttribute('aria-expanded', 'true');
      } else {
        btn.setAttribute('aria-expanded', 'false');
      }
    });
  });

  document.addEventListener('click', function (e) {
    if (!e.target.closest('.nav-item')) {
      document.querySelectorAll('.nav-item.is-open').forEach(function (item) {
        item.classList.remove('is-open');
        var t = item.querySelector('.nav-toggle');
        if (t) t.setAttribute('aria-expanded', 'false');
      });
    }
  });

  // ---------- Explore panels: tap-to-expand on touch devices ----------
  var panels = document.querySelectorAll('.split-panel');
  panels.forEach(function (panel) {
    panel.addEventListener('click', function (e) {
      if (window.matchMedia('(hover: none)').matches) {
        var alreadyOpen = panel.classList.contains('is-open');
        if (!alreadyOpen) {
          e.preventDefault();
          panels.forEach(function (p) { p.classList.remove('is-open'); });
          panel.classList.add('is-open');
        }
      }
    });
  });

  // ---------- News carousel ----------
  var track = document.getElementById('news-track');
  var prevBtn = document.querySelector('.news-prev');
  var nextBtn = document.querySelector('.news-next');

  function scrollByCard(direction) {
    if (!track) return;
    var card = track.querySelector('.news-card');
    var gap = 24; // matches gap-6 / 1.5rem
    var distance = card ? card.offsetWidth + gap : 320;
    track.scrollBy({ left: direction * distance, behavior: 'smooth' });
  }

  if (prevBtn) prevBtn.addEventListener('click', function () { scrollByCard(-1); });
  if (nextBtn) nextBtn.addEventListener('click', function () { scrollByCard(1); });
});