// V3 maps — la couche « sol » : voies de circulation, postes de stationnement et points d'attente du départ et de l'arrivée
// (V3_SPECIFICATION § 10.40, SOG-0046 ; modules/maps/SPEC.md § 5.2). Les données viennent d'AeroDB (ctx.aerodb.ground(icao) : un petit
// fichier par terrain, OpenStreetMap, ODbL) ; sans cette fonction, ni couche ni bouton. Règle de coût (D68, < 16 ms par image) :
// seulement avec un terrain du vol (départ, arrivée) et à partir du zoom 13 ; traits à z ≥ 13, noms des voies à z ≥ 15, postes et
// points d'attente (points + noms) à z ≥ 16 ; jamais d'aprons remplis ; pendant un geste, les traits seuls. Le panneau est une liste
// de la feuille (copiée de choose.js) : un champ de filtre (sous-chaîne sans casse ni accent), des puces par nature, une ligne par
// élément ; le survol ou le focus d'une ligne la surligne sur la carte (setGroundHl), un toucher la cadre ; de la carte vers la liste,
// un toucher à moins de 6 px d'un trait ou d'un point (groundAt). Le fichier est une entrée non fiable (§ 10.36) : nombres bornés, noms
// tronqués et échappés, effectifs plafonnés.

import {
  S,
  tt,
  esc,
  setData,
  onMission
} from './state.js';
import {
  TX
} from './texts.js';
import {
  openData,
  endData
} from './sheet_view.js';
import {
  schedule
} from './draw.js';
import {
  refreshAdCard
} from './vfr.js';
import {
  stripMarks
} from '../../frame/lib/text.js';
import {
  oppositeRunway
} from '../../frame/lib/wind.js';
import {
  runwaysOf,
  runwayVector,
  runwayPoint,
  wantRunways
} from './procs.js';

export const Z_LINE = 13, // un cran plus tôt qu'avant (SOG-0195 : « les taxiways apparaissent trop tard au zoom »)
  Z_NAME = 15,
  Z_HOLD =
  14, // le zoom des points d'attente et de leur nom (SOG-0518 ; décision d'écran de l'utilisateur, Q-0127 : 14, « essayons, on verra à l'usage » ; les voies principales viennent à 13)
  Z_PARK = 16,
  // le point d'attente : cartouche rouge, lettres blanches grasses (contraste 5,9 : 4,5 est le minimum de lecture), 12 px, 16 de haut (SOG-0297)
  // le code couleur des panneaux d'un terrain (SOG-0297, SOG-0252 : ce sont les couleurs du terrain, pas celles du design) : une voie jaune sur noir (une position), un point d'arrêt blanc sur rouge, une aire noir sur blanc
  // le contexte de dessin de la Carte est thématique (render.js themed : blanc → papier du design, noir → encre, et toute couleur pleine trop proche du fond est foncée ou éclaircie) : les panneaux
  // d'un terrain s'écrivent sur le contexte brut (rawCtx), jamais retouchés
  TWY_BG = '#000000',
  TWY_FG = '#ffcc00',
  APRON_BG = '#ffffff',
  APRON_FG = '#000000',
  HOLD_BG = '#c8102e',
  HOLD_FG = '#ffffff',
  HOLD_FONT = 12,
  HOLD_H = 16,
  HIT_PX = 6,
  ROWS_MAX = 40,
  ATTRIBUTION = '© OpenStreetMap contributors, ODbL';
// zoom de la Carte (MapLibre, celui des autres seuils : COVER_ZOOM, runwayZoom) ; la tolérance absorbe l'arrondi de la vue (14 posé → 13,9999)
const at = (z, min) => z >= min - .02;
const KINDS = ['twy', 'apron', 'park', 'hold'],
  CAPS = {
    items: 4000,
    points: 600
  };

const G = () => S.ground ||= {
  cache: new Map(), // ICAO → { status: 'loading' | 'ok' | 'none', items, source, attribution }
  hl: null, // id surligné
  q: '', // filtre du panneau
  kinds: {
    twy: true,
    apron: true,
    park: true,
    hold: true
  },
  icao: '', // terrain du panneau
  st: new Map(), // ICAO → { state: 'reading' | 'failed' | 'ok' | 'none' | 'busy', reason, message, procs, running } : la lecture du sol (AeroDb.groundStatus)
  auto: new Set(), // terrains dont la Carte a déjà demandé la lecture d'elle-même (une fois : un échec se dit, il ne se rejoue pas tout seul)
  drawn: new Map(), // id → vrai si son nom a trouvé une place au dernier dessin
  hits: [] // { id, x, y | segs } en coordonnées de la vue
};
/** Le repère d'un point d'arrêt : « W28＠02/20 » (le repère, puis la piste) se lit « W28 » ; la piste reste dans la ligne de la liste (SOG-0297). */
// le contexte muet du premier tour de la passe de collision (aero_symbols.js `muted` : des méthodes à lui, qui ne font rien) reste muet : le contexte brut de son canevas peindrait au premier tour, à la place
// provisoire de chaque panneau, un fantôme sous le panneau du second (SOG-0327 : « supperposition de deux LNA »)
const isMuted = c => Object.prototype.hasOwnProperty.call(c, 'measureText');
const rawCtx = c => isMuted(c) ? c : c.canvas?.getContext?.('2d') || c;
const holdMark = name => String(name || '').split(/[＠@]/)[0].trim() || String(name || '');
/** Distance maximale (m) entre un point d'attente et la voie où il se trouve (SOG-0518 : OpenStreetMap pose le point d'attente sur un nœud de la voie, à 0 à 5 m). */
const HOLD_ON_TWY_M = 5;
/** Les points d'attente dont le nom est celui de la voie où ils se trouvent : leur étiquette ferait doublon avec celle de la voie (EGLL : « A10E » sur un raccord « A10E », 37 noms ; SOG-0518, refus de recette) ; leur
 *  trait rouge reste, sans nom. Calculé une fois par fichier (rec.dup : l'ensemble des identifiants). */
function dupHolds(rec) {
  if (rec.dup) return rec.dup;
  const byName = new Map(),
    out = new Set();
  for (const it of rec.items)
    if (it.kind === 'twy' && it.name) {
      const k = fold(it.name);
      if (!byName.has(k)) byName.set(k, []);
      byName.get(k).push(it);
    }
  for (const h of rec.items) {
    const ways = h.kind === 'hold' && h.name ? byName.get(fold(holdMark(h.name))) : null,
      p = h.point || h.line?.[0];
    if (!ways || !p) continue;
    const ky = 110540,
      kx = 111320 * Math.cos(p[1] * Math.PI / 180);
    if (ways.some(w => w.line.some((a, i) => {
        const b = w.line[i + 1];
        if (!b) return false;
        const ax = (a[0] - p[0]) * kx,
          ay = (a[1] - p[1]) * ky,
          dx = (b[0] - a[0]) * kx,
          dy = (b[1] - a[1]) * ky,
          L = dx * dx + dy * dy,
          t = L ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / L)) : 0;
        return Math.hypot(ax + t * dx, ay + t * dy) <= HOLD_ON_TWY_M;
      }))) out.add(h.id);
  }
  return rec.dup = out;
}
/** Le groupe d'un élément : sa nature et son nom (OpenStreetMap découpe une voie en plusieurs tronçons : une ligne de la liste, tous les tronçons surlignés). */
export const grpOf = it => `g:${it.kind}:${it.name}`;
// sans accents et en minuscules, SANS rogner (foldLower rognerait) : la primitive du cadre
const fold = s => stripMarks(s).toLowerCase();
const finite = (v, lo, hi) => Number.isFinite(+v) && +v >= lo && +v <= hi;
const ll = p => Array.isArray(p) && finite(p[0], -180, 180) && finite(p[1], -90, 90) ? [+p[0], +p[1]] : null;

/** Le fichier d'un terrain, nettoyé : { items: [{ id, kind, name, line | point, box }], source, attribution } ; null si rien d'utilisable. */
export function sanitize(raw) {
  if (!raw || typeof raw !== 'object' || !Array.isArray(raw.items)) return null;
  const items = [],
    seen = new Set();
  for (const it of raw.items.slice(0, CAPS.items)) {
    if (!it || typeof it !== 'object' || !KINDS.includes(it.kind)) continue;
    const id = String(it.id ?? '').slice(0, 40),
      name = String(it.name ?? '').replace(/[\u0000-\u001f<>]/g, '').trim().slice(0, 24);
    if (!id || seen.has(id)) continue;
    let o;
    if (it.kind === 'apron') { // une aire de trafic : son contour et son centre (où se pose son nom), jamais remplie
      const line = Array.isArray(it.line) ? it.line.slice(0, CAPS.points).map(ll).filter(Boolean) : [],
        p = ll(it.point);
      if (!p || (line.length && line.length < 3)) continue;
      o = {
        point: p,
        ...(line.length ? {
          line
        } : {})
      };
    } else if (Array.isArray(it.line)) {
      const line = it.line.slice(0, CAPS.points).map(ll).filter(Boolean);
      if (line.length < 2) continue;
      o = {
        line
      };
    } else {
      const p = ll(it.point);
      if (!p) continue;
      o = {
        point: p
      };
    }
    seen.add(id);
    const pts = o.line || [o.point];
    items.push({
      ...(it.gate === true ? {
        gate: true // une porte (et non un poste de stationnement)
      } : {}),
      id,
      kind: it.kind,
      name,
      ...o,
      box: [Math.min(...pts.map(p => p[0])), Math.min(...pts.map(p => p[1])), Math.max(...pts.map(p => p[0])), Math.max(...pts.map(p =>
        p[1]))]
    });
  }
  return items.length ? {
    items,
    cycle: /^\d{4}-\d{2}-\d{2}$/.test(raw.cycle) ? raw.cycle : '',
    source: String(raw.source ?? '').slice(0, 20),
    attribution: String(raw.attribution ?? '').slice(0, 80)
  } : null;
}

/** Les terrains qui peuvent porter la couche : départ, arrivée et dégagement du vol (majuscules, quatre lettres), dans cet ordre ; puis, hors du vol
 *  (l'utilisateur, 15/12 : « on ne peut pas lire […] le sol, si ce n'est pas un AD de la route »), le terrain épinglé et celui du panneau du sol, seulement
 *  quand AeroDB a donné son sol (groundHas : rien n'est lu ni demandé de plus pour eux). */
export function groundIcaos() {
  if (onMission() || !S.ctx?.aerodb || typeof S.ctx.aerodb.ground !== 'function') return [];
  const r = S.route?.flight?.route,
    pts = S.route?.points || [],
    four = x => String(x || '').toUpperCase(),
    ids = [r?.dep || pts[0]?.id, r?.arr || pts.at(-1)?.id, S.route?.altn?.id || r?.altn].map(four).filter(x => /^[A-Z0-9]{4}$/.test(x)),
    off = [S.vfrPin, S.dpanel === 'ground' ? S.ground?.icao : ''].map(four).filter(x => recOf(x)?.items);
  return [...new Set([...ids, ...off])];
}
/** AeroDB donne-t-il le sol de ce terrain ? true, false, ou null tant que son fichier n'est pas lu (il l'est alors, une fois : la fiche épinglée de ce
 *  terrain est redite à son arrivée). La règle du bouton « Sol » d'un terrain hors du vol. */
export function groundHas(icao) {
  const k = String(icao || '').toUpperCase(),
    rec = recOf(k);
  if (!rec) {
    if (!/^[A-Z0-9]{4}$/.test(k) || typeof S.ctx?.aerodb?.ground !== 'function') return false;
    load(k);
    return null;
  }
  return rec.status === 'loading' ? null : !!rec.items;
}

/** Lit (une fois par terrain) le fichier du sol ; le dessin est redemandé à son arrivée. */
function load(icao) {
  const g = G();
  if (g.cache.has(icao)) return;
  g.cache.set(icao, {
    status: 'loading'
  });
  const ctx = S.ctx;
  Promise.resolve().then(() => ctx.aerodb.ground(icao)).catch(() => null).then(raw => {
    if (S?.ctx !== ctx) return;
    const ok = sanitize(raw);
    g.cache.set(icao, ok ? {
      status: 'ok',
      ...ok
    } : {
      status: 'none'
    });
    if (g.icao === icao && S.dpanel === 'ground') render();
    // la fiche de ce terrain dit maintenant si elle a un sol (groundHas) — seulement quand c'est elle qui est ouverte : redessinée, elle prendrait la place du panneau
    // du sol (D120)
    if (S.vfrPin === icao && S.dpanel === 'ad') refreshAdCard();
    schedule();
  });
}
const recOf = icao => G().cache.get(icao);
/** Le sol d'un terrain vient d'être lu avec les procédures (AeroDB : on('change', { ground: OACI })) : le fichier est relu, la liste du
 *  panneau (ouverte ou non) et le dessin le montrent aussitôt. Rien à faire si la Carte n'avait pas demandé ce terrain. */
export function groundChanged(icao, failed = false) {
  const k = String(icao || '').toUpperCase();
  if (!S) return;
  status(k); // l'état de la lecture du sol (AeroDB.groundStatus : lecture, lu, non lu et pourquoi) : le panneau le dit
  if (failed || !S.ground?.cache.has(k)) return;
  S.ground.cache.delete(k);
  load(k);
}
/** L'état de la lecture du sol d'un terrain (AeroDb.groundStatus, tenu par le lanceur, même après un rechargement) : gardé, la liste redessinée. */
async function status(icao) {
  const api = S?.ctx?.aerodb;
  if (typeof api?.groundStatus !== 'function') return;
  const ctx = S.ctx;
  let st = null;
  try {
    st = await api.groundStatus(icao);
  } catch {
    st = null;
  }
  if (S?.ctx !== ctx || !st || typeof st !== 'object') return;
  G().st.set(icao, {
    state: ['reading', 'failed', 'ok', 'none', 'busy'].includes(st.state) ? st.state : 'none',
    procs: st.procs === true, // SOG-0841 (2a) : les procédures du terrain lues, son sol jamais tenté
    running: st.running && typeof st.running === 'object' ? st.running : null, // lu par busy.text du cadre seulement (champs bornés)
    reason: ['busy', 'too-soon', 'failed', 'no-data'].includes(st.reason) ? st.reason : 'failed',
    message: typeof st.message === 'string' ? st.message.replace(/[\u0000-\u001f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0,
      160) : ''
  });
  if (st.state === 'ok' && !recOf(icao)?.items) { // le fichier est arrivé sans qu'on l'attende
    G().cache.delete(icao);
    load(icao);
  }
  render();
}
/** Le sol d'un terrain du vol qui doit être dessiné n'a jamais été lu (état « none », SOG-0203 : procédures lues avant SOG-0135) : la Carte le demande d'elle-même, une
 *  seule fois par terrain, sauf si le lanceur dit qu'une lecture est en cours ou qu'elle a échoué (le panneau dit alors pourquoi et offre « Réessayer »).
 *  SOG-0841 (2a, D) : une lecture SANS geste, par l'entrée d'AeroDB (readGroundAuto : il la marque, elle cède à tout geste du pilote, un poste
 *  occupé la tait) ; l'état dit est celui d'AeroDB (groundStatus, redemandé une fois la lecture partie), jamais déduit ici. */
function autoRead(icao) {
  const g = G(),
    api = S.ctx.aerodb;
  if (g.auto.has(icao) || typeof api?.readGroundAuto !== 'function') return;
  g.auto.add(icao);
  const ctx = S.ctx;
  status(icao).then(() => {
    if (S?.ctx !== ctx) return;
    const st = g.st.get(icao)?.state;
    // SOG-0841 (2a) : « busy » est « pas maintenant » (le lanceur reprend la lecture sans geste) : la Carte ne la redemande pas
    if (['failed', 'reading', 'ok', 'busy'].includes(st)) return;
    const done = (async () => api.readGroundAuto(icao, {
      why: 'screen-open' // SOG-0916 b (c) : la Carte s'ouvre : le sol du terrain se lit (la liste des travaux du lanceur le dit)
    }))().catch(() => null); // partie tout de suite : l'état redemandé la voit
    status(icao);
    setTimeout(() => S?.ctx === ctx && status(icao), 1500);
    done.then(() => S?.ctx === ctx && groundChanged(icao, false));
  });
}
/** « Réessayer » : la lecture du sol seule (AeroDb.fetchGround), sans relire les procédures ; l'état dit « en cours » tout de suite. */
async function retry(icao) {
  const api = S?.ctx?.aerodb,
    g = G();
  if (typeof api?.fetchGround !== 'function' || g.st.get(icao)?.state === 'reading') return;
  g.st.set(icao, {
    state: 'reading',
    reason: '',
    message: ''
  });
  render();
  try {
    await api.fetchGround(icao);
  } catch {
    /* l'état dit pourquoi */
  }
  groundChanged(icao, false);
}

// ---------------------------------------------------------------- dessin
/** Le trait d'un point d'attente : une barre de 12 px en travers de la voie la plus proche (à 14 px au plus), ou null (un carré). */
function holdBar(p, segs) {
  let best = null,
    bd = 14;
  for (const [a, b] of segs) {
    const dx = b.x - a.x,
      dy = b.y - a.y,
      l2 = dx * dx + dy * dy;
    if (!l2) continue;
    const t = Math.max(0, Math.min(1, ((p.x - a.x) * dx + (p.y - a.y) * dy) / l2)),
      d = Math.hypot(a.x + t * dx - p.x, a.y + t * dy - p.y);
    if (d < bd) {
      bd = d;
      best = [dx, dy, Math.sqrt(l2)];
    }
  }
  return best && [{
    x: p.x - best[1] / best[2] * 6,
    y: p.y + best[0] / best[2] * 6
  }, {
    x: p.x + best[1] / best[2] * 6,
    y: p.y - best[0] / best[2] * 6
  }];
}
const stroke = (c, pts, w, col) => {
  c.lineWidth = w;
  c.strokeStyle = col;
  c.beginPath();
  c.moveTo(pts[0].x, pts[0].y);
  for (let i = 1; i < pts.length; i++) c.lineTo(pts[i].x, pts[i].y);
  c.stroke();
};
// SOG-0857 (l'ergonome : « la piste disparaît sous le contraste des twy ») : sur un terrain la PISTE est l'élément le plus fort à tout zoom, la voie vient après, le parking en dernier. Les voies sont fines et pâles ;
// la piste est une bande d'un seuil à l'autre, large (30 m réels, bornée à 7..16 px), de l'encre du design (clair la nuit), liserée du fond et à axe pointillé inversé
export const TWY_PX = 1.4,
  TWY_ALPHA = .5,
  RWY_M = 30,
  RWY_PX_MIN = 7,
  RWY_PX_MAX = 16,
  RWY_HALO_PX = 4;
export const twyColor = dark => dark ? `rgba(225,225,225,${TWY_ALPHA})` : `rgba(60,60,60,${TWY_ALPHA})`;
export const rwyInk = dark => dark ? '#ffffff' : '#111111';
const rwId = r => String(r?.id ?? '').trim().toUpperCase().replace(/^RW/, '');
/** Les bandes de piste des terrains `icaos` : une par paire de seuils connus (la piste et sa piste opposée dans S.runways), { a, b, wpx } en coordonnées de la vue (toC : (lat, lon) → { x, y }) ; une piste sans sa piste opposée n'a pas de bande
 *  (son vecteur de seuil se pose au-delà, hors de la bande : procs.js vecFrom). La largeur est 30 m réels, bornée à 7..16 px : plus étroite elle disparaît de loin, plus large elle écrase la voie qui la longe. */
export function runwayStrips(icaos, toC) {
  const out = [];
  for (const icao of icaos) {
    const list = (S.runways?.get(String(icao || '').toUpperCase()) || []).filter(r => Number.isFinite(+r?.lat) && Number.isFinite(+r
      ?.lon) && rwId(r));
    for (const r of list) {
      const o = list.find(x => rwId(x) === oppositeRunway(rwId(r)));
      if (!o || rwId(r) > rwId(o)) continue;
      const a = toC(+r.lat, +r.lon),
        b = toC(+o.lat, +o.lon),
        dm = Math.hypot((+o.lon - +r.lon) * 111320 * Math.cos(+r.lat * Math.PI / 180), (+o.lat - +r.lat) * 111200),
        px = Math.hypot(b.x - a.x, b.y - a.y);
      if (px > 1 && dm > 1) out.push({
        a,
        b,
        wpx: Math.max(RWY_PX_MIN, Math.min(RWY_PX_MAX, RWY_M / (dm / px)))
      });
    }
  }
  return out;
}
/** Dessine les bandes (extrémités plates : le numéro de piste, derrière le seuil, reste entier). */
export function paintStrips(c, strips, dark, halo, behind = false) {
  if (!strips.length) return;
  c.save();
  c.lineCap = 'butt';
  for (const st of strips) {
    // du dessous vers le dessus : le liseré, l'encre, l'axe pointillé ; « destination-over » (behind) écrit derrière ce qui est déjà là : l'ordre s'inverse
    const layers = [
      () => stroke(c, [st.a, st.b], st.wpx + RWY_HALO_PX, halo),
      () => stroke(c, [st.a, st.b], st.wpx, rwyInk(dark)),
      () => {
        c.setLineDash([10, 12]);
        stroke(c, [st.a, st.b], 1.5, dark ? '#111111' : '#ffffff');
        c.setLineDash([]);
      }
    ];
    for (const f of behind ? layers.reverse() : layers) f();
  }
  c.restore();
}
/** La distance (px) du segment ab au rectangle r, 0 s'ils se touchent. */
function segRectGap(a, b, r) {
  const dist = p => Math.hypot(Math.max(r.x0 - p.x, 0, p.x - r.x1), Math.max(r.y0 - p.y, 0, p.y - r.y1));
  let t0 = 0,
    t1 = 1;
  const dx = b.x - a.x,
    dy = b.y - a.y;
  for (const [p, q] of [
      [-dx, a.x - r.x0],
      [dx, r.x1 - a.x],
      [-dy, a.y - r.y0],
      [dy, r.y1 - a.y]
    ]) {
    if (!p) {
      if (q < 0) return Math.min(dist(a), dist(b), ...[{
        x: r.x0,
        y: r.y0
      }, {
        x: r.x1,
        y: r.y0
      }, {
        x: r.x1,
        y: r.y1
      }, {
        x: r.x0,
        y: r.y1
      }].map(k => distSeg(k.x, k.y, a, b)));
      continue;
    }
    const t = q / p;
    if (p < 0) t0 = Math.max(t0, t);
    else t1 = Math.min(t1, t);
  }
  if (t0 <= t1) return 0;
  return Math.min(dist(a), dist(b), ...[{
    x: r.x0,
    y: r.y0
  }, {
    x: r.x1,
    y: r.y0
  }, {
    x: r.x1,
    y: r.y1
  }, {
    x: r.x0,
    y: r.y1
  }].map(k => distSeg(k.x, k.y, a, b)));
}
/** La marge (px) entre le trait d'un point d'attente (3 px de large) et un cartouche de voie. */
const HOLD_GAP_PX = 3;
/** Un cartouche de demi-largeur w/2 et de demi-hauteur hh centré en p touche-t-il une bande (son liseré compris) ? */
const onStrip = (strips, p, w, hh) => strips.some(st => segRectGap(st.a, st.b, {
  x0: p.x - w / 2,
  y0: p.y - hh,
  x1: p.x + w / 2,
  y1: p.y + hh
}) < st.wpx / 2 + RWY_HALO_PX / 2 + 1);
/** Les points d'une ligne aux fractions f de sa longueur (les places que le nom d'une voie peut prendre en plus de ses sommets, quand une bande de piste les prend). */
function alongAt(pts, fs) {
  const cum = [0];
  for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y));
  const L = cum.at(-1);
  if (!(L > 0)) return [];
  return fs.map(f => {
    const d = L * f;
    let i = 1;
    while (i < cum.length - 1 && cum[i] < d) i++;
    const k = (d - cum[i - 1]) / ((cum[i] - cum[i - 1]) || 1);
    return {
      x: pts[i - 1].x + (pts[i].x - pts[i - 1].x) * k,
      y: pts[i - 1].y + (pts[i].y - pts[i - 1].y) * k
    };
  });
}
const inside = (pts, W, H) => pts.some(p => p.x > -40 && p.x < W + 40 && p.y > -40 && p.y < H + 40);
/** Le sol d'un terrain du vol que la vue montre n'a pas de fichier (ou sa lecture a échoué) : l'écran le dit en une ligne, une fois par terrain, au lieu de ne rien montrer (SOG-0319 : « plus de
 *  taxiways »). Pas pendant une lecture en cours, ni quand le lanceur peut encore la faire (autoRead) et ne s'est pas prononcé. */
function sayAbsent(icao) {
  const g = G(),
    st = g.st.get(icao)?.state,
    cannot = typeof S.ctx?.aerodb?.fetchGround !== 'function';
  if ((g.said ||= new Set()).has(icao) || st === 'reading' || st === 'ok' || !(cannot || g.auto.has(icao))) return;
  g.said.add(icao);
  S.ctx.notify?.(tt(TX.gAbsent, {
    icao
  }), 'warn');
}
/** La couche de ce dessin : { paint(c, pl), shown } ou null (pas de terrain du vol, zoom trop petit, rien de lu). toC : (lat, lon) → { x, y }
 *  de la vue. Le surlignement d'une piste se calcule de sa fiche (runwayVector), pas des vecteurs tracés : il ne dépend pas de runwayZoom. */
/** Le bouton « chercher une voie, un poste » de la carte (SOG-0297) : visible quand la vue montre le départ ou l'arrivée du vol, de plus près que le zoom 11, et que le sol peut être lu ; il porte le terrain
 *  (le plus proche du centre de la vue) dans data-ground, ce que lit déjà le clic des fiches (groundEvents) ; écrit seulement s'il change. */
const Z_BTN = 11;

function groundBtnSync(toC, zReal, W, H) {
  const b = S.groundBtn;
  if (!b) return;
  let icao = '';
  if (!onMission() && !S.choose && at(zReal, Z_BTN)) {
    const pts = S.route?.points || [],
      r = S.route?.flight?.route,
      ok = new Set(groundIcaos());
    let best = Infinity;
    for (const [id, p] of [
        [r?.dep || pts[0]?.id, pts[0]],
        [r?.arr || pts.at(-1)?.id, pts.at(-1)]
      ]) {
      const k = String(id || '').toUpperCase();
      if (!p || !ok.has(k)) continue;
      const q = toC(p.lat, p.lon),
        d = Math.hypot(q.x - W / 2, q.y - H / 2);
      if (q.x >= 0 && q.x <= W && q.y >= 0 && q.y <= H && d < best) {
        best = d;
        icao = k;
      }
    }
  }
  if ((b.dataset.ground || '') === icao) return;
  if (icao) b.dataset.ground = icao;
  else delete b.dataset.ground;
  b.hidden = !icao;
}
/** Une carte de mission ou le choix sur la carte : pas de bouton de recherche du sol ; rend null (la couche n'est pas dessinée). */
export function groundBtnHide() {
  const b = S.groundBtn;
  if (b && !b.hidden) {
    delete b.dataset.ground;
    b.hidden = true;
  }
  return null;
}
export function groundLayout(toC, zReal, W, H) {
  groundBtnSync(toC, zReal, W, H);
  if (!groundIcaos().length) { // pas de terrain du vol, ou AeroDB ne sait pas donner le sol : ni couche ni état
    if (S.ground) { // (les touchers et les marques ne gardent pas l'image d'avant : la liste se remplace à la fin de chaque dessin)
      S.ground.hits = [];
      S.ground.drawn = new Map();
    }
    return null;
  }
  const g = G();
  if (!at(zReal, Z_LINE)) {
    g.drawn = new Map();
    g.hits = [];
    return null;
  }
  const items = [];
  for (const icao of groundIcaos()) {
    const rec = recOf(icao);
    if (!rec) load(icao);
    else if (rec.items) {
      const dup = dupHolds(rec);
      items.push(...rec.items.map(it => ({
        ...it,
        icao,
        ...(dup.has(it.id) ? {
          sameAsTwy: true // son nom est celui de sa voie : pas d'étiquette, son trait rouge reste
        } : {})
      })));
    } else if (rec.status === 'none') {
      // seulement un terrain que cette vue montre (celui d'à côté ne se lit pas parce qu'on regarde l'autre)
      const at0 = (S.route?.points || []).find(p => String(p.id || '').toUpperCase() === icao) || (String(S.route?.altn?.id || '')
        .toUpperCase() === icao ? S.route.altn : null);
      if (at0 && inside([toC(at0.lat, at0.lon)], W, H)) {
        autoRead(icao);
        sayAbsent(icao);
      }
    }
  }
  if (!items.length && !(g.hl || '').startsWith('rwy:')) return null;
  const dark = !!S.theme?.dark,
    halo = dark ? 'rgba(0,0,0,.55)' : 'rgba(255,255,255,.7)',
    shown = [];
  for (const it of items) {
    if (!g.kinds[it.kind] && g.hl !== grpOf(it)) continue;
    if (it.kind === 'twy') {
      const pts = it.line.map(p => toC(p[1], p[0]));
      if (inside(pts, W, H)) shown.push({
        it,
        pts
      });
    } else if (it.kind === 'hold' ? at(zReal, Z_HOLD) : it.kind === 'apron' ? at(zReal, Z_NAME) : at(zReal, Z_PARK)) {
      // les points d'attente (rouges : « no entry ») avec leur nom au zoom du trait et du nom des voies principales (SOG-0518 : ils venaient à Z_NAME, après elles) ; les aires (leur nom) à Z_NAME ; les postes à Z_PARK (SOG-0195)
      const p = toC(it.point[1], it.point[0]);
      if (p.x > -10 && p.x < W + 10 && p.y > -10 && p.y < H + 10) shown.push({
        it,
        pts: [p]
      });
    }
  }
  const hl = g.hl,
    hv = g.hover && g.hover !== hl ? g.hover : null; // survolé (pas déjà choisi)
  return {
    shown,
    paint(c, pl) {
      c.save();
      c.lineCap = 'round';
      c.lineJoin = 'round';
      // SOG-0857 : l'ordre des couches, du bas vers le haut : les voies, la bande de piste, puis ce que la passe a déjà posé — la route du pilote, le nom du terrain, les numéros de piste. Le dessin de ce sol passe APRÈS
      // eux dans la passe de la Carte ; « destination-over » écrit derrière ce qui est déjà là : la bande d'abord (elle est derrière la route), les voies ensuite (elles sont derrière la bande). Les noms, les attentes
      // et les surlignages (plus bas) reviennent au mode normal, au-dessus de tout.
      const strips = runwayStrips(new Set(shown.map(s => s.it.icao)), toC);
      c.globalCompositeOperation = 'destination-over';
      paintStrips(rawCtx(c), strips, dark, halo,
        true); // sur le contexte brut : l'encre de la piste n'est pas retouchée par le thème (blanc → papier, noir → encre)
      for (const s of shown)
        if (s.it.kind === 'twy' && grpOf(s.it) !== hl) stroke(c, s.pts, TWY_PX, twyColor(dark));
      c.globalCompositeOperation = 'source-over';
      const twySegs = [];
      for (const s of shown)
        if (s.it.kind === 'twy')
          for (let k = 1; k < s.pts.length; k++) twySegs.push([s.pts[k - 1], s.pts[k]]);
      let holdMarks = 0;
      const
        holdBars = []; // SOG-0857 : le trait de chaque point d'attente dessiné (segment, ou petit carré) — un cartouche de voie ne le recouvre jamais
      for (const s of shown)
        if (s.it.kind ===
          'hold'
        ) { // le trait rouge du point d'attente : TOUJOURS dessiné, avec ou sans son nom (SOG-0327) — en travers de la voie la plus proche, sinon un carré
          const p = s.pts[0],
            bar = holdBar(p, twySegs);
          c.globalAlpha = grpOf(s.it) === hl ? 1 : .95;
          holdBars.push(bar || [{
            x: p.x - 3,
            y: p.y - 3
          }, {
            x: p.x + 3,
            y: p.y + 3
          }]);
          if (bar) stroke(c, bar, 3, '#d6173f');
          else {
            c.fillStyle = '#d6173f';
            c.fillRect(p.x - 3, p.y - 3, 6, 6);
          }
          c.globalAlpha = 1;
          holdMarks++;
        } else if (s.it.kind !== 'twy' && s.it.kind !== 'apron') {
        const p = s.pts[0];
        c.fillStyle = S.theme.accent;
        c.globalAlpha = grpOf(s.it) === hl ? 1 : .85;
        c.fillRect(p.x - 2, p.y - 2, 4, 4);
        c.globalAlpha = 1;
      }
      // l'élément survolé : un trait large et clair sous le trait (une voie), un anneau (un poste, une attente)
      if (hv)
        for (const h of shown.filter(s => grpOf(s.it) === hv)) {
          if (h.it.kind === 'twy' || h.pts.length > 1) {
            stroke(c, h.pts, 7, halo);
            c.globalAlpha = .55;
            stroke(c, h.pts, 5, S.theme.accent);
            c.globalAlpha = 1;
          } else {
            c.strokeStyle = S.theme.accent;
            c.lineWidth = 2;
            c.beginPath();
            c.arc(h.pts[0].x, h.pts[0].y, 7, 0, Math.PI * 2);
            c.stroke();
          }
        }
      // la voie surlignée sous ses noms (vu sur téléphone : le trait épais cachait « L1 » dessiné avant lui)
      for (const h of shown.filter(s => s.it.kind === 'twy' && grpOf(s.it) === hl)) {
        stroke(c, h.pts, 6, halo);
        stroke(c, h.pts, 3.5, S.theme.accent);
      }
      // les noms (rang « ground » de la passe de collision) : une voie n'a qu'UN nom — OpenStreetMap la découpe en tronçons de même nom (« L3 » quatre fois au même endroit) : le groupe demande une
      // fois, sur le tronçon visible le plus long (trois places le long de lui) ; les aires de trafic (U, V, G, M…) sont demandées avant les postes, à leur centre
      c.font = '10.5px system-ui, sans-serif';
      c.textBaseline = 'middle';
      const drawn = new Map(),
        signs = [],
        placedHolds = [],
        put = (key, ids, spots, w, hh = 7, avoid = []) => {
          // SOG-0857 : un cartouche ne se pose jamais sur une bande de piste ni sur le trait d'un point d'attente (l'information de sécurité du sol passe avant le nom de la voie) ; il saute seulement faute de place, comme avant
          if (strips.length) spots = spots.filter(p => !onStrip(strips, p, w, hh));
          if (avoid.length) spots = spots.filter(p => !avoid.some(b => segRectGap(b[0], b[1], {
            x0: p.x - w / 2,
            y0: p.y - hh,
            x1: p.x + w / 2,
            y1: p.y + hh
          }) < HOLD_GAP_PX));
          if (!spots.length) {
            for (const id of ids) drawn.set(id, false);
            return null;
          }
          const got = MapsRender.kit.ask(pl, {
            layer: 'points',
            rank: 'ground',
            key,
            anchor: spots[0],
            boxes: spots.map(p => ({
              x0: p.x - w / 2,
              y0: p.y - hh,
              x1: p.x + w / 2,
              y1: p.y + hh
            }))
          });
          for (const id of ids) drawn.set(id, !!got);
          return got;
        },
        write = (got, name, w) => {
          c.lineWidth = 3;
          c.strokeStyle = halo;
          c.strokeText(name, (got.x0 + got.x1) / 2 - w / 2 + 2, (got.y0 + got.y1) / 2);
          c.fillStyle = dark ? '#eee' : '#222';
          c.fillText(name, (got.x0 + got.x1) / 2 - w / 2 + 2, (got.y0 + got.y1) / 2);
        },
        // le nom d'une voie : un cartouche à la façon du panneau (opaque, aux couleurs du design : l'encre du design en fond, son papier en lettres ; il couvre le nom d'une route du fond sous lui,
        // SOG-0252) posé sur la voie
        writeBox = (got, name, w) => {
          const x = (got.x0 + got.x1) / 2,
            y = (got.y0 + got.y1) / 2,
            r = rawCtx(c);
          r.fillStyle = TWY_BG;
          r.fillRect(x - w / 2, y - 8, w, 16);
          r.lineWidth = 1;
          r.strokeStyle = TWY_FG;
          r.strokeRect(x - w / 2 + .5, y - 7.5, w - 1, 15);
          r.fillStyle = TWY_FG;
          r.textAlign = 'center';
          r.fillText(name, x, y + .5);
          r.textAlign = 'left';
          signs.push({
            kind: 'twy',
            id: name,
            x,
            y,
            fs: 11,
            w,
            h: 16,
            bg: TWY_BG,
            fg: TWY_FG
          });
        },
        // le nom d'une aire de stationnement : noir sur blanc, comme son panneau
        writeApron = (got, name, w) => {
          const x = (got.x0 + got.x1) / 2,
            y = (got.y0 + got.y1) / 2,
            r = rawCtx(c);
          r.fillStyle = APRON_BG;
          r.fillRect(x - w / 2, y - 8, w, 16);
          r.lineWidth = 1;
          r.strokeStyle = APRON_FG;
          r.strokeRect(x - w / 2 + .5, y - 7.5, w - 1, 15);
          r.fillStyle = APRON_FG;
          r.textAlign = 'center';
          r.fillText(name, x, y + .5);
          r.textAlign = 'left';
          signs.push({
            kind: 'apron',
            id: name,
            fs: 11.5,
            w,
            h: 16,
            bg: APRON_BG,
            fg: APRON_FG
          });
        },
        // le nom d'un point d'attente : un cartouche rouge à lettres blanches grasses (le panneau des cartes de l'AIP), jamais un texte nu à côté d'un point de 4 px ; le cartouche est gardé dans g.signs
        // (taille du texte, fond, encre) pour que la mesure du contraste se lise
        writeHold = (got, name, w) => {
          const x = (got.x0 + got.x1) / 2,
            y = (got.y0 + got.y1) / 2,
            r = rawCtx(c);
          r.fillStyle = HOLD_BG;
          r.fillRect(x - w / 2, y - HOLD_H / 2, w, HOLD_H);
          r.lineWidth = 1;
          r.strokeStyle = HOLD_FG;
          r.strokeRect(x - w / 2 + .5, y - HOLD_H / 2 + .5, w - 1, HOLD_H - 1);
          r.fillStyle = HOLD_FG;
          r.textAlign = 'center';
          r.fillText(name, x, y + .5);
          r.textAlign = 'left';
          return {
            kind: 'hold',
            id: name,
            fs: HOLD_FONT,
            w,
            h: HOLD_H,
            bg: HOLD_BG,
            fg: HOLD_FG
          };
        },
        len = pts => pts.slice(1).reduce((a, p, k) => a + Math.hypot(p.x - pts[k].x, p.y - pts[k].y), 0);
      if (pl && at(zReal,
          Z_LINE
        )) { // le nom d'une voie vient avec son trait (SOG-0297) ; les aires et les attentes sont déjà filtrées par leur zoom (shown), les postes par Z_PARK
        // 1. les aires de trafic, à leur centre
        c.font = 'bold 11.5px system-ui, sans-serif';
        for (const s of shown) {
          const it = s.it;
          if (it.kind !== 'apron' || !it.name) continue;
          const w = c.measureText(it.name).width + 10,
            got = put(`gnd:${it.id}`, [it.id], [s.pts[0]], w, 8);
          if (got) writeApron(got, it.name, w);
        }
        c.font = '10.5px system-ui, sans-serif';
        // 2. les voies : un nom par groupe (nature + nom), sur son tronçon visible le plus long
        const byName = new Map();
        for (const s of shown)
          if (s.it.kind === 'twy' && s.it.name) {
            const k = grpOf(s.it);
            if (!byName.has(k)) byName.set(k, []);
            byName.get(k).push(s);
          }
        // les voies principales d'abord (la plus longue à l'écran) ; une voie dont le tronçon visible est plus court que son cartouche ne porte pas de nom (en reculant, les cartouches se raréfient
        // jusqu'aux voies principales seules, puis disparaissent) ; deux cartouches du même nom à moins de 140 px sont fondus en un
        c.font = 'bold 11px system-ui, sans-serif';
        const cand = [...byName.values()].map(list => {
            const best = list.slice().sort((a, b) => len(b.pts) - len(a.pts))[0];
            return {
              list,
              best,
              L: len(best.pts)
            };
          }).sort((a, b) => b.L - a.L),
          placed = [];
        for (const {
            list,
            best,
            L
          }
          of cand) {
          const name = list[0].it.name,
            w = c.measureText(name).width + 10;
          if (L < Math.max(26, w * 1.15))
            continue; // un nom sur une voie courte est permis (au zoom 13 un trait de 300 m tient 30 px) : jamais une voie nommée sans son nom
          const at3 = [.5, .25, .75].map(f => best.pts[Math.min(best.pts.length - 1, Math.floor((best.pts.length - 1) * f))]);
          if (placed.some(q => q.name === name && at3.some(a => Math.hypot(q.x - a.x, q.y - a.y) < 140))) continue;
          // les places du nom : les sommets d'abord (comme avant), puis, quand une bande de piste en prend, d'autres places le long du tronçon (B2, qui traverse la piste, garde son nom de part et d'autre de la bande)
          const got = put(`gnd:${grpOf(list[0].it)}`, list.map(s => s.it.id), strips.length || holdBars.length ? [...at3, ...alongAt(best.pts, [.5, .25, .75,
            .38, .62, .12, .88,
            .06, .94
          ])] : at3, w, 8, holdBars);
          if (got) {
            writeBox(got, name, w);
            placed.push({
              name,
              x: (got.x0 + got.x1) / 2,
              y: (got.y0 + got.y1) / 2
            });
          }
        }
        c.font = '10.5px system-ui, sans-serif';
        // 3. les attentes (au zoom des noms) en cartouche rouge à lettres blanches, comme le panneau des cartes de l'AIP (SOG-0297 : « K » et « W22 » illisibles) ; puis les postes (au zoom des postes)
        for (const s of shown) {
          const it = s.it;
          if (!it.name || it.kind === 'twy' || it.kind === 'apron' || it.kind !== 'hold' && !at(zReal, Z_PARK)) continue;
          if (it.kind === 'hold' && it.sameAsTwy) continue;
          if (it.kind === 'hold') {
            c.font = `bold ${HOLD_FONT}px system-ui, sans-serif`;
            const mark = holdMark(it.name);
            // deux points d'attente de même repère à moins de 140 px (« W4＠07/25 » et « W4＠25/07 » : le même repère, deux pistes) ne portent qu'un cartouche, comme deux voies de même nom
            if (placedHolds.some(q => q.mark === mark && Math.hypot(q.x - s.pts[0].x, q.y - s.pts[0].y) < 140)) continue;
            const w = Math.max(HOLD_H, c.measureText(mark).width + 8),
              px = s.pts[0].x,
              py = s.pts[0].y,
              dx = 7 + w / 2,
              dy = HOLD_H + 1,
              // le nom SE DÉPLACE avant d'être retiré (SOG-0327) : à droite du trait, puis à gauche, au-dessous, au-dessus, puis les quatre diagonales plus loin
              got = put(`gnd:${it.id}`, [it.id], [
                [dx, 0],
                [-dx, 0],
                [0, dy],
                [0, -dy],
                [dx, dy],
                [dx, -dy],
                [-dx, dy],
                [-dx, -dy],
                [dx + 18, 0],
                [-dx - 18, 0]
              ].map(([ox, oy]) => ({
                x: px + ox,
                y: py + oy
              })), w, HOLD_H / 2 + 1);
            if (got) {
              signs.push(writeHold(got, mark, w));
              placedHolds.push({
                mark,
                x: s.pts[0].x,
                y: s.pts[0].y
              });
            }
            c.font = '10.5px system-ui, sans-serif';
            continue;
          }
          const w = c.measureText(it.name).width + 4,
            got = put(`gnd:${it.id}`, [it.id], [{
              x: s.pts[0].x + 4 + w / 2,
              y: s.pts[0].y
            }], w);
          if (got) write(got, it.name, w);
        }
      }
      // le poste ou l'attente surlignés, par-dessus (un anneau d'accent) ; la voie l'a été sous ses noms
      for (const h of shown.filter(s => s.it.kind !== 'twy' && grpOf(s.it) === hl)) {
        c.beginPath();
        c.arc(h.pts[0].x, h.pts[0].y, 7, 0, Math.PI * 2);
        c.lineWidth = 3;
        c.strokeStyle = S.theme.accent;
        c.stroke();
      }
      const rw = hl?.startsWith('rwy:') ? runwayVector(toC, g.icao, hl.slice(4), S.theme.accent) : null;
      if (rw) {
        stroke(c, [rw.a, rw.b], 6, halo);
        stroke(c, [rw.a, rw.b], 3.5, S.theme.accent);
      }
      // l'attribution (ODbL), tant que la couche est dessinée
      if (shown.length) {
        c.font = '10px system-ui, sans-serif';
        c.textAlign = 'left';
        c.textBaseline = 'alphabetic';
        const t = ATTRIBUTION,
          w = c.measureText(t).width;
        c.fillStyle = halo;
        c.fillRect(4, H - 34, w + 8, 14); // au-dessus de l'attribution du fond de carte (même coin)
        c.fillStyle = dark ? '#ddd' : '#333';
        c.fillText(t, 8, H - 23);
      }
      c.restore();
      g.drawn = drawn;
      g.holdBars = holdBars; // les traits de points d'attente de ce dessin ([a, b] en px de la vue) : les cas les mesurent
      g.strips = strips; // les bandes de piste de ce dessin ({ a, b, wpx } en px de la vue) : les cas les mesurent
      g.signs = signs;
      g.holdMarks = holdMarks; // les traits rouges dessinés (un par point d'attente montré, nommé ou non)
      g.hits = shown.map(s => s.it.kind === 'twy' ? {
        id: s.it.id,
        grp: grpOf(s.it),
        pts: s.pts
      } : {
        id: s.it.id,
        grp: grpOf(s.it),
        x: s.pts[0].x,
        y: s.pts[0].y
      });
      if (S.dpanel === 'ground') marks();
    }
  };
}
/** Le dessin léger d'un geste : les traits seuls (D68), sans noms ni postes. project : ll → { x, y } du canvas. */
export function groundLight(g2, project, zoom, dpr = 1) {
  if (!at(zoom, Z_LINE)) return;
  const g = G(),
    dark = !!S.theme?.dark;
  g2.save();
  g2.setTransform(dpr, 0, 0, dpr, 0, 0);
  g2.lineCap = 'round';
  g2.lineJoin = 'round';
  const icaos = [];
  for (const icao of groundIcaos()) {
    const rec = recOf(icao);
    if (!rec?.items) continue;
    icaos.push(icao);
    for (const it of rec.items)
      if (it.kind === 'twy' && g.kinds.twy) stroke(g2, it.line.map(p => project({
        lng: p[0],
        lat: p[1]
      })), TWY_PX, twyColor(dark));
  }
  // SOG-0857 : la bande de piste aussi pendant un geste (par-dessus les voies, comme au dessin complet)
  paintStrips(g2, runwayStrips(icaos, (lat, lon) => project({
    lng: lon,
    lat
  })), dark, dark ? 'rgba(0,0,0,.55)' : 'rgba(255,255,255,.7)');
  g2.restore();
}

// ---------------------------------------------------------------- de la carte vers la liste
const distSeg = (x, y, a, b) => {
  const dx = b.x - a.x,
    dy = b.y - a.y,
    l2 = dx * dx + dy * dy,
    t = l2 ? Math.max(0, Math.min(1, ((x - a.x) * dx + (y - a.y) * dy) / l2)) : 0;
  return Math.hypot(x - (a.x + t * dx), y - (a.y + t * dy));
};
/** L'élément du sol sous (x, y) (vue) à moins de HIT_PX, ou null ; le plus proche. */
export function groundAt(x, y) {
  let best = null,
    d = HIT_PX;
  for (const h of G().hits || []) {
    const e = h.pts ? Math.min(...h.pts.slice(1).map((p, i) => distSeg(x, y, h.pts[i], p))) : Math.hypot(x - h.x, y - h.y);
    if (e < d) {
      d = e;
      best = h.grp;
    }
  }
  return best;
}
/** Survol de la carte en (x, y) : l'élément du sol dessous (une voie, un poste, une attente…) se surligne sur la carte et sa ligne se place sous les yeux dans la liste du volet du bas quand elle est ouverte
 *  (SOG-0254) ; plus rien dessous, plus de surlignage. Écrit seulement si l'élément change. */
export function groundHover(x, y) {
  const g = G();
  if (!g.icao) return;
  const id = groundAt(x, y) || null;
  if (id === (g.hover || null)) return;
  g.hover = id;
  for (const b of S.dbodyEl?.querySelectorAll('.mp-gd-row') || []) setData(b, 'hover', b.dataset.id === id ? '1' : '0');
  if (id && S.dpanel === 'ground') S.dbodyEl?.querySelector(`.mp-gd-row[data-id="${CSS.escape(id)}"]`)?.scrollIntoView({
    block: 'nearest'
  });
  schedule();
}
/** Un toucher sur la carte : l'élément du sol touché ouvre sa ligne dans le panneau (vrai), sinon rien (faux). */
export function groundTap(x, y) {
  const id = groundAt(x, y);
  if (!id || !G().icao) return false;
  openFor(G().icao);
  setGroundHl(id, true);
  return true;
}

// ---------------------------------------------------------------- le panneau
const kindText = k => tt(TX.gKinds[k]);
const rowsOf = icao => {
  const g = G(),
    rec = recOf(icao),
    q = fold(g.q),
    rows = [];
  for (const w of runwaysOf(icao)) rows.push({ // les pistes de la fiche du terrain (pas celles qu'on voit tracées)
    id: `rwy:${w.name}`,
    kind: 'rwy',
    name: w.name
  });
  // les pistes d'abord, puis les voies, les postes, les attentes ; dans chaque nature, par nom (« A1 » avant « A10 »)
  const nat = (a, b) => KINDS.indexOf(a.kind) - KINDS.indexOf(b.kind) || a.name.localeCompare(b.name, 'en', {
    numeric: true
  });
  const groups = new Map();
  for (const it of (rec?.items || []).filter(it => g.kinds[it.kind] && it.name && (!q || fold(it.name).includes(q)))) {
    const k = grpOf(it);
    if (!groups.has(k)) groups.set(k, {
      id: k,
      kind: it.kind,
      name: it.name,
      ids: []
    });
    groups.get(k).ids.push(it.id);
  }
  rows.push(...[...groups.values()].sort(nat));
  return rows.filter(r => r.kind === 'rwy' ? !q || fold(r.name).includes(q) : true);
};
/** Vrai si le nom de la ligne a été demandé au dernier dessin et qu'aucun de ses tronçons n'a trouvé de place. */
const notDrawn = r => {
  const d = (r.ids || [r.id]).filter(i => G().drawn.has(i));
  return d.length > 0 && d.every(i => G().drawn.get(i) === false);
};
const rowHtml = r => `<button type="button" class="mp-gd-row" data-id="${esc(r.id)}" data-kind="${r.kind}" data-hl="${G().hl === r.id ? 1 : 0}" data-hover="${G().hover === r.id ? 1 : 0}" data-drawn="${notDrawn(r) ? 0 : 1}"><span class="mp-gd-k">${esc(r.kind === 'rwy' ? tt(TX.gRunway) : kindText(r.kind))}</span><b>${esc(r.name)}</b><span class="mp-gd-no">${esc(tt(TX.gNotDrawn))}</span></button>`;
/** Pas de fichier du sol : il se lit avec les procédures du terrain (SOG-0135), un seul geste, dans Carburant : la phrase et le lien.
 *  SOG-0841 (2a) : ses procédures lues et son sol jamais tenté, « Sol pas encore lu » et « Lire le sol » (fetchGround, un geste exprès),
 *  là où « Réessayer » serait ; le poste occupé (busy), la phrase d'attente du cadre (ctx.launcher.busy.text), sans bouton. */
const noneHtml = icao => {
  const st = G().st.get(icao),
    busy = st?.state === 'busy' && typeof S.ctx?.launcher?.busy?.text === 'function' ? S.ctx.launcher.busy.text(st) : '';
  if (busy) return `<p class="mp-gd-msg mp-gd-none" data-gbusy aria-live="polite">${esc(busy)}</p>`;
  if (st?.state === 'none' && st.procs && typeof S.ctx?.aerodb?.fetchGround === 'function') return `<p class="mp-gd-msg mp-gd-none" data-gnotyet>${esc(tt(TX.gNotYet))} <button type="button" class="f-btn mp-gd-retry" data-gretry="${esc(icao)}" data-gread>${esc(tt(TX.gRead))}</button></p>`;
  if (st?.state === 'reading') return `<p class="mp-gd-msg mp-gd-none" aria-live="polite">${esc(tt(TX.gReading))}</p>`;
  if (st?.state === 'failed') return `<p class="mp-gd-msg mp-gd-none mp-gd-fail" role="alert">${esc(tt(TX.gFailed, {
    r: tt(TX.gWhy[st.reason] || TX.gWhy.failed)
  }))}${st.message ? ` <span class="f-muted">(${esc(st.message)})</span>` : ''} <button type="button" class="f-btn mp-gd-retry" data-gretry="${esc(icao)}">${esc(tt(TX.gRetry))}</button></p>`;
  const side = String(S.route?.flight?.route?.dep || S.route?.points?.[0]?.id || '').toUpperCase() === icao ? 'dep' : 'arr';
  return `<p class="mp-gd-msg mp-gd-none">${esc(tt(TX.gNone))} <button type="button" class="f-btn mp-gd-procs" data-go="fuel?focus=${side}">${esc(tt(TX.gToProcs))}</button></p>`;
};
/** La date du fichier du sol (« cycle » : le jour de sa lecture, avec les procédures) : « Sol lu avec les procédures du … ». */
const srcHtml = rec => rec.cycle ? `<p class="mp-gd-msg mp-gd-src">${esc(tt(TX.gSrc, {
  d: rec.cycle
}))}</p>` : '';
const listHtml = icao => {
  const rec = recOf(icao);
  if (!rec || rec.status === 'loading') return `<p class="mp-gd-msg">${esc(tt(TX.gLoading))}</p>`;
  if (rec.status === 'none') return noneHtml(icao);
  const rows = rowsOf(icao),
    tw = rec.items.filter(it => it.kind === 'twy'),
    unnamed = tw.filter(it => !it.name).length,
    // la source ne nomme pas tout (OpenStreetMap : LFST, 13 voies nommées sur 213) : dit, pour qu'une carte sans noms ne passe pas pour un défaut (SOG-0232)
    said = unnamed ? `<p class="mp-gd-msg f-muted mp-gd-unnamed">${esc(tt(TX.gUnnamed, {
      n: unnamed,
      m: tw.length
    }))}</p>` : '';
  if (!rows.length) return said + `<p class="mp-gd-msg">${esc(tt(TX.gNoMatch))}</p>`;
  return srcHtml(rec) + said + rows.slice(0, ROWS_MAX).map(rowHtml).join('') + (rows.length > ROWS_MAX ? `<p class="mp-gd-msg">${esc(tt(TX.gMore, {
    n: rows.length - ROWS_MAX
  }))}</p>` : '');
};
const shell = icao => `<div class="mp-gd" data-icao="${esc(icao)}"><input type="search" class="mp-gd-q" placeholder="${esc(tt(TX.gFilter))}" aria-label="${esc(tt(TX.gFilter))}" autocomplete="off" spellcheck="false"><div class="mp-gd-chips" role="group">${KINDS.map(k => `<button type="button" class="mp-gd-chip" data-kind="${k}" aria-pressed="${G().kinds[k]}">${esc(kindText(k))}</button>`).join('')}</div><div class="mp-gd-list" role="list">${listHtml(icao)}</div><button type="button" class="f-btn primary mp-gd-done" data-gdone>${esc(tt(TX.gDone))}</button></div>`;

function render() {
  const g = G(),
    list = S.dbodyEl?.querySelector('.mp-gd-list');
  if (list && S.dpanel === 'ground') {
    const h = listHtml(g.icao);
    if (list.innerHTML !== h) list.innerHTML = h;
  }
}
/** Met à jour la marque « non dessiné » des lignes ouvertes (sans refaire la liste). */
function marks() {
  const g = G();
  const rows = new Map(rowsOf(g.icao).map(r => [r.id, r]));
  for (const b of S.dbodyEl?.querySelectorAll('.mp-gd-row') || []) {
    const r = rows.get(b.dataset.id);
    setData(b, 'drawn', r && notDrawn(r) ? '0' : '1');
  }
}
/** Ouvre le panneau du sol d'un terrain (départ ou arrivée du vol). */
export function openFor(icao) {
  const g = G();
  g.icao = icao;
  if (!recOf(icao)) load(icao);
  status(icao);
  Promise.resolve(wantRunways([icao])).then(() => S && S.dpanel === 'ground' && g.icao === icao &&
    render()); // les pistes arrivent après la liste
  const title = tt(TX.gTitle, {
    icao
  });
  openData('ground', `ground:${icao}`, title, () => shell(icao), title);
  const q = S.dbodyEl.querySelector('.mp-gd-q');
  if (q && q.value !== g.q) q.value = g.q;
  schedule();
}
/** Surligne l'élément id (ligne, point ou trait) ou plus rien ; fromMap : sa ligne vient sous les yeux. */
export function setGroundHl(id, fromMap = false) {
  const g = G();
  id = id || null;
  if (g.hl === id) return;
  g.hl = id;
  for (const b of S.dbodyEl?.querySelectorAll('.mp-gd-row') || []) setData(b, 'hl', b.dataset.id === id ? '1' : '0');
  if (id && fromMap) S.dbodyEl?.querySelector(`.mp-gd-row[data-id="${CSS.escape(id)}"]`)?.scrollIntoView({
    block: 'nearest'
  });
  schedule();
}
/** « Voir » : cadre l'élément (la boîte d'un trait, le point au zoom 17). */
function see(id) {
  if (id.startsWith('rwy:')) { // une piste : son seuil, assez près pour voir les voies qui y mènent
    const p = runwayPoint(G().icao, id.slice(4));
    if (p && S.map) S.map.easeTo({
      center: [p.lon, p.lat],
      zoom: Math.max(16, S.map.getZoom()),
      animate: false
    });
    return;
  }
  const its = [...G().cache.values()].flatMap(r => r.items || []).filter(x => grpOf(x) === id),
    it = its[0];
  if (!it || !S.map) return;
  const box = its.reduce((b, x) => [Math.min(b[0], x.box[0]), Math.min(b[1], x.box[1]), Math.max(b[2], x.box[2]), Math.max(b[3], x.box[3])],
    its[0].box);
  if (it.line) S.map.fitBounds([
    [box[0], box[1]],
    [box[2], box[3]]
  ], {
    padding: 60,
    maxZoom: 17,
    animate: false
  });
  else S.map.easeTo({
    center: it.point,
    zoom: 17,
    animate: false
  });
}
/** Gestes du panneau (délégués : la liste est refaite) et du bouton de la carte du terrain ; rend la fonction d'arrêt. */
export function groundEvents() {
  const el = S.dbodyEl,
    host = S.mapEl || el,
    on = () => S?.dpanel === 'ground',
    clickAny = e => {
      const b = e.target.closest?.('[data-ground]');
      if (b) openFor(b.dataset.ground);
    },
    click = e => {
      if (!on()) return;
      if (e.target.closest('[data-gdone]')) return endData('ground');
      const rb = e.target.closest('[data-gretry]');
      if (rb) return retry(rb.dataset.gretry);
      const chip = e.target.closest('.mp-gd-chip');
      if (chip) {
        const k = chip.dataset.kind;
        G().kinds[k] = !G().kinds[k];
        chip.setAttribute('aria-pressed', String(G().kinds[k]));
        render();
        return schedule();
      }
      const row = e.target.closest('.mp-gd-row');
      if (row) {
        setGroundHl(row.dataset.id);
        see(row.dataset.id);
      }
    },
    input = e => {
      if (!on() || !e.target.matches?.('.mp-gd-q')) return;
      G().q = e.target.value;
      render();
    },
    over = e => {
      if (on()) setGroundHl(e.target.closest?.('.mp-gd-row')?.dataset.id ?? null);
    },
    out = e => {
      if (on() && !e.relatedTarget?.closest?.('.mp-gd-row')) setGroundHl(null);
    },
    ev = [
      ['click', click],
      ['input', input],
      ['pointerover', over],
      ['focusin', over],
      ['pointerout', out],
      ['focusout', out]
    ];
  for (const [k, f] of ev) el.addEventListener(k, f);
  document.addEventListener('click', clickAny);
  return () => {
    for (const [k, f] of ev) el.removeEventListener(k, f);
    document.removeEventListener('click', clickAny);
    void host;
  };
}
