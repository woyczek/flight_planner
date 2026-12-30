// V3 data — le bloc « Différentiel avec X-Plane » de la carte X-Plane (30 déc. 2026, l'ergonome ; AeroDB) : UN bouton qui écrit, sur ce poste, le fichier texte du différentiel des voies (ce que l'AIP lu n'a pas donné ou
// contredit, et qu'X-Plane connaît) par le verbe `xplane/diff` du lanceur. Il ne part que d'un clic RÉEL (`isTrusted`) ; il lit la base et le réseau déjà construits, jamais le dossier d'X-Plane. La page ne donne au lanceur
// que `{}` ; ses réponses sont lues comme une entrée non fiable (comptes bornés, nom de fichier de forme fermée, code de refus de la liste), jamais un texte de lui ni un chemin : le fichier est nommé, son dossier est dit par
// son nom relatif aux données, et « Ouvrir le dossier des données » envoie l'identifiant seul (`folders/open { id: 'data' }`, le geste de Réglages). Le bloc est un PLI fermé au bas de la carte (un geste rare : la carte ne grandit pas pour qui ne s'en sert pas). État : S.xd = { open, working, result (null | { n, f, counts, truncated, ignored, legs, countries }) }.
import {
  busyNow,
  certifiedFor,
  esc,
  frozen,
  lang,
  ROUTE,
  S,
  serial,
  tt
} from './state.js';
import {
  fold
} from '../../frame/lib/fold.js';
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
const MAX_SHOWN = 12; // les pays dits d'un coup ; « et n autres » ensuite
const xd = () => S.xd ||= {
  open: false,
  working: false,
  result: null
};
const count = v => Number.isInteger(v) && v >= 0 && v <= 1e7 ? v : 0;
/** Le pli s'ouvre ou se ferme (module.js : FOLD_EFFECT) : l'état d'ouverture est gardé d'un dessin à l'autre. */
export function xpdiffOpen(open) {
  if (S) xd().open = !!open;
}
/** Ce que le lanceur répond, borné : { n, f, counts [4], truncated, ignored, legs, countries (codes de deux lettres, 100 au plus) } ; null sans réponse lisible (le nom du fichier a la forme fermée du verbe). */
function resultOf(r) {
  if (!r || typeof r !== 'object' || r.ok !== true) return null;
  const c = r.counts && typeof r.counts === 'object' ? r.counts : {};
  return {
    n: count(r.lines),
    f: typeof r.file === 'string' && /^differential_(\d{4}|xxxx)\.txt$/.test(r.file) ? r.file : '',
    counts: CODES.map(k => count(c[k])),
    truncated: r.truncated === true,
    ignored: count(r.ignored),
    legs: count(r.legs),
    countries: [...new Set((Array.isArray(r.countries) ? r.countries : []).filter(z => typeof z === 'string' && /^[a-z]{2}$/.test(z)).map(
      z => z.toUpperCase()))].sort().slice(0, 100)
  };
}
/** Pourquoi le geste n'est pas offert (la clé du texte), ou '' quand il l'est : aucun dossier d'X-Plane enregistré, un dossier enregistré qui n'est pas utilisable, la coche d'usage personnel, le réseau pas encore lu
 *  (le lanceur le dit aussi : `no-network`). Une cause par état, dite une fois, avec son chemin. */
function blockedBy(d) {
  if (!d.configured) return 'folder';
  if (d.state !== 'ok') return 'bad';
  if (!certifiedFor('xplane')) return 'tick';
  return d.built ? '' : 'net';
}
/** Le résultat d'un geste réussi : « Écrit : n lignes… » avec ses quatre comptes (les TOTAUX trouvés, au-delà de la borne du fichier), puis, chacune sur sa ligne, « le fichier s'arrête à n lignes sur m écarts » (avertissement),
 *  les pays où il y a un écart (douze au plus, puis « et n autres ») et « n tronçons officiels écartés » (avertissement) ; « Aucun écart » quand rien n'est à dire et que rien n'a été écarté. */
function resultHtml(r) {
  const num = n => n.toLocaleString(lang()), // les nombres au format de la suite (« 1 000 »), comme ailleurs dans Données
    gaps = r.counts.reduce((a, b) => a + b, 0),
    line = (cls, text, attr = '') => `<p class="${cls}"${attr}>${esc(text)}</p>`,
    open = `<p class="d-verbs"><button type="button" data-act="xpdiff-open">${esc(tt(TXD.open))}</button></p>`;
  if (!r.n && !r.ignored) return `${line('f-muted f-ok', tt(TXD.none, { f: r.f }), ' data-xd-result role="status"')}${open}`;
  const shown = r.countries.slice(0, MAX_SHOWN).join(', ') + (r.countries.length > MAX_SHOWN ? ` ${tt(TXD.more, { n: r.countries.length - MAX_SHOWN })}` : '');
  return `${line('f-muted f-ok', tt(TXD.done, { n: num(r.n), f: r.f }), ' data-xd-result role="status"')}${line('f-muted', tt(TXD.counts, { a: num(r.counts[0]), b: num(r.counts[1]), c: num(r.counts[2]), d: num(r.counts[3]) }))}${r.truncated ? line('f-muted f-warn', tt(TXD.stops, { a: num(r.n), b: num(gaps) }), ' data-xd-stops') : ''}${r.countries.length ? line('f-muted', tt(TXD.countries, { k: r.countries.length, l: shown }), ' data-xd-countries') : ''}${r.ignored ? line('f-muted f-warn', r.ignored === 1 ? tt(TXD.ignoredOne) : tt(TXD.ignoredMany, { k: num(r.ignored) }), ' data-xd-ignored') : ''}${open}`;
}
/** Le bloc, dans un pli fermé au bas de la carte : '' sans le verbe ou sans la lecture du dossier ; sinon son titre, sa phrase, le bouton (grisé avec la raison écrite à côté, ou pendant une opération) et, après un
 *  geste réussi, le résultat avec « Ouvrir le dossier des données ». `busy` : une opération tourne (la carte l'a). */
export function xpdiffHtml(busy) {
  const d = S?.xp?.data;
  if (!d || !known()) return '';
  const m = xd(),
    why = blockedBy(d),
    off = why || busy || m.working || frozen() ? ' disabled' : '';
  return fold({
    cls: 'd-xpdiff',
    attrs: {
      'data-xpdiff': true,
      'data-xd-state': why || 'ready'
    },
    key: 'xpdiff',
    open: m.open,
    title: tt(TXD.title),
    body: `<p class="f-muted">${esc(tt(TXD.what))}</p><p class="d-verbs"><button type="button" data-act="xpdiff-write"${off}>${esc(tt(TXD.write))}</button></p>${why ? `<p class="f-muted" data-xd-why>${esc(tt(TXD.blocked[why]))}</p>` : ''}${m.working ? `<p class="f-muted" role="status">${esc(tt(TXD.running))}</p>` : ''}${m.result ? resultHtml(m.result) : ''}`
  });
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
