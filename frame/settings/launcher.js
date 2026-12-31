(() => {
  'use strict';
  // V3 — Réglages, cartes du lanceur (frame/settings/SPEC.md § 3.6, 3.9, 3.9c) : la carte Accès d'un poste servi par le
  // lanceur (dépôt distant de data/, ou la porte pour le prendre en git), les clés d'API de la compagnie (IVAO, EAD Basic) et l'assistant « Application IVAO » (connexion des pilotes), l'accès du
  // poste aux appareils du réseau local (code d'appairage, QR, appareils) ; la fenêtre Oui / Non du lanceur annoncée avant
  // le clic. Routes /__setup/* du lanceur ; jamais de secret gardé par la page.
  const {
    ROOT,
    esc,
    now,
    T,
    setup,
    copy,
    sameRepo,
    shownRepo: shown,
    confirmOpen,
    AIRLINE,
    airlineDoc,
    howtoHtml,
    link,
    faultLine,
    refusalLine,
    blackWhere
  } = window.SogSettingsKit;
  // textes de ce fichier, ajoutés aux textes communs des Réglages (window.SogSettingsT)
  Object.assign(T, {
    gitLine: ['Dépôt des données : {v}', 'Data repository: {v}', 'Datenrepository: {v}', 'Repositorio de datos: {v}'],
    gitLineNone: ['aucun dépôt distant', 'no remote repository', 'kein entferntes Repository', 'sin repositorio remoto'],
    remoteNow: ['Actuel : {u} (branche {b})', 'Current: {u} (branch {b})', 'Aktuell: {u} (Zweig {b})', 'Actual: {u} (rama {b})'],
    remoteNowBare: ['Actuel : {u}', 'Current: {u}', 'Aktuell: {u}', 'Actual: {u}'],
    remoteNone: ['Aucun dépôt distant : rien ne part ailleurs que ce poste.',
      'No remote repository: nothing leaves this workstation.',
      'Kein entferntes Repository: nichts verlässt diesen Rechner.', 'Ningún repositorio remoto: nada sale de este puesto.'
    ],
    remoteUrl: ['Adresse du dépôt (git@hôte:compte/dépôt.git ou https://…)',
      'Repository address (git@host:account/repo.git or https://…)',
      'Repository-Adresse (git@host:konto/repo.git oder https://…)',
      'Dirección del repositorio (git@host:cuenta/repo.git o https://…)'
    ],
    remoteCheck: ['Vérifier', 'Check', 'Prüfen', 'Comprobar'],
    histWarn: [
      'L’historique du dépôt des données a été réécrit (aucun ancêtre commun) : rien n’est fusionné, les écritures de ce poste restent dans data/.',
      'The data repository’s history was rewritten (no common ancestor): nothing is merged, this computer’s writes stay in data/.',
      'Die Historie des Daten-Repositorys wurde neu geschrieben (kein gemeinsamer Vorfahr): nichts wird zusammengeführt, die Änderungen dieses Rechners bleiben in data/.',
      'El historial del repositorio de datos se reescribió (sin antepasado común): no se fusiona nada, las escrituras de este equipo se quedan en data/.'
    ],
    histResume: ['Reprendre le nouvel historique', 'Take up the new history', 'Neue Historie übernehmen',
      'Retomar el nuevo historial'
    ],
    histReading: ['Lecture du dépôt distant…', 'Reading the remote repository…', 'Entferntes Repository wird gelesen…',
      'Leyendo el repositorio remoto…'
    ],
    histAsk: [
      'Reprendre le nouvel historique ? {c} commit(s) de ce poste, {n} fichier(s) des données reportés sur le nouvel historique, {p} modification(s) en cours commitées d’abord{k}. L’ancien état reste gardé dans une référence locale ; rien n’est supprimé. Puis une synchronisation.',
      'Take up the new history? {c} commit(s) of this computer, {n} data file(s) carried onto the new history, {p} change(s) in progress committed first{k}. The old state stays kept in a local reference; nothing is deleted. Then a synchronisation.',
      'Neue Historie übernehmen? {c} Commit(s) dieses Rechners, {n} Datendatei(en) auf die neue Historie übertragen, {p} laufende Änderung(en) zuerst committet{k}. Der alte Stand bleibt in einer lokalen Referenz; nichts wird gelöscht. Danach eine Synchronisation.',
      '¿Retomar el nuevo historial? {c} commit(s) de este equipo, {n} archivo(s) de datos trasladados al nuevo historial, {p} cambio(s) en curso confirmados antes{k}. El estado anterior queda guardado en una referencia local; no se borra nada. Luego una sincronización.'
    ],
    histKept: [' ; {k} fichier(s) hors des données synchronisées recopiés dans data/ tels que sur ce poste, jamais envoyés',
      '; {k} file(s) outside the synchronised data copied back into data/ as they are on this computer, never sent',
      '; {k} Datei(en) außerhalb der synchronisierten Daten werden so, wie sie auf diesem Rechner sind, wieder in data/ kopiert, nie gesendet',
      '; {k} archivo(s) fuera de los datos sincronizados se copian de nuevo en data/ tal como están en este equipo, nunca enviados'
    ],
    histDone: ['Nouvel historique repris : {n} fichier(s) reportés, puis synchronisé.',
      'New history taken up: {n} file(s) carried over, then synchronised.',
      'Neue Historie übernommen: {n} Datei(en) übertragen, dann synchronisiert.',
      'Nuevo historial retomado: {n} archivo(s) trasladados, luego sincronizado.'
    ],
    histNoTri: ['Réglez d’abord votre trigramme (Mon profil) : il signe le commit de reprise.',
      'Set your trigram first (My profile): it signs the take-up commit.',
      'Legen Sie zuerst Ihr Kürzel fest (Mein Profil): Es zeichnet den Übernahme-Commit.',
      'Configure primero su trigrama (Mi perfil): firma el commit de recuperación.'
    ],
    remoteSaving: [
      'Enregistrement, puis vérification… Autre dépôt que l’actuel : confirmez dans la fenêtre que le lanceur ouvre sur l’ordinateur.',
      'Saving, then checking… Another repository than the current one: confirm in the window the launcher opens on the computer.',
      'Speichern, dann prüfen… Anderes Repository als das aktuelle: im Fenster bestätigen, das der Starter auf dem Computer öffnet.',
      'Guardando y comprobando… Otro repositorio distinto del actual: confirme en la ventana que el lanzador abre en el equipo.'
    ],
    remoteChecking: ['Vérification…', 'Checking…', 'Prüfen…', 'Comprobando…'],
    gitWhy: [
      'Les données de ce poste ne font pas partie du dépôt du code : elles deviennent leur propre dépôt git, relié au dépôt des données.',
      'This workstation’s data is not part of the code repository: it becomes its own git repository, linked to the data repository.',
      'Die Daten dieses Rechners gehören nicht zum Code-Repository: Sie werden ein eigenes Git-Repository, verbunden mit dem Datenrepository.',
      'Los datos de este puesto no forman parte del repositorio del código: se convierten en su propio repositorio git, enlazado al repositorio de datos.'
    ],
    stateAbsent: ['Pas encore de données sur ce poste.', 'No data on this workstation yet.',
      'Noch keine Daten auf diesem Rechner.', 'Aún no hay datos en este puesto.'
    ],
    statePlain: ['Les données de ce poste ne sont pas dans un dépôt git : rien ne part ailleurs que ce poste.',
      'This workstation’s data is not in a git repository: nothing leaves this workstation.',
      'Die Daten dieses Rechners liegen nicht in einem Git-Repository: nichts verlässt diesen Rechner.',
      'Los datos de este puesto no están en un repositorio git: nada sale de este puesto.'
    ],
    gitUser: ['Identifiant (facultatif)', 'Username (optional)', 'Benutzername (optional)', 'Usuario (opcional)'],
    gitSecret: ['Mot de passe ou jeton (facultatif, jamais gardé par la page)',
      'Password or token (optional, never kept by the page)',
      'Passwort oder Token (optional, nie von der Seite gespeichert)', 'Contraseña o token (opcional, nunca guardado por la página)'
    ],
    gitRemember: ['Se souvenir de ces identifiants dans Git, sur cet ordinateur',
      'Remember these credentials in Git, on this computer',
      'Diese Zugangsdaten in Git auf diesem Computer merken', 'Recordar estas credenciales en Git, en este equipo'
    ],
    gitCredHint: ['Sans identifiant, ceux que Git connaît déjà sur cet ordinateur servent (clé SSH, identifiants enregistrés).',
      'Without a username, those Git already knows on this computer are used (SSH key, stored credentials).',
      'Ohne Benutzernamen werden die verwendet, die Git auf diesem Computer schon kennt (SSH-Schlüssel, gespeicherte Zugangsdaten).',
      'Sin usuario, se usan las que Git ya conoce en este equipo (clave SSH, credenciales guardadas).'
    ],
    clone: ['Récupérer les données', 'Fetch the data', 'Daten holen', 'Recuperar los datos'],
    adopt: ['Reprendre les données de ce poste dans ce dépôt', 'Take this workstation’s data into this repository',
      'Die Daten dieses Rechners in dieses Repository übernehmen',
      'Retomar los datos de este puesto en este repositorio'
    ],
    launcherOld: ['Le lanceur de ce poste ne connaît pas encore cette opération : relancez-le à jour (lancer.cmd), puis réessayez.',
      'This workstation’s launcher does not know this operation yet: restart it up to date (lancer.cmd), then try again.',
      'Der Starter dieses Rechners kennt diesen Vorgang noch nicht: aktualisiert neu starten (lancer.cmd), dann erneut versuchen.',
      'El lanzador de este puesto aún no conoce esta operación: reinícielo actualizado (lancer.cmd) y vuelva a intentarlo.'
    ],
    // les phrases CONSTANTES de ce qui s'est passé sans refus (un état normal ne se dit jamais par le texte du lanceur, l'ergonome, 23 déc. 2026)
    histNone: ['Rien à reprendre : l’historique du dépôt n’a pas été réécrit.',
      'Nothing to take up: the repository’s history has not been rewritten.',
      'Nichts zu übernehmen: Der Verlauf des Repositorys wurde nicht neu geschrieben.',
      'Nada que retomar: el historial del repositorio no se ha reescrito.'
    ],
    // la réponse du dépôt distant : trois formes (aucune, une, plusieurs branches), jamais de pluriel entre parenthèses
    remoteEmpty: ['Le dépôt répond, mais il est vide.', 'The repository answers, but it is empty.',
      'Das Repository antwortet, ist aber leer.',
      'El repositorio responde, pero está vacío.'
    ],
    remoteOne: ['Le dépôt répond : 1 branche.', 'The repository answers: 1 branch.', 'Das Repository antwortet: 1 Branch.',
      'El repositorio responde: 1 rama.'
    ],
    remoteMany: ['Le dépôt répond : {n} branches.', 'The repository answers: {n} branches.',
      'Das Repository antwortet: {n} Branches.',
      'El repositorio responde: {n} ramas.'
    ],
    // l'échec d'une récupération ou d'une reprise de data/ : le `reason` FERMÉ du lanceur (access, not-found, not-empty, no-git, url), dit par l'écran ; jamais son `message` ni le journal de git
    gitReason: {
      access: ['Accès refusé : identifiant, mot de passe, jeton ou clé incorrect, ou accès au dépôt pas encore donné.',
        'Access refused: wrong user name, password, token or key, or access to the repository not granted yet.',
        'Zugriff verweigert: Benutzername, Passwort, Token oder Schlüssel falsch, oder der Zugriff auf das Repository wurde noch nicht erteilt.',
        'Acceso denegado: identificador, contraseña, token o clave incorrectos, o acceso al repositorio aún no concedido.'
      ],
      'not-found': ['Dépôt introuvable à cette adresse.', 'Repository not found at this address.',
        'Unter dieser Adresse wurde kein Repository gefunden.', 'No se encuentra ningún repositorio en esta dirección.'
      ],
      // {a} : le libellé EXACT du bouton de la reprise (T.adopt), tel qu'il est à l'écran : le geste que la phrase nomme y est offert (la carte est redessinée après l'échec)
      'not-empty': [
        'Des données existent déjà sur ce poste : elles sont laissées telles quelles. Pour continuer avec elles, choisissez « {a} ».',
        'Data already exists on this workstation: it is left as it is. To go on with it, choose “{a}”.',
        'Auf diesem Rechner gibt es bereits Daten: Sie bleiben unverändert. Um damit weiterzumachen, wählen Sie „{a}“.',
        'Ya hay datos en este puesto: se dejan tal cual. Para continuar con ellos, elija «{a}».'
      ],
      'no-git': ['Git n’est pas installé sur cet ordinateur : installez-le (git-scm.com), puis recommencez.',
        'Git is not installed on this computer: install it (git-scm.com), then try again.',
        'Git ist auf diesem Rechner nicht installiert: Installieren Sie es (git-scm.com) und versuchen Sie es erneut.',
        'Git no está instalado en este equipo: instálelo (git-scm.com) y vuelva a intentarlo.'
      ],
      url: ['L’adresse du dépôt manque ou n’est pas valide (elle ne doit contenir ni mot de passe ni jeton).',
        'The repository address is missing or not valid (it must not contain a password or a token).',
        'Die Adresse des Repositorys fehlt oder ist ungültig (sie darf weder Passwort noch Token enthalten).',
        'Falta la dirección del repositorio o no es válida (no debe contener contraseña ni token).'
      ]
    },
    // le succès d'une récupération ou d'une reprise : une phrase CONSTANTE de l'écran (le `message` du lanceur porte le nom de la branche du dépôt distant, un texte non fiable, et le nom interne du dossier)
    cloneOk: ['Les données sont récupérées.', 'The data has been fetched.', 'Die Daten wurden geholt.',
      'Los datos se han recuperado.'
    ],
    adoptOk: ['Les données de ce poste sont reprises dans le dépôt.', 'This computer’s data has been taken into the repository.',
      'Die Daten dieses Rechners wurden in das Repository übernommen.',
      'Los datos de este equipo se han retomado en el repositorio.'
    ],
    // un autre dépôt que celui des données : la confirmation se fait là où le lanceur la pose (blackWhere : la fenêtre noire du lanceur, ou le poste du lanceur pour un appareil relié)
    remoteOther: ['Autre dépôt que celui des données : le changement se confirme {w}.',
      'Another repository than the data one: the change is confirmed {w}.',
      'Anderes Repository als das der Daten: Die Änderung wird {w} bestätigt.',
      'Otro repositorio que el de los datos: el cambio se confirma {w}.'
    ],
    confirmHint: ['Une fenêtre Oui / Non s’ouvrira sur ce poste (pas dans cette page) : répondez-lui avant de revenir ici.',
      'A Yes / No window will open on this workstation (not in this page): answer it before coming back here.',
      'Ein Ja-/Nein-Fenster öffnet sich auf diesem Rechner (nicht auf dieser Seite): Beantworten Sie es, bevor Sie hierher zurückkehren.',
      'Se abrirá una ventana Sí / No en este puesto (no en esta página): respóndala antes de volver aquí.'
    ],
    confirmWait: ['Répondez à la fenêtre Oui / Non ouverte sur ce poste (elle peut être derrière les autres fenêtres)…',
      'Answer the Yes / No window open on this workstation (it may be behind other windows)…',
      'Beantworten Sie das auf diesem Rechner geöffnete Ja-/Nein-Fenster (es kann hinter anderen Fenstern liegen)…',
      'Responda a la ventana Sí / No abierta en este puesto (puede estar detrás de otras ventanas)…'
    ],
    confirmOpen: ['Cherchez-la derrière les autres fenêtres (barre des tâches), répondez, puis réessayez.',
      'Look for it behind the other windows (taskbar), answer it, then try again.',
      'Suchen Sie es hinter den anderen Fenstern (Taskleiste), beantworten Sie es, dann erneut versuchen.',
      'Búsquela detrás de las otras ventanas (barra de tareas), respóndala y vuelva a intentarlo.'
    ],
    gitWorking: ['En cours… (quelques secondes à quelques minutes ; rien ne bloque)',
      'Working… (a few seconds to a few minutes; nothing blocks)',
      'Läuft… (einige Sekunden bis einige Minuten; nichts blockiert)', 'En curso… (de unos segundos a unos minutos; nada bloquea)'
    ],
    noGitAnchor: ['un-dépôt-git-pour-data', 'a-git-repository-for-data', 'ein-git-repository-für-data',
      'un-repositorio-git-para-data'
    ],
    helpLink: ['Ouvrir l’aide', 'Open the help', 'Hilfe öffnen', 'Abrir la ayuda'],
    accessLauncher: ['Ce poste passe par son lanceur : pas de jeton à régler ici.',
      'This workstation goes through its launcher: no token to set here.',
      'Dieser Rechner nutzt seinen Starter: hier ist kein Token einzustellen.',
      'Este puesto pasa por su lanzador: no hay token que configurar aquí.'
    ],
    // où se lisent le dépôt et son fournisseur sur un poste avec lanceur (pas de réglage : lu de l'adresse du dépôt distant)
    accessProvider: ['Dépôt et fournisseur (GitHub ou GitLab) : Administration › Dépôt distant de data/',
      'Repository and provider (GitHub or GitLab): Administration › Remote repository of data/',
      'Repository und Anbieter (GitHub oder GitLab): Verwaltung › Entferntes Repository von data/',
      'Repositorio y proveedor (GitHub o GitLab): Administración › Repositorio remoto de data/'
    ],
    // clés d'API de la compagnie (volet de la carte Administration ; titre et phrase dans admin_links.js)
    ivaoKey: ['Clé de l’API IVAO', 'IVAO API key', 'IVAO-API-Schlüssel', 'Clave de la API IVAO'],
    // accès des appareils du réseau local (carte écrite par la session du cadre, lot 18)
    lan: ['Accès du poste', 'Computer access', 'Zugang des Rechners', 'Acceso del equipo'],
    // l'accès d'un appareil du réseau local : la phrase d'explication est dans l'aide (settings-lan-access) ; l'écran dit son objet et mène au bon paragraphe
    lanHelp: ['Accès d’un appareil du réseau local', 'Access from a device on the local network',
      'Zugriff eines Geräts im lokalen Netz',
      'Acceso de un dispositivo de la red local'
    ],
    seeHelp: ['voir l’aide', 'see the help', 'siehe Hilfe', 'ver la ayuda'],
    ivaoOpen: ['Ouvrir la page d’IVAO', 'Open the IVAO page', 'IVAO-Seite öffnen', 'Abrir la página de IVAO'],
    lanWarn: [
      'Réseau local en http, sans chiffrement : à n’ouvrir que sur un réseau de confiance (à la maison), jamais sur un wifi public ou d’hôtel.',
      'Local network over http, unencrypted: open it only on a trusted network (at home), never on public or hotel wifi.',
      'Lokales Netz über http, unverschlüsselt: nur in einem vertrauenswürdigen Netz (zu Hause) öffnen, nie in einem öffentlichen oder Hotel-WLAN.',
      'Red local en http, sin cifrado: ábrala solo en una red de confianza (en casa), nunca en una wifi pública o de hotel.'
    ],
    lanOpen: ['Ouvrir aux appareils du réseau local', 'Open to devices of the local network', 'Für Geräte im lokalen Netz öffnen',
      'Abrir a los dispositivos de la red local'
    ],
    lanClose: ['Fermer l’accès', 'Close access', 'Zugang schließen', 'Cerrar el acceso'],
    lanForget: ['Oublier les appareils', 'Forget the devices', 'Geräte vergessen', 'Olvidar los dispositivos'],
    lanForgetAsk: ['Oublier tous les appareils appairés ? Chacun devra saisir un nouveau code.',
      'Forget all paired devices? Each will have to enter a new code.',
      'Alle gekoppelten Geräte vergessen? Jedes muss einen neuen Code eingeben.',
      '¿Olvidar todos los dispositivos vinculados? Cada uno tendrá que introducir un código nuevo.'
    ],
    lanForgotten: ['Appareils oubliés.', 'Devices forgotten.', 'Geräte vergessen.', 'Dispositivos olvidados.'],
    lanForgottenOne: ['Appareil « {d} » oublié.', 'Device “{d}” forgotten.', 'Gerät „{d}“ vergessen.',
      'Dispositivo «{d}» olvidado.'
    ],
    lanStillClosed: ['Adresses restées fermées : {u} (indisponibles sur ce poste, la fenêtre du lanceur dit pourquoi).',
      'Addresses still closed: {u} (unavailable on this computer; the launcher’s window says why).',
      'Weiterhin geschlossene Adressen: {u} (auf diesem Rechner nicht verfügbar; das Fenster des Starters nennt den Grund).',
      'Direcciones aún cerradas: {u} (no disponibles en este equipo; la ventana del lanzador dice por qué).'
    ],
    lanState: ['État', 'State', 'Zustand', 'Estado'],
    lanOn: ['ouvert jusqu’à la fermeture du lanceur', 'open until the launcher closes', 'geöffnet bis zum Schließen des Starters',
      'abierto hasta que se cierre el lanzador'
    ],
    lanOff: ['fermé : seul ce poste ouvre l’appli', 'closed: only this computer opens the application',
      'geschlossen: nur dieser Rechner öffnet die App', 'cerrado: solo este equipo abre la aplicación'
    ],
    lanUrl: ['Adresse à ouvrir sur l’appareil', 'Address to open on the device', 'Auf dem Gerät zu öffnende Adresse',
      'Dirección que abrir en el dispositivo'
    ],
    lanOther: ['Autres adresses de ce poste', 'Other addresses of this computer', 'Weitere Adressen dieses Rechners',
      'Otras direcciones de este equipo'
    ],
    lanQr: ['À scanner avec l’appareil photo de la tablette ou du téléphone', 'To scan with the tablet’s or the phone’s camera',
      'Mit der Kamera des Tablets oder Telefons scannen', 'Para escanear con la cámara de la tableta o del teléfono'
    ],
    lanCode: ['Code d’appairage', 'Pairing code', 'Kopplungscode', 'Código de vinculación'],
    lanCodeHint: [
      'Un code sert une seule fois et dure 10 minutes. 5 essais par minute et par appareil ; après 30 codes faux en une heure, l’appairage se ferme jusqu’au prochain « Nouveau code ». Un code pour le trigramme d’un pilote, et tous les appareils (réseau local et relais) : Maintenance › Appareils.',
      'A code works only once and lasts 10 minutes. 5 tries a minute per device; after 30 wrong codes in an hour, pairing closes until the next “New code”. A code for a pilot’s trigram, and every device (local network and relay): Maintenance › Devices.',
      'Ein Code gilt nur einmal und 10 Minuten. 5 Versuche pro Minute und Gerät; nach 30 falschen Codes in einer Stunde schließt sich die Kopplung bis zum nächsten „Neuer Code“. Ein Code für das Kürzel eines Piloten und alle Geräte (lokales Netz und Relais): Wartung › Geräte.',
      'Un código sirve una sola vez y dura 10 minutos. 5 intentos por minuto y dispositivo; tras 30 códigos erróneos en una hora, la vinculación se cierra hasta el siguiente «Código nuevo». Un código para el trigrama de un piloto, y todos los dispositivos (red local y relé): Mantenimiento › Dispositivos.'
    ],
    lanCodeLeft: ['{c} — encore {m} min', '{c} — {m} min left', '{c} — noch {m} min', '{c} — quedan {m} min'],
    lanNoCode: ['aucun code en cours : « Nouveau code » pour appairer un appareil',
      'no code in progress: “New code” to pair a device',
      'kein gültiger Code: „Neuer Code“, um ein Gerät zu koppeln',
      'ningún código en curso: «Código nuevo» para vincular un dispositivo'
    ],
    lanClosed: ['appairage fermé après trop de codes faux : « Nouveau code » le rouvre',
      'pairing closed after too many wrong codes: “New code” reopens it',
      'Kopplung nach zu vielen falschen Codes geschlossen: „Neuer Code“ öffnet sie wieder',
      'vinculación cerrada tras demasiados códigos erróneos: «Código nuevo» la vuelve a abrir'
    ],
    lanNewCode: ['Nouveau code', 'New code', 'Neuer Code', 'Código nuevo'],
    lanOtherClosed: ['Autres adresses de ce poste (VPN, machines virtuelles…), fermées : {u}',
      'Other addresses of this computer (VPN, virtual machines…), closed: {u}',
      'Weitere Adressen dieses Rechners (VPN, virtuelle Maschinen…), geschlossen: {u}',
      'Otras direcciones de este equipo (VPN, máquinas virtuales…), cerradas: {u}'
    ],
    lanOpenAll: ['Les ouvrir aussi', 'Open them too', 'Auch öffnen', 'Abrirlas también'],
    lanForgetOne: ['Oublier', 'Forget', 'Vergessen', 'Olvidar'],
    // un appareil appairé par le code de console (sans trigramme ; Maintenance › Appareils le nomme)
    lanForgetOneAsk: ['Oublier l’appareil « {d} » ? Il devra saisir un nouveau code.',
      'Forget the device “{d}”? It will have to enter a new code.',
      'Das Gerät „{d}“ vergessen? Es muss einen neuen Code eingeben.',
      '¿Olvidar el dispositivo «{d}»? Tendrá que introducir un código nuevo.'
    ],
    lanOpened: ['Accès ouvert. Windows peut demander d’autoriser Python : acceptez pour les réseaux privés seulement.',
      'Access open. Windows may ask to allow Python: accept for private networks only.',
      'Zugang geöffnet. Windows fragt eventuell, ob Python erlaubt werden soll: nur für private Netzwerke zulassen.',
      'Acceso abierto. Windows puede pedir que autorice Python: acéptelo solo para redes privadas.'
    ],
    lanNone: ['Aucune adresse de réseau local sur ce poste (10.x, 172.16-31.x ou 192.168.x) : rien à ouvrir.',
      'No local-network address on this computer (10.x, 172.16-31.x or 192.168.x): nothing to open.',
      'Keine Adresse eines lokalen Netzes auf diesem Rechner (10.x, 172.16-31.x oder 192.168.x): nichts zu öffnen.',
      'Ninguna dirección de red local en este equipo (10.x, 172.16-31.x o 192.168.x): nada que abrir.'
    ],
    lanFail: ['Le lanceur ne répond pas : redémarrez-le à jour.', 'The launcher does not answer: restart it up to date.',
      'Der Starter antwortet nicht: aktualisiert neu starten.', 'El lanzador no responde: reinícielo actualizado.'
    ],
    keySet: ['enregistrée ({h})', 'saved ({h})', 'gespeichert ({h})', 'guardada ({h})'],
    keyEnv: ['donnée par l’environnement du lanceur ({h})', 'given by the launcher’s environment ({h})',
      'aus der Umgebung des Starters ({h})', 'dada por el entorno del lanzador ({h})'
    ],
    keyMissing: ['absente', 'missing', 'fehlt', 'ausente'],
    keyNew: ['Nouvelle clé (vide : inchangée)', 'New key (empty: unchanged)', 'Neuer Schlüssel (leer: unverändert)',
      'Nueva clave (vacío: sin cambios)'
    ],
    eraseAsk: ['Effacer la clé IVAO du lanceur ?', 'Erase the IVAO key from the launcher?', 'Den IVAO-Schlüssel vom Starter löschen?',
      '¿Borrar la clave IVAO del lanzador?'
    ],
    keyOk: ['Clé valide : l’API IVAO répond.', 'Key valid: the IVAO API answers.', 'Schlüssel gültig: die IVAO-API antwortet.',
      'Clave válida: la API IVAO responde.'
    ],
    keyBad: ['Clé IVAO : {e}', 'IVAO key: {e}', 'IVAO-Schlüssel: {e}', 'Clave IVAO: {e}'],
    // identifiants EAD Basic (volet des clés) : donnés une fois au lanceur, jamais relus par la page
    eadTitle: ['EAD Basic (EUROCONTROL)', 'EAD Basic (EUROCONTROL)', 'EAD Basic (EUROCONTROL)', 'EAD Basic (EUROCONTROL)'],
    eadNotice: ['EAD Basic (EUROCONTROL) : outil de démonstration, données non opérationnelles, usage simulation.',
      'EAD Basic (EUROCONTROL): a demonstration tool, non-operational data, for simulation use.',
      'EAD Basic (EUROCONTROL): Demonstrationswerkzeug, keine operativen Daten, nur für die Simulation.',
      'EAD Basic (EUROCONTROL): herramienta de demostración, datos no operativos, uso en simulación.'
    ],
    // SOG-0754 : ce que sont ces identifiants (un compte PERSONNEL, pas une clé de la compagnie) et où ils sont gardés ; la phrase de leurs usages suit (eadUse)
    eadHint: [
      'Ce sont les identifiants de votre compte EAD Basic : un compte personnel, à créer par vous sur le site d’EUROCONTROL, pas une clé de la compagnie. Donnés une seule fois au lanceur de cet ordinateur (dossier secrets/), jamais réaffichés, jamais dans les données.',
      'These are the credentials of your EAD Basic account: a personal account, to be created by you on the EUROCONTROL website, not a company key. Given once to this computer’s launcher (secrets/ folder), never shown again, never in the data.',
      'Das sind die Zugangsdaten Ihres EAD-Basic-Kontos: ein persönliches Konto, das Sie selbst auf der Website von EUROCONTROL anlegen, kein Schlüssel der Fluggesellschaft. Einmalig dem Starter dieses Rechners übergeben (Ordner secrets/), nie wieder angezeigt, nie in den Daten.',
      'Son las credenciales de su cuenta EAD Basic: una cuenta personal, que usted crea en el sitio de EUROCONTROL, no una clave de la aerolínea. Se entregan una sola vez al lanzador de este equipo (carpeta secrets/), no se vuelven a mostrar, nunca están en los datos.'
    ],
    // SOG-0825 (les mots de l'ergonome) : ce que coûte un refus. Vraie avec la porte unique vers l'EAD seulement (condition de Sécurisation)
    eadRefused: ['Un identifiant ou un mot de passe refusé suspend l’accès EAD pendant 24 h : vérifiez-les avant d’enregistrer.',
      'A refused login or password suspends the EAD access for 24 h: check them before saving.',
      'Eine abgelehnte Kennung oder ein abgelehntes Passwort setzt den EAD-Zugang 24 Std. aus: Prüfen Sie beides vor dem Speichern.',
      'Un identificador o una contraseña rechazados suspenden el acceso EAD durante 24 h: compruébelos antes de guardar.'
    ],
    // leurs usages : les noms des gestes sont ceux des tables des modules qui les portent (jamais retraduits ici), posés par eadNames() ; {proc} « Lire les procédures de … » (Carburant, Carte), {data} le nom du module, {upd} « Mettre à jour », {read} « Lire avec l’EAD »
    eadUse: [
      'Ils servent à « {proc} » (un terrain par geste) et, dans {data}, à « {upd} » et à « {read} ».',
      'They are used by “{proc}” (one aerodrome per gesture) and, in {data}, by “{upd}” and “{read}”.',
      'Sie dienen zu „{proc}“ (ein Flugplatz pro Geste) und, in {data}, zu „{upd}“ und „{read}“.',
      'Sirven para «{proc}» (un aeródromo por gesto) y, en {data}, para «{upd}» y «{read}».'
    ],
    eadUser: ['Identifiant EAD Basic', 'EAD Basic user name', 'EAD-Basic-Benutzername', 'Usuario de EAD Basic'],
    eadPassword: ['Mot de passe EAD Basic', 'EAD Basic password', 'EAD-Basic-Passwort', 'Contraseña de EAD Basic'],
    eadSet: ['Identifiants enregistrés le {d}', 'Credentials saved on {d}', 'Zugangsdaten gespeichert am {d}',
      'Credenciales guardadas el {d}'
    ],
    eadMissing: ['Identifiants absents', 'Credentials missing', 'Zugangsdaten fehlen', 'Credenciales ausentes'],
    eadBoth: ['Renseignez l’identifiant et le mot de passe.', 'Fill in the user name and the password.',
      'Benutzername und Passwort eingeben.', 'Rellene el usuario y la contraseña.'
    ],
    eadEraseAsk: ['Effacer les identifiants EAD Basic du lanceur ?', 'Erase the EAD Basic credentials from the launcher?',
      'Die EAD-Basic-Zugangsdaten vom Starter löschen?', '¿Borrar las credenciales de EAD Basic del lanzador?'
    ],
    eadSaved: ['Identifiants EAD Basic enregistrés dans le lanceur.', 'EAD Basic credentials saved in the launcher.',
      'EAD-Basic-Zugangsdaten im Starter gespeichert.', 'Credenciales de EAD Basic guardadas en el lanzador.'
    ],
    eadErased: ['Identifiants EAD Basic effacés du lanceur.', 'EAD Basic credentials erased from the launcher.',
      'EAD-Basic-Zugangsdaten aus dem Starter gelöscht.', 'Credenciales de EAD Basic borradas del lanzador.'
    ],

    // fournisseur du dépôt de data/ (lu de l'adresse du dépôt distant, jamais un réglage) : ligne en tête du volet « Dépôt distant »
    providerLine: ['Fournisseur : {p} · projet {j}', 'Provider: {p} · project {j}', 'Anbieter: {p} · Projekt {j}',
      'Proveedor: {p} · proyecto {j}'
    ],
    providerOther: ['Fournisseur non reconnu', 'Provider not recognised', 'Anbieter nicht erkannt', 'Proveedor no reconocido'],
    providerGitlab: [
      'Les pilotes sont accueillis par un jeton d’accès de projet GitLab (rôle Developer, écriture du dépôt), créé dans « Jetons des pilotes » et donné une seule fois au pilote.',
      'Pilots are welcomed with a GitLab project access token (Developer role, repository write), created in “Pilots’ tokens” and given to the pilot once.',
      'Piloten werden mit einem GitLab-Projektzugangstoken aufgenommen (Rolle Developer, Schreibzugriff auf das Repository), das unter „Token der Piloten“ erstellt und dem Piloten einmalig übergeben wird.',
      'Los pilotos se acogen con un token de acceso de proyecto de GitLab (rol Developer, escritura del repositorio), creado en «Tokens de los pilotos» y entregado una sola vez al piloto.'
    ],
    providerGithub: [
      'L’accueil des pilotes par jeton de projet demande un dépôt GitLab : saisissez l’adresse du projet GitLab dans le champ ci-dessous ; le changement se confirme dans la fenêtre du lanceur sur cet ordinateur.',
      'Welcoming pilots with a project token needs a GitLab repository: enter the GitLab project’s address in the field below; the change is confirmed in the launcher’s window on this computer.',
      'Die Aufnahme von Piloten per Projekt-Token setzt ein GitLab-Repository voraus: Geben Sie die Adresse des GitLab-Projekts im Feld unten ein; die Änderung wird im Fenster des Starters auf diesem Rechner bestätigt.',
      'Acoger a los pilotos con un token de proyecto requiere un repositorio GitLab: introduzca la dirección del proyecto GitLab en el campo de abajo; el cambio se confirma en la ventana del lanzador en este equipo.'
    ],
    // assistant « Application IVAO (connexion des pilotes) » : écrit secrets/ivao_oauth.json par le lanceur, sans éditer de fichier
    ivaoAppTitle: ['Application IVAO (connexion des pilotes)', 'IVAO application (pilots’ sign-in)',
      'IVAO-Anwendung (Anmeldung der Piloten)', 'Aplicación IVAO (conexión de los pilotos)'
    ],
    ivaoAppIntro: [
      'Les pilotes se connectent à IVAO par le relais de la compagnie ou par ce poste ; pour cela, la compagnie déclare une application chez IVAO. Son secret reste dans le lanceur (dossier secrets/), jamais dans la page ni dans les données.',
      'Pilots sign in to IVAO through the airline’s relay or this workstation; for that, the airline registers an application with IVAO. Its secret stays in the launcher (secrets/ folder), never in the page or in the data.',
      'Die Piloten melden sich über das Relais der Fluggesellschaft oder über diesen Rechner bei IVAO an; dafür registriert die Fluggesellschaft eine Anwendung bei IVAO. Ihr Geheimnis bleibt im Starter (Ordner secrets/), nie in der Seite oder in den Daten.',
      'Los pilotos se conectan a IVAO por el relé de la compañía o por este equipo; para ello, la compañía registra una aplicación en IVAO. Su secreto se queda en el lanzador (carpeta secrets/), nunca en la página ni en los datos.'
    ],
    // la déclaration chez IVAO, pas à pas : dans l'aide (settings-ivao-app) ; l'écran dit son objet, mène au bon paragraphe et garde le lien de la page d'IVAO
    ivaoHelp: ['Déclarer l’application chez IVAO', 'Register the application with IVAO', 'Anwendung bei IVAO registrieren',
      'Registrar la aplicación en IVAO'
    ],
    ivaoRedirTitle: ['Adresses de retour', 'Return addresses', 'Rücksprungadressen', 'Direcciones de retorno'],
    ivaoRedirHint: [
      'Déclarez chacune chez IVAO ; la seconde n’apparaît que si le relais de la compagnie est réglé.',
      'Declare each one with IVAO; the second one only appears when the airline’s relay is set.',
      'Deklarieren Sie jede bei IVAO; die zweite erscheint nur, wenn das Relais der Fluggesellschaft eingerichtet ist.',
      'Declárelas todas en IVAO; la segunda solo aparece si el relé de la compañía está configurado.'
    ],
    ivaoRedirOld: ['Mettez le lanceur à jour pour voir l’adresse de retour.', 'Update the launcher to see the return address.',
      'Aktualisieren Sie den Starter, um die Rücksprungadresse zu sehen.', 'Actualice el lanzador para ver la dirección de retorno.'
    ],
    ivaoCopied: ['Adresse copiée.', 'Address copied.', 'Adresse kopiert.', 'Dirección copiada.'],
    ivaoAppSet: ['Application enregistrée le {d}', 'Application saved on {d}', 'Anwendung gespeichert am {d}',
      'Aplicación guardada el {d}'
    ],
    ivaoAppMissing: ['Application absente', 'Application missing', 'Anwendung fehlt', 'Aplicación ausente'],
    ivaoClientId: ['Client ID', 'Client ID', 'Client ID', 'Client ID'],
    ivaoClientSecret: ['Client Secret', 'Client Secret', 'Client Secret', 'Client Secret'],
    ivaoAppBoth: ['Renseignez le Client ID et le Client Secret.', 'Fill in the Client ID and the Client Secret.',
      'Client ID und Client Secret eingeben.', 'Rellene el Client ID y el Client Secret.'
    ],
    ivaoAppAsk: ['Effacer l’application IVAO du lanceur ? Les pilotes ne pourront plus se connecter à IVAO.',
      'Erase the IVAO application from the launcher? Pilots will no longer be able to sign in to IVAO.',
      'Die IVAO-Anwendung vom Starter löschen? Die Piloten können sich dann nicht mehr bei IVAO anmelden.',
      '¿Borrar la aplicación IVAO del lanzador? Los pilotos ya no podrán conectarse a IVAO.'
    ],
    ivaoAppSaved: ['Application IVAO enregistrée dans le lanceur.', 'IVAO application saved in the launcher.',
      'IVAO-Anwendung im Starter gespeichert.', 'Aplicación IVAO guardada en el lanzador.'
    ],
    ivaoAppErased: ['Application IVAO effacée du lanceur.', 'IVAO application erased from the launcher.',
      'IVAO-Anwendung aus dem Starter gelöscht.', 'Aplicación IVAO borrada del lanzador.'
    ],
    ivaoAppTestOk: ['Découverte OpenID d’IVAO jointe : l’application est prête.',
      'IVAO OpenID discovery reached: the application is ready.',
      'OpenID-Discovery von IVAO erreicht: Die Anwendung ist bereit.',
      'Descubrimiento OpenID de IVAO alcanzado: la aplicación está lista.'
    ],
    ivaoAppTestMissing: ['Enregistrez d’abord l’application.', 'Save the application first.',
      'Speichern Sie zuerst die Anwendung.', 'Guarde primero la aplicación.'
    ],
    ivaoAppTestFail: [
      'Enregistrée ; IVAO n’a pas répondu : essayez par « Se connecter à IVAO ».',
      'Saved; IVAO did not answer: try “Sign in to IVAO”.',
      'Gespeichert; IVAO hat nicht geantwortet: Versuchen Sie „Bei IVAO anmelden“.',
      'Guardada; IVAO no respondió: pruebe con «Conectarse a IVAO».'
    ],
    ivaoAppKeyNote: [
      'La clé API de l’application (secrets/ivao.json, lecture du tracker par la compagnie) est un autre réglage ; une nouvelle application a sa propre clé API, vous pouvez la reporter dans « Clé IVAO » ci-dessus.',
      'The application’s API key (secrets/ivao.json, the airline’s tracker reading) is another setting; a new application has its own API key, which you can carry over to “IVAO key” above.',
      'Der API-Schlüssel der Anwendung (secrets/ivao.json, Tracker-Abfrage der Fluggesellschaft) ist eine andere Einstellung; eine neue Anwendung hat ihren eigenen API-Schlüssel, den Sie oben unter „IVAO-Schlüssel“ eintragen können.',
      'La clave API de la aplicación (secrets/ivao.json, lectura del tracker por la compañía) es otro ajuste; una aplicación nueva tiene su propia clave API, que puede trasladar a «Clave IVAO» más arriba.'
    ],
    ivaoAppSteps: ['Créer l’application IVAO des pilotes : pas à pas', 'Create the pilots’ IVAO application: step by step',
      'IVAO-Anwendung der Piloten anlegen: Schritt für Schritt', 'Crear la aplicación IVAO de los pilotos: paso a paso'
    ],
    // volet « Dossiers du poste » (A3) : un dossier par ligne, son chemin en lecture seule, d'où il vient, « Ouvrir »
    folders: {
      suite: ['La suite', 'The suite', 'Die Suite', 'La suite'],
      data: ['Les données (data/)', 'The data (data/)', 'Die Daten (data/)', 'Los datos (data/)'],
      downloads: ['Téléchargements', 'Downloads', 'Downloads', 'Descargas'],
      lnmdb: ['Bases de Little Navmap', 'Little Navmap databases', 'Little-Navmap-Datenbanken', 'Bases de Little Navmap'],
      lnmperf: ['Fiches Little Navmap (.lnmperf)', 'Little Navmap sheets (.lnmperf)', 'Little-Navmap-Blätter (.lnmperf)',
        'Fichas de Little Navmap (.lnmperf)'
      ],
      xplane: ['X-Plane', 'X-Plane', 'X-Plane', 'X-Plane']
    },
    folderFrom: {
      install: ['là où la suite est installée (le dossier de lancer.cmd)', 'where the suite is installed (the folder of lancer.cmd)',
        'wo die Suite installiert ist (der Ordner von lancer.cmd)', 'donde está instalada la suite (la carpeta de lancer.cmd)'
      ],
      'data-option': ['data/ de la suite, ou le dossier donné au lancement par --data',
        'the suite’s data/, or the folder given at start with --data',
        'data/ der Suite oder der beim Start mit --data angegebene Ordner',
        'data/ de la suite, o la carpeta dada al iniciar con --data'
      ],
      system: ['le dossier Téléchargements de ce poste', 'this computer’s Downloads folder', 'der Download-Ordner dieses Rechners',
        'la carpeta Descargas de este equipo'
      ],
      lnm: ['celui de Little Navmap sur ce poste', 'Little Navmap’s own on this computer', 'der von Little Navmap auf diesem Rechner',
        'la de Little Navmap en este equipo'
      ],
      'lnmperf-setting': ['réglé dans Réglages › Fiches Little Navmap', 'set in Settings › Little Navmap sheets',
        'eingestellt unter Einstellungen › Little-Navmap-Blätter', 'ajustada en Ajustes › Fichas de Little Navmap'
      ],
      unknown: ['inconnu du lanceur : il lit la position du simulateur sans connaître son dossier',
        'unknown to the launcher: it reads the simulator’s position without knowing its folder',
        'dem Starter unbekannt: Er liest die Position des Simulators, ohne dessen Ordner zu kennen',
        'desconocida para el lanzador: lee la posición del simulador sin conocer su carpeta'
      ]
    },
    folderNone: ['non réglé', 'not set', 'nicht eingestellt', 'sin ajustar'],
    folderAbsent: ['absent de ce poste', 'missing on this computer', 'auf diesem Rechner nicht vorhanden', 'ausente en este equipo'],
    folderOpen: ['Ouvrir', 'Open', 'Öffnen', 'Abrir'],
    folderHint: [
      'Lecture seule : un chemin se change là où il est dit (au lancement, dans Little Navmap, ou dans Réglages › Fiches Little Navmap), jamais dans cette carte. « Ouvrir » montre le dossier dans l’explorateur de ce poste.',
      'Read only: a path is changed where it says (at start, in Little Navmap, or in Settings › Little Navmap sheets), never in this card. “Open” shows the folder in this computer’s file explorer.',
      'Nur lesbar: Ein Pfad wird dort geändert, wo es angegeben ist (beim Start, in Little Navmap oder unter Einstellungen › Little-Navmap-Blätter), nie in dieser Karte. „Öffnen“ zeigt den Ordner im Dateiexplorer dieses Rechners.',
      'Solo lectura: una ruta se cambia donde se indica (al iniciar, en Little Navmap o en Ajustes › Fichas de Little Navmap), nunca en esta tarjeta. «Abrir» muestra la carpeta en el explorador de archivos de este equipo.'
    ],
    // volet « Sites que la suite peut contacter » (SOG-0121) : lecture seule des tables du lanceur (GET /__setup/sites), aucune table de plus
    hostsHint: [
      'Tous en https. Les sites ajoutés sur ce poste se retirent dans Maintenance.',
      'All over https. The websites added on this computer are removed in Maintenance.',
      'Alle über https. Auf diesem Rechner hinzugefügte Websites werden in der Wartung entfernt.',
      'Todos por https. Los sitios añadidos en este equipo se quitan en Mantenimiento.'
    ],
    // le compte d'un pli (« Code de la suite · 23 hôtes ») : accordé par le nombre (frame/lib/plural.js)
    hostsCount: ['{n} site(s)', '{n} site(s)', '{n} Website(s)', '{n} sitio(s)'],
    hostsGroups: {
      fixed: ['Code de la suite', 'Suite code', 'Code der Suite', 'Código de la suite'],
      config: ['Configuration de la suite', 'Suite configuration', 'Konfiguration der Suite', 'Configuración de la suite'],
      modules: ['Modules', 'Modules', 'Module', 'Módulos'],
      pages: ['Pages d’outil', 'Tool pages', 'Werkzeugseiten', 'Páginas de herramienta'],
      user: ['Ajoutés par vous', 'Added by you', 'Von Ihnen hinzugefügt', 'Añadidos por usted'],
      relay: ['Seulement par le lanceur', 'Through the launcher only', 'Nur über den Starter', 'Solo por el lanzador'],
      launcher: ['Lu par le lanceur', 'Read by the launcher', 'Vom Starter gelesen', 'Leído por el lanzador']
    },
    hostsRelay: ['passe par le lanceur', 'goes through the launcher', 'läuft über den Starter', 'pasa por el lanzador'],
    // la mention de l'hôte des SIGMET (l'ergonome, 31 déc. 2026) : une lecture de PAGE relayée, d'office dès que le vol a une route ; `{m}` = la réserve du cadre en minutes (SIGMET_TTL_MS), jamais écrite ici
    hostsSigmet: ['SIGMET\u202f: d’office dès que le vol a une route, au plus toutes les {m}\u00a0min',
      'SIGMET: automatically as soon as the flight has a route, at most every {m}\u00a0min',
      'SIGMET: automatisch, sobald der Flug eine Route hat, höchstens alle {m}\u00a0min',
      'SIGMET: automáticamente en cuanto el vuelo tiene una ruta, como máximo cada {m}\u00a0min'
    ],
    hostsNone: ['aucun', 'none', 'keine', 'ninguno'],
    hostsFail: ['Liste non lue : lanceur trop ancien ou injoignable.', 'List not read: launcher too old or unreachable.',
      'Liste nicht gelesen: Starter zu alt oder nicht erreichbar.', 'Lista no leída: lanzador demasiado antiguo o inaccesible.'
    ],
    folderFail: ['Ouverture refusée : {m}', 'Opening refused: {m}', 'Öffnen abgelehnt: {m}', 'Apertura rechazada: {m}'],
    // volet « Mise à jour de la suite » (A3) : canal, plan, mise à jour ; le lanceur à relancer à la main ensuite
    upNow: ['Version installée : {v}', 'Installed version: {v}', 'Installierte Version: {v}', 'Versión instalada: {v}'],
    upChannel: ['Canal', 'Channel', 'Kanal', 'Canal'],
    upChannels: {
      stable: ['Stable (dernière version)', 'Stable (latest release)', 'Stabil (letzte Version)', 'Estable (última versión)'],
      early: ['Préversions (alpha, bêta)', 'Pre-releases (alpha, beta)', 'Vorabversionen (Alpha, Beta)', 'Preversiones (alfa, beta)'],
      suivi: ['Suivi du développement (branche {b})', 'Development follow-up ({b} branch)', 'Entwicklungsstand (Zweig {b})',
        'Seguimiento del desarrollo (rama {b})'
      ]
    },
    upGo: ['Mettre à jour', 'Update', 'Aktualisieren', 'Actualizar'],
    // « Arrêter la suite » (SOG-0984 ; les mots de l'ergonome, 26 déc. 2026) : la question, ce qui tourne (dit AVANT de demander), puis l'état après l'ordre
    stopAsk: ['Arrêter la suite sur ce poste\u202f? Les pages ouvertes ne répondront plus.',
      'Stop the suite on this computer? Open pages will no longer respond.',
      'Die Suite auf diesem Rechner beenden? Geöffnete Seiten antworten dann nicht mehr.',
      '¿Detener la suite en este equipo? Las páginas abiertas dejarán de responder.'
    ],
    stopCut: ['Un travail est en cours\u202f: il sera interrompu.', 'A job is running: it will be interrupted.',
      'Eine Aufgabe läuft: Sie wird abgebrochen.', 'Hay un trabajo en curso: se interrumpirá.'
    ],
    stopHold: ['Un travail qui ne s’interrompt pas est en cours\u202f: la suite s’arrêtera dès qu’il aura fini.',
      'A job that cannot be interrupted is running: the suite will stop as soon as it has finished.',
      'Eine Aufgabe, die sich nicht abbrechen lässt, läuft: Die Suite wird beendet, sobald diese Aufgabe fertig ist.',
      'Hay un trabajo en curso que no se puede interrumpir: la suite se detendrá en cuanto termine.'
    ],
    stopStopping: ['La suite s’arrête…', 'The suite is stopping…', 'Die Suite wird beendet…', 'La suite se está deteniendo…'],
    stopDoneNone: ['La suite est arrêtée sur ce poste. Vous pouvez fermer cet onglet.',
      'The suite is stopped on this computer. You can close this tab.',
      'Die Suite ist auf diesem Rechner beendet. Sie können diesen Tab schließen.',
      'La suite está detenida en este equipo. Puede cerrar esta pestaña.'
    ],
    stopDoneBusy: ['La suite finit de s’arrêter sur ce poste. Vous pouvez fermer cet onglet.',
      'The suite is finishing its shutdown on this computer. You can close this tab.',
      'Die Suite wird auf diesem Rechner noch beendet. Sie können diesen Tab schließen.',
      'La suite está terminando de detenerse en este equipo. Puede cerrar esta pestaña.'
    ],
    stopGo: ['Arrêter la suite', 'Stop the suite', 'Suite beenden', 'Detener la suite'],
    stopBack: ['La suite répond de nouveau.', 'The suite is answering again.', 'Die Suite antwortet wieder.',
      'La suite vuelve a responder.'
    ],
    upPlan: ['{t} : {n} changement(s) depuis la version installée.', '{t}: {n} change(s) since the installed version.',
      '{t}: {n} Änderung(en) seit der installierten Version.', '{t}: {n} cambio(s) desde la versión instalada.'
    ],
    upAsk: ['Mettre la suite à jour vers {t} ? Le lanceur sera à relancer ensuite.',
      'Update the suite to {t}? The launcher will have to be restarted.',
      'Die Suite auf {t} aktualisieren? Der Starter muss danach neu gestartet werden.',
      '¿Actualizar la suite a {t}? Habrá que reiniciar el lanzador después.'
    ],
    upDone: ['Suite passée à {v} : fermez la fenêtre du lanceur, puis relancez lancer.cmd.',
      'Suite moved to {v}: close the launcher’s window, then run lancer.cmd again.',
      'Suite auf {v} gebracht: Schließen Sie das Fenster des Starters und starten Sie lancer.cmd erneut.',
      'Suite pasada a {v}: cierre la ventana del lanzador y vuelva a ejecutar lancer.cmd.'
    ],
    upWhy: {
      // `failed` : un échec du lanceur, sans le texte de l'exception (la phrase de l'ergonome, forme sans cause)
      failed: ['La mise à jour de la suite n’a pas abouti. Le détail est dans la fenêtre noire du lanceur.',
        'Updating the suite did not complete. The detail is in the launcher’s black window.',
        'Die Aktualisierung der Suite ist nicht gelungen. Die Einzelheiten stehen im schwarzen Fenster des Starters.',
        'La actualización de la suite no se completó. El detalle está en la ventana negra del lanzador.'
      ],
      'up-to-date': ['Déjà à jour.', 'Already up to date.', 'Bereits aktuell.', 'Ya está actualizada.'],
      dirty: ['Des fichiers de la suite ont été modifiés sur ce poste : rien n’est changé.',
        'Files of the suite were changed on this computer: nothing is changed.',
        'Dateien der Suite wurden auf diesem Rechner geändert: Es wird nichts geändert.',
        'Se modificaron archivos de la suite en este equipo: no se cambia nada.'
      ],
      'other-checkout': ['L’extraction de la suite n’est pas celle de ce canal (une branche ou une version) : à régler à la main.',
        'The suite’s checkout is not this channel’s (a branch or a version): to settle by hand.',
        'Der Stand der Suite passt nicht zu diesem Kanal (ein Zweig oder eine Version): von Hand zu regeln.',
        'La extracción de la suite no es la de este canal (una rama o una versión): a resolver a mano.'
      ],
      downgrade: ['La version de ce canal est plus ancienne que celle installée : jamais de retour en arrière.',
        'This channel’s version is older than the installed one: never a step back.',
        'Die Version dieses Kanals ist älter als die installierte: nie ein Schritt zurück.',
        'La versión de este canal es más antigua que la instalada: nunca un paso atrás.'
      ],
      busy: ['Un travail du module Données ou une synchronisation est en cours : réessayez quand il est fini.',
        'A job of the Data module or a synchronisation is running: try again once it is over.',
        'Ein Auftrag des Moduls Daten oder eine Synchronisierung läuft: erneut versuchen, wenn er beendet ist.',
        'Hay un trabajo del módulo Datos o una sincronización en curso: inténtelo de nuevo cuando termine.'
      ],
      changed: ['La version du canal a changé depuis la vérification : vérifiez à nouveau.',
        'The channel’s version changed since the check: check again.',
        'Die Version des Kanals hat sich seit der Prüfung geändert: erneut prüfen.',
        'La versión del canal cambió desde la comprobación: compruebe de nuevo.'
      ],
      'no-target': ['Aucune version sur ce canal.', 'No version on this channel.', 'Keine Version in diesem Kanal.',
        'Ninguna versión en este canal.'
      ],
      'no-git': ['La suite n’est pas un dépôt git (installée par une archive) : mise à jour à la main.',
        'The suite is not a git repository (installed from an archive): update by hand.',
        'Die Suite ist kein Git-Repository (aus einem Archiv installiert): von Hand aktualisieren.',
        'La suite no es un repositorio git (instalada desde un archivo): actualizar a mano.'
      ],
      'fetch-failed': ['Le dépôt de la suite ne répond pas : réessayez plus tard.',
        'The suite’s repository does not answer: try again later.',
        'Das Repository der Suite antwortet nicht: später erneut versuchen.',
        'El repositorio de la suite no responde: inténtelo más tarde.'
      ]
    }
  });

  /** L'opération ouvrira-t-elle la fenêtre Oui / Non du lanceur ? Réponse du lanceur pour cette adresse (POST adopt dry,
   *  needsConfirm : autre dépôt que celui de la configuration), sinon comparaison locale ; enregistrement d'un dépôt
   *  distant : jamais pour l'adresse actuelle. */
  let remoteNow = null; // dernier GET /__setup/sync-remote (render)
  const dryCache = {}; // adresse → needsConfirm du lanceur (POST adopt dry), 'invalid', ou null sans réponse
  /** Le lanceur demandera-t-il sa confirmation pour cette adresse (kind : remote ou adopt) ? */
  function needsConfirm(url, kind) {
    const r = remoteNow || {},
      dry = dryCache[String(url || '').trim()];
    // dépôt distant : l'adresse actuelle ne demande jamais la fenêtre ; sinon, comme une reprise (autre que la configuration)
    if (kind === 'remote' && sameRepo(url, r.url)) return false;
    if (typeof dry === 'boolean') return dry;
    return !sameRepo(url, r.default);
  }
  /** Porte de la carte Accès quand data/ n'est pas un dépôt git (lanceur) : absent → récupérer les données (clone) ;
   *  plain → reprendre data/ dans un dépôt (adopt) ; identifiant et secret facultatifs, jamais gardés par la page. */
  function gitDoor(state, t, fld, remote) {
    return `<p class="f-warn">${esc(t(state === 'absent' ? T.stateAbsent : T.statePlain))}</p><p class="f-muted">${esc(t(T.gitWhy))}</p>
      ${fld('gitUrl', T.remoteUrl, remote?.default || '')}${fld('gitUser', T.gitUser, '')}${fld('gitSecret', T.gitSecret, '', { type: 'password' })}
      <label class="f-check"><input type="checkbox" data-f="gitRemember">${esc(t(T.gitRemember))}</label><p class="f-muted">${esc(t(T.gitCredHint))}</p><p class="f-msg" data-msg></p>
      <div class="f-row"><button type="button" class="primary" data-act="${state === 'absent' ? 'gitClone' : 'gitAdopt'}">${esc(t(state === 'absent' ? T.clone : T.adopt))}</button></div>${state === 'absent' ? '' : `<p class="f-muted" data-confirm-hint hidden>${esc(t(T.confirmHint))}</p>`}
      <p><a href="#help?a=${encodeURIComponent(t(T.noGitAnchor))}">${esc(t(T.helpLink))}</a></p>`;
  }
  /** Le dernier état connu du dépôt distant de data/ (une lecture d'un dessin précédent), ou null : le dessin d'un écran ne l'attend pas (SOG-0133). */
  const remoteLast = () => remoteNow;
  /** Le texte de la ligne « Dépôt des données » : « … » tant que le lanceur n'a pas répondu, puis l'adresse et la branche (ou « aucun dépôt distant »). */
  function gitLineText(t, remote, pending) {
    if (pending || !remote) return ''; // « … » : la réserve du cadre (f-hold, aria-busy) le montre
    const v = remote.url ? `${shown(remote.url)}${/^[\w./-]+$/.test(remote.branch || '') ? ` (${remote.branch})` : ''}` : t(T.gitLineNone);
    return t(T.gitLine, {
      v
    });
  }
  /** Peint la ligne « Dépôt des données » de la carte Accès (même hauteur avant et après : une ligne, sans retour) ; sans effet si la carte n'est pas là. */
  function paintGit(view, t, remote) {
    const el = view.querySelector('[data-git-line]');
    if (!el) return;
    el.textContent = gitLineText(t, remote, false);
    el.title = shown(remote?.url);
    el.removeAttribute('aria-busy'); // la valeur est là : le « … » de la réserve part, la hauteur reste
  }
  /** Dépôt distant de data/ (GET /__setup/sync-remote), relu à chaque dessin ; les réponses « dry » mémorisées sont oubliées. */
  async function readRemote() {
    Object.keys(dryCache).forEach(k => delete dryCache[k]);
    return remoteNow = await setup('sync-remote');
  }
  /** Carte Accès d'un poste servi par le lanceur : la phrase « pas de jeton ici » et, tant que data/ n'est pas un dépôt
   *  git, la porte (clone / reprise) ; le dépôt distant est un volet de la carte Administration (remoteHtml). */
  function accessHtml(env) {
    const {
      t,
      remote,
      gitState,
      fld
    } = env;
    return `<div class="f-card" data-card="access"><h2>${esc(t(T.where))}</h2>${window.SogSettingsParts.where.usagesBlock(env)}<p>${esc(t(T.accessLauncher))}</p><p data-provider-where><a href="#settings?card=admin&amp;panel=remote">${esc(t(T.accessProvider))}</a></p><p class="f-muted f-git-line${gitState === 'pending' ? ' f-hold' : ''}"${gitState === 'pending' ? ' aria-busy="true" ' : ' '}data-git-line style="${gitState === 'pending' ? '--f-hold:1.6em;' : ''}"${remote?.url ? ` title="${esc(shown(remote.url))}"` : ''}>${esc(gitLineText(t, remote, gitState === 'pending'))}</p>${gitState === 'repo' || gitState === 'pending' ? '' : gitDoor(gitState, t, fld, remote)}</div>`;
  }
  /** Ligne « Fournisseur » en tête du volet du dépôt distant, lue de l'adresse du dépôt distant de data/ (SogConfig.providerOf :
   *  jamais un réglage ; known : les fournisseurs que la configuration de l'appareil donne, pour un GitLab auto-hébergé) : GitLab
   *  (le projet, en lien s'il est en https, puis « Jetons des pilotes » et une phrase sur l'accueil par jeton de projet), GitHub
   *  (la phrase qui propose GitLab : la page ne fait que proposer, le changement passe par la fenêtre du lanceur), sinon « non
   *  reconnu » (un cas du volet, sans entrée dans la table : une adresse git n'a pas de champ fournisseur) ; '' sans adresse. */
  function providerHtml(t, url, known) {
    if (!url || !window.SogConfig) return '';
    const p = SogConfig.providerOf(url, known),
      P = SogConfig.PROVIDER_TABLE[p.provider],
      name = P?.label;
    if (!name) return `<p class="f-muted" data-provider="other">${esc(t(T.providerOther))}</p>`;
    const proj = /^https:\/\//.test(p.web) ? link(p.web, p.project) : esc(p.project);
    const line = esc(t(T.providerLine, {
      p: name,
      j: '{j}'
    })).replace('{j}', () => proj);
    return `<div data-provider="${p.provider}"><p>${line}</p>${P.capabilities.projectTokens ? `<p class="f-muted"><a href="?app=maintenance#pilot-tokens">${esc(t(T.providerTokens))}</a> — ${esc(t(T.providerGitlab))}</p>` : `<p class="f-muted">${esc(t(T.providerGithub))}</p>`}</div>`;
  }
  /** Volet « Dépôt distant de data/ » de la carte Administration (data/ en dépôt git seulement) ; '' sinon. */
  function remoteHtml(env) {
    const {
      t,
      remote,
      gitState,
      fld
    } = env;
    if (gitState !== 'repo' || !remote) return '';
    const hist = remote.rewritten ? `<div data-card="hist"><p class="f-msg" data-kind="warn" data-hist>${esc(t(T.histWarn))}</p><p class="f-msg" data-msg></p>
        <div class="f-row"><button type="button" class="primary" data-act="histResume">${esc(t(T.histResume))}</button></div></div>` : '';
    return `${hist}<div data-card="remote">${providerHtml(t, remote.url, env.known)}<p data-remote-now>${esc(remote.url ? (/^[\w./-]+$/.test(remote.branch || '') ? t(T.remoteNow, { u: shown(remote.url), b: remote.branch }) : t(T.remoteNowBare, { u: shown(remote.url) })) : t(T.remoteNone))}</p>
        ${fld('remote', T.remoteUrl, shown(remote.url) || remote.default || '')}<p class="f-msg" data-msg></p>
        <div class="f-row"><button type="button" class="primary" data-act="remoteSave">${esc(t(T.save))}</button><button type="button" data-act="remoteCheck">${esc(t(T.remoteCheck))}</button></div><p class="f-muted" data-confirm-hint hidden>${esc(t(T.confirmHint))}</p></div>`;
  }
  /** Volet « Dossiers du poste » de la carte Administration (A3) : rempli par paintFolders (GET /__setup/folders). */
  function foldersHtml(env) {
    return `<div data-card="folders"><p class="f-muted">${esc(env.t(T.folderHint))}</p><ul class="f-list" data-folders><li class="f-muted">…</li></ul><p class="f-msg" data-msg></p></div>`;
  }
  /** Les dossiers que le lanceur connaît : nom, chemin (lecture seule), d'où il vient, « Ouvrir » s'il existe. */
  async function paintFolders(env) {
    const {
      view,
      t
    } = env;
    const s = await setup('folders'),
      ul = view.querySelector('[data-folders]');
    if (!ul) return;
    const rows = Array.isArray(s?.folders) ? s.folders : [];
    ul.innerHTML = rows.map(f => {
      const name = T.folders[f.id] ? t(T.folders[f.id]) : f.id,
        from = T.folderFrom[f.from] ? t(T.folderFrom[f.from]) : '',
        path = f.path ? `<code data-folder-path>${esc(f.path)}</code>${f.exists ? '' : ` <span class="f-muted">(${esc(t(T.folderAbsent))})</span>`}` :
        `<span class="f-muted">${esc(t(T.folderNone))}</span>`;
      return `<li data-folder="${esc(f.id)}"><b>${esc(name)}</b> ${path}<br><span class="f-muted">${esc(from)}</span>${f.exists ? ` <button type="button" data-act="folderOpen" data-id="${esc(f.id)}">${esc(t(T.folderOpen))}</button>` : ''}</li>`;
    }).join('') || `<li class="f-msg" data-kind="err">${esc(t(T.folderFail, { m: '' }))}</li>`;
  }
  /** L'hôte des SIGMET et leur réserve en minutes, lus du cadre (frame/lib/weather_store.js : SIGMET_HOST, SIGMET_TTL_MS) : jamais recopiés ; null si le cadre ne les dit pas (la mention n'est pas dessinée). */
  let sigmetP;
  const sigmetFacts = () => sigmetP ||= import(new URL('frame/lib/weather_store.js?v=0', ROOT).href).then(m => Number.isFinite(m
    .SIGMET_TTL_MS) && m.SIGMET_TTL_MS > 0 && typeof m.SIGMET_HOST === 'string' ? {
    host: m.SIGMET_HOST,
    min: Math.round(m.SIGMET_TTL_MS / 60000)
  } : null).catch(() => null);
  /** Volet « Sites que la suite peut contacter » de la carte Administration (SOG-0121) : rempli par paintHosts (GET /__setup/sites). */
  function hostsHtml(env) {
    return `<div data-card="hosts"><p class="f-muted">${esc(env.t(T.hostsHint))}</p><div data-hosts><p class="f-muted">…</p></div></div>`;
  }
  /** Les groupes de l'écran des hôtes, lus tels quels de la réponse du lanceur (sites_view) : [{ id, title?, hosts }] ; un module par groupe,
   *  l'ordre du lanceur ; `relay` = les hôtes que le relais du lanceur appelle (noms d'hôte nus) qu'aucune autre liste ne porte. */
  function hostGroups(v) {
    const list = a => (Array.isArray(a) ? a : []).filter(x => typeof x === 'string' && x),
      host = o => {
        try {
          return new URL(o).hostname;
        } catch {
          return o;
        }
      },
      out = [{
        id: 'fixed',
        hosts: list(v.fixed)
      }, {
        id: 'config',
        hosts: list(v.config)
      }];
    for (const [m, h] of Object.entries(v.modules && typeof v.modules === 'object' ? v.modules : {})) out.push({
      id: 'modules',
      module: m,
      hosts: list(h)
    });
    // le nom d'écran d'une page est déclaré AVEC elle (tools/csp_policy.py PAGE_NAMES) ; sans quatre mots utilisables, son chemin
    const names = v.pageNames && typeof v.pageNames === 'object' ? v.pageNames : {},
      named = n => (Array.isArray(n) && n.length === 4 && n.every(x => typeof x === 'string' && x) ? n : null);
    for (const [p, h] of Object.entries(v.pages && typeof v.pages === 'object' ? v.pages : {})) out.push({
      id: 'pages',
      page: p,
      label: Object.hasOwn(names, p) ? named(names[p]) : null,
      hosts: list(h)
    });
    out.push({
      id: 'user',
      hosts: list(v.user)
    });
    const seen = new Set(out.flatMap(g => g.hosts.map(host)));
    out.push({
      id: 'relay',
      hosts: list(v.relay).filter(h => !seen.has(h))
    });
    // « Lu par le lanceur » : seulement quand le lanceur donne la liste et qu'une ligne s'en lit (un lanceur plus ancien n'a pas la clé ; un groupe à zéro n'apprendrait rien)
    const read = (Array.isArray(v.launcher) ? v.launcher : []).map(window.SogSettingsKit.sites.row).filter(Boolean);
    if (read.length) out.push({
      id: 'launcher',
      hosts: [],
      rows: read
    });
    return out;
  }
  /** Les sites que la suite peut contacter : un groupe par origine (le code, la configuration, chaque module, les pages d'outil, vous, le lanceur seul),
   *  chaque hôte écrit tel que le lanceur le donne, marqué « passe par le lanceur » s'il est de ceux que son relais appelle. Rien à saisir. */
  async function paintHosts(env) {
    const {
      view,
      t
    } = env;
    const v = await setup('sites'),
      box = view.querySelector('[data-hosts]');
    if (!box) return;
    if (!v || !Array.isArray(v.fixed)) { // sans réponse, ou une réponse d'erreur du lanceur : dit, jamais une carte vide
      box.innerHTML = `<p class="f-msg" data-kind="err">${esc(t(T.hostsFail))}</p>`;
      return;
    }
    const sig = await sigmetFacts(),
      relayed = new Set((Array.isArray(v.relay) ? v.relay : []).filter(h => typeof h === 'string')),
      name = id => {
        // le nom d'écran du module, dit par le cadre : ses écrans (FrameJobsView.SCREEN : Carte, Données, Missions…), la Météo est l'ensemble « weather » ; à défaut l'application affichée, puis l'identifiant
        const J = window.FrameJobsView,
          row = J?.SCREEN?.[id] || (id === 'atmosphere' ? J?.SETS?.weather : null) || (window.SogFrame?.APP?.modules || []).find(m => m
            .id === id)?.label;
        return row ? t(row) : id;
      };
    // un pli par origine, fermé, avec son compte ; seul « Ajoutés par vous » s'ouvre d'emblée (le reste vient du code, de la configuration ou des modules)
    box.innerHTML = hostGroups(v).map(g => {
      const total = g.rows ? g.rows.length : g.hosts.length,
        title = g.module ? `${t(T.hostsGroups.modules)} › ${name(g.module)}` : g.page ? `${t(T.hostsGroups.pages)} › ${g.label ? t(g.label) : g.page}` : t(T.hostsGroups[g.id]),
        rows = g.rows ? g.rows.map(r => window.SogSettingsKit.sites.line(r, t)).join('') : g.hosts.map(o => {
          let h = o;
          try {
            h = new URL(o).hostname;
          } catch {}
          // une ligne par hôte, sans « https:// » (la phrase de l'introduction le dit) ; un hôte long passe à la ligne ; la mention du lanceur à droite
          return `<li data-host="${esc(o)}" style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:0 10px;padding:2px 0;border-bottom:1px solid var(--sog-border)"><code style="min-width:0;overflow-wrap:anywhere">${esc(o.replace(/^https:\/\//, ''))}</code>${(() => {
            const mark = g.id === 'relay' || relayed.has(h) ? `<span class="f-muted" data-relayed style="flex:none;font-size:.85em">${esc(t(T.hostsRelay))}</span>` : '';
            // l'hôte des SIGMET seul : la mention sous celle du lanceur, alignée à droite (rien d'autre ne bouge dans le groupe)
            return sig && h === sig.host ? `<span style="display:flex;flex-direction:column;align-items:flex-end;gap:2px;text-align:right">${mark}<span class="f-muted" data-sigmet style="font-size:.85em">${esc(t(T.hostsSigmet, { m: sig.min }))}</span></span>` : mark;
          })()}</li>`;
        }).join('');
      const attrs = `data-hosts-group="${esc(g.id)}"${g.module ? ` data-module="${esc(g.module)}"` : ''}`;
      if (!rows) return `<section ${attrs}><p class="f-muted" style="margin:6px 0">${esc(title)} · ${esc(t(T.hostsNone))}</p></section>`;
      // le pli est celui du cadre (SogFrame.fold, frame/lib/fold.js) : sans clé, rien n'est retenu d'un dessin à l'autre
      return `<section ${attrs}>${window.SogFrame.fold.fold({
        open: g.id === 'user',
        title: `${title} · ${t(T.hostsCount, { n: total })}`,
        sumAttrs: {
          style: 'padding:6px 0'
        },
        body: `<ul style="list-style:none;margin:0 0 8px;padding:0 0 0 1.7em">${rows}</ul>`
      })}</section>`;
    }).join('');
  }
  /** Volet « Mise à jour de la suite » de la carte Administration (A3) : le canal, « Vérifier » (le plan), « Mettre à jour ». */
  function updateHtml(env) {
    const {
      t
    } = env;
    return `<div data-card="update"><p data-up-now class="f-muted">…</p><label class="f-field">${esc(t(T.upChannel))}<select data-up-channel>${['stable', 'early', 'suivi'].map(c => `<option value="${c}">${esc(t(T.upChannels[c], { b: 'v3' }))}</option>`).join('')}</select></label>
      <p class="f-msg" data-msg></p><div class="f-row"><button type="button" data-act="upCheck">${esc(t(T.remoteCheck))}</button><button type="button" class="primary" data-act="upGo" disabled>${esc(t(T.upGo))}</button></div></div>`;
  }
  /** Le plan du canal choisi, dit dans le volet ; « Mettre à jour » seulement s'il y a quelque chose à faire. */
  async function paintUpdate(env) {
    const {
      view,
      t,
      say
    } = env;
    const box = view.querySelector('[data-card="update"]');
    if (!box) return null;
    const ch = box.querySelector('[data-up-channel]').value,
      p = await setup(`update?channel=${encodeURIComponent(ch)}`),
      now = box.querySelector('[data-up-now]'),
      go = box.querySelector('[data-act="upGo"]');
    if (p?.devBranch) box.querySelectorAll('[data-up-channel] option[value="suivi"]').forEach(o => {
      const txt = t(T.upChannels.suivi, {
        b: p.devBranch
      });
      if (o.textContent !== txt) o.textContent = txt;
    });
    if (p?.current?.version) now.textContent = t(T.upNow, {
      v: p.current.version
    });
    const why = p?.reason && p.reason !== 'up-to-date' ? T.upWhy[p.reason] : null;
    go.disabled = !(p?.ok && p.reason !== 'up-to-date' && p.target);
    say('update', !p ? t(T.upWhy['fetch-failed']) : p.reason === 'up-to-date' ? t(T.upWhy['up-to-date']) : why ? t(why) : p.ok ? t(T
      .upPlan, {
        t: p.target,
        n: p.commits
      }) : faultLine(env.c, t, p, 'upCheck') ?? (p.message || ''), p?.ok ? 'ok' : 'warn');
    box.dataset.target = p?.target || '';
    box.dataset.sha = p?.sha || ''; // « Mettre à jour » écrit cette version-là, ou refuse (changed)
    return p;
  }
  // ---- « Arrêter la suite » (SOG-0984 ; décisions de l'ergonome du 26 déc. 2026) : GET /__setup/stop dit ce qui tourne, POST /__setup/stop { confirm: true } arrête (du poste seulement : un appareil appairé ou le
  // relais reçoit 403 'poste'). La page DIT ce qui tourne AVANT de demander ; l'arrêt voulu est armé dans le cadre AVANT l'ordre (c.launcherStopping) pour qu'il n'y ait, dans cet onglet, qu'une voix : la
  // phrase de ce volet. Le lanceur ne refuse jamais le geste : un travail est dit, puis coupé.
  /** Volet « Arrêter la suite » de la carte Administration : l'état dit par paintStop, le bouton éteint tant que la route n'a pas répondu. */
  function stopHtml(env) {
    return `<div data-card="stop"><p class="f-msg" data-msg></p><div class="f-row"><button type="button" class="primary" data-act="stopGo" disabled>${esc(env.t(T.stopGo))}</button></div></div>`;
  }
  /** Les phrases qui disent, avant la question, ce que l'arrêt fait à ce qui tourne (réponse du GET : jobs[{ stop 'clean'|'late'|'forbidden', effect, also }], locks[]) : celle d'un travail qui se coupe
   *  (stop clean ou late), suivie de sa conséquence lue par le lecteur de l'écran des travaux (`effect`, `also` : jamais copiée) ; puis celle d'un travail qui ne se coupe pas (stop forbidden) ou d'un verrou qui tourne (la
   *  synchronisation comprise : pas de phrase à part). Rien ne tourne : aucune phrase. */
  function stopLines(t, r) {
    const jobs = (Array.isArray(r?.jobs) ? r.jobs : []).filter(j => j && typeof j === 'object'),
      cut = jobs.filter(j => j.stop === 'clean' || j.stop === 'late'),
      hold = jobs.some(j => j.stop === 'forbidden') || (Array.isArray(r?.locks) && r.locks.length > 0),
      words = window.FrameJobsView?.EFFECT || {},
      effect = [...new Set(cut.flatMap(j => [j.effect, j.also]).filter(e => typeof e === 'string' && Object.hasOwn(words, e)))].map(e =>
        t(words[e])).join(' ');
    return [cut.length ? [t(T.stopCut), effect].filter(Boolean).join(' ') : '', hold ? t(T.stopHold) : ''].filter(Boolean);
  }
  /** La raison du bouton éteint hors du poste (403 'poste') : la phrase du cadre (frame/lib/busy.js, WORDS.stLan : « n'est offerte que sur l'ordinateur où tourne le lanceur »), lue par son module, jamais recopiée. */
  let notHereW = null;
  const notHereWords = () => notHereW ||= import(new URL('frame/lib/busy.js', ROOT).href).then(m => m.WORDS.stLan);
  const notHere = async t => t(await notHereWords());
  /** Le volet à l'ouverture : le bouton s'allume si la route répond du poste ; sinon il reste éteint, avec sa raison (hors du poste : 403 'poste' ; un lanceur qui n'a pas la route : « relancez-le à jour »). */
  async function paintStop(env, hold = false) {
    const {
      view,
      t,
      say
    } = env;
    const box = view.querySelector('[data-card="stop"]');
    if (!box || box.dataset.stopping) return null; // l'ordre est parti : le volet ne dit plus que son état
    const r = await setup('stop');
    if (!box.isConnected || box.dataset.stopping) return r;
    box.querySelector('[data-act="stopGo"]').disabled = hold || !r
      ?.ok; // `hold` : un appui est en cours (stopRun), le bouton reste éteint jusqu'à son « oui » ou son « non »
    say('stop', r?.ok ? '' : r?.code === 'poste' ? await notHere(t) : t(T.launcherOld), r?.ok ? 'ok' : 'warn');
    return r;
  }
  /** « Arrêter la suite » : l'état est relu (jamais celui d'avant), dit, puis la question ; l'arrêt voulu est armé AVANT l'ordre, désarmé s'il est refusé. Après l'ordre, la page dit l'état que le cadre lui
   *  apprend (`frame-launcher` { stopped }) : « s'arrête… » d'abord, « arrêtée » quand il ne répond plus (« finit de s'arrêter » s'il tournait quelque chose), « répond de nouveau » si la suite revient. */
  async function stopRun(env, b) {
    const {
      c,
      t,
      say,
      view
    } = env;
    const box = view.querySelector('[data-card="stop"]');
    if (b.disabled || box.dataset.stopping)
      return; // un appui est déjà en cours (la relecture, la question, l'ordre) : jamais deux questions, jamais deux ordres
    b.disabled = true;
    const r0 = await paintStop(env, true);
    if (!r0?.ok) return; // paintStop a dit pourquoi : le bouton reste éteint
    const lines = stopLines(t, r0),
      busy = (Array.isArray(r0.jobs) && r0.jobs.length > 0) || (Array.isArray(r0.locks) && r0.locks.length > 0);
    if (!await c.ask([...lines, t(T.stopAsk)])) return void(b.disabled = false);
    box.dataset.stopping = '1';
    let stopped = false;
    const on = e => {
      const d = e.detail || {};
      if (!box.isConnected) return void window.removeEventListener('frame-launcher', on);
      if (d.stopped) {
        stopped = true;
        say('stop', t(busy ? T.stopDoneBusy : T.stopDoneNone), 'ok');
      } else if (stopped || d
        .lapsed) { // la suite répond de nouveau, ou l'armement est tombé (le cadre le dit lui-même) : l'onglet est ordinaire
        window.removeEventListener('frame-launcher', on);
        delete box.dataset.stopping;
        b.disabled = false;
        say('stop', stopped ? t(T.stopBack) : '', 'ok');
      }
    };
    window.addEventListener('frame-launcher', on);
    try {
      c.launcherStopping(true);
    } catch (e) { // le cadre ne donne pas l'armement : rien n'est envoyé, le bouton revient
      window.removeEventListener('frame-launcher', on);
      delete box.dataset.stopping;
      b.disabled = false;
      throw e;
    }
    say('stop', t(T.stopStopping), 'warn');
    const r = await setup('stop', {
      confirm: true
    });
    if (r && r.ok !== true) { // refusé (403, 400, 409) : rien ne s'arrête, l'armement tombe
      window.removeEventListener('frame-launcher', on);
      c.launcherStopping(false);
      delete box.dataset.stopping;
      await paintStop(env);
    }
  }
  /** Volet « Clés d'API de la compagnie » de la carte Administration : la clé IVAO, puis les identifiants EAD Basic,
   *  gardés par le lanceur (secrets/) ; la page ne les relit jamais. */
  function keysHtml(env) {
    const {
      t,
      fld
    } = env;
    return `<div data-card="keys"><p>${esc(t(T.pair, { k: t(T.ivaoKey) }))} <b data-key>…</b></p>${fld('ivaoKey', T.keyNew, '', { type: 'password' })}<p class="f-msg" data-msg></p>
      <div class="f-row"><button type="button" class="primary" data-act="keySave">${esc(t(T.save))}</button><button type="button" data-act="keyTest">${esc(t(T.test))}</button><button type="button" data-act="keyErase">${esc(t(T.erase))}</button></div>
      <div data-card="ead"><h3>${esc(t(T.eadTitle))}</h3><p class="f-msg" data-kind="warn">${esc(t(T.eadNotice))}</p><p class="f-muted" data-eadhint>${esc(t(T.eadHint))}</p><p class="f-muted" data-eadrefused>${esc(t(T.eadRefused))}</p>
        <p><b data-ead>…</b></p>${fld('eadUser', T.eadUser, '')}${fld('eadPassword', T.eadPassword, '', { type: 'password' })}<p class="f-msg" data-msg></p>
        <div class="f-row"><button type="button" class="primary" data-act="eadSave">${esc(t(T.save))}</button><button type="button" data-act="eadErase">${esc(t(T.erase))}</button></div></div>
      <p><a href="#settings?card=ivaoapp" data-ivaoapp-link>${esc(t(T.ivaoAppSteps))}</a></p></div>`;
  }
  /** Carte « Application IVAO (connexion des pilotes) » (assistant pas à pas qui écrit secrets/ivao_oauth.json par le
   *  lanceur) : étapes chez IVAO, adresses de retour à y déclarer (remplies par paintKeys), état, Client ID et Client
   *  Secret donnés une fois, jamais relus. */
  function ivaoAppHtml(env) {
    const {
      t,
      fld
    } = env;
    return `<div class="f-card" data-card="ivaoapp"><h2>${esc(t(T.ivaoAppTitle))}</h2><p class="f-muted">${esc(t(T.ivaoAppIntro))}</p>
      <p data-ivao-steps>${esc(t(T.ivaoHelp))} : <a href="#help?m=settings&amp;a=settings-ivao-app" data-help-link>${esc(t(T.seeHelp))}</a> · <a href="https://developers.ivao.aero/create" target="_blank" rel="noopener noreferrer">${esc(t(T.ivaoOpen))}</a></p>
      <h3>${esc(t(T.ivaoRedirTitle))}</h3><ul data-ivao-redirects><li class="f-muted">…</li></ul><p class="f-muted">${esc(t(T.ivaoRedirHint))}</p>
      <p><b data-ivaoapp>…</b></p>${fld('ivaoClientId', T.ivaoClientId, '')}${fld('ivaoClientSecret', T.ivaoClientSecret, '', { type: 'password' })}<p class="f-msg" data-msg></p>
      <div class="f-row"><button type="button" class="primary" data-act="ivaoAppSave">${esc(t(T.save))}</button><button type="button" data-act="ivaoAppTest">${esc(t(T.test))}</button><button type="button" data-act="ivaoAppErase">${esc(t(T.erase))}</button></div>
      <p class="f-muted">${esc(t(T.ivaoAppKeyNote))}</p></div>`;
  }
  /** Adresses de retour et état de l'application IVAO (carte ivaoapp) d'après la lecture de GET /__setup/secrets : une ligne
   *  « adresse + Copier » par adresse de `ivaoRedirects` (un lanceur plus ancien n'en donne pas : une ligne le dit), et
   *  « enregistrée le … » quand le Client ID et le Client Secret sont réglés (date la plus récente), « absente » sinon. */
  function paintIvaoApp(env, s) {
    const {
      view,
      t
    } = env;
    const ul = view.querySelector('[data-ivao-redirects]');
    if (ul) {
      const list = Array.isArray(s?.ivaoRedirects) ? s.ivaoRedirects.filter(u => typeof u === 'string' && u) : null;
      ul.innerHTML = list ? list.map(u => `<li><code>${esc(u)}</code> <button type="button" data-act="ivaoCopy" data-text="${esc(u)}">${esc(t(T.copy))}</button></li>`).join('') :
        `<li class="f-muted" data-ivao-old>${esc(t(T.ivaoRedirOld))}</li>`;
    }
    paintSecretState(env, 'ivao_oauth', s?.app?.ivao_oauth);
  }
  // cartes de secrets du lanceur qui montrent « enregistrés le … » ou « absents » : pour chaque service (clé de `app` dans GET
  // /__setup/secrets), la ligne d'état, les deux champs réglés (set, at) et les textes (clés de T)
  const SECRET_STATES = {
    ead: {
      el: '[data-ead]',
      fields: ['user', 'password'],
      set: 'eadSet',
      missing: 'eadMissing'
    },
    ivao_oauth: {
      el: '[data-ivaoapp]',
      fields: ['clientId', 'clientSecret'],
      set: 'ivaoAppSet',
      missing: 'ivaoAppMissing'
    }
  };
  /** Ligne d'état d'un service à deux champs (SECRET_STATES) d'après sa vue du lanceur ({ champ: { set, at } }) : « enregistrés
   *  le … » (date la plus récente) quand les deux sont réglés, « absents » sinon. */
  function paintSecretState(env, service, o) {
    const {
      view,
      c,
      t
    } = env;
    const d = SECRET_STATES[service],
      b = view.querySelector(d.el);
    if (!b) return;
    const [f1, f2] = d.fields,
      both = !!o?.[f1]?.set && !!o?.[f2]?.set,
      at = [o?.[f1]?.at, o?.[f2]?.at].filter(Boolean).sort().pop() || '';
    b.textContent = both ? t(T[d.set], {
      d: at ? c.time?.fmtDateZ(at) || at : '?'
    }) : t(T[d.missing]);
  }
  /** Enregistre ou efface les secrets d'un service du lanceur (POST secrets { scope: 'app', service, values }), la page n'en
   *  gardant aucun. o : { service, card (nom de la carte, pour son message), values (champs saisis), erase (effacer : les
   *  mêmes champs vides, après la question `ask`), missing (texte si un champ manque ; sans lui, silence), fields (les éléments
   *  [data-f] eux-mêmes, vidés AVANT l'appel, le message effacé), ask / saved / erased (clés de T), fail
   *  (texte si le lanceur refuse sans message ; « lanceur trop ancien » par défaut), paint (après l'appel, sur la réponse ; l'état
   *  du service par défaut) }. */
  async function saveSecret(env, o) {
    const {
      c,
      t,
      say
    } = env;
    if (!o.erase && Object.values(o.values).some(v => !v)) return say(o.card, o.missing ? t(o.missing) : '');
    if (o.erase && !await c.ask(t(o.ask))) return;
    // la page ne garde aucun secret : les champs eux-mêmes sont vidés avant l'appel (rien n'est retrouvé par un conteneur)
    o.fields.forEach(x => x.value = '');
    say(o.card, '');
    const r = await setup('secrets', {
      scope: 'app',
      service: o.service,
      values: o.erase ? Object.fromEntries(Object.keys(o.values).map(k => [k, ''])) : o.values
    });
    if (!r?.ok) return say(o.card, faultLine(c, t, r, o.erase ? 'keyErase' : 'keySave') ?? (r?.message || o.fail || t(T.launcherOld)));
    c.notify(t(o.erase ? o.erased : o.saved), 'ok');
    return o.paint ? o.paint(r) : paintSecretState(env, o.service, r.app?.[o.service]);
  }
  /** Les noms des gestes que servent les identifiants EAD Basic, tels que les écrivent les modules qui les portent (tables TX, quatre langues : jamais une retraduction de la carte) ; null si un module ne se charge pas (hors ligne) :
   *  la phrase des usages est alors omise, la première reste entière. Des fichiers de TEXTES seulement (tables TX, sans code de module, sans état ni écouteur), chargés une fois, à l'ouverture du volet des clés (jamais au chargement des Réglages). */
  let eadNamesP = null;
  const eadNames = () => eadNamesP ||= Promise.all([import(new URL('modules/data/texts.js', ROOT).href), import(new URL(
    'modules/fuel/procedures_texts.js', ROOT).href)]).then(([d, f]) => ({
    proc: f.TX.procRead,
    data: d.TX.title,
    upd: d.TX.upd.update,
    read: d.TX.ead.read
  })).catch(() => null);
  /** La phrase des usages sous le texte de la carte EAD : écrite avec les noms résolus, seulement si elle change. */
  async function paintEadUse(env) {
    const {
      view,
      t
    } = env;
    const n = await eadNames(),
      p = view.querySelector('[data-eadhint]');
    if (!n || !p?.isConnected) return;
    const s = `${t(T.eadHint)} ${t(T.eadUse, {
      proc: t(n.proc, {
        icao: '…'
      }),
      data: t(n.data),
      upd: t(n.upd),
      read: t(n.read)
    })}`;
    if (p.textContent !== s) p.textContent = s;
  }
  /** Clés du lanceur (niveau Complet) : l'état de la clé IVAO ([data-key]), celui des identifiants EAD Basic ([data-ead]) et
   *  la carte de l'application IVAO (adresses de retour, état), d'une seule lecture de GET /__setup/secrets. */
  async function paintKeys(env) {
    const {
      view,
      t
    } = env;
    if (view.querySelector('[data-adminpanel="keys"]:not([hidden])')) paintEadUse(
      env); // volet déjà ouvert à ce dessin ; sinon au clic qui l'ouvre (onClick)
    const s = await setup('secrets'),
      k = s?.app?.ivao?.apiKey || null,
      b = view.querySelector('[data-key]');
    if (b) b.textContent = !k?.set ? t(T.keyMissing) : t(k.env ? T.keyEnv : T.keySet, {
      h: k.hint || '••••'
    });
    paintSecretState(env, 'ead', s?.app?.ead);
    paintIvaoApp(env, s);
  }
  /** Adresses privées de ce poste encore fermées au réseau local (état du lanceur : available moins celles des urls). */
  function closedIps(s) {
    return (s?.available || []).filter(ip => !(s.urls || []).some(u => u.includes(`//${ip}:`)));
  }
  /** Carte « Accès du poste » (le poste qui sert la page seulement : c.lan() nul ailleurs) ; '' sans elle. */
  function lanHtml(env) {
    const {
      t,
      c
    } = env;
    const lanApi = c.lan?.() || null;
    env.lanApi = lanApi;
    return lanApi ? `<div class="f-card" data-card="lan"><h2>${esc(t(T.lan))}</h2><p class="f-muted" data-lan-help>${esc(t(T.lanHelp))} : <a href="#help?m=settings&amp;a=settings-lan-access" data-help-link>${esc(t(T.seeHelp))}</a></p>
      <div data-lanstate><p class="f-muted">…</p></div><p class="f-msg" data-kind="warn">${esc(t(T.lanWarn))}</p><p class="f-msg" data-msg></p>
      <div class="f-row"><button type="button" class="primary" data-act="lanToggle">${esc(t(T.lanOpen))}</button><button type="button" data-act="lanCode" hidden>${esc(t(T.lanNewCode))}</button><button type="button" data-act="lanForget" disabled>${esc(t(T.lanForget))}</button></div></div>` : '';
  }
  /** Parties vivantes : l'accès du poste (relu toutes les 5 s, dessiné s'il change), l'état de la clé IVAO, l'annonce de la
   *  fenêtre Oui / Non selon l'adresse saisie. */
  function live(env) {
    const {
      view,
      c,
      t,
      L,
      card
    } = env;
    const lanApi = env.lanApi;
    env.lanKey = '';
    // accès du réseau local : état, adresse et son code QR, code d'appairage, appareils ; redessiné seulement s'il change
    const paintLan = env.paintLan = s => {
      const k = card('lan');
      if (!k) return;
      // les minutes restantes du code, pas ses secondes : la carte n'est redessinée qu'au changement
      const min = s?.code ? Math.max(1, Math.ceil(s.expires / 60)) : 0,
        key = JSON.stringify(s && {
          ...s,
          expires: min
        });
      if (key === env.lanKey) return;
      env.lanKey = key;
      const btn = k.querySelector('[data-act="lanToggle"]'),
        nc = k.querySelector('[data-act="lanCode"]');
      btn.textContent = t(s?.on ? T.lanClose : T.lanOpen);
      btn.classList.toggle('primary', !s?.on);
      if (nc.hidden === !!s?.on) nc.hidden = !s?.on;
      nc.classList.toggle('primary', !!s?.on && !s.code);
      k.querySelector('[data-act="lanForget"]').disabled = !s?.devices;
      const box = k.querySelector('[data-lanstate]');
      if (!s) return void(box.innerHTML = `<p class="f-msg" data-kind="err">${esc(t(T.lanFail))}</p>`);
      const url = s.urls?.[0] || '',
        row = (label, v) => `<dt>${esc(t(label))}</dt><dd>${v}</dd>`,
        closed = closedIps(s),
        code = s.closed ? `<span class="f-msg" data-kind="err">${esc(t(T.lanClosed))}</span>` : s.code ? esc(t(T.lanCodeLeft, {
          c: s.code,
          m: min
        })).replace(esc(s.code), `<b class="f-num">${esc(s.code)}</b>`) : esc(t(T.lanNoCode)),
        devs = (s.paired || []).map(d => `<div class="f-row" data-lan-device="${esc(d.id)}"><span><b>${esc(d.trigram || t(T.lanConsole))}</b> ${esc(d.label)} — ${esc(d.at ? c.time?.fmtDateZ(d.at) || d.at : '?')}</span><button type="button" data-forget="${esc(d.id)}" data-label="${esc(d.label)}">${esc(t(T.lanForgetOne))}</button></div>`).join('');
      let qr = '';
      if (s.on && url && window.SogQR) try {
        qr = `<figure class="f-qr"><div>${SogQR.svg(url, { ecl: 'M', scale: 4 })}</div><figcaption class="f-muted">${esc(t(T.lanQr))}</figcaption></figure>`;
      } catch {
        qr = ''; // adresse trop longue pour un code QR : elle reste écrite
      }
      box.innerHTML = `<dl class="f-dl">${row(T.lanState, esc(t(s.on ? T.lanOn : T.lanOff)))}${s.on ? row(T.lanUrl, `<b>${esc(url)}</b>`) +
        (s.urls.length > 1 ? row(T.lanOther, esc(s.urls.slice(1).join(', '))) : '') + row(T.lanCode, code) : ''}${row(T.lanDevices, esc(String(s.devices ?? 0)))}</dl>${devs}${qr}${s.on ? `<p class="f-muted">${esc(t(T.lanCodeHint))}</p>` : ''}${s.on && closed.length ? `<p class="f-muted">${esc(t(T.lanOtherClosed, { u: closed.join(', ') }))}</p><div class="f-row"><button type="button" data-act="lanAll">${esc(t(T.lanOpenAll))}</button></div>` : ''}`;
    };
    if (lanApi && card('lan')) { // une autre carte seule (#settings?card=…) : pas de carte d'accès à relever
      const el = card('lan'),
        tick = async () => {
          if (!el.isConnected) return; // écran quitté ou redessiné : la relève s'arrête
          paintLan(await lanApi.state().catch(() => null));
          setTimeout(tick, 5e3); // un nouveau code (trop d'essais faux) ou un appareil appairé apparaissent seuls
        };
      tick();
    }
    if (L && (view.querySelector('[data-key]') || view.querySelector('[data-ead]') || view.querySelector('[data-ivaoapp]'))) paintKeys(
      env); // volet des clés : niveau Complet seulement
    if (L && view.querySelector('[data-folders]')) paintFolders(env); // volet des dossiers du poste
    if (L && view.querySelector('[data-hosts]')) paintHosts(env); // volet des hôtes que la page peut contacter
    if (L && view.querySelector('[data-card="update"]')) { // volet de la mise à jour : un autre canal efface le plan affiché
      view.querySelector('[data-up-channel]')?.addEventListener('change', () => {
        view.querySelector('[data-act="upGo"]').disabled = true;
        view.querySelector('[data-card="update"]').dataset.sha = '';
        env.say('update', '');
      });
    }

    // indication « fenêtre Oui / Non sur ce poste » sous le bouton, selon l'adresse saisie
    // (le lanceur répond à POST /__setup/adopt { url, dry: true } sans rien faire : needsConfirm ; sans réponse, comparaison
    // locale ; adresse vide ou invalide : rien d'annoncé)
    /** Annonce sous le champ, À LA SORTIE du champ (jamais à la frappe, pas même après une pause : la règle de l'utilisateur du 24 déc. 2026, K3057), ce que le lanceur fera de
     *  l'adresse saisie. */
    const hint = async () => {
      const h = view.querySelector('[data-confirm-hint]'),
        f = view.querySelector('[data-f="remote"], [data-f="gitUrl"]');
      if (!h || !f) return;
      const url = f.value.trim();
      if (url && !(url in dryCache)) {
        const r = await setup('adopt', {
          url,
          dry: true
        });
        dryCache[url] = typeof r?.needsConfirm === 'boolean' ? r.needsConfirm : r && !r.ok ? 'invalid' : null;
      }
      h.hidden = !url || dryCache[url] === 'invalid' || !needsConfirm(url, f.dataset.f === 'remote' ? 'remote' : 'adopt');
    };
    view.querySelector('[data-f="remote"], [data-f="gitUrl"]')?.addEventListener('change', hint);
    hint();
  }
  /** Un appareil appairé oublié (bouton [data-forget] de la carte) ; vrai si le clic était le sien. */
  async function onClick(env, e) {
    const {
      c,
      t
    } = env;
    if (e.target.closest('[data-act="adminPanel"][data-panel="keys"]')) paintEadUse(
      env); // l'ouverture du volet des clés : les tables des modules ne sont lues qu'ici, jamais au chargement des Réglages
    if (e.target.closest('[data-act="adminPanel"][data-panel="stop"]')) void paintStop(
      env); // l'ouverture du volet d'arrêt : la route est lue ici, jamais au chargement des Réglages
    const fg = e.target.closest('[data-forget]');
    if (fg && c.lan?.()) {
      // un appareil appairé oublié : il devra saisir un nouveau code
      if (!await c.ask(t(T.lanForgetOneAsk, {
          d: fg.dataset.label
        }))) return;
      fg.disabled = true;
      const s = await c.lan().forget(fg.dataset.forget).catch(() => null);
      // sans réponse : l'état affiché reste (la relève suivante le redira), le refus est dit dans la carte
      if (!s) {
        fg.disabled = false;
        env.say('lan', t(T.lanFail));
        return true;
      }
      env.lanKey = '';
      env.paintLan(s);
      c.notify(t(T.lanForgottenOne, {
        d: fg.dataset.label
      }), 'ok');
      return true;
    }
    return false;
  }
  /** Un refus du lanceur dit par l'écran : sans réponse ou route inconnue (un lanceur plus ancien) « relancez-le à jour », sinon la phrase constante de kit.js refusalLine (jamais le texte reçu). */
  /** La réponse d'un dépôt distant qui répond : aucune branche (« il est vide »), une, ou {n}. */
  const remoteSay = (t, n) => n === 0 ? t(T.remoteEmpty) : n === 1 ? t(T.remoteOne) : t(T.remoteMany, {
    n
  });
  /** L'échec d'un « Récupérer » ou d'un « Reprendre » : la phrase du `reason` fermé du lanceur, sinon « … n’a pas abouti. Le détail est … » ; jamais son texte. */
  const gitRefused = (c, t, r, act) => typeof r?.reason === 'string' && Object.hasOwn(T.gitReason, r.reason) ? t(T.gitReason[r.reason], {
      a: t(T.adopt)
    }) :
    refusalLine(c, t, r, act === 'gitClone' ? 'clone' : 'adopt');
  const refused = (c, t, r, act, cause) => !r || r.status === 404 ? t(T.launcherOld) : refusalLine(c, t, r, act, cause);
  /** Actions des cartes du lanceur. */
  async function run(env, act, b, e) {
    const {
      view,
      c,
      t,
      card,
      val,
      say,
      again
    } = env;
    if (act === 'lanToggle' || act === 'lanForget' || act === 'lanCode' || act === 'lanAll') {
      const api = c.lan?.();
      if (!api) return;
      if (act === 'lanForget' && !await c.ask(t(T.lanForgetAsk))) return;
      b.disabled = true;
      try {
        const before = await api.state(),
          s = act === 'lanForget' ? await api.forget() : act === 'lanCode' ? await api.newCode() : act === 'lanAll' ? await api
          .openAll() :
          before.on ? await api.close() : await api.open();
        // « Les ouvrir aussi » : une adresse qui reste fermée (port pris…) est dite, le lanceur en donne la raison
        const still = act === 'lanAll' ? closedIps(s) : [];
        say('lan', !before.on && act === 'lanToggle' && !s.on ? t(T.lanNone) : still.length ? t(T.lanStillClosed, {
          u: still.join(', ')
        }) : '', 'warn');
        b.disabled = false; // avant le dessin : paintLan décide ensuite de « Oublier » (aucun appareil → grisé)
        env.lanKey = '';
        env.paintLan(s);
        if (act === 'lanForget') c.notify(t(T.lanForgotten), 'ok');
        else if (s.on && !before.on) c.notify(t(T.lanOpened), 'info');
      } catch {
        b.disabled = false;
        say('lan', t(T.lanFail));
      }
      return;
    }
    if (act === 'stopGo') return void await stopRun(env, b);
    if (act === 'upCheck' || act === 'upGo') {
      const box = view.querySelector('[data-card="update"]'),
        ch = box.querySelector('[data-up-channel]').value;
      b.disabled = true;
      try {
        if (act === 'upCheck') return void await paintUpdate(env);
        if (!await c.ask(t(T.upAsk, {
            t: box.dataset.target || ch
          }))) return;
        const r = await setup('update', {
          channel: ch,
          ...(box.dataset.sha ? {
            target: box.dataset.sha
          } : {})
        });
        if (r?.reason === 'changed') box.querySelector('[data-act="upGo"]').disabled = true; // la question est à reposer
        if (r?.done) {
          say('update', t(T.upDone, {
            v: r.current?.version || ''
          }), 'ok');
          c.notify(t(T.upDone, {
            v: r.current?.version || ''
          }), 'ok');
        } else say('update', r?.reason && T.upWhy[r.reason] ? t(T.upWhy[r.reason]) : refused(c, t, r, 'upGo', r?.cause), 'warn');
      } finally {
        if (act === 'upCheck') b.disabled = false;
      }
      return;
    }
    if (act === 'folderOpen') {
      // l'identifiant du dossier seulement : le lanceur prend son chemin chez lui
      const r = await setup('folders/open', {
        id: b.dataset.id
      });
      if (!r?.ok) say('folders', faultLine(c, t, r, 'folderOpen') ?? t(T.folderFail, {
        m: r?.message || ''
      }), 'err');
      return;
    }
    if (act === 'keySave' || act === 'keyErase') {
      // la clé IVAO : son champ seul est vidé avant l'appel (le bloc EAD est dans la même carte), la carte est redessinée ensuite
      return saveSecret(env, {
        service: 'ivao',
        card: 'keys',
        fields: [card('keys').querySelector('[data-f="ivaoKey"]')],
        values: {
          apiKey: val('ivaoKey', card('keys'))
        },
        erase: act === 'keyErase',
        ask: T.eraseAsk,
        saved: T.saved,
        erased: T.saved,
        fail: '?',
        paint: again
      });
    }
    if (act === 'eadSave' || act === 'eadErase') {
      const box = card('ead');
      return saveSecret(env, {
        service: 'ead',
        card: 'ead',
        fields: ['eadUser', 'eadPassword'].map(k => box.querySelector(`[data-f="${k}"]`)),
        values: {
          user: val('eadUser', box),
          password: val('eadPassword', box)
        },
        erase: act === 'eadErase',
        missing: T.eadBoth,
        ask: T.eadEraseAsk,
        saved: T.eadSaved,
        erased: T.eadErased
      });
    }
    if (act === 'ivaoCopy') {
      // une adresse de retour copiée (ou montrée sélectionnée si la copie est impossible ici)
      const how = await copy(b.dataset.text || '', {
        near: b.closest('li')
      });
      return c.notify(t(how === 'shown' ? T.copyShown : T.ivaoCopied), how === 'shown' ? 'warn' : 'ok');
    }
    if (act === 'ivaoAppSave' || act === 'ivaoAppErase') {
      const box = card('ivaoapp');
      return saveSecret(env, {
        service: 'ivao_oauth',
        card: 'ivaoapp',
        fields: ['ivaoClientId', 'ivaoClientSecret'].map(k => box.querySelector(`[data-f="${k}"]`)),
        values: {
          clientId: val('ivaoClientId', box),
          clientSecret: val('ivaoClientSecret', box)
        },
        erase: act === 'ivaoAppErase',
        missing: T.ivaoAppBoth,
        ask: T.ivaoAppAsk,
        saved: T.ivaoAppSaved,
        erased: T.ivaoAppErased
      });
    }
    if (act === 'ivaoAppTest') {
      const r = await setup('secrets/test?service=ivao_oauth');
      return say('ivaoapp', r?.ok ? t(T.ivaoAppTestOk) : r?.key === 'missing' ? t(T.ivaoAppTestMissing) : t(T.ivaoAppTestFail), r?.ok ?
        'ok' : r?.key === 'missing' ? 'warn' : 'err');
    }
    if (act === 'histResume') {
      // historique réécrit : le plan d'abord (rien changé), une question, puis la reprise et une synchronisation
      const tri = c.identity().trigram || '';
      if (!tri) return say('hist', t(T.histNoTri), 'warn');
      say('hist', t(T.histReading), 'warn');
      const plan = await setup('sync-rewritten');
      if (!plan?.ok || !plan.rewritten) return say('hist', plan?.ok ? t(T.histNone) : refused(c, t, plan, 'histResume', plan?.cause),
        plan?.ok ? 'ok' : 'err');
      say('hist', '');
      const k = plan.kept?.length ? t(T.histKept, {
        k: plan.kept.length
      }) : '';
      if (!await c.ask(t(T.histAsk, {
          c: plan.commits,
          n: plan.files.length,
          p: plan.pending,
          k
        }))) return;
      say('hist', t(T.histReading), 'warn');
      const r = await setup('sync-rewritten', {
        author: tri
      });
      if (!r?.ok) return say('hist', refused(c, t, r, 'histResume', r?.cause), 'err');
      c.notify(t(T.histDone, {
        n: r.moved || 0
      }), r.sync?.ok ? 'ok' : 'warn');
      if (r.sync && !r.sync.ok) say('hist', refusalLine(c, t, r.sync, 'sync', r.sync.cause), 'warn');
      return again();
    }
    if (act === 'remoteCheck' || act === 'remoteSave') {
      // le champ montre l'adresse SANS « utilisateur:jeton@ » : la même adresse (même hôte, même dépôt) part telle que le lanceur l'a, identifiants compris, jamais réécrite sans eux (SOG-0926)
      const typed = val('remote', card('remote')),
        url = remoteNow?.url && sameRepo(typed, shown(remoteNow.url)) ? remoteNow.url : typed,
        save = act === 'remoteSave';
      say('remote', t(!save ? T.remoteChecking : needsConfirm(url, 'remote') ? T.confirmWait : T.remoteSaving), 'warn');
      const r = await setup('sync-remote', {
        url,
        ...(save ? {
          save: true
        } : {})
      });
      const sv = r?.saved,
        ck = r?.check || {},
        text = !r || r.status === 404 ? t(T.launcherOld) : [sv ? sv.ok ? t(T.saved) : sv.refused ? t(T.remoteOther, {
            w: blackWhere(c, t)
          }) : refusalLine(c, t,
            sv, 'remote', sv.cause) : '', confirmOpen(sv) ? t(T.confirmOpen) : '',
          ck.ok ? remoteSay(t, Array.isArray(ck.branches) ? ck.branches.length : 0) : 'ok' in ck ? refusalLine(c, t, ck, 'remote', ck
            .cause) : ''
        ].filter((x, i, all) => x && all.indexOf(x) === i).join(' — ') || refusalLine(c, t, r, 'remote', r
          .cause); // une phrase une seule fois (l'enregistrement et la vérification disent la même)
      say('remote', text, r?.saved && !r.saved.ok ? 'err' : ck.ok ? 'ok' : 'warn');
      // enregistré : la ligne « Actuel » suit, le compte rendu de la vérification reste affiché
      if (save && r?.saved?.ok) {
        const now = card('remote').querySelector('[data-remote-now]');
        if (now) now.textContent = t(T.remoteNowBare, {
          u: shown(url)
        });
        c.notify(t(T.saved), 'ok');
      }
      return;
    }
    if (act === 'gitClone' || act === 'gitAdopt') {
      const r0 = card('access'),
        body = {
          url: val('gitUrl', r0),
          user: val('gitUser', r0),
          secret: r0.querySelector('[data-f="gitSecret"]')?.value || '',
          remember: !!r0.querySelector('[data-f="gitRemember"]')?.checked,
          // auteur du commit de reprise (« Reprise du poste <TRI> ») : le trigramme de l'appareil s'il est réglé
          ...(c.identity().trigram ? {
            author: c.identity().trigram
          } : {})
        };
      // le secret n'est gardé nulle part dans la page : champ vidé avant l'appel
      const sec = r0.querySelector('[data-f="gitSecret"]');
      if (sec) sec.value = '';
      r0.querySelectorAll('button').forEach(x => x.disabled = true);
      say('access', t(act === 'gitAdopt' && needsConfirm(body.url, 'adopt') ? T.confirmWait : T.gitWorking), 'warn');
      const r = await setup(act === 'gitClone' ? 'clone' : 'adopt', body);
      r0.querySelectorAll('button').forEach(x => x.disabled = false);
      // réussi : une phrase constante de l'écran (jamais le `message` du lanceur : il porte le nom de la branche, non fiable) ; échoué : jamais son texte (message, journal de git) mais le `reason` fermé, dit par l'écran
      const text = !r || r.status === 404 ? t(T.launcherOld) : r.ok ? t(act === 'gitClone' ? T.cloneOk : T.adoptOk) : gitRefused(c, t,
        r, act);
      say('access', [text, confirmOpen(r) ? t(T.confirmOpen) : ''].filter(Boolean).join(' '), r?.ok ? 'ok' : 'err');
      if (r?.ok) {
        await c.redetect?.();
        c.notify(text, 'ok');
        // carte redessinée depuis le nouvel état, le compte rendu y reste lisible
        await again();
        return say('access', text, 'ok');
      }
      // des données existent déjà : la carte est redessinée d'après l'état (data/ sans dépôt : la porte de la reprise), pour que le geste que la phrase nomme y soit offert
      if (r?.reason === 'not-empty') {
        await c.redetect?.();
        await again();
        say('access', text, 'err');
      }
      return;
    }
    if (act === 'keyTest') {
      const r = await setup('secrets/test?service=ivao');
      return say('keys', r?.ok ? t(T.keyOk) : t(T.keyBad, {
        e: r?.error || '?'
      }), r?.ok ? 'ok' : 'err');
    }
  }

  (window.SogSettingsParts ||= {}).launcher = {
    acts: ['lanToggle', 'lanForget', 'lanCode', 'lanAll', 'keySave', 'keyErase', 'keyTest', 'eadSave', 'eadErase', 'ivaoCopy',
      'ivaoAppSave', 'ivaoAppTest', 'ivaoAppErase', 'remoteCheck',
      'remoteSave', 'gitClone',
      'gitAdopt', 'histResume', 'folderOpen', 'upCheck', 'upGo', 'stopGo'
    ],
    readRemote,
    remoteLast,
    paintGit,
    accessHtml,
    remoteHtml,
    keysHtml,
    foldersHtml,
    hostsHtml,
    updateHtml,
    stopHtml,
    notHereWords,
    ivaoAppHtml,
    lanHtml,
    live,
    onClick,
    run
  };
})();
