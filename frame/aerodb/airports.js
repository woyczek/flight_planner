(() => {
  'use strict';
  // V3 aerodb — the reader of the aerodromes that ship with the suite (frame/aerodb/airports_extract.json, made by tools/build_airports_extract.py from
  // OurAirports, public domain). Pure code: no DOM, no network, no write. Loaded by aerodb.js on the first question of `AeroDB.reference`.
  // API: window.AeroDBAirports = { parse(raw), merge(base, list), reference(env) }.
  //   parse(raw) → { ok: true, count, meta, has(icao), get(icao), rows() } | { ok: false, reason }   (reasons: 'shape' | 'rows' | 'meta')
  //   merge(base, list) → the base rows, then the rows of the list whose code is not in the base, each tagged `origin` ('base' | 'list').
  // The file is read as untrusted data (a data file may be replaced, and the pilot's station can serve its own): the shape is closed, every row is checked
  // again, a bad row is dropped and counted, never repaired.
  if (window.AeroDBAirports) return;
  const FIELDS = ['icao', 'name', 'city', 'country', 'lat', 'lon', 'kind', 'size'],
    MAX_ROWS = 40000, // the extract holds about 22 000 aerodromes: a file far above is not this file
    ICAO = /^[A-Z]{4}$/,
    COUNTRY = /^[A-Z]{2}$/,
    KINDS = new Set(['AD', 'HP']),
    SIZES = new Set(['L', 'M', 'S', 'W',
      'H'
    ]), // the size of the source in one letter: large, medium, small, seaplane base, heliport (`H` goes with kind `HP` and only with it)
    DAY = /^\d{4}-\d{2}-\d{2}$/,
    HEX = /^[0-9a-f]{64}$/,
    HOST = /^[a-z0-9.-]{3,80}$/;

  /** A text of the file or of the base as shown: no control or format character (bidirectional marks, zero-width spaces), no angle bracket (consumers write it with textContent, never as HTML), bounded. */
  const clean = (v, n) => typeof v === 'string' ? v.replace(
    /[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0,
    n) : '';

  /** A count of the provenance: a whole number, never negative. */
  const count = v => Number.isInteger(v) && v >= 0 && v < 1e9 ? v : 0;

  /** A text folded to its letters and digits in capitals, accents removed (« Phénix » → PHENIX): the search compares folded texts. */
  const fold = s => String(s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toUpperCase().replace(/[^A-Z0-9]/g, '');

  /** The provenance of the file, frozen, or null when it does not say where the data come from (a file without its provenance is refused). */
  function metaOf(raw) {
    const s = raw?.source;
    if (!s || typeof s !== 'object' || !Array.isArray(s.hosts) || !s.hosts.length || s.hosts.length > 4 || !s.hosts.every(h =>
        typeof h === 'string' && HOST.test(h)) ||
      !DAY.test(s.read || '') || !HEX.test(s.sha256 || '') || typeof s.licence !== 'string')
      return null;
    const c = s.counts && typeof s.counts === 'object' ? s.counts : {};
    return Object.freeze({
      hosts: Object.freeze([...s.hosts]),
      read: s.read,
      sha256: s.sha256,
      licence: clean(s.licence, 80),
      counts: Object.freeze({
        read: count(c.read),
        kept: count(c.kept)
      })
    });
  }

  /** One row of the file → its record, or null when the row is not valid (code, country, position and kind are checked again here). */
  function rowOf(r) {
    if (!Array.isArray(r) || r.length !== FIELDS.length) return null;
    const [icao, name, city, country, lat, lon, kind, size] = r;
    if (typeof icao !== 'string' || !ICAO.test(icao) || typeof country !== 'string' || !COUNTRY.test(country) || !KINDS.has(kind) || !
      SIZES.has(size) || (kind === 'HP') !== (size === 'H'))
      return null;
    if (typeof lat !== 'number' || typeof lon !== 'number' || !(Math.abs(lat) <= 90) || !(Math.abs(lon) <= 180)) return null;
    return Object.freeze({
      icao,
      name: clean(name, 120),
      city: clean(city, 80),
      country,
      lat,
      lon,
      kind,
      size
    });
  }

  /** The file as it was read → the aerodromes by code. The first row of a code stays (a repeated code is dropped: no duplicate, ever). */
  function parse(raw) {
    if (!raw || typeof raw !== 'object' || raw.schema !== 2 || !Array.isArray(raw.fields) || raw.fields.join() !== FIELDS.join()) return {
      ok: false,
      reason: 'shape'
    };
    if (!Array.isArray(raw.rows) || raw.rows.length > MAX_ROWS) return {
      ok: false,
      reason: 'rows'
    };
    const meta = metaOf(raw);
    if (!meta) return {
      ok: false,
      reason: 'meta'
    };
    const by = new Map();
    let dropped = 0;
    for (const r of raw.rows) {
      const rec = rowOf(r);
      if (!rec || by.has(rec.icao)) dropped++;
      else by.set(rec.icao, rec);
    }
    return {
      ok: true,
      count: by.size,
      dropped,
      meta,
      has: icao => by.has(icao),
      get: icao => by.get(icao) || null,
      rows: () => [...by.values()]
    };
  }

  /** The rows of the station's base and those of the list, without a duplicate: the base wins by code, the list adds only the codes the base does not have.
   *  A row is read by `icao` or `code`. The rows are not changed: the answer holds copies tagged with their `origin`. */
  function merge(base, list) {
    const out = [],
      seen = new Set(),
      take = (rows, origin) => {
        for (const r of Array.isArray(rows) ? rows : []) {
          const code = String(r?.icao || r?.code || '').toUpperCase();
          if (!code || seen.has(code)) continue;
          seen.add(code);
          out.push({
            ...r,
            origin
          });
        }
      };
    take(base, 'base');
    take(list, 'list');
    return out;
  }

  const CODE = /^[A-Z0-9]{3,4}$/, // a code the reference aerodrome can be asked for (the base also holds three-character codes)
    MAX_BYTES = 4 * 1024 * 1024; // the shipped file weighs about 1.6 MiB: a larger answer is not this file

  /** The file as text → its object, or null (absent, too large, not JSON). */
  async function fetchRaw(url) {
    const text = await fetch(url, {
      cache: 'no-cache'
    }).then(r => r.ok ? r.text() : null).catch(() => null);
    try {
      return text && text.length <= MAX_BYTES ? JSON.parse(text) : null;
    } catch {
      return null;
    }
  }

  /** The reference aerodrome of a station: which aerodrome a code means, and of which country. `env` = { url (the shipped file), raw (the file already read, for the benches),
   *  published() → the manifest, rows(zone) → the aerodromes of a zone ([] / 'late' / null as `suggest` reads them), num(v), zones (the catalogue of zones) }.
   *  → { ready(), preview(code), unreadable(), stale() }; the API of `AeroDB.reference` is documented in aerodb.js. */
  function reference(env) {
    let listP = null,
      baseP = null,
      list = null,
      base = null,
      prefixes = null, // the two-letter prefixes of the list → the countries that carry them, built once from the list
      settled = false;

    /** The list, read once; a file absent or refused is asked again next time. */
    let folded = null; // the list's names folded once (the search runs at every keystroke)
    const readList = () => listP ||= (async () => {
      const raw = env.raw === false ? null : env.raw || await fetchRaw(env
          .url), // `false`: a bench that wants no list at all (its invented base alone)
        got = raw ? parse(raw) : null;
      return got?.ok ? got : null;
    })().catch(() => null).then(v => {
      if (v) list = v;
      else listP = null;
      return v;
    });

    /** The codes of the base of the station: Map(code → { name, lat, lon, zone }), the zones published, and how much was read. */
    const readBase = () => baseP ||= (async () => {
      const ids = Object.keys((await env.published().catch(() => null))?.zones || {}),
        rows = new Map();
      let partial = false;
      await Promise.all(ids.map(async id => {
        const got = await env.rows(id).catch(() => null);
        if (!Array.isArray(got)) {
          partial = true; // late or failed: its codes are missing from this answer, the next one rereads them
          return;
        }
        for (const a of got) {
          const code = String(a?.icao || a?.code || a?.id || '').toUpperCase();
          if (CODE.test(code) && !rows.has(code)) rows.set(code, {
            name: clean(a.name, 120),
            lat: env.num(a.lat) ? +a.lat : null,
            lon: env.num(a.lon) ? +a.lon : null,
            zone: id
          });
        }
      }));
      return {
        rows,
        zones: new Set(ids),
        state: !ids.length ? 'none' : partial ? 'partial' : 'all'
      };
    })().catch(() => null).then(v => {
      if (!v || v.state === 'partial') baseP = null;
      if (v) base = v;
      return v;
    });
    return {
      async ready() {
        const [l, b] = await Promise.all([readList(), readBase()]);
        settled = true;
        return {
          list: !!l,
          count: l?.count || 0,
          base: b?.state || 'none',
          meta: l?.meta || null
        };
      },
      /** Where a code of the list is: { lat, lon, name, kind: 'aerodrome', listed: true } for `AeroDB.coords`, or null (not known, or no position). */
      place(icao) {
        const a = this.preview(icao)?.airport;
        const known = v => v !== null && v !== '' && Number.isFinite(+v); // une position ABSENTE (null) n'est pas 0 : `+null` vaut 0
        return a && known(a.lat) && known(a.lon) ? Object.freeze({
          lat: +a.lat,
          lon: +a.lon,
          name: a.name || '',
          kind: 'aerodrome',
          listed: true,
          origin: 'list'
        }) : null;
      },
      /** The aerodrome of a code as `AeroDB.aerodromes({ icao })` says it: the items the base found (`found`), else the row of the list, `{ icao, id, name, lat, lon, lite, listed, origin: 'list' }` (no altitude, no runway). */
      aerodromes(icao, found = []) {
        const p = found.length ? null : this.place(icao);
        return p ? [{
          icao: String(icao).trim().toUpperCase(),
          id: String(icao).trim().toUpperCase(),
          name: p.name,
          lat: p.lat,
          lon: p.lon,
          lite: true,
          listed: true,
          origin: 'list'
        }] : found;
      },
      /** The places that answer a text (`AeroDB.find`): the rows of the base (`rows`), then the aerodromes of the list whose code is not among them, ranked: the exact code first (before the
       *  base), then the code that starts with the text, the name or the city that starts with it, the name that contains it (three signs at least); each `{ label, lat, lon, name, kind: 'aerodrome',
       *  code, listed: true, origin: 'list' }`; `n` at most. The base alone when the list cannot be read. */
      async search(text, n = 40, rows = []) {
        const q = fold(text),
          l = q.length >= 2 ? await readList() : null;
        if (!l) return rows;
        const have = new Set(rows.filter(x => x?.kind === 'aerodrome').map(x => fold(x.code))),
          ranks = [
            [],
            [],
            [],
            [],
            []
          ];
        folded ||= l.rows().map(a => ({
          a,
          f: fold(a.name),
          c: fold(a.city)
        }));
        for (const {
            a,
            f,
            c
          }
          of folded) {
          if (have.has(a.icao)) continue;
          const r = a.icao === q ? 0 : a.icao.startsWith(q) ? 1 : f.startsWith(q) || c.startsWith(q) ? 2 : q.length >= 3 && f.includes(
            q) ? 3 : -1;
          if (r >= 0 && ranks[r].length < n) ranks[r].push({
            label: a.name ? `${a.icao} — ${a.name}` : a.icao,
            lat: a.lat,
            lon: a.lon,
            name: a.name || a.icao,
            kind: 'aerodrome',
            code: a.icao,
            listed: true,
            origin: 'list'
          });
        }
        return [...ranks[0], ...rows, ...ranks[1], ...ranks[2], ...ranks[3]].slice(0, n);
      },
      preview(icao) {
        const code = String(icao ?? '').trim().toUpperCase();
        if (!CODE.test(code)) return null;
        const rec = list?.get(code) || null,
          own = base?.rows.get(code) || null;
        if (!rec && !own) return null;
        const known = z => typeof z === 'string' && Object.hasOwn(env.zones, z), // a key of the manifest such as `__proto__` is no zone
          byCountry = rec && known(rec.country.toLowerCase()) ? rec.country.toLowerCase() : null,
          zone = own ? own.zone : byCountry,
          entry = known(zone) ? env.zones[zone] : null;
        return Object.freeze({
          icao: code,
          known: true,
          origin: own ? 'base' : 'list',
          airport: Object.freeze({
            name: own?.name || rec?.name || '',
            city: rec?.city || '',
            lat: own?.lat ?? rec?.lat ?? null,
            lon: own?.lon ?? rec?.lon ?? null,
            kind: rec?.kind || 'AD'
          }),
          country: rec?.country || (zone && zone.length === 2 ? zone.toUpperCase() : null),
          zone: entry ? zone : null,
          name: entry?.n ? Object.freeze([...entry.n]) : null,
          already: !!(zone && base?.zones.has(zone)),
          can: !!entry
        });
      },
      /** The countries the shipped list gives to a two-letter ICAO prefix, and which of them have a zone of the catalogue: { prefix, countries: ['NO', 'AQ'] (the most rows first, then by code), lead: 'NO' | null (the country
       *  that carries MORE THAN HALF of the rows of the prefix: ENxx has one Antarctic row; a tie, or no majority, has none), zones: [{ id: 'no', name: [fr, en, de, es] | null }] (the same order) }, frozen;
       *  `countries: []` for a prefix that no row of the list carries. null while the list is not read, or for something that is not two letters. It is what a lookup that found no aerodrome says of a code whose
       *  country the station does not hold (« zone to build »): never a position, never a country by guess: only the rows of the list. */
      byPrefix(prefix) {
        const p = String(prefix ?? '').trim().toUpperCase();
        if (!list || !/^[A-Z]{2}$/.test(p)) return null;
        if (!prefixes) {
          prefixes = new Map();
          for (const r of list.rows()) {
            const k = r.icao.slice(0, 2);
            if (!prefixes.has(k)) prefixes.set(k, new Map());
            prefixes.get(k).set(r.country, (prefixes.get(k).get(r.country) || 0) + 1);
          }
        }
        const counted = [...(prefixes.get(p) || [])].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1)),
          total = counted.reduce((n, x) => n + x[1], 0),
          countries = counted.map(x => x[0]),
          zones = countries.map(x => x.toLowerCase()).filter(z => Object.hasOwn(env.zones, z)).map(id => Object.freeze({
            id,
            name: env.zones[id].n ? Object.freeze([...env.zones[id].n]) : null
          }));
        return Object.freeze({
          prefix: p,
          countries: Object.freeze(countries),
          lead: counted.length && counted[0][1] * 2 > total ? counted[0][0] : null,
          zones: Object.freeze(zones)
        });
      },
      /** The list as parsed (see `parse`), read once, or null when it cannot be read: for the search (`suggest`), which indexes it. */
      list: readList,
      /** True when the answer is settled and there is neither the shipped list nor a base: the field cannot be checked and says so. Before `ready` answered: false. */
      unreadable: () => settled && !list && (!base || base.state === 'none'),
      /** A zone of the base changed: its codes are reread at the next question. */
      stale() {
        baseP = null;
      }
    };
  }
  window.AeroDBAirports = Object.freeze({
    parse,
    merge,
    reference
  });
})();
