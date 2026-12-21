// V3 data — le HTML d'un chapitre, au niveau de l'appareil (21 déc. 2026, la table de meta.js : meta.levels.chapters, lue par levels.js).
// Un chapitre plus haut que `ctx.level` n'est PAS dessiné (rien n'est caché après coup : le HTML n'existe pas, donc aucun bouton, aucun événement) ; un chapitre dessiné porte `data-chapter` sur sa
// première balise. Le niveau est celui du cadre pour cette page (ctx.level : l'appareil, relevé au plancher de l'appli). Un identifiant absent de la table vaut 3.
import {
  chapterMark
} from './levels.js';
import {
  S
} from './state.js';

/** Le niveau d'usage de cette page (1 à 3) ; illisible : 1. */
export const pageLevel = () => Number(S?.ctx?.level) || 1;
/** Le HTML du chapitre `id`, ou '' à ce niveau (voir chapterMark). */
export const chap = (id, html) => chapterMark(pageLevel(), id, html);
