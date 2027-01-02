// Meta du module flightlog (SOG-0728) : ce que le cadre lit SANS ouvrir le module — niveau, vue fixe, titre, fichiers, droits de lecture et
// d'écriture, lanceur, hôtes. Des littéraux et des fonctions PURES : aucun import, aucun accès à window, document, au stockage ni au
// réseau. module.js l'importe et la ré-exporte (frame/DECISIONS.md, SOG-0728).

export const meta = {
  id: 'flightlog',
  title: ['Mes vols', 'My flights', 'Meine Flüge', 'Mis vuelos'], // en-tête du téléphone (règle 16)
  apps: ['pilot'],
  level: 1,
  // airline/ : la flotte, les défauts et les fiches de la compagnie courante, en lecture seule (l'état des aéronefs, SOG-0988)
  reads: ['cr/', 'pilot/', 'airline/', 'cache/flightlog/', 'cache/report/'],
  writes: [{
    prefix: 'pilot/handoff.json',
    policy: 'cache'
  }, {
    prefix: 'cache/flightlog/',
    policy: 'cache'
  }],
  files: ['meta.js', 'model.js', '../../frame/lib/last_flight.js', '../../frame/lib/js-yaml.min.js', '../../frame/lib/dom.js',
    '../../frame/lib/esc.js', // SOG-0927 : l'échappement HTML du cadre (I26)
    '../../frame/lib/time.js', '../../frame/lib/mission_categories.js', '../../frame/lib/airline.js',
    '../../frame/lib/geo.js', // SOG-0468 (2) : importé par last_flight.js (gcNm ; cas I26)
    '../../frame/lib/fold.js', // le pli du bloc « Activité » (I66)
    'debrief.js', '../stats/landings.js', '../stats/fuel_text.js', '../../frame/lib/csv.js',
    '../stats/activity.js', // SOG-1023 : le calcul du bloc « Activité » (BUGS ; I26)
    '../../frame/lib/fuel_units.js', // SOG-0894 L2 : le débriefing d'un vol
    '../../frame/lib/plural.js', // l'accord de « et {n} autre(s) » de la ligne des types (I26)
    // SOG-0988 : les comptes rendus du dépôt (une lecture), l'état des aéronefs (calcul et vue d'aircraft), sa carte (socle de la Carte)
    'reports.js', '../aircraft/fleet_state.js', '../aircraft/fleet_history.js', '../aircraft/fleet_costs.js',
    '../aircraft/costs_view.js',
    '../aircraft/fleet_state_view.js',
    '../aircraft/fleet_state_read.js',
    '../aircraft/registry_read.js',
    '../../frame/lib/icons.js', '../../frame/lib/theme.js',
    '../maps/lib/map_base.js?v=0', '../maps/render.js?v=0',
    // SOG-0993 : les trajets des vols mesurés sur la carte du bloc (vue, calcul, journaux, profil de la Carte)
    'tracks_view.js', '../stats/tracks.js', '../stats/phases.js', '../stats/journals.js', '../maps/lib/profile_embed.js',
    '../maps/lib/aero_symbols.js?v=0', '../maps/lib/vertical_profile.js?v=0', '../maps/profile.js?v=0',
    '../../frame/lib/vertical_path.js', '../../frame/lib/vlimit.js'
  ],
  lazy: ['../maps/lib/maplibre-gl.js?v=0', '../maps/lib/maplibre-gl.css?v=0'],
  // tuiles du fond de la carte de l'état des aéronefs, appelées par MapLibre lui-même quand la carte est à l'écran (hôte déjà dans la CSP)
  net: ['tiles.openfreemap.org'],
  // SOG-0894 L2 : les fichiers d'atterrissages du dossier du poste (travail stats/landings d'AeroDB)
  launcher: {
    routes: ['regen/job'],
    read: []
  }
};
