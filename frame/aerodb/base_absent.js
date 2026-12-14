// V3 aerodb — « base absente » (les bêta-testeurs, l'ergonome, 14 déc. 2026) : UNE phrase et UN geste, les mêmes pour Données, Carburant et la Carte. Lu par AeroDB.baseAbsent().
(() => {
  'use strict';
  if (window.AeroDBBaseAbsent) return;
  const TEXT = {
    // au poste avec son lanceur : la base s'y construit
    here: ['Aucune base aéronautique sur ce poste.', 'No aeronautical base on this computer.',
      'Keine Luftfahrtbasis auf diesem Rechner.',
      'Ninguna base aeronáutica en este equipo.'
    ],
    // ailleurs (site, appli, appareil appairé) : dite sans geste
    elsewhere: ['Aucune base aéronautique : elle se construit sur un poste avec le lanceur.',
      'No aeronautical base: it is built on a computer with the launcher.',
      'Keine Luftfahrtbasis: Sie wird auf einem Rechner mit Starter erstellt.',
      'Ninguna base aeronáutica: se construye en un equipo con el lanzador.'
    ]
  };
  const BUILD = ['Construire une base', 'Build a base', 'Eine Basis aufbauen', 'Construir una base'];
  // le geste : Données (application Maintenance, dont le niveau plancher l'ouvre quel que soit celui de l'appareil), le choix du pays montré
  const HREF = '?app=maintenance#data?base=build';

  /** null quand une zone est publiée (les tracks NAT, que l'appli lit d'elle-même, ne comptent pas) ou quand la publication n'a pas pu être lue (rien n'est affirmé) ;
   *  sinon { text: [fr, en, de, es], action: { label: [fr, en, de, es], href } | null } — action seulement sur un poste avec son lanceur. */
  window.AeroDBBaseAbsent = async (api, launcher) => {
    const pub = await api.publication().catch(() => null);
    if (!pub || Object.keys(pub.base || {}).some(z => z !== 'nat')) return null;
    const info = launcher?.info?.(),
      here = !!info && !info.lan;
    return {
      text: here ? TEXT.here : TEXT.elsewhere,
      action: here ? {
        label: BUILD,
        href: HREF
      } : null
    };
  };
})();
