// V3 aircraft — la LECTURE de l'état des aéronefs et le rendu de sa LIGNE (SOG-0988, découpé pour SOG-0992) : sans carte ni style, pour qui
// ne veut que l'état d'un aéronef (Carburant, sous l'aéronef choisi) comme pour la vue (fleet_state_view.js : Flotte et Mes vols). Les mots
// (TX) et le rendu de la ligne ne s'écrivent qu'ici. Le calcul est fleet_state.js ; rien n'est écrit.
//   loadFleetState(ctx, { flights, alive }) → état de toute la flotte (fleetState + libellés, signes, positions des terrains ; costOf(clé,
//     depuis) et flightCostOf(vol) : les coûts, fleet_costs.js) ; null sans aéronef
//   inFleet(ctx, reg) → la compagnie courante a-t-elle cet aéronef (ni retiré, ni absent) ? Une lecture de la flotte, aucune de cr/
//   currencyOf(settings) → la monnaie de la compagnie ou '' ; previewOf(ctx, aircraft, { flights }) → la ligne d'état d'un aéronef tel que l'éditeur le tient (SOG-0989)
//   stateOf(ctx, reg, { alive }) → { row, settings } | null : l'état d'UN aéronef ; la flotte d'abord, les comptes rendus (cr/) SEULEMENT s'il
//     est dans la flotte courante (un type seul, un aéronef hors flotte : null sans lire cr/) ; settings : les réglages de la compagnie courante
//   sayHtml(ctx, r, { wide, parts }) → la ligne d'état ; parts : les morceaux dits, parmi 'at', 'fuel', 'flown', 'due' (tous par défaut)
//   dayOf(ctx, date) → le jour comme la ligne l'écrit (« 12 juin », une seule forme à l'écran) ; dueText(ctx, due) → « révision dans 46 h »… ;
//   heldCtx(ctx) → le contexte réduit à ce que l'appareil TIENT (tout ou rien sur cr/reports/, jamais le dépôt) ; null si le cadre ne sait
//     pas le dire — à passer à stateOf (Carburant, Affecter)
//   LINE_STYLE : le style de la ligne, à poser par l'hôte
import '../../frame/lib/esc.js';
import {
  fleetState,
  fleetFileOf
} from './fleet_state.js';
import {
  normReg,
  fleetRead
} from './registry_read.js';
import {
  aircraftCosts,
  oneFlightCost
} from './fleet_costs.js';
import {
  fmtDur
} from '../../frame/lib/time.js';
import {
  kindOf
} from '../../frame/lib/airline.js';
import {
  dayText
} from '../flightlog/model.js'; // le jour tel que Mes vols l'écrit : une seule forme de date à l'écran
import {
  crFlights
} from '../flightlog/reports.js'; // les comptes rendus du dépôt, lus comme Mes vols les lit

const esc = globalThis.FrameEsc,
  NB = '\u00a0';

export const TX = {
  title: ['État des aéronefs', 'Aircraft status', 'Zustand der Luftfahrzeuge', 'Estado de las aeronaves'],
  onboard: ['{q} à bord', '{q} on board', '{q} an Bord', '{q} a bordo'],
  flown: ['{h} de vol', '{h} flown', '{h} Flugzeit', '{h} de vuelo'],
  checkIn: ['révision dans {n}\u00a0h', 'check due in {n}\u00a0h', 'Kleine Inspektion in {n}\u00a0h', 'revisión menor en {n}\u00a0h'],
  overhaulIn: ['grande révision dans {n}\u00a0h', 'overhaul due in {n}\u00a0h', 'Grundüberholung in {n}\u00a0h',
    'revisión general en {n}\u00a0h'
  ],
  checkLate: ['révision dépassée de {n}\u00a0h', 'check overdue by {n}\u00a0h', 'Kleine Inspektion {n}\u00a0h überfällig',
    'revisión menor superada en {n}\u00a0h'
  ],
  overhaulLate: ['grande révision dépassée de {n}\u00a0h', 'overhaul overdue by {n}\u00a0h', 'Grundüberholung {n}\u00a0h überfällig',
    'revisión general superada en {n}\u00a0h'
  ],
  // SOG-0989 : après un atterrissage dur déclaré, sans grande révision depuis
  overhaulHard: ['grande révision due (atterrissage dur du {d})', 'overhaul due (hard landing on {d})',
    'Grundüberholung fällig (harte Landung am {d})',
    'revisión general pendiente (aterrizaje duro del {d})'
  ],
  noCheck: ['aucune révision enregistrée', 'no check recorded', 'keine Inspektion erfasst', 'ninguna revisión registrada'],
  // ce qui est demandé et inconnu se DIT, discret (l'ergonome, 30 déc. 2026) ; un zéro, lui, se tait
  fuelUnknown: ['carburant inconnu', 'fuel unknown', 'Kraftstoff unbekannt', 'combustible desconocido'],
  noFlight: ['aucun vol enregistré', 'no flight recorded', 'kein Flug erfasst', 'ningún vuelo registrado'],
  noInterval: ['Sans intervalle de révision\u202f: {list}.', 'No check interval: {list}.', 'Ohne Inspektionsintervall: {list}.',
    'Sin intervalo de revisión: {list}.'
  ],
  site: ['(site)', '(website)', '(Website)', '(sitio)'],
  // un compte rendu illisible (passé par crFlights) : tout ou rien PAR AÉRONEF (l'ergonome, 30 déc. 2026) ; jamais le nom du fichier
  stale: ['un compte rendu illisible\u202f: état peut-être ancien', 'an unreadable report: state may be out of date',
    'ein unlesbarer Bericht: Zustand vielleicht veraltet', 'un informe ilegible: estado quizá desactualizado'
  ],
  bad1: ['1 compte rendu illisible\u202f: l\'état d\'un aéronef peut être ancien.',
    '1 unreadable report: the state of an aircraft may be out of date.',
    '1 unlesbarer Bericht: der Zustand eines Luftfahrzeugs kann veraltet sein.',
    '1 informe ilegible: el estado de una aeronave puede estar desactualizado.'
  ],
  badN: ['{n} comptes rendus illisibles\u202f: l\'état d\'un aéronef peut être ancien.',
    '{n} unreadable reports: the state of an aircraft may be out of date.',
    '{n} unlesbare Berichte: der Zustand eines Luftfahrzeugs kann veraltet sein.',
    '{n} informes ilegibles: el estado de una aeronave puede estar desactualizado.'
  ],
  // SOG-0989 : certains aéronefs ont un compteur d'acquisition, d'autres non : ceux-ci nommés (l'ergonome, 30 déc. 2026)
  fromReportsSome: ['Heures comptées sur les comptes rendus seuls\u202f: {list}.', 'Hours counted from reports only: {list}.',
    'Stunden nur aus den Berichten gezählt: {list}.', 'Horas contadas solo a partir de los informes: {list}.'
  ],
  fromReports: ['Heures comptées sur les comptes rendus seuls.', 'Hours counted from reports only.',
    'Stunden nur aus den Berichten gezählt.',
    'Horas contadas solo a partir de los informes.'
  ],
  map1: ['Carte · 1\u00a0terrain', 'Map · 1\u00a0aerodrome', 'Karte · 1\u00a0Flugplatz', 'Mapa · 1\u00a0aeródromo'],
  mapN: ['Carte · {n}\u00a0terrains', 'Map · {n}\u00a0aerodromes', 'Karte · {n}\u00a0Flugplätze', 'Mapa · {n}\u00a0aeródromos'],
  ac1: ['1\u00a0aéronef', '1\u00a0aircraft', '1\u00a0Luftfahrzeug', '1\u00a0aeronave'],
  acN: ['{n}\u00a0aéronefs', '{n}\u00a0aircraft', '{n}\u00a0Luftfahrzeuge', '{n}\u00a0aeronaves'],
  at1: ['{a} sur 1\u00a0terrain', '{a} at 1\u00a0aerodrome', '{a} auf 1\u00a0Flugplatz', '{a} en 1\u00a0aeródromo'],
  atN: ['{a} sur {n}\u00a0terrains', '{a} at {n}\u00a0aerodromes', '{a} auf {n}\u00a0Flugplätzen', '{a} en {n}\u00a0aeródromos'],
  mark: ['{ad}\u202f: {a}', '{ad}: {a}', '{ad}: {a}', '{ad}: {a}'],
  out: ['hors service', 'out of service', 'außer Dienst', 'fuera de servicio'], // le mot de Flotte (sa ligne le porte aussi)
  lateOne: ['{a} · {r}\u202f: {d}', '{a} · {r}: {d}', '{a} · {r}: {d}', '{a} · {r}: {d}'],
  lateN: ['{a} · {n}\u00a0révisions dépassées', '{a} · {n}\u00a0checks overdue', '{a} · {n}\u00a0Inspektionen überfällig',
    '{a} · {n}\u00a0revisiones superadas'
  ],
  mentions: ['Mentions du fond de carte', 'Map background credits', 'Quellen der Hintergrundkarte', 'Créditos del fondo de mapa']
};

/** Le signe d'une famille du catalogue : hélicoptère (H, autogire G), avion (terrestre, hydravion, amphibie) ; '' inconnue (jamais un
 *  avion par défaut : la marque est alors un point). */
const signOf = A => type => {
  const f = String(A?.classify?.(type)?.family || '');
  return f === 'H' || f === 'G' ? 'ac-helicopter' : 'LSA'.includes(f) && f ? 'ac-plane' : '';
};

/** La compagnie courante, sa flotte, ses réglages, le registre d'AeroDB ; null quand la flotte n'a aucun aéronef. */
async function readBase(ctx, alive) {
  let a = null;
  try {
    a = typeof window.FrameData?.airline === 'function' ? await window.FrameData.airline() : null;
  } catch {
    a = null;
  }
  if (!alive()) return null;
  const file = fleetFileOf(a?.root),
    root = file.slice(0, -'fleet.json'.length),
    // les réglages de la compagnie COURANTE : ceux que FrameData.airline() porte, sinon son settings.json
    [fleet, settings, A] = await Promise.all([ctx.data.get(file), a?.settings && typeof a.settings === 'object' ? a.settings : Promise
      .resolve()
      .then(() => ctx.data.get(`${root}settings.json`)).catch(() => null), Promise.resolve().then(() => ctx.aerodb?.aircraft?.()).catch(() => null)
    ]);
  if (!alive() || !Array.isArray(fleet?.aircraft) || !fleet.aircraft.length) return null;
  return {
    a,
    fleet: fleetRead(fleet), // une vue : un champ ni texte ni nombre écarté (Sécurisation, 30 déc. 2026)
    settings: settings && typeof settings === 'object' ? settings : null,
    A
  };
}
/** L'état des aéronefs `list` (de la flotte lue) d'après `flights` : fiches du registre, calcul, libellés et signes. */
async function compute(ctx, base, list, flights, alive) {
  const {
    a,
    settings,
    A
  } = base;
  // la fiche du type de chaque aéronef : celle que le registre d'AeroDB choisit (fiche nommée par la flotte, sinon celle du type)
  const sheets = new Map();
  await Promise.all(list.map(async x => {
    try {
      const r = await A?.resolve?.(x?.registration);
      if (r?.sheetId) sheets.set(x, await A.sheets.get(r.sheetId));
    } catch {
      // registre illisible : sans fiche, la révision ne dit rien
    }
  }));
  if (!alive()) return null;
  const who = {
      airline: typeof a?.code === 'string' ? a.code : '',
      personal: kindOf(a) === 'perso' || a?.code === 'perso',
      me: String(ctx.identity?.trigram || '')
    },
    st = fleetState({
      aircraft: list,
      flights,
      sheetOf: x => sheets.get(x) || null,
      defaults: settings?.maintenance?.defaults || null,
      ...who
    });
  st.reports = {
    flights,
    ...who
  }; // SOG-0993 : les trajets gardés se lisent sur les mêmes comptes rendus, pour les mêmes personnes
  // SOG-0990 : les coûts d'un aéronef sur une période, sur les mêmes vols, la même fiche et les mêmes réglages que son état (fleet_costs.js)
  st.costOf = (key, since) => {
    const x = list.find(y => y && typeof y === 'object' && y.state !== 'retired' && normReg(y.registration) === key);
    return x ? aircraftCosts({
      aircraft: x,
      flights,
      sheet: sheets.get(x) || null,
      settings,
      since,
      ...who
    }) : null;
  };
  // le coût d'UN vol de Mes vols (son détail), par la même règle ; null pour un vol que l'aéronef ne compte pas, hors flotte, ou quand la
  // compagnie courante est l'espace perso du pilote (ses vols perso n'ont pas de coût : l'ergonome, 30 déc. 2026)
  st.flightCostOf = f => {
    if (who.personal) return null;
    const key = normReg(f?.reg),
      x = key && list.find(y => y && typeof y === 'object' && y.state !== 'retired' && normReg(y.registration) === key);
    return x ? oneFlightCost({
      aircraft: x,
      flight: f,
      sheet: sheets.get(x) || null,
      settings,
      ...who
    }) : null;
  };
  const label = type => {
      const l = String(A?.label?.(type) ?? '').replace(/[\u0000-\u001f]/g, ' ').trim(),
        m = /^(.*\S)\s+\([A-Z0-9]{2,8}\)$/.exec(l);
      return m ? m[1].slice(0, 80) : '';
    },
    sign = signOf(A);
  for (const r of st.rows) {
    r.label = label(r.type);
    r.sign = sign(r.type);
  }
  return st;
}

/** L'état des aéronefs de la compagnie courante ; null quand sa flotte n'a aucun aéronef (le bloc ne se montre pas). `flights` : les vols
 *  de tous les comptes rendus (flightlog/reports.js crFlights, v3 et v2 réunis). */
export async function loadFleetState(ctx, {
  flights = [],
  bad = [],
  alive = () => true
} = {}) {
  const base = await readBase(ctx, alive),
    st = base && await compute(ctx, base, base.fleet.aircraft, flights, alive);
  if (!st || !alive()) return null;
  markStale(st, bad);
  st.reports.bad = bad;
  // un compte rendu illisible de l'aéronef (ou dont l'immatriculation ne se lit pas) manque à ses coûts : le total dit « au moins »,
  // la cause dit combien (Sécurisation, 30 déc. 2026), comme sa ligne d'état est marquée
  const costOf = st.costOf,
    badRegs = (Array.isArray(bad) ? bad : []).map(r => r ? normReg(r) : '');
  st.costOf = (key, since) => {
    const c = costOf(key, since),
      n = badRegs.filter(r => !r || r === key).length;
    if (c && n) {
      c.partial = true;
      c.missing = {
        ...c.missing,
        unread: n
      };
    }
    return c;
  };
  // la position de chaque terrain (index léger d'AeroDB) : un terrain inconnu de la base n'a pas de marque
  st.coords = new Map();
  await Promise.all(st.ads.map(async x => {
    const ad = await Promise.resolve().then(() => ctx.aerodb?.aerodromes?.({
      icao: x.ad
    })).then(l => l?.[0]).catch(() => null);
    if (Number.isFinite(+ad?.lat) && Number.isFinite(+ad?.lon)) st.coords.set(x.ad, {
      lat: +ad.lat,
      lon: +ad.lon
    });
  }));
  st.currency = currencyOf(base.settings);
  return alive() ? st : null;
}

/** Les comptes rendus illisibles `bad` (crFlights) sur l'état : la ligne d'un aéronef dont un compte rendu est illisible est marquée
 *  (`stale`), les autres ne changent pas ; ceux dont l'immatriculation ne se lit pas sont comptés (`staleUnknown`). */
function markStale(st, bad) {
  const regs = new Set((Array.isArray(bad) ? bad : []).filter(Boolean).map(r => normReg(r)));
  for (const r of st.rows) r.stale = regs.has(r.key);
  st.staleUnknown = (Array.isArray(bad) ? bad : []).filter(r => !r).length;
}

/** Une monnaie choisie par la compagnie : trois capitales (ISO 4217), sinon '' (jamais une monnaie supposée). */
export const currencyOf = settings => typeof settings?.currency === 'string' && /^[A-Z]{3}$/.test(settings.currency) ? settings.currency :
  '';

/** La ligne d'état d'un aéronef tel que l'éditeur le tient (SOG-0989 : ses évènements à enregistrer compris), d'après `flights` : la
 *  prochaine échéance que la ligne des changements dit avant « Enregistrer ». null sans flotte lisible ou écran quitté. */
export async function previewOf(ctx, aircraft, {
  flights = [],
  alive = () => true
} = {}) {
  const base = await readBase(ctx, alive),
    st = base && await compute(ctx, base, [aircraft], flights, alive);
  return st?.rows[0] && alive() ? st.rows[0] : null;
}

/** L'aéronef de la flotte lue dont l'immatriculation est `reg` (même identité que la flotte : normReg), pas retiré ; null sinon. */
const memberOf = (base, reg) => {
  const k = normReg(reg);
  return k && base?.fleet.aircraft.find(x => x && typeof x === 'object' && x.state !== 'retired' && normReg(x.registration) === k) ||
    null;
};
/** La compagnie courante a-t-elle cet aéronef ? Une lecture de la flotte, aucune des comptes rendus. */
export async function inFleet(ctx, reg, {
  alive = () => true
} = {}) {
  return !!memberOf(await readBase(ctx, alive), reg);
}
/** L'état d'UN aéronef : la flotte d'abord ; les comptes rendus (cr/) seulement s'il est dans la flotte courante ; { row, settings } (la ligne
 *  de fleetState, avec label et sign ; les réglages de la compagnie courante, pour fuel.density…) ou null (hors flotte, retiré, écran quitté). */
export async function stateOf(ctx, reg, {
  alive = () => true
} = {}) {
  const base = await readBase(ctx, alive),
    x = memberOf(base, reg);
  if (!x || !alive()) return null;
  const cr = await crFlights(ctx, alive);
  // un compte rendu illisible de CET aéronef, ou dont l'aéronef ne se lit pas : aucune ligne (Carburant n'écrit rien, ni « à ajouter »)
  if (!alive() || cr.bad.some(r => !r || normReg(r) === normReg(reg))) return null;
  const st = await compute(ctx, base, [x], [...cr.v3, ...cr.v2], alive);
  return st?.rows[0] && alive() ? {
    row: st.rows[0],
    settings: base.settings
  } : null;
}

/** Une quantité dans l'écriture de la langue (espaces de la langue entre les milliers). */
const qty = (ctx, v) => Number(v).toLocaleString({
  fr: 'fr-FR',
  en: 'en-GB',
  de: 'de-DE',
  es: 'es-ES'
} [ctx.lang?.() || 'fr'] || 'fr-FR', {
  maximumFractionDigits: 0
});
/** Ce que crFlights lit : le dossier des comptes rendus V3 et le registre V2. */
const FOLDER = 'cr/reports/',
  REGISTER = 'cr/missions.yaml';

/** TOUT OU RIEN (SOG-0992 ; l'ergonome, 30 déc. 2026) — déplacé de fuel/aircraft_state_ctl.js pour Affecter (missions). Le contexte de la page dont la couche de données ne sert que ce que l'appareil TIENT (jamais le dépôt) ; null quand la couche ne sait pas
 *  le dire. Sa liste des comptes rendus échoue quand l'appareil ne les tient pas TOUS à la révision de l'arbre ; sinon elle les garde, lus
 *  en une passe (heldDocs), le temps de cet appel. */
export function heldCtx(ctx) {
  const d = ctx?.data;
  if (typeof d?.heldDocs !== 'function' || typeof d?.holdsAll !== 'function' || typeof d?.read !== 'function') return null;
  let docs = null;
  return Object.create(ctx, {
    data: {
      value: {
        list: async prefix => {
          docs = prefix === FOLDER && await d.holdsAll(REGISTER) === true ? await d.heldDocs(FOLDER) : null;
          if (!docs) throw new Error('aircraft state: the reports are not all held');
          return [...docs.keys()].sort();
        },
        get: async path => docs?.has(path) ? docs.get(path) : (await d.read(path, {
          cached: true
        }))?.value ?? null
      }
    }
  });
}

/** Le jour d'une position, tel que la ligne l'écrit (la forme de Mes vols : une seule à l'écran). */
export const dayOf = (ctx, date) => dayText(date, row => ctx.t(row));

/** La ligne d'état d'un aéronef (le même rendu dans Flotte et dans Mes vols) : terrain et jour (« (site) » quand le site l'a placé), carburant
 *  à bord, heures de vol, prochaine révision (parts : ceux que l'hôte demande) ; l'inconnu se dit, discret ; un zéro se tait. */
export function sayHtml(ctx, r, {
  wide = false,
  parts = ['at', 'fuel', 'flown', 'due']
} = {}) {
  const want = new Set(parts);
  const t = (row, v) => ctx.t(row, v),
    bits = [];
  if (want.has('at') && r.at) bits.push(`${r.at.ad}, ${dayOf(ctx, r.at.date)}${r.at.site ? ` ${t(TX.site)}` : ''}`);
  const quiet = []; // les morceaux dits en texte discret : l'inconnu
  if (want.has('fuel') && r.fuel) bits.push(t(TX.onboard, {
    q: `${qty(ctx, r.fuel.value)}${NB}${r.fuel.unit}`
  }));
  else if (want.has('fuel')) quiet[bits.push(t(TX.fuelUnknown)) - 1] =
    true; // absent du dernier compte rendu, ou périmé (le site l'a placé ailleurs depuis)
  if (!want.has('flown')) {
    // les heures de vol ne sont pas demandées
  } else if (!r.counted && !r.acquired) quiet[bits.push(t(TX.noFlight)) - 1] = true; // aucun vol compté : à la place des heures
  else if (r.minutes > 0) bits.push(t(TX.flown, {
    h: fmtDur(r.minutes, {
      wholeHour: true
    }).replace(/ /g, NB)
  }));
  let due = '';
  if (!want.has('due')) {
    // la révision n'est pas demandée
  } else if (r.due?.none) due = `<span class="f-muted fs-quiet" data-due="none">${esc(t(TX.noCheck))}</span>`;
  else if (r.due) {
    const late = isLate(r.due);
    due = `<span class="${late ? 'fs-late' : ''}" data-due="${late ? 'late' : 'in'}">${esc(dueText(ctx, r.due))}</span>`;
  }
  if (r.stale) quiet[bits.push(t(TX.stale)) - 1] =
    true; // un compte rendu illisible de cet aéronef : sa ligne reste, dite peut-être ancienne
  return `<span class="fs-say" data-fs-state>${bits.map((b, i) => quiet[i] ? `<span class="f-muted fs-quiet">${esc(b)}</span>` : `<span>${esc(b)}</span>`).join('')}${due}</span>`;
}
/** « révision dans 46 h », « révision dépassée de 3 h » (grande révision de même) ; les heures arrondies à l'heure du dessus, 1 au moins. */
export function dueText(ctx, due) {
  if (due.hard) return ctx.t(TX.overhaulHard, {
    d: dayOf(ctx, due.hard)
  });
  const late = due.inH < 0,
    n = Math.max(1, Math.ceil(Math.abs(due.inH))),
    row = due.kind === 'overhaul' ? (late ? TX.overhaulLate : TX.overhaulIn) : late ? TX.checkLate : TX.checkIn;
  return ctx.t(row, {
    n
  });
}

/** Une révision à dire en orange : dépassée (avec un compteur), ou la grande révision due après un atterrissage dur. */
export const isLate = due => !!due && !due.none && (due.inH < 0 || !!due.hard);

/** Le style de la ligne d'état, posé par l'hôte dans son <style> (jetons du cadre) : ses morceaux côte à côte, la révision dépassée en orange. */
export const LINE_STYLE = `.fs-say{display:flex;flex-wrap:wrap;gap:0 12px;font-size:var(--sog-size-s)}
.fs-say .fs-late{color:var(--sog-warn);font-weight:600}`;
