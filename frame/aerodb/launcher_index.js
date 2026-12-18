// V3 aerodb — la base indexée par le lanceur du poste (tools/aero_index.py, routes /__setup/aero/where et /__setup/aero/lite). Chercher un
// identifiant ouvrait les zones une à une, jusqu'à toutes (coordsAll, nearestOf), et la suggestion lisait l'index léger et la méta de chaque zone :
// une requête par zone et par sorte pour un terrain. Le lanceur répond en une requête. Chargé par aerodb.js (loadOwn) au premier besoin, seulement
// au poste avec son lanceur (jamais sur un appareil appairé) ; une réponse « pas prêt » (l'index se construit) ou manquée : aerodb cherche comme
// avant. Les réponses gardées ici sont jetées (drop) dès qu'un fichier de la base publiée est signalé changé (aerodb.js, reader.watch(PUB)) : un
// identifiant qui vient d'arriver n'est jamais dit introuvable par une réponse de l'ancienne base.
(() => {
  'use strict';
  if (window.AeroDBLauncherIndex) return;
  const ZONE =
    /^[a-z0-9_-]{1,40}$/, // un nom de zone de la base (la réponse du lanceur est une entrée non fiable : rien d'autre n'en est gardé)
    WHERE_MS = 30e3, // une réponse « où est cet identifiant » gardée 30 s (une route en redemande les mêmes)
    LITE_MS = 60e3, // l'index léger de toutes les zones gardé une minute
    MAX_IDENT = 12; // un identifiant plus long n'est pas un code (tools/aero_index.py MAX_IDENT)

  /** Les lignes d'un index léger ({ fields, rows }) en objets terrains { icao, id, name, lat, lon, …, lite: true }, la forme de aerodb.js
   *  liteAerodromes ; [] s'il est illisible. */
  function rows(d) {
    const f = Array.isArray(d?.fields) ? d.fields : [];
    return (Array.isArray(d?.rows) ? d.rows : []).map(r => {
      const o = Object.fromEntries(f.map((k, i) => [k, Array.isArray(r) ? r[i] : undefined]));
      return {
        ...o,
        id: o.icao,
        lite: true
      };
    });
  }

  /** launcher : frame/lib/launcher.js (request(route) → { status, body }) ; now : () → ms. → { narrowed, rowsFor, drop }. */
  function create(launcher, now) {
    const whereMem = new Map(); // identifiant plié → { at, zones }
    let liteP = null,
      liteAt = 0;

    /** Les zones qui portent l'identifiant plié `k` (aérodrome, balise, point, VRP), d'après le lanceur ; null quand il ne peut pas répondre. */
    async function zonesWith(k) {
      if (!k || k.length > MAX_IDENT) return null;
      const hit = whereMem.get(k);
      if (hit && now() - hit.at < WHERE_MS) return hit.zones;
      const res = await launcher.request(`aero/where?ident=${encodeURIComponent(k)}`).catch(() => null),
        b = res?.status === 200 ? res.body : null;
      if (b?.ready !== true || !Array.isArray(b.zones)) return null;
      const zs = b.zones.filter(z => typeof z === 'string' && ZONE.test(z)).slice(0, 200);
      if (whereMem.size > 500) whereMem.clear();
      whereMem.set(k, {
        at: now(),
        zones: zs
      });
      return zs;
    }

    /** L'index léger des terrains de toutes les zones, au cycle que le lanceur juge en vigueur : { zone: { cycle, fields, rows } }, ou null.
     *  Une réponse « pas prêt » ou manquée n'est pas gardée. */
    function lite() {
      if (liteP && now() - liteAt < LITE_MS) return liteP;
      liteAt = now();
      const forget = () => {
        liteAt = 0;
        return null;
      };
      return liteP = launcher.request('aero/lite').then(res => {
        const zs = res?.status === 200 && res.body?.ready === true ? res.body.zones : null;
        return zs && typeof zs === 'object' && !Array.isArray(zs) ? zs : forget();
      }, forget);
    }

    return {
      /** L'ordre de recherche `order` (identifiants de zones) réduit aux zones déjà ouvertes (`loaded` : la Map d'aerodb) et à celles où le lanceur
       *  dit l'identifiant plié `k` ; `order` tel quel quand il ne peut pas répondre. Une zone ouverte reste : une zone sans fichier de la base
       *  (les tracks NAT) n'est pas dans son index. */
      async narrowed(order, k, loaded) {
        const w = await zonesWith(k);
        return w ? order.filter(id => loaded.has(id) || w.includes(id)) : order;
      },
      /** Les terrains de la zone `id` pour la suggestion (aerodb.js zoneRows), lus dans l'index léger du lanceur s'il est au cycle que la page lit
       *  pour elle (`published` : aerodb.js published ; `pickCycle` : sa règle) ; null sinon (aerodb ouvre la zone comme avant). */
      async rowsFor(id, published, pickCycle) {
        const b = (await lite())?.[id],
          e = b && (await published().catch(() => null))?.zones?.[id];
        return e && b.cycle === pickCycle(e.cycles || []) && Array.isArray(b.fields) && Array.isArray(b.rows) ? rows(b) : null;
      },
      /** Oublie les réponses gardées : la base publiée a changé. */
      drop() {
        whereMem.clear();
        liteP = null;
        liteAt = 0;
      }
    };
  }
  window.AeroDBLauncherIndex = {
    create
  };
})();
