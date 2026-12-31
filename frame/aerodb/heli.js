// aerodb — the heliports of the list of the SIA (SOG-0844): the cleaning of data/helistations/fr.json, compiled by the launcher's job
// helistations/import (tools/regen/helistations.py, tools/helistations.py) from the PDF of the SIA, and the LINK of that list with the base. aerodb.js reads the file
// (it alone) and loads this script at the first file to clean. The file is an untrusted input (as all of data/): size bounded by aerodb.js before it gets here, at
// most 3 000 items, KNOWN fields only (never a key the file adds), the identifier of the list (LF + 3 digits), the alias a former identifier (LFH + 1 to 3 digits), a
// name of 120 signs without control characters nor < >, and the closed fact `hospital` (version 2: EVERY row of the list, 22 Dec 2026; version 1, the hospital rows only,
// is still read, every row of it a hospital one). The list holds NO position: the base is the only holder of a position (the ergonomist, 9 Dec 2026).
// Two readers of it: `answer` (the hospital rows linked by CODE: the medical-mission layer) and `codeOf` (the code of ONE heliport of the base that has none, linked by NAME under four
// conditions: the rule of the ergonomist of 22 Dec 2026, which amends the one of 9 Dec).
(function() {
  'use strict';
  if (window.AeroDBHeli) return;
  const HELI = Object.freeze({
    MAX_ITEMS: 3000,
    TEXT: 120
  });
  const ownKey = (o, k) => o !== null && typeof o === 'object' && !Array.isArray(o) && Object.prototype.hasOwnProperty.call(o, k) ? o[k] :
    undefined;
  const dateOf = v => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v) ? v : null;
  const text = (v, n = HELI.TEXT) => typeof v === 'string' ?
    v.replace(/[\u061c\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u206f\ufff9-\ufffb\ufeff]/g, '').replace(
      /[\u0000-\u001f\u007f-\u009f<>]/g, ' ').replace(/\s+/g, ' ')
    .trim().slice(0, n) : '';
  const fold = s => String(s || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/\s+/g, ' ').trim();
  /** The compiled file, cleaned: { ok: true, edition, items: [{ id, alias, name, hospital }], rejected } or { ok: false, reason: 'invalid' }. An item with no valid identifier or no name, a version 2 item
   *  whose `hospital` is not a boolean, or an identifier already seen, is dropped and counted (`rejected`); `alias` is '' when the file gives none. */
  function clean(doc) {
    if (ownKey(doc, 'schema') !== 'helistations-sia' || ![1, 2].includes(ownKey(doc, 'version')) || ownKey(doc, 'country') !== 'fr' || !
      Array.isArray(
        ownKey(doc, 'helistations'))) return {
      ok: false,
      reason: 'invalid'
    };
    const items = [],
      seen = new Set();
    let rejected = 0;
    for (const h of doc.helistations.slice(0, HELI.MAX_ITEMS)) {
      const id = text(ownKey(h, 'id'), 5).toUpperCase(),
        alias = text(ownKey(h, 'alias'), 6).toUpperCase(),
        name = text(ownKey(h, 'name'));
      const hospital = doc.version === 1 ? true : ownKey(h, 'hospital');
      if (!/^LF\d{3}$/.test(id) || !name || seen.has(id) || typeof hospital !== 'boolean') {
        rejected++;
        continue;
      }
      seen.add(id);
      items.push(Object.freeze({
        id,
        alias: /^LFH\d{1,3}$/.test(alias) ? alias : '',
        name,
        hospital
      }));
    }
    return Object.freeze({
      ok: true,
      edition: dateOf(ownKey(doc, 'edition')),
      items: Object.freeze(items),
      rejected: rejected + Math.max(0, doc.helistations.length - HELI.MAX_ITEMS)
    });
  }

  const MAX_BYTES = 524288; // 3 000 items make less than 400 ko; beyond, the file is not read
  const kept = new WeakMap(); // reader → { rev, clean }: data/helistations/fr.json cleaned, as long as the revision read is the same
  /** The answer of aerodb.hospitalHeliports(): the list LINKED with the base. `ctx`: { read, sizeOf, valueOf, lookup(code) → { lat, lon, name } | null, find?(name) → [{ code, name }] }.
   *  Order of the link: the NEW identifier first, then the former one (the alias); the NAME never links (it is only a hint, for the Journal: `hints`, an absent heliport whose folded
   *  name is the one of a heliport of the base under another code). The position is the BASE's, always. Result { ok: true, edition, read, placed, viaAlias, absent, rejected,
   *  items: [{ id, alias, name, found: 'id' | 'alias' | null, lat, lon, baseId }], hints: [{ id, baseId }] } (lat, lon, baseId: null when absent); { ok: false, reason: 'absent' | 'too-large' | 'invalid' }. */
  /** The file read and cleaned: the cleaned file, or { ok: false, reason: 'absent' | 'too-large' | 'invalid' }. */
  async function fileOf(ctx) {
    const r = await ctx.read('helistations/fr.json', true);
    if (!r) return {
      ok: false,
      reason: 'absent'
    };
    if (ctx.sizeOf(r) > MAX_BYTES) return {
      ok: false,
      reason: 'too-large'
    };
    const key = r.rev || '';
    let hit = kept.get(ctx.read);
    if (!hit || hit.rev !== key || !key) kept.set(ctx.read, hit = {
      rev: key,
      clean: clean(ctx.valueOf(r))
    });
    return hit.clean;
  }
  async function answer(ctx) {
    const file0 = await fileOf(ctx);
    if (!file0.ok) return file0;
    const file = {
      ...file0,
      items: file0.items.filter(h => h.hospital) // the medical-mission layer: the hospital rows only
    };
    const items = [],
      hints = [];
    let placed = 0,
      viaAlias = 0;
    for (const h of file.items) {
      let found = null,
        base = await ctx.lookup(h.id).catch(() => null);
      if (base) found = 'id';
      else if (h.alias && (base = await ctx.lookup(h.alias).catch(() => null))) found = 'alias';
      const ok = found && Number.isFinite(base?.lat) && Number.isFinite(base?.lon);
      if (!ok) found = null;
      if (found === 'id') placed++;
      if (found === 'alias') viaAlias++;
      items.push(Object.freeze({
        id: h.id,
        alias: h.alias,
        name: h.name,
        found,
        lat: ok ? base.lat : null,
        lon: ok ? base.lon : null,
        baseId: ok ? (found === 'id' ? h.id : h.alias) : null
      }));
      if (!ok && ctx.find) {
        const same = (await ctx.find(h.name).catch(() => []) || []).find(x => /^[A-Z]{2}\d{3}$/.test(String(x?.code || '')) && fold(x
          .name) === fold(h.name));
        if (same) hints.push(Object.freeze({
          id: h.id,
          baseId: String(same.code)
        }));
      }
    }
    const absent = items.filter(x => !x.found).length;
    return Object.freeze({
      ok: true,
      edition: file.edition,
      read: items.length,
      placed: placed + viaAlias,
      viaAlias,
      absent,
      rejected: file.rejected,
      items: Object.freeze(items),
      hints: Object.freeze(hints)
    });
  }
  const CODED = /^(?:[A-Z]{4}|[A-Z]{2}\d{3})$/;
  /** The folded name of a line of the list without the codes that the line carries ITSELF in its columns at the end of its name (its identifier, its former one): « … LFH305 » is not part of the name (closed form: never an expression that eats a word). */
  const keyOf = x => {
    const own = new Set([fold(x?.id), fold(x?.alias)].filter(Boolean)),
      w = fold(x?.name).split(' ');
    while (w.length > 1 && own.has(w[w.length - 1])) w.pop();
    return w.join(' ');
  };
  const carries = (r, code) => String(r?.id || '').toUpperCase() === code || String(r?.icao || '').toUpperCase() === code;
  const SAME_PLACE_M = 500; // le MÊME lieu : même nom plié ET moins de 500 m (l'ergonome, 31 déc. 2026, Bordeaux Pellegrin)
  const placed = v => v !== null && v !== undefined && v !== '' && Number.isFinite(+v);
  /** UNE fonction « même lieu » : deux enregistrements du même lieu ont le même nom plié et, quand les DEUX sont placés, moins de SAME_PLACE_M mètres l'un de l'autre (haversine) ; un enregistrement sans position ne
   *  contredit pas le nom (la fiche d'une hélistation n'en donne pas toujours). */
  function samePlace(a, b) {
    if (fold(a?.name || a?.id) !== fold(b?.name || b?.id) || !fold(a?.name || a?.id)) return false;
    const m = distM(a, b);
    return m === null ? true : m <= SAME_PLACE_M;
  }
  /** The distance in metres between two records when BOTH are placed (haversine), else null. */
  function distM(a, b) {
    if (!(placed(a?.lat) && placed(a?.lon) && placed(b?.lat) && placed(b?.lon))) return null;
    const rad = Math.PI / 180,
      dLat = (b.lat - a.lat) * rad,
      dLon = (b.lon - a.lon) * rad,
      h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLon / 2) ** 2;
    return 2 * 6371000 * Math.asin(Math.min(1, Math.sqrt(h)));
  }
  /** The code of ONE heliport of the base (`h`: { id, icao, name } of a record), from the list, by NAME — the rule of the ergonomist, 22 Dec 2026, which amends « the name never links » of 9 Dec:
   *  the folded name (accents, case, blanks) is strictly equal AND exactly ONE row of the list bears it AND exactly ONE heliport WITHOUT a code of the base bears it AND no record of the base already
   *  carries that code. Otherwise no link (`why`: 'none' | 'several-in-list' | 'several-in-base' | 'code-taken'). `items`: the cleaned rows of the list; `rows`: the records of the base of the
   *  country (all of them: the counts are of the whole base). Pure. → { state: 'coded', code } | { state: 'linked', code } | { state: 'not-in-list', why }. */
  function linkByName(items, rows, h) {
    const id = String(h?.id || '').toUpperCase(),
      icao = String(h?.icao || '').toUpperCase();
    if (CODED.test(icao) || CODED.test(id)) return {
      state: 'coded',
      code: CODED.test(icao) ? icao : id
    };
    const n = fold(h?.name || h?.id),
      codeless = r => r?.type === 'HP' && !CODED.test(String(r.icao || '').toUpperCase()) && !CODED.test(String(r.id || '')
        .toUpperCase());
    const no = (why, name, more) => ({
      state: 'not-in-list',
      why,
      ...(name ? {
        name: String(name).slice(0, 120)
      } : {}),
      ...(more || {})
    });
    if (!n) return no('none');
    const words = n.split(' '),
      begins = (all, part) => part.length > 0 && part.length <= all.length && part.every((w, i) => all[i] === w),
      keys = items.map(x => ({
        x,
        w: keyOf(x).split(' ')
      }));
    let inList = keys.filter(k => k.w.join(' ') === n).map(k => k.x),
      how = 'equal';
    if (!inList.length) {
      // the beginning (the ergonomist, 31 Dec 2026, SOG-1001; hardened the same day after Sécurisation: the list has no position, a homonym of another town could take the code): our folded name, at least THREE whole words,
      // is the beginning of exactly ONE line. Two lines that begin alike, or two lines that share two head words with it: `near` (several). ONE close line that is not a link (a name of two words that begins it, or a line that
      // shares two head words): `near-one`, which NAMES the line (the pilot judges, nothing is linked)
      const pre = words.length >= 2 ? keys.filter(k => begins(k.w, words)) : [],
        head = words.length >= 2 ? keys.filter(k => begins(k.w, words.slice(0, 2))) : [];
      if (pre.length === 1 && words.length >= 3) {
        inList = [pre[0].x];
        how = 'prefix';
      } else if (pre.length > 1 || head.length > 1) return no('near');
      else if (head.length === 1) return no('near-one', head[0].x.name);
    }
    if (!inList.length) return no('none');
    if (inList.length > 1) return no('several-in-list');
    // le code est déjà porté par un enregistrement du MÊME lieu (le SIA avec son code ; le nôtre, venu d'une autre source, n'en a pas) : c'est le même lieu, le code est le sien, quel que soit le nombre d'enregistrements sans code ;
    // porté ailleurs ou sous un autre nom : refus (`code-taken`)
    const carriers = rows.filter(r => carries(r, inList[0].id));
    if (!carriers.some(r => samePlace(r, h))) {
      const mine = r => {
        const w = fold(r.name || r.id).split(' ');
        return how === 'equal' ? w.join(' ') === n : w.length >= 2 && begins(keyOf(inList[0]).split(' '), w);
      };
      if (rows.filter(r => codeless(r) && mine(r)).length !== 1) return no('several-in-base');
      if (carriers.length) {
        // the code of the line is the one of ANOTHER record: it is NAMED with its distance, nothing is linked (the ergonomist, 31 Dec 2026: two platforms of one hospital exist, the pilot judges and opens its card)
        const far = carriers.map(r => ({
          r,
          m: distM(h, r)
        })).sort((a, b) => (a.m ?? Infinity) - (b.m ?? Infinity))[0];
        return no('code-taken', null, {
          listCode: inList[0].id, // `code` stays absent: no code is linked
          carrier: {
            name: String(far.r.name || far.r.id || '').slice(0, 120),
            ...(placed(far.r.lat) && placed(far.r.lon) ? {
              lat: +far.r.lat,
              lon: +far.r.lon
            } : {}),
            m: far.m === null ? null : Math.round(far.m)
          }
        });
      }
    }
    return {
      state: 'linked',
      code: inList[0].id,
      how,
      name: inList[0].name
    };
  }
  /** The code of one heliport of the base: `ctx` as for `answer` plus `rows()` → the records of the base of the country. → linkByName's answer, with `edition` when linked, or { state: 'no-list', reason } when the list is not
   *  there (absent, too large, invalid): the screen then offers to take it. */
  const rowsKept =
    new WeakMap(); // reader → { at, p }: the records of the base, read once for a short while (a heliport after another on the same screen)
  const rowsOf = ctx => {
    const k = rowsKept.get(ctx.read);
    if (k && Date.now() - k.at < 30000) return k.p;
    const p = Promise.resolve().then(() => ctx.rows()).catch(() => []).then(l => Array.isArray(l) ? l : []);
    rowsKept.set(ctx.read, {
      at: Date.now(),
      p
    });
    return p;
  };
  async function codeOf(ctx, h) {
    const id = String(h?.id || '').toUpperCase(),
      icao = String(h?.icao || '').toUpperCase();
    if (CODED.test(icao) || CODED.test(id)) return {
      state: 'coded',
      code: CODED.test(icao) ? icao : id
    };
    const file = await fileOf(ctx);
    if (!file.ok) return {
      state: 'no-list',
      reason: file.reason
    };
    const res = linkByName(file.items, await rowsOf(ctx), h);
    return res.state === 'linked' ? {
      ...res,
      edition: file.edition
    } : res;
  }
  /** The two readers bound to a service `api` of AeroDB and its reader `io` ({ read, sizeOf, valueOf }): { hospital(), codeOf(h) }; the records of the base for the link by name are those of the box of metropolitan France. */
  const bind = (api, io) => ({
    hospital: () => answer({
      ...io,
      lookup: c => api.coords(c),
      find: n => api.find(n, 5)
    }),
    codeOf: h => codeOf({
      ...io,
      rows: () => api.aerodromes({
        bbox: [-6, 41, 10, 52]
      })
    }, h)
  });
  window.AeroDBHeli = {
    clean,
    answer,
    linkByName,
    samePlace,
    codeOf,
    bind
  };
})();
