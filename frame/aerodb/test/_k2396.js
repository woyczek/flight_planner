async () => {
      await new Promise((ok, no) => { const s = document.createElement('script'); s.src = '/frame/aerodb/heli.js'; s.onload = ok; s.onerror = no; document.head.appendChild(s); });
      const H = window.AeroDBHeli, out = {};
      const list = { schema: 'helistations-sia', version: 2, country: 'fr', edition: '2025-06-12', helistations: [
        { id: 'LF901', alias: 'LFH901', name: 'VILLEA CENTRE HOSPITALIER', hospital: true }, { id: 'LF902', name: 'VILLEB CENTRE HOSPITALIER', hospital: true },
        { id: 'LF903', name: 'VILLEC HOPITAL', hospital: true }, { id: 'LF904', name: 'VILLED CLINIQUE DU PARC', hospital: false }, { id: 'LF905', name: 'VILLEE HELIPORT', hospital: false },
        { id: 'LF906', name: 'VILLEE HELIPORT', hospital: false }, { id: 'LF907', name: 'VILLEG HOPITAL', hospital: true }, { id: 'LF908', name: 'VILLEI', hospital: 'yes' }, { id: 'LF909', name: 'VILLEJ' }] };
      const cl = H.clean(list);
      out.v2 = { ok: cl.ok, rejected: cl.rejected, items: cl.items.map(x => [x.id, x.hospital]) };
      out.v1 = H.clean({ schema: 'helistations-sia', version: 1, country: 'fr', edition: '2025-06-12', helistations: [{ id: 'LF901', name: 'VILLEA' }] }).items.map(x => [x.id, x.hospital]);
      const hp = (id, name, lat, lon, icao = '') => ({ id, icao, name, lat, lon, type: 'HP' });
      const base = [hp('VILLEA CENTRE HOSPITALIER', 'VILLEA CENTRE HOSPITALIER', 45.1, 2.1), hp('VILLEB CENTRE HOSPITALIER', 'VILLEB CENTRE HOSPITALIER', 45.2, 2.2), hp('Villeb centre hospitalier', 'Villeb  centre  hospitalier', 45.3, 2.3),
        hp('VILLEC HOPITAL', 'Villec Hôpital', 45.4, 2.4), hp('LF903', 'AUTRE', 45.5, 2.5), hp('VILLED CLINIQUE DU PARC', 'VILLED CLINIQUE DU PARC', 45.6, 2.6), hp('VILLEE HELIPORT', 'VILLEE HELIPORT', 45.7, 2.7),
        hp('VILLEF NOUVEAU', 'VILLEF NOUVEAU', 45.8, 2.8), hp('LF950', 'VILLEG HOPITAL', 45.9, 2.9), hp('VILLEG HOPITAL', 'VILLEG HOPITAL', 46.0, 3.0)];
      const items = cl.items, pick = n => base.find(x => x.name === n || x.id === n);
      const lk = (n, over = {}) => { const h = { ...pick(n), ...over }; const x = H.linkByName(items, base, h); return [x.state, x.code || null, x.why || null]; };
      out.link = {
        equal: lk('VILLEA CENTRE HOSPITALIER'), twin: lk('VILLEB CENTRE HOSPITALIER'), accents: lk('Villec Hôpital'), taken: lk('Villec Hôpital'), clinic: lk('VILLED CLINIQUE DU PARC'),
        listTwice: lk('VILLEE HELIPORT'), absent: lk('VILLEF NOUVEAU'), coded: lk('LF903'), icao: lk('LFPG', { icao: 'LFPG', name: 'x' }), blank: lk('VILLEA CENTRE HOSPITALIER', { name: '', id: '' }), hostile: [H.linkByName(null, null, null).state].concat(
          [H.linkByName([], [], {}).why])
      };
      const kinds = ['meta', 'aerodromes', 'aeroindex', 'navaids', 'points', 'vrp', 'airways', 'obstacles', 'airspaces'];
      const files = Object.fromEntries(kinds.map(k => [`sia/base/fr/2026-10-29/${k}.json`, k === 'meta' ? { schema: 2, zone: 'fr', cycle: '2026-10-29', kind: 'meta', parserVersion: 25, data: {} }
        : k === 'aerodromes' ? { schema: 2, zone: 'fr', cycle: '2026-10-29', kind: k, data: base }
        : k === 'aeroindex' ? { schema: 2, zone: 'fr', cycle: '2026-10-29', kind: k, data: { fields: ['icao', 'name', 'lat', 'lon', 'elev', 'bearing', 'magVar', 'hardLen', 'type'], rows: [] } }
        : { schema: 2, zone: 'fr', cycle: '2026-10-29', kind: k, data: [] }]));
      files['sia/base/index.json'] = { schema: 2, kind: 'index', zones: { fr: { cycle: '2026-10-29', prefixes: ['LF'], kb: { aeroindex: 3 } } } };
      let rev = 1;
      const reader = { read: async p => p in files ? { value: files[p], rev: 'r' + rev } : null, list: async prefix => Object.keys(files).filter(p => p.startsWith(prefix)), watch: () => () => {} };
      const db = AeroDB.create({ reader, lnmperf: false, now: () => Date.parse('2026-11-10T12:00:00Z') });
      const code = async n => { const x = await db.heliportCode(pick(n)); return [x.state, x.code || null, x.why || x.reason || null, x.edition || null]; };
      out.noList = await code('VILLEA CENTRE HOSPITALIER');
      files['helistations/fr.json'] = list;
      rev++;
      out.live = { equal: await code('VILLEA CENTRE HOSPITALIER'), twin: await code('VILLEB CENTRE HOSPITALIER'), taken: await code('Villec Hôpital'), clinic: await code('VILLED CLINIQUE DU PARC'), coded: await code('LF903'), absent: await code('VILLEF NOUVEAU') };
      const hosp = await db.hospitalHeliports();
      out.hosp = [hosp.ok, hosp.read, hosp.items.map(x => x.id)];
      files['helistations/fr.json'] = { ...list, version: 1, helistations: [{ id: 'LF901', name: 'VILLEA CENTRE HOSPITALIER' }] };
      rev++;
      out.v1live = await code('VILLEA CENTRE HOSPITALIER');
      return out;
    }