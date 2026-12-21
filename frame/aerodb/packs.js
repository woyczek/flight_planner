(() => {
  'use strict';
  // V3 aerodb — the country packs and thematic filters (SOG-0065, § 10.42), moved out of aerodb.js (I65, 21 Dec 2026, no change of behaviour). Pure code: the file
  // packs.json and the outlines of the zones are read by aerodb.js; this builds the frozen answer of `AeroDB.packs()` from them. Defines window.AeroDBPacks = { build(raw, outlines) }.
  if (window.AeroDBPacks) return;

  /** packs.json (as read) and the outlines of the zones → the frozen packs { generated, source, regions, themes, packs }, or null when the file or the outlines are not usable. */
  function build(raw, outlines) {
    if (!raw || raw.schema !== 1 || !outlines) return null;
    const known = new Set(Object.keys(outlines)),
      text = (v, n) => typeof v === 'string' ? v.replace(/[\u0000-\u001f\u007f-\u009f<>]/g, ' ').replace(/\s+/g, ' ')
      .trim().slice(0, n) : '',
      ids = (list, only) => Array.isArray(list) ? [...new Set(list.filter(z => typeof z === 'string' && known.has(z) && (!
        only || only.has(z))))].slice(0, 250) : [],
      pack = (p, kind, date, source) => {
        if (!p || typeof p !== 'object' || !/^[a-z0-9-]{2,30}$/.test(p.id || '') || !Array.isArray(p.names) || p.names
          .length !== 4) return null;
        const zones = ids(p.zones);
        return Object.freeze({
          id: p.id,
          kind,
          date,
          source,
          names: Object.freeze(p.names.map(n => text(n, 60))),
          zones: Object.freeze(zones),
          ...(Array.isArray(p.partial) ? {
            partial: Object.freeze(ids(p.partial, new Set(zones)))
          } : {}),
          ...(typeof p.empty === 'string' ? {
            empty: text(p.empty, 40)
          } : {}),
          basis: text(p.basis, 300)
        });
      },
      date = text(raw.generated, 10),
      source = text(raw.source, 300),
      list = (l, kind) => Object.freeze((Array.isArray(l) ? l : []).slice(0, 60).map(p => pack(p, kind, date, source))
        .filter(Boolean)),
      regions = list(raw.regions, 'region'),
      themes = list(raw.themes, 'theme');
    return Object.freeze({
      generated: date,
      source,
      regions,
      themes,
      packs: Object.freeze([...regions, ...
        themes
      ]) // la forme du contrat de Réglages (SOG-0065) : une liste, `kind` dit la sorte
    });
  }
  window.AeroDBPacks = Object.freeze({
    build
  });
})();
