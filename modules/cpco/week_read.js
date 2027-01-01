// V3 cpco — la lecture d'UNE semaine de la compagnie, pour la « Semaine » et pour « À affecter » quand on y vient d'une plage commune
// (SOG-1015) : les catégories, les fichiers de disponibilités de la semaine (un par pilote, free.js MAX_PILOTS au plus), l'index des affectations.
// N'écrit rien, ne dessine rien.
//
//   loadWeek(data, week) → { cats, models, index }
//     models : Map trigramme → semaine relue (dispos.js readWeek) ou null ; index : { doc } (register.js loadIndex), null quand il ne se lit
//     pas : on ne sait plus qui est pris. Une lecture en échec ne lève pas : le fichier ne compte pas.
import * as D from './dispos.js'; // la relecture bornée d'une semaine, les catégories
import {
  weekFilesFor
} from './free.js'; // les fichiers de la semaine, leurs chemins refaits du trigramme
import {
  loadIndex
} from './register.js'; // l'index des affectations : lu, absent ou illisible

export const CONFIG = 'config/disponibilites.json',
  PREFIX = 'disponibilites/';

export async function loadWeek(data, week) {
  const get = path => Promise.resolve().then(() => data.get(path)).catch(() => null);
  const [cfg, paths, index] = await Promise.all([get(CONFIG), Promise.resolve().then(() => data.list(PREFIX)).catch(() => null),
      loadIndex(data)
    ]),
    cats = D.categoriesOf(cfg),
    files = weekFilesFor(paths || [],
      week), // null : pas encore connue (premier lancement hors ligne) — rien de lu, la semaine reste vide
    docs = await Promise.all(files.map(f => get(f.path)));
  return {
    cats,
    index,
    models: new Map(files.map((f, i) => [f.tri, D.readWeek(docs[i], {
      tri: f.tri,
      week,
      cats
    })]))
  };
}
