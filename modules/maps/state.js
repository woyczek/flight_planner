// V3 maps — état partagé des fichiers du module Carte (modules/maps/SPEC.md § 1) : l'état du montage (S, remis à null au
// démontage), ce qui vit le temps de la page (keep), les petites aides communes et le chargement des fichiers à la demande
// (meta.lazy). Les autres fichiers l'importent tous par ce même chemin ('./state.js', sans empreinte) : une seule instance.

import {
  formatLevel
} from '../../frame/lib/route_text.js';
import {
  R_NM
} from '../../frame/lib/geo.js';

/** État du montage courant (null hors montage). Lecture : import { S } (liaison vivante) ; écriture : setS(). */
export let S = null;
/** Pose l'état du montage (mount) ou l'efface (unmount). */
export const setS = v => {
  S = v;
};

/** Ce qui vit le temps de la page, d'un montage à l'autre (jamais sur l'appareil) : position de la feuille, dessin choisi
 *  (profil ou coupe), fenêtre de la route { sig, from, to }, aide du mode Édition déjà dite, dernier toucher, cadrage de
 *  l'utilisateur. */
export const keep = {
  sheet: 'default',
  view: 'profile',
  win: null,
  touchAt: -1e9,
  // cadrage de l'utilisateur { sig, center, zoom } : gardé pour ce vol-là seulement (signature flightSig, SPEC § 5)
  cam: null,
  // SOG-0874 : la fiche de terrain ouverte au démontage { sig, icao, name, lat, lon, scroll }, rouverte au retour pour ce vol (ad_back.js)
  adPin: null,
  // SOG-0608 : ce que le stockage a REFUSÉ d'écrire (plein, panne), gardé EN MÉMOIRE seulement (aucun repli vers un autre stockage) à travers le démontage : le pilote va libérer de
  // la place dans Réglages, la Carte réécrit au retour. refused : chemin du vol → { base, mine } (l'édition de la route : ce que la Carte avait lu, ce qu'elle en a fait) ;
  // refusedLeave : chemins des vols dont la sortie de la mission (la croix de la fenêtre) n'a pas pu être écrite
  refused: new Map(),
  refusedLeave: new Set(),
  // SOG-0608 / SOG-0607 : les travaux DÉCLARÉS au cadre comme tenus en mémoire seulement (clé → la fonction qui les relâche) ; ils survivent au démontage, c'est l'écriture confirmée qui relâche
  held: new Map()
};
/** The laid chart's two calls into the Map's drawing (21 Dec 2026): `draw`, a full drawing asked (draw.js gives its scheduler), `off`, its canvases emptied
 *  (laid_split.js splitOff). chart_overlay.js calls them here and imports neither file: Maintenance › Cartes imports its render (modules/data planches_map.js),
 *  and their graph would follow it there (case I26). Nothing until the Map has loaded them. */
export const layHooks = {
  draw: () => {},
  off: () => {}
};
/** Les quatre textes d'une ligne de texts.js, en { fr, en, de, es } (ce que ctx.memoryOnly attend). */
export const four = row => ({
  fr: row[0],
  en: row[1],
  de: row[2],
  es: row[3]
});
/** La note d'une écriture refusée : MA tête, la cause écrite par le cadre (ctx.writeFailText : « {tête} : {cause} », le texte brut du navigateur au diagnostic seulement) ; `file` : le nom du fichier
 *  refusé. Jamais la cause écrite ici, ni l'erreur ré-enveloppée. Sans ce service (un cadre plus ancien) : la tête seule. */
export const failNote = (ctx, head, e, file) => ctx.writeFailText?.(e, head, file) || head;
/** Déclare au cadre, UNE fois par clé, un travail tenu en mémoire seulement (« route de la carte ») : son avertissement du navigateur reste armé tant qu'une écriture ne l'a pas relâché. */
export function holdMemory(ctx, key, what, e) {
  if (!keep.held.has(key)) keep.held.set(key, ctx.memoryOnly?.(what, e) || (() => {}));
  paintUnsaved();
}
/** SOG-0707 : le signe « Non gardé » de la Carte (celui du cadre, mêmes mots) est montré tant qu'un travail de la Carte n'est tenu qu'en mémoire (keep.held), caché dès qu'il est écrit ; écrit seulement si cela change. */
export function paintUnsaved() {
  const el = S?.unsavedEl;
  if (el && el.hidden === (keep.held.size > 0)) el.hidden = keep.held.size === 0;
}
/** Une écriture CONFIRMÉE : le travail de cette clé n'est plus tenu en mémoire seulement. */
export function releaseMemory(key) {
  keep.held.get(key)?.();
  keep.held.delete(key);
  paintUnsaved();
}

/** Mètres dans un mille nautique (distances de la coupe en mètres, affichées en NM). */
export const FT_NM = 1852;
/** Texte échappé pour du HTML. */
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
/** Ce que setHtml a écrit dans chaque élément (la dernière chaîne). */
const WRITTEN = new WeakMap();
/** Écrit html dans el seulement s'il diffère de ce que CETTE fonction y a écrit en dernier ; vrai si elle a écrit. Jamais comparé à el.innerHTML : le navigateur redonne un autre HTML que celui
 *  écrit (« <line/> » d'un <svg> devient « <line></line> », une apostrophe droite écrite &#39; revient « ' »), le texte semblerait changé à chaque dessin et ses éléments seraient remplacés
 *  sous le pointeur entre l'appui et le relâchement : le clic n'aurait pas lieu (SOG-0392). Un élément que le code remplit ailleurs par un autre chemin ne passe pas par ici. */
export function setHtml(el, html) {
  if (!el || WRITTEN.get(el) === html) return false;
  WRITTEN.set(el, html);
  el.innerHTML = html;
  return true;
}
/** Texte traduit d'une ligne [fr, en, de, es] (ctx.t), avec ses valeurs. */
export const tt = (row, v) => S.ctx.t(row, v);
/** La case « Points de report VFR » de Couches (SOG-0946, l'ergonome, 18/12) : elle commande les points de report ET les séquences entre eux, partout —
 *  la couche générale, le terrain survolé, l'épinglé, le départ et l'arrivée en vue VFR. Les tours de piste et les flèches de main sont dessinés sur ces mêmes
 *  terrains (l'ergonome, 20 déc. 2026), selon leur case « Tours de piste VFR » (circOn), pas celle-ci. Sans profil lu : cochée (le dessin d'avant). */
export const vrpOn = () => S?.profile?.elements?.vrpPoints !== false;
/** La case « Tours de piste VFR » (l'ergonome, 18 déc. 2026) : les traits des tours de piste et les mains ; comme « Points de report VFR », cochée d'origine. */
export const circOn = () => S?.profile?.elements?.vfrCircuits !== false;
/** Le tour de piste d'un terrain montré (traits trouvés et relus, mains) est-il dessiné ? La règle des points de report (l'ergonome, 20 déc. 2026 : les mêmes TERRAINS,
 *  vfr.js vfrShown, et le même défaut PAR VUE que les points de report, layers.js layerDefaults) ; chaque couche obéit à SA case, jamais une case qui en commande
 *  une autre : celle-ci, « Tours de piste VFR ». */
export const circDrawn = () => circOn();

/** C (the ergonomist, 20 Dec 2026, « par zoom »): the zooms of THIS drawing of the Map, set by draw.js before the pass — `near`, the view at or past the
 *  threshold where the runway numbers are drawn (S.runwayZoom, the existing threshold: no number, no circuit, no head, no hand arrow, no label); `vrp`, the
 *  view at or past the threshold of the reporting points (the profile's zoom table). Outside a drawing of the Map (no zoom known): drawn. */
export const vfrNear = () => S.vfrZoom?.near !== false;
// The threshold of the reporting points rules the GENERAL display only: an aerodrome the pilot pinned or hovers (S.vfrPin, S.vfrPreview) keeps, under it, what it
// showed before C — its reporting points, their links and its itineraries in thin lines (the ergonomist, 21 Dec 2026, on D27: what is shown never vanishes without
// a reason said; a card that lists five points beside a map that shows none reads as a fault). Never its circuits nor its signs: those follow vfrNear.
// The aerodromes the pilot touched on this screen (S.vfrKept, the user, 31 Dec 2026: « ils ne restent pas ») keep it too.
export const vfrVrpZoom = (icao = null) => S.vfrZoom?.vrp !== false || !!icao && (icao === S.vfrPin || icao === S.vfrPreview || !!S.vfrKept
  ?.has(icao));
/** An aerodrome shown ONLY because it is in the view (vfr.js vfrViewSync), not touched, hovered, pinned nor of the VFR flight: its tracks, hands and chart state
 *  are not read (circuits.js loaders) while VIEW_TRACKS is false — the ergonomist, 31 Dec 2026: the tracks of an aerodrome not touched wait for AeroDB's written
 *  word that reading the candidates of a page never computes nor downloads; its reporting points and links are shown. */
export const VIEW_TRACKS = false;
export const viewOnlyAd = icao => {
  if (VIEW_TRACKS || !(S?.vfrViewAds || []).includes(icao) || icao === S.vfrPin || icao === S.vfrPreview || S.vfrKept?.has(icao))
    return false;
  const pts = S.route?.points || [];
  return !(vfrView() && [pts[0], pts[pts.length - 1], ...[S.route?.altn].flat()].some(p => String(p?.id || '').toUpperCase() === icao));
};
/** Les vues VFR de la Carte : la famille des modes VFR (ses seuils de zoom, layers.js), et pour le contenu VFR d'un terrain (SOG-0959, l'ergonome, 18 déc. 2026 :
 *  « En vue topo, on veut aussi les données vfr ») : en topo se montre exactement ce que montre la vue VFR, sous les mêmes règles. */
export const VFR_MODES = Object.freeze(['vfr', 'topo']);
/** La vue est-elle une vue VFR (VFR_MODES) ? LE test du départ et de l'arrivée montrés (les tours de piste et les mains suivent, l'ergonome, 20 déc. 2026) et de la mention de la VAC. */
/** Un vol qui a une partie VFR (route.rules, la lettre que Carburant écrit : V, Y ou Z) ; un vol écrit sans elle : non. */
export const vfrFlight = () => /^[VYZ]$/.test(String(S?.route?.flight?.route?.rules ?? ''));
/** Le mode que la vue dessine : le choix du pilote ; « auto » devient « vfr » pour un vol qui a une partie VFR (l'ergonome, 18 déc. 2026, alpha 7 : un vol Y finit en VFR,
 *  c'est à l'arrivée qu'il faut le tour de piste), sinon reste l'IFR du niveau du vol. Le choix gardé (S.preset, ui.json) ne change pas. */
export const viewMode = () => modeOf(S?.preset, S?.route?.flight?.route?.rules);
/** La règle de viewMode pour un choix preset et les règles rules d'un vol, sans l'état de la Carte (SOG-1024 : le profil d'affichage pur, lib/profile_of.js). */
export const modeOf = (preset, rules) => preset === 'auto' && /^[VYZ]$/.test(String(rules ?? '')) ? 'vfr' : preset;
export const vfrView = () => VFR_MODES.includes(viewMode());
/** Chemin du vol courant du pilote. */
export const flightPath = () => `pilot/${S.ctx.identity?.trigram || 'ANON'}/current_flight.json`;
/** Niveau écrit selon l'altitude de transition de la compagnie (« FL060 », « 3 500 ft » dessous : SPEC § 4). */
export const level = ft => formatLevel(ft, S?.ctx.airline?.transitionFt);
/** Hauteur lisible (relief, MORA, obstacles) : toujours en pieds. */
export const altTxt = ft => `${Math.round(ft).toLocaleString(S.ctx.lang())} ft`;
/** Distance en NM à la façon de la langue : une décimale sous 10 NM (« 3,2 »), aucune au-delà. */
export const nmTxt = v => v.toLocaleString(S.ctx.lang(), {
  minimumFractionDigits: v < 10 ? 1 : 0,
  maximumFractionDigits: v < 10 ? 1 : 0
});
/** Lecture d'une tuile d'altitude Terrarium par la couche réseau du cadre (SPEC § 2.1) : load(url) → Blob, rejetée hors
 *  ligne ou sur une réponse en erreur ; donnée aux briques (relief du profil, courbes de niveau), qui n'appellent jamais fetch.
 *  Le ctx est pris à la création : une tuile qui arrive après le démontage ne lit pas S. */
export const tileLoader = ctx => async url => {
  const r = await ctx.net.fetch(url);
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.blob();
};
/** Points volés du vol courant, ceux de la route et de ses procédures choisies (frame/lib/current_flight.js flownPath, rangés dans
 *  S.route par data.js : longitudes continues, nm = distance cumulée) ; sans eux, les points de la route. La seule base des
 *  distances du profil, des marques NM, du curseur et des heures. */
export const flownPts = () => S?.route?.flown?.length > 1 ? S.route.flown : S?.route?.points || [];
/** Points de la route que le chemin garde : sans eux, ceux qu'une SID ou une STAR remplace (après la jonction de la STAR sur un
 *  point de la route, ni marque, ni nom, ni barbule pour les points qu'elle court-circuite) ; sans procédure, tous. pts : des
 *  points de la route (S.route.points ou route.points du vol), comparés par nom et position. */
export function keptRoute(pts) {
  const path = S?.route?.path;
  if (!path?.length || path.every(p => p.origin === 'route')) return pts || [];
  const kept = path.filter(p => p.origin === 'route');
  return (pts || []).filter(p => kept.some(k => String(k.id ?? '') === String(p?.id ?? '') && Math.abs(+k.lat - +p.lat) < 1e-6 &&
    Math.abs(((+k.lon - +p.lon) % 360 + 540) % 360 - 180) < 1e-6));
}
/** Les points d'un tracé en coordonnées de la vue, à raison d'un point par pixel : un point à moins d'un pixel du dernier gardé est omis (le
 *  dernier point est toujours gardé). Une route de milliers de NM n'a pas plus de points à tracer que de pixels. */
export function thinPx(q) {
  if (!q || q.length < 3) return q || [];
  const out = [q[0]];
  for (let i = 1; i < q.length - 1; i++) {
    const l = out[out.length - 1];
    if (Math.abs(q[i].x - l.x) >= 1 || Math.abs(q[i].y - l.y) >= 1) out.push(q[i]);
  }
  out.push(q[q.length - 1]);
  return out;
}
/** Le grand cercle de a à b (points { lat, lon }), `n` tronçons : [{ lat, lon }] avec des longitudes continues (au plus 180° d'écart avec
 *  le départ) ; nm : sa longueur. Rend null pour deux points confondus (moins de 5 NM) ou antipodaux. */
export function greatCircle(a, b, n = 48) {
  const R = Math.PI / 180,
    v = p => [Math.cos(p.lat * R) * Math.cos(p.lon * R), Math.cos(p.lat * R) * Math.sin(p.lon * R), Math.sin(p.lat * R)],
    A = v(a),
    B = v(b),
    d = Math.acos(Math.max(-1, Math.min(1, A[0] * B[0] + A[1] * B[1] + A[2] * B[2]))),
    nm = d * R_NM;
  if (!(nm >= 5) || Math.PI - d < 1e-6) return null;
  const pts = [];
  let last = +a.lon;
  for (let i = 0; i <= n; i++) {
    const f = i / n,
      k1 = Math.sin((1 - f) * d) / Math.sin(d),
      k2 = Math.sin(f * d) / Math.sin(d),
      x = k1 * A[0] + k2 * B[0],
      y = k1 * A[1] + k2 * B[1],
      z = k1 * A[2] + k2 * B[2];
    let lon = Math.atan2(y, x) / R;
    lon += Math.round((last - lon) / 360) * 360; // continue : pas de saut à la ligne de changement de date
    last = lon;
    pts.push({
      lat: Math.atan2(z, Math.hypot(x, y)) / R,
      lon
    });
  }
  return {
    pts,
    nm
  };
}
/** Vrai si le montage est sur une carte de mission : celle de l'adresse (#maps?mission=…) ou, sans adresse, celle du vol courant
 *  (flight.mission, écrit par « Préparer ce vol ») tant que le bandeau n'est pas retiré (#maps?flight=1). S.missionId la nomme. */
export const onMission = () => !!S?.missionId;

/** Longitude à envoyer à un service ou à lire dans un fichier d'aerodb : dans [-180, 180[ ; une longitude qui y est déjà est
 *  rendue telle quelle (pas de bruit d'arrondi sur un vol ordinaire). */
export const outLon = lon => lon >= -180 && lon < 180 ? lon : ((((lon + 180) % 360) + 360) % 360) - 180;
/** Écart de longitude a − b ramené à ]-180, 180] (deux positions de part et d'autre de la ligne de changement de date). */
export const dLon = (a, b) => {
  const d = a - b;
  return d - 360 * Math.round(d / 360);
};

/** Écrit un attribut data-* seulement s'il change. */
export function setData(el, k, v) {
  if (el.dataset[k] !== v) el.dataset[k] = v;
}
/** Nom d'un bouton (infobulle et nom accessible) ; écrit seulement s'il change. */
export function setLabel(b, label) {
  if (b.title !== label) b.title = label;
  if (b.getAttribute('aria-label') !== label) b.setAttribute('aria-label', label);
}
/** aria-pressed d'un bouton bascule ; écrit seulement s'il change. */
export function setPressed(b, on) {
  const v = String(!!on);
  if (b.getAttribute('aria-pressed') !== v) b.setAttribute('aria-pressed', v);
}
/** Élément montré ou caché (hidden) ; écrit seulement s'il change. */
export function show(el, on) {
  if (el.hidden === !!on) el.hidden = !on;
}
/** Puce ou bouton désactivé (disabled et aria-disabled) ou actif ; jamais retiré ; écrit seulement si l'état change. */
export function setOff(b, off) {
  // grisée, jamais `disabled` (le relais, 14 déc. 2026) : une puce grisée reçoit le toucher et dit sa cause — au téléphone une infobulle
  // est muette ; isOff lit cet état
  if (b.disabled) b.disabled = false;
  const v = String(!!off);
  if (b.getAttribute('aria-disabled') !== v) b.setAttribute('aria-disabled', v);
}

/** Vrai si la puce est grisée (setOff). */
export const isOff = b => b?.getAttribute('aria-disabled') === 'true';

// ---------------------------------------------------------------- fichiers chargés à la demande (meta.lazy)
/** Fichiers du module chargés à leur premier usage : le mode Édition, la page de réglage des seuils. */
const LAZY = {
  edit: 'edit.js',
  find: 'find.js',
  tune: 'tune.js'
};
const loaded = {},
  loading = {};
/** Le fichier name s'il est déjà chargé, sinon null (un dessin ne l'attend jamais). */
export const got = name => loaded[name] || null;
/** Charge le fichier name (une fois par page) : promesse de son module. */
export function need(name) {
  return loading[name] ||= import(new URL(`${LAZY[name]}?v=0`, import.meta.url).href).then(m => loaded[name] = m, e => {
    delete loading[name]; // hors ligne sans copie : redemandé au geste suivant
    throw e;
  });
}

/** Les données d'événement que porte un mouvement de caméra DU MODULE (cadrage, suivi) : MapLibre les remet à ses « movestart » et « moveend »,
 *  qui ne passent alors jamais pour un geste du pilote, quel que soit l'ordre de deux mouvements du module (un cadrage animé qui en arrête un
 *  autre fait tirer le « moveend » du premier avant le « movestart » du second : le drapeau selfMove serait vidé entre les deux). */
export const MODULE_MOVE = Object.freeze({
  module: true
});
/** Réglages de l'écran gardés sur cet appareil (cache/maps/ui.json) : mode et couches par mode (seulement ce qui diffère des
 *  valeurs de départ, SPEC § 6.7). */
export const saveUi = () => S.ctx.data.put('cache/maps/ui.json', {
  preset: S.preset,
  layers: S.layers || {},
  ...(Number.isFinite(S.layOpacity) ? {
    opacity: S.layOpacity // l'opacité de la carte posée, réglée au curseur de sa pastille (chart_overlay.js layOpacity)
  } : {}),
  mission: S.mthemes || {} // la vue retenue par carte de mission (SOG-0171) : « <mission>|<fichier> » → vfr | ifr | base | yaml
}).catch(() => {});
