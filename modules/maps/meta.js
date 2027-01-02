// Meta du module maps (SOG-0728) : ce que le cadre lit SANS ouvrir le module — niveau, vue fixe, titre, fichiers, droits de lecture et
// d'écriture, lanceur, hôtes. Des littéraux et des fonctions PURES : aucun import, aucun accès à window, document, au stockage ni au
// réseau. module.js l'importe et la ré-exporte (frame/DECISIONS.md, SOG-0728).

export const meta = {
  id: 'maps',
  apps: ['pilot'],
  level: 1,
  // vue fixe (frame/INTEGRATION.md § 9.2) : la racine est une colonne pleine hauteur, carte puis feuille ; les boutons de la
  // carte sont dans la couche de superposition du cadre
  fixed: true,
  // missions/ : lu à la demande seulement (dossiers lourds), jamais tiré d'avance ; airline/ : profils des modes de la
  // compagnie (map_profiles.json) ; pilot/ : vol courant et unités du pilote
  reads: ['pilot/', {
    prefix: 'missions/',
    policy: 'reference'
  }, 'cache/maps/', 'cache/fuel/display.json', 'cache/missions/', 'airline/'],
  // la Carte ne lance aucun travail (plus d'extracteur, 19 déc. 2026 : le verbe `vfr/circuits` n'est plus demandé) ; une seule route, lue ; la déclaration sert aussi au
  // client réduit du lanceur (ground.js : la phrase d'attente du cadre, ctx.launcher.busy.text)
  launcher: {
    // xplane/net (AeroDB, 29 déc. 2026) : les points et les voies X-Plane d'une zone sans réseau officiel, lus seulement (xplane.js) ; le poste seulement
    routes: ['xplane/net'],
    read: []
  },
  // SPEC § 2.2 : réglages de l'appareil, vol courant modifié sur la carte, seuils de la compagnie (page de réglage)
  writes: [{
    prefix: 'cache/maps/',
    policy: 'cache'
  }, {
    prefix: 'pilot/',
    merge: 'record'
  }, {
    prefix: 'airline/map_profiles.json',
    merge: 'record'
  }],
  // gardés à l'installation (hors ligne dès la première visite)
  files: ['meta.js?v=0', 'atc.js?v=0', 'pelican.js?v=0', 'fire.js?v=0', 'state.js?v=0', 'ad_back.js?v=0', 'ad_bare.js?v=0',
    'hydro.js?v=0',
    'texts.js?v=0',
    'style.js?v=0',
    'screen.js?v=0', 'draw.js?v=0',
    'alts.js?v=0',
    'altn.js?v=0',
    'canvas_scale.js?v=0',
    'data.js?v=0', 'xplane.js?v=0',
    'layers.js?v=0',
    'sheet_view.js?v=0', 'profile_view.js?v=0', 'procs.js?v=0', 'paint_aids.js?v=0', 'zoom_table.js?v=0', 'choose.js?v=0',
    'consult.js?v=0', 'choose_rules.js?v=0',
    'ground.js?v=0',
    'ground_paint.js?v=0',
    'nav_view.js?v=0', '../../frame/lib/typed_lines.js?v=0', '../fuel/sheet_gaps.js?v=0', '../fuel/auto_limits.js?v=0',
    '../fuel/altn_nolen.js?v=0',
    '../aircraft/sheets_texts.js?v=0', // SOG-0928 : le plan de navigation sous le profil, en lignes typées
    'coverage.js?v=0', 'tips.js?v=0', 'route_draft.js?v=0', // SOG-1029 : la route écrite dans Carburant, pendant la frappe
    'lv.js?v=0',
    'vfr.js?v=0', 'nature.js?v=0', 'circuits.js?v=0', 'ac_symbols.js?v=0', 'follow.js?v=0', 'flight_charts.js?v=0', 'ad_charts.js?v=0',
    'chart_overlay.js?v=0',
    'laid_split.js?v=0',
    'charts_link.js?v=0', // SOG-0961 : le lien vers une carte dans Maintenance › Cartes (chart_overlay.js, flight_charts.js, circuits.js)
    'live_move.js?v=0',
    'live_view.js?v=0', 'light.js?v=0',
    'view_state.js?v=0',
    'flight_time.js?v=0',
    'mission_view.js?v=0', 'pilot.js?v=0', 'lib/safe_text.js?v=0', 'lib/trace_paint.js?v=0', 'lib/label_place.js?v=0',
    'lib/circuit_lines.js?v=0',
    '../../frame/lib/text.js?v=0',
    '../missions/drawers.js?v=0',
    '../../frame/lib/esc.js?v=0', // SOG-0927 : l'échappement HTML du cadre, importé par fold, icons, sortlist, reorder, suggest_list et typed_lines (I26)
    '../../frame/lib/crossing.js?v=0',
    '../../frame/lib/fault_text.js?v=0', // alpha 7 : la phrase d'une faute du lanceur (ground.js)
    '../../frame/lib/opacity_slider.js?v=0', // le curseur d'opacité commun, celui du calage : la pastille de la carte posée (chart_overlay.js)
    '../../frame/lib/fold.js?v=0', // SOG-0843 L2 : le pli commun des cartes du vol (flight_charts.js)
    '../../frame/lib/pdf_cause.js?v=0', // SOG-0843 : la cause d'une lecture de PDF non prête et son geste, une fonction en quatre langues (flight_charts.js)
    '../../frame/lib/kept_charts.js?v=0',
    '../../frame/lib/plural.js?v=0', // LFRN : l'état d'une VAC gardée non lue, sa cause et son geste (circuits.js)
    '../../frame/lib/hit_target.js?v=0', // (a1) : importé par choose.js (cible commune du doigt)
    '../../frame/lib/untrusted.js?v=0', '../../frame/lib/altn_sign.js?v=0', '../../frame/lib/theme.js?v=0',
    '../fuel/mission_chip.js?v=0', // SOG-0617 : la puce « Mission <ID> » de la ligne d'en-tête, celle de Carburant
    '../fuel/proc_read.js?v=0', '../fuel/procedures_texts.js?v=0', '../data/texts.js?v=0', '../data/meta.js?v=0',
    '../../frame/lib/ead_reasons.js?v=0', // SOG-0948 : la lecture à la demande de la fiche d'un terrain, le bloc de Carburant
    '../fuel/aids.js?v=0', // SOG-0843 L1 : « Aides radio » du suivi, le composant de Carburant
    '../fuel/in_place.js?v=0', // « Données » sous Complet : le bloc d'AeroDB sur place (flight_charts.js dataTap)
    '../fuel/instruments.js?v=0', // SOG-0843 : la ligne d'instruments du suivi, le composant de Carburant (SOG-0048)
    '../fuel/ceiling.js?v=0', // SOG-0674 : les mots des deux limites de l'aéronef sur le profil vertical (profCeil, profCalc)
    'sigmet_coupe.js?v=0', '../fuel/sigmet_route.js?v=0', '../fuel/wx_hours.js?v=0',
    '../../frame/lib/sigmet.js?v=0', // les SIGMET des deux coupes (bandes et mots de Carburant)
    '../../frame/lib/precision.js?v=0', // SOG-0516 : importé par missions/drawers.js
    '../../frame/lib/mission.js?v=0', '../../frame/lib/mission_events.js?v=0',
    'weather.js?v=0', 'wx_run.js?v=0',
    '../../frame/lib/vlimit.js?v=0', // SOG-0785 : chargé par screen.js (LIBS) avant render_airspace.js
    'render.js?v=0', 'render_airspace.js?v=0', 'render_route.js?v=0', 'profile.js?v=0', 'mission.js?v=0', 'contours.js?v=0',
    'lib/aero_symbols.js?v=0', 'lib/vertical_profile.js?v=0',
    'lib/profiles.js?v=0', 'lib/profile_of.js?v=0', 'lib/aero_read.js?v=0', 'lib/map_embed.js?v=0',
    'lib/map_base.js?v=0', 'lib/axis_window.js?v=0',
    'lib/profile_embed.js?v=0',
    '../../frame/lib/js-yaml.min.js?v=0',
    '../../frame/lib/route_text.js?v=0', '../../frame/lib/current_flight.js?v=0',
    '../../frame/lib/route_legend.js?v=0', '../../frame/lib/route_alts.js?v=0', '../../frame/lib/fms.js?v=0',
    '../../frame/lib/flight_time.js?v=0', '../../frame/lib/flight_path.js?v=0', '../../frame/lib/vertical_path.js?v=0',
    '../../frame/lib/mag_course.js?v=0', // SOG-0928 : la déclinaison du cadre pour la rose des balises VOR (draw.js)
    '../../frame/lib/procedures.js?v=0',
    '../../frame/lib/chart_notes.js?v=0',
    '../../frame/lib/airspace_entry.js?v=0', // SOG-0381 : le calcul d'entrée (avec le veilleur du cadre)
    // SOG-0821 : ce que la carte publiée d'une approche imprime (avec Carburant)
    '../../frame/lib/trail.js?v=0',
    '../../frame/lib/adnames.js?v=0', '../../frame/lib/home_field.js?v=0',
    '../../frame/lib/ad_field.js?v=0', // la phrase « pas encore sur ce poste » de la fiche d'un terrain (vfr.js)
    '../../frame/lib/time.js?v=0',
    '../../frame/lib/sheet.js?v=0', '../../frame/lib/geo.js?v=0', '../../frame/lib/icons.js?v=0',
    '../../frame/lib/wind.js?v=0', '../../frame/lib/metar.js?v=0', '../../frame/lib/weather_store.js?v=0',
    '../../frame/lib/pane_model.js?v=0'
  ],
  // gardés au premier usage : le mode Édition et la page de réglage ; MapLibre (1 Mo, inutile sans tuiles) ; le rendu de la coupe
  // météo d'Atmosphère (au premier « Météo ») ; les contours des pays du fond uni viennent d'aerodb (zoneOutlines, le cadre), la
  // copie lib/outlines.js n'existe plus (SOG-0468) : Atmosphère passe aussi par aerodb
  lazy: ['edit.js?v=0', 'find.js?v=0', '../../frame/lib/suggest_list.js?v=0', 'lib/map_edit.js?v=0', 'tune.js?v=0',
    'lib/maplibre-gl.js?v=0', 'lib/maplibre-gl.css?v=0',
    '../atmosphere/section.js?v=0', '../atmosphere/atmo.js?v=0', '../atmosphere/texts.js?v=0', '../fuel/winds.js?v=0'
  ],
  // hôtes publics appelés directement par MapLibre (tuiles) et par le relief ombré ; CSP connect-src du cadre
  net: ['tiles.openfreemap.org', 'tiles.versatiles.org', 's3.amazonaws.com/elevation-tiles-prod', 'a.tile.opentopomap.org',
    'b.tile.opentopomap.org', 'c.tile.opentopomap.org'
  ] // OpenTopoMap (SOG-0300) : les trois hôtes que tools/csp_policy.py CONNECT permet déjà, la politique effective ne change pas
};
