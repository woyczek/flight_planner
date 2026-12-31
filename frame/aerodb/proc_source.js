/* aerodb — le choix de la source d'une lecture de procédures À LA DEMANDE (fetchProcedures) et le corps de sa demande au lanceur (20 déc. 2026 : l'ouverture d'une fiche peut lire les procédures d'un terrain du SIA sans geste, « auto »).
   Sorti d'aerodb.js, qui le charge au premier besoin ; ses arguments sont ce qu'aerodb.js lui prête (api, lanceur, la fabrique des échecs `no`). Définit window.AeroDBProcSource.
   `auto` est FERMÉ : `true` ou absent ; toute autre valeur est refusée (`auto-invalid`, rien n'est demandé). Une lecture d'office ne vaut que pour l'eAIP du SIA : jamais EAD Basic, jamais le paquet du Royaume-Uni. */
(() => {
  'use strict';
  if (window.AeroDBProcSource) return;
  // les mots fermés du refus d'office du lanceur (tools/regen_auto.py AUTO_WORDS), UNE cause chacun : ils passent tels quels jusqu'à l'écran
  const AUTO = ['auto-gave-up', 'auto-invalid', 'auto-limit', 'auto-nothing', 'auto-running'],
    refused = no => ({
      out: no('auto-invalid')
    });

  /** Quelle source lit `k` : { source: 'eaip' | 'ukpkg' | 'ead' } ou { out } (la réponse finale : `no-tables` pour un État que personne ne lit, `auto-invalid` pour une lecture d'office qui ne serait pas celle de l'eAIP du SIA).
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

  /** « Tenir ma base à jour d'office » décide des lectures d'office qui REMPLACENT ce que le poste garde (l'ergonome, 31 déc. 2026 : ce qui compte n'est pas la source mais si l'élément est DÉJÀ gardé) : une lecture d'office d'un terrain dont les
   *  procédures sont GARDÉES d'un cycle passé (`coverage` : 'held' ou 'partial' ET `outdated` (lecture à la main d'un cycle passé) ou `past` (index PUBLIÉ d'un cycle plus ancien que celui en vigueur)) ne part pas quand la case est décochée (`holds` : la décision unique d'AeroDBFlightNeed, la clé de Réglages lue par le cadre) ; des procédures ABSENTES se lisent (c'est le geste du
   *  pilote qui ouvre la fiche), des procédures à jour ou une case cochée (ou illisible : l'office ne s'arrête jamais en silence) aussi. Jamais pour un geste (`auto` absent). → true : ne rien lancer. */
  async function kept(k, auto, api, holds) {
    if (auto !== true) return false;
    return await Promise.resolve().then(() => holds(async () => {
      const c = await api.coverage(k);
      return !!c && (c.reason === 'held' || c.reason === 'partial') && (c.outdated === true || c.past === true);
    })).catch(() => false) === true;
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
  // SOG-0433 : l'échec « rien de lu » du lanceur (tools/regen/proc.py) rendu en code et en entiers, BORNÉS ici (le résultat du lanceur est une entrée non fiable) : `code` seulement s'il vaut exactement 'none-read' (ou 'all-refused', ci-dessous) ;
  // `counts` { docs, read, pages } : trois entiers de 0 à 9999 ; `reasons` : au plus trois paires [code, n], le code dans la liste fermée de proc_geometry et n un entier de 1 à 9999 ; le reste est jeté
  // SOG-0374 (c) : l'échec « tout refusé » (code 'all-refused', chaque procédure lue refusée par le contrôle) passe de même, le code reçu gardé et `counts.refused` (même borne) en plus
  const NONE_READ_CODES = new Set(['layout', 'low-read', 'title', 'no-legs', 'counts', 'vector', 'timeout', 'unread', 'name', 'repeat',
    'zigzag', 'unresolved', 'rf-arc', 'geometry', 'uncheckable', 'no-table', 'refused', 'other'
  ]);
  const smallInt = (v, lo) => Number.isInteger(v) && v >= lo && v <= 9999 ? v : null;
  const noneRead = res => {
    if (res?.code !== 'none-read' && res?.code !== 'all-refused') return {};
    const all = res.code === 'all-refused';
    const c = res.counts && typeof res.counts === 'object' ? res.counts : {},
      counts = {
        docs: smallInt(c.docs, 0),
        read: smallInt(c.read, 0),
        pages: smallInt(c.pages, 0),
        ...(all ? {
          refused: smallInt(c.refused, 0)
        } : {})
      },
      reasons = (Array.isArray(res.reasons) ? res.reasons : []).filter(x => Array.isArray(x) && NONE_READ_CODES.has(x[0]) && smallInt(x[
        1], 1) !== null).slice(0, 3).map(x => [x[0], x[1]]);
    return {
      code: res.code,
      ...(Object.values(counts).every(v => v !== null) ? {
        counts
      } : {}),
      ...(reasons.length ? {
        reasons
      } : {})
    };
  };
  // SOG-0948 : ce que le lanceur dit d'une lecture sans la faire échouer, `notices` : [{ code }] (jamais un texte : les `warnings` sont montrés tels quels, une notice est une
  // CLÉ que l'écran traduit). Une entrée non fiable : au plus 4, le code dans la liste fermée ; le reste est jeté.
  const NOTICE_CODES = ['vac-index-unread'],
    noticesOf = res => (Array.isArray(res?.notices) ? res.notices : []).filter(x => x && NOTICE_CODES.includes(x.code)).slice(0, 4).map(
      x => Object.fromEntries([
        ['code', x.code]
      ]));
  /** What a launcher answer of a reading of procedures says when it is NOT a success (moved out of aerodb.js, 23 Dec 2026: the ceiling I65): the failure `no(reason, more)` of the closed words (`no-launcher` is the caller's), or null for an answer that succeeded. The answer of the launcher is an untrusted input: every field is bounded here. */
  const failure = (r, res, no) => {
    if (r.cancelled) return no('cancelled');
    // SOG-0438 (contrat de V3 Frame, SOG-0432 c) : un travail libéré par le lanceur revient annulé, raison « released » : ces verbes écrivent, rien n'est relancé —
    if (r.state === 'cancelled' && r.result?.reason === 'released') return no('released');
    if (res?.ok !== true) { // un travail annulé trop tard pour l'être (fichiers déjà installés) vaut sa réussite
      if (r.status === 409) return no(AUTO.includes(r.reason) ? r.reason :
        'busy'); // la lecture d'office refusée par le lanceur (K2161) : son mot fermé
      if (r.status === 429 || r.reason === 'too-soon') return no('too-soon', { // EAD Basic : 30 s entre deux lectures
        wait: Number.isFinite(r.wait) ? r.wait : null
      });
      if (r.status === 403) return no('paired');
      if (r.state === 'cancelled') return no('cancelled');
      const why = res?.ok === false && typeof res.reason === 'string' ? res.reason : 'failed';
      return no(['no-credentials', 'no-tables', 'no-package', 'not-personal', 'cancelled', 'failed', 'host-refused', 'site-refused',
          'connection-refused-recently',
          'credentials-refused' // SOG-0825 : les refus de la porte EAD (aip/ead_take.py) ; site-refused : un 4xx du site de l'éditeur, gardé par le lanceur pour le terrain et le cycle
        ].includes(why) ? why :
        'failed', {
          message: why === 'site-refused' ? '' : String(res?.message || r.message || (r.offline ? 'launcher unreachable' : '')),
          // SOG-0825 : la fin de la suspension de l'EAD (secondes depuis 1970, UTC), avec ce seul motif ; une entrée non fiable : un entier borné, sinon rien
          ...(why === 'connection-refused-recently' && Number.isInteger(res.until) && res.until > 0 && res.until < 1e11 ? {
            until: res.until
          } : {}),
          ...(Array.isArray(res?.warnings) && why !== 'site-refused' ? {
            warnings: res.warnings
          } : {}),
          notices: noticesOf(res),
          ...refusal(why, res),
          ...(res?.stats && typeof res.stats === 'object' ? {
            stats: res.stats
          } : {}),
          ...noneRead(
            res
          ) // SOG-0433 : « rien de lu » en code et en entiers, bornés ici (le résultat du lanceur est une entrée non fiable)
        });
    }
    return null;
  };
  window.AeroDBProcSource = {
    pick,
    kept,
    request,
    refusal,
    failure,
    noticesOf
  };
})();
