// SOG-0532 (3), SOG-0531 — les raisons du moteur de route composées dans la langue de l'écran, depuis { code, values } (contrat :
// frame/aerodb/INTEGRATION.md « three verdicts », « what the check could NOT verify » ; mots de l'ergonome du 20/11). Pur : ni page,
// ni réseau, ni stockage.
//
// Règles de l'ergonome : chaque ligne commence par l'ENDROIT de la route (tronçon, point, terrain), la référence à la fin entre
// parenthèses ; ni feuille ni ligne du classeur ; le mot du verdict n'est pas répété dans les lignes (le titre du groupe le dit) ; les
// nombres au format de la langue ; hors du français, un `text` du moteur montré faute de code est précédé de « texte du moteur, en
// français : ».
//
// API :
//   ROWS : les textes, en quatre langues [fr, en, de, es] (les marques « (s) » accordées par le cadre, frame/lib/plural.js).
//   compose(reason, t, lang, ctx) → la phrase ; `reason` = { code, values, text } borné par route_engine.js (reasonsOf) ; `t(row, vars)`
//     traduit et accorde (ctx.t) ; ctx = { fl, states, zones } (le niveau de l'itinéraire, pour no_conforming_route ; la table des
//     préfixes OACI et la liste des zones d'aerodb, pour les noms d'État). Une valeur requise absente, un
//     code inconnu ou `other` : le `text` du moteur (avec la mention de langue hors du français) ; '' sans rien.
// Les valeurs sont posées telles quelles : l'appelant écrit la phrase par textContent ou esc, jamais en HTML.

import {
  airacOf
} from '../../frame/lib/fms.js'; // SOG-0695 : le numéro du cycle AIRAC, la règle de la suite

export const ROWS = {
  // les titres des groupes (le plus grave : enfreint > non vérifiable > aucune infraction trouvée)
  // SOG-0552 : une fois, au-dessus de la liste des routes (l'ergonome, 23/11)
  onlyEurocontrol: ['Seul Eurocontrol valide un plan.', 'Only Eurocontrol validates a plan.', 'Nur Eurocontrol validiert einen Plan.',
    'Solo Eurocontrol valida un plan.'
  ],
  groupViolates: ['Règles connues enfreintes', 'Known rules broken', 'Verletzte bekannte Regeln', 'Reglas conocidas infringidas'],
  // SOG-0530 (l'ergonome, 21/11) : le groupe du niveau de croisière, après « Non vérifiable », jamais le verdict ; {n} ne compte que
  // les niveaux hors règle ; sans eux, le titre sans compte (jamais « 0 avertissement »)
  groupLevel: ['Niveau de croisière : {n} avertissement(s)', 'Cruising level: {n} warning(s)', 'Reiseflugfläche: {n} Warnung(en)',
    'Nivel de crucero: {n} aviso(s)'
  ],
  groupLevel0: ['Niveau de croisière', 'Cruising level', 'Reiseflugfläche', 'Nivel de crucero'],
  // l'endroit d'abord, pas de mot de verdict, toujours les degrés (un seul modèle sous et au-dessus du FL195), zéros de tête gardés
  level_semicircular: ['{from} → {to}, route au {track}° : un niveau {parity} est attendu — {fls}',
    '{from} → {to}, track {track}°: an {parity} level is expected — {fls}',
    '{from} → {to}, Kurs {track}°: eine {parity} Flugfläche wird erwartet — {fls}',
    '{from} → {to}, rumbo {track}°: se espera un nivel {parity} — {fls}'
  ],
  airway_published_series: ['{from} → {to}, {via}, FL{fl} : un niveau {series} est publié dans ce sens',
    '{from} → {to}, {via}, FL{fl}: an {series} level is published in this direction',
    '{from} → {to}, {via}, FL{fl}: eine {series} Flugfläche ist in dieser Richtung veröffentlicht',
    '{from} → {to}, {via}, FL{fl}: se publica un nivel {series} en este sentido'
  ],
  airway_direction_metadata: ['{from} → {to}, {via} : restrictions par sens illisibles',
    '{from} → {to}, {via}: unreadable restrictions by direction', '{from} → {to}, {via}: Richtungsbeschränkungen nicht lesbar',
    '{from} → {to}, {via}: restricciones por sentido ilegibles'
  ],
  airway_series_unread: ['{from} → {to}, {via}, FL{fl} : niveaux publiés par sens non interprétés',
    '{from} → {to}, {via}, FL{fl}: levels published by direction not interpreted',
    '{from} → {to}, {via}, FL{fl}: pro Richtung veröffentlichte Flugflächen nicht ausgewertet',
    '{from} → {to}, {via}, FL{fl}: niveles publicados por sentido no interpretados'
  ],
  levelOdd: ['impair', 'odd', 'ungerade', 'impar'],
  levelEven: ['pair', 'even', 'gerade', 'par'],
  levelOr: ['{a} ou {b}', '{a} or {b}', '{a} oder {b}', '{a} o {b}'],
  level_rule_near_limit: ['{from} → {to}, route au {track}° : trop près de {limit}° pour dire si le FL{fl} convient',
    '{from} → {to}, track {track}°: too close to {limit}° to tell whether FL{fl} fits',
    '{from} → {to}, Kurs {track}°: zu nah an {limit}°, um zu sagen, ob FL{fl} passt',
    '{from} → {to}, rumbo {track}°: demasiado cerca de {limit}° para saber si el FL{fl} conviene'
  ],
  level_rule_no_variation: ['{from} → {to} : déclinaison magnétique inconnue', '{from} → {to}: magnetic declination unknown',
    '{from} → {to}: Ortsmissweisung unbekannt', '{from} → {to}: declinación magnética desconocida'
  ],
  // la note hors compte, sous le groupe ou seule : la route sort de France, ou le tableau n'est pas lu
  levelAbroad: ['Règle semi-circulaire : vérifiée en France seulement.', 'Semicircular rule: checked in France only.',
    'Halbkreisregel: nur in Frankreich geprüft.', 'Regla semicircular: verificada solo en Francia.'
  ],
  levelTableMissing: ['Règle semi-circulaire : tableau de la France non lu — mettre les données à jour.',
    'Semicircular rule: table of France not read — update the data.',
    'Halbkreisregel: Tabelle Frankreichs nicht gelesen — Daten aktualisieren.',
    'Regla semicircular: tabla de Francia no leída — actualizar los datos.'
  ],
  // la marque courte d'un niveau hors règle (la ligne de la route, la phrase d'« Auto »)
  levelOutside: ['hors règle semi-circulaire', 'outside the semicircular rule', 'außerhalb der Halbkreisregel',
    'fuera de la regla semicircular'
  ],
  groupUnverifiable: ['Non vérifiable : {n} point(s)', 'Cannot be verified: {n} point(s)', 'Nicht prüfbar: {n} Punkt(e)',
    'No verificable: {n} punto(s)'
  ],
  // rad_unread (lot 2 d'AeroDB ; mots décidés par l'ergonome le 20/11) : une ligne par État dont des règles portent sur la route ; la
  // ligne EST le bouton qui ouvre sa liste
  // SOG-0539 (l'ergonome) : la ligne d'un terrain du vol sous « Non vérifiable » — le verbe accordé (deux lignes : une règle, plusieurs)
  terrainRules: ['{ad} : {n} règles du RAD citent ce terrain et un espace que nous ne lisons pas',
    '{ad}: {n} RAD rules name this aerodrome and an airspace we do not read',
    '{ad}: {n} RAD-Regeln nennen diesen Flugplatz und einen Luftraum, den wir nicht lesen',
    '{ad}: {n} reglas del RAD citan este aeródromo y un espacio que no leemos'
  ],
  terrainRules1: ['{ad} : {n} règle du RAD cite ce terrain et un espace que nous ne lisons pas',
    '{ad}: {n} RAD rule names this aerodrome and an airspace we do not read',
    '{ad}: {n} RAD-Regel nennt diesen Flugplatz und einen Luftraum, den wir nicht lesen',
    '{ad}: {n} regla del RAD cita este aeródromo y un espacio que no leemos'
  ],
  // SOG-0556 (l'ergonome) : « concernent » (plus de « portent sur ») ; le verbe accordé — une ligne pour une règle, une pour plusieurs
  rad_unread: ['{zone} : {n} règles du RAD concernent cette route', '{zone}: {n} RAD rules apply to this route',
    '{zone}: {n} RAD-Regeln betreffen diese Route', '{zone}: {n} reglas del RAD se aplican a esta ruta'
  ],
  rad_unread1: ['{zone} : {n} règle du RAD concerne cette route', '{zone}: {n} RAD rule applies to this route',
    '{zone}: {n} RAD-Regel betrifft diese Route', '{zone}: {n} regla del RAD se aplica a esta ruta'
  ],
  // SOG-0669 (AeroDB) : une voie dont la base n'a pas le sens dans un État — l'État d'abord, comme les lignes du RAD (SOG-0556)
  direction_unknown: ['{zone} : sens de {via} inconnu.', '{zone}: direction of {via} unknown.', '{zone}: Richtung von {via} unbekannt.',
    '{zone}: sentido de {via} desconocido.'
  ],
  direction_unknown_more: ['et {n} autres voies au sens inconnu', 'and {n} other airways of unknown direction',
    'und {n} weitere Luftstraßen mit unbekannter Richtung', 'y {n} aerovías más de sentido desconocido'
  ],
  direction_unknown_more1: ['et 1 autre voie au sens inconnu', 'and 1 other airway of unknown direction',
    'und 1 weitere Luftstraße mit unbekannter Richtung', 'y 1 aerovía más de sentido desconocido'
  ],
  // les règles qui visent un espace aérien entier : UNE ligne, hors compte, sans nombre (SOG-0538 : le moteur compte des États que la
  // route ne traverse pas) ; SOG-0552 (l'ergonome, 23/11) : toujours sous « Aucune infraction trouvée », jamais deux fois ; sous
  // « non vérifiable » et « enfreint » quand la route en croise
  spacesOnly: ['Les règles du RAD qui visent un espace aérien entier ne sont pas examinées.',
    'The RAD rules that target a whole airspace are not examined.',
    'Die RAD-Regeln, die einen ganzen Luftraum betreffen, werden nicht geprüft.',
    'Las reglas del RAD que se aplican a un espacio aéreo entero no se examinan.'
  ],
  // une règle de la liste : l'endroit d'abord, la référence à la fin ; sans endroit : la référence d'abord
  ruleLine: ['{target} — {why} ({id})', '{target} — {why} ({id})', '{target} — {why} ({id})', '{target} — {why} ({id})'],
  ruleLine0: ['{id} — {why}', '{id} — {why}', '{id} — {why}', '{id} — {why}'],
  unread_zone_state: ['dépend de l’activité d’une zone — à vérifier le jour du vol',
    'depends on the activity of an area — to check on the day of the flight',
    'hängt von der Aktivität eines Gebiets ab — am Flugtag zu prüfen',
    'depende de la actividad de una zona — a comprobar el día del vuelo'
  ],
  unread_schedule: ['horaire que nous ne savons pas lire', 'schedule we cannot read', 'Zeitplan, den wir nicht lesen können',
    'horario que no sabemos leer'
  ],
  unread_level_along_points: ['niveau imposé sur plusieurs points de suite', 'level imposed over several points in a row',
    'vorgeschriebene Flugfläche über mehrere aufeinanderfolgende Punkte', 'nivel impuesto en varios puntos seguidos'
  ],
  unread_aircraft: ['dépend du type d’aéronef ou de son équipement', 'depends on the aircraft type or its equipment',
    'hängt vom Luftfahrzeugmuster oder seiner Ausrüstung ab', 'depende del tipo de aeronave o de su equipo'
  ],
  unread_space_unread: ['passage dans un espace absent de la base', 'passage in an airspace missing from the base',
    'Durchflug eines Luftraums, der in der Basis fehlt', 'paso por un espacio ausente de la base'
  ],
  unread_unread: ['règle que nous ne savons pas lire', 'rule we cannot read', 'Regel, die wir nicht lesen können',
    'regla que no sabemos leer'
  ],
  more: ['et {n} autre(s)', 'and {n} other(s)', 'und {n} weitere', 'y {n} otro(s)'],
  engineFr: ['', 'engine text, in French:', 'Text der Routenberechnung, auf Französisch:', 'texto del motor, en francés:'],
  // 1, 2 : le RAD ; {target} = l'élément de la route qui a déclenché la règle (sans lui : la phrase sans endroit)
  // SOG-0788 (G, l'ergonome, 03/12) : les quatre constats de la route libre (tools/route_engine/fra.py), l'endroit d'abord ; {parity} =
  // levelOdd / levelEven ; la référence (les points FRA d'Eurocontrol) à la fin
  fra_entry_orientation: [
    '{point}, entrée de la route libre {area}, FL{fl} : cette entrée n’est ouverte qu’à un niveau {parity} (points FRA d’Eurocontrol)',
    '{point}, entry of free route area {area}, FL{fl}: this entry is open at an {parity} level only (Eurocontrol FRA points)',
    '{point}, Einflug in das Gebiet freier Streckenführung {area}, FL{fl}: dieser Einflug ist nur offen, wenn die Flugfläche {parity} ist (FRA-Punkte von Eurocontrol)',
    '{point}, entrada del área de ruta libre {area}, FL{fl}: esta entrada solo está abierta a un nivel {parity} (puntos FRA de Eurocontrol)'
  ],
  fra_exit_orientation: [
    '{point}, sortie de la route libre {area}, FL{fl} : cette sortie n’est ouverte qu’à un niveau {parity} (points FRA d’Eurocontrol)',
    '{point}, exit of free route area {area}, FL{fl}: this exit is open at an {parity} level only (Eurocontrol FRA points)',
    '{point}, Ausflug aus dem Gebiet freier Streckenführung {area}, FL{fl}: dieser Ausflug ist nur offen, wenn die Flugfläche {parity} ist (FRA-Punkte von Eurocontrol)',
    '{point}, salida del área de ruta libre {area}, FL{fl}: esta salida solo está abierta a un nivel {parity} (puntos FRA de Eurocontrol)'
  ],
  fra_exit_band: [
    '{point}, sortie de la route libre {area}, FL{fl} : cette sortie n’existe qu’entre FL{lower_fl} et FL{upper_fl} (points FRA d’Eurocontrol)',
    '{point}, exit of free route area {area}, FL{fl}: this exit exists between FL{lower_fl} and FL{upper_fl} only (Eurocontrol FRA points)',
    '{point}, Ausflug aus dem Gebiet freier Streckenführung {area}, FL{fl}: diesen Ausflug gibt es nur zwischen FL{lower_fl} und FL{upper_fl} (FRA-Punkte von Eurocontrol)',
    '{point}, salida del área de ruta libre {area}, FL{fl}: esta salida solo existe entre FL{lower_fl} y FL{upper_fl} (puntos FRA de Eurocontrol)'
  ],
  fra_exit_role: [
    '{point} : la route quitte la route libre {area} par un point qui n’en est pas une sortie publiée (points FRA d’Eurocontrol)',
    '{point}: the route leaves free route area {area} at a point that is not a published exit (Eurocontrol FRA points)',
    '{point}: die Route verlässt das Gebiet freier Streckenführung {area} an einem Punkt, der kein veröffentlichter Ausflugpunkt ist (FRA-Punkte von Eurocontrol)',
    '{point}: la ruta sale del área de ruta libre {area} por un punto que no es una salida publicada (puntos FRA de Eurocontrol)'
  ],
  rad_block: ['{target} : route interdite par le RAD ({id})', '{target}: route prohibited by the RAD ({id})',
    '{target}: Route durch das RAD verboten ({id})', '{target}: ruta prohibida por el RAD ({id})'
  ],
  rad_block0: ['Route interdite par le RAD ({id})', 'Route prohibited by the RAD ({id})', 'Route durch das RAD verboten ({id})',
    'Ruta prohibida por el RAD ({id})'
  ],
  rad_rule: ['{target} : règle du RAD non respectée ({id})', '{target}: RAD rule not met ({id})',
    '{target}: RAD-Regel nicht eingehalten ({id})',
    '{target}: regla del RAD no respetada ({id})'
  ],
  rad_rule0: ['Règle du RAD non respectée ({id})', 'RAD rule not met ({id})', 'RAD-Regel nicht eingehalten ({id})',
    'Regla del RAD no respetada ({id})'
  ],
  // 3, 7 : le raccord direct d'un terrain (la tête commune), puis la limite ou la raison
  connDep: ['Départ de {ad} : direct de {nm} NM jusqu’à {point}', 'Departure from {ad}: direct of {nm} NM to {point}',
    'Abflug von {ad}: Direktstrecke von {nm} NM bis {point}', 'Salida de {ad}: directo de {nm} NM hasta {point}'
  ],
  connDep0: ['Départ de {ad} : direct de {nm} NM', 'Departure from {ad}: direct of {nm} NM', 'Abflug von {ad}: Direktstrecke von {nm} NM',
    'Salida de {ad}: directo de {nm} NM'
  ],
  connArr: ['Arrivée à {ad} : direct de {nm} NM depuis {point}', 'Arrival at {ad}: direct of {nm} NM from {point}',
    'Ankunft in {ad}: Direktstrecke von {nm} NM ab {point}', 'Llegada a {ad}: directo de {nm} NM desde {point}'
  ],
  connArr0: ['Arrivée à {ad} : direct de {nm} NM', 'Arrival at {ad}: direct of {nm} NM', 'Ankunft in {ad}: Direktstrecke von {nm} NM',
    'Llegada a {ad}: directo de {nm} NM'
  ],
  limitTail: [', limite {lim} NM (RAD {rule})', ', limit {lim} NM (RAD {rule})', ', Grenze {lim} NM (RAD {rule})',
    ', límite {lim} NM (RAD {rule})'
  ],
  lim0Dep: ['Départ de {ad} : la route doit commencer au dernier point d’une SID (RAD {rule})',
    'Departure from {ad}: the route must start at the last point of a SID (RAD {rule})',
    'Abflug von {ad}: die Route muss am letzten Punkt einer SID beginnen (RAD {rule})',
    'Salida de {ad}: la ruta debe empezar en el último punto de una SID (RAD {rule})'
  ],
  lim0Arr: ['Arrivée à {ad} : la route doit finir au premier point d’une STAR (RAD {rule})',
    'Arrival at {ad}: the route must end at the first point of a STAR (RAD {rule})',
    'Ankunft in {ad}: die Route muss am ersten Punkt einer STAR enden (RAD {rule})',
    'Llegada a {ad}: la ruta debe terminar en el primer punto de una STAR (RAD {rule})'
  ],
  lim0Tail: [' ; {point} est à {nm} NM en direct', '; {point} is {nm} NM direct', '; {point} liegt {nm} NM direkt entfernt',
    '; {point} está a {nm} NM en directo'
  ],
  noNetwork: [' — aucun réseau de cet État dans la base', ' — no network of this State in the base',
    ' — kein Netz dieses Staates in der Basis',
    ' — ninguna red de este Estado en la base'
  ],
  why_no_limit: ['limite du RAD non lue pour ce terrain', 'RAD limit not read for this aerodrome',
    'RAD-Grenze für diesen Flugplatz nicht gelesen',
    'límite del RAD no leído para este aeródromo'
  ],
  why_conditional: ['la limite du RAD dépend du niveau ou de l’heure ({rule})', 'the RAD limit depends on the level or the time ({rule})',
    'die RAD-Grenze hängt von der Flugfläche oder der Uhrzeit ab ({rule})', 'el límite del RAD depende del nivel o de la hora ({rule})'
  ],
  why_no_procedure_read: ['le RAD impose une {proc} ({rule}), et aucune n’est dans la base pour ce terrain',
    'the RAD requires a {proc} ({rule}), and none is in the base for this aerodrome',
    'das RAD verlangt eine {proc} ({rule}), und keine ist für diesen Flugplatz in der Basis',
    'el RAD exige una {proc} ({rule}), y ninguna está en la base para este aeródromo'
  ],
  why_no_network_no_limit: ['aucun réseau de cet État dans la base', 'no network of this State in the base',
    'kein Netz dieses Staates in der Basis',
    'ninguna red de este Estado en la base'
  ],
  // 4 : un direct trop long dans un espace (les valeurs demandées à AeroDB ; sans elles, le texte du moteur)
  space_dct_limit: ['{from}–{to} : direct de {nm} NM, limite {lim} NM dans {space}',
    '{from}–{to}: direct of {nm} NM, limit {lim} NM in {space}',
    '{from}–{to}: Direktstrecke von {nm} NM, Grenze {lim} NM in {space}', '{from}–{to}: directo de {nm} NM, límite {lim} NM en {space}'
  ],
  // AeroDB « composition » (2cf63220d) : l'espace d'une limite de direct qui en exclut d'autres, « LFFFACC hors LFFRAC et LFFRASW » —
  // dans les quatre langues, comme la phrase qui le porte (une seule langue par écran)
  spaceExcept: ['{space} hors {list}', '{space} except {list}', '{space} außer {list}', '{space} salvo {list}'],
  spaceAnd: [' et ', ' and ', ' und ', ' y '],
  // 5 : deux points (les valeurs demandées à AeroDB ; sans elles, le texte du moteur)
  level_yoyo: ['Descente au FL{down} à {downAt}, puis remontée au FL{up} à {upAt} (« yoyo »)',
    'Descent to FL{down} at {downAt}, then climb back to FL{up} at {upAt} (“yoyo”)',
    'Sinkflug auf FL{down} bei {downAt}, dann Steigflug zurück auf FL{up} bei {upAt} („Jo-Jo“)',
    'Descenso al FL{down} en {downAt}, y luego subida al FL{up} en {upAt} («yoyó»)'
  ],
  // 6
  // SOG-0552 (l'ergonome, 23/11) : une phrase toujours vraie, sur la route calculée seule — les verdicts des autres routes disent le reste
  no_conforming_route: ['La route calculée au FL{fl} enfreint {n} règle(s) connue(s).',
    'The computed route at FL{fl} breaks {n} known rule(s).',
    'Die berechnete Route auf FL{fl} verletzt {n} bekannte Regel(n).',
    'La ruta calculada en el FL{fl} infringe {n} regla(s) conocida(s).'
  ],
  no_conforming_route0: ['La route calculée enfreint {n} règle(s) connue(s).', 'The computed route breaks {n} known rule(s).',
    'Die berechnete Route verletzt {n} bekannte Regel(n).', 'La ruta calculada infringe {n} regla(s) conocida(s).'
  ],
  // 8
  // SOG-0695 (l'ergonome, 27/11 ; le fait d'AeroDB : le moteur calcule sur une base périmée et le dit « non vérifiable ») : l'État en
  // tête, sans article (la tournure de « Suisse : sens de N850 inconnu. ») ; plusieurs États sur UNE ligne (mergeStale) ; les voies
  // concernées après la phrase ; français seul (SOG-0680)
  // le cycle par son numéro AIRAC, comme l'écran Données (« Cycle 2612 ») ; sans numéro, la date sans le mot « cycle »
  stale_cycle: ['{zone} : données périmées ({cycle}). Route calculée sur ces données. Voies concernées : {routes}.',
    '{zone}: out-of-date data ({cycle}). Route computed on this data. Airways concerned: {routes}.',
    '{zone}: veraltete Daten ({cycle}). Route auf diesen Daten berechnet. Betroffene Luftstraßen: {routes}.',
    '{zone}: datos desactualizados ({cycle}). Ruta calculada con estos datos. Aerovías afectadas: {routes}.'
  ],
  staleMany: ['{zones} : données périmées. Route calculée sur ces données. Voies concernées : {routes}.',
    '{zones}: out-of-date data. Route computed on this data. Airways concerned: {routes}.',
    '{zones}: veraltete Daten. Route auf diesen Daten berechnet. Betroffene Luftstraßen: {routes}.',
    '{zones}: datos desactualizados. Ruta calculada con estos datos. Aerovías afectadas: {routes}.'
  ],
  staleMany0: ['{zones} : données périmées. Route calculée sur ces données.',
    '{zones}: out-of-date data. Route computed on this data.',
    '{zones}: veraltete Daten. Route auf diesen Daten berechnet.',
    '{zones}: datos desactualizados. Ruta calculada con estos datos.'
  ],
  staleOne: ['{zone} ({cycle})', '{zone} ({cycle})', '{zone} ({cycle})', '{zone} ({cycle})'],
  staleNo: ['cycle {n}', 'cycle {n}', 'Zyklus {n}', 'ciclo {n}'],
  staleDay: ['du {d}', 'of {d}', 'vom {d}', 'del {d}'],
  // SOG-0541 : les routes belges d'un jeu d'un cycle passé, avec le jour du dépôt du jeu (mots de l'ergonome)
  staleBe: ['Routes belges d’un cycle passé (déposées le {date}).', 'Belgian routes of a past cycle (deposited {date}).',
    'Belgische Routen eines vergangenen Zyklus (hinterlegt am {date}).', 'Rutas belgas de un ciclo pasado (depositadas el {date}).'
  ],
  stale_cycle0: ['{zone} : données périmées ({cycle}). Route calculée sur ces données.',
    '{zone}: out-of-date data ({cycle}). Route computed on this data.',
    '{zone}: veraltete Daten ({cycle}). Route auf diesen Daten berechnet.',
    '{zone}: datos desactualizados ({cycle}). Ruta calculada con estos datos.'
  ],
  // 9
  network_gap: ['Aucune voie dans la base entre {from} et {to} : direct de {nm} NM',
    'No airway in the base between {from} and {to}: direct of {nm} NM',
    'Keine Luftstraße in der Basis zwischen {from} und {to}: Direktstrecke von {nm} NM',
    'Ninguna aerovía en la base entre {from} y {to}: directo de {nm} NM'
  ]
};

/** Une valeur présente : une chaîne non vide ou un nombre fini. */
const has = v => (typeof v === 'string' && v !== '') || (typeof v === 'number' && Number.isFinite(v));
/** Une distance en milles nautiques au format de la langue (une décimale au plus : « 48,5 » en français). */
function nmOf(v, lang) {
  try {
    return (+v).toLocaleString(lang, {
      maximumFractionDigits: 1
    });
  } catch {
    return String(Math.round(+v * 10) / 10);
  }
}
/** Un niveau en centaines de pieds, sur trois chiffres. */
const flOf = v => String(Math.round(+v)).padStart(3, '0');
/** SOG-0530 : un angle en degrés entiers de 0 à 359 (sinon faux) ; écrit sur trois chiffres (« 085 », l'ergonome : zéros de tête gardés). */
const degOk = v => Number.isInteger(v) && v >= 0 && v <= 359,
  degOf = v => String(v).padStart(3, '0');
/** Le nom d'une ZONE de la base dans la langue de l'écran (« be » → « Belgique », stale_cycle) : un de ses quatre noms [fr, en, de, es]
 *  de la liste des zones d'aerodb (`zones`, zones() : les noms que Données dit) ; jamais Intl (SOG-0556 : 85 noms d'Intl ne sont pas
 *  ceux de la base, « Congo-Kinshasa », « Myanmar (Birmanie) »… ; « XB » y est « Pseudo-Bidi ») ; une zone hors de la liste, ou sans
 *  nom dans la langue : son code en capitales. Jamais pour un préfixe OACI du RAD (stateName). */
export function zoneName(z, lang, zones) {
  const code = String(z).toUpperCase().slice(0, 8),
    row = (Array.isArray(zones) ? zones : []).find(x => String(x?.id || '').toUpperCase() === code),
    name = Array.isArray(row?.names) ? row.names[['fr', 'en', 'de', 'es'].indexOf(lang)] : null;
  return typeof name === 'string' && name.trim() ? name.trim().slice(0, 80) : code;
}
/** L'espace d'une limite de direct (space_dct_limit) : « X », « X hors Y1 et Y2 » (except), puis « (règle) » (rule) ; sans except ni rule,
 *  l'espace seul — la phrase d'avant (les deux espaces de Londres). Les valeurs sont celles du moteur, bornées (route_engine.js valuesOf). */
function spaceWords(v, t) {
  const ex = (Array.isArray(v.except) ? v.except : []).filter(has).map(String);
  return `${ex.length ? t(ROWS.spaceExcept, {
    space: v.space,
    list: ex.join(t(ROWS.spaceAnd))
  }) : v.space}${has(v.rule) ? ` (${v.rule})` : ''}`;
}
/** SOG-0541 : un jour AAAA-MM-JJ lisible (une entrée non fiable) — année 2000 à 2100, un jour qui existe. */
export function isDay(d) {
  const m = typeof d === 'string' ? /^(\d{4})-(\d{2})-(\d{2})$/.exec(d) : null;
  if (!m || +m[1] < 2000 || +m[1] > 2100) return false;
  const x = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
  return x.getUTCMonth() === +m[2] - 1 && x.getUTCDate() === +m[3];
}
/** SOG-0556 : le nom de l'État d'un PRÉFIXE OACI du RAD (« EB » → « Belgique ») d'après la table d'aerodb (EAD_STATES : préfixe →
 *  [fr, en, de, es], passée par l'appelant) — jamais Intl : un préfixe n'est pas un code de pays (EH n'est pas le Sahara occidental, EG
 *  pas l'Égypte, LK pas le Sri Lanka) ; un préfixe hors de la table (YX, NM…) : son code en capitales. */
export function stateName(p, t, names) {
  const code = String(p).toUpperCase(),
    row = names && typeof names === 'object' && Object.hasOwn(names, code) ? names[code] : null;
  return Array.isArray(row) && row.length === 4 && row.every(x => typeof x === 'string' && x) ? t(row) : code;
}
/** Une date ISO (AAAA-MM-JJ) en date courte de l'écran ; la chaîne telle quelle sinon. */
export function dayOf(d, lang) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(d));
  if (!m) return String(d);
  try {
    return new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])).toLocaleDateString(lang, {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      timeZone: 'UTC'
    });
  } catch {
    return String(d);
  }
}
/** La tête commune d'un raccord direct (3, 7) : « Départ de {ad} : direct de {nm} NM jusqu'à {point} » ; null sans terrain, extrémité
 *  ni distance. */
function connHead(v, t, lang) {
  if (!has(v.ad) || !has(v.nm) || !['dep', 'arr'].includes(v.end)) return null;
  const dep = v.end === 'dep',
    row = has(v.point) ? dep ? ROWS.connDep : ROWS.connArr : dep ? ROWS.connDep0 : ROWS.connArr0;
  return t(row, {
    ad: v.ad,
    nm: nmOf(v.nm, lang),
    point: has(v.point) ? v.point : ''
  });
}

/** SOG-0532 lot 2 : une ligne de la liste ouvrable d'un État — « {target} — {raison} ({id}) », sans endroit « {id} — {raison} » ; les
 *  cinq codes d'horaire (schedule_*) disent une seule phrase ; une raison inconnue : « règle que nous ne savons pas lire ». */
export function ruleLine(item, t) {
  const r = String(item?.reason || ''),
    why = t(r.startsWith('schedule_') ? ROWS.unread_schedule : ROWS[`unread_${r}`] || ROWS.unread_unread);
  return item?.target ? t(ROWS.ruleLine, {
    target: item.target,
    why,
    id: String(item?.id || '—')
  }) : t(ROWS.ruleLine0, {
    id: String(item?.id || '—'),
    why
  });
}
/** La phrase d'une raison (voir l'en-tête). */
/** SOG-0695 : le numéro AIRAC (« 2610 ») d'un cycle donné par sa date de début (« 2026-10-01 », un vrai jour) ou déjà par son numéro ;
 *  '' sinon — frame/lib/fms.js airacOf, la règle unique de la suite (celle de l'écran Données). */
function airacNo(c) {
  const s = String(c ?? '').trim();
  if (/^\d{4}$/.test(s)) return s;
  if (!isDay(s)) return ''; // un vrai jour (jamais « 2026-13-45 » ramené au mois suivant)
  const [y, m, d] = s.split('-').map(Number);
  return airacOf(new Date(Date.UTC(y, m - 1, d)));
}
/** La langue d'une phrase de ROWS : celle de l'écran si la rangée a ses quatre langues, sinon le français (une rangée en français seul,
 *  dette SOG-0680) — les noms et les dates qu'elle contient sont dits dans SA langue : une seule langue par phrase (F306, train 19). */
const rowLang = (row, lang) => Array.isArray(row) && row.length === 4 ? lang : 'fr';
/** SOG-0695 (le relais, 27/11) : le cycle dit « cycle 2610 » (le numéro AIRAC) ; sans numéro, un vrai jour « du 01/10/2026 » ; ni l'un ni
 *  l'autre : '' (la ligne rend alors le texte du moteur, jamais une date fausse). */
const cycleWords = (c, t, lang) => (n => n ? t(ROWS.staleNo, {
  n
}) : isDay(c) ? t(ROWS.staleDay, {
  d: dayOf(c, lang)
}) : '')(airacNo(c));

/** Une raison stale_cycle d'un cycle périmé — la ligne belge du jour de dépôt (SOG-0541) mise à part : elle reste la sienne. */
export const isStaleCycle = r => r?.code === 'stale_cycle' && !(String(r.values?.zone).toLowerCase() === 'be' && isDay(r.values
  ?.deposited));
/** SOG-0695 (l'ergonome) : les cycles périmés de plusieurs États d'une même route sur UNE ligne — les raisons stale_cycle réunies en une
 *  (values.zones [{ zone, cycle }], les voies réunies, dans l'ordre), à la place de la première ; la ligne belge du jour de dépôt
 *  (SOG-0541) reste la sienne ; une seule raison : la liste inchangée. */
export function mergeStale(list) {
  const all = Array.isArray(list) ? list : [],
    st = all.filter(isStaleCycle);
  if (st.length < 2) return all;
  const routes = [...new Set(st.flatMap(r => Array.isArray(r.values?.routes) ? r.values.routes : []))],
    one = {
      ...st[0],
      values: {
        zones: st.map(r => ({
          zone: r.values?.zone,
          cycle: r.values?.cycle
        })),
        routes
      }
    };
  return all.filter(r => !st.includes(r) || r === st[0]).map(r => r === st[0] ? one : r);
}

/** SOG-0788 : un texte du moteur montré SANS code (une raison `other`, la `limitation`, un `gap`, la ligne d'un tronçon fautif, une
 *  raison « revue ») : hors du français, précédé de « texte du moteur, en français : » — jamais une phrase française nue dans un écran
 *  d'une autre langue ; '' sans texte. La règle de la liste des règles, une seule fonction pour tout l'écran ; engineMention : la mention
 *  seule ('' en français), pour un texte composé (un domaine et sa raison). `opens` (l'ergonome, 03/12) : la mention OUVRE la ligne,
 *  elle prend une capitale (« Engine text, in French: … ») ; après un « · », faux, elle reste telle qu'écrite (minuscule ; un nom
 *  allemand garde la sienne). */
export const engineMention = (t, lang = 'fr', opens = true) => {
  const m = lang !== 'fr' ? t(ROWS.engineFr) : '';
  return opens && m ? m.charAt(0).toLocaleUpperCase(lang) + m.slice(1) : m;
};
export const engineText = (raw, t, lang = 'fr', opens = true) => {
  const s = String(raw ?? '');
  return s && lang !== 'fr' ? `${engineMention(t, lang, opens)} ${s}` : s;
};

/** SOG-0787 (seconde partie) : les raisons d'un tronçon fautif (`segments[].reasons`, le code et les valeurs MÊMES de `violations`,
 *  AeroDB 1686e1539) dans la carte de son point : la ligne EST la phrase de la liste, rien devant (l'ergonome, 03/12 : ni « A → B (voie) : »,
 *  qui faisait lire le tronçon deux fois) ; sans code, le texte du moteur et sa mention de langue, qui ouvre la ligne ; la sorte (`kind`)
 *  n'est jamais dite. h : les aides de l'écran (tt, lang, states, zones). */
export const segLine = (reasons, h) => (Array.isArray(reasons) ? reasons : []).map(x => compose(x, h.tt, h.lang(), {
  states: h.states(),
  zones: h.zones()
})).filter(Boolean).join(' ; ');

export function compose(reason, t, lang = 'fr', ctx = {}) {
  const c = reason?.code,
    v = reason?.values || {},
    fallback = engineText(reason?.text, t, lang, ctx?.opens !== false); // le texte du moteur, faute de mieux (SOG-0788)
  switch (c) {
    // SOG-0788 (G) : la route libre ; une valeur manque ou sort de sa forme → le texte du moteur et sa mention (jamais une phrase trouée)
    case 'fra_entry_orientation':
    case 'fra_exit_orientation':
    case 'fra_exit_band':
    case 'fra_exit_role': {
      const par = String(v.parity ?? '').toUpperCase(),
        lvl = x => Number.isInteger(x) && x >= 1 && x <= 999;
      if (!has(v.point) || !has(v.area) || c !== 'fra_exit_role' && !lvl(v.fl)) return fallback;
      if (c.endsWith('orientation') && !['ODD', 'EVEN'].includes(par)) return fallback;
      if (c === 'fra_exit_band' && !(lvl(v.lower_fl) && lvl(v.upper_fl))) return fallback;
      return t(ROWS[c], {
        point: v.point,
        area: v.area,
        fl: lvl(v.fl) ? flOf(v.fl) : '',
        parity: par ? t(par === 'ODD' ? ROWS.levelOdd : ROWS.levelEven) : '',
        lower_fl: lvl(v.lower_fl) ? flOf(v.lower_fl) : '',
        upper_fl: lvl(v.upper_fl) ? flOf(v.upper_fl) : ''
      });
    }
    case 'rad_block':
    case 'rad_rule':
      if (!has(v.id)) return fallback;
      return has(v.target) ? t(ROWS[c], {
        target: v.target,
        id: v.id
      }) : t(ROWS[`${c}0`], {
        id: v.id
      });
    case 'connector_limit': {
      if (!has(v.rule) || !has(v.limit_nm) || !has(v.ad) || !['dep', 'arr'].includes(v.end) || !has(v.nm)) return fallback;
      const tail = v.no_network === true ? t(ROWS.noNetwork) : '';
      if (+v.limit_nm === 0) return t(v.end === 'dep' ? ROWS.lim0Dep : ROWS.lim0Arr, {
        ad: v.ad,
        rule: v.rule
      }) + (has(v.point) ? t(ROWS.lim0Tail, {
        point: v.point,
        nm: nmOf(v.nm, lang)
      }) : '') + tail;
      return connHead(v, t, lang) + t(ROWS.limitTail, {
        lim: nmOf(v.limit_nm, lang),
        rule: v.rule
      }) + tail;
    }
    case 'connector_unknown': {
      const head = connHead(v, t, lang),
        why = ROWS[`why_${v.reason}`];
      if (!head || !why) return fallback;
      return `${head} — ${t(why, { rule: has(v.rule) ? v.rule : '—', proc: v.end === 'dep' ? 'SID' : 'STAR' })}`;
    }
    case 'space_dct_limit':
      return has(v.from_point) && has(v.to_point) && has(v.nm) && has(v.limit_nm) && has(v.space) ? t(ROWS.space_dct_limit, {
        from: v.from_point,
        to: v.to_point,
        nm: nmOf(v.nm, lang),
        lim: nmOf(v.limit_nm, lang),
        space: spaceWords(v, t)
      }) : fallback;
    case 'level_yoyo':
      return has(v.down_point) && has(v.down_fl) && has(v.up_point) && has(v.up_fl) ? t(ROWS.level_yoyo, {
        down: flOf(v.down_fl),
        downAt: v.down_point,
        up: flOf(v.up_fl),
        upAt: v.up_point
      }) : fallback;
      // SOG-0770 : les niveaux (séries impair/pair, planchers, tranches) publiés par sens (le moteur les lit : airway_permissions.py)
    case 'airway_direction_metadata':
    case 'airway_series_unread':
    case 'airway_published_series': {
      if (!has(v.from) || !has(v.to) || !has(v.via)) return fallback;
      if (c !== 'airway_direction_metadata' && !has(v.fl)) return fallback;
      const vars = {
        from: v.from,
        to: v.to,
        via: v.via,
        fl: flOf(v.fl)
      };
      if (c === 'airway_published_series') {
        const series = typeof v.series === 'string' ? v.series.split(',').map(x => x.trim()) : [];
        if (!series.length || series.length > 2 || series.some(x => !['odd', 'even'].includes(x))) return fallback;
        const names = series.map(x => t(ROWS[x === 'odd' ? 'levelOdd' : 'levelEven']));
        vars.series = names.length === 1 ? names[0] : t(ROWS.levelOr, {
          a: names[0],
          b: names[1]
        });
      }
      return t(ROWS[c], vars);
    }
    // SOG-0530 : le niveau de croisière contre la règle semi-circulaire (lot B d'AeroDB)
    case 'level_semicircular': {
      const fls = (Array.isArray(v.suggested) ? v.suggested : []).filter(x => Number.isInteger(x) && x >= 10 && x <= 660).slice(0, 2)
        .map(x => `FL${flOf(x)}`);
      if (!has(v.from_point) || !has(v.to_point) || !degOk(v.track_deg) || !['odd', 'even'].includes(v.expected) || !fls.length)
        return fallback;
      return t(ROWS.level_semicircular, {
        from: v.from_point,
        to: v.to_point,
        track: degOf(v.track_deg),
        parity: t(v.expected === 'odd' ? ROWS.levelOdd : ROWS.levelEven),
        fls: fls.length === 2 ? t(ROWS.levelOr, {
          a: fls[0],
          b: fls[1]
        }) : fls[0]
      });
    }
    case 'level_rule_near_limit':
      return has(v.from_point) && has(v.to_point) && degOk(v.track_deg) && degOk(v.limit_deg) && Number.isInteger(v.fl) ? t(ROWS
        .level_rule_near_limit, {
          from: v.from_point,
          to: v.to_point,
          track: degOf(v.track_deg),
          limit: degOf(v.limit_deg),
          fl: flOf(v.fl)
        }) : fallback;
    case 'level_rule_no_variation':
      return has(v.from_point) && has(v.to_point) ? t(ROWS.level_rule_no_variation, {
        from: v.from_point,
        to: v.to_point
      }) : fallback;
    case 'no_conforming_route': {
      if (!has(v.violations)) return fallback;
      const fl = Number.isInteger(ctx?.fl) && ctx.fl >= 10 && ctx.fl <= 660 ? flOf(ctx.fl) : null;
      return t(fl ? ROWS.no_conforming_route : ROWS.no_conforming_route0, {
        fl,
        n: Math.round(+v.violations)
      });
    }
    case 'stale_cycle': {
      // SOG-0541 : la Belgique avec le jour du dépôt de son jeu (AAAA-MM-JJ, année 2000-2100, un vrai jour) ; sinon la phrase générique
      if (String(v.zone).toLowerCase() === 'be' && isDay(v.deposited)) return t(ROWS.staleBe, {
        date: dayOf(v.deposited, lang)
      });
      const sl = rowLang(ROWS.stale_cycle, lang), // la langue des phrases périmées : le nom de l'État et la date dans la même
        routes = Array.isArray(v.routes) ? v.routes.filter(has) : [],
        zones = Array.isArray(v.zones) ? v.zones.filter(z => has(z?.zone) && cycleWords(z?.cycle, t, sl)) : [];
      // SOG-0695 : plusieurs États (mergeStale) — « Allemagne (cycle …), Portugal (cycle …) : données périmées. … »
      if (zones.length > 1) return t(routes.length ? ROWS.staleMany : ROWS.staleMany0, {
        zones: zones.map(z => t(ROWS.staleOne, {
          zone: zoneName(z.zone, sl, ctx?.zones),
          cycle: cycleWords(z.cycle, t, sl)
        })).join(', '),
        routes: routes.join(', ')
      });
      if (!has(v.zone) || !cycleWords(v.cycle, t, sl)) return fallback;
      return t(routes.length ? ROWS.stale_cycle : ROWS.stale_cycle0, {
        zone: zoneName(v.zone, sl, ctx?.zones),
        cycle: cycleWords(v.cycle, t, sl),
        routes: routes.join(', ')
      });
    }
    case 'rad_unread':
      // une seule moitié : les règles qui portent sur la route (flown) ; flown = 0 : pas de ligne (route_engine.js l'écarte)
      // SOG-0556 : l'État d'après son préfixe OACI (ctx.states, la table d'aerodb), jamais Intl
      return has(v.state) && Number.isInteger(v.flown) && v.flown > 0 ? t(v.flown === 1 ? ROWS.rad_unread1 : ROWS.rad_unread, {
        zone: stateName(v.state, t, ctx?.states),
        n: v.flown
      }) : fallback;
    case 'direction_unknown': // SOG-0669 : l'État d'après son préfixe OACI (ctx.states), jamais Intl
      return has(v.via) && has(v.state) ? t(ROWS.direction_unknown, {
        zone: stateName(v.state, t, ctx?.states),
        via: v.via
      }) : fallback;
    case 'direction_unknown_more': // SOG-0669 : au-delà des quarante lignes, le reste compté
      return Number.isInteger(v.count) && v.count > 0 ? t(v.count === 1 ? ROWS.direction_unknown_more1 : ROWS.direction_unknown_more, {
        n: v.count
      }) : fallback;
    case 'network_gap':
      return has(v.from_point) && has(v.to_point) && has(v.nm) ? t(ROWS.network_gap, {
        from: v.from_point,
        to: v.to_point,
        nm: nmOf(v.nm, lang)
      }) : fallback;
    default:
      return fallback; // other, et tout code inconnu : le texte du moteur, avec la mention de langue
  }
}
