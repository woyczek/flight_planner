// V3 data — « Mettre à jour ce pays » et le fil de la dernière opération d'UN pays (SOG-0262, lot D1, l'essai réel) : le geste de la fiche enchaîne, sans aucune question, la prise du fichier vu dans Téléchargements, le téléchargement et la construction de CE pays ; le bouton DEVIENT son avancement
// sur place (l'étape en mots, « 2 sur 3 », une barre, « Arrêter »), puis la fiche garde, sous l'état, le FIL de cette opération étape par étape (« pris à 14:20Z · téléchargé · construit ») jusqu'à l'opération suivante : une étape en échec y reste avec sa raison et « Réessayer ». Rien d'éphémère : ni notification
// seule, ni fenêtre « reconstruire » ; quand le pays reste « pas à jour » la fiche en dit la raison du lanceur. Le fil est aussi tenu pour les gestes d'un paquet, du bouton du haut ou d'une ligne du mois (threadRecord, appelé à chaque fin de travail de la base) : la fiche d'un pays ne montre que SON fil.
import * as M from './model.js';
import {
  TX
} from './texts.js';
import {
  busyNow,
  count,
  esc,
  refusedText,
  S,
  touched,
  tt
} from './state.js';
import {
  fmtDayZ,
  fmtZ
} from '../../frame/lib/time.js';
import {
  renderBuild,
  selectionOf,
  sourcesWhy
} from './panels.js';
import {
  launch,
  settle
} from './follow.js';
import {
  fetchStatus,
  zoneReasons,
  zoneState
} from './status.js';
import {
  greyBusyHtml,
  refuseBusy
} from './busy.js';
import {
  updateGate
} from './update.js';
import {
  badgeOf,
  byZone,
  forgetReads
} from './countries.js';
import {
  eadResultOf,
  eadRetry,
  eadStop,
  eadZoneCheck,
  eadZoneUpdate,
  eadZoneVerdict,
  wantEadPlan
} from './ead.js';
import {
  packageCancelHtml,
  packageProgress,
  packageStop,
  packageUpdate
} from './package.js'; // SOG-0746 amendé : le paquet complet de CE pays, par la même fonction que « Mettre à jour »
import {
  progressLineHtml
} from './progress_line.js';

const ZONE = /^[a-z0-9_-]{2,12}$/;
/** Le mot d'une étape dans une phrase d'échec. */
const WORD = {
  pick: () => TX.zx.thWPick,
  download: () => TX.zx.thWDl,
  ead: () => TX.zx.thWEad,
  package: () => TX.zx.thWPkg,
  build: () => TX.zx.thWBuild
};
/** L'heure d'une étape, en UTC (« 14:20Z »), comme celle de la carte de l'opération en cours ; avec le jour et le mois (« 11/11 14:20Z ») quand ce n'est pas aujourd'hui (le fil lu dans le journal du lanceur peut dater d'avant). */
const timeOf = ms => new Date(ms).toISOString().slice(0, 10) === new Date().toISOString().slice(0, 10) ? fmtZ(new Date(ms)) : fmtDayZ(
  new Date(ms));
/** Le fil de la dernière opération de ce pays d'après le journal du lanceur (base/last, K191 : il survit au rechargement de la page) : le même objet que celui que la page tient en mémoire ; null sans opération de ce pays dans le journal ou sans journal lu. */
function journalThread(zone) {
  const lt = S.cw?.last?.data ? M.lastThread(S.cw.last.data, zone) : null;
  if (!lt) return null;
  return {
    zone,
    gid: -1,
    state: 'done',
    t0: lt.at,
    at: lt.at,
    fixed: null,
    journal: true,
    steps: lt.steps.map(s => ({
      k: s.k,
      st: s.st,
      at: s.at,
      why: s.st !== 'fail' ? '' : s.k === 'ead' ? eadZoneVerdict(eadResultOf(s.v.result), zone).why : whyOf(s.k, s
        .v) // SOG-0824 : l'étape de l'EAD relue au journal
    }))
  };
}
/** Un fil du journal doit dépasser celui de la mémoire d'au moins ceci (ms) pour le remplacer : les horloges du lanceur et de la page peuvent différer. */
const SKEW = 60e3;
/** Le fil à dire pour ce pays : celui que la page tient (le geste de la fiche, ou la fin d'un travail suivi ici), fusionné avec le journal du lanceur : le plus récent des deux ; sans fil en mémoire (page rechargée), celui du journal. */
export function threadOf(zone) {
  const mem = S.cw?.thread.get(zone),
    jr = journalThread(zone);
  if (!jr) return mem || null;
  if (!mem || mem.state === 'running') return mem || jr;
  const memAt = Math.max(mem.t0 || 0, ...mem.steps.map(s => s.at || 0));
  return jr.at > memAt + SKEW ? jr : mem;
}
/** Un fil neuf pour un pays : le numéro du geste (S.gid), l'état ('running' tant que le geste de la fiche tourne, 'done' sinon : l'état affiché se déduit des étapes), les étapes. */
function newThread(zone, state, keys = []) {
  const t = {
    zone,
    gid: S.gid || 0,
    state,
    t0: Date.now(),
    steps: keys.map(k => ({
      k,
      st: 'todo',
      at: 0,
      why: ''
    })),
    fixed: null
  };
  S.cw.thread.set(zone, t);
  return t;
}
/** L'étape `k` d'un fil (créée, dans l'ordre des étapes, si elle manque). */
function stepOf(t, k) {
  let s = t.steps.find(x => x.k === k);
  if (!s) {
    s = {
      k,
      st: 'todo',
      at: 0,
      why: ''
    };
    t.steps.push(s);
    t.steps.sort((a, b) => M.STEP_KEYS.indexOf(a.k) - M.STEP_KEYS.indexOf(b.k));
  }
  return s;
}
/** Pourquoi une étape a échoué, en mots : les sources qui ont refusé (téléchargement), le code de la construction, les fichiers attendus et pas là (prise). Tout vient du lanceur et a déjà été borné par le modèle des résultats ; le texte est échappé au dessin. */
function whyOf(key, v) {
  if (key === 'download') return v.failed?.length ? sourcesWhy(v.failed.map(f => ({
    source: f.source,
    code: f.error,
    status: f.status ?? null,
    offline: f.offline === true,
    host: f.host || '',
    sentence: !!f.message
  }))) : tt(TX.fetchError.unknown);
  if (key === 'build') return M.own(TX.zoneError, v.error) ? tt(M.own(TX.zoneError, v.error)) : tt(TX.zoneError.unknown);
  const names = [...new Set((v.missing || []).map(m => String(m.expected || '').slice(0, 120)).filter(Boolean))].slice(0, 4).join(', ');
  return names ? tt(TX.zx.thPickMissing, {
    f: names
  }) : tt(TX.zx.thPickNone);
}
/** Retient, pour chaque pays du travail (S.ids), ce que sa fin dit de CE pays (fait, rien de nouveau, en échec, arrêté) : appelée à la fin de chaque travail réel de la base (prise, téléchargement, construction). Un geste qui n'a pas commencé de fil (un paquet, le bouton du haut, une ligne du mois) en
 *  commence un, qui reste jusqu'au geste suivant. */
export function threadRecord(set, verb, out) {
  const key = verb === 'fetch' ? 'download' : verb === 'build' ? 'build' : verb === M.PICKUP.verb ? 'pick' : null;
  if (set !== 'base' || !key || !out || !S?.cw) return;
  for (const zone of S.ids || []) {
    if (!ZONE.test(zone)) continue;
    let t = S.cw.thread.get(zone);
    if (!t || t.gid !== (S.gid || 0)) t = newThread(zone, 'done');
    const v = M.stepVerdict(key, out, zone),
      s = stepOf(t, key);
    s.st = v.st;
    s.at = Date.now();
    s.why = v.st === 'fail' ? whyOf(key, v) : '';
  }
}
/** L'état d'un fil : 'running' (le geste de la fiche tourne), 'failed' (une étape en échec), 'stopped' (arrêté), 'done'. */
function stateOf(t) {
  return t.state === 'running' ? 'running' : t.steps.some(s => s.st === 'fail') || t.fixed?.level === 'err' ? 'failed' : t.steps.some(s => s
    .st === 'stop') ? 'stopped' : 'done';
}
/** Le signe d'une étape : fait ou rien de nouveau (✓), en échec (✗), pas encore fait ou arrêté (○). */
const okOf = s => s.st === 'done' || s.st === 'same' ? 'yes' : s.st === 'fail' ? 'no' : 'todo';
/** Le texte d'une étape dans le fil : « pris à 14:20Z », « téléchargé à 14:21Z : rien de nouveau », « construit à 14:23Z », « téléchargé : HTTP 404 », « construit : pas fait ». */
function stepText(s, t) {
  const T = TX.zx,
    at = s.at ? timeOf(s.at) : '';
  if (s.k === 'package' && s.why) return s
    .why; // SOG-0746 amendé : la phrase du paquet non pris (« Paquet complet · Pays-Bas non pris : 1 Go demandé, 400 Mo libres. », annulé, édition changée…) est celle de la ligne de « Mettre à jour », dite telle quelle
  if (s.st === 'fail') return tt(T.thFail, {
    w: tt(WORD[s.k]()),
    r: s.why
  });
  if (s.nobuild) return tt(T
    .thNoBuild
  ); // rien à construire après la prise, le téléchargement ou l'EAD : l'étape n'a pas d'heure (SOG-0824 : avant, « construit à  : rien n'a changé »)
  if (s.st === 'done') return tt({
    pick: T.thPick,
    download: T.thDl,
    ead: T.thEad,
    package: T.thPkg,
    build: t?.reread ? TX.gn.thReread : T.thBuild // une relecture dit « relu à … », jamais « construit » (SOG-0568)
  } [s.k], {
    t: at
  });
  if (s.st === 'same') return s.k === 'download' ? tt(T.thDlSame, {
    t: at
  }) : s.k === 'build' ? tt(t?.reread ? TX.gn.thReread : T.thBuildSame, {
    t: at
  }) : tt(s.k === 'ead' ? T.thEad : s.k === 'package' ? T.thPkg : T.thPick, {
    t: at
  });
  return tt(T.thNotYet, {
    w: tt(WORD[s.k]())
  });
}
/** Le signe d'une étape, avec le mot qui le dit pour qui ne voit pas la forme. */
const signHtml = ok => `<span class="d-tk" role="img" aria-label="${esc(tt(TX.zx[{ yes: 'twYes', todo: 'twTodo', no: 'twNo', na: 'twNa' }[ok]]))}">${M.SIGN[ok]}</span>`;
/** La liste des étapes d'un fil (celle de la marche comme celle du fil fini). `current` : l'étape en cours (elle porte data-current). */
function stepsHtml(t, current = '', retry = true) {
  const failed = t.steps.filter(s => s.st === 'fail').pop();
  return `<ol class="d-thr" data-thread-steps>${t.steps.map(s => `<li data-thread-step="${esc(s.k)}" data-ok="${okOf(s)}" data-st="${esc(s.st)}"${s.k === current ? ' data-current' : ''}>${signHtml(okOf(s))} <span data-thread-text>${esc(stepText(s, t))}</span>${retry && s === failed && (s.k !== 'ead' || eadRetry(t.zone)) ? ` <button type="button" class="d-link" data-act="zop-retry" data-zone="${esc(t.zone)}"${busyNow() ? ' disabled' : ''}>${esc(tt(TX.upd.retry))}</button>${busyNow() ? ` <span class="f-muted" data-grey="busy">${greyBusyHtml('sheet')}</span>` : ''}` : ''}</li>`).join('')}</ol>`;
}
/** La phrase du bilan d'un fil fini, d'après l'état du pays tel que le lanceur le dit maintenant : { level, text, why } ; why : la raison dite, pour ne pas la redire sous l'état. */
function bilanOf(t) {
  const T = TX.zx;
  if (t.fixed) return t.fixed;
  const bad = t.steps.find(s => s.st === 'fail');
  if (bad) return {
    level: 'err',
    text: '' // la ligne « ✗ … : <raison> » et « Réessayer » le disent : une seule fois (SOG-0368), pas de « Arrêté à l'étape … »
  };
  if (t.steps.some(s => s.st === 'stop')) return {
    level: 'warn',
    text: tt(T.thStopped)
  };
  const st = S.status?.zones && Object.hasOwn(S.status.zones, t.zone) ? zoneState(t.zone) : null;
  if (!st) return {
    level: 'warn',
    text: tt(byZone(t.zone, T.thUnread, T.thUnreadZone))
  };
  // SOG-0823 : « à jour » ne s'écrit que si la pastille de la fiche ne signale rien ; sinon son mot est le motif. Rien tant qu'elle n'est pas lue (une opération en cours, la validité des routes)
  const badge = st === 'up-to-date' ? badgeOf(t.zone) : null;
  if (badge && (badge.pending || badge.tone === 'busy')) return {
    level: 'warn',
    text: ''
  };
  if (badge && badge.tone === 'ok') return {
    level: 'ok',
    text: tt(byZone(t.zone, T.thOk, T.thOkZone))
  };
  const why = badge ? badge.text : zoneReasons(t.zone).join(' ; ');
  return {
    level: 'warn',
    text: why ? tt(byZone(t.zone, T.thStale, T.thStaleZone), {
      r: why
    }) : tt(byZone(t.zone, T.thStaleBare, T.thStaleBareZone), {
      s: tt(TX.zst[st])
    })
  };
}
/** Le fil de la dernière opération de CE pays : le titre, les étapes (avec « Réessayer » sur la dernière en échec), le bilan en une ligne ; '' sans fil ou pendant le geste de la fiche (l'avancement est alors à la place du bouton). */
export function threadHtml(zone) {
  const t = threadOf(zone);
  if (!t || (S.zop?.zone === zone)) return '';
  if (t.until && Date.now() >= t.until) return ''; // SOG-0824 : une suspension finie ne s'écrit plus : le fil qui la disait s'en va
  const b = bilanOf(t);
  return `<div class="d-thread" data-sheet-thread data-thread-state="${stateOf(t)}"${t.journal ? ' data-thread-from="journal"' : ''}><p class="d-thr-h"><b>${esc(tt(byZone(zone, TX.zx.thTitle, TX.zx.thTitleZone)))}</b></p>${t.steps.length ? stepsHtml(t) : ''}
    ${b.text ? `<p class="${b.level === 'ok' ? 'f-ok' : b.level === 'err' ? 'f-warn' : 'f-muted'}" data-thread-bilan data-level="${b.level}">${esc(b.text)}</p>` : ''}</div>`;
}
/** L'alerte de taille du constructeur sur la fiche d'un pays (SOG-0358) : UNE ligne calme par fichier publié au-delà de la moitié du plafond de lecture du cadre, la phrase du lanceur telle quelle (texte seulement : bornée par le modèle, échappée ici), sans geste
 *  et sans point d'alerte ; '' sans alerte (le journal du lanceur survit au rechargement, la ligne aussi). */
export function bigHtml(zone) {
  const rows = S.cw?.last?.data ? M.bigOf(S.cw.last.data, zone) : [];
  return rows.map(b => `<p class="f-muted" data-sheet-big>${esc(b.message)}</p>`).join('');
}
/** Le geste de la fiche (ou un travail de la base qui compte ce pays) est-il en cours ? */
export const progressOn = zone => S.zop?.zone === zone || (!!S.run && S.run.set === 'base' && S.run.verb !== 'purge' && !!S.ids?.includes(
  zone));
/** L'avancement EN PLACE du bouton : l'étape en mots, « n sur m », la barre, les étapes, « Arrêter ». Pour le geste de la fiche : ses étapes ; pour un travail de la base qui compte ce pays (un paquet, le bouton du haut) : l'étape du travail et son compte. */
export function progressHtml(zone) {
  const z = S.zop?.zone === zone ? S.zop : null,
    t = z ? S.cw.thread.get(zone) : null,
    stopping = z ? z.stopped : S.run?.phase === 'stopping',
    T = TX.zx;
  let step, n, m, pct, cur = '',
    pk = null;
  if (z && t) {
    const phase = z.phase;
    cur = M.STEP_KEYS.includes(phase) ? phase : '';
    const view = S.run && S.view?.step ? ` ${S.view.step}` : '',
      p = S.run && S.view ? M.progress(S.view, S.ids) : {
        done: 0,
        total: 0,
        pct: 0
      },
      part = p.total > 0 ? p.done / p.total : 0,
      sp = M.stepProgress(t.steps, part);
    pk = phase === 'package' ? packageProgress() :
      null; // SOG-0746 amendé : l'étape du paquet complet dit le pays et le poids, porte l'avancement et « Annuler ce paquet » : la ligne du paquet (package.js), la même que sous la barre d'état de la base
    step = (phase === 'status' ? tt(byZone(zone, T.pgStatus, T.pgStatusZone)) : phase === 'again' ? tt(byZone(zone, T.pgAgain, T
      .pgAgainZone)) : tt({
      pick: T.pgPick,
      download: T.pgDl,
      ead: TX.ead.running,
      build: z.reread ? TX.gn.pgReread : byZone(zone, T.pgBuild, T.pgBuildZone)
    } [phase] || byZone(zone, T.pgStatus, T.pgStatusZone))) + (z.reread ? '' :
      view); // la relecture ne reprend pas l'étape « Construction » du lanceur : elle dit son mot
    m = t.steps.length;
    n = m ? Math.min(sp.done + 1, m) : 0;
    pct = sp.pct;
  } else {
    const p = S.view ? M.progress(S.view, S.ids) : {
      done: 0,
      total: 0,
      pct: 0
    };
    step = (S.view?.step ? String(S.view.step) : tt({
      fetch: T.pgDl,
      build: byZone(zone, T.pgBuild, T.pgBuildZone),
      pickup: T.pgPick
    } [S.run?.verb] || byZone(zone, T.pgBuild, T.pgBuildZone)));
    n = p.done;
    m = p.total;
    pct = p.pct ?? 0;
  }
  const after = `${t ? stepsHtml(t, cur, false) : ''}
    <p class="d-verbs"><button type="button" ${z ? 'data-act="zop-stop"' : 'data-verb="stop"'}${stopping ? ' disabled' : ''}>${esc(tt(TX.stop))}</button>${stopping ? ` <span class="f-muted" data-grey="stopping">${esc(tt(TX.stopping))}</span>` : ''}</p>`,
    attrs = ` data-sheet-progress data-zone="${esc(zone)}" data-phase="${esc(z ? z.phase : S.run?.verb || '')}"`;
  return progressLineHtml(pk ? {
    step: stopping ? tt(TX.stopping) : pk.step,
    count: pk.count,
    gap: '',
    inline: packageCancelHtml(pk.source),
    max: pk.max,
    now: pk.now,
    pct: pk.pct,
    indeterminate: pk.indeterminate,
    attrs,
    after
  } : {
    step: stopping ? tt(TX.stopping) : step,
    count: m > 0 ? tt(TX.runCount, {
      n,
      m
    }) : '',
    max: m || 0,
    now: n || 0,
    pct: pct || 0,
    indeterminate: !(m > 0),
    attrs,
    after
  });
}
/** « Arrêter » pendant le geste de la fiche : le travail en cours reçoit l'arrêt, les étapes qui suivent ne partent pas. */
export function zopStop() {
  if (!S.zop) return;
  S.zop.stopped = true;
  S.run?.ctrl.abort();
  if (S.zop.phase === 'package') packageStop(); // SOG-0746 amendé : la prise du paquet n'est pas un travail de S.run
  if (S.zop.phase === 'ead') eadStop();
  renderBuild();
}
/** « Réessayer » sur l'étape en échec du fil : le geste de la fiche recommence (l'état est relu : seul ce qui manque est refait). */
export function zopRetry(zone) {
  if (!ZONE.test(zone || '') || S.zop) return;
  S.gid = (S.gid || 0) + 1;
  S.at = 'sheet';
  return zoneUpdate(zone);
}
/** Lance le travail d'une étape par le suiveur ordinaire (la fin se dit dans le fil par threadRecord) ; la prise passe par son plan à blanc, sans question (finishPlan). */
async function runStep(me, key, zone, personal, gesture = false) {
  S.lastOp = null;
  if (key === 'pick') return settle(me, await launch('base', M.PICKUP.verb, {
    zones: [zone],
    personal,
    dry: true
  }, [zone], true, {
    zones: [zone],
    personal
  }), true);
  const verb = key === 'download' ? 'fetch' : 'build';
  return settle(me, await launch('base', verb, M.setArgs('base', verb, {
    ids: [zone],
    personal,
    gesture // seul le téléchargement le porte (setArgs l'ignore pour la construction)
  }), [zone]), true);
}
/** Ferme le geste de la fiche : le fil devient celui d'une opération finie, l'écran est libre (les lectures « à relire » repartent au dessin). */
function end(me) {
  if (S !== me) return;
  const t = S.cw.thread.get(S.zop?.zone);
  if (t) t.state = 'done';
  S.zop = null;
  renderBuild();
  wantEadPlan(); // SOG-0824 : après une lecture ou un refus, le plan de l'EAD se relit (sinon rien)
}
/** « Mettre à jour ce pays » : lit l'état du pays, puis enchaîne, sans question, la prise du fichier vu dans Téléchargements, le téléchargement de ce qui manque et la construction (relue : rien à construire se dit) ; au premier échec la chaîne s'arrête, le fil le garde avec sa raison. Un départ
 *  refusé (« une autre opération est en cours ») dessine la carte de cette opération à la place du bouton ; l'avancement et le fil sont sur la fiche. */
export async function zoneUpdate(zone, opts = {}) {
  const me = S;
  if (!ZONE.test(zone || '') || !S.d?.cov?.ids?.includes(zone) || updateGate([zone]).disabled) return;
  const gesture = touched(), // le toucher du bouton, lu ICI (avant tout await) ; porté par le seul téléchargement (runStep)
    personal = selectionOf([zone]).personal,
    prev = S.cw.thread.get(zone), // le fil d'avant : gardé si ce geste est refusé avant de rien faire
    t = newThread(zone, 'running');
  t.reread = opts.reread ===
    true; // SOG-0568 : une relecture (le lecteur de la suite relit ce que le poste détient : aucun téléchargement) ; ses étapes disent « relu », pas « construit »
  S.zop = {
    zone,
    phase: 'status',
    stopped: false,
    reread: t.reread
  };
  S.lastOp = null;
  S.busy = null;
  renderBuild();
  const st0 = await fetchStatus([zone]);
  if (S !== me) return;
  if (!st0) { // l'état n'a pas pu être lu : rien n'est parti ; une opération en cours dit laquelle
    const f = S.statusRefused;
    if (f && refuseStatus(f)) {
      if (prev) S.cw.thread.set(zone, prev);
      else S.cw.thread.delete(zone);
    } else t.fixed = {
      level: 'err',
      text: tt(byZone(zone, TX.zx.thNoState, TX.zx.thNoStateZone))
    };
    return end(me);
  }
  const dp = M.downloadPlan(st0, [zone]),
    seen = (st0.zones?.[zone]?.reasons || []).some(r => r.code === 'pickup-waiting' && r.zip);
  // SOG-0824 (Q-0206 : « une connexion à chaque pays mis à jour depuis sa fiche ») : le plan de l'EAD de CE pays est relu au geste ; ni une relecture ni la fiche d'un pays à jour (sa ligne n'annonce aucune lecture) n'ouvrent de connexion
  const ead = opts.reread || dp.upToDate.includes(zone) ? null : await eadZoneCheck(me, zone);
  if (S !== me) return;
  const keys = opts.reread ? ['build'] : M.stepsFor({
    seen,
    fetch: dp.fetch.includes(zone) || opts.retake === true || opts.gain ===
      true, // retenter la prise sur le site d'un pays construit sur un dépôt dont l'édition n'est pas connue (SOG-0368) ; ou lire la pièce qui manque à un pays à jour : une page, rien d'autre (SOG-0568)
    ead: ead?.read === true,
    pkg: dp.pkg.includes(
      zone) // SOG-0746 amendé : le paquet complet de ce pays, sans question, par la même fonction que « Mettre à jour »
  });
  if (!opts.reread && !seen && !dp.fetch.includes(zone) && !dp.build.includes(zone) && !dp.pkg.includes(zone) && !ead?.read && opts
    .retake !== true && opts.gain !==
    true) { // rien que le lanceur puisse faire seul pour ce pays
    if (ead
      ?.outcome) { // SOG-0824 : la cause est dite sous le bouton éteint, une fois ; « Dernière opération » ne dit que l'issue de l'EAD
      t.steps = [{
        k: 'ead',
        st: 'fail',
        at: 0,
        why: ead.outcome
      }];
      t.until = ead.until;
      return end(me);
    }
    const why = zoneReasons(zone).join(' ; ');
    t.fixed = {
      level: 'warn',
      text: ead?.pending && (ead.why || why) ? ead.why || tt(TX.zx.stWhy, {
          r: why
        }) // des documents EAD attendent : jamais « Rien à faire » (SOG-0824), la cause avec les mots de la fiche
        :
        tt(byZone(zone, TX.zx.thNothing, TX.zx.thNothingZone))
    };
    return end(me);
  }
  t.steps = keys.map(k => ({
    k,
    st: 'todo',
    at: 0,
    why: ''
  }));
  renderBuild();
  for (let i = 0; i < keys.length; i++) {
    const s = stepOf(t, keys[i]);
    if (S.zop.stopped) {
      s.st = 'stop';
      break;
    }
    if (keys[i] === 'build' && i > 0) { // après la prise ou le téléchargement : l'état est relu, rien à construire se dit
      S.zop.phase = 'again';
      renderBuild();
      const st1 = await fetchStatus([zone]);
      if (S !== me) return;
      const plan = st1 ? M.updatePlan(st1, [zone]) : null;
      if (plan && !plan.build.some(b => b.zone === zone)) {
        s.st = 'same';
        s.nobuild = true;
        break;
      }
    }
    S.zop.phase = keys[i];
    renderBuild();
    if (keys[i] ===
      'ead') { // SOG-0824 : l'EAD de ce seul pays ; un échec ne retient pas la construction de ce qui est là (« le reste continue »)
      const res = await eadZoneUpdate(me, zone);
      if (S !== me) return;
      s.at = Date.now();
      if (S.zop.stopped) {
        s.st = 'stop';
        break;
      }
      Object.assign(s, eadZoneVerdict(res, zone));
      forgetReads(false, true); // le jeu posé : la fiche de la source se relit
      continue;
    }
    if (keys[i] ===
      'package'
    ) { // SOG-0746 amendé : la même fonction que « Mettre à jour » (package.js), pour CE pays seul ; sa ligne (le pays et le poids, l'avancement, « Annuler ce paquet ») est celle de l'avancement ci-dessus ; rien n'est pris sans le plan
      const res = (await packageUpdate(me, [zone])).find(r => r.zone === zone);
      if (S !== me) return;
      s.at = Date.now();
      s.st = res?.st || (S.zop.stopped ? 'stop' :
        'same'
      ); // « Arrêter » coupe aussi la prise du paquet (zopStop) : sa phrase (annulé : rien n'est installé…) reste celle de l'étape
      s.why = res?.text || '';
      if (s.st === 'fail' || s.st === 'stop') break; // pas de paquet, rien à construire : la phrase de l'étape dit pourquoi
      continue;
    }
    await runStep(me, keys[i], zone, personal, gesture);
    if (S !== me) return;
    const op = S.lastOp;
    if (!op) { // refusé au départ (la carte de l'opération en cours est dessinée) ou rien de pris : l'étape est en échec, dite
      s.st = 'fail';
      s.at = Date.now();
      s.why = S.result?.refused ? S.result.refused.key === 'busy' ? tt(TX.zx.thRefused) : refusedText(S.result.refused) : whyOf(keys[i], {
        missing: []
      });
      break;
    }
    const v = M.stepVerdict(keys[i], op.out, zone);
    if (v.st === 'fail' || v.st === 'stop') break;
  }
  S.zop.phase = 'again';
  renderBuild();
  await fetchStatus([zone]); // l'état du pays tel que le lanceur le dit maintenant : le bilan le lit
  if (S !== me) return;
  end(me);
}
/** Un refus « une autre opération est en cours » de la lecture de l'état : la carte à l'endroit du geste ; faux si ce n'en était pas un. */
function refuseStatus(f) {
  return refuseBusy(f, S.at);
}
/** Le nombre de pays dit en mots (« 9 pays »), pour les boutons de la liste du mois. */
export const countryWord = n => count('country', n);
