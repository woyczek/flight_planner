(() => {
  'use strict';
  // V3 — pages d'administration (carte « Administration » des réglages, niveau Complet ; frame/settings/SPEC.md § 6) :
  // une liste déclarée, sans dépendance à aucun module ; la carte montre UN BOUTON par entrée (règle 18 de
  // docs/technique/V3_SPECIFICATION.md § 7.1), rien de l'administrateur n'est sur les autres cartes. Chaque entrée :
  // { id, href (adresse de l'appli « #… », ou chemin relatif à la racine de la suite ; app : l'application du cadre qui a la page d'une adresse « #… » (le bouton ouvre alors cette application depuis une autre) ; same : ouvert dans le même onglet,
  // pour une autre application du cadre « frame/?app=… »), act (action de la carte, au lieu
  // d'une adresse), panel (le bouton déplie un volet de la carte, écrit par settings.js : edge, addPilot, remote, keys), primary
  // (bouton d'une page de réglage de l'administrateur), where (app : partout ; bench : un banc ou une démonstration, bouton
  // actif seulement sur un poste avec lanceur ; v2 : page V2 du poste, montrée seulement si un lanceur sert la page ;
  // launcher : réglage du lanceur de ce poste, montré seulement si un lanceur sert la page), poste (true : la route du lanceur de cette ligne est du poste seulement ; sur un appareil appairé la ligne est dessinée,
  // éteinte, avec sa raison écrite une fois contre elle (la phrase du cadre, busy.js stLan) : un seul mécanisme, lu au dessin par adminCard), title,
  // text, copyLink (sous le lien : l'adresse absolue de la page et « Copier le lien ») } — textes en quatre langues [fr, en, de, es].
  window.SogAdminLinks = Object.freeze([{
    id: 'assistant',
    href: '#settings?card=assistant',
    where: 'app',
    primary: true,
    title: ['Assistant de l’administrateur', 'Administrator’s assistant', 'Assistent des Administrators',
      'Asistente del administrador'
    ],
    text: [
      'Les étapes pour installer la compagnie, dans l’ordre, chacune avec son état lu et son bouton : le dépôt des données, la compagnie, la base, le premier pilote.',
      'The steps to set the airline up, in order, each with its state read and its button: the data repository, the airline, the base, the first pilot.',
      'Die Schritte zur Einrichtung der Fluggesellschaft, der Reihe nach, jeder mit gelesenem Zustand und Schaltfläche: das Datenrepository, die Fluggesellschaft, die Basis, der erste Pilot.',
      'Los pasos para instalar la aerolínea, en orden, cada uno con su estado leído y su botón: el repositorio de datos, la aerolínea, la base, el primer piloto.'
    ]
  }, {
    id: 'tune',
    href: '#maps?tune=1',
    app: 'pilot', // la Carte est dans l'application Pilote : depuis Maintenance, le bouton ouvre cette application (SOG-0315)
    where: 'app',
    primary: true,
    title: ['Réglage des seuils de la carte', 'Map threshold tuning',
      'Abstimmung der Kartenschwellen', 'Ajuste de los umbrales del mapa'
    ],
    text: [
      'Ce que la carte montre à chaque zoom, élément par élément et mode par mode, pour toute la compagnie (le curseur « Complexité » de la carte ne fait que décaler le zoom) ; en lecture seule sur un téléphone.',
      'What the map shows at each zoom, element by element and mode by mode, for the whole airline (the map’s “Complexity” slider only shifts the zoom); read only on a phone.',
      'Was die Karte bei jedem Zoom zeigt, Element für Element und Modus für Modus, für die ganze Fluggesellschaft (der Regler „Komplexität“ der Karte verschiebt nur den Zoom); auf einem Telefon nur lesbar.',
      'Lo que muestra el mapa en cada zoom, elemento por elemento y modo por modo, para toda la aerolínea (el control «Complejidad» del mapa solo desplaza el zoom); solo lectura en un teléfono.'
    ]
  }, {
    id: 'edge',
    panel: 'edge',
    where: 'app',
    primary: true,
    title: ['Limite de la zone du vol', 'Flight zone limit', 'Grenze der Flugzone', 'Límite de la zona del vuelo'],
    text: [
      'Le filet qui borde la zone du vol sur la carte : affiché (par défaut) ou masqué, pour toute la compagnie ; enregistré avec les seuils de la carte.',
      'The edge line around the flight zone on the map: shown (the default) or hidden, for the whole airline; saved with the map thresholds.',
      'Die Linie um die Flugzone auf der Karte: angezeigt (Standard) oder ausgeblendet, für die ganze Fluggesellschaft; zusammen mit den Kartenschwellen gespeichert.',
      'La línea que bordea la zona del vuelo en el mapa: mostrada (por omisión) u oculta, para toda la aerolínea; guardada con los umbrales del mapa.'
    ]
  }, {
    id: 'runwayZoom',
    panel: 'runway',
    where: 'app',
    primary: true,
    title: ['Seuils de piste sur la carte', 'Runway thresholds on the map', 'Pistenschwellen auf der Karte',
      'Umbrales de pista en el mapa'
    ],
    text: [
      'Le zoom à partir duquel la carte dessine les seuils de piste (petit vecteur et numéro), pour toute la compagnie ; en dessous, rien n’est dessiné.',
      'The zoom from which the map draws the runway thresholds (small vector and designator), for the whole airline; below it, nothing is drawn.',
      'Die Zoomstufe, ab der die Karte die Pistenschwellen zeichnet (kleiner Vektor und Bezeichnung), für die ganze Fluggesellschaft; darunter wird nichts gezeichnet.',
      'El zoom a partir del cual el mapa dibuja los umbrales de pista (pequeño vector y designador), para toda la aerolínea; por debajo, no se dibuja nada.'
    ]
  }, {
    id: 'costs',
    panel: 'costs',
    where: 'app',
    primary: true,
    title: ['Coûts et maintenance', 'Costs and maintenance', 'Kosten und Wartung', 'Costes y mantenimiento'],
    text: [
      'Les valeurs par défaut de la compagnie : révisions, coût horaire, prix et densité du carburant. La fiche du type passe toujours devant.',
      'The airline’s default values: inspections, hourly cost, fuel price and density. The aircraft type’s sheet always comes first.',
      'Die Standardwerte der Fluggesellschaft: Wartungen, Stundenkosten, Kraftstoffpreis und -dichte. Das Datenblatt des Typs geht immer vor.',
      'Los valores por defecto de la aerolínea: revisiones, coste por hora, precio y densidad del combustible. La ficha del tipo manda siempre.'
    ]
  }, {
    id: 'addPilot',
    panel: 'addPilot',
    where: 'app',
    primary: true,
    title: ['Ajouter un pilote', 'Add a pilot', 'Piloten hinzufügen', 'Añadir un piloto'],
    text: [
      'Pour un pilote qui n’a encore rien : le lien et le fichier de configuration, vos gestes (le jeton du projet, un par pilote) et le message à lui envoyer, prêts à copier. Le jeton ne part jamais dans le lien ni dans le message.',
      'For a pilot who has nothing yet: the configuration link and file, your steps (the project token, one per pilot) and the message to send them, ready to copy. The token never goes in the link or in the message.',
      'Für einen Piloten, der noch nichts hat: Link und Datei der Konfiguration, Ihre Schritte (das Projekt-Token, eines pro Pilot) und die Nachricht an ihn, zum Kopieren bereit. Das Token steht nie im Link und nie in der Nachricht.',
      'Para un piloto que aún no tiene nada: el enlace y el archivo de configuración, sus pasos (el token del proyecto, uno por piloto) y el mensaje que enviarle, listos para copiar. El token nunca va en el enlace ni en el mensaje.'
    ]
  }, {
    id: 'remote',
    panel: 'remote',
    where: 'launcher',
    poste: true,
    primary: true,
    title: ['Dépôt distant de data/', 'Remote repository of data/', 'Entferntes Repository von data/',
      'Repositorio remoto de data/'
    ],
    text: [
      'Où le lanceur de ce poste envoie et reçoit les données de la compagnie ; une autre adresse se confirme dans une fenêtre sur l’ordinateur ; le fournisseur, GitHub ou GitLab, est lu de l’adresse.',
      'Where this computer’s launcher sends and receives the airline’s data; another address is confirmed in a window on the computer; the provider, GitHub or GitLab, is read from the address.',
      'Wohin der Starter dieses Rechners die Daten der Fluggesellschaft sendet und woher er sie empfängt; eine andere Adresse wird in einem Fenster auf dem Computer bestätigt; der Anbieter, GitHub oder GitLab, wird aus der Adresse gelesen.',
      'Adónde envía y de dónde recibe el lanzador de este equipo los datos de la aerolínea; otra dirección se confirma en una ventana del ordenador; el proveedor, GitHub o GitLab, se lee de la dirección.'
    ]
  }, {
    id: 'keys',
    panel: 'keys',
    where: 'launcher',
    poste: true,
    primary: true,
    title: ['Clés d’API de la compagnie (IVAO, EAD Basic)', 'Airline API keys (IVAO, EAD Basic)',
      'API-Schlüssel der Fluggesellschaft (IVAO, EAD Basic)',
      'Claves API de la aerolínea (IVAO, EAD Basic)'
    ],
    text: [
      'La clé IVAO et les identifiants EAD Basic, gardés par le lanceur de ce poste (dossier secrets/), jamais par le navigateur ni dans les données.',
      'The IVAO key and the EAD Basic credentials, kept by this computer’s launcher (secrets/ folder), never by the browser nor in the data.',
      'Der IVAO-Schlüssel und die EAD-Basic-Zugangsdaten, vom Starter dieses Rechners verwahrt (Ordner secrets/), nie vom Browser und nie in den Daten.',
      'La clave IVAO y las credenciales de EAD Basic, guardadas por el lanzador de este equipo (carpeta secrets/), nunca por el navegador ni en los datos.'
    ]
  }, {
    // la mise à jour de la suite par canal (A3) : plan d'abord, avance rapide seulement (GET / POST /__setup/update)
    id: 'update',
    panel: 'update',
    where: 'launcher',
    poste: true,
    upkeep: true,
    primary: true,
    title: ['Mise à jour de la suite', 'Update the suite', 'Suite aktualisieren', 'Actualizar la suite'],
    text: [
      'La version installée sur ce poste et celle du canal choisi (stable, préversions, suivi du développement) ; le plan d’abord, jamais de retour en arrière ; les données ne sont pas touchées.',
      'The version installed on this computer and the chosen channel’s (stable, pre-releases, development follow-up); the plan first, never a step back; the data are not touched.',
      'Die auf diesem Rechner installierte Version und die des gewählten Kanals (stabil, Vorabversionen, Entwicklungsstand); zuerst der Plan, nie ein Schritt zurück; die Daten bleiben unberührt.',
      'La versión instalada en este equipo y la del canal elegido (estable, preversiones, seguimiento del desarrollo); primero el plan, nunca un paso atrás; los datos no se tocan.'
    ]
  }, {
    // arrêter la suite sans terminal (SOG-0984) : GET / POST /__setup/stop, du poste seulement ; ce qui tourne est dit avant l'arrêt
    id: 'stop',
    panel: 'stop',
    where: 'launcher',
    poste: true,
    upkeep: true,
    title: ['Arrêter la suite', 'Stop the suite', 'Suite beenden', 'Detener la suite'],
    text: [
      'Arrête le lanceur de ce poste\u202f; les pages ouvertes ne répondent plus tant qu’il n’est pas relancé. Un travail en cours est annoncé avant l’arrêt.',
      'Stops this computer’s launcher; open pages no longer respond until it is started again. A running job is announced before the stop.',
      'Beendet den Starter dieses Rechners; geöffnete Seiten antworten nicht mehr, bis er neu gestartet wird. Eine laufende Aufgabe wird vor dem Beenden angezeigt.',
      'Detiene el lanzador de este equipo; las páginas abiertas dejan de responder hasta que se vuelva a iniciar. Un trabajo en curso se anuncia antes de detener la suite.'
    ]
  }, {
    // les dossiers que le lanceur connaît (A3) : chemins en lecture seule, « Ouvrir » par identifiant (POST /__setup/folders/open)
    id: 'folders',
    panel: 'folders',
    where: 'launcher',
    poste: true,
    primary: true,
    title: ['Dossiers du poste', 'Folders of this computer', 'Ordner dieses Rechners', 'Carpetas de este equipo'],
    text: [
      'Où sont la suite, les données, les téléchargements et les fichiers de Little Navmap sur ce poste ; en lecture seule, avec « Ouvrir ».',
      'Where the suite, the data, the downloads and Little Navmap’s files are on this computer; read only, with “Open”.',
      'Wo die Suite, die Daten, die Downloads und die Dateien von Little Navmap auf diesem Rechner liegen; nur lesbar, mit „Öffnen“.',
      'Dónde están la suite, los datos, las descargas y los archivos de Little Navmap en este equipo; solo lectura, con «Abrir».'
    ]
  }, {
    // les hôtes que les pages peuvent contacter (SOG-0121) : lecture seule des tables du lanceur, rangés par origine (GET /__setup/sites)
    id: 'hosts',
    panel: 'hosts',
    where: 'launcher',
    poste: true,
    title: ['Sites que la suite peut contacter', 'Sites the suite can contact', 'Websites, die die Suite kontaktieren kann',
      'Sitios que la suite puede contactar'
    ],
    text: [
      'Les sites que les pages de la suite ont le droit d’appeler, rangés selon leur origine (code, configuration, modules, ajoutés par vous), puis ce que le lanceur lit lui-même et quand ; en lecture seule.',
      'The websites the suite’s pages are allowed to call, sorted by origin (code, configuration, modules, added by you), then what the launcher reads by itself and when; read only.',
      'Die Websites, die die Seiten der Suite aufrufen dürfen, nach Herkunft geordnet (Code, Konfiguration, Module, von Ihnen hinzugefügt), dann was der Starter selbst liest und wann; nur lesbar.',
      'Los sitios que las páginas de la suite pueden llamar, ordenados por su origen (código, configuración, módulos, añadidos por usted), luego lo que el lanzador lee por sí mismo y cuándo; solo lectura.'
    ]
  }, {
    id: 'data',
    href: 'frame/?app=maintenance#data',
    same: true, // une autre application du même cadre : dans le même onglet
    // l'application Maintenance (décision de l'utilisateur, 29 oct 2026 : les réglages d'administration des données hors de
    // Pilote) : la ligne l'ouvre sur son module Données
    copyLink: true, // l'adresse à copier : à ouvrir sur un téléphone, en lecture seule
    where: 'app',
    title: ['Maintenance', 'Maintenance', 'Wartung', 'Mantenimiento'],
    text: [
      'Les données de la compagnie : les pays définis et les États, et l’état de chaque jeu de données (cycle, âge, parseur) ; sur un téléphone, en lecture seule.',
      'The airline’s data: the defined countries and the States, and the state of each data set (cycle, age, parser); read only on a phone.',
      'Die Daten der Fluggesellschaft: die festgelegten Länder und die Staaten und der Zustand jedes Datensatzes (Zyklus, Alter, Parser); auf einem Telefon nur lesbar.',
      'Los datos de la aerolínea: los países definidos y los Estados, y el estado de cada conjunto de datos (ciclo, antigüedad, analizador); solo lectura en un teléfono.'
    ]
  }, {
    id: 'sources',
    href: '#sources',
    copyLink: true, // sous le lien, l'adresse absolue publiée (depuis location) et « Copier le lien » : à ouvrir sur le téléphone
    where: 'app',
    title: ['Sources et licences', 'Sources and licences', 'Quellen und Lizenzen', 'Fuentes y licencias'],
    text: [
      'Les sources des données aéronautiques que la suite utilise, envisage ou a écartées : un lien par source, ce qu’elle donne, sa licence, le cycle AIRAC en vigueur.',
      'The sources of aeronautical data the suite uses, considers or has set aside: one link per source, what it gives, its licence, the AIRAC cycle in force.',
      'Die Quellen der Luftfahrtdaten, die die Suite nutzt, erwägt oder zurückgestellt hat: ein Link pro Quelle, was sie liefert, ihre Lizenz, der gültige AIRAC-Zyklus.',
      'Las fuentes de datos aeronáuticos que la suite utiliza, considera o ha descartado: un enlace por fuente, lo que da, su licencia, el ciclo AIRAC vigente.'
    ]
  }, {
    id: 'roadmap',
    href: '#roadmap',
    where: 'app',
    title: ['Feuille de route', 'Roadmap', 'Fahrplan', 'Hoja de ruta'],
    text: ['Ce qui est livré, en cours, prévu, module par module.', 'What is delivered, in progress, planned, module by module.',
      'Was geliefert, in Arbeit, geplant ist, Modul für Modul.', 'Lo entregado, en curso, previsto, módulo por módulo.'
    ]
  }, {
    id: 'recette',
    href: '#recette',
    where: 'app',
    title: ['Recette', 'Acceptance', 'Abnahme', 'Recepción'],
    text: ['Les tests fonctionnels des fiches livrées : validé ou refusé, avec un commentaire.',
      'The functional tests of the delivered cards: passed or failed, with a comment.',
      'Die Funktionstests der gelieferten Karten: bestanden oder abgelehnt, mit Kommentar.',
      'Las pruebas funcionales de las fichas entregadas: válido o rechazado, con comentario.'
    ]
  }, {
    id: 'diag',
    act: 'diagOpen',
    where: 'app',
    title: ['Diagnostic', 'Diagnostics', 'Diagnose', 'Diagnóstico'],
    text: ['L’état de la synchronisation et des bases, ligne par ligne, à copier pour signaler un problème (carte À propos).',
      'The state of synchronisation and bases, line by line, to copy to report a problem (About card).',
      'Der Zustand von Synchronisation und Basen, Zeile für Zeile, zum Kopieren für eine Fehlermeldung (Karte Über).',
      'El estado de la sincronización y de las bases, línea por línea, para copiar al señalar un problema (tarjeta Acerca de).'
    ]
  }, {
    id: 'aerodbBench',
    href: 'frame/aerodb/bench.html',
    where: 'bench',
    title: ['Banc de la base aéronautique', 'Aeronautical base bench', 'Prüfstand der Luftfahrtbasis',
      'Banco de la base aeronáutica'
    ],
    text: ['Lecture des bases publiées (zones, types) et de leurs recherches.',
      'Reading of the published bases (zones, types) and their searches.',
      'Lesen der veröffentlichten Basen (Zonen, Typen) und ihrer Suchen.',
      'Lectura de las bases publicadas (zonas, tipos) y sus búsquedas.'
    ]
  }, {
    id: 'offlineBench',
    href: 'frame/aerodb/offline_bench.html',
    where: 'bench',
    title: ['Banc hors ligne de la base aéronautique', 'Aeronautical base offline bench', 'Offline-Prüfstand der Luftfahrtbasis',
      'Banco sin conexión de la base aeronáutica'
    ],
    text: ['Zones gardées hors ligne sur la couche de données réelle du cadre.',
      'Zones kept offline on the frame’s real data layer.',
      'Offline gehaltene Zonen auf der echten Datenschicht des Rahmens.',
      'Zonas guardadas sin conexión sobre la capa de datos real del marco.'
    ]
  }, {
    id: 'storeTests',
    href: 'frame/store/test/',
    where: 'bench',
    title: ['Essais de la couche de données', 'Data layer tests', 'Tests der Datenschicht', 'Pruebas de la capa de datos'],
    text: ['Synchronisation, conflits et file d’attente, contre le faux GitHub (frame/store/test/fake_github.py).',
      'Synchronisation, conflicts and queue, against the fake GitHub (frame/store/test/fake_github.py).',
      'Synchronisation, Konflikte und Warteschlange, gegen das falsche GitHub (frame/store/test/fake_github.py).',
      'Sincronización, conflictos y cola, contra el GitHub falso (frame/store/test/fake_github.py).'
    ]
  }, {
    id: 'mapsRender',
    href: 'modules/maps/test/render.html',
    where: 'bench',
    title: ['Banc du rendu de la carte', 'Map rendering bench', 'Prüfstand der Kartendarstellung',
      'Banco del renderizado del mapa'
    ],
    text: ['Rendu de la carte et des symboles sur des données d’essai, sans base ni lanceur.',
      'Rendering of the map and its symbols on test data, without base or launcher.',
      'Darstellung der Karte und ihrer Symbole mit Testdaten, ohne Basis und Starter.',
      'Renderizado del mapa y sus símbolos con datos de prueba, sin base ni lanzador.'
    ]
  }].filter(l => !document.querySelector(`meta[name="sog-absent"][content~="${l.id}"]`))); // un écran que la livraison ne porte pas n'a pas de bouton
})();
