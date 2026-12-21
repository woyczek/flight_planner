/* La CAUSE d'une lecture de PDF qui n'est pas prête, et le GESTE qui la lève : UNE fonction, quatre langues (SOG-0843, l'ergonome, 14 déc. 2026).
   Code pur : ni DOM, ni réseau, ni stockage. Lu par la Carte (la ligne de cause d'une VAC qui ne se superpose pas) et par l'atlas des sources (l'aperçu d'une page) ;
   le lanceur ne donne JAMAIS un texte, seulement un CODE d'une liste fermée (tools/pdf_guard.py cause_of ; l'aperçu : tools/source_atlas.py), la phrase est écrite ICI.
   Deux causes — la lecture est absente, trop ancienne — disent le même geste : lancer le script d'installation sur le poste du lanceur ; trop récente : mettre la suite à jour. Le nom d'une
   bibliothèque (« pypdfium2 »…) n'est jamais dit au pilote. Un code qui n'est pas de la liste est « raison inconnue », jamais un texte recopié.
   Rangs : [fr, en, de, es], comme les textes du cadre (t(row)). */

/** Les trois causes d'une lecture de PDF non prête : le code que `pdf/status` donne (`cause`). */
export const CAUSES = ['absent', 'old', 'new'];

const CAUSE = {
  absent: ['La lecture des PDF n’est pas installée sur ce lanceur.', 'PDF reading is not installed on this launcher.',
    'Das PDF-Lesen ist auf diesem Starter nicht installiert.',
    'La lectura de PDF no está instalada en este lanzador.'
  ],
  old: ['La lecture des PDF de ce lanceur est trop ancienne.', 'The PDF reading of this launcher is too old.',
    'Das PDF-Lesen dieses Starters ist zu alt.',
    'La lectura de PDF de este lanzador es demasiado antigua.'
  ],
  new: [
    'La lecture des PDF de ce lanceur est trop récente pour la suite : mettez la suite à jour. Si elle est à jour, cette version n’est pas encore vérifiée.',
    'The PDF reading of this launcher is too recent for the suite: update the suite. If it is up to date, this version is not verified yet.',
    'Das PDF-Lesen dieses Starters ist für die Suite zu neu: die Suite aktualisieren. Ist sie aktuell, so ist diese Version noch nicht geprüft.',
    'La lectura de PDF de este lanzador es demasiado reciente para la suite: actualice la suite. Si está al día, esta versión todavía no está verificada.'
  ]
};

/** Le geste, le même pour « absente » et « trop ancienne ». « Trop récente » n'en a pas : le script remettrait la version trop récente (un site de paquets partagé ne se
 *  redescend pas : Sécurisation) ; sa phrase dit elle-même de mettre la suite à jour (l'ergonome, 14 déc. 2026). */
const GESTURE = ['Sur le poste du lanceur, lancez installer_bibliotheques.cmd, dans le dossier de la suite, puis relancez le lanceur.',
  'On the launcher’s workstation, run installer_bibliotheques.cmd, in the suite folder, then restart the launcher.',
  'Auf dem Rechner des Starters installer_bibliotheques.cmd im Suite-Ordner ausführen, dann den Starter neu starten.',
  'En el equipo del lanzador, ejecute installer_bibliotheques.cmd, en la carpeta de la suite, y reinicie el lanzador.'
];

/** Les raisons d'un aperçu impossible HORS des trois causes : un code fermé, une phrase fixe (jamais le texte d'un enfant). */
const REASON = {
  unreadable: ['PDF illisible, ou mémoire insuffisante', 'unreadable PDF, or not enough memory', 'PDF unlesbar oder zu wenig Speicher',
    'PDF ilegible, o memoria insuficiente'
  ],
  timeout: ['lecture trop longue', 'reading took too long', 'Lesen dauerte zu lange', 'lectura demasiado larga'],
  output: ['réponse du lecteur refusée', 'answer of the reader refused', 'Antwort des Lesers abgelehnt',
    'respuesta del lector rechazada'
  ],
  path: ['fichier refusé', 'file refused', 'Datei abgelehnt', 'archivo rechazado'],
  unknown: ['raison inconnue', 'unknown reason', 'Grund unbekannt', 'motivo desconocido']
};
// le disque du poste refuse l'écriture (le code `disk` du lanceur) : la raison courte « VAC LFXA : lecture échouée, écriture impossible sur ce poste. » ; « Réessayer » RESTE offert (l'obstacle peut être passager) ;
// la phrase longue de ce code est celle du jobFail du module (une seule source par phrase)
REASON.disk = ['écriture impossible sur ce poste', 'cannot write on this computer', 'Schreiben auf diesem Rechner nicht möglich',
  'escritura imposible en este equipo'
];
// le fichier des lectures de ce poste (pages.json, local-sources.json) refusé : UNE raison pour les deux codes du lanceur, et jamais « Réessayer » (NO_RETRY) : rien n'a été effacé, il est gardé à côté
const KEPT = ['fichier des lectures de ce poste refusé, rien n’a été effacé',
  'the readings file of this computer was refused, nothing was erased',
  'Datei der Lesungen dieses Rechners abgelehnt, nichts wurde gelöscht',
  'archivo de las lecturas de este equipo rechazado, no se ha borrado nada'
];
REASON['chart-file-kept'] = KEPT;
REASON['manifest-refused'] = KEPT;

// une page de carte écartée parce que son contenu est refusé (le code `refused-data` d'AeroDB, `setAside` de chart_pages.accept) : la raison courte de la ligne de la carte (« lecture échouée, données refusées »)
// et la longue, la seconde ligne (reasonLong) ; « Réessayer » est offert (la relecture remplace les pages : pas dans NO_RETRY)
REASON['refused-data'] = ['données refusées', 'data refused', 'Daten abgelehnt', 'datos rechazados'];
// le dossier des cartes de ce poste ne se liste pas (`source-unreadable` d'AeroDB : une panne du poste, aucune carte accusée) :
// la raison courte du travail ; « Réessayer » RESTE offert (la relance de « Cartes du poste » EST l'essai : pas dans NO_RETRY) ;
// jamais le chemin du dossier ; pas de phrase longue
REASON['source-unreadable'] = ['dossier des cartes inaccessible sur ce poste', 'charts folder not accessible on this workstation',
  'Kartenordner auf diesem Rechner nicht zugänglich',
  'carpeta de cartas inaccesible en este equipo'
];
const LONG = {
  'refused-data': ['Données de lecture refusées par la suite.', 'Reading data refused by the suite.',
    'Lesedaten von der Suite abgelehnt.', 'Datos de lectura rechazados por la suite.'
  ]
};

/** La phrase longue d'une raison, en rang [fr, en, de, es], ou null quand la raison n'en a pas (la ligne courte suffit). */
export const reasonLong = code => own(LONG, code) ? [...LONG[code]] : null;

/** Les raisons qu'un nouvel essai ne lève pas : pas de « Réessayer » pour elles (le fichier refusé est gardé à côté, c'est à signaler). */
export const NO_RETRY = ['chart-file-kept', 'manifest-refused'];
const IMPOSSIBLE = ['Aperçu impossible :', 'Preview not possible:', 'Vorschau nicht möglich:', 'Vista previa imposible:'];

const own = (table, key) => typeof key === 'string' && Object.prototype.hasOwnProperty.call(table, key) ? table[key] : null;

/** La cause et, sauf « trop récente », son geste, pour un code de CAUSES ; null pour tout autre code (la ligne n'est alors pas dite). */
export function pdfCause(code) {
  const c = own(CAUSE, code);
  return !c ? null : code === 'new' ? [...c] : c.map((w, i) => `${w} ${GESTURE[i]}`);
}

/** La raison d'un échec de lecture, en rang [fr, en, de, es], d'après un code fermé de REASON ; « raison inconnue » pour tout autre (jamais le texte d'un enfant). */
export const reasonWords = code => [...(own(REASON, code) || REASON.unknown)];

/** Ce que dit l'aperçu d'une page quand il n'est pas possible : les trois causes disent ce que dit pdfCause ; toute autre raison : « Aperçu impossible : » et la phrase fixe de son code,
 *  « raison inconnue » pour un code qui n'est pas de la liste. */
export function previewReason(code) {
  return pdfCause(code) || IMPOSSIBLE.map((w, i) => `${w} ${(own(REASON, code) || REASON.unknown)[i]}.`);
}
