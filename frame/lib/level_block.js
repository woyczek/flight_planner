/* Le bloc « Niveau » (alpha 7, l'ergonome, 21 déc. 2026) : UN bloc, deux endroits — la carte Affichage des Réglages et la carte « Régler la suite à ma main » du tutoriel du premier démarrage.
 *
 * Un seul contrôle pour un choix : trois lignes, celle du niveau choisi OUVERTE avec sa phrase, les deux autres repliées avec la leur (on peut les déplier pour les lire sans choisir). Le
 * choix est la case ronde de la ligne (`input[data-level]`) ; le fichier qui pose le bloc écrit le niveau (device/level.json) : ici, rien n'est écrit.
 *
 * Les noms et les phrases des trois niveaux vivent ICI, une seule fois (Réglages et tutoriel les lisent). Script classique : window.FrameLevelBlock. */
(() => {
  'use strict';

  /** [[nom, phrase], …] pour Découverte, Courant, Complet : chacun une rangée de quatre textes [fr, en, de, es]. */
  const LEVELS = [
    [
      ['Découverte', 'Discovery', 'Einstieg', 'Descubrimiento'],
      ['L’essentiel, pour commencer.', 'The essentials, to get started.', 'Das Wesentliche, für den Anfang.',
        'Lo esencial, para empezar.'
      ]
    ],
    [
      ['Courant', 'Everyday', 'Alltag', 'Habitual'],
      ['L’usage de tous les jours.', 'Day-to-day use.', 'Der tägliche Gebrauch.', 'El uso de todos los días.']
    ],
    [
      ['Complet', 'Full', 'Vollständig', 'Completo'],
      ['Tout, outils avancés compris.', 'Everything, advanced tools included.', 'Alles, einschließlich der erweiterten Werkzeuge.',
        'Todo, herramientas avanzadas incluidas.'
      ]
    ]
  ];

  /** Le HTML du bloc : t (la traduction), esc (l'échappement), title (le titre du groupe, une rangée de textes), lvl (le niveau choisi, 1 à 3), shows(n) (le menu de ce niveau, pour l'infobulle
   *  de la phrase du niveau choisi). */
  function html(t, esc, title, lvl, shows) {
    const rows = LEVELS.map(([name, says], k) => {
      const on = lvl === k + 1;

      return window.SogFrame.fold.fold({ // le pli du cadre (frame/lib/fold.js)
        cls: 'f-level',
        open: on,
        head: `<label class="f-level-pick"><input type="radio" name="sogLevel" data-level="${k + 1}"${on ? ' checked' : ''}><span>${esc(t(name))}</span></label>`,
        body: `<p class="f-muted"${on ? ` data-level-says title="${esc(shows(k + 1))}"` : ''}>${esc(t(says))}</p>`
      });
    }).join('');

    return `<h3>${esc(t(title))}</h3><div class="f-levels" role="radiogroup" aria-label="${esc(t(title))}">${rows}</div>`;
  }

  /** Le pli suit le choix : la ligne cochée s'ouvre, les autres se replient (le niveau lui-même est écrit par le fichier qui pose le bloc). */
  function wire(root) {
    root.querySelectorAll('input[data-level]').forEach(i => i.addEventListener('change', () => {
      for (const d of root.querySelectorAll('.f-level')) {
        const on = d.querySelector('input[data-level]').checked;

        if (d.open !== on) d.open = on;
      }
    }));
  }

  window.FrameLevelBlock = Object.freeze({
    LEVELS,
    html,
    wire
  });
})();
