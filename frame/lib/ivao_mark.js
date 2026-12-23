/* La marque de la demande de connexion IVAO, gardée dans l'ONGLET (sessionStorage, clé « sogIvao » : une date, jamais un jeton) : `note()` la pose avant le départ chez IVAO ; `spent(now)` la lit ET
 * la vide, et rend vrai seulement si la demande a été faite dans cet onglet il y a moins de 15 minutes (pas dans le futur) (le retour d'IVAO ne se lit qu'à cette condition : un lien forgé « #ivao-return?access_token=… » ne pose pas
 * le compte d'un autre). Aucune des deux ne lève jamais : sessionStorage lève en navigation privée stricte (SecurityError), et une lecture qui lèverait avant que l'appelant ait remplacé l'adresse laisserait les
 * jetons du retour dans la barre d'adresse (Sécurisation, 23 déc. 2026) : sans accès au stockage, il n'y a pas de demande, donc « pas de demande en cours ». Script classique : window.FrameIvaoMark. */
(() => {
  'use strict';
  const KEY = 'sogIvao',
    FRESH_MS = 9e5; // 15 minutes

  window.FrameIvaoMark = Object.freeze({
    /** Note la demande, maintenant. */
    note() {
      try {
        sessionStorage.setItem(KEY, String(Date.now()));
      } catch {
        /* pas de stockage d'onglet : le retour se lira « pas de demande en cours » */
      }
    },
    /** Lit et vide la marque : vrai si elle date de moins de 15 minutes. */
    spent(now = Date.now()) {
      let at = NaN;
      try {
        at = +sessionStorage.getItem(KEY);
        sessionStorage.removeItem(KEY);
      } catch {
        /* sans stockage : pas de marque */
      }
      return Number.isFinite(at) && at > 0 && now - at >= 0 && now - at <
        FRESH_MS; // une date dans le futur n'est pas une demande faite il y a moins de 15 minutes
    }
  });
})();
