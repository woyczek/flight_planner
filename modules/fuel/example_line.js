// V3 fuel — la ligne du vol d'exemple (« Voir la démo » du premier démarrage, frame/lib/demo_flight.js ; K2794) : sous la barre des étapes,
// aux cinq étapes, en encre ordinaire, tant que le vol courant porte `example: true` ; puis le lien « Revoir le tutoriel », qui rouvre le
// tutoriel du cadre (window.SogFrame.tutorial, une promesse : son refus est tu). Sans SogFrame.tutorial, la phrase reste seule. « Nouveau
// vol » ou un vol réel (example false) l'efface. Le mot « exemple » n'est écrit nulle part ailleurs dans la barre.
//
// API (appelée par module.js) :
//   paint(box, flight, tt, esc) : la ligne dans `box` ([data-exline]) ; cachée hors d'un vol d'exemple. Aucune écriture de données.

export const TX = {
  line: ['Vol d’exemple : il reste sur cet appareil.', 'Example flight: it stays on this device.',
    'Beispielflug: Er bleibt auf diesem Gerät.',
    'Vuelo de ejemplo: se queda en este dispositivo.'
  ],
  // les mots de l'aide, mot pour mot : frame/help/help.js, T.review
  review: ['Revoir le tutoriel', 'Watch the tutorial again', 'Das Tutorial erneut ansehen', 'Volver a ver el tutorial']
};

/** La ligne du vol d'exemple (voir l'en-tête). */
export function paint(box, flight, tt, esc) {
  if (!box) return;
  const on = flight?.example === true;
  box.hidden = !on;
  if (!on) return void(box.textContent = '', box.dataset.k = '');
  const open = typeof window.SogFrame?.tutorial === 'function',
    html = `${esc(tt(TX.line))}${open ? ` <a href="#" data-tutorial>${esc(tt(TX.review))}</a>` : ''}`;
  if (box.dataset.k === html) return; // déjà dessinée : le lien garde son geste
  box.dataset.k = html;
  box.innerHTML = html;
  const a = box.querySelector('[data-tutorial]');
  if (a) a.onclick = e => {
    e.preventDefault();
    Promise.resolve().then(() => window.SogFrame?.tutorial?.()).catch(() => {}); // un refus du cadre est tu
  };
}
