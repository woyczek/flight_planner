// V3 maps — ce que la Carte lit (modules/maps/SPEC.md § 2.1, § 5, § 6.8) : le vol courant (points, niveau, dégagement), les
// données aéronautiques d'aerodb pour l'emprise utile (couloir de la route, vue rapprochée), les réglages de l'appareil et
// de la compagnie ; la vue vivante (chaque écriture du vol redessine, une version plus ancienne n'est jamais reprise).

import {
  S,
  keep,
  tt,
  flightPath,
  flownPts,
  viewMode
} from './state.js';
import {
  START_VIEW
} from './lib/map_base.js';
import {
  xplaneFor
} from './xplane.js'; // les points et les voies de X-Plane d'une zone sans réseau officiel (le poste seulement)
import {
  TX
} from './texts.js';
import {
  wrapLon,
  nearLon,
  unwrapLons
} from '../../frame/lib/geo.js';
import {
  expandedPath,
  flownPath,
  loadProcedures,
  proceduresOf,
  routeBase
} from '../../frame/lib/current_flight.js';
import {
  effectiveProfile,
  groupOf,
  restyle
} from './layers.js';
import {
  schedule,
  projNow
} from './draw.js';
import {
  status,
  header,
  showBox,
  frameFlight,
  flightSig,
  styleFor
} from './screen.js';
import {
  progressUpdate,
  progressOnly,
  sameRoute
} from './flight_time.js';
import {
  buildProfile,
  sigRefresh
} from './profile_view.js';
import {
  clockKey
} from './sigmet_coupe.js';
import {
  viewFlight
} from './view_state.js';
import {
  syncView,
  legendSync
} from './sheet_view.js';
import {
  wantRunways,
  flightProcName
} from './procs.js';
import {
  followMission,
  gainMission
} from './mission_view.js';
import {
  altnPoints
} from './altn.js';
import {
  text as safeText
} from './lib/safe_text.js';
import {
  isCode
} from '../../frame/lib/adnames.js';

// ---------------------------------------------------------------- vol
/** Le vol courant lu : { flight, points, altn, levelFt, updated }. Le dégagement vient d'aerodb, sans être attendu : sa
 *  position trouvée est gardée, puis le vol est redessiné une fois. */
async function readFlight() {
  const f = (await S.ctx.data.get(flightPath()).catch(() => null)) || null;
  if (!S) return null; // la Carte a été quittée pendant la lecture
  const xp = xpResolve(f), // les points { id, local: 'xplane' } sans position : retrouvés sur ce poste, ou inconnus (SOG-0420)
    line = pointsOf(xp.geo).length ? null : directLine(
      f), // un vol sans points de route : la ligne droite départ → arrivée (la Carte lit, Carburant calcule)
    pts = line || pointsOf(xp.geo);
  xpLook(f);
  let altn = null;
  if (f?.route?.altn && pts.length && S.ctx.aerodb) {
    const id = f.route.altn,
      known = S.altnPos ||= new Map();
    if (!known.has(id)) {
      known.set(id, null);
      S.ctx.aerodb.coords(id).catch(() => null).then(c => {
        if (!S || !c) return;
        known.set(id, c);
        applyFlight(true);
      });
    }
    const c = known.get(id);
    // même côté de la ligne de changement de date que l'arrivée (le dégagement est dessiné à la suite de la route)
    if (c) altn = {
      id,
      lat: c.lat,
      lon: nearLon(c.lon, pts[pts.length - 1].lon)
    };
  }
  return {
    direct: !!line, // la route n'est que le départ et l'arrivée du vol, tirés en ligne droite : la Carte le dit (status)
    flight: line ? {
      ...xp.geo,
      route: {
        ...xp.geo.route,
        points: line
      }
    } : xp.geo, // la route avec les positions retrouvées sur ce poste : pour le dessin ; jamais écrite
    raw: f, // l'enregistrement tel que lu : ce que l'édition écrit (edit.js), sans position pour les points d'X-Plane (SOG-0375)
    unknown: xp.unknown, // les noms des points d'X-Plane dont la position est inconnue sur cet appareil
    points: pts,
    altn,
    levelFt: +f?.level?.ft || 0,
    ...ceilOfProfile(f?.profile), // SOG-0694, SOG-0674 : ceilFt (la plus basse des deux limites écrites par Carburant) et ceilCalc
    updated: f?.updated_at || '',
    base: routeBase(f) // la route et le niveau tels que la Carte les a lus : ce qu'elle écrit, c'est ce qu'elle en a changé (SOG-0013)
  };
}
/** SOG-0694, SOG-0674 (l'ergonome, 24/12) : la ligne du profil vertical est la PLUS BASSE des deux limites que Carburant écrit, chacune
 *  sous son nom — profile.declaredCeilingFt (le plafond déclaré de la fiche) et profile.climbLimitFt (la limite de montée calculée) ;
 *  { ceilFt, ceilCalc } (ceilCalc : c'est la limite calculée, jamais dite « plafond ») ; ceilFt 0 sans l'une ni l'autre. L'ancien
 *  profile.ceilingFt (la plus basse, sans nom) n'est pas lu : un vol écrit avant n'a pas de ligne jusqu'au devis suivant. */
function ceilOfProfile(p) {
  const d = +p?.declaredCeilingFt > 0 ? +p.declaredCeilingFt : 0,
    l = +p?.climbLimitFt > 0 ? +p.climbLimitFt : 0,
    calc = l > 0 && (!d || l < d);
  return {
    ceilFt: calc ? l : d,
    ceilCalc: calc
  };
}
/** Le départ et l'arrivée d'un vol que Carburant n'a pas tracé point par point (route.points vide, route.dep et route.arr écrits : en ligne la route ne se
 *  calcule jamais) : [{ id, lat, lon } × 2] aux positions que la base de cet appareil connaît, sinon null — les positions sont demandées une fois, le vol relu à
 *  leur arrivée (comme le dégagement). Rien n'est écrit au vol ; aucune distance recalculée ici. */
function directLine(f) {
  const dep = String(f?.route?.dep || '').trim().toUpperCase(),
    arr = String(f?.route?.arr || '').trim().toUpperCase(),
    me = S;
  if (!dep || !arr || dep === arr || !S.ctx.aerodb?.coords) return null;
  const known = S.directPos ||= new Map();
  for (const id of [dep, arr])
    if (!known.has(id)) {
      known.set(id, null); // null : demandée, pas de réponse encore ; false : la base a répondu et ne la connaît pas (dit par status)
      S.ctx.aerodb.coords(id).catch(() => null).then(c => {
        if (S !== me) return;
        if (!Number.isFinite(+c?.lat) || !Number.isFinite(+c?.lon)) {
          known.set(id, false);
          status();
          return;
        }
        known.set(id, c);
        applyFlight(true);
      });
    }
  const a = known.get(dep),
    b = known.get(arr);
  return a && b ? [{
    id: dep,
    lat: +a.lat,
    lon: +a.lon
  }, {
    id: arr,
    lat: +b.lat,
    lon: nearLon(+b.lon, +a.lon)
  }] : null;
}
// ---------------------------------------------------------------- SOG-0420 : un point lu dans X-Plane n'a pas de position dans le vol déposé
/** Un point de la route lu dans X-Plane : { id, local: 'xplane' }, sans latitude ni longitude (sa position ne part jamais au dépôt, SOG-0375). */
const xpPoint = p => p?.local === 'xplane' && !(Number.isFinite(+p.lat) && Number.isFinite(+p.lon));
/** Bornes sur un enregistrement écrit par tout pilote (Sécurisation) : au plus 600 points cherchés, un identifiant de la forme [A-Z0-9]{1,12} ; le reste est un point sans position, dit inconnu en groupe (« ? »). */
const XP_MAX = 600,
  XP_LOOKUPS = 50;
const xpIdOf = p => /^[A-Z0-9]{1,12}$/i.test(String(p?.id ?? '')) ? String(p.id).toUpperCase() : null;
/** Les noms inconnus tels qu'on les écrit : trois au plus, puis « +n ». */
export const xpNames = list => {
  const l = [...new Set(list || [])];
  return l.slice(0, 3).join(', ') + (l.length > 3 ? ` +${l.length - 3}` : '');
};
/** La route avec les positions que CE poste connaît des points d'X-Plane (S.xpPos : en mémoire de la Carte, jamais écrites ; l'enregistrement lu n'est pas
 *  modifié) ; chaque point placé qui suit un point inconnu porte `gapBefore` (les noms inconnus) : le tronçon qui y mène n'est pas tracé comme la route.
 *  → { geo (le vol, route.points complétée), unknown (les noms restés inconnus) }. */
export function xpResolve(f) {
  const pts = f?.route?.points;
  if (!Array.isArray(pts) || !pts.some(xpPoint)) return {
    geo: f,
    unknown: []
  };
  xpFromAlts(f);
  const known = S.xpPos ||= new Map(),
    unknown = [];
  let pend = [];
  const mapped = pts.map((p, i) => {
    if (xpPoint(p)) {
      const id = i < XP_MAX ? xpIdOf(p) : null,
        k = id && known.get(id);
      if (!k) {
        pend.push(id || '?');
        unknown.push(id || '?');
        return p;
      }
      p = {
        ...p,
        lat: k.lat,
        lon: k.lon,
        xp: true // trouvée dans le X-Plane de ce poste : l'infobulle du point le dit (SOG-0420)
      };
    }
    if (Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon) && pend.length) {
      const r = {
        ...p,
        gapBefore: pend
      };
      pend = [];
      return r;
    }
    return p;
  });
  return {
    geo: {
      ...f,
      route: {
        ...f.route,
        points: mapped
      }
    },
    unknown: [...new Set(unknown)]
  };
}
/** (a) La position d'un point d'X-Plane dans le cache de l'appareil (cache/fuel/route_alts.json, lu par la Carte : S.alts) : l'itinéraire dont les identifiants contiennent TOUS les noms de la route,
 *  sinon ce n'est pas la route de ce vol. */
function xpFromAlts(f) {
  const pts = (f.route.points || []).slice(0, XP_MAX),
    names = pts.map(p => String(p?.id ?? '').toUpperCase()).filter(Boolean),
    known = S.xpPos ||= new Map();
  for (const a of S.alts?.list || []) {
    if (!a.ids?.length || !names.every(n => a.ids.includes(n))) continue;
    for (const p of pts)
      if (xpPoint(p) && xpIdOf(p)) {
        const id = xpIdOf(p),
          i = a.ids.indexOf(id);
        if (i >= 0 && a.points[i] && !known.has(id)) known.set(id, {
          lat: a.points[i].lat,
          lon: a.points[i].lon
        });
      }
    return;
  }
}
/** La note « Position de ALLRY inconnue sur cet appareil » (floue : notification flottante), seulement pour les noms restés inconnus APRÈS les recherches de position (aerodb, itinéraires de Carburant : une réponse qui arrive juste
 *  après rend la position, la note aurait été fausse) : attendue 1,2 s après le dernier vol lu, et jamais tant qu'une recherche aerodb est en cours. Une fois par nom et par montage, trois notes au plus (les noms suivants regroupés : « +n »). */
function xpSay() {
  clearTimeout(S.xpSayT);
  const me = S;
  S.xpSayT = setTimeout(() => {
    if (S !== me || S.xpPending || S.missionId) return;
    const said = S.xpSaid ||= new Set(),
      fresh = (S.route?.unknown || []).filter(id => !said.has(id));
    for (const id of fresh) said.add(id);
    if (fresh.length && (S.xpNotes || 0) < 3) {
      S.xpNotes = (S.xpNotes || 0) + 1;
      S.ctx.notify?.(tt(TX.gapPoint, {
        id: xpNames(fresh)
      }), 'warn');
    }
  }, 1200);
}
/** Les itinéraires de Carburant viennent d'arriver (alts.js put) : un point resté inconnu y est peut-être ; le vol n'est relu que si une position est trouvée. */
export function xpAltsRetry() {
  if (!S?.route?.unknown?.length || !S.route.raw) return;
  const n = S.xpPos?.size || 0;
  xpFromAlts(S.route.raw);
  if ((S.xpPos?.size || 0) > n) applyFlight(true);
}
/** (b) Sur le poste du repli, aerodb rend la position lue dans X-Plane (`local: true, source: 'xplane'`) : une position publiée du même nom n'est pas celle du point. Une fois par nom ; la Carte est redessinée
 *  quand une position arrive. */
function xpLook(f) {
  const A = S.ctx.aerodb,
    known = S.xpPos ||= new Map(),
    tried = S.xpTried ||= new Set();
  if (!A?.coords) return;
  for (const p of (f?.route?.points || []).slice(0, XP_MAX)) {
    const id = xpPoint(p) ? xpIdOf(p) : null;
    if (!id || known.has(id) || tried.has(id) || tried.size >= XP_LOOKUPS) continue;
    tried.add(id);
    const me = S;
    S.xpPending = (S.xpPending || 0) + 1;
    A.coords(p.id).catch(() => null).then(c => {
      if (!S || S !== me || !c || c.local !== true || c.source !== 'xplane' || !Number.isFinite(+c.lat) || !Number.isFinite(+c.lon))
        return;
      known.set(id, {
        lat: +c.lat,
        lon: +c.lon
      });
    }).finally(() => {
      if (S !== me) return;
      S.xpPending--;
      if (!S.xpPending) applyFlight(true); // toutes les réponses sont là : le vol est relu une fois, avec ce qui a été trouvé
    });
  }
}
/** Points de la carte et du profil d'après l'enregistrement du vol : longitudes continues (une route Sibérie → Alaska va de
 *  177° à 195°) ; alt_ft (niveau tenu à partir du point, jamais au premier ni au dernier) devient lvl, le premier point prend
 *  level.ft dès qu'un palier existe (SPEC § 2.1). */
export function pointsOf(f) {
  const raw = (f?.route?.points || []).filter(p => Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon)),
    pts = unwrapLons(raw.map((p, i) => ({
      id: p.id || '',
      lat: +p.lat,
      lon: +p.lon,
      // SOG-0621 / SOG-0618 : le NOM du lieu d'un point venu d'une mission (Carburant l'écrit dans `place` sur le point dont l'identifiant est une coordonnée) : un texte gardé (sans signe de contrôle ni < >, 48 signes au plus), jamais l'objet
      ...(safeText(p.place, 48).trim() ? {
        place: safeText(p.place, 48).trim()
      } : {}),
      ...(+f?.route?.holds?.[p.id]?.count > 0 ? {
        hold: Math.min(1440, Math.round(+f.route.holds[p.id]
          .count)), // le temps sur zone compté à ce point, en minutes (Carburant l'écrit, la Carte le lit : route.holds, § 1 bis)
        ...(typeof f.route.holds[p.id].name === 'string' && /^[A-Za-z0-9][A-Za-z0-9 ._-]{0,23}$/.test(f.route.holds[p.id].name
          .trim()) ? {
          holdName: f.route.holds[p.id].name.trim() // le nom du point dans la mission (« PT1 »)
        } : {})
      } : {}),
      ...(p.xp === true ? {
        xp: true
      } : {}),
      ...(Array.isArray(p.gapBefore) && p.gapBefore.length ? {
        gapBefore: p.gapBefore // le tronçon qui mène à ce point passe par un point dont la position est inconnue ici (SOG-0420)
      } : {}),
      ...(i > 0 && typeof p.via === 'string' && /^[A-Z]{1,2}\d{1,4}[A-Z]?$/i.test(p.via) ? {
        via: p.via
          .toUpperCase() // la voie aérienne qui mène à ce point (le tronçon d'avant, SOG-0095) ; sans elle, le tronçon est direct
      } : {}),
      ...(i > 0 && i < raw.length - 1 && p.alt_ft != null && +p.alt_ft > 0 ? {
        lvl: {
          ft: +p.alt_ft
        }
      } : {})
    })));
  if (pts.some(p => p.lvl) && +f?.level?.ft > 0) pts[0].lvl = {
    ft: +f.level.ft
  };
  return pts;
}
// ---------------------------------------------------------------- le chemin « route + procédures » (V3_SPECIFICATION § 10.20)
/** Clé des procédures à charger : le choix du vol (v2) et les terrains de la route ; elle change, on relit les enregistrements. */
const procKey = f => JSON.stringify([proceduresOf(f), f?.route?.dep || '', f?.route?.arr || '']);
/** Chemin du vol (route + procédures choisies) et ses points volés, rangés dans S.route (path : tout, tronçons sans point et
 *  approche interrompue compris ; flown : les points volés avec nm), marques NM sur le chemin volé. Sans aerodb, sans
 *  procédure ou sans enregistrement : le chemin est la route. Longitudes continues. */
export function buildPath() {
  const f = S.route.flight,
    path = expandedPath(f, S.procs || {});
  S.route.path = unwrapLons(path);
  S.route.flown = unwrapLons(flownPath(path));
  // un seul point de position inconnue : la distance du vol qu'il cache vient du devis de Carburant (quote.distanceNm : calculée sur le poste avec les vraies positions, déposée avec le vol), pas d'un calcul de la Carte à
  // travers le trou ; les heures reprennent après lui à la distance du vol (gapShift, lu par flight_time.js)
  const gapAt = S.route.flown.findIndex(p => p.gapBefore?.length),
    last = S.route.flown.at(-1)?.nm || 0,
    dq = +f?.quote?.distanceNm, // borné à 25 000 NM : une valeur falsifiée ne donne pas des repères absurdes
    extra = dq > 0 && dq <= 25000 ? dq - last : 0;
  if (gapAt > 0 && S.route.flown.filter(p => p.gapBefore?.length).length === 1 && extra > 0) S.route.flown[gapAt].gapShift = extra;
  S.linePts = flownPts(); // le trait de la route, point par point (les barbules le suivent, tips.js)
}
/** Les routes NAT du jour telles qu'AeroDB les donne (fichier du réseau : entrée non fiable), bornées et nettoyées : au plus 40 routes de 60 points placés, un code de quatre signes au
 *  plus, des niveaux entiers de 0 à 999 (30 au plus par sens), et la fenêtre de validité (fromMs, toMs : ms UTC) seulement quand `from` et `to` sont deux dates ISO en Z lisibles, `to`
 *  après `from` d'au plus 48 h ; sans fenêtre lisible la route n'a pas fromMs ni toMs (elle garde son trait, SOG-0391 c). */
export function cleanNat(raw) {
  const lv = a => (Array.isArray(a) ? a : []).slice(0, 30).map(Number).filter(v => Number.isInteger(v) && v >= 0 && v <= 999),
    iso = v => {
      const t = String(v ?? '').slice(0, 32);
      return /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d{1,3})?)?Z$/.test(t) ? Date.parse(t) : NaN;
    };
  return (Array.isArray(raw) ? raw : []).slice(0, 40).filter(t => t && typeof t === 'object').map(t => {
    const fromMs = iso(t.from),
      toMs = iso(t.to),
      win = Number.isFinite(fromMs) && Number.isFinite(toMs) && toMs > fromMs && toMs - fromMs <= 48 * 3600e3;
    return {
      id: String(t.id ?? '').replace(/[^A-Za-z0-9]/g, '').slice(0, 4),
      // une coordonnée est un NOMBRE (SOG-0470 : null, '' et [] se lisaient 0 par +p.lat, un point (0, 0) injectable ; un texte numérique n'est pas une coordonnée non plus)
      points: (Array.isArray(t.points) ? t.points : []).slice(0, 60).filter(p => p && typeof p.lat === 'number' && Number.isFinite(p
            .lat) && Math.abs(p.lat) <= 90 &&
          typeof p.lon === 'number' && Number.isFinite(p.lon) && Math.abs(p.lon) <= 180)
        .map(p => ({
          id: String(p.id ?? '').slice(0, 12),
          lat: p.lat,
          lon: p.lon
        })),
      west: lv(t.west),
      east: lv(t.east),
      ...(win ? {
        fromMs,
        toMs
      } : {})
    };
  });
}
/** La couche des routes NAT est affichée : leur validité est lue (aerodb natState : rien n'est demandé au réseau) et dite dans les notes ; périmées, le lanceur du poste est prié de les relire
 *  (natEnsure : une fois, jamais de minuterie), puis les tracés sont relus (SOG-0266 ; contrat frame/aerodb/INTEGRATION.md, SOG-0263). Une fois par montage de la Carte. */
export async function natCheck() {
  const A = S?.ctx.aerodb;
  if (!A?.natState || S.natAsked) return;
  S.natAsked = true;
  const me = S,
    say = st => {
      S.natNote = !st?.present ? '' : st.expired === true ? tt(TX.natExpired) : st.validUntil ? tt(TX.natValid, {
        d: new Date(st.validUntil).toISOString().slice(8, 10) + '/' + new Date(st.validUntil).toISOString().slice(5, 7) + ' ' +
          new Date(st.validUntil).toISOString().slice(11, 16) + 'Z'
      }) : '';
      status();
    };
  try {
    let st = await A.natState();
    if (S !== me) return;
    say(st);
    if (A
      .natEnsure
    ) { // la règle de relecture est dans natEnsure (périmées, ou dernière lecture de plus d'une heure, poste avec lanceur) : la Carte le demande, sans garde (SOG-0413)
      const r = await A.natEnsure();
      if (S !== me) return;
      say(r);
      if (r?.refreshed && r.ok) { // les routes ont été relues : les tracés de la vue aussi
        invalidate();
        schedule();
      }
    }
  } catch {
    /* sans état : rien n'est dit */
  }
}
/** Vrai si le vol a une piste ou une procédure choisie (route.procedures v2, côtés vérifiés). */
const isChosen = f => {
  const v = proceduresOf(f);
  return [v.dep?.sid, v.dep?.trans, v.dep?.rwy, v.arr?.star, v.arr?.trans, v.arr?.app, v.arr?.appTrans, v.arr?.rwy].some(Boolean);
};
/** Procédures du vol (aerodb, loadProcedures de frame/lib/current_flight.js), relues une fois par changement de
 *  route.procedures : le chemin est refait et la carte redessinée à leur arrivée, sans attendre (le dessin d'avant reste). La
 *  Carte ne les écrit jamais. */
export function loadProcs() {
  const f = S.route.flight,
    key = procKey(f);
  if (key === S.procsKey) return;
  S.procsKey = key;
  // les pistes des deux terrains, lues avec le vol (choisies ou non) : les vecteurs de seuil de la carte (§ 10.30), par le chemin de
  // toutes les pistes (S.runways, wantRunways)
  const A = S.ctx.aerodb,
    r = f?.route || {};
  wantRunways([r.dep || r.points?.[0]?.id, r.arr || r.points?.at?.(-1)?.id]);
  if (!isChosen(f) || !A) {
    if (S.procs) {
      S.procs = null;
      afterPath();
    }
    return;
  }
  loadProcedures(A, f).then(procs => {
    if (!S || S.procsKey !== key) return;
    S.procs = procs;
    afterPath();
  }, () => {});
}
/** Le chemin a changé (procédures arrivées ou retirées) : refait, l'emprise du vol avec lui (recadrée tant que l'utilisateur n'a
 *  pas bougé la carte), puis la carte et le profil redessinés. */
function afterPath() {
  buildPath();
  S.fit = fitOf();
  if (S.map && !S.userMoved) frameFlight(false);
  header(); // la distance du titre : celle du chemin, procédures comprises, comme Carburant et l'axe de la coupe
  schedule();
  buildProfile();
}
/** L'emprise du vol que la carte cadre (SPEC § 5, retour cadré) : imposée (viewOf), sinon le chemin déployé — la route et ses
 *  procédures choisies — et le dégagement, à 25 NM ; sinon l'Europe de l'Ouest. */
function fitOf() {
  const pts = S.route.path?.length ? S.route.path : S.route.points,
    prop =
    altnPoints(); // les terrains de dégagement proposés par Carburant, quand ils sont dessinés (SOG-0398, lot 2) : la vue les garde avec l'arrivée, une marge de 40 NM
  return viewOf() || MapsRender.bboxOf([...pts, ...(S.route.altn ? [S.route.altn] : []), ...prop], prop.length ? 40 : 25) || homeView() || {
    ...START_VIEW
  };
}
/** Le terrain habituel du pilote (l'Identité, `home` : celui de la carte 3 du tutoriel) : sa position et son nom, demandés UNE fois par montage à aerodb.coords
 *  (la base de ce poste, sinon la liste livrée : sans base, sans réseau, sans lanceur) → S.home { icao, lat, lon, name } ou null. Jamais redemandé : une base
 *  construite ensuite ne recadre rien (l'ergonome, 24 déc. 2026). */
function homePlace() {
  const me = S;
  return me.homeP ||= (async () => {
    const id = typeof me.ctx.identity === 'function' ? me.ctx.identity() : me.ctx.identity,
      code = typeof id?.home === 'string' ? id.home.trim().toUpperCase() : '',
      c = isCode(code) && me.ctx.aerodb?.coords ? await Promise.resolve(me.ctx.aerodb.coords(code)).catch(() => null) : null;
    me.home = Number.isFinite(+c?.lat) && Number.isFinite(+c?.lon) ? {
      icao: code,
      lat: +c.lat,
      lon: +c.lon,
      name: c.name || ''
    } : null;
  })();
}
/** Sans vol, l'emprise du terrain habituel connu : celle qui est posée (homeFrame), sinon celle de l'instant ; null sans lui. */
const homeView = () => S.home ? S.homeBox || homeFit() : null;
/** Le rayon montré autour du terrain habituel (NM), la marge du cadrage d'un vol. */
const HOME_NM = 25;
/** Sans vol, l'emprise du terrain habituel (l'ergonome, 24 déc. 2026) : HOME_NM autour de lui dans la partie VISIBLE de la carte — sous le bloc de l'état vide posé
 *  en haut, au-dessus de la feuille (qui borne la boîte) —, le terrain au milieu de cette partie. L'emprise a les proportions de la carte, poussée vers le nord de
 *  la moitié de la hauteur du bloc : le Mercator du fond uni comme le cadrage de MapLibre (marge de 12 px) la posent telle quelle. */
export function homeFit() {
  const h = S.home,
    r = S.box.getBoundingClientRect(),
    e = S.stEl,
    pad = 12,
    W = Math.max(r.width, 2 * pad + 1),
    H = Math.max(r.height, 2 * pad + 1),
    t = e && !e.hidden ? Math.min(H / 2, Math.max(0, e.getBoundingClientRect().bottom - r.top)) : 0,
    rad = Math.PI / 180,
    my = lat => Math.log(Math.tan(Math.PI / 4 + lat * rad / 2)),
    lat = v => (2 * Math.atan(Math.exp(v)) - Math.PI / 2) / rad,
    k = Math.max(1, Math.min(W, H - t) / 2 - pad) / (HOME_NM / 60 * rad / Math.cos(h.lat * rad)), // pixels par unité du Mercator
    y = my(h.lat) + t / 2 / k,
    dx = (W - 2 * pad) / k / 2,
    dy = (H - 2 * pad) / k / 2;
  return {
    w: h.lon - dx / rad,
    e: h.lon + dx / rad,
    s: lat(y - dy),
    n: lat(y + dy)
  };
}
/** Sans vol, le bloc de l'état vide écrit (screen.js status) ou redessiné par AeroDB (sa ligne de la base : une construction qui démarre) : l'emprise du terrain
 *  habituel est posée sous lui, et la carte y est cadrée. Elle suit le bloc tant que la base manque et que le pilote n'a pas bougé la carte ; posée, ni la base qui
 *  arrive ensuite (le bloc perd sa ligne 2) ni un geste ne la recadrent. */
export function homeFrame() {
  if (!S?.home || S.route.points.length || S.missionId || viewOf() || S.homeBox && (!S.baseAb || S.userMoved)) return;
  const b = homeFit();
  if (S.homeBox && ['w', 's', 'e', 'n'].every(k => Math.abs(b[k] - S.homeBox[k]) < 1e-9)) return;
  S.fit = S.homeBox = b;
  if (S.map && !S.userMoved) frameFlight(false);
  schedule();
}
/** Recadre la vue quand les terrains proposés arrivent ou sont retirés (altn.js) : l'emprise du vol les prend, ou les rend ; la caméra ne bouge pas si l'utilisateur a déplacé la carte ou en mode choix / mission. */
export function refit() {
  if (!S?.route?.points?.length) return;
  S.fit = fitOf();
  if (S.map && !S.userMoved && !S.choose && !S.missionId) frameFlight(true);
}
/** Les directs sur instruction du contrôle du vol (SOG-0326) : [{ lost, from, to }] — lost : le trajet abandonné, de l'ancre du direct
 *  (`from`) par les points sautés jusqu'à celui où la route reprenait ; from → to : le direct (to : le point demandé, retrouvé dans les
 *  points de la route par son nom). Contrat avec Carburant (route.directs[i].trail, écrit au direct, lu ici seulement) :
 *  `trail: { from: { lat, lon }, dropped: [{ lat, lon }…], rejoin: { lat, lon } }`. Un direct sans trace (vol d'avant), au point
 *  disparu de la route ou aux nombres hors bornes ne se dessine pas ; les 20 derniers, 60 points sautés au plus ; longitudes
 *  continues avec celles du point demandé. Calculé une fois par vol lu (S.route.trails). */
export function directTrails(route) {
  if (route?.trails) return route.trails;
  const list = Array.isArray(route?.flight?.route?.directs) ? route.flight.route.directs.slice(-20) : [],
    ok = q => q && Number.isFinite(+q.lat) && Number.isFinite(+q.lon) && Math.abs(+q.lat) <= 90 && Math.abs(+q.lon) <= 360,
    out = [];
  for (const d of list) {
    const t = d?.trail,
      id = String(d?.to || '').toUpperCase(),
      to = id && (route.points || []).find(p => String(p.id || '').toUpperCase() === id || String(p.mission || '').toUpperCase() === id);
    if (!ok(to) || !ok(t?.from) || !ok(t?.rejoin) || !Array.isArray(t.dropped) || t.dropped.length > 60 || !t.dropped.every(ok)) continue;
    const at = q => ({
      lat: +q.lat,
      lon: nearLon(+q.lon, +to.lon)
    });
    out.push({
      lost: [t.from, ...t.dropped, t.rejoin].map(at),
      from: at(t.from),
      to: {
        lat: +to.lat,
        lon: +to.lon
      }
    });
  }
  if (route) route.trails = out;
  return out;
}
/** Points du profil d'après les points volés : longitudes continues, niveaux tenus (alt_ft des points de la route, jamais le
 *  premier ni le dernier ; le premier prend level.ft dès qu'un palier existe) ; noMark pour les points de l'approche (et sans nom), qui ne
 *  portent pas de nom sous la coupe ; ceux de la SID et de la STAR le portent (SOG-0760 d : proc, role, cons). */
export function flownProfilePoints(flown, f) {
  const routeIdx = flown.map((p, i) => p.origin === 'route' ? i : -1).filter(i => i >= 0),
    ends = new Set([routeIdx[0], routeIdx.at(-1)]),
    routeIds = new Set(routeIdx.map(i => String(flown[i].id || '').toUpperCase()).filter(Boolean)),
    names = {
      sid: flightProcName('sid'),
      star: flightProcName('star')
    },
    // SOG-0760 (d) : la SID et la STAR du vol sont nommées sous la coupe comme les points de la route (l'approche, jamais) ; le nom d'un point est écrit
    // sauf celui d'un seuil de piste ou d'un point sans nom, ou que la route écrit déjà (même identifiant) ; son rôle fixe l'ordre quand la place manque
    named = p => (p.origin === 'sid' || p.origin === 'star') && p.id && !p.rwy && !/^RW\d{2}[LRC]?$/.test(p.id) && !routeIds.has(String(p
      .id).toUpperCase()),
    role = {};
  for (const o of ['sid', 'star']) {
    const run = flown.map((p, i) => p.origin === o && named(p) ? i : -1).filter(i => i >= 0);
    run.forEach((i, k) => {
      const join = o === 'sid' ? k === run.length - 1 : k === 0,
        far = o === 'sid' ? k === 0 : k === run.length - 1;
      role[i] = join ? 'join' : far ? 'far' : 'mid';
    });
  }
  const pts = flown.map((p, i) => ({
    id: p.id || '',
    lat: +p.lat,
    lon: +p.lon,
    nm: p.nm,
    // SOG-0621 : le nom du lieu d'un point de la route (gardé plus haut, `place`) suit jusqu'à la coupe, qui nomme ainsi un point-coordonnée comme la carte
    ...(p.origin === 'route' && p.place ? {
      place: p.place
    } : {}),
    ...(p.origin === 'route' && !ends.has(i) && p.alt_ft != null && +p.alt_ft > 0 ? {
      lvl: {
        ft: +p.alt_ft
      }
    } : {}),
    // un point de la SID ou de la STAR : son appartenance (proc : la bande du nom de la procédure), son rôle, sa contrainte dessinée (cons) ; sans nom sous la coupe : noMark
    ...(p.origin === 'sid' || p.origin === 'star' ? {
      proc: p.origin,
      procName: names[p.origin],
      ...(role[i] ? {
        role: role[i],
        cons: !!(p.alt && Number.isFinite(+p.alt.ft))
      } : {})
    } : {}),
    ...(p.origin !== 'route' && !role[i] ? {
      noMark: true
    } : {})
  }));
  if (pts.some(p => p.lvl) && +f?.level?.ft > 0) pts[0].lvl = {
    ft: +f.level.ft
  };
  return pts;
}
/** Emprise imposée : celle des procédures du mode « choisir sur la carte », sinon celle de l'adresse (#maps?view=ouest,sud,est,nord),
 *  sinon null. */
export const viewOf = () => {
  if (S.choose?.fit) return S.choose.fit;
  const v = String(S.ctx.query?.view || '').split(',').map(Number);
  return v.length === 4 && v.every(Number.isFinite) ? {
    w: v[0],
    s: v[1],
    e: v[2],
    n: v[3]
  } : null;
};
/** Vol (re)lu : profil, emprise, marques, données, caméra, notes, progression, profil vertical, dessin choisi. live :
 *  écriture du vol pendant qu'on le regarde — la caméra de l'utilisateur est gardée (SPEC § 5), les zones déjà lues ne sont
 *  pas relues. */
export async function applyFlight(live = false) {
  if (S?.missionAside)
    followMission(); // le vol ne nomme plus la mission : la Carte la quitte (SOG-0251) ; pas attendu : applyFlight est appelé par des passages de la file (leaveProvided), qui s'attendraient eux-mêmes
  if (S?.missionId) return; // une carte fournie est montrée sur place (SOG-0196) : le vol relu ne prend pas sa place
  const me = S, // ce montage : un vol lu après un remontage n'est pas posé dans le suivant (D172)
    route = await readFlight();
  if (S !== me || !route) return; // quittée pendant la lecture : rien n'est posé sur un état démonté
  // sans vol, le terrain habituel (sa position, une fois) avant le cadrage
  if (!route.points.length) await homePlace();
  if (S !== me) return;
  const mode = viewMode(),
    style = styleFor();
  S.route = route;
  xpSay(); // un point lu dans X-Plane dont la position reste inconnue ici : dit, une fois les recherches terminées (SOG-0420)
  if (S.procs && !isChosen(S.route.flight)) S.procs = null; // le choix est vidé : le chemin redevient la route tout de suite
  buildPath();
  loadProcs();
  S.profile = effectiveProfile();
  if (viewMode() !== mode) restyle(style); // l'auto suit le vol (alpha 7) : un vol qui a une partie VFR s'ouvre sur le fond VFR
  const all = [...S.route.points, ...(S.route.altn ? [S.route.altn] : [])];
  S.fit = fitOf();
  invalidate();
  if (!live) S.cursor = null;
  showBox(!!S.route.points.length);
  header();
  // un autre vol (départ ou arrivée changés) se recadre ; le même vol relu garde la caméra dès que l'utilisateur l'a déplacée,
  // sauf si la route sort de la vue avant tout geste
  const inView = () => {
      const bb = S.map.getBounds(),
        toC = projNow(),
        r = S.box.getBoundingClientRect();
      return all.every(p => {
        const q = toC(p.lat, p.lon);
        return q.x >= 0 && q.x <= r.width && q.y >= 0 && q.y <= r.height && p.lat >= bb.getSouth() && p.lat <= bb.getNorth();
      });
    },
    key = `${S.route.flight?.route?.dep || ''}>${S.route.flight?.route?.arr || ''}`,
    other = key !== S.routeKey;
  S.routeKey = key;
  if (other) S.userMoved = false;
  if (keep.cam && keep.cam.sig !== flightSig()) keep.cam = null; // un autre vol : le cadrage gardé ne le suit pas
  if (S.map && (!live || other || (!S.userMoved && !inView()))) frameFlight(false);
  status();
  progressUpdate();
  schedule();
  buildProfile();
  syncView();
  S.onFlight?.(); // le suivi rejuge « une autre route » sur la copie posée (follow.js followStart)
}
/** Vrai si la date a (updated_at d'un vol écrit) est après b (celle du vol montré), comparées comme des instants : en chaînes,
 *  « …T10:00:05.500Z » passait avant « …T10:00:05Z » (le point avant le Z), et un vol daté à la seconde cachait toute écriture
 *  de la même seconde, le profil de Carburant compris (SOG-0927, D413). Comparées en chaînes quand l'une n'est pas une date
 *  (la clé « mission|… » d'une carte de mission), comme avant. */
const laterStamp = (a, b) => {
  const x = Date.parse(a || ''),
    y = Date.parse(b || '');
  return Number.isFinite(x) && Number.isFinite(y) ? x > y : String(a || '') > String(b || '');
};
/** Vue vivante : le vol écrit ailleurs (Carburant à côté, le cadre, un geste de la carte qui revient) est relu 300 ms après la
 *  dernière écriture, s'il est plus récent que la version montrée ; seule la progression a changé : rien n'est relu. */
export function watchFlight() {
  let live = 0;
  const check = (ms = 300) => {
    clearTimeout(live);
    live = setTimeout(async () => {
      if (S
        ?.missionAside
      ) { // le vol ne nomme plus la mission (même route, seul le champ a changé) : la Carte la quitte ; une carte fournie montrée sur place n'est pas remplacée par le vol relu (SOG-0251)
        const left = followMission();
        if (S.missionId) return left;
      }
      const f = await S?.ctx.data.get(flightPath()).catch(() => null);
      if (S) viewFlight(f); // le trajet du vol change : l'état de la vue est celui du nouveau vol (SOG-0353)
      // le vol vient de nommer une mission (« Préparer ce vol » avec la Carte à côté) : la fenêtre n'attend pas un remontage (SOG-0312) ; pas attendu, la lecture est longue
      if (S && !S.missionAside && !S.missionId && typeof f?.mission === 'string' && f.mission.trim() && f.mission.trim() !== S
        .missionWanted) gainMission();
      if (!S || !laterStamp(f?.updated_at, S.route.updated)) return;
      performance.mark('maps:live');
      if (sameRoute(f, S.route.raw || S.route.flight)) {
        // la date ou le devis changés : les heures de passage changent, donc les SIGMET
        const hours = clockKey(S.route.flight) !== clockKey(f);
        S.route.raw = f;
        progressOnly(xpResolve(f).geo);
        if (hours) sigRefresh();
        return;
      }
      await applyFlight(true);
    }, ms);
  };
  // le chemin du vol est celui du trigramme DE CE MOMENT : la Carte montée avant lui (les cartes de bienvenue d'un premier démarrage) écoutait pilot/ANON/ pour toujours
  // pendant que Carburant écrivait sous pilot/<TRI>/ ; le cadre dit le changement (frame-owner) : l'abonnement repart sur le nouveau chemin et le vol est relu
  let at = flightPath(),
    off = S.ctx.data.watch(at, () => check());
  const owner = () => {
    if (!S || flightPath() === at) return;
    off();
    at = flightPath();
    off = S.ctx.data.watch(at, () => check());
    check(0);
  };
  window.addEventListener('frame-owner', owner);
  // une base qui devient prête APRÈS le montage (aerodb:basestate) : les positions du départ et de l'arrivée restées sans réponse sont redemandées, le vol relu
  const again = () => {
    const known = S?.directPos;
    if (!known || ![...known.values()].some(v => v === false)) return;
    for (const [k, v] of [...known])
      if (v === false) known.delete(k);
    applyFlight(true);
  };
  window.addEventListener('aerodb:basestate', again);
  // une écriture arrivée entre la lecture du montage et cet abonnement (Carburant écrit started.at puis ouvre la Carte) n'a pas
  // d'événement : relue une fois, tout de suite (J2, étape 3 : « Carte says something at mount », une fois sur deux)
  check(0);
  return [() => off(), () => clearTimeout(live), () => window.removeEventListener('aerodb:basestate', again), () => window
    .removeEventListener('frame-owner', owner)
  ];
}

// ---------------------------------------------------------------- réglages
/** Seuil de zoom des vecteurs de piste sans réglage de la compagnie (le seul défaut, lu ici). */
const RUNWAY_ZOOM = 11;
/** Profils des modes de la compagnie (airline/map_profiles.json) et unité d'altitude du pilote (fuel.json, displayAlt :
 *  équidistance des courbes de niveau). */
export async function readSettings() {
  const me = S,
    seq = me.settingsSeq = (me.settingsSeq || 0) +
    1, // deux changements de suite (14 puis 30) lancent deux lectures : la plus récente seule pose ses valeurs, jamais la plus lente d'avant (D58 rouge sous charge : « an out-of-range value is 11 »)
    live = () => S === me && me.settingsSeq === seq;
  const P = await S.ctx.data.get('airline/map_profiles.json').catch(() => null);
  if (!S) return; // la Carte a été quittée pendant la lecture
  const F = await S.ctx.data.get(`pilot/${S.ctx.identity?.trigram || 'ANON'}/fuel.json`).catch(() => null);
  if (!live()) return; // quittée, ou une lecture plus récente est partie : ses valeurs sont les bonnes
  S.repoProfiles = P?.profiles && typeof P.profiles === 'object' ? P.profiles : null;
  // seuil de zoom des vecteurs de piste (V3 § 10.30 ; Réglages › Administration ; frame/settings/INTEGRATION.md § 4)
  const z = P?.runwayZoom;
  S.runwayZoom = Number.isInteger(z) && z >= 8 && z <= 16 ? z : RUNWAY_ZOOM;
  // l'unité d'altitude : le réglage d'affichage de l'appareil (cache/fuel/display.json, lecture seule), sinon celui du pilote (fuel.json) sur un appareil où Carburant n'a pas encore tourné
  const D = await S.ctx.data.get('cache/fuel/display.json').catch(() => null);
  if (!live()) return;
  S.altUnit = (D?.displayAlt ?? F?.displayAlt) === 'm' ? 'm' : 'ft';
}
export {
  saveUi
}
from
  './state.js'; // les réglages de l'écran gardés sur l'appareil : dans state.js, que chart_overlay.js (importé aussi par Maintenance › Cartes) lit sans tirer data.js

// ---------------------------------------------------------------- données (aerodb, emprise utile)
/** Emprise b élargie de k de chaque côté. */
const enlarge = (b, k) => {
  const dx = (b.e - b.w) * k,
    dy = (b.n - b.s) * k;
  return {
    w: b.w - dx,
    e: b.e + dx,
    s: Math.max(-85, b.s - dy),
    n: Math.min(85, b.n + dy)
  };
};
/** Emprise des données à lire pour la vue montrée : la vue élargie de 15 %. (Jusqu'à SOG-0169 une vue d'ensemble lisait l'emprise de la route
 *  seule : les grandes familles d'espaces de la vue n'y étaient pas lues, et l'affichage dépendait de la route et non du zoom.) */
export const wantBox = shown => enlarge(shown, .15);
/** Largeur (NM) au-delà de laquelle la vue n'est lue qu'autour du vol, même « Autour du vol seulement » décochée (garde-fou d'une
 *  vue continent : la puce « i » le dit) ; marge du couloir alors imposé. */
export const WIDE_NM = 600;
/** Au-delà, la vue est « le monde » (SOG-0156) : les barbules de vent ne se dessinent pas (illisibles à cette échelle, et une route de
 *  plusieurs milliers de NM ferait lire et calculer toute une grille pour rien) ; le coût d'une image ne dépend pas de la longueur de la route. */
export const WORLD_NM = 3000;
const FORCED_NM = 10;
/** Largeur d'une emprise en NM, à sa latitude moyenne. */
export const widthNm = b => (b.e - b.w) * 60 * Math.cos((b.s + b.n) / 2 * Math.PI / 180);
/** Couloir de lecture (NM ; 0 : toute l'emprise) : « Autour du vol seulement » cochée, hors vue rapprochée (300 px par degré et
 *  plus : toute l'emprise est lue) ; décochée, toute la vue filtrée par la complexité, sauf au-delà de WORLD_NM de large (couloir
 *  imposé). Jamais sur une carte de mission. */
export const corridorFor = (shown, W) => {
  const nm = +S.profile?.corridorNm || 0;
  if (nm > 0) return W / Math.max(1e-6, shown.e - shown.w) < 300 ? nm : 0;
  return !S.missionId && S.route.points.length > 1 && widthNm(shown) > WORLD_NM ? FORCED_NM :
    0; // le dernier garde-fou : l'échelle du monde (SOG-0246) ; la case décochée lit toute la vue sinon
};
/** Vrai si l'emprise inner est dans outer. */
/** Les données de la vue sont à relire (une part d'aerodb arrivée, un autre vol, un autre profil, d'autres réglages) : la lecture
 *  suivante les remplace d'un coup ; celles qui sont montrées restent jusque-là — jamais une image sans elles (le clignotement au
 *  premier affichage, retour de l'utilisateur du 1/11 : une remise à zéro par arrivée). */
export function invalidate() {
  if (S) S.dataGen = (S.dataGen || 0) + 1;
}
/** Vrai si les données montrées sont de la dernière génération (invalidate). */
export const fresh = () => !!S?.data && (S.data.gen || 0) === (S.dataGen || 0);
/** inner est dans outer, à un millionième de la taille de outer près : une emprise voulue et celle déjà lue qui ne diffèrent que du bruit des flottants (la vue d'une carte redimensionnée garde ses bords de longitude au 1e-13 près) ne
 *  font pas relire (D146 : chaque changement de hauteur de la carte relisait, une vue plus petite étant pourtant dans l'emprise lue). */
export const within = (inner, outer) => {
  if (!outer) return false;
  const ex = (outer.e - outer.w) * 1e-6,
    ey = (outer.n - outer.s) * 1e-6;
  return inner.w >= outer.w - ex && inner.e <= outer.e + ex && inner.s >= outer.s - ey && inner.n <= outer.n + ey;
};
/** Emprise box ramenée au même tour du monde que la route (la vue peut être sur une autre copie du monde). */
function alignBox(box, route) {
  if (!route?.length) return box;
  const lons = route.map(p => +p.lon),
    k = 360 * Math.round(((Math.min(...lons) + Math.max(...lons)) / 2 - (box.w + box.e) / 2) / 360);
  return k ? {
    ...box,
    w: box.w + k,
    e: box.e + k
  } : box;
}
/** Emprise aux longitudes continues → emprises [ouest, sud, est, nord] dans [-180, 180] : une, ou deux si elle passe la ligne
 *  de changement de date ; le monde entier au-delà de 360°. */
function wrapBoxes(b) {
  if (b.w >= -180 && b.e <= 180) return [
    [b.w, b.s, b.e, b.n]
  ];
  if (b.e - b.w >= 360) return [
    [-180, b.s, 180, b.n]
  ];
  const w = wrapLon(b.w),
    e = w + (b.e - b.w);
  return e <= 180 ? [
    [w, b.s, e, b.n]
  ] : [
    [w, b.s, 180, b.n],
    [-180, b.s, e - 360, b.n]
  ];
}
/** Les points d'un tronçon a → b à la suite, en pas d'au plus stepNm NM le long de la loxodromie (le trait de la carte : droit en Mercator, longitude et
 *  latitude croissante interpolées linéairement) ; a et b compris. */
function legPieces(a, b, stepNm) {
  const rad = Math.PI / 180,
    psi = la => Math.log(Math.tan(Math.PI / 4 + Math.max(-85, Math.min(85, la)) * rad / 2)),
    unpsi = p => (2 * Math.atan(Math.exp(p)) - Math.PI / 2) / rad,
    dLat = (b.lat - a.lat) * 60,
    dLon = (b.lon - a.lon) * 60 * Math.cos((a.lat + b.lat) / 2 * rad),
    k = Math.max(1, Math.ceil(Math.hypot(dLat, dLon) / stepNm)),
    out = [];
  for (let i = 0; i <= k; i++) {
    const t = i / k;
    out.push(i === 0 ? a : i === k ? b : {
      lat: unpsi(psi(a.lat) + (psi(b.lat) - psi(a.lat)) * t),
      lon: a.lon + (b.lon - a.lon) * t
    });
  }
  return out;
}
/** Emprises du couloir de la route (marge nm NM), coupées à box puis ramenées à [-180, 180] : UN rectangle PAR MORCEAU de tronçon, jamais celui de la route ni d'un long
 *  tronçon entier (SOG-0246 : « un rectangle de 4500nm de côté, ça donne deux pays de hauteur » — le rectangle d'un tronçon de l'Atlantique couvre le Maroc et le Canada) ;
 *  un tronçon est coupé en morceaux d'au plus max(100 NM, la route / 48), le même couloir pour toutes les couches (aerodb : espaces, terrains, balises, voies, MORA, obstacles,
 *  villes, points). */
export function corridorBoxes(route, nm, box) {
  const out = [],
    legs = [];
  let total = 0;
  for (let i = 1; i < route.length; i++) {
    const a = route[i - 1],
      b = route[i];
    if (!Number.isFinite(a?.lat) || !Number.isFinite(b?.lat)) continue;
    legs.push([a, b]);
    total += Math.hypot((b.lat - a.lat) * 60, (b.lon - a.lon) * 60 * Math.cos((a.lat + b.lat) / 2 * Math.PI / 180));
  }
  const step = Math.max(100, total / 48);
  for (const [a, b] of legs) {
    const pts = legPieces(a, b, step);
    for (let i = 1; i < pts.length; i++) {
      const bb = MapsRender.bboxOf([pts[i - 1], pts[i]], nm),
        c = box ? {
          w: Math.max(box.w, bb.w),
          s: Math.max(box.s, bb.s),
          e: Math.min(box.e, bb.e),
          n: Math.min(box.n, bb.n)
        } : bb;
      if (c.w <= c.e && c.s <= c.n) out.push(...wrapBoxes(c));
    }
  }
  return out;
}
/** La clé d'une réponse d'aerodb (refonte R-M2) : deux copies gelées d'une même chose (lue par deux emprises du couloir) ont la même ;
 *  l'espace par son type, sa clé, son nom, ses limites et son premier point, le tronçon de voie par sa route et ses bouts, le terrain par son code, un point par son identifiant et sa
 *  place, une ville par son nom et sa place ; à défaut, l'objet lui-même. */
const at4 = x => `${(+x.lat).toFixed(4)},${(+x.lon).toFixed(4)}`;
export function keyOf(x) {
  if (!x || typeof x !== 'object') return x;
  if (x.route && x.a && x.b) return `aw:${x.route}|${x.a.id ?? at4(x.a)}|${x.b.id ?? at4(x.b)}`;
  // la clé du SIA n'est pas unique (« LF600 » : une zone SUR et une PRN) : avec le type, les limites et le premier point
  if (x.rings) return `as:${x.type}|${x.key ?? ''}|${x.name ?? ''}|${x.lower}|${x.upper}|${x.rings[0]?.[0]?.join(',') ?? ''}`;
  if (x.icao && Number.isFinite(+x.lat)) return `ad:${x.icao}`;
  if (x.id && Number.isFinite(+x.lat)) return `pt:${x.id}@${at4(x)}`;
  if (x.name && Number.isFinite(+x.lat)) return `nm:${x.name}@${at4(x)}`;
  return x;
}
/** Réunion sans doublons (par keyOf) des réponses d'une requête aerodb sur plusieurs emprises ; extra : les autres champs de la
 *  requête. */
export async function many(f, boxes, extra = {}) {
  const seen = new Set(),
    out = [];
  for (const bbox of boxes)
    for (const x of await f({
        bbox,
        ...extra
      })) {
      const k = keyOf(x);
      if (!seen.has(k)) {
        seen.add(k);
        out.push(x);
      }
    }
  return out;
}
/** Ce qu'une lecture d'aerodb a rendu, gardé le temps de la page (la coupe aussi s'en sert : profile_view.js) (SOG-0349 : « cocher ou décocher une couche ne redemande rien de ce qui est déjà sur l'appareil ») : par couche, emprises et
 *  paramètres ; vidé quand la base change (S.dataEpoch, module.js). Une lecture en échec n'est JAMAIS gardée ni prise pour « rien » : FAILED, et l'appelant garde ce qu'il montrait. */
export const FAILED = Symbol('failed');
/** Des zones sont-elles encore en lecture (aerodb.readStatus, SOG-0349) ? Une réponse faite alors est PARTIELLE : une part en attente ou illisible n'est pas « absente ». */
const pendingNow = () => (S?.ctx?.aerodb?.readStatus?.()?.pending || 0) > 0;
/** Réunion sans doublons (keyOf) : ce qui est déjà montré et la part qui arrive. */
const union = (a, b) => {
  const seen = new Set(),
    out = [];
  for (const x of [...(a || []), ...(b || [])]) {
    const k = keyOf(x);
    if (!seen.has(k)) {
      seen.add(k);
      out.push(x);
    }
  }
  return out;
};
/** Couche « Autres espaces » (p.otherZones) : les types présents hors des trois familles, ajoutés au choix du profil p ; éteinte,
 *  p tel quel. Le seul calcul : la carte (loadData) et la coupe (profile_view.js buildProfile) le partagent (l'ergonome, 03/12). */
export const withOtherZones = (p, airspaces) => p?.otherZones ? {
  ...p,
  zones: [...(p.zones || []), ...new Set(airspaces.map(a => a.type).filter(t => groupOf(t) === 'asOther'))]
} : p;
export async function readOnce(name, f, boxes, extra) {
  const memo = S.dataMemo ||= new Map(),
    last = S.dataLast ||= new Map(),
    k = `${S.dataEpoch || 0}|${name}|${JSON.stringify(boxes)}|${JSON.stringify(extra || {})}`;
  if (memo.has(k)) return memo.get(k);
  let v;
  try {
    v = await many(f, boxes, extra);
  } catch {
    return FAILED;
  }
  if (
    pendingNow()
  ) { // réponse partielle : elle S'AJOUTE à ce qui est montré, elle ne le remplace pas, et n'est pas gardée (la part qui arrive la complétera)
    v = union(last.get(name), v);
    last.set(name, v);
    return v;
  }
  last.set(name, v);
  memo.set(k, v);
  if (memo.size > 80) memo.delete(memo.keys().next().value);
  return v;
}
/** Éléments de l'emprise box selon le profil : { box, corridor, data, empty }. Espaces et voies lus pour le couloir de la
 *  route, tronçon par tronçon, quand corridor (NM, corridorFor) n'est pas nul (SPEC § 5). */
async function loadData(box, corridor = 0) {
  const A = S.ctx.aerodb;
  if (!A) return {
    box: {
      w: Math.min(-180, box.w),
      e: Math.max(180, box.e),
      s: -85,
      n: 85
    },
    data: {},
    empty: true
  };
  const route = [...S.route.points, ...(S.route.altn ? [S.route.altn] : [])],
    bboxes = wrapBoxes(alignBox(box, route)),
    p0 = S.profile,
    p = +p0.corridorNm === corridor ? p0 : {
      ...p0,
      corridorNm: corridor
    },
    E = p.elements,
    boxes = +p.corridorNm > 0 ? corridorBoxes(route, +p.corridorNm + 2, alignBox(box, route)) : bboxes,
    t0 = performance.now();
  const prev = S.data?.data || {},
    failed = []; // les couches dont la lecture a échoué : ce qui était montré reste
  const read = async (name, on, f, extra) => {
    if (!on) return [];
    const v = await readOnce(name, f, boxes, extra);
    if (v === FAILED) {
      failed.push(name);
      return prev[name] || []; // ce qui était montré reste : un échec ne vide jamais la carte (SOG-0349)
    }
    return v;
  };
  const [airspaces, aerodromes, navaids, airways, moraCells, obstacles, cities, vrp0, points] = await Promise.all([
    read('airspaces', true, A.airspaces),
    // « Autour du vol seulement » cochée : TOUT ce qui est lu autour du plan l'est dans le couloir de la route (SOG-0246 : les terrains, balises, MORA, obstacles, villes, VRP et points RNAV se lisaient sur toute
    // la vue) ; décochée, toute la vue (boxes vaut bboxes sans couloir)
    read('aerodromes', E.aerodromes, A.aerodromes),
    read('navaids', E.navaids, A.navaids),
    read('airways', E.airwaysLow || E.airwaysHigh, A.airways),
    read('moraCells', E.mora, A.moraCells),
    read('obstacles', E.obstacles, A.obstacles, {
      minHgt: +E.obstacleMin || 300
    }),
    read('cities', p.cities || E.agglos, A.cities, {
      n: 400
    }),
    read('vrp', E.vrpPoints, A.vrp),
    read('points', E.rnavPoints, A.points)
  ]);
  // une zone SANS réseau officiel : ses points et ses voies lus dans X-Plane, ajoutés sous les mêmes cases (balises, points RNAV, voies), marqués `xp`
  // (l'ergonome, 29 déc. 2026) ; les deux ne se mêlent jamais dans une zone (le lanceur ne sert pas une zone qui a un réseau officiel)
  const xp = await xplaneFor(S, boxes).catch(() => null);
  // un point par code et par lieu (la base SIA le publie deux fois)
  const vrp = E.vrpPoints && failed.indexOf('vrp') < 0 ? MapsRender.dedupeVrp(vrp0) : vrp0;
  // axes de ravitaillement et tracks NAT : lus après les zones de la vue (SPEC § 6.3)
  const [aar, nat] = await Promise.all([E.aarTracks && A.aarTracks ? A.aarTracks() : [], E.natTracks && A.natTracks ? A.natTracks() : []]
    .map(x => Promise.resolve(x).catch(() => [])));
  const pz = withOtherZones(p, airspaces);
  performance.measure('maps:load', {
    start: t0
  });
  return {
    box,
    corridor,
    data: {
      airspaces: MapsRender.selectAirspaces(airspaces, pz, route),
      // les espaces de la surface au plafond (FIR, SIV…) : écartés de la coupe et de la liste, nommés dans « Aussi ici »
      flat: airspaces.filter(a => window.SiaAero?.surfaceToCeiling?.(a)),
      aerodromes,
      navaids: xp && E.navaids ? [...navaids, ...xp.navaids] : navaids,
      airways: xp && (E.airwaysLow || E.airwaysHigh) ? [...airways, ...xp.airways] : airways,
      moraCells,
      obstacles,
      cities,
      vrp,
      points: xp && E.rnavPoints ? [...points, ...xp.points] : points,
      // les zones X-Plane lues pour cette emprise : la ligne de légende des Couches (layers.js) n'est là qu'avec elles
      xpZones: xp && (E.navaids || E.rnavPoints || E.airwaysLow || E.airwaysHigh) ? xp.zones : [],
      aar,
      nat: cleanNat(nat)
    },
    empty: !airspaces.length && !aerodromes.length && !navaids.length,
    failed
  };
}
/** Relit les éléments pour l'emprise b (une lecture à la fois ; la dernière demandée gagne). */
export async function refresh(b, corridor = 0) {
  if (!S || S.loadingFor) {
    if (S) S.pending = [b, corridor];
    return;
  }
  S.loadingFor = b;
  const gen = S.dataGen || 0; // une arrivée pendant la lecture : relue après (fresh() faux), jamais une remise à zéro
  try {
    // lecture en échec : rien cette fois, relue quand la vue sort de b
    const got = await loadData(b, corridor).catch(() => null);
    if (!S) return;
    if (!got) { // lecture en échec : ce qui est montré reste (SOG-0349), la vue est relue quand elle sort de ce qu'elle a
      S.loadFailedAt = Date.now();
      return;
    }
    S.data = {
      ...got,
      gen
    }; // remplacées d'un coup : l'image suivante a toutes les nouvelles
    status();
    legendSync(); // la puce « i » dit une lecture autour du vol seulement
  } finally {
    if (S) {
      S.loadingFor = null;
      const next = S.pending;
      S.pending = null;
      if (next && (!within(next[0], S.data?.box) || next[1] !== S.data?.corridor || !fresh())) refresh(...next);
      else schedule();
    }
  }
}
