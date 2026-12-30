// V3 aircraft — les appareils de la compagnie dans l'application Maintenance (V3_SPECIFICATION § 10.34, lot A2 ; SPEC.md) :
// la flotte (airline/fleet.json) en liste avec ajouter / modifier / retirer, et les fiches de performances (sheets.js, déplacé
// de Fuel). Le registre en lecture suit dans son étape (SPEC.md § 8).
//
// Deux vues en onglets (le dernier choix gardé dans cache/aircraft/ui.json), une à la fois. Flotte : la liste (recherche, sept
// lignes puis « N autres », « Ajouter ») ou l'éditeur d'un appareil (deux groupes de champs, les changements dits avant
// l'écriture, « Enregistrer », « Retirer », « Retour »). Fiches : la liste par famille ou l'éditeur d'une fiche (#aircraft?sheet=<id>
// l'ouvre). Chaque écriture de la flotte relit le fichier juste avant et ne change qu'un appareil (fleet.js) : le module Site
// (collage de la page Flotte) écrit le même fichier, règle « record » des deux côtés (frame/INTEGRATION.md § 3, préfixe
// partagé). Une ligne d'état (cache/aircraft/status.json, frame/INTEGRATION.md § 10.0) dit le nombre d'appareils et de fiches.
import {
  meta
} from './meta.js'; // SOG-0728 : la meta du module (littéraux, sans import), lue par le cadre sans ouvrir ce fichier
import * as FL from './fleet.js';
import {
  createSheetLine
} from '../../frame/lib/aircraft_field.js'; // « Créer la fiche C30J — Maintenance › Fiches » : la règle commune avec Carburant (l'ergonome, 29 déc. 2026)
import * as RR from './registry_read.js'; // SOG-0341 : le registre publié, lu sans lanceur (le téléphone)
import {
  createSuggestList
} from '../fuel/suggest.js'; // la liste de propositions sous un champ (celle des terrains de Carburant)
import {
  createSheetsView,
  SHEETS_STYLE
} from './sheets.js';
import {
  createAdField,
  isIcaoAlpha
} from '../../frame/lib/ad_field.js'; // SOG-0490 : le champ de terrain commun (complétion, nom sous le champ), celui de Carburant
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne change jamais le défilement ni ce que l'on tape (frame/INTEGRATION.md § 6)
import * as MC from '../../frame/lib/mission_categories.js'; // la compagnie dite comme Réglages la dit (SOG-0190, même source que SOG-0181)
import {
  shownName
} from '../../frame/lib/airline.js'; // le nom à montrer d'une compagnie : jamais un code d'office (« default »)
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition
import {
  fleetFileOf
} from './fleet_state.js';
import * as FSV from './fleet_state_view.js'; // SOG-0988 : l'état des aéronefs (position, carburant, heures, révision) et sa carte
import {
  createFleetTracks,
  FLEET_TRACKS_STYLE
} from './fleet_tracks.js'; // SOG-0993 : les trajets gardés de la flotte sur la carte
import * as FH from './fleet_history.js'; // SOG-0989 : l'historique d'un aéronef (évènements, atterrissages durs, dérogations)
import * as HV from './history_view.js'; // SOG-0989 : le groupe « Historique » de l'éditeur
import * as CV from './costs_view.js'; // SOG-0990 : le groupe « Coûts » de la fiche
import {
  periodSince
} from './fleet_costs.js';
import {
  previewOf
} from './fleet_state_read.js'; // SOG-0989 : la prochaine échéance avec les évènements à enregistrer
import {
  wireFolds
} from '../../frame/lib/fold.js'; // le pli « Carte » de l'état des aéronefs, retenu
import {
  crFlights
} from '../flightlog/reports.js'; // SOG-0988 : les comptes rendus du dépôt, lus comme Mes vols les lit

export {
  meta
};

const FLEET = 'airline/fleet.json', // la flotte d'avant § 10.38 (sans index des compagnies) ; sinon fleetPathOf()
  UI = 'cache/aircraft/ui.json', // la vue choisie, gardée sur cet appareil
  STATUS = 'cache/aircraft/status.json'; // la ligne d'état lue par le cadre (frame/INTEGRATION.md § 10.0)
/** Lignes de la liste montrées avant « N autres » (au plus sept éléments par écran). */
const ROWS = 7;

const TX = {
  fleet: ['Flotte', 'Fleet', 'Flotte', 'Flota'],
  fleetOf: ['Flotte de {a}', 'Fleet of {a}', 'Flotte von {a}', 'Flota de {a}'], // SOG-0190 : « Flotte de SO Group · Escadrille SO »
  sheets: ['Fiches', 'Sheets', 'Datenblätter', 'Fichas'],
  statusCount: ['{n} aéronefs, {m} fiches', '{n} aircraft, {m} sheets', '{n} Luftfahrzeuge, {m} Datenblätter',
    '{n} aeronaves, {m} fichas'
  ],
  statusTodo: ['{k} types de la flotte sans fiche', '{k} fleet types without a sheet', '{k} Flottentypen ohne Datenblatt',
    '{k} tipos de la flota sin ficha'
  ],
  search: ['Rechercher (immatriculation, type, indicatif, base)', 'Search (registration, type, callsign, base)',
    'Suchen (Kennzeichen, Typ, Rufzeichen, Basis)', 'Buscar (matrícula, tipo, indicativo, base)'
  ],
  add: ['Ajouter', 'Add', 'Hinzufügen', 'Añadir'],
  none: ['Aucun aéronef dans la flotte.', 'No aircraft in the fleet.', 'Kein Luftfahrzeug in der Flotte.',
    'Ninguna aeronave en la flota.'
  ],
  noHit: ['Aucun aéronef ne correspond.', 'No aircraft matches.', 'Kein Luftfahrzeug passt.', 'Ninguna aeronave coincide.'],
  // SOG-0269 : « Créer F-BHHH » sous « Aucun aéronef ne correspond » ; SOG-0271 : la recherche chez un tiers, un lien qui ouvre un onglet
  createReg: ['Créer {reg}', 'Create {reg}', '{reg} anlegen', 'Crear {reg}'],
  // SOG-0270 (refus du 13/11) : un type qui répond à la recherche, sous les aéronefs de la flotte
  addType: ['{label} — {code} : ajouter un aéronef de ce type', '{label} — {code}: add an aircraft of this type',
    '{label} — {code}: ein Luftfahrzeug dieses Typs hinzufügen', '{label} — {code}: añadir una aeronave de este tipo'
  ],
  searchRz: ['Rechercher sur rzjets.net', 'Search on rzjets.net', 'Auf rzjets.net suchen', 'Buscar en rzjets.net'],
  searchRzHint: ['Ouvre le site dans un nouvel onglet ; revenez saisir le type.',
    'Opens the site in a new tab; come back to enter the type.',
    'Öffnet die Seite in einem neuen Tab; kommen Sie zurück, um den Typ einzugeben.',
    'Abre el sitio en una pestaña nueva; vuelva para escribir el tipo.'
  ],
  more: ['{n} autres', '{n} more', '{n} weitere', '{n} más'],
  count: ['{n} aéronefs', '{n} aircraft', '{n} Luftfahrzeuge', '{n} aeronaves'],
  count1: ['{n} aéronef', '{n} aircraft', '{n} Luftfahrzeug',
    '{n} aeronave'
  ], // au singulier : 0 et 1 en français, 1 ailleurs (countText)
  out: ['hors service', 'out of service', 'außer Dienst', 'fuera de servicio'],
  identity: ['Identité', 'Identity', 'Identität', 'Identidad'],
  operation: ['En vol', 'In flight', 'Im Flug',
    'En vuelo'
  ], // SOG-0268 : « Exploitation » ne disait rien (et ressemblait à « Exploitant »)
  registration: ['Immatriculation', 'Registration', 'Kennzeichen', 'Matrícula'],
  type: ['Type (code OACI)', 'Type (ICAO code)', 'Typ (ICAO-Code)', 'Tipo (código OACI)'],
  variant: ['Variante', 'Variant', 'Variante', 'Variante'],
  operator: ['Propriétaire ou exploitant', 'Owner or operator', 'Eigentümer oder Betreiber', 'Propietario u operador'],
  operatorHint: ['Celui qui exploite l’aéronef : une compagnie, un aéroclub, un particulier.',
    'Who operates the aircraft: an airline, a flying club, a private owner.',
    'Wer das Luftfahrzeug betreibt: eine Fluggesellschaft, ein Fliegerclub, eine Privatperson.',
    'Quien explota la aeronave: una compañía, un aeroclub, un particular.'
  ],
  callsignsHint: ['Les indicatifs sous lesquels cet aéronef vole (par exemple AFR1234, SAMU66) : ils servent à retrouver ses vols.',
    'The callsigns this aircraft flies under (for example AFR1234, SAMU66): they are used to find its flights.',
    'Die Rufzeichen, unter denen dieses Luftfahrzeug fliegt (zum Beispiel AFR1234, SAMU66): Sie dienen dazu, seine Flüge zu finden.',
    'Los indicativos con los que vuela esta aeronave (por ejemplo AFR1234, SAMU66): sirven para encontrar sus vuelos.'
  ],
  callsigns: ['Indicatifs (séparés par des virgules)', 'Callsigns (comma separated)', 'Rufzeichen (durch Kommas getrennt)',
    'Indicativos (separados por comas)'
  ],
  base: ['Base', 'Base', 'Basis', 'Base'],
  tactical: ['Numéro tactique', 'Tactical number', 'Taktische Nummer', 'Número táctico'],
  operational: ['En service', 'In service', 'In Dienst', 'En servicio'],
  location: ['Position (site) : {l} · {d}', 'Location (site): {l} · {d}', 'Standort (Website): {l} · {d}',
    'Ubicación (sitio): {l} · {d}'
  ],
  typeKnown: ['{t}', '{t}', '{t}', '{t}'],
  // complétion du type (Simplification, 1er nov. : « aucune complétion sur le type ») : la base des types et les fiches
  typeSheet: ['fiche {id}', 'sheet {id}', 'Datenblatt {id}', 'ficha {id}'],
  typeList: ['Types proposés', 'Suggested types', 'Vorgeschlagene Typen', 'Tipos propuestos'],
  typeFree: ['Type absent de la base : gardé tel quel.', 'Type not in the database: kept as typed.',
    'Typ nicht in der Datenbank: so übernommen.', 'Tipo ausente de la base: se guarda tal cual.'
  ],
  changes: ['{n} champs changés : {l}', '{n} fields changed: {l}', '{n} Felder geändert: {l}', '{n} campos cambiados: {l}'],
  change1: ['1 champ changé : {l}', '1 field changed: {l}', '1 Feld geändert: {l}', '1 campo cambiado: {l}'],
  noChange: ['Aucun changement.', 'No change.', 'Keine Änderung.', 'Ningún cambio.'],
  save: ['Enregistrer', 'Save', 'Speichern', 'Guardar'],
  retire: ['Retirer', 'Retire', 'Ausmustern', 'Retirar'],
  back: ['Retour', 'Back', 'Zurück', 'Volver'],
  // SOG-0635 : la fiche d'un appareil, en lecture ; « Modifier » dedans (la décision (2) de SOG-0190 est retirée)
  modify: ['Modifier', 'Edit', 'Bearbeiten', 'Editar'],
  sheetOut: ['Hors service', 'Out of service', 'Außer Dienst', 'Fuera de servicio'],
  sheetState: ['État', 'State', 'Zustand', 'Estado'], // le libellé de la ligne « En service » / « Hors service » de la fiche
  // SOG-0635 (c), règle SOG-0314 : deux fiches pour une même immatriculation (écrites avec et sans tiret) — dites, une seule gardée sur proposition
  dupTwo: ['{n} fiches pour la même immatriculation : {l}.', '{n} records for the same registration: {l}.',
    '{n} Einträge für dasselbe Kennzeichen: {l}.', '{n} fichas para la misma matrícula: {l}.'
  ],
  dupKeep: ['Garder {r}, retirer {o}', 'Keep {r}, retire {o}', '{r} behalten, {o} ausmustern', 'Conservar {r}, retirar {o}'],
  dupAsk: ['Retirer {o} de la flotte ? {r} est gardée, avec ses propres données.',
    'Retire {o} from the fleet? {r} is kept, with its own data.',
    '{o} aus der Flotte nehmen? {r} bleibt erhalten, mit seinen eigenen Daten.',
    '¿Retirar {o} de la flota? Se conserva {r}, con sus propios datos.'
  ],
  needReg: ['Une immatriculation est nécessaire.', 'A registration is needed.', 'Ein Kennzeichen ist nötig.',
    'Se necesita una matrícula.'
  ],
  dupReg: ['{r} est déjà dans la flotte.', '{r} is already in the fleet.', '{r} ist bereits in der Flotte.', '{r} ya está en la flota.'],
  saved: ['{r} enregistré : il partira à la prochaine synchronisation.', '{r} saved: it will leave at the next synchronisation.',
    '{r} gespeichert: geht bei der nächsten Synchronisation hinaus.', '{r} guardado: saldrá en la próxima sincronización.'
  ],
  askRetire: ['Retirer {r} de la flotte ? Sa fiche de performances, s\'il en a une, est gardée.',
    'Retire {r} from the fleet? Its performance sheet, if it has one, is kept.',
    '{r} aus der Flotte nehmen? Sein Leistungsblatt, falls vorhanden, bleibt erhalten.',
    '¿Retirar {r} de la flota? Su ficha de rendimiento, si la tiene, se conserva.'
  ],
  retired: ['{r} retiré de la flotte.', '{r} retired from the fleet.', '{r} aus der Flotte genommen.', '{r} retirado de la flota.'],
  // SOG-0270 : le registre français des immatriculations (verbe aircraft/registry d'AeroDB, lu sur ce poste ; aucun nom de personne)
  regLine: ['{reg} : {type} (registre français, données du {date})', '{reg}: {type} (French register, data of {date})',
    '{reg}: {type} (französisches Register, Stand {date})', '{reg}: {type} (registro francés, datos del {date})'
  ],
  regNoMaker: ['{model} · constructeur non précisé', '{model} · maker not given', '{model} · Hersteller nicht angegeben',
    '{model} · fabricante no indicado'
  ],
  regBase: ['attaché à {b}', 'based at {b}', 'Heimatflugplatz {b}', 'con base en {b}'],
  regSug: ['Type proposé : {t} — suggestion d’après le libellé du registre, à vérifier.',
    'Proposed type: {t} — a suggestion from the register\'s label, to check.',
    'Vorgeschlagener Typ: {t} — Vorschlag nach der Bezeichnung im Register, zu prüfen.',
    'Tipo propuesto: {t} — sugerencia según la denominación del registro, a comprobar.'
  ],
  regNoType: ['Type du registre non reconnu dans la base des types : à choisir.',
    'Register type not recognised in the type database: to choose.',
    'Typ des Registers in der Typendatenbank nicht erkannt: bitte wählen.',
    'Tipo del registro no reconocido en la base de tipos: a elegir.'
  ],
  regFrom: ['Registre français : {label}.', 'French register: {label}.', 'Französisches Register: {label}.',
    'Registro francés: {label}.'
  ],
  regSame: ['Créer à l’identique', 'Create as registered', 'Wie im Register anlegen', 'Crear igual que en el registro'],
  regAbsent: ['Registre français non déposé sur ce poste.', 'French register not deposited on this workstation.',
    'Französisches Register auf diesem Rechner nicht hinterlegt.', 'Registro francés no depositado en este equipo.'
  ],
  regDataLink: ['Le déposer dans Données', 'Deposit it in Data', 'In Daten hinterlegen', 'Depositarlo en Datos'],
  regSearch: ['Chercher dans le registre français (constructeur et modèle)', 'Search the French register (maker and model)',
    'Im französischen Register suchen (Hersteller und Modell)', 'Buscar en el registro francés (fabricante y modelo)'
  ],
  regNone: ['Aucune immatriculation de ce type au registre.', 'No registration of this type in the register.',
    'Kein Kennzeichen dieses Typs im Register.', 'Ninguna matrícula de este tipo en el registro.'
  ],
  regSource: ['{source}, données du {date}', '{source}, data of {date}', '{source}, Stand {date}', '{source}, datos del {date}'],
  regMore: ['{n} autres', '{n} more', '{n} weitere', '{n} más'],
  regMorePlus: ['plus de {n} autres', 'more than {n} more', 'mehr als {n} weitere', 'más de {n} más']
};

/** Le style du module (aucune feuille globale : les jetons et les classes du cadre, ces quelques règles en plus). */
/** « Le déposer dans Données » (SOG-0315) : l'écran Données de l'application MAINTENANCE, son pli « Registre français » ouvert ; une
 *  adresse relative à la page du cadre, même onglet (#data seul retombait sur le premier écran de l'application Compagnie, sans Données). */
const REG_DATA_HREF = '?app=maintenance#data?registry=1';
const STYLE = `[data-module="aircraft"] .ac-head{align-items:center;gap:8px}
[data-module="aircraft"] .ac-head{flex-wrap:wrap} /* « Ajouter » suit l'en-tête dans son flux, jamais seul à droite (SOG-0190) */
[data-module="aircraft"] .ac-row{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 12px;width:100%;min-height:var(--sog-touch);text-align:left}
[data-module="aircraft"] .ac-group{position:relative;border:0;padding:0;margin:0 0 12px;display:grid;gap:4px}
[data-module="aircraft"] .ac-adname{display:block;height:1.4em;line-height:1.4;overflow:hidden;text-overflow:ellipsis;white-space:nowrap} /* SOG-0490 : hauteur réservée, même vide */
[data-module="aircraft"] .ac-sug[hidden]{display:none} /* SOG-0313 : fermée, la liste ne laisse ni cadre ni ombre sous le champ */
[data-module="aircraft"] .ac-sug{position:absolute;left:0;right:0;max-width:26em;z-index:30;display:grid;gap:0;margin:0;background:var(--sog-surface);border:1px solid var(--sog-border);border-radius:var(--sog-radius);box-shadow:var(--sog-shadow)}
[data-module="aircraft"] .fu-sugitem{display:block;width:100%;min-height:var(--sog-touch);text-align:left;border-width:0 0 1px;border-radius:0;background:transparent}
[data-module="aircraft"] .fu-sugitem:last-child{border-bottom-width:0}
[data-module="aircraft"] .fu-sugitem[aria-selected="true"]{background:var(--sog-row-on-bg);box-shadow:var(--sog-row-on-mark)}
[data-module="aircraft"] .ac-group>legend{font-weight:600;padding:0;margin-bottom:4px}
/* SOG-0635 : la fiche en lecture — le titre (le nom, l'immatriculation, le code plus petit), puis ce que le formulaire sait, libellé au-dessus de sa valeur */
[data-module="aircraft"] .ac-title{margin:0 0 8px}
[data-module="aircraft"] .ac-title small{font-size:var(--sog-size-s);font-weight:400}
[data-module="aircraft"] .ac-dl{display:grid;gap:8px;margin:0 0 12px}
[data-module="aircraft"] .ac-dl>div{display:grid;gap:2px}
[data-module="aircraft"] .ac-dl dt{font-size:var(--sog-size-s);color:var(--sog-muted)}
[data-module="aircraft"] .ac-dl dd{margin:0}
[data-module="aircraft"] .ac-dup{display:grid;gap:8px;margin:0 0 12px}
[data-module="aircraft"] .ac-dup>button{justify-self:start}
[data-module="aircraft"] .ac-regline{display:grid;gap:4px;margin:8px 0}
[data-module="aircraft"] .ac-regline p{margin:0}
[data-module="aircraft"] .ac-regline>button{justify-self:start}
[data-module="aircraft"] .ac-regsearch{margin:0 0 12px;padding-bottom:12px;border-bottom:1px solid var(--sog-border)}
[data-module="aircraft"] .ac-regsearch .f-list{margin-top:4px}`;

let S = null;

/** Échappe un texte pour du HTML. */
const esc = globalThis.FrameEsc;

/** Monte l'écran : la flotte et la vue gardée lues, la vue dessinée, la flotte suivie (un collage du module Site la change) ;
 *  les fiches sont lues en arrière-plan (la ligne d'état en a besoin même sur la vue Flotte). `#aircraft?sheet=<id>` ouvre
 *  l'éditeur de cette fiche. */
export async function mount(el, ctx) {
  const s = S = {
    el,
    ctx,
    tt: (row, v) => ctx.t(row, v),
    fleet: null,
    view: 'fleet',
    q: '',
    all: false,
    edit: null, // { was: immatriculation d'origine ('' pour un ajout), draft, rq (recherche du registre), rall, note }
    sheet: null, // SOG-0635 : { reg } — la fiche en lecture d'un appareil (« Modifier » ouvre l'éditeur par-dessus)
    models: new Map(), // SOG-0635 : code de type → modèle du catalogue d'AeroDB ('' sans modèle), lu une fois
    modelsAsked: new Set(),
    regs: new Map() // SOG-0270 : les réponses du registre de la séance, par question ({ wait } pendant l'appel)
  };
  s.sv = createSheetsView({
    ctx,
    body: () => S === s && s.view === 'sheets' ? s.el.querySelector('[data-sheets]') : null,
    gone: () => S !== s,
    back: () => {}, // retour à la liste des fiches : rien d'autre à refaire ici (l'aide suit l'état de la vue)
    changed: () => publishStatus(s) // fiches ou types de la flotte changés : la ligne d'état suit
  });
  s.fleetPath = await fleetPathOf();
  if (S !== s) return;
  const [fleet, ui] = await Promise.all([ctx.data.get(s.fleetPath), Promise.resolve(ctx.data.get(UI)).catch(() => null)]);
  if (S !== s) return;
  s.fleet = RR.fleetRead(fleet); // une vue : un champ ni texte ni nombre écarté (Sécurisation, 30 déc. 2026)
  // une fiche demandée par l'adresse (prise une fois, retirée de l'adresse par le cadre) ouvre les Fiches sur son éditeur
  // et la vue demandée par l'entrée du cadre (SOG-0231 : ?view=fleet depuis Compagnie, ?view=sheets depuis Maintenance) : le module
  // n'en montre alors qu'une, sans la barre des deux vues ; sans elle (une ancienne adresse), comme avant
  // SOG-0872 : `new=<type>` ouvre la création de la fiche du type (préremplie), `field=<chemin>` met ce champ de l'éditeur en vue
  const q = ctx.consume?.('sheet', 'view', 'new', 'field') || {};
  s.openSheet = String(q.sheet || '').trim();
  s.openNew = String(q.new || '').trim().toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 8);
  s.openField = /^[A-Za-z][A-Za-z0-9.]{0,40}$/.test(String(q.field || '')) ? String(q.field) : '';
  s.only = !s.openSheet && !s.openNew && ['fleet', 'sheets'].includes(q.view) ? q.view : '';
  s.view = s.openSheet || s.openNew ? 'sheets' : s.only || (ui?.view === 'sheets' ? 'sheets' : 'fleet');
  s.ui = ui && typeof ui === 'object' ? {
    ...ui
  } : {}; // gardé tel quel : chaque écriture ne change que sa clé
  s.fsMapOpen = s.ui.mapFolded !== true; // SOG-0988 : la carte ouverte d'office, son repli retenu sur cet appareil
  // complétion du champ Type de l'éditeur : un choix écrit le code du type, puis rend au champ l'évènement input d'une frappe
  s.TS = createSuggestList({
    body: () => S === s ? s.el : null,
    box: '[data-typesug]',
    attr: 'code',
    idPrefix: 'ac-sug',
    fields: () => [s.el.querySelector('[data-f="type"]')],
    owns: x => x?.dataset?.f === 'type',
    write: (input, v) => {
      input.value = v;
      return true;
    }
  });
  // SOG-0490 : le champ Base de l'éditeur prend le champ de terrain commun (frame/lib/ad_field.js) : sa liste, son nom sous le champ
  s.AD = createAdField({
    ctx,
    body: () => S === s ? s.el : null,
    gone: () => S !== s,
    keys: ['base'],
    idPrefix: 'ac-adsug'
  });
  el.addEventListener('keydown', e => s.view === 'fleet' ? (s.TS.onKey(e), s.AD.onKey(e)) : s.sv.onKey(e));
  el.addEventListener('focusin', e => s.view === 'sheets' && s.sv.onFocusIn(e)); // « Nouvelle fiche » : le champ vide propose
  el.addEventListener('focusout', e => {
    s.TS.onFocusOut(e);
    s.AD.onFocusOut(e);
    s.sv.onFocusOut(e);
  });
  for (const type of ['pointerdown', 'mousedown']) el.addEventListener(type, e => {
    s.TS.onPointerDown(e);
    s.AD.onPointerDown(e);
    s.sv.onPointerDown(e);
  });
  el.onclick = e => onClick(s, e);
  el.oninput = e => s.view === 'sheets' ? s.sv.onInput(e) : onInput(s, e);
  el.onchange = e => s.view === 'sheets' && s.sv.onChange(e);
  s.trk = createFleetTracks(ctx, {
    alive: () => S === s
  });
  draw(s);
  stateLoad(s); // SOG-0988 : après la liste, jamais devant
  s.unwatchCr = ctx.data.watch?.('cr/', () => stateLoad(s));
  s.unfold = wireFolds(el, (key, open) => {
    if (key !== 'fs-map') return;
    s.fsMapOpen = open;
    putUi(s, {
      mapFolded: !open
    });
    if (open && s.fs) {
      FSV.syncMap(el, ctx, s.fs, {
        alive: () => S === s,
        overlay: s.trk.overlay,
        onPick: ad => fsPick(s, ad)
      });
      s.trk.attach(el, s.fs);
    }
  });
  coOf(s).then(() => S === s && s.view === 'fleet' && !s.edit && draw(s)); // la compagnie de la flotte, dans l'en-tête (SOG-0190)
  s.sv.load().catch(() => {});
  watchFleet(s);
  // § 10.38 : la compagnie courante change (Réglages › Compagnie) : sa flotte est relue et suivie, l'écran redessiné
  s.onAirline = async () => {
    // un numéro par changement : un changement plus ancien qui finit après le neuf ne remet pas la flotte de la compagnie d'avant
    const seq = s.coSeq = (s.coSeq || 0) + 1,
      alive = () => S === s && s.coSeq === seq;
    if (!alive()) return;
    await coOf(s); // le nom ou le genre a pu changer sans changer de dossier
    if (!alive()) return;
    if (s.view === 'fleet' && !s.edit) draw(s);
    stateLoad(s); // les défauts de la compagnie ont pu changer avec elle
    const path = await fleetPathOf();
    if (!alive() || path === s.fleetPath) return;
    const fleet = await ctx.data.get(path);
    if (!alive()) return; // dépassée : la flotte, son chemin et son suivi restent ceux d'avant, ensemble
    s.unwatch?.();
    s.fleetPath = path;
    s.fleet = RR.fleetRead(fleet);
    s.edit = null;
    watchFleet(s);
    publishStatus(s);
    if (s.view === 'fleet') draw(s);
  };
  window.addEventListener('frame-data-airline', s.onAirline);
}
/** Suit le fichier de flotte de la compagnie courante (relu et redessiné quand il change). */
function watchFleet(s) {
  const path = s.fleetPath;
  s.unwatch = s.ctx.data.watch?.(path, async () => {
    if (S !== s || s.fleetPath !== path) return;
    s.fleet = RR.fleetRead(await s.ctx.data.get(path));
    if (S !== s) return;
    publishStatus(s);
    if (s.view === 'fleet' && !s.edit) draw(s); // l'éditeur ouvert garde sa saisie : l'écriture relira le fichier
    stateLoad(s);
  });
}
/** La compagnie de la flotte affichée, dite comme Réglages la dit (SOG-0190) : « SO Group · Escadrille SO », « Personnel » ; gardée
 *  dans s.co ('' sans FrameData.airline). */
async function coOf(s) {
  try {
    const a = typeof window.FrameData?.airline === 'function' ? await window.FrameData.airline() : null,
      lang = s.ctx.lang?.() || 'fr';
    // une compagnie sans nom ni code choisi (« default ») : « Flotte », jamais « Flotte de default »
    s.co = a?.code && shownName(a, lang) ? MC.airlineText({
      code: String(a.code),
      name: typeof a.name === 'string' ? a.name.slice(0, 60) : '',
      kind: MC.kindOf(a)
    }, lang) : '';
  } catch {
    s.co = '';
  }
}
/** Le fichier de flotte de la compagnie courante (§ 10.38 étape 1) : le dossier que FrameData.airline() donne (« airline/ »,
 *  « airline/<code>/ » ou celui de « personnel ») ; airline/fleet.json sans FrameData.airline ou pour un dossier d'une autre forme
 *  (une entrée non fiable n'invente jamais un chemin). */
async function fleetPathOf() {
  try {
    const a = typeof window.FrameData?.airline === 'function' ? await window.FrameData.airline() : null,
      root = String(a?.root || '');
    return fleetFileOf(root); // la règle du chemin, une seule (fleet_state.js)
  } catch {
    return FLEET;
  }
}

/** Démonte : la flotte et les fiches ne sont plus suivies. */
export function unmount() {
  S?.unwatch?.();
  S?.unwatchCr?.();
  S?.unfold?.();
  if (S?.el) FSV.heldMap(S.el)?._fs?.stop();
  S?.trk?.stop(); // SOG-0993 : les trajets
  if (S?.onAirline) window.removeEventListener('frame-data-airline', S.onAirline);
  S?.sv?.stop();
  S?.AD?.stop();
  S = null;
}

/** Publie la ligne d'état « N appareils, M fiches[, K types de la flotte sans fiche] » dans cache/aircraft/status.json (lue
 *  et montrée telle quelle par le cadre, frame/INTEGRATION.md § 10.0) ; rien tant que les fiches ne sont pas lues, rien d'écrit
 *  si la ligne n'a pas changé. Les écritures sont mises à la file. */
function publishStatus(s) {
  const c = s.sv.counts();
  if (!c.ready || S !== s) return;
  const v = {
      n: listOf(s).length,
      m: c.sheets,
      k: c.todo
    },
    fill = row => row.map(x => x.replace(/\{(\w+)\}/g, (_, k) => v[k])),
    count = fill(TX.statusCount),
    todo = fill(TX.statusTodo),
    lines = [{
      text: count.map((x, i) => c.todo ? `${x}, ${todo[i]}` : x),
      go: '#aircraft'
    }],
    json = JSON.stringify(lines);
  s.pub = (s.pub || Promise.resolve()).then(async () => {
    if (s.pubJson === json) return;
    s.pubJson = json;
    await s.ctx.data.put(STATUS, {
      schema: 1,
      updated_at: new Date().toISOString().slice(0, 19) + 'Z',
      lines
    }, {
      policy: 'cache'
    });
  }).catch(() => {
    s.pubJson = undefined; // écriture manquée : le prochain changement réécrit
  });
}

/** cache/aircraft/ui.json : une clé changée (la vue, le repli de la carte), les autres gardées. */
function putUi(s, o) {
  s.ui = {
    ...(s.ui || {}),
    ...o
  };
  Promise.resolve(s.ctx.data.put(UI, s.ui, {
    policy: 'cache'
  })).catch(() => {});
}
/** Passe d'une vue à l'autre (Flotte, Fiches) ; le choix est gardé sur cet appareil. */
function showView(s, view) {
  if (s.view === view) return;
  s.view = view;
  s.edit = null;
  s.sheet = null;
  putUi(s, {
    view
  });
  draw(s);
}

/** Les appareils de la flotte lue, triés par immatriculation. */
const listOf = s => [...(s.fleet?.aircraft || [])].filter(a => a?.registration && typeof a.registration === 'string').sort((a, b) => String(
  a.registration).localeCompare(String(
  b.registration)));
/** SOG-0635 (c) : les fiches d'une même immatriculation (l'identité sans tiret ni espace, en majuscules : RR.normReg) ; la forme montrée
 *  est la forme enregistrée, en majuscules — celle qui a le tiret quand deux formes existent. [{ shown, all }] dans l'ordre de la liste. */
function groupsOf(s) {
  const by = new Map();
  for (const a of listOf(s)) {
    const k = RR.normReg(a.registration);
    if (!k) continue;
    if (!by.has(k)) by.set(k, []);
    by.get(k).push(a);
  }
  return [...by.values()].map(all => ({
    shown: all.find(a => String(a.registration).includes('-')) || all[0],
    all
  }));
}
/** Les appareils montrés : un par immatriculation (SOG-0635). */
const shownOf = s => groupsOf(s).map(g => g.shown);
/** SOG-0635 (b) : le modèle d'un code de type, lu une fois dans le catalogue des types d'AeroDB (ctx.aerodb.aircraft().label : « modèle
 *  (CODE) ») ; '' sans modèle au catalogue ; undefined tant qu'il n'est pas lu (la liste et la fiche se redessinent à sa lecture). */
function modelOf(s, code) {
  const k = String(code || '').toUpperCase();
  if (!k) return '';
  if (s.models.has(k)) return s.models.get(k);
  if (!s.modelsAsked.has(k)) {
    s.modelsAsked.add(k);
    Promise.resolve().then(() => s.ctx.aerodb?.aircraft?.()).then(A => {
      const label = String(A?.label?.(k) ?? '').replace(/[\u0000-\u001f]/g, ' ').trim(),
        m = /^(.*\S)\s+\([A-Z0-9]{2,8}\)$/.exec(label);
      s.models.set(k, m ? m[1].slice(0, 80) : '');
    }, () => s.models.set(k, '')).then(() => S === s && s.view === 'fleet' && !s.edit && draw(s));
  }
  return undefined;
}
/** SOG-0635 (b) : le titre d'un appareil — le nom lisible (le modèle du catalogue, sinon le code du type), l'immatriculation avec lui, le
 *  code en second, plus petit (seulement quand le nom n'est pas déjà le code) ; jamais un champ vide (sans type : l'immatriculation seule). */
function titleHtml(s, a) {
  const code = String(a.type || '').toUpperCase(),
    model = modelOf(s, code) || '',
    name = model || code;
  return name ? `<b data-acname>${esc(name)}</b> ${esc(a.registration)}${model ? ` <small class="f-muted" data-actype>${esc(code)}</small>` : ''}` :
    `<b data-acname>${esc(a.registration)}</b>`;
}
/** SOG-0635 (a) : la fiche d'un appareil en LECTURE — ce que le formulaire sait déjà, rien de plus ; « Modifier » dedans ; deux fiches pour
 *  la même immatriculation dites, avec le geste qui en garde une (rien n'est retiré sans la question). */
function sheetHtml(s) {
  const g = groupsOf(s).find(x => x.all.some(a => a.registration === s.sheet.reg));
  if (!g) return listHtml(s);
  const a = g.shown,
    lab = k => s.tt(k === 'operational' ? TX.sheetState : TX[k]).replace(/\s*\(.*\)$/, ''),
    row = (k, v) => v ? `<div data-sf="${k}"><dt>${esc(lab(k))}</dt><dd>${esc(v)}</dd></div>` : '',
    others = g.all.filter(x => x !== a).map(x => x.registration),
    dup = others.length ? `<div class="ac-dup" data-dup><p class="f-warn">${esc(s.tt(TX.dupTwo, { n: g.all.length, l: g.all.map(x => x.registration).join(', ') }))}</p><button type="button" data-do="dupkeep">${esc(s.tt(TX.dupKeep, { r: a.registration, o: others.join(', ') }))}</button></div>` : '';
  return `<div class="f-card" data-pane="sheet" data-reg-sheet="${esc(a.registration)}"><h2 class="ac-title" data-actitle>${titleHtml(s, a)}</h2>${dup}
    <dl class="ac-dl">${row('registration', a.registration)}${row('type', [String(a.type || '').toUpperCase(), modelOf(s, a.type) || ''].filter(Boolean).join(' · '))}${row('variant', a.variant)}${row('operator', a.operator)}${row('callsigns', (a.callsigns || []).join(', '))}${row('base', a.base)}${row('tactical', a.tacticalNumber)}${row('operational', isOut(a) ? s.tt(TX.sheetOut) : s.tt(TX.operational))}</dl>
    ${a.location ? `<p class="f-muted">${esc(s.tt(TX.location, { l: a.location, d: a.locationAt ? String(a.locationAt).slice(0, 10) : '' }))}</p>` : ''}
    ${costsOf(s, a)}<div class="f-row"><button type="button" class="primary" data-do="modify">${esc(s.tt(TX.modify))}</button><button type="button" data-do="sheetback">${esc(s.tt(TX.back))}</button></div></div>`;
}

/** SOG-0990 : le groupe « Coûts » de la fiche lue, sur la période choisie (30 jours d'abord) ; rien tant que l'état n'est pas lu. */
const costsOf = (s, a) => CV.costsHtml(s.ctx, {
  costs: s.fs?.costOf?.(RR.normReg(a.registration), periodSince(s.costPeriod || '30d')) || null,
  period: s.costPeriod || '30d'
});
/** Dessine la vue en cours : les onglets, puis la liste ou l'éditeur de la flotte, ou les Fiches (dessinées par sheets.js). */
function draw(s) {
  s.ctx.helpAnchor?.(() => s.view === 'sheets' ? s.sv.editing() ? 'aircraft-sheet-edit' : 'aircraft-sheets' : s.edit ? 'aircraft-edit' :
    'aircraft-fleet');
  const tab = (v, label) => `<button type="button" data-view="${v}" aria-pressed="${s.view === v}">${esc(s.tt(label))}</button>`,
    tabs = s.edit || s.only ? '' : `<div class="f-tabs" role="group" aria-label="${esc(s.tt(meta.title))}">${tab('fleet', TX.fleet)}${tab('sheets', TX.sheets)}</div>`,
    // une seule vue (l'entrée du cadre l'a demandée) : son nom en titre
    title = s.only ? TX[s.only] : meta.title;
  // un redessin de fond (la compagnie lue, la flotte relue, une synchronisation) garde le champ où l'on tape, sa sélection et le défilement (M56, M57) ;
  // celui qui amène à un champ demandé par l'adresse (field=, M54) le défile lui-même : keepScroll remettrait l'ancienne position
  const toField = s.view === 'sheets' && !!s.openField,
    render = () => {
      const held = FSV.heldMap(s.el); // la carte de l'état des aéronefs, gardée d'un dessin à l'autre (SOG-0988)
      s.el.innerHTML = `<style>${STYLE}${SHEETS_STYLE}${FSV.FS_STYLE}${HV.HIST_STYLE}${CV.COSTS_STYLE}${FLEET_TRACKS_STYLE}</style><h1>${esc(s.tt(title))}</h1>${tabs}${s.view === 'sheets' ? '<div data-sheets></div>' : s.edit ? editorHtml(s) : s.sheet ? sheetHtml(s) : listHtml(s)}`;
      if (s.view === 'sheets') {
        const id = s.openSheet,
          o = {
            field: s.openField,
            newType: s.openNew
          };
        s.openSheet = s.openNew = s.openField = '';
        s.sv.render(id, o);
      } else if (s.edit) refreshEditor(s);
      FSV.syncMap(s.el, s.ctx, s.fs, {
        held,
        alive: () => S === s,
        overlay: s.trk.overlay,
        onPick: ad => fsPick(s, ad)
      });
      if (s.fs) s.trk.attach(s.el, s.fs); // SOG-0993 : les trajets gardés, autour de la carte
    };
  if (toField) render();
  else keepScroll(s.el, render);
}

/** Ce qui a été tapé dans la recherche, mis en forme d'immatriculation quand il en a la forme (« fbhhh » → « F-BHHH ») ; '' sinon. */
function regOfQuery(q) {
  const t = String(q || '').trim().toUpperCase();
  if (!/^[A-Z0-9-]{3,10}$/.test(t)) return '';
  if (t.includes('-') || /^N\d/.test(t)) return t; // déjà écrite ainsi, ou un N américain (sans tiret)
  return /^[A-Z]{5}$/.test(t) ? `${t[0]}-${t.slice(1)}` : t;
}
/** Sous « Aucun aéronef ne correspond » (SOG-0269, SOG-0271) : « Créer F-BHHH » (la fiche neuve, l'immatriculation remplie) et
 *  « Rechercher sur rzjets.net », un lien qui ouvre le site d'un tiers dans un nouvel onglet à l'adresse de l'immatriculation (geste du
 *  pilote ; la suite ne lit jamais ce site : ni lanceur, ni aspiration). '' sans saisie qui ait la forme d'une immatriculation. */
function noHitActions(s) {
  const reg = regOfQuery(s.q);
  if (!reg) return '';
  const url = `https://rzjets.net/aircraft/?registry=${encodeURIComponent(reg.replace(/-/g, ''))}`;
  regAsk(s, {
    reg
  });
  const line = regLineHtml(s, reg);
  return `${line}<div class="f-row ac-nohit"><button type="button"${line.includes('data-do="addreg"') ? '' : ' class="primary"'} data-do="addq" data-newreg="${esc(reg)}">${esc(s.tt(TX.createReg, { reg }))}</button><a class="f-linkbtn" data-rzjets href="${esc(url)}" target="_blank" rel="noopener noreferrer" title="${esc(s.tt(TX.searchRzHint))}">${esc(s.tt(TX.searchRz))}</a></div>`;
}

/* ---- SOG-0270 : le registre français des immatriculations (AeroDB, verbe aircraft/registry, lecture seule) ----
 * Le verbe passe par regen/job (déjà déclaré par ce module : rien n'élargit l'accès du lanceur). Il ne rend aucun nom de personne :
 * immatriculation, constructeur, modèle, numéro de série, aérodrome d'attache (vide pour 55 % des lignes). Le type du registre est un
 * LIBELLÉ : rapproché de nos types par la base locale, dit « suggestion », jamais deviné (un type non reconnu se montre tel quel). Rien
 * n'est écrit hormis la fiche que le pilote enregistre lui-même. */

/** Une clé de question au registre ; null si la question n'a pas la forme que le verbe accepte (rien n'est alors demandé). */
function regKey(args) {
  if (args.reg) return /^[A-Z0-9 -]{2,12}$/.test(args.reg) ? `r:${args.reg.replace(/-/g, '')}` : null;
  const t = String(args.type || '').trim().toLowerCase().replace(/\s+/g, ' ');
  return t.length >= 3 && t.length <= 60 && /^[\p{L}\p{N}_ .+/-]+$/u.test(t) ? `t:${t}` : null;
}
/** Un texte du registre, borné (le fichier est déposé par le pilote : une entrée non fiable). */
const regText = (v, n) => String(v ?? '').replace(/[\u0000-\u001f]/g, ' ').trim().slice(0, n);
/** Une ligne du registre, gardée seulement si son immatriculation en a la forme ; les seuls champs du contrat. */
function regRow(r) {
  const reg = regText(r?.reg, 12).toUpperCase();
  if (!/^[A-Z0-9-]{2,12}$/.test(reg) || !regText(r.model, 60)) return null; // une ligne sans modèle ne dit rien d'utile
  return {
    reg,
    maker: regText(r.maker, 60),
    model: regText(r.model, 60),
    base: regText(r.base, 40)
  };
}
/** SOG-0341 : le registre publié dans le dépôt des données (registry/fr_immat.json), reconstruit une fois par séance comme une entrée
 *  non sûre (registry_read.js) ; null s'il est absent ou d'une autre forme. */
function regPublished(s) {
  return s.regPub ||= Promise.resolve().then(() => s.ctx.data?.get?.(RR.REG_PATH)).then(doc => RR.rebuildRegistry(doc)).catch(() => null);
}
/** La réponse du registre publié à une question, dans la forme de celle du verbe ; null sans registre publié lisible (rien n'est dit). */
async function regFromPublished(s, args, key) {
  const reb = await regPublished(s);
  if (!reb) return null;
  const models = await Promise.resolve().then(() => s.ctx.data?.get?.(RR.MODELS_PATH)).then(doc => RR.rebuildModels(doc, reb)).catch(() =>
      null),
    res = RR.lookupRegistry(reb, args.reg ? {
      reg: args.reg
    } : {
      type: key.slice(2)
    }, args.reg ? 5 : 50, models);
  return {
    rows: res.rows.map(regRow).filter(Boolean),
    source: RR.REG_CREDIT,
    date: reb.date,
    truncated: res.truncated,
    origin: 'published'
  };
}
/** Demande au registre (une fois par question et par séance, 350 ms après la dernière frappe) ; le dessin suit la réponse. Avec le
 *  lanceur du poste : son verbe aircraft/registry (qui lit lui-même le fichier publié quand le poste n'a pas d'export). Sans lanceur (le
 *  téléphone, le site publié) : le registre publié dans le dépôt des données (SOG-0341). Lanceur occupé, réponse illisible ou aucun
 *  registre : rien n'est dit (la question pourra être reposée). */
function regAsk(s, args) {
  const key = regKey(args);
  if (!key || s.regs.has(key)) return;
  const viaLauncher = typeof s.ctx.launcher?.job === 'function';
  clearTimeout(s.regTimer);
  s.regTimer = setTimeout(async () => {
    if (S !== s || s.regs.has(key)) return;
    s.regs.set(key, {
      wait: true
    });
    let v = null;
    if (!viaLauncher) v = await regFromPublished(s, args, key).catch(() => null);
    else try {
      const r = await s.ctx.launcher.job('regen/job', {
        set: 'aircraft',
        verb: 'registry',
        args: {
          ...(args.reg ? {
            reg: args.reg
          } : {
            type: key.slice(2)
          }),
          limit: args.reg ? 5 : 50
        }
      });
      const x = r?.result;
      if (x && typeof x === 'object' && x.ok === true) v = x.absent === true ? {
        absent: true,
        rows: []
      } : {
        rows: (Array.isArray(x.rows) ? x.rows : []).slice(0, 200).map(regRow).filter(Boolean),
        source: regText(x.source, 80),
        date: /^\d{4}-\d{2}-\d{2}$/.test(String(x.date || '')) ? x.date : '',
        truncated: x.truncated === true
      };
    } catch {
      v = null;
    }
    if (S !== s) return;
    if (!v) return s.regs.delete(key);
    if (args.reg) {
      const row = v.rows.find(x => x.reg.replace(/-/g, '') === args.reg.replace(/-/g, ''));
      if (row) row.sug = await typeOfRegistry(s, row);
    }
    if (S !== s) return;
    s.regs.set(key, v);
    regRedraw(s);
  }, 350);
}
/** Redessine ce que le registre a répondu, là où l'écran le montre encore (la ligne sous « Aucun aéronef », ou la recherche de
 *  l'éditeur). */
function regRedraw(s) {
  if (s.view !== 'fleet') return;
  if (!s.edit) {
    const reg = regOfQuery(s.q),
      line = s.el.querySelector('[data-regline]');
    if (reg && line) line.outerHTML = regLineHtml(s, reg);
    // le registre connaît l'immatriculation : « Créer à l'identique » est le geste premier, « Créer F-BHHH » (vide) passe en second
    s.el.querySelector('[data-do="addq"]')?.classList.toggle('primary', !s.el.querySelector('[data-do="addreg"]'));
    return;
  }
  const res = s.el.querySelector('[data-regres]');
  if (res) res.innerHTML = regResHtml(s);
}
/** La date du registre dite à la façon de la langue (« 01/10/2026 »), ou telle quelle. */
function regDate(s, d) {
  if (!d) return '?';
  try {
    return new Date(`${d}T00:00:00Z`).toLocaleDateString(s.ctx.lang?.() || 'fr', {
      timeZone: 'UTC'
    });
  } catch {
    return d;
  }
}
/** « CESSNA 172 S », le libellé du registre tel quel ; sans constructeur (le lecteur le vide quand moins de dix aéronefs le portent :
 *  un constructeur amateur est une personne), « RV-7 · constructeur non précisé » : jamais un libellé du constructeur seul. */
const regLabel = (s, row) => row.maker ? `${row.maker} ${row.model}`.trim() : s.tt(TX.regNoMaker, {
  model: row.model || '?'
});
/** Le type proposé pour une ligne du registre : le code de la base locale des types dont un mot du modèle (« 172 », « PA-28 »)
 *  est EXACTEMENT un mot du libellé du registre, et dont le nom porte le constructeur du registre ; un seul candidat, sinon '' (non
 *  reconnu : jamais deviné ; « SR22 » ne devient pas « SR22T »). */
async function typeOfRegistry(s, row) {
  const A = await Promise.resolve().then(() => s.ctx.aerodb?.aircraft?.()).catch(() => null);
  if (typeof A?.searchTypes !== 'function') return '';
  const fold = v => String(v || '').toUpperCase().replace(/[^A-Z0-9]/g, ''),
    // les mots d'un libellé : chacun, et ses morceaux joints par leurs tirets (« PA-28-181 » → PA, PA28, PA28181)
    words = text => new Set(String(text || '').split(/[\s/]+/).flatMap(w => {
      const parts = w.split('-').filter(Boolean);
      return parts.map((_, i) => fold(parts.slice(0, i + 1).join('')));
    }).filter(w => /\d/.test(w) && w.length >= 2)),
    mine = words(row.model),
    maker = fold(String(row.maker || '').split(/\s+/)[0]), // un filtre seulement : le type se lit toujours dans le MODÈLE
    asks = [...new Set(String(row.model || '').split(/[\s/-]+/).map(fold).filter(w => /\d/.test(w) && w.length >= 2))],
    found = new Set();
  for (const q of asks) {
    const hits = await Promise.resolve().then(() => A.searchTypes(q, 20)).catch(() => []) || [];
    for (const h of Array.isArray(hits) ? hits : []) {
      const code = String(h?.code || '').toUpperCase(),
        label = String(h?.label || '').replace(/\s*\([A-Z0-9]{2,4}\)\s*$/, '');
      if (code && [...words(label)].some(w => mine.has(w)) && (!maker || maker.length < 3 || fold(label).includes(maker))) found.add(
        code);
    }
  }
  return found.size === 1 ? [...found][0] : '';
}
/** La ligne du registre sous « Aucun aéronef ne correspond » : « F-BHHH : CESSNA 172 S (registre français, données du …) », l'aérodrome
 *  d'attache seulement s'il est au registre, le type proposé (suggestion) ou « non reconnu », et « Créer à l'identique » ; « registre
 *  non déposé sur ce poste » et le lien vers Données quand le registre manque ; rien sinon. */
function regLineHtml(s, reg) {
  const v = s.regs.get(regKey({
    reg
  }));
  if (!v || v.wait) return '<div data-regline hidden></div>';
  if (v.absent) return `<p class="f-muted ac-regline" data-regline data-absent>${esc(s.tt(TX.regAbsent))} <a href="${REG_DATA_HREF}">${esc(s.tt(TX.regDataLink))}</a></p>`;
  const row = v.rows.find(x => x.reg.replace(/-/g, '') === reg.replace(/-/g, ''));
  if (!row) return '<div data-regline hidden></div>';
  const head = s.tt(TX.regLine, {
    reg: regOfQuery(row.reg) || row.reg,
    type: regLabel(s, row),
    date: regDate(s, v.date)
  }) + (row.base ? ` · ${s.tt(TX.regBase, { b: row.base })}` : '');
  return `<div class="ac-regline" data-regline title="${esc([v.source, v.date].filter(Boolean).join(', '))}"><p data-regsays>${esc(head)}</p><p class="f-muted" data-regsug>${esc(row.sug ? s.tt(TX.regSug, { t: row.sug }) : s.tt(TX.regNoType))}</p><button type="button" class="primary" data-do="addreg" data-newreg="${esc(reg)}">${esc(s.tt(TX.regSame))}</button></div>`;
}
/** Les immatriculations d'un type au registre (la recherche de l'éditeur d'un nouvel aéronef) : la source citée, sept lignes puis
 *  « n autres » ; « registre non déposé » ou « aucune » sinon. */
function regResHtml(s) {
  const key = regKey({
      type: s.edit?.rq || ''
    }),
    v = key ? s.regs.get(key) : null;
  if (!v || v.wait) return '';
  if (v.absent) return `<p class="f-muted" data-absent>${esc(s.tt(TX.regAbsent))} <a href="${REG_DATA_HREF}">${esc(s.tt(TX.regDataLink))}</a></p>`;
  if (!v.rows.length) return `<p class="f-muted" data-regnone>${esc(s.tt(TX.regNone))}</p>`;
  const shown = s.edit.rall ? v.rows : v.rows.slice(0, ROWS),
    rest = v.rows.length - shown.length,
    more = rest > 0 ? `<button type="button" class="f-linkbtn" data-do="regmore">${esc(s.tt(v.truncated ? TX.regMorePlus : TX.regMore, { n: rest }))}</button>` : '';
  return `<p class="f-muted" data-regsource>${esc(s.tt(TX.regSource, { source: v.source || '', date: regDate(s, v.date) }))}</p><div class="f-list">${shown.map((r, i) => `<button type="button" class="f-item ac-row" data-regpick="${i}"><span><b>${esc(r.reg)}</b> ${esc(regLabel(s, r))}</span><span class="f-muted">${esc(r.base)}</span></button>`).join('')}</div>${more}`;
}
/** Une fiche neuve remplie d'après une ligne du registre : l'immatriculation, le type proposé (vide s'il n'est pas reconnu), l'aérodrome
 *  d'attache s'il a la forme d'un indicateur OACI ; la note dit d'où cela vient. Rien n'est enregistré avant « Enregistrer ». */
function regFill(s, row, base = {}) {
  s.edit = {
    was: '',
    rq: s.edit?.rq || '',
    draft: FL.normalize({
      ...base,
      registration: regOfQuery(row.reg) || row.reg,
      type: row.sug || '',
      ...(isIcaoAlpha(row.base) ? {
        base: row.base
      } : {})
    }),
    note: {
      label: regLabel(s, row),
      sug: row.sug || ''
    }
  };
  draw(s);
  s.el.querySelector('[data-f="type"]')?.focus();
}
/** « 1 aéronef », « 0 aéronef », « 2 aéronefs » : le nombre et son nom, au singulier pour 0 et 1 en français, pour 1 seulement en
 *  anglais, en allemand et en espagnol (jamais « 0 aéronefs »). */
function countText(s, n) {
  const fr = (s.ctx.lang?.() || 'fr') === 'fr';
  return (fr ? n < 2 : n === 1) ? s.tt(TX.count1, {
    n
  }) : s.tt(TX.count, {
    n
  });
}
/** SOG-0270 : les types qui répondent à la saisie (FL.typesFor : la base des types et les fiches du registre), demandés à aerodb puis la
 *  liste redessinée sur place si la saisie n'a pas changé (le champ garde le focus et le curseur). Les fiches sont lues une fois. */
async function typesAsk(s) {
  const q = s.q;
  if (String(q || '').trim().length < 2) {
    s.qTypes = null;
    return;
  }
  const A = await Promise.resolve().then(() => s.ctx.aerodb?.aircraft?.()).catch(() => null);
  if (!s.sheetsSeen) s.sheetsSeen = await Promise.resolve().then(() => A?.sheets?.list?.()).catch(() => []) || [];
  if (s.q !== q || !s.el?.isConnected) return;
  s.qTypes = {
    q,
    list: FL.typesFor(q, {
      search: typeof A?.searchTypes === 'function' ? (t, n) => A.searchTypes(t, n) : null,
      sheets: s.sheetsSeen
    })
  };
  const box = s.el.querySelector('[data-pane="fleet"]');
  if (box) keepScroll(s.el, () => box.outerHTML = listHtml(s));
}
/** La liste : recherche, « Ajouter », sept lignes puis « N autres ». */
/** La ligne « Créer la fiche … » d'après un enregistrement (needSheet) : son geste, ou éteinte avec sa raison. */
const needSheetHtml = s => {
  const l = s.needSheet;
  return !l ? '' : `<p class="ac-needsheet" data-needsheet>${l.on ? `<button type="button" class="f-linkbtn" data-do="newsheet" data-code="${esc(l.code)}">${esc(l.text)}</button>` :
    `<span aria-disabled="true">${esc(l.text)}</span>`} <span class="f-muted">— ${esc(l.on ? l.where : l.why)}</span></p>`;
};

/** SOG-0988 (l'ergonome, 30 déc. 2026 : une seule liste) : la carte « État des aéronefs » ne garde que la carte des positions, au-dessus
 *  de la liste ; la ligne d'état de chaque aéronef entre dans sa ligne de la liste (fsLine) ; rien tant qu'elle n'est pas lue, que la flotte
 *  n'a aucun aéronef ou qu'aucun terrain n'est placé. */
/** Hors service : `operational: false` (schéma 1) ou `state: 'maintenance'` (schéma 2, SPEC § 3 L1) ; le mot de Flotte. */
const isOut = a => a?.operational === false || a?.state === 'maintenance';
const fsWide = () => matchMedia('(min-width: 980px)').matches;
const stateCard = s => FSV.mapCard(s.ctx, s.fs, {
  wide: fsWide(),
  mapOpen: s.fsMapOpen
});
/** La ligne d'état d'un aéronef de la liste (le rendu de Mes vols), '' sans état lu. */
function fsLine(s, a) {
  const r = s.fs?.rows.find(x => x.key === RR.normReg(a.registration));
  return r ? FSV.sayHtml(s.ctx, r, {
    wide: fsWide()
  }) : '';
}
/** Un terrain touché sur la carte : ses aéronefs ramenés en tête de la liste (même hors de la recherche ou au-delà des lignes montrées),
 *  surlignés, le premier ramené à l'écran ; un second toucher du même terrain les rend à leur place. */
function fsPick(s, ad) {
  s.fsPick = s.fsPick === ad ? '' : ad;
  draw(s);
  FSV.pick(s.el, s.fsPick); // la marque et les lignes du terrain choisi surlignées ; rien de choisi : tout démarqué
}
/** L'état des aéronefs relu (comptes rendus du dépôt, flotte de la compagnie courante, fiches) ; la liste redessinée quand elle est là. */
async function stateLoad(s) {
  // un numéro par lecture : une lecture plus ancienne qui finit après la neuve (la compagnie a changé entre-temps) ne remplace rien
  const seq = s.fsSeq = (s.fsSeq || 0) + 1,
    alive = () => S === s && s.fsSeq === seq,
    cr = await crFlights(s.ctx, alive);
  if (!alive()) return;
  const flights = [...cr.v3, ...cr.v2],
    fs = await FSV.loadFleetState(s.ctx, {
      flights,
      bad: cr.bad,
      alive
    });
  if (!alive()) return;
  s.fs = fs;
  s.fsFlights = flights; // SOG-0989 : la prochaine échéance de l'éditeur se recalcule sur les mêmes vols
  if (s.view === 'fleet' && !s.edit && !s.sheet) draw(s);
  else if (s.view === 'fleet' && s.sheet) { // SOG-0990 : la fiche ouverte reçoit ses coûts, le reste tel quel
    const box = s.el.querySelector('[data-pane="sheet"]'),
      a = shownOf(s).find(x => x.registration === s.sheet.reg),
      html = a ? costsOf(s, a) : '';
    const old = box?.querySelector('[data-costs]');
    if (old) old.outerHTML = html || '<section data-costs hidden></section>';
    else if (box && html) box.querySelector(':scope > .f-row:last-child')?.insertAdjacentHTML('beforebegin', html);
  }
}

function listHtml(s) {
  // SOG-0270 : la recherche des fiches (types de la base, fiches du registre) en plus de la flotte ; demandée une fois par saisie
  const tq = s.qTypes?.q === s.q ? s.qTypes.list : [],
    codes = new Set(tq.map(t => t.code)),
    all = shownOf(s), // SOG-0635 : une ligne par immatriculation (deux écritures d'une même immatriculation sont le même appareil)
    // SOG-0988 : les aéronefs du terrain touché sur la carte en tête, même hors de la recherche
    picked = s.fsPick && s.fs ? all.filter(a => s.fs.rows.some(r => r.key === RR.normReg(a.registration) && r.at?.ad === s.fsPick)) : [],
    hits = [...picked, ...all.filter(a => !picked.includes(a) && FL.matches(a, s.q, codes))],
    shown = s.all ? hits : hits.slice(0, Math.max(ROWS, picked.length)),
    // les types qui répondent, après les aéronefs ; « Créer <immatriculation> » seulement quand rien ne répond
    typeRows = s.q.trim() ? tq.map(t => `<button type="button" class="f-item ac-typerow" data-do="addtype" data-type="${esc(t.code)}"><span>${esc(s.tt(TX.addType, { label: t.label, code: t.code }))}</span></button>`).join('') : '',
    fsAd = a => s.fs?.rows.find(x => x.key === RR.normReg(a.registration))?.at?.ad || '',
    row = a => `<button type="button" class="f-item ac-row" data-reg="${esc(a.registration)}"${fsAd(a) ? ` data-fs-ad="${esc(fsAd(a))}"${s.fsPick && fsAd(a) === s.fsPick ? ' data-fs-hit' : ''}` : ''}><span>${titleHtml(s, a)}${a.variant ? ` <span class="f-muted">${esc(a.variant)}</span>` : ''}</span><span class="f-muted">${esc([(a.callsigns || []).join(' '), a.base].filter(Boolean).join(' · '))}${isOut(a) ? ` <span class="f-badge" data-kind="warn">${esc(s.tt(TX.out))}</span>` : ''}</span>${fsLine(s, a)}</button>`;
  return `${stateCard(s)}<div class="f-card" data-pane="fleet"><div class="f-row ac-head"><b data-fleetof>${esc(s.co ? s.tt(TX.fleetOf, { a: s.co }) : s.tt(TX.fleet))}</b> <span class="f-muted" data-count>${esc(countText(s, all.length))}</span><button type="button" class="primary" data-do="add">${esc(s.tt(TX.add))}</button></div>
    ${needSheetHtml(s)}
    <label class="f-field"><span class="f-sr">${esc(s.tt(TX.search))}</span><input type="search" data-k="q" value="${esc(s.q)}" placeholder="${esc(s.tt(TX.search))}" autocomplete="off"></label>
    <div class="f-list" data-list>${!all.length ? `<p class="f-muted">${esc(s.tt(TX.none))}</p>` : !hits.length ? `<p class="f-muted">${esc(s.tt(TX.noHit))}</p>` : shown.map(row).join('')}${typeRows}${hits.length || tq.length ? '' : noHitActions(s)}</div>${FSV.hoursNote(s.ctx, s.fs)}
    ${hits.length > shown.length ? `<button type="button" class="f-linkbtn" data-do="more">${esc(s.tt(TX.more, { n: hits.length - shown.length }))}</button>` : ''}</div>`;
}

/** L'éditeur d'un appareil : deux groupes de champs, la ligne des changements, les gestes. */
/** La recherche dans le registre d'un nouvel aéronef (« cessna 172 » → ses immatriculations). */
const regSearchHtml = s => `<div class="ac-regsearch" data-regsearch><label class="f-field">${esc(s.tt(TX.regSearch))}<input type="search" data-k="rq" value="${esc(s.edit.rq || '')}" placeholder="cessna 172" autocomplete="off" spellcheck="false"></label><div data-regres>${regResHtml(s)}</div></div>`;
/** SOG-0341 : la recherche dans le registre est offerte avec le lanceur du poste, ou sans lui (le téléphone) quand le registre publié
 *  est lisible — lu une fois ; à sa lecture, la recherche est posée en tête de l'éditeur ouvert (rien d'autre n'est redessiné). */
function regSearchable(s) {
  if (typeof s.ctx.launcher?.job === 'function') return true;
  if (s.regPubOk === undefined) {
    s.regPubOk = null; // lecture en cours
    regPublished(s).then(r => {
      s.regPubOk = !!r;
      const pane = r && S === s && s.edit && !s.edit.was ? s.el.querySelector('[data-pane="edit"]') : null;
      if (pane && !pane.querySelector('[data-regsearch]')) pane.insertAdjacentHTML('afterbegin', regSearchHtml(s));
    });
  }
  return s.regPubOk === true;
}

function editorHtml(s) {
  const d = s.edit.draft,
    field = (k, label, extra = '') => `<label class="f-field">${esc(s.tt(label))}<input data-f="${k}" value="${esc(k === 'callsigns' ? (d.callsigns || []).join(', ') : d[k] ?? '')}"${extra} autocomplete="off"></label>`,
    old = s.edit.was ? listOf(s).find(a => a.registration === s.edit.was) : null;
  const note = s.edit.note ? `<small class="f-muted" data-regnote>${esc(`${s.tt(TX.regFrom, { label: s.edit.note.label })} ${s.edit.note.sug ? s.tt(TX.regSug, { t: s.edit.note.sug }) : s.tt(TX.regNoType)}`)}</small>` : '',
    search = s.edit.was || !regSearchable(s) ? '' : regSearchHtml(s);
  return `<div class="f-card" data-pane="edit">${search}<fieldset class="ac-group"><legend>${esc(s.tt(TX.identity))}</legend>
      ${field('registration', TX.registration, ' autocapitalize="characters" spellcheck="false"')}
      ${field('type', TX.type, ' autocapitalize="characters" spellcheck="false" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="ac-typesug"')}<small class="f-muted" data-typeinfo></small>${note}
      <div class="ac-sug" id="ac-typesug" data-typesug role="listbox" aria-label="${esc(s.tt(TX.typeList))}" hidden></div>
      ${field('variant', TX.variant)}${field('operator', TX.operator)}<small class="f-muted" data-hint="operator">${esc(s.tt(TX.operatorHint))}</small></fieldset>
    <fieldset class="ac-group"><legend>${esc(s.tt(TX.operation))}</legend>
      ${field('callsigns', TX.callsigns, ' autocapitalize="characters" spellcheck="false"')}<small class="f-muted" data-hint="callsigns">${esc(s.tt(TX.callsignsHint))}</small>${field('base', TX.base, ' data-k="base" autocapitalize="characters" spellcheck="false" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="ac-adsug"')}<small class="f-muted ac-adname" data-adline="base"></small>
      <div class="ac-sug" id="ac-adsug" data-adsug role="listbox" aria-label="${esc(s.tt(s.AD.texts.listLabel))}" hidden></div>${field('tacticalNumber', TX.tactical)}
      <label class="f-check"><input type="checkbox" data-f="operational"${d.operational === false ? '' : ' checked'}>${esc(s.tt(TX.operational))}</label>
      ${old?.location ? `<p class="f-muted">${esc(s.tt(TX.location, { l: old.location, d: old.locationAt ? String(old.locationAt).slice(0, 10) : '' }))}</p>` : ''}</fieldset>
    ${histHtml(s, old)}<p class="f-muted" data-changes aria-live="polite"></p>
    <div class="f-row"><button type="button" class="primary" data-do="save">${esc(s.tt(TX.save))}</button>${s.edit.was ? `<button type="button" data-do="retire">${esc(s.tt(TX.retire))}</button>` : ''}<button type="button" data-do="back">${esc(s.tt(TX.back))}</button></div></div>`;
}

/** L'aéronef tel que l'éditeur le lit : « En service » décoché pour un aéronef en maintenance (schéma 2 `state`, ou schéma 1
 *  `operational: false`) — SOG-0989 : un schéma 2 en maintenance s'ouvrait « En service ». */
const edOf = a => a ? {
  ...a,
  operational: !(a.state === 'maintenance' || a.operational === false)
} : a;
/** Le jour d'aujourd'hui, AAAA-MM-JJ (UTC, comme les dates des comptes rendus). */
const today = () => new Date().toISOString().slice(0, 10);
/** La ligne d'état de l'aéronef `a` (lot 1), ou null. */
const rowOf = (s, a) => a ? s.fs?.rows.find(r => r.key === RR.normReg(a.registration)) || null : null;
/** Les heures au compteur de l'aéronef `a`, au dixième PAR DÉFAUT (comme un horamètre : jamais plus que volé, une révision notée à ce
 *  compteur ne repousse pas l'échéance), null sans ligne d'état. */
const hoursOf = (s, a) => {
  const r = rowOf(s, a);
  return r ? Math.floor(r.minutes / 6) / 10 : null;
};
/** L'historique que l'éditeur tient : les évènements du fichier, les ajoutés et les supprimés en attente d'« Enregistrer ». */
function histOf(s) {
  if (!s.edit.hist) {
    const old = s.edit.was ? listOf(s).find(a => a.registration === s.edit.was) : null;
    s.edit.hist = {
      base: FH.eventsOf(old),
      added: [],
      removed: []
    };
  }
  return s.edit.hist;
}
/** Le groupe « Historique » de l'éditeur (SOG-0989). */
function histHtml(s, old) {
  return HV.historyHtml(s.ctx, {
    hist: histOf(s),
    row: rowOf(s, old),
    open: !!s.edit.histOpen,
    currency: s.fs?.currency || '',
    now: today(),
    hoursNow: hoursOf(s, old)
  });
}

/** Les libellés des champs, pour la ligne des changements. */
const LABELS = {
  registration: TX.registration,
  type: TX.type,
  variant: TX.variant,
  operator: TX.operator,
  callsigns: TX.callsigns,
  base: TX.base,
  tacticalNumber: TX.tactical,
  operational: TX.operational
};

/** Le brouillon de l'éditeur, lu des champs. */
function readForm(s) {
  const d = {
    ...s.edit.draft
  };
  for (const el of s.el.querySelectorAll('[data-f]')) d[el.dataset.f] = el.type === 'checkbox' ? el.checked : el.value;
  return FL.normalize(d);
}

/** La ligne des changements et ce que la base dit du type (son nom, ou « absent de la base » : gardé, jamais refusé). */
async function refreshEditor(s) {
  s.AD?.paint(); // SOG-0490 : le nom du terrain sous le champ Base
  const d = readForm(s),
    old = s.edit.was ? listOf(s).find(a => a.registration === s.edit.was) : {},
    ch = FL.changed(edOf(old) || {}, d),
    line = s.el.querySelector('[data-changes]'),
    short = k => s.tt(LABELS[k]).replace(/\s*\(.*\)$/, ''),
    hist = histOf(s),
    fields = !ch.length ? '' : s.tt(ch.length === 1 ? TX.change1 : TX.changes, {
      n: ch.length,
      l: ch.map(short).join(', ')
    }),
    say = due => [fields, HV.pendingText(s.ctx, hist, due)].filter(Boolean).join(' ') || s.tt(TX.noChange);
  if (line) line.textContent = say(null);
  // SOG-0989 : avec des évènements à enregistrer, la prochaine échéance telle qu'elle sera (avant « Enregistrer », jamais après)
  if (line && (hist.added.length || hist.removed.length)) {
    const ed = s.edit,
      row = await previewOf(s.ctx, {
        ...(old || {}),
        ...d,
        events: HV.listOf(hist).map(x => x.e)
      }, {
        flights: s.fsFlights || [],
        alive: () => S === s && s.edit === ed
      });
    if (S !== s || s.edit !== ed) return;
    line.textContent = say(row?.due || null);
  }
  const info = s.el.querySelector('[data-typeinfo]');
  if (!info) return;
  if (!d.type) return info.textContent = '';
  const A = await Promise.resolve().then(() => s.ctx.aerodb?.aircraft?.()).catch(() => null),
    hit = A?.searchTypes ? (await Promise.resolve(A.searchTypes(d.type, 5)).catch(() => []) || []).find(x => String(x.code || x.type || x
      .icao ||
      '').toUpperCase() === d.type) : null,
    label = hit ? String(A.label?.(d.type) || hit.name || hit.label || d.type) : '';
  if (S !== s || !s.edit || readForm(s).type !== d.type) return;
  info.textContent = hit ? s.tt(TX.typeKnown, {
    t: label
  }) : s.tt(TX.typeFree);
}

/** Saisie : la recherche de la liste, ou un champ de l'éditeur (la ligne des changements suit). */
function onInput(s, e) {
  if (e.target.dataset.k === 'acperiod' && CV.PERIODS.includes(e.target.value)) { // SOG-0990 : la période des coûts, le groupe redessiné
    s.costPeriod = e.target.value;
    const box = s.el.querySelector('[data-pane="sheet"] [data-costs]'),
      a = shownOf(s).find(x => x.registration === s.sheet?.reg);
    if (box && a) box.outerHTML = costsOf(s, a);
    s.el.querySelector('[data-pane="sheet"] [data-k="acperiod"]')?.focus();
    return;
  }
  if (e.target.dataset.k === 'q') {
    s.q = e.target.value;
    s.all = false;
    typesAsk(s); // SOG-0270 : les types qui répondent, la liste redessinée à la réponse
    const box = s.el.querySelector('[data-pane="fleet"]');
    if (box) keepScroll(s.el, () => box.outerHTML = listHtml(s));
    return;
  }
  if (e.target.dataset.k === 'rq' && s.edit) { // SOG-0270 : les immatriculations d'un type au registre
    s.edit.rq = e.target.value;
    s.edit.rall = false;
    const res = s.el.querySelector('[data-regres]');
    if (res) res.innerHTML = regResHtml(s);
    return regAsk(s, {
      type: e.target.value
    });
  }
  if (e.target.dataset.f === 'type' && s.edit && !s.TS.picking()) typeSuggest(s, e.target);
  if (e.target.dataset.k === 'base' && s.edit) s.AD.onInput(e); // SOG-0490 : le nom sous le champ et la liste des terrains
  if (e.target.dataset.f && s.edit) refreshEditor(s);
}

/** Propositions du champ Type (deux caractères au moins, sans casse) : les types de la base (code, nom) qui commencent par le texte,
 *  chacun avec sa fiche s'il en a une, puis les fiches dont l'identifiant, le nom ou le type le contient ; sept au plus. Le choix
 *  écrit le code du type seul (la flotte au schéma 1 n'a pas de champ de fiche). */
async function typeSuggest(s, input) {
  const t = s.TS.ticket(),
    q = input.value.trim();
  if (q.length < 2) return s.TS.close();
  const A = await Promise.resolve().then(() => s.ctx.aerodb?.aircraft?.()).catch(() => null),
    [types, sheets] = await Promise.all([Promise.resolve().then(() => A?.searchTypes?.(q, ROWS)).catch(() => []),
      Promise.resolve().then(() => A?.sheets?.list?.()).catch(() => [])
    ]);
  if (!s.TS.live(t) || S !== s) return;
  const Q = q.toUpperCase(),
    code = sh => String(sh?.icao || sh?.type || '').toUpperCase(),
    list = Array.isArray(sheets) ? sheets : [],
    sheetOf = c => list.find(sh => code(sh) === c),
    hits = (Array.isArray(types) ? types : []).filter(x => x?.code).map(x => {
      const sh = sheetOf(String(x.code).toUpperCase());
      return {
        value: String(x.code).toUpperCase(),
        label: [x.label && x.label !== x.code ? x.label : '', sh ? s.tt(TX.typeSheet, {
          id: sh.id
        }) : ''].filter(Boolean).join(' · ')
      };
    });
  for (const sh of list)
    if (code(sh) && !hits.some(h => h.value === code(sh)) && [sh.id, sh.name, code(sh)].some(v => String(v || '').toUpperCase().includes(
        Q)))
      hits.push({
        value: code(sh),
        label: [sh.name && sh.name !== code(sh) ? sh.name : '', s.tt(TX.typeSheet, {
          id: sh.id
        })].filter(Boolean).join(' · ')
      });
  s.TS.show(input, hits.slice(0, ROWS));
}

/** Gestes : ouvrir une ligne, ajouter, « N autres », enregistrer, retirer, revenir. */
async function onClick(s, e) {
  if (s.view === 'fleet' && (s.TS?.onClick(e) || s.AD?.onClick(e))) return; // une proposition du champ Type ou du champ Base
  const tab = e.target.closest('[data-view]');
  if (tab) return showView(s, tab.dataset.view);
  if (s.view === 'sheets') return s.sv.onClick(e);
  const row = e.target.closest('[data-reg]');
  if (row && !s.edit && !s.sheet) { // SOG-0635 (a) : un toucher ouvre la FICHE en lecture ; « Modifier » est dans la fiche
    s.sheet = {
      reg: row.dataset.reg
    };
    draw(s);
    return s.el.querySelector('[data-actitle]')?.scrollIntoView?.({
      block: 'nearest'
    });
  }
  const pick = e.target.closest('[data-regpick]');
  if (pick && s.edit) { // SOG-0270 : une immatriculation du registre choisie : la fiche se remplit (le type, une suggestion)
    const v = s.regs.get(regKey({
        type: s.edit.rq || ''
      })),
      row = v?.rows?.[Number(pick.dataset.regpick)];
    if (!row) return;
    const base = readForm(s),
      sug = await typeOfRegistry(s, row);
    if (S !== s || !s.edit) return;
    return regFill(s, {
      ...row,
      sug
    }, base);
  }
  const b = e.target.closest('[data-do]');
  if (!b) return;
  if (b.dataset.do !== 'save') s.needSheet = null; // la ligne « Créer la fiche » suit l'enregistrement qui l'a fait paraître, pas plus
  switch (b.dataset.do) {
    case 'add':
      s.edit = {
        was: '',
        draft: FL.normalize({})
      };
      draw(s);
      return s.el.querySelector('[data-f="registration"]')?.focus();
    case 'addtype': // SOG-0270 : « ajouter un aéronef de ce type » : la fiche neuve, le type rempli
      s.edit = {
        was: '',
        draft: FL.normalize({
          type: String(b.dataset.type || '').slice(0, 8)
        })
      };
      draw(s);
      return s.el.querySelector('[data-f="registration"]')?.focus();
    case 'addq': // SOG-0269 : « Créer F-BHHH » : la fiche neuve, l'immatriculation tapée remplie
      s.edit = {
        was: '',
        draft: FL.normalize({
          registration: regOfQuery(b.dataset.newreg)
        })
      };
      draw(s);
      return s.el.querySelector('[data-f="type"]')?.focus();
    case 'addreg': { // SOG-0270 : « Créer à l'identique » : la fiche neuve d'après la ligne du registre
      const reg = b.dataset.newreg,
        v = s.regs.get(regKey({
          reg
        })),
        row = v?.rows?.find(x => x.reg.replace(/-/g, '') === reg.replace(/-/g, ''));
      return row && regFill(s, row);
    }
    case 'newsheet': // « Créer la fiche C30J » : la création préremplie de la vue Fiches, comme l'adresse #aircraft?new=C30J (SOG-0872)
      s.openNew = String(b.dataset.code || '').replace(/[^A-Z0-9]/g, '').slice(0, 8);
      return s.openNew && showView(s, 'sheets');
    case 'regmore':
      s.edit.rall = true;
      return regRedraw(s);
    case 'more':
      s.all = true;
      return draw(s);
    case 'back': // l'éditeur se ferme : retour à la fiche quand on en venait, sinon à la liste
      s.edit = null;
      return draw(s);
    case 'hist-open': // SOG-0989 : la ligne de saisie d'un évènement
    case 'hist-cancel':
      if (!s.edit) return;
      s.edit.draft = readForm(s);
      s.edit.histOpen = b.dataset.do === 'hist-open';
      draw(s);
      return s.el.querySelector(s.edit.histOpen ? '[data-h="kind"]' : '[data-do="hist-open"]')?.focus();
    case 'hist-push': {
      if (!s.edit) return;
      const v = k => s.el.querySelector(`[data-h="${k}"]`)?.value ?? '',
        r = HV.pushEvent(histOf(s), {
          kind: v('kind'),
          date: v('date'),
          hours: v('hours'),
          cost: v('cost'),
          note: v('note')
        });
      if (r.refused) return s.ctx.notify(s.ctx.t(HV.TX[r.refused]), 'warn');
      s.edit.draft = readForm(s);
      s.edit.histOpen = false;
      draw(s);
      return s.el.querySelector('[data-do="hist-open"]')?.focus();
    }
    case 'hist-del':
      if (!s.edit) return;
      s.edit.draft = readForm(s);
      HV.dropEvent(histOf(s), String(b.dataset.ev || ''));
      return draw(s);
    case 'modify': { // SOG-0635 : « Modifier » de la fiche ouvre l'éditeur de l'appareil montré
      const a = listOf(s).find(x => x.registration === s.sheet?.reg) || null;
      if (!a) return;
      s.edit = {
        was: a.registration,
        draft: FL.normalize(edOf(a))
      };
      return draw(s);
    }
    case 'sheetback':
      s.sheet = null;
      return draw(s);
    case 'dupkeep':
      return dupKeep(s);
    case 'save':
      return save(s);
    case 'retire':
      return retire(s);
  }
}

/** Enregistre l'appareil de l'éditeur : immatriculation exigée et unique, fichier relu juste avant, un seul appareil changé. */
async function save(s) {
  const d = readForm(s),
    by = s.ctx.identity?.trigram || '';
  if (!d.registration) return s.ctx.notify(s.tt(TX.needReg), 'warn');
  // SOG-0635 (c) : l'identité se juge sans tiret ni espace, en majuscules — « FHABC » est F-HABC déjà dans la flotte ; la fiche modifiée
  // elle-même (même forme enregistrée) n'est pas un doublon
  const file = await s.ctx.data.get(s.fleetPath),
    was = String(s.edit.was || '').toUpperCase(),
    taken = (file?.aircraft || []).find(a => RR.normReg(a?.registration) === RR.normReg(d.registration) && FL.regKey(a?.registration) !==
      was);
  if (taken) return s.ctx.notify(s.tt(TX.dupReg, {
    r: FL.regKey(taken.registration)
  }), 'warn');
  const merged = FL.upsert(file, d, {
      was: s.edit.was,
      by
    }),
    next = withHistory(s, merged, file, d, by);
  await s.ctx.data.put(s.fleetPath, next);
  if (S !== s) return;
  s.fleet = RR.fleetRead(next);
  s.edit = null;
  if (s.sheet) s.sheet.reg = d.registration; // SOG-0635 : la fiche montre l'appareil enregistré (son immatriculation a pu changer)
  // SOG-0313 : un appareil créé depuis la recherche (« fnew9 » → F-NEW9) est dans la liste au retour : une recherche qui ne le trouve pas
  // est vidée
  if (!FL.matches(d, s.q)) s.q = '';
  draw(s);
  publishStatus(s);
  s.ctx.notify(s.tt(TX.saved, {
    r: d.registration
  }), 'ok');
  needSheet(s, d.type);
}

/** SOG-0989 : le fichier à écrire, après les champs de l'éditeur : l'état écrit des deux façons (schéma 2 `state`, schéma 1
 *  `operational`) d'après « En service », l'évènement « état » d'un changement d'état (daté du jour, aux heures du moment ; aucun sans
 *  heures connues), puis les évènements supprimés et ajoutés dans l'éditeur. Un aéronef retiré garde son état. */
function withHistory(s, merged, file, d, by) {
  const k = RR.normReg(d.registration),
    was = String(s.edit.was || '').toUpperCase(),
    old = was ? (file?.aircraft || []).find(a => FL.regKey(a?.registration) === was) || null : null;
  let out = {
    ...merged,
    aircraft: (merged.aircraft || []).map(a => a && RR.normReg(a.registration) === k && a.state !== 'retired' ? {
      ...a,
      state: d.operational ? 'service' : 'maintenance',
      operational: d.operational
    } : a)
  };
  const now = new Date().toISOString(),
    hours = hoursOf(s, old),
    after = out.aircraft.find(a => a && RR.normReg(a.registration) === k),
    st = hours === null ? null : FH.stateEvent(old, after, {
      date: today(),
      hours
    }),
    hist = histOf(s);
  for (const key of hist.removed) out = FH.removeEvent(out, d.registration, hist.base[Number(key.slice(1))], {
    by,
    now
  }) || out;
  for (const e of [...hist.added, ...(st ? [st] : [])]) out = FH.addEvent(out, d.registration, e, {
    by,
    now
  }).file || out;
  return out;
}

/** Après l'enregistrement d'un appareil dont le type n'a pas de fiche de performances au registre (ni son code ni son type) : la ligne « Créer la
 *  fiche C30J — Maintenance › Fiches » en tête de la Flotte, son geste ouvre la création préremplie (comme #aircraft?new=C30J, SOG-0872) ; éteinte avec sa
 *  raison sous le niveau Courant (createSheetLine) ; rien sans registre lisible, ni pour un type qui n'a pas la forme d'un code. */
async function needSheet(s, type) {
  s.needSheet = null; // la ligne nomme le type de l'appareil QU'ON VIENT d'enregistrer, jamais celui d'un enregistrement d'avant
  const line = createSheetLine(type, {
    level: s.ctx.level,
    tr: row => s.ctx.t(row)
  });
  if (!line) return;
  const A = await Promise.resolve().then(() => s.ctx.aerodb?.aircraft?.()).catch(() => null),
    list = A?.sheets ? await A.sheets.list().catch(() => null) : null;
  if (S !== s || !Array.isArray(list) || list.some(x => [x?.icao, x?.type].some(v => String(v || '').trim().toUpperCase() === line.code)))
    return;
  s.needSheet = line;
  if (!s.edit && !s.sheet && s.view === 'fleet') draw(s);
}

/** SOG-0635 (c), règle SOG-0314 : deux fiches pour une même immatriculation — la montrée est gardée, les autres retirées après la question
 *  (le fichier relu juste avant ; rien d'autre ne change). */
async function dupKeep(s) {
  const g = groupsOf(s).find(x => x.all.some(a => a.registration === s.sheet?.reg));
  if (!g || g.all.length < 2) return;
  const keep = g.shown.registration,
    rest = g.all.filter(x => x !== g.shown),
    others = rest.map(x => x.registration),
    // SOG-0635 : ce qui part avec chaque fiche retirée, VU avant le choix — les champs où elle diffère de la fiche gardée, « libellé du
    // formulaire : valeur de la fiche retirée » (aucune phrase neuve ; rien sans différence ; aucune fusion des données)
    fr = (s.ctx.lang?.() || 'fr') === 'fr',
    lab = k => s.tt(k === 'operational' ? TX.sheetState : LABELS[k]).replace(/\s*\(.*\)$/, ''),
    val = (a, k) => k === 'callsigns' ? (a.callsigns || []).join(', ') : k === 'operational' ? s.tt(a.operational === false ? TX
      .sheetOut : TX
      .operational) : String(a[k] ?? ''),
    sections = rest.map(x => ({
      id: 'dupdiff',
      title: x.registration,
      lines: FL.changed(g.shown, x).filter(k => k !== 'registration').map(k => `${lab(k)}${fr ? '\u202f:' : ':'} ${val(FL.normalize(x), k) || '—'}`)
    })).filter(x => x.lines.length);
  if (!await s.ctx.ask(s.tt(TX.dupAsk, {
      r: keep,
      o: others.join(', ')
    }), {
      ok: s.tt(TX.retire),
      sections
    })) return;
  let next = await s.ctx.data.get(s.fleetPath);
  for (const o of others) next = FL.retire(next, o, {
    by: s.ctx.identity?.trigram || ''
  });
  await s.ctx.data.put(s.fleetPath, next);
  if (S !== s) return;
  s.fleet = RR.fleetRead(next);
  s.sheet = {
    reg: keep
  };
  draw(s);
  publishStatus(s);
  s.ctx.notify(s.tt(TX.retired, {
    r: others.join(', ')
  }), 'ok');
}
/** Retire l'appareil de l'éditeur, après la question (sa fiche, s'il en a une, est gardée). */
async function retire(s) {
  const r = s.edit.was;
  if (!r || !await s.ctx.ask(s.tt(TX.askRetire, {
      r
    }), {
      ok: s.tt(TX.retire)
    })) return;
  const next = FL.retire(await s.ctx.data.get(s.fleetPath), r, {
    by: s.ctx.identity?.trigram || ''
  });
  await s.ctx.data.put(s.fleetPath, next);
  if (S !== s) return;
  s.fleet = RR.fleetRead(next);
  s.edit = null;
  s.sheet = null; // SOG-0635 : l'appareil retiré n'a plus de fiche
  draw(s);
  publishStatus(s);
  s.ctx.notify(s.tt(TX.retired, {
    r
  }), 'ok');
}
