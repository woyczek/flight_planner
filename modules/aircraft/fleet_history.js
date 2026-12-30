// V3 aircraft — l'HISTORIQUE d'un aéronef (SOG-0989, SPEC § 3 bis L6) : les évènements tapés dans Maintenance (acquisition, révision
// légère, grande révision, changement d'état), les atterrissages durs déclarés dans les comptes rendus, et ce qui s'en DÉDUIT à la
// lecture, jamais écrit : la grande révision due après un atterrissage dur, les vols en dérogation. Module ES PUR : aucune lecture, aucun
// texte d'interface ; les vols sont ceux de flightlog/model.js fromReport. L'écrivain de la flotte reste Maintenance (addEvent, removeEvent,
// stateEvent rendent un nouveau fichier ou un évènement ; l'écran écrit).
//   KINDS ; cleanEvent(e) → évènement borné | null ; eventsOf(a) → ses évènements lisibles, du plus ancien au plus récent
//   addEvent(file, reg, ev, { by, now }) → { file } | { refused: 'event' | 'acquisition' | 'aircraft' } ; removeEvent(file, reg, ev, { by, now })
//   stateEvent(before, after, { date, hours }) → l'évènement « état » d'un changement d'état, ou null
//   hardOf(flights) → les atterrissages durs déclarés [{ date, when, note, path }], du plus ancien au plus récent
//   openHard(hards, ev) → le dernier atterrissage dur qu'aucune grande révision n'a suivi, ou null
//   derogations({ ev, flights, startMin, sheet, defaults, hards }) → { n, since } : les vols partis au-delà d'un seuil (avec un compteur)
//     ou après un atterrissage dur sans grande révision depuis
import {
  normReg
} from './registry_read.js';

export const KINDS = ['acquisition', 'check', 'overhaul', 'state'];
const STATES = ['service', 'maintenance'];
const DAY = /^\d{4}-\d{2}-\d{2}$/;
const MAX_H = 200000; // un compteur d'heures au-delà ne se croit pas (entrée non fiable)
const MAX_EVENTS = 500; // un historique borné : le fichier de flotte reste lisible
// Sécurisation, 30 déc. 2026 : fleet.json est une entrée non fiable — un objet n'est JAMAIS converti (un `toString` posé par un pilote du
// dépôt levait, et l'état de toute la flotte avec) : un nombre ou un texte seulement, sinon l'évènement n'est pas lu.
/** Un nombre fini (un nombre, ou un texte qui en est un), sinon null (jamais 0 par défaut). */
const num = v => typeof v === 'number' ? Number.isFinite(v) ? v : null : typeof v === 'string' && v.trim() && Number.isFinite(+v) ? +v :
  null;
/** Un texte d'une ligne, sans caractère de contrôle, borné ; '' pour ce qui n'est pas un texte. */
const line = (v, n) => typeof v === 'string' ? v.replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, n) : '';
/** Un seuil en heures : > 0, sinon null. */
const every = v => {
  const n = num(v);
  return n !== null && n > 0 ? n : null;
};

/** Un évènement borné : nature connue, jour AAAA-MM-JJ, compteur de 0 à 200 000 h (au dixième) ; note d'une ligne (200) ; coût ≥ 0
 *  facultatif ; l'état (service, maintenance) pour un évènement « état ». null quand une de ces conditions manque (rien de rogné). */
export function cleanEvent(e) {
  if (!e || typeof e !== 'object' || !KINDS.includes(e.kind) || typeof e.date !== 'string' || !DAY.test(e.date)) return null;
  const h = num(e.hours);
  if (h === null || h < 0 || h > MAX_H) return null;
  if (e.kind === 'state' && !STATES.includes(e.state)) return null;
  const out = {
      kind: e.kind,
      date: String(e.date),
      hours: Math.round(h * 10) / 10
    },
    note = line(e.note, 200),
    cost = num(e.cost);
  if (e.kind === 'state') out.state = e.state;
  if (note) out.note = note;
  if (e.note !== undefined && e.note !== null && typeof e.note !== 'string') return null; // une note qui n'est pas un texte : rien de rogné
  if (e.cost !== undefined && e.cost !== null && e.cost !== '') {
    if (cost === null || cost < 0 || cost > 1e9) return null;
    out.cost = Math.round(cost * 100) / 100;
  }
  return out;
}

/** Les évènements lisibles d'un aéronef, du plus ancien au plus récent (un même jour : dans l'ordre du fichier). */
export function eventsOf(a) {
  return (Array.isArray(a?.events) ? a.events : []).slice(0, MAX_EVENTS).map(cleanEvent).filter(Boolean)
    .map((e, i) => [e, i]).sort((x, y) => x[0].date.localeCompare(y[0].date) || x[1] - y[1]).map(x => x[0]);
}

/** Le même évènement (nature, jour, compteur, note, coût) : la clé d'un retrait. */
const same = (x, y) => x.kind === y.kind && x.date === y.date && x.hours === y.hours && (x.note || '') === (y.note || '') && (x.cost ??
  null) === (y
  .cost ?? null) && (x.state || '') === (y.state || '');

/** L'aéronef `reg` du fichier (même identité que la flotte : normReg), et son rang. */
function find(file, reg) {
  const list = Array.isArray(file?.aircraft) ? file.aircraft : [],
    k = normReg(reg),
    i = k ? list.findIndex(a => a && typeof a === 'object' && normReg(a.registration) === k) : -1;
  return {
    list,
    i
  };
}
/** Le fichier avec l'aéronef de rang i remplacé par `a` ; les autres aéronefs et les champs inconnus gardés. */
function withAircraft(file, list, i, a, by, now) {
  return {
    ...file,
    schema: 2,
    aircraft: list.map((x, j) => j === i ? a : x),
    updated_at: now,
    by: line(by, 8) || file?.by || ''
  };
}

/** Un évènement ajouté à l'historique de `reg` : refusé (évènement mal formé, deuxième acquisition, aéronef absent) sans rien changer. */
export function addEvent(file, reg, ev, {
  by = '',
  now = new Date().toISOString()
} = {}) {
  const e = cleanEvent(ev);
  if (!e) return {
    refused: 'event'
  };
  const {
    list,
    i
  } = find(file, reg);
  if (i < 0) return {
    refused: 'aircraft'
  };
  const had = Array.isArray(list[i].events) ? list[i].events : [];
  if (e.kind === 'acquisition' && eventsOf(list[i]).some(x => x.kind === 'acquisition')) return {
    refused: 'acquisition'
  };
  if (had.length >= MAX_EVENTS) return {
    refused: 'event'
  };
  return {
    file: withAircraft(file, list, i, {
      ...list[i],
      events: [...had, e]
    }, by, now)
  };
}

/** Un évènement saisi retiré de l'historique de `reg` (le premier qui lui est égal) ; absent : null. */
export function removeEvent(file, reg, ev, {
  by = '',
  now = new Date().toISOString()
} = {}) {
  const e = cleanEvent(ev),
    {
      list,
      i
    } = find(file, reg);
  if (!e || i < 0) return null;
  const had = Array.isArray(list[i].events) ? list[i].events : [],
    j = had.findIndex(x => {
      const c = cleanEvent(x);
      return c && same(c, e);
    });
  if (j < 0) return null;
  return withAircraft(file, list, i, {
    ...list[i],
    events: had.filter((_, k) => k !== j)
  }, by, now);
}

/** L'état d'un aéronef : maintenance (schéma 2, ou schéma 1 `operational: false`), sinon en service ; retiré à part (un autre geste). */
const stateOf = a => a?.state === 'maintenance' || a?.operational === false ? 'maintenance' : 'service';
/** Le changement d'état d'un enregistrement (en service ↔ en maintenance) : l'évènement « état » à ajouter, daté du jour avec les heures
 *  du moment ; null sans changement, pour un aéronef neuf (before null) ou retiré. */
export function stateEvent(before, after, {
  date,
  hours
}) {
  if (!before || before.state === 'retired' || after?.state === 'retired' || stateOf(before) === stateOf(after)) return null;
  return cleanEvent({
    kind: 'state',
    state: stateOf(after),
    date,
    hours
  });
}

/** L'instant d'un vol, comparable comme texte : « AAAA-MM-JJTHH:MM ». */
const whenOf = f => {
  const m = /^(\d{4}-\d{2}-\d{2})(?:[ T](\d{2}:\d{2}))?/.exec(String(f?.whenZ || f?.date || ''));
  return m ? `${m[1]}T${m[2] || '00:00'}` : '';
};
/** Les atterrissages durs déclarés dans les vols (fromReport `hard`), du plus ancien au plus récent. */
export function hardOf(flights) {
  return (Array.isArray(flights) ? flights : []).filter(f => f?.hard && whenOf(f)).map(f => ({
    date: whenOf(f).slice(0, 10),
    when: whenOf(f),
    note: line(f.hard.note, 200),
    path: String(f.path || '')
  })).sort((x, y) => x.when.localeCompare(y.when));
}
/** Le dernier atterrissage dur qu'aucune grande révision n'a suivi (une grande révision du même jour ou d'après l'efface), ou null. */
export function openHard(hards, ev) {
  const last = (hards || []).at(-1) || null,
    over = (ev || []).filter(e => e.kind === 'overhaul').at(-1) || null;
  return last && !(over && over.date >= last.date) ? last : null;
}

/** Les vols en dérogation (L6) : au départ du vol, les heures depuis la dernière révision (légère ou grande ; une grande vaut les deux)
 *  atteignent le seuil de la fiche (sinon le défaut de la compagnie) — seulement quand un évènement de révision donne le compteur, jamais
 *  un dépassement inventé —, ou un atterrissage dur l'a précédé sans grande révision depuis. flights : ceux de l'aéronef comptés dans ses
 *  heures (après l'acquisition, une fois chacun), startMin : les minutes au compteur avant le premier. { n, since } (since : le jour du
 *  premier vol en dérogation, '' sans). */
export function derogations({
  ev = [],
  flights = [],
  startMin = 0,
  sheet = null,
  defaults = null,
  hards = []
} = {}) {
  const limits = ['check', 'overhaul'].map(kind => [kind, every(sheet?.maintenance?.[`${kind}EveryH`]) ?? every(defaults?.[`${kind}EveryH`])])
    .filter(x => x[1] !== null),
    list = [...flights].filter(f => whenOf(f)).sort((x, y) => whenOf(x).localeCompare(whenOf(y)));
  let min = Math.max(0, num(startMin) || 0),
    n = 0,
    since = '';
  for (const f of list) {
    const day = whenOf(f).slice(0, 10),
      h = min / 60,
      before = ev.filter(e => e.date <= day),
      late = limits.some(([kind, lim]) => {
        const done = before.filter(e => e.kind === kind || (kind === 'check' && e.kind === 'overhaul')).at(-1);
        return done ? h - done.hours >= lim : false;
      }),
      hard = openHard(hards.filter(x => x.when < whenOf(f)), before);
    if (late || hard) {
      n += 1;
      since ||= day;
    }
    min += num(f.block) > 0 ? num(f.block) : 0;
  }
  return {
    n,
    since
  };
}
