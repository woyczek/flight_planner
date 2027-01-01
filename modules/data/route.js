// V3 data — la ligne « Route (RAD, points FRA) » (SPEC § 5.7, SOG-0125) : une ligne de plus dans la rangée des sources des procédures, avec « Importer de Téléchargements ». Le geste est celui des
// prises de fichiers : le plan à blanc du travail route/import-rad d'abord (les classeurs trouvés par motif, leurs cycles et leur taille), une question qui les nomme, l'import des seuls classeurs montrés, puis les cycles
// présents et leur date. L'état de la ligne est celui des autres jeux (model_route.routeState) ; il se lit d'UNE source, la vue `route/rad-state` du lanceur (les noms des fichiers de data/local/rad/ : readRouteState), jamais d'un
// index ni d'une mémoire de la page. Ne calcule aucune route et ne lit aucun classeur : le travail du lanceur le fait.
import * as M from './model.js';
import {
  chap
} from './chapters.js'; // le niveau de chaque chapitre : meta.js (LEVELS), rien n'est dessiné au-dessus du niveau de la page
import {
  TX
} from './texts.js';
import {
  greyReasonHtml
} from './busy.js';
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne bouge ni le défilement ni la frappe
import {
  busyNow,
  catSource,
  count,
  dateWords,
  esc,
  kind,
  lang,
  li,
  ROUTE,
  refusedText,
  S,
  tt,
  unknownEnd,
  withSaid
} from './state.js';
import {
  linkHtml,
  load
} from './screen.js';
import {
  plural
} from '../../frame/lib/plural.js'; // la forme de la ligne FRA non lue (une, plusieurs)
import {
  renderBuild
} from './panels.js';
import {
  uploadHtml,
  uploadOff
} from './upload.js';

/** L'état de la ligne au montage : aucune phase, aucun plan ni résultat, ni cycle lu (readRouteState, à chaque load()). */
export const routeInit = () => ({
  phase: null, // null | 'planning' | 'asking' | 'running'
  step: '',
  plan: null, // le plan montré dans la question : { files, failed } (l'import réel n'envoie que ces classeurs, nom et taille)
  result: null, // la dernière fin : { kind: 'none' | 'failed' | 'cancelled' | 'refused' | 'done' | 'partial' | 'not-shown', ... }
  held: null, // ce que la vue route/rad-state du lanceur a dit : { read: true, rad: [dates], fra: [dates] } ; null : pas lue (pas de lanceur, verbe inconnu, lecture sans réponse)
  focus: false, // l'adresse demandait cette ligne (?source=eurocontrol_rad) : groupe et ligne ouverts, la ligne amenée à l'écran (showRoute)
  target: false // la même adresse : la ligne porte la marque d'une cible de lien (data-target, le contour de la fiche de #roadmap?fiche=) tant que l'écran est monté
});
/** L'état du bouton : { disabled, reason } — le lanceur du poste, une opération déjà en cours (la nôtre comprise), le lanceur qui connaît le verbe. */
export function routeGate() {
  const reason = !S.ctx.launcher ? 'no-launcher' : S.route.phase || busyNow() ? 'busy' : !S.known.includes(M.ROUTE_JOB.key) ?
    'unknown-verb' : '';
  return {
    disabled: !!reason,
    reason
  };
}
/** Lit les cycles RAD et FRA que ce poste tient : le travail `route/rad-state` du lanceur (lecture seule, à côté de tout autre travail, ni réseau ni écriture), sa réponse lue par M.heldOf ; la ligne seule est redessinée. Le
 *  lanceur ne connaît pas le verbe, ou la lecture n'a pas abouti : `held` est null (« non lu »), jamais « aucun RAD ». Ne lève jamais. */
export async function readRouteState() {
  const me = S;
  let final = null;
  if (S.ctx.launcher && S.known.includes(M.STATE_JOB.key)) {
    try {
      final = await S.ctx.launcher.job(ROUTE, {
        set: 'route',
        verb: 'rad-state', // en toutes lettres (K2827 : tout appel du lanceur écrit son verbe) ; M.STATE_JOB.key en est la clé
        why: 'check-state', // SOG-0916 b (c) : un relevé que la page lance elle-même
        args: {}
      }, {
        onProgress: () => {},
        signal: new AbortController().signal
      });
    } catch {
      final = null;
    }
  }
  if (S !== me) return; // démonté, ou remplacé, pendant la lecture
  const held = M.heldOf(final);
  if (JSON.stringify(held) === JSON.stringify(S.route.held)) return; // une écriture dans le DOM n'a lieu que si la valeur change
  S.route.held = held;
  renderRoute();
}
/** « 2026-10-08 » en date dans la langue ; le texte tel quel si la date est illisible. */
/** « RAD du cycle du 26 nov. 2026 sur ce poste · points FRA du … » : le dernier cycle de chaque classeur ; « Aucun RAD sur ce poste » ; « État du RAD non lu » quand la vue du lanceur n'a pas répondu. */
function metaText() {
  const k = S.route.held;
  if (!k) return tt(TX.route.notRead);
  const parts = [k.rad.length ? tt(TX.route.radCycle, {
    d: dateWords(k.rad[k.rad.length - 1])
  }) : tt(TX.route.noRad)];
  if (k.fra.length) parts.push(tt(TX.route.fraCycle, {
    d: dateWords(k.fra[k.fra.length - 1])
  }));
  return parts.join(' · ');
}
/** Un classeur du plan en une ligne : « RAD_2610_v1.xlsx — RAD « titre », cycle du 8 oct. 2026, 1,2 Mo ». */
function bookLine(f) {
  const what = tt(TX.route.kind[f.kind]) + (f.title ? ` « ${f.title} »` : ''),
    d = f.cycle ? tt(TX.route.cycleOf, {
      d: dateWords(f.cycle)
    }) : '';
  return `<li data-route-book="${esc(f.name)}" data-kind="${esc(f.kind)}"><b>${esc(f.name)}</b> — ${esc([what, d, M.fmtBytes(f.size, lang())].filter(Boolean).join(', '))}</li>`;
}
/** Le motif d'un classeur refusé : la phrase du code court du lanceur, ou le code. */
const whyOf = code => M.own(TX.route.why, code) ? tt(M.own(TX.route.why, code)) : code || tt(TX.route.why.unknown);
/** Les classeurs refusés ou illisibles : « name : motif ». */
const failedHtml = list => list.length ? `<ul data-route-failed>${list.map(f => `<li>${esc(tt(TX.route.failedBook, { n: f.name, w: whyOf(f.error) }))}</li>`).join('')}</ul>` : '';
/** « RAD du cycle du 8 oct., points FRA du cycle du … » : ce qu'un import a pris. */
function takenText(o) {
  const bits = [];
  if (o.rad.length) bits.push(tt(TX.route.takenRad, {
    d: o.rad.map(dateWords).join(', ')
  }));
  if (o.fra.length) bits.push(tt(TX.route.takenFra, {
    d: o.fra.map(dateWords).join(', ')
  }));
  return bits.join(' · ');
}
/** « Rien n'a été importé » : avec son motif connu (`why`, ou les classeurs refusés listés dessous), la phrase d'aujourd'hui ; un échec SANS motif connu dit qu'il n'est pas connu et mène au signalement (l'ergonome, 1er janv. 2027). */
const failedText = r => r.kind === 'failed' && !r.why && !(r.failed || []).length ? unknownEnd(TX.unknownEnd.import) : tt(TX.route.failed);
/** Les lignes FRA dont l'horaire n'est pas lu (SOG-0532) : la phrase de leur nombre (une, plusieurs), puis la fin commune qui mène au signalement (unknownEnd : le nom
 *  lu du bouton de l'en-tête ; caché, la phrase seule ; l'ergonome, 1er janv. 2027). */
const unreadText = n => unknownEnd([tt(TX.route.fraUnread[plural(lang(), n, [0, 1])], {
  n
})]);
/** La fin de la dernière demande : les phrases du résultat (une première en gras, les classeurs refusés dessous). */
function resultHtml() {
  const r = S.route.result;
  if (!r) return '';
  const warn = !['done'].includes(r.kind),
    head = r.kind === 'done' ? tt(TX.route.done, {
      w: takenText(r)
    }) : r.kind === 'partial' ? tt(TX.route.partial, {
      w: takenText(r),
      n: count('book', r.failed.length)
    }) : r.kind === 'none' ? tt(TX.route.none) : r.kind === 'cancelled' ? tt(TX.route.cancelled) : r.kind === 'not-shown' ? tt(TX.route
      .notShown) : r.kind === 'refused' ? refusedText(r) : failedText(r);
  return `<div data-route-result data-result="${esc(r.kind)}"><p${warn ? ' class="f-warn"' : ''}><b>${esc(head)}</b></p>
    ${r.kind === 'done' || r.kind === 'partial' ? `<p class="f-muted" data-route-cycles>${esc(tt(TX.route.present, { w: presentText(r) }))}${r.commit ? ` · ${esc(tt(TX.route.commit, { c: r.commit }))}` : ''}</p>` : ''}
    ${(r.kind === 'done' || r.kind === 'partial') && r.fraUnread > 0 ? `<p class="f-muted" data-route-fra-unread="${esc(r.fraUnread)}">${esc(unreadText(r.fraUnread))}</p>` : ''}
    ${r.why && M.own(TX.route.failWhy, r.why) ? `<p class="f-muted" data-route-why="${esc(r.why)}">${esc(tt(M.own(TX.route.failWhy, r.why)))}</p>` : ''}${failedHtml(r.failed || [])}</div>`;
}
/** Les cycles présents après un import : « RAD : …, … · points FRA : … » ; ceux que la vue du lanceur a dits, plus ceux que cet import vient de poser (la vue se relit à la suite de l'import). */
function presentText(r) {
  const k = S.route.held,
    all = (a, b) => [...new Set([...(a || []), ...b])].sort(),
    rad = all(k?.rad, r.rad),
    fra = all(k?.fra, r.fra),
    bits = [];
  if (rad.length) bits.push(tt(TX.route.presentRad, {
    d: rad.map(dateWords).join(', ')
  }));
  if (fra.length) bits.push(tt(TX.route.presentFra, {
    d: fra.map(dateWords).join(', ')
  }));
  return bits.join(' · ');
}
/** La question qui nomme les classeurs montrés par le plan, la licence, et « Importer » / « Annuler ». */
function askHtml() {
  const p = S.route.plan,
    lic = catSource('eurocontrol_rad')?.lic?.[li()] || '';
  return `<div data-route-ask><p><b>${esc(tt(TX.route.ask, { n: count('book', p.files.length) }))}</b></p>
    <ul data-route-books>${p.files.map(bookLine).join('')}</ul>${failedHtml(p.failed)}
    ${lic ? `<p class="f-muted" data-route-licence>${esc(tt(TX.licenceLine, { l: lic }))}</p>` : ''}
    <p><button type="button" class="primary" data-verb="route-yes">${esc(tt(TX.route.go))}</button> <button type="button" data-verb="route-no">${esc(tt(TX.route.cancel))}</button></p></div>`;
}
/** La marche : le texte du pas du lanceur (le classeur lu) et la barre indéterminée. */
const runningHtml = () => `<div data-route-running><span>${esc(S.route.step || tt(S.route.phase === 'planning' ? TX.route.planning : TX.route.running))}</span><div class="d-bar" role="progressbar" data-indeterminate><i></i></div></div>`;
/** Le détail replié de la ligne : le lien et la licence, ce que fait l'import, le bouton et sa raison, puis la question, la marche ou la fin. */
/** La ligne du compte EUROCONTROL (SOG-0237) : où s'inscrire (la page EAD Basic, lien direct), sans rien demander ni garder. */
function accountHtml() {
  const [pre, post] = tt(TX.route.account, {
    l: '\u0000'
  }).split('\u0000');
  return `${esc(pre)}<a href="https://www.ead.eurocontrol.int/cms-eadbasic/opencms/en/ead-solutions/ead-basic" target="_blank" rel="noopener noreferrer">${esc(tt(TX.route.accountLink))}</a>${esc(post ?? '')}`;
}

function bodyHtml() {
  const src = catSource('eurocontrol_rad'),
    gate = routeGate(),
    r = S.route;
  return `<dl class="f-dl"><dt>${esc(tt(TX.link))}</dt><dd>${src ? linkHtml(src) : ''}</dd>
    ${src ? `<dt>${esc(tt(TX.licence))}</dt><dd>${esc(src.lic[li()])}</dd>` : ''}</dl>
    <p class="f-muted" data-route-hint>${esc(tt(TX.route.hint))}</p>
    <p class="f-muted" data-route-account>${accountHtml()}</p>
    ${r.phase === 'asking' ? askHtml() : `<p><button type="button" data-verb="route-import"${gate.disabled ? ' disabled' : ''}>${esc(tt(TX.route.import))}</button> <button type="button" data-act="zone-upload" data-zone="route"${gate.disabled || uploadOff() ? ' disabled' : ''}>${esc(tt(TX.up.choose))}</button></p>${uploadHtml('route')}
      ${gate.reason && !r.phase ? `<p class="f-muted" data-reason="${gate.reason}">${greyReasonHtml(gate.reason)}</p>` : ''}`}
    ${r.phase === 'planning' || r.phase === 'running' ? runningHtml() : resultHtml()}`;
}
/** La ligne : le même gabarit que les autres jeux (résumé avec le nom, le texte de méta et la pastille d'état ; détail replié). */
export function routeRowHtml() {
  if (!S.route) return '';
  const st = M.routeState(S.route.held, S.airac, S.now ?? Date.now()),
    pill = st.state ? `<span class="f-badge"${kind(st.level)} data-pill>${esc(tt(TX.route.pill[st.state]))}</span>` : '',
    open = !!S.route.phase || !!S.route.result || S.route.focus;
  return `<details class="f-card" data-set="route" data-status="used" data-state="${esc(st.state || 'unread')}" data-cycle="${esc(st.cycleDate || '')}"${S.route.target ? ' data-target' : ''}${open ? ' open' : ''}>
    <summary><span class="d-sum"><b>${esc(tt(TX.route.name))}</b><span class="f-muted" data-route-meta>${esc(metaText())}</span></span>${pill}</summary>${chap('route-import', bodyHtml())}</details>`; // l'état à 2 ; l'import (un compte EUROCONTROL, des classeurs déposés à la main) à 3
}
/** L'adresse `#data?source=eurocontrol_rad` (le lien du pas Route de Carburant, Features SOG) : à demander avant le premier dessin, elle ouvre le groupe des procédures et la ligne, et la marque. Une seule fois par montage. */
export function wantRoute() {
  const q = S.ctx.query?.source;
  if (S.route.asked || (q !== 'eurocontrol_rad' && q !== 'route')) return;
  S.route.asked = true;
  S.route.focus = true;
  S.route.target = true;
  S.manual.proc = true;
}
/** Après ce dessin : amène la ligne demandée à l'écran, et l'y garde pendant l'ouverture. Les lectures du lanceur qui arrivent ensuite redessinent l'écran sans bouger le défilement
 *  (keepScroll, rendu encore aux deux images suivantes) : ce qu'elles ajoutent au-dessus poussait la ligne vers le bas, et le panneau des procédures, juste au-dessus d'elle, prenait sa
 *  place à l'écran (rapport de l'utilisateur du 08/12). Tant que la taille de l'écran change, la ligne est ramenée, à l'image d'après ; le premier geste (molette, doigt, souris,
 *  clavier) rend le défilement à la main, le démontage aussi. */
export function showRoute() {
  if (!S.route.focus) return;
  S.route.focus = false;
  keepInView('[data-set="route"]');
}
/** Amène l'élément `selector` de l'écran monté au centre, et l'y garde tant que la taille de l'écran change (la ligne Route, la ligne « Cartes du poste » : showCharts, charts.js). */
export function keepInView(selector) {
  const me = S,
    bring = () => me.body?.querySelector(selector)?.scrollIntoView({
      block: 'center'
    });
  bring();
  if (typeof ResizeObserver !== 'function' || !me.body) return;
  const ro = new ResizeObserver(() => requestAnimationFrame(() => {
      if (S === me) bring();
    })),
    stop = () => {
      ro.disconnect();
      for (const g of GESTURES) window.removeEventListener(g, stop, true);
    };
  ro.observe(me.body);
  for (const g of GESTURES) window.addEventListener(g, stop, {
    capture: true,
    passive: true
  });
  me.stops.push(stop);
}
/** Les gestes qui rendent le défilement à la main (showRoute). */
const GESTURES = ['wheel', 'touchstart', 'pointerdown', 'keydown'];
/** Redessine la ligne seule (sans toucher le reste de l'écran) ; l'état ouvert ou replié que la main a laissé est gardé hors des phases. */
export function renderRoute() {
  const el = S?.body?.querySelector('[data-set="route"]');
  if (!el) return;
  const was = el.open;
  keepScroll(S.body, () => {
    const t = document.createElement('template');
    t.innerHTML = routeRowHtml();
    const fresh = t.content.firstElementChild;
    if (!fresh) return;
    if (!S.route.phase && !S.route.result) fresh.open = was;
    el.replaceWith(fresh);
  });
}
/** Lance le travail du lanceur (regen/job) et le suit ; rend la vue finale, ou la réponse d'un refus. `args` : le corps (dry, books). */
async function runJob(args, ctrl) {
  return S.ctx.launcher.job(ROUTE, {
    set: M.ROUTE_JOB.set,
    verb: M.ROUTE_JOB.verb,
    why: 'import-files', // SOG-0916 b (c)
    args
  }, {
    onProgress: v => {
      S.route.step = typeof v?.step === 'string' ? v.step.replace(/[\p{Cc}]/gu, ' ').slice(0, 120) : '';
      renderRoute();
    },
    signal: ctrl.signal
  });
}
/** Un départ refusé (la réponse n'a pas d'état de travail) : la clé du refus, s'il y a lieu l'attente, et la phrase du cadre d'un lanceur sans réponse (dite à l'instant de l'échec). */
async function refusedResult(final) {
  const f = M.refusal(await withSaid(final));
  return {
    kind: 'refused',
    key: f.key,
    wait: f.wait,
    said: f.said,
    failed: []
  };
}
/** « Importer de Téléchargements » : le plan à blanc (dry envoyé explicitement), dont la fin pose la question ou dit pourquoi il n'y en a pas. */
export async function startRoute() {
  const me = S;
  if (routeGate().disabled) return;
  S.route = {
    ...S.route,
    phase: 'planning',
    step: '',
    plan: null,
    result: null
  };
  renderBuild();
  renderRoute();
  const final = await runJob({
    dry: true
  }, new AbortController());
  if (S !== me) return;
  S.route.step = '';
  if (!final?.state) {
    S.route.phase = null;
    const refusal = await refusedResult(final);
    if (S !== me) return;
    S.route.result = refusal;
    S.ctx.notify(refusedText(refusal), 'err');
  } else {
    const plan = M.planOf(final);
    S.route.phase = plan.kind === 'plan' ? 'asking' : null;
    S.route.plan = plan.kind === 'plan' ? plan : null;
    S.route.result = plan.kind === 'plan' ? null : {
      kind: plan.kind,
      failed: plan.failed
    };
  }
  renderBuild();
  renderRoute();
}
/** La réponse à la question : non, rien ne part ; oui, l'import réel des classeurs montrés (leurs noms et leurs tailles, jamais un plan relu), la mémoire du poste mise à jour, une notification. */
export async function answerRoute(yes) {
  const me = S,
    plan = S.route.plan;
  if (!plan || S.route.phase !== 'asking') return;
  if (!yes) {
    S.route = {
      ...S.route,
      phase: null,
      plan: null
    };
    renderBuild();
    return renderRoute();
  }
  S.route = {
    ...S.route,
    phase: 'running',
    step: '',
    plan: null
  };
  renderBuild();
  renderRoute();
  const final = await runJob({
    dry: false,
    books: plan.files.map(f => ({
      name: f.name,
      size: f.size
    }))
  }, new AbortController());
  if (S !== me) return;
  S.route.step = '';
  S.route.phase = null;
  if (!final?.state) {
    const refusal = await refusedResult(final);
    if (S !== me) return;
    S.route.result = refusal;
    S.ctx.notify(refusedText(refusal), 'err');
  } else {
    const out = M.importOutcome(final, plan.files);
    S.route.result = out;
    S.ctx.notify(out.kind === 'done' || out.kind === 'partial' ? tt(TX.route.done, {
      w: takenText(out)
    }) : failedText(out), out.kind === 'done' ? 'ok' : 'err');
    load(true);
  }
  renderBuild();
  renderRoute();
}
