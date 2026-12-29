// V3 frame — le câblage de « ce dont le vol a besoin » (le lot « le pays dont le vol a besoin », 24 déc. 2026 ; la règle de l'utilisateur du 23 déc. : « un pays se lit dès qu'un vol en a BESOIN »)
// Ce fichier compose le VOL que demande `aerodb.reference.need(vol)` (frame/aerodb/INTEGRATION.md « By layer », « The usual aerodrome ») et appelle `take(besoins)` : rien d'autre. Pur, sans écran, sans minuteur, sans écriture.
//
//   needFlightOf(f, { band, home }) → le vol de `need` : { home?, dep, arr, altn: [≤ 8], route: { points: [{ id?, lat, lon }] }, rules, band, example } ; null sans terrain habituel ET sans route
//       rules   : la LETTRE de la case 8 (`route.rules`, I, V, Y, Z) TELLE QUELLE (majuscule) ou null ; seule la table d'AeroDB la traduit (`layersOf`) : ni le cadre, ni la Carte, ni Carburant ne la traduisent
//       band    : 'high' | 'low' | null, par `bandOfFlight`
//       fl      : le niveau CHOISI du vol, en centaines de pieds, un entier (`level.ft` / 100, arrondi) ; absent sans niveau (jamais le plafond de la fiche)
//       date    : AAAA-MM-JJ en UTC, le jour du vol (le départ réel, sinon l'heure prévue : `refTime`), sinon aujourd'hui (`now`, en ms, pour les cas) ; le RAD change de cycle
//       type    : le code de type de l'aéronef du vol (`aircraft.type`, 2 à 4 caractères A-Z 0-9, en majuscules), TEL QUEL ; absent sans aéronef ou si le code n'a pas cette forme. Le cadre ne classe rien : « hélicoptère » se lit dans la base des types, chez AeroDB (`layersOf`)
//       home    : le terrain habituel du réglage (Réglages › Identité), un code OACI en majuscules, tel quel ; `need({ home })` vaut SEUL, sans vol : la veille l'appelle dès qu'un terrain habituel est enregistré (le pays
//                 EN ENTIER, les sources sans compte : la règle du 21 déc. 2026) ; il n'est jamais un terrain DU vol
//   needKeyOf(f)       → le PRÉ-FILTRE de la veille (terrain habituel, départ, arrivée, dégagements, points de la route tels quels, règle, niveau, plafond, JOUR du vol quand il est dit, type de l'aéronef) ; '' sans terrain habituel ni départ ni arrivée. Ni la position, ni l'heure du jour, ni le carburant, ni le jour de repli. La décision d'une demande est la RÉPONSE de `need`
//   failKeyOf(f)       → la clé d'un vol pour la mémoire des échecs (need_memory.js) : ce que le pilote a saisi, sans les points ni le niveau
//   bandOfFlight(f, levelBand) → levelBand(niveau du vol, sinon plafond de la fiche) : 'high' | 'low' | null (« règle absente + bas » ne vaut que si on dit 'low' quand le plafond est sous la coupure)
//   runNeed({ aerodb, flight, levelBand, said }) → décide (`need`) puis exécute (`take`) ; n'appelle rien sans `need` ET `take` ; ne lève jamais ; `said({ need, taken })` : ce qui s'est passé, pour la phrase de l'écran (need_say.js).
//   needFeeder({ aerodb: () => aerodb, root }) → feed(vol, home) : la veille câblée (need_watch.js + runNeed) ; le vol d'EXEMPLE ne garde que le terrain habituel (sa route ne construit rien) ; rien ne se charge avant le premier appel
// Les pélicandromes sont LIVRÉS avec l'appli (l'utilisateur, 24 déc. 2026) : `need` ne les rend jamais, ce fichier ne lit aucune mission.
// Qui appelle, et quand : la veille du vol (frame/lib/need_watch.js), une fois par CHANGEMENT de la clé, à chaque lecture du vol courant ET à chaque lecture de l'identité de l'appareil (app.js : loadDevice → liveWatch) ; ce sont les écrivains
// du vol (Carburant, la Carte) et le bloc du terrain habituel qui n'écrivent qu'à la sortie du champ ou à la validation (jamais à la touche).

import {
  createNeedWatch
} from './need_watch.js?v=0';
import {
  refTime
} from './flight_time.js?v=0';
import {
  heldOf,
  needId,
  settle
} from './need_memory.js?v=0';

const plain = v => !!v && typeof v === 'object' && !Array.isArray(v);
const text = v => typeof v === 'string' ? v.trim().toUpperCase() : '';
const POINTS_MAX = 200,
  ALTN_MAX = 8;

const pointsOf = r => (Array.isArray(r.points) ? r.points : []).slice(0, POINTS_MAX).filter(p => plain(p) && Number.isFinite(+p.lat) &&
  Number.isFinite(+p.lon) && p.lat !== null && p.lon !== null).map(p => ({
  ...(typeof p.id === 'string' && p.id ? {
    id: p.id.slice(0, 40)
  } : {}),
  lat: +p.lat,
  lon: +p.lon
}));
const altnOf = v => (Array.isArray(v) ? v : [v]).map(text).filter(Boolean).slice(0, ALTN_MAX);

export function bandOfFlight(f, levelBand) {
  if (typeof levelBand !== 'function' || !plain(f)) return null;
  const level = Number(f.level?.ft),
    ceiling = Number(f.profile?.ceilingFt);
  return levelBand(Number.isFinite(level) && level > 0 ? level : Number.isFinite(ceiling) && ceiling > 0 ? ceiling : null) ?? null;
}

const CODE = /^[A-Z][A-Z0-9]{3}$/;
const homeOf = v => CODE.test(text(v)) ? text(v) : '';
const DAY = /^\d{4}-\d{2}-\d{2}$/;
// le type de l'aéronef du vol : un code de type (2 à 4 caractères, A-Z 0-9), validé à la forme ; '' sans aéronef, ou si ce n'est pas un code
const TYPE = /^[A-Z0-9]{2,4}$/;
const typeOf = f => {
  const t = plain(f) && plain(f.aircraft) ? text(f.aircraft.type) : '';
  return TYPE.test(t) ? t : '';
};
// le jour de RÉFÉRENCE du vol (AAAA-MM-JJ, UTC) : le départ réel, sinon l'heure prévue (refTime de flight_time.js) ; '' sans l'un ni l'autre. C'est le jour que le pilote a DIT : la clé n'a que lui
const dayOf = f => {
  const t = plain(f) ? refTime(f) : null,
    d = t == null ? '' : new Date(t).toISOString().slice(0, 10);
  return DAY.test(d) ? d : '';
};
// le niveau CHOISI du vol, en centaines de pieds (un entier) ; rien sans niveau (jamais le plafond de la fiche : ce n'est pas un niveau choisi)
const flOf = f => {
  const ft = plain(f) && plain(f.level) ? Number(f.level.ft) : NaN,
    fl = Math.round(ft / 100);
  return Number.isFinite(ft) && ft > 0 && fl > 0 ? fl : null;
};

export function needFlightOf(f, {
  band = null,
  home,
  now = Date.now()
} = {}) {
  const h = homeOf(home ?? f?.home),
    r = plain(f) && plain(f.route) ? f.route : null;
  if (!h && !r) return null;
  const fl = flOf(f),
    type = typeOf(f);
  return {
    ...(h ? {
      home: h
    } : {}),
    dep: text(r?.dep),
    arr: text(r?.arr),
    altn: altnOf(r?.altn),
    route: {
      points: r ? pointsOf(r) : []
    },
    rules: text(r?.rules) || null,
    band: band === 'high' || band === 'low' ? band : null,
    // le niveau et le jour du vol, pour le RAD (la couche `fra-rad` : le cycle du RAD dépend du jour) ; le jour de repli (aujourd'hui, UTC) ne vaut que pour la demande, jamais pour la clé
    ...(fl ? {
      fl
    } : {}),
    // l'aéronef du vol, TEL QUEL : AeroDB en lit la catégorie (les hélistations d'un vol en hélicoptère) ; rien chez nous ne classe
    ...(type ? {
      type
    } : {}),
    date: dayOf(f) || new Date(Number.isFinite(now) ? now : Date.now()).toISOString().slice(0, 10),
    example: plain(f) && f.example === true
  };
}

// La clé n'est qu'un PRÉ-FILTRE de la veille (need_watch.js : la même clé revue n'appelle rien) : elle porte les coordonnées TELLES QUELLES, sans tolérance. Ce qui décide d'une demande est ce que `need` RÉPOND (runNeed) :
// un recalcul de la route à l'ouverture d'un écran (Carburant réécrit le vol) rappelle `need` (local, gratuit) mais ne demande rien tant que la réponse ne contient rien de neuf (28-29 déc. 2026, l'ergonome).
export function needKeyOf(f) {
  const n = needFlightOf(f, {
    band: null
  });
  if (!n || !n.home && !n.dep && !n.arr) return '';
  const pts = n.route.points.map(p => `${p.id || ''}@${p.lat},${p.lon}`).join(';');
  // la bande est dans la clé par le NIVEAU et le plafond, pas par la fonction : la clé ne dépend pas de ce qui est chargé
  const lv = Number(f.level?.ft) > 0 ? Number(f.level.ft) : '',
    ceil = Number(f.profile?.ceilingFt) > 0 ? Number(f.profile.ceilingFt) : '';
  // l'aéronef : en changer relit le besoin (un vol en hélicoptère demande les hélistations) ; le jour DIT du vol (l'heure prévue ou le départ réel) : le changer relit le besoin (le cycle du RAD change) ; sans jour dit, le jour de repli n'y est pas : le passage de minuit ne relance rien
  return [n.home || '', n.dep, n.arr, n.altn.join(','), pts, n.rules || '', lv, ceil, dayOf(f), n.type || ''].join('|');
}

/** La clé d'un VOL pour la mémoire des échecs : ce que le pilote a saisi (terrain habituel, départ, arrivée, dégagements, règle), ni les points recalculés, ni le niveau. */
export function failKeyOf(f) {
  const n = needFlightOf(f, {
    band: null
  });
  return !n || !n.home && !n.dep && !n.arr ? '' : [n.home || '', n.dep, n.arr, n.altn.join(','), n.rules || ''].join('|');
}

// Les lignes SANS pays ni terrain qui se REDEMANDENT : la prise du RAD (le jour, le niveau, le cycle) et les routes NAT (celles du jour). Leur identité (`|fra-rad|`, `|nat|`) est la même pour tous les vols : `asked` ne les retient pas,
// sinon un deuxième vol de la session (un autre jour, un autre niveau, le lendemain d'une appli laissée ouverte) ne demanderait plus rien. `take` garde sa mémoire par FAITS (le RAD) et `natEnsure` ses bornes (âge, essais) : un appel
// qui n'a rien à faire est local et gratuit. Jamais dans la mémoire des échecs non plus : `cleanNeed` écarte une ligne sans pays ni terrain.
export const asksAgain = x => !x?.zone && !x?.icao && (x?.layer === 'fra-rad' || x?.layer === 'nat');

export async function runNeed({
  aerodb,
  flight,
  levelBand,
  said,
  memory,
  sent,
  asked = new Set(),
  told = new Set()
} = {}) {
  try {
    const R = aerodb?.reference;
    if (typeof R?.need !== 'function' || typeof R?.take !== 'function') return null;
    const n = needFlightOf(flight, {
      band: bandOfFlight(flight, levelBand)
    });
    if (!n) return null;
    const d = await R.need(n);
    if (!(Array.isArray(d?.needs) && d.needs.length)) return null;
    // `need` est local et gratuit : il répond à chaque lecture. `take` ne part que pour ce qui n'a pas déjà été demandé dans cette session ET qui n'a pas échoué pour ce vol (refus du site, 429, source en panne : le
    // serveur de l'éditeur n'est pas martelé par un redémarrage) ; un autre vol, ou le geste du pilote sur la note d'échec, le libère. Un besoin resté en attente (poste occupé : jamais parti) repart au démarrage.
    const key = failKeyOf(flight),
      held = memory ? heldOf(await memory.read(), key) : new Set(),
      todo = d.needs.filter(x => !held.has(needId(x)) && (asksAgain(x) || !asked.has(needId(x))));
    // ce qui a échoué et reste tenu : la note d'échec revient UNE fois par session (avec son « Réessayer »), sans aucune demande : le pilote sait pourquoi rien ne part
    const still = d.needs.filter(x => held.has(needId(x)) && !told.has(needId(x)));
    if (still.length) {
      for (const x of still) told.add(needId(x));
      try {
        said?.({
          need: d,
          taken: {
            started: [],
            skipped: still.map(x => ({
              ...(x.zone ? {
                zone: x.zone
              } : {}),
              ...(x.icao ? {
                icao: x.icao
              } : {}),
              layer: x.layer,
              why: 'failed'
            }))
          }
        });
      } catch {
        /* la phrase est un confort */
      }
    }
    if (!todo.length) return null;
    for (const x of todo)
      if (!asksAgain(x)) asked.add(needId(x));
    if (asked.size > 500) asked.clear();
    const taken = await R.take(todo);
    try {
      sent?.note(key, todo, taken, c => R.preview?.(c)?.zone);
      // un besoin qui a échoué n'est pas « déjà demandé » : un autre vol (une autre clé) le redemande ; le même vol le tient (heldOf)
      for (const b of await settle(memory, key, todo, taken, c => R.preview?.(c)?.zone)) asked.delete(needId(b));
    } catch {
      /* la mémoire est un confort : jamais une demande perdue */
    }
    // ce qui s'est passé, dit à l'écran par celui qui l'a demandé (need_say.js) : une phrase qui échoue ne change rien à la demande
    try {
      said?.({
        need: d,
        taken
      });
    } catch {
      /* la phrase est un confort : jamais une demande perdue */
    }
    return taken;
  } catch {
    return null;
  }
}

export function needFeeder({
  aerodb,
  root,
  said,
  memory,
  sent,
  served
} = {}) {
  const asked = new Set(), // les besoins déjà demandés dans cette session (un redémarrage les redemande, sauf ceux qui ont échoué)
    told = new Set(); // les besoins tenus dont la note d'échec a déjà été redite dans cette session
  const watch = createNeedWatch({
    keyOf: needKeyOf,
    // le niveau (la coupure haut / bas) ne se charge que pour un vol qui le demande : jamais au premier vol venu
    run: async flight => {
      // le vol SERVI entre dans la liste de l'offre (need_memory.js) : un vol par clé, vingt au plus
      try {
        await served?.(flight);
      } catch {
        /* la liste est un confort */
      }
      return runNeed({
        aerodb: aerodb(),
        flight,
        said,
        memory,
        sent,
        asked,
        told,
        levelBand: (await import(new URL('frame/lib/current_flight.js', root).href).catch(() => null))?.levelBand
      });
    }
  });
  // le vol d'exemple ne construit rien (sa route) : il ne garde que le terrain habituel, donc la même clé qu'aucun vol ; la clé revenue à la dernière ne rappelle rien
  return (flight, home) => watch.feed({
    ...(flight?.example === true ? {} : plain(flight) ? flight : {}),
    home: homeOf(home)
  });
}
