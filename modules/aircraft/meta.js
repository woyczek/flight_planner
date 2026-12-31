// Meta du module aircraft (SOG-0728) : ce que le cadre lit SANS ouvrir le module — niveau, vue fixe, titre, fichiers, droits de lecture et
// d'écriture, lanceur, hôtes. Des littéraux et des fonctions PURES : aucun import, aucun accès à window, document, au stockage ni au
// réseau. module.js l'importe et la ré-exporte (frame/DECISIONS.md, SOG-0728).

export const meta = {
  id: 'aircraft',
  // SOG-0231 (l'utilisateur, 10 nov. : « 2 entrées » de Compagnie) : la Flotte s'ouvre aussi depuis Compagnie (#aircraft?view=fleet),
  // les Fiches restent dans Maintenance (#aircraft?view=sheets) ; les entrées sont celles du cadre (frame/app.js APPS)
  apps: ['maintenance', 'company'],
  // l'utilisateur (21 déc. 2026) : « maintenance est au niveau 2 » ; la Flotte et les Fiches montent ensemble (le cadre lit un niveau par
  // module) : la ligne « Créer F-XXXX » du champ d'aéronef ouvre la Flotte, au niveau Courant
  level: 2,
  title: ['Aéronefs', 'Aircraft', 'Luftfahrzeuge', 'Aeronaves'],
  files: ['meta.js', 'fleet.js', 'registry_read.js', 'registry_ask.js', 'sheets.js', 'sheets_texts.js', 'measure_aside.js',
    'rpm_dialog.js',
    'sheets_style.js', 'perf_prompt.js',
    '../fuel/suggest.js',
    '../../frame/lib/suggest_list.js', '../../frame/lib/ad_field.js', '../../frame/lib/aircraft_field.js', '../../frame/lib/adnames.js',
    '../../frame/lib/esc.js', // SOG-0927 : l'échappement HTML du cadre, importé par fold, icons, sortlist, reorder, suggest_list et typed_lines (I26)
    '../../frame/lib/text.js', // SOG-0490 : la base d'un appareil
    '../../frame/lib/clipboard.js',
    '../../frame/lib/dom.js', '../../frame/lib/fuel_units.js', '../stats/phases.js', '../stats/journals.js', '../../frame/lib/csv.js',
    '../../frame/lib/mission_categories.js', '../../frame/lib/airline.js',
    // SOG-0988 : l'état des aéronefs (calcul, vue, sa carte au socle de la Carte) et les comptes rendus lus comme Mes vols les lit
    'fleet_state.js', 'fleet_history.js', 'history_view.js', 'fleet_costs.js', 'costs_view.js', 'fleet_state_view.js',
    'fleet_state_read.js', '../flightlog/reports.js',
    '../flightlog/model.js',
    '../../frame/lib/js-yaml.min.js',
    '../../frame/lib/time.js', '../../frame/lib/fold.js', '../../frame/lib/icons.js', '../../frame/lib/theme.js',
    '../maps/lib/map_base.js?v=0',
    '../maps/render.js?v=0',
    // SOG-0993 : les trajets gardés de la flotte (vue de Mes vols, calcul, profil de la Carte)
    'fleet_tracks.js', '../flightlog/tracks_view.js', '../stats/tracks.js', '../maps/lib/profile_embed.js',
    '../maps/lib/aero_symbols.js?v=0', '../maps/lib/vertical_profile.js?v=0', '../maps/profile.js?v=0',
    '../../frame/lib/vertical_path.js', '../../frame/lib/vlimit.js', '../../frame/lib/geo.js'
  ],
  lazy: ['../maps/lib/maplibre-gl.js?v=0', '../maps/lib/maplibre-gl.css?v=0'],
  // tuiles du fond de la carte de l'état des aéronefs, appelées par MapLibre lui-même quand la carte est à l'écran (hôte déjà dans la CSP)
  net: ['tiles.openfreemap.org'],
  // titre lisible d'un document en attente de synchronisation (la carte Synchronisation des Réglages, Simplification 1er nov. 2026) :
  // une fiche (aircraft/sheets/<id>.json) ou la flotte ; [fr, en, de, es], ou null (valeur absente ou illisible) ; pur, sans lecture
  titleOf: (path, v) => {
    const m = /^aircraft\/sheets\/([^/]+)\.json$/.exec(path);
    if (m) {
      if (!v || typeof v !== 'object') return null;
      const n = String(v.name || v.id || m[1]);
      return [`Fiche ${n}`, `Sheet ${n}`, `Datenblatt ${n}`, `Ficha ${n}`];
    }
    // la flotte de la compagnie courante (§ 10.38) : airline/fleet.json, airline/<code>/fleet.json ou celle de « personnel »
    if (!/^(airline\/([a-z0-9]{2,8}\/)?|pilot\/[^/]+\/airline\/perso\/)fleet\.json$/.test(path) || !Array.isArray(v?.aircraft))
      return null;
    const n = v.aircraft.length;
    return [`Flotte de la compagnie (${n} aéronefs)`, `Airline fleet (${n} aircraft)`, `Flotte der Gesellschaft (${n} Luftfahrzeuge)`,
      `Flota de la compañía (${n} aeronaves)`
    ];
  },
  // SOG-0341 : registry/ — le registre français publié (environ 3 Mo), lu à la demande (politique « reference »), seulement sans lanceur
  // cr/ : les comptes rendus du dépôt, en lecture seule (les heures, la position et le carburant de l'état des aéronefs, SOG-0988)
  reads: ['airline/', 'pilot/', 'cr/', 'cache/aircraft/', {
    prefix: 'registry/',
    policy: 'reference'
  }],
  // « Depuis le dossier Output » (SOG-0052 étape 2) : le travail stats/output d'AeroDB (status, set, clear, read), comme fetchProcedures
  launcher: {
    routes: ['regen/job', 'regen/job/cancel'],
    read: []
  },
  // la flotte de la compagnie courante (§ 10.38) : airline/<code>/fleet.json, ou pilot/<trigramme>/airline/perso/fleet.json pour
  // « personnel » ; mêmes préfixes et même fusion que Réglages (airline/) et Carburant (pilot/)
  writes: [{
    prefix: 'airline/',
    merge: 'record'
  }, {
    prefix: 'pilot/',
    merge: 'record'
  }, {
    prefix: 'cache/aircraft/',
    policy: 'cache'
  }]
};
