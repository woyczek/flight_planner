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
    folder: ['Enregistrez d’abord le dossier d’X-Plane.', 'Save the X-Plane folder first.', 'Speichern Sie zuerst den X-Plane-Ordner.',
      'Guarde primero la carpeta de X-Plane.'
    ],
    bad: ['Le dossier d’X-Plane enregistré n’est pas utilisable : corrigez-le ci-dessus.',
      'The saved X-Plane folder cannot be used: fix it above.',
      'Der gespeicherte X-Plane-Ordner ist nicht verwendbar: Korrigieren Sie ihn oben.',
      'La carpeta de X-Plane guardada no se puede usar: corríjala arriba.'
    ],
    tick: ['Cochez d’abord l’usage personnel d’X-Plane.', 'Tick personal use of X-Plane first.',
      'Kreuzen Sie zuerst die persönliche Nutzung von X-Plane an.',
      'Marque primero el uso personal de X-Plane.'
    ],
    net: ['Le réseau d’X-Plane n’est pas lu : « Enregistrer » le relit.', 'The X-Plane network is not read: “Save” reads it again.',
      'Das X-Plane-Netz ist nicht gelesen: „Speichern“ liest es erneut.',
      'La red de X-Plane no se ha leído: «Guardar» la vuelve a leer.'
    ]
  },
  // rien à signaler : le fichier ne porte que ses totaux par pays ; ou rien de lu dans la base, rien d'écrit (le refus `no-legs`)
  none: ['Aucun écart entre la base et X-Plane : le fichier « {f} » ne porte que ses totaux par pays.',
    'No gap between the base and X-Plane: the file “{f}” holds only its totals per country.',
    'Keine Abweichung zwischen der Basis und X-Plane: Die Datei „{f}“ enthält nur ihre Summen je Land.',
    'Ninguna diferencia entre la base y X-Plane: el archivo «{f}» solo lleva sus totales por país.'
  ],
  countries: ['{k} pays : {l}', 'Countries ({k}): {l}', 'Länder ({k}): {l}', 'Países ({k}): {l}'],
  more: ['et {n} autres', 'and {n} more', 'und {n} weitere', 'y {n} más'],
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
  stops: ['Le fichier s’arrête à {a} lignes sur {b} écarts.', 'The file stops at {a} lines out of {b} gaps.',
    'Die Datei endet bei {a} Zeilen von {b} Abweichungen.',
    'El archivo se detiene en {a} líneas de {b} diferencias.'
  ],
  // les tronçons officiels que la lecture n'a pas pu comparer : deux formes (un, plusieurs), jamais avec « Aucun écart »
  ignoredOne: ['1 tronçon officiel illisible n’a pas été comparé : le fichier est incomplet.',
    '1 unreadable official leg was not compared: the file is incomplete.',
    '1 unlesbares amtliches Teilstück wurde nicht verglichen: Die Datei ist unvollständig.',
    '1 tramo oficial ilegible no se comparó: el archivo está incompleto.'
  ],
  ignoredMany: ['{k} tronçons officiels illisibles n’ont pas été comparés : le fichier est incomplet.',
    '{k} unreadable official legs were not compared: the file is incomplete.',
    '{k} unlesbare amtliche Teilstücke wurden nicht verglichen: Die Datei ist unvollständig.',
    '{k} tramos oficiales ilegibles no se compararon: el archivo está incompleto.'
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
    'no-legs': why('aucune voie officielle lue dans la base pour ces pays : rien à comparer',
      'no official airway read in the base for these countries: nothing to compare',
      'keine amtliche Luftstraße der Basis für diese Länder gelesen: nichts zu vergleichen',
      'ninguna aerovía oficial leída en la base para estos países: nada que comparar'),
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
