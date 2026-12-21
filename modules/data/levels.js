// V3 data — la lecture de la table des niveaux du module (meta.levels, meta.js : le cadre la lit sans ouvrir le module, A412 : meta.js n'exporte que `meta`). Des fonctions pures : le niveau d'une vue,
// d'un chapitre, et « ce chapitre est-il montré à ce niveau ». Un id absent de la table vaut 3 (jamais « montré par défaut »).
import {
  meta
} from './meta.js';

/** Le niveau d'une vue (la vue absente de la table : 3) ; `view` : « » ou le nom de la vue. */
export const viewLevel = view => meta.levels.views[String(view ?? '')] ?? 3;
/** Le niveau d'un chapitre (le chapitre absent de la table : 3). */
export const chapterLevel = id => meta.levels.chapters[String(id ?? '')] ?? 3;
/** Le chapitre `id` est-il montré au niveau `level` (un niveau illisible vaut 1) ? */
export const chapterShown = (level, id) => (Number(level) || 1) >= chapterLevel(id);
/** Le HTML d'un chapitre : '' quand le niveau ne le montre pas, sinon le même HTML dont la première balise porte `data-chapter="id"` (rien d'ajouté autour : la mise en page ne bouge pas).
 *  Un HTML vide reste vide ; un HTML qui ne commence pas par une balise est rendu tel quel (le cas K2217 le refuse pour les chapitres posés par le module). */
export const chapterMark = (level, id, html) => !html ? '' : !chapterShown(level, id) ? '' : String(html).replace(
  /^(\s*<[a-zA-Z][\w-]*)(?=[\s>/])/, `$1 data-chapter="${id}"`);
