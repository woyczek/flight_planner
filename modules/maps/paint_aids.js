// V3 maps — les peintres de la Carte qu'un autre écran appelle tels quels : l'aide de calage de Maintenance › Cartes (modules/data/planches_aids.js,
// branché par usePainter) dessine sous la planche les aides radio et les points, les procédures du terrain, les espaces et les voies AVEC le code de
// la Carte, jamais une copie (le relais et l'ergonome, 16 déc. 2026 : « Cartes ne redessine rien »). Pur : ni état de module, ni page, ni réseau ;
// l'appelant donne le contexte 2D, sa projection et les fiches déjà lues (AeroDB). La Carte appelle elle-même les peintres d'ici (procs.js :
// arrowOf, vecFrom, paintRunways ; choose.js et consult.js : strokeTrace) : un seul chemin de dessin.
//   import { paintAids, procTraces, AID_LAYERS, aidsReady, PAINT_SCRIPTS } from '/modules/maps/paint_aids.js';
// SCRIPTS CLASSIQUES À CHARGER AVANT paintAids, dans cet ordre (PAINT_SCRIPTS) : frame/lib/vlimit.js (window.SogVlimit), modules/maps/lib/aero_symbols.js
// (window.SiaAero), modules/maps/render.js (window.MapsRender), modules/maps/render_airspace.js (MapsRender.parts.airspace), modules/maps/render_route.js
// (MapsRender.parts.route) — la liste de la Carte (screen.js LIBS). Une partie absente : paintAids rend null, aidsReady() dit laquelle ; jamais une erreur.
//
// Les couches sans état de la Carte (espaces, voies, balises, points) sont celles de window.MapsRender.draw (render.js et ses parties, scripts classiques
// que la Carte charge) avec SON profil IFR et SES seuils de zoom (zoom_table.js) : les espaces suivent le filtre de la Carte à cette échelle (le trait et la
// bande intérieure, jamais une surface remplie). Sans render.js chargé, paintAids ne dessine rien et rend null.
//
// Le tracé des procédures DU VOL (procs.js layout : bout de 2 NM d'une jambe sans point, approche interrompue, virages arrondis) ne s'exporte pas sans être
// réécrit : il lit le chemin du vol (S.route.path) et le choix des procédures (S.procs). Une procédure du terrain hors du vol est tracée ici comme la Carte
// trace la procédure CONSULTÉE (consult.js) : ses points placés, l'approche interrompue à part, d'un seul trait (procTraces) ; ses points, le rond cerclé et
// le nom des points du vol (paintFix, fixParts, paintLines : le peintre de procs.js), leur rôle publié quand la base le garde.

import {
  nearLon
} from '../../frame/lib/geo.js';
import {
  runwayAxis
} from '../../frame/lib/wind.js';
import {
  pointsOf
} from '../../frame/lib/pane_model.js';
import {
  ZOOM_IFR
} from './zoom_table.js';
import {
  ATTRIBUTION,
  sanitize as groundOf,
  groundShown,
  paintGround
} from './ground_paint.js';
import {
  TX
} from './texts.js';

const RAD = Math.PI / 180;
const num = v => v !== null && v !== undefined && v !== '' && Number.isFinite(+v);
/** Longueur (px) d'un vecteur de seuil, quel que soit le zoom. */
export const VEC_PX = 24;
/** Le numéro d'une piste (« RW27L » → « 27L »). */
export const rwNo = id => String(id ?? '').trim().toUpperCase().replace(/^RW/, '');
/** Point à nm de a le long du cap crs (degrés ; plan local, le trait est court). */
export const ahead = (a, crs, nm) => ({
  lat: a.lat + nm / 60 * Math.cos(crs * RAD),
  lon: a.lon + nm / 60 * Math.sin(crs * RAD) / Math.max(.2, Math.cos(a.lat * RAD))
});

// ---------------------------------------------------------------- pistes (sorti de procs.js, le 16 déc. 2026)
/** Vecteur de seuil d'une piste rw (fiche d'aerodb) parmi les pistes list du terrain : { a (le seuil), b (VEC_PX plus loin le long du
 *  relèvement vrai, sur l'écran), name, col } ; null sans position ni relèvement. Partagé avec le mode « choisir sur la carte »
 *  (choose.js), qui les dessine toutes. */
export function arrowOf(toC, rw, list, magVar, col) {
  if (!num(rw?.lat) || !num(rw?.lon)) return null;
  const brg = runwayAxis(rw, {
    list,
    magVar
  });
  if (brg === null) return null;
  // le sens sur l'écran : un point 1 NM plus loin, projeté ; le vecteur a toujours VEC_PX, quel que soit le zoom
  const end = ahead({
      lat: +rw.lat,
      lon: +rw.lon
    }, brg, 1),
    a = toC(+rw.lat, +rw.lon),
    e = toC(end.lat, nearLon(end.lon, +rw.lon)),
    len = Math.hypot(e.x - a.x, e.y - a.y) || 1;
  return {
    a,
    b: {
      x: a.x + (e.x - a.x) / len * VEC_PX,
      y: a.y + (e.y - a.y) / len * VEC_PX
    },
    name: rwNo(rw.id),
    col
  };
}
/** Les places du numéro d'un vecteur de seuil (SOG-0319) : le CARTOUCHE entier, tel qu'il est dessiné (blanc sur noir, 16 px de haut, le texte plus 8 px de large, 16 px au moins), liseré d'un pixel
 *  compris — pas la boîte plus étroite de l'ancien dessin, que le nom du terrain pouvait déborder ; d'abord en queue, derrière le seuil, puis plus loin derrière, puis de chaque côté : quand la
 *  première est prise, c'est tout le cartouche (fond et texte ensemble) qui se déplace à la suivante. Chaque place porte son centre (cx, cy). */
export function numPlaces(ctx, w) {
  // l'ergonome, 20 déc. 2026 (K2116, « 23 » glissé sur la pointe d'un itinéraire VFR : « un numéro de piste n'a de sens que collé à son seuil ») : trois places, toutes CONTRE le
  // seuil — dans l'axe derrière lui, puis de part et d'autre en arrière (la boîte touche le seuil à NUM_AIR près) ; plus de places plus loin (étaient 16 px plus loin dans l'axe et
  // 30 px derrière sur les côtés). Une place sur le trait d'une autre chose (w.avoid : les segments des tracés VFR dessinés, draw.js) vient après les autres ;
  // D (l'ergonome, 20 déc. 2026, « une piste n'est jamais cachée par un tracé ») : sans place hors des traits, le cartouche est peint à sa première place PAR-DESSUS le
  // trait (les tracés sont peints dessous, render.js), au lieu de se taire — sur le banc dense, aucun numéro n'était plus écrit aux zooms 12 et 14
  const dx = w.b.x - w.a.x,
    dy = w.b.y - w.a.y,
    len = Math.hypot(dx, dy) || 1,
    ux = dx / len,
    uy = dy / len;
  ctx.font = '700 11px Arial,sans-serif';
  const bw = Math.max(16, ctx.measureText(w.name).width + 8),
    hx = bw / 2 + 1,
    hy = 9,
    at = (cx, cy) => ({
      x0: cx - hx,
      y0: cy - hy,
      x1: cx + hx,
      y1: cy + hy,
      cx,
      cy,
      bw
    }),
    // le centre à distance t du seuil dans la direction (ex, ey) : la boîte touche le seuil (t le plus petit qui l'en sort), plus NUM_AIR
    touch = (ex, ey) => {
      const n = Math.hypot(ex, ey) || 1,
        qx = ex / n,
        qy = ey / n,
        t = Math.min(Math.abs(qx) > 1e-6 ? hx / Math.abs(qx) : Infinity, Math.abs(qy) > 1e-6 ? hy / Math.abs(qy) : Infinity) + NUM_AIR;
      return at(w.a.x + qx * t, w.a.y + qy * t);
    };
  const places = [
      at(w.a.x - ux * 11, w.a.y - uy * 11), // derrière le seuil, dans l'axe (la place de toujours ; vecFrom pose le vecteur derrière elle)
      touch(-ux - uy, -uy + ux),
      touch(-ux + uy, -uy - ux)
    ],
    onStroke = r => (w.avoid || []).some(s => segHits(s.a, s.b, r, STROKE_AIR));
  return [...places.filter(r => !onStroke(r)), ...places.filter(onStroke)];
}
/** L'air entre la boîte d'un numéro et son seuil (px), sur les places de côté. */
const NUM_AIR = 2;
/** La demi-épaisseur d'un trait de tracé VFR et son air (px) : une place de numéro qui en approche plus est sur le trait. */
const STROKE_AIR = 3;
/** Le segment a-b passe-t-il dans la boîte r élargie de m ? (Liang-Barsky.) */
export function segHits(a, b, r, m) {
  const x0 = r.x0 - m,
    x1 = r.x1 + m,
    y0 = r.y0 - m,
    y1 = r.y1 + m,
    dx = b.x - a.x,
    dy = b.y - a.y;
  let t0 = 0,
    t1 = 1;
  for (const [p, q] of [
      [-dx, a.x - x0],
      [dx, x1 - a.x],
      [-dy, a.y - y0],
      [dy, y1 - a.y]
    ]) {
    if (p === 0) {
      if (q < 0) return false;
    } else {
      const t = q / p;
      if (p < 0) {
        if (t > t1) return false;
        if (t > t0) t0 = t;
      } else {
        if (t < t0) return false;
        if (t < t1) t1 = t;
      }
    }
  }
  return true;
}

/** The air (px) kept between a label and a runway band, beyond its half-width (its halo is 2 px on either side). */
const BAND_AIR = 3;

/** The runway bands drawn at this image, told to the collision pass (`pl.band`, aero_symbols.js pass): a request marked `offBands` (the labels of the VFR tracks,
 *  the boxes of the beacons) never takes a place that comes within BAND_AIR of one (the ergonomist, 21 Dec 2026: B and the pair ILS-DME, ONE rule in the placer).
 *  strips: [{ a, b, wpx }] in px of the view (ground_paint.js stripsOf); pl: the placer of the view (draw.js viewPlacer). */
export function reserveBands(pl, strips) {
  for (const st of strips || [])
    if (st?.a && st?.b) pl?.band?.({
      hits: r => segHits(st.a, st.b, r, (+st.wpx || 0) / 2 + BAND_AIR)
    });
}
/** Le cartouche d'un numéro de piste sur le contexte brut `raw` : blanc sur noir, liseré blanc, centré en (nx, ny), large de bw. */
export function numSign(raw, name, nx, ny, bw) {
  raw.fillStyle = '#000000';
  raw.fillRect(nx - bw / 2, ny - 8, bw, 16);
  raw.lineWidth = 1;
  raw.strokeStyle = '#ffffff';
  raw.strokeRect(nx - bw / 2 + .5, ny - 7.5, bw - 1, 15);
  raw.fillStyle = '#ffffff';
  raw.fillText(name, nx, ny);
}
/** Le vecteur de seuil d'une piste, hors de la piste (l'utilisateur, 14 déc. 2026 : « vue ifr : flèche au delà de la piste ») : sur le
 *  prolongement de l'axe, côté approche, derrière la place du numéro (11 px derrière le seuil, la demi-longueur du cartouche dans l'axe et
 *  4 px d'air), long de VEC_PX et pointé vers le seuil, dans le sens de la piste. Jamais sur la piste ni sur la bande de la couche sol : la
 *  flèche peinte contre le numéro, sur le seuil, se lisait comme une marque au sol (« retour du bug de la flèche sur le seuil de piste »).
 *  Rend { tail, head, ux, uy } en px de la vue. */
export function vecFrom(w, bw = 16) {
  const dx = w.b.x - w.a.x,
    dy = w.b.y - w.a.y,
    len = Math.hypot(dx, dy) || 1,
    ux = dx / len,
    uy = dy / len,
    // w.slide: the px it moved outward off a beacon symbol (slideVectors)
    back = 11 + (bw / 2 + 1) * Math.abs(ux) + 9 * Math.abs(uy) + 4 + (+w.slide || 0);
  return {
    head: {
      x: w.a.x - ux * back,
      y: w.a.y - uy * back
    },
    tail: {
      x: w.a.x - ux * (back + VEC_PX),
      y: w.a.y - uy * (back + VEC_PX)
    },
    ux,
    uy
  };
}
/** The threshold vectors that leave the beacon symbols (the ergonomist, 21 Dec 2026, LFBO: the vector of 14R over the mark of the ILS 32L): a symbol stands at
 *  its real place and never moves; a vector's place along its axis is a convention, so the vector yields — it slides outward on the ladder of the Map
 *  (`steps`, SiaAero.axisSteps: the one of the ILS box, same step, same bound) until it covers none (its shaft, head and edge: segHits with the half-width of
 *  its wings). None free within the bound: it stays where it is (slide 0), painted as before — the vector of the flight's runway is never silent. Sets
 *  `w.slide`, read by vecFrom: the painting, the reservation of the VFR view and the legend see the same vector. */
export function slideVectors(ctx, arrows, symbols, steps) {
  ctx.save();
  ctx.font = '700 11px Arial,sans-serif';
  for (const w of arrows) {
    w.slide = 0;
    if (w.noVec || !symbols?.length) continue;
    const bw = Math.max(16, ctx.measureText(w.name).width + 8),
      pad = (5 + (w.lw || 2)) * .55 + 1.5,
      covers = () => {
        const v = vecFrom(w, bw);
        return symbols.some(r => segHits(v.tail, v.head, r, pad));
      },
      free = steps.find(d => {
        w.slide = d;
        return !covers();
      });
    w.slide = free ?? 0;
  }
  ctx.restore();
}
/** La demande de place du numéro d'un vecteur de seuil à la passe de collision (rang runway). */
const askNum = (ctx, w, pl) => window.MapsRender.kit.ask(pl, {
  layer: 'points',
  rank: 'runway',
  key: `rwy:${w.name}@${Math.round(w.a.x)},${Math.round(w.a.y)}`,
  anchor: w.a,
  boxes: numPlaces(ctx, w)
});
/** Réserve dans la passe de collision la place des numéros de piste avant les balises (l'utilisateur, 30/10 : « a minima le numéro
 *  de piste au seuil » ; une balise cachée coûte moins qu'une piste muette) : w.num = la place prise, ou false. */
export function reserveRunways(ctx, arrows, pl) {
  if (!arrows?.length || !pl) return;
  ctx.save();
  for (const w of arrows) w.num = askNum(ctx, w, pl) || false;
  ctx.restore();
}
/** Dessine les vecteurs de seuil (vecFrom : hors de la piste, côté approche, derrière le numéro, pointés vers le seuil ; épaisseur lw,
 *  liseré du fond bg, une petite pointe), puis l'indicatif derrière le seuil (à la place réservée par reserveRunways, sinon à une place
 *  libre de pl). Une piste marquée `noVec` (vue VFR, sa main connue : draw.js) n'a que son numéro. sign(s) reçoit chaque numéro écrit
 *  ({ name, fs, bg, fg } : la Carte les range pour ses cas). */
export function paintRunways(ctx, arrows, pl = null, {
  bg,
  sign = null
}) {
  if (!arrows?.length) return;
  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  for (const w of arrows) {
    ctx.font = '700 11px Arial,sans-serif';
    const {
      head,
      tail,
      ux,
      uy
    } = vecFrom(w, Math.max(16, ctx.measureText(w.name).width + 8)),
      lw = w.lw || 2,
      h = 5 + lw,
      base = {
        x: head.x - ux * h,
        y: head.y - uy * h
      };
    if (!w.noVec) {
      for (const [col, k] of [
          [bg, lw + 3],
          [w.col, lw]
        ]) {
        ctx.strokeStyle = col;
        ctx.lineWidth = k;
        ctx.beginPath();
        ctx.moveTo(tail.x, tail.y);
        ctx.lineTo(base.x, base.y);
        ctx.stroke();
      }
      ctx.fillStyle = w.col;
      ctx.strokeStyle = bg;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(head.x, head.y);
      ctx.lineTo(base.x - uy * h * .55, base.y + ux * h * .55);
      ctx.lineTo(base.x + uy * h * .55, base.y - ux * h * .55);
      ctx.closePath();
      ctx.stroke();
      ctx.fill();
    }
    // l'indicatif en queue, derrière le seuil
    ctx.font = `${lw > 2.5 ? 700 : 600} 11px Arial,sans-serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    // le cartouche entier à la place prise (réservée d'avance par reserveRunways, sinon demandée ici à la passe de collision) ; sans placeur, derrière le seuil
    w.numAt = null; // SOG-0388 : posé plus bas si le numéro est écrit à cette image
    if (w.num === false) continue;
    const place = w.num || (pl ? askNum(ctx, w, pl) : numPlaces(ctx, w)[0]);
    if (!place) continue; // sans place, le numéro n'est pas écrit (le vecteur reste)
    const nx = place.cx,
      ny = place.cy;
    ctx.font = `700 11px Arial,sans-serif`;
    const bw = place.bw;
    w.numAt = {
      nx,
      ny,
      bw
    }; // SOG-0388 : la place du cartouche écrit, pour le repeindre au-dessus de la couche sol (repaintRunwayNumbers)
    const
      // le contexte brut : le contexte thématique de la Carte remplacerait le noir pur par l'encre du design et foncerait un blanc trop proche du fond (render.js themed) ; SAUF au tour MUET de la passe de
      // collision (aero_symbols.js pass : un contexte muet, dont les écritures ne vont nulle part) : en prendre le canevas le ferait écrire pour de bon, et chaque numéro serait écrit DEUX fois, au premier tour
      // à sa place d'essai (sous le voile du mode « choisir » : un pavé grisé) et au second à sa place retenue (SOG-0626)
      raw = Object.prototype.hasOwnProperty.call(ctx, 'measureText') ? ctx : ctx.canvas?.getContext?.('2d') || ctx;
    numSign(raw, w.name, nx, ny, bw);
    sign && sign({
      name: w.name,
      fs: 11,
      bg: '#000000',
      fg: '#ffffff'
    });
  }
  ctx.restore();
}

// ---------------------------------------------------------------- points de procédure (sortis de procs.js, le 16 déc. 2026 : le rond et le nom)
/** Une chose à écrire près de q (ou de l'une des places qs, dans l'ordre : un nom qui glisse le long de sa trace), dans un
 *  rectangle de la taille w × h : le premier des quatre coins qui ne recouvre rien de déjà placé, sinon null ; force : posé au
 *  premier coin de la première place quoi qu'il arrive. within : le rectangle { x0, y0, x1, y1 } dans lequel la boîte tient tout entière (un nom ne passe pas le bord de la carte : SOG-0569) ; une
 *  place dont la boîte en sort n'est pas proposée. */
export function place(pl, q, w, h, force, key = '', within = null, rank = 'procedure', gap = 0) {
  const qs = Array.isArray(q) ? q : [q];
  w += 2 *
    gap; // SOG-0760 : un écart visible autour d'un nom (gap, px écran) ; la boîte rendue est celle qui le contient, innerOf donne celle du texte
  h += 2 * gap;
  return MapsRender.kit.ask(pl, {
    layer: 'screenLabels',
    rank,
    key,
    anchor: qs[0],
    force: force ? 'paint' : false,
    boxes: qs.flatMap(p => [
      [7, -h - 3],
      [7, 4],
      [-w - 7, -h - 3],
      [-w - 7, 4]
    ].map(([dx, dy]) => ({
      x0: p.x + dx,
      y0: p.y + dy,
      x1: p.x + dx + w,
      y1: p.y + dy + h
    })).filter(b => !within || b.x0 >= within.x0 && b.y0 >= within.y0 && b.x1 <= within.x1 && b.y1 <= within.y1))
  });
}
export const LINE_H = 16;
/** Les places d'une étiquette de w × h autour du point q, dans l'ordre où elles sont essayées — le mécanisme commun de collision de la Carte (les étiquettes
 *  « VAC, à vérifier » de vfr.js vfrTags, qui les demandent avec force 'paint' : « un avertissement n'est jamais tu ») : les quatre coins (10 px de côté, 8 px
 *  au-dessus ou au-dessous), à droite puis à gauche au niveau du point (12 px), puis de plus en plus loin au-dessus et au-dessous (pas de 14 px, quatre fois).
 *  SOG-0954 (l'ergonome, 18 déc. 2026) : les noms des points d'une procédure sous une planche à caler les prennent aussi — un seul placeur, pas un second. */
export function tagBoxes(q, w, h) {
  const box = (x0, y0) => ({
    x0,
    y0,
    x1: x0 + w,
    y1: y0 + h,
    cx: x0 + w / 2,
    cy: y0 + h / 2
  });
  return [box(q.x + 10, q.y + 8), box(q.x - 10 - w, q.y + 8), box(q.x + 10, q.y - 8 - h), box(q.x - 10 - w, q.y - 8 - h), box(q.x + 12, q
      .y - h / 2),
    box(q.x - 12 - w, q.y - h / 2), ...[1, 2, 3, 4].flatMap(k => [box(q.x - w / 2, q.y + 8 + 14 * k), box(q.x - w / 2, q.y - 8 - h - 14 *
      k)])
  ];
}
/** Les places de tagBoxes qui tiennent dans le cadre `within` ; aucune dedans (un point au bord de la planche) : toutes — un nom déplacé, jamais retiré (SOG-0954). */
const tagsWithin = (boxes, within) => {
  const inside = within ? boxes.filter(b => b.x0 >= within.x0 && b.y0 >= within.y0 && b.x1 <= within.x1 && b.y1 <= within.y1) : boxes;
  return inside.length ? inside : boxes;
};
/** Écart visible (px écran) laissé autour du nom d'une procédure ou de son point : jamais collé à un autre nom (SOG-0760). */
export const NAME_GAP_PX = 4;
/** La boîte du texte dans la boîte de place() rendue : l'écart en moins de chaque côté. */
export const innerOf = (r, gap) => ({
  ...r,
  x0: r.x0 + gap,
  y0: r.y0 + gap,
  x1: r.x1 - gap,
  y1: r.y1 - gap
});
/** La police d'un morceau de libellé : gras (b) ou non, petit (s : le rôle publié d'un point, « IAF ») ou non. */
const partFont = c => `${c.b ? 700 : 600} ${c.s ? 9 : 11}px Arial,sans-serif`;
/** Largeur d'une ligne de morceaux (la police de chaque morceau posée). */
export const linesWidth = (ctx, line) => line.parts.reduce((w, c) => {
  ctx.font = partFont(c);
  return w + ctx.measureText(c.t).width;
}, 0);

/** Écrit des lignes de morceaux dans le rectangle r (la cartouche du noyau, sans cadre : un liseré halo autour du texte), soulignées ou surlignées
 *  (SPEC § 5) : col la teinte, muted celle d'un morceau m (l'état d'une procédure). Le peintre des noms des procédures et de leurs points. */
export function paintLines(ctx, lines, r, {
  col,
  muted = null,
  halo
}) {
  MapsRender.cartouche(ctx, r, {
    lineH: LINE_H,
    halo,
    rows: lines.map(line => ({
      runs: line.parts.map(c => ({
        t: c.t,
        color: c.m ? muted || col : col,
        font: partFont(c),
        u: c.u,
        o: c.o,
        deco: col
      }))
    }))
  });
}
/** Rayon et trait (px) du rond cerclé d'un point de procédure. */
export const FIX_R = 3.2,
  FIX_W = 1.8;
/** Le rond cerclé d'un point de procédure en q (px écran) : le fond bg dedans, la teinte col autour. */
export function paintFix(ctx, q, {
  bg,
  col
}) {
  ctx.beginPath();
  ctx.arc(q.x, q.y, FIX_R, 0, Math.PI * 2);
  ctx.fillStyle = bg;
  ctx.fill();
  ctx.lineWidth = FIX_W;
  ctx.strokeStyle = col;
  ctx.stroke();
}
/** Le sigle d'un rôle tel que publié (IAF, IF, FAF, FAP, MAPt, MATF, MAHF) : lettres seules, jamais traduit. */
const ROLE = /^[A-Za-z]{2,5}$/;
/** Le rôle d'un point, LU dans sa fiche (la clé `role` servie par la base : un sigle, ou plusieurs dans l'ordre de l'approche, « IAF/IF »), jamais
 *  déduit (l'ergonome, 16 déc. 2026 : ni « premier point = IAF », ni un code de jambe) ; '' sans rôle publié. */
export function roleText(p) {
  const v = Array.isArray(p?.role) ? p.role : typeof p?.role === 'string' ? p.role.split('/') : [];
  const out = v.map(x => String(x ?? '').trim()).filter(x => ROLE.test(x));
  return out.length === v.length ? out.join('/') : '';
}
/** Les morceaux du nom d'un point de procédure : son identifiant en gras, puis « · IAF », plus petit, quand la base garde son rôle (roleText). */
export function fixParts(p) {
  const role = roleText(p);
  return [{
    t: String(p?.id ?? ''),
    b: true
  }, ...(role ? [{
    t: ` · ${role}`,
    b: true,
    s: true
  }] : [])];
}

// ---------------------------------------------------------------- procédures (le trait sorti de choose.js, le 16 déc. 2026)
/** Le trait d'une procédure, en points écran : le halo du fond bg (halo px), puis le trait (teinte col, alpha, épaisseur width, tireté dash). Le peintre du
 *  volet « choisir sur la carte », de la procédure consultée (consult.js : le même trait qu'une candidate cochée) et de l'aide de calage. */
export function strokeTrace(c, pts, {
  bg,
  halo = 0,
  alpha = 1,
  col,
  width,
  dash = false
}) {
  const path = () => {
    c.beginPath();
    pts.forEach((p, i) => i ? c.lineTo(p.x, p.y) : c.moveTo(p.x, p.y));
    c.stroke();
  };
  c.setLineDash(dash ? [7, 5] : []);
  if (halo) {
    c.globalAlpha = .8;
    c.strokeStyle = bg;
    c.lineWidth = halo;
    path();
  }
  c.globalAlpha = alpha;
  c.strokeStyle = col;
  c.lineWidth = width;
  path();
}
/** Le tracé d'une procédure du terrain hors du vol, découpé comme la Carte le trace quand on la consulte (consult.js, choose.js : pointsOf de
 *  frame/lib/pane_model.js) : { parts: [[{ lat, lon }, …]] } — ses points placés dans l'ordre, l'approche interrompue à part ; un point sans position
 *  (jambe VA, CA, VM, FM) est sauté, le trait passe au point suivant. legs : ses points (rec.points par défaut). */
export function procTraces(rec, legs = rec?.points) {
  const pts = pointsOf({
    points: legs || []
  }).map(p => ({
    lat: p.lat,
    lon: p.lon
  }));
  return {
    parts: pts.length ? [pts] : [],
    points: fixesOf(legs)
  };
}
/** TOUS les points placés d'une procédure, dessinés comme ceux du vol sur la Carte (procs.js : le rond cerclé, son nom) — l'utilisateur, 16 déc. 2026 :
 *  « même si le nom exact (faf/if/iaf) n'est pas écrit, le point le doit. impossible de caler sinon. » : les points ajoutés d'une table publiée
 *  (synthetic 'faf', 'if', 'threshold'), le seuil, ceux de l'approche interrompue (missed: true), ceux d'une jambe sans point nommé quand ils ont une
 *  position (id '' : le rond sans nom) ; seul un point d'arc (jambe RF, arc: true) n'en est pas un. { id, lat, lon, missed?, role? } — role seulement
 *  quand la fiche le porte (lu, jamais déduit : roleText). */
function fixesOf(legs) {
  return (legs || []).filter(p => p && p.arc !== true && num(p.lat) && num(p.lon)).map(p => ({
    id: String(p.id ?? ''),
    lat: +p.lat,
    lon: +p.lon,
    ...(p.phase === 'missed' ? {
      missed: true
    } : {}),
    ...(p.role != null && roleText(p) ? {
      role: roleText(p)
    } : {})
  }));
}

// ---------------------------------------------------------------- l'aide de calage
/** Les scripts classiques que paintAids demande, dans l'ordre de chargement : [chemin depuis la racine, globale qu'il pose]. */
export const PAINT_SCRIPTS = Object.freeze([
  ['/frame/lib/vlimit.js', 'SogVlimit'],
  ['/modules/maps/lib/aero_symbols.js', 'SiaAero'],
  ['/modules/maps/render.js', 'MapsRender'],
  ['/modules/maps/render_airspace.js', 'MapsRender.parts.airspace'],
  ['/modules/maps/render_route.js', 'MapsRender.parts.route']
].map(x => Object.freeze(x)));
/** Les peintres sont-ils là ? { ok, missing: [globales absentes, dans l'ordre de PAINT_SCRIPTS] } ; scope : la fenêtre lue (window par défaut). */
export function aidsReady(scope = window) {
  const missing = PAINT_SCRIPTS.map(([, g]) => g).filter(g => !g.split('.').reduce((o, k) => o?.[k], scope));
  return {
    ok: !missing.length,
    missing
  };
}
/** Les quatre couches de l'aide, dans l'ordre de la légende, et leur état de départ (l'ergonome, 16 déc. 2026 : les routes éteintes). Les pistes du
 *  terrain n'en sont pas : dessinées d'office, l'axe et les seuils sont le premier contrôle d'un calage. */
export const AID_LAYERS = Object.freeze([
  ['aids', true],
  ['procedures', true],
  ['airspaces', true],
  ['airways', false],
  ['ground', true]
].map(x => Object.freeze(x)));
/** Les calques proposés sous une carte, par son genre (l'ergonome, 16 déc. 2026) : sous une carte de sol (GMC, ADC, APDC), le sol seul (les pistes, d'office) ;
 *  sous une SID, une STAR ou une carte d'approche (APP, IAC), les quatre des procédures. Un genre absent : les quatre. */
const PROC_LAYERS = Object.freeze(['aids', 'procedures', 'airspaces', 'airways']),
  GROUND_ONLY = Object.freeze(['ground']);
export const AID_LAYERS_BY_KIND = Object.freeze({
  GMC: GROUND_ONLY,
  ADC: GROUND_ONLY,
  APDC: GROUND_ONLY,
  SID: PROC_LAYERS,
  STAR: PROC_LAYERS,
  APP: PROC_LAYERS,
  IAC: PROC_LAYERS
});
/** Les calques d'une carte du genre `kind` : [[clé, allumé au départ]], dans l'ordre de AID_LAYERS. */
export const aidLayersFor = kind => {
  const keep = AID_LAYERS_BY_KIND[String(kind || '').toUpperCase()] || PROC_LAYERS;
  return AID_LAYERS.filter(([k]) => keep.includes(k)).map(l => [...l]);
};
/** Les mots du calque « sol », ceux que la Carte emploie là où elle dessine le sol : son nom (TX.gBtn, le bouton « Sol » de la fiche d'un terrain, quatre
 *  langues [fr, en, de, es]) et l'attribution d'OpenStreetMap (ground_paint.js ATTRIBUTION, écrite au coin de la carte tant que le sol est dessiné). */
export const GROUND_WORDS = Object.freeze({
  name: Object.freeze([...TX.gBtn]),
  attribution: ATTRIBUTION
});
/** Le profil de la Carte pour l'aide : le profil IFR de la route (render.js routeProfile), ses seuils de zoom (ZOOM_IFR), les couches de l'aide seules. */
function aidProfile(R, on) {
  const B = R.routeProfile(0);
  return {
    ...B,
    zones: on.airspaces ? B.zones : [],
    elements: {
      ...B.elements,
      zoom: ZOOM_IFR,
      aerodromes: false,
      mora: false,
      graticule: false,
      agglos: false,
      obstacles: false,
      vrpPoints: false,
      navaids: !!on.aids,
      rnavPoints: !!on.aids,
      airwaysLow: !!on.airways,
      airwaysHigh: !!on.airways,
      zoneFloor: '',
      zoneCeil: ''
    }
  };
}
/** L'emprise { w, s, e, n } des fiches données (la vue de l'appelant, sinon ses points). */
function boxOf(o) {
  if (o.bbox) return Array.isArray(o.bbox) ? {
    w: o.bbox[0],
    s: o.bbox[1],
    e: o.bbox[2],
    n: o.bbox[3]
  } : o.bbox;
  const pts = [...(o.navaids || []), ...(o.points || []), ...(o.procedures || []).flatMap(p => (p.parts || []).flat()), ...(o.runways ||
    [])]
    .filter(p => num(p?.lat) && num(p?.lon));
  if (!pts.length) return null;
  const lats = pts.map(p => +p.lat),
    lons = pts.map(p => +p.lon);
  return {
    w: Math.min(...lons),
    s: Math.min(...lats),
    e: Math.max(...lons),
    n: Math.max(...lats)
  };
}
/** Peindre l'aide de calage avec les peintres de la Carte. opts : { W, H, bbox ({ w, s, e, n } ou [o, s, e, n] : la vue ; sans elle, celle des fiches),
 *  navaids, points (fiches d'aerodb : aides radio, points nommés), airspaces, airways, runways (les fiches de pistes du terrain : [{ id, lat, lon, … }]),
 *  magVar (la déclinaison du terrain, pour l'axe d'une piste sans relèvement vrai), procedures: [{ parts, points, n, dash }] (procTraces ; n : le numéro de sa teinte ; points : ses points, le rond et le nom),
 *  layers: { aids, procedures, airspaces, airways } (absent : l'état de départ, AID_LAYERS), dark, scale, magVarAt, names ('always' : sous la planche, le nom
 *  d'un point se déplace et ne se retire jamais, SOG-0954 ; absent : la règle de la Carte) }. Rend { navs, points, airspaces, airways,
 *  procedures, runways, fixes (ronds des points de procédure : tous, un point sans nom compris), fixNames (noms posés : un nom sans place libre n'est pas écrit) } (ce qui a été posé), ou null quand un script de PAINT_SCRIPTS manque (aidsReady). */
export function paintAids(ctx, toC, opts = {}) {
  if (!aidsReady().ok) return null; // une partie des peintres manque : aidsReady() dit laquelle
  const R = window.MapsRender;
  const on = {
      ...Object.fromEntries(AID_LAYERS),
      ...(opts.layers || {})
    },
    bbox = boxOf(opts),
    W = +opts.W || ctx.canvas?.width || 0,
    H = +opts.H || ctx.canvas?.height || 0;
  if (!bbox || !(W > 0) || !(H > 0)) return null;
  // le sol du terrain (ce que rend aerodb.ground(icao) : une entrée non fiable, nettoyée par le même sanitize que la Carte), à SES seuils de zoom (ground_paint.js)
  const gnd = on.ground && opts.ground ? groundOf(opts.ground) : null,
    zoom = num(opts.zoom) ? +opts.zoom : R.zoomOf(toC((bbox.s + bbox.n) / 2, (bbox.w + bbox.e) / 2 + 1).x - toC((bbox.s + bbox.n) / 2, (bbox
      .w +
      bbox.e) / 2).x),
    gShown = gnd ? groundShown(gnd.items.map(it => ({
      ...it,
      icao: 'AID'
    })), toC, zoom, W, H) : [];
  let gPut = null;
  const T = {
      ...R.tokens(),
      ...(opts.dark === undefined ? {} : {
        dark: !!opts.dark
      })
    },
    P = R.palette(T.dark),
    profile = aidProfile(R, on),
    rw = opts.runways || [],
    arrows = rw.map(r => arrowOf(toC, r, rw, num(opts.magVar) ? +opts.magVar : null, T.fg)).filter(Boolean),
    procs = on.procedures ? (opts.procedures || []).filter(p => p?.parts?.length) : [],
    hueOf = p => P.procHues[((+p.n || 1) - 1) % P.procHues.length],
    // les points des procédures à l'écran (le rond et le nom, comme la Carte : procs.js)
    fixes = procs.flatMap(p => (p.points || []).filter(f => num(f?.lat) && num(f?.lon)).map(f => ({
      ...toC(+f.lat, +f.lon),
      f,
      col: f.missed ? T.muted || hueOf(p) : hueOf(p) // l'approche interrompue en gris, comme sur la Carte
    }))),
    names = [];
  const hits = R.draw(ctx, {
    toC,
    W,
    H,
    scale: +opts.scale || 1,
    bbox,
    profile,
    theme: T,
    data: {
      airspaces: on.airspaces ? R.selectAirspaces(opts.airspaces || [], profile, []) : [],
      airways: on.airways ? opts.airways || [] : [],
      navaids: on.aids ? opts.navaids || [] : [],
      points: on.aids ? opts.points || [] : []
    },
    route: [],
    magVarAt: opts.magVarAt || null,
    runwayZoom: 0,
    runways: arrows.length ? (c, pl) => paintRunways(c, arrows, pl, {
      bg: T.bg
    }) : null,
    runwayLabels: arrows.length ? (c, pl) => reserveRunways(c, arrows, pl) : null,
    // les noms des points des procédures, demandés au placeur comme ceux de la Carte (rang procTag, un écart visible autour) ; rejoué par chaque tour de
    // la passe : la liste repart vide
    reserve: fixes.length ? pl => {
      names.length = 0;
      const within = {
        x0: 0,
        y0: 0,
        x1: W,
        y1: H
      };
      for (const q of fixes) {
        if (!q.f.id) continue;
        const lines = [{
            parts: fixParts(q.f)
          }],
          w = linesWidth(ctx, lines[0]) + 2,
          // SOG-0954 (l'ergonome, 18 déc. 2026) : sous la planche (opts.names 'always', l'aide de calage seule), un point dessiné a son nom — il prend les places du
          // mécanisme commun (tagBoxes, celles de vfr.js vfrTags) et, aucune libre, il est peint quand même à la première (force 'paint') : on déplace le nom, on ne
          // le retire pas. Ailleurs (la Carte en vol), la règle de la Carte : les quatre coins, sinon le nom se tait
          r = opts.names === 'always' ? MapsRender.kit.ask(pl, {
            layer: 'screenLabels',
            rank: 'procTag',
            key: '',
            anchor: q,
            force: 'paint',
            boxes: tagsWithin(tagBoxes(q, w + 2 * NAME_GAP_PX, LINE_H + 2 * NAME_GAP_PX), within)
          }) : place(pl, q, w, LINE_H, false, '', within, 'procTag', NAME_GAP_PX);
        if (r) names.push({
          r: innerOf(r, NAME_GAP_PX),
          lines,
          col: q.col
        });
      }
    } : null,
    // les noms, peints en dernier : jamais couverts
    top: fixes.length ? c => {
      c.save();
      for (const n of names) paintLines(c, n.lines, n.r, {
        col: n.col,
        halo: T.bg
      });
      c.restore();
    } : null,
    // les procédures du terrain au niveau de la route, du trait de la procédure consultée (consult.js) : la teinte de son numéro
    overRoute: procs.length || gShown.length ? (c, pl) => {
      // le sol sous les procédures, comme sur la Carte (draw.js) : le peintre de la couche sol (ground_paint.js paintGround), les pistes du terrain pour ses bandes
      if (gShown.length) gPut = paintGround(c, pl, {
        shown: gShown,
        toC,
        zReal: zoom,
        W,
        H,
        dark: !!T.dark,
        accent: T.accent,
        runwaysOf: () => rw
      });
      c.save();
      c.lineJoin = 'round';
      c.lineCap = 'round';
      for (const p of procs) {
        const col = hueOf(p);
        for (const part of p.parts)
          if (part.length > 1) strokeTrace(c, part.map(q => toC(+q.lat, +q.lon)), {
            bg: T.bg,
            halo: 6,
            col,
            width: 3.5,
            dash: !!p.dash
          });
      }
      c.setLineDash([]);
      c.globalAlpha = 1;
      for (const q of fixes) paintFix(c, q, {
        bg: T.bg,
        col: q.col
      });
      c.restore();
    } : null
  });
  return {
    navs: (hits?.navaids || []).length,
    points: on.aids ? (opts.points || []).length : 0,
    airspaces: hits?.light?.airspaces?.length || 0,
    airways: hits?.light?.airways?.length || 0,
    procedures: procs.length,
    runways: arrows.length,
    fixes: fixes.length,
    fixNames: names.length,
    ground: gShown.length, // les éléments du sol montrés (voies, aires, postes, attentes) ; 0 sous le zoom des voies (Z_LINE)
    groundNames: gPut ? [...gPut.drawn.values()].filter(Boolean).length : 0
  };
}
