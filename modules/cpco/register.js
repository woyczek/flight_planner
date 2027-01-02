// V3 cpco — les deux fichiers de Missions que lit Coordination : le registre, et l'index des affectations. Un fichier qui ne se lit pas
// n'est jamais pris pour un fichier absent (l'ergonome, 30/12).
//
// Le registre des missions (missions/mission_registry.yaml) lu comme Missions le lit, UNE fois pour la « Semaine »
// (« Affecter à une mission… ») et pour « À affecter » : data.read, js-yaml du cadre au schéma CORE, shapeOf (des ancres, un document
// démesuré : illisible). N'écrit rien. Les lignes se lisent ensuite par week.js registerRows.
//
//   loadRegister(data) → { state: 'ok', doc } | { state: 'missing' } (pas de registre) | null (il ne se lit pas) ; une lecture refusée
//                        par la couche de données lève : l'appelant la dit comme illisible.
//   loadIndex(data) → { doc } (doc : l'index lu ; null, pas de fichier ou un fichier vide : personne n'a encore été affecté), ou null
//                        quand on ne sait pas : un texte qui n'est pas du JSON (tronqué, marqueurs de fusion — data.get le rend null,
//                        comme un fichier absent), un fichier que l'appareil n'a jamais pu lire (hors ligne, refusé). Ne lève jamais.
//   readSure(data, path) → la même lecture pour un autre .json : { doc } ou null. Ne lève jamais.
//   unreadText(t, ['GHI']) → « Disponibilités illisibles pour GHI : on ne peut pas dire si ce pilote est libre. » ; '' pour []. t : ctx.t.
//   unreadHtml(t, tris), UNREAD_STYLE → cette ligne dessinée et son style, les mêmes sur tous les écrans.
//   isBroken(env) → vrai pour l'enveloppe (data.read) d'un .json qui a un texte et pas de valeur : à ne jamais réécrire
//                   (seule exception : gesture.js restartWeek, demandé et confirmé par le pilote pour sa propre semaine).
import {
  shapeOf,
  REGISTRY_NODES_MAX
} from '../../frame/lib/mission.js'; // un registre à ancres ou trop gros se dit illisible, comme dans Missions
import '../../frame/lib/esc.js'; // l'échappement HTML du cadre (FrameEsc), une seule définition

/** Le registre des missions, celui que lit Missions. */
export const REGISTRY = 'missions/mission_registry.yaml';
/** L'index des affectations de Missions. */
export const ASSIGNMENTS = 'missions/affectations.json';

/** La clé des notes « ce fichier est illisible » de Coordination : au téléphone une seule note paraît à la fois, le motif du dernier geste
 *  prend la place du précédent au lieu d'attendre derrière lui. */
export const NOTE_BAD = {
  key: 'cpco-file'
};

/** Les mots d'un index illisible, [fr, en, de, es], les mêmes partout (l'ergonome, 30/12) : la notification ; puis la même
 *  chose, qui reste à l'écran la notification fermée, dans « À affecter » et le Journal (la Semaine dit ce qu'elle ne sait plus). */
export const TX = {
  more: ['Voir les {n} suivantes', 'Show the next {n}', 'Die nächsten {n} zeigen',
    'Ver las {n} siguientes'
  ], // des missions, des actions : le féminin (l'ergonome, 24/12)
  badIndex: ['Le fichier des affectations est illisible.', 'The assignments file is unreadable.', 'Die Zuweisungsdatei ist unlesbar.',
    'El archivo de asignaciones es ilegible.'
  ],
  noList: ['Affectations illisibles : la liste ne peut pas être établie.', 'Assignments unreadable: the list cannot be built.',
    'Zuweisungen unlesbar: Die Liste kann nicht erstellt werden.', 'Asignaciones ilegibles: no se puede establecer la lista.'
  ],
  // des disponibilités pas lues, de qui (les mots de l'ergonome, 01/01/2027), sur le modèle de week_view.js noFree : unreadText
  unread1: ['Disponibilités illisibles pour {p} : on ne peut pas dire si ce pilote est libre.',
    'Availability unreadable for {p}: we cannot tell whether this pilot is free.',
    'Verfügbarkeit von {p} unlesbar: Es lässt sich nicht sagen, ob dieser Pilot frei ist.',
    'Disponibilidad de {p} ilegible: no se puede decir si este piloto está libre.'
  ],
  unread: ['Disponibilités illisibles pour {p} : on ne peut pas dire si ces pilotes sont libres.',
    'Availability unreadable for {p}: we cannot tell whether these pilots are free.',
    'Verfügbarkeit von {p} unlesbar: Es lässt sich nicht sagen, ob diese Piloten frei sind.',
    'Disponibilidad de {p} ilegible: no se puede decir si estos pilotos están libres.'
  ]
};

/** La ligne des pilotes dont les disponibilités n'ont pas pu être lues, la même partout ; '' quand elles l'ont toutes été. */
export const unreadText = (t, tris) => tris.length ? t(tris.length === 1 ? TX.unread1 : TX.unread, {
  p: tris.join(', ')
}) : '';

/** La même ligne dessinée, LE bloc de tous les écrans (l'ergonome, 01/01/2027 : le trait ambre d'un état, jamais une légende) ; '' pour []. Son style,
 *  UNREAD_STYLE, est porté par la vue qui le pose. */
export const unreadHtml = (t, tris) => tris.length ? `<div class="cu-un" data-unread-week>${globalThis.FrameEsc(unreadText(t, tris))}</div>` : '';
export const UNREAD_STYLE = '.cu-un{font-size:.85em;border-left:3px solid var(--sog-warn);padding-left:7px;margin:0}\n';

/** Un .json dont le texte est là et ne se lit pas (voir l'en-tête). */
export const isBroken = env => !!env && (env.value ?? null) === null && typeof env.text === 'string' && !!env.text.trim();

/** Lit un .json sans prendre un fichier illisible pour un fichier absent (voir l'en-tête). */
export async function readSure(data, path) {
  try {
    // une lecture qui échoue rend null, comme un fichier absent : la seconde, avec le détail, dit lequel des deux
    const env = await data.read(path, {
      wait: true
    }) || await data.read(path, {
      wait: true,
      detail: true
    });
    return env?.unreadable || isBroken(env) ? null : {
      doc: env?.value ?? null
    };
  } catch {
    return null;
  }
}

/** Lit l'index des affectations (voir l'en-tête). */
export const loadIndex = data => readSure(data, ASSIGNMENTS);

/** Lit le registre (voir l'en-tête) ; un registre absent de l'appareil est attendu. */
export async function loadRegister(data) {
  const r = await data.read(REGISTRY, {
      wait: true
    }),
    v = r ? r.value ?? r.text ?? null : null;
  if (v && typeof v === 'object') return {
    state: 'ok',
    doc: v
  };
  if (typeof v !== 'string' || !v.trim()) return {
    state: 'missing'
  };
  if (!globalThis.jsyaml) await import(new URL('../../frame/lib/js-yaml.min.js', import.meta.url).href);
  const doc = globalThis.jsyaml.load(v, {
    schema: globalThis.jsyaml.CORE_SCHEMA // une date non quotée reste un texte ; aucune étiquette ni fusion construite
  });
  return shapeOf(doc, REGISTRY_NODES_MAX) ? null : {
    state: 'ok',
    doc
  };
}
