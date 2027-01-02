/* aerodb — les pages de cartes d'un terrain (SPEC § 5 septies, fin du lot 2) : la réponse du verbe base/charts du lanceur
   revalidée, la liaison aux fiches de procédures et la règle « Superposer ». Code pur (ni DOM, ni réseau, ni stockage, ni texte
   d'interface) ; aerodb.js le charge à la première demande et lui donne le travail du lanceur et ses fiches. Définit
   window.AeroDBChartPages. Rien n'est écrit : la réponse vit le temps de l'appel ; seul l'index des pages superposables rendues
   (la clé et la taille de l'original, SOG-0843 lot 4) reste en mémoire, pour chart_original.js. */
(() => {
  'use strict';
  if (window.AeroDBChartPages) return;
  // les listes fermées de tools/aero_charts.py (mêmes valeurs, même ordre) : une valeur hors liste refuse TOUTE la réponse
  const GENRES = ['SID', 'STAR', 'IAC', 'VAC', 'VACH', 'ADC', 'APDC', 'GMC', 'OTHER'],
    METHODS = {
      native: ['four-corner-projected-affine', 'four-corner-geographic-affine'],
      manual: ['manual-references'],
      automatic: ['automatic_graticule_fit', 'automatic_points_fit', 'automatic_runway_thresholds']
    },
    DATUMS = ['WGS84', 'SWEREF99'],
    CAUSE_CODES = ['absent', 'old',
      'new'
    ], // tools/pdf_guard.py CAUSES (les valeurs de `pdf/status` cause) ; les phrases : frame/lib/pdf_cause.js
    UNITS = ['metre', 'degree', 'pt'],
    // pourquoi une carte d'approche n'a pas de calage (tools/iac_graticule.py WHY, liste fermée) : graduations insuffisantes, non alignées, cadre non trouvé, les points publiés le contredisent
    CALAGE_WHY = ['few-graduations', 'not-aligned', 'no-frame', 'contradicted', 'no-position', 'points-disagree', 'scale-break',
      'not-to-scale',
      'base-unreadable', 'zone-not-read', 'no-thresholds', 'no-points', 'unreadable', 'no-base'
    ],
    HOW = {
      automatic_graticule_fit: 'graticule',
      automatic_points_fit: 'points',
      automatic_runway_thresholds: 'runway'
    },
    // published: the kind that a published file name says (the local charts of the eAIP, SOG-0843)
    GENRE_FROM = ['catalogue', 'review', 'published', 'none'],
    KEYS = ['sha256', 'page', 'aerodrome', 'genres', 'title', 'titleFrom', 'genreFrom', 'state', 'georef'],
    SHA = /^[0-9a-f]{64}$/,
    ICAO = /^[A-Z0-9]{4,5}$/,
    RUNWAY = /^(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?$/,
    CYCLE = /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/,
    BUILT = /^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$/,
    BAD = /[\u0000-\u001f\u007f-\u009f‎‏‪-‮⁦-⁩]|[\ud800-\udbff](?![\udc00-\udfff])|(?<![\ud800-\udbff])[\udc00-\udfff]/,
    MAX_PAGE = 2000,
    MAX_TITLE = 200,
    MAX_ROWS = 500,
    MAX_RESIDUAL = 1000,
    MAX_BLANK = 4,
    MAX_COORD = 1e6,
    MAX_BYTES = 32 * 1024 * 1024,
    MAX_DRAWN = 2000,
    MAX_AERODROMES = 2000,
    MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'],
    // l'index des pages superposables rendues par link() (toute page courante calée qui porte le cadre de son calage et la taille de son original : celles des fiches, la VAC, l'ADC…) : « sha256:page » → la taille de son original (la borne de chartOriginal)
    DRAWN = new Map(),
    // les bornes des cartes de la FILE (la dernière file lue, « sha256:page » → taille de l'original) : une table à elle, REMPLACÉE en entier à chaque file lue (queue()), bornée par la taille d'une file validée (MAX_CARDS) ; l'index de link() garde ses MAX_DRAWN
    QUEUED = new Map(),
    // inscrit une page dans l'index (la plus ancienne s'en va au-delà de MAX_DRAWN) : `bytes` est déjà borné par celui qui appelle (queueCard, ou la lecture des pages)
    remember = (sha256, page, bytes) => {
      const k = `${sha256}:${page}`;
      DRAWN.delete(k);
      DRAWN.set(k, bytes);
      if (DRAWN.size > MAX_DRAWN) DRAWN.delete(DRAWN.keys().next().value);
    },
    // les mots qui ne nomment pas UNE procédure (codes du programme, pas des phrases) : un nom de fiche égal à l'un d'eux ne lie rien
    GENERIC = new Set(['SID', 'STAR', 'IAC', 'APP', 'VAC', 'VACH', 'ADC', 'APDC', 'GMC', 'ILS', 'LOC', 'VOR', 'NDB', 'DME', 'RNP', 'RNAV',
      'GNSS', 'GPS', 'LPV', 'LNAV', 'VNAV', 'TACAN', 'RWY', 'CAT', 'ARR', 'DEP', 'ICAO', 'OACI', 'CHART', 'CARTE', 'AREA', 'FINAL',
      'MISSED', 'INITIAL', 'CONV', 'NONAME'
    ]),
    only = state => ({
      state
    }), // la réponse sans autre champ : { state }
    refuse = reason => ({
      state: 'refused',
      reason
    }), // un refus fermé : { state: 'refused', reason }
    own = (o, k) => Object.prototype.hasOwnProperty.call(o, k),
    plain = o => Object.prototype.toString.call(o) === '[object Object]',
    text = (v, max) => typeof v === 'string' && v.length <= max && !BAD.test(v),
    int = (v, lo, hi) => Number.isInteger(v) && v >= lo && v <= hi;

  /** Le calage d'une entrée revalidé (check_georef) : une copie, ou undefined s'il est refusé ; null reste null. */
  function georef(g) {
    if (g === null) return null;
    if (!plain(g)) return undefined;
    const keys = Object.keys(g);
    if (!['origin', 'method', 'datum'].every(k => own(g, k)) || keys.some(k => !['origin', 'method', 'datum', 'residual', 'unit',
        'frame', 'box', 'corners', 'blank', 'control'
      ].includes(k)))
      return undefined;
    if (!own(METHODS, g.origin) || !METHODS[g.origin].includes(g.method) || !DATUMS.includes(g.datum)) return undefined;
    if (own(g, 'residual') !== own(g, 'unit')) return undefined;
    const out = {
      origin: g.origin,
      method: g.method,
      datum: g.datum
    };
    if (own(g, 'residual')) {
      if (typeof g.residual !== 'number' || !Number.isFinite(g.residual) || g.residual < 0 || g.residual > MAX_RESIDUAL || !UNITS
        .includes(g.unit)) return undefined;
      out.residual = g.residual;
      out.unit = g.unit;
    }
    // le cadre du calage (lot 3) : entier ou absent ; boîte en points de l'espace utilisateur du PDF, coins [lon, lat] de (x0, y0), (x1, y0), (x1, y1), (x0, y1)
    const group = ['frame', 'box', 'corners'].map(k => own(g, k));
    if (group.some(Boolean) && !group.every(Boolean)) return undefined;
    if (group[0]) {
      const num = (v, lo, hi) => typeof v === 'number' && Number.isFinite(v) && v >= lo && v <= hi,
        b = g.box,
        c = g.corners;
      if (g.frame !== 'bl' || !Array.isArray(b) || b.length !== 4 || !b.every(v => num(v, -MAX_COORD, MAX_COORD)) || !(b[2] - b[0] >=
          1 && b[3] - b[1] >= 1) || !Array.isArray(c) || c.length !== 4 || !c.every(p => Array.isArray(p) && p.length === 2 && num(p[0],
          -180, 180) && num(p[1], -90, 90))) return undefined;
      out.frame = 'bl';
      out.box = [...b];
      out.corners = c.map(p => [p[0], p[1]]);
    }
    // les rectangles à vider (un second dessin sous la carte d'une VAC) : calage automatique seulement, dans la boîte
    if (own(g, 'blank')) {
      const r = g.blank,
        b = out.box,
        inside = v => Array.isArray(v) && v.length === 4 && v.every(x => typeof x === 'number' && Number.isFinite(x)) && v[2] - v[0] >=
        1 && v[3] - v[1] >= 1 && v[0] >= b[0] - 1 && v[1] >= b[1] - 1 && v[2] <= b[2] + 1 && v[3] <= b[3] + 1;
      if (!b || g.origin !== 'automatic' || !Array.isArray(r) || r.length < 1 || r.length > MAX_BLANK || !r.every(inside))
        return undefined;
      out.blank = r.map(v => [...v]);
    }
    if (own(g, 'control')) out.control = g.control; // validé par entry() : un plan seulement (U.controlOk)
    return out;
  }

  /** Comment une carte est calée : { state: 'automatic' | 'verified', how: 'graticule' | 'native' | 'hand' | null } ; null sans calage. Un calage par le graticule est AUTOMATIQUE, qu'il s'agisse d'une VAC ou d'une approche ; ce que les points publiés en confirment est un fait à part (`confirmed` de la page), jamais un autre état. */
  function calageState(g) {
    if (!plain(g) || !own(g, 'origin')) return null;
    return {
      state: g.origin === 'automatic' ? 'automatic' : 'verified',
      how: HOW[g.method] || (g.origin === 'native' ? 'native' : g.origin === 'manual' ? 'hand' : null)
    };
  }

  /** Une entrée revalidée (check_entry) : une copie aux seuls champs connus, ou null si elle est refusée ; les champs facultatifs scale, tried, dropped, facts : chart_unread.js (U). */
  function entry(e, icao) {
    if (!plain(e)) return null;
    const U = window.AeroDBChartUnread,
      optional = ['runway', 'bytes', 'cycle', 'why', 'confirmed', 'cause', 'tracks', 'sight', 'sightRead', 'drawing', 'drawingBox', ...(U
        ?.EXTRAS || [])];
    if (!KEYS.every(k => own(e, k)) || Object.keys(e).some(k => !KEYS.includes(k) && !optional.includes(k))) return null;
    if (own(e, 'cycle') && (typeof e.cycle !== 'string' || !CYCLE.test(e.cycle))) return null;
    if (own(e, 'bytes') && !int(e.bytes, 1, MAX_BYTES)) return null;
    if (own(e, 'tracks') && !['good', 'bad'].includes(e.tracks)) return null;
    if (own(e, 'sight') && (!['landing', 'approach'].includes(e.sight) || !e.genres?.some(x => x === 'VAC' || x === 'VACH')))
      return null; // l'attribut de la page de VAC : une étiquette fermée (tools/aero_charts.py SIGHTS), jamais un texte
    if (own(e, 'sightRead') && (e.sightRead !== true || !e.genres?.some(x => x === 'VAC' || x === 'VACH')))
      return null; // « relue par les lecteurs d'aujourd'hui » (tools/charts_verdict.py overlay_pages) : vrai seulement, sur une VAC ou une VACH
    if (typeof e.sha256 !== 'string' || !SHA.test(e.sha256) || !int(e.page, 1, MAX_PAGE) || typeof e.aerodrome !== 'string' ||
      !ICAO.test(e.aerodrome) || e.aerodrome !== icao) return null;
    const g = e.genres;
    if (!Array.isArray(g) || g.length < 1 || g.length > 4 || g.some(x => !GENRES.includes(x)) || new Set(g).size !== g.length ||
      (g.includes('OTHER') && g.length > 1) || g.some((x, i) => i && GENRES.indexOf(g[i - 1]) > GENRES.indexOf(x))) return null;
    if (!['page', 'file'].includes(e.titleFrom) || !GENRE_FROM.includes(e.genreFrom) || !['current', 'stale'].includes(e.state) || !
      text(e.title, MAX_TITLE)) return null;
    if (own(e, 'runway') && (typeof e.runway !== 'string' || !RUNWAY.test(e.runway))) return null;
    const cal = georef(e.georef);
    if (cal === undefined || U && !U.controlOk(cal, own(e, 'drawing'))) return null;
    // la cause : sur une page sans calage seulement ; « confirmé par n points publiés » : un fait à part, sur un calage automatique seulement
    if (own(e, 'why') && (!CALAGE_WHY.includes(e.why) || cal !== null)) return null;
    if (own(e, 'confirmed') && (!int(e.confirmed, 0, 5000) || cal?.origin !== 'automatic')) return null;
    if (own(e, 'cause') && (![...Q_CAUSES, 'not-a-map', 'bad'].includes(e.cause) || e.georef?.corners)) return null;
    if (own(e, 'drawing') !== own(e, 'drawingBox') || own(e, 'drawing') && (e.drawing !== 'plan' || !boxOk(e.drawingBox) || !g.includes(
        'VAC'))) return null; // feuille : `plan` seul (liste fermée), sa boîte avec elle
    const out = {
      sha256: e.sha256,
      page: e.page,
      aerodrome: e.aerodrome,
      genres: [...g],
      title: e.title,
      titleFrom: e.titleFrom,
      genreFrom: e.genreFrom,
      state: e.state,
      georef: cal
    };
    if (own(e, 'runway')) out.runway = e.runway;
    if (own(e, 'bytes')) out.bytes = e.bytes;
    if (own(e, 'cycle')) out.cycle = e.cycle;
    if (own(e, 'why')) out.why = e.why;
    if (own(e, 'cause')) out.cause = e.cause;
    if (own(e, 'confirmed')) out.confirmed = e.confirmed;
    if (own(e, 'sight')) out.sight = e.sight;
    if (own(e, 'sightRead')) out.sightRead = true;
    if (own(e, 'tracks')) out.tracks = e.tracks; // le verdict du pilote sur les tracés trouvés de la page (SOG-0960), à part du calage
    const extras = U?.extrasOk(e, cal);
    if (extras === null) return null;
    Object.assign(out, extras);
    if (own(e, 'drawing')) Object.assign(out, {
      drawing: e.drawing,
      drawingBox: [...e.drawingBox]
    }); // la seconde feuille d'une VAC : le plan du terrain (SPEC § 5 octies)
    return out;
  }

  /** La réponse du verbe base/charts { action: 'page', icao } lue : { state: 'ok', built, pages } | { state: 'absent' } | { state: 'busy' } | { state: 'unavailable' } | { state: 'refused', reason }. `busy` n'est JAMAIS « aucune carte » : il n'a pas de pages. Une seule entrée invalide refuse toute la réponse (comme le fichier). */
  function accept(res, icao) {
    if (!plain(res)) return only('unavailable');
    if (res.ok === false) {
      if (res.reason === 'busy') return only('busy');
      if (res.cancelled === true) return only('unavailable');
      return {
        state: 'refused',
        reason: typeof res.reason === 'string' && /^[a-z-]{1,40}$/.test(res.reason) ? res.reason : 'unreadable'
      };
    }
    if (res.ok !== true) return only('unavailable');
    if (res.present === false) return only('absent');
    if (res.present !== true || typeof res.built !== 'string' || !BUILT.test(res.built) || !Array.isArray(res.pages) || res.pages
      .length > MAX_ROWS) return refuse('bad-shape');
    const r = window.AeroDBChartUnread?.readList(res.pages, e => entry(e, icao), e => e.titleFrom === 'file' && text(e.title, MAX_TITLE) ?
      e.title : null
    ); // la liste lue page par page (chart_unread.js) : une page au contenu refusé est écartée SEULE et comptée (`skipped`), la structure en défaut refuse tout
    return r ? {
      state: 'ok',
      built: res.built,
      pages: r.pages,
      skipped: r.skipped,
      setAside: r.setAside
    } : refuse('bad-entry');
  }

  /** Le nom imprimé d'une fiche lu ENTIER dans un titre : sensible à la casse, borné par ce qui n'est ni lettre ni chiffre, trois caractères au moins, jamais un mot générique. Ni distance, ni sous-ensemble de mots (procedures.chartFor n'est pas repris). */
  function nameIn(name, title) {
    const n = typeof name === 'string' ? name.trim() : '';
    if (n.length < 3 || GENERIC.has(n) || typeof title !== 'string') return false;
    const word = /[\p{L}\p{N}]/u;
    for (let i = title.indexOf(n); i >= 0; i = title.indexOf(n, i + 1)) {
      const before = i ? title[i - 1] : '',
        after = title[i + n.length] || '';
      if (!word.test(before) && !word.test(after)) return true;
    }
    return false;
  }

  /** La page à superposer pour une fiche : la SEULE page courante calée (l'une des trois origines) parmi celles qui lui sont liées, quand elle porte le cadre de son calage (`corners`) et la taille de son original (`bytes`) ; null s'il n'y en a aucune ou plusieurs (jamais choisie), ou si la seule ne peut pas être dessinée. */
  function overlay(attached) {
    const cal = attached.filter(p => p.state === 'current' && p.georef !== null && !own(p,
      'drawing')); // le plan est une feuille à part : jamais « la page calée » de la fiche
    // lot 3 : la seule page calée doit aussi porter le cadre de son calage et la taille de son original, sinon elle n'est pas dessinée (jamais une autre à sa place)
    return cal.length === 1 && cal[0].georef.corners && cal[0].bytes ? {
      sha256: cal[0].sha256,
      page: cal[0].page,
      origin: cal[0].georef.origin
    } : null;
  }

  /** La seule page courante calée de la carte dont le fichier publié se nomme `stem` (sans .pdf) : la même règle que `overlay` d'une fiche ; null sinon (aucune, ou plusieurs). */
  function chartOverlay(pages, stem) {
    if (typeof stem !== 'string' || !stem) return null;
    const mine = (Array.isArray(pages) ? pages : []).filter(p => p.titleFrom === 'file' && p.title === stem),
      ov = overlay(mine),
      at = ov && mine.find(p => p.sha256 === ov.sha256 && p.page === ov.page);
    return at ? {
      ...ov,
      cycle: at.cycle,
      outdated: at.outdated
    } : null;
  }

  /** Les fiches d'un terrain (en doute comprises), chacune avec `chart` : le nom (sans .pdf) de la carte publiée que le fichier du terrain lui désigne (procedures.js chartFor, la règle du lien « carte »), quand il en désigne une — `link` y rattache la page calée de cette carte. Les lectures sont celles d'aerodb.js, passées en argument. */
  async function charted(icao, procedures, procEntry, procLib) {
    const procs = await procedures(icao, {
        doubt: true
      }).catch(() => []),
      e = procs.length ? await procEntry(icao).catch(() => null) : null,
      items = [e?.files?.pub, e?.files?.manual].find(f => f?.charts?.items?.length)?.charts.items;
    if (!items) return procs;
    const P = await procLib();
    return procs.map(p => {
      const path = P.chartFor({
        ...p,
        icao
      }, items);
      return path ? {
        ...p,
        chart: path.split('/').pop().slice(0, -4)
      } : p;
    });
  }

  /** Les « cartes seulement » d'un terrain du SIA (l'en-tête d'aerodb.js chartOnly) : les cartes `what` de `items` qu'aucune fiche d'approche ne porte (`taken`), sauf les cartes d'ENVIRONNEMENT (« RWY_ 05-23_ENV » : rangée parmi les IAC par le SIA, SOG-0298) ; STAR / SID : les seules conventionnelles (« CONV »). Triées par piste puis par nom. */
  function chartsOnly(items, {
    icao,
    what,
    base,
    mine,
    taken,
    words
  }) {
    return items.filter(i => i && i.kind === what && typeof i.path === 'string' && mine.test(i.path) && (what === 'IAC' ? !taken.has(i
        .path) && !words(i.path).words.includes('ENV') :
      words(i.path).words.includes('CONV'))).map(i => {
      const w = words(i.path);
      return {
        name: `${what === 'IAC' ? '' : `${what} `}${w.words.filter(x => x !== 'FNA').join(' ')}${w.runways.length ? ` RWY ${w.runways.join('/')}` : ''}`.trim(),
        runway: w.runways[0] || '',
        url: `${base}Cartes/${icao}/${encodeURIComponent(i.path.split('/').pop())}`
      };
    }).sort((a, b) => (a.runway < b.runway ? -1 : a.runway > b.runway ? 1 : a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
  }

  /** La liste de `chartsOnly` avec `overlay` sur la carte dont une seule page courante calée de l'index de CE poste est celle-là ; sans index lu : la liste telle quelle. */
  function offered(list, index) {
    if (!plain(index) || index.state !== 'ok') return list;
    return list.map(item => {
      const overlay = chartOverlay(index.pages, decodeURIComponent(item.url.split('/').pop()).slice(0, -4));
      return overlay ? {
        ...item,
        overlay
      } : item;
    });
  }

  /** Les pages lues liées aux fiches du terrain, par deux faits seulement : le PDF que la fiche nomme par son empreinte (`source.sha256` = celle de la page : toutes les pages de ce PDF) et le nom de la fiche lu entier dans le titre. Les deux
   *  liaisons sont listées (`by`), jamais choisies. Rend { state: 'ok', built, pages: [{ …entrée, procedures: [{ id, by }] }], procedures: { id: { pages: [{ sha256, page, by }], overlay } } }. Chaque page dit son `cycle` (celui du dossier d'où elle vient, null
   *  sinon) et `outdated` : son cycle est antérieur à `inForce`, le cycle en vigueur que donne aerodb.js (SOG-0843 : montrée, marquée « périmé » par la page ; une page périmée peut être superposée). */
  function link(read, procs, inForce) {
    const now = typeof inForce === 'string' && CYCLE.test(inForce) ? inForce : '',
      pages = read.pages.map(p => ({
        ...p,
        cycle: p.cycle || null,
        outdated: !!(now && p.cycle && p.cycle < now),
        procedures: []
      })),
      byProc = {};
    for (const r of Array.isArray(procs) ? procs : []) {
      if (!r || typeof r.id !== 'string' || !r.id || own(byProc, r.id)) continue;
      const sha = typeof r.source?.sha256 === 'string' && SHA.test(r.source.sha256) ? r.source.sha256 : null,
        attached = [];
      for (const p of pages) {
        const by = [];
        if (sha && p.sha256 === sha) by.push('pdf');
        if (nameIn(r.name, p.title)) by.push('name');
        // la carte publiée que la fiche désigne (aerodb.js, procedures.js chartFor : la règle du lien « carte »), lue sur le nom du fichier
        if (typeof r.chart === 'string' && p.titleFrom === 'file' && p.title === r.chart) by.push('chart');
        if (!by.length) continue;
        p.procedures.push({
          id: r.id,
          by
        });
        attached.push({
          p,
          by
        });
      }
      if (!attached.length) continue;
      byProc[r.id] = {
        pages: attached.map(a => ({
          sha256: a.p.sha256,
          page: a.p.page,
          by: a.by
        })),
        overlay: overlay(attached.map(a => a.p))
      };
      // la page à superposer dit aussi son cycle et s'il est périmé (SOG-0843) : la page le marque, elle reste superposable
      const ov = byProc[r.id].overlay,
        at = ov && attached.find(a => a.p.sha256 === ov.sha256 && a.p.page === ov.page);
      if (at) {
        Object.assign(ov, {
          cycle: at.p.cycle,
          outdated: at.p.outdated
        });
      }
    }
    pages.forEach(p => p.procedures.sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0)));
    // SOG-0843 lot 4 (Features, « y compris vfr ») : toute page courante calée qui peut être dessinée, liée à une fiche ou non
    for (const p of pages) {
      if (p.state !== 'current' || !p.georef?.corners || !p.bytes) continue;
      remember(p.sha256, p.page, p.bytes);
    }
    return {
      state: 'ok',
      built: read.built,
      pages,
      procedures: byProc
    };
  }

  /** Lit les pages d'un terrain par le travail du lanceur `job(corps)` → résultat du verbe. Un lanceur occupé (`busy`) est redemandé (250, 500, 1000 ms) puis dit `busy`, jamais lu comme « aucune carte ». Rien n'est gardé entre deux appels. */
  async function read(job, icao, o = {}) {
    if (typeof job === 'string') return only(job);
    if (typeof icao !== 'string' || !ICAO.test(icao)) return refuse('bad-icao');
    const tries = int(o.tries, 1, 8) ? o.tries : 4,
      wait = typeof o.wait === 'function' ? o.wait : ms => new Promise(r => setTimeout(r, ms));
    for (let i = 0; i < tries; i++) {
      let res;
      try {
        res = await job({
          set: 'base',
          verb: 'charts',
          args: {
            action: 'page',
            icao
          }
        });
      } catch {
        return only('unavailable');
      }
      const a = accept(res, icao);
      if (a.state !== 'busy') return a;
      if (i < tries - 1) await wait(250 * 2 ** i);
    }
    return only('busy');
  }

  /** L'état des cartes de CE poste lu (base/charts { action: 'local' }, SOG-0843) : { state: 'ok', onDisk, read, calibrated, vac, cycle, outdated, stopped, complete, aerodromes } ou l'état d'accept (busy, unavailable, refused). Les comptes sont des
   *  entiers bornés (calées ≤ lues ≤ sur le disque), `vac` (SOG-0851) les VAC de l'atlas sur le disque (≤ sur le disque ; 0 : l'atlas est absent de ce poste ; null : le lanceur ne le dit pas, jamais 0), le cycle a sa forme ou vaut null, `outdated` : il est antérieur à `inForce` ; les terrains (2 000 au plus) disent 'read', 'stale' ou 'unread'. `stale` (SOG-0863, E14) : les cartes dont le fichier est celui qui a été lu mais par d'AUTRES lecteurs
   *  (ils ont changé depuis) : encore servies, à relire ; entier de 0 à (sur le disque − lues), 0 quand le lanceur ne le dit pas ; un terrain est 'stale' quand toutes ses cartes sont lues ou à relire, 'unread' dès qu'une carte n'a jamais été lue. Un seul champ hors de sa forme refuse la réponse. */
  const titlesBy = v => Object.fromEntries(Object.entries(plain(v) ? v : {}).slice(0, MAX_AERODROMES).filter(([k, t]) => ICAO.test(k) &&
    Array.isArray(t)).map(([k, t]) => [k, t.filter(x =>
    typeof x === 'string' && x.length <= 200).slice(0, 200)]));

  /** Le champ `failed` de la réponse (base/charts { action: 'local' } : la lecture de fond qui a échoué, `{ why, reason }`, des CODES, jamais un texte) : gardé s'il est bien formé, IGNORÉ sinon : un ajout ne refuse jamais la réponse.
   *  `why` : la liste fermée des raisons d'un travail (tools/jobs_view.py WHY). */
  const WHYS = ['flight-plan', 'auto-level', 'keep-fresh', 'screen-open', 'update-data', 'build-base', 'import-files', 'check-state',
      'report-issue', 'readers-changed', 'downloaded', 'vac-arrived', 'other'
    ],
    failedOf = f => plain(f) && Object.keys(f).length === 2 && own(f, 'why') && own(f, 'reason') && WHYS.includes(f.why) && typeof f
    .reason === 'string' && /^[a-z0-9-]{1,60}$/.test(f.reason) ? {
      failed: {
        why: f.why,
        reason: f.reason
      }
    } : {};

  function acceptLocal(res, inForce) {
    if (!plain(res) || res.ok !== true) return accept(res, '');
    const n = k => int(res[k], 0, 1e6) ? res[k] : -1,
      [disk, done, cal] = ['onDisk', 'read', 'calibrated'].map(n),
      old = own(res, 'stale') ? n('stale') : 0,
      a = res.aerodromes,
      keys = plain(a) ? Object.keys(a) : null,
      now = typeof inForce === 'string' && CYCLE.test(inForce) ? inForce : '';
    if (cal < 0 || done < cal || disk < done || old < 0 || old > disk - done || own(res, 'vac') && !int(res.vac, 0, disk) || own(res,
        'vacAt') && !(Array.isArray(res.vacAt) && res.vacAt.length <= MAX_AERODROMES && res.vacAt.every(k => typeof k === 'string' &&
        /^[A-Z0-9]{4}$/.test(k))) || !(res
        .cycle === null || typeof res.cycle ===
        'string' && CYCLE.test(res
          .cycle)) || typeof res.stopped !== 'boolean' || typeof res.complete !== 'boolean' || !keys || keys.length >
      MAX_AERODROMES || keys.some(k => !ICAO.test(k) || !['read', 'stale', 'unread'].includes(a[k])))
      return { // the key of an aerodrome is four OR five signs (ICAO): a heliport of the atlas has a five-sign list code (LF354), and one such key must not refuse the whole answer
        state: 'refused',
        reason: 'bad-shape'
      };
    return {
      state: 'ok',
      onDisk: disk,
      read: done,
      calibrated: cal,
      stale: old,
      ...(window.AeroDBChartUnread ? window.AeroDBChartUnread.of(res) : {}),
      ...failedOf(res.failed),
      vac: own(res, 'vac') ? res.vac : null,
      ...(own(res, 'vacAt') ? {
        vacAt: res.vacAt.slice()
      } : {}),
      cycle: res.cycle,
      outdated: !!(now && res.cycle && res.cycle < now),
      stopped: res.stopped,
      complete: res.complete,
      reading: res.reading === true,
      aerodromes: Object.fromEntries(keys.map(k => [k, a[k]])),
      unreadable: titlesBy(res.unreadable),
      unreadAt: titlesBy(res.unreadAt)
    };
  }

  /** Pourquoi une carte d'un terrain n'est pas (encore) servie, d'après l'état des cartes de CE poste (`local`, la réponse de acceptLocal) : 'reading' (la carte est sur le poste, pas encore lue, et la lecture des cartes
   *  tourne : elle le sera, sans rien faire), 'unread' (sur le poste, pas encore lue, rien ne tourne), 'stale' (lue par d'anciens lecteurs : encore servie, à relire), 'read', 'absent' (rien sur ce poste pour ce terrain), ou null si l'état n'est pas connu. Jamais une phrase : l'écran écrit les siennes. */
  function readCause(local, icao) {
    if (!plain(local) || local.state !== 'ok' || !plain(local.aerodromes) || typeof icao !== 'string' || !ICAO.test(icao)) return null;
    const s = own(local.aerodromes, icao) ? local.aerodromes[icao] : null;
    return s === null ? 'absent' : s === 'unread' ? local.reading === true ? 'reading' : 'unread' : s;
  }

  /** Lit l'état des cartes de CE poste par le travail du lanceur (`job`, ou ce qui l'empêche : 'no-launcher', 'paired') ; un lanceur occupé est redemandé comme pour read(). */
  async function local(job, inForce, o = {}) {
    if (typeof job === 'string') return only(job);
    const tries = int(o.tries, 1, 8) ? o.tries : 4,
      wait = typeof o.wait === 'function' ? o.wait : ms => new Promise(r => setTimeout(r, ms));
    for (let i = 0; i < tries; i++) {
      let res;
      try {
        res = await job({
          set: 'base',
          verb: 'charts',
          args: {
            action: 'local'
          }
        });
      } catch {
        return only('unavailable');
      }
      const a = acceptLocal(res, inForce);
      if (a.state !== 'busy') return a;
      if (i < tries - 1) await wait(250 * 2 ** i);
    }
    return only('busy');
  }

  // SOG-0855 voie (B) : les lignes de circuit que le lecteur de l'auteur a lues sur la VAC (base/charts { action: 'circuits' }). Listes FERMÉES de tools/aero_chart_local.py (mêmes valeurs) : une valeur hors liste, un champ de plus ou de moins refuse TOUTE la réponse. Le lecteur ne rend que des lignes (piste, main) : jamais un verdict ; le verdict par piste est calculé ICI, et « absent » n'y est jamais calculé : l'absence se prouve (FORMAT-VAC.md, conditions a à f), un lecteur qui la rendra aura sa propre forme.
  const CIRCUIT_REASONS = ['not-read', 'newer-reader', 'obsolete', 'unreadable'],
    CIRCUIT_UNREAD = ['unsupported-circuit-layout', 'circuit-unread', 'ambiguous-turn-association', 'page-bound', 'failed'],
    CIRCUIT_HANDS = ['MG', 'MD'],
    VERDICTS = ['mg', 'md', 'two-hands', 'absent', 'unread'],
    MAX_VAC_PAGES = 12,
    MAX_CIRCUIT_ROWS = 32 * MAX_VAC_PAGES,
    MAX_ON_TRACK = 64;

  /** La réponse de { action: 'circuits' } revalidée : { state: 'ok', icao, cycle, outdated, sha256, pages, read, rows, unread } | { state: 'not-read' | 'newer-reader' | 'obsolete' | 'unreadable' } | l'état d'accept (busy, unavailable, refused). Un seul champ hors de sa forme refuse la réponse ({ state: 'refused', reason: 'bad-shape' }). */
  const entryDetailsOk = v => Array.isArray(v) && v.length >= 1 && v.length <= 8 && v.every(d => plain(d) &&
    Object.keys(d).length === 4 && ['aircraftTypes', 'aircraftBasis', 'altitudeFt', 'heightFt'].every(k => own(d, k)) &&
    Array.isArray(d.aircraftTypes) && d.aircraftTypes.length >= 1 && d.aircraftTypes.length <= 8 &&
    d.aircraftTypes.every((x, i) => ['all', 'glider', 'helicopter', 'jet', 'powered-aircraft', 'towing', 'turboprop', 'ultralight']
      .includes(x) && (!i || d.aircraftTypes[i - 1] < x)) && ['trace', 'heading', 'none'].includes(d.aircraftBasis) && [d.altitudeFt, d
      .heightFt
    ].every(x => x === null || int(x, 1, 100000)) &&
    (d.altitudeFt === null || d.heightFt === null || d.heightFt <= d.altitudeFt));

  function acceptCircuits(res, icao) {
    if (!plain(res)) return accept(res, '');
    if (res.ok === false) return plain(res) && Object.keys(res).length === 2 && CIRCUIT_REASONS.includes(res.reason) ? {
      state: res.reason
    } : accept(res, '');
    const bad = refuse('bad-shape'),
      keys = ['ok', 'icao', 'cycle', 'outdated', 'sha256', 'reading', 'epoch', 'validated', 'pages', 'read', 'rows', 'unread', 'onTrace',
        ...(own(
          res, 'stale') ? ['stale'] : [])
      ];
    if (res.ok !== true || own(res, 'stale') && res.stale !== true || Object.keys(res).length !== keys.length || !keys.every(k => own(res,
        k)) || res.icao !== icao || typeof res
      .cycle !== 'string' || !CYCLE.test(res.cycle) || typeof res.outdated !== 'boolean' ||
      typeof res.sha256 !== 'string' || !SHA.test(res.sha256) || res.reading !== 1 || !int(res.epoch, 1, 99) || typeof res.validated !==
      'boolean' || !int(res.pages, 1,
        MAX_VAC_PAGES) || !int(res.read,
        0, res.pages) || !Array.isArray(res.rows) || res.rows.length > MAX_CIRCUIT_ROWS ||
      !Array.isArray(res.unread) || res.unread.length > CIRCUIT_UNREAD.length || new Set(res.unread).size !== res.unread.length || res
      .unread.some(x => !CIRCUIT_UNREAD.includes(x))) return bad;
    // maps.16 `onTrace` : les tracés dessinés de la page qui portent UNE main pour une piste ({ runway, hand, id, page }, au plus 64, triés par le lanceur) : forme fermée, la page dans les pages de la VAC
    if (!Array.isArray(res.onTrace) || res.onTrace.length > MAX_ON_TRACK || !res.onTrace.every(x => plain(x) && Object.keys(x).length ===
        4 && ['runway', 'hand', 'id', 'page'].every(k => own(x, k)) &&
        typeof x.runway === 'string' && RUNWAY.test(x.runway) && CIRCUIT_HANDS.includes(x.hand) && typeof x.id === 'string' && x.id
        .length >= 1 && x.id.length <= 96 && int(x.page, 1, res.pages))) return bad;
    const seen = new Set();
    for (const r of res.rows) {
      // `preferred: true` : la main que la carte marque comme préférée (deux mains, comme LFMI ou LFLE) ; absente quand le lecteur ne la donne pas
      if (!plain(r) || Object.keys(r).length !== 5 + (own(r, 'preferred') ? 1 : 0) + (own(r, 'family') ? 1 : 0) + (own(r, 'details') ? 1 :
          0) || own(r, 'preferred') &&
        r.preferred !== true || own(r, 'details') && !entryDetailsOk(r.details) || own(r, 'family') && !['fixed', 'rotary'].includes(r
          .family) || ![
          'runway', 'hand', 'page', 'handMethod', 'status'
        ].every(k => own(r, k)) ||
        typeof r.runway !== 'string' || !RUNWAY.test(r.runway) || !CIRCUIT_HANDS.includes(r.hand) ||
        !int(r.page, 1, res.pages) || r.handMethod !== 'published_final_turn_glyph' || r.status !== 'check' || seen.has(r.runway + r.hand)
      ) return bad;
      seen.add(r.runway + r.hand);
    }
    return {
      state: 'ok',
      icao,
      cycle: res.cycle,
      outdated: res.outdated,
      sha256: res.sha256,
      epoch: res.epoch,
      validated: res.validated,
      pages: res.pages,
      read: res.read,
      rows: res.rows.map(r => ({
        runway: r.runway,
        hand: r.hand,
        page: r.page,
        ...(own(r, 'details') ? {
          details: r.details.map(d => ({
            ...d,
            aircraftTypes: [...d.aircraftTypes]
          }))
        } : {}),
        ...(own(r, 'family') ? {
          family: r.family
        } : {}),
        ...(r.preferred === true ? {
          preferred: true
        } : {})
      })),
      unread: [...res.unread].sort(),
      onTrace: res.onTrace.map(x => ({
        runway: x.runway,
        hand: x.hand,
        id: x.id,
        page: x.page
      })),
      ...(res.stale === true ? {
        stale: true
      } : {})
    };
  }

  /** Le verdict de chaque piste d'une lecture revalidée : [{ runway, verdict: 'mg' | 'md' | 'two-hands' | 'unread', hands, proof, why, check }]. Une ligne MG seule : `mg` ; MD seule : `md` ; les deux : `two-hands` (les deux tracés, jamais un choix). `unread` est le DOUTE (jamais « absent » : l'absence se prouve, le lecteur n'en rend pas) et dit POURQUOI dans `why`, une liste fermée (WHY, SOG-0855 durcissement) : `piste-non-trouvee` (une piste de la base ou demandée n'a aucune ligne sur la VAC, ou une ligne lue porte une piste que la liste OFFICIELLE du terrain ne connaît pas), `plusieurs-candidats` (`ambiguous-turn-association`),
   *  `detecteur-en-echec` (`failed`), `page-illisible` (moins de pages lues que de pages ; ou `page-bound` pour une piste sans aucune main : un lecteur qui abandonne sur une borne ne contredit pas la main d'un autre) ; les deux autres motifs de la liste de l'utilisateur (page-image, texte-et-dessin-en-conflit) demandent un verdict du lecteur que cette réponse ne porte pas. `unsupported-circuit-layout` et `circuit-unread` sont normaux (une page sans circuit). Un doute de la lecture touche toutes les pistes (sauf l'abandon sur une borne, piste par piste). `proof` : null.
   *  Le recoupement des seuils est fait ICI, par l'assembleur, jamais par le lecteur, et il est ASYMÉTRIQUE (la VAC fait foi pour le tour de piste ; la base peut manquer d'une piste : herbe, FATO, terrain sans AD 2.12) : lue ET dans la base : servie ; dans la base, PAS lue : `unread` ; lue, PAS dans la base, ET la base tient la liste officielle du terrain (`known.official`) : `unread` / `piste-non-trouvee` ; lue, PAS dans la base, SANS liste
   *  officielle : SERVIE avec sa main, `check: 'non-recoupee'`. `check` (liste fermée CHECK) : `recoupee` (la base a pu dire) ou `non-recoupee` (elle n'a rien dit de cette piste : l'écran ne doit pas y voir un recoupement fait). `asked` : les pistes que l'appelant veut voir ; `known` : { ids, official } de la base du terrain (les seuils : étage 2). */
  const WHY = ['piste-non-trouvee', 'plusieurs-candidats', 'detecteur-en-echec', 'page-illisible'],
    CHECK = ['recoupee', 'non-recoupee'];

  function circuitVerdicts(read, asked, known = {}) {
    // a reader that GIVES UP a page on a bound contradicts nobody: a runway with a hand from another reader is shown; a runway without any stays « page-illisible »
    const gaveUp = read.unread.includes('page-bound'),
      why = [...(read.read < read.pages ? ['page-illisible'] : []), ...(read.unread.includes(
          'failed') ? ['detecteur-en-echec'] : []),
        ...(read.unread.includes('ambiguous-turn-association') ? ['plusieurs-candidats'] : [])
      ],
      ok = list => (Array.isArray(list) ? list : []).filter(r => typeof r === 'string' && RUNWAY.test(r)),
      inBase = new Set(ok(known.ids)),
      names = [...new Set([...ok(asked), ...inBase, ...read.rows.map(r => r.runway)])];
    return names.map(runway => {
      const hands = CIRCUIT_HANDS.filter(h => read.rows.some(r => r.runway === runway && r.hand === h)),
        crossed = inBase.has(runway),
        reasons = why.length ? why : !hands.length && gaveUp ? ['page-illisible'] : !hands.length || !crossed && known.official ===
        true ? ['piste-non-trouvee'] : [];
      // la main préférée : seulement quand le lecteur la donne (une ligne `preferred`) et que la piste a les deux mains ; sinon null, jamais déduite (SOG-0855)
      const pref = hands.length === 2 ? CIRCUIT_HANDS.filter(h => read.rows.some(r => r.runway === runway && r.hand === h && r
        .preferred === true)) : [];
      return {
        runway,
        verdict: reasons.length ? 'unread' : hands.length === 2 ? 'two-hands' : hands[0] === 'MG' ? 'mg' : 'md',
        hands: reasons.length ? [] : hands,
        preferred: !reasons.length && pref.length === 1 ? pref[0] : null,
        // maps.16 : les tracés dessinés qui portent une main pour cette piste (une main, un lieu : la Carte lit ici, pas dans les tracés trouvés) ; rien n'est changé au verdict
        onTrace: (Array.isArray(read.onTrace) ? read.onTrace : []).filter(x => x.runway === runway).map(x => ({
          hand: x.hand,
          id: x.id,
          page: x.page
        })),
        proof: null,
        why: reasons,
        check: crossed || known.official === true ? 'recoupee' : 'non-recoupee'
      };
    });
  }

  /** Les circuits lus sur la VAC d'un terrain (SOG-0855) par le travail du lanceur : { state: 'ok', ..., runways: [{ runway, verdict, hands, proof }] } | { state: 'not-read' | 'obsolete' | 'unreadable' | 'busy' |
   *  'unavailable' | 'no-launcher' | 'paired' | 'refused' }. Un lanceur occupé est redemandé comme pour read(). Rien n'est gardé. */
  async function circuits(job, icao, o = {}, base = null) {
    if (typeof job === 'string') return only(job);
    if (typeof icao !== 'string' || !ICAO.test(icao)) return refuse('bad-icao');
    const tries = int(o.tries, 1, 8) ? o.tries : 4,
      wait = typeof o.wait === 'function' ? o.wait : ms => new Promise(r => setTimeout(r, ms));
    for (let i = 0; i < tries; i++) {
      let res;
      try {
        res = await job({
          set: 'base',
          verb: 'charts',
          args: {
            action: 'circuits',
            icao
          }
        });
      } catch {
        return only('unavailable');
      }
      const a = acceptCircuits(res, icao);
      if (a.state === 'ok') {
        // la base du terrain (les pistes et leur origine : `approx: false` = liste officielle du terrain, AD 2.12 ou CIFP) ; illisible ou vide : rien n'est recoupé, et `check` le dit
        const rows = typeof base === 'function' ? await Promise.resolve().then(() => base(icao)).catch(() => []) : [],
          list = (Array.isArray(rows) ? rows : []).filter(r => r && typeof r.id === 'string');
        return {
          ...a,
          runways: circuitVerdicts(a, o.runways, {
            ids: list.map(r => r.id),
            official: list.some(r => r.approx === false && !r.lnm)
          })
        };
      }
      if (a.state !== 'busy') return a;
      if (i < tries - 1) await wait(250 * 2 ** i);
    }
    return only('busy');
  }

  // SOG-0917 (lot 2) : le tour de piste ÉCRIT dans la fiche AD 4 d'un terrain de Bosnie-Herzégovine (base/charts { action: 'circuit-text' }, tools/bhansa_facts.py). Le fichier vient du dépôt des données (n'importe quel pilote y pousse) : le lanceur le revalide, la page le revalide ENCORE, champ par champ, mêmes listes fermées et mêmes bornes ; un seul champ hors de sa forme refuse TOUTE la réponse. Un côté publié n'est JAMAIS une main : le verdict dit « côté publié en texte » (`text-side`), jamais « main gauche » ou « main droite ».
  const TEXT_ICAO = /^LQ[A-Z]{2}$/,
    TEXT_AMDT = /^(?:\d{3}\/20\d\d|NEW)$/,
    TEXT_DAY = /^20\d\d-\d\d-\d\d$/,
    TEXT_SIDES = ['north', 'south', 'east', 'west'],
    TEXT_UNITS = ['m', 'ft'],
    TEXT_REFS = ['agl', 'aal', 'amsl', 'asfc'],
    TEXT_STATES = ['facts', 'text-only', 'none'],
    TEXT_SOURCE = 'AIP Bosnia and Herzegovina (BHANSA), AD 4',
    TEXT_KEYS = ['schema', 'version', 'icao', 'source', 'sheet_amdt', 'sheet_date', 'amdt', 'date', 'deposited', 'state', 'facts',
      'others', 'quotes'
    ],
    MAX_TEXT_QUOTES = 6,
    MAX_TEXT_QUOTE = 302,
    INVISIBLE = /[\u0000-\u0008\u000b-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff\ufff9-\ufffb]/,
    sameKeys = (o, keys) => !!o && typeof o === 'object' && !Array.isArray(o) && Object.keys(o).length === keys.length && keys.every(k =>
      Object.prototype.hasOwnProperty.call(o, k)),
    realDay = s => typeof s === 'string' && TEXT_DAY.test(s) && !Number.isNaN(Date.parse(s + 'T00:00:00Z')) && new Date(s + 'T00:00:00Z')
    .toISOString().slice(0, 10) === s;
  /** La réponse du lanceur à { action: 'circuit-text', icao } : { state: 'ok', circuit, verdict } | { state: 'none' } | { state: 'refused', reason }. Rend une COPIE reconstruite champ par champ. */
  function acceptCircuitText(res, icao) {
    if (!res || typeof res !== 'object' || Array.isArray(res)) return only('unavailable');
    if (res.state === 'none' && Object.keys(res).length === 1) return only('none');
    if (res.state !== 'ok' || Object.keys(res).length !== 2 || !sameKeys(res.circuit, TEXT_KEYS)) return refuse('shape');
    const d = res.circuit;
    if (d.schema !== 'bhansa-ad4-circuit' || d.version !== 1 || typeof d.icao !== 'string' || !TEXT_ICAO.test(d.icao) || d.icao !==
      icao ||
      d.source !== TEXT_SOURCE) return refuse('shape');
    if (!realDay(d.sheet_date) || !realDay(d.deposited) || typeof d.sheet_amdt !== 'string' || !TEXT_AMDT.test(d.sheet_amdt))
      return refuse(
        'shape');
    if (!TEXT_STATES.includes(d.state) || typeof d.others !== 'boolean' || !d.facts || typeof d.facts !== 'object' || Array.isArray(d
        .facts) || !Array.isArray(d.quotes)) return refuse('shape');
    if ((d.amdt === null) !== (d.date === null) || d.amdt !== null && (typeof d.amdt !== 'string' || !TEXT_AMDT.test(d.amdt) || !realDay(d
        .date))) return refuse('shape');
    const facts = {};
    for (const k of Object.keys(d.facts)) {
      const v = d.facts[k];
      if (k === 'side') {
        if (!TEXT_SIDES.includes(v)) return refuse('shape');
        facts.side = v;
      } else if (k === 'no_turn_below' || k === 'height') {
        if (!sameKeys(v, ['value', 'unit', 'ref']) || !int(v.value, 1, 99999) || !TEXT_UNITS.includes(v.unit) || !TEXT_REFS.includes(v
            .ref))
          return refuse('shape');
        facts[k] = {
          value: v.value,
          unit: v.unit,
          ref: v.ref
        };
      } else return refuse('shape');
    }
    if (d.quotes.length > MAX_TEXT_QUOTES) return refuse('bound');
    const quotes = [];
    for (const q of d.quotes) {
      if (!sameKeys(q, ['text', 'page', 'amdt']) || typeof q.text !== 'string' || q.text.length < 1 || q.text.length > MAX_TEXT_QUOTE ||
        INVISIBLE.test(q.text) || !int(q.page, 1, 12) || typeof q.amdt !== 'string' || !TEXT_AMDT.test(q.amdt)) return refuse('shape');
      quotes.push({
        text: q.text,
        page: q.page,
        amdt: q.amdt
      });
    }
    if (d.state === 'facts' !== (Object.keys(facts).length > 0) || d.state === 'none' !== (quotes.length === 0) || d.state === 'none' && (
        d
        .others || d.amdt !== null)) return refuse('shape');
    const circuit = {
      icao: d.icao,
      source: d.source,
      sheetAmdt: d.sheet_amdt,
      sheetDate: d.sheet_date,
      amdt: d.amdt,
      date: d.date,
      state: d.state,
      facts,
      others: d.others,
      quotes
    };
    return {
      state: 'ok',
      circuit,
      verdict: d.state === 'none' ? 'none' : facts.side ? 'text-side' : 'text-only'
    };
  }
  /** Le tour de piste écrit dans la fiche AD 4 d'un terrain bosnien, lu par le travail du lanceur : { state: 'ok', circuit: { icao, source, amdt, date, state, facts: { side?, no_turn_below?, height? }, others, quotes: [{ text, page, amdt }] },
   *  verdict: 'text-side' | 'text-only' | 'none' } | { state: 'none' | 'refused' | 'unavailable' | 'no-launcher' | 'paired' }. `none` : rien de lu pour ce terrain, jamais une absence de tour de piste. Un lanceur occupé est redemandé. */
  async function circuitText(job, icao, o = {}) {
    if (typeof job === 'string') return only(job);
    icao = String(icao || '').trim().toUpperCase();
    if (typeof icao !== 'string' || !TEXT_ICAO.test(icao)) return only('none');
    const tries = int(o.tries, 1, 8) ? o.tries : 4,
      wait = typeof o.wait === 'function' ? o.wait : ms => new Promise(r => setTimeout(r, ms));
    for (let i = 0; i < tries; i++) {
      let res;
      try {
        res = await job({
          set: 'base',
          verb: 'charts',
          args: {
            action: 'circuit-text',
            icao
          }
        });
      } catch {
        return only('unavailable');
      }
      if (res && res.ok === false && res.reason === 'busy') {
        if (i < tries - 1) await wait(250 * 2 ** i);
        continue;
      }
      return acceptCircuitText(res, icao);
    }
    return only('busy');
  }

  // SOG-0889 (a) : les tracés relus de l'auteur (base/charts { action: 'traces' }, tools/aero_traces.py). Mêmes listes fermées et mêmes bornes ; un seul champ hors de sa forme refuse TOUTE la réponse. Un tracé n'est rendu que pour une VAC encore en vigueur (`state: 'ok'` de sa carte) : une carte `stale` ne porte aucun tracé, jamais.
  const TRACE_KINDS = ['circuit', 'report_route', 'helicopter_route'],
    TRACE_STATES = ['ok', 'none', 'stale'],
    MAX_TRACES = 64 * 8,
    MAX_SEGMENTS = 32,
    MAX_VERTICES = 2000,
    MAX_ARROWS = 16,
    lonlat = c => Array.isArray(c) && c.length === 2 && typeof c[0] === 'number' && typeof c[1] === 'number' && Math.abs(c[0]) <= 180 &&
    Math.abs(c[1]) <= 90;

  function traceOk(t, chart) {
    if (!plain(t) || Object.keys(t).length !== 10 || !['id', 'kind', 'aircraft', 'runways', 'hand', 'altitudeFt', 'heightFt', 'page',
        'segments', 'arrows'
      ].every(k => own(t, k))) return false;
    if (!text(t.id, 96) || !t.id || !TRACE_KINDS.includes(t.kind) || t.aircraft !== (chart === 'VACH' ? 'rotary' : 'fixed') || ![null, ...
        CIRCUIT_HANDS
      ].includes(t.hand)) return false;
    if (!Array.isArray(t.runways) || t.runways.length > 8 || t.runways.some(r => typeof r !== 'string' || !RUNWAY.test(r)) || (t
        .altitudeFt !== null && !int(t.altitudeFt, 0, 60000)) ||
      (t.heightFt !== null && !int(t.heightFt, 0, 60000)) || (t.page !== null && !int(t.page, 1, MAX_PAGE))) return false;
    if (!Array.isArray(t.segments) || !t.segments.length || t.segments.length > MAX_SEGMENTS || !Array.isArray(t.arrows) || t.arrows
      .length > MAX_ARROWS) return false;
    let n = 0;
    for (const s of t.segments) {
      if (!Array.isArray(s) || s.length < 2 || (n += s.length) > MAX_VERTICES || !s.every(lonlat)) return false;
    }
    return t.arrows.every(a => plain(a) && Object.keys(a).length === 2 && lonlat(a.at) && typeof a.azimuth === 'number' && a.azimuth >=
      0 && a.azimuth <= 360);
  }

  /** La réponse de { action: 'traces' } revalidée : { state: 'ok', built, traces: [{ ...trace, chart: 'VAC' | 'VACH' }] } (seulement les cartes `ok`) | { state: 'none' | 'stale' } | l'état d'acceptation (busy, unavailable, refused). Le moindre champ hors de sa forme : { state: 'refused', reason: 'bad-shape' }. */
  function acceptTraces(res) {
    const bad = refuse('bad-shape');
    if (!plain(res)) return accept(res, '');
    if (res.ok === false) return accept(res, '');
    if (res.ok !== true || Object.keys(res).some(k => !['ok', 'state', 'built', 'charts'].includes(k)) || !TRACE_STATES.includes(res
        .state) || !Array.isArray(res.charts) || res.charts.length > 2) return bad;
    if (res.built !== undefined && (typeof res.built !== 'string' || !BUILT.test(res.built))) return bad;
    const traces = [];
    for (const ch of res.charts) {
      if (!plain(ch) || Object.keys(ch).length !== 5 || !['kind', 'aircraft', 'sha256', 'state', 'traces'].every(k => own(ch, k)) || ![
          'VAC', 'VACH'
        ].includes(ch.kind) ||
        typeof ch.sha256 !== 'string' || !SHA.test(ch.sha256) || !['ok', 'stale'].includes(ch.state) || !Array.isArray(ch.traces) || (ch
          .state === 'stale' && ch.traces.length) ||
        ch.aircraft !== (ch.kind === 'VACH' ? 'rotary' : 'fixed') || ch.traces.length > MAX_TRACES) return bad;
      if (!ch.traces.every(t => traceOk(t, ch.kind))) return bad;
      traces.push(...ch.traces.map(t => ({
        ...t,
        chart: ch.kind
      })));
    }
    if (res.state === 'ok' ? !traces.length : traces.length) return bad;
    return res.state === 'ok' ? {
      state: 'ok',
      built: res.built || null,
      traces
    } : {
      state: res.state
    };
  }

  /** Les tracés relus d'un terrain, pour la Carte : acceptTraces(la réponse du lanceur). Un lanceur occupé est redemandé comme pour circuits(). Rien n'est gardé. */
  async function traces(job, icao, o = {}) {
    if (typeof job === 'string') return only(job);
    if (typeof icao !== 'string' || !ICAO.test(icao)) return refuse('bad-icao');
    const tries = int(o.tries, 1, 8) ? o.tries : 4,
      wait = typeof o.wait === 'function' ? o.wait : ms => new Promise(r => setTimeout(r, ms));
    for (let i = 0; i < tries; i++) {
      let res;
      try {
        res = await job({
          set: 'base',
          verb: 'charts',
          args: {
            action: 'traces',
            icao
          }
        });
      } catch {
        return only('unavailable');
      }
      const a = acceptTraces(res);
      if (a.state !== 'busy') return ['none', 'stale'].includes(a.state) ? a : answered(a, res?.ok === false ? res : job.answer);
      if (i < tries - 1) await wait(250 * 2 ** i);
    }
    return answered({
      state: 'busy'
    }, job.answer);
  }

  /** SOG-0889 (b), la ligne « Tracés relus » de Données : les trois comptes du lanceur (base/charts { action: 'review' }, lecture seule, ni chemin ni tracé). Forme FERMÉE de tools/aero_traces.py review_state :
   *  { state: 'ok', present, built, reviewed (terrains relus), stale (« à relire » : leur VAC a changé), notYet (pas encore relus), since (relus depuis la dernière lecture des cartes ; null = trop pour les compter),
   *  outdated (la relecture de l'auteur est plus récente que la dernière lecture des cartes), first (le terrain où ouvrir l'atelier : le premier à relire, sinon le premier pas encore relu ; null si rien à faire) }. */
  function acceptReview(res) {
    const bad = refuse('bad-shape');
    if (!plain(res)) return accept(res, '');
    if (res.ok === false) return accept(res, '');
    const KEYS_R = ['ok', 'present', 'built', 'reviewed', 'stale', 'notYet', 'since', 'outdated', 'first'],
      MAX_AD = 5000;
    if (res.ok !== true || Object.keys(res).length !== KEYS_R.length || !KEYS_R.every(k => own(res, k))) return bad;
    if (typeof res.present !== 'boolean' || typeof res.outdated !== 'boolean' || (res.built !== null && (typeof res.built !== 'string' ||
        !BUILT.test(res.built))) || !['reviewed', 'stale', 'notYet'].every(
        k => int(res[k], 0, MAX_AD)) || (res.since !== null && !int(res.since, 0, MAX_AD)) || (res.first !== null && (typeof res.first !==
        'string' || !ICAO.test(res.first)))) return bad;
    if ((res.stale + res.notYet === 0) !== (res.first === null) || (!res.present && (res.reviewed + res.stale + res.notYet > 0 || res
        .outdated))) return bad;
    return {
      state: 'ok',
      present: res.present,
      built: res.built,
      reviewed: res.reviewed,
      stale: res.stale,
      notYet: res.notYet,
      since: res.since,
      outdated: res.outdated,
      first: res.first
    };
  }

  /** Les comptes de la relecture, pour Données : acceptReview(la réponse du lanceur). Un lanceur occupé est redemandé comme pour traces(). Rien n'est gardé. */
  async function review(job, o = {}) {
    if (typeof job === 'string') return only(job);
    const tries = int(o.tries, 1, 8) ? o.tries : 4,
      wait = typeof o.wait === 'function' ? o.wait : ms => new Promise(r => setTimeout(r, ms));
    for (let i = 0; i < tries; i++) {
      let res;
      try {
        res = await job({
          set: 'base',
          verb: 'charts',
          args: {
            action: 'review'
          }
        });
      } catch {
        return only('unavailable');
      }
      const a = acceptReview(res);
      if (a.state !== 'busy') return a;
      if (i < tries - 1) await wait(250 * 2 ** i);
    }
    return only('busy');
  }

  /** SOG-0843 (14 déc.) : la lecture des PDF du lanceur de CE poste est-elle installée ? (verbe `pdf/status`, lecture seule, rien n'est lu ni installé) : { state: 'ok', ready } | l'état d'accès
   *  ('no-launcher', 'paired') | { state: 'unavailable' } ; `ready` : le groupe « vectors » (pdfplumber), ce que le calage automatique d'une VAC exige ; l'écran ne parle de la lecture des PDF que quand ce verbe le dit. */
  async function pdfReady(job) {
    if (typeof job === 'string') return only(job);
    try {
      const r = await job({
        set: 'pdf',
        verb: 'status',
        args: {}
      });
      // `cause` : le CODE fermé de ce qui manque (absent | old | new), seulement quand la lecture n'est pas prête ; tout autre contenu : null (la phrase est celle de frame/lib/pdf_cause.js)
      return plain(r) && plain(r.ready) && typeof r.ready.vectors === 'boolean' ? {
        state: 'ok',
        ready: r.ready.vectors,
        cause: !r.ready.vectors && plain(r.cause) && CAUSE_CODES.includes(r.cause.vectors) ? r.cause.vectors : null
      } : {
        state: 'unavailable'
      };
    } catch {
      return only('unavailable');
    }
  }

  /** Les deux cartes de l'atlas VFR du SIA : la VAC d'un terrain (`AD-2.<OACI>`, quatre signes) et la carte d'hélistation (VACH, `AD-3.<code>`, le code du terrain ou celui de l'hélistation, `LFnnn`) ; l'adresse d'une carte du cycle `cycle` (« AAAA-MM-JJ »), composée ici comme tools/proc_sia.py vac_url, ou null. */
  const ATLAS = {
    VAC: {
      code: /^[A-Z0-9]{4}$/,
      file: k => `VAC/AD/AD-2.${k}`
    },
    VACH: {
      code: /^(LF\d{3}|[A-Z0-9]{4})$/,
      file: k => `VACH/AD/AD-3.${k}`
    }
  };
  const atlasUrl = (kind, k, cycle) => {
    const [y, m, d] = String(cycle).split('-');
    return MON[+m - 1] ? `https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_${d}_${MON[+m - 1]}_${y}/Atlas-VAC/PDF_AIPparSSection/${ATLAS[kind].file(k)}.pdf` : null;
  };

  /** La carte de l'atlas de CE poste, d'après les pages lues (SOG-0851 ; `read` : le rendu de link() ; `kind` : 'VAC' ou 'VACH') : [adresse, cycle] ou null. La page est celle du PDF publié de ce nom (titre pris du nom) ; l'adresse est celle de l'atlas du SIA du cycle de son dossier. */
  function vacOf(read, icao, kind = 'VAC') {
    const k = String(icao || '').trim().toUpperCase(),
      stem = kind === 'VACH' ? `AD-3.${k}` : `AD-2.${k}`,
      p = read?.state === 'ok' && ATLAS[kind]?.code.test(k) ? read.pages.find(x => x.genreFrom === 'published' && x.genres.includes(
        kind) && x.title === stem && x.cycle) : null,
      url = p ? atlasUrl(kind, k, p.cycle) : null;
    return url ? [url, p.cycle] : null;
  }

  /** Le détail d'une adresse de carte (`chartUrl(proc, { detail: true })`) : { url, cycle, outdated } ; `cycle` : « AAAA-MM-JJ » ou null (inconnu), `outdated` : antérieur au cycle en vigueur `current`.
   *  `chart: false` SEULEMENT quand `isChart` est `false` : l'adresse est le repli (la page source de la fiche, la page DATA de sa table de codage), pas une carte ; absent sinon (K2203). */
  function detail(url, c, isChart, current) {
    const cycle = typeof c === 'string' && CYCLE.test(c) ? c : null;

    return {
      url,
      cycle,
      outdated: !!cycle && cycle < current,
      ...(isChart === false ? {
        chart: false
      } : {})
    };
  }

  /** SOG-0909 (i) : UN seul lien de VAC (ou de VACH), celui du cycle EN VIGUEUR, SEULEMENT pour une carte CONNUE d'un cycle plus ancien (`url` de l'atlas, `c` son cycle) :
   *  [adresse, cycle] ou null (pas l'atlas, cycle inconnu ou déjà en vigueur, pas un terrain du SIA d'après `cat.siaRegionOf`) — une ligne promet une carte, un terrain sans carte connue n'en a pas. */
  function inForce(url, c, icao, cycle, cat) {
    const k = String(icao || '').trim().toUpperCase(),
      kind = /\/Atlas-VAC\/.*\/VACH\//.test(url) ? 'VACH' : 'VAC',
      older = /\/Atlas-VAC\//.test(url) && /^\d{4}-\d{2}-\d{2}$/.test(c) && c < cycle && ATLAS[kind].code.test(k) && cat?.siaRegionOf?.(k
        .slice(0, 4)),
      next = older ? atlasUrl(kind, k, cycle) : null;
    return next ? [next, cycle] : null;
  }

  /* SOG-0903 lot 2 (lot A du service des calages) : la FILE des cartes à vérifier, base/charts { action: 'queue' } (lecture seule, forme FERMÉE de tools/charts_queue.py : un champ de plus ou de moins refuse TOUTE la
     réponse), puis les terrains joints à leur nom et à leur position par la base. Aucune valeur lue ne devient un chemin, une commande ou du HTML (l'écran écrit par esc() ou textContent). */
  const Q_STATUSES = ['pending', 'verified', 'refused', 'not-a-map', 'nogrid', 'uncalibrated'],
    Q_JUDGED = ['pending', 'verified', 'refused'], // les statuts d'une carte qui porte un calage et sa méthode
    Q_METHODS = ['publisher', 'grid', 'manual', 'points', 'runway'],
    Q_CAUSES = ['base-unreadable', 'contradicted', 'few-graduations', 'no-auto', 'no-frame', 'no-points', 'no-position', 'not-to-scale',
      'points-disagree',
      'scale-break', 'skewed-graduations', 'zone-not-read', 'no-thresholds', 'unreadable', 'no-base'
    ],
    Q_REQUIRED = ['sha256', 'page', 'icao', 'kind', 'status', 'georef'],
    Q_OPTIONAL = ['name', 'runway', 'bytes', 'method', 'controlled', 'residualPt', 'points', 'cause', 'box', 'print', 'verdictAt',
      'verdict', 'source', 'delivery',
      'deliveredBehind', 'withdrawal', 'withdrawTo', 'notApplied', 'localOnly', 'facts', 'printedScale', 'titleFrom', 'tracks', 'drawing',
      'tracksNotApplied', 'tracksFound', 'tracksPrint', 'tracksWas', 'tracksWhy', 'control', 'dropped', 'droppedWhy', 'tried',
      'positionUnchecked', 'pages', 'gapPt', 'apart', 'sight', 'sightRead'
    ],
    Q_KINDS = ['good', 'bad', 'not-a-map',
      'manual'
    ], // le verdict qui s'applique à la carte (celui du pilote, ou celui LIVRÉ avec la suite : `source`)
    Q_DELIVERY = ['todo', 'exported', 'delivered',
      'local-only'
    ], // d'un verdict du pilote : à exporter, dans l'export (pas encore dans la suite), livré, ou qui reste sur ce poste (l'export le refuse)
    Q_NOT_APPLIED = ['print', 'edition', 'no-airport',
      'too-far'
    ], // un verdict livré qui ne s'applique pas : « faux » d'un autre calage (print), autre édition de la carte, terrain absent de la base (no-airport), carte trop loin de son terrain (too-far)
    MAX_CARDS = 20000,
    num = (v, lo, hi) => typeof v === 'number' && v >= lo && v <= hi; // NaN et Infinity échouent la comparaison

  const backOk = b => plain(b) && Object.keys(b).length === 2 && ['export', 'delivered'].includes(b.from) && Q_KINDS.includes(b.v);
  const boxOk = b => Array.isArray(b) && b.length === 4 && b.every(v => num(v, -MAX_COORD, MAX_COORD)) && b[2] - b[0] >= 1 && b[3] - b[
    1] >= 1;
  /** Le calage d'une carte : null, ou { frame: 'bl', box, corners (quatre [lon, lat]), blank? (1 à 4 rectangles dans la boîte) } ; false s'il est refusé. */
  function georefOk(g) {
    if (g === null) return true;
    if (!plain(g) || !['frame', 'box', 'corners'].every(k => own(g, k)) || !Object.keys(g).every(k => ['frame', 'box', 'corners', 'blank']
        .includes(k))) return false;
    if (g.frame !== 'bl' || !boxOk(g.box) || !Array.isArray(g.corners) || g.corners.length !== 4 || !g.corners.every(p => Array.isArray(
        p) && p.length === 2 && num(p[0], -180, 180) && num(p[1], -90, 90))) return false;
    if (own(g, 'blank')) {
      const b = g.box;
      if (!Array.isArray(g.blank) || g.blank.length < 1 || g.blank.length > MAX_BLANK) return false;
      return g.blank.every(r => Array.isArray(r) && r.length === 4 && r.every(v => num(v, -MAX_COORD, MAX_COORD)) && r[2] - r[0] >= 1 &&
        r[3] - r[1] >= 1 && r[0] >= b[0] - 1 && r[1] >= b[1] - 1 && r[2] <= b[2] + 1 && r[3] <= b[3] + 1);
    }
    return true;
  }
  /** Une carte revalidée (une copie), ou null : tools/charts_queue.py card(). Le statut dit ce que le calage peut être : `pending` porte une méthode ; `nogrid` et `uncalibrated` n'ont ni méthode ni calage. */
  function queueCard(c) {
    if (!plain(c) || !Q_REQUIRED.every(k => own(c, k)) || !Object.keys(c).every(k => Q_REQUIRED.includes(k) || Q_OPTIONAL.includes(k)))
      return null;
    if (typeof c.sha256 !== 'string' || !SHA.test(c.sha256) || !int(c.page, 1, MAX_PAGE) || typeof c.icao !== 'string' || !ICAO.test(c
        .icao) || !GENRES.includes(c.kind) || !Q_STATUSES.includes(c.status) || !georefOk(c.georef)) return null;
    if (own(c, 'name') && (typeof c.name !== 'string' || c.name.length > MAX_TITLE || BAD.test(c.name))) return null;
    if (own(c, 'runway') && (typeof c.runway !== 'string' || !RUNWAY.test(c.runway))) return null;
    if (own(c, 'bytes') && !int(c.bytes, 1, MAX_BYTES)) return null;
    if (own(c, 'sight') && (!['landing', 'approach'].includes(c.sight) || c.kind !== 'VAC' && c.kind !== 'VACH'))
      return null; // le mot de la page, tel que l'index le garde (SOG-1030), sur une VAC ou une VACH seulement
    if (own(c, 'sightRead') && (c.sightRead !== true || c.kind !== 'VAC' && c.kind !== 'VACH'))
      return null; // SOG-1051 : « lue par un lecteur à jour », vrai seulement (jamais faux), sur une VAC ou une VACH
    if (own(c, 'titleFrom') && !['page', 'file'].includes(c.titleFrom) || own(c, 'tracks') && !['good', 'bad'].includes(c.tracks))
      return null;
    if (own(c, 'method') && !Q_METHODS.includes(c.method) || own(c, 'drawing') && c.drawing !== 'plan' || (c.method === 'runway' || c
        .cause === 'no-thresholds') && c.drawing !== 'plan')
      return null; // la feuille, liste fermée ; « seuils de piste » est celle du plan
    if (own(c, 'controlled') && c.controlled !== true) return null;
    if (own(c, 'residualPt') && (!num(c.residualPt, 0, MAX_RESIDUAL) || !own(c, 'controlled'))) return null;
    if (own(c, 'points') && !int(c.points, 0, 5000)) return null;
    if (own(c, 'pages') && !int(c.pages, 1, MAX_PAGE))
      return null; // le nombre de pages du PDF, tel que le lecteur du poste l'a gardé (l'entier de 1 à MAX_PAGE, jamais 0)
    if ((own(c, 'gapPt') || own(c, 'apart')) && (own(c, 'gapPt') && own(c, 'apart') || own(c, 'apart') && c.apart !== true || own(c,
          'gapPt') &&
        !num(c.gapPt, 3, 100000) || c.method !== 'publisher' || own(c, 'verdict')))
      return null; // notre calage s'écarte de celui de l'éditeur de tant de points de la page (au-delà de 3), ou place la carte ailleurs (cadres sans recouvrement) : sur une carte non jugée seulement (SOG-1039)
    if (own(c, 'printedScale') && !int(c.printedScale, 500, 2000000))
      return null; // l'échelle imprimée sur la page (1:n) : la taille de départ d'un calage à la main, jamais un calage
    // la mesure d'un calage par les points nommés (tools/iac_graticule.py fit_points), à côté de ce calage seulement : mètres du terrain par point de la page, virage (degrés), plus grand écart et décalage moyen des mots (points)
    if (own(c, 'facts') && (c.method !== 'points' || !plain(c.facts) || Object.keys(c.facts).sort().join() !== (own(c.facts, 'dropped') ?
          'bias,dropped,droppedWhy,metres,miss,turn' : 'bias,metres,miss,turn') ||
        (own(c.facts, 'dropped') && !(Array.isArray(c.facts.dropped) && c.facts.dropped.length >= 1 && c.facts.dropped.length <= 8 &&
          new Set(c.facts.dropped).size === c.facts.dropped.length && c.facts.dropped.every(n => typeof n === 'string' &&
            /^[A-Z0-9]{2,8}$/.test(n)) && plain(c.facts.droppedWhy) && Object.keys(c.facts.droppedWhy).sort().join() === [...c.facts
            .dropped
          ].sort().join() &&
          Object.values(c.facts.droppedWhy).every(w => w === 'scale-break' || w === 'contradicts'))) ||
        !num(c.facts.metres, 3, 2000) || !num(c.facts.turn, -180, 180) || !num(c.facts.miss, 0,
          MAX_RESIDUAL) || !Array.isArray(c.facts.bias) || c.facts.bias.length !== 2 || !c.facts.bias.every(v => num(v, -1000, 1000))))
      return null;
    if (own(c, 'dropped') || own(c,
        'droppedWhy'
      )) { // les symboles écartés de l'ajustement par les points nommés, et pourquoi : les deux ensemble, mêmes bornes que `facts.dropped`
      const n = c.dropped;
      if (!(Array.isArray(n) && n.length >= 1 && n.length <= 8 && new Set(n).size === n.length && n.every(s => typeof s === 'string' &&
            /^[A-Z0-9]{2,8}$/.test(s)) && own(c, 'droppedWhy') && plain(c.droppedWhy) &&
          Object.keys(c.droppedWhy).sort().join() === [...n].sort().join() && Object.values(c.droppedWhy).every(w => w ===
            'scale-break' || w === 'contradicts'))) return null;
    }
    if (own(c, 'tried') && !window.AeroDBChartUnread?.triedOk(c, Q_CAUSES)) return null; // les points nommés essayés, trop peu
    if (own(c, 'print') && (typeof c.print !== 'string' || !SHA.test(c.print))) return null;
    if (own(c, 'verdictAt') && (typeof c.verdictAt !== 'string' || !BUILT.test(c.verdictAt))) return null;
    if (own(c, 'cause') && (!Q_CAUSES.includes(c.cause) || Q_JUDGED.includes(c.status) || c.status === 'not-a-map' || c.cause ===
        'no-auto' && c.status !== 'uncalibrated'))
      return null; // `no-auto` : une page sans calage seulement (jamais « nogrid », dont la cause est no-frame)
    if (own(c, 'box') && !boxOk(c.box))
      return null; // sans calage, la boîte est la page entière (repère « bl », en points), pour la poser à la main ; elle ne dépend jamais du verdict (une page écartée la garde)
    if (Q_JUDGED.includes(c.status) ? !own(c, 'method') || c.georef === null : own(c, 'method') || c.georef !== null || own(c,
        'controlled') || own(c,
        'points') || own(c, 'gapPt') || own(c, 'apart')) return null;
    // le verdict qui s'applique : sa nature, d'où il vient (`source`, FERMÉ : jamais déduit par l'écran) et où il en est de sa livraison ; un verdict livré est livré
    if (own(c, 'verdict') !== own(c, 'source') || own(c, 'verdict') !== own(c, 'delivery') || own(c, 'verdict') && (!Q_KINDS.includes(c
        .verdict) || !['local',
        'delivered'
      ].includes(c.source) || !Q_DELIVERY.includes(c.delivery) || c.source === 'delivered' && (c.delivery !== 'delivered' || own(c,
        'verdictAt') || own(c,
        'deliveredBehind')) || c.source === 'local' && !own(c, 'verdictAt'))) return null;
    if (own(c, 'verdict') && (c.verdict === 'good' ? c.status !== 'verified' : c.verdict === 'bad' ? c.status !== 'refused' : c
        .verdict === 'not-a-map' ? c
        .status !== 'not-a-map' : c.status !== 'verified' || c.method !== 'manual')) return null;
    if (own(c, 'localOnly') !== (c.delivery === 'local-only') || own(c, 'localOnly') && !['not-exportable', 'no-airport', 'too-far']
      .includes(c.localOnly)) return null; // la cause d'un verdict qui reste sur ce poste, fermée
    if (own(c, 'deliveredBehind') && (c.deliveredBehind !== true || c.source !== 'local')) return null;
    if (own(c, 'positionUnchecked') && (c.positionUnchecked !== true || c.source !== 'delivered' || c.verdict !== 'manual'))
      return null; // un calage manuel livré, appliqué sans position pour le contrôler : seulement vrai
    if (own(c, 'withdrawal') && (!['todo', 'exported'].includes(c.withdrawal) || own(c, 'verdict') || own(c, 'verdictAt'))) return null;
    if (own(c, 'withdrawTo') && (c.source !== 'local' || !backOk(c.withdrawTo))) return null;
    if (own(c, 'tracksNotApplied') && (c.tracksNotApplied !== 'edition' || own(c, 'tracks') || own(c, 'drawing')))
      return null; // une autre édition de la carte : des tracés trouvés non jugés, un mot livré sous un autre fichier du même terrain et de la même page
    if (own(c, 'tracksFound') && (c.tracksFound !== true || own(c, 'drawing')))
      return null; // les tracés trouvés par le lecteur sur la page : seulement vrai (jamais faux), jamais sur la feuille d'un plan
    // l'empreinte des tracés montrés (16 hex) : avec les tracés trouvés seulement ; le mot qui ne vaut plus pour eux (`tracksWas` : son verdict, `tracksWhy` : `changed` = d'autres tracés, `old` = un mot d'avant l'empreinte)
    // vient des deux ensemble, jamais avec `tracks` (un mot qui s'applique) ni sans tracés trouvés
    if (own(c, 'tracksPrint') && (!own(c, 'tracksFound') || typeof c.tracksPrint !== 'string' || !/^[0-9a-f]{16}$/.test(c.tracksPrint)))
      return null;
    if (own(c, 'tracksWas') !== own(c, 'tracksWhy') || own(c, 'tracksWas') && (!['good', 'bad'].includes(c.tracksWas) || !['changed',
        'old'
      ].includes(c.tracksWhy) || own(c, 'tracks') || !own(c, 'tracksPrint')))
      return null;
    if (own(c, 'control') && (!['runway', 'scale'].includes(c.control) || c.method !== 'runway' || !own(c, 'residualPt')))
      return null; // ce qui a contrôlé le calage d'un plan : une seconde piste ou son échelle graphique
    if (own(c, 'notApplied') && (!Q_NOT_APPLIED.includes(c.notApplied) || own(c, 'verdict') || own(c, 'withdrawal') || c.notApplied ===
        'print' && c.status !== 'pending' && c
        .status !== 'uncalibrated' && c.status !== 'nogrid')) return null;
    if (c.status === 'verified' && c.method === 'manual' && !own(c, 'verdict') && !own(c, 'verdictAt'))
      return null; // un calage à la main est celui d'un verdict
    return {
      ...c,
      georef: c.georef === null ? null : {
        ...c.georef
      }
    };
  }
  /** La réponse de { action: 'queue' } revalidée : { state: 'ok', built, cards, cardsDropped (les cartes mal formées écartées, comptées), stale, truncated, tracksPending? (entier ≥ 1 : les PDF de VAC dont les tracés ne sont pas encore lus ; absent = tout est lu) } | { state: 'absent' | 'busy' | 'unavailable' } | { state: 'refused', reason }. */
  function acceptQueue(res) {
    if (!plain(res)) return only('unavailable');
    if (res.ok === false) {
      if (res.reason === 'busy') return only('busy');
      if (res.cancelled === true) return only('unavailable');
      return {
        state: 'refused',
        reason: typeof res.reason === 'string' && /^[a-z-]{1,40}$/.test(res.reason) ? res.reason : 'unreadable'
      };
    }
    if (res.ok !== true) return only('unavailable');
    if (res.present === false) return only('absent');
    const bad = refuse('bad-shape'),
      // `tracksPending` : clé OPTIONNELLE (la réponse d'un lanceur d'avant n'en a pas : 8 clés, 9 avec), entier ≥ 1 ; absente = tout est lu
      pending = own(res, 'tracksPending');
    if (res.present !== true || Object.keys(res).length !== 8 + pending || pending && !int(res.tracksPending, 1, 1e9) || !['built',
        'cards', 'stale', 'truncated', 'verdictsDropped', 'delivered'
      ]
      .every(k =>
        own(res, k)) || !int(res.verdictsDropped, 0, 1e9) || !plain(res.delivered) || Object.keys(res.delivered).length !== 4 || !int(res
        .delivered.far, 0, 1e9) || !int(res
        .delivered.entries, 0, 1e6) ||
      !int(res.delivered.dropped, 0, 1e9) || !(res.delivered.refused === null || typeof res.delivered.refused === 'string' &&
        /^[a-z-]{1,40}$/.test(res.delivered.refused)) ||
      typeof res.built !== 'string' || !BUILT.test(res.built) ||
      !Array.isArray(res.cards) || res.cards.length > MAX_CARDS || !int(res.stale, 0, 1e9) || !int(res.truncated, 0, 1e9)) return bad;
    // une carte mal formée (ou une seconde carte de la même page) est ÉCARTÉE et COMPTÉE (`cardsDropped`, jamais son contenu) : elle n'a aucun effet, ne prend la place d'aucune autre ; la STRUCTURE de la réponse, elle, refuse tout
    const cards = [],
      seen = new Set();
    let cardsDropped = 0;
    for (const c of res.cards) {
      const k = queueCard(c),
        key = k && `${k.sha256}:${k.page}:${k.drawing || ''}`;
      if (!k || seen.has(key)) {
        cardsDropped++;
        continue;
      }
      seen.add(key);
      cards.push(k);
    }
    return {
      state: 'ok',
      built: res.built,
      cards,
      cardsDropped,
      stale: res.stale,
      truncated: res.truncated,
      verdictsDropped: res.verdictsDropped,
      ...(pending ? {
        tracksPending: res.tracksPending
      } : {}),
      delivered: {
        ...res.delivered
      }
    };
  }
  /** La réponse de base/charts-verdict revalidée : { state: 'ok', card (la carte relue, ou null si la page n'existe plus), token? (le jeton d'« Annuler » : après un verdict, ou le retrait d'un verdict jamais enregistré) } | { state: 'busy' | 'unavailable' } | { state: 'refused', reason } (reason : `changed` (la carte a changé depuis celle qu'on a jugée : relire la file), `unknown`, `no-calage`, `too-many`, `too-large`, `bad-file`, `unreadable`, `unwritable`). */
  function acceptVerdict(res, undo) {
    if (!plain(res)) return only('unavailable');
    if (res.ok === false) return res.reason === 'busy' ? {
      state: 'busy'
    } : res.cancelled === true || res.reason === 'unavailable' ? {
      state: 'unavailable'
    } : {
      state: 'refused',
      reason: typeof res.reason === 'string' && /^[a-z-]{1,40}$/.test(res.reason) ? res.reason : 'unreadable'
    };
    const bad = refuse('bad-shape'),
      card = !own(res, 'card') ? undefined : res.card === null ? null : queueCard(res.card);
    const extra = undo === 'may' ? ['ok', 'card', 'token', 'withdrawTo'] : ['ok', 'card', 'token'],
      odd = own(res, 'withdrawTo') && !backOk(res.withdrawTo) || undo !== 'may' && own(res, 'token') === !!undo;
    if (res.ok !== true || card === undefined || res.card !== null && card === null || odd || Object.keys(res).some(k => !extra.includes(
        k)) ||
      own(res, 'token') && (typeof res.token !== 'string' || !/^[0-9a-f]{16}$/.test(res.token))) return bad;
    return {
      state: 'ok',
      card,
      ...Object.fromEntries(['token', 'withdrawTo'].filter(k => own(res, k)).map(k => [k, res[k]]))
    };
  }
  /** `res` avec la réponse du lanceur quand l'état n'est pas « ok » : l'écran la passe au cadre (ctx.launcher.state). */
  const answered = (res, answer) => res.state === 'ok' || answer === undefined ? res : Object.assign({}, res, {
    answer
  });
  /** Les deux gestes du service des calages (aerodb.js les range dans l'API, `chartsJob` : le travail du lanceur de CE poste) : `chartVerdict({ sha256, page, icao, print, verdict: 'good' | 'bad' | 'not-a-map' | 'manual', georef? (seulement avec 'manual') })` et `chartVerdictUndo(token)`. Une écriture n'est jamais rejouée : un lanceur occupé est dit `busy`, la page propose de recommencer. `job` : le travail du lanceur de CE poste, ou ce qui l'empêche. */
  const asked = (launcher, args) => typeof launcher?.request === 'function' ? launcher.request('charts-verdict', {
    json: args
  }) : undefined;
  async function send(chartsJob, args, undo, launcher) {
    const job = await chartsJob();
    if (typeof job === 'string') return only(job);
    try {
      // le canal des gestes atomiques (tools/atomic_gestures.py) : jamais derrière un travail ; `request` du cadre : { status, body } | null (sans réponse : rien n'est rejoué) ; sans la route (404) : le travail. La réponse est gardée avec tout état non « ok » : le cadre en dit la cause
      const r = await asked(launcher, args),
        said = r === null ? null : plain(r) && r.status !== 404 ? r.body : undefined,
        res = acceptVerdict(said !== undefined ? said : await job({
          set: 'base',
          verb: 'charts-verdict',
          args
        }), undo),
        answer = said !== undefined ? said : job.answer;
      return answered(res, answer);
    } catch {
      return only('unavailable');
    }
  }
  const verdict = async (chartsJob, v, launcher) => !plain(v) ? refuse('bad-args') : send(chartsJob, {
      action: 'set',
      ...Object.fromEntries(['sha256', 'page', 'icao', 'print', 'verdict', 'georef', 'drawing'].filter(k => own(v, k)).map(k => [k, v[
        k]]))
    }, false, launcher),
    verdictUndo = async (chartsJob, token, launcher) => typeof token !== 'string' ? refuse('bad-args') : send(chartsJob, {
      action: 'undo',
      token
    }, true, launcher);
  /** La livraison (SOG-0903 lot B2) : les verdicts du pilote qui partent avec la prochaine version. `chartDeliveryPlan()` : base/charts { action: 'delivery' } (lecture seule, forme FERMÉE de tools/charts_delivery.py) →
   *  { state: 'ok', repo (un dépôt git à la racine : le poste de l'auteur), toExport, exported, delivered, entries: [{ sha256, page, icao, verdict, kind, was? (le verdict retiré), name?, runway? }], truncated, dropped } | { state: 'busy' | 'unavailable' |
   *  'no-launcher' | 'paired' | 'refused' }. `chartDeliver()` : { ok: true, written } | { ok: false, reason, causes?: [{ file, count, cards: [{ icao, page?, kind?, name?, runway? }], more }] } (busy, no-repo, nothing, too-many, too-large, invalid, bad-file, unavailable, unwritable) ; `chartWithdraw({ sha256, page, icao })` et `chartWithdrawUndo(...)` : comme `chartVerdict`, la carte relue ({ state: 'ok', card }) ; raisons : unknown, no-delivered, local-verdict, export-unread, exported. Un refus dit sa cause en forme fermée (`causeOk`, `unread`). */
  const D_KINDS = ['good', 'bad', 'not-a-map', 'manual', 'withdrawn'],
    D_ROW = ['sha256', 'page', 'icao', 'verdict', 'kind'],
    D_SURE = ['inExport', 'matched', 'deliveredAbsent'], // absents d'un lanceur d'avant : « inconnu », la liste se lit
    D_REASONS = ['busy', 'no-repo', 'nothing', 'too-many', 'too-large', 'invalid', 'bad-file', 'unavailable', 'unwritable'];

  function deliveryRow(r) {
    if (!plain(r) || !D_ROW.every(k => own(r, k)) || !Object.keys(r).every(k => D_ROW.includes(k) || ['was', 'name', 'runway', 'drawing']
        .includes(
          k))) return null;
    if (own(r, 'drawing') && r.drawing !== 'plan') return null;
    if (typeof r.sha256 !== 'string' || !SHA.test(r.sha256) || !int(r.page, 1, MAX_PAGE) || typeof r.icao !== 'string' || !ICAO.test(r
        .icao) || !D_KINDS.includes(r.verdict) ||
      !GENRES.includes(r.kind) || own(r, 'was') !== (r.verdict === 'withdrawn') || own(r, 'was') && !Q_KINDS.includes(r.was)) return null;
    if (own(r, 'name') && (typeof r.name !== 'string' || r.name.length > MAX_TITLE || BAD.test(r.name))) return null;
    if (own(r, 'runway') && (typeof r.runway !== 'string' || !RUNWAY.test(r.runway))) return null;
    return {
      ...r
    };
  }
  const causeCard = r => plain(r) && !['sha256', 'verdict', 'was'].some(k => own(r, k)) && deliveryRow({
    sha256: '0'.repeat(64),
    page: 1,
    verdict: 'good',
    kind: 'OTHER',
    ...r
  }) !== null;
  const causeOk = x => plain(x) && Object.keys(x).length === 4 && ['verdicts', 'export', 'delivered'].includes(x.file) && int(x.count, 1,
    1e9) && int(x.more, 0, 1e9) && Array.isArray(x.cards) && x.cards.length <= 7 && x.cards.every(causeCard);
  const unread = r => Array.isArray(r?.cause) && r.cause.length <= 4 && r.cause.every(x => plain(x) && Object.keys(x).length === 2 && [
    'index', 'verdicts', 'export', 'delivered'
  ].includes(x.file) && ['absent', 'busy', 'unreadable', 'bad-file', 'too-large'].includes(x.why)) ? {
    cause: r.cause
  } : {};

  function acceptDelivery(res) {
    if (!plain(res)) return only('unavailable');
    if (res.ok === false) return {
      state: res.reason === 'busy' ? 'busy' : 'unavailable',
      ...unread(res)
    };
    const bad = refuse('bad-shape'),
      held = D_SURE.some(k => own(res, k)),
      keys = ['ok', 'repo', 'dropped', 'toExport', 'exported', 'delivered', 'localOnly', 'entries', 'truncated'].concat(held ? D_SURE :
      [], own(res, 'tracks') ? ['tracks'] : []); // les mots sur les tracés (SOG-0960), absents quand il n'y en a pas
    const tr = res
      .tracks, // { toExport, exported, delivered } : les trois comptes ou rien ; `notApplied` { absent, stale, other } : pourquoi des mots livrés ne s'appliquent pas ici
      na = plain(tr) && own(tr, 'notApplied') ? tr.notApplied : undefined;
    if (own(res, 'tracks') && !(plain(tr) && Object.keys(tr).length === (na === undefined ? 3 : 4) && ['toExport', 'exported',
        'delivered'
      ].every(k =>
        int(tr[k], 0, 1e6)) && (na === undefined || plain(na) && Object.keys(na).length === 3 && ['absent', 'stale', 'other'].every(k =>
        int(na[k], 0,
          1e6))))) return bad;
    if (res.ok !== true || Object.keys(res).length !== keys.length || !keys.every(k => own(res, k)) || typeof res
      .repo !== 'boolean' || !
      plain(res.dropped) || Object.keys(res
        .dropped).length !== 3 || !['local', 'delivered', 'export'].every(k => int(res.dropped[k], 0, 1e9)) || !int(res.toExport, 0,
        1e6) || !int(res.exported, 0, 1e6) || !int(res.localOnly, 0, 1e6) || !
      int(res.delivered, 0, 1e6) || !int(res.truncated, 0, 1e6) || !Array.isArray(res.entries) || res.entries.length > 2000 || held && !(
        int(res.inExport, 0, 1e6) && int(res.matched, 0, res.inExport) && typeof res.deliveredAbsent === 'boolean')) return bad;
    const rows = res.entries.map(deliveryRow);
    if (rows.includes(null)) return bad;
    return {
      state: 'ok',
      repo: res.repo,
      toExport: res.toExport,
      exported: res.exported,
      delivered: res.delivered,
      localOnly: res.localOnly,
      entries: rows,
      truncated: res.truncated,
      ...Object.fromEntries((held ? D_SURE : []).map(k => [k, res[k]])),
      ...(own(res, 'tracks') ? {
        tracks: JSON.parse(JSON.stringify(tr)) // des comptes seulement : copie
      } : {}),
      dropped: {
        ...res.dropped
      }
    };
  }
  const gestures = {
    chartVerdict: verdict,
    chartVerdictUndo: verdictUndo,
    chartDeliveryPlan: async chartsJob => {
      const job = await chartsJob();
      if (typeof job === 'string') return only(job);
      try {
        const res = await job({
          set: 'base',
          verb: 'charts',
          args: {
            action: 'delivery'
          }
        });
        // la réponse du lanceur (ou le plan qu'il refuse) est gardée avec tout état qui n'est pas « ok » : le cadre la classe (ctx.launcher.state) et dit la cause une fois
        return answered(acceptDelivery(res), res?.ok === false && D_REASONS.includes(res.reason) ? res : job.answer);
      } catch {
        return only('unavailable');
      }
    },
    chartDeliver: async (chartsJob, _none, launcher) => {
      const job = await chartsJob();
      if (typeof job === 'string') return {
        ok: false,
        reason: job
      };
      try {
        const args = {
            action: 'deliver'
          },
          said = await asked(launcher, args),
          r = said === null ? null : said && said.status !== 404 && !(said.status === 400 && said.body?.reason === 'invalid') ? said
          .body : await job({
            set: 'base',
            verb: 'charts-verdict',
            args
          }); // 400 « invalid » : un lanceur d'avant ce canal pour l'export (rien n'est écrit) : le travail
        return plain(r) && r.ok === true && (int(r.written, 1, 1e6) || r.written === 0 && int(r.tracks, 1, 1e6)) ? {
          ok: true,
          written: r.written,
          ...(own(r, 'tracks') && int(r.tracks, 1, 1e6) ? {
            tracks: r.tracks
          } : {})
        } : {
          ok: false,
          reason: plain(r) && r.ok === false && D_REASONS.includes(r.reason) ? r.reason : 'unavailable',
          ...(r?.reason === 'invalid' && Array.isArray(r.causes) && r.causes.length <= 3 && r.causes.every(causeOk) ? {
            causes: r.causes
          } : {}),
          ...unread(r)
        };
      } catch {
        return {
          ok: false,
          reason: 'unavailable'
        };
      }
    },
    chartTracks: (chartsJob, v, launcher) => withdrawing(chartsJob, v, 'tracks-set', launcher),
    chartTracksWithdraw: (chartsJob, v, launcher) => withdrawing(chartsJob, v, 'tracks-withdraw', launcher),
    chartWithdraw: (chartsJob, v, launcher) => withdrawing(chartsJob, v, 'withdraw', launcher),
    chartWithdrawUndo: (chartsJob, v, launcher) => withdrawing(chartsJob, v, 'withdraw-undo', launcher)
  };
  /** SOG-0960 : le verdict du pilote sur les tracés trouvés d'une page, à part du calage : `chartTracks({ sha256, page, icao, verdict: 'good' | 'bad', print? })` (`print` : l'empreinte des tracés que l'écran montrait, 16 hex ; le lanceur refuse `changed` si ce ne sont plus ceux de la page), `chartTracksWithdraw({ sha256, page, icao })` : la carte relue ({ state: 'ok', card }), jamais de jeton. */
  const withdrawing = async (chartsJob, v, action, launcher) => !plain(v) || action === 'tracks-set' && own(v, 'print') && (typeof v
    .print !== 'string' || !/^[0-9a-f]{16}$/.test(v.print)) ? refuse('bad-args') : send(chartsJob, {
      action,
      ...Object.fromEntries(['sha256', 'page', 'icao'].concat(action.startsWith('tracks-') ? [] : ['drawing'], action ===
        'tracks-set' ? ['verdict', 'print'] : []).filter(k => own(
        v, k)).map(k => [k, v[k]]))
    }, action === 'withdraw' ? 'may' : true,
    launcher); // jeton : seulement au retrait d'un verdict jamais enregistré ; aucun pour le verdict des tracés (SOG-0960)
  /** Les terrains des cartes : [{ icao, name?, lat?, lon? }] dans l'ordre des codes ; `named(icao)` rend ce que la base sait du terrain ({ name, lat, lon } ou rien) ; un terrain que la base ne connaît pas, ou dont la lecture échoue, n'a pas de nom ni de position.
   *  `known(codes)` : les terrains lus d'un coup dans l'index léger du lanceur (aerodb.js, launcher_index.js airfields : Map code →
   *  terrain) ; `named` ne sert qu'aux codes qu'il ne porte pas (des centaines de terrains un à un : des dizaines de secondes). */
  async function queueAirfields(cards, named, known) {
    const codes = [...new Set(cards.map(c => c.icao))].sort(),
      held = typeof known === 'function' && codes.length ? await Promise.resolve().then(() => known(codes)).catch(() => null) : null,
      out = [];
    for (const icao of codes) {
      let a = null;
      try {
        a = held instanceof Map && held.has(icao) ? held.get(icao) : typeof named === 'function' ? await named(icao) : null;
      } catch {
        a = null;
      }
      const r = plain(a) ? a : {};
      out.push({
        icao,
        ...(typeof r.name === 'string' && r.name.length <= MAX_TITLE && !BAD.test(r.name) ? {
          name: r.name
        } : {}),
        ...(num(r.lat, -90, 90) && num(r.lon, -180, 180) ? {
          lat: r.lat,
          lon: r.lon
        } : {})
      });
    }
    return out;
  }
  /** SOG-0954 : les cartes avec `links`, les fiches de procédures auxquelles chacune se rattache : [{ id, by }] (au plus 8 ; `by` dans pdf / name / chart), pour les terrains DEMANDÉS seulement (`icaos`, 8 au plus :
   *  une lecture de pages par terrain), par le link() de la Carte (api.chartPages), qu'une page soit calée ou non. Une feuille de plan n'en a pas ; un terrain illisible laisse ses cartes telles quelles. */
  async function queueLinks(cards, api, icaos) {
    const asked = [...new Set(Array.isArray(icaos) ? icaos : [])].filter(k => typeof k === 'string' && ICAO.test(k)).slice(0, 8),
      held = new Map();
    for (const icao of asked) {
      const r = await Promise.resolve(api.chartPages?.(icao)).catch(() => null);
      if (r?.state !== 'ok' || !Array.isArray(r.pages)) continue;
      for (const p of r.pages) held.set(`${icao}:${p.sha256}:${p.page}`, (Array.isArray(p.procedures) ? p.procedures : []).filter(x => plain(x) && typeof x
        .id === 'string' && x.id.length <= 200 && !BAD.test(x.id) &&
        Array.isArray(x.by)).map(x => ({
        id: x.id,
        by: x.by.filter(w => ['pdf', 'name', 'chart'].includes(w))
      })));
    }
    // 8 liens au plus par carte ; ce qui est coupé est DIT (`linksMore`), jamais tu : une carte de SID en porte souvent plus
    return cards.map(c => {
      if (!asked.includes(c.icao) || own(c, 'drawing')) return c;
      const all = held.get(`${c.icao}:${c.sha256}:${c.page}`) || [];
      return {
        ...c,
        links: all.slice(0, 8),
        ...(all.length > 8 ? {
          linksMore: all.length - 8
        } : {})
      };
    });
  }
  /** La file : acceptQueue(la réponse du lanceur) puis les terrains (l'index léger du lanceur, `index` : aerodb.js aeroIx, lu à la règle du
   *  cycle de la page `published` / `pickCycle`, puis `api.aerodromes` pour le reste) ; `job` est le travail du lanceur de CE poste (ou ce
   *  qui l'empêche : 'no-launcher', 'paired') ; un lanceur occupé est redemandé comme pour read() de chart_pages.js. */
  async function queue(job, api, o = {}, index = null, published = null, pickCycle = null) {
    if (typeof job === 'string') return only(job);
    const tries = int(o.tries, 1, 8) ? o.tries : 4,
      wait = typeof o.wait === 'function' ? o.wait : ms => new Promise(r => setTimeout(r, ms));
    // les terrains de la file : l'index léger du lanceur d'un coup (launcher_index.js airfields), à la règle du cycle que la page lit
    const known = typeof index === 'function' ? codes => Promise.resolve(index()).then(ix => ix?.airfields(codes, published,
      pickCycle)) : null;
    for (let i = 0; i < tries; i++) {
      let res;
      try {
        res = await job({
          set: 'base',
          verb: 'charts',
          args: {
            action: 'queue'
          }
        });
      } catch {
        return only('unavailable');
      }
      const a = acceptQueue(res);
      // la borne de chartOriginal (bound) vaut aussi pour les cartes de la file, ce que queueCard vient de valider (`bytes` : un entier de 1 à MAX_BYTES) : sans elle, aucune planche de la file n'était lisible (« unknown »)
      if (a.state === 'ok') {
        QUEUED.clear(); // la table de la file est remplacée en entier par chaque file lue
        for (const c of a.cards)
          if (int(c.bytes, 1, MAX_BYTES)) QUEUED.set(`${c.sha256}:${c.page}`, c.bytes);
      }
      if (a.state === 'ok') return {
        ...a,
        cards: await queueLinks(a.cards, api, o.links),
        airfields: await queueAirfields(a.cards, async icao => (await api.aerodromes({
          icao
        }))[0], known)
      };
      if (a.state !== 'busy') return a;
      if (i < tries - 1) await wait(250 * 2 ** i);
    }
    return only('busy');
  }

  /** Les pages d'un terrain lues sur CE poste et liées à ses fiches (aerodb.js chartPages) : read() puis link() ; `procedures`, `procEntry`, `procLib` : ce que charted() lit des fiches ; `cycle` : le cycle en vigueur. */
  async function pages(job, icao, procedures, procEntry, procLib, cycle) {
    const k = String(icao || '').trim().toUpperCase(),
      r = await read(job, k);
    return r.state === 'ok' ? link(r, await charted(k, procedures, procEntry, procLib), cycle) : r;
  }

  /** La taille de l'original d'une page superposable déjà rendue par link() (l'index), 0 sinon. */
  const bound = (sha256, page) => DRAWN.get(`${sha256}:${page}`) || QUEUED.get(`${sha256}:${page}`) || 0;
  const once = (k, f) => window.AeroDBChartFlight ? window.AeroDBChartFlight.flight.once(k, f) : f();
  window.AeroDBChartPages = {
    GENRES,
    bound,
    GENERIC,
    accept,
    nameIn,
    overlay,
    link,
    read,
    pages: (job, icao, ...a) => once('page:' + String(icao || '').trim().toUpperCase(), () => pages(job, icao, ...a)),
    acceptLocal,
    readCause,
    local: (job, inForce, o) => once('local', () => local(job, inForce, o)),
    pdfReady,
    acceptCircuits,
    circuitVerdicts,
    circuits,
    acceptCircuitText,
    circuitText,
    acceptTraces,
    traces,
    acceptReview,
    review,
    acceptQueue,
    acceptVerdict,
    acceptDelivery,
    gestures,
    verdict,
    verdictUndo,
    queue,
    VERDICTS,
    WHY,
    CHECK,
    vacOf,
    inForce,
    detail,
    calageState,
    chartOverlay,
    charted,
    chartsOnly,
    offered
  };
})();
