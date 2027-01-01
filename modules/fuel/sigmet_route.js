// V3 fuel — les SIGMET DU VOL (SPEC § 11 bis « SIGMET on the route ») : parmi tous les SIGMET du monde, ceux qui concernent CE vol,
// à CE niveau et à l'heure où il passe. Code pur : ni page, ni stockage, ni réseau. La lecture des SIGMET est celle du cadre
// (frame/lib/sigmet.js : le format, la zone, les croisements) ; leur lecture sur le réseau est attendue du cadre (ctx.weather.sigmet,
// jamais un hôte appelé ici). module.js donne la route (les points avec leur altitude du profil et leur heure de passage) et
// affiche le résultat.
// IMPORTÉ AUSSI PAR LA CARTE (modules/maps/profile_view.js : les bandes des SIGMET dans les coupes, décision de Features du
// 23 déc. 2026) : AUCUNE dépendance au module — ni module.js, ni l'état, ni le DOM de Carburant. Ses seuls imports, tous du code pur :
// frame/lib/sigmet.js (les croisements), frame/lib/geo.js (gcNm), frame/lib/time.js (fmtDayZ : « 29/10 16:53Z ») et ./wx_hours.js (hhmmZ,
// SIGMET_HORIZON_H). N'en ajouter aucun autre.
//
// La règle : un SIGMET CONCERNE le vol (« on ») quand un tronçon de la route traverse sa zone, que l'altitude du profil à cet endroit
// est dans ses niveaux (une borne absente ne borne pas) et que l'heure de passage y est dans sa validité, avec une marge de
// SIGMET_MARGIN_MIN minutes de chaque côté (le vol est rarement à l'heure). Il est « proche » (« near ») quand il traverse la zone et
// que l'heure convient mais que l'altitude est hors des niveaux de moins de NEAR_FT, ou que les niveaux conviennent mais que l'heure
// est hors de la marge de moins de NEAR_H heures. Sans zone tracée (areas []), il est « undrawn », listé à part s'il est valable
// pendant le vol aux niveaux du vol et, quand l'appelant donne les FIR traversées (option firs, aerodb.firsAlong), dans l'une d'elles.
// Le reste est ignoré.
// Un tronçon de plus de PIECE_NM est coupé en morceaux avant `crossings` (le lecteur le suppose droit en latitude / longitude) ;
// l'altitude et l'heure d'un endroit sont interpolées en distance entre les deux points qui l'encadrent. Une altitude inconnue (aucun
// niveau au vol) ne borne pas : le résultat le dit (noLevel).
//
// API :
//   classify(sigmets, points, { marginMin?, pieceNm?, firs? }) → { items, undrawn, noLevel } ; points = [{ lat, lon, altFt (null inconnu), when
//     (secondes UTC) }] au moins deux, dans l'ordre de la route ; items = [{ s, cls ('on' | 'near'), reason (null | 'above' | 'below' |
//     'before' | 'after'), fromNm, toNm, whenS, altFt }] triés par distance d'entrée ; undrawn = [s] triés par nom de FIR ; off = [{ s, fromNm,
//     toNm, whenS, why }] les SIGMET AVEC une zone que le vol ne rencontre pas (SOG-1003 lot 3) : traversés loin du niveau ou de l'heure (fromNm
//     donné, par distance d'entrée ; why : ce qui manque, le niveau puis l'heure, les rangées TX above / below / before / after) puis
//     jamais traversés (fromNm null, par nom de FIR).
//   bandsOf(sigmets, points, { atS?, marginMin?, pieceNm? }) → [{ s, fromNm, toNm, baseFt, topFt, cls }] : les bandes d'une coupe
//     verticale (voir la fonction). `when` de chaque point est en SECONDES ABSOLUES UTC (époque), jamais un temps écoulé ; sans atS
//     (coupe du vol) altFt et when servent au jugement ; avec atS (coupe météo, secondes absolues) ils ne sont pas lus.
//   sigmetLines(tt, st) → [{ kind, text }] les lignes d'état d'une lecture (la règle « jamais les deux lignes des États-Unis » est là, seule).
//   missingOf(list), missingLines(tt, list) → les familles qu'une lecture partielle n'a pas eues, et leurs phrases.
//   cardHtml(h, st) → le HTML de la carte ; st = { state ('absent' : rien n'est dessiné | 'noroute' | 'early' | 'past' (hors de l'horizon) | 'reading' (lecture ou FIR en attente : aucun verdict) | 'unread' | 'failed' | 'ok'), fail (true | texte d'une cause close),
//     res (classify), n (SIGMET lus), at (ms de la lecture), nowMs, lang,
//     usUnread (le vol touche les États-Unis, leur famille n'a pas été demandée) } ; h = { tt, esc, fold, distTxt, ageHtml, lazy?, isOpen? }
//     (lazy : le pli « {o} que votre vol ne rencontre pas » fermé est dessiné vide, isOpen(key) dit s'il est ouvert) ; offHtml(h, res) → son contenu.
//   validOf(tt, s, whenS) → la validité, le jour devant l'heure quand il le faut ; onSayOf(tt, it) → la phrase de verdict ;
//   hazardWord(cls) → [fr, en, de, es] ; phraseOf(tt, s) → le libellé de l'aléa ; touchesUs(ids, firs), readDue(lastMs, nowMs) ; levelsOf(s, tt) → texte des niveaux ; TX.

import {
  crossings
} from '../../frame/lib/sigmet.js';
import {
  gcNm
} from '../../frame/lib/geo.js';
import {
  fmtDayZ
} from '../../frame/lib/time.js';
import {
  hhmmZ,
  SIGMET_HORIZON_H
} from './wx_hours.js';

export const SIGMET_MARGIN_MIN = 30,
  PIECE_NM = 120,
  NEAR_FT = 4000,
  NEAR_H = 2,
  FRESH_MIN = 30; // une lecture de moins de 30 min est « fraîche » (la durée de garde de la couche météo)

// la fine insécable avant « : » (typographie française)
const NN = '\u202f';

export const TX = {
  title: ['SIGMET', 'SIGMET', 'SIGMET', 'SIGMET'],
  noRoute: [`SIGMET${NN}: route à donner (deux points au moins).`, 'SIGMET: route to be given (two points at least).',
    'SIGMET: Route erforderlich (mindestens zwei Punkte).', 'SIGMET: falta la ruta (dos puntos como mínimo).'
  ],
  reading: [`SIGMET${NN}: lecture en cours…`, 'SIGMET: reading…', 'SIGMET: wird gelesen…', 'SIGMET: leyendo…'],
  unread: [`SIGMET${NN}: pas encore lus — « Lire la météo des terrains » les lit aussi.`, 'SIGMET: not read yet — “Read the aerodromes’ weather” reads them too.',
    'SIGMET: noch nicht gelesen — „Flugplatzwetter lesen“ liest sie mit.',
    'SIGMET: aún sin leer — «Leer la meteorología de los aeródromos» también los lee.'
  ],
  // hors de l'horizon (wx_hours.js sigmetWindow) : un état en encre ordinaire, ni vert ni avertissement ; {h} vient de SIGMET_HORIZON_H
  early: [`SIGMET${NN}: trop tôt pour ce vol. Ils se lisent dans les {h} heures avant le départ.`, 'SIGMET: too early for this flight. They are read in the {h} hours before departure.',
    'SIGMET: zu früh für diesen Flug. Sie werden in den {h} Stunden vor dem Abflug gelesen.',
    'SIGMET: demasiado pronto para este vuelo. Se leen en las {h} horas anteriores a la salida.'
  ],
  past: [`SIGMET${NN}: non lus, l’heure du vol est passée.`, 'SIGMET: not read, the time of the flight has passed.',
    'SIGMET: nicht gelesen, die Flugzeit ist vorbei.', 'SIGMET: no leídos, la hora del vuelo ya pasó.'
  ],
  briefEarly: [`SIGMET${NN}: à lire dans les {h} heures avant le départ.`, 'SIGMET: to be read in the {h} hours before departure.',
    'SIGMET: in den {h} Stunden vor dem Abflug zu lesen.', 'SIGMET: léalos en las {h} horas anteriores a la salida.'
  ],
  failed: [`SIGMET${NN}: lecture impossible ({why}).`, 'SIGMET: could not be read ({why}).', 'SIGMET: Lesen nicht möglich ({why}).',
    'SIGMET: lectura imposible ({why}).'
  ],
  failedPlain: [`SIGMET${NN}: lecture impossible.`, 'SIGMET: could not be read.', 'SIGMET: Lesen nicht möglich.', 'SIGMET: lectura imposible.'],
  source: [`aviationweather.gov · lus à {t} ({n} SIGMET)`, 'aviationweather.gov · read at {t} ({n} SIGMET)',
    'aviationweather.gov · gelesen um {t} ({n} SIGMET)', 'aviationweather.gov · leídos a las {t} ({n} SIGMET)'
  ],
  // une lecture PARTIELLE (une famille a répondu, l'autre non : la clé `missing` du cadre) ne passe jamais pour « aucun SIGMET »
  missing: {
    airsigmet: ['SIGMET des États-Unis non lus.', 'United States SIGMET not read.', 'SIGMET der USA nicht gelesen.',
      'SIGMET de Estados Unidos no leídos.'
    ],
    isigmet: ['SIGMET internationaux non lus : seuls ceux des États-Unis le sont.',
      'International SIGMET not read: only those of the United States are.',
      'Internationale SIGMET nicht gelesen: nur die der USA.', 'SIGMET internacionales no leídos: solo los de Estados Unidos.'
    ]
  },
  // des SIGMET reçus que le lecteur du cadre a écartés (une heure qu'il ne sait pas représenter…) : jamais montrés, dits par cette ligne, comme une
  // lecture partielle (sigmetLines, sorte 'skipped' ; l'ergonome, 1er janv. 2027) ; deux formes écrites, jamais « (s) »
  skippedOne: [`1 SIGMET reçu n’a pas pu être lu${NN}: il n’est pas dans la liste.`, '1 SIGMET received could not be read: it is not in the list.',
    '1 empfangenes SIGMET konnte nicht gelesen werden: Es steht nicht in der Liste.',
    '1 SIGMET recibido no se ha podido leer: no está en la lista.'
  ],
  skippedMany: [`{n} SIGMET reçus n’ont pas pu être lus${NN}: ils ne sont pas dans la liste.`,
    '{n} SIGMET received could not be read: they are not in the list.',
    '{n} empfangene SIGMET konnten nicht gelesen werden: Sie stehen nicht in der Liste.',
    '{n} SIGMET recibidos no se han podido leer: no están en la lista.'
  ],
  // le vol touche les États-Unis et leur famille n'a pas été demandée (route changée, FIR arrivées après la borne) : encre ordinaire, sans
  // notification ; s'ajoute aux SIGMET listés, REMPLACE la phrase verte quand il n'y en a pas ; la carte et le brief disent la même
  usUnread: [`SIGMET des États-Unis${NN}: pas encore lus pour cette route.`, 'US SIGMETs: not read yet for this route.',
    'SIGMET der USA: für diese Route noch nicht gelesen.', 'SIGMET de Estados Unidos: aún no leídos para esta ruta.'
  ],
  ok: ['OK', 'OK', 'OK', 'OK'],
  noLevel: ['Niveau du vol non donné : les niveaux des SIGMET ne sont pas comparés.',
    'Flight level not given: the SIGMET levels are not compared.',
    'Flugfläche nicht angegeben: die Höhen der SIGMET werden nicht verglichen.',
    'Nivel del vuelo no indicado: no se comparan los niveles de los SIGMET.'
  ],
  on: ['Sur votre route, à votre niveau et à votre heure.', 'On your route, at your level and at your hour.',
    'Auf Ihrer Route, in Ihrer Höhe und zu Ihrer Zeit.', 'En su ruta, a su nivel y a su hora.'
  ],
  // le SIGMET ne donne pas ses niveaux, ou le vol n'a pas de niveau : rien n'est affirmé du niveau (onSayOf)
  onNoLevels: ['Sur votre route et à votre heure.', 'On your route and at your hour.', 'Auf Ihrer Route und zu Ihrer Zeit.',
    'En su ruta y a su hora.'
  ],
  above: ['Au-dessus de votre niveau.', 'Above your level.', 'Über Ihrer Flugfläche.', 'Por encima de su nivel.'],
  below: ['Au-dessous de votre niveau.', 'Below your level.', 'Unter Ihrer Flugfläche.', 'Por debajo de su nivel.'],
  before: ['Valable avant votre passage.', 'Valid before your passage.', 'Gültig vor Ihrem Durchflug.', 'Válido antes de su paso.'],
  after: ['Valable après votre passage.', 'Valid after your passage.', 'Gültig nach Ihrem Durchflug.', 'Válido después de su paso.'],
  span: ['de {a} à {b} après le départ, vers {t}', '{a} to {b} after departure, around {t}', 'von {a} bis {b} nach dem Start, gegen {t}',
    'de {a} a {b} tras la salida, hacia las {t}'
  ],
  valid: ['valable {a}–{b}', 'valid {a}–{b}', 'gültig {a}–{b}', 'válido {a}–{b}'],
  // les mêmes mots, le jour devant chaque heure (validOf) : le tiret prend ses espaces
  validDays: ['valable {a} – {b}', 'valid {a} – {b}', 'gültig {a} – {b}', 'válido {a} – {b}'],
  moves: ['se déplace vers {d}° à {s} kt', 'moving towards {d}° at {s} kt', 'zieht nach {d}° mit {s} kt',
    'se desplaza hacia {d}° a {s} kt'
  ],
  still: ['stationnaire', 'stationary', 'ortsfest', 'estacionario'],
  intsf: ['s’intensifie', 'intensifying', 'verstärkt sich', 'se intensifica'],
  wkn: ['faiblit', 'weakening', 'schwächt sich ab', 'se debilita'],
  nc: ['sans changement', 'no change', 'unverändert', 'sin cambios'],
  levels: ['niveaux {a}', 'levels {a}', 'Höhen {a}', 'niveles {a}'],
  noLevels: ['niveaux non donnés', 'levels not given', 'Höhen nicht angegeben', 'niveles no indicados'],
  raw: ['Message brut', 'Raw message', 'Originalmeldung', 'Mensaje original'],
  // SOG-1003 lot 1 (l'ergonome, 31 déc. 2026 : le bloc rend compte de TOUT ce qui est lu) : la ligne de tête, n = les SIGMET avec une zone (comptés
  // par classify), k = ceux sur la route ou proches ; puis ceux sans zone, m, non comparés à la route, avec leurs FIR (trois au plus)
  headNone: ['{n} SIGMET avec une zone\u202f: aucun ne touche la route à l’heure de passage.',
    '{n} SIGMET with an area: none touches the route at the time of passage.',
    '{n} SIGMET mit Gebiet: keines berührt die Route zur Durchflugzeit.', '{n} SIGMET con zona: ninguno toca la ruta a la hora de paso.'
  ],
  headOn: ['{n} SIGMET avec une zone\u202f: {k} sur la route.', '{n} SIGMET with an area: {k} on the route.',
    '{n} SIGMET mit Gebiet: {k} auf der Route.',
    '{n} SIGMET con zona: {k} en la ruta.'
  ],
  zoneless: ['{m} SIGMET sans zone, non comparé(s) à la route\u202f: {firs}',
    '{m} SIGMET without an area, not compared with the route: {firs}',
    '{m} SIGMET ohne Gebiet, nicht mit der Route verglichen: {firs}', '{m} SIGMET sin zona, no comparado(s) con la ruta: {firs}'
  ],
  // SOG-1003 lot 3 (l'ergonome, 1er janv. 2027) : ceux avec une zone que le vol ne rencontre pas, comptés dans la tête, repliés en fin de
  // carte ; un SIGMET que la route traverse loin de son niveau ou de son heure dit ce qui manque (les rangées above / below / before / after),
  // celui qu'elle ne traverse pas le dit (offNever)
  off: ['{o} que votre vol ne rencontre pas', '{o} clear of your flight', '{o} ohne Berührung mit Ihrem Flug',
    '{o} que su vuelo no encuentra'
  ],
  offNever: ['Hors de votre route.', 'Off your route.', 'Außerhalb Ihrer Route.', 'Fuera de su ruta.'],
  // les niveaux d'un SIGMET à une seule borne (levelsOf ; l'ergonome, 1er janv. 2027) : jamais un tiret seul
  lvUpTo: ['jusqu’à {t}', 'up to {t}', 'bis {t}', 'hasta {t}'],
  lvFrom: ['à partir de {b}', 'from {b}', 'ab {b}', 'desde {b}'],
  firsMore: ['{l} et {k} autres', '{l} and {k} others', '{l} und {k} weitere', '{l} y {k} más'],
  // la source sans le total, quand les comptes de la carte ne le refont pas (n + m + écartés ≠ lus)
  sourceBare: ['aviationweather.gov · lus à {t}', 'aviationweather.gov · read at {t}', 'aviationweather.gov · gelesen um {t}',
    'aviationweather.gov · leídos a las {t}'
  ],
  undrawnFirHint: ['Zone non tracée : toute la FIR est à considérer.', 'No area drawn: consider the whole FIR.',
    'Keine Zone gezeichnet: die gesamte FIR ist zu beachten.', 'Sin zona trazada: considere toda la FIR.'
  ],
  hz: {
    ts: ['Orages', 'Thunderstorms', 'Gewitter', 'Tormentas'],
    turb: ['Turbulence', 'Turbulence', 'Turbulenz', 'Turbulencia'],
    ice: ['Givrage', 'Icing', 'Vereisung', 'Engelamiento'],
    mtw: ['Ondes orographiques', 'Mountain waves', 'Leewellen', 'Ondas de montaña'],
    va: ['Cendres volcaniques', 'Volcanic ash', 'Vulkanasche', 'Ceniza volcánica'],
    tc: ['Cyclone tropical', 'Tropical cyclone', 'Tropischer Wirbelsturm', 'Ciclón tropical'],
    dust: ['Tempête de poussière ou de sable', 'Dust or sand storm', 'Staub- oder Sandsturm', 'Tormenta de polvo o arena'],
    conv: ['Convection', 'Convection', 'Konvektion', 'Convección'],
    other: ['Autre phénomène', 'Other phenomenon', 'Anderes Phänomen', 'Otro fenómeno']
  },
  // « avec grêle » : l'aléa du message dit la grêle (TSGR, GR)
  hail: ['avec grêle', 'with hail', 'mit Hagel', 'con granizo'],
  // Les phrases par couple (classe d'aléa, qualificatif) : une table CLOSE, accordée au nom (« Turbulence forte », « Givrage fort », « Ondes
  // orographiques fortes »), jamais un adjectif invariable collé au mot de l'aléa. Un couple absent de la table : le mot de l'aléa seul, suivi
  // du code du qualificatif tel que reçu entre parenthèses (headOf) — jamais un adjectif inventé.
  ph: {
    ts: {
      EMBD: ['Orages noyés dans la masse', 'Embedded thunderstorms', 'Eingelagerte Gewitter', 'Tormentas embebidas'],
      OBSC: ['Orages obscurcis', 'Obscured thunderstorms', 'Verdeckte Gewitter', 'Tormentas ocultas'],
      FRQ: ['Orages fréquents', 'Frequent thunderstorms', 'Häufige Gewitter', 'Tormentas frecuentes'],
      ISOL: ['Orages isolés', 'Isolated thunderstorms', 'Einzelne Gewitter', 'Tormentas aisladas'],
      OCNL: ['Orages occasionnels', 'Occasional thunderstorms', 'Gelegentliche Gewitter', 'Tormentas ocasionales'],
      SQL: ['Ligne de grains', 'Squall line', 'Böenlinie', 'Línea de turbonadas']
    },
    turb: {
      SEV: ['Turbulence forte', 'Severe turbulence', 'Schwere Turbulenz', 'Turbulencia fuerte'],
      MOD: ['Turbulence modérée', 'Moderate turbulence', 'Mäßige Turbulenz', 'Turbulencia moderada']
    },
    ice: {
      SEV: ['Givrage fort', 'Severe icing', 'Schwere Vereisung', 'Engelamiento fuerte'],
      MOD: ['Givrage modéré', 'Moderate icing', 'Mäßige Vereisung', 'Engelamiento moderado']
    },
    mtw: {
      SEV: ['Ondes orographiques fortes', 'Severe mountain waves', 'Schwere Leewellen', 'Ondas de montaña fuertes'],
      MOD: ['Ondes orographiques modérées', 'Moderate mountain waves', 'Mäßige Leewellen', 'Ondas de montaña moderadas']
    }
  }
};

const finite = x => Number.isFinite(+x) && x !== null && x !== '';

/** Le point à la fraction f du tronçon a → b (latitude / longitude en ligne droite, comme le lecteur ; l'antiméridien suivi). */
function lerp(a, b, f) {
  let d = b.lon - a.lon;
  while (d > 180) d -= 360;
  while (d < -180) d += 360;
  let lon = a.lon + d * f;
  if (lon > 180) lon -= 360;
  if (lon < -180) lon += 360;
  return {
    lat: a.lat + (b.lat - a.lat) * f,
    lon
  };
}

/** La route préparée : les points valables avec leur distance cumulée, et l'altitude et l'heure à une distance (interpolées entre les
 *  deux points qui l'encadrent ; une altitude inconnue à un bout : inconnue). */
function routeOf(points) {
  const pts = (points || []).filter(p => finite(p?.lat) && finite(p?.lon) && finite(p?.when)).map(p => ({
    lat: +p.lat,
    lon: +p.lon,
    altFt: finite(p.altFt) ? +p.altFt : null,
    when: +p.when
  }));
  let cum = 0;
  for (let i = 0; i < pts.length; i++) {
    if (i) cum += gcNm(pts[i - 1], pts[i]) || 0;
    pts[i].nm = cum;
  }
  const at = d => {
    let i = 1;
    while (i < pts.length - 1 && d > pts[i].nm) i++;
    const a = pts[i - 1],
      b = pts[i],
      f = b.nm > a.nm ? Math.max(0, Math.min(1, (d - a.nm) / (b.nm - a.nm))) : 0;
    return {
      altFt: a.altFt != null && b.altFt != null ? a.altFt + (b.altFt - a.altFt) * f : null,
      when: a.when + (b.when - a.when) * f
    };
  };
  return {
    pts,
    at,
    total: cum
  };
}

/** Les morceaux de la route, de PIECE_NM au plus : { a, b, d0, len } (d0 : la distance cumulée du début). */
function piecesOf(pts, pieceNm) {
  const out = [];
  for (let i = 1; i < pts.length; i++) {
    const L = pts[i].nm - pts[i - 1].nm,
      n = Math.max(1, Math.ceil(L / pieceNm));
    for (let k = 0; k < n; k++) out.push({
      a: lerp(pts[i - 1], pts[i], k / n),
      b: lerp(pts[i - 1], pts[i], (k + 1) / n),
      d0: pts[i - 1].nm + L * k / n,
      len: L / n
    });
  }
  return out;
}

/** Ce que vaut un SIGMET en un endroit du vol : { cls, reason, miss } ; miss : de combien il s'en faut (ft, ou secondes), pour choisir le meilleur.
 *  Au-delà des bornes du « proche » : { cls: null, why, far } ; why : ce qui manque, le niveau puis l'heure (une ou deux rangées TX) ; far :
 *  de combien, en bornes du « proche » (NEAR_FT, NEAR_H), pour choisir l'endroit le plus près (SOG-1003 lot 3). */
function judge(s, altFt, whenS, marginS) {
  let altMiss = 0,
    altWhy = null,
    hourMiss = 0,
    hourWhy = null;
  if (altFt != null) {
    if (s.baseFt != null && altFt < s.baseFt) altMiss = s.baseFt - altFt, altWhy = 'above'; // le SIGMET commence au-dessus du vol
    else if (s.topFt != null && altFt > s.topFt) altMiss = altFt - s.topFt, altWhy = 'below';
  }
  if (whenS < s.fromS - marginS) hourMiss = s.fromS - marginS - whenS, hourWhy = 'after'; // il commence après le passage
  else if (whenS > s.toS + marginS) hourMiss = whenS - s.toS - marginS, hourWhy = 'before';
  if (!altMiss && !hourMiss) return {
    cls: 'on',
    reason: null,
    miss: 0
  };
  if (altMiss && altMiss < NEAR_FT && !hourMiss) return {
    cls: 'near',
    reason: altWhy,
    miss: altMiss
  };
  if (hourMiss && hourMiss < NEAR_H * 3600 && !altMiss) return {
    cls: 'near',
    reason: hourWhy,
    miss: hourMiss
  };
  return {
    cls: null,
    why: [altWhy, hourWhy].filter(Boolean),
    far: altMiss / NEAR_FT + hourMiss / (NEAR_H * 3600)
  };
}

/** Voir l'en-tête. */
export function classify(sigmets, points, {
  marginMin = SIGMET_MARGIN_MIN,
  pieceNm = PIECE_NM,
  firs = null // les codes des FIR que la route traverse (aerodb.firsAlong), ou null : inconnues, aucun tri par FIR
} = {}) {
  // une liste vide n'est pas « aucune FIR » : une route est toujours dans une FIR ; sans code, on ne trie pas (rien ne disparaît en silence)
  if (!firs?.length) firs = null;
  const R = routeOf(points),
    marginS = marginMin * 60,
    out = {
      items: [],
      undrawn: [],
      off: [], // SOG-1003 lot 3 : comptés dans la tête (drawn) sans concerner le vol ; la carte les replie sous « {o} que votre vol ne rencontre pas »
      noLevel: false,
      byFir: !!firs, // les SIGMET sans zone sont ceux des FIR traversées (sinon : tous ceux valables pendant le vol)
      drawn: 0, // SOG-1003 : les SIGMET lus AVEC une zone (tous, comparés ou non)
      zoneless: 0 // et ceux SANS zone (listés dans undrawn, ou écartés : hors du vol, de ses niveaux ou de ses FIR)
    };
  for (const s of sigmets || [])
    if (s) s.areas?.length ? out.drawn++ : out.zoneless++;
  if (R.pts.length < 2) return out;
  const alts = R.pts.map(p => p.altFt).filter(x => x != null),
    lo = alts.length ? Math.min(...alts) : null,
    hi = alts.length ? Math.max(...alts) : null,
    t0 = R.pts[0].when,
    t1 = R.pts.at(-1).when,
    pieces = piecesOf(R.pts, pieceNm);
  out.noLevel = !alts.length;
  for (const s of sigmets || []) {
    if (!s) continue;
    // sans zone tracée : valable pendant le vol (avec la marge), aux niveaux du vol et, quand les FIR traversées sont connues, dans l'une d'elles
    if (!s.areas?.length) {
      const hours = s.fromS <= t1 + marginS && s.toS >= t0 - marginS,
        levels = lo == null || (s.baseFt == null || s.baseFt <= hi) && (s.topFt == null || s.topFt >= lo);
      if (hours && levels && (!firs || firs.includes(String(s.firId || '').toUpperCase()))) out.undrawn.push(s);
      continue;
    }
    // les parties de la route dans la zone, d'un morceau à l'autre jointes (le même passage coupé aux jonctions)
    const merged = spansOf(s, pieces);
    // chaque passage est jugé à son entrée, à son milieu et à sa sortie (le vol monte ou descend pendant qu'il le traverse) : le meilleur
    let best = null,
      far = null; // loin : le passage le plus près du SIGMET, ce qui y manque, et où (SOG-1003 lot 3 : la ligne montre CE passage-là)
    for (const [from, to] of merged) {
      for (const d of [from, (from + to) / 2, to]) {
        const x = R.at(d),
          j = judge(s, x.altFt, x.when, marginS);
        if (!j.cls) {
          if (!far || j.why.length < far.why.length || j.why.length === far.why.length && j.far < far.far) far = {
            ...j,
            fromNm: from,
            toNm: to
          };
          continue;
        }
        if ((!best || (j.cls === 'on' && best.cls !== 'on') || (j.cls === best.cls && j.miss < best.miss))) best = {
          ...j,
          fromNm: from,
          toNm: to
        };
      }
    }
    if (best) {
      const e = R.at(best.fromNm);
      out.items.push({
        s,
        cls: best.cls,
        reason: best.reason,
        fromNm: best.fromNm,
        toNm: best.toNm,
        whenS: e.when,
        altFt: e.altFt
      });
    } else out.off.push(far ? {
      s,
      fromNm: far.fromNm,
      toNm: far.toNm,
      whenS: R.at(far.fromNm).when,
      why: far.why
    } : {
      s,
      fromNm: null
    });
  }
  out.items.sort((x, y) => x.fromNm - y.fromNm);
  // traversés d'abord, par distance d'entrée ; puis les autres par nom de FIR
  const firOf = x => String(x.s.firName || ''),
    crossed = x => x.fromNm != null;
  out.off.sort((x, y) => crossed(y) - crossed(x) || (x.fromNm ?? 0) - (y.fromNm ?? 0) || firOf(x).localeCompare(firOf(y)));
  out.undrawn.sort((x, y) => String(x.firName).localeCompare(String(y.firName)));
  return out;
}

/** Les passages de la route dans la zone d'un SIGMET : [[fromNm, toNm]] depuis le départ, joints d'un morceau à l'autre (le même passage
 *  coupé aux jonctions des morceaux, à 1 NM près), sans regarder ni les niveaux ni l'heure. */
function spansOf(s, pieces) {
  const spans = [];
  for (const p of pieces)
    for (const c of crossings(s, p.a, p.b)) spans.push([p.d0 + c.t0 * p.len, p.d0 + c.t1 * p.len]);
  spans.sort((x, y) => x[0] - y[0]);
  const merged = [];
  for (const sp of spans) {
    const last = merged.at(-1);
    if (last && sp[0] <= last[1] + 1) last[1] = Math.max(last[1], sp[1]);
    else merged.push([...sp]);
  }
  return merged;
}

/** Les BANDES des SIGMET pour une coupe verticale de la route (maquette sigmet_coupe.html, validée le 23 déc. 2026) : une bande par
 *  passage de la route dans la zone d'un SIGMET tracé → [{ s, fromNm, toNm, baseFt, topFt, cls, reason }] triées par distance d'entrée ; baseFt
 *  et topFt sont ceux du SIGMET (null : pas de borne, la bande va au bord de la coupe ; les deux null : « niveaux non donnés »).
 *  Deux lectures :
 *   - la coupe du VOL (atS absent) : points portent altFt et when ; chaque passage est jugé comme classify (entrée, milieu, sortie) :
 *     cls 'on' (au niveau et à l'heure de passage) ou 'near' ; un passage ni l'un ni l'autre n'a pas de bande ; reason : pour 'near',
 *     ce qui manque ('above' | 'below' | 'before' | 'after' : les rangées TX du même nom), au point le plus près du SIGMET — LE jugement
 *     de classify, pour que la bulle d'une bande et la carte du devis disent le même verdict ; null pour 'on' et pour 'valid' ;
 *   - la coupe MÉTÉO (atS = l'instant affiché, s) : toute zone valable à cet instant que la route traverse, cls 'valid', sans regarder le
 *     niveau ni l'heure de passage (la coupe montre un instant, pas le vol).
 *  Un SIGMET sans zone tracée n'a pas de distance : jamais de bande (il reste dans la carte). */
export function bandsOf(sigmets, points, {
  atS = null,
  marginMin = SIGMET_MARGIN_MIN,
  pieceNm = PIECE_NM
} = {}) {
  const R = routeOf(points),
    out = [];
  if (R.pts.length < 2) return out;
  const pieces = piecesOf(R.pts, pieceNm);
  for (const s of sigmets || []) {
    if (!s?.areas?.length) continue;
    if (atS != null && !(s.fromS <= atS && atS <= s.toS)) continue;
    for (const [from, to] of spansOf(s, pieces)) {
      let cls = atS != null ? 'valid' : null,
        best = null;
      if (atS == null) {
        for (const d of [from, (from + to) / 2, to]) {
          const x = R.at(d),
            j = judge(s, x.altFt, x.when, marginMin * 60);
          if (j.cls && (!best || (j.cls === 'on' && best.cls !== 'on') || (j.cls === best.cls && j.miss < best.miss))) best = j;
        }
        cls = best?.cls || null;
      }
      if (cls) out.push({
        s,
        fromNm: from,
        toNm: to,
        baseFt: s.baseFt ?? null,
        topFt: s.topFt ?? null,
        cls,
        reason: best?.reason || null
      });
    }
  }
  return out.sort((x, y) => x.fromNm - y.fromNm);
}

/** Les familles qu'une lecture n'a pas eues (liste fermée : 'isigmet', 'airsigmet' ; tout autre mot est ignoré). */
export const missingOf = list => (Array.isArray(list) ? list : []).filter(k => Object.hasOwn(TX.missing, k));

/** Les phrases d'une lecture partielle, une par famille manquante (la carte de Carburant et les coupes de la Carte disent les mêmes). */
export const missingLines = (tt, list) => missingOf(list).map(k => tt(TX.missing[k]));

/** Les lignes d'état d'une lecture, LA règle à un seul endroit (la carte et le brief du vol la lisent ; les coupes de la Carte lisent `missing`
 *  à part et ne disent jamais « rien sur la route ») :
 *  st = { missing (familles demandées sans réponse), skipped (SIGMET reçus que le lecteur du cadre a écartés), usUnread (le vol touche les
 *  États-Unis, leur famille n'a pas été demandée) } → [{ kind: 'missing' | 'skipped' (avertissement : la lecture est partielle, la tête perd son
 *  OK vert, le brief en fait un point d'attention) | 'usUnread' (encre ordinaire : le bouton les lit), text }]. JAMAIS les deux lignes des
 *  États-Unis : demandés sans réponse, l'avertissement seul. Zéro écarté : aucune ligne. */
export function sigmetLines(tt, st) {
  const miss = missingOf(st?.missing),
    skip = Number.isSafeInteger(+st?.skipped) && +st.skipped > 0 ? +st.skipped : 0;
  return [...miss.map(k => ({
    kind: 'missing',
    text: tt(TX.missing[k])
  })), ...(skip ? [{
    kind: 'skipped',
    text: tt(skip === 1 ? TX.skippedOne : TX.skippedMany, {
      n: skip
    })
  }] : []), ...(st?.usUnread && !miss.includes('airsigmet') ? [{
    kind: 'usUnread',
    text: tt(TX.usUnread)
  }] : [])];
}

/** Le mot de l'aléa (une classe fermée du lecteur) : [fr, en, de, es]. */
export const hazardWord = cls => TX.hz[cls] || TX.hz.other;

/** Les niveaux : ceux du message, sinon bâtis de la base et du sommet (en pieds : le flux ne dit pas niveau de vol ou altitude) ; '' sans niveau.
 *  Une seule borne : « jusqu'à 35 000 ft », « à partir de 30 000 ft » (TX.lvUpTo, TX.lvFrom ; jamais un tiret seul). La carte, le brief du vol
 *  (headOf) et la bulle des coupes de la Carte (sigmet_coupe.js) le lisent : une écriture partout. Les milliers s'écrivent dans la langue de l'écran
 *  (« 35 000 ft », « 35,000 ft », « 35.000 ft » ; l'ergonome, 1er janv. 2027 : plus le français partout), la langue lue de `tt` lui-même. */
export function levelsOf(s, tt) {
  if (s.levelText) return s.levelText;
  const lang = tt(['fr', 'en', 'de', 'es']),
    f = v => Math.round(v).toLocaleString(lang).replace(/\u202f|\u00a0/g, ' ') + ' ft',
    b = s.baseFt == null ? '' : s.baseFt === 0 ? 'SFC' : f(s.baseFt),
    t = s.topFt == null ? '' : f(s.topFt);
  if (!b && !t) return '';
  return b && t ? `${b}–${t}` : t ? tt(TX.lvUpTo, {
    t
  }) : tt(TX.lvFrom, {
    b
  });
}

/** Le libellé de l'aléa d'un SIGMET (une phrase de la table TX.ph pour le couple classe / qualificatif ; sinon le mot de l'aléa et le code du
 *  qualificatif reçu entre parenthèses ; « avec grêle » quand l'aléa dit la grêle). « SIGMET » comme qualificatif est le nom du message : rien à dire. */
export function phraseOf(tt, s) {
  const q = String(s.qualifier || '').trim(),
    row = TX.ph[s.hazardClass]?.[q.toUpperCase()],
    hail = /GR$/.test(String(s.hazard || '').toUpperCase());
  return [tt(row || hazardWord(s.hazardClass)), hail ? tt(TX.hail) : '', s.hazardClass === 'other' && s.hazard ? `(${s.hazard})` : '',
    !row && q && q.toUpperCase() !== 'SIGMET' ? `(${q})` : ''
  ].filter(Boolean).join(' ');
}

/** Les têtes des identifiants OACI américains (terrains et FIR) : K (États-Unis), PA (Alaska), PH (Hawaï), TJ (Porto Rico), PG (Guam,
 *  Mariannes), TI (îles Vierges). Valeur de départ, NON vérifiée contre la documentation du flux. */
export const US_HEADS = /^(K|PA|PH|TJ|PG|TI)/i;

/** LE test « le vol touche les États-Unis » (ergonome, 24 déc. 2026) : vrai si un terrain du vol est américain (ids : départ, arrivée,
 *  dégagements) OU si une FIR américaine est traversée (firs : les codes des FIR de la route, aerodb.firsAlong ; null ou vide : inconnues, la
 *  décision se prend sur les terrains seuls, rien n'est deviné). Le Carburant et la coupe de la Carte importent cette fonction, personne n'en
 *  écrit une seconde ; le cadre ne lit airsigmet que demandé (option families). */
export const touchesUs = (ids, firs = null) => [...(ids || []), ...(Array.isArray(firs) ? firs : [])].some(id => US_HEADS.test(String(id ||
  '').trim()));

/** Une lecture de SIGMET est due quand la dernière lecture réussie (ms, null : aucune) a plus de FRESH_MIN minutes : l'hôte n'est jamais
 *  interrogé plus souvent, quelle que soit la réserve du cadre. */
export const readDue = (lastMs, nowMs) => !(lastMs > 0) || nowMs - lastMs >= FRESH_MIN * 60000;

/** La validité d'un SIGMET, dite pour un passage (whenS, secondes UTC ; null : inconnu) : « valable 20:10Z–21:10Z » quand le début, la fin et
 *  le passage tombent le même jour UTC ; sinon le jour devant CHAQUE heure, dans l'écriture du cadre (fmtDayZ) : « valable 28/12 20:10Z –
 *  29/12 21:10Z » (ergonome, 28 déc. 2026 : sans le jour, un SIGMET qui passe minuit se lit fini avant le passage). La carte, le brief et la
 *  coupe de la Carte disent la validité par cette fonction. */
export function validOf(tt, s, whenS = null) {
  const day = x => Math.floor(x / 86400),
    same = day(s.fromS) === day(s.toS) && (!Number.isFinite(whenS) || whenS === null || day(whenS) === day(s.fromS)),
    f = x => same ? hhmmZ(x) : fmtDayZ(new Date(x * 1000).toISOString());
  return tt(same ? TX.valid : TX.validDays, {
    a: f(s.fromS),
    b: f(s.toS)
  });
}

/** La phrase de verdict d'un SIGMET « sur la route » (it : un élément de classify) : « Sur votre route, à votre niveau et à votre heure. » ;
 *  sans « à votre niveau » quand rien ne permet de l'affirmer — le SIGMET ne donne pas ses niveaux, ou le vol n'a pas d'altitude à cet endroit
 *  (ergonome, 28 déc. 2026). Le classement prudent « sur la route » ne change pas. */
export const onSayOf = (tt, it) => tt(levelsOf(it.s, tt) && it.altFt != null ? TX.on : TX.onNoLevels);

/** La ligne d'un SIGMET du vol (it : un élément de classify) : aléa (phrase), niveaux, « de a à b après le départ, vers hh:mmZ ».
 *  La carte et le brief du vol disent la même. h : { tt, distTxt }. */
export function headOf(h, it) {
  const s = it.s,
    tt = h.tt,
    lv = levelsOf(s, tt);
  return [phraseOf(tt, s), lv || tt(TX.noLevels), it.fromNm != null ? tt(TX.span, {
    a: h.distTxt(it.fromNm),
    b: h.distTxt(it.toNm),
    t: hhmmZ(it.whenS)
  }) : ''].filter(Boolean).join(' · ');
}

/** Le HTML d'un SIGMET : la ligne, la ligne discrète (FIR, validité, mouvement), la raison ou la phrase, le message brut replié. */
function itemHtml(h, it, mode) {
  const {
    tt,
    esc
  } = h, s = it.s,
    head = headOf(h, it),
    move = s.moveSpd === 0 ? tt(TX.still) : s.moveSpd > 0 && s.moveDir != null ? tt(TX.moves, {
      d: String(Math.round(s.moveDir)).padStart(3, '0'),
      s: Math.round(s.moveSpd)
    }) : '',
    chg = s.change === 'INTSF' ? tt(TX.intsf) : s.change === 'WKN' ? tt(TX.wkn) : s.change === 'NC' ? tt(TX.nc) : '',
    sub = [s.firName || s.icaoId, validOf(tt, s, it.whenS), move, chg].filter(Boolean).join(' · '),
    // « on » : le style d'avertissement et sa phrase (jamais la couleur seule) ; « near » : discret, avec sa raison ; « off » : discret, ce
    // qui manque quand la route le traverse (le niveau puis l'heure, les mêmes phrases que « near »), sinon « Hors de votre route. »
    offWhy = mode === 'off' ? (it.fromNm != null && it.why?.length ? it.why : null) : null,
    why = mode === 'near' ? `<p class="f-muted" data-sigreason="${esc(it.reason)}">${esc(tt(TX[it.reason]))}</p>` : mode === 'on' ?
    `<p class="f-warn">${esc(onSayOf(tt, it))}</p>` : offWhy ?
    `<p class="f-muted" data-sigoffwhy="${esc(offWhy.join(' '))}">${esc(offWhy.map(k => tt(TX[k])).join(' '))}</p>` : mode === 'off' ?
    `<p class="f-muted" data-sigoffnever>${esc(tt(TX.offNever))}</p>` : '';
  return `<div class="fu-wx" data-sigitem data-cls="${mode}"><div class="f-row"><b>${esc(head)}</b></div>
    <p class="f-muted">${esc(sub)}</p>${why}
    ${h.fold({ title: tt(TX.raw), body: `<pre>${esc(s.raw || '')}</pre>` })}</div>`;
}

/** SOG-1003 lot 1 : les FIR des SIGMET sans zone, par leur nom (sinon leur code), chacune une fois, trois au plus puis « et {k} autres ». Le texte
 *  est échappé par l'appelant, comme toute la ligne. */
export function firsOf(tt, list) {
  const names = [...new Set((list || []).map(s => String(s?.firName || String(s?.firId || s?.icaoId || '').toUpperCase()).trim()).filter(
      Boolean))].sort((x, y) => x.localeCompare(y)),
    l = names.slice(0, 3).join(', ');
  return names.length > 3 ? tt(TX.firsMore, {
    l,
    k: names.length - 3
  }) : l;
}

/** SOG-1003 lot 3 : le contenu du pli « {o} que votre vol ne rencontre pas » (res : classify), écrit au dessin ou à l'ouverture du pli. */
export const offHtml = (h, res) => (res?.off || []).map(x => itemHtml(h, x, 'off')).join('');

// SOG-1028 (l'ergonome, 01/01/2027, sur le mot de l'utilisateur) : le temps significatif prévu est un LIEN que le pilote ouvre lui-même, jamais une lecture de la suite.
// La seconde ligne dit ce que la page montre et ce que son éditeur en dit lui-même (« not designed for, and should not be used as, briefing charts ») : le lien ne s'appelle jamais « carte de briefing ».
/** L'entrée du catalogue des sources (frame/aerodb/catalogue.js) qui porte l'adresse du lien : aucune adresse dans ce module. */
export const SIGWX_SOURCE = 'awc_sigwx';
export const SIGWX_TX = {
  link: [`Temps significatif prévu${NN}: carte de la NOAA`, 'Forecast significant weather: NOAA map', 'Vorhergesagtes signifikantes Wetter: Karte der NOAA',
    'Tiempo significativo previsto: mapa de la NOAA'
  ],
  say: [
    'Jets, turbulence, givrage et cumulonimbus, de 6 à 48\u202fh. La NOAA précise qu\u2019elle ne remplace pas les cartes du dossier de vol.',
    'Jets, turbulence, icing and cumulonimbus, 6 to 48\u00a0h ahead. NOAA states that it does not replace briefing charts.',
    'Jetstreams, Turbulenz, Vereisung und Cumulonimben, 6 bis 48\u00a0h voraus. Die NOAA weist darauf hin, dass sie die Karten der Flugunterlagen nicht ersetzt.',
    'Chorros, turbulencia, engelamiento y cumulonimbos, de 6 a 48\u00a0h. La NOAA precisa que no sustituye a los mapas de la documentación de vuelo.'
  ]
};
/** Le lien « temps significatif prévu » sous la carte des SIGMET : url vient de l'appelant, qui la lit au catalogue des sources (SIGWX_SOURCE) ; une adresse https de 200 caractères au plus, sinon rien n'est dessiné ; nouvel onglet, sans référent ni ouvreur. */
export function sigwxHtml(h, url) {
  try {
    if (typeof url !== 'string' || url.length > 200 || new URL(url).protocol !== 'https:') return '';
  } catch {
    return '';
  }
  return `<p data-sigwx><a href="${h.esc(url)}" target="_blank" rel="noopener noreferrer">${h.esc(h.tt(SIGWX_TX.link))}</a></p><p class="f-muted" data-sigwxsay>${h.esc(h.tt(SIGWX_TX.say))}</p>`;
}

/** La carte « SIGMET » (voir l'en-tête). */
export function cardHtml(h, st) {
  const {
    tt,
    esc
  } = h, p = (cls, text, attrs = '') => `<p class="${cls}"${attrs}>${esc(text)}</p>`;
  if (st.state === 'absent') return ''; // la carte n'existe pas (module.js cache son conteneur)
  if (st.state === 'noroute') return p('f-muted', tt(TX.noRoute), ' data-sigstate="noroute"');
  if (st.state === 'early') return `<p data-sigstate="early">${esc(tt(TX.early, { h: SIGMET_HORIZON_H }))}</p>`;
  if (st.state === 'past') return `<p data-sigstate="past">${esc(tt(TX.past))}</p>`;
  if (st.state === 'reading') return p('f-muted', tt(TX.reading), ' data-sigstate="reading"');
  if (st.state === 'unread') return p('f-muted', tt(TX.unread), ' data-sigstate="unread"');
  if (st.state === 'failed') return p('f-muted', st.fail === true || !st.fail ? tt(TX.failedPlain) : tt(TX.failed, {
    why: st.fail
  }), ' data-sigstate="failed"');
  const res = st.res || {
      items: [],
      undrawn: []
    },
    t = hhmmZ(st.at / 1000),
    lines = sigmetLines(tt, st),
    usUnread = lines.some(l => l.kind === 'usUnread'),
    warn = l => l.kind === 'missing' || l.kind === 'skipped', // une lecture partielle : une famille sans réponse, ou des SIGMET écartés
    fresh = st.nowMs - st.at < FRESH_MIN * 60000 && !lines.some(
      warn), // une lecture partielle n'est jamais dite « rien sur la route » en vert
    on = res.items.filter(x => x.cls === 'on'),
    near = res.items.filter(x => x.cls === 'near'),
    // SOG-1003 lot 1 : n (avec une zone) + m (sans zone, listés) + les écartés (sans zone, hors du vol) refont le total lu ; sinon la source le tait
    m = res.undrawn.length,
    k = on.length + near.length,
    whole = (+res.drawn || 0) + (+res.zoneless || 0) === st.n,
    top = `<p class="f-muted" data-sigsource>${esc(whole ? tt(TX.source, { t, n: st.n }) : tt(TX.sourceBare, { t }))}${h.ageHtml(st.at / 1000)}</p>`;
  let html = (st.fail ? p('f-muted', st.fail === true ? tt(TX.failedPlain) : tt(TX.failed, {
    why: st.fail
  }), ' data-sigstate="failed"') : '') + top;
  html += lines.map(l => warn(l) ? p('f-warn', l.text, l.kind === 'skipped' ? ' data-sigskipped' : ' data-sigmissing') :
    `<p data-sigus>${esc(l.text)}</p>`).join('');
  if (res.noLevel) html += p('f-muted', tt(TX.noLevel), ' data-signolevel');
  // la ligne de tête : les SIGMET avec une zone et ceux sur la route. « Aucun » ne se dit JAMAIS tant que les SIGMET des États-Unis d'un vol qui
  // les touche ne sont pas lus ; le OK vert seulement quand rien n'est sur la route ET qu'aucun SIGMET sans zone ne reste à considérer (m = 0)
  if (k || !usUnread) {
    const say = esc(tt(k ? TX.headOn : TX.headNone, {
      n: +res.drawn || 0,
      k
    }));
    html += !k && !m && fresh ? `<p data-signone data-sighead data-fresh="ok"><span class="f-badge" data-kind="ok">${esc(tt(TX.ok))}</span> ${say}</p>` :
      `<p${k ? '' : ' class="f-muted"'} data-sighead${k ? '' : ` data-signone data-fresh="${fresh ? 'zoneless' : 'old'}"`}>${say}</p>`;
  }
  // sans zone : ceux des FIR que la route traverse viennent EN TÊTE de la liste, en avertissement et dépliés (toute la FIR est à considérer) ;
  // sans FIR connues, repliés, en encre discrète — jamais une coche verte
  const zl = m ? tt(TX.zoneless, {
    m,
    firs: firsOf(tt, res.undrawn)
  }) : '';
  if (m && res.byFir) html += `<div data-sigundrawn data-open><p class="f-warn" data-sigzoneless>${esc(zl)}</p><p class="f-muted">${esc(tt(TX.undrawnFirHint))}</p>` +
    res.undrawn.map(s => itemHtml(h, {
      s,
      fromNm: null
    }, 'undrawn')).join('') + '</div>';
  html += on.map(x => itemHtml(h, x, 'on')).join('') + near.map(x => itemHtml(h, x, 'near')).join('');
  if (m && !res.byFir) html += h.fold({
    attrs: {
      'data-sigundrawn': true
    },
    key: 'sigundrawn',
    title: zl,
    body: res.undrawn.map(s => itemHtml(h, {
      s,
      fromNm: null
    }, 'undrawn')).join('')
  });
  // SOG-1003 lot 3 : les SIGMET avec une zone comptés dans la tête et qui ne concernent pas le vol ont leur ligne, repliée, en dernier.
  // h.lazy (Carburant) : le contenu du pli n'est écrit qu'ouvert (h.isOpen, ou offHtml à l'ouverture : sigmet_ctl.js) ; des centaines de
  // SIGMET du monde ne se redessinent pas à chaque changement de route, de niveau ou d'heure (la remarque de Sécurisation, 1er janv. 2027)
  const off = res.off || [],
    offOpen = !!h.isOpen?.('sigoff');
  if (off.length) html += h.fold({
    attrs: {
      'data-sigoff': true
    },
    key: 'sigoff',
    open: offOpen,
    title: tt(TX.off, {
      o: off.length
    }),
    body: offOpen || !h.lazy ? offHtml(h, res) : ''
  });
  return html;
}
