// La carte « Route » de Carburant pendant une retouche (frame/SPEC.md § 3.14 « une page ne saute pas » ; l'ergonome, 18 et 19 déc.
// 2026, jalon alpha 7) : un recalcul ne vide plus la carte, et rien de ce qui est montré ne bouge sans un geste du pilote.
//
// Pendant la demande, le résultat précédent RESTE à sa place, estompé et inerte ; la ligne « Calculé à … » devient, à SA place, la
// ligne d'attente qui dit les deux (« Calcul en cours… Ci-dessous, le résultat calculé à 23:27Z (00:27). ») — elle n'est pas estompée,
// le lien « Fermer les propositions » garde sa place, estompé avec le reste ; sans résultat précédent, « Calcul en cours… » seul. Le
// nouveau résultat le remplace sur place quand sa tête arrive (routeAltsDraw) ; un échec ou un refus le retire et dit sa cause à sa place.
//
// La borne (l'ergonome) : un résultat estompé ne doit JAMAIS pouvoir être pris pour celui de la demande en cours — il est enveloppé
// dans [data-rprev] : estompé et grisé (FADE : opacité 0,4, gris ; l'ergonome, 19 déc. : « 0,4 suffit »), `inert` (aucun geste, aucun
// focus), `aria-hidden`.
//
// Les places tenues (jusqu'au prochain geste du pilote : un clic, un toucher ou une touche, où un déplacement est permis ; au clic, pas à l'appui : ce qui est
// sous le doigt ne bouge pas avant que le geste soit pris) : la hauteur de la carte
// Route (ce qui la suit ne remonte pas quand la réponse est plus courte), la hauteur de la ligne de tête (la liste nouvelle tombe à la
// place de l'ancienne), et la place des variantes, dessinée dès la tête avec « Variantes en recherche… » dedans (leur arrivée ne
// déplace rien de ce qui est sous elles).
//
//   waitDraw(box, busy, at, tt) → la boîte [data-routealts] au toucher : `busy` (le html de la ligne d'attente d'aujourd'hui, la ligne
//   transocéanique comprise), `at` (l'heure du résultat montré, la forme de « Calculé à » : 23:27Z (00:27)) ; tient la carte.
//   held(box) → après chaque dessin de la boîte (routeAltsDraw) : les places tenues, et la place des variantes en recherche.

export const TX = {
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

let hold =
  null; // { card, prev (un résultat était montré au toucher), cardH, headH } (la boîte, tenue aussi, est marquée data-rheld) : les places tenues jusqu'au prochain geste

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

export function waitDraw(box, busy, at, tt) {
  if (!box) return;
  const kids = [...box.children],
    result = box.querySelector(RESULT),
    head = result ? kids.find(e => e.matches('[data-rage]') && e.querySelector(':scope > span')) : null;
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
  if (head && line && at) {
    // la ligne « Calculé à » devient la ligne d'attente, à sa place : son texte d'attente puis l'heure du résultat montré ; ses liens
    // (« Fermer les propositions », « Recalculer ») estompés et inertes avec le résultat
    const span = head.querySelector(':scope > span'),
      busySpan = document.createElement('span');
    busySpan.setAttribute('data-rbusy', '');
    busySpan.textContent = line.textContent;
    span.replaceChildren(busySpan, ` ${tt(TX.below, { t: at })}`);
    head.className = 'f-row fu-rage f-muted';
    head.removeAttribute('data-stale');
    head.setAttribute('data-rwait', '');
    head.querySelectorAll(':scope > button').forEach(b => (Object.assign(b.style, FADE), b.inert = true, b.setAttribute('aria-hidden',
      'true')));
    wrap.append(...kids.filter(e => e !== head));
    box.replaceChildren(head, ...[...tmp.children].filter(e => e !== line), wrap);
    // le compte des secondes (« Calcul en cours… 12 s », module.js routeBusy) s'écrit dans une place déjà faite : la ligne ne se recoupe pas
    busySpan.style.display = 'inline-block';
    busySpan.textContent = `${line.textContent} 00 s`;
    busySpan.style.minWidth = `${busySpan.getBoundingClientRect().width}px`;
    busySpan.textContent = line.textContent;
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
