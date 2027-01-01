// Meta du module data (SOG-0728) : ce que le cadre lit SANS ouvrir le module — niveau, vue fixe, titre, fichiers, droits de lecture et
// d'écriture, lanceur, hôtes. Des littéraux et des fonctions PURES : aucun import, aucun accès à window, document, au stockage ni au
// réseau. module.js l'importe et la ré-exporte (frame/DECISIONS.md, SOG-0728).

/** LA table des niveaux du module (21 déc. 2026, l'ergonome ; frame/lib/entry_level.js la lit pour les ENTRÉES du menu, le module pour ses CHAPITRES avec ctx.level).
 *  `views` : le niveau de chaque entrée de Maintenance, par vue (« » : Données ; « planches » : Maintenance › Cartes, #data?view=planches).
 *  `chapters` : le niveau de chaque chapitre que le module dessine ; un chapitre ABSENT de cette table vaut 3 (jamais « montré par défaut »).
 *  Tout ce qui publie, supprime, déplace ou engage (« Je certifie… ») est à 3 ; « Données » reste à 3 tant que ses chapitres ne sont pas gardés un à un. */
const LEVELS = Object.freeze({
  views: Object.freeze({
    '': 3,
    planches: 2
  }),
  chapters: Object.freeze({
    head: 2, // la tête : cycle en vigueur, phrase d'état
    'head-update-local': 2, // « Seulement la base » : prend et construit, n'envoie rien
    'head-update-send': 3, // « Tout mettre à jour » : avec l'envoi au dépôt
    map: 2,
    todo: 2,
    packs: 2,
    'sheet-state': 2,
    'sheet-update': 2,
    'sheet-pickup': 2, // « Prendre le fichier téléchargé » : le lecteur borné protège, pas le menu
    'sheet-publish': 3, // « Publier ce pays » de la fiche : un envoi au dépôt
    'sheet-cover': 2, // « Ajouter / Retirer ce pays » : la couverture du poste
    publish: 3,
    'fold-next': 3,
    'fold-changes': 3,
    'fold-unread': 3,
    'fold-registry': 3,
    certify: 3,
    'route-import': 3, // la ligne Route : un compte EUROCONTROL et des classeurs déposés à la main (son état reste à 2)
    'hydro-import': 3, // la ligne Hydravions : le fichier BASULM pris à la main (son état reste à 2)
    'scoop-import': 3, // la ligne Zones d'écopage : le PDF de l'ordre d'opérations pris à la main (son état reste à 2)
    'charts-cache': 3, // « Cache des cartes » : « Vider… » supprime des fichiers
    'sets-state': 2,
    'sets-update': 3,
    'charts-line': 2, // « Cartes du poste » et « Lire les cartes » : local, interruptible
    'aircraft-publish': 3,
    'aircraft-corrections': 3, // le pli « Corrections » des types d'aéronefs : la base de la compagnie
    'detail-coverage': 3,
    'detail-inventory': 3,
    'detail-journal': 3,
    purge: 3,
    'xplane-folder': 2, // la carte X-Plane : le réglage du dossier d'X-Plane et son `Output` (local, réversible) ; la lecture des données de navigation reste gardée par la coche (certify : 3)
    'xplane-diff': 3, // le bloc « Différentiel avec X-Plane » de la même carte : écrit UN fichier texte sur le poste (lecture de la base et du réseau déjà construits)
    'route-engine': 2, // le pli « Moteur de route » du groupe des procédures : pose le module compilé de la version dans le dossier de la suite (forme archive ; jugé avant d'être posé)
    'xplane-monitor': 2, // le bloc « Enregistreur de consommation » (FuelPhaseMonitor) de la même carte : copie UN fichier de la suite dans le dossier FlyWithLua du poste
    'planches-view': 2,
    'planches-ship': 3,
    'planches-author': 3
  })
});
/** Les chapitres qui publient, suppriment, déplacent ou engagent : jamais sous 3 (le cas K… le tient). */
const SENSITIVE = Object.freeze(['head-update-send', 'publish', 'sheet-publish', 'certify', 'aircraft-publish', 'detail-inventory',
  'purge',
  'planches-ship', 'planches-author'
]);
export const meta = {
  id: 'data',
  title: ['Données', 'Data', 'Daten', 'Datos'], // en-tête du téléphone (règle 16) ; texts.js (TX.title) le prend ici
  apps: ['pilot'],
  level: Math.min(...Object.values(LEVELS
    .views
  )), // le plus bas des niveaux de vue : le module reste monté pour la vue la plus basse (Maintenance › Cartes) ; chaque vue plus haute se garde dans mount()
  levels: LEVELS, // lue par le cadre (entry_level.js) et par levels.js (viewLevel, chapterShown)
  sensitive: SENSITIVE,
  // la construction de la base est un travail du lanceur (regen/job) ; regen/verbs : les opérations que ce lanceur connaît ; aucune lecture de data/ par le lanceur
  launcher: {
    // regen/job couvre aussi son annulation regen/job/cancel (cadre, f70eba426) ; sync-status : l'état de data/ avant la
    // question de « Publier » (GET, jamais de POST /__setup/sync : la publication passe par ctx.data.sync)
    routes: ['regen/job', 'regen/job/release', 'regen/verbs', 'sync-status', 'data/inventory', 'base/upload', 'personal', 'xplane',
      'xplane/choose'
    ],
    read: []
  },
  // la phrase de la FIN d'un travail qui n'a pas abouti, par « jeu/verbe » : le cadre la dit, sur toute page (17 déc. 2026, les mots de l'ergonome)
  // { '': la phrase ordinaire, <cause>: la phrase d'une cause fermée de result.cause } ; « aside-full » : la mise de côté du fichier des lectures refusé a atteint sa limite ({n} refus de suite, mot de l'ergonome, 19 déc. 2026) ; « disk » : une écriture refusée
  jobFail: {
    'base/charts-build': {
      '': ['La lecture des cartes a échoué. Vos cartes restent sur ce poste. Signalez-le.',
        'Reading the charts failed. Your charts stay on this computer. Report it.',
        'Das Lesen der Karten ist fehlgeschlagen. Ihre Karten bleiben auf diesem Rechner. Melden Sie es.',
        'La lectura de las cartas ha fallado. Sus cartas quedan en este equipo. Comuníquelo.'
      ],
      'aside-full': [
        'Lecture des cartes arrêtée : le fichier des lectures de ce poste a été refusé {n} fois de suite. Les copies sont gardées à côté, rien n’est effacé. Signalez-le.',
        'Reading the charts stopped: this computer’s file of chart readings was refused {n} times in a row. The copies are kept aside, nothing is erased. Report it.',
        'Das Lesen der Karten wurde angehalten: Die Datei mit den Kartenlesungen dieses Rechners wurde {n} Mal hintereinander abgelehnt. Die Kopien werden daneben aufbewahrt, nichts wird gelöscht. Melden Sie es.',
        'Lectura de las cartas detenida: el archivo de lecturas de cartas de este equipo ha sido rechazado {n} veces seguidas. Las copias se guardan aparte, no se borra nada. Comuníquelo.'
      ],
      disk: [
        'La lecture des cartes a échoué : le lanceur n’a pas pu écrire sur le disque de ce poste (disque plein, ou dossier protégé). Vos cartes restent sur ce poste. Libérez de la place ou vérifiez le dossier, puis réessayez.',
        'Reading the charts failed: the launcher could not write to this computer’s disk (disk full, or protected folder). Your charts stay on this computer. Free some space or check the folder, then try again.',
        'Das Lesen der Karten ist fehlgeschlagen: Der Launcher konnte nicht auf die Festplatte dieses Rechners schreiben (Festplatte voll oder geschützter Ordner). Ihre Karten bleiben auf diesem Rechner. Schaffen Sie Platz oder prüfen Sie den Ordner und versuchen Sie es dann erneut.',
        'La lectura de las cartas ha fallado: el lanzador no ha podido escribir en el disco de este equipo (disco lleno o carpeta protegida). Sus cartas quedan en este equipo. Libere espacio o compruebe la carpeta e inténtelo de nuevo.'
      ]
    }
  },
  // la note d'une fin RÉUSSIE qui a dû mettre quelque chose de côté, par « jeu/verbe » puis par nom ; le cadre (jobs_pill.js) la dit, en succès (vert), quand result.aside d'un résultat ok est une liste qui nomme 'pages' ou 'local-sources' (contrat d'AeroDB) ; une note par travail, pas de {n}, pas de chemin
  jobNote: {
    'base/charts-build': {
      aside: [
        'Le fichier des lectures de cartes de ce poste était refusé : il est gardé à côté, rien n’est effacé. Les cartes sont relues. Vos calages et vos verdicts sont intacts.',
        'This computer’s file of chart readings was refused: it is kept aside, nothing is erased. The charts are read again. Your calibrations and your verdicts are intact.',
        'Die Datei mit den Kartenlesungen dieses Rechners wurde abgelehnt: Sie wird daneben aufbewahrt, nichts wird gelöscht. Die Karten werden neu gelesen. Ihre Kalibrierungen und Ihre Urteile sind unversehrt.',
        'El archivo de lecturas de cartas de este equipo fue rechazado: se guarda aparte, no se borra nada. Las cartas se vuelven a leer. Sus calibraciones y sus veredictos están intactos.'
      ]
    }
  },
  files: ['meta.js', 'levels.js', 'chapters.js', 'progress_line.js', 'model.js', 'model_screen.js', 'model_sets.js', 'model_results.js',
    'model_chain.js',
    'model_map.js',
    'model_publish.js',
    'model_kit.js', 'model_inventory.js', 'texts.js', 'state.js', 'screen.js', 'panels.js', 'zonemap.js', 'follow.js', 'publish.js',
    'chain.js', 'inventory.js', 'model_route.js', 'model_update.js', 'model_status.js', 'status_kept.js', 'zone_stale.js',
    'model_packs.js', 'route.js',
    'update.js',
    'status.js', 'packs.js', 'model_world.js', 'world.js', 'hydro.js', 'scoop.js', 'model_coverage.js', 'covtable.js', 'upload.js',
    'model_busy.js',
    'busy.js',
    'model_collect.js', 'collect.js', 'ead.js', 'package.js',
    'model_countries.js', 'countries.js', 'model_todo.js', 'todo.js', 'later.js', 'registry.js',
    'model_setstate.js', 'setstate.js', 'xplane.js',
    'zipmember.js', 'belgium.js', 'model_mapview.js', 'sources_index.js', 'ways.js', 'ways_line.js', 'sia_package.js',
    'sia_package_texts.js',
    '../../frame/aerodb/sources/index.json',
    'mapview.js', 'hatch.js', 'charts.js', 'vatsim.js', 'chart_cache.js', // SOG-0842 : le pas fixe des hachures de la carte des pays
    'model_thread.js',
    'model_readers.js', 'readers.js', 'model_scope.js', 'scope.js',
    '../../frame/aerodb/reader_progress.json', // SOG-0754 : le calque « Lecteurs » (l'avancement des lecteurs officiels)
    'zoneop.js', 'select.js', 'corrections.js', // SOG-0882 : le pli « Corrections (n) » du jeu Aéronefs
    '../../frame/lib/plural.js', '../../frame/lib/untrusted.js', // SOG-0468 (c) : importé par model_sets.js
    '../../frame/lib/esc.js', // SOG-0927 : l'échappement HTML du cadre, importé par fold, icons, sortlist, reorder, suggest_list et typed_lines (I26)
    '../../frame/lib/sortlist.js', // SOG-0498 : le tri du tableau de couverture (covtable.js)
    '../../frame/lib/typed_lines.js', '../../frame/lib/altn_sign.js',
    '../../frame/lib/theme.js', // SOG-0746 amendé : les lignes typées (les réserves de la ligne du paquet complet de « Mettre à jour », package.js) et leurs deux imports
    '../../frame/lib/fold.js', // SOG-0468 (3) : le pli (fold) et son écouteur (wireFolds) : screen.js, packs.js, panels.js, later.js, todo.js, covtable.js, inventory.js, module.js
    '../../frame/lib/ead_reasons.js',
    '../maps/lib/map_base.js?v=0', '../maps/render.js?v=0', '../../frame/lib/dom.js', '../../frame/lib/time.js',
    '../../frame/lib/busy.js', // SOG-0658 : les mots du cadre (SETS, VERBS) pour le nom de l'opération en cours (busy.js)
    // Maintenance › Cartes, volet « Planches » (#data?view=planches) ; la planche est dessinée par le bloc de la Carte (chart_overlay.js)
    'monitor.js', 'monitor_texts.js', 'xpdiff.js', 'xpdiff_texts.js', 'engine.js', 'engine_texts.js', 'planches.js', 'planches_map.js',
    'planches_model.js',
    'planches_ship.js', 'planches_texts.js',
    'planches_traces.js',
    'planches_kept.js', 'planches_reread.js', '../../frame/lib/kept_charts.js',
    '../../frame/lib/pdf_cause.js', // les cartes gardées sur ce poste et pas lues : l'état, la cause et le geste (une fonction du cadre, lue aussi par la Carte et par Données)
    'planches_aids.js', '../../frame/lib/opacity_slider.js', // le curseur d'opacité commun (la Carte l'appelle aussi)
    '../../frame/lib/icons.js', // les icônes au trait du cadre (les boutons de l'ajustement)
    'plate_adjust.js',
    '../maps/chart_overlay.js',
    '../maps/circuits.js', // la main du tour de piste (SOG-0958 bis) : le peintre des flèches de la Carte, sans l'état de la Carte
    '../maps/charts_link.js',
    '../../frame/lib/adnames.js', // SOG-0961 : le lien de la marque de calage (chart_overlay.js) et ce qu'il importe
    '../maps/lib/trace_paint.js', // le peintre des tracés, celui de la Carte
    '../maps/state.js', '../maps/texts.js', '../../frame/lib/geo.js',
    '../../frame/lib/route_text.js'
  ],
  // la carte des zones : MapLibre et les contours, chargés à la demande par le socle de carte (comme la Météo) ; les tuiles, appelées par MapLibre lui-même
  lazy: ['../maps/lib/maplibre-gl.js?v=0', '../maps/lib/maplibre-gl.css?v=0'],
  net: ['tiles.openfreemap.org'],
  reads: ['cache/data/',
    'cache/sort/', 'pilot/' // pilot/ : le vol en cours, lu par le volet « Planches » pour mettre ses terrains en tête
  ], // cache/sort/ : l'ordre gardé du tableau de couverture est LU par loadState (SOG-0498), pas seulement écrit
  writes: [{
    prefix: 'cache/data/',
    policy: 'cache'
  }, {
    prefix: 'cache/sort/', // l'ordre choisi du tableau de couverture (frame/lib/sortlist.js, SOG-0498)
    policy: 'cache'
  }]
};
