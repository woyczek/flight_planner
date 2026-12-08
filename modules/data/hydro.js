// V3 data — la ligne « Plans d'eau hydravions (BASULM) » du groupe Procédures (SOG-0846, lot 1) : l'export que le pilote a téléchargé de son
// compte BASULM (KML ou GPX, dans Téléchargements) est lu par le travail basulm/import du lanceur (tools/regen/basulm.py : le plan à blanc,
// puis la prise du fichier que le plan a montré, en un geste) ; le dérivé data/hydro/basulm.json est commité, « Publier » le pousse. L'état
// de la ligne est celui qu'aerodb lit de ce dérivé (aerodb.hydrosurfaces()). La ligne n'est dessinée que là où un lanceur répond. Ne lit
// aucun fichier elle-même et ne garde rien : tout ce que le lanceur et aerodb rendent est lu comme une entrée non fiable.
import * as M from './model.js';
import {
  TX
} from './texts.js';
import {
  greyReasonHtml
} from './busy.js';
import {
  fold
} from '../../frame/lib/fold.js'; // le pli de la suite (SOG-0719) : jamais un pli écrit à la main
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne bouge ni le défilement ni la frappe
import {
  busyNow,
  esc,
  kind,
  lang,
  ROUTE,
  S,
  tt
} from './state.js';
import {
  renderBuild
} from './panels.js';

export const HYDRO_JOB = Object.freeze({
  set: 'basulm',
  verb: 'import',
  key: 'basulm/import'
});
const BASULM_URL = 'https://basulm.ffplum.fr/fichiers-kml-gpx.html'; // la page des exports de BASULM (hôte basulm.ffplum.fr)
const REASONS = ['no-file', 'type', 'too-large', 'too-many', 'too-many-hydro',
  'unreadable'
]; // les refus que la ligne sait dire ; tout autre : « unreadable »

/** L'état de la ligne au montage : aucune phase, rien de lu. */
export const hydroInit = () => ({
  phase: null, // null | 'running'
  step: '',
  state: null, // la réponse d'aerodb.hydrosurfaces() : { ok: true, readAt, count, unknown, … } ou { ok: false, reason }
  read: false // l'état a été demandé à l'ouverture
});
/** L'état du bouton : le lanceur du poste, rien d'autre en cours (la nôtre comprise), le lanceur qui connaît basulm/import. */
export function hydroGate() {
  const reason = !S.ctx.launcher ? 'no-launcher' : S.hydro.phase || busyNow() ? 'busy' : !S.known.includes(HYDRO_JOB.key) ?
    'unknown-verb' : '';
  return {
    disabled: !!reason,
    reason
  };
}
/** Un nombre entier borné de la réponse du lanceur, ou null. */
const int = v => Number.isInteger(v) && v >= 0 && v <= 1e9 ? v : null;
/** La phrase d'un refus du travail (`r` : son résultat, entrée non fiable), dans la langue : les nombres seuls viennent du lanceur. */
export function refusalText(r) {
  const why = REASONS.includes(r?.reason) ? r.reason : 'unreadable',
    mb = v => int(v) === null ? '?' : (Math.round(v / 1048576 * 10) / 10).toLocaleString(lang());
  return tt(TX.hydro.why[why], {
    s: mb(r?.size),
    c: why === 'too-large' ? mb(r?.cap) : int(r?.cap) ?? '?',
    n: int(r?.n) ?? '?'
  });
}
/** Ce que dit l'état lu : « Pas encore lu », « Lu le 8 déc. 2026 : 21 hydrosurfaces », avec « , 2 écartées pour statut inconnu » si k > 0. */
export function stateText(st) {
  if (!st?.ok || !st.readAt) return tt(TX.hydro.none);
  const date = M.dateText(st.readAt, lang()) || st.readAt;
  if (!st.count) return tt(TX.hydro.readZero, {
    date
  });
  return tt(TX.hydro.readN, {
    date,
    n: st.count
  }) + (st.unknown > 0 ? tt(TX.hydro.readK, {
    k: st.unknown
  }) : '');
}
/** Lit l'état du dérivé (aerodb, sans le lanceur) ; silencieux si aerodb ne répond pas. */
export async function readHydro() {
  const me = S;
  let st = null;
  try {
    st = await S.ctx.aerodb?.hydrosurfaces?.();
  } catch {
    st = null;
  }
  if (S !== me) return;
  S.hydro.state = st && typeof st === 'object' ? st : null;
  renderHydro();
}
/** La ligne : le même gabarit que les autres jeux ; rien là où aucun lanceur ne répond, ni chez un lanceur qui ne connaît pas basulm/import. */
export function hydroRowHtml() {
  if (!S.hydro || !S.ctx.launcher || !S.known?.includes(HYDRO_JOB.key)) return '';
  const st = S.hydro.state,
    ok = !!(st?.ok && st.readAt),
    gate = hydroGate(),
    pill = `<span class="f-badge"${kind(ok ? 'ok' : '')} data-pill>${esc(tt(ok ? TX.hydro.pill.ok : TX.hydro.pill.none))}</span>`;
  return fold({
    cls: 'f-card',
    attrs: {
      'data-set': 'hydro',
      'data-status': 'used',
      'data-phase': S.hydro.phase || '',
      'data-state': ok ? 'ok' : 'none'
    },
    open: !!S.hydro.phase,
    head: `<span class="d-sum"><b>${esc(tt(TX.hydro.name))}</b><span class="f-muted" data-hydro-meta>${esc(stateText(st))}</span></span>${pill}`,
    body: `<p class="f-muted" data-hydro-sub>${esc(tt(TX.hydro.sub))}</p>
    <p class="f-muted" data-hydro-licence>${esc(tt(TX.hydro.licence))} <span data-hydro-source>${esc(tt(TX.hydro.source))}</span></p>
    <p data-hydro-how>${esc(tt(TX.hydro.how))}</p>
    <p><a class="f-btn" data-hydro-open href="${esc(BASULM_URL)}" target="_blank" rel="noopener noreferrer">${esc(tt(TX.hydro.open))}</a>
      <button type="button" data-verb="hydro-read"${gate.disabled ? ' disabled' : ''}>${esc(tt(TX.hydro.read))}</button></p>
    ${gate.reason && !S.hydro.phase ? `<p class="f-muted" data-reason="${gate.reason}">${greyReasonHtml(gate.reason)}</p>` : ''}
    ${S.hydro.phase === 'running' ? `<div data-hydro-running><span>${esc(S.hydro.step || tt(TX.hydro.reading))}</span><div class="d-bar" role="progressbar" data-indeterminate><i></i></div></div>` : ''}
    <p class="f-warn" data-hydro-remind>${esc(tt(TX.hydro.remind))}</p>`
  });
}
/** Redessine la ligne seule ; l'état ouvert ou replié laissé à la main est gardé hors d'une marche. */
export function renderHydro() {
  const el = S?.body?.querySelector('[data-set="hydro"]');
  if (!el) return;
  const was = el.open;
  keepScroll(S.body, () => {
    const t = document.createElement('template');
    t.innerHTML = hydroRowHtml();
    const fresh = t.content.firstElementChild;
    if (!fresh) return;
    if (!S.hydro.phase) fresh.open = was;
    el.replaceWith(fresh);
  });
}
/** Lance le travail du lanceur pour `args` et le suit ; rend la vue finale, ou la réponse d'un refus. */
function runJob(args) {
  return S.ctx.launcher.job(ROUTE, {
    set: HYDRO_JOB.set,
    verb: HYDRO_JOB.verb,
    args
  }, {
    onProgress: v => {
      S.hydro.step = typeof v?.step === 'string' ? v.step.replace(/[\p{Cc}]/gu, ' ').slice(0, 120) : '';
      renderHydro();
    },
    signal: new AbortController().signal
  });
}
/** Le résultat d'un travail fini (objet), ou null. */
const resultOf = final => final?.state === 'done' && final.result !== null && typeof final.result === 'object' ? final.result : null;
/** « Lire l'export » : le plan à blanc (le fichier trouvé, ses comptes), puis la prise de CE fichier (nom et taille), en un geste ; la fin est
 *  dite par une notification (l'état lu, ou la phrase du refus), puis l'état est relu d'aerodb. */
export async function startHydro() {
  const me = S;
  if (hydroGate().disabled) return;
  S.hydro = {
    ...S.hydro,
    phase: 'running',
    step: ''
  };
  renderBuild();
  renderHydro();
  let final = await runJob({
    dry: true
  });
  let r = resultOf(final);
  const file = r?.ok && r.file && typeof r.file.name === 'string' && int(r.file.size) !== null ? {
    name: r.file.name,
    size: r.file.size
  } : null;
  if (S !== me) return;
  if (file) {
    final = await runJob({
      dry: false,
      file
    });
    r = resultOf(final);
    if (S !== me) return;
  }
  S.hydro.phase = null;
  S.hydro.step = '';
  if (!final?.state) {
    const f = M.refusal(final);
    S.ctx.notify(tt(TX.refused[f.key] || TX.refused.failed, {
      n: f.wait
    }), 'err');
  } else if (r?.ok) {
    await readHydro();
    if (S !== me) return;
    S.ctx.notify(stateText(S.hydro.state?.ok ? S.hydro.state : {
      ok: true,
      readAt: new Date().toISOString().slice(0, 10),
      count: int(r.sites) ?? 0,
      unknown: int(r.unknown) ?? 0
    }), 'ok');
  } else S.ctx.notify(refusalText(r), 'err');
  renderBuild();
  renderHydro();
}
