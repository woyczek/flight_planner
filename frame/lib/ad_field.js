// V3 cadre — un champ de terrain (SOG-0465, sorti de modules/fuel/adnames.js, V3_SPECIFICATION § 10.27) : le nom du terrain là où son
// code est (« LFPO — Paris-Orly » sous le champ) et la complétion progressive (sept propositions au plus, aérodromes seulement, par le
// code, le nom, le pays ou la ville), posée par-dessus la page par suggest_list.js. Un seul bloc pour Carburant (départ, arrivée,
// dégagement) et l'atelier de Missions (départ, arrivée) : l'écran donne ses champs, le bloc fait le reste. Ni réseau ni stockage à lui :
// aerodb vient du contexte que l'écran lui passe (ctx.aerodb), jamais d'une globale.
//
// Interface étroite (createAdField(host) → api) :
//   host = {
//     ctx,          contexte du montage (t, lang, aerodb)
//     body(),       le corps de l'écran (null une fois démonté)
//     gone(),       le montage a-t-il été démonté ou remplacé
//     keys,         les clés des champs ([data-k="<clé>"]) qui portent un code de terrain : ['dep', 'arr', 'altn'], ['eddep', 'edarr']…
//     value(k),     facultatif : la valeur d'une clé quand son champ n'est pas à l'écran (Carburant : la route du vol)
//     idPrefix,     facultatif : le préfixe des identifiants des propositions ('ad-sug')
//     points,       facultatif (SOG-0480) : vrai, le champ propose AUSSI les points de la base (balises, points du réseau, points de
//                   report : « LF485 », « REN »), après les terrains ; sans lui, des terrains seulement (Carburant)
//     texts         facultatif : un objet { clé: [fr, en, de, es] } (clé « unknown » par exemple) — des lignes de texte (les clés de TX : unknown, listLabel, navaid, point, vrp)
//                   qui remplacent celles du bloc POUR CE MONTAGE SEUL (l'atelier de Missions dit « Terrain inconnu : indiquez sa position. »,
//                   Carburant garde « inconnu ») ; une clé inconnue, une ligne qui n'a pas quatre textes ou dont un texte est vide après
//                   nettoyage est ignorée (le texte commun reste) ; chaque texte : sans caractère de commande, borné à 200 signes
//     near()        facultatif, avec points : { lat, lon } de référence (le départ de la mission) — les homonymes d'un point sont
//                   classés par distance, et le choix d'un point rend son identifiant AVEC sa position :
//                   le champ reçoit l'identifiant, ses data-lat / data-lon / data-code reçoivent la position choisie (positionOf)
//   }
//   api = { paint, onInput, onKey, onFocusOut, onPointerDown, onClick, texts, isPicking, known, hitsFor, nameKnown, positionOf, isCode,
//           stop }
//   zoneAt(zones, p) : la zone d'une position (exporté pour modules/fuel/zone_gap.js)
//
// Le marquage de l'écran : un champ [data-k="<clé>"] par clé ; facultatifs, une ligne [data-adline="<clé>"] sous un champ (le nom
// et le code ; hauteur à réserver par l'écran) et des [data-adtext][data-code] ailleurs (le nom seul ; « Nom · fermé » pour un terrain fermé). La liste est un seul élément
// [data-adsug] du conteneur des champs. Le nom vient de aerodb.coords, gardé par code jusqu'au prochain changement de la base ; sa règle
// de texte est celle de adnames.js (Carburant et la Carte).
// Un terrain que la base dit FERMÉ (AeroDB.natureOf(fiche) === 'ferme'; le mot, AeroDB.natureWord('ferme') : une seule table) est dit tel : la ligne
// « LFXX — Nom · fermé » (data-nature="ferme" sur la ligne) et la proposition « Nom (fermé) » ; aucune autre nature ne se dit ici ; le nom seul de chaque [data-adtext] le dit aussi (« Nom · fermé »).
import {
  adLabel,
  adLine,
  isCode,
  isIcao,
  isIcaoAlpha
} from './adnames.js'; // la règle de texte du nom, partagée avec la Carte (§ 10.27) ; la forme d'un code (SOG-0468 (2))
import {
  createSuggestList
} from './suggest_list.js'; // la liste de propositions, commune à tous les champs qui proposent (et sa ligne d'état, SOG-0853)
import {
  foldLower
} from './text.js'; // SOG-0468 (2) : le pliage des textes, une fois dans le cadre
const TX = {
  unknown: ['inconnu', 'unknown', 'unbekannt', 'desconocido'],
  // 14 déc. 2026 : la base n'a pas pu être lue — ce n'est pas « inconnu »
  unavailable: ['non vérifié : base aéronautique indisponible', 'not checked: aeronautical database unavailable',
    'nicht geprüft: Luftfahrtdatenbank nicht verfügbar',
    'sin verificar: base aeronáutica no disponible'
  ],
  // SOG-0983 (25 déc. 2026, l'ergonome) : le pays du code n'est pas construit sur ce poste — le code est gardé, la phrase le dit, sans promesse de téléchargement
  unbuilt: ['non vérifié : ce pays n’est pas encore sur ce poste', 'not checked: this country is not yet on this workstation',
    'nicht geprüft: dieses Land ist noch nicht auf diesem Rechner', 'sin verificar: este país aún no está en este equipo'
  ],
  listLabel: ['Terrains proposés', 'Suggested aerodromes', 'Vorgeschlagene Flugplätze', 'Aeródromos propuestos'],
  // SOG-0480 : le genre d'un point proposé
  navaid: ['balise', 'navaid', 'Funkfeuer', 'radioayuda'],
  point: ['point', 'waypoint', 'Wegpunkt', 'punto'],
  vrp: ['point de report', 'reporting point', 'Meldepunkt', 'punto de notificación']
};
/** Les textes d'UN montage : ceux du bloc (TX, jamais modifié), dont `over` (host.texts) remplace des lignes entières — voir l'en-tête. */
function mountTexts(over) {
  const out = {
    ...TX
  };
  if (!over || typeof over !== 'object' || Array.isArray(over)) return out;
  for (const k of Object.keys(TX)) {
    const row = Object.hasOwn(over, k) ? over[k] : null;
    if (!Array.isArray(row) || row.length !== 4 || !row.every(x => typeof x === 'string')) continue;
    const clean = row.map(x => x.replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, 200));
    if (clean.every(Boolean)) out[k] = clean;
  }
  return out;
}
/** SOG-0480 : les genres de points proposés avec l'option `points`, et la forme de leur identifiant (deux à cinq signes). */
const POINT_KINDS = ['navaid', 'point', 'vrp'],
  POINT_CODE = /^[A-Z0-9]{2,5}$/,
  // la valeur d'une proposition de point dans la liste : l'identifiant et la position, pour distinguer les homonymes
  POINT_VALUE = /^([A-Z0-9]{2,5})@(-?\d{1,2}(?:\.\d+)?),(-?\d{1,3}(?:\.\d+)?)$/;
/** Nombre de propositions au plus (décision du concepteur : sept). */
const MAX_SUGGESTIONS = 7;
/** Rayon autour d'une ville où ses terrains sont proposés (NM ; SOG-0158). */
const CITY_NM = 40;
/** Un texte replié pour comparer des noms : minuscules, sans accents (« Suède » → « suede ») — foldLower du cadre (text.js). */
const fold = foldLower;
/** SOG-0853 : aerodb.suggest dit 'loading' quand des zones se lisent encore et n'émet aucun évènement : tant que la liste est ouverte sur ce champ, la
 *  demande est refaite toutes les secondes (au plus 60 fois), jamais en parallèle d'une frappe ; fermée, ou le texte changé, elle cesse. */
const RETRY_MS = 1000,
  RETRY_MAX = 60;
/** Ce que nameOf rend quand la base n'a pas pu être lue. */
const DOWN = Symbol('unavailable');
/** Ce que nameOf rend quand la base répond « indisponible » parce que le pays du code n'est pas construit sur ce poste (SOG-0983) : le code est gardé,
 *  le champ n'est pas marqué, aucune reprise (le pays qui arrive fait émettre « change » à la base). */
const UNBUILT = Symbol('unbuilt');
/** La raison que aerodb.lookup donne à { state: 'unavailable', why } quand le pays du code n'est pas construit (held.js, SOG-0983). */
export const WHY_UNBUILT = 'zone-not-built';
/** Ce qui sépare le nom du mot « fermé » : le point et le mot restent ensemble quand la ligne passe à la suivante (espace insécable). */
const CLOSED_SEP = ' ·\u00a0';
/** Longueur minimale du texte pour proposer. */
const MIN_CHARS = 2;
/** La forme d'un code de terrain (isCode, isIcao, isIcaoAlpha) : définie dans adnames.js (calcul pur, lu aussi sans écran), réexportée
 *  ici pour les lecteurs du champ (Carburant, Aéronefs, Missions). */
export {
  isCode,
  isIcao,
  isIcaoAlpha
};
/** La zone d'une position : le plus petit cadre qui la contient, sinon le plus proche ; null sans zones (sorti de
 *  modules/fuel/zone_gap.js avec ce bloc, qui le réexporte). */
export function zoneAt(zones, p) {
  if (!p || !Number.isFinite(+p.lat) || !Number.isFinite(+p.lon)) return null;
  let best = null;
  for (const z of zones || [])
    for (const [w, s, e, n] of z.frames || []) {
      const inside = +p.lon >= w && +p.lon <= e && +p.lat >= s && +p.lat <= n,
        d = inside ? (e - w) * (n - s) : 1e6 + Math.hypot(Math.max(w - p.lon, 0, p.lon - e), Math.max(s - p.lat, 0, p.lat - n));
      if (!best || d < best.d) best = {
        z,
        d
      };
    }
  return best?.z || null;
}

/** Crée le gestionnaire des noms et de la complétion des champs de terrain d'un écran (voir l'en-tête). */
export function createAdField(host) {
  const ctx = host.ctx,
    KEYS = (Array.isArray(host.keys) ? host.keys : []).map(String), // les champs qui portent un terrain, donnés par l'écran
    tt = (row, v) => ctx.t(row, v),
    TXT = mountTexts(host.texts), // les textes de CE montage : ceux du bloc, ou ceux que l'écran donne (host.texts)
    names = new Map(), // code → nom ('' si connu sans nom) ou null (ABSENT de la base) ; vidé à chaque changement de la base
    shut =
    new Map(), // code → [fr, en, de, es] du mot « fermé » de la base, pour les codes qu'elle dit fermés (nature 'ferme' de leur fiche) ; vidé avec names
    down = new Map(), // code → { at, wait } : base indisponible, jamais gardé comme « inconnu » ; redemandé passé `at`
    unbuilt =
    new Set(), // les codes dont le pays n'est pas construit sur ce poste (SOG-0983) : gardés, jamais redemandés avant un changement de la base
    asked = new Map(); // code → promesse en cours (une seule demande par code)
  let again = 0; // la reprise en attente d'un code dont la base était indisponible
  let retry = 0; // la reprise en attente d'une liste 'loading' (SOG-0853)
  /** Les quatre textes du mot « fermé », pris à la base (AeroDB.natureWord : une seule table, jamais recopiée ici) quand la nature de `rec` (une fiche
   *  ou une ligne de l'index léger) est 'ferme' ; null pour tout autre terrain, et avec une base qui n'a pas ces deux fonctions (ancienne, simulée). */
  const closedWord = rec => {
    const A = ctx.aerodb;
    return typeof A?.natureOf === 'function' && typeof A?.natureWord === 'function' && A.natureOf(rec) === 'ferme' ? A.natureWord(
      'ferme') : null;
  };
  /** Corps de l'écran, ou null s'il est démonté. */
  const body = () => host.gone() ? null : host.body(),
    // la liste sous les champs (suggest_list.js) : le choix écrit le code dans le champ
    list = createSuggestList({
      body,
      box: '[data-adsug]',
      attr: 'code',
      idPrefix: host.idPrefix || 'ad-sug',
      fields: () => KEYS.map(k => body()?.querySelector(`[data-k="${k}"]`)),
      owns: el => KEYS.includes(el?.dataset?.k),
      t: row => tt(row), // SOG-0853 : la ligne d'état « Lecture des terrains en cours… » / « liste incomplète » (suggest_list.js)
      write: (input, v) => {
        // SOG-0480 : un point rend son identifiant AVEC sa position ; un terrain, son code seul (comme avant)
        const m = POINT_VALUE.exec(String(v));
        input.value = m ? m[1] : v;
        if (m) Object.assign(input.dataset, {
          code: m[1],
          lat: m[2],
          lon: m[3]
        });
        else ['code', 'lat', 'lon'].forEach(k => delete input.dataset[k]);
        return true;
      }
    });

  /** La réponse d'aerodb sur un code, en trois états ; un aerodb sans lookup() (ancien, simulé) : coords(). Une erreur n'est jamais « absent ». */
  const ask = async code => {
    const A = ctx.aerodb;
    if (typeof A.lookup === 'function') return A.lookup(code);
    const place = await A.coords(code);
    return place ? {
      state: 'found',
      place
    } : {
      state: 'absent'
    };
  };
  /** Une seule minuterie, armée sur la plus proche des reprises à venir : un code à 60 s ne retarde pas la reprise d'un code à 5 s. */
  function arm() {
    clearTimeout(again);
    const later = [...down.values()].map(d => d.at).filter(at => at > Date.now());
    if (later.length) again = setTimeout(() => {
      if (host.gone()) return;
      paint(); // redemande les codes affichés dont l'heure est passée
      arm();
    }, Math.min(...later) - Date.now() + 50);
  }
  /** Nom d'un code déjà connu (chaîne, '' ou null : absent) ; DOWN : la base est indisponible ; undefined et demande lancée sinon (la ligne se redessine à la réponse). */
  function nameOf(code) {
    if (names.has(code)) return names.get(code);
    if (unbuilt.has(code)) return UNBUILT;
    const wait = down.get(code);
    if (wait && Date.now() < wait.at) return DOWN;
    if (!asked.has(code) && ctx.aerodb?.coords) {
      const p = Promise.resolve().then(() => ask(code)).catch(() => null).then(r => {
        if (r?.state !== 'found') return r?.state === 'absent' ? null : r?.state === 'unavailable' && r.why === WHY_UNBUILT ? UNBUILT :
          DOWN;
        const word = closedWord(r
          .place); // la fiche dit « fermé » : la ligne le dit aussi (règle K2894 : partout où le vol nomme le terrain)
        if (word) shut.set(code, word);
        return adLabel({
          ...r.place,
          icao: code
        });
      });
      asked.set(code, p);
      p.then(n => {
        asked.delete(code);
        if (host.gone()) return;
        if (n === UNBUILT) {
          unbuilt.add(code);
          down.delete(code);
        } else if (n === DOWN) {
          const ms = Math.min(60000, (down.get(code)?.wait || 2500) * 2);
          down.set(code, {
            at: Date.now() + ms,
            wait: ms
          });
        } else {
          names.set(code, n);
          if (n === null) shut.delete(code);
          down.delete(code);
        }
        arm();
        paint();
      });
    }
    return undefined;
  }

  /** Code saisi d'un champ : majuscules, sans blancs ; '' tant que ce n'est pas un code complet (CODE). */
  const codeOf = k => {
    // le texte du champ quand il est à l'écran (la saisie de recherche n'écrit la route qu'une fois le terrain choisi), sinon la route
    const el = body()?.querySelector(`input[data-k="${k}"]`),
      v = String(el ? el.value : host.value?.(k) || '').trim().toUpperCase();
    return isCode(v) ? v : '';
  };

  /** Dessine les lignes de nom : « LFPO — Paris-Orly » sous les champs (vide sous quatre caractères, « inconnu » sans réponse), le nom
   *  seul dans chaque [data-adtext][data-code]. Ne touche au DOM que si le texte change. */
  function paint() {
    const b = body();
    if (!b) return;
    for (const el of b.querySelectorAll('[data-adline]')) {
      const code = codeOf(el.dataset.adline),
        n = code ? nameOf(code) : '';
      // réponse attendue : la ligne garde ce qu'elle montrait pour ce même code (elle ne clignote pas), et se vide pour un autre
      if (n === undefined) {
        if (el.dataset.code !== code && el.textContent) el.textContent = '';
        continue;
      }
      el.dataset.code = code;
      // « LFXX — Nom · fermé » : le mot de la base suit le terrain fermé (départ, arrivée, dégagement) ; un terrain ordinaire n'en a pas
      const text = !code ? '' : n === UNBUILT ? tt(TXT.unbuilt) : n === DOWN ? tt(TXT.unavailable) : n === null ? tt(TXT.unknown) : [
        adLine({
          name: n
        }, code), shut.has(code) ? tt(shut.get(code)) : ''
      ].filter(Boolean).join(CLOSED_SEP);
      if (el.textContent !== text) el.textContent = text;
      if (el.title !== text) el.title = text;
      const state = !code ? 'empty' : n === DOWN || n === UNBUILT ? 'unavailable' : n === null ? 'unknown' : 'found';
      if (el.dataset.state !== state) el.dataset.state = state;
      // la raison d'un « indisponible » : le pays n'est pas construit (le code est gardé) ; absente dans les autres états
      if (n === UNBUILT) {
        if (el.dataset.why !== 'unbuilt') el.dataset.why = 'unbuilt';
      } else if (el.dataset.why !== undefined) delete el.dataset.why;
      const closed = typeof n === 'string' && shut.has(code) ? 'ferme' : '';
      if ((el.dataset.nature || '') !== closed) closed ? el.dataset.nature = closed : delete el.dataset
        .nature; // l'écran et les cas lisent l'état, jamais le mot
    }
    for (const el of b.querySelectorAll('[data-adtext]')) {
      const code = String(el.dataset.code || '').toUpperCase(),
        got = nameOf(code),
        closed = typeof got === 'string' && got && shut.has(
          code), // « Nom · fermé » : le même mot que sous le champ, sans exception (ergonome, K2894)
        n = typeof got === 'string' ? closed ? `${got}${CLOSED_SEP}${tt(shut.get(code))}` : got : '';
      if (el.textContent !== n) el.textContent = n;
      if ((el.dataset.nature || '') !== (closed ? 'ferme' : '')) closed ? el.dataset.nature = 'ferme' : delete el.dataset.nature;
    }
  }

  /** Les terrains d'une liste d'aerodb, les principaux d'abord : les aérodromes civils, puis les militaires (type MIL), puis les
   *  hélistations (HP) ; dans chaque groupe la plus longue piste en dur (hardLen ; une base sans cette donnée, NATS, garde son ordre),
   *  puis les plus proches de `c` s'il est donné. */
  const KIND_RANK = {
    MIL: 1,
    HP: 2
  };
  const bySize = (list, c = null) => {
    const d = x => c ? Math.hypot(+x.lat - c.lat, (+x.lon - c.lon) * Math.cos(c.lat * Math.PI / 180)) : 0,
      kr = x => KIND_RANK[String(x.type || '').toUpperCase()] || 0;
    return (Array.isArray(list) ? list : []).filter(x => x && x.public !== false && Number.isFinite(+x.lat))
      .sort((a, b) => kr(a) - kr(b) || (+b.hardLen || 0) - (+a.hardLen || 0) || d(a) - d(b));
  };
  /** Les terrains d'une zone parmi ceux de son cadre : ceux que les cadres de la zone portent (zoneAt), et parmi eux les préfixes OACI
   *  qui y sont nombreux (au moins 15 % du plus fréquent) — un cadre rectangulaire déborde sur ses voisins (la Norvège dans celui de la
   *  Suède). */
  const ofZone = (all, zones, id) => {
    const inZone = (Array.isArray(all) ? all : []).filter(x => zoneAt(zones, x)?.id === id),
      n = new Map(),
      pre = x => String(x.icao || x.id || '').slice(0, 2).toUpperCase();
    for (const x of inZone) n.set(pre(x), (n.get(pre(x)) || 0) + 1);
    const top = Math.max(0, ...n.values());
    return inZone.filter(x => (n.get(pre(x)) || 0) >= top * 0.15);
  };

  /** Propose les terrains qui répondent au texte tapé dans le champ `k` (au moins deux caractères), sept au plus (SOG-0158, refus de
   *  recette du 10 nov. : « SWE… fonctionne. STOC… ne fonctionne pas. USA non plus. »), dans cet ordre :
   *  1. ce qu'aerodb.suggest trouve sur toutes les zones publiées, sans les ouvrir (index léger) : le code ; puis le pays (ses noms, son
   *     endonyme, ses sigles : « suède », « sverige », « usa »), dont les terrains sont reclassés sur leurs fiches complètes (civils, puis
   *     militaires, puis hélistations ; la piste la plus longue — l'index léger n'a pas le type, et pas encore la longueur avant la
   *     reconstruction de la zone), le pays dans la ligne ; puis le début du nom ou d'un de ses mots (« stockholm » → « STOCKHOLM/BROMMA »),
   *     les quinze premiers reclassés de même ;
   *  2. les terrains à CITY_NM d'une ville que le texte nomme sans qu'elle soit dans leur nom (deux villes au plus, find), les principaux
   *     d'abord (civils, militaires, hélistations ; piste), la ville dans la ligne ;
   *  3. ce qui contient seulement le texte au milieu d'un nom (suggest rang 5, puis find dans les zones ouvertes). */
  async function suggest(k, text, again = 0) {
    clearTimeout(retry); // une demande plus récente remplace la reprise en attente
    const q = String(text || '').trim(),
      Q = q.toUpperCase(),
      seq = list.ticket();
    if (q.length < MIN_CHARS || !ctx.aerodb?.find) return list.close();
    const A = ctx.aerodb,
      lang = Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(ctx.lang?.() || 'fr')),
      [sg, found] = await Promise.all([Promise.resolve().then(() => A.suggest?.(q, {
        n: 30,
        lang
      })).catch(() => null), Promise.resolve().then(() => A.find(q, 40)).catch(() => [])]);
    if (!list.live(seq)) return; // une demande plus récente, ou l'écran n'est plus là
    const seen = new Set(),
      hits = [],
      full = () => hits.length >= MAX_SUGGESTIONS,
      push = (x, tail = '') => {
        const code = String(x.icao || x.code || x.id || '').trim().toUpperCase();
        if (full() || !isCode(code) || seen.has(code)) return;
        seen.add(code);
        const name = String(x.name || '').trim(),
          closed = closedWord(
            x), // une proposition qui porte `nature: 'ferme'` (AeroDB.suggest) ou dont la fiche la porte : « (fermé) » dans sa ligne
          note = [tail, closed ? tt(closed) : ''].filter(Boolean).join(' · ');
        hits.push({
          value: code,
          label: [name && name !== code ? name : '', note ? `(${note})` : ''].filter(Boolean).join(' ')
        });
      },
      strong = Array.isArray(sg) ? sg.filter(x => +x.rank <= 4) : [],
      weak = Array.isArray(sg) ? sg.filter(x => +x.rank >= 5) : [];
    // 1. le code
    for (const x of strong.filter(x => +x.rank <= 1)) push(x);
    if (!Array.isArray(sg))
      for (const p of (found || []).filter(p => p.kind === 'aerodrome' && String(p.code || '').toUpperCase().startsWith(Q))) push(p);
    // 1 bis. le pays que suggest a reconnu : ses terrains reclassés sur leurs fiches (la zone lue par son plus grand cadre)
    const cz = strong.find(x => +x.rank === 2)?.zone;
    if (cz && !full() && A.aerodromes && A.zones) {
      const zones = await Promise.resolve().then(() => A.zones()).catch(() => null),
        z = Array.isArray(zones) ? zones.find(x => x.id === cz) : null,
        frame = [...(z?.frames || [])].sort((a, b) => (b[2] - b[0]) * (b[3] - b[1]) - (a[2] - a[0]) * (a[3] - a[1]))[0],
        all = frame ? await Promise.resolve().then(() => A.aerodromes({
          bbox: frame
        })).catch(() => []) : [];
      if (!list.live(seq)) return;
      const country = strong.find(x => +x.rank === 2)?.country || z?.names?.[lang] || cz;
      for (const x of bySize(ofZone(all, zones, cz))) push(x, country);
      for (const x of strong.filter(x => +x.rank === 2)) push(x, x.country); // ce que les fiches n'auraient pas donné
    }
    // 1 ter. le début du nom ou d'un mot : les quinze premiers reclassés sur leurs fiches (lues par leur code)
    const named = strong.filter(x => +x.rank >= 3 && !seen.has(String(x.code || '').toUpperCase())).slice(0, 15);
    if (named.length && !full()) {
      const recs = A.aerodromes ? await Promise.all(named.map(x => Promise.resolve().then(() => A.aerodromes({
        icao: x.code
      })).then(r => ({
        ...x,
        ...((r || [])[0] || {}),
        code: x.code
      })).catch(() => x))) : named;
      if (!list.live(seq)) return;
      for (const x of bySize(recs)) push(x);
    }
    // 2. les terrains autour d'une ville que le texte nomme
    const cities = (found || []).filter(p => p.kind === 'city' && Number.isFinite(+p.lat) && Number.isFinite(+p.lon) && fold(p.name)
      .split(
        /[\s/\-'’().,]+/).some(w => w.startsWith(fold(q)))).slice(0, 2);
    for (const c of cities) {
      if (full() || !A.aerodromes) break;
      const near = await Promise.resolve().then(() => A.aerodromes({
        lat: +c.lat,
        lon: +c.lon,
        radiusNm: CITY_NM
      })).catch(() => []);
      if (!list.live(seq)) return;
      for (const x of bySize(near, c)) push(x, String(c.name || '').trim());
    }
    // 2 bis (SOG-0480, option points) : les points de la base dont l'identifiant ou le nom répond — chaque identifiant avec ses homonymes,
    // les plus proches de near() d'abord (aerodb.coordsAll), trois au plus par identifiant
    if (host.points === true && !full() && typeof A.coordsAll === 'function') {
      const ref = typeof host.near === 'function' ? host.near() : null,
        near = ref && Number.isFinite(+ref.lat) && Number.isFinite(+ref.lon) ? [+ref.lat, +ref.lon] : null,
        codes = [...new Set((found || []).filter(p => POINT_KINDS.includes(p.kind)).map(p => String(p.code || '').trim().toUpperCase())
          .filter(c => POINT_CODE.test(c)))].slice(0, MAX_SUGGESTIONS);
      for (const code of codes) {
        if (full()) break;
        const all = await Promise.resolve().then(() => A.coordsAll(code, near ? {
          near
        } : {})).catch(() => []);
        if (!list.live(seq)) return;
        const homs = (Array.isArray(all) ? all : []).filter(x => POINT_KINDS.includes(x?.kind) && Number.isFinite(+x.item?.lat) && Number
          .isFinite(+x.item?.lon)).slice(0, 3);
        for (const x of homs) {
          const lat = +x.item.lat,
            lon = +x.item.lon,
            value = `${code}@${lat.toFixed(5)},${lon.toFixed(5)}`;
          if (full() || seen.has(value)) continue;
          seen.add(value);
          // la distance ne sert qu'à départager des homonymes (le relais, 18/11) : un identifiant seul de son nom n'en a pas
          const nm = String(x.item?.name || '').trim(),
            far = homs.length > 1 && Number.isFinite(+x.distanceNm) ? `${Math.round(+x.distanceNm)} NM` : '';
          hits.push({
            value,
            text: code, // la ligne montre l'identifiant, jamais la clé interne « CODE@lat,lon » (retour de Création, 18/11)
            label: [nm && nm.toUpperCase() !== code ? nm : '', `(${[tt(TXT[x.kind]), far].filter(Boolean).join(' · ')})`].filter(Boolean)
              .join(' ')
          });
        }
      }
    }
    // 3. le texte au milieu d'un nom
    for (const x of weak) push(x);
    for (const p of (found || []).filter(p => p.kind === 'aerodrome')) push(p);
    // le code complet déjà tapé et seul de sa liste : rien à proposer, le champ est juste
    if (hits.length === 1 && hits[0].value === Q) return list.close();
    const field = body()?.querySelector(`[data-k="${k}"]`),
      state = Array.isArray(sg) ? sg.state : null; // SOG-0853 : 'ready' | 'loading' | 'incomplete' (aerodb ancien : rien, aucune ligne)
    list.show(field, hits, state);
    // 'loading' : aerodb n'émet aucun évènement quand ses zones sont lues ; seul moyen de le savoir, redemander — tant que CETTE liste est
    // ouverte sur CE champ avec CE texte (fermer la liste, taper, quitter le champ ou démonter l'écran la rend caduque : list.live)
    if (state === 'loading' && again < RETRY_MAX && field)
      retry = setTimeout(() => {
        if (!host.gone() && list.live(seq) && list.input() === field && field.value === text) suggest(k, field.value, again + 1);
      }, RETRY_MS);
  }

  /** Un des champs : À LA FRAPPE (`input`) seule la liste des propositions suit — elle filtre ce qui est déjà sur l'appareil ; la lecture du
   *  nom et la ligne de nom partent à la SORTIE du champ (`change`, ou le choix d'une proposition) : la règle de l'utilisateur du 24 déc.
   *  2026, « jamais rien pendant la frappe » (K3055). L'écran a déjà pris la valeur. */
  function onInput(e) {
    const k = e.target?.dataset?.k;
    if (!KEYS.includes(k)) return;
    if (e.type === 'input') {
      // un choix dans la liste est son geste de sortie (la liste écrit la valeur puis lève un `input`, sans `change`) : le nom part alors, comme à la sortie du champ ;
      // à la frappe, seule la liste des propositions suit
      if (list.picking()) paint();
      else suggest(k, e.target.value);
      return;
    }
    paint();
  }

  // la base change (zone chargée, fichier publié) : les noms gardés sont refaits
  const off = ctx.aerodb?.on?.('change', () => {
    names.clear();
    shut.clear();
    down.clear();
    unbuilt.clear();
    paint();
  });
  return {
    paint,
    onInput,
    /** Le clavier d'un champ de terrain : la liste ouverte d'abord (↓ ↑ déplacent, Entrée choisit la ligne surlignée, Échap ferme) ; sinon ENTRÉE quitte le champ comme le ferait un toucher ailleurs
     *  (la valeur est prise, la ligne de nom est écrite, la liste se ferme) — le geste de sortie sans la souris. Ce qu'il fait est EXACTEMENT ce que fait la sortie (blur : `change`, `focusout`) : rien
     *  de plus à la frappe, aucun minuteur. Vrai si la touche est prise. */
    onKey: e => {
      if (list.onKey(e)) return true;
      if (e.key !== 'Enter' || e.isComposing || e.shiftKey || e.ctrlKey || e.altKey || e.metaKey) return false;
      if (e.target?.tagName !== 'INPUT' || !KEYS.includes(e.target.dataset?.k)) return false;
      e.preventDefault();
      e.target.blur();
      return true;
    },
    /** La sortie d'un champ de terrain : la liste se ferme, et la ligne de nom est écrite (les écrans qui n'écoutent que `input` et `focusout`
     *  la reçoivent ainsi sans autre câblage). */
    onFocusOut: e => {
      list.onFocusOut(e);
      if (KEYS.includes(e.target?.dataset?.k)) paint();
    },
    onPointerDown: list.onPointerDown,
    onClick: list.onClick,
    texts: TXT,
    /** Vrai pendant qu'un choix de la liste est rendu au champ (son code est connu d'aerodb : écrit sans autre contrôle). */
    isPicking: list.picking,
    /** Le code est-il un terrain qu'aerodb connaît ? Promesse de vrai ou faux (le nom demandé une fois, gardé comme pour la ligne). */
    known: code => {
      const n = nameOf(code);
      if (n !== undefined) return Promise.resolve(n !== null); // indisponible : le code tapé est gardé, jamais refusé comme inconnu
      return (asked.get(code) || Promise.resolve(null)).then(x => x !== null && x !== undefined);
    },
    /** Le texte (déjà en majuscules) est-il un code de terrain complet ? Quatre signes, ou le code de liste d'une hélistation (CODE) :
     *  l'écran s'en sert au lieu de son propre motif, pour que le champ et la route acceptent les mêmes codes. */
    isCode,
    /** Nombre de terrains proposés pour le champ k au dernier texte tapé (0 si la liste est fermée ou pour un autre champ). */
    hitsFor: k => list.input()?.dataset?.k === k ? list.hits().length : 0,
    /** SOG-0480 : la position choisie d'un point pour la clé k — { code, lat, lon } tant que le champ porte l'identifiant choisi ; null
     *  sinon (rien de choisi, un terrain, ou le texte changé depuis le choix). */
    positionOf: k => {
      const el = body()?.querySelector(`[data-k="${k}"]`),
        code = String(el?.value || '').trim().toUpperCase(),
        lat = +el?.dataset?.lat,
        lon = +el?.dataset?.lon;
      return el && el.dataset.code === code && Number.isFinite(lat) && Number.isFinite(lon) ? {
        code,
        lat,
        lon
      } : null;
    },
    /** Le nom gardé d'un code : chaîne ('' sans nom), null (inconnu d'aerodb), undefined (pas encore demandé ou en cours). */
    nameKnown: code => names.get(code),
    /** Vrai tant que la base n'a pas pu dire ce code (jamais « inconnu » pour l'écran). */
    unavailable: code => down.has(code) || unbuilt.has(code),
    /** SOG-0983 : vrai quand la base a dit que le pays de ce code n'est pas construit sur ce poste (le code est gardé, la ligne le dit). */
    unbuiltCountry: code => unbuilt.has(code),
    /** Arrête l'abonnement à la base. */
    stop: () => {
      clearTimeout(retry);
      clearTimeout(again);
      if (typeof off === 'function') off();
    }
  };
}
