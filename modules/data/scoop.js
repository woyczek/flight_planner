// V3 data — la ligne « Zones d'écopage » du groupe Procédures (SOG-0849, lot 2 : l'écran du travail scoop/import) : l'ordre d'opérations national feux de forêt, dont l'annexe liste les plans d'eau où
// les avions de lutte contre les incendies s'approvisionnent. La LISTE compilée est livrée avec la suite (le document officiel à en-tête n'y entre jamais) ; la ligne montre d'où vient la liste que la suite lit
// (livrée, publiée dans le dépôt des données, ou lue sur ce poste : `origin` de aerodb.scoopZones(), rien d'autre) et offre les quatre voies du gabarit commun (ways.js) : la liste livrée, aucun lien (le document
// est officiel : seul son nom est dit), « Prendre le fichier téléchargé » et « Choisir le fichier… », qui lisent le PDF que le pilote a déposé par le travail scoop/import du lanceur (plan à blanc : le fichier
// trouvé ; puis la prise de CE fichier, en un geste). Ne lit aucun fichier elle-même et ne garde rien : tout ce que le lanceur et aerodb rendent est lu comme une entrée non fiable.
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
import {
  waysFor,
  waysParts
} from './ways.js';
import {
  waysWords
} from './ways_line.js'; // les quatre voies de la source : le gabarit commun (ways.js), les mots de l'écran et d'AeroDB

export const SCOOP_JOB = Object.freeze({
  key: 'scoop/import'
}); // le verbe du lanceur (l'appel de runJob écrit `set: 'scoop'`, `verb: 'import'` en clair : la garde K2827 lit des littéraux)
const MAX_BYTES = 30 * 1048576; // le plafond du lecteur (tools/regen/scoop.py MAX_BYTES) : un fichier plus gros n'est pas envoyé
/** Les refus que la ligne sait dire (liste fermée de scoop/import) ; tout autre : « failed ». */
const REASONS = ['no-file', 'too-large', 'no-annex', 'too-many', 'pdf', 'not-shown', 'changed', 'failed'];
/** D'où vient la liste que la suite lit (`origin` de aerodb.scoopZones()) : liste fermée. */
const ORIGINS = ['delivered', 'published', 'workstation'];
/** Ce qui n'a pas pu être lu dans un résultat de prise : les illisibles et les invalides, comptés ensemble (le fichier ne dit pas LEQUEL ; les autres comptes du lanceur, doublons, conflits, non séparés, ne sont pas dits). */
const UNREAD = ['unreadable', 'invalid'];

/** L'état de la ligne au montage : aucune phase, rien de lu. */
export const scoopInit = () => ({
  phase: null, // null | 'running'
  step: '',
  state: null, // la réponse d'aerodb.scoopZones() : { ok: true, origin, edition, counts, sites, … } ou { ok: false, reason }
  read: false // l'état a été demandé à l'ouverture
});
/** Pourquoi les gestes sont gris, en un mot du lanceur ('' : libres) : le lanceur du poste, rien d'autre en cours (la nôtre comprise), le lanceur qui connaît scoop/import. */
export function scoopWhy() {
  return !S.ctx.launcher ? 'no-launcher' : S.scoop.phase || S.upload || busyNow() ? 'busy' : !S.known?.includes(SCOOP_JOB.key) ?
    'unknown-verb' : '';
}
/** Un nombre entier borné de la réponse du lanceur, ou null. */
const int = v => Number.isInteger(v) && v >= 0 && v <= 1e9 ? v : null;
/** La mention de l'édition, « , édition 2024 » ; '' sans. Le texte vient d'un fichier : borné, sans signe de contrôle. */
const editionOf = v => typeof v === 'string' && v.trim() ? tt(TX.scoop.edition, {
  e: v.replace(/[\p{Cc}<>]/gu, ' ').trim().slice(0, 20)
}) : '';
/** La phrase d'un refus du travail (`r` : son résultat, entrée non fiable), dans la langue : les nombres seuls viennent du lanceur. */
export function refusalText(r) {
  const why = REASONS.includes(r?.reason) ? r.reason : 'failed',
    mb = v => int(v) === null ? '?' : (Math.round(v / 1048576 * 10) / 10).toLocaleString(lang());
  return tt(TX.scoop.why[why], {
    s: mb(r?.size),
    c: why === 'too-large' ? mb(r?.cap) : int(r?.cap) ?? '?',
    n: int(r?.n) ?? '?'
  });
}
/** Ce que dit l'état lu : « Livrée avec la suite : 138 sites, édition 2024 », « Publiée dans le dépôt des données : … », « Lue sur ce poste : … » ; « Aucune liste lue » sans. */
export function stateText(st) {
  if (!st?.ok || !ORIGINS.includes(st.origin)) return tt(TX.scoop.none);
  const off = int(st.counts?.unavailable) ?? 0;
  return tt(TX.scoop.state, {
    origin: tt(TX.scoop.origin[st.origin]),
    n: Array.isArray(st.sites) ? st.sites.length : int(st.counts?.read) ?? 0,
    ed: editionOf(st.edition)
  }) + (off > 0 ? ` · ${tt(TX.scoop.unavailable, { n: off })}` : '');
}
/** Les lignes non lues d'une liste (entrée non fiable : bornée à 40, page 1…12, rang dans la page 1…1000 ou 0 = inconnu, département de notre table) : jamais un mot du PDF, jamais le rang dans toute l'annexe. */
export function unreadRows(st) {
  const rows = [];
  for (const u of (Array.isArray(st?.unread) ? st.unread : []).slice(0, 40)) {
    const page = int(u?.page),
      line = int(u?.line),
      dept = typeof u?.dept === 'string' && /^(\d{2,3}|2[AB])$/.test(u.dept) ? u.dept : '';
    if (!page || page > 12 || (u?.why !== 'unreadable' && u?.why !== 'invalid')) continue;
    rows.push({
      page,
      line: line && line <= 1000 ? line : 0,
      dept,
      name: dept && typeof u.deptName === 'string' ? u.deptName.replace(/[\p{Cc}<>]/gu, ' ').trim().slice(0, 40) : '',
      why: u.why
    });
  }
  return rows;
}
/** Une ligne non lue, dite : « page 3 de l'annexe, ligne 12 de la page — Gironde (33) · position lue incohérente » ; sans rang (fichier plus ancien) : la page seule. */
export function unreadRowText(u) {
  return tt(u.line ? TX.scoop.unreadAt : TX.scoop.unreadPage, {
      p: u.page,
      l: u.line
    }) +
    (u.dept ? ` — ${u.name ? `${u.name} (${u.dept})` : u.dept}` : '') + (u.why === 'invalid' ? ` · ${tt(TX.scoop.incoherent)}` : '');
}
/** Sous l'état, dans le corps de la ligne : la liste lue sur CE poste dit ses lignes non lues sous un pli fermé ; livrée ou publiée, ni pli ni rang (la phrase qui dit que l'ordre fait foi est `remind`, déjà dans le corps : le pilote n'a pas le fichier sous les yeux). */
function checkHtml(st) {
  if (!st?.ok || !ORIGINS.includes(st.origin)) return '';
  const rows = st.origin === 'workstation' ? unreadRows(st) : [],
    total = Math.max(rows.length, UNREAD.reduce((a, key) => a + (int(st.counts?.[key]) ?? 0), 0));
  if (rows.length) return fold({
    cls: 'd-scoop-unread',
    key: 'scoop-unread',
    attrs: {
      'data-scoop-unread': true
    },
    title: tt(TX.scoop.unreadTitle, {
      n: total
    }),
    body: `<ul class="f-muted">${rows.map(u => `<li data-scoop-unread-row data-why="${u.why}">${esc(unreadRowText(u))}</li>`).join('')}</ul>${total > rows.length ? `<p class="f-muted" data-scoop-unread-more>${esc(tt(TX.scoop.unreadMore, { n: total - rows.length }))}</p>` : ''}`
  });
  return ''; // sans pli : la phrase « Liste à vérifier avant le vol : l'ordre d'opérations fait foi » est TX.scoop.remind, dite une fois dans le corps de la ligne, quelle que soit l'origine
}
/** La fin d'une prise : ce qui est lu, le nombre de ceux qui n'ont pas pu l'être (à vérifier dans l'ordre), où reste la liste ; le `commit` du lanceur n'est jamais dit. */
export function takenText(r) {
  const k = UNREAD.reduce((a, key) => a + (int(r?.[key]) ?? 0), 0);
  return [tt(TX.scoop.taken, {
      n: int(r?.sites) ?? 0,
      ed: editionOf(r?.edition)
    }), k > 0 ? tt(r?.published === true ? (k === 1 ? TX.scoop.unreadOne : TX.scoop.unreadMany) : k === 1 ? TX.scoop.whereOne : TX.scoop
      .whereMany, {
        k
      }) : '',
    tt(r?.published === true ? TX.scoop.published : TX.scoop.stays)
  ].filter(Boolean).join(' ');
}
/** Lit l'état de la liste (aerodb, sans le lanceur) ; silencieux si aerodb ne répond pas. `fresh` : le lanceur vient d'écrire la liste hors de la couche de données. */
export async function readScoop(fresh = false) {
  const me = S;
  S.scoop.read = true; // une seule lecture à la fois : l'ouverture du pli n'en relance pas une autre
  let st = null;
  try {
    st = await S.ctx.aerodb?.scoopZones?.(fresh ? {
      fresh: true
    } : undefined);
  } catch {
    st = null;
  }
  if (S !== me) return;
  S.scoop.state = st && typeof st === 'object' ? st : null;
  renderScoop();
}
/** Le pli de la ligne s'ouvre : la liste se lit, UNE fois (l'ouverture de Données n'interroge pas le lanceur : un pli fermé ne lit rien, la ligne dit « pas encore lue »). */
export function scoopOpened() {
  if (S.scoop && !S.scoop.read) readScoop();
}
/** Un geste de la ligne des voies : son libellé, ses attributs, éteint ou non, et sa cause écrite (jamais gris sans raison). */
const way = (label, attrs, why, cls) => ({
  label,
  attrs,
  cls,
  off: !!why,
  why: why ? `<span class="f-muted" data-scoop-why="${why}">${greyReasonHtml(why)}</span>` : ''
});
/** La ligne : le même gabarit que les autres jeux ; les quatre voies dans l'ordre (ways.js), la liste livrée d'abord. */
export function scoopRowHtml() {
  if (!S.scoop) return '';
  const st = S.scoop.state,
    ok = !!(st?.ok && ORIGINS.includes(st.origin)),
    unread = !st && !S.scoop
    .read, // le pli n'a jamais été déplié : rien n'a été lu ; une fois lue, la ligne garde son état même refermée (jusqu'à ce qu'on quitte l'écran)
    why = scoopWhy(),
    // la phrase de la voie 1 (« Livré avec la suite. ») n'est pas dite ici : la ligne d'état dit l'origine de la liste, UNE seule à la fois, et la phrase posée au-dessus de « le document officiel n'est pas livré » se lirait comme son contraire (l'ergonome, 1er janv. 2027) ; seules les voies 2 à 4 sont dessinées (`p.body`)
    p = waysParts('scoop', waysFor('scoop', null), {
      esc,
      words: waysWords(),
      gestures: {
        folder: way(tt(TX.pickup), 'data-verb="scoop-take"', why, 'f-btn primary'),
        choose: way(tt(TX.up.choose), 'data-verb="scoop-choose"', why, 'f-btn')
      }
    }),
    pill = unread ? '' : `<span class="f-badge"${kind(ok ? 'ok' : '')} data-pill>${esc(tt(ok ? TX.scoop.pill.ok : TX.scoop.pill.none))}</span>`;
  return fold({
    cls: 'f-card',
    key: 'scoop', // le pli à clé : son ouverture lit la liste (module.js FOLD_EFFECT)
    attrs: {
      'data-set': 'scoop',
      'data-status': 'used',
      'data-phase': S.scoop.phase || '',
      'data-state': ok ? 'ok' : unread ? 'unread' : 'none',
      'data-origin': ok ? st.origin : ''
    },
    open: !!S.scoop.phase,
    head: `<span class="d-sum"><b>${esc(tt(TX.scoop.name))}</b><span class="f-muted" data-scoop-meta>${esc(unread ? tt(TX.scoop.contains) : stateText(st))}</span></span>${pill}`,
    body: chap('scoop-import', `<p class="f-muted" data-scoop-sub>${esc(tt(TX.scoop.sub))}</p>
    <p data-scoop-how>${esc(tt(TX.scoop.how))}</p>
    ${S.scoop.phase ? '' : checkHtml(st)}
    ${S.scoop.phase === 'running' ? `<div data-scoop-running><span>${esc(S.scoop.step || tt(TX.scoop.reading))}</span><div class="d-bar" role="progressbar" data-indeterminate><i></i></div></div>` : p.body}
    <p class="f-warn" data-scoop-remind>${esc(tt(TX.scoop.remind))}</p>`) // l'état à 2 ; le fichier de l'ordre pris à la main à 3
  });
}
/** Redessine la ligne seule ; l'état ouvert ou replié laissé à la main est gardé hors d'une marche. */
export function renderScoop() {
  const el = S?.body?.querySelector('[data-set="scoop"]');
  if (!el) return;
  const was = el.open;
  keepScroll(S.body, () => {
    const t = document.createElement('template');
    t.innerHTML = scoopRowHtml();
    const fresh = t.content.firstElementChild;
    if (!fresh) return;
    if (!S.scoop.phase) fresh.open = was;
    el.replaceWith(fresh);
  });
}
/** Lance le travail du lanceur pour `args` et le suit ; rend la vue finale, ou la réponse d'un refus. */
function runJob(args) {
  return S.ctx.launcher.job(ROUTE, {
    set: 'scoop',
    verb: 'import',
    args
  }, {
    onProgress: v => {
      S.scoop.step = typeof v?.step === 'string' ? v.step.replace(/[\p{Cc}]/gu, ' ').slice(0, 120) : '';
      renderScoop();
    },
    signal: new AbortController().signal
  });
}
/** Le résultat d'un travail fini (objet), ou null. */
const resultOf = final => final?.state === 'done' && final.result !== null && typeof final.result === 'object' ? final.result : null;
/** Le fichier que le plan a montré, tel que la prise doit le redire : { name, size, sha256 } bornés ; null s'il manque quelque chose. */
function fileOf(r) {
  const f = r?.file;
  return r?.ok === true && f && typeof f.name === 'string' && f.name.length <= 200 && !/[\p{Cc}]/u.test(f.name) && int(f.size) !== null &&
    typeof f.sha256 === 'string' && /^[0-9a-f]{64}$/.test(f.sha256) ? {
      name: f.name,
      size: f.size,
      sha256: f.sha256
    } : null;
}
/** « Choisir le fichier… » (le mécanisme de SOG-0199, le même mot) : le sélecteur du système s'ouvre (le champ caché de l'écran) ; la source `scoop` et la zone vide disent à onChange que le fichier est l'ordre. */
export function chooseScoop() {
  if (scoopWhy()) return;
  S.uploadZone = '';
  S.uploadSource = 'scoop';
  S.body?.querySelector('[data-upload-input]')?.click();
}
/** Le fichier choisi : envoyé au lanceur sous le nom « ONO.pdf » (le nom n'est qu'un indice : le lanceur reconnaît l'annexe à son contenu), puis lu comme « Prendre le fichier téléchargé » (le plan, la prise). Un refus est dit par une notification. */
export async function startScoopUpload(file) {
  const me = S;
  if (!file || scoopWhy()) return;
  if (!/\.pdf$/i.test(String(file.name || '')) || file.size === 0 || file.size > MAX_BYTES) return S.ctx.notify(refusalText(file.size >
    MAX_BYTES ? {
      reason: 'too-large',
      size: file.size,
      cap: MAX_BYTES
    } : {
      reason: 'no-annex'
    }), 'err');
  S.scoop = {
    ...S.scoop,
    read: true,
    phase: 'running',
    step: ''
  };
  renderBuild();
  renderScoop();
  const r = await S.ctx.launcher.upload('base/upload', file, {
    name: 'ONO.pdf'
  });
  if (S !== me) return;
  const placed = !!r?.ok && r.body?.ok !== false;
  if (placed && r.body?.source === 'scoop') return readOrder(me);
  S.scoop.phase = null;
  // un PDF d'un AUTRE jeu, reconnu et pris par le lanceur (choisi ici par erreur) : la phrase dit ce qui a été pris (outcome), jamais « pas d'annexe »
  const said = placed ? r : await withSaid(r);
  if (S !== me) return;
  S.ctx.notify(outcome(said).text, placed ? 'ok' : 'err');
  renderBuild();
  renderScoop();
}
/** « Prendre le fichier téléchargé » : le plan à blanc (le fichier trouvé), puis la prise de CE fichier, en un geste ; la fin est dite par une notification (ce qui est lu, ou la phrase du refus), puis l'état est relu d'aerodb. */
export async function startScoop() {
  const me = S;
  if (scoopWhy()) return;
  S.scoop = {
    ...S.scoop,
    read: true,
    phase: 'running',
    step: ''
  };
  renderBuild();
  renderScoop();
  return readOrder(me);
}
/** Le plan puis la prise, une fois la phase « en cours » posée par l'appelant (la lecture du dossier, ou l'envoi du fichier choisi). Un plan de Téléchargements n'a pas de comptes (`counted: false`) : rien n'est dit avant la prise. */
async function readOrder(me) {
  let final = await runJob({
    dry: true
  });
  let r = resultOf(final);
  const file = fileOf(r);
  if (S !== me) return;
  if (file) {
    final = await runJob({
      dry: false,
      file
    });
    r = resultOf(final);
    if (S !== me) return;
  }
  S.scoop.phase = null;
  S.scoop.step = '';
  if (!final?.state) {
    const f = M.refusal(await withSaid(final));
    if (S !== me) return;
    S.ctx.notify(refusedText(f), 'err');
  } else if (r?.ok && file) {
    await readScoop(true);
    if (S !== me) return;
    S.ctx.notify(takenText(r), 'ok');
  } else S.ctx.notify(refusalText(r), 'err');
  renderBuild();
  renderScoop();
}
