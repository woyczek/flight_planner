// V3 aircraft — « Proposer depuis les mesures » (SOG-0052) : les fenêtres des journaux que la fiche ne prend pas, comptées par cause fermée, et la phrase
// qui dit la vraie cause de ce qui n'est pas proposé (la condition de l'ergonome : jamais une perte muette). Calcul pur, sans écran : sheets.js lit les
// journaux, trie leurs fenêtres ici et dit la phrase rendue. Sorti à part de sheets.js, à son plafond I65 (une responsabilité, son nom).

import {
  TX
} from './sheets_texts.js';

/** Les codes d'un autre type nommés dans la phrase : trois au plus, puis « … ». */
const TYPES_SAID = 3;

/** Les fenêtres `rows` (PH.parseWindows) triées pour la fiche de code `code` : { kept (celles du type de la fiche, la règle d'avant : le code tel quel,
 *  sans casse), unknown (sans type d'appareil : vide ou « UNKNOWN », l'écriture de FuelPhaseMonitor quand l'appareil ne donne pas de code OACI),
 *  other (Map code → nombre : un autre type), read (toutes les fenêtres lues) }. Une entrée non fiable : les codes sont bornés. */
export function sortWindows(rows, code) {
  const kept = [],
    other = new Map();
  let unknown = 0;
  for (const r of rows) {
    const raw = String(r?.aircraft_icao || '').toUpperCase(),
      c = raw.trim();
    if (raw === code) kept.push(r);
    else if (!c || c === 'UNKNOWN') unknown++;
    else other.set(c.slice(0, 12), (other.get(c.slice(0, 12)) || 0) + 1);
  }
  return {
    kept,
    unknown,
    other,
    read: rows.length
  };
}

/** Ce qui a été laissé de côté, en morceaux joints par « , » : « 3 fenêtres sans type d'aéronef », « 2 fenêtres d'autres types (XAAA, XBBB) » ; '' sans
 *  rien. Deux formes par compte (une fenêtre, plusieurs), et « d'autres types » dès deux codes distincts. */
function asideText(tt, s) {
  const parts = [],
    types = [...s.other.keys()],
    n = [...s.other.values()].reduce((a, b) => a + b, 0);
  if (s.unknown) parts.push(tt(s.unknown === 1 ? TX.measAsideUnknown1 : TX.measAsideUnknown, {
    n: s.unknown
  }));
  if (n) parts.push(tt(types.length > 1 ? TX.measAsideOthers : n === 1 ? TX.measAsideOther1 : TX.measAsideOther, {
    n,
    types: types.slice(0, TYPES_SAID).join(', ') + (types.length > TYPES_SAID ? ', …' : '')
  }));
  return parts.join(', ');
}

/** La phrase de la fin de la lecture, { text, kind } pour ctx.notify, ou null (rien à dire) — une liste fermée : des points ou des phases trouvés
 *  (`found`) et des fenêtres laissées de côté : measAside (« Hors de cette fiche : … », 'info') ; rien de trouvé : aucune fenêtre lue (measNoWindow), aucune du type de la fiche et ce
 *  qui a été laissé de côté (measNoneOf), ou des fenêtres du type, aucune exploitable (measNone, la phrase d'avant, seulement alors). */
export function measureSay(tt, s, code, found) {
  const aside = asideText(tt, s);
  if (found) return aside ? {
    text: tt(TX.measAside, {
      aside
    }),
    kind: 'info'
  } : null;
  const text = !s.read ? tt(TX.measNoWindow) : !s.kept.length ? tt(TX.measNoneOf, {
    icao: code,
    aside
  }) : tt(TX.measNone, {
    icao: code
  });
  return {
    text,
    kind: 'warn'
  };
}
