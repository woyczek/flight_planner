// V3 cpco — déplacer un vol dans la journée du Centre (SOG-1037) : le calcul pur. Ni page, ni lecture, ni écriture ; rien ne lève. La Semaine donne
// l'index lu, move_view.js dessine et fait enregistrer par Missions (assign_drafts.js saveMoves).
//
// On tire UN vol (le départ d'une mission, une astreinte, un convoyage). Ce qui part avec lui le suit, du même écart : l'équipage de la même mission à
// la même heure, leurs convoyages, et les autres pilotes d'un convoyage commun ; chacun se décoche. Un convoyage commun est UN vol : déplacé, il l'est
// dans l'affectation de tous ses pilotes, même décochés. Un convoyage tiré seul ne déplace que lui.
//
//   STEP → le pas, en ms (15 min, calé sur les quarts d'heure).
//   grab(doc, id, bar, day, now) → le geste g, ou null quand ce vol ne se tire pas. id : la mission ; bar : un vol de day.js daysOf ; day : le jour
//     montré. Ne se tirent pas : un vol parti, une mission sans pilote, ce qui n'est pas parti ce jour-là, et ce que l'enregistrement changerait
//     en plus de l'heure — il ne garde d'un convoyage et d'une fin d'astreinte que l'heure, sans la date : un convoyage 24 heures ou plus avant sa
//     mission, une astreinte de plus de 24 heures ou prête à une autre heure que le décollage, une ligne de convoyage qui ne dit pas comme la mission.
//     g : { id, main, day, now, by, off, flights: [{ key, p, at, end, ok, was, form }], ferries: [{ key, p, at, ok, serves, lines }] } ; by : le
//     déplacement en ms ; off : les clés décochées.
//   aimed(g, by)    → g déplacé de by : au quart d'heure, dans la journée, jamais avant maintenant, un convoyage toujours avant sa mission et à moins
//     de 24 heures d'elle. Près de l'heure de départ : 0.
//   late(g, now)    → l'heure a passé pendant que le déplacement attendait : un de ses vols est parti, ou le serait déjà ; il ne s'enregistre plus tel quel.
//   toggled(g, key) → g avec cette case changée, ou g tel quel quand elle ne peut pas l'être à cette heure (voir off dans choices).
//   choices(g)      → les cases : [{ key, p, ferry, from, to, on, lock }] ; ferry : un convoyage (p vide : sans convoyeur) ; lock : '' ou pourquoi la
//     case ne peut pas changer à cette heure, 'day' (un vol changerait de jour), 'ferry' (le convoyage partirait après sa mission, ou un jour avant) ou 'past' (un départ avant maintenant).
//   movedDoc(doc, g) → l'index tel qu'il serait, pour que la règle de la journée (day.js, drafts.js) le juge. Jamais écrit.
//   entriesOf(g)    → [{ was, form }] pour saveMoves : les affectations dont une heure change.
//   namesOf(g)      → { moved, told, shared, rdv } : les pilotes dont le vol change d'heure ; ceux à qui Missions montre « ordre
//     modifié » (jamais à un convoyeur : sa ligne n'a pas d'ordre de mission, il y lit la nouvelle heure) ; ceux, décochés, dont le convoyage commun se déplace quand même, [{ at, p, stays: l'heure de leur mission }] ; les rendez-vous à heure fixe que le
//     déplacement retire de l'ordre, [{ at, p: [pilotes] }].
//   laid(saved, next) → le jour à dessiner pendant le geste : { day, missions, todo, left }. Rien ne change de place tant que rien n'est
//     enregistré : les missions et les vols gardent leur rang ; dans todo, ce que le déplacement règle reste à sa ligne (settled), le nouveau vient
//     au bout ; left : ce qui resterait à régler.
// Le fichier des affectations est une entrée NON FIABLE : les lignes passent par editOf et listOf de Missions, les heures sont finies.
import {
  editOf,
  keyOf,
  listOf
} from '../missions/assign.js';
import {
  lineOf
} from '../missions/assigned.js'; // le rendez-vous, tel que le pilote le lit
import {
  triOf,
  midOf
} from '../../frame/lib/mission.js';
import {
  own
} from '../../frame/lib/untrusted.js';

const MIN = 6e4,
  DAY = 864e5;
export const STEP = 15 * MIN;

/** Une heure ISO en ms, à la minute ; NaN pour autre chose. */
const at0 = v => typeof v === 'string' ? Math.floor(Date.parse(v) / MIN) * MIN : NaN;
const iso = at => new Date(at).toISOString();
const list = doc => {
  const l = own(doc, 'assignments');
  return Array.isArray(l) ? l : [];
};

/** Les lignes en vigueur d'une mission qui font foi : la première de chaque clé, celle que Missions remplace (assign.js withLine), d'un vol ou d'un
 *  convoyage. Un doublon plus bas ou un rôle inventé n'est l'affectation de personne. */
function counted(doc, id) {
  const seen = new Set(),
    mission = midOf(id);
  return list(doc).filter(l => {
    try {
      if (midOf(own(l, 'mission')) !== mission) return false;
      const k = keyOf(l);
      if (seen.has(k)) return false;
      seen.add(k);
      return [undefined, '', 'mission', 'convoyage'].includes(own(l, 'role')) && own(l, 'status') !== 'annulée' && !!triOf(own(l,
        'pilot'));
    } catch {
      return false; // un champ qui n'est pas un texte
    }
  });
}
const isFerry = l => own(l, 'role') === 'convoyage';

/** Les vols et les convoyages d'une mission (voir l'en-tête) ; ok : l'enregistrement n'en changerait que l'heure. */
function flightsOf(doc, id) {
  const mine = {
      assignments: counted(doc, id)
    },
    refs = listOf(mine, id),
    convoys = refs.filter(r => r.role === 'convoyage').map(r => ({
      p: r.tri,
      serves: r.forPilot || r.tri,
      at: at0(r.takeoff)
    })),
    flights = [],
    ferries = new Map();
  for (const ref of refs) {
    if (ref.role === 'convoyage') continue;
    const twice = flights.find(f => f.p === ref.tri);
    if (twice) twice.ok = false; // deux affectations du même pilote à la même mission : laquelle déplacer ?
    const e = twice ? null : editOf(mine, ref);
    if (!e) continue;
    const alert = own(e.was, 'alert'),
      leg = own(e.was, 'ferry'),
      has = e.form.ferry === 'on',
      at = at0(`${e.form.date}T${e.form.time}:00Z`),
      ready = at0(own(alert, 'ready_at_utc')),
      end = e.form.standby ? at0(own(alert, 'window_end_utc')) : NaN,
      out = has ? at0(own(leg, 'takeoff')) : NaN,
      p = e.form.ferryPilot,
      flight = {
        key: `f:${ref.tri}`,
        p: ref.tri,
        at,
        end,
        was: e.was,
        form: e.form,
        ok: Number.isFinite(at) && (!e.form.standby || (ready === at && end > at && end - at <= DAY)) && (!has || (out < at && at - out <
          DAY)) && convoys.every(c => c.serves !== ref.tri || (has && c.p === p && c.at === out))
      };
    flights.push(flight);
    if (!has) continue;
    // un convoyeur partagé n'a qu'une ligne : un seul convoyage, qui sert plusieurs pilotes
    const key = p ? `r:${p}` : `r:~${ref.tri}`,
      r = ferries.get(key) || {
        key,
        p,
        at: out,
        ok: true,
        serves: []
      };
    r.ok = r.ok && r.at === out;
    r.serves.push(flight.key);
    ferries.set(key, r);
  }
  // un convoyage qui ne se déplacerait pas retient tous ses pilotes : aucun ne part sans un mot en le laissant derrière. Il ne se déplace pas quand la
  // ligne de son convoyeur nomme un pilote qu'il n'amène pas : Missions ne l'écrirait pas.
  for (const r of ferries.values()) {
    const served = flights.filter(f => r.serves.includes(f.key));
    if (r.ok && served.every(f => f.ok) && convoys.every(c => !r.p || c.p !== r.p || served.some(f => f.p === c.serves))) continue;
    r.ok = false;
    for (const f of served) f.ok = false;
  }
  return {
    flights,
    ferries: [...ferries.values()]
  };
}

/** Ce qui suit le vol tiré : { on, seen } — ce qui bouge, et ce qui a sa case, cochée ou non. L'équipage de la même heure ; les convoyages d'un vol
 *  qui bouge ; les autres pilotes d'un convoyage qui bouge. Ce qui ne bouge pas n'entraîne rien ; un convoyage tiré seul non plus. */
function follow(g, off = g.off) {
  const on = new Set([g.main]),
    seen = new Set(),
    offer = x => {
      if (!x.ok || x.at < g.now || seen.has(x.key) || x.key === g.main) return;
      seen.add(x.key);
      if (!off.has(x.key)) on.add(x.key);
    };
  for (let n = -1; !g.main.startsWith('r:') && n !== seen.size;) {
    n = seen.size;
    for (const f of g.flights)
      if (f.at === g.at || g.ferries.some(r => on.has(r.key) && r.serves.includes(f.key))) offer(f);
    for (const r of g.ferries)
      if (r.serves.some(k => on.has(k))) offer(r);
  }
  return {
    on,
    seen
  };
}
const moving = (g, off) => follow(g, off).on;

/** Jusqu'où l'on peut déplacer, [min, max] chacun — past : rien avant maintenant ; day : aucun vol ne change de jour ; ferry : l'ordre des convoyages
 *  et des missions. */
function limits(g, off) {
  const on = moving(g, off),
    past = [-Infinity, Infinity],
    day = [g.day - g.at, g.day + DAY - STEP - g.at],
    ferry = [-Infinity, Infinity];
  for (const x of [...g.flights, ...g.ferries])
    if (on.has(x.key)) past[0] = Math.max(past[0], g.now - x.at);
  for (const f of g.flights) {
    if (!on.has(f.key) || f.at === g.at) continue;
    const start = Math.floor(f.at / DAY) * DAY - f.at;
    day[0] = Math.max(day[0], start);
    day[1] = Math.min(day[1], start + DAY - MIN);
  }
  for (const r of g.ferries)
    for (const f of g.flights) {
      if (!r.serves.includes(f.key) || on.has(r.key) === on.has(f.key) || !(f.at > r.at)) continue;
      const gap = f.at - r.at; // le convoyage part avant sa mission, à moins de 24 heures d'elle
      if (on.has(f.key)) {
        ferry[0] = Math.max(ferry[0], MIN - gap);
        ferry[1] = Math.min(ferry[1], DAY - MIN - gap);
      } else {
        ferry[0] = Math.max(ferry[0], gap - DAY + MIN);
        ferry[1] = Math.min(ferry[1], gap - MIN);
      }
    }
  return {
    ferry,
    past,
    day
  };
}
/** Ce qui s'oppose à ce déplacement : 'ferry', 'past', 'day', ou ''. */
const against = (m, by) => ['ferry', 'past', 'day'].find(k => by < m[k][0] || by > m[k][1]) || '';

/** Voir l'en-tête. */
export function grab(doc, id, bar, day, now = Date.now()) {
  if (!midOf(id) || !(bar?.from >= now) || !(bar.from >= day && bar.from < day + DAY)) return null;
  const {
    flights,
    ferries
  } = flightsOf(doc, id),
    ferry = bar.kind === 'ferry' || bar.kind === 'noferry',
    main = ferry ? ferries.find(r => r.key === (bar.p ? `r:${bar.p}` : `r:~${bar.served}`)) : ['mission', 'standby'].includes(bar.kind) ?
    flights.find(f => f.p === bar.p) : null;
  return main?.ok && main.at === Math.floor(bar.from / MIN) * MIN ? {
    id,
    main: main.key,
    p: main.p,
    at: main.at,
    day,
    now,
    by: 0,
    off: new Set(),
    flights,
    ferries
  } : null;
}

/** Voir l'en-tête. */
export function aimed(g, by) {
  const m = Object.values(limits(g, g.off)),
    lo = Math.max(...m.map(x => x[0])),
    hi = Math.min(...m.map(x => x[1])),
    want = g.at + Math.min(hi, Math.max(lo, by));
  let to = Math.round(want / STEP) * STEP;
  if (to - g.at > hi) to = Math.floor((g.at + hi) / STEP) * STEP;
  if (to - g.at < lo) to = Math.ceil((g.at + lo) / STEP) * STEP;
  const moved = Number.isFinite(by) && Math.abs(by) >= STEP / 2 && to - g.at <= hi && to - g.at >= lo ? to - g.at : 0;
  return {
    ...g,
    by: moved
  };
}

/** Voir l'en-tête. */
export function late(g, now = Date.now()) {
  const x = {
    ...g,
    now
  };
  return [...moving(g)].join() !== [...moving(x)].join() || !!against(limits(x, x.off), g.by);
}

const without = (g, key) => {
  const off = new Set(g.off);
  if (!off.delete(key)) off.add(key);
  return off;
};
/** Pourquoi cette case ne peut pas changer à cette heure ; '' : elle le peut. */
const lockOf = (g, key) => against(limits(g, without(g, key)), g.by);

/** Voir l'en-tête. */
export const toggled = (g, key) => lockOf(g, key) ? g : {
  ...g,
  off: without(g, key)
};

/** Voir l'en-tête. */
export function choices(g) {
  const {
    on,
    seen
  } = follow(g),
    row = (x, ferry) => ({
      key: x.key,
      p: x.p,
      ferry,
      from: x.at,
      to: x.at + g.by,
      on: on.has(x.key),
      lock: lockOf(g, x.key)
    });
  return [...g.flights.filter(f => seen.has(f.key)).map(f => row(f, false)),
    ...g.ferries.filter(r => seen.has(r.key)).map(r => row(r, true))
  ];
}

/** Les heures d'une affectation après le geste : { at, end, out } en ms (out : son convoyage), et ce qui a changé. */
function after(g, f, on) {
  const r = g.ferries.find(x => x.serves.includes(f.key)),
    self = on.has(f.key),
    leg = !!r && on.has(r.key);
  return {
    self,
    leg,
    at: f.at + (self ? g.by : 0),
    end: f.end + (self ? g.by : 0),
    out: r ? r.at + (leg ? g.by : 0) : NaN
  };
}

/** La ligne de ce vol parmi celles qui font foi : elle-même, ou celle qui a sa place quand le fichier a été relu pendant que le geste attendait. */
const lineOfFlight = (lines, f) => lines.includes(f.was) ? f.was : lines.find(l => !isFerry(l) && triOf(own(l, 'pilot')) === f.p);

/** Voir l'en-tête. */
export function movedDoc(doc, g) {
  const on = moving(g),
    lines = counted(doc, g.id),
    byLine = new Map(g.flights.map(f => [lineOfFlight(lines, f), after(g, f, on)])),
    pilots = new Set(g.ferries.filter(r => r.p && on.has(r.key)).map(r => r.p)),
    convoys = new Set(lines.filter(l => isFerry(l) && pilots.has(triOf(own(l, 'pilot'))) && Number.isFinite(at0(own(l, 'takeoff')))));
  return {
    ...doc,
    assignments: list(doc).map(l => {
      const x = byLine.get(l);
      if (x?.self || x?.leg) return {
        ...l,
        ...(x.self && Number.isFinite(at0(own(l, 'takeoff'))) ? {
          takeoff: iso(x.at) // une astreinte sans décollage n'en gagne pas un
        } : {}),
        ...(x.self && Number.isFinite(x.end) ? {
          alert: {
            ...own(l, 'alert'),
            ready_at_utc: iso(x.at),
            window_end_utc: iso(x.end)
          }
        } : {}),
        ...(x.leg ? {
          ferry: {
            ...own(l, 'ferry'),
            takeoff: iso(x.out)
          }
        } : {})
      };
      return convoys.has(l) ? {
        ...l,
        takeoff: iso(at0(own(l, 'takeoff')) + g.by)
      } : l;
    })
  };
}

/** Voir l'en-tête. */
export function entriesOf(g) {
  const on = moving(g),
    hm = at => iso(at).slice(11, 16);
  return g.flights.map(f => [f, after(g, f, on)]).filter(([, x]) => x.self || x.leg).map(([f, x]) => ({
    was: f.was,
    form: {
      ...f.form,
      date: iso(x.at).slice(0, 10),
      time: hm(x.at),
      end: Number.isFinite(x.end) ? hm(x.end) : f.form.end,
      ferryTime: Number.isFinite(x.out) ? hm(x.out) : f.form.ferryTime
    }
  }));
}

/** Voir l'en-tête ; doc : l'index, pour le rendez-vous d'une ligne de convoyage. */
export function namesOf(g, doc) {
  const {
    on
  } = follow(g),
    flown = g.ferries.filter(r => r.p && on.has(r.key)).map(r => r.p),
    uniq = l => [...new Set(l)],
    rdv = new Map(),
    /** Le rendez-vous à heure fixe de cette ligne : il tombe avec l'heure ; « H-30 » la suit. */
    meets = (raw, p) => {
      const v = lineOf(raw, p, -Infinity)?.rdv,
        at = at0(v);
      if (Number.isFinite(at)) rdv.set(at, uniq([...(rdv.get(at) || []), p]));
    };
  for (const f of g.flights)
    if (on.has(f.key)) meets(f.was, f.p);
  for (const l of counted(doc, g.id))
    if (isFerry(l) && flown.includes(triOf(own(l, 'pilot')))) meets(l, triOf(own(l, 'pilot')));
  return {
    moved: uniq([...g.flights.filter(f => on.has(f.key)).map(f => f.p), ...flown]),
    told: uniq(entriesOf(g).map(e => triOf(own(e.was, 'pilot')))),
    // le convoyage commun se déplace, la mission de ce pilote non (sa case est décochée)
    shared: g.ferries.filter(r => r.p && on.has(r.key) && r.serves.some(k => on.has(k))).flatMap(r => g.flights.filter(f => r.serves
      .includes(f.key) && !on.has(f.key)).map(f => ({
      at: r.at + g.by,
      p: f.p,
      stays: f.at
    }))),
    rdv: [...rdv].sort(([a], [b]) => a - b).map(([at, p]) => ({
      at,
      p
    }))
  };
}

const barKey = b => `${b.p}|${b.kind}|${b.served || ''}`;
/** Les éléments de `next` au rang qu'ils avaient dans `saved`, ceux qui n'y étaient pas au bout. */
function ranked(next, saved, key) {
  const rank = new Map(saved.map((x, i) => [key(x), i]));
  return next.map((x, i) => [rank.get(key(x)) ?? saved.length + i, x]).sort(([a], [b]) => a - b).map(([, x]) => x);
}

/** Voir l'en-tête. */
export function laid(saved, next) {
  const was = new Map(saved.missions.map(m => [m.id, m.bars])),
    now = new Map(next.todo.map(r => [r.key, r])),
    had = new Set(saved.todo.map(r => r.key));
  return {
    ...next,
    missions: ranked(next.missions, saved.missions, m => m.id).map(m => ({
      ...m,
      bars: ranked(m.bars, was.get(m.id) || [], barKey)
    })),
    todo: [...saved.todo.map(r => now.get(r.key) || {
      ...r,
      settled: true
    }), ...next.todo.filter(r => !had.has(r.key))],
    left: next.todo.length
  };
}
