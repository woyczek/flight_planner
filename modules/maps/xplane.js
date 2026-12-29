// V3 maps — les points et les voies lus dans X-Plane pour une zone SANS réseau officiel (l'ergonome, 29 déc. 2026 ; AeroDB 1ae076d89b et 20020c030c :
// `GET /__setup/xplane/net` → { ok, zones: [{ zone, boxes }] } ; `GET /__setup/xplane/net?zone=aa` → { ok, zone, points: [[id, type, lat, lon]], airways:
// [[route, de, lat, lon, vers, lat, lon, bas, haut (en pieds), sens]], truncated? } ou { ok: false, reason }). Le poste seulement : `ctx.launcher`
// est nul sur un appareil du réseau local (frame/INTEGRATION.md § 15.1), rien n'y est demandé. La liste une fois par visite, chaque zone utile une fois par
// visite ; gardé en mémoire seulement, jamais écrit, exporté ni publié. Un point garde `xp: true` : la Carte le dessine dans l'encre atténuée (render.js,
// render_airspace.js) et sa fiche le dit (tips.js, TX.xpSource).

const ROUTE = 'xplane/net',
  ZONE = /^[a-z]{2}$/,
  KINDS = new Set(['FIX', 'VOR', 'NDB']),
  // ce que la Carte garde d'une visite : la liste des zones (une promesse), puis chaque zone lue ; une visite = l'objet S de la Carte (un remontage en fait un neuf)
  VISITS = new WeakMap();

const num = v => typeof v === 'number' && Number.isFinite(v);
const okBox = b => Array.isArray(b) && b.length === 4 && b.every(num) && b[0] <= b[2] && b[1] <= b[3];
/** Vrai si la boîte [ouest, sud, est, nord] croise la vue { w, s, e, n } (la vue peut passer l'antiméridien : ses longitudes dépassent ±180). */
const crosses = (b, v) => b[1] <= v.n && b[3] >= v.s && [-360, 0, 360].some(k => b[0] + k <= v.e && b[2] + k >= v.w);
const inView = (lat, lon, v) => lat >= v.s && lat <= v.n && [-360, 0, 360].some(k => lon + k >= v.w && lon + k <= v.e);

/** Une zone lue, ramenée aux formes de la Carte : balises (VOR, NDB) comme celles d'AeroDB, points (FIX), tronçons { route, a, b, lower, upper (pieds), dir }. */
function shaped(body) {
  const navaids = [],
    points = [],
    airways = [];
  for (const p of Array.isArray(body?.points) ? body.points : []) {
    if (!Array.isArray(p) || typeof p[0] !== 'string' || !KINDS.has(p[1]) || !num(p[2]) || !num(p[3])) continue;
    const it = {
      id: p[0].slice(0, 12),
      lat: p[2],
      lon: p[3],
      xp: true
    };
    if (p[1] === 'FIX') points.push(it);
    else navaids.push({
      ...it,
      kind: p[1],
      name: ''
    });
  }
  for (const w of Array.isArray(body?.airways) ? body.airways : []) {
    if (!Array.isArray(w) || typeof w[0] !== 'string' || ![2, 3, 5, 6].every(i => num(w[i])) || !['F', 'B', 'FB'].includes(w[9])) continue;
    airways.push({
      route: w[0].slice(0, 12),
      a: {
        id: String(w[1] || '').slice(0, 12),
        lat: w[2],
        lon: w[3],
        xp: true // ses bouts aussi : dessinés dans l'encre atténuée (render.js drawFixes)
      },
      b: {
        id: String(w[4] || '').slice(0, 12),
        lat: w[5],
        lon: w[6],
        xp: true
      },
      lower: num(w[7]) ? +w[7] :
      null, // déjà en pieds (tools/xplane_net.py multiplie les centaines de pieds de earth_awy.dat, comme les voies d'AeroDB)
      upper: num(w[8]) ? +w[8] : null,
      dir: w[9],
      xp: true
    });
  }
  return {
    navaids,
    points,
    airways
  };
}

/** La liste des zones servies, une fois par visite : [{ zone, boxes }] (vide : pas de lanceur, coche « personnel » absente, rien de lu, refus). */
function zonesOf(S) {
  const v = VISITS.get(S) || VISITS.set(S, {
    zones: null,
    nets: new Map()
  }).get(S);
  v.zones ||= Promise.resolve(S.ctx?.launcher?.call(ROUTE)).then(r => (r?.ok && Array.isArray(r.zones) ? r.zones : []).filter(z => ZONE
      .test(z?.zone))
    .map(z => ({
      zone: z.zone,
      boxes: (Array.isArray(z.boxes) ? z.boxes : []).filter(okBox)
    })).filter(z => z.boxes.length), () => []);
  return v;
}

/** Ce que X-Plane donne pour les emprises lues par la Carte (`boxes` : [[ouest, sud, est, nord]], celles de la vue ou du couloir de la route, les mêmes que pour la base
 *  officielle, data.js loadData) : { navaids, points, airways, zones } (zones : celles lues qui croisent les emprises), ou null sans lanceur. Une zone qui ne
 *  répond pas `ok` (devenue officielle, coche retirée) ne donne rien et n'est pas redemandée dans la visite. */
export async function xplaneFor(S, boxes) {
  // les emprises de la base sont [ouest, sud, est, nord] (data.js wrapBoxes, corridorBoxes)
  const areas = (boxes || []).filter(okBox).map(b => ({
    w: b[0],
    s: b[1],
    e: b[2],
    n: b[3]
  }));
  if (!S?.ctx?.launcher || !areas.length) return null;
  const v = zonesOf(S),
    near = b => areas.some(a => crosses(b, a)),
    inside = (lat, lon) => areas.some(a => inView(lat, lon, a)),
    useful = (await v.zones).filter(z => z.boxes.some(near));
  const got = await Promise.all(useful.map(z => {
    if (!v.nets.has(z.zone)) v.nets.set(z.zone, Promise.resolve(S.ctx.launcher.call(`${ROUTE}?zone=${z.zone}`)).then(r => r?.ok ? shaped(r) : null,
      () =>
      null));
    return v.nets.get(z.zone).then(n => n && [z.zone, n]);
  }));
  const out = {
    navaids: [],
    points: [],
    airways: [],
    zones: []
  };
  for (const [zone, n] of got.filter(Boolean)) {
    out.zones.push(zone);
    for (const k of ['navaids', 'points']) out[k].push(...n[k].filter(p => inside(p.lat, p.lon)));
    out.airways.push(...n.airways.filter(g => inside(g.a.lat, g.a.lon) || inside(g.b.lat, g.b.lon)));
  }
  return out;
}
