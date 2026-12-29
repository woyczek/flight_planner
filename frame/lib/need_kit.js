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
  needMemory,
  sentLedger,
  zoneOfNeed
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
    sent = sentLedger(),
    said = needSay({
      aerodb,
      t,
      notify,
      dismissNote,
      root,
      memory,
      sent
    }),
    offer = needOffer({
      aerodb,
      memory,
      notify,
      t,
      lang,
      said
    });
  // la FIN d'une mise à jour que la veille a demandée (la pastille des travaux la lit, frame/lib/jobs_pill.js : 'sog-job-end') : un travail accepté qui ÉCHOUE chez l'éditeur est gardé comme un refus de `take` (il n'est pas
  // redemandé au démarrage suivant) et dit avec la phrase des travaux ; un travail qui réussit libère ses besoins. Seuls les pays que la veille a demandés dans cette session comptent (les autres travaux ont leur écran).
  const onEnd = async e => {
    const d = e?.detail;
    // la note « se téléchargent » est vraie TANT QUE le travail de CE pays court : à sa fin (réussite ou échec ; l'événement n'est posé que sur une fin LUE : une lecture qui échoue n'est pas une fin), elle se ferme ; un échec la remplace
    // ensuite par sa propre note (plus bas) ; les autres pays du vol gardent la leur jusqu'à leur propre fin
    if (d?.set === 'base' && d.verb === 'update' && Array.isArray(d.zones))
      for (const zone of d.zones.slice(0, 12))
        if (typeof zone === 'string') dismissNote?.(`need-building-${zone}`);
    if (d?.set !== 'base' || d.verb !== 'update' || d.why !== 'update-data' || !Array.isArray(d.zones)) return;
    for (const zone of d.zones.slice(0, 12)) {
      const mine = typeof zone === 'string' ? sent.get(zone) : null;
      if (!mine) continue;
      sent.drop(zone);
      if (d.ok === true) await memory.release(x => zoneOfNeed(x, c => aerodb()?.reference?.preview?.(c)?.zone) === zone);
      else {
        await memory.fail(mine.key, mine.needs.map(x => ({
          ...x,
          job: true,
          cause: d.cause
        })));
        await said.jobFailed({
          zone,
          cause: d.cause,
          name: typeof d.name === 'string' ? d.name.slice(0, 120) : ''
        });
      }
    }
  };
  window.addEventListener('sog-job-end', e => void onEnd(e).catch(() => null));
  return {
    feed: needFeeder({
      aerodb,
      root,
      said,
      memory,
      sent,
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
