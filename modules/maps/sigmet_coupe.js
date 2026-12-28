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
// API : readSigmets() → vrai quand l'état a changé ; sigNote() → { state, text } | null ; sigReach() (l'échelle de la coupe monte
// jusqu'aux bandes proches) ; paintSigmets(ctx, g, pl, yOf) (coupe du vol, canvas) ; sigmetsAt(s) → lignes de lecture au curseur ;
// wxSigmetSvg(geo, atS, cursorM) (coupe météo, un groupe SVG).

import {
  bandsOf,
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

/** Les bandes d'une coupe : celle du vol (atS null) ou la coupe météo à l'instant atS (s) ; gardées tant que la lecture, la coupe et
 *  l'instant sont les mêmes. Sans lecture (ou hors de l'horizon) : []. La coupe du vol sans heure de passage (pas de devis) : []. */
function bands(atS = null) {
  const sig = S?.sig;
  if (sig?.state !== 'ok' || !S.prof || (atS == null && !sig.clock.at)) return [];
  const c = S.sigCache ||= {},
    key = atS == null ? 'flight' : `wx:${atS}`;
  if (c.prof !== S.prof || c.sig !== sig) {
    for (const k of Object.keys(c)) delete c[k];
    Object.assign(c, {
      prof: S.prof,
      sig,
      pts: pointsOf(sig.clock)
    });
  }
  return c[key] ||= bandsOf(sig.items, c.pts, atS == null ? {} : {
    atS
  });
}

/** Ce que les bandes disent pour les essais : « cls:de-à » (NM au dixième), séparés par « | ». */
const bandsText = list => list.map(b => `${b.cls}:${b.fromNm.toFixed(1)}-${b.toNm.toFixed(1)}`).join('|');

/** L'échelle de la coupe du vol monte jusqu'aux bandes : 1 500 ft au-dessus de la base d'une bande, jusqu'à FL195, comme les espaces
 *  (vertical_profile.js zoneMax) ; une bande proche au-dessus du vol est ainsi visible. 0 sans bande. */
export function sigReach() {
  return Math.max(0, ...bands().map(b => b.baseFt ?? 0).filter(v => v <= 19500).map(v => v + 1500));
}

/** Le libellé d'une bande : l'aléa (phraseOf), et « niveaux non donnés » pour un SIGMET sans base ni sommet. */
const labelOf = b => [phraseOf(tt, b.s), b.baseFt == null && b.topFt == null ? tt(SIG_TX.noLevels) : ''].filter(Boolean).join(' · ');

/** Les bandes dans la coupe du vol (canvas, géométrie g de MapsProfile.draw) : hachurée (on) ou pointillée (near), le libellé posé par le
 *  placeur s'il tient dans la bande, puis la trajectoire épaissie en rouge dans les bandes traversées. yOf(ft) : la hauteur d'une altitude.
 *  data-sigmet du canvas dit ce qui est dessiné. */
export function paintSigmets(ctx, g, pl, yOf) {
  const list = bands(),
    P = S.prof,
    x0 = g.padL,
    x1 = g.W - g.padR,
    y0 = g.padT,
    y1 = g.H - g.padB;
  S.pc.dataset.sigmet = bandsText(list);
  if (!list.length) return;
  ctx.save();
  ctx.beginPath();
  ctx.rect(x0, y0, x1 - x0, y1 - y0);
  ctx.clip();
  for (const b of list) {
    const xa = Math.max(x0 - 2, MapsProfile.xOf(g, b.fromNm * FT_NM)),
      xb = Math.min(x1 + 2, MapsProfile.xOf(g, b.toNm * FT_NM)),
      ya = b.topFt == null ? y0 - 2 : yOf(b.topFt),
      yb = b.baseFt == null ? y1 + 2 : yOf(b.baseFt);
    if (xb <= xa || yb <= ya) continue;
    ctx.save();
    ctx.beginPath();
    ctx.rect(xa, ya, xb - xa, yb - ya);
    if (b.cls === 'on') {
      ctx.save();
      ctx.clip();
      ctx.fillStyle = 'rgba(179,38,30,.10)';
      ctx.fillRect(xa, ya, xb - xa, yb - ya);
      // les hachures de la maquette : un trait de 3 px tous les 6 px, à 45°
      ctx.strokeStyle = 'rgba(179,38,30,.30)';
      ctx.lineWidth = 3;
      ctx.beginPath();
      for (let x = xa - (yb - ya); x < xb; x += 6 * Math.SQRT2) {
        ctx.moveTo(x, yb);
        ctx.lineTo(x + (yb - ya), ya);
      }
      ctx.stroke();
      ctx.restore();
    } else {
      ctx.fillStyle = 'rgba(179,38,30,.05)';
      ctx.fillRect(xa, ya, xb - xa, yb - ya);
      ctx.setLineDash([4, 3]);
    }
    ctx.strokeStyle = INK;
    ctx.lineWidth = 1.2;
    ctx.strokeRect(xa, ya, xb - xa, yb - ya);
    ctx.restore();
    // le libellé dans le haut de la bande, s'il y tient (jamais rogné), au placeur de la coupe
    const text = labelOf(b),
      ty = Math.max(ya, y0) + 2;
    ctx.font = '700 10px Arial,sans-serif';
    const w = ctx.measureText(text).width;
    if (w + 6 <= Math.min(xb, x1) - Math.max(xa, x0)) MapsRender.kit.ask(pl, {
      layer: 'profile',
      rank: 'zone',
      key: `sig:${b.s.id}:${b.fromNm.toFixed(1)}`,
      boxes: [{
        x0: Math.max(xa, x0) + 3,
        y0: ty,
        x1: Math.max(xa, x0) + 3 + w,
        y1: ty + 12
      }],
      paint: r => {
        ctx.fillStyle = INK;
        ctx.textAlign = 'left';
        ctx.textBaseline = 'top';
        ctx.fillText(text, r.x0, r.y0);
      }
    });
  }
  // la trajectoire DANS une bande traversée (distance et niveaux), épaissie en rouge
  const alt = P.plan?.alt;
  if (alt) {
    ctx.strokeStyle = INK;
    ctx.lineWidth = 4;
    ctx.setLineDash([]);
    ctx.lineJoin = 'round';
    for (const b of list.filter(x => x.cls === 'on')) {
      ctx.beginPath();
      let pen = false;
      for (let i = 0; i < P.samples.length; i++) {
        const nm = P.samples[i].s / FT_NM,
          a = alt[i],
          inside = a != null && nm >= b.fromNm && nm <= b.toNm && (b.baseFt == null || a >= b.baseFt) && (b.topFt == null || a <= b.topFt);
        if (!inside) {
          pen = false;
          continue;
        }
        const x = MapsProfile.xOf(g, P.samples[i].s),
          y = yOf(a);
        pen ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
        pen = true;
      }
      ctx.stroke();
    }
  }
  ctx.restore();
}

/** Les SIGMET de la coupe du vol au curseur (s, mètres) : [{ head « SIGMET · aléa · niveaux », sub « FIR · validité (validOf, au passage) · de … à …
 *  après le départ », say (la phrase de verdict d'un SIGMET traversé, onSayOf ; '' pour un proche) }]. */
export function sigmetsAt(s) {
  if (s == null || !S.prof) return [];
  const nm = s / FT_NM,
    at = S.sig?.clock?.at,
    alt = MapsProfile.at(S.prof, s).alt;
  return bands().filter(b => nm >= b.fromNm && nm <= b.toNm).map(b => ({
    head: [tt(SIG_TX.title), phraseOf(tt, b.s), levelsOf(b.s) || tt(SIG_TX.noLevels)].join(' · '),
    sub: [b.s.firName || b.s.icaoId, validOf(tt, b.s, at ? at(nm) : null), at ? tt(SIG_TX.span, {
      a: `${nmTxt(b.fromNm)} NM`,
      b: `${nmTxt(b.toNm)} NM`,
      t: fmtZ(new Date(at(b.fromNm) * 1000))
    }) : ''].filter(Boolean).join(' · '),
    say: b.cls === 'on' ? onSayOf(tt, {
      s: b.s,
      altFt: alt
    }) : ''
  }));
}

/** Les bandes de la coupe météo (sectionSvg : geo { x0, y0, pw, ph, xOf(nm), yOf(ft), top }) à l'instant atS (s), en un groupe SVG
 *  coupé au cadre ; au curseur (cursorM, mètres) dans une bande, sa lecture au haut du cadre. '' sans bande. */
export function wxSigmetSvg(geo, atS, cursorM) {
  const list = bands(atS);
  if (!list.length) return {
    svg: '',
    text: ''
  };
  const n1 = v => Math.round(v * 10) / 10,
    X0 = geo.x0,
    X1 = geo.x0 + geo.pw,
    Y0 = geo.y0,
    Y1 = geo.y0 + geo.ph,
    out = [`<defs><clipPath id="mp-wxsig-clip"><rect x="${n1(X0)}" y="${n1(Y0)}" width="${n1(geo.pw)}" height="${n1(geo.ph)}"/></clipPath>` +
      `<pattern id="mp-wxsig-h" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="${INK}" fill-opacity=".10"/>` +
      `<rect width="3" height="6" fill="${INK}" fill-opacity=".30"/></pattern></defs><g clip-path="url(#mp-wxsig-clip)">`
    ];
  for (const b of list) {
    const xa = Math.max(X0 - 2, geo.xOf(b.fromNm)),
      xb = Math.min(X1 + 2, geo.xOf(b.toNm)),
      ya = b.topFt == null || b.topFt >= geo.top ? Y0 - 2 : geo.yOf(b.topFt),
      yb = b.baseFt == null || b.baseFt <= 0 ? Y1 + 2 : geo.yOf(Math.min(b.baseFt, geo.top));
    if (xb <= xa || yb <= ya) continue;
    const text = labelOf(b);
    out.push(`<rect x="${n1(xa)}" y="${n1(ya)}" width="${n1(xb - xa)}" height="${n1(yb - ya)}" fill="url(#mp-wxsig-h)" stroke="${INK}" stroke-width="1.2"/>`);
    // le libellé s'il tient (7 px par signe, une borne prudente)
    if (text.length * 6 + 6 <= Math.min(xb, X1) - Math.max(xa, X0)) out.push(`<text x="${n1(Math.max(xa, X0) + 3)}" y="${n1(Math.max(ya, Y0) + 11)}" ` +
      `style="fill:${INK};font:700 10px Arial,sans-serif">${esc(text)}</text>`);
  }
  out.push('</g>');
  // la lecture au curseur : le premier SIGMET sous lui, au haut du cadre
  const nm = cursorM == null ? null : cursorM / FT_NM,
    hit = nm == null ? null : list.find(b => nm >= b.fromNm && nm <= b.toNm),
    text = hit ? [tt(SIG_TX.title), phraseOf(tt, hit.s), levelsOf(hit.s) || tt(SIG_TX.noLevels)].join(' · ') : '';
  if (hit) {
    // à droite du curseur s'il y tient, sinon à sa gauche, sinon calée au bord gauche du cadre (6,2 px par signe, une borne prudente)
    const cx = geo.xOf(nm),
      w = text.length * 6.2,
      x = cx + 6 + w <= X1 - 2 ? cx + 6 : cx - 6 - w >= X0 + 2 ? cx - 6 - w : X0 + 2;
    out.push(`<text data-sigread x="${n1(x)}" y="${n1(Y0 + 11)}" ` +
      `style="fill:${INK};font:600 11px Arial,sans-serif;paint-order:stroke;stroke:#fff;stroke-width:3px">${esc(text)}</text>`);
  }
  return {
    svg: out.join(''),
    text,
    list: bandsText(list)
  };
}
