async () => {
      await new Promise((ok, no) => { const s = document.createElement('script'); s.src = '/frame/aerodb/heli.js'; s.onload = ok; s.onerror = no; document.head.appendChild(s); });
      const H = window.AeroDBHeli, out = {};
      const hostile = { schema: 'helistations-sia', version: 1, country: 'fr', edition: '2025-06-12', extra: 1, helistations: [
        { id: 'LF901', alias: 'LFH901', name: 'VILLEA  CENTRE HOSPITALIER', lat: 1 }, { id: 'lf902', name: 'b<b>' }, { id: 'LF901', name: 'duplicate' }, { id: 'LF9011', name: 'long' }, { id: 'LF903', alias: 'XX', name: 'ok' },
        { id: 'LF904', name: '' }, { id: 'LF905', name: 'x'.repeat(300) }, { id: '__proto__', name: 'p' }, 'text', null, { id: 'LF906', alias: 'LFH906', name: 'bidi‮' }] };
      const cl = H.clean(hostile);
      out.clean = { ok: cl.ok, edition: cl.edition, rejected: cl.rejected, items: cl.items.map(x => [x.id, x.alias, x.name.length > 100 ? x.name.length : x.name, Object.keys(x).join()]) };
      out.badSchema = [H.clean({ schema: 'x', version: 1, country: 'fr', helistations: [] }).reason, H.clean({ schema: 'helistations-sia', version: 3, country: 'fr', helistations: [] }).reason,
        H.clean({ schema: 'helistations-sia', version: 1, country: 'fr', helistations: {} }).reason, H.clean(null).reason, H.clean([]).reason];
      out.badEdition = H.clean({ schema: 'helistations-sia', version: 1, country: 'fr', edition: '12 juin', helistations: [] }).edition;
      // the link: new code first, then the alias, never the name
      const file = { schema: 'helistations-sia', version: 1, country: 'fr', edition: '2025-06-12', helistations: [
        { id: 'LF901', alias: 'LFH901', name: 'VILLEA CENTRE HOSPITALIER' }, { id: 'LF902', alias: 'LFH902', name: 'VILLEB HOPITAL' }, { id: 'LF903', alias: 'LFH903', name: 'VILLEC CENTRE HOSPITALIER' },
        { id: 'LF904', name: 'VILLED CENTRE HOSPITALIER' }, { id: 'LF905', name: 'VILLEE HOSPITALIER' }, { id: 'LF906', name: 'VILLEF HOSPITALIER' }] };
      const place = { LF901: { lat: 45.1, lon: 3.1 }, LFH902: { lat: 46.2, lon: 4.2 }, LF904: { lat: NaN, lon: 5 }, LF905: { lat: 47.5, lon: 'x' } };
      const asked = [];
      const ctx = (over = {}) => ({ read: async () => ({ rev: 'r' + Math.random() }), sizeOf: () => 100, valueOf: () => file,
        lookup: async c => { asked.push(c); if (c === 'LF906') throw new Error('boom'); return place[c] || null; },
        find: async n => n.startsWith('VILLEC') ? [{ code: 'LF950', name: 'villec  centre hospitalier' }, { code: 'LFPG', name: 'villec centre hospitalier' }, { code: 'LF951', name: 'other' }] : [], ...over });
      const a = await H.answer(ctx());
      out.answer = { ok: a.ok, edition: a.edition, read: a.read, placed: a.placed, viaAlias: a.viaAlias, absent: a.absent,
        items: a.items.map(x => [x.id, x.found, x.lat, x.lon, x.baseId]), hints: a.hints.map(x => [x.id, x.baseId]), frozen: Object.isFrozen(a) && Object.isFrozen(a.items) && Object.isFrozen(a.items[0]) };
      out.askedOrder = asked.filter(x => x === 'LF902' || x === 'LFH902' || x === 'LF901' || x === 'LFH901');
      out.reasons = [(await H.answer(ctx({ read: async () => null }))).reason, (await H.answer(ctx({ sizeOf: () => 600000 }))).reason, (await H.answer(ctx({ valueOf: () => ({ schema: 'x' }) }))).reason];
      // the real thing: aerodb.hospitalHeliports() on a base that holds one of the heliports
      const kinds = ['meta', 'aerodromes', 'aeroindex', 'navaids', 'points', 'vrp', 'airways', 'obstacles', 'airspaces'];
      const fields = ['icao', 'name', 'lat', 'lon', 'elev', 'bearing', 'magVar', 'hardLen', 'type'];
      const files = Object.fromEntries(kinds.map(k => [`sia/base/fr/2026-10-29/${k}.json`, k === 'meta' ? { schema: 2, zone: 'fr', cycle: '2026-10-29', kind: 'meta', parserVersion: 25, data: {} }
        : k === 'aeroindex' ? { schema: 2, zone: 'fr', cycle: '2026-10-29', kind: k, data: { fields, rows: [['LF901', 'VILLEA CENTRE HOSPITALIER', 45.5, 3.5, 300, 0, 0, 0, 'HP'], ['LFPG', 'PARIS CHARLES DE GAULLE', 49.01, 2.55, 392, 0, 0, 4200, 'AD']] } }
        : { schema: 2, zone: 'fr', cycle: '2026-10-29', kind: k, data: [] }]));
      files['sia/base/index.json'] = { schema: 2, kind: 'index', zones: { fr: { cycle: '2026-10-29', prefixes: ['LF'], kb: { aeroindex: 3 } } } };
      let rev = 1;
      const reader = { read: async p => p in files ? { value: files[p], rev: 'r' + rev } : null, list: async prefix => Object.keys(files).filter(p => p.startsWith(prefix)), watch: () => () => {} };
      const db = AeroDB.create({ reader, lnmperf: false, now: () => Date.parse('2026-11-10T12:00:00Z') });
      out.none = (await db.hospitalHeliports()).reason;
      files['helistations/fr.json'] = file;
      rev++;
      const live = await db.hospitalHeliports();
      out.live = live.ok ? { read: live.read, placed: live.placed, viaAlias: live.viaAlias, absent: live.absent, first: [live.items[0].id, live.items[0].found, live.items[0].lat, live.items[0].lon], second: [live.items[1].found, live.items[1].lat] } : live;
      return out;
    }