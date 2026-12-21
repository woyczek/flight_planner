(() => {
  'use strict';
  // V3 aerodb — base des types d'aéronefs (frame/aerodb/SPEC.md § 4) : code de données pur, sans DOM ni texte
  // d'interface, porté de shared/aircraft_catalog.js (canonical, related, record, classify, codeOf, displayName) et de
  // shared/fuel_reference.js (estimate) ; opère sur les objets lus (base OACI, performances), jamais sur des globales.
  // API : window.AeroDBAircraft.create({ db, perf, fleet }) → { canonical, related, record, classify, codeOf,
  //   displayName, label, perf, minRunway, gaps, estimate, search, size } ; db : base des types ({ CODE: fiche, __aliases }) ; perf :
  //   performances ({ CODE: fiche EUROCONTROL / SimBrief / Airframe DB }) ; fleet : [{ type, variant }] facultative.
  if (window.AeroDBAircraft) return;
  /** Texte réduit à ses lettres et chiffres en majuscules, accents retirés (« Phénix » → PHENIX). */
  const fold = s => String(s ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').toUpperCase().replace(/[^A-Z0-9]/g, '');
  // noms d'usage des missions (militaires, commerciaux), absents des alias de la base ; la valeur passe encore par eux
  const USAGE = {
    H225: 'EC25',
    H225M: 'EC25',
    EC725: 'EC25',
    CARACAL: 'EC25',
    E3F: 'E3CF',
    AWACS: 'E3CF',
    MRTT: 'A332',
    A330: 'A332',
    A330MRTT: 'A332',
    PHENIX: 'A332',
    C130J: 'C30J',
    C130J30: 'C30J',
    SUPERHERCULES: 'C30J',
    RAFALE: 'RFAL',
    MIRAGE2000: 'MIR2',
    ATLAS: 'A400M',
    A400M: 'A400',
    H120: 'EC20',
    H125: 'AS50',
    H130: 'EC30',
    H135: 'EC35',
    H145: 'EC45',
    H175: 'EC75',
    E2C: 'E2',
    HAWKEYE: 'E2',
    RQ9P: 'Q9',
    MQ9: 'Q9',
    REAPER: 'Q9',
    CAIMAN: 'NH90',
    TIGRE: 'TIGR',
    // la famille DHC-8 (« Dash 8 », nom du constructeur) : une recherche « DASH » ou « DHC » sort les quatre fiches même si le modèle de la base n'écrit pas ce mot
    DASH8100: 'DH8A',
    DASH8200: 'DH8B',
    DASH8300: 'DH8C',
    DASH8400: 'DH8D',
    DASH8Q400: 'DH8D',
    DHC8100: 'DH8A',
    DHC8200: 'DH8B',
    DHC8300: 'DH8C',
    DHC8400: 'DH8D'
  };
  // consommations de croisière de référence (shared/fuel_reference.js) : types nommés [kg/h, TAS kt, alias, source] et
  // classes OACI { L | M | H : [kg/h, TAS kt] } — ordres de grandeur, une estimation affichée comme telle par le module
  const TYPES = {
    A400: [4000, 400, ['A4M', 'A400M'], 'Airbus A400M : ≈ 8 700 km avec ≈ 50 t de carburant à ≈ 400 kt → ≈ 4 t/h'],
    C130: [2400, 290, ['C130H', 'C30J'], 'Lockheed C-130H : 4 × T56-A-15, ≈ 1 200-1 300 lb/h par moteur'],
    A332: [6000, 470, ['A330', 'KC30'], 'Airbus A330-200 / MRTT : 5,5 à 6,5 t/h selon la masse'],
    E3CF: [6000, 420, ['E3', 'E3F'], 'Boeing E-3F : 4 × CFM56-2 (≈ 12 000-13 000 lb/h)'],
    E2: [1100, 270, ['E2C', 'E2D'], 'Grumman E-2C/D : ≈ 2 400 lb/h en transit'],
    DH8D: [1100, 330, ['Q400'], 'Dash 8-400 : ≈ 1 000-1 200 kg/h'],
    FA50: [850, 450, [], 'Falcon 50 : 3 × TFE731-3, ≈ 1 800-1 900 lb/h'],
    PC24: [480, 420, [], 'Pilatus PC-24 : ≈ 1 000-1 100 lb/h'],
    B350: [360, 300, ['B300'], 'King Air 350 : ≈ 800 lb/h au FL250'],
    BE20: [290, 260, ['B200'], 'King Air 200 : ≈ 640 lb/h'],
    DHC6: [300, 150, [], 'Twin Otter : ≈ 650 lb/h'],
    E121: [220, 235, [], 'EMB-121 Xingu : ≈ 480 lb/h'],
    CL2T: [900, 180, ['CL415', 'CL215T'], 'Canadair CL-415 : transit ≈ 2 000 lb/h, écopage non compris'],
    RFAL: [2000, 480, ['RAFALE'], 'Rafale : ≈ 2 × 12 kN × 0,8 lb/lbf/h → ≈ 2 t/h'],
    MIR2: [1500, 480, ['M2000'], 'Mirage 2000 : ≈ 15 kN × 0,9 lb/lbf/h → ≈ 1,4-1,6 t/h'],
    PC21: [250, 300, [], 'Pilatus PC-21 : ≈ 530 lb/h'],
    TBM7: [180, 280, ['TBM700', 'TBM8', 'TBM9'], 'TBM 700 : ≈ 60 USgal/h'],
    PC6T: [130, 115, ['PC6'], 'PC-6 Turbo Porter : ≈ 280 lb/h'],
    Q9: [80, 170, ['MQ9', 'RQ9P'], 'MQ-9 Reaper : ≈ 170-180 lb/h'],
    CP10: [22, 130, ['CAP10'], 'CAP 10 : ≈ 30 L/h × 0,72 kg/L'],
    SR22: [46, 175, [], 'Cirrus SR22 : ≈ 17 USgal/h'],
    NH90: [650, 140, [], 'NH90 : ≈ 600-700 kg/h'],
    EC25: [680, 145, ['H225', 'H225M', 'EC725'], 'H225M Caracal : ≈ 650-700 kg/h'],
    AS32: [600, 135, ['AS332'], 'AS332 Super Puma : ≈ 600 kg/h'],
    PUMA: [580, 130, ['SA330'], 'SA330 Puma : ≈ 550-600 kg/h'],
    TIGR: [380, 130, ['TIGRE'], 'Tigre : ≈ 350-400 kg/h'],
    H160: [330, 145, [], 'H160 : ≈ 300-350 kg/h (classe 5-6 t biturbine)'],
    AS65: [330, 140, ['AS365', 'AS565', 'SA365'], 'Dauphin / Panther : ≈ 300-350 kg/h'],
    EC45: [220, 125, ['H145', 'EC145', 'BK17'], 'H145 : ≈ 200-240 kg/h'],
    EC35: [190, 120, ['H135', 'EC135'], 'H135 : ≈ 180-200 kg/h'],
    AS55: [190, 115, ['AS355'], 'AS355 Écureuil 2 : ≈ 190 kg/h'],
    AS50: [165, 120, ['AS350', 'H125'], 'AS350 Écureuil : ≈ 160-170 kg/h'],
    GAZL: [160, 120, ['SA342', 'SA341'], 'Gazelle : ≈ 150-170 kg/h'],
    EC20: [110, 110, ['EC120'], 'EC120 Colibri : ≈ 110 kg/h']
  };
  const CLASSES = {
    L1P: {
      L: [35, 130]
    },
    L2P: {
      L: [80, 170]
    },
    L1T: {
      L: [180, 260],
      M: [400, 260]
    },
    L2T: {
      L: [300, 250],
      M: [900, 290]
    },
    L4T: {
      M: [2400, 290],
      H: [4000, 380]
    },
    L1J: {
      L: [250, 330],
      M: [1500, 460]
    },
    L2J: {
      L: [500, 400],
      M: [2400, 450],
      H: [6000, 470]
    },
    L3J: {
      M: [1000, 450],
      H: [7000, 470]
    },
    L4J: {
      M: [2200, 400],
      H: [7500, 470]
    },
    H1P: {
      L: [40, 90]
    },
    H1T: {
      L: [160, 115],
      M: [400, 130]
    },
    H2T: {
      L: [250, 125],
      M: [650, 140],
      H: [1300, 140]
    }
  };
  const TYPE_ALIAS = (() => {
    const m = {};
    for (const [code, row] of Object.entries(TYPES)) {
      m[code] = code;
      for (const a of row[2]) m[fold(a)] ||= code;
    }
    return m;
  })();

  /** Nom d'affichage d'un modèle de la base OACI : référence et surnom d'abord, constructeur ensuite (« AS-350 Ecureuil —
   *  Airbus Helicopters ») ; référence purement numérique : constructeur devant (« Fokker 100 »). */
  function displayName(model) {
    const s = String(model || '').trim().replace(/\s+/g, ' ');
    if (!s) return '';
    const words = s.split(' ');
    let n = 0;
    while (n < words.length - 1 && /^[A-Z][A-Z&.'-]*$/.test(words[n]) && !/\d/.test(words[n])) n++;
    if (!n && words.length > 1 && /^[A-Z][a-z]+$/.test(words[0]) && /\d/.test(words[1])) n = 1;
    if (!n) return s;
    const pretty = w => /^(?:[A-Z]{2,3}|[A-Z]+&[A-Z]+)$/.test(w) && !/^(?:DE|LA|DU|DI|EL)$/.test(w) ? w : w.charAt(0) + w.slice(1)
      .toLowerCase();
    const maker = words.slice(0, n).map(pretty).join(' '),
      rest = words.slice(n).join(' ');
    return /^\d/.test(rest) ? `${maker} ${rest}` : `${rest} — ${maker}`;
  }

  /** Les noms des types livrés (AircraftDB/aircraft_names.tsv : code, constructeur, modèle, « proposé » ; # : commentaire) → Map code → { maker, model, proposed }.
   *  Texte livré mais lu comme non fiable : borné (64 Ko, 2 000 lignes, 80 signes par champ), une ligne mal formée est écartée. */
  function parseNames(text) {
    const out = new Map(),
      clean = s => String(s ?? '').replace(/[\u0000-\u001f\u007f<>]/g, '').trim().slice(0, 80);
    for (const line of String(text ?? '').slice(0, 65536).split(/\r?\n/, 2000)) {
      if (!line || line.startsWith('#')) continue;
      const [code, maker, model, flag] = line.split('\t').map(clean),
        k = String(code || '').toUpperCase();
      if (/^[A-Z0-9]{2,8}$/.test(k) && maker && model && !out.has(k)) out.set(k, {
        maker,
        model,
        proposed: flag === 'proposé'
      });
    }
    return out;
  }

  function create({
    db = {},
    perf = {},
    fleet = [],
    starter = [], // les codes livrés avec la suite (AircraftDB/aircraft_types.txt), proposés au rang « type » quand la base n'en a pas la fiche
    names = '' // leurs noms (AircraftDB/aircraft_names.tsv, texte) : « cess », « airbus » les trouvent sans base des types
  } = {}) {
    db ||= {};
    perf ||= {};
    const al = db.__aliases || {};
    /** Bout de la chaîne d'alias (A4M → A400M → A400). */
    const chase = c => {
      let x = c;
      for (let i = 0; i < 6 && al[x] && al[x] !== x; i++) x = al[x];
      return x;
    };
    /** Désignateur d'un code (alias suivis jusqu'au bout) ; le code normalisé s'il n'est pas un alias. */
    const canonical = code => chase(fold(code));
    /** Codes équivalents : le code, la chaîne d'alias, puis les alias qui renvoient au désignateur. */
    function related(code) {
      const out = [];
      let k = fold(code);
      for (let i = 0; i < 7 && k && !out.includes(k); i++) {
        out.push(k);
        if (!al[k] || al[k] === k) break;
        k = al[k];
      }
      const end = out[out.length - 1];
      if (end)
        for (const [a, b] of Object.entries(al))
          if (b === end && !out.includes(a)) out.push(a);
      return out;
    }
    /** Fiche de la base d'un code ; null si inconnu. */
    function record(code) {
      const k = canonical(code);
      return k && !k.startsWith('__') && db[k] && typeof db[k] === 'object' ? db[k] : null;
    }
    /** Classement d'un type (code ou fiche ; opts.description : description OACI seule) : { code, rec, icao, fpl, family,
     *  kind, engines, power, category, wing, wtc } — mêmes règles que la V2 (shared/aircraft_catalog.js). */
    function classify(input, {
      description
    } = {}) {
      const rec = input && typeof input === 'object' ? input : input ? record(input) : null,
        d = String(description ?? rec?.description ?? '').toUpperCase(),
        kind = rec?.kind === 'airship' || rec?.kind === 'balloon' ? rec.kind : '',
        family = kind ? 'B' : d[0] && 'LSAHGT'.includes(d[0]) ? d[0] : '',
        engines = kind ? +rec.engines || 0 : d[1] === 'C' ? 2 : parseInt(d[1], 10) || 0,
        power = kind ? String(rec.engine_type || '').toUpperCase() : d[2] && 'JTPER'.includes(d[2]) ? d[2] : '';
      const category = kind || !family ? 'other' : family === 'H' || family === 'G' ? 'helico' : power === 'J' ? 'jet' : power === 'T' ?
        'turboprop' : power === 'P' ? 'piston' : 'other';
      const code = rec?.tdesig ? fold(rec.tdesig) : typeof input === 'string' ? fold(input) : '';
      return {
        code,
        rec,
        icao: rec ? rec.icao !== false : null,
        fpl: rec?.icao === false ? rec.fpl || 'ZZZZ' : code,
        family,
        kind,
        engines,
        power,
        category,
        wing: kind ? 'lta' : 'HGT'.includes(family) && family ? 'rotary' : family === 'A' || family === 'S' ? 'amphibious' : family ===
          'L' ?
          'fixed' : '',
        wtc: String(rec?.wtc || '').toUpperCase()
      };
    }
    /** Désignateur OACI d'un type écrit en clair (« A330 MRTT Phénix », « Rafale B — Patrouille ») ; '' si rien. */
    function codeOf(text) {
      const words = String(text || '').split(/[\s/,;+()—–]+/).map(fold).filter(w => w.length >= 2 && /[A-Z]/.test(w));
      const hit = k => !k ? '' : db[k] && !k.startsWith('__') && !db[k].local ? chase(k) : al[k] ? chase(k) : USAGE[k] ? chase(USAGE[k]) :
        '';
      const whole = fold(text);
      for (const r of fleet || [])
        if (whole && r.type && (fold(r.variant) === whole || fold(r.type) === whole)) return hit(fold(r.type)) || chase(fold(r.type));
      for (const k of [whole, ...words.slice(1).map((w, i) => words[i] + w), ...words]) {
        const c = hit(k);
        if (c) return c;
      }
      for (const w of words.filter(x => x.length >= 4)) {
        const found = Object.keys(db).filter(k => !k.startsWith('__') && fold(String(db[k]?.model || '').split(/\s+/).at(-1)) === w);
        if (found.length === 1) return chase(found[0]);
      }
      return '';
    }
    /** Libellé « Nom d'usage (CODE) » d'un code ; le code seul s'il est inconnu. */
    const given = parseNames(names),
      // les codes : un tableau, ou le texte du fichier livré (un code par ligne, # : commentaire)
      starterSet = new Set(typeof starter === 'string' ? starter.split(/\r?\n/).map(l => l.trim().toUpperCase()).filter(l =>
        /^[A-Z0-9]{2,4}$/.test(l)) : starter),
      /** Le nom livré d'un code de la liste livrée (« Cessna 172 Skyhawk ») ; '' sans nom. */
      shipped = k => {
        const d = starterSet.has(k) && given.get(k);
        return d ? fold(d.model).startsWith(fold(d.maker)) ? d.model : `${d.maker} ${d.model}` : '';
      };
    const label = code => {
      const r = record(code),
        k = canonical(code);
      return r?.model ? `${displayName(r.model)} (${k})` : shipped(k) ? `${shipped(k)} (${k})` : k;
    };
    /** Fiche de performances d'un code (rangée sous l'un de ses codes équivalents) ; null si aucune. */
    const perfOf = code => related(code).map(k => perf[k]).find(Boolean) || null;
    /** Catégorie de sillage : MTOW EUROCONTROL, sinon Airframe DB, sinon base des types (« L/M » : L). */
    const wtcOf = (row, apd, adb) => {
      const mtow = +apd?.takeoff?.mtowKg || +adb?.mtowKg || 0;
      if (mtow > 0) return mtow < 7000 ? 'L' : mtow < 136000 ? 'M' : 'H';
      const w = String(row?.wtc || '').toUpperCase()[0];
      return w && 'LMH'.includes(w) ? w : '';
    };
    /** Hélicoptère : plafond pratique par classe (piston 12 000 ft, monoturbine 16 000, biturbine 20 000 — Airframe DB
     *  donne parfois un plafond d'avion, 27 926 ft pour un H145), niveau de croisière économe bas (3 000 ft), et, sans
     *  type connu, consommation et vitesse typiques par masse maximale. */
    const HELI_CEIL = {
        P: 12000,
        '1T': 16000,
        '2T': 20000
      },
      HELI_MASS = [
        [1500, 45, 100],
        [3000, 170, 120],
        [4000, 230, 125],
        [7500, 480, 145],
        [12000, 700, 140],
        [Infinity, 1300, 140]
      ];

    function heliOf(est, cls, apd, adb) {
      const c = String(cls || '').toUpperCase(),
        cap = /P$/.test(c) ? HELI_CEIL.P : /^.1T/.test(c) ? HELI_CEIL['1T'] : HELI_CEIL['2T'],
        mtow = +apd?.takeoff?.mtowKg || +adb?.mtowKg || 0,
        byMass = est.basis === 'class' && mtow > 0 ? HELI_MASS.find(r => mtow < r[0]) : null;
      return {
        ...est,
        ...(byMass ? {
          kgPerHour: byMass[1],
          tasKt: adb?.cruiseKt > 0 && adb.cruiseKt < 200 ? adb.cruiseKt : byMass[2],
          src: `${est.src}; helicopter of ${Math.round(mtow)} kg`
        } : {}),
        category: 'helico',
        ceilingFt: Math.min(est.ceilingFt > 0 ? est.ceilingFt : cap, cap),
        ecoFt: 3000
      };
    }
    /** Hélicoptère d'après la classe OACI (H… ; G : autogire) ou le tableau des types. */
    const HELI_TYPES = new Set(['NH90', 'EC25', 'AS32', 'PUMA', 'TIGR', 'H160', 'AS65', 'EC45', 'EC35', 'AS55', 'AS50', 'GAZL', 'EC20']);
    /** Estimation de la consommation de croisière (type nommé, sinon classe OACI et sillage) : { kgPerHour, tasKt,
     *  ceilingFt, basis: 'type' | 'class', code, cls, wtc, src, category, ecoFt? } ; un hélicoptère reçoit son plafond
     *  pratique et son niveau économe (heliOf) ; null si ni le type ni sa classe ne sont connus. */
    function estimate(codes) {
      const e = estimate0(codes);
      if (!e) return null;
      const heli = /^[HG]/.test(e.cls) || HELI_TYPES.has(e.code) || [].concat(codes || []).some(k => classify(k)?.category === 'helico');
      if (!heli) return {
        ...e,
        category: [].concat(codes || []).map(k => classify(k)?.category).find(c => c && c !== 'other') || 'other'
      };
      const ks = [...new Set([].concat(codes || []).map(fold).filter(Boolean))],
        apd = ks.map(perfOf).find(Boolean) || null;
      return heliOf(e, e.cls || 'H2T', apd, apd?.airframedb || null);
    }

    function estimate0(codes) {
      const ks = [...new Set([].concat(codes || []).map(fold).filter(Boolean))],
        apd = ks.map(perfOf).find(Boolean) || null,
        adb = apd?.airframedb || null;
      for (const k of ks) {
        const row = record(k),
          code = TYPE_ALIAS[k] || TYPE_ALIAS[canonical(k)] || TYPE_ALIAS[fold(row?.tdesig)];
        if (code) {
          const [kg, tas, , src] = TYPES[code];
          return {
            kgPerHour: kg,
            tasKt: tas,
            ceilingFt: adb?.ceilingFt > 0 ? adb.ceilingFt : null,
            basis: 'type',
            code,
            cls: String(row?.description || ''),
            wtc: wtcOf(row, apd, adb),
            src
          };
        }
      }
      for (const k of ks) {
        const row = record(k),
          cls = String(row?.description || '').toUpperCase(),
          band = CLASSES[cls] || CLASSES[cls.replace(/^[AG]/, 'L')];
        if (!band) continue;
        const w = wtcOf(row, apd, adb),
          pick = band[w] ? w : ['M', 'L', 'H'].find(x => band[x]);
        return {
          kgPerHour: band[pick][0],
          tasKt: adb?.cruiseKt > 0 ? adb.cruiseKt : band[pick][1],
          ceilingFt: adb?.ceilingFt > 0 ? adb.ceilingFt : null,
          basis: 'class',
          code: row?.tdesig || k,
          cls,
          wtc: pick,
          src: `ICAO class ${cls} / ${pick}${adb?.cruiseKt > 0 ? '; Airframe DB TAS and ceiling' : ''}`
        };
      }
      return null;
    }
    /** Vrai si le modèle COMMENCE, à un début de mot, par le texte plié : « DASH 8 » (plié DASH8) trouve « DHC-8-400 Dash 8Q » — les mots qui suivent le début sont joints, comme le texte l'a été. */
    function modelStarts(model, q) {
      const words = String(model || '').split(/[\s/-]+/).map(fold).filter(Boolean);
      return words.some((_, i) => words.slice(i).join('').startsWith(q));
    }
    /** Types qui répondent au texte, dans cet ordre : désignateur qui commence par le texte ; alias ou nom d'usage
     *  (RAFALE, H145) qui commence par lui ; mot du modèle qui commence par lui ; [{ code, label }], n au plus. */
    function search(text, n = 20) {
      const q = fold(text);
      if (q.length < 2) return [];
      const ranks = [
          [],
          [],
          []
        ],
        put = (r, k) => k && db[k] && !ranks.some(l => l.includes(k)) && ranks[r].push(k);
      // un code livré que la base n'a pas : proposé par son code seul (sans nom : la base des types se construit sur chaque poste)
      const bare = [];
      for (const k of Object.keys(db)) {
        if (k.startsWith('__') || !db[k] || typeof db[k] !== 'object') continue;
        if (k.startsWith(q)) put(0, k);
        else if (modelStarts(db[k].model, q)) put(2, k);
      }
      for (const [a, b] of [...Object.entries(al), ...Object.entries(USAGE)])
        if (a.startsWith(q)) put(1, chase(b));
      const
        named = []; // un code livré dont le nom commence par le texte (« cess », « airbus ») : après ceux dont le code commence par lui
      for (const k of starterSet)
        if (!db[k] && !ranks.some(l => l.includes(k)))
          if (k.startsWith(q)) bare.push(k);
          else if (shipped(k) && modelStarts(shipped(k), q)) named.push(k);
      return [...ranks.flat(), ...bare, ...named].slice(0, n).map(code => ({
        code,
        label: label(code),
        ...(given.get(code)?.proposed && !db[code] ? {
          proposed: true
        } : {})
      }));
    }
    // SOG-0858 lot 1 : la longueur de piste minimale d'un type (pieds), d'où elle vient (code fermé). Ordre : la valeur saisie par le pilote, puis la
    // distance d'ATTERRISSAGE du catalogue (SimBrief landingM, sinon la distance d'atterrissage de l'APD EUROCONTROL), puis, en repli, la distance de
    // DÉCOLLAGE (SimBrief takeoffM, sinon l'APD) ; rien sinon. Les mètres sont convertis tels quels (aucun coefficient).
    const FT_PER_M = 3.28084,
      metres = v => Number.isFinite(+v) && +v > 0 ? +v : 0;
    /** Les distances du catalogue pour un code, en pieds : { landing, takeoff } (0 si absente) ; la première valeur des fiches équivalentes. */
    const catalogRunway = code => {
      const rows = related(code).map(k => perf[k]).filter(Boolean),
        first = pick => {
          for (const r of rows) {
            const m = metres(pick(r));
            if (m) return Math.round(m * FT_PER_M);
          }
          return 0;
        };
      return {
        landing: first(r => r.simbrief?.landingM) || first(r => r.landing?.distanceM),
        takeoff: first(r => r.simbrief?.takeoffM) || first(r => r.takeoff?.distanceM)
      };
    };
    /** `{ ft, origin }` : la longueur de piste minimale de `code` et son origine, 'pilot' | 'landing' | 'takeoff', ou `{ ft: null, origin: null }`.
     *  `sheet` (facultative) : la fiche, { minRunwayLengthFt, minRunwayOrigin }. Une valeur de la fiche l'emporte ; son origine n'est dite catalogue que
     *  si `minRunwayOrigin` vaut 'landing' ou 'takeoff' ET que le catalogue donne encore cette valeur (le pilote a pu la retoucher : 'pilot'). */
    const minRunway = (code, sheet) => {
      const own = metres(sheet?.minRunwayLengthFt),
        cat = catalogRunway(code),
        from = sheet?.minRunwayOrigin;
      if (own) {
        const ft = Math.round(own);
        return {
          ft,
          origin: (from === 'landing' || from === 'takeoff') && cat[from] === ft ? from : 'pilot'
        };
      }
      if (cat.landing) return {
        ft: cat.landing,
        origin: 'landing'
      };
      if (cat.takeoff) return {
        ft: cat.takeoff,
        origin: 'takeoff'
      };
      return {
        ft: null,
        origin: null
      };
    };
    const GAP_FIELDS = Object.keys(GAP_RULES),
      GAP_EFFECTS = [...new Set(GAP_FIELDS.flatMap(k => GAP_RULES[k].effects))],
      GAP_SOURCES = ['landing', 'takeoff', 'apd', 'simbrief', 'estimate'],
      GAP_MAX_ITEMS = 200,
      positive = v => Number.isFinite(+v) && +v > 0,
      has = (sheet, path) => {
        const v = path.split('.').reduce((o, k) => o?.[k], sheet);
        return typeof v === 'string' ? v.trim() !== '' : positive(v);
      };
    /** D'où le catalogue du type donne ce champ (un code de GAP_SOURCES), ou null. */
    const catalogueSource = (code, field) => {
      const rows = related(code).map(k => perf[k]).filter(Boolean),
        any = pick => rows.some(r => positive(pick(r))),
        est = () => estimate([code]);
      switch (field) {
        case 'minRunwayLengthFt': {
          const r = catalogRunway(code);
          return r.landing ? 'landing' : r.takeoff ? 'takeoff' : null;
        }
        case 'cruise.ceilingFt':
          return any(r => r.cruise?.ceilingFL) ? 'apd' : any(r => r.simbrief?.ceilingFt) ? 'simbrief' : positive(est()?.ceilingFt) ?
            'estimate' : null;
        case 'cruise.fuelFlowPerHour':
          return any(r => r.simbrief?.fuelflowKgh) ? 'simbrief' : positive(est()?.kgPerHour) ? 'estimate' : null;
        case 'cruise.tasKt':
          return any(r => r.cruise?.tasKt) ? 'apd' : any(r => r.simbrief?.mach || r.simbrief?.speedKt) ? 'simbrief' : positive(est()
            ?.tasKt) ? 'estimate' : null;
        case 'usableFuel':
          return any(r => r.simbrief?.maxFuelKg) ? 'simbrief' : null;
        case 'mtowKg':
          return any(r => r.simbrief?.mtowKg) ? 'simbrief' : any(r => r.takeoff?.mtowKg) ? 'apd' : null;
        case 'mlwKg':
          return any(r => r.simbrief?.mlwKg) ? 'simbrief' : null;
        default:
          return null;
      }
    };
    /** Les manques de `items` (au plus GAP_MAX_ITEMS : { id?, type, sheet? }, `sheet` la fiche ; sans fiche, le type seul) : `{ rows, counts, truncated }`, sans texte.
     *  rows : seulement les appareils qui ont un manque, { id, type, missing: [champ], covered: { champ: source }, blocks: [effet], degrades: [effet] } —
     *  `missing` : ce que la fiche n'a pas (un champ catalogue : ce que le catalogue n'a pas) ; `covered` : ce que le catalogue donne à la place ; `blocks` : les effets qui
     *  s'arrêtent (manque non couvert, `stop`) ; `degrades` : ceux qui retombent sur un défaut (manque non couvert, pas `stop`). counts : { items, blocked, degraded, multi
     *  (appareils à deux manques non couverts ou plus), byField, byEffect } sur les appareils examinés. `max` (1 à GAP_MAX_ITEMS, 200 par défaut) borne les lignes. */
    const gaps = (items, {
      max = GAP_MAX_ITEMS
    } = {}) => {
      const list = Array.isArray(items) ? items.slice(0, GAP_MAX_ITEMS) : [],
        cap = Math.max(1, Math.min(GAP_MAX_ITEMS, Math.floor(+max) || GAP_MAX_ITEMS)),
        rows = [],
        counts = {
          items: list.length,
          blocked: 0,
          degraded: 0,
          multi: 0,
          byField: {},
          byEffect: {}
        };
      let more = false;
      for (const it of list) {
        const sheet = it?.sheet && typeof it.sheet === 'object' ? it.sheet : null,
          type = String(it?.type || sheet?.icao || sheet?.type || '').toUpperCase().slice(0, 12),
          missing = [],
          covered = {},
          blocks = [],
          degrades = [];
        for (const f of GAP_FIELDS) {
          const rule = GAP_RULES[f],
            src = f === 'sheet' ? null : catalogueSource(type, f);
          if (rule.catalogue) {
            if (src) continue;
            missing.push(f);
          } else if (f === 'sheet' ? !sheet : !has(sheet, f)) {
            missing.push(f);
            if (src) covered[f] = src;
          } else continue;
          if (!covered[f]) {
            for (const e of rule.effects)(rule.stop ? blocks : degrades).includes(e) || (rule.stop ? blocks : degrades).push(e);
            counts.byField[f] = (counts.byField[f] || 0) + 1;
          }
        }
        for (const e of [...blocks, ...degrades]) counts.byEffect[e] = (counts.byEffect[e] || 0) + 1;
        if (blocks.length) counts.blocked++;
        if (degrades.length) counts.degraded++;
        if (missing.filter(f => !covered[f]).length > 1) counts.multi++;
        if (!missing.length) continue;
        if (rows.length >= cap) {
          more = true;
          continue;
        }
        rows.push({
          id: String(it?.id ?? '').slice(0, 64),
          type,
          missing,
          covered,
          blocks,
          degrades
        });
      }
      return {
        rows,
        counts,
        truncated: more || (Array.isArray(items) && items.length > GAP_MAX_ITEMS)
      };
    };
    return {
      canonical,
      related,
      record,
      classify,
      codeOf,
      displayName,
      label,
      perf: perfOf,
      minRunway,
      gaps,
      estimate,
      search,
      size: () => Object.keys(db).filter(k => !k.startsWith('__')).length
    };
  }

  // SOG-0858 lot 2 : les manques d'un ensemble d'appareils et ce qu'ils bloquent. Codes FERMÉS (champs, effets, sources) : aucun texte ; les mots sont ceux de
  // l'écran. La table champ → effets est une constante, gardée par un cas qui suit modules/fuel (K1573) ; `stop` : sans ce champ, l'effet s'arrête
  // (sinon il retombe sur une valeur par défaut ou se dégrade). Un champ « catalogue » (masses) n'est pas dans la fiche : il manque quand le catalogue ne le donne pas.
  const GAP_RULES = {
    sheet: {
      effects: ['level-auto'],
      stop: true
    },
    minRunwayLengthFt: {
      effects: ['altn-proposal', 'altn-runway-check'],
      stop: false // SOG-0858 (2)+(b) (Features, 19d5a1021): sans longueur de piste mini, les dégagements sont proposés quand même, chacun « piste non vérifiée » : l'effet se dégrade, il ne s'arrête plus
    },
    runwayType: {
      effects: ['runway-type'],
      stop: false
    },
    maxCrosswindKt: {
      effects: ['crosswind-limit'],
      stop: false
    },
    'cruise.ceilingFt': {
      effects: ['ceiling-bound'],
      stop: false
    },
    'cruise.fuelFlowPerHour': {
      effects: ['fuel-quote', 'level-auto'], // sans débit, pas de modèle de performances : « Auto » est refusé aussi
      stop: true
    },
    'cruise.tasKt': {
      effects: ['cruise-speed', 'level-auto',
        'fuel-quote'
      ], // sans TAS, rien n'est supposé (plus de 300 kt) : ni temps, ni devis, ni « Auto »
      stop: true
    },
    usableFuel: {
      effects: ['autonomy'],
      stop: false
    },
    mtowKg: {
      effects: ['mass-check-takeoff'],
      stop: false,
      catalogue: true
    },
    mlwKg: {
      effects: ['mass-check-landing'],
      stop: false,
      catalogue: true
    }
  };

  window.AeroDBAircraft = {
    create,
    parseNames,
    fold,
    displayName,
    USAGE,
    TYPES,
    CLASSES,
    RUNWAY_ORIGINS: ['pilot', 'landing', 'takeoff'], // les origines de minRunway, code fermé
    GAP_RULES // la table champ → effets de gaps (SOG-0858 lot 2)
  };
})();
