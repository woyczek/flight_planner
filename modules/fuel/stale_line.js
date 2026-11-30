// V3 fuel — « Voies et points périmés » (SOG-0735 (2), les mots de l'ergonome du 30 nov. 2026) : la ligne des zones qu'une route traverse sur
// des données d'un cycle ancien, en TÊTE du pli « Ce que le contrôle ne couvre pas » (« Sens des voies » reste entière dessous). Elle
// remplace la raison du moteur « Cycle de navigation périmé pour … » (stale_cycle) : jamais les deux. La phrase est celle de Données
// (../data/zone_stale.js, de BUGS : un seul écrivain, les mêmes mots) ; ce fichier n'écrit que ce que Carburant y met. Aucune écriture.
//
// API :
//   tables(s, aerodb, redraw) → { states, zones } : la table des préfixes OACI d'aerodb (EAD_STATES : préfixe → noms [fr, en, de, es],
//     SOG-0556) et la liste des zones publiées, lues une fois et gardées sur s (l'état de la page) ; null tant qu'elles ne sont pas lues
//     (redraw() à la réponse).
//   said(r) → vrai pour une raison stale_cycle que la ligne dit (une zone et un cycle AAAA-MM-JJ lisibles ; la ligne belge du jour de
//     dépôt, SOG-0541, reste la sienne).
//   staleLine(plans, h) → la phrase pour les raisons « non vérifiable » des itinéraires `plans` (une zone une fois, son cycle le plus
//     ancien, dans l'ordre de la route) ; '' sans zone périmée. h = { tt, lang(), states(), zones() }.
//   dropSaid(list) → la liste sans les raisons que la ligne dit.

import {
  staleText,
  dayText
} from '../data/zone_stale.js'; // la phrase ET la date du cycle, écrites pour les deux écrans (Données, Carburant)
import {
  isStaleCycle,
  isDay,
  zoneName,
  stateName
} from './route_reasons.js';

/** La table des États et la liste des zones (voir l'en-tête). Une entrée non fiable : seuls des préfixes de deux lettres et des listes de
 *  noms sont gardés. */
export function tables(s, aerodb, redraw) {
  if (!s) return {
    states: null,
    zones: null
  };
  if (!s.tables) {
    s.tables = {
      states: null,
      zones: null
    };
    const ask = f => Promise.resolve().then(f).catch(() => null);
    Promise.all([ask(() => aerodb?.sources?.()), ask(() => aerodb?.zones?.())]).then(([src, zl]) => {
      const ead = src?.EAD_STATES && typeof src.EAD_STATES === 'object' ? src.EAD_STATES : {},
        states = {};
      for (const [k, v] of Object.entries(ead))
        if (/^[A-Z]{2}$/.test(k) && Array.isArray(v?.names)) states[k] = v.names;
      s.tables = {
        states,
        zones: Array.isArray(zl) ? zl : []
      };
      redraw();
    });
  }
  return s.tables;
}

/** Une raison stale_cycle que la ligne dit (voir l'en-tête). */
export const said = r => isStaleCycle(r) && /^[a-z]{2,3}$/i.test(String(r.values?.zone || '')) && isDay(r.values?.cycle);

/** Le nom d'État d'une zone : par la table de SOG-0556, d'après le premier préfixe OACI de la zone que la table connaît ; sinon le nom
 *  de la zone publiée dans la langue de l'écran ; sinon le nom du pays du code de la zone (un code de pays, jamais un préfixe). */
function nameOf(zone, h) {
  const lang = h.lang(),
    states = h.states(),
    z = (h.zones() || []).find(x => x?.id === zone),
    p = (Array.isArray(z?.prefixes) ? z.prefixes : []).map(x => String(x).toUpperCase()).find(x => states && Object.hasOwn(states, x));
  return p ? stateName(p, h.tt, states) : z?.names?.[Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(lang))] || zoneName(zone, lang);
}

/** La phrase des zones périmées des itinéraires (voir l'en-tête). */
export function staleLine(plans, h) {
  const seen = new Map();
  for (const a of Array.isArray(plans) ? plans : [])
    for (const r of a?.reasons?.unverifiable || [])
      if (said(r)) {
        const z = String(r.values.zone).toLowerCase(),
          c = r.values.cycle;
        if (!seen.has(z) || c < seen.get(z)) seen.set(z, c);
      }
  return staleText([...seen].map(([z, c]) => ({
    name: nameOf(z, h),
    date: dayText(c, h
      .lang()) // « 01/10/2026 » dans toutes les langues de jour avant mois (jamais « 10/01 » de l'anglais américain)
  })), h.tt);
}

/** La liste des raisons sans celles que la ligne dit (jamais les deux). */
export const dropSaid = list => (Array.isArray(list) ? list : []).filter(r => !said(r));
