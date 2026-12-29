// V3 missions — l'identification du Cadre de l'éditeur : ce que la V2 (apps/cpco/mission_editor.html, « Identification » ; mission_store.js,
// savedState et renderSaveState) montrait autour de l'identifiant et que l'atelier n'avait pas. Sorti d'editor_view.js (au plafond du cas I65) ;
// propriétaire : la session « Création de missions ». Le calcul est pur ; le HTML est assemblé ici, l'écran (editor_view.js) ne fait
// qu'appeler les fonctions ci-dessous à six endroits (tous marqués IDENT) : il ne porte aucune règle de ce fichier.
//
// API (editor.js le rend sous le nom `IDENT`) :
//   crewChoices(id, next) → les identifiants proposés à la saisie : le numéro de l'opération seul, puis ses lettres d'équipe A, B, C et Z
//     (organisation d'un exercice) ; le numéro est celui de `id` quand il en a un (une mission qu'on modifie propose ses sœurs), sinon `next`.
//   theatreOf(icao) → le théâtre d'un terrain français d'après son code OACI ('' hors de ces territoires) : la table de la V2.
//   theatreMismatch(cadre) → { t, w, i } quand le théâtre choisi n'est pas celui du terrain de départ (sans accents ni casse), sinon null.
//   changedCount(a, b) → le nombre de champs (feuilles) qui diffèrent entre deux documents.
//   cadre(s, html) → l'HTML du Cadre complété : la liste des lettres d'équipe sur l'identifiant, le théâtre contredit avec son bouton, l'auteur
//     et la date. KEYS : les champs saisis → la clé du cadre (edInput).
//   saveState(s, doc) → { kind, n, since, dirty } ; saveClass(s, doc) ; stateHtml(s, doc) : la ligne d'état sous « Enregistrer » ; follow(s, doc, q,
//     text) la tient à jour à la frappe (text est rendu tel quel : il s'emploie à la place d'une écriture déjà là) ; act(s, b, draw) : le bouton
//     du théâtre.
//   La ligne d'état se rafraîchit seule toutes les 30 s (« il y a n min »), tant qu'elle est à l'écran.
//   withAuthor(s, cadre, mode) → le cadre, son auteur prérempli du trigramme de l'appareil (l'ergonome, 23/12 : modifiable ; sans trigramme
//     lisible, vide) pour une mission neuve ou une copie, jamais pour « Modifier » (rien n'est prérempli d'ailleurs que du fichier, audit 182).

import {
  EDTX
} from './editor_texts.js';
import {
  fieldCode
} from './editor.js';
import {
  triOf
} from '../../frame/lib/mission.js';
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition

/** Les champs saisis du Cadre qui ne sont pas dans editor_view.js : la clé de `s.ed.cadre` qu'ils écrivent. */
export const KEYS = {
  edauthor: 'author',
  eddate: 'date'
};

/** Les lettres d'équipe proposées après le numéro d'une opération (A, B, C ; Z : l'organisation d'un exercice, V2). */
const CREWS = ['', 'A', 'B', 'C', 'Z'];

/** Échappe un texte pour du HTML. */
const esc = globalThis.FrameEsc;

/** Voir l'en-tête. */
export function crewChoices(id, next = '') {
  const base = /^[A-Z]-\d{3}/.exec(String(id || '').trim().toUpperCase())?.[0] || /^[A-Z]-\d{3}/.exec(String(next || ''))?.[0] || '';
  return base ? CREWS.map(l => base + l) : [];
}

/** Voir l'en-tête (la table de la V2, apps/cpco/mission_skeleton.js : LFK Corse, LF métropole, TFF Antilles, SO Guyane, FMCZ Mayotte, FME
 *  Réunion, NW Nouvelle-Calédonie, NT Polynésie). */
export function theatreOf(icao) {
  const c = String(icao || '').trim().toUpperCase();
  if (!/^[A-Z]{4}$/.test(c)) return '';
  return c.startsWith('LFK') ? 'Corse' : c.startsWith('LF') ? 'métropole' : c.startsWith('TFF') ? 'Antilles' : c.startsWith('SO') ?
    'Guyane' :
    c === 'FMCZ' ? 'Mayotte' : c.startsWith('FME') ? 'Réunion' : c.startsWith('NW') ? 'Nouvelle-Calédonie' : c.startsWith('NT') ?
    'Polynésie' : '';
}

const fold = v => String(v || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();

/** Voir l'en-tête. */
export function theatreMismatch(cadre) {
  const t = String(cadre?.theatre || '').trim(),
    i = fieldCode(cadre?.dep || ''),
    w = theatreOf(i);
  return t && w && fold(t) !== fold(w) ? {
    t,
    w,
    i
  } : null;
}

/** Voir l'en-tête (une feuille : tout ce qui n'est pas un objet ; un tableau se lit case par case). */
export function changedCount(a, b) {
  let n = 0;
  const walk = (x, y) => {
    if (x === y) return;
    if (x && y && typeof x === 'object' && typeof y === 'object') {
      for (const k of new Set([...Object.keys(x), ...Object.keys(y)])) walk(x[k], y[k]);
      return;
    }
    n++;
  };
  walk(a, b);
  return n;
}

/** Le bloc fermé qui commence à `from` dans `html` (un `<div`) : l'index juste après son `</div>` ; -1 si le bloc n'est pas fermé. */
function endOfDiv(html, from) {
  const tag = /<(\/?)div\b/g;
  let depth = 0,
    m;
  tag.lastIndex = from;
  while ((m = tag.exec(html))) {
    depth += m[1] ? -1 : 1;
    if (!depth) return html.indexOf('>', m.index) + 1;
  }
  return -1;
}

/** L'auteur prérempli (voir l'en-tête). */
export function withAuthor(s, cadre, mode) {
  const tri = triOf(s?.ctx?.identity?.trigram);
  if (mode !== 'edit' && cadre && !cadre.author && tri) cadre.author = tri;
  return cadre;
}

/** Le Cadre complété (voir l'en-tête). `html` est celui d'editor_view.js (edCadreHtml) ; ce qui manque s'y insère sans en retirer rien, la
 *  seule retouche étant l'identifiant : sa liste de lettres d'équipe, et sa longueur permise (le format est « T-086 » puis une lettre). */
export function cadre(s, html) {
  const e = s.ed,
    c = e.cadre,
    ids = crewChoices(c.id, ''),
    tt = k => s.tt(EDTX[k]);
  let out = html;
  // la lettre d'équipe : un champ de cinq signes ne pouvait pas la porter (« S-002A » en fait six) ; la liste la propose
  out = out.replace(/(<input data-k="edid"[^>]*?) maxlength="5"/, `$1 maxlength="6" list="ms-edids" title="${esc(tt('idCrewTip'))}"`);
  const list = ids.length ? `<datalist id="ms-edids">${ids.map(v => `<option value="${esc(v)}"></option>`).join('')}</datalist>` : '';
  const bad = theatreMismatch(c),
    hint = bad ? `<p class="f-muted ms-edtheatre" data-edtheatre>${esc(s.tt(EDTX.thWrong, bad))} <button type="button" data-do="edthfix" data-w="${esc(
      bad.w)}">${esc(s.tt(EDTX.thFix, bad))}</button></p>` : '';
  const field = (k, label, input) => `<label class="f-field"><span>${esc(tt(label))}</span>${input}</label>`,
    row = `<div class="f-row" data-edident>${field('edauthor', 'idAuthor', `<input data-k="edauthor" value="${esc(c.author)}" maxlength="80" autocomplete="off">`)}${field('eddate', 'idDate', `<input data-k="eddate" type="date" value="${esc(c.date)}">`)}</div>`,
    at = out.indexOf('<div class="f-row ms-cadrepair">'),
    end = at < 0 ? -1 : endOfDiv(out, at);
  // sous la ligne du théâtre (le Cadre d'une liaison n'en a pas : tout au bout)
  return end < 0 ? out + hint + row + list : out.slice(0, end) + hint + row + list + out.slice(end);
}

/** Le dernier réglage de l'état : l'âge d'un instant, dit en mots (« à l'instant », « il y a 3 min », « il y a 2 h »). */
function ago(s, since, now = Date.now()) {
  const min = Math.floor((now - since) / 60000);
  return min < 1 ? s.tt(EDTX.ssNow) : min < 60 ? s.tt(EDTX.ssMin, {
    n: min
  }) : s.tt(EDTX.ssHour, {
    n: Math.floor(min / 60)
  });
}

/** Voir l'en-tête : « changé » se lit contre ce que « Annuler » rend (`start`, sinon le fichier lu) ; l'instant du premier changement est gardé
 *  dans la séance (`dirtyAt`) et s'efface quand tout est revenu à l'identique. Une mission neuve ou copiée n'est pas encore dans le registre. */
export function saveState(s, doc) {
  const e = s.ed,
    base = e.start || e.base,
    n = changedCount(doc, base),
    kind = e.mode === 'edit' ? 'edit' : 'new';
  if (n && !e.dirtyAt) e.dirtyAt = Date.now();
  else if (!n) e.dirtyAt = 0;
  return {
    kind,
    n,
    since: e.dirtyAt || 0,
    dirty: kind === 'new' || n > 0
  };
}

/** Voir l'en-tête : la classe du bouton « Enregistrer » — mis en avant (`primary`) quand il y a quelque chose à enregistrer. */
export const saveClass = (s, doc) => saveState(s, doc).dirty ? 'primary' : 'ms-edsame';

/** Le texte de la ligne d'état. */
function stateText(s, st, now = Date.now()) {
  const a = st.since ? ago(s, st.since, now) : '';
  return st.kind === 'new' ? st.n && a ? s.tt(EDTX.ssNewDirty, {
    a,
    n: st.n
  }) : s.tt(EDTX.ssNew) : st.n ? s.tt(EDTX.ssDirty, {
    a,
    n: st.n
  }) : s.tt(EDTX.ssSame);
}

let TICK = 0,
  LAST = null; // la page dont la ligne d'état est tenue à jour par la minuterie

/** Tient « il y a n min » à jour : toutes les 30 s, tant que la ligne est à l'écran (sinon la minuterie s'arrête). */
function tick() {
  const node = document.querySelector('[data-edsavestate]');
  if (!node || !LAST?.ed) {
    clearInterval(TICK);
    TICK = 0;
    return;
  }
  const since = +node.dataset.since;
  if (since) node.querySelector('span:last-child').textContent = stateText(LAST, {
    kind: node.dataset.kind,
    n: +node.dataset.n,
    since
  });
}

/** Voir l'en-tête. */
export function stateHtml(s, doc) {
  const st = saveState(s, doc);
  LAST = s;
  if (!TICK && typeof setInterval === 'function') TICK = setInterval(tick, 30000);
  return `<p class="f-muted" data-edsavestate data-kind="${st.kind}" data-n="${st.n}" data-since="${st.since}" style="margin:6px 0 0"><span class="f-dot" data-kind="${
    st.dirty ? 'warn' : 'ok'}" aria-hidden="true"></span> <span>${esc(stateText(s, st))}</span></p>`;
}

/** Voir l'en-tête : la ligne d'état et le bouton suivent la frappe SUR PLACE (jamais redessinés : le champ garde son curseur). */
export function follow(s, doc, q, text) {
  const st = saveState(s, doc),
    node = q('[data-edsavestate]'),
    btn = q('[data-do="edsave"]');
  LAST = s;
  if (node) {
    const msg = stateText(s, st),
      span = node.querySelector('span:last-child');
    if (span && span.textContent !== msg) span.textContent = msg;
    Object.assign(node.dataset, {
      kind: st.kind,
      n: String(st.n),
      since: String(st.since)
    });
    const dot = node.querySelector('.f-dot');
    if (dot) dot.dataset.kind = st.dirty ? 'warn' : 'ok';
  }
  if (btn) {
    btn.classList.toggle('primary', st.dirty);
    btn.classList.toggle('ms-edsame', !st.dirty);
  }
  return text;
}

/** Voir l'en-tête : « Mettre <théâtre> » corrige le théâtre du Cadre d'après le terrain de départ. Rend vrai quand le geste est le sien. */
export function act(s, b, draw) {
  if (b?.dataset?.do !== 'edthfix' || !s.ed) return false;
  const w = String(b.dataset.w || '');
  if (w) s.ed.cadre.theatre = w;
  draw(s);
  return true;
}
