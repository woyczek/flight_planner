// V3 data — la ligne « Plans d'eau hydravions (BASULM) » du groupe Procédures (SOG-0846, lot 1) : l'export que le pilote a téléchargé de son
// compte BASULM (KML ou GPX, dans Téléchargements) est lu par le travail basulm/import du lanceur (tools/regen/basulm.py : le plan à blanc,
// puis la prise du fichier que le plan a montré, en un geste) ; le dérivé data/hydro/basulm.json est commité, « Publier » le pousse. L'état
// de la ligne est celui qu'aerodb lit de ce dérivé (aerodb.hydrosurfaces()). La ligne n'est dessinée que là où un lanceur répond. Ne lit
// aucun fichier elle-même et ne garde rien : tout ce que le lanceur et aerodb rendent est lu comme une entrée non fiable.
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
  fold
} from '../../frame/lib/fold.js'; // le pli de la suite (SOG-0719) : jamais un pli écrit à la main
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne bouge ni le défilement ni la frappe
import {
  busyNow,
  dateWords,
  esc,
  kind,
  lang,
  refusedText,
  ROUTE,
  S,
  tt,
  withSaid
} from './state.js';
import {
  renderBuild
} from './panels.js';
import {
  outcome
} from './upload.js';

export const HYDRO_JOB = Object.freeze({
  set: 'basulm',
  verb: 'import',
  key: 'basulm/import'
});
const BASULM_URL = 'https://basulm.ffplum.fr/fichiers-kml-gpx.html'; // la page des exports de BASULM (hôte basulm.ffplum.fr)
const MAX_BYTES = 20 * 1048576; // le plafond du lecteur (tools/regen/basulm.py MAX_BYTES) : un fichier plus gros n'est pas envoyé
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
/** Ce que dit l'état lu : « Pas encore lu », « Lu le 8 déc. 2026 : 21 hydrosurfaces », avec « , 2 écartées pour statut inconnu » si k > 0, puis « . La Carte ne les affiche pas
 *  encore. » (SOG-0846 lot 2 pas livré : la ligne le dit, l'ergonome du 9 déc. ; la phrase sort dans le train qui livre la case de la Carte). */
export function stateText(st) {
  if (!st?.ok || !st.readAt) return tt(TX.hydro.none);
  const date = dateWords(st.readAt);
  if (!st.count) return tt(TX.hydro.readZero, {
    date
  });
  return tt(TX.hydro.readN, {
    date,
    n: st.count
  }) + (st.unknown > 0 ? tt(TX.hydro.readK, {
    k: st.unknown
  }) : '') + '. ' + tt(TX.hydro.mapNot);
}
/** Lit l'état du dérivé (aerodb, sans le lanceur) ; silencieux si aerodb ne répond pas. `fresh` : le lanceur vient de l'écrire hors de la couche de données, la copie gardée est revalidée. */
export async function readHydro(fresh = false) {
  const me = S;
  let st = null;
  try {
    st = await S.ctx.aerodb?.hydrosurfaces?.(fresh ? {
      fresh: true
    } : undefined);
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
    body: chap('hydro-import', `<p class="f-muted" data-hydro-sub>${esc(tt(TX.hydro.sub))}</p>
    <p class="f-muted" data-hydro-licence>${esc(tt(TX.hydro.licence))} <span data-hydro-source>${esc(tt(TX.hydro.source))}</span></p>
    <p data-hydro-how>${esc(tt(TX.hydro.how))}</p>
    <p><a class="f-btn" data-hydro-open href="${esc(BASULM_URL)}" target="_blank" rel="noopener noreferrer">${esc(tt(TX.hydro.open))}</a>
      <button type="button" data-verb="hydro-read"${gate.disabled ? ' disabled' : ''}>${esc(tt(TX.hydro.read))}</button>
      <button type="button" data-verb="hydro-choose"${gate.disabled ? ' disabled' : ''}>${esc(tt(TX.up.choose))}</button></p>
    ${gate.reason && !S.hydro.phase ? `<p class="f-muted" data-reason="${gate.reason}">${greyReasonHtml(gate.reason)}</p>` : ''}
    ${S.hydro.phase === 'running' ? `<div data-hydro-running><span>${esc(S.hydro.step || tt(TX.hydro.reading))}</span><div class="d-bar" role="progressbar" data-indeterminate><i></i></div></div>` : ''}
    <p class="f-warn" data-hydro-remind>${esc(tt(TX.hydro.remind))}</p>`) // l'état à 2 ; le fichier BASULM déposé à la main à 3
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
/** « Choisir le fichier… » (le mécanisme de SOG-0199, le même mot) : le sélecteur du système s'ouvre (le champ caché de l'écran) ; la source `basulm` et la zone vide disent à onChange que le fichier est l'export. */
export function chooseHydro() {
  if (hydroGate().disabled || S.upload) return;
  S.uploadZone = '';
  S.uploadSource = 'basulm';
  S.body?.querySelector('[data-upload-input]')?.click();
}
/** Le fichier choisi : envoyé au lanceur (un KML ou un GPX, sous le nom « basulm.kml » ou « basulm.gpx » : le nom n'est qu'un indice, le lanceur lit la racine), puis lu comme « Lire l'export » (le plan, la prise). Un refus est dit par une notification. */
export async function startHydroUpload(file) {
  const me = S,
    ext = /\.(kml|gpx)$/i.exec(String(file?.name || ''))?.[1]?.toLowerCase();
  if (!file || hydroGate().disabled || S.upload) return;
  if (!ext || file.size === 0 || file.size > MAX_BYTES) return S.ctx.notify(refusalText(!ext ? {
    reason: 'type'
  } : file.size === 0 ? {
    reason: 'unreadable'
  } : {
    reason: 'too-large',
    size: file.size,
    cap: MAX_BYTES
  }), 'err');
  S.hydro = {
    ...S.hydro,
    phase: 'running',
    step: ''
  };
  renderBuild();
  renderHydro();
  const r = await S.ctx.launcher.upload('base/upload', file, {
    name: `basulm.${ext}`
  });
  if (S !== me) return;
  if (r?.ok && r.body?.ok !== false && r.body?.source === 'basulm') return readExport(me);
  S.hydro.phase = null;
  const said = r?.ok && r.body?.ok !== false ? null : await withSaid(r);
  if (S !== me) return;
  S.ctx.notify(said === null ? refusalText({
    reason: 'type'
  }) : outcome(said).text, 'err');
  renderBuild();
  renderHydro();
}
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
  return readExport(me);
}
/** Le plan puis la prise, une fois la phase « en cours » posée par l'appelant (la lecture du dossier, ou l'envoi du fichier choisi). */
async function readExport(me) {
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
    const f = M.refusal(await withSaid(final));
    if (S !== me) return;
    S.ctx.notify(refusedText(f), 'err');
  } else if (r?.ok) {
    await readHydro(true);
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
