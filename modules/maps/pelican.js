// V3 maps — les pélicandromes sur la Carte (l'ergonome, 7 déc. 2026 : la case « Pélicandromes » du groupe « Selon le vol » de
// Couches). Les sites viennent d'aerodb.pelicandromes() (SOG-0521, le seul lecteur de data/pelicandromes/<pays>.json, écrit par le
// travail pelican/import, SOG-0083) : nettoyés, bornés à 500, gelés ; un fichier de data/ reste une entrée non fiable. Ce fichier :
// la lecture au montage (sans fichier lisible, la case n'est pas dessinée), le dessin (un seul symbole, le nom de près ; seuils
// « pelican » et « pelicanNames » de la table des seuils, layers.js) et la fiche au toucher. La catégorie et le statut sont des
// textes libres du fichier : ils sont écrits (textContent), jamais lus pour choisir un style.
import {
  S,
  tt
} from './state.js';
import {
  TX
} from './texts.js';
import {
  schedule
} from './draw.js';
import {
  fillLayers
} from './layers.js';
import {
  showTip,
  hideTips
} from './tips.js';

/** Les pays lus (liste close : le travail pelican/import écrit data/pelicandromes/fr.json), les sites gardés au plus (la borne
 *  d'aerodb), la teinte unique du symbole (l'eau ; jamais une teinte par catégorie ni par statut), les sites d'une fiche au plus. */
const COUNTRIES = Object.freeze(['fr']),
  MAX_SITES = 500,
  TINT = '#0277bd',
  CARD_MAX = 3;

/** Lit les sites de chaque pays (au montage) : S.pel = { sites } ; sans aerodb.pelicandromes, sans fichier ou sans site lisible, la
 *  liste est vide et la case n'est pas dessinée. Les cases de Couches et la carte sont refaites à l'arrivée. */
export async function pelRead() {
  const me = S,
    A = me?.ctx.aerodb;
  if (typeof A?.pelicandromes !== 'function') return;
  const sites = [];
  for (const country of COUNTRIES) {
    const r = await A.pelicandromes({
      country,
      limit: MAX_SITES
    }).catch(() => null);
    if (S !== me) return;
    if (r?.ok && Array.isArray(r.sites)) sites.push(...r.sites);
  }
  S.pel = {
    sites: sites.slice(0, MAX_SITES)
  };
  if (S.layersEl) fillLayers();
  schedule();
}

/** Vrai si l'appareil a des pélicandromes à montrer : sinon la case n'est pas dessinée (comme « Couverture »). */
export const pelAvail = () => !!S?.pel?.sites?.length;

/** Dessine les sites dans la vue, sous le seuil « pelican » ; leur nom, sous le seuil « pelicanNames », est demandé à la passe de collision (fire.js siteNames, SOG-1026). zoomOn(clé) dit si
 *  un seuil est atteint (draw.js). Rend les cibles du toucher : [{ x, y, s }]. */
export function drawPelican(ctx, toC, W, H, zoomOn) {
  const hits = [];
  if (!zoomOn('pelican')) return hits;
  const names = zoomOn('pelicanNames'),
    paper = S.theme?.bg || '#fff';
  ctx.save();
  for (const s of S.pel?.sites || []) {
    const q = toC(+s.lat, +s.lon);
    if (!(q.x > -10 && q.y > -10 && q.x < W + 10 && q.y < H + 10)) continue;
    // une goutte d'eau, pointe en haut, cerclée du fond pour se lire sur les traits de la carte
    ctx.beginPath();
    ctx.moveTo(q.x, q.y - 8);
    ctx.bezierCurveTo(q.x + 6, q.y - 1, q.x + 6, q.y + 5, q.x, q.y + 5);
    ctx.bezierCurveTo(q.x - 6, q.y + 5, q.x - 6, q.y - 1, q.x, q.y - 8);
    ctx.closePath();
    ctx.lineWidth = 2;
    ctx.strokeStyle = paper;
    ctx.stroke();
    ctx.fillStyle = TINT;
    ctx.fill();
    hits.push({
      x: q.x,
      y: q.y,
      s,
      name: names ? String(s.name || '') : '', // written by fire.js siteNames, through the collision pass (SOG-1026)
      tint: TINT
    });
  }
  ctx.restore();
  return hits;
}

/** Les sites sous (x, y), du plus proche au plus loin : 22 px au doigt (une cible de 44 px), 12 px à la souris. */
export function pelicanAt(x, y) {
  const r = window.matchMedia?.('(pointer: coarse)').matches ? 22 : 12;
  return (S.pelHits || []).map(h => ({
    ...h,
    d: Math.hypot(h.x - x, h.y - y)
  })).filter(h => h.d <= r).sort((a, b) => a.d - b.d);
}

/** Un site touché : sa fiche — le nom, puis le code, la catégorie et le statut (textes du fichier, posés par textContent) ; trois
 *  sites au plus, « + n autre(s) » au-delà ; puis, une fois, l'avertissement des positions de chargement. Vrai si une fiche est
 *  montrée. */
export function pelicanTap(x, y) {
  const list = pelicanAt(x, y);
  if (!list.length) return false;
  hideTips();
  const card = document.createElement('div'),
    line = (text, cls) => {
      const d = document.createElement('div');
      if (cls) d.className = cls;
      d.textContent = text;
      return d;
    };
  for (const h of list.slice(0, CARD_MAX)) {
    const head = document.createElement('div'),
      b = document.createElement('b');
    b.textContent = h.s.name;
    head.append(b);
    card.append(head);
    const sub = [h.s.icao, h.s.category, h.s.status].filter(Boolean).join(' · ');
    if (sub) card.append(line(sub));
  }
  if (list.length > CARD_MAX) card.append(line(tt(TX.atcMore, {
    n: list.length - CARD_MAX
  })));
  card.append(line(tt(TX.pelWarn), 'f-muted mp-pel-warn'));
  card.dataset.pelican = '';
  showTip(S.cardEl, S.box, list[0].x, list[0].y, card);
  return true;
}
