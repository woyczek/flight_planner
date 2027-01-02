// V3 cpco — la vue « Semaine » du centre (#cpco?view=week ; SOG-0826, lot L2 ; maquette L2b validée par l'ergonome le 23/12, avec ses
// quatre retouches) : pour une semaine, QUI est disponible QUAND et ce qui est DÉJÀ affecté, en LECTURE SEULE.
//
// Au téléphone, un jour à la fois (choisi dans la rangée des sept jours, sous la semaine) : les libres d'abord, puis ceux qui ont une
// mission, puis ceux qui ont déclaré autre chose, puis ceux qui n'ont rien déclaré ; un pilote touché s'ouvre en place. À partir de
// 760 px de large : la semaine en tableau (une ligne par pilote, une colonne par jour ; chaque plage sur deux lignes fixes : le mot court,
// puis l'heure ou « journée »), la journée touchée dans un volet à droite — le même détail que la ligne ouverte. La pastille d'une
// mission mène à sa fiche (#missions?open=<id>). « Libres seulement » porte sur ce qui est affiché : le jour au téléphone, la semaine
// sur le tableau (libre au moins un jour).
//
// L4 (ergonome, OUI de pose du 23/12 avec quatre retouches) : les OCCUPATIONS du jour — UNE pastille par (pilote, mission) :
// « X-901A · 19:00Z », « X-901A · astreinte 19–23Z », « X-905A · convoyage 15:00Z, décollage 19:00Z » (il convoie lui-même),
// « Convoyage · 15:00Z » (pour un autre pilote), chacune menant à la fiche de SA mission ; la ligne ouverte et le volet les disent en
// mots. Le rang « occupé » remplace « avec une mission » ; « libre » suit la mesure de free.js (deux heures, un thème commun). Une plage
// qui passe minuit est UNE ligne du jour où elle commence (« Pour tout 22–01Z »). « Rien de déclaré » : sous le nom, seulement quand la
// semaine entière est vide ; jamais sous une mission (un état, une place).
//
// L4b (« Affecter depuis la Semaine », le geste du planning de la V2) : TOUT pilote de la journée (libre, occupé, indisponible, rien de
// déclaré : point 3, l'ergonome, 24/12) a « Affecter à une mission… » dans sa ligne ouverte (téléphone) et dans le volet (tableau) ; le
// bouton ouvre dessous une courte liste des missions du registre (un champ pour chercher, huit au plus, les autres dites), celles sans
// pilote d'abord, puis les autres avec « déjà affectée à {TRI} » (todo.js orderedMissions, E3) ; toucher une
// mission mène à « Affecter cette mission » de Missions, le pilote et le jour pré-remplis — l'heure aussi quand un morceau libre la fixe
// (week.js assignHref, free.js freePiecesOn ; plusieurs : au choix ; aucun : le jour seul). Rien sous la ligne du jour : ce qui occupe
// le pilote, la Semaine le montre déjà au-dessus (un fait, une place ; ses phrases d'état sont dites dans la fiche de Missions).
//
// « Libres ensemble » (SOG-1015, maquette validée le 01/01/2027) : les plages où au moins N pilotes sont libres en même temps, sous le titre
// du jour au téléphone, en tête du tableau sinon (together.js, together_view.js). Une plage touchée s'ouvre en place ou dans le volet et
// passe dans l'adresse (&slot=) ; « Affecter sur cette plage… » mène à « À affecter ». Le seuil est gardé sur l'appareil. Dessous, « Missions
// possibles sur cette plage » (SOG-1025 ; possible.js, possible_view.js) : le registre, la flotte et les comptes rendus se lisent quand une plage s'ouvre.
//
// La journée du Centre (SOG-1018, maquette validée le 01/01/2027) : l'en-tête d'un jour du tableau est un bouton, avec ce qui reste à y régler ; il ouvre
// ce jour à la place du tableau ; au téléphone, « Heure par heure » se déplie sous le titre du jour (day.js, day_view.js). Un seul état, ouvert
// ou non, pour les deux ; le jour passe dans l'adresse (&day=), le retour depuis la fiche d'une mission le retrouve.
//
// Lit : la liste de disponibilites/ (data.list), puis les fichiers de la semaine montrée — un par pilote, week.js MAX_FILES au plus —,
// config/disponibilites.json (les catégories de la compagnie), missions/affectations.json (l'index des affectations, relu par
// modules/missions/assigned.js lineOf) ; missions/mission_registry.yaml (L4b, au premier « Affecter à une mission… » seulement) comme
// Missions le lit (register.js). Les affectations illisibles : une notification, une ligne qui reste, les plages, et personne n'est dit libre. N'écrit rien. Le calcul est dans week.js ; tout
// texte d'un fichier passe par esc.
import * as D from './dispos.js'; // les catégories, leurs groupes, leurs couleurs, leurs mots courts ; les semaines ISO
import * as K from './week.js'; // le calcul de la semaine : fichiers, affectations, jours, rangs, « libre », heures, pastilles
import {
  TX as DTX
} from './dispos_view.js'; // les mots déjà écrits pour « Mes disponibilités » : la semaine, les jours, les mois, « journée »
import {
  fmtZ
} from '../../frame/lib/time.js'; // les heures de la suite : « 18:30Z »
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne change ni le défilement ni le champ en cours (frame/INTEGRATION.md § 6)
import {
  copyAndTell
} from '../../frame/lib/clipboard.js';
import '../../frame/lib/esc.js'; // l'échappement HTML du cadre (FrameEsc), une seule définition
import {
  CONFIG,
  PREFIX,
  loadWeek,
  weekDocs
} from './week_read.js'; // la semaine de la compagnie : les fichiers, les catégories, l'index
import * as G from './together.js'; // « Libres ensemble » : les plages où plusieurs pilotes sont libres (SOG-1015)
import {
  STYLE as GSTYLE,
  createTogether,
  slotHref
} from './together_view.js'; // ses morceaux de page
import {
  STYLE as XSTYLE,
  createPossible
} from './possible_view.js'; // « Missions possibles sur cette plage » (SOG-1025)
import {
  DRAFTS,
  readDrafts
} from '../missions/assign_drafts.js'; // les affectations en brouillon (SOG-1016)
import {
  STYLE as QSTYLE,
  lineHtml as draftsLine
} from './drafts_view.js'; // « Brouillons ({n}) », la ligne qui mène à leur liste
import {
  REGISTRY,
  ASSIGNMENTS,
  loadRegister,
  unreadHtml,
  NOTE_BAD,
  TX as RTX
} from './register.js'; // le registre des missions, lu comme Missions le lit (L4b), et l'index : lu, absent ou illisible
import {
  orderedMissions,
  unassignedOf
} from './todo.js'; // les missions du registre, celles sans pilote d'abord : l'ordre de « À affecter » (E3)
import * as Y from './day.js'; // la journée du Centre : ses vols, ce qui reste à régler (SOG-1018)
import {
  STYLE as YSTYLE,
  TX as YTX,
  createDayView
} from './day_view.js'; // ses morceaux de page
import {
  createMove
} from './move_view.js'; // un vol tiré à une autre heure (SOG-1037)
import {
  factsOf,
  weeksOf
} from './drafts.js'; // la règle de « pris », « libre » et « sans convoyeur »

/** Échappe un texte pour du HTML. */
const esc = globalThis.FrameEsc;

const DAY = 864e5,
  LINES = 3, // les plages écrites dans une case du tableau, au plus ; les autres : « +n »
  KEEP = 'device/availability/together.json'; // le seuil de « Libres ensemble » choisi sur cet appareil : { min }

/** Les textes de l'écran, [fr, en, de, es] (le « : » français prend son espace fine par ctx.t). */
export const TX = {
  tab: ['Semaine', 'Week', 'Woche', 'Semana'],
  freeOnly: ['Libres seulement', 'Free only', 'Nur freie', 'Solo libres'],
  free: ['libre', 'free', 'frei', 'libre'],
  nothing: ['rien de déclaré', 'nothing declared', 'nichts angegeben', 'nada declarado'],
  unread: ['illisible', 'unreadable', 'unlesbar', 'ilegible'], // à sa place, quand son fichier ne se lit pas (SOG-1022)
  dayLongDate: ['{w} {d} {m}', '{w} {d} {m}', '{w}, {d}. {m}', '{w} {d} {m}'],
  noneWeek: ['Personne n’a encore déclaré ses disponibilités pour cette semaine.',
    'Nobody has declared their availability for this week yet.',
    'Für diese Woche hat noch niemand seine Verfügbarkeit angegeben.', 'Nadie ha declarado todavía su disponibilidad para esta semana.'
  ],
  withMission: ['Pilotes avec une mission cette semaine', 'Pilots with a mission this week', 'Piloten mit einer Mission in dieser Woche',
    'Pilotos con una misión esta semana'
  ],
  noMissionWeek: ['Aucune mission affectée cette semaine.', 'No mission assigned this week.', 'Keine Mission in dieser Woche zugewiesen.',
    'Ninguna misión asignada esta semana.'
  ],
  noFreeDay: ['Aucun pilote libre ce jour.', 'No free pilot on this day.', 'Kein freier Pilot an diesem Tag.',
    'Ningún piloto libre este día.'
  ],
  noFreeWeek: ['Aucun pilote libre cette semaine.', 'No free pilot this week.', 'Kein freier Pilot in dieser Woche.',
    'Ningún piloto libre esta semana.'
  ],
  // La coupe dite à l'écran tant que la V3 n'a pas de registre des pilotes (ergonome, 23/12) : elle part le jour où le registre arrive.
  partial: ['Seuls paraissent les pilotes qui ont déclaré une plage ou ont une mission cette semaine.',
    'Only pilots who declared a slot or have a mission this week are shown.',
    'Es erscheinen nur Piloten, die eine Zeitspanne angegeben haben oder diese Woche eine Mission haben.',
    'Solo aparecen los pilotos que han declarado una franja o tienen una misión esta semana.'
  ],
  pilot: ['Pilote', 'Pilot', 'Pilot', 'Piloto'],
  nothingDay: ['Rien de déclaré ce jour.', 'Nothing declared on this day.', 'An diesem Tag nichts angegeben.',
    'Nada declarado este día.'
  ],
  // les affectations ne se lisent pas : au-dessus de la grille, ce que l'on ne sait plus dire (l'ergonome, 30/12)
  noFree: ['Affectations illisibles : on ne peut pas dire qui est libre.', 'Assignments unreadable: we cannot tell who is free.',
    'Zuweisungen unlesbar: Es lässt sich nicht sagen, wer frei ist.', 'Asignaciones ilegibles: no se puede decir quién está libre.'
  ],
  noMissionDay: ['Aucune mission ce jour.', 'No mission on this day.', 'Keine Mission an diesem Tag.', 'Ninguna misión este día.'],
  // L4b : « Affecter depuis la Semaine »
  assign: ['Affecter à une mission…', 'Assign to a mission…', 'Einer Mission zuweisen…', 'Asignar a una misión…'],
  assignAt: ['Pour {p}, {d} à {h}', 'For {p}, {d} at {h}', 'Für {p}, {d} um {h}', 'Para {p}, {d} a las {h}'],
  assignDay: ['Pour {p}, {d}', 'For {p}, {d}', 'Für {p}, {d}', 'Para {p}, {d}'],
  assignPick: ['Pour {p}, {d} :', 'For {p}, {d}:', 'Für {p}, {d}:', 'Para {p}, {d}:'], // puis un bouton par morceau libre du jour
  findMission: ['Chercher une mission', 'Find a mission', 'Mission suchen', 'Buscar una misión'],
  regWait: ['Lecture du registre…', 'Reading the register…', 'Register wird gelesen…', 'Leyendo el registro…'],
  regNone: ['Aucune mission dans le registre.', 'No mission in the register.', 'Keine Mission im Register.',
    'Ninguna misión en el registro.'
  ],
  regNoMatch: ['Aucune mission ne correspond.', 'No mission matches.', 'Keine Mission passt.', 'Ninguna misión coincide.'],
  regMore: ['Et {n} autres : précisez la recherche.', 'And {n} more: narrow the search.', 'Und {n} weitere: Suche eingrenzen.',
    'Y {n} más: precise la búsqueda.'
  ],
  regUnreadable: ['Le registre des missions ne se lit pas : ouvrez Missions pour le voir.',
    'The mission register cannot be read: open Missions to see it.',
    'Das Missionsregister ist nicht lesbar: Missionen öffnen, um es zu sehen.',
    'El registro de misiones no se puede leer: abra Misiones para verlo.'
  ],
  // E3 : la mention d'une mission qui a déjà un pilote (ou plusieurs)
  taken: ['déjà affectée à {p}', 'already assigned to {p}', 'bereits {p} zugewiesen', 'ya asignada a {p}'],
  assignTo: ['Affecter {p} à {m}', 'Assign {p} to {m}', '{p} {m} zuweisen', 'Asignar {p} a {m}'],
  takeoff: ['décollage {h}', 'take-off {h}', 'Start {h}', 'despegue {h}'],
  // L4 : le mot d'une pastille d'occupation, puis l'occupation en mots dans la ligne ouverte et le volet
  kindStandby: ['Astreinte', 'Standby', 'Bereitschaft', 'Guardia'],
  kindFerry: ['Convoyage', 'Ferry', 'Überführung', 'Traslado'],
  // la suite d'une pastille, après l'identifiant de la mission : « astreinte 19–23Z », « convoyage 15:00Z » (puis « décollage 19:00Z »)
  chipStandby: ['astreinte {h}', 'standby {h}', 'Bereitschaft {h}', 'guardia {h}'],
  chipFerry: ['convoyage {h}', 'ferry {h}', 'Überführung {h}', 'traslado {h}'],
  standbyFor: ['Astreinte pour {m}, de {a} à {b}', 'Standby for {m}, from {a} to {b}', 'Bereitschaft für {m}, von {a} bis {b}',
    'Guardia para {m}, de {a} a {b}'
  ],
  ferryFor: ['Convoyage pour {m}, {r}, décollage {h}', 'Ferry for {m}, {r}, take-off {h}', 'Überführung für {m}, {r}, Start {h}',
    'Traslado para {m}, {r}, despegue {h}'
  ],
  ferryForNoRoute: ['Convoyage pour {m}, décollage {h}', 'Ferry for {m}, take-off {h}', 'Überführung für {m}, Start {h}',
    'Traslado para {m}, despegue {h}'
  ],
  standby: ['astreinte prête {h}', 'standby ready {h}', 'Bereitschaft ab {h}', 'guardia lista {h}'],
  openMission: ['Ouvrir la fiche de la mission {m}', 'Open the sheet of mission {m}', 'Das Blatt der Mission {m} öffnen',
    'Abrir la ficha de la misión {m}'
  ],
  more: ['+{n}', '+{n}', '+{n}', '+{n}'],
  close: ['Fermer', 'Close', 'Schließen', 'Cerrar'],
  // les jours en toutes lettres, lundi d'abord : la légende du jour (« Lundi 21 déc. »), dans une phrase (« mercredi 14:00Z »)
  dayLong: [
    ['Lundi', 'Monday', 'Montag', 'Lunes'],
    ['Mardi', 'Tuesday', 'Dienstag', 'Martes'],
    ['Mercredi', 'Wednesday', 'Mittwoch', 'Miércoles'],
    ['Jeudi', 'Thursday', 'Donnerstag', 'Jueves'],
    ['Vendredi', 'Friday', 'Freitag', 'Viernes'],
    ['Samedi', 'Saturday', 'Samstag', 'Sábado'],
    ['Dimanche', 'Sunday', 'Sonntag', 'Domingo']
  ],
  dayLongInline: [
    ['lundi', 'Monday', 'Montag', 'lunes'],
    ['mardi', 'Tuesday', 'Dienstag', 'martes'],
    ['mercredi', 'Wednesday', 'Mittwoch', 'miércoles'],
    ['jeudi', 'Thursday', 'Donnerstag', 'jueves'],
    ['vendredi', 'Friday', 'Freitag', 'viernes'],
    ['samedi', 'Saturday', 'Samstag', 'sábado'],
    ['dimanche', 'Sunday', 'Sonntag', 'domingo']
  ]
};

/** La pastille d'une mission, qui mène à sa fiche ; « À affecter » la montre aussi (todo_view.js). */
export const PILL_STYLE = `a.cw-m{flex:none;white-space:nowrap;font-size:.85em;font-weight:700;padding:4px 8px;border:1px solid var(--sog-border);border-left:4px solid var(--sog-fg);background:var(--sog-surface-2);color:inherit;text-decoration:none;min-height:32px;display:inline-flex;align-items:center}`;

/** Le style de l'écran, porté par le module : les jetons du design, des cibles de 44 px, la couleur de chaque groupe en filet (--cp-c),
 *  jamais seule (le mot de la catégorie l'accompagne). Le bandeau de la semaine reprend les classes et les règles de « Mes
 *  disponibilités » (cp-week, cp-w) ; la rangée des jours, le bloc d'onglets du cadre (.f-tabs, aria-pressed). Le tableau à partir de
 *  760 px de large (requête de conteneur) : des colonnes égales (table-layout: fixed) ; chaque plage sur deux lignes fixes, le mot court
 *  puis l'heure — c'est la liste des mots courts (14 signes au plus, dispos.js SHORT_MAX) qui garantit qu'un mot tient sur sa ligne. */
const STYLE = `
.cw{container-type:inline-size;margin-bottom:var(--sog-gap,12px)}
.cw-in{display:flex;flex-direction:column;gap:var(--sog-gap,12px)}
.cw-top,.cw-phone{display:contents}
.cw-dow{order:1}
.cw-chk{order:2}
.cw-phone>h3,.cw-phone>.cw-list,.cw-phone>.cw-msg{order:3}
.cw-partial{font-size:.85em}
.cw-main{display:flex;flex-direction:column;gap:8px;min-width:0}
.cp-week{display:flex;align-items:center;gap:8px;background:var(--sog-surface);border:1px solid var(--sog-border);border-radius:var(--sog-radius);padding:6px}
.cp-week button{min-width:44px;min-height:44px}
.cp-w{flex:1;text-align:center;font-weight:700}
.cp-w small{display:block;font-weight:400;color:var(--sog-muted)}
.cw-dow.f-tabs{display:grid;grid-template-columns:repeat(7,minmax(44px,1fr));gap:4px;margin:0}
.cw-dow button{min-height:44px;padding:2px 0;white-space:nowrap}
.cw-dow button[aria-pressed=true]{font-weight:700;box-shadow:inset 0 -3px 0 currentColor}
.cw-chk{display:flex;gap:8px;align-items:center;min-height:44px}
.cw-chk input{width:20px;height:20px;margin:0}
.cw-msg{margin:0;color:var(--sog-muted)}
.cw-h3{margin:0;font-size:1em}
.cw-list,.cw-ml{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;background:var(--sog-surface);border:1px solid var(--sog-border);border-radius:var(--sog-radius)}
.cw-row+.cw-row,.cw-ml li+li{border-top:1px solid var(--sog-border)}
.cw-rh{display:flex;align-items:center;gap:8px;padding-right:12px}
.cw-pb{flex:1;min-width:0;display:flex;flex-direction:column;align-items:flex-start;gap:3px;min-height:56px;padding:8px 12px;border:0;border-radius:0;background:none;color:inherit;font:inherit;text-align:left}
.cw-pb>span:first-child b{font-size:1.05em}
.cw-tag{font-weight:400;font-size:.85em;margin-left:6px;padding:0 6px;border:1px solid var(--sog-ok);color:var(--sog-fg)}
.cw-rg{display:flex;flex-wrap:wrap;column-gap:5px;font-size:.85em;border-left:4px solid var(--cp-c,var(--sog-ok));padding-left:6px;min-width:0}
.cw-rg>span{min-width:0}
.cw-rg .cw-h{white-space:nowrap}
.cw-row[data-k=none] .cw-pb,.cw-none{color:var(--sog-muted)}
.cw-none{font-size:.85em}
${PILL_STYLE}
.cw-chips{flex:0 1 auto;min-width:0;max-width:65%;display:flex;flex-direction:column;align-items:flex-end;gap:4px;padding:6px 0}
.cw-chips a.cw-m{max-width:100%}
.cw-cl{display:block;overflow:hidden;min-width:0}
.cw-ci{display:block;margin-left:-1em;white-space:normal}
.cw-ci .cw-mi{display:inline-block;vertical-align:top;white-space:nowrap}
.cw-ci .cw-mi::before{content:'';display:inline-block;width:1em}
.cw-ci .cw-dot{display:inline-block;width:1em;text-align:center;text-indent:0}
.cw-ci .cw-tl{display:inline-block;vertical-align:top;max-width:100%;box-sizing:border-box;padding-left:1em;text-indent:-1em}
.cw-g,.cw-nb{white-space:nowrap}
.cw-det{display:flex;flex-direction:column;gap:6px;padding:0 12px 12px}
.cw-det .cw-rg{font-size:.95em}
.cw-full{display:block;flex-basis:100%;color:var(--sog-muted);font-size:.85em}
.cw-mis{margin:4px 0 0}
.cw-ml li{padding:10px 12px;display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.cw-desk{display:none}
@container (min-width:760px){
 .cw-top{display:flex;flex-direction:row;align-items:center;gap:8px}
 .cp-week{width:420px}
 .cw-phone{display:none}
 .cw-desk{display:grid;grid-template-columns:minmax(0,1fr);gap:12px;align-items:start}
 .cw-desk[data-open]{grid-template-columns:minmax(0,1fr) 260px}
 .cw-ml{max-width:520px}
}
.cw-grid{width:100%;border-collapse:collapse;table-layout:fixed;background:var(--sog-surface);border:1px solid var(--sog-border)}
.cw-grid th{font-weight:700;text-align:left;padding:6px 4px;font-size:.9em}
.cw-grid thead th{border-bottom:1px solid var(--sog-border)}
.cw-grid thead th:first-child{width:60px}
.cw-grid thead small{font-weight:400;color:var(--sog-muted);margin-left:4px}
.cw-grid tbody tr+tr>*{border-top:1px solid var(--sog-border)}
.cw-grid tbody th{vertical-align:top}
.cw-grid tbody th small{display:block;font-weight:400;color:var(--sog-muted);font-size:.8em}
.cw-grid tr[data-k=none] th b{color:var(--sog-muted)}
.cw-grid td{padding:1px;border-left:1px solid var(--sog-border);vertical-align:top}
.cw-c{display:flex;flex-direction:column;gap:3px;min-height:64px;font-size:.75em}
.cw-cell{display:flex;flex-direction:column;align-items:stretch;gap:3px;width:100%;min-height:44px;padding:2px;border:1px solid transparent;border-radius:0;background:none;color:inherit;font:inherit;text-align:left}
.cw-cell[aria-pressed=true]{border:2px solid var(--sog-accent);padding:1px}
.cw-cell .cw-rg{display:block;font-size:1em;padding-left:3px;border-left-width:3px}
.cw-cell .cw-rg>span{display:block}
.cw-more{color:var(--sog-muted)}
.cw-lib{align-self:flex-start;padding:0 4px;border:1px solid var(--sog-ok)}
.cw-c a.cw-m{display:block;font-size:1em;padding:2px 4px;white-space:normal;min-height:0;margin:0 2px}
.cw-c a.cw-m>span{display:block}
.cw-c a.cw-m .cw-dot{display:none}
.cw-c a.cw-m .cw-mt{font-weight:400}
.cw-c a.cw-m .cw-ci{display:block;margin-left:0}
.cw-c a.cw-m .cw-ci>span{display:block}
.cw-c .cw-ci .cw-mi::before{content:none}
.cw-c .cw-g{white-space:normal}
.cw-c .cw-ci .cw-tl{padding-left:0;text-indent:0}
.cw-c>.cw-none{font-size:1em;padding:0 4px}
.cw-side{background:var(--sog-surface);border:1px solid var(--sog-border);border-radius:var(--sog-radius)}
.cw-sh{display:flex;align-items:center;gap:8px;padding:6px 6px 6px 12px;border-bottom:1px solid var(--sog-border)}
.cw-sh b{flex:1}
.cw-sh button{min-width:44px;min-height:44px}
.cw-side .cw-det{padding:12px}
.cw-asw{display:flex;flex-direction:column;gap:6px;margin-top:6px}
.cw-as{align-self:flex-start;min-height:44px}
.cw-asq{min-height:44px;width:100%;box-sizing:border-box}
.cw-asl{list-style:none;margin:0;padding:0;border:1px solid var(--sog-border);background:var(--sog-surface)}
.cw-asl li+li{border-top:1px solid var(--sog-border)}
.cw-asl a{display:block;min-height:44px;box-sizing:border-box;padding:8px 10px;color:inherit;text-decoration:none}
.cw-asl a b{margin-right:6px}
.cw-ast{display:block;font-size:.85em}
.cw-ash{margin:0;font-size:.85em;color:var(--sog-muted)}
.cw-asp{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.cw-asp>span{flex-basis:100%}
.cw-asp button{min-height:44px;min-width:44px;font-size:1.15em}
.cw-asp button[aria-pressed=true]{background:var(--sog-accent);border-color:var(--sog-accent);color:var(--sog-accent-ink,#fff);font-weight:700}
${GSTYLE}${XSTYLE}${QSTYLE}${YSTYLE}`;

/** La vue « Semaine » montée dans el : { start(), stop() } ; start lit puis dessine, stop arrête les observateurs et les écouteurs.
 *  title : le titre du module ([fr, en, de, es], celui de meta.js), le h1 de la page. */
export function createWeekView(el, ctx, {
  title
} = {}) {
  const now = Date.now(),
    s = {
      alive: true,
      today: D.isoWeek(now),
      week: D.isoWeek(now),
      day: (new Date(now).getUTCDay() + 6) % 7, // le jour montré au téléphone (0 lundi … 6 dimanche) : aujourd'hui d'abord
      freeOnly: false,
      open: null, // le pilote et le jour ouverts : { p, d }
      hours: false, // le jour s.day est ouvert, heure par heure (SOG-1018) ; jamais en même temps qu'un pilote ou une plage
      judge: null, // ce que la journée demande à la règle : { weekOf, config }
      days: null, // les sept jours calculés : { at, list } (day.js daysOf) ; null : à refaire
      slot: null, // la plage commune ouverte : { a, b } ; jamais en même temps qu'un pilote
      slots: [], // les plages communes de la semaine (together.js slotsOfWeek), toutes ; la vue garde celles du seuil
      min: G.MIN_PILOTS, // « Au moins 2 pilotes »
      drafts: 0, // les affectations en brouillon
      cats: D.DEFAULT_CATEGORIES,
      models: new Map(), // les semaines relues, par pilote
      rows: [], // les lignes de la semaine (week.js weekRows)
      missions: [], // les affectations de la semaine (week.js missionsOfWeek)
      unread: [], // les pilotes dont le fichier de la semaine ne se lit pas (week_read.js) : dits, jamais « rien de déclaré »
      bad: false, // les affectations ne se lisent pas : on ne sait pas qui est pris
      index: null, // le document des affectations, tel que lu : la liste de L4b dit qui a déjà chaque mission
      ordered: null, // les missions du registre dans l'ordre de la liste (todo.js orderedMissions) ; null : à refaire au prochain dessin
      occupied: {}, // les occupations de la semaine (week.js occupationsOfWeek, L4)
      pick: null, // L4b : la liste des missions ouverte sous « Affecter à une mission… » : { p, d, k } (d : le jour, minuit UTC en ms ;
      // k : le morceau libre choisi, le premier d'office)
      q: '', // L4b : ce qui est cherché dans cette liste
      wantFocus: false, // L4b : le champ de recherche prend le focus au prochain dessin où il paraît
      reg: {
        state: 'idle' // L4b : le registre — 'idle' pas encore lu, 'wait', 'ok' (doc), 'missing'
      },
      loaded: false,
      seq: 0, // la lecture en cours : une lecture plus ancienne qui finit après ne dessine rien
      stops: []
    };
  const t = (row, v) => ctx.t(row, v),
    lang = () => t(['fr', 'en', 'de', 'es']), // la langue de l'écran
    li = () => Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(lang()));

  // ---------------------------------------------------------------- la lecture

  /** Lit la semaine montrée (week_read.js) : les catégories, les fichiers de tous les pilotes, les affectations. */
  async function load() {
    const seq = ++s.seq,
      week = s.week,
      {
        cats,
        config,
        models,
        unread,
        index: read
      } = await loadWeek(ctx.data, week),
      // les heures de ceux qui volent, comme la règle des brouillons les lit ; celles de la semaine suivante aussi, le dimanche soir
      weekOf = await weekDocs(ctx.data, weeksOf(Y.itemsOf(read?.doc ?? null, week)));
    if (!s.alive || seq !== s.seq) return false;
    s.judge = {
      weekOf,
      config
    };
    s.days = null;
    s.cats = cats;
    s.models = models;
    s.unread = unread;
    // l'index ne se lit pas : dit une fois ; les plages restent, personne n'est dit libre (l'ergonome, 30/12)
    if (!read && !s.bad) ctx.notify(t(RTX.badIndex), 'err', NOTE_BAD);
    s.bad = !read;
    const assignments = read?.doc ?? null;
    s.missions = K.missionsOfWeek(assignments, week);
    s.index = assignments;
    s.ordered = null;
    s.occupied = K.occupationsOfWeek(assignments, week);
    s.rows = K.weekRows({
      week,
      models,
      missions: s.missions,
      occupied: s.occupied,
      cats,
      unread,
      known: !s.bad
    });
    s.slots = s.bad ? [] : G.slotsOfWeek({
      models,
      occupied: s.occupied,
      cats
    });
    s.loaded = true;
    return true;
  }

  /** Les affectations en brouillon (SOG-1016) ; un fichier qui ne se lit pas est dit par « À affecter ». */
  async function countDrafts() {
    s.drafts = (await readDrafts(ctx.data)).drafts.length;
  }

  /** Relit puis redessine. */
  async function reload() {
    const [ok] = await Promise.all([load(), countDrafts()]);
    if (!ok) return;
    draw();
    wantRegistry();
  }

  /** L4b : lit le registre des missions (une fois ; de nouveau après une écriture), puis redessine ; illisible : une notification, la
   *  liste se referme. */
  async function readRegistry(quiet = false) {
    if (s.reg.state === 'ok' || s.reg.state === 'wait' || s.reg.state === 'missing') return;
    s.reg = {
      state: 'wait'
    };
    if (!quiet) draw();
    let got = null;
    try {
      got = await loadRegister(ctx.data);
    } catch {
      got = null;
    }
    if (!s.alive) return;
    s.ordered = null;
    s.days = null;
    s.reg = got || {
      state: 'idle',
      failed: true
    };
    if (!got && (!quiet || s.pick)) {
      s.pick = null;
      ctx.notify(t(TX.regUnreadable), 'err');
    }
    draw();
  }

  /** La journée demande le registre : ouverte, pour ce qui reste à affecter ; fermée, seulement quand la semaine a une mission retirée. Une plage
   *  commune ouverte aussi : ses missions possibles. */
  function wantRegistry() {
    if (s.bad || !s.loaded || s.reg.state !== 'idle') return;
    if (s.hours || s.slot || Y.withdrawnIn(s.index, s.week)) void readRegistry(!s.hours);
  }

  /** Les missions sans pilote, ou null tant que le registre n'est pas lu. */
  function unassigned() {
    try {
      return s.reg.state === 'ok' ? unassignedOf(s.reg.doc, s.index) : null;
    } catch {
      return null;
    }
  }

  /** Les sept jours, heure par heure ; refaits après une lecture, et après une minute (un vol part). [] sans affectations lisibles. */
  function days7() {
    const now = Date.now();
    if (s.bad || !s.judge) return [];
    if (!s.days || now - s.days.at > 6e4) s.days = {
      at: now,
      rest: Y.restOf(unassigned()),
      list: judged(s.index, now)
    };
    return s.days.list;
  }

  /** Les sept jours que donnerait cet index : celui qu'on a lu, ou ce qu'il serait après un déplacement. */
  const judged = (doc, now) => Y.daysOf({
    doc,
    week: s.week,
    facts: factsOf({
      index: doc,
      now,
      ...s.judge
    }),
    weekOf: s.judge.weekOf,
    cats: s.cats,
    now,
    open: unassigned()
  });

  // ---------------------------------------------------------------- les mots

  /** Ce que l'on dit d'un pilote sans plage ce jour-là : son fichier ne se lit pas, rien de la semaine, rien ce jour. */
  const noneWord = i => t(i.unread ? DTX.weekUnread : i.weekNone ? TX.nothing : TX.nothingDay);

  /** Une catégorie telle que l'écran la dit : son mot court, son libellé entier, la couleur de son groupe. */
  function catOf(id) {
    const c = D.catById(s.cats, id),
      g = D.groupById(c?.group);
    return {
      short: c ? D.shortLabel(c, li()) : String(id),
      label: c ? c.label[li()] || c.label[0] : String(id),
      color: g ? g.color : 'var(--sog-muted)'
    };
  }

  /** Le jour de la semaine (0 lundi … 6 dimanche) d'un instant UTC. */
  const dow = ms => (new Date(ms).getUTCDay() + 6) % 7;
  /** « lun. 21 » (avec le mois : « lun. 21 déc. »), les mots de « Mes disponibilités ». */
  const dayText = (ms, month = false) => t(month ? DTX.dayDateMonth : DTX.dayDate, {
    w: DTX.dayInline[dow(ms)][li()],
    d: new Date(ms).getUTCDate(),
    m: DTX.months[new Date(ms).getUTCMonth()][li()]
  });
  /** « Lundi 21 déc. » : la légende du jour au téléphone, le nom entier d'un bouton de jour. */
  const dayLong = ms => t(TX.dayLongDate, {
    w: TX.dayLong[dow(ms)][li()],
    d: new Date(ms).getUTCDate(),
    m: DTX.months[new Date(ms).getUTCMonth()][li()]
  });
  const dayView = createDayView({
      t,
      dayLong
    }),
    move = createMove(el, {
      ctx,
      t,
      z: dayView.z,
      left: dayView.count,
      shown: () => s.hours ? days7()[s.day] : null,
      index: () => s.index,
      judged: doc => judged(doc, Date.now())[s.day],
      draw: () => draw(),
      reload: () => reload()
    });
  /** « Libres ensemble » dans la langue de l'écran, et les plages au seuil choisi. */
  const together = createTogether({
      t,
      li,
      dayText,
      cats: () => s.cats,
      // la seule liste des brouillons est dans « À affecter » : ici, la ligne qui y mène, la plage gardée ; puis ses missions possibles
      below: slot => draftsLine(t, s.drafts, slotHref('todo', slot)) + possible.html(slot)
    }),
    slotsShown = () => s.slots.filter(x => x.pilots.length >= s.min),
    openSlot = () => s.slot && slotsShown().find(x => x.a === s.slot.a && x.b === s.slot.b) || null;
  const possible = createPossible(el, {
    ctx,
    t,
    lang,
    week: () => s,
    words: {
      wait: TX.regWait,
      unread: TX.regUnreadable,
      none: TX.regNone
    },
    redraw: () => draw()
  });
  /** L'initiale d'un jour dans la langue de la page (Intl, weekday « narrow ») : « L », « M », « J »… */
  const initial = ms => new Intl.DateTimeFormat(lang(), {
    weekday: 'narrow',
    timeZone: 'UTC'
  }).format(ms);
  /** Les heures d'un morceau, « 18–22Z », ou « journée » pour une journée entière. */
  const hours = (x, d) => x.whole ? t(DTX.dayWord) : K.hoursOf(x, d);
  /** Une plage en mots : le filet de son groupe, son mot court, ses heures (sur deux lignes dans une case du tableau) ; le libellé entier
   *  en `title` ; full : le libellé entier écrit dessous aussi (la ligne ouverte, le volet). */
  function rangeHtml(x, d, full = false) {
    const c = catOf(x.cat);
    return `<span class="cw-rg" style="--cp-c:${c.color}" title="${esc(`${c.label} ${hours(x, d)}`)}"><span class="cw-w">${esc(c.short)}</span> <span class="cw-h">${esc(hours(x, d))}</span>${full && c.label !== c.short ? `<span class="cw-full">${esc(c.label)}</span>` : ''}</span>`;
  }
  /** La pastille d'une mission, un lien vers sa fiche : « X-901A · 19:00Z » sur une ligne au téléphone ; dans une case du tableau,
   *  l'identifiant puis l'heure dessous, sans point médian (le style cache .cw-dot). time = false : « X-901A » seul. */
  function missionLink(m, time = true) {
    const c = K.chipOf(m);
    return `<a class="cw-m" href="${esc(c.href)}" title="${esc(t(TX.openMission, { m: c.id }))}"><span class="cw-mi">${esc(c.id)}</span>${time ? `<span class="cw-dot"> · </span><span class="cw-mt">${esc(c.time)}</span>` : ''}</a>`;
  }

  /** Les mots d'une pastille d'occupation : [le mot, [les morceaux de l'heure]] — « X-901A », [« 19:00Z »] ; « X-901A »,
   *  [« astreinte 19–23Z »] ; « X-905A », [« convoyage 15:00Z », « décollage 19:00Z »] (il convoie lui-même) ; « Convoyage », [« 15:00Z »]
   *  (le convoyeur d'un autre pilote). */
  function chipWords(c) {
    if (c.kind === 'ferry') return [t(TX.kindFerry), [c.ferry]];
    const bits = c.ferry ? [t(TX.chipFerry, {
      h: c.ferry
    })] : [];
    if (c.kind === 'standby') bits.push(t(TX.chipStandby, {
      h: c.span
    }));
    else bits.push(bits.length ? t(TX.takeoff, {
      h: c.takeoff
    }) : c.takeoff);
    return [c.id, bits];
  }
  /** Une pastille en texte (l'étiquette d'une case) : « X-905A convoyage 15:00Z, décollage 19:00Z ». */
  const chipText = c => {
    const [w, bits] = chipWords(c);
    return `${w} ${bits.join(', ')}`;
  };
  /** La pastille d'une occupation, un lien vers la fiche de sa mission : « X-901A · astreinte 19–23Z » sur UNE ligne au téléphone si
   *  elle tient ; sinon le mot sur la première ligne et l'heure dessous, sans point médian (l'heure, un bloc en ligne d'un tenant,
   *  .cw-tl, passe entière à la ligne et son point la commence : .cw-ci recule d'1 em dans .cw-cl qui coupe ce qui dépasse ; ses lignes suivantes
   *  rentrent d'1 em) ; jamais coupée en milieu de mot (« convoyage 15:00Z » d'un tenant, .cw-g ; dans une case, l'heure « 19–23Z »
   *  d'un tenant, .cw-nb). Pas de flex-wrap : Chromium mesure mal la largeur d'un flex à
   *  plusieurs lignes (la plus large de ses pièces, pas leur somme). Dans une case du tableau, le mot puis l'heure dessous. */
  function occLink(o) {
    const c = K.occChipOf(o),
      [w, bits] = chipWords(c),
      nb = b => esc(b).replace(/\d{1,2}(?::\d\d)?(?:–\d{1,2}(?::\d\d)?)?Z/g, '<span class="cw-nb">$&</span>'), // l'heure ne se coupe jamais
      time = bits.map((b, k) => `<span class="cw-g">${nb(b)}${k < bits.length - 1 ? ',' : ''}</span>`).join(' ');
    return `<a class="cw-m" data-kind="${esc(c.kind)}" href="${esc(c.href)}" title="${esc(t(TX.openMission, { m: c.id }))}"><span class="cw-cl"><span class="cw-ci"><span class="cw-mi">${esc(w)}</span><span class="cw-tl"><span class="cw-dot">\u00a0·\u00a0</span><span class="cw-mt">${time}</span></span></span></span></a>`;
  }

  // ---------------------------------------------------------------- le dessin

  /** Le bandeau de la semaine, celui de « Mes disponibilités » : « ‹ », « Semaine 52 / du lun. 21 au dim. 27 déc. (UTC) », « › ». */
  function weekHtml() {
    const mon = D.weekStart(s.week),
      sun = mon + 6 * DAY,
      other = new Date(mon).getUTCMonth() !== new Date(sun).getUTCMonth();
    return `<div class="cp-week"><button type="button" data-do="prev" aria-label="${esc(t(DTX.prevWeek))}" title="${esc(t(DTX.prevWeek))}">‹</button>
      <span class="cp-w" data-week="${esc(s.week)}">${esc(t(DTX.weekTitle, { n: String(+s.week.slice(6)) }))}<small>${esc(t(DTX.weekSpan, {
        a: dayText(mon, other),
        b: dayText(sun, true)
      }))}</small></span><button type="button" data-do="next" aria-label="${esc(t(DTX.nextWeek))}" title="${esc(t(DTX.nextWeek))}">›</button></div>`;
  }

  /** La ligne d'une mission dans le détail : « X-901A Recherche en mer · décollage 19:00Z · EC25 » (l'objet et l'aéronef s'ils sont lus). */
  function missionLine(m) {
    const when = t(m.takeoff ? TX.takeoff : TX.standby, {
      h: fmtZ(m.at)
    });
    return `<p class="cw-mis"><b>${esc(m.mission)}</b>${m.title ? ` ${esc(m.title)}` : ''} · ${esc(when)}${m.type ? ` · ${esc(m.type)}` : ''}</p>`;
  }

  /** Une occupation en mots dans le détail — ce que dit sa pastille : la mission du pilote par sa ligne (objet, décollage, aéronef),
   *  puis le convoyage qu'il vole lui-même avant, puis son astreinte ; le convoyage pour un autre pilote par sa phrase. */
  function occLine(o, info) {
    const ferry = (at, route) => `<p class="cw-mis" data-occ="ferry">${esc(t(route ? TX.ferryFor : TX.ferryForNoRoute, {
      m: o.mission,
      r: route.replace(/ → /g, '\u00a0→\u00a0'), // la route ne se coupe jamais (« LFXD → LFXC » sur une ligne)
      h: fmtZ(at)
    }))}</p>`;
    if (o.kind === 'ferry') return ferry(o.ferryAt ?? o.from, o.route);
    const line = missionLine(info.missions.find(m => m.mission === o.mission) || {
        mission: o.mission,
        at: o.takeoff ?? o.from,
        takeoff: true
      }),
      self = o.ferryAt !== null ? ferry(o.ferryAt, o.route) : '',
      standby = o.kind === 'standby' ? `<p class="cw-mis" data-occ="standby">${esc(t(TX.standbyFor, {
        m: o.mission,
        a: fmtZ(o.readyAt ?? o.from),
        b: fmtZ(o.endAt ?? o.to)
      }))}</p>` : '';
    return line + self + standby;
  }

  /** L4b : « Affecter à une mission… » d'un pilote un jour (tout pilote de la journée, point 3), et sous lui, ouverte, la ligne du jour
   *  (l'heure, ses morceaux libres au choix, ou le jour seul), puis la liste des missions du registre — chacune un lien vers « Affecter
   *  cette mission » de Missions, le pilote et le jour (ou l'heure) pré-remplis. */
  function assignHtml(info, d, where) {
    const open = s.pick?.p === info.p && s.pick.d === d,
      btn = `<button type="button" class="cw-as" data-do="assign" data-p="${esc(info.p)}" data-day="${d}" aria-expanded="${open}">${esc(t(TX.assign))}</button>`;
    if (!open) return `<div class="cw-asw" data-assign="${esc(info.p)}">${btn}</div>`;
    let body;
    if (s.reg.state !== 'ok' && s.reg.state !== 'missing') body = `<p class="cw-msg" data-reg-wait>${esc(t(TX.regWait))}</p>`;
    else {
      // plusieurs morceaux libres ce jour-là : la ligne devient le choix, un bouton par morceau, le premier d'office (point 2, 24/12) ;
      // un seul : la ligne dit son heure. at : le début du morceau choisi, null pour le jour seul (une journée entière)
      const slots = info.slots || [],
        k = Math.min(Math.max(0, s.pick.k | 0), Math.max(0, slots.length - 1)),
        at = slots.length ? slots[k].at : info.at,
        all = K.missionChoices(s.ordered ??= orderedMissions(s.reg.doc, s.index), s.q),
        words = {
          p: info.p,
          d: dayText(d, true)
        },
        when = slots.length > 1 ? `<div class="cw-ash cw-asp" data-assign-when role="group"><span>${esc(t(TX.assignPick, words))}</span>${slots.map((x, i) => `<button type="button" data-do="slot" data-slot="${i}" data-k="aw-slot-${i}" data-i="${where}" aria-pressed="${i === k}">${esc(x.hours)}</button>`).join('')}</div>` : `<p class="cw-ash" data-assign-when>${esc(at !== null ? t(TX.assignAt, { ...words, h: fmtZ(at) }) : t(TX.assignDay, words))}</p>`;
      body = !all.total ? `<p class="cw-msg" data-reg-none>${esc(t(TX.regNone))}</p>` : `${when}
        <input type="search" class="cw-asq" data-do="q" data-k="aw-q" data-i="${where}" value="${esc(s.q)}" placeholder="${esc(t(TX.findMission))}" aria-label="${esc(t(TX.findMission))}" maxlength="40">
        ${all.list.length ? `<ul class="cw-asl" data-missions>${all.list.map(m => `<li><a href="${esc(K.assignHref(m.id, info.p, d, at))}" data-mission="${esc(m.id)}" title="${esc(t(TX.assignTo, { p: info.p, m: m.id }))}"><b>${esc(m.id)}</b>${esc(m.title)}${m.pilots.length ? `<span class="cw-ast" data-taken>${esc(t(TX.taken, { p: m.pilots.join(', ') }))}</span>` : ''}</a></li>`).join('')}</ul>` : `<p class="cw-msg" data-reg-nomatch>${esc(t(TX.regNoMatch))}</p>`}
        ${all.more ? `<p class="cw-msg" data-reg-more>${esc(t(TX.regMore, { n: all.more }))}</p>` : ''}`;
    }
    return `<div class="cw-asw" data-assign="${esc(info.p)}">${btn}${body}</div>`;
  }

  /** Le détail d'un pilote un jour — UN composant pour la ligne ouverte du téléphone et le volet du tableau : toutes ses plages du jour
   *  (le libellé entier dessous), puis ses occupations en mots, par heure, puis « Affecter à une mission… » s'il est libre (L4b).
   *  `said` : la ligne du téléphone dit déjà l'état vide ; where : 'phone' ou 'side' (le champ de recherche retrouvé après un rendu). */
  function detailHtml(info, d, said = false, where = 'side') {
    // rien de la semaine : son nom le dit déjà, une fois (weekNone) ; rien ce jour seulement : le volet le dit, la ligne du téléphone aussi
    // au téléphone, la ligne dit déjà les plages du jour (entières, une fois ouverte) : le détail ne les répète pas — sinon un blanc sous
    // le nom (le bouton de la ligne garde sa hauteur) les séparait de lui
    const ranges = where === 'phone' ? '' : info.pieces.length ? info.pieces.map(x => rangeHtml(x, d, true)).join('') : said || (info
        .weekNone && !info.unread) ? '' : `<span class="cw-none">${esc(noneWord(info))}</span>`,
      occ = info.occ.length ? info.occ.map(o => occLine(o, info)).join('') : s.bad ? '' : `<p class="cw-mis cw-none">${esc(t(TX.noMissionDay))}</p>`;
    return `<div class="cw-det" data-det="${esc(info.p)}">${ranges}${occ}${assignHtml(info, d, where)}</div>`;
  }

  /** La rangée des sept jours : au téléphone, et sur le jour ouvert d'un écran large ; where : le bouton touché garde le focus (keepScroll), Échap marche. */
  function dowHtml(where) {
    return `<div class="f-tabs cw-dow" role="group" aria-label="${esc(t(DTX.days))}">${Array.from({ length: 7 }, (_, k) => {
      const ms = D.weekStart(s.week) + k * DAY;
      return `<button type="button" data-do="day" data-d="${k}" data-k="cw-dow-${k}" data-i="${where}" aria-pressed="${k === s.day}" title="${esc(dayLong(ms))}" aria-label="${esc(dayLong(ms))}">${esc(`${initial(ms)} ${new Date(ms).getUTCDate()}`)}</button>`;
    }).join('')}</div>`;
  }

  /** Le téléphone : la rangée des sept jours, le jour choisi, ses pilotes dans l'ordre des rangs, une ligne ouverte en place. */
  function phoneHtml() {
    const d = D.weekStart(s.week) + s.day * DAY,
      list = K.dayList(s.rows, s.day, s.freeOnly && !s.bad),
      hours = days7()[s.day];
    const rows = list.map(i => {
      const open = s.open?.p === i.p && s.open.d === s.day,
        // la ligne est celle du JOUR : sans plage ce jour, UN état sur la ligne — « rien de déclaré » si la semaine entière est vide,
        // sinon « Rien de déclaré ce jour. » ; il reste sur la ligne ouverte, que le détail ne répète pas (jamais de ligne nue)
        words = i.pieces.length ? i.pieces.map(x => rangeHtml(x, d, open)).join('') : `<span class="cw-none">${esc(noneWord(i))}</span>`;
      return `<li class="cw-row" data-p="${esc(i.p)}" data-k="${['free', 'occupied', 'other', 'none'][i.rank]}"><div class="cw-rh"><button type="button" class="cw-pb" data-do="pilot" data-p="${esc(i.p)}" data-d="${s.day}" aria-expanded="${open}">
        <span><b>${esc(i.p)}</b>${i.free ? `<span class="cw-tag">${esc(t(TX.free))}</span>` : ''}</span>${words}</button>${i.occ.length ? `<span class="cw-chips">${i.occ.map(occLink).join('')}</span>` : ''}</div>${open ? detailHtml(i, d, true, 'phone') : ''}</li>`;
    }).join('');
    return `<div class="cw-phone">${dowHtml('phone')}<h3 class="cw-h3" data-day="${s.day}">${esc(dayLong(d))}</h3>${hours ? dayView.phone(hours, s.hours, s.days.rest) : ''}${s.bad ? '' : together.phone(slotsShown().filter(x => x.day === d), s.min, s.slot)}
      ${rows ? `<ul class="cw-list">${rows}</ul>` : `<p class="cw-msg">${esc(t(TX.noFreeDay))}</p>`}${partialHtml()}</div>`;
  }

  /** Une case du tableau : ses plages (trois au plus, puis « +n »), « libre », ses missions, et « rien de déclaré » sous la mission d'un
   *  jour sans déclaration. Toucher la case ouvre la journée dans le volet ; une mission est un lien vers sa fiche. */
  function cellHtml(i, d, k) {
    const shown = i.pieces.slice(0, LINES),
      rest = i.pieces.slice(LINES),
      more = rest.length ? `<span class="cw-more" title="${esc(rest.map(x => `${catOf(x.cat).label} ${hours(x, d)}`).join(', '))}">${esc(t(TX.more, { n: rest.length }))}</span>` : '',
      words = [...i.pieces.map(x => `${catOf(x.cat).label} ${hours(x, d)}`), ...i.occ.map(o => chipText(K.occChipOf(o)))].join(', ') || t(i.unread ?
        TX.unread : TX.nothing),
      on = s.open?.p === i.p && s.open.d === k;
    return `<td><div class="cw-c"><button type="button" class="cw-cell" data-do="cell" data-p="${esc(i.p)}" data-d="${k}" aria-pressed="${on}" aria-label="${esc(`${i.p}, ${dayText(d)} : ${words}`)}">${shown.map(x => rangeHtml(x, d)).join('')}${more}${i.free ? `<span class="cw-lib">${esc(t(TX.free))}</span>` : ''}</button>${i.occ.map(occLink).join('')}</div></td>`;
  }

  /** L'en-tête d'un jour : un bouton qui l'ouvre heure par heure, avec ce qui reste à y régler ; du texte quand les affectations ne se lisent pas. */
  function dayHead(d, k) {
    const words = `${esc(DTX.dayHead[k][li()])}<small>${new Date(d).getUTCDate()}</small>`,
      day = days7()[k],
      n = day?.todo.length;
    return `<th scope="col">${day ? `<button type="button" class="cw-dh" data-do="hours" data-d="${k}" title="${esc(dayLong(d))}">${words}${n ? `<span class="cd-n">${esc(dayView.count(n))}</span>` : ''}</button>` : words}</th>`;
  }

  /** L'écran large : la semaine en tableau (une ligne par pilote), la journée touchée dans un volet à droite ; ou un jour, heure par heure. */
  function deskHtml() {
    const hours = s.hours && days7()[s.day];
    if (hours) {
      const mv = move.view(hours);
      return `<div class="cw-desk">${dayView.desk(mv.day, dowHtml('desk'), s.days.rest, mv)}</div>`;
    }
    const mon = D.weekStart(s.week),
      days = Array.from({
        length: 7
      }, (_, k) => mon + k * DAY),
      rows = K.weekList(s.rows, s.freeOnly && !s.bad);
    const head = `<tr><th scope="col">${esc(t(TX.pilot))}</th>${days.map(dayHead).join('')}</tr>${s.bad ? '' : together.head(slotsShown(), s.min, s.slot, days)}`,
      body = rows.map(r => `<tr data-p="${esc(r.p)}" data-k="${r.none ? 'none' : 'some'}"><th scope="row"><b>${esc(r.p)}</b>${r.none ? `<small class="cw-none">${esc(t(r.unread ? TX.unread : TX.nothing))}</small>` : ''}</th>${r.days.map((i, k) => cellHtml(i, days[k], k)).join('')}</tr>`).join(''),
      o = s.open,
      info = o && s.rows.find(r => r.p === o.p)?.days[o.d],
      slot = info ? null : openSlot(),
      aside = (name, body) => `<aside class="cw-side" data-side><div class="cw-sh"><b>${name}</b><button type="button" data-do="close" aria-label="${esc(t(TX.close))}" title="${esc(t(TX.close))}">✕</button></div>${body}</aside>`,
      side = info ? aside(`${esc(o.p)} · ${esc(dayText(days[o.d], true))}`, detailHtml(info, days[o.d])) : slot ? aside(together.sideTitle(slot), together.detail(slot)) : '';
    return `<div class="cw-desk"${side ? ' data-open' : ''}><div class="cw-main">${rows.length ? `<table class="cw-grid"><thead>${head}</thead><tbody>${body}</tbody></table>` : `<p class="cw-msg">${esc(t(TX.noFreeWeek))}</p>`}${partialHtml()}</div>${side}</div>`;
  }

  /** La ligne discrète qui dit la coupe : seuls les pilotes qui ont déclaré une plage ou ont une mission paraissent (pas de registre des
   *  pilotes dans la V3). */
  function partialHtml() {
    return `<p class="cw-msg cw-partial" data-partial>${esc(t(TX.partial))}</p>`;
  }

  /** Une semaine où personne n'a rien déclaré : la phrase (pas quand un fichier ne se lit pas : la ligne du dessus dit lequel), puis les pilotes qui ont une mission (« GHI · X-907A · mercredi 14:00Z »). */
  function emptyHtml() {
    const list = s.missions.filter(m => m.role !== 'convoyage'); // les missions ; un convoyage se lit dans la Semaine
    return `${s.unread.length ? '' : `<p class="cw-msg" data-empty-msg>${esc(t(TX.noneWeek))}</p>`}${list.length ? `<h3 class="cw-h3">${esc(t(TX.withMission))}</h3><ul class="cw-ml">${list.map(m => `<li><b>${esc(m.pilot)}</b> · ${missionLink(m, false)} · ${esc(TX.dayLongInline[dow(m.at)][li()])} ${esc(fmtZ(m.at))}</li>`).join('')}</ul>` : s.bad ? '' : `<p class="cw-msg">${esc(t(TX.noMissionWeek))}</p>`}${list.length ? partialHtml() : ''}`;
  }

  /** L'écran entier : le titre, la semaine (et « Cette semaine »), « Libres seulement », le jour ou le tableau. */
  function html() {
    const empty = !s.rows.some(r => !r.none) && !(s.hours && !s.bad); // un jour ouvert le reste d'une semaine à l'autre
    return `<style>${STYLE}</style><h1${ctx.titled ? ' class="f-sr"' : ''}>${esc(t(title))}</h1>
      <section class="cw" data-view="week"${empty ? ' data-empty' : ''}${s.hours ? ' data-hours' : ''}${s.loaded ? ' data-loaded' : ''}><div class="cw-in"><h2 class="f-sr">${esc(t(TX.tab))}</h2>
      <div class="cw-top">${weekHtml()}${s.week !== s.today ? `<button type="button" data-do="today">${esc(t(DTX.thisWeek))}</button>` : ''}
      ${s.loaded && days7().some(d => d.missions.length) ? dayView.copyHtml('week', 'top') : ''}
      ${empty || !s.loaded || s.bad ? '' : `<label class="cw-chk"><input type="checkbox" data-do="free"${s.freeOnly ? ' checked' : ''}> ${esc(t(TX.freeOnly))}</label>`}</div>
      ${s.loaded && s.bad ? `<p class="cw-msg" data-unread>${esc(t(TX.noFree))}</p>` : ''}${s.loaded ? unreadHtml(t, s.unread) : ''}
      ${!s.loaded ? '' : empty ? emptyHtml() : phoneHtml() + deskHtml()}</div></section>`; // rien avant la première lecture : jamais « personne » à tort
  }

  /** Dessine l'écran (défilement et champ en cours gardés) ; L4b : le champ « Chercher une mission » prend le focus dès qu'il paraît
   *  après « Affecter à une mission… », sauf si l'utilisateur l'a mis ailleurs entre-temps (hors de la page, ou ailleurs que le bouton). */
  function draw() {
    if (!s.alive) return;
    const before = document.activeElement;
    keepScroll(el, () => {
      el.innerHTML = html();
    });
    if (!s.wantFocus) return;
    const free = !before || before === document.body || before === el || !!before.closest?.('.cw-asw'),
      field = [...el.querySelectorAll('.cw-asq')].find(x => x.offsetParent !== null);
    if (!free) s.wantFocus = false; // le focus est ailleurs : il y reste
    else if (field) {
      s.wantFocus = false;
      field.focus({
        preventScroll: true
      });
    }
  }

  // ---------------------------------------------------------------- les gestes

  /** Ouvre une plage commune, la referme (null), ou ne fait que fermer le pilote ouvert ; l'adresse la porte, et le jour ouvert heure par heure,
   *  sans remonter le module : le retour depuis « À affecter » ou la fiche d'une mission les retrouve. Rien quand l'adresse n'est plus celle de la Semaine. */
  function setSlot(slot) {
    s.slot = slot;
    if (slot) {
      s.hours = false;
      possible.opened();
      wantRegistry();
    }
    const [id, query = ''] = location.hash.slice(1).split('?'),
      q = new URLSearchParams(query);
    if (id !== 'cpco' || q.get('view') !== 'week') return;
    q.delete('slot');
    q.delete('day');
    if (s.hours) q.set('day', Y.dayText(D.weekStart(s.week) + s.day * DAY));
    const hash = `#cpco?${q}${slot ? `&slot=${encodeURIComponent(G.slotText(slot))}` : ''}`;
    if (location.hash !== hash) history.replaceState(history.state, '', hash);
  }

  /** Change de semaine (n : -1, +1 ; 0 : la semaine courante), relit, redessine ; le jour de la semaine montré reste le même. */
  function go(n) {
    s.week = n ? D.shiftWeek(s.week, n) || s.week : s.today;
    s.open = null;
    s.judge = null;
    s.days = null;
    setSlot(null);
    s.loaded = false;
    s.rows = [];
    s.slots = [];
    s.unread = [];
    s.missions = [];
    s.occupied = {};
    draw();
    return reload();
  }

  /** Ouvre le jour s.day heure par heure, ou revient à la semaine ; sur un écran large, le bouton touché s'en va : son pendant prend le focus. */
  function showHours(on) {
    s.hours = on;
    s.open = null;
    setSlot(null);
    draw();
    const next = el.querySelector(on ? '.cw-desk [data-do=week]' : `.cw-dh[data-d="${s.day}"]`);
    if (next?.offsetParent) next.focus({
      preventScroll: true
    });
    wantRegistry();
  }

  /** Copie l'ordre de vol du jour montré ou de la semaine (SOG-1035) ; refusée, le texte paraît sous le bouton, à copier soi-même. */
  function copyOrder(b, what) {
    const days = days7(),
      text = dayView.order(what === 'copyday' ? days.slice(s.day, s.day + 1) : days);
    return text && copyAndTell({
      notify: (said, kind) => ctx.notify?.(said, kind, {
        key: 'cpco-copy' // une seule note de copie : la dernière remplace celle d'avant
      })
    }, text, {
      ok: t(YTX[`${what}Done`]),
      manual: t(YTX.copyManual),
      box: b.nextElementSibling
    });
  }

  /** Les clics de l'écran (un seul écouteur) ; un lien de mission suit son adresse (le cadre ouvre la fiche). */
  function onClick(e) {
    if (move.clicked(e)) return;
    const b = e.target.closest('[data-do]');
    if (!b || !el.contains(b) || possible.act(b)) return;
    const what = b.dataset.do;
    // on quitte ce jour : ce qui attendait est abandonné, et dit
    if (['prev', 'next', 'today', 'day', 'hours', 'week'].includes(what)) move.leave();
    if (what === 'prev') return void go(-1);
    if (what === 'next') return void go(1);
    if (what === 'today') return void go(0);
    if (what === 'day') {
      s.day = Math.min(6, Math.max(0, +b.dataset.d || 0));
      s.open = null;
      setSlot(null);
      return draw();
    }
    if (what === 'hours') { // un jour, heure par heure : l'en-tête du tableau, ou la ligne du téléphone, qui le referme aussi
      if (b.dataset.d) s.day = Math.min(6, Math.max(0, +b.dataset.d || 0));
      return showHours(!!b.dataset.d || !s.hours);
    }
    if (what === 'week') return showHours(false);
    if (what === 'copyday' || what === 'copyweek') return void copyOrder(b, what);
    if (what === 'close') {
      s.open = null;
      setSlot(null);
      return draw();
    }
    if (what === 'together') { // une plage commune ; la toucher de nouveau la referme
      const x = G.slotOf(b.dataset.slot);
      s.open = null;
      setSlot(x && !(s.slot?.a === x.a && s.slot.b === x.b) ? x : null);
      return draw();
    }
    if (what === 'assign') { // L4b : la liste des missions sous le bouton ; le toucher de nouveau la referme
      const p = b.dataset.p,
        d = +b.dataset.day;
      s.pick = s.pick?.p === p && s.pick.d === d ? null : {
        p,
        d,
        k: 0
      };
      s.q = '';
      s.ordered = null; // l'ordre dépend de l'heure : une retirée à venir devient passée
      s.wantFocus = !!s.pick; // le champ prendra le focus dès qu'il paraît (draw), le registre lu
      draw();
      if (s.pick) void readRegistry();
      return;
    }
    if (what === 'slot') { // L4b point 2 : un autre morceau libre — l'heure des liens de mission change
      if (s.pick) s.pick.k = Math.max(0, +b.dataset.slot || 0);
      return draw();
    }
    if (what === 'pilot' || what === 'cell') {
      const p = b.dataset.p,
        d = +b.dataset.d;
      s.open = s.open?.p === p && s.open.d === d ? null : {
        p,
        d
      }; // toucher la ligne ouverte la referme
      setSlot(null);
      draw();
    }
  }

  /** L4b : la recherche dans la liste des missions, à chaque frappe (le champ en cours est gardé par keepScroll). */
  function onInput(e) {
    if (e.target.dataset?.do !== 'q') return;
    s.q = String(e.target.value || '').slice(0, 40);
    draw();
  }

  /** « Libres seulement », et le seuil de « Libres ensemble », gardé sur l'appareil (un refus d'écrire ne change rien à l'écran). */
  function onChange(e) {
    if (e.target.dataset?.do === 'min') {
      s.min = G.minOf(+e.target.value);
      if (!openSlot()) setSlot(null);
      void Promise.resolve().then(() => ctx.data.put(KEEP, {
        min: s.min
      })).catch(() => {});
      return draw();
    }
    if (e.target.dataset?.do !== 'free') return;
    s.freeOnly = e.target.checked;
    s.open = null;
    draw();
  }

  /** Échap ferme le volet, ou le jour ouvert ; le bouton touché est parti au dessin et la page a repris le focus : la touche compte aussi de là. */
  function onKey(e) {
    if (e.target !== document.body && !el.contains(e.target)) return;
    if (e.key === 'Escape' && s.hours) return showHours(false);
    if (e.key === 'Escape' && (s.open || s.slot)) {
      s.open = null;
      setSlot(null);
      draw();
    }
  }

  /** Le titre suit l'en-tête du téléphone (ctx.titled). */
  const onTitled = () => el.querySelector(':scope > h1')?.classList.toggle('f-sr', !!ctx.titled);

  return {
    /** Lit, dessine, puis suit les écritures : une déclaration de n'importe quel pilote, une affectation, les catégories. */
    async start() {
      el.addEventListener('click', onClick);
      el.addEventListener('change', onChange);
      el.addEventListener('input', onInput);
      document.addEventListener('keydown', onKey);
      window.addEventListener('frame-titled', onTitled);
      move.start();
      possible.start();
      const asked = G.slotOf(ctx.query?.slot); // une plage dans l'adresse : sa semaine, son jour, elle ouverte
      if (asked) {
        s.week = D.isoWeek(asked.a);
        s.day = dow(asked.a);
        s.slot = asked;
      }
      const day = Y.dayOfText(ctx.query?.day); // un jour dans l'adresse : ouvert heure par heure
      if (!asked && Number.isFinite(day)) {
        s.week = D.isoWeek(day);
        s.day = dow(day);
        s.hours = true;
      }
      s.min = G.minOf((await Promise.resolve().then(() => ctx.data.get(KEEP)).catch(() => null))?.min);
      if (!s.alive) return;
      await Promise.all([load(), countDrafts()]);
      if (!s.alive) return;
      if (s.slot) possible.opened();
      draw();
      wantRegistry();
      for (const p of [PREFIX, ASSIGNMENTS, CONFIG, DRAFTS]) {
        const stop = ctx.data.watch(p, () => void reload());
        if (typeof stop === 'function') s.stops.push(stop);
      }
      // L4b : le registre réécrit se relit au prochain « Affecter à une mission… » (tout de suite si la liste est ouverte)
      const stopReg = ctx.data.watch(REGISTRY, () => {
        s.reg = {
          state: 'idle'
        };
        if (s.pick) void readRegistry();
        else wantRegistry();
      });
      if (typeof stopReg === 'function') s.stops.push(stopReg);
    },
    /** Arrête tout ; une lecture encore en cours ne dessine plus rien. */
    stop() {
      s.alive = false;
      move.stop();
      possible.stop();
      s.stops.forEach(f => f());
      s.stops = [];
      el.removeEventListener('click', onClick);
      el.removeEventListener('change', onChange);
      el.removeEventListener('input', onInput);
      document.removeEventListener('keydown', onKey);
      window.removeEventListener('frame-titled', onTitled);
    }
  };
}
