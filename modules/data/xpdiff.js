// V3 data — le bloc « Différentiel avec X-Plane » de la carte X-Plane (30 déc. 2026, l'ergonome ; AeroDB) : UN bouton qui écrit, sur ce poste, le fichier texte du différentiel des voies (ce que l'AIP lu n'a pas donné ou
// contredit, et qu'X-Plane connaît) par le verbe `xplane/diff` du lanceur. Il ne part que d'un clic RÉEL (`isTrusted`) ; il lit la base et le réseau déjà construits, jamais le dossier d'X-Plane. La page ne donne au lanceur
// que `{}` ; ses réponses sont lues comme une entrée non fiable (comptes bornés, nom de fichier de forme fermée, code de refus de la liste), jamais un texte de lui ni un chemin : le fichier est nommé, son dossier est dit par
// son nom relatif aux données, et « Ouvrir le dossier des données » envoie l'identifiant seul (`folders/open { id: 'data' }`, le geste de Réglages). État : S.xd = { working, result (null | { n, f, counts, truncated, ignored }) }.
import {
  busyNow,
  certifiedFor,
  esc,
  frozen,
  ROUTE,
  S,
  serial,
  tt
} from './state.js';
import {
  chap,
  pageLevel
} from './chapters.js';
import {
  chapterShown
} from './levels.js';
import {
  renderBuild
} from './panels.js';
import {
  TXD
} from './xpdiff_texts.js';

const VERB = 'xplane/diff';
const CODES = ['direction-missing', 'direction-conflict', 'limits-missing', 'limits-conflict'];
const REASONS = Object.keys(TXD.reason);
/** Le lanceur connaît-il le verbe ? Sans lui (lanceur plus ancien, page sans lanceur) le bloc n'est pas dessiné. */
const known = () => !!S?.ctx?.launcher && Array.isArray(S.known) && S.known.includes(VERB);
const xd = () => S.xd ||= {
  working: false,
  result: null
};
const count = v => Number.isInteger(v) && v >= 0 && v <= 1e7 ? v : 0;
/** Ce que le lanceur répond, borné : { n, f, counts [4], truncated, ignored } ; null sans réponse lisible (le nom du fichier a la forme fermée du verbe). */
function resultOf(r) {
  if (!r || typeof r !== 'object' || r.ok !== true) return null;
  const c = r.counts && typeof r.counts === 'object' ? r.counts : {};
  return {
    n: count(r.lines),
    f: typeof r.file === 'string' && /^differential_(\d{4}|xxxx)\.txt$/.test(r.file) ? r.file : '',
    counts: CODES.map(k => count(c[k])),
    truncated: r.truncated === true,
    ignored: count(r.ignored)
  };
}
/** Pourquoi le geste n'est pas offert (la clé du texte), ou '' quand il l'est : dossier d'X-Plane réglé et lisible, coche d'usage personnel, réseau déjà lu (le lanceur le dit aussi : `no-network`). */
function blockedBy(d) {
  if (!d.configured || d.state !== 'ok') return 'folder';
  if (!certifiedFor('xplane')) return 'tick';
  return d.built ? '' : 'net';
}
/** Le bloc : '' sans le verbe, sans la lecture du dossier ou au-dessous de son niveau ; sinon son titre, sa phrase, le bouton (grisé avec la raison écrite à côté, ou pendant une opération) et, après un geste réussi,
 *  la phrase du résultat avec « Ouvrir le dossier des données ». `busy` : une opération tourne (la carte l'a). */
export function xpdiffHtml(busy) {
  const d = S?.xp?.data;
  if (!d || !known()) return '';
  const m = xd(),
    why = blockedBy(d),
    off = why || busy || m.working || frozen() ? ' disabled' : '',
    r = m.result;
  return `<div class="d-xpdiff" data-xpdiff data-xd-state="${why || 'ready'}"><p class="d-xp-title"><b>${esc(tt(TXD.title))}</b></p><p class="f-muted">${esc(tt(TXD.what))}</p>
    <p class="d-verbs"><button type="button" class="primary" data-act="xpdiff-write"${off}>${esc(tt(TXD.write))}</button></p>${why ? `<p class="f-muted" data-xd-why>${esc(tt(TXD.blocked[why]))}</p>` : ''}${m.working ? `<p class="f-muted" role="status">${esc(tt(TXD.running))}</p>` : ''}${r ? `<p class="f-muted f-ok" data-xd-result role="status">${esc(tt(TXD.done, {
    n: r.n,
    f: r.f
  }))}</p><p class="f-muted">${esc(tt(TXD.counts, {
    a: r.counts[0],
    b: r.counts[1],
    c: r.counts[2],
    d: r.counts[3]
  }))}${r.truncated ? ` ${esc(tt(TXD.truncated))}` : ''}</p>${r.ignored ? `<p class="f-muted f-warn" data-xd-ignored>${esc(tt(TXD.ignored, {
    k: r.ignored
  }))}</p>` : ''}<p class="d-verbs"><button type="button" data-act="xpdiff-open">${esc(tt(TXD.open))}</button></p>` : ''}</div>`;
}
/** Le bloc du chapitre `xplane-diff` (niveau de la table de meta.js) : rien au-dessous de ce niveau. */
export const xpdiffChapter = busy => chap('xplane-diff', xpdiffHtml(busy));
/** « Écrire le différentiel » et « Ouvrir le dossier des données » : un clic RÉEL seulement ; un seul geste à la fois, jamais pendant une opération. L'échec du verbe est une notification à phrase fermée par code. */
export async function xpdiffGesture(act, trusted) {
  const me = S,
    m = S?.xd,
    d = S?.xp?.data;
  if (!m || !d || !trusted || m.working || frozen() || busyNow() || !known() || !chapterShown(pageLevel(), 'xplane-diff')) return;
  if (act === 'xpdiff-open') {
    let r = null;
    try {
      r = await S.ctx.launcher.call('folders/open', {
        id: 'data'
      });
    } catch {
      r = null; // jamais le texte de l'erreur
    }
    if (S === me && !(r && r.ok === true)) S.ctx.notify(tt(TXD.folderFail), 'err');
    return;
  }
  if (act !== 'xpdiff-write' || blockedBy(d)) return;
  m.working = true;
  m.result = null;
  renderBuild();
  let final = null;
  try {
    final = await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'xplane',
      verb: 'diff',
      args: {}
    }, {
      onProgress: () => {},
      signal: new AbortController().signal
    }));
  } catch {
    final = null; // jamais le texte de l'erreur
  }
  if (S !== me) return;
  const r = final && final.state === 'done' && final.result && typeof final.result === 'object' ? final.result : null,
    out = resultOf(r);
  if (out && out.f) m.result = out;
  else S.ctx.notify(tt(TXD.reason[REASONS.includes(r?.reason) ? r.reason : 'refused']), 'err');
  m.working = false;
  renderBuild();
}
