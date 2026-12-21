// La carte « Route » de Carburant pendant une retouche (frame/SPEC.md § 3.14 « une page ne saute pas » ; l'ergonome, 18 et 19 déc.
// 2026, jalon alpha 7) : un recalcul ne vide plus la carte, et rien de ce qui est montré ne bouge sans un geste du pilote.
//
// La tête du résultat a TROIS RANGÉES FIXES, les mêmes avant, pendant et après un calcul (l'ergonome, 19 déc., sur les captures
// K2017 à 390) ; chacune a la hauteur de son contenu le plus haut à cette largeur — les contenus de l'autre état y sont posés, cachés,
// dans la même case de grille (`ghost`) : la rangée ne change pas de hauteur quand son contenu change.
//   A, l'état : « Calculé à 23:27Z (00:27) » (ou « Périmé… » avec « Recalculer ») ; pendant, « Calcul en cours… 12 s », le compte à la
//      suite (module.js routeBusy écrit [data-rbusy]).
//   B, le complément : la ligne de durée (« Calculé en x s — dont … », la ligne rtime de plan_lines.js, dans sa boîte
//      [data-lines-box="rtime"]) dès qu'elle est connue, vide sinon ; pendant, « Ci-dessous, le résultat calculé à 23:27Z (00:27). ».
//   C, « Fermer les propositions », toujours à sa place ; pendant, estompé et inerte.
//
// Pendant la demande, le résultat précédent RESTE à sa place sous la tête, estompé et inerte ; sans résultat précédent, « Calcul en
// cours… » seul. Le nouveau résultat le remplace sur place quand sa tête arrive (routeAltsDraw) ; un échec ou un refus le retire et dit
// sa cause à sa place. La borne (l'ergonome) : un résultat estompé ne doit JAMAIS pouvoir être pris pour celui de la demande en cours —
// il est enveloppé dans [data-rprev] : estompé et grisé (FADE : opacité 0,4, gris ; l'ergonome, 19 déc. : « 0,4 suffit »), `inert`
// (aucun geste, aucun focus), `aria-hidden`.
//
// Les places tenues jusqu'au prochain geste du pilote (un clic ou une touche, où un déplacement est permis ; au clic, pas à l'appui :
// ce qui est sous le doigt ne bouge pas avant que le geste soit pris) : la hauteur de la carte Route (ce qui la suit ne remonte pas
// quand la réponse est plus courte), celle de la tête et celle de la boîte du résultat (la liste nouvelle tombe à la place de
// l'ancienne) ; au premier calcul, la place des variantes, dessinée dès la tête avec « Variantes en recherche… » dedans.
//
//   headHtml(A, at, tt, W) → la tête en trois rangées (module.js routeAltsDraw) : A le résultat (stale, cache), `at` son heure
//   (« 23:27Z (00:27) »), W les textes de l'écran (rAge, rStale, rCache, rRecompute, rClose, rBusyS) ; cachés dans A et B, les
//   contenus de l'autre état (« Calcul en cours… 88 s », la phrase « Ci-dessous », la plus longue ligne de durée).
//   waitDraw(box, busy) → la boîte [data-routealts] au toucher : `busy` (le html de la ligne d'attente d'aujourd'hui, la ligne
//   transocéanique comprise) ; la tête passe à l'état « pendant », le résultat est estompé, la carte tenue.
//   held(box) → après chaque dessin de la boîte (routeAltsDraw) : les places tenues, et la place des variantes en recherche.

import * as TL from '../../frame/lib/typed_lines.js';
import * as RTM from './route_timing.js'; // les phrases de la ligne de durée (la plus longue donne la hauteur de la rangée B)

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);

export const TX = {
  // la phrase de la rangée B pendant un calcul ; le mot de l'état est celui de l'écran (rBusy : « Calcul en cours… », « Computing… »)
  below: ['Ci-dessous, le résultat calculé à {t}.', 'Below, the result calculated at {t}.', 'Darunter das um {t} berechnete Ergebnis.',
    'Debajo, el resultado calculado a las {t}.'
  ]
};

/** L'estompage d'un résultat précédent (et des liens de la ligne de tête). */
const FADE = {
  opacity: '.4',
  filter: 'grayscale(1)'
};
/** Ce qui, dans la boîte, est un RÉSULTAT de route (et pas une ligne d'attente, un refus ou une demande impossible). */
const RESULT = '[data-altlist], [data-rtaken], [data-rcheck]';
/** Le nombre d'itinéraires d'une réponse avec ses variantes (la tête et deux variantes, module.js altsMore). */
const ROUTES = 3;
/** La part d'une variante au-delà de la hauteur de la tête : sa rangée de mentions (« la plus rapide », « la plus économe »), un quart. */
const MARKS = 1.25;

/** La plus longue ligne de durée possible (`texts` : ses phrases, aux chiffres les plus larges ; `label` : « Copier le diagnostic »), dessinée
 *  comme la vraie (une ligne typée « fait » avec son geste, sans data-do) : la hauteur de la rangée B après un calcul lent. */
export const timeHtml = (texts, label) => TL.typedLines([{
  kind: 'fact',
  text: texts.reduce((a, b) => b.length > a.length ? b : a, ''),
  gesture: {
    label,
    act: 'none'
  }
}]);

/** Un contenu de l'autre état, caché dans la même case de grille que le contenu montré : il donne sa hauteur à la rangée. */
const ghost = (h, k) => `<div data-rghost="${k}" style="grid-area:1/1;visibility:hidden" aria-hidden="true" inert>${h}</div>`;

// can: the route engine of the launcher answers here (RE.available) — without it, « Recalculer » would do nothing: not drawn, the sentence stays (a button that
// does nothing is refused, wherever it is: the ergonomist, 21 Dec 2026, a paired device)
export function headHtml(A, at, tt, W, can = true) {
  const btn = (act, w) => `<button type="button" class="fu-linkbtn" data-do="${act}">${esc(tt(w))}</button>`,
    // the one cause that played (A.staleWhy, staleCause), the base when it is not said (a result marked stale elsewhere)
    state = `<span>${esc(tt(A.stale ? W.rStale[A.staleWhy] || W.rStale.base : A.cache?.hit ? W.rCache : W.rAge, { t: at }))}</span>${A.stale && can && A.staleWhy !== 'unpublished' ? btn('rcompute', W.rRecompute) : ''}`,
    time = timeHtml([RTM.TX.rTimeLauncher, RTM.TX.rTimeDraw, RTM.TX.rTimeMap, RTM.TX.rTimeCheck].map(r => tt(r, {
      t: '88,8',
      p: '88,8'
    })), tt(RTM.TX.rTimeCopy));
  return `<div class="fu-rage ${A.stale ? 'f-warn' : 'f-muted'}" data-rage${A.stale ? ' data-stale' : ''}${A.cache?.hit ? ' data-cache' : ''}>` +
    `<div data-rrow="a" style="display:grid"><p class="f-row" data-rstate style="grid-area:1/1;margin:0">${state}</p>${ghost(`<p class="f-row" style="margin:0">${esc(tt(W.rBusyS, { s: 88 }))}</p>`, 'busy')}</div>` +
    `<div data-rrow="b" style="display:grid"><div data-lines-box="rtime" style="grid-area:1/1"></div>${ghost(TL.typedLines([{ kind: 'fact', text: tt(TX.below, { t: at }) }]), 'below')}${ghost(time, 'time')}</div>` +
    `<p class="f-row" data-rrow="c" style="margin:0">${btn('rclose', W.rClose)}</p></div>`;
}

// les places tenues jusqu'au prochain geste : { card, prev (un résultat était montré au toucher), cardH, headH } (marquées data-rheld)
let hold = null;

function release() {
  if (!hold) return;
  hold.card.style.minHeight = '';
  hold.card.querySelectorAll('[data-rheld]').forEach(e => (e.style.minHeight = e.style.alignContent = e.style.alignItems = '', e
    .removeAttribute('data-rheld')));
  hold = null;
}

/** Une hauteur tenue sur `e` (min-height), marquée pour être rendue au geste ; `top` : son contenu en haut. */
function keep(e, h, top = false) {
  if (!e || !(h > 0)) return;
  // la ligne de tête (une rangée flex) tenue plus haute que son texte : la place vide sous elle, jamais au-dessus
  if (top) e.style.alignContent = e.style.alignItems = 'flex-start';
  e.style.minHeight = `${h}px`; // la hauteur exacte : un arrondi déplacerait d'un pixel
  e.setAttribute('data-rheld', '');
}

export function waitDraw(box, busy) {
  if (!box) return;
  const kids = [...box.children],
    result = box.querySelector(RESULT),
    head = result ? kids.find(e => e.matches('[data-rage]') && e.querySelector(':scope > [data-rrow="a"]')) : null;
  if (!result) {
    box.innerHTML = busy;
    return holdCard(box, false);
  }
  const tmp = document.createElement('div');
  tmp.innerHTML = busy;
  const line = tmp.querySelector('[data-rbusy]'),
    wrap = document.createElement('div');
  Object.assign(wrap.style, FADE);
  wrap.setAttribute('data-rprev', '');
  wrap.setAttribute('aria-hidden', 'true');
  wrap.inert = true;
  if (head && line) {
    // la tête passe à l'état « pendant », rangée par rangée, dans les mêmes cases : A dit le calcul (le compte des secondes à la suite),
    // B montre sa phrase cachée (« Ci-dessous, le résultat calculé à … ») et cache la ligne de durée, C estompe et rend inerte « Fermer »
    const busySpan = document.createElement('span');
    busySpan.setAttribute('data-rbusy', '');
    busySpan.textContent = line.textContent;
    head.querySelector('[data-rstate]').replaceChildren(busySpan);
    const show = (e, on) => e && (e.style.visibility = on ? 'visible' : 'hidden', on ? e.removeAttribute('aria-hidden') : e.setAttribute(
      'aria-hidden', 'true'));
    show(head.querySelector('[data-rrow="b"] > [data-lines-box]'), false);
    show(head.querySelector('[data-rghost="below"]'), true);
    head.className = 'fu-rage f-muted';
    head.removeAttribute('data-stale');
    head.setAttribute('data-rwait', '');
    head.querySelectorAll('[data-rrow="c"] button').forEach(b => (Object.assign(b.style, FADE), b.inert = true, b.setAttribute(
      'aria-hidden', 'true')));
    wrap.append(...kids.filter(e => e !== head));
    box.replaceChildren(head, ...[...tmp.children].filter(e => e !== line), wrap);
  } else {
    wrap.append(...kids);
    box.replaceChildren(...tmp.children, wrap);
  }
  holdCard(box, true);
}

/** Au toucher, la ligne d'attente posée : la carte Route et la ligne de tête gardent leur hauteur jusqu'au prochain geste. */
function holdCard(box, prev) {
  release();
  const card = box.closest('[data-block="route"]'),
    head = box.querySelector(':scope > [data-rwait]');
  if (!card) return;
  hold = {
    card,
    prev,
    cardH: card.getBoundingClientRect().height,
    headH: head ? head.getBoundingClientRect().height : 0
  };
  keep(card, hold.cardH);
  keep(box, box.getBoundingClientRect()
    .height); // la réponse tombe dans la place de l'ancienne : ce qui suit la boîte dans la carte ne remonte pas
  // le geste suivant rend les places (un déplacement est permis sous un geste) ; capturé avant tout autre écouteur
  for (const k of ['click', 'keydown']) document.addEventListener(k, release, {
    capture: true,
    once: true
  });
}

export function held(box) {
  if (!box) return;
  if (hold && hold.card.contains(box)) keep(box.querySelector(':scope > [data-rage]'), hold.headH, true);
  // la place des variantes, dès la tête : celle des itinéraires qui manquent, chacun à la hauteur de la tête et d'une rangée de mentions
  // (« la plus rapide », posées quand les routes se comparent) avec l'écart ; puis la boîte garde sa hauteur : une variante plus courte
  // laisse sa place vide jusqu'au geste, rien ne remonte
  const more = box.querySelector('[data-rmore="busy"]'),
    rows = [...box.querySelectorAll('[data-altlist]:not([data-proposals]) > [data-alt]')];
  // sur une retouche, la boîte garde déjà la hauteur du résultat précédent (les mêmes routes, le plus souvent) : pas d'estimation qui la dépasserait
  if (more && rows.length && rows.length < ROUTES && !(hold?.prev && hold.card.contains(box))) {
    const a = rows[0].getBoundingClientRect(),
      gap = rows[1] ? rows[1].getBoundingClientRect().top - a.bottom : parseFloat(getComputedStyle(rows[0].parentElement).rowGap) || 0;
    keep(more, (ROUTES - rows.length) * (a.height * MARKS + gap));
    keep(box, box.getBoundingClientRect().height);
  }
}
