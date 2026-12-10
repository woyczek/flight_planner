// V3 frame/lib (propriétaire : frame) — l'attente d'une page qui n'est pas gardée (SOG-0887, l'ergonome) : entre le clic sur un onglet et le premier dessin du module (import, lectures),
// la vue ne reste jamais vide. Le TITRE de la page est posé tout de suite ; la ligne « Chargement… » ne vient que si la vue est encore sans module après DELAY ms (un montage rapide
// ne la montre jamais, donc pas de clignotement). Le tout s'ôte dès qu'un autre nœud arrive dans la vue (le module, une erreur de chargement, une page gardée reprise) : l'observateur
// ne réagit qu'à cette arrivée, il n'écrit rien d'autre. Code sans stockage ; script classique (window.FramePageWait), chargé avant app.js.
//
// API : reset(view, label, t) → vide la vue (view.replaceChildren()) et, si label (le titre de la page, ses quatre langues) est donné, pose l'attente ; t : la traduction du cadre
//   (rangée de quatre textes → texte de la langue) ; LINE : la ligne « Chargement… » dans les quatre langues ; DELAY : son délai.
(function() {
  'use strict';
  const LINE = ['Chargement…', 'Loading…', 'Wird geladen…', 'Cargando…'],
    DELAY = 300;
  let node = null,
    timer = 0,
    watch = null;

  function drop() {
    clearTimeout(timer);
    watch?.disconnect();
    watch = null;
    node?.remove();
    node = null;
  }

  function reset(view, label, t) {
    drop();
    view.replaceChildren();
    if (!label) return;
    const mine = node = document.createElement('div');
    mine.className = 'f-wait';
    mine.dataset.wait = '';
    const h = document.createElement('h1');
    // une page titrée par l'en-tête du téléphone (html.f-titled) garde son titre pour les lecteurs d'écran seulement
    h.className = document.documentElement.classList.contains('f-titled') ? 'f-sr' : '';
    h.textContent = t(label);
    mine.append(h);
    view.append(mine);
    timer = setTimeout(() => {
      if (node !== mine) return;
      const p = document.createElement('p');
      p.className = 'f-muted';
      p.dataset.waitLine = '';
      p.setAttribute('role', 'status');
      p.textContent = t(LINE);
      mine.append(p);
    }, DELAY);
    watch = new MutationObserver(() => {
      if ([...view.children].some(c => c !== mine)) drop();
    });
    watch.observe(view, {
      childList: true
    });
  }
  window.FramePageWait = {
    reset,
    LINE,
    DELAY
  };
})();
