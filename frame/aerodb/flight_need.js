// V3 aerodb — « ce qu'un vol demande à la base » (A7, 23 déc. 2026, décision n° 38 (1b) de l'ergonome) : les pays dont un vol a l'UTILITÉ, et l'état de chacun sur ce poste, en CODES FERMÉS (aucun texte d'écran).
// L'utilité d'un pays (la règle de l'utilisateur) : le départ, l'arrivée, un dégagement, ou une route qui le traverse ; rien d'autre. Ce fichier ne construit rien, n'écrit rien, ne lit aucun réseau, n'a ni minuteur ni observateur :
// `need` DÉCIDE (pur) ; le geste (« Ajouter {pays} », le bloc `baseAbsent({ zone })`) reste celui du pilote, un pays à la fois. Jamais de mise à jour en lot, jamais un pays sans utilité, jamais une demande tant qu'un travail tourne.
// Le pays d'un code d'aérodrome vient d'UNE seule fonction, `zonesOfAerodromes` (la liste livrée et la base du poste, via `reference.preview` : jamais un préfixe, jamais une table de pays écrite ici) ;
// le pays d'une route vient des contours des zones du catalogue (`AeroDB.zoneOutlines()`, la terre, simplifiée) : ce qui se peut sans réseau et sans base construite (frame/aerodb/INTEGRATION.md, « The countries of a flight »).
(() => {
  'use strict';
  if (window.AeroDBFlightNeed) return;
  const WHY = Object.freeze(['home', 'dep', 'arr', 'altn', 'route']), // la raison d'un pays, dans l'ordre de priorité
    STATE = Object.freeze(['built', 'stale', 'missing', 'building', 'unbuildable']),
    UNBUILDABLE = Object.freeze(['no-launcher', 'not-covered']),
    UNKNOWN = Object.freeze(['no-zone']),
    ROUTE_REASONS = Object.freeze(['no-route', 'no-contours']),
    // les COUCHES que le vol demande (l'ergonome, 24 déc. 2026 : les noms de LAYERS de tools/scope_rows.py, plus fra-rad ; les pélicandromes sont LIVRÉS avec l'appli (l'utilisateur, 24 déc. 2026) : jamais un besoin) ; la table de règles est `layersOf`
    LAYERS = Object.freeze(['spaces', 'airways', 'procedures', 'ground_vfr', 'fra-rad', 'heliports']),
    TAKE = Object.freeze(['redo', 'not-done',
      'fallback'
    ]), // les états de base/scope qui demandent une prise (current : rien ; none : aucun lecteur, rien à prendre)
    SKIPPED = Object.freeze(['manual',
      'not-personal', 'ead', 'asked'
    ]), // pourquoi une couche à prendre ne part pas d'office : un paquet posé à la main (geste `deposit-file`), la coche d'usage personnel (geste `tick-personal`), l'accès EAD du pilote (`ead` : l'office ne prend JAMAIS l'EAD)
    // `newer` (31 déc. 2026, l'ergonome) : ce que les voies d'une zone disent d'un cycle plus récent que celles qu'elle tient ; `reading` est celui de la PAGE (un travail de la base lit la zone), les autres sont ceux de base/scope (tools/scope_rows.py NEWER, la couche `airways`) ; null : rien à dire
    NEWER = Object.freeze(['reading', 'unknown', 'asked', 'none-found', 'ead', 'by-hand', 'not-personal', 'kept']),
    // `newer` → le motif de `skipped` : une source à déposer à la main, l'accès EAD du pilote, la coche d'usage personnel
    NEWER_SKIP = Object.freeze({
      'by-hand': 'manual',
      ead: 'ead',
      'not-personal': 'not-personal',
      asked: 'asked' // la dernière demande n'a rien rendu de plus récent il y a moins de 24 h (tools/newer_asked.py) : l'office ne redemande pas, un geste passe toujours
    });
  const CODE = /^[A-Z][A-Z0-9]{3}$/,
    ZONE = /^[a-z0-9][a-z0-9_-]{1,11}$/, // un identifiant de zone ne commence jamais par un tiret bas (« __proto__ »)
    DATE = /^\d{4}-\d{2}-\d{2}$/;
  const NOT_A_COUNTRY = new Set([
      'nat'
    ]), // les tracks de l'Atlantique Nord : une zone de la base, pas un pays (base_absent.js l'écarte de même)
    MAX_CODES = 100,
    MAX_ZONES = 60,
    MAX_ALTN = 8,
    MAX_POINTS = 200,
    STEP_NM = 2, // le pas d'échantillonnage de la route
    MIN_SAMPLES =
    3, // un pays n'est traversé que si la route y compte trois échantillons au moins (environ 6 NM : un contour au 1:50 000 000 se trompe de quelques milles)
    MAX_SAMPLES = 20000,
    R_NM = 3440.065,
    // les verbes de la base qui ne font que lire : ils ne tiennent pas la place (tools/regen_jobs.py READ_ONLY), un travail de cette liste n'occupe pas le poste
    READ_VERBS = new Set(['status', 'coverage', 'scope', 'cycle', 'last', 'hosts', 'ead-plan', 'space', 'charts']);
  const call = async f => {
    try {
      return await f();
    } catch {
      return null;
    }
  };
  // « Tenir ma base à jour d'office » (Réglages : la clé `autoBase` de device/settings.json) : UNE définition, celle du cadre (frame/lib/auto_base.js, un module ES : `readAutoBase`) ; `gate.load` est ce que
  // les essais remplacent ; un module qui ne se charge pas, un lecteur absent ou illisible : cochée (l'office ne s'arrête jamais en silence)
  const OWN = typeof document !== 'undefined' && document.currentScript ? document.currentScript.src : '';
  const gate = {
    load: () => import(new URL('../lib/auto_base.js', OWN).href)
  };
  const autoBase = async reader => (await call(async () => (await gate.load()).readAutoBase(reader))) !== false;
  /** LA décision des lectures d'office qui REMPLACENT ce que le poste garde (l'ergonome, 31 déc. 2026 ; une seule fonction pour les procédures et le sol) : `isKept()` dit si l'élément est DÉJÀ gardé (d'un cycle passé) ; vrai quand il l'est ET que « Tenir ma
   *  base à jour d'office » est décochée : la lecture d'office ne part pas. Un élément ABSENT, une case cochée ou illisible, un `isKept` qui échoue : faux (l'office ne s'arrête jamais en silence). */
  const holds = async (isKept, reader) => await call(async () => isKept()) === true && !await autoBase(reader);
  const upper = v => typeof v === 'string' ? v.trim().toUpperCase() : '';
  const icao = v => CODE.test(upper(v)) ? upper(v) : '';
  const freeze = v => {
    if (v && typeof v === 'object' && !Object.isFrozen(v)) {
      Object.freeze(v);
      for (const k in v) freeze(v[k]);
    }
    return v;
  };

  /** Les pays des codes d'aérodromes : { zones: [identifiants de zones du catalogue, sans doublon, triés, 60 au plus], unknown: [codes sans pays, dans l'ordre reçu] }. Codes en majuscules, 100 au plus, doublons ignorés ;
   *  un texte qui n'est pas un code (quatre caractères, une lettre en tête) est écarté, pas répété. Le pays vient de `api.reference.preview` (la liste livrée, la base du poste : la base gagne par code) ; un code que ni l'une
   *  ni l'autre ne connaît, ou dont le pays n'a pas de zone, est inconnu : jamais deviné par un préfixe. Sans réseau, n'écrit rien, ne lève jamais. */
  async function zonesOfAerodromes(api, codes) {
    const list = [...new Set((Array.isArray(codes) ? codes : []).map(icao).filter(Boolean))].slice(0, MAX_CODES),
      zones = new Set(),
      unknown = [];
    await call(() => api?.reference?.ready?.());
    for (const code of list) {
      const p = await call(() => api?.reference?.preview?.(code)),
        zone = p && typeof p.zone === 'string' && ZONE.test(p.zone) && !NOT_A_COUNTRY.has(p.zone) ? p.zone : '';
      if (zone) zones.add(zone);
      else unknown.push(code);
    }
    return {
      zones: [...zones].sort().slice(0, MAX_ZONES),
      unknown
    };
  }

  // ---- la géométrie : la loxodromie d'un direct, la même que frame/lib/geo.js (rhumbAt, rhumbNm : un script classique n'importe pas ce module, le cas K2517 compare les deux copies)
  const mercY = lat => Math.log(Math.tan(Math.PI / 4 + Math.max(-89.9, Math.min(89.9, +lat)) * Math.PI / 360)),
    dLonOf = (a, b) => ((((+b.lon - +a.lon + 180) % 360) + 360) % 360) - 180,
    wrapLon = lon => ((((+lon + 180) % 360) + 360) % 360) - 180;

  function rhumbAt(a, b, f) {
    const dPsi = mercY(b.lat) - mercY(a.lat),
      lat = +a.lat + (+b.lat - +a.lat) * f,
      dl = dLonOf(a, b);
    if (Math.abs(dPsi) < 1e-12) return {
      lat,
      lon: +a.lon + dl * f
    };
    return {
      lat,
      lon: +a.lon + dl * (mercY(lat) - mercY(a.lat)) / dPsi
    };
  }

  function rhumbNm(a, b) {
    const r = Math.PI / 180,
      dPhi = (+b.lat - +a.lat) * r,
      dLam = dLonOf(a, b) * r,
      dPsi = mercY(b.lat) - mercY(a.lat),
      q = Math.abs(dPsi) > 1e-12 ? dPhi / dPsi : Math.cos(+a.lat * r);
    return Math.hypot(dPhi, q * dLam) * R_NM;
  }
  const num = (v, lim) => typeof v === 'number' && Number.isFinite(v) && Math.abs(v) <= lim ? v : null;
  const pos = p => {
    const lat = num(p?.lat, 90),
      lon = num(p?.lon, 540);
    return lat === null || lon === null ? null : {
      lat,
      lon: wrapLon(lon)
    };
  };
  /** La boîte [ouest, sud, est, nord] d'un anneau [[lon, lat], …] ; null quand un sommet n'est pas une paire de nombres (une entrée non fiable : l'anneau est écarté). */
  function boxOf(ring) {
    if (!Array.isArray(ring) || ring.length < 3) return null;
    let w = Infinity,
      s = Infinity,
      e = -Infinity,
      n = -Infinity;
    for (const v of ring) {
      if (!Array.isArray(v) || !Number.isFinite(v[0]) || !Number.isFinite(v[1])) return null;
      w = Math.min(w, v[0]), e = Math.max(e, v[0]), s = Math.min(s, v[1]), n = Math.max(n, v[1]);
    }
    return [w, s, e, n];
  }
  const inRing = (ring, lat, lon) => {
    let c = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++)
      if ((ring[i][1] > lat) !== (ring[j][1] > lat) && lon < (ring[j][0] - ring[i][0]) * (lat - ring[i][1]) / (ring[j][1] - ring[i][
          1
        ]) + ring[i][0]) c = !c;
    return c;
  };
  const INDEX = new WeakMap(); // les contours reçus → leurs anneaux avec boîte et surface, calculés une fois
  /** Les anneaux des zones : [{ zone, ring, b, area }] ; sans la zone « nat » ; un identifiant ou un anneau mal formé est écarté. */
  function indexOf(outlines) {
    let x = INDEX.get(outlines);
    if (x) return x;
    x = [];
    for (const [zone, o] of Object.entries(outlines)) {
      if (!ZONE.test(zone) || NOT_A_COUNTRY.has(zone) || !Array.isArray(o?.rings)) continue;
      for (const ring of o.rings) {
        const b = boxOf(ring);
        if (b) x.push({
          zone,
          ring,
          b,
          area: (b[2] - b[0]) * (b[3] - b[1])
        });
      }
    }
    INDEX.set(outlines, x);
    return x;
  }
  /** Les anneaux dont la boîte touche celle du tronçon (sans passage de la ligne de changement de date : alors tous). */
  function near(idx, a, b) {
    if (Math.abs(b.lon - a.lon) > 180) return idx;
    const w = Math.min(a.lon, b.lon),
      e = Math.max(a.lon, b.lon),
      s = Math.min(a.lat, b.lat),
      n = Math.max(a.lat, b.lat);
    return idx.filter(c => c.b[0] <= e && c.b[2] >= w && c.b[1] <= n && c.b[3] >= s);
  }
  /** La zone du point : parmi les contours qui le contiennent, le plus petit (une enclave, Lesotho dans l'Afrique du Sud, est elle-même) ; null en mer. */
  function zoneIn(cand, lat, lon) {
    let best = null;
    for (const c of cand)
      if (lon >= c.b[0] && lon <= c.b[2] && lat >= c.b[1] && lat <= c.b[3] && (!best || c.area < best.area) && inRing(c.ring, lat, lon))
        best = c;
    return best ? best.zone : null;
  }
  /** Les pays qu'une ligne de points traverse : [{ zone, nm }] dans l'ordre de la première entrée. Un pays compte à MIN_SAMPLES échantillons ; `nm` ≈ échantillons × pas. */
  function crossed(pts, idx) {
    let total = 0;
    const legs = pts.slice(1).map((b, i) => {
      const a = pts[i],
        d = rhumbNm(a, b);
      total += d;
      return {
        a,
        b,
        d
      };
    });
    const step = Math.max(STEP_NM, total / MAX_SAMPLES),
      hits = new Map();
    legs.forEach(({
      a,
      b,
      d
    }, i) => {
      const n = Math.max(1, Math.ceil(d / step)),
        cand = near(idx, a, b);
      for (let k = i ? 1 : 0; k <= n; k++) {
        const p = rhumbAt(a, b, k / n),
          z = zoneIn(cand, p.lat, wrapLon(p.lon));
        if (z) hits.set(z, (hits.get(z) || 0) + 1);
      }
    });
    return [...hits].filter(([, n]) => n >= MIN_SAMPLES).map(([zone, n]) => ({
      zone,
      nm: Math.round(n * step)
    }));
  }

  /** La règle de vol : la LETTRE de la case 8 OACI (`route.rules`, écrite par Carburant) passée telle quelle, ou son mot (IFR, VFR) : 'I' | 'V' | 'Y' | 'Z' ; absente ou autre → null (« non dit » : jamais IFR par défaut). */
  const rulesOf = v => {
    const s = typeof v === 'string' ? v.trim().toUpperCase() : '';
    return s === 'IFR' ? 'I' : s === 'VFR' ? 'V' : ['I', 'V', 'Y', 'Z'].includes(s) ? s : null;
  };

  // ---- le vol : la forme de `current_flight` (modules/fuel/INTEGRATION.md : route: { dep, arr, altn, points: [{ id, lat, lon }] }), à plat ou dans `route`, ou une route en liste de points ou d'identifiants
  function parse(flight) {
    if (!flight || typeof flight !== 'object' || Array.isArray(flight)) return null;
    const r = flight.route && typeof flight.route === 'object' && !Array.isArray(flight.route) ? flight.route : {},
      pick = k => flight[k] ?? r[k];
    let bad = 0;
    const one = (why, v) => {
      if (v == null || v === '') return [];
      const c = icao(v);
      if (!c) bad++;
      return c ? [
        [why, c]
      ] : [];
    };
    const altn = pick('altn');
    const rules = rulesOf(pick('rules')),
      band = pick('band') === 'high' || pick('band') === 'low' ? pick('band') :
      null, // levelBand() de frame/lib/current_flight.js, calculé par l'appelant : aucune coupure ici
      // les faits que la prise du RAD envoie au lanceur (rad_take.js : le niveau en FL, entier, et la date du vol) : absents, la ligne `fra-rad` ne les porte pas et `take` ne la lance pas
      lvl = pick('fl') == null || pick('fl') === '' ? NaN : Number(pick('fl')),
      day = String(pick('date') ?? ''),
      // le code de type de l'aéronef du vol (Frame le pose tel que la base des types le tient ; ici seulement sa FORME est jugée : la catégorie se lit dans la base des types, jamais ici) ; absent sans aéronef
      type = (t => /^[A-Z0-9]{2,4}$/.test(t) ? t : null)(String(pick('type') ?? '').trim().toUpperCase());
    return {
      rules,
      type,
      band,
      fl: Number.isInteger(lvl) && lvl >= 0 && lvl <= 999 ? lvl : null,
      date: /^\d{4}-\d{2}-\d{2}$/.test(day) ? day : null,
      example: flight.example === true,
      // le terrain habituel : une ENTRÉE au rôle `home` (le pays EN ENTIER, les sources sans compte : la règle du 21 déc. 2026), indépendante du vol ; le vol d'exemple ne garde que lui
      codes: [...one('home', pick('home')), ...(flight.example === true ? [] : [...one('dep', pick('dep')), ...one('arr', pick('arr')),
        ...(Array.isArray(altn) ? altn.slice(0, MAX_ALTN) : [altn]).flatMap(
          v => one('altn', v))
      ])],
      raw: flight.example === true ? [] : (Array.isArray(flight.route) ? flight.route : Array.isArray(r.points) ? r.points : Array
        .isArray(flight.points) ? flight
        .points : []).slice(0, MAX_POINTS),
      bad
    };
  }
  /** La route traverse-t-elle le méridien 30° ouest, à 15° nord ou plus ? (l'ergonome, 29 déc. 2026 : les routes de l'Atlantique nord sont un besoin du VOL, pas de l'écran qui s'ouvre) : un segment de la ligne dont les deux bouts sont de part et d'autre de 30° W (moins de 180° d'écart : jamais par l'antiméridien) et dont la latitude, interpolée à 30° W, est d'au moins 15° N (le plancher de Carburant `natCrossing`). Pure, sans réseau. */
  const NAT_LON = -30,
    NAT_LAT = 15,
    crossesNat = pts => {
      for (let i = 1; i < pts.length; i++) {
        const a = pts[i - 1],
          b = pts[i];
        if (Math.abs(b.lon - a.lon) < 180 && (a.lon < NAT_LON) !== (b.lon < NAT_LON) && a.lat + (b.lat - a.lat) * (NAT_LON - a.lon) / (b
            .lon - a.lon) >= NAT_LAT) return true;
      }
      return false;
    };
  /** La ligne de la route : les points placés dans l'ordre ; un identifiant sans position se place par `ctx.place` (un code d'aérodrome connu) sinon il est compté `unplaced`, jamais deviné ;
   *  le départ et l'arrivée la bornent quand la liste ne les porte pas ; sans aucun point, le direct départ → arrivée (`direct`). */
  async function lineOf(f, ctx) {
    const place = async c => pos(await call(() => ctx.place?.(c))),
      pts = [];
    let unplaced = 0;
    for (const p of f.raw) {
      let at = typeof p === 'object' && p ? pos(p) : null;
      if (!at) {
        const c = icao(typeof p === 'string' ? p : p?.id ?? p?.ident);
        at = c ? await place(c) : null;
      }
      if (at) pts.push(at);
      else unplaced++;
    }
    const dep = f.codes.find(c => c[0] === 'dep')?.[1],
      arr = f.codes.find(c => c[0] === 'arr')?.[1],
      far = (a, b) => !a || !b || Math.abs(a.lat - b.lat) > .05 || Math.abs(dLonOf(a, b)) > .05,
      d = dep ? await place(dep) : null,
      a = arr ? await place(arr) : null;
    if (d && far(d, pts[0])) pts.unshift(d);
    if (a && far(a, pts.at(-1))) pts.push(a);
    return {
      pts,
      unplaced,
      direct: !f.raw.length && pts.length > 1
    };
  }

  const heldOf = (base, z) => Object.hasOwn(base, z) ? Object.keys(base[z]?.cycles || {}).filter(c => DATE.test(c)).sort().at(-1) || '' :
    '';
  const running = j => j && typeof j === 'object' && j.state === 'running' && !(j.set === 'base' && READ_VERBS.has(j.verb)) ? j : null;
  /** Les zones que travaille un travail de la base qui tourne : `args.zones` (la demande, dans la vue du lanceur dès le départ), ou les clés de `data.zones` (l'avancement par zone). */
  const zonesOfJob = j => {
    const out = new Set();
    if (!j || j.set !== 'base') return out;
    for (const z of [...(Array.isArray(j.args?.zones) ? j.args.zones : []), ...(j.data?.zones && typeof j.data.zones === 'object' ?
        Object.keys(j.data.zones) : [])])
      if (typeof z === 'string' && ZONE.test(z)) out.add(z);
    return out;
  };

  /** LA TABLE DE RÈGLES (pure, fermée, sans lanceur, sans devinette sur le pilote ; l'ergonome, 24 déc. 2026) : des faits du vol aux couches. Par PAYS du tracé : IFR (ou sans règle) = `spaces` et `airways` ; VFR = `spaces` et `ground_vfr` ; les deux parts (Y, Z : « mixed ») = les trois ;
   *  le niveau ne change ni l'une ni l'autre. Par TERRAIN du vol (départ, arrivée, dégagements) : `procedures`. Pour le vol : `fra-rad` seulement avec une part IFR dite (I, Y, Z) et la bande 'high', jamais sur une règle non dite (la coupure est celle de `levelBand`, calculée par l'appelant ;
   *  sans niveau, rien : fra-rad attend le niveau).
   *  Un terrain militaire du vol (`zone.mil`, deuxième argument facultatif) ajoute `ground_vfr` à SON pays.
   *  → { country: [couches de chaque pays], airport: [couches de chaque terrain], flight: [couches du vol] }. */
  function layersOf(f, zone) {
    const r = rulesOf(f?.rules),
      ifr = r === 'I' || r === 'Y' || r === 'Z',
      // I : la part IFR ; V : la part VFR ; Y, Z : l'UNION des deux ; non dite : espaces et voies, plus ground_vfr quand le niveau ou le plafond de la fiche est sous la coupure (bande 'low' de l'appelant)
      // un terrain MILITAIRE du vol (`zone.mil`, le fait de `build`) demande aussi le sol VFR de SON pays, IFR ou non (l'utilisateur, 24 déc. 2026 : « un départ sur ou vers un ADC militaire : VFR et zones militaires » ; les zones militaires sont dans `spaces`, toujours demandées)
      vfr = r === 'V' || r === 'Y' || r === 'Z' || (r === null && f?.band === 'low') || zone?.mil === true,
      air = r !== 'V';
    return {
      country: ['spaces', ...(air ? ['airways'] : []), ...(vfr ? ['ground_vfr'] : [])],
      airport: ['procedures'],
      // la liste des hélistations (l'ergonome, 29 déc. 2026) : un vol dont l'aéronef est un HÉLICOPTÈRE (`f.family`, la première lettre de la description du type, lue par `of` dans la base des types : `classify(type).family` ; H seulement : un autogire, G, décolle d'une piste) la demande pour le pays du départ, de l'arrivée et de chaque dégagement ; le niveau et la règle de vol n'y changent rien
      heliports: f?.family === 'H' ? ['heliports'] : [],
      flight: [...(ifr && f?.band === 'high' ? ['fra-rad'] : [])],
      // sous la coupure : récupérée SANS ÊTRE ATTENDUE (l'ergonome, 29 déc. 2026 : « son souci est la latence, pas le téléchargement »)
      soft: [...(ifr && f?.band === 'low' ? ['fra-rad'] : [])]
    };
  }
  // la famille du type (la première lettre de sa description : H hélicoptère, G autogire…), UNE seule lecture (`classify(type).family`, la base des types ; un type inconnu n'a pas de famille)
  const familyOf = (api, type) => call(async () => (await api.aircraft()).classify(type).family);
  async function build(flight, ctx) {
    const f = parse(flight);
    if (!f) return none('bad-flight');
    f.family = f.type && typeof ctx.family === 'string' ? ctx.family :
      null; // la famille du type (`classify(type).family`, lue par `of`) : sans type, jamais de famille
    if (f.example && !f.codes.length) return {
      ...none('example'),
      ok: true
    };
    const zonesOf = typeof ctx.zonesOfAerodromes === 'function' ? ctx.zonesOfAerodromes : async codes => ({
        zones: [],
        unknown: codes
      }),
      entries = new Map(),
      unknown = [],
      memo = new Map();
    const add = (zone, why, ident, nm) => {
      let e = entries.get(zone);
      if (!e) {
        if (entries.size >= MAX_ZONES) return;
        entries.set(zone, e = {
          zone,
          why,
          also: [],
          idents: []
        });
      } else if (e.why !== why && !e.also.includes(why)) e.also.push(why);
      if (ident && !e.idents.includes(ident)) e.idents.push(ident);
      if (nm) e.nm = nm;
    };
    for (const [why, code] of f.codes) {
      if (!memo.has(code)) memo.set(code, await call(() => zonesOf([code])));
      const r = memo.get(code),
        zs = Array.isArray(r?.zones) ? r.zones.filter(z => typeof z === 'string' && ZONE.test(z) && !NOT_A_COUNTRY.has(z)) : [];
      if (zs.length) zs.forEach(z => {
        add(z, why, why === 'home' ? '' : code); // le terrain habituel n'est pas un terrain DU vol : pas de procédures pour lui
        if (why === 'home') entries.get(z).home = code;
      });
      else if (!unknown.some(u => u.ident === code && u.why === why)) unknown.push({
        ident: code,
        why,
        reason: UNKNOWN[0]
      });
      // le type MIL d'un terrain DU vol (jamais le terrain habituel), lu sur la base par `ctx.typeOf` : un type qu'on ne sait pas lire n'ajoute rien, jamais deviné
      if (why !== 'home' && zs.length && await call(() => ctx.typeOf?.(code)) === 'MIL') zs.forEach(z => {
        entries.get(z).mil = true;
      });
    }
    // la route
    const outlines = ctx.outlines && typeof ctx.outlines === 'object' ? ctx.outlines : null,
      line = await lineOf(f, ctx),
      route = {
        checked: false,
        direct: line.direct,
        unplaced: line.unplaced
      };
    if (line.pts.length < 2) route.reason = ROUTE_REASONS[0];
    else if (!outlines) route.reason = ROUTE_REASONS[1];
    else {
      route.checked = true;
      for (const {
          zone,
          nm
        }
        of crossed(line.pts, indexOf(outlines))) add(zone, 'route', '', nm);
    }
    // l'état de chaque pays sur ce poste
    // décochée (`ctx.autoBase === false`) : un pays tenu d'un cycle passé ne demande RIEN (les données gardées servent telles quelles) ; ce qui est ABSENT reste un besoin
    const auto = ctx.autoBase !== false,
      inForce = DATE.test(ctx.inForce) ? ctx.inForce : '',
      base = ctx.base && typeof ctx.base === 'object' ? ctx.base : {},
      job = running(ctx.job),
      building = zonesOfJob(job),
      notCovered = new Set(Array.isArray(ctx.notCovered) ? ctx.notCovered : []),
      covered = Array.isArray(ctx.covered) ? new Set(ctx.covered) : null,
      zones = [...entries.values()].map(e => {
        const held = heldOf(base, e.zone),
          built = held && (!inForce || held >= inForce);
        const [state, reason] = built ? ['built'] : building.has(e.zone) ? ['building'] : notCovered.has(e.zone) ? ['unbuildable',
          UNBUILDABLE[1]
        ] : ctx.can !== true ? ['unbuildable', UNBUILDABLE[0]] : held ? ['stale'] : ['missing'];
        return {
          ...e,
          state,
          ...(reason ? {
            reason
          } : {}),
          held: held || null,
          covered: covered ? covered.has(e.zone) : null
        };
      });
    // ce que le vol demande par COUCHE : l'état de chaque couche de chaque pays est celui de base/scope (`ctx.scope[zone].layers[couche] = { state, gesture }`), sinon celui du pays (construit : à jour ; sinon : pas faite) ;
    // une couche qui demande une prise (redo, not-done, fallback) devient une ligne de `needs`, sauf quand son geste est celui de l'utilisateur : la coche (`not-personal`) ou le dépôt d'un fichier (`manual`) → `skipped`
    const table = layersOf(f),
      scope = ctx.scope && typeof ctx.scope === 'object' ? ctx.scope : {},
      needs = [],
      skipped = [],
      stateOf = (zone, layer, whole) => {
        if (!auto && whole === 'stale') whole =
          'built'; // un pays tenu d'un cycle passé : ses couches sans mot du lanceur valent « à jour »
        const s = Object.hasOwn(scope, zone) ? scope[zone]?.layers?.[layer] : null;
        return s && typeof s.state === 'string' ? {
          state: s.state,
          gesture: typeof s.gesture === 'string' ? s.gesture : 'none'
        } : {
          // la liste des hélistations n'est pas une couche de `base/scope` : elle est à prendre tant que le lanceur n'a pas dit « tenue pour ce cycle » (`auto-nothing`, sans requête) ; jamais « à jour » parce que le pays est construit
          state: whole === 'built' && layer !== 'heliports' ? 'current' : 'not-done',
          gesture: 'none'
        };
      };
    for (const z of zones) {
      const home = z.home,
        want = f.example ? [] : [...layersOf(f, z).country, ...(z.idents.length ? [...table.airport, ...table.heliports] : [])];
      z.layers = want.map(layer => ({
        layer,
        ...stateOf(z.zone, layer, z.state)
      }));
      // les voies plus anciennes que le cycle en vigueur : le code de base/scope (un code qu'il ne connaît pas n'est pas repris), ou `reading` quand un travail de la base lit la zone
      const code = Object.hasOwn(scope, z.zone) ? scope[z.zone]?.layers?.airways?.newer : null;
      z.newer = !want.includes('airways') ? null : z.state === 'building' ? NEWER[0] : NEWER.slice(1).includes(code) ? code : null;
      if (!auto && z.newer && z.newer !== NEWER[0]) z.newer = NEWER[7]; // `kept` : un cycle plus récent n'est plus signalé
      // la date (AAAA-MM-JJ) de la dernière demande qui n'a rien rendu de plus récent : seulement avec `asked`, pour la phrase « rien de plus récent à la source le {d} »
      const at = Object.hasOwn(scope, z.zone) ? scope[z.zone]?.layers?.airways?.askedOn : null;
      if (z.newer === 'asked') z.askedOn = typeof at === 'string' && DATE.test(at) ? at : null;
      if (z.state === 'unbuildable' || z.state === 'building')
        continue; // rien ne part : pas de lanceur, hors couverture, ou la zone se travaille déjà
      // le terrain habituel : le pays n'est pas encore sur le poste (à construire ou à mettre à jour) → UNE ligne pour le pays entier (rôle `home`), les couches du vol en font partie
      if (home && (z.state === 'missing' || z.state === 'stale' && auto)) {
        // ce que le lanceur ne prendra pas sans le geste de l'utilisateur (la coche, un fichier déposé) : dit par `base/scope`, couche par couche, SANS nommer de source (le lanceur élargit lui-même aux sources sous licence, croisées avec la coche)
        for (const layer of LAYERS.slice(0, 4)) {
          const l = stateOf(z.zone, layer, z.state);
          if (TAKE.includes(l.state) && (l.gesture === 'tick-personal' || l.gesture === 'deposit-file') && !skipped.some(s => s.zone ===
              z.zone && s.layer === layer)) skipped.push({
            zone: z.zone,
            layer,
            why: SKIPPED[l.gesture === 'tick-personal' ? 1 : 0]
          });
        }
        needs.push({
          zone: z.zone,
          role: 'home',
          icao: home
        });
        continue;
      }
      for (const l of z.layers) {
        // les voies d'une zone dont le lanceur dit `newer` : c'est ce code qui décide (une ligne `needs` pour `unknown`, même quand la couche dit `current` : la zone n'a pas le cycle en vigueur ; rien pour `none-found` : PROUVÉ ; `skipped` pour les trois gestes de l'utilisateur)
        if (l.layer === 'airways' && z.newer && z.newer !== NEWER[0] && z.newer !== NEWER[7]) {
          if (z.newer === NEWER[1]) needs.push({
            zone: z.zone,
            layer: l.layer
          });
          else if (NEWER_SKIP[z.newer]) skipped.push({
            zone: z.zone,
            layer: l.layer,
            why: NEWER_SKIP[z.newer]
          });
          continue;
        }
        if (!TAKE.includes(l.state) || !auto && l.state === 'redo')
          continue; // décochée : une couche faite d'un cycle passé n'est pas redemandée d'office
        if (l.gesture === 'tick-personal' || l.gesture === 'deposit-file') skipped.push({
          zone: z.zone,
          layer: l.layer,
          why: SKIPPED[l.gesture === 'tick-personal' ? 1 : 0]
        });
        else if (l.layer === 'procedures') z.idents.forEach(icao => needs.push({
          zone: z.zone,
          layer: l.layer,
          icao
        }));
        else needs.push({
          zone: z.zone,
          layer: l.layer
        });
      }
    }
    // les routes NAT : un besoin du vol qui traverse (une ligne `{ layer: 'nat' }`, sans pays : `take` la rend à `natEnsure`, ses bornes d'âge et d'essai restent) ; rien sans lanceur ni pendant un travail de la zone `nat`
    const nat = {
      crosses: !f.example && crossesNat(line.pts)
    };
    if (nat.crosses && ctx.can === true && !building.has('nat')) needs.push({
      layer: 'nat'
    });
    // `wait` : vrai = le calcul l'ATTEND (IFR, bande 'high'), faux = prise en fond, le calcul part tout de suite ; les cinq faits de la prise sont sur la ligne quand le vol les donne
    const dep = f.codes.find(c => c[0] === 'dep')?.[1],
      arr = f.codes.find(c => c[0] === 'arr')?.[1],
      radFacts = dep && arr && f.fl != null && f.date ? {
        dep,
        arr,
        fl: f.fl,
        ...(f.rules ? {
          rules: f.rules
        } : {}),
        date: f.date
      } : {};
    for (const [layer, wait] of f.example ? [] : [...table.flight.map(l => [l, true]), ...table.soft.map(l => [l, false])]) {
      if (ctx.radHeld !== true && ctx.can === true) needs.push({
        layer,
        wait,
        ...radFacts
      });
    }
    // UNE demande à la fois : le premier pays à construire, sinon le premier à mettre à jour, dans l'ordre du vol ; aucune tant qu'un travail tourne
    const askable = [...zones.filter(z => z.state === 'missing'), ...zones.filter(z => auto && z.state === 'stale')].map(z => z.zone);
    return {
      ok: true,
      inForce,
      busy: !!job,
      zones,
      rules: f.rules,
      band: f.band,
      needs,
      nat,
      skipped,
      ask: job ? null : askable[0] || null,
      later: job ? askable : askable.slice(1),
      open: zones.filter(z => z.state !== 'built').length,
      unknown,
      bad: f.bad,
      route
    };
  }
  const none = reason => ({
    ok: false,
    reason,
    inForce: '',
    busy: false,
    zones: [],
    rules: null,
    band: null,
    needs: [],
    nat: {
      crosses: false
    },
    skipped: [],
    ask: null,
    later: [],
    open: 0,
    unknown: [],
    bad: 0,
    route: {
      checked: false,
      direct: false,
      unplaced: 0,
      reason: ROUTE_REASONS[0]
    }
  });

  /** Ce qu'un vol demande : → { ok, inForce, busy, zones: [{ zone, why, also, idents, state, reason?, held, covered, nm? }], ask, later, open, unknown: [{ ident, why, reason }], bad, route: { checked, direct, unplaced, reason? } },
   *  gelé, ne rejette jamais (une entrée illisible : { ok: false, reason: 'bad-flight' | 'error' }).
   *  `flight` : { dep, arr, altn (un code ou une liste), route: { points: [{ id, lat, lon }] } | une liste de points ou d'identifiants } ou la route de `current_flight` (dep, arr, altn, points dans `route`).
   *  `ctx` (tout est facultatif, une entrée non fiable) : zonesOfAerodromes(codes) → Promise<{ zones, unknown }>, place(code) → { lat, lon } | null, outlines (AeroDB.zoneOutlines()), base (publication().base), inForce (« AAAA-MM-JJ »),
   *  can (ce poste peut lancer base/update), job (la vue de regen/job), notCovered ([zones] que base/cycle { zone } dit hors de la couverture de la suite), covered ([zones] de stationCoverage().ids). */
  async function need(flight, ctx) {
    try {
      return freeze(await build(flight, ctx && typeof ctx === 'object' ? ctx : {}));
    } catch {
      return freeze(none('error'));
    }
  }

  /** Le travail en cours du lanceur (le même qu'à base_absent.js `current`) : la vue, ou null. */
  async function jobOf(launcher) {
    if (!launcher) return null;
    const s = typeof launcher.call === 'function' ? await call(() => launcher.call('regen/job')) : (await call(() => launcher.request?.(
        'regen/job')))?.body,
      j = s && typeof s === 'object' && s.job && typeof s.job === 'object' ? s.job : s;
    return j && typeof j === 'object' && typeof j.id === 'string' ? j : null;
  }
  /** Ce que `need` lit chez AeroDB et son lanceur, par des LECTURES seulement (la liste livrée, la publication, les contours, la couverture du poste, `regen/verbs`, `regen/job`) : jamais un travail lancé. */
  async function context(api, launcher) {
    await call(() => api?.reference?.ready?.());
    const [pub, outlines, cov] = await Promise.all([call(() => api?.publication?.()), call(() => api?.zoneOutlines?.()), call(() => api
        ?.stationCoverage?.())]),
      info = await call(() => launcher?.info?.()),
      here = !!info && !info.lan,
      verbs = here ? (await call(() => launcher.request?.('regen/verbs')))?.body?.verbs : null;
    return {
      zonesOfAerodromes: typeof api?.zonesOfAerodromes === 'function' ? c => api.zonesOfAerodromes(c) : c => zonesOfAerodromes(api, c),
      place: c => api?.reference?.preview?.(c)?.airport,
      // le type d'un aérodrome de la BASE du poste (`suggest`, l'index léger : local, sans réseau) : le code EXACT et sa ligne `base` seulement (une ligne de la liste livrée ne dit jamais MIL), sinon null
      typeOf: async c => {
        const code = icao(c),
          rows = code ? await call(() => api?.suggest?.(code, 5)) : null,
          row = Array.isArray(rows) ? rows.find(r => r?.code === code && r?.origin === 'base') : null;
        return typeof row?.type === 'string' ? row.type : null;
      },
      outlines,
      base: pub?.base || {},
      // le RAD est-il tenu ? `publication().route.rad` (la liste des fichiers du RAD) ; illisible : on ne le dit pas tenu, on ne le dit pas absent non plus
      radHeld: Array.isArray(pub?.route?.rad) ? pub.route.rad.length > 0 : undefined,
      inForce: window.AeroDB?.airacCycles?.(1)?.[0] || '',
      can: here && typeof launcher.job === 'function' && Array.isArray(verbs) && verbs.includes('base/update'),
      job: await jobOf(launcher),
      covered: cov?.ids
    };
  }
  // ---- l'OFFRE du pays entier (l'utilisateur, 24 déc. 2026 : « quelqu'un qui ne fait que du local ou de l'intérieur, un bon candidat pour proposer un téléchargement de TOUT l'AIP du pays ») : PROPOSÉE, jamais prise sans un oui
  const OFFER_WHY = Object.freeze(['few', 'crossing', 'zones', 'unknown', 'built', 'building', 'unbuildable', 'bad-flights']),
    MIN_LOCAL = 3, // le nombre de vols connus à partir duquel on parle d'un pilote « local ou intérieur » : un choix d'AeroDB, à relâcher
    MAX_FLIGHTS = 200;
  async function offerOf(flights, ctx) {
    const refuse = why => ({
      ok: why !== 'bad-flights',
      offer: false,
      why
    });
    if (!Array.isArray(flights)) return refuse('bad-flights');
    const rows = flights.slice(0, MAX_FLIGHTS).map(r => r && typeof r === 'object' && !Array.isArray(r) ? [icao(r.dep), icao(r.arr)] :
      null).filter(r => r?.[0] && r[1]);
    if (rows.length < MIN_LOCAL) return refuse('few');
    const zonesOf = typeof ctx.zonesOfAerodromes === 'function' ? ctx.zonesOfAerodromes : async codes => ({
        zones: [],
        unknown: codes
      }),
      memo = new Map(),
      zoneOf = async code => {
          if (!memo.has(code)) {
            const r = await call(() => zonesOf([code])),
              z = Array.isArray(r?.zones) ? r.zones.find(x => typeof x === 'string' && ZONE.test(x) && !NOT_A_COUNTRY.has(x)) : '';
            memo.set(code, z || '');
          }
          return memo.get(code);
        },
        pairs = [];
    for (const [d, a] of rows) pairs.push([await zoneOf(d), await zoneOf(a)]);
    if (pairs.some(p => !p[0] || !p[1])) return refuse('unknown');
    if (pairs.some(p => p[0] !== p[1])) return refuse('crossing');
    const zone = pairs[0][0];
    if (pairs.some(p => p[0] !== zone)) return refuse('zones');
    // l'état du pays, jugé comme `need` le juge (la copie du poste, le cycle en vigueur, un travail en cours, la couverture, le lanceur)
    const inForce = DATE.test(ctx.inForce) ? ctx.inForce : '',
      held = heldOf(ctx.base && typeof ctx.base === 'object' ? ctx.base : {}, zone);
    if (held && (!inForce || held >= inForce)) return refuse('built');
    if (zonesOfJob(running(ctx.job)).has(zone)) return refuse('building');
    if (ctx.can !== true || (Array.isArray(ctx.notCovered) && ctx.notCovered.includes(zone))) return refuse('unbuildable');
    return {
      ok: true,
      offer: true,
      zone,
      icao: rows[0][0],
      flights: rows.length,
      state: held ? 'stale' : 'missing'
    };
  }
  /** Faut-il PROPOSER le pays entier ? (pure, sans lanceur, sans réseau, n'écrit rien, ne lève jamais) `flights` : les vols du pilote, `[{ dep, arr }]`, 200 au plus ; → `{ ok: true, offer: true, zone, icao, flights, state: 'missing' | 'stale' }` quand AU MOINS TROIS vols sont connus,
   *  que chacun a ses deux terrains dans le MÊME pays et que ce pays n'est pas sur le poste pour le cycle et peut être demandé ; sinon `{ ok: true, offer: false, why }` (mots fermés : few, crossing, zones, unknown, built, building, unbuildable) ; `{ ok: false, offer: false, why: 'bad-flights' }`
   *  pour une liste qui n'en est pas une. `icao` est un code de ce pays : celui que `reference.take([icao])` prend (le pays entier, le chemin du terrain habituel). Le refus de l'utilisateur se souvient côté appelant. Gelé. */
  async function offer(flights, ctx) {
    try {
      return freeze(await offerOf(flights, ctx && typeof ctx === 'object' ? ctx : {}));
    } catch {
      return freeze({
        ok: false,
        offer: false,
        why: 'bad-flights'
      });
    }
  }
  window.AeroDBFlightNeed = {
    CODES: Object.freeze({
      offer: OFFER_WHY,
      layers: LAYERS,
      skipped: SKIPPED,
      newer: NEWER,
      why: WHY,
      state: STATE,
      unbuildable: UNBUILDABLE,
      unknown: UNKNOWN,
      route: ROUTE_REASONS
    }),
    STEP_NM,
    MIN_SAMPLES,
    zonesOfAerodromes,
    layersOf,
    /** Vrai si un vol fait avec ce type demande les hélistations (la règle de `layersOf`, pour qui n'a que l'aéronef : les cases des terrains de la Carte). */
    heliportsOf: async (api, type) => layersOf({
      family: await familyOf(api, type)
    }).heliports.length > 0,
    rulesOf,
    need,
    offer,
    gate,
    autoBase,
    holds,
    MIN_LOCAL,
    /** `offer` avec ce que lit `context` (lectures seules : la liste livrée, la publication, `regen/verbs`, `regen/job`) : jamais un travail lancé. */
    offerWhole: async (api, launcher, flights) => offer(flights, await context(api, launcher)),
    context,
    /** `need` avec ce que lit `context` : la forme que câblera le premier écran. */
    of: async (api, launcher, flight, reader) => {
      const type = parse(flight)?.type,
        // seulement quand le vol porte un type
        family = type ? await familyOf(api, type) : null,
        ctx = {
          ...(await context(api, launcher)),
          autoBase: await autoBase(reader),
          ...(typeof family === 'string' ? {
            family
          } : {})
        },
        first = await need(flight, ctx),
        ids = first.zones.map(z => z.zone).slice(0, MAX_ZONES);
      if (!first.ok || !ids.length || !ctx.can) return first;
      // `base/scope` (lecture seule, aucun réseau, 0,3 s pour une zone) : l'état de chaque couche de chaque pays du vol ; refait avec lui
      const s = await call(() => launcher.job('regen/job', {
          set: 'base',
          verb: 'scope',
          args: {
            zones: ids
          }
        }, {
          onProgress: () => {}
        })),
        zones = s?.state === 'done' && s.result?.scope?.zones && typeof s.result.scope.zones === 'object' ? s.result.scope.zones :
        null;
      return zones ? need(flight, {
        ...ctx,
        scope: zones
      }) : first;
    },
    rhumbAt,
    rhumbNm
  };
})();
