// V3 cpco — la lecture d'UNE semaine de la compagnie, pour la « Semaine » et pour « À affecter » quand on y vient d'une plage commune
// (SOG-1015) : les catégories, les fichiers de disponibilités de la semaine (un par pilote, free.js MAX_PILOTS au plus), l'index des affectations.
// N'écrit rien, ne dessine rien.
//
//   loadWeek(data, week) → { cats, config, models, index, unread }
//     models : Map trigramme → semaine relue (dispos.js readWeek) ou null ; index : { doc } (register.js loadIndex), null quand il ne se lit
//     pas : on ne sait plus qui est pris. Ne lève pas.
//   readDocs(data, week) → { docs: { TRI: document }, unread: ['GHI'] } : les fichiers de la semaine tels quels, et les pilotes dont le fichier est là
//     et ne se lit pas (un texte tronqué, une lecture refusée, le fichier d'un autre pilote ou d'une autre semaine) : ils ne sont pas dans docs, et
//     l'appelant les DIT (register.js unreadText) — jamais pris pour des pilotes qui n'ont rien déclaré (SOG-1022). « Affecter cette
//     mission » (modules/missions/assign_view.js) a la même lecture.
//   weekDocs(data, asked) → weekOf(tri, semaine) : les fichiers demandés ([{ tri, week }], drafts.js weeksOf) comme la règle des brouillons les attend —
//     le document ; null, pas de fichier : rien de déclaré ; undefined : il ne se lit pas, ou la liste des fichiers n'est pas encore connue.
import * as D from './dispos.js'; // la relecture bornée d'une semaine, les catégories
import {
  weekFilesFor
} from './free.js'; // les fichiers de la semaine, leurs chemins refaits du trigramme
import {
  loadIndex,
  readSure
} from './register.js'; // l'index des affectations : lu, absent ou illisible

export const CONFIG = 'config/disponibilites.json',
  PREFIX = 'disponibilites/';

/** Voir l'en-tête. */
export async function readDocs(data, week) {
  const paths = await Promise.resolve().then(() => data.list(PREFIX)).catch(() => null),
    files = weekFilesFor(paths || [],
      week), // null : pas encore connue (premier lancement hors ligne) — rien de lu, la semaine reste vide
    got = await Promise.all(files.map(f => readSure(data, f.path))),
    docs = {},
    unread = [];
  files.forEach(({
    tri
  }, i) => {
    const doc = got[i]?.doc;
    if (got[i] && (doc === null || D.readWeek(doc, {
        tri,
        week
      }))) docs[tri] = doc;
    else unread.push(tri);
  });
  return {
    docs,
    unread
  };
}

/** Voir l'en-tête. */
export async function weekDocs(data, asked) {
  const names = asked.length ? await Promise.resolve().then(() => data.list(PREFIX)).catch(() => null) : [],
    docs = new Map(await Promise.all(asked.map(async ({
      tri,
      week
    }) => {
      const path = D.weekPath(tri, week);
      return [`${tri}|${week}`, !Array.isArray(names) ? undefined : names.includes(path) ? (await readSure(data, path))?.doc : null];
    })));
  return (tri, week) => docs.get(`${tri}|${week}`);
}

/** Voir l'en-tête. */
export async function loadWeek(data, week) {
  const [cfg, {
    docs,
    unread
  }, index] = await Promise.all([Promise.resolve().then(() => data.get(CONFIG)).catch(() => null), readDocs(data, week), loadIndex(
      data)]),
    cats = D.categoriesOf(cfg);
  return {
    cats,
    config: cfg,
    index,
    unread,
    models: new Map(Object.entries(docs).map(([tri, doc]) => [tri, D.readWeek(doc, {
      tri,
      week,
      cats
    })]))
  };
}
