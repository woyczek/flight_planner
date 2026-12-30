// V3 fuel — « Pas de route trouvée » et « Route à vérifier » (l'ergonome, 23 déc. 2026, lot (d) de l'alpha 7 ; sa capture : Carburant › Route,
// « LFPO LFBD », A319 FL260, la phrase anglaise du lanceur sous « Calculer A → B », puis « Pas de route calculée : … ligne droite »).
// UNE place pour le calcul qui ne rend rien : la ligne de l'étape Route (TX.straight, stepNotes) change de mot — « calculée » veut dire pas
// encore essayé, « trouvée » essayé sans résultat — et dit la cause ; le bloc « Pas de route calculée » + « Aucun itinéraire proposé. » et
// la phrase sous « Calculer » s'en vont (ils diraient la même chose deux fois). La sortie (le champ Route se saisit à la main) n'est pas écrite.
// Les causes sont une liste FERMÉE venue du CODE de la réponse (tools/regen/route.py, contrat de BUGS du 23 déc. 2026, K2491 : `code` à la racine
// d'un échec, jamais `message`, constante anglaise de repli, ni `reason`). TROIS classes (l'ergonome, 23 déc. 2026, sur la lecture de Frame) :
// 1. une CAUSE DE ROUTE (CAUSES) : `no-airways` (la base n'a aucun segment de voie) ; `no_base` (aucune base sur ce poste : les mots du bloc de la
//    base absente, frame/aerodb/base_absent.js) ; `no_route_at_level` du moteur, quel que soit `level_free`, ou une réponse sans itinéraire, vaut
//    « aucun itinéraire par les voies de la base » ; `below-airways` (Optimisation, 30 déc. 2026, branche v3o3-below-airways : le niveau
//    demandé est sous le plancher des voies et un niveau plus haut relie les deux terrains) : le code de `issues[0]` d'une réponse sans
//    itinéraire, sous la forme de l'écran (pas de `code` à la racine), son plancher `values.floor_fl` (le plus bas niveau essayé par le moteur
//    qui franchit les planchers des voies de CE vol, lu dans la base ; un entier lu borné, floorOf) ; sans plancher lisible, « niveau sous
//    les voies » sans nombre (l'ergonome, 30 déc. 2026) ;
// 2. une FAUTE DU LANCEUR (isFault : un code de FAULT_CODES, frame/lib/fault_text.js) : faultWords, ses mots (route_refused.js) ;
// 3. tout autre code n'est PAS une faute (le lanceur a répondu) : « cause non reconnue », jamais le code recopié, jamais « erreur du lanceur ».
// Un code qu'un échec de tools/regen/route.py peut rendre (FAULTS) est dans l'une des deux listes : le cas garde le vérifie.
// La marque d'Optimisation (00211b6156), sous la forme de l'écran (view.py) : `verifySegments` (un entier ≥ 0 sur CHAQUE entrée de `alternatives` : le nombre de ses tronçons venus de voies lues dans les pages
// HTML du SIA, pas encore recoupées) ; la ligne « Route à vérifier » se dit où se dit déjà le RAD (au-dessus des itinéraires, sous la route
// prise), aucun autre marquage dans l'alpha 7.
// Ce fichier ne lit ni n'écrit rien.
//
// API :
//   TX : les phrases, quatre langues (les mots français de l'ergonome font foi).
//   CAUSES : les causes de l'écran. causeOf(res) → la cause d'une réponse du lanceur lue par son seul `code` (voir plus haut), null sinon ;
//   floorOf(res) → le plancher des voies d'une réponse `below-airways` (FL, entier 1 à 660), null sinon ; nearOf(res) → le terrain près
//   duquel les voies commencent plus haut (`values.ad`, Optimisation b85a776bc1 : 3 à 8 capitales et chiffres), '' sinon.
//   verifyOf(a) → vrai d'une route du moteur dont `verifySegments` est un entier > 0 (une entrée non fiable, bornée).
//   noneOf(cause, fl, r, floor) → l'état gardé d'un calcul qui ne rend rien : { cause, fl, floor, dep, arr } (le départ et l'arrivée de CE calcul).
//   causeText(cause, floor, tt, near) → les mots d'une cause (le plancher, et le terrain proche, posés dans celle qui en a).
//   noneLine(st, r, tt) → la ligne « Pas de route trouvée : … », '' quand l'état n'est pas celui du vol (départ ou arrivée changés).
//   distOk(r), stepNotes(r, nm, judged, st, tt, line) → la ligne orange du plan de vol d'un direct (sortie de module.js, I65).
//   verifyText(tt) → la ligne « Route à vérifier : … » ; verifyHtml(list, tt) → son paragraphe au-dessus des itinéraires, '' sans route marquée.

import {
  isFault
} from '../../frame/lib/fault_text.js'; // une faute du lanceur : un code de sa liste fermée (classe 2)

export const TX = {
  none: ['Pas de route trouvée\u202f: {cause}. Le vol est compté en ligne droite de {dep} à {arr}.',
    'No route found: {cause}. The flight is counted on the straight line from {dep} to {arr}.',
    'Keine Route gefunden: {cause}. Der Flug wird auf der Geraden von {dep} nach {arr} gerechnet.',
    'Ninguna ruta encontrada: {cause}. El vuelo se cuenta en línea recta de {dep} a {arr}.'
  ],
  cause: {
    'no-airways': ['la base de ce poste ne contient pas de voies aériennes', 'the base of this computer holds no airways',
      'die Basis dieses Rechners enthält keine Luftstraßen', 'la base de este equipo no contiene aerovías'
    ],
    'no-route': ['aucun itinéraire par les voies de la base', 'no itinerary along the airways of the base',
      'keine Strecke über die Luftstraßen der Basis', 'ningún itinerario por las aerovías de la base'
    ],
    // Optimisation, 30 déc. 2026 (les mots validés par l'ergonome) : le niveau du vol sous le plancher des voies ; sans plancher lu, BELOW
    'below-airways': ['niveau sous les voies, leur plancher est au FL{floor}', 'level below the airways, their floor is at FL{floor}',
      'Höhe unter den Luftstraßen, deren Untergrenze bei FL{floor} liegt',
      'nivel por debajo de las aerovías, su suelo está en FL{floor}'
    ],
    // les mots du bloc de la base absente (base_absent.js TEXT.here), sans leur point
    'no-base': ['base aéronautique pas encore construite sur ce poste', 'aeronautical base not built yet on this computer',
      'Luftfahrtbasis auf diesem Rechner noch nicht aufgebaut', 'base aeronáutica aún no construida en este equipo'
    ],
    // un code du lanceur qui n'est ni une cause connue ni une faute : jamais recopié
    unknown: ['cause non reconnue', 'unrecognised cause', 'nicht erkannte Ursache', 'causa no reconocida']
  },
  // la ligne de l'étape avant tout calcul (sortie de module.js, I65), et la note d'un direct
  straight: ['Pas de route calculée\u202f: le vol est compté en ligne droite de {dep} à {arr}.',
    'No route computed: the flight is counted on the straight line from {dep} to {arr}.',
    'Keine Route berechnet: der Flug wird auf der Geraden von {dep} nach {arr} gerechnet.',
    'Ninguna ruta calculada: el vuelo se cuenta en línea recta de {dep} a {arr}.'
  ],
  directLong: ['Un direct de {d} NM ; les directs sont limités par Eurocontrol selon la région.',
    'A direct of {d} NM; directs are limited by Eurocontrol according to the region.',
    'Ein Direktflug von {d} NM; Direktflüge sind von Eurocontrol je nach Region begrenzt.',
    'Un directo de {d} NM; Eurocontrol limita los directos según la región.'
  ],
  verify: ['Route à vérifier\u202f: voies lues dans les pages du SIA, pas encore recoupées.',
    'Route to be checked: airways read in the SIA pages, not yet cross-checked.',
    'Route zu prüfen: Luftstraßen aus den SIA-Seiten gelesen, noch nicht abgeglichen.',
    'Ruta por verificar: aerovías leídas en las páginas del SIA, aún no cotejadas.'
  ]
};

export const CAUSES = Object.freeze(Object.keys(TX.cause));

/** La cause d'une réponse du lanceur, par son seul code (voir l'en-tête) : une cause de route, 'unknown' pour un code hors des deux listes,
 *  null sans code ou pour une faute du lanceur (isFault). */
export function causeOf(res) {
  const c = res?.code;
  if (!c && res?.issues?.[0]?.code === 'below-airways') return 'below-airways';
  if (c === 'no-airways') return 'no-airways';
  if (c === 'no_route_at_level') return 'no-route';
  if (c === 'no_base') return 'no-base';
  return typeof c === 'string' && c && !isFault(res) ? 'unknown' : null;
}

/** Le plancher des voies d'une réponse `below-airways` (voir l'en-tête) : un entier de 1 à 660 ; toute autre valeur se tait. */
export function floorOf(res) {
  const i = res?.issues?.[0],
    v = i?.code === 'below-airways' ? i?.values?.floor_fl : null;
  return Number.isInteger(v) && v >= 1 && v <= 660 ? v : null;
}

/** Le terrain près duquel les voies commencent plus haut (voir l'en-tête) : 3 à 8 capitales et chiffres ; '' sinon (le graphe a conclu). */
export function nearOf(res) {
  const i = res?.issues?.[0],
    v = i?.code === 'below-airways' ? i?.values?.ad : null;
  return typeof v === 'string' && /^[A-Z0-9]{3,8}$/.test(v) ? v : '';
}

/** « Sous les voies » près d'un terrain : aucun point du réseau au niveau demandé près de lui, ses voies proches commencent plus haut
 *  (Optimisation b85a776bc1 ; les mots de l'ergonome, 30 déc. 2026 : deux phrases, la seconde nomme le terrain). */
const NEAR = ['niveau sous les voies. Les voies proches de {ad} commencent au FL{floor}',
  'level below the airways. The airways near {ad} start at FL{floor}',
  'Höhe unter den Luftstraßen. Die Luftstraßen nahe {ad} beginnen bei FL{floor}',
  'nivel por debajo de las aerovías. Las aerovías cercanas a {ad} empiezan en FL{floor}'
];
/** « Sous les voies » sans plancher lisible : la phrase s'arrête là, sans nombre (l'ergonome, 30 déc. 2026). */
const BELOW = ['niveau sous les voies', 'level below the airways', 'Höhe unter den Luftstraßen', 'nivel por debajo de las aerovías'];
/** Les mots d'une cause ; le plancher (FL sur trois chiffres) dans celle qui en a un. */
export const causeText = (cause, floor, tt, near = '') => cause === 'below-airways' && !Number.isInteger(floor) ? tt(BELOW) : tt(cause ===
  'below-airways' && near ? NEAR : TX.cause[cause], {
    floor: String(floor ?? '').padStart(3, '0'),
    ad: near
  });

/** Une route du moteur marquée par Optimisation (voir l'en-tête) : un entier, borné ; toute autre valeur se tait. */
export const verifyOf = a => Number.isInteger(a?.verifySegments) && a.verifySegments > 0 && a.verifySegments <= 9999;

const up = v => String(v || '').trim().toUpperCase();

/** L'état d'un calcul qui ne rend rien (voir l'en-tête). */
export const noneOf = (cause, fl, r, floor = null, near = '') => {
  const floored = cause === 'below-airways' && Number.isInteger(floor) && floor >= 1 && floor <= 660;
  return {
    cause: CAUSES.includes(cause) ? cause : 'no-route',
    fl: Number.isInteger(fl) && fl >= 1 && fl <= 660 ? fl : null,
    floor: floored ? floor : null,
    near: floored && typeof near === 'string' && /^[A-Z0-9]{3,8}$/.test(near) ? near : '',
    dep: up(r?.dep),
    arr: up(r?.arr)
  };
};

/** La ligne de l'étape Route après un calcul qui ne rend rien (voir l'en-tête). */
export function noneLine(st, r, tt) {
  const dep = up(r?.dep),
    arr = up(r?.arr);
  if (!st || !dep || !arr || st.dep !== dep || st.arr !== arr) return '';
  return tt(TX.none, {
    cause: causeText(st.cause, st.floor, tt, st.near),
    dep,
    arr
  });
}

/** La distance se résout : deux points lus, ou saisie à la main. */
export const distOk = r => ((r?.points || []).length >= 2 || !!r?.manual) && r.distanceNm > 0;

/** Les notes d'une route qui n'est qu'un direct (la ligne orange du plan de vol) : la ligne de l'étape — « compté en ligne droite » seulement
 *  quand la distance se résout (l'ergonome, 23 déc. 2026), « trouvée » et sa cause après un calcul qui n'a rien rendu (st), « calculée »
 *  sinon — puis les écarts jugés du contrôle (judged), ou à défaut la longueur du direct (nm). `line` faux : sans la ligne de l'étape (la copie sans base,
 *  où la ligne de la base est seule sous la route : l'ergonome, 23 déc. 2026, K2469). */
export function stepNotes(r, nm, judged, st, tt, line = true) {
  const one = line && distOk(r) ? noneLine(st, r, tt) || tt(TX.straight, {
    dep: up(r.dep),
    arr: up(r.arr)
  }) : '';
  return [one, ...(judged.length ? judged : [Number.isFinite(nm) && nm > 0 ? tt(TX.directLong, {
    d: Math.round(nm)
  }) : ''])].filter(Boolean);
}

/** La ligne « Route à vérifier » (voir l'en-tête). */
export const verifyText = tt => tt(TX.verify);
/** Son paragraphe au-dessus des itinéraires, à côté de celui du RAD (voir l'en-tête). */
export const verifyHtml = (list, tt, esc) => (Array.isArray(list) ? list : []).some(a => a?.verify === true) ?
  `<p class="f-warn" data-rverifyalts>${esc(verifyText(tt))}</p>` : '';
