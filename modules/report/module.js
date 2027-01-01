// V3 report — le compte rendu de mission de l'appli Pilote, monté par le cadre (frame/SPEC.md § 3.2 ;
// modules/report/SPEC.md, INTEGRATION.md). Trois pas, Vol · Mission · Résultat (un à la fois sur téléphone, côte à côte
// sur écran large), un bouton d'enregistrement collant en bas ; rien d'obligatoire : ce qui manque est dit au Résultat.
// Un CR = un enregistrement JSON, cr/reports/<année>/<n° de CR>.json (fusion record) : l'entrée du registre V2
// (shared/mission_core/model.js, schéma 2) plus schema, updated_at et by ; le pont du lanceur le rejoue dans
// cr/missions.yaml pour la V2 et CPCO. Brouillon sur l'appareil (cache/report/draft.json). Vocabulaire, modèle et
// famille recopiés de la V2 (vocab.js, model.js, families/*.js) ; ici seulement l'écran et ctx.
import {
  meta
} from './meta.js'; // SOG-0728 : la meta du module (littéraux, sans import), lue par le cadre sans ouvrir ce fichier
import * as V from './vocab.js';
import * as M from './model.js';
import * as T from './text_import.js';
import * as Fpl from './fpl.js';
import * as LF from '../../frame/lib/last_flight.js';
import * as MC from '../../frame/lib/mission_categories.js'; // les catégories de la compagnie (SOG-0041)
import * as MT from '../../frame/lib/mission_themes.js'; // les thèmes de la compagnie, la charge d'une série (SOG-0202 T2)
import * as MS from '../../frame/lib/mission.js'; // categoryOf
import * as CF from '../../frame/lib/current_flight.js';
import * as P from '../../frame/lib/precision.js'; // SOG-0516 : le palier d'un posé de précision, RECALCULÉ du carnet (jamais lu)
import {
  formatLevel
} from '../../frame/lib/route_text.js';
import * as Site from '../../frame/lib/website.js';
import * as ER from './erase.js'; // « Supprimer ce CR » (report.8)
import {
  heldDoc
} from '../../frame/lib/held_doc.js?v=0'; // le CR rouvert est un document tenu ouvert : relu quand il change ailleurs, enregistré sur la version lue
import {
  createAdField
} from '../../frame/lib/ad_field.js'; // l'alpha 7 (l'ergonome, 21 déc. 2026) : le champ de terrain commun de la suite, ses six champs de terrain
import * as FL from '../flightlog/model.js'; // SOG-0921 : la clé de « Mes vols » (fromReport, keyOf) du lien « Débriefing du vol »
import {
  DX as FLDX
} from '../flightlog/debrief.js'; // ses mots, ceux de l'entrée de Mes vols
import * as PH from '../stats/phases.js'; // l'agrégat par vol des journaux Fuel Phase Monitor (§ 10.37 A étape 3)
import * as J from '../stats/journals.js'; // la lecture des journaux : fichier choisi, ou dossier Output par le lanceur
import * as TR from '../stats/tracks.js'; // SOG-0994 : le trajet d'un vol des journaux, réduit pour être gardé avec le CR (keepTrack)
import {
  fuelText
} from '../stats/fuel_text.js'; // la forme écrite d'un carburant mesuré, « au moins … » quand une part manque (SOG-0896)
import {
  copyText
} from '../../frame/lib/clipboard.js'; // marche aussi en http (tablette servie par le poste)
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne bouge ni le défilement ni la frappe
import {
  fmtZ,
  fmtZLocal,
  fmtDateZ
} from '../../frame/lib/time.js'; // heures en UTC, l'heure locale seulement à la mise en route
import AAR from './families/aar.js';
import COMMERCIAL from './families/commercial.js'; // le 17e thème (SOG-0202 T2)
import AIRBORNE from './families/airborne.js';
import AIRLIFT from './families/airlift.js';
import COMBAT from './families/combat.js';
import COMMAND from './families/command.js';
import FIRE from './families/fire.js';
import FI from './families/flight_inspection.js';
import HADR from './families/hadr.js';
import HEMS from './families/hems.js';
import ISR from './families/isr.js';
import LE from './families/law_enforcement.js';
import MARITIME from './families/maritime.js';
import SAR from './families/sar.js';
import SOF from './families/sof.js';
import SPECIAL from './families/special.js';
import SURVEY from './families/survey.js';
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition

export {
  meta
};

// les familles ajoutées par la compagnie (lot du 11/11 : « une famille ajoutée est aussi une famille du compte rendu ») : id → thème
const ADDED = {};
const FAMILIES = {
    AAR,
    COMMERCIAL,
    AIRBORNE,
    AIRLIFT,
    COMBAT,
    COMMAND,
    FIRE,
    FI,
    HADR,
    HEMS,
    ISR,
    LE,
    MARITIME,
    SAR,
    SOF,
    SPECIAL,
    SURVEY
  },
  PREFS = 'cache/report/prefs.json',
  DRAFT = 'cache/report/draft.json',
  LAST = 'cache/report/last_flights.json',
  STARTED = 'cache/report/started.json', // vols démarrés déjà rapportés : { done: [started.at, …] }
  HANDOFF = 'pilot/handoff.json',
  SCHEMA = 'sog-report/1';

// ---------------------------------------------------------------- textes [fr, en, de, es]
const L = V.L;
const TX = {
  title: meta.title,
  steps: [L('Vol', 'Flight', 'Flug', 'Vuelo'), L('Mission', 'Mission', 'Einsatz', 'Misión'), L('Résultat', 'Result', 'Ergebnis',
    'Resultado')],
  next: L('Suivant →', 'Next →', 'Weiter →', 'Siguiente →'),
  save: L('Enregistrer', 'Save', 'Speichern', 'Guardar'),
  saveEdit: L('Enregistrer les modifications', 'Save changes', 'Änderungen speichern', 'Guardar cambios'),
  saved: L('CR {id} enregistré : il partira à la prochaine synchronisation.',
    'Report {id} saved: it will leave at the next synchronisation.',
    'Bericht {id} gespeichert: er geht bei der nächsten Synchronisation hinaus.',
    'Informe {id} guardado: saldrá en la próxima sincronización.'),
  // SOG-0606 : la TÊTE d'une écriture refusée (la cause est écrite par le cadre : ctx.writeFailText, « {tête} : {cause} » ; le texte brut du navigateur n'est jamais dit)
  saveFailed: L('CR non enregistré', 'Report not saved', 'Bericht nicht gespeichert', 'Informe no guardado'),
  afterSaveFailed: L('CR enregistré, mais le vol en cours n’a pas été clos', 'Report saved, but the current flight was not closed',
    'Bericht gespeichert, aber der aktuelle Flug wurde nicht abgeschlossen', 'Informe guardado, pero el vuelo actual no se cerró'),
  draftFailed: L('Brouillon non gardé', 'Draft not kept', 'Entwurf nicht gespeichert', 'Borrador no guardado'),
  // un geste qui remplace le formulaire (Nouveau CR, rouvrir un CR) au-dessus de saisies non enregistrées : on demande d'abord
  discardAsk: L('Ce compte rendu n’est pas enregistré : ce qui est saisi sera perdu.',
    'This report is not saved: what is typed will be lost.',
    'Dieser Bericht ist nicht gespeichert: die Eingaben gehen verloren.', 'Este informe no está guardado: lo escrito se perderá.'),
  discardOk: L('Abandonner la saisie', 'Discard it', 'Verwerfen', 'Descartar'),
  discardStay: L('Continuer la saisie', 'Keep typing', 'Weiter eingeben', 'Seguir escribiendo'),
  newReport: L('Nouveau CR', 'New report', 'Neuer Bericht', 'Nuevo informe'),
  // SOG-0827 : le mot de la suite pour l'impression (shared/mission_core) ; l'impression du navigateur propose aussi le PDF
  print: L('PDF / Imprimer', 'PDF / Print', 'PDF / Drucken', 'PDF / Imprimir'),
  recent: L('Mes derniers CR', 'My last reports', 'Meine letzten Berichte', 'Mis últimos informes'),
  noRecent: L('Aucun CR enregistré.', 'No report saved.', 'Kein Bericht gespeichert.', 'Ningún informe guardado.'),
  editing: L('Modification de {id}', 'Editing {id}', 'Bearbeitung von {id}', 'Edición de {id}'),
  ofOther: L('CR {id} de {t}', 'Report {id} by {t}', 'Bericht {id} von {t}', 'Informe {id} de {t}'),
  draftWord: L('Brouillon', 'Draft', 'Entwurf', 'Borrador'), // l'en-tête de la feuille imprimée d'un CR sans numéro (SOG-0827)
  draft: L('Brouillon repris ({d}).', 'Draft restored ({d}).', 'Entwurf wiederhergestellt ({d}).', 'Borrador recuperado ({d}).'),
  current: L('Vol en cours (carburant / carte)', 'Current flight (fuel / maps)', 'Aktueller Flug (Kraftstoff / Karte)',
    'Vuelo actual (combustible / mapa)'),
  use: L('Utiliser', 'Use', 'Übernehmen', 'Usar'),
  prefilledFrom: L('Prérempli depuis : {s}', 'Prefilled from: {s}', 'Vorausgefüllt aus: {s}', 'Rellenado desde: {s}'),
  enteredLocal: L('saisi {t} locale', 'entered {t} local', 'lokal eingegeben {t}', 'introducido {t} local'),
  startedAt: L('Vol démarré à {t}', 'Flight started at {t}', 'Flug gestartet um {t}', 'Vuelo iniciado a las {t}'),
  takenBlock: L('carburant bloc {f}', 'block fuel {f}', 'Blockkraftstoff {f}', 'combustible bloque {f}'),
  takenAltn: L('dégagement {a}', 'alternate {a}', 'Ausweichflugplatz {a}', 'alternativo {a}'),
  srcStarted: L('Vol démarré (carburant)', 'Flight started (fuel)', 'Flug gestartet (Kraftstoff)', 'Vuelo iniciado (combustible)'),
  srcQuote: L('Devis carburant', 'Fuel quote', 'Kraftstoffkalkulation', 'Cálculo de combustible'),
  // SOG-0516 : les posés de précision du vol, recalculés du carnet de sa mission
  srcBook: L('Carnet de la mission', 'Mission logbook', 'Einsatzlogbuch', 'Cuaderno de la misión'),
  precision: L('Posés de précision', 'Precision landings', 'Präzisionslandungen', 'Aterrizajes de precisión'),
  addPrecision: L('+ Posé', '+ Landing', '+ Landung', '+ Aterrizaje'),
  // SOG-0088 (a) : un point imposé par la mission sauté par un direct du contrôle (route.directs de Carburant)
  notOverflown: L('{id} non survolé : direct du contrôle vers {to} ({t}).', '{id} not overflown: direct from ATC to {to} ({t}).',
    '{id} nicht überflogen: Direkt der Flugsicherung nach {to} ({t}).', '{id} no sobrevolado: directo del control a {to} ({t}).'),
  filled: L('{n} champ(s) rempli(s) depuis {s}.', '{n} field(s) filled from {s}.', '{n} Feld(er) aus {s} ausgefüllt.',
    '{n} campo(s) rellenado(s) desde {s}.'),
  nothing: L('Rien à reprendre : les champs sont déjà remplis.', 'Nothing to take: the fields are already filled.',
    'Nichts zu übernehmen: die Felder sind schon ausgefüllt.', 'Nada que tomar: los campos ya están rellenados.'),
  more: L('Plus de champs', 'More fields', 'Weitere Felder', 'Más campos'),
  // SOG-0989 : l'atterrissage dur déclaré au compte rendu (lu par la maintenance : la grande révision devient due)
  hard: L('Atterrissage dur', 'Hard landing', 'Harte Landung', 'Aterrizaje duro'),
  hardNote: L('Note de l’atterrissage dur', 'Hard landing note', 'Notiz zur harten Landung', 'Nota del aterrizaje duro'),
  yes: L('Oui', 'Yes', 'Ja', 'Sí'),
  dep: L('Départ (OACI)', 'Departure (ICAO)', 'Abflug (ICAO)', 'Salida (OACI)'),
  arr: L('Arrivée (OACI)', 'Arrival (ICAO)', 'Ankunft (ICAO)', 'Llegada (OACI)'),
  family: L('Famille', 'Family', 'Familie', 'Familia'),
  tasking: L('Tâche / ordre de mission', 'Task / mission order', 'Auftrag / Einsatzbefehl', 'Tarea / orden de misión'),
  crew: L('Équipage', 'Crew', 'Besatzung', 'Tripulación'),
  addCrew: L('+ Membre', '+ Member', '+ Mitglied', '+ Miembro'),
  remove: L('Retirer', 'Remove', 'Entfernen', 'Quitar'),
  fuel: L('Carburant', 'Fuel', 'Kraftstoff', 'Combustible'),
  missing: L('À compléter (non bloquant) : {l}.', 'To complete (not blocking): {l}.', 'Zu ergänzen (nicht blockierend): {l}.',
    'Por completar (no bloqueante): {l}.'),
  complete: L('Rien ne manque.', 'Nothing is missing.', 'Nichts fehlt.', 'No falta nada.'),
  issues: {
    dateInvalid: L('date invalide', 'invalid date', 'ungültiges Datum', 'fecha no válida'),
    future: L('date dans le futur', 'date in the future', 'Datum in der Zukunft', 'fecha futura'),
    invalid: L('heure invalide ({v})', 'invalid time ({v})', 'ungültige Uhrzeit ({v})', 'hora no válida ({v})'),
    order: L('heures dans le désordre ({v} avant {o})', 'times out of order ({v} before {o})',
      'Zeiten in falscher Reihenfolge ({v} vor {o})',
      'horas desordenadas ({v} antes de {o})'),
    span: L('chronologie de plus de 20 h', 'timeline longer than 20 h', 'Zeitleiste länger als 20 h', 'cronología de más de 20 h'),
    fuel: L('carburant final supérieur au départ', 'final fuel above the start', 'Endkraftstoff über dem Start',
      'combustible final superior al inicial')
  },
  need: {
    reg: L('immatriculation', 'registration', 'Kennzeichen', 'matrícula'),
    times: L('décollage et atterrissage', 'take-off and landing', 'Start und Landung', 'despegue y aterrizaje'),
    crew: L('équipage', 'crew', 'Besatzung', 'tripulación'),
    fuel: L('carburant départ et arrivée', 'fuel at start and landing', 'Kraftstoff Start und Landung', 'combustible inicial y final'),
    outcome: L('résultat', 'outcome', 'Ergebnis', 'resultado'),
    mission: L('mission (famille et série reprises par défaut, pas encore vues)',
      'mission (family and series taken by default, not seen yet)',
      'Mission (Familie und Serie standardmäßig übernommen, noch nicht angesehen)',
      'misión (familia y serie tomadas por defecto, aún no vistas)')
  },
  toSee: L('à voir', 'to check', 'prüfen', 'por ver'),
  // la compagnie du compte rendu (SOG-0181) : tant qu'il n'est pas enregistré, un appui mène au choix de la compagnie
  airlineFor: L('Compte rendu pour {a}', 'Report for {a}', 'Bericht für {a}', 'Informe para {a}'),
  // SOG-0181 (refus du 10 nov. : « on peut bien choisir en sortie, mais on ne revient pas sur l'écran « CR » ») : la compagnie se choisit
  // ICI, sans quitter le compte rendu (FrameData.setAirline, comme le sélecteur de l'en-tête) ; le brouillon reste tel quel
  airlineChange: L('Changer', 'Change', 'Ändern', 'Cambiar'),
  airlinePick: L('Compagnie du compte rendu', 'Airline of the report', 'Gesellschaft des Berichts', 'Compañía del informe'),
  warnings: L('Vérifier : {l}.', 'Check: {l}.', 'Prüfen: {l}.', 'Comprobar: {l}.'),
  // sources du préremplissage
  sources: L('Autres sources', 'Other sources', 'Andere Quellen', 'Otras fuentes'),
  lastIvao: L('Mon dernier vol IVAO', 'My last IVAO flight', 'Mein letzter IVAO-Flug', 'Mi último vuelo IVAO'),
  lastVatsim: L('Mon dernier vol VATSIM', 'My last VATSIM flight', 'Mein letzter VATSIM-Flug', 'Mi último vuelo VATSIM'),
  simbrief: L('Plan de vol SimBrief', 'SimBrief flight plan', 'SimBrief-Flugplan', 'Plan de vuelo SimBrief'),
  paste: L('Coller un plan de vol, une page du tracker ou un METAR', 'Paste a flight plan, a tracker page or a METAR',
    'Flugplan, Tracker-Seite oder METAR einfügen', 'Pegar un plan de vuelo, una página del tracker o un METAR'),
  analyse: L('Analyser', 'Analyse', 'Auswerten', 'Analizar'),
  lastOn: L('Dernier vol {net}', 'Last flight on {net}', 'Letzter Flug auf {net}', 'Último vuelo en {net}'),
  choose: L('Plusieurs vols ces 7 jours : lequel ?', 'Several flights in the last 7 days: which one?',
    'Mehrere Flüge in den letzten 7 Tagen: welcher?',
    'Varios vuelos en los últimos 7 días: ¿cuál?'),
  none: L('Aucun vol {net} ces 7 derniers jours ({id}).', 'No {net} flight in the last 7 days ({id}).',
    'Kein {net}-Flug in den letzten 7 Tagen ({id}).',
    'Ningún vuelo {net} en los últimos 7 días ({id}).'),
  offline: L('Hors ligne : rien n’a été demandé.', 'Offline: nothing was requested.', 'Offline: nichts wurde angefragt.',
    'Sin conexión: no se pidió nada.'),
  needRelay: L('{net} n’est joignable que par le lanceur (clé, relais) : collez plutôt la page du vol.',
    '{net} can only be reached through the launcher (key, relay): paste the flight page instead.',
    '{net} ist nur über den Starter erreichbar (Schlüssel, Relais): stattdessen die Flugseite einfügen.',
    '{net} solo es accesible a través del lanzador (clave, relé): pegue la página del vuelo.'),
  netError: L('{net} n’a pas répondu ({e}).', '{net} did not answer ({e}).', '{net} hat nicht geantwortet ({e}).',
    '{net} no respondió ({e}).'),
  unknown: L('Texte non reconnu (plan de vol OACI, page du tracker IVAO ou StatSim, METAR).',
    'Text not recognised (ICAO flight plan, IVAO tracker or StatSim page, METAR).',
    'Text nicht erkannt (ICAO-Flugplan, IVAO-Tracker- oder StatSim-Seite, METAR).',
    'Texto no reconocido (plan de vuelo OACI, página del tracker IVAO o StatSim, METAR).'),
  replace: L('Remplacer les {n} champs déjà saisis', 'Replace the {n} fields already filled',
    'Die {n} bereits ausgefüllten Felder ersetzen',
    'Sustituir los {n} campos ya rellenados'),
  noId: L('Identifiant {net} à régler (⚙).', '{net} identifier to set (⚙).', '{net}-Kennung einstellen (⚙).',
    'Identificador {net} por ajustar (⚙).'),
  handoff: L('Repris de {s}', 'Taken from {s}', 'Übernommen aus {s}', 'Tomado de {s}'),
  // site de la compagnie
  saveSite: L('Enregistrer et inscrire sur le site', 'Save and record on the website', 'Speichern und auf der Website eintragen',
    'Guardar y registrar en el sitio'),
  siteUnset: L('adresse du site non réglée', 'website address not set', 'Website-Adresse nicht eingestellt',
    'dirección del sitio no ajustada'),
  // le CR d'un autre pilote (son `by` n'est pas mon trigramme) : lu et imprimé, jamais réécrit — un garde-fou contre l'erreur, pas une protection
  otherEdit: L('CR de {t} : seul son auteur le modifie.', 'Report by {t}: only its author changes it.',
    'Bericht von {t}: nur sein Verfasser ändert ihn.',
    'Informe de {t}: solo su autor lo modifica.'),
  gone: L('Ce compte rendu n’existe plus.', 'This report no longer exists.', 'Dieser Bericht existiert nicht mehr.',
    'Este informe ya no existe.'),
  // « Mesures » (§ 10.37 A étape 3) : le vol mesuré par le Fuel Phase Monitor, gardé dans le CR après accord
  measures: L('Mesures', 'Measurements', 'Messungen', 'Mediciones'),
  // la charge d'un vol commercial (SOG-0041, § 10.38) : ce que la catégorie de sa mission dit qu'il transporte, rien d'autre
  load: L('Charge', 'Load', 'Zuladung', 'Carga'),
  loadFreight: L('Fret embarqué (kg)', 'Freight carried (kg)', 'Beförderte Fracht (kg)', 'Carga embarcada (kg)'),
  loadPax: L('Passagers', 'Passengers', 'Passagiere', 'Pasajeros'),
  measIntro: L(
    'Le vol mesuré par le Fuel Phase Monitor : celui dont l’immatriculation et les heures UTC recouvrent ce compte rendu. Rien du journal n’est gardé, sauf l’agrégat et le trajet du vol que vous gardez.',
    'The flight measured by the Fuel Phase Monitor: the one whose registration and UTC times overlap this report. Nothing of the journal is kept, except the aggregate and the track of the flight you keep.',
    'Der vom Fuel Phase Monitor gemessene Flug: der, dessen Kennzeichen und UTC-Zeiten diesen Bericht überdecken. Nichts aus dem Protokoll wird behalten, außer dem Ergebnis und der Flugbahn des Flugs, den Sie behalten.',
    'El vuelo medido por el Fuel Phase Monitor: aquel cuya matrícula y horas UTC coinciden con este informe. Nada del registro se guarda, salvo el agregado y la trayectoria del vuelo que usted guarde.'
  ),
  // SOG-0994 (les mots de l'ergonome, 30/12) : dit AVANT le geste, sous la liste des vols, une fois ; et sur la ligne d'un vol dont le trajet
  // ne peut être gardé entier (keepTrack : plus de 49 morceaux, ou déjà coupé par les bornes du calcul) — jamais une promesse d'effacement
  measTrack: L('Le trajet est gardé avec le compte rendu : toute la compagnie peut le lire.',
    'The track is kept with the report: the whole airline can read it.',
    'Die Flugbahn wird mit dem Bericht gespeichert: die ganze Fluggesellschaft kann sie lesen.',
    'La trayectoria se guarda con el informe: toda la aerolínea puede leerla.'),
  measTrackNo: L('Le trajet de ce vol est trop long ou trop haché pour être gardé ; ses mesures le seront.',
    'The track of this flight is too long or too broken up to be kept; its measurements will be.',
    'Die Flugbahn dieses Flugs ist zu lang oder zu zerstückelt, um gespeichert zu werden; seine Messwerte schon.',
    'La trayectoria de este vuelo es demasiado larga o fragmentada para guardarse; sus mediciones sí se guardarán.'),
  measFiles: L('Choisir des journaux', 'Choose journals', 'Protokolle wählen', 'Elegir registros'),
  measOutput: L('Depuis le dossier Output', 'From the Output folder', 'Aus dem Output-Ordner', 'Desde la carpeta Output'),
  measNone: L('Aucun vol des journaux ne correspond (départ, arrivée, heures UTC à une heure près) : {n} vol(s) lu(s).',
    'No flight of the journals matches (departure, arrival, UTC times within an hour): {n} flight(s) read.',
    'Kein Flug der Protokolle passt (Abflug, Ankunft, UTC-Zeiten auf eine Stunde genau): {n} Flug/Flüge gelesen.',
    'Ningún vuelo de los registros coincide (salida, llegada, horas UTC con una hora de margen): {n} vuelo(s) leído(s).'),
  measKeep: L('Garder ce vol', 'Keep this flight', 'Diesen Flug behalten', 'Guardar este vuelo'),
  measDrop: L('Retirer', 'Remove', 'Entfernen', 'Quitar'),
  // {f} : la forme de fuel_text.js, unité comprise (« au moins 2 kg » quand une part manque ; SOG-0896)
  measKept: L('Mesuré\u202f: {f} · {t} (vol {id})', 'Measured: {f} · {t} (flight {id})', 'Gemessen: {f} · {t} (Flug {id})',
    'Medido: {f} · {t} (vuelo {id})'),
  measBad: L('{f} : {e}', '{f}: {e}', '{f}: {e}', '{f}: {e}'),
  onSite: L('Sur le site de la compagnie', 'On the airline website', 'Auf der Website der Fluggesellschaft',
    'En el sitio de la aerolínea'),
  siteHelp: L(
    '« Enregistrer et inscrire sur le site » ouvre le formulaire « Ajouter un vol » du site avec ce vol ; connectez-vous au besoin, puis lancez le favori « → Vol » : il remplit le formulaire sans le valider. Relisez, puis « Valider » sur le site.',
    '“Save and record on the website” opens the website’s “Add a flight” form with this flight; log in if needed, then run the “→ Vol” bookmark: it fills the form without submitting it. Check, then “Valider” on the website.',
    '„Speichern und auf der Website eintragen“ öffnet das Formular „Flug hinzufügen“ der Website mit diesem Flug; bei Bedarf anmelden, dann das Lesezeichen „→ Vol“ starten: es füllt das Formular aus, ohne es abzusenden. Prüfen, dann auf der Website „Valider“.',
    '«Guardar y registrar en el sitio» abre el formulario «Añadir un vuelo» del sitio con este vuelo; inicie sesión si hace falta y lance el marcador «→ Vol»: rellena el formulario sin enviarlo. Revise y pulse «Valider» en el sitio.'
  ),
  bookmark: L('Favori « → Vol » : glissez-le dans la barre des favoris.', 'Bookmark “→ Vol”: drag it to the bookmarks bar.',
    'Lesezeichen „→ Vol“: in die Lesezeichenleiste ziehen.', 'Marcador «→ Vol»: arrástrelo a la barra de marcadores.'),
  bookmarkClick: L('À lancer depuis la barre des favoris, sur le site.', 'Run it from the bookmarks bar, on the website.',
    'Auf der Website aus der Lesezeichenleiste starten.', 'Láncelo desde la barra de marcadores, en el sitio.'),
  copyFields: L('Copier les champs', 'Copy the fields', 'Felder kopieren', 'Copiar los campos'),
  copied: L('Champs copiés : {l}', 'Fields copied: {l}', 'Felder kopiert: {l}', 'Campos copiados: {l}'),
  copyManual: L('Copie impossible ici : la ligne est sélectionnée sous le bouton, copiez-la (Ctrl+C ou appui long).',
    'Copying is not possible here: the line is selected under the button, copy it (Ctrl+C or long press).',
    'Kopieren ist hier nicht möglich: Die Zeile ist unter der Schaltfläche markiert, kopieren Sie sie (Strg+C oder lange drücken).',
    'Aquí no se puede copiar: la línea está seleccionada bajo el botón, cópiela (Ctrl+C o pulsación larga).')
};
// champs communs du CR court (libellés de shared/mission_core/blocks.js)
const f = (path, label, type = 'text', extra = {}) => ({
  path,
  label,
  type,
  ...extra
});
const FIELDS = {
  date: f('metadata.date', L('Date', 'Date', 'Datum', 'Fecha'), 'date'),
  registration: f('aircraft.0.registration', L('Immatriculation', 'Registration', 'Kennzeichen', 'Matrícula'), 'text', {
    code: true
  }),
  type: f('aircraft.0.type', L('Type (OACI)', 'Type (ICAO)', 'Muster (ICAO)', 'Tipo (OACI)'), 'text', {
    code: true
  }),
  callsign: f('aircraft.0.callsign', L('Indicatif complet', 'Full callsign', 'Vollständiges Rufzeichen', 'Indicativo completo'), 'text', {
    code: true
  }),
  dep: f('navigation.dep', TX.dep, 'text', {
    code: true,
    ad: 'dep'
  }),
  arr: f('navigation.arr', TX.arr, 'text', {
    code: true,
    ad: 'arr'
  }),
  engineStart: f('timeline.engineStart', L('Mise en route', 'Engine start', 'Anlassen', 'Puesta en marcha'), 'time'),
  takeoff: f('timeline.takeoff', L('Décollage', 'Take-off', 'Start', 'Despegue'), 'time'),
  landing: f('timeline.landing', L('Atterrissage', 'Landing', 'Landung', 'Aterrizaje'), 'time'),
  shutdown: f('timeline.shutdown', L('Arrêt moteurs', 'Shutdown', 'Abstellen', 'Parada de motores'), 'time'),
  callsignPrefix: f('aircraft.0.callsignPrefix', L('Indicatif', 'Callsign', 'Rufzeichen', 'Indicativo'), 'text', {
    code: true
  }),
  callsignNumber: f('aircraft.0.callsignNumber', L('Numéro', 'Number', 'Nummer', 'Número')),
  callsignFpl: f('aircraft.0.callsignFpl', L('Indicatif plan de vol (7 car. max)', 'Flight plan callsign (7 chars max)',
    'Flugplan-Rufzeichen (max. 7 Zeichen)', 'Indicativo plan de vuelo (máx. 7 car.)'), 'text', {
    code: true
  }),
  baseDeparture: f('aircraft.0.baseDeparture', L('Base de départ', 'Departure base', 'Startbasis', 'Base de salida'), 'text', {
    code: true,
    ad: 'baseDeparture'
  }),
  baseReturn: f('aircraft.0.baseReturn', L('Base de retour', 'Return base', 'Rückkehrbasis', 'Base de regreso'), 'text', {
    code: true,
    ad: 'baseReturn'
  }),
  landingAd: f('aircraft.0.landingAd', L('Terrain d’atterrissage réel (OACI)', 'Actual landing aerodrome (ICAO)',
    'Tatsächlicher Landeflugplatz (ICAO)', 'Aeródromo de aterrizaje real (OACI)'), 'text', {
    code: true,
    ad: 'landingAd'
  }),
  altn: f('navigation.altn', L('Dégagement (ALTN)', 'Alternate (ALTN)', 'Ausweichflugplatz (ALTN)', 'Alternativo (ALTN)'), 'text', {
    code: true,
    ad: 'altn'
  }),
  series: f('series', L('Série', 'Series', 'Serie', 'Serie'), 'select'),
  missionNumber: f('metadata.missionNumber', L('Mission (identifiant)', 'Mission (identifier)', 'Einsatz (Kennung)',
    'Misión (identificador)'), 'text', {
    code: true
  }),
  objective: f('tasking.objective', L('Objectif', 'Objective', 'Ziel', 'Objetivo'), 'textarea'),
  instructions: f('tasking.instructions', L('Instructions particulières', 'Special instructions', 'Besondere Anweisungen',
    'Instrucciones especiales'), 'textarea'),
  priority: f('tasking.priority', L('Priorité', 'Priority', 'Priorität', 'Prioridad')),
  outcome: f('results.outcome', L('Résultat', 'Outcome', 'Ergebnis', 'Resultado'), 'select', {
    options: V.outcomes,
    blank: true
  }),
  observations: f('remarks.observations', L('Observations', 'Observations', 'Beobachtungen', 'Observaciones'), 'textarea'),
  fuelUnit: f('fuel.unit', L('Unité', 'Unit', 'Einheit', 'Unidad'), 'select', {
    options: V.fuelUnits
  }),
  fuelStart: f('fuel.start', L('FOB départ', 'FOB start', 'FOB Start', 'FOB inicial'), 'number'),
  fuelLanding: f('fuel.landing', L('À l’atterrissage', 'At landing', 'Bei der Landung', 'Al aterrizaje'), 'number')
};

// ---------------------------------------------------------------- état (un montage à la fois)
let S = null;

/** Échappe un texte pour le HTML. */
const esc = globalThis.FrameEsc;
/** Texte d'une ligne [fr, en, de, es] dans la langue de l'appli. */
const tt = (row, v) => S.ctx.t(row, v);
/** Le CR ouvert est-il celui d'un autre pilote ? Son auteur noté n'est pas mon trigramme (sans trigramme, ou sans auteur : non). */
const otherAuthor = () => ER.otherAuthor(S.by, S.ctx.identity.trigram); // la règle, une seule fois (erase.js)
/** Aujourd'hui, AAAA-MM-JJ (heure locale). */
const today = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};
/** Aujourd'hui en UTC, AAAA-MM-JJ : le jour d'un CR aux heures UTC (timeline.tz = 'Z'). */
const todayZ = () => new Date().toISOString().slice(0, 10);
/** Heures de la frise (timeline.*) : en UTC dans un CR marqué timeline.tz = 'Z'. */
const TIME_KEYS = ['briefing', 'engineStart', 'offBlock', 'takeoff', 'zoneEntry', 'missionStart', 'missionEnd', 'zoneExit',
  'landing', 'onBlock', 'shutdown'
];
/** « HH:MM » UTC d'un instant (ISO, nombre ou Date) ; vide s'il est illisible. */
const hhmmZ = iso => fmtZ(iso).slice(0, 5);
/** CR sans le marqueur timeline.tz (V2, anciens V3) : ses heures sont celles de l'appareil ; converties en UTC en
 *  mémoire (le jour du CR comme date), le marqueur posé. Le jour du CR ne bouge pas, même si la première heure tombe
 *  la veille en UTC : il fait partie de la clé du registre V2 (famille | n° | date), le pont créerait un doublon.
 *  S.tzOrigin garde ce qui a été saisi, pour « saisi 18:30 locale ». Rien n'est écrit : le CR n'est réécrit (en UTC,
 *  marqué) que s'il est enregistré. */
function toZ(m) {
  S.tzOrigin = {};
  const t = m.timeline || (m.timeline = {});
  if (t.tz === 'Z') return m;
  const day = /^\d{4}-\d{2}-\d{2}$/.test(m.metadata?.date || '') ? m.metadata.date : today();
  for (const k of TIME_KEYS) {
    const v = String(t[k] || '');
    if (!/^\d{2}:\d{2}$/.test(v)) continue;
    const d = new Date(`${day}T${v}:00`); // heure de l'appareil, ce jour-là (heure d'été comprise)
    if (!Number.isFinite(d.getTime())) continue;
    S.tzOrigin[`timeline.${k}`] = v;
    t[k] = hhmmZ(d);
  }
  t.tz = 'Z';
  return m;
}
/** Valeur vide (chaîne vide, null, indéfinie) ? */
const empty = v => v === undefined || v === null || v === '';

// ---------------------------------------------------------------- données
/** Chemin d'un CR : cr/reports/<année de sa date>/<n° de CR>.json. */
const reportPath = m => `cr/reports/${(m.metadata.date || today()).slice(0, 4)}/${m.metadata.missionId}.json`;
/** Numéros de CR déjà pris : ceux de cr/reports/ (noms de fichiers) et ceux du registre V2 cr/missions.yaml. */
async function knownIds() {
  const ids = ((await S.ctx.data.list('cr/reports/')) || []).map(p => p.split('/').pop().replace(/\.json$/, '')),
    yaml = await S.ctx.data.get('cr/missions.yaml');
  if (typeof yaml === 'string')
    for (const m of yaml.matchAll(/missionId:\s*['"]?(CR[A-Z]-[A-Z0-9]+-\d+)/g)) ids.push(m[1]);
  return ids;
}
/** Mes derniers CR (les dix plus récents de cr/reports/, par nom de chemin : année puis numéro). */
async function recentReports() {
  const paths = ((await S.ctx.data.list('cr/reports/')) || []).filter(p => p.endsWith('.json')).sort().reverse().slice(0, 30),
    out = [];
  for (const p of paths) {
    const r = await S.ctx.data.get(p);
    if (r && (!S.ctx.identity.trigram || !r.by || r.by === S.ctx.identity.trigram)) out.push({
      path: p,
      r
    });
  }
  return out.sort((a, b) => String(b.r.updated_at || '').localeCompare(String(a.r.updated_at || ''))).slice(0, 10);
}
/** CR neuf : mission vide de la famille (sa série par défaut, date du jour, catégorie de la famille, moi commandant de bord,
 *  identifiants réseau de l'identité) — le fresh() de la V2 sans le registre ni la météo. */
function freshMission(fam = 'HEMS') {
  S.tzOrigin = {};
  const F = FAMILIES[fam],
    m = M.emptyMission(fam);
  m.series = MT.defaultSeriesOf(fam, F.series); // SOG-0239 : la série par défaut de la famille (Commercial : Passagers), sinon la première
  m.metadata.date = todayZ();
  m.timeline.tz = 'Z'; // heures du CR en UTC (règle de l'appli Pilote)
  m.aircraft[0].category = F.defaultCategory || '';
  const tri = S.ctx.identity.trigram || '';
  if (tri) m.crew = [{
    role: 'PIC',
    name: tri,
    aircraft: 1,
    notes: ''
  }];
  m.network.ivaoId = S.ctx.identity.ivao || '';
  m.network.vatsimId = S.ctx.identity.vatsim || '';
  return m;
}
/** Brouillon écrit sur l'appareil (après un temps calme) : la mission, son chemin s'il est déjà enregistré, les sources. */
function saveDraft(edit = true) {
  clearTimeout(S.draftTimer);
  const s = S;
  if (edit) s.dirty = true; // des saisies que le CR enregistré n'a pas : un geste qui remplace le formulaire le demande d'abord (discardOk)
  s.draftTimer = setTimeout(() => Promise.resolve(s.ctx.data.put(DRAFT, {
    at: new Date().toISOString(),
    path: s.path,
    mission: s.m,
    sources: s.sources,
    missionSeen: !!s.missionSeen,
    // l'empreinte de la version du CR sur laquelle la saisie a commencé (frame/lib/held_doc.js : lue ici, à l'écriture du brouillon,
    // jamais à chaque frappe) ; redonnée en `since` à la reprise : changé depuis, l'outil le dit et « Enregistrer » pose la question
    ...(s.held && s.path ? {
      print: s.held.print
    } : {})
  }, {
    policy: 'cache'
  })).catch(e => {
    // SOG-0606 : un brouillon refusé (stockage plein) se dit, une fois par ouverture ; jamais une promesse rejetée sans suite
    if (S !== s || s.draftWarned) return;
    s.draftWarned = true;
    s.ctx.notify(s.ctx.writeFailText?.(e, tt(TX.draftFailed), DRAFT) || tt(TX.draftFailed), 'err');
  }), 600);
}
/** Vrai si le formulaire peut être remplacé : rien de non enregistré, ou le pilote abandonne sa saisie (question du cadre, danger : départ sur
 *  « Continuer la saisie », bouton plein). */
async function discardOk() {
  if (!S?.dirty) return true;
  const s = S,
    yes = await s.ctx.ask(tt(TX.discardAsk), {
      ok: tt(TX.discardOk),
      cancel: tt(TX.discardStay),
      danger: true // la question perd la saisie : le bouton plein est « Continuer la saisie », le départ y est, un toucher hors de la boîte vaut « non »
    });
  return S === s && yes;
}
/** Les champs de premier niveau du CR que le formulaire retire par `delete` : le vol mesuré (« Retirer ») et la charge (catégorie du vol sans
 *  charge). Absents du formulaire, ils sont absents du fichier enregistré. */
const FORM_DROPS = ['measured', 'load'];
/** Enregistre le CR : numéro attribué au premier enregistrement (V2 : crId, toutes familles), statistiques, auteur,
 *  enregistrement JSON daté ; le brouillon est effacé, l'écran passe en modification. */
async function save() {
  if (otherAuthor()) return; // les boutons sont éteints ; un clic forcé n'écrit rien non plus
  const m = S.m,
    tri = S.ctx.identity.trigram || '';
  if (!S.path) {
    m.metadata.missionId = V.crId({
      family: m.family,
      missionNumber: m.metadata.missionNumber,
      crIds: await knownIds(),
      letter: ADDED[m.family]?.letter || '' // SOG-0202 : la lettre d'une famille ajoutée (Réglages), filtrée par MT.cleanThemes
    });
  }
  m.statistics = M.computeStatistics(m);
  if (tri) m.metadata.reportedBy = tri;
  const path = S.path || reportPath(m),
    prev = S.path ? (await S.ctx.data.get(path)) || {} : {},
    // § 10.38 étape 1 : le CR porte le code de la compagnie courante (ctx.airline.code) ; un CR déjà enregistré garde la sienne
    code = v => typeof v === 'string' && /^[a-z0-9]{2,8}$/.test(v) ? v : '',
    airline = code(prev.airline) || code(S.flightCo?.code) || code(S.ctx.airline?.code), // SOG-0041 : la compagnie du vol repris
    // SOG-0181 : le nom et le genre de la compagnie au premier enregistrement, gardés ensuite (le CR ne change pas de compagnie)
    snap = prev.airline ? {
      airlineName: typeof prev.airlineName === 'string' ? prev.airlineName.slice(0, 60) : '',
      airlineKind: MC.KINDS.includes(prev.airlineKind) ? prev.airlineKind : ''
    } : S.flightCo ? {
      airlineName: S.flightCo.name,
      airlineKind: S.flightCo.kind
    } : await airlineNow().then(a => ({
      airlineName: a?.name || '',
      airlineKind: a?.kind || ''
    }));
  const record = {
    ...prev,
    ...structuredClone(m),
    ...(airline ? {
      airline,
      ...snap
    } : {}),
    schema: SCHEMA,
    updated_at: new Date().toISOString(),
    by: tri || prev.by || ''
  };
  // ce que le pilote a retiré du formulaire quitte le fichier (SOG-0995) : sans cela, la version d'avant (prev, gardée pour les champs que
  // l'écran ne connaît pas) le rendait ; les champs de premier niveau que le formulaire efface par `delete`, et eux seuls
  for (const k of FORM_DROPS)
    if (!Object.hasOwn(m, k)) delete record[k];
  try {
    // un CR rouvert s'écrit sur la version que le formulaire tient : changé ailleurs depuis, l'outil pose la question (« Annuler » : rien
    // n'est écrit, le formulaire reste tel quel) ; changé encore pendant la question, le même geste la repose
    const held = S.held && S.path === path ? S.held : null;
    if (held) {
      const r = await held.save(record);
      if (!S) return;
      if (r.stale && !r.cancelled) return save();
      if (!r.ok) return;
    } else await S.ctx.data.put(path, record);
  } catch (e) {
    // SOG-0606 : écriture refusée (stockage plein…) : une note, la cause dite par le cadre ; le formulaire reste tel quel, le même geste refera l'essai
    if (!S) return;
    return S.ctx.notify(S.ctx.writeFailText?.(e, tt(TX.saveFailed), path) || tt(TX.saveFailed), 'err');
  }
  if (!S) return;
  if (!S.held || S.path !== path) { // un CR neuf, désormais enregistré : tenu ouvert à son tour
    S.held?.stop();
    S.held = await holdReport(path);
    if (!S) return;
  }
  S.path = path;
  S.by = tri || prev.by || ''; // l'auteur écrit avec lui (report.8 : la carte « Ce compte rendu » le lit)
  S.dirty = false;
  S.saved = savedOf({
    ...prev,
    airline,
    ...snap
  });
  airlineLine();
  clearTimeout(S.draftTimer); // un brouillon en attente (frappe de moins de 600 ms) ne revient pas après l'enregistrement
  await S.ctx.data.remove(DRAFT).catch(() => {});
  if (S.usedStarted) try { // vol démarré rapporté : la carte « Vol en cours » ne le repropose plus
    const kept = (await S.ctx.data.get(STARTED).catch(() => null))?.done || [];
    await S.ctx.data.put(STARTED, {
      done: [...new Set([...kept, S.usedStarted])].slice(-20)
    }, {
      policy: 'cache'
    });
    // le compte rendu est la fin normale d'un vol démarré : le vol courant (relu juste avant, started à null et la
    // progression prévue effacée, rien d'autre touché — progress.actual appartient au cadre) repasse en préparation —
    // carburant, Mes vols, carte et cadre le voient
    // l'écriture est CONDITIONNELLE (le relais, 30 déc. 2026, D184) : rewrite relit et recalcule si un autre écran (Carburant, la Carte) a écrit entre la
    // lecture et l'écriture — rien de ce qu'il a écrit n'est effacé ; relue trois fois sans aboutir, elle se dit comme une écriture refusée (le catch)
    const cfPath = `pilot/${S.ctx.identity.trigram || 'ANON'}/current_flight.json`,
      startedAt = S.usedStarted,
      w = await CF.rewrite(S.ctx.data, cfPath, cf => cf?.started?.at === startedAt ? CF.merge(cf, {
        started: null,
        progress: null
      }, {
        fields: ['started'],
        progressKeys: CF.FUEL_PROGRESS,
        by: 'report'
      }) : null);
    if (!w.ok) throw Object.assign(new Error('the current flight changed under the write, three times'), {
      stale: true
    });
    if (S) S.usedStarted = '';
  } catch (e) { // le CR est écrit : une écriture refusée après lui se dit à part (SOG-0606), le geste ne repart pas à zéro
    if (!S) return;
    S.ctx.notify(S.ctx.writeFailText?.(e, tt(TX.afterSaveFailed), STARTED) || tt(TX.afterSaveFailed), 'err');
  }
  S.flightCo = null; // SOG-0041 : enregistré, le CR porte sa compagnie (savedOf) ; un compte rendu suivant repart de la courante
  await Promise.resolve(S.ctx.data.put(PREFS, {
    family: m.family
  }, {
    policy: 'cache'
  })).catch(() => {}); // la famille proposée au prochain CR : sans elle rien n'est perdu
  if (!S) return;
  S.tzOrigin = {}; // ancien CR : réécrit en UTC et marqué, les heures saisies n'ont plus à être rappelées
  S.ctx.notify(tt(TX.saved, {
    id: m.metadata.missionId
  }), 'ok');
  render();
  gateCheck();
}

// ---------------------------------------------------------------- champs
/** Libellé d'une option ou d'un champ. */
const lab = x => Array.isArray(x) ? tt(x) : String(x ?? '');
/** Contrôle HTML d'un champ (définition V2 : path, label, type, options, blank) à la valeur v ; source affichée. */
function control(fd, v, prefix = '') {
  const path = prefix + fd.path,
    common = `data-path="${esc(path)}" aria-label="${esc(lab(fd.label))}"`,
    opts = fd.path === 'series' ? (FAMILIES[S.m.family]?.series || []) : fd.options || [];
  let input;
  if (fd.type === 'select') input = `<select ${common}>${fd.blank ? '<option value=""></option>' : ''}${opts.map(o => `<option value="${esc(o.value)}"${String(v ?? '') === String(o.value) ? ' selected' : ''}>${esc(lab(o.label))}</option>`).join('')}</select>`;
  else if (fd.type === 'textarea') input = `<textarea rows="3" ${common}>${esc(v ?? '')}</textarea>`;
  else input = `<input ${common} type="${fd.type === 'time' ? 'time' : fd.type === 'date' ? 'date' : 'text'}"${fd.type === 'number' ? ' inputmode="decimal"' : ''}${fd.code ? ' class="rp-code" autocapitalize="characters"' : ''}${fd.ad ? AD_ATTRS(fd.ad) : ''} value="${esc(v ?? '')}">`;
  const z = fd.type === 'time' && path.startsWith('timeline.') ? ' (Z)' : '';
  // libellé sur une ligne (ellipse, titre complet) ; d'où vient la valeur se lit dans la ligne de la carte (srcLine)
  // un champ de terrain : son nom dessous (ad_field.js, data-adline), hauteur réservée même vide
  const name = fd.ad ? `<small class="rp-adname" data-adline="${fd.ad}"></small>` : '';
  return `<label class="f-field${fd.full || fd.type === 'textarea' ? ' f-full' : ''}"><span title="${esc(lab(fd.label) + z)}">${esc(lab(fd.label))}${z}</span>${input}${name}</label>`;
}

/** Les attributs du champ de terrain commun (frame/lib/ad_field.js) sur un champ de terrain : sa clé, la liste qui propose (la seule du
 *  pas Vol, data-adsug), rien de rempli par le navigateur. */
const AD_ATTRS = k => ` data-k="${k}" autocomplete="off" spellcheck="false" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="rp-adsug"`;

/** Les clés des champs de terrain du compte rendu (les définitions qui portent `ad`), dans l'ordre de FIELDS. */
const AD_KEYS = () => Object.values(FIELDS).filter(fd => fd.ad).map(fd => fd.ad);

/** La seule liste du pas Vol sous la colonne du champ de terrain qui prend le focus : suggest_list.js ne pose que sa hauteur, et sur
 *  un écran large les champs sont sur trois colonnes (la liste au bord gauche du pas tombait loin du « Terrain d'atterrissage réel »).
 *  Elle commence au bord du champ, recule si elle dépasserait le pas. */
function adListUnder(input) {
  const box = S.body.querySelector('[data-adsug]'),
    label = input?.dataset?.k && AD_KEYS().includes(input.dataset.k) ? input.closest('label') : null,
    step = box?.parentElement; // le pas Vol, positionné (la liste encore cachée n'a pas d'offsetParent)
  if (!box || !label || !step) return;
  const sr = step.getBoundingClientRect(),
    left = label.getBoundingClientRect().left - sr.left,
    width = Math.min(26 * parseFloat(getComputedStyle(box).fontSize || '16'), sr.width); // la largeur du CSS (26em), la liste encore cachée
  box.style.left = `${Math.max(0, Math.min(left, sr.width - width))}px`;
}
/** Une ligne muette sous le titre d'une carte : d'où viennent les champs préremplis (« Prérempli depuis : vol en cours · dernier
 *  CR ») et, pour un ancien CR, les heures saisies en heure de l'appareil. fields : [{ path, label }], chemins complets. Vide
 *  quand rien n'est prérempli : aucun élément n'entre dans la grille des champs. */
function srcLine(fields) {
  const from = [...new Set(fields.map(x => S.sources[x.path]).filter(Boolean))],
    was = fields.filter(x => S.tzOrigin?.[x.path]).map(x => `${lab(x.label)} ${tt(TX.enteredLocal, { t: S.tzOrigin[x.path] })}`),
    parts = [from.length ? tt(TX.prefilledFrom, {
      s: from.join(' · ')
    }) : '', ...was].filter(Boolean);
  return parts.length ? `<p class="rp-src">${esc(parts.join(' · '))}</p>` : '';
}
/** Champs (chemin, libellé) d'une liste de définitions affichées. */
const shownFields = list => list.filter(shown).map(fd => ({
  path: fd.path,
  label: fd.label
}));
/** Grille de champs de la mission, sous la ligne de provenance de ses champs (line : les champs à résumer, par défaut ceux de
 *  la grille ; false pour une carte dont la ligne est déjà posée ailleurs). */
const grid = (list, line = list) => `${line ? srcLine(shownFields(line)) : ''}<div class="f-grid">${list.filter(shown).map(fd => control(fd, M.get(S.m, fd.path))).join('')}</div>`;
/** Bloc ou champ affiché pour la mission (condition when de la V2, contexte M.context : famille, série, capacités,
 *  catégories d'appareil, drapeaux). */
const shown = x => !x.when || !!x.when(M.context(S.m, FAMILIES[S.m.family] || {}));
/** Collection (destinations, équipage) : une ligne de champs par élément, ajout et retrait. */
function collection(col, title) {
  const items = M.get(S.m, col.path) || [];
  return `<div class="rp-col" data-col="${esc(col.path)}">${title ? `<h3>${esc(title)}</h3>` : ''}
    ${srcLine(items.flatMap((_, i) => col.fields.map(fd => ({ path: `${col.path}.${i}.${fd.path}`, label: fd.label }))))}
    ${items.map((it, i) => `<div class="rp-item"><div class="f-grid">${col.fields.map(fd => control(fd, it?.[fd.path], `${col.path}.${i}.`)).join('')}</div><button type="button" data-do="del" data-i="${i}">${esc(tt(TX.remove))}</button></div>`).join('')}
    <button type="button" data-do="add">${esc(col.add ? tt(col.add) : tt(TX.addCrew))}</button></div>`;
}
// SOG-0516 : les posés de précision du vol (results.precisionLandings) : le palier (les mots de precision.js) et la distance au point visé,
// en milles marins ; une distance corrigée rejuge le palier (P.tierOf, onInput)
const PREC = 'results.precisionLandings';
const precCol = () => ({
  path: PREC,
  add: TX.addPrecision,
  empty: () => ({
    tier: '',
    distNm: null
  }),
  fields: [f('tier', L('Palier', 'Tier', 'Stufe', 'Nivel'), 'select', {
    blank: true,
    options: P.TIERS.map(t => ({
      value: t,
      label: P.TIER_TEXT[t]
    }))
  }), f('distNm', L('Distance au point (NM)', 'Distance to the point (NM)', 'Abstand zum Punkt (NM)', 'Distancia al punto (NM)'),
    'number')]
});
/** SOG-0516 : la liste des posés d'un CR relu (un brouillon, un CR enregistré : des fichiers que tout pilote écrit), bornée — vingt lignes au
 *  plus, un palier de P.TIERS ou '', une distance finie de 0 au dernier palier ou null ; le reste est oublié. */
function precClean(m) {
  const list = M.get(m, PREC),
    last = P.PRECISION[P.PRECISION.length - 1].nm;
  M.set(m, PREC, (Array.isArray(list) ? list : []).slice(0, 20).filter(x => x && typeof x === 'object' && !Array.isArray(x)).map(x => ({
    tier: P.TIERS.includes(x.tier) ? x.tier : '',
    distNm: typeof x.distNm === 'number' && Number.isFinite(x.distNm) && x.distNm >= 0 && x.distNm <= last ? x.distNm : null
  })));
  return m;
}
/** SOG-0516 : les posés de précision du vol en cours, recalculés : la mission du vol (son identifiant, cf.mission) lue au registre puis
 *  dans son fichier, le carnet de ce pilote pour elle (pilot/<TRI>/missions/<ID>.json), et P.precisionLandings, qui RECALCULE chaque palier
 *  du relevé sur la règle de la mission (le palier écrit dans le carnet n'est jamais lu). Seuls les posés de CE vol : à partir de son
 *  départ, deux minutes d'horloge au plus dans le futur. [{ tier, distNm }] ; [] sans mission, sans départ, sans carnet ou sur un fichier
 *  illisible (jamais d'exception). Un carnet forgé rejoue un palier, il ne le prouve pas : le pilote relit, rien n'est envoyé sans lui. */
async function precisionOf(cf) {
  try {
    const id = typeof cf?.mission === 'string' ? cf.mission.trim().toUpperCase() : '',
      tri = String(S.ctx.identity?.trigram || '').trim().toUpperCase(),
      from = Date.parse(cf?.started?.at || '');
    if (!/^[A-Z]-\d{3}[A-Z]?$/.test(id) || !/^[A-Z]{3}$/.test(tri) || !Number.isFinite(from)) return [];
    const reg = await yamlDoc('missions/mission_registry.yaml', MS.REGISTRY_NODES_MAX),
      row = reg && MS.readRegistry(reg).find(r => r.id === id && r.folder && r.file),
      doc = row && await yamlDoc(`missions/${row.folder}/${row.file}`, MS.NODES_MAX),
      mission = doc && MS.readMission(doc),
      book = mission && await S.ctx.data.get(`pilot/${tri}/missions/${id}.json`);
    if (!mission || !book) return [];
    const until = Date.now() + 2 * 60e3;
    return P.precisionLandings(mission.drawers, book).filter(x => x.at >= from && x.at <= until).slice(0, 20).map(x => ({
      tier: x.tier,
      distNm: Math.round(x.distNm * 1000) / 1000
    }));
  } catch {
    return [];
  }
}
/** SOG-0516 : un document YAML de data/ (js-yaml du cadre, chargé une fois), ou null : absent, illisible, ou à ancres et trop grand
 *  (MS.shapeOf, la règle de Missions : n'importe quel pilote écrit le dépôt). Lu au schéma CORE (Sécurisation) : une date non quotée
 *  reste un texte, aucune étiquette !!set, !!binary ni clé de fusion « << » n'est construite (une étiquette inconnue lève : rien). */
async function yamlDoc(path, max) {
  const t = await S.ctx.data.get(path);
  if (t && typeof t === 'object') return MS.shapeOf(t, max) ? null : t;
  if (typeof t !== 'string' || !t.trim()) return null;
  if (!globalThis.jsyaml) await import(new URL('../../frame/lib/js-yaml.min.js', import.meta.url).href);
  const doc = globalThis.jsyaml.load(t, {
    schema: globalThis.jsyaml.CORE_SCHEMA
  });
  return doc && typeof doc === 'object' && !MS.shapeOf(doc, max) ? doc : null;
}
// équipage (bloc crew de la V2 : rôle, nom ; rôles de la famille)
const crewCol = () => ({
  path: 'crew',
  add: TX.addCrew,
  empty: () => ({
    role: '',
    name: '',
    aircraft: 1,
    notes: ''
  }),
  fields: [f('role', L('Rôle', 'Role', 'Rolle', 'Función'), 'select', {
    blank: true,
    options: V.crewRoles.filter(r => !FAMILIES[S.m.family]?.crewRoles || FAMILIES[S.m.family].crewRoles.includes(r.value))
  }), f('name', L('Nom / indicatif', 'Name / callsign', 'Name / Rufzeichen', 'Nombre / indicativo'), 'text', {
    code: true
  })]
});

// ---------------------------------------------------------------- écran
// placement seulement (primitives et jetons du cadre : frame/design/INTEGRATION.md) : codes en capitales, un pas à
// la fois sur téléphone et les trois côte à côte sur écran (barre des pas et « Suivant » alors masqués), ligne d'une
// collection, boutons de la barre, carte de préremplissage
const STYLE = `
[data-module="report"] [data-erase]{-webkit-tap-highlight-color:transparent} /* le surlignage du toucher restait peint au-dessus de la question qu'il ouvre (comme SOG-0950) */
[data-module="report"] :is([data-measgap],[data-meastrackno]){display:block;font-size:var(--sog-size-s)} /* « mesures de carburant incomplètes … » sous le total (SOG-0896) ; le trajet refusé, sous sa ligne (SOG-0994) */
[data-module="report"] .rp-code{text-transform:uppercase}
[data-module="report"] .rp-adstep{position:relative} /* la liste des terrains proposés s'y pose (ad_field.js), sous son champ, dans l'une ou l'autre carte */
[data-module="report"] .rp-adname{display:block;height:1.4em;line-height:1.4;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:var(--sog-size-s);color:var(--sog-muted)} /* hauteur réservée, même vide : rien ne bouge */
[data-module="report"] .rp-adname[data-state="unknown"]{font-style:italic}
[data-module="report"] .rp-adsug{position:absolute;left:0;width:min(26em,100%);z-index:30;display:grid;grid-template-columns:minmax(0,1fr);gap:0;margin:0;background:var(--sog-surface);border:1px solid var(--sog-border);box-shadow:var(--sog-shadow)} /* par-dessus la page */
[data-module="report"] .rp-adsug[hidden]{display:none}
[data-module="report"] .rp-adsug .fu-sugitem{display:block;width:100%;min-height:var(--sog-touch,44px);text-align:left;border-width:0 0 1px;border-radius:0;background:transparent}
[data-module="report"] .rp-adsug .fu-sugitem:last-child{border-bottom-width:0}
[data-module="report"] .rp-adsug .fu-sugitem[aria-selected="true"]{background:var(--sog-surface-2);box-shadow:inset 3px 0 0 var(--sog-accent)}
[data-module="report"] .rp-adsug .fu-sugitem span{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
[data-module="report"] .rp-airline{margin:-.2em 0 .6em;font-size:var(--sog-size-s)} /* la compagnie du compte rendu, sous le titre (SOG-0181) ; le jeton du cadre (G4) */
[data-module="report"] .rp-copick select{margin-left:.4em;max-width:100%} /* le choix de la compagnie sur place (SOG-0181) */
[data-module="report"] .rp-airline [data-crairline-change]{min-height:var(--sog-touch);padding:0 4px;border:0;border-radius:0;background:none;box-shadow:none;text-shadow:none;color:var(--sog-link);text-decoration:underline;font:inherit;cursor:pointer} /* « Changer » : un lien, pas un bouton plein, à côté d'une phrase */
[data-module="report"] .rp-airline a{display:inline-flex;align-items:center;min-height:var(--sog-touch)}
[data-module="report"] .rp-step[hidden]{display:none}
[data-module="report"] .rp-headbtns{display:flex;flex-wrap:nowrap;gap:8px} /* « Nouveau CR » et « PDF / Imprimer » : deux gestes de même rang ne se séparent pas (SOG-0827) */
@media (max-width: 760px){ /* au téléphone, le libellé sur sa ligne, les deux gestes dessous ; sur grand écran, une rangée comme avant */
  [data-module="report"] .rp-head>.f-muted{flex-basis:100%}
}
[data-module="report"] .f-steps>[data-todo]::after{content:" · " attr(data-todo);font-weight:400}
[data-module="report"] .rp-item{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;align-items:end;margin-bottom:8px}
[data-module="report"] .rp-hard{display:flex;gap:8px;align-items:center;min-height:var(--sog-touch);margin-top:4px}
[data-module="report"] .rp-src{margin:0 0 6px;color:var(--sog-muted);font-size:var(--sog-size-xs);overflow-wrap:anywhere} /* provenance du préremplissage, une ligne muette */
[data-module="report"] .rp-dock{position:sticky;bottom:var(--f-tab-space,0px);z-index:2;background:var(--sog-bg);padding-bottom:var(--sog-gap-s)} /* la barre et sa note restent ensemble en bas */
[data-module="report"] .rp-dock>.f-bar{position:static;margin:0}
[data-module="report"] .rp-unset{margin:var(--sog-gap-s) 0 0}
[data-module="report"] .f-grid{grid-template-columns:repeat(auto-fit,minmax(min(var(--f-min,130px),100%),1fr))}
[data-module="report"] .f-grid>.f-field{min-width:0;align-content:start} /* une cellule ne dépasse jamais sa colonne, ne s'étire pas avec sa voisine */
[data-module="report"] .f-field>span{align-self:end;min-width:0;overflow:hidden;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow-wrap:anywhere} /* libellé sur deux lignes au plus, jamais coupé d'un « … » à 390 (l'ergonome, 21 déc. 2026 : « Terrain d'atterrissage r… ») ; en bas de sa rangée, contre son champ, quand son voisin en prend deux (« Un libellé se lit avec son champ : qu'il s'aligne en bas, contre lui », K2245) */
[data-module="report"] .f-grid>.f-field{grid-row:span 3;grid-template-rows:subgrid;row-gap:4px} /* libellé, champ, nom du terrain : trois rangées partagées par la ligne de la grille, les champs voisins restent alignés quand un libellé passe à deux lignes */
[data-module="report"] .rp-prefill>div{min-width:0}
[data-module="report"] .rp-prefill{display:flex;gap:10px;align-items:center;justify-content:space-between}
[data-module="report"] .rp-bar{display:grid;grid-template-columns:minmax(0,1fr);gap:6px;padding:4px 10px} /* deux lignes de 44 px : 105 px, 112 au plus avec le filet épais de metro */
[data-module="report"] .rp-bar button{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:inherit}
[data-module="report"] .rp-bar .rp-site{background:transparent;border-color:var(--sog-accent);color:var(--sog-link)}
@container (min-width: 700px){
  [data-module="report"] .rp-bar{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@container (min-width: 900px){ /* largeur du module (volet de la vue double compris), pas de la fenêtre */
  [data-module="report"] .f-steps,[data-module="report"] .rp-next{display:none}
  [data-module="report"] .rp-step[hidden]{display:block}
}
/* la feuille imprimée (SOG-0827) : posée par « PDF / Imprimer », vue à l'impression seulement */
[data-module="report"] .rp-sheet{display:none}
@media print{
  @page{size:A4 portrait;margin:14mm}
  /* la feuille posée, elle seule s'imprime : disparaît tout ce qui ne la contient pas et n'est pas en elle */
  body:has(.rp-sheet) *:not(:has(.rp-sheet)):not(.rp-sheet):not(.rp-sheet *){display:none!important}
  /* ses ancêtres (page, vue, volet, module) : blancs, sans marge, sans hauteur bornée ni défilement ; la feuille court sur les pages */
  html:has(.rp-sheet),html body:has(.rp-sheet),html body:has(.rp-sheet) :has(.rp-sheet){display:block!important;position:static!important;
    width:auto!important;height:auto!important;min-height:0!important;max-height:none!important;overflow:visible!important;margin:0!important;
    padding:0!important;border:0!important;box-shadow:none!important;transform:none!important;filter:none!important;
    background:#fff!important;container-type:normal!important}
  html:has(.rp-sheet)::before,html:has(.rp-sheet)::after,html body:has(.rp-sheet)::before,html body:has(.rp-sheet)::after,
  html body:has(.rp-sheet) :has(.rp-sheet)::before,html body:has(.rp-sheet) :has(.rp-sheet)::after{display:none!important}
  html body [data-module="report"] .rp-sheet{display:block!important;line-height:1.35} /* tailles : celles du cadre (titres compris) */
  /* noir sur blanc quel que soit le design, de jour comme de nuit */
  html body [data-module="report"] .rp-sheet,html body [data-module="report"] .rp-sheet *{color:#000!important;background:#fff!important;
    border-color:#000!important;text-shadow:none!important;box-shadow:none!important;filter:none!important;opacity:1!important}
  html body [data-module="report"] .rp-sheet *::before,html body [data-module="report"] .rp-sheet *::after{content:none!important}
  [data-module="report"] .rp-sheet h1{margin:0 0 2pt}
  [data-module="report"] .rp-sheet header p{margin:0 0 8pt}
  /* un pas tient sur une page : il n'est pas coupé (plus long qu'une page, il court entre deux lignes) */
  [data-module="report"] .rp-sheet section{break-inside:avoid;border-top:1pt solid #000;padding-top:4pt;margin:0 0 8pt}
  [data-module="report"] .rp-sheet h2{margin:0 0 4pt;break-after:avoid}
  [data-module="report"] .rp-sheet h3{margin:6pt 0 2pt;break-after:avoid}
  [data-module="report"] .rp-sheet dl{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:2pt 12pt;margin:0}
  [data-module="report"] .rp-sheet dl>div{display:grid;grid-template-columns:32mm minmax(0,1fr);gap:6pt;break-inside:avoid} /* une seule largeur de libellés : les valeurs alignées */
  [data-module="report"] .rp-sheet dl>.rp-full{grid-column:1/-1}
  [data-module="report"] .rp-sheet dt{font-weight:600;overflow-wrap:break-word} /* un libellé long passe à la ligne dans sa colonne */
  [data-module="report"] .rp-sheet dd{margin:0;white-space:pre-wrap;overflow-wrap:anywhere}
  [data-module="report"] .rp-sheet table{width:100%;border-collapse:collapse}
  [data-module="report"] .rp-sheet th,[data-module="report"] .rp-sheet td{border:.5pt solid #000;padding:2pt 4pt;text-align:left}
  [data-module="report"] .rp-sheet tr{break-inside:avoid}
}`;

/** Dessine tout l'écran sans bouger le défilement (sauf au changement de pas, qui remonte exprès en haut). */
function render() {
  return keepScroll(S.body, renderBody);
}
// ---------------------------------------------------------------- la charge d'un vol commercial (SOG-0041, § 10.38)
// ---------------------------------------------------------------- la compagnie du compte rendu (SOG-0181)
/** La compagnie courante de l'appareil, telle que Réglages la tient : { code, name, kind } (FrameData.airline ; le genre de son
 *  settings.json, MC.kindOf) ; null sans elle. C'est celle de l'appareil du vol : sa flotte est celle de la compagnie courante. */
async function airlineNow() {
  try {
    const a = await window.FrameData?.airline?.();
    return a?.code ? {
      code: String(a.code).slice(0, 8),
      name: typeof a.name === 'string' ? a.name.slice(0, 60) : '',
      kind: MC.kindOf(a)
    } : null;
  } catch {
    return null;
  }
}
/** La compagnie qu'un CR enregistré porte (un fichier de data/ : entrée non fiable, chaque champ vérifié) ; null s'il n'en porte pas. */
function savedOf(r) {
  const code = typeof r?.airline === 'string' && /^[a-z0-9]{2,8}$/.test(r.airline) ? r.airline : '';
  return code ? {
    code,
    name: typeof r.airlineName === 'string' ? r.airlineName.slice(0, 60) : '',
    kind: MC.KINDS.includes(r.airlineKind) ? r.airlineKind : ''
  } : null;
}
/** La ligne sous le titre : « Compte rendu pour SO Group · Escadrille SO ». Enregistré : la compagnie du CR, sans geste (un CR d'avant
 *  SOG-0181 sans nom : le nom que la compagnie porte aujourd'hui). Pas encore : la compagnie courante, un appui mène à Réglages ›
 *  Compagnie. */
async function airlineLine() {
  const s = S,
    el = s?.body?.parentElement?.querySelector(':scope > [data-crairline]');
  if (!el) return;
  let a = s.saved || s.flightCo,
    live = false;
  if (a && !a.name) {
    const known = (await window.FrameData?.airlines?.().catch(() => null) || []).find(x => x?.code === a.code);
    a = {
      ...a,
      name: typeof known?.name === 'string' ? known.name.slice(0, 60) : a.code
    };
  }
  if (!a) {
    a = await airlineNow();
    live = true;
  }
  if (S !== s) return;
  // sans compagnie nommée (le poste sans index : le code interne « default », sans nom) : pas de ligne, comme la feuille dit « Compte
  // rendu » seul ; jamais le code montré (l'ergonome, 21 déc. 2026 : « Compte rendu pour default » au premier démarrage)
  if (a?.code === 'default' && (!a.name || a.name === 'default')) a = null;
  // la compagnie du travail montré, pour l'en-tête du cadre (« DFA ≠ AIV » quand elle diffère de la courante ; INTEGRATION § 15.5) : celle
  // du compte rendu enregistré ; aucune pour un brouillon (il prend la courante)
  s.ctx.workAirline?.(live ? '' : a?.code || '');
  const words = a ? MC.airlineText(a, s.ctx.lang()) : '';
  // le choix sur place (brouillon seulement) : les compagnies de l'index, puis « Personnel » ; jamais un code tapé
  let pick = '';
  if (live && words && s.coPick) {
    const list = (await window.FrameData?.airlines?.().catch(() => null) || []).filter(x => /^[a-z0-9]{2,8}$/.test(String(x?.code ||
          '')) && x.code !==
        'perso' && x.code !== 'default').slice(0, 40),
      opts = [...list.map(x => [x.code, String(x.name || x.code).slice(0, 60)]), ['perso', MC.KIND_NAMES.perso[Math.max(0, ['fr', 'en',
        'de', 'es'
      ].indexOf(s.ctx.lang()))]]];
    if (S !== s) return;
    pick = ` <label class="rp-copick"><span class="f-sr">${esc(tt(TX.airlinePick))}</span><select data-crairline-pick aria-label="${esc(tt(TX.airlinePick))}">${opts.map(([c, n]) => `<option value="${esc(c)}"${c === a?.code ? ' selected' : ''}>${esc(n)}</option>`).join('')}</select></label>`;
  }
  s.coWords = words; // la compagnie du compte rendu montré, pour la feuille imprimée (SOG-0827)
  el.hidden = !words;
  el.dataset.saved = live ? '0' : '1';
  el.innerHTML = !words ? '' : live ? `<span data-crairline-text>${esc(tt(TX.airlineFor, { a: words }))}</span> <button type="button" class="f-linkbtn" data-crairline-change aria-expanded="${s.coPick ? 'true' : 'false'}">${esc(tt(TX.airlineChange))}</button>${pick}` :
    `<span class="f-muted">${esc(tt(TX.airlineFor, { a: words }))}</span>`;
  el.onclick = e => {
    if (!e.target.closest('[data-crairline-change]') || S !== s) return;
    s.coPick = !s.coPick;
    airlineLine();
  };
  el.onchange = async e => {
    const code = e.target?.closest?.('[data-crairline-pick]')?.value || '';
    if (S !== s || !/^[a-z0-9]{2,8}$/.test(code) || typeof window.FrameData?.setAirline !== 'function') return;
    s.coPick = false;
    await window.FrameData.setAirline(
      code); // frame-airline : les catégories relues, le compte rendu redessiné (S.onAirline), le brouillon gardé
    if (S === s) airlineLine();
  };
}
/** Les catégories de la compagnie que dit l'en-tête : son categories.json (entrée non fiable filtrée par forAirline), à défaut la base
 *  commune ; relues quand la compagnie change. La compagnie : celle du compte rendu enregistré ouvert, sinon celle du vol repris, sinon
 *  la courante (SOG-0041 ; remarque de l'audit 173 : un compte rendu rouvert après « Vol en cours » gardait les familles de ce vol). */
async function loadCategories() {
  let a = null,
    doc = null;
  try {
    const now = () => window.FrameData?.airline?.();
    if (S?.saved?.code) a = await airlineOfCode(S.saved.code) || (S.saved.code === S.ctx.airline?.code ? await now() : {
      code: S.saved.code, // une compagnie que l'index ne connaît plus : la base commune, jamais les familles d'une autre
      kind: S.saved.kind
    });
    else a = S?.flightCo || await now();
    doc = a?.root ? await S.ctx.data.get(`${a.root}categories.json`) : null;
  } catch {
    doc = null;
  }
  if (S) S.cats = MC.forAirline(doc, a);
  // les thèmes de la compagnie (SOG-0202 T2) : la liste des familles ne propose qu'eux (et celle du compte rendu, toujours gardée)
  const th = a?.root ? await Promise.resolve().then(() => S?.ctx.data.get(`${a.root}themes.json`)).catch(() => null) : null;
  if (S) S.themeIds = new Set(MT.chosenOf(th, MC.kindOf(a)));
  if (S) addedFamilies(MT.forAirline(th, MC.kindOf(a)).filter(t => t.added));
}
/** SOG-0041 : la compagnie du vol repris (current_flight.airline, écrit par Carburant) : { code, name, kind, root, settings } ; null
 *  sans elle, pour un code inconnu de l'index, ou quand c'est la compagnie courante. Le dossier suit la règle du cadre (airline/<code>/,
 *  airline/ pour default, pilot/<trigramme>/airline/perso/ pour personnel) ; son settings.json est une entrée non fiable (kindOf). */
async function flightAirline(cf) {
  return airlineOfCode(cf?.airline);
}
/** Une compagnie de l'index par son code (le vol repris, le compte rendu ouvert) : { code, name, kind, root, settings } ; null pour un
 *  code mal formé, inconnu de l'index, ou celui de la compagnie courante. */
async function airlineOfCode(c) {
  const code = typeof c === 'string' && /^[a-z0-9]{2,8}$/.test(c) ? c : '';
  if (!code || code === S.ctx.airline?.code) return null;
  const known = (await window.FrameData?.airlines?.().catch(() => null) || []).find(x => x?.code === code);
  if (!known) return null;
  const root = code === 'perso' ? `pilot/${S.ctx.identity.trigram || 'ANON'}/airline/perso/` : code === 'default' ? 'airline/' :
    `airline/${code}/`,
    settings = await Promise.resolve().then(() => S.ctx.data.get(`${root}settings.json`)).catch(() => null),
    co = {
      code,
      root,
      settings: settings && typeof settings === 'object' ? settings : null
    };
  return {
    ...co,
    name: String(known.name || code).slice(0, 60),
    kind: MC.kindOf(co)
  };
}
/** Les familles AJOUTÉES par la compagnie (Réglages, themes.json ; entrée non fiable filtrée par MT.cleanThemes : identifiant à la
 *  règle, jamais celui d'une famille de la table) sont aussi des familles du compte rendu : le formulaire commun seul, sans bloc ni
 *  charge propres, leurs séries (ajoutées) ; numéro de CR à sa lettre (added.themes[i].letter, SOG-0202), sinon à la lettre X (la règle de la V2). Les anciennes
 *  ajoutées sont retirées de FAMILIES à chaque lecture. */
function addedFamilies(list) {
  for (const id of Object.keys(ADDED)) {
    delete FAMILIES[id];
    delete ADDED[id];
  }
  for (const t of list) {
    if (FAMILIES[t.id]) continue; // jamais une famille de la table
    ADDED[t.id] = t;
    FAMILIES[t.id] = {
      id: t.id,
      idPrefix: t.short,
      defaultCategory: 'fixed',
      pages: {},
      title: [...t.labels],
      series: t.series.map(x => ({
        value: x.value,
        label: [...x.labels]
      })),
      events: [],
      blocks: []
    };
  }
}
/** Le texte d'une famille pour une liste : celui du vocabulaire, ou, pour une famille ajoutée, « SIGLE · Nom » d'après ses libellés. */
function famText(k) {
  const t = ADDED[k];
  if (!t) return V.familyText(k, S.ctx.lang());
  const name = t.labels[Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(S.ctx.lang()))] || t.labels[0];
  return name && name !== t.short ? `${t.short} · ${name}` : t.short;
}
/** La catégorie connue de la compagnie, avec sa charge ({ id, names, load }) ; null pour une catégorie inconnue ou sans charge. */
const loadCat = id => (S.cats?.all || []).find(c => c.id === id && c.load) || null;
/** La carte « Charge » du pas Vol : un seul champ, celui que la charge de la catégorie demande (fret en kg, ou passagers) ; rien
 *  sans catégorie connue qui transporte. */
function loadHtml() {
  const c = loadNow();
  if (!c) return '';
  const k = c.load === 'freight' ? 'freightKg' : 'passengers',
    v = S.m.load?.[k];
  return `<div class="f-card" data-loadcard="${esc(c.load)}"><h2>${esc(tt(TX.load))}</h2><p class="f-muted" data-loadcat>${esc(c.name)}</p>
    <div class="f-grid"><label class="f-field"><span>${esc(tt(k === 'freightKg' ? TX.loadFreight : TX.loadPax))}</span><input data-load="${k}" inputmode="numeric" value="${esc(Number.isFinite(v) ? String(v) : '')}"></label></div></div>`;
}
/** Ce que le vol du CR transporte (SOG-0202 T2) : la charge de sa série (COMMERCIAL / CARGO → fret), le compte rendu ayant le dernier
 *  mot sur sa famille et sa série ; sinon celle de l'ancienne catégorie gardée (SOG-0041) ; { load, name } ou null. */
function loadNow() {
  const k = MT.loadOf(S.m.family, S.m.series);
  if (k) {
    const sr = MT.themeOf(S.m.family)?.series.find(x => x.value === S.m.series);
    return {
      load: k,
      name: sr ? sr.labels[Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(S.ctx.lang()))] || sr.labels[0] : ''
    };
  }
  const c = loadCat(S.m.load?.category);
  return c ? {
    load: c.load,
    name: MC.nameOf(S.cats, c.id, S.ctx.lang())
  } : null;
}
/** Le thème et le sous-thème du vol repris (SOG-0202 T2 : choisis à l'étape Vol de Carburant, remplis par la mission ; une ancienne
 *  catégorie lue par la migration) : la famille et la série du CR quand le compte rendu sait remplir ce thème ; il pourra les changer. */
function takeTheme(cf) {
  const mig = MT.fromCategory(cf?.missionCategory),
    th = MT.themeOf(cf?.theme)?.id || mig?.theme || '',
    sr = cf?.theme ? cf.series : mig?.series;
  if (!th || !FAMILIES[th]) return;
  S.m.family = th;
  S.m.series = (FAMILIES[th].series || []).some(x => x.value === sr) ? sr : MT.defaultSeriesOf(th, FAMILIES[th].series);
}
/** La catégorie du vol repris (current_flight.missionCategory) : la charge appartient à la catégorie du vol, pas au brouillon
 *  (Simplification, 9 nov.) — connue et transportant, elle pose la charge du CR (les valeurs déjà saisies gardées si c'est la même) ;
 *  une autre catégorie, aucune, une inconnue ou une sans charge retirent celle du brouillon. */
function takeCategory(id) {
  const c = loadCat(MS.categoryOf(id));
  if (!c) return void delete S.m.load;
  if (S.m.load?.category !== c.id) S.m.load = {
    category: c.id
  };
}
// ---------------------------------------------------------------- « Mesures » (§ 10.37 A étape 3)
/** Les bornes UTC du vol du CR (ms) : la date (metadata.date) et la plus tôt / la plus tard de ses heures (mise en route, départ du
 *  bloc, décollage ; atterrissage, arrivée au bloc, arrêt), écrites en UTC (timeline.tz « Z », INTEGRATION § 3 bis) ; une heure de fin
 *  plus tôt que le début passe au lendemain. null sans date ou sans heure. */
function crWindow(m) {
  const day = String(m?.metadata?.date || ''),
    t = m?.timeline || {},
    at = k => /^\d{2}:\d{2}$/.test(String(t[k] || '')) && /^\d{4}-\d{2}-\d{2}$/.test(day) ? Date.parse(`${day}T${t[k]}:00Z`) : null,
    a = ['engineStart', 'offBlock', 'takeoff'].map(at).filter(v => Number.isFinite(v)),
    b = ['landing', 'onBlock', 'shutdown'].map(at).filter(v => Number.isFinite(v));
  if (!a.length && !b.length) return null;
  const t0 = a.length ? Math.min(...a) : Math.min(...b),
    t1raw = b.length ? Math.max(...b) : Math.max(...a);
  return [t0, t1raw < t0 ? t1raw + 864e5 : t1raw];
}
/** Les vols des journaux qui vont avec ce CR (SOG-0250, l'utilisateur : « l'imat X-Plane ne collera jamais, c'est une imat de livrée.
 *  simplement, source/dest, horaire. ») : le début du vol à MEAS_NM du terrain de départ, sa fin à MEAS_NM de l'arrivée (positions
 *  d'aerodb, S.measAd ; un terrain sans position ne filtre pas), ses heures dans celles du CR élargies de MEAS_PAD ; jamais
 *  l'immatriculation ; sept au plus, les plus récents d'abord. */
const MEAS_NM = 15,
  MEAS_PAD = 3600e3;

function matching(list) {
  const w = crWindow(S.m),
    ad = S.measAd || {},
    gc = (a, b) => {
      const r = Math.PI / 180,
        h = Math.sin((b.lat - a.lat) * r / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lon - a.lon) * r / 2) ** 2;
      return 2 * 3440.065 * Math.asin(Math.min(1, Math.sqrt(h)));
    },
    near = (p, a) => !a || !!p && Number.isFinite(+p.lat) && Number.isFinite(+p.lon) && gc(p, a) <= MEAS_NM;
  return list.filter(f => near(f.start, ad.dep) && near(f.end, ad.arr) && (!w || (Date.parse(f.startUtc) <= w[1] + MEAS_PAD && Date.parse(f
      .endUtc) >= w[0] - MEAS_PAD)))
    .slice(0, 7);
}
/** Les positions des terrains de départ et d'arrivée du CR (aerodb), pour « Mesures » (SOG-0250) ; un code inconnu : null. */
async function measAirfields() {
  const s = S,
    at = async icao => {
        const k = String(icao || '').trim().toUpperCase();
        if (!/^[A-Z0-9]{4}$/.test(k) || typeof s.ctx.aerodb?.coords !== 'function') return null;
        const c = await Promise.resolve().then(() => s.ctx.aerodb.coords(k)).catch(() => null);
        return c && Number.isFinite(+c.lat) && Number.isFinite(+c.lon) ? {
          lat: +c.lat,
          lon: +c.lon
        } : null;
      },
      [dep, arr] = await Promise.all([at(s.m?.navigation?.dep), at(s.m?.navigation?.arr)]);
  if (S === s) S.measAd = {
    dep,
    arr
  };
}
/** Le pli « Mesures » : le vol gardé (son agrégat) et « Retirer », ou les gestes (journaux choisis, dossier Output du poste) et les
 *  vols lus qui vont avec le CR, chacun avec « Garder ce vol ». */
function measuresHtml() {
  const m = S.m.measured,
    hm = n => `${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`,
    when = f => {
      const a = f.startUtc ? new Date(f.startUtc) : null,
        b = f.endUtc ? new Date(f.endUtc) : null,
        z = d => d ? d.toISOString().slice(11, 16) : '—';
      return `${a ? a.toISOString().slice(8, 10) + '/' + a.toISOString().slice(5, 7) : ''} ${z(a)}–${z(b)}Z`;
    },
    got = S.meas ? matching(S.meas) : null,
    // SOG-0994 : le trajet de chaque vol listé — des morceaux (gardé avec lui), null (refusé : dit sur sa ligne), absent (sans position)
    kept = S.measTracks || new Map(),
    trackNo = f => kept.has(f.flightId) && !kept.get(f.flightId) ? `<small class="f-muted" data-meastrackno>${esc(tt(TX.measTrackNo))}</small>` : '',
    trackSay = got?.some(f => kept.get(f.flightId)) ? `<p class="f-muted" data-meastrack>${esc(tt(TX.measTrack))}</p>` : '',
    // SOG-0896 : le carburant d'un vol des journaux, dit par fuel_text.js (un minimum quand une part manque), et la ligne de l'écart
    fk = f => fuelText(f.fuelKg, f.fuelUnknownMin, S.ctx.lang()),
    gapHtml = t => t.gap ? `<small class="f-muted" data-measgap>${esc(t.gap)}</small>` : '',
    out = S.output?.exists ? ` <button type="button" data-do="measoutput">${esc(tt(TX.measOutput))}</button>` : '';
  return `<details class="f-card" data-measures${m || S.meas ? ' open' : ''}><summary>${esc(tt(TX.measures))}</summary>
    ${m ? `<p data-measured>${esc(tt(TX.measKept, { f: fk(m).kg, t: hm(+m.minutes || 0), id: m.flightId }))}${gapHtml(fk(m))} <button type="button" data-do="measdrop">${esc(tt(TX.measDrop))}</button></p>${FL.keptTrackOf(m.track) ? `<p class="f-muted" data-meastrack>${esc(tt(TX.measTrack))}</p>` : ''}${debriefLink()}` : `<p class="f-muted">${esc(tt(TX.measIntro))}</p>
    <div class="f-row"><button type="button" data-do="measfile">${esc(tt(TX.measFiles))}</button>${out}<input type="file" data-measfile accept=".csv,.gz,.txt" multiple hidden></div>
    ${got ? got.length ? `<div class="f-list" data-measflights>${got.map(f => `<div class="f-item" data-measflight="${esc(f.flightId)}"><span>${esc([f.registration, when(f), f.fuelKg !== null ? fk(f).kg : '', hm(f.minutes)].filter(Boolean).join(' · '))}${gapHtml(fk(f))}${trackNo(f)}</span><button type="button" data-do="measkeep" data-id="${esc(f.flightId)}">${esc(tt(TX.measKeep))}</button></div>`).join('')}</div>${trackSay}` : `<p class="f-muted" data-measnone>${esc(tt(TX.measNone, { n: S.meas.length }))}</p>` : ''}`}
  </details>`;
}
/** SOG-0921 : un CR enregistré (rien de changé depuis) qui garde un vol mesuré mène à son débriefing dans Mes vols, par l'adresse
 *  #flightlog?debrief=<clé> (la clé de Mes vols, faite par ses fonctions : fromReport puis keyOf), avec les mots de son entrée. */
const debriefLink = () => S.path && !S.dirty ? `<p data-debrieflink><a href="#flightlog?debrief=${encodeURIComponent(FL.keyOf(FL.fromReport(S.m)))}">${esc(tt(FLDX
  .entry))}</a></p>` : '';
/** Lit des journaux (chacun { name, text() }), en fait les vols (PH.flights) et redessine le pli ; un fichier illisible est dit. */
async function measureTexts(list) {
  const rows = [];
  for (const f of list.slice(0, 20)) {
    try {
      rows.push(...PH.parseWindows(await f.text()).rows);
    } catch (err) {
      S.ctx.notify(tt(TX.measBad, {
        f: f.name,
        e: String(err?.message || err).slice(0, 200)
      }), 'warn');
    }
  }
  if (!S) return;
  await measAirfields(); // SOG-0250 : départ et arrivée, jamais l'immatriculation
  if (!S) return;
  S.meas = PH.flights(rows);
  S.measTracks = keptOf(rows);
  render();
}
/** Les journaux choisis sur l'appareil. */
const measureFiles = files => measureTexts(files.map(f => ({
  name: f.name,
  text: () => J.journalText(f)
})));
/** Les trois journaux les plus récents du dossier Output du poste, lus par le lanceur. */
async function measureOutput() {
  const names = [...(S.output?.files || [])].sort((a, b) => (b.mtime || 0) - (a.mtime || 0)).slice(0, 3).map(f => f.name);
  return measureTexts(names.map(name => ({
    name,
    text: async () => {
      const r = await J.outputJob(S.ctx.launcher, {
        action: 'read',
        name
      });
      if (!r?.ok || typeof r._text !== 'string') throw Error(String(r?.message || r?.reason || 'unreadable').slice(0, 200));
      return r._text;
    }
  })));
}
/** SOG-0994 : par vol des journaux, le trajet que « Garder ce vol » garderait — les morceaux de keepTrack (stats/tracks.js : 100 points au
 *  plus, 4 décimales, ni heure ni nom de fichier), null quand il ne peut être gardé entier ; un vol sans position n'y est pas. */
function keptOf(rows) {
  const out = new Map();
  for (const t of TR.tracksOf(rows).tracks) out.set(t.id, TR.keepTrack(t));
  return out;
}
/** « Garder ce vol » : l'agrégat du vol entre dans le CR (measured), écrit avec lui à « Enregistrer » ; rien du journal, sauf son trajet
 *  réduit (SOG-0994, measured.track : par ce SEUL geste, du même vol ; garder un autre vol le remplace, « Retirer » l'ôte avec lui). */
function keepMeasured(id) {
  const f = (S.meas || []).find(x => x.flightId === id);
  if (!f) return;
  S.m.measured = {
    source: 'fpm',
    flightId: f.flightId,
    registration: f.registration,
    startUtc: f.startUtc,
    endUtc: f.endUtc,
    fuelKg: f.fuelKg,
    fuelUnknownMin: f.fuelUnknownMin,
    minutes: f.minutes,
    phases: f.phases,
    cruise: f.cruise,
    ...(S.measTracks?.get(f.flightId) ? {
      track: S.measTracks.get(f.flightId)
    } : {})
  };
  S.meas = null;
  S.measTracks = null;
  saveDraft();
  render();
}
/** L'état du dossier Output du poste, demandé une fois au montage (le bouton n'apparaît que s'il existe). */
async function measureStatus(s) {
  const r = await J.outputJob(s.ctx.launcher, {
    action: 'status'
  });
  if (S !== s || !r?.ok) return;
  s.output = {
    exists: r.exists === true,
    files: J.outputFiles(r)
  };
  if (s.output.exists) render();
}
/** Dessine tout l'écran (étapes, champs, barre d'enregistrement). */
function renderBody() {
  const m = S.m,
    F = FAMILIES[m.family] || HEMS,
    step = S.step,
    // pas Mission jamais ouvert (famille et série d'un CR neuf prises par défaut) : « à voir » au lieu du ✓
    stepBtn = (i, ok) => `<button type="button" data-step="${i}"${i === step ? ' aria-current="step"' : ''} ${ok ? ' data-done' : ''}${i === 1 && !S.missionSeen ? ` data-todo="${esc(tt(TX.toSee))}"` : ''}>${i + 1} ${esc(tt(TX.steps[i]))}</button>`,
    done = progress(),
    // la tête : « Modification de … » d'un CR enregistré, le numéro seul d'un CR qui en a un, rien sinon (pas de libellé vide)
    other = otherAuthor(), // le CR d'un autre pilote : les deux « Enregistrer » éteints, la raison dessous
    // celui d'un autre pilote se lit, il ne se modifie pas : « CR X-901A de XYZ », jamais « Modification de… » au-dessus de boutons éteints
    head = S.path ? tt(other ? TX.ofOther : TX.editing, {
      id: m.metadata.missionId,
      t: String(S.by).trim().toUpperCase()
    }) : m.metadata.missionId || '',
    site = Site.recordPage(S.ctx.airline || {}),
    flightFields = [FIELDS.date, FIELDS.registration, FIELDS.type, FIELDS.callsign, FIELDS.dep, FIELDS.arr],
    timeFields = [FIELDS.engineStart, FIELDS.takeoff, FIELDS.landing, FIELDS.shutdown];
  S.body.innerHTML = `
    <div class="f-row rp-head" style="margin-bottom:8px">${head ? `<span class="f-muted">${esc(head)}</span>` : ''}
      <span class="rp-headbtns"><button type="button" data-do="new">${esc(tt(TX.newReport))}</button>
      <button type="button" data-do="print">${esc(tt(TX.print))}</button></span></div>
    <nav class="f-steps">${[0, 1, 2].map(i => stepBtn(i, done[i])).join('')}</nav>
    <div class="f-cols">
      <section class="rp-step rp-adstep" data-s="0"${step === 0 ? '' : ' hidden'}>
        <div data-prefill></div><div data-sources></div>
        <div class="f-card"><h2>${esc(tt(TX.steps[0]))}</h2>
          ${grid(flightFields, [...flightFields, ...timeFields])}
          <h3>${esc(lab(L('Heures', 'Times', 'Zeiten', 'Horas')))}</h3>
          ${grid(timeFields, false)}${hardHtml()}</div>
        <details class="f-card"><summary>${esc(tt(TX.more))}</summary>${grid([FIELDS.callsignPrefix, FIELDS.callsignNumber, FIELDS.callsignFpl, FIELDS.baseDeparture, FIELDS.baseReturn, FIELDS.landingAd, FIELDS.altn])}</details>
        <details class="f-card" data-recent><summary>${esc(tt(TX.recent))}</summary><div class="f-list" data-recentlist></div></details>
        ${ER.cardHtml({ path: S.path, by: S.by, tri: S.ctx.identity.trigram, atLauncher: S.gate?.path === S.path && S.gate.on, tt, esc })}
        <div class="f-row rp-next"><button type="button" data-step="1">${esc(tt(TX.next))}</button></div>
        <div class="rp-adsug" id="rp-adsug" data-adsug role="listbox" aria-label="${esc(tt(S.AD.texts.listLabel))}" hidden></div>
      </section>
      <section class="rp-step" data-s="1"${step === 1 ? '' : ' hidden'}>
        <div class="f-card"><h2>${esc(tt(TX.steps[1]))}</h2>
          ${srcLine(shownFields([FIELDS.series, FIELDS.missionNumber]))}
          <div class="f-grid"><label class="f-field"><span>${esc(tt(TX.family))}</span><select data-family>${[...Object.keys(V.familyLabels), ...Object.keys(ADDED)].filter(k => FAMILIES[k] && (!S.themeIds || S.themeIds.has(k) || k === m.family)).map(k => `<option value="${esc(k)}"${k === m.family ? ' selected' : ''}>${esc(famText(k))}</option>`).join('')}</select></label>
          ${control(FIELDS.series, m.series)}${control(FIELDS.missionNumber, m.metadata.missionNumber)}</div></div>
        ${F.ownOrder ? '' : `<details class="f-card"><summary>${esc(tt(TX.tasking))}</summary>${grid([FIELDS.objective, FIELDS.instructions, FIELDS.priority])}</details>`}
        ${(F.blocks || []).filter(shown).map((b, i) => `<details class="f-card"${i === 0 ? ' open' : ''}><summary>${esc(tt(b.title))}</summary>${b.collection ? collection(b.collection) : grid(b.fields)}</details>`).join('')}
        <div class="f-row rp-next"><button type="button" data-step="2">${esc(tt(TX.next))}</button></div>
      </section>
      <section class="rp-step" data-s="2"${step === 2 ? '' : ' hidden'}>
        <div class="f-card"><h2>${esc(tt(TX.steps[2]))}</h2>${grid([FIELDS.outcome, FIELDS.observations])}${(M.get(m, PREC) || []).length ? collection(precCol(), tt(TX.precision)) : ''}</div>
        <div class="f-card">${collection(crewCol(), tt(TX.crew))}</div>
        <div class="f-card"><h2>${esc(tt(TX.fuel))}</h2>${grid([FIELDS.fuelUnit, FIELDS.fuelStart, FIELDS.fuelLanding])}</div>
        ${loadHtml()}
        <div class="f-card" data-check></div>
        ${measuresHtml()}
        <details class="f-card"><summary>${esc(tt(TX.onSite))}</summary><p class="f-muted">${esc(tt(TX.siteHelp))}</p>
          <p>${esc(tt(TX.bookmark))} <a class="f-btn" href="${esc(Site.BOOKMARKLET)}" data-mark>→ Vol</a></p>
          <button type="button" data-do="copyfields">${esc(tt(TX.copyFields))}</button></details>
      </section>
    </div>
    <div class="rp-dock"><div class="f-bar rp-bar"><button type="button" class="primary" data-do="save"${other ? ' disabled aria-describedby="rpOther"' : ''}>${esc(tt(S.path ? TX.saveEdit : TX.save))}</button>
      <button type="button" class="rp-site" data-do="savesite" title="${esc(tt(site ? TX.saveSite : TX.siteUnset))}"${other ? ' disabled aria-describedby="rpOther"' : site ? '' : ' disabled aria-describedby="rpUnset"'}>${esc(tt(TX.saveSite))}</button></div>
      ${other ? `<p class="rp-src rp-unset" id="rpOther">${esc(tt(TX.otherEdit, { t: String(S.by).trim().toUpperCase() }))}</p>` : site ? '' : `<p class="rp-src rp-unset" id="rpUnset">${esc(tt(TX.siteUnset))}</p>`}</div>`;
  // module large (tous les pas affichés, sans barre de pas) : le pas Mission est sous les yeux, donc vu
  if (!S.missionSeen && S.body.querySelector('.rp-step[data-s="1"]')?.offsetParent) S.missionSeen = true;
  const mark = S.body.querySelector('[data-mark]');
  if (mark) mark.onclick = e => {
    e.preventDefault(); // depuis la barre des favoris seulement
    S.ctx.notify(tt(TX.bookmarkClick), 'info');
  };
  check();
  prefillCard();
  sourcesCard();
  const rd = S.body.querySelector('[data-recent]');
  rd.ontoggle = () => rd.open && showRecent();
  S.AD.paint(); // les noms sous les champs de terrain
}
// ---------------------------------------------------------------- la feuille imprimée (SOG-0827)
/** La valeur d'un champ telle que l'écran la montre : le libellé de l'option choisie d'une liste, sinon le texte ; '' pour un champ
 *  vide ou qui n'est pas un texte (un CR rouvert est un fichier que tout pilote écrit) : il n'est pas imprimé. */
function shownValue(fd, v) {
  if (empty(v) || typeof v === 'object') return '';
  if (fd.type !== 'select') return String(v);
  const opts = fd.path === 'series' ? (FAMILIES[S.m.family]?.series || []) : fd.options || [],
    o = opts.find(x => String(x.value) === String(v));
  return o ? lab(o.label) : String(v);
}
/** Des paires [libellé, valeur, pleine largeur] en liste de définitions ; '' sans aucune paire. Tout passe par esc. */
const sheetPairs = rows => rows.length ? `<dl>${rows.map(([k, v, full]) => `<div${full ? ' class="rp-full"' : ''}><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl>` : '';
/** La valeur imprimée d'un champ : une date par l'écrivain du cadre, dans l'écriture de la langue et sans heure (« 04/12/2026 »,
 *  comme la date des informations du cadre) ; une date illisible reste telle qu'écrite. Les autres, comme à l'écran. */
function sheetValue(fd, v) {
  const s = shownValue(fd, v);
  if (!s || fd.type !== 'date') return s;
  const d = fmtDateZ(`${s}T00:00:00Z`, S.ctx.lang());
  return d ? d.split(' ')[0] : s;
}
/** Une quantité suivie de son unité (« 12 000 kg ») : les milliers dans l'écriture de la langue ; sans unité, le nombre seul ; ce qui
 *  n'est pas un nombre reste tel qu'écrit ; '' pour un champ vide ou qui n'est pas un texte. */
function sheetQty(v, unit) {
  if (empty(v) || typeof v === 'object') return '';
  const t = String(v).trim(),
    n = Number(t);
  return t && Number.isFinite(n) ? [n.toLocaleString(S.ctx.lang()), unit].filter(Boolean).join(' ') : String(v);
}
/** Les lignes [libellé, valeur, pleine largeur] des champs remplis d'une liste de définitions affichées, nommés comme à l'écran
 *  (« (Z) » pour une heure de la frise). */
const fieldRows = list => list.filter(shown).map(fd => [lab(fd.label) + (fd.type === 'time' && fd.path.startsWith('timeline.') ? ' (Z)' :
  ''), sheetValue(fd, M.get(S.m, fd.path)), fd.type === 'textarea' || fd.full]).filter(r => r[1]);
/** Les champs remplis d'une liste, en liste de définitions. */
const sheetFields = list => sheetPairs(fieldRows(list));
/** Une collection (équipage, posés, éléments d'un bloc) en tableau : une colonne par champ, une ligne par élément qui dit quelque
 *  chose ; '' sans aucun. */
function sheetTable(col, title) {
  const list = M.get(S.m, col.path),
    items = (Array.isArray(list) ? list : []).filter(it => col.fields.some(fd => shownValue(fd, it?.[fd.path])));
  return !items.length ? '' : `<h3>${esc(title)}</h3><table><thead><tr>${col.fields.map(fd => `<th>${esc(lab(fd.label))}</th>`).join('')}</tr></thead>
    <tbody>${items.map(it => `<tr>${col.fields.map(fd => `<td>${esc(shownValue(fd, it?.[fd.path]))}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
}
/** La feuille du compte rendu : « Compte rendu pour {compagnie} » (« Compte rendu » sans compagnie), son numéro dessous (« Brouillon »
 *  sans numéro), puis les trois pas dans leur ordre, les champs remplis seulement (ceux des plis compris), en lecture ; le carburant et
 *  le fret suivis de leur unité. Rien d'autre de l'écran : ni préremplissage, ni sources, ni mesures à choisir. */
function sheetHtml() {
  const m = S.m,
    F = FAMILIES[m.family] || HEMS,
    part = (title, inner) => inner ? `<section><h2>${esc(title)}</h2>${inner}</section>` : '',
    sub = (title, inner) => inner ? `<h3>${esc(title)}</h3>${inner}` : '',
    unit = shownValue(FIELDS.fuelUnit, m.fuel?.unit),
    load = loadNow(),
    lk = load?.load === 'freight' ? 'freightKg' : 'passengers',
    lv = m.load?.[lk],
    meas = m.measured && typeof m.measured === 'object' ? m.measured : null,
    measFuel = meas ? fuelText(meas.fuelKg, meas.fuelUnknownMin, S.ctx.lang()) : null, // SOG-0896 : un minimum quand une part manque
    flight = sheetFields([FIELDS.date, FIELDS.registration, FIELDS.type, FIELDS.callsign, FIELDS.dep, FIELDS.arr, FIELDS.callsignPrefix,
      FIELDS.callsignNumber, FIELDS.callsignFpl, FIELDS.baseDeparture, FIELDS.baseReturn, FIELDS.landingAd, FIELDS.altn
    ]) + sub(lab(L('Heures', 'Times', 'Zeiten', 'Horas')), sheetFields([FIELDS.engineStart, FIELDS.takeoff, FIELDS.landing,
      FIELDS.shutdown
    ]) + (m.timeline?.hardLanding === true ? sheetPairs([
      [tt(TX.hard), typeof m.timeline.hardLandingNote === 'string' && m.timeline.hardLandingNote ? m.timeline.hardLandingNote : tt(TX
        .yes)]
    ]) : '')),
    // la famille et la série côte à côte : une seule liste
    mission = sheetPairs([
      [tt(TX.family), famText(m.family)], ...fieldRows([FIELDS.series, FIELDS.missionNumber])
    ]) +
    (F.ownOrder ? '' : sub(tt(TX.tasking), sheetFields([FIELDS.objective, FIELDS.instructions, FIELDS.priority]))) +
    (F.blocks || []).filter(shown).map(b => b.collection ? sheetTable(b.collection, tt(b.title)) : sub(tt(b.title), sheetFields(b.fields)))
    .join(''),
    result = sheetFields([FIELDS.outcome, FIELDS.observations]) + sheetTable(precCol(), tt(TX.precision)) + sheetTable(crewCol(), tt(TX
      .crew)) +
    // l'unité suit chaque quantité : pas de ligne « Unité »
    sub(tt(TX.fuel), sheetPairs([FIELDS.fuelStart, FIELDS.fuelLanding].filter(shown).map(fd => [lab(fd.label), sheetQty(M.get(m, fd
      .path), unit)]).filter(r => r[1]))) +
    // le fret en kilogrammes : l'unité suit le nombre, le libellé de l'écran la perd (« Fret embarqué (kg) »)
    (load && Number.isFinite(lv) ? sub(tt(TX.load), sheetPairs([lk === 'freightKg' ? [tt(TX.loadFreight).replace(/\s*\(kg\)$/, ''),
      sheetQty(lv, 'kg')
    ] : [tt(TX.loadPax), String(lv)]])) : '') +
    (meas ? `<p>${esc(tt(TX.measKept, { f: measFuel.kg, t: `${Math.floor((+meas.minutes || 0) / 60)}:${String(Math.round(+meas.minutes || 0) % 60).padStart(2, '0')}`, id: String(meas.flightId ?? '').slice(0, 40) }))}${measFuel.gap ? `<br><small class="f-muted">${esc(measFuel.gap)}</small>` : ''}</p>` : '');
  return `<header><h1>${esc(S.coWords ? tt(TX.airlineFor, { a: S.coWords }) : tt(TX.title))}</h1><p>${esc(m.metadata?.missionId || tt(TX.draftWord))}</p></header>
    ${part(tt(TX.steps[0]), flight)}${part(tt(TX.steps[1]), mission)}${part(tt(TX.steps[2]), result)}`;
}
/** « PDF / Imprimer » : la feuille posée dans le module, puis l'impression du navigateur (qui propose aussi le PDF) ; rien n'est
 *  téléchargé ni envoyé, aucune bibliothèque. Tant qu'elle est posée, elle seule s'imprime (STYLE, @media print). Elle est retirée au
 *  premier geste sur la page après l'impression, pas à « afterprint » : sur Android, il arrive avant que l'aperçu soit dessiné (une
 *  page sans le compte rendu). Invisible à l'écran entre-temps ; le module démonté l'emporte. */
function printSheet() {
  const root = S.body.parentElement;
  root.querySelector(':scope > .rp-sheet')?.remove();
  const sheet = document.createElement('section');
  sheet.className = 'rp-sheet';
  sheet.innerHTML = sheetHtml();
  root.append(sheet);
  const drop = () => {
    sheet.remove();
    removeEventListener('pointerdown', drop, true);
    removeEventListener('keydown', drop, true);
  };
  addEventListener('afterprint', () => {
    addEventListener('pointerdown', drop, true);
    addEventListener('keydown', drop, true);
  }, {
    once: true
  });
  window.print();
}
/** Avancement des trois pas (repères ✓ de la V2) : vol = immatriculation et décollage + atterrissage ; mission = série ;
 *  résultat = résultat. */
function progress() {
  const m = S.m,
    a = m.aircraft?.[0] || {},
    t = m.timeline || {};
  return [!!(a.registration || a.type && a.callsign) && !!(t.takeoff && t.landing), !!m.series && !!S.missionSeen, !!m.results
    ?.outcome
  ];
}
/** Ce qui manque (non bloquant) et les contrôles de cohérence de la V2, au pas Résultat. */
function check() {
  const box = S.body?.querySelector('[data-check]');
  if (!box) return;
  const m = S.m,
    a = m.aircraft?.[0] || {},
    t = m.timeline || {},
    need = [];
  if (!a.registration) need.push(tt(TX.need.reg));
  if (!t.takeoff || !t.landing) need.push(tt(TX.need.times));
  if (!(m.crew || []).some(c => c.name)) need.push(tt(TX.need.crew));
  if (empty(m.fuel?.start) || empty(m.fuel?.landing)) need.push(tt(TX.need.fuel));
  if (!m.results?.outcome) need.push(tt(TX.need.outcome));
  if (!S.missionSeen) need.push(tt(TX.need.mission));
  const issues = M.checkMission(m).map(i => tt(TX.issues[i.kind] || TX.issues.invalid, {
    v: i.value,
    o: i.other
  }));
  box.innerHTML = `<p class="f-muted">${esc(need.length ? tt(TX.missing, { l: need.join(', ') }) : tt(TX.complete))}</p>${issues.length ? `<p class="f-warn">${esc(tt(TX.warnings, { l: issues.join(' ; ') }))}</p>` : ''}`;
}
/** Carte « Vol en cours » : le vol partagé par carburant et carte (pilot/<trigramme>/current_flight.json), s'il a un
 *  appareil ou une route ; « Utiliser » remplit les champs vides. Un vol démarré dans le carburant (started) est
 *  proposé d'abord, « Vol démarré à hh:mm », avant le dernier vol réseau ; une fois son compte rendu enregistré, il
 *  n'est plus proposé (started.at gardé dans cache/report/started.json). */
async function prefillCard() {
  const s = S,
    box = s?.body?.querySelector('[data-prefill]');
  if (!box) return;
  // le compte rendu quitté pendant une lecture : rien n'est lu ni posé sur un module démonté (vu par G12 : « Cannot read properties of
  // null (reading 'ctx') » quand on quitte le CR juste après un redessin)
  const cf = await s.ctx.data.get(`pilot/${s.ctx.identity.trigram || 'ANON'}/current_flight.json`);
  if (S !== s) return;
  const done = (await s.ctx.data.get(STARTED).catch(() => null))?.done || [],
    started = cf?.started?.at || '';
  if (S !== s) return;
  S.current = cf && (cf.aircraft?.registration || cf.aircraft?.type || cf.route?.dep) && !(started && done.includes(started)) ? cf :
    null;
  if (!S.current || !S.body) return box.innerHTML = '';
  const a = cf.aircraft || {},
    r = cf.route || {},
    title = started ? tt(TX.startedAt, {
      t: fmtZLocal(started) // mise en route : l'heure UTC et celle de l'appareil
    }) : tt(TX.current);
  const q = cf.quote || {},
    taken = [a.registration, a.callsign, a.type, [r.dep, r.arr].filter(Boolean).join(' → '), r.altn ? tt(TX.takenAltn, {
      a: r.altn
    }) : '', r.distanceNm > 0 ? `${Math.round(r.distanceNm)} NM` : '', cf.level?.ft > 0 ? formatLevel(cf.level.ft) : '', q.block > 0 ? tt(TX.takenBlock, {
      f: `${q.block.toLocaleString(S.ctx.lang())} ${q.unit || 'kg'}`
    }) : ''];
  // ce qui est repris, en une ligne, même ce que la famille n'a pas de champ pour montrer (distance, niveau)
  box.innerHTML = `<div class="f-card f-accent rp-prefill"><div><b>${esc(title)}</b><div class="f-muted">${esc(taken.filter(Boolean).join(' · '))}</div></div>
    <button type="button" class="primary" data-do="current">${esc(tt(TX.use))}</button></div>`;
}
/** Carte des sources : le dernier vol proposé (réseau de l'identité), les autres sources, le collage, le choix d'un vol
 *  parmi plusieurs, « Remplacer les champs déjà saisis » après une reprise. */
function sourcesCard() {
  const box = S.body?.querySelector('[data-sources]');
  if (!box) return;
  const id = S.ctx.identity,
    p = S.proposal,
    when = v => v ? fmtDateZ(v, S.ctx.lang()) : '',
    flight = (net, f) => `${esc(f.callsign)} · ${esc([f.dep, f.arr].filter(Boolean).join(' → ') || '—')} · ${esc(when(f.start))}${f.open ? ' …' : ''}`;
  box.innerHTML = `${p?.flights?.length ? `<div class="f-card f-accent rp-prefill"><div><b>${esc(tt(TX.lastOn, { net: p.label }))}</b><div class="f-muted">${flight(p.net, p.flights[0])}</div></div>
      <button type="button" class="primary" data-do="pick" data-net="${p.net}" data-id="${esc(p.flights[0].id)}">${esc(tt(TX.use))}</button></div>` : ''}
    ${S.choices ? `<div class="f-card"><p class="f-muted">${esc(tt(TX.choose))}</p><div class="f-list">${S.choices.flights.map(f => `<button type="button" class="f-item" data-do="pick" data-net="${S.choices.net}" data-id="${esc(f.id)}">${flight(S.choices.net, f)}</button>`).join('')}</div></div>` : ''}
    ${S.kept ? `<div class="f-row" style="margin-bottom:var(--sog-gap)"><button type="button" data-do="replace">${esc(tt(TX.replace, { n: S.kept.n }))}</button></div>` : ''}
    <details class="f-card"${S.pasteOpen ? ' open' : ''} data-sourcebox><summary>${esc(tt(TX.sources))}</summary>
      <div class="f-row">
        <button type="button" data-do="net" data-net="ivao">${esc(tt(TX.lastIvao))}</button>
        <button type="button" data-do="net" data-net="vatsim">${esc(tt(TX.lastVatsim))}</button>
        <button type="button" data-do="simbrief">${esc(tt(TX.simbrief))}</button>
      </div>
      <label class="f-field"><span>${esc(tt(TX.paste))}</span><textarea rows="4" data-paste></textarea></label>
      <button type="button" data-do="analyse">${esc(tt(TX.analyse))}</button>
    </details>`;
  box.querySelector('[data-sourcebox]').ontoggle = e => S.pasteOpen = e.target.open;
  void id;
}

// ---------------------------------------------------------------- préremplissage par le réseau et le collage
const NETS = {
  ivao: {
    label: 'IVAO',
    id: () => S.ctx.identity.ivao,
    list: LF.ivaoFlights,
    one: (g, id, f) => LF.ivaoFlight(g, f)
  },
  vatsim: {
    label: 'VATSIM',
    id: () => S.ctx.identity.vatsim,
    list: LF.vatsimFlights,
    one: (g, id, f) => LF.vatsimFlight(g, id, f)
  }
};
/** JSON d'une adresse par ctx.net ; erreur { code } : offline (pas de réseau), relay (site joignable seulement par le
 *  lanceur, ou clé refusée), http. */
async function getJson(url) {
  const r = await S.ctx.net.fetch(url, {
      headers: {
        accept: 'application/json'
      }
    }),
    fail = (code, msg) => Object.assign(new Error(msg || code), {
      code
    });
  if (r.headers.get('x-sog-offline')) throw fail('offline');
  if (r.headers.get('x-sog-unreachable') || r.status === 401 || r.status === 403) throw fail('relay');
  if (!r.ok) throw fail('http', `HTTP ${r.status}`);
  return r.json();
}
/** Message d'une erreur réseau pour la source net (libellé). */
function netNotice(e, net) {
  if (e.code === 'offline') return S.ctx.notify(tt(TX.offline), 'warn');
  if (e.code === 'relay') {
    S.pasteOpen = true;
    sourcesCard();
    return S.ctx.notify(tt(TX.needRelay, {
      net
    }), 'warn');
  }
  S.ctx.notify(tt(TX.netError, {
    net,
    e: e.message || e
  }), 'err');
}
/** Vols des 7 derniers jours sur un réseau (gardés deux minutes sur l'appareil) ; null en cas d'échec (dit). */
async function flightsOf(net, quiet = false) {
  const N = NETS[net],
    id = String(N.id() || '').trim();
  if (!id) return quiet ? null : S.ctx.notify(tt(TX.noId, {
    net: N.label
  }), 'warn');
  const kept = await S.ctx.data.get(LAST);
  if (kept?.[net]?.id === id && Date.now() - Date.parse(kept[net].at) < 120000) return kept[net].list;
  try {
    const list = await N.list(getJson, id);
    if (list.flights.length) await S.ctx.data.put(LAST, {
      ...kept,
      [net]: {
        id,
        at: new Date().toISOString(),
        list
      }
    }, {
      policy: 'cache'
    });
    return list;
  } catch (e) {
    if (!quiet) netNotice(e, N.label);
    return null;
  }
}
/** Reprend un résultat analysé (text_import.js) dans les champs vides : heures et jour en UTC, seuils
 *  hélicoptère si l'appareil est à voilure tournante ; source notée par champ ; « Remplacer » proposé pour les champs
 *  déjà saisis qui différaient. replace : remplace aussi les champs déjà saisis. */
function importResult(result, source, replace = false) {
  const res = T.apply(S.m, result, {
    tz: 'UTC', // heures du CR en UTC (timeline.tz = 'Z')
    rotary: (S.m.aircraft?.[0]?.category || FAMILIES[S.m.family]?.defaultCategory) === 'rotary',
    today: todayZ(),
    replace
  });
  for (const path of res.done) S.sources[path] = source;
  S.kept = !replace && res.kept.length ? {
    result,
    source,
    n: res.kept.length
  } : null;
  S.choices = null;
  S.ctx.notify([res.done.length ? tt(TX.filled, {
    n: res.done.length,
    s: source
  }) : tt(TX.nothing), ...res.notes].join(' — '), res.done.length ? 'ok' : 'info');
  saveDraft();
  render();
}
/** Vol choisi (réseau, identifiant de vol) : détail lu puis repris. */
async function pickFlight(net, flightId) {
  const N = NETS[net];
  try {
    const got = await N.one(getJson, String(N.id() || '').trim(), flightId),
      fpl = got.fplText ? T.parseFpl(got.fplText) : null;
    if (fpl && !got.equipKnown) fpl.equipment = [];
    importResult({
      ...got,
      fpl
    }, N.label);
  } catch (e) {
    netNotice(e, N.label);
  }
}
/** Demande des vols d'un réseau : un seul → repris aussitôt, plusieurs → liste à choisir, aucun → dit. */
async function askNetwork(net) {
  const N = NETS[net],
    list = await flightsOf(net);
  if (!list) return;
  if (!list.flights.length) return S.ctx.notify(tt(TX.none, {
    net: N.label,
    id: list.id
  }), 'info');
  if (list.flights.length === 1) return pickFlight(net, list.flights[0].id);
  S.choices = {
    net,
    flights: list.flights
  };
  sourcesCard();
}
/** Proposition du dernier vol au montage : réseau de l'identité (IVAO d'abord), sans message en cas d'échec. */
async function propose() {
  const s = S;
  for (const net of ['ivao', 'vatsim']) {
    if (S !== s || !S?.body) return;
    if (!NETS[net].id() || !S.ctx.net?.online?.()) continue;
    const list = await flightsOf(net, true);
    if (S !== s || !S?.body) return; // l'écran quitté ou rouvert : la proposition n'est pas pour cette instance
    if (list?.flights?.length) {
      S.proposal = {
        net,
        label: NETS[net].label,
        flights: list.flights
      };
      return sourcesCard();
    }
  }
}
/** Le chemin d'un compte rendu à rouvrir, ou '' : la MÊME expression que missions (follow.js crPath) — cr/reports/, des segments
 *  ASCII, un nom .json, sans « .. », 200 signes au plus. pilot/handoff.json est une entrée non fiable (un autre module, un
 *  appareil) : report ne rouvre que ce qu'il range lui-même (Sécurisation, 11/12). */
const crOpenPath = ER.crPath; // la règle, une seule fois (erase.js)
/** Passage d'un autre module (#report?from=…) : pilot/handoff.json destiné à report, repris puis effacé (lu à chaque
 *  montage : l'adresse seule ne suffit pas, le cadre peut ouvrir le module sans elle). */
async function takeHandoff() {
  // l'écran quitté (ou rouvert) pendant une attente : rien n'est pris ni appliqué ; le passage reste à l'ouverture suivante tant qu'il n'est pas effacé
  const s = S,
    h = await s.ctx.data.get(HANDOFF);
  if (S !== s || !h || h.to !== 'report') return;
  await s.ctx.data.remove(HANDOFF).catch(() => {});
  if (S !== s) return;
  // { open: chemin } : rouvrir ce CR ; { fresh: true } : nouveau CR (dans la famille proposée), puis les valeurs
  // un `open` hors de cr/reports/ est refusé : le passage est effacé quand même, l'écran n'en montre rien de plus
  if (h.open) return crOpenPath(h.open) && await discardOk() && S === s ? openReport(crOpenPath(h.open)) : undefined;
  if (h.fresh) {
    if (!await discardOk() || S !== s) return;
    S.dirty = false;
    S.m = freshMission(FAMILIES[h.family] ? h.family : S.m.family);
    S.missionSeen = false;
    S.path = null;
    S.sources = {};
    S.step = 0;
    // la date du jour d'un CR neuf cède à celle du vol passé (V2 : setDate)
    if (h.values?.['metadata.date']) S.m.metadata.date = '';
  }
  if (h.values) fill(h.values, tt(TX.handoff, {
    s: h.source || h.from || ''
  }));
  else render();
}
/** Le formulaire neuf de « Nouveau CR » (et d'après une suppression, report.8) : mission vide de la famille, plus de chemin ni
 *  d'auteur, le brouillon effacé. */
async function freshForm() {
  S.dirty = false;
  S.m = freshMission(S.m.family);
  S.missionSeen = false;
  S.held?.stop(); // le CR tenu ouvert n'est plus suivi
  S.held = null;
  S.path = null;
  S.by = '';
  S.saved = null;
  await loadCategories(); // les familles de la compagnie que dit à nouveau l'en-tête (vol repris, sinon la courante)
  if (!S) return;
  airlineLine();
  S.sources = {};
  S.step = 0;
  clearTimeout(S.draftTimer);
  await S.ctx.data.remove(DRAFT).catch(() => {});
  return render();
}
/** Rouvre un CR enregistré (chemin de cr/reports/) pour modification. */
async function openReport(path) {
  const s = S,
    doc = await holdReport(path);
  if (S !== s) return doc.stop();
  if (!doc.value) {
    doc.stop();
    return S.ctx.notify(tt(TX.gone), 'warn'); // supprimé ailleurs, ou jamais arrivé : dit, plutôt qu'un écran qui ne bouge pas
  }
  S.held?.stop();
  S.held = doc;
  return showReport(path, doc.value);
}
/** Le CR `path` tenu ouvert (frame/lib/held_doc.js, frame/INTEGRATION.md « A screen that stays open on a document ») : changé ailleurs
 *  sans saisie en cours, il est relu dans le formulaire (l'outil le dit) ; avec une saisie, rien ne bouge et « Enregistrer » pose la
 *  question de l'outil. Promesse de l'objet tenu, sa version lue prête. */
async function holdReport(path, since) {
  const s = S,
    doc = heldDoc(S.ctx, path, {
      apply: v => S === s && S.held === doc && (v ? showReport(path, v) : lostReport()),
      dirty: () => S === s && !!S.dirty,
      since // l'empreinte rangée dans un brouillon repris (undefined sinon)
    });
  await doc.ready;
  return doc;
}
/** Le CR tenu n'existe plus (supprimé ailleurs) : dit ; le formulaire garde ce qu'il montre, sans chemin (« Enregistrer » en ferait un CR neuf). */
function lostReport() {
  S.held?.stop();
  S.held = null;
  S.path = null;
  S.by = '';
  S.ctx.notify(tt(TX.gone), 'warn');
  render();
}
/** Le formulaire d'un CR enregistré, rempli de sa version `r`. */
async function showReport(path, r) {
  const {
    schema,
    updated_at,
    by,
    ...mission
  } = r;
  S.m = precClean(toZ(M.fillDefaults(mission, M.emptyMission(mission.family)))); // SOG-0516 : ses posés relus bornés
  S.missionSeen = true; // CR déjà enregistré : sa mission a été choisie
  S.path = path;
  // son auteur noté (`by`, à défaut celui qui l'a rapporté) : un autre pilote le lit, ne le réécrit pas
  S.by = String((typeof by === 'string' && by) || (typeof mission.metadata?.reportedBy === 'string' && mission.metadata.reportedBy) ||
    '');
  S.dirty = false;
  S.saved = savedOf(r); // sa compagnie, enregistrée avec lui (SOG-0181)
  S.flightCo = null; // le vol repris avant ne dit plus rien de ce compte rendu (remarque de l'audit 173)
  await loadCategories(); // ses familles : celles de SA compagnie, que dit l'en-tête
  if (!S) return;
  airlineLine();
  S.sources = {};
  S.step = 0;
  render();
  gateCheck();
}
/** La carte « Ce compte rendu » : ce CR se supprime-t-il depuis le poste du lanceur (erase.js gate) ? Lu après l'ouverture ou
 *  l'enregistrement ; changé, la carte seule est redessinée (jamais le formulaire : un champ en cours de frappe garde son focus). */
async function gateCheck() {
  const s = S,
    path = S?.path;
  if (!path) return;
  const on = await ER.gate(S.ctx, S.m?.metadata?.missionId).catch(() => false);
  if (S !== s || S.path !== path) return;
  const was = S.gate?.path === path && S.gate.on;
  S.gate = {
    path,
    on
  };
  const card = S.body?.querySelector('[data-erasecard]');
  if (on !== was && card) card.outerHTML = ER.cardHtml({
    path,
    by: S.by,
    tri: S.ctx.identity.trigram,
    atLauncher: on,
    tt,
    esc
  });
}
/** Remplit les champs vides depuis des valeurs { chemin: valeur } ; source notée par champ ; nombre de champs remplis. */
function fill(values, source, by = {}) {
  let n = 0;
  for (const [path, v] of Object.entries(values)) {
    if (empty(v) || !empty(M.get(S.m, path))) continue;
    M.set(S.m, path, v);
    S.sources[path] = by[path] || source; // source propre d'un champ (heure de départ, devis), sinon celle de la reprise
    n++;
  }
  S.ctx.notify(n ? tt(TX.filled, {
    n,
    s: source
  }) : tt(TX.nothing), n ? 'ok' : 'info');
  saveDraft();
  render();
}
/** SOG-0088 (a) : chaque point imposé par la mission qu'un direct du contrôle a sauté (route.directs[].notOverflown, écrit par
 *  Carburant) est dit dans les observations, ajouté à la fin de ce que le pilote y a déjà écrit, jamais deux fois. Les valeurs du vol
 *  sont des entrées non fiables : bornées. */
function notOverflown(cf) {
  const lines = (Array.isArray(cf?.route?.directs) ? cf.route.directs : []).slice(-20).flatMap(d => (Array.isArray(d?.notOverflown) ? d
    .notOverflown : []).slice(0, 20).map(id => tt(TX.notOverflown, {
    id: String(id || '').slice(0, 40),
    to: String(d.to || '').slice(0, 11),
    t: d.at ? hhmmZ(d.at) : '—'
  }))).filter(Boolean);
  if (!lines.length) return;
  const path = 'remarks.observations',
    cur = String(M.get(S.m, path) || ''),
    add = lines.filter(l => !cur.includes(l));
  if (!add.length) return;
  M.set(S.m, path, [cur.trim(), ...add].filter(Boolean).join('\n'));
  S.sources[path] ||= tt(TX.current);
}
/** Mes derniers CR, à rouvrir pour modification. */
async function showRecent() {
  const box = S.body.querySelector('[data-recentlist]'),
    list = await recentReports();
  box.innerHTML = list.length ? list.map(({
    path,
    r
  }) => `<button type="button" class="f-item" data-open="${esc(path)}">${esc(r.metadata?.missionId || path)} · ${esc(r.metadata?.date || '')} · ${esc(r.aircraft?.[0]?.registration || '')} ${esc(r.family || '')}</button>`).join('') : `<p class="f-muted">${esc(tt(TX.noRecent))}</p>`;
}
/** Définition du champ d'un chemin : champs communs, champs des blocs de la famille, champs de ses collections
 *  (« chemin.<n>.champ »). */
function fieldOf(path) {
  if (path.startsWith(`${PREC}.`)) return precCol().fields.find(x => x.path === path.slice(PREC.length + 1).replace(/^\d+\./, ''));
  const blocks = FAMILIES[S.m.family]?.blocks || [];
  return Object.values(FIELDS).find(x => x.path === path) || blocks.flatMap(b => b.fields || []).find(x => x.path === path) || blocks
    .map(b => b.collection).filter(Boolean).map(c => path.startsWith(`${c.path}.`) && c.fields.find(x => x.path === path.slice(c.path.length +
      1).replace(/^\d+\./, ''))).find(Boolean);
}
/** SOG-0989 : la case « Atterrissage dur » sous les heures, décochée d'office ; sa note seulement une fois cochée. Ni l'une ni l'autre ne
 *  compte parmi les champs à remplir. */
function hardHtml() {
  const tl = S.m.timeline || {},
    on = tl.hardLanding === true;
  return `<label class="rp-hard"><input type="checkbox" data-hard${on ? ' checked' : ''}> ${esc(tt(TX.hard))}</label>${on ? `<div class="f-grid"><label class="f-field f-full"><span>${esc(tt(TX.hardNote))}</span><input data-hardnote maxlength="200" autocomplete="off" value="${esc(typeof tl.hardLandingNote === 'string' ? tl.hardLandingNote : '')}"></label></div>` : ''}`;
}
/** La case et sa note lues dans la mission : cochée, `timeline.hardLanding: true` (et la note si elle est écrite) ; décochée, ni l'une
 *  ni l'autre (rien d'écrit pour un atterrissage ordinaire). */
function hardInput(el) {
  const tl = S.m.timeline ||= {};
  if (el.dataset.hard !== undefined) {
    if (el.checked) tl.hardLanding = true;
    else {
      delete tl.hardLanding;
      delete tl.hardLandingNote;
    }
    saveDraft();
    render();
    return el.checked ? S.body.querySelector('[data-hardnote]')?.focus() : S.body.querySelector('[data-hard]')?.focus();
  }
  const t = el.value.replace(/\s+/g, ' ').trim().slice(0, 200);
  if (t) tl.hardLandingNote = t;
  else delete tl.hardLandingNote;
  saveDraft();
}
/** Valeur saisie d'un contrôle (nombre pour les champs numériques, majuscules pour les codes). */
function readControl(el) {
  const path = el.dataset.path;
  let v = el.value;
  if (el.classList.contains('rp-code')) v = v.toUpperCase();
  const fd = fieldOf(path);
  if (fd?.type === 'number' || /\.(patients|aircraft)$/.test(path)) v = M.num(v);
  return [path, v];
}
/** Saisie : la mission suit le champ, la source d'un champ retouché s'efface, brouillon et repères mis à jour. */
function onInput(e) {
  const el = e.target;
  if (el.matches?.('[data-measfile]')) return e.type === 'change' ? measureFiles([...el.files]) : undefined;
  if (!S.missionSeen && (el.dataset.family !== undefined || el.closest('.rp-step[data-s="1"]'))) {
    S.missionSeen = true;
    S.body.querySelector('.f-steps [data-todo]')?.removeAttribute('data-todo');
  }
  if (el.dataset.family !== undefined) {
    const fam = el.value;
    if (FAMILIES[fam] && fam !== S.m.family) {
      S.m.family = fam;
      S.m.series = MT.defaultSeriesOf(fam, FAMILIES[fam].series);
      saveDraft();
      render();
    }
    return;
  }
  if (el.dataset.hard !== undefined || el.dataset.hardnote !== undefined) return e.type === 'change' || el.dataset.hardnote !==
    undefined ? hardInput(el) : undefined;
  if (el.dataset.load && loadNow()) {
    S.m.load ||= {};
    // la charge : un entier de 0 à 999 999, vide sinon (rien d'inventé)
    const t = el.value.trim();
    if (/^\d{1,6}$/.test(t)) S.m.load[el.dataset.load] = +t;
    else delete S.m.load[el.dataset.load];
    return saveDraft();
  }
  if (!el.dataset.path) return;
  const [path, v] = readControl(el);
  const loadWas = path === 'series' ? loadNow()?.load || '' : '';
  M.set(S.m, path, v);
  // SOG-0516 : une distance corrigée rejuge le palier de sa ligne (P.tierOf : '' au-delà du dernier palier) ; le palier reste modifiable
  const dist = /^results\.precisionLandings\.(\d+)\.distNm$/.exec(path);
  if (dist && typeof v === 'number' && Number.isFinite(v)) {
    const tp = `${PREC}.${dist[1]}.tier`;
    M.set(S.m, tp, P.tierOf(v));
    delete S.sources[tp];
    const sel = S.body.querySelector(`select[data-path="${tp}"]`);
    if (sel) sel.value = M.get(S.m, tp);
  }
  if (path === 'series' && (loadNow()?.load || '') !== loadWas) queueMicrotask(() => S?.body &&
    render()); // la carte « Charge » suit la série
  delete S.sources[path];
  if (S.tzOrigin?.[path]) delete S.tzOrigin[path]; // heure d'un ancien CR retouchée : « saisi … locale » ne la décrit plus
  saveDraft();
  if (path === 'series' && e.type === 'change') return render();
  check();
  const done = progress();
  S.body.querySelectorAll('.f-steps button').forEach((b, i) => b.toggleAttribute('data-done', !!done[i]));
}
/** Gestes : pas, enregistrement, nouveau CR, vol en cours, collections, CR récent. */
async function onClick(e) {
  const b = e.target.closest('button');
  if (!b) return;
  if (b.dataset.step) {
    S.step = +b.dataset.step;
    if (S.step === 1 && !S.missionSeen) { // pas Mission ouvert : vu
      S.missionSeen = true;
      saveDraft(false);
    }
    renderBody(); // changement de pas : la page remonte en haut, exprès
    return scrollTo(0, 0);
  }
  if (b.dataset.open) return await discardOk() ? openReport(b.dataset.open) : undefined;
  const col = b.closest('[data-col]')?.dataset.col;
  switch (b.dataset.do) {
    case 'save':
      return save();
    case 'print':
      return printSheet();
    case 'savesite': {
      // l'onglet du site s'ouvre dans le geste même (sinon bloqué), puis le CR est enregistré
      if (otherAuthor()) return; // le CR d'un autre pilote : ni onglet du site, ni écriture
      const url = Site.recordUrl(S.ctx.airline || {}, Site.flightFields(S.m));
      if (!url) return S.ctx.notify(tt(TX.siteUnset), 'warn');
      window.open(url, '_blank', 'noopener');
      return save();
    }
    case 'measfile':
      return S.body.querySelector('[data-measfile]')?.click();
    case 'measoutput':
      return measureOutput();
    case 'measkeep':
      return keepMeasured(b.dataset.id);
    case 'measdrop':
      delete S.m.measured;
      saveDraft();
      return render();
    case 'copyfields': {
      const line = Site.copyLine(Site.flightFields(S.m));
      // presse-papiers, sinon copie à l'ancienne, sinon la ligne montrée sélectionnée sous le bouton : « copiez-la »
      const how = await copyText(line, {
        near: b
      });
      return how === 'shown' ? S.ctx.notify(tt(TX.copyManual), 'warn') : S.ctx.notify(tt(TX.copied, {
        l: line
      }), 'ok');
    }
    case 'new':
      if (!await discardOk()) return;
      return freshForm();
    case 'erase': {
      const s = S;
      return ER.erase({
        ctx: S.ctx,
        tt,
        path: S.path,
        dateOf: d => (fmtDateZ(`${d}T00:00:00Z`, S.ctx.lang()) || '').split(' ')[0],
        site: !!Site.recordPage(S.ctx.airline ||
        {}), // une adresse de site réglée : la phrase de l'inscription, qui n'est pas retirée
        reset: freshForm,
        alive: () => S === s
      });
    }
    case 'net':
      return askNetwork(b.dataset.net);
    case 'pick':
      return pickFlight(b.dataset.net, b.dataset.id);
    case 'simbrief': {
      const id = String(S.ctx.identity.simbrief || '').trim();
      if (!id) return S.ctx.notify(tt(TX.noId, {
        net: 'SimBrief'
      }), 'warn');
      try {
        return importResult({
          kind: 'fpl',
          fpl: await Fpl.fromSimbrief(id)
        }, 'SimBrief');
      } catch (err) {
        return netNotice(err, 'SimBrief');
      }
    }
    case 'analyse': {
      const text = S.body.querySelector('[data-paste]').value,
        r = T.analyse(text);
      if (['unknown', 'empty', 'vatsim-history'].includes(r.kind)) return S.ctx.notify(tt(TX.unknown), 'warn');
      return importResult(r, r.source || (r.kind === 'metar' ? 'METAR' : r.kind === 'fpl' ? 'FPL' : 'IVAO'));
    }
    case 'replace':
      return S.kept && importResult(S.kept.result, S.kept.source, true);
    case 'current': {
      const cf = S.current || {},
        a = cf.aircraft || {},
        r = cf.route || {};
      S.usedStarted = cf.started?.at || ''; // ce compte rendu est celui du vol démarré
      // SOG-0041 : la compagnie du vol (une autre que la courante) : ses familles, et l'en-tête le dit
      S.flightCo = await flightAirline(cf);
      if (!S) return;
      await loadCategories();
      if (!S) return;
      airlineLine();
      takeCategory(cf.missionCategory); // SOG-0041 : la charge que demande la catégorie de sa mission
      takeTheme(cf); // SOG-0202 T2 : le thème et le sous-thème du vol
      notOverflown(cf);
      // SOG-0516 : les posés de précision du vol, recalculés du carnet de sa mission ; seulement dans une liste vide (rien d'écrasé)
      const prec = (M.get(S.m, PREC) || []).length ? [] : await precisionOf(cf);
      if (!S) return;
      const precVals = Object.fromEntries(prec.flatMap((x, i) => [
        [`${PREC}.${i}.tier`, x.tier],
        [`${PREC}.${i}.distNm`, x.distNm]
      ]));
      return fill({
        ...precVals,
        'aircraft.0.registration': a.registration,
        'aircraft.0.type': a.type,
        'aircraft.0.callsign': a.callsign,
        'navigation.dep': r.dep,
        'navigation.arr': r.arr,
        'navigation.altn': r.altn,
        'navigation.distanceNm': r.distanceNm,
        'navigation.altitude': cf.level?.ft ? formatLevel(cf.level.ft) : '',
        // heure de départ du carburant (UTC, comme toutes les heures du CR) et carburant bloc du devis
        'timeline.engineStart': cf.started?.at ? hhmmZ(cf.started.at) : '',
        'fuel.unit': cf.quote?.block > 0 ? cf.quote.unit : '',
        'fuel.start': cf.quote?.block > 0 ? cf.quote.block : ''
      }, tt(TX.current), {
        ...Object.fromEntries(Object.keys(precVals).map(k => [k, tt(TX.srcBook)])),
        'timeline.engineStart': tt(TX.srcStarted),
        'fuel.unit': tt(TX.srcQuote),
        'fuel.start': tt(TX.srcQuote)
      });
    }
    case 'add': {
      const def = col === 'crew' ? crewCol() : col === PREC ? precCol() : (FAMILIES[S.m.family]?.blocks || []).map(x => x.collection)
        .find(c =>
          c?.path === col);
      const list = M.get(S.m, col) || [];
      list.push(def.empty());
      M.set(S.m, col, list);
      saveDraft();
      return render();
    }
    case 'del': {
      const list = M.get(S.m, col) || [];
      list.splice(+b.dataset.i, 1);
      M.set(S.m, col, list);
      saveDraft();
      return render();
    }
  }
}

export async function mount(el, ctx) {
  S = {
    el,
    ctx,
    step: 0,
    sources: {},
    path: null
  };
  el.innerHTML = `<style>${STYLE}</style><h1>${esc(tt(TX.title))}</h1><p class="rp-airline" data-crairline></p><div data-body></div>`;
  // titre : sur un téléphone l'en-tête du cadre porte celui du module (ctx.titled) ; le h1 reste alors pour les lecteurs
  // d'écran seulement (f-sr), et suit « frame-titled » (frame/INTEGRATION.md § 6)
  S.srTitle = () => el.querySelector(':scope > h1')?.classList.toggle('f-sr', !!ctx.titled);
  S.srTitle();
  window.addEventListener('frame-titled', S.srTitle);
  S.body = el.querySelector('[data-body]');
  // « ? » de l'en-tête : le chapitre au paragraphe du pas affiché (les trois pas côte à côte sur un module large : « Trois pas »)
  ctx.helpAnchor?.(() => S?.body?.querySelector('.f-steps')?.offsetParent ? `report-step-${S.step + 1}` : 'report-steps');
  // l'écran quitté pendant l'ouverture (unmount : S nul) ou rouvert (S est l'instance suivante) : après CHAQUE attente, cette ouverture s'arrête
  const me = S,
    gone = () => S !== me;
  const d = await ctx.data.get(DRAFT);
  if (gone()) return;
  if (d?.mission?.family && FAMILIES[d.mission.family]) {
    S.m = precClean(toZ(M.fillDefaults(d.mission, M.emptyMission(d.mission.family)))); // SOG-0516 : ses posés relus bornés
    S.missionSeen = d.missionSeen !== false; // brouillon d'avant ce repère : tenu pour vu
    // le brouillon voyage dans une sauvegarde (une entrée non fiable, Sécurisation, 30 déc.) : son chemin n'est repris que s'il est celui d'un
    // compte rendu (crOpenPath), jamais un fichier de pilot/ ni d'ailleurs
    S.path = crOpenPath(d.path) || null;
    S.sources = d.sources || {};
    S.dirty = true; // un brouillon repris est de la saisie non enregistrée
    if (S.path) { // le brouillon d'un CR enregistré : ce CR tenu ouvert dès maintenant, et son auteur (un autre pilote ne le réécrit pas)
      const doc = await holdReport(S.path, typeof d.print === 'string' ? d.print : undefined);
      if (gone()) return doc.stop();
      S.held = doc.value ? doc : (doc.stop(), null);
      S.by = String((typeof doc.value?.by === 'string' && doc.value.by) || (typeof doc.value?.metadata?.reportedBy === 'string' && doc
        .value.metadata
        .reportedBy) || '');
      if (!doc.value) S.path = null;
    }
    ctx.notify(tt(TX.draft, {
      d: fmtDateZ(d.at, ctx.lang())
    }), 'info');
    // le CR du brouillon supprimé ailleurs entre-temps : dit, comme les deux autres chemins (le relais, 30 déc.) — sans quoi « Enregistrer »
    // le recréerait sans que personne l'ait choisi ; la saisie reste, sans chemin
    if (crOpenPath(d.path) && !S.path) ctx.notify(tt(TX.gone), 'warn');
  } else {
    const fam = (await ctx.data.get(PREFS))?.family;
    if (gone()) return;
    S.m = freshMission(FAMILIES[fam] ? fam : 'HEMS');
    S.missionSeen = false;
  }
  // le champ de terrain commun (frame/lib/ad_field.js) sur les six champs ; la valeur d'un champ qui n'est pas à l'écran : le compte rendu
  const s = S;
  S.AD = createAdField({
    ctx,
    body: () => S === s ? s.body : null,
    gone: () => S !== s,
    keys: AD_KEYS(),
    value: k => String(M.get(s.m, Object.values(FIELDS).find(fd => fd.ad === k).path) ?? ''),
    idPrefix: 'rp-sug'
  });
  S.body.addEventListener('input', onInput);
  S.body.addEventListener('change', onInput);
  // après le compte rendu, qui a pris la valeur : la ligne du nom et la liste des terrains proposés
  S.body.addEventListener('input', e => S === s && s.AD.onInput(e));
  S.body.addEventListener('keydown', e => S === s && s.AD.onKey(e)); // liste ouverte : ↑ ↓ Entrée Échap sont à elle
  S.body.addEventListener('focusout', e => S === s && s.AD.onFocusOut(e));
  S.body.addEventListener('focusin', e => S === s && adListUnder(e.target)); // la liste du pas se pose sous LE champ qui a le focus
  for (const type of ['pointerdown', 'mousedown']) S.body.addEventListener(type, e => S === s && s.AD.onPointerDown(e));
  S.body.addEventListener('click', e => S === s && s.AD.onClick(e));
  S.body.addEventListener('click', onClick);
  // compagnie lue en fond par le cadre (frame INTEGRATION § 6) : arrivée ou changée après le montage, la barre
  // d'enregistrement (« Enregistrer et inscrire sur le site ») est redessinée
  S.onAirline = () => S?.body && loadCategories().then(() => S?.body && (render(), airlineLine()));
  window.addEventListener('frame-airline', S.onAirline);
  measureStatus(S); // « Mesures » : le dossier Output du poste, s'il est réglé (§ 10.37 A étape 3)
  if (S.path) {
    const saved = savedOf(await ctx.data.get(S.path).catch(() => null)); // un brouillon d'un CR enregistré : sa compagnie
    if (gone()) return;
    S.saved = saved;
  }
  await loadCategories(); // les catégories de la compagnie que dit l'en-tête (la charge, SOG-0041)
  if (gone()) return;
  airlineLine();
  // plan de vol : appels par ctx.net ; types d'appareil par aerodb (modèle, voilure tournante)
  const ac = ctx.aerodb?.aircraft ? await ctx.aerodb.aircraft().catch(() => null) : null;
  if (gone()) return;
  Fpl.configure({
    getJson,
    aircraft: {
      find: () => null,
      canonicalPrefix: x => String(x ?? '').trim().toUpperCase(),
      lookupType: code => {
        const r = ac?.record?.(code);
        return r ? {
          model: r.model || r.name || '',
          category: /^H/.test(String(r.description || r.desc || '')) ? 'rotary' : 'fixed',
          tdesig: r.tdesig || code
        } : null;
      },
      operatorOfDesignator: () => ''
    }
  });
  render();
  gateCheck(); // le brouillon repris d'un CR enregistré
  await takeHandoff();
  if (gone()) return;
  propose();
}

export function unmount() {
  if (!S) return;
  S.ctx.workAirline?.(''); // l'en-tête ne dit plus la compagnie de ce compte rendu
  window.removeEventListener('frame-titled', S.srTitle);
  window.removeEventListener('frame-airline', S.onAirline);
  S.AD?.stop(); // le champ de terrain quitte l'abonnement à la base
  S.held?.stop(); // le CR tenu ouvert n'est plus suivi
  // un brouillon en attente part quand même (son minuteur garde l'état)
  S.body = null;
  S = null;
}
