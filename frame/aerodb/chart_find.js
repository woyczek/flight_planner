/* aerodb — la carte d'une procédure : son adresse et le cycle du fichier d'où elle vient (chartFind d'aerodb.js, déplacé ici pour tenir le plafond I65 : le corps est inchangé). Chargé à la demande (loadOwn), seulement pour AeroDB.chartUrl.
   `find(d, proc)` : [adresse, cycle] ou null ; `d` : l'api et les fonctions d'aerodb.js dont il a besoin, dans l'ordre (api, natsChartUrl, procEntry, procLib, vacCycle, withSourceUrl, SIA_EAIP_BASE). Définit window.AeroDBChartFind. */
(() => {
  'use strict';
  if (window.AeroDBChartFind) return;
  window.AeroDBChartFind = {
    async find([api, natsChartUrl, procEntry, procLib, vacCycle, withSourceUrl, SIA_EAIP_BASE], proc) {
      const k = String(proc?.icao || '').trim().toUpperCase();
      await api.sources().catch(() => null);
      if (/^EG[A-Z]{2}$/.test(k) && proc && typeof proc === 'object') return [await natsChartUrl(k, proc), null];
      if (proc?.kind === 'VACH' || !window.AeroCatalogue?.siaRegionOf?.(k) || !proc || typeof proc !== 'object') return null;
      let e;
      try {
        e = await procEntry(k);
      } catch {
        return null;
      }
      const {
        pub,
        manual
      } = e.files || {}, mine = (f, lists) => f && lists.some(p => p && p.id === proc.id), cycle = proc.source?.cycle;
      const sheet = ['VAC', 'GMC', 'APDC'].includes(proc.kind) ? proc.kind : '',
        listed = f => (sheet === 'VAC' ? f?.charts?.vac : f?.charts?.items?.length);
      const file = proc.kind === 'RWY' || sheet ? [pub, manual].find(listed) :
        mine(pub, e.lists.pub) ? pub : mine(manual, e.lists.manual) ? manual : [pub, manual].find(f => f && cycle && f.cycle ===
          cycle);
      const base = file?.charts?.base;
      if (!file || typeof base !== 'string' || !SIA_EAIP_BASE.test(base) || base.includes('..')) return null;
      const P = await procLib(),
        path = P.chartFor({
          ...proc,
          icao: k
        }, file.charts.items),
        at = p => `${base}Cartes/${k}/${encodeURIComponent(p.split('/').pop())}`;
      if (sheet && sheet !== 'VAC') {
        const named = /^Cartes\/[A-Z0-9]{4}\/[A-Za-z0-9._ -]+\.pdf$/,
          own = file.charts.items.filter(i => i?.kind === sheet && named.test(i.path) && i.path.startsWith(`Cartes/${k}/`));
        return own.length === 1 ? [at(own[0].path), file.cycle] : null;
      }
      if (path && !sheet) return [at(path), file.cycle];
      if (proc.kind === 'RWY' || sheet === 'VAC') {
        const vac = file.charts.vac;
        return typeof vac === 'string' && /^https:\/\/www\.sia\.aviation-civile\.gouv\.fr\/[A-Za-z0-9._~%/-]+\.pdf$/.test(vac) && !
          vac.includes('..') ? [vac, vacCycle(vac)] : null;
      }
      // le repli : la page DATA de la table de codage (la page source de la fiche), qui n'est PAS une carte : le 3e élément le dit, chartUrl en détail le rend (`chart: false`, K2203)
      return [withSourceUrl(k, file, proc)?.source?.url || null, file.cycle, false];
    }
  };
})();
