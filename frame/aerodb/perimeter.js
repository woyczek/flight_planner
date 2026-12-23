// aerodb — the PERIMETER of an aerodrome (SOG-0381, lot 1): the controlled airspace that belongs to the aerodrome, found by GEOMETRY and by FAMILY, never by a link of the data (the published
// records hold no aerodrome code: `name` and `key` only). aerodb.js reads the records and loads this script at the first call of `perimeterOf` / `firOfCentre`; the functions here are pure
// (no read, no clock), so that a case runs them on an invented base.
//   · a TOWER takes the CTR that holds the point of the aerodrome; an APPROACH takes the TMA that holds it — each by FAMILY: the parts that contain the point are looked at; if they all carry the same
//     name, the part designator left out (« TMA RENNES 1 », « TMA RENNES 2 », « TMA RENNES PARTIE 3 »), the airspace is ALL the parts of that family — the outer floors that do not cover the
//     aerodrome included —; several different families = ambiguous = null (the screen says « Périmètre non connu de la base. »). A name that the cut cannot split (« BALE DELEG.ZURICH-AZ4 », no
//     whitespace before a designator) forms its own family: it is never merged with another name. The family is kept per TYPE (a CTR and a TMA of one name are two airspaces).
//   · a CENTRE (« LFFF_CTR ») takes the FIR whose published `code` is the 4 letters of the call sign; only a FIR that the base holds with that code (the AIXM 4.5 codeId, joined by sia_base.joinCodes).
// Never a default, never a guess: a point in no airspace, an ambiguous point, a name without a code: null, with the reason.
(function() {
  'use strict';
  if (window.AeroDBPerimeter) return;
  /** The trailing designator of a part: whitespace, then « 1 », « 2B », « 1.2 », « 3-4 », a lone letter, optionally after PARTIE / PART / PTIE / SECTEUR / SECTOR. */
  const PART = /\s+(?:(?:PARTIE|PART|PTIE|SECTEUR|SECTOR)\s*)?(?:\d+(?:[.\-/]\d+)?[A-Z]?|[A-Z])$/;
  const clean = n => String(n ?? '').replace(/\s+/g, ' ').trim().toUpperCase();
  /** The family of a name: the name with its trailing part designator cut; a name that the cut would empty, or that has no designator, is its own family. */
  function family(name) {
    const t = clean(name),
      f = t.replace(PART, '').trim();
    return f || t;
  }
  const finite = v => typeof v === 'number' && Number.isFinite(v);
  /** True if the point (lat, lon) is inside the ring [[lat, lon], …] (even-odd rule, degrees). */
  function inRing(ring, lat, lon) {
    if (!Array.isArray(ring)) return false;
    let inside = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const a = ring[i],
        b = ring[j];
      if (!Array.isArray(a) || !Array.isArray(b) || !finite(a[0]) || !finite(a[1]) || !finite(b[0]) || !finite(b[1])) return false;
      if ((a[0] > lat) !== (b[0] > lat) && lon < (b[1] - a[1]) * (lat - a[0]) / (b[0] - a[0]) + a[1]) inside = !inside;
    }
    return inside;
  }
  const holds = (space, lat, lon) => Array.isArray(space?.rings) && space.rings.some(r => inRing(r, lat, lon));
  /** The perimeter of ONE type at a point, among `spaces` (records as published: { type, name, rings, … }).
   *  → { family, parts: [record…] } | { family: null, parts: null, reason: 'none' | 'ambiguous' }. `parts` = every record of the type whose family is the one of the parts that contain the point. */
  function pick(spaces, type, lat, lon) {
    const own = (Array.isArray(spaces) ? spaces : []).filter(s => s && typeof s === 'object' && s.type === type);
    const fams = new Set();
    for (const s of own)
      if (holds(s, lat, lon)) fams.add(family(s.name));
    if (!fams.size) return Object.freeze({
      family: null,
      parts: null,
      reason: 'none'
    });
    if (fams.size > 1) return Object.freeze({
      family: null,
      parts: null,
      reason: 'ambiguous'
    });
    const [fam] = fams;
    // sorted by name, the numbers read as numbers (« 2 » before « 10 »): the reader of aerodb gets the records in the order of its spatial index, which says nothing
    const byName = (a, b) => clean(a.name).localeCompare(clean(b.name), 'en', {
      numeric: true
    });
    return Object.freeze({
      family: fam,
      parts: Object.freeze(own.filter(s => family(s.name) === fam).sort(byName))
    });
  }
  /** The families of one type that contain the point, with the box [w, s, e, n] of their parts known so far: what the reader of aerodb widens until no new part appears. */
  function reach(spaces, type, lat, lon) {
    const p = pick(spaces, type, lat, lon);
    if (!p.parts) return null;
    let w = 180,
      s = 90,
      e = -180,
      n = -90;
    for (const sp of p.parts)
      for (const r of sp.rings || [])
        for (const q of r || []) {
          if (!Array.isArray(q) || !finite(q[0]) || !finite(q[1])) continue;
          if (q[0] < s) s = q[0];
          if (q[0] > n) n = q[0];
          if (q[1] < w) w = q[1];
          if (q[1] > e) e = q[1];
        }
    return w <= e ? {
      count: p.parts.length,
      box: [w, s, e, n]
    } : null;
  }
  /** One vertical limit of the SIA read in feet — the SAME rule as `SiaAero.limitRead` of the Map (shared/carto/aero_symbols.js; a case compares the two on a table of texts): « 800 ASFC »,
   *  « 1500 ft AMSL », « FL 065 », « 2500 M », « SFC », « UNL », in any case. → { ft, rel, unl, ok }: `ft` as written (the number alone, the relief of an ASFC limit is not added), `rel` counted
   *  from the ground (ASFC, AGL, AAL, SFC, GND, never with AMSL / MSL), `unl` without limit (UNL, or 66 000 ft and more), `ok` false for an empty or unreadable text (`ft` is then 0 for a floor and Infinity
   *  for a ceiling: `top` true). The number is read before the word (« ASFC » contains « SFC »: it is not the ground). */
  function limitRead(text, top) {
    const t = String(text == null ? '' : text).toUpperCase().trim(),
      bad = {
        ft: top ? Infinity : 0,
        rel: false,
        unl: false,
        ok: false
      };
    if (!t) return bad;
    if (/UNL/.test(t)) return {
      ft: Infinity,
      rel: false,
      unl: true,
      ok: true
    };
    const m = /(FL)?\s*(\d+(?:[.,]\d+)?)/.exec(t);
    if (!m) return /\b(SFC|GND|GROUND|SOL)\b/.test(t) ? {
      ft: 0,
      rel: true,
      unl: false,
      ok: true
    } : bad;
    const n = +m[2].replace(',', '.'),
      ft = m[1] ? n * 100 : /\d\s*M\b/.test(t) ? n * 3.28084 : n;
    return {
      ft,
      rel: !m[1] && /ASFC|AGL|AAL|GND|\bSFC\b/.test(t) && !/AMSL|\bMSL\b/.test(t),
      unl: ft >= 66000,
      ok: true
    };
  }
  /** The two limits of a record of airspace: { lo: limitRead(lower, false), up: limitRead(upper, true) }. */
  const limitsOf = space => Object.freeze({
    lo: limitRead(space?.lower, false),
    up: limitRead(space?.upper, true)
  });
  const CENTRE = /^([A-Z]{4})(?:_[A-Z0-9]+)*_(?:CTR|FSS)$/;
  /** The 4 letters of a centre call sign (« LFFF_CTR », « LFFF_N_CTR »), or null. */
  const centreCode = cs => CENTRE.exec(String(cs ?? '').trim().toUpperCase())?.[1] || null;
  /** The FIR of a centre among `spaces`: the one record of type FIR whose `code` is the 4 letters of the call sign. { code, fir } | { code, fir: null, reason: 'not-a-centre' | 'none' | 'several' }. */
  function firOf(spaces, callsign) {
    const code = centreCode(callsign);
    if (!code) return Object.freeze({
      code: null,
      fir: null,
      reason: 'not-a-centre'
    });
    const hit = (Array.isArray(spaces) ? spaces : []).filter(s => s && typeof s === 'object' && s.type === 'FIR' && s.code === code);
    if (!hit.length) return Object.freeze({
      code,
      fir: null,
      reason: 'none'
    });
    if (hit.length > 1) return Object.freeze({
      code,
      fir: null,
      reason: 'several'
    });
    return Object.freeze({
      code,
      fir: hit[0]
    });
  }
  // SOG-0914 (lot 2): the VATSIM FIR boundaries of the VATSpy Data Project (CC BY-SA 4.0), published by the build in sia/base/vatsim/airspaces.json (tools/vatspy.py). The file is read as HOSTILE: the same bounds
  // as the build apply on reading (5 000 records, 2 000 000 vertices, finite coordinates, closed fields), ONE bad record refuses the whole file. They come AFTER the official FIR of the base, never merged with it.
  const VATSIM_MAX = 5000,
    VATSIM_VERTICES = 2000000,
    SHA40 = /^[0-9a-f]{40}$/,
    seenDocs = new WeakMap();
  const tag = (v, n) => typeof v === 'string' && v.length >= 1 && v.length <= n;
  /** The validated records of a published `airspaces.json` of the zone `vatsim`: { records, notice } or null (absent, of another shape, over a bound). */
  function vatsimRecords(doc) {
    if (!doc || typeof doc !== 'object') return null;
    if (seenDocs.has(doc)) return seenDocs.get(doc);
    let out = null;
    try {
      const n = doc.notice;
      if (doc.schema === 2 && doc.kind === 'airspaces' && doc.zone === 'vatsim' && Array.isArray(doc.data) && doc.data.length <=
        VATSIM_MAX && n && typeof n === 'object' && SHA40.test(n.commit) &&
        n.licence === 'CC BY-SA 4.0' && tag(n.repository, 200) && tag(n.licenceUrl, 200)) {
        let vertices = 0;
        const ok = doc.data.every(r => {
          if (!r || typeof r !== 'object' || r.type !== 'FIR' || !tag(r.id, 32) || !tag(r.name, 500) || !(r.code === null || tag(r
              .code, 12)))
            return false;
          if (!Array.isArray(r.prefixes) || r.prefixes.length > 32 || !r.prefixes.every(p => tag(p, 32)) || !Array.isArray(r.icaos) ||
            r.icaos.length > 32 || !r.icaos.every(p => tag(p, 12))) return false;
          // `rings` AND `holes` (the interior rings) go to the caller with the record: both are validated alike
          const ringOk = ring => Array.isArray(ring) && ring.length >= 4 && ring.every(q => {
            vertices++;
            return Array.isArray(q) && finite(q[0]) && finite(q[1]) && Math.abs(q[0]) <= 90 && Math.abs(q[1]) <= 180;
          });
          if (!Array.isArray(r.rings) || !r.rings.every(ringOk) || !Array.isArray(r.holes) || !r.holes.every(ringOk)) return false;
          return vertices <= VATSIM_VERTICES;
        });
        if (ok) out = Object.freeze({
          records: doc.data,
          notice: Object.freeze({
            commit: n.commit,
            licence: n.licence,
            licenceUrl: n.licenceUrl,
            repository: n.repository
          })
        });
      }
    } catch {
      out = null;
    }
    seenDocs.set(doc, out);
    return out;
  }
  /** The FIR of a call sign among the validated records, by the callsign prefix of the file: the stem (the call sign without `_CTR` / `_FSS`) as a prefix, else the longest prefix that the stem continues with `_`
   *  (« EDGG_N »), else the 4 letters as the code of a FIR. Never a guess: two records at the same step are `several`. → { fir } | { reason: 'none' | 'several' }. */
  function vatsimMatch(records, callsign) {
    const cs = clean(callsign).replace(/_(?:CTR|FSS)$/, ''),
      code = centreCode(callsign);
    const pick = list => list.length === 1 ? {
      fir: list[0]
    } : list.length ? {
      reason: 'several'
    } : null;
    const exact = pick(records.filter(r => r.prefixes.some(p => clean(p) === cs)));
    if (exact) return exact;
    let best = 0;
    for (const r of records)
      for (const p of r.prefixes) {
        const q = clean(p);
        if (q.length >= 2 && cs.startsWith(q + '_') && q.length > best) best = q.length;
      }
    if (best) {
      const found = pick(records.filter(r => r.prefixes.some(p => clean(p).length === best && cs.startsWith(clean(p) + '_'))));
      if (found) return found;
    }
    return (code && pick(records.filter(r => r.code === code || r.icaos.includes(code)))) || {
      reason: 'none'
    };
  }
  /** The two functions bound to a service of aerodb (`aerodb.perimeter()` gives them; `api` is the service: aerodromes(q), airspaces(q)).
   *  perimeterOf(icao) → { ok: true, icao, ctr, tma, why } | { ok: false, reason: 'icao' | 'unknown' }: `ctr` / `tma` = { family, parts: [record…] } (the records as published, sorted by name, numbers read as numbers; to be read, never modified) or null,
   *  `why.ctr` / `why.tma` = 'none' | 'ambiguous' when null. The parts of a family are looked for by widening the box of those found (0.5° a round, 4 rounds at most) until none is added. Frozen.
   *  firOfCentre('LFFF_CTR') → { ok: true, code, fir } | { ok: false, code, reason: 'not-a-centre' | 'none' | 'several' }: the official FIR of the base first (France: LF…); failing that, the VATSIM FIR of the file `sia/base/vatsim/airspaces.json` by callsign prefix (SOG-0914): { ok: true, code, fir, origin: 'vatsim', licence, licenceUrl, source, commit }, never a merge of geometries.
   *  limitRead(text, top) → { ft, rel, unl, ok } and limitsOf(record) → { lo, up }: the vertical limits in feet (see above), for the frame, which does not load the Map's reader. */
  function bind(api) {
    async function perimeterOf(icao) {
      const k = String(icao ?? '').trim().toUpperCase();
      if (!/^[A-Z0-9]{4}$/.test(k)) return Object.freeze({
        ok: false,
        reason: 'icao'
      });
      const ad = (await api.aerodromes({
          icao: k
        }).catch(() => []))[0],
        lat = +ad?.lat,
        lon = +ad?.lon;
      if (!ad || !finite(lat) || !finite(lon)) return Object.freeze({
        ok: false,
        reason: 'unknown'
      });
      const out = {},
        why = {};
      for (const [key, type] of [
          ['ctr', 'CTR'],
          ['tma', 'TMA']
        ]) {
        let box = [lon - .05, lat - .05, lon + .05, lat + .05],
          seen = -1,
          spaces = [];
        for (let round = 0; round < 4; round++) {
          spaces = await api.airspaces({
            bbox: box,
            types: [type]
          });
          const r = reach(spaces, type, lat, lon);
          if (!r || r.count === seen) break;
          seen = r.count;
          box = [r.box[0] - .5, r.box[1] - .5, r.box[2] + .5, r.box[3] + .5];
        }
        const p = pick(spaces, type, lat, lon);
        out[key] = p.parts ? Object.freeze({
          family: p.family,
          parts: p.parts
        }) : null;
        if (!p.parts) why[key] = p.reason;
      }
      return Object.freeze({
        ok: true,
        icao: k,
        ctr: out.ctr,
        tma: out.tma,
        why: Object.freeze(why)
      });
    }
    /** The FIR of a VATSIM centre when the base holds none (SOG-0914): { ok: true, code, fir, origin: 'vatsim', licence, licenceUrl, source, commit } | null | { ok: false, code, reason: 'several' }. */
    async function vatsimFirOf(callsign, code) {
      const set = vatsimRecords(typeof api.vatsimFirs === 'function' ? await Promise.resolve(api.vatsimFirs()).catch(() => null) :
        null);
      if (!set) return null;
      const m = vatsimMatch(set.records, callsign);
      if (m.fir) return Object.freeze({
        ok: true,
        code,
        fir: m.fir,
        origin: 'vatsim',
        licence: set.notice.licence,
        licenceUrl: set.notice.licenceUrl,
        source: set.notice.repository,
        commit: set.notice.commit
      });
      return m.reason === 'several' ? Object.freeze({
        ok: false,
        code,
        reason: 'several'
      }) : null;
    }
    async function firOfCentre(callsign) {
      const code = centreCode(callsign);
      if (!code) return Object.freeze({
        ok: false,
        code: null,
        reason: 'not-a-centre'
      });
      // the official FIR of the base first (mainland France: the airspaces of the box of the FIR of type FIR, the zones around it are opened by the service, once)
      let official = null;
      if (code.startsWith('LF')) {
        const r = firOf(await api.airspaces({
          bbox: [-6, 41, 10, 52],
          types: ['FIR']
        }), callsign);
        if (r.fir) return Object.freeze({
          ok: true,
          code: r.code,
          fir: r.fir
        });
        official = r;
      }
      // then, and only then, the VATSIM boundaries by callsign prefix: another origin, never a merge of geometries
      const v = await vatsimFirOf(callsign, code);
      if (v) return v;
      return Object.freeze(official ? {
        ok: false,
        code: official.code,
        reason: official.reason
      } : {
        ok: false,
        code,
        reason: 'none'
      });
    }
    /** The FIR crossed by a route (a SIGMET without a drawn zone is kept only when its FIR is one of these): `firsAlong(points, { stepNm })` with `points` = the vertices of the route in order, `{ lat, lon }` or `[lat, lon]`
     *  (1 to 500) → `{ ok: true, firs: [{ code, name, origin: 'base' | 'vatsim' }…] (in the order of the route, once each), uncovered (the samples of the route in NO FIR: the ocean, a zone not built), vatsim? (the
     *  attribution of the VATSIM boundaries, only when one is used) }` | `{ ok: false, reason: 'points' }`. The route is read every `stepNm` NM along each leg (great circle, 5 NM by default, 2 000 samples at most: a longer
     *  route is read less finely); a sample takes the official FIR of the base first, and the VATSIM boundaries only where the base holds none (another origin, never a merge of geometries). Frozen. */
    async function firsAlong(points, {
      stepNm = 5
    } = {}) {
      const bad = () => Object.freeze({
        ok: false,
        reason: 'points'
      });
      const pts = (Array.isArray(points) ? points : []).map(p => Array.isArray(p) ? [+p[0], +p[1]] : [+p?.lat, +p?.lon]);
      if (!pts.length || pts.length > 500 || !pts.every(p => finite(p[0]) && finite(p[1]) && Math.abs(p[0]) <= 90 && Math.abs(p[1]) <=
          180)) return bad();
      const R = Math.PI / 180,
        vec = p => [Math.cos(p[0] * R) * Math.cos(p[1] * R), Math.cos(p[0] * R) * Math.sin(p[1] * R), Math.sin(p[0] * R)],
        legNm = (a, b) => Math.acos(Math.min(1, Math.max(-1, vec(a).reduce((s, v, i) => s + v * vec(b)[i], 0)))) * 3440.065;
      const total = pts.slice(1).reduce((s, p, i) => s + legNm(pts[i], p), 0),
        step = Math.max(Number.isFinite(+stepNm) && +stepNm > 0 ? +stepNm : 5, total / 2000);
      const samples = [pts[0]];
      for (let i = 1; i < pts.length; i++) {
        const a = pts[i - 1],
          b = pts[i],
          d = legNm(a, b),
          n = Math.max(1, Math.ceil(d / step)),
          va = vec(a),
          vb = vec(b),
          w = Math.acos(Math.min(1, Math.max(-1, va.reduce((s, v, k) => s + v * vb[k], 0))));
        for (let k = 1; k <= n; k++) {
          const f = k / n,
            sa = w < 1e-9 ? 1 - f : Math.sin((1 - f) * w) / Math.sin(w),
            sb = w < 1e-9 ? f : Math.sin(f * w) / Math.sin(w),
            v = va.map((x, j) => sa * x + sb * vb[j]);
          samples.push(k === n ? b : [Math.asin(Math.max(-1, Math.min(1, v[2]))) / R, Math.atan2(v[1], v[0]) / R]);
        }
      }
      const lats = samples.map(p => p[0]),
        lons = samples.map(p => p[1]);
      const base = await api.airspaces({
        bbox: [Math.min(...lons) - .5, Math.min(...lats) - .5, Math.max(...lons) + .5, Math.max(...lats) + .5],
        types: ['FIR']
      }).catch(() => []);
      const set = vatsimRecords(typeof api.vatsimFirs === 'function' ? await Promise.resolve(api.vatsimFirs()).catch(() => null) :
        null);
      const inVatsim = (r, lat, lon) => r.rings.some(g => inRing(g, lat, lon)) && !r.holes.some(g => inRing(g, lat, lon));
      const found = [],
        seen = new Set();
      let uncovered = 0,
        last = null,
        usedVatsim = false;
      for (const [lat, lon] of samples) {
        let hit = last && last.test(lat, lon) ? last : null;
        if (!hit) {
          const b = base.find(s => holds(s, lat, lon));
          if (b) hit = {
            key: 'b:' + (b.code ?? '') + '|' + (b.name ?? ''),
            rec: {
              code: typeof b.code === 'string' ? b.code : null,
              name: String(b.name ?? ''),
              origin: 'base'
            },
            test: (la, lo) => holds(b, la, lo)
          };
          else if (set) {
            const v = set.records.find(r => inVatsim(r, lat, lon));
            if (v) hit = {
              key: 'v:' + v.id,
              rec: {
                code: v.code,
                name: v.name,
                origin: 'vatsim'
              },
              test: (la, lo) => inVatsim(v, la, lo)
            };
          }
        }
        last = hit;
        if (!hit) {
          uncovered++;
          continue;
        }
        if (!seen.has(hit.key)) {
          seen.add(hit.key);
          found.push(Object.freeze(hit.rec));
          if (hit.rec.origin === 'vatsim') usedVatsim = true;
        }
      }
      return Object.freeze({
        ok: true,
        firs: Object.freeze(found),
        uncovered,
        ...(usedVatsim ? {
          vatsim: Object.freeze({
            licence: set.notice.licence,
            licenceUrl: set.notice.licenceUrl,
            source: set.notice.repository,
            commit: set.notice.commit
          })
        } : {})
      });
    }
    return Object.freeze({
      perimeterOf,
      firOfCentre,
      firsAlong,
      limitRead,
      limitsOf
    });
  }
  window.AeroDBPerimeter = Object.freeze({
    family,
    inRing,
    pick,
    reach,
    centreCode,
    firOf,
    limitRead,
    limitsOf,
    vatsimRecords,
    vatsimMatch,
    bind
  });
})();
