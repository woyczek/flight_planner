// V3 data — l'aide de calage de Maintenance › Cartes : sous la planche, en transparence, les points de la base utiles au genre de la carte
// (les aides radio et les points nommés de l'emprise, le tracé des procédures du terrain), pour que le pilote glisse la planche jusqu'à ce que
// ses points tombent sur ceux de la base. Aucun outil d'ancrage. Ce fichier lit la base (ctx.aerodb) et choisit ; le DESSIN est celui de la
// Carte (modules/maps/paint_aids.js, à Features : paintAids, procTraces et AID_LAYERS), branché ici par usePainter — pas de copie. Sans lui, rien
// n'est dessiné et l'écran le dit.
// Quatre calques, chacun avec sa case dans la légende, dans l'ordre et avec l'état de départ de AID_LAYERS (le contrat de la Carte) : « Aides radio et
// points », « Procédures du terrain », « Espaces aériens » (contours, sans remplissage), « Routes » (les voies) ; les trois premiers sont allumés au
// départ, les routes éteintes. Les PISTES du terrain sont dessinées d'office, sans case. Un calque que la base ne garnit pas n'existe pas (ni trait,
// ni case).

import {
  tableKind,
  drawnThresholds
} from './planches_model.js';

let painter =
  null; // le module de la Carte : { paintAids(ctx, toC, opts) → { navs, points, … }, procTraces(rec, legs) → { parts }, AID_LAYERS }

/** L'état des calques : clé → allumé (le départ vient de la Carte ; les repères VFR, à la page, sont allumés) ; le choix du pilote reste d'une carte à l'autre. */
const ON = {
  vfr: true,
  hands: true, // la main du tour de piste lue sur la VAC (SOG-0958), peinte par le peintre de la Carte
  traces: true, // les tracés relus de la carte (planches_traces.js)
  unreviewed: true // les tracés trouvés par le lecteur, non relus
};

/** Ce que l'aide montre sous chaque genre de carte, à UN endroit : les calques à case, dans l'ordre de la légende. Les pistes (ou la FATO) sont dessinées d'office,
 *  sans case. Une VAC n'a pas de calque de procédures (elle n'a pas de genre de procédure) ni de routes ; une carte de sol a ses pistes et le sol du terrain
 *  (les voies de circulation, les aires, les points d'attente), peint par le peintre du sol de la Carte. */
const INSTRUMENT = ['aids', 'procedures', 'airspaces', 'airways'],
  VISUAL = ['vfr', 'hands', 'aids', 'airspaces'],
  GROUND = ['ground'];
export const LAYERS_BY_KIND = Object.freeze({
  VAC: VISUAL,
  VACH: VISUAL,
  IAC: INSTRUMENT,
  SID: INSTRUMENT,
  STAR: INSTRUMENT,
  ADC: GROUND,
  APDC: GROUND,
  GMC: GROUND
});

/** Brancher le peintre commun (modules/maps/paint_aids.js, tel quel : `usePainter(await import(...))`) ; autre chose le débranche. */
export const usePainter = p => {
  painter = p && typeof p.paintAids === 'function' && typeof p.procTraces === 'function' ? p : null;
  for (const [k, on] of painter?.AID_LAYERS || [])
    if (!(k in ON)) ON[k] = !!on;
};
export const canPaint = () => !!painter;

/** Les scripts classiques que le peintre de la Carte lit, dans l'ordre : [variable globale (chemin pointé), fichier du module de la Carte]. */
const LIBS = [
  ['SogVlimit', '../../frame/lib/vlimit.js'],
  ['SiaAero', '../maps/lib/aero_symbols.js'],
  ['MapsRender', '../maps/render.js'],
  ['MapsRender.parts.airspace', '../maps/render_airspace.js'],
  ['MapsRender.parts.route',
    '../maps/render_route.js'
  ] // render.js l'appelle (routeLabels) même pour une aide sans route : sans lui, tout tombe
];
let loading = null;

/** Brancher le peintre de la Carte la première fois qu'il sert : ses scripts (render.js, render_airspace.js, lib/aero_symbols.js), puis son module ;
 *  vrai quand il est prêt (déjà branché, ou chargé). Un échec se retente à la carte suivante. */
export function ensurePainter() {
  if (painter) return Promise.resolve(true);
  loading ??= (async () => {
    try {
      for (const [glob, file] of LIBS)
        if (!glob.split('.').reduce((o, k) => o?.[k], window)) await import(new URL(`${file}?v=0`, import.meta.url).href);
      usePainter(await import(new URL('../maps/paint_aids.js?v=0', import.meta.url).href));
    } catch {
      painter = null;
    }
    if (!painter) loading = null;
    return !!painter;
  })();
  return loading;
}

// le peintre des flèches de main de la Carte (modules/maps/circuits.js, SOG-0958 bis : sans l'état de la Carte) : { handArrows, drawHandArrows } ; absent, pas de calque
let hands = null,
  handsLoading = null,
  inkOf = null; // l'encre d'une famille (trace_paint.js traceColor : la table des tracés, celle des flèches de la Carte)

/** Charger le peintre des mains la première fois qu'il sert ; vrai quand il est prêt. Un échec ne casse rien : le calque n'existe pas, et se retente à la carte suivante. */
function ensureHands() {
  if (hands) return Promise.resolve(true);
  handsLoading ??= import(new URL('../maps/circuits.js?v=0', import.meta.url).href).then(async m => {
    hands = typeof m.handArrows === 'function' && typeof m.drawHandArrows === 'function' ? m : null;
    // l'échantillon de la légende suit la famille de la flèche : sans la table des encres, il garde l'encre de l'avion
    inkOf = await import(new URL('../maps/lib/trace_paint.js?v=0', import.meta.url).href).then(p => typeof p.traceColor ===
      'function' ? p.traceColor : null, () => null);
    return !!hands;
  }, () => false).then(ok => {
    if (!ok) handsLoading = null;
    return ok;
  });
  return handsLoading;
}

/** Les flèches de main de la carte, sans les dessiner : la liste du peintre, avec une projection qui ne sert qu'à savoir qu'il y en a (le calque existe ou non). La seule
 *  donnée du peintre est celle de la VAC lue et des seuils que CET écran dessine : sans piste dessinée, aucune flèche. */
const handsOf = (icao, given, runways) => {
  try {
    return hands.handArrows(icao, (lat, lon) => ({
      x: lon * 1e4,
      y: -lat * 1e4
    }), runways, given) || [];
  } catch {
    return [];
  }
};

/** Les calques et ce que la base en a donné (data.<clé>) : un calque vide n'existe pas. */
const FILLED = {
  vfr: d => d.vfr.length,
  hands: d => d.hands?.length || 0,
  aids: d => d.navaids.length + d.points.length,
  procedures: d => d.procedures.length,
  airspaces: d => d.airspaces.length,
  airways: d => d.airways.length,
  ground: d => d.ground?.items?.length || 0
};

/** Les mots du calque « sol », ceux de la Carte (son nom en quatre langues, l'attribution d'OpenStreetMap), ou null tant que le peintre n'est pas là. */
export const groundWords = () => painter?.GROUND_WORDS || null;

/** Allumer ou éteindre un calque (le choix du pilote reste d'une carte à l'autre). */
export const shows = k => ON[k] !== false;
export const setLayer = (k, on) => {
  if (k in ON) ON[k] = !!on;
  if (k === 'procedures') procTouched = true;
};

/** Les procédures du terrain : ce que la page en dit. `linked` : les identifiants des fiches que l'index relie à la page (card.links, AeroDB), jamais un nom
 *  deviné ici. Le choix « De cette carte » | « Toutes » et la case, tant que le pilote n'y a pas touché, partent de ce que l'index sait de CETTE carte. */
let procTouched = false,
  procMode = 'card'; // 'card' : celles de la carte ; 'all' : toutes celles du terrain (le choix du pilote reste d'une carte à l'autre)
export const hasLinked = data => !!data?.procedures?.some(p => data.linked?.includes(p.id));
const linkedProcs = data => data.procedures.filter(p => data.linked?.includes(p.id));
/** La case « procédures » : le choix du pilote une fois fait ; au départ, allumée seulement quand l'index relie une procédure à la page (sinon la légende le dit). */
export const procOn = data => procTouched ? ON.procedures : hasLinked(data);
export const getProcMode = () => procMode;
export const setProcMode = m => {
  if (m === 'card' || m === 'all') procMode = m;
};
/** Les procédures à peindre : celles de la carte quand l'index en relie et que le choix est « De cette carte », sinon toutes celles lues pour le terrain. */
// numérotées 1, 2… dans l'ordre montré : la première a toujours la première teinte de la palette de la Carte, celle de la pastille de la légende
const shownProcs = data => (hasLinked(data) && procMode === 'card' ? linkedProcs(data) : data.procedures).map((p, i) => ({
  ...p,
  n: i + 1
}));

/** Les calques qui existent pour cette aide, dans l'ordre de la table du genre : [[clé, allumé]] ; un calque que la base ne garnit pas n'est pas listé
 *  (rien à faire = pas dessiné). */
export const layersOf = data => !painter || !data || data.note ? [] : data.layers.filter(k => FILLED[k](data) > 0).map(k => [k, k ===
  'procedures' ? procOn(data) : ON[k]
]);

/** Le genre de procédure d'une carte, ou null (une VAC n'en a pas). */
export const procKindOf = card => ({
  SID: 'SID',
  STAR: 'STAR',
  IAC: 'APP'
})[card.kind] ?? null;

/** L'emprise [ouest, sud, est, nord] des points donnés, élargie d'un quart de sa taille (les points de la base autour de la planche). */
export function boxAround(points) {
  const lons = points.map(p => p[0]),
    lats = points.map(p => p[1]),
    w = Math.min(...lons),
    e = Math.max(...lons),
    s = Math.min(...lats),
    n = Math.max(...lats),
    dx = (e - w) / 4,
    dy = (n - s) / 4;
  return [w - dx, s - dy, e + dx, n + dy];
}

const finite = p => Number.isFinite(p?.lat) && Number.isFinite(p?.lon);

/** Sous une carte de sol : le sol du terrain tel que CE poste le garde (aucune lecture au réseau d'ici) et les pistes. Un sol absent laisse son calque écrit,
 *  éteint : la page le dit, sans phrase sur les points de la base. */
async function readGround(A, card, out) {
  const ask = fn => Promise.resolve().then(fn).catch(() => null),
    [ground, runways, list] = await Promise.all([ask(() => A.ground?.(card.icao)), ask(() => A.runways?.(card.icao)), ask(() => A
      .aerodromes?.({
        icao: card.icao
      }))]),
    ad = list?.[0];
  return {
    ...out,
    // la position du terrain selon la BASE (jamais le calage jugé ici) : pour ouvrir la Carte sur ce terrain
    place: ad && finite(ad) ? {
      lat: ad.lat,
      lon: ad.lon
    } : null,
    ground: ground || null,
    runways: Array.isArray(runways) ? runways.filter(finite) : []
  };
}

/** Ce que la base donne pour aider à caler une carte posée sur `corners` : { layers, navaids, points, procedures: [{ id, parts, points, n, dash }], linked : les identifiants des procédures que l'index relie à la page, vfr, note, noPosition }.
 *  `note` ('' | 'noAirfield' | 'noPainter' | 'none' | 'unread') est la phrase vraie quand il n'y a rien à montrer ; `noPosition` : une carte à vue dont le terrain
 *  n'a pas de position dans la base (ni piste ni FATO, les autres calques restent). Un genre sans calque (cartes de sol, autres) rend null. */
export async function readAids(A, card, corners) {
  const layers = LAYERS_BY_KIND[tableKind(card)];
  if (!layers?.length) return null;
  const kind = procKindOf(card),
    visual = !kind;
  const out = {
    layers,
    vfr: [],
    hands: [],
    icao: card.icao,
    noPosition: false,
    navaids: [],
    points: [],
    procedures: [],
    linked: (Array.isArray(card.links) ? card.links : []).map(x => x?.id).filter(id => typeof id === 'string'),
    airspaces: [],
    airways: [],
    runways: [],
    ground: null,
    place: null,
    magVar: null,
    note: ''
  };
  if (!await ensurePainter()) return {
    ...out,
    note: 'noPainter'
  };
  if (layers.includes('ground')) return readGround(A, card, out);
  const ask = fn => Promise.resolve().then(fn).catch(() => null),
    known = typeof A?.aerodromes === 'function' ? await ask(() => A.aerodromes({
      icao: card.icao
    })) : null;
  if (!Array.isArray(known)) return {
    ...out,
    note: 'unread'
  };
  if (!known.length && !visual) return {
    ...out,
    note: 'noAirfield'
  };
  // une carte à vue se cale aussi sur les points et les espaces de son emprise : sans position du terrain, seule la piste (la FATO) manque, et c'est dit
  out.noPosition = visual && !finite(known[0]);
  const bbox = boxAround(corners),
    // une fonction que la base n'a pas : rien à lire ; une lecture qui échoue : la phrase « unread » (jamais un calque absent sans le dire)
    read = (fn, none = []) => typeof fn === 'function' ? ask(fn) : none,
    [navaids, points, procs, zones, ways, runways, vfr, vac, reviewed] = await Promise.all([
      read(A.navaids && (() => A.navaids({
        bbox
      }))),
      read(A.points && (() => A.points({
        bbox
      }))),
      read(kind && A.procedures && (() => A.procedures(card.icao, card.runway ? {
        kind,
        runway: card.runway
      } : {
        kind
      }))),
      read(A.airspaces && (() => A.airspaces({
        bbox
      }))),
      read(!visual && A.airways && (() => A.airways({
        bbox
      }))),
      read(A.runways && (() => A.runways(card.icao))),
      // les repères VFR (dessinés par le volet) : ici pour savoir si le calque existe
      visual && typeof A.vfrRoutes === 'function' ? ask(() => A.vfrRoutes(card.icao)) : null,
      // la VAC lue (la main du tour de piste) et les tracés relus qui nomment une main : la réponse brute, que le peintre relit par les gardes de la Carte
      visual && typeof A.vacCircuits === 'function' ? ask(() => A.vacCircuits(card.icao)) : null,
      visual && typeof A.vacTraces === 'function' ? ask(() => A.vacTraces(card.icao)) : null
    ]);
  if (![navaids, points, procs, zones, ways, runways].every(Array.isArray)) return {
    ...out,
    note: 'unread'
  };
  out.vfr = (Array.isArray(vfr?.points) ? vfr.points : []).filter(p => finite(p) && p.origin ===
    'published'); // les autres sont avec les tracés lus
  out.navaids = navaids.filter(finite);
  out.points = points.filter(finite);
  // le découpage en morceaux est celui de la Carte (procTraces) : aucun trait ne relie deux morceaux, le trou d'un point sans position reste visible ;
  // ses points placés (le rond et le nom, de quoi caler) sont gardés avec le tracé, et `n` est le NUMÉRO de la teinte de la procédure (rang dans la liste lue :
  // le peintre le lit comme un nombre, un nom les peindrait toutes de la première teinte)
  try {
    out.procedures = procs.map((rec, i) => {
      const traced = painter.procTraces(rec, rec.points);
      return {
        id: rec.id,
        parts: (traced?.parts ?? []).map(part => part.filter(finite)).filter(part => part.length),
        points: (traced?.points ?? []).filter(finite),
        n: i + 1,
        dash: false
      };
    }).filter(p => p.parts.length);
  } catch {
    return {
      ...out,
      procedures: [],
      note: 'noPainter'
    };
  }
  out.airspaces = zones;
  out.airways = ways;
  out.runways = runways.filter(finite);
  // la main du tour de piste : seulement à côté d'une piste que l'écran dessine (ses deux seuils), sous une carte à vue, et quand le peintre de la Carte est là
  if (visual && vac && await ensureHands()) {
    out.handsGiven = {
      vac,
      read: reviewed
    };
    out.drawnRunways = drawnThresholds(out.runways);
    out.hands = handsOf(card.icao, out.handsGiven, out.drawnRunways);
  }
  out.magVar = Number.isFinite(known[0]?.magVar) ? known[0].magVar : null;
  if (!layersOf(out).length) out.note = 'none';
  return out;
}

/** Les encres des flèches de main d'une carte, une par famille présente (l'avion d'abord, puis l'hélicoptère), celles que le peintre de la Carte leur donne : l'échantillon
 *  de la légende les montre (une VACH : l'encre de l'hélicoptère). Vide sans flèche. */
export function handInks(data) {
  const families = [...new Set((data?.hands || []).map(h => h.family === 'rotary' ? 'rotary' : 'fixed'))].sort();
  return families.map(f => inkOf ? inkOf(f, false) : '#111111');
}

/** Les flèches de main du tour de piste (le peintre de la Carte, `drawHandArrows`) : à côté des pistes que l'écran dessine, à l'encre de leur famille, sur un liseré
 *  du fond ; la case du calque les éteint. Une erreur du peintre ne casse jamais l'écran : les flèches ne sont pas dessinées. */
export function paintHands(ctx, toC, data, theme) {
  if (!hands || !data || data.note || !data.hands?.length || !shows('hands')) return;
  try {
    hands.drawHandArrows(ctx, toC, data.icao, data.drawnRunways, {
      ...data.handsGiven,
      theme
    });
  } catch {
    // aucune flèche : le reste de l'aide est déjà dessiné
  }
}

/** Peindre l'aide sous les tracés avec le peintre de la Carte (un seul appel : il dessine du fond vers le dessus les espaces, les voies, les aides radio
 *  et les points, les pistes d'office, puis les procédures) ; un calque éteint n'est pas dessiné. `bbox` : la vue de la carte [ouest, sud, est, nord].
 *  Rend ce que le peintre a posé { navs, points, … }, ou null. */
export function paintAids(ctx, toC, data, size, dark = false, bbox = null) {
  if (!painter || !data || data.note) return null;
  // une erreur du peintre de la Carte ne casse jamais l'écran : l'aide se retire et la phrase « ne peuvent pas encore être dessinés » prend sa place
  try {
    return painter.paintAids(ctx, toC, {
      W: size.w,
      H: size.h,
      bbox: bbox || boxAround(data.navaids.concat(data.points, data.runways).map(p => [p.lon, p.lat])),
      navaids: data.navaids,
      points: data.points,
      airspaces: data.airspaces,
      airways: data.airways,
      runways: data.runways,
      ground: data.ground,
      magVar: data.magVar,
      procedures: shownProcs(data),
      // un calque hors de la table du genre ne se dessine jamais (le peintre allume de lui-même ceux qu'on ne nomme pas)
      layers: Object.fromEntries((painter.AID_LAYERS || []).map(([k]) => [k, data.layers.includes(k) && (k === 'procedures' ? procOn(
        data) : ON[k])])),
      dark,
      scale: 1,
      // SOG-0954 : sous la planche, un point de procédure dessiné a son nom — la place libre, sinon les places de la Carte (tagBoxes), sinon la première ; jamais retiré
      names: 'always'
    });
  } catch {
    data.note = 'noPainter';
    return null;
  }
}
