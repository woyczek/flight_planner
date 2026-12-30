// V3 data — textes du bloc « Différentiel avec X-Plane » (carte X-Plane de Données) : [fr, en, de, es] (CLAUDE.md : quatre langues, à l'écriture).
// Aucun texte ne porte un chemin de ce poste : le fichier est nommé, son dossier est dit par son nom relatif aux données (« local/xplane »).
const NO = ['Différentiel non écrit — ', 'Differential not written — ', 'Unterschied nicht geschrieben — ', 'Diferencial no escrito — '];
const why = (...cause) => NO.map((p, i) => p + cause[i]);
export const TXD = {
  title: ['Différentiel avec X-Plane', 'Differential with X-Plane', 'Unterschied zu X-Plane', 'Diferencial con X-Plane'],
  what: [
    'Compare les voies de la base officielle avec le réseau X-Plane déjà lu : sens ou niveaux absents de la base, contradictions. Écrit un fichier texte sur ce poste, rien n’est envoyé.',
    'Compares the airways of the official base with the X-Plane network already read: directions or levels missing from the base, and contradictions. Writes one text file on this workstation; nothing is sent.',
    'Vergleicht die Luftstraßen der offiziellen Basis mit dem bereits gelesenen X-Plane-Netz: in der Basis fehlende Richtungen oder Höhen und Widersprüche. Schreibt eine Textdatei auf diesem Rechner; es wird nichts gesendet.',
    'Compara las aerovías de la base oficial con la red de X-Plane ya leída: sentidos o niveles ausentes de la base y contradicciones. Escribe un archivo de texto en este puesto; no se envía nada.'
  ],
  write: ['Écrire le différentiel', 'Write the differential', 'Unterschied schreiben', 'Escribir el diferencial'],
  open: ['Ouvrir le dossier des données', 'Open the data folder', 'Datenordner öffnen', 'Abrir la carpeta de datos'],
  running: ['Écriture du différentiel…', 'Writing the differential…', 'Unterschied wird geschrieben…', 'Escribiendo el diferencial…'],
  // pourquoi le bouton est grisé : une phrase écrite à côté (« griser = toujours une raison écrite »)
  blocked: {
    folder: ['Indiquez d’abord le dossier d’X-Plane ci-dessus.', 'Set the X-Plane folder above first.',
      'Legen Sie zuerst oben den X-Plane-Ordner fest.',
      'Indique primero arriba la carpeta de X-Plane.'
    ],
    tick: ['Cochez d’abord l’usage personnel d’X-Plane.', 'Tick personal use of X-Plane first.',
      'Kreuzen Sie zuerst die persönliche Nutzung von X-Plane an.',
      'Marque primero el uso personal de X-Plane.'
    ],
    net: ['Le réseau X-Plane n’est pas encore lu : « Enregistrer » le lit.', 'The X-Plane network is not read yet: “Save” reads it.',
      'Das X-Plane-Netz ist noch nicht gelesen: „Speichern“ liest es.', 'La red de X-Plane aún no se ha leído: «Guardar» la lee.'
    ]
  },
  done: ['Écrit : {n} ligne(s) dans « {f} », dossier « local/xplane » des données du poste.',
    'Written: {n} line(s) in “{f}”, folder “local/xplane” of the workstation data.',
    'Geschrieben: {n} Zeile(n) in „{f}“, Ordner „local/xplane“ der Daten dieses Rechners.',
    'Escrito: {n} línea(s) en «{f}», carpeta «local/xplane» de los datos del puesto.'
  ],
  counts: ['Sens absent : {a} · sens contraire : {b} · niveaux absents : {c} · niveaux contraires : {d}',
    'Direction missing: {a} · direction conflict: {b} · levels missing: {c} · levels conflict: {d}',
    'Richtung fehlt: {a} · Richtung widersprüchlich: {b} · Höhen fehlen: {c} · Höhen widersprüchlich: {d}',
    'Sentido ausente: {a} · sentido contrario: {b} · niveles ausentes: {c} · niveles contrarios: {d}'
  ],
  truncated: ['Le fichier est borné : toutes les lignes n’y sont pas.', 'The file is bounded: not every line is in it.',
    'Die Datei ist begrenzt: nicht alle Zeilen sind darin.', 'El archivo está acotado: no están todas las líneas.'
  ],
  ignored: ['{k} tronçon(s) officiel(s) illisible(s) écarté(s) : le fichier est incomplet, ce n’est pas « aucun écart ».',
    '{k} official leg(s) set aside as unreadable: the file is incomplete, this is not “no gap”.',
    '{k} amtliche(s) Teilstück(e) als unlesbar übergangen: Die Datei ist unvollständig, das heißt nicht „keine Abweichung“.',
    '{k} tramo(s) oficial(es) ilegible(s) descartado(s): el archivo está incompleto, no significa «ninguna diferencia».'
  ],
  folderFail: ['Le dossier des données n’a pas pu être ouvert.', 'The data folder could not be opened.',
    'Der Datenordner konnte nicht geöffnet werden.',
    'No se pudo abrir la carpeta de datos.'
  ],
  // la phrase fermée de chaque code de refus du verbe (hors liste : « refused »)
  reason: {
    'not-personal': why('cochez d’abord l’usage personnel', 'tick personal use first', 'kreuzen Sie zuerst die persönliche Nutzung an',
      'marque primero el uso personal'),
    'not-configured': why('dossier non configuré', 'folder not configured', 'Ordner nicht eingerichtet', 'carpeta no configurada'),
    missing: why('dossier introuvable', 'folder not found', 'Ordner nicht gefunden', 'carpeta no encontrada'),
    'not-xplane': why('ce n’est pas un dossier X-Plane', 'this is not an X-Plane folder', 'das ist kein X-Plane-Ordner',
      'no es una carpeta de X-Plane'),
    refused: why('demande refusée', 'request refused', 'Anfrage abgelehnt', 'solicitud rechazada'),
    'no-network': why('le réseau X-Plane n’est pas lu : « Enregistrer » le lit', 'the X-Plane network is not read: “Save” reads it',
      'das X-Plane-Netz ist nicht gelesen: „Speichern“ liest es', 'la red de X-Plane no se ha leído: «Guardar» la lee'),
    'no-zones': why('aucune zone de la base à comparer', 'no zone of the base to compare', 'keine Zone der Basis zum Vergleichen',
      'ninguna zona de la base que comparar'),
    unreadable: why('un fichier de la base ou du réseau n’a pas la forme attendue',
      'a file of the base or of the network does not have the expected form',
      'eine Datei der Basis oder des Netzes hat nicht die erwartete Form',
      'un archivo de la base o de la red no tiene la forma esperada'),
    'write-failed': why('écriture impossible sur ce poste', 'cannot write on this workstation',
      'Schreiben auf diesem Rechner nicht möglich', 'no se puede escribir en este puesto')
  }
};
