// V3 data — la carte de l'opération en cours que le lanceur refuse de doubler (SOG-0245) : laquelle (en mots, d'après le jeu et le verbe), depuis quand (UTC), où elle en est, si elle répond ; « Voir », « Arrêter » et,
// quand elle ne répond plus, « Libérer ». Le texte vient du lanceur sans confiance : `M.runningOf` le ramène à des champs bornés avant tout dessin. Le geste lui-même (le départ refusé, l'envoi refusé) est à
// follow.js et upload.js ; ici : le dessin, et les trois boutons.
import * as M from './model.js';
import {
  TX
} from './texts.js';
import {
  count,
  esc,
  lang,
  launcherState,
  ROUTE,
  S,
  tt
} from './state.js';
import {
  fmtDayZ,
  fmtZ
} from '../../frame/lib/time.js'; // heures en UTC (« 16:30Z »)
import {
  SETS,
  VERBS
} from '../../frame/lib/busy.js'; // les mots du cadre pour un jeu ou un verbe que l'écran ne nomme pas (SOG-0658)
import {
  follow
} from './follow.js';
import {
  renderBuild,
  runUnit
} from './panels.js';
import {
  byZone
} from './countries.js';
import {
  progressOn
} from './zoneop.js';

/** Le nom de l'opération, en mots : « Procédures · Télécharger (France, Royaume-Uni) » ; les mots de l'écran d'abord (quatre langues), puis ceux du cadre (SETS, VERBS : français seul) ; le jeu ou le verbe tel que le lanceur le nomme seulement quand aucun des deux n'a son mot. */
export function opName(r) {
  const set = M.own(TX.groups, r.set) || M.own(TX.setLabel, r.set) || M.own(TX.busy.sets, r.set),
    verb = M.own(TX.busy.verbs, r.verb),
    // les zones DITES par la vue du cadre (aerodb.zoneName, quatre langues), jamais leur code : une zone sans nom connu n'est pas dite et la parenthèse s'en va
    said = globalThis.FrameJobsView?.zoneWords?.(r.args?.zones, S.ctx.t, lang()) || '',
    zones = said ? ` (${said})` : '';
  const frame = (table, k) => typeof k === 'string' && Object.hasOwn(table, k) ? table[k] : '',
    text = [set ? tt(set) : frame(SETS, r.set) || r.set, verb ? tt(verb) : frame(VERBS, r.verb) || r.verb].filter(Boolean).join(' · ');
  return (text || '?') + zones;
}
/** Le nom de l'opération qui tient le poste, en mots (SOG-0696) : celle de cet écran (S.run, la mise à jour d'un pays, la chaîne, une publication, les routes, le synoptique) ou celle que le lanceur dit en
 *  cours (S.busy, S.other) ; '' quand l'écran ne sait pas la nommer. */
export function busyName() {
  const other = S.busy?.running || (S.other?.id ? M.runningOf(S.other) : null),
    named = o => {
      const n = opName(o);
      return n === '?' ? '' :
        n; // opName écrit « ? » d'une opération sans jeu ni verbe lisible : « pas de nom », jamais un point d'interrogation à l'écran (SOG-0929 d)
    };
  if (S.chain) return tt(TX.updateAll); // la chaîne d'abord : ses étapes (S.run) sont ses parties, la ligne dit « Tout mettre à jour »
  if (S.run?.verb) return named({
    set: S.run.set,
    verb: S.run.verb,
    args: S.run.args || {}
  });
  if (S.updating) return tt(S.updating === 'zones' ? TX.upd.update : TX
    .updateAll
  ); // SOG-0746 amendé : « Mettre à jour » de la base entre son départ et ses verbes (le plan du paquet, la prise : S.run n'est pas encore là) se nomme lui-même, du libellé du bouton pressé (« Tout mettre à jour » en tête de la base, « Mettre à jour » pour quelques pays) ; avant, le repli disait « une AUTRE opération » alors que c'était celle-ci
  if (S.zop) return tt(byZone(S.zop.zone, TX.cwb.update, TX.cwb.updateZone));
  if (other) return named(other);
  if (S.pub?.phase) return tt(TX.busy.verbs.publish);
  if (S.route?.phase) return named({
    set: 'route',
    verb: 'import-rad'
  });
  if (S.world?.phase === 'running') return named({
    set: 'weather',
    verb: 'world'
  });
  return '';
}
/** Les cartes où l'avancement de l'opération en cours se lit, sous les yeux de qui lit une ligne de cette carte (SOG-0927, la règle de l'ergonome : le lien « Voir son avancement » n'est pas dessiné quand l'avancement est dans la même carte, il n'y a rien à faire) :
 *  'chain' (la carte « Tout mettre à jour » : la marche de la chaîne), `panel:<jeu>` (le panneau d'un jeu : la marche de son travail), 'sheet' (la fiche d'un pays : le bouton devient son avancement). Une carte absente d'ici (la barre d'état, le bloc du mois, un paquet) garde le lien. */
export function progressCards() {
  const cards = [];
  if (S.chain || S.updating) cards.push('chain');
  // SOG-0746 amendé : la mise à jour de la base (S.updating) porte sa ligne du paquet — le pays, le poids, la barre, « Annuler ce paquet » — dans la carte de la base : aucun des gris de cette carte (ses boutons, la liste du mois, un paquet de pays) ne renvoie ailleurs
  if (S.updating) cards.push('panel:base', 'base');
  if (S.run?.set) cards.push(`panel:${S.run.set}`);
  // la marche d'un travail de la BASE se dessine dans la tête du panneau (opAreaHtml('base', 'head')) quand le geste y a été fait : la ligne grise de la tête l'a sous les yeux, sans lien (SOG-0927) ; le lien ne s'écrit que lorsque la marche est AILLEURS (un autre jeu, un autre endroit du geste)
  if (S.run?.set && M.panelOf(S.run.set, S.run.verb) === 'base' && ['head', 'chain'].includes(S.at || 'head')) cards.push('chain');
  if (S.cw?.sheet && progressOn(S.cw.sheet)) cards.push('sheet');
  return cards;
}
/** Une lecture que l'écran REPORTE parce qu'une opération tient le poste le dit (SOG-0929 d, la capture de l'utilisateur du 15 déc. 2026 : « Lecture de Téléchargements… » restait affichée pendant toute la construction, sans rien lire) : sa phrase `named`
 *  avec le nom de l'opération quand l'écran le sait, sinon `plain` ; l'appelant a vérifié que l'opération tourne (busyNow). */
export function deferredText(plain, named) {
  const op = busyName();
  return op ? tt(named, {
    op
  }) : tt(plain);
}
/** La raison grise « une opération est en cours » (SOG-0696 : « voyez son avancement » sans lien ni nom) : la phrase qui NOMME l'opération, puis le lien qui mène à l'endroit où son avancement se lit ; en HTML. `here` : la carte où la ligne est écrite
 *  (voir progressCards) ; sans lien quand l'avancement est dans cette carte. */
export function greyBusyHtml(here = '', mark = false) {
  const name = busyName(),
    seen = !!here && progressCards().includes(here),
    link = seen ? '' : ` <button type="button" class="d-link" data-act="see-busy">${esc(tt(TX.zx.seeBusy))}</button>`;
  const said = t => mark ? `<span data-reason="busy">${t}</span>` :
    t; // `mark` : la phrase seule porte la raison (data-reason), le lien reste à côté (la tête de la base : la phrase une fois, le lien sous « Mettre à jour »)
  if (name) return `${said(esc(tt(TX.zx.greyBusy, { op: name })))}${link}`;
  // une opération lancée ailleurs, que l'écran ne sait pas nommer : sa phrase, avec son point (celui de la ponctuation, le même dans les quatre langues), et le lien SEULEMENT si la carte de cette opération est à l'écran (S.busy, S.other)
  return `${said(`${esc(tt(TX.greyReason.busy))}.`)}${S.busy?.running || S.other?.id ? link : ''}`;
}
/** La raison grise d'un bouton, en HTML (SOG-0696, la règle de l'ergonome pour TOUT geste gris de raison « busy » : la phrase nomme l'opération et donne « Voir son avancement »). */
export function greyReasonHtml(reason, here = '') {
  return reason === 'busy' ? greyBusyHtml(here) : esc(tt(TX.greyReason[reason]));
}
/** Le lien « Voir son avancement » : la carte de l'opération, ou son avancement, vient sous les yeux. */
export function seeBusy() {
  const at = [...(S.body?.querySelectorAll(
    '[data-busy-card], [data-running], [data-publishing], [data-route-running], [data-world-running], [data-hydro-running], [data-scoop-running]'
  ) || [])].find(
    el => el
    .getClientRects().length);
  at?.scrollIntoView({
    block: 'center'
  });
}
/** L'heure de départ, en UTC (« 16:30Z », avec le jour et le mois quand ce n'est pas aujourd'hui), '' si le lanceur ne l'a pas dite. */
function startedText(r) {
  if (!r.started) return '';
  const d = new Date(r.started * 1000),
    now = new Date();
  return d.toISOString().slice(0, 10) === now.toISOString().slice(0, 10) ? fmtZ(d) : fmtDayZ(d);
}
/** La ligne de vie : « Toujours vivante », « Silencieuse depuis 2:05 min », « Ne répond plus (… ) », « Ne répond plus : son processus a disparu » ; '' si le lanceur n'en dit rien. */
function aliveText(r) {
  const t = M.clock(r.silent ?? 0);
  return r.alive ? tt(TX.busy[r.alive], {
    t
  }) : '';
}
/** Où un geste a été fait : 'sheet' (la fiche d'un pays), 'group' (le corps d'un paquet), 'todo' (le bloc « À faire ce mois-ci »), 'chain' (le bouton « Tout mettre à jour » de l'en-tête et sa marche ; le lien « la base seule » reste à la barre d'état), 'publish' (le panneau « Publier »), 'later' (les blocs « Quand ça change »), sinon 'head' (la barre d'état). */
export function placeOf(el) {
  const at = el?.closest;
  if (!at) return 'head';
  return el.closest('[data-sheet]') ? 'sheet' : el.closest('[data-group-body]') ? 'group' : el.closest('[data-todo]') ? 'todo' : el.closest(
    '[data-update-all]') && !el.closest('[data-base-only]') ? 'chain' : el.closest('[data-publish]') ? 'publish' : el.closest(
    '[data-later-blocks]') ? 'later' : 'head';
}
/** Un geste commence (un bouton touché) : l'endroit où il a été fait (S.at) et son numéro (S.gid : le fil de chaque pays de l'opération est celui du dernier geste). */
export function startGesture(el) {
  S.at = placeOf(el);
  S.gid = (S.gid || 0) + 1;
}
/** L'endroit où la carte de l'opération en cours se dessine : celui du geste refusé (S.busy.at), pour une autre opération trouvée en route la fiche ouverte, sinon la barre d'état ; null sans carte à dire. */
export function cardPlace() {
  const at = S.busy?.at || 'head';
  return S.busy ? at === 'sheet' && !S.cw?.sheet || at === 'group' && !S.cw?.grp ? 'head' : at : S.other?.id ? S.cw?.sheet ? 'sheet' :
    'head' : null; // la fiche ou le paquet du geste est refermé : la carte revient à la barre d'état
}
/** La carte de l'opération en cours, pour le panneau `panel` et l'endroit `place` : celle d'un départ ou d'un envoi refusés (S.busy, À L'ENDROIT du geste : la fiche, le paquet, le bloc du mois, la chaîne, « Publier »), ou celle d'une autre opération trouvée en route (S.other, la fiche
 *  ouverte ou la barre d'état) ; '' sans rien à dire, ou quand l'opération est celle dont la marche s'affiche (sauf si elle ne répond plus : la carte dit alors ce qui manque, avec « Libérer »). */
export function busyCardHtml(panel, place = 'head') {
  const where = cardPlace(),
    later = place === 'later' && !!S.cw?.lc?.nat?.deferred && !!
    where; // les routes NAT reportées pour cause d'opération en cours : la carte de celle-ci y est aussi
  if (where !== place && !later) return '';
  const fromOther = !S.busy && !!S.other?.id,
    r = S.busy ? !S.busy.panel || S.busy.panel === panel ? S.busy.running : null : fromOther ? M.runningOf(S.other) : null;
  if (!r || r.id === S.busyHidden || S.run && (r.alive === 'alive' || !r.alive)) return '';
  const p = M.runningProgress(r),
    at = startedText(r),
    bad = r.alive === 'quiet' || M.canRelease(
      r), // une opération qui ne donne plus signe de vie : ses lignes d'état sont des avertissements
    lines = [
      [at ? tt(TX.busy.started, {
        t: at
      }) : '', false],
      [r.step ? tt(TX.busy.step, {
        s: r.step
      }) : '', false],
      [p.total > 0 ? `${tt(TX.runCount, { n: runUnit(r.set, { unit: r.unit }, p.done), m: p.total })} · ${p.pct} %` : '', false],
      [aliveText(r), bad],
      [r.cancelling ? tt(TX.busy.cancelling) : '', false],
      [S.busy?.msg ? tt(TX.busy[S.busy.msg], {
        t: M.clock(r.silent ?? 0)
      }) : '', true]
    ].filter(l => l[0]);
  // SOG-0916 b : la phrase est celle du CADRE (« Le lanceur est pris : Base · Construire (fr, gb), depuis 2 min. », le nom du panneau des travaux, la durée mise en forme par le cadre ; « Votre demande partira dès qu'il aura fini. »
  // seulement si la demande attend vraiment dans sa file : `waits`), suivie du lien « Travaux du lanceur (n) » quand le lanceur donne la liste (sinon null : rien n'est dessiné)
  const B = S.ctx?.launcher?.busy,
    waits = !!S.busy && !!B?.pending?.(),
    said = B?.text?.({
      running: r
    }, {
      waits
    }) || '',
    jobs = B?.link?.() || null,
    // en gras SEULEMENT le nom du travail (l'ergonome, 11 déc. 2026 : la phrase entière en gras crie plus fort que « Mettre à jour ») : le nom est celui que le cadre a mis dans la phrase, lu de la même vue (FrameJobsView, la même
    // lecture que frame/lib/busy.js) ; introuvable dans la phrase, tout reste en encre courante (jamais un gras deviné)
    V = globalThis.FrameJobsView,
    jobName = r.id && V?.accept && V?.view ? V.view(V.accept({
      ok: true,
      place: {
        ...r
      }
    }), {
      t: S.ctx.t
    }).lines[0]?.name || '' : '',
    cut = jobName ? said.indexOf(jobName) : -1,
    saidHtml = cut < 0 ? esc(said) : `${esc(said.slice(0, cut))}<b>${esc(jobName)}</b>${esc(said.slice(cut + jobName.length))}`;
  return `<div class="f-card d-busy" data-busy-card${fromOther ? ' data-other' : ''} data-alive="${esc(r.alive || '')}" data-job="${esc(r.id)}"${r.cancelling ? ' data-cancelling' : ''} role="status">
    <p data-busy-name${waits ? ' data-busy-later' : ''}>${saidHtml}</p>
    ${lines.map(([l, warn]) => `<p class="${warn ? 'f-warn' : 'f-muted'}" data-busy-line>${esc(l)}</p>`).join('')}${jobs ? `
    <p class="f-muted"><a class="d-link" data-busy-jobs href="${esc(jobs.href)}">${esc(jobs.label)}</a></p>` : ''}
    ${p.total > 0 ? `<div class="d-bar" role="progressbar" aria-valuemin="0" aria-valuemax="${p.total}" aria-valuenow="${p.done}"><i style="width:${p.pct}%"></i></div>` : ''}
    <p class="d-verbs"><button type="button" data-busy-act="see">${esc(tt(TX.busy.see))}</button>
      <button type="button" data-busy-act="stop"${r.cancelling ? ' disabled' : ''}>${esc(tt(TX.busy.stop))}</button>${M.canRelease(r) ? `
      <button type="button" data-busy-act="release">${esc(tt(TX.busy.release))}</button>` : ''}
      <button type="button" data-busy-act="hide">${esc(tt(TX.busy.hide))}</button></p>${!r.cancelling && M.chartsPhase(r) ? `
    <p class="f-muted" data-stop-note>${esc(tt(TX.chartsStop))}</p>` : ''}</div>`;
}
/** SOG-0711 : un geste refusé parce que le poste est occupé n'est pas perdu : il passe par la file du CADRE (ctx.launcher.busy.later, frame/lib/busy.js : UNE demande par écran,
 *  « En attente : {geste} » avec « Annuler », reprise seule quand le poste est libre, abandonnée au démontage), jamais par une file de l'écran. `run` rejoue le geste ; s'il est refusé
 *  de nouveau, son propre refus le remet en file. Faux sans file (un cadre qui n'en donne pas : le geste reste refusé, la carte le dit). */
export function holdGesture(me, label, run) {
  const b = S.ctx?.launcher?.busy;
  if (typeof b?.later !== 'function') return false;
  b.later(label, async () => {
    if (S !== me) return; // l'écran est démonté ou refait : rien ne part
    S.other = null; // le poste est libre : ni l'état gris de l'opération d'avant ni sa carte ne retiennent le geste
    S.busy = null;
    return run();
  });
  // refused() dessine la carte AVANT de mettre la demande en file : on la redessine, la file la connaît maintenant (data-busy-later)
  renderBuild();
  return true;
}
/** Pose la carte d'une opération refusée (un envoi de fichier, par exemple) dans le panneau `panel`, à l'endroit `place` du geste (S.at, par défaut la barre d'état) ; l'écran reste gris tant qu'elle tourne et la suit (follow). */
export function showBusy(running, panel, place) {
  if (!running) return;
  S.busy = {
    running,
    panel,
    at: place || S.at || 'head'
  };
  S.busyHidden = null;
  S.other = S.other || {};
  renderBuild();
  if (!S.following) follow();
}
/** Un refus « une autre opération est en cours » lu sur n'importe quel chemin (l'état d'un pays, un plan, un envoi, la reprise des routes NAT) : `r` = { status: 409, reason, running }. La carte se dessine À L'ENDROIT du geste (`place`) ; sans `running` lisible (un lanceur ancien) la phrase seule, au même endroit. Rend vrai quand c'était ce refus
 *  (409 « busy », ni « updating » ni « code-changed »). */
export function refuseBusy(r, place) {
  if (!r || r.status !== 409 || r.reason === 'updating' || r.reason === 'code-changed') return false;
  if (M.noPlace(r))
    return false; // les places des LECTURES (ou de la voie rapide) sont prises et aucun travail n'est nommé : ce n'est pas une opération en cours, rien ne s'éteint (un geste ne dépend jamais du manque de place d'une lecture)
  const at = place || S.at || 'head',
    running = M.runningOf(r.running);
  if (running) showBusy(running, 'base', at);
  else {
    S.busy = null;
    S.other = S.other || {};
    S.otherAt = at;
    renderBuild();
    if (!S.following) follow();
  }
  return true;
}
/** Le travail dont la carte parle, d'après S.busy ou S.other. */
const current = () => S.busy?.running || (S.other?.id ? M.runningOf(S.other) : null);
/** « Voir » : relit le travail par son identifiant (ses signes de vie à jour, ou sa fin) et reprend son suivi : le travail d'un jeu connu reprend sa marche dans son panneau. */
async function see(me, r) {
  const v = await S.ctx.launcher.call(`${ROUTE}?id=${encodeURIComponent(r.id)}`);
  if (S !== me) return;
  if (v.ok === false && !v.state) {
    const why = (await launcherState(v)).text; // la cause, dite par le cadre : « ne répond pas » seulement de l'injoignable (SOG-0929)
    if (S !== me) return;
    return S.ctx.notify([tt(TX.busy.seeFailed), why].filter(Boolean).join(' '), 'err');
  }
  if (v.state && v.state !== 'running') { // il vient de finir : la carte s'efface, l'écran peut repartir
    S.busy = null;
    S.other = null;
    renderBuild();
    return S.ctx.notify(tt(TX.busy.ended), 'warn');
  }
  if (S.busy) S.busy.running = M.mergeRunning(S.busy.running, M.runningOf({
    ...v,
    id: r.id
  }));
  renderBuild();
  if (!S.following) follow();
}
/** « Arrêter » : l'annulation demandée au lanceur par l'identifiant ; l'opération s'arrête à sa prochaine vérification (« arrêt demandé »). */
async function stop(me, r) {
  const res = await S.ctx.launcher.call(`${ROUTE}/cancel`, {
    id: r.id
  });
  if (S !== me) return;
  if (res.ok === false) return S.ctx.notify(tt(TX.busy.stopFailed), 'err');
  if (S.busy) S.busy.running = {
    ...S.busy.running,
    cancelling: true
  };
  else if (S.other?.id) S.other = {
    ...S.other,
    cancelling: true
  };
  renderBuild();
}
/** « Libérer » : le lanceur rend la main à l'écran pour une opération qui ne répond plus (cette seule poste). 409 « alive » : elle a donné signe de vie, il faut d'abord l'arrêter ; 409 « not-running » ou 410 : elle n'y est plus. */
async function release(me, r) {
  const res = await S.ctx.launcher.call(`${ROUTE}/release`, {
    id: r.id
  });
  if (S !== me) return;
  if (res.ok === false && res.status === 409 && res.reason === 'alive') {
    if (S.busy) S.busy.msg = 'aliveFirst';
    renderBuild();
    return S.ctx.notify(tt(TX.busy.aliveFirst, {
      t: M.clock(r.silent ?? 0)
    }), 'warn');
  }
  if (res.ok === false && !(res.status === 409 && res.reason === 'not-running') && res.status !== 410) return S.ctx.notify(tt(TX.busy
    .releaseFailed), 'err');
  S.busy = null;
  S.other = null; // l'écran peut repartir
  renderBuild();
  S.ctx.notify(tt(res.ok === false ? TX.busy.ended : TX.busy.released), res.ok === false ? 'warn' : 'ok');
}
/** Un bouton de la carte : « Voir », « Arrêter », « Libérer » ou « Masquer » (la carte seule : l'opération continue, l'écran reste gris). */
export function busyAct(act) {
  const me = S,
    r = current();
  if (!r) return;
  if (act === 'hide') {
    S.busyHidden = r.id; // la carte seule s'efface : l'opération continue, l'écran reste gris jusqu'à sa fin
    S.busy = null;
    return renderBuild();
  }
  if (act === 'see') return see(me, r);
  if (act === 'stop') return stop(me, r);
  if (act === 'release' && M.canRelease(r)) return release(me, r);
}
