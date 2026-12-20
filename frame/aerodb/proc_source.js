/* aerodb — le choix de la source d'une lecture de procédures à la demande (fetchProcedures) et le corps de sa demande au lanceur (20 déc. 2026).
   Sorti d'aerodb.js, qui le charge au premier besoin ; ses arguments sont ce qu'aerodb.js lui prête (api, lanceur, la fabrique des échecs `no`). Définit window.AeroDBProcSource. */
(() => {
  'use strict';
  if (window.AeroDBProcSource) return;

  /** Quelle source lit `k` : { source: 'eaip' | 'ukpkg' | 'ead' } ou { out } (la réponse finale : `no-tables` pour un État que personne ne lit).
   *  `want` : 'ukpkg' demandé pour un terrain du Royaume-Uni (EG). */
  async function pick(k, want, api, launcher, no) {
    let source = 'eaip'; // la France et son outre-mer : l'eAIP du SIA (proc_sia.region_of, catalogue siaRegionOf), jamais EAD_STATES
    await api.sources().catch(() => null);
    if (want === 'ukpkg' && k.startsWith('EG')) source =
      'ukpkg'; // SOG-0374 : le paquet eAIP du Royaume-Uni posé à la main (verbe ukpkg-fetch : SID lues en partie)
    else if (!window.AeroCatalogue?.siaRegionOf?.(k) && !k.startsWith('LF')) {
      const st = (await api.sources().catch(() => null))?.EAD_STATES?.[k.slice(0, 2)];
      if (st?.outcome !== 'read') return {
        out: no('no-tables', { // ni l'eAIP lu ici ni EAD Basic : rien à lancer
          outcome: st?.outcome ?? null,
          // le PAYS, jamais le terrain pris pour un État (SOG-0210 : « pour cet État (KDEN) ») : ses noms [fr, en, de, es], ou null
          state: Array.isArray(st?.names) && st.names.length === 4 ? [...st.names] : k.startsWith('K') ? ['États-Unis',
            'United States', 'USA', 'Estados Unidos'
          ] : null,
          lnm: Array.isArray(launcher.info()?.lnm) && launcher.info().lnm.length > 0
        })
      };
      source = 'ead';
    }
    return {
      source
    };
  }

  /** Le corps du POST regen/job. */
  const request = (k, source) => ({
    set: 'proc',
    verb: source === 'eaip' ? 'eaip-fetch' : source === 'ukpkg' ? 'ukpkg-fetch' : 'ead-fetch',
    args: {
      icao: k
    }
  });
  window.AeroDBProcSource = {
    pick,
    request
  };
})();
