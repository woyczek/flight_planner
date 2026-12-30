// V3 frame/lib (propriétaire : frame) — la date et l'heure dites dans l'écriture de la langue, jamais en ISO ni en forme de machine à l'écran.
//   FrameDayText(v, t)       : une date AAAA-MM-JJ → 02/12/2026 (fr, en, es), 02.12.2026 (de) ; sans fuseau ni Intl (la date est celle du texte, pas celle de l'appareil) ;
//                              une valeur qui n'a pas cette forme est rendue telle quelle.
//   FrameDayText.date(v, t, { short }) : le jour d'un instant à l'heure de l'appareil, écrit comme day ; FrameDayText.moment(v, t, { short, glue }) : une date suivie d'une heure, avec le mot de la langue (voir plus bas) ; glue : l'heure française dite avec des espaces insécables (« 11 h 00 » ne se coupe pas en fin de ligne).
//   FrameDayText.long(v, t, now) : une date AAAA-MM-JJ en toutes lettres, « 17 décembre », « 17 December », « 17. Dezember », « 17 de diciembre » (« 1er décembre ») ; l'année s'ajoute au-delà de six mois de `now` ; sans Intl.
//   FrameDayText.time(v, t)  : un instant (Date, millisecondes ou texte ISO) à l'heure de l'APPAREIL, ou une heure du mur « 10:00 » (l'heure du commit de la version) telle quelle, à la minute : « 05 h 57 » en français (deux chiffres, comme les archives
//                              et la Recette), « 05:57 » ailleurs ; jamais de secondes ; '' si l'instant est illisible.
// Script classique (window.FrameDayText), chargé avant app.js ; la langue vient du `t` de l'appelant (t(['fr','en','de','es']) rend celle de l'écran), la langue du document à défaut.
(function() {
  'use strict';
  const langOf = t => String((typeof t === 'function' ? t(['fr', 'en', 'de', 'es']) : document.documentElement.lang) || 'fr').slice(0, 2),
    two = n => String(n).padStart(2, '0');
  // AAAA-MM-JJ qui EXISTE au calendrier (mois 1 à 12, jour de 1 au dernier du mois, février bissextile compris) : sinon la valeur est rendue telle qu'écrite, comme une valeur mal formée
  const DATE = /^(\d{4})-(\d{2})-(\d{2})/,
    real = m => !!m && +m[2] >= 1 && +m[2] <= 12 && +m[3] >= 1 && +m[3] <= new Date(Date.UTC(+m[1], +m[2], 0)).getUTCDate();
  const day = (v, t) => {
    const m = DATE.exec(typeof v === 'string' ? v : '');
    if (!real(m)) return String(v ?? '');
    return langOf(t) === 'de' ? `${m[3]}.${m[2]}.${m[1]}` : `${m[3]}/${m[2]}/${m[1]}`;
  };
  day.time = (v, t, o) => {
    const w = /^(\d{2}):(\d{2})$/.exec(typeof v === 'string' ? v :
        ''), // « 10:00 » : une heure du mur (l'heure du commit de la version), pas un instant : dite telle quelle
      d = w ? null : v instanceof Date ? v : new Date(v);
    if (d && Number.isNaN(d.getTime())) return '';
    const h = w ? w[1] : two(d.getHours()),
      m = w ? w[2] : two(d.getMinutes());
    return langOf(t) === 'fr' ? (o?.glue ? `${h} h ${m}` : `${h} h ${m}`) : `${h}:${m}`;
  };
  // le jour d'un instant, à l'heure de l'APPAREIL ; short : sans l'année (« 14/11 », « 14.11. »)
  day.date = (v, t, o) => {
    const d = v instanceof Date ? v : new Date(v);
    if (Number.isNaN(d.getTime()) || typeof v === 'string' && DATE.test(v) && !real(DATE.exec(v)))
      return ''; // « 2031-02-29 » : Date le lit comme le 1er mars ; ici une date qui n'existe pas n'est pas un instant
    const de = langOf(t) === 'de',
      s = de ? `${two(d.getDate())}.${two(d.getMonth() + 1)}.` : `${two(d.getDate())}/${two(d.getMonth() + 1)}`;
    return o?.short ? s : de ? `${s}${d.getFullYear()}` : `${s}/${d.getFullYear()}`;
  };
  // une date SUIVIE d'une heure, avec son mot : « 10/11/2026 à 09 h 40 » (fr), « 10/11/2026 at 09:40 », « 10.11.2026 um 09:40 », « 10/11/2026 a las 09:40 » ; v : un instant (Date, millisecondes,
  // texte ISO : jour et heure de l'appareil) ou { date: 'AAAA-MM-JJ', time: 'HH:MM' } (l'heure du mur du commit de la version) ; sans heure, le jour seul ; o.short : sans l'année
  const AND = {
    fr: 'à',
    en: 'at',
    de: 'um',
    es: 'a las'
  };
  // o.relative : un instant qui tombe le jour d'`o.now` (maintenant par défaut, jour de l'appareil) se dit « aujourd'hui à 12 h 10 » (today at, heute um, hoy a las), sans l'année sinon (« 09/11 à 07 h 05 ») :
  // pour ce qui se lit dans la journée (la Recette, un état « vu ») ; une archive ou une version garde sa date entière
  const TODAY = {
    fr: 'aujourd’hui',
    en: 'today',
    de: 'heute',
    es: 'hoy'
  };
  day.moment = (v, t, o) => {
    const w = v && typeof v === 'object' && !(v instanceof Date),
      lang = langOf(t),
      word = AND[lang] || AND.fr;
    if (o?.relative && !w) {
      const at = v instanceof Date ? v : new Date(v),
        n = new Date(o.now ?? Date.now()),
        h = day.time(at, t);
      if (!h) return '';
      if (at.getFullYear() === n.getFullYear() && at.getMonth() === n.getMonth() && at.getDate() === n.getDate()) return `${TODAY[lang] || TODAY.fr} ${word} ${h}`;
      return `${day.date(at, t, { short: true })} ${word} ${h}`;
    }
    const d = w ? day(v.date, t) : day.date(v, t, o),
      h = w ? v.time ? day.time(v.time, t, o) : '' : day.time(v, t, o);
    return d && h ? `${d} ${word} ${h}` : d;
  };
  // la date en toutes lettres (SOG-0926) : l'échéance d'un jeton se lit « le 17 décembre », pas « 17/12/2026 » ; la date est celle du texte, sans fuseau
  const MONTHS = {
    fr: ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'],
    en: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
    de: ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember'],
    es: ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
  };
  day.long = (v, t, now = Date.now()) => {
    const m = DATE.exec(typeof v === 'string' ? v : '');
    if (!real(m)) return String(v ?? '');
    const lang = langOf(t),
      [y, mo, d] = [+m[1], +m[2], +m[3]],
      name = (MONTHS[lang] || MONTHS.fr)[mo - 1],
      far = Math.abs(Date.parse(`${m[0]}T00:00:00Z`) - now) > 183 * 864e5,
      n = lang === 'fr' && d === 1 ? '1er' : d; // « 1er décembre »
    return lang === 'de' ? `${n}. ${name}${far ? ` ${y}` : ''}` : lang === 'es' ? `${n} de ${name}${far ? ` de ${y}` : ''}` : `${n} ${name}${far ? ` ${y}` : ''}`;
  };
  window.FrameDayText = day;
})();
