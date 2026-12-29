// V3 fuel — les bornes des niveaux que « Auto » propose (SOG-0056, SOG-0562) : en bas FL030 et la plus haute contrainte d'une procédure
// choisie, en haut le plafond. Sorti de levelAuto de module.js (règle « on extrait ce qu'on touche », SOG-0653), sans changer le
// comportement. Ce fichier ne lit ni n'écrit rien.
//
// API : autoLimits(constraints, ceilFt, terrainFt) → { minFt, maxFt } ; constraints : route.constraints (les niveaux imposés des
//   procédures, une entrée du vol) ; ceilFt : le plafond de l'aéronef (ceilOf de module.js), FL200 sans lui ; terrainFt (SOG-0653) : la
//   plus haute MORA des cases traversées, 0 tant qu'elle n'est pas lue.
//   routeMoraFt(points, mora) → { ft, cells, unknown } : la plus haute MORA des cases d'un degré que la route traverse (chaque case
//   demandée une fois ; mora(lat, lon) : aerodb.mora) ; create(state, refresh) → { floorFt() } : la même, lue une fois par route
//   (state() : l'état du montage de module.js, S — ses points, son aerodb ; refresh() quand elle arrive et qu'« Auto » est en marche).
//   routeLegsMoraFt(points, mora) → la route et ses tronçons, { …routeMoraFt, ids, legs } ; navMora(rows, T, { lang }) → la MORA de chaque ligne d'un plan
//   de navigation (« 2 500 », « ≥ 8 350 », null), celle du brief et de la Carte.
//   climbTo(lim, on, levelFt) → { h } | null : le niveau où « Auto » monte quand le relief est au-dessus de toute la série chiffrée.
//   Le plancher des propositions de la décision du niveau (l'ergonome, 23 déc. 2026 : sécurité du vol) : le même, minFt d'autoLimits —
//   levels.js n'y propose jamais rien dessous (o.floorFt) ; floorWord(ft, tt) → « Minimum : FL044 » ; floorSvg(D, x, y0, y1, tt) → son
//   trait et son mot sur la courbe ('' hors du dessin) ; floorLine(constraints, terrainFt, levelFt, tt) → « Minimum : FL… » quand le niveau
//   du vol, choisi à la main, est dessous (pris, jamais refusé, jamais tu), '' sinon.

/** Les bornes : en bas le plus haut de FL030 et des contraintes des procédures choisies ; en haut le plafond (SOG-0562 : le plus bas de
 *  celui de la fiche et de celui du modèle), FL200 sans plafond. */
export function autoLimits(constraints, ceilFt, terrainFt = 0) {
  const cons = Object.values(constraints || {}).map(Number).filter(v => v > 0);
  return {
    // SOG-0653 (l'ergonome, 26/11) : jamais sous le relief de la route — la plus haute MORA des cases traversées ; les candidats d'« Auto »
    // sont des niveaux entiers (en milliers de pieds) au moins égaux : le plancher est relevé au niveau de la parité par eux
    minFt: Math.max(3000, ...cons, +terrainFt > 0 ? +terrainFt : 0),
    maxFt: ceilFt ?? 20000
  };
}

export const TX = {
  // SOG-0653 : le relief de la route au-dessus du plafond — aucun niveau n'est proposé, et c'est dit (français seul, SOG-0680)
  overCeil: ['Relief de la route (MORA {m} ft) au-dessus du plafond (FL{c}) : aucun niveau proposé.',
    'Terrain along the route (MORA {m} ft) above the ceiling (FL{c}): no level suggested.',
    'Gelände der Route (MORA {m} ft) über der Obergrenze (FL{c}): keine Flugfläche vorgeschlagen.',
    'Relieve de la ruta (MORA {m} ft) por encima del techo (FL{c}): ningún nivel propuesto.'
  ],
  // l'ergonome, 23 déc. 2026 : le plancher dit sur la courbe et sous le champ Niveau, aucun autre mot
  min: ['Minimum : {fl}', 'Minimum: {fl}', 'Minimum: {fl}', 'Mínimo: {fl}']
};

/** « Minimum : FL044 » : le niveau rond au-dessus du plancher (une MORA de 4 350 ft dit FL044). */
export const floorWord = (ft, tt) => tt(TX.min, {
  fl: `FL${String(Math.ceil(ft / 100)).padStart(3, '0')}`
});

/** Le trait du plancher (D.floor, decisionSeries) sur la décision du niveau, à la manière de celui du plafond, son mot en haut ; '' hors
 *  du dessin. x : le niveau en abscisse ; y0, y1 : le haut et le bas du tracé. */
export function floorSvg(D, x, y0, y1, tt) {
  const f = +D?.floor;
  if (!(f > 0) || f >= D.xmax) return '';
  const cx = x(f).toFixed(1),
    right = f > D.xmax * .7; // près du bord droit, le mot se range à gauche du trait
  return `<line x1="${cx}" x2="${cx}" y1="${y0}" y2="${y1}" class="fu-ceil" data-floor="${Math.round(f)}"/><text x="${right ? +cx - 3 : +cx +
    3}" y="${y0 - 6}" text-anchor="${right ? 'end' : 'start'}" class="fu-floor">${floorWord(f, tt)}</text>`;
}

/** La ligne sous le champ Niveau : le niveau du vol sous le plancher (voir l'en-tête), '' sinon. */
export function floorLine(constraints, terrainFt, levelFt, tt) {
  const f = autoLimits(constraints, null, terrainFt).minFt;
  return levelFt > 0 && levelFt < f ? floorWord(f, tt) : '';
}

/** SOG-0653 (cas F333) : la série que « Auto » lit est chiffrée autour du niveau du vol (FL030 : jusqu'au FL080) — un relief plus haut
 *  qu'elle ne laisse aucun candidat. on : « Auto » en marche, une série chiffrée et aucun candidat. Le niveau monte alors au premier
 *  millier au-dessus du plancher (sous le plafond) ; la série suivante est chiffrée autour de lui, et « Auto » y choisit. null sinon. */
export function climbTo(lim, on, levelFt) {
  const h = Math.ceil(lim.minFt / 1000) * 1000;
  return on && lim.minFt > (+levelFt || 0) && h <= lim.maxFt ? {
    h
  } : null;
}

/** SOG-0653 : la phrase d'un plancher du relief au-dessus du plafond (« Auto » n'a alors aucun candidat), { main } pour la ligne sous le
 *  champ Niveau, ou null. */
export function overCeilWhy(lim, terrainFt, tt) {
  return +terrainFt > 0 && lim.minFt === +terrainFt && lim.minFt > lim.maxFt ? {
    main: tt(TX.overCeil, {
      m: String(Math.round(+terrainFt)),
      c: String(Math.floor(lim.maxFt / 100)).padStart(3, '0')
    })
  } : null;
}

/** SOG-0653 : le pas d'échantillonnage d'un tronçon (degrés) — moins d'un quart de case : aucune case traversée n'est sautée en coin ; et
 *  le nombre de cases lues au plus (une route transatlantique en traverse une centaine). */
const STEP_DEG = 0.2,
  MAX_CELLS = 400;

/** SOG-0653 : les cases d'un degré qu'une route traverse (le tracé point à point, échantillonné), chacune une fois, dans l'ordre. */
export function cellsOf(points) {
  const pts = (Array.isArray(points) ? points : []).filter(p => Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon)),
    seen = new Map();
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1],
      b = pts[i],
      n = Math.max(1, Math.ceil(Math.max(Math.abs(+b.lat - +a.lat), Math.abs(+b.lon - +a.lon)) / STEP_DEG));
    for (let k = 0; k <= n && seen.size < MAX_CELLS; k++) {
      const lat = +a.lat + (+b.lat - +a.lat) * k / n,
        lon = +a.lon + (+b.lon - +a.lon) * k / n,
        key = `${Math.floor(lat)}|${Math.floor(lon)}`;
      if (!seen.has(key)) seen.set(key, {
        lat: Math.floor(lat) + .5,
        lon: Math.floor(lon) + .5
      });
    }
  }
  return [...seen.values()];
}

/** SOG-0653 : la plus haute MORA (ft) des cases que la route traverse ; une case sans MORA connue est comptée (unknown), jamais un 0. */
export async function routeMoraFt(points, mora) {
  const cells = cellsOf(points),
    vals = await Promise.all(cells.map(c => Promise.resolve().then(() => mora(c.lat, c.lon)).catch(() => null)));
  let ft = 0,
    unknown = 0;
  for (const v of vals)
    if (Number.isFinite(+v) && +v > 0 && v !== null) ft = Math.max(ft, Math.min(+v, 60000));
    else unknown++;
  return {
    ft,
    cells: cells.length,
    unknown
  };
}

/** La route ENTIÈRE puis chacun de ses tronçons, paire de points par paire, à la même lecture (routeMoraFt ; les cases déjà en mémoire) : { ft, cells,
 *  unknown, ids, legs } — la colonne « MORA ft » d'un plan de navigation, celui du brief (brief_ctl.js) et celui de la Carte (nav_view.js) : UNE lecture. */
export async function routeLegsMoraFt(points, mora) {
  const pts = (Array.isArray(points) ? points : []).filter(p => Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon)),
    [v, ...legs] = await Promise.all([routeMoraFt(pts, mora), ...pts.slice(1).map((b, i) => routeMoraFt([pts[i], b], mora))]);
  return {
    ...v,
    ids: pts.map(p => String(p.id || '')),
    legs
  };
}

/** La MORA de chaque ligne d'un plan de navigation (rows de nav_plan.js ; T : routeLegsMoraFt) : une ligne « point » prend le plus haut des tronçons depuis le
 *  point précédent du plan jusqu'au sien, retrouvé par son nom dans l'ordre du chemin ; un TOC ou un TOD prend celle du tronçon qui le contient (la ligne « point »
 *  suivante). Un tronçon lu en partie : « ≥ » ; rien de lu : null (« — »), jamais une valeur supposée. Un nom qu'on ne retrouve pas est entre le dernier point
 *  retrouvé et le suivant : il prend le plus haut des tronçons entre eux (la valeur prudente). lang : les chiffres groupés à la façon de la langue. */
export function navMora(rows, T, h) {
  const out = rows.map(() => null);
  if (!T || !Array.isArray(T.legs) || !Array.isArray(T.ids)) return out;
  let at = 0,
    from = 0;
  rows.forEach((r, i) => {
    if (r.kind && r.kind !== 'point') return;
    const j = T.ids.indexOf(String(r.to || ''), at + 1);
    if (j < 0) return;
    const legs = T.legs.slice(at, j),
      ft = Math.max(0, ...legs.map(l => +l?.ft || 0)),
      txt = ft > 0 ? `${legs.some(l => !l || l.unknown > 0) ? '≥ ' : ''}${Math.round(ft).toLocaleString(h?.lang)}` : null;
    for (let k = from; k <= i; k++) out[k] = txt;
    at = j;
    from = i + 1;
  });
  return out;
}

/** SOG-0653 : le plancher du relief d'une route, lu une fois par route (ses points, à 1/1000 de degré) ; 0 tant qu'il n'est pas lu, puis
 *  host.changed() quand il arrive (le dessin suivant le prend). */
export function create(state, refresh) {
  const host = {
    points: () => state()?.flight?.route?.points,
    mora: (lat, lon) => state()?.ctx?.aerodb?.mora?.(lat, lon) ?? null,
    // arrivé, « Auto » choisit à nouveau (ses essais remis à zéro) ; rien hors d'« Auto »
    changed: () => {
      const S = state();
      if (!S?.flight?.level?.auto) return;
      S.autoTries = 0;
      refresh();
    }
  };
  let key = null,
    ft = 0;
  return {
    floorFt() {
      const pts = host.points() || [],
        k = pts.map(p => `${(+p.lat).toFixed(3)},${(+p.lon).toFixed(3)}`).join(';');
      if (k !== key) {
        key = k;
        ft = 0;
        routeMoraFt(pts, host.mora).then(r => {
          if (key !== k || !(r.ft > 0)) return;
          ft = r.ft;
          host.changed();
        }, () => {});
      }
      return ft;
    }
  };
}
