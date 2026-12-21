// V3 data — textes du bloc « Enregistreur de consommation » (carte X-Plane de Données) : [fr, en, de, es] (CLAUDE.md : quatre langues, à l'écriture).
// Aucun texte ne porte un chemin : le dossier d'X-Plane n'est écrit que dans la VALEUR du champ de la carte.
export const TXM = {
  title: ['Enregistreur de consommation (Fuel Phase Monitor)', 'Consumption recorder (Fuel Phase Monitor)',
    'Verbrauchsschreiber (Fuel Phase Monitor)', 'Registrador de consumo (Fuel Phase Monitor)'
  ],
  install: ['Installer le script', 'Install the script', 'Skript installieren', 'Instalar el script'],
  replace: ['Remplacer « FuelPhaseMonitor.lua »', 'Replace “FuelPhaseMonitor.lua”', '„FuelPhaseMonitor.lua“ ersetzen',
    'Reemplazar «FuelPhaseMonitor.lua»'
  ],
  keep: ['Laisser tel quel', 'Leave as it is', 'Unverändert lassen', 'Dejarlo como está'],
  unset: ['Indiquez d’abord le dossier d’X-Plane : le script s’installe dans son dossier FlyWithLua. Rien n’est envoyé.',
    'Set the X-Plane folder first: the script is installed in its FlyWithLua folder. Nothing is sent.',
    'Legen Sie zuerst den X-Plane-Ordner fest: Das Skript wird in dessen FlyWithLua-Ordner installiert. Es wird nichts gesendet.',
    'Indique primero la carpeta de X-Plane: el script se instala en su carpeta FlyWithLua. No se envía nada.'
  ],
  badFolder: ['Le dossier d’X-Plane enregistré n’est pas utilisable : corrigez-le ci-dessus.',
    'The saved X-Plane folder cannot be used: fix it above.',
    'Der gespeicherte X-Plane-Ordner ist nicht verwendbar: Korrigieren Sie ihn oben.',
    'La carpeta de X-Plane guardada no se puede usar: corríjala arriba.'
  ],
  noFwl: [
    'FlyWithLua n’est pas installé dans ce dossier d’X-Plane. Installez FlyWithLua NG (un greffon d’X-Plane, hors de cette suite), relancez X-Plane, puis revenez ici.',
    'FlyWithLua is not installed in this X-Plane folder. Install FlyWithLua NG (an X-Plane plugin, outside this suite), restart X-Plane, then come back here.',
    'FlyWithLua ist in diesem X-Plane-Ordner nicht installiert. Installieren Sie FlyWithLua NG (ein X-Plane-Plugin, außerhalb dieser Suite), starten Sie X-Plane neu und kehren Sie dann hierher zurück.',
    'FlyWithLua no está instalado en esta carpeta de X-Plane. Instale FlyWithLua NG (un complemento de X-Plane, ajeno a esta suite), reinicie X-Plane y vuelva aquí.'
  ],
  noScripts: ['Le dossier « Scripts » de FlyWithLua n’existe pas encore : lancez X-Plane une fois avec FlyWithLua, puis revenez ici.',
    'The “Scripts” folder of FlyWithLua does not exist yet: start X-Plane once with FlyWithLua, then come back here.',
    'Der Ordner „Scripts“ von FlyWithLua existiert noch nicht: Starten Sie X-Plane einmal mit FlyWithLua und kehren Sie dann hierher zurück.',
    'La carpeta «Scripts» de FlyWithLua aún no existe: inicie X-Plane una vez con FlyWithLua y vuelva aquí.'
  ],
  link: [
    'Un dossier de FlyWithLua est un lien ou une jonction : le script n’y est pas posé. Copiez-le à la main depuis le dossier simulators/xplane/flywithlua de la suite.',
    'A FlyWithLua folder is a link or a junction: the script is not placed there. Copy it by hand from the simulators/xplane/flywithlua folder of the suite.',
    'Ein FlyWithLua-Ordner ist ein Link oder eine Junction: Das Skript wird dort nicht abgelegt. Kopieren Sie es von Hand aus dem Ordner simulators/xplane/flywithlua der Suite.',
    'Una carpeta de FlyWithLua es un enlace o una unión: el script no se coloca allí. Cópielo a mano desde la carpeta simulators/xplane/flywithlua de la suite.'
  ],
  absent: [
    'Le script n’est pas encore installé. Il écrit vos consommations par phase de vol dans le dossier Output d’X-Plane, sur ce poste. Le journal garde la position, l’immatriculation et l’heure de chaque vol ; il reste dans ce dossier, jamais envoyé ni synchronisé.',
    'The script is not installed yet. It writes your consumption per flight phase in the Output folder of X-Plane, on this workstation. The journal keeps the position, the registration and the time of each flight; it stays in that folder, never sent or synchronised.',
    'Das Skript ist noch nicht installiert. Es schreibt Ihren Verbrauch pro Flugphase in den Output-Ordner von X-Plane, auf diesem Arbeitsplatz. Das Journal enthält Position, Kennzeichen und Zeit jedes Fluges; es bleibt in diesem Ordner und wird weder gesendet noch synchronisiert.',
    'El script aún no está instalado. Escribe su consumo por fase de vuelo en la carpeta Output de X-Plane, en este puesto. El diario guarda la posición, la matrícula y la hora de cada vuelo; se queda en esa carpeta, nunca se envía ni se sincroniza.'
  ],
  copyNote: ['Copie un seul fichier dans le dossier Scripts de FlyWithLua. Rien n’est supprimé.',
    'Copies a single file into the Scripts folder of FlyWithLua. Nothing is deleted.',
    'Kopiert eine einzige Datei in den Scripts-Ordner von FlyWithLua. Es wird nichts gelöscht.',
    'Copia un solo archivo en la carpeta Scripts de FlyWithLua. No se borra nada.'
  ],
  installed: ['Installé (version {v}).', 'Installed (version {v}).', 'Installiert (Version {v}).', 'Instalado (versión {v}).'],
  installedNoVersion: ['Installé.', 'Installed.', 'Installiert.', 'Instalado.'],
  different: ['Un fichier « FuelPhaseMonitor.lua » différent est déjà dans le dossier FlyWithLua (modifié, ou d’une autre version).',
    'A different “FuelPhaseMonitor.lua” file is already in the FlyWithLua folder (modified, or of another version).',
    'Eine andere Datei „FuelPhaseMonitor.lua“ liegt bereits im FlyWithLua-Ordner (geändert oder von einer anderen Version).',
    'Ya hay un archivo «FuelPhaseMonitor.lua» distinto en la carpeta FlyWithLua (modificado o de otra versión).'
  ],
  ask: ['Le remplacer ? L’ancien est gardé à côté, sous un nom en « .lua.old ».',
    'Replace it? The old one is kept beside it, under a name ending in “.lua.old”.',
    'Ersetzen? Die alte Datei bleibt daneben erhalten, unter einem Namen mit der Endung „.lua.old“.',
    '¿Reemplazarlo? El antiguo se conserva al lado, con un nombre que termina en «.lua.old».'
  ],
  unreadable: [
    'Le fichier « FuelPhaseMonitor.lua » du dossier FlyWithLua n’est pas lisible (ou n’est pas un fichier ordinaire) : rien n’est changé.',
    'The “FuelPhaseMonitor.lua” file in the FlyWithLua folder cannot be read (or is not an ordinary file): nothing is changed.',
    'Die Datei „FuelPhaseMonitor.lua“ im FlyWithLua-Ordner ist nicht lesbar (oder keine gewöhnliche Datei): Es wird nichts geändert.',
    'El archivo «FuelPhaseMonitor.lua» de la carpeta FlyWithLua no se puede leer (o no es un archivo ordinario): no se cambia nada.'
  ],
  result: {
    installed: ['Installé. Relancez X-Plane, ou rechargez les scripts depuis le menu de FlyWithLua.',
      'Installed. Restart X-Plane, or reload the scripts from the FlyWithLua menu.',
      'Installiert. Starten Sie X-Plane neu oder laden Sie die Skripte über das FlyWithLua-Menü neu.',
      'Instalado. Reinicie X-Plane o recargue los scripts desde el menú de FlyWithLua.'
    ],
    replaced: [
      'Remplacé. L’ancien fichier est gardé à côté (.lua.old). Relancez X-Plane, ou rechargez les scripts depuis le menu de FlyWithLua.',
      'Replaced. The old file is kept beside it (.lua.old). Restart X-Plane, or reload the scripts from the FlyWithLua menu.',
      'Ersetzt. Die alte Datei bleibt daneben erhalten (.lua.old). Starten Sie X-Plane neu oder laden Sie die Skripte über das FlyWithLua-Menü neu.',
      'Reemplazado. El archivo antiguo se conserva al lado (.lua.old). Reinicie X-Plane o recargue los scripts desde el menú de FlyWithLua.'
    ],
    already: ['Déjà à jour : rien n’a été écrit.', 'Already up to date: nothing was written.',
      'Bereits aktuell: Es wurde nichts geschrieben.', 'Ya está al día: no se ha escrito nada.'
    ]
  },
  // la phrase de chaque code de refus du verbe (jamais un texte du lanceur) : une notification
  reason: {
    'no-folder': ['Aucun dossier d’X-Plane n’est enregistré.', 'No X-Plane folder is saved.', 'Es ist kein X-Plane-Ordner gespeichert.',
      'No hay ninguna carpeta de X-Plane guardada.'
    ],
    missing: ['Le dossier d’X-Plane enregistré est introuvable.', 'The saved X-Plane folder was not found.',
      'Der gespeicherte X-Plane-Ordner wurde nicht gefunden.', 'No se encuentra la carpeta de X-Plane guardada.'
    ],
    'not-xplane': ['Ce dossier ne ressemble pas à un dossier d’X-Plane.', 'This folder does not look like an X-Plane folder.',
      'Dieser Ordner sieht nicht wie ein X-Plane-Ordner aus.',
      'Esta carpeta no parece una carpeta de X-Plane.'
    ],
    unreadable: ['Le dossier ou le fichier n’est pas lisible : rien n’a été changé.',
      'The folder or the file cannot be read: nothing was changed.',
      'Der Ordner oder die Datei ist nicht lesbar: Es wurde nichts geändert.',
      'La carpeta o el archivo no se puede leer: no se ha cambiado nada.'
    ],
    link: ['Un dossier du chemin est un lien ou une jonction : rien n’a été écrit.',
      'A folder on the way is a link or a junction: nothing was written.',
      'Ein Ordner auf dem Weg ist ein Link oder eine Junction: Es wurde nichts geschrieben.',
      'Una carpeta del camino es un enlace o una unión: no se ha escrito nada.'
    ],
    'no-flywithlua': ['FlyWithLua n’est pas installé dans ce dossier d’X-Plane.', 'FlyWithLua is not installed in this X-Plane folder.',
      'FlyWithLua ist in diesem X-Plane-Ordner nicht installiert.',
      'FlyWithLua no está instalado en esta carpeta de X-Plane.'
    ],
    'no-scripts': ['Le dossier « Scripts » de FlyWithLua n’existe pas.', 'The “Scripts” folder of FlyWithLua does not exist.',
      'Der Ordner „Scripts“ von FlyWithLua existiert nicht.',
      'La carpeta «Scripts» de FlyWithLua no existe.'
    ],
    different: ['Un autre fichier est déjà là : rien n’a été écrasé.', 'Another file is already there: nothing was overwritten.',
      'Eine andere Datei liegt bereits dort: Es wurde nichts überschrieben.',
      'Ya hay otro archivo: no se ha sobrescrito nada.'
    ],
    'source-changed': ['Le script livré avec la suite a été modifié : rien n’a été écrit. Réinstallez la suite.',
      'The script shipped with the suite has been modified: nothing was written. Reinstall the suite.',
      'Das mit der Suite gelieferte Skript wurde verändert: Es wurde nichts geschrieben. Installieren Sie die Suite neu.',
      'El script entregado con la suite ha sido modificado: no se ha escrito nada. Reinstale la suite.'
    ],
    'write-failed': [
      'Le script n’a pas pu être écrit. Fermez X-Plane (il tient peut-être le fichier ouvert), puis réessayez : rien n’a été changé.',
      'The script could not be written. Close X-Plane (it may be holding the file open), then try again: nothing was changed.',
      'Das Skript konnte nicht geschrieben werden. Schließen Sie X-Plane (es hält die Datei vielleicht offen) und versuchen Sie es erneut: Es wurde nichts geändert.',
      'No se pudo escribir el script. Cierre X-Plane (quizá tiene el archivo abierto) y vuelva a intentarlo: no se ha cambiado nada.'
    ],
    failed: ['L’opération n’a pas abouti.', 'The operation did not complete.', 'Der Vorgang wurde nicht abgeschlossen.',
      'La operación no se completó.'
    ]
  }
};
