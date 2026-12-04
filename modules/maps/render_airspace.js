(() => {
  'use strict';
  // V3 maps — espaces aériens (choix le long de la route, formes et libellés), voies aériennes, AAR et NAT, lecture des
  // espaces et des voies au point : partie du rendu sortie de render.js le 29 octobre 2026 (SPEC § 1 : aucun fichier du
  // module au-delà de 60 Ko). Script classique chargé après render.js : il lit les aides du noyau dans
  // window.MapsRender.kit, y range ses dessins (draw() les appelle par K) et ses fonctions publiques dans
  // window.MapsRender. Le code est celui de render.js, déplacé tel quel.
  const R = window.MapsRender;
  if (!R?.kit || R.parts?.airspace) return;
  const {
    A,
    PT,
    deg3,
    el,
    gc,
    halo,
    inBox,
    on,
    rad,
    trackOf,
    withAlpha,
    wrapLon,
    cartouche,
    ask
  } = R.kit;

  // ---------------------------------------------------------------- choix des espaces le long de la route
  /** Le type écrit d'un espace : son code, sauf un code inconnu (« OTHER » : un espace publié sans genre, openAIP type 0, le
   *  lecteur geojson 36) qui ne s'écrit pas (l'ergonome, 03/12) ; un seul écrivain pour la fiche, la liste, la bulle et l'étiquette. */
  const shownType = a => {
    const t = String(a?.type || '');
    return t.toUpperCase() === 'OTHER' ? '' : t;
  };
  /** La classe écrite d'un espace : la lettre seule après un type écrit (« TMA NANTES … D ») ; sans type écrit, en toutes lettres
   *  par word, le mot de la langue (« classe D ») : une lettre seule se lirait « zone dangereuse » (l'ergonome, 03/12) ; le seul
   *  écrivain de cette règle (liste du point, bulles, étiquette de l'espace choisi). Sans word, la lettre. */
  const shownClass = (a, word = null) => !a?.cls ? '' : shownType(a) || !word ? String(a.cls) : word(String(a.cls));
  // « TMA LYON », « TMA BARCELONA AREA 1 » : le type une fois, même quand le nom le porte déjà (bases étrangères) ; le seul écrivain
  // du nom d'un espace (bulles, étiquette, fiche, liste du point, titre d'un bloc de la pile, « Aussi ici » : SOG-0794)
  const typed = a => {
    const t = shownType(a),
      n = String(a.name || '');
    return t && !n.toUpperCase().startsWith(`${t.toUpperCase()} `) ? [t, n].filter(Boolean).join(' ') : n || t;
  };
  /** Le type de rangement d'un espace (SOG-0797, l'ergonome 03/12) : un espace sans type (« OTHER ») de classe A, B, C ou D est un
   *  espace contrôlé, rangé et seuillé comme une CTA (famille « Espaces TMA / CTR ») ; la classe E (ou sans classe) sans type reste
   *  dans « Autres espaces » ; tout autre espace, son type. Le seul écrivain de cette règle (choix des espaces, seuils de zoom,
   *  couleurs de la coupe, de la pile et des numéros de la liste ; jamais un mot : shownType et typed écrivent). */
  const familyType = a => {
    const t = String(a?.type || '');
    return t.toUpperCase() === 'OTHER' && /^[ABCD]$/i.test(String(a?.cls || '')) ? 'CTA' : t;
  };
  const family = (types, t) => types.has(t) || (t === 'RMZ-TMZ' && (types.has('RMZ') || types.has('TMZ')));
  // emprise des anneaux d'un espace, gardée à part : les fiches d'aerodb sont gelées (couche de données, références partagées) et une
  // propriété posée sur elles lève une TypeError qui vidait la lecture du couloir (utilisateur, 30 octobre : tout invisible en vue
  // générale) ; une WeakMap accepte une fiche gelée et la lâche avec elle
  const boxes = new WeakMap(),
    ringBox = a => {
      let b = boxes.get(a);
      if (!b) boxes.set(a, b = ringBoxOf(a));
      return b;
    },
    ringBoxOf = a => {
      let s = 90,
        n = -90,
        w = 180,
        e = -180;
      for (const r of a.rings || [])
        for (const [la, lo] of r) {
          s = Math.min(s, la);
          n = Math.max(n, la);
          w = Math.min(w, lo);
          e = Math.max(e, lo);
        }
      return {
        s,
        n,
        w,
        e
      };
    };
  /** Échantillons de la route (un tous les 2 NM environ). */
  function samples(points) {
    const out = [];
    for (let i = 1; i < points.length; i++) {
      const a = points[i - 1],
        b = points[i],
        n = Math.max(1, Math.ceil(gc(a, b) / 2));
      // les espaces d'aerodb sont en [-180, 180[ : les échantillons (route déroulée) y sont ramenés
      for (let k = 0; k < n; k++) {
        const g = R.rhumbAt(a, b, k / n); // sur la loxodromie du tronçon, le chemin du trait (SOG-0243)
        out.push([g.lat, wrapLon(g.lon)]);
      }
    }
    if (points.length) out.push([points[points.length - 1].lat, wrapLon(points[points.length - 1].lon)]);
    return out;
  }
  /** Vrai si l'espace est à moins de nm NM des échantillons de la route (un échantillon dedans ou un bord proche). */
  function nearRoute(a, smp, nm) {
    const b = ringBox(a),
      m = nm / 60;
    if (!smp.some(([la, lo]) => la >= b.s - m && la <= b.n + m && lo >= b.w - m * 2 && lo <= b.e + m * 2)) return false;
    const seg = (la, lo, p, q) => {
      const k = Math.cos(rad(la)),
        ax = (p[1] - lo) * 60 * k,
        ay = (p[0] - la) * 60,
        bx = (q[1] - lo) * 60 * k,
        by = (q[0] - la) * 60,
        dx = bx - ax,
        dy = by - ay,
        t = dx || dy ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / (dx * dx + dy * dy))) : 0;
      return Math.hypot(ax + t * dx, ay + t * dy);
    };
    const inside = (la, lo, ring) => {
      let c = false;
      for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
        const [yi, xi] = ring[i],
          [yj, xj] = ring[j];
        if ((yi > la) !== (yj > la) && lo < (xj - xi) * (la - yi) / (yj - yi) + xi) c = !c;
      }
      return c;
    };
    // seuls les échantillons qui peuvent toucher l'espace sont éprouvés (SOG-0156 : 2,4 s au chargement d'une route de 4 000 NM, tous les
    // échantillons étant éprouvés contre tous les sommets de chaque espace) : ceux hors de sa boîte élargie de nm (marge de longitude à la
    // latitude la plus haute de la boîte) ne sont ni dedans ni à moins de nm d'un bord, le résultat est celui de l'essai complet
    const cosMin = Math.max(.02, Math.cos(rad(Math.min(89.5, Math.max(Math.abs(b.s), Math.abs(b.n)) + m)))),
      mLo = m / cosMin * 1.05,
      mLa = m * 1.05,
      near = smp.filter(([la, lo]) => la >= b.s - mLa && la <= b.n + mLa && lo >= b.w - mLo && lo <= b.e + mLo);
    return near.some(([la, lo]) => a.rings.some(r => inside(la, lo, r) || r.some((p, i) => i && seg(la, lo, r[i - 1], p) <= nm)));
  }
  /** Espaces à dessiner selon le profil : familles cochées, plancher / plafond, liste blanche ou noire (nom ou clé),
   *  couloir autour de la route (corridorNm). */
  function selectAirspaces(list, profile, route = []) {
    const types = new Set(profile?.zones || []),
      lo = parseFloat(el(profile, 'zoneFloor')),
      hi = parseFloat(el(profile, 'zoneCeil')),
      names = (profile?.zoneList || []).map(x => String(x).toUpperCase().replace(/[^A-Z0-9]/g, '')).filter(Boolean),
      hit = a => names.some(q => [a.name, a.key, a.type + a.name].some(v => String(v || '').toUpperCase().replace(/[^A-Z0-9]/g, '')
        .includes(q))),
      lim = A()?.limitFt;
    if (!types.size) return [];
    let out = (list || []).filter(a => family(types, familyType(a)) && (!(lo > 0) || !lim || lim(a.upper, true) > lo) && (!(hi > 0) || !
      lim ||
      lim(a.lower, false) < hi) && (!names.length || (profile.zoneMode === 'black' ? !hit(a) : hit(a))));
    const nm = +profile?.corridorNm || 0,
      pts = route.filter(p => Number.isFinite(p?.lat));
    if (nm > 0 && pts.length >= 2) {
      const smp = samples(pts);
      out = out.filter(a => nearRoute(a, smp, nm));
    }
    return out;
  }

  // ---------------------------------------------------------------- dessin des espaces et des voies
  /** Espaces : formes (part 'shapes') ou libellés (part 'labels'). Les libellés sont posés un espace à la fois, dans
   *  l'ordre du studio (plus grande emprise d'abord), pour relever le cadre de chacun : rend [{ x0, y0, x1, y1, a }]
   *  (infobulle au survol du libellé). */
  function drawZones(ctx, zones, toC, W, H, scale, pl, profile, part) {
    const showLabels = on(profile, 'zoneLabelsShow');
    if (part === 'labels' && !showLabels) return [];
    const opts = {
      W,
      H,
      scale,
      font: +el(profile, 'zoneFont') * PT * scale,
      limits: on(profile, 'zoneLimitsShow'),
      alpha: (+el(profile, 'zoneOpacity') || 50) / 100,
      abbrev: on(profile, 'zoneAbbrev'),
      smallCross: on(profile, 'zoneSmallCross'),
      placer: pl,
      shapes: part !== 'labels',
      labels: part !== 'shapes' && showLabels
    };
    if (part !== 'labels') {
      A().drawAirspaces(ctx, zones, toC, opts);
      return [];
    }
    // surface écran englobant tous les anneaux d'un espace (la plus grande d'abord : elle est dessinée la première) ; l'emprise de
    // chaque anneau vient du cache de SiaAero.screenBox, pas d'un parcours de tous ses sommets à chaque dessin
    const area = a => {
        let x0 = Infinity,
          y0 = Infinity,
          x1 = -Infinity,
          y1 = -Infinity;
        for (const r of a.rings || []) {
          if (!r.length) continue;
          const b = A().screenBox(r, toC);
          if (b.x0 < x0) x0 = b.x0;
          if (b.x1 > x1) x1 = b.x1;
          if (b.y0 < y0) y0 = b.y0;
          if (b.y1 > y1) y1 = b.y1;
        }
        return x1 > x0 ? (x1 - x0) * (y1 - y0) : 0;
      },
      hits = [];
    let cur = null;
    // placeur de la passe, vu au travers : chaque place donnée au libellé d'un espace lui est attribuée
    const seen = pl ? new Proxy(pl, {
      get(o, p) {
        if (p === 'ask') return req => {
          const r = o.ask(req);
          if (r && cur) hits.push({
            x0: r.x0,
            y0: r.y0,
            x1: r.x1,
            y1: r.y1,
            a: cur
          });
          return r;
        };
        const v = o[p];
        return typeof v === 'function' ? v.bind(o) : v;
      }
    }) : pl;
    for (const {
        a
      }
      of zones.map(a => ({
        a,
        k: area(a)
      })).sort((x, y) => y.k - x.k)) {
      cur = a;
      A().drawAirspaces(ctx, [a], toC, {
        ...opts,
        placer: seen
      });
    }
    return hits;
  }

  /** Voies aériennes : basses (trait bleu) et hautes (tireté violet), selon le profil ; étiquettes comme les cartes en
   *  route : nom de la voie dans un cartouche couché le long du tronçon, niveau minimal dessous (F195) ; de près, la
   *  distance du tronçon (NM) et les routes vraies à chaque bout. Rend les bouts des tronçons dessinés (leurs points). */
  function drawAirways(ctx, airways, toC, scale, b, pl, profile, tier = 'near', onRoute = new Set(), env) {
    const lo = on(profile, 'airwaysLow'),
      hi = on(profile, 'airwaysHigh'),
      ends = new Map();
    ends.later = []; // étiquettes à poser après les points des voies
    ends.hits = []; // cartouches posés (centre, rayon, tronçon) : infobulle des voies
    ends.over = []; // cartouches des voies que suit la route : peints après le trait de la route, par-dessus
    if (!(lo || hi) || !airways?.length) return ends;
    // un seul élément (§ 10.29 g) : la case « Noms des voies » des Couches (awLabels) commande le cartouche du nom, et avec lui
    // la distance et les routes du tronçon
    const lab = el(profile, 'awLabels') !== false,
      t = {
        s: b.s - .3,
        n: b.n + .3,
        w: b.w - .5,
        e: b.e + .5
      },
      seen = new Set(),
      named = [], // tronçons à nommer, dans l'ordre des traits
      f = 8.5 * PT * scale * .8;
    ctx.save();
    ctx.lineCap = 'round';
    // un tronçon une seule fois (V3 maps, 30 octobre : « toujours ce recouvrement ») : lu par plusieurs boîtes du couloir, le même
    // tronçon arrivait en objets distincts ; le second, trouvant le milieu pris, glissait son étiquette plus loin sur le même trait
    const once = new Set(),
      oneWay = [], // les tronçons à sens unique dessinés : leur flèche vient après les étiquettes (SOG-0078)
      endKey = e => e?.id || `${(+e?.lat).toFixed(4)},${(+e?.lon).toFixed(4)}`;
    for (const g of airways) {
      const k = [g.route, ...[endKey(g.a), endKey(g.b)].sort()].join('|');
      if (once.has(k)) continue;
      once.add(k);
      // SOG-0814 : la bande par la règle unique ; dessiné une fois, au style bas quand la couche basse le prend (à cheval sur le FL195,
      // les deux couches allumées), au style haut tireté quand seule la couche haute le prend
      const band = R.awBands(g),
        high = !(band.low && lo);
      if (high && !(band.high && hi)) continue;
      if (!inBox(t, g.a.lat, g.a.lon) && !inBox(t, g.b.lat, g.b.lon)) continue;
      const P = toC(g.a.lat, g.a.lon),
        Q = toC(g.b.lat, g.b.lon),
        col = high ? env.pal.airwayHigh : env.pal.airwayLow,
        len = Math.hypot(Q.x - P.x, Q.y - P.y);
      ctx.strokeStyle = col;
      ctx.globalAlpha = .75;
      ctx.lineWidth = (high ? 1 : 1.2) * scale;
      ctx.setLineDash(high ? [6 * scale, 4 * scale] : []);
      ctx.beginPath();
      ctx.moveTo(P.x, P.y);
      ctx.lineTo(Q.x, Q.y);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.globalAlpha = 1;
      for (const e of [g.a, g.b])
        if (e?.id) ends.set(`${e.id}|${e.lat.toFixed(3)}|${e.lon.toFixed(3)}`, e);
      if ((g.dir === 'F' || g.dir === 'B') && len >= ARROW_MIN_PX * scale) oneWay.push({
        g,
        P,
        Q,
        col,
        len
      });
      if (lab && len >= 60 * scale) named.push({
        g,
        P,
        Q,
        col,
        len
      });
    }
    // les noms après TOUS les traits (V3 maps, 24 Oct : « les noms des AWY au-dessus des traits, pas l'inverse ») : posés dans la
    // boucle des traits, ils étaient barrés par les voies tracées ensuite ; les plus longs tronçons d'abord (deux étiquettes voisines
    // qui se recouvriraient : celle du plus long reste)
    named.sort((x, y) => y.len - x.len);
    for (const {
        g,
        P,
        Q,
        col,
        len
      }
      of named) {
      // cartouche couché sur le tronçon (texte toujours lisible de gauche à droite), en son milieu ; s'il couvrirait un libellé
      // déjà posé (les libellés de la route sont réservés les premiers), il glisse le long du trait, jamais à côté. Sur une
      // branche de la route il est peint après le trait de la route, par-dessus, fond plein : la route y est interrompue
      // (convention des cartes en route) ; sa place ne dépend pas de la route
      let ang = Math.atan2(Q.y - P.y, Q.x - P.x);
      if (ang > Math.PI / 2) ang -= Math.PI;
      if (ang < -Math.PI / 2) ang += Math.PI;
      const along = onRoute.has(`${g.a?.id}|${g.b?.id}`),
        lvl = +g.lower >= 1000 ? `F${String(Math.round(+g.lower / 100)).padStart(3, '0')}` : '',
        nm = el(profile, 'awLabels') !== false && Number.isFinite(+g.nm) ? String(Math.round(+g.nm)) : '',
        sub = [nm, tier !== 'far' ? lvl : ''].filter(Boolean),
        w = g.route.length * f * .62 + 6 * scale,
        ws = sub.join(' · ').length * f * .85 * .6,
        r = Math.max(w, ws, f * 3) / 2 + 2,
        at = u => ({
          x: P.x + (Q.x - P.x) * u,
          y: P.y + (Q.y - P.y) * u
        }),
        box = c => ({
          x0: c.x - r,
          y0: c.y - r,
          x1: c.x + r,
          y1: c.y + r
        }),
        // le milieu, puis de part et d'autre, sans sortir du tronçon (un demi-cartouche des bouts)
        lim = Math.min(.45, Math.max(0, .5 - (r + 4) / Math.max(1, len))),
        spots = [0, .1, -.1, .2, -.2, .3, -.3, .4, -.4].filter(d => Math.abs(d) <= lim).map(d => at(.5 + d));
      if (len < 2 * r) continue; // le tronçon plus court que son étiquette : pas d'étiquette, rien de réservé (le trait reste)
      const got = ask(pl, {
          layer: 'airways',
          rank: along ? 'route' : 'airway',
          key: `${g.route}|${g.a.id}|${g.b.id}`,
          anchor: spots[0],
          boxes: spots.filter(q => !seen.has(`${g.route}|${Math.round(q.x / 90)}|${Math.round(q.y / 90)}`)).map(q => ({
            ...box(q),
            q
          }))
        }),
        c = got?.q;
      if (!c) continue;
      const {
        x,
        y
      } = c,
      // une voie que la route ne suit pas n'a jamais son cartouche SOUS le trait de la route : la place prise est hors du trait (le glissement, render.js offRoute), sinon le cartouche est peint
      // après la route, par-dessus, comme celui d'une voie suivie (SOG-0515)
      over = along || !!env.crossesRoute?.(box(c));
      seen.add(`${g.route}|${Math.round(x / 90)}|${Math.round(y / 90)}`);
      ends.hits.push({
        x,
        y,
        r,
        g,
        w, // la longueur et la demi-hauteur du cartouche du nom, et s'il est peint par-dessus la route : sa pointe (le sens) se pose à son bout
        h: f * .7,
        along: over
      });
      // la cartouche de la voie (la primitive du noyau, R-M5) : son nom en blanc sur sa couleur, tournée le long du tronçon ; la route
      // interrompue : un liseré du fond autour ; une seule ligne sous elle : la distance (couleur de la voie), puis le niveau minimal
      // (rouge), « 22 · F065 »
      const paint = () => {
        const small = `700 ${f * .85}px Arial,sans-serif`,
          parts = !sub.length ? [] : nm && sub.length > 1 ? [
            [nm, col],
            [' · ', col],
            [sub[1], env.pal.airwayLevel]
          ] : [
            [sub[0], nm ? col : env.pal.airwayLevel]
          ];
        cartouche(ctx, {
          x0: -w / 2,
          y0: -f * .7,
          x1: w / 2,
          y1: f * .7
        }, {
          at: {
            x,
            y,
            angle: ang
          },
          margin: over ? {
            px: 2 * scale,
            color: env.theme.bg
          } : null,
          fill: col,
          rows: [{
            center: true,
            y: 0,
            runs: [{
              t: g.route,
              color: env.theme.bg,
              font: `700 ${f}px Arial,sans-serif`
            }]
          }, ...(parts.length ? [{
            center: true,
            y: f * 1.35,
            runs: parts.map(([t, cl]) => ({
              t,
              color: cl,
              font: small
            }))
          }] : [])]
        });
      };
      if (over) ends.over.push(paint);
      else paint();
      if (el(profile, 'awLabels') !== false && len > 140 * scale) {
        // routes vraies près de chaque bout (comme « 097° » sur les cartes)
        for (const [A, B, from] of [
            [P, Q, g.a],
            [Q, P, g.b]
          ]) {
          const d = Math.hypot(B.x - A.x, B.y - A.y),
            u = 26 * scale / d,
            px = A.x + (B.x - A.x) * u,
            py = A.y + (B.y - A.y) * u,
            to = from === g.a ? g.b : g.a,
            tw = 4 * f * .8 * .62;
          // posées après les points des voies (leurs noms passent d'abord)
          ends.later.push(() => ask(pl, {
            layer: 'airwayNames',
            rank: 'airway',
            key: `${g.route}|${from.id}>${to.id}`,
            parent: `${g.route}|${g.a.id}|${g.b.id}`, // le cartouche de la voie tu, ses routes vraies se taisent avec lui
            anchor: {
              x: px,
              y: py
            },
            boxes: [{
              x0: px - tw / 2,
              y0: py - 7 * scale - f * .5,
              x1: px + tw / 2,
              y1: py - 7 * scale + f * .5
            }],
            paint: () => halo(ctx, deg3(trackOf(from, to)), px, py - 7 * scale, f * .8, col, 'center')
          }));
        }
      }
    }
    if (oneWay.length) drawOneWay(ctx, oneWay, ends.hits, scale, env.zoom >= ARROW_ZOOM, env.theme.bg, ends.over);
    ctx.restore();
    return ends;
  }
  /** Zoom (MapLibre) à partir duquel un tronçon à sens unique SANS cartouche porte sa petite flèche (au milieu du trait), et longueur minimale (px) du tronçon qui en
   *  porte une. Avec son cartouche, le sens paraît à tout zoom (SOG-0461). */
  const ARROW_ZOOM = 9,
    ARROW_MIN_PX = 18;
  /** Le sens des tronçons à sens unique (SOG-0078 ; dir F : de a vers b ; B : de b vers a).
   *  SOG-0461 (l'utilisateur, 18 nov. 2026 : « le sens doit apparaître en même temps que le cartouche … c'est le prolongement du cartouche, mais avec un liseré blanc,
   *  comme si on avait donné un coup de couteau ») : un tronçon qui a son cartouche le garde avec une POINTE dans le sens permis, à tout zoom : un triangle aussi haut que
   *  le cartouche, de sa couleur, à son bout aval, séparé du corps par un trait du fond (`edge`) — la pointe est cernée du fond, qui coupe aussi le trait de la voie autour
   *  d'elle. Sur une branche de la route (`along`) le cartouche est peint après la route : sa pointe aussi (`over`). Un tronçon sans cartouche (court, noms éteints, place
   *  prise) garde la petite flèche d'avant, au milieu, à partir du zoom 9 (`late`), sans liseré (SOG-0492) : tous les triangles d'une teinte dans un seul tracé (le coût du dessin, D68). */
  function drawOneWay(ctx, list, hits, scale, late, edge, over) {
    const s = 4.5 * scale,
      g = 1.8 * scale, // le trait blanc entre le corps du cartouche et sa pointe
      paths = new Map(),
      placed = new Map(hits.map(h => [h.g, h]));
    for (const {
        g: seg,
        P,
        Q,
        col,
        len
      }
      of list) {
      const a = seg.dir === 'F' ? P : Q,
        b = seg.dir === 'F' ? Q : P,
        dx = (b.x - a.x) / len,
        dy = (b.y - a.y) / len,
        h = placed.get(seg);
      if (h) {
        // la pointe : base à demi-longueur du cartouche + le trait blanc, aussi haute que lui, de sa longueur en pointe
        const bx = h.x + dx * (h.w / 2 + g),
          by = h.y + dy * (h.w / 2 + g),
          paint = () => {
            const p = new Path2D();
            p.moveTo(bx + dx * h.h, by + dy * h.h);
            p.lineTo(bx - dy * h.h, by + dx * h.h);
            p.lineTo(bx + dy * h.h, by - dx * h.h);
            p.closePath();
            ctx.save();
            ctx.lineJoin = 'round';
            ctx.lineWidth = 2 * g;
            ctx.strokeStyle = edge;
            ctx.stroke(p);
            ctx.fillStyle = col;
            ctx.fill(p);
            ctx.restore();
          };
        if (h.along) over.push(paint);
        else paint();
      } else if (late) {
        const cx = (P.x + Q.x) / 2,
          cy = (P.y + Q.y) / 2,
          p = paths.get(col) || paths.set(col, new Path2D()).get(col);
        p.moveTo(cx + dx * s, cy + dy * s);
        p.lineTo(cx - dx * s * .7 - dy * s * .75, cy - dy * s * .7 + dx * s * .75);
        p.lineTo(cx - dx * s * .7 + dy * s * .75, cy - dy * s * .7 - dx * s * .75);
        p.closePath();
      }
    }
    if (!paths.size) return;
    // la petite flèche : de la seule couleur de la voie, comme le cartouche — sans liseré blanc (SOG-0492 : le liseré est celui de la pointe du cartouche, pas de la petite flèche)
    ctx.globalAlpha = .9;
    for (const [col, p] of paths) {
      ctx.fillStyle = col;
      ctx.fill(p);
    }
    ctx.globalAlpha = 1;
  }
  /** Points des voies dessinées qui ne sont pas des balises (fixes, intersections) : triangle et nom. */
  /** Trait fléché de a vers b (points du canevas). */
  function arrowLine(ctx, a, b, scale) {
    const ang = Math.atan2(b.y - a.y, b.x - a.x),
      h = 7 * scale;
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(b.x, b.y);
    ctx.lineTo(b.x - h * Math.cos(ang - .4), b.y - h * Math.sin(ang - .4));
    ctx.lineTo(b.x - h * Math.cos(ang + .4), b.y - h * Math.sin(ang + .4));
    ctx.closePath();
    ctx.fill();
  }
  /** Axes de ravitaillement en vol (aerodb.aarTracks) : hippodrome vert sombre légèrement teinté, branche aller fléchée
   *  IP → CP et nom de l'axe ; axes lourds : leurs deux branches fléchées. */
  function drawAar(ctx, tracks, toC, scale, b, pl, env) {
    if (!tracks?.length) return;
    const col = env.pal.aar,
      t = {
        s: b.s - 1,
        n: b.n + 1,
        w: b.w - 1.5,
        e: b.e + 1.5
      },
      f = 10 * scale;
    ctx.save();
    ctx.lineJoin = 'round';
    ctx.strokeStyle = ctx.fillStyle = col;
    for (const tr of tracks) {
      const legs = tr.ring ? [
        [tr.ip, tr.cp]
      ] : tr.legs || [];
      if (!legs.length || ![...(tr.ring || []), ...legs.flat()].some(p => inBox(t, p.lat, p.lon))) continue;
      if (tr.ring) {
        ctx.beginPath();
        tr.ring.forEach((p, i) => {
          const q = toC(p.lat, p.lon);
          i ? ctx.lineTo(q.x, q.y) : ctx.moveTo(q.x, q.y);
        });
        ctx.closePath();
        ctx.fillStyle = withAlpha(col, .08);
        ctx.fill();
        ctx.fillStyle = col;
        ctx.lineWidth = 1.4 * scale;
        ctx.setLineDash([5 * scale, 3 * scale]);
        ctx.stroke();
        ctx.setLineDash([]);
      }
      ctx.lineWidth = 2 * scale;
      for (const [a, c] of legs) arrowLine(ctx, toC(a.lat, a.lon), toC(c.lat, c.lon), scale);
      const [a, c] = legs[0],
        m = toC((a.lat + c.lat) / 2, (a.lon + c.lon) / 2),
        w = tr.name.length * f * .62;
      ask(pl, {
        layer: 'aar',
        rank: 'track',
        key: tr.name,
        anchor: m,
        boxes: [{
          x0: m.x + 4 * scale,
          y0: m.y - f * .7,
          x1: m.x + 6 * scale + w,
          y1: m.y + f * .7
        }],
        paint: () => halo(ctx, tr.name, m.x + 5 * scale, m.y, f, col, 'left')
      });
    }
    ctx.restore();
  }
  /** Une route NAT que le vol ne peut pas prendre (SOG-0391 c) : quand l'itinéraire affiché porte la liste des routes que le calcul a écartées (flight.rejected : leurs lettres), EXACTEMENT celles-là,
   *  sans rejuger (une seule vérité pour Carburant et la Carte) ; sinon, jamais une route que le vol SUIT (flight.follows(points) : l'itinéraire passe par elle) ; sinon d'un autre SENS que le vol
   *  (la liste de niveaux non vide de la route, east ou west, contre le sens du vol : en retrait même sans fenêtre lisible), ou dont la FENÊTRE (fromMs, toMs, lus et bornés par data.js) ne
   *  contient pas l'heure estimée du vol à l'ENTRÉE de la route pour ce sens (le bout ouest de sa liste de points pour un vol vers l'est, le bout est vers l'ouest : la règle du moteur,
   *  son champ `at`), 400 NM au plus. flight : { dir (1 est, -1 ouest, 0 incertain), at(points) → ms ou null, follows(points) } ou rien. Sans vol, rien ; sans heure de vol, le sens
   *  seul ; une fenêtre illisible ne saute que le critère de l'heure. */
  function natEntry(pts, dir) {
    return dir ? pts.reduce((a, p) => (dir > 0 ? p.lon < a.lon : p.lon > a.lon) ? p : a) : null;
  }

  function natFaded(tr, flight, pts) {
    if (!flight || flight.follows?.(pts)) return false;
    if (flight.rejected) return flight.rejected.has(String(tr.id)
      .toUpperCase()
    ); // le calcul a écarté ces routes, et elles seules : une seule vérité pour Carburant et la Carte, la Carte ne rejuge pas
    const sense = tr.east?.length && !tr.west?.length ? 1 : tr.west?.length && !tr.east?.length ? -1 : 0;
    if (sense && flight.dir && sense !== flight.dir) return true;
    if (!(tr.fromMs < tr.toMs) || !flight.at) return false;
    const entry = natEntry(pts, flight.dir || sense),
      t = entry ? flight.at([entry]) : null;
    return Number.isFinite(t) && (t < tr.fromMs || t > tr.toMs);
  }
  /** Tracks NAT du jour (aerodb.natTracks) : tireté ardoise par les points de la track, « NAT A FL350–400 » au premier
   *  point ; en retrait (plus pâle, sans niveaux) quand le vol ne peut pas la prendre (natFaded). */
  function drawNat(ctx, tracks, toC, scale, b, pl, env) {
    if (!tracks?.length) return;
    const col = env.pal.nat,
      f = 10 * scale;
    ctx.save();
    ctx.lineJoin = 'round';
    ctx.strokeStyle = ctx.fillStyle = col;
    ctx.lineWidth = 1.6 * scale;
    for (const tr of tracks) {
      const pts = (tr.points || []).filter(p => Number.isFinite(p?.lat) && Number.isFinite(p?.lon));
      if (pts.length < 2) continue;
      const faded = natFaded(tr, env.natFlight, pts);
      ctx.globalAlpha = faded ? .3 : 1;
      ctx.setLineDash([8 * scale, 4 * scale]);
      ctx.beginPath();
      pts.forEach((p, i) => {
        const q = toC(p.lat, p.lon);
        i ? ctx.lineTo(q.x, q.y) : ctx.moveTo(q.x, q.y);
      });
      ctx.stroke();
      ctx.setLineDash([]);
      const lv = faded ? [] : [...(tr.west || []), ...(tr.east || [])].map(Number).filter(Number.isFinite),
        text = `NAT ${tr.id}${lv.length ? ` FL${Math.min(...lv)}${Math.min(...lv) === Math.max(...lv) ? '' : `–${Math.max(...lv)}`}` : ''}`, // un seul niveau : « FL370 », pas « FL370–370 »
        q = toC(pts[0].lat, pts[0].lon),
        w = text.length * f * .62;
      ask(pl, {
        layer: 'nat',
        rank: 'track',
        key: `NAT ${tr.id}`,
        anchor: q,
        boxes: [{
          x0: q.x + 4 * scale,
          y0: q.y - f * 1.6,
          x1: q.x + 6 * scale + w,
          y1: q.y - f * .2
        }],
        paint: () => halo(ctx, text, q.x + 5 * scale, q.y - f * .9, f, col, 'left', faded ? .45 : 1)
      });
    }
    ctx.restore();
  }
  /** Notation d'un espace : « TMA AQUITAINE 8 2000 ft AMSL → FL145 D » — type, nom, plancher → plafond, classe ; activation et
   *  informations sur une seconde ligne si elles sont connues. Rend [ligne principale, ligne secondaire]. SOG-0785 : une limite
   *  s'écrit par l'écrivain unique de la suite (frame/lib/vlimit.js, window.SogVlimit, chargé avant ce script) : « FL145 »,
   *  « 2000 ft ASFC », « 2000 ft AMSL », « 600 m AMSL », « SFC », « UNL » ; la paire avec une flèche, jamais la barre. */
  const siaLimit = v => window.SogVlimit.limitText(v);
  /** Les deux lignes d'un espace (bulles, étiquette de l'espace choisi) ; word : le mot de la classe (shownClass). */
  const sia = (a, word = null) => [
    // limites omises quand l'espace n'en porte aucune (FIR, UTA de la base : rien plutôt que « SFC → SFC »)
    typed(a) + (a.lower == null && a.upper == null ? '' : ` ${window.SogVlimit.pair(a.lower, a.upper)}`) +
    (a.cls ? ` ${shownClass(a, word)}` : ''),
    [a.act, a.info].filter(Boolean).join(' · ')
  ];
  /** Niveau d'une voie (pieds) en notation SIA : FL au-dessus de 5000 ft, UNL au plafond ouvert (un niveau illisible : « SFC » ici ;
   *  la bulle ne l'écrit pas quand aucun des deux ne se lit, SOG-0814). */
  const awLimit = ft => {
    const v = +ft;
    if (!Number.isFinite(v) || v <= 0) return 'SFC';
    if (v >= 66000) return 'UNL';
    return v >= 5000 ? `FL${String(Math.round(v / 100)).padStart(3, '0')}` : String(Math.round(v));
  };
  /** Tronçons dont le cartouche est sous (x, y) (pixels du canevas), le plus proche d'abord. */
  const airwaysAt = (hits, x, y) => (hits || []).map(h => ({
    h,
    d: Math.hypot(h.x - x, h.y - y)
  })).filter(o => o.d <= o.h.r + 4).sort((a, b) => a.d - b.d).map(o => o.h.g);
  /** L'ordre de lecture des espaces d'un point (mot de l'utilisateur, 26 octobre : « le plus haut en haut, le plus bas en bas »), écrit
   *  ici une seule fois : la feuille « n espaces sur ce point » (liste et colonnes du graphique), l'infobulle et la ligne du curseur du
   *  profil le prennent. Tri sur place et rendu : plafond décroissant (UNL le plus haut), puis plancher décroissant, puis le nom. Les
   *  hauteurs ASFC sont comptées depuis 0, comme le graphique. Plafond vide, illisible ou sous le plancher : classé avec son plancher
   *  (comme si le plafond le valait), après les plafonds connus de même valeur. Fonctionne sur tout objet { type, name, lower, upper }. */
  function sortAirspacesTopDown(list) {
    const read = A()?.limitRead;
    const key = a => {
      const l = read ? read(a.lower, false) : {},
        u = read ? read(a.upper, true) : {},
        lo = l.ok && Number.isFinite(l.ft) ? Math.max(0, l.ft) : 0,
        known = !!(u.ok && (u.unl || Number.isFinite(u.ft) && u.ft > lo));
      return {
        up: u.ok && u.unl ? Infinity : known ? u.ft : lo,
        unk: known ? 0 : 1,
        lo,
        name: typed(a)
      };
    };
    const k = new Map((list || []).map(a => [a, key(a)]));
    return (list || []).sort((x, y) => {
      const a = k.get(x),
        b = k.get(y);
      return a.up === b.up ? a.unk - b.unk || b.lo - a.lo || a.name.localeCompare(b.name) : b.up > a.up ? 1 : -1;
    });
  }
  /** Espaces de la liste qui contiennent le point (lat, lon) : `shown`, du plus haut au plus bas (`sortAirspacesTopDown`), sans ceux qui vont de la
   *  surface au plafond (règle d'affichage du 25 octobre : SiaAero.surfaceToCeiling), et `also`, les noms de ces espaces écartés
   *  (« FIR PARIS », « SIV POITIERS »), sans doublon, FIR, UIR, SIV d'abord puis les autres par nom : la ligne « Aussi ici » de la
   *  feuille et de l'infobulle (règle 21 amendée, 26 octobre : le SIV ou la FIR à appeler se lit, jamais en colonne). `more` : espaces
   *  de la même lecture que le choix des couches a écartés (la FIR décochée reste un service à appeler) ; seuls les écartés par la
   *  règle y sont repris. */
  function airspacesAround(list, lat, lon, more = []) {
    lon = wrapLon(lon); // un toucher sur la carte de l'autre côté de la ligne de changement de date : 195° → 165° W
    const inRing = r => {
      let c = false;
      for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
        const [yi, xi] = r[i],
          [yj, xj] = r[j];
        if ((yi > lat) !== (yj > lat) && lon < (xj - xi) * (lat - yi) / (yj - yi) + xi) c = !c;
      }
      return c;
    };
    const flat = A()?.surfaceToCeiling || (() => false),
      shown = [],
      skipped = [];
    for (const a of list || []) {
      if (!(a.rings || []).some(inRing)) continue;
      (flat(a) ? skipped : shown).push(a);
    }
    for (const a of more || [])
      if (flat(a) && (a.rings || []).some(inRing)) skipped.push(a); // lus mais écartés par le choix des couches
    sortAirspacesTopDown(shown);
    const rank = a => ['FIR', 'UIR', 'SIV'].indexOf(String(a.type || '').toUpperCase()),
      key = a => {
        const r = rank(a);
        return r < 0 ? 3 : r;
      },
      name = a => typed(a);
    skipped.sort((x, y) => key(x) - key(y) || name(x).localeCompare(name(y)));
    return {
      shown,
      also: [...new Set(skipped.map(name).filter(Boolean))]
    };
  }
  /** Espaces à dessiner au point (lat, lon) : `airspacesAround(...).shown`. */
  const airspacesAt = (list, lat, lon) => airspacesAround(list, lat, lon).shown;

  // son espace de noms, gelé (§ 10.29 e) : le noyau l'appelle par MapsRender.parts.airspace ; rien n'est rangé dans le kit
  Object.defineProperty(R.parts, 'airspace', {
    value: Object.freeze({
      drawZones,
      drawAirways,
      drawAar,
      drawNat,
      natFaded
    }),
    enumerable: true
  });
  Object.assign(R, {
    selectAirspaces,
    familyType,
    shownType,
    shownClass,
    typed,
    sia,
    siaLimit,
    siaPair: (lo, up) => window.SogVlimit.pair(lo, up), // SOG-0785 : « plancher → plafond », celle de la fiche et du bandeau
    airspacesAt,
    airspacesAround,
    sortAirspacesTopDown,
    airwaysAt,
    awLimit
  });
})();
