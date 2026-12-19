// AeroDB — les cartes du poste qu'aucun lecteur d'aujourd'hui n'a lues, et le geste qui les relance (l'ergonome, 19 déc. 2026 : UNE liste pour la fiche de la Carte, la page « Planches » et la ligne « Cartes du poste » de Données).
// chart_pages.js `acceptLocal` y prend le champ `unread` de la réponse de `base/charts { action: 'local' }` ; aerodb.js le charge avec chart_pages.js. Définit window.AeroDBChartUnread.
//
// `unread` : [{ icao, kind, cycle, why }], `why` une liste fermée : `reading` (une lecture des cartes ouvertes tourne), `no-library` (la lecture n'a trouvé aucune bibliothèque PDF), `failed` (le même PDF a échoué deux fois),
// `unread` (un fichier arrivé autrement que par un clic, ou dont l'échec a été oublié au redémarrage). Une ligne `failed` porte en plus `reason` quand le lanceur la connaît : un mot de la liste fermée de frame/lib/pdf_cause.js, jamais un texte. Une carte lue par d'anciens lecteurs n'y est PAS : elle est lue et servie (compte `stale`), relue quand on la rouvre.
// Aucun chemin, aucun nom de fichier. Une ligne mal formée est écartée, jamais devinée.
(() => {
  if (window.AeroDBChartUnread)
    return;
  const WHY = ['reading', 'no-library', 'failed', 'unread'],
    REASONS = ['unreadable', 'timeout', 'output', 'path', 'unknown'], // frame/lib/pdf_cause.js REASONS
    TRIES = 8,
    WAIT_MS =
    2500, // un geste attend son tour derrière un travail de fond : au plus TRIES x WAIT_MS, jamais refusé sur l'instant (la règle du 16 déc.)
    MAX = 2000,
    plain = v => !!v && typeof v === 'object' && !Array.isArray(v),
    line = x => plain(x) && Object.keys(x).length === (x.reason === undefined ? 4 : 5) && /^[A-Z0-9]{4,5}$/.test(x.icao) && /^[A-Z]{2,6}$/
    .test(x.kind) && /^\d{4}-\d{2}-\d{2}$/.test(x.cycle) &&
    WHY.includes(x.why) && (x.reason === undefined || x.why === 'failed' && REASONS.includes(x.reason));

  /** `{ unread, unreadCut }` de la réponse du lanceur, reconstruits champ par champ ; `{ unread: [], unreadCut: 0 }` quand le lanceur ne les dit pas (un lanceur plus ancien). */
  const of = res => ({
    unread: (Array.isArray(res?.unread) ? res.unread : []).slice(0, MAX).filter(line).map(x => ({
      icao: x.icao,
      kind: x.kind,
      cycle: x.cycle,
      why: x.why,
      ...(x.reason === undefined ? {} : {
        reason: x.reason
      })
    })),
    unreadCut: Number.isInteger(res?.unreadCut) && res.unreadCut >= 0 && res.unreadCut <= 1e6 ? res.unreadCut : 0
  });

  /** Le geste « relire » : le travail `base/charts-build { kept: true, again }` (le même que celui d'un clic, sans l'adresse). `job` : le travail du lanceur de CE poste, ou ce qui l'empêche.
   *  `o.sha256` : relire CETTE carte (une page de « Planches » ouverte, sa boîte manquante) ; sans lui : les cartes ouvertes non lues, leurs échecs oubliés. Le geste attend son tour derrière un travail de fond
   *  (`busy` n'est rendu qu'après TRIES essais) ; `sleep` (les essais) remplace l'attente.
   *  → { state: 'ok', added, failed, reason? } (la lecture est finie : `reason`, un mot de pdf_cause.js, quand une carte a échoué) | { state: 'busy' } | { state: 'refused', reason } | { state: 'no-launcher' | 'paired' | 'unavailable' }. */
  async function retry(job, o, sleep = ms => new Promise(ok => setTimeout(ok, ms))) {
    if (typeof job === 'string') return {
      state: job
    };
    const sha = o?.sha256;
    if (sha !== undefined && !(typeof sha === 'string' && /^[0-9a-f]{64}$/.test(sha))) return {
      state: 'refused',
      reason: 'bad-sha'
    };
    const body = {
      set: 'base',
      verb: 'charts-build',
      args: {
        kept: true,
        again: sha === undefined ? true : sha
      }
    };
    for (let n = 1;; n++) {
      let r;
      try {
        r = await job(body);
      } catch {
        return {
          state: 'unavailable'
        };
      }
      if (!plain(r)) return {
        state: 'unavailable'
      };
      if (r.ok === true) return {
        state: 'ok',
        added: Number.isInteger(r.added) ? r.added : 0,
        failed: Number.isInteger(r.failed) ? r.failed : 0,
        ...(REASONS.includes(r.reason) ? {
          reason: r.reason
        } : {})
      };
      if (r.reason !== 'busy') return {
        state: 'refused',
        reason: typeof r.reason === 'string' ? r.reason.slice(0, 40) : 'unknown'
      };
      if (n >= TRIES) return {
        state: 'busy'
      };
      await sleep(WAIT_MS);
    }
  }
  window.AeroDBChartUnread = {
    of,
    retry
  };
})();
