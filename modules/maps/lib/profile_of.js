// V3 maps — le profil d'affichage d'un vol, PUR (SOG-1024 lot 1, l'ergonome, 2 janv. 2027 : « OUI à l'extraction, NON à la copie ») : le profil intégré
// d'un mode, affiné par la compagnie, puis les cases de Couches du pilote. Sorti de layers.js, qui l'appelle avec l'état de la Carte (S) : la Carte ne
// change ni d'un pixel ni d'une requête ; la carte imprimée (lib/map_embed.js) l'appelle avec ce que l'appareil a gardé (cache/maps/ui.json) et les
// profils de la compagnie (airline/map_profiles.json), sans que la Carte soit ouverte. Aucun état à soi, aucune lecture de la page ni du stockage ;
// window.MapsRender, window.SiaAero et window.MAPS_PROFILES sont chargés avant tout appel (les bibliothèques de la Carte, screen.js loadLibs ou
// map_embed.js loadEmbed).
//   import { VFR_MODES, modeOf, repoZoom, withRepo, zoomDefaults, modeProfile, builtinProfile, layerDefaults, applyLayers, flightLayers,
//     printProfile } from './lib/profile_of.js';

import {
  ZOOM_IFR,
  ZOOM_VFR
} from '../zoom_table.js'; // les seuils de départ : une table, lue aussi par l'aide de calage de Cartes (paint_aids.js)
import {
  UPPER_BAND_FT
} from '../../../frame/lib/current_flight.js'; // la coupe du FL195, une seule valeur (K3339)

import {
  VFR_MODES,
  modeOf
} from '../state.js'; // la famille VFR et la règle du mode de la vue : celles de la Carte (state.js est léger, sans état lu ici)
export {
  VFR_MODES,
  modeOf
};
/** Familles d'espaces des couches (SiaAero.LAYER_GROUPS, lib/aero_symbols.js). */
const asGroups = () => window.SiaAero.LAYER_GROUPS;

/** Familles de modes pour les seuils de la compagnie (repoZoom). */
const IFR_MODES = ['auto', 'low', 'high', 'cam'];

/** Seuils de zoom que la compagnie (repo : ses profils, airline/map_profiles.json profiles) a réglés pour un mode : { zoom, from } (from : le mode dont ils viennent) ; un mode jamais
 *  réglé reprend ceux d'un autre mode de sa famille, puis, pour un mode IFR, ceux de la famille VFR ; null : rien de réglé. */
export function repoZoom(repo, mode) {
  const P = repo,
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
export function withRepo(B, repo, mode) {
  const own = repo?.[mode],
    zoom = repoZoom(repo, mode)?.zoom;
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
export function modeProfile(mode, levelFt) {
  if (mode === 'vfr') {
    // VFR détaillé du studio sur fond topographique, plus les balises, la densité VFR et les FIR (vues de loin)
    const p = structuredClone(window.MAPS_PROFILES.find(x => x.id === 'vfr-detail') || window.MapsRender.routeProfile(0));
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
    const p = window.MapsRender.routeProfile(0);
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
    const p = window.MapsRender.routeProfile(levelFt);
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
  return window.MapsRender.routeProfile(mode === 'low' ? 5000 : mode === 'high' ? 30000 : levelFt);
}
/** Profil intégré du mode courant, seuils de départ compris. */
export function builtinProfile(mode, levelFt) {
  const p = modeProfile(mode, levelFt);
  return {
    ...p,
    elements: {
      ...(p.elements || {}),
      zoom: zoomDefaults(mode)
    }
  };
}
/** Couches de départ d'un profil d'affichage (une famille est cochée quand le profil nomme un de ses types). */
export function layerDefaults(B, topoDown = false) {
  const E = k => !!window.MapsRender.elementOf(B, k),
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
    contours: !!window.MapsRender.elementOf(B, 'vfrDensity') || !!B.layers
      ?.contours, // le profil de la vue (VFR détaillé d'une carte de mission) les veut : la case est cochée, et c'est elle qui décide (SOG-0300)
    relief: !!B.hillshade || B.base === 'otm-topo' && !!
      topoDown, // le relief ombré de la vue (SOG-0300 T4 : « on doit pouvoir désactiver le relief ») ; le fond de repli de la vue topographique le reprend
    zoneLabels: E('zoneLabelsShow'),
    awLabels: window.MapsRender.elementOf(B, 'awLabels') !== false,
    detail: 0
  };
}
/** Profil effectif : B, couches L appliquées (éléments, familles d'espaces, autres types, couloir), seuils zoom par-dessus ceux du profil. */
export function applyLayers(B, L, zoom = {}) {
  const P = structuredClone(B),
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
    agglos: L.cities && !!window.MapsRender.elementOf(B, 'agglos'),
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
    ...zoom
  };
  return P;
}

/** Couches de départ d'un vol (pas d'une carte de mission) pour le mode : celles du profil B, l'hélicoptère (heli : la règle d'AeroDB, layers.js heliRead),
 *  puis celles que la compagnie a enregistrées pour le mode (repo[mode].layers). */
export const flightLayers = (B, {
  repo,
  mode,
  heli = false,
  topoDown = false
} = {}) => ({
  ...layerDefaults(B, topoDown),
  adfHeli: !!heli,
  hosp: !!heli,
  ...(repo?.[mode]?.layers || {})
});
/** Le profil effectif d'un vol tel que la Carte le dessinerait, sans la Carte : ui (cache/maps/ui.json de l'appareil : preset, layers), repo (les profils
 *  de la compagnie), rules et levelFt (le vol), heli. Rend { profile, layers, mode } : layers (les cases) sert aussi aux cases des terrains. Une entrée
 *  illisible prend la valeur de départ (le mode « auto », aucune case gardée). */
export function printProfile({
  ui,
  repo,
  rules,
  levelFt = 0,
  heli = false
} = {}) {
  const PRESETS = ['auto', 'low', 'high', 'vfr', 'topo', 'cam'],
    preset = PRESETS.includes(ui?.preset) ? ui.preset : 'auto',
    mode = modeOf(preset, rules),
    rp = repo && typeof repo === 'object' ? repo : null,
    B = withRepo(builtinProfile(mode, +levelFt || 0), rp, mode),
    own = ui?.layers?.[mode] && typeof ui.layers[mode] === 'object' ? ui.layers[mode] : {},
    L = {
      ...flightLayers(B, {
        repo: rp,
        mode,
        heli
      }),
      ...own
    };
  return {
    profile: applyLayers(B, L, own.zoom && typeof own.zoom === 'object' ? own.zoom : {}),
    layers: L,
    mode
  };
}
