// V3 missions — « À compléter » dans l'atelier : la liste que le bouton du pied ouvre (les points du départ, puis une ligne par tiroir,
// SOG-0445), jamais bloquante ; « Voir les n autres » (lot 7a) ; un point mène à SA place — l'onglet, la ligne ou le groupe, le champ en main
// (lot 6). Ce qui manque est calculé au cœur (edTodos, edDrawerTodo de editor_view.js : les marques des étapes le lisent aussi).
// Sorti de editor_view.js le 26/12 (D4, bloc 17 du tableau validé par l'ergonome le 20/12 ; cas I65 : le plafond ne monte jamais).
//
// L'état de la séance (s.ed) : `todoOpen` (la liste ouverte), `todoAll` (dépliée en entier) ; un point touché écrit tab, step, sel, placeEdit…
// Les gestes de l'atelier viennent de editor_view.js (GESTES, le `h` de toutes ses vues sorties) : doc(e), draw(s), todos(e, doc),
// drawerTodo(s, doc), names(), places(e), loadStep(e), sheetShow(s), anchorOff() et tx(), les textes du module.
//
// API : KEY et DOES, le champ (aucun) et les gestes (data-do) de la liste — la chaîne de l'atelier (VUES) lui rend la main sur eux ;
//   act(s, b, h) → un geste de la liste ; html(s, doc, h) → la liste (une chaîne) ; btnHtml(s, doc, h) → le libellé du bouton du pied.
import * as MS from '../../frame/lib/mission.js';
import {
  EDTX,
  todoText
} from './editor_texts.js';
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition

const esc = globalThis.FrameEsc;

/** La liste n'a pas de champ (data-k) ; ses gestes (data-do) : l'atelier lui rend la main sur eux. */
export const KEY = null;
export const DOES = ['edtodo', 'edtodomore', 'edtodogo'];

/** « À compléter » : les points à compléter, nommés (jamais bloquants) — la liste que le bouton du pied ouvre : ceux du départ, puis
 *  une ligne par tiroir (SOG-0445). */
function edTodoHtml(s, doc, h) {
  const names = h.names(),
    todo = h.todos(s.ed, doc),
    drawers = s.ed.veil ? [] : h.drawerTodo(s, doc), // SOG-0459 : rien d'un tiroir dans l'atelier voilé
    go = text => `<button type="button" class="f-linkbtn ms-todogo" data-do="edtodogo">${esc(text)}</button>`, // lot 6 : le point mène à SA place
    lines = [...todo.map(t => `<li data-todo="${t.key}">${go(`${todoWhere(s, names, t)} — ${lowerFirst(todoText(s.tt, t) || s.tt(h.tx()[`todo_${t.key}`]))}`)}</li>`), ...drawers.map(t => `<li data-dtodo="${esc(t.name)}" data-dkey="${esc(t.key)}">${go(dashed(t.text))}</li>`)];
  // lot 7a : 8 points ou moins, tous ; au-delà, les 7 premiers puis une rangée « Voir les n autres » (jamais « Voir 1 autre ») qui déplie le reste
  const all = lines.length <= 8 || s.ed.todoAll,
    more = all ? '' : `<li class="ms-todomore"><button type="button" class="ms-todofold" data-do="edtodomore" aria-expanded="false"><span aria-hidden="true">▸</span><span class="ms-todofoldtext">${esc(s.tt(EDTX.atTodoMore, { n: lines.length - 7 }))}</span></button></li>`;
  return lines.length ? `<ul class="ms-lines">${(all ? lines : lines.slice(0, 7)).join('')}${more}</ul>` : `<p>${esc(s.tt(h.tx().edNothing))}</p>`;
}

/** Où mène un point de « À compléter » (lot 6) : { tab, step?, sel?, group?, line?, focus? } ; null si rien ne le dit. */
function edTodoTarget(s, li, h) {
  const e = s.ed,
    doc = h.doc(e);
  if (li.dataset.dtodo !== undefined) { // un tiroir : la ligne du tiroir, le groupe concerné, le champ quand il y en a un
    const x = (MS.readMission(doc)?.drawers || []).find(d => String(d.rank) === li.dataset.dtodo),
      key = li.dataset.dkey;
    if (!x) return null;
    return {
      tab: 'itin',
      sel: x.id,
      group: ['noMessage', 'noBrief'].includes(key) ? 'texts' : 'key',
      focus: {
        noFallback: '[data-drawer] [data-f=fallback]',
        noMessage: '[data-drawer] textarea[data-f=message]',
        noBrief: '[data-drawer] textarea[data-f=brief]'
      } [key] || ''
    };
  }
  const t = h.todos(e, doc).find(x => x.key === li.dataset.todo);
  if (!t) return null;
  const end = k => ({
    tab: 'itin',
    line: `[data-atflow] [data-at="${k}"] [data-do=edplace]`,
    focus: `[data-plform] input[data-k=ed${k}]`
  });
  if (t.key === 'dep' || t.key === 'origin') return end('dep'); // le Départ : sa ligne, son champ commun
  if (t.key === 'arr' || t.key === 'destination') return end('arr');
  if (t.key === 'unplaced') { // un lieu « à placer » : sa ligne, sa fiche
    const i = h.places(e).findIndex(p => !['dep', 'arr'].includes(p.kind) && !p.poly && (p.lat === '' || p.lon === ''));
    return i < 0 ? {
      tab: 'itin'
    } : {
      tab: 'itin',
      line: `[data-atflow] [data-do=edplace][data-i="${i}"]`,
      focus: '[data-plform] input[data-f=lat]'
    };
  }
  if (t.step === 'places') return {
    tab: 'itin'
  };
  const own = {
    title: 'input[data-k=edtitle]',
    theatre: '[data-k=edth]',
    aircraft: '[data-k=edac]'
  } [t.key];
  return {
    tab: 'mission',
    step: t.step,
    focus: `[data-steps] [data-grp="${t.step}"] ${own || 'input, select, textarea, button:not([data-do=edstep])'}`
  };
}

/** Le bouton « À compléter (n) » du pied : son compte (les points du départ et les tiroirs qui en ont), et sur un module large le
 *  premier point. */
function edTodoBtnHtml(s, doc, h) {
  const todo = h.todos(s.ed, doc),
    drawers = s.ed.veil ? [] : h.drawerTodo(s, doc),
    count = todo.length + drawers.length,
    label = esc(s.tt(EDTX.atTodo, {
      n: count
    }));
  return `${count ? `<span class="ms-attodowarn">${label}</span>` : label}`;
}

/** Le texte d'un point après « — » : sans majuscule (« L'objet » aussi), sauf devant un code (« XTST » reste tel quel). */
const lowerFirst = x => /^\p{Lu}['’]?\p{Ll}/u.test(x) ? x[0].toLowerCase() + x.slice(1) : x;

/** « Tiroir 4 : clé sans heure de repli » → « Tiroir 4 — clé sans heure de repli » : la même forme « place — point » que les autres points (le texte source ne change pas). */
const dashed = x => String(x).replace(/\s*:\s+/, ' — ');

/** Où se complète un point de « À compléter » : le Cadre, l'étape ; le départ et l'arrivée se complètent dans LEUR LIGNE de l'itinéraire (lot 5 : ils ne sont plus des champs du Cadre) — le point la nomme. */
const todoWhere = (s, names, t) => t.step === 'places' && !['origin', 'destination'].includes(t.key) ? s.tt(String(t.key).startsWith(
    'uncited_') ? EDTX.atOut : EDTX.atItin) : t.key === 'origin' ? s.tt(EDTX.itNewDep) : t.key === 'destination' ? s.tt(EDTX.itNewArr) : s
  .tt(names[t
    .step]);

/** Un geste de « À compléter » (DOES) : ouvrir ou fermer la liste, la déplier, aller à un point. */
export function act(s, b, h) {
  switch (b.dataset.do) {
    case 'edtodo':
      s.ed.todoOpen = !s.ed.todoOpen;
      if (!s.ed.todoOpen) s.ed.todoAll = false; // refermée, la liste reprend sa forme courte
      return h.draw(s);
    case 'edtodomore': { // lot 7a : « Voir les n autres » déplie le reste dans le même panneau, puis disparaît ; le focus va au premier point déplié
      s.ed.todoAll = true;
      h.draw(s);
      const first = s.el.querySelector('[data-edtodo] .ms-lines > li:nth-child(8) .ms-todogo');
      first?.focus({
        preventScroll: true
      });
      return first?.scrollIntoView?.({
        block: 'nearest'
      });
    }
    case 'edtodogo': { // lot 6 : un point de « À compléter » mène à SA place — l'onglet, la ligne ou le groupe, le champ en main ; la liste se ferme
      const e = s.ed,
        li = b.closest('[data-todo], [data-dtodo]'),
        to = li ? edTodoTarget(s, li, h) : null;
      h.anchorOff();
      e.todoOpen = false;
      if (!to) return h.draw(s);
      e.tab = to.tab;
      if (to.step) {
        e.step = to.step;
        h.loadStep(e);
      }
      if (to.sel) { // la fiche d'un tiroir, son groupe ouvert
        Object.assign(e, {
          sel: to.sel,
          placeEdit: -1,
          mapSel: -1,
          itAt: '',
          drawerAsk: '',
          kinds: '',
          dopen: {
            [to.group]: true
          }
        });
      } else if (to.line) { // la ligne d'un lieu (le Départ, l'Arrivée, un lieu à placer), sa fiche ouverte
        const lb = s.el.querySelector(to.line);
        if (lb) Object.assign(e, {
          placeEdit: +lb.dataset.i,
          itAt: String(lb.dataset.at || '').slice(0, 60),
          sel: 'start',
          mapSel: +lb.dataset.i,
          mapVertex: -1
        });
      }
      h.draw(s);
      const el = to.focus ? s.el.querySelector(to.focus) : null;
      if (el) { // le champ en main, UN seul défilement (preventScroll puis scrollIntoView sous la rangée collante)
        el.focus({
          preventScroll: true
        });
        el.scrollIntoView({
          block: 'center'
        });
      } else if (to.sel) h.sheetShow(s);
      else s.el.querySelector('[data-plform]')?.scrollIntoView?.({
        block: 'center'
      });
      return;
    }
  }
  return false;
}

export {
  edTodoHtml as html,
  edTodoBtnHtml as btnHtml
};
