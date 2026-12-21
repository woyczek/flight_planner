/* Lignes de fin de cycle du bloc « État » (SPEC du module Données § 6.3), sorties de frame/app.js (commit de déplacement, 21 déc. 2026 : le plafond de ce fichier est atteint).
 *
 * La base ou proc/ publiés pour un cycle plus ancien que celui en vigueur (à reconstruire), ou le cycle qui se termine dans 3 jours sans rien de publié pour le suivant ;
 * calculées au moment du dessin. Le code est celui de cycleItems() du cadre, sans changement de comportement : ce que le cadre sait (la publication, le texte, les noms de
 * cycle, la date) lui est donné en paramètres. Script classique : window.FrameCycle. */
(() => {
  'use strict';

  /** Les lignes : publication (cache/…/publication.json lu par le cadre), t (la traduction du cadre), info (T.info), airacName(d), infoDate(d), go (l'adresse où la ligne mène). */
  function items(publication, t, info, airacName, infoDate, go) {
    if (!publication || !window.AeroDB?.airacCycles) return [];

    const cur = AeroDB.airacCycles(1)[0],
      next = new Date(Date.parse(`${cur}T00:00:00Z`) + 28 * 864e5).toISOString().slice(0, 10),
      soon = Date.parse(`${next}T00:00:00Z`) - Date.now() <= 3 * 864e5,
      // cycles publiés : un objet { 'AAAA-MM-JJ': {...} } (aerodb, frame/aerodb/SPEC.md « For the Données module ») ou une liste
      dates = x => Array.isArray(x) ? x : x && typeof x === 'object' ? Object.keys(x) : [],
      newest = list => list.filter(c => /^\d{4}-\d{2}-\d{2}$/.test(c)).sort().at(-1) || '',
      sets = [
        ['base', info.cycleBase, newest(Object.values(publication.base || {}).flatMap(z => dates(z?.cycles)))],
        ['proc', info.cycleProc, newest(dates(publication.proc?.cycles))]
      ];

    return sets.filter(([, , c]) => c && (c < cur || soon && c < next)).map(([k, s, c]) => ({
      k: `cycle-${k}`,
      text: c < cur ? t(info.cycleOld, {
        s: t(s),
        c: airacName(c),
        n: airacName(cur)
      }) : t(info.cycleEnds, {
        s: t(s),
        c: airacName(cur),
        d: infoDate(new Date(Date.parse(`${next}T00:00:00Z`) - 864e5).toISOString().slice(0, 10)),
        n: airacName(next)
      }),
      go,
      attn: true
    }));
  }

  window.FrameCycle = Object.freeze({
    items
  });
})();
