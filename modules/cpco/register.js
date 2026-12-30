// V3 cpco — le registre des missions (missions/mission_registry.yaml) lu comme Missions le lit, UNE fois pour la « Semaine »
// (« Affecter à une mission… ») et pour « À affecter » : data.read, js-yaml du cadre au schéma CORE, shapeOf (des ancres, un document
// démesuré : illisible). N'écrit rien. Les lignes se lisent ensuite par week.js registerRows.
//
//   loadRegister(data) → { state: 'ok', doc } | { state: 'missing' } (pas de registre) | null (il ne se lit pas) ; une lecture refusée
//                        par la couche de données lève : l'appelant la dit comme illisible.
import {
  shapeOf,
  REGISTRY_NODES_MAX
} from '../../frame/lib/mission.js'; // un registre à ancres ou trop gros se dit illisible, comme dans Missions

/** Le registre des missions, celui que lit Missions. */
export const REGISTRY = 'missions/mission_registry.yaml';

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
