(() => {
  'use strict';
  // V3 maps — noyau de rendu sorti du studio cartographique (apps/cpco/map_parser.html, ses draw*Canvas ;
  // modules/maps/READING.md § 1, SPEC.md). Tout entre en paramètre, rien n'est lu dans une page ni dans une globale de
  // données : un profil d'affichage complet (objet), l'emprise affichée, les éléments rendus par aerodb pour cette
  // emprise, la route ; la projection est donnée (toC(lat, lon) → { x, y } : MapLibre map.project, ou la projection
  // de Mercator du fond uni). Symboles OACI et placeur de libellés : window.SiaAero (lib/aero_symbols.js, copie de la V2).
  // Aucun texte d'interface : libellés de données seulement (codes, noms, niveaux).
  // API : window.MapsRender = { routeProfile(levelFt), selectAirspaces(list, profile, route), bboxOf(points, marginNm),
  //   nearLon(lon, ref), wrapLon(lon) (copies of frame/lib/geo.js),
  //   distances(points), mercator(bbox, W, H, pad), drawBackground(ctx, toC, W, H, rings, colors),
  //   draw(ctx, { toC, W, H, scale, bbox, profile, data, route, mission }), tokens(), themed(ctx, tokens),
  //   contrast(c1, c2) (rapport WCAG) } ;
  //   mission : { points, zones } d'une carte de mission (points tournants, zones de recherche / mission / exclusion).
  // Couleurs « de papier » (fond, halos, encre, gris) : jetons du design du cadre (frame/design/INTEGRATION.md), par
  // themed() qui les substitue aux valeurs écrites en dur, ici et dans les copies du studio ; couleurs cartographiques
  // (espaces, voies, route) gardées.
  if (window.MapsRender) return;
  const A = () => window.SiaAero,
    PT = 4 / 3,
    NM = 1852,
    R_NM =
    3440.065; // COPIE de R_NM de frame/lib/geo.js (script classique : pas d'import), le rayon unique de la suite — celui du moteur de routes

  // ---------------------------------------------------------------- longitudes autour de la ligne de changement de date
  // Copie de frame/lib/geo.js (render.js est un script classique, il n'importe rien ; frame/lib/test/geo.html compare les
  // deux) : la route arrive déroulée (une route Sibérie → Alaska va de 177° à 195°), les données d'aerodb sont en
  // [-180, 180[ ; une donnée se compare et se dessine à la copie la plus proche de la vue (nearLon), une longitude
  // envoyée à un service ou comparée à un polygone d'aerodb est enroulée (wrapLon, rendue telle quelle si elle y est déjà).
  // le code d'un terrain (COPIE de CODE et isCode de frame/lib/adnames.js, SOG-0465 : quatre signes, ou le code de liste d'une hélistation du SIA,
  // deux lettres et trois chiffres) ; une fiche de la base le porte dans icao (l'indicateur OACI), sinon dans id (« LF354 », une hélistation
  // hospitalière sans indicateur) : adCode le rend, en capitales, ou '' (l'utilisateur, 16 déc. 2026 : « ces zones devraient être cliquables »)
  const AD_CODE = /^(?:[A-Z0-9]{4}|[A-Z]{2}[0-9]{3})$/,
    adCode = a => [a?.icao, a?.id].map(v => String(v ?? '').trim().toUpperCase()).find(v => AD_CODE.test(v)) || '';
  const nearLon = (lon, ref) => +lon + 360 * Math.round((ref - lon) / 360),
    wrapLon = lon => lon >= -180 && lon < 180 ? +lon : ((((+lon + 180) % 360) + 360) % 360) - 180;

  // ---------------------------------------------------------------- jetons du design
  /** Composantes [r, g, b] (0-255) d'une couleur « #rgb », « #rrggbb » ou « rgb(…) » ; null sinon. */
  function rgbOf(c) {
    const s = String(c || '').trim();
    let m = /^#([0-9a-f]{3})$/i.exec(s);
    if (m) return [...m[1]].map(x => parseInt(x + x, 16));
    m = /^#([0-9a-f]{6})$/i.exec(s);
    if (m) return [0, 2, 4].map(i => parseInt(m[1].slice(i, i + 2), 16));
    m = /^rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)/i.exec(s);
    return m ? [+m[1], +m[2], +m[3]] : null;
  }
  /** Couleur c avec l'opacité a (rgba) ; c telle quelle si elle n'est pas lisible. */
  const withAlpha = (c, a) => {
    const r = rgbOf(c);
    return r ? `rgba(${r.join(',')},${a})` : c;
  };
  /** Jetons de dessin lus sur <html> (design et ton en cours) : fond des dessins, fond de page, encre, gris, grille,
   *  accent ; dark : fond sombre (nuit), déduit de sa clarté. */
  function tokens() {
    const cs = getComputedStyle(document.documentElement),
      v = (n, d) => cs.getPropertyValue(n).trim() || d,
      t = {
        bg: v('--sog-chart-bg', '#fff'),
        page: v('--sog-bg', '#f5f6f8'),
        fg: v('--sog-fg', '#17202a'),
        muted: v('--sog-muted', '#5b6670'),
        grid: v('--sog-chart-grid', '#d9dee4'),
        accent: v('--sog-accent', '#1d6fd8'),
        ok: v('--sog-ok', '#1e7d32'),
        warn: v('--sog-warn', '#9a5b00'),
        err: v('--sog-err', '#b3261e'),
        // teintes des procédures (Features SOG, R-F3) : la palette les prend, ses valeurs en hex ne sont que le repli
        map: {
          sid: v('--sog-map-sid', ''),
          star: v('--sog-map-star', ''),
          app: v('--sog-map-app', ''),
          // les huit teintes des procédures à comparer (SOG-0569), huit jetons nommés du thème en cours
          proc: [1, 2, 3, 4, 5, 6, 7, 8].map(i => v(`--sog-proc-${i}`, ''))
        }
      },
      rgb = rgbOf(t.bg) || [255, 255, 255];
    // SOG-0720 : le thème du cadre, lu en un seul endroit (frame/lib/theme.js, donné en synchrone par SogFrame.theme) ; sa clarté de fond n'est plus que le repli d'un cadre qui ne le donnerait pas
    t.dark = window.SogFrame?.theme?.themeOf ? window.SogFrame.theme.themeOf().dark : (.2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2]) /
      255 < .45;
    MAP_TOK = t.map;
    return t;
  }
  /** Les teintes des procédures lues par le dernier tokens() (au montage et à chaque changement de thème, l'événement du cadre). */
  let MAP_TOK = null;
  // ---------------------------------------------------------------- la cartouche (refonte R-M5, SPEC § 3)
  /** Le seul dessinateur des étiquettes encadrées de la Carte (les procédures, le mode « choisir sur la carte », les voies) : r
   *  { x0, y0, x1, y1 } (dans le repère de at quand il est donné) ; o : at { x, y, angle } (posée tournée autour de ce centre),
   *  margin { px, color } (un liseré plein autour), fill et fillAlpha (le fond), alpha (le cadre et le contenu), frame (un trait d'un
   *  pixel à l'intérieur), pad (marge du haut et de gauche), inset (décalage des lignes), lineH, rows [{ runs: [{ t, color, font, u, o,
   *  gap, deco }], swatch (l'échantillon de teinte), band (le fond de la ligne), y (sa hauteur, sinon celle de son rang), center (la
   *  ligne centrée) }], halo (le liseré du texte, 3 px), decoW (l'épaisseur des soulignés). */
  function cartouche(ctx, r, o = {}) {
    const {
      at = null,
        margin = null,
        fill = null,
        fillAlpha = 1,
        alpha = 1,
        frame = null,
        pad = 0,
        inset = 0,
        lineH = 16,
        rows = [],
        halo = null,
        decoW = 1.5
    } = o,
    w = r.x1 - r.x0,
      h = r.y1 - r.y0;
    ctx.save();
    if (at) {
      ctx.translate(at.x, at.y);
      if (at.angle) ctx.rotate(at.angle);
    }
    if (margin) {
      ctx.fillStyle = margin.color;
      ctx.fillRect(r.x0 - margin.px, r.y0 - margin.px, w + 2 * margin.px, h + 2 * margin.px);
    }
    if (fill) {
      ctx.globalAlpha = fillAlpha;
      ctx.fillStyle = fill;
      ctx.fillRect(r.x0, r.y0, w, h);
    }
    ctx.globalAlpha = alpha;
    if (frame) {
      ctx.lineWidth = 1;
      ctx.strokeStyle = frame;
      ctx.strokeRect(r.x0 + .5, r.y0 + .5, w - 1, h - 1);
    }
    ctx.textBaseline = 'middle';
    ctx.textAlign = 'left';
    ctx.lineJoin = 'round';
    rows.forEach((row, k) => {
      const y0 = r.y0 + pad + k * lineH,
        y = row.y ?? y0 + lineH / 2;
      if (row.band) {
        ctx.fillStyle = row.band;
        ctx.fillRect(r.x0 + 1, y0, w - 2, lineH);
      }
      let x = r.x0 + pad + inset;
      if (row.center) {
        const tw = row.runs.reduce((a, c) => (ctx.font = c.font, a + ctx.measureText(c.t).width), 0);
        x = (r.x0 + r.x1) / 2 - tw / 2;
      }
      if (row.swatch) {
        ctx.fillStyle = row.swatch;
        ctx.fillRect(x, y - 3.5, 7, 7);
        x += 12;
      }
      for (const c of row.runs) {
        ctx.font = c.font;
        const tw = ctx.measureText(c.t).width;
        if (halo) {
          ctx.strokeStyle = halo;
          ctx.lineWidth = 3;
          ctx.strokeText(c.t, x, y);
        }
        ctx.fillStyle = c.color;
        ctx.fillText(c.t, x, y);
        if (c.u || c.o) {
          ctx.lineWidth = decoW;
          ctx.strokeStyle = c.deco || c.color;
          ctx.beginPath();
          if (c.u) {
            ctx.moveTo(x, y + 7);
            ctx.lineTo(x + tw, y + 7);
          }
          if (c.o) {
            ctx.moveTo(x, y - 7);
            ctx.lineTo(x + tw, y - 7);
          }
          ctx.stroke();
        }
        x += tw + (c.gap || 0);
      }
    });
    ctx.restore();
  }
  /** Jetons du dessin en cours (draw : opts.theme, sinon lus) ; paper() : fond des dessins (halos, cartouches). */
  let T = null;
  let MV = null; // SOG-0928 : magVarAt de l'appelant (la déclinaison du cadre), le temps du dessin, pour les roses des balises
  const paper = () => (T ||= tokens()).bg;
  const WHITE = /^(#fff|#ffffff|white)$/,
    WHITE_A = /^rgba?\(255,255,255(?:,([\d.]+))?\)$/,
    INK = new Set(['#17202a', '#222', '#222222', '#333', '#333333', '#000', '#000000']),
    GREY = new Set(['#56626b', '#5b6670', '#4b5563', '#6b7280', '#9aa5ad']),
    RULE = new Set(['#e3e8ec', '#d9dee4']);
  /** Luminance relative WCAG d'une couleur [r, g, b] (0-255). */
  const luminance = rgb => {
    const [r, g, b] = rgb.map(v => {
      v /= 255;
      return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4;
    });
    return .2126 * r + .7152 * g + .0722 * b;
  };
  /** Rapport de contraste WCAG de deux couleurs [r, g, b]. */
  const contrast = (a, b) => {
    const x = luminance(a),
      y = luminance(b);
    return (Math.max(x, y) + .05) / (Math.min(x, y) + .05);
  };
  /** Contexte 2D dont les couleurs de papier écrites par valeur prennent les jetons t : blanc (fonds, halos, cartouches)
   *  → fond des dessins, encre → texte, gris → texte secondaire, filets → grille. Les autres couleurs (cartographiques)
   *  gardent leur teinte : une couleur pleine sous 4,5:1 avec le fond des halos (WCAG AA pour un texte) est éclaircie la
   *  nuit, foncée le jour, juste assez ; la nuit, une couleur transparente sombre (bandes, fonds de zone) est éclaircie
   *  de 45 %. Les jetons eux-mêmes ne sont
   *  jamais changés. Sert aux copies du studio (symboles, profil), qu'on ne modifie pas. */
  function themed(ctx, t) {
    const keep = new Set([t.bg, t.page, t.fg, t.muted, t.grid, t.accent].map(c => String(c).replace(/\s+/g, '').toLowerCase())),
      bgRgb = rgbOf(t.bg) || [0, 0, 0],
      memo = new Map();
    const map = c => {
      if (typeof c !== 'string') return c; // dégradé, motif
      const k = c.replace(/\s+/g, '').toLowerCase();
      if (keep.has(k)) return c;
      if (WHITE.test(k)) return t.bg;
      const m = WHITE_A.exec(k);
      if (m) return withAlpha(t.bg, m[1] ?? 1);
      if (INK.has(k)) return t.fg;
      if (GREY.has(k)) return t.muted;
      if (RULE.has(k)) return t.grid;
      // nuit : une couleur cartographique trop sombre pour le fond est éclaircie (opacité gardée)
      if (t.dark) {
        if (memo.has(k)) return memo.get(k);
        const r = rgbOf(k),
          a = +(/^rgba\([^)]*,([\d.]+)\)$/.exec(k)?.[1] ?? 1);
        let out = c;
        if (r && a < .6) {
          if (luminance(r) < .2) out = `rgba(${r.map(x => Math.round(x + (255 - x) * .45)).join(',')},${a})`;
        } else if (r && contrast(r, bgRgb) < 4.5) {
          let l = r;
          for (let i = 1; i <= 20 && contrast(l, bgRgb) < 4.5; i++) l = r.map(x => Math.round(x + (255 - x) * i / 20));
          out = a < 1 ? `rgba(${l.join(',')},${a})` : `rgb(${l.join(',')})`;
        }
        memo.set(k, out);
        return out;
      }
      // jour : une couleur pleine trop claire pour le fond (fond crème du design durci) est foncée jusqu'à 4,5:1
      if (memo.has(k)) return memo.get(k);
      const r = rgbOf(k),
        a = +(/^rgba\([^)]*,([\d.]+)\)$/.exec(k)?.[1] ?? 1);
      let out = c;
      if (r && a >= .6 && contrast(r, bgRgb) < 4.5) {
        let l = r;
        for (let i = 1; i <= 20 && contrast(l, bgRgb) < 4.5; i++) l = r.map(x => Math.round(x * (1 - i / 20)));
        out = a < 1 ? `rgba(${l.join(',')},${a})` : `rgb(${l.join(',')})`;
      }
      memo.set(k, out);
      return out;
    };
    // une méthode liée une fois par nom (un bind à chaque appel créait des milliers de fonctions par dessin : travail du ramasse-miettes)
    const bound = new Map();
    return new Proxy(ctx, {
      get(o, p) {
        const v = o[p];
        if (typeof v !== 'function') return v;
        let f = bound.get(p);
        if (!f) bound.set(p, f = v.bind(o));
        return f;
      },
      set(o, p, v) {
        o[p] = (p === 'fillStyle' || p === 'strokeStyle') && !fixed.has(o) ? map(v) : v;
        return true;
      }
    });
  }
  /** Les contextes en encre fixe le temps d'un dessin (fixedInk) : leurs couleurs passent telles quelles, sans le thème. */
  const fixed = new WeakSet();
  /** Dessine `paint` avec les couleurs écrites telles quelles sur un contexte de themed() (ou un contexte brut, sans effet) : pour un signe dont la couleur
   *  EST la décision (la pastille d'un réseau : son blanc reste blanc la nuit, sa teinte n'est pas foncée le jour ; l'ergonome, 22 déc. 2026, variante 3). */
  function fixedInk(ctx, paint) {
    const raw = ctx?.canvas?.getContext?.('2d') || ctx;
    fixed.add(raw);
    try {
      paint();
    } finally {
      fixed.delete(raw);
    }
  }

  // ---------------------------------------------------------------- palette de la Carte (§ 10.29 f)
  /** Couleurs cartographiques de la Carte, de jour et de nuit : la route, les voies, les procédures, le profil, la position, les
   *  vents, les zones de mission… Lues par le rendu, l'écran (procs.js, la légende, la position, les barbules) : aucune ailleurs.
   *  Les couleurs « de papier » (fond, encre, gris) restent les jetons du design (tokens, themed). */
  const PALETTE = {
    day: {
      route: '#8e24aa',
      plan: '#6a1b9a',
      airwayLow: '#1f6fb2',
      airwayHigh: '#6a3fa0',
      airwayLevel: '#c62828',
      aar: '#00695c',
      nat: '#37474f',
      obstacleLabel: '#1565c0',
      vrpHeli: '#2e7d32',
      vfr: '#00897b',
      altn: '#6b7280',
      altnText: '#4b5563',
      terrain: '#b08a5a',
      mora: '#8b2d18',
      direct: '#b8860b', // le direct du contrôle (SOG-0326) : un or foncé, plein ; ni le rouge de la position, ni l'orange de la STAR, ni le vert de la SID
      sid: '#1b8a3a',
      star: '#d95500',
      app: '#0a86c4',
      // mode « choisir sur la carte » (V3 § 10.23) : huit teintes, reprises en cycle, une par procédure (ligne de la liste, cartouche et
      // tracé la même) ; toutes lisibles sur le fond du jour sans que le dessin ait à les foncer
      procHues: ['#1565c0', '#d84315', '#2e7d32', '#00838f', '#8f6a00', '#6d4c41', '#4f7500', '#c62828'],
      actual: '#c62828',
      wind: '#1a237e',
      missionSearch: ['#d0106a', 'rgba(208,16,106,.10)'],
      missionExclusion: ['#c62828', 'rgba(198,40,40,.09)'],
      missionZone: ['#6a1b9a', 'rgba(106,27,154,.08)']
    }
  };
  PALETTE.night = {
    ...PALETTE.day,
    sid: '#5cd27a',
    direct: '#ffd54f',
    star: '#ff9a4d',
    app: '#5cc4f5',
    procHues: ['#64b5f6', '#ffa65c', '#7bd88a', '#4dd0e1', '#f0c24b', '#c8a38f', '#b4e04a', '#ff7b72'],
    wind: '#b3c7ff'
  };
  Object.freeze(PALETTE.day);
  Object.freeze(PALETTE.night);
  /** Palette du jour ou de la nuit (dark : les jetons du design le disent) ; SID, STAR et approche prises aux jetons --sog-map-* du
   *  thème en cours (refonte R-M5), une palette fusionnée par jeu de jetons lus. */
  const merged = new WeakMap();
  const palette = dark => {
    const base = dark ? PALETTE.night : PALETTE.day,
      m = MAP_TOK;
    if (!m || !(m.sid || m.star || m.app)) return base;
    let p = merged.get(m);
    if (!p) merged.set(m, p = {});
    const k = dark ? 'night' : 'day';
    const ok = c => !!c && (typeof CSS === 'undefined' || CSS.supports('color', c)); // une couleur que le canvas lit, sinon le repli
    return p[k] ||= Object.freeze({
      ...base,
      sid: ok(m.sid) ? m.sid : base.sid,
      star: ok(m.star) ? m.star : base.star,
      app: ok(m.app) ? m.app : base.app,
      procHues: m.proc?.length === 8 && m.proc.every(ok) ? m.proc : base.procHues
    });
  };

  // ---------------------------------------------------------------- profil d'affichage
  /** Réglages par défaut d'un élément (ceux du profil « IFR simplifié » du studio). */
  const DEFAULTS = {
    airwaysLow: false,
    airwaysHigh: false,
    awLabels: true,
    zoneAbbrev: true,
    zoneLabelsShow: true,
    zoneOpacity: '25',
    zoneLimitsShow: false,
    zoneSmallCross: true,
    zoneFont: '7',
    zoneColor: '#17202a',
    icaoStyle: true,
    zoneFloor: '',
    zoneCeil: '',
    aerodromes: false,
    navaids: false,
    obstacles: false,
    obstacleMin: '300',
    adLabels: true,
    navLabels: true,
    roseSize: '3.2',
    adPublic: true,
    adRestricted: false,
    adState: true,
    adHeli: false,
    adStrip: false,
    adControl: 'all',
    navVor: true,
    navTacan: true,
    navDme: true,
    navNdb: true,
    navIls: false,
    pointFont: '11',
    graticule: true,
    graticuleLabels: true,
    graticuleFont: '7',
    graticuleColor: '#365a6c',
    mora: false,
    moraFont: '12',
    moraColor: PALETTE.day.mora,
    moraOpacity: '90',
    moraSpacing: '70',
    vrpPoints: false,
    rnavPoints: false,
    vrpLabels: true,
    agglos: false,
    cityFont: '7',
    cityColor: '#17202a',
    cityLabelMin: '20000',
    turningPoints: true,
    missionZones: true,
    pointColor: '#d0021b',
    pointFill: '#d0021b',
    pointMarker: '8'
  };
  /** Profil intégré « route IFR » (V3, jamais en localStorage) : celui du studio pour les routes IFR (ifrRouteProfile,
   *  couloir de 10 NM, R / D / P / TRA / CTR / TMA / CTA, voies basses ou hautes selon le niveau) avec aérodromes,
   *  balises et MORA. */
  function routeProfile(levelFt = 0) {
    const low = !(levelFt >= AW_FL195);
    return {
      id: 'v3-ifr-route',
      base: 'positron',
      zones: ['R', 'D', 'P', 'TRA', 'CTR', 'TMA', 'CTA'],
      zoneList: [],
      zoneMode: 'white',
      corridorNm: 10,
      elements: {
        ...DEFAULTS,
        airwaysLow: low,
        airwaysHigh: !low,
        zoneFloor: low ? '' : String(AW_FL195),
        zoneCeil: low ? String(AW_FL195) : '',
        aerodromes: true,
        navaids: true,
        // the ILS and its paired DME under FL195 only (the ergonomist, 20 Dec 2026, V2): Low IFR, Auto at a low level; High IFR without
        navIls: low,
        mora: true,
        // hiérarchie de la carte du vol (px CSS à l'échelle 1) : libellés de la route 12-13, terrains et balises 10,
        // espaces 9, MORA 12 (sans fond), canevas 8 ; bandes des espaces plus claires pour laisser la route devant
        pointFont: '9',
        moraFont: '9',
        zoneFont: '7',
        graticuleFont: '6',
        zoneOpacity: '20'
      }
    };
  }
  /** Valeur d'un élément du profil (défaut si absent). */
  /** Un seul élément pour les noms des voies (§ 10.29 g) : awLabels ; un profil du studio ou d'une compagnie qui porte encore
   *  airwayLabels (l'ancien interrupteur du profil d'affichage) est lu comme awLabels quand celui-ci est absent. */
  const migrated = p => {
    const E = p?.elements;
    if (!E || !('airwayLabels' in E)) return p;
    const {
      airwayLabels,
      ...rest
    } = E;
    return {
      ...p,
      elements: 'awLabels' in rest ? rest : {
        ...rest,
        awLabels: airwayLabels
      }
    };
  };
  const el = (p, id) => {
    const v = p?.elements?.[id];
    return v === undefined || v === '' ? DEFAULTS[id] : v;
  };
  const on = (p, id) => !!el(p, id);

  // ---------------------------------------------------------------- géométrie
  const rad = d => d * Math.PI / 180;
  /** Distance orthodromique (NM). */
  const gc = (a, b) => {
    const p1 = rad(a.lat),
      p2 = rad(b.lat),
      dl = rad(b.lon - a.lon),
      h = Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
    return 2 * Math.asin(Math.min(1, Math.sqrt(h))) * R_NM;
  };
  /** (COPIE de rhumbNm de frame/lib/geo.js, comparée par frame/lib/test/geo.html.) Distance (NM) de a à b le long de la loxodromie : celle du devis (SOG-0243, Q-0019 : « oui »). */
  function rhumbNm(a, b) {
    const psi = lat => Math.log(Math.tan(Math.PI / 4 + Math.max(-89.9, Math.min(89.9, +lat)) * Math.PI / 360)),
      dPhi = rad(+b.lat - +a.lat),
      dLam = rad(((((+b.lon - +a.lon + 180) % 360) + 360) % 360) - 180),
      dPsi = psi(b.lat) - psi(a.lat),
      q = Math.abs(dPsi) > 1e-12 ? dPhi / dPsi : Math.cos(rad(+a.lat));
    return Math.hypot(dPhi, q * dLam) * R_NM;
  }
  /** Distances cumulées (NM) depuis le premier point, le long de la loxodromie de chaque tronçon (comme le devis de Carburant). */
  function distances(points) {
    const out = [0];
    for (let i = 1; i < points.length; i++) out.push(out[i - 1] + rhumbNm(points[i - 1], points[i]));
    return out;
  }
  /** (COPIE de rhumbAt de frame/lib/geo.js, que frame/lib/test/geo.html compare : un seul chemin pour tout ce qui longe la route, la loxodromie, SOG-0243.)
   *  Le point à la fraction f (0 à 1) de la distance de a à b le long de la loxodromie (cap constant : la droite de la carte Mercator) : { lat, lon } ; la latitude est
   *  linéaire en f, la longitude suit la projection de Mercator ; longitude continue avec celles de a et de b (route déroulée). */
  function rhumbAt(a, b, f) {
    const psi = lat => Math.log(Math.tan(Math.PI / 4 + Math.max(-89.9, Math.min(89.9, +lat)) * Math.PI / 360)),
      dPsi = psi(b.lat) - psi(a.lat),
      lat = +a.lat + (+b.lat - +a.lat) * f,
      dl = ((((+b.lon - +a.lon + 180) % 360) + 360) % 360) - 180;
    if (Math.abs(dPsi) < 1e-12) return {
      lat,
      lon: +a.lon + dl * f
    };
    return {
      lat,
      lon: +a.lon + dl * (psi(lat) - psi(a.lat)) / dPsi
    };
  }
  /** Emprise { w, s, e, n } des points, élargie de marginNm (au moins 10 % de chaque côté). */
  function bboxOf(points, marginNm = 25) {
    const ok = points.filter(p => Number.isFinite(p?.lat) && Number.isFinite(p?.lon));
    if (!ok.length) return null;
    let s = 90,
      n = -90,
      w = 180,
      e = -180;
    for (const p of ok) {
      s = Math.min(s, p.lat);
      n = Math.max(n, p.lat);
      w = Math.min(w, p.lon);
      e = Math.max(e, p.lon);
    }
    const k = Math.max(.2, Math.cos(rad((s + n) / 2))),
      dy = Math.max(marginNm / 60, (n - s) * .1),
      dx = Math.max(marginNm / 60 / k, (e - w) * .1);
    return {
      w: w - dx,
      s: Math.max(-85, s - dy),
      e: e + dx,
      n: Math.min(85, n + dy)
    };
  }
  /** Projection de Mercator qui fait tenir l'emprise b dans W × H (marge pad px), nord en haut : toC et l'emprise
   *  réellement affichée. */
  function mercator(b, W, H, pad = 8) {
    const my = lat => Math.log(Math.tan(Math.PI / 4 + rad(lat) / 2)),
      x0 = rad(b.w),
      x1 = rad(b.e),
      y0 = my(b.s),
      y1 = my(b.n),
      k = Math.min((W - 2 * pad) / (x1 - x0 || 1e-9), (H - 2 * pad) / (y1 - y0 || 1e-9)),
      ox = (W - (x1 - x0) * k) / 2,
      oy = (H - (y1 - y0) * k) / 2,
      inv = (x, y) => ({
        lon: (((x - ox) / k + x0) * 180) / Math.PI,
        lat: (2 * Math.atan(Math.exp(y1 - (y - oy) / k)) - Math.PI / 2) * 180 / Math.PI
      }),
      tl = inv(0, 0),
      br = inv(W, H);
    return {
      toC: (lat, lon) => ({
        x: ox + (rad(lon) - x0) * k,
        y: oy + (y1 - my(lat)) * k
      }),
      toLL: inv,
      shown: {
        w: tl.lon,
        n: tl.lat,
        e: br.lon,
        s: br.lat
      }
    };
  }

  // ---------------------------------------------------------------- dessin (espaces et voies : render_airspace.js ; route : render_route.js)
  /** Texte gras avec halo blanc, centré verticalement sur y. */
  function halo(ctx, text, x, y, size, color, align = 'left', alpha = 1) {
    ctx.save();
    ctx.font = `700 ${size}px Arial,sans-serif`;
    ctx.textAlign = align;
    ctx.textBaseline = 'middle';
    ctx.lineJoin = 'round';
    ctx.strokeStyle = paper();
    ctx.lineWidth = Math.max(2, size * .28);
    ctx.strokeText(text, x, y);
    ctx.fillStyle = color;
    ctx.globalAlpha = alpha;
    ctx.fillText(text, x, y);
    ctx.restore();
  }
  /** Le point est dans l'emprise b (qui peut dépasser 180° : vue de la ligne de changement de date) : sa longitude est
   *  prise à la copie la plus proche du milieu de l'emprise. */
  const inBox = (b, lat, lon) => {
    if (!(lat >= b.s && lat <= b.n)) return false;
    const l = lon >= b.w && lon <= b.e ? lon : nearLon(lon, (b.w + b.e) / 2);
    return l >= b.w && l <= b.e;
  };
  /** Vrai si le segment a → b ({ x, y }) traverse le rectangle r ({ x0, y0, x1, y1 }) (Liang-Barsky). */
  const cuts = (a, b, r) => {
    if (Math.max(a.x, b.x) < r.x0 || Math.min(a.x, b.x) > r.x1 || Math.max(a.y, b.y) < r.y0 || Math.min(a.y, b.y) > r.y1) return false;
    const dx = b.x - a.x,
      dy = b.y - a.y;
    let t0 = 0,
      t1 = 1;
    for (const [p, q] of [
        [-dx, a.x - r.x0],
        [dx, r.x1 - a.x],
        [-dy, a.y - r.y0],
        [dy, r.y1 - a.y]
      ]) {
      if (p === 0) {
        if (q < 0) return false;
        continue;
      }
      const t = q / p;
      if (p < 0) {
        if (t > t1) return false;
        if (t > t0) t0 = t;
      } else {
        if (t < t0) return false;
        if (t < t1) t1 = t;
      }
    }
    return t0 <= t1;
  };
  /** Fond uni (pas de tuiles) : mer, puis terres d'après les contours de pays [lon, lat]. */
  function drawBackground(ctx, toC, W, H, rings, {
    sea = '#dfe9f2',
    land = '#f7f5ef',
    border = '#b9b3a6'
  } = {}) {
    ctx.save();
    ctx.fillStyle = sea;
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = land;
    ctx.strokeStyle = border;
    ctx.lineWidth = 1;
    // copies du monde dans la vue (une vue de la ligne de changement de date : 170° à 205° montre la Sibérie et, à 360° de
    // là, l'Alaska) ; toC est la projection brute (une longitude = un x), les contours sont en [-180, 180[
    const x0 = toC(0, 0).x,
      k = toC(0, 1).x - x0,
      offs = [];
    if (k > 0)
      for (let c = Math.floor((-x0 / k + 180) / 360); c <= Math.floor(((W - x0) / k + 180) / 360) && offs.length < 4; c++) offs.push(c *
        360);
    if (!offs.length) offs.push(0);
    for (const off of offs)
      for (const r of rings || []) {
        ctx.beginPath();
        r.forEach(([lon, lat], i) => {
          const q = toC(lat, lon + off);
          i ? ctx.lineTo(q.x, q.y) : ctx.moveTo(q.x, q.y);
        });
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      }
    ctx.restore();
  }

  /** Couche « Procédures » : les terrains visibles prennent la couleur de leur niveau de couverture (cov(icao) → 'green' |
   *  'orange' | 'red', ou rien tant que la réponse n'est pas là : symbole d'origine) ; ok / warn / err du design, le fond
   *  clair du symbole étant la même teinte éclaircie vers le fond du dessin. Les terrains hors cadre ne sont pas demandés. */
  function coverPins(ads, toC, W, H, detailed, cov) {
    const t = T || tokens(),
      bg = rgbOf(t.bg) || [255, 255, 255],
      paint = {};
    for (const [lv, k] of [
        ['green', 'ok'],
        ['orange', 'warn'],
        ['red', 'err']
      ]) {
      const m = rgbOf(t[k]) || [128, 128, 128];
      paint[lv] = {
        main: t[k],
        pale: `rgb(${m.map((x, i) => Math.round(x * .25 + bg[i] * .75)).join(',')})`
      };
    }
    return ads.map(a => {
      if (!a.icao || !(detailed || A().adPublic(a) || a.state)) return a; // un statut absent : l'ordinaire (règle (b), K2863)
      const p = toC(a.lat, a.lon);
      if (p.x < -30 || p.y < -30 || p.x > W + 30 || p.y > H + 30) return a;
      const c = paint[cov(a.icao)];
      return c ? {
        ...a,
        cov: c
      } : a;
    });
  }

  function drawPoints(ctx, data, toC, W, H, scale, b, pl, profile, cov, coverZoom = null, look = null) {
    const ad = on(profile, 'aerodromes'),
      nv = on(profile, 'navaids'),
      ob = on(profile, 'obstacles');
    // les terrains GARDÉS (ceux du vol, l'épinglé, le consulté : l'ergonome, 16 déc. 2026, « un calque éteint ne cache jamais un terrain que le pilote a
    // choisi ») sont dessinés quels que soient leur genre et l'état des calques
    const kept = (look?.kept || []).filter(a => Number.isFinite(+a?.lat) && Number.isFinite(+a?.lon) && adCode(a));
    if (!(ad || nv || ob || kept.length)) return {
      ads: [],
      navs: []
    };
    const c = {
        lat: (b.n + b.s) / 2,
        lon: (b.e + b.w) / 2
      },
      ctl = el(profile, 'adControl') || 'all',
      // le genre d'un terrain est ce que la base en dit (type : HP hélistation, LS plate-forme ULM / terrain d'atterrissage, sinon aérodrome), jamais la longueur de
      // sa piste en dur (un aérodrome en herbe est un aérodrome) ; un statut ABSENT n'est pas « restreint » : seul public === false l'est, l'inconnu se dessine comme
      // l'ordinaire (l'ergonome, 23 déc. 2026)
      adOk = a => (a.type === 'HP' ? on(profile, 'adHeli') : a.type === 'LS' ? on(profile, 'adStrip') : a.state ? on(profile, 'adState') :
        a
        .public === false ? on(profile, 'adRestricted') : on(profile, 'adPublic')) && (ctl === 'all' || (ctl ===
        'ctl') === !!a.controlled),
      // a DME paired with an ILS (the same ident, at the same aerodrome) is drawn only with its ILS (the ergonomist, 20 Dec 2026, V2: « un DME
      // orphelin de son ILS est une incohérence, pas une information ») — one rule for every view, `navIls`, no key of its own
      ilsDme = ilsDmeOf(data.navaids),
      navOk = n => n.kind === 'ILS' ? on(profile, 'navIls') : n.kind === 'NDB' ? on(profile, 'navNdb') : n.kind === 'DME' ? on(profile,
        'navDme') && (!ilsDme(n) || on(profile, 'navIls')) : n.kind === 'TACAN' || n.tacan ? on(profile, 'navTacan') : on(profile,
        'navVor');
    const pxDeg = toC(c.lat, c.lon + 1).x - toC(c.lat, c.lon).x,
      ads0 = ad ? (data.aerodromes || []).filter(adOk) : [],
      keptCodes = new Set(kept.map(adCode)),
      // un terrain gardé est pris dans les données lues quand il y est (sa fiche entière), sinon tel que l'écran le donne ; marqué `end` : sa place
      // passe avant les autres et il échappe au plafond du nombre (aero_symbols.js drawPoints)
      ads = [...ads0.filter(a => !keptCodes.has(adCode(a))), ...kept.map(k => ({
        ...((data.aerodromes || []).find(a => adCode(a) === adCode(k)) || k),
        end: true
      }))];
    // les terrains, des plus gros aux plus petits, au plus un par 12 000 px² de la vue (≈ 60 sur un écran de bureau) ; le symbole suit le
    // zoom : à 60 % sous COVER_ZOOM, pleine taille à partir de runwayZoom (SPEC § 3, « Density »)
    const zNow = zoomOf(pxDeg),
      cz = coverZoom ?? 7,
      rz = +look?.runwayZoom || 11;
    const got = A().drawPoints(ctx, {
      aerodromes: cov ? coverPins(ads, toC, W, H, coverZoom != null && zoomOf(pxDeg) >= coverZoom, cov) : ads,
      // a paired DME marked `ils` (the AeroDB base does not mark it): it takes its place after its ILS (aero_symbols.js NAV_RANK)
      navaids: nv ? (data.navaids || []).filter(navOk).map(n => n.kind === 'DME' && !n.ils && ilsDme(n) ? {
        ...n,
        ils: true
      } : n) : [],
      obstacles: []
    }, toC, {
      W,
      H,
      scale,
      font: +el(profile, 'pointFont') * PT * scale,
      aerodromes: ad || kept.length > 0,
      navaids: nv,
      obstacles: ob,
      obstacleMin: +el(profile, 'obstacleMin') || 300,
      pxPerDegree: toC(c.lat, c.lon + 1).x - toC(c.lat, c.lon).x,
      placer: pl,
      rose: +el(profile, 'roseSize'),
      adLabels: on(profile, 'adLabels'),
      navLabels: on(profile, 'navLabels'),
      adScale: !look ? 1 : zNow >= rz ? 1 : zNow <= cz ? .6 : .6 + .4 * (zNow - cz) / (rz - cz),
      adCap: look ? Math.max(12, Math.round(W * H / 12000)) : null,
      magVarAt: MV
    });
    if (ob) drawObstacles(ctx, data.obstacles || [], toC, W, H, scale, pl, profile, pxDeg);
    return {
      ads,
      drawn: got?.aerodromes || [], // ceux dont le symbole est dessiné (le dessin léger les reprend)
      navs: got?.navaids || []
    };
  }
  /** Obstacles : symboles de la copie du studio (regroupés à l'écran, sans leur libellé), puis, de près (vue rapprochée,
   *  300 px par degré et plus), la hauteur à côté du symbole : « 450 AGL (1230) » — hauteur sol en pieds, altitude du
   *  sommet entre parenthèses ; posée seulement là où il y a la place. */
  function drawObstacles(ctx, list, toC, W, H, scale, pl, profile, pxDeg) {
    if (!list.length) return;
    const min = +el(profile, 'obstacleMin') || 300,
      detailed = pxDeg >= 180,
      s = Math.max(4, 6 * scale),
      cell = s * (detailed ? 2.2 : 3.5),
      keep = new Map();
    for (const o of list) {
      if (o.hgt < min || (!detailed && o.hgt < 500)) continue;
      const p = toC(o.lat, o.lon);
      if (p.x < -30 || p.y < -30 || p.x > W + 30 || p.y > H + 30) continue;
      const k = `${Math.floor(p.x / cell)}|${Math.floor(p.y / cell)}`,
        cur = keep.get(k);
      if (!cur || o.elev > cur.o.elev) keep.set(k, {
        o,
        p
      });
    }
    const shown = [...keep.values()];
    A().drawPoints(ctx, {
      obstacles: shown.map(x => x.o)
    }, toC, {
      W,
      H,
      scale,
      font: 0,
      aerodromes: false,
      navaids: false,
      obstacles: true,
      obstacleMin: min,
      pxPerDegree: pxDeg,
      placer: pl
    });
    if (pxDeg < 300) return;
    const f = Math.max(9, +el(profile, 'pointFont') * PT * scale * .85),
      col = palette((T || tokens()).dark).obstacleLabel;
    for (const {
        o,
        p
      }
      of shown) {
      if (!Number.isFinite(+o.hgt)) continue;
      const text = `${Math.round(+o.hgt)} AGL${Number.isFinite(+o.elev) ? ` (${Math.round(+o.elev)})` : ''}`,
        x0 = p.x + s * .9,
        y = p.y - s * .9,
        w = text.length * f * .58;
      A().ask(pl, {
        layer: 'points',
        rank: 'obstacle',
        key: `${o.id ?? ''}@${(+o.lat).toFixed(4)},${(+o.lon).toFixed(4)}`,
        anchor: p,
        boxes: [{
          x0,
          y0: y - f * .65,
          x1: x0 + w,
          y1: y + f * .65
        }],
        paint: () => halo(ctx, text, x0, y, f, col, 'left')
      });
    }
  }

  /** Route vraie (°) de a vers b. */
  const trackOf = (a, b) => {
    const p1 = rad(a.lat),
      p2 = rad(b.lat),
      dl = rad(b.lon - a.lon),
      y = Math.sin(dl) * Math.cos(p2),
      x = Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl);
    return (Math.atan2(y, x) * 180 / Math.PI + 360) % 360;
  };
  const deg3 = d => `${String(Math.round(d) % 360).padStart(3, '0')}°`;
  /** SOG-0814 : les bandes d'un tronçon de voie, { low, high } — la seule règle, lue par le dessin (render_airspace.js), le dessin
   *  léger d'un geste (draw, light) et la bulle (tips.js). Le FL195 est la limite française entre les voies basses et hautes.
   *  Chaque bande se décide sur les niveaux quand ils suffisent ; ce qu'ils ne disent pas, le nom le dit (U : haute, sinon basse ;
   *  l'ergonome, reprise du 4/12). BASSE : plancher lu sous le FL195 → oui ; plancher lu au FL195 ou plus → non ; plancher non lu →
   *  oui si le plafond lu est au FL195 ou dessous (tout le tronçon est dessous), sinon le nom. HAUTE : plafond lu au-dessus du FL195,
   *  ou plancher lu au FL195 ou plus → oui ; plafond lu au FL195 ou dessous → non (un plafond AU FL195 n'est pas haut) ; sinon le nom.
   *  Un tronçon à cheval est dans les deux. Un niveau non lu n'est jamais lu comme 0 ni comme illimité : absent, non numérique ou 0
   *  (plancher comme plafond ; 66 000 ft et plus : UNL, lu et haut). */
  // la coupe du FL195 : la copie de frame/lib/current_flight.js UPPER_BAND_FT (un script classique n'importe rien), égale (K3339) ; lue aussi par
  // routeProfile, appelé après le chargement du script
  const AW_FL195 = 19500;
  const awLevel = v => v == null || v === '' || !Number.isFinite(+v) || +v <= 0 ? null : +v;
  /** SOG-0815 (l'ergonome) : le SEUL écrivain du niveau d'une voie (pieds), pour la bulle comme pour la coupe ; un niveau lu (awLevel)
   *  par l'écrivain commun (frame/lib/vlimit.js) : « 4500 ft AMSL » sous 5000 ft, « FL065 », « UNL » à 66 000 ft et plus ; un niveau
   *  non lu : sa marque, « ? » (SogVlimit.UNREAD), jamais « SFC » ni « UNL ». */
  const awLimit = v => {
    const l = awLevel(v),
      V = window.SogVlimit;
    return l == null ? V.UNREAD : V.limitText(l >= 66000 ? 'UNL' : l >= 5000 ? `FL${Math.round(l / 100)}` : String(Math.round(l)));
  };
  const awBands = g => {
    const lo = awLevel(g?.lower),
      up = awLevel(g?.upper),
      u = /^U/.test(String(g?.route || ''));
    return {
      low: lo != null ? lo < AW_FL195 : up != null && up <= AW_FL195 || !u,
      high: up != null && up > AW_FL195 || lo != null && lo >= AW_FL195 ? true : up != null ? false : u
    };
  };

  function drawFixes(ctx, fixes, toC, W, H, scale, pl) {
    const f = 8 * PT * scale * .85,
      rr = 4 * scale,
      col = (T ||= tokens()).fg;
    ctx.save();
    for (const v of fixes) {
      const p = toC(v.lat, v.lon);
      if (p.x < -10 || p.y < -10 || p.x > W + 10 || p.y > H + 10) continue;
      ctx.beginPath();
      ctx.moveTo(p.x, p.y - rr);
      ctx.lineTo(p.x + rr * .87, p.y + rr * .5);
      ctx.lineTo(p.x - rr * .87, p.y + rr * .5);
      ctx.closePath();
      ctx.fillStyle = paper();
      ctx.fill();
      ctx.strokeStyle = v.xp ? T.muted : col; // le bout d'une voie lue dans X-Plane : l'encre atténuée
      ctx.lineWidth = 1.3 * scale;
      ctx.stroke();
      const w = v.id.length * f * .62;
      A().ask(pl, {
        layer: 'points',
        rank: 'fix',
        key: `${v.id}@${(+v.lat).toFixed(4)},${(+v.lon).toFixed(4)}`,
        anchor: p,
        boxes: [{
          x0: p.x - w / 2,
          y0: p.y + rr + 1,
          x1: p.x + w / 2,
          y1: p.y + rr + 1 + f * 1.2
        }],
        paint: () => halo(ctx, v.id, p.x, p.y + rr + 2 + f * .6, f, v.xp ? T.muted : col, 'center')
      });
    }
    ctx.restore();
  }
  /** Points de report VFR (losange vert) et points RNAV en route (triangle bleu), identifiant à côté. */
  /** VRP d'hélicoptères : « -H- » dans l'identifiant de la base publiée (MN-H-HE). */
  const vrpRotary = id => /-H-/.test(String(id || ''));
  /** Code court d'un point de report : celui que la carte écrit (lisibilité d'abord), jamais le nom long. L'identifiant de
   *  la base porte le préfixe du terrain (« MN-SE » → « SE ») et « H- » pour un hélicoptère (« MN-H-HE » → « HE »). */
  const vrpCode = id => {
    const s = String(id || ''),
      i = s.indexOf('-');
    return (i > 0 ? s.slice(i + 1) : s).replace(/^H-/, '');
  };
  /** Couleur d'un point de report VFR : voilure fixe dans la couleur du texte (--sog-fg), voilure tournante en vert. */
  const vrpColor = id => vrpRotary(id) ? VRP_HELI : (T || tokens()).fg;
  /** Clé d'un code de point de report : sans casse ni espaces (« na », « N A » = « NA »). */
  const vrpNorm = c => String(c || '').toUpperCase().replace(/\s+/g, '');
  /** Un point de report par code et par lieu. Le SIA publie chaque VRP deux fois dans le XML : « QT-N » avec sa description
   *  (« Relais hertzien 2 NM Sud Steenvoorde ») et « N » nu, dont le nom est le code, au même endroit (25 octobre 2026,
   *  « Bug LFQN. Points de report VFR doublonnés »). Deux entrées de même code à 0,5 NM au plus sont le même point, si l'une
   *  des deux au moins est nue (ou si elles ont le même identifiant : deux zones qui se recouvrent) ; deux identifiants
   *  préfixés différents (deux terrains) restent deux points. On garde la description la plus riche (celle qui n'est pas
   *  égale au code), puis l'identifiant préfixé (il porte « -H- » des hélicoptères), puis le premier lu ; sa position est
   *  celle de l'entrée gardée. L'ordre de lecture est conservé. */
  function dedupeVrp(list, tolNm = .5) {
    const kept = [],
      by = new Map(),
      nm = (a, b) => Math.hypot(+a.lat - +b.lat, ((+a.lon - +b.lon + 540) % 360 - 180) * Math.cos(+a.lat * Math.PI / 180)) * 60,
      bare = v => !String(v.id).includes('-'),
      rich = v => !!v.name && vrpNorm(v.name) !== vrpNorm(vrpCode(v.id)),
      rank = v => (rich(v) ? 2 : 0) + (bare(v) ? 0 : 1);
    for (const v of list || []) {
      if (!v) continue;
      const k = vrpNorm(vrpCode(v.id)),
        row = by.get(k) || by.set(k, []).get(k),
        i = row.findIndex(q => nm(q.v, v) <= tolNm && (q.v.id === v.id || bare(q.v) || bare(v)));
      if (i < 0) {
        const q = {
          v,
          at: kept.length
        };
        row.push(q);
        kept.push(v);
      } else if (rank(v) > rank(row[i].v)) {
        row[i].v = v;
        kept[row[i].at] = v;
      }
    }
    return kept;
  }
  const VRP_HELI = PALETTE.day.vrpHeli;

  function drawVrp(ctx, data, toC, W, H, scale, b, pl, profile) {
    const vrp = on(profile, 'vrpPoints') && data.vrp?.length,
      rnav = on(profile, 'rnavPoints') && data.points?.length,
      hits = []; // points de report dessinés, à leur place à l'écran (toucher d'un point de report)
    if (!vrp && !rnav) return hits;
    const lab = el(profile, 'vrpLabels') !== false,
      t = {
        s: b.s - .2,
        n: b.n + .2,
        w: b.w - .3,
        e: b.e + .3
      },
      f = 8 * PT * scale * .85,
      mark = (v, col, r, shape, text = v.id) => {
        if (!inBox(t, v.lat, v.lon)) return false;
        const p = toC(v.lat, v.lon);
        if (p.x < -20 || p.y < -20 || p.x > W + 20 || p.y > H + 20) return false;
        ctx.beginPath();
        if (shape === 'tri') {
          ctx.moveTo(p.x, p.y - r);
          ctx.lineTo(p.x + r * .87, p.y + r * .5);
          ctx.lineTo(p.x - r * .87, p.y + r * .5);
        } else {
          ctx.moveTo(p.x, p.y - r);
          ctx.lineTo(p.x + r, p.y);
          ctx.lineTo(p.x, p.y + r);
          ctx.lineTo(p.x - r, p.y);
        }
        ctx.closePath();
        ctx.fillStyle = paper();
        ctx.fill();
        ctx.strokeStyle = col;
        ctx.lineWidth = 1.5 * scale;
        ctx.stroke();
        // its symbol reserved: a label moves off it (K2864, the ergonomist, 23 Dec 2026)
        pl?.add?.({
          x0: p.x - r - 1,
          y0: p.y - r - 1,
          x1: p.x + r + 1,
          y1: p.y + r + 1
        }, 'vrpSymbol');
        if (lab && text) {
          const w = text.length * f * .62;
          A().ask(pl, {
            layer: 'vrp',
            rank: 'vrp',
            key: `${v.id}@${(+v.lat).toFixed(4)},${(+v.lon).toFixed(4)}`,
            anchor: p,
            boxes: [{
              x0: p.x + r + 2,
              y0: p.y - f * .7,
              x1: p.x + r + 4 + w,
              y1: p.y + f * .7
            }],
            paint: () => halo(ctx, text, p.x + r + 3, p.y, f, col, 'left')
          });
        }
        return true;
      };
    ctx.save();
    hits.xp = []; // les points lus dans X-Plane, dessinés : leur fiche au toucher (draw.js : avec les balises, tips.js navTap)
    if (rnav)
      for (const v of data.points)
        if (v.type === 'ICAO') mark(v, '#1f5fa8', 4 * scale, 'tri');
        // un point d'une zone sans réseau officiel, lu dans X-Plane : le même triangle, dans l'encre atténuée du design (l'ergonome, 29 déc. 2026)
        else if (v.xp && mark(v, (T || tokens()).muted, 4 * scale, 'tri')) hits.xp.push({
      n: v,
      merged: [],
      ...toC(v.lat, v.lon)
    });
    if (vrp)
      for (const v of data.vrp)
        if (mark(v, vrpColor(v.id), 4.5 * scale, 'diamond', vrpCode(v.id))) hits.push({
          v,
          ...toC(v.lat, v.lon)
        });
    ctx.restore();
    return hits;
  }
  /** Villes à dessiner (les plus peuplées d'abord, sans recouvrement) : libellés au-dessus de cityLabelMin si le profil
   *  montre les villes, symboles OACI au-dessus de population si « agglomérations ». */
  function cityList(cities, profile, toC, b, scale, pl) {
    const labels = !!profile?.cities,
      agg = on(profile, 'agglos');
    if (!(labels || agg) || !cities?.length) return [];
    const labMin = labels ? (+el(profile, 'cityLabelMin') || 0) : Infinity,
      min = Math.min(agg ? (+profile.population || 0) : Infinity, labMin),
      font = +el(profile, 'cityFont') * PT * scale,
      out = [];
    for (const c of [...cities].sort((x, y) => (y.population || 0) - (x.population || 0))) {
      if ((c.population || 0) < min) break;
      if (!inBox(b, c.lat, c.lon)) continue;
      const label = (c.population || 0) >= labMin,
        q = toC(c.lat, c.lon),
        g = agg ? A().cityGlyph(c.population, scale).r : 3 * scale,
        r = label ? {
          x0: q.x - g,
          y0: q.y - font * 1.2,
          x1: q.x + g + 5 * scale + String(c.name).length * font * .62,
          y1: q.y + Math.max(g, font * .5)
        } : {
          x0: q.x - g - 1,
          y0: q.y - g - 1,
          x1: q.x + g + 1,
          y1: q.y + g + 1
        };
      A().ask(pl, {
        layer: 'cities',
        rank: 'town',
        key: `${c.name}@${(+c.lat).toFixed(4)},${(+c.lon).toFixed(4)}`,
        anchor: q,
        boxes: [r],
        paint: () => out.push({
          c,
          q,
          label
        })
      });
    }
    return out;
  }

  function drawCities(ctx, list, profile, scale, W, H) {
    const font = +el(profile, 'cityFont') * PT * scale,
      color = el(profile, 'cityColor'),
      agg = on(profile, 'agglos');
    for (const {
        c,
        q,
        label
      }
      of list) {
      if (q.x < 0 || q.y < 0 || q.x > W || q.y > H) continue;
      let r = 2.5 * scale;
      if (agg) r = A().drawCity(ctx, c.population, q, scale);
      else {
        ctx.beginPath();
        ctx.arc(q.x, q.y, r, 0, Math.PI * 2);
        ctx.fillStyle = color;
        ctx.fill();
      }
      if (label) halo(ctx, c.name, q.x + r + 3 * scale, q.y - r - 3 * scale, font, color);
    }
  }
  const ZONE_STYLE = {
    search: PALETTE.day.missionSearch,
    exclusion: PALETTE.day.missionExclusion,
    mission: PALETTE.day.missionZone
  };
  /** Zones de la mission : fond, hachures à 45°, liseré blanc et tireté de la couleur de la zone, nom au-dessus. */
  function drawMissionZones(ctx, zones, toC, scale, pl, profile, flat = false) {
    if (!zones?.length || !on(profile, 'missionZones')) return;
    const f = 10 * scale;
    ctx.save();
    for (const z of zones) {
      const [stroke, fill] = ZONE_STYLE[z.kind] || ZONE_STYLE.mission,
        path = new Path2D();
      let top;
      if (z.points?.length) {
        const q = z.points.map(p => toC(p.lat, p.lon));
        q.forEach((p, i) => i ? path.lineTo(p.x, p.y) : path.moveTo(p.x, p.y));
        path.closePath();
        top = {
          x: q.reduce((a, p) => a + p.x, 0) / q.length,
          y: Math.min(...q.map(p => p.y))
        };
      } else {
        const c = toC(z.lat, z.lon),
          e = toC(z.lat, z.lon + z.radiusKm / (111.32 * Math.cos(rad(z.lat)))),
          n = toC(z.lat + z.radiusKm / 111.32, z.lon);
        path.ellipse(c.x, c.y, Math.abs(e.x - c.x), Math.abs(n.y - c.y), 0, 0, Math.PI * 2);
        top = {
          x: c.x,
          y: n.y
        };
      }
      ctx.fillStyle = fill;
      ctx.fill(path);
      if (!flat) { // la vue de mission : un aplat léger, sans hachures (SOG-0137)
        ctx.save();
        ctx.clip(path);
        ctx.strokeStyle = stroke;
        ctx.globalAlpha = .3;
        ctx.lineWidth = Math.max(.8, 1.2 * scale);
        const cv = ctx.canvas,
          step = 9 * scale,
          hatch = new Path2D();
        for (let x = -cv.height; x < cv.width; x += step) {
          hatch.moveTo(x, 0);
          hatch.lineTo(x + cv.height, cv.height);
        }
        ctx.stroke(hatch);
        ctx.restore();
      }
      ctx.strokeStyle = 'rgba(255,255,255,.9)';
      ctx.lineWidth = Math.max(3, 5 * scale);
      ctx.stroke(path);
      ctx.strokeStyle = stroke;
      ctx.lineWidth = Math.max(1.6, 2.6 * scale);
      ctx.setLineDash([9 * scale, 5 * scale]);
      ctx.stroke(path);
      ctx.setLineDash([]);
      const text = z.name || z.id,
        w = String(text).length * f * .6;
      A().ask(pl, {
        layer: 'missionZones',
        rank: 'mission',
        key: `mz:${z.id || text}`,
        anchor: top,
        boxes: [{
          x0: top.x - w / 2,
          y0: top.y - f * 1.6,
          x1: top.x + w / 2,
          y1: top.y - f * .2
        }],
        paint: () => halo(ctx, text, top.x, top.y - f * .8, f, stroke, 'center')
      });
    }
    ctx.restore();
  }
  /** The same place for a mission point and a route point (1e-4°, about 10 m). */
  const samePos = (a, b) => Number.isFinite(+a?.lat) && Number.isFinite(+b?.lat) && Math.abs(a.lat - b.lat) < 1e-4 && Math.abs(wrapLon(a
    .lon - b.lon)) < 1e-4;
  /** Le texte d'un point de mission : son nom, puis son rôle (sub, dit par la Carte dans la langue) quand il en dit plus. */
  const pointText = p => {
    const name = String(p.name || p.id || ''),
      sub = String(p.sub || '');
    return sub && sub.toLowerCase() !== name.toLowerCase() ? `${name} · ${sub}` : name;
  };
  /** Points de la mission (départ, points tournants, cible, rendez-vous…) : rond plein ; leurs noms : askPointNames. */
  function drawMissionPoints(ctx, points, toC, W, H, scale, profile) {
    if (!points?.length || !on(profile, 'turningPoints')) return;
    const radius = (+el(profile, 'pointMarker') || 8) * scale / 2,
      color = el(profile, 'pointColor'),
      fill = el(profile, 'pointFill');
    for (const point of points) {
      const p = toC(point.lat, point.lon);
      if (p.x < 0 || p.y < 0 || p.x > W || p.y > H) continue;
      ctx.beginPath();
      ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);
      ctx.fillStyle = fill;
      ctx.fill();
      ctx.strokeStyle = color;
      ctx.lineWidth = Math.max(1, 2 * scale);
      ctx.stroke();
    }
  }
  /** Noms des points de la mission, demandés au placeur : au nord-est du point, sinon sud-est, nord-ouest, sud-ouest, dessus, dessous ; la cible
   *  toujours écrite, et un point de la route (la route lui laisse son nom : missionNamed), un autre nom sans place se tait. Peints par la couche 'missionTexts', après tous les traits. */
  function askPointNames(ctx, pl, points, toC, scale, profile, onRoute = () => false) {
    if (!pl || !points?.length || !on(profile, 'turningPoints')) return;
    const radius = (+el(profile, 'pointMarker') || 8) * scale / 2,
      font = (+el(profile, 'pointFont') || 11) * PT * scale,
      gap = 3 * scale,
      h = font * 1.15,
      color = el(profile, 'pointColor');
    for (const p of points) {
      const q = toC(p.lat, p.lon),
        text = pointText(p),
        w = text.length * font * .62,
        dx = radius + gap;
      pl.add({ // le disque lui-même : aucun nom ne le couvre
        x0: q.x - radius,
        y0: q.y - radius,
        x1: q.x + radius,
        y1: q.y + radius
      });
      A().ask(pl, {
        layer: 'missionPoints',
        rank: 'missionPoint',
        key: `mp:${p.id || p.name}`,
        anchor: q,
        force: p.role === 'TARGET' || onRoute(p) ? 'reserve' :
        false, // the target, and a point whose route name gave way to this one, are always written
        // [left edge, middle line, alignment]: the four corners, then centred above and below
        boxes: [
          [dx, -dx, 'left'],
          [dx, dx, 'left'],
          [-dx - w, -dx, 'right'],
          [-dx - w, dx, 'right'],
          [-w / 2, -dx - h, 'center'],
          [-w / 2, dx + h, 'center']
        ].map(([x, y, align]) => ({
          x0: q.x + x,
          y0: q.y + y - h / 2,
          x1: q.x + x + w,
          y1: q.y + y + h / 2,
          align
        })),
        paint: r => halo(ctx, text, r.align === 'left' ? r.x0 : r.align === 'right' ? r.x1 : (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2,
          font,
          color, r.align)
      });
    }
  }
  const gridStep = span => [1, 2, 5, 10, 15, 20, 30, 60, 120, 300].map(m => m / 60).find(v => v >= span / 5) || 5;

  function gridValues(a, b, step) {
    const out = [];
    if (!(Math.abs(b - a) / step <= 2000))
      return out; // une emprise infinie ou absurde : pas de graticule (la boucle prendrait sa borne dans la donnée)
    for (let v = Math.ceil(a / step - 1e-9) * step; v <= b + 1e-9; v += step) out.push(+v.toFixed(6));
    return out;
  }

  function geoLabel(value, lat = false) {
    if (!lat) value = wrapLon(value); // 195° → 165° W
    const hemi = lat ? (value < 0 ? 'S' : 'N') : value === -180 ? '' : (value < 0 ? 'W' : 'E'), // 180° : ni est ni ouest
      a = Math.abs(value);
    let d = Math.floor(a + 1e-9),
      m = Math.round((a - d) * 60);
    if (m === 60) {
      d++;
      m = 0;
    }
    return `${lat ? d : String(d).padStart(3, '0')}°${String(m).padStart(2, '0')}′${hemi}`;
  }
  const moraFt = c => c.moraFt ?? +String(c.mora).replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹]/g, d => '⁰¹²³⁴⁵⁶⁷⁸⁹'.indexOf(d)) * 100;
  const SUP = '⁰¹²³⁴⁵⁶⁷⁸⁹';
  /** Notation MORA « 3⁵ » (milliers, centaines en exposant) d'une hauteur en ft. */
  const moraLabel = ft => {
    const h = Math.ceil(ft / 100);
    return `${Math.floor(h / 10)}${SUP[h % 10]}`;
  };

  function drawGridMora(ctx, cells, toC, b, W, H, scale, pl, profile, edge = {
    x: 0,
    y: 0
  }) {
    const gridColor = el(profile, 'graticuleColor'),
      span = Math.min(b.n - b.s, b.e - b.w),
      gs = on(profile, 'graticule') ? gridStep(span) : 0;
    // la place des libellés du canevas (px du canvas), rendue au dessin : row, le bas de la rangée des longitudes au bord haut ; col, la droite de
    // la colonne des latitudes au bord gauche (0 : aucun) — la bulle de la carte ne se pose jamais dessus (tips.js)
    const grid = {
      row: 0,
      col: 0
    };
    if (gs) {
      ctx.save();
      ctx.strokeStyle = gridColor;
      ctx.globalAlpha = .3;
      ctx.lineWidth = Math.max(.75, .75 * scale);
      const font = +el(profile, 'graticuleFont') * PT * scale,
        labels = on(profile, 'graticuleLabels'),
        // libellé du canevas écrit seulement là où il ne recouvre rien (noms d'espaces, de la route…)
        gridLabel = (text, x, y, align) => {
          const w = text.length * font * .6,
            x0 = align === 'center' ? x - w / 2 : x;
          A().ask(pl, {
            layer: 'gridMora',
            rank: 'grid',
            key: `${text}@${Math.round(x)},${Math.round(y)}`,
            anchor: {
              x,
              y
            },
            boxes: [{
              x0,
              y0: y - font * .6,
              x1: x0 + w,
              y1: y + font * .6
            }],
            paint: () => halo(ctx, text, x, y, font, gridColor, align)
          });
        };
      for (const lon of gridValues(b.w, b.e, gs)) {
        const p = toC(b.n, lon),
          q = toC(b.s, lon);
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
        ctx.lineTo(q.x, q.y);
        ctx.stroke();
        if (labels) gridLabel(geoLabel(lon), p.x, edge.y + 8 * scale + font / 2, 'center'); // au bord de la vue, pas du canvas
      }
      if (labels) grid.row = edge.y + 8 * scale + font * 1.1;
      for (const lat of gridValues(b.s, b.n, gs)) {
        const p = toC(lat, b.w),
          q = toC(lat, b.e);
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
        ctx.lineTo(q.x, q.y);
        ctx.stroke();
        if (labels) gridLabel(geoLabel(lat, true), edge.x + 4 * scale, p.y, 'left');
        if (labels) grid.col = Math.max(grid.col, edge.x + 4 * scale + geoLabel(lat, true).length * font * .6);
      }
      ctx.restore();
    }
    if (!on(profile, 'mora') || !cells?.length) return grid;
    const font = +el(profile, 'moraFont') * PT * scale,
      color = el(profile, 'moraColor'),
      alpha = (+el(profile, 'moraOpacity') || 90) / 100,
      c = {
        lat: (b.n + b.s) / 2,
        lon: (b.e + b.w) / 2
      },
      px = toC(c.lat, c.lon + 1).x - toC(c.lat, c.lon).x,
      minPx = (+el(profile, 'moraSpacing') || 70) * scale;
    // cases regroupées (2, 4… degrés) quand un degré fait moins de minPx : la plus haute MORA du groupe
    let f = 1;
    while (f < 16 && px * f < minPx) f *= 2;
    if (gs >= 1) f = Math.max(f, Math.round(gs));
    const g = new Map();
    for (const m of cells) {
      const la = Math.floor(m.lat / f) * f,
        lo = Math.floor(m.lon / f) * f,
        k = `${la}|${lo}`,
        ft = moraFt(m),
        cur = g.get(k);
      if (!cur || ft > cur.ft) g.set(k, {
        lat: la + f / 2,
        lon: lo + f / 2,
        ft,
        text: f === 1 ? m.mora : moraLabel(ft)
      });
    }
    const hw = font * .9,
      hh = font * .6,
      d = font * 1.4;
    for (const m of g.values()) {
      const q = toC(m.lat, m.lon);
      if (!(q.x > -50 && q.y > -50 && q.x < W + 50 && q.y < H + 50)) continue;
      // la MORA de la case : au centre, sinon autour ; sans place, au centre quand même (réservée)
      A().ask(pl, {
        layer: 'gridMora',
        rank: 'mora',
        key: `mora:${m.lat},${m.lon}`,
        anchor: q,
        // sans place libre la MORA se tait à ce zoom : elle ne recouvre jamais un texte (SOG-0515 ; elle était réservée et peinte au centre quand même)
        boxes: (pl ? [
          [0, 0],
          [0, -d],
          [0, d],
          [-d * 1.3, 0],
          [d * 1.3, 0],
          [-d, -d],
          [d, -d],
          [-d, d],
          [d, d]
        ] : [
          [0, 0]
        ]).map(([dx, dy]) => ({
          x0: q.x + dx - hw,
          y0: q.y + dy - hh,
          x1: q.x + dx + hw,
          y1: q.y + dy + hh,
          x: q.x + dx,
          y: q.y + dy
        })),
        paint: r => halo(ctx, String(m.text), r.x, r.y, font, color, 'center', Math.max(alpha, .95))
      });
    }
    return grid;
  }
  /** Densité selon le zoom (px par degré) : loin (moins de 80) — grands terrains, voies et leurs noms ; moyen (moins de
   *  300) — tous les terrains et balises du profil, points des voies, niveaux minimaux ; près — tout, dont la distance
   *  et la route de chaque tronçon, les VRP et les obstacles du profil. */
  const tierOf = px => px < 80 ? 'far' : px < 300 ? 'mid' : 'near';

  // ---- seuils de zoom (lot 7b) : chaque élément dessiné entre [min, max] de zoom MapLibre (tuiles de 512 px), réglés
  // par mode (profile.elements.zoom, #maps?tune=1) ; sans seuil, toujours
  /** Zoom MapLibre d'une échelle en px par degré, et l'inverse. */
  const zoomOf = px => Math.log2(Math.max(1e-6, px) * 360 / 512),
    pxOfZoom = z => 512 * 2 ** z / 360;
  /** Zoom effectif, celui qu'on compare aux seuils : le zoom (déjà décalé par le curseur de complexité) corrigé par la
   *  taille montrée dans le cadre, la moyenne de sa hauteur et de sa largeur (px CSS). À la taille de référence
   *  (FRAME_REF_PX, un cadre de portable) aucune correction ; un cadre deux fois plus petit compte pour un niveau de
   *  moins (moins d'éléments), deux fois plus grand pour un niveau de plus. Une seule fonction, pour le dessin, les
   *  libellés, la couche des VRP et la densité. */
  const FRAME_REF_PX = 900,
    FRAME_K = 1;
  const effectiveZoom = (zoom, w, h, k = FRAME_K) => {
    const mean = ((+w || 0) + (+h || 0)) / 2;
    return mean > 0 ? zoom + Math.log2(mean / FRAME_REF_PX) * k : zoom;
  };
  /** Curseur de complexité : un cran décale le zoom effectif d'un niveau entier, de −DETAIL_MAX à +DETAIL_MAX crans (±4 : un
   *  téléphone dézoomé sur l'Europe, zoom effectif ≈ 3, tombe sous zéro au cran −4, où plus rien ne passe un seuil). Le
   *  curseur ne fait que cela : ce que montre chaque zoom vient des seuils de la page de réglage (#maps?tune=1). */
  const DETAIL_ZOOM = 1,
    DETAIL_MAX = 4;
  const detailZoom = d => Math.max(-DETAIL_MAX, Math.min(DETAIL_MAX, Math.round(+d) || 0)) * DETAIL_ZOOM;
  /** Clé de seuil de la famille d'un espace. */
  const zoneKey = t => {
    t = String(t || '').toUpperCase();
    if (/^(FIR|UIR|UTA|LTA|OCA|FRA)$/.test(t)) return 'asFir';
    if (/^(TMA|CTA|CTR|R|D|P)$/.test(t)) return `as${t[0]}${t.slice(1).toLowerCase()}`;
    if (/^(TSA|TRA|CBA)$/.test(t)) return 'asTsa';
    return 'asOther';
  };
  /** Vrai si l'élément key est dessiné au zoom z (profile.elements.zoom[key] = [min, max]). */
  const visibleAt = (profile, key, z) => {
    const r = profile?.elements?.zoom?.[key];
    return !Array.isArray(r) || (z >= +r[0] && z <= (r[1] == null ? 99 : +r[1]));
  };
  /** Classe de taille d'une ville : grandes (200 000 hab. et plus), moyennes (30 000), petites. */
  const cityKey = c => (+c.population || 0) >= 2e5 ? 'citiesBig' : (+c.population || 0) >= 3e4 ? 'citiesMid' : 'citiesSmall';
  /** Profil du dessin au zoom z : les éléments hors de leurs seuils sont coupés. */
  function atZoom(profile, z) {
    const v = k => visibleAt(profile, k, z);
    return {
      ...profile,
      elements: {
        ...(profile.elements || {}),
        airwaysLow: on(profile, 'airwaysLow') && v('awLow'),
        airwaysHigh: on(profile, 'airwaysHigh') && v('awHigh'),
        graticule: on(profile, 'graticule') && v('graticule'),
        zoneLabelsShow: on(profile, 'zoneLabelsShow') && v('zoneLabels'),
        aarTracks: on(profile, 'aarTracks') && v('aar'),
        natTracks: on(profile, 'natTracks') && v('nat'),
        fixes: el(profile, 'fixes') !== false && v('fixes'),
        awLabels: el(profile, 'awLabels') !== false && v('awLabels'),
        // les genres de terrains que le profil n'allume pas d'office (adStrip, adRestricted… à faux) reviennent de près, au seuil adMinor : la densité les retire de loin,
        // jamais à tous les zooms sans qu'une case le dise (l'ergonome, 23 déc. 2026) ; dessinés, ils se prennent au doigt comme les autres (adHits)
        ...(v('adMinor') ? {
          adPublic: true,
          adRestricted: true,
          adState: true,
          adHeli: true,
          adStrip: true
        } : {})
      }
    };
  }
  /** Données de la vue gardées par les seuils (familles d'espaces, balises, points de report, obstacles, MORA, villes) ;
   *  de loin (tier far), les grands terrains seulement ; jamais un terrain fermé (closed(a) vrai : la nature « ferme » d'AeroDB, l'ergonome, 23 déc. 2026). */
  function byZoom(data, profile, z, tier, closed = null) {
    const v = k => visibleAt(profile, k, z),
      big = a => (+a.hardLen || 0) >= 1800 || (a.controlled && (+a.hardLen || 0) >= 1200),
      // la même liste quand rien n'est fermé (le dessin léger compare les listes, light.js sameSrc)
      open = l => closed && l?.some(closed) ? l.filter(a => !closed(a)) : l;
    return {
      ...data,
      // SOG-0797 : le seuil de la famille (un espace contrôlé sans type, celui d'une CTA)
      airspaces: (data.airspaces || []).filter(a => v(zoneKey(window.MapsRender.familyType(a)))),
      aerodromes: open(tier === 'far' ? (data.aerodromes || []).filter(big) : data.aerodromes),
      navaids: v('navaids') ? data.navaids : [],
      vrp: v('vrp') ? data.vrp : [],
      obstacles: v('obstacles') ? data.obstacles : [],
      moraCells: v('mora') ? data.moraCells : [],
      cities: (data.cities || []).filter(c => v(cityKey(c)))
    };
  }
  /** Surcouche aéronautique complète, dans l'ordre du studio : espaces (formes), route (réservée en premier pour ses
   *  libellés), voies, aérodromes et balises, libellés d'espaces, canevas et MORA. data : { airspaces (déjà choisis),
   *  aerodromes, navaids, obstacles, airways, moraCells } ; bbox : emprise affichée { w, s, e, n }. */
  // ---------------------------------------------------------------- aides partagées avec les parties du rendu
  // render_airspace.js (espaces, voies, AAR, NAT) et render_route.js (libellés et tracé de la route), scripts classiques
  // chargés après celui-ci, y lisent ces aides ; leurs dessins sont dans leurs espaces de noms gelés, MapsRender.parts.airspace
  // et MapsRender.parts.route, que draw() appelle avec env = { theme, placer, pal } (§ 10.29 e).
  const K = {
    A,
    PT,
    deg3,
    el,
    gc,
    halo,
    inBox,
    on,
    rad,
    tokens,
    trackOf,
    withAlpha,
    wrapLon,
    cartouche,
    // la demande d'étiquette (refonte R-M2, SPEC § 3) : SiaAero.ask, un seul code pour toutes les couches
    ask: (pl, req) => A().ask(pl, req)
  };
  // gelé (§ 10.29 e) : les parties y lisent des aides, n'y rangent rien ; leurs dessins sont dans MapsRender.parts
  Object.freeze(K);

  /** Surcouche complète (drawFrame) ; le thème du dessin (T) est remis à null en sortie, même sur une erreur : rien ne reste
   *  d'un dessin à l'autre (§ 10.29 e). */
  /** La liste fermée des priorités de la passe unique (SPEC § 3, lot c de la refonte R-M2 ; arbitrage de l'utilisateur du 30/10 :
   *  les pistes avant les balises) : nom du terrain, numéros de piste au seuil, boîtes des balises, cartouches des procédures (dans
   *  l'ordre où l'écran les demande : surlignée, choisies, famille touchée, autres), points de la route (noms, niveaux, heures,
   *  marques NM, TOC / TOD ; sur une carte de mission, ses points) et cartouches des voies que suit le chemin, puis le reste : voies
   *  hors du chemin et leurs routes vraies, AAR et NAT, fixes, points de report, obstacles, espaces, MORA, canevas, villes, mission.
   *  Les symboles se réservent à leur rang (pl.add) : ceux des terrains avant tout, ceux des balises après les numéros de piste (un
   *  numéro au seuil passe avant le symbole d'un DME posé au seuil). */
  const RANK = new Map([
    // the symbols first (an aerodrome, a reporting point: a label moves off them — K2864)
    ['adSymbol', 'vrpSymbol'],
    // the name of an aerodrome of the route (its ends, the pinned, the consulted: `end`; the choose mode's code): a point of the route, before the runway numbers
    ['aerodrome'],
    ['runway'],
    ['navSymbol'],
    ['procedure'],
    ['ground'],
    // the ergonomist, 23 Dec 2026 (K2864, the dense bench): the route and its points, then the reporting points, then the beacons, then the aerodromes' codes,
    // then those of the minor fields (heliports, ULM platforms, restricted: lib/aero_symbols.js adMinor); a code without a place is not written at this zoom
    ['route', 'missionPoint'],
    ['vrp'],
    ['navaid'],
    ['adCode'],
    ['adMinor'],
    // « VFR, à vérifier » of an aerodrome that is not of the route (vfr.js vfrTags): AFTER its code — the code is how a field is followed, the label takes another
    // free place around it (the ergonomist, 31 Dec 2026: « le code passe AVANT l'étiquette, l'étiquette cède »)
    ['adTag'],
    [
      'procTag'
    ], // SOG-0760 : les noms des procédures du vol et de leurs points, APRÈS les points de la route, TOC / TOD et les terrains : ils les laissent lisibles
    [
      'siteName'
    ], // SOG-1026 : les noms des plans d'eau et des pélicandromes (fire.js siteNames) : la route et ses noms gagnent toujours
    ['airway', 'track'],
    ['fix'],
    ['obstacle'],
    ['zone'],
    ['mora'],
    ['grid'],
    ['town'],
    ['mission']
  ].flatMap((g, i) => g.map(k => [k, i])));

  function draw(ctx, opts = {}) {
    try {
      return drawFrame(ctx, opts);
    } finally {
      T = null;
      MV = null;
    }
  }

  /** Is a DME paired with an ILS? Marked so by the AIXM reader (`ils`), or carrying the ident of an ILS with a DME (`dme`) within
   *  PAIR_DEG of it — the same aerodrome (the AeroDB base does not mark the pairing). → (dme) => boolean. */
  const PAIR_DEG = .08;

  function ilsDmeOf(navaids) {
    const ils = (navaids || []).filter(n => n?.kind === 'ILS' && n.dme && n.id);
    return n => !!n.ils || ils.some(i => i.id === n.id && Math.abs(i.lat - n.lat) < PAIR_DEG && Math.abs(i.lon - n.lon) < PAIR_DEG * 1.5);
  }

  function drawFrame(ctx, {
    toC,
    W,
    H,
    scale = 1,
    bbox,
    profile,
    data = {},
    route = [],
    mission = null,
    aside =
    null, // la mission d'un vol, en surimpression de la vue vol : { points, zones, flat } (SOG-0193 L1) ; ne change rien d'autre au dessin
    frame = null, // la taille que le zoom effectif compare (SOG-0169) : celle du module, pas de la carte (que la feuille fait varier)
    gc = null, // la route orthodromique : ses points en coordonnées de la vue (SOG-0145)
    theme = null,
    level = null,
    detail = 0,
    hideVrp = null, // identifiants de VRP que l'écran dessine lui-même (terrain survolé ou épinglé) : pas deux fois
    lines = null, // suites de points que la route trace (null : toute la route), voir drawRoute
    directs = null, // les directs du vol (SOG-0326) : [{ lost, from, to }], voir drawDirects
    strokes =
    null, // the other lines the screen draws (the alternate, the VFR lines): [{ a, b }] in the canvas's pixels, kept off by a minor code (offLines)
    cov = null, // couche « Procédures » : cov(icao) → niveau de couverture ('green' | 'orange' | 'red') ou rien, voir coverPins
    runwayZoom =
    11, // zoom à partir duquel les symboles de terrains ont leur pleine taille (le seuil des pistes de la compagnie, S.runwayZoom)
    coverZoom = null, // zoom à partir duquel les terrains non publics prennent leur couverture (COVER_ZOOM du socle, map_base.js)
    reserve = null, // reserve(placeur) : l'écran demande la place de ses libellés (procédures choisies), à leur rang dans la passe
    // keepOut(placeur) : l'écran réserve, avant TOUTE étiquette, les places que ses boutons couvrent (pl.add(r, 'keepOut') : un rang hors de la liste, la tête) — une
    // étiquette n'est jamais posée sous un bouton flottant (l'ergonome, 20 déc. 2026, K2116), une étiquette forcée non plus (le relais, 23 déc. 2026, K2699)
    keepOut = null,
    // chemin volé (route et procédures, points nommés dans l'ordre) : ses tronçons portent les cartouches des voies qu'ils
    // suivent par-dessus leur trait ; sans lui, la route
    legs = null,
    // overRoute(ctx) : l'écran peint ses tracés au niveau de la route (procédures choisies), avant ces cartouches
    overRoute = null,
    // split: a chart laid on the Map (draw.js, laid_split.js) — { to(mode), tee(fn), all(fn) }: each layer painted on the canvas of its class, the base's
    // under the chart, the pilot's over it; null: the one canvas, as before
    split = null,
    // top(ctx) : ce que l'écran peint en dernier, par-dessus tout (les noms et contraintes des procédures : jamais couverts)
    top = null,
    // adName(rec) : le libellé d'un terrain de près, son code et son nom (« LFPO Paris-Orly », adTitle de frame/lib/adnames.js, la règle
    // de nom du § 10.27 ; le seuil runwayZoom de la compagnie, V3 § 10.30) ; null : le code seul
    adName = null,
    // runways(ctx, pl) : l'écran peint les vecteurs et numéros des pistes juste après les terrains, dans la même passe de collision ;
    // runwayLabels(ctx, pl) : il demande la place de leurs numéros (rang runway : après les noms des terrains, avant les balises)
    runways = null,
    runwayLabels = null,
    // adTags(ctx, pl) : les étiquettes que l'écran pose près d'un terrain (« VFR, à vérifier », vfr.js), demandées à la même passe juste après les
    // pistes : elles prennent une place libre autour du terrain, jamais sur son nom (le relais, 14 déc. 2026)
    adTags = null,
    // D (the ergonomist, 20 Dec 2026, the painting order of the VFR view): under(ctx) — the screen's lines painted right after the airspaces and the airways,
    // under the aerodromes, the runways, the beacons and the route (the VFR tracks, vfr.js drawVfr 'strokes'); signs(ctx) — what the screen paints over the
    // route, before every text (their heads, the hand arrows, the reporting points: drawVfr 'signs')
    under = null,
    signs = null,
    // dim (0 à 1) : la part dont les couches de la Carte, de la route comprise, sont éteintes avant ce que l'écran peint au niveau de
    // la route (mode « choisir sur la carte », V3 § 10.23) ; 0 : aucune
    // natFlight : { dir (1 vers l'est, -1 vers l'ouest, 0), at(points) → ms } ou null (sans vol, une carte de mission) ; les routes NAT que ce vol ne peut pas prendre sont en retrait (SOG-0391 c)
    natFlight = null,
    routeMark =
    '', // SOG-0954 : la marque écrite à côté de la route (« sans contrôle RAD »), '' sans elle (render_route.js routeLabels)
    // closedWord(code) → le mot d'un terrain fermé (« fermé », nature.js de l'écran), '' sinon : écrit après le code d'un point de la route,
    // il cède à la place (render_route.js routeLabels) ; null : aucun mot
    closedWord = null,
    dim = 0,
    // routeFade (0 à 1) : la part dont la route du vol et ses noms s'estompent, pendant que Carburant écrit une route dans son champ (SOG-1029,
    // l'ergonome : la trace d'avant s'efface derrière la route du champ) ; 0 : entière
    routeFade = 0,
    // plan : [{ name, q, w, along(d) }] — TOC et TOD de la coupe à leur place sur la carte ; along(d) : le point de la trace à d px
    // (signé) de q, null hors de la trace ; leur nom est une demande de la passe (rang route), l'écran peint losange et nom
    plan = null,
    // onRoute : les codes des terrains de la route et du dégagement (SPEC § 3, un terrain écrit une fois) ; null : ceux de route
    onRoute = null,
    // kept : les terrains GARDÉS, [{ icao | id, lat, lon, name, type… }] — le départ, l'arrivée, le dégagement, l'épinglé, le consulté : dessinés et prenables
    // quels que soient leur genre et les calques (l'ergonome, 16 déc. 2026)
    kept = null,
    // closed(a) : vrai pour un terrain fermé (la nature « ferme » lue par AeroDB, natureOf) — ni symbole, ni code, ni nom, à aucun zoom ; un terrain gardé reste
    // dessiné (le point du pilote n'est jamais caché) ; null : aucun
    closed = null,
    // hosp : les codes (en capitales) des hélistations d'hôpital (fire.js hospCodes) : leur signe à elles, la croix (SOG-1026) ; null : aucun
    hosp = null,
    // water(a) : vrai pour un plan d'eau (nature.js isWater : la nature « hydro » d'AeroDB, ou une piste sur l'eau) — marqué `water`, l'ancre ; null : `water` seul
    water = null,
    // view : { W, H } la taille de la vue quand le canevas déborde (10 % de chaque côté) : le zoom effectif est celui de
    // la vue ; null : W × H (SPEC § 5)
    view = null,
    // SOG-0928 : magVarAt(lat, lon) → la déclinaison du cadre ou null (magVarCache de l'écran) : la rose d'une balise VOR en est tournée
    magVarAt = null
  }) {
    if (!A()) throw new Error('maps: SiaAero missing');
    MV = typeof magVarAt === 'function' ? magVarAt : null;
    // le thème ne vit que le temps du dessin (§ 10.29 e) : posé ici, remis à null en sortie (draw) ; les parties le reçoivent
    // dans env, gelé, avec le placeur et la palette
    T = theme || tokens();
    const pal = palette(T.dark),
      PA = window.MapsRender.parts.airspace,
      PR = window.MapsRender.parts.route,
      c = {
        lat: (bbox.n + bbox.s) / 2,
        lon: (bbox.e + bbox.w) / 2
      },
      // zoom de la vue, décalé d'un niveau par cran du curseur de complexité (detail, de −4 à +4 : plus de détails à
      // droite ; detailZoom), puis corrigé par la taille du cadre (effectiveZoom) ; carte de mission : tout ce que son
      // profil montre (ni curseur ni taille) ; vol : les seuils de zoom de chaque élément se comparent à ce zoom effectif
      zs = zoomOf(toC(c.lat, c.lon + 1).x - toC(c.lat, c.lon).x) + detailZoom(detail),
      zv = effectiveZoom(zs, frame?.W ?? view?.W ?? W, frame?.H ?? view?.H ?? H),
      tier = tierOf(pxOfZoom(zv));
    profile = migrated(profile); // l'ancien airwayLabels lu comme awLabels (§ 10.29 g)
    profile = atZoom(profile, zv);
    const shown = byZoom(data, profile, zv, tier, closed);
    // une seule passe de collision (SiaAero.pass, SPEC § 3) : les couches sont jouées deux fois, un tour muet qui recense les
    // étiquettes, puis le dessin, chaque étiquette à la place que la liste fermée des priorités (RANK) lui a donnée
    // le canvas déborde de la vue (view) : les traits et les symboles y sont dessinés (pas de « mur » au déplacement), les étiquettes
    // non — une demande n'a que les places qui touchent la vue (elles glissent de toute façon, et le dessin d'après le geste les
    // repose) ; la passe d'étiquettes est la part chère du dessin (SPEC § 5)
    const vx = view ? (W - view.W) / 2 : 0,
      vy = view ? (H - view.H) / 2 : 0,
      seen = r => r.x1 > vx && r.x0 < W - vx && r.y1 > vy && r.y0 < H - vy,
      inView = pl => !(vx > 0 || vy > 0) ? pl : {
        // une demande dont toutes les places touchent la vue passe telle quelle (pas de copie : la passe est la part chère)
        ask: req => (req.boxes || []).every(r => r && seen(r)) && (req.around || []).every(r => !r || seen(r)) ? pl.ask(req) : pl.ask({
          ...req,
          boxes: (req.boxes || []).filter(r => r && seen(r)),
          around: (req.around || []).filter(r => r && seen(r))
        }),
        add: (r, rank) => pl.add(r, rank),
        band: b => pl.band?.(b), // the runway bands, to the pass (paint_aids.js reserveBands)
        free: r => pl.free(r),
        take: r => pl.take(r)
      };
    // le trait de la route (le chemin volé, procédures comprises) n'est pas couvert par une étiquette qui a une autre place : une
    // demande dont la première place est traversée essaie d'abord ses places libres du trait (ses places de repli « around »
    // comprises), puis les autres dans leur ordre ; sans place libre du trait, rien ne change (SPEC § 3, retour du 1/11)
    const rp = (legs || route || []).filter(p => Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon)).map(p => toC(+p.lat, +p.lon)),
      crossed = r => {
        for (let i = 1; i < rp.length; i++)
          if (cuts(rp[i - 1], rp[i], r)) return true;
        return false;
      },
      offRoute = pl => rp.length < 2 ? pl : {
        ask: req => {
          // a place along an ILS axis that the route crosses is NOT a place (the ergonomist, 21 Dec 2026: « ILS 14L (D) TG 108. » under the SID of LFBO) — the
          // path of the flight holds its procedures (SID, STAR, approach), so their traces count as the route
          const bx = (req.boxes || []).filter(r => !(r?.beyond && crossed(r)));
          if (bx.length < (req.boxes || []).length) req = {
            ...req,
            boxes: bx
          };
          if (!bx[0] || !crossed(bx[0])) return pl.ask(req);
          // the places along an ILS axis (aero_symbols.js ilsBeyond) come after the corners kept for the route: they are its last resort
          const all = [...bx.filter(r => !r?.beyond), ...(req.around || []), ...bx.filter(r => r?.beyond)].filter(Boolean),
            cut = all.map(crossed);
          return pl.ask({
            ...req,
            boxes: [...all.filter((r, i) => !cut[i]), ...all.filter((r, i) => cut[i])]
          });
        },
        add: (r, rank) => pl.add(r, rank),
        band: b => pl.band?.(b), // the runway bands, to the pass (paint_aids.js reserveBands)
        free: r => pl.free(r),
        take: r => pl.take(r)
      };
    /** With a chart laid on the Map (split), the layers of the pilot (the flight, its procedures, the mission: over the chart) and those of the base painted
     *  after the route (on both canvases, clipped by the frame of the chart); every other layer is the base's (under the chart). */
    const PILOT = new Set(['gc', 'directsLost', 'route', 'directsDct', 'screenTraces', 'airwayOver', 'screenTop', 'missionZones',
        'missionPoints', 'missionTexts'
      ]),
      LATE_BASE = new Set(['signs', 'texts']);
    // K2937 (the ergonomist, 23 Dec 2026: « XXUL » struck through by the alternate's dashed line): a request marked `offLines` (the code of a minor aerodrome)
    // tries first its places that no line drawn crosses — the route, the great circle, the directs, the screen's lines (strokes) — then the others in their order;
    // none free of lines, it is asked as it is: a line never silences a code
    const seg = (q, out) => {
        for (let i = 1; i < q.length; i++)
          if (q[i - 1] && q[i]) out.push({
            a: q[i - 1],
            b: q[i]
          });
        return out;
      },
      ll = q => q && Number.isFinite(+q.lat) && Number.isFinite(+q.lon) ? toC(+q.lat, +q.lon) : null,
      segs = [...seg(rp, []), ...seg(gc || [], []), ...(directs || []).flatMap(t => [...seg((t.lost || []).map(ll), []), ...seg([ll(t
          .from), ll(t.to)], [])]),
        ...(strokes || [])
      ].filter(s => s.a && s.b),
      lined = r => segs.some(s => cuts(s.a, s.b, r)),
      offLines = pl => !segs.length ? pl : {
        ask: req => {
          if (!req.offLines) return pl.ask(req);
          const all = [...(req.boxes || []), ...(req.around || []), ...(req.sides || [])].filter(Boolean),
            cut = all.map(lined);
          return cut.every(Boolean) ? pl.ask(req) : pl.ask({
            ...req,
            boxes: [...all.filter((r, i) => !cut[i]), ...all.filter((r, i) => cut[i])]
          });
        },
        add: (r, rank) => pl.add(r, rank),
        band: b => pl.band?.(b),
        free: r => pl.free(r),
        take: r => pl.take(r)
      };
    return A().pass(ctx, (c, pl, first) => {
      if (first && keepOut) keepOut(pl); // au tour muet : les réservations sont recensées là, placées avant tout
      return layered(c, offLines(offRoute(inView(pl))), first);
    }, r => RANK.get(r));

    /** Les couches de la carte dans l'ordre de dessin de la SPEC § 3 (§ 10.29 d), sur le placeur pl de la passe : chacune { id,
     *  reserve(), paint(ctx), bare } ; les demandes des reserve() d'abord, puis les dessins (l'ordre d'appel ne décide plus des
     *  places). Au tour muet (first), les couches bare (aucune étiquette, que des traits) ne sont pas jouées. */
    function layered(ctx, pl, first) {
      // D (the ergonomist, 20 Dec 2026: « un texte n'est jamais barré par un trait » — the name of LFBO cut by the route, « XN 350 » under a track): the texts
      // of the layers drawn before the route keep the place the pass gave them, but are painted after the route and the screen's signs (the layer 'texts'),
      // each on its pale background. Only the requests whose paint is a whole text on its own (a halo, a box) are held: the towns gather theirs for drawCities
      const late = [],
        held = new Set(['points', 'vrp', 'zoneLabels', 'airways', 'airwayNames', 'aar', 'nat', 'gridMora']);
      let holding = !first;
      const own = pl,
        // the texts of the mission (names of zones and points) wait for every stroke, its route included: the layer 'missionTexts', last
        missionLate = [],
        hold = (req, list) => own.ask({
          ...req,
          paint: r => list.push(() => req.paint(r))
        });
      pl = {
        ask: req => req.paint && (req.layer === 'missionZones' || req.layer === 'missionPoints') ? hold(req, missionLate) : holding &&
          req.paint && held.has(req.layer) ? hold(req, late) : own.ask(req),
        add: (r, rank) => own.add(r, rank),
        band: b => own.band?.(b),
        free: r => own.free(r),
        take: r => own.take(r)
      };
      const env = Object.freeze({
        theme: T,
        placer: pl,
        pal,
        zoom: zv,
        view: Object.freeze({
          W,
          H
        }), // la vue (px) : un texte de rang (1) de la route y reste entièrement (SOG-0725)
        // a route point that is a point of the mission shown (departure, turning point, target, arrival): its name is the mission's, written
        // once (« XXAA · départ », « … · cible »); the route keeps only its level and its time on station (the ergonomist, 31 Dec 2026)
        missionNamed: p => on(profile, 'turningPoints') && !!(mission || aside)?.points?.some(t => samePos(t, p)),
        crossesRoute: crossed, // vrai si le trait de la route coupe ce rectangle (les cartouches des voies non suivies ne restent pas dessous, SOG-0515)
        natFlight, // le vol vu des routes NAT (flight_time.js natFlightOf) : { dir, at } ou null
        routeMark,
        closedWord
      });
      let labels = [],
        towns = [],
        ends = new Map(),
        pts = {},
        vrpHits = [],
        zoneLabels = [],
        grid = null,
        planned = [];
      const layers = [{
        id: 'screenLabels', // les libellés de l'écran (procédure surlignée, puis choisies ; en choix, le code du terrain)
        reserve: () => reserve && reserve(pl)
      }, {
        id: 'routeLabels',
        reserve: () => {
          // SOG-0723 : les losanges de TOC / TOD (et des transitions) sont réservés AVANT les noms des points : ils sont peints par-dessus (draw.js, drawPlanOnMap) et couvraient l'étiquette du point voisin
          for (const m of plan || []) {
            const k = (m.step ? 4.5 : 7) +
              .5; // le losange lui-même (le symbole) : les coins de « TOC » / « TOD » (à 8 px) restent libres
            pl.add({
              x0: m.q.x - k,
              y0: m.q.y - k,
              x1: m.q.x + k,
              y1: m.q.y + k
            });
          }
          labels = PR.routeLabels(route, toC, scale, pl, level, env);
          planned = PR.planLabels(plan, pl);
        }
      }, {
        id: 'zoneShapes',
        bare: true,
        paint: c => PA.drawZones(c, shown.airspaces || [], toC, W, H, scale, pl, profile, 'shapes')
      }, {
        id: 'airways',
        paint: c => ends = PA.drawAirways(c, shown.airways, toC, scale, bbox, pl, profile, mission ? 'near' : tier, PR.routeLegs(
          legs ||
          route), env)
      }, {
        id: 'under', // D: the screen's lines under the aerodromes, the runways, the beacons and the route (the VFR tracks)
        bare: true,
        paint: c => under && under(c)
      }, {
        id: 'points',
        paint: c => {
          // les numéros de piste (« a minima le numéro de piste au seuil », rang runway) : une balise qui tomberait dessus cède ou glisse
          runwayLabels && runwayLabels(c, pl);
          // points des voies dessinées (sauf de loin) : les balises avec leur symbole (ajoutées aux balises montrées), les
          // autres en triangle
          const fixes = [],
            endNavs = [],
            // les terrains de la route (ses bouts, une étape, le dégagement : onRoute) : leur nom est la seule boîte du point
            routeAds = new Set((onRoute || route.map(p => p?.id)).map(id => String(id || '').toUpperCase()).filter(id => AD_CODE
              .test(id)));
          if (ends.size && el(profile, 'fixes') !== false) {
            const byId = new Map((data.navaids || []).map(n => [n.id, n]));
            for (const e of ends.values()) {
              const n = byId.get(e.id);
              if (n && Math.abs(n.lat - e.lat) < .05 && Math.abs(n.lon - e.lon) < .05) endNavs.push(n);
              else fixes.push(e);
            }
          }
          // balises montrées : celles du profil (et de la densité), plus celles qui sont des bouts de voies
          const navAll = on(profile, 'navaids'),
            // nom long d'une balise : trop petit (7 px) hors de la vue rapprochée, l'identifiant et la fréquence suffisent
            navShown = [...new Set([...(navAll ? shown.navaids || [] : []), ...endNavs])].map(n => mission || tier === 'near' ? n :
            {
              ...n,
              name: ''
            }).map(n => n.xp ?
            { // une balise lue dans X-Plane : le même symbole, dans l'encre atténuée du design (l'ergonome, 29 déc. 2026)
              ...n,
              ink: T.muted
            } : n);
          pts = drawPoints(c, {
            ...shown,
            // un terrain de la route : son nom est la seule boîte de ce point (rang 1, toujours écrit, SPEC § 3)
            // une hélistation d'hôpital : marquée `hosp`, son signe (SOG-1026)
            aerodromes: adName || routeAds.size || hosp?.size || water ? (shown.aerodromes || []).map(a => {
              const k = adCode(a),
                end = !!k && routeAds.has(k),
                h = !!k && !!hosp?.has(String(k).toUpperCase()),
                w = !a.water && !!water?.(a); // SOG-1049 : une hydrosurface sans piste décrite
              return w || k && (adName || end || h) ? {
                ...a,
                ...(w ? {
                  water: true
                } : {}),
                ...(adName ? {
                  label: adName(a) || k
                } : {}),
                ...(end ? {
                  end: true
                } : {}),
                ...(h ? {
                  hosp: true
                } : {})
              } : a;
            }) : shown.aerodromes,
            navaids: navShown
          }, toC, W, H, scale, bbox, pl, navShown.length && !navAll ? {
            ...profile,
            elements: {
              ...profile.elements,
              navaids: true
            }
          } : profile, cov, coverZoom, mission ? null : {
            runwayZoom,
            kept
          });
          drawFixes(c, fixes, toC, W, H, scale, pl);
          // les pistes des terrains (vecteurs de seuil et numéros), juste après eux : leurs numéros prennent leur place avant les
          // balises, les points de report et le reste
          runways && runways(c, pl);
          adTags && adTags(c, pl);
        }
      }, {
        // axes de ravitaillement et tracks NAT (mode CAM, cartes de mission qui les demandent)
        id: 'aar',
        paint: c => on(profile, 'aarTracks') && PA.drawAar(c, data.aar, toC, scale, bbox, pl, env)
      }, {
        id: 'nat',
        paint: c => on(profile, 'natTracks') && PA.drawNat(c, data.nat, toC, scale, bbox, pl, env)
      }, {
        id: 'airwayNames', // étiquettes des voies posées après leurs points
        paint: () => {
          for (const f of ends.later || []) f();
        }
      }, {
        id: 'vrp',
        paint: c => vrpHits = drawVrp(c, hideVrp?.size ? {
          ...shown,
          vrp: (shown.vrp || []).filter(v => !hideVrp.has(v.id))
        } : shown, toC, W, H, scale, bbox, pl, profile)
      }, {
        id: 'zoneLabels',
        paint: c => zoneLabels = PA.drawZones(c, shown.airspaces || [], toC, W, H, scale, pl, profile, 'labels')
      }, {
        id: 'gridMora',
        paint: c => grid = drawGridMora(c, shown.moraCells, toC, bbox, W, H, scale, pl, profile, view ? {
          x: (W - view.W) / 2,
          y: (H - view.H) / 2
        } : undefined)
      }, {
        id: 'missionZones',
        paint: c => drawMissionZones(c, (mission || aside)?.zones, toC, scale, pl, profile, !!(mission || aside)?.flat)
      }, {
        id: 'missionPoints',
        reserve: () => askPointNames(ctx, pl, (mission || aside)?.points, toC, scale, profile, p => (route || []).some(r => samePos(r,
          p))),
        bare: true, // le dessin seul : leurs noms sont demandés par reserve
        paint: c => drawMissionPoints(c, (mission || aside)?.points, toC, W, H, scale, profile)
      }, {
        id: 'cities', // les villes après les terrains, balises et points de report : leur place n'est plus réservée d'avance
        paint: c => {
          towns = cityList(shown.cities, profile, toC, bbox, scale, pl);
          if (!first) drawCities(c, towns, profile, scale, W, H);
        }
      }, {
        id: 'gc', // la route orthodromique, sous la route (SOG-0145)
        bare: true,
        paint: c => PR.drawGreatCircle(c, gc, scale, env)
      }, {
        id: 'directsLost', // le trajet initial abandonné après un direct, un trait fin sous la route (SOG-0326)
        bare: true,
        paint: c => PR.drawDirects(c, directs, toC, scale, env, 'lost')
      }, {
        id: 'route',
        bare: true,
        paint: c => {
          c.save();
          if (routeFade > 0) c.globalAlpha = 1 - Math.min(1, routeFade);
          PR.drawRoute(c, route, toC, scale, labels, {
            lines
          }, env);
          c.restore();
        }
      }, {
        id: 'directsDct', // le direct lui-même, plein, d'une teinte à lui, avec « DCT » (SOG-0326)
        bare: true,
        paint: c => PR.drawDirects(c, directs, toC, scale, env, 'dct')
      }, {
        id: 'signs', // D: what the screen paints over the route, before the texts (the heads of the VFR tracks, the hand arrows, the reporting points)
        bare: true,
        paint: c => signs && signs(c)
      }, {
        id: 'texts', // D: the texts held from the layers under the route, at their places, over every line
        paint: () => {
          holding = false;
          for (const f of late.splice(0)) f();
        }
      }, {
        // couches de la Carte éteintes : la part dim de ce qui est déjà peint s'efface (destination-out), le fond MapLibre l'est par la
        // classe de la boîte ; ce que l'écran peint ensuite est entier
        id: 'dim',
        bare: true,
        paint: c => {
          if (!(dim > 0)) return;
          c.save();
          c.globalCompositeOperation = 'destination-out';
          c.globalAlpha = Math.min(1, dim);
          c.fillStyle = '#000';
          c.fillRect(0, 0, W, H);
          c.restore();
        }
      }, {
        id: 'screenTraces', // l'écran peint ses tracés au niveau de la route (procédures choisies)
        paint: c => overRoute && overRoute(c, pl) // le placeur : les numéros de piste de l'écran cèdent aux balises déjà posées
      }, {
        // cartouches des voies que suit le chemin (route et procédures) : par-dessus son trait (le mode Édition de l'écran
        // dessine ensuite ses poignées)
        id: 'airwayOver',
        bare: true,
        paint: () => {
          for (const f of ends.over || []) f();
        }
      }, {
        id: 'screenTop', // ce que l'écran peint en dernier (noms et contraintes des procédures)
        bare: true,
        paint: c => top && top(c)
      }, {
        id: 'missionTexts', // the names of the mission's zones and points, at the places the pass gave them, over every stroke
        paint: () => {
          for (const f of missionLate.splice(0)) f();
        }
      }];
      // couches estompées (mode « choisir sur la carte », V3 § 10.30) : les cartouches des voies passent sous le voile avec le reste de
      // la Carte ; ce que l'écran dessine (traces, vecteurs, cartouches des procédures) reste au-dessus de toutes les étiquettes
      if (dim > 0) layers.splice(layers.findIndex(l => l.id === 'dim'), 0, ...layers.splice(layers.findIndex(l => l.id === 'airwayOver'),
        1));
      // D, all texts painted last (the ergonomist, 21 Dec 2026: « LFBO » and « ILS 14L (D) TG 108.9 » cut by the SID painted over them): the held texts come
      // after the screen's traces (the procedures of the flight, at the level of the route) — except under the veil of « choisir sur la carte », where
      // what the screen draws stays above every label of the Map
      else layers.splice(layers.findIndex(l => l.id === 'screenTraces') + 1, 0, ...layers.splice(layers.findIndex(l => l.id === 'texts'),
        1));
      for (const l of layers) l.reserve?.();
      for (const l of layers) {
        if (first && l.bare) continue;
        // a chart laid (the ergonomist, 21 Dec 2026): what a chart draws itself or replaces under it, what it cannot say (the flight, the mission) over it; the
        // signs and texts of the base painted after the route on both canvases, the base's inside the chart, the pilot's outside — outside the frame of the
        // chart the order is the one of before; the veil of the choice dims both. The muted turn paints nothing: no switch there
        if (first || !split || !l.paint) l.paint?.(ctx);
        else if (LATE_BASE.has(l.id)) split.tee(() => l.paint(ctx));
        else if (l.id === 'dim') split.all(() => l.paint(ctx));
        else {
          split.to(PILOT.has(l.id) ? 'over' : 'base');
          l.paint(ctx);
        }
      }
      if (!first && split) split.to('over'); // what the screen paints after the pass is the pilot's (draw.js)
      // cadres posés, pour les infobulles et les libellés ajoutés par l'écran (TOC, TOD) : cartouches des voies, libellés
      // d'espaces, libellés de la route
      return {
        // zoom effectif comparé aux seuils et ce que la vue en garde (mesures, page d'essai : window.__maps.mod)
        zoom: {
          shifted: zs,
          effective: zv,
          tier,
          kept: {
            airspaces: shown.airspaces?.length || 0,
            // par famille de seuil (asTma, asCtr, asP, asR, asD, …) : ce que les curseurs gardent, pour les mesures
            byKey: (shown.airspaces || []).reduce((n, a) => {
              const k = zoneKey(window.MapsRender.familyType(a));
              n[k] = (n[k] || 0) + 1;
              return n;
            }, {}),
            aerodromes: shown.aerodromes?.length || 0,
            navaids: shown.navaids?.length || 0,
            vrp: shown.vrp?.length || 0,
            obstacles: shown.obstacles?.length || 0,
            moraCells: shown.moraCells?.length || 0,
            cities: shown.cities?.length || 0
          }
        },
        airways: ends.hits || [],
        // les listes montrées (espaces, voies, terrains) : le dessin léger d'un geste les reprend en traits seuls (light.js)
        // le dessin léger reprend ce que ce dessin a dessiné : les terrains et les balises gardés (la règle du zoom et l'éclaircissement
        // des symboles), jamais la liste d'avant (sixième lecture, manque 7)
        light: mission ? null : {
          airspaces: shown.airspaces || [],
          // les voies que ce dessin a réellement tracées : les mêmes seuils pendant, après et hors geste (SOG-0173 : en zoom arrière le dessin léger
          // d'un déplacement faisait apparaître toutes les voies basses chargées, que le repos ne trace pas)
          // SOG-0814 : la bande d'un tronçon par la règle unique (awBands) ; un tronçon à cheval sur le FL195 suit l'une ou l'autre couche
          airways: (shown.airways || []).filter(g => (b => b.low && on(profile, 'airwaysLow') || b.high && on(profile, 'airwaysHigh'))(
            awBands(g))),
          aerodromes: pts.drawn || [],
          navaids: (pts.navs || []).map(h => h.n)
        },
        // terrains dessinés dans le cadre, à leur place à l'écran (survol et toucher d'un terrain : points de report VFR)
        // balises dessinées et celles qui leur sont rattachées faute de place (même endroit) : infobulle
        navaids: pts.navs,
        vrps: vrpHits || [],
        xpPoints: vrpHits?.xp || [],
        aerodromes: (pts.ads || []).map(a => ({
          a,
          ...toC(+a.lat, +a.lon)
        })).filter(h => h.x > -10 && h.y > -10 && h.x < W + 10 && h.y < H + 10),
        zoneLabels,
        grid, // la place des libellés du canevas (px du canvas) : { row, le bas de la rangée du haut ; col, la droite de la colonne de gauche } ou null
        routeLabelDraws: labels, // ce qui s'écrit sur la route (texte, place, taille) : l'écran les redessine par-dessus les barbules
        routeLabels: labels.map(l => ({
          x0: l.align === 'center' ? l.x - l.text.length * l.size * .3 : l.x,
          x1: l.align === 'center' ? l.x + l.text.length * l.size * .3 : l.x + l.text.length * l.size * .6,
          y0: l.y - l.size * .6,
          y1: l.y + l.size * .6
        })),
        // TOC et TOD : la place de leur nom sur la carte (null : sans place, il se tait ; le losange reste), l'écran les peint
        plan: planned
      };
    }
  }

  window.MapsRender = {
    cartouche,
    vrpRotary,
    vrpColor,
    routeProfile,
    bboxOf,
    nearLon,
    wrapLon,
    distances,
    rhumbAt,
    rhumbNm,
    mercator,
    drawBackground,
    draw,
    zoomOf,
    pxOfZoom,
    effectiveZoom,
    detailZoom,
    DETAIL_MAX,
    FRAME_REF_PX,
    vrpCode,
    vrpNorm,
    dedupeVrp,
    /** Le code d'une fiche de terrain : son indicateur OACI, sinon son code de liste (une hélistation du SIA), en capitales ; '' sans code de terrain. */
    geoLabel, // « 49°12′N 000°21′W » : la position d'une hélistation sans code (ad_bare.js)
    adCode,
    zoneKey,
    visibleAt,
    atZoom,
    byZoom,
    /** Valeur d'un élément d'un profil d'affichage (défaut du studio si absent). */
    elementOf: (p, id) => el(migrated(p), id),
    /** Profil d'affichage dont l'ancien airwayLabels est rendu en awLabels (§ 10.29 g). */
    migrated,
    deg3,
    awBands,
    /** SOG-0814 : un niveau de voie lu (pieds) ou null s'il ne se lit pas (absent, non numérique ou 0) ; la règle de awBands. */
    awLevel,
    awLimit,
    tierOf,
    trackOf,
    tokens,
    themed,
    fixedInk,
    withAlpha,
    contrast: (a, b) => contrast(rgbOf(a) || [0, 0, 0], rgbOf(b) || [0, 0, 0]),
    /** Palette de la Carte, de jour ou de nuit (§ 10.29 f). */
    palette,
    /** Aides du noyau, gelées, que lisent les parties : interne au rendu. */
    kit: K,
    /** Espaces de noms gelés des parties (airspace : render_airspace.js ; route : render_route.js), posés à leur chargement. */
    parts: {}
  };
})();
