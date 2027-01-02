// Meta du module cpco, « Coordination » de l'application Compagnie (SOG-0826, lots L1, L2 et L5) : ce que le cadre lit SANS ouvrir le module —
// niveau, titre, fichiers, droits de lecture et d'écriture, titre lisible d'un document en attente. Des littéraux et des fonctions
// PURES : aucun import, aucun accès à window, document, au stockage ni au réseau. module.js l'importe et la ré-exporte (SOG-0728).

export const meta = {
  id: 'cpco',
  apps: ['company'],
  level: 2, // niveau Courant, celui de l'application Compagnie
  title: ['Coordination', 'Coordination', 'Koordination', 'Coordinación'],
  // fichiers que ce module importe, relatifs à module.js, toute la chaîne (I26) : gardés hors ligne dès la première visite
  files: ['meta.js', 'dispos.js', 'dispos_view.js', 'strip.js', 'strip_view.js', 'gesture.js', 'free.js', 'week.js', 'week_view.js',
    'journal.js', 'journal_view.js',
    'register.js', 'week_read.js', 'together.js', 'together_view.js', 'possible.js', 'possible_read.js', 'possible_view.js',
    'todo.js', 'todo_view.js', 'drafts.js', 'drafts_view.js', 'day.js', 'day_view.js', 'move.js', 'move_view.js',
    // SOG-1025 : la flotte, les comptes rendus tenus, les aéronefs d'une mission, par les lecteurs de Flotte et de Missions et ce qu'ils importent
    '../missions/assign_fleet.js', '../missions/follow.js', '../aircraft/fleet_state.js', '../aircraft/fleet_state_read.js',
    '../aircraft/registry_read.js', '../aircraft/fleet_history.js', '../aircraft/fleet_costs.js', '../fuel/aircraft_state.js',
    '../report/vocab.js', '../flightlog/model.js', '../flightlog/reports.js', '../flightlog/debrief.js', '../stats/landings.js',
    '../../frame/lib/airline.js', '../../frame/lib/csv.js', '../../frame/lib/fold.js', '../../frame/lib/fuel_units.js',
    '../../frame/lib/mission_themes.js',
    // SOG-1016 : les affectations en brouillon s'écrivent par Missions (assign_drafts.js et ce qu'il importe)
    '../missions/assigned.js', '../missions/assigned_view.js', '../missions/pilot_state.js', '../missions/assign.js',
    '../missions/assign_drafts.js', '../missions/sure_read.js', '../missions/drawers.js', '../../frame/lib/crossing.js',
    '../../frame/lib/precision.js',
    '../../frame/lib/untrusted.js', '../../frame/lib/mission.js', '../../frame/lib/adnames.js', '../../frame/lib/mission_events.js',
    '../../frame/lib/geo.js', '../../frame/lib/time.js', '../../frame/lib/esc.js', '../../frame/lib/dom.js',
    '../../frame/lib/clipboard.js',
    '../../frame/lib/js-yaml.min.js'
  ],
  // les déclarations de chaque pilote (un fichier par pilote et par semaine), les catégories de la compagnie (lues, jamais écrites) et
  // le dossier des missions : l'index des affectations, le registre, et chaque mission relue avant d'enregistrer ses brouillons (SOG-1016)
  // SOG-1025 : la flotte et les comptes rendus, tels que cet appareil les tient (possible_read.js)
  reads: ['disponibilites/', 'device/availability/', 'config/disponibilites.json', 'missions/',
    'device/missions/', 'airline/', 'cr/'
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
  }, {
    // « Enregistrer » les brouillons (SOG-1016) : la même règle de fusion, ligne par ligne, que le module Missions
    prefix: 'missions/affectations.json',
    merge: 'keyed:assignments:mission+pilot+role'
  }, {
    prefix: 'device/missions/assign_drafts.json', // les brouillons : cet appareil seulement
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
