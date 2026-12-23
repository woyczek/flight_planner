/* aerodb — le choix de la source d'une lecture de procédures À LA DEMANDE (fetchProcedures) et le corps de sa demande au lanceur (20 déc. 2026 : l'ouverture d'une fiche peut lire les procédures d'un terrain du SIA sans geste, « auto »).
   Sorti d'aerodb.js, qui le charge au premier besoin ; ses arguments sont ce qu'aerodb.js lui prête (api, lanceur, la fabrique des échecs `no`). Définit window.AeroDBProcSource.
   `auto` est FERMÉ : `true` ou absent ; toute autre valeur est refusée (`auto-refused`, rien n'est demandé). Une lecture d'office ne vaut que pour l'eAIP du SIA : jamais EAD Basic, jamais le paquet du Royaume-Uni. */
(() => {
  'use strict';
  if (window.AeroDBProcSource) return;
  const refused = no => ({
    out: no('auto-refused')
  });

  /** Quelle source lit `k` : { source: 'eaip' | 'ukpkg' | 'ead' } ou { out } (la réponse finale : `no-tables` pour un État que personne ne lit, `auto-refused` pour une lecture d'office qui ne serait pas celle de l'eAIP du SIA).
   *  `want` : 'ukpkg' demandé pour un terrain du Royaume-Uni (EG) ; `auto` : true | undefined. */
  async function pick(k, want, auto, api, launcher, no) {
    if (auto !== undefined && auto !== true) return refused(no);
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
    return auto === true && source !== 'eaip' ? refused(no) : {
      source
    };
  }

  /** Le corps du POST regen/job : `auto: true` seulement pour une lecture d'office de l'eAIP (un geste n'envoie jamais la clé). */
  const request = (k, source, auto) => ({
    set: 'proc',
    verb: source === 'eaip' ? 'eaip-fetch' : source === 'ukpkg' ? 'ukpkg-fetch' : 'ead-fetch',
    ...(auto === true && source === 'eaip' ? {
      auto: true
    } : {}),
    args: {
      icao: k
    }
  });

  /** `site-refused` (the site of the publisher said no, a 4xx: the launcher keeps it for the aerodrome and the cycle, 23 Dec 2026) and `failed` (a 404, a 5xx or a network failure, with its cause): the CLOSED fields the page may say,
   *  `status` (400 to 499 for a refusal, 400 to 599 for a failure), `host` (a plain name), `cause` (`network`, a failure only) and `held` (the answer was kept by the launcher: no request was made), and nothing else: the text
   *  of the site never reaches the screen (the ergonomist, the user's rule). Any other reason: nothing. An untrusted answer: a field that is not of its form is left out. */
  const refusal = (why, res) => why !== 'site-refused' && why !== 'failed' ? {} : {
    ...(Number.isInteger(res?.status) && res.status >= 400 && res.status <= (why === 'failed' ? 599 : 499) ? {
      status: res.status
    } : {}),
    ...(typeof res?.host === 'string' && /^[a-z0-9.-]{1,80}$/i.test(res.host) ? {
      host: res.host
    } : {}),
    ...(why === 'failed' && res?.cause === 'network' ? {
      cause: 'network'
    } : {}),
    ...(res?.held === true ? {
      held: true
    } : {})
  };
  window.AeroDBProcSource = {
    pick,
    request,
    refusal
  };
})();
