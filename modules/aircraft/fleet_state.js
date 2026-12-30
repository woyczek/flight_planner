// V3 aircraft — l'état des aéronefs (SOG-0988, SPEC § 3 ter) : où est chaque aéronef de la flotte, son carburant à bord, ses heures de vol
// et le temps avant sa prochaine révision, calculés UNE fois ici et montrés par fleet_state_view.js dans Flotte (Maintenance, Compagnie)
// et dans Mes vols. Module ES PUR : aucune lecture, aucun texte d'interface ; les vols sont ceux de flightlog/model.js fromReport (la même
// chaîne du terrain d'arrivée que Mes vols : terrain réel, sinon arrivée de la navigation, sinon base de retour).
//   fleetFileOf(root)                → le fichier de flotte d'un dossier de compagnie (FrameData.airline().root), airline/fleet.json sinon
//   fleetState({ aircraft, flights, sheetOf, defaults, airline, personal, me })
//     → { rows: [{ key, reg, out, type, at, fuel, minutes, counted, acquired, due, hard, derog }], ads: [{ ad, regs }], fromReportsOnly }
//     hard : le dernier atterrissage dur sans grande révision depuis (la grande révision est due), derog : { n, since } (SOG-0989)
//   flightsByReg(flights, { airline, personal, me }) → Map(clé d'immatriculation → [vol]) : les vols qui comptent, une fois par (jour, heure)
//   ownFlights(list, acq) → les vols d'un aéronef d'après son acquisition (SOG-0990 : la même règle pour ses heures et ses coûts)
import {
  normReg
} from './registry_read.js';
import {
  eventsOf,
  hardOf,
  openHard,
  derogations
} from './fleet_history.js'; // SOG-0989 : l'historique, l'atterrissage dur et les vols en dérogation, calculés là

const FLEET = 'airline/fleet.json';
/** Le fichier de flotte de la compagnie dont `root` est le dossier (« airline/ », « airline/<code>/ », celui de « Personnel ») ; un
 *  dossier d'une autre forme (entrée non fiable) n'invente jamais un chemin : airline/fleet.json. */
export const fleetFileOf = root => /^(airline\/([a-z0-9]{2,8}\/)?|pilot\/[A-Za-z0-9_-]{1,32}\/airline\/perso\/)$/.test(String(root || '')) ?
  `${root}fleet.json` : FLEET;

const AD = /^[A-Z0-9]{3,4}$/; // un terrain : un indicateur OACI (ou un code court de terrain privé) ; un texte libre ne se place pas
/** Un nombre fini, sinon null (jamais 0 par défaut). */
const num = v => v === null || v === undefined || v === '' ? null : Number.isFinite(+v) ? +v : null;
/** Un seuil en heures : > 0, sinon null (aucun seuil inventé). */
const hours = v => {
  const n = num(v);
  return n !== null && n > 0 ? n : null;
};
/** L'instant d'un vol, comparable comme texte : « AAAA-MM-JJTHH:MM » (le jour seul, « T00:00 »). */
const whenOf = f => {
  const m = /^(\d{4}-\d{2}-\d{2})(?:[ T](\d{2}:\d{2}))?/.exec(String(f.whenZ || f.date || ''));
  return m ? `${m[1]}T${m[2] || '00:00'}` : '';
};
/** L'instant d'une position du site : « AAAA-MM-JJTHH:MM » de locationAt (ISO), '' illisible. */
const siteWhen = v => {
  const m = /^(\d{4}-\d{2}-\d{2})(?:T(\d{2}:\d{2}))?/.exec(String(v || ''));
  return m ? `${m[1]}T${m[2] || '00:00'}` : '';
};

/**
 * L'état de chaque aéronef de la flotte (les retirés écartés).
 *  · aircraft : les aéronefs du fichier de flotte ; flights : les vols des comptes rendus (fromReport), de tous les auteurs ;
 *  · personal : la flotte est celle de « Personnel » — seuls les comptes rendus de `me` (ou sans auteur noté) comptent ;
 *  · airline : le code de la compagnie courante — un compte rendu d'une autre compagnie ne compte pas, un compte rendu sans compagnie
 *    (d'avant § 10.38) compte ;
 *  · sheetOf(a) : la fiche du type de l'aéronef (ou null) ; defaults : maintenance.defaults de airline/settings.json (ou null).
 * Position : le terrain d'arrivée du dernier compte rendu de l'aéronef, sauf quand le site le montre sur un AUTRE terrain à une date plus
 * récente (le site vaut alors, et le carburant de ce compte rendu, périmé, ne se montre pas). Une ligne du journal du site ou une session
 * réseau ne déplace jamais un aéronef : seuls les comptes rendus entrent ici.
 * Heures (L5) : le compteur de l'événement d'acquisition (s'il y en a un) + les minutes de bloc des vols d'après sa date ; un vol compte
 * une fois par (immatriculation, jour, heure de cales).
 * Révision (L6) : seuils de la fiche, sinon défauts de la compagnie ; le plus proche des deux. Un compteur de révision (événement check
 * ou overhaul) permet seul de dire « dépassée » ; sans lui, au-delà du seuil : { none: true } (« aucune révision enregistrée »).
 */
export function flightsByReg(flights, {
  airline = '',
  personal = false,
  me = ''
} = {}) {
  const mine = String(me || '').toUpperCase(),
    byReg = new Map();
  for (const f of Array.isArray(flights) ? flights : []) {
    const reg = normReg(f?.reg);
    if (!reg) continue;
    if (airline && f.airline && f.airline !== airline) continue;
    if (personal && mine && f.by && String(f.by).toUpperCase() !== mine) continue;
    const key = `${f.date}|${String(f.time || '').slice(0, 5)}`,
      seen = byReg.get(reg) || new Map();
    if (!seen.has(key)) seen.set(key, f);
    byReg.set(reg, seen);
  }
  return new Map([...byReg].map(([k, v]) => [k, [...v.values()]]));
}
/** Les vols d'un aéronef d'après son événement d'acquisition (tous sans lui). */
export const ownFlights = (list, acq) => (list || []).filter(f => !acq || String(f.date) >= String(acq.date));

export function fleetState({
  aircraft = [],
  flights = [],
  sheetOf = () => null,
  defaults = null,
  airline = '',
  personal = false,
  me = ''
} = {}) {
  const byReg = flightsByReg(flights, {
    airline,
    personal,
    me
  });
  const rows = [];
  for (const a of Array.isArray(aircraft) ? aircraft : []) {
    if (!a || typeof a !== 'object' || a.state === 'retired') continue;
    const reg = normReg(a.registration);
    if (!reg) continue;
    const ev = eventsOf(a),
      acq = ev.filter(e => e.kind === 'acquisition').pop() || null,
      own = ownFlights(byReg.get(reg), acq),
      minutes = Math.round((acq ? num(acq.hours) * 60 : 0) + own.reduce((s, f) => s + (num(f.block) > 0 ? num(f.block) : 0), 0)),
      last = own.filter(f => AD.test(String(f.arr || '')) && whenOf(f)).sort((x, y) => whenOf(y).localeCompare(whenOf(x)))[0] || null,
      site = AD.test(String(a.location || '').toUpperCase()) ? {
        ad: String(a.location).toUpperCase(),
        when: siteWhen(a.locationAt)
      } : null;
    let at = null,
      fuel = null;
    const siteWins = site && (!last || (site.ad !== last.arr && site.when && site.when > whenOf(last)));
    if (siteWins) at = {
      ad: site.ad,
      date: site.when.slice(0, 10),
      site: true
    };
    else if (last) {
      at = {
        ad: last.arr,
        date: String(last.date),
        site: false
      };
      const left = num(last.fuelLeft);
      if (left !== null && left >= 0 && last.fuelUnit) fuel = {
        value: left,
        unit: String(last.fuelUnit),
        date: String(last.date)
      };
    }
    const hard = openHard(hardOf(own), ev),
      sheet = sheetOf(a);
    rows.push({
      key: reg,
      reg: typeof a.registration === 'string' && a.registration ? a.registration : reg,
      // hors service : le mot de Flotte (schéma 1 `operational: false`, schéma 2 `state: 'maintenance'`)
      out: a.operational === false || a.state === 'maintenance',
      type: String(a.type || '').toUpperCase(),
      at,
      fuel,
      minutes,
      counted: own.length,
      acquired: !!acq,
      due: dueOf(a, ev, minutes, sheet, defaults, hard),
      hard,
      hards: hardOf(own),
      derog: derogations({
        ev,
        flights: own,
        startMin: acq ? acq.hours * 60 : 0,
        sheet,
        defaults,
        hards: hardOf(own)
      })
    });
  }
  const ads = new Map();
  for (const r of rows)
    if (r.at) ads.set(r.at.ad, [...(ads.get(r.at.ad) || []), r.reg]);
  return {
    rows,
    ads: [...ads].map(([ad, regs]) => ({
      ad,
      regs
    })),
    fromReportsOnly: rows.length > 0 && !rows.some(r => r.acquired)
  };
}

/** La prochaine révision : { kind: 'check' | 'overhaul', inH } (inH < 0 : dépassée de -inH heures, seulement avec un compteur), { none:
 *  true } (au-delà du seuil sans aucun compteur de révision), null (aucun seuil). Après un atterrissage dur sans grande révision depuis :
 *  la grande révision est due tout de suite, avec ou sans seuil — { kind: 'overhaul', inH: 0 ou moins, hard: son jour }. */
function dueOf(a, ev, minutes, sheet, defaults, hard = null) {
  const h = minutes / 60,
    out = [];
  for (const kind of ['check', 'overhaul']) {
    const every = hours(sheet?.maintenance?.[`${kind}EveryH`]) ?? hours(defaults?.[`${kind}EveryH`]);
    if (every === null) continue;
    // le compteur de la dernière révision de cette sorte (une grande révision vaut aussi une révision rapide)
    const done = ev.filter(e => e.kind === kind || (kind === 'check' && e.kind === 'overhaul')).pop() || null,
      since = done ? h - num(done.hours) : h;
    out.push({
      kind,
      inH: every - since,
      counted: !!done
    });
  }
  if (hard) {
    const o = out.find(x => x.kind === 'overhaul' && x.counted);
    return {
      kind: 'overhaul',
      inH: o ? Math.min(0, o.inH) : 0,
      hard: hard.date
    };
  }
  if (!out.length) return null;
  const next = out.sort((x, y) => x.inH - y.inH)[0];
  if (next.inH < 0 && !next.counted) return {
    none: true
  };
  return {
    kind: next.kind,
    inH: next.inH
  };
}
