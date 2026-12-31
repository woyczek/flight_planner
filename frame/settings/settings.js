(() => {
  'use strict';
  // V3 — écran des réglages du cadre (#settings ; frame/settings/SPEC.md) : il remplace l'écran #device. Il fait partie du
  // cadre et non d'un module, parce qu'il règle le transport et le jeton de l'appareil, ce qu'un module ne touche jamais.
  //   · cartes courtes en une colonne (téléphone d'abord), chacune enregistrée seule ;
  //   · Identité (device/identity.json) ; Niveau (device/level.json : 1 découverte, 2 courant, 3 complet ; le menu du
  //     cadre suit) ; Design (vignettes des jeux du cadre, ton auto / jour / nuit : ctx.saveDesign, le cadre applique et garde
  //     device/design.json) ; Usages (device/usages.json) : « Seul sur cet appareil » n'est pas une case,
  //     c'est l'état quand aucun échange n'est coché ; export / import des données de l'appareil dans ce seul cas ;
  //   · Accès, toujours : sur un poste servi par le lanceur, le dépôt distant de data/ (GET / POST /__setup/sync-remote :
  //     vérifier, enregistrer ; autre dépôt confirmé dans une fenêtre du lanceur) ; sinon dépôt GitHub, jeton jamais
  //     réaffiché, « Couper l'accès » (sans échange coché : lecture des bases seulement) ; Synchronisation si un échange
  //     est coché ;
  //   · Données hors ligne (ctx.aerodb, stockage du navigateur) ; Clé météo (TAF avwx.rest, avec ou sans lanceur : weatherKey
  //     du cadre, clé dans device/keys.json avec le jeton GitHub, jamais réaffichée) ; Clés, si un lanceur sert la page ; diagnostic ;
  //   · reprise des réglages V2 de la même origine en un geste (identité, accès GitHub), proposée une fois ;
  //   · Administration (niveau Complet seulement) : UN BOUTON par page d'administrateur, déclarées dans
  //     frame/settings/admin_links.js (SogAdminLinks) — seuils de la carte, limite de la zone du vol (option « edge » de
  //     airline/map_profiles.json), export d'une configuration pour un pilote, feuille de route, diagnostic, bancs (actifs
  //     sur un poste avec lanceur), pages V2 du poste (avec un lanceur seulement) ; rien de l'administrateur ailleurs ;
  //   · configuration d'un pilote (frame/settings/config.js, SogConfig) : « Ajouter un pilote » (carte Administration) : le fichier
  //     sog-config-<TRI>.json, le lien #settings?config=… et son code QR ; une seule entrée côté pilote, « Rejoindre la compagnie… » (carte
  //     Accès) : le lien collé ou le fichier choisi sur l'écran de l'assistant, #settings?join=1 ou #settings?import=1 (carte d'accueil) : carte
  //     « Configuration reçue » en tête, « Appliquer » écrit identité, usages et accès (testé avant), puis synchronise et propose Données hors ligne.
  //   · Bloc « État » en première carte (règle 14 de V3_SPECIFICATION.md § 7.1 : les lignes de l'ancien pop-up « i »), dessiné par
  //     le cadre qui en a l'état (ctx.status.html()), posé ici, puis rendu vivant par le cadre (ctx.status.bind) ;
  // Fichiers de l'écran (INTEGRATION.md § 1, chargés avant celui-ci) : kit.js (aides et textes communs), launcher.js
  // (cartes du lanceur), access.js (accès et transport), diagnostic.js, admin.js (carte Administration), groups.js
  // (rangement), cards.js (les cartes de l'appareil, un constructeur chacune) et actions.js (les gestes : clics, champs,
  // sauvegarde, fichier de configuration) — chacun s'inscrit dans window.SogSettingsParts ; ce fichier est l'écran : il lit
  // le contexte une fois (env), ordonne les cartes, pose la page, rend l'état vivant et confie les gestes à actions.js.
  // Contexte donné par frame/app.js : { t, notify, ask, FD, own (device/, politique cache), reload, identity(), usages(),
  // launcher(), transport(), aerodb(), syncNow, status { html, bind }, … }.
  const {
    ROOT,
    esc,
    now,
    T,
    setup,
    copy,
    sameRepo,
    confirmOpen,
    AIRLINE,
    airlineDoc,
    howtoHtml
  } = window.SogSettingsKit;
  // « Tenir ma base à jour d'office » : UNE définition de la lecture, dans le cadre (frame/lib/auto_base.js : autoBaseOf) ; un module qui ne se charge pas laisse la case cochée (le comportement d'avant)
  const autoBaseReady = import(new URL('frame/lib/auto_base.js', ROOT).href).catch(() => null);
  const P = window.SogSettingsParts || {}; // cartes du lanceur, accès et transport, diagnostic, administration

  // textes de l'écran et de ses cartes de l'appareil (les autres fichiers ajoutent les leurs)
  Object.assign(T, {
    title: FramePageWait.TITLES.settings, // la table du cadre : le titre est le même pendant l'attente (SOG-0893)
    intro: ['Réglages de cet appareil, gardés ici seulement.',
      'Settings of this device, kept here only.',
      'Einstellungen dieses Geräts, nur hier gespeichert.',
      'Ajustes de este dispositivo, guardados solo aquí.'
    ],
    // reprise V2
    v2: ['Réglages de la V2 trouvés', 'V2 settings found', 'V2-Einstellungen gefunden', 'Ajustes de la V2 encontrados'],
    v2Intro: ['Ce navigateur a déjà servi à la V2 : reprendre ces réglages ici ? La V2 garde les siens.',
      'This browser was already used for V2: take these settings over here? V2 keeps its own.',
      'Dieser Browser wurde schon für V2 benutzt: diese Einstellungen hier übernehmen? V2 behält ihre eigenen.',
      'Este navegador ya se usó para la V2: ¿retomar estos ajustes aquí? La V2 conserva los suyos.'
    ],
    v2Access: ['dépôt {r} (branche {b}), jeton compris — jamais affiché', 'repository {r} (branch {b}), token included — never shown',
      'Repository {r} (Zweig {b}), Token inbegriffen — nie angezeigt', 'repositorio {r} (rama {b}), token incluido — nunca mostrado'
    ],
    v2Take: ['Reprendre', 'Take over', 'Übernehmen', 'Retomar'],
    v2No: ['Non merci', 'No thanks', 'Nein danke', 'No, gracias'],
    v2Done: ['Réglages V2 repris.', 'V2 settings taken over.', 'V2-Einstellungen übernommen.', 'Ajustes V2 retomados.'],
    // identité
    identity: ['Identité', 'Identity', 'Identität', 'Identidad'],
    identityHint: ['Votre trigramme et vos identifiants de réseau, passés aux modules (préremplissage, missions).',
      'Your trigram and network IDs, given to the modules (prefill, missions).',
      'Ihr Kürzel und Ihre Netzwerk-IDs, an die Module weitergegeben (Vorausfüllen, Missionen).',
      'Su trigrama y sus identificadores de red, pasados a los módulos (prerrelleno, misiones).'
    ],
    trigram: ['Trigramme', 'Trigram', 'Kürzel', 'Trigrama'],
    simbrief: ['Identifiant SimBrief (nom ou numéro)', 'SimBrief ID (name or number)', 'SimBrief-ID (Name oder Nummer)',
      'Identificador SimBrief (nombre o número)'
    ],
    badNumber: ['{f} : des chiffres seulement.', '{f}: digits only.', '{f}: nur Ziffern.', '{f}: solo cifras.'],
    needTrigram: ['À plusieurs, le trigramme est nécessaire : il signe chaque envoi et range vos fichiers.',
      'With several users the trigram is needed: it signs each sending and files your records.',
      'Mit mehreren Nutzern ist das Kürzel nötig: Es zeichnet jedes Senden und ordnet Ihre Dateien.',
      'Con varios usuarios el trigrama es necesario: firma cada envío y ordena sus ficheros.'
    ],
    // langue de l'écran (SOG-0477)
    lang: ['Langue', 'Language', 'Sprache', 'Idioma'],
    // niveau d'usage
    level: ['Niveau', 'Level', 'Stufe', 'Nivel'],
    levelHint: ['Ce que l’appli vous montre ; un module caché reste joignable par son adresse.',
      'What the app shows you; a hidden module stays reachable by its address.',
      'Was die App Ihnen zeigt; ein ausgeblendetes Modul bleibt über seine Adresse erreichbar.',
      'Lo que la aplicación le muestra; un módulo oculto sigue accesible por su dirección.'
    ],
    levelShows: ['Menu : {m}', 'Menu: {m}', 'Menü: {m}', 'Menú: {m}'],
    levelNone: ['aucun module', 'no module', 'kein Modul', 'ningún módulo'],
    levelSaved: ['Niveau « {l} » : le menu suit.', 'Level “{l}”: the menu follows.', 'Stufe „{l}“: das Menü folgt.',
      'Nivel «{l}»: el menú sigue.'
    ],
    // design
    design: ['Design', 'Design', 'Design', 'Diseño'],
    designHint: ['L’habillage de l’appli et son ton, sur cet appareil seulement ; appliqués aussitôt.',
      'The app’s look and its tone, on this device only; applied at once.',
      'Das Aussehen der App und ihr Ton, nur auf diesem Gerät; sofort angewandt.',
      'El aspecto de la aplicación y su tono, solo en este dispositivo; aplicados en el acto.'
    ],
    tone: ['Ton', 'Tone', 'Ton', 'Tono'],
    // SOG-0924 : le nom de la rangée dans la carte « Affichage » (qui porte déjà ce titre : pas de redite) ; « Densité » se heurte à « Altitude-densité » ; mot proposé, à trancher par l'ergonome
    density: ['Espacement', 'Spacing', 'Abstand', 'Espaciado'],
    densities: {
      comfort: ['Confortable', 'Comfortable', 'Komfortabel', 'Cómodo'],
      compact: ['Compact', 'Compact', 'Kompakt', 'Compacto']
    },
    appearance: ['Apparence', 'Appearance', 'Erscheinungsbild', 'Apariencia'],
    previews: ['Voir les aperçus', 'See the previews', 'Vorschauen ansehen', 'Ver las vistas previas'],
    tones: {
      auto: ['Automatique (comme le système)', 'Automatic (as the system)', 'Automatisch (wie das System)',
        'Automático (como el sistema)'
      ],
      day: ['Jour', 'Day', 'Tag', 'Día'],
      night: ['Nuit', 'Night', 'Nacht', 'Noche']
    },
    textured: ['texturé', 'textured', 'texturiert', 'texturizado'],
    sample: ['Carte d’exemple', 'Sample card', 'Beispielkarte', 'Tarjeta de ejemplo'],
    backToList: ['← Réglages', '← Settings', '← Einstellungen', '← Ajustes'],
    // design choisi qui ne s'applique pas ici (Aqua : ordinateur seulement) : ce que l'appareil montre à la place
    designDesk: ['{d}, choisi sur ce poste, ne vaut que sur un ordinateur : {a} ici. Toucher une vignette remplace ce choix.',
      '{d}, chosen on this device, only applies on a computer: {a} here. Touching a thumbnail replaces this choice.',
      '{d}, auf diesem Gerät gewählt, gilt nur auf einem Computer: hier {a}. Ein Tippen auf eine Vorschau ersetzt diese Wahl.',
      '{d}, elegido en este dispositivo, solo vale en un ordenador: aquí {a}. Tocar una miniatura sustituye esta elección.'
    ],
    aloneLauncher: ['Ce poste lit et écrit le dossier data/ du lanceur ; cochez un usage d’échange pour le partager par git.',
      'This workstation reads and writes the launcher’s data/ folder; tick an exchange usage to share it through git.',
      'Dieser Rechner liest und schreibt den Ordner data/ des Starters; kreuzen Sie eine Austauschnutzung an, um ihn über git zu teilen.',
      'Este puesto lee y escribe la carpeta data/ del lanzador; marque un uso de intercambio para compartirla por git.'
    ],
    alone: ['Seul sur cet appareil : rien n’est échangé, les données restent ici.',
      'Alone on this device: nothing is exchanged, data stay here.',
      'Allein auf diesem Gerät: nichts wird ausgetauscht, die Daten bleiben hier.',
      'Solo en este dispositivo: nada se intercambia, los datos se quedan aquí.'
    ],
    usagesHint: ['Cochez ce que vous faites ; plusieurs cases possibles.', 'Tick what you do; several boxes possible.',
      'Kreuzen Sie an, was Sie tun; mehrere Kästchen möglich.', 'Marque lo que hace; varias casillas posibles.'
    ],
    devices: ['Seul, sur plusieurs appareils', 'Alone, on several devices', 'Allein, auf mehreren Geräten',
      'Solo, en varios dispositivos'
    ],
    users: ['À plusieurs (dépôt git des données)', 'Several users (git data repository)', 'Mehrere Nutzer (Git-Datenrepository)',
      'Varios usuarios (repositorio git de datos)'
    ],
    backend: ['Serveur (web service, site) — à venir', 'Server (web service, website) — to come',
      'Server (Webdienst, Website) — folgt',
      'Servidor (servicio web, sitio) — próximamente'
    ],
    viaLauncher: ['Échange par le lanceur de ce poste (dossier data/{g}).',
      'Exchange through this workstation’s launcher (data/ folder{g}).',
      'Austausch über den Starter dieses Rechners (Ordner data/{g}).',
      'Intercambio por el lanzador de este puesto (carpeta data/{g}).'
    ],
    viaLauncherGit: [', synchronisé par git', ', synchronised through git', ', über git synchronisiert', ', sincronizada por git'],
    viaLauncherNoRemote: [', dépôt git sans distant : rien ne part ailleurs',
      ', a git repository with no remote: nothing goes elsewhere',
      ', Git-Repository ohne entferntes: nichts geht anderswohin', ', repositorio git sin remoto: nada sale a otro lugar'
    ],
    viaLauncherNoGit: [' : pas un dépôt git, rien ne part ailleurs', ': not a git repository, nothing goes elsewhere',
      ': kein Git-Repository, nichts geht anderswohin', ': no es un repositorio git, nada sale a otro lugar'
    ],
    viaGithub: ['Échange par le dépôt {p} {r}.', 'Exchange through the {p} repository {r}.',
      'Austausch über das {p}-Repository {r}.',
      'Intercambio por el repositorio {p} {r}.'
    ],
    viaNone: ['Aucun moyen d’échange ici : réglez l’accès ci-dessous ; d’ici là, les données restent sur cet appareil.',
      'No way to exchange here: set the access below; until then, data stay on this device.',
      'Hier kein Austausch möglich: den Zugang unten einstellen; bis dahin bleiben die Daten auf diesem Gerät.',
      'Ningún medio de intercambio aquí: configure el acceso abajo; mientras tanto, los datos se quedan en este dispositivo.'
    ],
    // export / import
    backup: ['Sauvegarde de cet appareil', 'Backup of this device', 'Sicherung dieses Geräts', 'Copia de este dispositivo'],
    backupHint: ['Vos données ne sont gardées que sur cet appareil : sauvegardez-les de temps en temps.',
      'Your data is kept on this device only: back it up from time to time.',
      'Ihre Daten liegen nur auf diesem Gerät: Sichern Sie sie von Zeit zu Zeit.',
      'Sus datos solo se guardan en este dispositivo: haga una copia de vez en cuando.'
    ],
    backupHintShared: ['Vos données sont aussi dans le dépôt : cette sauvegarde sert à reprendre ou à remplacer un appareil.',
      'Your data is also in the repository: this backup is for taking over or replacing a device.',
      'Ihre Daten liegen auch im Repository: Diese Sicherung dient dazu, ein Gerät zu übernehmen oder zu ersetzen.',
      'Sus datos también están en el repositorio: esta copia sirve para retomar o sustituir un dispositivo.'
    ],
    export: ['Sauvegarder', 'Back up', 'Sichern', 'Hacer una copia'],
    import: ['Reprendre une sauvegarde…', 'Restore a backup…', 'Sicherung übernehmen…', 'Recuperar una copia…'],
    replace: ['Remplacer par un fichier…', 'Replace from a file…', 'Durch eine Datei ersetzen…', 'Sustituir por un fichero…'],
    importAsk: [
      'Fusionner la sauvegarde du {d} ? Rien de cet appareil n’est perdu : seul ce qui manque ici ou y est plus ancien est repris.',
      'Merge the backup of {d}? Nothing of this device is lost: only what is missing here or older here is taken.',
      'Die Sicherung vom {d} zusammenführen? Nichts von diesem Gerät geht verloren: nur, was hier fehlt oder älter ist, wird übernommen.',
      '¿Fusionar la copia del {d}? Nada de este dispositivo se pierde: solo se retoma lo que falta aquí o es más antiguo aquí.'
    ],
    replaceAsk: [
      'Remplacer tout ce qui est sur cet appareil par la sauvegarde du {d} ?',
      'Replace everything on this device with the backup of {d}?',
      'Alles auf diesem Gerät durch die Sicherung vom {d} ersetzen?',
      '¿Sustituir todo lo de este dispositivo por la copia del {d}?'
    ],
    // … le deuxième paragraphe de la même question (SOG-0875 : trois paragraphes, pas un bloc ; les mots sont ceux d'avant)
    replaceAskWhat: [
      'Copies, écritures en attente et conflits d’ici seront remplacés ; l’état actuel est d’abord gardé dans une archive datée de cet appareil (les trois dernières sont gardées), que vous pourrez exporter.',
      'This device’s copies, pending writes and conflicts will be replaced; the current state is first kept in a dated archive on this device (the last three are kept), which you can export.',
      'Kopien, ausstehende Änderungen und Konflikte dieses Geräts werden ersetzt; der aktuelle Stand wird zuerst in einem datierten Archiv auf diesem Gerät gesichert (die letzten drei bleiben erhalten), das Sie exportieren können.',
      'Las copias, escrituras pendientes y conflictos de aquí se sustituirán; el estado actual se guarda antes en un archivo con fecha en este dispositivo (se conservan los tres últimos), que podrá exportar.'
    ],
    // la note de fin ne dit que ce qui est arrivé : les écritures en attente et les conflits seulement s'il y en a, ni secondes ni ce que la question a déjà dit (SOG-0875)
    replaced: ['Appareil remplacé par la sauvegarde du {d} : {a} fichier(s)',
      'Device replaced by the backup of {d}: {a} file(s)',
      'Gerät durch die Sicherung vom {d} ersetzt: {a} Datei(en)',
      'Dispositivo sustituido por la copia del {d}: {a} fichero(s)'
    ],
    replacedPending: [', {p} écriture(s) en attente', ', {p} pending write(s)', ', {p} ausstehende Änderung(en)',
      ', {p} escritura(s) pendiente(s)'
    ],
    replacedConflicts: [', {c} conflit(s)', ', {c} conflict(s)', ', {c} Konflikt(e)', ', {c} conflicto(s)'],
    // SOG-0885 : la sauvegarde porte un AUTRE trigramme que cet appareil : elle le remplace, et la question le dit ({a} : celui de la sauvegarde, {b} : celui d'ici)
    replaceAskId: ['L’identité de la sauvegarde ({a}) remplacera celle de cet appareil ({b}).',
      'The identity of the backup ({a}) will replace that of this device ({b}).',
      'Die Identität der Sicherung ({a}) ersetzt die dieses Geräts ({b}).',
      'La identidad de la copia ({a}) sustituirá a la de este dispositivo ({b}).'
    ],
    // … avec un accès au dépôt enregistré sur l'appareil : la phrase dit qu'il reste (la sauvegarde ne le porte jamais : device/keys.json n'y est pas)
    replaceAskIdKeep: [
      'L’identité de la sauvegarde ({a}) remplacera celle de cet appareil ({b}) ; l’accès au dépôt de cet appareil est gardé.',
      'The identity of the backup ({a}) will replace that of this device ({b}); this device’s repository access is kept.',
      'Die Identität der Sicherung ({a}) ersetzt die dieses Geräts ({b}); der Zugang zum Repository dieses Geräts bleibt erhalten.',
      'La identidad de la copia ({a}) sustituirá a la de este dispositivo ({b}); el acceso al repositorio de este dispositivo se conserva.'
    ],
    // le bouton principal de la question du remplacement dit le geste
    replaceGo: ['Remplacer', 'Replace', 'Ersetzen', 'Sustituir'],
    replacedArchive: ['. L’ancien état est gardé dans l’archive du {t}.',
      '. The previous state is kept in the archive of {t}.',
      '. Der bisherige Stand ist im Archiv vom {t} gesichert.',
      '. El estado anterior se guarda en el archivo del {t}.'
    ],
    replacedEnd: ['.', '.', '.', '.'],
    archivesTitle: ['Archives d’avant remplacement (les 3 dernières)', 'Archives from before a replacement (the last 3)',
      'Archive vor einem Ersetzen (die letzten 3)', 'Archivos de antes de un reemplazo (los 3 últimos)'
    ],
    archiveRow: ['{d} · {n} fichier(s)', '{d} · {n} file(s)', '{d} · {n} Datei(en)', '{d} · {n} archivo(s)'],
    archiveExportRow: ['Exporter l’état du {m}', 'Export the state of {m}', 'Zustand vom {m} exportieren',
      'Exportar el estado del {m}'
    ],
    archiveExport: ['Exporter l’archive', 'Export the archive', 'Archiv exportieren', 'Exportar el archivo'],
    archiveFail: [
      'Remplacement annulé : l’état actuel de cet appareil n’a pas pu être gardé dans une archive, rien n’a été remplacé.',
      'Replacement cancelled: the current state of this device could not be kept in an archive, nothing was replaced.',
      'Ersetzen abgebrochen: Der aktuelle Stand dieses Geräts konnte nicht archiviert werden, nichts wurde ersetzt.',
      'Sustitución cancelada: no se pudo guardar el estado actual de este dispositivo en un archivo, no se sustituyó nada.'
    ],
    imported: ['Sauvegarde reprise : {a} ajouté(s), {u} mis à jour, {k} gardé(s) tels quels, {c} conflit(s).',
      'Backup taken: {a} added, {u} updated, {k} kept as they were, {c} conflict(s).',
      'Sicherung übernommen: {a} hinzugefügt, {u} aktualisiert, {k} unverändert behalten, {c} Konflikt(e).',
      'Copia retomada: {a} añadido(s), {u} actualizado(s), {k} conservado(s) tal cual, {c} conflicto(s).'
    ],
    skipped: ['{n} élément(s) du fichier non repris.', '{n} item(s) of the file not taken.',
      '{n} Element(e) der Datei nicht übernommen.', '{n} elemento(s) del fichero no retomado(s).'
    ],
    badFile: ['Ce fichier n’est pas une sauvegarde d’appareil SOG.', 'This file is not a SOG device backup.',
      'Diese Datei ist keine SOG-Gerätesicherung.', 'Este fichero no es una copia de dispositivo SOG.'
    ],
    // assistant de l'administrateur (#settings?card=assistant)
    asTitle: ['Assistant de l’administrateur', 'Administrator’s assistant', 'Assistent des Administrators',
      'Asistente del administrador'
    ],
    asIntro: ['Pour installer la compagnie, suivez ces étapes dans l’ordre : la première à faire a le bouton coloré.',
      'To set the airline up, follow these steps in order: the first one to do has the coloured button.',
      'Um die Fluggesellschaft einzurichten, folgen Sie diesen Schritten der Reihe nach: der erste offene Schritt hat die farbige Schaltfläche.',
      'Para instalar la aerolínea, siga estos pasos en orden: el primero por hacer tiene el botón de color.'
    ],
    asState: {
      done: ['fait', 'done', 'erledigt', 'hecho'],
      todo: ['à faire', 'to do', 'zu tun', 'por hacer'],
      optional: ['facultatif', 'optional', 'optional', 'opcional'],
      unknown: ['inconnu', 'unknown', 'unbekannt', 'desconocido']
    },
    // la branche des données fermée aux Developers : les jetons des pilotes ne pourront pas écrire ; elle s'ouvre dans « Jetons des pilotes »
    asRepoBranch: [
      'La branche {b} est fermée aux Developers : les jetons des pilotes ne pourront pas écrire. Ouvrez-la dans « Jetons des pilotes ».',
      'Branch {b} is closed to Developers: the pilots’ tokens will not be able to write. Open it in “Pilots’ tokens”.',
      'Der Branch {b} ist für Developers gesperrt: Die Token der Piloten können nicht schreiben. Öffnen Sie ihn unter „Token der Piloten“.',
      'La rama {b} está cerrada a los Developers: los tokens de los pilotos no podrán escribir. Ábrala en «Tokens de los pilotos».'
    ],
    asRepo: [
      'Un dépôt git distant pour data/, où la compagnie partage ses données (pour GitLab, avec votre jeton d’administrateur sur ce poste).',
      'A remote git repository for data/, where the airline shares its data (for GitLab, with your administrator token on this workstation).',
      'Ein Git-Remote-Repository für data/, in dem die Fluggesellschaft ihre Daten teilt (bei GitLab mit Ihrem Administrator-Token auf diesem Rechner).',
      'Un repositorio git remoto para data/, donde la aerolínea comparte sus datos (con GitLab, con su token de administrador en este puesto).'
    ],
    asAirline: [
      'Le nom et le site de la compagnie, dans le module Site ; votre trigramme d’administrateur est dans Réglages › Identité.',
      'The airline’s name and site, in the Website module; your administrator trigram is in Settings › Identity.',
      'Name und Website der Fluggesellschaft im Modul Website; Ihr Administrator-Kürzel steht unter Einstellungen › Identität.',
      'El nombre y el sitio de la aerolínea, en el módulo Sitio; su trigrama de administrador está en Ajustes › Identidad.'
    ],
    asBase: ['La base aéronautique : au moins une zone téléchargée, construite et publiée.',
      'The aeronautical base: at least one zone downloaded, built and published.',
      'Die Luftfahrtbasis: mindestens eine Zone heruntergeladen, erstellt und veröffentlicht.',
      'La base aeronáutica: al menos una zona descargada, construida y publicada.'
    ],
    asPilot: ['Un pilote de la compagnie : son jeton de projet, son lien de configuration et le message à lui envoyer.',
      'A pilot of the airline: their project token, their configuration link and the message to send them.',
      'Ein Pilot der Fluggesellschaft: sein Projekt-Token, sein Konfigurationslink und die Nachricht an ihn.',
      'Un piloto de la aerolínea: su token de proyecto, su enlace de configuración y el mensaje que enviarle.'
    ],
    asPilotLater: ['Quand un pilote arrive : son jeton, son lien de configuration et son message se préparent ici.',
      'When a pilot arrives: their token, configuration link and message are prepared here.',
      'Wenn ein Pilot kommt: Token, Konfigurationslink und Nachricht werden hier vorbereitet.',
      'Cuando llega un piloto: su token, su enlace de configuración y su mensaje se preparan aquí.'
    ],
    asPilotSecret: ['Le jeton d’administrateur manque sur ce poste : c’est l’affaire de la première étape.',
      'The administrator token is missing on this workstation: that is the first step’s matter.',
      'Das Administrator-Token fehlt auf diesem Rechner: Das ist Sache des ersten Schritts.',
      'Falta el token de administrador en este puesto: es asunto del primer paso.'
    ],
    asDevices: ['Les tablettes et téléphones du réseau local, ou du relais de la compagnie.',
      'The tablets and phones of the local network, or of the airline’s relay.',
      'Die Tablets und Telefone des lokalen Netzes oder des Relais der Fluggesellschaft.',
      'Las tabletas y teléfonos de la red local, o del relé de la aerolínea.'
    ],
    asKeys: ['Les clés de la compagnie : IVAO et EAD Basic.', 'The airline’s keys: IVAO and EAD Basic.',
      'Die Schlüssel der Fluggesellschaft: IVAO und EAD Basic.',
      'Las claves de la aerolínea: IVAO y EAD Basic.'
    ],
    // l'étape des clés : l'état de chacune, dans les mots de la carte « Clés et services externes » (clé enregistrée / absente ; identifiants enregistrés / absents) ; l'EAD ne sert qu'aux pays lus par l'EAD
    asKeysNow: ['Clés de la compagnie — clé IVAO : {i} · EAD Basic : {e}.', 'The airline’s keys — IVAO key: {i} · EAD Basic: {e}.',
      'Schlüssel der Fluggesellschaft — IVAO-Schlüssel: {i} · EAD Basic: {e}.',
      'Claves de la aerolínea — clave IVAO: {i} · EAD Basic: {e}.'
    ],
    asKeysEad: ['L’EAD Basic n’est utile qu’aux pays lus par l’EAD.',
      'EAD Basic is only useful for the countries read through the EAD.',
      'EAD Basic wird nur für die über das EAD gelesenen Länder gebraucht.',
      'EAD Basic solo sirve para los países que se leen por el EAD.'
    ],
    asIvaoOn: ['enregistrée', 'saved', 'gespeichert', 'guardada'],
    asIvaoOff: ['absente', 'missing', 'fehlt', 'ausente'],
    asEadOn: ['identifiants enregistrés', 'credentials saved', 'Zugangsdaten gespeichert', 'credenciales guardadas'],
    asEadOff: ['identifiants absents', 'credentials missing', 'Zugangsdaten fehlen', 'credenciales ausentes'],
    asFinish: ['L’état de l’installation, tel que le cadre le donne :', 'The state of the installation, as the frame gives it:',
      'Der Zustand der Installation, wie der Rahmen ihn gibt:',
      'El estado de la instalación, tal como lo da el marco:'
    ],
    asGo: {
      repo: ['Régler le dépôt', 'Set the repository', 'Repository einrichten', 'Configurar el repositorio'],
      airline: ['Nommer la compagnie', 'Name the airline', 'Fluggesellschaft benennen', 'Nombrar la aerolínea'],
      base: ['Préparer la base', 'Prepare the base', 'Basis vorbereiten', 'Preparar la base'],
      pilot: ['Ajouter un pilote', 'Add a pilot', 'Piloten hinzufügen', 'Añadir un piloto'],
      devices: ['Voir les appareils', 'See the devices', 'Geräte ansehen', 'Ver los dispositivos'],
      keys: ['Régler les clés', 'Set the keys', 'Schlüssel einrichten', 'Configurar las claves']
    },
    // configuration d'un pilote (frame/settings/config.js)
    joinResume: ['Un assistant est en cours (pas {n} sur {m}) : reprenez-le là où vous en étiez.',
      'An assistant is in progress (step {n} of {m}): resume it where you left it.',
      'Ein Assistent läuft (Schritt {n} von {m}): Setzen Sie ihn dort fort, wo Sie waren.',
      'Hay un asistente en curso (paso {n} de {m}): retómelo donde lo dejó.'
    ],
    joinGo: ['Reprendre', 'Resume', 'Fortsetzen', 'Retomar'],
    cfgJoin: ['Rejoindre la compagnie…', 'Join the airline…', 'Der Fluggesellschaft beitreten…', 'Unirse a la aerolínea…'],
    // presse-papiers indisponible (appareil appairé en http) : le texte est montré sélectionné
    cfgTitle: ['Configuration reçue', 'Configuration received', 'Erhaltene Konfiguration', 'Configuración recibida'],
    cfgBadSchema: ['Ce fichier n’est pas une configuration SOG (schéma « {s} ») : rien n’est changé.',
      'This file is not a SOG configuration (schema “{s}”): nothing is changed.',
      'Diese Datei ist keine SOG-Konfiguration (Schema „{s}“): Nichts wird geändert.',
      'Este archivo no es una configuración SOG (esquema «{s}»): no se cambia nada.'
    ],
    cfgBadField: ['Configuration refusée : {f} invalide. Rien n’est changé.',
      'Configuration refused: {f} is invalid. Nothing is changed.',
      'Konfiguration abgelehnt: {f} ist ungültig. Nichts wird geändert.',
      'Configuración rechazada: {f} no es válido. No se cambia nada.'
    ],
    close: ['Fermer', 'Close', 'Schließen', 'Cerrar'],
    needRemote: [
      'À plusieurs par git, il faut un dépôt distant pour data/ : l’administrateur le règle dans Administration › « Dépôt distant de data/ » (niveau Complet).',
      'Several users through git need a remote repository for data/: the administrator sets it in Administration › “Remote repository of data/” (Full level).',
      'Mehrere Nutzer über git brauchen ein entferntes Repository für data/: der Administrator stellt es unter Verwaltung › „Entferntes Repository von data/“ ein (Stufe Vollständig).',
      'Varios usuarios por git necesitan un repositorio remoto para data/: el administrador lo configura en Administración › «Repositorio remoto de data/» (nivel Completo).'
    ],
    // « base absente » : la phrase et le geste sont ceux d'AeroDB (baseAbsent), comme Données et Carburant ; Réglages n'ajoute que celle-ci
    noBases: ['Vous pouvez aussi régler ci-dessus l’accès au dépôt des données.',
      'You can also set the access to the data repository above.',
      'Sie können auch oben den Zugang zum Datenrepository einstellen.',
      'También puede configurar arriba el acceso al repositorio de datos.'
    ],
    // données hors ligne
    zonesState: ['{p} zone(s) publiée(s), {l} ouverte(s) sur cet appareil{c}', '{p} published zone(s), {l} open on this device{c}',
      '{p} veröffentlichte Zone(n), {l} auf diesem Gerät geöffnet{c}',
      '{p} zona(s) publicada(s), {l} abierta(s) en este dispositivo{c}'
    ],
    cycle: [', cycle {c}', ', cycle {c}', ', Zyklus {c}', ', ciclo {c}'],
    zonesNone: ['aucune base publiée lue pour l’instant', 'no published base read yet', 'noch keine veröffentlichte Basis gelesen',
      'ninguna base publicada leída por ahora'
    ],
    zoneHint: [
      'Garder une zone la télécharge entière (France : environ 6,2\u00a0Mio), de préférence en Wi-Fi ; une zone servie normalement n’est gardée qu’en partie.',
      'Keeping a zone downloads it whole (France: about 6.2\u00a0MiB), preferably on Wi-Fi; a zone used normally is kept only in part.',
      'Eine Zone behalten lädt sie ganz herunter (Frankreich: etwa 6,2\u00a0MiB), am besten im WLAN; eine normal genutzte Zone ist nur teilweise gespeichert.',
      'Guardar una zona la descarga entera (Francia: unos 6,2\u00a0MiB), mejor por wifi; una zona usada normalmente solo se guarda en parte.'
    ],
    // la case « tenir ma base à jour d'office » (l'ergonome, 31 déc. 2026) : décochée, rien n'est relu sans le geste et un cycle plus récent n'est plus signalé ; par appareil (device/settings.json, clé autoBase)
    autoBase: ['Tenir ma base à jour d’office', 'Keep my base up to date automatically', 'Meine Basis automatisch aktuell halten',
      'Mantener mi base al día automáticamente'
    ],
    autoBaseSay: [
      'Décochée : votre base n’est mise à jour qu’à votre geste et un cycle plus récent n’est plus signalé. Les données gardées restent utilisables. La météo et les routes NAT du jour ne dépendent pas de cette case.',
      'Unticked: your base is updated only at your request, and a newer cycle is no longer flagged. The data you keep stays usable. The day’s weather and NAT tracks do not depend on this box.',
      'Nicht angekreuzt: Ihre Datenbasis wird nur auf Ihre Anforderung aktualisiert, und ein neuerer Zyklus wird nicht mehr gemeldet. Die behaltenen Daten bleiben nutzbar. Das Wetter und die NAT-Routen des Tages hängen nicht von diesem Kästchen ab.',
      'Desmarcada: su base solo se actualiza cuando usted lo pide y ya no se señala un ciclo más reciente. Los datos guardados siguen siendo utilizables. La meteorología y las rutas NAT del día no dependen de esta casilla.'
    ],
    zoneState: {
      absent: ['pas sur cet appareil', 'not on this device', 'nicht auf diesem Gerät', 'no está en este dispositivo'],
      partial: ['en partie sur cet appareil', 'partly on this device', 'teilweise auf diesem Gerät', 'en parte en este dispositivo'],
      complete: ['gardée hors ligne', 'kept offline', 'offline gespeichert', 'guardada sin conexión'],
      unknown: ['état inconnu', 'state unknown', 'Status unbekannt', 'estado desconocido']
    },
    zoneLine: ['{s} · cycle {c} · {k} sur {p}', '{s} · cycle {c} · {k} of {p}', '{s} · Zyklus {c} · {k} von {p}',
      '{s} · ciclo {c} · {k} de {p}'
    ],
    keep: ['Garder hors ligne', 'Keep offline', 'Offline behalten', 'Guardar sin conexión'],
    release: ['Libérer', 'Free', 'Freigeben', 'Liberar'],
    kept: ['Zone {z} gardée hors ligne ({k} lus).', 'Zone {z} kept offline ({k} read).',
      'Zone {z} offline gespeichert ({k} gelesen).',
      'Zona {z} guardada sin conexión ({k} leídos).'
    ],
    keptFailed: ['Zone {z} : {n} fichier(s) non lu(s) (hors ligne ?).', 'Zone {z}: {n} file(s) not read (offline?).',
      'Zone {z}: {n} Datei(en) nicht gelesen (offline?).', 'Zona {z}: {n} fichero(s) no leído(s) (¿sin conexión?).'
    ],
    zoneFail: ['Zone {z} : l’opération n’a pas abouti. Réessayez.', 'Zone {z}: the operation did not complete. Try again.',
      'Zone {z}: Der Vorgang ist nicht gelungen. Versuchen Sie es erneut.',
      'Zona {z}: la operación no se completó. Inténtelo de nuevo.'
    ],
    released: ['Zone {z} libérée sur cet appareil.', 'Zone {z} freed on this device.', 'Zone {z} auf diesem Gerät freigegeben.',
      'Zona {z} liberada en este dispositivo.'
    ],
    aircraftDb: ['Base des aéronefs', 'Aircraft base', 'Flugzeugbasis', 'Base de aeronaves'],
    aircraftLine: ['{s} · {n} types', '{s} · {n} types', '{s} · {n} Typen', '{s} · {n} tipos'],
    storageState: ['{u} utilisé(s) sur {q}', '{u} used of {q}', '{u} von {q} belegt', '{u} usado(s) de {q}'],
    unknown: ['inconnu', 'unknown', 'unbekannt', 'desconocido'],
    // clé météo de l'appareil (TAF par avwx.rest sans lanceur ; frame lot 12 : weatherKey du contexte)
    ivaoHint: [
      'Relie cet appareil à votre compte IVAO par le relais de la compagnie : l’appli lit alors vos vols sur le tracker d’IVAO directement. Le relais garde le secret de l’application ; votre jeton reste sur cet appareil, jamais dans une sauvegarde.',
      'Links this device to your IVAO account through the airline’s relay: the app then reads your flights on IVAO’s tracker directly. The relay keeps the application’s secret; your token stays on this device, never in a backup.',
      'Verbindet dieses Gerät über das Relais der Fluggesellschaft mit Ihrem IVAO-Konto: Die App liest dann Ihre Flüge direkt im IVAO-Tracker. Das Relais verwahrt das Geheimnis der Anwendung; Ihr Token bleibt auf diesem Gerät, nie in einer Sicherung.',
      'Vincula este dispositivo a su cuenta IVAO por el relé de la aerolínea: la aplicación lee entonces sus vuelos en el tracker de IVAO directamente. El relé guarda el secreto de la aplicación; su token se queda en este dispositivo, nunca en una copia de seguridad.'
    ],
    ivaoOn: ['Relié (jeton valable jusqu’au {d}, renouvelé de lui-même).', 'Linked (token valid until {d}, renewed by itself).',
      'Verbunden (Token gültig bis {d}, erneuert sich selbst).', 'Vinculado (token válido hasta el {d}, se renueva solo).'
    ],
    ivaoOff: ['Non relié.', 'Not linked.', 'Nicht verbunden.', 'No vinculado.'],
    ivaoConnect: ['Se connecter à IVAO', 'Sign in to IVAO', 'Bei IVAO anmelden', 'Iniciar sesión en IVAO'],
    ivaoAgain: ['Se reconnecter à IVAO', 'Sign in to IVAO again', 'Erneut bei IVAO anmelden', 'Volver a iniciar sesión en IVAO'],
    ivaoOut: ['Délier', 'Unlink', 'Trennen', 'Desvincular'],
    ivaoOutAsk: ['Délier le compte IVAO de cet appareil ? Le jeton est effacé d’ici.',
      'Unlink the IVAO account from this device? The token is erased here.',
      'Das IVAO-Konto von diesem Gerät trennen? Das Token wird hier gelöscht.',
      '¿Desvincular la cuenta IVAO de este dispositivo? El token se borra aquí.'
    ],
    ivaoRevoked: ['Compte IVAO délié : IVAO a retiré l’accès de l’application.',
      'IVAO account unlinked: IVAO withdrew the application’s access.',
      'IVAO-Konto getrennt: IVAO hat der Anwendung den Zugriff entzogen.',
      'Cuenta IVAO desvinculada: IVAO retiró el acceso de la aplicación.'
    ],
    ivaoOutManual: ['Compte IVAO délié sur cet appareil. Retirez aussi l’accès de l’application dans votre compte IVAO.',
      'IVAO account unlinked on this device. Also withdraw the application’s access in your IVAO account.',
      'IVAO-Konto auf diesem Gerät getrennt. Entziehen Sie der Anwendung auch in Ihrem IVAO-Konto den Zugriff.',
      'Cuenta IVAO desvinculada en este dispositivo. Retire también el acceso de la aplicación en su cuenta IVAO.'
    ],
    ivaoNoAppHere: [
      'Pas encore d’application IVAO sur ce poste : le lanceur est bien là, il lui manque le fichier secrets/ivao_oauth.json.',
      'No IVAO application on this workstation yet: the launcher is there, it lacks the file secrets/ivao_oauth.json.',
      'Noch keine IVAO-Anwendung auf diesem Arbeitsplatz: Der Starter ist da, ihm fehlt die Datei secrets/ivao_oauth.json.',
      'Todavía no hay aplicación IVAO en este puesto: el lanzador está, le falta el archivo secrets/ivao_oauth.json.'
    ],
    ivaoNoAppRelay: [
      'Pas encore d’application IVAO sur le relais de la compagnie : il lui manque le fichier secrets/ivao_oauth.json (l’administrateur le pose).',
      'No IVAO application on the airline’s relay yet: it lacks the file secrets/ivao_oauth.json (the administrator sets it).',
      'Noch keine IVAO-Anwendung auf dem Relais der Fluggesellschaft: Ihm fehlt die Datei secrets/ivao_oauth.json (der Administrator legt sie an).',
      'Todavía no hay aplicación IVAO en el relé de la aerolínea: le falta el archivo secrets/ivao_oauth.json (lo pone el administrador).'
    ],
    ivaoAppLink: ['Régler l’application IVAO (Administration)', 'Set the IVAO application (Administration)',
      'IVAO-Anwendung einrichten (Verwaltung)', 'Configurar la aplicación IVAO (Administración)'
    ],
    ivaoErr: ['Connexion à IVAO impossible ({e}).', 'IVAO sign-in impossible ({e}).', 'IVAO-Anmeldung unmöglich ({e}).',
      'Inicio de sesión en IVAO imposible ({e}).'
    ],
    wx: ['Clé météo (TAF, avwx.rest)', 'Weather key (TAF, avwx.rest)', 'Wetterschlüssel (TAF, avwx.rest)',
      'Clave meteorológica (TAF, avwx.rest)'
    ],
    wxHint: [
      'Le METAR marche sans clé. Le TAF, sans lanceur, demande une clé personnelle d’avwx.rest (gratuite) : gardée sur cet appareil seulement, jamais dans le dépôt ni dans une sauvegarde, jamais réaffichée.',
      'METAR works without a key. TAF, without a launcher, needs a personal avwx.rest key (free): kept on this device only, never in the repository nor in a backup, never shown again.',
      'METAR funktioniert ohne Schlüssel. TAF braucht ohne Starter einen persönlichen avwx.rest-Schlüssel (kostenlos): nur auf diesem Gerät gespeichert, nie im Repository oder in einer Sicherung, nie wieder angezeigt.',
      'El METAR funciona sin clave. El TAF, sin lanzador, requiere una clave personal de avwx.rest (gratuita): guardada solo en este dispositivo, nunca en el repositorio ni en una copia, nunca vuelta a mostrar.'
    ],
    wxLauncher: ['Inutile ici : la page est servie par un lanceur, qui fournit le TAF.',
      'Not needed here: the page is served by a launcher, which provides the TAF.',
      'Hier nicht nötig: Die Seite wird von einem Starter bedient, der das TAF liefert.',
      'Innecesaria aquí: la página la sirve un lanzador, que proporciona el TAF.'
    ],
    wxSet: ['Clé enregistrée sur cet appareil.', 'Key saved on this device.', 'Schlüssel auf diesem Gerät gespeichert.',
      'Clave guardada en este dispositivo.'
    ],
    wxNone: ['Aucune clé sur cet appareil.', 'No key on this device.', 'Kein Schlüssel auf diesem Gerät.',
      'Ninguna clave en este dispositivo.'
    ],
    wxKey: ['Clé personnelle avwx.rest', 'Personal avwx.rest key', 'Persönlicher avwx.rest-Schlüssel', 'Clave personal de avwx.rest'],
    wxSignup: ['Créer une clé sur avwx.rest ↗', 'Create a key on avwx.rest ↗', 'Schlüssel auf avwx.rest erstellen ↗',
      'Crear una clave en avwx.rest ↗'
    ],
    wxOk: ['Clé valide : avwx.rest répond ({s}).', 'Key valid: avwx.rest answers ({s}).',
      'Schlüssel gültig: avwx.rest antwortet ({s}).',
      'Clave válida: avwx.rest responde ({s}).'
    ],
    wxKeySet: ['clé enregistrée — vide : inchangée', 'key saved — empty: unchanged', 'Schlüssel gespeichert — leer: unverändert',
      'clave guardada — vacío: sin cambios'
    ],
    wxNoKey: ['Aucune clé enregistrée sur cet appareil.', 'No key saved on this device.',
      'Kein Schlüssel auf diesem Gerät gespeichert.',
      'Ninguna clave guardada en este dispositivo.'
    ],
    wxRefused: ['Clé refusée par avwx.rest ({s}) : vérifiez-la ou créez-en une nouvelle.',
      'Key refused by avwx.rest ({s}): check it or create a new one.',
      'Schlüssel von avwx.rest abgelehnt ({s}): prüfen oder einen neuen erstellen.',
      'Clave rechazada por avwx.rest ({s}): compruébela o cree una nueva.'
    ],
    wxHttp: ['avwx.rest répond {s} : réessayez plus tard.', 'avwx.rest answers {s}: try again later.',
      'avwx.rest antwortet {s}: später erneut versuchen.',
      'avwx.rest responde {s}: vuelva a intentarlo más tarde.'
    ],
    // « Vider les copies du dépôt » (SOG-0324, nommé ainsi le 21 déc. 2026 : « Repartir de zéro » est le nom du geste qui repart vraiment de zéro) : ne vide que ce que l'appareil sait relire du dépôt, jamais ce qu'il est seul à porter
    resetTitle: ['Vider les copies du dépôt', 'Empty the repository copies', 'Repository-Kopien leeren',
      'Vaciar las copias del repositorio'
    ],
    resetHint: [
      'En cas de doute : vide les copies des fichiers du dépôt que cet appareil sait relire (bases, références), puis les relit. Jamais vos envois en attente, votre profil (trigramme, accès), vos réglages, vos brouillons ni vos documents.',
      'When in doubt: empties the copies of repository files that this device can read again (bases, references), then reads them again. Never your waiting sends, your profile (trigram, access), your settings, your drafts or your documents.',
      'Im Zweifel: leert die Kopien von Repository-Dateien, die dieses Gerät wieder lesen kann (Basen, Referenzen), und liest sie neu. Nie Ihre wartenden Sendungen, Ihr Profil (Trigramm, Zugang), Ihre Einstellungen, Entwürfe oder Dokumente.',
      'En caso de duda: vacía las copias de archivos del repositorio que este dispositivo puede volver a leer (bases, referencias) y las relee. Nunca sus envíos en espera, su perfil (trigrama, acceso), sus ajustes, sus borradores ni sus documentos.'
    ],
    resetBtn: ['Vider les copies', 'Empty the copies', 'Kopien leeren', 'Vaciar las copias'],
    resetAllTitle: ['Tout réinitialiser sur cet appareil', 'Reset everything on this device', 'Alles auf diesem Gerät zurücksetzen',
      'Restablecer todo en este dispositivo'
    ],
    resetAllHint: [
      'Revenir comme au premier démarrage : votre profil, vos réglages, vos documents et les copies de cet appareil. Le poste n’est pas touché ; un appareil appairé devra l’être de nouveau.',
      'Back to the first start: your profile, settings, documents and the copies of this device. The workstation is not touched; a paired device will have to be paired again.',
      'Zurück zum ersten Start: Ihr Profil, Ihre Einstellungen, Ihre Dokumente und die Kopien dieses Geräts. Der Rechner wird nicht angetastet; ein gekoppeltes Gerät muss erneut gekoppelt werden.',
      'Volver al primer inicio: su perfil, sus ajustes, sus documentos y las copias de este dispositivo. El equipo no se toca; un dispositivo emparejado tendrá que emparejarse de nuevo.'
    ],
    resetAllBtn: ['Tout réinitialiser', 'Reset everything', 'Alles zurücksetzen', 'Restablecer todo'],
    resetAsk0: [
      '{n} copies relues du dépôt ({mb} Mo) seront vidées puis relues. Vos envois en attente, votre profil (trigramme, accès), vos réglages, vos brouillons et vos documents restent. Continuer ?',
      '{n} copies read from the repository ({mb} MB) will be emptied, then read again. Your waiting sends, profile (trigram, access), settings, drafts and documents stay. Continue?',
      '{n} aus dem Repository gelesene Kopien ({mb} MB) werden geleert und neu gelesen. Ihre wartenden Sendungen, Ihr Profil (Trigramm, Zugang), Ihre Einstellungen, Entwürfe und Dokumente bleiben. Fortfahren?',
      'Se vaciarán y releerán {n} copias leídas del repositorio ({mb} MB). Sus envíos en espera, perfil (trigrama, acceso), ajustes, borradores y documentos se quedan. ¿Continuar?'
    ],
    resetAsk1: [
      '{n} copies relues du dépôt ({mb} Mo) seront vidées puis relues ; vos {p} envoi(s) en attente partent d’abord. Votre profil (trigramme, accès), vos réglages, vos brouillons et vos documents restent. Continuer ?',
      '{n} copies read from the repository ({mb} MB) will be emptied, then read again; your {p} waiting send(s) go first. Your profile (trigram, access), settings, drafts and documents stay. Continue?',
      '{n} aus dem Repository gelesene Kopien ({mb} MB) werden geleert und neu gelesen; Ihre {p} wartende(n) Sendung(en) gehen zuerst raus. Ihr Profil (Trigramm, Zugang), Ihre Einstellungen, Entwürfe und Dokumente bleiben. Fortfahren?',
      'Se vaciarán y releerán {n} copias leídas del repositorio ({mb} MB); sus {p} envío(s) en espera salen primero. Su perfil (trigrama, acceso), sus ajustes, borradores y documentos se quedan. ¿Continuar?'
    ],
    resetNone: ['Rien à vider : cet appareil ne garde aucune copie à relire.',
      'Nothing to empty: this device keeps no copy to read again.', 'Nichts zu leeren: dieses Gerät hält keine Kopie zum Neulesen.',
      'Nada que vaciar: este dispositivo no guarda ninguna copia para releer.'
    ],
    resetHeld: ['Des envois en attente n’ont pas pu partir : rien n’a été vidé.',
      'Some waiting sends could not go out: nothing was emptied.',
      'Einige wartende Sendungen konnten nicht raus: es wurde nichts geleert.',
      'Algunos envíos en espera no pudieron salir: no se vació nada.'
    ],
    resetOffline: ['Rien n’a été vidé : pas de réseau pour relire les fichiers du dépôt.',
      'Nothing was emptied: no network to read the repository files again.',
      'Es wurde nichts geleert: kein Netz, um die Repository-Dateien neu zu lesen.',
      'No se vació nada: no hay red para releer los archivos del repositorio.'
    ],
    resetDone: ['{n} copies vidées ; elles sont relues du dépôt à la demande.',
      '{n} copies emptied; they are read again from the repository on demand.',
      '{n} Kopien geleert; sie werden bei Bedarf neu aus dem Repository gelesen.',
      '{n} copias vaciadas; se releen del repositorio cuando hacen falta.'
    ],
    wxEraseAsk: ['Effacer la clé météo de cet appareil ?', 'Erase the weather key from this device?',
      'Den Wetterschlüssel von diesem Gerät löschen?',
      '¿Borrar la clave meteorológica de este dispositivo?'
    ],
  });

  /** Taille lisible dans la langue de l'appli (t : textes du cadre, lang : sa langue) : la fonction du cadre (kit.js size) ; '?' sans nombre. */
  const bytes = (n, t, lang) => Number.isFinite(n) ? window.SogSettingsKit.size(n, t, lang) : '?';

  /** Lecture JSON d'une clé de localStorage ; null si absente ou illisible. */
  const lsJson = k => {
    try {
      return JSON.parse(localStorage.getItem(k) || 'null');
    } catch {
      return null;
    }
  };
  /** Réglages V2 de cette origine : { identity, access } (champs vides retirés) ; null s'il n'y a rien. */
  function v2Settings() {
    const p = lsJson('missionReportingConfig:v1') || {},
      g = lsJson('githubData:v1') || {};
    const identity = Object.fromEntries(Object.entries({
      trigram: String(p.trigram || '').toUpperCase(),
      ivao: String(p.ivaoId || ''),
      vatsim: String(p.vatsimId || ''),
      simbrief: String(p.simbriefUser || '')
    }).filter(([, v]) => v));
    const access = g.repo && g.token ? {
      repo: g.repo,
      branch: g.branch || 'main',
      token: g.token
    } : null;
    return Object.keys(identity).length || access ? {
      identity,
      access
    } : null;
  }

  /** Routage de la configuration d'un pilote : `?config=` (lien reçu : vérifié, assistant commencé, ou carte de refus), l'état de l'assistant (`SogJoin.load`)
   *  et, si l'adresse porte `?join=`, l'assistant lui-même à la place des cartes ({ page } : le dessin est fini) ; sinon { inErr, join, jd, access } pour les cartes.
   *  base : { t, FD, fld, L, remote, gitState, q }, ce que render a lu du contexte. */
  async function routeJoin(view, c, base) {
    const {
      t,
      FD,
      fld,
      L,
      remote,
      gitState,
      q
    } = base;
    let inErr = '';
    if (q.get('config') && window.SogConfig && window.SogJoin) {
      try {
        const r = await P.actions.readConfigLink(q.get('config'));
        if (!r) inErr = t(T.cfgBadFile);
        else if (r.ok) {
          await SogJoin.start(c.own, r.cfg);
          history.replaceState(null, '', `${location.pathname}${location.search}#settings?join=1`);
        } else inErr = P.actions.cfgError(r, t);
      } catch {
        inErr = t(T.cfgBadFile);
      }
    }
    const join = window.SogJoin ? await SogJoin.load(c.own) : {},
      jd = join.cfg?.data;
    // accès que la configuration réglerait sur cet appareil : same / other (data/ du lanceur déjà un dépôt), clone / adopt
    // (par le lanceur), github (transport de l'appareil : GitHub ou une instance GitLab, il n'en connaît que ces deux), nodata
    const access = !jd ? 'nodata' : L ? (gitState === 'repo' ? (sameRepo(remote?.url, SogConfig.cloneUrl(jd)) ? 'same' : 'other') :
      gitState === 'absent' ? 'clone' : 'adopt') : 'github';
    if (window.SogJoin && /[?&](join|import)=/.test(location.hash)) return {
      page: SogJoin.render(view, {
        t,
        esc,
        fld,
        own: c.own,
        FD,
        c,
        access,
        remote,
        L,
        setup,
        confirmOpen,
        airlineDoc,
        AIRLINE,
        howtoHtml,
        copy,
        copyShown: T.copyShown,
        pick: () => P.actions.pickConfig(c, view),
        paste: text => P.actions.joinFromLink(c, text, view)
      })
    };
    return {
      inErr,
      join,
      jd,
      access
    };
  }

  /** Pose la page : le panneau d'aide, les groupes ou la seule carte demandée par l'adresse, leur câblage. env : le contexte de l'écran ; cards : les cartes déjà construites ;
   *  parts : { addPilotOut, edgeShow, runwayZoom }, ce que la carte Administration reçoit de plus. */
  async function placePage(env, cards, parts) {
    const {
      view,
      c,
      t,
      L,
      lvl,
      focus,
      only
    } = env;
    const {
      addPilotOut,
      edgeShow,
      runwayZoom
    } = parts;
    const help = await c.helpPanel?.().catch(() => null);
    const adminHtml = lvl === 3 || focus === 'admin' ? P.admin.adminCard(t, L, {
      addPilot: addPilotOut,
      edge: edgeShow,
      runway: runwayZoom,
      costs: only ? '' : P.admin
        .costsSlot, // le volet « Coûts et maintenance » (SOG-0991) : son emplacement seulement ; le fichier de la compagnie est lu à l'ouverture du volet, jamais avant le premier dessin (SOG-0133)
      remote: L ? P.launcher.remoteHtml(env) : '',
      keys: L ? P.launcher.keysHtml(env) : '',
      folders: L ? P.launcher.foldersHtml(env) : '',
      hosts: L ? P.launcher.hostsHtml(env) : '',
      update: L ? P.launcher.updateHtml(env) : '',
      stop: L ? P.launcher.stopHtml(env) : '',
      postWhy: L?.lan ? await P.launcher.notHereWords().catch(() => null) :
        null // un appareil appairé : la raison des lignes du poste seulement (admin_links.js, `poste`)
    }, only) : '';
    // assistant « Application IVAO (connexion des pilotes) » : groupe Administration, avec un lanceur, au niveau Complet ou atteint
    // par son adresse (#settings?card=ivaoapp)
    const ivaoApp = L && !only && (lvl === 3 || focus === 'ivaoapp') ? P.launcher.ivaoAppHtml(env) : '';
    const all = [...cards, P.diagnostic.aboutHtml(env), adminHtml, ivaoApp],
      one = focus ? P.groups.pick(all, focus) : '';
    // carte demandée par l'adresse : elle seule, sous « ← Réglages » ; sinon la liste, rangée selon le niveau
    // un jeton expiré : la phrase en TÊTE de l'écran, rouge, tant qu'il n'est pas renouvelé (SOG-0362)
    const TE = window.SogSettingsKit.expiry?.(),
      own = TE ? TE.readCache().own : null,
      gone = own && TE.stateOf(own.expiresAt)?.level === 'expired' ? TE.stateOf(own.expiresAt) : null,
      banner = gone ? `<p class="f-warn" data-token-expired role="alert"><b>${esc(t(TE.TX.shortExpired))}</b> ${esc(TE.ownText('expired', own.kind, t, { d: FrameDayText.long(gone.date, t), p: P.where.providerName(env) }))}</p>` : '';
    // arrivé par la pastille d'un travail : « ← Retour » du bloc d'état ramène à l'écran d'origine, « ← Réglages » n'est pas dessiné (deux retours l'un sous l'autre)
    reconcile(view, one ? `<h1>${esc(t(T.title))}</h1>${focus === 'status' && window.FrameJobsPill?.hasBack() ? '' : `<p><a class="f-btn" href="#settings" data-settings-back>${esc(t(T.backToList))}</a></p>`}${one}` :
      `<h1>${esc(t(T.title))}</h1>${banner}<p class="f-muted">${esc(t(T.intro))}</p>${P.groups.arrange(all, t, lvl, lvl < 3 && !!L && !L.lan)}`);
    P.groups.wireGroups(view);
    if (help && !one)(view.querySelector('details.f-group[data-group="start"]') || view.querySelector('[data-card="status"]') || view
      .querySelector('h1 + p'))?.after(help); // « Comment s'en servir » : sous « Mise en route » (SOG-0320)
  }

  // ---- le second dessin ne touche que ce qui change (SOG-0172, règle 22) : le HTML de l'écran est construit dans un conteneur à part, puis comparé au contenu posé ; un bloc dont le HTML construit est le même garde son nœud (et ce que les
  // peintres vivants y ont écrit), un groupe est gardé (son état ouvert) et ses cartes comparées une à une ; seuls les blocs qui ont changé sont remplacés. Clé d'un bloc : sa carte (data-card) ou son groupe (data-group).
  const keyOf = e => e.dataset?.card ? `c:${e.dataset.card}` : e.dataset?.group ? `g:${e.dataset.group}` : '';
  const stamp = root => {
    for (const e of root.children) e.__gen = e.outerHTML; // le HTML construit, tel qu'il est avant que quoi que ce soit n'y écrive
  };

  // une carte que le cadre peint lui-même (c.status.bind : ses lignes arrivent du lanceur, de la base, des Travaux… après le premier dessin) garde son nœud : son HTML construit
  // change d'un dessin à l'autre sans que la carte ait à être remplacée, le peintre vivant la met à jour (SOG-0916 : la ligne « Travaux du lanceur » arrive à la lecture de la liste)
  const LIVE = new Set(['c:status']);

  function merge(oldP, newP) {
    const pool = [...oldP.children],
      out = [];
    for (const n of [...newP.children]) {
      const k = keyOf(n),
        same = pool.find(o => keyOf(o) === k && (o.__gen === n.__gen || LIVE.has(k)));
      if (same) {
        pool.splice(pool.indexOf(same), 1);
        out.push(same);
        continue;
      }
      const grp = k.startsWith('g:') ? pool.find(o => keyOf(o) === k) : null;
      if (grp) { // un groupe qui reste : son nœud (et son pli) est gardé, ses cartes sont comparées
        pool.splice(pool.indexOf(grp), 1);
        stamp(n);
        merge(grp, n);
        grp.__gen = n.__gen;
        out.push(grp);
        continue;
      }
      if (k.startsWith('g:')) stamp(n); // un groupe posé tel quel : ses cartes sont marquées pour le prochain dessin
      out.push(n);
    }
    if (out.length !== oldP.children.length || out.some((e, i) => e !== oldP.children[i])) oldP.replaceChildren(...out);
  }
  /** Pose `html` dans `view` en gardant les nœuds des blocs inchangés ; au premier dessin (vue vide) tout est posé. */
  function reconcile(view, html) {
    const tmp = document.createElement('div');
    tmp.innerHTML = html;
    stamp(tmp);
    merge(view, tmp);
  }

  /** Rien ne bouge sous le doigt (SOG-0342) : Safari sur téléphone n'ancre pas le défilement, donc un bloc AU-DESSUS de ce qu'on lit qui change de hauteur (le bloc d'état, les données hors ligne, la synchronisation :
   *  un passage, une attente de limite, une erreur) pousse la page. Chaque carte et chaque pli de l'écran est observé ; quand l'un d'eux, tout entier au-dessus du bord haut de l'écran, change de hauteur, le
   *  défilement est ajusté de la même quantité (un seul ajustement par lot de changements). Un bloc que l'écran coupe par le haut ou qui est dessous ne déplace rien : rien à compenser. Idempotent par vue. */
  function keepPlace(view) {
    if (!window.ResizeObserver) return;
    const seen = view.__keepPlace ||= {
      heights: new WeakMap(),
      ro: new ResizeObserver(entries => {
        let shift = 0;
        for (const e of entries) {
          const h = e.borderBoxSize?.[0]?.blockSize ?? e.contentRect.height,
            was = seen.heights.get(e.target);
          seen.heights.set(e.target, h);
          if (was === undefined || was === h || !e.target.isConnected) continue;
          // sa base AVANT le changement : si elle était déjà au-dessus du bord haut de l'écran, ce qui se lit a glissé de la différence
          if (e.target.getBoundingClientRect().bottom - (h - was) <= 0) shift += h - was;
        }
        if (shift) scrollBy(0, shift);
      })
    };
    for (const el of view.querySelectorAll('[data-card], details.f-group')) seen.ro.observe(el);
  }

  /** État vivant de la carte Données hors ligne : zones publiées ou ouvertes, stockage du navigateur, puis la liste des zones (paintZones) et le diagnostic du cadre. */
  async function paintOffline(env) {
    const {
      view,
      c,
      t,
      autoBase
    } = env;
    const dl = view.querySelector('[data-offline]'),
      a = c.aerodb(),
      s = a ? await a.status().catch(() => null) : null;
    const pub = s?.published ? Object.keys(s.published).length : 0,
      open = s ? Object.keys(s.loaded || {}).length : 0;
    const zones = pub || open ? t(T.zonesState, {
      p: pub,
      l: open,
      c: s.cycle ? t(T.cycle, {
        c: s.cycle
      }) : ''
    }) : t(T.zonesNone);
    const est = await navigator.storage?.estimate?.().catch(() => null);
    if (dl) dl.innerHTML = `<dt>${esc(t(T.zones))}</dt><dd>${esc(zones)}</dd><dt>${esc(t(T.storage))}</dt><dd>${esc(est ? t(T.storageState, { u: bytes(est.usage, t, c.lang), q: bytes(est.quota, t, c.lang) }) : t(T.unknown))}</dd>`;
    const none = view.querySelector('[data-nobase]');
    // le bloc complet d'AeroDB (21 déc. 2026, l'ergonome) : `baseAbsent({ home })`, `home` = le terrain habituel de l'Identité ('' sans) ; sans terrain, le geste est « Indiquer mon terrain habituel »,
    // avec un terrain « Mettre à jour ma base » (AeroDBBaseAbsent.paint dessine l'état « périmée » ou « à mettre à jour ») ; la phrase est la même qu'ailleurs
    if (none) a?.baseAbsent?.({
      home: typeof c.identity?.()?.home === 'string' ? c.identity().home : ''
    }).then(x => {
      // décochée (« Tenir ma base à jour d'office »), seule la FRAÎCHEUR n'est plus signalée ici (`why: 'cycle'` de baseAbsent : tout est tenu, d'un cycle passé) ; un MANQUE garde son bloc et son bouton (`why: 'missing'` : un pays jamais construit ; une base absente) — l'ergonome, 31 déc.
      if (x && x.state === 'stale' && x.why === 'cycle' && !autoBase) none.innerHTML =
        ''; // rien : ni le bloc, ni l'avertissement « aucune base » (la base est tenue, d'un cycle passé)
      else if (x && (x.state === 'stale' || x.canUpdate) && window.AeroDBBaseAbsent?.paint) window
        .AeroDBBaseAbsent.paint(none, x, {
          tt: t,
          esc,
          api: a.api || a,
          // le lanceur comme un module le reçoit : info(), request(), et les travaux du poste (regen/job) quand il y en a
          launcher: {
            ...(c.jobs?.() || {}),
            info: () => c.launcher?.() || null,
            request: c.launcherRequest
          }
        });
      else if (x) none.innerHTML =
        `<p class="f-warn">${esc(t(x.text))}</p>${x.action ? `<p data-build><a class="f-btn" href="${esc(t(x.action.href))}"${x.action.newTab ? ' target="_blank" rel="noopener"' : ''}>${esc(t(x.action.label))}</a></p>` : ''}<p class="f-muted">${esc(t(T.noBases))}</p>`;
    }).catch(() => {});
    paintZones(env);
    P.space?.paint(env).catch(() => {}); // la ligne « Sur le poste (lanceur) » (SOG-0903) : avec un lanceur, sans attendre sa lecture
    await P.diagnostic.live(env, est); // diagnostic du cadre, lisible et à copier
  }

  /** Zones publiées et base des appareils, avec leur état sur cet appareil (aerodb.offline) ; garder / libérer. */
  async function paintZones(env) {
    const {
      view,
      c,
      t
    } = env;
    const box = view.querySelector('[data-zones]'),
      off = c.aerodb()?.offline;
    if (!box || !off) return;
    const can = off.supported?.() || {},
      zs = (await off.zones().catch(() => null)) || [],
      ac = await off.aircraft?.().catch(() => null);
    /** Libellé de l'état d'une zone hors ligne. */
    const st = z => t(T.zoneState[z.state] || T.zoneState.unknown);
    /** Des Kio lus par aerodb (octets / 1 024) dits par la fonction de taille du cadre ; '?' sans nombre. */
    const kib = k => bytes(k * 1024, t, c.lang);
    box.innerHTML = zs.map(z => `<div class="f-zone" data-zone="${esc(z.id)}"><div><b>${esc(t(z.names))}</b><br><span class="f-muted" data-zline>${esc(t(T.zoneLine, { s: st(z), c: z.cycle || '?', k: kib(z.cachedKb), p: kib(z.publishedKb) }))}</span></div>
        <div class="f-row">${z.state !== 'complete' ? `<button type="button" data-keep="${esc(z.id)}">${esc(t(T.keep))}</button>` : ''}${can.evict && z.cachedKb ? `<button type="button" data-release="${esc(z.id)}">${esc(t(T.release))}</button>` : ''}</div></div>`).join('') +
      (ac ? `<div class="f-zone"><div><b>${esc(t(T.aircraftDb))}</b><br><span class="f-muted">${esc(ac.types == null ? st(ac) : t(T.aircraftLine, { s: st(ac), n: ac.types }))}</span></div></div>` : '');
    box.onclick = async e => {
      const k = e.target.closest('[data-keep]')?.dataset.keep,
        r = e.target.closest('[data-release]')?.dataset.release;
      if (!k && !r) return;
      const row = box.querySelector(`[data-zone="${CSS.escape(k || r)}"]`),
        name = t(zs.find(z => z.id === (k || r))?.names || [k || r]);
      row.querySelectorAll('button').forEach(b => b.disabled = true);
      try {
        if (k) {
          const z = await off.keep(k, {
            onProgress: p => {
              row.querySelector('[data-zline]').textContent = `${p.done} / ${p.total}`;
            }
          });
          c.notify(z?.failed?.length ? t(T.keptFailed, {
            z: name,
            n: z.failed.length
          }) : t(T.kept, {
            z: name,
            k: kib(z?.readKb)
          }), z?.failed?.length ? 'warn' : 'ok');
        } else {
          await off.release(r);
          c.notify(t(T.released, {
            z: name
          }), 'ok');
        }
      } catch (err) {
        console.warn('zone', name, err); // le détail à la console, jamais le texte d'une exception à l'écran
        c.notify(t(T.zoneFail, {
          z: name
        }), 'err');
      }
      paintZones(env);
    };
  }

  /** #settings?card=admin&panel=<volet> (le lien de la carte Accès vers « Dépôt distant de data/ ») : le volet de la carte
   *  Administration déplié et amené à l'écran ; un volet inconnu ou absent à ce niveau : rien. */
  function focusPanel(view, q) {
    const id = q.get('panel'),
      b = id ? view.querySelector(`[data-act="adminPanel"][data-panel="${CSS.escape(id)}"]`) : null,
      p = id ? view.querySelector(`[data-adminpanel="${CSS.escape(id)}"]`) : null;
    if (!b || !p) return;
    b.closest('details.f-group')?.setAttribute('open', '');
    p.hidden = false;
    b.setAttribute('aria-expanded', 'true');
    setTimeout(() => b.scrollIntoView({
      block: 'start'
    }), 0);
  }

  /** Ce que l'assistant de l'administrateur lit (seulement quand la carte est demandée, #settings?card=assistant) : les secrets du lanceur (GET /__setup/secrets : le jeton GitLab, la clé IVAO, EAD), le nom de la compagnie (airline/settings.json, comme l'export),
   *  le nombre de zones publiées (aerodb.status, comme les données hors ligne), le nombre d'appareils appairés (l'accès du poste, c.lan) et le compte des jetons de projet (GET /__setup/gitlab/tokens/count du poste : { ok, active } ou { ok: false, status, reason }, tel quel) ;
   *  chaque lecture qui échoue ou manque donne null (l'étape dit « inconnu » ou « à faire », jamais une erreur). Rien n'est écrit. */
  async function readAssistant(env) {
    const {
      c,
      FD,
      L
    } = env;
    const lanApi = c.lan?.() || null,
      aerodb = c.aerodb?.() || null,
      [secrets, airline, status, lan, tokens, admin] = await Promise.all([
        L ? setup('secrets').catch(() => null) : null,
        airlineDoc(FD).get(AIRLINE, {
          wait: true
        }).catch(() => null),
        aerodb ? aerodb.status().catch(() => null) : null,
        lanApi ? lanApi.state().catch(() => null) : null,
        L ? setup('gitlab/tokens/count').catch(() => null) : null,
        // la branche des données ouverte ou non aux Developers (GET gitlab/admin, V3 Frame c6f3bc38b) ; refus ou absence : null
        L ? setup('gitlab/admin').catch(() => null) : null
      ]);
    return {
      secrets: secrets?.app ? secrets : null,
      airline,
      zones: status ? Object.keys(status.published || {}).length : null,
      lan: !!lanApi,
      devices: lan ? lan.devices ?? 0 : null,
      tokens: tokens && typeof tokens === 'object' ? tokens : null,
      branch: admin?.branch && typeof admin.branch === 'object' ? admin.branch : null
    };
  }
  /** Ce que l'écran déduit du dépôt distant (SOG-0172 : un champ qui change à chaque lecture ne redessine pas l'écran) : adresse, branche, état, adresse proposée, historique réécrit. */
  const remoteKey = r => JSON.stringify(r && typeof r === 'object' ? [r.url, r.branch, r.state, r.repo, r.default, r.rewritten, r
    .remote
  ] : null);
  const REMOTE_WAIT_MS = 120; // ce que l'écran attend la lecture du dépôt distant avant de se dessiner sans elle
  const DESK = new WeakSet(); // vues qui écoutent déjà « frame-desk »
  /** Dessine l'écran des réglages dans view ; c : contexte du cadre (voir l'en-tête). */
  async function render(view, c) {
    performance.mark?.('sog-settings-start'); // la mesure du premier dessin (SOG-0133) : de ce repère à « sog-settings-first »
    window.SogSettingsKit.bind(c.launcherRequest); // les routes du lanceur passent par le client du cadre
    await window.SogSettingsKit.teReady; // l'expiration des jetons : le champ de la carte Accès (SOG-0277)
    await window.SogSettingsKit.plReady; // l'accord des textes (frame/lib/plural.js) : un seul chargement, ensuite immédiat
    const t = window.SogSettingsKit.agreeT(c.t),
      {
        FD
      } = c;
    const id = c.identity(),
      us = c.usages(),
      L = c.launcher(),
      exchange = !!(us.devices || us.users),
      gh = FD.github.config(),
      prefs = (await c.own.get('device/settings.json', {
        cached: true
      })) || {}, // ce que l'appareil TIENT : jamais tiré du dépôt (un fichier device/ commité par un autre ne décoche pas la case)
      autoBase = ((await autoBaseReady)?.autoBaseOf(prefs)) ?? true,
      v2 = !prefs.v2 ? v2Settings() : null,
      st = await FD.status(),
      // dépôt distant de data/ (lanceur) : la lecture part aussitôt mais l'écran ne l'attend pas (SOG-0133 : « plusieurs secondes avant d'afficher l'écran, alors que la version du git est accessoire ») ;
      // un lanceur qui répond vite (REMOTE_WAIT_MS) donne l'écran d'avant, un lanceur lent donne le dernier état connu (sinon « … ») et l'écran se redessine une fois à l'arrivée
      remoteP = L ? P.launcher.readRemote() : null,
      wantsRemote = /[?&](join|import|config|card=assistant)=?/.test(location
        .hash), // l'assistant « Rejoindre » décide de son accès d'après ce dépôt : il l'attend
      first = !L ? null : wantsRemote ? await remoteP : await Promise.race([remoteP, new Promise(ok => setTimeout(() => ok(undefined),
        REMOTE_WAIT_MS))]),
      late = first === undefined,
      remote = late ? P.launcher.remoteLast() : first,
      // état de data/ : absent, plain (dossier sans git), repo ; champ state du lanceur, sinon déduit ; « pending » : le lanceur n'a pas encore répondu
      gitState = !L ? '' : late && !remote ? 'pending' : remote?.state || (!L.data ? 'absent' : remote?.repo ? 'repo' : 'plain');
    /** Champ libellé (data-f = k) ; o : type, ph (exemple affiché), cap (majuscules), mode (clavier). */
    const fld = (k, row, v, o = {}) => `<label class="f-field">${esc(t(row))}<input data-f="${k}" type="${o.type || 'text'}" value="${esc(v || '')}" autocomplete="off" ${o.mode ? `inputmode="${o.mode}"` : ''} ${o.ph ? `placeholder="${esc(o.ph)}"` : ''} ${o.cap ? 'autocapitalize="characters"' : 'autocapitalize="off"'} spellcheck="false"></label>`;
    // bloc « État » en tête (les lignes de l'ancien pop-up « i » : vol démarré, CR à écrire, données, base, lanceur, position),
    // dessiné par le cadre qui en a l'état, posé ici en première carte
    const cards = [c.status?.html() || ''];
    // configuration d'un pilote : le lien #settings?config=… ou un fichier lancent l'assistant « Rejoindre la compagnie »
    // (frame/settings/join.js), que #settings?join=1 affiche à la place des cartes
    const q = new URLSearchParams(location.hash.split('?')[1] || '');
    // une carte atteinte par son adresse (#settings?card=<nom>, #settings?offline=1 de l'assistant) : seule, quel que soit
    // le niveau ; le niveau ne filtre que la liste (SPEC § 1)
    const focus = q.get('card') || (q.get('offline') ? 'offline' : ''),
      // `&only=upkeep` avec la carte Administration : la même carte réduite à la mise à jour et à l'arrêt de la suite, atteinte des niveaux 1 et 2 par la ligne « Administration » ; une autre valeur : la carte entière
      only = focus === 'admin' && q.get('only') === 'upkeep' ? 'upkeep' : '';
    // carte Administration (niveau Complet, ou atteinte par son adresse) : le filet de la limite de la zone du vol, option
    // enregistrée avec les seuils
    // (une seule lecture du fichier des profils : le filet et le zoom des seuils de piste)
    const {
      edge: edgeShow,
      runwayZoom
    } = focus === 'admin' && !only ? await P.admin.readProfiles(c) : P.admin
      .PROFILE_DEFAULTS; // la lecture (réseau, attendue) ne sert qu'à la page Administration : la liste n'en montre que la ligne (SOG-0133)
    const route = await routeJoin(view, c, {
      t,
      FD,
      fld,
      L,
      remote,
      gitState,
      q
    });
    if (route.page) return route.page; // l'assistant « Rejoindre la compagnie » remplace les cartes
    const {
      inErr,
      join,
      jd,
      access
    } = route;
    // niveau d'usage et modules que le menu montre (la carte Niveau, cards.js)
    const lvl = c.level?.() || 2,
      mods = (await c.modules?.()) || [],
      archives = typeof FD.archives === 'function' ? await FD.archives().catch(() => []) : [];
    // carte Accès toujours : sur un lanceur, le dépôt distant de data/ ; sinon dépôt GitHub et jeton (sans échange coché :
    // lecture des bases seulement)
    // contexte des fichiers de l'écran (cartes du lanceur, accès et transport, diagnostic, administration) : les mêmes noms
    // que dans ce dessin ; card, val, say, again et paintIvaoApp s'y ajoutent une fois la page posée
    const env = {
      view,
      c,
      t,
      FD,
      L,
      id,
      us,
      gh,
      prefs,
      autoBase,
      exchange,
      remote,
      gitState,
      st,
      mods,
      archives, // SOG-0884 : les états gardés avant un remplacement (carte Sauvegarde)
      fld,
      lvl,
      jd, // dépôt de la configuration reçue (fournisseur de la carte Accès)
      known: window.SogConfig ? SogConfig.knownProviders(jd, gh) :
    [], // fournisseurs que la configuration de l'appareil donne (hôte → fournisseur)
      diagJson: '{}',
      // lus par cards.js et actions.js (la page entière les voit dans le même env)
      focus,
      only,
      inErr,
      join,
      access,
      v2,
      v2Settings,
      bytes
    };
    /** Pose une carte construite dans la liste (rien quand le constructeur rend vide). */
    const show = html => {
      if (html) cards.push(html);
    };
    // assistant de l'administrateur : une carte atteinte par son adresse seulement (ses lectures ne se font que pour elle)
    if (focus === 'assistant') env.assist = await readAssistant(env);
    show(P.cards.assistant(env));
    // refus de la configuration reçue
    show(P.cards.refused(env));
    // assistant en cours : le reprendre là où il en était
    show(P.cards.joinResume(env));
    // reprise V2, une fois
    show(P.cards.v2Import(env));
    // identité
    show(P.cards.identity(env));
    // affichage (SOG-0320) : niveau d'usage, apparence et ton en pastilles, les aperçus des designs derrière un pli ; le cadre applique et garde le choix (ctx.saveDesign), rien n'est écrit ici
    show(P.cards.display(env));
    show(P.cards.reset(env)); // repartir de zéro sur cet appareil (SOG-0324)
    // à Découverte : sept cartes au plus (SPEC § 1) — sauvegarde, données hors ligne, clé météo, accès du poste et
    // Little Navmap à partir du niveau Courant
    show(P.cards.backup(env));
    // la carte « Où vivent vos données » (SOG-0926), toujours : les cases d'usage puis, sur un lanceur, sa phrase et le dépôt distant de data/ (launcher.js) ; sinon dépôt, branche et jeton de l'appareil (where.js)
    cards.push(L ? P.launcher.accessHtml(env) : P.where.accessHtml(env));
    // « Rejoindre la compagnie… » est sous « Mise en route » (carte Identité) ; « Ajouter un pilote » (affaire de l'administrateur) est dans la carte Administration
    P.admin.exportSource(env); // env.xsrc : le dépôt des données que « Ajouter un pilote » transmet
    const addPilotOut = P.admin.addPilotPanel(env); // volet « Ajouter un pilote » : là où l'export est possible
    // synchronisation : montrée si un échange est coché ou tant que des écritures attendent (access.js)
    cards.push(P.access.syncHtml(env));
    // compagnie courante et « Ajouter une compagnie » (access.js, SOG-0039) : niveau Complet ou #settings?card=company
    show(P.airline.html(env));
    show(P.airline.onboard(env)); // créer ou rejoindre : sous « Mise en route » (SOG-0320)
    // données hors ligne
    show(P.cards.offline(env));
    show(P.jobs?.card(env)); // SOG-0916 : « Travaux du lanceur » (le poste qui a un lanceur seulement)
    // compte IVAO du pilote par le relais (R1b) : avec un lanceur (le relais de la compagnie ou ce poste) ; le jeton n'est
    // jamais montré, seulement l'état
    show(P.cards.ivao(env));
    // clé météo de l'appareil, avec ou sans lanceur (le cadre la garde hors de device/ et de toute sauvegarde)
    show(P.cards.wx(env));
    // clés d'API de la compagnie et dépôt distant de data/ (lanceur) : volets de la carte Administration (admin.js)
    // accès des appareils du réseau local : sur le poste qui sert la page seulement (c.lan() nul ailleurs, même sur un
    // appareil appairé) ; état dessiné et relu toutes les 5 s par paintLan
    const lanCard = lvl > 1 || focus === 'lan' ? P.launcher.lanHtml(env) : '';
    if (lanCard) cards.push(lanCard);
    // fiches Little Navmap (.lnmperf), si un lanceur sert la page : carte écrite par aerodb (frame/aerodb/lnmperf.js)
    show(P.cards.lnmperf(env));
    await placePage(env, cards, {
      addPilotOut,
      edgeShow,
      runwayZoom
    });
    performance.mark?.('sog-settings-first');
    keepPlace(view); // rien ne bouge sous le doigt quand un bloc au-dessus change de hauteur (SOG-0342)
    SogSettingsKit.holdTouched(view); // le réglage que l'on vient de toucher garde sa place et son foyer au redessin (SOG-0473)
    SogSettingsKit.restoreTouched(view);

    /** Carte de l'écran par son nom (data-card). */
    const card = k => view.querySelector(`[data-card="${k}"]`);
    c.status?.bind(card('status')); // vivant : redessiné par le cadre quand l'état change, ses lignes mènent où elles disent
    if (card('lnmperf')) c.aerodb().lnmperf().then(x => x.card(card('lnmperf'), {
      t,
      notify: c.notify
    })).then(() => {
      const k = card('lnmperf');
      if (k?.firstChild) k.hidden = false;
    }).catch(() => {});
    /** Valeur saisie d'un champ (data-f), sans espaces autour. */
    const val = (k, root = view) => root.querySelector(`[data-f="${k}"]`)?.value.trim() ?? '';
    /** Message dans la carte (kind : ok, warn, err) ; vide l'efface. */
    const say = (k, text, kind = 'err') => {
      const m = card(k)?.querySelector('[data-msg]');
      if (m) {
        m.textContent = text || '';
        m.dataset.kind = kind;
      }
    };
    /** Redessine tout l'écran. */
    const again = () => render(view, c);
    /** Carte « Compte IVAO » selon le lanceur ({ app, relay }) : sans application, le bouton éteint avec la raison en titre, le
     *  lieu dit (ce poste ou le relais) et, sur le poste, le renvoi vers l'assistant « Application IVAO » (Administration). */
    const paintIvaoApp = s => {
      const k = card('ivao'),
        b = k?.querySelector('[data-act="ivaoConnect"]');
      if (!b || s.app) return;
      const why = t(s.relay ? T.ivaoNoAppRelay : T.ivaoNoAppHere);
      b.disabled = true;
      b.title = why;
      say('ivao', why, 'warn');
      const link = k.querySelector('[data-ivao-app]');
      if (link) link.hidden = !!s.relay; // en relais, l'administrateur la règle sur le relais : pas d'écran ici
    };
    P.groups.markAttention(view);
    if (!view.__markWired) { // la ligne du bloc d'état change (un jeton qui approche) : les points et leurs phrases suivent (SOG-0362)
      view.__markWired = true;
      view.addEventListener('f-status-painted', () => P.groups.markAttention(view));
    }
    // ordinateur ↔ téléphone (« frame-desk » du cadre) : la liste des designs et la ligne « réservé à l'ordinateur » suivent,
    // si l'écran est toujours là (une écoute par vue)
    if (!DESK.has(view)) {
      DESK.add(view);
      addEventListener('frame-desk', () => {
        if (view.querySelector('[data-card="display"]')) render(view, c);
      });
    }
    Object.assign(env, {
      card,
      val,
      say,
      again,
      paintIvaoApp
    });

    // la lecture du dépôt arrive après le premier dessin : la ligne « Dépôt des données » (hauteur fixe) prend sa valeur ; si ce que l'écran en déduit a changé (porte, volet du dépôt distant), un seul
    // redessin, sauf si une saisie est en cours (le texte tapé ne se perd pas : le prochain dessin lira le nouvel état)
    if (late) remoteP.then(r => {
      if (!view.isConnected || !r) return;
      P.launcher.paintGit(view, t, r);
      const editing = view.contains(document.activeElement) && /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName);
      if (remoteKey(r) !== remoteKey(remote) && !editing) render(view, c);
    });
    // état vivant : synchronisation, données hors ligne, clés, diagnostic
    P.access.live(env); // synchronisation et écritures en attente, vivantes
    P.airline.live(env); // la liste des compagnies (lue de data/airline/)
    paintOffline(env);
    P.jobs?.live(env); // SOG-0916 : la liste du lanceur, relue tant que la carte est là
    P.launcher.live(env); // accès du poste (relève toutes les 5 s), clé IVAO, fenêtre Oui / Non annoncée
    // compte IVAO : sans application réglée sur ce poste ou le relais, le bouton est éteint (sa raison en titre), rien ne part
    if (card('ivao') && c.ivao?.setup) c.ivao.setup().then(s => s && paintIvaoApp(s)).catch(() => {});

    // actions
    P.actions.wire(env);
    // #settings?offline=1 (fin de l'assistant) : la carte Données hors ligne seule (focus), l'adresse reste telle quelle
    focusPanel(view, q);
    P.admin.live(env); // filet de la limite de la zone du vol, enregistré aussitôt
  }

  window.SogSettings = {
    render,
    T
  };
})();
