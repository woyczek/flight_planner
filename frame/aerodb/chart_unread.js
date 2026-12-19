// AeroDB — les cartes du poste qu'aucun lecteur d'aujourd'hui n'a lues, et le geste qui les relance (l'ergonome, 19 déc. 2026 : UNE liste pour la fiche de la Carte, la page « Planches » et la ligne « Cartes du poste » de Données).
// chart_pages.js `acceptLocal` y prend le champ `unread` de la réponse de `base/charts { action: 'local' }` ; aerodb.js le charge avec chart_pages.js. Définit window.AeroDBChartUnread.
//
// `unread` : [{ icao, kind, cycle, why }], `why` une liste fermée : `reading` (une lecture des cartes ouvertes tourne), `no-library` (la lecture n'a trouvé aucune bibliothèque PDF), `failed` (le même PDF a échoué deux fois),
// `unread` (un fichier arrivé autrement que par un clic, ou dont l'échec a été oublié au redémarrage). Une carte lue par d'anciens lecteurs n'y est PAS : elle est lue et servie (compte `stale`), relue quand on la rouvre.
// Aucun chemin, aucun nom de fichier. Une ligne mal formée est écartée, jamais devinée.
(() => {
  if (window.AeroDBChartUnread)
    return;
  const WHY = ['reading', 'no-library', 'failed', 'unread'],
    MAX = 2000,
    plain = v => !!v && typeof v === 'object' && !Array.isArray(v),
    line = x => plain(x) && Object.keys(x).length === 4 && /^[A-Z0-9]{4,5}$/.test(x.icao) && /^[A-Z]{2,6}$/.test(x.kind) &&
    /^\d{4}-\d{2}-\d{2}$/.test(x.cycle) && WHY.includes(x.why);

  /** `{ unread, unreadCut }` de la réponse du lanceur, reconstruits champ par champ ; `{ unread: [], unreadCut: 0 }` quand le lanceur ne les dit pas (un lanceur plus ancien). */
  const of = res => ({
    unread: (Array.isArray(res?.unread) ? res.unread : []).slice(0, MAX).filter(line).map(x => ({
      icao: x.icao,
      kind: x.kind,
      cycle: x.cycle,
      why: x.why
    })),
    unreadCut: Number.isInteger(res?.unreadCut) && res.unreadCut >= 0 && res.unreadCut <= 1e6 ? res.unreadCut : 0
  });

  /** Le geste « relancer la lecture » des cartes gardées non lues : le travail `base/charts-build { kept: true }` (le même que celui d'un clic). `job` : le travail du lanceur de CE poste, ou ce qui l'empêche.
   *  → { state: 'ok', added, failed } | { state: 'busy' } (un travail de l'utilisateur tient la place) | { state: 'refused', reason } | { state: 'no-launcher' | 'paired' | 'unavailable' }. */
  async function retry(job) {
    if (typeof job === 'string') return {
      state: job
    };
    let r;
    try {
      r = await job({
        set: 'base',
        verb: 'charts-build',
        args: {
          kept: true
        }
      });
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
      failed: Number.isInteger(r.failed) ? r.failed : 0
    };
    return r.reason === 'busy' ? {
      state: 'busy'
    } : {
      state: 'refused',
      reason: typeof r.reason === 'string' ? r.reason.slice(0, 40) : 'unknown'
    };
  }
  window.AeroDBChartUnread = {
    of,
    retry
  };
})();
