// V3 cadre — la liste de propositions posée sous un champ (SOG-0465, sortie de modules/fuel/suggest.js, refonte § 10.33 R-F5) : un seul
// composant pour tout champ qui propose — les champs de terrain (ad_field.js : Carburant, l'atelier de Missions), le champ de route
// de Carburant (routecomplete.js), les types d'Aéronefs ; chacun garde ses sources et sa façon d'écrire le choix. Liste posée par-dessus
// la suite de l'écran sous le champ, sept propositions au plus (l'appelant les donne), ↑ ↓ Entrée Échap, toucher, fermée quand le
// champ perd le focus (sauf vers la liste) ; un choix rend au champ l'évènement `input` d'une frappe. Ni réseau, ni stockage.
//
// Interface étroite (createSuggestList(o) → api) :
//   o = {
//     body(),           le corps de l'écran (null une fois démonté)
//     box,              le sélecteur de la zone de la liste ('[data-adsug]')
//     attr,             l'attribut qui porte la valeur d'une proposition ('code' → data-code)
//     idPrefix,         le préfixe des identifiants des propositions ('fu-sug' → fu-sug-0…)
//     fields(),         les champs que la liste sert (aria-expanded)
//     owns(el),         el est-il un de ces champs
//     write(input, v)   écrit la valeur choisie dans le champ ; faux si rien n'est écrit
//     t(row)            facultatif : le traducteur de l'écran (ctx.t) — sans lui, la ligne d'état ci-dessous n'est jamais dessinée
//     fitBelow          facultatif, faux par défaut (les autres listes ne changent pas) : la liste s'ouvre TOUJOURS sous le champ (jamais au-dessus, où elle
//                       recouvrirait ce qui le précède : la carte de l'éditeur de route), sa hauteur est bornée au bas visible de l'écran (la barre du bas
//                       `.f-tabbar` du téléphone comprise, mesurée à l'écran) et elle défile dedans ; la ligne atteinte aux flèches reste visible ; tant
//                       qu'elle est ouverte, elle suit son champ quand la page défile ou que la fenêtre change de taille (un écouteur posé à l'ouverture,
//                       retiré à la fermeture : aucun minuteur)
//   }
//   api = { ticket, live, show, append, resync, reposition, close, onKey, onFocusOut, onPointerDown, onClick, input, hits, picking }
//   show(input, hits) : hits = [{ value, label, text? }] — value, la valeur rendue au champ (data-<attr>) ; text, facultatif, ce que la ligne
//   montre en gras à sa place (une valeur qui est une clé interne : « XRN@45.2,1.2 » montre « XRN ») ; label, la suite de la ligne
//   show(input, hits, state) : `state`, facultatif, l'état de la réponse d'aerodb.suggest (SOG-0853) — 'loading' (des zones se lisent encore) ou
//   'incomplete' (une zone n'a pas pu être lue) : la liste finit alors par une ligne qui ne se choisit pas et le dit ; 'ready' ou rien : aucune ligne.
//   Une liste partielle se lisait sinon comme « ce terrain n'existe pas ». L'appelant redemande ('loading' : aerodb n'émet aucun évènement).
//   append(input, hits) : des propositions de plus SOUS celles de la liste ouverte (une réponse tardive) : la proposition surlignée ne bouge pas, les
//   numéros se suivent ; sur une liste cachée, elle s'ouvre sous `input` ; rend le nombre de propositions ajoutées.
//   reposition() : remet la liste OUVERTE sous son champ (ou au-dessus) après que l'écran a changé de taille (la carte de l'éditeur de route se replie ou grandit, la
//   page défile), SANS la reconstruire : propositions, numéros et ligne surlignée restent ; rend vrai si une liste ouverte a été replacée. show() reconstruit et perd la surbrillance.
//   resync() : remet les numéros et les propositions d'accord avec les boutons de la liste après qu'un appelant en a déplacé un.

import './esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition
/** Échappe un texte pour du HTML. */
const esc = globalThis.FrameEsc;

/** SOG-0853 : les deux phrases de la ligne d'état d'une liste (quatre langues) ; une seule règle pour tous les écrans qui proposent des
 *  terrains (ad_field.js, la recherche de la Carte). Le texte vient de `suggestNote`, jamais d'une copie. */
export const SUGGEST_STATE_TEXT = {
  loading: ['Lecture des terrains en cours…', 'Reading the aerodromes…', 'Flugplätze werden noch gelesen …', 'Leyendo los aeródromos…'],
  incomplete: ['Certaines zones n\'ont pas pu être lues : liste incomplète.', 'Some zones could not be read: the list is incomplete.',
    'Einige Zonen konnten nicht gelesen werden: Liste unvollständig.', 'No se pudieron leer algunas zonas: lista incompleta.'
  ]
};
/** La ligne d'état pour l'état `state` d'aerodb.suggest : le texte (traduit par `tr`), ou '' pour 'ready', un état inconnu ou sans traducteur. */
export const suggestNote = (state, tr) => typeof tr === 'function' && Object.hasOwn(SUGGEST_STATE_TEXT, state) ? String(tr(
  SUGGEST_STATE_TEXT[state]) || '') : '';

/** Crée une liste de propositions pour un ou plusieurs champs d'un écran. */
export function createSuggestList(o) {
  const st = {
      seq: 0, // dernière demande : seule elle est dessinée
      input: null, // le champ qui porte la liste ouverte
      hits: [], // propositions affichées [{ value, label }]
      active: -1, // proposition surlignée au clavier
      picking: false // un choix est en train d'être écrit dans le champ (son évènement input ne rouvre pas la liste)
    },
    box = () => o.body()?.querySelector(o.box) || null,
    expanded = (input, on) => {
      for (const f of o.fields() || []) f?.setAttribute('aria-expanded', on && f === input ? 'true' : 'false');
      if (o.fitBelow === true) track(on); // la liste ouverte suit son champ
    },
    fits = o.fitBelow === true;
  let tracking = false;

  /** fitBelow : la liste ouverte est remise sous son champ quand la page défile (n'importe quel bloc : le défilement ne remonte pas, il se capte) ou
   *  que la fenêtre change de taille ; le défilement de la liste elle-même n'est pas le sien. Posé à l'ouverture, retiré à la fermeture. */
  function moved(e) {
    if (e?.target && e.target === box()) return;
    reposition();
  }

  function track(on) {
    if (on === tracking) return;
    tracking = on;
    const f = on ? window.addEventListener : window.removeEventListener;
    f.call(window, 'scroll', moved, {
      capture: true,
      passive: true
    });
    f.call(window, 'resize', moved, {
      passive: true
    });
  }

  /** Ferme la liste et vide son contenu (le champ garde son focus). */
  function close() {
    st.seq++;
    st.input = null;
    st.hits = [];
    st.active = -1;
    const el = box();
    if (el) {
      el.hidden = true;
      el.innerHTML = '';
    }
    expanded(null, false);
  }

  /** Surligne la proposition `i` (clavier) et la signale au lecteur d'écran. */
  function activate(i) {
    st.active = i;
    box()?.querySelectorAll('[role="option"]:not([data-note])').forEach((x, j) => x.setAttribute('aria-selected', j === i ? 'true' :
      'false'));
    const input = st.input;
    if (input) i >= 0 ? input.setAttribute('aria-activedescendant', `${o.idPrefix}-${i}`) : input.removeAttribute('aria-activedescendant');
    if (fits && i >= 0) reveal(box(), i);
  }

  /** fitBelow : la proposition `i` entièrement visible dans la liste qui défile (la liste seule défile, jamais la page). */
  function reveal(el, i) {
    const x = el?.querySelectorAll('[role="option"]:not([data-note])')[i];
    if (!x || el.scrollHeight <= el.clientHeight) return;
    const end = x.offsetTop + x.offsetHeight;
    if (x.offsetTop < el.scrollTop) el.scrollTop = x.offsetTop;
    else if (end > el.scrollTop + el.clientHeight) el.scrollTop = end - el.clientHeight;
  }

  /** SOG-0519 (l'utilisateur : la liste de « lan » collée en haut de la fenêtre, sur l'en-tête, loin du champ) : la liste se pose SOUS
   *  le libellé du champ, ou au-dessus quand la place manque dessous et qu'il y en a plus dessus ; jamais sur l'en-tête du cadre. La
   *  mesure est faite à l'écran (getBoundingClientRect) contre le bloc qui contient la liste, son propre parent, rendu positionné s'il ne
   *  l'est pas : la liste et son champ sont alors dans le même bloc défilant, et la liste suit le défilement sans écouteur. L'ancien
   *  calcul (offsetTop du libellé) ne valait que si le libellé et la liste avaient le même bloc de référence. */
  function place(el, label) {
    const parent = el.parentElement;
    if (parent && getComputedStyle(parent).position === 'static') parent.style.position = 'relative';
    const ref = el.offsetParent || parent;
    if (!ref) return;
    const rr = ref.getBoundingClientRect(),
      lr = label.getBoundingClientRect(),
      h = el.offsetHeight,
      head = Math.max(0, document.querySelector('.f-head')?.getBoundingClientRect().bottom || 0),
      below = window.innerHeight - lr.bottom,
      above = lr.top - head,
      up = !fits && below < h && above > below,
      top = (up ? lr.top - h : lr.bottom) - rr.top - (ref.clientTop || 0) + (ref.scrollTop || 0);
    if (fits) cap(el, lr.bottom);
    put(el.style, 'top', `${Math.round(top)}px`);
    if (el.dataset.side !== (up ? 'above' : 'below')) el.dataset.side = up ? 'above' : 'below';
  }

  /** Une écriture de style seulement si la valeur change. */
  function put(style, k, v) {
    if (style[k] !== v) style[k] = v;
  }

  /** fitBelow : le bas visible de l'écran à cet instant — le bas de la fenêtre (la partie que le clavier tactile laisse), ou le haut de la barre du
   *  bas du téléphone quand elle est affichée. */
  function visibleBottom() {
    const vv = window.visualViewport,
      end = vv ? Math.min(window.innerHeight, vv.offsetTop + vv.height) : window.innerHeight,
      bar = document.querySelector('.f-tabbar'),
      r = bar && getComputedStyle(bar).display !== 'none' ? bar.getBoundingClientRect() : null;
    return r?.height && r.top > 0 ? Math.min(end, r.top) : end;
  }

  /** fitBelow : la hauteur de la liste bornée à la place qui reste sous le champ (8 px de marge, deux lignes au moins), la liste défile dedans. */
  function cap(el, fieldBottom) {
    const room = Math.floor(visibleBottom() - fieldBottom - 8),
      natural = el.scrollHeight + el.offsetHeight - el.clientHeight, // le contenu entier, bordures comprises
      max = natural > room ? Math.max(room, 88) : 0;
    put(el.style, 'maxHeight', max ? `${max}px` : '');
    put(el.style, 'overflowY', max ? 'auto' : '');
    put(el.style, 'overscrollBehavior', max ? 'contain' : '');
  }

  /** Une proposition : un bouton, son numéro `i` dans l'identifiant (aria-activedescendant). */
  const item = (h, i) => `<button type="button" role="option" class="f-item fu-sugitem" id="${o.idPrefix}-${i}" tabindex="-1" aria-selected="false" data-${o.attr}="${esc(h.value)}"><span><b>${esc(h.text ?? h.value)}</b> ${esc(h.label)}</span></button>`;

  /** Dessine la liste sous le champ input : posée par-dessus la suite de l'écran, sous le libellé du champ (au-dessus faute de place). */
  function show(input, hits, state) {
    const el = box(),
      label = input?.closest('label');
    if (!el || !input || !label) return;
    st.input = input;
    st.hits = hits;
    // SOG-0853 : la ligne d'état, la dernière, qui ne se choisit pas (option désactivée, sans data-<attr> : ni clic, ni clavier)
    const note = suggestNote(state, o.t);
    el.innerHTML = hits.map(item).join('') + (note ? `<div role="option" aria-disabled="true" class="f-muted fu-sugnote" data-note="${esc(state)}" style="padding:8px 12px">${esc(note)}</div>` :
      ''); // `text` : ce que la ligne montre quand la valeur est une clé interne
    el.hidden = !hits.length && !note;
    if (!el.hidden) place(el, label); // SOG-0519 : mesurée visible, sous (ou sur) son champ
    expanded(input, !el.hidden);
    activate(-1);
  }

  /** Ajoute des propositions SOUS celles de la liste ouverte (une réponse tardive : le registre en complétion) sans toucher à celles qui sont
   *  là : la proposition surlignée reste la même, les numéros se suivent (une note, `data-note`, n'en prend pas). Sur une liste cachée, elle
   *  s'ouvre sous `input`. Rend le nombre de propositions ajoutées (0 : pas de champ, ou la liste est celle d'un autre champ). */
  function append(input, hits) {
    const el = box(),
      label = input?.closest('label');
    if (!el || !input || !label || !hits?.length || (st.input && st.input !== input)) return 0;
    const h0 = el.offsetHeight,
      shut = el.hidden;
    el.insertAdjacentHTML('beforeend', hits.map((h, i) => item(h, i)).join(''));
    resync(hits);
    st.input = input;
    if (shut) {
      el.hidden = false;
      place(el, label);
    } else if (fits) place(el, label); // bornée au bas visible : une ligne de plus peut la faire défiler
    else if (el.dataset.side === 'above') el.style.top = `${parseFloat(el.style.top) - (el.offsetHeight - h0)}px`; // posée au-dessus : elle remonte
    expanded(input, true);
    return hits.length;
  }

  /** Remet d'accord les numéros, les propositions et la surbrillance avec les boutons de la liste, après qu'on en a ajouté ou déplacé (un
   *  bouton qu'on a ôté ne laisse pas de trou) : la proposition surlignée reste la même. `more` : propositions nouvelles, pour leur valeur. */
  function resync(more = []) {
    const el = box();
    if (!el) return;
    const lit = el.querySelector('[aria-selected="true"]'),
      btns = [...el.querySelectorAll('button[role="option"]')],
      known = new Map([...st.hits, ...more].map(h => [String(h.value), h]));
    btns.forEach((b, i) => {
      b.id = `${o.idPrefix}-${i}`;
    });
    st.hits = btns.map(b => known.get(b.getAttribute(`data-${o.attr}`)) || {
      value: ''
    });
    activate(lit ? btns.indexOf(lit) : -1);
  }

  /** Remet la liste ouverte à sa place après un changement de taille de l'écran, sans toucher à ses propositions ni à la surbrillance. */
  function reposition() {
    const el = box(),
      label = st.input?.closest('label');
    if (!el) track(false); // l'écran n'est plus là : l'écouteur part avec lui
    if (!el || el.hidden || !label) return false;
    place(el, label);
    return true;
  }

  /** Choisit une valeur : le champ la reçoit (o.write), la liste se ferme, puis le champ reçoit l'évènement `input` comme une frappe
   *  (même chemin que la saisie) ; le focus reste où il était. */
  function pick(value) {
    const input = st.input;
    if (!input || !value || !o.write(input, value)) return close();
    close();
    st.picking = true;
    try {
      input.dispatchEvent(new Event('input', {
        bubbles: true
      }));
    } finally {
      st.picking = false;
    }
  }

  /** Clavier dans le champ de la liste ouverte : ↓ ↑ déplacent, Entrée choisit la proposition surlignée, Échap ferme. Vrai si la
   *  touche est prise. */
  function onKey(e) {
    if (!o.owns(e.target) || e.target !== st.input || !st.hits.length) return false;
    const n = st.hits.length;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      activate(e.key === 'ArrowDown' ? (st.active + 1) % n : (st.active - 1 + n) % n);
      return true;
    }
    if (e.key === 'Enter' && st.active >= 0) {
      e.preventDefault();
      pick(st.hits[st.active].value);
      return true;
    }
    if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      close();
      return true;
    }
    return false;
  }

  /** Un champ perd le focus : la liste se ferme (sauf si le focus passe dans la liste elle-même). */
  function onFocusOut(e) {
    if (!o.owns(e.target) || box()?.contains(e.relatedTarget)) return;
    close();
  }

  /** Appui sur une proposition : le champ garde le focus (pas de flou, donc pas de fermeture avant le clic) ; le choix se fait au clic. */
  function onPointerDown(e) {
    if (e.target.closest?.(o.box)) e.preventDefault();
  }

  /** Clic ou toucher sur une proposition : sa valeur est choisie. Vrai si le clic était pour la liste. */
  function onClick(e) {
    const item = e.target.closest?.(`${o.box} [data-${o.attr}]`);
    if (!item) return false;
    pick(item.getAttribute(`data-${o.attr}`));
    return true;
  }

  return {
    /** Une nouvelle demande de propositions : son numéro (seule la dernière est dessinée). */
    ticket: () => ++st.seq,
    /** La demande t est-elle toujours la dernière, l'écran toujours là. */
    live: t => t === st.seq && !!o.body(),
    show,
    append,
    resync,
    reposition,
    close,
    onKey,
    onFocusOut,
    onPointerDown,
    onClick,
    /** Le champ qui porte la liste ouverte, ou null. */
    input: () => st.input,
    /** Les propositions affichées. */
    hits: () => st.hits,
    /** Vrai pendant qu'un choix est rendu au champ. */
    picking: () => !!st.picking
  };
}
