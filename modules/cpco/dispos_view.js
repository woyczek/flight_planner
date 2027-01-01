// V3 cpco — la vue « Mes disponibilités » (SOG-0826, lot L1 ; maquette v3 validée par l'ergonome le 04/12, affectation_0826_maquette.html) :
// ma semaine en UTC, ses plages par jour, « Ajouter une plage » (une feuille : groupe, catégorie, jours, de, à, toute la journée),
// toucher une plage pour la modifier ou la supprimer (aussitôt, notification avec « Annuler »), « Comme la semaine dernière » sur une
// semaine vide quand la précédente ne l'est pas. 390 px d'abord (une liste par jour) ; à partir de 760 px de large, la semaine en sept
// colonnes : une frise à la souris (strip_view.js), la liste de chaque jour avec « + plage » au doigt.
//
// Écrit : disponibilites/<MON trigramme>/<semaine>.json (dispos.js weekPath) — jamais le fichier d'un autre —, où une indisponibilité est
// sans motif, et le motif dans device/availability/ (dispos.js splitReasons : cet appareil seulement, jamais synchronisé) ; sans trigramme,
// rien ne s'écrit et la phrase renvoie aux Réglages. Une plage qui passe dimanche minuit : sa suite s'écrit dans la semaine suivante.
// Lit : les semaines de ce pilote (la semaine montrée et les quatre d'avant : « Comme la semaine dernière » et les catégories les plus
// employées), config/disponibilites.json (les catégories de la compagnie). Tout texte d'un fichier passe par esc.
import * as D from './dispos.js';
import {
  createStrip,
  STRIP_STYLE
} from './strip_view.js'; // à partir de 760 px de large et à la souris : la semaine en frise (SOG-1017)
import {
  writeGesture,
  restartWeek
} from './gesture.js'; // un geste ne touche que sa plage, sur la semaine telle qu'elle est
import {
  TX as FTX
} from './free.js'; // le mot de la journée entière : celui du contrat de « libre » (la Semaine, « Affecter » de Missions)
import {
  triOf
} from '../../frame/lib/mission.js'; // le trigramme : la règle de la V3
import {
  fmtZ
} from '../../frame/lib/time.js'; // les heures de la suite : « 18:30Z »
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne change ni le défilement ni ce que l'on tape (frame/INTEGRATION.md § 6)
import {
  NOTE_BAD,
  isBroken
} from './register.js'; // la clé commune des notes « fichier illisible »
import '../../frame/lib/esc.js'; // l'échappement HTML du cadre (FrameEsc), une seule définition

/** Échappe un texte pour du HTML. */
const esc = globalThis.FrameEsc;

const DAY = 864e5,
  CONFIG = 'config/disponibilites.json',
  NOTE = 'cpco-dispos', // la clé des notes de cet écran : une note chasse la précédente
  // la note d'un geste de la frise s'efface seule : elle couvre le soir du samedi et du dimanche, où tombe le geste suivant
  STRIP_NOTE_MS = 12e3;

/** Les textes de l'écran, [fr, en, de, es]. */
export const TX = {
  heading: ['Mes disponibilités', 'My availability', 'Meine Verfügbarkeit', 'Mi disponibilidad'],
  said: [
    'Vos disponibilités sont lues par tous les pilotes de la compagnie. Le motif d’une indisponibilité reste sur cet appareil.',
    'Your availability can be read by every pilot of the airline. The reason for an unavailability stays on this device.',
    'Ihre Verfügbarkeiten können alle Piloten der Gesellschaft lesen. Der Grund einer Nichtverfügbarkeit bleibt auf diesem Gerät.',
    'Todos los pilotos de la compañía pueden leer su disponibilidad. El motivo de una indisponibilidad se queda en este dispositivo.'
  ],
  weekTitle: ['Semaine {n}', 'Week {n}', 'Woche {n}', 'Semana {n}'],
  weekSpan: ['du {a} au {b} (UTC)', 'from {a} to {b} (UTC)', 'vom {a} bis {b} (UTC)', 'del {a} al {b} (UTC)'],
  prevWeek: ['Semaine précédente', 'Previous week', 'Vorige Woche', 'Semana anterior'],
  nextWeek: ['Semaine suivante', 'Next week', 'Nächste Woche', 'Semana siguiente'],
  thisWeek: ['Cette semaine', 'This week', 'Diese Woche', 'Esta semana'],
  empty: ['Rien de déclaré cette semaine.', 'Nothing declared this week.', 'Diese Woche nichts angegeben.',
    'Nada declarado esta semana.'
  ],
  copyPrev: ['Comme la semaine dernière', 'Same as last week', 'Wie letzte Woche', 'Como la semana pasada'],
  add: ['Ajouter une plage', 'Add a slot', 'Zeitfenster hinzufügen', 'Añadir una franja'],
  addDay: ['+ plage', '+ slot', '+ Zeitfenster', '+ franja'],
  addOn: ['Ajouter une plage le {d}', 'Add a slot on {d}', 'Zeitfenster am {d} hinzufügen', 'Añadir una franja el {d}'],
  noTri: ['Aucun trigramme sur cet appareil : vos disponibilités se rangent sous lui (Réglages, Mon profil).',
    'No trigram on this device: your availability is kept under it (Settings, My profile).',
    'Kein Trigramm auf diesem Gerät: Ihre Verfügbarkeit wird darunter abgelegt (Einstellungen, Mein Profil).',
    'Ningún trigrama en este dispositivo: su disponibilidad se guarda bajo él (Ajustes, Mi perfil).'
  ],
  writeFail: ['Écriture refusée : vos disponibilités n’ont pas été enregistrées.', 'Write refused: your availability was not saved.',
    'Schreiben abgelehnt: Ihre Verfügbarkeit wurde nicht gespeichert.', 'Escritura rechazada: su disponibilidad no se ha guardado.'
  ],
  badWeek: ['Le fichier de cette semaine est illisible : rien n’a été écrit.',
    'The file of this week is unreadable: nothing was written.',
    'Die Datei dieser Woche ist unlesbar: Nichts wurde geschrieben.', 'El archivo de esta semana es ilegible: no se ha escrito nada.'
  ],
  // ma semaine ne se lit pas : la ligne qui reste, et le seul geste qui en sort (l'ergonome, 30/12)
  weekUnread: ['Le fichier de cette semaine est illisible.', 'The file of this week is unreadable.',
    'Die Datei dieser Woche ist unlesbar.',
    'El archivo de esta semana es ilegible.'
  ],
  restart: ['Recommencer cette semaine à vide', 'Start this week again, empty', 'Diese Woche leer neu beginnen',
    'Empezar esta semana de cero'
  ],
  restartAsk: ['Recommencer la semaine {n} à vide ? Les plages déjà déclarées cette semaine seront à refaire.',
    'Start week {n} again, empty? The slots already declared this week will have to be entered again.',
    'Woche {n} leer neu beginnen? Die für diese Woche bereits angegebenen Zeitfenster müssen neu eingegeben werden.',
    '¿Empezar la semana {n} de cero? Habrá que volver a declarar las franjas ya declaradas esta semana.'
  ],
  restartOk: ['Recommencer à vide', 'Start again, empty', 'Leer neu beginnen', 'Empezar de cero'],
  weekChanged: ['Le fichier de cette semaine a changé entre-temps : rien n’a été écrit.',
    'The file of this week has changed in the meantime: nothing was written.',
    'Die Datei dieser Woche hat sich inzwischen geändert: Nichts wurde geschrieben.',
    'El archivo de esta semana ha cambiado entretanto: no se ha escrito nada.'
  ],
  gone: ['Cette plage n’existe plus : elle a été modifiée sur un autre appareil.',
    'This slot no longer exists: it was changed on another device.',
    'Dieses Zeitfenster existiert nicht mehr: Es wurde auf einem anderen Gerät geändert.',
    'Esta franja ya no existe: se modificó en otro dispositivo.'
  ],
  removed: ['Plage supprimée : {d}, {h}, {c}.', 'Slot removed: {d}, {h}, {c}.', 'Zeitfenster entfernt: {d}, {h}, {c}.',
    'Franja eliminada: {d}, {h}, {c}.'
  ],
  copied: ['{n} plage(s) reprise(s) de la semaine {w}.', '{n} slot(s) copied from week {w}.', '{n} Zeitfenster aus Woche {w} übernommen.',
    '{n} franja(s) copiada(s) de la semana {w}.'
  ],
  spill: ['La fin de la plage, après dimanche minuit, est écrite dans la semaine {w}.',
    'The end of the slot, after Sunday midnight, is written in week {w}.',
    'Das Ende des Zeitfensters nach Sonntag Mitternacht steht in Woche {w}.',
    'El final de la franja, después de la medianoche del domingo, se escribe en la semana {w}.'
  ],
  undo: ['Annuler', 'Undo', 'Rückgängig', 'Deshacer'],
  sheetEdit: ['Modifier la plage', 'Edit the slot', 'Zeitfenster bearbeiten', 'Editar la franja'],
  group: ['Groupe', 'Group', 'Gruppe', 'Grupo'],
  category: ['Catégorie', 'Category', 'Kategorie', 'Categoría'],
  days: ['Jours', 'Days', 'Tage', 'Días'],
  from: ['De (UTC)', 'From (UTC)', 'Von (UTC)', 'Desde (UTC)'],
  to: ['À (UTC)', 'To (UTC)', 'Bis (UTC)', 'Hasta (UTC)'],
  nextDay: ['le lendemain', 'next day', 'am Folgetag', 'al día siguiente'],
  whole: ['Toute la journée', 'All day', 'Ganztägig', 'Todo el día'],
  cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
  addBtn: ['Ajouter', 'Add', 'Hinzufügen', 'Añadir'],
  save: ['Enregistrer', 'Save', 'Speichern', 'Guardar'],
  remove: ['Supprimer cette plage', 'Remove this slot', 'Dieses Zeitfenster entfernen', 'Eliminar esta franja'],
  replacesOn: ['Remplace {d}, {h} de « {c} ».', 'Replaces {d}, {h} of “{c}”.', 'Ersetzt {d}, {h} von „{c}“.',
    'Sustituye {d}, {h} de «{c}».'
  ],
  replacesN: ['Remplace {n} plages.', 'Replaces {n} slots.', 'Ersetzt {n} Zeitfenster.', 'Sustituye {n} franjas.'],
  joinedWith: ['Réunie avec {o} : une seule plage, {h}.', 'Merged with {o}: a single slot, {h}.',
    'Mit {o} zusammengefasst: ein einziges Zeitfenster, {h}.', 'Unida a {o}: una sola franja, {h}.'
  ],
  // les notes d'un geste de la frise
  added: ['Plage ajoutée : {d}, {h}, {c}.', 'Slot added: {d}, {h}, {c}.', 'Zeitfenster hinzugefügt: {d}, {h}, {c}.',
    'Franja añadida: {d}, {h}, {c}.'
  ],
  addedOn: ['Plage ajoutée sur {n} jours : {h}, {c}.', 'Slot added on {n} days: {h}, {c}.',
    'Zeitfenster an {n} Tagen hinzugefügt: {h}, {c}.', 'Franja añadida en {n} días: {h}, {c}.'
  ],
  changed: ['Plage modifiée : {d}, {h}, {c}.', 'Slot changed: {d}, {h}, {c}.', 'Zeitfenster geändert: {d}, {h}, {c}.',
    'Franja modificada: {d}, {h}, {c}.'
  ],
  joined: ['Plages réunies : {d}, {h}, {c}.', 'Slots merged: {d}, {h}, {c}.', 'Zeitfenster zusammengefasst: {d}, {h}, {c}.',
    'Franjas unidas: {d}, {h}, {c}.'
  ],
  replaces: ['Remplace {h} de « {c} ».', 'Replaces {h} of “{c}”.', 'Ersetzt {h} von „{c}“.', 'Sustituye {h} de «{c}».'],
  noDay: ['Choisissez au moins un jour.', 'Choose at least one day.', 'Wählen Sie mindestens einen Tag.', 'Elija al menos un día.'],
  dayWord: FTX.whole, // « journée », « all day », « ganztägig », « todo el día » : une seule définition, dans free.js
  wholeTo: ['journées jusqu’au {d}', 'all day until {d}', 'ganztägig bis {d}', 'días enteros hasta el {d}'],
  dayDate: ['{w} {d}', '{w} {d}', '{w} {d}.', '{w} {d}'],
  dayDateMonth: ['{w} {d} {m}', '{w} {d} {m}', '{w} {d}. {m}', '{w} {d} {m}'],
  // les jours, lundi d'abord : en tête de ligne, dans une phrase, en deux lettres (les boutons de la feuille)
  dayHead: [
    ['Lun.', 'Mon', 'Mo.', 'Lun.'],
    ['Mar.', 'Tue', 'Di.', 'Mar.'],
    ['Mer.', 'Wed', 'Mi.', 'Mié.'],
    ['Jeu.', 'Thu', 'Do.', 'Jue.'],
    ['Ven.', 'Fri', 'Fr.', 'Vie.'],
    ['Sam.', 'Sat', 'Sa.', 'Sáb.'],
    ['Dim.', 'Sun', 'So.', 'Dom.']
  ],
  dayInline: [
    ['lun.', 'Mon', 'Mo.', 'lun.'],
    ['mar.', 'Tue', 'Di.', 'mar.'],
    ['mer.', 'Wed', 'Mi.', 'mié.'],
    ['jeu.', 'Thu', 'Do.', 'jue.'],
    ['ven.', 'Fri', 'Fr.', 'vie.'],
    ['sam.', 'Sat', 'Sa.', 'sáb.'],
    ['dim.', 'Sun', 'So.', 'dom.']
  ],
  dayTwo: [
    ['Lu', 'Mo', 'Mo', 'Lu'],
    ['Ma', 'Tu', 'Di', 'Ma'],
    ['Me', 'We', 'Mi', 'Mi'],
    ['Je', 'Th', 'Do', 'Ju'],
    ['Ve', 'Fr', 'Fr', 'Vi'],
    ['Sa', 'Sa', 'Sa', 'Sá'],
    ['Di', 'Su', 'So', 'Do']
  ],
  months: [
    ['janv.', 'Jan', 'Jan.', 'ene.'],
    ['févr.', 'Feb', 'Feb.', 'feb.'],
    ['mars', 'Mar', 'März', 'mar.'],
    ['avr.', 'Apr', 'Apr.', 'abr.'],
    ['mai', 'May', 'Mai', 'may.'],
    ['juin', 'Jun', 'Juni', 'jun.'],
    ['juil.', 'Jul', 'Juli', 'jul.'],
    ['août', 'Aug', 'Aug.', 'ago.'],
    ['sept.', 'Sep', 'Sept.', 'sept.'],
    ['oct.', 'Oct', 'Okt.', 'oct.'],
    ['nov.', 'Nov', 'Nov.', 'nov.'],
    ['déc.', 'Dec', 'Dez.', 'dic.']
  ]
};

/** Le style de l'écran, porté par le module (jamais une feuille globale) : les jetons du design, des cibles de 44 px, la couleur de
 *  chaque groupe par un jeton (--cp-c). La semaine en sept colonnes à partir de 760 px de large (requête de conteneur : un volet de la
 *  vue double compte sa propre largeur). */
const STYLE = `
.cp{container-type:inline-size;margin-bottom:var(--sog-gap,12px)}
.cp-in{display:flex;flex-direction:column;gap:var(--sog-gap,12px)}
.cp h2{margin:0;font-size:var(--sog-h2,1.1rem)}
.cp-top{display:flex;flex-direction:column;gap:8px}
.cp-week{display:flex;align-items:center;gap:8px;background:var(--sog-surface);border:1px solid var(--sog-border);border-radius:var(--sog-radius);padding:6px}
.cp-week button{min-width:44px;min-height:44px}
.cp-w{flex:1;text-align:center;font-weight:700}
.cp-w small{display:block;font-weight:400;color:var(--sog-muted)}
.cp-acts{display:flex;flex-direction:column;gap:8px}
.cp-acts button,.cp-today,.cp-restart{min-height:44px}
.cp-msg{margin:0;color:var(--sog-muted)}
.cp-days{display:flex;flex-direction:column;background:var(--sog-surface);border:1px solid var(--sog-border);border-radius:var(--sog-radius)}
.cp[data-empty] .cp-days{display:none}
.cp-day{display:flex;gap:10px;padding:8px 12px;align-items:flex-start}
.cp-day+.cp-day{border-top:1px solid var(--sog-border)}
.cp-d{width:56px;flex:none;font-weight:700;padding-top:10px}
.cp-d small{display:block;font-weight:400;color:var(--sog-muted)}
.cp-r{flex:1;display:flex;flex-direction:column;gap:6px;min-width:0}
.cp-none{color:var(--sog-muted);padding-top:10px}
.cp-days .cp-rg{display:flex;align-items:center;gap:8px;min-height:44px;width:100%;text-align:left;border:1px solid var(--sog-border);border-left:4px solid var(--cp-c,var(--sog-ok));border-radius:var(--sog-radius-s);padding:6px 8px;background:var(--sog-surface);color:inherit;font:inherit}
.cp-days .cp-rg[data-g=indispo]{background:var(--sog-surface-2)}
.cp-days .cp-rg b{white-space:nowrap}
.cp-addday{display:none}
@container (min-width:760px){
 .cp-in{flex-direction:row;flex-wrap:wrap;align-items:center}
 .cp-in>h2,.cp-msg{flex-basis:100%}
 .cp-top{flex-direction:row;align-items:center;order:1}
 .cp-week{width:420px}
 .cp-acts{flex-direction:row;order:2}
 .cp-msg,.cp-restart{order:3}
 .cp-msg[data-said]{order:0}
 .cp-days{flex-basis:100%;order:4}
 .cp[data-empty] .cp-days{display:grid}
 .cp-days{display:grid;grid-template-columns:repeat(7,1fr);gap:8px;background:none;border:0}
 .cp-day{flex-direction:column;gap:6px;padding:8px;min-height:320px;background:var(--sog-surface);border:1px solid var(--sog-border);border-radius:var(--sog-radius)}
 .cp-day+.cp-day{border-top:1px solid var(--sog-border)}
 .cp-d{width:auto;padding-top:0}
 .cp-d small{display:inline;margin-left:4px}
 .cp-r{width:100%}
 .cp-none{padding-top:0}
 .cp-days .cp-rg{flex-direction:column;align-items:flex-start;gap:0}
 .cp-addday{display:block;margin-top:auto;width:100%;min-height:44px;border:1px dashed var(--sog-border);background:none;color:var(--sog-link,var(--sog-accent))}
}
.cp-shade{position:fixed;inset:0;background:var(--sog-veil);z-index:15}
.cp-sheet{position:fixed;left:0;right:0;bottom:0;z-index:16;background:var(--sog-surface);color:var(--sog-fg);box-shadow:var(--sog-shadow-up,var(--sog-shadow));border-radius:var(--sog-radius) var(--sog-radius) 0 0;padding:14px 14px 18px;display:flex;flex-direction:column;gap:10px;max-height:calc(100dvh - 24px);overflow:auto}
@media (min-width:760px){.cp-sheet{left:50%;right:auto;bottom:auto;top:50%;transform:translate(-50%,-50%);width:min(480px,calc(100vw - 32px));border-radius:var(--sog-radius)}}
.cp-sheet h3{margin:0}
.cp-lbl{font-size:.85em;color:var(--sog-muted);margin-bottom:4px}
.cp-seg{display:grid;grid-template-columns:repeat(4,1fr);border:1px solid var(--sog-border);border-radius:var(--sog-radius-s);overflow:hidden}
.cp-seg button{min-height:44px;border:0;border-left:1px solid var(--sog-border);border-radius:0;padding:4px 2px;font-size:.85em}
.cp-seg button:first-child{border-left:0}
.cp-seg button[aria-pressed=true],.cp-dow button[aria-pressed=true]{background:var(--sog-accent);color:var(--sog-accent-ink,#fff);font-weight:700}
.cp-opts{display:flex;flex-direction:column;border:1px solid var(--sog-border);border-radius:var(--sog-radius-s)}
.cp-opts label{display:flex;gap:8px;align-items:center;min-height:44px;padding:0 10px}
.cp-opts label+label{border-top:1px solid var(--sog-border)}
.cp-dow{display:grid;grid-template-columns:repeat(7,1fr);gap:4px}
.cp-dow button{min-height:44px;padding:0}
.cp-hours{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.cp-hours select{width:100%;min-height:44px}
.cp-hours small{color:var(--sog-muted)}
.cp-chk{display:flex;gap:8px;align-items:center;min-height:44px}
.cp-over{margin:0;color:var(--sog-warn)}
.cp-btns{display:flex;flex-wrap:wrap;gap:8px}
.cp-btns button{flex:1;min-height:44px}
.cp-btns [data-do=remove]{flex-basis:100%;color:var(--sog-err);border-color:var(--sog-err)}
${STRIP_STYLE}`;

/** La vue « Mes disponibilités » montée dans el : { start(), stop() } ; start lit puis dessine, stop arrête l'observateur et les écouteurs.
 *  title : le titre du module ([fr, en, de, es], celui de meta.js), le h1 de la page. */
export function createDisposView(el, ctx, {
  title
} = {}) {
  const s = {
    alive: true,
    me: triOf(ctx.identity?.trigram),
    today: D.isoWeek(Date.now()),
    week: D.isoWeek(Date.now()),
    cats: D.DEFAULT_CATEGORIES,
    docs: new Map(), // semaine → document lu (non fiable), mes motifs remis (readMine)
    bad: new Map(), // semaine → le texte illisible de son fichier : ni vide, ni absent
    sheet: null, // la feuille ouverte : { mode, range, item, group, cat, days, from, to, whole, warn }
    writing: Promise.resolve(), // les gestes de la frise s'écrivent l'un après l'autre
    stopWatch: null
  };
  const t = (row, v) => ctx.t(row, v),
    li = () => Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(t(['fr', 'en', 'de', 'es']))); // l'indice de la langue de l'écran

  /** Le contexte des opérations de dispos.js pour une semaine (maintenant : l'heure de l'écriture). */
  const opsOf = week => ({
    tri: s.me,
    week,
    now: Date.now(),
    cats: s.cats
  });

  /** La semaine relue (modèle de dispos.js), une semaine vide si rien n'est lisible ; doc : un autre document que celui gardé. */
  function model(week, doc = s.docs.get(week)) {
    return D.readWeek(doc, {
      tri: s.me,
      week,
      cats: s.cats,
      mine: true
    }) || {
      pilot: s.me,
      week,
      ranges: [],
      keep: {},
      dropped: 0
    };
  }

  /** Ma semaine telle que je l'ai écrite, { doc, bad } : le fichier partagé et les motifs que cet appareil garde ; bad : son texte, s'il est
   *  illisible. */
  async function readMine(week) {
    const get = p => Promise.resolve().then(() => ctx.data.get(p)).catch(() => null),
      env = Promise.resolve().then(() => ctx.data.read(D.weekPath(s.me, week))).catch(() => null),
      [mine, reasons] = await Promise.all([env, get(D.reasonsPath(s.me, week))]);
    return {
      doc: D.joinReasons(mine?.value ?? null, reasons, opsOf(week)),
      bad: isBroken(mine) ? mine.text : null
    };
  }

  /** Lit les catégories de la compagnie, puis la semaine montrée et les quatre d'avant (rien sans trigramme). */
  async function load() {
    const cfg = await Promise.resolve().then(() => ctx.data.get(CONFIG)).catch(() => null);
    if (!s.alive) return;
    s.cats = D.categoriesOf(cfg);
    if (!s.me) return;
    const weeks = [0, -1, -2, -3, -4].map(n => D.shiftWeek(s.week, n)).filter(Boolean);
    const got = await Promise.all(weeks.map(readMine));
    if (!s.alive) return;
    weeks.forEach((w, i) => {
      s.docs.set(w, got[i].doc);
      if (got[i].bad === null) s.bad.delete(w);
      else s.bad.set(w, got[i].bad);
    });
  }

  // ---------------------------------------------------------------- les mots d'une date, d'une heure, d'une plage

  /** Le jour de la semaine (0 lundi … 6 dimanche) d'un instant UTC. */
  const dow = ms => (new Date(ms).getUTCDay() + 6) % 7;
  /** « lun. 21 » (avec le mois : « lun. 21 déc. »), dans la langue de l'écran. */
  const dayText = (ms, month = false) => t(month ? TX.dayDateMonth : TX.dayDate, {
    w: TX.dayInline[dow(ms)][li()],
    d: new Date(ms).getUTCDate(),
    m: TX.months[new Date(ms).getUTCMonth()][li()]
  });
  /** L'heure UTC d'un texte « AAAA-MM-JJTHH:MM » : « 18:30Z » (fmtZ de la suite, sur l'instant UTC). */
  const z = text => fmtZ(D.minuteOf(text));
  /** Le libellé d'une catégorie dans la langue de l'écran (un identifiant inconnu : lui-même). */
  const catText = id => {
    const c = D.catById(s.cats, id);
    return c ? c.label[li()] || c.label[0] : String(id);
  };
  /** Les heures d'une plage telle que l'écran la dit (voir dispos.js daysOf) : « 19:00–22:00Z », « 22:00Z → dim. 01:30Z »,
   *  « journée », « journées jusqu'au sam. 26 ». */
  function hoursOf(it) {
    if (it.kind === 'whole') return t(TX.dayWord);
    if (it.kind === 'wholeTo') return t(TX.wholeTo, {
      d: dayText(it.endDay)
    });
    const e = D.minuteOf(it.end),
      end = it.kind === 'range' && e % DAY === 0 ? '24:00Z' : z(it.end);
    if (it.kind === 'cross') return `${z(it.start)} → ${TX.dayInline[dow(it.endDay)][li()]} ${z(it.end)}`;
    return `${z(it.start).slice(0, 5)}–${end}`;
  }
  /** Les heures d'un morceau { start, end } (« 19:30–20:00Z »), pour la phrase « Remplace ». */
  const pieceText = p => `${z(p.start).slice(0, 5)}–${D.minuteOf(p.end) % DAY === 0 ? '24:00Z' : z(p.end)}`;

  /** Une plage ({ start, end, cat }) dans les mots de l'écran : son jour, ses heures, sa catégorie. */
  function itemOf(r) {
    const it = D.daysOf({
      week: D.isoWeek(D.minuteOf(r.start)),
      ranges: [r]
    }).flatMap(d => d.items)[0];
    return {
      day: dayText(D.minuteOf(r.start)),
      hours: hoursOf(it),
      until: z(r.end),
      cat: catText(r.cat),
      short: D.shortLabel(D.catById(s.cats, r.cat), li())
    };
  }
  /** Ce qu'une pose remplace (layRanges over) : chaque morceau, avec son jour quand le geste en touche plusieurs ; au-delà de deux, leur nombre. */
  const overWords = (over, several) => over.length > 2 ? [t(TX.replacesN, {
    n: over.length
  })] : over.map(p => t(several ? TX.replacesOn : TX.replaces, {
    d: dayText(D.minuteOf(p.start)),
    h: pieceText(p),
    c: catText(p.cat)
  }));

  const strip = createStrip(el, {
    t,
    li,
    cats: () => s.cats,
    week: () => s.week,
    item: itemOf,
    pen: () => penOf(),
    preview(ranges, held) {
      const ops = opsOf(s.week),
        doc = s.docs.get(s.week),
        lay = D.layRanges(held ? D.removeRange(doc, ops, held) : doc, ops, ranges);
      return {
        model: model(s.week, lay.doc),
        placed: lay.placed
      };
    },
    place: (ranges, held) => void place(ranges, held),
    openAt: (day, min, cat) => openAdd(day, {
      from: min,
      to: (min + 180) % 1440,
      cat
    })
  });

  // ---------------------------------------------------------------- le dessin

  /** Le bandeau de la semaine : « ‹ », « Semaine 52 / du lun. 21 au dim. 27 déc. (UTC) », « › ». */
  function weekHtml() {
    const mon = D.weekStart(s.week),
      sun = mon + 6 * DAY,
      other = new Date(mon).getUTCMonth() !== new Date(sun).getUTCMonth();
    return `<div class="cp-week"><button type="button" data-do="prev" aria-label="${esc(t(TX.prevWeek))}" title="${esc(t(TX.prevWeek))}">‹</button>
      <span class="cp-w" data-week="${esc(s.week)}">${esc(t(TX.weekTitle, { n: String(+s.week.slice(6)) }))}<small>${esc(t(TX.weekSpan, {
        a: dayText(mon, other),
        b: dayText(sun, true)
      }))}</small></span><button type="button" data-do="next" aria-label="${esc(t(TX.nextWeek))}" title="${esc(t(TX.nextWeek))}">›</button></div>`;
  }

  /** Les sept jours et leurs plages (chaque plage : un bouton qui ouvre sa feuille). */
  function daysHtml(m, bad) {
    return `<div class="cp-days" data-days>${D.daysOf(m).map((d, i) => `<div class="cp-day" data-day="${i}">
      <span class="cp-d">${esc(TX.dayHead[i][li()])}<small>${new Date(d.day).getUTCDate()}</small></span>
      <div class="cp-r">${d.items.length ? d.items.map(it => {
        const c = D.catById(s.cats, it.cat),
          g = D.groupById(c?.group);
        return `<button type="button" class="cp-rg" data-do="item" data-i="${it.index}" data-g="${esc(g?.id || '')}" style="--cp-c:${g ? g.color : 'var(--sog-muted)'}"><b>${esc(hoursOf(it))}</b> <span>${esc(catText(it.cat))}</span></button>`;
      }).join('') : '<span class="cp-none">—</span>'}</div>
      ${bad ? '' : `<button type="button" class="cp-addday" data-do="add" data-day="${i}" aria-label="${esc(t(TX.addOn, { d: dayText(d.day, true) }))}">${esc(t(TX.addDay))}</button>`}</div>`).join('')}</div>`;
  }

  /** L'écran entier : le titre, qui lit ces disponibilités (dit avant tout geste qui écrit), la semaine, la phrase et les gestes, les
   *  jours, la feuille ouverte. */
  function html() {
    const m = model(s.week),
      empty = !m.ranges.length,
      prev = model(D.shiftWeek(s.week, -1)),
      bad = !!s.me && s.bad.has(s
        .week), // illisible : ni « Rien de déclaré », ni ajout (il serait refusé), ni « Comme la semaine dernière »
      canCopy = !!s.me && !bad && empty && prev.ranges.length >
      0; // « Comme la semaine dernière » : semaine vide ET précédente non vide, sinon pas dessiné
    const acts = !s.me ? `<p class="cp-msg" data-notri>${esc(t(TX.noTri))}</p>` :
      bad ? '' : `<div class="cp-acts">${canCopy ? `<button type="button" class="primary" data-do="copy">${esc(t(TX.copyPrev))}</button>` : ''}
        <button type="button"${canCopy ? '' : ' class="primary"'} data-do="add">${esc(t(TX.add))}</button></div>`;
    // l'ordre du document est celui du téléphone (la semaine, la phrase, les jours, les gestes) ; à partir de 760 px les gestes passent à
    // côté de la semaine (order, la maquette 1280)
    return `<style>${STYLE}</style><h1${ctx.titled ? ' class="f-sr"' : ''}>${esc(t(title))}</h1>
      <section class="cp"${empty ? ' data-empty' : ''} data-view="dispos"><div class="cp-in"><h2>${esc(t(TX.heading))}</h2>
      <p class="cp-msg" data-said>${esc(t(TX.said))}</p>
      <div class="cp-top">${weekHtml()}${s.week !== s.today ? `<button type="button" class="cp-today" data-do="today">${esc(t(TX.thisWeek))}</button>` : ''}</div>
      ${bad ? `<p class="cp-msg" data-unread>${esc(t(TX.weekUnread))}</p><button type="button" class="cp-restart" data-do="restart">${esc(t(TX.restart))}</button>` : empty ? `<p class="cp-msg" data-empty-msg>${esc(t(TX.empty))}</p>` : ''}${s.me && !bad && strip.wide() ? strip.html(m, D.daysOf(m).map((d, i) => ({ name: TX.dayHead[i][li()], date: new Date(d.day).getUTCDate() }))) : daysHtml(m, bad)}${acts}</div></section>${s.sheet ? sheetHtml() : ''}`;
  }

  /** Dessine l'écran (défilement et champ en cours gardés). */
  function draw() {
    if (!s.alive) return;
    keepScroll(el, () => {
      el.innerHTML = html();
    });
    syncSheet();
  }

  // ---------------------------------------------------------------- la feuille « Ajouter une plage » / « Modifier la plage »

  /** Les catégories proposées pour un groupe : les deux plus employées par ce pilote en tête, puis l'ordre de la compagnie ; une
   *  catégorie retirée n'est proposée que si c'est celle de la plage modifiée. */
  function catsOf(group) {
    const used = D.mostUsed([0, -1, -2, -3, -4].map(n => model(D.shiftWeek(s.week, n))), s.cats, 2),
      keep = s.sheet?.mode === 'edit' ? s.sheet.orig : '',
      list = s.cats.filter(c => c.group === group && (!c.retired || c.id === keep));
    return [...list.filter(c => used.includes(c.id)).sort((a, b) => used.indexOf(a.id) - used.indexOf(b.id)), ...list.filter(c => !used
      .includes(c.id))];
  }

  /** Les options d'une heure, au pas de 30 min (et la valeur donnée si elle n'y est pas : une plage lue à 19:45). */
  function hourOptions(value) {
    const list = Array.from({
      length: 48
    }, (_, i) => i * 30);
    if (!list.includes(value)) list.push(value), list.sort((a, b) => a - b);
    return list.map(v => `<option value="${v}"${v === value ? ' selected' : ''}>${String(Math.floor(v / 60)).padStart(2, '0')}:${String(v % 60).padStart(2, '0')}</option>`).join('');
  }

  /** Les plages que la feuille demande, une par jour choisi ({ start, end, cat }). */
  function sheetRanges() {
    const f = s.sheet,
      mon = D.weekStart(s.week);
    return [...f.days].sort((a, b) => a - b).map(d => D.rangeOfDay(mon + d * DAY, f.from, f.to, f.cat, f.whole)).filter(Boolean);
  }

  /** Le document de la semaine sur lequel la feuille pose ses plages : en modification, sans la plage modifiée. */
  function sheetBase() {
    const doc = s.docs.get(s.week);
    return s.sheet.mode === 'edit' ? D.removeRange(doc, opsOf(s.week), s.sheet.range) || doc : doc;
  }

  /** Ce que les plages demandées deviendraient : « Réunie avec 18:00–20:00Z : une seule plage, 18:00–22:00Z. », « Remplace 19:30–20:00Z de
   *  « Disponible défense ». » */
  function overText() {
    const lay = D.layRanges(sheetBase(), opsOf(s.week), sheetRanges()),
      several = s.sheet.days.size > 1,
      on = r => several ? `${itemOf(r).day}, ` : '';
    if (!lay) return '';
    return [...lay.joined.slice(0, 2).map(j => t(TX.joinedWith, {
      o: j.with.map(r => on(r) + itemOf(r).hours).join(', '),
      h: itemOf(j.into).hours
    })), ...(lay.joined.length > 2 ? ['…'] : []), ...overWords(lay.over, several)].join(' ');
  }

  /** La feuille : groupe, catégorie, jours, de, à, toute la journée, puis les boutons (en modification : « Supprimer cette plage »). */
  function sheetHtml() {
    const f = s.sheet,
      edit = f.mode === 'edit',
      title = edit ? TX.sheetEdit : TX.add,
      next = !f.whole && f.to <= f.from;
    return `<div class="cp-shade" data-do="cancel"></div><div class="cp-sheet" role="dialog" aria-modal="true" aria-labelledby="cpSheetT" data-sheet="${f.mode}">
      <h3 id="cpSheetT" tabindex="-1">${esc(t(title))}</h3>
      <div><div class="cp-lbl">${esc(t(TX.group))}</div><div class="cp-seg" role="group">${D.GROUPS.map(g =>
        `<button type="button" data-do="grp" data-g="${g.id}" aria-pressed="${f.group === g.id}">${esc(g.label[li()])}</button>`).join('')}</div></div>
      <div><div class="cp-lbl" id="cpCatL">${esc(t(TX.category))}</div><div class="cp-opts" role="radiogroup" aria-labelledby="cpCatL">${catsOf(f.group).map(c =>
        `<label><input type="radio" name="cpcat" data-k="cat" value="${esc(c.id)}"${c.id === f.cat ? ' checked' : ''}> ${esc(c.label[li()] || c.label[0])}</label>`).join('')}</div></div>
      <div><div class="cp-lbl">${esc(t(TX.days))}</div><div class="cp-dow" role="group">${TX.dayTwo.map((row, i) =>
        `<button type="button" data-do="dow" data-d="${i}" aria-pressed="${f.days.has(i)}" aria-label="${esc(TX.dayHead[i][li()])}">${esc(row[li()])}</button>`).join('')}</div></div>
      <div class="cp-hours"><label><span class="cp-lbl">${esc(t(TX.from))}</span><select data-k="from"${f.whole ? ' disabled' : ''}>${hourOptions(f.from)}</select></label>
        <label><span class="cp-lbl">${esc(t(TX.to))}</span><select data-k="to"${f.whole ? ' disabled' : ''}>${hourOptions(f.to)}</select>${next ? `<small data-nextday>${esc(t(TX.nextDay))}</small>` : ''}</label></div>
      <label class="cp-chk"><input type="checkbox" data-k="whole"${f.whole ? ' checked' : ''}> ${esc(t(TX.whole))}</label>
      <p class="cp-over" data-over aria-live="polite">${esc(f.warn || overText())}</p>
      <div class="cp-btns">${edit ? `<button type="button" data-do="remove">${esc(t(TX.remove))}</button>` : ''}<button type="button" data-do="cancel">${esc(t(TX.cancel))}</button>
        <button type="button" class="primary" data-do="save">${esc(t(edit ? TX.save : TX.addBtn))}</button></div></div>`;
  }

  /** Après un dessin, la feuille ouverte à l'instant prend le focus (son titre) ; ensuite il reste où il est. */
  function syncSheet() {
    if (s.sheet?.focus) {
      s.sheet.focus = false;
      el.querySelector('#cpSheetT')?.focus();
    }
  }

  /** La catégorie d'office : la première du groupe de la plus employée. */
  function penOf() {
    const used = D.mostUsed([0, -1, -2, -3, -4].map(n => model(D.shiftWeek(s.week, n))), s.cats, 1);
    return catsOf(D.catById(s.cats, used[0])?.group || 'dispo')[0]?.id || '';
  }

  /** Ouvre la feuille d'ajout (jour donné, sinon aujourd'hui dans la semaine courante, sinon lundi) sur la catégorie d'office ; given : l'heure et la
   *  catégorie d'un clic dans la frise ({ from, to, cat }). */
  function openAdd(day, given = {}) {
    const cat = given.cat || penOf(),
      group = D.catById(s.cats, cat)?.group || 'dispo',
      d = Number.isInteger(day) ? day : s.week === s.today ? dow(Date.now()) : 0;
    s.sheet = {
      mode: 'add',
      group,
      cat,
      orig: '',
      days: new Set([d]),
      from: given.from ?? 19 * 60,
      to: given.to ?? 22 * 60,
      whole: false,
      warn: '',
      focus: true
    };
    draw();
  }

  /** Ouvre la feuille de modification d'une plage (remplie : son groupe, sa catégorie, son jour, ses heures). */
  function openEdit(index) {
    const m = model(s.week),
      r = m.ranges[index];
    if (!r) return;
    const a = D.minuteOf(r.start),
      b = D.minuteOf(r.end),
      day = a - a % DAY,
      c = D.catById(s.cats, r.cat);
    s.sheet = {
      mode: 'edit',
      range: r, // LA plage : ses heures et sa catégorie ; son rang change quand une autre arrive
      item: D.daysOf(m).flatMap(d => d.items).find(x => x.index === index), // ses heures telles que l'écran les dit
      group: c?.group || 'dispo',
      cat: r.cat,
      orig: r.cat,
      days: new Set([dow(a)]),
      from: (a - day) / 6e4,
      to: (b - (b - b % DAY)) / 6e4 % 1440,
      whole: a === day && b - a === DAY,
      warn: '',
      focus: true
    };
    draw();
  }

  /** Ferme la feuille. */
  function closeSheet() {
    s.sheet = null;
    draw();
  }

  // ---------------------------------------------------------------- les écritures

  /** Écrit UN geste dans la semaine de MON trigramme (gesture.js) : change(doc, ops) rend la semaine à écrire, held est la plage qu'il remplace
   *  ou supprime. Une plage disparue et une écriture en échec sont dites (notification flottante). Rend le résultat de writeGesture. */
  async function write(week, change, held) {
    const ops = opsOf(week),
      r = await writeGesture(ctx.data, ops, doc => change(doc, ops), held);
    if (r.doc !== undefined) s.docs.set(week, r.doc);
    if (r.gone) ctx.notify(t(TX.gone), 'warn');
    if (r.unreadable) ctx.notify(t(TX.badWeek), 'err', NOTE_BAD);
    if (r.error) {
      console.warn('cpco: écriture refusée', week, r.error);
      ctx.notify(t(TX.writeFail), 'err');
    }
    return r;
  }

  /** Une note de geste avec « Annuler » (le mécanisme commun des notes du cadre : at 'gesture') ; ms : elle s'efface seule après ce délai. */
  function undoNote(text, run, ms) {
    ctx.notify(text, 'ok', {
      key: NOTE,
      at: 'gesture',
      ms,
      action: {
        label: t(TX.undo),
        run: () => s.alive && run()
      }
    });
  }

  /** « Enregistrer » / « Ajouter » de la feuille : les plages des jours choisis posées sur la semaine (ce qu'elles recouvrent est
   *  remplacé), la suite d'une plage qui passe dimanche minuit dans la semaine suivante. */
  async function save() {
    const f = s.sheet,
      list = sheetRanges();
    if (!list.length) {
      f.warn = t(TX.noDay);
      return draw();
    }
    const week = s.week,
      spills = list.map(r => D.spillOf(r, week)).filter(Boolean),
      add = ranges => (doc, ops) => D.layRanges(doc, ops, ranges).doc;
    s.sheet = null;
    const done = await write(week, add(list), f.mode === 'edit' ? f.range : null);
    if (!s.alive) return;
    if (!done.ok) {
      // la saisie n'est jamais perdue : la feuille revient telle quelle ; la plage qu'elle modifiait n'existe plus, elle devient un ajout
      if (!s.sheet && s.week === week) s.sheet = done.gone ? {
        ...f,
        mode: 'add'
      } : f;
      return draw();
    }
    if (spills.length) {
      const next = D.shiftWeek(week, 1);
      if ((await write(next, add(spills))).ok) ctx.notify(t(TX.spill, {
        w: next
      }), 'info');
    }
    draw();
  }

  /** Un geste de la frise lâché : ses plages posées aussitôt à l'écran, puis écrites (held : la plage déplacée ou étirée) ; la note dit ce qui a été
   *  posé, réuni, remplacé, et « Annuler » le défait. */
  async function place(ranges, held) {
    const week = s.week,
      ops = opsOf(week),
      doc = s.docs.get(week);
    let lay = D.layRanges(held ? D.removeRange(doc, ops, held) : doc, ops, ranges);
    if (!held && !lay.made.length) return draw(); // tirée dans une plage de la même catégorie : elle y est déjà, rien à écrire
    s.docs.set(week, lay.doc);
    draw();
    const run = s.writing.then(() => write(week, (d, o) => (lay = D.layRanges(d, o, ranges)).doc, held));
    s.writing = run.catch(() => {});
    const done = await run;
    if (!s.alive) return;
    if (!done.ok) await load(); // rien n'est écrit : la semaine telle qu'elle est
    draw();
    if (!done.ok) return;
    const several = ranges.length > 1,
      w = itemOf(several ? ranges[0] : lay.placed[0]),
      what = several ? TX.addedOn : lay.joined.length ? TX.joined : held ? TX.changed : TX.added;
    undoNote([t(what, {
      n: ranges.length,
      d: w.day,
      h: w.hours,
      c: w.cat
    }), ...overWords(lay.over, several)].join(' '), async () => {
      await write(week, (d, o) => D.giveBack(d, o, {
        made: lay.made,
        was: held ? [held, ...lay.was] : lay.was
      }));
      draw();
    }, STRIP_NOTE_MS);
  }

  /** « Supprimer cette plage » : aussitôt, puis la note nommée avec « Annuler », qui la remet. */
  async function remove() {
    const week = s.week,
      {
        range: r,
        item: it
      } = s.sheet;
    s.sheet = null;
    const done = await write(week, doc => doc, r);
    if (!s.alive) return;
    draw();
    if (!done.ok) return;
    undoNote(t(TX.removed, {
      d: dayText(D.minuteOf(r.start)),
      h: hoursOf(it),
      c: catText(r.cat)
    }), async () => {
      await write(week, (doc, ops) => D.putBack(doc, ops, [r]));
      draw();
    });
  }

  /** « Comme la semaine dernière » : toutes les plages de la semaine précédente, écrites aussitôt ; la note dit combien et offre
   *  « Annuler » (ces plages-là repartent, jamais ce qui est arrivé depuis). */
  async function copy() {
    const week = s.week,
      prevWeek = D.shiftWeek(week, -1),
      prev = s.docs.get(prevWeek),
      placed = D.previousRanges(prev, opsOf(week));
    if (!placed.length) return draw();
    const done = await write(week, (doc, ops) => D.copyPrevious(prev, ops, doc));
    if (!s.alive) return;
    draw();
    if (!done.ok) return;
    undoNote(t(TX.copied, {
      n: placed.length,
      w: String(+prevWeek.slice(6))
    }), async () => {
      await write(week, (doc, ops) => D.takeBack(doc, ops, placed));
      draw();
    });
  }

  /** « Recommencer cette semaine à vide » : ma semaine illisible, après la question qui dit la perte ; le texte montré, et lui seul, est remplacé. */
  async function restart() {
    const week = s.week,
      text = s.bad.get(week);
    if (text === undefined || !await ctx.ask(t(TX.restartAsk, {
        n: String(+week.slice(6))
      }), {
        ok: t(TX.restartOk),
        danger: true
      }) || !s.alive) return;
    const r = await restartWeek(ctx.data, opsOf(week), text);
    if (r.changed) ctx.notify(t(TX.weekChanged), 'warn', NOTE_BAD);
    if (r.error) {
      console.warn('cpco: écriture refusée', week, r.error);
      ctx.notify(t(TX.writeFail), 'err', NOTE_BAD);
    }
    if (r.ok) ctx.dismissNote?.(NOTE_BAD.key); // « illisible » n'est plus vrai
    await load();
    draw();
  }

  /** Change de semaine (n : -1, +1 ; 0 : la semaine courante), relit, redessine. */
  async function go(n) {
    s.week = n ? D.shiftWeek(s.week, n) || s.week : s.today;
    s.sheet = null;
    await load();
    draw();
  }

  // ---------------------------------------------------------------- les gestes

  /** Les clics de l'écran (un seul écouteur). */
  function onClick(e) {
    if (strip.clicked(e)) return;
    const b = e.target.closest('[data-do]');
    if (!b || !el.contains(b)) return;
    const what = b.dataset.do,
      f = s.sheet;
    if (what === 'prev') return void go(-1);
    if (what === 'next') return void go(1);
    if (what === 'today') return void go(0);
    if (what === 'copy') return void copy();
    if (what === 'restart') return void restart();
    if (what === 'add') return openAdd(b.dataset.day === undefined ? null : +b.dataset.day);
    if (what === 'item') return openEdit(+b.dataset.i);
    if (!f) return;
    if (what === 'cancel') return closeSheet();
    if (what === 'save') return void save();
    if (what === 'remove') return void remove();
    if (what === 'grp' && f.group !== b.dataset.g) {
      f.group = b.dataset.g;
      f.cat = catsOf(f.group)[0]?.id || '';
    } else if (what === 'dow') {
      const d = +b.dataset.d;
      if (f.mode === 'edit') f.days = new Set([d]);
      else if (f.days.has(d)) f.days.delete(d);
      else f.days.add(d);
    }
    f.warn = '';
    draw();
  }

  /** Les champs de la feuille (catégorie, de, à, toute la journée). */
  function onChange(e) {
    const f = s.sheet,
      k = e.target.dataset?.k;
    if (!f || !k) return;
    if (k === 'cat') f.cat = e.target.value;
    if (k === 'from') f.from = +e.target.value;
    if (k === 'to') f.to = +e.target.value;
    if (k === 'whole') f.whole = e.target.checked;
    f.warn = '';
    draw();
  }

  /** Échap ferme la feuille. */
  function onKey(e) {
    if (e.key === 'Escape' && s.sheet) closeSheet();
  }

  /** Le titre suit l'en-tête du téléphone (ctx.titled). */
  const onTitled = () => el.querySelector(':scope > h1')?.classList.toggle('f-sr', !!ctx.titled);

  return {
    /** Lit, dessine, puis suit les écritures de ce pilote (un autre appareil, un autre onglet). */
    async start() {
      el.addEventListener('click', onClick);
      el.addEventListener('change', onChange);
      el.addEventListener('keydown', onKey);
      window.addEventListener('frame-titled', onTitled);
      await load();
      if (!s.alive) return;
      strip.start(draw);
      draw();
      if (s.me) s.stopWatch = ctx.data.watch(`disponibilites/${s.me}/`, async () => {
        await load();
        draw();
      });
      const watchCfg = ctx.data.watch(CONFIG, async () => {
        await load();
        draw();
      });
      const stopMine = s.stopWatch;
      s.stopWatch = () => {
        stopMine?.();
        watchCfg?.();
      };
    },
    /** Arrête tout ; un mount encore en cours n'écrit plus rien. */
    stop() {
      s.alive = false;
      strip.stop();
      s.stopWatch?.();
      s.stopWatch = null;
      el.removeEventListener('click', onClick);
      el.removeEventListener('change', onChange);
      el.removeEventListener('keydown', onKey);
      window.removeEventListener('frame-titled', onTitled);
    }
  };
}
