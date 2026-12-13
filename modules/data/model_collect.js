// V3 data — la collection d'une source dont l'ENR 3.2 tient en plusieurs PDF (la Finlande ; SOG-0741, 1er déc. 2026) : le calcul pur de l'écran de collecte. Rien n'est dessiné ici et rien n'est demandé : le lanceur répond
// (base/collect, base_upload), la page lit ce qu'il dit comme une entrée NON FIABLE — listes fermées, textes courts, nombres bornés — et dit les phrases (texts.js : TX.col).
//
// API : COLLECT_LIMITS (les bornes que le lanceur tient à la réception : 32 Mo une pièce, 512 Mo une source, 120 pièces), reserveOf(r) (la réponse `status`), stagedOf(body) (la réponse d'un envoi : une pièce en réserve),
//       pieceGate(reserve, size) (la borne que cette pièce passerait : '' ou tooBig / tooMany / full), installOf(final) (la fin de `assemble`, `drop`), lines(out) (les phrases d'une installation, dans l'ordre : clé de TX.col et
//       jetons), whyOf(code) (le refus du lanceur, ramené à la liste fermée).
import {
  dayIso
} from './zone_stale.js'; // LE lecteur d'une date de Données (SOG-0927 n° 8) : « AAAA-MM-JJ » ou null, jamais ''

export const COLLECT_LIMITS = Object.freeze({
  piece: 32 * 1024 * 1024,
  source: 512 * 1024 * 1024,
  pieces: 120
});
const MAX_NAMES = 200,
  MAX_LINES = 40,
  CTRL = /[\p{Cc}\p{Zl}\p{Zp}]/gu;
const nat = (v, max) => Number.isInteger(v) && v >= 0 && v <= max ? v : 0;
const word = (v, n = 12) => typeof v === 'string' ? v.replace(CTRL, ' ').trim().slice(0, n) : '';
const obj = v => v !== null && typeof v === 'object' && !Array.isArray(v) ? v : null;
/** Les noms de voies d'une liste du lanceur : des mots courts, sans doublon, 200 au plus. */
const names = a => Array.isArray(a) ? [...new Set(a.map(x => word(x)).filter(Boolean))].slice(0, MAX_NAMES) : [];

/** Le jeu installé que le lanceur dit lire de son fichier : { deposited, amendment (jours ISO), routes (nombre ou null) } ; null sans. */
const installedOf = v => {
  const b = obj(v);
  if (!b || !dayIso(b.deposited) || !dayIso(b.amendment)) return null;
  return {
    deposited: dayIso(b.deposited),
    amendment: dayIso(b.amendment),
    routes: Number.isInteger(b.routes) && b.routes >= 0 && b.routes <= 100000 ? b.routes : null,
    verified: b.verified === true // l'index de l'éditeur a confirmé la collection (jamais dit pour un dépôt)
  };
};
/** La réponse `status` de base/collect : { collection (vrai : cette source en est une), pieces, bytes, routes: [noms lus des PDF en réserve], known: [noms des voies que le poste a aujourd'hui], installed } ; null si rien de lisible. */
export function reserveOf(r) {
  const b = obj(r);
  if (!b || b.ok === false) return null;
  if (b.collection !== true) return {
    collection: false,
    pieces: 0,
    bytes: 0,
    routes: [],
    known: [],
    installed: null
  };
  return {
    collection: true,
    pieces: nat(b.pieces, COLLECT_LIMITS.pieces),
    bytes: nat(b.bytes, 4 * COLLECT_LIMITS.source),
    routes: names(b.routes),
    known: names(b.known),
    installed: installedOf(b.installed)
  };
}
/** Les voies que le poste a aujourd'hui et que les PDF en réserve n'ont pas (noms, triés) : dites AVANT l'installation, jamais un refus. */
export function missingOf(reserve) {
  const r = reserve || {},
    got = new Set(r.routes || []);
  return (r.known || []).filter(x => !got.has(x)).sort();
}
/** La réponse d'un envoi qui met une pièce en réserve ({ staged: true, … }) : { source, zone, route, date, known, pieces, routes, size } ; null si ce n'en est pas une. */
export function stagedOf(body) {
  const b = obj(body);
  if (!b || b.ok === false || b.staged !== true) return null;
  const source = typeof b.source === 'string' && /^[a-z][a-z0-9_]{1,23}$/.test(b.source) ? b.source : '';
  if (!source) return null;
  return {
    source,
    zone: typeof b.zone === 'string' && /^[a-z0-9_-]{2,12}$/.test(b.zone) ? b.zone : '',
    route: word(b.route),
    date: dayIso(b.date),
    known: b.known === true,
    pieces: nat(b.pieces, COLLECT_LIMITS.pieces),
    routes: names(b.routes),
    size: nat(b.size, COLLECT_LIMITS.piece)
  };
}
/** La borne que cette pièce passerait, d'après ce que la réserve tient déjà (le lanceur la tient aussi, à la réception) : '' (elle passe), 'tooBig', 'tooMany' ou 'full'. */
export function pieceGate(reserve, size) {
  const r = reserve || {
    pieces: 0,
    bytes: 0
  };
  if (!Number.isFinite(size) || size > COLLECT_LIMITS.piece) return 'tooBig';
  if (r.pieces >= COLLECT_LIMITS.pieces) return 'tooMany';
  if (r.bytes + size > COLLECT_LIMITS.source) return 'full';
  return '';
}
const WHY = {
  'empty-collection': 'empty',
  'no-routes': 'noRoutes',
  'unread-direction': 'directionUnread',
  'pdf-timeout': 'timeout',
  'merge-pending': 'mergePending',
  disk: 'disk'
};
/** Le refus du lanceur ramené à la liste fermée de la page ; tout autre est dit « failed » (jamais un texte du lanceur). */
export const whyOf = code => typeof code === 'string' && Object.hasOwn(WHY, code) ? WHY[code] : 'failed';
/** La fin d'un travail base/collect (ce que rend ctx.launcher.job : { ok, state, result }) :
 *  { kind: 'ok', routes, pieces, replaced: [{ route, old, new }], future: [{ route, date }], leftOut: [{ route, date }], discarded, missing: [noms] }  (assemble)
 *  { kind: 'dropped', n }  (drop)
 *  { kind: 'refused', why }  |  { kind: 'cancelled' }  |  null (suivi interrompu : rien à dire). */
export function installOf(final) {
  const f = obj(final);
  if (!f || f.detached || f.aborted) return null;
  const r = obj(f.result);
  if (f.cancelled || r?.cancelled === true) return {
    kind: 'cancelled'
  };
  if (f.state !== 'done' || !r) return {
    kind: 'refused',
    why: 'failed'
  };
  if (r.ok !== true) return {
    kind: 'refused',
    why: whyOf(r.code ?? r.reason)
  };
  if (r.collection !== true) return typeof r.dropped === 'number' ? {
    kind: 'dropped',
    n: nat(r.dropped, 100000)
  } : {
    kind: 'refused',
    why: 'failed'
  };
  const list = (a, pick) => (Array.isArray(a) ? a : []).map(x => obj(x) && pick(x)).filter(Boolean).slice(0, MAX_LINES);
  return {
    kind: 'ok',
    routes: Array.isArray(r.routes) ? names(r.routes).length : 0,
    pieces: nat(r.pieces, COLLECT_LIMITS.pieces),
    replaced: list(r.replaced, x => word(x.route) && dayIso(x.old) && dayIso(x.new) ? {
      route: word(x.route),
      old: dayIso(x.old),
      new: dayIso(x.new)
    } : null),
    future: list(r.future, x => word(x.route) && dayIso(x.date) ? {
      route: word(x.route),
      date: dayIso(x.date)
    } : null),
    leftOut: list(r.left_out, x => word(x.route) ? {
      route: word(x.route),
      date: dayIso(x.date)
    } : null),
    discarded: Array.isArray(r.discarded) ? Math.min(r.discarded.length, 100000) : 0,
    missing: names(r.known_missing)
  };
}
/** Les phrases d'une installation, dans l'ordre : l'installation (« déclarée complète, non vérifiée »), les pièces remplacées, celles qui ne sont pas encore en vigueur (NOMMÉES, non installées), les voies écartées, les voies que le poste avait et que la
 *  collection n'a pas, les pièces écartées. Chaque phrase : { key (de TX.col), vars (les jetons ; les dates en ISO, la page les écrit) }. */
export function lines(out) {
  if (!out || out.kind !== 'ok') return [];
  return [{
      key: 'installed',
      vars: {
        r: out.routes
      }
    },
    ...out.replaced.map(x => ({
      key: 'replaced',
      vars: {
        voie: x.route,
        ancien: x.old,
        nouveau: x.new
      }
    })),
    ...out.future.map(x => ({
      key: 'future',
      vars: {
        voie: x.route,
        date: x.date
      }
    })),
    ...out.leftOut.map(x => ({
      key: 'conflict',
      vars: {
        voie: x.route,
        date: x.date
      }
    })),
    ...(out.missing.length ? [{
      key: 'missingDone',
      vars: {
        r: out.missing.join(', ')
      }
    }] : []),
    ...(out.discarded ? [{
      key: 'discarded',
      vars: {
        n: out.discarded
      }
    }] : [])
  ];
}
