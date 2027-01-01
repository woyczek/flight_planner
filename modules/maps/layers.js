// V3 maps — modes de carte, seuils de zoom et contenu « Couches » (modules/maps/SPEC.md § 6.1, § 6.6, § 6.7) : le profil
// d'affichage de chaque mode, affiné par la compagnie (airline/map_profiles.json) et par l'appareil (cache/maps/ui.json),
// les couches cochées par mode, le curseur de Complexité, le panneau des modes dans la couche de superposition du cadre.

import {
  S,
  esc,
  tt,
  setLabel,
  setPressed,
  got,
  VFR_MODES,
  viewMode
} from './state.js';
import {
  ZOOM_IFR,
  ZOOM_VFR
} from './zoom_table.js'; // les seuils de départ : une table, lue aussi par l'aide de calage de Cartes (paint_aids.js)
import {
  svg
} from '../../frame/lib/icons.js';
import {
  UPPER_BAND_FT
} from '../../frame/lib/current_flight.js'; // la coupe du FL195, une seule valeur (K3339)
import {
  TX
} from './texts.js';
import {
  schedule,
  relief
} from './draw.js';
import {
  saveUi,
  invalidate,
  widthNm
} from './data.js';
import {
  buildProfile,
  clearSel
} from './profile_view.js';
import {
  hideTips
} from './tips.js';
import {
  altnSet,
  altnOn,
  altnAvail
} from './altn.js';
import {
  openData,
  endData,
  dataHead
} from './sheet_view.js';
import {
  releaseAd,
  pinAd,
  circLegendSync
} from './vfr.js';
import {
  consultSet
} from './consult.js';
import {
  styleFor
} from './screen.js';
import {
  covAvail,
  covShown
} from './coverage.js';
import {
  fireHtml,
  fireFill,
  hospCodes
} from './fire.js';
import {
  TX as SIG_TX
} from '../fuel/sigmet_route.js';

// ---------------------------------------------------------------- modes
/** Modes de carte : [clé, icône, classe du choix] (SPEC § 6.1). */
export const MODES = [
  ['auto', `<span class="mp-ic">${svg('wand-sparkles')}</span>`, ''],
  ['low', '<span class="mp-ifr mp-ceil" aria-hidden="true">IFR</span>', ''],
  ['high', '<span class="mp-ifr mp-floor" aria-hidden="true">IFR</span>', ''],
  ['vfr', `<span class="mp-ic">${svg('map')}</span>`, ''],
  ['topo', '<span class="mp-topo" aria-hidden="true"><span></span><span></span><span></span><span></span></span>', ''],
  ['cam', `<span class="mp-ic mp-ic-cam">${svg('plane')}</span>`, ' mp-mil']
];
/** Nom d'un mode (infobulle, aria-label) : son aide, précédée de son nom pour Auto. */
export const modeTitle = (ctx, k) => k === 'auto' ? ctx.t(TX.pair, {
  a: ctx.t(TX.presets[k]),
  b: ctx.t(TX.modeHelp[k])
}) : ctx.t(TX.modeHelp[k]);
/** Familles de modes pour les seuils de la compagnie (repoZoom). */
const IFR_MODES = ['auto', 'low', 'high', 'cam']; // VFR_MODES : state.js (la même famille dit aussi la vue VFR, vfrView)

/** Seuils de zoom que la compagnie a réglés pour un mode : { zoom, from } (from : le mode dont ils viennent) ; un mode jamais
 *  réglé reprend ceux d'un autre mode de sa famille, puis, pour un mode IFR, ceux de la famille VFR ; null : rien de réglé. */
export function repoZoom(mode) {
  const P = S.repoProfiles,
    own = m => P?.[m]?.elements?.zoom && typeof P[m].elements.zoom === 'object' ? P[m].elements.zoom : null,
    fam = VFR_MODES.includes(mode) ? VFR_MODES : IFR_MODES,
    order = [mode, ...fam.filter(m => m !== mode), ...(fam === IFR_MODES ? VFR_MODES : [])],
    from = order.find(own);
  return from ? {
    zoom: own(from),
    from
  } : null;
}
/** Profil d'un mode affiné par la compagnie (profiles[mode] au format profile_def du studio) posé sur le profil intégré :
 *  champs remplacés, éléments fusionnés, seuils propres au mode ou repris (repoZoom). */
function withRepo(B) {
  const own = S.repoProfiles?.[viewMode()],
    zoom = repoZoom(viewMode())?.zoom;
  if ((!own || typeof own !== 'object') && !zoom) return B;
  const O = own && typeof own === 'object' ? own : {};
  return {
    ...B,
    ...O,
    id: B.id,
    elements: {
      ...(B.elements || {}),
      ...(O.elements || {}),
      zoom: {
        ...(B.elements?.zoom || {}),
        ...(zoom || {})
      }
    }
  };
}
/** Clés des seuils, dans l'ordre de la page de réglage. */
export const ZOOM_KEYS = Object.keys(ZOOM_IFR);
/** Seuils de départ d'un mode (copie). */
export const zoomDefaults = mode => structuredClone(VFR_MODES.includes(mode) ? ZOOM_VFR : ZOOM_IFR);
/** Profil du mode courant, sans ses seuils (SPEC § 6.1). */
function modeProfile(mode = viewMode(), levelFt = S.route.levelFt) {
  if (mode === 'vfr') {
    // VFR détaillé du studio sur fond topographique, plus les balises, la densité VFR et les FIR (vues de loin)
    const p = structuredClone(window.MAPS_PROFILES.find(x => x.id === 'vfr-detail') || MapsRender.routeProfile(0));
    return {
      ...p,
      zones: [...new Set([...(p.zones || []), 'FIR'])],
      base: 'ofm-liberty',
      elements: {
        ...p.elements,
        navaids: true,
        // no ILS in the VFR view (the ergonomist, 20 Dec 2026, V2): a VFR pilot does not fly it; the ILS of the flight stays told in « Aides radio »
        navIls: false,
        graticule: true, // le cadre gradué en latitude et longitude (SOG-0300 T3 : « sur vfr topo, il faut les degrés »)
        vfrDensity: true,
        zoneCeil: p.elements?.zoneCeil || String(UPPER_BAND_FT)
      }
    };
  }
  if (mode === 'topo') {
    // relief ombré sur fond topographique, surcouche minimale : terrains, villes, obstacles de près
    const p = MapsRender.routeProfile(0);
    return {
      ...p,
      id: 'v3-topo',
      base: 'otm-topo', // OpenTopoMap : courbes de niveau et relief dans les tuiles (SOG-0300) ; sans lui (S.topoDown), le fond de repli et nos courbes
      hillshade: false,
      cities: true,
      zones: [],
      corridorNm: 0,
      elements: {
        ...p.elements,
        airwaysLow: false,
        airwaysHigh: false,
        navaids: false,
        mora: false,
        graticule: true, // le cadre gradué (SOG-0300 T3)
        obstacles: true,
        agglos: true,
        vfrDensity: true,
        vrpPoints: true // SOG-0959 (l'ergonome, 18 déc. 2026) : la case « Points de report VFR » part cochée en topo comme en VFR (vfr-detail)
      }
    };
  }
  if (mode === 'cam') {
    // vol militaire : l'IFR du niveau du vol, plus R / D / P, TSA / TRA / CBA, le réseau très basse altitude à tous les
    // niveaux et les terrains d'État
    const p = MapsRender.routeProfile(levelFt);
    return {
      ...p,
      id: 'v3-cam',
      zones: [...new Set([...p.zones, 'TSA', 'CBA', 'PJE'])],
      elements: {
        ...p.elements,
        zoneFloor: '',
        zoneCeil: '',
        adState: true,
        navIls: true // the ILS at every level, like R / D / P and the RTBA (the ergonomist, 20 Dec 2026, V2)
      }
    };
  }
  return MapsRender.routeProfile(mode === 'low' ? 5000 : mode === 'high' ? 30000 : levelFt);
}
/** Profil intégré du mode courant, seuils de départ compris. */
export function builtinProfile(mode = viewMode(), levelFt = S.route.levelFt) {
  const p = modeProfile(mode, levelFt);
  return {
    ...p,
    elements: {
      ...(p.elements || {}),
      zoom: zoomDefaults(mode)
    }
  };
}
/** Profil d'une carte de mission selon sa vue (SOG-0171, 0184) : la vue ne change que le FOND et les couches de base — « vfr » = le fond topographique avec le relief
 *  ombré et les courbes de niveau, « ifr » = le fond IFR, « base » = le fond de la vue IFR sans objet aéronautique ; les objets (axes de ravitaillement, RTBA, voies…) sont ceux
 *  des cases de Couches, comme sur une carte de vol (effectiveProfile), et ceux de la mission (zones, points, cheminement) restent quelle que soit la vue. */
export function themeProfile(theme, levelFt = 0) {
  if (theme === 'vfr') {
    const p = builtinProfile('vfr', levelFt);
    return {
      ...p,
      hillshade: true,
      elements: {
        ...p.elements,
        vfrDensity: true
      }
    };
  }
  if (theme === 'topo') { // le fond OpenTopoMap des vues de mission (SOG-0300 T2), sans zone ni RTBA
    // SOG-0959 : la case des points de report y part décochée comme avant (la règle de la vue topo du vol ne s'étend pas d'elle-même aux missions, l'ergonome, 18 déc. 2026)
    const p = builtinProfile('topo', levelFt);
    return {
      ...p,
      elements: {
        ...p.elements,
        vrpPoints: false
      }
    };
  }
  if (theme === 'ifrlow') return builtinProfile('low', levelFt);
  if (theme === 'ifrhigh') return builtinProfile('high', levelFt);
  if (theme === 'transit') return builtinProfile('cam',
    levelFt); // le transit basse altitude : RTBA, réseau très basse altitude, axes de ravitaillement
  if (theme !== 'base') return builtinProfile('auto', levelFt);
  const p = MapsRender.routeProfile(0);
  return {
    ...p,
    id: 'v3-base',
    base: builtinProfile('auto', levelFt).base, // le fond de la vue IFR (SOG-0184)
    cities: false,
    zones: [],
    corridorNm: 0,
    elements: {
      ...p.elements,
      airwaysLow: false,
      airwaysHigh: false,
      navaids: false,
      fixes: false,
      vrpPoints: false,
      obstacles: false,
      mora: false,
      graticule: false,
      aerodromes: false,
      agglos: false
    }
  };
}
/** Profil d'affichage du vol : le mode courant affiné par la compagnie. */
const flightProfile = () => withRepo(builtinProfile());

// ---------------------------------------------------------------- couches
/** Familles d'espaces des couches ; « autres » : tout type hors de ces trois listes (SPEC § 6.7). Définies dans lib/aero_symbols.js
 *  (SiaAero.LAYER_GROUPS, SOG-0801), là où la règle « de la surface au plafond » les trouve dans toute coupe ; lues ici à l'usage
 *  (les fonctions de ce fichier tournent après le chargement des bibliothèques de la Carte, comme MapsRender). */
const asGroups = () => window.SiaAero.LAYER_GROUPS;
/** Cases du contenu Couches, dans l'ordre de la SPEC § 6.7 (« Autour de la route seulement » en dernier). */
const LAYER_KEYS = ['asTma', 'asDrp', 'asFir', 'asOther', 'zoneLabels', 'awLow', 'awHigh', 'awLabels', 'navaids', 'fixes', 'vrp', 'circ',
  'obstacles', 'mora', 'cities', 'graticule', 'altn', 'altnProp', 'nat', 'wind', 'atc', 'contours', 'relief', 'cov', 'corridor'
];
/** Les couches dont la ligne dit qu'elles sont masquées sous leur seuil de zoom (le relais, 23 déc. 2026) : la case → la clé de seuil (zoom_table.js) qui la coupe ;
 *  les villes, sous celui des villes moyennes (les grandes restent, les moyennes et les petites partent). */
export const ZOOM_UNDER = Object.freeze({
  awHigh: 'awHigh',
  cities: 'citiesMid'
});
/** Le groupe « Selon le vol », en fin de liste, avant « Tout remettre » (l'ergonome, 7 déc. 2026) : sept cases au plus ; une case
 *  n'est dessinée que si sa donnée est sur l'appareil (MISSION_AVAIL) ; cochées d'origine selon la famille de la mission (baseLayers).
 *  Les pélicandromes sont passés dans « Feu et secours » (SOG-1026, fire.js) : leur règle est la même, leur place seule change. */
const MISSION_KEYS = ['sigmet', 'aar'].slice(0, 7),
  MISSION_AVAIL = {
    // les SIGMET du vol, en tête (l'ergonome, 29 déc. 2026) : la case n'est là que s'ils sont lus (rien de lu : la phrase « pas encore lus »
    // sous les coupes, pas de case)
    sigmet: () => S?.sig?.state === 'ok',
    aar: () => typeof S?.ctx.aerodb?.aarTracks === 'function' // les axes : une table de la base aéronautique compilée
  };
/** Les noms des cases du groupe qui ne sont pas dans texts.js : « SIGMET », le mot de Carburant (sigmet_route.js TX.title), jamais recopié. */
const MISSION_NAMES = {
  sigmet: SIG_TX.title
};
/** Couche du contenu Couches qui commande chaque ligne de la page de réglage (une famille d'espaces : une seule case). */
export const LAYER_OF = {
  asFir: 'asFir',
  asTma: 'asTma',
  asCta: 'asTma',
  asCtr: 'asTma',
  asR: 'asDrp',
  asD: 'asDrp',
  asP: 'asDrp',
  asTsa: 'asDrp',
  asOther: 'asOther',
  zoneLabels: 'zoneLabels',
  awLow: 'awLow',
  awHigh: 'awHigh',
  awLabels: 'awLabels',
  navaids: 'navaids',
  fixes: 'fixes',
  vrp: 'vrp',
  obstacles: 'obstacles',
  mora: 'mora',
  citiesBig: 'cities',
  citiesMid: 'cities',
  citiesSmall: 'cities',
  graticule: 'graticule',
  aar: 'aar',
  pelican: 'pelican',
  pelicanNames: 'pelican',
  nat: 'nat',
  wind: 'wind',
  contours: 'contours',
  relief: 'relief'
};
/** Famille de couches d'un type d'espace. */
export const groupOf = t => Object.entries(asGroups()).find(([, l]) => l.includes(String(t || '').toUpperCase()))?.[0] || 'asOther';
/** Couches de départ d'un profil d'affichage (une famille est cochée quand le profil nomme un de ses types). */
export function layerDefaults(B) {
  const E = k => !!MapsRender.elementOf(B, k),
    zones = new Set((B.zones || []).map(z => String(z).toUpperCase()));
  return {
    corridor: +B.corridorNm > 0,
    asTma: asGroups().asTma.some(t => zones.has(t)),
    asDrp: asGroups().asDrp.some(t => zones.has(t)),
    asFir: asGroups().asFir.some(t => zones.has(t)),
    asOther: false,
    awLow: E('airwaysLow'),
    awHigh: E('airwaysHigh'),
    navaids: E('navaids'),
    fixes: E('airwaysLow') || E('airwaysHigh'),
    vrp: E('vrpPoints'),
    circ: E(
      'vrpPoints'
    ), // « Tours de piste VFR » : le défaut des points de report dans chaque vue (l'ergonome, 20 déc. 2026 ; cochée partout avant, décochée en IFR comme eux)
    obstacles: E('obstacles'),
    mora: E('mora'),
    cities: !!B.cities || E('agglos'),
    graticule: E('graticule'),
    altn: true,
    // the boxes of « Terrains » (the signs of the aerodromes): all ticked, the heliports for a helicopter only (baseLayers)
    adfHard: true,
    adfNoPaved: true,
    adfWater: true,
    adfMilPriv: true,
    adfHeli: false,
    // axes AAR et tracks NAT : d'origine en CAM seulement
    aar: B.id === 'v3-cam',
    nat: B.id === 'v3-cam',
    sigmet: true, // les SIGMET du vol : cochée d'origine (l'ergonome, 29 déc. 2026)
    pelican: false, // un vol sans mission : décochée (la carte d'une mission feu la coche, baseLayers)
    scoop: false, // SOG-1026 : la règle des pélicandromes (même public), reprise telle quelle
    hosp: false, // SOG-1026 : la règle d'« Hélistation » (cochée pour un vol en hélicoptère, baseLayers)
    atc: false, // les contrôleurs en ligne IVAO / VATSIM : éteints d'origine (SOG-0094)
    wind: true,
    // couche « Couverture » (ce que l'appareil sait donner des procédures de chaque terrain, coverage.js) : éteinte d'origine,
    // allumée par sa case seulement (V3 § 10.22, § 10.29 h)
    cov: false,
    // courbes de niveau : modes à densité VFR (VFR, Topo), de près
    contours: !!MapsRender.elementOf(B, 'vfrDensity') || !!B.layers
      ?.contours, // le profil de la vue (VFR détaillé d'une carte de mission) les veut : la case est cochée, et c'est elle qui décide (SOG-0300)
    relief: !!B.hillshade || B.base === 'otm-topo' && !!S
      .topoDown, // le relief ombré de la vue (SOG-0300 T4 : « on doit pouvoir désactiver le relief ») ; le fond de repli de la vue topographique le reprend
    zoneLabels: E('zoneLabelsShow'),
    awLabels: MapsRender.elementOf(B, 'awLabels') !== false,
    detail: 0
  };
}
/** La clef des choix gardés : le mode du vol, ou « mission » sur une carte de mission (SOG-0183 : sa Complexité est la sienne, elle ne change pas celle du vol). */
export const modeKey = () => S?.missionId ? 'mission' : viewMode();
/** Couches de départ du mode : celles du profil, puis celles que la compagnie a enregistrées (profiles[mode].layers) ; une carte de mission part de la Complexité
 *  maximale (tout ce que son profil montre, comme avant le curseur) et le curseur l'allège. */
export const baseLayers = () => ({
  ...layerDefaults(profileBase()),
  adfHeli: !!S.heliFlight,
  hosp: !!S.heliFlight,
  ...(S.missionId ? {} : S.repoProfiles?.[viewMode()]?.layers || {}),
  ...(S.missionId ? {
    detail: 4,
    // les cases « Selon le vol » de la famille de la mission (mission_view.js, missionLayers) : les axes de ravitaillement d'une
    // mission militaire (et le RTBA, des espaces ; SOG-0184 d), hors de la vue « fond seul » ; les pélicandromes d'une mission feu
    aar: !!S.mwants?.includes('aar') && S.mtheme !== 'base',
    pelican: !!S.mwants?.includes('pelican'),
    scoop: !!S.mwants?.includes('pelican')
  } : {})
});
/** Le profil dont les couches partent : celui du vol, ou la vue de la carte de mission (S.mbase, posé par mission_view). */
const profileBase = () => S.missionId && S.mbase ? S.mbase : flightProfile();
/** Couches du mode courant : celles de départ, puis les choix gardés sur cet appareil. */
export const layersNow = () => ({
  ...baseLayers(),
  ...(S.layers?.[modeKey()] || {})
});
/** Cran du curseur de Complexité du mode (−4 à +4 ; une valeur plus ancienne est ramenée dans les bornes). */
export const detailShift = () => Math.max(-4, Math.min(4, Math.round(+layersNow().detail || 0)));
/** Profil effectif du vol : celui du mode, couches appliquées (éléments, familles d'espaces, autres types, couloir) et seuils
 *  dans l'ordre : intégrés, compagnie, appareil, réglage en cours (SPEC § 6.6). */
export function effectiveProfile() {
  const B = profileBase(),
    L = layersNow(),
    P = structuredClone(B),
    E = P.elements ||= {};
  Object.assign(E, {
    airwaysLow: L.awLow,
    airwaysHigh: L.awHigh,
    navaids: L.navaids,
    fixes: L.fixes,
    vrpPoints: L.vrp,
    vfrCircuits: L.circ !== false, // un choix gardé avant la case : cochée
    obstacles: L.obstacles,
    mora: L.mora,
    graticule: L.graticule,
    agglos: L.cities && !!MapsRender.elementOf(B, 'agglos'),
    aarTracks: L.aar,
    natTracks: L.nat,
    zoneLabelsShow: L.zoneLabels,
    awLabels: L.awLabels
  });
  if (L.vrp) E.vrpLabels = true;
  P.cities = L.cities;
  P.hillshade = !!L.relief; // la case « Relief ombré » seule décide
  P.zones = Object.entries(asGroups()).filter(([g]) => L[g]).flatMap(([, l]) => l);
  P.otherZones = L.asOther; // types hors familles : ajoutés à la lecture (data.js)
  P.corridorNm = L.corridor ? +B.corridorNm || 10 : 0;
  E.zoom = {
    ...(E.zoom || {}),
    ...(S.missionId ? {} : S.layers?.[viewMode()]?.zoom || {}),
    ...(S.missionId ? {} : S.tuneZoom?.[viewMode()] || {})
  };
  if (S.missionId) P.name = S.mbaseName || P.name; // le nom de la vue, dit par la légende
  return P;
}
/** Profil refait après un changement de couche, de mode ou de réglage : données relues, carte et profil vertical redessinés. */
export function reprofile() {
  S.profile = effectiveProfile(); // le profil du vol, ou celui de la vue de la carte de mission, cases de Couches appliquées
  invalidate();
  if (S.dpanel === 'layers') fillLayers();
  dataHead(); // le titre du volet dit « autour du vol » quand la case l'est
  schedule();
  buildProfile();
}
/** La valeur d'une couche posée pour le mode courant, en mémoire seulement : retirée si elle est celle de départ. */
function poseLayer(key, value) {
  const all = S.layers ||= {},
    own = all[modeKey()] ||= {};
  if (baseLayers()[key] === value) delete own[key];
  else own[key] = value;
  if (!Object.keys(own).length) delete all[modeKey()];
}
/** Un cran du curseur pendant le glisser : la carte suit (la valeur posée, le profil refait), RIEN n'est écrit — l'écriture vient au
 *  relâcher (`change`, setLayer). L'utilisateur, 24 déc. 2026 : « Jamais rien « pendant la frappe » !!! En sortant du champ. » */
function previewLayer(key, value) {
  poseLayer(key, value);
  reprofile();
  got('tune')?.tuneVis();
}
/** Une couche changée (key null : toutes remises) : gardée par mode sur cet appareil, seulement si elle diffère de la valeur
 *  de départ ; keep : les choix sont déjà posés (page de réglage). */
export function setLayer(key, value, keep = false) {
  const all = S.layers ||= {};
  if (keep);
  else if (key == null) {
    delete all[modeKey()];
    altnSet(true); // « Tout remettre » : la couche proposée revient aussi
  } else poseLayer(key, value);
  if (key ===
    'altnProp'
  ) { // les terrains de dégagement que Carburant propose (SOG-0398) : masquée par le pilote jusqu'à la proposition suivante ; ni gardée sur l'appareil ni dans le profil d'affichage
    altnSet(!!value);
    return;
  }
  if (key === 'contours' && value) { // la case vient d'être cochée : si la vue est trop loin, l'écran le dit (une fois par coche)
    S.contoursAsked = true;
    delete S.noted.contoursFar;
  }
  saveUi();
  if (key === 'cov' || key === 'pelican' || key === 'scoop' || key === 'hosp' || key?.startsWith('adf')) {
    // la couche n'entre pas dans le profil d'affichage : ni données relues ni profil refait (les pélicandromes, les plans d'eau et les
    // hôpitaux sont lus au montage, fire.js)
    schedule();
    return got('tune')?.tuneVis();
  }
  reprofile();
  if (key === 'relief' || key == null) relief(); // le relief ombré est posé ou retiré tout de suite (SOG-0300 T4)
  got('tune')?.tuneVis();
}
/** Mode choisi : gardé sur l'appareil, profil, données, fond (style du mode, relief), profil vertical refaits. */
export async function setPreset(v) {
  S.preset = v;
  saveUi();
  const before = styleFor();
  reprofile();
  restyle(before);
}
/** Le fond suit le mode dessiné (choisi, ou l'auto résolu d'après le vol : viewMode) : style refait s'il change (relief posé à son chargement), sinon le relief seul. */
export function restyle(before) {
  if (S.map && styleFor() !== before) S.map.setStyle(styleFor()); // relief posé au chargement du style
  else relief();
  fillModes();
}

// ---------------------------------------------------------------- le contenu « Couches » de la feuille
/** HTML du contenu Couches (SPEC § 6.7) : « Autour du vol seulement » en tête, Complexité, puis les cases et « Tout remettre », le
 *  choix du vol en dernier ;
 *  sur une carte de mission, le choix seul. Construit une fois au montage, gardé (les cases gardent leur focus). */
export function layersHtml(ctx) {
  const mission = !!ctx.query?.mission,
    name = ctx.t(TX.layers);
  return `<div class="mp-layers" role="group" aria-label="${esc(name)}">
<div class="mp-layer-set mp-layer-corr"${mission ? ' hidden' : ''}>
<label class="mp-l-main"><input type="checkbox" data-layer="corridor"> <span>${esc(ctx.t(TX.layerNames.corridor))}<small class="f-muted">${esc(ctx.t(TX.corrSub))}</small></span></label>
<small class="mp-corr-why f-muted" hidden>${esc(ctx.t(TX.corrForced))}</small><small class="mp-cx-note f-muted" hidden>${esc(ctx.t(TX.cxReduced))}</small></div>
<div class="mp-layer-cx"><label class="mp-l-detail" title="${esc(ctx.t(TX.detailHelp))}">${esc(ctx.t(TX.detail))} <span class="mp-cx-end" data-cx-end="less">${esc(ctx.t(TX.cxLess))}</span><input type="range" min="-4" max="4" step="1" data-layer="detail" aria-describedby="mp-detail-help"><span class="mp-cx-end" data-cx-end="more">${esc(ctx.t(TX.cxMore))}</span></label>
<span id="mp-detail-help" class="f-muted mp-l-help">${esc(ctx.t(TX.detailHelp))}</span></div>
<div class="mp-layer-set">
<span class="mp-ad-row">${esc(ctx.t(TX.adLayer))}</span><small class="f-muted mp-ad-shut" data-ad-shut>${esc(ctx.t(TX.adShutNote))}</small><ul class="mp-ad-lg" data-ad-lg hidden></ul>
${LAYER_KEYS.filter(k => k !== 'corridor' && (k !== 'cov' || covAvail())).map(k => `<label${k === 'circ' ? ' class="mp-circ-row"' : ''}><input type="checkbox" data-layer="${k}"> ${esc(ctx.t(TX.layerNames[k]))}</label>${k === 'circ' ? '<ul class="mp-circ-lg" data-circ-lg hidden></ul>' : k === 'vrp' ? '<ul class="mp-circ-lg" data-vrp-lg hidden></ul>' : ''}${ZOOM_UNDER[k] ? `<small class="mp-l-under" id="mp-under-${k}" data-under="${k}" hidden></small>` : ''}`).join('')}
<small class="f-muted mp-xp-lg" data-xp-lg hidden><svg class="mp-xp-sign" viewBox="0 0 22 6" width="22" height="6" aria-hidden="true"><line x1="1" y1="3" x2="21" y2="3" stroke="currentColor" stroke-width="1.5" stroke-dasharray="1.5 3"/></svg><span>${esc(ctx.t(TX.xpSource))}</span></small>
${fireHtml(ctx)}
<div class="mp-layer-mission" role="group" aria-labelledby="mp-lm-title" hidden><span id="mp-lm-title" class="mp-lm-title">${esc(ctx.t(TX.byMission))}</span>
${MISSION_KEYS.map(k => `<label data-lm="${k}" hidden><input type="checkbox" data-layer="${k}"> ${esc(ctx.t(MISSION_NAMES[k] || TX.layerNames[k]))}</label>`).join('')}</div>
<button type="button" class="f-btn" data-layers-reset>${esc(ctx.t(TX.layersReset))}</button></div></div>`;
}
/** Cases et curseur du contenu selon les couches du mode ; écrits seulement s'ils changent. Le groupe « Selon le vol » ne dessine
 *  que les cases dont la donnée est sur l'appareil, et se cache sans aucune. */
/** The signs of the aerodromes under the line « Terrains » (K2857, the ergonomist, 23 Dec 2026): one row each — its box (K3558, 31 Dec 2026), a sample painted by the
 *  Map's painter (drawAerodrome) and one word at the ink of the labels (style.js .mp-ad-lg; K2934) — the surfaces from AeroDB (`surfaceWord`, form 'full'; absent, the row is
 *  left out: no word of ours in its place), the others from TX. */
const AD_LG = [
  ['hard', {
    hardLen: 1500,
    public: true
  }, 'hard'],
  ['noPaved', {
    hardLen: 0,
    public: true
  }, TX.adLgNoPaved],
  ['water', {
    water: true,
    public: true
  }, 'water'],
  ['milPriv', {
    hardLen: 0,
    public: false
  }, TX.adLgMilPriv],
  ['heli', {
    type: 'HP',
    public: true
  }, TX.adHeliKind]
];

/** The kind of an aerodrome, the row of the legend whose box shows it: read as drawAerodrome paints it (the H, the anchor, then the pale sign of a military or
 *  private field, then a known paved runway). */
const adKind = a => a.type === 'HP' ? 'heli' : a.water ? 'water' : a.state || !window.SiaAero.adPublic(a) ? 'milPriv' : a.hardLen > 0 ?
  'hard' : 'noPaved';
/** The key of the box of each row: kept with the other layers of the mode. */
const AD_BOX = Object.freeze({
  hard: 'adfHard',
  noPaved: 'adfNoPaved',
  water: 'adfWater',
  milPriv: 'adfMilPriv',
  heli: 'adfHeli'
});
/** The box « Hélistation » is ticked by default when the flight's aircraft is a helicopter: AeroDB's own rule of the flight need (`aerodb.heliportsOf`,
 *  flight_need.js layersOf), asked once per type; the answer fills the boxes and draws again. */
function heliRead() {
  const t = String(S.route?.flight?.aircraft?.type || '').trim().toUpperCase();
  if (t === (S.heliType || '')) return;
  S.heliType = t;
  Promise.resolve(t ? S.ctx.aerodb?.heliportsOf?.(t) : false).catch(() => false).then(v => {
    if (!S || S.heliType !== t || !!v === !!S.heliFlight) return;
    S.heliFlight = !!v;
    if (S.dpanel === 'layers') fillLayers();
    schedule();
  });
}
/** a → true: an aerodrome the boxes of « Terrains » hide. The flight's aerodromes (departure, arrival, alternates), the points of a mission and of the route
 *  shown (a base, a target that is an aerodrome; the ergonomist, 31 Dec 2026), the one the pilot pinned and the one consulted are never hidden. Read once per
 *  drawing. */
export function adHidden() {
  heliRead();
  const L = layersNow(),
    r = S.route?.flight?.route || {},
    own = new Set([r.dep, r.arr, ...[r.altn].flat(), S.vfrPin, ...(S.vfrKept || []), S.consult?.icao, ...(S.missionPts || []).map(p => p
        ?.id), ...(S.route
        ?.points || []).map(p => p?.id)]
      .map(k => String(k || '').toUpperCase()).filter(Boolean));
  // SOG-1026 (l'ergonome) : une hélistation d'hôpital est de « Hôpitaux » SEULEMENT, quelle que soit « Hélistation », jamais deux fois
  const hosp = hospCodes();
  return a => {
    const code = MapsRender.adCode(a);
    return !own.has(code) && (hosp.has(code) ? !L.hosp : L[AD_BOX[adKind(a)]] === false);
  };
}

function adLegendSync() {
  const ul = S.layersEl?.querySelector('[data-ad-lg]'),
    A = S.ctx?.aerodb,
    draw = window.SiaAero?.drawAerodrome;
  if (!ul || !draw) return;
  const word = w => typeof w !== 'string' ? w : typeof A?.surfaceWord === 'function' ? A.surfaceWord(w, 'full') : null,
    cap = s => s.charAt(0).toUpperCase() + s.slice(1),
    rows = AD_LG.map(([k, ad, w]) => [k, ad, word(w)]).filter(r => r[2]).map(([k, ad, w]) => [k, ad, cap(tt(w))]),
    key = `${rows.map(r => r[2]).join('|')}|${S.theme?.dark ? 1 : 0}`;
  if (ul.dataset.key === key) return;
  ul.dataset.key = key;
  ul.hidden = !rows.length;
  ul.innerHTML = rows.map(([k, , t]) =>
    `<li data-lg="${k}"><label><input type="checkbox" data-layer="${AD_BOX[k]}"><i aria-hidden="true"><canvas></canvas></i><span>${esc(t)}</span></label></li>`
  ).join('');
  const dpr = window.devicePixelRatio || 1;
  ul.querySelectorAll('canvas').forEach((cv, i) => {
    const w = 28,
      h = 16;
    cv.width = w * dpr;
    cv.height = h * dpr;
    cv.style.width = `${w}px`;
    cv.style.height = `${h}px`;
    const raw = cv.getContext('2d');
    raw.setTransform(dpr, 0, 0, dpr, 0, 0);
    // the Map's themed context (render.js themed: white → the Map's paper, a colour too dark for the night lightened): the sample is the sign seen on the Map
    const g = window.MapsRender?.themed && S.theme ? window.MapsRender.themed(raw, S.theme) : raw;
    // the size of the Map's symbol at a close zoom; the marks of an open aerodrome reach 1.45 times it (5.5 px: inside the 16 px of the line)
    draw(g, {
      ...rows[i][1],
      bearing: 45
    }, {
      x: w / 2,
      y: h / 2
    }, 5, 0);
  });
}

export function fillLayers() {
  heliRead();
  adLegendSync(); // first: its boxes are filled with the others
  const L = layersNow();
  let any = false;
  for (const lab of S.layersEl.querySelectorAll('[data-lm]')) {
    const on = !!MISSION_AVAIL[lab.dataset.lm]?.();
    any ||= on;
    if (lab.hidden === on) lab.hidden = !on;
  }
  const grp = S.layersEl.querySelector('.mp-layer-mission');
  if (grp && grp.hidden === any) grp.hidden = !any;
  for (const c of S.layersEl.querySelectorAll('input[data-layer]')) {
    if (c.type === 'range') {
      const max = String(MapsRender.DETAIL_MAX),
        v = String(detailShift());
      if (c.max !== max) {
        c.max = max;
        c.min = `-${max}`;
      }
      if (c.value !== v) c.value =
        v; // aucun chiffre écrit : « moins » et « plus » aux deux bouts disent le sens (l'ergonome, 29 déc. 2026)
      continue;
    }
    if (c.dataset.layer ===
      'altnProp'
    ) { // cochée quand une proposition existe pour l'arrivée du vol et que le pilote ne l'a pas masquée ; sans proposition : décochée et grisée
      const on = altnOn();
      if (c.checked !== on) c.checked = on;
      if (c.disabled !== !altnAvail()) c.disabled = !altnAvail();
      continue;
    }
    const v = c.dataset.layer === 'cov' ? covShown() : c.dataset.layer === 'corridor' && S.corrForced ? true : !!L[c.dataset
      .layer]; // la case de la couche dit ce qui est montré
    if (c.checked !== v) c.checked = v;
    if (c.dataset.layer === 'corridor' && c.disabled !== !!S.corrForced) c.disabled = !!S
      .corrForced; // forcée : la case l'est, sa raison écrite à côté (SOG-0246)
    if (c.dataset.layer ===
      'contours') { // sur le fond OpenTopoMap la case est grisée, sa raison dite : ce fond porte ses propres courbes (SOG-0300)
      const own = S.profile?.base === 'otm-topo' && !S.topoDown,
        lab = c.closest('label'),
        tip = own ? tt(TX.contoursOwn) : '';
      if (c.disabled !== own) c.disabled = own;
      if (lab && lab.title !== tip) lab.title = tip;
    }
    if (c.dataset.layer === 'relief') { // sur le fond OpenTopoMap le relief est dans les tuiles : la case est grisée, sa raison dite
      const own = S.profile?.base === 'otm-topo' && !S.topoDown,
        lab = c.closest('label'),
        tip = own ? tt(TX.reliefOwn) : '';
      if (c.disabled !== own) c.disabled = own;
      if (lab && lab.title !== tip) lab.title = tip;
    }
  }
  fireFill(); // « Feu et secours » : une famille sans donnée garde sa case, éteinte, et le dit (SOG-1026)
  circLegendSync(); // les lignes à échantillon sous « Points de report VFR » et « Tours de piste VFR »
  // une zone sans réseau officiel à l'écran, ses points et ses voies lus dans X-Plane (S.xpShown, posé par draw.js) : la ligne de légende le dit, sinon rien (l'ergonome, 29 déc. 2026)
  const xpLg = S.layersEl?.querySelector('[data-xp-lg]');
  if (xpLg && xpLg.hidden === !!S.xpShown) xpLg.hidden = !S.xpShown;
  // la ligne d'une couche cochée sous le seuil de son zoom (S.zoomUnder, posé par draw.js à chaque dessin) : elle suit le zoom, rien d'autre ; sa place est tenue
  // tant que la couche est cochée (§ 3.14 : le zoom ne fait jamais sauter le volet), elle n'arrive ou ne part qu'avec la coche, sous le doigt
  const under = new Set(String(S.zoomUnder || '').split(',').filter(Boolean));
  for (const u of S.layersEl.querySelectorAll('[data-under]')) {
    const k = u.dataset.under,
      on = under.has(k),
      held = !!L[k],
      txt = held ? tt(TX.zoomUnder) : '',
      box = S.layersEl.querySelector(`input[data-layer="${k}"]`);
    if (u.textContent !== txt) u.textContent = txt;
    if (u.hidden === held) u.hidden = !held;
    if (u.hasAttribute('data-off') === on) on ? u.removeAttribute('data-off') : u.setAttribute('data-off', '');
    if (box && box.hasAttribute('aria-describedby') !== on) on ? box.setAttribute('aria-describedby', u.id) : box.removeAttribute(
      'aria-describedby');
  }
  const why = S.layersEl.querySelector('.mp-corr-why'),
    note = S.layersEl.querySelector('.mp-cx-note');
  if (why && why.hidden === !!S.corrForced) why.hidden = !S.corrForced;
  const cx = !!S.cxBefore && S.cxBefore.mode === modeKey() && detailShift() === S.cxBefore.set;
  if (note && note.hidden === cx) note.hidden = !cx;
}
/** La case « Autour du vol seulement » décochée lit toute la vue : si la vue est large, la Complexité descend d'un coup au cran que sa largeur permet (un cran par doublement au-delà de 300 NM :
 *  600 NM −1, 1 200 NM −2, 2 400 NM −3, au-delà −4), jamais plus haut que ce qu'elle était ; une ligne le dit sous la case ; recochée, la Complexité d'avant revient — sauf si le curseur a été
 *  touché depuis (son réglage gagne). Une carte de mission garde sa Complexité (SOG-0183). SOG-0246. */
export const cxCap = w => -Math.max(0, Math.min(4, Math.ceil(Math.log2(Math.max(1, w) / 300))));

function corridorSwitch(on) {
  if (on) {
    const b = S.cxBefore;
    S.cxBefore = null;
    if (b && b.mode === modeKey() && detailShift() === b.set) setLayer('detail', b.value);
    return setLayer('corridor', true);
  }
  setLayer('corridor', false);
  S.cxBefore = null;
  const bd = S.map?.getBounds?.(),
    w = bd ? widthNm({
      w: bd.getWest(),
      e: bd.getEast(),
      s: bd.getSouth(),
      n: bd.getNorth()
    }) : 0,
    cur = detailShift(),
    cap = cxCap(w);
  if (!S.missionId && cap < 0 && cur > cap) {
    S.cxBefore = {
      mode: modeKey(),
      value: cur,
      set: cap
    };
    setLayer('detail', cap);
  }
  fillLayers();
}
/** Contenu Couches ouvert dans la feuille (ou fermé) : titre « Couches · <vol> », la croix ramène le profil ; le bouton de la
 *  colonne de gauche est pressé tant qu'il est ouvert. Un seul contenu à la fois : un terrain épinglé est relâché, et le second
 *  clic sur « Couches » le rend, avec sa procédure affichée (SOG-0946 : « clic sur couches pour fermer les couches… le volet se ferme ») —
 *  le même retour que la sortie d'une consultation (choose.js consultEnd) ; sans rien avant, le volet se ferme. */
export function toggleLayers(open = S.dpanel !== 'layers') {
  if (open) clearSel(); // l'espace choisi sur le profil ne reste pas sous le volet des couches (SOG-0192)
  if (!open) {
    const back = S.layersBack;
    S.layersBack = null;
    endData('layers');
    if (back && !S.vfrPin && !S.dpanel) {
      consultSet(back.consult); // d'abord : la fiche qui revient la nomme
      S.vfrZoomed = back.pin.icao; // la fiche revient sans recadrer la vue
      pinAd(back.pin, back.focus);
    }
    return;
  }
  if (S.dpanel === 'layers') return;
  S.layersBack = S.vfrPin && S.vfrCard && S.dpanel === 'ad' ? {
    pin: {
      icao: S.vfrPin,
      name: S.vfrCard.name,
      lat: S.vfrCard.lat,
      lon: S.vfrCard.lon
    },
    focus: S.vfrCard.focus || null,
    consult: S.consult && S.consult.icao === S.vfrPin ? S.consult : null
  } : null;
  releaseAd();
  fillLayers();
  const name = tt(TX
    .layers
  ); // un onglet, un rôle : les éléments affichés ; le choix de la mission, de sa carte et de sa vue est dans la fenêtre de la mission (SOG-0185 c)
  openData('layers', 'layers', name, (w, h, el) => {
    if (S.layersEl.parentNode !== el) el.replaceChildren(S.layersEl);
  }, name);
}
/** Gestes du contenu Couches : une case au changement ; le curseur du Détail : la carte suit chaque cran (previewLayer, rien
 *  d'écrit), la valeur écrite UNE fois au relâcher (`change` : le doigt levé, ou une touche flèche) ; « Tout remettre ». */
export function layersEvents() {
  S.layersEl.addEventListener('change', e => {
    const c = e.target.closest('input[data-layer]');
    if (!c) return;
    if (c.type === 'range') {
      setLayer(c.dataset.layer, Math.round(+c.value));
      fillLayers();
    } else if (c.dataset.layer === 'corridor') corridorSwitch(c.checked);
    else {
      setLayer(c.dataset.layer, c.checked);
      if (c.closest('.mp-layer-fire')) fireFill(); // « Feu et secours » : la légende d'une famille suit sa case (SOG-1026)
    }
  });
  S.layersEl.addEventListener('input', e => {
    const c = e.target.closest('input[type="range"][data-layer]');
    if (c) {
      S.cxBefore = null; // le curseur a été touché : son réglage gagne
      previewLayer(c.dataset.layer, Math.round(+c.value));
      fillLayers();
    }
  });
  S.layersEl.addEventListener('click', e => {
    if (e.target.closest('[data-layers-reset]')) setLayer(null);
  });
}

// ---------------------------------------------------------------- le panneau des modes (couche de superposition)
/** HTML du panneau des modes : six boutons icône, le mode courant pressé. */
export const modesHtml = ctx => `<div id="mp-mode-opts" class="mp-mode-opts" role="group" aria-label="${esc(ctx.t(TX.modes))}" hidden>${MODES.map(([k, icon, cls]) => `<button type="button" class="mp-choice${cls}" data-mode="${k}" aria-pressed="false" aria-label="${esc(modeTitle(ctx, k))}" title="${esc(modeTitle(ctx, k))}">${icon}</button>`).join('')}</div>`;
/** Bouton du mode (icône du mode courant, son nom) et choix pressé ; écrit seulement ce qui change. */
export function fillModes() {
  const icon = (MODES.find(m => m[0] === S.preset) || MODES[0])[1];
  if (S.modeBtn.innerHTML !== icon) S.modeBtn.innerHTML = icon;
  setLabel(S.modeBtn, tt(TX.pair, {
    a: tt(TX.preset),
    b: tt(TX.modeHelp[S.preset] || TX.modeHelp.auto)
  }));
  if (S.modeBtn.classList.contains('mp-mil') !== (S.preset === 'cam')) S.modeBtn.classList.toggle('mp-mil');
  for (const b of S.modeOpts.querySelectorAll('[data-mode]')) setPressed(b, b.dataset.mode === S.preset);
}
/** Panneau des modes ouvert ou fermé : à gauche du bouton du mode, à sa hauteur, placé à l'ouverture (la colonne a pu passer
 *  sur deux, la carte être basse) dans la couche de superposition, qui a la taille de la carte. */
export function toggleModes(open = S.modeOpts.hidden) {
  if (S.modeOpts.hidden === !open) return;
  if (open) {
    hideTips(); // le panneau des modes remplace l'infobulle de la carte (SOG-0192)
    clearSel();
  }
  S.modeOpts.hidden = !open;
  S.modeBtn.setAttribute('aria-expanded', String(open));
  if (!open) return;
  const b = S.modeBtn.getBoundingClientRect(),
    r = (S.modeOpts.offsetParent || S.box).getBoundingClientRect(),
    h = S.modeOpts.offsetHeight,
    right = Math.round(r.right - b.left + 8);
  S.modeOpts.style.right = `${right}px`;
  S.modeOpts.style.maxWidth = `${Math.max(120, Math.round(r.width - right - 8))}px`;
  S.modeOpts.style.top = `${Math.round(Math.max(8, Math.min(b.top - r.top, r.height - h - 8)))}px`;
}
/** Panneau des modes fermé (un autre geste de la carte ou de la feuille). */
export function closePanels() {
  if (S.modeOpts && !S.modeOpts.hidden) toggleModes(false);
}
