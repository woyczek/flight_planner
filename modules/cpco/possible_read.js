// V3 cpco — ce que « Missions possibles sur cette plage » lit en plus de la Semaine (SOG-1025) : la flotte de la compagnie courante et les comptes
// rendus, TELS QUE CE POSTE LES TIENT. Jamais une écriture ; rien ne lève. Le catalogue des types se lit par AeroDB, comme pour « Affecter ». Lu quand une plage s'ouvre, pas avant.
//
//   loadFleet(ctx) → { rows: [{ reg, type, out }], sameType }, ou null quand la flotte n'est pas sur ce poste ou ne se lit pas. out : hors service, le mot de Flotte
//     (fleet_state.js fleetState, sans aucun compte rendu) ; une immatriculation que « Affecter » refuserait n'y est pas. sameType(a, b) : deux codes
//     du même type d'aéronef, la comparaison d'« Affecter cette mission » (assign_fleet.js sameTypeBy, par le catalogue d'AeroDB).
//   loadFlown(data) → Map mission → Set des trigrammes qui ont un compte rendu publié de cette mission (follow.js crLine, le lecteur de Missions), ou
//     null quand ce poste ne tient pas TOUS les comptes rendus : rien n'est alors dit, et surtout pas « pas volée ».
import {
  REG
} from '../missions/assigned.js';
import {
  sameTypeBy
} from '../missions/assign_fleet.js';

const FLEET_MAX = 200; // aéronefs lus au plus, comme « Affecter cette mission »

/** Voir l'en-tête. */
export async function loadFleet(ctx) {
  try {
    const [{
      fleetFileOf,
      fleetState
    }, {
      fleetRead
    }, airline] = await Promise.all([import('../aircraft/fleet_state.js'), import('../aircraft/registry_read.js'), Promise.resolve().then(
        () =>
        window.FrameData?.airline?.()).catch(() => null)]),
      env = await ctx.data.read(fleetFileOf(airline?.root), {
        cached: true
      }),
      fleet = fleetRead(env?.value);
    if (!Array.isArray(fleet?.aircraft)) return null;
    const A = await Promise.resolve().then(() => ctx.aerodb?.aircraft?.()).catch(() => null);
    const rows = fleetState({
      aircraft: fleet.aircraft,
      flights: [],
      sheetOf: () => null,
      defaults: null
    }).rows.filter(r => REG.test(r.reg)).slice(0, FLEET_MAX).map(r => ({
      reg: r.reg.toUpperCase(),
      type: r.type,
      out: r.out
    }));
    return {
      rows,
      sameType: sameTypeBy(A)
    };
  } catch {
    return null;
  }
}

/** Voir l'en-tête. */
export async function loadFlown(data) {
  try {
    const docs = await data.heldDocs('cr/reports/');
    if (!docs) return null;
    const {
      crLine
    } = await import('../missions/follow.js'), out = new Map();
    for (const [path, doc] of docs) {
      let l = null;
      try {
        l = path.endsWith('.json') ? crLine(doc, path) : null;
      } catch {
        l = null; // un compte rendu cassé manque seul
      }
      if (l?.by) out.set(l.mission, (out.get(l.mission) || new Set()).add(l.by));
    }
    return out;
  } catch {
    return null;
  }
}
