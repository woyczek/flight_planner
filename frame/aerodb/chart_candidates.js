// AeroDB — les tracés que le lecteur a trouvés sur UNE page de VAC et que personne n'a relus, pour la page « Planches » de CE poste seulement (base/charts { action: 'candidates' },
// tools/aero_traces.py). `read` : « Planches » seule, en points de la page. `found` (SOG-0957) : la Carte, en [lon, lat], page par page, par le calage de la page seulement ; un tracé relu passe par vacTraces().
(() => {
  const SHA = /^[0-9a-f]{64}$/,
    MAX_TRACES = 256,
    MAX_SEGMENTS = 512,
    MAX_VERTICES = 20000,
    FAR = 1e5,
    plain = v => !!v && typeof v === 'object' && !Array.isArray(v),
    keys = (v, names) => plain(v) && Object.keys(v).length === names.length && names.every(k => Object.prototype.hasOwnProperty.call(v,
      k)),
    point = p => Array.isArray(p) && p.length === 2 && p.every(n => Number.isFinite(n) && Math.abs(n) <= FAR),
    // maps.16 : ce que le lecteur de ce poste a LU d'un tracé (tools/aero_chart_local.py check_meta : mêmes listes fermées) ; une valeur hors liste refuse TOUTE la réponse
    META_KEYS = ['runways', 'hands', 'phase', 'aircraftTypes', 'aircraftScope', 'aircraftBasis', 'closed', 'altitudeFt', 'heightFt'],
    META_RUNWAY = /^(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?$/,
    META_FEET = 60000,
    MAX_ARROWS = 16,
    MAX_AIRCRAFT = 16,
    sorted = (v, allowed, most) => Array.isArray(v) && v.length <= most && v.every(x => allowed.includes(x)) && v.every((x, i) => i ===
      0 || v[i - 1] < x),
    widthOk = w => typeof w === 'number' && Number.isFinite(w) && w > 0 && w <=
    20, // la largeur du trait des tracés du lecteur, en points PDF, servie avec les tracés (une seule source : le lecteur)
    feet = n => n === null || Number.isInteger(n) && n >= 0 && n <= META_FEET,
    legacyMetaOk = m => (keys(m, META_KEYS) && ['trace', 'heading', 'none'].includes(m.aircraftBasis) || keys(m, META_KEYS.filter(k =>
      k !==
      'aircraftBasis'))) && Array.isArray(m.runways) && m.runways.length <= 8 && m.runways.every((r, i) => typeof r ===
      'string' && META_RUNWAY.test(r) && (i === 0 || m.runways[i - 1] < r)) &&
    sorted(m.hands, ['MD', 'MG'], 2) && ['departure', 'arrival', 'mixed', 'unknown'].includes(m.phase) && sorted(m.aircraftTypes, ['all',
      'glider', 'helicopter', 'jet', 'powered-aircraft', 'towing', 'turboprop', 'ultralight'
    ], 8) && ['default-all', 'explicit'].includes(m.aircraftScope) && (m.closed === null || typeof m.closed === 'boolean') && feet(m
      .altitudeFt) && feet(m.heightFt),
    verticalOk = rows => Array.isArray(rows) && rows.length <= 128 && rows.every(r =>
      keys(r, ['altitudeFt', 'heightFt', 'altitudeReference', 'heightReference', 'aircraftTypes', 'aircraftBasis', 'source']) &&
      feet(r.altitudeFt) && feet(r.heightFt) && [null, 'AMSL', 'MSL', 'STD'].includes(r.altitudeReference) && [null, 'AGL', 'ASFC', 'AAL']
      .includes(r.heightReference) && sorted(r.aircraftTypes, ['all', 'glider', 'helicopter', 'jet', 'powered-aircraft', 'towing',
        'turboprop', 'ultralight'
      ], 8) && ['caption', 'trace', 'unknown'].includes(r.aircraftBasis) && keys(r.source, ['sha256', 'page', 'box']) && SHA.test(r.source
        .sha256) &&
      Number.isInteger(r.source.page) && r.source.page >= 1 && r.source.page <= 2000 && Array.isArray(r.source.box) && r.source.box
      .length === 4 && r.source.box.every(n => Number.isFinite(n) && Math.abs(n) <= 10000)),
    // SERA (24 déc. 2026) : la route que la légende d'un tracé dit, `{ role, point }` (tools/aero_chart_local.py check_route : mêmes listes fermées) ; absente quand aucune légende ne lie le tracé
    routeOk = r => keys(r, ['role', 'point']) && ['arrival', 'departure'].includes(r.role) && typeof r.point === 'string' &&
    /^[A-Z][A-Z0-9]{0,4}$/.test(r.point),
    // les signes de sens que le lecteur a lus (tools/aero_chart_local.py check_arrows : mêmes bornes) : `{ at: [x, y], axis: [dx, dy] }` en points de la page, l'axe unitaire ; absents quand le lecteur n'en a lu aucun
    // les symboles d'avion de la page (tools/aero_chart_local.py check_aircraft : mêmes bornes) : `{ at: [x, y], axis: [dx, dy] | null, state: 'read' | 'doubt' }` en points de la page ; `read` a un axe unitaire, `doubt` n'en a pas
    aircraftOk = rows => Array.isArray(rows) && rows.length > 0 && rows.length <= MAX_AIRCRAFT && rows.every(r => keys(r, ['at', 'axis',
      'state'
    ]) && Array.isArray(r.at) && r.at.length === 2 && r.at.every(v => Number.isFinite(v) && Math
      .abs(v) <= 10000) && (r.state === 'read' ? Array.isArray(r.axis) && r.axis.length === 2 && r.axis.every(Number.isFinite) && Math
      .abs(Math.hypot(...r.axis) - 1) <= 1e-3 : r.state === 'doubt' && r.axis === null)),
    arrowsOk = rows => Array.isArray(rows) && rows.length > 0 && rows.length <= MAX_ARROWS && rows.every(r => keys(r, ['at', 'axis']) &&
      point(r.at) && point(r.axis) &&
      Math.abs(r.at[0]) <= 10000 && Math.abs(r.at[1]) <= 10000 && Math.abs(Math.hypot(r.axis[0], r.axis[1]) - 1) <= 1e-3) && rows.every((
        r, i) => i === 0 || rows[i - 1].at[0] < r.at[0] ||
      rows[i - 1].at[0] === r.at[0] && rows[i - 1].at[1] < r.at[1]),
    metaOk = m => plain(m) && legacyMetaOk(Object.fromEntries(Object.entries(m).filter(([k]) => k !== 'verticalObservations' && k !==
      'route' && k !==
      'arrows'))) &&
    (!Object.hasOwn(m, 'verticalObservations') || verticalOk(m.verticalObservations)) && (!Object.hasOwn(m, 'route') || routeOk(m
      .route)) &&
    (!Object.hasOwn(m, 'arrows') || arrowsOk(m.arrows)),
    referenceOk = (v, sha) => keys(v, ['target', 'position', 'sources', 'datum', 'requiresReview']) && typeof v.target === 'string' &&
    /^[A-Z][A-Z0-9]{0,5}$/.test(v.target) &&
    point(v.position) && Math.abs(v.position[0]) <= 180 && Math.abs(v.position[1]) <= 90 && v.datum === null && v.requiresReview ===
    true &&
    Array.isArray(v.sources) && v.sources.length > 0 && v.sources.length <= 32 && v.sources.every((s, i) => keys(s, ['sha256', 'page']) &&
      SHA.test(s.sha256) &&
      (sha === undefined || s.sha256 === sha) && Number.isInteger(s.page) && s.page >= 1 && s.page <= 2000 && !v.sources.slice(0, i).some(
        q => q.sha256 === s.sha256 && q.page === s.page)),
    /** Ce que la Carte reçoit d'un tracé trouvé : la main SEULEMENT quand le lecteur en donne exactement UNE (jamais un choix entre deux), la phase `unknown` telle quelle, la famille `all` telle que lue (la Carte en décide). */
    served = m => ({
      hand: m.hands.length === 1 ? m.hands[0] : null,
      runways: [...m.runways],
      phase: m.phase,
      aircraftTypes: [...m.aircraftTypes],
      aircraftScope: m.aircraftScope,
      aircraftBasis: m.aircraftBasis ?? 'none',
      closed: m.closed,
      altitudeFt: m.altitudeFt,
      heightFt: m.heightFt,
      verticalObservations: m.verticalObservations || [],
      ...(m.route ? {
        route: {
          role: m.route.role,
          point: m.route.point
        }
      } :
      {}) // le rôle d'une route (arrivée ou départ) et son point nommé, tels que la légende les dit ; absent : aucune légende ne lie ce tracé
    });

  /** La réponse du lanceur revalidée : { state: 'ok', traces: [{ id, state: 'unreviewed', kind: 'other', segments, arrows: [] }] } (points de la page, en points PDF) | { state: 'none' }
   *  (gardés, aucun) | { state: 'not-computed' } (pas gardés pour cette carte) | { state: 'busy' | 'unavailable' | 'refused' }. */
  function accept(res, withMeta = false) {
    const bad = {
      state: 'refused',
      reason: 'bad-shape'
    };
    if (!plain(res)) return {
      state: 'unavailable'
    };
    if (res.ok === false) return {
      state: res.reason === 'busy' || res.busy === true ? 'busy' : 'unavailable'
    };
    const {
      aircraft,
      ...bare
    } = res;
    if (Object.hasOwn(res, 'aircraft') && !(res.state === 'ok' && aircraftOk(aircraft)))
      return bad; // des symboles d'avion : seulement à côté de tracés servis, dans la forme fermée
    res = bare;
    if (!(keys(res, ['ok', 'state', 'traces']) || keys(res, ['ok', 'state', 'traces', 'trackWidthPt']) && res.state === 'ok' && widthOk(
        res.trackWidthPt)) || res.ok !== true || !['ok', 'none', 'not-computed'].includes(res.state) || !Array.isArray(
        res.traces) || res.traces.length > MAX_TRACES || (res
        .state === 'ok') !== res.traces.length > 0) return bad;
    let n = 0;
    for (const t of res.traces) {
      if (!(keys(t, ['id', 'segments']) || keys(t, ['id', 'segments', 'meta']) && metaOk(t.meta) || keys(t, ['id', 'segments', 'meta',
          'reference'
        ]) && metaOk(t.meta) && referenceOk(t.reference) && Array.isArray(t.segments) && t.segments.length === 1 && Array.isArray(t
          .segments[0]) && t.segments[0].length === 2) || typeof t.id !== 'string' || !t.id ||
        t.id.length > 96 || !Array.isArray(t.segments) || !t
        .segments.length || t.segments.length > MAX_SEGMENTS) return bad;
      for (const s of t.segments)
        if (!Array.isArray(s) || s.length < 2 || (n += s.length) > MAX_VERTICES || !s.every(point)) return bad;
    }
    return res.state === 'ok' ? {
      state: 'ok',
      ...(res.trackWidthPt ? {
        trackWidthPt: res.trackWidthPt
      } : {}),
      ...(withMeta && aircraft ? {
        aircraft
      } : {}),
      traces: res.traces.map(t => ({
        id: t.id,
        state: 'unreviewed',
        kind: 'other',
        segments: t.segments,
        arrows: [],
        ...(t.reference ? {
          reference: t.reference
        } : {}),
        ...(withMeta && t.meta ? {
          meta: t.meta
        } : {})
      }))
    } : {
      state: res.state
    };
  }

  /** `job` : le travail base/charts de ce poste (ou 'no-launcher', 'paired'). Rien n'est gardé. Tout état NON LU porte la réponse du lanceur (`answer`, job.answer) : le cadre en dit la cause (ctx.launcher.state). */
  async function read(job, sha256, page, withMeta = false) {
    if (typeof job === 'string') return {
      state: job
    };
    if (typeof sha256 !== 'string' || !SHA.test(sha256) || !Number.isInteger(page) || page < 1 || page > 2000) return {
      state: 'refused',
      reason: 'bad-args'
    };
    try {
      const res = accept(await job({
        set: 'base',
        verb: 'charts',
        args: {
          action: 'candidates',
          sha256,
          page
        }
      }), withMeta);
      if (res.state === 'ok' && res.traces.some(t => t.reference && !referenceOk(t.reference, sha256))) return {
        state: 'refused',
        reason: 'bad-reference-source'
      };
      return ['ok', 'none', 'not-computed'].includes(res.state) || job.answer === undefined ? res : {
        ...res,
        answer: job.answer
      };
    } catch {
      return {
        state: 'unavailable'
      };
    }
  }

  const MAX_PAGES = 8,
    TOGETHER =
    4, // les pages d'une VAC sont demandées par lots de quatre, ensemble (le bassin du lanceur a quatre enfants : tools/pdf_pool.py MAX_WORKERS), et servies dans l'ordre des pages
    MAX_FOUND = 256,
    IDLE_PASSES =
    10, // passes de suite SANS qu'aucune page refusée `busy` ne soit servie (le lanceur est pris par autre chose) avant de rendre la réponse entière `busy` ; l'ergonome, 22 déc. 2026 : tant qu'une page aboutit, `found` ATTEND
    PAUSE_MS = 200, // l'attente entre deux passes sans progrès : la seule minuterie, jamais tant qu'une page aboutit
    ICAO = /^[A-Z0-9]{4,5}$/;

  /** Un point de la page (espace utilisateur PDF, cadre 'bl') en [lon, lat] par les quatre coins du calage ((x0, y0), (x1, y0), (x1, y1), (x0, y1)) : interpolation bilinéaire ; null hors de la terre. */
  function geo(g, [x, y], reach) {
    const [x0, y0, x1, y1] = g.box,
      u = (x - x0) / (x1 - x0),
      v = (y - y0) / (y1 - y0),
      eu = reach === undefined ? 0.05 : reach / Math.abs(x1 - x0),
      ev = reach === undefined ? 0.05 : reach / Math.abs(y1 - y0),
      [a, b, c, d] = g.corners,
      at = i => (1 - u) * (1 - v) * a[i] + u * (1 - v) * b[i] + u * v * c[i] + (1 - u) * v * d[i],
      p = [Math.round(at(0) * 1e6) / 1e6, Math.round(at(1) * 1e6) / 1e6];
    // hors du cadre du calage de plus de `reach` points (par défaut 5 % de sa boîte) : le calage ne dit rien de ce point (une extrapolation lointaine poserait le tracé à des degrés du terrain)
    return p.every(Number.isFinite) && u >= -eu && u <= 1 + eu && v >= -ev && v <= 1 + ev && Math.abs(p[0]) <= 180 && Math.abs(p[1]) <=
      90 ? p : null;
  }

  /** Les signes de sens d'un tracé trouvé, POSÉS par le calage qui a posé ses segments (le même `geo`, la même portée) : `[{ at: [lon, lat], azimuth }]`, la forme des flèches des tracés relus (azimut en degrés de 0 à 360, du pied de la
   *  flèche vers sa pointe : la pointe moins l'axe sur ARROW_BACK points de la page). Un signe que le calage ne pose pas (hors du cadre) est laissé ; au plus MAX_ARROWS ; rien pour un lien (`reference`). */
  const ARROW_BACK = 20;
  const arrowsAt = (m, g, reach) => (m?.arrows || []).map(a => {
    const tip = geo(g, a.at, reach),
      tail = geo(g, [a.at[0] - a.axis[0] * ARROW_BACK, a.at[1] - a.axis[1] * ARROW_BACK], reach);
    if (!tip || !tail) return null;
    const az = Math.atan2((tip[0] - tail[0]) * Math.cos(tip[1] * Math.PI / 180), tip[1] - tail[1]) * 180 / Math.PI;
    return {
      at: tip,
      azimuth: Math.round((az + 360) % 360 * 10) / 10
    };
  }).filter(Boolean).slice(0, MAX_ARROWS);

  // Le rappel d'une VACH (SOG-0961, l'utilisateur, 19 déc. 2026 : « la double carte HVAC / VAC donne deux tracés ») : la carte des hélistations reproduit parfois le tour de piste AVION de la VAC du
  // même terrain. Une source par voilure : le tour avion vient de la VAC, la VACH n'apporte que ses propres tracés. Un tracé de VACH est le RAPPEL d'un tracé de la VAC (non servi à la Carte ; la
  // fiche de Maintenance montre les deux cartes) quand, tous trois : une piste en commun ; la MÊME main, connue des deux côtés (une main absente d'un côté ne décide rien : on garde) ; des cotes (altitude, hauteur) qui ne se contredisent pas (deux cotes lues et différentes : un autre tour sur le même dessin, on garde) ; la géométrie
  // placée coïncide dans les DEUX sens (distance moyenne des sommets d'un tracé à l'autre) sous la borne de `coincide` (la précision du dessin). La VAC non lue, non calée ou jugée fausse
  // n'a aucun tracé ici : rien n'est retiré. Aucune voilure n'est déduite du genre du fichier : seule la coïncidence retire un tracé.
  // Un tracé de la VACH sans main ni piste (un itinéraire, que la VAC porte aussi : la carte des hélistations reprend le dessin) est le jumeau d'un tracé de la VAC quand les deux sont
  // de même phase et de même nature, sans cotes qui se contredisent, et coïncident dans les deux sens : la copie de la VAC reste, aucune cote n'est reportée.
  const M_DEG = 111320, // mètres par degré de latitude (la longitude suit le cosinus de la latitude)
    RECALL_MAX_M =
    300, // au-delà, ce sont deux circuits (deux pistes voisines, deux mains) : le plafond garde le rappel d'avaler un vrai tracé d'hélicoptère
    STROKES = 2, // largeurs de trait : voir l'en-tête de `coincide`
    perPoint = g => { // mètres sur le terrain pour UN point PDF de la page, par son calage
      const [a, b] = g.corners,
        w = Math.abs(g.box[2] - g.box[0]) || 1;
      return Math.hypot((b[0] - a[0]) * Math.cos(a[1] * Math.PI / 180), b[1] - a[1]) * M_DEG / w;
    },
    slackM = g => (Number.isFinite(g.residual) ? g.residual : 0) * perPoint(g),
    flat = (t, lat) => t.segments.map(s => s.map(([x, y]) => [x * M_DEG * Math.cos(lat * Math.PI / 180), y * M_DEG])),
    toLine = (q, a, b) => {
      const dx = b[0] - a[0],
        dy = b[1] - a[1],
        l2 = dx * dx + dy * dy,
        u = l2 ? Math.max(0, Math.min(1, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / l2)) : 0;
      return Math.hypot(q[0] - a[0] - u * dx, q[1] - a[1] - u * dy);
    },
    toLines = (q, lines) => Math.min(...lines.map(l => l.length > 1 ? Math.min(...l.slice(1).map((b, i) => toLine(q, l[i], b))) : Math
      .hypot(q[0] - l[0][0], q[1] - l[0][1]))),
    meanTo = (from, to) => {
      const pts = from.flat();
      return pts.reduce((n, q) => n + toLines(q, to), 0) / pts.length;
    };

  // Deux tracés placés sont le MÊME dessin quand leur distance moyenne est sous la borne DANS LES DEUX SENS : la même étendue, un tracé partiel n'est pas un jumeau.
  // La borne est la PRÉCISION DU DESSIN, en mètres : chaque carte place l'axe d'un même trait à une largeur de trait près (la largeur est celle que le lecteur retient pour un tracé,
  // `trackWidthPt`, lue dans le lecteur et servie avec les tracés), donc deux copies s'écartent au plus de DEUX largeurs ; deux tracés DISTINCTS d'une carte sont à plus d'une largeur
  // l'un de l'autre, sans quoi ils seraient illisibles : le « deux » vient de là. Les points PDF deviennent des mètres par l'échelle de la page la moins fine des deux, et les écarts de
  // calage (la somme des deux, sans facteur) s'y ajoutent. Sans largeur servie, il ne reste que les écarts de calage. Le plafond sépare deux dessins ; aucun plancher en mètres.
  // Établie sur un terrain et deux pages : la contre-épreuve se fait sur un second terrain.
  const coincide = (t, o, v, ov) => {
    const lat = t.segments[0][0][1],
      width = Math.max(o.width || 0, ov.width || 0),
      bound = Math.min(RECALL_MAX_M, STROKES * width * Math.max(perPoint(o.g), perPoint(ov.g)) + slackM(o.g) + slackM(ov.g)),
      mine = flat(t, lat),
      theirs = flat(v, lat);

    return meanTo(mine, theirs) <= bound && meanTo(theirs, mine) <= bound;
  };

  // Deux cotes lues et différentes : un autre tour sur le même dessin. Une cote d'un seul côté ne contredit rien (et rien n'en est reporté).
  const contradict = (t, v) => t.aircraftBasis === 'trace' && v.aircraftBasis === 'trace' &&
    !sameSet(t.aircraftTypes, v.aircraftTypes) || ['altitudeFt', 'heightFt'].some(k => Number.isInteger(v[k]) && Number.isInteger(t[k]) &&
      v[k] !== t[k]);

  function pageCopies(traces, origin) {
    const removed = new Set();
    let work = 0;
    const refValues = traces.map(t => ['altitudeReference', 'heightReference'].map(k => new Set((t.verticalObservations || []).map(o => o[
      k]).filter(v => v !== null))));
    const referencesConflict = (i, j) => refValues[i].some((a, k) => a.size && refValues[j][k].size && new Set([...a, ...refValues[j][k]])
      .size > 1);
    const score = t => (t.judged === 'good' ? 100 : 0) + ['altitudeFt', 'heightFt'].filter(k => Number.isInteger(t[k])).length;
    for (let i = 0; i < traces.length; i++) {
      if (removed.has(i)) continue;
      for (let j = i + 1; j < traces.length; j++) {
        const a = traces[i],
          b = traces[j];
        if (removed.has(j) || origin[i].plan || origin[j].plan || a.sha256 !== b.sha256 || a.page === b.page ||
          !Array.isArray(a.aircraftTypes) || !Array.isArray(b.aircraftTypes) || !sameSet(a.aircraftTypes, b.aircraftTypes) ||
          a.aircraftScope !== b.aircraftScope || a.aircraftBasis !== b.aircraftBasis || a.phase !== b.phase || a.nature !== b.nature ||
          a.hand !== b.hand || !sameSet(a.runways || [], b.runways || []) || contradict(a, b) || referencesConflict(i, j) || a.route
          ?.role !== b.route?.role ||
          a.route?.point !== b.route?.point) continue;
        const na = a.segments.reduce((n, s) => n + s.length, 0),
          nb = b.segments.reduce((n, s) => n + s.length, 0),
          cost = 2 * na * nb;
        if (work + cost > 250000) continue; // An unresolved duplicate remains visible; never drop it on budget exhaustion.
        work += cost;
        if (!coincide(a, origin[i], b, origin[j])) continue;
        const keep = score(b) > score(a) || score(b) === score(a) && perPoint(origin[j].g) < perPoint(origin[i].g) ? j : i,
          drop = keep === i ? j : i;
        traces[keep].duplicateSources = [...(traces[keep].duplicateSources || []), {
          sha256: traces[drop].sha256,
          page: traces[drop].page,
          id: traces[drop].id
        }, ...(traces[drop].duplicateSources || [])];
        removed.add(drop);
        if (drop === i) break;
      }
    }
    return removed;
  }

  function recall(traces, origin) {
    const copies = pageCopies(traces, origin);
    const aero = traces.map((t, i) => !copies.has(i) && !origin[i].vach && !origin[i].plan && t.hand && t.runways?.length ? i : -1)
      .filter(i => i >= 0),
      vac = traces.map((t, i) => i).filter(i => !copies.has(i) && !origin[i].vach && !origin[i].plan);

    return traces.filter((t, i) => {
      if (copies.has(i)) return false;
      const o = origin[i];

      if (!o.vach || o.plan) return true;

      // Un tour avec sa main et sa piste : le même tour, de la même main, sur une piste commune.
      if (t.hand && t.runways?.length)
        return !aero.some(j => {
          const v = traces[j];

          return v.hand === t.hand && v.runways.some(r => t.runways.includes(r)) && !contradict(t, v) && coincide(t, o, v, origin[
            j]);
        });

      // Un tracé sans main ni piste (un itinéraire) : le jumeau d'un tracé de la VAC de même phase et de même nature, de la même étendue.
      if (!t.hand && !t.runways?.length)
        return !vac.some(j => traces[j].phase === t.phase && traces[j].nature === t.nature && !contradict(t, traces[j]) && coincide(t,
          o, traces[j], origin[j]));

      return true;
    });
  }

  // La NATURE d'un tracé trouvé, aux valeurs des tracés relus : `circuit`, `report_route`, `helicopter_route`. Une seule dérivation, ici : le peintre ne la refait pas.
  // Le lecteur ne dit pas la nature, il donne des signes. « circuit » ne sort que sur un signe positif : une main (exactement une), une piste rattachée,
  // ou une boucle fermée AUTOUR de la piste. `closed` seul ne dit rien : le lecteur le met vrai pour toute géométrie complète, une route comprise.
  // Tout le reste est un itinéraire, jamais « inconnu » : `helicopter_route` pour une voilure tournante seule, `report_route` sinon.
  // L'ATTRIBUT de la carte où le tracé est trouvé passe AVANT le défaut (l'ergonome, 20 déc. 2026, le mot de l'utilisateur : « le tracé du tour est repéré dans la VAC du tour ; les points de report sont dans la VAC
  // plus large ») : sur une page `sight: 'landing'` (« atterrissage à vue », la carte du tour, d'une VAC et non d'une VACH), un tracé sans voilure tournante seule est de la famille du tour (`circuit`), même sans main
  // ni piste lue ; les signes du tracé précisent à l'intérieur (la voilure tournante seule reste `helicopter_route`). Une page sans attribut : comme avant. L'attribut n'est qu'une ÉTIQUETTE lue de l'en-tête de
  // la page (tools/pdf_vac_child.py) : rien de ce qui juge, cale, livre ou exporte ne s'y appuie, il ne fait que nommer.

  // « Autour de la piste » : un tour se vole à environ un mille nautique (1 852 m) de l'axe et sa forme est publiée à quelques dizaines de mètres près.
  // Un tour qui n'entoure pas l'axe en passe donc à moins de 2 km.
  const NEAR_M = 2000;

  const recip = id => `${String((+id.slice(0, 2) + 17) % 36 + 1).padStart(2, '0')}${{ L: 'R', R: 'L', C: 'C' }[id.slice(2)] || ''}`;

  // Le point est-il dans le polygone (tir de rayon), en mètres plats.
  const inside = (q, poly) => {
    let c = false;

    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const [xi, yi] = poly[i],
        [xj, yj] = poly[j];

      if ((yi > q[1]) !== (yj > q[1]) && q[0] < (xj - xi) * (q[1] - yi) / (yj - yi) + xi) c = !c;
    }

    return c;
  };

  // Les points d'une piste, en mètres plats : chaque seuil placé, et le milieu de l'axe quand ses deux seuils le sont.
  // rows : [{ id, lat, lon }] d'aerodb.runways ; un seuil sans position est sans effet.
  const runwayPoints = (rows, lat) => {
    const at = new Map((Array.isArray(rows) ? rows : [])
        .filter(r => typeof r?.id === 'string' && Number.isFinite(r.lat) && Number.isFinite(r.lon))
        .map(r => [r.id, [r.lon, r.lat]])),
      out = [...at.values()];

    for (const [id, a] of at) {
      const b = at.get(recip(id));

      if (b && id < recip(id)) out.push([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]);
    }

    return out.map(([x, y]) => [x * M_DEG * Math.cos(lat * Math.PI / 180), y * M_DEG]);
  };

  // Une boucle entoure la piste quand un de ses sous-chemins (trois points au moins, refermé) contient un point de la piste ou en passe à NEAR_M au plus.
  const around = (segments, rows) => {
    const lat = segments[0][0][1],
      points = runwayPoints(rows, lat);

    return points.length > 0 && flat({
      segments
    }, lat).some(s => s.length >= 3 && points.some(q => inside(q, s) || toLines(q, [
      [...s, s[0]]
    ]) <= NEAR_M));
  };

  // sv : ce que le lecteur a lu (`served`), null d'une réponse sans lecture. rows : la lecture des pistes du terrain, demandée
  // seulement quand la boucle est le seul signe qui reste possible.
  // Une route dont la légende dit le rôle (arrivée ou départ, avec son point nommé : SERA, 24 déc. 2026) est un itinéraire, jamais un tour de piste, même avec une piste et une main lues.
  const natureOf = async (sv, segments, rows, sight) => {
    if (sv?.route) return sv.aircraftTypes.length === 1 && sv.aircraftTypes[0] === 'helicopter' ? 'helicopter_route' : 'report_route';

    if (sv?.hand || sv?.runways.length || sv?.closed === true && around(segments, await rows())) return 'circuit';

    if (sv?.aircraftTypes.length === 1 && sv.aircraftTypes[0] === 'helicopter') return 'helicopter_route';

    return sight === 'landing' ? 'circuit' : 'report_route';
  };

  // LE REGROUPEMENT des morceaux d'un même trait interrompu (l'ergonome, 20 déc. 2026, un tour de piste que le lecteur rend en plusieurs tracés) : des morceaux dont les extrémités SE FONT FACE
  // sont servis en UN tracé à plusieurs traits (`segments`). AUCUN trait n'est inventé à travers une coupure : les traits restent tels que lus. La main, la piste et les cotes lues sur un morceau
  // valent pour le groupe, la nature se dérive sur le groupe (après). Des mains, des pistes, des cotes ou des phases qui se contredisent ne se regroupent pas.
  // « Se font face » : les extrémités sont à moins de CUT_PT l'une de l'autre ET dans le PROLONGEMENT l'une de l'autre : la direction de chaque morceau et le vecteur qui va d'une extrémité à l'autre
  // sont dans l'angle (deux traits parallèles voisins, décalés de côté, ne se font pas face).
  // CUT_PT, en points de papier (environ 4 mm) : ce qui interrompt un trait d'un tour est une étiquette ou un symbole (deux ou trois chiffres en petit corps) ; une coupure plus longue est un autre
  // trait. La direction d'une extrémité se lit sur une corde de la MÊME longueur (un dernier segment minuscule n'oriente rien) ; un morceau plus court que la corde n'a pas de direction et ne se regroupe pas.
  // L'angle est CALCULÉ, jamais écrit : la position d'un sommet n'est connue qu'à une largeur de trait près, chacune des deux extrémités ; sur une corde de CUT_PT la direction l'est donc à
  // atan(2 largeurs / corde) près. La largeur est celle que le lecteur de la suite retient pour un tracé (`trackWidthPt`, servie avec les tracés comme pour les jumeaux) ; sans largeur servie,
  // l'angle ne peut pas être calculé et rien n'est regroupé.
  // Établi sur un terrain et une paire de morceaux : la contre-épreuve se fait sur un second.
  const CUT_PT = 11.3;

  // L'extrémité d'un morceau : { at, out } où `out` est la direction (unité) qui SORT du morceau, lue sur une corde de CUT_PT ; null si le morceau est plus court que la corde.
  const endOf = (seg, last) => {
    const pts = last ? [...seg].reverse() : seg,
      at = pts[0];

    for (const q of pts.slice(1)) {
      const d = Math.hypot(at[0] - q[0], at[1] - q[1]);

      if (d >= CUT_PT) return {
        at,
        out: [(at[0] - q[0]) / d, (at[1] - q[1]) / d]
      };
    }

    return null;
  };

  const facing = (a, b, cos) => {
    const gx = b.at[0] - a.at[0],
      gy = b.at[1] - a.at[1],
      gap = Math.hypot(gx, gy),
      dot = (u, v) => u[0] * v[0] + u[1] * v[1];

    if (gap > CUT_PT) return null;

    // deux extrémités qui se touchent : seules les directions décident (l'une sort où l'autre entre)
    const ok = gap < 1e-6 ? dot(a.out, b.out) <= -cos : dot(a.out, [gx / gap, gy / gap]) >= cos && dot(b.out, [-gx / gap, -gy / gap]) >=
      cos;

    return ok ? gap : null;
  };

  const sameSet = (u, v) => u.length === v.length && u.every((x, i) => x === v[i]);

  // Ce que le lecteur a lu de deux morceaux se contredit-il ? (une valeur absente d'un côté ne contredit rien)
  const conflict = (a, b) => !!a && !!b && (
    (a.verticalObservations?.length || 0) + (b.verticalObservations?.length || 0) > 128 ||
    a.aircraftScope === 'explicit' && b.aircraftScope === 'explicit' && !sameSet(a.aircraftTypes, b.aircraftTypes) ||
    a.hands.length > 0 && b.hands.length > 0 && !sameSet(a.hands, b.hands) ||
    a.runways.length > 0 && b.runways.length > 0 && !a.runways.some(r => b.runways.includes(r)) ||
    a.phase !== 'unknown' && b.phase !== 'unknown' && a.phase !== b.phase ||
    !!a.route && !!b.route && (a.route.role !== b.route.role || a.route.point !== b.route.point) ||
    Number.isInteger(a.altitudeFt) && Number.isInteger(b.altitudeFt) && a.altitudeFt !== b.altitudeFt ||
    Number.isInteger(a.heightFt) && Number.isInteger(b.heightFt) && a.heightFt !== b.heightFt);

  const union = (u, v) => [...new Set([...u, ...v])].sort();

  const joinMeta = (a, b) => !a || !b ? a || b : {
    runways: union(a.runways, b.runways),
    hands: union(a.hands, b.hands),
    phase: a.phase !== 'unknown' ? a.phase : b.phase,
    aircraftTypes: union(a.aircraftTypes, b.aircraftTypes),
    aircraftScope: a.aircraftScope === 'explicit' || b.aircraftScope === 'explicit' ? 'explicit' : 'default-all',
    aircraftBasis: a.aircraftBasis === 'trace' && b.aircraftBasis === 'trace' ? 'trace' : ['trace', 'heading'].includes(a
      .aircraftBasis) && ['trace', 'heading'].includes(b.aircraftBasis) ? 'heading' : 'none',
    closed: a.closed === true || b.closed === true ? true : a.closed === null && b.closed === null ? null : false,
    // l'altitude (AMSL) et la hauteur (AGL) sont DEUX attributs (l'utilisateur, 22 déc. 2026 : « on peut afficher une valeur, l'autre, ou les deux ») : chacune est celle d'un des morceaux (deux valeurs
    // différentes se contredisent : `conflict` ne les laisse pas se joindre) ; jamais une paire inventée ni une cote perdue parce que l'autre vient d'un autre morceau
    altitudeFt: a.altitudeFt ?? b.altitudeFt,
    heightFt: a.heightFt ?? b.heightFt,
    verticalObservations: [...(a.verticalObservations || []), ...(b.verticalObservations || [])],
    ...(a.route || b.route ? {
      route: a.route || b.route
    } : {}),
    ...(a.arrows || b.arrows ? {
      arrows: [...(a.arrows || []), ...(b.arrows || []).filter(r => !(a.arrows || []).some(q => q.at[0] === r.at[0] && q.at[1] === r
        .at[1]))].sort((p, q) => p.at[0] - q.at[0] || p.at[1] - q.at[1]).slice(0, MAX_ARROWS)
    } : {})
  };

  /** Les tracés d'une page, les morceaux qui se font face regroupés : { traces, joined (le nombre de tracés absorbés) }. Chaque extrémité sert une seule fois, les plus proches d'abord. */
  function group(traces, width) {
    if (!widthOk(width)) return {
      traces,
      joined: 0
    };

    const cos = Math.cos(Math.atan(2 * width / CUT_PT)),
      root = traces.map((t, i) => i),
      meta = traces.map(t => t.meta || null),
      find = i => root[i] === i ? i : root[i] = find(root[i]),
      ends = traces.flatMap((t, i) => t.segments.flatMap((seg, k) => [false, true].map(last => ({
        i,
        k,
        last,
        ...endOf(seg, last)
      })))).filter(e => e.at),
      pairs = [];

    for (let x = 0; x < ends.length; x++)
      for (let y = x + 1; y < ends.length; y++) {
        const gap = ends[x].i === ends[y].i || traces[ends[x].i].reference || traces[ends[y].i].reference ? null : facing(ends[x], ends[
          y], cos);

        if (gap !== null) pairs.push([gap, x, y]);
      }

    const used = new Set();

    for (const [, x, y] of pairs.sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2])) {
      const a = find(ends[x].i),
        b = find(ends[y].i);

      if (used.has(x) || used.has(y) || a === b || conflict(meta[a], meta[b])) continue;

      used.add(x).add(y);
      root[Math.max(a, b)] = Math.min(a, b);
      meta[Math.min(a, b)] = joinMeta(meta[a], meta[b]);
    }

    const out = [];

    traces.forEach((t, i) => {
      if (find(i) !== i) return;

      const members = traces.filter((_, j) => find(j) === i);

      out.push(members.length === 1 ? t : {
        ...t,
        segments: members.flatMap(m => m.segments),
        ...(meta[i] ? {
          meta: meta[i]
        } : {})
      });
    });

    return {
      traces: out,
      joined: traces.length - out.length
    };
  }

  // À QUEL DESSIN appartient un tracé d'une page qui porte l'encart d'un plan (`drawingBox`) : au plan ('plan'), à la page ('page') ou à aucun des deux avec certitude (null : non servi).
  // Le dessin du plan se trace à SON échelle et déborde parfois de son cadre (un tour de piste monte au-dessus de l'encart) : un tracé appartient au plan quand il y est ENTIER ou qu'il le TRAVERSE
  // (des sommets dedans et dehors d'un même trait). La raison du passage : sous l'encart la page est masquée, donc un trait de la PAGE ne traverse pas le cadre d'un seul tenant. Un trait
  // entièrement dehors est à la page. Un tracé dont un trait est entièrement dedans et un autre entièrement dehors, sans trait qui traverse, n'est ni l'un ni l'autre avec certitude : null.
  // Un tracé qui traverse emporte ses autres traits : ils sont du même dessin.
  const drawingOf = (segments, box) => {
    if (!box) return 'page';
    const kinds = segments.map(s => {
      const n = s.filter(([x, y]) => x >= box[0] && x <= box[2] && y >= box[1] && y <= box[3]).length;

      return n === s.length ? 'in' : n ? 'cross' : 'out';
    });

    if (kinds.includes('cross')) return 'plan';

    return kinds.includes('in') ? kinds.includes('out') ? null : 'plan' : 'page';
  };

  // Le débord toléré du calage d'un plan : UNE FOIS son plus petit côté, au-delà de chaque bord. Un calage linéaire posé sur la piste porte au-delà de ses appuis, l'erreur croît avec la distance ;
  // au-delà d'un cadre entier d'extrapolation il ne garantit plus rien. La borne est le côté court, une fraction du cadre et non un nombre ajusté, et vaut pour tout plan.
  // Établie sur un terrain ; la contre-épreuve se fait sur un second. (La page garde ses 5 % : un tracé de la page ne déborde pas de sa carte.)
  const planReach = g => Math.min(Math.abs(g.box[2] - g.box[0]), Math.abs(g.box[3] - g.box[1]));

  /** SOG-0957 : les tracés TROUVÉS par le lecteur sur les pages d'une VAC d'un terrain, pour la Carte : { state: 'ok', traces: [{ id, page, sha256, segments: [[[lon, lat]]], + ce que le lecteur a lu (maps.16) : hand (UNE seule, sinon null), runways, phase, aircraftTypes, aircraftScope, aircraftBasis, closed, altitudeFt, heightFt }] } | { state: 'none' | 'absent' | 'busy' | 'unavailable' | 'paired' | 'no-launcher' | 'refused' }.
   *  Seules les pages COURANTES d'une VAC (VAC ou VACH) AVEC un calage en vigueur sont demandées (8 au plus) : sans calage, rien n'est servi ; un tracé qui sort de la terre, ou de plus de 5 % de la boîte du calage, est jeté entier. Ni genre, ni main, ni avion : le lecteur ne les donne pas. `api.chartPages(icao)` : les pages de l'index. */
  async function found(job, api, icao) {
    if (typeof job === 'string') return {
      state: job
    };
    icao = String(icao || '').trim().toUpperCase(); // le code est normalisé ici (aerodb.js garde sa ligne)
    if (typeof icao !== 'string' || !ICAO.test(icao)) return {
      state: 'refused',
      reason: 'bad-icao'
    };
    const r = await Promise.resolve(api.chartPages?.(icao)).catch(() => null);
    if (!r || r.state !== 'ok' || !Array.isArray(r.pages)) return {
      state: r?.state === 'absent' ? 'absent' : r?.state === 'busy' ? 'busy' : 'unavailable'
    };
    // le verdict du pilote sur les tracés de la page (SOG-0960) : « faux » = rien n'est servi, « bon » = servis comme relus (`judged: 'good'`) ; le calage reste jugé à part.
    // SOG-0947 : le plan du terrain (la ligne `drawing: 'plan'` de la même clé) pose les tracés ENTIERS de son cadre par SON calage, même fait à la main, avant celui de la page ; son calage manque :
    // ces tracés sortent « plan non calé » (`unplaced`, la feuille dans `uncalibrated`), jamais `outside` ; il suit le verdict de sa page
    const vac = p => p.state === 'current' && ['VAC', 'VACH'].some(k => p.genres?.includes(k)),
      placed = g => g?.corners && g.box,
      boxed = q => Array.isArray(q.drawingBox) && q.drawingBox.length === 4 && q.drawingBox.every(Number.isFinite),
      // SOG-1008 : la MÊME carte tenue sous deux cycles (deux dossiers, deux fichiers, deux sha256) ne sort qu'UNE fois : une page VAC ou VACH est écartée quand une page PLUS RÉCENTE (le `cycle` que la source dit)
      // du même genre (un genre en commun : une « VAC+VACH » fait doublon d'une VAC plus ancienne) PEUT SERVIR, c'est-à-dire calée (ou par son plan) et dont les tracés ne sont pas jugés « faux » : si la neuve ne sert rien,
      // l'ancienne reste servie (« les données périmées restent valides »). Une page SANS cycle reste comme avant. Une seule place décide : ici, avant que la page soit comptée, calée ou lue.
      planIn = (list, p) => list.find(q => q.drawing === 'plan' && q.sha256 === p.sha256 && q.page === p.page && vac(q) && boxed(q)),
      kinds = p => ['VAC', 'VACH'].filter(k => p.genres?.includes(k)),
      serves = p => !p.drawing && p.tracks !== 'bad' && (placed(p.georef) || planIn(r.pages, p)),
      dated = p => vac(p) && typeof p.cycle === 'string',
      newer = p => dated(p) && r.pages.some(q => dated(q) && q.cycle > p.cycle && serves(q) && kinds(q).some(k => kinds(p).includes(
        k))),
      pool = r.pages.filter(p => !newer(p)),
      planOf = p => planIn(pool, p),
      all = pool.filter(p => !p.drawing && vac(p)),
      pages = all.filter(p => p.tracks !== 'bad' && (placed(p.georef) || planOf(p))).slice(0, MAX_PAGES),
      traces = [],
      planes = [], // les symboles d'avion posés (`{ at: [lon, lat], azimuth | null, state }`), à côté des tracés servis
      origin = [], // de chaque tracé servi : la carte (VACH ou non), la feuille (plan ?) et le calage qui l'a placé, pour le rappel
      uncalibrated = [],
      seen = {
        pages: all.length,
        calibrated: pages.filter(p => placed(p.georef) || placed(planOf(p)?.georef)).length,
        judgedBad: all.filter(p => p.tracks === 'bad').length,
        traces: 0,
        outside: 0,
        plan: 0,
        unplaced: 0
      }; // pourquoi la réponse peut être vide, en entiers fermés : l'écran dit « aucun calage » ou « hors du cadre » au lieu de « rien trouvé »
    // Les pistes du terrain (api.runways), lues une fois et seulement si une boucle fermée est le seul signe d'un tracé ; sans lecture : aucune.
    let rwRows = null;

    const runwaysOf = async () => rwRows ||= await Promise.resolve(api.runways?.(icao)).then(r => Array.isArray(r) ? r : [], () => []),
      answers = [];
    for (let i = 0; i < pages.length; i += TOGETHER) answers.push(...await Promise.all(pages.slice(i, i + TOGETHER).map(p => read(job, p
      .sha256, p.page, true))));
    // le lanceur n'analyse qu'une page à la fois et refuse les autres sans attendre (`busy`) : les pages refusées sont redemandées UNE PAR UNE, chacune quand la réponse de la précédente est arrivée (l'événement, pas une minuterie), et `found` ATTEND
    // tant qu'une page aboutit à chaque passe ; sans aucun progrès pendant IDLE_PASSES passes (une pause PAUSE_MS entre elles), la réponse entière est `busy` (la Carte redemande) : un `ok` veut toujours dire « complet », jamais les pages qui ont gagné le verrou au hasard
    for (let idle = 0; answers.some(a => a.state === 'busy');) {
      let served = false;
      for (const [i, p] of pages.entries())
        if (answers[i].state === 'busy') {
          answers[i] = await read(job, p.sha256, p.page, true);
          served ||= answers[i].state !== 'busy';
        }
      if (served) idle = 0;
      else if (++idle >= IDLE_PASSES) return {
        state: 'busy'
      };
      else if (answers.some(a => a.state === 'busy')) await new Promise(ok => setTimeout(ok, PAUSE_MS));
    }
    for (const [i, p] of pages.entries()) {
      const res = answers[i],
        plan = planOf(p);
      if (res.state === 'refused') return res;
      if (res.state !== 'ok') continue;
      for (const s of res.aircraft ||
      []) { // les symboles d'avion de la page, POSÉS par le calage qui pose le dessin où ils sont (le même `geo`, la même portée) ; jamais plus que ce que le calage dit
        const owner = drawingOf([
            [s.at]
          ], plan?.drawingBox),
          g = owner === 'plan' ? plan.georef : p.georef;
        if (owner === null || !placed(g) || planes.length >= MAX_AIRCRAFT) continue;
        const reach = owner === 'plan' ? planReach(g) : undefined,
          at = geo(g, s.at, reach),
          tail = s.state === 'read' ? geo(g, [s.at[0] - s.axis[0] * ARROW_BACK, s.at[1] - s.axis[1] * ARROW_BACK], reach) : null,
          azimuth = at && tail ? Math.round((Math.atan2((at[0] - tail[0]) * Math.cos(at[1] * Math.PI / 180), at[1] - tail[1]) * 180 /
            Math.PI + 360) % 360 * 10) / 10 : null;
        if (at) planes.push({
          at,
          azimuth,
          state: azimuth === null ? 'doubt' : 'read' // un axe que le calage ne pose pas : un doute, jamais une direction devinée
        });
      }
      const joined = group(res.traces, res
        .trackWidthPt); // les morceaux d'un même trait interrompu sont UN tracé, avant le dessin et la nature
      seen.joined = (seen.joined || 0) + joined.joined;
      for (const t of joined.traces) {
        const owner = drawingOf(t.segments, plan?.drawingBox),
          inPlan = owner === 'plan',
          g = inPlan ? plan.georef : p.georef;
        seen.traces++;
        if (owner === null) { // ni le plan ni la page avec certitude : jamais posé par les deux calages
          seen.outside++;
          continue;
        }
        if (inPlan && !placed(
            g)) { // un plan sans calage ne sert pas ses tracés, ni par le plan ni par la page, ceux qui en débordent compris
          seen.unplaced++;
          if (!uncalibrated.some(u => u.sha256 === p.sha256 && u.page === p.page)) uncalibrated.push({
            sha256: p.sha256,
            page: p.page,
            drawing: 'plan'
          });
          continue;
        }
        const segments = placed(g) ? t.reference ? [
            [geo(g, t.segments[0][0], inPlan ? planReach(g) : undefined), t.reference.position]
          ] : t.segments.map(s => s.map(pt => geo(g, pt, inPlan ? planReach(g) : undefined))) : [
            [null]
          ],
          lost = segments.some(s => s.includes(null));
        if (lost) seen.outside++;
        if (lost || traces.length >= MAX_FOUND) continue;
        if (inPlan) seen.plan++;
        origin.push({
          vach: !p.genres.includes('VAC') && p.genres.includes('VACH'),
          plan: !!inPlan,
          g,
          width: res.trackWidthPt ?? 0
        });
        const sv = t.meta ? served(t.meta) : null,
          arrows = t.reference ? [] : arrowsAt(t.meta, g, inPlan ? planReach(g) : undefined),
          nature = await natureOf(sv, segments, runwaysOf, p.genres.includes('VAC') ? p.sight : undefined);
        traces.push({
          id: t.id,
          page: p.page,
          sha256: p.sha256,
          nature,
          segments,
          ...(inPlan ? {
            drawing: 'plan'
          } : {}),
          ...(p.tracks === 'good' ? {
            judged: 'good'
          } : {}),
          ...(t.reference ? {
            reference: t.reference
          } : {}),
          ...(arrows.length ? {
            arrows
          } : {}),
          ...(sv || {})
        });
      }
    }
    if (!seen.joined) delete seen.joined; // absent = 0 : les réponses sans regroupement gardent leurs entiers
    const kept = recall(traces, origin);
    if (kept.length < traces.length) seen.recall = traces.length - kept
      .length; // absent = 0 : les réponses sans rappel gardent leurs entiers
    return kept.length ? {
      state: 'ok',
      traces: kept,
      ...(planes.length ? {
        aircraft: planes
      } : {}),
      seen,
      uncalibrated
    } : {
      state: 'none',
      seen,
      uncalibrated
    };
  }

  window.AeroDBChartCandidates = {
    read,
    found
  };
})();
