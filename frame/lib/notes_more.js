// V3 frame/lib (propriétaire : frame) — la pile de notes flottantes ne s'allonge jamais sans fin (SOG-0886, l'ergonome) : un écran montre TROIS notes au plus, les autres attendent leur tour et sont dites
// en une pastille « +n » au bout de la pile ; un téléphone en montre une seule, sans pastille (SOG-0131). Code sans stockage ; script classique (window.FrameNotesMore), chargé avant app.js.
//
// API : cap() → combien de notes sont visibles à la fois (une sur un téléphone, VISIBLE sur un écran) ; paint(box, n, t) → pose, met à jour ou ôte la pastille « +n » dans `box` (la pile #fNotes) : n notes en attente,
//   jamais sur un téléphone ; n'écrit que si le texte change ; tap(n, o, drop) → rend `n` : avec o.tap (SOG-0381, une fonction sans argument) le TEXTE de la note devient un vrai bouton (son nom est le texte, le clavier l'atteint),
//   dont le toucher ferme la note (`drop`) puis appelle o.tap ; sans o.tap, la note reste telle quelle.
(function() {
  'use strict';
  const VISIBLE = 3,
    T = {
      more: ['{n} autres notifications en attente', '{n} more notifications waiting', '{n} weitere Meldungen warten',
        '{n} notificaciones más en espera'
      ]
    };

  const land = () => document.documentElement.classList.contains('f-land'),
    portrait = () => matchMedia('(max-width: 760px)').matches && !land(), // un téléphone debout : une note, jamais de pastille (SOG-0131)
    cap = () => portrait() || land() ? 1 :
    VISIBLE; // un téléphone en paysage : une note aussi, mais la pastille « +n » reste à côté d'elle

  function paint(box, n, t) {
    let chip = box.querySelector('[data-more]');
    if (portrait() || n < 1) return void chip?.remove();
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

  function tap(n, o, drop) {
    const s = typeof o?.tap === 'function' && n.querySelector('span');
    if (!s) return n;
    const b = document.createElement('button');
    b.type = 'button';
    b.dataset.tap = '';
    b.textContent = s.textContent;
    b.onclick = () => {
      drop();
      o.tap();
    };
    s.replaceWith(b);
    return n;
  }
  window.FrameNotesMore = Object.freeze({
    paint,
    tap,
    cap
  });
})();
