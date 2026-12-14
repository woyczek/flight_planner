// V3 maps — le peintre des tracés VFR (tours de piste, cheminements) : UNE définition du style d'un tracé, appelée par la Carte (circuits.js drawCircuits)
// et par l'écran Maintenance › Cartes (Planches). Plus aucun style de tracé hors d'ici (l'ergonome, 14 déc. 2026).
// Pur : ni état de module, ni page, ni réseau ; l'appelant donne le contexte 2D, sa projection et le tracé, déjà validés et en coordonnées géographiques
// (Maintenance convertit les siennes par le calage de la page avant d'appeler). Un tracé REFUSÉ ne s'appelle pas : l'appelant l'écarte.
//   import { paint } from './lib/trace_paint.js';
//
// La couleur et le tiret disent l'AÉRONEF (voilure fixe : noir, blanc la nuit, trait plein ; voilure tournante : vert, tirets 7-5). L'ÉTAT dit d'où vient le tracé :
//   'reviewed'   relu par une personne : trait plein, liseré du fond ;
//   'xml'        le fichier d'extraction : le même trait (le fichier a sa propre fiche et ses propres mots, sur la fiche du terrain) ;
//   'unreviewed' lu par le lecteur, pas encore relu : trait CREUX (large à la couleur de l'aéronef, cœur à la couleur du fond), flèches en contour.
// « Creux » ne dit que « non relu » : rien d'autre dans ce peintre n'est dessiné en contour.

const COLORS = {
  fixed: ['#111111', '#f2f2f2'], // [jour, nuit]
  rotary: ['#2e7d32', '#81c784']
};
const DASH = [7, 5],
  MIN_BRANCH = 24, // une branche plus courte (px) ne porte ni flèche ni étiquette
  STATES = new Set(['reviewed', 'unreviewed', 'xml']);

/** La couleur d'un aéronef ('fixed' | 'rotary') sur un fond clair ou sombre. */
export const traceColor = (aircraft, dark) => (COLORS[aircraft] || COLORS.fixed)[dark ? 1 : 0];

/** Une pointe de flèche en (x, y) dans la direction `ang` (radians, repère du canevas), pleine ou en contour. */
function head(ctx, x, y, ang, hollow) {
  const c = Math.cos(ang),
    s = Math.sin(ang);
  ctx.beginPath();
  ctx.moveTo(x + 6 * c, y + 6 * s);
  ctx.lineTo(x - 5 * c + 5 * s, y - 5 * s - 5 * c);
  ctx.lineTo(x - 5 * c - 5 * s, y - 5 * s + 5 * c);
  ctx.closePath();
  if (hollow) {
    ctx.fill(); // le fond d'abord (fillStyle = fond), puis le contour
    ctx.stroke();
  } else ctx.fill();
}

/** Peindre UN tracé. trace : { aircraft: 'fixed' | 'rotary', kind: 'circuit' | autre (un cheminement : trait plus fin), segments: [[{ lat, lon }, …], …]
 *  (des sous-chemins ouverts, jamais joints ; un tour fermé arrive avec son premier point répété), arrows: [{ lat, lon, az }] (les flèches posées par
 *  l'auteur, az en degrés vrais) ou 'branch' (une flèche au milieu de chaque branche assez longue, dans l'ordre des points), label: texte ou null (posé
 *  au-dessus de la branche la plus longue). opts : { state: 'reviewed' | 'unreviewed' | 'xml', theme: { bg, dark } }. toC(lat, lon) → { x, y }.
 *  Rend vrai si quelque chose est peint. */
export function paint(ctx, toC, trace, {
  state = 'reviewed',
  theme = {}
} = {}) {
  if (!ctx || !trace || !Array.isArray(trace.segments) || !STATES.has(state)) return false;
  const bg = theme.bg || '#ffffff',
    col = traceColor(trace.aircraft, !!theme.dark),
    dash = trace.aircraft === 'rotary' ? DASH : [],
    hollow = state === 'unreviewed',
    w = trace.kind === 'circuit' ? 2.4 : 1.8,
    // [épaisseur, encre] dessinés l'un sur l'autre : le liseré du fond, puis le trait ; creux : le liseré, le trait large, le cœur du fond
    strokes = hollow ? [
      [w + 4.6, bg],
      [w + 2, col],
      [w - .6, bg]
    ] : [
      [w + 2.6, bg],
      [w, col]
    ];
  let longest = null,
    drawn = false;
  ctx.save();
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';
  const branches = [];
  for (const sg of trace.segments) {
    const q = (Array.isArray(sg) ? sg : []).map(p => toC(p.lat, p.lon)).filter(p => p && Number.isFinite(p.x) && Number.isFinite(p.y));
    if (q.length < 2) continue;
    drawn = true;
    strokes.forEach(([lw, ink], i) => {
      ctx.strokeStyle = ink;
      ctx.lineWidth = lw;
      ctx.setLineDash(i ? dash : []); // le liseré du fond est continu sous les tirets
      ctx.beginPath();
      q.forEach((p, j) => j ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y));
      ctx.stroke();
    });
    ctx.setLineDash([]);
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
  // les flèches de sens : celles de l'auteur, sinon une par branche ; en contour pour un tracé non relu
  ctx.fillStyle = hollow ? bg : col;
  ctx.strokeStyle = col;
  ctx.lineWidth = 1.4;
  if (trace.arrows === 'branch') {
    for (const b of branches) head(ctx, b.mx, b.my, b.ang, hollow);
  } else {
    for (const a of Array.isArray(trace.arrows) ? trace.arrows : []) {
      const p = toC(a.lat, a.lon),
        r = a.az * Math.PI / 180,
        k = toC(a.lat + .0005 * Math.cos(r), a.lon + .0005 * Math.sin(r) / Math.max(.2, Math.cos(a.lat * Math.PI / 180))),
        ang = Math.atan2(k.y - p.y, k.x - p.x);
      if (Number.isFinite(ang)) head(ctx, p.x, p.y, ang, hollow);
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
