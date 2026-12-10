// V3 frame/lib (propriétaire : frame) — la pile de notes flottantes ne s'allonge jamais sans fin (SOG-0886, l'ergonome) : un écran montre TROIS notes au plus, les autres attendent leur tour et sont dites
// en une pastille « +n » au bout de la pile ; un téléphone en montre une seule, sans pastille (SOG-0131). Code sans stockage ; script classique (window.FrameNotesMore), chargé avant app.js.
//
// API : cap() → combien de notes sont visibles à la fois (une sur un téléphone, VISIBLE sur un écran) ; paint(box, n, t) → pose, met à jour ou ôte la pastille « +n » dans `box` (la pile #fNotes) : n notes en attente,
//   jamais sur un téléphone ; n'écrit que si le texte change.
(function() {
  'use strict';
  const VISIBLE = 3,
    T = {
      more: ['{n} autres notifications en attente', '{n} more notifications waiting', '{n} weitere Meldungen warten',
        '{n} notificaciones más en espera'
      ]
    };

  const cap = () => matchMedia('(max-width: 760px)').matches ? 1 : VISIBLE;

  function paint(box, n, t) {
    let chip = box.querySelector('[data-more]');
    if (cap() < 2 || n < 1) return void chip?.remove();
    if (!chip) {
      chip = document.createElement('div');
      chip.className = 'f-notes-more';
      chip.dataset.more = '';
      chip.setAttribute('role', 'status');
      box.append(chip);
    }
    const label = t(T.more).replace('{n}', n);
    if (chip.dataset.n !== String(n)) {
      chip.dataset.n = n;
      chip.textContent = `+${n}`;
    }
    if (chip.title !== label) {
      chip.title = label;
      chip.setAttribute('aria-label', label);
    }
  }
  window.FrameNotesMore = Object.freeze({
    paint,
    cap
  });
})();
