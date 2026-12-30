// V3 fuel — UNE fonction juge les saisies de l'étape Vol (l'ergonome, relecture des étapes 1 à 5, 23 déc. 2026) : un niveau, un vent, un terrain.
// Une saisie invalide n'entre JAMAIS dans le calcul : le champ est marqué (aria-invalid) avec sa phrase, la dernière valeur valide reste dans le vol
// et dans le devis. Pur : aucun accès à l'écran sauf marquer().
//
//   judgeEntry(k, raw, { parse, known }) → { ok: true, value } | { ok: false, why }
//     k : 'fl' (niveau, en FL : 1 à 600 ; « 80 », « 080 », « FL080 », « fl80 » sont tous le niveau 80 ; why 'fl' pour un nombre hors de 1 à 600,
//         'flnot' pour ce qui n'est pas un niveau : « abc », vide), 'wdir' (direction, 0 à 360 °), 'wkt' (vitesse du vent, 0 à 250 kt ; parse : le lecteur de l'écran qui rend des nœuds
//         ou null, l'unité affichée en tient compte), 'dep' | 'arr' | 'altn' (un code complet : known, vrai si l'aérodrome est connu)
//     un champ vide est valide pour le vent et les terrains (value null) ; pour le niveau il est invalide (une dernière valeur valide reste)
//     why : la clé de la phrase dans ENTRY_TX
//   marquer(el, why, tt, kept) : aria-invalid et la phrase en infobulle ; pour le Niveau (K2790, l'ergonome, 29 déc. 2026), la phrase est SOUS le
//     champ, en encre ordinaire (.f-field-say du cadre), et dit ce que le devis GARDE (`kept`, le niveau en trois chiffres : « hors limites : le
//     devis garde FL060 », « pas un niveau : le devis garde FL060 » ; sans niveau gardé, la phrase d'ENTRY_TX) ; la ligne : #entry-say-fl,
//     [data-entry-say="fl"], citée par le champ (aria-describedby) tant qu'il est marqué ; sans `why`, le marquage et la ligne sont retirés
import {
  HOME_TX
} from '../../frame/lib/home_field.js'; // la phrase qui existe déjà pour un terrain inconnu : « Terrain inconnu : choisissez-le dans la liste. »
export const ENTRY_TX = {
  fl: ['Niveau invalide : entrez un niveau de vol (FL) de 1 à 600.', 'Invalid level: enter a flight level (FL) from 1 to 600.',
    'Ungültige Flugfläche: Geben Sie eine Flugfläche (FL) von 1 bis 600 ein.',
    'Nivel no válido: introduzca un nivel de vuelo (FL) de 1 a 600.'
  ],
  wdir: ['Direction du vent invalide : entrez des degrés de 0 à 360.', 'Invalid wind direction: enter degrees from 0 to 360.',
    'Ungültige Windrichtung: Geben Sie Grad von 0 bis 360 ein.', 'Dirección del viento no válida: introduzca grados de 0 a 360.'
  ],
  wkt: ['Vitesse du vent invalide : entrez une vitesse de 0 à 250 kt.', 'Invalid wind speed: enter a speed from 0 to 250 kt.',
    'Ungültige Windgeschwindigkeit: Geben Sie 0 bis 250 kt ein.', 'Velocidad del viento no válida: introduzca de 0 a 250 kt.'
  ],
  ad: HOME_TX.unknown
};
ENTRY_TX.flnot = ENTRY_TX.fl; // pas un niveau, sans niveau gardé : la phrase du niveau invalide
/** K2790 : sous le champ Niveau marqué, ce que le devis GARDE ; {v} : le niveau gardé, en trois chiffres. */
export const KEPT_TX = {
  flnot: ['pas un niveau\u202f: le devis garde FL{v}', 'not a level: the quote keeps FL{v}',
    'keine Flugfläche: die Kalkulation behält FL{v}',
    'no es un nivel: el cálculo mantiene FL{v}'
  ],
  fl: ['hors limites\u202f: le devis garde FL{v}', 'out of range: the quote keeps FL{v}',
    'außerhalb der Grenzen: die Kalkulation behält FL{v}',
    'fuera de límites: el cálculo mantiene FL{v}'
  ]
};
export function judgeEntry(k, raw, o = {}) {
  const t = String(raw ?? '').trim();
  if (k === 'dep' || k === 'arr' || k === 'altn') return !t || o.known !== false ? {
    ok: true,
    value: t.toUpperCase() || null
  } : {
    ok: false,
    why: 'ad'
  };
  if (k === 'fl') {
    const m = /^(?:FL\s*)?(\d{1,3})$/i.exec(t), // le préfixe FL, en majuscules ou non, est permis : « FL080 », « fl80 », « 080 » = 80
      n = m ? +m[1] : 0;
    return n >= 1 && n <= 600 ? {
      ok: true,
      value: n
    } : {
      ok: false,
      why: m ? 'fl' : 'flnot' // un nombre hors limites (0, 999), ou pas un niveau du tout
    };
  }
  if (!t) return {
    ok: true,
    value: null
  };
  if (k === 'wdir') {
    const n = /^\d{1,3}$/.test(t) ? +t : -1;
    return n >= 0 && n <= 360 ? {
      ok: true,
      value: n
    } : {
      ok: false,
      why: 'wdir'
    };
  }
  const kt = (o.parse || Number)(t);
  return Number.isFinite(kt) && kt !== null && kt >= 0 && kt <= 250 ? {
    ok: true,
    value: kt
  } : {
    ok: false,
    why: 'wkt'
  };
}
/** Le champ cite (ou ne cite plus) la ligne `id` : aria-describedby, les autres citations gardées. */
function describe(el, id, on) {
  const ids = (el.getAttribute('aria-describedby') || '').split(/\s+/).filter(t => t && t !== id);
  if (on) ids.push(id);
  if (ids.length) el.setAttribute('aria-describedby', ids.join(' '));
  else el.removeAttribute('aria-describedby');
}
export function marquer(el, why, tt, kept = '') {
  if (!el) return;
  const k = el.dataset?.k || '',
    host = KEPT_TX[k] ? el.closest('label') :
    null; // le Niveau : sa phrase dessous, jamais en infobulle (une phrase n'est dite qu'une fois)
  let line = host?.querySelector('[data-entry-say]');
  if (!why) {
    el.removeAttribute('aria-invalid');
    el.removeAttribute('title');
    if (line) describe(el, line.id, false), line.remove();
    return;
  }
  el.setAttribute('aria-invalid', 'true');
  if (!host) {
    el.title = tt(ENTRY_TX[why]);
    return;
  }
  if (!line) {
    line = Object.assign(el.ownerDocument.createElement('div'), {
      className: 'f-field-say',
      id: `entry-say-${k}`
    });
    line.setAttribute('role', 'status');
    line.setAttribute('data-entry-say', k);
    (el.closest('.fu-when') || el).after(line);
  }
  describe(el, line.id, true);
  line.textContent = kept ? tt(KEPT_TX[why], {
    v: kept
  }) : tt(ENTRY_TX[why]);
}
/** Un terrain qu'aerodb ne connaît pas, champ quitté : marqué, et sa phrase dite UNE fois (un champ déjà marqué ne la redit pas) — par
 *  revertAd si le nom était déjà lu, sinon par la réponse d'aerodb, qui arrive après la sortie depuis que la ligne de nom ne part qu'à
 *  elle (89a54061ec, K2598). */
export function adUnknown(el, tt, ctx) {
  if (!el || el.getAttribute('aria-invalid') === 'true') return;
  marquer(el, 'ad', tt);
  ctx.notify(tt(ENTRY_TX.ad), 'warn');
}
/** UNE saisie jugée et marquée : la phrase est dite à la sortie du champ (`type` 'change') — sous le champ pour le Niveau (o.kept : le niveau
 *  que le devis garde), en note (ctx.notify) pour le vent ; rend le jugement. */
export function judgeMark(el, k, type, tt, ctx, o = {}) {
  const j = judgeEntry(k, el?.value, o);
  marquer(el, j.ok ? '' : j.why, tt, o.kept);
  if (!j.ok && type === 'change' && !KEPT_TX[j.why]) ctx.notify(tt(ENTRY_TX[j.why]), 'warn');
  return j;
}
// « Démarrer le vol » : éteint avec sa raison tant que le départ, l'arrivée ou une route de deux points manque. `short` : les mots de la Carte (modules/maps/texts.js followWhyOf.short),
// mot pour mot dans les quatre langues (K2599).
export const START_TX = {
  head: ['Démarrage impossible\u202f: {why}.', 'Cannot start: {why}.', 'Start nicht möglich: {why}.', 'No se puede iniciar: {why}.'],
  dep: ['le départ n’est pas choisi', 'the departure is not chosen', 'der Abflug ist nicht gewählt', 'no se ha elegido la salida'],
  arr: ['l’arrivée n’est pas choisie', 'the arrival is not chosen', 'die Ankunft ist nicht gewählt', 'no se ha elegido la llegada'],
  short: ['la route a moins de deux points', 'the route has fewer than two points', 'die Route hat weniger als zwei Punkte',
    'la ruta tiene menos de dos puntos'
  ]
};
/** Ce qui empêche de démarrer : 'dep', 'arr', 'short' (moins de deux points placés), ou '' quand le vol peut démarrer. */
export function startBlock(r) {
  const placed = (r?.points || []).filter(p => Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon)).length;
  return !String(r?.dep || '').trim() ? 'dep' : !String(r?.arr || '').trim() ? 'arr' : placed < 2 ? 'short' : '';
}
/** La phrase de la raison (tt : la traduction de l'écran), '' sans raison. */
export function startWhy(r, tt) {
  const k = startBlock(r);
  return k ? tt(START_TX.head, {
    why: tt(START_TX[k])
  }) : '';
}
