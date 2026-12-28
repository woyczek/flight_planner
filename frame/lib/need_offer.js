// V3 frame — l'OFFRE de toutes les données d'un pays (le lot « le périmètre du vol donne le type de téléchargement », 28-29 déc. 2026 ; le cahier de l'ergonome, point 6 ; INTEGRATION d'AeroDB « The scope of the flight gives the download », règle 5).
// Qui ne vole qu'en local ou à l'intérieur d'un pays se voit PROPOSER tout le pays : `aerodb.reference.offer(vols)` décide (lecture seule : aucun réseau, aucun travail lancé ; le seuil, trois vols dans le pays, est à AeroDB) ; ce fichier
// pose la note et retient la réponse.
//   needOffer({ aerodb, memory, notify, t, lang, said }) → { check() }
//     memory       → need_memory.js : la liste des vols SERVIS par la veille (un par clé départ-arrivée-date, vingt au plus : les vols préparés, pas l'historique) et les pays refusés ; device/need_offer.json
//     said         → needSay (need_say.js) : le oui part par `reference.take([icao])` et se dit comme tout téléchargement
//     le mot du bouton : « Télécharger » ×4, lu à sa source (window.FrameJobsView.VERBS.fetch), jamais recopié
//   check() : appelée quand la liste CHANGE (un vol servi qui n'y était pas : jamais sur une horloge, jamais à la frappe, jamais à l'ouverture d'un écran). UNE note flottante avec action par pays et par session :
//     le oui est « Télécharger » ; la croix la refuse, et le refus tient pour ce pays sur cet appareil : elle ne revient pas. Une note sans réponse reste (elle ne s'efface pas seule).
//   La phrase est celle d'AeroDB (`aerodb.offerText().line(nom, langue)`) : le cadre n'en a aucune copie ; sans elle, aucune note. Aucun site neuf : `take([icao])` est le chemin du terrain habituel (les mêmes sources que « Mettre à jour ce pays »).
const ZONE = /^[a-z0-9][a-z0-9_-]{1,11}$/;

export function needOffer({
  aerodb,
  memory,
  notify,
  t,
  lang,
  said
} = {}) {
  const shown = new Set(); // les pays déjà proposés dans cette session
  let busy = Promise.resolve();
  async function examine() {
    const doc = await memory.read(),
      flights = doc.flights.map(f => ({
        dep: f.dep,
        arr: f.arr
      })),
      R = aerodb()?.reference;
    if (!flights.length || typeof R?.offer !== 'function') return;
    const d = await Promise.resolve(R.offer(flights)).catch(() => null);
    if (!d || d.ok !== true || d.offer !== true || typeof d.zone !== 'string' || !ZONE.test(d.zone) || !/^[A-Z][A-Z0-9]{3}$/.test(d.icao))
      return;
    if (shown.has(d.zone) || Object.hasOwn(doc.refused, d.zone)) return;
    const A = aerodb(),
      names = A?.zoneNames?.(d.zone),
      name = t(Array.isArray(names) && names.length ? names : [String(d.zone).toUpperCase()]),
      text = (await Promise.resolve(A?.offerText?.()).catch(() => null))?.line?.(name, lang());
    const label = window.FrameJobsView?.VERBS?.fetch; // « Télécharger » ×4, à sa source (frame/lib/jobs_view.js)
    if (typeof text !== 'string' || !text || !label)
      return; // la phrase est celle d'AeroDB, le mot celui des travaux : sans l'un ou l'autre, aucune note
    shown.add(d.zone);
    notify(text, 'info', {
      key: `need-offer-${d.zone}`,
      action: {
        label: t(label),
        run: async () => {
          const taken = await Promise.resolve(R.take?.([d.icao])).catch(() => null);
          if (taken) await said?.({
            need: d,
            taken
          });
        }
      },
      onCross: () => void memory.refuse(d.zone)
    });
  }
  return {
    check() {
      busy = busy.then(examine).catch(() => null);
      return busy;
    }
  };
}
