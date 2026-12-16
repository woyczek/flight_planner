/* La couleur d'un état de synchronisation : UNE table, lue par la pastille de l'en-tête (#fSync, sur un écran) et par le point du ⚙ (sur un téléphone, où la pastille n'est pas dans l'en-tête) ;
 * jamais deux listes à tenir d'accord. Décision de l'ergonome du 16 déc. 2026 : rouge pour une erreur et des conflits, orange pour une écriture en attente et un lanceur ou un réseau absent, neutre pour
 * « sur cet appareil » (aucun dépôt : rien n'est en défaut), vert pour à jour. Les mots sont ceux du design (frame/design/primitives.css : data-kind ok | warn | err | accent, absent = neutre) : la
 * couleur vient des jetons du design, jamais d'une valeur écrite ici. Script classique : window.FrameSyncKind. */
(() => {
  'use strict';
  const KIND = Object.freeze({
    ok: 'ok',
    syncing: 'accent',
    work: 'accent',
    pending: 'warn',
    offline: 'warn',
    workfail: 'warn',
    conflicts: 'err',
    error: 'err',
    local: ''
  });
  /** Pose `kind` sur l'élément (data-kind ; vide : l'attribut est retiré) ; n'écrit que si cela change. */
  function set(el, kind) {
    if (el && (el.dataset.kind || '') !== (kind || '')) kind ? el.dataset.kind = kind : delete el.dataset.kind;
  }
  /** La pastille de synchronisation : le point d'un état (#fSync). */
  const dot = (btn, state) => set(btn.querySelector('.f-dot'), KIND[state]);
  /** Le point du ⚙ (téléphone) : rouge pour ce que la table dit « err » (une erreur, des conflits) ; sinon il reste orange (data-attn) ou absent. */
  const gear = (btn, state) => set(btn, KIND[state] === 'err' ? 'err' : '');
  window.FrameSyncKind = Object.freeze({
    KIND,
    set,
    dot,
    gear
  });
})();
