// V3 missions — « Affecter… » dans la fiche d'une mission (SOG-0443) : l'écran et ses gestes. Le calcul est dans assign.js (pur) ; ce
// fichier lit et écrit par le cadre (ctx.data) UN document, missions/affectations.json — relu à chaque écriture, la ligne de SA clé
// remplacée ou ajoutée, toutes les autres gardées telles quelles. Il lit aussi la liste des chemins de pilot/ (les trigrammes qui ont
// un dossier de pilote), jamais un fichier de pilote.
//
// L'écran (la maquette acceptée du 18/11, aux deux retouches près : pas de ligne d'aide sous un champ ; trigrammes, date et heure,
// notifications par les blocs déjà là) :
//   · « Affecter… » : un bouton posé PAR LE DOM dans la place [data-actslot] de la rangée des actions de la fiche, en queue (après
//     « Demander la suite » s'il y est), pour TOUTE mission lue, au niveau Courant et au-delà (ctx.level ≥ 2) ; retiré par stop() ;
//     hors d'une fiche (pas de .ms-sheet ni de place) : rien ;
//   · « Affecter cette mission » prend la place de la fiche (l'attribut data-assigning sur .ms-sheet : la première page cachée au
//     téléphone, le détail à côté d'elle sur un module large) : en tête les affectations NON annulées de cette mission (« Retirer »),
//     puis les pilotes libres ce jour-là, puis Pilote, Indicatif, Décollage (UTC), Aéronef, « Affecter » — sept éléments au plus ;
//     « ← Fiche », à toute largeur, le referme : la seule sortie (l'ergonome, 23/12 : « Annuler » ne veut plus dire que défaire) ;
//   · l'adresse #missions?open=<id>&assign=<TRI>&at=<ISO> (« Affecter à une mission… » de la Semaine de Coordination) ouvre ce formulaire
//     pré-rempli, une fois par montage (assign.js askedOf : un champ refusé reste vide, sans avertissement) ; rien n'est écrit ;
//   · les pilotes libres (SOG-0826 L3, la lecture de l'ergonome du 23/12) : au-dessus du champ Pilote, la règle de « libre » de la
//     Semaine de Coordination (modules/cpco/free.js freeOn, un contrat : N320 et les cas d'« Affecter »), au jour ET à l'heure lus aux
//     champs Décollage (UTC), redessinés quand ils changent. « Disponibles à {heure} » d'abord, puis, plus discret, « Libres à d'autres
//     heures ce jour » ; une liste à choisir du design (.f-list de .f-item, 44 px) : toucher un pilote remplit le champ Pilote (marqué
//     aria-pressed), le retoucher le désélectionne et vide le champ. Pris = une occupation de ce pilote (occupationsOf de assigned.js),
//     de n'importe quelle mission, qui ne laisse pas deux heures découvertes (la règle de freeOn).
//     Lus : disponibilites/<TRI>/<semaine>.json et config/disponibilites.json, jamais écrits ;
//   · « Retirer » écrit tout de suite ; sa notification offre « Annuler », qui remet la ligne telle qu'elle était (assign.js restored),
//     le mécanisme des notes du cadre (at: 'gesture', la suppression d'une plage de Coordination L1) ; retirer un convoyeur l'ôte aussi de
//     la ligne de la mission (SOG-1020) : la note le dit, et la ligne dit « convoyage sans convoyeur » tant qu'il manque ;
//   · sous le champ Pilote, une ligne d'état par mission qui occupe ce pilote CE jour-là (occupationsOf de assigned.js, UNE pastille par
//     pilote et mission, par heure) : « {TRI} est déjà affecté à {mission} à {heure}. », « … : convoyage à {f}, décollage à {t}. »,
//     « … est en astreinte pour {mission} de {a} à {b}. » (« , après un convoyage à {f} »), « … est en convoyage pour {mission} à
//     {heure}. », en encre ordinaire (B1 puis L4, l'ergonome, 23/12) ; une heure d'un autre jour que celui du champ dit son jour
//     (« 09:00Z le 22/12 ») ; sous Convoyeur, le jour est celui DU CONVOYAGE (la veille possible) ; puis ce qu'il a DÉCLARÉ et qui
//     recouvre l'heure (L4b point 3 : « JKL a déclaré : Indisponible, journée. ») — l'affectation reste possible ; lignes et mots :
//     pilot_state.js pilotStateOn, la même fonction que la Semaine ; « Affecter » écrit au premier geste, sa note offre « Annuler » ;
//   · SOG-0826 L4 (l'ergonome, 23/12 : l'effet d'un geste se voit là où est le doigt) : la case « Astreinte » juste AU-DESSUS du
//     décollage, qui devient « Prêt à (UTC) » ; « Préavis (minutes) » et « Fin de l'astreinte (UTC) » juste SOUS lui, « le lendemain »
//     dit à côté d'une fin plus tôt que « prêt ». Après l'Aéronef, la case « Convoyage avant la mission » : son départ (LE champ de
//     terrain de la suite, frame/lib/ad_field.js, celui de Carburant et de l'atelier), son décollage (« la veille » dit à côté d'une heure
//     plus tardive que la mission), son convoyeur (le même champ que Pilote, la même ligne d'état dessous) ; les deux cases sont
//     indépendantes. Un champ refusé est dit par la note « warn » ET marqué au champ (aria-invalid, le focus y va) ;
//   · sous Aéronef, la flotte (30 déc. 2026, assign_fleet.js) : les aéronefs du type de la mission, au terrain de départ d'abord, avec leur état ;
//     en toucher un remplit l'immatriculation, le retoucher la vide ; ailleurs, c'est dit, et le convoyage coché part de là ;
//   · après « Affecter », le formulaire est pré-rempli pour l'ailier : l'équipe, le type, la date et l'heure gardés, l'indicatif suivant
//     proposé (assign.js nextCallsign, jamais imposé), Pilote vidé ;
// Celui qui affecte ne voit de la mission que sa partie VISIBLE (pilotView, mine: false) : rien d'un tiroir n'entre dans le formulaire
// ni dans la ligne écrite (titre, terrain de départ, types de la mission).
//
// API : show(host, { ctx, id, mission }) — host : l'élément [data-drawers] de la fiche (drawers_view.js show l'appelle à chaque dessin,
//   pour toute mission lue) ; stop() — la fiche se ferme, le module se démonte (drawers_view.js stop). TX : les textes, quatre langues.

import * as A from './assign.js';
import {
  TX as MINE_TX
} from './assigned_view.js'; // « convoyage sans convoyeur » : les mots de « Mes missions affectées »
import * as FL from './assign_fleet.js'; // les aéronefs de la flotte sous Aéronef, et leur état
import {
  fmtZ
} from '../../frame/lib/time.js'; // l'heure de la suite, « 20:00Z »
import {
  pilotView
} from '../../frame/lib/mission.js'; // la partie visible de la mission (SOG-0448) : la règle du lecteur, écrite une fois
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition
import {
  createAdField
} from '../../frame/lib/ad_field.js'; // L4 : le départ du convoyage, LE champ de terrain de la suite (Carburant, l'atelier)
import {
  occupationsOf
} from './assigned.js'; // L4 : ce qui occupe un pilote, une seule fonction (la Semaine de Coordination la lit aussi)
import {
  TX as READ_TX
} from './sure_read.js'; // « le fichier n'a pas pu être lu », le même mot pour tout le module
import * as PS from './pilot_state.js'; // L4b : l'état d'un pilote (occupé, déclaré), la règle et ses mots, partagés avec la Semaine
import * as F from '../cpco/free.js'; // SOG-0826 L3 : « libre » un jour donné, la règle de la Semaine de Coordination (un contrat)

export const TX = {
  // SOG-0620 lot 3 : l'équipe du pilote dans la mission, quand elle en a deux ou plus
  team: ['Équipe', 'Team', 'Team', 'Equipo'],
  teamNone: ['aucune', 'none', 'keines', 'ninguno'],
  open: ['Affecter…', 'Assign…', 'Zuweisen…', 'Asignar…'],
  head: ['Affecter cette mission', 'Assign this mission', 'Diese Mission zuweisen', 'Asignar esta misión'],
  listHead: ['Affectations de cette mission', 'Assignments of this mission', 'Zuweisungen dieser Mission', 'Asignaciones de esta misión'],
  pilot: ['Pilote', 'Pilot', 'Pilot', 'Piloto'],
  callsign: ['Indicatif', 'Callsign', 'Rufzeichen', 'Indicativo'],
  takeoff: ['Décollage (UTC)', 'Take-off (UTC)', 'Start (UTC)', 'Despegue (UTC)'],
  date: ['Date du décollage (UTC)', 'Take-off date (UTC)', 'Startdatum (UTC)', 'Fecha del despegue (UTC)'],
  time: ['Heure du décollage (UTC)', 'Take-off time (UTC)', 'Startzeit (UTC)', 'Hora del despegue (UTC)'],
  aircraft: ['Aéronef', 'Aircraft', 'Luftfahrzeug', 'Aeronave'],
  type: ['Type de l\'aéronef', 'Aircraft type', 'Luftfahrzeugmuster', 'Tipo de aeronave'],
  registration: ['immatriculation (facultative)', 'registration (optional)', 'Kennzeichen (optional)', 'matrícula (opcional)'],
  go: ['Affecter', 'Assign', 'Zuweisen', 'Asignar'],
  remove: ['Retirer', 'Remove', 'Entfernen', 'Retirar'],
  back: ['← Fiche', '← Sheet', '← Blatt', '← Ficha'],
  more: ['{n} autres', '{n} more', '{n} weitere', '{n} más'],
  lineOff: ['décollage {t}', 'take-off {t}', 'Start {t}', 'despegue {t}'],
  // SOG-0826 B1 : la ligne d'état sous le champ Pilote, une par mission du pilote ce jour-là ({t} : « 19:40Z »)
  // L4 : l'astreinte (la case juste au-dessus du décollage, qui devient l'heure où le pilote est prêt) et le convoyage d'avant
  standby: ['Astreinte', 'Standby', 'Bereitschaft', 'Guardia'],
  ready: ['Prêt à (UTC)', 'Ready at (UTC)', 'Bereit um (UTC)', 'Listo a las (UTC)'],
  notice: ['Préavis (minutes)', 'Notice (minutes)', 'Vorlaufzeit (Minuten)', 'Preaviso (minutos)'],
  end: ['Fin de l’astreinte (UTC)', 'End of standby (UTC)', 'Ende der Bereitschaft (UTC)', 'Fin de la guardia (UTC)'],
  nextDay: ['le lendemain', 'the next day', 'am Folgetag', 'al día siguiente'],
  ferry: ['Convoyage avant la mission', 'Ferry flight before the mission', 'Überführung vor der Mission', 'Traslado antes de la misión'],
  ferryFrom: ['Départ du convoyage', 'Ferry departure', 'Abflugort der Überführung', 'Salida del traslado'],
  ferryTime: ['Décollage du convoyage (UTC)', 'Ferry take-off (UTC)', 'Start der Überführung (UTC)', 'Despegue del traslado (UTC)'],
  ferryPilot: ['Convoyeur', 'Ferry pilot', 'Überführungspilot', 'Piloto del traslado'],
  prevDay: ['la veille', 'the day before', 'am Vortag', 'el día anterior'],
  lineFerry: ['convoyage pour {p}', 'ferry for {p}', 'Überführung für {p}', 'traslado para {p}'],
  // les notifications flottantes
  done: ['{p} est affecté à {m}, décollage {t}.', '{p} is assigned to {m}, take-off {t}.', '{p} ist {m} zugewiesen, Start {t}.',
    '{p} está asignado a {m}, despegue {t}.'
  ],
  updated: ['{p} : affectation mise à jour', '{p}: assignment updated', '{p}: Zuweisung aktualisiert', '{p}: asignación actualizada'],
  removed: ['{p} n’est plus affecté à {m}.', '{p} is no longer assigned to {m}.', '{p} ist {m} nicht mehr zugewiesen.',
    '{p} ya no está asignado a {m}.'
  ],
  // SOG-1020 (l'ergonome, 1er janv. 2027) : à la suite de `removed`, quand le convoyeur retiré laisse un convoyage que personne ne vole
  ferryLost: ['Le convoyage de {m} n’a plus de convoyeur.', 'The ferry flight of {m} has no ferry pilot any more.',
    'Die Überführung für {m} hat keinen Überführungspiloten mehr.', 'El traslado de {m} ya no tiene piloto.'
  ],
  // ce que dit « Affecter » d'un champ vide ou refusé (une notification « warn »)
  badPilot: ['Pilote : un trigramme de trois lettres.', 'Pilot: a trigram of three letters.', 'Pilot: ein Trigramm aus drei Buchstaben.',
    'Piloto: un trigrama de tres letras.'
  ],
  badCallsign: ['Indicatif : de 2 à 12 lettres, chiffres ou tirets.', 'Callsign: 2 to 12 letters, digits or hyphens.',
    'Rufzeichen: 2 bis 12 Buchstaben, Ziffern oder Bindestriche.', 'Indicativo: de 2 a 12 letras, cifras o guiones.'
  ],
  badTakeoff: ['Décollage : une date et une heure UTC.', 'Take-off: a date and a UTC time.', 'Start: ein Datum und eine UTC-Uhrzeit.',
    'Despegue: una fecha y una hora UTC.'
  ],
  badType: ['Aéronef : un type de la mission.', 'Aircraft: a type of the mission.', 'Luftfahrzeug: ein Muster der Mission.',
    'Aeronave: un tipo de la misión.'
  ],
  badRegistration: ['Immatriculation : jusqu\'à 10 lettres, chiffres ou tirets.', 'Registration: up to 10 letters, digits or hyphens.',
    'Kennzeichen: bis zu 10 Buchstaben, Ziffern oder Bindestriche.', 'Matrícula: hasta 10 letras, cifras o guiones.'
  ],
  badNotice: ['Préavis : de 0 à 240 minutes.', 'Notice: 0 to 240 minutes.', 'Vorlaufzeit: 0 bis 240 Minuten.',
    'Preaviso: de 0 a 240 minutos.'
  ],
  badEnd: ['Fin de l’astreinte : une heure UTC.', 'End of standby: a UTC time.', 'Ende der Bereitschaft: eine UTC-Uhrzeit.',
    'Fin de la guardia: una hora UTC.'
  ],
  badFerryFrom: ['Départ du convoyage : le code OACI d’un terrain.', 'Ferry departure: the ICAO code of an aerodrome.',
    'Abflugort der Überführung: der ICAO-Code eines Flugplatzes.', 'Salida del traslado: el código OACI de un aeródromo.'
  ],
  badFerryTime: ['Décollage du convoyage : une heure UTC.', 'Ferry take-off: a UTC time.', 'Start der Überführung: eine UTC-Uhrzeit.',
    'Despegue del traslado: una hora UTC.'
  ],
  badFerryPilot: ['Convoyeur : un trigramme de trois lettres.', 'Ferry pilot: a trigram of three letters.',
    'Überführungspilot: ein Trigramm aus drei Buchstaben.', 'Piloto del traslado: un trigrama de tres letras.'
  ],
  badFerryTo: ['Convoyage : la mission n’a pas de terrain de départ où mener l’aéronef.',
    'Ferry flight: the mission has no departure aerodrome to take the aircraft to.',
    'Überführung: Die Mission hat keinen Startflugplatz, zu dem das Luftfahrzeug gebracht werden kann.',
    'Traslado: la misión no tiene aeródromo de salida al que llevar la aeronave.'
  ],
  // le fichier ne se réécrit pas (une notification « err ») : rien n'est écrit
  badFile: ['Le fichier des affectations est illisible : rien n\'a été écrit.',
    'The assignments file cannot be read: nothing was written.',
    'Die Datei der Zuweisungen ist unlesbar: nichts wurde geschrieben.',
    'El archivo de asignaciones es ilegible: no se ha escrito nada.'
  ],
  bigFile: ['Le fichier des affectations a plus de 2 000 lignes : rien n\'a été écrit.',
    'The assignments file has more than 2,000 lines: nothing was written.',
    'Die Datei der Zuweisungen hat mehr als 2 000 Zeilen: nichts wurde geschrieben.',
    'El archivo de asignaciones tiene más de 2 000 líneas: no se ha escrito nada.'
  ],
  gone: ['Cette affectation n\'est plus dans le fichier.', 'This assignment is no longer in the file.',
    'Diese Zuweisung ist nicht mehr in der Datei.', 'Esta asignación ya no está en el archivo.'
  ],

  // « Annuler » dans la note de « Retirer » et d'« Affecter », et ce qu'il dit si la ligne a changé entre-temps (un autre appareil)
  undo: ['Annuler', 'Undo', 'Rückgängig', 'Deshacer'],
  changed: ['Cette affectation a changé depuis : rien n\'a été écrit.', 'This assignment has changed since: nothing was written.',
    'Diese Zuweisung hat sich inzwischen geändert: nichts wurde geschrieben.',
    'Esta asignación ha cambiado desde entonces: no se ha escrito nada.'
  ],

  // SOG-0826 L3 : les pilotes libres au-dessus du champ Pilote ({t} : « 20:00Z » ; {d} : « mardi 23 décembre »)
  freeAt: ['Disponibles à {t}', 'Available at {t}', 'Verfügbar um {t}', 'Disponibles a las {t}'],
  freeOther: ['Libres à d’autres heures ce jour', 'Free at other times that day', 'An diesem Tag zu anderen Zeiten frei',
    'Libres a otras horas ese día'
  ],
  freeDay: ['Libres le {d}', 'Free on {d}', 'Frei am {d}', 'Libres el {d}'], // sans heure lisible au champ : un seul groupe
  freeNone: ['Aucun pilote libre le {d}.', 'No pilot free on {d}.', 'Kein Pilot frei am {d}.', 'Ningún piloto libre el {d}.'],
  freeNoneAt: ['Aucun pilote disponible à {t}.', 'No pilot available at {t}.', 'Kein Pilot verfügbar um {t}.',
    'Ningún piloto disponible a las {t}.'
  ],
  // tant qu'il n'y a pas de registre des pilotes : la coupe de la liste, dite une fois sous elle
  freeNote: ['Seuls paraissent les pilotes qui ont déclaré une plage ce jour-là.', 'Only pilots who declared a slot that day are shown.',
    'Nur Piloten, die für diesen Tag einen Zeitraum angegeben haben, werden angezeigt.',
    'Solo aparecen los pilotos que declararon una franja ese día.'
  ],
  noWrite: ['L\'affectation n\'a pas pu être enregistrée : {e}', 'The assignment could not be saved: {e}',
    'Die Zuweisung konnte nicht gespeichert werden: {e}', 'No se pudo guardar la asignación: {e}'
  ],
  noTrigram: ['Aucun trigramme sur cet appareil : rien n\'a été écrit.', 'No trigram on this device: nothing was written.',
    'Kein Trigramm auf diesem Gerät: nichts wurde geschrieben.', 'Ningún trigrama en este dispositivo: no se ha escrito nada.'
  ]
};

// le formulaire prend la place de la fiche : au téléphone la première page (et le Détail) cachés ; sur un module large (le seuil de la
// fiche, 850 px) la première page reste à gauche et le formulaire prend la colonne du Détail. « [data-pane] » : plus précis que les
// règles de la fiche (module.js STYLE, posé après ce style dans la page)
const STYLE = `[data-module="missions"] [data-pane="mission"].ms-sheet[data-assigning] .ms-first,
[data-module="missions"] [data-pane="mission"].ms-sheet[data-assigning] .ms-detail{display:none}
[data-as-open]{min-height:var(--sog-touch,44px);white-space:nowrap}
[data-module="missions"] .ms-assign{min-width:0}
[data-module="missions"] .ms-asbar{display:flex;align-items:center;gap:8px;min-height:var(--sog-touch, 44px);border-bottom:1px solid var(--sog-border);margin:0 0 8px}
[data-module="missions"] .ms-asbar>b{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
[data-module="missions"] .ms-assign>h2{font-size:1rem;margin:4px 0 8px}
[data-module="missions"] .ms-aslist{border-top:1px solid var(--sog-border);padding:6px 0 0;margin:0 0 6px}
[data-module="missions"] .ms-aslist>h3{font-size:var(--sog-size-s,.875rem);margin:0 0 2px}
[data-module="missions"] .ms-asline{display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:var(--sog-size-s,.875rem)}
[data-module="missions"] .ms-asline>span{min-width:0;overflow-wrap:anywhere}
[data-module="missions"] .ms-asfields{display:grid;column-gap:14px}
[data-module="missions"] .ms-asrow{display:flex;gap:8px}
[data-module="missions"] .ms-asrow>*{flex:1 1 0;min-width:0}
[data-module="missions"] .ms-asrow>input[type="time"]{flex:0 0 7em}
[data-module="missions"] .ms-asrow>select{flex:0 0 7em} /* le type (« EC25 ») étroit : l'immatriculation et son texte indicatif ont la place */
[data-module="missions"] [data-as="registration"]::placeholder{font-size:var(--sog-size-s,.875rem)}
[data-module="missions"] .ms-asacts{margin:4px 0 0}
[data-module="missions"] .ms-asfree{margin:0 0 8px;min-width:0}
[data-module="missions"] .ms-asfree h3{font-size:var(--sog-size-s,.875rem);margin:6px 0 4px}
[data-module="missions"] .ms-asfree [data-quiet] h3{font-weight:normal;color:var(--sog-muted)}
[data-module="missions"] .ms-asfree .f-list{gap:4px;margin:0}
/* deux aspects seulement, choisie (aria-pressed) ou non : le surlignage du toucher restait peint sur la rangée quittée (l'ergonome, 23/12 ;
   le même remède que button.f-sg-big de frame.css, SOG-0950) */
[data-module="missions"] .ms-asfp{grid-template-columns:3.2em minmax(0,1fr);font:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent}
[data-module="missions"] .ms-asfp[aria-pressed="true"]{border-color:var(--sog-accent);box-shadow:inset 0 0 0 1px var(--sog-accent);font-weight:600}
[data-module="missions"] .ms-asfrgs{display:flex;flex-wrap:wrap;gap:2px 10px;min-width:0;font-size:var(--sog-size-s,.875rem)}
[data-module="missions"] .ms-asfrg{border-left:4px solid var(--as-c,var(--sog-muted));padding-left:6px;white-space:nowrap}
[data-module="missions"] .ms-asfnone,[data-module="missions"] .ms-asfnote{margin:4px 0;font-size:var(--sog-size-s,.875rem)}
[data-module="missions"] .ms-asfnote{color:var(--sog-muted)}
[data-module="missions"] .ms-astaken{grid-column:1/-1;margin:-4px 0 8px}
[data-module="missions"] .ms-astaken>p{margin:0}
[data-module="missions"] .ms-ascheck{grid-column:1/-1;margin:0 0 4px}
[data-module="missions"] .ms-asday{flex:1 1 auto;align-self:center;white-space:nowrap} /* « le lendemain », « la veille » : à côté de l'heure */
[data-module="missions"] .ms-asferry{grid-column:1/-1;position:relative;display:grid;min-width:0} /* la liste des terrains s'y pose */
[data-module="missions"] .ms-asferry .ms-adname{display:block;height:1.4em;line-height:1.4;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:var(--sog-size-s);color:var(--sog-muted)} /* la ligne de nom du champ commun, hauteur réservée */
[data-module="missions"] .ms-asferry .ms-adname[data-state="unknown"]{font-style:italic}
[data-module="missions"] .ms-asferry .ms-adsug{position:absolute;left:0;right:0;z-index:30;display:grid;grid-template-columns:minmax(0,1fr);gap:0;margin:0;background:var(--sog-surface,#fff);border:1px solid var(--sog-border,#ccc);box-shadow:var(--sog-shadow)}
[data-module="missions"] .ms-asferry .ms-adsug[hidden]{display:none}
[data-module="missions"] .ms-asferry .ms-adsug .fu-sugitem{display:block;width:100%;min-height:var(--sog-touch, 44px);text-align:left;border-width:0 0 1px;border-radius:0;background:transparent}
[data-module="missions"] .ms-asferry .ms-adsug .fu-sugitem[aria-selected="true"]{background:var(--sog-surface-2);box-shadow:inset 3px 0 0 var(--sog-accent)}
@container (min-width: 850px){
  [data-module="missions"] [data-pane="mission"].ms-sheet[data-assigning] .ms-first{display:block}
  [data-module="missions"] .ms-asfields{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
  [data-module="missions"] .ms-asfields>[data-as-aircraft]{grid-column:1/-1} /* l'Aéronef sur toute la largeur : « immatriculation (facultative) » entière */
}`;
const esc = globalThis.FrameEsc,
  PATH = 'missions/affectations.json', // le seul document écrit
  SEVEN = 7, // lignes d'affectation (et pilotes libres d'un groupe) montrées avant « {n} autres »
  FREE_DIR = 'disponibilites/', // les disponibilités des pilotes, lues seulement (SOG-0826 L3)
  FREE_CFG = 'config/disponibilites.json', // les catégories de la compagnie, facultatif
  TOKEN = /^var\(--sog-[a-z0-9-]{1,30}\)$/, // la couleur d'une plage : un jeton du design, rien d'autre n'entre dans l'attribut style
  DAY = 864e5;
const TYPE = /^[A-Z0-9]{2,8}$/; // un type d'aéronef de la mission (la règle de assigned.js)
const BAD = {
  pilot: TX.badPilot,
  callsign: TX.badCallsign,
  takeoff: TX.badTakeoff,
  type: TX.badType,
  registration: TX.badRegistration,
  notice: TX.badNotice,
  end: TX.badEnd,
  ferryFrom: TX.badFerryFrom,
  ferryTime: TX.badFerryTime,
  ferryPilot: TX.badFerryPilot,
  ferryTo: TX.badFerryTo
};
// le champ d'un refus : marqué (aria-invalid) et le focus y va (l'ergonome, L4 : « dit pourquoi au champ ») ; ferryTo : le départ
const AT = {
  takeoff: 'date',
  ferryTo: 'ferryFrom'
};
let W = null; // le formulaire d'une fiche : une à la fois

/** Ce que celui qui affecte voit de la mission : sa partie VISIBLE (pilotView, mine: false) — l'identifiant de la fiche, le titre, le
 *  terrain de départ (son OACI) et les types d'aéronef, rien d'un tiroir. null pour une mission illisible. */
function visibleOf(id, mission) {
  const v = pilotView(mission, [], {
    mine: false
  });
  if (!v || typeof id !== 'string') return null;
  const types = [];
  for (const a of (Array.isArray(v.aircraft) ? v.aircraft : []).slice(0, 20)) {
    const t = typeof a?.type === 'string' ? a.type.trim().toUpperCase() : '';
    if (TYPE.test(t) && !types.includes(t)) types.push(t);
  }
  return {
    id,
    title: typeof v.title === 'string' ? v.title : '',
    departure: typeof v.origin?.icao === 'string' ? v.origin.icao : '',
    types,
    // les équipes de la mission par leur nom, dans l'ordre du fichier (la lettre est leur rang : A, B…) ; vingt-cinq au plus
    teams: (Array.isArray(v.teams) ? v.teams : []).slice(0, 25).map((t, i) => typeof t?.name === 'string' && t.name.trim() ? t.name.trim()
      .slice(0, 40) : String.fromCharCode(65 + i))
  };
}

/** La fiche se ferme ou le module se démonte : le bouton et le formulaire retirés, la fiche rendue à elle-même. */
export function stop() {
  if (!W) return;
  W.ad?.stop();
  W.btn?.remove();
  W.box?.remove();
  W.sheet?.removeAttribute('data-assigning');
  W = null;
}

/** Pose « Affecter… » dans la rangée de la fiche (et le formulaire s'il était ouvert) : à chaque dessin de la fiche (voir l'en-tête). */
export function show(host, {
  ctx,
  id,
  mission
} = {}) {
  // la place DANS la rangée des actions ; en vol (SOG-0619, N267 : un seul pied collant), la place est dans le pied de la fiche, réservée
  // aux gestes de la suite : « Affecter… » va alors en queue de la rangée elle-même, dans le flux
  const sheet = host?.closest?.('.ms-sheet') || null,
    row = sheet?.querySelector('.ms-actions') || null,
    slot = row?.querySelector('[data-actslot]') || row,
    vis = ctx && sheet && slot && Number(ctx.level) >= 2 ? visibleOf(id, mission) : null;
  if (!vis) return stop();
  if (!W || W.id !== vis.id || W.ctx !== ctx) {
    stop();
    W = {
      ctx,
      id: vis.id,
      open: false,
      vals: null, // les valeurs des champs, gardées d'un dessin à l'autre
      lines: [], // les affectations listées (listOf)
      pilots: [], // les trigrammes proposés
      busy: false,
      idx: null, // le fichier des affectations tel que lu en dernier : qui est déjà pris ce jour-là
      fleet: null, // la flotte et l'état de ses aéronefs (assign_fleet.js load), relus à chaque ouverture ; null tant qu'ils se lisent
      at: null, // le champ qui a le curseur : rendu au même champ du formulaire redessiné
      ferryAuto: '', // le départ du convoyage rempli d'après l'aéronef choisi : remplacé avec lui, jamais ce qui a été tapé
      free: null // { week, weeks: { TRI: document } | null tant qu'elle se lit, cfg } : les disponibilités de la semaine du décollage
    };
  }
  W.mission = vis;
  W.sheet = sheet;
  W.tt = (row, v) => ctx.t(row, v);
  // L4 : l'adresse demande le formulaire pré-rempli (la Semaine de Coordination, #missions?…&assign=<TRI>&at=<ISO>) : une fois par
  // montage du module (un nouveau dessin de la fiche, ou un retour sur elle après « ← Fiche », ne le rouvre pas) ; rien n'est écrit
  const asked = ASKED.has(ctx) ? null : A.askedOf(ctx.query, vis.id);
  if (asked) ASKED.add(ctx);
  if (!document.getElementById('asStyle')) {
    const st = document.createElement('style');
    st.id = 'asStyle';
    st.textContent = STYLE + FL.STYLE;
    document.head.append(st);
  }
  let b = slot.querySelector(':scope > [data-as-open]');
  if (!b) {
    b = document.createElement('button');
    b.type = 'button';
    b.setAttribute('data-as-open', '');
  }
  slot.append(b); // en queue de la place, après « Demander la suite » (posé en tête par drawers_view.js)
  if (W.btn && W.btn !== b) W.btn.remove();
  W.btn = b;
  b.textContent = W.tt(TX.open);
  b.onclick = onOpen;
  b.setAttribute('aria-expanded', W.open ? 'true' : 'false');
  if (asked) return openWith(W, asked);
  if (W.open) paint(true);
}

const ASKED = new WeakSet(); // les montages (ctx) dont l'adresse a déjà ouvert le formulaire

/** Les valeurs des champs du formulaire posé (un formulaire déjà retiré de la page se lit encore). */
function readForm(box) {
  const v = k => box?.querySelector(`[data-as="${k}"]`)?.value ?? '';
  return {
    pilot: v('pilot'),
    callsign: v('callsign'),
    date: v('date'),
    time: v('time'),
    type: v('type'),
    registration: v('registration'),
    team: v('team'),
    // L4 : une case cochée se lit « on » ; ses champs ne sont lus que s'ils sont à l'écran
    standby: box?.querySelector('[data-as="standby"]')?.checked ? 'on' : '',
    notice: v('notice'),
    end: v('end'),
    ferry: box?.querySelector('[data-as="ferry"]')?.checked ? 'on' : '',
    ferryFrom: v('ferryFrom'),
    ferryTime: v('ferryTime'),
    ferryPilot: v('ferryPilot')
  };
}

/** Les champs vides, le type gardé (après « Affecter ») ; à l'ouverture, aujourd'hui à l'heure ronde suivante (UTC), le premier type. */
const fresh = (w, keepType = null) => ({
  pilot: '',
  callsign: '',
  ...(keepType === null ? A.defaultTakeoff(Date.now()) : {
    date: '',
    time: ''
  }),
  type: keepType ?? w.mission.types[0] ?? '',
  registration: '',
  team: '',
  ...OFF
});

/** Les cases de L4 décochées et leurs champs vides (à l'ouverture, et pour l'ailier). */
const OFF = Object.freeze({
  standby: '',
  notice: '',
  end: '',
  ferry: '',
  ferryFrom: '',
  ferryTime: '',
  ferryPilot: ''
});

/** Le formulaire pré-rempli pour l'ailier après « Affecter » (l'ergonome, L4) : l'équipe, le type, la date et l'heure gardés,
 *  l'indicatif suivant proposé quand le précédent finit par un nombre (sinon vide), Pilote vidé, les cases décochées. */
const wingman = (form, v) => ({
  pilot: '',
  callsign: A.nextCallsign(v.callsign),
  date: form.date,
  time: form.time,
  type: v.type,
  registration: '',
  team: v.team || '',
  ...OFF
});

/** « Affecter… » touché : le formulaire prend la place de la fiche ; les affectations de la mission et les trigrammes sont lus. */
function onOpen(e) {
  e?.stopPropagation?.();
  if (W) openWith(W, null);
}

/** Ouvre le formulaire : les champs frais, ou ceux que l'adresse demande (askedOf : un champ refusé reste vide, sans avertissement). */
function openWith(w, asked) {
  Object.assign(w, {
    open: true,
    vals: asked ? {
      ...fresh(w),
      ...asked
    } : fresh(w),
    free: null, // relue à chaque ouverture : un pilote a pu déclarer une plage depuis
    fleet: null,
    ferryAuto: ''
  });
  w.btn?.setAttribute('aria-expanded', 'true');
  paint(false);
  w.sheet.scrollIntoView?.({
    block: 'start'
  });
  refresh(w);
  loadFleet(w);
}

/** La flotte et son état, lus après le dessin du formulaire ; arrivés, le bloc sous Aéronef se dessine sur place. */
async function loadFleet(w) {
  const turn = w.fleetTurn = {}, // une ouverture plus récente a sa propre lecture
    alive = () => W === w && w.open && w.fleetTurn === turn,
    fleet = await FL.load(w.ctx, alive);
  if (!fleet || !alive()) return;
  w.fleet = fleet;
  if (fleet.mods.S.LINE_STYLE && !document.getElementById('asFleetStyle')) {
    const st = document.createElement('style');
    st.id = 'asFleetStyle';
    st.textContent = fleet.mods.S.LINE_STYLE;
    document.head.append(st);
  }
  const old = w.box?.querySelector('[data-as-fleet]');
  if (old) old.outerHTML = FL.html(w, readForm(w.box).registration);
  syncFleet(w);
}

/** L'aéronef choisi ou tapé : sa ligne marquée, la phrase « ailleurs », et le départ du convoyage s'il n'a pas été tapé. */
function syncFleet(w) {
  const reg = readForm(w.box).registration,
    away = w.box?.querySelector('[data-as-away]'),
    from = w.box?.querySelector('[data-as="ferryFrom"]');
  for (const b of w.box?.querySelectorAll('[data-as-ac]') || []) {
    const on = FL.same(b.dataset.asAc, reg);
    b.setAttribute('aria-pressed', String(on));
    if (on && b.closest('details')) b.closest('details').open = true; // l'aéronef choisi se voit ; un pli ouvert ne se referme pas seul
  }
  if (away) away.innerHTML = FL.awayHtml(w, reg);
  if (!from || (from.value && from.value !== w.ferryAuto)) return;
  const place = FL.placeOf(w, reg);
  if (from.value === place) return;
  from.value = w.ferryAuto = place;
  w.ad?.paint();
}

/** Un aéronef de la flotte touché : il remplit l'immatriculation et le type ; retouché, il vide l'immatriculation. */
function pickAircraft(w, reg) {
  const f = w.box?.querySelector('[data-as="registration"]'),
    type = w.fleet?.rows.find(r => r.reg === reg)?.type,
    sel = w.box?.querySelector('[data-as="type"]');
  if (!f) return;
  f.value = FL.same(f.value, reg) ? '' : reg.toUpperCase();
  f.removeAttribute('aria-invalid');
  if (f.value && [...(sel?.options || [])].some(o => o.value === type)) sel.value = type;
  updateTaken(w);
  syncFleet(w);
}

/** Referme le formulaire (« ← Fiche ») : la fiche revient, rien n'est écrit. */
function close(w) {
  w.ad?.stop();
  w.ad = null;
  w.open = false;
  w.box?.remove();
  w.box = null;
  w.sheet?.removeAttribute('data-assigning');
  w.btn?.setAttribute('aria-expanded', 'false');
  w.btn?.focus?.();
}

/** Relit le fichier des affectations (les lignes de la mission) et la liste des dossiers de pilote, puis redessine. */
async function refresh(w) {
  const data = w.ctx.data,
    [doc, paths] = await Promise.all([Promise.resolve().then(() => data.get(PATH)).catch(() => null),
      Promise.resolve().then(() => data.list?.('pilot/')).catch(() => null)
    ]);
  if (W !== w || !w.open) return;
  w.idx = doc;
  w.lines = A.listOf(doc, w.id);
  w.pilots = A.trigramsOf(paths);
  paint(true);
}

/** Le jour (minuit UTC) et l'instant du décollage lus aux champs date et heure ; day NaN : pas de date lisible, at NaN : pas d'heure. */
function whenOf(v) {
  const day = /^\d{4}-\d{2}-\d{2}$/.test(v?.date || '') ? Date.parse(`${v.date}T00:00:00Z`) : NaN,
    at = Number.isFinite(day) && /^\d{2}:\d{2}$/.test(v?.time || '') ? Date.parse(`${v.date}T${v.time}:00Z`) : NaN;
  return {
    day,
    at
  };
}

/** Lit les disponibilités d'une semaine et de la semaine d'AVANT (un fichier par pilote chacune, weekFilesFor) et les catégories ;
 *  faux si le formulaire a changé d'ici là. La semaine d'avant est le `prev` de freeOn (Affectation, L4) : la plage du dimanche soir
 *  qui finit le lundi, vue entière à l'heure. Une lecture refusée ou absente : personne (la liste dit alors « Aucun pilote libre »). */
async function loadWeek(w, week, before) {
  const data = w.ctx.data,
    get = p => Promise.resolve().then(() => data.get(p)).catch(() => null),
    [paths, cfg] = await Promise.all([Promise.resolve().then(() => data.list?.(FREE_DIR)).catch(() => null), get(FREE_CFG)]),
    read = async wk => {
        const files = F.weekFilesFor(paths, wk),
          docs = await Promise.all(files.map(f => get(f.path)));
        return Object.fromEntries(files.map((f, i) => [f.tri, docs[i]]));
      },
      [weeks, prev] = await Promise.all([read(week), read(before)]);
  if (W !== w || w.free?.week !== week) return false;

  w.free = {
    week,
    weeks,
    prev,
    cfg
  };
  return true;
}

/** La semaine du décollage lue une fois ; lue, la liste se redessine sur place. */
function ensureWeek(w, v) {
  const {
    day
  } = whenOf(v);
  if (!Number.isFinite(day)) return;

  // la semaine du jour et celle d'avant, par la règle de Coordination (free.js weeksToRead : la seconde va à freeOn en `prev`)
  const [week, before] = F.weeksToRead(day);
  if (!week || w.free?.week === week) return; // un jour illisible ; lue, ou en cours de lecture

  w.free = {
    week,
    weeks: null,
    cfg: null
  };
  loadWeek(w, week, before).then(ok => {
    if (ok && W === w && w.open && w.box) {
      updateFree(w);
      updateTaken(w); // ce que le pilote a déclaré, maintenant lu
    }
  }).catch(() => {});
}

/** « mardi 23 décembre » dans la langue de la page, en UTC (le jour des champs Décollage). */
function dayWord(w, day) {
  try {
    return new Intl.DateTimeFormat(w.ctx.lang?.() || 'fr', {
      weekday: 'long',
      day: 'numeric',
      month: 'long',
      timeZone: 'UTC'
    }).format(day);
  } catch {
    return new Date(day).toISOString().slice(0, 10);
  }
}

/** Un pilote libre : son trigramme, puis chaque plage du jour par son mot court, ses heures et le filet de son groupe ; le libellé
 *  entier dit aux lecteurs d'écran. `picked` : le trigramme du champ Pilote. */
function pilotRow(p, picked) {
  const rg = p.pieces.slice(0, 6).map(x => `<span class="ms-asfrg" style="--as-c:${TOKEN.test(x.color) ? x.color : 'var(--sog-muted)'}">${esc(x.short)} ${esc(x.hours)}</span>`).join(''),
    said = [p.pilot, ...p.pieces.map(x => `${x.label} ${x.hours}`)].join(', ');
  return `<button type="button" class="f-item ms-asfp" data-as-free="${esc(p.pilot)}" aria-pressed="${p.pilot === picked}" aria-label="${esc(said)}"><b>${esc(p.pilot)}</b> <span class="ms-asfrgs">${rg}</span></button>`;
}

/** Un groupe de pilotes : son titre, sept lignes, le reste sous « {n} autres » ; `quiet` : le second groupe, plus discret. */
function groupHtml(w, head, list, picked, quiet = false) {
  const rows = list.map(p => pilotRow(p, picked)),
    more = rows.length > SEVEN ? `<details class="ms-more"><summary class="f-muted">${esc(w.tt(TX.more, { n: rows.length - SEVEN }))}</summary><div class="f-list">${rows.slice(SEVEN).join('')}</div></details>` : '';
  return `<div class="ms-asfgroup"${quiet ? ' data-quiet' : ''}><h3>${esc(head)}</h3><div class="f-list">${rows.slice(0, SEVEN).join('')}</div>${more}</div>`;
}

/** Les pilotes libres le jour des champs Décollage (voir l'en-tête) ; '' sans date lisible ; vide tant que la semaine se lit. */
function freeHtml(w, v) {
  const {
    day,
    at
  } = whenOf(v);
  if (!Number.isFinite(day)) return '';
  if (w.free?.week !== F.weeksToRead(day)[0] || !w.free.weeks) return '<section class="ms-asfree" data-as-free-list data-wait></section>';

  const list = F.freeOn(w.free.weeks, day, {
      // `occupied` : les occupations du jour en intervalles (occupationsOf) ; freeOn compte libre ce qu'elles laissent découvert
      occupied: occupationsOf(w.idx, {
        from: day,
        to: day + DAY
      }),
      prev: w.free.prev, // la semaine d'avant, lue seulement à l'heure (une plage de nuit commencée la veille)
      lang: w.ctx.lang?.() || 'fr',
      config: w.free.cfg,
      at
    }),
    picked = String(v.pilot || '').trim().toUpperCase(),
    d = dayWord(w, day),
    t = Number.isFinite(at) ? fmtZ(new Date(at).toISOString()) : '',
    none = text => `<p class="ms-asfnone">${esc(text)}</p>`,
    on = list.filter(p => p.covers),
    off = list.filter(p => !p.covers);

  let body;
  if (!list.length) body = none(w.tt(TX.freeNone, {
    d
  }));
  else if (!t) body = groupHtml(w, w.tt(TX.freeDay, {
    d
  }), list, picked);
  else body = (on.length ? groupHtml(w, w.tt(TX.freeAt, {
    t
  }), on, picked) : none(w.tt(TX.freeNoneAt, {
    t
  }))) + (off.length ? groupHtml(w, w.tt(TX.freeOther), off, picked, true) : '');

  return `<section class="ms-asfree" data-as-free-list>${body}<p class="ms-asfnote">${esc(w.tt(TX.freeNote))}</p></section>`;
}

/** La liste des pilotes libres redessinée sur place (la date ou l'heure a changé, la semaine est lue) : les champs ne sont pas touchés,
 *  la frappe et le focus restent. */
function updateFree(w) {
  if (!w.box) return;
  const v = readForm(w.box),
    html = freeHtml(w, v),
    old = w.box.querySelector('[data-as-free-list]');
  if (old) {
    if (html) old.outerHTML = html;
    else old.remove();
  } else if (html) w.box.querySelector('.ms-asfields')?.insertAdjacentHTML('beforebegin', html);
  ensureWeek(w, v);
}

/** Les lignes d'état d'une clé (pilot_state.js stateOn — { pilot } : les missions qui l'occupent le jour UTC `day`, puis ce qu'il a
 *  déclaré à l'heure `at` ; { registration } : l'aéronef déjà prévu) ; '' sans ligne. `attr` : data-as-taken (Pilote), data-as-ftaken
 *  (Convoyeur) ou data-as-rtaken (Aéronef). Les déclarations ne se disent qu'avec la
 *  semaine du jour lue (w.free, ensureWeek) ; lue, updateTaken redessine. */
function stateHtml(w, key, day, at, attr, skip = []) {
  const list = linesOf(w, key, day, at).filter(o => !skip.includes(o
    .text)); // jamais deux fois la même phrase à l'écran (l'ergonome, 23/12)
  return list.length ? `<div class="ms-astaken" ${attr}>${list.map(o => `<p data-as-state="${esc(o.kind)}">${esc(o.text)}</p>`).join('')}</div>` : '';
}

/** Les lignes d'une clé (stateOn), avec ce que w.free a lu de la semaine du jour. */
function linesOf(w, key, day, at) {
  const wk = w.free?.weeks && w.free.week === F.weeksToRead(day)[0] ? w.free : null;
  return PS.stateOn({
    idx: w.idx,
    weeks: wk?.weeks,
    prev: wk?.prev,
    config: wk?.cfg
  }, key, day, {
    lang: w.ctx.lang?.() || 'fr',
    at,
    t: w.tt,
    mission: w.id
  });
}

/** L'instant du convoyage (son heure le jour du décollage, ou la veille) : celui que lit la ligne sous Convoyeur ; NaN sans heure. */
function ferryAtOf(v) {
  const {
    at
  } = whenOf(v),
    r = Number.isFinite(at) ? A.shiftOf(new Date(at).toISOString(), v.ferryTime, -1) : null;
  return r ? Date.parse(r.at) : NaN;
}

/** La ligne d'état sous le champ Pilote. */
const takenHtml = (w, v) => stateHtml(w, {
  pilot: v.pilot
}, whenOf(v).day, whenOf(v).at, 'data-as-taken');

/** La ligne d'état sous le champ Convoyeur : la même, le jour DU CONVOYAGE (l'ergonome, 23/12). */
const ferryTakenHtml = (w, v) => {
  const f = ferryAtOf(v);
  // le convoyeur qui est aussi le pilote : ce que la ligne du Pilote dit déjà n'est pas redit
  return stateHtml(w, {
    pilot: v.ferryPilot
  }, Math.floor(f / DAY) * DAY, f, 'data-as-ftaken', linesOf(w, {
    pilot: v.pilot
  }, whenOf(v).day, whenOf(v).at).map(o => o.text));
};

/** La ligne d'état sous le champ Aéronef : la même immatriculation sur une autre mission à moins de deux heures (la décision 37
 *  tranchée : un état, comme celle du pilote). */
const aircraftTakenHtml = (w, v) => stateHtml(w, {
  registration: v.registration
}, whenOf(v).day, whenOf(v).at, 'data-as-rtaken');

/** Les lignes d'état redessinées sur place (un pilote ou la date a changé) : les champs ne sont pas touchés. */
function updateTaken(w) {
  if (!w.box) return;
  const v = readForm(w.box);
  for (const [attr, html, field] of [
      ['data-as-taken', takenHtml(w, v), 'pilot'],
      ['data-as-ftaken', ferryTakenHtml(w, v), 'ferryPilot'],
      ['data-as-rtaken', aircraftTakenHtml(w, v), 'registration']
    ]) {
    const old = w.box.querySelector(`[${attr}]`);
    if (old) {
      if (html) old.outerHTML = html;
      else old.remove();
    } else if (html) w.box.querySelector(`[data-as="${field}"]`)?.closest('.f-field')?.insertAdjacentHTML('afterend', html);
  }
}

/** « le lendemain » à côté de la fin de l'astreinte, « la veille » à côté du décollage du convoyage : jamais d'interprétation muette
 *  (l'ergonome, L4) ; '' quand l'heure tombe du bon côté, ou sans heure lisible. */
function shiftWord(w, v, which) {
  const {
    at
  } = whenOf(v),
    r = Number.isFinite(at) ? A.shiftOf(new Date(at).toISOString(), which === 'end' ? v.end : v.ferryTime, which === 'end' ? 1 : -1) :
    null;
  return r?.shifted ? w.tt(which === 'end' ? TX.nextDay : TX.prevDay) : '';
}

/** Les deux mots redessinés sur place. */
function updateShifts(w) {
  const v = readForm(w.box);
  for (const k of ['end', 'ferry']) {
    const e = w.box?.querySelector(`[data-as-shift="${k}"]`);
    if (e) e.textContent = shiftWord(w, v, k);
  }
}

/** Le choix marqué : la ligne du pilote du champ, et elle seule, aria-pressed. */
function syncPicked(w) {
  const now = String(w.box?.querySelector('[data-as="pilot"]')?.value || '').trim().toUpperCase();
  for (const b of w.box?.querySelectorAll('[data-as-free]') || []) b.setAttribute('aria-pressed', String(b.dataset.asFree === now));
}

/** Un pilote libre touché : il remplit le champ Pilote ; retouché, il le vide. */
function pick(w, tri) {
  const f = w.box?.querySelector('[data-as="pilot"]');
  if (!f) return;
  f.value = f.value.trim().toUpperCase() === tri ? '' : tri;
  syncPicked(w);
  updateTaken(w);
}

/** La frappe dans le formulaire : la date ou l'heure redessinent les pilotes libres, le pilote déplace le choix marqué. */
function onInput(e) {
  const w = W,
    k = e.target?.dataset?.as;
  if (!w || !w.box?.contains(e.target)) return;
  e.target.removeAttribute?.('aria-invalid'); // retouché : le refus n'est plus dit au champ

  // une case de L4 : ses champs s'ouvrent ou se ferment là où est le doigt (le formulaire redessiné, la case garde le focus)
  if (k === 'standby' || k === 'ferry') {
    paint(true);
    if (k === 'ferry') syncFleet(w); // l'aéronef choisi est ailleurs : le convoyage part de là
    return void w.box?.querySelector(`[data-as="${k}"]`)?.focus();
  }
  if (k === 'ferryFrom') w.ad?.onInput(e);
  if (k === 'date' || k === 'time') updateFree(w);
  if (k === 'pilot' || k === 'date' || k === 'time' || k === 'ferryPilot' || k === 'ferryTime' || k === 'registration') updateTaken(w);
  if (k === 'pilot') syncPicked(w);
  if (k === 'date' || k === 'time' || k === 'end' || k === 'ferryTime') updateShifts(w);
}

/** Une affectation listée, échappée : « ABC · TEST31 · décollage 20:00Z · EC25 F-TEST », puis « convoyage sans convoyeur » s'il en manque un ;
 *  une immatriculation ne se coupe jamais. */
function lineHtml(w, l) {
  const reg = l.registration ? `<span class="ms-nobr">${esc(l.registration)}</span>` : '';
  return [esc(l.tri), esc(l.role === 'convoyage' ? w.tt(TX.lineFerry, {
    p: l.forPilot
  }) : l.callsign), l.takeoff ? esc(w.tt(TX.lineOff, {
    t: fmtZ(l.takeoff)
  })) : '', [esc(l.type), reg].filter(Boolean).join(' '), l.ferryOpen ? esc(w.tt(MINE_TX.ferryOpen)) : ''].filter(Boolean).join(' · ');
}

/** Les champs de l'astreinte, juste sous « Prêt à (UTC) » : le préavis, la fin et son mot (« le lendemain »). */
function standbyHtml(w, v) {
  const tt = w.tt;
  return `<label class="f-field"><span>${esc(tt(TX.notice))}</span><input data-as="notice" inputmode="numeric" maxlength="3" autocomplete="off" value="${esc(v.notice)}"></label>
    <div class="f-field" role="group" aria-label="${esc(tt(TX.end))}"><span>${esc(tt(TX.end))}</span><div class="ms-asrow"><input type="time" data-as="end" aria-label="${esc(tt(TX.end))}" value="${esc(v.end)}"><span class="ms-asday" data-as-shift="end">${esc(shiftWord(w, v, 'end'))}</span></div></div>`;
}

/** Les champs du convoyage, juste sous sa case : le départ (le champ de terrain commun, sa ligne de nom et sa liste), le décollage et
 *  son mot (« la veille »), le convoyeur (le champ de Pilote) et sa ligne d'état. */
function ferryHtml(w, v) {
  const tt = w.tt;
  return `<div class="ms-asferry" data-as-ferry>
    <label class="f-field"><span>${esc(tt(TX.ferryFrom))}</span><input data-as="ferryFrom" data-k="asferry" value="${esc(v.ferryFrom)}" maxlength="160" autocomplete="off" spellcheck="false" autocapitalize="characters" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="as-adsug"><small class="ms-adname" data-adline="asferry"></small></label><div class="ms-adsug" id="as-adsug" data-adsug role="listbox" hidden></div>
    <div class="f-field" role="group" aria-label="${esc(tt(TX.ferryTime))}"><span>${esc(tt(TX.ferryTime))}</span><div class="ms-asrow"><input type="time" data-as="ferryTime" aria-label="${esc(tt(TX.ferryTime))}" value="${esc(v.ferryTime)}"><span class="ms-asday" data-as-shift="ferry">${esc(shiftWord(w, v, 'ferry'))}</span></div></div>
    <label class="f-field"><span>${esc(tt(TX.ferryPilot))}</span><input data-as="ferryPilot" list="asPilots" maxlength="3" autocomplete="off" autocapitalize="characters" spellcheck="false" value="${esc(v.ferryPilot)}"></label>${ferryTakenHtml(w, v)}
  </div>`;
}

/** Le formulaire (voir l'en-tête) ; tout texte venu du fichier ou de la mission passe par esc. */
function formHtml(w) {
  const v = w.vals || fresh(w),
    tt = w.tt,
    row = (l, i) => `<div class="ms-asline" data-as-line="${i}"><span>${lineHtml(w, l)}</span><button type="button" class="f-linkbtn" data-as-remove="${i}">${esc(tt(TX.remove))}</button></div>`,
    rows = w.lines.map(row),
    list = rows.length ? `<div class="ms-aslist" data-as-list><h3>${esc(tt(TX.listHead))}</h3>${rows.slice(0, SEVEN).join('')}${rows.length > SEVEN ? `<details class="ms-more"><summary class="f-muted">${esc(tt(TX.more, { n: rows.length - SEVEN }))}</summary>${rows.slice(SEVEN).join('')}</details>` : ''}</div>` : '',
    types = w.mission.types.length ? w.mission.types.map(t => `<option value="${esc(t)}"${t === v.type ? ' selected' : ''}>${esc(t)}</option>`).join('') : '<option value="">—</option>',
    sb = v.standby === 'on',
    fy = v.ferry === 'on',
    when = sb ? TX.ready : TX.takeoff; // l'heure où le pilote d'astreinte est prêt EST le décollage écrit (ready_at_utc)
  return `<div class="ms-asbar"><button type="button" class="f-linkbtn" data-as-back>${esc(tt(TX.back))}</button><b>${esc([w.id, w.mission.title].filter(Boolean).join(' '))}</b></div>
    <h2>${esc(tt(TX.head))}</h2>${list}${freeHtml(w, v)}
    <div class="ms-asfields">
    <label class="f-field"><span>${esc(tt(TX.pilot))}</span><input data-as="pilot" list="asPilots" maxlength="3" autocomplete="off" autocapitalize="characters" spellcheck="false" value="${esc(v.pilot)}"></label>${takenHtml(w, v)}
    <label class="f-field"><span>${esc(tt(TX.callsign))}</span><input data-as="callsign" maxlength="12" autocomplete="off" autocapitalize="characters" spellcheck="false" value="${esc(v.callsign)}"></label>
    <label class="f-check ms-ascheck"><input type="checkbox" data-as="standby"${sb ? ' checked' : ''}> ${esc(tt(TX.standby))}</label>
    <div class="f-field" role="group" aria-label="${esc(tt(when))}"><span>${esc(tt(when))}</span><div class="ms-asrow"><input type="date" data-as="date" aria-label="${esc(tt(TX.date))}" value="${esc(v.date)}"><input type="time" data-as="time" aria-label="${esc(tt(TX.time))}" value="${esc(v.time)}"></div></div>
    ${sb ? standbyHtml(w, v) : ''}
    ${w.mission.teams.length >= 2 ? `<label class="f-field"><span>${esc(tt(TX.team))}</span><select data-as="team"><option value="">${esc(tt(TX.teamNone))}</option>${w.mission.teams.map((n, i) => `<option value="${String.fromCharCode(65 + i)}"${String.fromCharCode(65 + i) === v.team ? ' selected' : ''}>${esc(n)}</option>`).join('')}</select></label>` : ''}
    <div class="f-field" data-as-aircraft role="group" aria-label="${esc(tt(TX.aircraft))}"><span>${esc(tt(TX.aircraft))}</span><div class="ms-asrow"><select data-as="type" aria-label="${esc(tt(TX.type))}">${types}</select><input data-as="registration" maxlength="10" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="${esc(tt(TX.registration))}" aria-label="${esc(tt(TX.registration))}" value="${esc(v.registration)}"></div></div>${aircraftTakenHtml(w, v)}${FL.html(w, v.registration)}
    <label class="f-check ms-ascheck"><input type="checkbox" data-as="ferry"${fy ? ' checked' : ''}> ${esc(tt(TX.ferry))}</label>
    ${fy ? ferryHtml(w, v) : ''}
    </div><datalist id="asPilots">${w.pilots.map(p => `<option value="${esc(p)}"></option>`).join('')}</datalist>
    <div class="f-row ms-asacts"><button type="button" class="primary" data-as-go>${esc(tt(TX.go))}</button></div>`;
}

/** Pose (ou repose) le formulaire dans la fiche ; `keep` : les valeurs tapées sont relues avant (un dessin ne les efface pas) et le
 *  curseur reste dans son champ, à sa place (N416 : une lecture qui finit pendant la frappe en perdait la suite). */
function paint(keep) {
  const w = W;
  if (!w?.open || !w.sheet) return;
  if (keep && w.box) w.vals = readForm(w.box);
  // le champ qui avait le curseur (w.at), même si la fiche redessinée a déjà emporté l'ancien formulaire
  const at = keep && w.box?.contains(w.at) ? w.at : null,
    caret = at ? [at.dataset.as, at.selectionStart, at.selectionEnd] : null;
  w.at = null;
  const box = document.createElement('section');
  box.className = 'ms-assign';
  box.setAttribute('data-assign', '');
  box.innerHTML = formHtml(w);
  box.addEventListener('click', onClick);
  box.addEventListener('input', onInput);
  box.addEventListener('focusin', ev => w.at = ev.target?.dataset?.as ? ev.target : null);
  // quitté par la personne : oublié ; quitté parce qu'un dessin le remplace (w.box a changé d'ici là) : c'est ce dessin qui s'en sert
  box.addEventListener('focusout', () => setTimeout(() => w.box === box && !box.contains(document.activeElement) && (w.at = null)));
  // une immatriculation tapée : jugée à la sortie du champ, jamais à la touche
  box.addEventListener('change', ev => ev.target?.dataset?.as === 'registration' && W === w && w.box === box && syncFleet(w));
  // le champ de terrain commun du convoyage : ses touches (↑ ↓ Entrée Échap), sa sortie, son toucher d'une proposition
  for (const [t, f] of [
      ['keydown', 'onKey'],
      ['focusout', 'onFocusOut'],
      ['pointerdown', 'onPointerDown']
    ])
    box.addEventListener(t, ev => ev.target?.closest?.('[data-as-ferry]') && w.ad?.[f](ev));
  w.box?.remove();
  w.box = box;
  w.sheet.append(box);
  w.sheet.setAttribute('data-assigning', '');
  mountAd(w);
  if (caret) {
    const f = box.querySelector(`[data-as="${caret[0]}"]`);
    f?.focus({
      preventScroll: true
    });
    if (Number.isInteger(caret[1])) f?.setSelectionRange?.(caret[1], caret[2]); // null : un champ sans curseur (date, liste)
  }
  ensureWeek(w, w.vals);
}

/** Le champ de terrain de la suite sur le départ du convoyage (frame/lib/ad_field.js, appelé tel quel), à chaque dessin où il est. */
function mountAd(w) {
  w.ad?.stop();
  w.ad = null;
  if (!w.box?.querySelector('[data-as-ferry]')) return;
  const box = w.box;
  w.ad = createAdField({
    ctx: w.ctx,
    body: () => W === w && w.box === box ? box.querySelector('[data-as-ferry]') : null,
    gone: () => W !== w || w.box !== box,
    keys: ['asferry'],
    idPrefix: 'as-sug'
  });
  w.ad.paint();
}

/** Les gestes du formulaire : « ← Fiche » (la seule sortie : « Annuler » ne fait que défaire, dans la note), « Affecter », « Retirer »,
 *  un pilote libre. */
function onClick(e) {
  const w = W,
    b = e.target.closest?.('[data-as-back],[data-as-go],[data-as-remove],[data-as-free],[data-as-ac]');
  if (w && e.target?.closest?.('[data-as-ferry] [data-adsug]')) return void w.ad?.onClick(e); // une proposition du champ de terrain
  if (!w || !b || !w.box?.contains(b)) return;
  e.stopPropagation();
  if (b.hasAttribute('data-as-free')) return void pick(w, b.dataset.asFree);
  if (b.hasAttribute('data-as-ac')) return void pickAircraft(w, b.dataset.asAc);
  if (b.hasAttribute('data-as-go')) return void submit(w);
  if (b.hasAttribute('data-as-remove')) return void withdraw(w, +b.dataset.asRemove);
  close(w);
}

/** Relit le fichier pour une écriture : { doc } ou rien (la raison dite par une notification « err »). Le cadre rend null pour un JSON
 *  cassé comme pour un fichier absent : c'est son TEXTE qui les distingue. Un texte que personne ne lit (coupé, marqueurs de fusion) n'est
 *  jamais remplacé (30 déc. 2026, N407) ; un fichier absent s'écrit. Une copie que cet appareil ne tient pas est attendue un instant
 *  (detail) ; sans réponse, la ligne s'écrit et le cadre réunit les deux fichiers à la synchronisation (meta.js, `keyed`). */
async function reread(w) {
  let doc;
  try {
    const got = await w.ctx.data.read(PATH, {
      wait: true,
      detail: true
    });
    // trop gros, ou une lecture qui a échoué : rien n'est écrit ; hors ligne, une limite, la file : la ligne s'écrit (fusion `keyed`)
    if (got?.unreadable && !['offline', 'limit', 'queued'].includes(got.why)) {
      w.ctx.notify?.(w.tt(TX.noWrite, {
        e: w.tt(READ_TX.unread)
      }), 'err');
      return null;
    }
    doc = got?.value ?? null;
    if (doc === null && String(got?.text ?? '').trim()) {
      w.ctx.notify?.(w.tt(TX.badFile), 'err');
      return null;
    }
  } catch (e) {
    w.ctx.notify?.(w.tt(TX.noWrite, {
      e: String(e?.message || e).slice(0, 120)
    }), 'err');
    return null;
  }
  const r = A.readIndex(doc);
  if (!r.ok) {
    w.ctx.notify?.(w.tt(r.why === 'size' ? TX.bigFile : TX.badFile), 'err');
    return null;
  }
  return {
    doc
  };
}

/** Écrit le fichier par le cadre ; faux (et une notification « err ») si l'écriture est refusée. */
async function put(w, doc) {
  try {
    await w.ctx.data.put(PATH, doc);
    // les autres appareils (le pilote affecté) le liront à leur synchronisation : un passage demandé tout de suite (drawers_view.js)
    Promise.resolve().then(() => w.ctx.data.sync?.()).catch(() => {});
    return true;
  } catch (e) {
    w.ctx.notify?.(w.tt(TX.noWrite, {
      e: String(e?.message || e).slice(0, 120)
    }), 'err');
    return false;
  }
}

/** « Affecter » : la saisie validée (sinon une notification « warn » dit le champ), le fichier relu, le conflit dit une fois, puis la
 *  ligne de SA clé écrite ; la liste se met à jour, les champs se vident (le type gardé), une notification « ok ». */
async function submit(w) {
  if (w.busy) return;
  const form = readForm(w.box),
    c = A.check(form, {
      types: w.mission.types,
      teams: w.mission.teams.length >= 2 ? w.mission.teams.length : 0,
      departure: w.mission.departure
    });
  if (!c.ok) {
    const f = w.box.querySelector(`[data-as="${AT[c.why] || c.why}"]`);
    f?.setAttribute('aria-invalid', 'true');
    f?.focus?.();
    return void w.ctx.notify?.(w.tt(BAD[c.why]), 'warn');
  }
  const by = A.meOf(w.ctx.identity?.trigram);
  if (!by) return void w.ctx.notify?.(w.tt(TX.noTrigram), 'err');
  w.busy = true;
  try {
    const got = await reread(w);
    if (!got || W !== w) return;
    const v = c.value,
      now = Date.now(),
      line = A.lineOf(w.mission, v, {
        by,
        now
      }),
      other = v.ferry && v.ferry.pilot !== v.pilot, // un autre convoyeur : sa ligne `convoyage`
      convoy = other ? A.convoyLineOf(w.mission, v, {
        by,
        now
      }) : null,
      out = line && (!other || convoy) ? A.affected(got.doc, {
        line,
        convoy
      }, {
        by,
        now
      }) : {
        error: 'line'
      };
    if (out.error) return void w.ctx.notify?.(w.tt(out.error === 'size' ? TX.bigFile : out.error === 'shape' ? TX.badFile : TX.noWrite, {
      e: out.error
    }), 'err');
    if (!await put(w, out.doc) || W !== w) return;
    Object.assign(w, {
      idx: out.doc, // le pilote affecté n'est plus libre ce jour-là
      lines: A.listOf(out.doc, w.id),
      vals: wingman(form, v) // l'ailier : le même vol, le pilote à choisir
    });
    paint(false);

    // écrit au premier geste, défait par la note (B1) : la ligne d'avant remise, ou la ligne ajoutée ôtée
    w.ctx.notify?.(out.updated ? w.tt(TX.updated, {
      p: v.pilot
    }) : w.tt(TX.done, {
      p: v.pilot,
      m: w.id,
      t: fmtZ(v.takeoff)
    }), 'ok', undoNote(w, out.steps));
  } finally {
    w.busy = false;
  }
}

/** « Retirer » : la ligne de cette clé passée « annulée » (jamais supprimée), le fichier relu avant ; elle quitte la liste. */
async function withdraw(w, i) {
  const ref = w.lines[i],
    by = A.meOf(w.ctx.identity?.trigram); // celui qui retire : écrit dans la ligne (Sécurisation, 18/11)
  if (w.busy || !ref) return;
  if (!by) return void w.ctx.notify?.(w.tt(TX.noTrigram), 'err');
  w.busy = true;
  try {
    const got = await reread(w);
    if (!got || W !== w) return;
    const out = A.withdrawnAll(got.doc, ref, {
      by,
      now: Date.now()
    });
    if (out.error) {
      w.ctx.notify?.(w.tt(out.error === 'gone' ? TX.gone : out.error === 'size' ? TX.bigFile : TX.badFile), out.error === 'gone' ?
        'warn' :
        'err');
      if (out.error === 'gone') {
        w.lines = A.listOf(got.doc, w.id);
        paint(true);
      }
      return;
    }
    if (!await put(w, out.doc) || W !== w) return;
    w.idx = out.doc;
    w.lines = A.listOf(out.doc, w.id);
    paint(true);

    // écrit tout de suite, défait par la note (l'ergonome, SOG-0826 L3) : la note d'un second « Retirer » remplace la première
    const said = [TX.removed, ...(out.ferryOpen ? [TX.ferryLost] : [])].map(x => w.tt(x, {
      p: ref.tri,
      m: w.id
    }));
    w.ctx.notify?.(said.join(' '), 'ok', undoNote(w, out.steps));
  } finally {
    w.busy = false;
  }
}

/** Les options de la note d'un geste écrit : « Annuler » (le mécanisme des notes du cadre, at 'gesture') ; la note d'un second geste
 *  remplace la première. */
function undoNote(w, steps) {
  return {
    key: 'missions-assign-undo',
    at: 'gesture',
    action: {
      label: w.tt(TX.undo),
      run: () => undo(w, steps)
    }
  };
}

/** « Annuler » de la note de « Retirer » ou d'« Affecter » : le fichier tel qu'avant le geste, si personne n'a changé la ligne depuis
 *  (le fichier relu). */
async function undo(w, steps) {
  if (W !== w || w.busy) return;
  w.busy = true;
  try {
    const got = await reread(w);
    if (!got || W !== w) return;

    const out = A.restoredAll(got.doc, steps, {
      now: Date.now()
    });
    if (out.error) return void w.ctx.notify?.(w.tt(out.error === 'gone' ? TX.changed : out.error === 'size' ? TX.bigFile : TX.badFile),
      out.error === 'gone' ? 'warn' : 'err');

    if (!await put(w, out.doc) || W !== w) return;
    w.idx = out.doc;
    w.lines = A.listOf(out.doc, w.id);
    if (w.open) paint(true);
  } finally {
    w.busy = false;
  }
}
