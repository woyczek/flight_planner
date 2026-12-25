/* aerodb — les cartes de l'AIP en ligne de NATS d'un aérodrome EG… (SOG-0374, lot B) : `url(d, k, proc)` l'adresse d'une carte (chartUrl), `only(d, k, what)` la liste des cartes d'une sorte (chartOnly) ;
   déplacées d'aerodb.js pour tenir le plafond I65, le corps est inchangé. `d` : ce d'aerodb.js dont elles ont besoin (api, procEntry, natsBase, natsItems, NATS_CHART_PATH : la liste fermée des adresses reste dans aerodb.js, ici rien n'est composé d'un chemin que le fichier ne liste pas). Chargé à la demande (loadOwn). */
(() => {
  'use strict';
  if (window.AeroDBNatsCharts) return;
  window.AeroDBNatsCharts = {
    /** chartUrl pour un aérodrome EG… (SOG-0374, lot B) : le fichier du terrain choisi comme pour le SIA (celui qui porte la fiche ;
     *  pour la piste, le premier qui liste des cartes), sa base NATS (natsBase) + le chemin d'une carte que CE fichier liste. La piste :
     *  la carte d'aérodrome ADC (la première par libellé) ; une SID / STAR / approche lue dans le paquet : sa carte `source.chart`, si le
     *  fichier la liste. null sinon : rien n'est composé d'un chemin que le fichier ne liste pas. */
    async url({
      procEntry,
      natsBase,
      natsItems,
      NATS_CHART_PATH
    }, k, proc) {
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
      const file = proc.kind === 'RWY' ? [pub, manual].find(f => f?.charts?.items?.length) :
        mine(pub, e.lists.pub) ? pub : mine(manual, e.lists.manual) ? manual : [pub, manual].find(f => f && cycle && f.cycle ===
          cycle);
      const base = natsBase(file);
      if (!base) return null;
      const items = natsItems(file);
      if (proc.kind === 'RWY') {
        const adc = items.filter(i => i.kind === 'ADC').sort((a, b) => (a.label < b.label ? -1 : a.label > b.label ? 1 : 0))[0];
        return adc ? base + adc.path : null;
      }
      const chart = proc.source?.kind === 'ukpkg' ? proc.source.chart : null;
      return typeof chart === 'string' && NATS_CHART_PATH.test(chart) && items.some(i => i.path === chart) ? base + chart : null;
    },

    /** chartOnly pour un aérodrome EG… (SOG-0374, lot B) : les cartes de la sorte demandée ('IAC', 'STAR', 'SID') que le fichier du
     *  terrain liste, { name: son libellé « AD 2.EGXX-n-n », runway: '', url: base NATS + son chemin }, triées par libellé ; pour 'SID',
     *  sans les cartes d'où une SID a été lue (`source.chart` : elles ont leur fiche, comme les IAC prises du SIA). [] sans base NATS. */
    async only({
      api,
      procEntry,
      natsBase,
      natsItems
    }, k, what) {
      let e;
      try {
        e = await procEntry(k);
      } catch {
        return [];
      }
      const {
        pub,
        manual
      } = e.files || {}, file = [pub, manual].find(f => f?.charts?.items?.length), base = natsBase(file);
      if (!base) return [];
      // les cartes d'où une SID a été lue : celles des fiches servies et celles des fiches du fichier lui-même (une fiche refusée à la fusion garde sa carte prise)
      const taken = new Set();
      if (what === 'SID') {
        const served = await api.procedures(k, {
          doubt: true
        }).catch(() => []);
        for (const p of [...served, ...(Array.isArray(file.procedures) ? file.procedures : [])])
          if (p && p.kind === 'SID' && p.source?.kind === 'ukpkg' && typeof p.source.chart === 'string') taken.add(p.source.chart);
      }
      return natsItems(file).filter(i => i.kind === what && !taken.has(i.path)).map(i => ({
        name: i.label,
        runway: '',
        url: base + i.path
      })).sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
    }
  };
})();
