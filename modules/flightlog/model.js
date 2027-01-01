// V3 flightlog — modèle pur de « Mes vols » (modules/flightlog/SPEC.md) : un vol par ligne tiré de chaque source
// (compte rendu V3 ou V2, journal du site, session réseau), clé de rapprochement, fusion sans doublon (le CR l'emporte
// sur le journal, qui l'emporte sur le réseau), filtre, totaux, CSV, famille proposée au CR. Repris de la V2
// (shared/my_flights.js : keyOf, source 'cr', source 'log', collect ; apps/pilot/mes_vols.html : shown, totals,
// exportCsv ; shared/mission_core/defa_log.js : FAMILY_RULES, familyOf). Ni page, ni stockage, ni réseau.
import {
  fmtDateZ
} from '../../frame/lib/time.js';

/** Texte en majuscules sans blancs de bord. */
const up = v => String(v ?? '').trim().toUpperCase();
/** Une quantité de carburant notée : un nombre fini ≥ 0, sinon null (un champ vide n'est pas un zéro). */
const fuelNum = v => v === null || v === undefined || v === '' || !Number.isFinite(+v) || +v < 0 ? null : +v;
/** Le carburant consommé : départ moins fin, jamais négatif (une fin au-dessus du départ : un plein en route, pas une consommation). */
const usedOf = (start, end) => start !== null && end !== null && start >= end ? start - end : null;
/** Le jour d'un vol tel que Mes vols l'écrit, en toutes lettres dans la langue de l'écran (FrameDayText.long : « 12 juin », l'année au-delà
 *  de six mois), au téléphone comme sur un grand écran ; la même forme pour la position d'un aéronef (SOG-0988 : une seule forme de date à
 *  l'écran). L'ergonome, 30 déc. 2026 : le court « 12/06 » reste ambigu en anglais, le long ne l'est dans aucune langue. t : le t de
 *  l'écran ; sans le formateur du cadre, la date telle quelle. */
export const dayText = (date, t) => typeof globalThis.FrameDayText?.long === 'function' ? globalThis.FrameDayText.long(String(date || ''),
    t) :
  String(date || '');
/** Lettres et chiffres seulement. */
const bare = v => up(v).replace(/[^A-Z0-9]/g, '');
/** Rang d'une source dans la fusion : le CR d'abord, puis le journal du site, puis le réseau. */
const RANK = {
  cr: 0,
  log: 1,
  net: 2
};

/** Clé d'un vol (V2 keyOf, plus l'heure de départ) : date, indicatif, immatriculation sans séparateurs et heure « HH:MM » de
 *  départ : deux vols du même jour avec le même appareil (un aller-retour) sont deux lignes. */
export const keyOf = f => [f.date, bare(f.callsign), bare(f.reg), String(f.time || '').slice(0, 5)].join('|');

/** Minutes entre deux heures « HH:MM » (passage de minuit compris) ; null si une heure manque. */
function between(a, b) {
  const m = s => {
    const x = /^(\d{1,2}):(\d{2})/.exec(String(s || ''));
    return x && +x[1] < 24 && +x[2] < 60 ? +x[1] * 60 + +x[2] : null;
  };
  const x = m(a),
    y = m(b);
  return x == null || y == null ? null : y >= x ? y - x : y - x + 1440;
}

/** SOG-0994 : les bornes du trajet gardé avec un CR (measured.track, écrit par report depuis stats/tracks.js keepTrack). */
export const KEPT_TRACK = Object.freeze({
  pieces: 49,
  points: 100
});
/** SOG-0994 : le trajet gardé avec un CR, lecteur FERMÉ — une liste de morceaux [[[lat, lon, altFt | null], …], …] : les longueurs
 *  vérifiées avant toute boucle (49 morceaux, 100 points en tout), trois valeurs par point, des nombres finis, lat ±90, lon ±180,
 *  altitude entière de −2000 à 100000 ou null. Une valeur fausse : pas de trajet du tout (null), jamais un trajet rogné. */
export function keptTrackOf(v) {
  if (!Array.isArray(v) || !v.length || v.length > KEPT_TRACK.pieces) return null;
  let total = 0;
  for (const piece of v) {
    if (!Array.isArray(piece) || !piece.length || piece.length > KEPT_TRACK.points) return null;
    total += piece.length;
    if (total > KEPT_TRACK.points) return null;
  }
  const out = [];
  for (const piece of v) {
    const line = [];
    for (const p of piece) {
      if (!Array.isArray(p) || p.length !== 3) return null;
      const [lat, lon, alt] = p;
      if (typeof lat !== 'number' || !Number.isFinite(lat) || lat < -90 || lat > 90) return null;
      if (typeof lon !== 'number' || !Number.isFinite(lon) || lon < -180 || lon > 180) return null;
      if (alt !== null && !(Number.isInteger(alt) && alt >= -2000 && alt <= 100000)) return null;
      line.push([lat, lon, alt]);
    }
    out.push(line);
  }
  return out;
}
/** SOG-0894 L2 : le carburant mesuré qu'un CR a gardé (« Garder ce vol », measured, écrit par report) — une entrée non fiable : un
 *  objet, des nombres finis bornés, des heures lisibles ; null sinon. Rien d'autre du CR n'en sort. SOG-0994 : aussi le vol des
 *  journaux (flightId, un texte court) et son trajet (keptTrackOf ; null sans trajet ou sur une valeur fausse). */
/** Les phases du Fuel Phase Monitor qu'un compte rendu garde et que le débriefing dit, dans l'ordre du vol (les clés que le module du
 *  simulateur écrit ; stats/phases.js flights() les additionne, jamais redevinées ici). */
export const PHASE_KEYS = Object.freeze(['TAXI', 'TAKEOFF', 'CLIMB', 'CRUISE', 'DESCENT', 'APPROACH', 'LANDING']);
/** Les phases gardées (measured.phases), lecteur FERMÉ : les seules clés de PHASE_KEYS, une phase de zéro minute n'en est pas une ;
 *  { minutes, fuelKg (null : aucun débit connu), unknownMin } bornés ; null sans aucune (un compte rendu gardé avant SOG-0869). */
function phasesOf(v) {
  if (!v || typeof v !== 'object' || Array.isArray(v)) return null;
  const n = (x, max) => typeof x === 'number' && Number.isFinite(x) && x >= 0 && x <= max ? x : null,
    out = {};
  for (const k of PHASE_KEYS) {
    const p = Object.prototype.hasOwnProperty.call(v, k) ? v[k] : null;
    if (!p || typeof p !== 'object' || Array.isArray(p)) continue;
    const minutes = n(p.minutes, 1e4);
    if (!minutes) continue;
    out[k] = {
      minutes,
      fuelKg: n(p.fuelKg, 1e5),
      unknownMin: n(p.unknownMin, 1e4) ?? 0
    };
  }
  return Object.keys(out).length ? out : null;
}

function measuredOf(v) {
  if (!v || typeof v !== 'object' || Array.isArray(v)) return null;
  const n = (x, max) => typeof x === 'number' && Number.isFinite(x) && x >= 0 && x <= max ? x : null,
    t = x => typeof x === 'string' && x.length <= 40 && Number.isFinite(Date.parse(x)) ? x : '',
    c = v.cruise && typeof v.cruise === 'object' && !Array.isArray(v.cruise) ? v.cruise : null,
    fuelKg = n(v.fuelKg, 1e5);
  if (fuelKg === null) return null;
  return {
    fuelKg,
    flightId: typeof v.flightId === 'string' && v.flightId.length <= 80 && !/[\u0000-\u001f\u007f]/.test(v.flightId) ? v.flightId : '',
    track: keptTrackOf(v.track),
    phases: phasesOf(v.phases), // SOG-0869 : la section « Phases et carburant » du débriefing
    fuelUnknownMin: n(v.fuelUnknownMin, 1e4) ?? 0,
    startUtc: t(v.startUtc),
    endUtc: t(v.endUtc),
    cruise: c ? {
      rpm: n(c.rpm, 1e5),
      altFt: n(c.altFt, 7e4),
      flowKgH: n(c.flowKgH, 1e5)
    } : null
  };
}
/** « AAAA-MM-JJ HH:MMZ » d'un instant (date UTC, heure UTC) ; vide s'il est illisible. */
const isoZ = d => d && Number.isFinite(d.getTime()) ? `${d.toISOString().slice(0, 10)} ${d.toISOString().slice(11, 16)}Z` : '';
/** Jour et heure d'un CR à montrer, en UTC : CR marqué timeline.tz = 'Z' tel quel ; CR plus ancien (heures de
 *  l'appareil) converti ; heure UTC du plan de vol (metadata.timeUtc) telle quelle ; le jour seul sans heure. */
function crWhenZ(m, date, tl) {
  const t = tl.offBlock || tl.takeoff || tl.engineStart || '';
  if (/^\d{2}:\d{2}$/.test(t)) return tl.tz === 'Z' ? `${date} ${t}Z` : isoZ(new Date(`${date}T${t}:00`)) || date;
  const u = String(m.metadata?.timeUtc || '');
  return /^\d{2}:\d{2}$/.test(u) ? `${date} ${u}Z` : date;
}

/** Vol d'un compte rendu (enregistrement V3 de cr/reports/, ou entrée du registre V2 : même schéma) ; path : chemin de
 *  l'enregistrement V3 (vide pour un CR du registre V2). Mêmes règles que la source 'cr' de la V2 : premier appareil,
 *  indicatif complet sinon série + numéro, départ = navigation sinon base, arrivée = terrain réel sinon navigation
 *  sinon base de retour, heure = sortie des cales, sinon décollage, sinon mise en route, bloc = statistiques (bloc,
 *  sinon vol), sinon heures. */
export function fromReport(m, path = '') {
  const a = (m.aircraft || [])[0] || {},
    tl = m.timeline || {},
    nav = m.navigation || {},
    st = m.statistics || {};
  return {
    source: 'cr',
    date: String(m.metadata?.date || ''),
    time: tl.offBlock || tl.takeoff || tl.engineStart || m.metadata?.timeUtc || '', // CR d'un vol démarré : la mise en route seule
    whenZ: crWhenZ(m, String(m.metadata?.date || ''), tl), // à montrer : en UTC (règle de l'appli Pilote)
    callsign: up(a.callsign || [a.callsignPrefix, a.callsignNumber].filter(Boolean).join(' ')),
    type: up(a.type),
    reg: up(a.registration),
    dep: up(nav.dep || a.baseDeparture),
    arr: up(a.landingAd || nav.arr || a.baseReturn),
    block: st.blockMinutes ?? st.flightMinutes ?? between(tl.offBlock || tl.engineStart, tl.onBlock || tl.shutdown) ?? between(tl.takeoff,
      tl.landing),
    mission: [m.family, m.subtype, m.metadata?.operationName].filter(Boolean).join(' · '),
    family: m.family || '',
    crId: m.metadata?.missionId || '',
    // la compagnie du compte rendu (SOG-0181), telle qu'il l'a enregistrée ; '' pour un CR d'avant § 10.38
    airline: typeof m.airline === 'string' && /^[a-z0-9]{2,8}$/.test(m.airline) ? m.airline : '',
    airlineName: typeof m.airlineName === 'string' ? m.airlineName.slice(0, 60) : '',
    airlineKind: ['va', 'sog', 'perso'].includes(m.airlineKind) ? m.airlineKind : '',
    measured: measuredOf(m.measured), // SOG-0894 L2 : le débriefing le dit, jamais à la place du déclaré
    // SOG-0988 : le carburant à bord à la fin du vol (au bloc, sinon à l'atterrissage) et son unité, tels que le CR les a notés
    fuelLeft: fuelNum(m.fuel?.block) ?? fuelNum(m.fuel?.landing),
    fuelUnit: typeof m.fuel?.unit === 'string' ? m.fuel.unit.slice(0, 8) : '',
    // SOG-0990 : le carburant consommé que le CR a noté (au départ, moins au bloc ou à l'atterrissage), dans son unité ; null sans les deux
    fuelUsed: usedOf(fuelNum(m.fuel?.start), fuelNum(m.fuel?.block) ?? fuelNum(m.fuel?.landing)),
    // SOG-0989 : l'atterrissage dur déclaré par le pilote (une case et une note du compte rendu) ; null sans
    hard: tl.hardLanding === true ? {
      note: typeof tl.hardLandingNote === 'string' ? tl.hardLandingNote.slice(0, 200) : ''
    } : null,
    path,
    by: up(m.by || m.metadata?.reportedBy),
    notes: [m.results?.detail, m.results?.incidents].filter(Boolean).join(' · ')
  };
}

/** Vol d'une ligne du journal du site (pilot/<trigramme>/site_log.json, SPEC § 3). */
export function fromLog(r) {
  return {
    source: 'log',
    date: String(r.date || ''),
    time: String(r.time || ''),
    whenZ: [r.date, r.time].filter(Boolean).join(' '), // convention du formulaire du site, sans conversion
    callsign: up(r.callsign),
    type: up(r.type),
    reg: up(r.registration),
    dep: up(r.dep),
    arr: up(r.arr),
    block: Number.isFinite(+r.durationMin) && r.durationMin !== null && r.durationMin !== '' ? +r.durationMin : null,
    mission: up(r.mission),
    family: familyOf(r),
    crId: '',
    path: '',
    notes: ''
  };
}

/** Vol d'une session réseau (liste de frame/lib/last_flight.js : callsign, dep, arr, start, end, open) : date et heure
 *  locales de l'appareil, durée connexion → déconnexion ; ni type ni immatriculation. */
export function fromNetwork(f, network) {
  const s = f.start ? new Date(f.start) : null,
    e = f.end ? new Date(f.end) : null,
    pad = n => String(n).padStart(2, '0');
  return {
    source: 'net',
    network,
    netId: f.id,
    date: s ? `${s.getFullYear()}-${pad(s.getMonth() + 1)}-${pad(s.getDate())}` : '',
    time: s ? `${pad(s.getHours())}:${pad(s.getMinutes())}` : '',
    whenZ: s ? isoZ(s) : '',
    callsign: up(f.callsign),
    type: '',
    reg: '',
    dep: up(f.dep),
    arr: up(f.arr),
    block: s && e ? Math.round((e - s) / 60000) : null,
    mission: '',
    family: familyOf({
      callsign: f.callsign
    }),
    crId: '',
    path: '',
    open: !!f.open,
    notes: ''
  };
}

/** Clé de couverture : jour, indicatif et immatriculation (sans l'heure : les trois sources ne la disent pas dans la même convention). */
const coverKey = f => [f.date, bare(f.callsign), bare(f.reg)].join('|');
/** Fusion de listes de vols : un vol de rang moindre (journal, réseau) est couvert par UN vol de meilleur rang de même jour et
 *  même indicatif et même immatriculation (un réseau, sans immatriculation : de même jour et même indicatif), qui n'en couvre
 *  qu'un : parmi ceux de mêmes terrains (sinon tous), le premier du jour — l'ordre, que le décalage de fuseau d'une source ne change pas ; sa durée complète celle du vol gardé qui n'en a pas. Deux
 *  vols de même rang et de clés (keyOf, avec l'heure) différentes, un aller-retour, restent deux lignes ; de même clé, c'est le
 *  même vol. Du plus récent au plus ancien. */
export function merge(...lists) {
  const all = lists.flat().filter(f => f && f.date).map(f => ({
      ...f
    })).sort((a, b) => RANK[a.source] - RANK[b.source] || String(a.time || '').localeCompare(String(b.time || ''))),
    out = [],
    used = new Map(); // vol gardé → rangs qui l'ont déjà couvert : un vol réel est couvert une fois par rang (journal, puis réseau)
  for (const f of all) {
    const k = keyOf(f);
    if (out.some(g => RANK[g.source] === RANK[f.source] && keyOf(g) === k)) continue; // le même vol deux fois
    const net = f.source === 'net' && !bare(f.reg),
      cand = out.filter(g => RANK[g.source] < RANK[f.source] && !used.get(g)?.has(RANK[f.source]) && (net ? bare(f.callsign) && g.date === f
        .date && bare(g.callsign) === bare(f.callsign) : coverKey(g) === coverKey(f))),
      same = cand.filter(g => g.dep === f.dep && g.arr === f.arr),
      had = (same.length ? same : cand).reduce((x, g) => !x || String(g.time || '') < String(x.time || '') ? g : x, null);
    // ligne couverte : sa durée sert au vol gardé qui n'en a pas (CR sans heures, journal qui en a une)
    if (had) {
      used.set(had, (used.get(had) || new Set()).add(RANK[f.source]));
      if (had.block == null && f.block != null) had.block = f.block;
      continue;
    }
    out.push(f);
  }
  return out.sort((a, b) => `${b.date} ${b.time}`.localeCompare(`${a.date} ${a.time}`));
}

/** Le vol d'une clé : la clé complète (keyOf, avec l'heure), sinon l'ancienne forme « jour|indicatif|immatriculation » (le lien
 *  #flightlog?debrief= d'un autre écran) : le premier vol, dans l'ordre de la liste, qui y répond ; undefined sinon. */
export const findByKey = (flights, key) => flights.find(f => keyOf(f) === key) || flights.find(f => coverKey(f) === key);

/** Un vol n'a pas de compte rendu quand sa meilleure source n'est pas un CR (journal du site ou réseau) : une seule
 *  règle pour le filtre « Sans CR », la tuile de totaux et la liste publiée pour le cadre (pending). */
export const lacksReport = f => f.source !== 'cr';

/** Vols retenus (V2 shown) : période en jours (0 : tout), recherche par mots (indicatif, type, immatriculation,
 *  terrains, mission, n° de CR), sans CR seulement ; today : AAAA-MM-JJ. */
export function filter(flights, {
  days = 365,
  find = '',
  noReport = false,
  today = new Date().toISOString().slice(0, 10)
} = {}) {
  const from = days ? new Date(Date.parse(`${today}T00:00:00Z`) - days * 864e5).toISOString().slice(0, 10) : '',
    words = up(find).split(/\s+/).filter(Boolean);
  return flights.filter(f => (!from || f.date >= from) && (!noReport || lacksReport(f)) && words.every(w => up([f.callsign, f.type, f
    .reg,
    f.dep, f.arr, f.mission, f.crId
  ].join(' ')).includes(w)));
}

/** Totaux (V2 totals / tiles) : nombre de vols, minutes de bloc, vols sans CR, trois types les plus volés et le nombre des autres
 *  (typesMore : la ligne dit ce qu'elle laisse de côté, « et 2 autres ») ; et le découpage du bloc
 *  « Activité » (l'ergonome, 30 déc. 2026 — UN seul calcul, celui des tuiles, sur la même liste) : par mois (« AAAA-MM »), par année
 *  (« AAAA ») et par aéronef (immatriculation, son type le plus fréquent), chacun { flights, blockMinutes }, les mois et années du plus
 *  récent, les aéronefs du plus volé (puis du plus d'heures, puis par immatriculation) ; un vol sans immatriculation (une session réseau)
 *  ne compte dans aucun aéronef ; months : nombre de mois de calendrier du premier au dernier vol (0 sans vol) ; last : date du dernier. */
export function totals(list) {
  const byType = {},
    month = new Map(),
    year = new Map(),
    craft = new Map(),
    add = (m, k, f, x = {}) => {
      const g = m.get(k) || {
        ...x,
        flights: 0,
        blockMinutes: 0
      };
      g.flights++;
      g.blockMinutes += f.block || 0;
      m.set(k, g);
      return g;
    };
  for (const f of list) {
    if (f.type) byType[f.type] = (byType[f.type] || 0) + 1;
    if (!/^\d{4}-\d{2}/.test(String(f.date || ''))) continue;
    add(month, f.date.slice(0, 7), f);
    add(year, f.date.slice(0, 4), f);
    if (f.reg) {
      const g = add(craft, f.reg, f, {
        reg: f.reg,
        seen: {}
      });
      if (f.type) g.seen[f.type] = (g.seen[f.type] || 0) + 1;
    }
  }
  const ranked = Object.entries(byType).sort((a, b) => b[1] - a[1]),
    desc = m => [...m].sort((a, b) => b[0].localeCompare(a[0])),
    ms = [...month.keys()].sort(),
    idx = k => +k.slice(0, 4) * 12 + +k.slice(5, 7);
  return {
    flights: list.length,
    blockMinutes: list.reduce((s, f) => s + (f.block || 0), 0),
    noReport: list.filter(lacksReport).length,
    types: ranked.slice(0, 3),
    typesMore: Math.max(0, ranked.length - 3),
    byMonth: desc(month).map(([k, g]) => ({
      month: k,
      ...g
    })),
    byYear: desc(year).map(([k, g]) => ({
      year: k,
      ...g
    })),
    byAircraft: [...craft.values()].map(({
      seen,
      ...g
    }) => ({
      ...g,
      type: Object.entries(seen).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))[0]?.[0] || ''
    })).sort((a, b) => b.flights - a.flights || b.blockMinutes - a.blockMinutes || a.reg.localeCompare(b.reg)),
    months: ms.length ? idx(ms.at(-1)) - idx(ms[0]) + 1 : 0,
    last: list.reduce((x, f) => String(f.date || '') > x ? String(f.date) : x, '')
  };
}

/** Vols sans compte rendu à écrire, publiés pour le bouton « i » du cadre (cache/flightlog/pending.json, schéma 2) :
 *  les vols de `flights` (fusionnés) sans CR, du plus récent au plus ancien, des `days` derniers jours (30), `max`
 *  au plus (5) ; source : website (journal du site), ivao ou vatsim ; handoff : ce que « Écrire le CR » remet à
 *  report (handoffOf), pour que le cadre le remette lui-même. today : AAAA-MM-JJ. */
/** Vols sans compte rendu de la fenêtre (days jours jusqu'à today), du plus récent, max au plus : la sélection commune
 *  de pending et de statusLines. */
function pendingFlights(flights, {
  today = new Date().toISOString().slice(0, 10),
  days = 30,
  max = 5
} = {}) {
  return filter(flights, {
    days,
    noReport: true,
    today
  }).sort((a, b) => `${b.date} ${b.time}`.localeCompare(`${a.date} ${a.time}`)).slice(0, max);
}
export function pending(flights, {
  today = new Date().toISOString().slice(0, 10),
  days = 30,
  max = 5
} = {}) {
  return pendingFlights(flights, {
    today,
    days,
    max
  }).map(f => ({
    date: f.date,
    dep: f.dep,
    arr: f.arr,
    registration: f.reg,
    source: f.source === 'log' ? 'website' : String(f.network || f.source).toLowerCase(),
    handoff: handoffOf(f)
  }));
}

/** Texte d'une ligne d'état « CR à écrire » ×4 (fr, en, de, es), la formulation du cadre (frame/app.js). */
const STATUS_TX = ['CR à écrire pour le vol du {date} {dep}→{arr}', 'Report to write for the flight of {date} {dep}→{arr}',
  'Bericht zu schreiben für den Flug vom {date} {dep}→{arr}', 'Informe por escribir del vuelo del {date} {dep}→{arr}'
];
const LANGS = ['fr', 'en', 'de', 'es'];
/** Lignes d'état publiées pour le cadre (cache/flightlog/status.json, frame/INTEGRATION.md § 10.0) : une par vol sans
 *  compte rendu (pending : 30 jours, 5 au plus, du plus récent), texte prêt ×4 avec le jour dans l'écriture de la langue
 *  et l'heure en UTC quand elle est connue (« 23/10/2026 16:30Z » ; le journal du site : son jour, sans conversion),
 *  go #report?from=flightlog, news, et le passage vers report (handoff { to, family, values }). */
export function statusLines(flights, opts = {}) {
  return pendingFlights(flights, opts).map(f => {
    const p = {
        date: f.date,
        dep: f.dep,
        arr: f.arr,
        handoff: handoffOf(f)
      },
      m = /^(\d{4}-\d{2}-\d{2})(?: (\d{2}:\d{2})Z)?/.exec(f.whenZ || f.date || ''),
      day = l => m ? m[2] ? fmtDateZ(`${m[1]}T${m[2]}:00Z`, l) : fmtDateZ(`${m[1]}T00:00:00Z`, l).split(' ')[0] : p.date;
    return {
      text: LANGS.map((l, i) => STATUS_TX[i].replace('{date}', day(l)).replace('{dep}', p.dep || '?').replace('{arr}', p.arr ||
        '?')),
      go: '#report?from=flightlog',
      news: true,
      handoff: {
        to: 'report',
        ...p.handoff
      }
    };
  });
}

/** Minutes → « 1:35 » ; « — » sans valeur. */
export const hm = n => n == null ? '—' : `${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`;

/** CSV de la V2 (point-virgule, guillemets, BOM, fins de ligne CRLF) : head = libellés des sept colonnes, noCr =
 *  texte d'un vol sans CR. */
export function csv(list, head, noCr) {
  const q = v => `"${String(v ?? '').replace(/"/g, '""')}"`,
    rows = [head, ...list.map(f => [f.date, f.callsign, [f.type, f.reg].filter(Boolean).join(' '), [f.dep, f.arr].filter(Boolean).join(
        ' → '),
      f.block == null ? '' : hm(f.block), f.mission, f.crId || noCr
    ])];
  return '﻿' + rows.map(r => r.map(q).join(';')).join('\r\n');
}

// Famille de mission d'un vol sans CR (V2 defa_log.js) : texte de la mission, puis indicatif et type ; à défaut SPECIAL.
const FAMILY_RULES = [
  ['FIRE', /FEU|INCENDI|GAAR|FIRE|ECOPAGE|WATER ?BOMB|LARGAGE D.?EAU|FFS/],
  ['COMBAT', /\bBFM\b|\bACM\b|\bDACT\b|COMBAT|DOGFIGHT|\b[1-4] ?V ?[1-4]\b|PLASTRON|RED ?AIR/],
  ['SAR', /\bSAR\b|RECHERCHE|SAUVETAGE|RESCUE|TREUIL|HOIST/],
  ['HEMS', /MEDEVAC|EVASAN|SMUR|HEMS|SANITAIRE|SAMU|SECOURS/],
  ['AIRBORNE', /PARA|\bDROP\b|AEROLARG|LARGAGE|\bOAP\b/],
  ['MARITIME', /SURMAR|MARITIM|PATMAR|POLMAR|\bASM\b|ANTI ?SOUS/],
  ['COMMAND', /MASA|POLICE DU CIEL|AWACS|\bQRA\b|ALERTE|SURETE AERIENNE|GUET|RELAIS/],
  ['ISR', /\bRECO|RENSEIGNEMENT|\bISR\b|ROEM|ROIM/],
  ['LE', /DOUANE|GENDARMERIE|POLICE|SURVEILLANCE/],
  ['FI', /CALIBRATION|CONTROLE EN VOL|FLIGHT INSPECTION/],
  ['SURVEY', /PHOTO|\bLEVE|SCIENTIFIQUE|CARTO/],
  ['SOF', /FORCES SPECIALES|\bCOS\b|\bSOF\b/],
  ['HADR', /EVACUATION|HUMANITAIRE|HADR|RESSORTISSANT/],
  ['AAR', /RAVITAILL|\bAAR\b|REFUEL|TANKER|\bMRTT\b/],
  ['AIRLIFT', /TRANSPORT|LOGISTI|POSITION|CONVOY|FRET|\bPAX\b|RETOUR BASE|\bRTB\b|LIAISON/]
];
/** Famille d'un vol : règles sur le texte de la mission, puis indicatif et type d'appareil (V2 familyOf). */
export function familyOf(r) {
  const text = up(r.mission),
    rule = FAMILY_RULES.find(([, re]) => re.test(text));
  if (rule) return rule[0];
  const cs = up(r.callsign),
    type = up(r.type);
  if (/^(PELIC|PCAN|MILAN)/.test(cs) || /^(CL2T|DH8D)$/.test(type)) return 'FIRE';
  if (/^(DRAGO|SAMU|CHOUC)/.test(cs)) return 'HEMS';
  if (/^(K35R|K35E|C135|KC10|K46|KC46)$/.test(type)) return 'AAR';
  if (/^(A400|C130|C30J|A332|A330|CN35|C160|A310)$/.test(type) || /^(CTM|VANT|CVEX|RILLE)/.test(cs)) return 'AIRLIFT';
  if (/^(E3CF|E3TF)$/.test(type)) return 'COMMAND';
  return 'SPECIAL';
}

/** Valeurs du passage vers report (pilot/handoff.json) pour écrire le CR d'un vol : chemins de la mission V2. */
export function reportValues(f) {
  const v = {
    'metadata.date': f.date,
    'aircraft.0.callsign': f.callsign,
    'aircraft.0.type': f.type,
    'aircraft.0.registration': f.reg,
    'navigation.dep': f.dep,
    'navigation.arr': f.arr,
    'metadata.operationName': f.source === 'log' ? f.mission : ''
  };
  return Object.fromEntries(Object.entries(v).filter(([, x]) => x !== '' && x != null));
}

/** Ce que « Écrire le CR » d'un vol remet à report dans pilot/handoff.json, en plus de to / from / source / at / fresh :
 *  la famille proposée et les valeurs (reportValues). Une seule fonction pour le geste du module et pour l'entrée de
 *  cache/flightlog/pending.json, d'où le cadre peut écrire le même passage. */
export const handoffOf = f => ({
  family: f.family,
  values: reportValues(f)
});
