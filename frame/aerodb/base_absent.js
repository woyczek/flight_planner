// V3 aerodb — « base absente » (les bêta-testeurs, l'ergonome, 14 déc. 2026) : UNE phrase et UN geste, les mêmes pour Données, Carburant et la Carte. Lu par AeroDB.baseAbsent().
(() => {
  'use strict';
  if (window.AeroDBBaseAbsent) return;
  const HERE = document.currentScript?.src; // l'adresse de ce fichier : la notice d'installation s'en déduit, https sur Pages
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
    ],
    // en ligne (ni lanceur ni accès réglé) : pour regarder ; la base se prépare sur un ordinateur
    online: ['Version en ligne : pour regarder. Pour préparer un vol, installez la suite sur un ordinateur.',
      'Online version: for looking around. To prepare a flight, install the suite on a computer.',
      'Online-Version: zum Ansehen. Um einen Flug vorzubereiten, installieren Sie die Suite auf einem Computer.',
      'Versión en línea: para mirar. Para preparar un vuelo, instale la suite en un ordenador.'
    ]
  };
  // le geste en ligne : la notice d'installation (elle n'existe qu'en français et en anglais : de et es l'ouvrent en anglais, et le disent)
  const HOW = ['Comment installer la suite', 'How to install the suite', 'So installieren Sie die Suite (auf Englisch)',
    'Cómo instalar la suite (en inglés)'
  ];
  const NOTICE = ['fr', 'en', 'en', 'en'].map(l => HERE ? new URL(`../../docs/tutorial/installation.${l}.html`, HERE).href : `docs/tutorial/installation.${l}.html`);
  const BUILD = ['Construire une base', 'Build a base', 'Eine Basis aufbauen', 'Construir una base'];
  // le geste : Données (application Maintenance, dont le niveau plancher l'ouvre quel que soit celui de l'appareil), le choix du pays montré
  const HREF = '?app=maintenance#data?base=build';

  /** null quand une zone est publiée (les tracks NAT, que l'appli lit d'elle-même, ne comptent pas) ou quand la publication n'a pas pu être lue (rien n'est affirmé) ;
   *  sinon { text: [fr, en, de, es], action: { label: [fr, en, de, es], href, newTab? } | null } — action « Construire » seulement sur un poste avec son lanceur ;
   *  EN LIGNE (état noaccess, aucun lanceur et aucune base tenue en copie : rien ne peut être publié ici) : action « Comment installer la suite », href = [fr, en, en, en] (tt(href) comme le libellé), newTab. */
  window.AeroDBBaseAbsent = async (api, launcher) => {
    const info = launcher?.info?.();
    // « Couper l'accès » garde les bases déjà copiées : un appareil qui en tient une n'est pas « en ligne » (K1744)
    if (!info && (await api.state?.().catch(() => null))?.state === 'noaccess' && !(await api.offline?.zones?.().catch(() => null) ||
        []).some(z => z.cachedKb > 0)) return {
      text: TEXT.online,
      action: {
        label: HOW,
        href: NOTICE,
        newTab: true
      }
    };
    const pub = await api.publication().catch(() => null);
    if (!pub || Object.keys(pub.base || {}).some(z => z !== 'nat')) return null;
    const here = !!info && !info.lan;
    return {
      text: here ? TEXT.here : TEXT.elsewhere,
      action: here ? {
        label: BUILD,
        href: HREF
      } : null
    };
  };
})();
