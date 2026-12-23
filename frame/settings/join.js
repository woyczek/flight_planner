(() => {
  'use strict';
  // V3 — assistant « Rejoindre la compagnie » (frame/settings/SPEC.md § 7) : un pilote règle son appareil depuis la
  // configuration reçue (frame/settings/config.js), un écran par pas, sans rien savoir de git.
  //   1 la configuration reçue · 2 le compte (GitHub ou l'hôte du dépôt) · 3 l'invitation de l'administrateur · 4 le jeton,
  //   pas à pas (GitHub : classique « repo » pour le dépôt d'un utilisateur, à grain fin pour celui d'une organisation) · 5 coller le jeton, tester · 6 les identifiants réseau · 7 terminé (première synchronisation, données hors
  //   ligne, préparer un vol) ;
  //   · état gardé sur l'appareil (device/join.json : configuration, pas, cases « c'est fait », nom d'utilisateur ; jamais
  //     le jeton) pour reprendre plus tard ; les pas 2 à 5 sautés quand l'accès ne se règle pas ici (data/ du lanceur déjà
  //     ce dépôt ou un autre, hôte sans transport sans lanceur) ;
  //   · ouvert par la carte d'accueil, le lien de configuration et Réglages (#settings?join=1).
  // API : window.SogJoin = { STATE, load(own), save(own, s), start(own, cfg), render(view, h) } — h : aides des réglages.
  const STATE = 'device/join.json';
  const L4 = (fr, en, de, es) => [fr, en, de, es];
  const T = {
    title: L4('Rejoindre la compagnie', 'Join the airline', 'Der Fluggesellschaft beitreten', 'Unirse a la aerolínea'),
    stepOf: L4('Étape {n} sur {m}', 'Step {n} of {m}', 'Schritt {n} von {m}', 'Paso {n} de {m}'),
    back: L4('← Retour', '← Back', '← Zurück', '← Atrás'),
    next: L4('Suivant →', 'Next →', 'Weiter →', 'Siguiente →'),
    later: L4('Reprendre plus tard', 'Resume later', 'Später fortsetzen', 'Seguir más tarde'),
    laterHint: L4('Vos cases cochées restent sur cet appareil : Réglages › « Rejoindre la compagnie » reprend ici.',
      'Your ticked boxes stay on this device: Settings › “Join the airline” resumes here.',
      'Ihre Häkchen bleiben auf diesem Gerät: Einstellungen › „Der Fluggesellschaft beitreten“ setzt hier fort.',
      'Sus casillas marcadas quedan en este dispositivo: Ajustes › «Unirse a la aerolínea» continúa aquí.'),
    // le chemin GitLab n'a pas de case à cocher : la ligne dit ce qui reste sur l'appareil, sans parler de cases (SOG-0575)
    laterHintGl: L4('Ce qui est fait reste sur cet appareil : Réglages › « Rejoindre la compagnie » reprend ici.',
      'What is done stays on this device: Settings › “Join the airline” resumes here.',
      'Was erledigt ist, bleibt auf diesem Gerät: Einstellungen › „Der Fluggesellschaft beitreten“ setzt hier fort.',
      'Lo que ya está hecho queda en este dispositivo: Ajustes › «Unirse a la aerolínea» continúa aquí.'),
    quit: L4('Abandonner', 'Give up', 'Abbrechen', 'Abandonar'),
    quitAsk: L4('Abandonner l’assistant ? Rien de ce qui est déjà réglé n’est défait.',
      'Give up the assistant? Nothing already set is undone.',
      'Den Assistenten abbrechen? Bereits Eingerichtetes bleibt.', '¿Abandonar el asistente? No se deshace nada de lo ya configurado.'
    ),
    done: L4('C’est fait', 'Done', 'Erledigt', 'Hecho'),
    // 0 : pas de configuration encore
    noCfg: L4(
      'Collez le lien reçu de votre compagnie, ou choisissez le fichier sog-config reçu. Un code QR se scanne avec l’appareil photo du téléphone : il ouvre ce lien.',
      'Paste the link received from your airline, or choose the sog-config file received. A QR code is scanned with the phone’s camera: it opens this link.',
      'Fügen Sie den von Ihrer Fluggesellschaft erhaltenen Link ein oder wählen Sie die erhaltene sog-config-Datei. Ein QR-Code wird mit der Kamera des Telefons gescannt: Er öffnet diesen Link.',
      'Pegue el enlace recibido de su aerolínea, o elija el archivo sog-config recibido. Un código QR se escanea con la cámara del teléfono: abre este enlace.'
    ),
    pasteLink: L4('Lien de configuration', 'Configuration link', 'Konfigurationslink', 'Enlace de configuración'),
    pasteGo: L4('Commencer', 'Start', 'Beginnen', 'Empezar'),
    choose: L4('Choisir le fichier…', 'Choose the file…', 'Datei wählen…', 'Elegir el archivo…'),
    // 1
    s1: L4('La configuration reçue', 'The configuration received', 'Die erhaltene Konfiguration', 'La configuración recibida'),
    s1Hint: L4(
      'Votre compagnie vous a préparé cette configuration. L’assistant règle cet appareil avec, pas à pas ; rien d’autre n’est changé.',
      'Your airline prepared this configuration for you. The assistant sets this device up with it, step by step; nothing else is changed.',
      'Ihre Fluggesellschaft hat diese Konfiguration für Sie vorbereitet. Der Assistent richtet dieses Gerät damit Schritt für Schritt ein; sonst wird nichts geändert.',
      'Su aerolínea le preparó esta configuración. El asistente configura este dispositivo con ella, paso a paso; no se cambia nada más.'
    ),
    airline: L4('Compagnie', 'Airline', 'Fluggesellschaft', 'Aerolínea'),
    repo: L4('Dépôt des données', 'Data repository', 'Datenrepository', 'Repositorio de datos'),
    trigram: L4('Votre trigramme', 'Your trigram', 'Ihr Kürzel', 'Su trigrama'),
    same: L4('Le dossier data/ de ce poste suit déjà ce dépôt : pas de compte ni de jeton à régler ici.',
      'This workstation’s data/ folder already follows this repository: no account or token to set here.',
      'Der Ordner data/ dieses Rechners folgt bereits diesem Repository: Hier sind kein Konto und kein Token einzurichten.',
      'La carpeta data/ de este puesto ya sigue este repositorio: no hay cuenta ni token que configurar aquí.'),
    other: L4('Le dossier data/ de ce poste suit un autre dépôt ({u}) : l’accès n’est pas changé ici (carte Accès des réglages).',
      'This workstation’s data/ folder follows another repository ({u}): access is not changed here (Settings’ Access card).',
      'Der Ordner data/ dieses Rechners folgt einem anderen Repository ({u}): Der Zugang wird hier nicht geändert (Karte Zugang der Einstellungen).',
      'La carpeta data/ de este puesto sigue otro repositorio ({u}): el acceso no se cambia aquí (tarjeta Acceso de los ajustes).'),
    // 2
    s2: L4('Votre compte {h}', 'Your {h} account', 'Ihr {h}-Konto', 'Su cuenta de {h}'),
    s2Ask: L4('Avez-vous déjà un compte {h} ?', 'Do you already have a {h} account?', 'Haben Sie bereits ein {h}-Konto?',
      '¿Ya tiene una cuenta de {h}?'),
    yes: L4('Oui', 'Yes', 'Ja', 'Sí'),
    no: L4('Non, je le crée', 'No, I create one', 'Nein, ich erstelle eines', 'No, la creo'),
    create: L4([
      'Ouvrez {signup} et remplissez : votre adresse mail, un mot de passe, un nom d’utilisateur.',
      'Choisissez un nom d’utilisateur simple, sans espace (par exemple votre trigramme suivi de votre nom) : vous le donnerez à l’administrateur.',
      '{h} vous envoie un code par mail : tapez-le pour vérifier l’adresse, puis revenez ici.'
    ], [
      'Open {signup} and fill in: your email address, a password, a username.',
      'Choose a simple username, without spaces (for example your trigram followed by your name): you will give it to the administrator.',
      '{h} emails you a code: type it to verify the address, then come back here.'
    ], [
      'Öffnen Sie {signup} und füllen Sie aus: Ihre E-Mail-Adresse, ein Passwort, einen Benutzernamen.',
      'Wählen Sie einen einfachen Benutzernamen ohne Leerzeichen (zum Beispiel Ihr Kürzel und Ihr Name): Sie geben ihn dem Administrator.',
      '{h} schickt Ihnen einen Code per E-Mail: Geben Sie ihn ein, um die Adresse zu bestätigen, und kommen Sie dann hierher zurück.'
    ], [
      'Abra {signup} y rellene: su dirección de correo, una contraseña, un nombre de usuario.',
      'Elija un nombre de usuario sencillo, sin espacios (por ejemplo su trigrama seguido de su nombre): se lo dará al administrador.',
      '{h} le envía un código por correo: escríbalo para verificar la dirección y vuelva aquí.'
    ]),
    user: L4('Votre nom d’utilisateur {h}', 'Your {h} username', 'Ihr {h}-Benutzername', 'Su nombre de usuario de {h}'),
    needUser: L4('Indiquez votre nom d’utilisateur pour continuer.', 'Give your username to continue.',
      'Geben Sie Ihren Benutzernamen an, um fortzufahren.',
      'Indique su nombre de usuario para continuar.'),
    // 3
    s3: L4('L’invitation', 'The invitation', 'Die Einladung', 'La invitación'),
    s3Give: L4('Donnez votre nom d’utilisateur « {u} » à l’administrateur de la compagnie : il vous invite sur le dépôt {r}.',
      'Give your username “{u}” to the airline’s administrator: they invite you to the repository {r}.',
      'Geben Sie Ihren Benutzernamen „{u}“ dem Administrator der Fluggesellschaft: Er lädt Sie in das Repository {r} ein.',
      'Dé su nombre de usuario «{u}» al administrador de la aerolínea: le invita al repositorio {r}.'),
    copyUser: L4('Copier mon nom', 'Copy my name', 'Meinen Namen kopieren', 'Copiar mi nombre'),
    copied: L4('Copié.', 'Copied.', 'Kopiert.', 'Copiado.'),
    s3Accept: L4(
      'Vous recevez alors un mail de GitHub : ouvrez-le et ACCEPTEZ l’invitation, ou ouvrez directement {inv}. Tant qu’elle n’est pas acceptée, le jeton ne voit pas le dépôt.',
      'You then receive an email from GitHub: open it and ACCEPT the invitation, or open {inv} directly. Until it is accepted, the token cannot see the repository.',
      'Sie erhalten dann eine E-Mail von GitHub: Öffnen Sie sie und NEHMEN Sie die Einladung AN, oder öffnen Sie direkt {inv}. Solange sie nicht angenommen ist, sieht das Token das Repository nicht.',
      'Recibirá entonces un correo de GitHub: ábralo y ACEPTE la invitación, o abra directamente {inv}. Mientras no esté aceptada, el token no ve el repositorio.'
    ),
    s3Done: L4('Invitation acceptée', 'Invitation accepted', 'Einladung angenommen', 'Invitación aceptada'),
    s3Note: L4('L’accès se vérifie à l’étape 5, une fois le jeton créé.', 'The access is checked at step 5, once the token is created.',
      'Der Zugang wird in Schritt 5 geprüft, sobald das Token erstellt ist.',
      'El acceso se comprueba en el paso 5, una vez creado el token.'),
    // 4
    s4: L4('Le jeton', 'The token', 'Das Token', 'El token'),
    s4Hint: L4('Le jeton est la clé de cet appareil pour le dépôt ; il se crée sur {h} :',
      'The token is this device’s key to the repository; it is created on {h}:',
      'Das Token ist der Schlüssel dieses Geräts zum Repository; es wird auf {h} erstellt:',
      'El token es la llave de este dispositivo para el repositorio; se crea en {h}:'),
    // dépôt d'un utilisateur : un invité ne peut pas viser ce dépôt avec un jeton à grain fin → jeton classique « repo »
    ghClassic: L4([
      'Ouvrez {new} : un jeton « classique », déjà prérempli (ou : votre avatar › « Settings » › « Developer settings » › « Personal access tokens » › « Tokens (classic) » › « Generate new token (classic) »).',
      '« Note » : SOG Pilote. « Expiration » : « Custom », dans un an.',
      '« Select scopes » : « repo » seulement (déjà cochée).',
      '« Generate token », puis copiez le jeton tout de suite : il ne se revoit plus.'
    ], [
      'Open {new}: a “classic” token, already prefilled (or: your avatar › “Settings” › “Developer settings” › “Personal access tokens” › “Tokens (classic)” › “Generate new token (classic)”).',
      '“Note”: SOG Pilot. “Expiration”: “Custom”, in one year.',
      '“Select scopes”: “repo” only (already ticked).',
      '“Generate token”, then copy the token at once: it is never shown again.'
    ], [
      'Öffnen Sie {new}: ein „klassisches“ Token, bereits vorausgefüllt (oder: Ihr Avatar › „Settings“ › „Developer settings“ › „Personal access tokens“ › „Tokens (classic)“ › „Generate new token (classic)“).',
      '„Note“: SOG Pilot. „Expiration“: „Custom“, in einem Jahr.',
      '„Select scopes“: nur „repo“ (bereits angekreuzt).',
      '„Generate token“, dann kopieren Sie das Token sofort: Es wird nie wieder angezeigt.'
    ], [
      'Abra {new}: un token «clásico», ya rellenado (o: su avatar › «Settings» › «Developer settings» › «Personal access tokens» › «Tokens (classic)» › «Generate new token (classic)»).',
      '«Note»: SOG Pilot. «Expiration»: «Custom», dentro de un año.',
      '«Select scopes»: solo «repo» (ya marcada).',
      '«Generate token», y copie el token enseguida: no vuelve a mostrarse.'
    ]),
    classicNote: L4(
      'Ce dépôt appartient à un utilisateur : GitHub n’y permet pas de jeton limité à ce seul dépôt. Le jeton classique ouvre tous les dépôts de votre compte ; si ce compte en a d’autres, créez plutôt un compte GitHub dédié au vol (étape 2).',
      'This repository belongs to a user: GitHub does not allow a token limited to it. The classic token opens all the repositories of your account; if that account has others, create a GitHub account dedicated to flying instead (step 2).',
      'Dieses Repository gehört einem Benutzer: GitHub erlaubt kein darauf beschränktes Token. Das klassische Token öffnet alle Repositorys Ihres Kontos; hat dieses Konto weitere, erstellen Sie besser ein eigenes GitHub-Konto nur für das Fliegen (Schritt 2).',
      'Este repositorio pertenece a un usuario: GitHub no permite un token limitado a él. El token clásico abre todos los repositorios de su cuenta; si esa cuenta tiene otros, cree mejor una cuenta de GitHub dedicada al vuelo (paso 2).'
    ),
    dedicated: L4(
      'Le jeton de ce dépôt ouvrira tous les dépôts du compte : si votre compte GitHub a déjà d’autres dépôts, créez-en un dédié au vol.',
      'This repository’s token will open all the repositories of the account: if your GitHub account already has other repositories, create one dedicated to flying.',
      'Das Token dieses Repositorys öffnet alle Repositorys des Kontos: Hat Ihr GitHub-Konto schon weitere Repositorys, erstellen Sie ein eigenes nur für das Fliegen.',
      'El token de este repositorio abrirá todos los repositorios de la cuenta: si su cuenta de GitHub ya tiene otros repositorios, cree una dedicada al vuelo.'
    ),
    ghSteps: L4([
      'Ouvrez {new} (ou : votre avatar › « Settings » › « Developer settings » › « Personal access tokens » › « Fine-grained tokens » › « Generate new token »).',
      '« Token name » : SOG Pilote. « Expiration » : « Custom », dans un an.',
      '« Resource owner » : {owner} (l’organisation). « Repository access » : « Only select repositories », puis {repo}.',
      '« Permissions » › « Repository permissions » › « Contents » : « Read and write ».',
      '« Generate token », puis copiez le jeton tout de suite : il ne se revoit plus.'
    ], [
      'Open {new} (or: your avatar › “Settings” › “Developer settings” › “Personal access tokens” › “Fine-grained tokens” › “Generate new token”).',
      '“Token name”: SOG Pilot. “Expiration”: “Custom”, in one year.',
      '“Resource owner”: {owner} (the organisation). “Repository access”: “Only select repositories”, then {repo}.',
      '“Permissions” › “Repository permissions” › “Contents”: “Read and write”.',
      '“Generate token”, then copy the token at once: it is never shown again.'
    ], [
      'Öffnen Sie {new} (oder: Ihr Avatar › „Settings“ › „Developer settings“ › „Personal access tokens“ › „Fine-grained tokens“ › „Generate new token“).',
      '„Token name“: SOG Pilot. „Expiration“: „Custom“, in einem Jahr.',
      '„Resource owner“: {owner} (die Organisation). „Repository access“: „Only select repositories“, dann {repo}.',
      '„Permissions“ › „Repository permissions“ › „Contents“: „Read and write“.',
      '„Generate token“, dann kopieren Sie das Token sofort: Es wird nie wieder angezeigt.'
    ], [
      'Abra {new} (o: su avatar › «Settings» › «Developer settings» › «Personal access tokens» › «Fine-grained tokens» › «Generate new token»).',
      '«Token name»: SOG Pilot. «Expiration»: «Custom», dentro de un año.',
      '«Resource owner»: {owner} (la organización). «Repository access»: «Only select repositories», luego {repo}.',
      '«Permissions» › «Repository permissions» › «Contents»: «Read and write».',
      '«Generate token», y copie el token enseguida: no vuelve a mostrarse.'
    ]),
    s4Done: L4('Jeton copié', 'Token copied', 'Token kopiert', 'Token copiado'),
    // l'objet de la ligne d'aide du pas 4 (SOG-0579) : l'écran dit son objet et mène au paragraphe de l'aide ; le mode d'emploi du fichier de configuration n'est plus affiché
    createHelp: L4('Créer un compte ou un jeton', 'Create an account or a token', 'Ein Konto oder einen Token erstellen',
      'Crear una cuenta o un token'),
    // « : » : en français l'affichage y met son espace fine ; dans les autres langues le deux-points est collé au mot
    helpColon: L4(' : ', ': ', ': ', ': '),
    seeHelp: L4('voir l’aide', 'see the help', 'siehe Hilfe', 'ver la ayuda'),
    // 5
    s5: L4('Coller le jeton', 'Paste the token', 'Das Token einfügen', 'Pegar el token'),
    s5Hint: L4(
      'Collez le jeton copié, puis « Tester ». Il reste sur cet appareil seulement et n’est jamais réaffiché ; ne l’envoyez jamais dans un message.',
      'Paste the copied token, then “Test”. It stays on this device only and is never shown again; never send it in a message.',
      'Fügen Sie das kopierte Token ein, dann „Testen“. Es bleibt nur auf diesem Gerät und wird nie wieder angezeigt; senden Sie es nie in einer Nachricht.',
      'Pegue el token copiado y luego «Probar». Queda solo en este dispositivo y nunca vuelve a mostrarse; no lo envíe nunca en un mensaje.'
    ),
    token: L4('Jeton', 'Token', 'Token', 'Token'),
    s5Gl: L4(
      'Collez le jeton reçu de l’administrateur (envoyé à part, jamais dans le lien). Votre trigramme vient de la configuration.',
      'Paste the token you received from the administrator (sent apart, never in the link). Your trigram comes from the configuration.',
      'Fügen Sie das Token ein, das Sie vom Administrator erhalten haben (getrennt gesendet, nie im Link). Ihr Kürzel stammt aus der Konfiguration.',
      'Pegue el token que recibió del administrador (enviado aparte, nunca en el enlace). Su trigrama viene de la configuración.'),
    clone: L4('Cloner avec le jeton', 'Clone with the token', 'Mit dem Token klonen', 'Clonar con el token'),
    testing: L4('Test…', 'Testing…', 'Test…', 'Probando…'),
    ok: L4('Accès vérifié : le dépôt répond, branche {b}. Enregistré sur cet appareil.',
      'Access checked: the repository answers, branch {b}. Saved on this device.',
      'Zugang geprüft: Das Repository antwortet, Zweig {b}. Auf diesem Gerät gespeichert.',
      'Acceso comprobado: el repositorio responde, rama {b}. Guardado en este dispositivo.'),
    e404: L4(
      'Le dépôt ne répond pas à ce jeton : l’invitation n’est pas encore acceptée (étape 3), ou le jeton ne couvre pas ce dépôt (étape 4).',
      'The repository does not answer this token: the invitation is not accepted yet (step 3), or the token does not cover this repository (step 4).',
      'Das Repository antwortet diesem Token nicht: Die Einladung ist noch nicht angenommen (Schritt 3), oder das Token deckt dieses Repository nicht ab (Schritt 4).',
      'El repositorio no responde a este token: la invitación aún no está aceptada (paso 3), o el token no cubre este repositorio (paso 4).'
    ),
    e401: L4('Jeton refusé : mal copié, ou expiré. Recopiez-le, ou créez-en un autre (étape 4).',
      'Token refused: copied wrongly, or expired. Copy it again, or create another one (step 4).',
      'Token abgelehnt: falsch kopiert oder abgelaufen. Kopieren Sie es erneut oder erstellen Sie ein neues (Schritt 4).',
      'Token rechazado: mal copiado, o caducado. Cópielo de nuevo, o cree otro (paso 4).'),
    e403: L4(
      'Jeton sans droit sur le dépôt : classique, la case « repo » doit être cochée ; à grain fin, « Contents » doit être « Read and write » (étape 4).',
      'Token without rights on the repository: classic, the “repo” box must be ticked; fine-grained, “Contents” must be “Read and write” (step 4).',
      'Token ohne Rechte am Repository: klassisch muss „repo“ angekreuzt sein; feingranular muss „Contents“ „Read and write“ sein (Schritt 4).',
      'Token sin derechos sobre el repositorio: clásico, la casilla «repo» debe estar marcada; de grano fino, «Contents» debe ser «Read and write» (paso 4).'
    ),
    // un projet GitLab (SOG-0575) : ni invitation, ni jeton à créer, l'administrateur envoie le jeton : les trois échecs du test le disent sans renvoyer aux pas de GitHub
    e401Gl: L4('Jeton refusé : mal copié ou expiré. Recopiez-le, ou demandez-en un autre à l’administrateur.',
      'Token refused: copied wrongly or expired. Copy it again, or ask the administrator for another one.',
      'Token abgelehnt: falsch kopiert oder abgelaufen. Kopieren Sie es erneut oder bitten Sie den Administrator um ein anderes.',
      'Token rechazado: mal copiado o caducado. Cópielo de nuevo, o pida otro al administrador.'),
    e403Gl: L4('Jeton accepté, mais sans le droit de lire ce dépôt. Demandez à l’administrateur un jeton de projet qui a ce droit.',
      'Token accepted, but without the right to read this repository. Ask the administrator for a project token that has this right.',
      'Token akzeptiert, aber ohne das Recht, dieses Repository zu lesen. Bitten Sie den Administrator um ein Projekt-Token mit diesem Recht.',
      'Token aceptado, pero sin derecho a leer este repositorio. Pida al administrador un token de proyecto que tenga este derecho.'),
    e404Gl: L4(
      'Dépôt introuvable avec ce jeton : il ne couvre pas ce dépôt, ou l’adresse de la configuration est fausse. Prévenez l’administrateur.',
      'Repository not found with this token: it does not cover this repository, or the address in the configuration is wrong. Tell the administrator.',
      'Repository mit diesem Token nicht gefunden: Es deckt dieses Repository nicht ab, oder die Adresse in der Konfiguration ist falsch. Informieren Sie den Administrator.',
      'Repositorio no encontrado con este token: no cubre este repositorio, o la dirección de la configuración es incorrecta. Avise al administrador.'
    ),
    // un échec que le test ne sait pas nommer (ni hors ligne, ni 401, 403, 404) : UNE phrase constante, sans le texte du transport (celui d'un tiers, à la console seulement) ; {s} = « (HTTP 500) » ou rien
    eOther: L4(
      'Le test a échoué{s} : le service n’a pas répondu comme prévu. Réessayez dans un moment, ou vérifiez l’adresse du dépôt.',
      'The test failed{s}: the service did not answer as expected. Try again in a moment, or check the repository address.',
      'Der Test ist fehlgeschlagen{s}: Der Dienst hat nicht wie erwartet geantwortet. Versuchen Sie es gleich noch einmal oder prüfen Sie die Adresse des Repositorys.',
      'La prueba ha fallado{s}: el servicio no respondió como se esperaba. Inténtelo de nuevo dentro de un momento, o compruebe la dirección del repositorio.'
    ),
    offline: L4('Hors ligne : reconnectez l’appareil, puis « Tester ».', 'Offline: reconnect the device, then “Test”.',
      'Offline: Verbinden Sie das Gerät wieder, dann „Testen“.',
      'Sin conexión: vuelva a conectar el dispositivo y luego «Probar».'),
    replace: L4('Cet appareil a déjà un accès ({r}) : le remplacer ?', 'This device already has an access ({r}): replace it?',
      'Dieses Gerät hat bereits einen Zugang ({r}): ersetzen?',
      'Este dispositivo ya tiene un acceso ({r}): ¿reemplazarlo?'),
    needTest: L4('Testez le jeton pour continuer.', 'Test the token to continue.', 'Testen Sie das Token, um fortzufahren.',
      'Pruebe el token para continuar.'),
    // 6
    s6: L4('Vos identifiants réseau', 'Your network IDs', 'Ihre Netzwerk-IDs', 'Sus identificadores de red'),
    s6Hint: L4('Facultatifs : ils servent à reprendre vos vols IVAO ou VATSIM et votre dernier plan SimBrief.',
      'Optional: they are used to take your IVAO or VATSIM flights and your last SimBrief plan.',
      'Optional: Sie dienen dazu, Ihre IVAO- oder VATSIM-Flüge und Ihren letzten SimBrief-Plan zu übernehmen.',
      'Opcionales: sirven para recuperar sus vuelos de IVAO o VATSIM y su último plan de SimBrief.'),
    // 7
    s7: L4('Terminer', 'Finish', 'Abschließen', 'Finalizar'),
    // le titre d'une assistant déjà terminé dont le résultat n'a pas été gardé (la phrase du résultat dit déjà « terminé » : sinon pas de titre) (SOG-0579, l'ergonome)
    s7Done: L4('Terminé', 'Done', 'Fertig', 'Terminado'),
    finish: L4('Terminer et synchroniser', 'Finish and synchronise', 'Abschließen und synchronisieren', 'Terminar y sincronizar'),
    finishing: L4('Synchronisation…', 'Synchronising…', 'Synchronisation…', 'Sincronizando…'),
    synced: L4('Cet appareil est réglé et a fait sa première synchronisation.',
      'This device is set up and has run its first synchronisation.',
      'Dieses Gerät ist eingerichtet und hat seine erste Synchronisation ausgeführt.',
      'Este dispositivo está configurado y ha hecho su primera sincronización.'),
    syncErr: L4('Cet appareil est réglé ; la première synchronisation n’est pas encore faite : elle reprendra seule.',
      'This device is set up; the first synchronisation is not done yet: it will resume by itself.',
      'Dieses Gerät ist eingerichtet; die erste Synchronisation ist noch nicht erfolgt: Sie wird von selbst fortgesetzt.',
      'Este dispositivo está configurado; la primera sincronización aún no está hecha: se reanudará sola.'),
    idOnly: L4('Votre identité est réglée ; l’accès au dépôt reste à faire sur un poste avec le lanceur.',
      'Your identity is set; the repository access is still to be done on a workstation with the launcher.',
      'Ihre Identität ist eingerichtet; der Repository-Zugang steht noch aus, auf einem Rechner mit Starter.',
      'Su identidad está configurada; falta el acceso al repositorio en un puesto con el lanzador.'),
    nextOffline: L4('Téléchargez la zone de vos vols : la carte et les terrains seront là même sans réseau.',
      'Download the area of your flights: the map and the airfields will be there even without network.',
      'Laden Sie das Gebiet Ihrer Flüge herunter: Karte und Flugplätze sind dann auch ohne Netz da.',
      'Descargue la zona de sus vuelos: el mapa y los aeródromos estarán ahí incluso sin red.'),
    goFuel: L4('Préparer un vol', 'Prepare a flight', 'Einen Flug vorbereiten', 'Preparar un vuelo'),
    tutorial: L4('Le tutoriel « Préparer un vol »', 'The “Prepare a flight” tutorial', 'Das Tutorial „Einen Flug vorbereiten“',
      'El tutorial «Preparar un vuelo»')
  };

  /** État de l'assistant (device/join.json) ; {} sans assistant en cours. */
  const load = async own => (await own.get(STATE).catch(() => null)) || {};
  /** Enregistre l'état (jamais de jeton). */
  const save = (own, s) => own.put(STATE, {
    ...s,
    updated_at: new Date().toISOString()
  });
  /** Commence (ou recommence) avec une configuration vérifiée : pas 1, cases vides. */
  const start = (own, cfg) => save(own, {
    cfg,
    step: 1,
    done: {}
  });

  /** Pas utiles pour cet accès et ce dépôt (d : le `data` de la configuration) : 1, 5, 7 pour un projet GitLab (ni compte, ni invitation, ni jeton à créer : l'administrateur envoie le jeton) ; tous, ou 1, 6, 7 quand l'accès ne se règle pas ici. */
  const stepsFor = (access, d) => ['github', 'clone', 'adopt'].includes(access) ? (d && SogConfig.kind(d) === 'gitlab' ? [1, 5, 7] : [1,
    2, 3, 4, 5, 6, 7
  ]) : [1, 6, 7];

  /** Dessine l'assistant dans view. h : { t, esc, fld, own, FD, c, access, remote, L, setup, sameRepo, confirmOpen, airlineDoc,
   *  AIRLINE, howtoHtml, again, pick (choix de fichier), paste (lien collé), linkify }. */
  async function render(view, h) {
    const {
      t,
      esc
    } = h;
    const s = await load(h.own),
      cfg = s.cfg;
    const head = `<p class="f-back"><a href="#settings">${esc(t(['← Réglages', '← Settings', '← Einstellungen', '← Ajustes']))}</a></p><h1>${esc(t(T.title))}</h1>`;
    if (!cfg) {
      // deux façons d'avoir la configuration sur un seul écran : coller le lien (l'adresse entière suffit), ou choisir le fichier
      view.innerHTML = `${head}<div class="f-card" data-card="join"><p>${esc(t(T.noCfg))}</p>
        <label class="f-field">${esc(t(T.pasteLink))}<textarea data-jlink rows="3" spellcheck="false" placeholder="https://…/#settings?config=…"></textarea></label>
        <div class="f-row"><button type="button" class="primary" data-jact="paste">${esc(t(T.pasteGo))}</button></div>
        <div class="f-row"><button type="button" data-jact="pick">${esc(t(T.choose))}</button></div></div>`;
      view.querySelector('[data-jact="paste"]').onclick = () => h.paste(view.querySelector('[data-jlink]').value);
      view.querySelector('[data-jact="pick"]').onclick = () => h.pick();
      return;
    }
    const d = cfg.data,
      lk = d ? SogConfig.links(d) : null,
      kind = lk?.kind,
      host = lk ? lk.host : '',
      classic = kind === 'github' && d?.ownerType !== 'Organization', // dépôt d'un utilisateur (ou propriétaire inconnu)
      steps = stepsFor(h.access, d),
      step = steps.includes(s.step) ? s.step : steps[0],
      idx = steps.indexOf(step),
      done = s.done || {};
    const web = lk ? lk.web : '',
      a = cfg.airline || {};
    const {
      link,
      fill,
      T: K, // textes communs des Réglages (kit.js) : les lignes égales dans les quatre langues y sont une fois
      tokenWarnings
    } = window.SogSettingsKit;
    const list = (row, v) => `<ol class="f-join-steps">${(row[['fr', 'en', 'de', 'es'].indexOf(t(['fr', 'en', 'de', 'es']))] || row[0]).map(r => `<li>${fill(t([r]), v)}</li>`).join('')}</ol>`,
      check = (k, row) => `<label class="f-check"><input type="checkbox" data-jdone="${k}" ${done[k] ? 'checked' : ''}>${esc(t(row))}</label>`;
    const V = {
      h: esc(host),
      signup: link(lk ? lk.signup : ''),
      repo: esc(d?.repo || ''),
      owner: esc(d?.repo.split('/')[0] || ''),
      inv: link(lk ? lk.invitations : ''),
      w: link(web),
      new: link(lk ? lk.tokenNew : '')
    };
    let body = '';
    if (step === 1) {
      const note = {
        same: t(T.same),
        other: t(T.other, {
          u: window.SogSettingsKit.shownRepo(h.remote?.url) || '?'
        })
      } [h.access];
      body = `<p>${esc(t(T.s1Hint))}</p><dl class="f-dl">${a.name || a.site ? `<dt>${esc(t(T.airline))}</dt><dd>${esc([a.name, a.site].filter(Boolean).join(' — '))}</dd>` : ''}${d ? `<dt>${esc(t(T.repo))}</dt><dd>${esc(`${d.host}/${d.repo}`)}</dd>` : ''}<dt>${esc(t(T.trigram))}</dt><dd>${esc(cfg.identity.trigram)}</dd></dl>${note ? `<p class="f-warn">${esc(note)}</p>` : ''}`;
    }
    if (step === 2) body = `<p><b>${fill(t(T.s2Ask), V)}</b></p>
      <div class="f-row"><label class="f-check"><input type="radio" name="jAcc" data-jacc="yes" ${s.account === 'yes' ? 'checked' : ''}>${esc(t(T.yes))}</label><label class="f-check"><input type="radio" name="jAcc" data-jacc="no" ${s.account === 'no' ? 'checked' : ''}>${esc(t(T.no))}</label></div>
      ${classic ? `<p class="f-warn">${esc(t(T.dedicated))}</p>` : ''}${s.account === 'no' ? list(T.create, V) : ''}${s.account ? h.fld('jUser', [t(T.user).replace('{h}', host)], s.user || '') : ''}`;
    if (step === 3) body = `<p>${fill(t(T.s3Give), { u: esc(s.user || '?'), r: esc(d.repo) })}</p><div class="f-row"><button type="button" data-jact="copyUser">${esc(t(T.copyUser))}</button></div>
      <p>${fill(t(T.s3Accept), V)}</p>${check(3, T.s3Done)}<p class="f-muted">${esc(t(T.s3Note))}</p>`;
    if (step === 4) {
      // la ligne d'aide est celle de l'assistant, jamais le texte du fichier de configuration (cfg.howto.token : non fiable, et il dit autre chose que l'aide) (SOG-0579)
      body = `<p>${fill(t(T.s4Hint), V)}</p>${list(classic ? T.ghClassic : T.ghSteps, V)}${classic ? `<p class="f-warn">${esc(t(T.classicNote))}</p>` : ''}${check(4, T.s4Done)}
        <p class="f-muted" data-jhelp>${esc(t(T.createHelp))}${esc(t(T.helpColon))}<a href="#help?m=settings&amp;a=settings-github-token" data-help-link>${esc(t(T.seeHelp))}</a></p>`;
    }
    if (step === 5) body = `<p>${esc(t(kind === 'gitlab' ? T.s5Gl : T.s5Hint))}</p>${kind === 'gitlab' ? `<dl class="f-dl"><dt>${esc(t(K.cfgPilot))}</dt><dd data-jtri>${esc(cfg.identity.trigram)}</dd></dl>` : ''}${h.fld('jToken', T.token, '', { type: 'password' })}<p class="f-msg" data-msg>${done[5] ? esc(t(T.ok, { b: d.branch })) : ''}</p>
      <div class="f-row"><button type="button" class="primary" data-jact="test">${esc(t(h.access === 'github' ? K.test : T.clone))}</button></div>`;
    if (step === 6) {
      const id = h.c.identity();
      body = `<p class="f-muted">${esc(t(T.s6Hint))}</p>${h.fld('jIvao', K.ivaoVid, id.ivao, { mode: 'numeric' })}${h.fld('jVatsim', ['CID VATSIM', 'VATSIM CID', 'VATSIM-CID', 'CID VATSIM'], id.vatsim, { mode: 'numeric' })}${h.fld('jSimbrief', ['Identifiant SimBrief (nom ou numéro)', 'SimBrief ID (name or number)', 'SimBrief-ID (Name oder Nummer)', 'ID de SimBrief (nombre o número)'], id.simbrief)}<p class="f-msg" data-msg></p>`;
    }
    if (step === 7) body = s.finished ? `<p><b>${esc(s.result || '')}</b></p><p>${esc(t(T.nextOffline))}</p>
      <div class="f-row"><a class="f-btn primary" href="#settings?offline=1">${esc(t(K.offlineData))}</a><a class="f-btn" href="#fuel">${esc(t(T.goFuel))}</a></div><p><a href="#help?t=prepare-flight">${esc(t(T.tutorial))}</a></p>` :
      `<p class="f-msg" data-msg></p><div class="f-row"><button type="button" class="primary" data-jact="finish">${esc(t(T.finish))}</button></div>`;
    const titles = {
      1: T.s1,
      2: T.s2,
      3: T.s3,
      4: T.s4,
      5: T.s5,
      6: T.s6,
      7: s.finished ? (s.result ? null : T.s7Done) : T.s7
    };
    const nav = step === 7 && s.finished ? '' : `<div class="f-row f-join-nav">${idx > 0 ? `<button type="button" data-jact="back">${esc(t(T.back))}</button>` : ''}${step < 7 ? `<button type="button" class="primary" data-jact="next">${esc(t(T.next))}</button>` : ''}</div>`;
    view.innerHTML = `${head}<div class="f-card" data-card="join" data-step="${step}"><p class="f-muted">${esc(t(T.stepOf, { n: idx + 1, m: steps.length }))}</p>
      ${titles[step] ? `<h2>${fill(t(titles[step]), V)}</h2>` : ''}${body}${nav}</div>
      ${s.finished ? '' : `<p class="f-muted">${esc(t(kind === 'gitlab' ? T.laterHintGl : T.laterHint))}</p><div class="f-row"><button type="button" data-jact="quit">${esc(t(T.quit))}</button></div>`}`;

    const card = view.querySelector('[data-card="join"]'),
      say = (text, kind = 'err') => {
        const m = card.querySelector('[data-msg]');
        if (m) {
          m.textContent = text;
          m.dataset.kind = kind;
        }
      },
      val = k => card.querySelector(`[data-f="${k}"]`)?.value.trim() ?? '',
      go = async n => {
        await save(h.own, {
          ...(await load(h.own)),
          step: n
        });
        await render(view, h);
        scrollTo(0, 0);
      };
    card.querySelectorAll('[data-jacc]').forEach(i => i.addEventListener('change', async () => {
      await save(h.own, {
        ...(await load(h.own)),
        account: i.dataset.jacc,
        user: val('jUser') || s.user || ''
      });
      render(view, h);
    }));
    card.querySelectorAll('[data-jdone]').forEach(i => i.addEventListener('change', async () => {
      const cur = await load(h.own);
      await save(h.own, {
        ...cur,
        done: {
          ...(cur.done || {}),
          [i.dataset.jdone]: i.checked
        }
      });
    }));
    view.onclick = async e => {
      const b = e.target.closest('[data-jact]');
      if (!b) return;
      const act = b.dataset.jact,
        cur = await load(h.own);
      if (act === 'quit') {
        if (!await h.c.ask(t(T.quitAsk))) return;
        await h.own.put(STATE, {
          quit: new Date().toISOString(),
          updated_at: new Date().toISOString()
        });
        location.hash = '#settings';
        return;
      }
      if (act === 'back') return go(steps[idx - 1]);
      if (act === 'copyUser') {
        const how = await h.copy(cur.user || '', {
          near: b.closest('.f-row')
        });
        return h.c.notify(t(how === 'shown' ? h.copyShown : T.copied), how === 'shown' ? 'warn' : 'ok');
      }
      if (act === 'next') {
        if (step === 2) {
          const u = val('jUser').replace(/^@/, '');
          if (!u) return h.c.notify(t(T.needUser), 'warn');
          await save(h.own, {
            ...cur,
            user: u
          });
        }
        if (step === 5 && !cur.done?.[5]) return say(t(T.needTest), 'warn');
        if (step === 6) {
          const ivao = val('jIvao'),
            vatsim = val('jVatsim');
          if ((ivao && !/^\d+$/.test(ivao)) || (vatsim && !/^\d+$/.test(vatsim))) return say(t([
            'VID / CID : des chiffres seulement.',
            'VID / CID: digits only.', 'VID / CID: nur Ziffern.', 'VID / CID: solo cifras.'
          ]));
          await h.own.put('device/identity.json', {
            ...h.c.identity(),
            trigram: cfg.identity.trigram,
            ivao,
            vatsim,
            simbrief: val('jSimbrief'),
            updated_at: new Date().toISOString()
          });
          await h.c.reload();
        }
        return go(steps[idx + 1]);
      }
      if (act === 'test') {
        const f = card.querySelector('[data-f="jToken"]'),
          token = f?.value.trim() || '';
        if (!token) return say(t(T.needTest), 'warn');
        // une ligne de passage ne signale rien : un genre sans style (la couleur du texte de la carte), pas l'ambre d'un avertissement (SOG-0590)
        say(t(T.testing), 'info');
        /** Le message d'un échec du test (hors ligne, 404, 401, 403, sinon le texte du transport) et sa gravité : celui de « Tester » depuis toujours ; pour un projet GitLab, les trois textes qui parlent de l'administrateur et du jeton de projet (SOG-0575). */
        const gl = kind === 'gitlab',
          /** La phrase constante d'un échec sans nom : le texte du transport (un tiers) va à la console, jamais à l'écran ; seul un code HTTP entier de 100 à 599 est dit. */
          otherFailure = err => {
            console.warn('[join] test failed:', err?.message || String(err));
            const st = Number.isInteger(err?.status) && err.status >= 100 && err.status <= 599 ? ` (HTTP ${err.status})` : '';

            return t(T.eOther, {
              s: st
            });
          },
          failure = err => [err?.offline ? t(T.offline) : err?.status === 404 ? t(gl ? T.e404Gl : T.e404) : err?.status === 401 ? t(
              gl ? T.e401Gl : T.e401) :
            err?.status === 403 ? t(gl ? T.e403Gl : T.e403) : otherFailure(err),
            err?.offline ? 'warn' : 'err'
          ];
        // GitLab : l'API de l'instance de la configuration (le transport ne connaît que github.com et les instances GitLab ; le jeton ne part que vers cet hôte) ;
        // GitHub : api.github.com (jamais une api reçue)
        const g = {
          repo: d.repo,
          branch: d.branch,
          token,
          ...(kind === 'gitlab' ? {
            provider: 'gitlab',
            api: `https://${d.host}${SogConfig.PROVIDER_TABLE.gitlab.apiPath}`
          } : {})
        };
        /** Le jeton GitLab dit ce qu'il est (§ 10.36, whoami du transport) avant d'être accepté : un jeton personnel est une question (non : rien n'est gardé), une expiration absente ou à plus d'un an et des droits
         *  en trop sont des avertissements dits à la fin ; null s'il faut s'arrêter (échec dit, ou refus à la question), sinon la liste des avertissements. */
        const inspect = async () => {
          let who;
          try {
            who = await h.FD.gitlab(g).whoami();
          } catch (err) {
            say(...failure(err));
            return null;
          }
          if (who.bot !== true && !await h.c.ask(`${t(K.tokenPersonal)} ${t(K.tokenContinue)}`)) {
            say('');
            return null;
          }
          await window.SogSettingsKit
            .teReady; // SOG-0277 : l'expiration dans les 30 jours se dit aussi ; la date du jeton accepté est gardée sur l'appareil
          window.SogSettingsKit.recordOwn(who);
          return tokenWarnings(t, who);
        };
        let warn = [];
        if (h.access === 'github') {
          try {
            await h.FD.github(g).head();
          } catch (err) {
            return say(...failure(err));
          }
          if (kind === 'gitlab') {
            const w = await inspect();
            if (!w) return;
            warn = w;
          }
          const old = h.FD.github.config();
          if (old && old.repo !== d.repo && !await h.c.ask(t(T.replace, {
              r: old.repo
            }))) return say('');
          h.FD.github.save(g);
        } else {
          if (kind === 'gitlab') {
            const w = await inspect();
            if (!w) return;
            warn = w;
          }
          // poste : le lanceur clone (ou reprend) data/ avec le jeton ; il peut demander confirmation dans sa fenêtre
          b.disabled = true;
          const r = await h.setup(h.access, {
            url: SogConfig.cloneUrl(d),
            user: kind === 'github' ? 'x-access-token' : 'oauth2',
            secret: token,
            remember: true,
            author: cfg.identity.trigram
          });
          b.disabled = false;
          await window.SogSettingsKit.ftReady; // les mots des fautes du lanceur : le module est lu avant la phrase
          if (!r?.ok) return say([window.SogSettingsKit.faultLine(h.c, t, r, 'repoTake') ?? window.SogSettingsKit.faultLine(h.c,
              t, {
                code: 'failed'
              }, 'repoTake') ?? '?', h.confirmOpen(r) ?
            t([
              'Cherchez la fenêtre de confirmation derrière les autres.',
              'Look for the confirmation window behind the others.',
              'Suchen Sie das Bestätigungsfenster hinter den anderen.',
              'Busque la ventana de confirmación detrás de las demás.'
            ]) : ''
          ].filter(Boolean).join(' '));
          await h.c.redetect?.();
        }
        if (f) f.value = ''; // le jeton ne reste pas dans la page
        await save(h.own, {
          ...cur,
          done: {
            ...(cur.done || {}),
            5: true
          }
        });
        if (kind === 'gitlab') {
          // pas de pas 6 pour un projet GitLab : le trigramme de la configuration est écrit ici (même document, mêmes champs ; VID, CID et SimBrief restent ceux de l'appareil)
          await h.own.put('device/identity.json', {
            ...h.c.identity(),
            trigram: cfg.identity.trigram,
            updated_at: new Date().toISOString()
          });
          await h.c.reload();
        }
        return say([t(T.ok, {
          b: d.branch
        }), ...warn].join(' '), warn.length ? 'warn' : 'ok');
      }
      if (act === 'finish') {
        b.disabled = true;
        // idem (SOG-0590)
        say(t(T.finishing), 'info');
        const linked = h.access === 'same' || (['github', 'clone', 'adopt'].includes(h.access) && cur.done?.[5]);
        await h.own.put('device/identity.json', {
          ...h.c.identity(),
          trigram: cfg.identity.trigram,
          updated_at: new Date().toISOString()
        });
        if (linked && cfg.usages) {
          const u = {
            ...h.c.usages(),
            ...cfg.usages,
            updated_at: new Date().toISOString()
          };
          u.single = !(u.devices || u.users || u.backend);
          await h.own.put('device/usages.json', u);
        }
        await h.c.reload();
        let result = t(T.idOnly);
        if (linked) {
          const r = await h.c.syncNow(true).catch(e => ({
            error: e?.message || String(e)
          }));
          // la raison d'un échec (texte d'une exception ou du transport) est dite à la console seulement ; l'écran dit une phrase constante
          if (r?.error) console.warn('[join] first sync failed:', r.error);
          result = r?.error ? t(T.syncErr) : t(T.synced);
          // la compagnie : écrite seulement si le dépôt n'en a pas encore (celle du dépôt prime)
          if (!r?.error && cfg.airline?.name) {
            const A = h.airlineDoc(h.FD);
            if (!(await A.get(h.AIRLINE, {
                wait: true
              }).catch(() => null))) {
              // le site de l'invitation ne part JAMAIS dans ce lot (le lanceur refuse un lot qui change `site`) : il passe par son verbe, après le lot
              const {
                site,
                ...airline
              } = cfg.airline;
              await A.put(h.AIRLINE, {
                ...airline,
                schema: 1,
                updated_at: new Date().toISOString(),
                by: cfg.identity.trigram
              });
              await h.c.syncNow(true).catch(() => null);
              if (typeof site === 'string' && site) await window.SogSettingsParts?.access?.companySiteSay({
                t,
                c: h.c,
                FD: h.FD,
                id: {
                  trigram: cfg.identity.trigram
                }
              }, site);
            }
          }
        }
        await save(h.own, {
          ...(await load(h.own)),
          finished: new Date().toISOString(),
          result
        });
        return render(view, h);
      }
    };
  }

  window.SogJoin = {
    STATE,
    load,
    save,
    start,
    stepsFor,
    render,
    T
  };
})();
