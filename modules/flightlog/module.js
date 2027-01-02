// V3 flightlog — « Mes vols » de l'appli Pilote, monté par le cadre (frame/SPEC.md § 3.2 ; modules/flightlog/SPEC.md,
// INTEGRATION.md). Les vols passés du pilote, une ligne par vol, du plus récent au plus ancien : ses comptes rendus
// (cr/reports/ de V3 et le registre V2 cr/missions.yaml), le journal du site (pilot/<trigramme>/site_log.json, écrit
// par le module website) et ses sessions IVAO / VATSIM (frame/lib/last_flight.js par ctx.net), sans doublon ; trois
// tuiles de totaux, période, recherche, « sans CR » ; un toucher déplie le détail et « Écrire le CR » / « Ouvrir le
// CR » (passage à report par pilot/handoff.json) ; export CSV dans « Plus ». Calcul pur dans model.js.
import {
  meta
} from './meta.js'; // SOG-0728 : la meta du module (littéraux, sans import), lue par le cadre sans ouvrir ce fichier
import * as F from './model.js';
import * as RP from './reports.js'; // SOG-0988 : les comptes rendus du dépôt, une lecture pour Mes vols et l'état des aéronefs
import * as FSV from '../aircraft/fleet_state_view.js'; // SOG-0988 : l'état des aéronefs, la vue commune à Flotte et à Mes vols
import {
  createTracks,
  drawTrackProfile,
  TRK_STYLE
} from './tracks_view.js';
import {
  keptTracks
} from '../stats/tracks.js'; // SOG-0869 : le trajet gardé d'un CR, sous la forme des trajets, pour le profil du débriefing // SOG-0993 : les trajets des vols mesurés, sur la carte du bloc (Mes vols seul)
import * as LF from '../../frame/lib/last_flight.js';
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne bouge ni le défilement ni la frappe
import {
  fmtZLocal
} from '../../frame/lib/time.js'; // heures en UTC (« 16:30Z »)
import {
  airlineText
} from '../../frame/lib/mission_categories.js'; // la compagnie d'un compte rendu, dite comme Réglages la dit (SOG-0181)
import * as DB from './debrief.js'; // SOG-0894 L2 : le débriefing d'un vol
import * as AC from '../stats/activity.js'; // SOG-1023 : le résumé des vols du bloc « Activité » (calcul de BUGS, pur)
import * as CV from '../aircraft/costs_view.js'; // SOG-0990 : le coût d'un vol de la compagnie, dans son détail
import {
  toKg
} from '../../frame/lib/fuel_units.js';
import {
  parseLandings
} from '../stats/landings.js';
import {
  fuelText
} from '../stats/fuel_text.js';
import {
  readTextFile
} from '../../frame/lib/csv.js';
import {
  fold,
  wireFolds
} from '../../frame/lib/fold.js'; // le pli de la suite (le bloc « Activité ») et son écouteur
import {
  plural
} from '../../frame/lib/plural.js'; // l'accord d'un nom avec son nombre (« et 1 autre », « et 2 autres »)
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition

export {
  meta
};

const VIEW = 'cache/flightlog/view.json',
  NET = 'cache/flightlog/network.json',
  PENDING = 'cache/flightlog/pending.json', // ancienne liste pour le cadre (§ 10.1) : retirée, remplacée par STATUS
  STATUS = 'cache/flightlog/status.json', // lignes d'état prêtes pour le cadre (frame/INTEGRATION.md § 10.0)
  HANDOFF = 'pilot/handoff.json';

// ---------------------------------------------------------------- textes [fr, en, de, es]
const TX = {
  title: meta.title,
  period: ['Période', 'Period', 'Zeitraum', 'Período'],
  periods: {
    7: ['7 jours', '7 days', '7 Tage', '7 días'],
    31: ['31 jours', '31 days', '31 Tage', '31 días'],
    365: ['1 an', '1 year', '1 Jahr', '1 año'],
    0: ['Tout', 'All', 'Alle', 'Todo']
  },
  find: ['Rechercher', 'Search', 'Suchen', 'Buscar'],
  noReport: ['Sans CR', 'Without report', 'Ohne Bericht', 'Sin informe'],
  noTimes: ['CR sans heures', 'Report without times', 'Bericht ohne Zeiten', 'Informe sin horas'],
  filtersKept: ['Filtres de la dernière visite : {l} — les retirer', 'Filters from the last visit: {l} — remove them',
    'Filter des letzten Besuchs: {l} — entfernen', 'Filtros de la última visita: {l} — quitarlos'
  ],
  tFlights: ['vols', 'flights', 'Flüge', 'vuelos'],
  tBlock: ['heures de bloc', 'block hours', 'Blockstunden', 'horas bloque'],
  tNoCr: ['sans CR', 'without report', 'ohne Bericht', 'sin informe'],
  // le bloc « Activité » (l'ergonome, 30 déc. 2026) : une conclusion que les tuiles ne disent pas, puis par mois (ou par année) et par aéronef
  act: ['Activité', 'Activity', 'Aktivität', 'Actividad'],
  // un nombre et son nom ne se séparent jamais (espace insécable, l'ergonome, 30 déc. 2026)
  actMost: ['Surtout sur {r}\u202f: {n}\u00a0vols sur {t}.', 'Mostly on {r}: {n}\u00a0flights out of {t}.',
    'Meist auf {r}: {n} von {t}\u00a0Flügen.',
    'Sobre todo en {r}: {n}\u00a0vuelos de {t}.'
  ],
  actOnly: ['Toujours sur {r}.', 'Always on {r}.', 'Immer auf {r}.', 'Siempre en {r}.'],
  actMonths: ['Ce mois-ci\u202f: {a}\u202f; le mois dernier\u202f: {b}.', 'This month: {a}; last month: {b}.',
    'Diesen Monat: {a}; letzten Monat: {b}.',
    'Este mes: {a}; el mes pasado: {b}.'
  ],
  actNone: ['aucun vol', 'no flight', 'kein Flug', 'ningún vuelo'],
  actLast: ['Dernier vol\u202f: {m}.', 'Last flight: {m}.', 'Letzter Flug: {m}.', 'Último vuelo: {m}.'],
  actOne: ['1\u00a0vol', '1\u00a0flight', '1\u00a0Flug', '1\u00a0vuelo'],
  actMany: ['{n}\u00a0vols', '{n}\u00a0flights', '{n}\u00a0Flüge', '{n}\u00a0vuelos'],
  actByMonth: ['Par mois', 'By month', 'Nach Monat', 'Por mes'],
  actByYear: ['Par année', 'By year', 'Nach Jahr', 'Por año'],
  actByCraft: ['Par aéronef', 'By aircraft', 'Nach Luftfahrzeug', 'Por aeronave'],
  // SOG-1023 (maquette validée par l'ergonome, 1er janv. 2027, et ses six changements) : par type, les touchers, les heures par mois, les exercices
  actByType: ['Par type', 'By type', 'Nach Muster', 'Por tipo'],
  // l'en-tête des colonnes : un « toucher » n'est jamais le complet (son vocabulaire du 10/12 : « le dernier est un complet »)
  actHHours: ['heures', 'hours', 'Stunden', 'horas'],
  actHTouch: ['touchers', 'touches', 'Aufsetzer', 'tomas'],
  actEx1: ['1\u00a0exercice\u202f: {t}.', '1\u00a0exercise: {t}.', '1\u00a0Übung: {t}.', '1\u00a0ejercicio: {t}.'],
  actEx: ['{n}\u00a0exercices\u202f: {t}.', '{n}\u00a0exercises: {t}.', '{n}\u00a0Übungen: {t}.', '{n}\u00a0ejercicios: {t}.'],
  actTouch1: ['1\u00a0toucher', '1\u00a0touch', '1\u00a0Aufsetzer', '1\u00a0toma'],
  actTouch: ['{n}\u00a0touchers', '{n}\u00a0touches', '{n}\u00a0Aufsetzer', '{n}\u00a0tomas'],
  actHours: ['Heures par mois', 'Hours by month', 'Stunden nach Monat', 'Horas por mes'],
  actChart: ['Heures par mois, de {a} à {b}', 'Hours by month, from {a} to {b}', 'Stunden nach Monat, von {a} bis {b}',
    'Horas por mes, de {a} a {b}'
  ],
  act12: ['Les douze derniers mois.', 'The last twelve months.', 'Die letzten zwölf Monate.', 'Los últimos doce meses.'],
  actTop1: ['{m} est le mois le plus volé\u202f: {h} en 1\u00a0vol.', '{m} is the busiest month: {h} in 1\u00a0flight.',
    '{m} ist der flugreichste Monat: {h} in 1\u00a0Flug.', '{m} es el mes con más vuelo: {h} en 1\u00a0vuelo.'
  ],
  actTop: ['{m} est le mois le plus volé\u202f: {h} en {n}\u00a0vols.', '{m} is the busiest month: {h} in {n}\u00a0flights.',
    '{m} ist der flugreichste Monat: {h} in {n}\u00a0Flügen.', '{m} es el mes con más vuelo: {h} en {n}\u00a0vuelos.'
  ],
  actCur: ['{m} est en cours.', '{m} is not over yet.', '{m} läuft noch.', '{m} está en curso.'],
  actExercises: ['Exercices', 'Exercises', 'Übungen', 'Ejercicios'],
  actExAll: ['Tous sur {r}.', 'All on {r}.', 'Alle auf {r}.', 'Todos en {r}.'],
  // une ligne d'exercice mène au débriefing de son vol (un autre écran) : son nom le dit à la lecture d'écran, son chevron à l'œil
  actExGo: ['{d}, {r}\u202f: débriefing du vol', '{d}, {r}: flight debriefing', '{d}, {r}: Flugnachbesprechung',
    '{d}, {r}: análisis del vuelo'
  ],
  // des atterrissages existent mais ne se lisent pas : une ligne le dit, jamais un silence (changement 6 de l'ergonome)
  actBadFile1: ['1\u00a0fichier d’atterrissage illisible', '1\u00a0unreadable landing file', '1\u00a0unlesbare Landedatei',
    '1\u00a0archivo de aterrizajes ilegible'
  ],
  actBadFile: ['{n}\u00a0fichiers d’atterrissage illisibles', '{n}\u00a0unreadable landing files', '{n}\u00a0unlesbare Landedateien',
    '{n}\u00a0archivos de aterrizajes ilegibles'
  ],
  actNoWhen1: ['1\u00a0vol sans heure UTC', '1\u00a0flight without a UTC time', '1\u00a0Flug ohne UTC-Zeit', '1\u00a0vuelo sin hora UTC'],
  actNoWhen: ['{n}\u00a0vols sans heure UTC', '{n}\u00a0flights without a UTC time', '{n}\u00a0Flüge ohne UTC-Zeit',
    '{n}\u00a0vuelos sin hora UTC'
  ],
  actUnread: ['{l}\u202f: leurs touchers ne sont pas comptés.', '{l}: their touches are not counted.',
    '{l}: ihre Aufsetzer werden nicht gezählt.',
    '{l}: sus tomas no se cuentan.'
  ],
  actAnd: [' et ', ' and ', ' und ', ' y '],
  actExLine: ['{t} et un complet', '{t} and a full stop', '{t} und eine Landung', '{t} y una completa'],
  actClear: ['Liste limitée à {l}\u202f: voir tous les vols', 'List limited to {l}: show all flights',
    'Liste auf {l} begrenzt: alle Flüge zeigen',
    'Lista limitada a {l}: ver todos los vuelos'
  ],
  empty: ['Aucun vol sur cette période.', 'No flight in this period.', 'Kein Flug in diesem Zeitraum.', 'Ningún vuelo en este período.'],
  more: ['Plus', 'More', 'Mehr', 'Más'],
  csv: ['Exporter (CSV)', 'Export (CSV)', 'Exportieren (CSV)', 'Exportar (CSV)'],
  refresh: ['Relire IVAO / VATSIM', 'Read IVAO / VATSIM again', 'IVAO / VATSIM neu lesen', 'Releer IVAO / VATSIM'],
  write: ['Écrire le CR', 'Write the report', 'Bericht schreiben', 'Escribir el informe'],
  open: ['Ouvrir le CR', 'Open the report', 'Bericht öffnen', 'Abrir el informe'],
  v2report: ['CR de la V2 (registre) : à ouvrir dans la suite complète.', 'V2 report (registry): open it in the full suite.',
    'V2-Bericht (Register): in der vollständigen Suite öffnen.', 'Informe V2 (registro): ábralo en la suite completa.'
  ],
  source: ['Source', 'Source', 'Quelle', 'Fuente'],
  sources: {
    cr: ['compte rendu', 'report', 'Bericht', 'informe'],
    log: ['journal du site', 'website log', 'Website-Flugbuch', 'diario del sitio'],
    net: ['réseau {n}', '{n} network', '{n}-Netz', 'red {n}']
  },
  time: ['Heure', 'Time', 'Uhrzeit', 'Hora'],
  aircraft: ['Aéronef', 'Aircraft', 'Luftfahrzeug', 'Aeronave'],
  mission: ['Mission', 'Mission', 'Einsatz', 'Misión'],
  notes: ['Remarques', 'Notes', 'Bemerkungen', 'Observaciones'],
  inFlight: ['en cours', 'in progress', 'laufend', 'en curso'],
  startedNow: ['En cours — démarré à {t}', 'In progress — started at {t}', 'Laufend — gestartet um {t}', 'En curso — iniciado a las {t}'],
  diverted: [' (déroutement)', ' (diverted)', ' (Ausweichlandung)', ' (desviado)'],
  cols: [
    ['Date', 'Date', 'Datum', 'Fecha'],
    ['Indicatif', 'Callsign', 'Rufzeichen', 'Indicativo'],
    ['Aéronef', 'Aircraft', 'Luftfahrzeug', 'Aeronave'],
    ['Route', 'Route', 'Route', 'Ruta'],
    ['Bloc', 'Block', 'Block', 'Bloque'],
    ['Mission', 'Mission', 'Einsatz', 'Misión'],
    ['CR', 'Report', 'Bericht', 'Informe']
  ],
  noCr: ['sans CR', 'no report', 'kein Bericht', 'sin informe'],
  offline: ['Hors ligne : le réseau n’a pas été relu.', 'Offline: the network was not read again.',
    'Offline: das Netz wurde nicht neu gelesen.',
    'Sin conexión: la red no se releyó.'
  ],
  // SOG-0894 L2 (Q-0376 : le dossier du poste par défaut, le choix à la main reste possible)
  landFile: ['Fichier d’atterrissages…', 'Landing file…', 'Landedatei…', 'Archivo de aterrizajes…'],
  landBad: ['Fichier d’atterrissages illisible : {e}', 'Unreadable landing file: {e}', 'Landedatei unlesbar: {e}',
    'Archivo de aterrizajes ilegible: {e}'
  ],
  relay: ['{n} n’est joignable que par le lanceur.', '{n} can only be reached through the launcher.',
    '{n} ist nur über den Starter erreichbar.',
    '{n} solo es accesible a través del lanzador.'
  ]
};

let S = null,
  VISIT = 0; // une visite par montage ou démontage : un montage quitté pendant sa première lecture se reconnaît

// Après chaque attente, une lecture dont l'écran a été quitté (S n'est plus celui du départ) s'arrête là : S est alors
// nul, ou celui d'une autre visite (G24).

/** Échappe un texte pour le HTML. */
const esc = globalThis.FrameEsc;
/** Texte d'une ligne [fr, en, de, es]. */
const tt = (row, v) => S.ctx.t(row, v);
/** Majuscules. */
const up = v => String(v ?? '').trim().toUpperCase();
/** Trigramme de l'identité (vide sans identité). */
const tri = () => up(S.ctx.identity.trigram);

// ---------------------------------------------------------------- sources
/** Les vols de tous les comptes rendus du dépôt (V3 et registre V2, reports.js), gardés dans S.cr pour l'état des aéronefs (SOG-0988) ;
 *  Mes vols n'en montre que les miens (auteur = moi, ou sans auteur noté). */
async function reportsAll() {
  const s = S,
    seq = s.crSeq = (s.crSeq || 0) + 1, // la lecture la plus récente seule devient s.cr (celle de l'état des aéronefs)
    all = await RP.crFlights(s.ctx, () => S === s);
  if (S === s && s.crSeq === seq) s.cr = all;
  return all;
}
/** Lignes du journal du site (pilot/<trigramme>/site_log.json, écrit par website) ; aucune sans trigramme. */
async function siteLog() {
  if (!tri()) return [];
  const doc = await S.ctx.data.get(`pilot/${tri()}/site_log.json`);
  return (doc?.entries || []).map(F.fromLog);
}
/** JSON d'une adresse par ctx.net de la visite `s` ; erreur { code } : offline, relay (lanceur nécessaire), http, left
 *  (écran quitté : les pages suivantes ne sont pas demandées). */
async function getJson(url, s) {
  const fail = code => Object.assign(new Error(code), {
    code
  });
  if (S !== s) throw fail('left');
  const r = await s.ctx.net.fetch(url, {
    headers: {
      accept: 'application/json'
    }
  });
  if (r.headers.get('x-sog-offline')) throw fail('offline');
  if (r.headers.get('x-sog-unreachable') || r.status === 401 || r.status === 403) throw fail('relay');
  if (!r.ok) throw fail('http');
  return r.json();
}
/** Sessions IVAO et VATSIM des 7 derniers jours (identifiants de l'identité), gardées deux minutes sur l'appareil ;
 *  loud : les échecs sont dits. */
async function network(loud = false) {
  const s = S,
    kept = (await s.ctx.data.get(NET)) || {},
    out = [];
  if (S !== s) return out;
  for (const [net, id, list] of [
      ['IVAO', s.ctx.identity.ivao, LF.ivaoFlights],
      ['VATSIM', s.ctx.identity.vatsim, LF.vatsimFlights]
    ]) {
    const vid = String(id || '').trim();
    if (!vid) continue;
    let got = kept[net]?.id === vid && Date.now() - Date.parse(kept[net].at) < 120000 && !loud ? kept[net].list : null;
    if (!got && s.ctx.net?.online?.() !== false) try {
      got = await list(url => getJson(url, s), vid);
      if (S !== s) return out;
      kept[net] = {
        id: vid,
        at: new Date().toISOString(),
        list: got
      };
    } catch (e) {
      if (S !== s) return out;
      if (loud) s.ctx.notify(e.code === 'offline' ? tt(TX.offline) : e.code === 'relay' ? tt(TX.relay, {
        n: net
      }) : `${net} : ${e.message}`, 'warn');
      got = kept[net]?.id === vid ? kept[net].list : null;
    }
    for (const fl of got?.flights || []) out.push(F.fromNetwork(fl, net));
  }
  await s.ctx.data.put(NET, kept, {
    policy: 'cache'
  });
  return out;
}
/** Vol démarré dans le carburant (current_flight.started) et pas encore rapporté (cache/report/started.json, écrit par
 *  le compte rendu à l'enregistrement) : { at, diverted, reg, callsign, type, dep, arr } ou null. */
async function startedFlight() {
  const s = S,
    cf = await s.ctx.data.get(`pilot/${s.ctx.identity?.trigram || 'ANON'}/current_flight.json`).catch(() => null),
    at = cf?.started?.at;
  if (S !== s || !at) return null;
  const done = (await s.ctx.data.get('cache/report/started.json').catch(() => null))?.done || [];
  if (done.includes(at)) return null;
  const a = cf.aircraft || {},
    r = cf.route || {};
  return {
    at,
    diverted: !!cf.started.diverted,
    reg: a.registration || '',
    callsign: a.callsign || '',
    type: a.type || '',
    dep: r.dep || '',
    arr: r.arr || ''
  };
}
/** Publie les lignes d'état des vols sans CR (F.statusLines, sur la règle de F.pending) dans cache/flightlog/status.json,
 *  lu et montré tel quel par le cadre (§ 10.0 : textes ×4 prêts, adresse, passage vers report) ; l'écriture n'a lieu que
 *  si les lignes ont changé (updated_at ne compte pas). L'ancien pending.json (§ 10.1) est retiré une fois. Les appels
 *  sont mis à la file : la comparaison se fait toujours avec la dernière valeur écrite. */
function publishStatus() {
  const s = S,
    lines = F.statusLines(s.flights || []),
    json = JSON.stringify(lines);
  s.pubQueue = (s.pubQueue || Promise.resolve()).then(async () => {
    if (!s.pendingGone) {
      await s.ctx.data.remove(PENDING).catch(() => {});
      s.pendingGone = true;
    }
    if (s.pubJson === undefined) {
      const had = await s.ctx.data.get(STATUS).catch(() => null);
      s.pubJson = Array.isArray(had?.lines) ? JSON.stringify(had.lines) : null;
    }
    if (s.pubJson === json) return;
    s.pubJson = json;
    await s.ctx.data.put(STATUS, {
      schema: 1,
      updated_at: new Date().toISOString().slice(0, 19) + 'Z',
      lines
    }, {
      policy: 'cache'
    });
  }).catch(() => {
    s.pubJson = undefined; // écriture manquée : la prochaine liste relit puis réécrit
  });
}
/** Lit les sources du device (CR, journal) puis le réseau ; la liste se redessine à chaque étape. */
async function load(loud = false) {
  const s = S,
    started = await startedFlight();
  if (S !== s) return;
  S.started = started;
  const [all, log] = await Promise.all([reportsAll(), siteLog()]);
  if (S !== s) return;
  const v3 = RP.byMe(all.v3, tri()),
    v2 = RP.byMe(all.v2, tri());
  S.base = [v3, v2, log];
  S.flights = F.merge(...S.base, S.net || []);
  S.airlines = await airlinesOf(v3);
  if (S !== s) return;
  render();
  fleetLoad(); // SOG-0988 : après la liste des vols, jamais devant
  // au premier passage d'un pilote avec IVAO / VATSIM, le réseau n'est pas encore lu : la liste publiée l'attend
  if (S.net || !(S.ctx.identity.ivao || S.ctx.identity.vatsim)) publishStatus();
  const net = await network(loud);
  if (S !== s) return;
  S.net = net;
  S.flights = F.merge(...S.base, S.net);
  render();
  publishStatus();
}

/** La compagnie de chaque ligne (SOG-0181), dite seulement quand plus d'une compagnie existe (hors « personnel », toujours là) ou que
 *  mes comptes rendus en portent plus d'une : code → texte (« SO Group · Escadrille SO ») ; null quand il n'y a rien à dire. Le nom
 *  et le genre sont ceux que le CR a enregistrés ; un CR d'avant sans nom prend celui que la compagnie porte aujourd'hui. */
async function airlinesOf(v3) {
  const s = S;
  let known = [];
  try {
    known = (await window.FrameData?.airlines?.()) || [];
  } catch {
    known = [];
  }
  if (S !== s) return null;
  const codes = new Set(v3.map(f => f.airline).filter(Boolean));
  if (known.filter(a => a?.code && a.code !== 'perso').length < 2 && codes.size < 2) return null;
  const lang = S.ctx.lang?.() || 'fr',
    out = new Map();
  for (const f of v3) {
    if (!f.airline || out.has(f.path)) continue;
    const k = known.find(a => a?.code === f.airline);
    out.set(f.path, airlineText({
      code: f.airline,
      name: f.airlineName || (typeof k?.name === 'string' ? k.name.slice(0, 60) : f.airline),
      kind: f.airlineKind
    }, lang));
  }
  return out;
}

// ---------------------------------------------------------------- écran
// placement seulement (primitives et jetons du cadre : frame/design/INTEGRATION.md) : trois tuiles sur une rangée,
// recherche qui prend la place, colonnes d'une ligne de vol (téléphone, puis écran large), détail sous sa ligne
const STYLE = `
[data-module="flightlog"] .f-tiles{grid-template-columns:repeat(3,minmax(0,1fr))}
[data-module="flightlog"] details.fl-act>summary,[data-module="flightlog"] details.fl-fleet>summary{flex-wrap:wrap;padding:12px 14px} /* « Activité » : sa conclusion sous son titre, lue replié, à distance des bords */
[data-module="flightlog"] details.fl-act[open]>summary,[data-module="flightlog"] details.fl-fleet[open]>summary{padding-bottom:0} /* déplié : la liste suit la phrase sans trou */
[data-module="flightlog"] .fl-actchip{margin-bottom:var(--sog-gap)} /* sa puce : l'espace des autres blocs avant le premier vol */
[data-module="flightlog"] .fl-act-say{flex-basis:100%;font-weight:400;margin-top:2px}
[data-module="flightlog"] .fl-act h3{font-size:var(--sog-size-s);margin:12px 0 4px;color:var(--sog-muted)}
[data-module="flightlog"] .fl-act ul{list-style:none;margin:0;padding:0}
[data-module="flightlog"] .fl-act li+li{border-top:1px solid var(--sog-border)}
[data-module="flightlog"] .fl-act-cols{display:grid;gap:0 32px}
@media (min-width:980px){[data-module="flightlog"] .fl-act-cols{grid-template-columns:1fr 1fr}}
[data-module="flightlog"] button.fl-act-row{display:grid;grid-template-columns:minmax(0,1fr) 3em 3.5em;gap:12px;align-items:center;width:100%;min-height:var(--sog-touch);padding:0 4px;border:0;border-radius:0;background:none;box-shadow:none;text-align:left;font:inherit;color:inherit}
[data-module="flightlog"] .fl-act-row .f-num{text-align:right;font-variant-numeric:tabular-nums} /* vols et heures calés au bord droit */
/* SOG-1023 (la maquette validée le 1er janv. 2027) : l'en-tête des colonnes, la colonne des touchers quand un exercice est retrouvé */
[data-module="flightlog"] .fl-act-hd{display:grid;grid-template-columns:minmax(0,1fr) 3em 3.5em;gap:12px;padding:0 4px 2px;color:var(--sog-muted);text-align:right}
[data-module="flightlog"] .fl-act-hd>span{font-size:var(--sog-size-s)} /* la taille aux mots seuls : les colonnes gardent la largeur de celles des lignes (em) */
[data-module="flightlog"] .fl-act-t .fl-act-hd,[data-module="flightlog"] .fl-act-t button.fl-act-row{grid-template-columns:minmax(0,1fr) 3em 3.5em 4.5em}
[data-module="flightlog"] .fl-act-lead{margin:0 0 8px}
[data-module="flightlog"] button.fl-act-ex{display:grid;grid-template-columns:5.5em 4.5em minmax(0,1fr) 1em;gap:8px;align-items:center;width:100%;min-height:var(--sog-touch);padding:0 4px;border:0;border-radius:0;background:none;box-shadow:none;text-align:left;font:inherit;color:inherit}
[data-module="flightlog"] .fl-act-one button.fl-act-ex{grid-template-columns:5.5em minmax(0,1fr) 1em}
[data-module="flightlog"] .fl-act-go{text-align:right;color:var(--sog-muted);font-size:1.2em} /* le chevron : la ligne mène au débriefing, un autre écran */
[data-module="flightlog"] .fl-act-chart{display:flex;align-items:flex-end;gap:6px;padding:0 4px;max-width:480px}
[data-module="flightlog"] .fl-act-bar{flex:1;min-width:0;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;max-width:72px}
[data-module="flightlog"] .fl-act-b{width:60%;min-height:1px;background:var(--sog-accent);border-bottom:1px solid var(--sog-text)}
[data-module="flightlog"] .fl-act-cur .fl-act-b{background:repeating-linear-gradient(135deg,var(--sog-accent) 0 4px,color-mix(in srgb,var(--sog-accent) 35%,var(--sog-surface)) 4px 8px)} /* le mois en cours, hachuré */
[data-module="flightlog"] .fl-act-v,[data-module="flightlog"] .fl-act-m{font-size:var(--sog-size-s);font-variant-numeric:tabular-nums;white-space:nowrap}
[data-module="flightlog"] .fl-act-m{color:var(--sog-muted);margin-top:4px;overflow:hidden;text-overflow:clip;max-width:100%}
[data-module="flightlog"] .fl-act-foot,[data-module="flightlog"] [data-actunread]{margin:12px 0 4px}
[data-module="flightlog"] button.fl-act-row[aria-pressed=true]{background:color-mix(in srgb, var(--sog-accent) 12%, var(--sog-surface));font-weight:600}
[data-module="flightlog"] .fl-chip{min-height:var(--sog-touch);border:1px solid var(--sog-accent);color:var(--sog-accent);background:transparent} /* filtres repris */
[data-module="flightlog"] .f-tools input[type=search]{flex:1;min-width:8em}
[data-module="flightlog"] .f-list .f-item{grid-template-columns:6.5em minmax(0,1fr) auto}
[data-module="flightlog"] .fl-day{min-width:0;white-space:normal} /* le jour en toutes lettres : « 28 de septiembre de 2030 » passe à la ligne dans sa colonne */
[data-module="flightlog"] .fl-mid{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
[data-module="flightlog"] .fl-co{display:block;color:var(--sog-muted);font-size:var(--sog-size-s);overflow:hidden;text-overflow:ellipsis} /* la compagnie du CR (SOG-0181) */
[data-module="flightlog"] .fl-detail{margin:0}
[data-module="flightlog"] .fl-t{display:block} /* l'heure de départ UTC, sous la date */
[data-module="flightlog"] .f-dot{margin-right:6px}
[data-module="flightlog"] .fl-now{display:flex;gap:10px;align-items:center;justify-content:space-between}
/* SOG-0894 L2 : le débriefing d'un vol (maquette v6) */
[data-module="flightlog"] .fl-db{display:grid;gap:12px;padding:4px 0 24px}
[data-module="flightlog"] .fl-db>p{margin:0}
[data-module="flightlog"] .fl-db h2{margin:0 0 6px}
[data-module="flightlog"] .fl-dbhead b{font-size:var(--sog-size-l,17px)}
[data-module="flightlog"] .fl-dbhead p{margin:2px 0}
[data-module="flightlog"] .fl-dbverdict{font-size:var(--sog-size-l,17px)}
[data-module="flightlog"] .fl-dbback,[data-module="flightlog"] .fl-dblink{min-height:var(--sog-touch)}
[data-module="flightlog"] .fl-dblink{border:0;background:none;padding:0;color:var(--sog-accent);text-decoration:underline;text-align:left}
[data-module="flightlog"] .fl-dbcurve{display:block;width:100%;height:64px;margin:0 0 4px;color:var(--sog-accent)}
[data-module="flightlog"] .fl-dbcurve text{font-size:11px;fill:var(--sog-muted)}
[data-module="flightlog"] .fl-dbtable{width:100%;font-variant-numeric:tabular-nums}
[data-module="flightlog"] .fl-dbtable td,[data-module="flightlog"] .fl-dbtable th{text-align:right;padding-left:3px;padding-right:3px;vertical-align:middle}
[data-module="flightlog"] .fl-dbtable td:first-child,[data-module="flightlog"] .fl-dbtable th:first-child{text-align:left;white-space:nowrap}
[data-module="flightlog"] .fl-dbrow{border:0;background:none;padding:0;min-height:var(--sog-touch);font:inherit;color:inherit;text-align:left;white-space:nowrap}
[data-module="flightlog"] .fl-dbland td{font-weight:600}
[data-module="flightlog"] .fl-dbprop{color:var(--sog-accent)}
[data-module="flightlog"] .fl-dbopen td{border-top:0;padding-top:0}
[data-module="flightlog"] .fl-dbopen .f-dl{margin:0 0 4px 1em}
[data-module="flightlog"] .fl-dbhow{margin:6px 0 0;font-size:var(--sog-size-s)}
[data-module="flightlog"] .fl-dbnone{margin:0}
[data-module="flightlog"] .fl-dbphases{margin-top:10px;--ph-TAXI:#c3a6f5;--ph-TAKEOFF:#ffd078;--ph-CLIMB:#63dfc2;--ph-CRUISE:#81b8ff;--ph-DESCENT:#efad7c;--ph-APPROACH:#ed95c0;--ph-LANDING:#ff9292}
[data-module="flightlog"] .fl-dbphases h3{margin:0 0 6px}
[data-module="flightlog"] .fl-dbband{display:flex;gap:2px;margin:4px 0}
[data-module="flightlog"] .fl-dbband>span{flex:1 1 44px;min-width:44px;min-height:44px;padding:2px;box-sizing:border-box;display:flex;flex-direction:column;justify-content:center;align-items:center;color:#111;font-size:13px;line-height:1.1;overflow:hidden}
[data-module="flightlog"] .fl-dbband small{font-size:11px}
[data-module="flightlog"] .fl-dbprof{margin:6px 0 0} /* sa taille : .trk-coupe (TRK_STYLE), celle des trajets */
[data-module="flightlog"] .fl-dbprofbox{margin-top:10px}
@media (min-width:980px){[data-module="flightlog"] .fl-dbph{width:auto;min-width:22em}} /* grand écran : le tableau ne s'étire pas (l'ergonome) */
[data-module="flightlog"] .fl-dbph td:first-child i{display:inline-block;width:.8em;height:.8em;margin-right:.4em;vertical-align:-.05em}
[data-module="flightlog"] [data-ph="TAXI"]:is(span),[data-module="flightlog"] .fl-dbph [data-ph="TAXI"] i{background:var(--ph-TAXI)}
[data-module="flightlog"] [data-ph="TAKEOFF"]:is(span),[data-module="flightlog"] .fl-dbph [data-ph="TAKEOFF"] i{background:var(--ph-TAKEOFF)}
[data-module="flightlog"] [data-ph="CLIMB"]:is(span),[data-module="flightlog"] .fl-dbph [data-ph="CLIMB"] i{background:var(--ph-CLIMB)}
[data-module="flightlog"] [data-ph="CRUISE"]:is(span),[data-module="flightlog"] .fl-dbph [data-ph="CRUISE"] i{background:var(--ph-CRUISE)}
[data-module="flightlog"] [data-ph="DESCENT"]:is(span),[data-module="flightlog"] .fl-dbph [data-ph="DESCENT"] i{background:var(--ph-DESCENT)}
[data-module="flightlog"] [data-ph="APPROACH"]:is(span),[data-module="flightlog"] .fl-dbph [data-ph="APPROACH"] i{background:var(--ph-APPROACH)}
[data-module="flightlog"] [data-ph="LANDING"]:is(span),[data-module="flightlog"] .fl-dbph [data-ph="LANDING"] i{background:var(--ph-LANDING)}
[data-module="flightlog"] .fl-file input{position:absolute;opacity:0;width:1px;height:1px}
@container (min-width: 850px){ /* SOG-0331 : 850 comme .f-cols du cadre, gardé quand la barre de gauche s'élargit à 1 100 px ; largeur du module (volet de la vue double compris), pas de la fenêtre */
  [data-module="flightlog"] .f-list .f-item{grid-template-columns:8.5em 9em 10em minmax(0,1fr) 5em minmax(0,1fr)}
}`;

/** Dessine la liste sans bouger le défilement (relectures des CR, du journal et du réseau). */
/** L'immatriculation d'un vol, clé du débit de sa fiche. */
const regKey = f => String(f?.reg || '').trim().toUpperCase().slice(0, 16);
/** Le débit de croisière de la fiche de l'appareil du vol, en kg/h (SOG-0894 L2, maquette v6) : par le registre du cadre
 *  (ctx.aerodb.aircraft() : resolve(immatriculation) → sheetId, sheets.get), lu une fois par immatriculation et par visite ;
 *  une fiche en kg ou en lb seulement (L et USG demandent une densité que cet écran n'a pas : rien n'est dit). Redessine. */
async function sheetFlowOf(f) {
  const reg = regKey(f),
    me = S;
  if (!reg || S.sheetKgH.has(reg)) return;
  S.sheetKgH.set(reg, null);
  try {
    const A = await S.ctx.aerodb?.aircraft?.(),
      r = A?.resolve ? await A.resolve(reg) : null,
      s = r?.sheetId && A.sheets?.get ? await A.sheets.get(r.sheetId) : null,
      v = s && (s.unit === 'kg' || s.unit === 'lb') ? toKg(+s.cruise?.fuelFlowPerHour, s.unit) : null;
    if (S !== me || !(v > 0 && v < 1e5)) return;
    S.sheetKgH.set(reg, v);
    if (S.debrief) render();
  } catch (e) {
    console.warn('flightlog: sheet flow', e);
  }
}

function render() {
  if (!S?.body) return;
  const held = FSV.heldMap(S.body); // la carte de l'état des aéronefs, gardée d'un dessin à l'autre (SOG-0988)
  keepScroll(S.body, renderBody);
  fleetMap(held);
}
/** Dessine les tuiles, les filtres, la liste et « Plus ». */
function renderBody() {
  const db = S.debrief && F.findByKey(S.flights || [], S.debrief);
  if (db) {
    S.body.innerHTML = DB.debriefHtml(db, DB.debriefOf(db, S.land.rows), {
      tt,
      esc,
      lang: S.ctx.lang?.() || 'fr',
      fuelText,
      open: S.dbOpen,
      sheetKgH: S.sheetKgH.get(regKey(db)) || null,
      wide: matchMedia('(min-width: 980px)').matches,
      phasesOpen: !!S.dbPhOpen
    });
    sheetFlowOf(db);
    // SOG-0869 : le profil d'altitude du trajet gardé, par le dessin des trajets de Mes vols (absent sans trajet : pas de canvas)
    const cv = S.body.querySelector('[data-dbprof]'),
      m = db.measured;
    if (cv && m?.track) {
      const tr = keptTracks([{
        flightId: m.flightId,
        registration: db.reg,
        icao: db.type,
        startUtc: m.startUtc,
        endUtc: m.endUtc,
        minutes: db.block,
        track: m.track
      }])[0];
      const s = S;
      // l'étiquette ne reste jamais seule : le dessin retire son canvas quand le profil est impossible, la boîte part avec lui
      const box = cv.closest('[data-dbprofbox]'),
        gone = () => cv.isConnected || box?.remove();
      if (tr) drawTrackProfile(cv, tr, () => S === s && S.body?.contains(cv)).then(gone, () => box?.remove());
      else box?.remove();
    }
    // la carte d'accueil du cadre (« Première fois ? … », frame/help/help.js) appartient à la liste : elle reste « jusqu'à ce que
    // l'écran change », et le débriefing en est un autre (l'ergonome, 11/12) ; déjà notée vue par le cadre, elle ne revient pas. Le
    // cadre la pose juste après l'élément du module (frame/app.js moduleHelp, el.after) : seule celle-là est retirée
    const me = S.body.closest('[data-module]'),
      w = me?.nextElementSibling;
    if (w?.matches('[data-welcome]')) w.remove();
    return;
  }
  const v = S.view,
    list = F.filter(S.flights || [], {
      days: +v.days,
      find: v.find,
      noReport: v.noReport
    }),
    tot = F.totals(list),
    // SOG-1023 : le bloc « Activité » lit le calcul de modules/stats (BUGS), sur la même liste que les tuiles, avec les touchers du poste
    act = AC.activityOf(list, {
      rows: S.land.rows.length ? S.land.rows : null,
      windowOf: DB.windowOf,
      keyOf: F.keyOf,
      now: new Date().toISOString().slice(0, 10) // la série des mois va jusqu'au mois de l'écran (les barres)
    }),
    wide = matchMedia('(min-width: 980px)').matches;
  S.shown = list;
  // le filtre d'Activité ne limite QUE la liste des vols (les tuiles et le bloc suivent la période et la recherche seules) ; sa ligne
  // disparue (période ou recherche changée, moins de deux vols), il s'en va
  if (S.act && (tot.flights < 2 || !actGroups(act).some(g => g.k === S.act))) S.act = '';
  const rows = S.act ? list.filter(actMatch(S.act)) : list;
  const row = f => {
    const k = F.keyOf(f),
      open = S.open === k,
      route = [f.dep, f.arr].filter(Boolean).join(' → ') || '—',
      dot = f.source === 'cr' ? '' : '<span class="f-dot" data-kind="warn" aria-hidden="true"></span>',
      // la compagnie du compte rendu, quand plus d'une existe (SOG-0181)
      co = f.source === 'cr' && S.airlines?.get(f.path) || '',
      coHtml = co ? `<span class="fl-co" data-flairline>${esc(co)}</span>` : '',
      // l'heure de départ en UTC quand la ligne la connaît (whenZ « AAAA-MM-JJ HH:MMZ » : CR aux heures UTC ou à l'heure UTC de son
      // plan, session réseau), sur sa propre ligne sous la date : la colonne de l'indicatif garde sa largeur ; rien sinon (CR sans
      // heures, ligne du journal du site dont la zone n'est pas connue) : une heure n'est jamais inventée
      z = /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}Z$/.test(f.whenZ || '') ? f.whenZ : '',
      day = z ? z.slice(0, 10) : f.date,
      when = `${esc(F.dayText(day, tt))}${z ? ` <span class="fl-t">${esc(z.slice(11))}</span>` : ''}`;
    return `<div data-key="${esc(k)}">
      <button type="button" class="f-item" aria-expanded="${open}">${wide ? `<span class="fl-day">${dot}${when}</span><span>${esc(f.callsign || '—')}</span><span>${esc([f.type, f.reg].filter(Boolean).join(' ') || '—')}</span><span class="fl-mid">${esc(route)}</span>${blockCell(f)}<span class="fl-mid">${coHtml}${esc(f.crId || f.mission || '')}</span>` : `<span class="fl-day">${dot}${when}</span><span class="fl-mid">${esc(f.callsign || '—')} · ${esc(route)}${coHtml}</span>${blockCell(f)}`}</button>
      ${open ? `<div class="f-card fl-detail"><dl class="f-dl">
        <dt>${esc(tt(TX.source))}</dt><dd>${esc(tt(TX.sources[f.source], { n: f.network || '' }))}${f.open ? ` (${esc(tt(TX.inFlight))})` : ''}</dd>
        <dt>${esc(tt(TX.time))}</dt><dd>${esc(f.whenZ || `${f.date} ${f.time}`)}</dd>
        <dt>${esc(tt(TX.aircraft))}</dt><dd>${esc([f.type, f.reg].filter(Boolean).join(' ') || '—')}</dd>
        <dt>${esc(tt(TX.mission))}</dt><dd>${esc(f.mission || f.family || '—')}</dd>
        ${f.notes ? `<dt>${esc(tt(TX.notes))}</dt><dd>${esc(f.notes)}</dd>` : ''}
        ${f.crId ? `<dt>${esc(tt(TX.cols[6]))}</dt><dd>${esc(f.crId)}</dd>` : ''}
        ${f.source === 'cr' ? CV.flightCostHtml(S.ctx, S.fs?.flightCostOf?.(f)) : ''}</dl>
        ${f.source === 'cr' ? f.path ? `<button type="button" class="primary" data-do="open">${esc(tt(TX.open))}</button>` : `<p class="f-muted">${esc(tt(TX.v2report))}</p>` : `<button type="button" class="primary" data-do="write">${esc(tt(TX.write))}</button>`}
        ${DB.hasMeasures(f, S.land.rows) ? `<button type="button" data-do="debrief">${esc(tt(DB.DX.entry))}</button>` : ''}
      </div>` : ''}</div>`;
  };
  S.body.innerHTML = `
    <div class="f-tiles"><div><b>${tot.flights}</b><span>${esc(tt(TX.tFlights))}</span></div><div><b>${F.hm(tot.blockMinutes)}</b><span>${esc(tt(TX.tBlock))}</span></div><div><b>${tot.noReport}</b><span>${esc(tt(TX.tNoCr))}</span></div></div>
    ${activityHtml(act, +v.days)}
    ${fleetHtml(wide)}
    ${S.kept ? `<div class="f-row"><button type="button" class="fl-chip" data-do="clearfilters" aria-label="${esc(tt(TX.filtersKept, { l: keptFilters() }))}" title="${esc(tt(TX.filtersKept, { l: keptFilters() }))}">${esc(keptFilters())} ✕</button></div>` : ''}
    <div class="f-tools"><select data-k="days" aria-label="${esc(tt(TX.period))}">${[7, 31, 365, 0].map(d => `<option value="${d}"${+v.days === d ? ' selected' : ''}>${esc(tt(TX.periods[d]))}</option>`).join('')}</select>
      <input type="search" data-k="find" value="${esc(v.find)}" placeholder="${esc(tt(TX.find))}" aria-label="${esc(tt(TX.find))}">
      <label class="f-check"><input type="checkbox" data-k="noReport"${v.noReport ? ' checked' : ''}>${esc(tt(TX.noReport))}</label></div>
    ${S.started ? `<div class="f-card f-accent fl-now"><div><b>${esc(tt(TX.startedNow, { t: fmtZLocal(S.started.at) }))}${S.started.diverted ? esc(tt(TX.diverted)) : ''}</b>
      <div class="f-muted">${esc([S.started.callsign, [S.started.type, S.started.reg].filter(Boolean).join(' '), [S.started.dep, S.started.arr].filter(Boolean).join(' → ')].filter(Boolean).join(' · '))}</div></div>
      <button type="button" class="primary" data-do="writeNow">${esc(tt(TX.write))}</button></div>` : ''}
    ${S.act ? `<div class="f-row fl-actchip" data-actchip><button type="button" class="fl-chip" data-do="actclear" aria-label="${esc(tt(TX.actClear, { l: actLabel(S.act) }))}" title="${esc(tt(TX.actClear, { l: actLabel(S.act) }))}">${esc(actLabel(S.act))} ✕</button></div>` : ''}
    <div class="f-list">${rows.map(row).join('') || `<p class="f-card f-muted">${esc(tt(TX.empty))}</p>`}</div>
    ${fold({ cls: 'f-card', key: 'more', open: S.moreOpen, title: tt(TX.more), body: `<div class="f-row">
      <button type="button" data-do="csv">${esc(tt(TX.csv))}</button><button type="button" data-do="refresh">${esc(tt(TX.refresh))}</button>
      <label class="f-btn fl-file">${esc(tt(TX.landFile))}<input type="file" accept=".csv,text/csv" data-landfile></label></div>` })}`;
}
/** Case du bloc : sa durée, ou « — » (un CR sans heures le dit en infobulle). */
function blockCell(f) {
  if (f.block != null) return `<span class="f-num">${F.hm(f.block)}</span>`;
  const t = f.source === 'cr' ? tt(TX.noTimes) : '';
  return `<span class="f-num"${t ? ` title="${esc(t)}" aria-label="${esc(t)}"` : ''}>—</span>`;
}
/** « mars 2031 » dans la langue de l'écran (un mois « AAAA-MM ») ; `month` : « long » ou « short » (« avr. »), sans l'année avec `bare`. */
const monthText = (k, month = 'long', bare = false) => new Intl.DateTimeFormat(S.ctx.lang?.() || 'fr', {
  month,
  ...(bare ? {} : {
    year: 'numeric'
  }),
  timeZone: 'UTC'
}).format(Date.UTC(+k.slice(0, 4), +k.slice(5, 7) - 1, 1));
/** « Mai » en tête de phrase : la première lettre en capitale (le français et l'espagnol écrivent les mois en minuscules). */
const monthHead = k => {
  const s = monthText(k, 'long', true);
  return s.charAt(0).toLocaleUpperCase(S.ctx.lang?.() || 'fr') + s.slice(1);
};
/** « 1 vol », « 5 vols ». */
const nFlights = n => n === 1 ? tt(TX.actOne) : tt(TX.actMany, {
  n
});
/** « 1 toucher », « 12 touchers » (un toucher n'est jamais le complet). */
const nTouch = n => tt(plural(S.ctx.lang?.() || 'fr', n, [TX.actTouch1, TX.actTouch]), {
  n
});
/** Un mois « AAAA-MM » décalé de `d` mois. */
const monthAdd = (k, d) => {
  const i = +k.slice(0, 4) * 12 + +k.slice(5, 7) - 1 + d;
  return `${Math.floor(i / 12)}-${String(i % 12 + 1).padStart(2, '0')}`;
};
/** Les années de l'activité, sommées depuis ses mois (du plus récent), chacune { year, flights, minutes, touchGo }. */
const yearsOf = act => [...act.byMonth.reduce((m, g) => {
  const y = g.month.slice(0, 4),
    x = m.get(y) || {
      year: y,
      flights: 0,
      minutes: 0,
      touchGo: 0
    };
  x.flights += g.flights;
  x.minutes += g.minutes;
  x.touchGo += g.touchGo;
  return m.set(y, x);
}, new Map()).values()].filter(g => g.flights).reverse();
/** Les mois de calendrier couverts par les vols, du premier au dernier (la série du calcul va, elle, jusqu'au mois de l'écran). */
const spanOf = act => {
  const l = act.byMonth.filter(g => g.flights);
  return l.length ? act.byMonth.indexOf(l.at(-1)) - act.byMonth.indexOf(l[0]) + 1 : 0;
};
/** Les lignes du bloc, dans l'ordre : par mois (au plus 12 mois de calendrier couverts par les vols, sinon par année), par aéronef, puis
 *  par type (SOG-1023) ; chacune { k : 'm:AAAA-MM' | 'y:AAAA' | 'a:IMMAT' | 't:TYPE', g : son groupe de activityOf (modules/stats/activity.js) }.
 *  Les mois sans vol ne sont pas listés. */
const actGroups = act => [...(spanOf(act) > 12 ? yearsOf(act).map(g => ({
  k: `y:${g.year}`,
  g
})) : act.byMonth.filter(g => g.flights).reverse().map(g => ({
  k: `m:${g.month}`,
  g
}))), ...act.byAircraft.map(g => ({
  k: `a:${g.reg}`,
  g
})), ...act.byType.map(g => ({
  k: `t:${g.type}`,
  g
}))];
/** Le libellé d'une ligne (et de sa puce) : le mois, l'année, l'immatriculation ou le type. */
const actLabel = k => k.startsWith('m:') ? monthText(k.slice(2)) : k.slice(2);
/** Un vol est-il de la ligne `k` ? */
const actMatch = k => f => k.startsWith('a:') ? f.reg === k.slice(2) : k.startsWith('t:') ? f.type === k.slice(2) : String(f.date || '')
  .startsWith(k.slice(2));
/** SOG-0988 : l'état des aéronefs de la compagnie, replié sous « Activité » (la vue de Flotte, fleet_state_view.js) ; rien tant qu'il n'est
 *  pas lu (il se dessine après la liste des vols) ou quand la flotte n'a aucun aéronef. */
function fleetHtml(wide) {
  if (!S.fs) return '';
  return fold({
    cls: 'f-card fl-fleet',
    attrs: {
      'data-fleet-block': true
    },
    key: 'fleet',
    open: S.fsOpen,
    head: `<span>${esc(tt(FSV.TX.title))}</span><span class="fl-act-say">${esc(FSV.summaryText(S.ctx, S.fs))}</span>`,
    body: FSV.stateHtml(S.ctx, S.fs, {
      wide,
      mapOpen: S.fsMapOpen
    })
  });
}
/** La carte du bloc, quand elle est à l'écran (bloc déplié ; au téléphone, sa ligne « Carte » dépliée) ; celle d'avant le dessin reprend sa place. */
function fleetMap(held = null) {
  const s = S;
  if (!s?.body) return;
  FSV.syncMap(s.body, s.ctx, s.fs, {
    held,
    alive: () => S === s,
    overlay: s.trk?.overlay || null,
    onPick: ad => {
      s.fsPick = FSV.pick(s.body, ad, {
        toggle: true
      }); // un second toucher de la même marque rend tout à sa place
    }
  });
  if (s.fsPick) FSV.pick(s.body, s.fsPick, {
    scroll: false
  }); // un redessin garde la marque et les lignes du terrain choisi surlignées, sans faire défiler la page
  if (s.fs) s.trk?.attach(s.body, s.fs); // SOG-0993 : le sélecteur avant la carte, la phrase, la liste et le profil après
}
/** L'état des aéronefs relu (comptes rendus lus par load, flotte de la compagnie courante, fiches) ; redessiné s'il change. */
async function fleetLoad() {
  const s = S;
  if (!s?.cr) return;
  // un numéro par lecture : une lecture plus ancienne qui finit après la neuve (la compagnie a changé entre-temps) ne remplace rien
  const seq = s.fsSeq = (s.fsSeq || 0) + 1,
    alive = () => S === s && s.fsSeq === seq,
    fs = await FSV.loadFleetState(s.ctx, {
      flights: [...s.cr.v3, ...s.cr.v2],
      bad: s.cr.bad,
      alive
    });
  if (!alive() || (!fs && !s.fs)) return; // rien avant, rien après : aucun redessin
  s.fs = fs;
  render();
}
/** Le bloc « Activité » sous les tuiles (l'ergonome, 30 déc. 2026 ; SOG-1023, sa maquette validée le 1er janv. 2027 et ses six changements) :
 *  caché sous deux vols (la liste dit déjà « un » ou « aucun ») ; replié, sa conclusion se lit sous son titre : l'aéronef le plus volé, les
 *  exercices et leurs touchers, puis, sur « 1 an » et « Tout », ce mois-ci et le mois dernier (« aucun vol » : le zéro est l'information ;
 *  les deux vides : le mois du dernier vol) ; déplié : les heures par mois (une phrase, puis au plus douze barres, sur « 1 an » et « Tout »),
 *  une liste par mois (ou par année), par aéronef et par type, une ligne chacune que le toucher pose en filtre de la liste des vols (un seul
 *  à la fois, un second toucher l'enlève), puis les exercices, chacun menant au débriefing de son vol. Un « toucher » n'est jamais le
 *  complet ; sans exercice retrouvé, ni colonne des touchers ni liste des exercices ; des atterrissages qui ne se lisent pas : une ligne. */
function activityHtml(act, days) {
  const tot = act.total;
  if (tot.flights < 2) return '';
  const lang = S.ctx.lang?.() || 'fr',
    top = act.byAircraft[0],
    say = [],
    last = act.byMonth.findLast(g => g.flights)?.month || '',
    long = days === 365 || days === 0,
    touch = tot.exercises > 0; // la colonne des touchers et la liste des exercices (changement 6 : rien sans exercice retrouvé)
  if (top) say.push(act.byAircraft.length === 1 && top.flights === tot.flights ? tt(TX.actOnly, {
    r: top.reg
  }) : tt(TX.actMost, {
    r: top.reg,
    n: top.flights,
    t: tot.flights
  }));
  if (touch) say.push(tt(plural(lang, tot.exercises, [TX.actEx1, TX.actEx]), {
    n: tot.exercises,
    t: nTouch(tot.touchGo)
  }));
  const now = new Date().toISOString().slice(0, 7),
    n = k => act.byMonth.find(g => g.month === k)?.flights || 0;
  if (long) {
    const a = n(now),
      b = n(monthAdd(now, -1));
    say.push(a || b ? tt(TX.actMonths, {
      a: a ? nFlights(a) : tt(TX.actNone),
      b: b ? String(b) : tt(TX.actNone)
    }) : tt(TX.actLast, {
      m: monthText(last)
    }));
  }
  const cell = v => `<span class="f-num">${v ? esc(String(v)) : ''}</span>`, // un zéro se tait (changement 1)
    line = ({
      k,
      g
    }) => `<li><button type="button" class="fl-act-row" data-do="actpick" data-act="${esc(k)}" aria-pressed="${S.act === k}"><span>${esc(k.startsWith('a:') ? [g.reg, g.type].filter(Boolean).join(' · ') : actLabel(k))}</span>${cell(g.flights)}<span class="f-num">${F.hm(g.minutes)}</span>${touch ? cell(g.touchGo) : ''}</button></li>`,
    head = `<li class="fl-act-hd" aria-hidden="true"><span></span><span>${esc(tt(TX.tFlights))}</span><span>${esc(tt(TX.actHHours))}</span>${touch ? `<span>${esc(tt(TX.actHTouch))}</span>` : ''}</li>`,
    list = (title, rows) => rows.length ? `<div><h3>${esc(title)}</h3><ul>${head}${rows.map(line).join('')}</ul></div>` : '',
    groups = actGroups(act),
    pick = p => groups.filter(x => x.k.startsWith(p));
  return fold({
    cls: `f-card fl-act${touch ? ' fl-act-t' : ''}`,
    attrs: {
      'data-activity': true
    },
    key: 'activity',
    open: S.actOpen,
    head: `<span>${esc(tt(TX.act))}</span><span class="fl-act-say">${esc(say.join(' '))}</span>`,
    body: `${long ? barsHtml(act, now) : ''}<div class="fl-act-cols">${list(tt(spanOf(act) > 12 ? TX.actByYear : TX.actByMonth), [...pick('m:'), ...pick('y:')])}
    ${list(tt(TX.actByCraft), pick('a:'))}${list(tt(TX.actByType), pick('t:'))}${touch ? exercisesHtml(act) : ''}</div>
    ${touch ? `<p class="f-muted fl-act-foot">${esc(tt(DB.DX.howTouch))}</p>` : ''}${unreadHtml(tot)}`
  });
}
/** Les heures par mois (changement 3) : une phrase avant la courbe (le mois le plus volé, le mois en cours, « les douze derniers mois »
 *  quand des vols plus anciens sont hors des barres), puis au plus douze barres jusqu'au mois de l'écran, les mois vides à zéro, le mois en
 *  cours hachuré ; au-delà de six barres, plus de valeur au-dessus de chacune (le tableau du dessous les donne) et le mois en une lettre
 *  (« avr. » ne tient plus sous douze barres au téléphone) ; un mois sans vol garde un trait, son zéro. */
function barsHtml(act, now) {
  const first = act.byMonth.find(g => g.flights)?.month;
  if (!first) return '';
  const from = first > monthAdd(now, -11) ? first : monthAdd(now, -11),
    months = [];
  for (let k = from; k <= now; k = monthAdd(k, 1)) months.push(act.byMonth.find(g => g.month === k) || {
    month: k,
    flights: 0,
    minutes: 0
  });
  if (months.length < 2) return '';
  const top = months.reduce((a, g) => g.minutes > a.minutes || (g.minutes === a.minutes && g.minutes > 0) ? g : a, months[0]),
    max = top.minutes || 1,
    values = months.length <= 6,
    say = [];
  if (first < from) say.push(tt(TX.act12));
  if (top.minutes) say.push(tt(plural(S.ctx.lang?.() || 'fr', top.flights, [TX.actTop1, TX.actTop]), {
    m: monthHead(top.month),
    h: F.hm(top.minutes),
    n: top.flights
  }));
  say.push(tt(TX.actCur, {
    m: monthHead(now)
  }));
  const bars = months.map(g => `<div class="fl-act-bar${g.month === now ? ' fl-act-cur' : ''}">${values ? `<span class="fl-act-v">${g.minutes ? F.hm(g.minutes) : ''}</span>` : ''}<span class="fl-act-b" style="height:${Math.round(g.minutes / max * 90)}px"></span><span class="fl-act-m">${esc(monthText(g.month, values ? 'short' : 'narrow', true))}</span></div>`).join('');
  return `<div data-actbars><h3>${esc(tt(TX.actHours))}</h3><p class="fl-act-lead">${esc(say.join(' '))}</p>
    <div class="fl-act-chart" role="img" aria-label="${esc(tt(TX.actChart, { a: monthText(from), b: monthText(now) }))}">${bars}</div></div>`;
}
/** Les exercices retrouvés (changements 4 et 5) : une phrase, puis une ligne par exercice, le plus récent d'abord ; la ligne mène au
 *  débriefing de son vol — un autre écran, d'où son chevron, quand les autres lignes du bloc limitent la liste. Tous sur un même aéronef,
 *  la phrase le nomme et la colonne de l'aéronef se retire (au téléphone, « 5 touchers et un complet » tient alors sur sa ligne). */
function exercisesHtml(act) {
  const l = act.exerciseList,
    regs = new Set(l.map(x => x.reg).filter(Boolean)),
    one = regs.size === 1 && l.every(x => x.reg),
    say = tt(plural(S.ctx.lang?.() || 'fr', l.length, [TX.actEx1, TX.actEx]), {
      n: l.length,
      t: nTouch(act.total.touchGo)
    }) + (one && l.length > 1 ? ` ${tt(TX.actExAll, { r: [...regs][0] })}` : '');
  return `<div data-actex><h3>${esc(tt(TX.actExercises))}</h3><p class="fl-act-lead">${esc(say)}</p><ul class="${one ? 'fl-act-one' : ''}">${l.map(x => {
    const d = F.dayText(x.date, tt);
    return `<li><button type="button" class="fl-act-ex" data-do="exopen" data-exkey="${esc(x.key)}" aria-label="${esc(tt(TX.actExGo, { d, r: x.reg || x.type }))}"><span>${esc(d)}</span>${one ? '' : `<span>${esc(x.reg || x.type)}</span>`}<span>${esc(tt(TX.actExLine, { t: nTouch(x.touchGo) }))}</span><span class="fl-act-go" aria-hidden="true">›</span></button></li>`;
  }).join('')}</ul></div>`;
}
/** Des atterrissages existent mais ne se lisent pas (changement 6) : UNE ligne le dit — des fichiers illisibles, des vols sans heure UTC
 *  (leurs touchers ne se cherchent pas) ; rien quand aucun fichier n'a été vu (aucune colonne, aucun bloc, aucun mot). */
function unreadHtml(tot) {
  const lang = S.ctx.lang?.() || 'fr',
    bad = S.land.bad || 0,
    seen = S.land.rows.length > 0,
    parts = [];
  if (bad) parts.push(tt(plural(lang, bad, [TX.actBadFile1, TX.actBadFile]), {
    n: bad
  }));
  if (seen && tot.noWhen) parts.push(tt(plural(lang, tot.noWhen, [TX.actNoWhen1, TX.actNoWhen]), {
    n: tot.noWhen
  }));
  return parts.length ? `<p class="f-muted" data-actunread>${esc(tt(TX.actUnread, { l: parts.join(tt(TX.actAnd)) }))}</p>` : '';
}
/** La puce du filtre d'Activité hors de la vue après le toucher : la page défile juste assez pour la montrer avec la première ligne de la
 *  liste (le bas de la vue : la barre d'onglets du téléphone, s'il y en a une) ; déjà en vue, rien ne bouge. */
function actReveal() {
  const chip = S.body.querySelector('[data-actchip]'),
    first = S.body.querySelector('.f-list > *');
  if (!chip) return;
  const top = chip.getBoundingClientRect().top,
    bottom = (first || chip).getBoundingClientRect().bottom,
    bar = document.querySelector('.f-tabbar')?.getBoundingClientRect(),
    head = document.querySelector('.f-head, header')?.getBoundingClientRect(),
    lo = bar && bar.height ? Math.min(innerHeight, bar.top) : innerHeight,
    hi = head && head.height && head.top <= 0 + 1 ? head.bottom : 0;
  let sc = chip.parentElement;
  for (; sc && sc !== document.body; sc = sc.parentElement) {
    const o = getComputedStyle(sc).overflowY;
    if ((o === 'auto' || o === 'scroll') && sc.scrollHeight > sc.clientHeight) break;
  }
  const by = bottom > lo ? Math.min(bottom - lo + 8, top - hi - 8) : top < hi ? top - hi - 8 : 0;
  if (by)(sc && sc !== document.body ? sc : document.scrollingElement).scrollBy(0, by);
}
/** Défauts des filtres (une visite neuve). */
const VIEW_DEFAULT = {
  days: 365,
  find: '',
  noReport: false
};
/** Filtres actifs repris d'une visite précédente : « 1 an · LFRS · Sans CR » ; vide s'ils sont ceux par défaut. */
function keptFilters() {
  const v = S.view;
  if (+v.days === VIEW_DEFAULT.days && !String(v.find || '').trim() && !v.noReport) return '';
  return [tt(TX.periods[+v.days] || TX.periods[365]), String(v.find || '').trim(), v.noReport ? tt(TX.noReport) : ''].filter(Boolean)
    .join(' · ');
}
/** Filtres : gardés sur l'appareil, liste redessinée. */
function onInput(e) {
  if (e.target.matches?.('[data-landfile]') && e.type === 'change') return landFile(e.target);
  const k = e.target.dataset?.k;
  if (!k) return;
  // la recherche agit à la sortie du champ, à Entrée ou à son ✕ (change, search), jamais à la touche (l'utilisateur, 24 déc. 2026 :
  // « Jamais rien pendant la frappe ») : ni liste, ni tuiles, ni écriture de la vue pendant la saisie
  if (e.target.type === 'search' && e.type === 'input') return;
  const v = e.target.type === 'checkbox' ? e.target.checked : e.target.value;
  if (e.type !== 'input' && S.view[k] === v) return; // Entrée puis la sortie du champ : la même valeur n'est posée qu'une fois
  S.kept = false; // filtres touchés dans cette visite : la puce des filtres repris s'en va
  S.view[k] = v;
  S.ctx.data.put(VIEW, S.view, {
    policy: 'cache'
  });
  render();
}
/** Gestes : déplier un vol, écrire ou ouvrir le CR, CSV, relire le réseau. */
async function onClick(e) {
  const b = e.target.closest('button');
  if (!b) return;
  const rowEl = b.closest('[data-key]'),
    key = rowEl?.dataset.key || (b.closest('[data-debrief]') ? S.debrief : null),
    f = key && F.findByKey(S.flights || [], key);
  if (rowEl && b.parentElement === rowEl) {
    S.open = S.open === rowEl.dataset.key ? null : rowEl.dataset.key;
    return render();
  }
  switch (b.dataset.do) {
    case 'clearfilters': // puce des filtres repris : retour aux filtres par défaut
      S.view = {
        ...VIEW_DEFAULT
      };
      S.kept = false;
      S.ctx.data.put(VIEW, S.view, {
        policy: 'cache'
      });
      return render();
    case 'actpick': // une ligne d'Activité : le filtre de la liste (un seul ; la même ligne touchée de nouveau l'enlève)
      S.act = S.act === b.dataset.act ? '' : b.dataset.act;
      render();
      if (S.act) actReveal();
      return;
    case 'exopen': // SOG-1023 : une ligne d'exercice ouvre le débriefing de son vol (comme « Débriefing du vol »)
      S.debrief = b.dataset.exkey;
      S.dbOpen = -1;
      S.body.scrollTop = 0;
      window.scrollTo?.(0, 0);
      return render();
    case 'actclear': // sa puce : tous les vols de la période et de la recherche
      S.act = '';
      return render();
    case 'writeNow': // le compte rendu propose d'abord le vol démarré (« Vol démarré à hh:mm »)
      location.hash = '#report?from=flightlog';
      return;
    case 'write':
      await S.ctx.data.put(HANDOFF, {
        to: 'report',
        from: 'flightlog',
        source: tt(TX.title),
        at: new Date().toISOString(),
        fresh: true,
        ...F.handoffOf(f) // { family, values } : le même objet que l'entrée de pending.json
      }, {
        policy: 'cache'
      });
      location.hash = '#report';
      return;
    case 'open':
      await S.ctx.data.put(HANDOFF, {
        to: 'report',
        from: 'flightlog',
        at: new Date().toISOString(),
        open: f.path
      }, {
        policy: 'cache'
      });
      location.hash = '#report';
      return;
    case 'csv': {
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([F.csv(S.shown, TX.cols.map(c => tt(c)), tt(TX.noCr))], {
        type: 'text/csv;charset=utf-8'
      }));
      a.download = `my_flights_${new Date().toISOString().slice(0, 10)}.csv`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      return;
    }
    case 'refresh':
      return load(true);
    case 'debrief': // SOG-0894 L2 : le débriefing du vol, à la place de la liste
      S.debrief = key;
      S.dbOpen = -1;
      S.body.scrollTop = 0;
      window.scrollTo?.(0, 0);
      return render();
    case 'dbback':
      S.debrief = null;
      return render();
    case 'dbtouch': // un toucher déplie son détail (un seul à la fois)
      S.dbOpen = S.dbOpen === +b.dataset.i ? -1 : +b.dataset.i;
      return render();
  }
}
/** SOG-0894 L2 : un fichier d'atterrissages choisi sur l'appareil (Q-0376 : le choix à la main reste possible) — lu par le lecteur
 *  commun (64 Mo au plus), ses touchers ajoutés à ceux du dossier du poste pour cette visite ; rien n'est gardé ni envoyé. */
async function landFile(input) {
  const s = S,
    file = input.files?.[0];
  input.value = '';
  if (!file) return;
  try {
    const rows = parseLandings(await readTextFile(file)).rows;
    if (S !== s) return;
    S.land.rows = [...S.land.rows, ...rows];
  } catch (e) {
    if (S !== s) return;
    S.land.bad++;
    S.ctx.notify(tt(TX.landBad, {
      e: String(e?.message || e).slice(0, 120)
    }), 'warn');
  }
  render();
}
/** SOG-0894 L2 : les fichiers d'atterrissages du dossier du poste, lus par le lanceur (travail stats/landings d'AeroDB) — les cinq
 *  plus récents, chacun lu par parseLandings (une entrée non fiable, bornée) ; sans lanceur, sans dossier ou sur un échec : rien. */
async function landingsLoad() {
  const s = S,
    job = async args => {
      try {
        const r = await s.ctx.launcher?.job?.('regen/job', {
          set: 'stats',
          verb: 'landings',
          args
        });
        return r?.result && typeof r.result === 'object' ? r.result : null;
      } catch {
        return null;
      }
    };
  if (typeof s.ctx.launcher?.job !== 'function') return;
  const st = await job({
    action: 'status'
  });
  if (S !== s || !st?.ok || !Array.isArray(st.files)) return;
  const names = st.files.filter(x => x && typeof x.name === 'string' && /^[A-Za-z0-9_. -]{1,120}\.csv$/.test(x.name)).sort((a, b) => (+b
    .mtime || 0) - (+a.mtime || 0)).slice(0, 5).map(x => x.name);
  const rows = [];
  let bad = 0; // SOG-1023 : un fichier qui ne se lit pas est compté, et le bloc « Activité » le dit (jamais un silence sur un échec)
  for (const name of names) {
    const r = await job({
      action: 'read',
      name
    });
    if (S !== s) return;
    if (!r?.ok || typeof r._text !== 'string') {
      bad++;
      continue;
    }
    try {
      rows.push(...parseLandings(r._text).rows);
    } catch {
      bad++; // un fichier illisible ne retire pas les autres
    }
  }
  if (!rows.length && !bad) return;
  S.land.rows = [...rows, ...S.land.rows];
  S.land.bad += bad;
  render();
}

export async function mount(el, ctx) {
  const visit = ++VISIT,
    view = await ctx.data.get(VIEW);
  if (visit !== VISIT) return; // quitté pendant la première lecture : rien n'est écrit ni suivi
  S = {
    el,
    ctx,
    flights: [],
    land: {
      rows: [],
      bad: 0 // SOG-1023 : les fichiers d'atterrissage qui ne se sont pas lus
    }, // SOG-0894 L2 : les touchers lus pour cette visite (jamais gardés)
    // SOG-0894 L2 : #flightlog?debrief=<clé> ouvre le débriefing de ce vol (le lien du compte rendu, SOG-0921)
    debrief: String(ctx.consume?.('debrief')?.debrief || '').slice(0, 120) || null,
    dbOpen: -1,
    sheetKgH: new Map(),
    view: {
      ...VIEW_DEFAULT,
      ...(view || {})
    }
  };
  S.kept = !!keptFilters(); // filtres d'une visite précédente : dits par une puce qui les retire
  const here = S;
  S.trk = createTracks(ctx, {
    alive: () => S === here
  }); // SOG-0993 : une fois par visite ; il ne lit un journal que quand la carte du bloc est à l'écran
  el.innerHTML = `<style>${STYLE}${FSV.FS_STYLE}${TRK_STYLE}${CV.FLIGHT_COST_STYLE}</style><h1>${esc(tt(TX.title))}</h1><div data-body></div>`;
  // titre : sur un téléphone l'en-tête du cadre porte celui du module (ctx.titled) ; le h1 reste alors pour les lecteurs
  // d'écran seulement (f-sr), et suit « frame-titled » (frame/INTEGRATION.md § 6)
  S.srTitle = () => el.querySelector(':scope > h1')?.classList.toggle('f-sr', !!ctx.titled);
  S.srTitle();
  window.addEventListener('frame-titled', S.srTitle);
  S.body = el.querySelector('[data-body]');
  // « ? » de l'en-tête : le chapitre au paragraphe de ce qui est affiché (un vol déplié, le vol en cours, sinon la liste)
  ctx.helpAnchor?.(() => S?.open ? 'flightlog-detail' : S?.started ? 'flightlog-current' : 'flightlog-list');
  S.body.addEventListener('input', onInput);
  S.body.addEventListener('change', onInput);
  S.body.addEventListener('search', onInput, true); // le ✕ et Entrée du champ de recherche (l'événement ne remonte pas)
  S.body.addEventListener('click', onClick);
  // le bloc « Activité » garde son état replié ou déplié d'un dessin à l'autre (le pli retenu du cadre)
  wireFolds(S.body, (key, open) => {
    if (key === 'activity') S.actOpen = open;
    if (key === 'dbphases') S.dbPhOpen = open; // SOG-0869 : le tableau des phases du débriefing
    if (key === 'more') S.moreOpen = open; // « Plus » ouvert le reste quand l'état des aéronefs arrive (SOG-0988)
    if (key === 'fleet') S.fsOpen = open;
    if (key === 'fs-map') S.fsMapOpen = open;
    if (key === 'fleet' || key === 'fs-map') fleetMap(); // la carte se monte quand elle vient à l'écran
  });
  // CR enregistrés ici ou reçus, journal du site réécrit par website : liste relue
  // le journal est sous le trigramme DE CE MOMENT : monté avant lui (les cartes de bienvenue d'un premier démarrage), l'écran écoutait pilot/ANON/ pour toujours ; le cadre dit le changement
  // (frame-owner) : l'abonnement repart sur le nouveau chemin et le journal est relu
  let logAt = `pilot/${tri() || 'ANON'}/site_log.json`,
    logOff = ctx.data.watch(logAt, () => load());
  S.owner = () => {
    const at = `pilot/${tri() || 'ANON'}/site_log.json`;
    if (!S || at === logAt) return;
    logOff();
    logAt = at;
    logOff = S.ctx.data.watch(at, () => load());
    load();
  };
  window.addEventListener('frame-owner', S.owner);
  // la flotte, ses défauts ou la compagnie courante changent : l'état des aéronefs est relu (SOG-0988)
  S.onAirline = () => fleetLoad();
  window.addEventListener('frame-data-airline', S.onAirline);
  S.stops = [ctx.data.watch('cr/', () => load()), ctx.data.watch('airline/', () => fleetLoad()), () => logOff(), () => window
    .removeEventListener('frame-owner', S.owner),
    () => window.removeEventListener('frame-data-airline', S.onAirline)
  ];
  render();
  landingsLoad();
  await load();
}

export function unmount() {
  VISIT++;
  if (!S) return;
  window.removeEventListener('frame-titled', S.srTitle);
  for (const f of S.stops || []) f?.();
  FSV.heldMap(S.body)?._fs?.stop(); // la carte de l'état des aéronefs et son fond à tuiles
  S.trk?.stop(); // SOG-0993 : les trajets
  S.body = null;
  S = null;
}
