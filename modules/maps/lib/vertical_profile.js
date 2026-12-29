// SOURCE DE LA V3 de la coupe verticale (l'ergonome, 29 déc. 2026) : les corrections se font ici, une seule fois. L'original de
// shared/carto/vertical_profile.js appartient aux écrans V2 et part avec eux ; il n'est plus touché d'ici là (aucun fichier de frame/ ni de
// modules/ ne le lit : frame/lib/device_reset.js ne le nomme que dans sa liste DEBT, une liste de fichiers, jamais chargée).
// Profil vertical (coupe) le long d'un cheminement : relief, obstacles, espaces aériens traversés
// (plancher → plafond, planchers ASFC suivant le relief), points du cheminement et altitude prévue.
// Partagé par le studio cartographique et le planificateur de performances : sélection des espaces
// d'un profil d'affichage, noms des points (brief, aérodromes, balises, points RNAV, radiale /
// distance), relief (tuiles Terrarium), lecture de la base SIA mémorisée par le studio.
// Exposé : window.SiaProfile = { parseRoute, build, draw, zones, selectAirspaces, resolver,
// destination, terrainSampler, loadStudio, opt, normalizeCoords, coordHelper… }.
(() => {
  const NM = 1852,
    FT = 3.28084,
    R_NM =
    3440.065, // COPIE de R_NM de frame/lib/geo.js (script classique : pas d'import), le rayon unique de la suite — celui du moteur de routes
    R = R_NM * NM, // en mètres
    rad = d => d * Math.PI / 180;
  /** Distance (NM) entre deux points (grand cercle). */
  const dist = (a, b) => {
    const dLat = rad(b.lat - a.lat),
      dLon = rad(b.lon - a.lon),
      h = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
  };
  /** Longueur (m) d'un tronçon : la loxodromie dans la Carte V3 (MapsRender.rhumbNm : la distance du devis, SOG-0243), le grand cercle là où elle n'est pas chargée (pages de la V2). */
  const legDist = (a, b) => window.MapsRender?.rhumbNm ? window.MapsRender.rhumbNm(a, b) * NM : dist(a, b);
  /** Point interpolé entre a et b (fraction t) : sur la loxodromie du tronçon dans la Carte V3 (MapsRender.rhumbAt, le chemin du trait : SOG-0243) ;
   *  droit en degrés seulement là où la Carte n'est pas chargée (les pages de la V2, qui gardent leur copie). */
  const lerp = (a, b, t) => window.MapsRender?.rhumbAt ? window.MapsRender.rhumbAt(a, b, t) : {
    lat: a.lat + (b.lat - a.lat) * t,
    lon: a.lon + (b.lon - a.lon) * t
  };

  // Groupe vitesse / niveau du plan de vol OACI (case 15) : vitesse N (nœuds), K (km/h), M (Mach,
  // centièmes) ; niveau F (niveau de vol), A (altitude, centaines de ft), S (niveau métrique) ou
  // M (altitude métrique), en dizaines de mètres. Ex. N0450F350 = 450 kt au FL 350.
  function speedLevel(t) {
    const m = /^([NKM])(\d{3,4})([FASM])(\d{3,4})$/.exec(String(t).toUpperCase().trim());
    if (!m) return null;
    const v = +m[2],
      n = +m[4],
      kt = m[1] === 'N' ? v : m[1] === 'K' ? v / 1.852 : v / 100 * 573;
    const ft = m[3] === 'F' || m[3] === 'A' ? n * 100 : n * 10 * FT;
    return {
      ft: Math.round(ft),
      kt: Math.round(kt),
      code: m[0],
      label: m[3] === 'F' ? `FL${m[4].slice(-3)}` : m[3] === 'A' ? `${n * 100} ft` : `${n * 10} m`
    };
  }
  /** Coordonnée de plan de vol OACI (4830N00210E, 48N002E…) → { lat, lon } ; null sinon. */
  const icaoCoord = t => {
    // degrés, minutes, secondes facultatives (« 4830N00210E », « 483012N0021045E »)
    const m = /^(\d{2})(?:(\d{2})(\d{2})?)?([NS])(\d{3})(?:(\d{2})(\d{2})?)?([EW])$/.exec(t);
    if (!m) return null;
    const lat = (+m[1] + (+m[2] || 0) / 60 + (+m[3] || 0) / 3600) * (m[4] === 'S' ? -1 : 1),
      lon = (+m[5] + (+m[6] || 0) / 60 + (+m[7] || 0) / 3600) * (m[8] === 'W' ? -1 : 1);
    return {
      name: t,
      lat,
      lon
    };
  };

  // Deux écritures :
  // - liste (virgules, points-virgules ou lignes) : « LFOT, SIMIP/3000, TARGET/FL65, 46.5 1.4, LFOT » —
  //   point de la mission, aérodrome, balise, point RNAV, « lat lon » ou « NOM lat lon » ; « /3000 » ou
  //   « /FL65 » = altitude à atteindre au point ; « /N0450F350 » ou un groupe seul après le point =
  //   niveau de croisière à partir de ce point ; « VFR » = pas de niveau ;
  //   un niveau seul entre deux points (« FL105 », « 5500 ft ») = montée ou descente vers ce niveau à
  //   partir du point précédent (au départ s'il est en tête) ;
  // - case 15 du plan de vol (séparée par des espaces) : « LFBO N0450F350 DCT TOU UN460 NTS/N0440F370
  //   LFRN » — DCT et SID / STAR sautés, coordonnées « 4630N00130E » ; voie aérienne entre deux points (« TOU UN460
  //   NTS ») suivie point par point si la base SIA la connaît (resolve.airways), sinon tracé direct ;
  // - « /A035 » ou « /F065 » après un point : altitude (ft / 100) ou niveau à atteindre au point.
  // Chaque point porte ti : rang de son jeton dans le texte (points d'une voie aérienne : via = voie, awy = true).
  // resolve(nom) → {name, lat, lon} ou null.
  function parseRoute(text, resolve) {
    const src = String(text || '').trim(),
      item15 = !/[,;\n]/.test(src) && /\s/.test(src);
    const tokens = item15 ? src.split(/\s+/) : src.split(/[,;\n]+/).map(x => x.trim()).filter(Boolean);
    const out = [],
      unknown = [];
    let pending = null,
      airway = null; // voie aérienne en attente de son point de sortie : { route, ti }
    const awySegs = resolve?.airways || [];
    /** Points d'une voie aérienne entre a et b (exclus) : chemin le long de ses segments ; [] si inconnu. */
    const alongAirway = (route, a, b) => {
      const segs = awySegs.filter(g => g.route === route);
      if (!segs.length) return null;
      const key = p => `${(+p.lat).toFixed(4)},${(+p.lon).toFixed(4)}`,
        nodes = new Map(),
        adj = new Map();
      for (const g of segs)
        for (const [x, y] of [
            [g.a, g.b],
            [g.b, g.a]
          ]) {
          nodes.set(key(x), x);
          if (!adj.has(key(x))) adj.set(key(x), []);
          adj.get(key(x)).push(key(y));
        }
      const nearest = p => {
        let best = null,
          d = Infinity;
        for (const [k, n] of nodes) {
          const e = dist(p, n);
          if (e < d) {
            d = e;
            best = k;
          }
        }
        return d <= 2 * NM ? best : null;
      };
      const s = nearest(a),
        t = nearest(b);
      if (!s || !t) return null;
      const prev = new Map([
          [s, null]
        ]),
        queue = [s];
      while (queue.length) {
        const k = queue.shift();
        if (k === t) break;
        for (const n of adj.get(k) || [])
          if (!prev.has(n)) {
            prev.set(n, k);
            queue.push(n);
          }
      }
      if (!prev.has(t)) return null;
      const path = [];
      for (let k = prev.get(t); k && k !== s; k = prev.get(k)) path.unshift(nodes.get(k));
      return path;
    };
    /** Groupe vitesse / niveau de la route (N0450F350…) appliqué aux points suivants. */
    const setLevel = lvl => {
      if (out.length) out[out.length - 1].lvl = lvl;
      else pending = lvl;
    };
    for (const [ti, raw] of tokens.entries()) {
      const up = raw.toUpperCase();
      if (up === 'DCT') {
        airway = null;
        continue;
      }
      if (up === 'VFR' || up === 'IFR') {
        if (up === 'VFR') setLevel({
          vfr: true
        });
        continue;
      }
      // niveau seul : « FL105 », « 5500 ft » (sans vitesse)
      const bare = /^(?:FL\s*(\d{2,3})|(\d{3,5})\s*FT)$/.exec(up);
      if (bare) {
        setLevel(bare[1] ? {
          ft: +bare[1] * 100,
          label: `FL${bare[1].padStart(3, '0')}`
        } : {
          ft: +bare[2],
          label: `${+bare[2]} ft`
        });
        continue;
      }
      const group = speedLevel(up);
      if (group) {
        setLevel(group);
        continue;
      }
      const [spec, altRaw] = raw.split('/').map(x => x.trim());
      let alt = null,
        lvl = null;
      if (altRaw) {
        const g = speedLevel(altRaw);
        if (g) lvl = g;
        else if (/^VFR$/i.test(altRaw)) lvl = {
          vfr: true
        };
        else {
          const m = /^(FL)?\s*(\d+)/i.exec(altRaw),
            h = /^([AF])(\d{3})$/i.exec(altRaw);
          if (h) alt = +h[2] * 100;
          else if (m) alt = m[1] ? +m[2] * 100 : +m[2];
        }
      }
      const c = /^(?:(\S*[A-Za-z]\S*)\s+)?(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)$/.exec(spec);
      const p = c ? {
        name: c[1] || spec,
        lat: +c[2],
        lon: +c[3]
      } : icaoCoord(spec.toUpperCase()) || resolve(spec);
      if (p && Number.isFinite(p.lat) && Number.isFinite(p.lon)) {
        // voie aérienne en attente : ses points entre le point précédent et celui-ci
        if (airway && out.length)
          for (const q of alongAirway(airway.route, out[out.length - 1], p) || []) out.push({
            name: q.id || '',
            lat: q.lat,
            lon: q.lon,
            alt: null,
            lvl: null,
            ti: airway.ti,
            via: airway.route,
            awy: true
          });
        out.push({
          ...p,
          alt,
          lvl: lvl || pending,
          ti,
          ...(airway ? {
            via: airway.route
          } : {})
        });
        pending = null;
        airway = null;
      } else if (item15 && (/^[A-Z]{1,2}\d{1,4}[A-Z]?$/.test(up) || /^[A-Z]{2,5}\d[A-Z]$/.test(up))) {
        airway = awySegs.some(g => g.route === up) ? {
          route: up,
          ti
        } : null;
        continue;
      } // voie aérienne, SID / STAR
      else unknown.push(spec);
    }
    return {
      points: out,
      unknown
    };
  }

  // Trajectoire verticale prévue : niveau en vigueur (groupe vitesse / niveau à partir d'un point,
  // « /altitude » = altitude à atteindre au point puis conservée), montée selon le modèle de l'appareil
  // (climb.at(h) → vario et TAS, shared/flight_performance_model.js) ou à taux constant, descente au taux
  // recommandé (pente = taux × 60 / vitesse) ; départ et arrivée au sol (ou à l'altitude donnée pour
  // ces points) ; VFR = pas de niveau (pas de tracé). TOC / TOD : début et fin du palier le plus haut.
  function planPath(samples, marks, total, {
    climb,
    descent
  }) {
    // pente de montée (ft par mètre) : modèle d'appareil (vario et TAS selon l'altitude) ou taux constants
    const gcAt = climb.at ? h => {
        const c = climb.at(h);
        return c.roc > 0 && c.tas > 0 ? c.roc * 60 / c.tas / NM : 0;
      } : () => climb.fpm * 60 / climb.kt / NM,
      gd = descent.fpm * 60 / descent.kt / NM;
    const seg = [];
    let level = null,
      any = false;
    for (let k = 0; k < marks.length - 1; k++) {
      const m = marks[k],
        next = marks[k + 1];
      if (m.lvl) level = m.lvl.vfr ? null : m.lvl.ft;
      const target = Number.isFinite(next.alt) ? next.alt : level;
      seg.push({
        from: m.s,
        to: next.s,
        target
      });
      if (target != null) any = true;
      if (Number.isFinite(next.alt) && !next.lvl) level = next.alt;
    }
    if (!any) return null;
    const first = marks[0],
      last = marks[marks.length - 1],
      n = samples.length - 1;
    const start = Number.isFinite(first.alt) ? first.alt : samples[0].center,
      end = Number.isFinite(last.alt) ? last.alt : samples[n].center;
    const alt = [];
    let a = start,
      k = 0;
    for (let i = 0; i <= n; i++) {
      const q = samples[i];
      while (k < seg.length - 1 && q.s > seg[k].to + 1e-6) k++;
      const t = seg[k].target,
        ds = i ? q.s - samples[i - 1].s : 0;
      if (t == null) {
        alt.push(null);
        continue;
      }
      if (t > a) a = Math.min(t, a + gcAt(a) * ds);
      else if (t < a) a = Math.max(t, a - gd * ds);
      alt.push(Math.min(a, end + gd * (total - q.s)));
    }
    // TOC = fin de la première montée, TOD = début de la descente finale (paliers intermédiaires possibles)
    const vals = alt.filter(v => v != null),
      top = Math.max(...vals),
      eps = 1;
    let iToc = alt.findIndex(v => v != null);
    while (iToc < n && alt[iToc + 1] != null && alt[iToc + 1] > alt[iToc] + eps / 10) iToc++;
    let iTod = n;
    while (iTod > 0 && alt[iTod - 1] != null && alt[iTod - 1] > alt[iTod] + eps / 10) iTod--;
    if (iTod < iToc) iTod = iToc;
    // paliers (≥ 2 % du trajet) pour les libellés de niveau
    const levels = [];
    let run = 0;
    for (let i = 1; i <= n + 1; i++) {
      if (i <= n && alt[i] != null && alt[i - 1] != null && Math.abs(alt[i] - alt[i - 1]) < eps) continue;
      if (alt[run] != null && samples[Math.min(i, n)].s - samples[run].s > total * .02 && alt[run] > start + 100) levels.push({
        s: (samples[run].s + samples[Math.min(i - 1, n)].s) / 2,
        alt: alt[run]
      });
      run = i;
    }
    return {
      alt,
      toc: {
        s: samples[iToc].s,
        alt: alt[iToc]
      },
      tod: {
        s: samples[iTod].s,
        alt: alt[iTod]
      },
      top,
      levels,
      climb,
      descent
    };
  }

  // V3 maps (SOG-0063) : boîte englobante d'un anneau, calculée une fois ; un point hors de la boîte n'est jamais dans l'anneau
  // (règle pair-impair : un anneau fermé est coupé un nombre pair de fois par toute demi-droite qui en part)
  const ringBoxes = new WeakMap();
  const ringBox = ring => {
    let b = ringBoxes.get(ring);
    if (!b) {
      b = {
        s: Infinity,
        n: -Infinity,
        w: Infinity,
        e: -Infinity
      };
      for (const [la, lo] of ring) {
        if (la < b.s) b.s = la;
        if (la > b.n) b.n = la;
        if (lo < b.w) b.w = lo;
        if (lo > b.e) b.e = lo;
      }
      ringBoxes.set(ring, b);
    }
    return b;
  };
  /** Vrai si le point est dans l'anneau (règle pair-impair). */
  const inRing = (lat, lon, ring) => {
    let c = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [yi, xi] = ring[i], [yj, xj] = ring[j];
      if ((yi > lat) !== (yj > lat) && lon < (xj - xi) * (lat - yi) / (yj - yi) + xi) c = !c;
    }
    return c;
  };
  /** SOG-0800 (la méthode de BUGS, shared/carto/vertical_profile.js) : vrai si le côté (y0, x0) → (y1, x1) entre dans la boîte — découpage
   *  de Liang-Barsky, bords compris. */
  const sideEnters = (box, y0, x0, y1, x1) => {
    let t0 = 0,
      t1 = 1;
    const clip = (p, q) => {
      if (!p) return q >= 0;
      if (p < 0) t0 = Math.max(t0, q / p);
      else t1 = Math.min(t1, q / p);
      return t0 <= t1;
    };
    return clip(x0 - x1, x0 - box.w) && clip(x1 - x0, box.e - x0) && clip(y0 - y1, y0 - box.s) && clip(y1 - y0, box.n - y0);
  };
  /** SOG-0800 : un anneau et la boîte de la route — '' (rien en commun), 'part' (son contour la coupe), 'all' (il la contient). Avant, un
   *  anneau n'était lu que si l'un de ses SOMMETS était dans la boîte : un grand espace autour d'une route courte manquait à la coupe. */
  const ringOnBox = (ring, box) => {
    const b = ringBox(ring);
    if (b.s > box.n || b.n < box.s || b.w > box.e || b.e < box.w) return '';
    // à cheval sur l'antiméridien (cadre de plus de 180°) : la règle d'avant, un sommet dans la boîte (sans elle, il couvrirait l'Europe)
    if (b.e - b.w > 180) return ring.some(([la, lo]) => la > box.s && la < box.n && lo > box.w && lo < box.e) ? 'part' : '';
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++)
      if (sideEnters(box, ring[j][0], ring[j][1], ring[i][0], ring[i][1])) return 'part';
    return inRing(box.s, box.w, ring) ? 'all' : '';
  };
  // la dernière réponse : mêmes espaces (le même tableau), même cheminement → mêmes intervalles
  let crossMemo = null;
  /** Espaces traversés : [[espace, premier échantillon, dernier échantillon]…] (intervalles d'échantillons à l'intérieur d'un anneau). */
  async function crossings(airspaces, samples, n, box, points) {
    const sig = `${n}|${points.map(p => `${p.lat},${p.lon}`).join(';')}`;
    if (crossMemo && crossMemo.airspaces === airspaces && crossMemo.sig === sig) return crossMemo.list;
    const list = [];
    // un anneau qui contient la boîte contient tout le chemin seulement si chaque échantillon y est (la loxodromie, rhumbAt, peut en sortir
    // près de l'antiméridien) : sinon, le test échantillon par échantillon
    const allIn = samples.every(q => q.lat >= box.s && q.lat <= box.n && q.lon >= box.w && q.lon <= box.e);
    let t0 = performance.now();
    for (const a of airspaces) {
      const on = (a.rings || []).filter(r => r.length >= 3).map(r => [r, ringOnBox(r, box)]).filter(([, k]) => k),
        rings = on.map(([r]) => r),
        whole = allIn && on.some(([, k]) => k === 'all');
      if (!rings.length) continue;
      const bx = rings.map(ringBox);
      let start = -1;
      for (let i = 0; i <= n + 1; i++) {
        let inside = false;
        if (i <= n && whole) inside = true;
        else if (i <= n) {
          const q = samples[i];
          for (let k = 0; k < rings.length && !inside; k++) {
            const b = bx[k];
            inside = q.lat >= b.s && q.lat <= b.n && q.lon >= b.w && q.lon <= b.e && inRing(q.lat, q.lon, rings[k]);
          }
        }
        if (inside && start < 0) start = i;
        if (!inside && start >= 0) {
          list.push([a, start, i - 1]);
          start = -1;
        }
      }
      if (performance.now() - t0 > 12) { // un long calcul rend la main : l'écran et les gestes restent vivants
        await new Promise(r => setTimeout(r, 0));
        t0 = performance.now();
      }
    }
    crossMemo = {
      airspaces,
      sig,
      list
    };
    return list;
  }
  // Échantillonnage : ~4 points par NM (100 à 800), relief = maximum sur la ligne et ± corridorM de part
  // et d'autre ; elevation(lat, lon) → mètres (promesse). Obstacles à moins de corridorNm du trajet.
  async function build({
    points,
    elevation,
    airspaces = [],
    obstacles = [],
    corridorM = 1000,
    corridorNm = 1,
    climb = {
      fpm: 1000,
      kt: 140
    },
    descent = {
      fpm: 800,
      kt: 160
    }
  }) {
    if (points.length < 2) throw Error('Cheminement : au moins deux points.');
    const legs = [];
    let total = 0;
    for (let i = 1; i < points.length; i++) {
      const d = legDist(points[i - 1], points[i]);
      legs.push({
        a: points[i - 1],
        b: points[i],
        from: total,
        d
      });
      total += d;
    }
    if (!total) throw Error('Cheminement de longueur nulle.');
    const n = Math.max(100, Math.min(800, Math.round(total / NM * 4))),
      samples = [];
    for (let i = 0; i <= n; i++) {
      const s = total * i / n,
        leg = legs.find(l => s <= l.from + l.d + 1e-6) || legs[legs.length - 1],
        t = leg.d ? (s - leg.from) / leg.d : 0,
        p = lerp(leg.a, leg.b, t);
      // décalage latéral perpendiculaire à la route à cet endroit (approximation locale plane)
      const k = Math.cos(rad(p.lat)),
        q0 = lerp(leg.a, leg.b, Math.max(0, t - .001)),
        q1 = lerp(leg.a, leg.b, Math.min(1, t + .001)),
        dx = (q1.lon - q0.lon) * k,
        dy = q1.lat - q0.lat,
        len = Math.hypot(dx, dy) || 1,
        off = corridorM / 111320;
      const side = [{
        lat: p.lat + dx / len * off,
        lon: p.lon - dy / len * off / k
      }, {
        lat: p.lat - dx / len * off,
        lon: p.lon + dy / len * off / k
      }];
      samples.push({
        s,
        ...p,
        side
      });
    }
    await Promise.all(samples.map(async q => {
      const h = await Promise.all([q, ...q.side].map(x => elevation(x.lat, x.lon).catch(() => NaN)));
      q.terrain = Math.max(0, ...h.filter(Number.isFinite)) * FT;
      q.center = (Number.isFinite(h[0]) ? h[0] : 0) * FT;
    }));
    // espaces traversés : intervalles d'échantillons à l'intérieur d'un anneau
    const box = {
      s: Math.min(...points.map(p => p.lat)) - .5,
      n: Math.max(...points.map(p => p.lat)) + .5,
      w: Math.min(...points.map(p => p.lon)) - .7,
      e: Math.max(...points.map(p => p.lon)) + .7
    };
    // V3 maps (SOG-0063) : le calcul des espaces traversés est gardé d'une construction à l'autre (la coupe se construit deux fois,
    // sans puis avec le relief : les intervalles d'échantillons ne dépendent pas du relief) et ne teste un échantillon que dans la
    // boîte de l'anneau ; il rend la main à la boucle d'événements quand il dure (la page ne se fige plus)
    const crossed = (await crossings(airspaces, samples, n, box, points)).map(([a, i0, i1]) => ({
      a,
      i0,
      i1
    }));
    // obstacles proches : distance au segment le plus proche (approximation plane locale)
    const near = [];
    for (const o of obstacles) {
      if (o.lat < box.s || o.lat > box.n || o.lon < box.w || o.lon > box.e) continue;
      for (const l of legs) {
        const k = Math.cos(rad(o.lat)),
          ax = l.a.lon * k,
          ay = l.a.lat,
          bx = l.b.lon * k,
          by = l.b.lat,
          px = o.lon * k,
          py = o.lat;
        const t = Math.max(0, Math.min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / (((bx - ax) ** 2 + (by - ay) ** 2) || 1)));
        const dm = Math.hypot(px - (ax + (bx - ax) * t), py - (ay + (by - ay) * t)) * 111320;
        if (dm <= corridorNm * NM) {
          near.push({
            ...o,
            s: l.from + l.d * t
          });
          break;
        }
      }
    }
    const marks = [0, ...legs.map(l => l.from + l.d)].map((s, i) => ({
      s,
      name: points[i].name,
      alt: points[i].alt,
      lvl: points[i].lvl,
      ti: points[i].ti,
      awy: !!points[i].awy,
      lat: points[i].lat,
      lon: points[i].lon,
      // SOG-0760 (d) : un point de la SID ou de la STAR du vol (proc), son rôle et sa contrainte dessinée : ses noms viennent après ceux de la route
      ...(points[i].proc ? {
        proc: points[i].proc,
        role: points[i].role,
        cons: !!points[i].cons
      } : {})
    }));
    const ok = r => r?.at ? r : r && +r.fpm > 0 && +r.kt > 0 ? {
      fpm: Math.abs(+r.fpm),
      kt: +r.kt
    } : null;
    const plan = planPath(samples, marks, total, {
      climb: ok(climb) || {
        fpm: 1000,
        kt: 140
      },
      descent: ok(descent) || {
        fpm: 800,
        kt: 160
      }
    });
    return {
      total,
      samples,
      crossed,
      obstacles: near,
      marks,
      plan
    };
  }

  const COLORS = {
    R: '#d32f2f',
    P: '#b71c1c',
    D: '#ef6c00',
    TRA: '#ef6c00',
    CTR: '#1565c0',
    TMA: '#1565c0',
    CTA: '#3949ab',
    SIV: '#2e7d32',
    AWY: '#3949ab',
    RMZ: '#555',
    TMZ: '#555'
  };
  // le trait du plafond de l'aéronef (SOG-0722) : plus soutenu que la grille (#e3e8ec), plus discret que le trait du vol
  const CEIL_COLOR = '#9aa5b1';
  // Coupe : axe des distances (NM) et des altitudes (ft AMSL), espaces derrière le relief, puis
  // obstacles, points et altitude prévue ; libellés d'espaces sans recouvrement.
  function draw(ctx, data, {
    W,
    H,
    ceiling = 0,
    floor = 0,
    reach = 0, // SOG-0694 : l'altitude que le glisser d'un palier atteint : l'échelle monte au moins jusque-là
    levelFt = 0, // SOG-0694 : le niveau de croisière du vol : l'échelle monte au moins jusqu'à lui, plus une marge
    ceilFt =
    0, // SOG-0694 : la limite de l'aéronef (SOG-0674 : le plafond déclaré ou la limite de montée calculée, la plus basse) : tracée à sa hauteur si elle tombe dans l'échelle (qui suit le vol, jamais elle), sinon dite au bord haut
    ceilText =
    '', // SOG-0694 : ses mots (« Plafond : FL410 », « Limite de montée calculée : FL121 »), écrits par l'appelant ; sans eux, rien n'est dit ni tracé
    lines = [], // V3 maps (l'ergonome, 30/12) : le profil réduit au-dessus du plafond, [{ ft, text, kind: 'limit' | 'level' }] — tiretés, nommés dans le cadre
    scale = 1,
    limitFt,
    title = '',
    select = null, // V3 maps (ajout, sans effet par défaut) : l'espace choisi (l'enregistrement), surligné
    abbrev = false,
    limits = true, // altitudes (plancher – plafond) sous le nom des espaces (profil d'affichage : zoneLimitsShow)
    // V3 maps (ajout, sans effet par défaut) : strictLabels — les espaces où entre la trajectoire prévue passent d'abord,
    // un libellé ne se pose que contre sa bande, et sans place libre il n'est pas posé : compté dans geo.skipped et
    // résumé en « +n » en haut à droite de la coupe (case réservée) ; TOC / TOD réservés avant, reserveBottom px gardés
    // libres au bas de la coupe (marques posées ensuite par l'appelant), le placeur rendu dans geo.placer
    strictLabels = false,
    // V3 maps (ajout, sans effet par défaut) : maxLabels — au plus autant d'espaces étiquetés (les premiers dans l'ordre de tri)
    maxLabels = Infinity,
    reserveBottom = 0,
    // V3 maps : placer — le placeur de la passe unique de la Carte (SiaAero.pass, liste fermée de la coupe : TOC / TOD, contraintes
    // des procédures, paliers, espaces, obstacles) ; sans lui, un placeur à soi, les étiquettes posées dans l'ordre du dessin
    placer = null,
    // V3 maps (ajout, sans effet par défaut) : win { s0, s1 } (mètres depuis le départ) — fenêtre sur l'axe des distances : seule cette
    // portion est dessinée, l'axe vertical se recale sur ce qui y est visible (relief, obstacles, espaces, trajectoire, niveaux des
    // points), les points, TOC / TOD et niveaux hors fenêtre ne sont pas posés ; la géométrie rendue dit la fenêtre (w0, w1)
    win = null,
    // V3 maps (ajout, sans effet par défaut) : zoneFamily(a) — le type qui décide de la couleur d'un espace (SOG-0797 : un espace contrôlé
    // sans type prend celle d'une CTA) ; zoneKey(a) — la clé de sa ligne de légende (geo.drawn.zones) ; sans elles, a.type
    zoneFamily = null,
    zoneKey = null
  } = {}) {
    const f = 11 * scale,
      padL = (abbrev && strictLabels ? 50 : 58) * scale, // V3 maps : pas de blanc à gauche des niveaux (profil du vol : « FL 250 » tient)
      padR = 16 * scale,
      padT = ((title ? 34 : 18) + (ceilText && ceilFt > 0 ? 12 : 0)) *
      scale; // SOG-0722 : une bande du bord haut est à lui quand le plafond de l'aéronef est connu (ses mots n'entrent jamais dans le cadre)
    // V3 maps (règle 13 : le dessin tient dans sa hauteur) : les points et leurs distances sont posés d'abord, car ils gardent
    // leur place (l'axe des distances ne sort jamais du cadre) ; sur une seule rangée, sous 200 px, le bas de la coupe se
    // resserre pour rendre la hauteur au tracé
    const w0 = win ? Math.max(0, +win.s0 || 0) : 0,
      w1 = win ? Math.min(data.total, +win.s1 || data.total) : data.total,
      zoomed = !!win && w1 > w0 && (w0 > 0 || w1 < data.total),
      s0 = zoomed ? w0 : 0,
      dspan = zoomed ? w1 - w0 : data.total,
      inWin = s => !zoomed || (s >= w0 - 1 && s <= w1 + 1);
    ctx.save();
    ctx.font = `bold ${f}px Arial, sans-serif`;
    // deux rangées ; un nom qui n'a de place sur aucune n'est pas posé (comme les repères de distance : les derniers points d'une route serrée ne s'entassent pas) ; le départ
    // et l'arrivée gardent la leur : l'arrivée fait reculer les noms qui la gênent
    const visible = data.marks.filter(m => inWin(m.s)),
      routeMarks = visible.filter(m => !m.proc),
      placed = [],
      ends = () => [0, 1].map(r => Math.max(-Infinity, ...placed.filter(q => q.row === r).map(q => q.tx + q.w / 2)));
    routeMarks.forEach((m, i) => {
      const x = padL + (W - padL - padR) * (m.s - s0) / dspan,
        dist = `${(m.s / NM).toFixed(m.s / NM < 10 ? 1 : 0)} NM`,
        w = Math.max(ctx.measureText(m.name).width, ctx.measureText(dist).width) + 8 * scale,
        tx = Math.min(W - padR - w / 2, Math.max(padL + w / 2, x)),
        pick = () => {
          const e = ends();
          return tx - w / 2 >= e[0] ? 0 : tx - w / 2 >= e[1] ? 1 : -1;
        };
      let row = pick();
      if (row < 0 && i === routeMarks.length - 1)
        while (row < 0 && placed.length >
          1) { // l'arrivée : les noms qui la gênent (jamais le départ) s'effacent, du plus proche au plus loin
          placed.splice(placed.length - 1, 1);
          row = pick();
        }
      if (row >= 0) placed.push({
        m,
        x,
        dist,
        tx,
        w,
        row
      });
    });
    // SOG-0760 (d) : les points de la SID et de la STAR du vol, après ceux de la route, là où il reste de la place (jamais sur un nom déjà posé, sur l'une des deux
    // rangées) ; quand elle manque : d'abord un point qui porte une contrainte dessinée, puis la jonction avec la route, l'autre bout, les intermédiaires
    const order = m => m.cons ? 0 : m.role === 'join' ? 1 : m.role === 'far' ? 2 : 3;
    for (const m of visible.filter(q => q.proc && q.name).sort((p, q) => order(p) - order(q) || p.s - q.s)) {
      const x = padL + (W - padL - padR) * (m.s - s0) / dspan,
        dist = `${(m.s / NM).toFixed(m.s / NM < 10 ? 1 : 0)} NM`,
        w = Math.max(ctx.measureText(m.name).width, ctx.measureText(dist).width) + 8 * scale,
        tx = Math.min(W - padR - w / 2, Math.max(padL + w / 2, x)),
        row = [0, 1].find(r => placed.every(q => q.row !== r || Math.abs(tx - q.tx) >= (w + q.w) / 2));
      if (row !== undefined) placed.push({
        m,
        x,
        dist,
        tx,
        w,
        row
      });
    }
    const
      padB = (H < 200 && !placed.some(q => q.row) ? 38 : 64) * scale;
    ctx.restore();
    // échantillons visibles : ceux de la fenêtre et le premier de chaque côté (le tracé la traverse jusqu'au bord)
    let iLo = 0,
      iHi = data.samples.length - 1;
    if (zoomed) {
      while (iLo < iHi && data.samples[iLo + 1].s <= w0) iLo++;
      while (iHi > iLo && data.samples[iHi - 1].s >= w1) iHi--;
    }
    const vis = data.samples.slice(iLo, iHi + 1),
      obs = data.obstacles.filter(o => inWin(o.s)),
      // espaces visibles, bornés à la fenêtre (hors fenêtre : sans objet) ; sans fenêtre, tels quels
      crossed = data.crossed.map(c => ({
        c,
        i0: Math.max(c.i0, iLo),
        i1: Math.min(c.i1, iHi)
      })).filter(v => v.i0 <= v.i1),
      terrainMax = Math.max(0, ...vis.map(q => q.terrain)),
      obsMax = Math.max(0, ...obs.map(o => o.elev || 0)),
      // fenêtre : le plus haut niveau demandé ou prévu de ce qui est visible (la trajectoire, les paliers, les points), pas celui de tout le vol
      altMax = Math.max(0, ...data.marks.filter(m => inWin(m.s)).map(m => m.alt || m.lvl?.ft || 0), zoomed ? Math.max(0, ...(data.plan
        ?.alt || []).slice(
        iLo, iHi + 1).map(v => v || 0)) : data.plan?.top || 0);
    /** Vrai pour une limite relative au sol (ASFC, AGL, SFC) : la même lecture que la liste des espaces (SiaAero.limitRead). */
    const rel = t => window.SiaAero.limitRead(t).rel;
    /** Plancher d'un espace sur un tronçon de la coupe (relief ajouté pour une limite ASFC). */
    const floorOf = v => {
      const mid = Math.round((v.i0 + v.i1) / 2);
      return (rel(v.c.a.lower) ? data.samples[mid].center : 0) + limitFt(v.c.a.lower, false);
    };
    const zoneMax = Math.max(0, ...crossed.map(floorOf).filter(v => v <= 19500).map(v => v + 1500));
    // SOG-0694 : l'échelle va jusqu'au plus haut du niveau de croisière et des niveaux écrits dans la route (tous les points, fenêtre ou non), plus une marge de 1 500 ft, et jusqu'à l'altitude
    // qu'un palier glissé atteint (`reach`) : sans cela un point ne se montait que de 2 000 ft au-dessus du plus haut niveau lu
    const writtenMax = Math.max(0, ...data.marks.map(m => m.alt || m.lvl?.ft || 0)),
      flightMax = Math.max(levelFt, writtenMax),
      // SOG-0694 (l'ergonome, 28/11 : le plafond n'entre plus dans le maximum, il écrasait un vol bas) : l'échelle suit le VOL, plus un pas de la grille (celui qui sert à l'axe, selon la hauteur)
      highest = zoomed ? 0 : flightMax + (flightMax > 20000 ? 5000 : flightMax > 8000 ? 2000 : 1000),
      top = ceiling > 0 ? ceiling : Math.ceil((Math.max(terrainMax + 3000, obsMax + 1500, altMax + 1500, zoneMax, highest, reach, zoomed ?
          2500 :
          5000)) /
        1000) * 1000;
    // fenêtre : sans plancher demandé, le bas monte sous le plus bas du relief et de la trajectoire visibles quand ils sont hauts
    // (un vol en montagne ou en altitude : la place sous le relief ne sert à rien)
    const lowest = Math.min(...vis.map(q => q.terrain), ...(data.plan?.alt ? data.plan.alt.slice(iLo, iHi + 1).filter(v => v != null) : [
        Infinity
      ])),
      bottom = Math.max(0, Math.min(+floor || (zoomed && lowest >= 2500 && lowest < Infinity ? Math.floor((lowest - 1000) / 1000) * 1000 :
        0), top - 1000)),
      X = s => padL + (W - padL - padR) * (s - s0) / dspan,
      Y = ft => padT + (H - padT - padB) * (1 - (Math.min(Math.max(ft, bottom), top) - bottom) / (top - bottom));
    ctx.save();
    ctx.fillStyle = '#fff';
    ctx.fillRect(0, 0, W, H);
    ctx.font = `${f}px Arial, sans-serif`;
    ctx.textBaseline = 'middle';
    if (title) {
      ctx.fillStyle = '#17202a';
      ctx.font = `bold ${f * 1.3}px Arial, sans-serif`;
      ctx.fillText(title, padL, 16 * scale);
      ctx.font = `${f}px Arial, sans-serif`;
    }
    // grille des altitudes
    const span = top - bottom,
      step = span > 20000 ? 5000 : span > 8000 ? 2000 : 1000;
    ctx.strokeStyle = '#e3e8ec';
    ctx.lineWidth = 1;
    ctx.fillStyle = '#56626b';
    ctx.textAlign = 'right';
    // V3 maps (règle 13) : sous 160 px un niveau sur deux, sous 110 px un sur quatre (et jamais deux étiquettes plus proches que
    // 13 px) ; les traits des niveaux supprimés partent avec leur étiquette
    const thin = Math.max(H < 110 ? 4 : H < 160 ? 2 : 1, Math.ceil(13 * scale / Math.max(1, (H - padT - padB) * step / span)));
    let lvl = 0;
    // la borne vient de la donnée : un sommet infini ou absurde (au-delà de 1e6 ft) n'a pas de grille de niveaux (une tâche de plusieurs minutes sur la page Pilote)
    for (let a = Math.ceil(bottom / step) * step; a <= top && span > 0 && span <= 1e6; a += step, lvl++) {
      if (lvl % thin) continue;
      const y = Y(a);
      ctx.beginPath();
      ctx.moveTo(padL, y);
      ctx.lineTo(W - padR, y);
      ctx.stroke();
      // SOG-0785 (l'ergonome, 03/12) : « Un niveau de vol s'écrit « FL100 » partout » — par l'écrivain unique des limites (frame/lib/vlimit.js)
      ctx.fillText(window.SogVlimit.boundText(a >= 10000 && a % 1000 === 0 ? {
        kind: 'fl',
        value: a / 100
      } : {
        kind: 'ft',
        value: a
      }), padL - 6 * scale, y);
    }
    // SOG-0694, SOG-0722 (l'ergonome, 28/11) : le plafond de l'aéronef (la fiche) est un trait SEUL, sans texte, à SA hauteur quand il tombe dans l'échelle (jamais un trait à une hauteur fausse), d'un gris plus soutenu
    // que la grille, DERRIÈRE tout le reste (le trait du vol, les étiquettes TOC / TOD) ; ses mots ont une seule place, le bord haut hors du cadre (plus bas, après le cadre)
    const ceilIn = ceilFt > bottom && ceilFt <= top;
    if (ceilText && ceilIn) {
      ctx.save();
      ctx.strokeStyle = CEIL_COLOR;
      ctx.lineWidth = 1.6 * scale;
      ctx.beginPath();
      ctx.moveTo(padL, Y(ceilFt));
      ctx.lineTo(W - padR, Y(ceilFt));
      ctx.stroke();
      ctx.restore();
    }
    // le profil réduit (aucun devis au-dessus du plafond déclaré) : la limite de montée calculée (gris du plafond) et le niveau demandé (le
    // violet du plan), en TIRETÉS — rien n'est calculé ; leurs mots à gauche, au-dessus du trait, dans le cadre (dessous s'il touche le haut)
    const linesOut = [];
    for (const l of lines || []) {
      if (!(+l.ft > bottom && +l.ft <= top)) continue;
      const y = Y(+l.ft),
        lvl = l.kind === 'level';
      ctx.save();
      ctx.strokeStyle = lvl ? '#6a1b9a' : CEIL_COLOR;
      ctx.lineWidth = (lvl ? 2 : 1.6) * scale;
      ctx.setLineDash([7 * scale, 5 * scale]);
      ctx.beginPath();
      ctx.moveTo(padL, y);
      ctx.lineTo(W - padR, y);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.font = `${lvl ? 'bold ' : ''}${f}px Arial, sans-serif`;
      ctx.textAlign = 'left';
      const under = y - f - 3 * scale < padT;
      ctx.textBaseline = under ? 'top' : 'bottom';
      ctx.fillStyle = lvl ? '#6a1b9a' : '#56626b';
      ctx.fillText(String(l.text || ''), padL + 4 * scale, under ? y + 3 * scale : y - 3 * scale);
      ctx.restore();
      linesOut.push({
        ft: +l.ft,
        kind: l.kind,
        y
      });
    }
    // espaces : bande plancher → plafond (plancher / plafond ASFC suivant le relief)
    const drawnZones = new Map(), // V3 maps : type d'espace → couleur, pour la légende (ce qui est réellement dessiné)
      labels = [],
      AE = window.SiaAero,
      pl = placer || AE.placer(),
      ask = req => AE.ask(pl, {
        layer: 'profile',
        ...req
      });
    // fenêtre : espaces, relief et obstacles sont tracés plus large que la fenêtre (jusqu'au premier échantillon de chaque côté) et
    // rognés au cadre de la coupe
    if (zoomed) {
      ctx.save();
      ctx.beginPath();
      ctx.rect(padL, padT, W - padL - padR, H - padT - padB);
      ctx.clip();
    }
    for (const {
        c,
        i0,
        i1
      }
      of crossed) {
      const a = c.a,
        col = COLORS[zoneFamily ? zoneFamily(a) : a.type] || '#6d4c41';
      const lo = i => (rel(a.lower) ? data.samples[i].center : 0) + limitFt(a.lower, false),
        hi = i => {
          const v = limitFt(a.upper, true);
          return Number.isFinite(v) ? (rel(a.upper) ? data.samples[i].center : 0) + v : top;
        };
      let seen = false;
      for (let i = i0; i <= i1; i++)
        if (lo(i) < top && hi(i) > bottom) {
          seen = true;
          break;
        }
      if (!seen) continue; // espace entièrement au-dessus du plafond ou au-dessous du plancher de la coupe
      drawnZones.set(zoneKey ? zoneKey(a) : a.type, col);
      ctx.beginPath();
      for (let i = i0; i <= i1; i++) {
        const x = X(data.samples[i].s),
          y = Y(hi(i));
        i === i0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
      }
      for (let i = i1; i >= i0; i--) ctx.lineTo(X(data.samples[i].s), Y(lo(i)));
      ctx.closePath();
      // une classe non réglementée (E, F, G) se dessine en fond léger, sans contour fort : elle ne se confond pas avec un espace qu'il
      // faut respecter (SPEC § 8.2) ; une voie et un espace réglementé gardent leur dessin
      const soft = !a.airway && /^[EFG]$/i.test(String(a.cls || ''));
      ctx.globalAlpha = soft ? .05 : .13;
      ctx.fillStyle = col;
      ctx.fill();
      ctx.globalAlpha = soft ? .35 : 1;
      ctx.strokeStyle = col;
      ctx.lineWidth = (soft ? .8 : 1.2) * scale;
      // plafond illisible : la bande monte au haut de la coupe, mais bord pointillé (elle n'est pas « UNL »)
      if (!window.SiaAero.limitRead(a.upper, true).ok) ctx.setLineDash([4 * scale, 3 * scale]);
      ctx.stroke();
      ctx.setLineDash([]);
      if (select && a === select) { // l'espace choisi (SOG-0163) : un fond plus net et un contour épais
        ctx.globalAlpha = .28;
        ctx.fill();
        ctx.globalAlpha = 1;
        ctx.lineWidth = 3 * scale;
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
      // V3 maps (SOG-0790, l'ergonome) : l'espace choisi n'a pas d'étiquette dans le tracé (son bandeau le nomme, son contour épais le désigne)
      if (select && a === select && !a.airway) continue;
      const mid = Math.round((i0 + i1) / 2);
      let entered = false;
      if (strictLabels && data.plan?.alt)
        for (let i = i0; i <= i1 && !entered; i++) entered = data.plan.alt[i] >= lo(i) && data.plan.alt[i] <= hi(i);
      // fenêtre : la bande et son milieu sont ceux de la partie visible (le libellé reste dans le cadre, contre sa bande)
      const xa = zoomed ? Math.max(padL, X(data.samples[i0].s)) : X(data.samples[i0].s),
        xb = zoomed ? Math.min(W - padR, X(data.samples[i1].s)) : X(data.samples[i1].s);
      labels.push({
        entered,
        soft,
        rank: a.airway ? 'awy' : soft ? 'zoneLow' : 'zone',
        col,
        x: zoomed ? (xa + xb) / 2 : X(data.samples[mid].s),
        y0: Y(hi(mid)),
        y1: Y(lo(mid)),
        // SOG-0813 (l'ergonome) : l'étiquette d'un espace sort de l'écrivain de la liste (SiaAero.typed : « R 99 TEST », « TMA NANTES 4 ») ;
        // une voie garde son nom (jamais « AWY ») ; bare : la chaîne d'avant, le nom sans son type, qui sert quand le bloc est étroit
        text: a.airway ? String(a.name) : window.SiaAero.typed(a),
        bare: a.airway ? String(a.name) : (n => abbrev ? n : `${a.type} ${n}`)(String(a.name ?? '').toUpperCase().startsWith(`${String(a.type ?? '').toUpperCase()} `) ?
          String(a.name).slice(String(a.type).length + 1) : a.name),
        // la famille « Zones D / R / P » (lue là où elle est définie) garde sa lettre : elle dit interdite, réglementée ou dangereuse
        drp: !a.airway && window.SiaAero.LAYER_GROUPS.asDrp.includes(String(a.type || '').toUpperCase()),
        keep: a.airway ? 0 : window.SiaAero.shownType(a).length, // la lettre (« R ») : jamais coupée
        // SOG-0801 : les limites par l'écrivain unique (frame/lib/vlimit.js) — un plafond non publié s'écrit « ? », jamais « UNL »
        sub: limits ? window.SogVlimit.pair(a.lower, a.upper) : '',
        // V3 maps (SOG-0790) : l'étiquette d'un espace ne dépasse pas sa boîte (« … ») ; une voie garde sa largeur (SOG-0760 d)
        fit: !a.airway,
        xa,
        xb,
        w: xb - xa
      });
    }
    // SOG-0760 (d) : le nom de la SID et de la STAR du vol sur leur tronçon, comme celui d'une voie (même étiquette, même rang, même règle d'un tronçon
    // étroit : elle garde sa largeur, centrée sur le tronçon, posée sur la première place libre avec un trait de rappel) ; au niveau du tracé prévu, hors de lui d'abord
    for (const b of data.procBands || []) {
      const sa = Math.max(b.s0, s0),
        sb = Math.min(b.s1, s0 + dspan);
      if (!(sb > sa)) continue;
      const mid = (sa + sb) / 2,
        k = data.samples.reduce((best, q, i) => Math.abs(q.s - mid) < Math.abs(data.samples[best].s - mid) ? i : best, 0),
        py = data.plan?.alt?.[k],
        y = Number.isFinite(py) ? Y(py) : Y(bottom);
      labels.push({
        entered: false,
        soft: false,
        proc: true,
        rank: 'awy',
        col: '#6a1b9a',
        x: X(mid),
        y0: y,
        y1: y,
        text: b.name,
        sub: '',
        xa: X(sa),
        xb: X(sb),
        w: X(sb) - X(sa)
      });
    }
    // relief (profil maximal du corridor)
    ctx.beginPath();
    ctx.moveTo(X(vis[0].s), Y(0));
    for (const q of vis) ctx.lineTo(X(q.s), Y(q.terrain));
    ctx.lineTo(X(vis[vis.length - 1].s), Y(0));
    ctx.closePath();
    const g = ctx.createLinearGradient(0, Y(terrainMax), 0, Y(0));
    g.addColorStop(0, '#b08a5a');
    g.addColorStop(1, '#d9c7a3');
    ctx.fillStyle = g;
    ctx.fill();
    ctx.strokeStyle = '#7a5a32';
    ctx.lineWidth = 1.2 * scale;
    ctx.stroke();
    // obstacles : trait vertical et cote AMSL des plus hauts
    ctx.strokeStyle = '#c62828';
    ctx.fillStyle = '#c62828';
    ctx.textAlign = 'center';
    const tall = [...obs].sort((a, b) => (b.elev || 0) - (a.elev || 0)).slice(0, 12);
    for (const o of obs) {
      const x = X(o.s),
        yT = Y(o.elev || 0),
        yB = Y(Math.max(0, (o.elev || 0) - (o.hgt || 0)));
      ctx.lineWidth = Math.max(1, 1.4 * scale);
      ctx.beginPath();
      ctx.moveTo(x, yB);
      ctx.lineTo(x, yT);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(x - 3 * scale, yT + 4 * scale);
      ctx.lineTo(x, yT);
      ctx.lineTo(x + 3 * scale, yT + 4 * scale);
      ctx.stroke();
    }
    for (const o of tall) {
      const x = X(o.s),
        y = Y(o.elev || 0) - 9 * scale,
        r = {
          x0: x - 18 * scale,
          y0: y - f / 2,
          x1: x + 18 * scale,
          y1: y + f / 2
        };
      if (ask({
          rank: 'obstacle',
          key: `ob:${o.s}`,
          boxes: [r]
        })) ctx.fillText(String(Math.round(o.elev || 0)), x, y);
    }
    if (zoomed) ctx.restore(); // fin du rognage au cadre (espaces, relief, obstacles)
    // libellés de TOUS les espaces traversés (visibles dans la coupe) : dans la bande, au-dessus, en
    // dessous, puis première place libre en balayant la coupe (trait de rappel vers la bande) ; faute de
    // place, posé quand même dans la bande.
    ctx.textAlign = 'center';
    /** V3 maps (SOG-0790) : un texte d'étiquette d'espace à la largeur max (px), coupé par « … » ; un texte court (un numéro, « 61 »)
     *  ne change pas ; le nom entier reste dans la bulle et la ligne sous le tracé. */
    const fitText = (t, max) => {
      t = String(t || '');
      if (t.length <= 4 || ctx.measureText(t).width <= max) return t;
      let n = t.length - 1;
      while (n > 1 && ctx.measureText(`${t.slice(0, n).trimEnd()}…`).width > max) n--;
      return `${t.slice(0, n).trimEnd()}…`;
    };
    /** SOG-0813 (l'ergonome ; règle de coupe de SOG-0792 : ce qui se lit ailleurs part en premier) : l'étiquette d'un espace dans un bloc
     *  trop étroit — 1. le type tombe d'abord (le nom seul, la chaîne d'avant, puis son « … » de SOG-0790) ; 2. sauf la famille « Zones
     *  D / R / P » : la lettre reste et c'est le nom qui est coupé (« R 99 TE… ») ; 3. ensuite seulement le « … ». */
    const fitLabel = (l, max) => {
      const t = String(l.text || '');
      if (t.length <= 4 || ctx.measureText(t).width <= max) return t;
      if (!l.drp) return fitText(l.bare, max);
      let n = t.length - 1;
      while (n > l.keep && ctx.measureText(`${t.slice(0, n).trimEnd()}…`).width > max) n--;
      return `${t.slice(0, n).trimEnd()}…`;
    };
    const iL = padL,
      iR = W - padR,
      iT = padT,
      iB = H - padB - (strictLabels ? reserveBottom : 0);
    let skipped = 0,
      placedZones = 0;
    // SOG-0760 (d, l'ergonome) : les lettres d'une étiquette de bande (espace, voie, nom de la SID ou de la STAR) ne sont jamais traversées par le trait du plan : les
    // étiquettes sont peintes APRÈS le trait (late), à fond blanc ; le nom d'une procédure cherche d'abord une place que le trait ne traverse pas
    const late = [],
      planPts = data.plan ? data.samples.map((q, i) => data.plan.alt[i] == null ? null : [X(q.s), Y(data.plan.alt[i])]) : [],
      hitsPath = r => planPts.some((p, i) => {
        const a = planPts[i - 1];
        if (!p || !a) return false;
        for (let t = 0; t <= 1; t += .125) {
          const x = a[0] + (p[0] - a[0]) * t,
            y = a[1] + (p[1] - a[1]) * t;
          if (x >= r.x0 && x <= r.x1 && y >= r.y0 && y <= r.y1) return true;
        }
        return false;
      });
    const more = strictLabels ? {
      x0: iR - 34 * scale,
      y0: iT,
      x1: iR,
      y1: iT + f * 1.6
    } : null;
    if (more) pl.add(more); // la case « +n » : réservée avant tout
    // les classes non réglementées en dernier : leurs étiquettes passent après celles des espaces à respecter
    for (const l of labels.sort((a, b) => (a.soft - b.soft) || (strictLabels ? (b.entered - a.entered) || (b.w - a.w) : b.w - a.w))) {
      if (l.fit) {
        l.text = fitLabel(l, l.w - 8 * scale);
        l.sub = fitText(l.sub, l.w - 8 * scale);
      }
      const w = Math.max(ctx.measureText(l.text).width, ctx.measureText(l.sub).width) + 8 * scale,
        hgt = f * (l.sub ? 2.3 : 1.4);
      /** Abscisse d'étiquette ramenée dans le cadre. */
      const cx = x => Math.min(iR - w / 2, Math.max(iL + w / 2, x)),
        rect = (x, y) => ({
          x0: x - w / 2,
          y0: y - hgt / 2,
          x1: x + w / 2,
          y1: y + hgt / 2,
          x,
          y
        });
      const ok = r => r.y0 >= iT - 2 && r.y1 <= iB && r.x0 >= iL - 1 && r.x1 <= iR + 1;
      const c3 = [rect(cx(l.x), Math.max(iT + hgt / 2, (Math.max(l.y0, iT) + l.y1) / 2)), rect(cx(l.x), l.y0 - hgt / 2 - 2 * scale),
          rect(cx(l.x), l.y1 + hgt / 2 + 2 * scale)
        ],
        cands = l.proc ? [c3[1], c3[2], c3[0]] : c3; // le nom d'une procédure : au-dessus ou au-dessous du tracé d'abord, pas dessus
      const xs = [l.x, (l.xa + l.x) / 2, (l.x + l.xb) / 2, l.xa + w / 2, l.xb - w / 2, l.x - w, l.x + w, l.x - 2 * w, l.x + 2 * w].map(
        cx);
      for (let y = iT + hgt / 2; y <= iB - hgt / 2; y += hgt / 2)
        for (const x of xs) cands.push(rect(x, y));
      const yT = Math.max(l.y0, iT),
        near = r => r.x1 > l.xa && r.x0 < l.xb && r.y1 >= yT - hgt - 4 * scale && r.y0 <= l.y1 + hgt + 4 * scale;
      // sans place : en mode strict il n'est pas posé (« +n »), sinon il l'est quand même à la première place
      const r = placedZones >= maxLabels ? null : ask({
        rank: l.rank,
        key: `zone:${l.text}|${l.sub}|${Math.round(l.xa)}`,
        boxes: strictLabels ? (l.proc ? [...cands.filter(c => ok(c) && near(c) && !hitsPath(c)), ...cands.filter(c => ok(c) && near(
          c) && hitsPath(c))] : cands.filter(c => ok(c) && near(c))) : [...(l.proc ? cands.filter(c => ok(c) && !hitsPath(c)) : []),
          ...cands.filter(ok), cands[0]
        ],
        force: strictLabels ? false : 'reserve'
      });
      if (!r) {
        skipped++;
        continue;
      }
      placedZones++;
      late.push(() => {
        ctx.save();
        ctx.textAlign = 'center';
        if (r.y1 < l.y0 || r.y0 > l.y1 || r.x < l.xa || r.x > l.xb) { // trait de rappel vers la bande
          const bx = Math.min(l.xb, Math.max(l.xa, r.x)),
            by = Math.min(l.y1, Math.max(Math.max(l.y0, iT), r.y));
          ctx.strokeStyle = l.col;
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(r.x, r.y < by ? r.y1 : r.y0);
          ctx.lineTo(bx, by);
          ctx.stroke();
        }
        ctx.fillStyle = 'rgba(255,255,255,.88)';
        ctx.fillRect(r.x0, r.y0, w, hgt);
        ctx.strokeStyle = l.col;
        ctx.lineWidth = .8;
        ctx.strokeRect(r.x0, r.y0, w, hgt);
        ctx.fillStyle = l.col;
        ctx.font = `bold ${f}px Arial, sans-serif`;
        ctx.fillText(l.text, r.x, l.sub ? r.y - f * .55 : r.y);
        ctx.font = `${f * .9}px Arial, sans-serif`;
        ctx.fillText(l.sub, r.x, r.y + f * .6);
        ctx.font = `${f}px Arial, sans-serif`;

        ctx.restore();
      });
    }
    if (more && skipped) {
      ctx.fillStyle = 'rgba(255,255,255,.9)';
      ctx.fillRect(more.x0, more.y0, more.x1 - more.x0, more.y1 - more.y0);
      ctx.fillStyle = '#4b5563';
      ctx.font = `bold ${f}px Arial, sans-serif`;
      ctx.fillText(`+${skipped}`, (more.x0 + more.x1) / 2, (more.y0 + more.y1) / 2);
      ctx.font = `${f}px Arial, sans-serif`;
    }
    // points du cheminement et distances cumulées ; noms décalés sur une seconde ligne s'ils se chevauchent
    ctx.textAlign = 'center';
    let axisBottom = 0;
    for (const {
        m,
        x,
        dist,
        tx,
        row
      }
      of placed) {
      ctx.strokeStyle = '#17202a';
      ctx.setLineDash([4 * scale, 3 * scale]);
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(x, padT);
      ctx.lineTo(x, H - padB);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.font = `bold ${f}px Arial, sans-serif`;
      const y = H - padB + (12 + row * 28) * scale;
      axisBottom = Math.max(axisBottom, y + 13 * scale + f * .5);
      if (row) {
        ctx.strokeStyle = '#9aa5ad';
        ctx.beginPath();
        ctx.moveTo(x, H - padB);
        ctx.lineTo(tx, y - f * .7);
        ctx.stroke();
      }
      ctx.fillStyle = '#17202a';
      ctx.fillText(m.name, tx, y);
      ctx.font = `${f * .9}px Arial, sans-serif`;
      ctx.fillStyle = '#56626b';
      ctx.fillText(dist, tx, y + 13 * scale);
      ctx.font = `${f}px Arial, sans-serif`;
    }
    // plan de vol : trajectoire prévue (violet), TOC / TOD, niveaux des paliers
    const plan = data.plan;
    let tocShown = false;
    const tocTexts = [], // les étiquettes TOC / TOD écrites (les cas les lisent)
      planBoxes = []; // leurs boîtes et celles des niveaux des paliers, telles qu'écrites (les cas les mesurent contre le cadre et entre elles)
    if (plan) {
      const col = '#6a1b9a';
      ctx.strokeStyle = col;
      ctx.lineWidth = 2.4 * scale;
      ctx.lineJoin = 'round';
      if (zoomed) { // fenêtre : le tracé est rogné au cadre
        ctx.save();
        ctx.beginPath();
        ctx.rect(padL, padT, W - padL - padR, H - padT - padB);
        ctx.clip();
      }
      ctx.beginPath();
      let pen = false;
      for (let i = iLo; i <= iHi; i++) {
        const v = plan.alt[i];
        if (v == null) {
          pen = false;
          continue;
        }
        const x = X(data.samples[i].s),
          y = Y(v);
        pen ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
        pen = true;
      }
      ctx.stroke();
      if (zoomed) ctx.restore();
      ctx.fillStyle = col;
      ctx.textAlign = 'center';
      for (const [m, name] of [
          [plan.toc, 'TOC'],
          [plan.tod, 'TOD']
        ]) {
        if (!m || !inWin(m.s) || (name === 'TOD' && plan.toc && Math.abs(plan.tod.s - plan.toc.s) < data.total * .005)) continue;
        tocShown = true;
        const x = X(m.s),
          y = Y(m.alt);
        ctx.beginPath();
        ctx.moveTo(x, y - 4 * scale);
        ctx.lineTo(x + 4 * scale, y);
        ctx.lineTo(x, y + 4 * scale);
        ctx.lineTo(x - 4 * scale, y);
        ctx.closePath();
        ctx.fill();
        const t = `${name} ${window.MapsProfile?.planEstimated?.(data) ? '≈\u202f' : ''}${(m.s / NM).toFixed(0)} NM`, // « TOC ≈ 62 NM » tant que la trajectoire est estimée (profile.js planEstimated)
          w = ctx.measureText(t).width + 6 * scale,
          // pas de place au-dessus du palier (le libellé mordrait le cadre) : dessous, vers l'intérieur du palier — TOC à droite de son point, TOD à
          // gauche du sien —, jamais sur les pentes (l'ergonome, 29 déc. 2026) ; le niveau du palier, au milieu, leur cède la place
          below = y - 20 * scale < padT,
          lx = Math.min(W - padR - w / 2, Math.max(padL + w / 2, below ? (name === 'TOC' ? x + 6 * scale + w / 2 : x - 6 * scale - w /
              2) :
            x)), // près du bord de la fenêtre, le libellé reste dans le cadre
          r = {
            x0: lx - w / 2,
            y0: below ? y + 6 * scale : y - 20 * scale,
            x1: lx + w / 2,
            y1: below ? y + 20 * scale : y - 6 * scale
          };
        // deux libellés ne se couvrent jamais : sous un palier trop court, le TOD qui toucherait le TOC descend d'une ligne, et se tait s'il sortirait du cadre
        const hits = q => planBoxes.some(o => o.x0 < q.x1 && q.x0 < o.x1 && o.y0 < q.y1 && q.y0 < o.y1);
        if (below && hits(r)) { // au-dessus (la place y est), rien ne change
          r.y0 += 14 * scale;
          r.y1 += 14 * scale;
          if (hits(r) || r.y1 > H - padB) continue;
        }
        // premier de la liste de la coupe, toujours écrit : les autres libellés l'évitent
        ask({
          rank: 'plan',
          key: `plan:${name}`,
          boxes: [r],
          force: 'reserve'
        });
        ctx.fillStyle =
          '#fff'; // SOG-0722 : le fond papier, opaque : aucune ligne horizontale (grille, plafond) ne barre « TOC … NM » ni « TOD … NM »
        ctx.fillRect(r.x0, r.y0, w, r.y1 - r.y0);
        ctx.fillStyle = col;
        ctx.font = `bold ${f}px Arial, sans-serif`;
        ctx.fillText(t, lx, (r.y0 + r.y1) / 2);
        tocTexts.push(t);
        planBoxes.push({
          k: name,
          ...r
        });
        ctx.font = `${f}px Arial, sans-serif`;
      }
      // transitions intermédiaires (fin et début des montées et descentes aux paliers) : petits losanges creux, les mêmes que sur la carte ;
      // un contour seul, jamais rempli de blanc : le trait de la trajectoire passe dedans, sans être coupé en deux
      ctx.strokeStyle = col;
      ctx.lineWidth = 1.6 * scale;
      for (const m of plan.steps || []) {
        if (!inWin(m.s)) continue;
        const x = X(m.s),
          y = Y(m.alt);
        ctx.beginPath();
        ctx.moveTo(x, y - 3.4 * scale);
        ctx.lineTo(x + 3.4 * scale, y);
        ctx.lineTo(x, y + 3.4 * scale);
        ctx.lineTo(x - 3.4 * scale, y);
        ctx.closePath();
        ctx.stroke();
      }
      ctx.fillStyle = col;
      for (const l of plan.levels) {
        let ls = l.s;
        if (!inWin(ls)) { // fenêtre : le palier dont le milieu est hors cadre se nomme au milieu de la part visible
          const run = [];
          for (let i = iLo; i <= iHi; i++)
            if (plan.alt[i] != null && Math.abs(plan.alt[i] - l.alt) < 1 && inWin(data.samples[i].s)) run.push(data.samples[i].s);
          if (!run.length) continue;
          ls = (run[0] + run[run.length - 1]) / 2;
        }
        const x = X(ls),
          y = Y(l.alt) + 9 * scale,
          t = l.alt >= 10000 || l.alt % 100 ? `FL${String(Math.round(l.alt / 100)).padStart(3, '0')}` : `${Math.round(l.alt)} ft`,
          w = ctx.measureText(t).width + 6 * scale,
          r = {
            x0: x - w / 2,
            y0: y - f * .6,
            x1: x + w / 2,
            y1: y + f * .6
          };
        if (!ask({
            rank: 'level',
            key: `lv:${l.alt}@${Math.round(ls)}`,
            boxes: [r]
          })) continue;
        ctx.fillStyle = 'rgba(255,255,255,.85)';
        ctx.fillRect(r.x0, r.y0, w, r.y1 - r.y0);
        ctx.fillStyle = col;
        ctx.fillText(t, x, y);
        planBoxes.push({
          k: 'level',
          ...r
        });
      }
    }
    for (const paint of late) paint(); // les étiquettes de bandes, après le trait du plan
    // les mots du plafond de l'aéronef (SOG-0722) : une seule place, le bord haut du profil, HORS du cadre, alignés à droite, en gris ; dans l'échelle un court échantillon du trait puis « Plafond : FL110 », au-dessus de
    // l'échelle « Plafond : FL110 ↑ » sans échantillon ; la bande est celle que padT lui réserve
    if (ceilText && ceilFt > bottom) {
      ctx.save();
      ctx.font = `${f}px Arial, sans-serif`;
      ctx.textBaseline = 'middle';
      ctx.textAlign = 'right';
      const text = ceilIn ? ceilText : `${ceilText} ↑`,
        y = padT - 7 * scale,
        x = W - padR,
        tw = ctx.measureText(text).width;
      ctx.fillStyle = '#56626b';
      ctx.fillText(text, x, y);
      if (ceilIn) {
        ctx.strokeStyle = CEIL_COLOR;
        ctx.lineWidth = 1.6 * scale;
        ctx.beginPath();
        ctx.moveTo(x - tw - 20 * scale, y);
        ctx.lineTo(x - tw - 6 * scale, y);
        ctx.stroke();
      }
      ctx.restore();
    }
    ctx.strokeStyle = '#17202a';
    ctx.lineWidth = 1;
    ctx.strokeRect(padL, padT, W - padL - padR, H - padT - padB);
    ctx.restore();
    // géométrie de la coupe (édition à la souris : shared/carto/vprof_editor.js)
    data.geo = {
      W,
      H,
      padL,
      padR,
      padT,
      padB,
      top,
      bottom,
      total: data.total,
      w0: s0, // V3 maps : la fenêtre dessinée sur l'axe des distances, en mètres (tout le vol sans fenêtre) : xOf / sOf la lisent
      w1: s0 + dspan,
      zoomed,
      skipped,
      ceil: ceilText && ceilFt > bottom ? {
        ft: ceilFt,
        drawn: ceilIn // SOG-0722 : le trait est tracé (dans l'échelle) ou seulement dit au bord haut (au-dessus)
      } : null, // SOG-0694 : le plafond de l'aéronef, tracé (drawn) ou dit au bord haut
      placer: pl, // le placeur de la coupe : les contraintes des procédures s'y posent (procs.js, drawProfileCons)
      lines: linesOut, // le profil réduit : les traits tracés (K3391)
      drawn: { // V3 maps : ce que la coupe a dessiné (la légende de la feuille le lit, jamais un texte fixe)
        plan: !!data.plan,
        tocTod: tocShown,
        tocTexts,
        planBoxes,
        zones: [...drawnZones],
        marks: placed.length,
        obstacles: obs.length
      },
      names: placed.filter(q => q.row === 0).map(q =>
        ({ // les boîtes des noms de la première rangée sous l'axe : les graduations de distance s'y taisent (profile_view.js)
          x0: q.tx - q.w / 2,
          x1: q.tx + q.w / 2
        })),
      marks: placed.length, // V3 maps : points posés sous la coupe, et leur dernière ligne tient dans le cadre (axe des distances)
      axisOk: axisBottom <= H
    };
    return data.geo;
  }

  // ===== Espaces d'un profil d'affichage (mêmes règles que les cartes du studio) =====
  // le nom d'un espace réduit à A-Z et 0-9 = foldAlnum du cadre (frame/lib/text.js, par window.SogFrame.text : un script classique n'importe rien) ; sans lui (chargement raté) : le texte vide, qui ne correspond à rien
  const zNorm = v => window.SogFrame?.text?.foldAlnum(v) ?? '';
  /** Nom d'espace réduit à son cœur (sans type ni numéro), pour les correspondances de profil. */
  const zCore = name => {
    const n = String(name || '').trim(),
      d = /^(\d+)/.exec(n);
    if (d) return d[1];
    const w = /^(.*\D)\s+\d+\S*$/.exec(n);
    return w ? w[1].trim() : n;
  };
  /** Vrai si le type t fait partie des types choisis (RMZ-TMZ couvre RMZ et TMZ). */
  const zFamily = (types, t) => types.has(t) || (t === 'RMZ-TMZ' && (types.has('RMZ') || types.has('TMZ')));
  /** Alias de zone (« @nom ») du profil d'affichage correspondant à la requête. */
  const zAlias = (q, aliases) => /^@/.test(String(q).trim()) ? Object.keys(aliases || {}).find(k => zNorm(k) === zNorm(q)) : null;
  // Une entrée de liste désigne-t-elle cet espace ? « @ALIAS » (groupe), « R 166* » (toutes les parties),
  // fragment de nom ou d'identifiant.
  function zHit(a, q, aliases, depth = 0) {
    const alias = zAlias(q, aliases);
    if (alias) return depth < 1 && (aliases[alias] || []).some(m => zHit(a, m, aliases, depth + 1));
    if (/\*\s*$/.test(q)) {
      const base = zNorm(q),
        core = zCore(a.name);
      return !!base && [a.type + core, 'LF' + a.type + core].some(v => zNorm(v) === base);
    }
    const n = zNorm(q);
    return !!n && [a.name, a.key, a.type + a.name].some(v => zNorm(v).includes(n));
  }
  /** Liste des zones choisies dans un profil d'affichage. */
  const zoneList = p => Array.isArray(p?.zoneList) ? p.zoneList : (p?.allZones === false ? String(p?.zoneList || '').split(/\r?\n|,/).map(
    x => x.trim()).filter(Boolean) : []);
  // Valeur d'un réglage d'élément d'un profil (défaut si absent).
  const opt = (profile, id, def) => {
    const v = profile?.elements?.[id];
    return v === undefined || v === '' ? def : v;
  };

  /** Espaces aériens à afficher selon le profil d'affichage (types, zones choisies, alias, zones du brief). */
  function selectAirspaces(profile, airspaces, {
    aliases = {},
    limitFt
  } = {}) {
    const types = new Set(profile?.zones || []),
      list = zoneList(profile),
      lo = parseFloat(opt(profile, 'zoneFloor', '')),
      hi = parseFloat(opt(profile, 'zoneCeil', ''));
    if (!types.size) return [];
    return (airspaces || []).filter(a => zFamily(types, a.type) && (!(lo > 0) || limitFt(a.upper, true) > lo) && (!(hi > 0) || limitFt(a
        .lower, false) < hi) &&
      (!list.length || (profile.zoneMode === 'black' ? !list.some(q => zHit(a, q, aliases)) : list.some(q => zHit(a, q, aliases)))));
  }

  // ===== Noms des points =====
  // Point à une distance (NM) et un relèvement vrai (°) d'un autre (grand cercle).
  function destination(p, brgDeg, nm) {
    const d = nm / R_NM,
      t = rad(brgDeg),
      f1 = rad(p.lat),
      l1 = rad(p.lon),
      f2 = Math.asin(Math.sin(f1) * Math.cos(d) + Math.cos(f1) * Math.sin(d) * Math.cos(t));
    const l2 = l1 + Math.atan2(Math.sin(t) * Math.sin(d) * Math.cos(f1), Math.cos(d) - Math.sin(f1) * Math.sin(f2));
    return {
      lat: f2 * 180 / Math.PI,
      lon: (l2 * 180 / Math.PI + 540) % 360 - 180
    };
  }
  // Résolution : points connus (brief : Map NOM → point), aérodromes (OACI), balises (VOR > TACAN > NDB >
  // DME), points RNAV (AIXM), « REN300010 » = balise REN, radiale magnétique 300 (SOG-0928 : la déclinaison publiée de la balise, sinon celle du cadre à la balise,
  // magVarAt(lat, lon) de l'appelant — magVarCache de frame/lib/mag_course.js ; sans elle, le point n'est pas résolu : jamais celle de
  // l'aérodrome le plus proche), 10 NM. Homonymes : le plus proche du point précédent (ou de ref).
  function resolver({
    brief = new Map(),
    aero = {},
    magVarAt = null,
    ref = {
      lat: 46.5,
      lon: 2.5
    }
  } = {}) {
    const NAV_PREF = {
      VOR: 0,
      TACAN: 1,
      NDB: 2,
      DME: 3
    };
    let last = null;
    const near = list => {
      const r = last || ref;
      let b = null,
        d = Infinity;
      for (const x of list) {
        const e = (x.lat - r.lat) ** 2 + (x.lon - r.lon) ** 2;
        if (e < d) {
          d = e;
          b = x;
        }
      }
      return b;
    };
    /** SOG-0928 : la déclinaison du cadre au point (magVarAt de l'appelant), null sans elle. */
    const magAt = (lat, lon) => {
      const v = typeof magVarAt === 'function' ? magVarAt(lat, lon) : null;
      return v != null && Number.isFinite(+v) ? +v : null;
    };
    /** Balise de radionavigation d'identifiant k (VOR / DME préférés). */
    const navaid = k => {
      const c = (aero.navaids || []).filter(n => String(n.id || '').toUpperCase() === k && n.kind in NAV_PREF);
      if (!c.length) return null;
      const best = Math.min(...c.map(n => NAV_PREF[n.kind]));
      return near(c.filter(n => NAV_PREF[n.kind] === best));
    };
    /** Point de route connu d'identifiant k (brief, aérodrome, balise, point RNAV). */
    const find = k => {
      if (brief.has(k)) return brief.get(k);
      const ad = (aero.aerodromes || []).find(a => String(a.icao || '').toUpperCase() === k);
      if (ad) return {
        name: ad.icao,
        lat: ad.lat,
        lon: ad.lon
      };
      const nv = navaid(k);
      if (nv) return {
        name: nv.id,
        lat: nv.lat,
        lon: nv.lon
      };
      const rn = near((aero.points || []).filter(p => String(p.id).toUpperCase() === k));
      if (rn) return {
        name: rn.id,
        lat: rn.lat,
        lon: rn.lon
      };
      // point de report VFR (XML_SIA : « MM-CV »)
      const vr = (aero.vrp || []).find(p => String(p.id).toUpperCase() === k);
      if (vr) return {
        name: vr.id,
        lat: vr.lat,
        lon: vr.lon
      };
      const m = /^([A-Z]{2,3})(\d{3})(\d{3})$/.exec(k);
      if (m) {
        const b = navaid(m[1]),
          mv = !b ? null : b.magVar != null && b.magVar !== '' && Number.isFinite(+b.magVar) ? +b.magVar : magAt(b.lat, b.lon);
        if (b && mv != null) return {
          name: k,
          ...destination(b, +m[2] + mv, +m[3])
        };
      }
      return null;
    };
    const fn = name => {
      const p = find(String(name).trim().toUpperCase());
      if (p) last = p;
      return p;
    };
    fn.airways = aero.airways || []; // voies aériennes (parseRoute : « TOU UN460 NTS » suivie point par point)
    return fn;
  }

  // ===== Relief : tuiles d'altitude Terrarium (AWS), z10 ≈ 150 m, gardées en mémoire =====
  // V3 (divergence du studio, modules/maps/SPEC.md § 2.1) : la brique n'appelle jamais fetch ; l'appelant donne load(url) →
  // Blob (la Carte : ctx.net) ; sans load, pas de relief (chaque lecture est refusée).
  function terrainSampler(z = 10, load = null) {
    const tiles = new Map();
    /** Tuile de relief (altitudes) pour l'échantillonnage du terrain le long de la route. */
    const tile = (x, y) => {
      const key = `${x}/${y}`;
      if (!tiles.has(key)) tiles.set(key, (async () => {
        if (!load) throw Error('Tuile de relief : aucune lecture (load)');
        const b = await load(`https://s3.amazonaws.com/elevation-tiles-prod/terrarium/${z}/${x}/${y}.png`),
          img = await createImageBitmap(b instanceof Blob ? b : new Blob([b])),
          c = new OffscreenCanvas(256, 256),
          g = c.getContext('2d');
        g.drawImage(img, 0, 0);
        return g.getImageData(0, 0, 256, 256).data;
      })().catch(e => {
        tiles.delete(key);
        throw e;
      }));
      return tiles.get(key);
    };
    return async (lat, lon) => {
      const n = 2 ** z,
        xf = (lon + 180) / 360 * n,
        r = rad(lat),
        yf = (1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * n,
        x = Math.floor(xf),
        y = Math.floor(yf);
      const d = await tile(x, y),
        px = Math.min(255, Math.floor((xf - x) * 256)),
        py = Math.min(255, Math.floor((yf - y) * 256)),
        i = (py * 256 + px) * 4;
      return d[i] * 256 + d[i + 1] + d[i + 2] / 256 - 32768;
    };
  }

  // ===== Données mémorisées par le studio (même navigateur) =====
  // Base SIA (IndexedDB 'sia-map-parser' : espaces, aérodromes, balises, obstacles, points RNAV), profils
  // d'affichage, alias de zones, et profil choisi pour le profil vertical dans la mission partagée.
  async function loadStudio() {
    const base = await new Promise(ok => {
      try {
        const r = indexedDB.open('sia-map-parser', 1);
        r.onupgradeneeded = () => r.result.createObjectStore('cache');
        r.onerror = () => ok(null);
        r.onsuccess = () => {
          try {
            const q = r.result.transaction('cache').objectStore('cache').get('base');
            q.onsuccess = () => ok(q.result || null);
            q.onerror = () => ok(null);
          } catch {
            ok(null);
          }
        };
      } catch {
        ok(null);
      }
    });
    const json = (k, d) => {
      try {
        return JSON.parse(localStorage.getItem(k) || 'null') ?? d;
      } catch {
        return d;
      }
    };
    const profiles = json('siaDisplayProfiles', []),
      mission = json('siaMissionShared:v1', null),
      vp = mission?.yaml?.vertical_profile || {};
    return {
      base,
      profiles,
      aliases: json('siaZoneAliases', {}),
      profileId: vp.profile || 'vprof',
      vertical: vp
    };
  }

  /** Coordonnée au degré-minute-seconde (« 462012N0010534E ») : hors norme OACI (la case 15 s'arrête à la minute),
   *  pour les usages qui demandent plus de précision. */
  function icaoLatLonSec(lat, lon) {
    const f = (v, w, h) => {
      let t = Math.round(Math.abs(v) * 3600);
      const d = Math.floor(t / 3600),
        m = Math.floor(t % 3600 / 60),
        s = t % 60;
      return String(d).padStart(w, '0') + String(m).padStart(2, '0') + String(s).padStart(2, '0') + h;
    };
    return f(lat, 2, lat >= 0 ? 'N' : 'S') + f(lon, 3, lon >= 0 ? 'E' : 'W');
  }
  /** Coordonnée de plan de vol OACI au degré-minute (« 4620N00105E »). */
  function icaoLatLon(lat, lon) {
    const f = (v, w, h) => {
      const a = Math.abs(v);
      let d = Math.floor(a),
        m = Math.round((a - d) * 60);
      if (m === 60) {
        d++;
        m = 0;
      }
      return String(d).padStart(w, '0') + String(m).padStart(2, '0') + h;
    };
    return f(lat, 2, lat >= 0 ? 'N' : 'S') + f(lon, 3, lon >= 0 ? 'E' : 'W');
  }
  // ---- coordonnées écrites librement → format du plan de vol (aide à la saisie du champ Route)
  // Règles de lecture (pas une liste close) : une latitude puis une longitude ;
  //   · chacune en degrés décimaux, en degrés et minutes ou en degrés, minutes, secondes (°, ', " et leurs variantes
  //     typographiques), point ou virgule décimale, hémisphère N / S puis E / W (O : ouest) devant ou derrière le nombre,
  //     séparées par une espace, une virgule, un point-virgule ou un tiret ; longitude sans hémisphère : est, si elle
  //     porte le signe des degrés ;
  //   · ou collées à la manière OACI (« 4418N0003W ») : chiffres lus deux à deux (degrés, minutes, secondes, puis
  //     décimales de la seconde), trois chiffres de degrés de longitude dès cinq chiffres ;
  //   · ou deux nombres décimaux dont le premier est signé (« +44.18,-0.038 ») ;
  // les coordonnées déjà au format OACI et « lat lon » en décimal non signé (déjà lu tel quel) ne changent pas.
  // Sortie : case 15 à la minute (« 4411N00002W ») si la position y tombe juste, sinon à la seconde (« 441048N0000217W »,
  // lue par la suite ; « Copier OACI » arrondit à la minute) : aucune précision donnée n'est perdue.
  const DEG = '°º˚',
    MIN = "'′’ʼ",
    SEC = '"″”';
  const NUM = String.raw`\d{1,3}(?:[.,]\d+)?`,
    DMS = String.raw`\d{1,3}\s*[${DEG}]\s*(?:\d{1,2}(?:[.,]\d+)?\s*[${MIN}]?\s*(?:\d{1,2}(?:[.,]\d+)?\s*(?:''|[${SEC}])\s*)?)?`,
    LEAD = String.raw`(^|[\s,;(])`,
    TAIL = String.raw`(?=$|[\s,;/)])`;
  /** Une moitié (latitude : NS, longitude : EWO) : hémisphère devant, signe, nombre, hémisphère derrière. */
  const half = h => String.raw`(?:([${h}])\s*)?([+-]?)(${DMS}|${NUM})\s*([${h}])?`;
  const RX_LOOSE = new RegExp(String.raw`${LEAD}${half('NS')}\s*(?:[,;-]\s*)?${half('EWO')}${TAIL}`, 'gi'),
    RX_PACKED = new RegExp(String.raw`${LEAD}(\d{2,})([NS])(\d{2,})([EWO])${TAIL}`, 'gi'),
    FPL_COORD = /^\d{2}(?:\d{2}(?:\d{2})?)?[NS]\d{3}(?:\d{2}(?:\d{2})?)?[EW]$/i,
    RX_SIGNED = new RegExp(String.raw`${LEAD}([+-]\d{1,2}(?:\.\d+)?)\s*[,;\s]\s*([+-]?\d{1,3}(?:\.\d+)?)${TAIL}`, 'g');
  /** Valeur absolue (degrés) d'un nombre écrit en décimal ou en degrés / minutes / secondes ; null hors limites. */
  const angleOf = (text, max) => {
    const n = String(text).replace(/,/g, '.').split(/[^\d.]+/).filter(Boolean).map(Number);
    if (!n.length || n.some(x => !Number.isFinite(x)) || (n[1] ?? 0) >= 60 || (n[2] ?? 0) >= 60) return null;
    const v = n[0] + (n[1] || 0) / 60 + (n[2] || 0) / 3600;
    return v <= max ? v : null;
  };
  /** Valeur absolue d'une suite de chiffres collés (« 441819584 » → 44° 18′ 19,584″) ; deg : chiffres des degrés. */
  const packedOf = (digits, deg, max) => {
    const d = +digits.slice(0, deg),
      m = +(digits.slice(deg, deg + 2) || 0),
      sec = +((digits.slice(deg + 2, deg + 4) || '0') + '.' + (digits.slice(deg + 4) || '0'));
    if (m >= 60 || sec >= 60) return null;
    const v = d + m / 60 + sec / 3600;
    return v <= max ? v : null;
  };
  /** Coordonnée de la case 15, hémisphères donnés (une longitude nulle garde son W) : à la minute si elle y tombe juste,
   *  sinon à la seconde. */
  function fplCoord(lat, ns, lon, ew) {
    const sec = v => Math.round(v * 3600),
      exact = sec(lat) % 60 === 0 && sec(lon) % 60 === 0,
      f = (v, w) => {
        const t = sec(v),
          dd = String(Math.floor(t / 3600)).padStart(w, '0'),
          mm = String(Math.floor(t % 3600 / 60)).padStart(2, '0');
        return exact ? dd + mm : dd + mm + String(t % 60).padStart(2, '0');
      };
    return f(lat, 2) + ns + f(lon, 3) + ew;
  }
  /** Réécrit au format du plan de vol les coordonnées d'un texte de route écrites autrement (règles ci-dessus).
   *  Retour : { text, changes: [[écrit, réécrit]…] }. */
  function normalizeCoords(text) {
    const changes = [];
    const swap = (whole, lead, out) => {
      if (!out) return whole;
      const from = whole.slice(lead.length).trim();
      if (from === out) return whole;
      changes.push([from, out]);
      return lead + out;
    };
    let t = String(text ?? '');
    // collées : « 4418N0003W », « 441819584N00032421849733W » (déjà OACI : inchangées)
    t = t.replace(RX_PACKED, (whole, lead, la, ns, lo, ew) => {
      ns = ns.toUpperCase();
      ew = ew.toUpperCase() === 'O' ? 'W' : ew.toUpperCase();
      if ([2, 4, 6].includes(la.length) && [3, 5, 7].includes(lo.length) && whole.slice(lead.length) === `${la}${ns}${lo}${ew}`)
        return whole;
      const lat = packedOf(la, 2, 90),
        lon = packedOf(lo, lo.length === 2 || lo.length === 4 ? 2 : 3, 180);
      return swap(whole, lead, lat != null && lon != null ? fplCoord(lat, ns, lon, ew) : '');
    });
    // deux décimaux, le premier signé : « +44.18,-00.038 »
    t = t.replace(RX_SIGNED, (whole, lead, a, b) => {
      const lat = +a,
        lon = +b;
      return swap(whole, lead, Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? fplCoord(Math.abs(lat), lat < 0 ? 'S' : 'N', Math.abs(
          lon),
        lon < 0 ? 'W' : 'E') : '');
    });
    // avec hémisphères ou symboles : « 44.18N 00.038W », « N44,18-W00,034 », « 44°19'52"N 00°59'59" », « 44N 00W »
    t = t.replace(RX_LOOSE, (whole, lead, nsA, sA, la, nsB, ewA, sB, lo, ewB) => {
      if (FPL_COORD.test(whole.slice(lead.length).trim())) return whole; // déjà au format OACI (« 48N002E »)
      const ns = (nsA || nsB || '').toUpperCase(),
        ew = (ewA || ewB || (new RegExp(`[${DEG}]`).test(lo) ? 'E' : '')).toUpperCase().replace('O', 'W');
      if (!ns || !ew) return whole;
      const lat = angleOf(la, 90),
        lon = angleOf(lo, 180);
      return swap(whole, lead, lat != null && lon != null ? fplCoord(lat, ns, lon, ew) : '');
    });
    return {
      text: t,
      changes
    };
  }
  /** Aide du champ Route (textarea) : à la sortie du champ, coordonnées réécrites au format du plan de vol (avant les
   *  traitements de la page : phase de capture), notification de ce qui a changé ; événement input émis. */
  function coordHelper(el) {
    if (!el || el.dataset.coordHelper) return;
    el.dataset.coordHelper = '1';
    el.addEventListener('change', () => {
      const r = normalizeCoords(el.value);
      if (!r.changes.length) return;
      el.value = r.text;
      el.dispatchEvent(new Event('input', {
        bubbles: true
      }));
      const K = window.RepositoryKit,
        list = r.changes.slice(0, 3).map(([a, b]) => `${a} → ${b}`).join(' ; ') + (r.changes.length > 3 ? ` (+${r.changes.length - 3})` : ''),
        row = ['Coordonnées mises au format du plan de vol : {l}.', 'Coordinates rewritten in the flight plan format: {l}.',
          'Koordinaten ins Flugplanformat umgeschrieben: {l}.', 'Coordenadas pasadas al formato del plan de vuelo: {l}.'
        ];
      window.AppFramework?.notify?.(K?.tf ? K.tf(row, {
        l: list
      }) : row[0].replace('{l}', list), 'info');
    }, true);
  }
  /** Groupe vitesse / niveau de la case 15 (« N0180F055 », « N0120A035 ») ; niveau de vol si le libellé est un FL ou
   *  à partir de 6000 ft, sinon altitude en centaines de pieds. */
  function icaoGroup(kt, ft, label) {
    const fl = /^FL/i.test(String(label || '')) || (!label && ft >= 6000);
    return `N${String(Math.round(kt)).padStart(4, '0')}${fl ? 'F' : 'A'}${String(Math.round(ft / 100)).padStart(3, '0')}`;
  }
  /** Cheminement du profil (points de parseRoute : { name, lat, lon, lvl, alt }) → route de plan de vol OACI.
   *  Points publiés (aérodromes, balises, points RNAV de la base SIA, même position à 2 NM près) gardés par leur
   *  indicatif ; les autres (points du brief, sommets des zones du RTBA « R 589 B »…) en coordonnées « 4620N00105E ».
   *  Changement de niveau après un point (« R589B, FL55 ») → « 4452N00012E/N0180F055 ». Niveau de départ : celui du
   *  premier point, sinon cruiseFt. Résultat : { item15, full (départ + case 15 + destination), dep, dest, distNm,
   *  trackDeg (route vraie départ → destination), cruiseFt, kt } ; null s'il y a moins de deux points. */
  function toIcaoRoute(points, {
    aero = {},
    kt = 120,
    cruiseFt = null,
    resolve = null
  } = {}) {
    const pts = (points || []).filter(p => Number.isFinite(p?.lat) && Number.isFinite(p?.lon));
    if (pts.length < 2) return null;
    // resolve donné : texte du champ de route (noms connus de ce résolveur gardés : points du brief, TARGET… ;
    // « /A035 » gardé) ; sinon plan de vol OACI strict (indicatifs publiés, altitudes en groupes vitesse / niveau)
    const strict = !resolve,
      plain = resolve || resolver({
        aero
      });
    const airways = new Set((aero.airways || []).map(g => g.route));
    const nmBetween = (a, b) => {
      const r = Math.PI / 180,
        x = Math.sin((b.lat - a.lat) * r / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lon - a.lon) * r / 2) ** 2;
      return 2 * R_NM * Math.asin(Math.sqrt(x));
    };
    const desig = p => {
      const n = String(p.name || '').trim().toUpperCase();
      if (strict ? /^[A-Z0-9]{2,5}$/.test(n) : /^[A-Z0-9_-]{2,12}$/.test(n)) {
        const q = plain(n);
        if (q && nmBetween(q, p) <= 2) return n;
      }
      return icaoLatLon(p.lat, p.lon); // case 15 : degrés et minutes seulement (secondes acceptées à la lecture)
    };
    const levelOf = l => l && !l.vfr && Number.isFinite(l.ft) ? l : null;
    const first = levelOf(pts[0].lvl) || (Number.isFinite(cruiseFt) && cruiseFt > 0 ? {
      ft: cruiseFt,
      label: cruiseFt >= 6000 ? 'FL' : ''
    } : null);
    const speed = l => l?.kt || kt;
    /** Suffixe d'un point : groupe vitesse / niveau (changement de niveau) ou altitude à atteindre au point. */
    const suffix = p => {
      const l = levelOf(p.lvl);
      if (l) return '/' + icaoGroup(speed(l), l.ft, l.label);
      if (Number.isFinite(p.alt) && p.alt > 0) return strict ? '/' + icaoGroup(kt, p.alt, p.alt >= 6000 ? 'FL' : '') : `/${p.alt >= 6000 ? 'F' : 'A'}${String(Math.round(p.alt / 100)).padStart(3, '0')}`;
      return p.lvl?.vfr ? ' VFR' : '';
    };
    const out = [];
    if (first) out.push(icaoGroup(speed(first), first.ft, first.label));
    else if (strict) out.push('VFR');
    for (let i = 1; i < pts.length - 1; i++) {
      const p = pts[i],
        sfx = suffix(p),
        awy = p.via && airways.has(p.via) ? p.via : '';
      // portion de voie aérienne : points intermédiaires omis (« TOU UN460 NTS »), sauf changement de niveau
      if (awy && !sfx && pts[i + 1]?.via === awy && i + 1 < pts.length - 1) continue;
      out.push(awy || 'DCT', desig(p) + sfx);
    }
    out.push('DCT');
    const dep = desig(pts[0]),
      dest = desig(pts[pts.length - 1]);
    let dist = 0;
    for (let i = 1; i < pts.length; i++) dist += nmBetween(pts[i - 1], pts[i]);
    const a = pts[0],
      b = pts[pts.length - 1],
      r = Math.PI / 180,
      trk = (Math.atan2(Math.sin((b.lon - a.lon) * r) * Math.cos(b.lat * r), Math.cos(a.lat * r) * Math.sin(b.lat * r) - Math.sin(a.lat *
        r) * Math.cos(b.lat * r) * Math.cos((b.lon - a.lon) * r)) / r + 360) % 360;
    const item15 = out.join(' ');
    return {
      item15,
      full: `${dep} ${item15} ${dest}`,
      dep,
      dest,
      distNm: dist,
      trackDeg: trk,
      cruiseFt: first?.ft ?? null,
      kt
    };
  }

  // ---- appareil du profil vertical (Cartes de vol, studio cartographique) : fiches de performances du planificateur
  /** Fiches de performances de ce navigateur (flightPerfState du Carburant). */
  const perfSheets = () => {
    try {
      return Object.values(JSON.parse(localStorage.getItem('flightPerfState') || '{}').profiles || {}).filter(p => p && p.id);
    } catch {
      return [];
    }
  };
  /** Échappement HTML (socle commun, sinon local). */
  const escHtml = t => window.RepositoryKit?.esc ? window.RepositoryKit.esc(t) : String(t ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;'
  })[c]);
  const RATES = '— taux ci-dessous —'; // texte source français (traduit par la page)
  /** Choix de l'appareil du profil vertical : le select (valeur lue par la page, « change » émis au choix) reçoit les
   *  fiches ; il est montré par le sélecteur commun (shared/aircraft_picker.js : bouton, recherche, catégories,
   *  « — taux ci-dessous — » en tête), le select restant caché. sel : fiche présélectionnée (absente : taux saisis). */
  function aircraftChoice(select, sel) {
    if (!select) return;
    const list = perfSheets();
    select.innerHTML = `<option value="">${RATES}</option>` + list.map(p => `<option value="${escHtml(p.id)}">${escHtml(p.name || p.id)}${p.icao && p.icao !== p.name ? ` (${escHtml(p.icao)})` : ''}</option>`).join('');
    select.value = list.some(p => p.id === sel) ? sel : '';
    const P = window.AircraftPicker;
    if (!P) return;
    let btn = select._choiceButton;
    if (!btn) {
      btn = select._choiceButton = Object.assign(document.createElement('button'), {
        type: 'button',
        className: 'vprof-aircraft'
      });
      select.after(btn);
      select.hidden = true;
      P.attach(btn, {
        kind: 'button',
        sources: () => [{
          group: '',
          items: [{
            key: '',
            label: RATES,
            icon: '<span>⇅</span>',
            current: !select.value
          }]
        }, ...P.byCategory(perfSheets().map(p => ({
          key: p.id,
          label: p.name || p.id,
          sub: p.icao || p.type || '',
          type: p.icao || p.type || p.id,
          current: select.value === p.id
        })))],
        current: () => {
          const p = perfSheets().find(x => x.id === select.value);
          return p ? {
            label: p.name || p.id,
            type: p.icao || p.type || p.id
          } : {
            label: RATES,
            icon: '<span>⇅</span>'
          };
        },
        onPick: it => {
          select.value = it.key;
          select.dispatchEvent(new Event('change', {
            bubbles: true
          }));
          btn._aircraftPicker?.refresh();
        }
      });
    }
    btn._aircraftPicker?.refresh();
  }

  window.SiaProfile = {
    aircraftChoice,
    parseRoute,
    toIcaoRoute,
    icaoLatLon,
    icaoLatLonSec,
    normalizeCoords,
    coordHelper,
    speedLevel,
    build,
    draw,
    zones: {
      norm: zNorm,
      core: zCore,
      family: zFamily,
      hit: zHit,
      list: zoneList
    },
    selectAirspaces,
    resolver,
    destination,
    terrainSampler,
    loadStudio,
    opt
  };
})();
