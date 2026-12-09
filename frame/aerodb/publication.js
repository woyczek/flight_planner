/* aerodb — le calcul de publication() : ce qui est publié, SANS charger la base (SOG-0874 : sorti d'aerodb.js, qui ne doit pas grossir ; aucun changement de comportement).
   aerodb.js le charge à la première demande de publication() ; `build(ctx, l)` reçoit les lectures et les aides d'aerodb (`read`, `listOf`, `valueOf`, `pickCycle`, `airacCycles`,
   `vfrParts`, `now`, `PUB`, `CYCLED_ZONES`) et la liste des zones publiées `l` ({ zones }), et rend la réponse décrite dans frame/aerodb/SPEC.md (§ 5, `publication()`).
   Rien n'est gardé ici : le partage de la réponse (une par liste de zones) est dans aerodb.js. Définit window.AeroDBPublication. */
(() => {
  'use strict';
  if (window.AeroDBPublication) return;
  /** { base, proc, route, vfr, aircraft } : voir publication() dans aerodb.js et SPEC.md. */
  async function build(ctx, l) {
    const {
      read,
      listOf,
      valueOf,
      pickCycle,
      airacCycles,
      vfrParts,
      now,
      PUB,
      CYCLED_ZONES
    } = ctx;
    const base = {},
      done = new Map();
    // SOG-0164 : les meta.json de chaque cycle de chaque zone se lisent six zones à la fois (27 lectures EN SÉRIE à l'ouverture de Maintenance), le résultat gardant l'ordre des zones
    const zoneIds = Object.keys(l.zones || {});
    let next = 0;
    await Promise.all(Array.from({
      length: Math.min(6, zoneIds.length)
    }, async () => {
      while (next < zoneIds.length) {
        const id = zoneIds[next++],
          z = l.zones[id],
          cycles = {};
        await Promise.all(z.cycles.map(async c => {
          const split = z.split.has(c),
            v = split ? valueOf(await read(`${PUB}${id}/${c}/meta.json`, true)) :
            null; // l'ancien format entier n'est pas lu (toute la zone)
          cycles[c] = {
            parserVersion: v?.parserVersion ?? null,
            at: v?.builtAt ?? v?.data?.builtAt ?? v?.updated_at ?? null,
            by: v?.builtBy ?? v?.data?.builtBy ?? null,
            format: split ? 'split' : 'whole'
          };
        }));
        done.set(id, {
          cycles: Object.fromEntries(Object.keys(cycles).sort().map(k => [k, cycles[k]])),
          inForce: pickCycle(z.cycles),
          // la source datée dont le cycle est celui de la zone ('sia', 'nats', 'enaire') ; null : une zone sans cycle (jamais « dépassée », « datée du » at)
          cycleSource: Object.hasOwn(CYCLED_ZONES, id) ? CYCLED_ZONES[id] : null
        });
      }
    }));
    for (const id of zoneIds) base[id] = done.get(id);
    // procédures : les cycles de la liste du lecteur, sinon les cycles AIRAC récents dont l'index se lit
    const listed = await listOf('proc/'),
      dates = Array.isArray(listed) ? [...new Set(listed.map(x => /^proc\/(\d{4}-\d{2}-\d{2})\/index\.json$/.exec(x)).filter(
        Boolean).map(m => m[1]))] :
      airacCycles(6, now()),
      procCycles = {};
    await Promise.all(dates.map(async c => {
      const ix = valueOf(await read(`proc/${c}/index.json`, true));
      if (!ix) return;
      const byStatus = {};
      for (const e of Object.values(ix.aerodromes || {})) byStatus[e?.status || 'official'] = (byStatus[e?.status ||
        'official'] || 0) + 1;
      procCycles[c] = {
        aerodromes: Object.keys(ix.aerodromes || {}).length,
        byStatus
      };
    }));
    // le RAD et les points FRA compilés (SOG-0083 : data/route/index.json, écrit par route/import-rad) : les cycles présents, sans ouvrir les .gz
    const ri = valueOf(await read('route/index.json', true)),
      routeDays = a => Array.isArray(a) ? [...new Set(a.filter(x => typeof x === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(x)))]
      .sort().slice(-60) : [],
      vi = valueOf(await read('sia/vfr/index.json', true)),
      air = await listOf('AircraftDB/'),
      db = Array.isArray(air) && air.includes('AircraftDB/aircraft_db.json') ? valueOf(await read(
        'AircraftDB/aircraft_db.json', true)) : null;
    return {
      base,
      proc: {
        cycles: Object.fromEntries(Object.keys(procCycles).sort().map(k => [k, procCycles[k]])),
        inForce: pickCycle(Object.keys(procCycles).sort())
      },
      route: ri && typeof ri === 'object' ? {
        rad: routeDays(ri.rad),
        fra: routeDays(ri.fra),
        at: typeof ri.at === 'string' && !Number.isNaN(Date.parse(ri.at)) ? ri.at : null
      } : null,
      vfr: vi ? {
        cycle: vi.cycle || vi.source?.cycle || null,
        at: vi.generatedAt || vi.updated_at || null,
        count: Array.isArray(vi.aerodromes) ? vi.aerodromes.length : Object.keys(vi.aerodromes || {}).length,
        // SOG-0191 : le cycle de chaque part (sia/vfr/index.json : `cycle` est le plus ancien, `cycles` { 'AAAA-MM-JJ': n }, `unknown` : les terrains sans cycle connu) ; null avant la première
        // construction qui l'écrit. `partial` : plus d'un cycle, ou des terrains de cycle inconnu à côté de terrains datés, ou une compilation que le lanceur dit partielle (complete faux)
        ...vfrParts(vi)
      } : null,
      aircraft: Array.isArray(air) && air.length ? {
        at: db?.updated_at || db?.generated || null,
        types: db ? Object.keys(db.types || db).filter(k => !/^(schema|updated_at|generated|source)$/.test(k)).length : null,
        files: air.filter(x => /\.(json|js)$/.test(x)).length
      } : null
    };
  }
  window.AeroDBPublication = {
    build
  };
})();
