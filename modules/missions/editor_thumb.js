// V3 missions — le croquis de l'aperçu de l'atelier (SOG-0287, maquette editeur_lieux_1280.png) : un croquis, pas une carte. Une fonction
// pure des lieux placés : editor_view.js (thumbHtml) lit les lieux de la séance et la position des terrains, ce fichier dessine. Sorti de
// editor_view.js le 05/12 (cas I65 : le plafond de editor_view.js ne monte jamais).

import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition
const esc = globalThis.FrameEsc;

/** Le croquis : départ et arrivée (bleu), la cible (rouge), les zones à cercle (pointillé, leur rayon), une zone sans rayon (un carré
 *  pointillé), les points tournants et le rendez-vous ; projection équirectangulaire autour de la latitude moyenne. `pts` : { k (le genre
 *  du lieu), lat, lon, r (le rayon en degrés, 0 sans) } ; `run` : l'essai des clés (sa trace entre dans le cadre) ; `label` : le nom lu
 *  du croquis. Rien sans au moins un lieu placé. */
export function thumbSvg(pts, run, label) {
  if (!pts.length) return '';
  // l'essai des clés : la trace de l'avion de l'essai entre dans le cadre du croquis
  const extra = run?.ok ? run.trail.map(([lat, lon]) => ({
      lat,
      lon,
      r: 0
    })) : [],
    all = [...pts, ...extra];
  const W = 200,
    H = 120,
    P = 12,
    lat0 = pts.reduce((t, p) => t + p.lat, 0) / pts.length,
    kx = Math.max(0.1, Math.cos(lat0 * Math.PI / 180)),
    X = p => p.lon * kx,
    Y = p => -p.lat,
    x0 = Math.min(...all.map(p => X(p) - p.r)),
    x1 = Math.max(...all.map(p => X(p) + p.r)),
    y0 = Math.min(...all.map(p => Y(p) - p.r)),
    y1 = Math.max(...all.map(p => Y(p) + p.r)),
    dx = Math.max(x1 - x0, 0.05),
    dy = Math.max(y1 - y0, 0.05),
    k = Math.min((W - 2 * P) / dx, (H - 2 * P) / dy),
    ox = (W - dx * k) / 2 - (x0 - (dx - (x1 - x0)) / 2) * k,
    oy = (H - dy * k) / 2 - (y0 - (dy - (y1 - y0)) / 2) * k,
    sx = p => (X(p) * k + ox).toFixed(1),
    sy = p => (Y(p) * k + oy).toFixed(1),
    COL = {
      dep: 'var(--sog-accent)',
      arr: 'var(--sog-accent)',
      target: 'var(--sog-err)',
      pt: 'var(--sog-muted)',
      rdv: 'var(--sog-warn)'
    },
    shape = p => p.k === 'zone' ? p.r ? `<circle cx="${sx(p)}" cy="${sy(p)}" r="${Math.max(3, p.r * k).toFixed(1)}" fill="none" stroke="var(--sog-ok)" stroke-width="1.5" stroke-dasharray="4 3"/>` :
    `<rect x="${(sx(p) - 6).toFixed(1)}" y="${(sy(p) - 6).toFixed(1)}" width="12" height="12" fill="none" stroke="var(--sog-ok)" stroke-width="1.5" stroke-dasharray="3 2"/>` :
    p.k === 'object' ? `<path data-thobject d="M${sx(p)} ${(sy(p) - 5).toFixed(1)}l5 5l-5 5l-5 -5z" fill="var(--sog-fg, #222)"/>` :
    `<circle cx="${sx(p)}" cy="${sy(p)}" r="${p.k === 'pt' ? 3 : 4}" fill="${COL[p.k] || 'var(--sog-muted)'}"/>`;
  // les zones dessous, les points dessus
  return `<svg class="ms-thumb" data-edthumb viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}">${[...pts.filter(p => p.k === 'zone'), ...pts.filter(p => p.k !== 'zone')].map(shape).join('')}${extra.length ? `<polyline data-trtrail points="${extra.map(p => `${sx(p)},${sy(p)}`).join(' ')}" fill="none" stroke="var(--sog-accent)" stroke-width="1.5"/><circle data-trplane cx="${sx(extra[extra.length - 1])}" cy="${sy(extra[extra.length - 1])}" r="4.5" fill="var(--sog-accent)" stroke="#fff" stroke-width="1.5"/>` : ''}</svg>`;
}
