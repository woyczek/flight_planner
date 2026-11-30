// V3 fuel — « Consignes de montée » : le graphique (altitude selon le temps, un repère par relevé de la table, son Badin à côté, le
// niveau visé en tirets), sorti de module.js (plafond I65), et SOG-0761 (l'utilisateur : « si on retourne dans fuel, on ne connait pas
// notre altitude. ajouter un point sur l'altitude en cours pour ajuster le badin » ; la forme fixée par l'ergonome) : le point de
// l'altitude COURANTE sur la courbe, un trait fin pointillé à cette altitude sur toute la largeur, et l'étiquette « FL085 · consigne
// 120 kt ». Le point vit dans son propre groupe (<g data-climbnow>) : seul lui se redessine à chaque relevé (ctx.live.watch), jamais le
// graphique, jamais une écriture du vol. Ce fichier ne lit ni n'écrit rien ; le relevé est une entrée non fiable (nombres bornés).
//
// API :
//   TX.now : l'étiquette, dans les quatre langues (une seule langue par écran).
//   scale(G, W, H) → { x(t), y(h), pl, pr, pt, pb, W, H } : la mise à l'échelle du graphique (la même pour le dessin et le point).
//   climbSvg(G, [W, H0], h) → le SVG ; h = { esc, tt, label (la rangée du titre), flTxt, speedTxt, ticks }.
//   nowAt(G, altFt) → { t, h, ias } : le point de la courbe à cette altitude (interpolé entre deux relevés de la table), ou null hors
//     de la montée (sous le premier relevé, au-dessus du niveau visé, ou illisible).
//   nowHtml(G, W, H, altFt, h) → le contenu du groupe du point ('' sans point) ; h = { esc, tt, flTxt, speedTxt }.
//   drawNow(box, G, altFt, h) → redessine le seul groupe du point dans le graphique de box (rien sans graphique).

/** SOG-0761 : l'étiquette du point (les mots de l'ergonome ; la vitesse actuelle n'est pas dite : le relevé ne donne pas l'IAS). */
export const TX = {
  now: ['{a} · consigne {v}', '{a} · target {v}', '{a} · Vorgabe {v}', '{a} · consigna {v}']
};

/** La mise à l'échelle du graphique (voir l'en-tête). */
export function scale(G, W, H) {
  const pl = 48,
    pr = 64,
    pt = 12,
    pb = 28,
    tMax = Math.max(1, G.minutes) * 1.04;
  return {
    x: t => pl + t / tMax * (W - pl - pr),
    y: hh => pt + (1 - hh / (G.top * 1.05)) * (H - pt - pb),
    tMax,
    pl,
    pr,
    pt,
    pb,
    W,
    H
  };
}

/** Profil de la montée : altitude selon le temps, un repère par relevé (Badin à côté), niveau visé en tirets ; le groupe vide du point
 *  de l'altitude courante (SOG-0761), rempli par drawNow. */
export function climbSvg(G, [W, H0], h) {
  const H = Math.round(H0 * .8),
    s = scale(G, W, H),
    {
      x,
      y,
      pl,
      pr,
      pt,
      pb
    } = s,
    d = G.rows.map((r, i) => `${i ? 'L' : 'M'}${x(r.t).toFixed(1)},${y(r.h).toFixed(1)}`).join('');
  const label = iasLabels(G, y);
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="${h.esc(h.tt(h.label))}" class="fu-svg" data-chart="climb">
    ${h.ticks(0, s.tMax, 4).map(v => `<line x1="${x(v)}" x2="${x(v)}" y1="${pt}" y2="${H - pb}" class="fu-grid"/><text x="${x(v)}" y="${H - pb + 16}" text-anchor="middle">${Math.round(v)}′</text>`).join('')}
    <line x1="${pl}" x2="${W - pr}" y1="${y(G.top)}" y2="${y(G.top)}" class="fu-plan"/>
    <text x="${pl - 6}" y="${y(G.top) + 4}" text-anchor="end">${h.flTxt(G.top)}</text>
    <path d="${d}" class="fu-line-f"/>
    ${G.rows.map((r, i) => `<circle cx="${x(r.t)}" cy="${y(r.h)}" r="3.5" class="fu-best"/>${label[i] ? `<text x="${x(r.t) + 7}" y="${y(r.h) + 4}" class="fu-time">${h.esc(h.speedTxt(r.ias))}</text>` : ''}`).join('')}
    <g data-climbnow></g>
  </svg>`;
}

/** Les repères dont le Badin est écrit à côté : seulement s'il ne chevauche pas le précédent (14 px), le niveau toujours. */
function iasLabels(G, y) {
  let lastY = Infinity;
  return G.rows.map((r, i) => {
    const yy = y(r.h),
      keep = i === G.rows.length - 1 || lastY - yy >= 14 && y(G.top) - yy < -14;
    if (keep) lastY = yy;
    return keep;
  });
}

/** Le point de la courbe à l'altitude donnée (voir l'en-tête). */
export function nowAt(G, altFt) {
  const rows = Array.isArray(G?.rows) ? G.rows.filter(r => Number.isFinite(r?.h) && Number.isFinite(r?.t)) : [],
    a = +altFt;
  if (rows.length < 2 || !Number.isFinite(a) || a < rows[0].h || a > Math.min(+G.top || 0, rows.at(-1).h)) return null;
  const i = Math.max(0, rows.findIndex(r => r.h >= a) - 1),
    p = rows[i],
    q = rows[Math.min(rows.length - 1, i + 1)],
    k = q.h > p.h ? (a - p.h) / (q.h - p.h) : 0,
    ias = Number.isFinite(p.ias) && Number.isFinite(q.ias) ? p.ias + (q.ias - p.ias) * k : null;
  return {
    t: p.t + (q.t - p.t) * k,
    h: a,
    ias
  };
}

/** Le contenu du groupe du point (voir l'en-tête) : le trait à l'altitude, le point sur la courbe, l'étiquette à la première place qui ne
 *  recouvre ni la courbe ni un Badin écrit et tient dans le graphique — à gauche du point au-dessus du trait (la courbe monte : ce coin
 *  est vide), au bout droit du trait dessous, à droite du point dessous, au bout droit dessus, à gauche dessous ; sinon la moins
 *  gênée. */
export function nowHtml(G, W, H, altFt, h) {
  const n = nowAt(G, altFt);
  if (!n || !Number.isFinite(n.ias)) return '';
  const {
    x,
    y,
    pl,
    pr,
    pt,
    pb
  } = scale(G, W, H),
    cx = x(n.t),
    cy = y(n.h),
    text = h.tt(TX.now, {
      a: h.flTxt(Math.round(n.h / 100) * 100),
      v: h.speedTxt(n.ias)
    }),
    wide = text.length * 6.6, // la largeur estimée de l'étiquette (12 px de texte, gras)
    // ce qu'elle ne doit pas recouvrir : les Badin écrits (11 px de texte, à 7 px à droite de leur repère) et la courbe (un point par pixel)
    keep = iasLabels(G, y),
    ias = G.rows.filter((r, i) => keep[i]).map(r => [x(r.t) + 6, y(r.h) - 8, x(r.t) + 8 + String(h.speedTxt(r.ias)).length * 6.2, y(r.h) +
      6
    ]),
    curve = G.rows.slice(1).flatMap((r, i) => {
      const a = G.rows[i],
        [x0, y0, x1, y1] = [x(a.t), y(a.h), x(r.t), y(r.h)],
        k = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0)));
      return Array.from({
        length: k + 1
      }, (_, j) => [x0 + (x1 - x0) * j / k, y0 + (y1 - y0) * j / k]);
    }),
    boxOf = ([tx, ty, end]) => end ? [tx - wide, ty - 11, tx, ty + 3] : [tx, ty - 11, tx + wide, ty + 3],
    hits = b => ias.filter(q => b[0] < q[2] && q[0] < b[2] && b[1] < q[3] && q[1] < b[3]).length + curve.filter(([u, v]) => u > b[0] &&
      u < b[2] && v > b[1] && v < b[3]).length,
    fits = b => b[0] >= 2 && b[2] <= W - 2 && b[1] >= pt - 4 && b[3] <= H - pb + 2,
    spots = [
      [cx - 9, cy - 6, true],
      [W - pr, cy + 15, true],
      [cx + 9, cy + 15, false],
      [W - pr, cy - 6, true],
      [cx - 9, cy + 15, true]
    ].filter(c => fits(boxOf(c))),
    [tx, ty, end] = spots.find(c => !hits(boxOf(c))) || spots.sort((a, b) => hits(boxOf(a)) - hits(boxOf(b)))[0] || [cx + 9, cy + 15,
      false
    ];
  return `<line x1="${pl}" x2="${W - pr}" y1="${cy.toFixed(1)}" y2="${cy.toFixed(1)}" class="fu-nowline"/><circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="5" class="fu-now"/><text x="${tx.toFixed(1)}" y="${ty.toFixed(1)}"${end ? ' text-anchor="end"' : ''} class="fu-nowtext" data-climbnowtext>${h.esc(text)}</text>`;
}

/** Redessine le seul groupe du point (voir l'en-tête). */
export function drawNow(box, G, altFt, h) {
  const svg = box?.querySelector?.('svg[data-chart="climb"]'),
    g = svg?.querySelector('g[data-climbnow]');
  if (!g || !G) return;
  const [, , W, H] = String(svg.getAttribute('viewBox') || '').split(' ').map(Number),
    html = nowHtml(G, W, H, altFt, h);
  if (g.dataset.k === html) return; // un relevé qui ne déplace rien : rien n'est redessiné
  g.dataset.k = html;
  g.innerHTML = html;
}
