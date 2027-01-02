// Meta du module fuel (SOG-0728) : ce que le cadre lit SANS ouvrir le module — niveau, vue fixe, titre, fichiers, droits de lecture et
// d'écriture, lanceur, hôtes. Des littéraux et des fonctions PURES : aucun import, aucun accès à window, document, au stockage ni au
// réseau. module.js l'importe et la ré-exporte (frame/DECISIONS.md, SOG-0728).

export const meta = {
  id: 'fuel',
  title: ['Carburant et niveau', 'Fuel and level', 'Kraftstoff und Flugfläche', 'Combustible y nivel'], // en-tête du téléphone (règle 16)
  apps: ['pilot'],
  level: 1,
  keepAlive: true, // SOG-0874 : page gardée (suspend, resume : keep.js ; frame/INTEGRATION.md § 6.3)
  // titre lisible d'un document de Carburant en attente de synchronisation (la carte Synchronisation des Réglages, Simplification
  // 1er nov. 2026) : [fr, en, de, es], ou null (valeur absente ou illisible : le chemin en repli) ; pur, sans lecture
  titleOf: (path, v) => {
    if (/^pilot\/[^/]+\/fuel\.json$/.test(path)) return ['Réglages du devis', 'Quote settings', 'Einstellungen der Berechnung',
      'Ajustes del cálculo'
    ];
    if (!/^pilot\/[^/]+\/current_flight\.json$/.test(path) || !v || typeof v !== 'object') return null;
    const leg = [v.route?.dep, v.route?.arr].filter(x => typeof x === 'string' && x).join(' → ');
    if (!leg) return null;
    const ms = Date.parse(v.planned_at || v.updated_at || ''),
      d = Number.isFinite(ms) ? `${new Date(ms).getUTCDate()}/${new Date(ms).getUTCMonth() + 1}` : '';
    return d ? [`Vol ${leg} du ${d}`, `Flight ${leg} of ${d}`, `Flug ${leg} vom ${d}`, `Vuelo ${leg} del ${d}`] : [`Vol ${leg}`, `Flight ${leg}`,
      `Flug ${leg}`, `Vuelo ${leg}`
    ];
  },
  // missions/ : « Préparer ce vol » du module Missions (#fuel?mission=<id>) ; cache/data/personal.json : la coche « usage personnel »
  // de ce poste (module Données), lue seulement avant « Lire depuis Little Navmap » (SOG-0210) ; cache/data/status-last.json : le
  // dernier état par zone gardé par Données, lu par zone_gap.js (SOG-0739 : « à reconstruire » seulement si Données le dit)
  // SOG-0992 : l'état de l'aéronef du vol lit la flotte (airline/) et les comptes rendus (cr/) SEULEMENT dans ce que l'appareil tient déjà
  // (aircraft_state_ctl.js heldCtx) ; ces deux préfixes ne sont PAS déclarés ici exprès : déclarés, la passe de synchronisation les ferait descendre en entier
  // registry/ : les DEUX fichiers du registre français publié (Sécurisation, 31 déc. 2026), lus à la demande (politique « reference »)
  // et seulement sans lanceur, à la sortie du champ d'aéronef sur une immatriculation française (modules/aircraft/registry_ask.js)
  reads: ['pilot/', 'cache/fuel/', 'missions/', 'cache/data/personal.json', 'cache/data/status-last.json', {
    prefix: 'registry/fr_immat.json',
    policy: 'reference'
  }, {
    prefix: 'registry/fr_models.json',
    policy: 'reference'
  }],
  // « Calculer A → B » et « Contrôler » (SOG-0080) : le travail route/compute du lanceur (AeroDB, RouteSim), détecté par regen/verbs
  launcher: {
    routes: ['regen/job', 'regen/job/cancel', 'regen/verbs', 'folders'],
    read: []
  },
  // fiches, flotte et référence : par aerodb (aircraft()), qui seul écrit aircraft/sheets/ et le miroir V2
  writes: [{
    prefix: 'pilot/',
    merge: 'record'
  }, {
    prefix: 'cache/fuel/',
    policy: 'cache'
  }],
  // gardés hors ligne dès la première visite (service worker du cadre) ; ../data/model_sets.js et model_kit.js : la règle de la coche
  // « usage personnel » du module Données (SOG-0210)
  files: ['meta.js', 'flight_sheet.js', 'example_line.js', 'owner_watch.js', 'ad_shut.js', 'xp_keep.js', 'flight_date.js',
    'performance_model.js',
    'model.js',
    'levels.js', 'weather.js', 'winds.js', 'entry_check.js', 'fig_marks.js', 'progress.js', 'procedures.js',
    'proc_read.js', '../data/texts.js',
    '../data/meta.js', // SOG-0948 : la phrase de Données d'un avis de lecture (proc_read.js, import à la demande)
    'procedures_texts.js', 'atis.js', 'direct.js', '../data/model_sets.js', '../data/model_kit.js', 'adnames.js',
    '../../frame/lib/home_field.js', 'routecomplete.js',
    'route_rows.js', 'route_near.js', 'route_strip.js', 'route_help_texts.js', // SOG-1005
    'suggest.js', 'keep.js',
    '../../frame/lib/weather_store.js', '../../frame/lib/fuel_units.js', '../aircraft/fleet_state_read.js',
    '../aircraft/fleet_history.js', '../aircraft/fleet_costs.js',
    '../aircraft/fleet_state.js', '../aircraft/registry_read.js', 'ac_fleets.js', '../aircraft/registry_ask.js', '../aircraft/fleet.js',
    '../flightlog/model.js', '../flightlog/reports.js', 'route_engine.js', 'route_none.js', 'route_wait.js',
    'route_reasons.js',
    'zone_gap.js', 'in_place.js', 'fpl.js', 'fpl_sts.js',
    '../../frame/lib/esc.js', // SOG-0927 : l'échappement HTML du cadre, importé par fold, icons, sortlist, reorder, suggest_list et typed_lines (I26)
    'altn_check.js', 'altn_nolen.js', 'sheet_gaps.js', '../aircraft/sheets_texts.js', 'mission_chip.js', 'proc_text.js',
    'route_lines.js', 'unread.js', 'plan_lines.js', 'autonomy.js',
    'copy_said.js', 'route_texts.js', 'weather_texts.js', 'wx_hours.js', 'mass.js', 'mass_view.js', 'load.js', 'load_view.js',
    'load_ctl.js', 'aircraft_state.js', 'aircraft_state_ctl.js', // les masses et le chargement du devis (SPEC § 3.1)
    'brief.js', 'brief_view.js', 'brief_ctl.js', 'brief_text.js', 'brief_trend.js', 'daylight.js', 'flight_write.js', 'endurance.js',
    'sigmet_route.js', 'sigmet_ctl.js',
    '../../frame/lib/sigmet.js', // les SIGMET du vol (SPEC § 11 bis) ; sigmet.js : crossings, importé par sigmet_route.js
    'route_timing.js', 'auto_words.js', 'mission_names.js',
    'quote_calc.js', 'level_offs.js', 'policy.js', 'policy_view.js', 'open_batch.js', 'app_trans.js', 'fpl_ivao.js', 'fpl_vatsim.js',
    'climb_chart.js',
    'no_base.js', '../../frame/lib/auto_base.js', 'auto_wait.js', '../../frame/lib/need_flight.js', '../../frame/lib/need_watch.js',
    '../../frame/lib/need_memory.js',
    'isa_calc.js', 'stale_line.js', '../data/zone_stale.js', 'route_limits.js',
    'ceiling.js',
    'simbrief_fetch.js',
    'aids.js', // SOG-0843 L1 : le bloc « Aides radio », un seul composant avec la Carte
    'route_refused.js', 'rad_need.js', 'holds.js',
    'altn_wx.js', 'auto_limits.js', 'proc_partial.js', 'route_bounds.js',
    'instruments.js',
    '../data/status_kept.js', '../data/model_status.js', // SOG-0739 : importés par zone_gap.js (l'état gardé par Données)
    // SOG-0617 : le bloc « Suite de la mission » de Missions et ce qu'il importe
    '../../frame/lib/crossing.js', '../../frame/lib/precision.js', '../missions/assign.js', '../missions/assign_view.js',
    '../missions/assign_fleet.js', '../missions/assign_drafts.js', // importés par assign_view.js (Création ; I26)
    '../missions/assigned_view.js', // importé par assign_view.js (Création ; I26)
    '../missions/pilot_state.js',
    '../cpco/free.js', '../cpco/dispos.js', // SOG-0826 L3 : importés par assign_view.js (accord écrit de Features SOG, 23/12 ; I26)
    '../cpco/drafts.js', '../cpco/week_read.js', '../cpco/register.js', // importés par assign_view.js (SOG-1016, SOG-1022 ; I26)
    '../missions/assigned.js', '../missions/drawers.js', '../missions/drawers_run.js', '../missions/drawers_view.js',
    '../missions/sure_read.js', // importé par drawers_run.js et assign_view.js (Création ; I26)
    '../missions/add.js', '../missions/mdread.js',
    '../missions/export.js', '../missions/export_view.js', '../missions/export_pdf.js',
    '../missions/reader.js', '../missions/reader_view.js', '../missions/planned.js',
    '../../frame/lib/route_text.js', '../../frame/lib/current_flight.js', '../../frame/lib/flight_time.js',
    '../../frame/lib/flight_path.js', '../../frame/lib/vertical_path.js', '../../frame/lib/procedures.js',
    'nav_plan.js', '../../frame/lib/mag_course.js', // SOG-0928 : le plan de navigation (quote.nav) et la déclinaison du cadre
    'plan_points_view.js', // SOG-1033 : la tuile « TOD avant l'arrivée » et ce que le devis compte sans les contraintes
    '../../frame/lib/chart_notes.js', '../../frame/lib/routing.js',
    '../../frame/lib/ead_reasons.js', // SOG-0825 : importé par procedures.js
    '../../frame/lib/fault_text.js', // alpha 7 : la phrase d'une faute du lanceur (route_refused, procedures, proc_read)
    '../../frame/lib/fms.js',
    '../../frame/lib/route_alts.js',
    '../../frame/lib/external_links.js', '../../frame/lib/icons.js', '../../frame/lib/dom.js', '../../frame/lib/clipboard.js',
    '../../frame/lib/time.js', '../../frame/lib/geo.js', '../../frame/lib/mission_themes.js', '../../frame/lib/airline.js',
    '../../frame/lib/plural.js', // SOG-0468
    '../../frame/lib/untrusted.js', // SOG-0468 (c) : importé par route_engine.js et par ../data/model_sets.js
    // importés depuis (R-F1, R-F4a, § 10.27, la météo du cadre) : gardés hors ligne eux aussi dès l’installation
    '../../frame/lib/wind.js', '../../frame/lib/busy.js', '../../frame/lib/route_model.js', '../../frame/lib/adnames.js',
    '../../frame/lib/ad_field.js', '../../frame/lib/aircraft_field.js', // le champ d'aéronef commun (alpha 7)
    '../../frame/lib/text.js', '../../frame/lib/fold.js', '../../frame/lib/altn_sign.js', // SOG-0713, SOG-0690 (b)
    '../../frame/lib/typed_lines.js', // SOG-0924 (temps 1) : les lignes typées de l'écran Devis
    '../../frame/lib/suggest_list.js', '../../frame/lib/metar.js', '../../frame/lib/mission_events.js',
    '../../frame/lib/mission.js', '../../frame/lib/js-yaml.min.js', '../../frame/lib/route_legend.js', '../../frame/lib/theme.js'
  ]
};
