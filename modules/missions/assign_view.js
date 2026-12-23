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
//   · les pilotes libres (SOG-0826 L3, la lecture de l'ergonome du 23/12) : au-dessus du champ Pilote, la règle de « libre » de la
//     Semaine de Coordination (modules/cpco/free.js freeOn, un contrat : N320 et les cas d'« Affecter »), au jour ET à l'heure lus aux
//     champs Décollage (UTC), redessinés quand ils changent. « Disponibles à {heure} » d'abord, puis, plus discret, « Libres à d'autres
//     heures ce jour » ; une liste à choisir du design (.f-list de .f-item, 44 px) : toucher un pilote remplit le champ Pilote (marqué
//     aria-pressed), le retoucher le désélectionne et vide le champ. Pris = une affectation non annulée ce jour-là, de n'importe quelle
//     mission (assign.js busyOn). Lus : disponibilites/<TRI>/<semaine>.json et config/disponibilites.json, jamais écrits ;
//   · « Retirer » écrit tout de suite ; sa notification offre « Annuler », qui remet la ligne telle qu'elle était (assign.js restored),
//     le mécanisme des notes du cadre (at: 'gesture', la suppression d'une plage de Coordination L1) ;
//   · sous le champ Pilote, une ligne d'état par mission que ce pilote a déjà CE jour-là (toute mission, par heure) : « {TRI} est déjà
//     affecté à {mission} à {heure}. », en encre ordinaire (le choix B1 de l'ergonome, 23/12 : elle remplace l'avertissement « à moins
//     de deux heures », dans « À trancher » de l'utilisateur) ; « Affecter » écrit au premier geste, sa note offre « Annuler » ;
// Celui qui affecte ne voit de la mission que sa partie VISIBLE (pilotView, mine: false) : rien d'un tiroir n'entre dans le formulaire
// ni dans la ligne écrite (titre, terrain de départ, types de la mission).
//
// API : show(host, { ctx, id, mission }) — host : l'élément [data-drawers] de la fiche (drawers_view.js show l'appelle à chaque dessin,
//   pour toute mission lue) ; stop() — la fiche se ferme, le module se démonte (drawers_view.js stop). TX : les textes, quatre langues.

import * as A from './assign.js';
import {
  fmtZ
} from '../../frame/lib/time.js'; // l'heure de la suite, « 20:00Z »
import {
  pilotView
} from '../../frame/lib/mission.js'; // la partie visible de la mission (SOG-0448) : la règle du lecteur, écrite une fois
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition
import * as F from '../cpco/free.js'; // SOG-0826 L3 : « libre » un jour donné, la règle de la Semaine de Coordination (un contrat)
import {
  isoWeek
} from '../cpco/dispos.js'; // la semaine ISO d'un jour : le nom du fichier de disponibilités à lire

export const TX = {
  // SOG-0620 lot 3 (français seulement, SOG-0680) : l'équipe du pilote dans la mission, quand elle en a deux ou plus
  team: ['Équipe'],
  teamNone: ['aucune'],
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
  taken: ['{p} est déjà affecté à {m} à {t}.', '{p} is already assigned to {m} at {t}.', '{p} ist bereits {m} um {t} zugewiesen.',
    '{p} ya está asignado a {m} a las {t}.'
  ],
  // les notifications flottantes
  done: ['{p} est affecté à {m}, décollage {t}.', '{p} is assigned to {m}, take-off {t}.', '{p} ist {m} zugewiesen, Start {t}.',
    '{p} está asignado a {m}, despegue {t}.'
  ],
  updated: ['{p} : affectation mise à jour', '{p}: assignment updated', '{p}: Zuweisung aktualisiert', '{p}: asignación actualizada'],
  removed: ['{p} n\'est plus affecté à {m}.', '{p} is no longer assigned to {m}.', '{p} ist {m} nicht mehr zugewiesen.',
    '{p} ya no está asignado a {m}.'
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
@container (min-width: 850px){
  [data-module="missions"] [data-pane="mission"].ms-sheet[data-assigning] .ms-first{display:block}
  [data-module="missions"] .ms-asfields{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
  [data-module="missions"] .ms-asfields>.f-field:last-child{grid-column:1/-1} /* l'Aéronef sur toute la largeur : « immatriculation (facultative) » entière */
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
  registration: TX.badRegistration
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
      free: null // { week, weeks: { TRI: document } | null tant qu'elle se lit, cfg } : les disponibilités de la semaine du décollage
    };
  }
  W.mission = vis;
  W.sheet = sheet;
  W.tt = (row, v) => ctx.t(row, v);
  if (!document.getElementById('asStyle')) {
    const st = document.createElement('style');
    st.id = 'asStyle';
    st.textContent = STYLE;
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
  if (W.open) paint(true);
}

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
    team: v('team')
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
  team: ''
});

/** « Affecter… » touché : le formulaire prend la place de la fiche ; les affectations de la mission et les trigrammes sont lus. */
function onOpen(e) {
  const w = W;
  e?.stopPropagation?.();
  if (!w) return;
  Object.assign(w, {
    open: true,
    vals: fresh(w),
    free: null // relue à chaque ouverture : un pilote a pu déclarer une plage depuis
  });
  w.btn?.setAttribute('aria-expanded', 'true');
  paint(false);
  w.sheet.scrollIntoView?.({
    block: 'start'
  });
  refresh(w);
}

/** Referme le formulaire (« ← Fiche ») : la fiche revient, rien n'est écrit. */
function close(w) {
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

/** Lit les disponibilités d'une semaine (un fichier par pilote, weekFilesFor) et les catégories ; faux si le formulaire a changé
 *  d'ici là. Une lecture refusée ou absente : personne (la liste dit alors « Aucun pilote libre »). */
async function loadWeek(w, week) {
  const data = w.ctx.data,
    get = p => Promise.resolve().then(() => data.get(p)).catch(() => null),
    [paths, cfg] = await Promise.all([Promise.resolve().then(() => data.list?.(FREE_DIR)).catch(() => null), get(FREE_CFG)]),
    files = F.weekFilesFor(paths, week),
    docs = await Promise.all(files.map(f => get(f.path)));
  if (W !== w || w.free?.week !== week) return false;

  w.free = {
    week,
    weeks: Object.fromEntries(files.map((f, i) => [f.tri, docs[i]])),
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

  const week = isoWeek(day);
  if (w.free?.week === week) return; // lue, ou en cours de lecture

  w.free = {
    week,
    weeks: null,
    cfg: null
  };
  loadWeek(w, week).then(ok => {
    if (ok && W === w && w.open && w.box) updateFree(w);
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
  if (w.free?.week !== isoWeek(day) || !w.free.weeks) return '<section class="ms-asfree" data-as-free-list data-wait></section>';

  const list = F.freeOn(w.free.weeks, day, {
      busy: A.busyOn(w.idx, day),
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

/** La ligne d'état sous le champ Pilote (voir l'en-tête) : '' sans pilote lisible, sans date lisible ou sans mission ce jour-là. */
function takenHtml(w, v) {
  const {
    day
  } = whenOf(v),
    list = Number.isFinite(day) ? A.takenOn(w.idx, v.pilot, day) : [];
  return list.length ? `<div class="ms-astaken" data-as-taken>${list.map(x => `<p>${esc(w.tt(TX.taken, {
    p: x.tri,
    m: x.mission,
    t: fmtZ(x.takeoff)
  }))}</p>`).join('')}</div>` : '';
}

/** La ligne d'état redessinée sur place (le pilote ou la date a changé) : les champs ne sont pas touchés. */
function updateTaken(w) {
  if (!w.box) return;
  const html = takenHtml(w, readForm(w.box)),
    old = w.box.querySelector('[data-as-taken]');
  if (old) {
    if (html) old.outerHTML = html;
    else old.remove();
  } else if (html) w.box.querySelector('[data-as="pilot"]')?.closest('.f-field')?.insertAdjacentHTML('afterend', html);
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
  if (k === 'date' || k === 'time') updateFree(w);
  if (k === 'pilot' || k === 'date') updateTaken(w);
  if (k === 'pilot') syncPicked(w);
}

/** Le texte d'une affectation listée : « ABC · TEST31 · décollage 20:00Z · EC25 F-TEST ». */
function lineText(w, l) {
  return [l.tri, l.callsign, l.takeoff ? w.tt(TX.lineOff, {
    t: fmtZ(l.takeoff)
  }) : '', [l.type, l.registration].filter(Boolean).join(' ')].filter(Boolean).join(' · ');
}

/** Le formulaire (voir l'en-tête) ; tout texte venu du fichier ou de la mission passe par esc. */
function formHtml(w) {
  const v = w.vals || fresh(w),
    tt = w.tt,
    row = (l, i) => `<div class="ms-asline" data-as-line="${i}"><span>${esc(lineText(w, l))}</span><button type="button" class="f-linkbtn" data-as-remove="${i}">${esc(tt(TX.remove))}</button></div>`,
    rows = w.lines.map(row),
    list = rows.length ? `<div class="ms-aslist" data-as-list><h3>${esc(tt(TX.listHead))}</h3>${rows.slice(0, SEVEN).join('')}${rows.length > SEVEN ? `<details class="ms-more"><summary class="f-muted">${esc(tt(TX.more, { n: rows.length - SEVEN }))}</summary>${rows.slice(SEVEN).join('')}</details>` : ''}</div>` : '',
    types = w.mission.types.length ? w.mission.types.map(t => `<option value="${esc(t)}"${t === v.type ? ' selected' : ''}>${esc(t)}</option>`).join('') : '<option value="">—</option>';
  return `<div class="ms-asbar"><button type="button" class="f-linkbtn" data-as-back>${esc(tt(TX.back))}</button><b>${esc([w.id, w.mission.title].filter(Boolean).join(' '))}</b></div>
    <h2>${esc(tt(TX.head))}</h2>${list}${freeHtml(w, v)}
    <div class="ms-asfields">
    <label class="f-field"><span>${esc(tt(TX.pilot))}</span><input data-as="pilot" list="asPilots" maxlength="3" autocomplete="off" autocapitalize="characters" spellcheck="false" value="${esc(v.pilot)}"></label>${takenHtml(w, v)}
    <label class="f-field"><span>${esc(tt(TX.callsign))}</span><input data-as="callsign" maxlength="12" autocomplete="off" autocapitalize="characters" spellcheck="false" value="${esc(v.callsign)}"></label>
    <div class="f-field" role="group" aria-label="${esc(tt(TX.takeoff))}"><span>${esc(tt(TX.takeoff))}</span><div class="ms-asrow"><input type="date" data-as="date" aria-label="${esc(tt(TX.date))}" value="${esc(v.date)}"><input type="time" data-as="time" aria-label="${esc(tt(TX.time))}" value="${esc(v.time)}"></div></div>
    ${w.mission.teams.length >= 2 ? `<label class="f-field"><span>${esc(tt(TX.team))}</span><select data-as="team"><option value="">${esc(tt(TX.teamNone))}</option>${w.mission.teams.map((n, i) => `<option value="${String.fromCharCode(65 + i)}"${String.fromCharCode(65 + i) === v.team ? ' selected' : ''}>${esc(n)}</option>`).join('')}</select></label>` : ''}
    <div class="f-field" role="group" aria-label="${esc(tt(TX.aircraft))}"><span>${esc(tt(TX.aircraft))}</span><div class="ms-asrow"><select data-as="type" aria-label="${esc(tt(TX.type))}">${types}</select><input data-as="registration" maxlength="10" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="${esc(tt(TX.registration))}" aria-label="${esc(tt(TX.registration))}" value="${esc(v.registration)}"></div></div>
    </div><datalist id="asPilots">${w.pilots.map(p => `<option value="${esc(p)}"></option>`).join('')}</datalist>
    <div class="f-row ms-asacts"><button type="button" class="primary" data-as-go>${esc(tt(TX.go))}</button></div>`;
}

/** Pose (ou repose) le formulaire dans la fiche ; `keep` : les valeurs tapées sont relues avant (un dessin ne les efface pas). */
function paint(keep) {
  const w = W;
  if (!w?.open || !w.sheet) return;
  if (keep && w.box) w.vals = readForm(w.box);
  const box = document.createElement('section');
  box.className = 'ms-assign';
  box.setAttribute('data-assign', '');
  box.innerHTML = formHtml(w);
  box.addEventListener('click', onClick);
  box.addEventListener('input', onInput);
  w.box?.remove();
  w.box = box;
  w.sheet.append(box);
  w.sheet.setAttribute('data-assigning', '');
  ensureWeek(w, w.vals);
}

/** Les gestes du formulaire : « ← Fiche » (la seule sortie : « Annuler » ne fait que défaire, dans la note), « Affecter », « Retirer »,
 *  un pilote libre. */
function onClick(e) {
  const w = W,
    b = e.target.closest?.('[data-as-back],[data-as-go],[data-as-remove],[data-as-free]');
  if (!w || !b || !w.box?.contains(b)) return;
  e.stopPropagation();
  if (b.hasAttribute('data-as-free')) return void pick(w, b.dataset.asFree);
  if (b.hasAttribute('data-as-go')) return void submit(w);
  if (b.hasAttribute('data-as-remove')) return void withdraw(w, +b.dataset.asRemove);
  close(w);
}

/** Relit le fichier pour une écriture : { doc } ou rien (la raison dite par une notification « err »). */
async function reread(w) {
  let doc;
  try {
    doc = await w.ctx.data.get(PATH);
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
  const c = A.check(readForm(w.box), {
    types: w.mission.types,
    teams: w.mission.teams.length >= 2 ? w.mission.teams.length : 0
  });
  if (!c.ok) return void w.ctx.notify?.(w.tt(BAD[c.why]), 'warn');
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
      out = line ? A.withLine(got.doc, line, now) : {
        error: 'line'
      };
    if (out.error) return void w.ctx.notify?.(w.tt(out.error === 'size' ? TX.bigFile : out.error === 'shape' ? TX.badFile : TX.noWrite, {
      e: out.error
    }), 'err');
    if (!await put(w, out.doc) || W !== w) return;
    Object.assign(w, {
      idx: out.doc, // le pilote affecté n'est plus libre ce jour-là
      lines: A.listOf(out.doc, w.id),
      vals: fresh(w, v.type)
    });
    paint(false);

    // écrit au premier geste, défait par la note (B1) : la ligne d'avant remise, ou la ligne ajoutée ôtée
    w.ctx.notify?.(out.updated ? w.tt(TX.updated, {
      p: v.pilot
    }) : w.tt(TX.done, {
      p: v.pilot,
      m: w.id,
      t: fmtZ(v.takeoff)
    }), 'ok', undoNote(w, line, out.before));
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
    const out = A.withdrawn(got.doc, ref, {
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
    w.ctx.notify?.(w.tt(TX.removed, {
      p: ref.tri,
      m: w.id
    }), 'ok', undoNote(w, out.line, out.before));
  } finally {
    w.busy = false;
  }
}

/** Les options de la note d'un geste écrit : « Annuler » (le mécanisme des notes du cadre, at 'gesture') ; la note d'un second geste
 *  remplace la première. */
function undoNote(w, wrote, before) {
  return {
    key: 'missions-assign-undo',
    at: 'gesture',
    action: {
      label: w.tt(TX.undo),
      run: () => undo(w, wrote, before)
    }
  };
}

/** « Annuler » de la note de « Retirer » ou d'« Affecter » : le fichier tel qu'avant le geste, si personne n'a changé la ligne depuis
 *  (le fichier relu). */
async function undo(w, wrote, before) {
  if (W !== w || w.busy) return;
  w.busy = true;
  try {
    const got = await reread(w);
    if (!got || W !== w) return;

    const out = A.restored(got.doc, wrote, before, {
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
