/* L'ÉTAT d'une carte gardée sur ce poste, sa CAUSE et son GESTE : UNE fonction, quatre langues (l'ergonome, 19 déc. 2026 : une carte ouverte est lue et calée tout de suite ; ce qui reste
   se dit une seule fois, par le même code, sur les trois écrans qui la montrent : Maintenance › Cartes, la ligne « Cartes du poste » de Données, la fiche du terrain de la Carte).
   Code pur : ni DOM, ni réseau, ni stockage. Le lanceur ne donne JAMAIS un texte, seulement un CODE d'une liste fermée (AeroDB.chartsLocal().unread : reading | no-library | failed | unread ;
   la file : les causes d'une carte lue sans calage) ; toutes les phrases sont écrites ICI, et un code qui n'est pas de la liste donne null ou « raison inconnue », jamais un texte recopié.
   Rangs : [fr, en, de, es], comme les textes du cadre (t(row)) ; `{s}` (le terrain et la sorte, que l'appelant écrit avec ses mots de sorte) et `{data}` sont laissés à l'appelant.
   « no-library » ne recopie pas la phrase : c'est celle de pdf_cause.js (pdfCause), dont le nom de bibliothèque n'est jamais dit.

   API :
     keptState(entry, o) → null | { state, line, cause, gesture }, pour UNE carte :
       entry { why: 'reading' | 'no-library' | 'failed' | 'unread', icao, kind, reason? } (une ligne de `unread`) ou entry { uncal: code } (une carte lue, sans calage) ;
       o { pdf: 'absent' | 'old' | 'new' | null } (pdfReady().cause : la cause de la bibliothèque, hors liste elle n'est pas dite) ;
       line : le rang de la ligne ({s} à remplir), cause : le rang d'une seconde ligne (la cause de la bibliothèque, ou celle d'une carte non calée) ou null,
       gesture : { code: 'read' | 'retry' | 'calibrate', label: rang } ou null (un état qui se lève seul, ou dont le geste est celui de la phrase de la bibliothèque) ;
       entry { uncal: code, at: { icao, sha, page, drawing } } avec o { level, launcher: 'up' | 'down' | 'lan' | 'none' } (l'ergonome, 22 déc. 2026 : « Caler à la main » suit la cause no-auto et ouvre le calage de CETTE carte) :
         gesture porte alors aussi `href` (l'adresse de la carte dans Maintenance › Cartes, la forme de modules/maps/charts_link.js chartsHref : le terrain, le sha de 64 hexadécimaux, la page > 1, drawing 'plan', puis « &hand=1 » (Cartes, 22 déc. 2026 : ouvre CETTE carte en « Caler à la main », une fois ;
         sans sha valide rien ne s'ouvre : l'adresse reste celle de chartsHref) ; une valeur mal formée n'est pas écrite) et `off` (null, ou le rang de la raison : « Au niveau Courant (Réglages) » sous le niveau 2, « Sur le poste du lanceur » sans lanceur ou appairé ; éteint : href null) ;
         sans `at` ou sans `level` ni `launcher`, le geste garde sa forme { code, label } ;
       entrée mal formée : null, jamais une exception.
     calibrateGesture(at, o) → le geste seul (même forme), pour une carte non calée dont la cause n'a pas de code d'UNCAL ; `at` et `o` comme ci-dessus.
     keptList(local, o) → { items: [{ icao, kind, cycle, why, state }], cut, reading } : les lignes de `unread` d'une réponse de chartsLocal() ; liste absente ou d'une autre forme : vide.
     keptReadGesture(n, lang) → le rang du geste UNIQUE de la liste (« Lire cette carte » pour une, « Lire ces cartes » pour plusieurs, par le pluriel du cadre).
     keptCount(local) → le nombre de cartes gardées non lues (lignes + celles que la réponse a coupées) : le MÊME nombre sur chaque écran.
     uncalCause(code, lang) / uncalWhy(code, lang) → la cause d'une carte lue sans calage, en proposition (« la grille n'a pas assez… ») ou en fragment (« graduations insuffisantes »), null hors liste ;
       `lang` : 'fr' | 'en' | 'de' | 'es' pour un texte, absent pour le rang. UNCAL : les deux tables, pour les textes de Planches (planches_texts.js). */
import {
  plural
} from './plural.js';
import {
  NO_RETRY,
  pdfCause,
  reasonLong,
  reasonWords
} from './pdf_cause.js';

/** Les quatre causes d'une carte gardée non lue (AeroDB, chart_unread.js). */
export const CODES = ['reading', 'no-library', 'failed', 'unread'];
const LANGS = ['fr', 'en', 'de', 'es'];
const N = '\u202f'; // l'espace fine insécable avant « : » (le français)

/** Les causes d'une carte LUE sans calage, en fragment (la ligne d'une carte, le cadre de la Carte). */
const UNCAL_SHORT = {
  // la même cause que la phrase longue (causes) : la ligne de la file suit le bloc de la fiche
  // les causes du calage par points nommés (AeroDB, 16 déc. 2026)
  'points-disagree': ['points discordants', 'points disagree', 'Punkte widersprechen sich', 'puntos discordantes'],
  'not-to-scale': ['hors échelle', 'not to scale', 'nicht maßstäblich', 'fuera de escala'],
  // après l'exclusion des points au-delà d'une rupture d'échelle (AeroDB, 18 déc. 2026) : il en reste trop peu
  'scale-break': ['trop peu de points', 'too few points', 'zu wenige Punkte', 'muy pocos puntos'],
  'zone-not-read': ['pays non couvert', 'country not covered', 'Land nicht abgedeckt', 'país no cubierto'],
  'base-unreadable': ['base des points illisible', 'named-point base unreadable', 'Punktebasis unlesbar', 'base de puntos ilegible'],
  'no-auto': ['pas de calage automatique', 'no automatic georeferencing', 'keine automatische Georeferenzierung',
    'sin georreferenciación automática'
  ],
  'no-reference': ['pas de point de référence', 'no reference point', 'kein Referenzpunkt', 'sin punto de referencia'],
  // AeroDB (16 déc. 2026) : la position du terrain manque à la base, le signe d'une longitude écrite sans E ni W ne peut donc pas être lu
  'no-position': ['position du terrain inconnue de la base', 'airfield position unknown to the base',
    'Flugplatzposition der Datenbasis unbekannt',
    'posición del aeródromo desconocida en la base'
  ],
  'few-graduations': ['graduations insuffisantes', 'not enough graduations', 'zu wenige Gradmarken', 'graduaciones insuficientes'],
  'skewed-graduations': ['graduations non alignées', 'graduations not aligned', 'Gradmarken nicht ausgerichtet',
    'graduaciones no alineadas'
  ],
  // « contradicted » (AeroDB) : les graduations de la grille se contredisent ; mots à valider
  contradicted: ['graduations contradictoires', 'contradictory graduations', 'widersprüchliche Gradmarken',
    'graduaciones contradictorias'
  ],
  'no-frame': ['cadre non trouvé', 'frame not found', 'Rahmen nicht gefunden', 'marco no encontrado'],
  // le plan du terrain (AeroDB, 18 déc. 2026) : pas de piste dessinée, ou pas de seuil publié à apparier ; mots à valider par l'ergonome
  'no-thresholds': ['extrémités de piste introuvables', 'runway ends not found', 'Pistenenden nicht gefunden',
    'extremos de pista no encontrados'
  ],
  // la feuille d'une hélistation ou d'un encart n'a pas de piste (SOG-1000, l'ergonome, 31 déc. 2026 : ses mots) ; la clé est choisie par `isInsetSheet`
  'no-thresholds-inset': ['pas de piste pour la caler', 'no runway to calibrate it on', 'keine Piste zum Kalibrieren',
    'sin pista para calibrarla'
  ],
  'contradicted-plan': ['calage non confirmé', 'calibration not confirmed', 'Kalibrierung nicht bestätigt',
    'calibración no confirmada'
  ],
  // une page non calée sans aucune cause : la lecture des cartes ne l'a pas lue sur ce poste (état normal, gris)
  unread: ['pas lue', 'not read', 'nicht gelesen', 'no leída'],
  unreadable: ['page illisible', 'unreadable page', 'Seite nicht lesbar', 'página ilegible'],
  // la base de ce poste n'a AUCUN point nommé du terrain (voir la proposition de UNCAL_LONG)
  'no-points': ['aucun point nommé de ce terrain dans la base', 'no named point of this aerodrome in the base',
    'kein benannter Punkt dieses Platzes in der Basis',
    'ningún punto nombrado de este aeródromo en la base'
  ],
  // la base aéronautique de ce poste n'est pas construite : la seule cause vraie, à la place de « position inconnue » et de « aucun point nommé » (AeroDB, 21 déc. 2026 ; ajoutée à la FIN, les rangs sont gelés)
  'no-base': ['base pas encore construite sur ce poste', 'base not built yet on this computer',
    'Basis auf diesem Rechner noch nicht aufgebaut',
    'base aún no construida en este equipo'
  ]
};
/** Les mêmes causes en proposition (le bloc de la fiche de Maintenance : « Non calée : {cause}. »). `{data}` : le lien vers Données, à la charge de l'appelant. */
const UNCAL_LONG = {
  // calage par points nommés : les mots de l'ergonome (16 déc. 2026)
  'points-disagree': ['les points nommés de la planche ne s’accordent pas avec la base. La planche n’est peut-être pas à l’échelle',
    'the named points of the chart do not agree with the base. The chart may not be to scale',
    'die benannten Punkte des Blatts stimmen nicht mit der Datenbasis überein. Das Blatt ist vielleicht nicht maßstäblich',
    'los puntos nombrados de la carta no concuerdan con la base. Puede que la carta no esté a escala'
  ],
  'not-to-scale': ['la planche se dit hors échelle', 'the chart says it is not to scale',
    'das Blatt bezeichnet sich als nicht maßstäblich', 'la carta dice que está fuera de escala'
  ],
  // les points au-delà d'une rupture d'échelle sont écartés (leurs noms sont dits sur la ligne) et ceux qui restent, d'accord entre eux, sont trop peu : la phrase de
  // « points-disagree » serait fausse (l'ergonome, 18 déc. 2026)
  'scale-break': ['trop peu de points nommés restent, une fois écartés ceux qui sont au-delà d’une rupture d’échelle',
    'too few named points remain once those beyond a scale break are left out',
    'zu wenige benannte Punkte bleiben, wenn die Punkte hinter einer Maßstabsunterbrechung ausgelassen sind',
    'quedan muy pocos puntos nombrados una vez descartados los que están más allá de una ruptura de escala'
  ],
  'zone-not-read': ['pas de calage par les points nommés pour ce pays', 'no calibration by named points for this country',
    'keine Kalibrierung über benannte Punkte für dieses Land', 'no hay calibración por puntos nombrados para este país'
  ],
  'base-unreadable': ['la base des points nommés est illisible. Mettez la base à jour dans {data} ; si ce message reste, signalez-le',
    'the named-point base is unreadable. Update the base in {data}; if this message stays, report it',
    'die Basis der benannten Punkte ist unlesbar. Aktualisieren Sie die Basis in {data}; bleibt diese Meldung, melden Sie sie',
    'la base de los puntos nombrados es ilegible. Actualice la base en {data}; si este mensaje sigue, comuníquelo'
  ],
  // les mots de la Carte (Features : TX.flNoAutoWhy, modules/maps/texts.js), recopiés : la même vérité sur les deux écrans (cas L1418)
  'no-auto': ['pas de calage automatique pour ce genre de carte', 'no automatic georeferencing for this kind of chart',
    'keine automatische Georeferenzierung für diese Kartenart', 'sin georreferenciación automática para este tipo de carta'
  ],
  'no-reference': ['aucun point de référence publié n’a été retrouvé sur la page', 'no published reference point was found on the page',
    'auf der Seite wurde kein veröffentlichter Referenzpunkt gefunden',
    'no se ha encontrado en la página ningún punto de referencia publicado'
  ],
  'no-position': ['la position du terrain est inconnue de la base : le signe d’une longitude écrite sans E ni W ne peut pas être lu',
    'the position of the airfield is unknown to the base: the sign of a longitude written without E or W cannot be read',
    'die Position des Flugplatzes ist der Datenbasis unbekannt: Das Vorzeichen einer Länge ohne E oder W kann nicht gelesen werden',
    'la posición del aeródromo es desconocida en la base: no se puede leer el signo de una longitud escrita sin E ni W'
  ],
  'few-graduations': ['la grille n’a pas assez de graduations lisibles', 'the grid does not have enough readable graduations',
    'das Gitter hat nicht genug lesbare Gradmarken', 'la cuadrícula no tiene suficientes graduaciones legibles'
  ],
  'skewed-graduations': ['les graduations de la grille ne sont pas alignées', 'the grid graduations are not aligned',
    'die Gradmarken des Gitters sind nicht ausgerichtet', 'las graduaciones de la cuadrícula no están alineadas'
  ],
  contradicted: ['les graduations de la grille se contredisent', 'the graduations of the grid contradict each other',
    'die Gradmarken des Gitters widersprechen sich', 'las graduaciones de la cuadrícula se contradicen'
  ],
  'no-frame': ['le cadre de la carte n’a pas été trouvé', 'the chart frame was not found', 'der Kartenrahmen wurde nicht gefunden',
    'no se ha encontrado el marco de la carta'
  ],
  // le plan du terrain (l'ergonome, 18 déc. 2026 : ses mots)
  'no-thresholds': ['les deux extrémités de piste n’ont pas été trouvées, sur le plan ou dans la base',
    'the two runway ends were not found, on the plan or in the base',
    'die beiden Pistenenden wurden im Plan oder in der Datenbasis nicht gefunden',
    'no se han encontrado los dos extremos de pista, ni en el plano ni en la base'
  ],
  // la feuille d'une hélistation ou d'un encart (SOG-1000, l'ergonome, 31 déc. 2026 : ses mots)
  'no-thresholds-inset': ['cette carte n’a pas de piste sur laquelle la caler d’office',
    'this chart has no runway to calibrate it on automatically',
    'diese Karte hat keine Piste, an der sie automatisch kalibriert werden könnte',
    'esta carta no tiene pista con la que calibrarla automáticamente'
  ],
  // le plan du terrain : le calage sur les extrémités de piste n'est pas confirmé par la barre d'échelle ou la seconde piste (l'ergonome, 18 déc. 2026 : sa phrase en français)
  'contradicted-plan': ['le calage sur les extrémités de piste ne concorde pas avec la barre d’échelle ou la seconde piste du plan',
    'the calibration on the runway ends does not agree with the scale bar or the second runway of the plan',
    'die Kalibrierung an den Pistenenden stimmt mit der Maßstabsleiste oder der zweiten Piste des Plans nicht überein',
    'la calibración con los extremos de pista no concuerda con la barra de escala o la segunda pista del plano'
  ],
  unread: ['cette page n’a pas été lue sur ce poste', 'this page has not been read on this computer',
    'diese Seite wurde auf diesem Rechner nicht gelesen', 'esta página no se ha leído en este equipo'
  ],
  unreadable: ['la page n’a pas pu être lue', 'the page could not be read', 'die Seite konnte nicht gelesen werden',
    'no se ha podido leer la página'
  ],
  // la base de ce poste n'a AUCUN point nommé du terrain : sa propre cause, avec sa sortie (importer la zone du pays), jamais « trop peu de points » (l'ergonome, 19 déc. 2026)
  'no-points': ['la base de ce poste n’a aucun point nommé de ce terrain. Importez la zone du pays dans {data}',
    'the base of this computer holds no named point of this aerodrome. Import the country zone in {data}',
    'die Basis dieses Rechners enthält keinen benannten Punkt dieses Platzes. Importieren Sie die Zone des Landes in {data}',
    'la base de este equipo no contiene ningún punto nombrado de este aeródromo. Importe la zona del país en {data}'
  ],
  // la base aéronautique de ce poste n'est pas construite : sa propre cause, avec son issue (le bloc de la base), jamais une cause de lecture (AeroDB, 21 déc. 2026 ; ajoutée à la FIN)
  // la phrase est dite dans « Non calée : {cause}. » : un seul deux-points (le Relais, 21 déc. 2026) ; le point final est celui du gabarit
  'no-base': ['la base aéronautique de ce poste n’est pas encore construite. Construisez-la, puis relancez la lecture',
    'the aeronautical base of this computer is not built yet. Build it, then run the reading again',
    'die Luftfahrtbasis dieses Rechners ist noch nicht aufgebaut. Bauen Sie sie auf und starten Sie das Lesen erneut',
    'la base aeronáutica de este equipo aún no está construida. Constrúyala y vuelva a lanzar la lectura'
  ]
};
/** Gèle une table de rangs et chacun de ses rangs : aucun écran ne peut modifier un texte que les autres lisent. */
const deepFreeze = table => {
  for (const row of Object.values(table)) Object.freeze(row);
  return Object.freeze(table);
};
export const UNCAL = Object.freeze({
  short: deepFreeze(UNCAL_SHORT),
  long: deepFreeze(UNCAL_LONG)
});
/** Le mot de la seconde feuille d'une page VAC, son plan du terrain (SOG-0947, l'ergonome, 18 déc. 2026 ; SPEC § 5 octies) : UNE source, lue par Cartes
 *  (planches_texts.js planWord) et par la Carte (la ligne du plan d'une page, l'ergonome, 19 déc. 2026). Un rang gelé, comme ceux des tables. */
export const PLAN_WORD = Object.freeze(['plan du terrain', 'aerodrome plan', 'Flugplatzplan', 'plano del aeródromo']);
/** Le mot de la seconde feuille d'une hélistation ou d'un encart, qui n'a pas de piste : on ne sait pas dire si c'est un plan de plate-forme ou une petite carte d'approche,
 *  « encart » est toujours vrai (SOG-1000, l'ergonome et le Relais, 31 déc. 2026). Lu par Cartes (planches_texts.js, planches_model.js), la Carte et la fiche du terrain, par `planWordOf`. */
export const INSET_WORD = Object.freeze(['encart', 'inset', 'Nebenkarte', 'recuadro']);
/** La seconde feuille (`drawing: 'plan'`) d'une hélistation ou d'un encart : nature VACH, ou nom qui commence par AD-3 (tiret ou espace facultatif). UN critère pour tous les lecteurs. */
export const isInsetSheet = c => c?.drawing === 'plan' && (c.kind === 'VACH' || /^\s*AD[-\s]?3\b/i.test(c.name || ''));
/** Le mot d'une feuille « plan » : INSET_WORD pour une hélistation ou un encart, PLAN_WORD sinon ; toujours une rangée GELÉE, jamais une copie. */
export const planWordOf = c => isInsetSheet(c) ? INSET_WORD : PLAN_WORD;
/** Le mot de la page d'une feuille (`{n}` : la page du PDF), le même sur Cartes, son export et la Carte. Un rang gelé. */
export const PAGE_WORD = Object.freeze(['page {n}', 'page {n}', 'Seite {n}', 'página {n}']);
/** Ce qui distingue une feuille de ses sœurs, en MORCEAUX, la page puis le dessin (l'ergonome, 23 déc. 2026 : du contenant au contenu) : « page n » quand `numbered` (à l'appelant de
 *  dire si sa feuille se numérote) et que la page est un entier d'au moins 1, puis « plan du terrain » ou « encart » pour le plan d'une page (planWordOf). Chaque écran joint les
 *  morceaux lui-même ; `t` choisit le texte d'une langue dans un rang. */
export const sheetPieces = (sheet, numbered, t) => [
  numbered && Number.isInteger(sheet?.page) && sheet.page > 0 ? t(PAGE_WORD).replace('{n}', sheet.page) : '',
  sheet?.drawing === 'plan' ? t(planWordOf(sheet)) : ''
].filter(Boolean);

const own = (table, key) => typeof key === 'string' && Object.prototype.hasOwnProperty.call(table, key) ? table[key] : null;
/** Le rang, ou le texte d'une langue de LANGS quand `lang` en est une. */
const pick = (row, lang) => !row ? null : LANGS.includes(lang) ? row[LANGS.indexOf(lang)] : [...row];
/** Le nom d'une carte à vue (VAC, VACH) quand sa page ne donne pas de titre, le même sur la Carte et sur Cartes (SOG-1030, SOG-1043) : « Carte à vue » ('') ;
 *  « Approche à vue » ou « Atterrissage à vue » seulement quand la page le dit (`sight`, servi par AeroDB). Rangs gelés. */
export const VISUAL_WORD = Object.freeze({
  '': deepFreeze({
    VAC: ['Carte à vue (VAC)', 'Visual chart (VAC)', 'Sichtflugkarte (VAC)', 'Carta visual (VAC)'],
    // SOG-0843 (14 déc.) : la carte d'hélistation de l'atlas VFR
    VACH: ['Carte à vue hélicoptères (VACH)', 'Helicopter visual chart (VACH)', 'Sichtflugkarte Hubschrauber (VACH)',
      'Carta visual helicópteros (VACH)'
    ]
  }),
  approach: deepFreeze({
    VAC: ['Approche à vue (VAC)', 'Visual approach (VAC)', 'Sichtanflug (VAC)', 'Aproximación visual (VAC)'],
    VACH: ['Approche à vue hélicoptères (VACH)', 'Helicopter visual approach (VACH)', 'Sichtanflug Hubschrauber (VACH)',
      'Aproximación visual helicópteros (VACH)'
    ]
  }),
  landing: deepFreeze({
    VAC: ['Atterrissage à vue (VAC)', 'Visual landing (VAC)', 'Sichtlandung (VAC)', 'Aterrizaje visual (VAC)'],
    VACH: ['Atterrissage à vue hélicoptères (VACH)', 'Helicopter visual landing (VACH)', 'Sichtlandung Hubschrauber (VACH)',
      'Aterrizaje visual helicópteros (VACH)'
    ]
  })
});
/** Le rang des quatre langues d'une carte de sorte `kind` dont la page dit `sight` ('landing', 'approach' ; autre ou absent : la page ne dit rien) ; null pour
 *  une autre sorte que VAC et VACH. `older` vrai (la page n'a pas encore été relue par le lecteur qui sait dire `sight`) et rien de dit : les mots d'« Approche à vue »,
 *  et non « Carte à vue », qui reste pour une page relue sans en-tête reconnu (l'ergonome, 2 janv. 2027). Sans `older`, rien ne change. */
export const visualWords = (kind, sight, older) => own((sight && own(VISUAL_WORD, sight)) || VISUAL_WORD[older === true ? 'approach' : ''],
  kind);

export const uncalCause = (code, lang) => pick(own(UNCAL_LONG, code), lang);
export const uncalWhy = (code, lang) => pick(own(UNCAL_SHORT, code), lang);

/** Les phrases de l'état d'une carte non lue (`{s}` : le terrain et la sorte ; `{r}` : la raison de l'échec, remplie ici). */
const LINE = {
  reading: [`{s}${N}: lecture en cours.`, '{s}: being read.', '{s}: wird gelesen.',
    '{s}: se está leyendo.'
  ], // chaque ligne dit son état, celle qui se lit aussi (l'ergonome, 19 déc. 2026)
  unread: [`{s}${N}: pas encore lue.`, '{s}: not read yet.', '{s}: noch nicht gelesen.', '{s}: aún sin leer.'],
  failed: [`{s}${N}: lecture échouée, {r}.`, '{s}: reading failed, {r}.', '{s}: Lesen fehlgeschlagen, {r}.', '{s}: lectura fallida, {r}.']
};
/** Les gestes : « Lire cette carte » (une carte jamais tentée : « Réessayer » serait faux), « Réessayer » (après un échec), « Caler à la main ». */
const GESTURE = {
  read: ['Lire cette carte', 'Read this chart', 'Diese Karte lesen', 'Leer esta carta'],
  readMany: ['Lire ces cartes', 'Read these charts', 'Diese Karten lesen', 'Leer estas cartas'],
  retry: ['Réessayer', 'Try again', 'Erneut versuchen', 'Reintentar'],
  calibrate: ['Caler à la main', 'Calibrate by hand', 'Von Hand kalibrieren', 'Calibrar a mano']
};
deepFreeze(LINE);
deepFreeze(GESTURE);
/** Les raisons d'un geste éteint : celles des autres gestes fermés (frame/app.js appNeeds, la liste des fiches « Créer la fiche ») ; le niveau où Maintenance › Cartes s'ouvre. */
const NEEDS = ['Au niveau {l} (Réglages)', 'At the {l} level (Settings)', 'Auf der Stufe {l} (Einstellungen)', 'En el nivel {l} (Ajustes)'];
const LEVEL_NAME = ['Courant', 'Everyday', 'Alltag', 'Habitual'];
const OFF_LEVEL = NEEDS.map((w, i) => w.replace('{l}', LEVEL_NAME[i]));
const OFF_LAUNCHER = ['Sur le poste du lanceur', 'On the launcher computer', 'Auf dem Rechner mit dem Launcher',
  'En el ordenador del lanzador'
];
const CALIBRATE_LEVEL = 2;
const MAINT_CHARTS = '?app=maintenance#data?view=planches';
const plain = v => !!v && typeof v === 'object' && !Array.isArray(v);
const ICAO = /^[A-Z0-9]{4,5}$/,
  KIND = /^[A-Z]{2,6}$/;

/** L'adresse de Maintenance › Cartes sur une carte : la même que modules/maps/charts_link.js chartsHref (une seule forme, vérifiée par K2319) ; une valeur mal formée n'est pas écrite. */
function chartsAddress(at) {
  const icao = ICAO.test(at?.icao || '') ? at.icao : '',
    sha = icao && /^[0-9a-f]{64}$/.test(at?.sha || '') ? at.sha : '',
    page = sha && Number.isInteger(at?.page) && at.page > 1 ? at.page : 0,
    plan = sha && at?.drawing === 'plan';
  return MAINT_CHARTS + (icao ? `&icao=${icao}` : '') + (sha ? `&sha=${sha}` : '') + (page ? `&page=${page}` : '') + (plan ? '&drawing=plan' : '');
}

/** L'adresse de la carte, ouverte en « Caler à la main » : celle de chartsHref et « &hand=1 » (Cartes : sans sha valide rien ne s'ouvre, l'adresse reste celle de chartsHref). */
function handAddress(at) {
  const a = chartsAddress(at);

  return a.includes('&sha=') ? `${a}&hand=1` : a;
}

/** Le geste « Caler à la main » : { code, label } ; EXPORTÉ seul (Features, 22 déc. 2026) : il ne dépend pas de la cause, la Carte l'offre à toute carte non calée, y compris celles dont la cause n'a pas de code d'UNCAL (calage automatique échoué sans cause fermée, page absente de l'index, calage jugé faux) ; avec l'adresse de la carte et le contexte de l'écran, aussi { href, off } (voir l'en-tête). */
export function calibrateGesture(at, o) {
  const g = {
    code: 'calibrate',
    label: [...GESTURE.calibrate]
  };
  if (!plain(at) || !plain(o) || o.level === undefined && o.launcher === undefined) return g;
  const off = (Number(o.level) || 1) < CALIBRATE_LEVEL ? [...OFF_LEVEL] : o.launcher === 'up' || o.launcher === 'down' ? null : [...
    OFF_LAUNCHER
  ]; // le niveau d'abord : il se change sur place
  return {
    ...g,
    href: off ? null : handAddress(at),
    off
  };
}

/** L'état d'UNE carte gardée : voir l'en-tête. */
export function keptState(entry, o = {}) {
  if (!plain(entry)) return null;
  if (Object.prototype.hasOwnProperty.call(entry, 'uncal')) {
    const why = uncalWhy(entry.uncal),
      cause = uncalCause(entry.uncal);
    return why && cause ? {
      state: 'uncalibrated',
      line: why,
      cause,
      gesture: calibrateGesture(entry.at, o)
    } : null;
  }
  if (!CODES.includes(entry.why) || !ICAO.test(entry.icao) || !KIND.test(entry.kind)) return null;
  const gesture = code => ({
    code,
    label: [...GESTURE[code]]
  });
  if (entry.why === 'reading') return {
    state: 'reading',
    line: [...LINE.reading],
    cause: null,
    gesture: null
  };
  if (entry.why === 'failed') {
    const r = reasonWords(typeof entry.reason === 'string' ? entry.reason : '');
    return {
      state: 'failed',
      line: LINE.failed.map((w, i) => w.replace('{r}', r[i])),
      cause: reasonLong(entry.reason), // la phrase longue de la raison quand elle en a une (données refusées), sinon null
      gesture: NO_RETRY.includes(entry.reason) ? null : gesture(
        'retry') // le fichier des lectures refusé : un nouvel essai ne le lève pas, jamais « Réessayer »
    };
  }
  if (entry.why === 'no-library') {
    // la cause de la bibliothèque : celle que pdfReady() donne (absent | old | new) ; une valeur hors de cette liste, ou absente, est lue comme « absent » (la ligne de cause est toujours dite)
    const c = o && ['absent', 'old', 'new'].includes(o.pdf) ? pdfCause(o.pdf) : pdfCause('absent');
    return {
      state: 'no-library',
      line: [...LINE.unread],
      cause: c,
      gesture: null
    };
  }
  return {
    state: 'unread',
    line: [...LINE.unread],
    cause: null,
    gesture: gesture('read')
  };
}

/** Le libellé du geste UNIQUE de la liste des cartes gardées : « Lire cette carte » (une carte à relancer), « Lire ces cartes » (plusieurs), par le pluriel du cadre ; `lang` : 'fr' | 'en' | 'de' | 'es'. → le rang [fr, en, de, es]. */
export const keptReadGesture = (n, lang) => [...plural(lang, n, [GESTURE.read, GESTURE.readMany])];

/** Les lignes de `unread` d'une réponse de chartsLocal(), chacune avec son état ; une ligne mal formée est écartée, une liste absente ou d'une autre forme donne une liste vide. */
export function keptList(local, o) {
  const raw = plain(local) && Array.isArray(local.unread) ? local.unread : [],
    items = [];
  for (const x of raw) {
    const st = keptState(x, o);
    if (st) items.push({
      icao: x.icao,
      kind: x.kind,
      cycle: typeof x.cycle === 'string' && /^[0-9A-Za-z._-]{1,12}$/.test(x.cycle) ? x.cycle :
      '', // le cycle est borné : une valeur hors de cette forme n'est pas recopiée
      why: x.why,
      state: st
    });
  }
  const cut = plain(local) && Number.isInteger(local.unreadCut) && local.unreadCut > 0 && local.unreadCut <= 1e6 ? local.unreadCut : 0;
  return {
    items,
    cut,
    reading: items.some(i => i.why === 'reading')
  };
}

/** Le nombre de cartes gardées non lues : le même sur chaque écran. */
export const keptCount = local => {
  const l = keptList(local);
  return l.items.length + l.cut;
};
