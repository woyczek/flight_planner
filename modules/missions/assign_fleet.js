// V3 missions — la flotte dans « Affecter cette mission » (l'ergonome, 30 déc. 2026 ; la maquette acceptée par l'utilisateur le même jour) : sous
// Aéronef, les aéronefs de la flotte du type de la mission, avec où ils sont, ce qu'ils ont à bord et leur prochaine révision. Rien n'est exigé
// ni bloqué : affecter sans aéronef, ou taper une immatriculation, reste possible. Rien n'est écrit ici ; la ligne garde le type et
// l'immatriculation, comme avant (assign.js), aucun champ neuf.
//
// UN SEUL CALCUL : l'état est celui de « État des aéronefs » (modules/aircraft/fleet_state_read.js, ses mots et son rendu), la phrase
// « ailleurs » celle de Carburant (modules/fuel/aircraft_state.js). TOUT OU RIEN, comme Carburant : un état ne se montre que si l'appareil
// tient TOUS les comptes rendus (heldCtx), et qu'aucun n'est illisible sans dire son aéronef ; sinon les immatriculations seules.
// La flotte est une entrée non fiable (n'importe quel pilote écrit le dépôt) : une immatriculation que « Affecter » refuserait n'est pas proposée.
//
// API :
//   load(ctx, alive) → { known, rows, mods } ou null (aucune flotte, écran quitté) ; les fichiers de l'état ne se chargent qu'ici, à
//     l'ouverture du formulaire. rows : les lignes de fleetState dont l'immatriculation est acceptée.
//   listOf(fleet, types, departure) → { here, away } : au terrain de départ, puis les autres ; sans état ou sans départ : tout dans `away`.
//   html(w, reg) → le bloc sous Aéronef (toujours posé, caché quand il n'y a rien) ; w : le formulaire (fleet, mission, ctx, tt)
//   sayAway(w, reg) → la phrase « F-XQ12 est à LFXD, pas à LFXC, le départ du vol. » ou ''
//   placeOf(w, reg) → le terrain où est l'aéronef quand ce n'est pas le départ (le départ du convoyage proposé), sinon ''
//   same(a, b) → la même immatriculation (tirets et espaces à part). STYLE : le style du bloc.
import {
  REG
} from './assigned.js';
import '../../frame/lib/esc.js'; // l'échappement HTML du cadre (FrameEsc)

export const TX = {
  here: ['À {a}, le départ', 'At {a}, the departure', 'In {a}, dem Abflugort', 'En {a}, la salida'],
  elsewhere: ['Ailleurs', 'Elsewhere', 'Anderswo', 'En otro lugar'],
  more: ['{n} autres', '{n} more', '{n} weitere', '{n} más']
};

const esc = globalThis.FrameEsc,
  SEVEN = 7, // lignes d'un groupe montrées avant « {n} autres » (comme les pilotes libres)
  MOST = 200, // aéronefs proposés au plus
  ICAO = /^[A-Z]{4}$/, // le départ d'un convoyage est un OACI (assign.js) : un autre code de terrain n'est pas proposé
  up = v => String(v ?? '').trim().toUpperCase();

export const STYLE = `[data-module="missions"] .ms-asfleet{grid-column:1/-1}
[data-module="missions"] .ms-asfleet .ms-asac{display:block;text-align:left}
[data-module="missions"] .ms-asac .fs-say{margin-top:2px}
[data-module="missions"] .ms-asac .ms-asout{color:var(--sog-warn)}`;

const bare = v => String(v ?? '').toUpperCase().replace(/[^A-Z0-9]/g, '');
export const same = (a, b) => !!bare(a) && bare(a) === bare(b);

/** La flotte et son état (voir l'en-tête). Jamais d'exception : ce qui ne se lit pas ne propose rien. */
export async function load(ctx, alive = () => true) {
  try {
    const [S, R, FA] = await Promise.all([import('../aircraft/fleet_state_read.js'), import('../flightlog/reports.js'),
        import('../fuel/aircraft_state.js')
      ]),
      held = S.heldCtx(ctx);
    // les comptes rendus : tous, ou aucun
    const cr = held && alive() ? await R.crFlights(held, alive).catch(() => null) : null;
    if (!alive()) return null;
    const st = await S.loadFleetState(held || ctx, {
      flights: cr ? [...cr.v3, ...cr.v2] : [],
      bad: cr?.bad || [],
      alive
    });
    if (!st || !alive()) return null;
    return {
      known: !!cr && !st.staleUnknown,
      rows: st.rows.filter(r => REG.test(up(r.reg))).slice(0, MOST),
      mods: {
        S,
        FA
      }
    };
  } catch {
    return null;
  }
}

/** Les aéronefs du type de la mission (tous quand elle n'en nomme aucun), un hors service en dernier. */
export function listOf(fleet, types, departure) {
  const mine = (fleet?.rows || []).filter(r => !types?.length || types.includes(r.type)).sort((a, b) => Number(!!a.out) - Number(!!b.out)),
    here = r => !!fleet.known && !!departure && r.at?.ad === up(departure);
  return {
    here: mine.filter(here),
    away: mine.filter(r => !here(r))
  };
}

/** La ligne d'un aéronef : son immatriculation (son type quand la mission en accepte plusieurs), puis son état. */
function rowHtml(w, r, reg, parts) {
  const {
    S
  } = w.fleet.mods,
    type = w.mission.types.length === 1 ? '' : r.type,
    out = r.out ? w.tt(S.TX.out) : '',
    say = w.fleet.known ? S.sayHtml(w.ctx, r, {
      parts
    }) : '',
    // le même texte pour un lecteur d'écran, ses morceaux séparés (déjà échappé par sayHtml)
    said = say.replace(/<\/span>/g, ', ').replace(/<[^>]*>/g, '').replace(/(, )+/g, ', ').replace(/, $/, '');
  return `<button type="button" class="f-item ms-asfp ms-asac" data-as-ac="${esc(r.reg)}" aria-pressed="${same(r.reg, reg)}" aria-label="${[r.reg, type, out].filter(Boolean).map(esc).concat(said || []).join(', ')}"><b>${esc(r.reg)}</b>${type ? ` ${esc(type)}` : ''}${out ? ` <span class="ms-asout">${esc(out)}</span>` : ''}${say}</button>`;
}

/** Un groupe : son titre (facultatif), sept lignes, le reste sous « {n} autres ». */
function groupHtml(w, head, list, reg, parts, quiet) {
  if (!list.length) return '';
  const rows = list.map(r => rowHtml(w, r, reg, parts)),
    more = rows.length > SEVEN ? `<details class="ms-more"><summary class="f-muted">${esc(w.tt(TX.more, { n: rows.length - SEVEN }))}</summary><div class="f-list">${rows.slice(SEVEN).join('')}</div></details>` : '';
  return `<div class="ms-asfgroup"${quiet ? ' data-quiet' : ''}>${head ? `<h3>${esc(head)}</h3>` : ''}<div class="f-list">${rows.slice(0, SEVEN).join('')}</div>${more}</div>`;
}

export function html(w, reg) {
  const dep = w.mission.departure,
    {
      here,
      away
    } = w.fleet ? listOf(w.fleet, w.mission.types, dep) : {
      here: [],
      away: []
    },
    split = !!w.fleet?.known && !!dep; // sans état ou sans terrain de départ : une seule liste, sans titre
  return `<div class="ms-asfree ms-asfleet" data-as-fleet${here.length + away.length ? '' : ' hidden'}><div data-as-away>${awayHtml(w, reg)}</div>${
    groupHtml(w, w.tt(TX.here, { a: dep }), here, reg, ['fuel', 'due'], false)}${
    groupHtml(w, split ? w.tt(TX.elsewhere) : '', away, reg, ['at', 'fuel', 'due'], split)}</div>`;
}

/** L'aéronef de la flotte qui a cette immatriculation, quand son état est sûr (un compte rendu illisible de lui : non). */
const sureOf = (w, reg) => w.fleet?.known ? w.fleet.rows.find(r => same(r.reg, reg) && !r.stale) || null : null;

export function sayAway(w, reg) {
  const r = sureOf(w, reg),
    FA = w.fleet?.mods.FA;
  return r ? FA.awaySaid({
    tt: w.tt
  }, FA.awayOf(r, w.mission.departure)) : '';
}
export const awayHtml = (w, reg) => (s => s ? `<div class="ms-astaken"><p>${esc(s)}</p></div>` : '')(sayAway(w, reg));

export function placeOf(w, reg) {
  const ad = sureOf(w, reg)?.at?.ad || '';
  return ICAO.test(ad) && ad !== up(w.mission.departure) ? ad : '';
}
