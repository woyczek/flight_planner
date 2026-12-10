// V3 frame/lib (propriétaire : frame) — une date AAAA-MM-JJ dite dans l'écriture de la langue : 02/12/2026 (fr, en, es), 02.12.2026 (de), jamais en ISO à l'écran.
// Sans fuseau ni Intl (la date est celle du texte, pas celle de l'appareil) ; une valeur qui n'a pas cette forme est rendue telle quelle. Script classique (window.FrameDayText),
// chargé avant app.js ; la langue vient du `t` de l'appelant (t(['fr','en','de','es']) rend celle de l'écran), la langue du document à défaut.
(function() {
  'use strict';
  window.FrameDayText = (v, t) => {
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(typeof v === 'string' ? v : '');
    if (!m) return String(v ?? '');
    const lang = typeof t === 'function' ? t(['fr', 'en', 'de', 'es']) : document.documentElement.lang;
    return String(lang || 'fr').slice(0, 2) === 'de' ? `${m[3]}.${m[2]}.${m[1]}` : `${m[3]}/${m[2]}/${m[1]}`;
  };
})();
