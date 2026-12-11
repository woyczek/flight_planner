// V3 data — la fiche d'une source prise PAR GESTE avec l'accès EAD Basic de l'utilisateur (la Lituanie : le site de l'éditeur refuse, les documents viennent de l'EAD ; SOG-0745, 1er déc. 2026), sur le verbe
// base/ead (tools/regen/base_ead.py : AeroDB) — AUCUN verbe nouveau, rien dans tools/. La règle de l'ergonome : un cinquième régime, `ead`, tiré de la voie d'entrée `ead` SEULE ; la fiche n'a aucun dépôt
// (ni zone de dépôt, ni « fichiers à prendre », ni « Où : ») ; le compte des documents est dit AVANT le geste (base/ead status : « {n} documents seront lus avec votre accès EAD. »), puis le bouton « Lire avec
// l'EAD » ; jamais dans « Tout mettre à jour » ; la page ne montre et ne demande JAMAIS un identifiant : un refus `no-credentials` est dit et mène au panneau existant (« Clés d'API de la compagnie ») ; après
// la lecture, l'état vient du jeu installé (la ligne du cycle : set.inForce) : « Pages prises par EAD le {dep}. Dernier amendement lu : {amd}. ».
//
// API : isEad(id) (le régime), eadHtml(id, zone, item) (le bloc de la fiche), wantEad(zone) (lit le compte des documents des sources EAD de la zone ouverte), eadGesture(btn) (« Lire avec l'EAD », « Arrêter »).
import * as M from './model.js';
import * as R from '../../frame/lib/ead_reasons.js';
import {
  fold
} from '../../frame/lib/fold.js';
import {
  TX
} from './texts.js';
import {
  busyNow,
  catSource,
  certifiedFor,
  count,
  esc,
  lang,
  li,
  S,
  serial,
  tt
} from './state.js';
import {
  sourcesIndex
} from './sources_index.js';
import {
  forgetReads
} from './countries.js';
import {
  renderBuild,
  selectionOf
} from './panels.js';
import {
  buildOwn
} from './follow.js';

const ROUTE = 'regen/job';
const SOURCE = /^[a-z][a-z0-9_]{1,23}$/;
/** Les refus que la page sait dire (la liste fermée de AeroDB : base_upload) ; tout autre code est « la lecture a échoué ». */
const WHY = Object.freeze(['library-unavailable', 'country-or-section-unavailable', 'missing-or-ambiguous-documents',
  'document-unavailable-or-invalid', 'merge-pending', 'failed'
]);
/** L'état de la lecture EAD de l'écran monté : `plan` (le compte des documents, par source), `msg` (ce que le dernier geste a dit), `job` (le geste en cours), `asked` (les sources dont le compte est demandé). */
const E = () => S.ead ||= {
  plan: new Map(),
  msg: new Map(),
  job: null,
  asked: new Set(),
  points: new Map(),
  zones: new Map() // SOG-0824 : le plan d'UN pays (sa durée), lu une fois ; oublié quand le plan général se relit
};
/** Cette source est-elle prise par le geste EAD ? (la voie d'entrée `ead` seule de l'index généré : jamais un nom d'État écrit ici) */
export const isEad = id => M.isEadSource(id);
const int = v => Number.isInteger(v) && v >= 0 && v < 1e6 ? v : null;
const dayText = iso => M.dateText(String(iso).slice(0, 10), lang()) || String(iso);
/** Le jeu installé d'après la ligne du cycle de la source (`set.inForce` : le jour des pages prises, le dernier amendement) ; null sans. */
const installedOf = item => {
  const s = item?.set?.inForce;
  return s && s.deposited ? {
    dep: s.deposited,
    amd: s.effective || s.amendment || ''
  } : null;
};
/** La ligne des voies d'un jeu installé d'après `set.inForce.routeSections { nil, unread }` de base/cycle (SOG-0764) : les sections ENR 3.1, 3.2, 3.3 prouvées vides (NIL) et les non lues ; '' sans ce fait (rien de faux n'est dit). Lu comme NON FIABLE : seules les trois parties connues passent. */
const routesLine = item => {
  const rs = M.routeSectionsOf(item?.set?.inForce
    ?.routeSections
  ); // lu comme NON FIABLE (model_countries.js) : deux listes de parties connues qui couvrent exactement 3.1, 3.2, 3.3, sinon rien
  if (!rs) return '';
  const {
    nil,
    unread
  } = rs;
  return !unread.length ? tt(TX.ead.routesNil) : !nil.length ? tt(TX.ead.routesNone, {
    unread: unread.join(', ')
  }) : tt(TX.ead.routesSome, {
    nil: nil.join(', '),
    unread: unread.join(', ')
  });
};
/** La phrase datée d'une suspension en cours. */
const suspendedLine = () => tt(R.TX.until, untilOf(eadBlocked()));
/** Le motif d'un refus : ceux de la porte (SOG-0825, le fichier commun), puis ceux que cette liste disait ; tout autre code est « la lecture a échoué ». */
const whyText = code => R.reasonText(code, tt) || tt(TX.ead.why[WHY.includes(code) ? code : 'failed']);
/** SOG-0820 : pendant une suspension, le compte ne promet rien : ce qu'il y a à lire (un jeu installé : ce qu'une nouvelle lecture reprendra), puis la phrase de la suspension telle qu'elle se dit ailleurs. */
const suspendedCount = (n, inst) => [tt(n === 1 ? (inst ? TX.ead.againOne : TX.ead.toReadOne) : (inst ? TX.ead.again : TX.ead.toRead), {
  n
}), suspendedLine()].join(' ');
/** Le bloc de la fiche : l'état du jeu installé, le compte avant le geste, le bouton (ou son avancement), ce que le dernier geste a dit. */
export function eadHtml(id, zone, item) {
  const e = E(),
    job = e.job?.source === id ? e.job : null,
    n = e.plan.get(id),
    msg = e.msg.get(id),
    inst = installedOf(item),
    pts = e.points.get(id),
    noAccess = S.ead?.upd?.configured ===
    false, // SOG-0772 : le lanceur dit qu'aucun accès EAD n'est configuré (base/ead-plan : une lecture, aucune requête vers l'EAD)
    idle = !busyNow() && !!S.ctx.launcher,
    tick = needsTick(id); // la coche avant l'EAD : le geste est éteint, puis le compte (s'il manque) est dit
  return `<div class="d-hand d-ead" data-ead="${esc(id)}" data-ead-state="${job ? 'running' : msg?.level === 'err' ? 'refused' : inst ? 'done' : 'idle'}">${inst ? `
    <p data-ead-installed>${esc(tt(TX.ead.state, { dep: dayText(inst.dep), amd: inst.amd ? dayText(inst.amd) : '—' }))}</p>` : ''}${pts != null ? `
    <p class="f-muted" data-ead-points>${esc(tt(TX.ead.points, { n: pts }))}</p>` : ''}${routesLine(item) ? `
    <p class="f-muted" data-ead-routes>${esc(routesLine(item))}</p>` : ''}${n ? `
    <p class="f-muted" data-ead-count>${esc(noAccess ? tt(n === 1 ? TX.ead.countNoAccessOne : TX.ead.countNoAccess, { n }) : eadBlocked() ? suspendedCount(n, inst) : inst ? tt(n === 1 ? TX.ead.againOne : TX.ead.again, { n }) : tt(tick ? (n === 1 ? TX.ead.toReadOne : TX.ead.toRead) : n === 1 ? TX.ead.countOne : TX.ead.count, { n }))}</p>` : !noAccess && eadBlocked() ? `
    <p class="f-muted" data-ead-count>${esc(suspendedLine())}</p>` : ''}${job ? `
    <p class="d-zact" data-ead-running><span>${esc(tt(TX.ead.running))}</span> <button type="button" data-act="ead-stop" data-source="${esc(id)}">${esc(tt(TX.col.stop))}</button></p>` : `
${tick ? `
    <p class="d-zact"><button type="button" data-act="ead-take" data-source="${esc(id)}" data-zone="${esc(zone)}" disabled>${esc(tt(inst ? TX.ead.reread : TX.ead.read))}</button></p>
    <p class="f-muted" data-ead-notpersonal>${esc(tt(TX.xp.reason.notPersonal))}</p>` : ''}${noAccess ? `
    <p data-ead-noaccess><a data-ead-keys href="#settings?card=admin">→ ${esc(tt(TX.ead.keys))}</a></p>` : tick ? '' : `
    <p class="d-zact"><button type="button" data-act="ead-take" data-source="${esc(id)}" data-zone="${esc(zone)}"${idle && !eadBlocked() ? '' : ' disabled'}>${esc(tt(inst ? TX.ead.reread : TX.ead.read))}</button></p>`}`}${msg ? `
    <div class="f-muted d-zmsg" data-ead-msg data-level="${esc(msg.level)}">${msg.lines.map(l => `<p data-line>${l}</p>`).join('')}</div>` : ''}</div>`;
}
/** Une phrase du dernier geste (déjà échappée : une ligne peut porter le lien du panneau des clés). */
const say = (id, level, lines) => E().msg.set(id, {
  level,
  lines: lines.slice(0, 4)
});
/** Lit le compte des documents d'une source (`status` : { ok, source, zone, n }), une fois par montage et par source ; un poste occupé ou sans lanceur : rien n'est demandé. */
async function readPlan(id) {
  const me = S;
  if (!S.ctx.launcher || !SOURCE.test(id) || E().asked.has(id) || busyNow()) return;
  E().asked.add(id);
  let final = null;
  try {
    final = await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'base',
      verb: 'ead',
      why: 'update-data', // SOG-0916 b (c)
      args: {
        source: id,
        action: 'status'
      }
    }, {
      onProgress: () => {},
      signal: new AbortController().signal
    }));
  } catch {
    final = null; // jamais le texte de l'erreur
  }
  if (S !== me) return;
  const r = final?.state === 'done' ? final.result : null,
    n = r?.ok === true ? int(r.n) : null;
  if (n === null) {
    E().asked.delete(id); // rien de lisible (poste occupé, verbe absent) : on redemandera au prochain dessin
    return;
  }
  E().plan.set(id, n);
  renderBuild();
}
/** Après un dessin : les sources EAD de la zone dont la fiche est ouverte, dont le compte n'est pas encore lu (l'index généré dit lesquelles : aucun nom écrit ici). */
export function wantEad(zone) {
  if (!S?.cw || !S.ctx.launcher) return;
  for (const s of sourcesIndex()) {
    if (s.zone === zone && s.intake[0] === 'ead' && !E().asked.has(s.id)) readPlan(s.id);
  }
}
/** Ce que la lecture a rendu : { kind: 'ok', points } | { kind: 'cancelled' } | { kind: 'refused', code } ; null quand rien n'est lisible. */
function outcomeOf(final) {
  if (!final) return null;
  if (final.state === 'cancelled' || final.cancelled === true)
    return { // `cancelled` : ce que le cadre rend d'un « Arrêter » (il envoie l'annulation et ne suit plus le travail)
      kind: 'cancelled'
    };
  const r = final.state === 'done' ? final.result : null;
  if (!r || typeof r !== 'object') return null;
  if (r.cancelled === true) return {
    kind: 'cancelled'
  };
  if (r.ok === true) return {
    kind: 'ok',
    points: int(r.points)
  };
  if (r.ok === false) return {
    kind: 'refused',
    code: String(r.code || r.reason || '').slice(0, 60)
  };
  return null;
}
/** « Lire avec l'EAD » : un geste, jamais une prise silencieuse ; une lecture réussie relit la fiche (le jeu installé, sa ligne). */
async function take(id, zone) {
  const me = S,
    e = E(),
    ctrl = new AbortController();
  if (e.job || busyNow() || !S.ctx.launcher || !SOURCE.test(id) || needsTick(id))
    return; // la coche avant l'EAD (SOG-0772) : sans elle, aucun geste
  e.job = {
    source: id,
    ctrl
  };
  e.msg.delete(id);
  e.points.delete(id);
  S.ctx.dismissNote?.(`ead:${id}`); // un refus du geste d'avant (notification et ligne) se ferme dès le geste suivant
  renderBuild();
  let final = null;
  try {
    final = await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'base',
      verb: 'ead',
      why: 'update-data', // SOG-0916 b (c)
      args: {
        source: id,
        action: 'take'
      }
    }, {
      onProgress: () => {},
      signal: ctrl.signal
    }));
  } catch {
    final = null;
  }
  if (S !== me) return;
  e.job = null;
  const out = outcomeOf(final);
  if (!out) say(id, 'err', [esc(tt(TX.ead.refused, {
    r: tt(TX.ead.why.failed)
  }))]);
  else if (out.kind === 'ok') {
    if (out.points !== null) e.points.set(id, out.points);
    say(id, 'ok', [esc(tt(TX.ead.done))]);
  } else if (out.kind === 'cancelled') say(id, 'warn', [esc(tt(TX.ead.cancelled))]);
  else if (out.code === 'no-credentials') say(id, 'err', [`${esc(tt(TX.ead.noCredentials))} <a data-ead-keys href="#settings?card=admin">→ ${esc(tt(TX.ead.keys))}</a>`]);
  else say(id, 'err', [esc(tt(TX.ead.refused, {
    r: whyText(out.code)
  }))]);
  // UNE note par geste (la clé : la même note remplace la précédente, un refus ne reste jamais sous une lecture réussie) ; l'état des pays se relit toujours (SOG-0745 : l'état du haut dit « à reconstruire » une fois le jeu posé)
  S.ctx.notify(e.msg.get(id)?.lines[0]?.replace(/<[^>]*>/g, '') || '', out?.kind === 'ok' ? 'ok' : out?.kind === 'cancelled' ? 'warn' :
    'err', {
      key: `ead:${id}`
    });
  forgetReads(false, true);
  renderBuild();
  if (out?.kind !== 'ok') wantEadPlan(
    true); // SOG-0825 : la porte a pu écrire la suspension : le plan local se relit, le bloc dit jusqu'à quand
  // le jeu est posé : la construction du pays suit si l'usage personnel est coché pour cette source (comme le PDF de la Belgique et la collection de la Finlande) ; sinon l'état du haut le dit et « Mettre à jour » se rallume
  if (out?.kind === 'ok' && selectionOf([zone]).personal.includes(id)) return buildOwn(zone);
}
/** Le nom d'une source pour une phrase : celui du catalogue (le même que le titre de sa fiche), à défaut l'éditeur de l'index généré, à défaut son identifiant. */
export const nameOf = id => String(catSource(id)?.n?.[li()] || sourcesIndex().find(x => x.id === id)?.publisher || id).replace(
  /\s*\(.*\)\s*$/, '').slice(0, 60);
/** La source demande-t-elle la coche d'usage personnel qui n'est pas cochée ? (la coche AVANT l'EAD, SOG-0772 : le geste est éteint, la fiche dit « Cochez d'abord l'usage personnel »). */
const needsTick = id => sourcesIndex().find(x => x.id === id)?.personal === true && !certifiedFor(id);
/** Le plan de l'EAD pour les zones d'une mise à jour : `base/ead-plan { zones }` — UNE LECTURE du lanceur (aucune requête vers l'EAD ; `configured` n'est qu'un booléen, jamais un identifiant). Rend { configured, blockedSeconds, rows, documents, zones, requests, seconds, over, overSources } ou null. */
function planOf(r) {
  if (!r || typeof r !== 'object' || r.ok !== true || !Array.isArray(r.sources)) return null;
  const rows = r.sources.slice(0, 40).filter(x => x && SOURCE.test(String(x.source)) && /^[a-z0-9_-]{2,12}$/.test(String(x.zone)) && [
    'to-read', 'already', 'unread', 'no-account', 'blocked', 'over', 'undeclared'
  ].includes(x.state)).map(x => ({
    source: x.source,
    zone: x.zone,
    state: x.state,
    code: String(x.code || '').slice(0, 60), // SOG-0824 : pourquoi la tentative du cycle a échoué (`unread`)
    documents: Array.isArray(x.documents) ? x.documents.length : int(x.documents) ?? 0
  }));
  return {
    configured: r.configured === true,
    blockedSeconds: int(r.blockedSeconds) ?? 0,
    rows,
    documents: int(r.documents) ?? 0,
    zones: int(r.zones) ?? 0,
    requests: int(r.requests) ?? 0,
    seconds: int(r.seconds) ?? 0,
    over: int(r.over) ?? 0,
    at: Date.now() // l'instant de la lecture : le blocage (`blockedSeconds`) se dit en jour et heure
  };
}
/** Les zones de la couverture dont une source se lit avec l'EAD (l'index généré le dit). */
const eadZones = () => [...new Set(sourcesIndex().filter(x => x.intake[0] === 'ead' && (S.d?.cov?.ids || []).includes(x.zone)).map(x => x
  .zone))].slice(0, 60);
/** SOG-0820 : le plan disait « suspendu » et le moment est passé : il se relit (lu une fois par montage, la fiche d'une page restée ouverte disait « suspendu » pour toujours). */
const suspensionOver = u => !!u && u.blockedSeconds > 0 && Date.now() >= u.at + u.blockedSeconds * 1000;
/** `base/ead-plan { zones }` lu au lanceur : le plan (planOf), ou null. Une LECTURE : aucune requête vers l'EAD. */
async function readPlanOf(me, zones) {
  let final = null;
  try {
    final = await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'base',
      verb: 'ead-plan',
      why: 'update-data', // SOG-0916 b (c)
      args: {
        zones
      }
    }, {
      onProgress: () => {},
      signal: new AbortController().signal
    }));
  } catch {
    return null; // jamais le texte de l'erreur
  }
  return final?.state === 'done' ? planOf(final.result) : null;
}
/** SOG-0824 : ce qu'une lecture fera de CE pays (ses lignes, sa durée) : son propre plan, lu une fois quand sa fiche est ouverte et que le plan général a pour lui des documents à lire, ou au-delà de la borne d'une mise à jour. */
export async function wantEadZone(zone) {
  const me = S;
  if (!S.ctx.launcher || busyNow() || !eadReadable() || !(S.ead?.upd?.rows || []).some(r => r.zone === zone && ['to-read', 'over']
      .includes(r.state)) ||
    E().zones.has(zone)) return;
  E().zones.set(zone, null); // demandé : jamais deux fois
  const pl = await readPlanOf(me, [zone]);
  if (S !== me || !pl) return;
  E().zones.set(zone, pl);
  renderBuild();
}
/** La phrase de la connexion d'UN pays (« Une seule connexion à l'EAD, au moins {d}. ») d'après son plan ; '' tant qu'il n'est pas lu, ou sans rien à lire. */
export function eadZoneConn(zone) {
  const pl = S.ead?.zones.get(zone);
  return eadReadable() && pl?.documents > 0 ? tt(TX.ead.planConn, {
    d: duration(pl.seconds)
  }) : '';
}
/** SOG-0824 : la source de CE pays que le geste ne lira pas faute de la coche, ou parce que la tentative du cycle a échoué : { k (le motif du bouton éteint), line (la phrase de la fiche) } ; null sinon. La suspension et le compte absent ont leurs phrases à eux. */
export function eadZoneUnread(zone) {
  return unreadOf(eadZonePlan(zone).rows);
}

function unreadOf(rows) {
  const skipped = rows.find(r => r.state === 'undeclared'),
    failed = rows.find(r => r.state === 'unread');
  if (skipped) return {
    k: 'waits-tick',
    line: tt(TX.ead.rowSkippedPersonal, {
      z: nameOf(skipped.source)
    })
  };
  if (!failed) return null;
  return {
    k: 'waits-ead',
    line: failed.code === 'cancelled' ? tt(TX.ead.rowFailed, { // arrêtée par l'utilisateur : « Non lu : … », sans motif
      z: nameOf(failed.source)
    }) : tt(TX.ead.resFailed, {
      s: nameOf(failed.source),
      r: whyText(failed.code)
    })
  };
}
/** « Réessayer » sur l'étape de l'EAD n'est offert que si une lecture peut partir : lisible maintenant, et des documents de ce pays encore à lire. */
export const eadRetry = zone => eadReadable() && eadZonePlan(zone).docs > 0;
/** SOG-0824 : ce que « Mettre à jour ce pays » fera de l'EAD, d'après le plan de CE pays relu au geste : null pour un pays sans source lue avec l'EAD ; { read: true } quand des documents sont à lire et peuvent l'être ; sinon { read: false, pending, why, until } — `pending` : des documents restent hors de portée du geste, `why` : la cause dite avec les phrases de la fiche ('' sans cause connue de la page), `outcome` : le motif seul d'une suspension ou d'une tentative ratée ('' sinon) ; `until` : la fin (ms) de cette suspension. */
export async function eadZoneCheck(me, zone) {
  if (!S.ctx.launcher || !eadZones().includes(zone)) return null;
  const pl = await readPlanOf(me, [zone]);
  if (S !== me) return null;
  if (!pl) return {
    read: false,
    pending: true,
    why: ''
  };
  E().zones.set(zone, pl);
  const rows = pl.rows.filter(r => r.zone === zone),
    first = state => rows.find(r => r.state === state)?.source;
  if (pl.configured && !pl.blockedSeconds && S.certified === true && first('to-read')) return {
    read: true
  };
  const held = first('blocked'),
    none = first('no-account'),
    why = held ? tt(TX.ead.suspendedSrc, {
      s: nameOf(held),
      ...untilOf(pl)
    }) : none ? tt(TX.ead.noAccess, {
      s: nameOf(none)
    }) : unreadOf(rows)?.line || '';
  if (held) E().updAsked = false; // le plan général dit peut-être encore « libre » : il se relit
  const failed = !none && !rows.some(r => r.state === 'undeclared') && rows.find(r => r.state === 'unread' && r.code !== 'cancelled');
  return {
    read: false,
    pending: rows.length > 0,
    why,
    outcome: held ? whyText('connection-refused-recently') : failed ? whyText(failed.code) :
    '', // l'issue seule, pour « Dernière opération » : la cause datée est sous le bouton
    until: held ? pl.at + pl.blockedSeconds * 1000 : 0
  };
}
/** Ce que la sous-phase dit de CE pays, pour l'étape « lu avec l'EAD » du fil : { st: 'done' | 'same' | 'fail', why } ; le motif est celui que la page dit déjà d'un refus. */
export function eadZoneVerdict(res, zone) {
  const fail = why => ({
    st: 'fail',
    why
  });
  if (!res) return fail(tt(TX.ead.why.failed));
  const mine = res.rows.filter(r => r.zone === zone),
    bad = mine.find(r => r.state === 'failed'),
    left = mine.find(r => r.state === 'not-tried' && !['personal-undeclared', 'attempt-failed'].includes(r.code)),
    before = mine.find(r => r.code === 'attempt-failed');
  if (bad) return fail(whyText(bad.code));
  if (res.stopped) return fail(tt(TX.ead.resCause[res.stopped]));
  if (res.limit && (left || !mine.length)) return fail(tt(TX.ead.resLimit));
  if (left) return fail(whyText(left.code));
  if (before) return fail(whyText(before.previous));
  if (res.broke) return fail(whyText(res.broke));
  return {
    st: mine.some(r => r.state === 'read') ? 'done' : 'same',
    why: ''
  };
}
/** « Arrêter » pendant la lecture avec l'EAD d'un geste de mise à jour. */
export const eadStop = () => S.ead?.job?.ctrl.abort();
/** Lit le plan de l'EAD une fois par montage (et après une lecture) : le compte est-il configuré, que lirait « Mettre à jour » ; rien n'est demandé sans lanceur, sans zone EAD ou quand le poste est occupé. */
export async function wantEadPlan(force = false) {
  const me = S,
    zones = eadZones(),
    e = E();
  if (!S.ctx.launcher || !zones.length || busyNow() || (e.updAsked && !force && !suspensionOver(S.ead.upd))) return;
  e.updAsked = true;
  const pl = await readPlanOf(me, zones);
  if (S !== me) return;
  if (!pl) return void(e.updAsked = false); // rien de lisible (poste occupé, verbe absent) : on redemandera
  S.ead.upd = pl;
  S.ead.zones.clear(); // SOG-0824 : les plans par pays se relisent avec lui
  if (pl.configured && pl.blockedSeconds > 0) setTimeout(() => S === me && wantEadPlan(), Math.min(pl.blockedSeconds, 86400) * 1000 +
    500); // à la fin de la suspension, même sans geste
  renderBuild();
  if (S.cw?.sheet) wantEadZone(S.cw.sheet);
}
/** Le compte EAD est-il configuré ? true / false ; null tant que le plan n'est pas lu. */
export const eadConfigured = () => (S.ead?.upd ? S.ead.upd.configured : null);
/** Le plan dit-il que l'EAD est SUSPENDU (le lanceur tient 24 h sans nouvelle connexion après un refus de l'hôte : `blockedSeconds`) ? Le plan lu, ou null. */
export const eadBlocked = () => (S.ead?.upd?.configured && S.ead.upd.blockedSeconds > 0 ? S.ead.upd : null);
/** L'EAD se lirait-il maintenant : le compte est configuré ET aucun blocage en cours (« Mettre à jour » n'y envoie alors pas les pays). */
export const eadReadable = () => eadConfigured() === true && !eadBlocked() && S.certified === true;
/** Le nom d'un pays (l'écran général dit le PAYS, jamais l'éditeur). */
const zoneLabel = z => M.zoneName(S.d?.zones, z, li()) || String(z);
/** Des pays dits en une liste, sans doublon. */
const zonesText = zs => [...new Set(zs)].map(zoneLabel).join(', ');
/** Le jour et l'heure de la fin du blocage, en UTC avec « Z » (SOG-0825 : la fonction commune) : { d, h }. */
const untilOf = u => R.untilParts((u.at + u.blockedSeconds * 1000) / 1000, lang()) || {
  d: '?',
  h: '?'
};
/** Ce que la mise à jour lira avec l'EAD, pour la phrase du bouton général : { docs, zones } ; null quand rien ne sera lu (pas de compte, blocage, rien à lire). */
export function eadSummary() {
  const u = S.ead?.upd;
  return u && eadReadable() && u.documents > 0 ? {
    docs: u.documents,
    zones: u.zones
  } : null;
}
/** La phrase d'un blocage en cours pour la fiche d'une source : « {source} : accès EAD suspendu jusqu'au {jour} à {heure} après un refus, non lu. » ('' sans blocage). */
export function eadSuspendedLine(id) {
  const u = eadBlocked();
  return u ? tt(TX.ead.suspendedSrc, {
    s: nameOf(id),
    ...untilOf(u)
  }) : '';
}
/** Les lignes du plan d'UN pays : { rows, docs (les documents à lire), over }. */
export function eadZonePlan(zone) {
  const rows = (S.ead?.zones.get(zone)?.rows || S.ead?.upd?.rows || []).filter(r => r.zone ===
    zone); // le plan de CE pays, plus juste, quand il est lu
  return {
    rows,
    docs: rows.filter(r => r.state === 'to-read').reduce((a, r) => a + r.documents, 0),
    already: rows.filter(r => r.state === 'already'),
    over: rows.filter(r => r.state === 'over')
  };
}
/** Une durée dite : « 40 s », « 2 min ». */
const duration = s => s < 90 ? `${Math.max(1, s)} s` : `${Math.ceil(s / 60)} min`;
/** La phrase du RÉGIME d'une source lue avec l'EAD, CALCULÉE (SOG-0772 : la voie d'entrée de l'index et la présence du compte) : [ead] ou [ead, dépôt], avec ou sans compte (inconnu : comme avec). */
export function eadRegimeLine(id) {
  const dep = M.isEadDeposit(id),
    none = eadConfigured() === false;
  return tt(none ? dep ? TX.ead.regimeDepNone : TX.ead.regimeNone : dep ? TX.ead.regimeDep : TX.cw.regime.ead);
}
/** Le plan de la mise à jour générale, AVANT le lancement (le PAYS, jamais l'éditeur ; l'état d'abord, des formes invariables) : « Une seule connexion à l'EAD, au moins 21 s. Déjà lu pour l'édition en vigueur : Italie. » avec « pourquoi ? » (le nombre de requêtes) ;
 *  sans compte « Accès EAD non configuré. Non lu : … » ; pendant un blocage « Accès EAD suspendu jusqu'au … après un refus. Non lu : … ». `toRead` : les pays que l'état du lanceur dit « à lire avec l'EAD » (ceux du lien du résumé : le même nombre). '' sans plan lu ni rien à dire. */
export function eadPlanHtml(toRead = []) {
  const u = S.ead?.upd;
  if (!u) return '';
  const lines = [],
    unread = tt(TX.ead.rowFailed, {
      z: zonesText(toRead)
    });
  if (!u.configured) {
    if (toRead.length) lines.push(tt(TX.ead.planNone, {
      z: zonesText(toRead)
    }));
  } else if (eadBlocked()) {
    lines.push(tt(R.TX.until, untilOf(u)));
    if (toRead.length) lines.push(unread);
  } else {
    if (u.documents) lines.push(tt(TX.ead.planConn, {
      d: duration(u.seconds)
    }));
    if (u.over) lines.push(tt(u.over === 1 ? TX.ead.planOverOne : TX.ead.planOver, {
      m: u.over
    }));
    const already = u.rows.filter(r => r.state === 'already').map(r => r.zone),
      failed = u.rows.filter(r => r.state === 'unread').map(r => r.zone);
    if (already.length) lines.push(tt(TX.ead.alreadyList, {
      z: zonesText(already)
    }));
    if (failed.length) lines.push(tt(TX.ead.rowFailed, { // SOG-0824 : une tentative ratée n'est jamais « déjà lu »
      z: zonesText(failed)
    }));
  }
  if (!lines.length) return '';
  return `<p class="f-muted" data-ead-plan>${lines.map(esc).join(' ')}${u.configured && !eadBlocked() && u.documents ? ` ${fold({ cls: 'd-why', attrs: { 'data-ead-why': true }, key: 'ead-why', title: tt(TX.ead.whyLabel), body: esc(tt(TX.ead.whyText, { r: u.requests })) })}` : ''}</p>`;
}
/** La phrase d'UNE source après la sous-phase (la fiche : le nom de la source, jamais celui du pays) ; '' si l'état est inconnu. */
function eadSourceLine(x) {
  return x.state === 'read' ? tt(TX.ead.resRead, {
      s: nameOf(x.source)
    }) : x.state === 'unchanged' ? tt(TX.ead.resUnchanged, {
      s: nameOf(x.source)
    }) : x.state === 'already' ? tt(TX.ead.already, {
      s: nameOf(x.source)
    }) :
    x.state === 'failed' || x.code === 'attempt-failed' ? tt(TX.ead.resFailed, {
      s: nameOf(x.source),
      r: whyText(x.state === 'failed' ? x.code : x.previous)
    }) : x.state === 'not-tried' && x.code === 'personal-undeclared' ? tt(TX.ead.rowSkippedPersonal, {
      z: nameOf(x.source)
    }) : x.state === 'not-tried' ? tt(TX.ead.resNotTried, {
      s: nameOf(x.source)
    }) : '';
}
/** Le résultat d'une sous-phase EAD de « Mettre à jour » (`base/ead-update` : { ok, plan, results, requests, stopped }), dit sur l'écran GÉNÉRAL — les pays, l'état d'abord : « {cause} : la lecture EAD de cette mise à jour est arrêtée, le reste continue. Lu : … Non lu : {pays} — {cause}. Non tenté : … Aucune nouvelle connexion à l'EAD avant 24 h. » ; { lines: [phrases], level, stopped }. */
export function eadResultOf(r) {
  if (!r || typeof r !== 'object' || !Array.isArray(r.results)) return null;
  const STATES = ['read', 'unchanged', 'failed', 'already', 'not-tried'];
  const rows = r.results.slice(0, 40).filter(x => x && SOURCE.test(String(x.source)) && STATES.includes(x.state)).map(x => ({
    source: x.source,
    zone: /^[a-z0-9_-]{2,12}$/.test(String(x.zone)) ? x.zone : sourcesIndex().find(i => i.id === x.source)?.zone || '',
    state: x.state,
    code: String(x.code || '').slice(0, 60),
    previous: String(x.previous || '').slice(0, 60)
  }));
  const stopped = ['host-refused', 'library-unavailable', 'outside-ead', 'connection-refused-recently', 'credentials-refused'].includes(r
      .stopped) ? r.stopped :
    '',
    limit = ['deadline', 'budget'].includes(r
      .stopped), // la limite de la sous-phase (16 documents, 5 min, 60 requêtes) : le reste attend la mise à jour suivante
    broke = ['failed', 'merge-pending'].includes(r.stopped) ? r.stopped : '',
    by = st => rows.filter(x => x.state === st),
    said = (key, list) => list.length ? tt(TX.ead[key], {
      z: zonesText(list.map(x => x.zone))
    }) : '';
  const lines = [
    stopped ? tt(TX.ead.resStoppedLine, {
      c: tt(TX.ead.resCause[stopped])
    }) : '',
    limit ? tt(TX.ead.resLimit) : '',
    said('rowRead', by('read')),
    said('rowUnchanged', by('unchanged')),
    by('failed').length ? tt(TX.ead.rowFailed, {
      z: by('failed').map(x => `${zoneLabel(x.zone)} — ${whyText(x.code)}`).join(' ; ')
    }) : '',
    said('rowNotTried', by('not-tried').filter(x => x.code !== 'personal-undeclared')),
    by('not-tried').some(x => x.code === 'personal-undeclared') ? tt(TX.ead.rowSkippedPersonal, {
      z: zonesText(by('not-tried').filter(x => x.code === 'personal-undeclared').map(x => x.zone))
    }) : '', // la garde du lanceur a écarté la source : la licence n'est pas déclarée
    stopped ? tt(TX.ead.resNoNew, {
      h: 24
    }) : ''
  ].filter(Boolean);
  return {
    lines,
    level: stopped || limit || broke || by('failed').length ? 'warn' : 'ok',
    stopped,
    limit,
    broke,
    rows
  };
}
/** La sous-phase EAD de « Mettre à jour » : `base/ead-update { zones }` (seulement si le plan dit qu'il y a des documents à lire et que le compte est configuré) ; rend le résultat lu, ou null. Jamais sans la mise à jour du pilote. */
export async function eadUpdate(me, zones) {
  if (!S.ctx.launcher || E().job || !eadReadable() || !(S.ead.upd?.documents > 0)) return null;
  return runEad(me, zones.filter(z => eadZones().includes(z)));
}
/** SOG-0824 : la même sous-phase pour UN seul pays (« Mettre à jour ce pays »), après eadZoneCheck : une connexion, les mêmes bornes (celles du lanceur). */
export async function eadZoneUpdate(me, zone) {
  if (!S.ctx.launcher || E().job || !eadZones().includes(zone)) return null;
  const res = await runEad(me, [zone]);
  if (S !== me) return res;
  const pl = await readPlanOf(me, [zone]); // ce que la tentative a laissé : « Réessayer » et la ligne du bouton le lisent tout de suite
  if (S === me && pl) E().zones.set(zone, pl);
  return res;
}
/** Le travail `base/ead-update { zones }` : ce que chaque source en dit sur sa fiche, le résultat lu (eadResultOf) ou null. */
async function runEad(me, zones) {
  const e = E();
  const ctrl = new AbortController();
  e.job = {
    source: '*',
    ctrl
  };
  renderBuild();
  let final = null;
  try {
    final = await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'base',
      verb: 'ead-update',
      why: 'update-data', // SOG-0916 b (c)
      args: {
        zones
      }
    }, {
      onProgress: () => {},
      signal: ctrl.signal
    }));
  } catch {
    final = null;
  }
  if (S !== me) return null;
  e.job = null;
  const res = final?.state === 'done' ? eadResultOf(final.result) : null;
  if (res) {
    for (const x of final.result.results.slice(0, 40))
      if (SOURCE.test(String(x?.source))) say(x.source, x.state === 'failed' || x.state === 'not-tried' ? 'warn' : 'ok', [esc(
        eadSourceLine(x))]);
    e.last = res;
  }
  e.updAsked = false; // le plan se relit (déjà lu pour l'édition en vigueur)
  return res;
}
/** Un geste du bloc : « Lire avec l'EAD », « Arrêter » ; rien ne part si le poste est occupé. */
export function eadGesture(btn) {
  const id = btn.dataset.source || '',
    act = btn.dataset.act;
  if (!SOURCE.test(id) || !isEad(id)) return;
  if (act === 'ead-stop') return void E().job?.ctrl.abort();
  if (act === 'ead-take') return take(id, btn.dataset.zone || '');
}
