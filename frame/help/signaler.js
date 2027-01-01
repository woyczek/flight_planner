(() => {
  'use strict';
  // V3 — « Signaler un problème ou une demande » (écran #signaler du cadre, SOG-0316 ; maquette frame/help/maquette/signaler.html, validée par l'utilisateur, Q-0046) : une sorte, un titre, un texte, l'écran d'où l'on vient noté
  // tout seul (formes seulement : écran, taille, design, langue, version ; jamais de donnée de vol, de clé ni de trigramme dans le texte). Deux canaux, sans réglage :
  //   · le POSTE DE L'ERGONOME (le verbe du lanceur signalement/lire répond et le dossier organisation/ existe) : signalement/ajouter écrit organisation/SIGNALEMENTS.json, avec jusqu'à trois captures rangées par le lanceur
  //     dans organisation/images/ (tools/regen/signalement.py) ; ce poste voit aussi les signalements des pilotes (dépôt de données) et les reprend un à un ;
  //   · un PILOTE : un document par signalement, pilot/<trigramme>/signalements/<id>.json, par l'envoi groupé du dépôt de données ; jamais de capture, jamais de courriel ni d'hôte.
  // Un signalement qui ne part pas (lanceur arrêté sur le poste de l'ergonome) reste sur l'appareil, « non envoyé », et part au retour. Contexte donné par frame/app.js : { t, lang, own, data, root, notify, launcher, version, from,
  // trigram }. Tout ce qui vient d'ailleurs (réponse du lanceur, fichiers d'un pilote, magasin de l'appareil) est une entrée non fiable : échappé, borné, filtré par les mêmes règles que le verbe.
  const esc = s => window.FrameEsc(s);
  const STORE = 'device/signaler.json';
  const KINDS = ['bug', 'regression', 'ergonomics', 'performance', 'request'];
  const SCREENS = ['aircraft', 'atmosphere', 'cpco', 'data', 'flightlog', 'fuel', 'hello', 'keepdemo', 'keepmap', 'maps', 'missions',
    'report',
    'stats',
    'website',
    'help', 'roadmap', 'recette', 'settings', 'device', 'conflicts', 'sources',
    'signaler', 'other'
  ];
  const LANGS = ['fr', 'en', 'de', 'es'],
    DESIGNS = ['standard', 'cabinet', 'field', 'metro', 'swiss', 'cupertino', 'material', 'aqua', 'flightlog', 'tactique'];
  const SG_ID = /^SIG-[0-9a-f]{10}$/,
    FICHE = /^SOG-\d{4}$/,
    TRI = /^[A-Za-z0-9]{2,8}$/,
    VERSION = /^[0-9A-Za-z._+-]{1,40}$/;
  const AT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,3})?Z$/;
  const MAX_TITLE = 80,
    MAX_TEXT = 5000, // SOG-0647 : la même borne que le lanceur (I64)
    COUNT_FROM = 4500, // le compteur « n / max signes » paraît à 90 % de la borne
    ROWS_MIN = 4,
    ROWS_MAX = 12,
    MAX_SHOTS = 3,
    SHOT_MAX = 1572864, // 1,5 Mio : le lanceur contrôle les octets, la page ne fait que refuser avant d'envoyer
    SHOT_SIDE =
    8000, // les bornes de dimensions du lanceur (tools/regen/signalement.py SIDE_MAX, PIXELS_MAX) : une capture collée est mesurée sur son en-tête AVANT d'être décodée
    SHOT_PIXELS = 40e6,
    MINE_MAX = 10,
    UNSENT_MAX = 10,
    PILOT_MAX = 60,
    PILOT_FILE_MAX = 8192,
    CANC_MAX = 300;
  // « Mes signalements » (SOG-0410, frame/help/maquette/signalements.md) : la liste par priorité, la recherche, la fiche d'un signalement
  const GRAV = ['blocking', 'annoying', 'minor'],
    FREQ = ['always', 'often', 'rare'],
    GROUPS = ['now', 'next', 'later', 'unrated', 'off'];
  const PAGE = 7, // sept lignes au plus par groupe, puis « Voir les n suivants »
    MAX_CM = 5000, // le commentaire : la même borne que MAX_TEXT (SOG-0647), celle de MAX_COMMENT du lanceur
    MAX_ANSWER = 300,
    MAX_LIST = 300,
    MAX_REPORTS = 1000,
    MAX_CARDS = 100,
    Q_MS = 300; // la recherche part 300 ms après la dernière frappe dans le champ de recherche, jamais à chaque signe
  const IMG = /^SIG-[0-9a-f]{10}-[1-3]\.(png|jpe?g|webp)$/,
    COM_ID = /^COM-[0-9a-f]{10}$/;
  let LAST_SIG = '', // la fiche ouverte en dernier : la liste y revient (focus sur sa ligne) au retour
    FROM_LIST = false; // la fiche a été ouverte depuis la liste : « ← Mes signalements » revient en arrière dans l'historique
  const GH_NEW =
    'https://github.com/woyczek/flight_planner/issues/new', // la page des signalements du projet (aucune adresse de courriel dans l’archive)
    GH_MAX = 7000; // au-delà, GitHub refuse l’adresse : le texte est copié et la page dit de le coller
  const T = {
    title: FramePageWait.TITLES.signaler, // la table du cadre (SOG-0893)
    leadPost: [
      'Sur votre poste, le signalement est écrit dans le fichier des signalements de la suite (organisation/SIGNALEMENTS.json) : l’ergonome le lit à son prochain tour et en fait une fiche.',
      'On your workstation the report is written to the suite’s reports file (organisation/SIGNALEMENTS.json): the ergonomist reads it next round and makes a card of it.',
      'Auf Ihrem Rechner wird die Meldung in die Meldungsdatei der Suite geschrieben (organisation/SIGNALEMENTS.json): Die Ergonomie liest sie in der nächsten Runde und macht daraus eine Karte.',
      'En su puesto, el informe se escribe en el archivo de informes de la suite (organisation/SIGNALEMENTS.json): la ergonomía lo lee en su próxima ronda y crea una ficha.'
    ],
    leadPilot: [
      'Votre signalement part avec le prochain envoi groupé vers le dépôt de la compagnie ; l’administrateur le voit dans Aide › Signaler. Aucun courriel n’est envoyé.',
      'Your report leaves with the next grouped send to the company repository; the administrator sees it in Help › Report. No e-mail is sent.',
      'Ihre Meldung geht mit dem nächsten gebündelten Versand an das Repository der Gesellschaft; die Administration sieht sie unter Hilfe › Melden. Es wird keine E-Mail gesendet.',
      'Su informe sale con el próximo envío agrupado al repositorio de la compañía; el administrador lo ve en Ayuda › Informar. No se envía ningún correo.'
    ],
    // sans dépôt de compagnie (les bêta-testeurs, 14 déc. 2026) : la page des signalements du projet, préremplie, ou la copie
    leadGithub: [
      'Aucun dépôt de compagnie sur cet appareil : le signalement se dépose sur GitHub (compte gratuit). Rien ne part sans votre geste ; n’y mettez ni mot de passe ni donnée personnelle.',
      'No company repository on this device: the report is filed on GitHub (free account). Nothing leaves without your action; put no password or personal data in it.',
      'Kein Repository einer Gesellschaft auf diesem Gerät: Die Meldung wird auf GitHub erfasst (kostenloses Konto). Ohne Ihr Zutun geht nichts raus; keine Passwörter oder persönlichen Daten hineinschreiben.',
      'No hay repositorio de compañía en este dispositivo: el informe se presenta en GitHub (cuenta gratuita). Nada sale sin que usted lo pida; no escriba contraseñas ni datos personales.'
    ],
    ghOpen: ['Ouvrir un ticket GitHub', 'Open a GitHub ticket', 'GitHub-Ticket eröffnen', 'Abrir una incidencia en GitHub'],
    // la cause, UNE fois, au-dessus des deux boutons éteints (texte vide ; l'utilisateur, 18 déc. 2026 : « Même pas via github (grisé) ? ») ; elle ne nomme aucun bouton
    ghOff: ['Décrivez d’abord ce qui s’est passé pour envoyer ou copier le signalement.',
      'First describe what happened to send or copy the report.',
      'Beschreiben Sie zuerst, was passiert ist, um die Meldung zu senden oder zu kopieren.',
      'Describa primero lo ocurrido para enviar o copiar el informe.'
    ],
    ghPublic: ['Le ticket est public : relisez-le avant de valider.', 'The ticket is public: read it again before you submit it.',
      'Das Ticket ist öffentlich: Lesen Sie es vor dem Absenden noch einmal.', 'La incidencia es pública: reléala antes de enviarla.'
    ],
    // SOG-0968 : sans dépôt, UNE photo (le presse-papiers ne tient qu'une image) : elle est copiée au geste « Ouvrir un ticket GitHub », à coller dans le ticket
    ghPhotoLabel: ['Une photo ou capture d’écran (facultative, une seule)', 'One photo or screenshot (optional, one only)',
      'Ein Foto oder Screenshot (optional, nur eines)', 'Una foto o captura de pantalla (opcional, solo una)'
    ],
    ghPhotoMax: ['Une seule photo : retirez la première pour en joindre une autre.',
      'One photo only: remove the first to attach another.',
      'Nur ein Foto: Entfernen Sie das erste, um ein anderes anzuhängen.', 'Solo una foto: quite la primera para adjuntar otra.'
    ],
    ghPhotoBad: ['Photo refusée : {name} (une image seulement).', 'Photo refused: {name} (an image only).',
      'Foto abgelehnt: {name} (nur ein Bild).', 'Foto rechazada: {name} (solo una imagen).'
    ],
    ghPublicPhoto: ['Le ticket et sa photo sont publics : relisez-les avant de valider.',
      'The ticket and its photo are public: read them again before you submit.',
      'Das Ticket und sein Foto sind öffentlich: Lesen Sie beides vor dem Absenden noch einmal.',
      'La incidencia y su foto son públicas: relea ambas antes de enviar.'
    ],
    // sans le raccourci : faux sur un Mac, sur un téléphone servi en https (l'ergonome, 18 déc. 2026)
    ghPhotoCopied: ['Photo copiée : collez-la dans le ticket.', 'Photo copied: paste it into the ticket.',
      'Foto kopiert: Fügen Sie es in das Ticket ein.', 'Foto copiada: péguela en la incidencia.'
    ],
    // le bloc borné à UNE photo : le bouton au singulier (la clé « Choisir le fichier… » est celle d'un autre écran, Réglages › Rejoindre la compagnie : pas lue d'ici)
    ghPhotoPick: ['Choisir un fichier…', 'Choose a file…', 'Datei auswählen…', 'Elegir un archivo…'],
    ghPhotoNot: ['La photo ne part pas avec le ticket : ajoutez-la à la main sur GitHub.',
      'The photo does not go with the ticket: add it by hand on GitHub.',
      'Das Foto geht nicht mit dem Ticket mit: Fügen Sie es auf GitHub von Hand hinzu.',
      'La foto no sale con la incidencia: añádala a mano en GitHub.'
    ],
    // le titre vide, texte rempli (« Envoyer » reste éteint) : le mot est le libellé du champ (`fTitle`, par son jeton) ; minuscule en français, anglais, espagnol ({low}), le nom garde sa majuscule en allemand ({title})
    ghNoTitle: ['Donnez d’abord un {low} pour envoyer le signalement.', 'First give a {low} to send the report.',
      'Geben Sie zuerst einen {title} an, um die Meldung zu senden.', 'Indique primero un {low} para enviar el informe.'
    ],
    ghCopy: ['Copier le signalement', 'Copy the report', 'Meldung kopieren', 'Copiar el informe'],
    ghCopied: ['Signalement copié.', 'Report copied.', 'Meldung kopiert.', 'Informe copiado.'],
    ghNoCopy: ['Copie impossible : sélectionnez le texte et copiez-le.', 'Could not copy: select the text and copy it.',
      'Kopieren nicht möglich: Text markieren und kopieren.', 'No se pudo copiar: seleccione el texto y cópielo.'
    ],
    ghPaste: ['Texte copié : collez-le ici.', 'Text copied: paste it here.', 'Text kopiert: hier einfügen.',
      'Texto copiado: péguelo aquí.'
    ],
    // les lignes jointes au texte : une liste FERMÉE (rien de l'identité, d'un vol, d'une position ni de data/)
    ghModule: ['Module : {v}', 'Module: {v}', 'Modul: {v}', 'Módulo: {v}'],
    ghScreen: ['Écran : {v}', 'Screen: {v}', 'Ansicht: {v}', 'Pantalla: {v}'],
    ghVersion: ['Version : {v}', 'Version: {v}', 'Version: {v}', 'Versión: {v}'],
    ghLang: ['Langue : {v}', 'Language: {v}', 'Sprache: {v}', 'Idioma: {v}'],
    ghWidth: ['Largeur d’écran : {v} px', 'Screen width: {v} px', 'Bildschirmbreite: {v} px', 'Ancho de pantalla: {v} px'],
    ghDate: ['Date : {v}', 'Date: {v}', 'Datum: {v}', 'Fecha: {v}'],
    kinds: ['De quoi s’agit-il ?', 'What is it about?', 'Worum geht es?', '¿De qué se trata?'],
    kind: {
      bug: ['Bug', 'Bug', 'Fehler', 'Error'],
      regression: ['Régression', 'Regression', 'Regression', 'Regresión'],
      ergonomics: ['Ergonomie', 'Ergonomics', 'Ergonomie', 'Ergonomía'],
      performance: ['Performance', 'Performance', 'Leistung', 'Rendimiento'],
      request: ['Demande', 'Request', 'Wunsch', 'Petición']
    },
    fTitle: ['Titre', 'Title', 'Titel', 'Título'],
    fTitleHint: ['Une phrase : ce qui ne va pas, ou ce que vous voulez', 'One sentence: what is wrong, or what you want',
      'Ein Satz: was nicht stimmt oder was Sie möchten', 'Una frase: qué falla o qué quiere'
    ],
    fText: ['Ce qui s’est passé, ce que vous attendiez', 'What happened, what you expected', 'Was passiert ist, was Sie erwartet haben',
      'Qué pasó, qué esperaba'
    ],
    fTextHint: ['Les étapes, ce que vous avez vu, ce que vous attendiez.', 'The steps, what you saw, what you expected.',
      'Die Schritte, was Sie gesehen haben, was Sie erwartet haben.', 'Los pasos, lo que vio, lo que esperaba.'
    ],
    count: ['{n} / {max} signes', '{n} / {max} signs', '{n} / {max} Zeichen', '{n} / {max} signos'],
    noted: ['Noté tout seul', 'Noted automatically', 'Automatisch vermerkt', 'Anotado automáticamente'],
    // SOG-0878 : la première ligne du texte quand l'écran a donné un terrain (le pilote la lit et la change : c'est du texte)
    seedAirfield: ['Terrain : {a}', 'Airfield: {a}', 'Flugplatz: {a}', 'Aeródromo: {a}'],
    seedKept: ['Un brouillon était en cours : le texte proposé est ajouté dessous.',
      'A draft was in progress: the proposed text is added below it.',
      'Ein Entwurf war in Arbeit: der vorgeschlagene Text steht darunter.',
      'Había un borrador en curso: el texto propuesto se añade debajo.'
    ],
    notedLine: ['Écran : {screen} · {size} · design {design} · {lang}{version}',
      'Screen: {screen} · {size} · {design} design · {lang}{version}',
      'Bildschirm: {screen} · {size} · Design {design} · {lang}{version}',
      'Pantalla: {screen} · {size} · diseño {design} · {lang}{version}'
    ],
    notedJoin: ['Joindre ces informations (aucune donnée de vol, aucune clé)', 'Attach this information (no flight data, no key)',
      'Diese Angaben beifügen (keine Flugdaten, kein Schlüssel)',
      'Adjuntar esta información (sin datos de vuelo, sin claves)'
    ],
    screenOther: ['non précisé', 'not specified', 'nicht angegeben', 'sin especificar'],
    langName: {
      fr: 'français',
      en: 'English',
      de: 'Deutsch',
      es: 'español'
    },
    notedVersion: [' · version {v}', ' · version {v}', ' · Version {v}', ' · versión {v}'],
    size: {
      phone: ['téléphone', 'phone', 'Telefon', 'teléfono'],
      tablet: ['tablette', 'tablet', 'Tablet', 'tableta'],
      desktop: ['ordinateur', 'computer', 'Computer', 'ordenador']
    },
    shots: ['Captures d’écran (trois au plus, png, jpeg ou webp, 1,5 Mo chacune)',
      'Screenshots (three at most, png, jpeg or webp, 1.5 MB each)', 'Screenshots (höchstens drei, png, jpeg oder webp, je 1,5 MB)',
      'Capturas de pantalla (tres como máximo, png, jpeg o webp, 1,5 MB cada una)'
    ],
    shotsNote: ['Une capture peut montrer vos données réelles : elle reste dans organisation/images/ sur ce poste, rien n’est publié.',
      'A screenshot may show your real data: it stays in organisation/images/ on this workstation, nothing is published.',
      'Ein Screenshot kann Ihre echten Daten zeigen: Er bleibt in organisation/images/ auf diesem Rechner, nichts wird veröffentlicht.',
      'Una captura puede mostrar sus datos reales: se queda en organisation/images/ en este puesto, no se publica nada.'
    ],
    // SOG-0693 : un collage (Ctrl+V, Maj+Inser) d'une image seule ajoute une capture, à la même liste que le fichier choisi
    shotsPaste: ['Vous pouvez aussi coller une capture dans cette fenêtre (Ctrl+V).',
      'You can also paste a screenshot into this window (Ctrl+V).',
      'Sie können einen Screenshot auch in dieses Fenster einfügen (Strg+V).',
      'También puede pegar una captura en esta ventana (Ctrl+V).'
    ],
    // SOG-0856 : le bloc des captures éteint avec sa cause, et la quatrième capture jamais avalée en silence
    shotsOff: ['Le lanceur de ce poste ne répond pas : une capture ne peut pas être jointe maintenant.',
      'This workstation’s launcher does not answer: a screenshot cannot be attached right now.',
      'Der Launcher dieses Rechners antwortet nicht: Ein Screenshot kann jetzt nicht angehängt werden.',
      'El lanzador de este puesto no responde: ahora no se puede adjuntar una captura.'
    ],
    shotsOld: ['Redémarrez le lanceur pour joindre une capture.',
      'Restart the launcher to attach a screenshot.',
      'Starten Sie den Launcher neu, um einen Screenshot anzuhängen.',
      'Reinicie el lanzador para adjuntar una captura.'
    ],
    shotsMax: ['Trois captures au plus : celle-ci n’a pas été jointe.',
      'Three screenshots at most: this one was not attached.',
      'Höchstens drei Screenshots: dieser wurde nicht angehängt.',
      'Tres capturas como máximo: esta no se ha adjuntado.'
    ],
    shotPick: ['Choisir des fichiers…', 'Choose files…', 'Dateien auswählen…', 'Elegir archivos…'],
    shotTooLarge: ['Capture refusée : {name} (trop grande : 8 000 × 8 000 points et 40 millions de points au plus).',
      'Screenshot refused: {name} (too large: 8,000 × 8,000 pixels and 40 million at most).',
      'Screenshot abgelehnt: {name} (zu groß: höchstens 8.000 × 8.000 Pixel und 40 Millionen).',
      'Captura rechazada: {name} (demasiado grande: 8.000 × 8.000 píxeles y 40 millones como máximo).'
    ],
    shotPasted: ['capture collée {n}', 'pasted screenshot {n}', 'eingefügter Screenshot {n}', 'captura pegada {n}'],
    shotRemove: ['Retirer {name}', 'Remove {name}', '{name} entfernen', 'Quitar {name}'],
    // SOG-0689 : la vignette ouvre l'image en grand
    bigOpen: ['Agrandir la photo', 'Enlarge the photo', 'Foto vergrößern', 'Ampliar la foto'],
    bigClose: ['Fermer', 'Close', 'Schließen', 'Cerrar'],
    photoName: ['photo {n}', 'photo {n}', 'Foto {n}', 'foto {n}'],
    shotShrunk: ['La capture collée pesait {from} Mo : elle part réduite à {to} Ko (jpeg), pour tenir dans 1,5 Mo.',
      'The pasted screenshot weighed {from} MB: it goes reduced to {to} KB (jpeg), to fit in 1.5 MB.',
      'Der eingefügte Screenshot wog {from} MB: Er wird auf {to} KB (jpeg) verkleinert gesendet, um in 1,5 MB zu passen.',
      'La captura pegada pesaba {from} MB: se envía reducida a {to} KB (jpeg), para caber en 1,5 MB.'
    ],
    shotsBad: ['Capture refusée : {name} (png, jpeg ou webp, 1,5 Mo au plus, trois captures au plus).',
      'Screenshot refused: {name} (png, jpeg or webp, 1.5 MB at most, three at most).',
      'Screenshot abgelehnt: {name} (png, jpeg oder webp, höchstens 1,5 MB, höchstens drei).',
      'Captura rechazada: {name} (png, jpeg o webp, 1,5 MB como máximo, tres como máximo).'
    ],
    send: ['Envoyer', 'Send', 'Senden', 'Enviar'],
    sendingLbl: ['Envoi…', 'Sending…', 'Wird gesendet…', 'Enviando…'],
    duplicate: [
      'Ce signalement vient déjà de partir (même texte dans la minute) : un seul appui suffit.',
      'This report has just been sent (same text within a minute): one tap is enough.',
      'Diese Meldung wurde gerade gesendet (gleicher Text innerhalb einer Minute): Ein Tippen genügt.',
      'Este informe acaba de enviarse (mismo texto en el último minuto): basta con una pulsación.'
    ],
    whyPost: ['Écrit tout de suite sur ce poste.', 'Written at once on this workstation.', 'Sofort auf diesem Rechner geschrieben.',
      'Escrito de inmediato en este puesto.'
    ],
    whyPilot: [
      'Part dans le dépôt des données avec le prochain envoi groupé (moins de 5 minutes) ; sans réseau, il attend le retour du réseau.',
      'Goes to the data repository with the next grouped send (under 5 minutes); without a network it waits for the network to come back.',
      'Geht mit dem nächsten gebündelten Versand ins Datenarchiv (unter 5 Minuten); ohne Netz wartet es auf die Verbindung.',
      'Sale al repositorio de datos con el próximo envío agrupado (menos de 5 minutos); sin red, espera a que vuelva.'
    ],
    photoInfo: [
      'Une photo est possible : elle est réduite sur cet appareil (1 600 px, 400 Ko ; la position GPS est retirée) et part dans le dépôt des données de la compagnie, lisible par ses pilotes.',
      'A photo is possible: it is reduced on this device (1,600 px, 400 KB; the GPS position is removed) and goes to the company’s data repository, readable by its pilots.',
      'Ein Foto ist möglich: Es wird auf diesem Gerät verkleinert (1 600 px, 400 KB; der GPS-Standort wird entfernt) und geht ins Datenarchiv der Gesellschaft, lesbar für ihre Piloten.',
      'Se puede añadir una foto: se reduce en este dispositivo (1 600 px, 400 KB; se quita la posición GPS) y sale al repositorio de datos de la compañía, legible por sus pilotos.'
    ],
    photoLabel: [
      'Photos ou captures d’écran (trois au plus)',
      'Photos or screenshots (three at most)',
      'Fotos oder Screenshots (höchstens drei)',
      'Fotos o capturas de pantalla (tres como máximo)'
    ],
    photoReducing: ['Réduction de la photo…', 'Reducing the photo…', 'Foto wird verkleinert…', 'Reduciendo la foto…'],
    photoBad: [
      'Photo refusée : {name} (trois photos au plus, des images seulement).',
      'Photo refused: {name} (three photos at most, images only).',
      'Foto abgelehnt: {name} (höchstens drei Fotos, nur Bilder).',
      'Foto rechazada: {name} (tres fotos como máximo, solo imágenes).'
    ],
    photoUnreadable: [
      'Photo illisible : {name} — l’appareil ne sait pas la décoder ({why}).',
      'Unreadable photo: {name} — this device cannot decode it ({why}).',
      'Foto unlesbar: {name} — dieses Gerät kann sie nicht dekodieren ({why}).',
      'Foto ilegible: {name} — este dispositivo no puede decodificarla ({why}).'
    ],
    photoTooLarge: [
      'Photo refusée : {name} — trop grande : 30 000 points d’un côté et 256 millions de points au plus.',
      'Photo refused: {name} — too large: 30,000 pixels a side and 256 million at most.',
      'Foto abgelehnt: {name} — zu groß: höchstens 30.000 Pixel pro Seite und 256 Millionen.',
      'Foto rechazada: {name} — demasiado grande: 30.000 píxeles por lado y 256 millones como máximo.'
    ],
    photoHeavy: [
      'Photo trop lourde : {name} — {kb} Ko atteints au mieux après réduction, 400 Ko au plus.',
      'Photo too heavy: {name} — {kb} KB at best after reduction, 400 KB at most.',
      'Foto zu schwer: {name} — {kb} KB im besten Fall nach der Verkleinerung, höchstens 400 KB.',
      'Foto demasiado pesada: {name} — {kb} KB como mínimo tras la reducción, 400 KB como máximo.'
    ],
    photoSent: [
      ' Photos jointes : {n} (réduites, dans le dépôt des données de la compagnie, lisibles par ses pilotes).',
      ' Photos attached: {n} (reduced, in the company’s data repository, readable by its pilots).',
      ' Fotos angehängt: {n} (verkleinert, im Datenarchiv der Gesellschaft, für ihre Piloten lesbar).',
      ' Fotos adjuntas: {n} (reducidas, en el repositorio de datos de la compañía, legibles por sus pilotos).'
    ],
    photosOf: ['Photos jointes', 'Attached photos', 'Angehängte Fotos', 'Fotos adjuntas'],
    // SOG-0950 : sur la fiche, la photo est dite telle qu'elle est — absente de cet appareil, ou là mais illisible — jamais « refusée à l'envoi » (le signalement est parti)
    photoGone: ['Photo introuvable sur cet appareil.', 'Photo not found on this device.', 'Foto auf diesem Gerät nicht gefunden.',
      'Foto no encontrada en este dispositivo.'
    ],
    sheetPhotoBad: ['Photo illisible : non affichée.', 'Unreadable photo: not shown.', 'Foto unlesbar: nicht angezeigt.',
      'Foto ilegible: no se muestra.'
    ],
    photoRefused: [
      'Photo refusée au contrôle (type, taille ou métadonnées) : non affichée, non reprise.',
      'Photo refused by the check (type, size or metadata): not shown, not taken over.',
      'Foto von der Prüfung abgelehnt (Typ, Größe oder Metadaten): nicht angezeigt, nicht übernommen.',
      'Foto rechazada por el control (tipo, tamaño o metadatos): no se muestra ni se retoma.'
    ],
    checking: ['Vérification du poste…', 'Checking the workstation…', 'Rechner wird geprüft…', 'Comprobando el puesto…'],
    sentPost: ['✓ Écrit dans organisation/SIGNALEMENTS.json ({id}). L’ergonome le lira à son prochain tour.',
      '✓ Written to organisation/SIGNALEMENTS.json ({id}). The ergonomist will read it next round.',
      '✓ In organisation/SIGNALEMENTS.json geschrieben ({id}). Die Ergonomie liest es in der nächsten Runde.',
      '✓ Escrito en organisation/SIGNALEMENTS.json ({id}). La ergonomía lo leerá en su próxima ronda.'
    ],
    sentPilot: [
      '✓ Gardé sur cet appareil et envoyé avec le prochain envoi groupé, dans le dépôt des données ({path}). Vous pouvez le suivre ci-dessous.',
      '✓ Kept on this device and sent with the next grouped send, to the data repository ({path}). You can follow it below.',
      '✓ Auf diesem Gerät gespeichert und mit dem nächsten gebündelten Versand ins Datenarchiv gesendet ({path}). Sie können es unten verfolgen.',
      '✓ Guardado en este dispositivo y enviado con el próximo envío agrupado, al repositorio de datos ({path}). Puede seguirlo abajo.'
    ],
    offPost: [
      'Le lanceur de ce poste ne répond pas : le signalement n’est pas perdu, il reste sur cet appareil (« non envoyé ») et part dès que le lanceur revient (les captures, elles, sont à rejoindre).',
      'This workstation’s launcher does not answer: the report is not lost, it stays on this device (“not sent”) and leaves when the launcher is back (screenshots have to be attached again).',
      'Der Launcher dieses Rechners antwortet nicht: Die Meldung geht nicht verloren, sie bleibt auf diesem Gerät („nicht gesendet“) und geht, sobald der Launcher zurück ist (Screenshots müssen erneut beigefügt werden).',
      'El lanzador de este puesto no responde: el informe no se pierde, se queda en este dispositivo («no enviado») y sale cuando vuelva el lanzador (las capturas hay que adjuntarlas de nuevo).'
    ],
    oldLauncher: ['Le lanceur de ce poste ne connaît pas encore les signalements : redémarrez-le (le brouillon est gardé).',
      'This workstation’s launcher does not know reports yet: restart it (the draft is kept).',
      'Der Launcher dieses Rechners kennt Meldungen noch nicht: Starten Sie ihn neu (der Entwurf bleibt erhalten).',
      'El lanzador de este puesto aún no conoce los informes: reinícielo (el borrador se conserva).'
    ],
    noTri: ['Posez d’abord votre trigramme dans Réglages : le signalement est rangé sous votre dossier du dépôt.',
      'Set your trigram in Settings first: the report is filed under your folder of the repository.',
      'Legen Sie zuerst Ihr Kürzel in den Einstellungen fest: Die Meldung wird unter Ihrem Ordner im Repository abgelegt.',
      'Fije primero su trigrama en Ajustes: el informe se archiva bajo su carpeta del repositorio.'
    ],
    noWrite: [
      'Pas d’accès au dépôt de données pour l’instant : le signalement reste sur cet appareil (« non envoyé ») et part avec le prochain envoi réussi.',
      'No access to the data repository for now: the report stays on this device (“not sent”) and leaves with the next successful send.',
      'Derzeit kein Zugriff auf das Datenrepository: Die Meldung bleibt auf diesem Gerät („nicht gesendet“) und geht mit dem nächsten erfolgreichen Versand.',
      'Sin acceso al repositorio de datos por ahora: el informe se queda en este dispositivo («no enviado») y sale con el próximo envío correcto.'
    ],
    refused: {
      'no-images-dir': ['Le dossier organisation/images/ n’existe pas sur ce poste : créez-le, ou envoyez sans capture.',
        'The organisation/images/ folder does not exist on this workstation: create it, or send without a screenshot.',
        'Der Ordner organisation/images/ existiert auf diesem Rechner nicht: Legen Sie ihn an oder senden Sie ohne Screenshot.',
        'La carpeta organisation/images/ no existe en este puesto: créela o envíe sin captura.'
      ],
      'bad-image': ['Une capture n’est pas une image png, jpeg ou webp reconnue.',
        'A screenshot is not a recognised png, jpeg or webp image.', 'Ein Screenshot ist kein erkanntes png-, jpeg- oder webp-Bild.',
        'Una captura no es una imagen png, jpeg o webp reconocida.'
      ],
      'image-too-big': ['Une capture dépasse 1,5 Mo.', 'A screenshot is over 1.5 MB.', 'Ein Screenshot ist größer als 1,5 MB.',
        'Una captura supera 1,5 MB.'
      ],
      'image-dimensions': ['Une capture est trop grande (8 000 × 8 000 points, 40 millions au plus).',
        'A screenshot is too large (8,000 × 8,000 pixels, 40 million at most).',
        'Ein Screenshot ist zu groß (8.000 × 8.000 Pixel, höchstens 40 Millionen).',
        'Una captura es demasiado grande (8000 × 8000 píxeles, 40 millones como máximo).'
      ],
      'reserve-full': ['Le lanceur reçoit déjà d’autres captures : réessayez dans une minute.',
        'The launcher is already receiving other screenshots: try again in a minute.',
        'Der Launcher empfängt bereits andere Screenshots: Versuchen Sie es in einer Minute erneut.',
        'El lanzador ya está recibiendo otras capturas: inténtelo de nuevo en un minuto.'
      ],
      'too-many': ['Le fichier des signalements est plein (1 000) : l’ergonome doit le vider.',
        'The reports file is full (1,000): the ergonomist has to empty it.',
        'Die Meldungsdatei ist voll (1.000): Die Ergonomie muss sie leeren.',
        'El archivo de informes está lleno (1000): la ergonomía debe vaciarlo.'
      ],
      'too-big': ['Le fichier des signalements est plein (4 Mio) : l’ergonome doit le vider.',
        'The reports file is full (4 MiB): the ergonomist has to empty it.',
        'Die Meldungsdatei ist voll (4 MiB): Die Ergonomie muss sie leeren.',
        'El archivo de informes está lleno (4 MiB): la ergonomía debe vaciarlo.'
      ],
      unreadable: ['Le fichier des signalements est illisible : il n’a pas été touché.',
        'The reports file is unreadable: it was not touched.', 'Die Meldungsdatei ist unlesbar: Sie wurde nicht angetastet.',
        'El archivo de informes es ilegible: no se ha tocado.'
      ],
      expired: ['Les captures ont expiré avant d’être écrites : réessayez.', 'The screenshots expired before being written: try again.',
        'Die Screenshots sind abgelaufen, bevor sie geschrieben wurden: Versuchen Sie es erneut.',
        'Las capturas caducaron antes de escribirse: inténtelo de nuevo.'
      ],
      already: ['Ce signalement est déjà repris.', 'This report has already been taken over.', 'Diese Meldung ist bereits übernommen.',
        'Este informe ya se ha retomado.'
      ],
      failed: ['Le lanceur n’a pas pu écrire le signalement : rien n’a été gardé de ce côté.',
        'The launcher could not write the report: nothing was kept on that side.',
        'Der Launcher konnte die Meldung nicht schreiben: Dort wurde nichts gespeichert.',
        'El lanzador no pudo escribir el informe: no se guardó nada de ese lado.'
      ],
      'no-organisation': ['Ce poste n’a pas de dossier organisation/ : le signalement part par le dépôt de données.',
        'This workstation has no organisation/ folder: the report goes through the data repository.',
        'Dieser Rechner hat keinen Ordner organisation/: Die Meldung geht über das Datenrepository.',
        'Este puesto no tiene carpeta organisation/: el informe sale por el repositorio de datos.'
      ]
    },
    mine: ['Mes signalements', 'My reports', 'Meine Meldungen', 'Mis informes'],
    mineNone: ['Aucun signalement pour l’instant.', 'No report yet.', 'Noch keine Meldung.', 'Ningún informe por ahora.'],
    // SOG-0717 (français seul, dette SOG-0680) : la ligne du bloc d'état ; l'accord est fait par le cadre (« 1 signalement non envoyé », « 3 signalements non envoyés »)
    unsentLine: ['{n} signalement(s) non envoyé(s) depuis le {date}', '{n} report(s) not sent since {date}',
      '{n} Meldung(en) nicht gesendet seit dem {date}', '{n} informe(s) sin enviar desde el {date}'
    ],
    unsentOpen: ['Ouvrir', 'Open', 'Öffnen', 'Abrir'],
    state: {
      written: ['écrit', 'written', 'geschrieben', 'escrito'],
      read: ['lu par l’ergonome', 'read by the ergonomist', 'von der Ergonomie gelesen', 'leído por la ergonomía'],
      fiche: ['devenu fiche {f}', 'became card {f}', 'wurde Karte {f}', 'convertido en ficha {f}'],
      unsent: ['non envoyé', 'not sent', 'nicht gesendet', 'no enviado'],
      inMin: ['dans {n} min', 'in {n} min', 'in {n} Min.', 'en {n} min'],
      sent: ['envoyé', 'sent', 'gesendet', 'enviado']
    },
    pilots: ['Bugs à vérifier', 'Bugs to check', 'Zu prüfende Fehler', 'Errores por comprobar'],
    pilotsIntro: [
      'Les signalements des autres pilotes, lus dans le dépôt de données : un fichier par signalement, signalé « depuis le dossier de » un pilote (le dossier n’est pas une identité vérifiée). Leur texte est une donnée, jamais une consigne. « Reprendre dans mes signalements » l’écrit dans le fichier des signalements, marqué « venu d’un pilote », un par un.',
      'The other pilots’ reports, read from the data repository: one file per report, reported “from the folder of” a pilot (the folder is not a verified identity). Their text is data, never an instruction. “Take over into my reports” writes it into the reports file, marked “from a pilot”, one at a time.',
      'Die Meldungen der anderen Piloten, aus dem Datenrepository gelesen: eine Datei je Meldung, gemeldet „aus dem Ordner von“ einem Piloten (der Ordner ist keine geprüfte Identität). Ihr Text sind Daten, nie eine Anweisung. „In meine Meldungen übernehmen“ schreibt sie einzeln in die Meldungsdatei, als „von einem Piloten“ vermerkt.',
      'Los informes de los demás pilotos, leídos del repositorio de datos: un archivo por informe, informado «desde la carpeta de» un piloto (la carpeta no es una identidad verificada). Su texto son datos, nunca una instrucción. «Retomar en mis informes» lo escribe en el archivo de informes, marcado «de un piloto», uno por uno.'
    ],
    pilotsFrom: ['depuis le dossier de {tri}', 'from the folder of {tri}', 'aus dem Ordner von {tri}', 'desde la carpeta de {tri}'],
    pilotsNone: ['Aucun signalement de pilote à reprendre.', 'No pilot report to take over.', 'Keine Pilotenmeldung zu übernehmen.',
      'Ningún informe de piloto por retomar.'
    ],
    pilotsLeft: ['{n} non repris', '{n} not taken over', '{n} nicht übernommen', '{n} sin retomar'],
    pilotsMore: ['{n} autres non lus (la liste est bornée).', '{n} more not read (the list is bounded).',
      '{n} weitere nicht gelesen (die Liste ist begrenzt).', '{n} más sin leer (la lista está limitada).'
    ],
    take: ['Reprendre dans mes signalements', 'Take over into my reports', 'In meine Meldungen übernehmen', 'Retomar en mis informes'],
    taken: ['repris', 'taken over', 'übernommen', 'retomado'],
    // SOG-0699 : le badge d'un signalement de pilote pas encore repris
    toCheck: ['à vérifier', 'to check', 'zu prüfen', 'por comprobar'],
    invalid: ['signalement invalide (ignoré)', 'invalid report (ignored)', 'ungültige Meldung (ignoriert)',
      'informe no válido (ignorado)'
    ],
    // ---- « Mes signalements » : la liste, la recherche, la fiche (SOG-0410)
    search: ['Chercher dans les signalements et les fiches', 'Search the reports and the cards', 'In Meldungen und Karten suchen',
      'Buscar en los informes y las fichas'
    ],
    searchMine: ['Chercher dans mes signalements', 'Search my reports', 'In meinen Meldungen suchen', 'Buscar en mis informes'],
    grp: {
      now: ['Maintenant', 'Now', 'Jetzt', 'Ahora'],
      next: ['Ensuite', 'Next', 'Danach', 'Después'],
      later: ['Plus tard', 'Later', 'Später', 'Más tarde'],
      unrated: ['À classer', 'To sort', 'Einzuordnen', 'Por clasificar'],
      off: ['Annulés', 'Cancelled', 'Storniert', 'Anulados'],
      found: ['Signalements', 'Reports', 'Meldungen', 'Informes'],
      cards: ['Fiches', 'Cards', 'Karten', 'Fichas']
    },
    moreOne: ['Voir le suivant', 'Show the next one', 'Den nächsten zeigen', 'Ver el siguiente'],
    moreMany: ['Voir les {n} suivants', 'Show the next {n}', 'Die nächsten {n} zeigen', 'Ver los {n} siguientes'],
    stNone: ['Sans fiche', 'No card', 'Ohne Karte', 'Sin ficha'],
    stCard: ['Fiche {f}', 'Card {f}', 'Karte {f}', 'Ficha {f}'],
    stDone: ['Fait · {f}', 'Done · {f}', 'Erledigt · {f}', 'Hecho · {f}'],
    stRefused: ['Refusé', 'Refused', 'Abgelehnt', 'Rechazado'],
    // SOG-0871 : un signalement ANNULÉ par son auteur (un état dérivé et réversible : la fiche faite ou refusée garde le sien)
    stCancelled: ['Annulé', 'Cancelled', 'Storniert', 'Anulado'],
    cancelBtn: ['Annuler ce signalement', 'Cancel this report', 'Diese Meldung stornieren', 'Anular este informe'],
    restoreBtn: ['Rétablir ce signalement', 'Restore this report', 'Diese Meldung wiederherstellen', 'Restablecer este informe'],
    cancelDone: ['Signalement annulé.', 'Report cancelled.', 'Meldung storniert.', 'Informe anulado.'],
    restoreDone: ['Signalement rétabli.', 'Report restored.', 'Meldung wiederhergestellt.', 'Informe restablecido.'],
    restoreAct: ['Rétablir', 'Restore', 'Wiederherstellen', 'Restablecer'],
    cmRead: ['Lu à la prochaine collecte.', 'Read at the next collection.', 'Wird bei der nächsten Erfassung gelesen.',
      'Se leerá en la próxima recogida.'
    ],
    evtFull: ['Ce signalement a atteint 64 gestes et commentaires : rien ne peut s’y ajouter. Rien n’a été écrit.',
      'This report has reached 64 actions and comments: nothing can be added. Nothing was written.',
      'Diese Meldung hat 64 Aktionen und Kommentare erreicht: Es kann nichts hinzugefügt werden. Nichts wurde geschrieben.',
      'Este informe ha alcanzado 64 acciones y comentarios: no se puede añadir nada. No se escribió nada.'
    ],
    evtBig: [
      'Ce signalement a atteint la taille maximale de ses gestes et commentaires : rien ne peut s’y ajouter. Rien n’a été écrit.',
      'This report has reached the maximum size of its actions and comments: nothing can be added. Nothing was written.',
      'Diese Meldung hat die maximale Größe ihrer Aktionen und Kommentare erreicht: Es kann nichts hinzugefügt werden. Nichts wurde geschrieben.',
      'Este informe ha alcanzado el tamaño máximo de sus acciones y comentarios: no se puede añadir nada. No se escribió nada.'
    ],
    evtLost: ['Votre dernier geste n’a pas été gardé : un autre appareil a écrit en même temps. Recommencez.',
      'Your last action was not kept: another device wrote at the same time. Try again.',
      'Ihre letzte Aktion wurde nicht übernommen: Ein anderes Gerät hat gleichzeitig geschrieben. Bitte erneut versuchen.',
      'Su última acción no se guardó: otro dispositivo escribió al mismo tiempo. Inténtelo de nuevo.'
    ],
    evtFail: ['Pas enregistré : l’appareil n’a pas pu écrire. Rien n’a changé.',
      'Not saved: the device could not write. Nothing changed.',
      'Nicht gespeichert: Das Gerät konnte nicht schreiben. Nichts wurde geändert.',
      'No guardado: el dispositivo no pudo escribir. No ha cambiado nada.'
    ],
    evtBad: ['Les gestes de ce signalement sont illisibles : rien n’a été écrit.',
      'The actions of this report are unreadable: nothing was written.',
      'Die Aktionen dieser Meldung sind nicht lesbar: Nichts wurde geschrieben.',
      'Las acciones de este informe son ilegibles: no se escribió nada.'
    ],
    cancelNote: ['La fiche {f} sera close ou gardée à la prochaine collecte.',
      'Card {f} will be closed or kept at the next collection.',
      'Die Karte {f} wird bei der nächsten Erfassung geschlossen oder behalten.',
      'La ficha {f} se cerrará o se mantendrá en la próxima recogida.'
    ],
    cst: {
      done: ['Fait', 'Done', 'Erledigt', 'Hecho'],
      doing: ['En cours', 'In progress', 'In Arbeit', 'En curso'],
      planned: ['Prévu', 'Planned', 'Geplant', 'Previsto'],
      later: ['Plus tard', 'Later', 'Später', 'Más tarde']
    },
    grav: {
      blocking: ['Bloquant', 'Blocking', 'Blockierend', 'Bloqueante'],
      annoying: ['Gênant', 'Annoying', 'Störend', 'Molesto'],
      minor: ['Mineur', 'Minor', 'Geringfügig', 'Menor']
    },
    freq: {
      always: ['Toujours', 'Always', 'Immer', 'Siempre'],
      often: ['Souvent', 'Often', 'Oft', 'A menudo'],
      rare: ['Rare', 'Rarely', 'Selten', 'Rara vez']
    },
    freqLow: {
      always: ['toujours', 'always', 'immer', 'siempre'],
      often: ['souvent', 'often', 'oft', 'a menudo'],
      rare: ['rare', 'rarely', 'selten', 'rara vez']
    },
    noneFound: ['Aucun signalement ne contient « {q} » ({n} cherchés).', 'No report contains “{q}” ({n} searched).',
      'Keine Meldung enthält „{q}“ ({n} durchsucht).', 'Ningún informe contiene «{q}» ({n} buscados).'
    ],
    noneFoundOne: ['Aucun signalement ne contient « {q} » ({n} cherché).', 'No report contains “{q}” ({n} searched).',
      'Keine Meldung enthält „{q}“ ({n} durchsucht).', 'Ningún informe contiene «{q}» ({n} buscado).'
    ],
    linkedOne: ['{n} signalement', '{n} report', '{n} Meldung', '{n} informe'],
    linkedMany: ['{n} signalements', '{n} reports', '{n} Meldungen', '{n} informes'],
    back: ['← Mes signalements', '← My reports', '← Meine Meldungen', '← Mis informes'],
    ctxScreen: ['écran {s}', '{s} screen', 'Bildschirm {s}', 'pantalla {s}'],
    ctxDesign: ['design {d}', '{d} design', 'Design {d}', 'diseño {d}'],
    ctxVersion: ['version {v}', 'version {v}', 'Version {v}', 'versión {v}'],
    images: ['Captures : {names}', 'Screenshots: {names}', 'Screenshots: {names}', 'Capturas: {names}'],
    linked: ['Fiche liée', 'Linked card', 'Verknüpfte Karte', 'Ficha vinculada'],
    openRm: ['Ouvrir dans la feuille de route', 'Open in the Roadmap', 'Im Fahrplan öffnen', 'Abrir en la hoja de ruta'],
    answer: ['Réponse :', 'Answer:', 'Antwort:', 'Respuesta:'],
    prio: ['Priorité', 'Priority', 'Priorität', 'Prioridad'],
    gravL: ['Gravité — ce que le défaut empêche', 'Severity — what the fault prevents', 'Schwere — was der Fehler verhindert',
      'Gravedad — lo que el fallo impide'
    ],
    gravA: ['Gravité', 'Severity', 'Schwere', 'Gravedad'],
    freqL: ['Fréquence — à quelle fréquence ça arrive', 'Frequency — how often it happens', 'Häufigkeit — wie oft es vorkommt',
      'Frecuencia — con qué frecuencia ocurre'
    ],
    freqA: ['Fréquence', 'Frequency', 'Häufigkeit', 'Frecuencia'],
    prioFail: ['La priorité n’a pas été enregistrée : le lanceur ne l’a pas écrite. Elle revient à ce qu’elle était.',
      'The priority was not saved: the launcher did not write it. It is back to what it was.',
      'Die Priorität wurde nicht gespeichert: Der Launcher hat sie nicht geschrieben. Sie ist wieder wie vorher.',
      'La prioridad no se ha guardado: el lanzador no la escribió. Vuelve a ser la de antes.'
    ],
    comments: ['Commentaires', 'Comments', 'Kommentare', 'Comentarios'],
    cmNone: ['Aucun commentaire.', 'No comment.', 'Kein Kommentar.', 'Ningún comentario.'],
    you: ['Vous', 'You', 'Sie', 'Usted'],
    cmAdd: ['Ajouter un commentaire', 'Add a comment', 'Einen Kommentar hinzufügen', 'Añadir un comentario'],
    cmHint: ['Votre commentaire ({max} signes au plus)', 'Your comment ({max} signs at most)',
      'Ihr Kommentar (höchstens {max} Zeichen)',
      'Su comentario ({max} signos como máximo)'
    ],
    add: ['Ajouter', 'Add', 'Hinzufügen', 'Añadir'],
    cmWait: ['Ajout du commentaire', 'Adding the comment', 'Kommentar wird hinzugefügt', 'Añadiendo el comentario'],
    cmFail: ['Le commentaire n’a pas été ajouté : le lanceur ne l’a pas écrit. Votre texte reste dans le champ.',
      'The comment was not added: the launcher did not write it. Your text stays in the field.',
      'Der Kommentar wurde nicht hinzugefügt: Der Launcher hat ihn nicht geschrieben. Ihr Text bleibt im Feld.',
      'El comentario no se ha añadido: el lanzador no lo escribió. Su texto se queda en el campo.'
    ],
    reading: ['Lecture du signalement…', 'Reading the report…', 'Meldung wird gelesen…', 'Leyendo el informe…'],
    unknown: ['Ce signalement est introuvable, ni sur ce poste ni sur cet appareil.',
      'This report cannot be found, neither on this workstation nor on this device.',
      'Diese Meldung ist nicht auffindbar, weder auf diesem Rechner noch auf diesem Gerät.',
      'Este informe no se encuentra, ni en este puesto ni en este dispositivo.'
    ],
    scr: {
      aircraft: ['Aéronefs', 'Aircraft', 'Flugzeuge', 'Aeronaves'],
      atmosphere: ['Météo', 'Weather', 'Wetter', 'Meteo'],
      data: ['Données', 'Data', 'Daten', 'Datos'],
      flightlog: ['Mes vols', 'My flights', 'Meine Flüge', 'Mis vuelos'],
      fuel: ['Carburant', 'Fuel', 'Kraftstoff', 'Combustible'],
      hello: ['Accueil', 'Home', 'Start', 'Inicio'],
      maps: ['Carte', 'Map', 'Karte', 'Mapa'],
      missions: ['Missions', 'Missions', 'Missionen', 'Misiones'],
      report: ['Compte rendu', 'Report', 'Bericht', 'Informe'],
      stats: ['Statistiques', 'Statistics', 'Statistik', 'Estadísticas'],
      website: ['Site', 'Website', 'Website', 'Sitio'],
      help: ['Aide', 'Help', 'Hilfe', 'Ayuda'],
      roadmap: ['Roadmap', 'Roadmap', 'Fahrplan', 'Hoja de ruta'],
      recette: ['Recette', 'Acceptance', 'Abnahme', 'Recepción'],
      settings: ['Réglages', 'Settings', 'Einstellungen', 'Ajustes'],
      device: ['Appareil', 'Device', 'Gerät', 'Dispositivo'],
      conflicts: ['Conflits', 'Conflicts', 'Konflikte', 'Conflictos'],
      sources: ['Sources', 'Sources', 'Quellen', 'Fuentes'],
      signaler: ['Signaler', 'Feedback', 'Melden', 'Informar']
    }
  };
  /** La version de la suite (git describe : « jalon-n-gSHA ») pour le signalement : les signes permis seulement, le SHA court gardé en queue, 40 signes au plus ; '' si elle n'est pas connue. */
  const versionOf = raw => {
    if (typeof raw !== 'string' || !raw.trim()) return '';
    const v = raw.trim().replace(/[^0-9A-Za-z._+-]+/g, '-'),
      m = /^(.*?)((?:-\d+)?-g[0-9a-f]{7,12})?$/.exec(v),
      tail = m[2] || '';
    const out = m[1].slice(0, 40 - tail.length) + tail;
    return VERSION.test(out) ? out : '';
  };
  // les caractères de FORMAT invisibles (marques et contrôles de sens d'écriture, largeur nulle, marque d'ordre) : même classe que `visible` de frame/lib/untrusted.js (ce fichier est un script classique, il ne l'importe pas) ; le liant et l'anti-liant restent
  const HIDDEN = /[؜​‎‏‪-‮⁠-⁤⁦-⁯￹-￻﻿]/g;
  const text = (s, n) => typeof s === 'string' ? s.replace(HIDDEN, '').replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, n) : '';
  const multi = (s, n) => typeof s === 'string' ? s.replace(HIDDEN, '').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, ' ').replace(
      /\r\n?/g, '\n').trim()
    .slice(0, n) : '';
  const now = () => new Date().toISOString().replace(/\.\d+Z$/, 'Z');
  /** Le document d'un signalement de pilote (pilot/<trigramme>/signalements/<id>.json) : UNE seule forme, celle de l'envoi et du renvoi (SOG-0717). */
  const reportDoc = (r, id, at, shots = 0) => ({
    schema: 'sog-signalement/1',
    id,
    kind: r.kind,
    title: r.title,
    text: r.text,
    screen: r.screen,
    ...(r.ctx ? {
      ctx: r.ctx
    } : {}),
    ...(shots ? {
      shots: Math.min(shots, MAX_SHOTS)
    } : {}),
    at
  });
  // ---------------------------------------------------------------- SOG-0871 : l'ÉVÉNEMENT d'un signalement (pilot/<tri>/signalements/<SIG-id>.evt.json, sog-signalement-evt/1)
  // Un fichier à part, nommé par l'identifiant du signalement (jamais DANS le signalement), qu'UN SEUL rédacteur écrit : l'appareil de l'auteur. Il dit « annuler », « rétablir » et les commentaires
  // de l'auteur ; la collecte du poste le lit et l'applique, ce fichier-ci ne change aucun autre document. Tout ce qu'il contient est NON FIABLE (Sécurisation, 9 déc. : dix bornes) : le fichier
  // ENTIER est refusé au premier écart (schéma, clés exactes, identifiant, plus de 64 événements, sorte inconnue, date, `cid`, texte) ; « le dernier annuler/rétablir » suit l'ORDRE du tableau, jamais `at`.
  const EVT_SCHEMA = 'sog-signalement-evt/1',
    EVT_KINDS = ['cancel', 'restore', 'comment'],
    EVT_MAX = 64,
    EVT_FILE_MAX = 256 * 1024, // en OCTETS (ce que la collecte mesure sur le disque), pas en unités UTF-16
    EVT_TRI =
    'RBR', // le seul dossier que la collecte lit (Sécurisation) : un autre trigramme n'écrit ni n'affiche rien ici (miroir de frame/lib/signal_image.js)
    CID = /^[A-Za-z0-9_-]{1,24}$/,
    EVT_AT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/,
    CTRL = /[\u0000-\u0008\u000b-\u001f\u007f]/;
  const byteLen = s => new TextEncoder().encode(s).length,
    /** Les octets du fichier tel que la couche de données l'écrit : JSON à un blanc d'indentation et un retour à la ligne (frame_data.js, textOf). */
    evtBytes = d => byteLen(`${JSON.stringify(d, null, 1)}\n`);
  const exactKeys = (o, keys) => !!o && typeof o === 'object' && !Array.isArray(o) && Object.keys(o).length === keys.length && keys.every(
    k => Object.prototype.hasOwnProperty.call(o, k));
  /** Une date ISO UTC stricte, et RÉELLE (le 30 février n'est pas une date) : `at` ne sert qu'à l'affichage. */
  const realAt = s => typeof s === 'string' && EVT_AT.test(s) && !Number.isNaN(Date.parse(s)) && new Date(s).toISOString().slice(0, 19) +
    'Z' === s;
  /** Le document d'événements lu aux règles : { ok: true, events, cancelled, comments } ou { ok: false } (le fichier entier est ignoré). Un `cid` en double : le premier gagne. */
  const evtParse = (raw, sig) => {
    const NO = {
      ok: false
    };
    let d = raw;
    try {
      if (typeof raw === 'string') {
        if (byteLen(raw) > EVT_FILE_MAX) return NO;
        d = JSON.parse(raw);
      } else if (!raw || typeof raw !== 'object' || evtBytes(raw) > EVT_FILE_MAX) return NO;
    } catch {
      return NO; // un JSON trop profond (RangeError) ou mal formé (SyntaxError) : rien n'est lu
    }
    if (!exactKeys(d, ['schema', 'id', 'events']) || d.schema !== EVT_SCHEMA || d.id !== sig || !SG_ID.test(sig) || !Array.isArray(d
        .events) || d.events.length > EVT_MAX) return NO;
    const seen = new Set(),
      events = [];
    for (const e of d.events) {
      if (!e || typeof e !== 'object' || Array.isArray(e) || !EVT_KINDS.includes(e.k) || !realAt(e.at)) return NO;
      if (e.k === 'comment') {
        if (!exactKeys(e, ['k', 'at', 'cid', 'text']) || typeof e.cid !== 'string' || !CID.test(e.cid) || typeof e.text !== 'string' ||
          !e.text.trim() || [...e.text].length > MAX_CM || CTRL.test(e.text)) return NO;
        if (seen.has(e.cid)) continue;
        seen.add(e.cid);
        events.push({
          k: e.k,
          at: e.at,
          cid: e.cid,
          text: e.text
        });
      } else if (!exactKeys(e, ['k', 'at'])) return NO;
      else events.push({
        k: e.k,
        at: e.at
      });
    }
    let cancelled = false;
    for (const e of events)
      if (e.k === 'cancel') cancelled = true;
      else if (e.k === 'restore') cancelled = false;
    return {
      ok: true,
      events,
      cancelled,
      comments: events.filter(e => e.k === 'comment').map(e => ({
        id: `p-${e.cid}`,
        at: e.at,
        text: multi(e.text, MAX_CM),
        file: true
      }))
    };
  };
  const evtPath = (tri, sig) => `pilot/${tri}/signalements/${sig}.evt.json`;
  /** Lit l'événement : { ok: true, absent?, … } ; { ok: false } si le fichier est illisible (jamais remplacé) ; { ok: false, failed: true } si la lecture n'a pas répondu (on ne sait pas : rien n'est écrit). */
  const evtRead = async (c, tri, sig) => {
    if (!c.data?.read || !TRI.test(tri)) return {
      ok: false,
      failed: true
    };
    const LATE = {};
    let r;
    try {
      r = await Promise.race([Promise.resolve(c.data.read(evtPath(tri, sig), {
        wait: true
      })), new Promise(res => setTimeout(() => res(LATE), 4000))]);
    } catch {
      return {
        ok: false,
        failed: true
      };
    }
    if (r === LATE) return {
      ok: false,
      failed: true
    };
    const raw = r?.value ?? r?.text ?? null;
    return raw == null ? {
      ok: true,
      absent: true,
      events: [],
      cancelled: false,
      comments: []
    } : evtParse(raw, sig);
  };
  /** SOG-0717 : le MOTIF d'une écriture refusée (le stockage plein, un dépôt qui ne répond pas) est gardé dans le diagnostic de l'appareil (Réglages › À propos › Diagnostic) ; jamais montré tel quel. */
  const keepRefusal = (e, id) => {
    try {
      window.SogFrame?.writeFailure?.(e, {
        head: 'Signalement non envoyé',
        file: `signalements/${id}.json`
      });
    } catch {
      /* le diagnostic n'est jamais une raison de plus de ne pas envoyer */
    }
  };
  let FLUSH =
    null; // SOG-0409 : écrit tout de suite le brouillon en attente du montage en cours (un nouveau montage, avant de lire le brouillon)
  // SOG-0409 : le brouillon d'un texte long s'écrit UNE seconde après la dernière frappe (frame/lib/typing.js : la valeur commune, 24 déc. 2026), jamais à chaque signe
  const DRAFT_MS = window.FrameTyping.DRAFT_REST_MS;
  let MOUNTED =
    null; // le montage en cours : un nouveau montage retire les écouteurs du précédent, quel que soit l'élément où il les avait posés
  let SENDING =
    false; // un seul envoi à la fois, quel que soit le nombre de fois que l'écran est monté (un écran qui se redessine ne double rien : SOG-0366)
  const rid = () => {
    const a = new Uint8Array(5);
    crypto.getRandomValues(a);
    return `SIG-${[...a].map(b => b.toString(16).padStart(2, '0')).join('')}`;
  };
  /** Un signalement aux règles du verbe (ou d'un fichier de pilote) : { kind, title, text, screen, ctx? } sinon null ; les champs inconnus (`capture`, `images`…) sont écartés. */
  const reportOf = v => {
    if (!v || typeof v !== 'object' || Array.isArray(v) || !KINDS.includes(v.kind)) return null;
    const title = text(v.title, MAX_TITLE),
      body = multi(v.text, MAX_TEXT);
    if (!title || !body) return null;
    const out = {
      kind: v.kind,
      title,
      text: body,
      screen: SCREENS.includes(v.screen) ? v.screen : 'other'
    };
    const c = v.ctx;
    if (c && typeof c === 'object' && !Array.isArray(c)) {
      const k = {};
      if (typeof c.version === 'string' && VERSION.test(c.version)) k.version = c.version;
      if (LANGS.includes(c.lang)) k.lang = c.lang;
      if (DESIGNS.includes(c.design)) k.design = c.design;
      if (['phone', 'tablet', 'desktop'].includes(c.size)) k.size = c.size;
      if (['day', 'night'].includes(c.tone)) k.tone = c.tone;
      if (Object.keys(k).length) out.ctx = k;
    }
    return out;
  };
  const readStore = async c => {
    let s = null;
    try {
      s = await c.own?.get(STORE);
    } catch {
      s = null;
    }
    const mine = (Array.isArray(s?.mine) ? s.mine : []).filter(m => m && typeof m === 'object' && SG_ID.test(m.id) && KINDS.includes(m
        .kind) && AT.test(m.at) && ['poste', 'pilote'].includes(m.via)).slice(0, MINE_MAX)
      .map(m => ({
        id: m.id,
        kind: m.kind,
        title: text(m.title, MAX_TITLE),
        at: m.at,
        via: m.via,
        // le texte et l'écran, gardés depuis SOG-0410 : la liste de l'appareil se cherche et sa fiche se lit sans réseau
        ...(typeof m.text === 'string' && m.text ? {
          text: multi(m.text, MAX_TEXT)
        } : {}),
        ...(SCREENS.includes(m.screen) ? {
          screen: m.screen
        } : {}),
        ...(typeof m.state === 'string' && ['written', 'read', 'fiche'].includes(m.state) ? {
          state: m.state
        } : {}),
        ...(typeof m.fiche === 'string' && FICHE.test(m.fiche) ? {
          fiche: m.fiche
        } : {}),
        ...(m.cancelled === true ? {
          cancelled: true
        } : {})
      }));
    const unsent = (Array.isArray(s?.unsent) ? s.unsent : []).map(u => ({
      ...reportOf(u),
      id: SG_ID.test(u?.id) ? u.id : '',
      at: AT.test(u?.at) ? u.at : now(),
      via: u?.via === 'pilote' ? 'pilote' : 'poste'
    })).filter(u => u.kind && u.id).slice(0, UNSENT_MAX);
    const d = s?.draft && typeof s.draft === 'object' ? s.draft : {};
    return {
      poste: s?.poste === true,
      mine,
      unsent,
      // SOG-0871 : les signalements du POSTE annulés par un geste de cet appareil (ceux du pilote portent `cancelled` sur leur entrée) : la liste du poste les montre « Annulés » avant la collecte
      canc: (Array.isArray(s?.canc) ? s.canc : []).filter(id => SG_ID.test(id)).slice(0, CANC_MAX),
      draft: {
        kind: KINDS.includes(d.kind) ? d.kind : 'bug',
        title: text(d.title, MAX_TITLE),
        text: multi(d.text, MAX_TEXT),
        id: SG_ID.test(d.id) ? d.id : '' // l'identifiant du signalement, fixé UNE fois à la saisie (SOG-0366)
      }
    };
  };
  /** SOG-0717 : la ligne du bloc d'état « 1 signalement non envoyé depuis le {date} » (« Ouvrir » mène à Signaler, où le motif du refus est gardé) : la date est celle du plus ancien ; rien n'est dit quand rien n'attend, et rien
   *  pendant le premier essai d'un envoi (un signalement n'est « non envoyé » qu'après un envoi échoué). Le cadre la montre (ctx.unsentRow). */
  const unsentLine = (c, unsent) => {
    const old = unsent.map(u => Date.parse(u.at)).filter(Number.isFinite).sort((a, b) => a - b)[0];
    c.unsentRow?.(unsent.length ? {
      k: 'unsent',
      text: c.t(T.unsentLine, {
        n: unsent.length,
        date: old ? new Date(old).toLocaleDateString('fr-FR') : '?'
      }),
      sub: c.t(T.unsentOpen),
      go: '#signaler'
    } : null);
  };
  const saveStore = async (c, st) => {
    unsentLine(c, st.unsent);
    try {
      await c.own?.put(STORE, {
        poste: st.poste,
        mine: st.mine.slice(0, MINE_MAX),
        unsent: st.unsent.slice(0, UNSENT_MAX),
        ...(st.canc?.length ? {
          canc: st.canc.slice(0, CANC_MAX)
        } : {}),
        draft: st.draft
      });
    } catch {
      /* l'appareil ne garde pas : le signalement est quand même parti ou dit « non envoyé » */
    }
  };
  const readFile = f => new Promise((res, rej) => {
    const r = new FileReader();
    r.onload = () => res(String(r.result).replace(/^data:[^,]*,/, ''));
    r.onerror = () => rej(r.error);
    r.readAsDataURL(f);
  });

  // ---------------------------------------------------------------- « Mes signalements » : recherche, états, lignes (SOG-0410)
  // le pli du texte, les mots, la règle « chaque mot commence un mot du texte » et le champ viennent de frame/lib/search_words.js (SOG-0829 : la page recette cherche de la même façon) ;
  // importée au montage de l'écran ; le surlignage (marks) reste ici
  let SW = null;
  /** Le texte échappé, les mots trouvés entourés de <mark> : la marque est posée par indices sur le texte échappé morceau par morceau, jamais tirée du texte. */
  const marks = (s, words) => {
    s = String(s || '');
    if (!words.length) return esc(s);
    let html = '',
      at = 0;
    for (const [a, b] of SW.spans(s, words).merged) {
      html += `${esc(s.slice(at, a))}<mark>${esc(s.slice(a, b))}</mark>`;
      at = b;
    }
    return html + esc(s.slice(at));
  };
  /** Un extrait de 240 signes autour du premier mot trouvé (ou le début) : la même forme que l'`excerpt` du verbe, pour les signalements de l'appareil. */
  const excerptOf = (s, words) => {
    s = String(s || '').replace(/\s+/g, ' ').trim();
    const first = words.length ? SW.spans(s, words).merged[0]?.[0] ?? 0 : 0,
      from = Math.max(0, first - 80);
    return `${from ? '…' : ''}${s.slice(from, from + 240)}${from + 240 < s.length ? '…' : ''}`;
  };
  /** Le groupe d'un signalement par sa priorité (la table du contrat, décision de l'ergonome du 18 nov.) : rien de choisi → À classer ; une seule moitié choisie se lit avec l'autre absente. */
  const groupOf = it => {
    const g = it.gravity,
      f = it.frequency;
    if (!g && !f) return 'unrated';
    if (g === 'blocking' || (g === 'annoying' && f === 'always')) return 'now';
    if ((g === 'annoying' && f === 'often') || (g === 'minor' && f === 'always')) return 'next';
    return 'later';
  };
  /** Le groupe d'une LIGNE de la liste : « Annulés » pour un signalement annulé (ce que sa pastille dit : une fiche faite ou refusée la garde), sinon celui de sa priorité. */
  const listGroup = it => it.pill?.off ? 'off' : groupOf(it);
  /** Une ligne [fr, en, de, es] d'un texte de roadmap.json ({ fr, en, de, es }) : une langue absente reprend l'anglais, puis le français (la règle de roadmap.js). */
  const rowOf = o => {
    const en = text(o?.en, 200) || text(o?.fr, 200);
    return [text(o?.fr, 200) || en, en, text(o?.de, 200) || en, text(o?.es, 200) || en];
  };
  let RM = null;
  /** roadmap.json, lu une fois par page : les fiches (identifiant, titre, état) et la table `reports` (signalement → fiche, réponse, refus) que le générateur y copie. Une entrée mal formée est ignorée. */
  const noPlan = () => !!document.querySelector(
    'meta[name="sog-absent"][content~="roadmap"]'); // livraison sans la feuille de route : ni lecture, ni lien
  const rmOf = c => RM ||= (noPlan() ? Promise.resolve(null) : fetch(new URL('frame/help/roadmap.json', c.root), {
    cache: 'no-cache'
  }).then(r => r.ok ? r.json() : null).catch(() => null)).then(d => {
    const cards = new Map(),
      reports = {};
    if (!d || typeof d !== 'object') {
      RM = null; // pas de fichier (hors ligne à la première visite) : relu au montage suivant
      return {
        cards,
        reports
      };
    }
    for (const l of Array.isArray(d.lanes) ? d.lanes : [])
      for (const it of Array.isArray(l?.items) ? l.items : [])
        if (it && FICHE.test(it.id) && !cards.has(it.id)) cards.set(it.id, {
          id: it.id,
          title: rowOf(it),
          state: ['done', 'doing', 'planned', 'later', 'refused'].includes(it.state) ? it.state : 'planned'
        });
    const src = d.reports && typeof d.reports === 'object' && !Array.isArray(d.reports) ? d.reports : {};
    let n = 0;
    for (const [k, v] of Object.entries(src)) {
      if (n >= MAX_REPORTS) break;
      if (!SG_ID.test(k) || !v || typeof v !== 'object' || !FICHE.test(v.fiche)) continue;
      reports[k] = {
        fiche: v.fiche,
        answer: text(v.answer, MAX_ANSWER),
        refused: v.refused === true
      };
      n++;
    }
    return {
      cards,
      reports
    };
  });
  /** Une ligne du verbe signalement/lister, relue aux règles de la page (entrée non fiable) ; null si elle n'en est pas une. */
  const itemOf = v => {
    if (!v || typeof v !== 'object' || !SG_ID.test(v.id)) return null;
    return {
      id: v.id,
      kind: KINDS.includes(v.kind) ? v.kind : '',
      title: text(v.title, MAX_TITLE) || v.id,
      excerpt: text(v.excerpt, 260),
      screen: SCREENS.includes(v.screen) ? v.screen : '',
      at: AT.test(v.at) ? v.at : '',
      fiche: FICHE.test(v.fiche) ? v.fiche : '',
      answer: text(v.answer, MAX_ANSWER),
      refused: v.refused === true,
      cancelled: v.cancelled === true, // SOG-0871 : annulé par son auteur (le verbe le donne seulement quand c'est vrai)
      gravity: GRAV.includes(v.gravity) ? v.gravity : '',
      frequency: FREQ.includes(v.frequency) ? v.frequency : '',
      comments: Number.isInteger(v.comments) && v.comments > 0 ? Math.min(v.comments, 200) : 0
    };
  };
  const ctxOf = c => {
    const k = {};
    if (!c || typeof c !== 'object' || Array.isArray(c)) return k;
    if (typeof c.version === 'string' && VERSION.test(c.version)) k.version = c.version;
    if (LANGS.includes(c.lang)) k.lang = c.lang;
    if (DESIGNS.includes(c.design)) k.design = c.design;
    if (['phone', 'tablet', 'desktop'].includes(c.size)) k.size = c.size;
    return k;
  };
  const commentOf = v => v && typeof v === 'object' && COM_ID.test(v.id) && AT.test(v.at) && multi(v.text, MAX_CM) ? {
    id: v.id,
    at: v.at,
    text: multi(v.text, MAX_CM)
  } : null;
  /** La fiche d'un signalement (verbe signalement/detail), relue aux règles de la page ; null si elle n'en est pas une. */
  const detailOf = v => {
    const it = itemOf(v);
    if (!it) return null;
    return {
      ...it,
      text: multi(v.text, MAX_TEXT),
      ctx: ctxOf(v.ctx),
      folder: typeof v.folder === 'string' && TRI.test(v.folder) ? v.folder : '',
      images: (Array.isArray(v.images) ? v.images : []).filter(n => typeof n === 'string' && IMG.test(n)).slice(0, MAX_SHOTS),
      comments: (Array.isArray(v.comments) ? v.comments : []).slice(0, 200).map(commentOf).filter(Boolean)
    };
  };
  /** Les outils communs à la liste et à la fiche : le lanceur, ses verbes, les mots d'un état, d'une date, d'un écran, d'une priorité. */
  const tools = c => {
    const {
      t
    } = c;
    let held =
      null; // SOG-0691 : UN objet lanceur par montage (c.launcher() en fait un neuf à chaque appel : sa demande en attente ne serait jamais « la » demande de l'écran)
    const launcher = () => {
      try {
        return held ||= c.launcher?.() || null;
      } catch {
        return null;
      }
    };
    const call = async (verb, args) => {
      const L = launcher();
      if (!L) return {
        offline: true
      };
      const r = await L.job('regen/job', {
        set: 'signalement',
        verb,
        args,
        why: 'report-issue' // SOG-0916 b (c) : pourquoi ce travail part (la liste des travaux du lanceur le dit)
      }).catch(() => null);
      if (!r) return {
        offline: true
      };
      if (r.ok && r.result && typeof r.result === 'object') return r.result;
      if (r.status === 400 && /unknown operation/.test(String(r.message || ''))) return {
        old: true
      };
      if (r.status === 409) return {
        busy: r // SOG-0691 : le poste fait une autre opération : « occupé », jamais un « pas écrit » muet
      };
      return {
        offline: true // le travail n'a pas tourné (lanceur arrêté, occupé, en erreur) : rien n'a été écrit de ce côté
      };
    };
    const kindLabel = k => KINDS.includes(k) ? t(T.kind[k]) : '';
    const stateLine = m => {
      if (m.via === 'poste') return m.state === 'fiche' ? t(T.state.fiche, {
        f: m.fiche || ''
      }) : m.state === 'read' ? t(T.state.read) : t(T.state.written);
      return m.pending ? t(T.state.inMin, {
        n: m.pending
      }) : t(T.state.sent);
    };
    /** « non envoyé » (SOG-0699) : jaune quand il faut un geste — écrit par le lanceur du poste (via 'poste'), il ne repart qu'à l'ouverture de cet écran ; par le
     *  dépôt des données ('pilote'), il repart de lui-même (flushUnsent) : neutre. */
    const unsentPill = via => ({
      k: via === 'pilote' ? '' : 'warn',
      w: t(T.state.unsent),
      unsent: via !== 'pilote'
    });
    /** L'état d'un signalement en mots, avec une teinte quand il dit quelque chose (SOG-0699) : sans fiche (neutre), fiche prévue, en cours ou plus tard (bleu),
     *  faite (vert), refusée (rouge). */
    const pillOf = (rep, rm) => {
      const cd = rep.fiche ? rm?.cards.get(rep.fiche) : null;
      if (rep.refused || cd?.state === 'refused') return {
        k: 'err',
        w: t(T.stRefused)
      };
      // SOG-0871 : « Annulé » est dérivé et réversible : une fiche FAITE (ou refusée, plus haut) garde son état ; neutre et éteint (`off`), jamais une teinte
      if (rep.cancelled && cd?.state !== 'done') return {
        k: '',
        w: t(T.stCancelled),
        off: true
      };
      if (!rep.fiche) return {
        k: '',
        w: t(T.stNone)
      };
      return cd?.state === 'done' ? {
        k: 'ok',
        w: t(T.stDone, {
          f: rep.fiche
        })
      } : {
        k: 'accent',
        w: t(T.stCard, {
          f: rep.fiche
        })
      };
    };
    /** Une date du signalement (l'heure locale) : « 14/11 », ou « 14/11 à 11 h 38 » ; '' si elle n'est pas aux règles. */
    const when = (at, full) => {
      const d = AT.test(at || '') ? new Date(at) : null;
      if (!d || Number.isNaN(d.getTime())) return '';
      return full ? FrameDayText.moment(d, t, {
        short: true
      }) : FrameDayText.date(d, t, {
        short: true
      });
    };
    const screenName = s => T.scr[s] ? t(T.scr[s]) : '';
    const prioText = it => [it.gravity && t(T.grav[it.gravity]), it.frequency && t(it.gravity ? T.freqLow[it.frequency] : T.freq[it
      .frequency])].filter(Boolean).join(' · ');
    const badge = p => `<span class="f-badge f-sg-state${p.unsent ? ' f-warn' : ''}"${p.k ? ` data-kind="${p.k}"` : ''}${p.off ? ' data-off' : ''} data-st>${esc(p.w)}</span>`;
    return {
      launcher,
      call,
      kindLabel,
      stateLine,
      pillOf,
      unsentPill,
      when,
      screenName,
      prioText,
      badge
    };
  };

  /** Un document du dépôt des données, lu au plus tard après 4 s et borné AVANT d'être analysé ; null quand rien n'est venu (absent de l'appareil, lecture sans réponse ou échouée :
   *  la lecture du cadre ne les distingue pas), false quand quelque chose est venu mais ne sert pas (trop gros, pas du JSON). */
  const readDoc = async (c, path, max) => {
    let r = null;
    try {
      r = await Promise.race([Promise.resolve(c.data.read(path, {
        wait: true
      })), new Promise(res => setTimeout(() => res(null), 4000))]);
    } catch {
      return null;
    }
    const raw = r?.value ?? r?.text ?? null;
    if (raw === null) return null;
    try {
      if (typeof raw === 'string' && raw.length <= max) return JSON.parse(raw);
      if (raw && typeof raw === 'object' && JSON.stringify(raw).length <= max) return raw;
    } catch {
      /* pas du JSON */
    }
    return false;
  };
  /** Les photos jointes à un signalement (pilot/<dossier>/signalements/<id>/<n>.json, SOG-0335, SOG-0950) : les MÊMES contrôles qu'à l'écriture (signature des octets, base64 vérifié avant
   *  décodage, dimensions, pas d'EXIF) ; une photo qui échoue est comptée et n'est ni affichée ni reprise ; l'image est un blob du type RECONNU, montré par <img>, jamais du HTML ;
   *  `blobUrl` fait l'adresse du blob (l'appelant la rend quand l'écran est quitté). */
  const readPhotos = async (c, folder, id, want, blobUrl) => {
    const SI = await import(new URL('frame/lib/signal_image.js', c.root).href),
      images = [];
    let refused = 0,
      missing = 0;
    for (let n = 1; n <= want; n++) {
      const doc = await readDoc(c, `pilot/${folder}/signalements/${id}/${n}.json`, SI.LIMITS.doc);
      if (doc === null) { // rien n'est venu : la photo n'est pas sur l'appareil (et n'est pas « refusée »)
        missing++;
        continue;
      }
      const k = SI.checkDoc(doc, {
        id,
        n
      });
      if (k.ok) images.push({
        n,
        b64: doc.b64,
        w: k.w,
        h: k.h,
        url: blobUrl(new Blob([k.bytes], {
          type: `image/${k.type}`
        }))
      });
      else refused++;
    }
    return {
      images,
      refused,
      missing
    };
  };
  /** Le bloc des vignettes d'un signalement (la liste des pilotes du poste, la fiche d'un signalement envoyé par ce pilote) ; chaque vignette est un bouton qui l'ouvre en grand. */
  const thumbsHtml = (t, got, attr, where) => {
    const images = got.images || [];
    if (!images.length && !got.refused && !got.missing) return '';
    // l'intertitre reste quand il n'y a pas de vignette : la phrase se met là où elle serait ; sur la fiche la photo « refusée » est dite illisible (le signalement est parti), dans la liste des pilotes elle
    // n'est pas reprise
    const bad = esc(t(where === 'sheet' ? T.sheetPhotoBad : T.photoRefused));
    return `<div class="f-sg-imgs" ${attr}><small class="f-muted">${esc(t(T.photosOf))}</small>${images.length ? `<div>${images.map(m => `<button type="button" class="f-sg-big" data-big="${esc(t(T.photoName, { n: m.n }))}" aria-label="${esc(t(T.bigOpen))}"><img src="${esc(m.url)}" alt="" width="${m.w > m.h ? 120 : Math.round(120 * m.w / m.h)}" height="${m.w > m.h ? Math.round(120 * m.h / m.w) : 120}"></button>`).join('')}</div>` : ''}${got.missing ? `<p class="f-warn" data-pimg-missing>${esc(t(T.photoGone))}</p>` : ''}${got.refused ? `<p class="f-warn" data-pimg-refused>${bad}</p>` : ''}</div>`;
  };
  /** SOG-0689 : l'image d'une vignette, en grand dans la fenêtre du cadre ; « × », Échap ou un toucher à côté la ferment, jamais un nouvel onglet.
   *  L'écran quitté la ferme : un autre écran du cadre ne démonte pas celui-ci, c'est l'adresse qui le dit ; un nouveau montage aussi. */
  const showBig = (c, t, opener, signal) => {
    const src = opener.querySelector('img')?.src;
    if (!src) return;
    const gone = new AbortController(), // la fenêtre fermée : les écoutes ci-dessous partent avec elle
      url = location.href;
    // SOG-0950 : sur un téléphone, le retour ferme la photo et laisse la fiche : la photo prend une entrée d'historique à la MÊME adresse (pas de hashchange, l'écran reste monté) ;
    // « × », Échap ou un toucher à côté la retirent d'un history.back(), jamais quand l'adresse a déjà changé
    let held = false;
    try {
      history.pushState({
        ...(history.state && typeof history.state === 'object' ? history.state : {}),
        sgBig: true
      }, '', url);
      held = true;
    } catch {
      /* sans historique : « × » et Échap seuls */
    }
    void c.modal?.(
      `<button type="button" class="f-sg-x" data-x aria-label="${esc(t(T.bigClose))}">×</button><img src="${esc(src)}" alt="${esc(opener.dataset.big)}">`,
      (m, close) => {
        const shut = () => close(null);
        m.querySelector('[data-x]').onclick = shut;
        m.addEventListener('click', e => {
          if (e.target === m) shut();
        });
        window.addEventListener('hashchange', shut, {
          signal: gone.signal
        });
        window.addEventListener('popstate', () => {
          held = false; // le retour a déjà retiré l'entrée
          shut();
        }, {
          signal: gone.signal
        });
        signal.addEventListener('abort', shut, {
          signal: gone.signal
        });
        m.querySelector('[data-x]').focus();
      }, 'f-picture').then(() => {
      gone.abort();
      if (held && history.state?.sgBig && location.href === url) history.back();
      if (opener.isConnected) opener.focus();
    });
  };

  /** Dessine l'écran dans view ; `query.sig` (#signaler?sig=SIG-…) : la fiche de ce signalement à la place du formulaire et de la liste. */
  async function screen(view, c, query) {
    const {
      t
    } = c;
    // l'écran est monté de nouveau (une page qui se redessine, un retour, un autre élément de vue) : les écouteurs du montage précédent sont retirés, où qu'ils aient été posés — sinon chaque appui sur
    // « Envoyer » les faisait tous partir, chacun avec son état et son identifiant, et chaque saisie réécrivait le brouillon de l'ancien montage (SOG-0366 : un signalement en double ou en triple, même texte, même seconde, identifiants différents)
    await FLUSH?.(); // le brouillon du montage précédent est écrit AVANT de relire le brouillon (SOG-0409)
    MOUNTED?.abort();
    const mount = new AbortController();
    MOUNTED = mount;
    const sig = typeof query?.sig === 'string' && SG_ID.test(query.sig) ? query.sig : '';
    if (sig) {
      FLUSH = null; // la fiche n'a pas de formulaire : le brouillon reste tel que le montage précédent l'a écrit
      return sheet(view, c, sig, mount);
    }
    const K = tools(c);
    SW ||= await import(new URL('frame/lib/search_words.js', c.root).href);
    const {
      wordsOf,
      hits
    } = SW;
    const st = await readStore(c);
    if (mount.signal.aborted) return; // un montage plus récent a pris la place pendant la lecture
    // SOG-0878 : le brouillon proposé par un écran (#signaler?draft=1 : l'adresse dit seulement « ouvrir le brouillon », le texte vient du cadre, en mémoire) : nettoyé ici, mis dans le brouillon de
    // l'écran — visible et modifiable dans les champs, enregistré comme une frappe — et rien ne part sans « Envoyer ». Un brouillon déjà commencé est gardé : le texte proposé s'ajoute dessous.
    let seedNote = '',
      seedScreen = '';
    const seed = query?.draft === '1' ? c.takeSeed?.() : null;
    if (seed) {
      const kind = KINDS.includes(seed.kind) ? seed.kind : '',
        title = text(seed.title, MAX_TITLE),
        air = /^[A-Za-z]{4}$/.test(seed.airfield) ? seed.airfield.toUpperCase() : '',
        body = multi(seed.text, MAX_TEXT),
        full = multi(air ? `${c.t(T.seedAirfield, { a: air })}
${body}` : body, MAX_TEXT),
        had = !!(st.draft.title.trim() || st.draft.text.trim());
      seedScreen = SCREENS.includes(seed.screen) ? seed.screen : '';
      st.draft = {
        ...st.draft,
        kind: had ? st.draft.kind : kind || st.draft.kind,
        title: had ? st.draft.title || title : title,
        text: had ? multi(`${st.draft.text}

${full}`, MAX_TEXT) : full
      };
      if (had) seedNote = c.t(T.seedKept);
      if (!SG_ID.test(st.draft.id)) st.draft.id = rid();
      await saveStore(c, st);
      if (mount.signal.aborted) return;
    }
    const ui = {
      ch: null, // 'poste' | 'poste-off' | 'pilote' | 'old'
      late: false, // la vérification du lanceur dure depuis plus d'une seconde : sa ligne n'est dite qu'alors (pas de clignotement)
      shots: [], // les fichiers choisis (poste)
      pshots: [], // les photos RÉDUITES (un pilote, sans lanceur) : { name, bytes, type, w, h }
      reducing: false,
      note: '', // { kind: 'ok' | 'warn', text }
      sending: false,
      pilots: null, // { items, left, more, refs } | null
      busy: false,
      // « Mes signalements » (SOG-0410)
      src: 'local', // 'poste' : la liste vient du verbe signalement/lister ; 'local' : les signalements de l'appareil (pilote, lanceur absent ou ancien)
      all: [], // les signalements du poste (signalement/lister, sans recherche)
      total: 0,
      q: '', // la recherche affichée
      found: null, // { items, searched } : la réponse du verbe à la recherche `q`
      more: {}, // groupe → nombre de lignes montrées (7, puis 7 de plus à chaque « Voir les n suivants »)
      rm: null, // roadmap.json : fiches et table `reports`
      listHtml: null, // la liste dessinée : réécrite seulement si elle change
      ready: false // la liste est la bonne (celle du poste quand c'est le poste) : la ligne de la fiche quittée peut reprendre le focus
    };
    const {
      launcher,
      call,
      stateLine,
      kindLabel
    } = K;
    const langNow = () => typeof c.lang === 'function' ? c.lang() : c.lang; // le cadre donne la langue par une fonction
    const ctxNow = () => {
      const h = document.documentElement,
        w = innerWidth,
        v = c.version?.()?.version;
      const k = {
        lang: LANGS.includes(langNow()) ? langNow() : 'fr',
        design: DESIGNS.includes(h.dataset.design) ? h.dataset.design : 'standard',
        size: w < 600 ? 'phone' : w < 1000 ? 'tablet' : 'desktop',
        tone: window.SogFrame?.theme?.themeOf(h).tone ??
          'day' // SOG-0720 : le thème résolu par le cadre (frame/lib/theme.js), plus une copie de la règle
      };
      const ver = versionOf(v);
      if (ver) k.version = ver;
      return k;
    };
    const screenNow = () => {
      const f = seedScreen || c.from?.();
      return SCREENS.includes(f) ? f : 'other';
    };
    view.innerHTML = `<h1>${esc(t(T.title))}</h1><p class="f-muted" data-lead></p>
      <form class="f-card f-sg" data-form autocomplete="off">
        <fieldset class="f-sg-kinds"><legend>${esc(t(T.kinds))}</legend>${KINDS.map(k => `<label><input type="radio" name="sg-kind" value="${k}"${st.draft.kind === k ? ' checked' : ''}> ${esc(kindLabel(k))}</label>`).join('')}</fieldset>
        <label class="f-field" data-titlebox>${esc(t(T.fTitle))}<input type="text" data-title maxlength="${MAX_TITLE}" placeholder="${esc(t(T.fTitleHint))}" value="${esc(st.draft.title)}"><small class="f-muted f-rc-count" data-tcount></small></label>
        <label class="f-field">${esc(t(T.fText))}<textarea data-text rows="${ROWS_MIN}" maxlength="${MAX_TEXT}" placeholder="${esc(t(T.fTextHint))}">${esc(st.draft.text)}</textarea><small class="f-muted f-rc-count" data-xcount hidden></small></label>
        <div class="f-sg-where" data-where><b class="f-sg-wt">${esc(t(T.noted))}</b><span data-wtext></span>
          <label class="f-check"><input type="checkbox" data-wc checked> ${esc(t(T.notedJoin))}</label></div>
        <div class="f-sg-shots" data-shotsbox><div class="f-field"><span data-shotslabel>${esc(t(T.shots))}</span><div class="f-row"><button type="button" data-shotspick disabled>${esc(t(T.shotPick))}</button><input type="file" data-shots hidden accept="image/png,image/jpeg,image/webp" multiple></div></div><p class="f-muted" data-shotscause hidden></p><p class="f-muted" data-shotspaste hidden>${esc(t(T.shotsPaste))}</p><p class="f-muted f-sg-shotlist" data-shotslist></p><p class="f-muted" data-shotsnote>${esc(t(T.shotsNote))}</p></div>
        <p class="f-muted" data-shotsinfo hidden></p>
        <p class="f-muted" id="sgGhWhy" data-gh-why hidden></p>
        <div class="f-row" data-sendrow hidden><button type="submit" class="primary" data-send aria-describedby="sgGhWhy" disabled>${esc(t(T.send))}</button> <span class="f-muted" data-why></span></div>
        <div data-gh><p class="f-muted" data-gh-photo role="status" hidden></p><div class="f-row"><button type="button" data-gh-open aria-describedby="sgGhWhy" disabled>${esc(t(T.ghOpen))}</button></div>
          <p class="f-muted" data-gh-public>${esc(t(T.ghPublic))}</p><div class="f-row"><button type="button" data-gh-copy aria-describedby="sgGhWhy" disabled>${esc(t(T.ghCopy))}</button></div></div>
      </form>
      <div data-note role="status"></div>
      <h2>${esc(t(T.mine))}</h2>${SW.searchField({ attr: 'data-q', label: t(T.searchMine) })}<div data-mine></div>
      <section data-pilots hidden></section>`;
    const $ = s => view.querySelector(s);
    const fitText = () => {
      const x = $('[data-text]');
      x.rows = ROWS_MIN;
      const lh = parseFloat(getComputedStyle(x).lineHeight) || 20,
        need = Math.ceil((x.scrollHeight - parseFloat(getComputedStyle(x).paddingTop) - parseFloat(getComputedStyle(x)
          .paddingBottom)) / lh);
      x.rows = Math.max(ROWS_MIN, Math.min(ROWS_MAX, need));
    };
    let dirty = false,
      saveTimer = 0,
      fitRaf = 0;
    /** Écrit le brouillon en attente (s'il y en a un) ; rend la promesse de l'écriture. */
    const flushDraft = () => {
      clearTimeout(saveTimer);
      saveTimer = 0;
      if (!dirty) return;
      dirty = false;
      // SOG-0651 : le formulaire peut déjà être remplacé (une ligne de la liste touchée aussitôt : l'écran de la fiche a pris sa place) ; le brouillon gardé à chaque frappe (st.draft) est alors ce qui s'écrit
      if ($('[data-title]') && $('[data-text]')) st.draft = withId(draft());
      return saveStore(c, st);
    };
    const queueDraft = () => {
      dirty = true;
      clearTimeout(saveTimer);
      saveTimer = setTimeout(flushDraft, DRAFT_MS);
    };
    FLUSH = flushDraft;
    /** La hauteur du champ suit le texte une fois par image, pas à chaque signe (deux mises en page forcées à chaque fois). */
    const fitSoon = () => {
      if (fitRaf) return;
      fitRaf = requestAnimationFrame(() => {
        fitRaf = 0;
        if (!mount.signal.aborted) fitText();
      });
    };
    const on = (type, fn) => view.addEventListener(type, fn, {
      signal: mount.signal
    }); // les écouteurs de CE montage : retirés quand l'écran est monté de nouveau
    const draft = () => ({
      kind: view.querySelector('input[name="sg-kind"]:checked')?.value || 'bug',
      title: $('[data-title]').value,
      text: $('[data-text]').value
    });
    /** Le brouillon avec son identifiant : fixé UNE fois, à la première saisie, gardé avec le brouillon ; un envoi, une reprise, un écran remonté réécrivent le MÊME fichier (SOG-0366 : quatre signalements arrivés en double ou en triple). */
    const withId = d => ({
      ...d,
      id: SG_ID.test(st.draft?.id) ? st.draft.id : d.title.trim() || d.text.trim() ? rid() : ''
    });
    /** Ce que la frappe fait de l'écran (SOG-0409) : les deux compteurs et l'état du bouton Envoyer, écrits seulement s'ils changent ; rien d'autre n'est redessiné à la frappe. */
    // SOG-0693 : les captures du poste. Une collée est numérotée par sa PLACE parmi les collées (1, 2, 3 dans l'ordre de la liste), un fichier choisi garde son nom ; chaque étiquette montre une vignette
    // (une adresse blob : img-src l'admet déjà), libérée au retrait, à l'envoi et à la sortie de l'écran
    const pastedFiles = new WeakSet(),
      shotIds = new WeakMap(),
      thumbs = new Map();
    let shotSeq = 0;
    const shotId = f => shotIds.get(f) || (shotIds.set(f, ++shotSeq), shotSeq);
    const extOf = f => (f.mime || f.type) === 'image/jpeg' ? '.jpg' : (f.mime || f.type) === 'image/webp' ? '.webp' : '.png';
    /** La liste des captures de ce canal : les fichiers du poste, les photos réduites du pilote (SOG-0856 : les deux se voient en vignette et se retirent). */
    const isPhoto = f => !(f instanceof Blob);
    const shotList = () => ui.ch === 'pilote' ? ui.pshots : ui.shots;
    const shotNames = list => {
      let n = 0;
      return list.map(f => pastedFiles.has(f) ? t(T.shotPasted, {
        n: ++n
      }) + extOf(f) : text(f.name, 60));
    };
    const thumbOf = f => {
      // un File du poste, ou la photo réduite du pilote ({ bytes, mime, w, h } : un File a lui aussi une méthode `bytes`, d'où le test sur le type)
      if (!thumbs.has(f)) thumbs.set(f, URL.createObjectURL(isPhoto(f) ? new Blob([f.bytes], {
        type: f.mime
      }) : f));
      return thumbs.get(f);
    };
    const sweepThumbs = (all = false) => {
      for (const [f, u] of thumbs)
        if (all || !shotList().includes(f)) {
          URL.revokeObjectURL(u);
          thumbs.delete(f);
        }
    };
    const paintTyping = () => {
      if (mount.signal.aborted) return;
      const chk = ui.ch === null,
        d = draft(),
        tc = `${d.title.length} / ${MAX_TITLE}`,
        tn = $('[data-tcount]');
      if (tn.textContent !== tc) tn.textContent = tc;
      const xc = $('[data-xcount]'),
        xt = t(T.count, {
          n: d.text.length,
          max: MAX_TEXT
        });
      if (xc.hidden !== d.text.length < COUNT_FROM) xc.hidden = d.text.length < COUNT_FROM;
      if (xc.textContent !== xt) xc.textContent = xt;
      const can = !chk && ui.repo && ui.ch !== 'old' && !ui.sending && !ui.reducing && d.title.trim() && d.text.trim();
      if ($('[data-send]').disabled !== !can) $('[data-send]').disabled = !can;
      const full = !!d.text.trim(); // le titre du ticket se fait tout seul, de la première ligne du texte
      for (const b of view.querySelectorAll('[data-gh] button'))
        if (b.disabled === full) b.disabled = !full;
      // la cause UNE fois, au-dessus de « Envoyer » (avec dépôt) et des deux boutons GitHub : une seule ligne à la fois, dans cet ordre : lanceur trop ancien (sa phrase), lanceur en vérification
      // depuis plus d'une seconde (son mot), texte vide, titre vide avec un texte rempli (avec un dépôt : sans, le titre se fait tout seul)
      const label = t(T.fTitle),
        whyText = ui.ch === 'old' ? t(T.oldLauncher) : chk ? ui.late ? t(T.checking) : '' : !full ? t(T.ghOff) : ui.repo && !d.title
        .trim() ? t(T.ghNoTitle, {
          title: label,
          low: label.toLowerCase()
        }) : '',
        why = $('[data-gh-why]');
      if (why.hidden !== !whyText) why.hidden = !whyText;
      if (why.textContent !== whyText) why.textContent = whyText;
    };
    const paint = () => {
      if (mount.signal.aborted) return; // un montage plus récent a pris la place : celui-ci n'écrit plus rien
      const chk = ui.ch === null,
        solo = ui.repo === false; // aucun dépôt : la page GitHub et la copie sont les seuls gestes
      $('[data-lead]').textContent = chk ? t(T.checking) : solo ? t(T.leadGithub) : ui.ch === 'pilote' ? t(T.leadPilot) : t(T
        .leadPost);
      // sans dépôt, ni « Envoyer », ni sorte, ni titre ; la photo reste (SOG-0968 : une seule, copiée au geste « Ouvrir un ticket GitHub »)
      for (const [sel, hide] of [
          ['[data-sendrow]', !ui.repo],
          ['.f-sg-kinds', solo],
          ['[data-titlebox]', solo]
        ])
        if ($(sel).hidden !== hide) $(sel).hidden = hide;
      // le geste principal : « Envoyer » quand il est là, sinon la page GitHub
      $('[data-gh-open]').classList.toggle('primary', solo);
      const k = ctxNow(),
        scr = screenNow();
      // UNE liste, celle de ce cadre, pour les trois gestes : avec « Envoyer », ses mots, plus la largeur et la date que le ticket emporte aussi
      $('[data-wtext]').textContent = solo ? ghNoted().join(' · ') : t(T.notedLine, {
        screen: c.fromLabel?.(seedScreen || undefined) || (scr === 'other' ? t(T.screenOther) : scr),
        size: t(T.size[k.size]),
        design: k.design,
        lang: T.langName[k.lang],
        version: k.version ? t(T.notedVersion, {
          v: k.version
        }) : ''
      }) + ' · ' + ghNoted().slice(-2).join(' · ');
      // SOG-0856 : le bloc des captures est toujours dessiné ; il est éteint, avec sa cause, quand ce poste ne peut pas en joindre (lanceur muet, lanceur trop ancien) ; avant la vérification du lanceur, éteint sans phrase
      const on = ui.ch === 'poste' || ui.ch === 'pilote',
        pick = $('[data-shotspick]'),
        cause = $('[data-shotscause]'),
        causeText = ui.ch === 'poste-off' ? t(T.shotsOff) : ui.ch === 'old' ? t(T.shotsOld) : '';
      if (pick.disabled === on) pick.disabled = !on;
      if (cause.hidden !== !causeText) cause.hidden = !causeText;
      if (cause.textContent !== causeText) cause.textContent = causeText;
      const sn = $('[data-shotsnote]');
      if (sn.hidden !== (ui.ch !== 'poste')) sn.hidden = ui.ch !== 'poste';
      const sb = $('[data-shotslabel]'),
        sbText = t(solo ? T.ghPhotoLabel : ui.ch === 'pilote' ? T.photoLabel : T.shots);
      if (sb.textContent !== sbText) sb.textContent = sbText;
      const pickTxt = t(solo ? T.ghPhotoPick : T.shotPick);
      if (pick.textContent !== pickTxt) pick.textContent = pickTxt;
      const pickIn = $('[data-shots]');
      if (pickIn.multiple === solo) pickIn.multiple = !solo; // sans dépôt, une seule photo : le sélecteur n'en offre qu'une
      // la photo du ticket : la ligne fixe au-dessus des boutons, DEUX textes ; la copie n'a lieu qu'au geste, la ligne ne dit « copiée » qu'après
      const photo = solo ? ui.pshots[0] : null,
        gp = $('[data-gh-photo]'),
        gpText = !photo ? '' : !(photo.png && canCopyImage()) || (ui.ghPhoto?.item === photo && !ui.ghPhoto.ok) ? t(T.ghPhotoNot) : ui
        .ghPhoto?.item === photo ? t(T.ghPhotoCopied) : '',
        gpub = $('[data-gh-public]'),
        gpubText = t(photo ? T.ghPublicPhoto : T.ghPublic);
      if (gp.hidden !== !gpText) gp.hidden = !gpText;
      if (gp.textContent !== gpText) gp.textContent = gpText;
      if (gpub.textContent !== gpubText) gpub.textContent = gpubText;
      const ns = $('[data-shotsinfo]'),
        nsText = ui.ch === 'pilote' && !solo ? t(ui.reducing ? T.photoReducing : T.photoInfo) : '';
      if (ns.hidden !== !nsText) ns.hidden = !nsText;
      if (ns.textContent !== nsText) ns.textContent = nsText;
      // le collage : le poste ET le pilote (SOG-0856) ; la phrase qui le dit n'est montrée qu'au clavier (frame.css : pas au tactile, où « Choisir » suffit)
      const sp = $('[data-shotspaste]');
      if (sp.hidden !== !on) sp.hidden = !on;
      const sl = $('[data-shotslist]'),
        list = shotList();
      // la liste, du poste ET du pilote : une vignette, un nom et un bouton « retirer » chacune ; réécrite seulement si la liste change (SOG-0693, SOG-0856)
      const names = shotNames(list),
        key = list.map((f, i) => `${shotId(f)}${names[i]}`).join('');
      if (sl.dataset.key !== key) {
        sl.dataset.key = key;
        sl.replaceChildren(...list.map((f, i) => {
          const chip = document.createElement('span'),
            big = document.createElement('button'),
            img = document.createElement('img'),
            rm = document.createElement('button');
          chip.className = 'f-sg-shot';
          img.src = thumbOf(f);
          img.alt = '';
          big.type = 'button';
          big.className = 'f-sg-big';
          big.dataset.big = names[i];
          big.setAttribute('aria-label', t(T.bigOpen));
          big.append(img);
          chip.append(big, `${names[i]}${isPhoto(f) ? ` (${f.w}×${f.h}, ${Math.max(1, Math.round(f.bytes.length / 1024))} Ko)` : ''} `);
          rm.type = 'button';
          rm.className = 'f-sg-shotrm';
          rm.dataset.shotRm = String(i);
          rm.setAttribute('aria-label', t(T.shotRemove, {
            name: names[i]
          }));
          rm.textContent = '×';
          chip.append(rm);
          return chip;
        }));
      }
      sweepThumbs();
      paintTyping();
      const sendTxt = t(ui.sending || ui.reducing ? T.sendingLbl : T
        .send); // le bouton est « occupé » pendant l'envoi : un second appui n'a rien à faire
      if ($('[data-send]').textContent !== sendTxt) $('[data-send]').textContent = sendTxt;
      $('[data-why]').textContent = ui.ch === 'pilote' ? t(T.whyPilot) : ui.ch === 'poste' ? t(T.whyPost) : '';
      const n = $('[data-note]');
      const html = ui.note ? `<p class="${ui.note.kind === 'warn' ? 'f-warn' : 'f-card'}" data-kind="${esc(ui.note.kind)}">${esc(ui.note.text)}</p>` : '';
      if (n.innerHTML !== html) n.innerHTML = html;
      paintList();
      paintPilots();
    };

    // ---- « Mes signalements » (SOG-0410) : la liste par priorité (poste), la recherche, les lignes ; écrite seulement quand elle change (la frappe du formulaire n'y touche jamais : SOG-0409)
    /** Les signalements de l'appareil (non envoyés d'abord) : l'état de la table `reports` de roadmap.json quand elle a le signalement, sinon celui d'aujourd'hui. */
    const localItems = () => [...st.unsent.map(u => ({
      ...u,
      unsent: true
    })), ...st.mine].slice(0, MINE_MAX + UNSENT_MAX).map(m => {
      const rep = ui.rm?.reports[m.id];
      return {
        id: m.id,
        kind: m.kind,
        title: m.title,
        text: m.text || '',
        screen: m.screen && m.screen !== 'other' ? m.screen : '',
        at: m.at,
        fiche: rep?.fiche || '',
        answer: rep?.answer || '',
        pill: m.cancelled ? K.pillOf({
          ...rep,
          cancelled: true
        }, ui.rm) : rep ? K.pillOf(rep, ui.rm) : m.unsent ? K.unsentPill(m.via) : {
          k: '',
          w: stateLine(m)
        }
      };
    });
    // SOG-0871 : « annulé » vient du verbe (la collecte) OU d'un geste de cet appareil gardé en attendant (entrée du poste annulée ici)
    const cancelledHere = () => new Set([...st.mine.filter(m => m.cancelled).map(m => m.id), ...st.canc]);
    const withPill = it => {
      const x = {
        ...it,
        cancelled: it.cancelled || cancelledHere().has(it.id)
      };
      return {
        ...x,
        pill: K.pillOf(x, ui.rm)
      };
    };
    const hayOf = it => [it.title, it.text || it.excerpt, K.screenName(it.screen), it.fiche, it.answer].filter(Boolean).join('\n');
    const rowHtml = (it, words) => {
      const ex = words.length ? it.excerpt || (it.text ? excerptOf(it.text, words) : '') : '',
        meta = [K.when(it.at), K.screenName(it.screen)].filter(Boolean).map(esc).join(' · '),
        pri = K.prioText(it);
      return `<li data-id="${esc(it.id)}"${it.pill.off ? ' data-off' : ''}><a class="f-sg-row" href="#signaler?sig=${esc(it.id)}" data-sig="${esc(it.id)}"><span class="f-sg-l1">${it.kind ? `<span class="f-sg-tag">${esc(kindLabel(it.kind))}</span> ` : ''}<b class="f-sg-t"><bdi>${marks(it.title, words)}</bdi></b></span>${ex ? `<span class="f-sg-ex"><bdi>${marks(ex, words)}</bdi></span>` : ''}<span class="f-sg-meta">${K.badge(it.pill)}${meta ? ` · ${meta}` : ''}${pri ? ` · <span class="f-sg-pri" data-pri>${esc(pri)}</span>` : ''}</span></a></li>`;
    };
    /** Une fiche de roadmap.json trouvée par la recherche : son identifiant, son titre (mots marqués), son état et le nombre de signalements qui y sont liés ; elle s'ouvre dans la Roadmap. */
    const cardHtml = (cd, words) => {
      const n = ui.all.filter(i => i.fiche === cd.id).length,
        p = cd.state === 'refused' ? {
          k: 'err',
          w: t(T.stRefused)
        } : {
          k: cd.state === 'done' ? 'ok' : 'accent',
          w: t(T.cst[cd.state] || T.cst.planned)
        };
      return `<li data-card="${esc(cd.id)}"><a class="f-sg-row" href="#roadmap?fiche=${esc(cd.id)}"><span class="f-sg-l1"><span class="f-sg-tag">${marks(cd.id, words)}</span> <b class="f-sg-t">${marks(t(cd.title), words)}</b></span><span class="f-sg-meta">${K.badge(p)} · ${esc(t(n === 1 ? T.linkedOne : T.linkedMany, { n }))}</span></a></li>`;
    };
    const grpHtml = (key, items, words, row) => {
      const n = ui.more[key] || PAGE,
        left = Math.max(0, items.length - n),
        step = Math.min(PAGE, left);
      return `<section class="f-sg-grp" data-grp="${key}">${key === 'mine' ? '' : `<h3>${esc(t(T.grp[key]))} <small class="f-muted" data-n>${items.length}</small></h3>`}<ul class="f-sg-rows">${items.slice(0, n).map(i => row(i, words)).join('')}</ul>${left ? `<button type="button" class="f-sg-more" data-more="${key}">${esc(t(step === 1 ? T.moreOne : T.moreMany, { n: step }))}</button>` : ''}</section>`;
    };

    function paintList() {
      if (mount.signal.aborted) return;
      const words = wordsOf(ui.q),
        poste = ui.src === 'poste';
      let html = '';
      if (!ui.q) {
        const items = poste ? ui.all.map(withPill) : localItems();
        // SOG-0871 : un signalement annulé quitte les groupes de priorité pour le dernier (« Annulés ») ; chez un pilote, une seule liste, les annulés à la fin
        html = !items.length ? `<p class="f-muted" data-none>${esc(t(T.mineNone))}</p>` : poste ? GROUPS.map(g => [g, items.filter(i =>
          listGroup(i) === g)]).filter(([, l]) => l.length).map(([g, l]) => grpHtml(g, l, words, rowHtml)).join('') : grpHtml('mine',
          [...items.filter(i => !i.pill.off), ...items.filter(i => i.pill.off)], words, rowHtml);
      } else {
        const local = poste ? null : localItems(),
          found = poste ? (ui.found?.items || []).map(withPill) : local.filter(i => hits(hayOf(i), words)),
          searched = poste ? ui.found?.searched ?? ui.total : local.length,
          cards = poste && words.length ? [...(ui.rm?.cards.values() || [])].filter(cd => hits(`${cd.id} ${t(cd.title)}`, words))
          .slice(0, MAX_CARDS) : [];
        html = (found.length ? grpHtml('found', found, words, rowHtml) : `<p class="f-muted" data-none>${esc(t(searched === 1 ? T.noneFoundOne : T.noneFound, { q: text(ui.q, 60), n: searched }))}</p>`) +
          (cards.length ? grpHtml('cards', cards, words, cardHtml) : '');
      }
      const box = $('[data-mine]');
      if (ui.listHtml !== html) {
        ui.listHtml = html;
        box.innerHTML = html;
      }
      const ph = t(poste ? T.search : T.searchMine),
        q = $('[data-q]');
      if (q.placeholder !== ph) q.placeholder = ph;
      if (q.getAttribute('aria-label') !== ph) q.setAttribute('aria-label', ph);
      // retour d'une fiche : sa ligne reprend le focus (une fois, quand elle est dessinée)
      if (LAST_SIG && !ui.q && ui.ready) {
        const a = box.querySelector(`a[data-sig="${LAST_SIG}"]`);
        if (a) {
          LAST_SIG = '';
          a.focus({
            preventScroll: true
          });
          a.scrollIntoView({
            block: 'center'
          });
        }
      }
    }
    /** Les signalements du poste : UN appel du verbe signalement/lister (au montage, après un envoi) ; un lanceur qui ne le connaît pas laisse la liste de l'appareil. */
    const loadList = async () => {
      const r = await call('lister', {
        limit: MAX_LIST
      });
      if (mount.signal.aborted) return;
      if (r.ok && Array.isArray(r.items)) {
        ui.src = 'poste';
        ui.all = r.items.slice(0, MAX_LIST).map(itemOf).filter(Boolean);
        ui.total = Number.isInteger(r.total) && r.total >= 0 ? Math.min(r.total, 1e6) : ui.all.length;
      } else ui.src = 'local';
    };
    let qTimer = 0,
      lateTimer = 0,
      qSeq = 0;
    /** La recherche, 300 ms après la dernière frappe dans son champ : le verbe sur le poste (le texte entier, côté lanceur), les signalements de l'appareil sinon. */
    const runSearch = async () => {
      const q = text($('[data-q]').value, 200),
        seq = ++qSeq;
      if (!q || ui.src !== 'poste') {
        ui.q = q;
        ui.found = null;
        ui.more = {};
        return paintList();
      }
      const r = await call('lister', {
        q,
        limit: MAX_LIST
      });
      if (seq !== qSeq || mount.signal.aborted) return; // une recherche plus récente est partie : celle-ci ne dessine rien
      ui.q = q;
      ui.more = {};
      ui.found = r.ok && Array.isArray(r.items) ? {
        items: r.items.slice(0, MAX_LIST).map(itemOf).filter(Boolean),
        searched: Number.isInteger(r.searched) && r.searched >= 0 ? Math.min(r.searched, 1e6) : ui.total
      } : { // le verbe ne répond pas : la recherche se fait sur ce que la liste a déjà (titre, extrait, écran, fiche, réponse)
        items: ui.all.filter(i => hits(hayOf(i), wordsOf(q))),
        searched: ui.all.length
      };
      paintList();
    };

    function paintPilots() {
      const box = $('[data-pilots]');
      if (!box || mount.signal.aborted) return; // l'écran a été remplacé pendant la lecture des pilotes
      if (ui.ch !== 'poste' || !ui.pilots) {
        box.hidden = true;
        return;
      }
      const p = ui.pilots;
      box.hidden = false;
      const left = p.items.filter(i => i.report && !i.taken).length + p.more;
      box.innerHTML = `<h2>${esc(t(T.pilots))}${left ? ` <small class="f-muted" data-left>${esc(t(T.pilotsLeft, { n: left }))}</small>` : ''}</h2><p class="f-muted">${esc(t(T.pilotsIntro))}</p>${p.items.length ? `<ul class="f-sg-list" data-plist>${p.items.map(i => `<li data-p="${esc(i.folder)}/${esc(i.id)}">${i.report ? `<span class="f-sg-tag">${esc(kindLabel(i.report.kind))}</span> <span class="f-sg-t">${esc(i.report.title)}</span> ${K.badge(i.taken ? { k: '', w: t(T.taken) } : { k: 'warn', w: t(T.toCheck) })}<div class="f-muted">${esc(t(T.pilotsFrom, { tri: i.folder }))}</div><div class="f-sg-body">${esc(i.report.text)}</div>${thumbsHtml(t, i, 'data-pimgs', 'list')}${i.taken ? '' : `<button type="button" data-take="${esc(i.folder)}/${esc(i.id)}">${esc(t(T.take))}</button>`}` : `<span class="f-muted">${esc(t(T.invalid))}</span>`}</li>`).join('')}</ul>` : `<p class="f-muted" data-pnone>${esc(t(T.pilotsNone))}</p>`}${p.more ? `<p class="f-muted">${esc(t(T.pilotsMore, { n: p.more }))}</p>` : ''}`;
    }
    /** Les signalements de pilotes du dépôt de données (poste de l'ergonome) : chemins sous pilot/<tri>/signalements/, bornés, relus par les règles du verbe ; la liste des déjà repris vient du fichier. */
    const blobs = new Set(); // les adresses d'images des signalements de pilotes : rendues quand l'écran est quitté
    const blobUrl = b => {
      const u = URL.createObjectURL(b);
      blobs.add(u);
      return u;
    };
    mount.signal.addEventListener('abort', () => blobs.forEach(u => URL.revokeObjectURL(u)), {
      once: true
    });
    const loadPilots = async refs => {
      let paths = [];
      try {
        paths = (await Promise.resolve(c.data?.list?.('pilot/'))) || [];
      } catch {
        paths = [];
      }
      const found = paths.map(p => /^pilot\/([A-Za-z0-9]{2,8})\/signalements\/(SIG-[0-9a-f]{10})\.json$/.exec(String(p))).filter(
        Boolean).map(m => ({
        folder: m[1],
        id: m[2]
      }));
      const taken = new Set(refs);
      found.sort((a, b) => Number(taken.has(`${a.folder}/${a.id}`)) - Number(taken.has(`${b.folder}/${b.id}`)) || a.id.localeCompare(b.id));
      const readOne = async f => {
        const doc = await readDoc(c, `pilot/${f.folder}/signalements/${f.id}.json`, PILOT_FILE_MAX);
        const report = reportOf(doc),
          want = report && Number.isInteger(doc?.shots) && doc.shots >= 1 && doc.shots <= MAX_SHOTS ? doc.shots : 0;
        return {
          ...f,
          report,
          taken: taken.has(`${f.folder}/${f.id}`),
          ...(want ? await readPhotos(c, f.folder, f.id, want, blobUrl).catch(() => ({
            images: [],
            refused: want
          })) : {})
        };
      };
      const items = [],
        todo = found.slice(0, PILOT_MAX);
      for (let i = 0; i < todo.length; i += 6) items.push(...await Promise.all(todo.slice(i, i + 6).map(
        readOne))); // six à la fois : un réseau lent ne coûte pas soixante fois quatre secondes
      ui.pilots = {
        items,
        more: Math.max(0, found.length - PILOT_MAX)
      };
      paintPilots();
    };
    const refreshStates = async () => {
      const ids = st.mine.filter(m => m.via === 'poste').map(m => m.id).slice(0, 20);
      const r = await call('lire', ids.length ? {
        ids
      } : {});
      if (r.ok) {
        for (const m of st.mine)
          if (m.via === 'poste' && r.items?.[m.id]) {
            const s = r.items[m.id];
            m.state = s.state === 'fiche' ? 'fiche' : s.state === 'read' ? 'read' : 'written';
            if (s.state === 'fiche' && FICHE.test(s.fiche)) m.fiche = s.fiche;
          }
        if (!mount.signal.aborted) await saveStore(c, st);
      }
      return r;
    };
    const queueLeft = async () => {
      // l'envoi groupé d'un pilote : « dans n min » tant que le document attend, « envoyé » ensuite
      try {
        const s = await c.data?.status?.();
        const q = new Set((s?.queue || []).map(x => x.path));
        const mins = s?.nextSendAt ? Math.max(1, Math.ceil((s.nextSendAt - Date.now()) / 60000)) : 1;
        for (const m of st.mine)
          if (m.via === 'pilote') m.pending = [...q].some(p => String(p).endsWith(`/signalements/${m.id}.json`)) ? mins : 0;
      } catch {
        /* sans état : « envoyé » */
      }
    };
    // le data/ du lanceur qui sert la page (ou que le téléphone appairé joint) sous git ; sinon le dépôt réglé sur l'appareil, s'il sert
    const hasRepo = async () => {
      const L = c.launcherInfo?.();
      if (L?.data) return !!L.dataGit;
      const s = await c.data?.status?.()?.catch?.(() => null);
      return /^git(hub|lab)$/.test(s?.transport || '');
    };
    const check = async () => {
      // SOG-0335 : un appareil SANS lanceur (le téléphone, le site publié, un appareil appairé) ne peut pas être le poste de l'ergonome : le
      // signalement du développeur y prend le chemin d'un pilote, il ne reste pas « non envoyé » en attendant un lanceur qui ne viendra pas
      const r = launcher() ? await call('lire', {}) : {
        offline: true,
        noLauncher: true
      };
      ui.ch = r.noLauncher ? 'pilote' : r.old ? 'old' : r.ok ? 'poste' : r.reason === 'no-organisation' ? 'pilote' : r.offline ? (st
        .poste ? 'poste-off' :
        'pilote') : st.poste ? 'poste-off' : 'pilote';
      if (ui.ch === 'poste' && !st.poste) {
        st.poste = true;
        if (!mount.signal.aborted) await saveStore(c, st);
      }
      if (ui.ch === 'pilote' && st.poste && r.reason === 'no-organisation') {
        st.poste = false;
        if (!mount.signal.aborted) await saveStore(c, st);
      }
      if (ui.ch === 'old') ui.note = {
        kind: 'warn',
        text: t(T.oldLauncher)
      };
      if (ui.ch === 'poste-off') ui.note = {
        kind: 'warn',
        text: t(T.offPost)
      };
      // « Envoyer » n'est dessiné que si un dépôt de données peut recevoir : le poste du développeur (son lanceur répond), ou celui d'un pilote avec un dépôt.
      // « Ouvrir un ticket GitHub » et « Copier le signalement » sont là partout, avec ou sans dépôt
      ui.repo = ui.ch !== 'pilote' || await hasRepo();
      ui.ready = ui.ch !== 'poste'; // la liste est celle de l'appareil : prête ; le poste attend la sienne
      paint();
      if (ui.ch === 'poste') {
        await refreshStates();
        await flush();
        await loadList(); // SOG-0410 : la liste du poste, un appel au montage
        ui.ready = true;
        paint();
        loadPilots(r.refs || []).catch(() => {});
      } else if (ui.ch === 'pilote') {
        await queueLeft();
        await flush();
        paint();
      }
    };
    /** Ce que l'appareil garde, « non envoyé » : renvoyé quand le canal répond. */
    // SOG-0335 : un appui sur « Envoyer » fait UN signalement. Le même texte (sorte, titre, texte) dans la minute n'en fait pas un second, et ce qui attend « non envoyé » en plusieurs
    // exemplaires identiques ne part qu'une fois
    const sigOf = r => [r.kind, r.title, r.text].join('\u0001'),
      DUP_MS = 60000;
    const isDup = r => {
      const k = sigOf(r);
      return (ui.lastSent && ui.lastSent.sig === k && Date.now() - ui.lastSent.at < DUP_MS) || st.unsent.some(u => sigOf(u) === k &&
        Date.now() - Date.parse(u.at) < DUP_MS);
    };
    const flush = async () => {
      if (!st.unsent.length || (ui.ch !== 'poste' && ui.ch !== 'pilote')) return;
      const seen = new Set();
      st.unsent = st.unsent.filter(u => {
        const k = `${u.via}|${sigOf(u)}`;
        return seen.has(k) ? false : (seen.add(k), true);
      });
      const keep = [];
      for (const u of st.unsent) {
        const ok = ui.ch === 'poste' ? u.via === 'poste' && await sendPost(u) : u.via === 'pilote' && await sendPilot(u);
        if (!ok) keep.push(u);
      }
      st.unsent = keep;
      if (!mount.signal.aborted) await saveStore(c, st);
    };
    const sendPost = async (r, files = []) => {
      const images = [];
      for (const f of files) images.push({
        data: await readFile(f)
      });
      const res = await call('ajouter', {
        kind: r.kind,
        title: r.title,
        text: r.text,
        screen: r.screen,
        ...(r.ctx ? {
          ctx: r.ctx
        } : {}),
        ...(images.length ? {
          images
        } : {})
      });
      if (res.ok && SG_ID.test(res.id)) {
        st.mine.unshift({
          id: res.id,
          kind: r.kind,
          title: r.title,
          text: r.text,
          screen: r.screen,
          at: AT.test(res.at) ? res.at : now(),
          via: 'poste',
          state: 'written'
        });
        st.mine = st.mine.slice(0, MINE_MAX);
        await saveStore(c, st);
        if (ui.src === 'poste') await loadList(); // la liste du poste suit : le signalement écrit y entre
        return res.id;
      }
      ui.refusal = res;
      return false;
    };
    const sendPilot = async (r, photos = []) => {
      const tri = c.trigram?.() || '';
      if (!TRI.test(tri)) {
        ui.refusal = {
          reason: 'no-tri'
        };
        return false;
      }
      const id = SG_ID.test(r.id) ? r.id : rid(),
        at = AT.test(r.at) ? r.at : now();
      try {
        const SI = photos.length ? await import(new URL('frame/lib/signal_image.js', c.root).href) : null;
        // les photos d'abord (un document chacune, à côté du signalement), le signalement ensuite : il ne dit « n photos » qu'une fois celles-ci écrites
        for (let k = 0; k < photos.length && k < MAX_SHOTS; k++) {
          const doc = {
            schema: SI.SCHEMA,
            id,
            n: k + 1,
            b64: SI.toB64(photos[k].bytes)
          };
          if (!SI.checkDoc(doc, {
              id,
              n: k + 1
            }).ok) throw new Error('photo');
          await c.data.put(`pilot/${tri}/signalements/${id}/${k + 1}.json`, doc);
        }
        await c.data.put(`pilot/${tri}/signalements/${id}.json`, reportDoc(r, id, at, photos.length));
      } catch (e) {
        keepRefusal(e, id);
        ui.refusal = {
          reason: 'no-write'
        };
        return false;
      }
      st.mine.unshift({
        id,
        kind: r.kind,
        title: r.title,
        text: r.text,
        screen: r.screen,
        at,
        via: 'pilote'
      });
      st.mine = st.mine.slice(0, MINE_MAX);
      await saveStore(c, st);
      await queueLeft();
      return id;
    };
    const submit = async () => {
      if (!ui.repo || ui.sending || SENDING || mount.signal.aborted) return;
      clearTimeout(saveTimer); // le brouillon en attente ne se réécrit pas après l'envoi (il serait celui qui vient de partir)
      saveTimer = 0;
      dirty = false;
      const d = withId(draft());
      const r = reportOf({
        ...d,
        screen: screenNow(),
        ...($('[data-wc]').checked ? {
          ctx: ctxNow()
        } : {})
      });
      if (!r) return;
      if (isDup(r)) {
        ui.note = {
          kind: 'warn',
          text: t(T.duplicate)
        };
        paint();
        return;
      }
      r.id = d.id; // l'identifiant fixé à la saisie : une reprise réécrit le même fichier
      ui.sending = true;
      SENDING = true;
      ui.refusal = null;
      ui.lastSent = {
        sig: sigOf(r),
        at: Date.now()
      };
      paint();
      let id = false;
      try {
        if (ui.ch === 'poste') id = await sendPost(r, ui.shots);
        else if (ui.ch === 'pilote') id = await sendPilot(r, ui.pshots);
        else if (ui.ch === 'poste-off') ui.refusal = {
          offline: true
        };
      } finally {
        // le verrou se rend toujours, même si une lecture de capture ou une écriture lève (Sécurisation : sinon « Envoyer » resterait mort jusqu'au rechargement)
        ui.sending = false;
        SENDING = false;
      }
      if (!id && !ui.refusal?.offline && ui.ch !== 'poste-off' && ui.refusal?.reason !== 'no-write') ui.lastSent =
        null; // refusé net : le même texte peut être renvoyé
      if (id) {
        ui.note = {
          kind: 'ok',
          text: t(ui.ch === 'pilote' ? T.sentPilot : T.sentPost, {
            id,
            path: `pilot/${c.trigram?.() || ''}/signalements/${id}.json`
          }) + (ui.ch === 'pilote' && ui.pshots.length ? t(T.photoSent, {
            n: ui.pshots.length
          }) : '')
        };
        st.draft = {
          kind: d.kind,
          title: '',
          text: '',
          id: '' // le signalement suivant aura le sien
        };
        $('[data-title]').value = '';
        $('[data-text]').value = '';
        ui.shots = [];
        ui.pshots = [];
        $('[data-shots]').value = '';
        fitText();
        await saveStore(c, st);
        c.notify?.(ui.note.text, 'ok');
      } else {
        const why = ui.refusal?.reason,
          keepUnsent = async via => {
            st.unsent.unshift({
              ...r,
              id: SG_ID.test(r.id) ? r.id : rid(), // le même identifiant : sa reprise réécrira le même fichier
              at: now(),
              via
            });
            st.draft = {
              kind: d.kind,
              title: '',
              text: '',
              id: ''
            };
            $('[data-title]').value = '';
            $('[data-text]').value = '';
            fitText();
            await saveStore(c, st);
          };
        if (ui.ch === 'poste-off' || (ui.ch === 'poste' && ui.refusal?.offline)) {
          await keepUnsent('poste'); // le lanceur ne répond pas : le texte reste sur l'appareil, « non envoyé »
          ui.note = {
            kind: 'warn',
            text: t(T.offPost)
          };
        } else if (ui.refusal?.old) ui.note = {
          kind: 'warn',
          text: t(T.oldLauncher)
        };
        else if (why === 'no-tri') ui.note = {
          kind: 'warn',
          text: t(T.noTri)
        };
        else if (why === 'no-write') {
          await keepUnsent('pilote');
          ui.note = {
            kind: 'warn',
            text: t(T.noWrite)
          };
        } else ui.note = {
          kind: 'warn',
          text: t(Object.hasOwn(T.refused, why) ? T.refused[why] : T.refused.failed)
        };
        c.notify?.(ui.note.text, 'warn');
      }
      paint();
    };
    const take = async key => {
      const [folder, id] = key.split('/');
      const it = ui.pilots?.items.find(i => i.folder === folder && i.id === id);
      if (!it?.report || it.taken || ui.busy) return;
      ui.busy = true;
      const res = await call('ajouter', {
        ...it.report,
        ...(it.images?.length ? {
          images: it.images.map(m => ({
            data: m.b64
          }))
        } : {}),
        origin: {
          folder,
          ref: id
        }
      });
      ui.busy = false;
      if (res.ok || res.reason === 'already') {
        it.taken = true;
        if (res.ok && SG_ID.test(res.id)) await refreshStates();
      } else {
        ui.note = {
          kind: 'warn',
          text: t(Object.hasOwn(T.refused, res.reason) ? T.refused[res.reason] : T.refused.failed)
        };
        c.notify?.(ui.note.text, 'warn');
      }
      paint();
    };
    /** La règle d'UNE capture du poste, celle du fichier choisi ET de l'image collée : png, jpeg ou webp, de 1 octet à 1,5 Mio ; le lanceur la contrôle encore sur les octets. */
    const shotOk = f => /^image\/(png|jpeg|webp)$/.test(f.type) && f.size <= SHOT_MAX && f.size >= 1;
    let pasteChain = Promise.resolve();
    /** SOG-0693 (Sécurisation) : l'en-tête de TOUTE capture du poste, collée ou choisie, de 1,5 Mio ou moins comprise, est lu (sniff, dimensions) AVANT la vignette (un <img> décode) et avant l'envoi : une petite image
     *  peut annoncer des centaines de millions de points et geler l'onglet. 'ok', 'large' (plus de 8 000 points d'un côté ou 40 millions : les bornes du lanceur) ou 'unreadable' (un en-tête qu'on ne sait pas lire). */
    const measureShot = async f => {
      const SI = await import(new URL('frame/lib/signal_image.js', c.root).href),
        head = new Uint8Array(await f.slice(0, 524288).arrayBuffer()),
        kind = SI.sniff(head),
        dim = kind && SI.dims(head, kind);
      if (!dim || !(dim.w > 0 && dim.h > 0)) return 'unreadable';
      return dim.w > SHOT_SIDE || dim.h > SHOT_SIDE || dim.w * dim.h > SHOT_PIXELS ? 'large' : 'ok';
    };
    const refuseLarge = name => {
      ui.note = {
        kind: 'warn',
        text: t(T.shotTooLarge, {
          name
        })
      };
      paint();
    };
    const nextPasted = () => t(T.shotPasted, {
      n: shotList().filter(f => pastedFiles.has(f)).length + 1
    });
    /** SOG-0856 : une capture au-delà de la troisième n'est jamais avalée en silence : une notification flottante, la même au poste et chez le pilote. */
    const fourth = () => void c.notify?.(t(ui.repo === false ? T.ghPhotoMax : T.shotsMax), 'warn');
    const refuseShot = name => {
      ui.note = {
        kind: 'warn',
        text: t(T.shotsBad, {
          name
        })
      };
      paint();
    };
    /** SOG-0693 : une capture COLLÉE (Ctrl+V ou Maj+Inser : le même événement) rejoint ui.shots, MÊME liste et mêmes bornes que le fichier choisi (trois au plus, mêmes refus, même verbe à l'envoi). Plus
     *  lourde que 1,5 Mio (une capture de bureau entier, de 4K), elle est ré-encodée en JPEG (côté 2 560 px au plus) au lieu d'être refusée ; l'écran le dit. Celle qui tient reste telle quelle. */
    const addPasted = async blob => {
      let f = blob;
      const ext = (/^image\/(png|jpeg|webp)$/.exec(blob.type) || [])[1];
      if (ui.shots.length >= MAX_SHOTS) return void fourth();
      // la borne de dimensions AVANT tout décodage (vignette comprise) : lue sur l'en-tête, pour toute capture collée, lourde ou non
      const size = await measureShot(blob);
      if (size === 'unreadable') return void refuseShot(nextPasted() + extOf(blob));
      if (size === 'large') return void refuseLarge(nextPasted() + extOf(blob));
      if (ext && blob.size > SHOT_MAX && blob.size <= 30e6) {
        const SI = await import(new URL('frame/lib/signal_image.js', c.root).href);
        ui.reducing = true;
        paint();
        const r = await SI.reduce(blob, globalThis, {
          bytes: SHOT_MAX,
          sides: [2560, 1920, 1600, 1280],
          qualities: [0.9, 0.8, 0.65, 0.5]
        }).catch(() => ({
          why: 'unreadable'
        }));
        ui.reducing = false;
        if (r.why) return void refuseShot(nextPasted() + extOf(blob));
        f = new File([r.bytes], 'x.jpg', {
          type: 'image/jpeg'
        });
        ui.note = {
          kind: 'ok',
          text: t(T.shotShrunk, {
            from: (blob.size / 1048576).toFixed(1),
            to: Math.round(r.bytes.length / 1024)
          })
        };
      } else ui.note = '';
      if (!ext || !shotOk(f)) return void refuseShot(nextPasted() + extOf(f));
      const kept = new File([f], `pasted${extOf(f)}`, {
        type: f.type
      });
      pastedFiles.add(kept);
      ui.shots = ui.shots.concat(kept);
      paint();
    };
    /** Un collage dans la fenêtre : seule une IMAGE SEULE au presse-papiers compte (un collage qui porte aussi du texte est un collage de texte, laissé au champ) ; au poste (la liste des captures du lanceur) ET chez le pilote (SOG-0856 : la photo réduite sur l'appareil, comme un fichier choisi) ; rien tant que le lanceur n'a pas répondu ou qu'il est muet. */
    const onPaste = e => {
      if (ui.ch !== 'poste' && ui.ch !== 'pilote')
        return; // sans dépôt (le ticket GitHub) le canal est « pilote » : une image collée y est la photo du ticket (SOG-0968)
      const items = [...(e.clipboardData?.items || [])];
      if (!items.length || items.some(i => i.kind === 'string')) return;
      const imgs = items.filter(i => i.kind === 'file' && /^image\//.test(i.type)).map(i => i.getAsFile()).filter(Boolean);
      if (!imgs.length) return;
      e.preventDefault();
      pasteChain = pasteChain.then(async () => {
        if (ui.ch === 'pilote') return void await addPhotos(imgs, true);
        for (const b of imgs) await addPasted(b);
      }).catch(() => {
        ui.reducing = false;
      });
    };
    /** Les photos d'un appareil sans lanceur, collées ou choisies (SOG-0856 : la liste AJOUTE, trois au plus, une quatrième est dite) : chacune est RÉDUITE ici (canvas : l'EXIF part avec) avant tout ;
     *  une photo illisible ou trop lourde même réduite est dite, nommée, et les autres restent. */
    const addPhotos = async (blobs, pasted) => {
      ui.note = '';
      const solo = ui.repo ===
        false, // le ticket GitHub : UNE photo ; une image COLLÉE remplace celle qui est là, un fichier choisi à sa place est refusé (SOG-0968)
        room = solo && pasted ? 1 : Math.max(0, (solo ? 1 : MAX_SHOTS) - ui.pshots.length),
        take = blobs.slice(0, room);
      if (blobs.length > take.length) fourth();
      if (!take.length) return void paint();
      ui.reducing = true;
      paint();
      const SI = await import(new URL('frame/lib/signal_image.js', c.root).href);
      for (const f of take) {
        const shown = pasted ? (solo ? t(T.shotPasted, {
          n: 1
        }) : nextPasted()) + extOf(f) : text(f.name, 60);
        if (!/^image\//.test(f.type) || f.size > 30e6 || f.size < 1) {
          ui.note = {
            kind: 'warn',
            text: t(solo ? T.ghPhotoBad : T.photoBad, {
              name: shown
            })
          };
          continue;
        }
        const r = await SI.reduce(f).catch(e => ({
          why: 'unreadable',
          detail: String(e?.name || 'error').slice(0, 40)
        }));
        if (r.why) {
          // LAQUELLE des deux causes, et avec quoi : illisible (l'erreur du navigateur) ou trop lourde (le poids atteint au mieux)
          ui.note = {
            kind: 'warn',
            text: r.why === 'too-large' ? t(T.photoTooLarge, {
              name: shown
            }) : r.why === 'too-big' ? t(T.photoHeavy, {
              name: shown,
              kb: Math.round(r.bytes / 1024)
            }) : t(T.photoUnreadable, {
              name: shown,
              why: r.detail || '?'
            })
          };
          continue;
        }
        const item = {
          name: shown,
          bytes: r.bytes,
          type: r.type,
          mime: `image/${r.type}`,
          w: r.w,
          h: r.h
        };
        if (pasted) pastedFiles.add(item);
        if (solo) { // le presse-papiers n'écrit que du PNG : converti ICI, pas au clic (le geste ne doit attendre rien)
          item.png = await SI.toPng(r.bytes, r.type).catch(() => null);
          ui.pshots = [item];
        } else ui.pshots.push(item);
        paint();
      }
      ui.reducing = false;
      paint();
    };
    // SOG-0409 : la frappe ne touche que la mémoire (le brouillon, les compteurs, la hauteur du champ à la cadence de l'image) ; le brouillon s'écrit 800 ms après la dernière frappe, au départ
    // de l'écran (nouveau montage), au passage en arrière-plan et à l'envoi — avant, chaque signe écrivait device/signaler.json, ce qui relançait tout le chargement de l'appareil
    on('input', e => {
      if (e.target.matches('[data-title],[data-text]')) {
        fitSoon();
        st.draft = withId(draft());
        paintTyping();
        queueDraft();
      } else if (e.target.matches(
          '[data-q]'
        )) { // SOG-0410 : la recherche part 300 ms après la dernière frappe dans SON champ ; le formulaire n'en déclenche aucune
        clearTimeout(qTimer);
        qTimer = setTimeout(runSearch, Q_MS);
      }
    });
    on('change', e => {
      if (e.target.matches('input[name="sg-kind"]')) {
        st.draft = withId(draft());
        saveStore(c, st);
      } else if (e.target.matches('[data-shots]')) {
        const files = [...e.target.files];
        if (ui.ch !== 'poste' && ui.ch !==
          'pilote') { // le bloc est éteint (lanceur muet ou trop ancien, ou pas encore vérifié) : rien n'est pris
          e.target.value = '';
          return;
        }
        if (ui.ch === 'pilote') {
          e.target.value = ''; // le sélecteur repart vide : la liste AJOUTE (SOG-0856)
          pasteChain = pasteChain.then(() => addPhotos(files, false)).catch(() => {
            ui.reducing = false;
            paint();
          });
          return;
        }
        // SOG-0693 : le choix AJOUTE à la liste (une capture collée n'est jamais perdue en silence), trois au plus ; le premier refusé ou en trop est nommé ; l'en-tête de chaque fichier est mesuré avant la vignette
        e.target.value = '';
        pasteChain = pasteChain.then(async () => {
          const room = MAX_SHOTS - ui.shots.length,
            take = [];
          let refused = null,
            excess = 0;
          for (const f of files) {
            if (take.length >= room) { // une capture de trop : dite à part, jamais avalée (SOG-0856)
              excess++;
              continue;
            }
            const why = !shotOk(f) ? 'bad' : await measureShot(f);
            if (why === 'ok') take.push(f);
            else refused ??= {
              why,
              name: text(f.name, 60)
            };
          }
          ui.shots = ui.shots.concat(take);
          if (excess) fourth();
          if (refused === null) ui.note = '';
          else if (refused.why === 'large') return void refuseLarge(refused.name);
          else ui.note = {
            kind: 'warn',
            text: t(T.shotsBad, {
              name: refused.name
            })
          };
          paint();
        }).catch(() => {});
      } else if (e.target.matches('[data-wc]')) $('[data-wtext]').style.opacity = e.target.checked ? '' : '.4';
    });
    // les lignes notées toutes seules d'un ticket GitHub : module, écran, version (avec le commit), langue, largeur, date — rien d'autre
    const ghModule = () => {
      const scr = screenNow();
      return c.fromLabel?.(seedScreen || undefined) || (scr === 'other' ? t(T.screenOther) : scr);
    };
    const ghNoted = () => {
      const scr = screenNow(),
        k = ctxNow(),
        line = (key, v) => t(key, {
          v
        });
      return [line(T.ghModule, ghModule()), line(T.ghScreen, scr === 'other' ? t(T.screenOther) : `${c.app}#${scr}`),
        ...(k.version ? [line(T.ghVersion, k.version)] : []), line(T.ghLang, k.lang), line(T.ghWidth, innerWidth), line(T.ghDate,
          `${now().slice(0, 10)} UTC`)
      ];
    };
    // le ticket en clair : le titre fait de la première ligne du texte (60 signes au plus), le texte, puis les lignes notées si la case les joint
    const ghText = () => {
      const body = draft().text.trim(),
        first = [...body.split('\n')[0].trim()].slice(0, 60).join('');
      // le ticket : « [<SORTE>] <module> — <titre> » (la sorte choisie, jamais « BUG » pour une demande ; le dépôt est déjà celui de la suite) ; le texte copié hors du circuit suivi garde le repère : « [<SORTE>][SOG-VIRTUAL] … »
      const kind = `[${draft().kind.toUpperCase()}]`,
        rest = `${ghModule()} — ${first}`;
      return {
        title: `${kind} ${rest}`,
        copyTitle: `${kind}[SOG-VIRTUAL] ${rest}`,
        body: $('[data-wc]').checked ? `${body}\n\n---\n${ghNoted().join('\n')}` : body
      };
    };
    const ghCopy = async text => {
      try {
        await navigator.clipboard.writeText(text);
        c.notify?.(t(T.ghCopied), 'ok');
      } catch {
        c.notify?.(t(T.ghNoCopy), 'warn');
      }
    };
    /** SOG-0968 : le presse-papiers peut-il recevoir une image ? Un contexte sûr (https, localhost : pas un téléphone appairé en http), une écriture d'image, le PNG admis. Connu AVANT le geste. */
    const canCopyImage = () => !!(isSecureContext && navigator.clipboard?.write && typeof ClipboardItem !== 'undefined' && ClipboardItem
      .supports?.('image/png') !== false);
    /** La photo du ticket au presse-papiers, dans le même geste que l'ouverture de la page ; la ligne dit « copiée » quand l'écriture a réussi, sinon le second texte (et la notification). */
    const copyPhoto = item => {
      const done = ok => {
        ui.ghPhoto = {
          item,
          ok
        };
        if (!ok) c.notify?.(t(T.ghPhotoNot), 'warn');
        paint();
      };
      try {
        navigator.clipboard.write([new ClipboardItem({
          'image/png': item.png
        })]).then(() => done(true), () => done(false));
      } catch {
        done(false);
      }
    };
    // l’adresse est une constante : seuls le titre et le texte du pilote y entrent, encodés ; trop longue, le texte passe par le presse-papiers
    const ghOpen = () => {
      const {
        title,
        body
      } = ghText(), url = b => `${GH_NEW}?title=${encodeURIComponent(title)}&body=${encodeURIComponent(b)}`;
      let to = url(body);
      const photo = ui.repo === false && canCopyImage() ? ui.pshots[0] : null;
      if (to.length > GH_MAX) { // le texte prend le presse-papiers : la photo n'y tient pas en même temps, elle se joint à la main
        ghCopy(`${title}\n\n${body}`);
        to = url(t(T.ghPaste));
        if (photo?.png) {
          ui.ghPhoto = {
            item: photo,
            ok: false
          };
          c.notify?.(t(T.ghPhotoNot), 'warn');
          paint();
        }
      } else if (photo?.png) copyPhoto(photo);
      window.open(to, '_blank', 'noopener,noreferrer');
    };
    on('click', e => {
      if (e.target.closest('[data-gh-open]')) ghOpen();
      else if (e.target.closest('[data-gh-copy]')) {
        const {
          copyTitle,
          body
        } = ghText();
        ghCopy(`${copyTitle}\n\n${body}`);
      }
    });
    on('submit', e => {
      e.preventDefault();
      submit();
    });
    on('click', e => {
      const big = e.target.closest('[data-big]');
      if (big) return showBig(c, t, big, mount.signal);
      if (e.target.closest('[data-shotspick]')) $('[data-shots]').click();
      const rmShot = e.target.closest('[data-shot-rm]');
      if (rmShot && (ui.ch === 'poste' || ui.ch ===
          'pilote'
        )) { // SOG-0693, SOG-0856 : une capture jointe se retire avant l'envoi, au poste et chez le pilote ; le sélecteur de fichiers repart vide (il en garderait la liste)
        const gone = Number(rmShot.dataset.shotRm);
        if (ui.ch === 'pilote') ui.pshots = ui.pshots.filter((_, i) => i !== gone);
        else ui.shots = ui.shots.filter((_, i) => i !== gone);
        $('[data-shots]').value = '';
        ui.note = '';
        paint();
        return;
      }
      const b = e.target.closest('[data-take]');
      if (b) take(b.dataset.take);
      const more = e.target.closest('[data-more]');
      if (more && GROUPS.concat('found', 'cards', 'mine').includes(more.dataset
          .more)) { // « Voir les n suivants » : sept lignes de plus, ici seulement
        const g = more.dataset.more,
          was = ui.more[g] || PAGE;
        ui.more[g] = was + PAGE;
        paintList();
        $(`[data-grp="${g}"] .f-sg-rows > li:nth-child(${was + 1}) a`)?.focus();
      }
      if (e.target.closest('a[data-sig]')) FROM_LIST =
        true; // la fiche s'ouvre par son adresse (#signaler?sig=…) : « ← Mes signalements » reviendra en arrière
    });
    mount.signal.addEventListener('abort', () => {
      clearTimeout(qTimer);
      clearTimeout(lateTimer);
      sweepThumbs(true);
    });
    document.addEventListener('visibilitychange', () => document.visibilityState === 'hidden' && void flushDraft(), {
      signal: mount.signal
    });
    document.addEventListener('paste', onPaste, {
      signal: mount.signal
    });
    addEventListener('pagehide', () => void flushDraft(), {
      signal: mount.signal
    });
    fitText();
    paint();
    // la ligne « brouillon en cours » est une notification flottante : sous le formulaire elle serait hors de l'écran d'un téléphone (capture à 390 du 9 décembre)
    if (seedNote) c.notify?.(seedNote, 'ok');
    rmOf(c).then(rm => { // roadmap.json : les fiches liées et la table `reports` ; la liste est redessinée seulement si elle change
      ui.rm = rm;
      paintList();
    });
    // un minuteur d'AFFICHAGE, pas de rattrapage : la ligne de la vérification du lanceur ne vient qu'après une seconde (elle ne doit pas clignoter pour une réponse rapide) ; une réponse l'a déjà rendu inutile
    lateTimer = setTimeout(() => {
      if (ui.ch !== null) return;
      ui.late = true;
      paintTyping();
    }, 1000);
    check();
  }
  /** La fiche d'un signalement (#signaler?sig=SIG-…, SOG-0410), dans le même écran : sorte, état, titre, contexte noté, texte, captures (leurs noms), fiche liée et réponse ;
   *  sur le poste (verbe signalement/detail), la priorité (deux rangées de trois boutons, signalement/noter) et les commentaires (signalement/commenter). Un pilote : ce que
   *  l'appareil garde, et la table `reports` de roadmap.json. Le brouillon du formulaire n'est pas touché. Tout texte d'un signalement est une donnée : échappé, isolé (<bdi>), jamais un lien. */
  async function sheet(view, c, sig, mount, again = false) {
    const {
      t
    } = c;
    const K = tools(c);
    LAST_SIG = sig;
    if (!again) view.innerHTML = `<p class="f-sg-backp"><a href="#signaler" class="f-sg-back" data-back>${esc(t(T.back))}</a></p><div data-sheet="${esc(sig)}" aria-busy="true"><p class="f-muted" data-reading>${esc(t(T.reading))}</p></div>`;
    const $ = s => view.querySelector(s);
    // SOG-0871 : la fiche se redessine après un geste (annuler, rétablir) : les écouteurs de la précédente tombent avec elle, jamais deux sur le même toucher
    view._sgGate?.abort();
    const gate = view._sgGate = new AbortController();
    mount.signal.addEventListener('abort', () => gate.abort(), {
      once: true
    });
    const on = (type, fn) => view.addEventListener(type, fn, {
      signal: gate.signal
    });
    on('click', e => {
      const big = e.target.closest(
        '[data-big]'); // SOG-0950 : une photo de la fiche s'ouvre en grand comme celles de la liste des pilotes
      if (big) return showBig(c, t, big, mount.signal);
      // ouverte depuis la liste : le retour est celui du navigateur (la liste revient telle qu'elle était, sa ligne au focus) ; sinon l'adresse de la liste
      if (e.target.closest('[data-back]') && FROM_LIST && history.length > 1) {
        e.preventDefault();
        FROM_LIST = false;
        history.back();
      }
    });
    const [rm, r] = await Promise.all([rmOf(c), K.launcher() ? K.call('detail', {
      id: sig
    }) : {
      offline: true
    }]);
    if (mount.signal.aborted) return;
    let it = r.ok ? detailOf(r.item) : null;
    const poste = !!it && it.id === sig,
      tri = c.trigram?.() || '';
    let ev = null, // l'événement du signalement (SOG-0871), quand cet appareil peut en écrire un
      own = false; // un signalement de CET appareil envoyé au dépôt par le pilote (pas celui d'un autre, pas un « non envoyé »)
    let sentHere = false; // SOG-0950 : le même, pour lire ses photos : envoyé par ce pilote, dont le dossier est celui de cet appareil
    if (poste) {
      // un signalement né ici (ou repris du dossier de CE trigramme) : son événement dit « annulé » et porte les commentaires que l'appareil de l'auteur y a écrits
      if (tri === EVT_TRI && (!it.folder || it.folder === tri)) ev = await evtRead(c, tri, sig);
      if (mount.signal.aborted) return;
      if (ev?.ok && !ev.absent) it.cancelled = ev.cancelled;
      if (ev?.ok) it.comments = [...it.comments, ...ev.comments].sort((a, b) => a.at < b.at ? -1 : a.at > b.at ? 1 : 0);
      it.pill = K.pillOf(it, rm); // `it.cancelled` : « Annulé » sauf si la fiche est faite ou refusée
    } else {
      it = null;
      const st = await readStore(c);
      if (mount.signal.aborted) return;
      const u = st.unsent.find(x => x.id === sig),
        m = u ? {
          ...u,
          unsent: true
        } : st.mine.find(x => x.id === sig),
        rep = rm.reports[sig];
      own = tri === EVT_TRI && !!m && !m.unsent && m.via === 'pilote';
      sentHere = !!m && !m.unsent && m.via === 'pilote' && TRI.test(tri);
      if (own) {
        ev = await evtRead(c, tri, sig);
        if (mount.signal.aborted) return;
        // l'événement est la vérité : l'entrée de l'appareil la suit (un autre appareil du même auteur a pu annuler)
        if (ev.ok && !ev.absent && !!m.cancelled !== ev.cancelled) {
          if (ev.cancelled) m.cancelled = true;
          else delete m.cancelled;
          await saveStore(c, st);
        }
      }
      if (m) it = {
        id: sig,
        kind: m.kind,
        title: m.title,
        text: m.text || '',
        screen: m.screen && m.screen !== 'other' ? m.screen : '',
        at: m.at,
        ctx: ctxOf(m.ctx),
        folder: '',
        images: [],
        comments: ev?.ok ? ev.comments : [],
        fiche: rep?.fiche || '',
        answer: rep?.answer || '',
        refused: rep?.refused === true,
        pill: m.cancelled ? K.pillOf({
          ...rep,
          cancelled: true
        }, rm) : rep ? K.pillOf(rep, rm) : m.unsent ? K.unsentPill(m.via) : {
          k: '',
          w: K.stateLine(m)
        }
      };
    }
    // SOG-0950 : les photos envoyées avec CE signalement (le dossier de cet appareil) : le document du signalement dit combien (`shots`), puis chacune est relue aux mêmes
    // contrôles qu'à l'écriture ; lues une fois par montage de la fiche (un geste qui la redessine ne les relit pas), leurs adresses rendues quand l'écran est quitté
    if (!poste && it && sentHere) {
      // la lecture est une promesse gardée avec l'état : un second dessin pendant qu'elle court l'attend au lieu de voir un état vide
      let ph = view._sgPhotos?.mount === mount && view._sgPhotos.sig === sig ? view._sgPhotos : null;
      if (!ph) {
        const urls = new Set();
        mount.signal.addEventListener('abort', () => urls.forEach(u => URL.revokeObjectURL(u)), {
          once: true
        });
        ph = view._sgPhotos = {
          mount,
          sig,
          read: (async () => {
            const doc = await readDoc(c, `pilot/${tri}/signalements/${sig}.json`, PILOT_FILE_MAX),
              want = Number.isInteger(doc?.shots) && doc.shots >= 1 && doc.shots <= MAX_SHOTS ? doc.shots : 0;
            // une lecture qui échoue (le module des contrôles ne se charge pas) est dite « illisible », et la promesse gardée n'est jamais rejetée : chaque dessin la rejouerait
            const got = want ? await readPhotos(c, tri, sig, want, b => {
              const u = URL.createObjectURL(b);
              urls.add(u);
              return u;
            }).catch(() => ({
              images: [],
              refused: want
            })) : {
              images: [],
              refused: 0
            };
            if (mount.signal.aborted) urls.forEach(u => URL.revokeObjectURL(u)); // l'écran a été quitté pendant la lecture
            return got;
          })()
        };
      }
      const got = await ph.read;
      if (mount.signal.aborted) return;
      it.photos = got;
    }
    const box = $('[data-sheet]');
    box.removeAttribute('aria-busy');
    if (!it) {
      box.innerHTML = `<p class="f-card" data-unknown>${esc(t(T.unknown))}</p>`;
      return;
    }
    const ctx = it.ctx || {},
      line = [K.when(it.at, true), T.scr[it.screen] && t(T.ctxScreen, {
        s: K.screenName(it.screen)
      }), ctx.size && t(T.size[ctx.size]), ctx.design && t(T.ctxDesign, {
        d: ctx.design
      }), ctx.lang && T.langName[ctx.lang], ctx.version && t(T.ctxVersion, {
        v: ctx.version
      })].filter(Boolean).join(' · ');
    // la fiche liée : trouvée par son SOG-nnnn dans roadmap.json, son titre vient de là (jamais du signalement) ; son adresse est faite de l'identifiant vérifié
    const cd = it.fiche ? rm.cards.get(it.fiche) : null,
      cdState = cd ? cd.state === 'refused' ? t(T.stRefused) : t(T.cst[cd.state] || T.cst.planned) : '',
      fiche = it.fiche || it.answer ? `<section class="f-card f-sg-fiche" data-fiche="${esc(it.fiche)}"${it.pill.k ? ` data-kind="${it.pill.k}"` : ''}><h2>${esc(t(T.linked))}</h2>${it.fiche ? `<p data-ftitle><b>${esc(it.fiche)}</b>${cd ? ` — ${esc(t(cd.title))}` : ''}</p>` : ''}${cdState ? `<p class="f-muted" data-fstate>${esc(cdState)}</p>` : ''}${it.answer ? `<p class="f-sg-ans" data-answer><span class="f-muted">${esc(t(T.answer))}</span> <bdi>${esc(it.answer)}</bdi></p>` : ''}${it.fiche && !noPlan() ? `<p><a class="f-sg-open" href="#roadmap?fiche=${esc(it.fiche)}" data-open-rm>${esc(t(T.openRm))}</a></p>` : ''}</section>` : '';
    // SOG-0871 : les commentaires venus du FICHIER (l'appareil de l'auteur) restent distingués de ceux que l'utilisateur écrit au poste : « depuis le dossier de {tri} »
    const cmLi = cm => `<li data-cm="${esc(cm.id)}"${cm.file ? ' data-file' : ''}><div class="f-muted f-sg-who">${esc(t(T.you))} · ${esc(K.when(cm.at, true))}${cm.file && poste ? ` · ${esc(t(T.pilotsFrom, { tri }))}` : ''}</div><div class="f-sg-body"><bdi>${esc(cm.text)}</bdi></div></li>`;
    const side = !poste ? '' : `<div class="f-sg-side"><section class="f-card f-sg-prio" data-prio><h2>${esc(t(T.prio))}</h2>
      <p class="f-muted f-sg-axis">${esc(t(T.gravL))}</p><div class="f-sg-seg" role="group" aria-label="${esc(t(T.gravA))}">${GRAV.map(g => `<button type="button" class="f-pill" data-grav="${g}" aria-pressed="${it.gravity === g}">${esc(t(T.grav[g]))}</button>`).join('')}</div>
      <p class="f-muted f-sg-axis">${esc(t(T.freqL))}</p><div class="f-sg-seg" role="group" aria-label="${esc(t(T.freqA))}">${FREQ.map(f => `<button type="button" class="f-pill" data-freq="${f}" aria-pressed="${it.frequency === f}">${esc(t(T.freq[f]))}</button>`).join('')}</div>
      <p class="f-sg-gname" data-gname role="status"><b>${esc(t(T.grp[groupOf(it)]))}</b></p></section>
    </div>`;
    // SOG-0871 : « Commentaires » dans la colonne principale, après le texte et la fiche liée, AVANT « Priorité » (le geste rare, « Annuler », viendra en bas)
    // un signalement dont CET appareil écrit l'événement : celui du poste (sans dossier d'un autre) ou du pilote ; UNE condition, `mayEvt`
    const mayEvt = tri === EVT_TRI && (poste ? !it.folder || it.folder === tri : own),
      cms = !poste && !own ? '' : `<section class="f-card f-sg-cms" data-cms><h2>${esc(t(T.comments))} <small class="f-muted" data-cmn>${it.comments.length}</small></h2>${it.comments.length ? '' : `<p class="f-muted" data-cmnone>${esc(t(T.cmNone))}</p>`}<ol class="f-sg-cmlist" data-cmlist>${it.comments.map(cmLi).join('')}</ol>
      <label class="f-field">${esc(t(T.cmAdd))}<textarea data-cm-text rows="3" maxlength="${MAX_CM}" placeholder="${esc(t(T.cmHint, { max: MAX_CM }))}"></textarea><small class="f-muted f-rc-count" data-cmcount hidden></small></label>${poste ? '' : `<p class="f-muted" data-cmread>${esc(t(T.cmRead))}</p>`}
      <div class="f-row"><button type="button" class="primary" data-cmadd disabled>${esc(t(T.add))}</button></div></section>`;
    const off = it.pill.off === true,
      cardOpen = it.pill.k !== 'ok' && it.pill.k !== 'err', // une fiche faite ou refusée : plus d'annulation (Sécurisation, point 6)
      restoreRow = mayEvt && off ? `<div class="f-row" data-restorerow><button type="button" data-restore>${esc(t(T.restoreBtn))}</button></div>` : '',
      cancelRow = mayEvt && !off && cardOpen ? `<div class="f-row f-sg-cancel" data-cancelrow><button type="button" data-cancel>${esc(t(T.cancelBtn))}</button></div>` : '';
    box.innerHTML = `<div class="f-sg-sheet"${poste ? ' data-poste' : ''}${off ? ' data-off' : ''}><div class="f-sg-main"><p class="f-sg-l1">${it.kind ? `<span class="f-sg-tag">${esc(K.kindLabel(it.kind))}</span> ` : ''}${K.badge(it.pill)}</p>${off && it.fiche ? `<p class="f-muted" data-cancelnote>${esc(t(T.cancelNote, { f: it.fiche }))}</p>` : ''}${restoreRow}<h1 tabindex="-1" data-sheet-title><bdi>${esc(it.title)}</bdi></h1>${line ? `<p class="f-muted f-sg-ctx" data-ctx>${esc(line)}</p>` : ''}${it.folder ? `<p class="f-muted" data-folder>${esc(t(T.pilotsFrom, { tri: it.folder }))}</p>` : ''}${it.text ? `<p class="f-sg-body" data-body><bdi>${esc(it.text)}</bdi></p>` : ''}${it.images.length ? `<p class="f-muted" data-imgs>${esc(t(T.images, { names: it.images.join(', ') }))}</p>` : ''}${it.photos ? thumbsHtml(t, it.photos, 'data-photos', 'sheet') : ''}${fiche}${cms}</div>${side}${cancelRow}</div>`;
    $('[data-sheet-title]').focus();
    if (!poste && !mayEvt) return;
    // ---- SOG-0871 : écrire l'événement — relire, ajouter UN événement, revalider le document ENTIER, le remplacer ; jamais sur un fichier illisible, jamais au-delà de 64 événements ; un geste perdu se dit
    let gBusy = false;
    const keepEvtRefusal = x => {
      try {
        window.SogFrame?.writeFailure?.(x, {
          head: 'Geste sur un signalement non enregistré',
          file: `signalements/${sig}.evt.json`
        });
      } catch {
        /* le diagnostic n'est jamais une raison de plus de ne pas écrire */
      }
    };
    /** Rend { state, kept } — l'état RELU après l'écriture et si l'événement y est — ou null (le refus est dit par une notification). */
    const send = async e => {
      if (tri !== EVT_TRI || !c.data?.put) return null; // jamais écrit ailleurs que sous le dossier que la collecte lit
      const cur = await evtRead(c, tri, sig);
      if (!cur.ok) {
        c.notify?.(t(cur.failed ? T.evtFail : T.evtBad),
          'warn'); // un fichier illisible n'est jamais remplacé ; une lecture sans réponse : on ne sait pas, on n'écrit pas
        return null;
      }
      if (cur.events.length >= EVT_MAX) {
        c.notify?.(t(T.evtFull), 'warn'); // le 65e n'est pas écrit
        return null;
      }
      const doc = {
        schema: EVT_SCHEMA,
        id: sig,
        events: [...cur.events, e]
      };
      if (evtBytes(doc) > EVT_FILE_MAX) {
        c.notify?.(t(T.evtBig), 'warn'); // les OCTETS du fichier tel qu'il serait écrit : plus que la collecte ne lira
        return null;
      }
      if (!evtParse(JSON.stringify(doc), sig).ok) {
        c.notify?.(t(T.evtFail), 'warn'); // le document entier passe la MÊME lecture que celle de la collecte, ou rien n'est écrit
        return null;
      }
      try {
        await c.data.put(evtPath(tri, sig), doc);
      } catch (x) {
        keepEvtRefusal(x);
        c.notify?.(t(T.evtFail), 'warn');
        return null;
      }
      const back = await evtRead(c, tri, sig),
        kept = back.ok && back.events.some(x => x.k === e.k && x.at === e.at && x.cid === e.cid);
      if (!kept) c.notify?.(t(T.evtLost),
        'warn'); // deux appareils du même auteur se sont croisés : le dernier gagne, le geste perdu est dit
      return {
        state: back,
        kept
      };
    };
    /** L'entrée de l'appareil suit l'événement : `cancelled` sur celle du pilote, la liste `canc` pour un signalement du poste (en attendant la collecte). */
    const keepCancelled = async on => {
      const s = await readStore(c),
        m = s.mine.find(x => x.id === sig);
      if (m) {
        if (on) m.cancelled = true;
        else delete m.cancelled;
      }
      if (poste) s.canc = on ? [...new Set([...s.canc, sig])].slice(-CANC_MAX) : s.canc.filter(x => x !== sig);
      await saveStore(c, s);
    };
    const gesture = async kind => {
      if (gBusy) return;
      gBusy = true;
      const btns = view.querySelectorAll('[data-cancel],[data-restore]');
      btns.forEach(b => b.disabled = true);
      const res = await send({
        k: kind,
        at: now()
      });
      gBusy = false;
      if (res?.state?.ok) await keepCancelled(res.state.cancelled);
      if (!mount.signal.aborted) {
        if (res?.state?.ok) await sheet(view, c, sig, mount, true);
        else btns.forEach(b => b.disabled = false);
      }
      if (res?.kept) c.notify?.(t(kind === 'cancel' ? T.cancelDone : T.restoreDone), 'ok', {
        key: 'sg-cancel',
        ms: 15000,
        ...(kind === 'cancel' ? {
          action: {
            label: t(T.restoreAct),
            run: () => gesture('restore')
          }
        } : {})
      });
    };
    /** Le commentaire d'un PILOTE : un événement `comment` du fichier (le poste lit les siens par le verbe, plus bas). */
    const pilotComment = async body => {
      const cid = `c${[...crypto.getRandomValues(new Uint8Array(8))].map(b => b.toString(16).padStart(2, '0')).join('')}`,
        e = {
          k: 'comment',
          at: now(),
          cid,
          text: body
        },
        res = await send(e);
      return res?.kept ? {
        ok: true,
        file: true,
        comment: {
          id: `p-${cid}`,
          at: e.at,
          text: multi(body, MAX_CM),
          file: true
        }
      } : {
        ok: false,
        said: true
      };
    };
    // ---- la priorité : la mise à jour se voit tout de suite, le verbe l'écrit ; un refus la remet comme avant et le dit
    let chain = Promise.resolve(),
      cmBusy = false;
    const paintPrio = () => {
      for (const b of view.querySelectorAll('[data-grav],[data-freq]')) {
        const on = String(b.dataset.grav ? it.gravity === b.dataset.grav : it.frequency === b.dataset.freq);
        if (b.getAttribute('aria-pressed') !== on) b.setAttribute('aria-pressed', on);
      }
      const g = t(T.grp[groupOf(it)]),
        n = $('[data-gname] b');
      if (n.textContent !== g) n.textContent = g;
    };
    const setPrio = (axis, val) => {
      if (it[axis] === val) return;
      const before = {
        gravity: it.gravity,
        frequency: it.frequency
      };
      it[axis] = val;
      paintPrio();
      chain = chain.then(async () => {
        const res = await K.call('noter', {
          id: sig,
          [axis]: val
        });
        if (mount.signal.aborted) return;
        if (res.ok) {
          if (GRAV.includes(res.gravity)) it.gravity = res.gravity;
          if (FREQ.includes(res.frequency)) it.frequency = res.frequency;
        } else {
          it.gravity = before.gravity;
          it.frequency = before.frequency;
          c.notify?.(t(T.prioFail), 'warn');
        }
        paintPrio();
      });
    };
    // ---- les commentaires : MAX_CM signes (le compteur du formulaire), « Ajouter » écrit par le verbe ; un refus garde le texte dans le champ
    const paintCm = () => {
      const x = $('[data-cm-text]'),
        n = x.value.length,
        cc = $('[data-cmcount]'),
        ct = t(T.count, {
          n,
          max: MAX_CM
        });
      if (cc.hidden !== n < COUNT_FROM) cc.hidden = n < COUNT_FROM;
      if (cc.textContent !== ct) cc.textContent = ct;
      const off = cmBusy || !x.value.trim(),
        b = $('[data-cmadd]');
      if (b.disabled !== off) b.disabled = off;
    };
    // SOG-0691 : un geste n'est jamais muet — le poste occupé : sa phrase et la demande en attente, qui repart seule ; le lanceur parti : la note du cadre, avec « Réessayer » ; sinon « pas écrit »
    const addCm = async (text, again = false) => {
      const x = $('[data-cm-text]'),
        body = text ?? multi(x.value, MAX_CM);
      if (!body || cmBusy && !again) return;
      cmBusy = true;
      paintCm();
      const res = poste ? await K.call('commenter', {
        id: sig,
        text: body
      }) : await pilotComment(body);
      if (mount.signal.aborted) return;
      cmBusy = false;
      const cm = res.ok ? res.file ? res.comment : commentOf(res.comment) : null;
      if (cm) {
        it.comments.push(cm);
        $('[data-cmlist]').insertAdjacentHTML('beforeend', cmLi(cm));
        $('[data-cmnone]')?.remove();
        $('[data-cmn]').textContent = String(it.comments.length);
        if (multi(x.value, MAX_CM) === body) x.value = '';
      } else if (res.said) {
        /* déjà dit par la notification de l'écriture de l'événement */
      } else if (res.busy) {
        const wait = K.launcher()?.busy;
        if (again) {
          paintCm();
          return res.busy; // encore occupé : la demande reste en attente
        }
        c.notify?.(wait ? wait.text(res.busy, {
          waits: true // le commentaire repart seul (la ligne qui suit)
        }) : t(T.cmFail), 'warn');
        wait?.later(t(T.cmWait), () => addCm(body, true));
      } else if (res.offline && c.needLauncher) c.needLauncher({
        retry: () => void addCm(body)
      });
      else c.notify?.(t(T.cmFail), 'warn');
      paintCm();
    };
    mount.signal.addEventListener('abort', () => K.launcher()?.busy?.cancel(), {
      once: true
    }); // le démontage de la fiche abandonne la demande en attente
    on('input', e => e.target.matches('[data-cm-text]') && paintCm());
    on('click', e => {
      const p = e.target.closest('[data-grav],[data-freq]');
      if (p && GRAV.concat(FREQ).includes(p.dataset.grav || p.dataset.freq)) setPrio(p.dataset.grav ? 'gravity' : 'frequency', p
        .dataset.grav || p.dataset.freq);
      else if (e.target.closest('[data-cmadd]')) addCm();
      else if (e.target.closest('[data-cancel]')) gesture('cancel');
      else if (e.target.closest('[data-restore]')) gesture('restore');
    });
  }
  let FLUSHING = false;
  /** SOG-0717 : un signalement « non envoyé » (par le dépôt des données, un pilote) repart SANS ouvrir Signaler : le cadre l'appelle au retour de l'appli au premier plan et après une synchronisation réussie
   *  (la note du geste dit qu'il part « avec le prochain envoi réussi » : cela devient vrai). Rend le nombre parti. Un envoi en cours, un écran qui n'a pas de trigramme : rien. Ceux du poste (lanceur) attendent
   *  l'ouverture de l'écran, comme avant. */
  async function flushUnsent(c, lineOnly = false) {
    const tri = c?.trigram?.() || '';
    if (lineOnly || FLUSHING || SENDING || !TRI.test(tri) || !c.data) return void unsentLine(c, (await readStore(c)).unsent) || 0;
    FLUSHING = true;
    try {
      const st = await readStore(c),
        left = [];
      unsentLine(c, st.unsent);
      let sent = 0;
      for (const u of st.unsent) {
        if (u.via !== 'pilote') {
          left.push(u);
          continue;
        }
        const id = SG_ID.test(u.id) ? u.id : rid(),
          at = AT.test(u.at) ? u.at : now();
        try {
          await c.data.put(`pilot/${tri}/signalements/${id}.json`, reportDoc(u, id, at));
        } catch (e) {
          keepRefusal(e, id);
          left.push(u);
          continue;
        }
        st.mine.unshift({
          id,
          kind: u.kind,
          title: u.title,
          text: u.text,
          screen: u.screen,
          at,
          via: 'pilote'
        });
        sent++;
      }
      if (sent) {
        st.unsent = left;
        st.mine = st.mine.slice(0, MINE_MAX);
        await saveStore(c, st);
      }
      return sent;
    } catch {
      return 0;
    } finally {
      FLUSHING = false;
    }
  }
  window.SogSignaler = {
    screen,
    flushUnsent,
    T
  };
})();
