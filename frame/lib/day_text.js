// V3 frame/lib (propriétaire : frame) — la date et l'heure dites dans l'écriture de la langue, jamais en ISO ni en forme de machine à l'écran.
//   FrameDayText(v, t)       : une date AAAA-MM-JJ → 02/12/2026 (fr, en, es), 02.12.2026 (de) ; sans fuseau ni Intl (la date est celle du texte, pas celle de l'appareil) ;
//                              une valeur qui n'a pas cette forme est rendue telle quelle.
//   FrameDayText.time(v, t)  : un instant (Date, millisecondes ou texte ISO) à l'heure de l'APPAREIL, ou une heure du mur « 10:00 » (l'heure du commit de la version) telle quelle, à la minute : « 05 h 57 » en français (deux chiffres, comme les archives
//                              et la Recette), « 05:57 » ailleurs ; jamais de secondes ; '' si l'instant est illisible.
// Script classique (window.FrameDayText), chargé avant app.js ; la langue vient du `t` de l'appelant (t(['fr','en','de','es']) rend celle de l'écran), la langue du document à défaut.
(function() {
  'use strict';
  const langOf = t => String((typeof t === 'function' ? t(['fr', 'en', 'de', 'es']) : document.documentElement.lang) || 'fr').slice(0, 2),
    two = n => String(n).padStart(2, '0');
  const day = (v, t) => {
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(typeof v === 'string' ? v : '');
    if (!m) return String(v ?? '');
    return langOf(t) === 'de' ? `${m[3]}.${m[2]}.${m[1]}` : `${m[3]}/${m[2]}/${m[1]}`;
  };
  day.time = (v, t) => {
    const w = /^(\d{2}):(\d{2})$/.exec(typeof v === 'string' ? v :
        ''), // « 10:00 » : une heure du mur (l'heure du commit de la version), pas un instant : dite telle quelle
      d = w ? null : v instanceof Date ? v : new Date(v);
    if (d && Number.isNaN(d.getTime())) return '';
    const h = w ? w[1] : two(d.getHours()),
      m = w ? w[2] : two(d.getMinutes());
    return langOf(t) === 'fr' ? `${h} h ${m}` : `${h}:${m}`;
  };
  window.FrameDayText = day;
})();
