// aerodb — the hospital heliports of the list of the SIA (SOG-0844, lot 1): the cleaning of data/helistations/fr.json, compiled by the launcher's job
// helistations/import (tools/regen/helistations.py, tools/helistations.py) from the PDF of the SIA, and the LINK of that list with the base. aerodb.js reads the file
// (it alone) and loads this script at the first file to clean. The file is an untrusted input (as all of data/): size bounded by aerodb.js before it gets here, at
// most 1 500 items, KNOWN fields only (never a key the file adds), the identifier of the list (LF + 3 digits), the alias a former identifier (LFH + 1 to 3 digits), a
// name of 120 signs without control characters nor < >. The list holds NO position: the base is the only holder of a position (the ergonomist, 9 Dec 2026).
(function() {
  'use strict';
  if (window.AeroDBHeli) return;
  const HELI = Object.freeze({
    MAX_ITEMS: 1500,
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
  /** The compiled file, cleaned: { ok: true, edition, items: [{ id, alias, name }], rejected } or { ok: false, reason: 'invalid' }. An item with no valid identifier or no name,
   *  or an identifier already seen, is dropped and counted (`rejected`); `alias` is '' when the file gives none. */
  function clean(doc) {
    if (ownKey(doc, 'schema') !== 'helistations-sia' || ownKey(doc, 'version') !== 1 || ownKey(doc, 'country') !== 'fr' || !Array.isArray(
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
      if (!/^LF\d{3}$/.test(id) || !name || seen.has(id)) {
        rejected++;
        continue;
      }
      seen.add(id);
      items.push(Object.freeze({
        id,
        alias: /^LFH\d{1,3}$/.test(alias) ? alias : '',
        name
      }));
    }
    return Object.freeze({
      ok: true,
      edition: dateOf(ownKey(doc, 'edition')),
      items: Object.freeze(items),
      rejected: rejected + Math.max(0, doc.helistations.length - HELI.MAX_ITEMS)
    });
  }

  const MAX_BYTES = 262144; // 1 500 items make less than 200 ko; beyond, the file is not read
  const kept = new WeakMap(); // reader → { rev, clean }: data/helistations/fr.json cleaned, as long as the revision read is the same
  /** The answer of aerodb.hospitalHeliports(): the list LINKED with the base. `ctx`: { read, sizeOf, valueOf, lookup(code) → { lat, lon, name } | null, find?(name) → [{ code, name }] }.
   *  Order of the link: the NEW identifier first, then the former one (the alias); the NAME never links (it is only a hint, for the Journal: `hints`, an absent heliport whose folded
   *  name is the one of a heliport of the base under another code). The position is the BASE's, always. Result { ok: true, edition, read, placed, viaAlias, absent, rejected,
   *  items: [{ id, alias, name, found: 'id' | 'alias' | null, lat, lon, baseId }], hints: [{ id, baseId }] } (lat, lon, baseId: null when absent); { ok: false, reason: 'absent' | 'too-large' | 'invalid' }. */
  async function answer(ctx) {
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
    const file = hit.clean;
    if (!file.ok) return file;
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
  window.AeroDBHeli = {
    clean,
    answer
  };
})();
