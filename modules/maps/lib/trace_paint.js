// V3 maps — le peintre des tracés VFR (tours de piste, cheminements) : UNE définition du style d'un tracé, appelée par la Carte (circuits.js drawCircuits)
// et par l'écran Maintenance › Cartes (Planches). Plus aucun style de tracé hors d'ici (l'ergonome, 14 déc. 2026).
// Pur : ni état de module, ni page, ni réseau ; l'appelant donne le contexte 2D, sa projection et le tracé, déjà validés et en coordonnées géographiques
// (Maintenance convertit les siennes par le calage de la page avant d'appeler). Un tracé REFUSÉ ne s'appelle pas : l'appelant l'écarte.
//   import { paint } from './lib/trace_paint.js';
//
// La grammaire des VAC (l'utilisateur, 14 déc. 2026 : « circuit dessiné, trait plein noir. circuit « alternatif » non préférentiel : pointillé noir. […] un tracé
// -.-.-.- pour les remorqueurs ou autre catégorie. vert : helicoptères. violet : départs. ») : la COULEUR dit la famille (ou le départ), le TIRET dit le rôle.
// Ses correspondances sont les tables ci-dessous, et nulle part ailleurs ; une entrée n'y entre qu'avec la donnée qui la porte (aujourd'hui `aircraft` : 'fixed' |
// 'rotary', `kind` : 'circuit' | un itinéraire, `phase` : 'departure' ; la variante n'est pas encore lue : aucun tiret).
// La table, fixée par l'utilisateur (14 déc. 2026 : « le tiret est toujours alternatif. s'il y a un tiret vert, il y a un trait plein vert aussi. oui, l'helicoptère est
// vert. parfois violet pour le tracé des départs s'il y en a un. ») : COULEUR noir par défaut, vert l'hélicoptère, violet le départ (hélicoptère compris) ; TIRET
// « alternatif » et rien d'autre, quelle que soit la couleur (plein = circuit normal).
// LE RENDU DE LA CARTE (l'ergonome, 19-20 déc. 2026, A1-A5) : un trait PLEIN pour tout tracé (le tiret ne dira que « variante », quand le lecteur la donnera) ; la
// COULEUR dit la voilure — noir les avions, vert les hélicoptères — et VIOLET le départ, quelle que soit la voilure ; l'ÉPAISSEUR dit la nature — ÉPAIS le tour de piste,
// FIN l'itinéraire, et le départ (fin, plein, violet) ; le type (planeur…) est ÉCRIT sur le trait, dans l'étiquette « rôle · type · cote ». L'état (relu, à vérifier) n'est
// plus dessiné : l'étiquette du terrain le dit (« VFR, relu », « VFR, à vérifier », le plus prudent l'emporte), et la légende.
// L'ÉTAT reste un paramètre :
//   'reviewed', 'unreviewed'  peints pareils (plus de creux sur la Carte ; un style nommé de Maintenance › Cartes garde son motif) ;
//   'schema'     un schéma, pas un tracé lu : la droite entre deux points de report d'une séquence sans tracé lu — trait plein FIN (1 px) à la couleur de la famille,
//                à 55 %, sans liseré (l'ergonome, 14 déc. 2026).

/** Famille → couleur [jour, nuit] : noir (blanc la nuit) pour le circuit, vert pour les hélicoptères ; une famille inconnue prend celle du circuit. */
const FAMILY_INK = {
  fixed: ['#111111', '#f2f2f2'],
  rotary: ['#2e7d32', '#81c784']
};
/** Le départ, quelle que soit la voilure (l'ergonome, 19 déc. 2026 : « violet pour les départs », la grammaire des VAC) [jour, nuit]. */
const DEPARTURE_INK = ['#7b1fa2', '#ce93d8'];
/** L'épaisseur (px) : ÉPAIS le tour de piste, FIN l'itinéraire et le départ (l'ergonome, 19 déc. 2026, A3). */
/** Le jeton des flèches de main (circuits.js handArrows) : le trait de la flèche et son liseré du fond. */
export const ARROW_W = Object.freeze({
  stroke: 2.6,
  halo: 5.6
});
const THICK = 2.4, // plus fin que le style « check » de Maintenance › Cartes (3,5 px), qui reste le plus épais à l'œil (K1848)
  // l'itinéraire (V2, choisie par l'ergonome le 22 déc. 2026) : 2 px posés SUR un liseré du fond au rapport des flèches (5,6 / 2,6, soit 4,3 px) ; le tour de piste
  // reste l'épais, sur le liseré commun (+ 2,6 px)
  THIN = 2.0,
  THIN_HALO = THIN * ARROW_W.halo / ARROW_W.stroke;
/** Les styles nommés d'un appelant qui n'est pas la Carte : { ink: [jour, nuit], width, pattern? } remplacent l'encre de la famille et l'épaisseur du trait ; le liseré
 *  du fond et le dessin des états restent ceux du peintre. L'appelant passe un NOM, jamais une couleur (la règle du 14 déc. 2026 : aucun style de tracé hors d'ici).
 *  La page de vérification des cartes (Maintenance › Cartes) peint sur une planche, un papier clair à l'encre noire : des teintes qu'aucune planche ni aucun autre
 *  calque de sa légende n'emploie (ni l'orange des repères, ni le bleu des aides, ni le violet de la piste), un trait plus épais ; la nuit, la teinte du jour (la planche
 *  reste claire). L'ergonome, 16 déc. 2026 :
 *  L'ÉTAT se pose sur ce qui est jugé, et le rouge est réservé à « faux » (l'ergonome, 21 déc. 2026, le mot de l'utilisateur : « calage faux, les tracés s'affichent en rouge.
 *  illogique »). Les encres sont celles des jetons du design (frame/design/tokens.css, jour : la planche reste un papier clair, la nuit prend la même) :
 *  check : les tracés relus ET les tracés trouvés jugés bons — le trait de confiance, plein, vert (--sog-ok) ; plus de magenta, qui se lisait « erreur ».
 *  candidate : les tracés trouvés par le lecteur, À JUGER — le trait que le pilote doit regarder : la teinte que la suite donne à « à vérifier » (--sog-warn, l'ambre des pastilles « calage
 *  automatique, à vérifier » : un gris s'efface sur une VAC pleine de traits gris et noirs, l'ergonome, 21 déc. 2026), en POINTILLÉ ROND (pattern 'dots' : des points ronds du diamètre du
 *  trait, sur un liseré continu du fond), jamais le tiret, qui se confond avec les circuits imprimés et dit « alternatif » ici ; un motif nommé prend le pas sur le tiret
 *  du rôle et sur le creux de « non relu » (le motif le dit déjà).
 *  wrong : les tracés trouvés jugés FAUX — le rouge d'erreur (--sog-err) ET un motif, jamais la couleur seule : un trait plein barré de petits traits en travers
 *  (pattern 'cross'). */
const LOOKS = {
  check: {
    ink: ['#1e7d32', '#1e7d32'],
    width: 3.5
  },
  candidate: {
    ink: ['#9a5b00', '#9a5b00'],
    width: 4,
    pattern: 'dots'
  },
  wrong: {
    ink: ['#b3261e', '#b3261e'],
    width: 3.5,
    pattern: 'cross'
  }
};
/** Les noms des styles connus (un sélecteur de l'appelant ne propose qu'eux). */
export const TRACE_LOOKS = Object.freeze(Object.keys(LOOKS));
const MIN_BRANCH = 24, // une branche plus courte (px) ne porte ni flèche ni étiquette
  STATES = new Set(['reviewed', 'unreviewed', 'schema']),
  SCHEMA_ALPHA = .55;

/** La couleur d'une famille ('fixed' | 'rotary') sur un fond clair ou sombre. */
export const traceColor = (aircraft, dark) => (FAMILY_INK[aircraft] || FAMILY_INK.fixed)[dark ? 1 : 0];
/** The grey of a circuit of ANOTHER runway than the flight's (E, the ergonomist, 21 Dec 2026): the Map gives its own muted ink (`otherInk`, the ink
 *  of the threshold vectors of the runways not chosen, K2117); this one only when it gives none. */
const OTHER_INK = ['#8a9099', '#7d838c'];

/** L'encre d'un tracé : gris pour un tour d'une autre piste que celle du vol (`other`, E), violet pour un départ (`phase: 'departure'`), sinon celle de sa famille. */
export const traceInk = (trace, dark) => trace?.other ? trace.otherInk || OTHER_INK[dark ? 1 : 0] :
  trace?.phase === 'departure' ? DEPARTURE_INK[dark ? 1 : 0] : traceColor(trace?.aircraft, dark);
/** L'épaisseur d'un tracé de la Carte : épais le tour de piste, fin l'itinéraire et le départ. */
const traceWidth = trace => trace.kind === 'circuit' && trace.phase !== 'departure' ? THICK : THIN;

/** L'ergonome, 18 déc. 2026 (K2007) : la pointe 'end' recule le long du dernier sous-chemin q (px de la vue), d'une distance d'ÉCRAN, juste assez pour que
 *  sa pointe entière (un disque de HEAD_R autour de son point) ne touche aucun des rectangles `clear` (les cartouches des numéros de piste, élargis de
 *  CLEAR_AIR) — comme sur une VAC, la flèche sur la branche et non au bout ; le TRAIT, lui, va jusqu'au bout. Rend { x, y, ang } ; sans place libre sur
 *  le chemin, le bout. */
const HEAD_R = 8,
  CLEAR_AIR = 2;

function headAt(q, clear) {
  const n = q.length,
    end = {
      x: q[n - 1].x,
      y: q[n - 1].y,
      ang: Math.atan2(q[n - 1].y - q[n - 2].y, q[n - 1].x - q[n - 2].x)
    },
    hit = (x, y) => clear.some(r => x + HEAD_R > r.x0 - CLEAR_AIR && x - HEAD_R < r.x1 + CLEAR_AIR && y + HEAD_R > r.y0 - CLEAR_AIR && y -
      HEAD_R < r.y1 +
      CLEAR_AIR);
  if (!clear?.length || !hit(end.x, end.y)) return end;
  for (let i = n - 1; i > 0; i--) {
    const a = q[i - 1],
      b = q[i],
      len = Math.hypot(b.x - a.x, b.y - a.y),
      ang = Math.atan2(b.y - a.y, b.x - a.x);
    for (let d = 1; d <= len; d++) {
      const x = b.x - (b.x - a.x) * d / len,
        y = b.y - (b.y - a.y) * d / len;
      if (!hit(x, y)) return {
        x,
        y,
        ang
      };
    }
  }
  return end;
}

/** Les pointes de flèche que paint pose pour un tracé, en px (mêmes règles : celles de l'auteur, 'branch' au milieu de chaque branche assez longue, 'end' au bout
 *  du dernier sous-chemin reculé par headAt devant `clear`) : [{ x, y }]. Leur place est réservée dans la passe de collision avant les étiquettes (l'ergonome,
 *  20 déc. 2026 : « une étiquette cède devant une flèche, jamais l'inverse »). */
export function arrowHeads(toC, trace, clear = null) {
  if (!trace || !Array.isArray(trace.segments)) return [];
  const out = [];
  let tail = null;
  for (const sg of trace.segments) {
    const q = (Array.isArray(sg) ? sg : []).map(p => toC(p.lat, p.lon)).filter(p => p && Number.isFinite(p.x) && Number.isFinite(p.y));
    if (q.length < 2) continue;
    tail = q;
    if (trace.arrows === 'branch')
      for (let i = 1; i < q.length; i++)
        if (Math.hypot(q[i].x - q[i - 1].x, q[i].y - q[i - 1].y) > MIN_BRANCH) out.push({
          x: (q[i].x + q[i - 1].x) / 2,
          y: (q[i].y + q[i - 1].y) / 2
        });
  }
  if (trace.arrows === 'end' && tail) {
    const h = headAt(tail, clear);
    out.push({
      x: h.x,
      y: h.y
    });
  } else if (Array.isArray(trace.arrows))
    for (const a of trace.arrows) {
      const p = toC(a.lat, a.lon);
      if (p && Number.isFinite(p.x) && Number.isFinite(p.y)) out.push({
        x: p.x,
        y: p.y
      });
    }
  return out;
}
/** La boîte (px) d'une pointe de flèche en (x, y) : le disque de HEAD_R et son air. */
export const headBox = (x, y) => ({
  x0: x - HEAD_R - CLEAR_AIR,
  x1: x + HEAD_R + CLEAR_AIR,
  y0: y - HEAD_R - CLEAR_AIR,
  y1: y + HEAD_R + CLEAR_AIR
});

/** Une pointe de flèche pleine en (x, y) dans la direction `ang` (radians, repère du canevas). */
function head(ctx, x, y, ang) {
  const c = Math.cos(ang),
    s = Math.sin(ang);
  ctx.beginPath();
  ctx.moveTo(x + 6 * c, y + 6 * s);
  ctx.lineTo(x - 5 * c + 5 * s, y - 5 * s - 5 * c);
  ctx.lineTo(x - 5 * c - 5 * s, y - 5 * s + 5 * c);
  ctx.closePath();
  ctx.fill();
}

/** Le style d'un SOMMET de tracé (un point posé sur le dessin : intermediate_waypoint, origine 'manual' ou de l'analyse — ni point de report, ni nom de
 *  procédure) : { ink, ring, r }. Sans style nommé, celui de la Carte : un disque plein de la couleur de la famille, 2,5 px, sans anneau (vfr.js). Sous un style
 *  nommé (LOOKS), sa teinte, un disque plus gros à la mesure de son trait, cerné de la couleur du fond pour se lire sur une planche à l'encre noire : les sommets
 *  vont avec leurs tracés (l'ergonome, 16 déc. 2026 : « le style check doit couvrir aussi les points »). Un appelant qui dessine ses sommets autrement (un
 *  marqueur de page) prend ici sa teinte et sa taille, jamais une couleur à lui. theme : { bg, dark }. */
export function vertexStyle(look, {
  theme = {},
  aircraft = 'fixed'
} = {}) {
  const lk = Object.prototype.hasOwnProperty.call(LOOKS, look) ? LOOKS[look] : null;
  return lk ? {
    ink: lk.ink[theme.dark ? 1 : 0],
    ring: theme.bg || '#ffffff',
    r: Math.round(lk.width * 1.3 * 10) / 10
  } : {
    ink: traceColor(aircraft, !!theme.dark),
    ring: null,
    r: 2.5
  };
}
/** Peindre un sommet de tracé en (x, y) (px du canevas), au style vertexStyle(look, opts). Rend vrai si quelque chose est peint. */
export function paintVertex(ctx, x, y, look, opts = {}) {
  if (!ctx || !Number.isFinite(x) || !Number.isFinite(y)) return false;
  const v = vertexStyle(look, opts);
  ctx.save();
  ctx.beginPath();
  ctx.arc(x, y, v.r, 0, Math.PI * 2);
  ctx.fillStyle = v.ink;
  ctx.fill();
  if (v.ring) {
    ctx.strokeStyle = v.ring;
    ctx.lineWidth = 1.5;
    ctx.stroke();
  }
  ctx.restore();
  return true;
}

/** Le motif « cross » d'un style nommé : de petits traits en travers du trait plein, à pas régulier le long du chemin (`q`, en px), de la même encre. Un trait barré dit « faux » sans
 *  la couleur (l'ergonome, 21 déc. 2026 : jamais la couleur seule). `w` : l'épaisseur du trait, `ink` : son encre. */
function ticks(ctx, q, w, ink) {
  const step = Math.max(11, w * 3.4),
    half = w * 2.1;
  let next = step / 2; // la distance du premier petit trait au début du segment : à mi-pas, un trait court en porte aussi
  ctx.save();
  ctx.lineCap = 'butt';
  ctx.strokeStyle = ink;
  ctx.lineWidth = 2.2;
  for (let i = 1; i < q.length; i++) {
    const a = q[i - 1],
      b = q[i],
      len = Math.hypot(b.x - a.x, b.y - a.y);
    if (!(len > 0)) continue;
    const ux = (b.x - a.x) / len,
      uy = (b.y - a.y) / len;
    let d = next;
    for (; d <= len; d += step) {
      const x = a.x + ux * d,
        y = a.y + uy * d;
      ctx.beginPath();
      ctx.moveTo(x - uy * half, y + ux * half);
      ctx.lineTo(x + uy * half, y - ux * half);
      ctx.stroke();
    }
    next = d - len; // le pas continue sur le segment suivant
  }
  ctx.restore();
}

/** Le trait d'un tour de piste selon le type d'aéronef (l'ergonome, couloir C1, 23 déc. 2026) : le planeur en tirets 7/4, l'ULM 14/10, le remorqueur tiret-point
 *  12 · 7 · point · 7 (un segment de longueur nulle, le bout rond fait le point) ; l'avion, l'hélicoptère et le tracé pour tous restent pleins. trace.sign : le nom du signe (circuits.js typeSign). */
const SIGN_DASH = {
  'ac-glider': [7, 4],
  'ac-microlight': [14, 10],
  'ac-tug': [12, 7, 0, 7]
};
/** Peindre UN tracé. trace : { aircraft: 'fixed' | 'rotary', kind: 'circuit' | autre (un itinéraire : trait fin), phase: 'departure' (violet, fin) | autre,
 *  segments: [[{ lat, lon }, …], …]
 *  (des sous-chemins ouverts, jamais joints ; un tour fermé arrive avec son premier point répété), arrows: [{ lat, lon, az }] (les flèches posées par
 *  l'auteur, az en degrés vrais), 'branch' (une flèche au milieu de chaque branche assez longue, dans l'ordre des points) ou 'end' (une seule, au bout du
 *  dernier sous-chemin : un sens unique), label: texte ou null (posé au-dessus de la branche la plus longue). opts : { state: 'reviewed' | 'unreviewed' |
 *  'schema', theme: { bg, dark }, look: un nom de LOOKS (TRACE_LOOKS) ou rien — un nom inconnu vaut rien : le style de la Carte, clear: les rectangles (px) que la
 *  pointe 'end' ne couvre pas, headAt ; one marked `cut: true` also interrupts the stroke ; part: 'all' (default), 'strokes' (the line only) or 'heads' (the
 *  arrow heads and the label only: D, the ergonomist, 20 Dec 2026 — on the Map the strokes go under the runways and the route, the heads above) }. toC(lat, lon) → { x, y }.
 *  Rend vrai si quelque chose est peint. */
export function paint(ctx, toC, trace, {
  state = 'reviewed',
  theme = {},
  look = null,
  clear = null,
  part = 'all'
} = {}) {
  const lk = Object.prototype.hasOwnProperty.call(LOOKS, look) ? LOOKS[look] : null;
  if (!ctx || !trace || !Array.isArray(trace.segments) || !STATES.has(state)) return false;
  const bg = theme.bg || '#ffffff',
    col = lk ? lk.ink[theme.dark ? 1 : 0] : traceInk(trace, !!theme.dark),
    dots = lk?.pattern === 'dots',
    cross = lk?.pattern === 'cross',
    schema = state === 'schema',
    w = schema ? 1 : lk ? lk.width : traceWidth(trace), // un schéma reste fin (1 px), même sous un style nommé
    // [épaisseur, encre] dessinés l'un sur l'autre : le liseré du fond, puis le trait
    strokes = schema ? [
      [w, col]
    ] : [
      [!lk && w === THIN ? THIN_HALO : w + 2.6, bg],
      [w, col]
    ];
  let longest = null,
    drawn = false,
    tail = null; // le dernier sous-chemin, en px (la flèche 'end' : headAt)
  ctx.save();
  if (schema) ctx.globalAlpha *= SCHEMA_ALPHA;
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';
  const branches = [];

  // a rectangle marked `cut` (an arrow of the Map) interrupts the stroke: one clip per rectangle, so that two that overlap still
  // stay both empty (an even-odd clip of their union would paint their overlap again); the heads are painted after, unclipped
  ctx.save();
  for (const r of (clear || []).filter(r => r?.cut)) {
    ctx.beginPath();
    ctx.rect(-1e6, -1e6, 2e6, 2e6);
    ctx.rect(r.x0, r.y0, r.x1 - r.x0, r.y1 - r.y0);
    ctx.clip('evenodd');
  }

  for (const sg of trace.segments) {
    const q = (Array.isArray(sg) ? sg : []).map(p => toC(p.lat, p.lon)).filter(p => p && Number.isFinite(p.x) && Number.isFinite(p.y));
    if (q.length < 2) continue;
    drawn = true;
    tail = q;
    if (part !== 'heads') strokes.forEach(([lw, ink], i) => {
      ctx.strokeStyle = ink;
      ctx.lineWidth = lw;
      ctx.setLineDash(!(i || schema) ? [] : dots ? [0, lw * 2.2] :
        i === strokes.length - 1 && SIGN_DASH[trace.sign] || []
      ); // le liseré du fond est continu sous les points ; un trait plein, sinon — sauf le trait du tour d'un type (le couloir C1)
      ctx.beginPath();
      q.forEach((p, j) => j ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y));
      ctx.stroke();
    });
    ctx.setLineDash([]);
    if (cross && part !== 'heads') ticks(ctx, q, w, col);
    for (let i = 1; i < q.length; i++) {
      const a = q[i - 1],
        b = q[i],
        len = Math.hypot(b.x - a.x, b.y - a.y);
      if (len <= MIN_BRANCH) continue;
      const br = {
        len,
        mx: (a.x + b.x) / 2,
        my: (a.y + b.y) / 2,
        ang: Math.atan2(b.y - a.y, b.x - a.x)
      };
      branches.push(br);
      if (!longest || len > longest.len) longest = br;
    }
  }
  ctx.restore();
  if (part === 'strokes') {
    ctx.restore();
    return drawn;
  }

  // les flèches de sens : celles de l'auteur, sinon une par branche
  ctx.fillStyle = col;
  ctx.strokeStyle = col;
  ctx.lineWidth = 1.4;
  if (trace.arrows === 'branch') {
    for (const b of branches) head(ctx, b.mx, b.my, b.ang);
  } else if (trace.arrows === 'end') {
    if (tail) {
      const h = headAt(tail, clear);
      head(ctx, h.x, h.y, h.ang);
    }
  } else {
    for (const a of Array.isArray(trace.arrows) ? trace.arrows : []) {
      const p = toC(a.lat, a.lon),
        r = a.az * Math.PI / 180,
        k = toC(a.lat + .0005 * Math.cos(r), a.lon + .0005 * Math.sin(r) / Math.max(.2, Math.cos(a.lat * Math.PI / 180))),
        ang = Math.atan2(k.y - p.y, k.x - p.x);
      if (Number.isFinite(ang)) head(ctx, p.x, p.y, ang);
    }
  }
  if (trace.label && longest) { // l'altitude (ou la hauteur) du tour sur sa branche la plus longue, jamais inventée
    ctx.font = '700 11px Arial,sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.lineWidth = 3;
    ctx.strokeStyle = bg;
    ctx.fillStyle = col;
    ctx.strokeText(trace.label, longest.mx, longest.my - 11);
    ctx.fillText(trace.label, longest.mx, longest.my - 11);
  }
  ctx.restore();
  return drawn;
}
export const LABEL_FONT = '700 11px Arial,sans-serif';

/** The places of the label of a track of the Map, asked of the Map's collision pass (never a second pass): on ITS track, at the middle of
 *  the downwind leg — the branch parallel to the runway, the farthest from it — on the outer side, where the altitude of the circuit is
 *  flown; no room: the middle of the next branch, then the thirds of the branches, still outside; none: the label is silent (the card says the cote). The ergonomist,
 *  20 Dec 2026 (B): « jamais empilée au centre du terrain ». A CIRCUIT measured from its runway (B made precise, 21 Dec 2026): along ITS downwind — the middle, else
 *  elsewhere on that leg — then on the two side legs; never on the leg of the runway (a parallel branch nearer the axis than half the downwind's distance). Never on a
 *  runway band: the Map's collision pass refuses those places (the request's `offBands`, circuits.js askTraceLabels). `axis`: { x, y, ux, uy } the runway's line in px (ux, uy null: the
 *  direction of the longest branch, through the aerodrome), null: the longest branch itself. ctx measures the text (its font set here).
 *  → { anchor, boxes } (rectangles in px with cx, cy, the preferred first), or null without a long enough branch. */
const PARALLEL = .9; // |cos| of the angle between a branch and the runway: a branch within about 25° of it is parallel
const LABEL_AIR = 6; // px between the stroke and the label
const DOWNWIND_SHARE = .5; // a parallel branch at less than this share of the downwind's distance from the axis is the leg of the runway
export function labelPlaces(ctx, toC, trace, text, axis = null) {
  if (!ctx || !text || !Array.isArray(trace?.segments)) return null;
  const br = [];
  for (const sg of trace.segments) {
    const q = (Array.isArray(sg) ? sg : []).map(p => toC(p.lat, p.lon)).filter(p => p && Number.isFinite(p.x) && Number.isFinite(p.y));
    for (let i = 1; i < q.length; i++) {
      const len = Math.hypot(q[i].x - q[i - 1].x, q[i].y - q[i - 1].y);
      if (len > MIN_BRANCH) br.push({
        ux: (q[i].x - q[i - 1].x) / len,
        uy: (q[i].y - q[i - 1].y) / len,
        mx: (q[i].x + q[i - 1].x) / 2,
        my: (q[i].y + q[i - 1].y) / 2,
        len
      });
    }
  }
  if (!br.length) return null;
  const long = br.reduce((m, b) => b.len > m.len ? b : m),
    ax = {
      x: axis?.x ?? long.mx,
      y: axis?.y ?? long.my,
      ux: axis?.ux ?? long.ux,
      uy: axis?.uy ?? long.uy
    },
    side = b => (b.mx - ax.x) * -ax.uy + (b.my - ax.y) * ax.ux, // signed distance of the middle of a branch from the axis
    par = b => Math.abs(b.ux * ax.ux + b.uy * ax.uy) >= PARALLEL;

  // the downwind first: the parallel branches, the farthest from the axis first; then the others, the farthest first
  const order = [...br].sort((u, v) => (par(v) - par(u)) || Math.abs(side(v)) - Math.abs(side(u)));
  ctx.save();
  ctx.font = LABEL_FONT;
  const w = Math.ceil(ctx.measureText(text).width) + 6,
    h = 15;
  ctx.restore();
  // the middle of each branch in that order, then its thirds (a branch partly off the screen or crossed): always outside — the normal of a
  // branch turned away from the middle of the track (weighted by length), so that the upwind on the runway's axis and the crosswind, too,
  // put their label outside the circuit, never inside it
  const total = br.reduce((t, b) => t + b.len, 0),
    gx = br.reduce((t, b) => t + b.mx * b.len, 0) / total,
    gy = br.reduce((t, b) => t + b.my * b.len, 0) / total;
  const at = (b, t) => {
    let nx = -b.uy,
      ny = b.ux;
    if (nx * (b.mx - gx) + ny * (b.my - gy) < 0) {
      nx = -nx;
      ny = -ny;
    }
    const d = LABEL_AIR + (Math.abs(nx) * w + Math.abs(ny) * h) / 2,
      cx = b.mx + b.ux * b.len * (t - .5) + nx * d,
      cy = b.my + b.uy * b.len * (t - .5) + ny * d;
    return {
      x0: cx - w / 2,
      x1: cx + w / 2,
      y0: cy - h / 2,
      y1: cy + h / 2,
      cx,
      cy
    };
  };
  // a circuit of a runway (B, 21 Dec 2026): its downwind (middle, then elsewhere along it), then its side legs; the leg of the runway never
  const circuit = trace.kind === 'circuit' && trace.phase !== 'departure' && axis?.ux != null,
    far = Math.max(0, ...br.filter(par).map(b => Math.abs(side(b)))),
    downwind = br.filter(b => par(b) && far > 0 && Math.abs(side(b)) >= far * DOWNWIND_SHARE),
    sides = br.filter(b => !par(b)).sort((u, v) => v.len - u.len);
  let list;
  if (circuit) {
    downwind.sort((u, v) => Math.abs(side(v)) - Math.abs(side(u)) || v.len - u.len);
    list = [...downwind.flatMap(b => [.5, 1 / 3, 2 / 3, .25, .75].map(t => [b, t])), ...sides.flatMap(b => [.5, 1 / 3, 2 / 3].map(t => [b,
      t
    ]))];
  } else {
    const first = order.slice(0, 6);
    list = [...first.map(b => [b, .5]), ...first.flatMap(b => [
      [b, 1 / 3],
      [b, 2 / 3]
    ])];
  }
  const boxes = list.map(([b, t]) => at(b, t));
  if (!boxes.length) return null;
  const lead = circuit ? downwind[0] || sides[0] || order[0] : order[0];
  return {
    anchor: {
      x: lead.mx,
      y: lead.my
    },
    boxes
  };
}
/** Peindre l'étiquette d'un tracé dans la place r que la passe lui a donnée, PAR-DESSUS les traits : un fond à la couleur de la carte (aucun trait ne la barre), le texte à
 *  l'encre du tracé (traceInk). */
export function paintLabel(ctx, r, text, trace, theme = {}) {
  if (!ctx || !r || !text) return;
  const cx = Number.isFinite(r.cx) ? r.cx : (r.x0 + r.x1) / 2,
    cy = Number.isFinite(r.cy) ? r.cy : (r.y0 + r.y1) / 2;
  ctx.save();
  ctx.globalAlpha = .88;
  ctx.fillStyle = theme.bg || '#ffffff';
  ctx.fillRect(r.x0, r.y0, r.x1 - r.x0, r.y1 - r.y0);
  ctx.globalAlpha = 1;
  ctx.font = LABEL_FONT;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillStyle = traceInk(trace, !!theme.dark);
  ctx.fillText(text, cx, cy + .5);
  ctx.restore();
}
/** La pastille d'une encre (la légende de la Carte, l'ergonome, 20 déc. 2026 : « c'est l'encre qui est la marque, pas le trait ») : un disque plein de rayon rad en
 *  (x, y), à l'encre du tracé (traceInk : la famille, ou le violet du départ), cerné du fond. */
export function inkDot(ctx, x, y, rad, trace, theme = {}) {
  if (!ctx) return false;
  ctx.save();
  ctx.beginPath();
  ctx.arc(x, y, rad, 0, Math.PI * 2);
  ctx.fillStyle = traceInk(trace, !!theme.dark);
  ctx.fill();
  ctx.restore();
  return true;
}
/** La pastille de légende d'un style : un bout de tracé peint par paint lui-même dans le rectangle (x, y, w, h) du canevas — le motif, pas un carré de couleur.
 *  look : un nom de TRACE_LOOKS ; opts : { state, theme } comme paint, et { aircraft, kind, phase } du tracé montré (la légende de la Carte : épais, fin, noir, vert,
 *  violet). Rend vrai si quelque chose est peint. */
export function traceSwatch(ctx, x, y, w, h, look, {
  state = 'reviewed',
  theme = {},
  aircraft = 'fixed',
  kind = 'circuit',
  phase = null,
  sign = null
} = {}) {
  if (!(w > 8) || !(h > 0)) return false;
  const m = y + h / 2;
  return paint(ctx, (lat, lon) => ({
    x: lon,
    y: lat
  }), {
    aircraft,
    kind,
    phase,
    sign, // the sign of the type: its stroke (plain, dashes, dash-dot) as on the Map
    segments: [
      [{
        lat: m,
        lon: x + 4
      }, {
        lat: m,
        lon: x + w - 4
      }]
    ],
    arrows: [],
    label: null
  }, {
    state,
    theme,
    look
  });
}
