// Zones de données aéronautiques (window.AeroZones) : la carte de Paramètres › Maintenance › Données aéronautiques.
// Une zone (un ou plusieurs pays, contours : shared/carto/aero_zones_geo.js, tools/build_aero_zones.py) a ses sources ;
// l'utilisateur active des zones et coche leurs sources ; la base aéronautique (shared/sia_base.js) ne lit que les
// fichiers des sources cochées des zones actives, et découpe les données mondiales (X-Plane) aux contours de ces zones.
// États d'une zone : vierge (inactive, sans données) ; inactive avec des données ; active, données incomplètes ; active,
// toutes ses données. Réglages : localStorage aeroZones:v1 { on: { zone: true }, src: { zone: { source: false } } }.
// Fichiers (dossier SIA = data/sia/) : SIA à la racine (AIRAC du nom), axes ENR 5.7 (miam-enr-5-7-tracks.xml),
// openaip/<pays>_<couche>.geojson, aixm5/LE_… (ENAIRE), geojson/faa_<couche>.geojson, zones/<zone>/… (fichiers déposés
// à la main : NATS…), X-Plane : dossier du simulateur (FileAccess __xpnav).
(() => {
  'use strict';
  if (window.AeroZones) return;
  const KEY = 'aeroZones:v1';
  const L4 = (fr, en, de, es) => [fr, en, de || en, es || en];
  /** Sources : kind = download (bouton, lanceur : tools/aero_fetch.py), manual (commande ou inscription : lien et mode
   *  d'emploi), pdf (lien et mode d'emploi ; lu ou non par la suite), local (dossier de l'ordinateur), global (couvre
   *  toutes les zones, découpée à leurs contours). readable : la suite lit ses fichiers. */
  const SOURCES = {
    sia: {
      publisher: 'SIA',
      kind: 'manual',
      readable: true,
      label: L4('SIA France — AIXM 4.5 et XML_SIA (cycle AIRAC)', 'SIA France — AIXM 4.5 and XML_SIA (AIRAC cycle)',
        'SIA Frankreich — AIXM 4.5 und XML_SIA (AIRAC-Zyklus)', 'SIA Francia — AIXM 4.5 y XML_SIA (ciclo AIRAC)'),
      gives: L4('espaces, zones RTBA / AZBA, aérodromes, balises, obstacles, points VFR',
        'airspace, RTBA / AZBA areas, aerodromes, navaids, obstacles, VFR points',
        'Lufträume, RTBA-/AZBA-Gebiete, Flugplätze, Funkfeuer, Hindernisse, VFR-Punkte',
        'espacios, zonas RTBA / AZBA, aeródromos, radioayudas, obstáculos, puntos VFR'),
      howto: L4(
        'Commande gratuite (0 €) sur le site du SIA, à refaire à chaque cycle AIRAC : compte SIA, « Ajouter au panier », « Passer commande » en acceptant la licence, télécharger le ZIP ; puis « Récupérer le ZIP téléchargé » (le lanceur le prend dans Téléchargements) ou « ZIP d’export du SIA… ».',
        'Free order (0 €) on the SIA website, to redo at each AIRAC cycle: SIA account, “Add to cart”, “Place order” accepting the licence, download the ZIP; then “Fetch the downloaded ZIP” (the launcher takes it from Downloads) or “SIA export ZIP…”.',
        'Kostenlose Bestellung (0 €) auf der SIA-Website, bei jedem AIRAC-Zyklus erneut: SIA-Konto, „In den Warenkorb“, „Bestellen“ mit Annahme der Lizenz, ZIP herunterladen; dann „Heruntergeladenes ZIP holen“ (der Starter nimmt es aus dem Download-Ordner) oder „SIA-Export-ZIP…“.',
        'Pedido gratuito (0 €) en el sitio del SIA, a repetir en cada ciclo AIRAC: cuenta SIA, «Añadir al carrito», «Realizar pedido» aceptando la licencia, descargar el ZIP; luego «Recuperar el ZIP descargado» (el lanzador lo toma de Descargas) o «ZIP de exportación del SIA…».'
      ),
      licence: 'Licence ouverte du SIA',
      hand: 'only',
      rank: 'primary',
      rhythm: 'airac',
      content: ['airspace', 'aerodromes', 'navaids', 'points', 'vfr_points', 'airways', 'obstacles'],
      age: 'airac'
    },
    dircam: {
      kind: 'pdf',
      readable: true,
      label: L4('DIRCAM — MILAIP ENR 5.7 (axes de ravitaillement en vol)', 'DIRCAM — MILAIP ENR 5.7 (air refuelling tracks)',
        'DIRCAM — MILAIP ENR 5.7 (Luftbetankungsstrecken)', 'DIRCAM — MILAIP ENR 5.7 (ejes de reabastecimiento en vuelo)'),
      gives: L4('axes AAR nommés (studio, CR AAR)', 'named AAR tracks (studio, AAR reports)', 'benannte AAR-Strecken',
        'ejes AAR con nombre'),
      src: 'dircamMilaip',
      link: 'https://www.dircam.dsae.defense.gouv.fr/fr/milaip',
      howto: L4(
        'PDF de la MILAIP (section ENR 5.7) à télécharger sur le site de la DIRCAM, puis extraction des axes (procédure : MANUEL_EXPLOITATION § 9.1) vers data/sia/miam-enr-5-7-tracks.xml. Réutilisation non commerciale, en citant l’amendement.',
        'MILAIP PDF (section ENR 5.7) to download from the DIRCAM website, then track extraction (procedure: MANUEL_EXPLOITATION § 9.1) into data/sia/miam-enr-5-7-tracks.xml. Non-commercial reuse, citing the amendment.'
      ),
      licence: 'DIRCAM (non commercial)',
      hand: 'only',
      rank: 'primary',
      rhythm: 'none',
      content: ['aar_tracks'],
      age: 'file'
    },
    openaip: {
      publisher: 'openAIP',
      kind: 'download',
      readable: true,
      provider: 'openaip',
      label: L4('openAIP — export du pays', 'openAIP — country export', 'openAIP — Länderexport', 'openAIP — exportación del país'),
      gives: L4('espaces, aérodromes, balises, points VFR (données communautaires)',
        'airspace, aerodromes, navaids, VFR points (community data)',
        'Lufträume, Flugplätze, Funkfeuer, VFR-Punkte (Gemeinschaftsdaten)',
        'espacios, aeródromos, radioayudas, puntos VFR (datos comunitarios)'),
      licence: 'CC BY-NC 4.0 (© openAIP)',
      hand: 'fallback',
      rank: 'secondary',
      rhythm: 'none',
      content: ['airspace', 'aerodromes', 'navaids', 'vfr_points'],
      age: 'file'
    },
    enaire: {
      publisher: 'ENAIRE',
      kind: 'download',
      readable: true,
      provider: 'enaire',
      label: L4('ENAIRE — AIP Espagne (AIXM 5.1)', 'ENAIRE — Spain AIP (AIXM 5.1)', 'ENAIRE — AIP Spanien (AIXM 5.1)',
        'ENAIRE — AIP España (AIXM 5.1)'),
      gives: L4('espaces (R, D, P, TRA, TSA…), balises, points, routes', 'airspace (R, D, P, TRA, TSA…), navaids, points, routes',
        'Lufträume, Funkfeuer, Punkte, Strecken', 'espacios, radioayudas, puntos, rutas'),
      licence: 'ENAIRE (usage personnel)',
      personal: 'licence', // licence d'usage personnel : la case dit qu'elle ne vaut que pour un dépôt à soi
      hand: 'none',
      rank: 'primary',
      rhythm: 'airac',
      content: ['airspace', 'navaids', 'points', 'airways'],
      age: 'file'
    },
    // eAIP d'Irlande (AirNav Ireland) : ENR 4.4 (points) et ENR 3.3 (routes RNAV) lus par le lanceur (tools/aero_fetch.py airnav → tools/airnav_eaip.py) ;
    // zones/ie/airnav_ie_enr_AAAAMMJJ.geojson. Aucune licence de réutilisation trouvée sur ses pages : usage personnel (V3, lot C2, 5 nov. 2026)
    airnav: {
      kind: 'download',
      readable: true,
      provider: 'airnav',
      label: L4('AirNav Ireland — eAIP Irlande (points et routes RNAV)', 'AirNav Ireland — Irish eAIP (points and RNAV routes)',
        'AirNav Ireland — eAIP Irland (Punkte und RNAV-Strecken)', 'AirNav Ireland — eAIP Irlanda (puntos y rutas RNAV)'),
      gives: L4('points désignés (ENR 4.4), routes RNAV (ENR 3.3)', 'designated points (ENR 4.4), RNAV routes (ENR 3.3)',
        'benannte Punkte (ENR 4.4), RNAV-Strecken (ENR 3.3)', 'puntos designados (ENR 4.4), rutas RNAV (ENR 3.3)'),
      licence: 'AirNav Ireland (usage personnel)',
      personal: 'licence', // aucune licence de réutilisation trouvée : la case dit qu'elle ne vaut que pour un dépôt à soi
      hand: 'none',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points', 'airways'],
      age: 'file'
    },
    // eAIP d'Islande (Avians, ex-Isavia) : ENR 4.4 (points) et ENR 3.2 (routes, UNE PAGE PAR ROUTE, la liste lue dans le sommaire) lus par le lanceur (tools/aero_fetch.py avians → tools/avians_site.py, avians_eaip.py) ; l'adresse de l'édition est LUE sur la page
    // des éditions, jamais devinée ; les pages enregistrées à la main sont le repli ; zones/is/avians_is_enr_AAAAMMJJ.geojson. Aucune condition de réutilisation lue : usage personnel, comme la Suède (V3, SOG-0240 puis SOG-0368, 13 et 16 nov. 2026)
    avians: {
      kind: 'download',
      readable: true,
      provider: 'avians',
      label: L4('Avians — eAIP Islande (points et routes)', 'Avians — Icelandic eAIP (points and routes)',
        'Avians — eAIP Island (Punkte und Strecken)', 'Avians — eAIP Islandia (puntos y rutas)'),
      gives: L4('points désignés (ENR 4.4), routes RNAV (ENR 3.2, une page par route)',
        'designated points (ENR 4.4), RNAV routes (ENR 3.2, one page per route)',
        'benannte Punkte (ENR 4.4), RNAV-Strecken (ENR 3.2, eine Seite je Strecke)',
        'puntos designados (ENR 4.4), rutas RNAV (ENR 3.2, una página por ruta)'),
      licence: 'Avians (usage personnel)',
      personal: 'licence', // aucune condition de réutilisation lue : la case dit qu'elle ne vaut que pour un dépôt à soi
      hand: 'fallback',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points', 'airways'],
      age: 'file'
    },
    // eAIP du Portugal (NAV Portugal, adresse fixe « eAIP_Current ») : ENR 4.4 (points), ENR 3.1 et 3.3 (routes) lus par le lanceur (tools/aero_fetch.py navpt → tools/eaip_annexe15.py) ;
    // zones/pt/navpt_pt_enr_AAAAMMJJ.geojson. Reproduction et redistribution seulement par accord préalable de NAV Portugal (GEN 0.1) : usage personnel (V3, SOG-0240, 11 nov. 2026)
    navpt: {
      kind: 'download',
      readable: true,
      provider: 'navpt',
      label: L4('NAV Portugal — eAIP Portugal (points et routes)', 'NAV Portugal — Portuguese eAIP (points and routes)',
        'NAV Portugal — eAIP Portugal (Punkte und Strecken)', 'NAV Portugal — eAIP Portugal (puntos y rutas)'),
      gives: L4('points désignés (ENR 4.4), routes conventionnelles et RNAV (ENR 3.1, 3.3)',
        'designated points (ENR 4.4), conventional and RNAV routes (ENR 3.1, 3.3)',
        'benannte Punkte (ENR 4.4), konventionelle und RNAV-Strecken (ENR 3.1, 3.3)',
        'puntos designados (ENR 4.4), rutas convencionales y RNAV (ENR 3.1, 3.3)'),
      licence: 'NAV Portugal (usage personnel)',
      personal: 'licence', // reproduction et redistribution par accord préalable : la case dit qu'elle ne vaut que pour un dépôt à soi
      hand: 'only',
      rank: 'primary',
      rhythm: 'editions',
      content: ['points', 'airways'],
      age: 'file'
    },
    // AIP de Belgique et du Luxembourg (AIM Belgium) : (la carte n'a AUCUN lien, aucun nom de fichier ni de source : deux phrases de l'ergonome, SOG-0541 ; les mêmes que TX.be.howto de modules/data/texts.js) l'ENR 3.2 (routes RNAV), le PDF déposé à la main dans Données (« Choisir le fichier… ») ; reconnu par le TITRE écrit dedans, lu par le sous-processus borné du lanceur (tools/aim_be_enr.py, SOG-0541),
    // écrit zones/be/aimbe_be_enr_<date d'amendement>_<jour du dépôt>.geojson ; le cycle est celui du plus tardif des deux dates, « périmé » au début du cycle suivant. Aucune condition de réutilisation lue : usage personnel
    aimbe: {
      kind: 'manual',
      readable: true,
      label: L4('AIM Belgique — AIP Belgique et Luxembourg (ENR 3.2, routes RNAV)',
        'AIM Belgium — AIP Belgium and Luxembourg (ENR 3.2, RNAV routes)',
        'AIM Belgien — AIP Belgien und Luxemburg (ENR 3.2, RNAV-Strecken)',
        'AIM Bélgica — AIP Bélgica y Luxemburgo (ENR 3.2, rutas RNAV)'),
      gives: L4('routes RNAV (ENR 3.2)', 'RNAV routes (ENR 3.2)', 'RNAV-Strecken (ENR 3.2)', 'rutas RNAV (ENR 3.2)'),
      howto: L4(
        'Téléchargez le PDF de la partie ENR 3.2 de l’AIP de Belgique, puis déposez-le ici avec « Choisir le fichier… ». À refaire à chaque cycle AIRAC.',
        'Download the PDF of part ENR 3.2 of the Belgian AIP, then drop it here with “Choose the file…”. To redo at each AIRAC cycle.',
        'Laden Sie das PDF des Teils ENR 3.2 des belgischen AIP herunter und legen Sie es hier mit „Datei wählen…“ ab. Bei jedem AIRAC-Zyklus zu wiederholen.',
        'Descargue el PDF de la parte ENR 3.2 del AIP de Bélgica y deposítelo aquí con «Elegir el archivo…». A repetir en cada ciclo AIRAC.'
      ),
      licence: 'AIM Belgium (usage personnel)',
      personal: 'licence', // aucune condition de réutilisation lue : la case dit qu'elle ne vaut que pour un dépôt à soi
      hand: 'only',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points', 'airways'],
      age: 'file'
    },
    // National ENR 3.2 PDFs: source-owned tables and local raw replay.
    skyguide: {
      kind: 'manual',
      readable: true,
      label: L4('Skyguide - AIP Suisse (ENR 3.2, routes RNAV)', 'Skyguide - Switzerland AIP (ENR 3.2, RNAV routes)',
        'Skyguide - AIP Schweiz (ENR 3.2, RNAV-Strecken)', 'Skyguide - AIP Suiza (ENR 3.2, rutas RNAV)'),
      gives: L4('points et tronçons RNAV, avec leur sens ; disponibilité non lue ; réseau hélicoptère ENR 3.3 exclu',
        'RNAV points and segments, with their direction; availability unread; ENR 3.3 helicopter network excluded',
        'RNAV-Punkte und -Segmente mit Richtung; Verfügbarkeit ungelesen; ENR-3.3-Hubschraubernetz ausgeschlossen',
        'puntos y tramos RNAV, con su sentido; disponibilidad sin leer; red de helicópteros ENR 3.3 excluida'),
      howto: L4(
        'Choisissez le PDF ENR 3.2 complet de l’AIP Suisse, puis reconstruisez la base. Vérifiez son édition auprès du fournisseur.',
        'Choose the complete Switzerland AIP ENR 3.2 PDF, then rebuild the base. Verify the edition with the publisher.',
        'Wählen Sie das vollständige ENR-3.2-PDF des AIP Schweiz und bauen Sie die Basis neu. Ausgabe beim Herausgeber prüfen.',
        'Elija el PDF ENR 3.2 completo del AIP Suiza y reconstruya la base. Compruebe la edición con el editor.'),
      licence: 'Skyguide (usage personnel)',
      personal: 'licence',
      hand: 'only',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points', 'airways'],
      age: 'file'
    },
    enav: {
      kind: 'manual',
      readable: true,
      label: L4('ENAV - AIP Italie (ENR 3.2, routes RNAV)', 'ENAV - Italy AIP (ENR 3.2, RNAV routes)',
        'ENAV - AIP Italien (ENR 3.2, RNAV-Strecken)', 'ENAV - AIP Italia (ENR 3.2, rutas RNAV)'),
      gives: L4('points et tronçons RNAV, avec leur sens ; disponibilité non lue',
        'RNAV points and segments, with their direction; availability unread',
        'RNAV-Punkte und -Segmente mit Richtung; Verfügbarkeit ungelesen',
        'puntos y tramos RNAV, con su sentido; disponibilidad sin leer'),
      howto: L4(
        'Choisissez le PDF ENR 3.2 complet de l’AIP Italie, puis reconstruisez la base. Vérifiez son édition auprès du fournisseur.',
        'Choose the complete Italy AIP ENR 3.2 PDF, then rebuild the base. Check its edition with the publisher.',
        'Wählen Sie das vollständige ENR-3.2-PDF des AIP Italien und bauen Sie die Basis neu. Prüfen Sie die Ausgabe beim Herausgeber.',
        'Elija el PDF ENR 3.2 completo del AIP Italia y reconstruya la base. Compruebe la edición con el editor.'),
      licence: 'ENAV (usage personnel)',
      personal: 'licence',
      hand: 'only',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points', 'airways'],
      age: 'file'
    },
    // Denmark ENR 3.2 PDF: printed country/legs, personal-use gate and local raw replay.
    naviair: {
      kind: 'manual',
      readable: true,
      label: L4('Naviair - AIP Danemark (ENR 3.2, routes RNAV)', 'Naviair - Denmark AIP (ENR 3.2, RNAV routes)',
        'Naviair - AIP Dänemark (ENR 3.2, RNAV-Strecken)', 'Naviair - AIP Dinamarca (ENR 3.2, rutas RNAV)'),
      gives: L4('points et tronçons RNAV confirmés, avec leur sens ; limites partielles, disponibilité non lue',
        'confirmed RNAV points and segments, with their direction; partial limits, availability unread',
        'bestätigte RNAV-Punkte und -Segmente mit Richtung; Grenzen teilweise, Verfügbarkeit ungelesen',
        'puntos y tramos RNAV confirmados, con su sentido; límites parciales, disponibilidad sin leer'),
      howto: L4(
        'Déposez le PDF ENR 3.2 de l’AIP du Danemark avec « Choisir le fichier… », puis reconstruisez la base. À refaire à chaque cycle AIRAC.',
        'Drop the Denmark AIP ENR 3.2 PDF with “Choose the file…”, then rebuild the base. Repeat each AIRAC cycle.',
        'Legen Sie das ENR-3.2-PDF des AIP Dänemark mit „Datei wählen…“ ab und bauen Sie die Basis neu. Bei jedem AIRAC-Zyklus wiederholen.',
        'Deposite el PDF ENR 3.2 del AIP de Dinamarca con «Elegir el archivo…» y reconstruya la base. Repita en cada ciclo AIRAC.'),
      licence: 'Naviair (usage personnel)',
      personal: 'licence',
      hand: 'only',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points', 'airways'],
      age: 'file'
    },
    // Austria and Finland (ENR 3.2 PDFs dropped by hand, the families of the profiles): the label is the one the launcher derives from the profile (publisher and State, the same in the four languages).
    austrocontrol: {
      kind: 'manual',
      readable: true,
      label: L4('Austro Control GmbH - AIP AUSTRIA', 'Austro Control GmbH - AIP AUSTRIA', 'Austro Control GmbH - AIP AUSTRIA',
        'Austro Control GmbH - AIP AUSTRIA'),
      gives: L4('points et tronçons RNAV de l’ENR 3.2, avec leur sens ; disponibilité non lue',
        'RNAV points and segments of ENR 3.2, with their direction; availability unread',
        'RNAV-Punkte und -Segmente der ENR 3.2 mit Richtung; Verfügbarkeit ungelesen',
        'puntos y tramos RNAV de la ENR 3.2, con su sentido; disponibilidad sin leer'),
      howto: L4(
        'Déposez le PDF ENR 3.2 de l’AIP Autriche avec « Choisir le fichier… », puis reconstruisez la base. Vérifiez son édition auprès du fournisseur.',
        'Drop the Austria AIP ENR 3.2 PDF with “Choose the file…”, then rebuild the base. Check its edition with the publisher.',
        'Legen Sie das ENR-3.2-PDF des AIP Österreich mit „Datei wählen…“ ab und bauen Sie die Basis neu. Prüfen Sie die Ausgabe beim Herausgeber.',
        'Deposite el PDF ENR 3.2 del AIP de Austria con «Elegir el archivo…» y reconstruya la base. Compruebe la edición con el editor.'
      ),
      licence: 'Austro Control (usage personnel)',
      personal: 'licence',
      hand: 'only',
      rank: 'primary',
      rhythm: 'editions',
      content: ['points', 'airways'],
      age: 'file'
    },
    fintraffic: {
      kind: 'download',
      readable: true,
      provider: 'fintraffic',
      label: L4('FINTRAFFIC ANS - AIP FINLAND', 'FINTRAFFIC ANS - AIP FINLAND', 'FINTRAFFIC ANS - AIP FINLAND',
        'FINTRAFFIC ANS - AIP FINLAND'),
      gives: L4(
        'points et tronçons RNAV de l’ENR 3.2 (plusieurs PDF, mis en réserve puis assemblés), avec leur sens ; disponibilité non lue',
        'RNAV points and segments of ENR 3.2 (several PDFs, kept in reserve then assembled), with their direction; availability unread',
        'RNAV-Punkte und -Segmente der ENR 3.2 (mehrere PDF, in Reserve gehalten und dann zusammengefügt) mit Richtung; Verfügbarkeit ungelesen',
        'puntos y tramos RNAV de la ENR 3.2 (varios PDF, guardados en reserva y luego ensamblados), con su sentido; disponibilidad sin leer'
      ),
      howto: L4(
        '« Mettre à jour » lit le site de l’éditeur (une requête à la fois) ; à défaut, déposez les PDF de l’ENR de l’AIP Finlande avec « Choisir le fichier… », un par un. Vérifiez leur édition auprès du fournisseur.',
        '“Update” reads the site of the publisher (one request at a time); failing that, drop the Finland AIP ENR PDFs with “Choose the file…”, one by one. Check their edition with the publisher.',
        '„Aktualisieren“ liest die Webseite des Herausgebers (eine Anfrage nach der anderen); sonst legen Sie die ENR-PDF des AIP Finnland mit „Datei wählen…“ einzeln ab. Prüfen Sie die Ausgabe beim Herausgeber.',
        '«Actualizar» lee el sitio del editor (una petición cada vez); en su defecto, deposite los PDF de la ENR del AIP de Finlandia con «Elegir el archivo…», uno por uno. Compruebe la edición con el editor.'
      ),
      licence: 'Fintraffic ANS (usage personnel)',
      personal: 'licence',
      hand: 'fallback',
      rank: 'primary',
      rhythm: 'editions',
      content: ['points', 'airways'],
      age: 'file'
    },
    // Latvia and Norway (the eAIP read on the site of the publisher by its profile, one request at a time, SOG-0744 lot C): « Mettre à jour » takes the current edition, a refusal of the site stops the capture and is said.
    lgs: {
      kind: 'download',
      readable: true,
      provider: 'lgs',
      label: L4('Latvijas Gaisa Satiksme — eAIP Lettonie (points et routes RNAV)',
        'Latvijas Gaisa Satiksme — Latvian eAIP (points and RNAV routes)',
        'Latvijas Gaisa Satiksme — eAIP Lettland (Punkte und RNAV-Strecken)',
        'Latvijas Gaisa Satiksme — eAIP Letonia (puntos y rutas RNAV)'),
      gives: L4('points désignés (ENR 4.4), routes RNAV (ENR 3.2)', 'designated points (ENR 4.4), RNAV routes (ENR 3.2)',
        'benannte Punkte (ENR 4.4), RNAV-Strecken (ENR 3.2)', 'puntos designados (ENR 4.4), rutas RNAV (ENR 3.2)'),
      licence: 'Latvijas Gaisa Satiksme (usage personnel)',
      personal: 'licence', // no reuse licence read: the set stays local, never published
      hand: 'none',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points', 'airways'],
      age: 'file'
    },
    avinor: {
      kind: 'download',
      readable: true,
      provider: 'avinor',
      label: L4('Avinor — eAIP Norvège (points et routes RNAV)', 'Avinor — Norwegian eAIP (points and RNAV routes)',
        'Avinor — eAIP Norwegen (Punkte und RNAV-Strecken)', 'Avinor — eAIP Noruega (puntos y rutas RNAV)'),
      gives: L4('points désignés (ENR 4.4), routes RNAV (ENR 3.2)', 'designated points (ENR 4.4), RNAV routes (ENR 3.2)',
        'benannte Punkte (ENR 4.4), RNAV-Strecken (ENR 3.2)', 'puntos designados (ENR 4.4), rutas RNAV (ENR 3.2)'),
      licence: 'Avinor (usage personnel)',
      personal: 'licence', // no reuse licence read: the set stays local, never published
      hand: 'none',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points', 'airways'],
      age: 'file'
    },
    // The Netherlands and Estonia (the complete eAIP package, a zip, dropped by hand, SOG-0743 lot B): the label is the one the launcher derives from the profile (publisher and State, the same in the four languages).
    lvnl: {
      kind: 'manual',
      readable: true,
      label: L4('LVNL - AIP Netherlands', 'LVNL - AIP Netherlands', 'LVNL - AIP Netherlands', 'LVNL - AIP Netherlands'),
      gives: L4('points et tronçons RNAV de l’ENR 3.2, avec leur sens ; disponibilité non lue',
        'RNAV points and segments of ENR 3.2, with their direction; availability unread',
        'RNAV-Punkte und -Segmente der ENR 3.2 mit Richtung; Verfügbarkeit ungelesen',
        'puntos y tramos RNAV de la ENR 3.2, con su sentido; disponibilidad sin leer'),
      howto: L4(
        'Déposez le paquet complet de l’eAIP des Pays-Bas avec « Choisir le fichier… » (un zip), puis reconstruisez la base. Vérifiez son édition auprès du fournisseur.',
        'Drop the complete eAIP package of the Netherlands with “Choose the file…” (a zip), then rebuild the base. Check its edition with the publisher.',
        'Legen Sie das vollständige eAIP-Paket der Niederlande mit „Datei wählen…“ (ein Zip) ab und bauen Sie die Basis neu. Prüfen Sie die Ausgabe beim Herausgeber.',
        'Deposite el paquete completo del eAIP de los Países Bajos con «Elegir el archivo…» (un zip) y reconstruya la base. Compruebe la edición con el editor.'
      ),
      licence: 'LVNL (usage personnel)',
      personal: 'licence',
      hand: 'fallback',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points', 'airways'],
      age: 'file'
    },
    // Lithuania (the documents of the EAD library, read with the EAD access of the user by a gesture, SOG-0745 lot D): the points of ENR 4.4 and the route sections 3.1, 3.2 and 3.3 read as published NIL; the set stays local, never published.
    anslt: {
      kind: 'manual',
      readable: true,
      label: L4('Oro navigacija - AIP Lithuania', 'Oro navigacija - AIP Lithuania', 'Oro navigacija - AIP Lithuania',
        'Oro navigacija - AIP Lithuania'),
      gives: L4('points désignés de l’ENR 4.4 ; routes publiées NIL (ENR 3.1, 3.2, 3.3)',
        'designated points of ENR 4.4; routes published NIL (ENR 3.1, 3.2, 3.3)',
        'benannte Punkte der ENR 4.4; als NIL veröffentlichte Strecken (ENR 3.1, 3.2, 3.3)',
        'puntos designados de la ENR 4.4; rutas publicadas NIL (ENR 3.1, 3.2, 3.3)'),
      howto: L4(
        'Les documents de la Lituanie se lisent avec votre accès EAD : dans Données, « Mettre à jour ce pays ». Vérifiez l’édition auprès du fournisseur.',
        'The documents of Lithuania are read with your EAD access: in Data, “Update this country”. Check the edition with the publisher.',
        'Die Dokumente Litauens werden mit Ihrem EAD-Zugang gelesen: in Daten, „Dieses Land aktualisieren“. Prüfen Sie die Ausgabe beim Herausgeber.',
        'Los documentos de Lituania se leen con su acceso EAD: en Datos, «Actualizar este país». Compruebe la edición con el editor.'
      ),
      licence: 'Oro navigacija (usage personnel)',
      personal: 'licence',
      hand: 'only',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points'],
      age: 'file'
    },
    // Hungary (the documents of the EAD library, read with the EAD access of the user by a gesture): the FRA points of ENR 4.4.1; the route sections 3.1, 3.2 and 3.3 and ENR 4.4 are read as published NIL; the set stays local, never published.
    hungarocontrol: {
      kind: 'manual',
      readable: true,
      label: L4('HungaroControl - AIP HUNGARY', 'HungaroControl - AIP HUNGARY', 'HungaroControl - AIP HUNGARY',
        'HungaroControl - AIP HUNGARY'),
      gives: L4(
        'points FRA de l’ENR 4.4.1 ; publiés NIL : les routes (ENR 3.1, 3.2, 3.3) et les points désignés de l’ENR 4.4',
        'FRA points of ENR 4.4.1; published NIL: the routes (ENR 3.1, 3.2, 3.3) and the designated points of ENR 4.4',
        'FRA-Punkte der ENR 4.4.1; als NIL veröffentlicht: die Strecken (ENR 3.1, 3.2, 3.3) und die benannten Punkte der ENR 4.4',
        'puntos FRA de la ENR 4.4.1; publicados NIL: las rutas (ENR 3.1, 3.2, 3.3) y los puntos designados de la ENR 4.4'),
      howto: L4(
        'Les documents de la Hongrie se lisent avec votre accès EAD : dans Données, « Mettre à jour ce pays ». Vérifiez l’édition auprès du fournisseur.',
        'The documents of Hungary are read with your EAD access: in Data, “Update this country”. Check the edition with the publisher.',
        'Die Dokumente Ungarns werden mit Ihrem EAD-Zugang gelesen: in Daten, „Dieses Land aktualisieren“. Prüfen Sie die Ausgabe beim Herausgeber.',
        'Los documentos de Hungría se leen con su acceso EAD: en Datos, «Actualizar este país». Compruebe la edición con el editor.'
      ),
      licence: 'HungaroControl (usage personnel)',
      personal: 'licence',
      hand: 'only',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points'],
      age: 'file'
    },
    // Czech Republic and Slovakia (the ENR 3.2 PDF dropped by hand, the family interleaved_rnav; the part of the branch of the user v3-central-enr, SOG-0745)
    anscr: {
      kind: 'manual',
      readable: true,
      label: L4('Air Navigation Services of the Czech Republic - AIP CZECH REPUBLIC',
        'Air Navigation Services of the Czech Republic - AIP CZECH REPUBLIC',
        'Air Navigation Services of the Czech Republic - AIP CZECH REPUBLIC',
        'Air Navigation Services of the Czech Republic - AIP CZECH REPUBLIC'),
      gives: L4('points et tronçons RNAV de l’ENR 3.2, avec leur sens ; disponibilité non lue',
        'RNAV points and segments of ENR 3.2, with their direction; availability unread',
        'RNAV-Punkte und -Segmente der ENR 3.2 mit Richtung; Verfügbarkeit ungelesen',
        'puntos y tramos RNAV de la ENR 3.2, con su sentido; disponibilidad sin leer'),
      howto: L4(
        'Déposez le PDF de l’ENR 3.2 de la Tchéquie avec « Choisir le fichier… », puis reconstruisez la base. Vérifiez son édition auprès du fournisseur.',
        'Drop the ENR 3.2 PDF of the Czech Republic with “Choose the file…”, then rebuild the base. Check its edition with the publisher.',
        'Legen Sie das ENR-3.2-PDF Tschechiens mit „Datei wählen…“ ab und bauen Sie die Basis neu. Prüfen Sie die Ausgabe beim Herausgeber.',
        'Deposite el PDF de la ENR 3.2 de la República Checa con «Elegir el archivo…» y reconstruya la base. Compruebe la edición con el editor.'
      ),
      licence: 'ANS CR (usage personnel)',
      personal: 'licence',
      hand: 'only',
      rank: 'primary',
      rhythm: 'editions',
      content: ['points', 'airways'],
      age: 'file'
    },
    sloveniacontrol: {
      kind: 'manual',
      readable: true,
      label: L4('Slovenia Control - AIP Slovenia', 'Slovenia Control - AIP Slovenia', 'Slovenia Control - AIP Slovenia',
        'Slovenia Control - AIP Slovenia'),
      gives: L4(
        'points désignés (ENR 4.4) et tronçons RNAV de l’ENR 3.2 ; sens non lus : dits, dépôt refusé tant qu’il en reste ; disponibilité non lue',
        'designated points (ENR 4.4) and RNAV segments of ENR 3.2; unread directions are said and the deposit is refused while any remain; availability unread',
        'benannte Punkte (ENR 4.4) und RNAV-Segmente der ENR 3.2; ungelesene Richtungen werden genannt, die Ablage wird abgelehnt, solange es welche gibt; Verfügbarkeit ungelesen',
        'puntos designados (ENR 4.4) y tramos RNAV de la ENR 3.2; los sentidos sin leer se dicen y el depósito se rechaza mientras los haya; disponibilidad sin leer'
      ),
      howto: L4(
        'Déposez le paquet complet de l’eAIP de la Slovénie avec « Choisir le fichier… » (un zip), puis reconstruisez la base. Vérifiez son édition auprès du fournisseur.',
        'Drop the complete eAIP package of Slovenia with “Choose the file…” (a zip), then rebuild the base. Check its edition with the publisher.',
        'Legen Sie das vollständige eAIP-Paket Sloweniens mit „Datei wählen…“ (ein Zip) ab und bauen Sie die Basis neu. Prüfen Sie die Ausgabe beim Herausgeber.',
        'Deposite el paquete completo del eAIP de Eslovenia con «Elegir el archivo…» (un zip) y reconstruya la base. Compruebe la edición con el editor.'
      ),
      licence: 'Slovenia Control (usage personnel)',
      personal: 'licence',
      hand: 'only',
      rank: 'primary',
      rhythm: 'editions',
      content: ['points', 'airways'],
      age: 'file'
    },
    albcontrol: {
      kind: 'manual',
      readable: true,
      label: L4('ALBCONTROL - AIP Albania', 'ALBCONTROL - AIP Albania', 'ALBCONTROL - AIP Albania', 'ALBCONTROL - AIP Albania'),
      gives: L4(
        'points désignés (ENR 4.4) et tronçons RNAV de l’ENR 3.2 ; ce qui n’est pas lu est dit ; disponibilité non lue',
        'designated points (ENR 4.4) and RNAV segments of ENR 3.2; what is not read is said; availability unread',
        'benannte Punkte (ENR 4.4) und RNAV-Segmente der ENR 3.2; was nicht gelesen wird, wird genannt; Verfügbarkeit ungelesen',
        'puntos designados (ENR 4.4) y tramos RNAV de la ENR 3.2; lo que no se lee se dice; disponibilidad sin leer'
      ),
      howto: L4(
        'Déposez le paquet complet de l’eAIP de l’Albanie avec « Choisir le fichier… » (un zip), puis reconstruisez la base. Vérifiez son édition auprès du fournisseur.',
        'Drop the complete eAIP package of Albania with “Choose the file…” (a zip), then rebuild the base. Check its edition with the publisher.',
        'Legen Sie das vollständige eAIP-Paket Albaniens mit „Datei wählen…“ (ein Zip) ab und bauen Sie die Basis neu. Prüfen Sie die Ausgabe beim Herausgeber.',
        'Deposite el paquete completo del eAIP de Albania con «Elegir el archivo…» (un zip) y reconstruya la base. Compruebe la edición con el editor.'
      ),
      licence: 'ALBCONTROL (usage personnel)',
      personal: 'licence',
      hand: 'only',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points', 'airways'],
      age: 'file'
    },
    kazaeronavigatsia: {
      kind: 'manual',
      readable: true,
      label: L4('Kazaeronavigatsia - AIP Kazakhstan', 'Kazaeronavigatsia - AIP Kazakhstan', 'Kazaeronavigatsia - AIP Kazakhstan',
        'Kazaeronavigatsia - AIP Kazakhstan'),
      gives: L4(
        'points désignés (ENR 4.4) et tronçons de voies (ENR 3), lus dans le paquet complet de l’eAIP ; ce qui n’est pas lu est dit ; disponibilité non lue',
        'designated points (ENR 4.4) and airway segments (ENR 3), read in the complete eAIP package; what is not read is said; availability unread',
        'benannte Punkte (ENR 4.4) und Streckenabschnitte (ENR 3), aus dem vollständigen eAIP-Paket gelesen; was nicht gelesen wird, wird genannt; Verfügbarkeit ungelesen',
        'puntos designados (ENR 4.4) y tramos de aerovías (ENR 3), leídos en el paquete completo del eAIP; lo que no se lee se dice; disponibilidad sin leer'
      ),
      howto: L4(
        'Déposez le paquet complet de l’eAIP du Kazakhstan avec « Choisir le fichier… » (un zip), puis reconstruisez la base. Vérifiez son édition auprès du fournisseur.',
        'Drop the complete eAIP package of Kazakhstan with “Choose the file…” (a zip), then rebuild the base. Check its edition with the publisher.',
        'Legen Sie das vollständige eAIP-Paket Kasachstans mit „Datei wählen…“ (ein Zip) ab und bauen Sie die Basis neu. Prüfen Sie die Ausgabe beim Herausgeber.',
        'Deposite el paquete completo del eAIP de Kazajistán con «Elegir el archivo…» (un zip) y reconstruya la base. Compruebe la edición con el editor.'
      ),
      licence: 'Kazaeronavigatsia (usage personnel)',
      personal: 'licence',
      hand: 'only',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points', 'airways'],
      age: 'file'
    },
    // Les routes et les points de l'eAIP public de France (HTML, ENR 3.2 et ENR 4.4 ; le profil frame/aerodb/sources/sia_eaip_html.json) : lues dans les cinq pages que « Mettre à jour » prend (tools/aero_fetch.py sia_pages, UNIQUEMENT si la case
    // d'usage personnel déclare cette source), ou dans le paquet complet de l'eAIP déposé ; ce que seul l'eAIP donne est marqué « en cours – à vérifier » (la fusion de shared/aero_sources.js).
    sia_eaip_html: {
      kind: 'manual',
      readable: true,
      label: L4('SIA - AIP France', 'SIA - AIP France', 'SIA - AIP France',
        'SIA - AIP France'
      ), // le libellé que le miroir du lanceur DÉRIVE du profil (publisher - AIP country : tools/regen/base_sources.py, K52) ; ce que la source donne est dit par `gives` et `howto`
      gives: L4(
        'points désignés (ENR 4.4) et tronçons de voies (ENR 3.2), lus dans les pages publiques de l’eAIP du SIA, avec leur sens ; ceux que seul l’eAIP donne sont marqués « en cours – à vérifier »',
        'designated points (ENR 4.4) and airway segments (ENR 3.2), read in the public pages of the SIA eAIP, with their direction; those that only the eAIP gives are marked “in progress – to check”',
        'benannte Punkte (ENR 4.4) und Streckenabschnitte (ENR 3.2), aus den öffentlichen Seiten des eAIP des SIA gelesen, mit ihrer Richtung; was nur das eAIP liefert, ist mit „in Arbeit – zu prüfen“ markiert',
        'puntos designados (ENR 4.4) y tramos de aerovías (ENR 3.2), leídos en las páginas públicas del eAIP del SIA, con su sentido; los que solo da el eAIP se marcan «en curso – por verificar»'
      ),
      howto: L4(
        'Les routes de l’eAIP de la France se lisent en usage personnel : cochez la case, puis « Mettre à jour » prend les cinq pages de l’eAIP du SIA (couverture, GEN 0.1, GEN 2.1, ENR 4.4, ENR 3.2) ; sans la case, rien n’est demandé. Vous pouvez aussi déposer le paquet complet de l’eAIP de France avec « Choisir le fichier… » (un zip), puis reconstruire la base.',
        'The routes of the eAIP of France are read under the personal-use box: tick it, then “Update” takes the five pages of the SIA eAIP (cover, GEN 0.1, GEN 2.1, ENR 4.4, ENR 3.2); without the box, nothing is asked for. You can also drop the complete eAIP package of France with “Choose the file…” (a zip), then rebuild the base.',
        'Die Strecken des eAIP von Frankreich werden unter dem Häkchen für die persönliche Nutzung gelesen: Häkchen setzen, dann holt „Aktualisieren“ die fünf Seiten des eAIP des SIA (Deckblatt, GEN 0.1, GEN 2.1, ENR 4.4, ENR 3.2); ohne das Häkchen wird nichts angefordert. Sie können auch das vollständige eAIP-Paket Frankreichs mit „Datei wählen…“ (ein Zip) ablegen und die Basis neu bauen.',
        'Las rutas del eAIP de Francia se leen bajo la casilla de uso personal: márquela y «Actualizar» toma las cinco páginas del eAIP del SIA (portada, GEN 0.1, GEN 2.1, ENR 4.4, ENR 3.2); sin la casilla no se pide nada. También puede depositar el paquete completo del eAIP de Francia con «Elegir el archivo…» (un zip) y reconstruir la base.'
      ),
      licence: 'SIA (usage personnel)',
      personal: 'licence',
      hand: 'only',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points', 'airways'],
      age: 'file'
    },
    lps: {
      kind: 'manual',
      readable: true,
      label: L4('Letove prevadzkove sluzby Slovenskej republiky - AIP SLOVAK REPUBLIC',
        'Letove prevadzkove sluzby Slovenskej republiky - AIP SLOVAK REPUBLIC',
        'Letove prevadzkove sluzby Slovenskej republiky - AIP SLOVAK REPUBLIC',
        'Letove prevadzkove sluzby Slovenskej republiky - AIP SLOVAK REPUBLIC'),
      gives: L4('points et tronçons RNAV de l’ENR 3.2, avec leur sens ; disponibilité non lue',
        'RNAV points and segments of ENR 3.2, with their direction; availability unread',
        'RNAV-Punkte und -Segmente der ENR 3.2 mit Richtung; Verfügbarkeit ungelesen',
        'puntos y tramos RNAV de la ENR 3.2, con su sentido; disponibilidad sin leer'),
      howto: L4(
        'Déposez le PDF de l’ENR 3.2 de la Slovaquie avec « Choisir le fichier… », puis reconstruisez la base. Vérifiez son édition auprès du fournisseur.',
        'Drop the ENR 3.2 PDF of Slovakia with “Choose the file…”, then rebuild the base. Check its edition with the publisher.',
        'Legen Sie das ENR-3.2-PDF der Slowakei mit „Datei wählen…“ ab und bauen Sie die Basis neu. Prüfen Sie die Ausgabe beim Herausgeber.',
        'Deposite el PDF de la ENR 3.2 de Eslovaquia con «Elegir el archivo…» y reconstruya la base. Compruebe la edición con el editor.'
      ),
      licence: 'LPS SR (usage personnel)',
      personal: 'licence',
      hand: 'only',
      rank: 'primary',
      rhythm: 'editions',
      content: ['points', 'airways'],
      age: 'file'
    },
    eans: {
      kind: 'download',
      provider: 'eans',
      args: [],
      readable: true,
      label: L4('EANS - AIP Estonia', 'EANS - AIP Estonia', 'EANS - AIP Estland', 'EANS - AIP Estonia'),
      gives: L4('points et tronçons RNAV de l’ENR 3.3, avec leur sens ; disponibilité non lue',
        'RNAV points and segments of ENR 3.3, with their direction; availability unread',
        'RNAV-Punkte und -Segmente der ENR 3.3 mit Richtung; Verfügbarkeit ungelesen',
        'puntos y tramos RNAV de la ENR 3.3, con su sentido; disponibilidad sin leer'),
      howto: L4(
        '« Mettre à jour » lit l’édition publique en vigueur chez EANS. Si le site refuse la prise, déposez le paquet ZIP complet avec « Choisir le fichier… ». Vérifiez son édition auprès du fournisseur.',
        '“Update” reads the current public issue from EANS. If the site refuses the capture, drop the complete ZIP package with “Choose the file…”. Check its edition with the publisher.',
        '„Aktualisieren“ liest die aktuelle öffentliche Ausgabe von EANS. Verweigert die Website den Abruf, legen Sie das vollständige ZIP-Paket mit „Datei wählen…“ ab. Prüfen Sie die Ausgabe beim Herausgeber.',
        '«Actualizar» lee la edición pública vigente de EANS. Si el sitio rechaza la descarga, deposite el paquete ZIP completo con «Elegir el archivo…». Compruebe la edición con el editor.'
      ),
      licence: 'EANS (usage personnel)',
      personal: 'licence',
      hand: 'fallback',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points', 'airways'],
      age: 'file'
    },
    // eAIP hors ligne de la Suède (LFV, « AIP_OFFLINE.zip » déposé dans Téléchargements) : « Mettre à jour » en lit l'ENR 4.4 (points) et l'ENR 3.2 (routes RNAV) sans déployer l'archive (tools/lfv_eaip.py) et écrit zones/se/lfv_se_enr_AAAAMMJJ.geojson.
    // Aucune condition de réutilisation dans l'archive (ES-GEN 0.1 : publié sous l'autorité de l'Agence suédoise des transports, produit par LFV) : usage personnel, en attendant la réponse de aip@lfv.se (SOG-0153 b)
    lfv: {
      kind: 'manual',
      readable: true,
      label: L4('LFV — AIP Suède (eAIP hors ligne : points ENR 4.4, routes RNAV ENR 3.2)',
        'LFV — Sweden AIP (offline eAIP: ENR 4.4 points, ENR 3.2 RNAV routes)',
        'LFV — AIP Schweden (Offline-eAIP: ENR-4.4-Punkte, ENR-3.2-RNAV-Strecken)',
        'LFV — AIP Suecia (eAIP sin conexión: puntos ENR 4.4, rutas RNAV ENR 3.2)'),
      gives: L4('points désignés (ENR 4.4), routes RNAV (ENR 3.2) ; pas les procédures SID / STAR, qui ne sont que sur cartes PDF',
        'designated points (ENR 4.4), RNAV routes (ENR 3.2); not the SID / STAR procedures, which are on PDF charts only',
        'benannte Punkte (ENR 4.4), RNAV-Strecken (ENR 3.2); nicht die Verfahren SID / STAR, die nur auf PDF-Karten stehen',
        'puntos designados (ENR 4.4), rutas RNAV (ENR 3.2); no los procedimientos SID / STAR, que solo están en cartas PDF'),
      link: 'https://aro.lfv.se/Editorial/View/IAIP?folderId=4',
      downloads: 'AIP_OFFLINE*.zip', // l'archive de l'eAIP hors ligne, prise dans Téléchargements ; seules quelques pages en sont lues (le zip pèse ~1 Go)
      howto: L4(
        'Télécharger l’eAIP hors ligne de la Suède (« AIP_OFFLINE.zip », environ 1 Go) sur le site de LFV et le laisser dans Téléchargements : « Mettre à jour » en lit les points et les routes sans le déployer. À refaire à chaque cycle AIRAC.',
        'Download the offline eAIP of Sweden (“AIP_OFFLINE.zip”, about 1 GB) from the LFV website and leave it in Downloads: “Update” reads its points and routes without unpacking it. To redo at each AIRAC cycle.',
        'Das Offline-eAIP von Schweden („AIP_OFFLINE.zip“, rund 1 GB) auf der LFV-Website herunterladen und im Download-Ordner lassen: „Aktualisieren“ liest Punkte und Strecken, ohne es zu entpacken. Bei jedem AIRAC-Zyklus zu wiederholen.',
        'Descargar el eAIP sin conexión de Suecia («AIP_OFFLINE.zip», unos 1 GB) del sitio de LFV y dejarlo en Descargas: «Actualizar» lee sus puntos y rutas sin descomprimirlo. A repetir en cada ciclo AIRAC.'
      ),
      licence: 'LFV (usage personnel)',
      personal: 'licence', // aucune condition de réutilisation trouvée : la case dit qu'elle ne vaut que pour un dépôt à soi
      hand: 'only',
      rank: 'primary',
      rhythm: 'airac',
      content: ['points', 'airways'],
      age: 'file'
    },
    faa: {
      publisher: 'FAA',
      kind: 'download',
      readable: true,
      provider: 'faa',
      args: ['sua', 'mtr', 'nasr'],
      label: L4('FAA — zones à usage spécial, routes militaires, points et voies (NASR)',
        'FAA — special use airspace, military routes, fixes and airways (NASR)',
        'FAA — Sonderlufträume, Militärrouten, Punkte und Luftstraßen (NASR)',
        'FAA — espacios de uso especial, rutas militares, puntos y aerovías (NASR)'),
      gives: L4('MOA, R, W, A, P ; routes MTR (IR, VR, SR) ; points, balises et voies aériennes (NASR, 28 jours)',
        'MOA, R, W, A, P; MTR routes (IR, VR, SR); fixes, navaids and airways (NASR, 28 days)'),
      licence: 'domaine public',
      hand: 'fallback',
      rank: 'primary',
      rhythm: 'airac',
      content: ['airspace', 'mil_routes', 'points', 'navaids', 'airways'],
      age: 'file'
    },
    faaclass: {
      publisher: 'FAA',
      kind: 'download',
      readable: true,
      provider: 'faa',
      args: ['class'],
      label: L4('FAA — classes d’espace (B, C, D, E)', 'FAA — airspace classes (B, C, D, E)', 'FAA — Luftraumklassen (B, C, D, E)',
        'FAA — clases de espacio (B, C, D, E)'),
      gives: L4('espaces contrôlés (gros fichier)', 'controlled airspace (large file)', 'kontrollierte Lufträume (große Datei)',
        'espacios controlados (archivo grande)'),
      licence: 'domaine public',
      hand: 'none',
      rank: 'primary',
      rhythm: 'airac',
      content: ['airspace'],
      age: 'file',
      off: true
    },
    nats: {
      publisher: 'NATS',
      kind: 'manual',
      readable: true,
      label: L4('NATS — AIP Royaume-Uni (AIXM 5.1)', 'NATS — UK AIP (AIXM 5.1)', 'NATS — AIP Vereinigtes Königreich (AIXM 5.1)',
        'NATS — AIP Reino Unido (AIXM 5.1)'),
      gives: L4('espaces, balises, points, aérodromes, routes ATS', 'airspace, navaids, points, aerodromes, ATS routes',
        'Lufträume, Funkfeuer, Punkte, Flugplätze, ATS-Strecken', 'espacios, radioayudas, puntos, aeródromos, rutas ATS'),
      src: 'natsData',
      link: 'https://nats-uk.ead-it.com/cms-nats/opencms/en/Publications/digital-datasets/',
      downloads: 'EG_*_DS_*_XML.zip', // ZIP NATS (AIP, obstacles, zones drones) pris dans Téléchargements par « Déposer les fichiers… »
      drop: 'xml', // SOG-0808: the V2 maintenance panel keeps only the XML files of a drop; it draws its drop button for a source that says so here, and sends every other one to Data
      howto: L4(
        'Inscription gratuite sur le site de NATS, puis télécharger le « UK ICAO AIP Dataset » (AIXM 5.1) et le déposer dans data/sia/zones/gb/. À refaire à chaque cycle AIRAC.',
        'Free registration on the NATS website, then download the “UK ICAO AIP Dataset” (AIXM 5.1) and drop it into data/sia/zones/gb/. To redo at each AIRAC cycle.',
        'Kostenlose Registrierung auf der NATS-Website, dann das „UK ICAO AIP Dataset“ (AIXM 5.1) herunterladen und in data/sia/zones/gb/ ablegen. Bei jedem AIRAC-Zyklus erneut.',
        'Registro gratuito en el sitio de NATS, luego descargar el «UK ICAO AIP Dataset» (AIXM 5.1) y depositarlo en data/sia/zones/gb/. A repetir en cada ciclo AIRAC.'
      ),
      licence: 'NATS (usage personnel)',
      personal: 'licence', // licence d'usage personnel : la case dit qu'elle ne vaut que pour un dépôt à soi
      hand: 'only',
      rank: 'primary',
      rhythm: 'airac',
      content: ['airspace', 'aerodromes', 'navaids', 'points', 'airways'],
      age: 'file'
    },
    // ENR 5.2 de la MILAIP britannique (adresse fixe, texte) : téléchargé et lu par le lanceur (tools/aero_fetch.py
    // ukmil → tools/ukmil_aip.py) ; zones/gb/ukmil_enr52.geojson (LFA, VATA, TVAA), ukmil_aara-tracks.xml (AARA)
    ukmil: {
      publisher: 'UK Military AIP',
      kind: 'download',
      provider: 'ukmil',
      args: [],
      readable: true,
      label: L4('UK Mil AIP — ENR 5.2 : basse altitude, VATA, ravitaillement (AARA)',
        'UK Mil AIP — ENR 5.2: low flying, VATA, air-to-air refuelling (AARA)',
        'UK Mil AIP — ENR 5.2: Tiefflug, VATA, Luftbetankung (AARA)',
        'UK Mil AIP — ENR 5.2: baja altura, VATA, reabastecimiento (AARA)'),
      gives: L4(
        'zones de vol à basse altitude (LFA, sol à 2000 ft AGL), Valley Aerial Tactics Area, zone d’évitement TVAA, axes de ravitaillement AARA (IP → CP)',
        'low flying areas (LFA, surface to 2000 ft AGL), Valley Aerial Tactics Area, TVAA avoidance area, AARA refuelling tracks (IP → CP)',
        'Tieffluggebiete (LFA, Boden bis 2000 ft AGL), Valley Aerial Tactics Area, Ausweichgebiet TVAA, Betankungsstrecken AARA (IP → CP)',
        'zonas de vuelo a baja altura (LFA, suelo a 2000 ft AGL), Valley Aerial Tactics Area, zona de evitación TVAA, ejes de reabastecimiento AARA (IP → CP)'
      ),
      src: 'ukMilAip',
      link: 'https://www.aidu.mod.uk/aip/aipVolumes.html',
      howto: L4(
        'PDF officiel en libre accès (Open Government Licence v3.0), téléchargé et lu par le lanceur ; contours décrits en toutes lettres approchés par des segments droits.',
        'Official freely available PDF (Open Government Licence v3.0), downloaded and read by the launcher; boundaries described in words approximated by straight segments.',
        'Offizielles frei zugängliches PDF (Open Government Licence v3.0), vom Starter heruntergeladen und gelesen; in Worten beschriebene Grenzen durch gerade Segmente angenähert.',
        'PDF oficial de libre acceso (Open Government Licence v3.0), descargado y leído por el lanzador; límites descritos con palabras aproximados por segmentos rectos.'
      ),
      licence: 'OGL v3.0',
      hand: 'fallback',
      rank: 'primary',
      rhythm: 'editions',
      content: ['airspace', 'aar_tracks'],
      age: 'file'
    },
    // ENR 5.1 de l’AIP de France (SOG-0462, lot B ; Q-0103 : l’utilisateur l’a admis) : UNE page de l’eAIP du SIA par cycle, lue par le lanceur (tools/aero_fetch.py enr51 → tools/sia_enr51.py) ;
    // zones/fr/enr51_fr_<cycle>.json, jointe aux R / D / P par la clé (nature du danger, organisme et conditions, tels que l’AIP les écrit)
    enr51: {
      kind: 'download',
      provider: 'enr51',
      args: [],
      readable: true,
      label: L4(
        'AIP de France (SIA) : ENR 5.1 et ENR 1.7 (et, sous la coche d’usage personnel, les routes et points de l’eAIP : ENR 3.2, ENR 4.4)',
        'AIP France (SIA): ENR 5.1 and ENR 1.7 (and, under the personal-use box, the routes and points of the eAIP: ENR 3.2, ENR 4.4)',
        'AIP Frankreich (SIA): ENR 5.1 und ENR 1.7 (und, unter dem Häkchen für die persönliche Nutzung, die Strecken und Punkte des eAIP: ENR 3.2, ENR 4.4)',
        'AIP de Francia (SIA): ENR 5.1 y ENR 1.7 (y, bajo la casilla de uso personal, las rutas y los puntos del eAIP: ENR 3.2, ENR 4.4)'
      ),
      gives: L4(
        'La page ENR 5.1 de l’eAIP du SIA, lue une fois par cycle : pour chaque zone P / R / D de France, la nature du danger, l’organisme et les conditions de pénétration, tels que l’AIP les écrit (jamais traduits) ; et la page ENR 1.7 (SOG-0530) : le tableau des niveaux de croisière, lu pour le contrôle du niveau ; et, sous la coche d’usage personnel, les routes et les points de l’eAIP (ENR 3.2 et ENR 4.4), qui complètent le fichier XML du SIA : ceux que seul l’eAIP donne sont marqués « en cours – à vérifier ».',
        'The ENR 5.1 page of the SIA eAIP, read once per cycle: for each P / R / D area of France, the nature of the danger, the authority and the penetration conditions, as the AIP words them (never translated); and the ENR 1.7 page (SOG-0530): the table of cruising levels, read for the level check; and, under the personal-use box, the routes and points of the eAIP (ENR 3.2 and ENR 4.4), which complete the SIA XML file: those that only the eAIP gives are marked “in progress – to check”.',
        'Die ENR-5.1-Seite des eAIP des SIA, einmal pro Zyklus gelesen: für jedes P-/R-/D-Gebiet Frankreichs die Art der Gefahr, die Stelle und die Einflugbedingungen, wie das AIP sie schreibt (nie übersetzt); und die Seite ENR 1.7 (SOG-0530): die Tabelle der Reiseflugebenen, gelesen für die Prüfung der Flugfläche; und, unter dem Häkchen für die persönliche Nutzung, die Strecken und Punkte des eAIP (ENR 3.2 und ENR 4.4), die die XML-Datei des SIA ergänzen: Was nur das eAIP liefert, ist mit „in Arbeit – zu prüfen“ markiert.',
        'La página ENR 5.1 del eAIP del SIA, leída una vez por ciclo: para cada zona P / R / D de Francia, la naturaleza del peligro, el organismo y las condiciones de penetración, tal como las escribe el AIP (nunca traducidos); y la página ENR 1.7 (SOG-0530): la tabla de niveles de crucero, leída para el control del nivel; y, bajo la casilla de uso personal, las rutas y los puntos del eAIP (ENR 3.2 y ENR 4.4), que completan el archivo XML del SIA: los que solo da el eAIP se marcan «en curso – por verificar».'
      ),
      src: 'enr51',
      link: 'https://www.sia.aviation-civile.gouv.fr/',
      howto: L4(
        'Pages publiques de l’eAIP du SIA (le même site que les procédures), lues par le lanceur à chaque cycle AIRAC : ENR 5.1 et ENR 1.7, jamais d’aspiration. Sous la coche d’usage personnel, cinq pages de plus pour les routes et les points (couverture, GEN 0.1, GEN 2.1, ENR 4.4, ENR 3.2) ; si l’une des cinq échoue, aucune n’est prise et la base se construit sans ces routes. Sans la coche : aucune de ces cinq pages n’est demandée.',
        'Public pages of the SIA eAIP (the same site as the procedures), read by the launcher at each AIRAC cycle: ENR 5.1 and ENR 1.7, never a bulk download. Under the personal-use box, five more pages for the routes and points (cover, GEN 0.1, GEN 2.1, ENR 4.4, ENR 3.2); if one of the five fails, none is taken and the base is built without these routes. Without the box: none of these five pages is asked for.',
        'Öffentliche Seiten des eAIP des SIA (dieselbe Site wie die Verfahren), vom Starter bei jedem AIRAC-Zyklus gelesen: ENR 5.1 und ENR 1.7, nie ein Massen-Download. Unter dem Häkchen für die persönliche Nutzung fünf weitere Seiten für die Strecken und Punkte (Deckblatt, GEN 0.1, GEN 2.1, ENR 4.4, ENR 3.2); schlägt eine der fünf fehl, wird keine übernommen und die Basis entsteht ohne diese Strecken. Ohne das Häkchen wird keine dieser fünf Seiten angefordert.',
        'Páginas públicas del eAIP del SIA (el mismo sitio que los procedimientos), leídas por el lanzador en cada ciclo AIRAC: ENR 5.1 y ENR 1.7, nunca una descarga masiva. Bajo la casilla de uso personal, cinco páginas más para las rutas y los puntos (portada, GEN 0.1, GEN 2.1, ENR 4.4, ENR 3.2); si una de las cinco falla, no se toma ninguna y la base se construye sin estas rutas. Sin la casilla: no se pide ninguna de estas cinco páginas.'
      ),
      licence: 'SIA (source citée)',
      hand: 'none',
      rank: 'primary',
      rhythm: 'airac',
      content: ['airspace'],
      age: 'file'
    },
    // Données ATS de l’Allemagne (DFS « AIP Datasets », jeux « ED Routes », « ED Waypoints », « ED Navaids » et « ED Airspace StrokedBorders », AIXM 5.1, CC BY 4.0, crédit DFS) : téléchargées par le lanceur
    // (tools/aero_fetch.py dfs), somme SHA-512 de chaque jeu vérifiée ; zones/de/dfs_ED_Routes.xml, dfs_ED_Waypoints.xml, dfs_ED_Navaids.xml, dfs_ED_Airspace.xml, dfs_ED_AirportHeliport.xml, dfs_ED_Runway.xml (lus par AeroSources.aixm5 :
    // les extrémités des tronçons sont nommées par la référence, les points ICAO et les balises les placent, les espaces ont leur table de types, les terrains à indicatif OACI et leurs pistes viennent de deux fichiers lus l'un après l'autre) ; pas les SID/STAR (ED Procedure : travail du lanceur à part)
    dfs: {
      publisher: 'DFS',
      kind: 'download',
      provider: 'dfs',
      args: [],
      readable: true,
      label: L4(
        'DFS — routes ATS, points, balises, espaces, terrains et pistes de l’Allemagne (AIXM 5.1, jeux « ED Routes », « ED Waypoints », « ED Navaids », « ED Airspace », « ED AirportHeliport », « ED Runway »)',
        'DFS — Germany ATS routes, points, navaids, airspaces, aerodromes and runways (AIXM 5.1, datasets “ED Routes”, “ED Waypoints”, “ED Navaids”, “ED Airspace”, “ED AirportHeliport”, “ED Runway”)',
        'DFS — ATS-Strecken, Punkte, Funkfeuer, Lufträume, Flugplätze und Pisten Deutschlands (AIXM 5.1, Datensätze „ED Routes“, „ED Waypoints“, „ED Navaids“, „ED Airspace“, „ED AirportHeliport“, „ED Runway“)',
        'DFS — rutas ATS, puntos, ayudas, espacios, aeródromos y pistas de Alemania (AIXM 5.1, conjuntos «ED Routes», «ED Waypoints», «ED Navaids», «ED Airspace», «ED AirportHeliport», «ED Runway»)'
      ),
      gives: L4(
        'routes ATS (airways) avec leurs niveaux et leur sens, les points de report ICAO, les balises (VOR, NDB, DME) qui les placent et les espaces aériens (CTR, TMA, R, D, RMZ, TMZ, ATZ), les terrains à indicatif OACI (aérodromes, hélistations) avec leur plus longue piste en dur',
        'ATS routes (airways) with their levels and direction, the ICAO reporting points, the navaids (VOR, NDB, DME) that place them and the airspaces (CTR, TMA, R, D, RMZ, TMZ, ATZ), the aerodromes and heliports with an ICAO indicator and their longest hard runway',
        'ATS-Strecken (Airways) mit Flugflächen und Richtung, die ICAO-Meldepunkte, die Funkfeuer (VOR, NDB, DME), die sie verorten, und die Lufträume (CTR, TMA, R, D, RMZ, TMZ, ATZ), die Flugplätze und Hubschrauberlandeplätze mit ICAO-Kennung und ihre längste befestigte Piste',
        'rutas ATS (aerovías) con sus niveles y sentido, los puntos de notificación OACI, las ayudas (VOR, NDB, DME) que las sitúan y los espacios aéreos (CTR, TMA, R, D, RMZ, TMZ, ATZ), los aeródromos y helipuertos con indicativo OACI y su pista dura más larga'
      ),
      src: 'dfsRoutes',
      link: 'https://aip.dfs.de/datasets/',
      howto: L4(
        'Données DFS en libre accès (CC BY 4.0, crédit DFS), téléchargées par le lanceur ; l’amendement en vigueur, vérifié par sa somme SHA-512.',
        'DFS data freely available (CC BY 4.0, credit DFS), downloaded by the launcher; the amendment in force, checked by its SHA-512 sum.',
        'DFS-Daten frei zugänglich (CC BY 4.0, Quellenangabe DFS), vom Starter heruntergeladen; die gültige Änderung, durch ihre SHA-512-Summe geprüft.',
        'Datos de DFS de libre acceso (CC BY 4.0, crédito DFS), descargados por el lanzador; la enmienda vigente, verificada por su suma SHA-512.'
      ),
      licence: 'CC BY 4.0 (DFS)',
      hand: 'none',
      rank: 'primary',
      rhythm: 'airac',
      content: ['airspace', 'aerodromes', 'points', 'navaids', 'airways'],
      age: 'file'
    },
    // Designated Airspace Handbook (TP 1820, tous les 56 jours, nom daté lu sur la page des guides) : téléchargé et lu par
    // le lanceur (tools/aero_fetch.py navcan → tools/navcan_dah.py) ; zones/ca/navcan_dah.geojson (CYD, CYR, CYA)
    navcan: {
      publisher: 'NAV CANADA',
      kind: 'download',
      provider: 'navcan',
      args: [],
      readable: true,
      label: L4('NAV CANADA — manuel des espaces aériens désignés (DAH)',
        'NAV CANADA — Designated Airspace Handbook (DAH)',
        'NAV CANADA — Designated Airspace Handbook (DAH)',
        'NAV CANADA — Designated Airspace Handbook (DAH)'),
      gives: L4(
        'zones dangereuses (CYD), réglementées (CYR), consultatives (CYA : opérations militaires, voltige, école, parachutage, vol à voile…), avec limites verticales, horaires et organisme de contrôle',
        'danger (CYD), restricted (CYR) and advisory areas (CYA: military operations, aerobatics, training, parachuting, soaring…), with vertical limits, times and controlling agency',
        'Gefahrengebiete (CYD), Flugbeschränkungsgebiete (CYR) und Advisory Areas (CYA: militärischer Flugbetrieb, Kunstflug, Schulung, Fallschirmspringen, Segelflug…), mit Höhengrenzen, Zeiten und Kontrollstelle',
        'zonas peligrosas (CYD), restringidas (CYR) y de aviso (CYA: operaciones militares, acrobacia, escuela, paracaidismo, vuelo a vela…), con límites verticales, horarios y dependencia de control'
      ),
      src: 'navcanAip',
      link: 'https://www.navcanada.ca/en/aeronautical-information/operational-guides.aspx',
      howto: L4(
        'Le DAH (PDF officiel gratuit, édition en vigueur tous les 56 jours, page des guides opérationnels) se télécharge et se lit tout seul : bouton Télécharger, rien à déposer ; il se refait à chaque édition. L\'AIP Canada (ENR, AD, SUP ; page aip-canada) n\'est PAS lu : texte courant sans table lisible, les données numériques de NAV CANADA sont vendues sous licence ; inutile de le télécharger.',
        'The DAH (free official PDF, current edition every 56 days, operational guides page) is downloaded and read by itself: Download button, nothing to drop in; it is redone at each edition. AIP Canada (ENR, AD, SUP; aip-canada page) is NOT read: running text without a readable table, NAV CANADA digital data are sold under licence; no need to download it.',
        'Das DAH (kostenloses offizielles PDF, gültige Ausgabe alle 56 Tage, Seite der Betriebshandbücher) wird von selbst heruntergeladen und gelesen: Schaltfläche Herunterladen, nichts abzulegen; bei jeder Ausgabe neu. Das AIP Canada (ENR, AD, SUP; Seite aip-canada) wird NICHT gelesen: Fließtext ohne lesbare Tabelle, die digitalen Daten von NAV CANADA werden unter Lizenz verkauft; es muss nicht heruntergeladen werden.',
        'El DAH (PDF oficial gratuito, edición vigente cada 56 días, página de guías operativas) se descarga y se lee solo: botón Descargar, nada que depositar; se repite en cada edición. El AIP Canadá (ENR, AD, SUP; página aip-canada) NO se lee: texto corrido sin tabla legible, los datos digitales de NAV CANADA se venden bajo licencia; no hace falta descargarlo.'
      ),
      licence: 'NAV CANADA',
      hand: 'none',
      rank: 'primary',
      rhythm: 'editions',
      content: [],
      age: 'file'
    },
    // tracks NAT du jour (système de routes organisées de l'Atlantique Nord, deux fois par jour) : message de Shanwick et
    // de Gander publié par la FAA, téléchargé et lu par le lanceur (tools/aero_fetch.py nat) → zones/nat/nat_tracks.json
    nat: {
      kind: 'download',
      provider: 'nat',
      args: [],
      readable: true,
      label: L4('Tracks NAT du jour (Shanwick, Gander)', 'Today’s NAT tracks (Shanwick, Gander)',
        'NAT-Tracks des Tages (Shanwick, Gander)', 'Tracks NAT del día (Shanwick, Gander)'),
      gives: L4('routes organisées de l’Atlantique Nord en vigueur : lettre, points, niveaux est et ouest, validité',
        'organised North Atlantic tracks in force: letter, points, eastbound and westbound levels, validity',
        'gültige organisierte Nordatlantik-Strecken: Buchstabe, Punkte, Flugflächen ost- und westwärts, Gültigkeit',
        'rutas organizadas del Atlántico Norte en vigor: letra, puntos, niveles este y oeste, validez'),
      link: 'https://nms.aim.faa.gov/nat',
      howto: L4(
        'Message NAT publié par la FAA, téléchargé par le lanceur ; les tracks changent deux fois par jour : à retélécharger avant chaque vol transatlantique. Les points nommés (entrées et sorties océaniques) sont placés d’après la source X-Plane de la zone.',
        'NAT message published by the FAA, downloaded by the launcher; the tracks change twice a day: download again before each transatlantic flight. Named points (oceanic entries and exits) are placed from the X-Plane source of the zone.',
        'Von der FAA veröffentlichte NAT-Meldung, vom Starter heruntergeladen; die Tracks ändern sich zweimal täglich: vor jedem Transatlantikflug neu herunterladen. Benannte Punkte (ozeanische Ein- und Ausflugpunkte) werden nach der X-Plane-Quelle der Zone platziert.',
        'Mensaje NAT publicado por la FAA, descargado por el lanzador; los tracks cambian dos veces al día: volver a descargar antes de cada vuelo transatlántico. Los puntos con nombre (entradas y salidas oceánicas) se sitúan según la fuente X-Plane de la zona.'
      ),
      licence: 'FAA (domaine public)',
      hand: 'none',
      rank: 'primary',
      rhythm: 'daily',
      content: ['nat_tracks'],
      age: 'nat'
    },
    xplane: {
      publisher: 'X-Plane',
      kind: 'local',
      global: true,
      readable: true,
      label: L4('X-Plane — données de navigation du simulateur', 'X-Plane — simulator navigation data',
        'X-Plane — Navigationsdaten des Simulators', 'X-Plane — datos de navegación del simulador'),
      gives: L4('espaces (OpenAir), balises, points, voies aériennes, grille MORA ; découpés aux contours de la zone',
        'airspace (OpenAir), navaids, fixes, airways, MORA grid; cut to the zone outline',
        'Lufträume (OpenAir), Funkfeuer, Punkte, Luftstraßen, MORA-Gitter; auf die Zone zugeschnitten',
        'espacios (OpenAir), radioayudas, puntos, aerovías, rejilla MORA; recortados al contorno de la zona'),
      howto: L4(
        'Choisir une fois le dossier d’installation d’X-Plane (bouton ci-dessous). Données de navigation d’X-Plane ou de Navigraph : usage personnel ; à publier dans le dépôt de données seulement s’il n’est utilisé que par vous.',
        'Choose the X-Plane installation folder once (button below). X-Plane or Navigraph navigation data: personal use; publish them to the data repository only if it is used by you alone.',
        'Den Installationsordner von X-Plane einmal wählen (Schaltfläche unten). Navigationsdaten von X-Plane oder Navigraph: persönliche Nutzung; nur dann im Datenrepository veröffentlichen, wenn es allein von Ihnen genutzt wird.',
        'Elija una vez la carpeta de instalación de X-Plane (botón de abajo). Datos de navegación de X-Plane o de Navigraph: uso personal; publíquelos en el repositorio de datos solo si lo usa únicamente usted.'
      ),
      licence: 'GPL (Laminar) / Navigraph (personnel)',
      personal: 'xplane', // données du simulateur (et Navigraph) : la case dit qu'elle ne vaut que pour un dépôt à soi
      hand: 'none',
      rank: 'secondary',
      rhythm: 'none',
      content: ['airspace', 'navaids', 'points', 'airways', 'mora'],
      age: 'xplane'
    },
    mora: {
      kind: 'computed',
      readable: true,
      label: L4('MORA calculée (relief, sommets OpenStreetMap, obstacles)', 'Computed MORA (terrain, OpenStreetMap peaks, obstacles)',
        'Berechnete MORA (Relief, OSM-Gipfel, Hindernisse)', 'MORA calculada (relieve, cumbres OSM, obstáculos)'),
      gives: L4('grille MORA de la zone (mora.csv) ; ODbL pour la part OpenStreetMap',
        'MORA grid of the zone (mora.csv); ODbL for the OpenStreetMap part'),
      licence: 'ODbL (part OSM)',
      hand: 'none',
      rank: 'secondary',
      rhythm: 'none',
      content: ['mora'],
      age: 'file'
    }
  };
  // Toutes les zones du monde (un pays par zone : contours et noms de shared/carto/aero_zones_geo.js) : openAIP (export du
  // pays), MORA calculée et X-Plane partout ; sources propres à certains pays en tête de liste
  const COMMON = ['openaip', 'mora', 'xplane'];
  // zones hors pays (shared/carto/aero_zones_geo.js, OCEANIC de tools/build_aero_zones.py) : leurs seules sources
  const OWN = {
    nat: ['nat', 'xplane']
  };
  /** Sources d'une zone : les siennes (zone océanique), sinon celles du pays puis les communes. */
  const sourcesOf = id => OWN[id] || [...(EXTRA[id] || []), ...COMMON];
  const EXTRA = {
    fr: ['sia', 'sia_eaip_html', 'dircam',
      'enr51'
    ], // l'ordre que le miroir du lanceur DÉRIVE (les sources qu'un profil déclare d'abord, K52)
    de: ['dfs'],
    gb: ['nats', 'ukmil'],
    es: ['enaire'],
    ie: ['airnav'],
    se: ['lfv'],
    pt: ['navpt'],
    is: ['avians'],
    be: ['aimbe'],
    dk: ['naviair'],
    it: ['enav'],
    ch: ['skyguide'],
    at: ['austrocontrol'],
    fi: ['fintraffic'],
    lv: ['lgs'],
    no: ['avinor'],
    nl: ['lvnl'],
    ee: ['eans'],
    lt: ['anslt'],
    cz: ['anscr'],
    sk: ['lps'],
    si: ['sloveniacontrol'],
    al: ['albcontrol'],
    kz: ['kazaeronavigatsia'],
    hu: ['hungarocontrol'],
    us: ['faa', 'faaclass'],
    ca: ['navcan']
  };
  let cache = null;
  /** Zones { id, name: [fr, en, de, es], sources, openaip } (construites une fois les contours chargés). */
  function zones() {
    const g = window.AERO_ZONES_GEO;
    if (cache && cache.geo === g) return cache.list;
    const list = Object.entries(g || {}).map(([id, z]) => ({
      id,
      name: z.n,
      sources: sourcesOf(id),
      openaip: [id]
    }));
    cache = {
      geo: g,
      list,
      by: Object.fromEntries(list.map(z => [z.id, z]))
    };
    return list;
  }
  /** Zone d'identifiant id ; zone de repli (nom = id en majuscules, sources communes et propres au pays) si les
   *  contours ne la connaissent pas. */
  const byIdOf = id => (zones(), cache?.by?.[id]) || {
    id,
    name: [id.toUpperCase()],
    sources: sourcesOf(id),
    openaip: [id]
  };

  // ---------------------------------------------------------------- réglages
  // réglages relus pour chaque fichier de la base (fileWanted, isOn, srcOn : plus de mille fois à l'ouverture de
  // Paramètres › Maintenance) : analyse gardée tant que le texte de la clé ne change pas
  let memo = null;
  const read = () => {
    let raw = null;
    try {
      raw = localStorage.getItem(KEY);
    } catch {
      return null;
    }
    if (memo?.raw !== raw) {
      let value = null;
      try {
        value = JSON.parse(raw || 'null');
      } catch {
        /* illisible : réglages par défaut */
      }
      memo = {
        raw,
        value
      };
    }
    return memo.value;
  };
  /** Réglages ; par défaut (jamais réglés) : France active (anciens réglages aeroSources:v1 repris s'ils existent). */
  function settings() {
    const s = read();
    if (s) return {
      on: s.on || {},
      src: s.src || {}
    };
    let old = null;
    try {
      old = JSON.parse(localStorage.getItem('aeroSources:v1') || 'null');
    } catch {
      /* illisible */
    }
    const on = {
      fr: old?.enabled?.sia !== false
    };
    for (const cc of String(old?.enabled?.openaip ? old.openaipCountries || '' : '').split(/\s+/).filter(Boolean)) {
      if (cc) on[cc] = true;
    }
    return {
      on,
      src: {}
    };
  }
  /** Enregistre les réglages s dans aeroZones:v1 (erreur de stockage ignorée), émet « aero-zones-change » et renvoie s. */
  const save = s => {
    try {
      localStorage.setItem(KEY, JSON.stringify(s));
    } catch {
      /* stockage refusé */
    }
    window.dispatchEvent(new CustomEvent('aero-zones-change', {
      detail: s
    }));
    return s;
  };
  const isOn = (zone, s = settings()) => !!s.on[zone];
  /** Source cochée dans la zone (cochée par défaut, sauf les sources marquées off). */
  const srcOn = (zone, src, s = settings()) => s.src[zone]?.[src] ?? !SOURCES[src]?.off;
  /** Active ou désactive une zone, enregistre et renvoie les réglages. */
  const setZone = (zone, on) => {
    const s = structuredClone(settings()); // copie : l'analyse mémorisée reste intacte jusqu'à l'écriture
    s.on[zone] = !!on;
    return save(s);
  };
  /** Coche ou décoche la source src dans la zone, enregistre et renvoie les réglages. */
  const setSource = (zone, src, on) => {
    const s = structuredClone(settings());
    (s.src[zone] ||= {})[src] = !!on;
    return save(s);
  };

  // ---------------------------------------------------------------- fichiers → zone et source
  const SIA_ROOT = /^(AIXM4\.5_all_FR_OM_|XML_SIA_|sia-airspaces-)\d{4}-\d{2}-\d{2}\.xml$/i;
  /** Zone et source d'un fichier du dossier SIA (chemin relatif : « openaip/gb_asp.geojson ») ; null si inconnu. */
  function fileSource(rel) {
    const p = String(rel).replace(/\\/g, '/'),
      name = p.split('/').pop();
    if (!p.includes('/')) {
      if (SIA_ROOT.test(name)) return {
        zone: 'fr',
        source: 'sia'
      };
      if (/^miam-enr-5-7-tracks\.xml$/i.test(name)) return {
        zone: 'fr',
        source: 'dircam'
      };
      if (/^mora\.csv$/i.test(name)) return {
        zone: '*',
        source: 'mora'
      };
      return null;
    }
    const [dir, sub] = p.split('/');
    if (dir === 'openaip') {
      const cc = /^([a-z]{2})_/i.exec(name)?.[1]?.toLowerCase();
      return cc ? {
        zone: cc,
        source: 'openaip'
      } : null;
    }
    if (dir === 'aixm5' && /^LE_/i.test(name)) return {
      zone: 'es',
      source: 'enaire'
    };
    if (dir === 'geojson' && /^faa_class/i.test(name)) return {
      zone: 'us',
      source: 'faaclass'
    };
    if (dir === 'geojson' && /^faa_/i.test(name)) return {
      zone: 'us',
      source: 'faa'
    };
    // zones/<zone>/<source>_… : fichier d'une source nommée (ukmil_…) ; sinon la source déposée à la main de la zone
    const pre = /^([a-z][a-z0-9]*)[_-]/i.exec(name)?.[1]?.toLowerCase(); // SOG-0462 : un chiffre peut suivre (« enr51_fr_… »)
    if (dir === 'zones' && sub && pre && byIdOf(sub).sources.includes(pre)) return {
      zone: sub,
      source: pre
    };
    if (dir === 'zones' && sub) return {
      zone: sub,
      source: byIdOf(sub).sources.find(s => SOURCES[s].kind === 'manual' && s !== 'sia') || 'manual'
    };
    return null;
  }
  // SOG-0789 : l'éditeur d'un espace. Son nom court est le champ `publisher` d'une source (le nom propre, sans format ni pays, le même dans les quatre langues ;
  // vérifié sur le catalogue). Il ne se donne qu'à un fichier dont le NOM désigne la source : jamais par le repli de fileSource (un fichier inconnu de
  // zones/gb/ n'est pas « NATS »), ni d'après son format.
  const NATS_DATASET = /^EG_AIP_/i; // le jeu « UK ICAO AIP Dataset » sous le nom que NATS lui donne
  /** Source que le nom du fichier désigne (chemin relatif au dossier SIA) ; '' si le nom n'en désigne aucune. */
  function namedSource(rel) {
    const p = String(rel).replace(/\\/g, '/'),
      name = p.split('/').pop();
    if (!p.includes('/')) return SIA_ROOT.test(name) ? 'sia' : '';
    const [dir, sub] = p.split('/');
    if (dir !== 'zones') return fileSource(p)?.source || ''; // aixm5/, geojson/, openaip/ : fileSource n'y a pas de repli
    if (sub === 'gb' && NATS_DATASET.test(name)) return 'nats';
    const pre = /^([a-z][a-z0-9]*)[_-]/i.exec(name)?.[1]?.toLowerCase();
    return pre && byIdOf(sub).sources.includes(pre) ? pre : '';
  }
  /** Nom court de l'éditeur d'un fichier ; '' quand son nom n'en désigne aucun. */
  const publisherOf = rel => SOURCES[namedSource(rel)]?.publisher || '';
  /** Vrai si le fichier entre dans la base : sa zone est active et sa source y est cochée. */
  function fileWanted(rel, s = settings()) {
    const fs = fileSource(rel);
    if (!fs) return false;
    if (fs.zone === '*') return Object.keys(s.on).some(id => isOn(id, s) && srcOn(id, fs.source, s));
    return isOn(fs.zone, s) && srcOn(fs.zone, fs.source, s);
  }

  // ---------------------------------------------------------------- géométrie
  const geo = () => window.AERO_ZONES_GEO || {};
  const ringsOf = id => geo()[id]?.r || [];
  /** Point dans un contour [[lon, lat]…]. */
  const inRing = (ring, lon, lat) => {
    let inside = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [xi, yi] = ring[i], [xj, yj] = ring[j];
      if ((yi > lat) !== (yj > lat) && lon < (xj - xi) * (lat - yi) / (yj - yi) + xi) inside = !inside;
    }
    return inside;
  };
  /** Cadre { w, e, s, n } (degrés) englobant tous les sommets [lon, lat] des contours donnés. */
  const bboxOf = rings => {
    let w = 180,
      e = -180,
      s = 90,
      n = -90;
    for (const r of rings)
      for (const [x, y] of r) {
        w = Math.min(w, x);
        e = Math.max(e, x);
        s = Math.min(s, y);
        n = Math.max(n, y);
      }
    return {
      w,
      e,
      s,
      n
    };
  };
  /** Test « point dans une des zones » (lat, lon), marge en degrés (côtes, eaux territoriales, espaces au large). */
  function inZones(zoneIds, margin = .5) {
    const parts = zoneIds.flatMap(id => ringsOf(id).map(r => ({
      r,
      b: bboxOf([r])
    })));
    return (lat, lon) => parts.some(({
      r,
      b
    }) => lon >= b.w - margin && lon <= b.e + margin && lat >= b.s - margin && lat <= b.n + margin && (inRing(r, lon, lat) || margin >
      0 && [
        [margin, 0],
        [-margin, 0],
        [0, margin],
        [0, -margin]
      ].some(([dx, dy]) => inRing(r, lon + dx, lat + dy))));
  }
  /** Cases d'un degré d'une zone (centre de la case dans un de ses contours) : Set « lat|lon » (degrés entiers du
   *  coin sud-ouest), par balayage des lignes (intersections des arêtes avec chaque parallèle à mi-degré) — coût du
   *  nombre de sommets, pas du nombre de cases ; gardé par zone. */
  const cellsCache = new Map();

  /** Cases de la zone id (Set « lat|lon » décrit ci-dessus), calculées au premier appel puis lues dans cellsCache. */
  function cellsOf(id) {
    if (cellsCache.has(id)) return cellsCache.get(id);
    const out = new Set();
    for (const r of ringsOf(id)) {
      const rows = new Map(); // ligne (lat entière) → abscisses des intersections
      for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
        const [x1, y1] = r[j], [x2, y2] = r[i];
        if (y1 === y2) continue;
        const lo = Math.min(y1, y2),
          hi = Math.max(y1, y2);
        for (let la = Math.ceil(lo - .5); la + .5 < hi; la++) {
          const y = la + .5;
          if (y < lo) continue;
          (rows.get(la) || rows.set(la, []).get(la)).push(x1 + (y - y1) * (x2 - x1) / (y2 - y1));
        }
      }
      for (const [la, xs] of rows) {
        xs.sort((a, b) => a - b);
        for (let k = 0; k + 1 < xs.length; k += 2)
          for (let lo = Math.ceil(xs[k] - .5); lo + .5 <= xs[k + 1]; lo++) out.add(`${la}|${lo}`);
      }
    }
    cellsCache.set(id, out);
    return out;
  }
  /** Cadre d'une zone (tous ses contours). */
  const zoneBox = id => bboxOf(ringsOf(id));
  /** Cadres d'une zone en degrés entiers, un par contour, regroupés s'ils se touchent (calcul de la MORA : la France
   *  et son outre-mer donnent quelques petits cadres, pas un cadre couvrant le monde). */
  function zoneBoxes(id) {
    let boxes = ringsOf(id).map(r => {
      const b = bboxOf([r]);
      return {
        s: Math.floor(b.s),
        n: Math.ceil(b.n),
        w: Math.floor(b.w),
        e: Math.ceil(b.e)
      };
    });
    for (let merged = true; merged;) {
      merged = false;
      for (let i = 0; i < boxes.length && !merged; i++)
        for (let j = i + 1; j < boxes.length; j++) {
          const a = boxes[i],
            b = boxes[j];
          if (a.w <= b.e && b.w <= a.e && a.s <= b.n && b.s <= a.n) {
            boxes[i] = {
              s: Math.min(a.s, b.s),
              n: Math.max(a.n, b.n),
              w: Math.min(a.w, b.w),
              e: Math.max(a.e, b.e)
            };
            boxes.splice(j, 1);
            merged = true;
            break;
          }
        }
    }
    return boxes;
  }
  /** Adresse d'une source : réglage « Sources externes » (Paramètres › Installation, RepositoryNav.source) s'il existe,
   *  sinon l'adresse du catalogue. */
  const linkOf = id => {
    const S = SOURCES[id];
    return (S?.src && window.RepositoryNav?.source?.(S.src)) || S?.link || '';
  };

  window.AeroZones = {
    KEY,
    SOURCES,
    zones,
    byId: byIdOf,
    ringsOf,
    settings,
    save,
    isOn,
    srcOn,
    setZone,
    setSource,
    fileSource,
    publisherOf,
    fileWanted,
    inZones,
    zoneBox,
    zoneBoxes,
    cellsOf,
    linkOf,
    bboxOf
  };
})();
