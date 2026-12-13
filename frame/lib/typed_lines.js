// V3 frame/lib (propriétaire : le cadre) — les LIGNES TYPÉES et leur groupe (SOG-0924, 12 décembre 2026 ; frame/DECISIONS.md) : une liste de lignes (réserve, fait, contrôle, bloquant ;
// un geste facultatif au bout) dessinée par UNE fonction, et le groupe qui la porte, dont l'état se DÉDUIT de ses lignes (la pire : bloquant > réserve > bon ; « pas fait » quand le
// groupe n'est pas rempli). Fuel (l'écran Devis), Réglages et Données ont le même besoin : chacun écrivait ses paragraphes à la main.
// Ce bloc est COMPOSÉ des quatre morceaux que le cadre avait déjà, il n'ajoute ni classe ni dessin :
//   .f-msg[data-kind]  (frame/design/primitives.css) : la couleur d'une réserve (warn) et d'un bloquant (err) ;
//   .f-dl              (primitives.css)               : la grille nom · valeur (une colonne de plus pour le geste, `data-lines`) ;
//   fold.js            (frame/lib/fold.js)            : le groupe est un pli, retenu comme les autres ;
//   altn_sign.js       (frame/lib/altn_sign.js)       : la pastille de l'état (ok ✓, warn !, err ✕ ; « pas fait » ○ y est ajouté, au même endroit).
// Pur : ni page, ni état, ni stockage, ni réseau ; les textes de l'état et des sections sont dits en quatre langues ici, `t` choisit la langue (c.t du module : une ligne [fr, en, de, es]).
//
// API :
//   typedLines(lines, { t }) → le HTML des lignes, triées par le bloc (bloquants, réserves, faits, contrôles : pas l'ordre d'arrivée), un titre de section avant chaque sorte sauf les faits,
//     et seulement quand la liste a au moins DEUX sortes de lignes : une liste d'une seule sorte n'a pas de titre (la barre de couleur de .f-msg suffit ; règle de l'ergonome, 13 déc. 2026).
//     ligne : { kind: 'block' | 'reserve' | 'fact' | 'check', name?, text | html, gesture?: { label, href | act, attrs? }, key?, attrs? }
//       text : du TEXTE (échappé) ; html : du HTML déjà sûr (l'appelant échappe ses valeurs) ; name : le nom (la colonne de gauche, sans elle le texte prend deux colonnes) ;
//       gesture : un lien (href) ou un bouton (act → data-act) au bout de la ligne, à droite ; la ligne entière n'est pas cliquable.
//       key : la clé de la ligne, posée en data-key sur le <div data-line> ; attrs : d'autres attributs data-* du <div data-line> ({ 'data-rwarn': true } → data-rwarn ; true = nu, false / null = rien ; jamais une classe, jamais data-line) :
//         l'auteur d'une ligne (souvent asynchrone) la retrouve dans le DOM quand la liste est redessinée ; une ligne absente de la liste n'est pas dessinée.
//   groupState(lines, { done }) → 'todo' | 'block' | 'reserve' | 'ok' : la pire des lignes ; done === false (rien de rempli) → 'todo'. Un fait et un contrôle ne changent pas l'état.
//   stateBadge(state, { t }) → la pastille : le signe d'altn_sign.js et le mot (bon, réserve, bloquant, pas fait).
//   typedGroup({ key, title, summary, state, lines, done, open, body, cls, attrs, t }) → le HTML du groupe (un pli, fold.js) : le titre, la pastille de l'état (celui de `state`, sinon déduit des lignes),
//     le résumé (affiché replié seulement, sur deux lignes au plus), puis `body` (du HTML déjà sûr, avant les lignes) et les lignes.
import {
  fold
} from './fold.js?v=0';
import {
  altnSignSvg,
  pageDark
} from './altn_sign.js?v=0';
import './esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition

const esc = globalThis.FrameEsc;
const pick = t => typeof t === 'function' ? t : row => row[0];
/** Les mots de l'état et des sections, en quatre langues [fr, en, de, es]. */
export const WORDS = {
  ok: ['bon', 'good', 'gut', 'bien'],
  reserve: ['réserve', 'caveat', 'Vorbehalt', 'reserva'],
  block: ['bloquant', 'blocking', 'blockierend', 'bloqueante'],
  todo: ['pas fait', 'not done', 'nicht erledigt', 'sin hacer'],
  sections: {
    block: ['Bloquant', 'Blocking', 'Blockierend', 'Bloqueante'],
    reserve: ['Réserves', 'Caveats', 'Vorbehalte', 'Reservas'],
    check: ['Contrôles', 'Checks', 'Prüfungen', 'Controles']
  }
};
const ORDER = ['block', 'reserve', 'fact', 'check'],
  // le signe d'altn_sign.js et la couleur (.f-badge[data-kind]) de chaque état ; « pas fait » : l'anneau seul, sans couleur d'attention
  STATES = {
    ok: {
      sign: 'ok',
      kind: 'ok'
    },
    reserve: {
      sign: 'warn',
      kind: 'warn'
    },
    block: {
      sign: 'err',
      kind: 'err'
    },
    todo: {
      sign: 'todo',
      kind: ''
    }
  },
  KIND = {
    reserve: 'warn',
    block: 'err'
  }; // la couleur d'une ligne (.f-msg[data-kind]) : le fait et le contrôle n'en ont pas
const kindOf = l => ORDER.includes(l?.kind) ? l.kind : 'fact';

/** L'état d'un groupe d'après ses lignes : la pire ; rien de rempli (done === false) : « pas fait ». */
export function groupState(lines, {
  done = true
} = {}) {
  if (done === false) return 'todo';
  const kinds = (Array.isArray(lines) ? lines : []).map(kindOf);
  return kinds.includes('block') ? 'block' : kinds.includes('reserve') ? 'reserve' : 'ok';
}

/** La pastille d'un état : le signe et le mot. */
export function stateBadge(state, {
  t
} = {}) {
  const s = Object.hasOwn(STATES, state) ? state : 'ok',
    k = STATES[s].kind;
  return `<span class="f-badge"${k ? ` data-kind="${k}"` : ''} data-state="${s}">${altnSignSvg(STATES[s].sign, pageDark(), { width: 16, height: 16, cls: '' })}${esc(pick(t)(WORDS[s]))}</span>`;
}

/** Des attributs donnés par l'appelant : des noms [a-z0-9-], une valeur échappée, true = attribut nu, false / null = rien ; `only` : un motif de plus que le nom doit suivre. */
const attrsOf = (attrs, only) => Object.entries(attrs && typeof attrs === 'object' ? attrs : {}).filter(([k, v]) => /^[a-z][a-z0-9-]*$/
    .test(k) &&
    (!only || only.test(k)) && v !== false && v != null)
  .map(([k, v]) => v === true ? ` ${k}` : ` ${k}="${esc(v)}"`).join('');
/** Les attributs d'une LIGNE (SOG-0924, temps 1 de Carburant) : sa clé (`key` → data-key) et `attrs` (des data-* seulement : jamais une classe, jamais data-line), pour que l'auteur d'une ligne la retrouve dans le DOM quand la liste est redessinée. */
const lineAttrs = l => (l.key != null && l.key !== '' ? ` data-key="${esc(l.key)}"` : '') + attrsOf(l.attrs, /^data-(?!line$)/);

/** Le geste d'une ligne : un lien (href) ou un bouton (act), ou rien. */
function gestureOf(g, t) {
  if (!g || (g.href == null && g.act == null) || !g.label) return '';
  const extra = attrsOf(g.attrs);
  return g.href != null ? `<a href="${esc(g.href)}"${extra}>${esc(g.label)}</a>` : `<button type="button" data-act="${esc(g.act)}"${extra}>${esc(g.label)}</button>`;
}

/** Les lignes, triées par sorte (stable : l'ordre d'arrivée se garde à l'intérieur d'une sorte). */
export function typedLines(lines, {
  t
} = {}) {
  const tt = pick(t),
    list = (Array.isArray(lines) ? lines : []).filter(l => l && (l.html != null || l.text != null || l.name != null));
  if (!list.length) return '';
  const sorted = ORDER.flatMap(k => list.filter(l => kindOf(l) === k));
  let last = '';
  const titled = new Set(sorted.map(kindOf)).size > 1; // un titre de section distingue des sortes : seule, une sorte n'en a pas
  const rows = sorted.map(l => {
    const k = kindOf(l),
      head = titled && k !== last && WORDS.sections[k] ? `<div data-lines-label="${k}"><dt>${esc(tt(WORDS.sections[k]))}</dt></div>` : '',
      color = KIND[k] ? ` class="f-msg" data-kind="${KIND[k]}"` : '',
      value = l.html != null ? l.html : esc(l.text),
      g = gestureOf(l.gesture, tt);
    last = k;
    return `${head}<div data-line="${k}"${lineAttrs(l)}>${l.name != null ? `<dt>${esc(l.name)}</dt><dd${color}>${value}</dd>` : `<dd${color} data-wide>${value}</dd>`}${g ? `<dd data-gesture>${g}</dd>` : ''}</div>`;
  });
  return `<dl class="f-dl" data-lines>${rows.join('')}</dl>`;
}

/** Le groupe : un pli dont l'en-tête dit le titre, l'état et (replié) le résumé. */
export function typedGroup({
  key,
  title = '',
  summary = '',
  state,
  lines,
  done,
  open = false,
  body = '',
  cls = 'f-group',
  attrs,
  t
} = {}) {
  const s = Object.hasOwn(STATES, state) ? state : groupState(lines, {
    done
  });
  return fold({
    cls,
    attrs: {
      ...attrs,
      'data-state': s
    },
    key,
    open,
    head: `<span><b>${esc(title)}</b> ${stateBadge(s, { t })}${summary ? ` <span class="f-muted" data-summary>${esc(summary)}</span>` : ''}</span>`,
    body: `${body}${typedLines(lines, { t })}`
  });
}
