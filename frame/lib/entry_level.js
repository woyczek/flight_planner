/* Le niveau d'une ENTRÉE du menu (21 déc. 2026, l'ergonome ; table de BUGS ec4321a3f7) : jusqu'ici une entrée valait le niveau de son module (meta.level) ; un module qui montre
 * plusieurs vues à des niveaux différents (Données : « » à 3, « planches » à 2) donne `meta.levels.views`, { vue: niveau }, et chaque entrée de menu prend le niveau de SA vue.
 *
 * La vue d'une entrée est son `view=` (la requête de l'entrée) ; une vue absente de la table vaut 3 (jamais « montrée par défaut », comme la table de Données) ; un module sans
 * table garde son niveau. Le module, lui, reste monté dès sa vue la plus basse (meta.level est dérivé) et garde chaque vue à son niveau en son sein (carte fermée, `[data-locked]`).
 * Pur : aucun accès à la page. Script classique : window.FrameEntryLevel. */
(() => {
  'use strict';

  const tables = {}; // module → { vue: niveau }, relevé avec meta.js (note)

  /** Retient la table des vues d'un module (meta.levels.views) et rend le niveau du module tel qu'il est : pour le relevé de `readLevels`, qui garde son niveau en une ligne. */
  function note(id, level, levels) {
    const views = levels && typeof levels === 'object' ? levels.views : null;

    if (views && typeof views === 'object') tables[id] = views;
    else delete tables[id];

    return level;
  }

  /** Le niveau d'une entrée { id, query? } : celui de sa vue dans la table de son module, sinon celui du module (`moduleLevel[id]`, 1 tant qu'il est inconnu). */
  function of(entry, moduleLevel) {
    const own = moduleLevel[entry.id] ?? 1,
      views = tables[entry.id];

    if (!views) return own;

    const view = new URLSearchParams(entry.query || '').get('view') || '',
      level = Number(views[view]);

    return Math.max(own, Number.isInteger(level) && level >= 1 && level <= 3 ? level : 3);
  }

  /** La première entrée du module `id` (dans la liste `entries`, celle du menu) permise au niveau `level` : c'est elle que porte l'onglet du téléphone et que son toucher ouvre ; null si aucune. */
  function first(id, entries, moduleLevel, level) {
    return entries.find(m => m.id === id && of(m, moduleLevel) <= level) || null;
  }

  /** Le nom de l'onglet `tab` d'une barre (`t` : la traduction du cadre) : le sien, sauf quand son module n'a qu'une entrée permise qui n'est pas son entrée par défaut (Maintenance au niveau
   *  Courant : « Cartes » à la place de « Données ») ; elle porte alors SON nom, jamais celui d'une page fermée. */
  function name(tab, t, entries, moduleLevel, level) {
    const ids = tab.modules || [],
      id = ids.length === 1 ? ids[0] : '',
      def = entries.find(m => m.id === id),
      now = id ? first(id, entries, moduleLevel, level) : null;

    return t(now && def && now !== def ? now.label : tab.label);
  }

  window.FrameEntryLevel = Object.freeze({
    note,
    of,
    first,
    name
  });
})();
