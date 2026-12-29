// V3 fuel — ce que Carburant écrit du vol courant : SEULEMENT ce qu'il a changé depuis sa dernière lecture de l'enregistrement. Code pur.
// La route et le niveau suivaient déjà cette règle (R-F4, frame/lib/current_flight.js changesOf) ; les autres champs de Carburant (FUEL_FIELDS) étaient
// remis d'office depuis sa copie : une écriture en attente (300 ms, un simple recalcul) partie juste après un geste d'un autre écran ramenait l'état
// d'avant — la mission quittée par la croix de la Carte revenait (SOG-0251, D184 rouge par moments ; le relais, 29 déc. 2026).
//
//   baseOf(rec) → { route, level, own } : la base de la copie de Carburant — routeBase(rec), et `own`, l'empreinte de chacun de ses autres champs tels que
//     l'enregistrement les dit (lu ou écrit). Posée à chaque lecture de l'enregistrement et après chaque écriture.
//   changedFields(base, flight) → [champs] : ceux de FUEL_FIELDS, hors route et niveau, dont la copie diffère de la base ; sans base, tous (comme avant).
//   recordOf(cur, flight, base) → l'enregistrement à écrire : `cur` (relu juste avant), les champs changés de la copie, les clés de progress de Carburant,
//     puis les changements de route et de niveau. Un champ que Carburant n'a pas changé garde la valeur de `cur`, donc ce qu'un autre écran y a écrit.
//   write(data, path, flight, base, { restore, strip, mark, opts }) → l'écriture elle-même, par CF.rewrite (lecture, calcul, put CONDITIONNEL, relu et
//     recalculé si un autre a écrit entre la lecture et l'écriture — D184, seconde cause : une lecture périmée, la base et l'enregistrement relu d'accord
//     dans l'erreur, remettait la mission quittée). À chaque essai recordOf part du vol relu et de la MÊME base. Rend :
//       { ok: true, record } : écrit (`record`, l'enregistrement écrit) ou rien à écrire (seuls updated_at et by changeraient, SOG-0209 : `record`,
//         l'enregistrement relu) ; { ok: true, record: null } : le vol d'exemple, laissé (K2798) ; { ok: false } : refusé à chaque essai, RIEN n'est écrit
//         ni changé — la copie garde ce qu'elle avait à écrire, à l'appelant de la remettre en attente.
//     restore / strip : les positions d'X-Plane gardées sur le poste (SOG-0375), remises sur l'enregistrement et ôtées de ce qui part ; mark(date) : la
//     date de l'écriture tentée, donnée AVANT le put (l'écho de notre écriture est reconnu dès qu'il arrive).
//   adopt(record, flight, base) → la copie après une écriture : l'enregistrement, et par-dessus ce que la copie a changé depuis `base` (un geste du
//     pilote arrivé pendant l'écriture n'est pas perdu : il diffère toujours de la nouvelle base et part à l'écriture suivante) ; sa date est celle de
//     l'enregistrement.
import * as CF from '../../frame/lib/current_flight.js';

const OWN = CF.FUEL_FIELDS.filter(k => k !== 'route' && k !== 'level');
/** L'empreinte d'une valeur (un champ absent et un champ null se distinguent). */
const print = v => v === undefined ? '' : JSON.stringify(v);

export const baseOf = rec => ({
  ...CF.routeBase(rec),
  own: Object.fromEntries(OWN.map(k => [k, print(rec?.[k])]))
});

export const changedFields = (base, flight) => base?.own ? OWN.filter(k => print(flight?.[k]) !== base.own[k]) : OWN;

export function recordOf(cur, flight, base) {
  // le cadre n'écrit que progress (R-F4) : un enregistrement qu'il a écrit en dernier n'a pas de route à faire valoir (une lecture d'avant une écriture
  // de Carburant la ramenait) ; la route et le niveau de Carburant y sont remis
  const ch = CF.changesOf(cur?.by === 'frame' ? CF.routeBase(cur) : base, flight);
  return CF.applyChanges(CF.merge(cur, flight, {
    fields: changedFields(base, flight),
    progressKeys: CF.FUEL_PROGRESS,
    by: 'fuel'
  }), ch);
}

/** Un enregistrement sans ce qu'une écriture change toujours (SOG-0209 : une écriture dont seuls updated_at et by changeraient n'est pas faite). */
const bare = x => JSON.stringify({
  ...x,
  updated_at: undefined,
  by: undefined
});

export async function write(data, path, flight, base, {
  restore = x => x,
  strip = x => x,
  mark = () => {},
  opts = {}
} = {}) {
  let record = null;
  const r = await CF.rewrite(data, path, cur0 => {
    const cur = cur0 || {};
    record = null;
    // K2798 : le vol d'exemple écrit depuis la dernière lecture n'est jamais recouvert par le vol d'avant ; K2794 : un vol que le pilote a fait sien s'écrit
    if (cur.example === true && flight.example == null) return null;
    const next = restore(recordOf(cur, flight, base)),
      out = strip(next);
    if (cur.updated_at && bare(out) === bare(cur)) {
      record = restore(cur);
      return null;
    }
    record = next;
    mark(next.updated_at);
    return out;
  }, opts);
  return r.ok ? {
    ok: true,
    record
  } : {
    ok: false
  };
}

export const adopt = (record, flight, base) => ({
  ...recordOf(record, flight, base),
  by: record.by,
  updated_at: record.updated_at
});
