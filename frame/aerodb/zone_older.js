/* aerodb — une sorte que le cycle en vigueur d'une zone porte VIDE (SOG-0735). Une zone dont aucune source récente ne donne les voies
   ou les points (le Maroc, l'Italie, la Turquie… : la base publiée de leur cycle en vigueur a `airways` et `points` vides) a encore,
   dans un cycle plus ancien, une lecture non vide de ces sorties : le moteur de route la lit (tools/route_engine/nav_data.py,
   Zone.dataset : « un jeu moderne vide retombe sur le plus récent non vide ») ; la page doit lire la MÊME base. Rien n'est purgé ni
   recopié : la sorte est lue là où elle est, et la zone dit qu'elle est périmée (`z.stale[sorte]` = le cycle réellement lu ; stats()).
   Chargé par aerodb.js à la première sorte vide. Définit window.AeroDBZoneOlder. */
(() => {
  'use strict';
  if (window.AeroDBZoneOlder) return;
  /** Les sorties du moteur de route qui retombent sur un cycle plus ancien (nav_data.py : points, balises, points VFR, voies). */
  const KINDS = ['navaids', 'points', 'vrp', 'airways'];
  /** Les chemins où chercher la sorte d'un cycle plus ancien : le format découpé d'abord, puis le fichier entier (le moteur lit de même :
   *  à date égale, le jeu moderne avant l'ancien). */
  const pathsOf = (z, e, cycle, kind, PUB) => [
    e.split?.has(cycle) && (!e.kinds?.[cycle]?.length || e.kinds[cycle].includes(kind)) ? {
      path: `${PUB}${z.id}/${cycle}/${kind}.json`,
      whole: false
    } : null,
    e.whole?.has(cycle) ? {
      path: `${PUB}${z.id}/${cycle}.json`,
      whole: true
    } : null
  ].filter(Boolean);
  /** Les éléments d'une réponse (tableau non vide ou null) : `data` du format découpé, `aero[sorte]` du fichier entier. Un fichier du dépôt des
   *  données est une entrée non fiable : un tableau seulement, jamais autre chose. */
  const itemsOf = (value, whole, kind) => {
    const a = whole ? value?.aero?.[kind] : value?.data;
    return Array.isArray(a) && a.length ? a : null;
  };
  /** Garde la sorte lue au cycle `cycle` pour la zone `z` : la part, la zone dite périmée pour cette sorte, les index refaits, `change` annoncé. */
  const settle = (z, kind, cycle, items, emit) => {
    z.stale = {
      ...z.stale,
      [kind]: cycle
    };
    z.parts.set(kind, Promise.resolve(items));
    for (const k of [kind, `ident:${kind}`]) delete z.idx[k];
    emit({
      zone: z.id,
      cycle: z.cycle,
      part: kind,
      stale: cycle
    });
  };
  /** older(z, kind, { entry, PUB, readSlow, valueOf, emit }) → les éléments du dernier cycle plus ancien que `z.cycle` qui a la sorte non vide, ou
   *  null (aucun) ; `entry` : la zone du manifeste ({ cycles, split, whole, kinds }). Une lecture lente (cessé d'attendre) laisse la part « en
   *  cours » (redemandée à la prochaine question) et la garde à son arrivée. */
  async function older(z, kind, h) {
    const e = h.entry;
    if (!KINDS.includes(kind) || !z?.split || !Array.isArray(e?.cycles)) return null;
    for (const cycle of e.cycles.filter(c => c < z.cycle).sort().reverse()) {
      for (const {
          path,
          whole
        }
        of pathsOf(z, e, cycle, kind, h.PUB)) {
        const r = await h.readSlow(path, {
          zone: z.id,
          kind
        }, got => {
          const items = got && itemsOf(h.valueOf(got), whole, kind);
          if (items) settle(z, kind, cycle, items, h.emit);
        });
        if (r?.late) {
          z.parts.delete(kind);
          return null;
        }
        const items = r && itemsOf(h.valueOf(r), whole, kind);
        if (items) {
          z.stale = {
            ...z.stale,
            [kind]: cycle
          };
          return items;
        }
      }
    }
    return null;
  }
  window.AeroDBZoneOlder = {
    KINDS,
    older
  };
})();
