// V3 maps — les SIGMET dans les deux coupes de la Carte (maquette modules/fuel/maquette/sigmet_coupe.html, validée le 23 déc. 2026) :
// une bande par SIGMET de sa base à son sommet sur la distance où la route est dans sa zone ; dans la coupe du vol hachurée (traversé au
// niveau et à l'heure) ou pointillée (proche), la trajectoire épaissie en rouge dedans ; dans la coupe météo, toute zone valable à
// l'instant de la coupe. Les données et les mots sont ceux de Carburant (../fuel/sigmet_route.js : bandsOf, levelsOf, phraseOf, validOf, onSayOf,
// touchesUs, TX ; ../fuel/wx_hours.js : sigmetWindow, SIGMET_HORIZON_H), jamais recopiés.
// LA LECTURE (l'ergonome, 27 déc. 2026) : quand la Carte construit une coupe, elle lit ce que le cadre a GARDÉ (ctx.weather.sigmet en
// cacheOnly : aucune requête), seulement si le vol est dans l'horizon (sigmetWindow 'ok') ; le flux américain n'est nommé que si le vol
// touche les États-Unis (touchesUs, sur ses terrains). Rien de gardé (at 0) ou une famille manquante : aucune bande, la phrase « pas
// encore lus » ; hors de l'horizon : aucune bande, la phrase « trop tôt » ou « heure passée ». Ces phrases vont dans les notes de la
// feuille, avec celles du profil (screen.js status).
// LES DEUX COUPES DISENT LA MÊME CHOSE (l'ergonome, 28 déc. 2026) : leurs bandes sont celles du vol (traversé : hachurée, bord rouge ;
// proche : pointillée, teinte légère), la coupe météo ne garde que celles valables à son instant ; un seul dessin (drawBands, deux
// plumes : canvas et SVG) et une seule bulle (sigTip : le verdict de la carte de Carburant, onSayOf ou la raison du « proche »).
// API : readSigmets() → vrai quand l'état a changé ; sigNote() → { state, text } | null ; sigReach() (l'échelle de la coupe monte
// jusqu'aux bandes proches) ; paintSigmets(ctx, g, pl, yOf) (coupe du vol, canvas) ; sigmetsAt(s, atS) → lignes de lecture au curseur ;
// sigTip(s, atS, also) → la bulle ; wxSigmetSvg(geo, atS) (coupe météo, un groupe SVG).
// EN VUE DE PLAN (l'ergonome, 29 déc. 2026) : la carte ne dessine que ce que classify juge, 'on' et 'near', avec les signes des coupes
// (traversé : hachuré, bord plein ; proche : pointillé, teinte légère) et UNE hachure, plus légère, pour tous les SIGMET de la carte ; aucun
// libellé sur les zones, aucune légende ; sous la passe du noyau (la place des pélicandromes). Un toucher dans une zone ouvre ce que la carte
// montre d'ordinaire (la liste des espaces du point, sinon la bulle), le SIGMET en première entrée, avec les mots de la bulle des coupes.
// API : drawSigmetPlan(ctx, toC) → les SIGMET dessinés ; ringPx(anneau, toC) → ses sommets en pixels, d'un seul tenant (antiméridien) ; sigsAtLL(lat, lon) → [{ s, cls, head, sub, say }] des SIGMET dessinés au point.

import {
  bandsOf,
  classify,
  levelsOf,
  onSayOf,
  phraseOf,
  validOf,
  touchesUs,
  TX as SIG_TX
} from '../fuel/sigmet_route.js';
import {
  sigmetWindow,
  SIGMET_HORIZON_H
} from '../fuel/wx_hours.js';
import {
  legTimes,
  refTime
} from '../../frame/lib/flight_time.js';
import {
  contains as sigContains
} from '../../frame/lib/sigmet.js';
import {
  fmtZ
} from '../../frame/lib/time.js';
import {
  S,
  tt,
  esc,
  FT_NM,
  flownPts,
  onMission,
  outLon,
  nmTxt
} from './state.js';
import {
  hoverHtml
} from './tips.js';
import {
  UPPER_BAND_FT
} from '../../frame/lib/current_flight.js'; // la coupe du FL195, une seule valeur (K3339)

/** L'encre des SIGMET (celle de la maquette). */
const INK = '#b3261e';
/** Au plus tant de points de la coupe passés à bandsOf : les échantillons de la coupe, un sur k (une route longue en a des milliers). */
const MAX_PTS = 240;

/** L'horloge du vol : { depS (décollage, s), arrS, at(nm) → s } ; un vol sans date part maintenant (la règle de Carburant) ; sans
 *  devis, aucune heure de passage : at null, arrS NaN. */
function clockOf() {
  const f = S.route.flight,
    t0 = (refTime(f) ?? Date.now()) / 1000,
    T = f ? legTimes(f, {
      path: flownPts()
    }) : null;
  if (!T) return {
    depS: t0,
    arrS: NaN,
    at: null
  };
  const depS = t0 + T.taxi * 60,
    k = T.D / (S.prof.total / FT_NM || 1); // la distance de la coupe ramenée à celle de l'horaire
  return {
    depS,
    arrS: depS + T.total * 60,
    at: nm => {
      const d = nm * k;
      let i = 1;
      while (i < T.cum.length - 1 && d > T.cum[i]) i++;
      const a = T.cum[i - 1],
        b = T.cum[i],
        f2 = b > a ? Math.max(0, Math.min(1, (d - a) / (b - a))) : 0;
      return depS + (T.min[i - 1] + (T.min[i] - T.min[i - 1]) * f2) * 60;
    }
  };
}

/** Les points de la coupe pour bandsOf : position (longitude enroulée), altitude prévue, heure de passage (secondes absolues). */
function pointsOf(clock) {
  const P = S.prof,
    q = P.samples,
    step = Math.max(1, Math.ceil(q.length / MAX_PTS)),
    out = [];
  for (let i = 0; i < q.length; i += step) out.push(i);
  if (out.at(-1) !== q.length - 1) out.push(q.length - 1);
  return out.map(i => ({
    lat: q[i].lat,
    lon: outLon(q[i].lon),
    altFt: P.plan?.alt?.[i] ?? null,
    when: clock.at ? clock.at(q[i].s / FT_NM) : clock.depS
  }));
}

/** Lit les SIGMET gardés pour la coupe construite (voir l'en-tête) ; S.sig = { state ('ok' | 'early' | 'past' | 'unread'), items,
 *  clock } ou null (pas de couche SIGMET, une carte de mission, pas de coupe). Vrai quand l'état a changé. */
export async function readSigmets() {
  const me = S,
    W = S?.ctx.weather,
    was = S?.sig || null;
  if (!S?.prof || onMission() || typeof W?.sigmet !== 'function') {
    S && (S.sig = null);
    return !!was;
  }
  const clock = clockOf(),
    win = sigmetWindow(clock.depS, clock.arrS, Date.now() / 1000);
  if (win !== 'ok') {
    S.sig = {
      state: win,
      clock
    };
    return true;
  }
  const r = S.route.flight?.route || {},
    us = touchesUs([r.dep, r.arr, r.altn], null);
  let got = null;
  try {
    got = await W.sigmet({
      cacheOnly: true,
      ...(us ? {
        families: ['isigmet', 'airsigmet']
      } : {})
    });
  } catch {
    got = null; // la réserve illisible : rien de gardé
  }
  if (S !== me) return false;
  // rien de gardé (at 0) ou une famille manquante : jamais « aucun SIGMET », aucune bande, la phrase « pas encore lus »
  S.sig = +got?.at > 0 && !(Array.isArray(got.missing) && got.missing.length) ? {
    state: 'ok',
    items: Array.isArray(got.items) ? got.items : [],
    clock
  } : {
    state: 'unread',
    clock
  };
  S.sigCache = null;
  return true;
}

/** Ce qui fait les heures de passage d'un vol (sa date, son devis) : une route inchangée dont ces heures changent relit les SIGMET gardés. */
export const clockKey = f => JSON.stringify([f?.planned_at, f?.started?.at, f?.quote?.minutes, f?.quote?.taxiMin, f?.quote?.holdMin, f
  ?.quote?.legs
]);

/** La phrase d'état des SIGMET sous les coupes (encre ordinaire, une ligne) : hors de l'horizon, ou rien de lu ; null sinon. */
export function sigNote() {
  const st = S?.sig?.state;
  if (st === 'early') return {
    state: st,
    text: tt(SIG_TX.early, {
      h: SIGMET_HORIZON_H
    })
  };
  if (st === 'past') return {
    state: st,
    text: tt(SIG_TX.past)
  };
  if (st === 'unread') return {
    state: st,
    text: tt(SIG_TX.unread)
  };
  return null;
}

/** Les bandes d'une coupe, celles du vol (bandsOf sans atS : cls 'on' ou 'near' ; le proche porte sa raison, reason) ; la coupe météo (atS, s)
 *  n'en garde que les SIGMET valables à son instant (bandsOf avec atS, le seul filtre de l'heure). Gardées tant que la lecture, la coupe
 *  et l'instant sont les mêmes. Sans lecture (ou hors de l'horizon), ou sans heure de passage (pas de devis) : []. */
function bands(atS = null) {
  const sig = S?.sig;
  if (sig?.state !== 'ok' || !S.prof || !sig.clock.at) return [];
  const c = S.sigCache ||= {};
  if (c.prof !== S.prof || c.sig !== sig) {
    for (const k of Object.keys(c)) delete c[k];
    const pts = pointsOf(sig.clock);
    Object.assign(c, {
      prof: S.prof,
      sig,
      pts,
      flight: bandsOf(sig.items,
        pts) // une bande proche porte sa raison (reason : above, below, before, after), le jugement de Carburant
    });
  }
  if (atS == null) return c.flight;
  const key = `wx:${atS}`;
  if (!c[key]) {
    const valid = new Set(bandsOf(sig.items, c.pts, {
      atS
    }).map(b => b.s));
    c[key] = c.flight.filter(b => valid.has(b.s));
  }
  return c[key];
}

/** Ce que les bandes disent pour les essais : « cls:de-à » (NM au dixième), séparés par « | ». */
const bandsText = list => list.map(b => `${b.cls}:${b.fromNm.toFixed(1)}-${b.toNm.toFixed(1)}`).join('|');

/** L'échelle de la coupe du vol monte jusqu'aux bandes : 1 500 ft au-dessus de la base d'une bande, jusqu'à FL195, comme les espaces
 *  (vertical_profile.js zoneMax) ; une bande proche au-dessus du vol est ainsi visible. 0 sans bande. */
export function sigReach() {
  return Math.max(0, ...bands().map(b => b.baseFt ?? 0).filter(v => v <= UPPER_BAND_FT).map(v => v + 1500));
}

/** Le libellé d'une bande : l'aléa (phraseOf), et « niveaux non donnés » pour un SIGMET sans base ni sommet. */
const labelOf = b => [phraseOf(tt, b.s), b.baseFt == null && b.topFt == null ? tt(SIG_TX.noLevels) : ''].filter(Boolean).join(' · ');

/** Le dessin d'une bande, le même dans les deux coupes : traversée, teinte et hachures (un trait de 3 px tous les 6 px, à 45°) ; proche,
 *  une teinte plus légère et un bord pointillé ; le bord rouge toujours. */
const LOOK = {
  on: {
    tint: .10,
    hatch: true,
    dash: null
  },
  near: {
    tint: .05,
    hatch: false,
    dash: [4, 3]
  }
};

/** LE dessin des bandes (les deux coupes) : box { x0, y0, x1, y1 } le cadre, xOf(nm) et yOf(ft) ses échelles ; une bande toute au-dessus
 *  ou au-dessous du cadre n'est pas dessinée (jamais un trait au bord). La plume (canvasPen, svgPen) pose le rectangle, le libellé s'il
 *  tient, puis la trajectoire épaissie en rouge dans les bandes traversées (distance et niveaux). */
function drawBands(pen, list, box, xOf, yOf) {
  for (const b of list) {
    const xa = Math.max(box.x0 - 2, xOf(b.fromNm)),
      xb = Math.min(box.x1 + 2, xOf(b.toNm)),
      ya = b.topFt == null ? box.y0 - 2 : yOf(b.topFt),
      yb = b.baseFt == null ? box.y1 + 2 : yOf(b.baseFt);
    if (xb <= xa || yb <= ya || yb <= box.y0 + 1 || ya >= box.y1 - 1) continue;
    const r = {
      xa,
      xb,
      ya,
      yb
    };
    pen.rect(r, LOOK[b.cls], b);
    const text = labelOf(b),
      room = Math.min(xb, box.x1) - Math.max(xa, box.x0);
    if (pen.width(text) + 6 <= room) pen.label(text, Math.max(xa, box.x0) + 3, Math.max(ya, box.y0) + 2, b);
  }
  const P = S.prof,
    alt = P.plan?.alt;
  if (!alt) return;
  for (const b of list.filter(x => x.cls === 'on')) {
    let run = [];
    const runs = [run];
    for (let i = 0; i < P.samples.length; i++) {
      const nm = P.samples[i].s / FT_NM,
        a = alt[i],
        level = a != null && (b.baseFt == null || a >= b.baseFt) && (b.topFt == null || a <= b.topFt);
      if (level && nm >= b.fromNm && nm <= b.toNm) run.push([xOf(nm), yOf(a)]);
      else if (run.length) runs.push(run = []);
    }
    for (const r of runs)
      if (r.length > 1) pen.line(r);
  }
}

/** La plume du canvas (coupe du vol) : coupée au cadre ; le libellé passe par le placeur de la coupe (jamais sur un autre). */
function canvasPen(ctx, pl) {
  ctx.font = '700 10px Arial,sans-serif';
  return {
    rect({
      xa,
      xb,
      ya,
      yb
    }, look) {
      ctx.save();
      ctx.beginPath();
      ctx.rect(xa, ya, xb - xa, yb - ya);
      ctx.save();
      ctx.clip();
      ctx.fillStyle = `rgba(179,38,30,${look.tint})`;
      ctx.fillRect(xa, ya, xb - xa, yb - ya);
      if (look.hatch) {
        ctx.strokeStyle = 'rgba(179,38,30,.30)';
        ctx.lineWidth = 3;
        ctx.beginPath();
        for (let x = xa - (yb - ya); x < xb; x += 6 * Math.SQRT2) {
          ctx.moveTo(x, yb);
          ctx.lineTo(x + (yb - ya), ya);
        }
        ctx.stroke();
      }
      ctx.restore();
      ctx.setLineDash(look.dash || []);
      ctx.strokeStyle = INK;
      ctx.lineWidth = 1.2;
      ctx.strokeRect(xa, ya, xb - xa, yb - ya);
      ctx.restore();
    },
    width: text => ctx.measureText(text).width,
    label(text, x, y, b) {
      const w = ctx.measureText(text).width;
      MapsRender.kit.ask(pl, {
        layer: 'profile',
        rank: 'zone',
        key: `sig:${b.s.id}:${b.fromNm.toFixed(1)}`,
        boxes: [{
          x0: x,
          y0: y,
          x1: x + w,
          y1: y + 12
        }],
        paint: r => {
          ctx.font = '700 10px Arial,sans-serif';
          ctx.fillStyle = INK;
          ctx.textAlign = 'left';
          ctx.textBaseline = 'top';
          ctx.fillText(text, r.x0, r.y0);
        }
      });
    },
    line(pts) {
      ctx.save();
      ctx.strokeStyle = INK;
      ctx.lineWidth = 4;
      ctx.setLineDash([]);
      ctx.lineJoin = 'round';
      ctx.beginPath();
      pts.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
      ctx.stroke();
      ctx.restore();
    }
  };
}

/** Une bande en SVG (la coupe météo, la colonne d'un SIGMET dans la pile des niveaux de la feuille, lv.js) : le rectangle r { xa, xb, ya, yb }
 *  au dessin de sa classe (LOOK), la hachure par le motif hatchId (hatchDefs) ; title, le nom que dit le survol. */
export function bandSvg({
  xa,
  xb,
  ya,
  yb
}, cls, hatchId, title = '') {
  const n1 = v => Math.round(v * 10) / 10,
    look = LOOK[cls],
    at = `x="${n1(xa)}" y="${n1(ya)}" width="${n1(xb - xa)}" height="${n1(yb - ya)}"`;
  return `<g data-sigcls="${cls}">${title ? `<title>${esc(title)}</title>` : ''}<rect ${at} fill="${INK}" fill-opacity="${look.tint}"/>` +
    (look.hatch ? `<rect ${at} fill="url(#${hatchId})"/>` : '') +
    `<rect ${at} fill="none" stroke="${INK}" stroke-width="1.2"${look.dash ? ` stroke-dasharray="${look.dash.join(' ')}"` : ''}/></g>`;
}
/** Le motif de la hachure des coupes en SVG (un trait de 3 px tous les 6 px, à 45°, encre à 30 %), d'identifiant id. */
export const hatchDefs = id => `<pattern id="${id}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">` +
  `<rect width="3" height="6" fill="${INK}" fill-opacity=".30"/></pattern>`;

/** La plume SVG (coupe météo) : les mêmes traits, en éléments ; data-sigcls dit le dessin de chaque bande. */
function svgPen(out) {
  const n1 = v => Math.round(v * 10) / 10;
  return {
    rect: (r, look, b) => out.push(bandSvg(r, b.cls, 'mp-wxsig-h')),
    width: text => text.length * 6, // 6 px par signe en gras de 10 px : une borne prudente
    label: (text, x, y) => out.push(`<text x="${n1(x)}" y="${n1(y + 9)}" style="fill:${INK};font:700 10px Arial,sans-serif">${esc(text)}</text>`),
    line: pts => out.push(`<polyline points="${pts.map(([x, y]) => `${n1(x)},${n1(y)}`).join(' ')}" fill="none" stroke="${INK}" stroke-width="4" ` +
      `stroke-linejoin="round" stroke-linecap="round"/>`)
  };
}

/** Les bandes dans la coupe du vol (canvas, géométrie g de MapsProfile.draw), au placeur pl ; yOf(ft) : la hauteur d'une altitude.
 *  data-sigmet du canvas dit ce qui est dessiné. */
export function paintSigmets(ctx, g, pl, yOf) {
  const list = bands(),
    box = {
      x0: g.padL,
      y0: g.padT,
      x1: g.W - g.padR,
      y1: g.H - g.padB
    };
  S.pc.dataset.sigmet = bandsText(list);
  if (!list.length) return;
  ctx.save();
  ctx.beginPath();
  ctx.rect(box.x0, box.y0, box.x1 - box.x0, box.y1 - box.y0);
  ctx.clip();
  drawBands(canvasPen(ctx, pl), list, box, nm => MapsProfile.xOf(g, nm * FT_NM), yOf);
  ctx.restore();
}

/** Les mots d'un SIGMET jugé (une bande, ou un passage de classify : { s, cls, reason, fromNm, toNm }), à nm NM, le vol à altFt : { head
 *  « SIGMET · aléa · niveaux », sub « FIR · validité (validOf, au passage) · de … à … après le départ », say (le verdict de la carte de
 *  Carburant : onSayOf pour un traversé, la raison TX.above / below / before / after pour un proche) } — les mêmes dans les coupes et sur la carte. */
function wordsOf(b, nm, altFt) {
  const at = S.sig?.clock?.at;
  return {
    s: b.s,
    cls: b.cls,
    head: [tt(SIG_TX.title), phraseOf(tt, b.s), levelsOf(b.s, tt) || tt(SIG_TX.noLevels)].join(' · '),
    sub: [b.s.firName || b.s.icaoId, validOf(tt, b.s, at ? at(nm) : null), at ? tt(SIG_TX.span, {
      a: `${nmTxt(b.fromNm)} NM`,
      b: `${nmTxt(b.toNm)} NM`,
      t: fmtZ(new Date(at(b.fromNm) * 1000))
    }) : ''].filter(Boolean).join(' · '),
    say: b.cls === 'on' ? onSayOf(tt, {
      s: b.s,
      altFt
    }) : b.reason ? tt(SIG_TX[b.reason]) : ''
  };
}

/** Les SIGMET au curseur (s, mètres) dans une coupe (atS : la coupe météo à cet instant ; null : celle du vol) : leurs mots (wordsOf). */
export function sigmetsAt(s, atS = null) {
  if (s == null || !S.prof) return [];
  const nm = s / FT_NM,
    alt = MapsProfile.at(S.prof, s).alt;
  return bands(atS).filter(b => nm >= b.fromNm && nm <= b.toNm).map(b => wordsOf(b, nm, alt));
}

/** LA bulle d'un SIGMET au curseur, la même dans les deux coupes : le premier SIGMET (sa tête, sa ligne), puis son verdict, les autres
 *  SIGMET et also (les espaces de la coupe du vol) ; '' sans SIGMET sous le curseur. */
export function sigTip(s, atS = null, also = []) {
  const sig = sigmetsAt(s, atS);
  if (!sig.length) return '';
  const rest = [sig[0].say, ...sig.slice(1).map(v => v.head), ...also].filter(Boolean);
  return hoverHtml(sig[0].head, sig[0].sub, rest.join(' · '));
}

/** Les bandes de la coupe météo (sectionSvg : geo { x0, y0, pw, ph, xOf(nm), yOf(ft), top }) à l'instant atS (s), en un groupe SVG
 *  coupé au cadre, dessinées par drawBands comme dans la coupe du vol. { svg ('' sans bande), list (pour les essais) }. */
export function wxSigmetSvg(geo, atS) {
  const list = bands(atS);
  if (!list.length) return {
    svg: '',
    list: ''
  };
  const n1 = v => Math.round(v * 10) / 10,
    out = [`<defs><clipPath id="mp-wxsig-clip"><rect x="${n1(geo.x0)}" y="${n1(geo.y0)}" width="${n1(geo.pw)}" height="${n1(geo.ph)}"/></clipPath>` +
      `${hatchDefs('mp-wxsig-h')}</defs><g data-sigmet clip-path="url(#mp-wxsig-clip)">`
    ];
  drawBands(svgPen(out), list, {
    x0: geo.x0,
    y0: geo.y0,
    x1: geo.x0 + geo.pw,
    y1: geo.y0 + geo.ph
  }, geo.xOf, geo.yOf);
  out.push('</g>');
  return {
    svg: out.join(''),
    list: bandsText(list)
  };
}

// ---------------------------------------------------------------- en vue de plan
/** Les SIGMET du vol en vue de plan : ceux que classify juge sur les points de la coupe (un passage par SIGMET, 'on' ou 'near'), rien
 *  d'autre ; gardés avec les bandes (même lecture, même coupe). Sans bandes possibles (rien de lu, hors de l'horizon, pas de devis) : []. */
function planItems() {
  bands();
  const c = S?.sigCache;
  if (!c?.pts) return [];
  return c.plan ||= classify(S.sig.items, c.pts).items.filter(it => it.cls === 'on' || it.cls === 'near');
}
/** Le carreau de la hachure de la carte, fait une fois. */
let tile = null;
/** La hachure de la carte, une seule pour tous les SIGMET, petits ou grands (l'ergonome, 29 déc. 2026) : plus légère que celle des coupes,
 *  un trait de 1,5 px à 45°, encre à 15 %, en carreau de 8 px (le contexte de la carte ne coupe pas : un motif, jamais un clip). */
function hatchTile() {
  if (tile) return tile;
  const n = 8,
    g = (tile = document.createElement('canvas')).getContext('2d');
  tile.width = tile.height = n;
  g.strokeStyle = 'rgba(179,38,30,.15)';
  g.lineWidth = 1.5;
  g.beginPath();
  g.moveTo(-1, n + 1); // la diagonale, et ses deux bouts dans les coins opposés : le motif se raccorde d'un carreau à l'autre
  g.lineTo(n + 1, -1);
  g.moveTo(-1, 1);
  g.lineTo(1, -1);
  g.moveTo(n - 1, n + 1);
  g.lineTo(n + 1, n - 1);
  g.stroke();
  return tile;
}
/** Les sommets d'un anneau en pixels, d'un seul tenant : la projection de la vue porte chaque longitude à sa copie du monde la plus proche du centre,
 *  et un anneau qui passe l'antiméridien (170° E → 170° W) aurait un côté en travers de toute la carte (Sécurisation, 29 déc. 2026). Chaque sommet est
 *  donc ramené à moins d'un demi-tour du précédent : le pas en longitude (−180..180) fois la largeur d'un degré, mesurée au premier sommet (Mercator :
 *  x linéaire en longitude, la plus petite des deux mesures d'un degré de part et d'autre, l'une pouvant tomber sur une autre copie). */
export function ringPx(ring, toC) {
  const pts = (ring || []).filter(p => Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon));
  if (!pts.length) return [];
  const a = pts[0],
    q0 = toC(+a.lat, +a.lon),
    k = Math.min(Math.abs(toC(+a.lat, +a.lon + 1).x - q0.x), Math.abs(toC(+a.lat, +a.lon - 1).x - q0.x)),
    out = [q0];
  for (let i = 1; i < pts.length; i++) {
    const q = toC(+pts[i].lat, +pts[i].lon),
      d = ((((+pts[i].lon - +pts[i - 1].lon + 180) % 360) + 360) % 360) - 180,
      x = out[i - 1].x + d * k,
      w = 360 * k;
    out.push({
      x: w > 0 ? q.x + w * Math.round((x - q.x) / w) : q.x,
      y: q.y
    });
  }
  return out;
}
/** Les zones des SIGMET jugés sur la carte (sous la passe du noyau : sous les espaces, la route et les noms des terrains) : la teinte des
 *  coupes à moitié, la hachure de la carte sur un traversé, le bord rouge plein (traversé) ou pointillé (proche). Rend les SIGMET dessinés. */
export function drawSigmetPlan(ctx, toC) {
  const list = planItems();
  for (const it of list) {
    const look = LOOK[it.cls];
    for (const ring of it.s.areas || []) {
      ctx.save();
      ctx.beginPath();
      ringPx(ring, toC).forEach((q, i) => i ? ctx.lineTo(q.x, q.y) : ctx.moveTo(q.x, q.y));
      ctx.closePath();
      ctx.fillStyle = `rgba(179,38,30,${look.tint / 2})`;
      ctx.fill();
      if (look.hatch) {
        ctx.fillStyle = ctx.createPattern(hatchTile(), 'repeat');
        ctx.fill();
      }
      ctx.setLineDash(look.dash || []);
      ctx.strokeStyle = INK;
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.restore();
    }
  }
  return list;
}
/** Les SIGMET dessinés sur la carte (S.sigHits) dont la zone contient (lat, lon), à tous niveaux : leurs mots (wordsOf, au début du
 *  passage, au niveau prévu du vol). */
export function sigsAtLL(lat, lon) {
  if (lat == null || !S?.sigHits?.length) return [];
  return S.sigHits.filter(it => sigContains(it.s, lat, lon)).map(it => wordsOf(it, it.fromNm, it.altFt));
}
