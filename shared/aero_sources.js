// Sources de données aéronautiques autres que le SIA français : lecteurs et réglages (window.AeroSources).
// Voir docs/technique/DONNEES_AERO_ETRANGER.md. Chaque lecteur rend le modèle de la base SIA (shared/sia_base.js) :
//   espaces { src, type, cls, name, key, lower, upper, azba, admin, act, info, rings: [[[lat, lon], …], …] }
//     (limites en texte : « FL 115 », « SFC », « 1500 ft AMSL », « 800 ft ASFC », « UNL » — SiaAero.limitFt) ;
//   aero { aerodromes, navaids, points, airways, vrp } aux formes de SiaAero.parseAixm ; obstacleMax { 'lat|lon': ft } ;
//   moraCells [{ lat, lon, mora, moraFt, latStep, lonStep }].
// Lecteurs :
//   · aixm5(texte)        AIXM 5.1 (NATS, ENAIRE, DFS, FAA…) : Airspace, Navaid / VOR / NDB / DME / TACAN,
//                         DesignatedPoint, AirportHeliport, RouteSegment, VerticalStructure ;
//   · geojson(objet, nom) GeoJSON : exports openAIP (asp, apt, nav, rpp), FAA ADDS (Special Use Airspace, MTR en couloirs,
//                         Class Airspace), sinon propriétés courantes (name, type, upper / lower…) ;
//   · openair(texte)      OpenAir (exports openAIP .txt, espaces de X-Plane 12) ;
//   · xplane(nom, texte)  données de navigation de X-Plane : earth_nav.dat, earth_fix.dat, earth_awy.dat, earth_mora.dat.
// Réglages (localStorage aeroSources:v1) : sources actives, pays openAIP. Rangement : sous-dossiers du dossier SIA
// (aixm5/, geojson/, openaip/) ; X-Plane : dossier du simulateur mémorisé (FileAccess __xpnav).
(() => {
  'use strict';
  if (window.AeroSources) return;
  const KEY = 'aeroSources:v1';
  /** Sources connues, dans l'ordre d'affichage ; dir : sous-dossier du dossier SIA (null : fichiers du dossier lui-même ou
   *  dossier à part). */
  const SOURCES = [{
    id: 'sia',
    on: true,
    dir: null,
    label: ['SIA France (AIXM 4.5, XML_SIA)', 'SIA France (AIXM 4.5, XML_SIA)', 'SIA Frankreich (AIXM 4.5, XML_SIA)',
      'SIA Francia (AIXM 4.5, XML_SIA)'
    ]
  }, {
    id: 'dircam',
    on: true,
    dir: null,
    label: ['DIRCAM / MILAIP (RTBA, AZBA, axes de ravitaillement ENR 5.7)', 'DIRCAM / MILAIP (RTBA, AZBA, ENR 5.7 refuelling tracks)',
      'DIRCAM / MILAIP (RTBA, AZBA, Betankungsstrecken ENR 5.7)', 'DIRCAM / MILAIP (RTBA, AZBA, ejes de reabastecimiento ENR 5.7)'
    ]
  }, {
    id: 'aixm5',
    on: true,
    dir: 'aixm5',
    label: ['AIXM 5.1 (autres pays : NATS, ENAIRE, DFS, FAA…)', 'AIXM 5.1 (other countries: NATS, ENAIRE, DFS, FAA…)',
      'AIXM 5.1 (andere Länder: NATS, ENAIRE, DFS, FAA…)', 'AIXM 5.1 (otros países: NATS, ENAIRE, DFS, FAA…)'
    ]
  }, {
    id: 'geojson',
    on: true,
    dir: 'geojson',
    label: ['GeoJSON (FAA ADDS, LVNL, autres)', 'GeoJSON (FAA ADDS, LVNL, others)', 'GeoJSON (FAA ADDS, LVNL, andere)',
      'GeoJSON (FAA ADDS, LVNL, otros)'
    ]
  }, {
    id: 'openaip',
    on: false,
    dir: 'openaip',
    label: ['openAIP (exports par pays, CC BY-NC)', 'openAIP (country exports, CC BY-NC)', 'openAIP (Länderexporte, CC BY-NC)',
      'openAIP (exportaciones por país, CC BY-NC)'
    ]
  }, {
    id: 'xplane',
    on: false,
    dir: null,
    label: ['X-Plane (données de navigation du simulateur)', 'X-Plane (simulator navigation data)',
      'X-Plane (Navigationsdaten des Simulators)', 'X-Plane (datos de navegación del simulador)'
    ]
  }];
  /** Réglages bruts de aeroSources:v1 ; {} s'ils sont absents ou illisibles. */
  const read = () => {
    try {
      return JSON.parse(localStorage.getItem(KEY) || '{}') || {};
    } catch {
      return {};
    }
  };
  /** Réglages complétés : enabled { source: booléen } (valeur « on » de SOURCES par défaut), pays openAIP et couches FAA
   *  (listes séparées par des espaces). */
  const settings = () => {
    const s = read();
    return {
      enabled: Object.fromEntries(SOURCES.map(x => [x.id, s.enabled?.[x.id] ?? x.on])),
      openaipCountries: s.openaipCountries ?? 'gb de es it be nl ch',
      faaLayers: s.faaLayers ?? 'sua mtr'
    };
  };
  /** Fusionne patch dans les réglages, les enregistre (erreur de stockage ignorée), émet « aero-sources-change » et les renvoie. */
  const save = patch => {
    const s = {
      ...settings(),
      ...patch
    };
    try {
      localStorage.setItem(KEY, JSON.stringify(s));
    } catch {
      /* stockage refusé */
    }
    window.dispatchEvent(new CustomEvent('aero-sources-change', {
      detail: s
    }));
    return s;
  };
  const enabled = id => settings().enabled[id] !== false;

  // ---------------------------------------------------------------- outils communs
  const NM = 1852,
    R_EARTH = 6371008.8;
  const toFt = (v, uom) => /^M$/i.test(uom) ? v * 3.28084 : /^KM$/i.test(uom) ? v * 3280.84 : v;
  /** Libellé de limite au format de la base (« FL 115 », « SFC », « 1500 ft AMSL », « 800 ft ASFC », « UNL »). */
  function limit(val, uom, ref) {
    const v = String(val ?? '').trim().toUpperCase(),
      u = String(uom || '').toUpperCase(),
      r = String(ref || '').toUpperCase();
    if (!v && !r) return '';
    if (/^(UNL|UNLTD|UNLIMITED)$/.test(v) || +v <= -9000) return 'UNL';
    if (/^(GND|SFC)$/.test(v) || /^(GND|SFC)$/.test(r) && !+v) return 'SFC';
    if (u === 'FL' || r === 'STD' || u === 'FLIGHT_LEVEL') return 'FL ' + Math.round(+v);
    if (!+v && /^(SFC|GND|HEI|AGL|W84)$/.test(r || 'SFC')) return 'SFC';
    const m = u === 'M' ? 'm' : 'ft',
      agl = /^(SFC|GND|HEI|AGL|ASFC)$/.test(r);
    return `${Math.round(+v)} ${m} ${agl ? 'ASFC' : 'AMSL'}`;
  }
  /** SOG-0783 : une limite publiée en TEXTE (« FL100 », « 2000 FT AGL ») est lue en valeur, unité et référence, puis écrite comme toute limite (limit) ; tout texte hors de cette grammaire fermée (« 2000 FT » sans référence, « FT MSD », « By NOTAM ») reste tel qu'il est publié : rien n'est deviné. */
  function publishedLimit(text) {
    const s = String(text ?? '').trim(),
      u = s.toUpperCase();
    let m;
    if (m = /^FL ?(\d{2,3})$/.exec(u)) return limit(m[1], 'FL');
    if (m = /^(\d{1,5}) ?FT (AGL|ASFC|AMSL|MSL|ALT)$/.exec(u)) return limit(m[1], 'FT', m[2]);
    if (/^(SFC|GND|SURFACE)$/.test(u)) return 'SFC';
    if (/^(UNL|UNLTD|UNLIMITED)$/.test(u)) return 'UNL';
    return s;
  }
  /** Point à distance (m) et cap vrai (degrés) d'un point [lat, lon] (sphère). */
  function dest([lat, lon], dist, brg) {
    const d = dist / R_EARTH,
      t = brg * Math.PI / 180,
      p1 = lat * Math.PI / 180,
      l1 = lon * Math.PI / 180;
    const p2 = Math.asin(Math.sin(p1) * Math.cos(d) + Math.cos(p1) * Math.sin(d) * Math.cos(t));
    const l2 = l1 + Math.atan2(Math.sin(t) * Math.sin(d) * Math.cos(p1), Math.cos(d) - Math.sin(p1) * Math.sin(p2));
    return [p2 * 180 / Math.PI, ((l2 * 180 / Math.PI + 540) % 360) - 180];
  }
  /** Route vraie initiale (degrés, 0 à 360) du point [lat, lon] vers le second (orthodromie). */
  const bearing = ([a, b], [c, d]) => {
    const p1 = a * Math.PI / 180,
      p2 = c * Math.PI / 180,
      dl = (d - b) * Math.PI / 180;
    return (Math.atan2(Math.sin(dl) * Math.cos(p2), Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl)) * 180 /
      Math.PI + 360) % 360;
  };
  /** Distance orthodromique (m) entre deux points [lat, lon] (haversine, sphère de rayon R_EARTH). */
  const distM = ([a, b], [c, d]) => {
    const p1 = a * Math.PI / 180,
      p2 = c * Math.PI / 180,
      h = Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin((d - b) * Math.PI / 360) ** 2;
    return 2 * R_EARTH * Math.asin(Math.min(1, Math.sqrt(h)));
  };
  /** Arc de cercle densifié (caps vrais en degrés, sens horaire si cw), de 5° en 5°. */
  function arc(center, radiusM, from, to, cw = true) {
    let span = cw ? (to - from + 360) % 360 : (from - to + 360) % 360;
    if (span === 0) span = 360;
    const n = Math.max(2, Math.ceil(span / 5)),
      out = [];
    for (let i = 0; i <= n; i++) out.push(dest(center, radiusM, from + (cw ? 1 : -1) * span * i / n));
    return out;
  }
  const circle = (center, radiusM) => arc(center, radiusM, 0, 360, true);
  /** Couloir autour d'une ligne [[lat, lon]…] : largeurs à gauche et à droite en mètres → anneau. */
  function corridor(line, left, right) {
    if (line.length < 2) return [];
    const L = [],
      R = [];
    line.forEach((p, i) => {
      const a = line[Math.max(0, i - 1)],
        b = line[Math.min(line.length - 1, i + 1)],
        h = bearing(a, b);
      L.push(dest(p, left, h - 90));
      R.push(dest(p, right, h + 90));
    });
    const ring = [...L, ...R.reverse()];
    ring.push(ring[0]);
    return ring;
  }
  const closed = r => r.length > 2 && (r[0][0] !== r[r.length - 1][0] || r[0][1] !== r[r.length - 1][1]) ? [...r, r[0]] : r;
  const cell = (lat, lon) => `${Math.floor(lat)}|${Math.floor(lon)}`;
  /** Anneau [[lat, lon]…] simplifié (Douglas-Peucker, tolérance en degrés) : les contours d'une FIR comptent des milliers de points dont la Carte n'a pas besoin (SOG-0169 : lus et dessinés à chaque vue large). Garde le premier, le dernier et les sommets qui s'écartent de plus de `tol`. */
  function simplifyRing(ring, tol = .01) {
    if (ring.length < 200) return ring;
    const keep = new Uint8Array(ring.length),
      stack = [
        [0, ring.length - 1]
      ];
    keep[0] = keep[ring.length - 1] = 1;
    const away = (p, a, b) => {
      const dx = b[1] - a[1],
        dy = b[0] - a[0],
        len = dx * dx + dy * dy;
      if (!len) return Math.hypot(p[1] - a[1], p[0] - a[0]);
      const t = Math.max(0, Math.min(1, ((p[1] - a[1]) * dx + (p[0] - a[0]) * dy) / len));
      return Math.hypot(p[1] - (a[1] + t * dx), p[0] - (a[0] + t * dy));
    };
    while (stack.length) {
      const [i, j] = stack.pop();
      let far = -1,
        at = 0;
      for (let k = i + 1; k < j; k++) {
        const d = away(ring[k], ring[i], ring[j]);
        if (d > far) {
          far = d;
          at = k;
        }
      }
      if (far > tol) {
        keep[at] = 1;
        stack.push([i, at], [at, j]);
      }
    }
    return ring.filter((_, i) => keep[i]);
  }
  /** Espace : champs manquants complétés (modèle de la base). */
  const zone = (src, z) => ({
    src,
    type: z.type || 'OTHER',
    cls: z.cls || '',
    name: z.name || z.key || '',
    key: z.key || z.name || '',
    ...(typeof z.code === 'string' && /^[A-Z0-9]{2,12}$/.test(z.code) ? {
      code: z.code
    } : {}),
    lower: z.lower || '',
    upper: z.upper || '',
    azba: false,
    admin: z.admin || '',
    act: z.act || '',
    info: z.info || '',
    ...(Array.isArray(z.hours) && z.hours.length ? {
      hours: z.hours // les horaires d'activité publiés, tels quels (SOG-0163)
    } : {}),
    ...(Array.isArray(z.rem) && z.rem.length ? {
      rem: z.rem // les conditions et remarques de l'AIP, telles quelles
    } : {}),
    ...(typeof z.uname === 'string' && z.uname.trim() ? {
      uname: z.uname.trim().slice(0,
        80) // SOG-0462 : le nom usuel publié (« MONT SAINT MICHEL » pour R 12), tel quel : ce n'est pas la nature du danger
    } : {}),
    ...(z.capped ? {
      capped: z.capped // plafond déduit, pas celui de la source : 'classA' (classe E sous la classe A de son État)
    } : {}),
    rings: (z.rings || []).map(r => /^(FIR|UIR)$/.test(z.type || '') ? simplifyRing(r) : r).map(closed).filter(r => r.length > 3)
  });
  /** Types gardés (les autres — secteurs, parachutage, vol à voile… — n'apportent rien aux cartes de mission) ; FIR et UIR (SOG-0169) : des repères de carte, jamais des volumes à franchir (le profil vertical les écarte), leurs anneaux simplifiés à 0,01°. */
  const KEEP = new Set(['P', 'R', 'D', 'W', 'A', 'TRA', 'TSA', 'MOA', 'MTR', 'CTR', 'CTA', 'TMA', 'ATZ', 'MATZ', 'TMZ', 'RMZ', 'RMZ-TMZ',
    'SIV', 'ADIZ', 'TIZ', 'TIA', 'MCTR', 'HTZ', 'LFA', 'FIR', 'UIR', 'FRA'
  ]); // FRA (SOG-0513 lot C) : une zone de route libre (« EGTT FRA WEST ») du fichier AIXM d'un État : un repère, pour dire « hors de la route libre »
  /** Type d'un espace AIXM 5.1 / FAA / divers ramené au vocabulaire de la base. */
  function normType(t) {
    const u = String(t || '').toUpperCase().replace(/[\s-]+/g, '_');
    const map = {
      TMA_P: 'TMA',
      CTA_P: 'CTA',
      CTR_P: 'CTR',
      FIS: 'SIV',
      FIZ: 'SIV',
      WARNING: 'W',
      ALERT: 'A',
      RESTRICTED: 'R',
      DANGER: 'D',
      PROHIBITED: 'P',
      PROTECT: 'P',
      MILOPS: 'MOA',
      TRA_GEN: 'TRA',
      TSA_GEN: 'TSA'
    };
    return map[u] || u.replace(/_/g, '-');
  }
  const activable = t => /^(R|D|W|A|TRA|TSA|MOA|MTR)$/.test(t);

  // ---------------------------------------------------------------- AIXM 5.1
  const NSX = '*';
  const kids = (el, name) => el ? [...el.getElementsByTagNameNS(NSX, name)] : [];
  const kid = (el, name) => kids(el, name)[0] || null;
  const text = (el, name) => kid(el, name)?.textContent.trim() || '';
  /** Premier gml:pos sous el en [premier nombre, second nombre] (ordre du fichier, non permuté) ; null s'il manque ou est invalide. */
  const posOf = el => {
    const p = kid(el, 'pos');
    if (!p) return null;
    const v = p.textContent.trim().split(/\s+/).map(Number);
    return v.length >= 2 && v.every(Number.isFinite) ? [v[0], v[1]] : null;
  };
  /** Ordre des axes : EPSG:4326 (urn) = lat lon ; CRS84 = lon lat. */
  const lonFirst = el => /CRS84|OGC.*1\.3.*CRS84/i.test(el?.closest?.('[srsName]')?.getAttribute('srsName') || '');

  /** Paires de nombres d'un gml:posList (ou gml:pos) en [lat, lon] ; swap : fichier en lon lat, paires inversées. */
  function posList(el, swap) {
    const v = el.textContent.trim().split(/\s+/).map(Number),
      out = [];
    for (let i = 0; i + 1 < v.length; i += 2) out.push(swap ? [v[i + 1], v[i]] : [v[i], v[i + 1]]);
    return out;
  }
  /** Rayon (m) de l'élément radius sous el, selon son unité (NM par défaut, km, ft, sinon mètres) ; 0 s'il manque. */
  const radiusM = el => {
    const r = kid(el, 'radius');
    if (!r) return 0;
    const v = +r.textContent,
      u = (r.getAttribute('uom') || 'NM').toUpperCase();
    return u === 'NM' || u === '[NMI_I]' ? v * NM : u === 'KM' ? v * 1000 : u === 'FT' ? v * .3048 : v;
  };
  /** Anneau d'une surface GML (segments : listes de points, arcs et cercles autour d'un centre). */
  function ringOf(ringEl) {
    const swap = lonFirst(ringEl),
      out = [],
      half = [];
    for (const seg of ringEl.getElementsByTagNameNS(NSX, '*')) {
      const n = seg.localName;
      if (n === 'GeodesicString' || n === 'LineStringSegment' || n === 'LinearRing') {
        const pl = kid(seg, 'posList');
        if (pl) out.push(...posList(pl, swap));
        else out.push(...kids(seg, 'pos').map(p => posList(p, swap)[0]).filter(Boolean));
      } else if (n === 'CircleByCenterPoint') {
        const c = posOf(seg);
        if (c) out.push(...circle(swap ? [c[1], c[0]] : c, radiusM(seg)));
      } else if (n === 'ArcByCenterPoint') {
        const c = posOf(seg);
        if (!c) continue;
        const a = +text(seg, 'startAngle'),
          b = +text(seg, 'endAngle'),
          center = swap ? [c[1], c[0]] : c;
        // angles AIXM : caps vrais ; sens : celui où l'on va de l'angle de départ à celui d'arrivée en croissant
        // (b > a : horaire) ou en décroissant (vérifié sur les arcs de l'AIXM de NATS). Demi-cercle : ce signe n'est
        // pas fiable (NATS code parfois les deux demi-cercles d'un même contour en sens contraires) ; tranché plus bas
        if (Math.abs(Math.abs(b - a) - 180) < 1) half.push({
          at: out.length,
          center,
          r: radiusM(seg),
          a,
          b
        });
        else out.push(...arc(center, radiusM(seg), a, b, b >= a));
      }
    }
    if (!half.length) return out;
    // demi-cercles : bombés vers l'extérieur, donc parcourus dans le sens de l'anneau (aire signée des points connus et
    // des extrémités des demi-cercles ; lon en x, lat en y : aire négative = sens horaire)
    const pts = [...out];
    half.forEach((h, i) => pts.splice(h.at + 2 * i, 0, dest(h.center, h.r, h.a), dest(h.center, h.r, h.b)));
    let area = 0;
    pts.forEach((p, i) => {
      const q = pts[(i + 1) % pts.length];
      area += p[1] * q[0] - q[1] * p[0];
    });
    const res = [];
    let from = 0;
    for (const h of half) {
      res.push(...out.slice(from, h.at), ...arc(h.center, h.r, h.a, h.b, area < 0));
      from = h.at;
    }
    return res.concat(out.slice(from));
  }
  /** TimeSlice BASELINE la plus récente d'un élément AIXM (les autres sont ignorées). */
  function slice(feat, name) {
    const all = kids(feat, name);
    return all.find(s => text(s, 'interpretation') === 'BASELINE') || all[0] || null;
  }
  const idOf = feat => (kid(feat, 'identifier')?.textContent || feat.getAttributeNS?.('http://www.opengis.net/gml/3.2', 'id') || '')
    .trim();
  const href = el => (el?.getAttributeNS('http://www.w3.org/1999/xlink', 'href') || el?.getAttribute('xlink:href') || '').replace(
    /^.*?(urn:uuid:|#uuid\.|#)/, '');

  /** Types d'espaces de la DFS (jeu « ED Airspace StrokedBorders »), codés par type + type local ; vocabulaire de la base, ou '' : écarté (DFS lot 2).
   *  Gardés : CTR (CTR, CTR_P), TMA (CLASS : les gradins d'un TMA, classe C / D / E), R (R, OTHER:R_AMC), D (OTHER:D_AMC, D_OTHER), RMZ / TMZ / ATZ (RAS + type local).
   *  Écartés : PART et SECTOR (secteurs de contrôle), CTA et UTA (« …CTAALL » : un volume sur tout le pays), PROTECT (protection d'aérodromes, aires basses militaires « à
   *  dessiner sur la carte OACI seulement » : jamais des zones interdites P), A (vol à voile, parachutage, drones : le choix de KEEP), RAS FBZ (« pour la préparation du vol seulement »,
   *  doublon des R / D de l'AMC), DLG-ATS (espaces délégués d'AIP voisines), NPZ, GT (« gates »), secteurs d'information et cellules FRA (artefacts de contrôle). */
  const DFS_TYPES = {
    CTR: 'CTR',
    CTR_P: 'CTR',
    CLASS: 'TMA',
    R: 'R',
    'OTHER:R_AMC': 'R',
    'OTHER:D_AMC': 'D',
    D_OTHER: 'D'
  };
  const DFS_LOCAL = {
    RMZ: 'RMZ',
    TMZ: 'TMZ',
    ATZ: 'ATZ'
  };
  const dfsType = (type, local) => {
    const t = String(type || '').trim().toUpperCase(),
      l = String(local || '').trim().toUpperCase();
    const table = t === 'RAS' ? DFS_LOCAL : DFS_TYPES,
      key = t === 'RAS' ? l : t;
    return Object.hasOwn(table, key) ? table[key] : ''; // la clé vient du fichier : jamais une clé héritée de l'objet
  };
  /** Vrai si l'AirportHeliport de la DFS est gardé : type AD, HP ou LS ET un indicatif OACI (locationIndicatorICAO) ; sinon son désignateur « ED1567 » est un numéro de liste. */
  const dfsAerodrome = s => /^(AD|HP|LS)$/.test(text(s, 'type')) && /^[A-Z0-9]{4}$/.test(text(s, 'locationIndicatorICAO'));
  /** Nom d'un espace R / D de la DFS : le désignateur écrit comme l'AIP (« EDR32A » → « ED-R32A ») puis le nom (« ED-R32A MUNSTER A »). */
  const dfsName = (designator, name) => `${String(designator || '').replace(/^ED([RD])(?=\d)/, 'ED-$1')} ${name || ''}`.trim();
  /** Lit un fichier AIXM 5.1 : { airspaces (types de KEEP), aero { navaids, points, vrp, aerodromes, airways, obstacles },
   *  obstacleMax par case d'un degré } ; lève une erreur si le XML est illisible. opts.source = 'dfs' : fichier de la DFS (types par dfsType, source « dfs »). */
  function aixm5(txt, opts = {}) {
    const dfs = opts.source === 'dfs';
    const doc = new DOMParser().parseFromString(txt, 'application/xml');
    if (doc.querySelector('parsererror')) throw new Error('AIXM 5.1 illisible');
    const out = {
      airspaces: [],
      aero: {
        aerodromes: [],
        navaids: [],
        points: [],
        airways: [],
        obstacles: [],
        vrp: []
      },
      obstacleMax: {}
    };
    if (dfs) out.layered = true;
    const where = new Map; // identifiant → { id, lat, lon } (points et balises, pour les tronçons de route)
    // espaces
    const airspaceNodes = [...doc.getElementsByTagNameNS(NSX, 'Airspace')],
      byUuid = new Map(airspaceNodes.map(f => [idOf(f),
        f
      ])); // SOG-0513 (lot C) : pour suivre la PROJECTION HORIZONTALE d'un espace qui n'a pas de surface propre (la UIR de Londres : celle de la FIR)
    /** Les anneaux d'un volume ; un volume SANS surface propre dont la projection horizontale dépend d'un autre espace (HORZ_PROJECTION, par identifiant) prend ceux de cet espace.
     *  Borné : au plus 4 renvois, jamais deux fois le même espace (pas de boucle), au plus 64 anneaux. */
    const MAX_PROJECTION_DEPTH = 4,
      MAX_PROJECTED_RINGS = 64,
      MAX_PROJECTED_TOTAL =
      5000; // revue de Sécurisation : au plus 5 000 anneaux repris PAR RENVOI dans tout le fichier (un espace « moyeu » cité par des centaines de milliers d'autres n'est pas recopié autant de fois) ; au-delà, un volume sans surface propre n'est plus suivi
    const ownCache = new Map, // les anneaux PROPRES d'un volume : lus une fois (le moyeu n'est pas relu à chaque renvoi)
      ownRings = v => {
        let r = ownCache.get(v);
        if (!r) ownCache.set(v, r = kids(v, 'Ring').map(ringOf).filter(x => x.length > 2));
        return r;
      };
    let projected = 0;
    const ringsOfVolume = (v, depth, seen) => {
      const own = ownRings(v);
      if (own.length || depth <= 0) return own;
      const out = [];
      for (const dep of kids(v, 'AirspaceVolumeDependency')) {
        if (projected > MAX_PROJECTED_TOTAL) return [];
        if (text(dep, 'dependency') !== 'HORZ_PROJECTION') continue;
        const id = href(kid(dep, 'theAirspace'));
        if (!id || seen.has(id) || !byUuid.has(id)) continue;
        seen.add(id);
        const target = slice(byUuid.get(id), 'AirspaceTimeSlice');
        for (const tv of kids(target, 'AirspaceVolume')) out.push(...ringsOfVolume(tv, depth - 1, seen));
        if (out.length >= MAX_PROJECTED_RINGS) break;
      }
      const kept = out.slice(0, MAX_PROJECTED_RINGS);
      projected += kept.length;
      return projected > MAX_PROJECTED_TOTAL ? [] : kept;
    };
    for (const f of airspaceNodes) {
      const s = slice(f, 'AirspaceTimeSlice');
      if (!s) continue;
      let type = dfs ? dfsType(text(s, 'type'), text(s, 'localType')) : normType(text(s, 'type'));
      if (!dfs && type === 'RAS' && /^[A-Z]{4} FRA\b/i.test(text(s, 'name'))) type =
        'FRA'; // SOG-0513 : « EGTT FRA WEST (AS PART OF BOREALIS FRA CONTINUUM) » : une zone de route libre d'un État (le nom commence par l'indicatif OACI à quatre lettres de la FIR puis FRA), gardée sous son propre type ; « DFS FRA CELL » (une cellule de contrôle de la DFS : trois lettres) ne l'est pas (K113)
      if (!type || !KEEP.has(type)) continue;
      const vols = kids(s, 'AirspaceVolume');
      const notes = kids(s, 'note').map(n => n.textContent).join(' ');
      // SOG-0163 : les notes de l'espace (activation, conditions) ; celles qui portent sur l'intervalle de temps sont ses horaires
      const noteLines = kids(s, 'Note').map(n => ({
        time: text(n, 'propertyName') === 'timeInterval',
        text: kids(n, 'note').map(x => x.textContent.replace(/\s+/g, ' ').trim()).filter(Boolean).join(' ')
      })).filter(n => n.text);
      const uniq = list => [...new Set(list)].slice(0, 12).map(x => x.slice(0, 400)),
        hours = uniq(noteLines.filter(n => n.time).map(n => n.text)),
        rem = uniq(noteLines.filter(n => !n.time).map(n => n.text));
      for (const v of vols) {
        const rings = ringsOfVolume(v, MAX_PROJECTION_DEPTH, new Set([idOf(f)]));
        if (!rings.length) continue;
        const up = kid(v, 'upperLimit'),
          lo = kid(v, 'lowerLimit');
        out.airspaces.push(zone(dfs ? 'dfs' : 'aixm5', {
          type,
          cls: text(s, 'classification') || kids(s, 'AirspaceLayerClass').map(c => text(c, 'classification'))[0] || '',
          name: dfs && /^[RD]$/.test(type) ? dfsName(text(s, 'designator'), text(s, 'name')) : text(s, 'name') || text(s,
            'designator'),
          key: text(s, 'designator') || idOf(f),
          code: text(s, 'designator'),
          upper: limit(up?.textContent, up?.getAttribute('uom'), text(v, 'upperLimitReference')),
          lower: limit(lo?.textContent, lo?.getAttribute('uom'), text(v, 'lowerLimitReference')),
          act: /NOTAM/i.test(notes) ? 'NOTAM' : activable(type) ? 'activable' : '',
          info: '',
          hours,
          rem,
          rings
        }));
      }
    }
    // balises : équipements (VOR, NDB, DME, TACAN) puis Navaid (type, nom) qui les regroupe
    const equip = new Map;
    /** Fréquence de l'élément name en texte : entière en kHz, à deux décimales sinon ; '' si absente. */
    const freq = (s, name) => {
      const e = kid(s, name);
      return e ? (+e.textContent).toFixed(/K/i.test(e.getAttribute('uom') || '') ? 0 : 2) : '';
    };
    for (const [tag, kind] of [
        ['VOR', 'VOR'],
        ['NDB', 'NDB'],
        ['DME', 'DME'],
        ['TACAN', 'TACAN'],
        ['Localizer', 'LOC']
      ])
      for (const f of doc.getElementsByTagNameNS(NSX, tag)) {
        const s = slice(f, tag + 'TimeSlice'),
          p = s && posOf(kid(s, 'location') || s);
        if (!p) continue;
        equip.set(idOf(f), {
          kind,
          id: text(s, 'designator'),
          name: text(s, 'name'),
          freq: freq(s, 'frequency'),
          channel: text(s, 'channel'),
          lat: p[0],
          lon: p[1]
        });
      }
    const used = new Set,
      pendingIls = [];
    for (const f of doc.getElementsByTagNameNS(NSX, 'Navaid')) {
      const s = slice(f, 'NavaidTimeSlice');
      if (!s) continue;
      const t = text(s, 'type').toUpperCase(),
        parts = kids(s, 'theNavaidEquipment').map(e => equip.get(href(e))).filter(Boolean);
      parts.forEach(p => used.add(p));
      const main = parts.find(p => p.kind === 'VOR') || parts.find(p => p.kind === 'NDB') || parts.find(p => p.kind === 'TACAN') || parts[
        0];
      const p = posOf(kid(s, 'location') || s) || (main && [main.lat, main.lon]);
      if (/^(ILS|LOC|GLS|MLS)/.test(t)) {
        pendingIls.push({
          s,
          t,
          parts,
          p
        }); // SOG-0176 : l'ILS d'une direction de piste est écrit plus bas, quand les terrains, pistes et directions de piste sont lus
        continue;
      }
      if (!p || /^MKR/.test(t)) continue;
      const kind = /VORTAC/.test(t) ? 'VOR' : /VOR/.test(t) ? 'VOR' : /NDB/.test(t) ? 'NDB' : /TACAN/.test(t) ? 'TACAN' : /DME/.test(t) ?
        'DME' : main?.kind || 'VOR';
      const n = {
        kind,
        id: text(s, 'designator') || main?.id || '',
        name: text(s, 'name') || main?.name || '',
        freq: main?.freq || '',
        lat: p[0],
        lon: p[1]
      };
      if (/DME|VORTAC/.test(t) && kind !== 'DME') n.dme = true;
      if (/VORTAC|TACAN/.test(t) && kind !== 'TACAN') n.tacan = true;
      const ch = parts.find(q => q.channel)?.channel;
      if (ch) n.channel = ch;
      out.aero.navaids.push(n);
      where.set(idOf(f), n);
    }
    for (const [k, e] of equip)
      if (!used.has(e) && e.id && e.kind !== 'LOC') {
        const n = {
          kind: e.kind,
          id: e.id,
          name: e.name,
          freq: e.freq,
          lat: e.lat,
          lon: e.lon
        };
        if (e.channel) n.channel = e.channel;
        out.aero.navaids.push(n);
        where.set(k, n);
      }
    // points
    for (const f of doc.getElementsByTagNameNS(NSX, 'DesignatedPoint')) {
      const s = slice(f, 'DesignatedPointTimeSlice'),
        p = s && posOf(kid(s, 'location') || s);
      if (!p) continue;
      const pt = {
        id: text(s, 'designator') || text(s, 'name'),
        type: text(s, 'type') || 'ICAO',
        lat: p[0],
        lon: p[1]
      };
      if (/VFR|VRP/i.test(pt.type)) out.aero.vrp.push({
        id: pt.id,
        name: text(s, 'name') || pt.id,
        lat: p[0],
        lon: p[1]
      });
      else out.aero.points.push(pt);
      where.set(idOf(f), pt);
    }
    // aérodromes
    const shared = opts.shared ||
      {}, // DFS lot 3 : les fichiers de la DFS séparent les terrains (AirportHeliport) et les pistes (Runway) : la table des terrains et celle des pistes passent d'un fichier au suivant (opts.shared, rempli par le lecteur)
      adById = shared.adById ||= new Map,
      rwyAd = shared.rwyAd ||= new Map; // identifiant de piste → son terrain (SOG-0176 : l'ILS d'une direction de piste)
    for (const f of doc.getElementsByTagNameNS(NSX, 'AirportHeliport')) {
      const s = slice(f, 'AirportHeliportTimeSlice'),
        p = s && posOf(kid(s, 'ARP') || s);
      if (!p) continue;
      if (dfs && !dfsAerodrome(s))
        continue; // DFS lot 3 : seulement les terrains qui ont un indicatif OACI (AD, HP, LS) : pas les 1 100 terrains de loisirs sans indicatif
      const el = kid(s, 'fieldElevation'),
        ctl = text(s, 'controlType'),
        ad = {
          id: text(s, 'designator'),
          icao: text(s, 'locationIndicatorICAO') || text(s, 'designator'),
          name: text(s, 'name'),
          type: dfs && text(s, 'type') === 'LS' ? 'AD' : text(s, 'type') ||
            'AD', // DFS : un terrain d'atterrissage (LS) à indicatif OACI est un aérodrome
          lat: p[0],
          lon: p[1],
          elev: el ? Math.round(toFt(+el.textContent, el.getAttribute('uom'))) : null,
          // ouvert au trafic civil : « MIL » seul est militaire ; un terrain mixte (JOINT de l'AIXM 5.1, ou toute forme qui nomme aussi le civil : CIVMIL) reste public
          public: !(/MIL/.test(ctl) && !/CIV|JOINT/.test(ctl))
        };
      out.aero.aerodromes.push(ad);
      adById.set(idOf(f), ad);
    }
    // pistes (SOG-0158) : la longueur nominale de la plus longue piste à revêtement DUR de chaque terrain (hardLen, en mètres), pour proposer les principaux terrains d'abord
    for (const f of doc.getElementsByTagNameNS(NSX, 'Runway')) {
      const s = slice(f, 'RunwayTimeSlice'),
        ad = s && adById.get(href(kid(s, 'associatedAirportHeliport'))),
        len = s && kid(s, 'nominalLength'),
        comp = s ? text(s, 'composition') : '';
      if (ad) rwyAd.set(idOf(f), ad);
      if (!ad || !len || !comp || /GRASS|GRAV|GRVL|SAND|EARTH|DIRT|SOD|CLAY|WATER|SNOW|ICE|CORAL|LATERITE|MEMBRANE/i.test(comp)) continue;
      const m = Math.round((+len.textContent) * (/^FT/i.test(len.getAttribute('uom') || '') ? .3048 : 1));
      if (Number.isFinite(m) && m > (ad.hardLen || 0)) ad.hardLen = m;
    }
    // directions de piste (SOG-0176) : désignation, cap (vrai, à défaut magnétique) et terrain, pour les ILS que les balises nomment
    const rwyDir = new Map;
    for (const f of doc.getElementsByTagNameNS(NSX, 'RunwayDirection')) {
      const s = slice(f, 'RunwayDirectionTimeSlice');
      if (!s) continue;
      const b = ['trueBearing', 'magneticBearing'].map(k => kid(s, k)).map(e => e && e.textContent.trim() !== '' ? +e.textContent : NaN)
        .find(Number.isFinite);
      rwyDir.set(idOf(f), {
        rwy: text(s, 'designator'),
        bearing: Number.isFinite(b) ? (Math.round(b) % 360 + 360) % 360 : null,
        ad: rwyAd.get(href(kid(s, 'usedRunway')))
      });
    }
    for (const {
        s,
        t,
        parts,
        p
      }
      of pendingIls) {
      // l'ILS d'une direction de piste, de la même forme que ceux du SIA (id, name « LFGJ 05 », freq, ad, rwy, bearing, dme, position du radiophare d'alignement)
      const loc = parts.find(q => q.kind === 'LOC'),
        dir = rwyDir.get(href(kid(s, 'runwayDirection'))),
        pos = loc ? [loc.lat, loc.lon] : p;
      if (!pos) continue;
      const icao = dir?.ad?.icao || '',
        n = {
          kind: 'ILS',
          id: loc?.id || text(s, 'designator') || '',
          name: [icao, dir?.rwy].filter(Boolean).join(' ') || text(s, 'name'),
          freq: loc?.freq || '',
          ...(icao ? {
            ad: icao
          } : {}),
          ...(dir?.rwy ? {
            rwy: dir.rwy
          } : {}),
          ...(dir?.bearing != null ? {
            bearing: dir.bearing
          } : {}),
          lat: pos[0],
          lon: pos[1]
        };
      if (/DME/.test(t) || parts.some(q => q.kind === 'DME')) n.dme = true;
      if (/^LOC/.test(t)) n.loc = true;
      if (/^(GLS|MLS)/.test(t)) n.sys = t.slice(0, 3);
      out.aero.navaids.push(n);
    }
    // tronçons de route (extrémités : points ou balises déjà lus)
    const routes = new Map;
    for (const f of doc.getElementsByTagNameNS(NSX, 'Route')) {
      const s = slice(f, 'RouteTimeSlice');
      if (s) routes.set(idOf(f), [text(s, 'designatorPrefix'), text(s, 'designatorSecondLetter'), text(s, 'designatorNumber')].join('') ||
        text(s, 'name'));
    }
    /** Extrémité d'un tronçon { id, lat, lon } : point ou balise référencé (déjà lu), sinon (DFS : un fichier de routes sans les points) le nom donné à la référence (xlink:title) à la position de l'extrémité de la courbe du tronçon (`at`, [lat, lon]), sinon position propre (id vide) ; null. */
    const endOf = (el, at) => {
      if (!el) return null;
      for (const c of el.getElementsByTagNameNS(NSX, '*'))
        if (/^(pointChoice_|theDesignatedPoint|theNavaid)/.test(c.localName) || /fixDesignatedPoint|navaidSystem/.test(c.localName)) {
          const w = where.get(href(c)),
            raw = (c.getAttributeNS('http://www.w3.org/1999/xlink', 'title') || c.getAttribute('xlink:title') || '').trim(),
            // DFS : certaines références n'ont pas le nom pour titre mais la description du point (« urn:aixm:DesignatedPoint(…;aixm:designator=SUBIX;…) », 66 extrémités sur 3 594) : le nom est le désignateur
            title = (/^urn:aixm:/.test(raw) ? /aixm:designator=([A-Z0-9]{1,12})[;)]/.exec(raw)?.[1] || '' : raw).slice(0, 12);
          if (w) return {
            id: w.id,
            lat: w.lat,
            lon: w.lon
          };
          if (title && at && Number.isFinite(at[0]) && Number.isFinite(at[1])) return {
            id: title,
            lat: at[0],
            lon: at[1]
          };
        }
      const p = posOf(el);
      return p ? {
        id: '',
        lat: p[0],
        lon: p[1]
      } : null;
    };
    for (const f of doc.getElementsByTagNameNS(NSX, 'RouteSegment')) {
      const s = slice(f, 'RouteSegmentTimeSlice');
      if (!s) continue;
      const cv = kid(s, 'curveExtent'),
        cp = cv && kid(cv, 'posList'),
        cpts = cp ? posList(cp, lonFirst(cp)) : [],
        a = endOf(kid(s, 'start'), cpts[0]),
        b = endOf(kid(s, 'end'), cpts[cpts.length - 1]);
      if (!a || !b) continue;
      const up = kid(s, 'upperLimit'),
        lo = kid(s, 'lowerLimit'),
        ft = e => e ? (/FL/i.test(e.getAttribute('uom') || '') ? +e.textContent * 100 : /UNL/i.test(e.textContent) ? Infinity : toFt(+e
          .textContent, e.getAttribute('uom'))) : null;
      // sens (SOG-0078) : les disponibilités de la route (RouteAvailability : direction FORWARD, début → fin ; BACKWARD, fin → début ; BOTH), hors les fermées ; absent : la source ne le dit pas
      const dirs = new Set;
      for (const av of kids(s, 'RouteAvailability')) {
        if (text(av, 'status') === 'CLOSED') continue;
        const d = text(av, 'direction');
        if (d === 'BOTH' || d === 'FORWARD') dirs.add('F');
        if (d === 'BOTH' || d === 'BACKWARD') dirs.add('B');
      }
      const dir = ['F', 'B'].filter(x => dirs.has(x)).join('');
      out.aero.airways.push({
        route: routes.get(href(kid(s, 'routeFormed'))) || '',
        ...(dir ? {
          dir
        } : {}),
        a,
        b,
        lower: ft(lo),
        upper: ft(up),
        nm: +(distM([a.lat, a.lon], [b.lat, b.lon]) / NM).toFixed(1)
      });
    }
    // obstacles : point le plus haut de chaque structure ; maximum par case d'un degré
    for (const f of doc.getElementsByTagNameNS(NSX, 'VerticalStructure')) {
      for (const part of kids(f, 'VerticalStructurePart')) {
        const ep = kid(part, 'ElevatedPoint') || kid(part, 'ElevatedSurface') || kid(part, 'ElevatedCurve'),
          p = ep && (posOf(ep) || (kid(ep, 'posList') && posList(kid(ep, 'posList'), lonFirst(ep))[0]));
        const el = ep && kid(ep, 'elevation');
        if (!p || !el) continue;
        const ft = Math.round(toFt(+el.textContent, el.getAttribute('uom')));
        out.aero.obstacles.push({
          lat: p[0],
          lon: p[1],
          elev: ft,
          hgt: null,
          lit: /YES|TRUE/i.test(text(part, 'lighted')),
          group: false,
          wind: /WIND/i.test(text(part, 'type'))
        });
        const k = cell(p[0], p[1]);
        out.obstacleMax[k] = Math.max(out.obstacleMax[k] || 0, ft);
      }
    }
    return out;
  }

  // ---------------------------------------------------------------- GeoJSON
  // openAIP : codes numériques (schéma de l'API openAIP)
  const OA_ASP = {
    0: 'OTHER',
    1: 'R',
    2: 'D',
    3: 'P',
    4: 'CTR',
    5: 'TMZ',
    6: 'RMZ',
    7: 'TMA',
    8: 'TRA',
    9: 'TSA',
    10: 'FIR',
    11: 'UIR',
    12: 'ADIZ',
    13: 'ATZ',
    14: 'MATZ',
    15: 'AWY',
    16: 'MTR',
    17: 'A',
    18: 'W',
    19: 'P',
    20: 'HTZ',
    21: 'GLD',
    22: 'TRP',
    23: 'TIZ',
    24: 'TIA',
    25: 'MTA',
    26: 'CTA',
    27: 'ACC',
    28: 'SPORT',
    29: 'LAOR',
    30: 'MRT',
    31: 'TFR',
    32: 'VFR',
    33: 'SIV',
    34: 'LTA',
    35: 'UTA',
    36: 'MCTR'
  };
  const OA_CLASS = ['A', 'B', 'C', 'D', 'E', 'F', 'G', '', ''];
  // plancher national de la classe A (pieds AMSL), par État (code pays d'openAIP ; FAA : US) : un espace de classe E ne monte jamais au-dessus.
  // openAIP donne aux classes E des États-Unis le plafond « FL 600 » (sa valeur « illimité ») alors qu'elles s'arrêtent sous FL180, où commence
  // la classe A (1er nov. 2026, coupe KSET → KDOV : 3 158 espaces E à FL 600) ; le Canada (sud) aussi à FL180
  const CLASS_A_FLOOR_FT = {
    US: 18000,
    CA: 18000
  };
  /** Plafond en pieds AMSL d'une limite de la base (« FL 600 », « 2500 ft AMSL », « 762 m AMSL », « UNL ») ; null s'il n'est pas comparable
   *  (sol, hauteur ASFC, texte libre). */
  const amslFt = s => {
    const v = String(s || '').trim().toUpperCase();
    if (v === 'UNL') return Infinity;
    let m = /^FL\s*(\d+)$/.exec(v);
    if (m) return +m[1] * 100;
    m = /^(\d+(?:\.\d+)?)\s*(FT|M)\s+AMSL$/.exec(v);
    return m ? +m[1] * (m[2] === 'M' ? 3.28084 : 1) : null;
  };
  /** Plafond d'un espace de classe E plafonné au plancher de la classe A de son État : { upper: '17999 ft AMSL', capped: 'classA' } quand
   *  la source le met au-dessus (ou illimité) ; {} sinon (les autres classes, et les États sans plancher connu, gardent le plafond de la source). */
  const classECap = (cls, upper, country) => {
    const floor = CLASS_A_FLOOR_FT[String(country || '').toUpperCase()],
      ft = amslFt(upper);
    return cls === 'E' && floor && ft !== null && ft >= floor ? {
      upper: `${floor - 1} ft AMSL`,
      capped: 'classA'
    } : {};
  };
  // Nature d'un terrain openAIP (`type` du terrain) : LISTE FERMÉE, une seule table, écrite par ce lecteur seul. Un code absent de la table n'a pas de nature
  // (champ absent) : les terrains ordinaires (0, 2, 3, 9), les hélistations (HP) et le militaire (MIL) gardent leur `type` commun et rien de plus ; jamais une nature devinée. Les noms sont des CODES (les libellés des quatre langues sont ceux des écrans).
  const AERO_NATURE = Object.freeze({
    1: 'planeur',
    6: 'ulm',
    8: 'ferme',
    10: 'hydro',
    11: 'piste',
    12: 'piste',
    13: 'altiport'
  });
  /** Nature d'un terrain openAIP d'après son type : un entier de la table, sinon '' (type inconnu, texte, nombre à virgule, absent). */
  const natureOfType = t => Number.isInteger(t) && Object.hasOwn(AERO_NATURE, t) ? AERO_NATURE[t] : '';
  const OA_NAV = {
    0: 'DME',
    1: 'TACAN',
    2: 'NDB',
    3: 'VOR',
    4: 'VOR',
    5: 'VOR',
    6: 'VOR',
    7: 'VOR',
    8: 'VOR'
  };
  // openAIP : revêtement principal d'une piste (surface.mainComposite) -> classe de la base. « hard » = revêtu comme le fait le
  // lecteur du SIA (HARD : asphalte, béton, bitume, macadam) ; « water » = plan d'eau ; « unknown » = revêtement inconnu (22) ;
  // tout autre code (herbe, sable, brique, pierre, gravier, terre, glace, neige, laminé, métal, tapis, acier perforé, bois, mélange
  // non bitumineux) est « soft ». Un code absent de la table reste « unknown » : on ne devine pas.
  const OA_SURFACE = {
    0: 'hard', // asphalte
    1: 'hard', // béton
    2: 'soft', // herbe
    3: 'soft', // sable
    4: 'water', // eau
    5: 'hard', // bitume ou goudron (huilé)
    6: 'soft', // brique
    7: 'hard', // macadam
    8: 'soft', // pierre
    9: 'soft', // corail
    10: 'soft', // argile
    11: 'soft', // latérite
    12: 'soft', // gravier
    13: 'soft', // terre
    14: 'soft', // glace
    15: 'soft', // neige
    16: 'soft', // laminé de protection (caoutchouc)
    17: 'soft', // métal
    18: 'soft', // tapis portable
    19: 'soft', // acier perforé
    20: 'soft', // bois
    21: 'soft', // mélange non bitumineux
    22: 'unknown'
  };
  /** Pistes d'un terrain openAIP (propriétés `runways`) au modèle de la base : { id (designator), trueHdg (cap vrai de cette
   *  extrémité, ° ou null), lengthM (m ou null), surface ('hard' | 'soft' | 'water' | 'unknown'), main (mainRunway) }, une entrée par
   *  extrémité comme dans l'export. Rend aussi les champs que le SIA donne au terrain : bearing (axe de la piste principale, cap vrai
   *  modulo 180 : la piste portée `mainRunway`, sinon la plus longue ; à longueur égale la première de l'export), hardLen (la plus longue
   *  piste en dur, 0 sans), water (une piste sur l'eau). Un terrain sans piste (ou sans designator) : {} et les champs restent absents. */
  function oaRunways(p) {
    const list = (Array.isArray(p.runways) ? p.runways : []).filter(r => r && r.designator).map(r => {
      const len = r.dimension?.length,
        m = len && Number.isFinite(+len.value) ? +len.value * (len.unit === 1 ? .3048 : 1) : null;
      return {
        id: String(r.designator).slice(0, 8), // un indicatif de piste tient en 8 signes : une chaîne étrange n'entre pas dans la base
        trueHdg: Number.isFinite(r.trueHeading) ? Math.round(r.trueHeading) : null,
        lengthM: m == null ? null : Math.round(m),
        surface: Object.hasOwn(OA_SURFACE, r.surface?.mainComposite) ? OA_SURFACE[r.surface.mainComposite] :
        'unknown', // clé propre seulement
        main: !!r.mainRunway
      };
    });
    if (!list.length) return {};
    const pool = list.some(r => r.main) ? list.filter(r => r.main) : list,
      lead = pool.reduce((a, r) => (r.lengthM || 0) > (a.lengthM || 0) ? r : a),
      out = {
        runways: list,
        hardLen: Math.max(0, ...list.filter(r => r.surface === 'hard').map(r => r.lengthM || 0)),
        water: list.some(r => r.surface === 'water')
      };
    if (lead.trueHdg != null) out.bearing = lead.trueHdg % 180;
    return out;
  }
  /** Limite verticale openAIP ({ value, unit, referenceDatum } codés) au format de la base ; '' si absente. */
  const oaLimit = l => l ? limit(l.value, {
    0: 'M',
    1: 'FT',
    6: 'FL'
  } [l.unit] || 'FT', {
    0: 'SFC',
    1: 'MSL',
    2: 'STD'
  } [l.referenceDatum] || 'MSL') : '';
  /** Anneaux d'une géométrie GeoJSON (Polygon, MultiPolygon) en [lat, lon]. */
  const ringsOf = g => !g ? [] : g.type === 'Polygon' ? g.coordinates.map(r => r.map(([x, y]) => [y, x])) : g.type === 'MultiPolygon' ? g
    .coordinates.flatMap(p => p.map(r => r.map(([x, y]) => [y, x]))) : [];
  const linesOf = g => !g ? [] : g.type === 'LineString' ? [g.coordinates.map(([x, y]) => [y, x])] : g.type === 'MultiLineString' ? g
    .coordinates.map(l => l.map(([x, y]) => [y, x])) : [];
  const pointOf = g => g?.type === 'Point' ? [g.coordinates[1], g.coordinates[0]] : null;
  /** Première propriété non vide de p parmi keys (essayées telles quelles, en majuscules puis en minuscules) ; '' sinon. */
  const pick = (p, ...keys) => {
    for (const k of keys)
      for (const q of [k, k.toUpperCase(), k.toLowerCase()])
        if (p[q] != null && p[q] !== '') return p[q];
    return '';
  };

  /** SOG-0462 : les lignes d'un texte publié (saut de ligne ou « # »), espaces réduits, 12 lignes de 400 signes au plus. */
  const textLines = s => String(s || '').split(/#|\r?\n/).map(x => x.replace(/\s+/g, ' ').trim()).filter(Boolean).slice(0, 12).map(x => x
    .slice(0, 400));
  const OA_DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN'];
  /** SOG-0462 : les horaires d'un espace openAIP, SEULEMENT ce qu'il publie. Le fichier donne « 00:00-00:00 » à chaque jour quand rien n'est publié (8 797 des 8 820 espaces R / D / P de ce poste) : ce n'est PAS « H24 », rien n'est écrit. Sont lus : les jours à heures réelles (« MON-FRI 08:00-17:00 »), « BY NOTAM », « ON REQUEST », « ON DEMAND », « SPECIAL AGREEMENT » (les drapeaux de la fiche). */
  function openAipHours(p) {
    const oh = p.hoursOfOperation && Array.isArray(p.hoursOfOperation.operatingHours) ? p.hoursOfOperation.operatingHours : [],
      by = new Map,
      out = [];
    for (const d of oh) {
      const day = OA_DAYS[+d.dayOfWeek];
      if (!day || typeof d.startTime !== 'string' || typeof d.endTime !== 'string' || !/^\d{2}:\d{2}$/.test(d.startTime) || !
        /^\d{2}:\d{2}$/.test(d.endTime) || d.startTime === '00:00' && d.endTime === '00:00')
        continue; // le fichier est déposé : une heure n'est écrite que sous la forme HH:MM
      const k = `${d.startTime}-${d.endTime}${d.sunrise ? ' SR' : ''}${d.sunset ? ' SS' : ''}`;
      (by.get(k) || by.set(k, []).get(k)).push(day);
    }
    for (const [k, days] of by) out.push(`${days.length > 2 ? days[0] + '-' + days[days.length - 1] : days.join(',')} ${k}`);
    if (p.byNotam || oh.some(d => d.byNotam)) out.push('BY NOTAM');
    if (p.onRequest) out.push('ON REQUEST');
    if (p.onDemand) out.push('ON DEMAND');
    if (p.specialAgreement) out.push('SPECIAL AGREEMENT');
    return out.slice(0, 12);
  }

  /** Closed, finite published permissions; never widen an invalid restriction. */
  function airwayPermissions(p) {
    const out = {},
      dirs = ['F', 'B', 'FB'];
    const number = v => typeof v === 'number' && Number.isFinite(v) && v >= 0 && v <= 100000;
    if (p.dir != null) {
      if (!dirs.includes(p.dir)) throw new TypeError('airway-direction');
      out.dir = p.dir;
    }
    for (const field of ['levelDirections', 'directionFloors', 'directionBands']) {
      const value = p[field];
      if (value == null) continue;
      if (!out.dir || typeof value !== 'object' || Array.isArray(value) || !Object.keys(value).length)
        throw new TypeError('airway-direction');
      out[field] = {};
      for (const [direction, item] of Object.entries(value)) {
        if (!['F', 'B'].includes(direction) || !out.dir.includes(direction)) throw new TypeError('airway-direction');
        if (field === 'levelDirections') {
          if (!Array.isArray(item) || !item.length || item.length > 2 || !item.every(v => ['odd', 'even'].includes(v)))
            throw new TypeError('airway-direction');
          out[field][direction] = [...item];
        } else if (field === 'directionFloors') {
          if (!number(item)) throw new TypeError('airway-direction');
          out[field][direction] = item;
        } else {
          if (!item || typeof item !== 'object' || Array.isArray(item) ||
            !['lower', 'upper'].some(k => Object.hasOwn(item, k)) ||
            Object.keys(item).some(k => !['lower', 'upper', 'lowerExclusive', 'upperExclusive'].includes(k)) || ['lower', 'upper'].some(
              k => Object.hasOwn(item, k) && !number(item[k])) || ['lowerExclusive', 'upperExclusive'].some(k => Object.hasOwn(item, k) &&
              typeof item[k] !== 'boolean') ||
            (item.lower ?? 0) > (item.upper ?? 100000)) throw new TypeError('airway-direction');
          out[field][direction] = {
            ...item
          };
        }
      }
      if (field === 'levelDirections' && [...out.dir].some(d => !Object.hasOwn(value, d)))
        throw new TypeError('airway-direction');
    }
    return out;
  }

  /** Lit un GeoJSON (FeatureCollection ou Feature) : export openAIP (espaces, aérodromes, balises, points VFR), MTR et zones
   *  FAA ADDS, sinon polygones à propriétés courantes ; name (nom du fichier) distingue la source openaip / geojson. */
  function geojson(obj, name = '') {
    const out = {
      airspaces: [],
      aero: {
        aerodromes: [],
        navaids: [],
        points: [],
        airways: [],
        obstacles: [],
        vrp: []
      },
      obstacleMax: {}
    };
    const feats = obj?.type === 'FeatureCollection' ? obj.features || [] : obj?.type === 'Feature' ? [obj] : [];
    const src = /openaip|_asp|_apt|_nav|_rpp/i.test(name) ? 'openaip' : 'geojson';
    for (const f of feats) {
      const p = f.properties || {},
        g = f.geometry;
      // points désignés et tronçons de route de l'eAIP d'Irlande (tools/airnav_eaip.py) : `sog: 'point'` (Point) et `sog: 'airway'` (LineString de deux positions)
      if (p.sog === 'point' && pointOf(g) && typeof p.id === 'string' && p.id) {
        const [lat, lon] = pointOf(g);
        out.aero.points.push({
          id: p.id,
          type: 'ICAO',
          lat,
          lon,
          // SOG-0417 : (un `remarks` qui n'est pas un texte est ignoré, jamais converti ; 400 signes suffisent : les lecteurs Python bornent à 200) un point que la source dit à la limite d'une FIR (« LISBOA / SANTA MARIA FIR BDRY ») porte `lim: 'fir'` : un drapeau d'un vocabulaire fermé, JAMAIS le texte de la remarque ; le moteur de route en fait une porte de la traversée de l'océan
          ...(typeof p.remarks === 'string' && /\bFIR\s*BDRY\b/i.test(p.remarks.slice(0, 400)) ? {
            lim: 'fir'
          } : {})
        });
        continue;
      }
      if (p.sog === 'airway' && g?.type === 'LineString' && g.coordinates?.length === 2 && typeof p.route === 'string') {
        const [
          [x1, y1],
          [x2, y2]
        ] = g.coordinates,
          lim = v => v === 'UNL' ? Infinity : Number.isFinite(+v) && v !== null ? +v : null;
        out.aero.airways.push({
          route: p.route,
          a: {
            id: String(p.a || ''),
            lat: y1,
            lon: x1
          },
          b: {
            id: String(p.b || ''),
            lat: y2,
            lon: x2
          },
          lower: lim(p.lower),
          upper: lim(p.upper),
          ...airwayPermissions(p),
          nm: Number.isFinite(+p.nm) ? +p.nm : +(distM([y1, x1], [y2, x2]) / NM).toFixed(1)
        });
        continue;
      }
      // openAIP (identifiant _id, limites en objets, codes numériques)
      if (p._id && (p.upperLimit || p.icaoCode !== undefined || p.trafficType !== undefined || p.identifier !== undefined || p
          .compulsory !== undefined || typeof p.type === 'number')) {
        if (p.upperLimit && ringsOf(g).length) {
          const type = OA_ASP[p.type] || 'OTHER',
            cls = OA_CLASS[p.icaoClass] || '';
          // An unspecified kind does not erase an explicitly controlled class.
          // Keep the published OTHER kind; no name or country guesses CTR/CTA/TMA.
          const controlledOther = p.type === 0 && Number.isInteger(p.icaoClass) && /^[A-E]$/.test(cls);
          if (!KEEP.has(type) && !controlledOther) continue;
          const upper = oaLimit(p.upperLimit);
          out.airspaces.push(zone('openaip', {
            type,
            cls,
            name: p.name,
            key: p.name,
            upper,
            ...classECap(cls, upper, p.country),
            lower: oaLimit(p.lowerLimit),
            act: p.byNotam ? 'NOTAM' : p.onRequest || p.onDemand ? 'sur demande' : activable(type) ? 'activable' : '',
            hours: openAipHours(
              p
            ), // SOG-0462 : seulement ce qu'openAIP publie (jamais le « 00:00-00:00 » par défaut) ; ses remarques sont communautaires (`src` dit « openaip »)
            rem: textLines(p.remarks),
            rings: ringsOf(g)
          }));
        } else if (pointOf(g) && (p.icaoCode !== undefined || p.trafficType !== undefined)) {
          const [lat, lon] = pointOf(g);
          out.aero.aerodromes.push({
            id: p.icaoCode || p.name,
            icao: p.icaoCode || '',
            name: p.name,
            type: [4, 7].includes(p.type) ? 'HP' : p.type === 5 ? 'MIL' : 'AD',
            ...(natureOfType(p.type) ? {
              nature: natureOfType(p.type)
            } : {}),
            lat,
            lon,
            elev: p.elevation ? Math.round(toFt(p.elevation.value, p.elevation.unit === 0 ? 'M' : 'FT')) : null,
            public: !p.private,
            // déclinaison magnétique du terrain (° positifs à l'est, comme valMagVar du SIA) et pistes (bearing, hardLen, water, runways)
            ...(Number.isFinite(p.magneticDeclination) ? {
              magVar: p.magneticDeclination
            } : {}),
            ...oaRunways(p)
          });
        } else if (pointOf(g) && p.identifier !== undefined) {
          const [lat, lon] = pointOf(g),
            n = {
              kind: OA_NAV[p.type] || 'VOR',
              id: p.identifier,
              name: p.name,
              freq: p.frequency ? String(p.frequency.value) : '',
              lat,
              lon
            };
          if ([4, 7].includes(p.type)) n.dme = true;
          if ([5, 8].includes(p.type)) n.dme = n.tacan = true;
          if (p.channel) n.channel = p.channel;
          out.aero.navaids.push(n);
        } else if (pointOf(g) && p.compulsory !== undefined) {
          const [lat, lon] = pointOf(g);
          out.aero.vrp.push({
            id: p.name,
            name: p.name,
            lat,
            lon
          });
        }
        continue;
      }
      // FAA ADDS — routes d'entraînement militaire (MTR) : segments en couloirs (largeurs en NM)
      if (p.IDENT !== undefined && (p.WIDTHLEFT !== undefined || p.MTR_TYPE !== undefined) && linesOf(g).length) {
        const kind = {
          0: 'IR',
          1: 'VR',
          2: 'SR'
        } [p.MTR_TYPE] || p.ROUTETYPE || '';
        for (const l of linesOf(g)) out.airspaces.push(zone('geojson', {
          type: 'MTR',
          name: `${kind}${p.IDENT}`.trim(),
          key: `${kind}${p.IDENT}|${p.OBJECTID ?? ''}`,
          upper: limit(p.UPPER_VAL, p.UPPER_UOM, p.UPPER_CODE === 'ALT' ? 'MSL' : p.UPPER_CODE),
          lower: limit(p.LOWER_VAL, p.LOWER_UOM, p.LOWER_CODE === 'HEI' ? 'SFC' : p.LOWER_CODE),
          act: 'activable',
          rings: [corridor(l, (+p.WIDTHLEFT || 4) * NM, (+p.WIDTHRIGHT || 4) * NM)]
        }));
        continue;
      }
      const rings = ringsOf(g);
      if (rings.length) {
        // FAA ADDS (Special Use Airspace : TYPE_CODE ; Class Airspace : CLASS, LOCAL_TYPE), sinon propriétés courantes
        const faaClass = p.LOCAL_TYPE !== undefined && p.CLASS ? String(p.CLASS) : '';
        let type = normType(p.TYPE_CODE || (faaClass ? (/CLASS_[BCD]/.test(p.LOCAL_TYPE) ? 'CTR' : 'CTA') : '') || pick(p, 'type',
          'category', 'kind', 'airspace_type') || 'OTHER');
        if (/^CLASS_?[A-G]$/.test(type)) type = 'CTA';
        if (!KEEP.has(type)) continue;
        const cls = faaClass || String(pick(p, 'class', 'icaoClass', 'airspace_class') || '').replace(/^CLASS_?/i, ''),
          upper = p.UPPER_VAL !== undefined ? limit(p.UPPER_VAL, p.UPPER_UOM, p.UPPER_CODE) : publishedLimit(pick(p, 'upper',
            'upperLimit',
            'ceiling', 'top') || '');
        out.airspaces.push(zone(src, {
          type,
          cls,
          name: pick(p, 'name', 'NAME', 'designator', 'ident', 'id'),
          key: pick(p, 'designator', 'ident', 'GLOBAL_ID', 'id', 'name'),
          upper,
          ...(faaClass ? classECap(cls, upper, 'US') : {}), // Class Airspace de la FAA : les États-Unis
          lower: p.LOWER_VAL !== undefined ? limit(p.LOWER_VAL, p.LOWER_UOM, p.LOWER_CODE) : publishedLimit(pick(p, 'lower',
            'lowerLimit',
            'floor', 'bottom') || ''),
          act: /NOTAM/i.test(p.TIMESOFUSE || '') ? 'NOTAM' : activable(type) ? 'activable' : '',
          info: p.TIMESOFUSE ? String(p.TIMESOFUSE) : '',
          admin: p.CONT_AGENT || '',
          // SOG-0462 : les horaires publiés (FAA et NAV CANADA : TIMESOFUSE, « CONTINUOUS », « INTERMITTENT BY NOTAM ») ; `info` reste (les fenêtres de la carte le lisent)
          hours: textLines(p.TIMESOFUSE),
          // SOG-0783 : les remarques du fichier (NAV CANADA, UK Mil : contour approché, plafond fixé par NOTAM, nature de la zone) entrent dans la base ; un `remarks` qui n'est pas un texte est ignoré, jamais converti
          rem: typeof p.remarks === 'string' ? textLines(p.remarks.slice(0, 4800)) : [],
          rings
        }));
      }
    }
    return out;
  }

  // ---------------------------------------------------------------- OpenAir
  /** Coordonnée OpenAir « 51:30:00 N 000:10:00 W » (ou degrés décimaux) → [lat, lon]. */
  function oaCoord(s) {
    const m = /(\d+(?::\d+(?::\d+(?:\.\d+)?)?)?(?:\.\d+)?)\s*([NS])\s*,?\s*(\d+(?::\d+(?::\d+(?:\.\d+)?)?)?(?:\.\d+)?)\s*([EW])/i.exec(s);
    if (!m) return null;
    const dms = t => t.split(':').reduce((a, v, i) => a + +v / 60 ** i, 0);
    return [dms(m[1]) * (/S/i.test(m[2]) ? -1 : 1), dms(m[3]) * (/W/i.test(m[4]) ? -1 : 1)];
  }
  const OPENAIR_TYPES = {
    R: 'R',
    Q: 'D',
    P: 'P',
    CTR: 'CTR',
    TMA: 'TMA',
    CTA: 'CTA',
    A: 'CTA',
    B: 'CTA',
    C: 'CTA',
    D: 'CTA',
    E: 'CTA',
    F: 'CTA',
    G: 'CTA',
    TMZ: 'TMZ',
    RMZ: 'RMZ',
    ATZ: 'ATZ',
    MATZ: 'MATZ',
    TRA: 'TRA',
    TSA: 'TSA',
    MOA: 'MOA'
  };
  // classes sans intérêt pour les cartes de mission : A (espaces supérieurs et océaniques), E, F, G ; W (fenêtre d'onde)
  const OPENAIR_SKIP = new Set(['A', 'E', 'F', 'G', 'W', 'GP', 'GSEC']);
  /** Limite OpenAir (« FL95 », « 1500ft AMSL », « 300 m AGL », « GND », « UNLTD ») au format de la base ; texte brut si
   *  non reconnue. */
  const oaLim = s => {
    const t = String(s || '').trim().toUpperCase();
    if (!t) return '';
    if (/UNL/.test(t)) return 'UNL';
    if (/^(GND|SFC|0)$/.test(t)) return 'SFC';
    const fl = /FL\s*(\d+)/.exec(t);
    if (fl) return 'FL ' + +fl[1];
    // l'unité est un mot entier : le M de « MSL » (« 3000MSL », « 3000 MSL », espaces d'X-Plane) n'est pas des mètres
    const n = /(\d+(?:\.\d+)?)\s*(M(?![A-Z])|FT|F(?![A-Z]))?\s*(AGL|GND|SFC|ASFC|AMSL|MSL)?/.exec(t);
    return n ? limit(n[1], n[2] === 'M' ? 'M' : 'FT', /AGL|GND|SFC|ASFC/.test(n[3] || '') ? 'SFC' : 'MSL') : t;
  };

  /** Espaces d'un texte OpenAir (AC, AN, AH, AL, DP, V X= / D=, DC, DA, DB) au modèle de la base, marqués src ; classes
   *  de OPENAIR_SKIP et types hors KEEP écartés. */
  function openair(txt, src = 'openair') {
    const out = [];
    let cur = null,
      center = null,
      cw = true;
    /** Termine l'espace en cours (ajouté s'il a au moins 3 sommets et un type gardé) et remet centre et sens à zéro. */
    const flush = () => {
      if (cur?.ring.length > 2 && !OPENAIR_SKIP.has(cur.ac)) {
        const type = OPENAIR_TYPES[cur.ac] || normType(cur.ac);
        if (KEEP.has(type)) out.push(zone(src, {
          type,
          cls: /^[A-G]$/.test(cur.ac) ? cur.ac : cur.cls || '',
          name: cur.an,
          key: cur.an,
          upper: oaLim(cur.ah),
          lower: oaLim(cur.al),
          act: activable(type) ? 'activable' : '',
          rings: [cur.ring]
        }));
      }
      cur = null;
      center = null;
      cw = true;
    };
    for (const raw of txt.split(/\r?\n/)) {
      const line = raw.replace(/\*.*$/, '').trim();
      if (!line) continue;
      const [cmd, ...rest] = line.split(/\s+/),
        arg = rest.join(' ');
      switch (cmd.toUpperCase()) {
        case 'AC':
          flush();
          cur = {
            ac: arg.toUpperCase(),
            an: '',
            ah: '',
            al: '',
            ring: []
          };
          break;
        case 'AY':
          if (cur) cur.ac = arg.toUpperCase();
          break;
        case 'AN':
          if (cur) cur.an = arg;
          break;
        case 'AH':
          if (cur) cur.ah = arg;
          break;
        case 'AL':
          if (cur) cur.al = arg;
          break;
        case 'DP': {
          const c = oaCoord(arg);
          if (cur && c) cur.ring.push(c);
          break;
        }
        case 'V': {
          const [k, v] = arg.split('=').map(s => s.trim());
          if (/^X$/i.test(k)) center = oaCoord(v);
          else if (/^D$/i.test(k)) cw = v !== '-';
          break;
        }
        case 'DC':
          if (cur && center) cur.ring.push(...circle(center, +arg * NM));
          break;
        case 'DA': {
          const [r, a, b] = arg.split(',').map(Number);
          if (cur && center) cur.ring.push(...arc(center, r * NM, a, b, cw));
          break;
        }
        case 'DB': {
          const [p1, p2] = arg.split(',').map(oaCoord);
          if (cur && center && p1 && p2) cur.ring.push(...arc(center, distM(center, p1), bearing(center, p1), bearing(center, p2), cw));
          break;
        }
      }
    }
    flush();
    return out;
  }

  // ---------------------------------------------------------------- X-Plane (earth_*.dat)
  /** Lignes de données d'un fichier X-Plane (en-tête « I » / « A », ligne de version, « 99 » final). */
  const datLines = t => t.split(/\r?\n/).slice(2).map(l => l.trim()).filter(l => l && l !== '99');

  /** Lit un fichier de navigation X-Plane selon son nom (earth_nav, earth_fix, earth_awy, earth_mora.dat) : { aero { navaids,
   *  points, airways sans coordonnées (resolveAirways) }, moraCells } ; autre nom : résultat vide. */
  function xplane(name, txt) {
    const out = {
      aero: {
        navaids: [],
        points: [],
        airways: []
      },
      moraCells: []
    };
    const n = name.toLowerCase();
    if (n === 'earth_nav.dat') {
      // code lat lon élév fréq portée (variation | biais) ident terrain région nom…
      const dme = new Map;
      for (const l of datLines(txt)) {
        const f = l.split(/\s+/),
          code = +f[0];
        if (![2, 3, 12, 13].includes(code)) continue;
        const lat = +f[1],
          lon = +f[2],
          freq = code === 2 ? String(+f[4]) : (+f[4] / 100).toFixed(2),
          id = f[7],
          nm = f.slice(10).join(' ');
        if (code === 12) {
          dme.set(id + '|' + freq, /TACAN|VORTAC/i.test(nm));
          continue;
        }
        out.aero.navaids.push({
          kind: code === 2 ? 'NDB' : code === 13 ? (/TACAN/i.test(nm) ? 'TACAN' : 'DME') : 'VOR',
          id,
          name: nm.replace(/\s+(VOR|VORTAC|VOR\/DME|VOR-DME|NDB|DME|TACAN|NDB\/DME)$/i, ''),
          freq,
          lat,
          lon
        });
      }
      for (const v of out.aero.navaids)
        if (v.kind === 'VOR' && dme.has(v.id + '|' + v.freq)) {
          v.dme = true;
          if (dme.get(v.id + '|' + v.freq)) v.tacan = true;
        }
    } else if (n === 'earth_fix.dat') {
      // lat lon ident terrain région [type]
      for (const l of datLines(txt)) {
        const f = l.split(/\s+/);
        if (f.length >= 3 && Number.isFinite(+f[0])) out.aero.points.push({
          id: f[2],
          type: f[3] === 'ENRT' ? 'ICAO' : 'TERMINAL',
          lat: +f[0],
          lon: +f[1]
        });
      }
    } else if (n === 'earth_awy.dat') {
      // ident1 région1 type1 ident2 région2 type2 sens niveau base sommet nom(s) — coordonnées prises dans les points et
      // balises déjà lus (resolve)
      for (const l of datLines(txt)) {
        const f = l.split(/\s+/);
        if (f.length < 10) continue;
        out.aero.airways.push({
          route: f[10] || '',
          a: {
            id: f[0],
            region: f[1]
          },
          b: {
            id: f[3],
            region: f[4]
          },
          lower: +f[8] * 100,
          upper: +f[9] * 100,
          nm: 0,
          ...({
            F: {
              dir: 'F'
            },
            B: {
              dir: 'B'
            },
            N: {
              dir: 'FB'
            }
          })[f[6]] // sens (SOG-0078) : N sans restriction, F de la première à la seconde extrémité, B l'inverse
        });
      }
    } else if (n === 'earth_mora.dat') {
      // « +45 -030 010 012 … » : latitude du bord sud, longitude du bord ouest de la première case, puis 30 valeurs en
      // centaines de pieds, une par case d'un degré vers l'est (format XP1150, grille ARINC 424) ; 000 ou UNK : inconnu
      for (const l of datLines(txt)) {
        const f = l.split(/\s+/);
        if (f.length < 3 || !/^[+-]?\d+$/.test(f[0]) || !/^[+-]?\d+$/.test(f[1])) continue;
        const lat = +f[0],
          lon0 = +f[1];
        f.slice(2).forEach((v, i) => {
          const h = /^\d+$/.test(v) ? +v : 0;
          if (!h) return;
          out.moraCells.push({
            lat: lat + .5,
            lon: ((lon0 + i + 180) % 360) - 180 + .5,
            mora: `${Math.floor(h / 10)}${'⁰¹²³⁴⁵⁶⁷⁸⁹' [h % 10]}`,
            moraFt: h * 100,
            latStep: 1,
            lonStep: 1,
            src: 'xplane' // reconnue par « MORA d'X-Plane → mora.csv » (Paramètres › Maintenance)
          });
        });
      }
    }
    return out;
  }
  /** Extrémités des voies X-Plane : coordonnées prises dans les points et balises (même identifiant, le plus proche du
   *  tronçon précédent quand il y en a plusieurs). */
  function resolveAirways(airways, points, navaids) {
    const at = new Map;
    for (const p of [...points, ...navaids]) {
      const k = p.id;
      if (!at.has(k)) at.set(k, []);
      at.get(k).push(p);
    }
    const out = [];
    for (const w of airways) {
      const A = at.get(w.a.id),
        B = at.get(w.b.id);
      if (!A || !B) continue;
      let best = null;
      for (const a of A)
        for (const b of B) {
          const d = distM([a.lat, a.lon], [b.lat, b.lon]);
          if (!best || d < best.d) best = {
            a,
            b,
            d
          };
        }
      if (best.d > 1000 * NM) continue;
      out.push({
        route: w.route,
        a: {
          id: w.a.id,
          lat: best.a.lat,
          lon: best.a.lon
        },
        b: {
          id: w.b.id,
          lat: best.b.lat,
          lon: best.b.lon
        },
        lower: w.lower,
        upper: w.upper,
        ...airwayPermissions(w),
        nm: +(best.d / NM).toFixed(1)
      });
    }
    return out;
  }

  // ---------------------------------------------------------------- fusion avec la base SIA
  /** Ajoute à la base les données d'une source (part : { airspaces, aero, obstacleMax, moraCells }) sans doublons :
   *  un espace de même type et même nom déjà présent (SIA d'abord) est gardé ; un aérodrome de même indicatif ; une
   *  balise ou un point de même identifiant à moins de 2 NM ; obstacles et MORA : seulement les cases encore vides.
   *  Un polygone sans genre (openAIP « OTHER » de classe A à E) de même contour, même plancher et classe compatible qu'un
   *  espace contrôlé nommé est son doublon, quel que soit l'ordre de lecture : le genre nommé reste. */
  const FAMILY = {
    CTA: 'C',
    TMA: 'C',
    TRA: 'T',
    TSA: 'T',
    W: 'D',
    A: 'D'
  };
  /** Cadre [latMin, lonMin, latMax, lonMax] du premier anneau d'un espace ; null s'il n'en a pas. */
  const bbox = a => {
    let b = null;
    for (const [la, lo] of a.rings?.[0] || []) b = b ? [Math.min(b[0], la), Math.min(b[1], lo), Math.max(b[2], la), Math.max(b[3],
      lo)] : [la, lo, la, lo];
    return b;
  };
  /** Polygone d'openAIP au genre non publié (« OTHER ») et de classe contrôlée. Il n'a pas de famille de type : ses doublons se jugent à part. */
  const untyped = a => a.type === 'OTHER' && /^[A-E]$/.test(a.cls || '');
  /** Plancher d'un espace tel que la base l'écrit, pour séparer les tranches empilées sur un même contour. */
  const floorOf = a => String(a.lower || '').trim().toUpperCase();
  /** Espace contrôlé au genre NOMMÉ : CTR, CTA, TMA et MCTR (avec ou sans classe), ATZ de classe A à E. */
  const namedControl = a => /^(CTR|CTA|TMA|MCTR)$/.test(a.type) && (!a.cls || /^[A-E]$/.test(a.cls)) || a.type === 'ATZ' && /^[A-E]$/
    .test(a.cls || '');
  /** Vrai si l'espace nommé n et le polygone sans genre u ont des classes compatibles (la même, ou aucune du côté nommé). */
  const sameAir = (n, u) => !n.cls || n.cls === u.cls;
  /** Famille d'emprise d'un espace : celle de son type ; un polygone sans genre ne se compare qu'à ceux de même classe et même plancher. */
  const familyOf = a => untyped(a) ? `OTHER|${a.cls}|${floorOf(a)}` : FAMILY[a.type] || a.type;
  /** Clé de nom d'un espace : type et nom ; pour un polygone sans genre, aussi la classe et le plancher. */
  const nameKey = a => `${a.type}|${String(a.name).toUpperCase()}${untyped(a) ? `|${a.cls}|${floorOf(a)}` : ''}`;
  /** Index des emprises par famille (keyOf) et case de 0,1° de leur centre : deux espaces d'une même famille dont les cadres ont leurs
   *  quatre bords à moins de 0,05° ont le même contour, quel que soit leur nom (le SIA et X-Plane ne nomment pas les zones de la même
   *  façon). */
  function shapeIndex(list, keyOf = familyOf) {
    const grid = new Map;
    const key = (f, la, lo) => `${f}|${la}|${lo}`;
    /** Range le cadre de l'espace a dans la case de sa famille et de son centre. */
    const add = a => {
      const b = bbox(a);
      if (!b) return;
      const k = key(keyOf(a), Math.round((b[0] + b[2]) * 5), Math.round((b[1] + b[3]) * 5));
      (grid.get(k) || grid.set(k, []).get(k)).push([b, a]);
    };
    /** Les espaces rangés de même famille et de même contour que a, cherchés dans la case de son centre et les voisines. */
    const same = a => {
      const b = bbox(a),
        out = [];
      if (!b) return out;
      const f = keyOf(a),
        la = Math.round((b[0] + b[2]) * 5),
        lo = Math.round((b[1] + b[3]) * 5);
      for (let i = -1; i <= 1; i++)
        for (let j = -1; j <= 1; j++)
          for (const [q, o] of grid.get(key(f, la + i, lo + j)) || [])
            if (Math.abs(q[0] - b[0]) < .05 && Math.abs(q[1] - b[1]) < .05 && Math.abs(q[2] - b[2]) < .05 && Math.abs(q[3] - b[3]) <
              .05) out.push(o);
      return out;
    };
    list.forEach(add);
    return {
      add,
      same,
      has: a => same(a).length > 0
    };
  }

  /** Code d'un point de report VFR comparé sans casse ni espaces (« Qt-n » → « QT-N »). */
  const vrpCode = id => String(id ?? '').toUpperCase().replace(/\s+/g, '');
  /** Code nu d'un point de report VFR : sans le préfixe du terrain du SIA (« QT-N » → « N ») ni le « H- » des hélistations
   *  (« HM-H-EH » → « EH »). Un identifiant sans préfixe (« N », openAIP) est rendu tel quel. */
  const vrpBareCode = id => vrpCode(id).replace(/^[A-Z0-9]{2}-(?:H-)?/, '');
  /** Rayon (NM) dans lequel un point de report d'une autre source est le même point que celui du SIA : les positions diffèrent
   *  de quelques mètres (5 décimales contre 6) ; deux terrains voisins qui ont le même code (« QT-N », « AQ-N ») sont à
   *  plusieurs milles l'un de l'autre. */
  const VRP_TWIN_NM = .5;
  /** Vrai si a et b (lat, lon) sont à au plus nm milles marins l'un de l'autre. */
  const within = (a, b, nm) => Math.hypot((a.lat - b.lat) * 60, (a.lon - b.lon) * 60 * Math.cos(a.lat * Math.PI / 180)) <= nm;

  /** SOG-0466 (lot 1) : deux hélistations de sources différentes sont la MÊME quand elles sont de genre HP et à moins de 100 m, ou à moins de 300 m avec le même nom normalisé (sans accents ni ponctuation, majuscules) ; sinon elles restent deux (un toit d'hôpital et une aire au sol voisins). Celle qui a un CODE (« LF418 » du SIA : un code de liste, pas un OACI) le garde ; le nom de l'autre va dans `aka`, sa source dans `also`. */
  const HELI_SAME_M = 100,
    HELI_NAMED_M = 300,
    HELI_CODE = /^(?:[A-Z]{2}\d{3}|[A-Z]{4})$/;
  const heliName = s => String(s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toUpperCase().replace(/[^A-Z0-9]+/g, ' ').trim();
  const heliMeters = (a, b) => Math.hypot((a.lat - b.lat) * 111195, (a.lon - b.lon) * 111195 * Math.cos(a.lat * Math.PI / 180));
  /** L'hélistation de `list` qui est la même que `a` (la plus proche qui répond à la règle), ou null ; `want` : 'coded' ou 'uncoded' (celles de la liste qui ont, ou n'ont pas, un code). */
  function sameHeliport(list, a, want) {
    let best = null,
      bd = Infinity;
    for (const b of list) {
      if (b.type !== 'HP' || HELI_CODE.test(String(b.id || '')) !== (want === 'coded')) continue;
      const d = heliMeters(a, b);
      if ((d < HELI_SAME_M || d < HELI_NAMED_M && heliName(a.name) === heliName(b.name)) && d < bd) {
        best = b;
        bd = d;
      }
    }
    return best;
  }
  /** Ajoute à `keep` le nom (`aka`, 3 au plus, 80 signes) et la source (`also`) de `other` ; la position et les champs vides de `keep` sont complétés. */
  function absorbHeliport(keep, other, src) {
    if (heliName(other.name) && heliName(other.name) !== heliName(keep.name)) {
      const aka = keep.aka ||= [];
      if (aka.length < 3 && !aka.includes(String(other.name).slice(0, 80))) aka.push(String(other.name).slice(0, 80));
    }
    const also = keep.also ||= [];
    if (src && !also.includes(src)) also.push(src);
    if (keep.elev == null && other.elev != null) keep.elev = other.elev;
  }

  // Les VOIES (22 déc. 2026, l'ergonome) : l'union des segments, jamais la concaténation. Trois genres de source : `xml` (le SIA, AIXM 5.1, GeoJSON :
  // les primaires), `html` (les pages du SIA, primaire elle aussi mais lue après), `secondary` (openAIP, X-Plane). La clé d'un segment est (zone, nom,
  // paire d'extrémités NON ordonnée). Le primaire XML garde l'identité ; le HTML ajoute les segments et les attributs absents ; un secondaire n'ajoute
  // rien à un nom qu'un primaire donne (dans cette zone) ; même segment d'une autre source avec un attribut différent : le premier lu l'emporte, le
  // plus haut genre l'emporte, et l'écart est COMPTÉ (`log.airways.conflicts`, au Journal). Chaque segment garde sa source (`src`, puis `also`) ;
  // un segment que le HTML seul donne porte `verify: true` (« en cours – à vérifier »). Une source ne se fusionne jamais avec elle-même (les
  // tranches d'une même voie par niveau restent toutes).
  const AIRWAY_ATTRS = ['lower', 'upper', 'dir'];
  const sourceKind = src => src === 'html' || src === 'sia_eaip_html' ? 'html' : src === 'openaip' || src === 'xplane' ? 'secondary' :
    'xml';
  const KIND_RANK = {
    xml: 0,
    html: 1,
    secondary: 2
  };
  const wayEnds = w => [String(w.a?.id ?? ''), String(w.b?.id ?? '')].sort().join('>');
  const AIRWAY_INDEX =
    new WeakMap; // l'index par (zone, nom) d'une liste de voies : refait seulement si la liste a changé hors de cette fusion
  /** Fusionne les segments `incoming` de la source `src` dans `list` (renvoyée, neuve si des segments sont retirés) ; `zoneOf(w)` : la zone d'un segment ; `log` : { added, same, conflicts, dropped }. */
  function mergeAirways(list, incoming, src, zoneOf, log) {
    const kind = sourceKind(src),
      rank = KIND_RANK[kind],
      zone = w => (zoneOf && zoneOf(w)) || '',
      nameKey = w => `${zone(w)}|${w.route}`;
    const cached = AIRWAY_INDEX.get(list),
      fresh = !(cached && cached.len === list.length && cached.zoneOf === zoneOf),
      byName = fresh ? new Map : cached.byName;
    const entry = k => byName.get(k) || byName.set(k, {
      rank: 9,
      segs: new Map
    }).get(k);
    const put = w => {
      const e = entry(nameKey(w)),
        r = KIND_RANK[sourceKind(w.src)] ?? 0;
      e.rank = Math.min(e.rank, r);
      const k = wayEnds(w);
      (e.segs.get(k) || e.segs.set(k, []).get(k)).push(w);
    };
    if (fresh)
      for (const w of list) put(w);
    const drop = new Set,
      count = log || {};
    for (const w of incoming) {
      const e = entry(nameKey(w));
      if (rank === 2 && e.rank < 2) {
        count.dropped = (count.dropped || 0) + 1;
        continue;
      }
      if (rank < 2 && e.rank === 2) { // un primaire arrive sur un nom que seuls des secondaires donnaient : ils s'effacent
        for (const group of e.segs.values())
          for (const x of group) drop.add(x);
        e.segs.clear();
        e.rank = 9;
      }
      const twin = (e.segs.get(wayEnds(w)) || []).find(x => x.src !== src && !(x.also || []).includes(src));
      if (twin) {
        const mine = KIND_RANK[sourceKind(twin.src)] ?? 0;
        let differ = false;
        for (const a of AIRWAY_ATTRS) {
          const v = w[a],
            u = twin[a];
          if (v === undefined || v === null) continue;
          if (u === undefined || u === null) {
            twin[a] = v;
            continue;
          }
          if (u !== v) {
            differ = true;
            if (rank < mine) twin[a] = v;
          }
        }
        if (differ) count.conflicts = (count.conflicts || 0) + 1;
        if (rank < mine) {
          twin.also = [...(twin.also || []), twin.src].slice(0, 3);
          twin.src = src;
        } else if (!(twin.also ||= []).includes(src) && twin.also.length < 3) twin.also.push(src);
        if (rank < 2 && twin.verify && kind === 'xml') delete twin.verify; // le XML confirme ce que le HTML seul donnait
        count.same = (count.same || 0) + 1;
        continue;
      }
      w.src = src;
      if (kind === 'html') w.verify = true; // « en cours – à vérifier » tant qu'aucun XML ne le confirme
      put(w);
      list.push(w);
      count.added = (count.added || 0) + 1;
    }
    if (drop.size) {
      count.dropped = (count.dropped || 0) + drop.size;
      return list.filter(w => !drop.has(w)); // une liste neuve : son index se refera
    }
    AIRWAY_INDEX.set(list, {
      len: list.length,
      zoneOf,
      byName
    });
    return list;
  }
  /** Fusionne part dans base (modifiée en place et renvoyée) selon les règles anti-doublons décrites au-dessus de FAMILY ;
   *  `opts` : { src (id de la source de `part`, « sia » par défaut), zoneOf (la zone d'un segment), log (reçoit `airways` : { added, same, conflicts, dropped }) } ;
   *  les MTR sont toujours ajoutées, les voies s'unissent (mergeAirways), obstacles ajoutés sans contrôle. Points de report VFR d'une autre source
   *  (openAIP : id = nom = code) : écartés quand la liste a déjà le même point sous son identifiant préfixé du SIA (même code
   *  nu à moins de 0,5 NM) — le SIA, lu en premier, garde son identifiant, sa description et sa position à 6 décimales.
   *  Authority of the SIA (23 Dec 2026): an openAIP aerodrome whose ICAO code the SIA already publishes is dropped whole, so a SIA aerodrome never inherits a `nature` from openAIP, `ferme` included (case K2801). */
  function merge(base, part, opts = {}) {
    base.airspaces ||= [];
    const seenZ = new Set(base.airspaces.map(nameKey)),
      shapes = shapeIndex(base.airspaces),
      named = shapeIndex(base.airspaces.filter(namedControl), floorOf),
      loose = shapeIndex(base.airspaces.filter(untyped), floorOf),
      replaced = new Set; // les polygones sans genre qu'un espace nommé, lu après eux, remplace
    for (const a of part.airspaces || []) {
      const k = nameKey(a);
      if (a.type !== 'MTR' && (seenZ.has(k) || shapes.has(a))) continue;
      if (untyped(a) && named.same(a).some(n => sameAir(n, a))) continue;
      if (namedControl(a))
        for (const u of loose.same(a))
          if (sameAir(a, u)) replaced.add(u);
      if (!part
        .layered
      ) { // DFS lot 2 (layered) : les espaces d'un même fichier ne se comparent pas entre eux (les gradins d'un TMA ont le même contour, d'autres planchers) ; seulement à ceux d'avant
        seenZ.add(k);
        shapes.add(a);
        if (namedControl(a)) named.add(a);
        else if (untyped(a)) loose.add(a);
      }
      base.airspaces.push(a);
    }
    if (replaced.size) base.airspaces = base.airspaces.filter(a => !replaced.has(a));
    if (part.aero) {
      base.aero ||= {
        aerodromes: [],
        navaids: [],
        points: [],
        airways: [],
        obstacles: [],
        vrp: []
      };
      const near = (list, x) => list.some(y => y.id === x.id && Math.abs(y.lat - x.lat) < .04 && Math.abs(y.lon - x.lon) < .06);
      const icao = new Set((base.aero.aerodromes || []).map(a => a.icao).filter(Boolean));
      const ads = base.aero.aerodromes ||= [];
      for (const a of part.aero.aerodromes || []) {
        if (a.type === 'HP' && !a.icao && !HELI_CODE.test(String(a.id ||
            ''))) { // SOG-0466 : une hélistation sans code (openAIP : id = nom) qui est celle du SIA (LF418…) ne s'ajoute pas
          const twin = sameHeliport(ads, a, 'coded');
          if (twin) {
            absorbHeliport(twin, a, part.src || 'openaip');
            continue;
          }
        } else if (a.type === 'HP' && HELI_CODE.test(String(a.id ||
            ''))) { // le SIA lu APRÈS : il remplace l'hélistation sans code déjà là, et lui prend son nom
          const twin = sameHeliport(ads, a, 'uncoded');
          if (twin) {
            ads.splice(ads.indexOf(twin), 1);
            absorbHeliport(a, twin, 'openaip');
          }
        }
        if (!a.icao || !icao.has(a.icao)) {
          icao.add(a.icao);
          ads.push(a);
        }
      }
      for (const k of ['navaids', 'points', 'vrp']) {
        const list = base.aero[k] ||= [];
        // index par identifiant : la recherche de voisins reste rapide sur des centaines de milliers de points
        const by = new Map;
        for (const y of list)(by.get(y.id) || by.set(y.id, []).get(y.id)).push(y);
        // points de report VFR : le SIA les range sous « <préfixe>-<code> » (« QT-N », « HM-H-EH »), openAIP sous le code
        // seul (« N », nom = code) : même point, deux identifiants. Index par code nu de ce qui est déjà dans la liste.
        const byCode = new Map;
        if (k === 'vrp')
          for (const y of list) {
            const c = vrpBareCode(y.id);
            (byCode.get(c) || byCode.set(c, []).get(c)).push(y);
          }
        for (const x of part.aero[k] || []) {
          const same = by.get(x.id) || [];
          if (near(same, x)) {
            // SOG-0417 : le drapeau « limite de FIR » de la source qui le dit passe au jumeau déjà là
            if (x.lim)
              for (const y of same)
                if (near([y], x)) y.lim ||= x.lim;
            continue;
          }
          if (k === 'vrp' && (byCode.get(vrpCode(x.id)) || []).some(y => within(y, x, VRP_TWIN_NM))) continue;
          list.push(x);
          (by.get(x.id) || by.set(x.id, []).get(x.id)).push(x);
          if (k === 'vrp')(byCode.get(vrpBareCode(x.id)) || byCode.set(vrpBareCode(x.id), []).get(vrpBareCode(x.id))).push(x);
        }
      }
      if (part.aero.airways?.length || opts.log) {
        const log = opts.log ? opts.log.airways ||= {} : null;
        base.aero.airways = mergeAirways(base.aero.airways ||= [], part.aero.airways || [], opts.src || 'sia', opts.zoneOf, log);
      }
      (base.aero.obstacles ||= []).push(...(part.aero.obstacles || []));
    }
    base.obstacleMax ||= {};
    for (const [k, v] of Object.entries(part.obstacleMax || {}))
      if (!(k in base.obstacleMax)) base.obstacleMax[k] = v;
    if (part.moraCells?.length) {
      const have = new Set((base.moraCells || []).map(c => `${Math.floor(c.lat)}|${Math.floor(c.lon)}`));
      base.moraCells = (base.moraCells || []).concat(part.moraCells.filter(c => !have.has(`${Math.floor(c.lat)}|${Math.floor(c.lon)}`)));
    }
    return base;
  }

  window.AeroSources = {
    KEY,
    SOURCES,
    settings,
    save,
    enabled,
    aixm5,
    geojson,
    openair,
    xplane,
    resolveAirways,
    merge,
    sourceKind,
    limit,
    corridor,
    normType,
    activable,
    AERO_NATURE
  };
})();
