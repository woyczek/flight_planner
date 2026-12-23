// V3 maps — les seuils de zoom de départ de la Carte (SPEC § 6.6), sortis de layers.js le 16 déc. 2026 : une table pure, que lisent l'écran des couches
// (layers.js, et la page des seuils par lui) et l'aide de calage de Cartes (paint_aids.js), pour que les deux montrent la même chose à la même échelle.

/** Seuils de zoom MapLibre de départ [visible à partir de, jusqu'à] de chaque élément, par famille de modes (SPEC § 6.6). */
export const ZOOM_IFR = {
    asFir: [0, 24],
    asTma: [0, 24],
    asCta: [0, 24],
    asCtr: [4.75, 24],
    asR: [0, 24],
    asD: [4.75, 24],
    asP: [5.25, 24],
    asTsa: [0, 24],
    asOther: [5.5, 24],
    zoneLabels: [4.75, 24],
    awLow: [5, 24],
    awHigh: [5, 24],
    awLabels: [7.75, 24],
    navaids: [5.75, 24],
    fixes: [5.75, 24],
    vrp: [9.25, 24],
    // les genres de terrains que le profil de la vue n'allume pas d'office (plates-formes ULM, terrains d'usage restreint, hélistations en IFR) : de près, jamais coupés
    // à tous les zooms (l'ergonome, 23 déc. 2026 : « rien n'est coupé à TOUS les zooms sans qu'une case de couche le dise ») ; render.js atZoom
    adMinor: [8.5, 24],
    obstacles: [8.5, 24],
    mora: [5.5, 24],
    citiesBig: [0, 24],
    citiesMid: [6.5, 24],
    citiesSmall: [8.5, 24],
    graticule: [0, 24],
    aar: [0, 24],
    // les pélicandromes : le symbole dès la vue régionale, le nom de près (l'ergonome, 7 déc. 2026 : « le nom écrit de près »)
    pelican: [6, 24],
    pelicanNames: [8.5, 24],
    nat: [0, 24],
    wind: [0, 24],
    contours: [9, 24],
    // procédures choisies (utilisateur, 29 octobre : « ils disparaissent trop tôt en zoom arrière, c'est une info hyper
    // importante ») : leurs noms à toutes les échelles, leurs points et contraintes dès la vue régionale (≈ 110 px par degré)
    procNames: [0, 24],
    procCons: [6.25, 24]
  },
  ZOOM_VFR = {
    ...ZOOM_IFR,
    asFir: [0, 7],
    asTma: [6, 24],
    asCta: [6, 24],
    asCtr: [7, 24],
    asR: [6.5, 24],
    asD: [6.5, 24],
    asP: [7.5, 24],
    asTsa: [6.5, 24],
    asOther: [8, 24],
    zoneLabels: [6, 24]
  };
