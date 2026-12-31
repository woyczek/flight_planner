// V3 maps — le PEINTRE du sol (voies de circulation, aires, postes, points d'attente, bandes de piste), sorti de ground.js le 16 déc. 2026 : la couche « sol » de
// la Carte (ground.js : l'état, la lecture, le panneau, les touchers) et le calque « sol » de l'aide de calage de Cartes (paint_aids.js paintAids, sous une carte de
// sol GMC, ADC ou APDC : la décision de l'ergonome) l'appellent tous deux — un seul chemin de dessin. Pur : ni état de module, ni page, ni réseau ; le fichier
// d'un terrain (aerodb.ground(icao), OpenStreetMap, ODbL) est une entrée non fiable, nettoyée par sanitize.

import {
  stripMarks
} from '../../frame/lib/text.js';
import {
  oppositeRunway
} from '../../frame/lib/wind.js';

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
export const at = (z, min) => z >= min - .02;
export const KINDS = ['twy', 'apron', 'park', 'hold'],
  CAPS = {
    items: 4000,
    points: 600
  };

/** Le repère d'un point d'arrêt : « W28＠02/20 » (le repère, puis la piste) se lit « W28 » ; la piste reste dans la ligne de la liste (SOG-0297). */
// le contexte muet du premier tour de la passe de collision (aero_symbols.js `muted` : des méthodes à lui, qui ne font rien) reste muet : le contexte brut de son canevas peindrait au premier tour, à la place
// provisoire de chaque panneau, un fantôme sous le panneau du second (SOG-0327 : « supperposition de deux LNA »)
export const isMuted = c => Object.prototype.hasOwnProperty.call(c, 'measureText');
export const rawCtx = c => isMuted(c) ? c : c.canvas?.getContext?.('2d') || c;
export const holdMark = name => String(name || '').split(/[＠@]/)[0].trim() || String(name || '');
/** Distance maximale (m) entre un point d'attente et la voie où il se trouve (SOG-0518 : OpenStreetMap pose le point d'attente sur un nœud de la voie, à 0 à 5 m). */
export const HOLD_ON_TWY_M = 5;
/** Les points d'attente dont le nom est celui de la voie où ils se trouvent : leur étiquette ferait doublon avec celle de la voie (EGLL : « A10E » sur un raccord « A10E », 37 noms ; SOG-0518, refus de recette) ; leur
 *  trait rouge reste, sans nom. Calculé une fois par fichier (rec.dup : l'ensemble des identifiants). */
export function dupHolds(rec) {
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
export const fold = s => stripMarks(s).toLowerCase();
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

// ---------------------------------------------------------------- dessin
/** Le trait d'un point d'attente : une barre de 12 px en travers de la voie la plus proche (à 14 px au plus), ou null (un carré). */
export function holdBar(p, segs) {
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
export const stroke = (c, pts, w, col) => {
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
// une paire de seuils plausible (l'ergonome, 31 déc. 2026, EHAM : « jamais une piste fausse ») : 150 m à 6 km (une piste courte d'un terrain léger garde sa bande), et l'axe du seuil vers son opposé
// à 45° au plus du numéro (le numéro est magnétique, l'axe calculé vrai : une tolérance large, une piste juste sous forte déclinaison reste)
const STRIP_M = [150, 6000],
  STRIP_DEG = 45;
/** Vrai si l'axe de r vers o (route vraie, degrés) s'accorde avec le numéro de r (« 18R » → 180°), à STRIP_DEG près. */
function axisAgrees(r, o) {
  const n = parseInt(rwId(r), 10);
  if (!(n >= 1 && n <= 36)) return false;
  const R = Math.PI / 180,
    y = Math.sin((+o.lon - +r.lon) * R) * Math.cos(+o.lat * R),
    x = Math.cos(+r.lat * R) * Math.sin(+o.lat * R) - Math.sin(+r.lat * R) * Math.cos(+o.lat * R) * Math.cos((+o.lon - +r.lon) * R),
    brg = (Math.atan2(y, x) / R + 360) % 360,
    d = Math.abs(((brg - n * 10) % 360 + 540) % 360 - 180);
  return d <= STRIP_DEG;
}
/** Les bandes de piste des terrains `icaos` : une par paire de seuils connus (la piste et sa piste opposée : runwaysOf(icao), les fiches de pistes du terrain), { a, b, wpx } en coordonnées de la vue (toC : (lat, lon) → { x, y }) ; une piste sans sa piste opposée n'a pas de bande, ni une paire dont l'écart (150 m à 6 km) ou l'axe (45° du numéro) contredit les numéros
 *  (son vecteur de seuil se pose au-delà, hors de la bande : procs.js vecFrom). La largeur est 30 m réels, bornée à 7..16 px : plus étroite elle disparaît de loin, plus large elle écrase la voie qui la longe. */
export function stripsOf(icaos, toC, runwaysOf) {
  const out = [];
  for (const icao of icaos) {
    const list = (runwaysOf(String(icao || '').toUpperCase()) || []).filter(r => Number.isFinite(+r?.lat) && Number.isFinite(+r
      ?.lon) && rwId(r));
    for (const r of list) {
      const o = list.find(x => rwId(x) === oppositeRunway(rwId(r)));
      if (!o || rwId(r) > rwId(o)) continue;
      const a = toC(+r.lat, +r.lon),
        b = toC(+o.lat, +o.lon),
        dm = Math.hypot((+o.lon - +r.lon) * 111320 * Math.cos(+r.lat * Math.PI / 180), (+o.lat - +r.lat) * 111200),
        px = Math.hypot(b.x - a.x, b.y - a.y);
      // une paire dont l'écart ou l'axe contredit les numéros n'est pas une piste : l'étiquette seule, jamais une bande fausse
      if (px > 1 && dm >= STRIP_M[0] && dm <= STRIP_M[1] && axisAgrees(r, o)) out.push({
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
export const inside = (pts, W, H) => pts.some(p => p.x > -40 && p.x < W + 40 && p.y > -40 && p.y < H + 40);
export const distSeg = (x, y, a, b) => {
  const dx = b.x - a.x,
    dy = b.y - a.y,
    l2 = dx * dx + dy * dy,
    t = l2 ? Math.max(0, Math.min(1, ((x - a.x) * dx + (y - a.y) * dy) / l2)) : 0;
  return Math.hypot(x - (a.x + t * dx), y - (a.y + t * dy));
};

/** Les éléments du sol que la vue montre : [{ it, pts }] — une voie dans la vue (son trait), une aire, un poste ou une attente à son zoom (Z_NAME, Z_PARK, Z_HOLD) ;
 *  kinds : les natures cochées ({ twy, apron, park, hold }) ; hl : le groupe surligné (montré même décoché). items : ceux de sanitize, `icao` ajouté. */
export function groundShown(items, toC, zReal, W, H, kinds = {
  twy: true,
  apron: true,
  park: true,
  hold: true
}, hl = null) {
  const shown = [];
  for (const it of items) {
    if (!kinds[it.kind] && hl !== grpOf(it)) continue;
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
  return shown;
}
/** Peint le sol (le peintre de la Carte, sorti de ground.js le 16 déc. 2026 pour l'aide de calage de Cartes : un seul chemin de dessin) dans c, les noms demandés
 *  au placeur pl (rang « ground »). o : { shown (groundShown), toC, zReal (le zoom de la vue), W, H, dark, accent (la teinte du surlignage), runwaysOf(icao) →
 *  fiches de pistes (les bandes), hl, hover (les groupes surligné et survolé), rw (le vecteur de piste surligné { a, b }, ou null) }. Rend ce qui a été posé :
 *  { drawn, holdBars, strips, signs, holdMarks, hits }. */
export function paintGround(c, pl, {
  shown,
  toC,
  zReal,
  W,
  H,
  dark,
  accent,
  runwaysOf = () => [],
  hl = null,
  hover: hv = null,
  rw = null
}) {
  const halo = dark ? 'rgba(0,0,0,.55)' : 'rgba(255,255,255,.7)';
  c.save();
  c.lineCap = 'round';
  c.lineJoin = 'round';
  // SOG-0857 : l'ordre des couches, du bas vers le haut : les voies, la bande de piste, puis ce que la passe a déjà posé — la route du pilote, le nom du terrain, les numéros de piste. Le dessin de ce sol passe APRÈS
  // eux dans la passe de la Carte ; « destination-over » écrit derrière ce qui est déjà là : la bande d'abord (elle est derrière la route), les voies ensuite (elles sont derrière la bande). Les noms, les attentes
  // et les surlignages (plus bas) reviennent au mode normal, au-dessus de tout.
  const strips = stripsOf(new Set(shown.map(s => s.it.icao)), toC, runwaysOf);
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
    c.fillStyle = accent;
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
        stroke(c, h.pts, 5, accent);
        c.globalAlpha = 1;
      } else {
        c.strokeStyle = accent;
        c.lineWidth = 2;
        c.beginPath();
        c.arc(h.pts[0].x, h.pts[0].y, 7, 0, Math.PI * 2);
        c.stroke();
      }
    }
  // la voie surlignée sous ses noms (vu sur téléphone : le trait épais cachait « L1 » dessiné avant lui)
  for (const h of shown.filter(s => s.it.kind === 'twy' && grpOf(s.it) === hl)) {
    stroke(c, h.pts, 6, halo);
    stroke(c, h.pts, 3.5, accent);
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
    c.strokeStyle = accent;
    c.stroke();
  }
  if (rw) {
    stroke(c, [rw.a, rw.b], 6, halo);
    stroke(c, [rw.a, rw.b], 3.5, accent);
  }
  // l'attribution (ODbL), tant que la couche est dessinée
  let attr = null; // son cadre dans la vue (px) : les cas le mesurent
  if (shown.length) {
    c.font = '10px system-ui, sans-serif';
    c.textAlign = 'left';
    c.textBaseline = 'alphabetic';
    const t = ATTRIBUTION,
      w = c.measureText(t).width;
    c.fillStyle = halo;
    // dans le coin du bas à gauche, À DROITE du bouton « i » des crédits du fond (24 px de large, à 10 px du bord, centré à 20 px du bas) : jamais dessous
    attr = {
      x: 38,
      y: H - 27,
      w: w + 8,
      h: 14
    };
    c.fillRect(attr.x, attr.y, attr.w, attr.h);
    c.fillStyle = dark ? '#ddd' : '#333';
    c.fillText(t, attr.x + 4, attr.y + 10);
  }
  c.restore();
  return {
    drawn, // id → vrai si son nom a trouvé une place
    holdBars, // les traits de points d'attente de ce dessin ([a, b] en px de la vue) : les cas les mesurent
    strips, // les bandes de piste de ce dessin ({ a, b, wpx } en px de la vue) : les cas les mesurent
    signs,
    attr,
    holdMarks, // les traits rouges dessinés (un par point d'attente montré, nommé ou non)
    hits: shown.map(s => s.it.kind === 'twy' ? {
      id: s.it.id,
      grp: grpOf(s.it),
      pts: s.pts
    } : {
      id: s.it.id,
      grp: grpOf(s.it),
      x: s.pts[0].x,
      y: s.pts[0].y
    })
  };
}
