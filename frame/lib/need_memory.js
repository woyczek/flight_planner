// V3 frame — la mémoire de l'appareil de ce que la veille d'un vol a servi (le lot « le périmètre du vol donne le type de téléchargement », 29 déc. 2026 ; l'ergonome : « le cadre tient la liste lui-même »).
// UN document, device/need_offer.json, UN écrivain (ce fichier) : { flights: [{ dep, arr, date }], refused: { <zone>: 'AAAA-MM-JJ' }, failed: { key, needs: [{ zone?, layer, icao? }] } }.
//   · flights : les vols que la veille a SERVIS (la clé : départ, arrivée, date), un par clé (la même clé revue ne compte pas deux fois), VINGT au plus, le plus ancien sort (un magasin borné qui évince, jamais « plein ») ;
//     c'est cette liste que `reference.offer` reçoit : les vols PRÉPARÉS depuis le début de cette liste, pas l'historique du pilote. Que des codes de terrain et des dates ;
//   · refused : les pays dont le pilote a refusé l'offre (la croix de la note) : ils ne reviennent pas sur cet appareil ;
//   · failed : la clé du vol (`failKeyOf` : terrain habituel, départ, arrivée, dégagements, règle ; pas les points, pas le niveau) et les BESOINS (les entrées de `need`, telles quelles : pays ou terrain, couche) dont le
//     téléchargement a ÉCHOUÉ (refus du site, 429, source en panne) : au démarrage ils ne sont PAS redemandés pour le même vol ; un changement du vol (une autre clé) les libère ; le geste du pilote sur la note
//     d'échec (« Réessayer ») REJOUE exactement ces besoins, rien de plus (l'ergonome, 29 déc. 2026 : un échec n'élargit jamais le périmètre). Le serveur de l'éditeur n'est jamais martelé par un redémarrage.
// Propre à l'appareil, jamais synchronisé, effacé avec la base du cadre par « Tout réinitialiser ». Les écritures se suivent (une file) : une lecture-modification-écriture ne s'entrecroise jamais avec une autre.
const MAX = 20,
  ZONE = /^[a-z0-9][a-z0-9_-]{1,11}$/,
  CODE = /^[A-Z0-9]{2,8}$/,
  ICAO = /^[A-Z][A-Z0-9]{3}$/,
  LAYER = /^[a-z][a-z0-9-]{1,19}$/,
  NEEDS_MAX = 16,
  DAY = /^\d{4}-\d{2}-\d{2}$/;
const plain = v => !!v && typeof v === 'object' && !Array.isArray(v);

/** Une entrée de `need` lue comme une entrée NON FIABLE : { zone?, layer, icao? } ou null. */
export const cleanNeed = x => plain(x) && typeof x.layer === 'string' && LAYER.test(x.layer) && (typeof x.zone === 'string' && ZONE.test(x
  .zone) || typeof x.icao === 'string' && ICAO.test(x.icao)) ? {
  ...(typeof x.zone === 'string' && ZONE.test(x.zone) ? {
    zone: x.zone
  } : {}),
  layer: x.layer,
  ...(typeof x.icao === 'string' && ICAO.test(x.icao) ? {
    icao: x.icao
  } : {}),
  ...(x.job === true ? {
    job: true,
    ...(window.FrameJobsView?.failCause?.(x.cause) ? {
      cause: x.cause
    } :
    {}) // la CAUSE que le lanceur a posée à la fin du travail (liste fermée de six) : au démarrage suivant, la note dit la même phrase
  } : {}) // le besoin a échoué APRÈS son départ, dans le travail du lanceur (et non à la demande) : la phrase n'est pas la même
} : null;

/** L'identité d'un besoin (pour comparer : tenu, déjà demandé) : pays, couche, terrain. */
export const needId = x => `${x?.zone ?? ''}|${x?.layer ?? ''}|${x?.icao ?? ''}`;

/** Le document lu comme une entrée NON FIABLE : seule la forme attendue survit. */
export function clean(d) {
  const o = plain(d) ? d : {};
  const flights = (Array.isArray(o.flights) ? o.flights : []).filter(f => plain(f) && CODE.test(f.dep) && CODE.test(f.arr) && DAY.test(f
    .date)).map(f => ({
    dep: f.dep,
    arr: f.arr,
    date: f.date
  })).slice(-MAX);
  const refused = {};
  if (plain(o.refused))
    for (const [z, day] of Object.entries(o.refused))
      if (ZONE.test(z) && DAY.test(day)) refused[z] = day;
  const needs = plain(o.failed) && Array.isArray(o.failed.needs) ? o.failed.needs.map(cleanNeed).filter(Boolean).slice(0, NEEDS_MAX) : [];
  const failed = needs.length && typeof o.failed.key === 'string' && o.failed.key.length <= 4000 ? {
    key: o.failed.key,
    needs
  } : null;
  return {
    flights,
    refused,
    failed
  };
}

/** Le jour, « AAAA-MM-JJ », d'un instant (maintenant par défaut). */
export const dayOf = (at = Date.now()) => new Date(at).toISOString().slice(0, 10);

export function needMemory(store) {
  let chain = Promise.resolve();
  const load = async () => clean(await Promise.resolve(store?.get?.()).catch(() => null));
  /** `fn(doc)` rend le nouveau document, ou null pour ne rien écrire ; les appels se suivent. */
  const update = fn => (chain = chain.then(async () => {
    const d = await load(),
      n = fn(d);
    if (n) await Promise.resolve(store?.put?.(n)).catch(() => null);
    return n;
  }).catch(() => null));
  return {
    read: () => chain.then(load),
    /** Un vol servi : ajouté s'il n'y est pas (même départ, arrivée et date) ; → vrai si la liste a changé. */
    serve: f => update(d => {
      const e = {
        dep: String(f?.dep ?? '').toUpperCase(),
        arr: String(f?.arr ?? '').toUpperCase(),
        date: DAY.test(f?.date) ? f.date : dayOf()
      };
      if (!CODE.test(e.dep) || !CODE.test(e.arr) || d.flights.some(x => x.dep === e.dep && x.arr === e.arr && x.date === e.date))
        return null;
      return {
        ...d,
        flights: [...d.flights, e].slice(-MAX)
      };
    }).then(n => !!n),
    /** Le pays dont l'offre est refusée (la croix). */
    refuse: zone => update(d => ZONE.test(zone) && !Object.hasOwn(d.refused, zone) ? {
      ...d,
      refused: {
        ...d.refused,
        [zone]: dayOf()
      }
    } : null),
    /** Des besoins dont le téléchargement a échoué pour CE vol (la clé) : la liste d'un autre vol est remplacée. */
    fail: (key, needs) => update(d => {
      const same = d.failed?.key === key,
        fresh = needs.map(cleanNeed).filter(
          Boolean), // le plus récent l'emporte (un échec à la demande efface « après son départ », et inversement)
        all = [...(same ? d.failed.needs.filter(x => !fresh.some(y => needId(y) === needId(x))) : []), ...fresh].filter((x, i, l) => l
          .findIndex(y => needId(
            y) === needId(x)) === i).slice(0, NEEDS_MAX);
      return all.length && typeof key === 'string' && key.length <= 4000 ? {
        ...d,
        failed: {
          key,
          needs: all
        }
      } : null;
    }),
    /** Libère les besoins que `match(besoin)` désigne (ce qui n'a plus échoué) ; sans filtre : tous. */
    release: match => update(d => {
      if (!d.failed) return null;
      const needs = typeof match === 'function' ? d.failed.needs.filter(x => !match(x)) : [];
      if (needs.length === d.failed.needs.length) return null;
      return {
        ...d,
        failed: needs.length ? {
          key: d.failed.key,
          needs
        } : null
      };
    })
  };
}

/** Les besoins (leur identité) que le démarrage ne redemande pas : ceux dont un téléchargement a échoué POUR CE VOL ; un autre vol : aucun. */
export const heldOf = (doc, key) => new Set(doc?.failed && doc.failed.key === key ? doc.failed.needs.map(needId) : []);

/** La zone d'une entrée de `skipped` : sa zone, sinon celle de son terrain (`zoneOfCode(icao)`) ; validée ('' sinon). */
export const zoneOfSkipped = (s, zoneOfCode) => {
  const z = typeof s?.zone === 'string' ? s.zone : typeof s?.icao === 'string' ? zoneOfCode?.(s.icao) : '';
  return typeof z === 'string' && ZONE.test(z) ? z : '';
};

/** Un refus qui est un ÉCHEC pour le pilote : le téléchargement a échoué (`failed`), ou le lanceur a abandonné d'office (`auto-gave-up` : deux échecs ou deux arrêts par le pilote, AeroDB 29 déc. 2026) : le pilote dont
 *  le vol attend des données qui ne viendront pas doit le savoir, UNE fois par session, avec « Réessayer » (le geste passe la garde). Les autres mots (`auto-running`, `auto-nothing`, `auto-limit`, `busy`…) ne sont pas des échecs. */
const isFail = s => s?.why === 'failed' || s?.why === 'auto-gave-up';

/** Les pays dont un téléchargement a ÉCHOUÉ dans ce que `take` a rendu (`skipped`, motif `failed` ou `auto-gave-up`) ; sans doublon, 12 au plus. */
export const failedZones = (taken, zoneOfCode) => [...new Set((Array.isArray(taken?.skipped) ? taken.skipped : []).filter(isFail).map(s =>
  zoneOfSkipped(s, zoneOfCode)).filter(Boolean))].slice(0, 12);

/** Les pays d'une liste de `taken` (`started`) : des identifiants de zone, ou { zone, layer } ; validés, sans doublon, 12 au plus ; autre chose qu'une liste : aucun. */
export const zonesOf = list => [...new Set((Array.isArray(list) ? list : []).map(x => typeof x === 'string' ? x : x?.zone).filter(z =>
  typeof z === 'string' && ZONE.test(z)))].slice(0, 12);

/** Le pays d'un besoin : sa zone, sinon celle de son terrain (`zoneOfCode(icao)`) ; '' sinon. */
export const zoneOfNeed = (x, zoneOfCode) => zoneOfSkipped(x, zoneOfCode);

/** Les besoins de `todo` dont le téléchargement a ÉCHOUÉ dans ce que `take` a rendu : par pays, et par couche quand l'entrée de `skipped` la donne. */
export function failedNeeds(todo, taken, zoneOfCode) {
  const bad = (Array.isArray(taken?.skipped) ? taken.skipped : []).filter(isFail).map(s => ({
    zone: zoneOfSkipped(s, zoneOfCode),
    layer: typeof s.layer === 'string' ? s.layer : ''
  })).filter(s => s.zone);
  return (Array.isArray(todo) ? todo : []).map(cleanNeed).filter(Boolean).map(({
    job,
    cause,
    ...x
  }) => x).filter(x => bad.some(s => s.zone === zoneOfNeed(x, zoneOfCode) &&
    (!s.layer || s.layer === x.layer)));
}

/** Après un `take` : ce qui a échoué est écrit (clé du vol), tout le reste de `todo` est libéré (parti, en attente : jamais un échec). */
export async function settle(memory, key, todo, taken, zoneOfCode) {
  const bad = failedNeeds(todo, taken, zoneOfCode),
    ids = new Set(bad.map(needId)),
    mine = new Set((Array.isArray(todo) ? todo : []).map(needId));
  if (bad.length) await memory?.fail(key, bad);
  await memory?.release(x => mine.has(needId(x)) && !ids.has(needId(x)));
  return bad;
}

/** Ce que la veille a DEMANDÉ et dont le travail court ou attend (`started`, `waiting` de `take`), par pays : { clé du vol, besoins }. Le travail d'un pays qui échoue ensuite chez l'éditeur (la fin que la pastille des travaux
 *  dit : l'événement 'sog-job-end') est gardé comme un refus de `take` : au démarrage suivant `need` le liste encore, il n'est PAS redemandé. Session seulement : un travail d'une page rechargée n'est pas suivi d'ici. */
export function sentLedger() {
  const m = new Map();
  return {
    note(key, todo, taken, zoneOfCode) {
      const live = new Set([...zonesOf(taken?.started), ...zonesOf(taken?.waiting)]);
      for (const x of (Array.isArray(todo) ? todo : []).map(cleanNeed).filter(Boolean)) {
        const z = zoneOfNeed(x, zoneOfCode);
        if (!live.has(z)) continue;
        const e = m.get(z) ?? {
          key,
          needs: []
        };
        if (!e.needs.some(y => needId(y) === needId(x))) e.needs.push(x);
        e.key = key;
        m.set(z, e);
      }
      while (m.size > 50) m.delete(m.keys().next().value);
    },
    get: zone => m.get(zone) ?? null,
    drop: zone => void m.delete(zone)
  };
}
