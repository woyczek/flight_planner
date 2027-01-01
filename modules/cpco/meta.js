// Meta du module cpco, « Coordination » de l'application Compagnie (SOG-0826, lots L1, L2 et L5) : ce que le cadre lit SANS ouvrir le module —
// niveau, titre, fichiers, droits de lecture et d'écriture, titre lisible d'un document en attente. Des littéraux et des fonctions
// PURES : aucun import, aucun accès à window, document, au stockage ni au réseau. module.js l'importe et la ré-exporte (SOG-0728).

export const meta = {
  id: 'cpco',
  apps: ['company'],
  level: 2, // niveau Courant, celui de l'application Compagnie
  title: ['Coordination', 'Coordination', 'Koordination', 'Coordinación'],
  // fichiers que ce module importe, relatifs à module.js, toute la chaîne (I26) : gardés hors ligne dès la première visite
  files: ['meta.js', 'dispos.js', 'dispos_view.js', 'gesture.js', 'free.js', 'week.js', 'week_view.js', 'journal.js', 'journal_view.js',
    'register.js', 'week_read.js', 'together.js', 'together_view.js',
    'todo.js', 'todo_view.js',
    '../missions/assigned.js',
    '../../frame/lib/untrusted.js', '../../frame/lib/mission.js', '../../frame/lib/adnames.js', '../../frame/lib/mission_events.js',
    '../../frame/lib/geo.js', '../../frame/lib/time.js', '../../frame/lib/esc.js', '../../frame/lib/dom.js',
    '../../frame/lib/js-yaml.min.js'
  ],
  // les déclarations de chaque pilote (un fichier par pilote et par semaine), les catégories de la compagnie (lues, jamais écrites) et
  // l'index des affectations de Missions (la « Semaine », lot L2, « À affecter », E4, et le « Journal », lot L5 : LECTURE SEULE, écrit par
  // Missions, « Affecter… »), et son registre des missions (lecture seule aussi)
  reads: ['disponibilites/', 'device/availability/', 'config/disponibilites.json', 'missions/affectations.json',
    'missions/mission_registry.yaml'
  ],
  // un fichier par pilote et par semaine, un seul écrivain (son pilote) : la fusion fiche à fiche n'a rien à faire de plus
  writes: [{
    prefix: 'disponibilites/',
    merge: 'record'
  }, {
    // le motif de MES indisponibilités : cet appareil seulement, jamais synchronisé, hors de la sauvegarde (dispos.js splitReasons) ;
    // together.json : le seuil de « Libres ensemble » choisi sur cet appareil (week_view.js)
    prefix: 'device/availability/',
    policy: 'cache'
  }],
  // titre lisible d'un document en attente de synchronisation (la carte Synchronisation des Réglages) : [fr, en, de, es], ou null ; pur
  titleOf: path => {
    const m = /^disponibilites\/([A-Z]{3})\/(\d{4}-W\d{2})\.json$/.exec(String(path || ''));
    if (!m) return null;
    return [`Disponibilités ${m[1]}, semaine ${m[2]}`, `Availability ${m[1]}, week ${m[2]}`, `Verfügbarkeit ${m[1]}, Woche ${m[2]}`,
      `Disponibilidad ${m[1]}, semana ${m[2]}`
    ];
  }
};
