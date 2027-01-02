// Carte — les symboles d'avion d'une page de VAC (SOG-1030 (b), AeroDB 7ee17c3ad4, frame/aerodb/INTEGRATION.md « The aircraft symbols of a page »).
// vacFound sert, à côté des tracés trouvés, `aircraft: [{ at: [lon, lat], azimuth: number | null, state: 'read' | 'doubt' }]` (16 au plus), POSÉS par le calage
// de la page : `read` = le nez, la queue ET une observation indépendante du sens ; `doubt` = le sens ne vient que de la forme, `azimuth: null`.
// Décision de l'ergonome (1er janv. 2027, par le relais) :
//  - un symbole `read` est le SIGNE du type (les images de l'utilisateur, frame/lib/icons.js), tourné par son azimut : il remplace le signe posé sur le tour
//    (lib/label_place.js labelAstride ; LFRN, l'utilisateur, 31 déc. 2026 : « il n'est surtout pas tourné dans l'axe du vol ») ;
//  - aucune image d'aéronef sans sens lu : un `doubt` est un cercle en tirets, de la taille d'un signe, à l'encre du tracé, qui prend le toucher ; au toucher et
//    dans la ligne du volet : « {type} : sens non lu sur la carte, consultez la VAC. » (« Aéronef » quand le type n'est pas lu) ;
//  - la légende gagne la ligne « sens non lu », avec le cercle, seulement quand la vue en montre un.
// Le TYPE d'un symbole est celui du tracé trouvé sur lequel il est posé (le plus proche, à OWN_M au plus ; un tour seulement porte un signe, circuits.js boxTraces) ;
// deux tours de types différents à OWN_M au plus : le type n'est pas lu (l'ergonome, 2 janv. 2027) :
// AeroDB ne sert aucun type par symbole. Un symbole `read` dont le type n'est pas lu n'est pas dessiné (aucune image devinée ; question posée à l'ergonome).
// Une entrée non fiable : lue à clés fermées, une autre forme est laissée, jamais réparée.
import {
  S,
  tt,
  esc
} from './state.js';
import {
  TX
} from './texts.js';
import {
  traceInk
} from './lib/trace_paint.js';

const MAX = 16, // les bornes du contrat (chart_candidates.js MAX_AIRCRAFT)
  OWN_M = 600, // m : un symbole plus loin que cela de tout tracé trouvé n'a pas de type (« Aéronef »)
  DASH = [4, 3], // px : les tirets du cercle, ceux de « à vérifier » des dessins de la Carte
  HIT_PX = 14; // px : le toucher du cercle (son rayon et une marge)
const fin = (v, lo, hi) => typeof v === 'number' && Number.isFinite(v) && v >= lo && v <= hi;

/** Les symboles d'une réponse de vacFound, nettoyés : [{ lat, lon, az }] — `az` en degrés pour `read`, null pour `doubt` ; au plus 16 ; [] sans clé. */
export function planesOf(a) {
  return (Array.isArray(a) ? a : []).slice(0, MAX).filter(x => x && typeof x === 'object' && Object.keys(x).length === 3 && Array.isArray(x
      .at) && x.at
    .length === 2 && fin(x.at[0], -180, 180) && fin(x.at[1], -90, 90) && (x.state === 'read' && fin(x.azimuth, 0, 360) || x.state ===
      'doubt' && x
      .azimuth === null)).map(x => ({
    lat: x.at[1],
    lon: x.at[0],
    az: x.state === 'read' ? x.azimuth : null
  }));
}

/** La distance en mètres d'un point au plus proche des segments d'un tracé trouvé (le plan local, la longitude réduite par le cosinus). */
function distM(p, t) {
  const k = Math.cos(p.lat * Math.PI / 180) * 111320,
    xy = q => [(q.lon - p.lon) * k, (q.lat - p.lat) * 110540];
  let best = Infinity;
  for (const sg of t.segments || [])
    for (let i = 1; i < sg.length; i++) {
      const [ax, ay] = xy(sg[i - 1]), [bx, by] = xy(sg[i]), vx = bx - ax, vy = by - ay, l2 = vx * vx + vy * vy,
        u = l2 ? Math.max(0, Math.min(1, -(ax * vx + ay * vy) / l2)) : 0;
      best = Math.min(best, Math.hypot(ax + vx * u, ay + vy * u));
    }
  return best;
}
/** Chaque symbole d'une réponse nettoyée avec le tracé qui le porte (son identifiant, null au-delà d'OWN_M), calculé une fois par réponse. */
const OWNED = new WeakMap();

function owned(f) {
  if (!f || typeof f !== 'object' || !f.aircraft?.length) return [];
  if (!OWNED.has(f)) OWNED.set(f, f.aircraft.map(p => {
    let own = null,
      d = OWN_M;
    const types = new Set(); // the types of the circuits within OWN_M (null: a circuit whose type is not read)
    for (const t of f.items || []) {
      const m = distM(p, t);
      if (m <= OWN_M && t.nature === 'circuit') types.add(t.sign || null);
      if (m <= d) own = t, d = m;
    }
    return {
      ...p,
      owner: own ? own.id : null,
      // two circuits of DIFFERENT types near it: no guess, the type is « not read » (the ergonomist, 2 Jan 2027, by the relay)
      sign: own && own.nature === 'circuit' && types.size === 1 ? own.sign || null : null
    };
  }));
  return OWNED.get(f);
}
const foundRes = icao => {
  const f = S.found?.get(icao);
  return f && f !== 'loading' ? f : null;
};

/** La phrase d'un symbole sans sens lu, son type en tête (le mot de la légende, la première lettre capitale ; « Aéronef » sans type). */
export function doubtSay(sign) {
  const w = sign && TX.lgVfr.typeNames[sign] ? tt(TX.lgVfr.typeNames[sign]) : tt(TX.acAircraft);
  return tt(TX.acDoubt, {
    type: w.charAt(0).toUpperCase() + w.slice(1)
  });
}
/** Les lignes du volet pour les symboles sans sens lu d'un terrain : une par type (le signe du type dans sa pose de légende, par signHtml), dans l'ordre de la page. */
export function doubtLines(icao, signHtml) {
  const seen = new Set(),
    out = [];
  for (const p of owned(foundRes(icao)))
    if (p.az === null && !seen.has(p.sign)) {
      seen.add(p.sign);
      out.push(`<span class="mp-vfr-cl" data-circuit-line="doubt"${p.sign ? ` data-sign="${esc(p.sign)}"` : ''}>${esc(doubtSay(p.sign))}${p.sign ? ` ${signHtml(p.sign)}` : ''}</span>`);
    }
  return out;
}

/** The symbols of an aerodrome that this drawing shows, with their track and their place: a track not drawn (zoom, box), a read symbol without a type,
 *  a place outside the view (w × h px, when given): nothing. */
function drawable(toC, icao, shown, w = 0, h = 0) {
  const out = [];
  for (const p of owned(foundRes(icao))) {
    const own = p.owner && shown.find(x => x.tr.id === p.owner)?.tr;
    if (!own || p.az !== null && !(p.sign && own.sign)) continue;
    const at = toC(p.lat, p.lon);
    if (!at || !Number.isFinite(at.x) || !Number.isFinite(at.y) || w && (at.x < 0 || at.y < 0 || at.x > w || at.y > h)) continue;
    out.push({
      p,
      own,
      at
    });
  }
  return out;
}
/** The ids of the tracks that carry a symbol of this drawing (their sign is not posed astride them). */
export const planeOwners = (toC, icao, shown) => new Set(drawable(toC, icao, shown).map(x => x.own.id));
/** The two diagonals of the box of each symbol of this drawing, in segments of the view: a runway number never sits on a symbol, as on a stroke (circuits.js traceStrokes,
 *  paint_aids.js numPlaces w.avoid; the dense bench of K3790 at 390: « 14L » under the plane of its circuit). r: half the side, px. */
export const planeSegs = (toC, icao, shown, r = 11) => drawable(toC, icao, shown).flatMap(({
  at
}) => [{
  a: {
    x: at.x - r,
    y: at.y - r
  },
  b: {
    x: at.x + r,
    y: at.y + r
  }
}, {
  a: {
    x: at.x - r,
    y: at.y + r
  },
  b: {
    x: at.x + r,
    y: at.y - r
  }
}]);
/** The legend line « sens non lu » is due at this drawing (vfr.js circLegendSync, filled with the strokes: before the collision pass) when a circle is in the view. */
export const doubtInView = (toC, icao, shown, w, h) => drawable(toC, icao, shown, w, h).some(d => d.p.az === null);
/** Les symboles d'un terrain pour CE dessin, à la place des signes posés sur les tours : posés dans S.acSyms (peints par paintPlanes après les traits), leur place
 *  réservée à la passe de collision (les étiquettes s'en écartent), les cercles dans S.acHits (le toucher). shown : les tracés dessinés (mapTraces), un symbole dont le
 *  tracé n'est pas dessiné ne l'est pas non plus ; g : signGlyph(name) de circuits.js (pas d'import : pas de boucle). Rend les identifiants des tracés qui en portent un. */
export function askPlanes(toC, icao, pl, shown, g, kit) {
  const carry = new Set(),
    dark = !!S.theme?.dark;
  // asked after the labels of the tracks (circuits.js askTraceLabels): a symbol slides, a label does not
  for (const [n, {
      p,
      own,
      at
    }] of drawable(toC, icao, shown).entries()) {
    const sg = p.az === null ? null : g(p.sign),
      r = sg ? Math.max(sg.w, sg.h) / 2 : g('ac-plane')?.h / 2 || 11;
    let rot = 0;
    if (sg) {
      // the azimuth turned into the view: the screen direction of a point 100 m along it (north up or not, Mercator or MapLibre)
      const a = p.az * Math.PI / 180,
        q = toC(p.lat + Math.cos(a) * 9e-4, p.lon + Math.sin(a) * 9e-4 / Math.cos(p.lat * Math.PI / 180));
      rot = Math.atan2(q.y - at.y, q.x - at.x) + Math.PI / 2;
    }
    carry.add(own.id);
    // the relay, 2 Jan 2027 (K3790 at 390: the sign on the corner of the circuit covered « 14L » and « 14 », the numbers held against their threshold): the symbol
    // slides along its own track to the first place the collision pass leaves free (the runway numbers, the arrows and the labels are placed before it); none
    // free, it is silent at this zoom, as a label (the block of the sheet still says it)
    const box = q => ({
        x0: q.x - r,
        y0: q.y - r,
        x1: q.x + r,
        y1: q.y + r,
        cx: q.x,
        cy: q.y
      }),
      req = {
        layer: 'points',
        rank: 'runway',
        key: `acsym:${icao}:${n}`,
        anchor: {
          x: at.x,
          y: at.y
        }
      },
      got = kit.ask(pl, {
        ...req,
        boxes: slidesOf(toC, own, at).map(box)
      });
    if (!got || !Number.isFinite(got.cx)) continue;
    const to = {
        x: got.cx,
        y: got.cy
      },
      sym = {
        x: to.x,
        y: to.y,
        r,
        rot,
        sg,
        sign: p.sign,
        ink: traceInk(own, dark)
      };
    (S.acSyms ||= []).push(sym);
    if (!sg)(S.acHits ||= []).push(sym);
  }
  return carry;
}
/** The slides tried along the track, px from the place of the page (0 first, then each side, nearer first). */
const SLIDE_PX = [0, ...Array.from({
  length: 20
}, (_, k) => [8 * (k + 1), -8 * (k + 1)]).flat()]; // up to 160 px each way: round a small circuit
/** The places of the view SLIDE_PX along the track `own` from its point nearest to `at` (either way, by the sign of each), those past its ends left out. The track
 *  is projected and its nearest point found ONCE per symbol (Sécurisation, 2 Jan 2027: once per slide, 41 times, at the ceiling of 20 000 points). */
function slidesOf(toC, own, at) {
  const line = (own.segments || []).map(sg => sg.map(q => toC(q.lat, q.lon)).filter(q => q && Number.isFinite(q.x) && Number.isFinite(q
    .y)));
  let best = null;
  line.forEach((pts, s) => pts.forEach((q, i) => {
    if (!i) return;
    const a = pts[i - 1],
      vx = q.x - a.x,
      vy = q.y - a.y,
      l2 = vx * vx + vy * vy,
      u = l2 ? Math.max(0, Math.min(1, ((at.x - a.x) * vx + (at.y - a.y) * vy) / l2)) : 0,
      dd = Math.hypot(a.x + vx * u - at.x, a.y + vy * u - at.y);
    if (!best || dd < best.dd) best = {
      s,
      i,
      u,
      dd
    };
  }));
  if (!best) return [at];
  const pts = line[best.s];
  return SLIDE_PX.map(d => d ? walk(pts, best, d) : at).filter(Boolean);
}
/** The point d px along the projected line pts from the place best ({ i, u }: segment pts[i - 1] → pts[i], its fraction), or null past its ends. */
function walk(pts, best, d) {
  let i = best.i,
    a = pts[i - 1],
    b = pts[i],
    left = Math.abs(d),
    x = a.x + (b.x - a.x) * best.u,
    y = a.y + (b.y - a.y) * best.u;
  const fw = d > 0;
  for (;;) {
    const tx = fw ? b.x : a.x,
      ty = fw ? b.y : a.y,
      l = Math.hypot(tx - x, ty - y);
    if (l >= left) return {
      x: x + (tx - x) * left / l,
      y: y + (ty - y) * left / l
    };
    left -= l, x = tx, y = ty;
    i += fw ? 1 : -1;
    if (i < 1 || i >= pts.length) return null;
    a = pts[i - 1], b = pts[i];
  }
}
/** Peint les symboles de ce dessin, par-dessus les traits et les étiquettes : le signe tourné, sans fond (« en transparence, les symboles », 23 déc. 2026), ou le cercle en
 *  tirets, sans fond lui non plus. */
export function paintPlanes(ctx) {
  for (const s of S.acSyms || []) {
    ctx.save();
    ctx.translate(s.x, s.y);
    if (s.sg) {
      ctx.rotate(s.rot);
      ctx.translate(-s.sg.w / 2, -s.sg.h / 2);
      ctx.scale(s.sg.k, s.sg.k);
      ctx.fillStyle = s.ink;
      ctx.fill(s.sg.path, 'evenodd');
      if (s.sg.edge) {
        ctx.lineJoin = 'round';
        ctx.lineWidth = s.sg.edge / s.sg.k;
        ctx.strokeStyle = s.ink;
        ctx.stroke(s.sg.path);
      }
    } else {
      ctx.setLineDash(DASH);
      ctx.lineWidth = 2;
      ctx.strokeStyle = s.ink;
      ctx.beginPath();
      ctx.arc(0, 0, s.r - 1, 0, 2 * Math.PI);
      ctx.stroke();
    }
    ctx.restore();
  }
}
/** Le toucher d'un cercle sous (x, y) : sa phrase (tips.js tipAt), null sinon. */
export function planeTip(x, y) {
  const s = (S.acHits || []).find(h => Math.hypot(h.x - x, h.y - y) <= Math.max(HIT_PX, h.r + 3));
  return s ? [doubtSay(s.sign), ''] : null;
}
/** L'échantillon de la légende : le cercle en tirets, à l'encre du texte. */
export const doubtSwatch = () =>
  '<svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true" style="flex:none;vertical-align:middle"><circle cx="11" cy="11" r="9" fill="none" stroke="currentColor" stroke-width="2" stroke-dasharray="4 3"/></svg>';
