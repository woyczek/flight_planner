// V3 frame — le montage de ce qu'un vol demande (le lot « le périmètre du vol donne le type de téléchargement », 28-29 déc. 2026) : la veille (need_flight.js), la phrase de ce qui part (need_say.js), la mémoire de l'appareil
// (need_memory.js : les vols servis, les refus, les échecs) et l'offre d'un pays entier (need_offer.js), assemblées en UN endroit pour que frame/app.js n'ait qu'une ligne. Chargé au premier besoin : le premier appel est la première
// lecture du vol (au démarrage : seulement ce qu'un vol saisi attend encore et qui n'a pas échoué).
//   needKit({ aerodb: () => aerodb, root, t, notify, dismissNote, lang, store }) → { feed(vol, terrainHabituel) }
//     store : la couche des documents de l'appareil ({ get, put } : device/need_offer.json, voir need_memory.js)
import {
  needFeeder
} from './need_flight.js?v=0';
import {
  needSay
} from './need_say.js?v=0';
import {
  needOffer
} from './need_offer.js?v=0';
import {
  needMemory
} from './need_memory.js?v=0';

export const NEED_MEMORY = 'device/need_offer.json';

export function needKit({
  aerodb,
  root,
  t,
  notify,
  dismissNote,
  lang,
  store
} = {}) {
  const memory = needMemory({
      get: () => store.get(NEED_MEMORY),
      put: d => store.put(NEED_MEMORY, d)
    }),
    said = needSay({
      aerodb,
      t,
      notify,
      dismissNote,
      root,
      memory
    }),
    offer = needOffer({
      aerodb,
      memory,
      notify,
      t,
      lang,
      said
    });
  return {
    feed: needFeeder({
      aerodb,
      root,
      said,
      memory,
      // un vol SERVI (départ, arrivée, date) entre dans la liste de l'offre ; l'offre n'est examinée que si la liste a changé
      served: async flight => {
        const f = flight?.route;
        if (f && await memory.serve({
            dep: f.dep,
            arr: f.arr,
            date: String(flight.planned_at || flight.date || '').slice(0, 10)
          })) await offer.check();
      }
    })
  };
}
