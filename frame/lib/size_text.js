// V3 frame/lib (propriétaire : frame) — LA fonction qui écrit une taille, pour tout le cadre (Réglages, notes du veilleur des contrôleurs) : en unités binaires (o, Kio, Mio, Gio ; B, KiB, MiB, GiB), une
// espace insécable entre le nombre et l'unité (« 1,3 Gio », jamais « 10,7 » à la fin d'une ligne et « Go » à la suivante), une décimale au-dessus du Kio (l'ergonome, 10 déc. 2026).
// Script classique (window.FrameSizeText), chargé avant app.js ; la langue vient du `t` de l'appelant (t(['fr', 'en', 'de', 'es']) rend celle de l'écran) si elle n'est pas donnée.
(function() {
  'use strict';
  const UNITS = [
    ['o', 'B', 'B', 'B'],
    ['Kio', 'KiB', 'KiB', 'KiB'],
    ['Mio', 'MiB', 'MiB', 'MiB'],
    ['Gio', 'GiB', 'GiB', 'GiB'],
    ['Tio', 'TiB', 'TiB', 'TiB']
  ];
  /** size(n, t, lang) → « 12,0 Mio » (espace insécable) ; `t` : la traduction du cadre, `lang` : fr, en, de ou es (sinon celle de `t`). Un nombre qui n'en est pas un : « 0 o ». */
  function size(n, t, lang) {
    n = Number.isFinite(+n) && +n > 0 ? +n : 0;
    const k = n < 2 ** 10 ? 0 : n < 2 ** 20 ? 1 : n < 2 ** 30 ? 2 : n < 2 ** 40 ? 3 : 4,
      l = lang || String(typeof t === 'function' ? t(['fr', 'en', 'de', 'es']) : 'fr').slice(0, 2) || 'fr';
    return `${(n / 2 ** (10 * k)).toLocaleString(l, { maximumFractionDigits: k > 1 ? 1 : 0 })}\u00a0${t(UNITS[k])}`;
  }
  window.FrameSizeText = Object.freeze({
    size
  });
})();
