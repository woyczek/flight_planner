(() => {
  'use strict';
  // V3 frame — squelette d'une application (frame/SPEC.md § 3, frame/INTEGRATION.md) : l'appli Pilote.
  //   · navigation : un verbe court par module (sept au plus), colonne à gauche sur écran ; sur téléphone, une barre d'onglets en bas (APP.tabs : Préparer · Carte · CR
  //     · Vols · Météo, un onglet = un groupe de modules ; Réglages est le ⚙ de l'en-tête) ; l'adresse (#module, #module?clé=valeur : la suite après « ? » est donnée
  //     au module en ctx.query) suffit à revenir sur un écran ; écrans du cadre : #conflicts, #settings (#device : ancien nom, même écran) ;
  //   · chargeur : modules/<id>/module.js chargé à la demande (import(), À L'OUVERTURE du module seulement ; la meta est lue dans modules/<id>/meta.js, SOG-0728), qui exporte meta, mount(el, ctx) et unmount() ; ctx = { data (adaptateur de la couche de
  //     données, préfixes déclarés dans meta), aerodb (service unique), t, lang, notify, dismissNote, ask, askText, writeFailure, writeFailText, memoryOnly, net,
  //     identity et airline (lecture seule), query } ; un module ne charge aucune feuille de style globale : il se sert des jetons du cadre (frame/frame.css, --sog-…)
  //     ;
  //   · synchronisation : bouton avec son état (à jour, n en attente, en cours, hors ligne, conflits, erreur, cet appareil seul) ; clic : synchroniser, ou l'écran des
  //     conflits s'il y en a ;
  //   · transport : page servie par un lanceur → son data/ est le stockage de l'appareil (lanceur ; échange git seulement si « plusieurs appareils » ou « plusieurs
  //     utilisateurs » est coché dans device/usages.json, écrit par l'écran des réglages) ; sans lanceur : aucun usage d'échange coché → local seul, sinon GitHub s'il
  //     est réglé ;
  //   · identité (device/identity.json : trigramme, VID IVAO, CID VATSIM, identifiant SimBrief) passée aux modules en lecture seule, objet vide en son absence ;
  //   · niveau d'usage (device/level.json, choisi dans les réglages : 1 découverte, défaut d'un appareil neuf, 2 courant, 3 complet) : le menu ne montre que les modules dont
  //     meta.level est inférieur ou égal ; un module caché reste joignable par son adresse ;
  //   · hors ligne : service worker du cadre (frame/sw.js : le cadre et les modules gardés, nouvelle version proposée au rechargement), appels sortants des modules
  //     relayés par le lanceur s'il y en a un (ctx.net).
  // scripts du store posés avant le cadre (index.html) : un fichier perdu en route (réseau, copie du service worker
  // indisponible) laissait la page vide sur une erreur (« reading 'detect' », « reading 'persist' ») ; il est redemandé
  // une fois, puis le cadre repart de zéro (app.js remis dans la page) ; toujours perdu, la page dit pourquoi et propose de recharger, au lieu de rester blanche
  const STORE = [
      ['store/frame_data.js', () => window.FrameData],
      ['store/transport_git.js', () => window.FrameData?.git],
      ['store/transport_github.js', () => window.FrameData?.github],
      ['store/transport_gitlab.js', () => window.FrameData?.gitlab],
      ['store/transport_launcher.js', () => window.FrameData?.launcher]
    ],
    lost = STORE.filter(([, has]) => !has()).map(([p]) => p);
  if (lost.length) {
    const me = document.currentScript.src,
      add = (src, where) => new Promise(r => {
        const s = document.createElement('script');
        s.src = src;
        s.onload = s.onerror = r;
        where.append(s);
      });
    if (!window.__sogStoreRetry) {
      window.__sogStoreRetry = lost;
      (async () => {
        for (const p of lost) await add(new URL(`${p}?retry=${Date.now()}`, me).href, document.head);
        add(me, document.body);
      })();
    } else {
      const l = (localStorage.getItem('sogFrame:lang') || navigator.language || 'fr').slice(0, 2),
        k = Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(l)),
        txt = ['L’application n’a pas pu charger tous ses fichiers ({f}). Vérifiez le réseau, puis rechargez la page.',
          'The application could not load all its files ({f}). Check the network, then reload the page.',
          'Die Anwendung konnte nicht alle Dateien laden ({f}). Prüfen Sie das Netz und laden Sie die Seite neu.',
          'La aplicación no pudo cargar todos sus archivos ({f}). Compruebe la red y vuelva a cargar la página.'
        ][k].replace('{f}', lost.join(', ')),
        btn = ['Recharger', 'Reload', 'Neu laden', 'Recargar'][k],
        v = document.getElementById('fView') || document.body,
        box = document.createElement('div');
      box.className = 'f-card f-err';
      box.setAttribute('role', 'alert');
      box.append(Object.assign(document.createElement('p'), {
        textContent: txt
      }), Object.assign(document.createElement('button'), {
        type: 'button',
        className: 'f-btn primary',
        textContent: btn,
        onclick: () => location.reload()
      }));
      v.replaceChildren(box);
    }
    return;
  }
  const FD = window.FrameData;
  // paysage sur un téléphone (V3_SPECIFICATION.md § 7.1 règle 7) : <html class="f-land"> quand la fenêtre est plus large que haute et de moins de 1024 px (téléphone ou
  // petite tablette tournée) ; la barre du bas devient un rail à gauche, la feuille d'un module fixe une colonne à droite (frame.css, design/primitives.css). Posée au
  // démarrage (la page de index.html l'a déjà posée avant le premier affichage, même règle), puis sur resize et orientationchange, en une seule écriture quand la valeur
  // change ; « frame-orientation » (detail: { land }) le dit ensuite aux primitives du cadre (la feuille). Un clavier à l'écran qui rendrait une fenêtre de téléphone
  // portrait plus large que haute n'y change rien : l'orientation de l'écran, quand le navigateur la donne, doit être celle d'un paysage. Jamais avec un pointeur précis
  // qui survole (souris, pavé tactile) : une fenêtre d'ordinateur plus large que haute garde le rail à libellés et son design (30 oct. : sans cela, en élargissant une
  // fenêtre, on passait téléphone → ordinateur → rail d'icônes sans Aqua → ordinateur). SOG-0274 (the ergonomist, 12 Nov): « phone turned » is a window wider than high
  // AND of a PHONE's height (500 px at most), not the width alone: a touch window of 900 × 700 has the 56 px icon rail and the full content width; the phone mode starts
  // at 760 px wide as before
  const LAND_MAX_H = 500,
    fineQ = matchMedia('(pointer: fine) and (hover: hover)'),
    landNow = () => innerWidth > innerHeight && innerWidth < 1024 && innerHeight <= LAND_MAX_H && !fineQ.matches && !/^portrait/.test(
      screen.orientation?.type || '');

  function paintLand() {
    const h = document.documentElement,
      on = landNow();
    if (h.classList.contains('f-land') === on) return;
    h.classList.toggle('f-land', on);
    window.dispatchEvent(new CustomEvent('frame-orientation', {
      detail: {
        land: on
      }
    }));
  }
  // ordinateur (frame/INTEGRATION.md § 9.1) : <html class="f-desk"> exactement quand la mise en page est celle de l'ordinateur, le rail à libellés — plus de 760 px et
  // pas le paysage de téléphone (f-land) ; un seul critère pour la mise en page et le design d'ordinateur (Aqua) qui s'y accroche, jamais sur le rail d'icônes ni sur la
  // barre du bas. Même règle dans index.html avant le premier affichage ; recalculée sur resize, orientationchange et au changement du pointeur (une tablette à laquelle
  // on branche une souris), en une seule écriture quand la valeur change ; « frame-desk » (detail: { desk }) le dit ensuite.
  const deskNow = () => innerWidth > 760 && !landNow();

  function paintDesk() {
    const h = document.documentElement,
      on = deskNow();
    if (h.classList.contains('f-desk') === on) return;
    h.classList.toggle('f-desk', on);
    window.dispatchEvent(new CustomEvent('frame-desk', {
      detail: {
        desk: on
      }
    }));
  }
  const paintForm = () => {
    paintLand();
    paintDesk();
  };
  paintForm();
  window.addEventListener('resize', paintForm);
  window.addEventListener('orientationchange', paintForm);
  fineQ.addEventListener('change', paintForm); // le pointeur décide aussi du paysage : les deux classes ensemble
  // heures de l'appli : UTC suffixée Z (frame/lib/time.js) ; module chargé en même temps que le reste du démarrage
  let TZ = null;
  const timeP = import(new URL('lib/time.js?v=0', document.currentScript.src).href).then(m => TZ = m).catch(e => console
    .warn('time', e));
  // le pliage des textes (frame/lib/text.js, SOG-0468 (2)) : chargé avec le reste du démarrage, attendu avant le premier dessin, donné en synchrone aux écrans classiques (Réglages) par SogFrame.text
  let TXT = null;
  const textP = import(new URL('lib/text.js?v=0', document.currentScript.src).href).then(m => TXT = Object.freeze({
    ...m
  })).catch(e => console.warn('text', e));
  // le pli <details> (frame/lib/fold.js, SOG-0468 (3)) : même règle que le pliage des textes, donné en synchrone à Réglages (groups.js) par SogFrame.fold
  let FLD = null;
  const foldP = import(new URL('lib/fold.js?v=0', document.currentScript.src).href).then(m => FLD = Object.freeze({
    ...m
  })).catch(e => console.warn('fold', e));
  // le thème du cadre (frame/lib/theme.js, SOG-0720) : design + ton + « auto » résolus en UN endroit, donné en synchrone aux écrans classiques par SogFrame.theme
  let THM = null;
  const themeP = import(new URL('lib/theme.js?v=0', document.currentScript.src).href).then(m => THM = Object.freeze({
    ...m
  })).catch(e => console.warn('theme', e));
  // SOG-0430 : la surveillance des tâches longues et le profil de la page (frame/lib/long_tasks.js) ; les observateurs partent dès qu'il est chargé (la liste des tâches est « buffered » : rien n'est perdu)
  let LT = null;
  import(new URL('lib/long_tasks.js?v=0', document.currentScript.src).href).then(m => {
    LT = m.longTasksOf(() => routeLog);
    LT.watchLongTasks();
    LT.watchProfiler();
  }).catch(e => console.warn('frame/lib/long_tasks.js', e));
  /** Heure de l'appli : fmtZ (« 16:30Z »), fmtZLocal (« 16:30Z (18:30) »), fmtDateZ (date UTC et heure Z). */
  const tz = (fn, iso) => TZ?.[fn]?.(iso, lang()) ?? '';
  const ROOT = new URL('../', document.currentScript.src).href;
  let CAD = null; // SOG-0753
  import(new URL('frame/lib/live_cadence.js?v=0', ROOT).href).then(m => CAD = m.liveCadence()).catch(console.warn);
  // l'empreinte (?v=) avec laquelle cette page a chargé son app.js : celle que le lanceur posait quand sa page a été servie ; vide hors lanceur
  const OWN_STAMP = new URL(document.currentScript.src).searchParams.get('v') || '';
  // SOG-0407 : l'empreinte de TOUT ce que le lanceur servait au cadre (frame/, modules/) quand cette page a été servie — posée par le lanceur dans la page (<meta name="sog-suite">), vide hors lanceur ;
  // celle de app.js seule ne voyait pas un module, la recette, la feuille de route ou la couche de données changés
  const OWN_SUITE = (m => /^[0-9a-f]{8,64}$/.test(m) ? m : '')(document.querySelector('meta[name="sog-suite"]')?.content || '');
  const $ = id => document.getElementById(id);
  const esc = s => window.FrameEsc(s);

  // ---------------------------------------------------------------- les applications
  // une application = un jeu de modules nommé du même cadre (son rail, sa barre d'onglets, ses écrans, son nom), choisie
  // par l'adresse de la page : /frame/?app=maintenance ; sans app ou inconnue : pilot (V3_SPECIFICATION § 2) ; rien n'est
  // gardé sur l'appareil (plus tard : le rôle du registre). L'application liste ses modules (ordre, sept au plus) : un
  // module ne sait pas où il est rangé. links : entrées du rail qui ne sont pas des modules (un écran du cadre « #… » ou
  // une page de la suite), au niveau level ; launcher : montrée seulement sur le poste qui a un lanceur. Une application
  // s'ouvre partout : ce qui demande le lanceur se masque là où il est (le module Données se lit sans lui). level : le
  // plancher du niveau d'usage de l'application (Maintenance : Complet, quel que soit le niveau choisi pour Pilote) ;
  // welcome : false, pas de carte d'accueil des tutoriels de Pilote.
  const APPS = {};
  // identité (frame/SPEC.md § 3.1) : icon (frame/lib/icons.js) et tint (un jeton du design, jamais une couleur écrite ici) dans l'en-tête ; tintIcon : l'icône de l'onglet du navigateur prend la teinte (sinon celle du fichier)
  APPS.pilot = {
    id: 'pilot',
    name: ['Pilote', 'Pilot', 'Pilot', 'Piloto'],
    icon: 'plane',
    tint: 'var(--sog-accent)',
    // un module = un verbe ; sept au plus ; l'ordre suit la séquence du pilote : préparer (Carburant), la Carte, la Météo avant le compte rendu, le CR, ses vols, puis
    // le Site (l'utilisateur, 1er nov. 2026 : « on regarde la météo avant de produire un CR ») ; les Missions sont l'application Compagnie
    modules: [{
      id: 'fuel',
      label: ['Carburant', 'Fuel', 'Kraftstoff', 'Combustible'],
      icon: 'fuel',
      pane: 'maps' // volet proposé à côté sur grand écran (vue double)
    }, {
      id: 'maps',
      label: ['Carte', 'Map', 'Karte', 'Mapa'],
      icon: 'map'
    }, {
      // module dédié (vue fixe, gabarit de la Carte) : son onglet « Météo » de la barre du téléphone (APP.tabs, règle 14), dans le rail sur écran ; réinclus plus tard dans Préparer et la Carte (modules/atmosphere/DECISIONS.md, 24 oct 2026)
      id: 'atmosphere',
      label: ['Météo', 'Weather', 'Wetter', 'Meteo'],
      icon: 'layers'
    }, {
      id: 'report',
      label: ['Compte rendu', 'Report', 'Bericht', 'Informe'],
      icon: 'edit',
      pane: 'maps'
    }, {
      id: 'flightlog',
      label: ['Mes vols', 'My flights', 'Meine Flüge', 'Mis vuelos'],
      icon: 'list'
    }, {
      id: 'website',
      label: ['Site', 'Website', 'Website', 'Sitio'],
      icon: 'globe'
    }],
    // barre d'onglets du téléphone (760 px et moins), cinq au plus (V3_SPECIFICATION.md § 7.1 règle 14) : un onglet = un groupe de modules (modules : l'onglet reste
    // choisi tant que l'un d'eux est affiché ; le toucher ouvre le dernier montré du groupe dans cette session, sinon le premier ; un id qui n'est pas inscrit plus
    // haut est ignoré sans bruit) ou un écran du cadre (screen). views : des vues d'un module du groupe, adressées par une requête (module, query : #fuel?view=sheets)
    // ; elles n'ont pas d'onglet, seulement une rangée du popover d'un second toucher (« Carburant · Fiches »). Un module absent de tous les onglets (website, hello)
    // reste joignable par son adresse et dans la colonne de gauche des grands écrans. Réglages n'est plus dans la barre : le ⚙ de l'en-tête l'ouvre (il porte la
    // pastille d'état).
    tabs: [{
      id: 'prepare',
      label: ['Préparer', 'Prepare', 'Vorbereiten', 'Preparar'],
      icon: 'fuel',
      modules: ['fuel'],
      views: [{
        id: 'sheets',
        module: 'fuel',
        query: 'view=sheets',
        label: ['Fiches', 'Sheets', 'Datenblätter', 'Fichas'],
        icon: 'file'
      }]
    }, {
      id: 'maps',
      label: ['Carte', 'Map', 'Karte', 'Mapa'],
      icon: 'map',
      modules: ['maps']
    }, {
      id: 'weather',
      label: ['Météo', 'Weather', 'Wetter', 'Meteo'],
      icon: 'cloud',
      modules: ['atmosphere']
    }, {
      id: 'report',
      label: ['CR', 'Report', 'Bericht', 'Informe'],
      icon: 'edit',
      modules: ['report']
    }, {
      id: 'flightlog',
      label: ['Vols', 'Flights', 'Flüge', 'Vuelos'],
      icon: 'list',
      modules: ['flightlog']
    }],
    // une ancienne adresse des Missions dans Pilote passe à l'application Compagnie
    elsewhere: {
      missions: 'company'
    },
    // écrans de service : écrans du cadre ouverts par-dessus le module courant (comme les Réglages), dessinés par un service ;
    // le cadre ne connaît que cette déclaration (frame/INTEGRATION.md § 13) : scripts chargés à la première ouverture, niveau
    // d'usage requis, préfixes lus et écrits (comme meta.reads / meta.writes), transport GitHub de l'appareil si github
    // (jamais le jeton) ; le script s'enregistre lui-même : window.SogScreens[id] = { screen(view, ctx) }
    screens: [{
      id: 'sources', // les sources des données aéronautiques (aerodb) : des liens, rien n'est lu ni écrit
      scripts: ['aerodb/airac.js?v=0', 'aerodb/catalogue.js?v=0', 'aerodb/sources.js?v=0'],
      level: 3
    }],
    links: []
  };
  // Compagnie (décision de l'utilisateur, 1er nov. 2026 : « le module Missions est le premier, et actuellement unique, module du pilote de compagnie ») : les missions de
  // la compagnie (modules/missions/SPEC.md) ; « Préparer ce vol » ouvre Carburant dans Pilote (elsewhere : l'adresse d'un module d'une autre application y passe, la
  // requête gardée ; le vol courant est commun aux applications) ; le niveau de Missions (Découverte) ; la teinte : un jeton du design, comme Maintenance
  APPS.company = {
    id: 'company',
    name: ['Compagnie', 'Company', 'Gesellschaft', 'Compañía'],
    icon: 'plane',
    tint: 'var(--sog-ok)',
    tintIcon: true,
    level: 2, // niveau Courant : la compagnie n'est pas au premier niveau (21 déc. 2026, l'ergonome)
    welcome: false,
    modules: [{
      id: 'missions',
      label: ['Missions', 'Missions', 'Missionen', 'Misiones'],
      icon: 'target',
      watch: 'watch.js' // SOG-0617, SOG-0630 : le veilleur des tiroirs de la mission en vol, lancé dans TOUTES les applis par la table (jamais par l'import de module.js)
    }, {
      // le registre des missions (SOG-0231 : Features SOG) : le module des missions, ouvert à sa vue Registre (#missions?view=registry)
      id: 'missions',
      label: ['Registre', 'Registry', 'Register', 'Registro'],
      icon: 'list',
      query: 'view=registry'
    }, {
      // la flotte de la compagnie courante (SOG-0231, « 2 entrées » de Compagnie) : le module des appareils, ouvert à sa seule vue Flotte
      id: 'aircraft',
      label: ['Flotte', 'Fleet', 'Flotte', 'Flota'],
      icon: 'plane',
      query: 'view=fleet'
    }],
    tabs: [{
      id: 'missions',
      label: ['Missions', 'Missions', 'Missionen', 'Misiones'],
      icon: 'target',
      modules: ['missions'],
      views: [{
        id: 'registry',
        module: 'missions',
        query: 'view=registry',
        label: ['Registre', 'Registry', 'Register', 'Registro'],
        icon: 'list'
      }]
    }, {
      id: 'fleet',
      label: ['Flotte', 'Fleet', 'Flotte', 'Flota'],
      icon: 'plane',
      modules: ['aircraft']
    }],
    elsewhere: {
      fuel: 'pilot'
    },
    screens: [],
    links: []
  };
  // Maintenance (V3_SPECIFICATION § 2) : les données de la compagnie (module Données), l'administration (les réglages ouverts
  // sur leur carte Administration) et la page V2 de maintenance tant que D3–D5 ne la couvrent pas (avec un lanceur seulement) ;
  // l'aide est le « ? » de l'en-tête, une seule porte (1er nov. 2026) ; niveau Courant ; sans lanceur, ou depuis un appareil appairé, en lecture seule
  APPS.maintenance = {
    id: 'maintenance',
    name: ['Maintenance', 'Maintenance', 'Wartung', 'Mantenimiento'],
    icon: 'plane',
    tint: 'var(--sog-err)',
    tintIcon: true,
    level: 2, // niveau Courant (21 déc. 2026) : l'application ; chaque module garde le sien (Fiches 2, Données 3), l'Administration et les pages V2 restent à Complet
    welcome: false,
    modules: [{
      id: 'data',
      label: ['Données', 'Data', 'Daten', 'Datos'],
      icon: 'database'
    }, {
      // Maintenance › Cartes : la vue « planches » du module Données, rangée contre Données (l'ergonome, 21 déc. 2026) ; seule vue de Données au niveau Courant (meta.levels.views)
      id: 'data',
      label: ['Cartes', 'Charts', 'Karten', 'Cartas'],
      icon: 'map',
      query: 'view=planches'
    }, {
      // les fiches de types de performances (V3 § 10.34, lot A2) ; la flotte est dans Compagnie (SOG-0231)
      id: 'aircraft',
      label: ['Fiches', 'Sheets', 'Datenblätter', 'Fichas'],
      icon: 'plane',
      query: 'view=sheets'
    }],
    links: [{
      id: 'admin',
      href: '#settings?card=admin',
      label: ['Administration', 'Administration', 'Verwaltung', 'Administración'],
      icon: 'settings',
      level: 3
    }, {
      // jetons d'accès GitLab des pilotes (G2) : écran de service, avec le lanceur du poste (il garde le jeton de l'administrateur)
      id: 'tokens',
      href: '#pilot-tokens',
      label: ['Jetons des pilotes', 'Pilots’ tokens', 'Token der Piloten', 'Tokens de los pilotos'],
      icon: 'shield',
      level: 3,
      launcher: true
    }, {
      // appareils des pilotes, réseau local et relais de la compagnie (R-C2) : codes d'appairage, révocation
      id: 'devices',
      href: '#devices',
      label: ['Appareils connectés', 'Devices', 'Geräte', 'Dispositivos'],
      icon: 'globe',
      level: 3,
      launcher: true
    }],
    tabs: [{
      id: 'data',
      label: ['Données', 'Data', 'Daten', 'Datos'],
      icon: 'database',
      modules: ['data']
    }, {
      // la barre d'une application ne porte que ses modules ; l'aide et les réglages sont le « ? » et le ⚙ de l'en-tête, comme dans toutes les applications (retour de l'utilisateur, 31 oct. 2026)
      id: 'aircraft',
      label: ['Fiches', 'Sheets', 'Datenblätter', 'Fichas'],
      icon: 'plane',
      modules: ['aircraft']
    }],
    // écrans de service : « Jetons des pilotes » (frame/settings/pilot_tokens.js), avec trois routes du lanceur seulement
    screens: [{
      id: 'sources', // « Sources et licences » (SOG-0162) : la même page que celle de Pilote, des liens, rien n'est lu ni écrit
      scripts: ['aerodb/airac.js?v=0', 'aerodb/catalogue.js?v=0', 'aerodb/sources.js?v=0'],
      level: 3
    }, {
      id: 'pilot-tokens',
      scripts: ['settings/kit.js?v=0', 'settings/pilot_tokens.js?v=0'],
      level: 3,
      launcher: {
        routes: ['gitlab/tokens', 'gitlab/tokens/revoke', 'gitlab/admin', 'gitlab/admin/branch']
      }
    }, {
      id: 'devices',
      scripts: ['settings/kit.js?v=0', 'settings/devices.js?v=0'],
      level: 3,
      launcher: {
        routes: ['devices', 'devices/revoke', 'devices/name']
      }
    }]
  };
  // « Anciennes pages (V2) » (SOG-0166, § 7.1 règle 23) : la dernière entrée de la colonne de chaque application, un écran du cadre (frame/legacy.js) (elle range les pages de la V2 par groupe, aucune ailleurs dans la navigation)
  const LEGACY = {
    id: 'legacy',
    scripts: ['legacy.js?v=0'],
    level: 3, // niveau Complet : l'entrée ET l'écran (21 déc. 2026)
    label: ['Anciennes pages (V2)', 'Old pages (V2)', 'Alte Seiten (V2)', 'Páginas antiguas (V2)']
  };
  // LEGACY est lui-même une entrée d'écran de service (id, scripts, niveau) : la même, partagée
  for (const a of Object.values(APPS)) a.screens = [...(a.screens || []), LEGACY];
  const APP = (() => {
    const id = new URLSearchParams(location.search).get('app') || '';
    return Object.hasOwn(APPS, id) ? APPS[id] : APPS.pilot;
  })();
  // module d'exemple pour les développeurs (modules/hello/, frame/INTEGRATION.md) : absent de l'appli ; il rejoint le menu (et la mise en cache) seulement sur un poste de développement, localStorage « sogFrame:dev » = 1
  try {
    if (localStorage.getItem('sogFrame:dev') === '1') APP.modules.push({
      id: 'hello',
      label: ['Exemple', 'Example', 'Beispiel', 'Ejemplo'],
      icon: 'target'
    }, { // SOG-0874 : le même, en page gardée (meta.keepAlive, suspend, resume ; INTEGRATION § 6.2)
      id: 'keepdemo',
      label: ['Page gardée', 'Kept page', 'Gehaltene Seite', 'Página guardada'],
      icon: 'target'
    }, { // une vue fixe gardée, avec sa couche de superposition (INTEGRATION § 6.3, § 9.3)
      id: 'keepmap',
      label: ['Vue fixe gardée', 'Kept fixed view', 'Gehaltene feste Ansicht', 'Vista fija guardada'],
      icon: 'map'
    });
  } catch {
    /* stockage indisponible : pas de poste de développement */
  }

  // ---------------------------------------------------------------- langue et textes (fr d'abord)
  const LANGS = ['fr', 'en', 'de', 'es'];
  const lang = () => {
    let l = '';
    try {
      l = localStorage.getItem('sogFrame:lang') || localStorage.getItem('repositoryLanguageMode') || '';
    } catch {
      /* stockage indisponible */
    }
    return LANGS.includes(l) ? l : LANGS.find(x => (navigator.language || '').toLowerCase().startsWith(x)) || 'fr';
  };
  /** Texte d'une ligne [fr, en, de, es] dans la langue de l'appli, {nom} remplacés ; espace fine avant : ; ! ? en
   *  français. */
  // l'accord des textes (frame/lib/plural.js, chargé au démarrage) : les marques « (s) (x) (en)… » d'un texte sont résolues d'après le nombre `{n}` qui les précède,
  // seulement quand l'appelant donne un nombre ; avant le chargement du module, ou sans nombre, le texte part tel quel
  let PLURAL = null,
    KM = null; // frame/lib/mission_categories.js : les mots du genre d'une compagnie (airlineText), une seule source (SOG-0181)
  const t = (row, v = {}) => {
    const l = lang(),
      raw = String((Array.isArray(row) ? row[LANGS.indexOf(l)] || row[0] : row) ?? ''),
      s = (PLURAL && Object.values(v).some(x => typeof x === 'number') ? PLURAL.agree(raw, v, l) : raw).replace(/\{(\w+)\}/g, (m, k) =>
        v[k] ?? m);
    return l === 'fr' ? s.replace(/ ([:;!?»])/g, ' $1').replace(/« /g, '« ') : s;
  };
  const T = {
    sync: {
      ok: ['À jour', 'Up to date', 'Aktuell', 'Al día'],
      ago: ['à jour, il y a {d}', 'up to date, {d} ago', 'aktuell, vor {d}', 'al día, hace {d}'],
      pending: ['{n} en attente', '{n} pending', '{n} ausstehend', '{n} pendiente(s)'],
      // l'envoi groupé (SOG-0279) : ce qui attend et quand ça part ; un clic l'envoie tout de suite
      pendingIn: ['{n} modification(s) à envoyer · dans {m} min', '{n} change(s) to send · in {m} min',
        '{n} Änderung(en) zu senden · in {m} Min.', '{n} cambio(s) por enviar · en {m} min'
      ],
      pendingSoon: ['{n} modification(s) à envoyer · dans un instant', '{n} change(s) to send · in a moment',
        '{n} Änderung(en) zu senden · gleich', '{n} cambio(s) por enviar · en un momento'
      ],
      heldNote: ['Vol en cours : sur cet appareil (envoyé par « Envoyer ce vol »)',
        'Current flight: on this device (sent by “Send this flight”)',
        'Aktueller Flug: auf diesem Gerät (gesendet mit „Diesen Flug senden“)',
        'Vuelo en curso: en este dispositivo (se envía con «Enviar este vuelo»)'
      ],
      syncing: ['Synchronisation…', 'Syncing…', 'Synchronisiere…', 'Sincronizando…'],
      // à la SUITE de l'état (status().newer) : la copie gardée est servie pendant que la neuve se lit
      newer: ['une révision plus récente attend', 'a newer revision is waiting', 'eine neuere Fassung steht aus',
        'hay una revisión más reciente pendiente'
      ],
      // SOG-0337 : le dépôt limite les requêtes ; la couche attend et reprend toute seule — jamais un silence
      // SOG-0400 : le lanceur met data/ en ordre (son arbre n'est pas prêt) : l'avancement dit LÀ OÙ L'ON EST, dans la bande de la limite ; les écrans qui lisent le dépôt attendent, le reste marche
      building: [
        'Mise en ordre des données du poste : {done} / {todo} fichiers. Les écrans qui lisent le dépôt attendent, le reste marche.',
        'Putting this workstation’s data in order: {done} / {todo} files. Screens that read the repository wait; the rest works.',
        'Die Daten dieses Rechners werden geordnet: {done} / {todo} Dateien. Bildschirme, die das Repository lesen, warten; der Rest funktioniert.',
        'Ordenando los datos de este equipo: {done} / {todo} archivos. Las pantallas que leen el repositorio esperan; el resto funciona.'
      ],
      // la première fois (cet appareil ne connaît encore aucun arbre : rien n'est lisible avant la fin) : l'écran d'attente, en dernier recours
      buildTitle: ['Mise en ordre des données du poste', 'Putting this workstation’s data in order',
        'Die Daten dieses Rechners werden geordnet', 'Ordenando los datos de este equipo'
      ],
      buildLine: ['{done} / {todo} fichiers — c’est long la première fois seulement.',
        '{done} / {todo} files — slow the first time only.',
        '{done} / {todo} Dateien — nur beim ersten Mal langsam.', '{done} / {todo} archivos — lento solo la primera vez.'
      ],
      limited: ['{who} limite les requêtes : reprise dans {n} s', '{who} is limiting requests: resuming in {n} s',
        '{who} begrenzt die Anfragen: Fortsetzung in {n} s', '{who} limita las solicitudes: se reanuda en {n} s'
      ],
      // SOG-0360 : la limite DURE (trois attentes de suite sans lecture réussie entre elles) : une PISTE, pas une affirmation — le compteur du dépôt est celui de l'utilisateur du jeton, et un jeton de projet sert souvent
      // plusieurs appareils ; `lastingGo` est le titre de la carte où l'on règle le jeton (Réglages › Accès aux données)
      lasting: [
        'La limite dure : ce jeton sert peut-être à plusieurs appareils — un jeton par appareil, ou un jeton renouvelé, la lève.',
        'The limit is lasting: this token may be shared by several devices — one token per device, or a renewed token, lifts it.',
        'Die Begrenzung hält an: Dieses Token wird vielleicht von mehreren Geräten genutzt — ein Token pro Gerät oder ein erneuertes Token hebt sie auf.',
        'El límite persiste: quizá este token se comparta entre varios dispositivos — un token por dispositivo, o un token renovado, lo levanta.'
      ],
      lastingGo: ['Réglages › Accès aux données', 'Settings › Data access', 'Einstellungen › Datenzugang',
        'Ajustes › Acceso a los datos'
      ],
      offline: ['Hors ligne', 'Offline', 'Offline', 'Sin conexión'],
      // le lanceur du poste ne répond plus (le réseau n'y est pour rien) : dit comme cela, pas « hors ligne » (SOG-0208)
      launcherLost: ['Lanceur injoignable', 'Launcher not answering', 'Starter antwortet nicht', 'Lanzador sin respuesta'],
      // la suite vient d'être arrêtée voulument depuis cet onglet (Réglages › Arrêter la suite) : pas « injoignable »
      stopped: ['Suite arrêtée', 'Suite stopped', 'Suite beendet', 'Suite detenida'],
      conflicts: ['{n} conflit(s)', '{n} conflict(s)', '{n} Konflikt(e)', '{n} conflicto(s)'],
      error: ['Erreur de synchronisation', 'Sync error', 'Sync-Fehler', 'Error de sincronización'],
      // erreurs de la couche de données, dans la langue de l'appli (le détail d'un serveur reste tel qu'il l'a dit)
      errs: {
        offline: ['hors ligne', 'offline', 'offline', 'sin conexión'],
        moving: ['le dépôt change sans cesse : réessayez', 'the repository keeps changing: try again',
          'das Repository ändert sich ständig: erneut versuchen', 'el repositorio cambia sin parar: vuelva a intentarlo'
        ],
        none: ['aucun moyen d’échange réglé', 'no way of exchanging set', 'kein Austauschweg eingerichtet',
          'ninguna vía de intercambio configurada'
        ],
        other: ['refusé par le serveur : {e}', 'refused by the server: {e}', 'vom Server abgelehnt: {e}',
          'rechazado por el servidor: {e}'
        ],
        // un appel bloqué par la politique de contenu de la page (connect-src, tools/csp_policy.py) avant de partir
        csp: [
          'cet appareil ne peut pas contacter {h} : hôte non prévu par la page (CSP) ; sur un appareil sans lanceur, seuls les fournisseurs connus sont joignables',
          'this device cannot contact {h}: host not allowed by the page (CSP); on a device without launcher, only the known providers are reachable',
          'dieses Gerät kann {h} nicht erreichen: Host von der Seite nicht vorgesehen (CSP); auf einem Gerät ohne Starter sind nur die bekannten Anbieter erreichbar',
          'este dispositivo no puede contactar con {h}: host no previsto por la página (CSP); en un dispositivo sin lanzador, solo los proveedores conocidos son accesibles'
        ],
        unreachable: ['dépôt injoignable ({h}) : réseau, filtrage ou redirection refusée',
          'repository unreachable ({h}): network, filtering or redirect refused',
          'Repository nicht erreichbar ({h}): Netz, Filter oder abgelehnte Umleitung',
          'repositorio inalcanzable ({h}): red, filtrado o redirección rechazada'
        ],
        // la réponse du dépôt par son statut, suivie de « (GitLab 404) » ; le message du serveur reste dans le diagnostic
        http404: ['dépôt introuvable ou jeton sans accès', 'repository not found or token without access',
          'Repository nicht gefunden oder Token ohne Zugriff', 'repositorio no encontrado o token sin acceso'
        ],
        gitlab404: ['projet introuvable ou jeton sans accès (portée api, ou read_repository et write_repository)',
          'project not found or token without access (scope api, or read_repository and write_repository)',
          'Projekt nicht gefunden oder Token ohne Zugriff (Bereich api, oder read_repository und write_repository)',
          'proyecto no encontrado o token sin acceso (ámbito api, o read_repository y write_repository)'
        ],
        http429: ['limite de requêtes atteinte : la lecture reprendra toute seule',
          'request limit reached: reading will resume by itself', 'Anfragelimit erreicht: Das Lesen wird von selbst fortgesetzt',
          'límite de solicitudes alcanzado: la lectura se reanudará sola'
        ],
        http401: ['jeton refusé ou expiré', 'token refused or expired', 'Token abgelehnt oder abgelaufen',
          'token rechazado o caducado'
        ],
        http403: ['jeton sans droit d’écriture', 'token without write access', 'Token ohne Schreibrecht',
          'token sin derecho de escritura'
        ],
        // GitLab, branche protégée : un jeton de pilote (Developer) refusé au push (« not allowed to push into this branch »)
        gitlabBranch: [
          'jeton sans droit d’écriture : la branche {b} du projet n’est pas ouverte aux Developers — administrateur : Jetons des pilotes › Ouvrir la branche aux Developers',
          'token without write access: the project’s branch {b} is not open to Developers — administrator: Pilots’ tokens › Open the branch to Developers',
          'Token ohne Schreibrecht: Der Zweig {b} des Projekts ist nicht für Developer offen — Administrator: Token der Piloten › Zweig für Developer öffnen',
          'token sin derecho de escritura: la rama {b} del proyecto no está abierta a los Developers — administrador: Tokens de los pilotos › Abrir la rama a los Developers'
        ],
        branch: ['branche inconnue', 'unknown branch', 'unbekannter Zweig', 'rama desconocida'],
        invalid: ['adresse du dépôt invalide : corrigez-la dans la carte Accès',
          'invalid repository address: correct it in the Access card',
          'ungültige Adresse des Repositorys: in der Karte Zugang korrigieren',
          'dirección del repositorio no válida: corríjala en la tarjeta Acceso'
        ]
      },
      local: ['Sur cet appareil', 'On this device', 'Auf diesem Gerät', 'En este dispositivo'],
      title: ['Synchronisation : {tr} — dernière réussie : {last} — {n} écriture(s) en attente{e}',
        'Synchronisation: {tr} — last success: {last} — {n} pending write(s){e}',
        'Synchronisation: {tr} — zuletzt erfolgreich: {last} — {n} ausstehende Schreibvorgänge{e}',
        'Sincronización: {tr} — última correcta: {last} — {n} escritura(s) pendiente(s){e}'
      ],
      never: ['jamais', 'never', 'nie', 'nunca'],
      done: ['Synchronisé : {p} reçu(s), {s} envoyé(s).', 'Synchronised: {p} received, {s} sent.',
        'Synchronisiert: {p} empfangen, {s} gesendet.', 'Sincronizado: {p} recibido(s), {s} enviado(s).'
      ],
      failed: ['Synchronisation impossible : {e}', 'Synchronisation failed: {e}', 'Synchronisation fehlgeschlagen: {e}',
        'Sincronización imposible: {e}'
      ],
      // SOG-0347 (Q-0058) : le lanceur DEMANDE avant d'envoyer une suppression ou plus de vingt fichiers changés à la main
      askHead: ['Le lanceur demande avant d’envoyer : {what}.', 'The launcher asks before sending: {what}.',
        'Der Starter fragt, bevor er sendet: {what}.', 'El lanzador pregunta antes de enviar: {what}.'
      ],
      askDel: ['{n} fichier(s) supprimé(s) à la main', '{n} file(s) deleted by hand', '{n} Datei(en) von Hand gelöscht',
        '{n} archivo(s) borrado(s) a mano'
      ],
      askMany: ['{n} fichiers changés à la main (plus de {l})', '{n} files changed by hand (more than {l})',
        '{n} Dateien von Hand geändert (mehr als {l})', '{n} archivos cambiados a mano (más de {l})'
      ],
      askAnd: [' et ', ' and ', ' und ', ' y '],
      askDeleted: ['Supprimés', 'Deleted', 'Gelöscht', 'Eliminados'],
      askChanged: ['Changés', 'Changed', 'Geändert', 'Cambiados'],
      askNote: [
        '« Envoyer » envoie ces fichiers, suppressions comprises, à tous les pilotes. « Remettre comme dans le dépôt » rend aux fichiers suivis leur état du dépôt ; un fichier nouveau n’est jamais supprimé.',
        '« Send » sends these files, deletions included, to every pilot. « Put back as in the repository » gives the tracked files their repository state back; a new file is never deleted.',
        '„Senden“ sendet diese Dateien, auch die Löschungen, an alle Piloten. „Wie im Repository wiederherstellen“ gibt den verfolgten Dateien ihren Stand im Repository zurück; eine neue Datei wird nie gelöscht.',
        '«Enviar» envía estos archivos, borrados incluidos, a todos los pilotos. «Dejar como en el repositorio» devuelve a los archivos seguidos su estado del repositorio; un archivo nuevo nunca se borra.'
      ],
      askSend: ['Envoyer', 'Send', 'Senden', 'Enviar'],
      askRestore: ['Remettre comme dans le dépôt', 'Put back as in the repository', 'Wie im Repository wiederherstellen',
        'Dejar como en el repositorio'
      ],
      askLater: ['Plus tard', 'Later', 'Später', 'Más tarde'],
      askDiscard: ['Tout jeter et reprendre le dépôt…', 'Throw everything away and take the repository…',
        'Alles verwerfen und das Repository übernehmen…', 'Descartar todo y tomar el repositorio…'
      ],
      askSent: ['Envoyé, comme vous l’avez demandé.', 'Sent, as you asked.', 'Gesendet, wie gewünscht.', 'Enviado, como pidió.'],
      askRestored: ['Remis comme dans le dépôt : rien n’est envoyé ; vos modifications restent gardées dans le dépôt local du poste.',
        'Put back as in the repository: nothing is sent; your changes stay kept in the workstation’s local repository.',
        'Wie im Repository wiederhergestellt: nichts wird gesendet; Ihre Änderungen bleiben im lokalen Repository des Rechners erhalten.',
        'Dejado como en el repositorio: no se envía nada; sus cambios quedan guardados en el repositorio local del equipo.'
      ],
      askStale: ['La liste a changé depuis que vous l’avez vue : relisez-la.', 'The list changed since you saw it: read it again.',
        'Die Liste hat sich seit Ihrem Blick geändert: bitte erneut lesen.', 'La lista cambió desde que la vio: léala de nuevo.'
      ],
      askFailed: ['Réponse impossible : {e}', 'Could not answer: {e}', 'Antwort nicht möglich: {e}', 'No se pudo responder: {e}'],
      discardAsk: [
        'Tout jeter ? {n} fichier(s) suivis seront remis comme dans le dépôt{c}. Les {k} fichier(s) non suivis ne sont jamais touchés ; l’état d’avant reste gardé dans le dépôt local de ce poste.',
        'Throw everything away? {n} tracked file(s) will be put back as in the repository{c}. The {k} untracked file(s) are never touched; the state before stays kept in this computer’s local repository.',
        'Alles verwerfen? {n} verfolgte Datei(en) werden wie im Repository wiederhergestellt{c}. Die {k} nicht verfolgten Datei(en) bleiben unberührt; der Stand davor bleibt im lokalen Repository dieses Rechners erhalten.',
        '¿Descartar todo? {n} archivo(s) seguidos quedarán como en el repositorio{c}. Los {k} archivo(s) no seguidos no se tocan nunca; el estado anterior se conserva en el repositorio local de este equipo.'
      ],
      discardCommits: [', et les commits pas encore envoyés seront jetés ({c})', ', and the commits not yet sent will be dropped ({c})',
        ', und die noch nicht gesendeten Commits werden verworfen ({c})', ', y se descartarán los commits aún no enviados ({c})'
      ],
      discardGo: ['Tout jeter', 'Throw everything away', 'Alles verwerfen', 'Descartar todo'],
      discardLost: ['Seraient perdus', 'Would be lost', 'Gingen verloren', 'Se perderían'],
      discardBlocked: ['{n} fichier(s) de ce poste, non suivis, seraient écrasés par le dépôt : rien n’est jeté.',
        '{n} untracked file(s) of this computer would be overwritten by the repository: nothing is thrown away.',
        '{n} nicht verfolgte Datei(en) dieses Rechners würden vom Repository überschrieben: nichts wird verworfen.',
        '{n} archivo(s) no seguidos de este equipo serían sobrescritos por el repositorio: no se descarta nada.'
      ],
      discardDone: ['{n} fichier(s) suivis remis comme dans le dépôt ; les fichiers non suivis n’ont pas été touchés.',
        '{n} tracked file(s) put back as in the repository; the untracked files were not touched.',
        '{n} verfolgte Datei(en) wie im Repository wiederhergestellt; nicht verfolgte Dateien blieben unberührt.',
        '{n} archivo(s) seguidos dejados como en el repositorio; los archivos no seguidos no se tocaron.'
      ],
      rewritten: [
        'L’historique du dépôt des données a été réécrit : rien n’est fusionné, vos écritures restent sur le poste du lanceur. Sur ce poste : Réglages › Administration › Dépôt distant, « Reprendre le nouvel historique ».',
        'The data repository’s history was rewritten: nothing is merged, your writes stay on the launcher’s computer. On that computer: Settings › Administration › Remote repository, « Take up the new history ».',
        'Die Historie des Daten-Repositorys wurde neu geschrieben: nichts wird zusammengeführt, Ihre Änderungen bleiben auf dem Rechner des Starters. Dort: Einstellungen › Administration › Entferntes Repository, „Neue Historie übernehmen“.',
        'El historial del repositorio de datos se reescribió: no se fusiona nada, sus escrituras se quedan en el equipo del lanzador. En ese equipo: Ajustes › Administración › Repositorio remoto, «Retomar el nuevo historial».'
      ],
      offlineNote: ['Hors ligne : vos écritures attendent et partiront à la prochaine synchronisation.',
        'Offline: your writes are waiting and will leave at the next synchronisation.',
        'Offline: Ihre Änderungen warten und gehen bei der nächsten Synchronisation hinaus.',
        'Sin conexión: sus escrituras esperan y saldrán en la próxima sincronización.'
      ],
      conflictNote: [
        '{n} fichier(s) modifié(s) ailleurs en même temps : la version la plus récente est gardée, l’autre reste consultable (conflits).',
        '{n} file(s) changed elsewhere at the same time: the newest version is kept, the other one stays available (conflicts).',
        '{n} Datei(en) gleichzeitig anderswo geändert: die neueste Version bleibt, die andere ist einsehbar (Konflikte).',
        '{n} archivo(s) modificado(s) en otro lugar a la vez: se conserva la versión más reciente, la otra sigue disponible (conflictos).'
      ]
    },
    ok: ['OK', 'OK', 'OK', 'Aceptar'],
    // sélecteur d'application (nom de l'en-tête) : son nom, et le niveau qu'il faut pour une application au-dessus de celui de l'appareil
    appSwitch: ['Changer d’application', 'Switch application', 'Anwendung wechseln', 'Cambiar de aplicación'],
    appNeeds: ['Au niveau {l} (Réglages)', 'At the {l} level (Settings)', 'Auf der Stufe {l} (Einstellungen)',
      'En el nivel {l} (Ajustes)'
    ],
    levelNames: [
      ['Découverte', 'Discovery', 'Einstieg', 'Descubrimiento'],
      ['Courant', 'Everyday', 'Alltag', 'Habitual'],
      ['Complet', 'Full', 'Vollständig', 'Completo']
    ],
    cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
    close: ['Fermer', 'Close', 'Schließen', 'Cerrar'],
    // SOG-0458 : la question du cadre quand on quitte un module qui a dit « j'ai des changements non enregistrés » (ctx.unsaved)
    leave: {
      // les mots de l'atelier des missions (SOG-0454), pour que « Annuler » et le menu disent la même chose
      ask: ['Quitter sans enregistrer ? Les changements seront perdus.', 'Leave without saving? The changes will be lost.',
        'Ohne Speichern verlassen? Die Änderungen gehen verloren.', '¿Salir sin guardar? Los cambios se perderán.'
      ],
      ok: ['Quitter sans enregistrer', 'Leave without saving', 'Ohne Speichern verlassen', 'Salir sin guardar'],
      stay: ['Rester', 'Stay', 'Bleiben', 'Quedarse']
    },
    // SOG-0400 : l'envoi de ce qui attend, avant un travail du lanceur, dépasse la borne : le travail part, la page le dit
    // SOG-0603 : le lanceur a répondu après la borne de démarrage (600 ms) alors que l'écran était déjà monté sans lui : la page ne se redessine pas seule, elle propose de recharger
    // SOG-0606 : la CAUSE d'une écriture refusée s'écrit ici, une seule fois, pour toute la suite (décision de l'ergonome) : chaque écran compose « {tête} : {cause} » et n'écrit jamais la cause
    causeFull: ['le stockage de cet appareil est plein. Libérez de la place dans Réglages › Données hors ligne.',
      'this device’s storage is full. Free up space in Settings › Offline data.',
      'der Speicher dieses Geräts ist voll. Schaffen Sie Platz unter Einstellungen › Offline-Daten.',
      'el almacenamiento de este dispositivo está lleno. Libere espacio en Ajustes › Datos sin conexión.'
    ],
    causeUnknown: ['cause inconnue. Le détail est dans le diagnostic.', 'unknown cause. The detail is in Diagnostics.',
      'Ursache unbekannt. Die Einzelheiten stehen in der Diagnose.', 'causa desconocida. El detalle está en el diagnóstico.'
    ],
    causeJoin: ['{head} : {cause}', '{head}: {cause}', '{head}: {cause}', '{head}: {cause}'],
    // la tête des deux points de passation (SOG-0606, décision de l'ergonome) : le nom du module est celui du menu ({m}, pris dans la table du cadre)
    handoffNone: ['Rien n’a été transmis à « {m} »', 'Nothing was passed to “{m}”', 'An „{m}“ wurde nichts übergeben',
      'No se ha pasado nada a «{m}»'
    ],
    launcherFound: ['Lanceur détecté : rechargez la page pour l’utiliser.', 'Launcher detected: reload the page to use it.',
      'Starter erkannt: Laden Sie die Seite neu, um ihn zu verwenden.', 'Lanzador detectado: recargue la página para usarlo.'
    ],
    jobLate: ['L’envoi de vos données est long : le travail part avec ce que ce poste contient déjà.',
      'Sending your data is slow: the job starts with what this workstation already holds.',
      'Das Senden Ihrer Daten dauert lange: die Aufgabe startet mit dem, was dieser Rechner schon hat.',
      'El envío de sus datos tarda: el trabajo empieza con lo que este equipo ya tiene.'
    ],
    ivaoOk: ['Compte IVAO relié à cet appareil.', 'IVAO account linked to this device.', 'IVAO-Konto mit diesem Gerät verbunden.',
      'Cuenta IVAO vinculada a este dispositivo.'
    ],
    ivaoFailState: [
      'Ce retour d’IVAO ne correspond à aucune connexion en cours (demande expirée, lanceur redémarré ou demande faite ailleurs) : reconnectez-vous.',
      'This return from IVAO matches no sign-in in progress (request expired, launcher restarted or request made elsewhere): sign in again.',
      'Diese Rückkehr von IVAO passt zu keiner laufenden Anmeldung (Anfrage abgelaufen, Starter neu gestartet oder anderswo gestellt): erneut anmelden.',
      'Este retorno de IVAO no corresponde a ningún inicio de sesión en curso (solicitud caducada, lanzador reiniciado o hecha en otro lugar): vuelva a iniciar sesión.'
    ],
    ivaoFailIvao: ['IVAO a refusé la connexion ({e}).', 'IVAO refused the sign-in ({e}).', 'IVAO hat die Anmeldung abgelehnt ({e}).',
      'IVAO rechazó el inicio de sesión ({e}).'
    ],
    ivaoFailConfig: ['Pas d’application IVAO réglée sur le lanceur.', 'No IVAO application set on the launcher.',
      'Keine IVAO-Anwendung auf dem Starter eingerichtet.', 'Ninguna aplicación IVAO configurada en el lanzador.'
    ],
    ivaoFail: ['Connexion à IVAO refusée ({e}).', 'IVAO sign-in refused ({e}).', 'IVAO-Anmeldung abgelehnt ({e}).',
      'Inicio de sesión en IVAO rechazado ({e}).'
    ],
    // la compagnie courante dans l'en-tête et son sélecteur (SOG-0213) : le code à côté du nom de l'application, les compagnies (sept au plus) sous les applications
    co: {
      title: ['Compagnie', 'Airline', 'Fluggesellschaft', 'Aerolínea'],
      label: ['Compagnie : {a}', 'Airline: {a}', 'Fluggesellschaft: {a}', 'Aerolínea: {a}'],
      differs: ['Ce vol ou ce compte rendu est pour la compagnie {w} ; la compagnie de l’appareil est {c}.',
        'This flight or report is for airline {w}; the device’s airline is {c}.',
        'Dieser Flug oder Bericht gehört zur Fluggesellschaft {w}; die des Geräts ist {c}.',
        'Este vuelo o informe es para la aerolínea {w}; la del dispositivo es {c}.'
      ]
    },
    // coupe-boucle des rechargements (SOG-0209) : la cause est dite telle que le cadre la connaît (technique, en anglais)
    loop: ['Rechargements en série arrêtés : {c}', 'Chain of reloads stopped: {c}', 'Serie von Neuladungen angehalten: {c}',
      'Serie de recargas detenida: {c}'
    ],
    // SOG-0484 : la cause quand les rechargements ne sont pas ceux du cadre (le navigateur, un autre script) : dite dans la langue de l'appareil
    loopForeign: ['pas du cadre (navigation « {type} »)', 'not the frame ({type} navigation)', 'nicht vom Rahmen (Navigation „{type}“)',
      'no del marco (navegación «{type}»)'
    ],
    // ctx.needLauncher : la raison, dite pareil dans tous les modules (SOG-0208)
    need: {
      none: [
        'Cette fonction passe par le lanceur du poste, et aucun lanceur ne sert cette page : ouvrez la suite par le lanceur de votre ordinateur.',
        'This function goes through the workstation’s launcher, and no launcher serves this page: open the suite through your computer’s launcher.',
        'Diese Funktion läuft über den Starter des Arbeitsplatzes, und diese Seite wird von keinem Starter ausgeliefert: Öffnen Sie die Suite über den Starter Ihres Rechners.',
        'Esta función pasa por el lanzador del puesto y ningún lanzador sirve esta página: abra la suite desde el lanzador de su ordenador.'
      ],
      down: ['Le lanceur du poste ne répond pas : relancez-le, puis réessayez.',
        'The workstation’s launcher is not answering: start it again, then retry.',
        'Der Starter des Arbeitsplatzes antwortet nicht: Starten Sie ihn neu und versuchen Sie es erneut.',
        'El lanzador del puesto no responde: vuelva a iniciarlo y reintente.'
      ],
      lan: ['Cette fonction n’est offerte que sur l’ordinateur où tourne le lanceur, pas sur un appareil appairé.',
        'This function is offered only on the computer that runs the launcher, not on a paired device.',
        'Diese Funktion gibt es nur auf dem Rechner, auf dem der Starter läuft, nicht auf einem gekoppelten Gerät.',
        'Esta función solo se ofrece en el ordenador que ejecuta el lanzador, no en un dispositivo emparejado.'
      ],
      undeclared: ['Ce module n’a pas déclaré les routes du lanceur dont il a besoin (meta.launcher).',
        'This module has not declared the launcher routes it needs (meta.launcher).',
        'Dieses Modul hat die benötigten Starter-Routen nicht deklariert (meta.launcher).',
        'Este módulo no ha declarado las rutas del lanzador que necesita (meta.launcher).'
      ],
      // la suite a été arrêtée voulument depuis cet onglet : une seule voix, sans « Réessayer » (le geste en attente s'oublie)
      stopped: ['La suite est arrêtée sur ce poste. Pour la retrouver, relancez {quoi}.',
        'The suite is stopped on this computer. To get it back, start {quoi} again.',
        'Die Suite ist auf diesem Rechner beendet. Um sie wieder zu nutzen, starten Sie {quoi} neu.',
        'La suite está detenida en este equipo. Para recuperarla, vuelva a iniciar {quoi}.'
      ],
      // l'ordre d'arrêt a été donné mais le lanceur répond toujours (l'armement de 30 s tombe) : jamais en silence
      notStopped: ['La suite ne s’est pas arrêtée. Réessayez.', 'The suite did not stop. Try again.',
        'Die Suite wurde nicht beendet. Versuchen Sie es erneut.',
        'La suite no se ha detenido. Inténtelo de nuevo.'
      ],
      retry: ['Réessayer', 'Retry', 'Erneut versuchen', 'Reintentar'],
      back: ['Le lanceur répond de nouveau.', 'The launcher is answering again.', 'Der Starter antwortet wieder.',
        'El lanzador responde de nuevo.'
      ],
      still: ['Le lanceur ne répond toujours pas.', 'The launcher is still not answering.', 'Der Starter antwortet weiterhin nicht.',
        'El lanzador sigue sin responder.'
      ]
    },
    tabsNav: ['Navigation principale', 'Main navigation', 'Hauptnavigation', 'Navegación principal'],
    // bloc d'état en tête des Réglages et pastille du ⚙ de l'en-tête (frame/SPEC.md § 3.1)
    info: {
      news: ['à voir', 'something to see', 'Hinweise vorhanden', 'algo que ver'],
      title: ['État', 'Status', 'Status', 'Estado'],
      // le lanceur du poste vient de disparaître (SOG-0208) : ce qui en dépend s'arrête, la copie de l'appareil reste utilisable
      launcherDown: ['Le lanceur du poste ne répond plus', 'The workstation’s launcher is not answering any more',
        'Der Starter des Arbeitsplatzes antwortet nicht mehr', 'El lanzador del puesto ya no responde'
      ],
      launcherDownSub: [
        'Les calculs et les mises à jour qui passent par lui sont arrêtés ; vos documents restent sur cet appareil. Touchez pour réessayer.',
        'What goes through it (calculations, updates) is stopped; your documents stay on this device. Touch to try again.',
        'Was darüber läuft (Berechnungen, Aktualisierungen), ist angehalten; Ihre Dokumente bleiben auf diesem Gerät. Zum Wiederholen tippen.',
        'Lo que pasa por él (cálculos, actualizaciones) está detenido; sus documentos se quedan en este dispositivo. Toque para reintentar.'
      ],
      trailShared: [
        'Votre position est partagée avec le groupe et reste dans l’historique du dépôt ; la trace de votre vol reste sur cet appareil.',
        'Your position is shared with the group and stays in the repository’s history; the track of your flight stays on this device.',
        'Ihre Position wird mit der Gruppe geteilt und bleibt in der Historie des Repositorys; die Spur Ihres Flugs bleibt auf diesem Gerät.',
        'Su posición se comparte con el grupo y queda en el historial del repositorio; la traza de su vuelo se queda en este dispositivo.'
      ],
      flight: ['Vol en cours › {m}', 'Flight in progress › {m}', 'Flug läuft › {m}', 'Vuelo en curso › {m}'],
      report: ['CR à écrire pour le vol du {date} {dep}→{arr}', 'Report to write for the flight of {date} {dep}→{arr}',
        'Bericht zu schreiben für den Flug vom {date} {dep}→{arr}', 'Informe por escribir del vuelo del {date} {dep}→{arr}'
      ],
      synced: ['Données : synchronisées il y a {d}', 'Data: synchronised {d} ago', 'Daten: vor {d} synchronisiert',
        'Datos: sincronizados hace {d}'
      ],
      never: ['Données : jamais synchronisées', 'Data: never synchronised', 'Daten: nie synchronisiert',
        'Datos: nunca sincronizados'
      ],
      syncing: ['Données : synchronisation en cours…', 'Data: synchronising…', 'Daten: Synchronisation läuft…',
        'Datos: sincronizando…'
      ],
      conflicts: ['Données : {n} conflit(s) à examiner', 'Data: {n} conflict(s) to review', 'Daten: {n} Konflikt(e) zu prüfen',
        'Datos: {n} conflicto(s) por revisar'
      ],
      localOnly: ['Données : sur cet appareil, rien à synchroniser', 'Data: on this device, nothing to synchronise',
        'Daten: auf diesem Gerät, nichts zu synchronisieren', 'Datos: en este dispositivo, nada que sincronizar'
      ],
      pending: ['{n} écriture(s) en attente', '{n} write(s) pending', '{n} Schreibvorgang/-vorgänge ausstehend',
        '{n} escritura(s) pendiente(s)'
      ],
      noPending: ['aucune écriture en attente', 'no writes pending', 'keine Schreibvorgänge ausstehend',
        'ninguna escritura pendiente'
      ],
      transport: ['Échange : {x}', 'Transport: {x}', 'Übertragung: {x}', 'Transporte: {x}'],
      tr: {
        local: ['cet appareil', 'this device', 'dieses Gerät', 'este dispositivo'],
        launcher: ['lanceur', 'launcher', 'Starter', 'lanzador'],
        github: ['GitHub', 'GitHub', 'GitHub', 'GitHub'],
        gitlab: ['GitLab', 'GitLab', 'GitLab', 'GitLab']
      },
      // transport lanceur : le poste qui sert la page et l'état de l'échange (l'hôte n'est plus dans l'en-tête du téléphone)
      launcher: ['Lanceur : {h} · {s}', 'Launcher: {h} · {s}', 'Starter: {h} · {s}', 'Lanzador: {h} · {s}'],
      offline: ['Hors ligne : travail sur la copie de l’appareil', 'Offline: working on this device’s copy',
        'Offline: Arbeit auf der Kopie dieses Geräts', 'Sin conexión: se trabaja con la copia del dispositivo'
      ],
      // téléphone : le trigramme, l'erreur de synchronisation, la position réelle et l'aide, qui ne sont plus dans l'en-tête
      who: ['Trigramme non réglé : vos documents restent sur cet appareil', 'Trigram not set: your documents stay on this device',
        'Kürzel nicht eingestellt: Ihre Dokumente bleiben auf diesem Gerät',
        'Trigrama no definido: sus documentos se quedan en este dispositivo'
      ],
      whoSub: ['Touchez pour le régler', 'Tap to set it',
        'Tippen, um es zu setzen',
        'Toque para definirlo'
      ],
      // SOG-0607 (lot B) : un travail tenu en mémoire seulement — la ligne en tête du bloc d'état, sa sous-ligne (la cause, au ton du bloc : « Touchez pour… »), la pastille d'en-tête à plus de 760 px
      unsaved: ['Travail non gardé : {w}. Il sera perdu si la page se ferme.',
        'Work not kept: {w}. It will be lost if the page closes.',
        'Arbeit nicht gesichert: {w}. Sie geht verloren, wenn die Seite geschlossen wird.',
        'Trabajo no guardado: {w}. Se perderá si se cierra la página.'
      ],
      unsavedFull: ['Le stockage de cet appareil est plein. Touchez pour libérer de la place.',
        'This device’s storage is full. Tap to free up space.',
        'Der Speicher dieses Geräts ist voll. Tippen, um Platz zu schaffen.',
        'El almacenamiento de este dispositivo está lleno. Toque para liberar espacio.'
      ],
      unsavedUnknown: ['Cause inconnue. Touchez pour voir le détail.', 'Unknown cause. Tap to see the detail.',
        'Ursache unbekannt. Tippen, um die Einzelheiten zu sehen.',
        'Causa desconocida. Toque para ver el detalle.'
      ],
      unsavedPill: ['Non gardé', 'Not kept', 'Nicht gesichert', 'No guardado'],
      // état de la base aéronautique (ligne ajoutée tant qu'elle charge ou que rien n'est publié ; « aucun accès réglé » n'a pas de ligne : absent n'est pas échoué)
      base: {
        loading: ['Base aéronautique en cours de chargement…', 'Aeronautical database loading…',
          'Luftfahrtdatenbank wird geladen…', 'Base aeronáutica cargándose…'
        ],
        unpublished: ['Base aéronautique non publiée dans le dépôt des données',
          'Aeronautical database not published in the data repository',
          'Luftfahrtdatenbank nicht im Datenrepository veröffentlicht', 'Base aeronáutica no publicada en el repositorio de datos'
        ]
      },
      error: ['Données : erreur de synchronisation{e}', 'Data: synchronisation error{e}', 'Daten: Synchronisationsfehler{e}',
        'Datos: error de sincronización{e}'
      ],
      position: ['Position : {s}', 'Position: {s}', 'Position: {s}', 'Posición: {s}'],
      // couche météo (ctx.weather) : la PART du quota de 24 h utilisée sur cet appareil (l'ergonome, 24 déc. 2026 : jamais un nombre d'appels) ; 100 % = la limite du jour d'Open-Meteo, marge comprise (weather_store.js `dayShare`)
      weather: ['Météo : {p}\u202f% du quota de 24 h utilisé', 'Weather: {p}% of the 24-hour quota used',
        'Wetter: {p}\u00a0% des 24-Stunden-Kontingents verbraucht',
        'Meteorología: {p}\u00a0% de la cuota de 24 h utilizada'
      ],
      weatherUnder: ['Météo : moins de 1\u202f% du quota de 24 h utilisé', 'Weather: less than 1% of the 24-hour quota used',
        'Wetter: weniger als 1\u00a0% des 24-Stunden-Kontingents verbraucht',
        'Meteorología: menos del 1\u00a0% de la cuota de 24 h utilizada'
      ],
      // fin de cycle AIRAC de ce qui est publié (INTEGRATION § 15.3) : {s} la base ou les procédures, {c} cycle, {d} date,
      // {n} le cycle à construire ; « construire », jamais « publier » : rien n'est à envoyer tant que rien n'est construit ;
      // dépassé, la ligne dit d'abord de télécharger les sources du cycle {n} (reconstruire avec celles d'avant redonne le même
      // cycle : l'utilisateur reconstruisait en boucle une base restée en 2610, 1er nov. 2026)
      // la version de la suite, dernière ligne du bloc d'état : git describe et la date du commit
      version: ['SOG {v} · {d}', 'SOG {v} · {d}', 'SOG {v} · {d}', 'SOG {v} · {d}'],
      // la ligne qui mène à « Vider les copies du dépôt » (Réglages › Appareil : SOG-0324)
      reset: ['Quelque chose semble bizarre ? Vider les copies du dépôt', 'Looks odd? Empty the repository copies',
        'Seltsam? Repository-Kopien leeren', '¿Algo raro? Vaciar las copias del repositorio'
      ],
      staleTag: ['Version ancienne · Recharger', 'Old version · Reload', 'Alte Version · Neu laden', 'Versión antigua · Recargar'],
      staleShort: ['Recharger', 'Reload', 'Neu laden', 'Recargar'],
      stale: ['Cette page est plus ancienne que le lanceur : recharger', 'This page is older than the launcher: reload',
        'Diese Seite ist älter als der Starter: neu laden', 'Esta página es más antigua que el lanzador: recargar'
      ],
      cycleOld: ['{s} : cycle {c} dépassé : téléchargez les sources du cycle {n}, puis reconstruisez',
        '{s}: cycle {c} out of date: download the sources of cycle {n}, then rebuild',
        '{s}: Zyklus {c} veraltet: Laden Sie die Quellen des Zyklus {n} herunter und erstellen Sie dann neu',
        '{s}: ciclo {c} caducado: descargue las fuentes del ciclo {n} y luego reconstruya'
      ],
      cycleEnds: ['{s} : le cycle {c} se termine le {d}, rien de construit pour {n}',
        '{s}: cycle {c} ends on {d}, nothing built for {n}',
        '{s}: Zyklus {c} endet am {d}, nichts für {n} erstellt', '{s}: el ciclo {c} termina el {d}, nada construido para {n}'
      ],
      cycleBase: ['Base aéronautique', 'Aeronautical database', 'Luftfahrtdatenbank', 'Base aeronáutica'],
      cycleProc: ['Procédures', 'Procedures', 'Verfahren', 'Procedimientos'],
      weatherSub: ['Prévisions Open-Meteo', 'Open-Meteo forecasts', 'Open-Meteo-Vorhersagen', 'Previsiones Open-Meteo']
    },
    // plein écran d'un module fixe (bouton de la couche de superposition : il montre « quitter » une fois en plein écran)
    full: {
      enter: ['Plein écran', 'Full screen', 'Vollbild', 'Pantalla completa'],
      exit: ['Quitter le plein écran', 'Exit full screen', 'Vollbild beenden', 'Salir de pantalla completa']
    },
    device: ['Réglages', 'Settings', 'Einstellungen', 'Ajustes'],
    help: ['Aide', 'Help', 'Hilfe', 'Ayuda'],
    // le bouton « Signaler » de l'en-tête (SOG-0335) : son nom entier, l'icône seule
    report: ['Signaler un problème ou une demande', 'Report a problem or make a request', 'Ein Problem melden oder einen Wunsch äußern',
      'Informar de un problema o hacer una petición'
    ],
    back: ['Revenir à {m}', 'Back to {m}', 'Zurück zu {m}', 'Volver a {m}'],
    host: ['Lanceur de {h}', 'Launcher on {h}', 'Starter auf {h}', 'Lanzador de {h}'],
    who: ['Trigramme ?', 'Trigram?', 'Kürzel?', '¿Trigrama?'],
    anonAdopted: ['{n} document(s) écrit(s) sans trigramme repris sous {tri}.',
      '{n} document(s) written without a trigram taken over under {tri}.',
      '{n} ohne Kürzel geschriebene(s) Dokument(e) unter {tri} übernommen.',
      '{n} documento(s) escrito(s) sin trigrama retomado(s) bajo {tri}.'
    ],
    hostTitle: [
      'Appli servie par le lanceur du poste « {h} » sur le réseau local : ses données, son simulateur, son relais. Pas de hors ligne sur cet appareil (page en http).',
      'App served by the launcher of the computer “{h}” on the local network: its data, its simulator, its relay. No offline use on this device (page over http).',
      'App vom Starter des Rechners „{h}“ im lokalen Netz bereitgestellt: seine Daten, sein Simulator, sein Relais. Kein Offline-Betrieb auf diesem Gerät (Seite über http).',
      'Aplicación servida por el lanzador del equipo «{h}» en la red local: sus datos, su simulador, su relé. Sin uso sin conexión en este dispositivo (página en http).'
    ],
    live: {
      // SOG-0622 : une position qui n'arrive plus se DIT, sur tout écran, une fois par épisode ; une position qui ne peut pas être écrite aussi (la tête ; la cause est celle du cadre)
      lost: ['Position perdue depuis {n} min.', 'Position lost for {n} min.', 'Position seit {n} Min. verloren.',
        'Posición perdida desde hace {n} min.'
      ],
      notSaved: ['Trace du vol non enregistrée', 'Flight track not saved', 'Flugspur nicht gespeichert', 'Traza del vuelo no guardada'],
      title: ['Position réelle du vol : {s}, {t}', 'Actual position of the flight: {s}, {t}',
        'Tatsächliche Position des Flugs: {s}, {t}',
        'Posición real del vuelo: {s}, {t}'
      ],
      waiting: ['Position réelle du vol : en attente (GPS de l’appareil ou session IVAO / VATSIM)',
        'Actual position of the flight: waiting (this device’s GPS or an IVAO / VATSIM session)',
        'Tatsächliche Position des Flugs: wartet (GPS des Geräts oder IVAO-/VATSIM-Sitzung)',
        'Posición real del vuelo: en espera (GPS del dispositivo o sesión IVAO / VATSIM)'
      ],
      waitingSim: ['Position réelle du vol : en attente (simulateur de ce poste, GPS de l’appareil ou session IVAO / VATSIM)',
        'Actual position of the flight: waiting (this computer’s simulator, the device’s GPS or an IVAO / VATSIM session)',
        'Tatsächliche Position des Flugs: wartet (Simulator dieses Rechners, GPS des Geräts oder IVAO-/VATSIM-Sitzung)',
        'Posición real del vuelo: en espera (simulador de este equipo, GPS del dispositivo o sesión IVAO / VATSIM)'
      ],
      gpsOn: ['Utiliser la position (GPS) de cet appareil pendant le vol', 'Use this device’s position (GPS) during the flight',
        'Die Position (GPS) dieses Geräts während des Flugs verwenden', 'Usar la posición (GPS) de este dispositivo durante el vuelo'
      ],
      gpsOff: ['Ne plus utiliser la position de cet appareil', 'Stop using this device’s position',
        'Position dieses Geräts nicht mehr verwenden',
        'Dejar de usar la posición de este dispositivo'
      ],
      insecure: [
        'Le GPS de cet appareil n’est pas disponible sur une page ouverte en http depuis le réseau local (le navigateur ne le donne qu’en https ou sur le poste lui-même).',
        'This device’s GPS is not available on a page opened over http from the local network (the browser gives it only over https or on the computer itself).',
        'Das GPS dieses Geräts ist auf einer über http aus dem lokalen Netz geöffneten Seite nicht verfügbar (der Browser gibt es nur über https oder auf dem Rechner selbst).',
        'El GPS de este dispositivo no está disponible en una página abierta en http desde la red local (el navegador solo lo da en https o en el propio equipo).'
      ],
      denied: ['Position refusée par le navigateur : à autoriser dans ses réglages.',
        'Position refused by the browser: allow it in its settings.',
        'Position vom Browser verweigert: in seinen Einstellungen erlauben.',
        'Posición rechazada por el navegador: autorícela en sus ajustes.'
      ]
    },
    paneOpen: ['Afficher {m} à côté', 'Show {m} alongside', '{m} daneben anzeigen', 'Mostrar {m} al lado'],
    paneClose: ['Fermer le volet {m}', 'Close the {m} pane', 'Bereich {m} schließen', 'Cerrar el panel {m}'],
    loadErr: ['Module « {m} » impossible à charger : {e}', 'Module “{m}” could not be loaded: {e}',
      'Modul „{m}“ konnte nicht geladen werden: {e}', 'No se pudo cargar el módulo «{m}»: {e}'
    ],
    // un écran qui ne se charge pas (SOG-0267) : la cause dite, quoi faire, le diagnostic à copier
    loadOffline: [
      'L’écran « {m} » n’a pas pu être chargé : pas de réponse du réseau, et il n’est pas gardé sur cet appareil. Il se chargera de lui-même au retour du réseau.',
      'The “{m}” screen could not be loaded: no answer from the network, and it is not kept on this device. It will load by itself when the network is back.',
      'Der Bildschirm „{m}“ konnte nicht geladen werden: keine Antwort aus dem Netz, und er ist nicht auf diesem Gerät gespeichert. Er lädt sich von selbst, sobald das Netz wieder da ist.',
      'No se pudo cargar la pantalla «{m}»: sin respuesta de la red y no está guardada en este dispositivo. Se cargará sola cuando vuelva la red.'
    ],
    loadMetaDown: ['L’écran « {m} » n’a pas pu être chargé : un de ses fichiers a manqué au démarrage (le navigateur garde l’échec).',
      'The “{m}” screen could not be loaded: one of its files was missing at startup (the browser keeps the failure).',
      'Der Bildschirm „{m}“ konnte nicht geladen werden: Eine seiner Dateien fehlte beim Start (der Browser merkt sich den Fehler).',
      'No se pudo cargar la pantalla «{m}»: faltó uno de sus archivos al arrancar (el navegador conserva el fallo).'
    ],
    loadReload: ['Recharger la page', 'Reload the page', 'Seite neu laden', 'Recargar la página'],
    loadDetails: ['Détails', 'Details', 'Details', 'Detalles'],
    loadCopy: ['Copier le diagnostic', 'Copy the diagnostic', 'Diagnose kopieren', 'Copiar el diagnóstico'],
    loadCopied: ['Diagnostic copié.', 'Diagnostic copied.', 'Diagnose kopiert.', 'Diagnóstico copiado.'],
    loadCopyManual: ['Copie impossible ici : le diagnostic est sélectionné ci-dessous, copiez-le à la main.',
      'Could not copy here: the diagnostic is selected below, copy it by hand.',
      'Kopieren ist hier nicht möglich: Die Diagnose ist unten markiert, kopieren Sie sie von Hand.',
      'No se puede copiar aquí: el diagnóstico está seleccionado abajo, cópielo a mano.'
    ],
    // un écran de service qui déclare une route que le lanceur de ce poste ne publie pas (GET /__setup/routes, R-C4)
    screenLevel: ['Cet écran n’est pas proposé à ce niveau d’usage : voir Réglages.',
      'This screen is not offered at this usage level: see Settings.',
      'Dieser Bildschirm wird auf dieser Nutzungsstufe nicht angeboten: siehe Einstellungen.',
      'Esta pantalla no se ofrece en este nivel de uso: vea Ajustes.'
    ]
  };
  /** Durée lisible depuis une date ISO (« 4 min », « 2 h », « 3 j »). */
  const ago = iso => {
    const s = Math.max(0, (Date.now() - Date.parse(iso)) / 1e3);
    return s < 60 ? `${Math.round(s)} s` : s < 3600 ? `${Math.round(s / 60)} min` : s < 86400 ? `${Math.round(s / 3600)} h` : `${Math.round(s / 86400)} ${t(['j', 'd', 'T', 'd'])}`;
  };

  // ---------------------------------------------------------------- notifications et questions (jamais de dialogue natif)
  /** Les notes au-dessus de la barre collante d'une vue (.f-bar, résultat ou enregistrement) quand elle est collée en bas de
   *  la fenêtre : --f-bar-clear sur .f-notes (frame.css) = la distance du haut de la barre au bas de la fenêtre, plus 8 px.
   *  Suivi seulement tant qu'une note est affichée (taille de la barre, fenêtre, défilement) ; écrit seulement si cela change. */
  const notesClear = (() => {
    const watched =
      new Set(); // toutes les barres qui comptent sont suivies, pas seulement la plus haute : une autre qui grandit peut devenir la plus haute
    let clear = '',
      raf = 0,
      on = false;
    const ro = new ResizeObserver(() => later()),
      later = () => raf ||= requestAnimationFrame(measure),
      OPT = {
        capture: true,
        passive: true
      };

    function measure() {
      raf = 0;
      const box = $('fNotes'),
        h = innerHeight;
      window.FrameNotesMore?.paintFor(box, noteQueue, t); // SOG-0886 : « +n » ; N271 : aussi avec une note à action
      let best = null,
        top = h;
      // la barre visible la plus haute parmi celles collées dans la moitié basse de la fenêtre (une vue cachée n'a pas de boîte) : .f-bar, ou le pied qu'un écran déclare lui-même par data-f-foot (le pied de l'atelier des missions : SOG-0517)
      const all = box.childElementCount ? [...document.querySelectorAll('.f-bar, [data-f-foot]')] : [];
      for (const b of all) {
        const r = b.getClientRects().length ? b.getBoundingClientRect() : null;
        if (r && r.height && r.top > h / 2 && r.top < top && r.bottom <= h + 1) {
          best = b;
          top = r.top;
        }
      }
      // toutes sont observées (A45 : la barre d'un module est la plus haute, la barre d'un autre écran grandit et la dépasse : sans son observation les notes restaient sous elle)
      for (const b of watched)
        if (!all.includes(b)) {
          ro.unobserve(b);
          watched.delete(b);
        }
      for (const b of all)
        if (!watched.has(b)) {
          ro.observe(b);
          watched.add(b);
        }
      const v = best ? `${Math.ceil(h - top + 8)}px` : '';
      if (v !== clear) {
        clear = v;
        if (v) box.style.setProperty('--f-bar-clear', v);
        else box.style.removeProperty('--f-bar-clear');
      }
      const want = box.childElementCount > 0;
      if (want !== on) {
        on = want;
        const listen = on ? 'addEventListener' : 'removeEventListener';
        window[listen]('resize', later, OPT);
        document[listen]('scroll', later, OPT);
        if (!on) {
          for (const b of watched) ro.unobserve(b);
          watched.clear();
        }
      }
    }
    // `now` : la mesure tout de suite, avant que la note ait une première image (SOG-0605 : une note ne naît jamais sur une barre) ; la mesure en attente devient inutile
    later.now = () => {
      if (raf) cancelAnimationFrame(raf);
      measure();
    };
    return later;
  })();
  // SOG-0605 : ce qui apparaît seul ne vole pas un toucher — pendant ses premières 400 ms (valeur de l'ergonome), une note laisse passer les touchers vers ce qu'il y a dessous
  const NOTE_ARM_MS = 400;
  const NOTE_QUEUE_MAX = 8,
    noteQueue = []; // les notes qui attendent leur tour (SOG-0131, SOG-0886)
  // Les quatre genres que le cadre connaît (faute de classe de l'atelier, qui passait 'error' : la note s'affichait sans bruit, dans le style par défaut, et partait en 6 s) : tout autre genre est
  // montré comme une information ET dit dans la console (une fois par genre), jamais au pilote.
  const NOTE_KINDS = ['err', 'warn', 'ok', 'info'],
    kindsTold = new Set();
  /** Notification flottante : effacée seule (6 s, erreur 12 s) ou par sa croix. kind : info, ok, warn, err. o.action
   *  { label, run } : un bouton d'action, et la notification reste jusqu'au clic. o.at 'gesture' : la note RÉPOND à un geste (« Annuler » d'un verdict) : à
   *  l'ordinateur, en bas à droite, près du geste, hors de la pile du haut ; au téléphone, la pile du bas. Une seule à la fois, montrée tout de suite (jamais en file).
   *  o.source (facultatif, N271) : d'où vient une note à action ; une plus ancienne de la même source cède à la nouvelle ; une information cède devant une note à action : elle attend en tête de la file, comptée par « +n ». */
  function notify(text, kind = 'info', o = {}) {
    if (!NOTE_KINDS.includes(kind)) {
      if (!kindsTold.has(kind)) {
        kindsTold.add(kind);
        console.warn(`notify : le genre « ${String(kind).slice(0, 20)} » est inconnu (err, warn, ok ou info) : la note est montrée comme une information`);
      }
      kind = 'info';
    }
    // une note par clé (par défaut : sa sorte et son texte) : la même note remplace celle qui est affichée (ou celle qui attend) au lieu de s'empiler
    const key = o.key || `${kind}|${text}`;
    for (const old of $('fNotes').querySelectorAll('.f-note'))
      if (old.dataset.key === key) old.remove();
    const q = noteQueue.findIndex(x => x.key === key);
    if (q >= 0) noteQueue.splice(q, 1);
    const gesture = o.at === 'gesture';
    window.FrameNotesMore?.arrive($('fNotes'), noteQueue, o); // « Annuler » répond au DERNIER geste ; N271 : une même source
    const note = {
      text,
      kind,
      key,
      o
    };
    // chaque notification est annoncée à son appel, qu'elle soit affichée tout de suite ou attende son tour (un téléphone n'en montre qu'une) : le journal des essais (tests/v3/lib.py) s'en sert
    window.dispatchEvent(new CustomEvent('frame-note', {
      detail: {
        text,
        kind,
        key,
        label: o.action?.label || ''
      }
    }));
    // SOG-0131, SOG-0886 : une note à la fois sur un téléphone, trois au plus sur un écran, les autres attendent (« +n ») ; une erreur passe devant une information, une note à action ne bloque jamais la file
    const shown = window.FrameNotesMore?.stacked($('fNotes')) ?? [];
    if (!(gesture && window.FrameNotesMore?.apart()) && shown.length >= window.FrameNotesMore?.cap()) {
      const bump = window.FrameNotesMore.yields(shown, kind, o);
      if (!bump && !gesture) {
        noteQueue.push(note);
        // le plafond ne jette qu'une information, puis une réussite, puis une alerte : jamais une erreur ni une note à action (la file dépasse alors le plafond plutôt que de perdre l'utilisateur)
        if (noteQueue.length > NOTE_QUEUE_MAX) {
          const gone = ['info', 'ok', 'warn'].map(k => noteQueue.findIndex(x => x.kind === k && !x.o.action)).find(i => i >= 0);
          if (gone !== undefined) noteQueue.splice(gone, 1);
        }
        return notesClear();
      }
      if (bump) {
        noteQueue.unshift(bump._note);
        bump.remove();
      }
    }
    showNote(note);
  }
  // SOG-0606 : une écriture refusée par le navigateur ne montre JAMAIS son texte brut au pilote (c'est un texte du navigateur : anglais, non fiable). Le cadre lit la cause par son
  // CODE (le nom de l'erreur, que la couche d'écriture laisse passer intact), la range, texte brut compris, dans le diagnostic (page.writeFailures, Réglages › À propos › Diagnostic),
  // et rend { code: 'full' | 'unknown', raw, text } : `text` est la cause dite en quatre langues (écrite ici, une fois) ; `raw` n'est jamais affiché. `writeFailText(e, tête, fichier)` compose « {tête} : {cause} » :
  // la tête est celle du propriétaire (« Mission non enregistrée »), jamais la cause. Le diagnostic (page.writeFailures, en mémoire, vidé au rechargement, dix au plus) garde pour chacune :
  // l'heure, la tête, le code, le texte brut coupé à 200 signes et le NOM du fichier refusé (son contenu jamais).
  const WRITE_FAIL_MAX = 10,
    WRITE_RAW_MAX = 200,
    WRITE_HEAD_MAX = 80,
    writeFails = [];

  /** Le disque est-il plein ? Par le NOM de l'erreur (QuotaExceededError, NS_ERROR_DOM_QUOTA_REACHED), ou son code historique (22, 1014). */
  const isFull = e => ['QuotaExceededError', 'NS_ERROR_DOM_QUOTA_REACHED'].includes(String(e?.name || '')) || e?.code === 22 || e
    ?.code === 1014;

  function writeFailure(e, o = {}) {
    const name = String(e?.name || ''),
      full = isFull(e),
      msg = String(e?.message ?? (name ? '' : e ?? '')),
      raw = `${name}${name && msg ? ': ' : ''}${msg}`.slice(0, WRITE_RAW_MAX),
      code = full ? 'full' : 'unknown',
      text = t(full ? T.causeFull : T.causeUnknown);
    writeFails.push({
      at: new Date().toISOString(),
      head: String(o.head ?? '').slice(0, WRITE_HEAD_MAX),
      code,
      raw,
      file: String(o.file ?? '').slice(0, 120)
    });
    if (writeFails.length > WRITE_FAIL_MAX) writeFails.shift();
    return {
      code,
      raw,
      text
    };
  }
  /** La phrase d'un écran pour une écriture refusée : « {tête} : {cause} » ; la cause est celle du cadre, la tête celle du propriétaire ; `fichier` : le nom du fichier refusé (au diagnostic seulement). */
  const writeFailText = (e, head, file) => t(T.causeJoin, {
    head: String(head ?? ''),
    cause: writeFailure(e, {
      head,
      file
    }).text
  });
  // SOG-0828 : une lecture en échec (page collée, fichier gardé illisible) — le détail (le texte de l'erreur peut citer ce qui a été lu) reste EN MÉMOIRE, dix au plus, 200 signes. Il se
  // lit à l'écran du diagnostic et « Copier » l'emporte (le pilote peut nous le transmettre) ; jamais joint d'office à un signalement, jamais dans un fichier ni dans le dépôt des
  // données, jamais dans ctx.diagnostic().
  const readFails = [];

  function readFailure(e, o = {}) {
    const name = String(e?.name || ''),
      msg = String(e?.message ?? (name ? '' : e ?? ''));
    readFails.push({
      at: new Date().toISOString(),
      head: String(o.head ?? '').slice(0, WRITE_HEAD_MAX),
      raw: `${name}${name && msg ? ': ' : ''}${msg}`.slice(0, WRITE_RAW_MAX),
      file: String(o.file ?? '').slice(0, 120)
    });
    if (readFails.length > WRITE_FAIL_MAX) readFails.shift();
  }
  // SOG-0607 : un module DÉCLARE un « travail tenu en mémoire seulement » (un brouillon qui n'a pas pu être écrit) et le RELÂCHE dès qu'une écriture est confirmée. Tant qu'une déclaration tient,
  // l'avertissement du NAVIGATEUR (beforeunload, le même gestionnaire que celui de ctx.unsaved, plus bas) est armé à la fermeture et au rechargement ; sans déclaration, il ne l'est jamais. Le cadre ne pose aucune question au changement de module
  // (celui qui va aux Réglages libérer de la place ne doit rien voir) et le démontage d'un module ne relâche rien : c'est le module qui relâche. `quoi` : { fr, en, de, es } ou les quatre textes.
  const memoryHeld = new Set();
  let memorySaid = 0;

  function memoryOnly(what, e, o = {}) {
    const row = Array.isArray(what) ? what : what && typeof what === 'object' ? [what.fr, what.en, what.de, what.es] : [what, what, what,
        what
      ],
      item = {
        what: [0, 1, 2, 3].map(i => String(row[i] ?? row[0] ?? '').slice(0, 80)),
        code: isFull(e) ? 'full' :
          'unknown' // la cause, donnée à la déclaration (l'erreur de l'écriture refusée) : elle dit où mène la ligne du bloc d'état
      };
    memoryHeld.add(item);
    paintStatus(); // la ligne, le point du ⚙ et la pastille : tout de suite, sans rechargement
    // SOG-0828 : `say` — le geste du pilote vient d'être refusé (« Enregistrer ») : la phrase de la pastille est dite tout de suite, elle part avec le relâchement
    const said = o.say ? `unsaved-${++memorySaid}` : '';
    if (said) notify(unsavedNote(item), 'err', {
      key: said
    });
    let done = false;
    return () => {
      if (done) return;
      done = true;
      memoryHeld.delete(item);
      if (said) dismissNote(said);
      paintStatus(); // le signe part dès que tout est écrit, sans rechargement
    };
  }
  /** Les travaux tenus en mémoire seulement, dans la langue de l'écran (diagnostic, tests). */
  const memoryOnlyList = () => [...memoryHeld].map(i => t(i.what));
  /** Les lignes du bloc d'état : une par travail, EN TÊTE (devant le jeton, devant le reste), au rouge d'erreur ; la toucher mène au remède (Données hors ligne si le stockage est plein, le diagnostic sinon). */
  const unsavedItems = () => [...memoryHeld].map((it, i) => ({
    k: `unsaved-${i}`,
    text: t(T.info.unsaved, {
      w: t(it.what)
    }),
    sub: t(it.code === 'full' ? T.info.unsavedFull : T.info.unsavedUnknown),
    go: it.code === 'full' ? '#settings?card=offline' : 'diag',
    attn: true,
    level: 'urgent'
  }));
  const cap1 = s => s.charAt(0).toUpperCase() + s.slice(1);
  /** La notification d'un travail non gardé (la pastille d'en-tête la rend au toucher) : la phrase du bloc d'état, puis la cause avec son chemin (la phrase des notifications). */
  const unsavedNote = it => `${t(T.info.unsaved, { w: t(it.what) })} ${cap1(t(it.code === 'full' ? T.causeFull : T.causeUnknown))}`;
  /** La pastille d'en-tête « Non gardé » (plus de 760 px ; sur un téléphone le point du ⚙ et la ligne la remplacent). Écrit seulement si cela change. */
  function paintUnsaved() {
    const b = $('fUnsaved');
    if (!b) return;
    const show = memoryHeld.size > 0;
    if (b.hidden === show) b.hidden = !show;
    if (!show) return;
    const html = `${Icons?.svg('alert') || ''}<span>${esc(t(T.info.unsavedPill))}</span>`,
      title = unsavedItems().map(i => i.text).join(' ');
    if (b.innerHTML !== html) b.innerHTML = html;
    if (b.title !== title) b.title = title;
  }
  /** La tête d'une passation refusée : « Rien n'a été transmis à « {module} » », le module nommé comme le menu l'écrit (la table du cadre, jamais un texte en dur). */
  const handoffHead = id => {
    const m = APP.modules.find(x => x.id === id);
    return t(T.handoffNone, {
      m: m ? t(m.label) : String(id ?? '')
    });
  };
  /** Vrai si une note de cette clé et de ce genre est affichée ou attend dans la file. */
  const noteLive = (key, kind) => noteQueue.some(x => x.key === key && x.kind === kind) || [...$('fNotes').querySelectorAll('.f-note')]
    .some(n => n.dataset.key === key && n.dataset.kind === kind);
  /** Retire une note par sa clé (SOG-0600 : « pas de position réelle » se retire d'elle-même quand la position arrive) : celle qui est affichée et celle qui attend dans la file d'un téléphone ;
   *  rien si elle n'existe plus. La minuterie de la note affichée s'éteint seule (la note n'est plus dans la page). */
  function dismissNote(key) {
    const k = String(key ?? '');
    for (let i = noteQueue.length - 1; i >= 0; i--)
      if (noteQueue[i].key === k) noteQueue.splice(i, 1);
    let shown = false;
    for (const n of $('fNotes').querySelectorAll('.f-note'))
      if (n.dataset.key === k) {
        n.remove();
        shown = true;
      }
    if (shown) {
      notesClear();
      nextNote();
    }
  }
  /** La note suivante de la file, quand plus aucune n'est affichée : une note sans action d'abord (une note à action attend, elle ne bloque pas les autres). */
  function nextNote() {
    while (noteQueue.length && window.FrameNotesMore?.stacked($('fNotes')).length < window.FrameNotesMore?.cap()) {
      const i = noteQueue.findIndex(x => !x.o.action);
      showNote(noteQueue.splice(i < 0 ? 0 : i, 1)[0]);
    }
  }
  /** Pose une note : effacée seule (6 s, erreur 12 s) ou par sa croix ; action : un bouton, la note reste jusqu'au clic. */
  function showNote(note) {
    const {
      text,
      kind,
      key,
      o
    } = note;
    const n = document.createElement('div');
    n.className = 'f-note';
    n.dataset.kind = kind;
    n.dataset.key = key;
    if (o.at === 'gesture') n.dataset.at = 'gesture'; // frame.css : en bas à droite à l'ordinateur
    n._note = note;
    n.dataset.fresh = ''; // frame.css : pas de toucher pendant NOTE_ARM_MS (SOG-0605)
    n.innerHTML = `<span>${esc(text)}</span>${o.action ? `<button type="button" data-act>${esc(o.action.label)}</button>` : ''}<button type="button" data-x aria-label="${esc(t(T.close))}">✕</button>`;
    const drop = () => {
      if (!n.isConnected) return; // déjà partie (une erreur l'a devancée, ou la même note l'a remplacée)
      n.remove();
      notesClear();
      nextNote();
    };
    n.querySelector('[data-x]').onclick = drop;
    if (o.action) n.querySelector('[data-act]').onclick = () => {
      drop();
      o.action.run();
    };
    $('fNotes').append(window.FrameNotesMore?.tap(n, o, drop) ?? n); // o.tap : le texte devient un bouton (SOG-0381)
    // sa place au-dessus des barres fixes est calculée ici, avant la première image : plus de « posée puis remontée » (SOG-0605)
    notesClear.now();
    setTimeout(() => n.removeAttribute('data-fresh'), NOTE_ARM_MS);
    if (!o.action || o.ms) setTimeout(drop, o.ms || (kind === 'err' ? 12e3 :
      6e3)); // o.ms : une note à action qui s'efface seule (« Annuler » d'un verdict)
  }
  /** Fenêtre de question du cadre : html du contenu, boutons ; promesse résolue par onDone(valeur) ; Échap : annuler. */
  function modal(html, onReady, cls = '') {
    return new Promise(res => {
      const m = document.createElement('div');
      m.className = cls ? `f-modal ${cls}` : 'f-modal';
      m.innerHTML = `<div role="dialog" aria-modal="true">${html}</div>`;
      const close = v => {
        m.remove();
        document.removeEventListener('keydown', key);
        res(v);
      };
      const key = e => {
        if (e.key !== 'Escape') return;
        // la touche est prise : sans cela, l'écran ouvert dessous la lirait aussi, la fenêtre déjà ôtée
        e.preventDefault();
        close(null);
      };
      document.addEventListener('keydown', key);
      document.body.append(m);
      onReady(m, close);
    });
  }
  /** Le corps d'une question (frame/lib/ask_body.js) : ses paragraphes, ses groupes titrés (`o.sections`) et sa note grise (`o.note`) ; que des textes, échappés, jamais du HTML. */
  const askSections = o => window.FrameAskBody?.sections(o, esc) ?? '';
  /** Question oui / non (`text` : un texte, ou une liste de paragraphes) : promesse de vrai (OK) ou faux ; `o.ok`, `o.cancel` : les libellés des boutons ; `o.danger: true` : la question détruit ou écrase (le geste « ok » perd quelque chose) : le bouton PLEIN est celui qui ne perd rien (« non »), « ok » est en contour, le départ est sur « non » et un toucher hors de la boîte vaut « non » comme Échap (l'ergonome, 23 déc. 2026) ; `o.focus: 'no'` seul : le départ sur « non » sans changer le poids ; `o.sections`, `o.note` : askSections. Les boutons et leur câblage : frame/lib/ask_body.js. */
  const ask = (text, o = {}) => modal(`${window.FrameAskBody?.paragraphs(text, esc) ?? esc(text)}${askSections(o)}${window.FrameAskBody.buttons(o, esc(o.ok || t(T.ok)), esc(o.cancel || t(T.cancel)))}`, (m, close) => window.FrameAskBody.wire(m, close, o)).then(v => !!v);
  /** Saisie d'un texte : promesse du texte, null si annulé. */
  const askText = (text, o = {}) => modal(`<label class="f-field">${esc(text)}<input data-in value="${esc(o.value || '')}" placeholder="${esc(o.placeholder || '')}"></label><div class="f-row"><button type="button" class="primary" data-ok>${esc(o.ok || t(T.ok))}</button><button type="button" data-no>${esc(o.cancel || t(T.cancel))}</button></div>`,
    (m, close) => {
      const i = m.querySelector('[data-in]');
      m.querySelector('[data-ok]').onclick = () => close(i.value);
      m.querySelector('[data-no]').onclick = () => close(null);
      i.addEventListener('keydown', e => {
        if (e.key === 'Enter') close(i.value);
      });
      i.focus();
    });

  // ---------------------------------------------------------------- appels sortants des modules
  /** Réponse « hors ligne » immédiate (statut 503, en-tête x-sog-offline), jamais d'exception. */
  const offline = reason => new Response(null, {
    status: 503,
    statusText: 'offline',
    headers: reason ? {
      'x-sog-offline': '1',
      'x-sog-reason': reason
    } : {
      'x-sog-offline': '1'
    }
  });
  // SOG-0198 : le lanceur borne le relais (tools/launch.py NET_PER_HOST 2, NET_TOTAL 4) et refuse le suivant tout de suite (503, X-SOG-Reason: busy, Retry-After). Le
  // cadre fait donc la queue AVANT d'appeler : deux appels à la fois par hôte, quatre en tout, les suivants attendent leur tour (dans l'ordre d'arrivée) et un appelant
  // ne voit jamais « occupé » ; un « occupé » reçu quand même (un autre onglet, un autre poste) est rejoué après Retry-After, BUSY_RETRIES fois au plus, puis rendu tel
  // quel. Les mêmes bornes que le lanceur : tout changement d'un côté se fait de l'autre.
  const RELAY_PER_HOST = 2,
    RELAY_TOTAL = 4,
    BUSY_RETRIES = 3,
    BUSY_DEFAULT_S = 2,
    BUSY_MAX_S = 10,
    BUSY_MIN_S = .25;
  const relayQ = {
    all: 0,
    host: new Map(),
    wait: []
  };
  /** Les places libres : la plus ancienne attente qui peut partir part (l'ordre d'arrivée, sans qu'un hôte plein retienne les autres). */
  function relayPump() {
    for (let i = 0; i < relayQ.wait.length && relayQ.all < RELAY_TOTAL; i++) {
      const w = relayQ.wait[i];
      if ((relayQ.host.get(w.host) || 0) >= RELAY_PER_HOST) continue;
      relayQ.wait.splice(i--, 1);
      relayQ.all++;
      relayQ.host.set(w.host, (relayQ.host.get(w.host) || 0) + 1);
      w.go();
    }
  }
  /** Une place de relais pour cet hôte, attendue au besoin ; rend la fonction qui la libère (une fois). */
  function relayTake(host, signal) {
    return new Promise(res => {
      if (signal?.aborted) return res(null);
      const w = {
        host,
        go: () => {
          signal?.removeEventListener('abort', leave);
          let done = false;
          res(() => {
            if (done) return;
            done = true;
            relayQ.all--;
            relayQ.host.set(host, (relayQ.host.get(host) || 1) - 1);
            relayPump();
          });
        }
      };
      // un appelant qui renonce en attendant sa place la quitte : rien ne part, la place suivante est à celui d'après (null : abandonné)
      const leave = () => {
        const i = relayQ.wait.indexOf(w);
        if (i >= 0) relayQ.wait.splice(i, 1);
        res(null);
      };
      signal?.addEventListener('abort', leave, {
        once: true
      });
      relayQ.wait.push(w);
      relayPump();
    });
  }
  /** Retry-After du lanceur en secondes, borné (BUSY_MIN_S à BUSY_MAX_S) ; 2 s sans en-tête lisible. */
  const busyDelay = r => {
    const n = parseFloat(r.headers.get('retry-after'));
    return Math.min(BUSY_MAX_S, Math.max(BUSY_MIN_S, Number.isFinite(n) ? n : BUSY_DEFAULT_S)) * 1000;
  };
  // sites relayés par le lanceur (clés et CORS de son côté : tools/launch.py, POST /__setup/net) ; sans lanceur, appel direct seulement vers ceux qui l'autorisent (CORS)
  // ; tout autre site extérieur : 503 marqué x-sog-unreachable météo : aviationweather.gov (METAR / TAF, pas de CORS) par le relais seulement ; sans lanceur, METAR par
  // metar.vatsim.net (sans clé), TAF par avwx.rest avec la clé de l'appareil, ajoutée ici (jamais vue par un module) prévisions par niveau de pression (vents,
  // températures : fuel) : api.open-meteo.com, sans clé, CORS ouvert
  const RELAY = ['www.simbrief.com', 'api.ivao.aero', 'api.vatsim.net', 'data.vatsim.net', 'my.vatsim.net', 'aviationweather.gov',
      'metar.vatsim.net', 'api.open-meteo.com'
    ],
    DIRECT = ['www.simbrief.com', 'api.ivao.aero', 'metar.vatsim.net', 'avwx.rest', 'api.open-meteo.com', 'data.vatsim.net'],
    // tuiles d'altitude Terrarium (relief du profil et courbes de niveau de la Carte, modules/maps/SPEC.md § 2.1) : appelées directement, ce chemin seulement de l'hôte (s3.amazonaws.com en sert bien d'autres), en https et en lecture (GET)
    DIRECT_PATHS = [
      ['s3.amazonaws.com', '/elevation-tiles-prod/']
    ];
  // clé personnelle avwx.rest (TAF sans lanceur) : sur l'appareil seulement, avec le jeton GitHub, dans device/keys.json (rangement de l'identité : IndexedDB, politique
  // cache, hors des sauvegardes, jamais synchronisée : voir « clés de l'appareil » plus bas) ; lue en mémoire, jamais rendue à une page
  let avwx = '';
  const avwxKey = () => avwx;
  /** Clé météo de l'appareil, pour la carte des réglages : présence, enregistrement, effacement, essai (TAF d'un
   *  terrain) ; la clé elle-même n'est jamais relue. */
  const weatherKey = {
    has: () => !!avwxKey(),
    async save(key) {
      const k = String(key || '').trim();
      avwx = k;
      await keepKeys();
      return !!k;
    },
    async clear() {
      avwx = '';
      await keepKeys();
    },
    async test(icao = 'LFPG') {
      const r = await net.fetch(`https://avwx.rest/api/taf/${encodeURIComponent(String(icao).trim().toUpperCase())}`);
      const why = r.headers.get('x-sog-offline') ? 'offline' : r.headers.get('x-sog-unreachable') ? 'no key' : r.status === 401 ||
        r.status === 403 ? 'key refused' : r.ok ? 'ok' : `HTTP ${r.status}`;
      return {
        ok: r.ok,
        status: r.status,
        message: why
      };
    }
  };
  // compte IVAO du pilote par le relais (R1b) : { access_token, refresh_token, expires_at, scope }, dans device/keys.json avec le jeton GitHub et la clé météo (hors des
  // sauvegardes, jamais synchronisé) ; reçu une fois par le retour de l'OpenID d'IVAO (#ivao-return?…, adresse remplacée aussitôt), renouvelé par le relais (son secret)
  let ivaoTok = null;
  /** Retour de l'OpenID d'IVAO (le lanceur renvoie vers #ivao-return?… ) : jetons gardés, adresse remplacée — ni
   *  l'historique, ni la page, ni un journal ne les gardent ; une erreur est dite. */
  async function takeIvaoReturn() {
    if (!location.hash.startsWith('#ivao-return?')) return;
    // un retour sans demande faite ici (un lien forgé qui poserait le compte d'un autre), ou vieille de plus de 15 minutes (9e5 ms ; 13 = longueur de « #ivao-return? »), ou déjà reprise, se lit comme « state » : rien n'est gardé ; la marque est retirée au remplacement de l'adresse (replaceState reçoit undefined : pas d'état)
    const q = new URLSearchParams(window.FrameIvaoMark.spent() ? location.hash.slice(13) : 'error=state');
    history.replaceState(null, '', `${location.pathname}${location.search}#settings?card=ivao`);
    const at = q.get('access_token') || '',
      err = (q.get('error') || 'refused').slice(0, 60);
    // la vraie raison : un retour sans demande en cours (expirée, lanceur redémarré, faite ailleurs), un refus d'IVAO avec son code, une application absente ; jamais « state » seul
    if (!at) return notify(err === 'state' ? t(T.ivaoFailState) : err === 'config' ? t(T.ivaoFailConfig) : err.startsWith('ivao:') ? t(
      T.ivaoFailIvao, {
        e: err.slice(5)
      }) : t(T.ivaoFail, {
      e: err
    }), 'err');
    ivaoTok = {
      access_token: at,
      refresh_token: q.get('refresh_token') || '',
      expires_at: +q.get('expires_at') || 0,
      scope: (q.get('scope') || '').slice(0, 200)
    };
    await keepKeys();
    notify(t(T.ivaoOk), 'ok');
  }
  /** Compte IVAO pour les Réglages et les modules : état (jamais le jeton), connexion par le relais, déconnexion, jeton du
   *  moment (renouvelé par le relais à moins de 5 minutes de sa fin) ou null. */
  const ivao = {
    status: () => ivaoTok ? {
      connected: true,
      expires_at: ivaoTok.expires_at,
      scope: ivaoTok.scope
    } : {
      connected: false
    },
    async connect() {
      const r = await launcherRequest('ivao/oauth/start', {
        json: {}
      });
      if (r?.body?.ok && /^https:\/\//.test(r.body.url || '')) {
        // la demande est notée dans cet onglet (sessionStorage) avant de partir chez IVAO : takeIvaoReturn ne reprend qu'un retour qui la suit
        location.assign((window.FrameIvaoMark.note(), r.body.url));
        return {
          ok: true
        };
      }
      return {
        ok: false,
        status: r?.status || 0,
        message: r?.body?.message || '',
        // sans application IVAO réglée (409) : l'adresse de retour à déclarer chez IVAO, et si c'est celle du relais
        redirect: typeof r?.body?.redirect === 'string' ? r.body.redirect : '',
        relay: r?.body?.relay === true
      };
    },
    /** L'application IVAO est-elle réglée sur ce lanceur (le poste ou le relais) ? { app, relay } ; null sans lanceur. */
    async setup() {
      const r = await launcherRequest('ivao/oauth');
      return r?.body && typeof r.body.app === 'boolean' ? {
        app: r.body.app,
        relay: r.body.relay === true
      } : null;
    },
    /** Délier : le jeton révoqué chez IVAO par le lanceur (s'il le peut), puis effacé ici ; { revoked }. */
    async disconnect() {
      const tok = ivaoTok?.refresh_token || ivaoTok?.access_token || '';
      const r = tok ? await launcherRequest('ivao/oauth/revoke', {
        json: {
          token: tok
        }
      }) : null;
      ivaoTok = null;
      await keepKeys();
      return {
        revoked: r?.body?.revoked === true
      };
    }
    // token() (le jeton à jour, renouvelé par le relais) : retiré faute de lecteur (R-C3) ; il reviendra avec le lecteur du tracker d'IVAO, et la route ivao/oauth/refresh du lanceur avec lui
  };
  let launcherHere = null; // { data, dataGit, host, lan, lnm } si la page est servie par un lanceur (relevé au démarrage)
  let suiteVersion = null; // la version de la suite ({ version, date }), lue par readVersion
  // client du lanceur (frame/lib/launcher.js, INTEGRATION § 15) : chargé au démarrage ; le cadre s'en sert pour lui-même (Réglages, fiches .lnmperf d'aerodb : toutes ses routes), un module par ctx.launcher (ce que son meta.launcher déclare)
  let LC = null,
    lcFor = null,
    lcClient = null;
  // ---- l'état du lanceur (SOG-0208) : 'none' (aucun ne sert la page), 'lan' (appareil appairé : ses routes y sont refusées), 'up', 'down' (il
  // répondait, il ne répond plus : arrêté, redémarré). Ce que le cadre en sait vient de ce qu'il fait déjà : le client du lanceur (un appel qui
  // échoue par le réseau) et le transport des données (sa dernière erreur « hors ligne »). Un lanceur 'down' est cherché de nouveau toutes les 8 s ;
  // l'état change une fois, l'événement `frame-launcher` { state } de window le dit (modules : ctx.launcherState, ctx.needLauncher).
  let launcherDown = false,
    launcherWatch = 0;
  const LAUNCHER_PROBE_MS = 8000;
  const launcherState = () => !launcherHere ? 'none' : launcherHere.lan ? 'lan' : launcherDown ? 'down' : 'up';
  /** Le lanceur ne répond plus (pour le libellé du bouton de synchronisation : ce n'est pas « hors ligne »). */
  const launcherLost = () => launcherState() === 'down';
  // ce qu'on relance quand le lanceur ne répond plus (SOG-0984) : le code que le lanceur donne pendant qu'il répond, gardé sur l'appareil ; frame/lib/relaunch.js
  const relaunch = window.FrameRelaunch.create({
      t
    }),
    relaunchWhat = relaunch.what;
  /** La détection du lanceur, qui en retient le code « quoi relancer » au moment où elle le lit. */
  async function detectLauncher(lost) {
    const found = await FD.launcher.detect(lost);
    if (found) relaunch.note(FD.launcher.relaunch);
    return found;
  }
  // ---- l'arrêt voulu (SOG-0984) : Réglages › Arrêter la suite arme `launcherStopping()` AVANT d'envoyer l'ordre ; le lanceur qui cesse alors de répondre est dit « arrêté » dans
  // cet onglet, une seule voix (la phrase de Réglages) : ni la note « ne répond plus » du téléphone, ni l'élément d'état, ni la veille de 8 s ; le bouton de synchronisation dit
  // « Suite arrêtée », les écrans qui se chargent et ctx.needLauncher disent que la suite est arrêtée (sans « Réessayer »). `launcherState()` reste 'down' pour les modules.
  // L'armement tombe au retour du lanceur, au désarmement, ou après 30 s si le lanceur n'a pas cessé de répondre ; un rechargement de la page l'efface.
  const watchLauncher = {
    start: () => launcherWatch ||= setInterval(() => void recheckLauncher(), LAUNCHER_PROBE_MS),
    stop: () => {
      clearInterval(launcherWatch);
      launcherWatch = 0;
    }
  };
  /** L'état du lanceur dit à la page : l'événement `frame-launcher` { state, stopped[, lapsed] }, le bloc d'état, le bouton. `lapsed: true` : l'armement d'un arrêt voulu est tombé après 30 s, le lanceur répond
   *  toujours (Réglages éteint alors « La suite s'arrête… » et rallume son bouton, sans minuteur à lui). */
  function announceLauncher(extra) {
    window.dispatchEvent(new CustomEvent('frame-launcher', {
      detail: {
        state: launcherState(),
        stopped: launcherStopped(),
        ...extra
      }
    }));
    lastStatus ? paintSync(lastStatus) : paintStatus();
  }
  const stopWanted = FrameLauncherStop.create({ // frame/lib/launcher_stop.js
      isDown: () => launcherDown,
      dismissNote,
      watch: watchLauncher,
      announce: announceLauncher,
      lapsed: () => notify(t(T.need.notStopped), 'warn', {
        key: 'launcher-stop' // la voix de l'échec ; l'événement { lapsed: true } (launcher_stop.js) ne fait qu'avertir la page
      })
    }),
    launcherStopped = stopWanted.stopped, // vrai quand l'arrêt est voulu dans cet onglet ET que le lanceur ne répond plus
    launcherStopping = stopWanted.stopping; // arme (ou, avec false, désarme) : avant l'ordre d'arrêt, à retirer s'il est refusé
  /** Pose l'état « le lanceur ne répond plus » (une seule fois par changement) : l'événement, le bloc d'état, le bouton. */
  function setLauncherDown(v) {
    if (!launcherHere || v === launcherDown) return;
    launcherDown = v;
    if (!v) stopWanted.cleared(); // il répond de nouveau (suite relancée à la main) : l'onglet redevient ordinaire
    sayGone(v); // avant l'événement : un module qui répond par needLauncher remplace la note du départ par la sienne
    if (v && !stopWanted.armed()) watchLauncher.start();
    else if (!v) watchLauncher.stop();
    announceLauncher();
  }
  /** SOG-0692 : le départ du lanceur, dit en mots là où l'en-tête ne les porte pas (téléphone : le bouton de synchronisation n'y est pas, le ⚙ n'a qu'un
   *  point) : une note au départ, une par départ — jamais à chaque recherche des 8 s ; au retour, « Le lanceur répond de nouveau. » si le départ a été dit.
   *  L'état qui dure reste le point du ⚙. Sur un écran, le bouton de synchronisation le dit déjà : rien de plus. */
  let goneSaid = false;

  function sayGone(gone) {
    if (gone) {
      if (stopWanted.armed()) return; // l'arrêt est voulu dans cet onglet : la phrase de Réglages est la seule voix
      goneSaid = matchMedia('(max-width: 760px)').matches;
      if (goneSaid && !noteLive('launcher-need', 'warn')) notify(t(T.sync.launcherLost),
        'warn', { // la raison d'un module (« Réessayer »), déjà là, dit le départ : une seule note
          key: 'launcher-gone'
        });
    } else if (goneSaid) {
      goneSaid = false;
      dismissNote('launcher-gone');
      notify(t(T.need.back), 'ok', {
        key: 'launcher-need'
      });
    }
  }
  /** Cherche le lanceur de nouveau (« Réessayer », la veille d'un lanceur parti, un lanceur lancé après la page) : vrai s'il répond ; un lanceur
   *  trouvé alors qu'aucun n'était connu rebranche le transport, comme au démarrage. */
  let probing = null;
  const recheckLauncher = () => probing ||= probeLauncher().finally(() => {
    probing = null;
  });
  async function probeLauncher() {
    // SOG-0692 : cette même requête dit aussi le départ — un échec par le réseau marque le lanceur parti ; une réponse, même mauvaise, non
    const found = await detectLauncher(() => setLauncherDown(true)).catch(() => null);
    if (!found) return false;
    const was = launcherHere;
    if (!was) {
      launcherHere = found;
      await loadDevice();
      readVersion();
      window.dispatchEvent(new CustomEvent('frame-launcher', {
        detail: {
          state: launcherState(),
          stopped: false
        }
      }));
    } else if (launcherDown || found.app !== was.app || found.suite !== was.suite || found.version?.version !== was.version?.version ||
      found.host !== was.host ||
      found.data !== was.data ||
      found.dataGit !== was.dataGit || found.lan !== was.lan) {
      // un lanceur relancé peut servir une autre version (le cartouche « Version ancienne · Recharger » vient de lui-même, sans Maj + F5) ou un autre état de data/ (SOG-0215)
      const wiring = found.data !== was.data || found.dataGit !== was.dataGit || found.lan !== was.lan;
      launcherHere = found;
      if (wiring) await loadDevice();
      readVersion();
      paintStatus();
    }
    // l'erreur « hors ligne » du transport s'efface avec une passe réussie : sans elle, l'état de la synchronisation, relu aussitôt, dirait de nouveau « parti »
    if (launcherDown) {
      await FD.sync().catch(() => {});
      const st = await FD.status().catch(() => null);
      if (st) lastStatus = st;
    }
    setLauncherDown(false);
    return true;
  }
  /** fetch du client du lanceur : un appel qui échoue par le réseau (le lanceur ne répond plus) le marque ; une réponse, quelle qu'elle soit, dit qu'il est là. */
  async function launcherFetch(...a) {
    try {
      const r = await fetch(...a);
      if (launcherDown) void recheckLauncher();
      return r;
    } catch (e) {
      // la lecture permanente de la pastille (quiet) ne dit pas le départ : la veille du cadre le dit, une fois
      if (e?.name !== 'AbortError' && !a[1]?.quiet) setLauncherDown(true);
      throw e;
    }
  }
  /** Client du lanceur qui sert la page (refait si la détection change) ; null sans lanceur. */
  const launcherClient = () => {
    if (!LC || !launcherHere) return null;
    if (lcFor !== launcherHere) {
      lcFor = launcherHere;
      lcClient = LC.launcherClient({
        root: ROOT,
        info: launcherHere,
        fetch: launcherFetch,
        onLost: () => setLauncherDown(true),
        before: () => FD.sendPending?.(), // ce qui attend dans data/ part d'abord (SOG-0279, SOG-0400)
        ui: [notify, dismissNote, t], // SOG-0658 : la phrase « poste occupé » et la demande en attente (frame/lib/busy.js)
        onWait: w => {
          FD.noteJobWait?.(w); // le repère de temps, dans le diagnostic du cadre
          if (w.late) notify(t(T.jobLate), 'warn', {
            key: 'job-late'
          });
        }
      });
    }
    return lcClient;
  };
  // la table des routes du lanceur de ce poste (GET /__setup/routes, R-C4) : lue une fois par lanceur détecté ; null sans réponse ou sans table (lanceur plus ancien)
  let routesOf = null,
    routesP = null;
  const launcherRoutes = () => {
    if (routesOf !== launcherHere) {
      routesOf = launcherHere;
      routesP = launcherRequest('routes').then(r => Array.isArray(r?.body?.routes) ? new Set(r.body.routes.map(x => String(x.path)
        .replace(/^\/__setup\//, ''))) : null);
    }
    return routesP;
  };
  /** Une route déclarée (« devices », un préfixe « regen/ », l'annulation d'un travail « …/cancel ») publiée par la table have. */
  const published = (r, have) => r.endsWith('/') ? [...have].some(x => x.startsWith(r)) : have.has(r) || (r.endsWith('/cancel') && have
    .has(r
      .slice(0, -7)));
  /** Appel du cadre à une route du lanceur : { status, body } ou null (ni lanceur ni réponse) ; jamais d'exception. */
  const launcherRequest = (route, opts) => launcherClient()?.request(route, opts) ?? Promise.resolve(null);
  /** Les travaux du lanceur de ce poste (la route regen/job, sous l'identité du pilote) : null sans lanceur ou depuis un appareil appairé (la feuille de route, la ligne « Sur le poste » des Réglages). */
  const launcherJobs = () => LC?.jobsFor(launcherClient(), launcherHere, identity.trigram) ?? null;
  const JP = () => window.FrameJobsPill; // la pastille des travaux du lanceur : frame/lib/jobs_pill.js
  let airlineP = Promise.resolve(); // première lecture de la compagnie, en cours au démarrage
  /** ctx.placeholder(el, height) : réserve la place d'un bloc dont le contenu arrive après le premier rendu (V3_SPECIFICATION § 7.1
   *  règle 22, SOG-0132) : el garde au moins height (nombre de pixels, ou « 8rem », « 120px », « 30vh ») dès maintenant et montre un « … »
   *  discret (aria-busy) ; rend done(keep) à appeler quand le contenu est posé : le « … » part et la hauteur réservée aussi (keep : elle
   *  reste). Poser la hauteur finale, ou proche : un bloc plus court que sa réserve déplace ce qui est dessous, une seule fois. */
  function placeholder(el, height) {
    if (!(el instanceof Element)) return () => {};
    const h = typeof height === 'number' && height > 0 ? `${Math.round(height)}px` : /^\d+(\.\d+)?(px|rem|em|vh)$/.test(String(height)) ? String(height) :
      '';
    if (h) el.style.setProperty('--f-hold', h);
    el.classList.add('f-hold');
    el.setAttribute('aria-busy', 'true');
    let ended = false;
    return keep => {
      if (ended) return;
      ended = true;
      el.removeAttribute('aria-busy');
      if (!keep) {
        el.classList.remove('f-hold');
        el.style.removeProperty('--f-hold');
      }
    };
  }
  /** Hôte du site de la compagnie (ctx.airline.site, en https) : relayé ou appelé en lecture seule (GET) ; '' sinon. */
  const siteHost = () => {
    try {
      const u = new URL(airline.site || '');
      return u.protocol === 'https:' ? u.hostname : '';
    } catch {
      return '';
    }
  };
  const unreachable = () => new Response(null, {
    status: 503,
    statusText: 'unreachable',
    headers: {
      'x-sog-unreachable': '1'
    }
  });
  // attente au plus de la première lecture de la compagnie par un appel vers un hôte non listé (31 oct. 2026 : sans borne, les tuiles de relief pouvaient attendre avec elle toute la lecture de l'arbre ; aléa de la coupe de la Carte, non reproduit)
  const AIRLINE_WAIT = 3000,
    directPath = u => DIRECT_PATHS.some(([h, p]) => u.hostname === h && u.pathname.startsWith(p));
  const net = {
    online: () => navigator.onLine !== false,
    /** fetch par le cadre : hors ligne, réponse 503 tout de suite ; relais du lanceur pour les sites de RELAY et le site
     *  de la compagnie (GET seulement) ; appel direct pour la même origine, les sites de DIRECT et le site de la
     *  compagnie (GET) ; sinon 503 ; jamais d'exception. */
    async fetch(url, init = {}) {
      if (navigator.onLine === false) return offline();
      let u;
      try {
        u = new URL(url, location.href);
      } catch {
        return unreachable();
      }
      // un hôte qui n'est ni de la même origine ni d'une liste connue peut être le site de la compagnie : sa première
      // lecture est attendue avant de décider, AIRLINE_WAIT au plus ; passé ce délai, la décision est celle sans site de
      // compagnie (un hôte non listé : refusé, jamais autorisé par défaut), le site étant reconnu aux lectures suivantes ;
      // un hôte de DIRECT_PATHS (tuiles de relief) ne l'attend pas : sa décision ne dépend pas de la compagnie
      if (!airlineKnown && u.origin !== location.origin && !RELAY.includes(u.hostname) && !DIRECT.includes(u.hostname) && !
        directPath(u)) await Promise.race([airlineP, new Promise(r => setTimeout(r, AIRLINE_WAIT))]);
      const site = !!siteHost() && u.protocol === 'https:' && u.hostname === siteHost();
      if (site && String(init.method || 'GET').toUpperCase() !== 'GET') return unreachable(); // jamais d'envoi vers le site
      try {
        if (u.origin === location.origin) return await fetch(u, init);
        if (launcherHere && (RELAY.includes(u.hostname) || site)) {
          // le relais rend la réponse du site telle quelle (pas du JSON du lanceur) : le seul appel direct du cadre au lanceur ; en file par hôte
          // (relayTake), un « occupé » reçu quand même rejoué (SOG-0198) ; la raison du lanceur (X-SOG-Reason : busy, timeout, reset, refused,
          // unreachable, http-<code>) est rendue à l'appelant telle quelle, X-SOG-Offline restant le seul signe de « hors ligne »
          const body = JSON.stringify({
            url: u.href,
            method: init.method || 'GET',
            accept: new Headers(init.headers || {}).get('Accept') || '',
            contentType: new Headers(init.headers || {}).get('Content-Type') || '',
            body: typeof init.body === 'string' ? init.body : undefined
          });
          for (let n = 0;; n++) {
            const free = await relayTake(u.hostname, init.signal);
            if (!free) return offline('aborted');
            let r;
            try {
              r = await fetch(new URL('__setup/net', ROOT), {
                method: 'POST',
                cache: 'no-store',
                headers: {
                  'X-SOG-Setup': '1',
                  'Content-Type': 'application/json'
                },
                body,
                signal: init
                  .signal // un appel abandonné rend sa place tout de suite (le lanceur finit le sien, la place suivante le rejouera « occupé »)
              });
            } finally {
              free();
            }
            if (r.status === 503 && r.headers.get('x-sog-reason') === 'busy' && n < BUSY_RETRIES) {
              await new Promise(res => setTimeout(res, busyDelay(r)));
              continue;
            }
            return r.headers.get('x-sog-offline') ? offline(r.headers.get('x-sog-reason') || 'unreachable') : r;
          }
        }
        if (u.hostname === 'avwx.rest') {
          // TAF sans lanceur : la clé de l'appareil est ajoutée ici ; sans clé, 503 tout de suite
          const key = avwxKey();
          if (!key) return unreachable();
          const headers = new Headers(init.headers || {});
          headers.set('Authorization', `BEARER ${key}`);
          return await fetch(u, {
            ...init,
            headers
          });
        }
        if (DIRECT.includes(u.hostname) || site || u.protocol === 'https:' && String(init.method || 'GET').toUpperCase() === 'GET' &&
          directPath(u))
          return await fetch(u,
            init);
        return unreachable();
      } catch (e) {
        return offline(e?.name === 'AbortError' ? 'aborted' : 'unreachable');
      }
    }
  };

  // ---------------------------------------------------------------- appareil : usages, identité, transport
  const own = FD.adapter({
    id: 'frame',
    reads: ['device/'],
    writes: [{
      prefix: 'device/',
      policy: 'cache'
    }]
  });
  // clés de l'appareil : jeton GitHub (réglage du dépôt) et clé météo, rangés comme l'identité — document device/keys.json de la base IndexedDB du cadre, politique cache
  // : jamais synchronisés, jamais dans une sauvegarde (frame/store/frame_data.js le laisse hors de dump()). Ils étaient dans localStorage (githubData:frame,
  // githubData:avwx) et Safari les y perdait au relancement alors que l'identité restait (frame/settings/DECISIONS.md, 25 oct 2026). En mémoire pour les lectures
  // synchrones (FD.github.config(), avwxKey()) ; une écriture est mémoire d'abord, puis document. Une seule reprise de l'ancien localStorage, la première fois où le
  // document n'existe pas.
  const KEYS = 'device/keys.json';
  let keysSaved = Promise.resolve(), // dernière écriture du document, que toute relecture attend
    keysEpoch = 0; // compte les écritures : une relecture partie avant l'une d'elles ne remplace pas la mémoire
  /** Garde le jeton et la clé météo actuels en mémoire dans device/keys.json ; promesse de l'écriture. */
  function keepKeys() {
    keysEpoch++;
    const doc = {
      schema: 1,
      github: FD.github.config(),
      avwx,
      ivao: ivaoTok,
      updated_at: new Date().toISOString()
    };
    return keysSaved = keysSaved.then(() => own.put(KEYS, doc)).catch(e => console.error(e));
  }
  FD.github.persist(() => void keepKeys());
  /** Relit device/keys.json en mémoire (rien n'est remplacé si une écriture est partie entre-temps). */
  async function loadKeys() {
    await keysSaved;
    const epoch = keysEpoch,
      doc = await own.get(KEYS);
    if (epoch !== keysEpoch) return;
    if (doc) {
      FD.github.hold(doc.github);
      avwx = typeof doc.avwx === 'string' ? doc.avwx : '';
      ivaoTok = doc.ivao?.access_token ? doc.ivao : null;
      return;
    }
    // aucun document : l'ancien rangement de localStorage, repris une fois puis effacé
    const old = FD.github.legacy();
    let key = '';
    try {
      key = localStorage.getItem('githubData:avwx') || '';
      localStorage.removeItem('githubData:avwx');
    } catch {
      /* stockage indisponible */
    }
    if (old) FD.github.hold(old);
    avwx = key;
    if (old || key) await keepKeys();
  }
  let identity = Object.freeze({}),
    identityLoaded = false, // l'identité a été lue une fois (sans cela, « pas de trigramme » serait une fausse alerte au démarrage)
    usages = {},
    level = 2, // niveau d'usage de l'appareil (1 à 3)
    deviceLevel = 2, // celui que l'appareil a choisi, sans le plancher de l'application affichée (sélecteur d'application)
    airline = Object.freeze({});
  const LEVELS = [1, 2, 3],
    DEFAULT_LEVEL = 2;
  /** Niveau d'usage valide (1 à 3) ; défaut : courant. */
  const levelFrom = v => LEVELS.includes(+v) ? +v : DEFAULT_LEVEL;
  // compagnie : airline/settings.json du dépôt des données (document écrit par le module website, tiré d'avance comme airline/fleet.json : recherche d'appareils hors
  // ligne) ; aucune adresse dans le code : nom, site et pages viennent de ce fichier, {} en son absence
  const AIRLINE = 'airline/settings.json';
  const airlineData = FD.adapter({
    id: 'frame-airline',
    reads: ['airline/'],
    writes: []
  });
  const str = v => typeof v === 'string' ? v.trim() : '';
  /** { name, site, pages: { recordFlight, log, fleet } } d'après le fichier (champs texte seulement), gelé. */
  function airlineOf(v, code = '') {
    if (!v || typeof v !== 'object') return Object.freeze(code ? {
      code
    } : {});
    const p = v.pages && typeof v.pages === 'object' ? v.pages : {};
    // réseaux (IVAO, VATSIM, hors ligne) : les champs simples seulement (texte, nombre, booléen), huit au plus
    const nets = v.networks && typeof v.networks === 'object' && !Array.isArray(v.networks) ? Object.fromEntries(Object.entries(v
      .networks).filter(([, x]) => ['string', 'number', 'boolean'].includes(typeof x)).slice(0, 8).map(([k, x]) => [k, typeof x ===
      'string' ? x.slice(0, 80) : x
    ])) : {};
    return Object.freeze({
      ...(code ? {
        code
      } : {}),
      networks: Object.freeze(nets),
      name: str(v.name),
      kind: str(v.kind), // le genre (va | sog) : l'en-tête et la liste des compagnies le disent par mission_categories.js
      site: str(v.site),
      logo: str(v.logo), // le logo de la compagnie : un fichier du dépôt des données (airline/…), lu par readLogo
      pages: Object.freeze({
        recordFlight: str(p.recordFlight),
        log: str(p.log),
        fleet: str(p.fleet)
      })
    });
  }
  let airlineKnown = false; // la compagnie a été lue une fois (le relais attend cette première lecture pour son site)
  /** Relit la compagnie ; ms : attente au plus (sans ms, jusqu'à la réponse) ; changée, les modules en sont prévenus
   *  (événement « frame-airline » sur window ; ctx.airline donne toujours la dernière). Le premier module n'attend
   *  jamais cette lecture : au premier passage d'un dépôt, elle coûte toute la chaîne de lecture de l'arbre. */
  async function loadAirline(ms = 0) {
    const read = Promise.resolve(typeof FD.airline === 'function' ? FD.airline() : Promise.resolve(airlineData.get(AIRLINE, {
        wait: true
      })).then(v => ({
        settings: v,
        code: '',
        root: 'airline/'
      }))).catch(() => null),
      a = await (ms ? Promise.race([read, new Promise(res => setTimeout(() => res(undefined), ms))]) : read);
    if (a === undefined) return;
    airlineKnown = true;
    // le nombre de compagnies connues (la puce de l'en-tête n'existe que s'il y en a au moins deux) ; lu après la compagnie : l'index est alors là
    if (typeof FD.airlines === 'function') FD.airlines().then(l => {
      if (l.length !== airlineCount) {
        airlineCount = l.length;
        paintCo();
      }
    }).catch(() => {});
    // la compagnie courante de l'appareil (FrameData.airline, § 10.38) : ses réglages, son dossier ; sans index.json, celle d'aujourd'hui (airline/settings.json, code
    // default) (un FrameData sans airline(), celui d'un cadre simulé d'avant § 10.38 : le réglage seul, comme avant)
    const next = airlineOf(a?.settings ?? null, a?.code || '');
    readLogo(next.logo, a?.root); // le fichier a pu changer sans que le réglage change : relu par révision, sans frais
    if (JSON.stringify(next) === JSON.stringify(airline)) return;
    airline = next;
    paintCo();
    window.dispatchEvent(new CustomEvent('frame-airline', {
      detail: airline
    }));
  }
  // ---------------------------------------------------------------- le logo de la compagnie (1er nov. 2026 ; SOG-0123 : png, webp ou svg)
  // Lu, gardé et, pour un svg (entrée non fiable : jamais montré tel quel), converti en png par frame/lib/company_logo.js ; ici, l'appel et l'adresse blob: qu'il garde (null : l'avion teinté).
  let LG = null;
  const logoP = import(new URL('lib/company_logo.js?v=0', document.currentScript.src).href).then(m => LG = m.logoOf({
    FD,
    notify,
    t,
    level: () => level,
    changed: () => paintAppIcon()
  })).catch(e => console.warn('frame/lib/company_logo.js', e));
  const readLogo = (path, root) => logoP.then(() => LG?.read(path, root));
  const appLogoUrl = () => LG?.url() || null;
  // ---- la compagnie courante dans l'en-tête (SOG-0213) : son code à côté du nom de l'application (« Pilote · ITF »), le nom entier en infobulle et en nom accessible ; « ITF ≠ SOG » quand le
  // travail que le module montre (un compte rendu, un vol préparé : ctx.workAirline) garde une autre compagnie que la courante (il la garde : rien n'est réécrit en silence, SOG-0181)
  let workAirline = null; // { module, code } : la compagnie du travail montré, dite par le module
  const coCode = c => String(c || '').slice(0, 8).toUpperCase();
  /** La puce de l'en-tête : le code de la compagnie de l'appareil, SEULEMENT s'il existe au moins deux compagnies (« Personnel » compte) et que celle-ci a un code (pas « default » : une seule
   *  compagnie, sans index) ; « ITF ≠ » quand le travail montré en garde une autre ; le nom entier et le genre en infobulle et nom accessible. Écrite seulement si elle change ; cède, en dernier
   *  recours, au cartouche et à l'état de synchronisation (fitStale). */
  let airlineCount = 0; // les compagnies connues, « personnel » comprise (FrameData.airlines)
  function paintCo() {
    const el = $('fCo');
    if (!el) return;
    const cur = airline.code && airline.code !== 'default' ? airline.code : '',
      want = !!cur && airlineCount >= 2,
      work = want && workAirline && workAirline.module === current?.id && workAirline.code && workAirline.code !== cur ? workAirline
      .code : '',
      txt = want ? work ? `${coCode(cur)} ≠` : coCode(cur) : '',
      who = KM ? KM.airlineText({
        code: cur,
        name: airline.name,
        kind: airline.kind
      }, lang()) : airline.name || coCode(cur),
      title = want ? work ? t(T.co.differs, {
        w: coCode(work),
        c: coCode(cur)
      }) : t(T.co.label, {
        a: who || coCode(cur)
      }) : '';
    if (el.textContent !== txt) el.textContent = txt;
    if (el.dataset.want !== (want ? '1' : '')) el.dataset.want = want ? '1' : '';
    if (el.title !== title) el.title = title;
    if ((el.getAttribute('aria-label') || '') !== title) title ? el.setAttribute('aria-label', title) : el.removeAttribute('aria-label');
    if (el.toggleAttribute) el.toggleAttribute('data-differs', !!work);
    el.hidden = !want;
    fitStale(); // la place : la puce cède en dernier recours
  }
  /** Les compagnies du sélecteur : { code, name, kind, current }, sept au plus (« personnel » toujours : la dernière) ; le genre vient des réglages de chacune. */
  async function airlineChoices() {
    const all = typeof FD.airlines === 'function' ? await FD.airlines().catch(() => []) : [],
      list = all.length > 7 ? [...all.slice(0, 6), all[all.length - 1]] : all;
    return Promise.all(list.map(async a => {
      let kind = a.code === 'perso' ? 'perso' : '';
      if (!kind) try {
        const st = await airlineData.get(a.code === 'default' ? 'airline/settings.json' : `airline/${a.code}/settings.json`);
        kind = typeof st?.kind === 'string' ? st.kind : '';
      } catch {
        /* réglages illisibles : le genre n'est pas dit */
      }
      return {
        code: a.code,
        name: a.name,
        kind,
        current: a.code === airline.code
      };
    }));
  }
  /** L'icône d'une application : le logo pour Compagnie quand il est là, sinon son icône teintée. */
  const appIconHtml = p => p.id === 'company' && appLogoUrl() ? `<img class="f-logo" alt="" src="${esc(appLogoUrl())}">` : icon(p.icon);
  /** L'icône de l'en-tête et l'onglet du navigateur de l'application affichée (écrits seulement s'ils changent). */
  function paintAppIcon() {
    const ico = $('fAppIco');
    if (!ico) return;
    const html = appIconHtml(APP),
      logo = APP.id === 'company' && !!appLogoUrl();
    if (ico.dataset.logo !== String(logo) || logo && ico.querySelector('img')?.getAttribute('src') !== appLogoUrl()) {
      ico.innerHTML = html;
      ico.dataset.logo = String(logo);
      ico.classList.toggle('f-has-logo', logo);
    }
    paintFavicon();
  }
  /** Les documents de l'appareil que loadDevice lit (liste fermée) : un autre document de device/ ne le relance pas. */
  const DEVICE_DOCS = new Set([KEYS, 'device/identity.json', 'device/usages.json', 'device/level.json', 'device/design.json',
    'device/live.json', 'device/layout.json'
  ]);
  async function loadDevice() {
    paintHost();
    await loadKeys();
    // le changement est jugé À L'AFFECTATION : deux lectures qui se croisent (l'écriture et son rechargement) ne le disent qu'une fois
    const next = Object.freeze({
        ...((await own.get('device/identity.json')) || {})
      }),
      changed = JSON.stringify(next) !== JSON.stringify(identity);
    identity = next;
    window.FrameFirstStart.mirror(identity); // la marque « configuré » lue par la racine du site (lib/first_start.js)
    paintWho();
    // seulement quand l'identité a CHANGÉ (le terrain habituel, le trigramme) : un bloc qui en dessine une partie se redessine
    if (identityLoaded && changed) window.dispatchEvent(new CustomEvent('frame-identity'));
    usages = (await own.get('device/usages.json')) || {};
    // niveau choisi sur l'appareil (pour Pilote), jamais sous le plancher de l'application (Maintenance : Complet)
    deviceLevel = await window.FrameFirstStart.level(own, levelFrom); // neuf : Découverte, déjà passé : son niveau (lib/first_start.js)
    level = Math.max(deviceLevel, APP.level || 1);
    // un appareil neuf voit le tutoriel une fois (la décision est celle de first_start.js, déjà prise ci-dessus)
    window.FrameFirstStart.settle(own).then(s => s.fresh && APP.welcome !== false && startTutorial());
    applyDesign(await own.get('device/design.json'));
    liveGps = (await own.get('device/live.json'))?.gps === true;
    liveTrail = trailFrom(await own.get(TRAIL_DOC));
    trailWatch ||= own.watch(TRAIL_DOC, async () => {
      liveTrail = trailFrom(await own.get(TRAIL_DOC));
    });
    liveWatch(), window.FrameAtcWatch?.start(window.SogFrame); // le veilleur des contrôleurs en ligne (atc_watch.js, SOG-0381)
    layout = (await own.get('device/layout.json'))?.panes || {};
    renderMenu();
    configured = await chooseTransport();
    FD.configure({
      identity: {
        trigram: identity.trigram || ''
      },
      transport: configured,
      references: configured.kind === 'local' ? referenceSource() : null
    });
    // SOG-0828 : le rang du lieu des données (voie, fournisseur, api, dépôt, branche ; jamais le jeton) avance quand il change
    const c = FD.github.config(),
      place = [dataAccess().via, c?.provider, c?.api, c?.repo, c?.branch].join('|');
    if (placeMark && place !== placeMark) placeRank++;
    placeMark = place;
    // le trigramme ou ce rang changés : dit aussitôt (« frame-owner »), un module qui tient un travail non écrit le retire de l'écran
    const owner = `${identity.trigram || ''}|${placeRank}`;
    if (ownerSaid && owner !== ownerSaid) window.dispatchEvent(new CustomEvent('frame-owner'));
    ownerSaid = owner;
    // l'accès aux données a changé (dépôt réglé ou coupé, lanceur trouvé) : la base publiée est relue à la prochaine question
    const key = dataAccess().key;
    if (key !== accessKey) {
      const first = accessKey === undefined || accessKey === null || accessKey === '';
      accessKey = key;
      aerodb?.refresh();
      // dépôt, fournisseur ou jeton changés en cours de page : passage tout de suite, sans attendre l'intervalle ni un rechargement (la première lecture au démarrage a déjà le sien)
      if (!first && navigator.onLine !== false) FD.sync({
        reason: 'config'
      }).catch(() => {});
    }
    await seen();
    adoptAnon();
  }
  // ---------------------------------------------------------------- sans trigramme (frame/SPEC.md § 3.5)
  // les modules écrivent alors sous pilot/ANON/, que la couche garde sur l'appareil ; la pastille « Trigramme ? » invite à le poser (plus de notification : 21 déc. 2026, l'ergonome, le
  // tutoriel de premier démarrage le demande) ; dès qu'il l'est, ces documents passent sous pilot/<TRI>/
  const anonData = FD.adapter({
    id: 'frame-identity',
    reads: ['pilot/'],
    writes: [{
      prefix: 'pilot/',
      merge: 'record'
    }]
  });
  // Le trigramme n'est demandé que lorsqu'il SERT (15 déc. 2026, l'ergonome) : un dépôt distant réglé, des écritures qui attendent, ou un document rangé sous pilot/ANON/ ; sinon « non réglé » n'est qu'une ligne d'état calme (ni pastille, ni note, ni point). anon : des documents attendent sous pilot/ANON/.
  let anon = false;
  const trigramServes = () => !!FD.github.config?.() || anon || ((lastStatus?.pending || 0) > 0 && !lastStatus.noRepo);
  const seen = () => FD.cached('pilot/ANON/').then(l => l.length > 0 !== anon && (anon = !anon, paintWho()), () => 0);
  anonData.watch('pilot/ANON/', seen);
  /** Pastille « Trigramme ? » tant que l'identité n'en a pas ET que le trigramme sert : un état à dire, qui ne se cache à aucun niveau. Elle mène, comme la ligne « Trigramme non réglé »
   *  du bloc d'état, à la carte Identité, et dit la même phrase (celle de la ligne d'état fait foi). */
  function paintWho() {
    const b = $('fWho'),
      show = !identity.trigram && trigramServes();
    identityLoaded = true;
    paintStatus(); // le trigramme absent : une ligne du bloc d'état, orange seulement s'il sert (la pastille du ⚙ aussi)
    if (!b) return;
    if (b.hidden === show) b.hidden = !show;
    if (!show) return;
    const html = `${Icons?.svg('alert') || ''}<span>${esc(t(T.who))}</span>`,
      title = t(T.info.who);
    if (b.innerHTML !== html) b.innerHTML = html;
    if (b.title !== title) b.title = title;
  }
  let adopting = null;
  /** Documents de pilot/ANON/ (gardés sur l'appareil, ou venus d'un data/ d'avant la règle) repris sous pilot/<TRI>/
   *  quand le trigramme est posé : un document absent sous le trigramme y est copié ; présent des deux côtés, le plus
   *  récent (updated_at) l'emporte et l'autre est gardé dans les conflits ; puis le document de pilot/ANON/ est retiré. */
  function adoptAnon() {
    const tri = identity.trigram;
    if (!tri || tri === 'ANON' || adopting) return adopting;
    adopting = (async () => {
      const P = 'pilot/ANON/',
        paths = new Set([...((await anonData.list(P).catch(() => null)) || []), ...(await FD.cached(P).catch(() => [])).map(d => d
          .path)]);
      let n = 0;
      for (const p of paths) {
        const v = await anonData.get(p).catch(() => null);
        if (v != null) {
          const to = `pilot/${tri}/${p.slice(P.length)}`,
            cur = await anonData.get(to).catch(() => null),
            newer = FD.isNewer(v, cur), // par l'instant, la règle de la couche de données (jamais comme du texte)
            same = cur != null && JSON.stringify(v) === JSON.stringify(cur);
          if (!same && (cur == null || newer)) await anonData.put(to, v);
          if (cur != null && !same) await FD.noteConflict({
            path: to,
            kept: newer ? v : cur,
            lost: newer ? cur : v,
            side: 'anon'
          });
          n++;
        }
        await anonData.remove(p);
      }
      if (n) notify(t(T.anonAdopted, {
        n,
        tri
      }), 'ok');
    })().catch(e => console.warn('anon', e)).finally(() => adopting = null);
    return adopting;
  }
  // ---------------------------------------------------------------- design (frame/design/SPEC.md § 4)
  // jeux de jetons (frame/design/tokens.css) ; choix de l'appareil dans device/design.json (carte Design des réglages), copié dans localStorage pour que la ligne de
  // démarrage de frame/index.html pose les attributs avant le premier affichage
  const DESIGNS = [{
      id: 'standard',
      label: ['Standard', 'Standard', 'Standard', 'Estándar'],
      textured: false
    }, {
      id: 'cabinet',
      label: ['Cabinet', 'Cabinet', 'Kabinett', 'Gabinete'],
      textured: true
    }, {
      id: 'field',
      label: ['Durci', 'Rugged', 'Robust', 'Robusto'],
      textured: true
    }, {
      // maquette à trancher (frame/design/SPEC.md § 3) : aplats, angles droits, une couleur repère par module
      id: 'metro',
      label: ['Metro', 'Metro', 'Metro', 'Metro'],
      textured: false
    }, {
      // maquette à trancher : style typographique international (grille, filets, rouge signal, angles nuls)
      id: 'swiss',
      label: ['Swiss', 'Swiss', 'Swiss', 'Swiss'],
      textured: false
    }, {
      // maquette à trancher : façon Réglages d'iOS (fond gris, cartes blanches groupées, bleu système)
      id: 'cupertino',
      label: ['Cupertino', 'Cupertino', 'Cupertino', 'Cupertino'],
      textured: false
    }, {
      // maquette à trancher : Material Design 3 (surfaces tonales, deux niveaux d'élévation, boutons en pastille, tiroir et rail)
      id: 'material',
      label: ['Material', 'Material', 'Material', 'Material'],
      textured: false
    }, {
      // ordinateur seulement (desktop : html.f-desk) : métal brossé, verre, boutons gel (frame/design/aqua.css) ; ailleurs, le choix reste mémorisé et le cadre pose standard
      id: 'aqua',
      label: ['Aqua', 'Aqua', 'Aqua', 'Aqua'],
      textured: true,
      desktop: true
    }],
    TONES = ['auto', 'day', 'night'],
    DESIGN_MIRROR = 'sogFrame:design';
  let design = {
    design: 'standard',
    tone: 'auto'
  };
  /** Choix valide : design connu (standard sinon), ton auto / day / night (auto sinon), densité compact (SOG-0924 ; « comfort », le défaut, n'est pas écrite : le document
   *  d'avant reste le même). */
  const designFrom = v => ({
    design: DESIGNS.some(d => d.id === v?.design) ? v.design : 'standard',
    tone: TONES.includes(v?.tone) ? v.tone : 'auto',
    ...(v?.density === 'compact' ? {
      density: 'compact'
    } : {})
  });
  /** Design réellement posé : celui du choix, sauf un design d'ordinateur (desktop) hors html.f-desk → standard. */
  const appliedDesign = () => DESIGNS.find(d => d.id === design.design)?.desktop && !document.documentElement.classList.contains(
    'f-desk') ? 'standard' : design.design;
  /** Pose design et ton sur <html> (seulement s'ils changent), garde le miroir et la couleur de la barre du système. */
  function applyDesign(v) {
    design = designFrom(v);
    const h = document.documentElement,
      shown = appliedDesign();
    if (h.dataset.design !== shown) h.dataset.design = shown;
    if (design.tone === 'auto') {
      if (h.hasAttribute('data-tone')) h.removeAttribute('data-tone');
    } else if (h.dataset.tone !== design.tone) h.dataset.tone = design.tone;
    if (design.density) {
      if (h.dataset.density !== design.density) h.dataset.density = design.density;
    } else if (h.hasAttribute('data-density')) h.removeAttribute('data-density');
    try {
      const text = JSON.stringify(design);
      if (localStorage.getItem(DESIGN_MIRROR) !== text) localStorage.setItem(DESIGN_MIRROR, text);
    } catch {
      /* stockage indisponible : la page démarre sur le design standard puis applique celui-ci */
    }
    paintBar();
    paintFavicon();
  }
  /** Enregistre le choix (device/design.json, appliqué aussitôt) : les Réglages et la carte d'accueil de l'aide. */
  async function saveDesign(v) {
    const d = designFrom(v);
    await own.put('device/design.json', {
      ...d,
      updated_at: new Date().toISOString()
    });
    applyDesign(d);
  }
  // l'appareil devient ou cesse d'être un ordinateur (fenêtre, pointeur) : le design posé suit (Aqua ↔ standard)
  window.addEventListener('frame-desk', () => applyDesign(design));
  /** Couleur de la barre du système : celle de l'en-tête, qui suit le design, le ton et (metro) le module affiché. */
  function paintBar() {
    const meta = document.querySelector('meta[name="theme-color"]'),
      head = document.querySelector('.f-head'),
      bar = head ? getComputedStyle(head).backgroundColor : '';
    if (meta && bar && meta.content !== bar) meta.content = bar;
  }
  // icône de l'onglet du navigateur d'une application qui la veut à sa teinte (tintIcon) : l'avion de la suite
  // (assets/favicon-flight.svg) dont le tracé prend la couleur calculée du jeton (lue sur l'icône de l'en-tête, qui la porte) ;
  // le fichier est lu une fois ; hors ligne sans lui, l'icône du fichier reste
  let faviconText = null;
  async function paintFavicon() {
    const ico = $('fAppIco'),
      link = document.querySelector('link[rel="icon"]');
    if (!ico || !link) return;
    // Compagnie avec son logo : le logo lui-même
    if (APP.id === 'company' && appLogoUrl()) {
      if (link.getAttribute('href') !== appLogoUrl()) link.setAttribute('href', appLogoUrl());
      return;
    }
    if (!APP.tintIcon) return;
    try {
      faviconText ??= await fetch(new URL('assets/favicon-flight.svg', ROOT)).then(r => r.ok ? r.text() : Promise.reject(r.status));
    } catch {
      faviconText = null;
      return;
    }
    // le logo arrivé pendant la lecture du fichier : il garde l'onglet (l'avion teinté ne repasse jamais par-dessus)
    if (APP.id === 'company' && appLogoUrl()) return void(link.getAttribute('href') !== appLogoUrl() && link.setAttribute('href',
      appLogoUrl()));
    // la teinte de l'application, résolue en couleur (pas celle que le design donne à l'icône de l'en-tête)
    const probe = ico.appendChild(document.createElement('i'));
    probe.style.color = 'var(--f-app-tint)';
    const tint = getComputedStyle(probe).color || getComputedStyle(ico).color;
    probe.remove();
    const svg = faviconText.replace(/(<path\b[^>]*\bfill=")[^"]*"/, `$1${tint}"`),
      href = `data:image/svg+xml,${encodeURIComponent(svg)}`;
    if (link.getAttribute('href') !== href) link.setAttribute('href', href);
  }
  /** Module (ou écran du cadre) affiché : son id sur <html> (data-landmark), d'où le design metro tire la couleur repère
   *  (--sog-module, frame/design/tokens.css) de l'en-tête ; les écrans du cadre ont celle des réglages. Posé seulement
   *  s'il change ; le volet, le module et le menu portent la leur (data-landmark posé à leur création). */
  function paintModule(id) {
    const h = document.documentElement,
      m = SCREENS.includes(id) ? 'settings' : id || '';
    if (m && h.dataset.landmark !== m) h.dataset.landmark = m;
    paintName(id);
    paintBar();
  }
  // titre du module dans l'en-tête du téléphone (V3_SPECIFICATION § 7.1, règle 16) : un module qui n'est pas une vue fixe y met son titre (meta.title, quatre langues) à
  // la place du nom de l'application, et sa page perd sa grande ligne de titre (<html class="f-titled">, frame.css : le h1 reste pour les lecteurs d'écran) ; un module
  // fixe, un écran du cadre et tout écran large gardent le nom de l'application.
  const moduleTitle = {}, // meta.title de chaque module (rangée de quatre textes), relevé avec le niveau et au montage
    phoneQ = matchMedia('(max-width: 760px)');
  let nameFor = ''; // écran ou module dont l'en-tête porte le nom
  /** Nom de l'en-tête pour l'écran ou le module id ('' : aucun) ; écrit seulement s'il change. */
  function paintName(id = nameFor) {
    nameFor = id;
    const row = id && !SCREENS.includes(id) && moduleFixed[id] !== true ? moduleTitle[id] : null,
      on = !!row && phoneQ.matches,
      txt = t(on ? row : APP.name),
      h = document.documentElement;
    if ($('fName').textContent !== txt) $('fName').textContent = txt;
    if (h.classList.contains('f-titled') !== on) {
      h.classList.toggle('f-titled', on);
      // ctx.titled du module change : il dessine sa grande ligne de titre pour les lecteurs d'écran seulement (f-sr), ou en clair
      window.dispatchEvent(new CustomEvent('frame-titled', {
        detail: {
          module: id || '',
          titled: on
        }
      }));
    }
  }
  phoneQ.addEventListener('change', () => paintName());
  // filet : un navigateur qui n'émettrait pas « change » sur la requête quand la fenêtre change de taille ou tourne ; paintName n'écrit et n'émet « frame-titled » que si la valeur change
  addEventListener('resize', () => paintName(), {
    passive: true
  });
  addEventListener('orientationchange', () => paintName());
  /** Vue fixe (meta.fixed d'un module) : <html class="f-fixed"> donne à la vue toute la hauteur entre l'en-tête et la barre du
   *  bas (ou le bas de la fenêtre), sans défilement de la page (frame.css) ; jamais sous un écran du cadre ouvert par-dessus
   *  (il défile comme une page). id : le module affiché ('' : aucun). Écrit seulement si cela change. */
  function paintFixed(id) {
    document.documentElement.classList.toggle('f-fixed', !!id && !over && moduleFixed[id] === true);
    applyFull();
  }
  // ---------------------------------------------------------------- plein écran d'un module fixe
  // <html class="f-full"> (avec f-fixed) cache l'en-tête et, sur téléphone, la barre du bas (en paysage : le rail) ; sur un écran, l'en-tête et la colonne des verbes
  // (frame.css). Demandé par le bouton que le cadre ajoute à la colonne de droite de la couche de superposition (il montre « réduire » une fois en plein écran : pas de
  // puce de sortie) ou par Échap ; gardé tant que la page vit (même sous un écran du cadre ouvert par-dessus, où il est sans effet), remis à zéro au changement de
  // module. Pas l'API plein écran du navigateur (absente de Safari sur iPhone) : la page prend toute la fenêtre.
  let full = false;
  const overlays = new Set(); // couches de superposition montées (module principal, volet)
  /** Pose ou retire f-full selon la demande et la vue fixe affichée ; à chaque changement, les modules sont prévenus
   *  (événement « frame-fullscreen », puis « resize » sur window : la carte se redimensionne). */
  function applyFull() {
    const h = document.documentElement,
      on = full && h.classList.contains('f-fixed');
    if (h.classList.contains('f-full') !== on) {
      h.classList.toggle('f-full', on);
      closeTabPop();
      window.dispatchEvent(new CustomEvent('frame-fullscreen', {
        detail: {
          on
        }
      }));
      requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
    }
    for (const o of overlays) o.paintFull(on);
  }
  const setFull = on => {
    full = !!on;
    applyFull();
  };
  // ---------------------------------------------------------------- couche de superposition des modules fixes (INTEGRATION § 9.3)
  /** Couche d'un module fixe : .f-overlay, frère de sa racine dans la vue, posée en pixels sur sa zone de carte (l'enfant de la
   *  racine qui prend la place : flex-grow > 0, sinon le premier visible ; over(el) pour dire laquelle). Deux colonnes, gauche
   *  et droite ; le bouton plein écran est la dernière case de la droite (withFull : pas dans un volet). Les colonnes restent
   *  dans la carte : jamais sur la feuille. Observateurs : taille (la carte change quand la feuille bouge) et enfants de la
   *  racine (la carte est ajoutée après le montage) ; la géométrie n'est écrite que si elle change. Retourne { api (ctx.overlay), host, paintFull, dispose }. */
  function makeOverlay(root, withFull) {
    const host = root.parentElement,
      box = document.createElement('div');
    box.className = 'f-overlay';
    box.hidden = true;
    box.innerHTML = '<div class="f-ov-col f-ov-left"></div><div class="f-ov-col f-ov-right"></div>';
    const [left, right] = box.children;
    let explicit = null,
      watched = null,
      dirty = true, // la zone couverte est à rechercher (enfants de la racine changés, over(), refresh())
      geom = '',
      raf = 0;
    const button = ({
      icon: name,
      label = '',
      onClick,
      pressed,
      side = 'right'
    } = {}) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'f-ov-btn';
      b.innerHTML = icon(name);
      b.title = label;
      b.setAttribute('aria-label', label);
      if (pressed !== undefined) b.setAttribute('aria-pressed', String(!!pressed));
      if (onClick) b.addEventListener('click', onClick);
      // le bouton plein écran reste le dernier de la colonne de droite, dans l'ordre du clavier comme à l'écran
      if (side !== 'left' && fbtn) right.insertBefore(b, fbtn);
      else(side === 'left' ? left : right).append(b);
      return b;
    };
    let fbtn = null;
    let fullShown = null;
    if (withFull) {
      fbtn = button({
        icon: 'maximize',
        label: t(T.full.enter),
        onClick: () => setFull(!full),
        pressed: false
      });
      fbtn.classList.add('f-ov-full');
    }
    /** Zone couverte : celle que dit le module, sinon l'enfant de la racine qui grandit (la carte), sinon le premier visible. */
    const targetOf = () => {
      if (explicit?.isConnected) return explicit;
      const kids = [...root.children].filter(c => c.offsetHeight >= 40 && getComputedStyle(c).position !== 'absolute');
      return kids.find(c => getComputedStyle(c).flexGrow > 0) || kids[0] || null;
    };
    const place = () => {
      raf = 0;
      if (!box.isConnected) return;
      const tg = !dirty && watched?.isConnected && watched.offsetHeight >= 40 ? watched : targetOf();
      dirty = false;
      if (tg !== watched) {
        if (watched) ro.unobserve(watched);
        watched = tg;
        if (tg) ro.observe(tg);
      }
      if (box.hidden !== !tg) box.hidden = !tg;
      if (!tg) return;
      const h = host.getBoundingClientRect(),
        r = tg.getBoundingClientRect(),
        g = [r.top - h.top - host.clientTop, r.left - h.left - host.clientLeft, r.width, r.height].map(v => Math.round(v * 10) / 10)
        .join(' ');
      if (g === geom) return;
      geom = g;
      const [top, lft, w, ht] = g.split(' ');
      box.style.cssText = `top:${top}px;left:${lft}px;width:${w}px;height:${ht}px`;
    };
    const later = () => raf ||= requestAnimationFrame(place);
    const ro = new ResizeObserver(later),
      mo = new MutationObserver(() => {
        dirty = true;
        later();
      });
    ro.observe(root);
    mo.observe(root, {
      childList: true
    });
    host.append(box);
    later();
    const o = {
      host,
      root, // SOG-0874 : la racine du module : la couche d'une page gardée reste avec elle (dropOverlays(host, spare))
      /** Bouton plein écran : icône, nom et état d'après le plein écran en cours (écrit seulement si cela change). */
      paintFull(on) {
        if (!fbtn || fullShown === on) return;
        fullShown = on;
        fbtn.innerHTML = icon(on ? 'minimize' : 'maximize');
        const label = t(on ? T.full.exit : T.full.enter);
        fbtn.title = label;
        fbtn.setAttribute('aria-label', label);
        fbtn.setAttribute('aria-pressed', String(on));
      },
      dispose() {
        ro.disconnect();
        mo.disconnect();
        if (raf) cancelAnimationFrame(raf);
        box.remove();
        overlays.delete(o);
      },
      /** Ce que le module reçoit (ctx.overlay). */
      api: Object.freeze({
        left,
        right,
        button,
        over: el => {
          explicit = el || null;
          dirty = true;
          later();
        },
        refresh: () => {
          dirty = true;
          later();
        },
        get full() {
          return document.documentElement.classList.contains('f-full');
        }
      })
    };
    overlays.add(o);
    o.paintFull(document.documentElement.classList.contains('f-full'));
    return o;
  }
  /** Retire les couches de superposition posées dans host (tout si host est omis) : démontage d'un module ou du volet. */
  function dropOverlays(host, spare = null) {
    for (const o of [...overlays])
      if ((!host || o.host === host || host.contains(o.host)) && !(spare && o.root === spare)) o.dispose();
  }
  // ---------------------------------------------------------------- état de l'appli : bloc de tête des Réglages, pastille du ⚙
  // (V3_SPECIFICATION.md § 7.1 règle 14, qui remplace le bouton « i » et son pop-up de la règle 3). iVAC : une pastille quand quelque chose s'applique, une ligne par
  // chose, un chevron quand elle mène quelque part. Rien d'autre que : vol en cours (› Carte), CR à écrire (enregistrement de cache publié par flightlog), état des
  // données (dernière synchronisation, écritures en attente, conflits, échange utilisé), trigramme absent, base aéronautique, lanceur, hors ligne, position réelle
  // (téléphone). Les lignes sont le bloc « État » qui ouvre l'écran des Réglages (statusBlock / bindStatus, remis à frame/settings par son contexte) ; la pastille est
  // sur le ⚙ de l'en-tête : verte pour une nouvelle (vol démarré, CR à écrire), orange pour une chose qui demande de l'attention (la ligne des données et « hors ligne »
  // sont un état, pas une nouvelle).
  const PENDING_REPORTS = 'cache/flightlog/pending.json',
    HANDOFF = 'pilot/handoff.json';
  // lecture du cache de flightlog (jamais synchronisé) et passage à report (pilot/handoff.json, même politique « cache »
  // que l'écriture de flightlog) ; le cadre n'écrit rien d'autre
  // ---------------------------------------------------------------- couche météo (ctx.weather, INTEGRATION § 14)
  // une seule réserve et un seul décompte des appels à Open-Meteo pour tous les modules (frame/lib/weather_store.js) :
  // cache/weather/, politique cache (jamais synchronisée, hors des sauvegardes) ; le store est chargé à la première lecture
  const WEATHER_LEDGER = 'cache/weather/ledger.json';
  const weatherData = FD.adapter({
    id: 'frame-weather',
    writes: [{
      prefix: 'cache/weather/',
      policy: 'cache'
    }]
  });
  let weatherP = null,
    weatherSpent = []; // décompte : [[instant ms, poids]] (24 h glissantes), relu quand il change
  const weatherStore = () => weatherP ||= import(new URL('frame/lib/weather_store.js?v=0', ROOT).href).then(m => m.weatherStore({
    data: weatherData,
    net,
    root: ROOT
  }), e => {
    weatherP = null;
    throw e;
  });
  const weatherCall = name => (...a) => weatherStore().then(w => w[name](...a));
  /** ctx.weather : vents et températures en altitude d'une route (aloft), grille de prévisions (grid), METAR et TAF,
   *  SIGMET (sigmet), synoptique monde publié (world), modèle d'un lieu, appels du jour ; tout est asynchrone (INTEGRATION § 14). */
  const weather = Object.freeze({
    aloft: weatherCall('aloft'),
    grid: weatherCall('grid'),
    cost: weatherCall('cost'),
    metar: weatherCall('metar'),
    taf: weatherCall('taf'),
    sigmet: weatherCall('sigmet'),
    world: weatherCall('world'),
    run: weatherCall('run'),
    spentToday: weatherCall('spentToday'),
    ...Object.fromEntries(['share', 'shareOf', 'resumeAt'].map(n => [n, weatherCall(
      n)])), // la part du quota de 24 h, celle d'un poids, l'heure où une demande peut repartir
    modelFor: weatherCall('modelFor')
  });
  /** La part du quota de 24 h (ligne « Météo » du bloc d'état), au moment du dessin : les 24 h glissantes que la limite teste, lues par la fonction de weather_store.js (la même qu'Atmosphère) ; null tant que
   *  le décompte est vide ou le module pas lu. */
  let weatherMod = null;
  const weatherShare = () => weatherMod?.dayShare(weatherSpent.reduce((s, [t, w]) => s + (Date.now() - t < 864e5 ? w : 0), 0));
  async function readWeather() {
    const e = (await infoData.get(WEATHER_LEDGER).catch(() => null))?.entries,
      v = Array.isArray(e) ? e.filter(x => Array.isArray(x) && Number.isFinite(x[0]) && Number.isFinite(x[1])) : [];
    if (JSON.stringify(v) === JSON.stringify(weatherSpent)) return;
    weatherSpent = v;
    if (v.length) weatherMod ||= await import(new URL('frame/lib/weather_store.js?v=0', ROOT).href).catch(() => null);
    paintStatus();
  }

  const infoData = FD.adapter({
    id: 'frame-info',
    reads: [{
      prefix: 'cache/', // status.json de chaque module (INTEGRATION § 10) ; pending.json de flightlog (schéma 2, en attendant)
      policy: 'cache'
    }],
    writes: [{
      prefix: HANDOFF,
      policy: 'cache'
    }]
  });
  let lastFlight = null, // vol courant (liveCheck)
    lastStatus = null, // état de la synchronisation (paintSync)
    pendingReports = [], // CR à écrire, d'après cache/flightlog/pending.json
    unsentRow = null, // SOG-0717 : ligne « n signalements non envoyés » (ctx.unsentRow)
    jobsRow = null; // SOG-0916 : ligne « Travaux du lanceur » (ctx.jobsRow, la carte des Réglages)
  const statusViews = new Set(); // blocs d'état affichés (éléments) : redessinés quand l'état change, oubliés une fois retirés
  // lignes d'état publiées par les modules eux-mêmes (cache/<module>/status.json, INTEGRATION § 10.1) : texte prêt dans les quatre langues, adresse, passage éventuel à
  // un autre module ; le cadre les vérifie et les affiche, sans connaître le format d'un module. Un module qui publie son status.json remplace ce que le cadre déduisait
  // de son ancien enregistrement (cache/flightlog/pending.json, schéma 2 : dette, retirée quand flightlog publie le sien)
  let moduleLines = [],
    statusFiles = new Set(); // modules qui publient un status.json
  /** Ligne d'état publiée par le module from, vérifiée : texte (rangée de 1 à 4 textes), adresse d'un module ou d'un écran du
   *  cadre, passage optionnel à un module (handoff.to) ; null si elle ne suit pas le contrat. */
  function statusLineOf(from, l) {
    const text = Array.isArray(l?.text) ? l.text.filter(x => typeof x === 'string' && x).slice(0, 4) : typeof l?.text === 'string' && l
      .text ? [l
        .text
      ] : [];
    if (!text.length) return null;
    const target = typeof l.go === 'string' && /^#[\w-]+(\?[\w=&%.+-]*)?$/.test(l.go) ? l.go.slice(1).split('?')[0] : '',
      go = target && (isModule(target) || SCREENS.includes(target)) ? l.go : '',
      handoff = l.handoff && typeof l.handoff === 'object' && !Array.isArray(l.handoff) && isModule(l.handoff.to) ? l.handoff : null;
    return {
      from,
      text,
      go,
      handoff,
      news: l.news === true,
      attn: l.attn === true,
      flight: l.flight === true // SOG-0617 : une ligne du vol (« Mission X en cours ») se range juste après « Vol en cours › Carte »
    };
  }
  /** Lignes d'état de tous les modules (50 au plus), lues seulement sur l'appareil (jamais de réseau) ; redessinées si elles
   *  changent. */
  async function readModuleLines() {
    const have = new Set((await infoData.cached('cache/').catch(() => [])).map(d => d.path)),
      out = [],
      files = new Set();
    for (const m of APP.modules) {
      const path = `cache/${m.id}/status.json`;
      if (!have.has(path)) continue;
      files.add(m.id);
      const rec = await infoData.get(path).catch(() => null);
      for (const l of Array.isArray(rec?.lines) ? rec.lines : []) {
        const line = out.length < 50 && statusLineOf(m.id, l);
        if (line) out.push(line);
      }
    }
    statusFiles = files;
    if (JSON.stringify(out) !== JSON.stringify(moduleLines)) {
      moduleLines = out;
      paintStatus();
    }
  }
  /** CR à écrire : les vols de l'enregistrement de flightlog, ceux qui ont une date, un départ et une arrivée (50 au plus). */
  async function readPending() {
    let rec = null;
    try {
      // sans réseau ni lecture à vide : seulement si le fichier est sur l'appareil
      if ((await infoData.cached('cache/flightlog/')).some(d => d.path === PENDING_REPORTS)) rec = await infoData.get(PENDING_REPORTS);
    } catch {
      /* enregistrement illisible : aucune ligne */
    }
    const list = [];
    for (const f of Array.isArray(rec?.flights) ? rec.flights : []) {
      const date = str(f?.date),
        dep = str(f?.dep).toUpperCase().slice(0, 8),
        arr = str(f?.arr).toUpperCase().slice(0, 8);
      if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || !dep || !arr) continue;
      list.push({
        date,
        dep,
        arr,
        // schéma 2 : handoff { family, values } (ce que flightlog remettrait à report) ; absent (schéma 1) : null
        handoff: f.handoff?.values && typeof f.handoff.values === 'object' && !Array.isArray(f.handoff.values) ? {
          family: str(f.handoff.family),
          values: f.handoff.values
        } : null
      });
      if (list.length >= 50) break;
    }
    if (JSON.stringify(list) !== JSON.stringify(pendingReports)) {
      pendingReports = list;
      paintStatus();
    }
  }
  /** Date « 2026-10-23 » dans l'écriture de la langue (fr 23/10/2026). */
  const infoDate = d => (tz('fmtDateZ', `${d}T00:00:00Z`) || d).split(' ')[0];
  /** Texte de la ligne des données : dernière synchronisation et écritures en attente, ou ce qui l'empêche. */
  function dataLine(s) {
    if (s.conflicts) return t(T.info.conflicts, {
      n: s.conflicts
    });
    // le nombre de secondes est un ÉLÉMENT À PART dans le bloc d'état (le marqueur , posé par statusRows) : son compte à rebours écrit son texte en place, il ne redessine pas le bloc (SOG-0359)
    if (s.rateLimit) return t(T.sync.limited, {
      who: s.rateLimit.who,
      n: ''
    });
    if (s.syncing) return t(T.info.syncing);
    if (s.transport === 'local' || s.transport === 'none' || s.noRepo) return t(T.info.localOnly);
    if (s.lastError && s.online && s.lastError !== 'offline') return t(T.info.error, {
      e: ` — ${errText(s.lastError)}`
    });
    return `${s.lastSync ? t(T.info.synced, { d: ago(s.lastSync) }) : t(T.info.never)} · ${s.pending ? t(T.info.pending, { n: s.pending }) : t(T.info.noPending)}`;
  }

  /** Lignes du bloc d'état : { k, text, sub, go (adresse, 'report:<i>', 'card:<carte des Réglages>', 'live'), news (compte pour
   *  la pastille verte), attn (demande de l'attention : pastille orange du ⚙ sur un téléphone) }. Le trigramme absent,
   *  l'erreur, les conflits, les écritures en attente et le hors ligne y sont des lignes : le bouton de synchronisation et la
   *  pastille du trigramme ne sont plus dans l'en-tête du téléphone. */
  function statusItems() {
    // l'ordre (décision de l'ergonome, SOG-0607) : « Travail non gardé » d'abord, puis le jeton, puis le reste dans l'ordre d'avant
    const items = [...unsavedItems(), ...tokenItems()],
      maps = APP.modules.find(m => m.id === 'maps');
    // une nouvelle version prête, tant qu'elle n'est pas prise : la retrouver à tout moment (pastille du ⚙)
    if (update.ready) items.push({
      k: 'update',
      text: t(U.line),
      news: true,
      go: 'update'
    });
    if (lastFlight?.started && maps) items.push({
      k: 'flight',
      text: t(T.info.flight, {
        m: t(maps.label)
      }),
      // follow=1 : la Carte enclenche le suivi une seule fois, dès que la position est connue (SOG-0207, « Suivre »)
      go: '#maps?follow=1',
      news: true,
      // usage « à plusieurs » : la position part au dépôt du groupe, la trace reste sur l'appareil ; le pilote le lit ici
      ...(usages.users ? {
        sub: t(T.info.trailShared)
      } : {})
    });
    // les lignes `flight: true` d'abord (juste après « Vol en cours › Carte »), les autres ensuite, chacune gardant son rang d'origine pour son `go`
    [true, false].forEach(fl => moduleLines.forEach((l, i) => l.flight === fl && items.push({
      k: `line-${l.from}`,
      text: t(l.text),
      go: `line:${i}`,
      news: l.news,
      attn: l.attn
    })));
    // ancien enregistrement de flightlog (schéma 2), tant qu'il ne publie pas son status.json
    if (!statusFiles.has('flightlog')) pendingReports.forEach((f, i) => items.push({
      k: 'report',
      text: t(T.info.report, {
        date: infoDate(f.date),
        dep: f.dep,
        arr: f.arr
      }),
      go: `report:${i}`,
      news: true
    }));
    if (identityLoaded && !identity.trigram) items.push({
      k: 'who',
      text: t(T.info.who),
      sub: t(T.info.whoSub),
      go: 'card:identity',
      attn: trigramServes() // calme tant que le trigramme ne sert pas
    });
    items.push(...[unsentRow, JP()?.row(esc) || jobsRow].filter(Boolean));
    // fin de cycle AIRAC de ce qui est publié (base, proc/)
    items.push(...FrameCycle.items(publication, t, T.info, FrameCycle.airacName, infoDate, cycleGo()));
    // la base aéronautique : « en cours de chargement » et « non publiée » ; « accès non réglé » n'est PAS une ligne de ce bloc (15 déc. 2026, l'ergonome : absent n'est pas échoué) : un appareil jamais réglé ne
    // demande rien, et l'écran qui a besoin de la base (Carburant, Carte, Données) dit lui-même qu'elle manque, une fois
    if (baseState && baseState !== 'noaccess') items.push({
      k: 'base',
      text: t(T.info.base[baseState]),
      go: baseState === 'loading' ? '' : 'card:access'
    });
    const s = lastStatus;
    if (s && !quietSync(s)) items.push({
      k: 'data',
      text: dataLine(s),
      limitN: s.rateLimit ? s.rateLimit.secs : undefined,
      sub: t(T.info.transport, {
        x: t(T.info.tr[s.transport] || T.info.tr.local) + repoName(s)
      }),
      go: s.conflicts ? '#conflicts' : s.lastError === 'invalid repository address' ? 'card:access' : 'card:sync,access',
      attn: ATTENTION.has(syncState(s)[0])
    });
    // la limite dure (SOG-0360) : une ligne de plus, une piste, qui mène à la carte où l'on règle le jeton
    if (s?.rateLimit?.lasting) items.push({
      k: 'limit-hint',
      text: t(T.sync.lasting),
      go: 'card:access'
    });
    if (launcherState() === 'down') {
      if (!launcherStopped()) items.push({ // arrêt voulu dans cet onglet : la phrase de Réglages parle seule
        k: 'launcher-down',
        text: t(T.info.launcherDown),
        sub: t(T.info.launcherDownSub),
        attn: true,
        go: 'retry-launcher'
      });
    } else if (s?.transport === 'launcher') items.push({
      k: 'launcher',
      text: t(T.info.launcher, {
        h: launcherHere?.host || location.hostname,
        s: syncState(s)[1]
      }),
      go: 'card:access'
    });
    const share = weatherSpent.length && weatherShare();
    if (share) items.push({
      k: 'weather',
      text: t(share.kind === 'under' ? T.info.weatherUnder : T.info.weather, {
        p: share.pct
      }),
      sub: t(T.info.weatherSub),
      go: 'card:wx' // chaque ligne de ce bloc mène quelque part : ici, la clé météo de l'appareil (Réglages)
    });
    if (!net.online()) items.push({
      k: 'offline',
      text: t(T.info.offline),
      attn: true,
      go: 'card:sync,access' // hors ligne : la carte Synchronisation dit ce qui attend sur l'appareil
    });
    // réservée au téléphone (l'en-tête d'un écran garde sa pastille de position) : cachée au-dessus de 760 px
    if (live.active) items.push({
      k: 'live',
      text: t(T.info.position, {
        s: live.source ? LIVE_NAMES[live.source] || live.source.toUpperCase() : '—'
      }),
      sub: t(gpsWatch !== null ? T.live.gpsOff : T.live.gpsOn),
      go: 'live',
      phone: true
    });
    // une page plus ancienne que le lanceur qui la sert (copie hors ligne gardée, onglet resté ouvert) : dit franchement, avec le moyen d'en sortir ; seulement quand les deux empreintes sont connues (SOG-0168)
    if (pageOlder()) items.push({
      k: 'stale',
      text: t(T.info.stale),
      attn: true,
      go: 'reload'
    });
    // un geste pour repartir de zéro sur cet appareil (Réglages › Appareil, SOG-0324) : une ligne qui y mène, aux niveaux où la carte existe
    if (level >= 2) items.push({
      k: 'reset',
      text: t(T.info.reset),
      go: 'card:reset'
    });
    // la version de la suite, en dernier (ni nouvelle ni attention) : sans pied de page qui prend de la hauteur ; elle mène à la carte « À propos » des Réglages (dépôt, licence, feuille de route)
    if (suiteVersion) items.push({
      k: 'version',
      text: t(T.info.version, {
        v: suiteVersion.version,
        d: suiteVersion.date ? window.FrameDayText?.moment(suiteVersion, t) ?? '' : ''
      }).replace(/ · $/, ''),
      go: 'card:about'
    });
    return items;
  }
  /** La version de la suite (1er nov. 2026) : écrite une fois par le lanceur (son statut) ou par tools/build_pages.py
   *  (version.json du site sans lanceur) ; { version, date } ou null (copie servie à plat). Le bloc d'état, le diagnostic
   *  copiable et la carte « À propos » des Réglages (ctx.version) la lisent ici. */
  /** La version montrée (la MÊME règle que frame/settings/diagnostic.js, K2538) : « 6.0.0-alpha.6 », « 6.0.0-alpha.6+8e5d2fd » ou « 6.0.0-alpha.2-25-g1a2b3c4 » ou « 6.0.0-alpha.6-gabc1234 » passent telles quelles ; un SHA nu est montré court ; TOUTE autre chaîne (un `git
   *  describe` qui a pris une étiquette de sauvegarde ou une branche : « backup/v3-…-g8e5d2fd ») est réduite à son SHA court, ou à rien : jamais le nom d'une branche ni d'une étiquette interne. Posée À LA SOURCE : suiteVersion.version est déjà propre
   *  pour la ligne de l'état, la carte À propos, le diagnostic et le signalement. */
  const VERSION_OK = /^v?\d+\.\d+\.\d+(?:-[0-9A-Za-z.]+)?(?:\+[0-9a-f]{7,12})?(?:-(?:\d+-)?g[0-9a-f]{7,40})?$/;
  const versionShown = raw => {
    const s = String(raw ?? '').trim();
    return VERSION_OK.test(s) ? s : (s.match(/^([0-9a-f]{7,40})$/) || s.match(/-g([0-9a-f]{7,40})$/))?.[1].slice(0, 7) ?? '';
  };
  async function readVersion() {
    let reached =
      true; // faux quand la lecture a échoué par le RÉSEAU (hors ligne), vrai pour une réponse, même 404 (SOG-0876 : « vérification impossible hors ligne »)
    const v = launcherHere?.version || await fetch(new URL('version.json', ROOT), {
      cache: 'no-store'
    }).then(r => r.ok ? r.json() : null).catch(() => {
      reached = false;
      return null;
    });
    if (reached) upd.checkedAt = Date.now();
    const shown = versionShown(v?.version),
      next = v && shown ? {
        version: shown,
        date: /^\d{4}-\d{2}-\d{2}$/.test(v.date || '') ? v.date : '',
        ...(/^\d{2}:\d{2}$/.test(v.time || '') ? {
          time: v.time // l'heure du commit (HH:MM), absente d'un lanceur plus ancien
        } : {}),
        // l'adresse publique du dépôt du code (https), ou null : la carte « À propos » en tire le dépôt et le signalement
        web: typeof v.web === 'string' && /^https:\/\/[^\s"<>]+$/.test(v.web) ? v.web.slice(0, 200) : null
      } : null;
    if (next && !bootVersion) bootVersion = next.version + '|' + (next.date || '') + '|' + (next.time || '');
    if (!reached !== upd.offline) {
      upd.offline = !reached;
      updChanged();
    }
    if (JSON.stringify(next) === JSON.stringify(suiteVersion)) return reached;
    suiteVersion = next;
    paintStatus();
    paintSignal();
    updChanged();
    return reached;
  }
  // SOG-0876 : l'état de la version, pour la ligne « Version … » de Réglages › À propos : à jour, nouvelle version prête, vérification impossible hors ligne ; l'heure de la dernière vérification ;
  // « Vérifier maintenant » relit la version et lance la relecture du service worker. Un geste lancé ne se relance pas : `checking` l'éteint.
  const upd = {
    checking: false,
    offline: false,
    checkedAt: 0
  };
  let bootVersion = ''; // la version que CETTE page a lue en démarrant : ce que version.json dit de plus tard est « plus récent »
  const updChanged = () => window.dispatchEvent(new CustomEvent('frame-update-state'));
  /** { state: 'current' | 'ready' | 'offline', checking, at } : « ready » quand une version plus récente est prête (le service worker l'a relue, ou le lanceur sert autre chose que cette page). */
  const updateState = () => ({
    state: update.ready || pageOlder() ? 'ready' : upd.offline ? 'offline' : 'current',
    checking: upd.checking,
    at: upd.checkedAt
  });
  /** « Vérifier maintenant » : relit la version (version.json, ou le lanceur) puis demande au service worker de relire ce qui a changé ; rend l'état. */
  async function checkUpdate() {
    if (upd.checking) return updateState();
    upd.checking = true;
    updChanged();
    try {
      if (launcherHere) {
        const found = await detectLauncher().catch(() => null);
        if (found) launcherHere = found;
      }
      await readVersion();
      const next = suiteVersion ? suiteVersion.version + '|' + (suiteVersion.date || '') + '|' + (suiteVersion.time || '') : '',
        newer = !!(bootVersion && next && next !== bootVersion),
        ctl = navigator.serviceWorker?.controller;
      if (ctl && !upd.offline) {
        const ch = new MessageChannel(),
          done = new Promise(r => ch.port1.onmessage = e => r(e.data));
        ctl.postMessage({
          type: 'check',
          force: newer
        }, [ch.port2]);
        const r = await Promise.race([done, new Promise(r => setTimeout(() => r(null), 30e3))]);
        if (r?.ready && !update.ready) {
          update.ready = true;
          paintStatus();
          sayUpdate(true);
        }
        if (r && r.ok === false) upd.offline = true;
      }
    } catch (e) {
      console.warn('check update', e);
    }
    upd.checking = false;
    updChanged();
    return updateState();
  }

  const statusRows = items => items.map(it => {
    if (it.html) return `<li data-k="${esc(it.k)}" class="f-jobsblock">${it.html}</li>`;
    const inner = `<i class="f-status-dot"${it.news || it.attn ? '' : ' hidden'}${it.attn && !it.news ? ' data-attn' : ''}${it.attn && !it.news && it.level ? ` data-level="${esc(it.level)}"` : ''}></i><span class="f-status-txt"><span>${esc(it.text).replace('', `<span data-limit-n>${it.limitN ?? ''}</span>`)}</span>${it.sub ? `<small>${esc(it.sub)}</small>` : ''}</span>${it.go ? icon('chevron-right') : ''}`;
    return `<li data-k="${esc(it.k)}"${it.phone ? ' data-phone' : ''}${it.attn && it.short ? ` data-short="${esc(it.short)}"` : ''}>${it.go ? `<button type="button" class="f-status-row" data-go="${esc(it.go)}">${inner}</button>` : `<div class="f-status-row">${inner}</div>`}</li>`;
  }).join('');
  /** Signature courte d'un texte : un bloc d'état n'est réécrit que si elle change. */
  const sig = s => {
    let h = 5381;
    for (let i = 0; i < s.length; i++) h = (h * 33 ^ s.charCodeAt(i)) >>> 0;
    return String(h);
  };
  /** Contenu du bloc d'état : titre et lignes. */
  const statusBody = items => `<h2>${esc(t(T.info.title))}</h2><ul class="f-status-list">${statusRows(items)}</ul>`;
  /** La signature d'un bloc d'état SANS le compte à rebours de la limite (le nombre est écrit en place) : le bloc n'est réécrit que si sa NATURE change (SOG-0359). */
  const bodySig = body => sig(body.replace(/(<span data-limit-n>)[^<]*/g, '$1'));
  /** Bloc d'état de tête des Réglages (carte, `data-card="status"`), à la valeur du moment ; frame/settings le pose en
   *  première carte puis le confie à bindStatus. Sans ligne il est caché. */
  function statusBlock() {
    const items = statusItems(),
      body = statusBody(items);
    return `<div class="f-card f-status" data-card="status" data-sig="${bodySig(body)}"${items.length ? '' : ' hidden'}>${body}</div>`;
  }
  /** Rend vivant le bloc el (posé par statusBlock) : un toucher sur une ligne mène où elle dit ; il est redessiné par
   *  paintStatus quand l'état change, jusqu'à ce qu'il quitte la page. */
  function bindStatus(el) {
    if (!el || statusViews.has(el)) return;
    statusViews.add(el);
    el.addEventListener('click', e => {
      const row = e.target.closest('[data-go]');
      if (row && el.contains(row)) goStatus(row.dataset.go);
      else JP()?.click(e);
    });
    paintStatus();
  }
  const badge = {
    news: false,
    attn: false,
    level: '',
    why: '',
    unsaved: false
  };
  /** Pastille d'état (badge) et nom accessible du ⚙ de l'en-tête, dans toutes les applications. Écrit seulement si cela
   *  change. */
  function paintBadge() {
    const label = badge.attn && badge.why ? `${t(T.device)} — ${badge.why}` : badge.news || badge.attn ? `${t(T.device)} — ${t(T.info.news)}` : t(T.device),
      b = $('fDevice');
    if (!b) return;
    if ((b.dataset.level || '') !== badge.level) badge.level ? b.dataset.level = badge.level : delete b.dataset.level;
    if (b.hasAttribute('data-badge') !== badge.news) badge.news ? b.setAttribute('data-badge', '') : b.removeAttribute('data-badge');
    window.FrameSyncKind.gear(b, lastStatus && syncState(lastStatus)[0]);
    if (b.hasAttribute('data-attn') !== badge.attn) badge.attn ? b.setAttribute('data-attn', '') : b.removeAttribute('data-attn');
    if (b.hasAttribute('data-unsaved') !== badge.unsaved) badge.unsaved ? b.setAttribute('data-unsaved', '') : b.removeAttribute(
      'data-unsaved'); // SOG-0607 : le rouge d'erreur, à toute largeur
    if (b.title !== label) b.title = label;
    if (b.getAttribute('aria-label') !== label) b.setAttribute('aria-label', label);
  }
  /** Pastille et nom du ⚙ de l'en-tête, et les blocs d'état affichés (écrit seulement si cela change). Pastille verte : une
   *  nouvelle (data-badge, partout) ; orange : une chose demande de l'attention (data-attn, téléphone seulement : sur un
   *  écran le bouton de synchronisation et la pastille du trigramme sont dans l'en-tête). */
  /** Cette page est-elle plus ancienne que ce que le lanceur sert maintenant (SOG-0168, SOG-0407) ? Vrai si l'empreinte de app.js OU celle de tout le cadre a changé depuis
   *  que la page a été servie ; seulement quand les deux empreintes comparées sont connues (page hors lanceur : jamais). */
  function pageOlder() {
    const L = launcherHere;
    return !!(L && (OWN_STAMP && L.app && L.app !== OWN_STAMP || OWN_SUITE && L.suite && L.suite !== OWN_SUITE));
  }
  /** Le cartouche de l'en-tête « Version ancienne · Recharger » (SOG-0168) : seulement quand la page est plus ancienne que le lanceur, ou qu'une
   *  version suivante est prête sur un appareil sans lanceur ; absent (hidden), il n'occupe rien. Écrit seulement si l'état change. */
  function paintStale() {
    const el = $('fStale');
    if (!el) return;
    const next = pageOlder() ? 'reload' : update.ready ? 'update' : '';
    if ((el.dataset.go || '') !== next) {
      el.dataset.go = next;
      el.hidden = !next;
    }
    if (!next) return void fitStale(); // pas de cartouche : la puce de la compagnie reprend sa place si elle tient
    // le libellé entier reste en aria-label à tout palier, la phrase en infobulle
    const tag = t(T.info.staleTag),
      full = t(T.info.stale);
    if (el.title !== full) el.title = full;
    if (el.getAttribute('aria-label') !== tag) el.setAttribute('aria-label', tag);
    fitStale();
  }
  /** Le cartouche tient dans sa cellule de l'en-tête sans recouvrir un voisin ni en couper un (SOG-0168) : le libellé entier, puis « Recharger »,
   *  puis une pastille ; le palier retenu est le premier où aucun rectangle de l'en-tête n'en coupe un autre, où l'en-tête ne déborde pas et où le
   *  bouton de synchronisation montre tout son texte (au dernier palier, il tronque avec des points de suspension). Écrit seulement si le texte change. */
  function fitStale() {
    const el = $('fStale'),
      head = el?.parentElement,
      co = $('fCo');
    if (!el || !head) return;
    if (co && co.dataset.want) co.hidden = false; // la puce voulue est montrée d'abord ; elle cède en dernier recours (SOG-0213)
    const sync = $('fSync'),
      texts = [t(T.info.staleTag), t(T.info.staleShort), ''],
      clash = () => {
        const boxes = [...head.children].filter(x => !x.hidden && x.getClientRects().length).map(x => x.getBoundingClientRect());
        for (let i = 0; i < boxes.length; i++)
          for (let j = i + 1; j < boxes.length; j++) {
            const a = boxes[i],
              b = boxes[j];
            if (a.left < b.right - .5 && b.left < a.right - .5 && a.top < b.bottom - .5 && b.top < a.bottom - .5) return true;
          }
        // un voisin dont le texte est tronqué (le nom de l'application réduit à « P… », la synchronisation en points de suspension) est un conflit
        // aussi : le cartouche cède avant lui
        const name = $('fName'),
          cut = [...head.children].some(x => x !== el && x !== co && !x.hidden && x.getClientRects().length && x.scrollWidth > x
            .clientWidth + 1);
        return head.scrollWidth > head.clientWidth + 1 || sync.scrollWidth > sync.clientWidth + 1 || cut || (name && name.scrollWidth >
          name.clientWidth + 1);
      };
    /** Les paliers du cartouche, du libellé entier à la pastille ; vrai si l'un tient. */
    const tiers = () => {
      for (let tier = 0; tier < texts.length; tier++) {
        if (el.dataset.tier !== String(tier)) el.dataset.tier = String(tier);
        if (el.textContent !== texts[tier]) el.textContent = texts[tier];
        if (!clash()) return true;
      }
      return false;
    };
    if (el.hidden) {
      if (co && !co.hidden && clash()) co.hidden = true; // pas de cartouche : la puce seule cède si l'en-tête ne tient pas
      return;
    }
    if (tiers()) return;
    // rien ne tient avec la puce : elle cède, en dernier recours, au profit du cartouche et de l'état de synchronisation
    if (co && !co.hidden) {
      co.hidden = true;
      tiers();
    }
  }

  function paintStatus() {
    paintStale();
    const items = statusItems();
    badge.news = items.some(it => it.news);
    badge.attn = items.some(it => it.attn);
    badge.unsaved = memoryHeld.size > 0;
    paintUnsaved();
    const worst = items.find(it => it.attn && (it.level === 'expired' || it.level === 'urgent')) || null,
      first = items.find(it => it.attn) || null;
    badge.level = worst ? worst.level : ''; // rouge quand un jeton expire demain ou a expiré (SOG-0362)
    badge.why = first ? first.short || first.text : ''; // un point a TOUJOURS sa phrase : le titre du ⚙ la dit
    paintBadge();
    if (!statusViews.size) return;
    const body = statusBody(items),
      s = bodySig(body),
      n = items.find(it => it.limitN !== undefined)?.limitN;
    for (const el of [...statusViews]) {
      if (!el.isConnected) {
        statusViews.delete(el);
        continue;
      }
      if (el.dataset.sig !== s) {
        el.innerHTML = body;
        el.dataset.sig = s;
        el.dispatchEvent(new CustomEvent('f-status-painted', {
          bubbles: true
        })); // les plis des Réglages reprennent leur point et sa phrase (SOG-0362)
      }
      for (const sp of el.querySelectorAll('[data-limit-n]'))
        if (n !== undefined && sp.textContent !== String(n)) sp.textContent = n; // le compte à rebours : son texte seulement
      if (el.hidden !== !items.length) el.hidden = !items.length;
    }
  }

  /** Le bouton « Signaler » de l'en-tête (SOG-0335) : montré pendant les PRÉVERSIONS, retiré à la version finale. Il n'est caché que lorsque la version est EXACTEMENT
   *  une version finale (6.0.0, v6.0.0) ; toute autre chaîne le montre : un SHA nu (le site publié, dont le dépôt est cloné sans étiquettes), un « git describe » avec
   *  distance ou une étiquette de sauvegarde, alpha, bêta, rc, ou une version encore inconnue. C'est le seul endroit à changer pour le retirer. */
  const signalWanted = () => !suiteVersion || !/^v?\d+\.\d+\.\d+$/.test(suiteVersion.version);

  function paintSignal() {
    const b = $('fSignal'),
      hide = !signalWanted();
    if (b && b.hidden !== hide) b.hidden = hide;
  }
  // SOG-0878 : « Signaler » prérempli par un écran (ctx.reportProblem(seed), INTEGRATION § 6.4) : le TEXTE ne passe jamais par l'adresse (un texte dans l'adresse se retrouve dans l'historique, et un
  // lien peut le fabriquer) : il est gardé EN MÉMOIRE ici, borné, pris UNE fois (et seulement s'il a moins d'une minute) par l'écran Signaler que l'adresse « #signaler?draft=1 » ouvre ; l'écran le
  // montre dans ses champs (valeurs, jamais du HTML) : le pilote le lit, le change, et rien ne part sans son geste « Envoyer ».
  let reportSeed = null;
  const SEED_MS = 60e3;

  function reportProblem(seed, from = current?.id || '') {
    if (!seed || typeof seed !== 'object' || typeof seed.text !== 'string' || !seed.text.trim()) return false;
    const str = (v, n) => typeof v === 'string' ? v.slice(0, n) : '';
    reportSeed = {
      kind: str(seed.kind, 20),
      title: str(seed.title, 400),
      text: str(seed.text, 20000),
      screen: str(seed.screen, 20) || from,
      airfield: str(seed.airfield, 8),
      at: Date.now()
    };
    if (location.hash === '#signaler?draft=1') route();
    else location.hash = '#signaler?draft=1';
    return true;
  }
  const takeReportSeed = () => {
    const s = reportSeed;
    reportSeed = null;
    return s && Date.now() - s.at < SEED_MS ? s : null;
  };
  /** Le bouton ouvre l'écran Signaler par-dessus le module (qui reste celui d'où l'on vient) ; un second appui le referme, comme le « ? ». */
  function openSignal() {
    if (over && over.id === 'signaler') return leaveOver();
    location.hash = '#signaler';
  }

  /** Aide de l'écran affiché (bouton « ? » de l'en-tête, sur un téléphone comme sur un écran) : le manuel au chapitre de
   *  l'écran (celui du module ; celui des Réglages quand ils sont ouverts par-dessus) ; un second appel, avec l'aide ouverte,
   *  la referme. */
  function openHelp() {
    if (over && DOCS.includes(over.id)) return leaveOver();
    const shown = over ? over.id : parseHash().id,
      // le module affiché, ou celui que la barre suit pendant son montage (current n'est posé qu'après)
      at = ['settings', 'device'].includes(shown) ? 'settings' : current?.id || (APP.modules.some(m => m.id === menuActive) ? menuActive :
        ''),
      a = at === current?.id && !over ? helpAnchorOf(at) : '';
    location.hash = `#help${at ? `?m=${encodeURIComponent(at)}${a ? `&a=${encodeURIComponent(a)}` : ''}` : ''}`;
  }
  // ancre d'aide de l'écran courant d'un module (ctx.helpAnchor) : un identifiant du chapitre, ou une fonction qui le rend au
  // moment du « ? » ; le « ? » ouvre alors le chapitre à ce paragraphe, surligné (frame/help/help.js)
  const helpAnchors = {};
  /** Ancre d'aide du module id ('' sans ancre, ou si la fonction du module échoue). */
  function helpAnchorOf(id) {
    try {
      const a = typeof helpAnchors[id] === 'function' ? helpAnchors[id]() : helpAnchors[id];
      return /^[\w-]+$/.test(a || '') ? a : '';
    } catch {
      return '';
    }
  }
  /** Suite d'un toucher sur une ligne du bloc d'état : une adresse (un choix de menu : pas de « ← »), une carte des Réglages
   *  (`card:sync,access` : la première visible, amenée sous l'en-tête, son premier champ pris), la bascule de la position
   *  réelle, ou un CR à écrire : le vol est remis à report par pilot/handoff.json (le format de flightlog : { to, from,
   *  source, at, fresh, family, values }), puis #report?from=flightlog ; un enregistrement sans « handoff » (schéma 1)
   *  renvoie à Mes vols. */
  async function goStatus(go) {
    if (go === 'live') return void(gpsWatch !== null ? liveApi().disable() : liveApi().enable());
    if (go === 'update') return void reloadNewVersion();
    if (go === 'reload') return void selfNavigate('reload: status line', () => location.reload());
    if (go === 'retry-launcher') return void recheckLauncher().then(ok => notify(t(ok ? T.need.back : T.need.still), ok ? 'ok' :
      'warn'));
    if (go === 'diag') { // SOG-0607 : la cause est inconnue, le détail est au diagnostic (À propos), ouvert
      const card = $('fView').querySelector('[data-card="about"]'),
        d = card?.querySelector('[data-diagbox]');
      if (d) {
        d.open = true;
        d.closest('details.f-group')?.setAttribute('open', '');
      }
      card?.scrollIntoView({
        block: 'start',
        behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
      });
      return;
    }
    if (go.startsWith('card:')) {
      const card = go.slice(5).split(',').map(k => $('fView').querySelector(`[data-card="${k}"]`)).find(c => c && !c.hidden);
      card?.scrollIntoView({
        block: 'start',
        behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
      });
      card?.querySelector('input:not([type=hidden]):not([disabled]), button:not([disabled])')?.focus({
        preventScroll: true
      });
      return;
    }
    let to = go;
    // ligne publiée par un module : le passage éventuel (pilot/handoff.json, tel que le module l'a donné, avec sa source et l'heure), puis son adresse
    if (go.startsWith('line:')) {
      const l = moduleLines[+go.slice(5)];
      if (!l) return;
      if (l.handoff) try {
        const from = APP.modules.find(m => m.id === l.from);
        await infoData.put(HANDOFF, {
          ...l.handoff,
          from: l.from,
          source: from ? t(from.label) : l.from,
          at: new Date().toISOString(),
          fresh: true
        }, {
          policy: 'cache'
        });
      } catch (e) {
        return notify(writeFailText(e, handoffHead(l.handoff.to), HANDOFF), 'err');
      }
      to = l.go || (l.handoff ? `#${l.handoff.to}?from=${l.from}` : '');
      if (!to) return;
      if (location.hash === to) return l.handoff ? route() : undefined; // même adresse : le passage est repris au remontage
    }
    if (go.startsWith('report:')) {
      const f = pendingReports[+go.slice(7)],
        flightlog = APP.modules.find(m => m.id === 'flightlog');
      if (!f) return;
      if (f.handoff && isModule('report')) {
        try {
          await infoData.put(HANDOFF, {
            to: 'report',
            from: 'flightlog',
            source: flightlog ? t(flightlog.label) : 'flightlog',
            at: new Date().toISOString(),
            fresh: true,
            family: f.handoff.family,
            values: f.handoff.values
          }, {
            policy: 'cache'
          });
        } catch (e) {
          return notify(writeFailText(e, handoffHead('report'), HANDOFF), 'err');
        }
        to = '#report?from=flightlog';
      } else to = '#flightlog';
    }
    if (to.startsWith('?')) return void selfNavigate(`app: ${to}`, () => location.assign(new URL(to, location.href)
      .href)); // une autre application du cadre
    // même adresse : rien ne change, sauf pour un CR (report reprend le passage à son montage, donc il est monté de nouveau)
    if (location.hash === to) return go.startsWith('report:') ? route() : undefined;
    if (isModule(to.slice(1).split('?')[0]) && !to.includes('from=')) viaMenu = true;
    location.hash = to;
  }
  /** Source en lecture seule des bases de référence (SIA, appareils) quand rien n'est échangé : le lanceur qui sert la
   *  page, sinon le dépôt GitHub réglé ; null sans l'un ni l'autre (site public : ces bases n'y sont jamais publiées). */
  function referenceSource() {
    if (launcherHere?.data) return FD.launcher({
      exchange: false
    });
    return FD.github.config() ? FD.github() : null;
  }
  /** Accès aux données de cet appareil, tel que la couche le lit : `via` lanceur (page servie par un lanceur), github
   *  (dépôt et jeton réglés) ou none ; `set` : l'un des deux existe. Sans accès, ni la base aéronautique ni les types
   *  d'appareils ne sont lisibles ici (referenceSource() est null) : ce n'est pas « non publiée », c'est « non réglé ». */
  function dataAccess() {
    const via = launcherHere?.data ? 'launcher' : FD.github.config() ? 'github' : 'none';
    return Object.freeze({
      via,
      set: via !== 'none',
      key: `${via}:${FD.github.config()?.repo || ''}`
    });
  }
  // état de la base aéronautique pour la ligne du bloc d'état : '' tant qu'elle n'a pas été demandée ou qu'elle est prête
  let baseState = '',
    accessKey = '',
    placeMark = '',
    placeRank = 0,
    ownerSaid = '';
  /** Relève l'état d'aerodb (événement 'state' ou 'change', jamais un minuteur) ; la ligne du bloc d'état n'est redessinée que
   *  s'il change. */
  async function syncBase() {
    const s = await aerodb?.state().catch(() => null),
      next = s?.asked && ['loading', 'noaccess', 'unpublished'].includes(s.state) ? s.state : '';
    if (next === baseState) return;
    baseState = next;
    paintStatus();
  }
  /** « Couper l'accès » : jeton et réglage du dépôt GitHub effacés de cet appareil (copies et écritures en attente
   *  gardées), transport rebranché aussitôt. */
  async function cutAccess() {
    FD.github.clear();
    await loadDevice();
  }
  /** Transport de l'appareil : page servie par un lanceur → son data/ est le stockage (transport lanceur, quels que soient les usages ; l'échange git seulement si « plusieurs appareils » ou « plusieurs utilisateurs » est coché) ;
   *  sinon, aucun échange coché → local ; GitHub s'il est réglé. */
  async function chooseTransport() {
    const exchange = usages.devices || usages.users;
    const L = launcherHere;
    if (L?.data) return FD.launcher({
      exchange: !!exchange && L.dataGit,
      repo: L.dataGit,
      author: () => identity.trigram || ''
    });
    if (!exchange && !usages.backend) return FD.transports.local();
    // dépôt de l'appareil (GitHub, ou une instance GitLab : son transport y signe les commits du trigramme)
    if (FD.github.config()) try {
      return FD.github({
        ...FD.github.config(),
        author: () => identity.trigram
      });
    } catch (e) {
      // une adresse que le transport ne peut pas appeler (hôte sans schéma, api d'une autre forme) : erreur de configuration
      // nommée à chaque passage, jamais « hors ligne », et jamais l'ancien transport gardé (31 oct. 2026)
      console.warn('data repository', e.message);
      const bad = () => Promise.reject(Object.assign(new Error('invalid repository address'), {
        config: true
      }));
      return {
        id: 'github',
        kind: 'remote',
        invalid: true,
        head: bad,
        tree: bad,
        read: bad,
        commit: bad
      };
    }
    return {
      ...FD.transports.local(),
      missing: true
    };
  }

  // ---------------------------------------------------------------- bouton de synchronisation
  let lastSyncState = '';
  /** État du bouton de synchronisation et son libellé : [état, libellé]. Un seul calcul pour le bouton de l'en-tête et pour
   *  la ligne des données du bloc d'état. Une référence plus récente encore attendue se dit À LA SUITE de l'état. */
  function syncState(s) {
    const [state, label] = stateLine(s);
    return [state, s.newer > 0 ? `${label} · ${t(T.sync.newer)}` : label];
  }

  /** Rien à dire de la synchronisation : l'appareil est seul (cet appareil, ou un data/ de lanceur sans dépôt) et le niveau est Découverte (« rien de la synchronisation au premier niveau »). */
  const quietSync = s => level < 2 && syncState(s)[0] === 'local';

  function stateLine(s) {
    if (s.rateLimit) return ['syncing', t(T.sync.limited, {
      who: s.rateLimit.who,
      n: s.rateLimit.secs
    })];
    if (s.syncing) return ['syncing', t(T.sync.syncing)];
    if (s.conflicts) return ['conflicts', t(T.sync.conflicts, {
      n: s.conflicts
    })];
    // le lanceur du poste ne répond plus : dit comme cela, pas « hors ligne » ni « cet appareil seul » (SOG-0208)
    if (launcherStopped()) return ['offline', s.pending ? `${t(T.sync.stopped)} · ${t(T.sync.pending, {
      n: s.pending
    })}` : t(T.sync.stopped)];
    if (launcherLost(s)) return ['offline', s.pending ? `${t(T.sync.launcherLost)} · ${t(T.sync.pending, {
      n: s.pending
    })}` : t(T.sync.launcherLost)];
    // transport local (cet appareil seul, ou un data/ de lanceur sans dépôt : s.noRepo) : rien n'est jamais « à envoyer » ; une écriture en attente y est vidée aussitôt dans
    // la copie (FD.sync local) et ne demande pas l'attention, même l'instant où elle attend (SPEC § 3)
    if (s.transport === 'local' || s.noRepo) return ['local', t(T.sync.local)];
    if (!s.online || s.lastError === 'offline') return ['offline', s.pending ? `${t(T.sync.offline)} · ${t(T.sync.pending, { n: s.pending })}` : t(T.sync.offline)];
    if (s.lastError) return ['error', t(T.sync.error)];
    if (s.late && window.FrameSyncLate?.line(s.late, t)) return ['pending', window.FrameSyncLate.line(s.late, t)];
    if (s.pending) {
      // l'envoi groupé arme une minuterie au premier changement : « n modifications à envoyer · dans k min » (jamais « le pilote se demande si c'est parti »)
      const left = s.nextSendAt ? Math.ceil((s.nextSendAt - Date.now()) / 6e4) : 0;
      return ['pending', s.nextSendAt ? left > 0 ? t(T.sync.pendingIn, {
        n: s.pending,
        m: String(left)
      }) : t(T.sync.pendingSoon, {
        n: s.pending
      }) : t(T.sync.pending, {
        n: s.pending
      })];
    }
    return ['ok', s.lastSync ? t(T.sync.ago, {
      d: ago(s.lastSync)
    }) : t(T.sync.ok)];
  }
  // états qui demandent l'attention (pastille orange du ⚙ sur téléphone) ; syncing, ok et local n'en demandent pas
  const ATTENTION = new Set(['pending', 'offline', 'conflicts', 'error']);
  /** « · <dépôt> » : le dépôt des données que cet appareil lit, NOMMÉ dans le bloc d'état (SOG-0235 : un ordinateur lisait un autre dépôt que le téléphone, sans que rien ne le dise) ;
   *  le nom du projet (et l'hôte quand ce n'est pas gitlab.com), jamais le jeton ; vide sans dépôt réglé. */
  function repoName(s) {
    if (s.transport !== 'github' && s.transport !== 'gitlab') return '';
    const cfg = FD.github.config?.();
    if (!cfg || typeof cfg.repo !== 'string' || !cfg.repo) return '';
    let host = '';
    if (cfg.provider === 'gitlab') try {
      host = new URL(cfg.api).host;
    } catch {
      host = '';
    }
    return ` · ${host && host !== 'gitlab.com' ? `${host}/` : ''}${cfg.repo.slice(0, 120)}`;
  }

  // SOG-0717 : un signalement « non envoyé » repart sans ouvrir Signaler (retour au premier plan, synchronisation réussie) ; rien n'est chargé tant que l'appareil n'en garde aucun
  const reportsBack = lineOnly => own.get('device/signaler.json').then(r => r?.unsent?.length && need('signaler').then(() => SogSignaler
    .flushUnsent(helpCtx(), lineOnly))).catch(() => {});

  function paintSync(s) {
    if (lastStatus && s.lastSync && s.lastSync !== lastStatus.lastSync) void reportsBack();
    lastStatus = s;
    if (identityLoaded && !identity.trigram && $('fWho')?.hidden === trigramServes()) paintWho();
    // le transport du lanceur n'a pas pu l'atteindre : le lanceur est parti (le réseau n'y est pour rien : c'est en local)
    if (s.transport === 'launcher' && s.lastError === 'offline') setLauncherDown(true);
    paintStatus(); // le bloc d'état et la pastille du ⚙ : même état
    const [st, lb] = syncState(s),
      W = st === 'conflicts' || st === 'error' ? null : JP()?.pill(),
      [state, label] = W ? [W.state, W.label] : [st, lb];
    $('fSync').toggleAttribute('data-more', s.newer > 0);
    // infobulle : l'état, puis les écritures en attente (chemin, module, heure ; cinq au plus) et la dernière erreur
    const queue = (s.queue || []).slice(0, 5).map(q => `\n• ${q.deletion ? '✕ ' : ''}${q.path} — ${q.module || '?'}, ${tz('fmtZ', q.at)}`)
      .join('') + ((s.queue || []).length > 5 ? '\n…' : '');
    const title = t(T.sync.title, {
      tr: s.transport,
      last: s.lastSync ? tz('fmtDateZ', s.lastSync) : t(T.sync.never),
      n: s.pending,
      e: s.lastError ? ` — ${errText(s.lastError)}` : ''
    }) + queue;
    const heldNote = s.held ? `\n${t(T.sync.heldNote)}` : '';
    const key = JSON.stringify([state, label, title + heldNote, W?.fil]);
    // le compte à rebours de l'envoi groupé se redessine chaque quinzaine de secondes tant qu'il est armé
    if (s.nextSendAt && s.pending && !syncCountdown) syncCountdown = setInterval(() => FD.status().then(paintSync).catch(() => {}), 15e3);
    else if ((!s.nextSendAt || !s.pending) && syncCountdown) {
      clearInterval(syncCountdown);
      syncCountdown = 0;
    }
    // la limite du dépôt n'est dite qu'à UN endroit, la ligne d'état (le bouton de synchronisation) ; sans elle à l'écran (téléphone), la bande (paintLimit)
    // Découverte, appareil seul : rien à dire de la synchronisation (21 déc. 2026) ; la ligne prend sa place AVANT la bande, qui lit si elle est à l'écran
    if ($('fSync').hidden !== (quietSync(s) && !W)) $('fSync').hidden = quietSync(s) && !W;
    paintLimit(s);
    // la limite de requêtes du dépôt : « reprise dans n s » compte à rebours chaque seconde tant qu'elle dure (un événement : l'attente commence, elle finit)
    if (s.rateLimit && !limitTick) limitTick = setInterval(() => FD.status().then(paintSync).catch(() => {}), 1e3);
    else if (!s.rateLimit && limitTick) {
      clearInterval(limitTick);
      limitTick = 0;
    }
    if (key === lastSyncState) return;
    lastSyncState = key;
    const b = $('fSync');
    b.dataset.state = state;
    window.FrameSyncKind.dot(b, state);
    b.title = title + heldNote;
    b.setAttribute('aria-label', label);
    b.querySelector('.f-lbl').textContent = label;
    JP()?.mark(b, W);
    fitStale(); // le texte de la synchronisation a changé : le cartouche se remet à sa taille
  }
  /** Le navigateur n'ancre pas le défilement (Safari sur téléphone : la propriété n'existe pas ; ou l'ancrage est coupé sur la page). */
  const scrollAnchoringOff = () => {
    try {
      return !('overflowAnchor' in document.documentElement.style) || getComputedStyle(document.scrollingElement || document
        .documentElement).overflowAnchor === 'none';
    } catch {
      return false;
    }
  };

  /** L'écran d'attente (SOG-0400), seulement en dernier recours : un appareil qui ne connaît aucun arbre devant un lanceur qui met data/ en ordre (rien n'est lisible avant la fin). Écrit seulement si le texte change. */
  function paintBuildWait(s) {
    const need = !!(s.building && !s.treeKnown);
    let el = $('fBuildWait');
    if (!need) {
      if (el) el.remove();
      return;
    }
    if (!el) {
      el = document.createElement('div');
      el.id = 'fBuildWait';
      el.className = 'f-buildwait';
      el.setAttribute('role', 'status');
      const h = document.createElement('h2'),
        p = document.createElement('p'),
        m = document.createElement('progress');
      m.max = 100;
      el.append(h, p, m);
      document.body.append(el);
    }
    const [h, p, m] = el.children,
      title = t(T.sync.buildTitle),
      line = t(T.sync.buildLine, {
        done: s.building.done,
        todo: s.building.todo
      }),
      pct = s.building.todo ? Math.min(100, Math.round(100 * s.building.done / s.building.todo)) : 0;
    if (h.textContent !== title) h.textContent = title;
    if (p.textContent !== line) p.textContent = line;
    if (m.value !== pct) m.value = pct;
  }

  /** La bande sous l'en-tête, dans la colonne du contenu (jamais sur la navigation) : l'attente d'une mise en ordre de data/, le jeton expiré, et la limite de requêtes du dépôt. La limite a UNE place,
   *  la ligne d'état de l'en-tête (le bouton de synchronisation, son décompte) : ce qu'elle dit n'est jamais répété par la bande ni par une note flottante. La bande ne porte alors la phrase que là où la ligne
   *  n'est pas à l'écran (téléphone, SOG-0337 : jamais un silence) ; la piste d'une limite qui DURE, que la ligne ne dit pas, reste partout. */
  let saidState = '';
  /** La zone vive (#fSay, polie) : ce qui attend est annoncé UNE fois, à son changement de nature (une limite, une limite qui dure, la mise en ordre de data/, le jeton expiré) ; le décompte et l'avancement ne sont jamais
   *  relus à chaque seconde (la bande et le bouton de synchronisation, qui les portent, ne sont pas des zones vives). Rien ne reste dit : la zone se vide. */
  function sayState(kind, text) {
    if (kind === saidState) return;
    saidState = kind;
    const zone = $('fSay');
    if (zone) zone.textContent = kind ? text() : '';
  }

  function paintLimit(s) {
    paintBuildWait(s);
    const bar = $('fLimit');
    if (!bar) return;
    const lineShown = $('fSync').getClientRects().length > 0,
      expired = !s.rateLimit && TOKEN_EXP && TOKEN_EXP.stateOf(TOKEN_EXP.readCache().own?.expiresAt)?.level === 'expired' ? t(
        TOKEN_EXP.TX.shortExpired) : '', // SOG-0362 : « jeton expiré : le renouveler dans Accès », tant qu'il ne l'est pas
      text = s.rateLimit ? lineShown ? '' : t(T.sync.limited, {
        who: s.rateLimit.who,
        n: s.rateLimit.secs
      }) : s.building && s.treeKnown ? t(T.sync.building, {
        done: s.building.done,
        todo: s.building.todo
      }) : expired,
      W = !text && !s.rateLimit?.lasting && !lineShown && JP()?.pill() || null,
      shown = !!(text || W || s.rateLimit?.lasting);
    sayState(s.rateLimit ? s.rateLimit.lasting ? 'lasting' : 'limit' : s.building && s.treeKnown ? 'building' : expired ? 'expired' : '',
      () => {
        if (!s.rateLimit) return text;
        const wait = t(T.sync.limited, {
          who: s.rateLimit.who,
          n: s.rateLimit.secs
        });
        return s.rateLimit.lasting ? `${wait}. ${t(T.sync.lasting)}` : wait;
      });
    // la bande a deux parties posées par ce code : la phrase (son compte à rebours est écrit en place) et, quand la limite DURE, la piste avec son lien (SOG-0360) ; rien n'est réécrit que si sa valeur change
    let tx = bar.querySelector('[data-limit-t]');
    if (!tx) {
      tx = document.createElement('span');
      tx.dataset.limitT = '';
      bar.replaceChildren(tx);
    }
    if (tx.textContent !== (W ? W.label : text)) tx.textContent = W ? W.label : text;
    JP()?.band(bar, W);
    let hint = bar.querySelector('[data-limit-hint]');
    if (s.rateLimit?.lasting) {
      if (!hint) {
        hint = document.createElement('span');
        hint.dataset.limitHint = '';
        const a = document.createElement('a');
        a.href = '#settings?card=access';
        hint.append(document.createTextNode(''), a);
        bar.append(hint);
      }
      const say = t(T.sync.lasting) + ' ',
        go = t(T.sync.lastingGo);
      if (hint.firstChild.nodeValue !== say) hint.firstChild.nodeValue = say;
      if (hint.lastChild.textContent !== go) hint.lastChild.textContent = go;
    } else if (hint) hint.remove();
    if (bar.dataset.level !== (expired ? 'expired' : '')) expired ? bar.dataset.level = 'expired' : delete bar.dataset.level;
    if (bar.hidden !== !shown) bar.hidden = !shown;
    // la vue est poussée de la hauteur de la bande (jamais recouverte) : la hauteur change avec la langue et la largeur (une ou deux lignes) ; sauf la bande qui ne porte que la pastille d'un
    // travail (data-work, sans échec) : elle se dessine PAR-DESSUS le haut de la vue, collée sous l'en-tête, et ne la pousse pas (§ 3.14 : rien ne bouge sans un geste, K2332)
    const now = shown && (bar.dataset.work === undefined || bar.dataset.fail !== undefined) ? bar.offsetHeight : 0,
      h = `${now}px`,
      root = document.documentElement;
    if (root.style.getPropertyValue('--f-limit-h') !== h) {
      const was = parseFloat(root.style.getPropertyValue('--f-limit-h')) || 0;

      root.style.setProperty('--f-limit-h', h);
      // la bande qui paraît, disparaît ou GRANDIT (la piste d'une limite qui dure : SOG-0360) pousse la vue de la différence : sur un navigateur sans ancrage du défilement (Safari sur téléphone, SOG-0342) ce qu'on lit glisse
      // sous le doigt ; le défilement est ajusté de la même quantité. Là où le navigateur ancre lui-même, il ne l'est pas (il compterait deux fois).
      if (now !== was && window.scrollY > 0 && scrollAnchoringOff()) scrollBy(0, now - was);
    }
    if (root.classList.contains('f-limited') !== now > 0) root.classList.toggle('f-limited', now > 0);
  }
  let rewrittenSaid = false,
    limitTick = 0,
    syncCountdown = 0,
    askShown = '';
  /** SOG-0347 (Q-0058) : le lanceur demande avant d'envoyer ce qui supprime, ou plus de vingt fichiers changés à la main. La liste des
   *  fichiers est montrée (des textes, échappés) ; « Envoyer » ou « Remettre comme dans le dépôt » répond pour CETTE liste (son empreinte) ;
   *  « Plus tard » ne la redemande pas avant qu'elle change ; le geste « Tout jeter et reprendre le dépôt » est dessous. */
  async function askQuestion(a) {
    if (!a || a.fingerprint === askShown) return;
    askShown = a.fingerprint;
    const what = [a.why.includes('delete') ? t(T.sync.askDel, {
      n: a.deletedTotal
    }) : '', a.why.includes('many') ? t(T.sync.askMany, {
      n: a.changedTotal,
      l: a.limit
    }) : ''].filter(Boolean).join(t(T.sync.askAnd));
    const sections = [{
      id: 'deleted',
      title: t(T.sync.askDeleted),
      lines: a.deleted
    }, {
      id: 'changed',
      title: t(T.sync.askChanged),
      lines: a.changed.filter(x => !a.deleted.includes(x))
    }].filter(g => g.lines.length);
    const pick = await modal(`<p>${esc(t(T.sync.askHead, {
      what
    }))}</p>${askSections({
      sections,
      note: t(T.sync.askNote)
    })}<div class="f-row"><button type="button" data-pick="send">${esc(t(T.sync.askSend))}</button><button type="button" data-pick="restore">${esc(t(T.sync.askRestore))}</button><button type="button" data-pick="later">${esc(t(T.sync.askLater))}</button></div><p><button type="button" data-pick="discard">${esc(t(T.sync.askDiscard))}</button></p>`,
      (m, close) => {
        m.querySelectorAll('[data-pick]').forEach(b => b.onclick = () => close(b.dataset.pick));
        m.querySelector('[data-pick=later]').focus(); // jamais « Envoyer » par défaut : une suppression envoyée ne se rattrape pas
      });
    if (pick === 'send' || pick === 'restore') {
      const r = await FD.answerAsk(pick, a.fingerprint);
      if (r.ask?.stale) {
        notify(t(T.sync.askStale), 'warn');
        askShown = '';
        return askQuestion(r.ask);
      }
      if (r.ok) notify(t(pick === 'send' ? T.sync.askSent : T.sync.askRestored), 'ok');
      else notify(t(T.sync.askFailed, {
        e: errText(r.message || 'launcher')
      }), 'err');
    } else if (pick === 'discard') await discardAll();
  }
  /** « Tout jeter et reprendre le dépôt » : le plan d'abord (ce qui serait perdu, ce qui reste), une question avec la liste, puis le geste pour
   *  cette liste. Un fichier non suivi n'est jamais supprimé ni écrasé : le lanceur refuse sinon. */
  async function discardAll() {
    const plan = await FD.discardPlan();
    if (!plan) return notify(t(T.sync.askFailed, {
      e: errText('launcher')
    }), 'err');
    if (plan.blocked.length) return notify(t(T.sync.discardBlocked, {
      n: plan.blocked.length
    }) + ' ' + plan.blocked.slice(0, 3).join(', '), 'warn');
    if (!plan.ok) return notify(errText(plan.message || 'launcher'), 'warn');
    const yes = await ask(t(T.sync.discardAsk, {
      n: plan.lostTotal,
      k: plan.kept,
      c: plan.commits ? t(T.sync.discardCommits, {
        c: plan.commits
      }) : ''
    }), {
      ok: t(T.sync.discardGo),
      sections: [{
        id: 'lost',
        title: t(T.sync.discardLost),
        lines: plan.lost
      }].filter(g => g.lines.length)
    });
    if (!yes) return;
    const r = await FD.discard(plan.fingerprint);
    if (r.ok) notify(t(T.sync.discardDone, {
      n: plan.lostTotal
    }), 'ok');
    else notify(t(T.sync.askFailed, {
      e: errText(r.message || 'launcher')
    }), 'err');
  }
  /** Le lanceur du poste a-t-il une demande en attente ? (relevé au chargement, chaque minute et après un passage) */
  async function checkAsk() {
    if (launcherHere && !launcherDown) askQuestion(await FD.askState());
  }
  /** Synchronise maintenant et dit le résultat (reçus, envoyés, conflits, hors ligne, erreur). */
  async function syncNow(quiet = false) {
    const r = await FD.sync();
    if (r.conflicts) notify(t(T.sync.conflictNote, {
      n: r.conflicts
    }), 'warn');
    // historique du dépôt réécrit (lanceur) : jamais fusionné ; dit même en passage de fond, une fois par lancement
    if (r.exchange?.code === 'rewritten' && !rewrittenSaid) {
      rewrittenSaid = true;
      notify(t(T.sync.rewritten), 'warn');
    }
    if (r.exchange?.ask) askQuestion(r.exchange.ask); // le lanceur a retenu le passage : la question, tout de suite
    if (quiet) return r;
    if (r.error === 'offline') notify(t(T.sync.offlineNote), 'warn');
    else if (r.error) notify(t(T.sync.failed, {
      e: errText(r.error)
    }), 'err');
    else notify(t(T.sync.done, {
      p: r.pulled.length,
      s: r.pushed
    }), 'ok');
    return r;
  }

  // hôtes dont un appel a été bloqué par la politique de contenu de la page (connect-src) : l'erreur le dit au lieu de « réseau »
  const cspBlocked = new Set();
  document.addEventListener('securitypolicyviolation', e => {
    const directive = e.effectiveDirective || e.violatedDirective || '';
    if (!/^connect-src/.test(directive)) return;
    let host = '';
    try {
      host = new URL(e.blockedURI).host;
    } catch {
      return; // adresse illisible
    }
    // une violation de la liste des sites autorisés s'écrit dans le journal des échecs (l'hôte seul, la directive), une fois
    if (!cspBlocked.has(host)) FD.noteFailure?.(`csp: ${host} (${directive.split(' ')[0]})`).catch(() => {});
    cspBlocked.add(host);
  });
  /** Erreur de la couche de données dans la langue de l'appli ; celle d'un serveur, citée telle quelle. */
  const errText = e => {
    const k = {
      offline: 'offline',
      'no transport': 'none',
      'repository kept moving: try again': 'moving',
      'invalid repository address': 'invalid'
    } [e];
    const un = /^unreachable: (.*)$/.exec(String(e || ''));
    const host = un ? un[1].split(' ')[0] : '';
    if (un && cspBlocked.has(host)) return t(T.sync.errs.csp, {
      h: host
    });
    if (un) return t(T.sync.errs.unreachable, {
      h: un[1]
    });
    // réponse d'un dépôt : la phrase de son statut, puis le fournisseur et le statut ; sinon son message, cité
    const http = /^(GitLab|GitHub) (\d{3}): (.*)$/.exec(String(e || ''));
    if (http) {
      const [, who, code, msg] = http,
      phrase = code === '404' ? T.sync.errs[who === 'GitLab' ? 'gitlab404' : 'http404'] : code === '401' ? T.sync.errs.http401 :
        code === '429' ? T.sync.errs.http429 : code === '403' ? T.sync.errs.http403 : code === '400' && /branch/i.test(msg) ? T.sync
        .errs.branch : null;
      if (who === 'GitLab' && code === '403' && /not allowed to push|protected branch/i.test(msg)) return `${t(T.sync.errs.gitlabBranch, {
        b: FD.github.config?.()?.branch || 'main'
      })} (${who} ${code})`;
      // SOG-0277 : un 401 de GitLab dit « expiré » seulement quand la date connue de SON jeton est passée (GitLab répond 401 de la même façon à un
      // jeton expiré, révoqué ou inconnu : sans date connue, la phrase reste « refusé ou expiré »)
      const gone = who === 'GitLab' && code === '401' && TOKEN_EXP ? TOKEN_EXP.stateOf(TOKEN_EXP.readCache().own?.expiresAt) : null;
      if (gone?.level === 'expired') return `${TOKEN_EXP.ownText('expired', TOKEN_EXP.readCache().own?.kind, t, { d: window.FrameDayText?.long(gone.date, t) ?? gone.date, p: who })} (${who} ${code})`;
      if (phrase) return `${t(phrase)} (${who} ${code})`;
    }
    return k ? t(T.sync.errs[k]) : t(T.sync.errs.other, {
      e
    });
  };
  // ---------------------------------------------------------------- écrans chargés à la demande
  // Réglages, aide, feuille de route et conflits : scripts classiques injectés à la première ouverture de leur écran (le service worker les garde comme les autres fichiers du
  // cadre) ; le démarrage, le menu et le premier module ne les attendent jamais ; l'aide en page d'un module est chargée après son montage
  /** Une livraison peut ne pas porter un écran (l'archive des bêta-testeurs : la feuille de route et la recette, tools/publish_dist.py) : sa page le dit, rien n'y mène. */
  const away = id => !!document.querySelector(`meta[name="sog-absent"][content~="${id}"]`);
  const DOCS = ['help', 'roadmap', 'recette',
    'signaler'
  ].filter(id => !away(id)); // les écrans du cadre qui défilent comme une page (la recette : SOG-0167 ; Signaler : SOG-0316)
  const LAZY = {
    help: ['lib/markdown.js?v=0', 'help/help.js?v=0', 'help/tutorial_start.js?v=0'],
    roadmap: ['help/roadmap.js?v=0'],
    recette: ['help/recette.js?v=0'],
    signaler: ['help/signaler.js?v=0'],
    conflicts: ['lib/conflicts_screen.js?v=0'],
    settings: ['settings/admin_links.js?v=0', 'settings/config.js?v=0', 'settings/join.js?v=0', 'lib/qr.js?v=0',
      'settings/kit.js?v=0', 'settings/launcher.js?v=0', 'settings/sync_summary.js?v=0', 'settings/where.js?v=0',
      'settings/access.js?v=0',
      'settings/diagnostic.js?v=0', 'settings/space.js?v=0', 'settings/jobs.js?v=0',
      'settings/admin.js?v=0', 'settings/groups.js?v=0', 'settings/cards.js?v=0', 'settings/actions.js?v=0',
      'settings/settings.js?v=0'
    ]
  };
  const injected = new Map(); // chemin → promesse du script chargé
  /** Charge un script classique du cadre une fois (dans l'ordre : chacun après le précédent). */
  const script = p => injected.get(p) || injected.set(p, new Promise((res, rej) => {
    const s = document.createElement('script');
    s.src = new URL(`frame/${p}`, ROOT).href;
    s.onload = res;
    s.onerror = () => {
      injected.delete(p); // hors ligne sans copie : nouvel essai à la prochaine ouverture
      s.remove();
      rej(new Error(p.split('?')[0]));
    };
    document.head.append(s);
  })).get(p);
  const waiting = (view, ...a) => window.FramePageWait ? FramePageWait.reset(view, ...a) : view.replaceChildren();
  /** Scripts d'un écran (help, roadmap, settings), chargés une fois. */
  async function need(k) {
    for (const p of LAZY[k]) await script(p);
  }
  /** SOG-0267 : un écran qui ne se charge pas (un script du cadre ou un module). La carte dit la CAUSE et quoi faire — le lanceur de ce poste ne répond plus (la page n'est plus servie : adresse demandée sans réponse
   *  alors que la page vient d'une adresse locale), ou le réseau manque, ou une autre erreur dite telle quelle —, garde le diagnostic (écran, adresse demandée, réponse reçue, état du lanceur, erreur) derrière « Copier le
   *  diagnostic », et charge l'écran de lui-même au retour (toutes les 5 s tant que la carte est là et que l'adresse n'a pas changé, et à l'événement frame-launcher). */
  const failedModules = new Set(); // les modules dont l'import a échoué (redemandés sous une adresse neuve)
  const metaFailed =
    new Set(); // SOG-0732 : ceux dont la meta.js a échoué au démarrage : le navigateur garde l'échec, module.js l'importe, ni rejeu ni minuterie, « Recharger la page »
  /** Importe le module d'un écran (SOG-0631) : un import qui échoue (liaison faible : « Failed to fetch dynamically imported module », une fois sur ~190 ouvertures mesuré) est rejoué UNE fois, avant que l'écran
   *  ne dise « impossible à charger » ; le navigateur garde l'échec pour la MÊME adresse, le second essai en prend une neuve (?retry=) ; le premier raté est consigné (console), jamais en silence ; deux échecs : l'erreur
   *  du second remonte à l'appelant (la phrase d'aujourd'hui). Un module dont un chargement antérieur a déjà échoué est demandé d'emblée sous une adresse neuve (SOG-0267). */
  async function importModule(id) {
    const href = new URL(`modules/${id}/module.js`, ROOT).href,
      fresh = () => `${href}?retry=${Date.now()}`;
    try {
      return await import(failedModules.has(id) ? fresh() : href);
    } catch (e) {
      if (metaFailed.has(id)) throw e; // pas de rejeu : voir metaFailed
      console.warn(`module ${id}: import failed, tried again once`, e);
      failedModules.add(id);
      return import(fresh());
    }
  }
  /** SOG-0892 : l'attente d'un module a une borne ; passée, la carte de SOG-0267 prend la vue et la réponse tardive n'écrit plus rien (navSeq a changé). */
  const giveUp = (id, view, k = id === 'device' ? 'settings' : id) => void navSeq++ || loadFailed(view, k, new Error('timeout'), new URL(
    LAZY[k] ? `frame/${LAZY[k][0]}` : `modules/${k}/module.js`, ROOT).href);
  async function loadFailed(box, id, e, href) {
    const at = location.hash;
    let answer = '';
    try {
      const r = await FramePageWait.probe(href);
      // le service worker répond 503 + x-sog-offline quand il n'a pas de copie et que le réseau ne répond pas : c'est « pas de réponse »
      answer = r.headers.get('x-sog-offline') ? 'no answer (the network does not answer and no copy is kept)' : `HTTP ${r.status}`;
    } catch (x) {
      answer = `no answer (${x?.message || x})`;
    }
    const noAnswer = answer.startsWith('no answer'),
      local = ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname),
      down = noAnswer && (local || launcherState() === 'down'),
      metaDown = metaFailed.has(id),
      bl = noAnswer ? null : await FramePageWait.blame(href, t).catch(() =>
        null), // SOG-0900 : le fichier qui échoue vraiment (le navigateur ne nomme que le module de tête)
      msg = metaDown ? t(T.loadMetaDown).replace('{m}', id) : down ? relaunch.loadDown(id, launcherStopped()) : noAnswer && navigator
      .onLine === false ? t(T.loadOffline, {
        m: id
      }) : t(T.loadErr, {
        m: id,
        e: String(e?.message || e).replaceAll(location.origin, '').replace(/\?retry=\d+/, '') // le chemin seul
      }),
      diag = Object.entries({
        screen: id,
        requested: href,
        answer,
        error: e?.message || e,
        ...(bl ? {
          files: bl.diag
        } : {}),
        launcher: launcherState(),
        page: `${location.origin}${location.pathname}${at.split('?')[0]}`, // la route seule : ce qui suit « ? » peut porter les jetons du retour d'IVAO (SOG-0986 C1)
        online: navigator.onLine,
        at: new Date().toISOString()
      }).map(([k, v]) => `${k}: ${v}`).join('\n');
    if (!box.isConnected || location.hash !== at) return;
    box.innerHTML = `<div class="f-card" role="alert" data-loadfail="${metaDown ? 'reload' : down ? 'launcher' : noAnswer ? 'offline' : 'error'}"><p>${esc(msg)}</p>${bl?.line ? `<p class="f-muted" data-dep>${esc(bl.line)}</p>` : ''}<details><summary>${esc(t(T.loadDetails))}</summary><pre>${esc(diag)}</pre></details>
      <p class="f-row">${metaDown ? `<button type="button" data-reload>${esc(t(T.loadReload))}</button>` : `<button type="button" data-retry>${esc(t(T.need.retry))}</button>`} <button type="button" data-copy>${esc(t(T.loadCopy))}</button></p></div>`;
    if (metaDown) box.querySelector('[data-reload]').onclick = () => reloadApp('reload: meta.js');
    const retry = () => {
      clearInterval(timer);
      window.removeEventListener('frame-launcher', onLauncher);
      if (box.isConnected && location.hash === at) route();
    };
    const onLauncher = ev => ev.detail?.state === 'up' && retry();
    const timer = metaDown ? 0 : setInterval(async () => {
      if (!box.isConnected || location.hash !== at) {
        clearInterval(timer);
        window.removeEventListener('frame-launcher', onLauncher);
        return;
      }
      if (!launcherHere)
        void recheckLauncher(); // SOG-0900 : la détection du démarrage a échoué (lanceur occupé) et « sans lanceur » restait pour la vie de la page : sa réponse relance l'écran (frame-launcher)
      try {
        const r = await FramePageWait.probe(href);
        if (r.ok) retry();
      } catch {
        /* toujours rien : on reste sur la carte */
      }
    }, 5000);
    if (!metaDown) window.addEventListener('frame-launcher', onLauncher);
    if (!metaDown) box.querySelector('[data-retry]').onclick = retry;
    box.querySelector('[data-copy]').onclick = async () => {
      // SOG-0468 (1) : la copie de frame/lib/clipboard.js (presse-papiers, puis execCommand, puis le diagnostic montré sélectionné dans un champ de la carte) et le dit : « copié »
      // seulement si c'est copié, sinon « copiez-le à la main » (la carte disait « copié » même quand les deux chemins échouaient)
      const card = box.querySelector('[data-loadfail]'),
        field = card?.querySelector('textarea[data-diagbox]') || card?.appendChild(Object.assign(document.createElement(
          'textarea'), {
          readOnly: true,
          hidden: true,
          rows: 9
        }));
      if (field && !field.hasAttribute('data-diagbox')) {
        field.dataset.diagbox = '';
        field.style.cssText =
          'width:100%;box-sizing:border-box;margin-top:6px;font:inherit'; // caché (hidden) tant que la copie réussit
      }
      const say = {
        ok: t(T.loadCopied),
        manual: t(T.loadCopyManual),
        box: field || null
      };
      try {
        await (await import(new URL('frame/lib/clipboard.js', ROOT).href)).copyAndTell({
          notify
        }, diag, say);
      } catch {
        // la bibliothèque n'a pas pu être chargée (hors ligne, pas encore gardée) : le même ordre ici
        let ok = false;
        try {
          await navigator.clipboard.writeText(diag);
          ok = true;
        } catch {
          const ta = document.createElement('textarea');
          ta.value = diag;
          ta.style.cssText = 'position:fixed;opacity:0';
          document.body.append(ta);
          ta.select();
          try {
            ok = document.execCommand('copy');
          } catch {
            ok = false;
          }
          ta.remove();
        }
        if (!ok && field) {
          field.value = diag;
          field.hidden = false;
          field.focus({
            preventScroll: true
          });
          field.select();
        }
        notify(ok ? say.ok : say.manual, ok ? 'ok' : 'warn');
      }
    };
  }
  /** Écran d'aide ou de feuille de route : ses scripts d'abord ; rien si l'adresse a changé entre-temps. */
  async function showDoc(id, box, query) {
    const tok = navSeq,
      at = location.hash;
    waiting(box, id, t, () => giveUp(id,
      box)); // SOG-0893 : jamais de vue vide — le titre, « Chargement… », la borne (route ou superposition)
    try {
      await need(id);
    } catch (e) {
      return loadFailed(box, id, e, new URL(`frame/${LAZY[id].find(p => p.split('?')[0] === e.message) || LAZY[id][0]}`, ROOT).href);
    }
    if (tok !== navSeq || location.hash !== at || !box.isConnected) return;
    return id === 'help' ? SogHelp.screen(box, helpCtx(), query) : id === 'recette' ? SogRecette.screen(box, helpCtx()) : id ===
      'signaler' ? SogSignaler.screen(box, helpCtx(), query) : SogRoadmap
      .screen(box, helpCtx(), query); // SOG-0410 : #signaler?sig=SIG-… (la fiche d'un signalement), #roadmap?fiche=SOG-nnnn (une fiche)
  }
  /** Aide en page d'un module monté : panneau replié « Comment s'en servir » tiré de son chapitre (frame/help) ; chargé après le module, jamais avant, et posé SOUS lui : rien ne glisse
   *  après le premier dessin du module, une tape juste après l'ouverture tombe où le pilote la voit (Simplification, 30 oct. 2026) ; le « ? » de l'en-tête reste l'accès direct.
   *  Plus de carte d'accueil des tutoriels (21 déc. 2026) : le premier démarrage est le tutoriel de frame/help/tutorial_start.js. */
  function moduleHelp(entry, meta, el, view, again = false) {
    if (meta.fixed === true) return; // vue fixe sans défilement : pas de panneau replié (le ? ouvre le chapitre)
    need('help').then(() => {
      if (!el.isConnected) return;
      if (meta.help !== false && !(again && view.querySelector(`[data-help="${entry.id}"]`))) SogHelp.panel(entry.id, helpCtx()).then(p => p && el
        .isConnected && !(again && view.querySelector(`[data-help="${entry.id}"]`)) && el.after(p)).catch(e => console.warn('help', e));
    }).catch(e => console.warn('help', e));
  }
  /** Fichiers de l'aide dans la langue de l'appli (manuel, tutoriels), gardés dès l'installation. */
  async function helpFiles() {
    try {
      await need('help');
      return (SogHelp.files?.(lang(), helpCtx()) || []).map(p => new URL(`frame/help/${p}`, ROOT).href);
    } catch {
      return [];
    }
  }

  // ---------------------------------------------------------------- navigation
  const ROUTES = {
    conflicts: renderConflicts,
    settings: renderSettings,
    device: renderSettings
  };
  for (const s of APP.screens) ROUTES[s.id] = view => renderScreen(s, view); // écrans de service
  /** Adresse : { id (avant « ? »), query (la suite, en objet gelé : #report?from=flightlog → { from: 'flightlog' }) }. */
  function parseHash() {
    const h = location.hash.slice(1),
      i = h.indexOf('?');
    let id = i < 0 ? h : h.slice(0, i);
    try {
      id = decodeURIComponent(id);
    } catch {
      /* adresse mal formée : prise telle quelle */
    }
    return {
      id,
      query: Object.freeze(Object.fromEntries(new URLSearchParams(i < 0 ? '' : h.slice(i + 1))))
    };
  }
  // niveau de chaque module (meta.level, 1 par défaut), relevé au démarrage en important les meta.js (jamais les module.js : SOG-0728)
  const moduleLevel = {},
    moduleFixed = {}; // meta.fixed de chaque module (vue pleine hauteur sans défilement de page), relevé avec le niveau
  let levelsP = null; // relevé des niveaux en cours (readLevels)
  let menuKey = '',
    menuActive = '',
    menuScreen = '',
    menuView = ''; // la vue demandée par l'adresse (?view=…) : sépare deux entrées d'un même module (Missions, Registre)
  /** Le module affiché change de vue (Missions › Registre) : adresse et rail suivent (SOG-0338). */
  function setModuleView(id, name) {
    const v = typeof name === 'string' && /^[a-z]{1,16}$/.test(name) ? name : '',
      cur = parseHash();
    if (current?.id !== id || over || cur.id !== id || (cur.query.view || '') === v) return false;
    const q = new URLSearchParams(location.hash.split('?')[1] || '');
    v ? q.set('view', v) : q.delete('view');
    const qs = q.toString();
    history.pushState(history.state, '', `#${id}${qs ? `?${qs}` : ''}`); // sans hashchange : le module reste monté ; le retour revient à la vue d'avant
    if (lastScreen?.id === id) lastScreen.hash = location
      .hash; // comme consumeQuery et les volets : l'écran du cadre ouvert par-dessus (Réglages) rend la vue d'ICI au Retour, le module n'est pas remonté
    menuView = v;
    renderMenu(id, menuScreen);
    return true;
  }
  /** Modules du menu au niveau de l'appareil (meta.level ≤ niveau) ; un module au niveau encore inconnu est montré. */
  const visibleModules = () => APP.modules.filter(m => FrameEntryLevel.of(m, moduleLevel) <= level);
  /** Niveau, vue fixe et titre de chaque module (SOG-0728 : lus dans `meta.js`, jamais `module.js`, importé à l'ouverture seulement), puis menu et barre
   *  redessinés ; meta illisible : niveau 1. `writes` : la règle de fusion est connue sans monter le module (SOG-0443 : écriture en attente après un rechargement). */
  async function readLevels() {
    await Promise.all(APP.modules.map(async m => {
      try {
        const meta = await import(new URL(`modules/${m.id}/meta.js`, ROOT).href).then(x => x.meta || {}, e => Promise.reject(metaFailed.add(m
          .id) && e));
        FD.declareRules(meta.writes);
        // meta.levels.views : le niveau de chaque entrée du menu (lib/entry_level.js)
        moduleLevel[m.id] = FrameEntryLevel.note(m.id, levelFrom(meta.level ?? 1), meta.levels);
        moduleFixed[m.id] = meta.fixed === true;
        if (Array.isArray(meta.title)) moduleTitle[m.id] = meta.title;
      } catch {
        moduleLevel[m.id] = 1;
      }
    }));
    renderMenu();
    paintFixed(current?.id || ''); // le module déjà affiché peut se révéler fixe maintenant
    paintName(); // ... ou avoir un titre
  }
  // SOG-0617, SOG-0630 : le veilleur de module — ce qu'un module surveille HORS de son écran (les tiroirs d'une mission pendant un vol). Il se déclare dans la TABLE des applis de ce fichier, sur l'entrée du module
  // (`watch: 'watch.js'`), le SEUL endroit (SOG-0728 : `meta.watch` est retiré, « le veilleur des missions vit dans la table APPS ») : la table est déjà lue, AUCUN import de module.js pour le savoir (SOG-0630 : 75 à 159 fichiers
  // de plus par page). Le cadre importe SON FICHIER (un seul, de son dossier) UNE fois par page, dans TOUTES les applis, puis appelle `start(ctx)`. Le fichier peut exporter `meta` ({ reads, writes, launcher }) : les préfixes de
  // données de son ctx, celui d'un module à vie de PAGE (jamais coupé par un démontage), plus `go(adresse)` (un module ou un écran de CETTE appli ; faux sinon) et `has(id)` (ce module est-il rangé dans cette appli ?).
  // Un `start` qui échoue est dit dans la console et ne gêne ni les autres veilleurs ni la page.
  const watchersStarted = new Set(),
    pageLife = new AbortController().signal,
    WATCH_FILE = /^[\w-]+\.js$/;

  function startWatcher(m, file) {
    if (watchersStarted.has(m.id) || typeof file !== 'string' || !WATCH_FILE.test(file)) return;
    watchersStarted.add(m.id);
    (async () => {
      try {
        const mod = await import(new URL(`modules/${m.id}/${file}`, ROOT).href),
          meta = mod.meta && typeof mod.meta === 'object' ? mod.meta : {},
          base = ctxFor(m, meta, Object.freeze({}), null, false, pageLife);
        await mod.start?.(Object.freeze(Object.create(base, {
          go: {
            value: hash => {
              const h = String(hash ?? ''),
                target = /^#[\w-]+(\?[\w=&%.+-]*)?$/.test(h) ? h.slice(1).split('?')[0] : '';
              if (!target || !(isModule(target) || SCREENS.includes(target))) return false;
              location.hash = h;
              return true;
            }
          },
          has: {
            value: id => isModule(String(id ?? ''))
          }
        })));
      } catch (e) {
        console.warn(`watch ${m.id}`, e);
      }
    })();
  }
  /** Les veilleurs déclarés dans la table des applis (toutes les applis), sans importer un seul module.js. */
  function startWatchers() {
    for (const app of Object.values(APPS))
      for (const m of app.modules || []) startWatcher(m, m.watch);
  }
  /** Menu des verbes du niveau de l'appareil (redessiné seulement quand la liste change), entrée courante marquée ; la
   *  barre d'onglets suit (screen : l'écran du cadre affiché, ou rien). */
  function renderMenu(active = menuActive, screen = menuScreen) {
    menuActive = active;
    menuScreen = screen;
    renderTabs(tabFor(active, screen));
    const ul = $('fMenu'),
      list = visibleModules(),
      links = (APP.links || []).filter(l => (l.level ?? 1) <= level && (!l.launcher || (launcherHere && !launcherHere.lan))),
      key = lang() + list.map(m => m.id).join(',') + '|' + links.map(l => l.id).join(',') + (level >= LEGACY.level ? '|legacy' : '');
    if (key !== menuKey || !ul.children.length) {
      menuKey = key;
      // liens de l'application (écran du cadre « #… » ou page de la suite, dans le même onglet) après ses modules
      ul.innerHTML = list.map(m => `<li><a href="#${esc(m.id)}${m.query ? `?${esc(m.query)}` : ''}" data-id="${esc(m.id)}" data-menu-view="${esc(new URLSearchParams(m.query || '').get('view') || '')}" data-landmark="${esc(m.id)}" title="${esc(t(m.label))}">${icon(m.icon)}<span class="f-nav-lab">${esc(t(m.label))}</span></a></li>`).join('') +
        links.map(l => `<li><a href="${esc(l.href.startsWith('#') ? l.href : new URL(l.href, location.href).href)}" data-link="${esc(l.id)}"${l.module ? ` data-id="${esc(l.module)}" data-menu-view="${esc(l.view)}"` : ''} data-landmark="settings" title="${esc(t(l.label))}">${icon(l.icon)}<span class="f-nav-lab">${esc(t(l.label))}</span></a></li>`).join('') +
        // les pages de la V2 : au niveau Complet, la dernière entrée, séparée par un filet, teinte atténuée (frame.css .f-legacy)
        (level < LEGACY.level ? '' : `<li class="f-legacy"><a href="#legacy" data-link="legacy" data-landmark="settings" title="${esc(t(LEGACY.label))}">${icon('file')}<span class="f-nav-lab">${esc(t(LEGACY.label))}</span></a></li>`);
    }
    // une seule entrée marquée, comme dans la barre : le lien de l'écran du cadre ouvert (Administration, Aide), ou le module
    const scr = shownScreen(active, screen) ? screenBase(screen) : '',
      // un lien qui nomme une carte (« #settings?card=admin ») n'est marqué que sur cette carte : l'écran des Réglages ouvert par l'engrenage n'est pas « Administration » (SOG-0320)
      curCard = new URLSearchParams(location.hash.split('?')[1] || '').get('card') || '',
      cardOk = a => {
        const want = new URLSearchParams((a.getAttribute('href') || '').split('?')[1] || '').get('card');
        return !want || want === curCard;
      };
    for (const a of ul.querySelectorAll('a')) {
      // deux entrées d'un même module (une vue de lui : Missions et Registre) : la vue de l'adresse départage ; un module à une seule entrée n'a pas besoin de vue
      const twins = !scr && a.dataset.id && ul.querySelectorAll(`a[data-id="${CSS.escape(a.dataset.id)}"]`).length > 1,
        on = scr ? !!a.dataset.link && (a.getAttribute('href') || '').replace(/^#/, '').split('?')[0] === scr && cardOk(a) : a.dataset
        .id === active &&
        (!twins || (a.dataset.menuView || '') === menuView);
      if ((a.getAttribute('aria-current') === 'page') !== on) on ? a.setAttribute('aria-current', 'page') : a.removeAttribute(
        'aria-current');
    }
  }
  // ---------------------------------------------------------------- barre d'onglets du téléphone (APP.tabs)
  // un onglet = un groupe de modules ou un écran du cadre ; choisi tant qu'un module de son groupe est affiché ; le toucher ouvre le dernier module du groupe montré dans
  // cette session, sinon le premier. Dessinée toujours, masquée par la feuille de style au-dessus de 760 px (la colonne des verbes la remplace sur un écran).
  const lastInTab = {}; // onglet → dernier module du groupe affiché
  let tabsKey = '';
  /** Onglet qui groupe le module id (même non inscrit : atmosphere avant son module), sinon null. */
  const tabOf = id => APP.tabs.find(tb => tb.modules?.includes(id)) || null;
  /** Modules inscrits d'un onglet (un id inconnu est ignoré sans bruit) et, parmi eux, ceux du niveau de l'appareil. */
  const tabModules = tb => (tb.modules || []).filter(id => APP.modules.some(m => m.id === id));
  const tabVisible = tb => tabModules(tb).filter(id => FrameEntryLevel.first(id, APP.modules, moduleLevel, level));
  /** Écran du cadre tel que la barre le nomme : l'appareil est l'écran des Réglages, la feuille de route s'ouvre de l'aide. */
  const screenBase = id => id === 'device' ? 'settings' : id === 'roadmap' || id === 'recette' || id === 'signaler' ? 'help' : id;
  /** Écran du cadre affiché ('' : un module) : celui qui couvre le module, ou celui routé seul (aide ouverte par son adresse,
   *  avant tout module : renderMenu('help', 'help')). */
  const shownScreen = (moduleId, screenId) => screenId && (screenId !== moduleId || !APP.modules.some(m => m.id === moduleId)) ?
    screenId : '';
  /** Onglet de la barre qui mène à cet écran du cadre (screen: 'settings?card=admin' → settings), sinon null. */
  const tabOfScreen = id => APP.tabs.find(tb => tb.screen && tb.screen.split('?')[0] === screenBase(id)) || null;
  /** Onglet marqué : un seul, celui de ce qui est affiché (Simplification, 31 oct. 2026) — sur un écran du cadre (aide,
   *  réglages), l'onglet qui y mène si une barre en a un, sinon aucun (son bouton est le « ? » ou le ⚙ de l'en-tête),
   *  jamais celui du dernier module visité ; sinon celui du module affiché ('' si aucun). */
  const tabFor = (moduleId, screenId) => {
    const s = shownScreen(moduleId, screenId);
    return s ? tabOfScreen(s)?.id || '' : tabOf(moduleId)?.id || '';
  };
  /** Rangées du popover d'un onglet : ses modules visibles à ce niveau, chacun suivi de ses vues (tb.views), dans l'ordre :
   *  { module, view (id de la vue, absent pour le module), hash, label, icon }. */
  const tabRows = tb => tabVisible(tb).flatMap(id => {
    const m = FrameEntryLevel.first(id, APP.modules, moduleLevel, level);
    return [{
      module: id,
      hash: `#${id}${m.query ? `?${m.query}` : ''}`,
      label: m.label,
      icon: m.icon
    }, ...(tb.views || []).filter(v => v.module === id).map(v => ({
      module: id,
      view: v.id,
      hash: `#${id}?${v.query}`,
      label: v.label,
      icon: v.icon
    }))];
  });
  /** Rangée affichée en ce moment : la vue dont la requête est celle de l'adresse, sinon le module (mesuré sur l'adresse :
   *  le module qui change de vue par un bouton à lui, sans l'inscrire dans l'adresse, n'est pas suivi). */
  function currentRow(tb, rows) {
    const q = parseHash().query,
      mine = rows.filter(r => r.module === current?.id),
      view = mine.find(r => r.view && [...new URLSearchParams(r.hash.split('?')[1])].every(([k, v]) => q[k] === v));
    return view || mine.find(r => !r.view) || null;
  }
  /** Adresse d'un onglet : son écran, ou le dernier module du groupe montré, sinon le premier à ce niveau. */
  function tabTarget(tb) {
    if (tb.screen) return `#${tb.screen}`;
    const vis = tabVisible(tb);
    const id = vis.includes(lastInTab[tb.id]) ? lastInTab[tb.id] : vis[0] || '',
      // une entrée qui ouvre son module à une vue (SOG-0231), la première permise à ce niveau
      q = FrameEntryLevel.first(id, APP.modules, moduleLevel, level)?.query;
    return `#${id}${q ? `?${q}` : ''}`;
  }
  /** Barre des onglets du niveau de l'appareil (redessinée seulement quand la liste ou la langue change), adresses et onglet
   *  choisi mis à jour seulement s'ils changent. */
  function renderTabs(active) {
    const nav = $('fTabs'),
      list = APP.tabs.filter(tb => tb.screen || tabVisible(tb).length),
      key = lang() + list.map(tb => tb.id + FrameEntryLevel.name(tb, t, APP.modules, moduleLevel, level)).join(',');
    if (key !== tabsKey || !nav.children.length) {
      tabsKey = key;
      closeTabPop();
      // data-landmark : la couleur repère du premier module du groupe (design metro) ; l'icône pleine remplace le trait
      // sur l'onglet choisi (la feuille de style montre l'une ou l'autre : la forme change, pas seulement la couleur)
      nav.setAttribute('aria-label', t(T.tabsNav));
      // aria-label et title : le nom de la case quand le libellé est caché (le rail du paysage n'a que des icônes)
      nav.innerHTML = `<ul>${list.map(tb => `<li><a data-tab="${esc(tb.id)}" aria-label="${esc(FrameEntryLevel.name(tb, t, APP.modules, moduleLevel, level))}" title="${esc(FrameEntryLevel.name(tb, t, APP.modules, moduleLevel, level))}" data-landmark="${esc(tb.screen ? 'settings' : tabModules(tb)[0] || tb.modules[0])}"><span class="f-tab-ico">${icon(tb.icon)}${Icons?.svg(tb.icon, { filled: true }) || ''}</span><span class="f-tab-lbl">${esc(FrameEntryLevel.name(tb, t, APP.modules, moduleLevel, level))}</span></a></li>`).join('')}</ul>`;
    }
    for (const a of nav.querySelectorAll('a')) {
      const tb = APP.tabs.find(x => x.id === a.dataset.tab),
        href = tabTarget(tb),
        on = a.dataset.tab === active;
      if (a.getAttribute('href') !== href) a.setAttribute('href', href);
      if ((a.getAttribute('aria-current') === 'page') !== on) on ? a.setAttribute('aria-current', 'page') : a.removeAttribute(
        'aria-current');
      // un groupe de deux rangées ou plus (modules, vues) : son onglet choisi, touché de nouveau, ouvre la liste (popover)
      const group = !!tb.modules && tabRows(tb).length > 1;
      if (a.hasAttribute('aria-haspopup') !== group) group ? a.setAttribute('aria-haspopup', 'true') : a.removeAttribute('aria-haspopup');
    }
  }
  // ---------------------------------------------------------------- second toucher sur l'onglet choisi : les modules du groupe
  // pas de rangée de sous-onglets : un deuxième toucher sur l'onglet déjà choisi ouvre, au-dessus de lui, un popover qui liste les modules du groupe et leurs vues (verbe
  // et icône, le courant marqué : « Carburant · Fiches ») ; un toucher en choisit un, un toucher à côté, Échap, un défilement ou un changement d'adresse le ferment.
  // Seulement pour un groupe de deux rangées ou plus au niveau de l'appareil ; sur un onglet qui n'en a qu'une, le deuxième toucher ne fait rien.
  let tabPop = null; // { el, tab, off }
  /** Ferme le popover du groupe (focus rendu à l'onglet si focusBack). */
  function closeTabPop(focusBack = false) {
    if (!tabPop) return;
    const {
      el,
      tab,
      off
    } = tabPop;
    tabPop = null;
    off.abort();
    el.remove();
    tab.removeAttribute('aria-expanded');
    if (focusBack) tab.focus({
      preventScroll: true
    });
  }
  /** Ouvre (ou ferme, s'il l'est) le popover du groupe tb au-dessus de son onglet a. */
  function toggleTabPop(a, tb) {
    if (tabPop) return closeTabPop();
    const rows = tabRows(tb),
      now = currentRow(tb, rows);
    if (rows.length < 2) return;
    const el = document.createElement('div');
    el.className = 'f-tabpop';
    el.setAttribute('role', 'group');
    el.setAttribute('aria-label', t(tb.label));
    // data-id : le module ; data-view : la vue (absent pour le module lui-même)
    el.innerHTML = rows.map(r => `<button type="button" class="f-tabpop-row" data-id="${esc(r.module)}"${r.view ? ` data-view="${esc(r.view)}"` : ''}${r === now ? ' aria-current="page"' : ''}>${icon(r.icon)}<span>${esc(t(r.label))}</span></button>`).join('');
    el.style.visibility = 'hidden';
    document.body.append(el);
    // au-dessus de l'onglet, centré sur son icône, sans sortir de la fenêtre ; la pointe garde l'aplomb de l'onglet
    const r = (a.querySelector('.f-tab-ico') || a).getBoundingClientRect(),
      bar = $('fTabs').getBoundingClientRect(),
      w = el.offsetWidth,
      h = el.offsetHeight,
      cx = r.left + r.width / 2;
    if (document.documentElement.classList.contains('f-land')) {
      // paysage : la barre est un rail à gauche ; le popover s'ouvre à sa droite, sa première ligne face à l'icône (sans sortir de
      // la fenêtre), la pointe (--f-pop-caret : sa position verticale dans le popover) à gauche, face à l'icône
      const cy = r.top + r.height / 2,
        y = Math.min(Math.max(cy - 26, 8), document.documentElement.clientHeight - h - 8);
      el.style.left = `${Math.round(bar.right + 10)}px`;
      el.style.top = `${Math.round(y)}px`;
      el.style.setProperty('--f-pop-caret', `${Math.round(cy - y)}px`);
    } else {
      const x = Math.min(Math.max(cx - w / 2, 8), document.documentElement.clientWidth - w - 8);
      el.style.left = `${Math.round(x)}px`;
      el.style.top = `${Math.round(bar.top - h - 10)}px`;
      el.style.setProperty('--f-pop-caret', `${Math.round(cx - x)}px`);
    }
    el.style.visibility = '';
    const off = new AbortController(),
      opt = {
        signal: off.signal
      };
    tabPop = {
      el,
      tab: a,
      off
    };
    a.setAttribute('aria-expanded', 'true');
    // un toucher ailleurs (l'onglet lui-même bascule par son propre clic), un défilement, un changement d'adresse ou de taille
    document.addEventListener('pointerdown', e => {
      if (!el.contains(e.target) && !a.contains(e.target)) closeTabPop();
    }, {
      ...opt,
      capture: true
    });
    window.addEventListener('scroll', e => {
      if (!(e.target instanceof Node && el.contains(e.target))) closeTabPop();
    }, {
      ...opt,
      capture: true,
      passive: true
    });
    window.addEventListener('hashchange', () => closeTabPop(), opt);
    window.addEventListener('resize', () => closeTabPop(), opt);
    el.addEventListener('click', e => {
      const btn = e.target.closest('[data-id]'),
        row = btn && rows.find(r => r.module === btn.dataset.id && (r.view || '') === (btn.dataset.view || ''));
      if (!row) return;
      closeTabPop();
      if (row !== now) {
        viaMenu = true; // un choix de module ou de vue, pas un passage : pas de « ← »
        location.hash = row.hash;
      }
    }, opt);
    el.querySelector('[aria-current]')?.focus({
      preventScroll: true
    });
  }
  // sélecteur d'application (frame/SPEC.md § 3.1) : le nom de l'en-tête ouvre, sous lui, la liste des applications du cadre ;
  // le même popover que celui des onglets (tabPop : un toucher à côté, Échap, un défilement, une adresse ou une taille le ferment)
  /** Adresse d'une application : ?app=<id> (aucun pour Pilote, les autres clés gardées) et l'ancre de son premier module. */
  function appHref(app) {
    const q = new URLSearchParams(location.search);
    if (app.id === 'pilot') q.delete('app');
    else q.set('app', app.id);
    const s = q.toString();
    return `${location.pathname}${s ? `?${s}` : ''}#${app.modules[0]?.id || ''}`;
  }
  /** Ouvre (ou ferme, s'il l'est) la liste des applications sous le bouton du nom. */
  function toggleAppPop() {
    if (tabPop) return closeTabPop();
    const a = $('fApp'),
      apps = Object.values(APPS);
    const el = document.createElement('div');
    el.className = 'f-tabpop f-down';
    el.setAttribute('role', 'group');
    el.setAttribute('aria-label', t(T.appSwitch));
    el.innerHTML = apps.map(p => {
        const cur = p === APP,
          off = !cur && (p.level || 1) > deviceLevel,
          need = off ? `<small>${esc(t(T.appNeeds, { l: t(T.levelNames[(p.level || 1) - 1]) }))}</small>` : '';
        return `<button type="button" class="f-tabpop-row" data-app="${esc(p.id)}"${cur ? ' aria-current="page"' : ''}${off ? ' disabled' : ''}><span class="f-app-ico${p.id === 'company' && appLogoUrl() ? ' f-has-logo' : ''}" style="color:${esc(p.tint || 'currentColor')}">${appIconHtml(p)}</span><span>${esc(t(p.name))}${p.id === 'company' && airline.name ? `<small>${esc(airline.name)}</small>` : ''}${need}</span></button>`;
      }).join('') +
      // au téléphone, où la colonne n'est pas affichée, les pages de la V2 sont la dernière ligne de ce menu (SOG-0166)
      (level < LEGACY.level ? '' : `<button type="button" class="f-tabpop-row f-legacy" data-legacy>${icon('file')}<span>${esc(t(LEGACY.label))}</span></button>`);
    openPop(a, $('fAppIco') || a, el, e => {
      if (e.target.closest('[data-legacy]')) {
        closeTabPop();
        return void(location.hash = '#legacy');
      }
      const p = APPS[e.target.closest('[data-app]:not([disabled])')?.dataset.app];
      if (!p) return;
      closeTabPop();
      if (p !== APP) selfNavigate(`app: ${p.id}`, () => location.replace(appHref(p)));
    });
  }
  /** La liste des compagnies, ouverte par la puce de l'en-tête (SOG-0213) : des boutons radio (sept au plus, « Personnel » en dernier), le nom et le genre ; un appui change la compagnie de
   *  l'appareil, ferme la liste et laisse l'écran où il est (l'événement frame-data-airline remet la compagnie, la puce et les écrans à jour) ; rien n'est ajouté au sélecteur d'application. */
  async function toggleCoPop() {
    if (tabPop) return closeTabPop();
    const a = $('fCo'),
      cos = await airlineChoices(); // lues avant de dessiner : la liste ne bouge pas ensuite
    if (tabPop || !cos.length) return; // un second appui pendant la lecture
    const el = document.createElement('div');
    el.className = 'f-tabpop f-down';
    el.setAttribute('role', 'radiogroup');
    el.setAttribute('aria-label', t(T.co.title));
    el.innerHTML = `<p class="f-hco-title">${esc(t(T.co.title))}</p>` + cos.map(c => `<button type="button" role="radio" aria-checked="${c.current}" class="f-tabpop-row f-hco-row" data-co="${esc(c.code)}"><span class="f-hco-dot" aria-hidden="true"></span><span>${esc(KM ? KM.airlineText(c, lang()) : c.name)}<small>${esc(coCode(c.code))}</small></span></button>`).join('');
    openPop(a, a, el, e => {
      const co = e.target.closest('[data-co]');
      if (!co) return;
      closeTabPop(true);
      if (co.getAttribute('aria-checked') !== 'true') void FD.setAirline(co.dataset.co);
    });
  }
  /** Pose une liste sous son bouton `a` (la pointe face à `caretEl`) et la rend vivante : fermée par un appui ailleurs, un défilement, un changement d'adresse ou de taille ; onClick : ses lignes. */
  function openPop(a, caretEl, el, onClick) {
    el.style.visibility = 'hidden';
    document.body.append(el);
    // sous le bouton, à gauche de la fenêtre au plus près, la pointe (--f-pop-caret) face à l'icône
    const r = caretEl.getBoundingClientRect(),
      w = el.offsetWidth,
      cx = r.left + r.width / 2,
      x = Math.min(Math.max(cx - 24, 8), document.documentElement.clientWidth - w - 8);
    el.style.left = `${Math.round(x)}px`;
    el.style.top = `${Math.round(a.getBoundingClientRect().bottom + 10)}px`;
    el.style.setProperty('--f-pop-caret', `${Math.round(cx - x)}px`);
    el.style.visibility = '';
    const off = new AbortController(),
      opt = {
        signal: off.signal
      };
    tabPop = {
      el,
      tab: a,
      off
    };
    a.setAttribute('aria-expanded', 'true');
    document.addEventListener('pointerdown', e => {
      if (!el.contains(e.target) && !a.contains(e.target)) closeTabPop();
    }, {
      ...opt,
      capture: true
    });
    window.addEventListener('scroll', e => {
      if (!(e.target instanceof Node && el.contains(e.target))) closeTabPop();
    }, {
      ...opt,
      capture: true,
      passive: true
    });
    window.addEventListener('hashchange', () => closeTabPop(), opt);
    window.addEventListener('resize', () => closeTabPop(), opt);
    el.addEventListener('click', onClick, opt);
    el.querySelector('[aria-current],[aria-checked="true"]')?.focus({
      preventScroll: true
    });
  }
  // écrans déplacés : l'ancienne adresse mène à la nouvelle (#relay-devices → #devices, un seul écran d'appareils, R-C2)
  const MOVED = Object.freeze({
    'relay-devices': 'devices'
  });
  let current = null, // { id, mod }
    navSeq = 0; // jeton de navigation : le dernier changement d'adresse gagne
  // SOG-0458 — la sortie gardée : un module dit « j'ai des changements non enregistrés » (ctx.unsaved) ; le cadre pose SA question avant de le
  // démonter (menu, « Retour », précédent du navigateur : tout passe par route()), et le navigateur avertit à la fermeture de l'onglet.
  // Rien n'est demandé quand rien n'a changé ; la déclaration tombe avec le démontage du module (life), il n'y a rien à désarmer.
  const unsavedBy =
    new Map(); // clé du module (id, ou id#pane) → { fn: () => booléen }
  let leaving = false, // la question de sortie est posée : une autre adresse arrivée entre-temps n'en pose pas une seconde
    cameFrom = null, // l'entrée de l'historique que le dernier changement d'adresse a quittée (API Navigation, quand le navigateur l'a)
    restoring =
    null; // l'adresse que le cadre vient de remettre en traversant l'historique : le hashchange qui suit n'est pas une navigation
  /** Vrai quand un module dit avoir des changements non enregistrés (la fonction qu'il a déclarée répond vrai). Une fonction qui jette compte pour « non modifié ». */
  const unsavedEntry = (forLeave = false) => {
    for (const [key, u] of unsavedBy) {
      // SOG-0874 : une page GARDÉE (suspendue, en mémoire) ne perd rien en quittant : la question de sortie ne la concerne pas (la fermeture de l'onglet, elle, la concerne)
      if (forLeave && (kept.has(key) || current?.keep && current.ready && key === current.id)) continue;
      try {
        if (u.fn()) return u;
      } catch (e) {
        console.warn('ctx.unsaved:', e);
      }
    }
    return null;
  };
  const unsavedNow = (forLeave = false) => !!unsavedEntry(forLeave);
  /** Pose la question de sortie. Oui : l'adresse demandée est rejouée sans question. Non : l'adresse d'avant est remise, sans rien démonter — en
   *  traversant l'historique jusqu'à l'entrée quittée (API Navigation : « précédent » refusé rend l'entrée, la pile ne change pas, un second
   *  « précédent » repose la question) ; sans cette API, par replaceState (l'entrée où le navigateur était allé est réécrite). */
  /** La question de sortie, les mots du cadre (SOG-0458) : vraie si l'utilisateur quitte ; aussi donnée aux modules (ctx.askLeave) pour que leur propre « Annuler » dise les mêmes. */
  const leaveQuestion = () => ask(t(T.leave.ask), {
    ok: t(T.leave.ok),
    cancel: t(T.leave.stay)
  });
  async function askLeave() {
    if (leaving) return;
    leaving = true;
    let yes = false;
    try {
      yes = await leaveQuestion();
    } finally {
      leaving = false;
    }
    if (yes) return route(null, true);
    const nav = window.navigation,
      from = cameFrom;
    if (!from?.url) return;
    const back = new URL(from.url).hash;
    if (back === location.hash) return;
    restoring = back; // le hashchange de la traversée n'est pas une navigation : route() le laisse passer
    if (nav?.traverseTo && nav.currentEntry && from.key !== nav.currentEntry.key) {
      try {
        nav.traverseTo(from.key).finished.catch(() => {
          restoring = null;
          history.replaceState(history.state, '', back);
        });
        return;
      } catch {
        /* l'entrée n'existe plus : le repli ci-dessous */
      }
    }
    restoring = null;
    history.replaceState(history.state, '', back);
  }
  // ---------------------------------------------------------------- pages gardées (SOG-0874, cause 4 ; frame/INTEGRATION.md § 6.2)
  // Un module qui le déclare (meta.keepAlive: true, et exporte suspend() et resume()) n'est pas démonté quand on le quitte : sa page est SUSPENDUE (retirée de la vue, gardée en mémoire,
  // l'état intact : plis, champs, brouillons) puis REPRISE au retour, sans remontage. Suspendue, elle ne fait RIEN : les avis du cadre à son adaptateur de données (watch, onStatus) et à
  // ctx.live.watch sont retenus puis remis d'un coup à la reprise ; le reste (minuteurs, écouteurs, requêtes, ctx.live.want) est ce que suspend() arrête. Au plus KEEP_MAX pages gardées
  // (la plus anciennement quittée est démontée pour de bon) ; un changement de réglages (mountSig : identité, langue, niveau, compagnie…) ou une nouvelle version les démonte toutes.
  const kept = new Map(), // id → { c (l'entrée current), nodes, sig, at, scroll }
    KEEP_MAX = matchMedia('(max-width: 760px)').matches ? 2 : 3,
    heldLives = new WeakSet(); // les signaux de vie des pages suspendues : ctx.live.watch ne leur remet rien

  /** Démonte pour de bon une page gardée. */
  function dropKept(key) {
    const k = kept.get(key);
    if (!k) return;
    kept.delete(key);
    unsavedBy.delete(key);
    k.c.life.abort();
    try {
      k.c.mod.unmount?.();
    } catch (e) {
      console.error(e);
    }
    dropOverlays(k.c.el);
    overlays.forEach(o => o.root === k.c.el && o.dispose()); // la couche d'un module fixe gardé (sa racine, pas son hôte)
  }
  /** Suspend la page courante c (gardée) : rien de plus ne tourne de son fait dans le cadre ; sa vue est retirée par l'appelant. */
  function suspendKept(c, nodes, key = c.id) {
    c.ctx.data.hold?.(true);
    heldLives.add(c.life.signal);
    try {
      c.mod.suspend?.();
    } catch (e) {
      console.error(e);
    }
    kept.set(key, {
      c,
      nodes,
      sig: mountSig(),
      at: Date.now(),
      scroll: scrollY
    });
    while (kept.size > KEEP_MAX) dropKept(kept.keys().next().value); // la plus anciennement quittée
  }
  /** Les avis retenus pendant la suspension de c lui sont remis (les chemins changés ; le dernier relevé manqué de ctx.live.watch) ; rend les chemins changés. */
  function releaseKept(c) {
    heldLives.delete(c.life.signal);
    for (const w of [...fixWatchers])
      if (w.life === c.life.signal && w.missed) try {
        const f = w.missed;
        w.missed = null;
        w.fn(f);
      } catch (e) {
        console.warn('live.watch', e);
      }
    return c.ctx.data.hold?.(false) || [];
  }
  /** Reprend une page gardée : sa vue revient, les avis retenus lui sont remis, resume() relit ce qui a changé. Faux quand la reprise a échoué (la page est démontée, le montage ordinaire suit). */
  async function resumeKept(k, entry, h, view, tok) {
    kept.delete(entry.id);
    const c = k.c;
    view.append(...k.nodes);
    for (const o of overlays)
      if (o.root === c.el) o.api.refresh(); // sa couche est revenue avec elle : sa zone est relue
    current = c;
    paintCo();
    lastScreen = {
      id: entry.id,
      hash: location.hash
    };
    const changed = releaseKept(c);
    try {
      await c.mod.resume?.(ctxFor(entry, c.meta, h.query, c.el, false, c.life.signal, c.ctx.overlay), {
        query: h.query,
        changed,
        away: Date.now() - k.at
      });
    } catch (e) {
      console.error(e);
      c.life.abort();
      try {
        c.mod.unmount?.();
      } catch (e2) {
        console.error(e2);
      }
      view.replaceChildren();
      current = null;
      return false;
    }
    if (tok !== navSeq) return true;
    // le panneau « Comment s'en servir » rendu à nouveau si le pilote l'a remis depuis (le lien du chapitre d'aide) : rien de plus s'il est là
    moduleHelp(entry, c.meta, c.el, view, true);
    scrollTo(0, k.scroll);
    paintPaneButton(entry);
    const want = paneWanted(entry, h.query);
    if (want && want !== entry.id && current?.id === entry.id) openPane(entry, want);
    return true;
  }
  const MOUNT_SETTLE_MS =
    16; // SOG-0874 : UNE image : les changements d'adresse d'un même cycle d'affichage sont regroupés (voir route) ; un minuteur, pas requestAnimationFrame (qui ne tourne pas dans un onglet caché)
  /** Affiche l'écran de l'adresse (#module, #module?…, #conflicts, #settings) ; démonte le module précédent. Une seule
   *  navigation à la fois : chaque appel prend un jeton, et une reprise après un await dont le jeton n'est plus le dernier
   *  abandonne sans rien écrire (la vue est déjà vidée par la navigation suivante, qui a démonté le module en cours de montage). */
  async function route(ev, leaveOk = false) {
    if (restoring !== null) { // SOG-0458 : le cadre vient de remettre l'adresse d'avant (refus de quitter) : rien à router
      const was = restoring;
      restoring = null;
      if (location.hash === was) return;
    }
    const first = !routed;
    routed = true;
    routeLog.push({
      t: Date.now(),
      h: location.hash.slice(0, 80)
    });
    if (routeLog.length > 20) routeLog.shift();
    sayUpdate(); // un changement d'écran : la note d'une nouvelle version différée revient (5 min au plus souvent)
    // retour de l'OpenID d'IVAO arrivé sans recharger la page (même document) : jetons rangés, adresse remplacée, puis le routage
    if (location.hash.startsWith('#ivao-return?')) return void takeIvaoReturn().then(route);
    // ancienne adresse d'un écran gardée en renvoi (l'adresse remplacée : le retour arrière ne la rejoue pas)
    const moved = MOVED[parseHash().id];
    // SOG-0458 : une adresse qui sort de ce document (un autre écran redirigé, une autre application) démonte le module tout autant : la question d'abord
    if (!leaveOk && (moved || APPS[APP.elsewhere?.[parseHash().id]] && APPS[APP.elsewhere[parseHash().id]] !== APP) && unsavedNow())
      return askLeave();
    if (moved && selfNavigate(`redirect: moved ${parseHash().id} → ${moved}`, () => location.replace(`#${moved}`), {
        auto: first && bootedBySelf
      })) return;
    // l'adresse d'un module d'une autre application que celle-ci lui passe (APP.elsewhere : « Préparer ce vol » de Compagnie
    // ouvre Carburant dans Pilote) : la même adresse dans cette application-là
    const away = APPS[APP.elsewhere?.[parseHash().id]];
    if (away && away !== APP && selfNavigate(`redirect: elsewhere ${parseHash().id} → ${away.id}`, () => location.replace(appHref(away).replace(/#.*$/, location.hash)), {
        auto: first && bootedBySelf
      })) return;
    const h = parseHash(),
      id = h.id || visibleModules()[0]?.id || 'settings';
    // écrans du cadre (aide, feuille de route, réglages, conflits) par-dessus le module courant, qui reste monté
    if (over && location.hash === over.returnHash) return closeOver();
    if (SCREENS.includes(id) && (current || over)) return openOver(id, h);
    if (!leaveOk) {
      if (unsavedNow(true))
        return askLeave(); // SOG-0458 : le module a des changements non enregistrés : la question avant tout démontage
    }
    if (over) closeOver(false);
    const tok = ++navSeq;
    paintModule(id);
    if (id !== current?.id) full = false; // le plein écran ne suit pas au module suivant
    if (isModule(id)) {
      const tb = tabOf(id);
      if (tb) lastInTab[tb.id] = id; // le toucher de l'onglet y reviendra
    }
    const leaving0 = current,
      keepIt = !!(leaving0?.keep && leaving0.ready && !leaving0.life.signal.aborted && isModule(id) && id !== leaving0.id);
    // la page et ce que le cadre lui a ajouté (aide, carte d'accueil, couche d'un module fixe) ; jamais le volet : il est suspendu ou démonté par closePane
    const keepNodes = keepIt ? [...$('fView').childNodes].filter(n => n !== pane?.el) : null;
    if (!keepIt) {
      current?.life?.abort();
      if (current?.mod?.unmount) try {
        current.mod.unmount();
      } catch (e) {
        console.error(e);
      }
    }
    current = null;
    for (const k in helpAnchors) delete helpAnchors[k]; // l'ancre du module démonté ne vaut plus
    closePane(true);
    // retour : ce module est-il ouvert par passage d'un autre ? (avant de noter l'écran courant)
    origin = originOf(id, h.query);
    paintBack();
    const view = $('fView');
    dropOverlays(undefined, keepIt ? leaving0.el : null); // la couche d'une page gardée reste avec elle (ses boutons, ses observateurs)
    waiting(view, APP.modules.find(m => m.id === id)?.label, t, () => giveUp(id, view)); // SOG-0887 : jamais de vue vide
    if (keepIt) suspendKept(leaving0, keepNodes);
    menuView = String(h.query?.view || '');
    renderMenu(id, id);
    paintPaneButton(null);
    if (DOCS.includes(id) || ROUTES[id]) paintFixed(''); // un écran du cadre défile comme une page
    if (DOCS.includes(id)) return showDoc(id, view, h.query);
    if (ROUTES[id]) return ROUTES[id](view);
    const entry = APP.modules.find(m => m.id === id) || APP.modules[0];
    if (!entry) return renderSettings(view);
    paintFixed(entry.id); // vue fixe connue d'avance : pas de saut de mise en page à l'arrivée du module
    const k0 = kept.get(entry.id);
    if (k0) {
      if (k0.sig === mountSig() && await resumeKept(k0, entry, h, view, tok))
        return; // page gardée : reprise tout de suite, sans montage
      if (kept.has(entry.id)) dropKept(entry.id); // réglages changés depuis : démontée, le montage ordinaire suit
      if (tok !== navSeq) return;
    }
    // SOG-0874 (cause 3) : les changements d'adresse d'un même cycle d'affichage (une redirection faite par le code, un lien profond qui renvoie aussitôt ailleurs) ne montent que la page du dernier. Le toucher a déjà tout montré de l'écran du cadre (onglet, titre, vue fixe) ; le module, lui, n'est
    // chargé ni monté qu'après MOUNT_SETTLE_MS (une image) sans autre changement d'adresse : sans cela chaque page traversée lançait ses lectures, ses requêtes et ses minuteurs, qui allaient
    // au bout même la page quittée (six clics en 0,4 s : 32 requêtes, 1 200 lectures, 6,6 s). Le premier chargement de la page n'attend pas.
    if (!first) {
      await new Promise(res => setTimeout(res, MOUNT_SETTLE_MS));
      if (tok !== navSeq) return;
    }
    try {
      // un module dont le chargement a échoué : le navigateur garde l'échec pour cette adresse jusqu'au rechargement ; on le redemande donc sous une adresse neuve (SOG-0267 : le retour du lanceur le charge sans recharger la page)
      const mod = await importModule(entry.id);
      if (tok !== navSeq) return; // une autre adresse est arrivée pendant le chargement : rien n'est écrit
      const meta = mod.meta || {};
      if (meta.id && meta.id !== entry.id) throw new Error(`meta.id ${meta.id} ≠ ${entry.id}`);
      const el = document.createElement('section');
      el.className = 'f-module';
      el.dataset.module = entry.id;
      el.dataset.landmark = entry.id;
      view.append(el);
      const life = new AbortController(); // démontage : suivis de travaux du lanceur arrêtés (ctx.launcher)
      current = {
        id: entry.id,
        mod,
        life,
        meta,
        el,
        keep: meta.keepAlive === true && typeof mod.suspend === 'function' && typeof mod.resume === 'function',
        ready: false
      };
      const mine = current;
      paintCo(); // la compagnie du travail montré est celle du module affiché
      moduleFixed[entry.id] = meta.fixed === true;
      if (Array.isArray(meta.title)) moduleTitle[entry.id] = meta.title;
      paintFixed(entry.id);
      paintName(entry.id); // avant le montage : la page naît sans sa grande ligne de titre
      lastScreen = {
        id: entry.id,
        hash: location.hash
      };
      mine.ctx = ctxFor(entry, meta, h.query, el, false, life.signal);
      await mod.mount(el, mine.ctx);
      if (tok !== navSeq) return; // la navigation suivante a démonté ce module et vidé la vue
      mine.ready = true; // monté jusqu'au bout : seule une page entière est gardée
      moduleHelp(entry, meta, el, view);
      // vue double : volet demandé par l'adresse (#fuel?with=maps) ou gardé pour ce module (device/layout.json)
      paintPaneButton(entry);
      const want = paneWanted(entry, h.query);
      if (want && want !== entry.id && current?.id === entry.id) openPane(entry, want);
    } catch (e) {
      if (tok !== navSeq) return console.error(e); // erreur d'un montage abandonné : la vue n'est plus la sienne
      paintFixed('');
      failedModules.add(entry.id);
      return loadFailed(view, entry.id, e, new URL(`modules/${entry.id}/module.js`, ROOT).href);
    }
  }
  // ---------------------------------------------------------------- vue double (grand écran, ≥ 980 px)
  // le module courant à gauche, un second à droite (volet) ; chacun est un mount() ordinaire avec son propre ctx, les deux
  // ne se parlent qu'à travers les enregistrements partagés (pilot/<tri>/current_flight.json, watch) ; sur téléphone,
  // rien ne change. Volet ouvert par module : device/layout.json ({ panes: { fuel: 'maps' } }), adresse #fuel?with=maps
  const wide = matchMedia('(min-width: 980px)'),
    // à partir de 1200 px, un module qui propose un volet l'ouvre de lui-même tant que l'utilisateur n'a rien choisi
    wideAuto = matchMedia('(min-width: 1200px)');
  /** Volet voulu pour un module : l'adresse (?with=), sinon le choix gardé (y compris « fermé »), sinon son volet
   *  proposé sur un écran d'au moins 1200 px. */
  const paneWanted = (entry, query = {}) => isModule(query.with) && query.with !== entry.id ? query.with : entry.id in layout ?
    layout[entry.id] : entry.pane && wideAuto.matches ? entry.pane : '';
  let pane = null, // { id, mod, el }
    layout = {};
  /** Ferme le volet ; son module n'est démonté que s'il est arrivé (une navigation pendant son import le trouve à null :
   *  openPane voit alors le volet fermé et ne le monte pas). */
  function closePane(keep = false) {
    if (!pane) return;
    // SOG-0874 : un volet dont le module est gardé (meta.keepAlive) est suspendu, pas démonté, quand on le quitte en changeant de page ; fermé au geste (×, bascule) il est démonté pour de bon
    if (keep && pane.keep && pane.ready && !pane.life.signal.aborted) {
      const p = pane;
      pane = null;
      p.el.remove();
      $('fView').classList.remove('f-split');
      suspendKept(p, [p.el], `${p.id}#pane`);
      layoutChanged();
      return;
    }
    unsavedBy.delete(`${pane.id}#pane`);
    pane.life?.abort();
    try {
      pane.mod?.unmount?.();
    } catch (e) {
      console.error(e);
    }
    dropOverlays(pane.el);
    pane.el.remove();
    pane = null;
    $('fView').classList.remove('f-split');
    layoutChanged();
  }
  /** Vue double changée (volet ouvert ou fermé) : événement « frame-layout » { main, pane } (ctx.layout le suit). */
  const layoutChanged = () => window.dispatchEvent(new CustomEvent('frame-layout', {
    detail: {
      main: current?.id || null,
      pane: pane?.id || null
    }
  }));
  /** Module monté à côté de id dans la vue double (le volet pour le module courant, et l'inverse), sinon null. */
  const besideOf = id => !pane || !current ? null : id === current.id ? pane.id : id === pane.id ? current.id : null;
  /** Monte le module paneId à côté du module courant (seulement sur grand écran). */
  async function openPane(entry, paneId) {
    const p = APP.modules.find(m => m.id === paneId);
    if (!p || !wide.matches || pane?.id === paneId) return;
    closePane(true);
    const kk = kept.get(`${paneId}#pane`);
    if (kk) { // le volet de ce module est gardé : il revient sans remontage
      kept.delete(`${paneId}#pane`);
      if (kk.sig === mountSig()) {
        const q = kk.c;
        pane = q;
        $('fView').classList.add('f-split');
        $('fView').append(q.el);
        layoutChanged();
        const changed = releaseKept(q);
        try {
          await q.mod.resume?.(ctxFor(p, q.meta, Object.freeze({
            pane: '1'
          }), q.sec, true, q.life.signal, q.ctx?.overlay), {
            query: Object.freeze({
              pane: '1'
            }),
            changed,
            away: Date.now() - kk.at
          });
          paintPaneButton(entry);
          return;
        } catch (e) {
          console.error(e);
          closePane(); // la reprise a échoué : le volet est démonté, le montage ordinaire suit
        }
      } else {
        kept.set(`${paneId}#pane`, kk);
        dropKept(`${paneId}#pane`);
      }
    }
    const el = document.createElement('aside'),
      sec = document.createElement('section');
    el.className = 'f-pane';
    sec.className = 'f-module';
    sec.dataset.module = p.id;
    sec.dataset.landmark = p.id;
    // « × » : ferme le volet comme la bascule (choix gardé)
    const bar = document.createElement('div'),
      x = document.createElement('button');
    bar.className = 'f-pane-bar';
    x.type = 'button';
    x.className = 'f-pane-close';
    x.innerHTML = Icons?.svg('x') || '×';
    x.title = t(T.paneClose, {
      m: t(p.label)
    });
    x.setAttribute('aria-label', x.title);
    x.onclick = () => togglePane();
    bar.append(x);
    el.append(bar, sec);
    pane = {
      id: p.id,
      mod: null,
      el,
      sec,
      life: new AbortController(),
      ready: false,
      keep: false
    };
    const mine = pane;
    $('fView').classList.add('f-split');
    $('fView').append(el);
    layoutChanged();
    try {
      const mod = await importModule(p.id);
      if (pane?.el !== el) return; // fermé entre-temps
      pane.mod = mod;
      if (mod.meta?.fixed === true) sec.dataset.fixed = ''; // module de vue fixe : le cadre lui donne la hauteur du volet (--f-pane-h)
      mine.meta = mod.meta || {};
      mine.keep = mine.meta.keepAlive === true && typeof mod.suspend === 'function' && typeof mod.resume === 'function';
      mine.ctx = ctxFor(p, mine.meta, Object.freeze({
        pane: '1'
      }), sec, true, mine.life.signal);
      await mod.mount(sec, mine.ctx);
      mine.ready = true;
    } catch (e) {
      notify(t(T.loadErr, {
        m: p.id,
        e: e.message || e
      }), 'err');
      closePane();
    }
    paintPaneButton(entry);
  }
  /** Bouton d'en-tête du volet : visible sur grand écran pour un module qui propose un volet (ou en a un d'ouvert). */
  function paintPaneButton(entry) {
    const b = $('fPane'),
      id = pane?.id || entry?.pane || '',
      p = APP.modules.find(m => m.id === id),
      // seulement pour un module : jamais sur un écran du cadre (réglages, aide, feuille de route, conflits)
      show = !!(entry && p && wide.matches && !over);
    if (b.hidden === show) b.hidden = !show;
    if (!show) return;
    const on = !!pane,
      html = `${Icons?.svg(p.icon) || ''}<span>${esc(t(p.label))}</span>`,
      title = t(on ? T.paneClose : T.paneOpen, {
        m: t(p.label)
      });
    if (b.innerHTML !== html) b.innerHTML = html;
    if (b.title !== title) b.title = title;
    if (b.getAttribute('aria-pressed') !== String(on)) b.setAttribute('aria-pressed', String(on));
  }
  /** Ouvre ou ferme le volet du module courant ; l'état est gardé pour ce module, l'adresse suit (sans remonter). */
  async function togglePane() {
    const entry = APP.modules.find(m => m.id === current?.id);
    if (!entry || over) return;
    const id = pane ? '' : entry.pane || pane?.id || '';
    if (pane) closePane();
    else if (id) await openPane(entry, id);
    paintPaneButton(entry);
    layout = {
      ...layout,
      [entry.id]: pane?.id || ''
    };
    await own.put('device/layout.json', {
      panes: layout,
      updated_at: new Date().toISOString()
    });
    const hash = `#${entry.id}${pane ? `?with=${pane.id}` : ''}`;
    if (location.hash !== hash) history.replaceState(history.state, '', hash);
    if (lastScreen?.id === entry.id) lastScreen.hash = location.hash;
  }

  // ---------------------------------------------------------------- écrans du cadre par-dessus un module
  // aide, feuille de route, réglages, conflits : ouverts depuis un module, ils se montrent dans la zone du module sans
  // le démonter (il est seulement masqué) ; le bouton qui les a ouverts (enfoncé tant qu'ils le sont), Échap ou le retour
  // du navigateur les referment, et l'on retrouve le module tel quel : même adresse, même étape, même défilement
  const SCREENS = ['help', 'roadmap', 'recette', 'signaler', 'settings', 'device', 'conflicts', ...APP.screens.map(s => s.id)]
    .filter(id => !away(id));
  let over = null; // { id, returnHash, scroll, stack: [adresses des écrans du cadre ouverts], sig }
  // ce qu'un module lit à son montage (identité, usages, niveau, langue, transport) : changé pendant que l'écran du cadre
  // était ouvert (réglages), le module est remonté à la fermeture au lieu d'être rendu tel quel
  const mountSig = () => JSON.stringify([identity, usages.devices, usages.users, level, lang(), configured?.id || '']);
  /** Ouvre (ou change) l'écran du cadre id par-dessus le module courant. */
  async function openOver(id, h) {
    if (!over) over = {
      returnHash: lastScreen?.id === current?.id && lastScreen?.hash ? lastScreen.hash : `#${current?.id || ''}`,
      scroll: scrollY,
      stack: [],
      sig: mountSig()
    };
    // retour du navigateur d'un écran du cadre au précédent : la pile recule ; sinon elle avance
    const k = over.stack.indexOf(location.hash);
    k >= 0 ? over.stack.length = k + 1 : over.stack.push(location.hash);
    over.id = id;
    paintModule(id);
    const view = $('fView');
    let scr = view.querySelector(':scope > .f-screen');
    if (!scr) {
      scr = document.createElement('div');
      scr.className = 'f-screen';
      view.append(scr);
      view.classList.add('f-over');
    }
    scr.replaceChildren();
    scr.onclick = null;
    renderMenu(current?.id || '', id);
    paintFixed(''); // un écran du cadre défile comme une page, même sur un module fixe (masqué, toujours monté)
    paintBack();
    paintToggles();
    paintPaneButton(null);
    scrollTo(0, 0);
    if (DOCS.includes(id)) return showDoc(id, scr, h.query);
    return ROUTES[id]?.(scr);
  }
  /** Retire l'écran du cadre ; restore : le module réapparaît à son défilement d'avant. */
  function closeOver(restore = true) {
    const o = over;
    if (!o) return;
    over = null;
    const view = $('fView');
    view.querySelector(':scope > .f-screen')?.remove();
    view.classList.remove('f-over');
    paintBack();
    paintToggles();
    paintPaneButton(APP.modules.find(m => m.id === current?.id) || null);
    if (!restore) return;
    paintModule(current?.id);
    if (o.sig !== mountSig()) return route(); // réglages changés : le module est remonté avec eux
    renderMenu(current?.id || '', '');
    paintFixed(current?.id || '');
    requestAnimationFrame(() => scrollTo(0, o.scroll));
  }
  /** Ferme l'écran du cadre (second clic sur son bouton, Échap) : retour du navigateur s'il n'y a eu qu'un écran,
   *  sinon l'adresse du module remise en place. */
  function leaveOver() {
    if (!over) return;
    if (over.stack.length === 1 && history.length > 1) history.back();
    else {
      history.replaceState(history.state, '', over.returnHash);
      closeOver();
    }
  }
  /** Boutons de l'en-tête enfoncés tant que leur écran est ouvert. */
  function paintToggles() {
    const set = (b, on) => b && b.getAttribute('aria-pressed') !== String(on) && b.setAttribute('aria-pressed', String(on));
    set($('fHelp'), !!over && DOCS.includes(over.id) && over.id !== 'signaler'); // l'écran Signaler a son propre bouton (SOG-0335)
    set($('fSignal'), over?.id === 'signaler');
    set($('fDevice'), !!over && ['settings', 'device'].includes(over.id));
  }

  // ---------------------------------------------------------------- retour au module d'origine
  // un module ouvert par passage d'un autre (#fuel?from=maps, ou une adresse posée par le module précédent : « Modifier la route » de la Carte, « Écrire le CR » de Mes
  // vols) montre « ← <module d'origine> » dans l'en-tête ; pas après un choix dans le menu ; disparaît au changement de module. Retour : page précédente de la session si
  // c'est elle, sinon l'adresse du module d'origine
  let lastScreen = null, // { id, hash } : dernier écran affiché
    origin = null, // { id, hash, back }
    viaMenu = false; // navigation demandée par le menu des verbes
  const isModule = id => APP.modules.some(m => m.id === id);
  /** Module d'origine de l'écran id : ?from= s'il nomme un module, sinon l'écran précédent s'il était un module et que
   *  l'on n'arrive pas par le menu ; null sinon. */
  function originOf(id, query) {
    const prev = lastScreen,
      menu = viaMenu,
      // entrée d'historique déjà vue (retour ou avance du navigateur, ou notre retour) : pas de « ← » vers l'écran quitté
      revisit = !!history.state?.sogSeen;
    viaMenu = false;
    if (!revisit) history.replaceState({
      ...(history.state || {}),
      sogSeen: true
    }, '');
    if (!isModule(id) || revisit) return null;
    if (isModule(query.from) && query.from !== id) return {
      id: query.from,
      hash: prev?.id === query.from ? prev.hash : `#${query.from}`,
      back: prev?.id === query.from
    };
    if (!menu && prev && prev.id !== id && isModule(prev.id)) return {
      id: prev.id,
      hash: prev.hash,
      back: true
    };
    return null;
  }
  /** Bouton de retour de l'en-tête (écrit seulement s'il change). */
  function paintBack() {
    const b = $('fBack'),
      m = over ? null : APP.modules.find(x => x.id === origin?.id),
      show = !!m;
    if (b.hidden === show) b.hidden = !show;
    document.querySelector('.f-head').classList.toggle('f-has-back', show);
    if (!show) return;
    const html = `${Icons?.svg('chevron-left') || '←'}<span>${esc(t(m.label))}</span>`,
      title = t(T.back, {
        m: t(m.label)
      });
    if (b.innerHTML !== html) b.innerHTML = html;
    if (b.title !== title) b.title = title;
  }

  // ---------------------------------------------------------------- publication sans lanceur (ctx.publish, INTEGRATION § 15.2)
  const publishFor = FramePublish.create({ // frame/lib/publish_files.js
    FD,
    dataPathOf: x => LC?.dataPathOf(x),
    trigram: () => identity.trigram
  });

  // ---------------------------------------------------------------- fin de cycle AIRAC (bloc d'état, INTEGRATION § 15.3)
  let publication = null; // aerodb.publication() : { base: { <zone>: { cycles } }, proc: { cycles } } ; null sans l'API
  /** Relit ce qui est publié (aerodb) ; redessine le bloc d'état si cela change. */
  async function readPublication() {
    if (typeof aerodb?.publication !== 'function') return;
    const p = await aerodb.publication().catch(() => null);
    if (JSON.stringify(p) === JSON.stringify(publication)) return;
    publication = p;
    paintStatus();
  }
  // ---------------------------------------------------------------- l'expiration des jetons (SOG-0277, GitLab seulement)
  // Jamais un jeton : seulement la DATE d'expiration (frame/lib/token_expiry.js), gardée dans le stockage de l'appareil — la sienne, relue
  // au plus une fois par jour (GET /personal_access_tokens/self par whoami), et sur le poste le compte des jetons de pilote qui expirent
  // (gitlab/tokens/count du lanceur, qui garde le jeton de l'administrateur).
  let TOKEN_EXP = null;
  /** Les lignes de la puce d'état pour l'expiration : « Votre jeton expire le … », « 2 jetons de pilote expirent bientôt » (le poste seulement). */
  function tokenItems() {
    if (!TOKEN_EXP) return [];
    const poste = !!launcherHere && !launcherHere.lan,
      pilotsGo = launcherHere && !launcherHere.lan && level >= 3 ? APP.modules.some(m => m.id === 'pilot-tokens') ? '#pilot-tokens' :
      '?app=maintenance#pilot-tokens' : '';
    // GitHub (un jeton enregistré, niveau 2 et plus) : la date n'est pas lue, la ligne calme « indiquez-la dans Accès » en tient lieu tant qu'aucune date ni « n'expire pas » n'est déclarée (SOG-0277)
    const g = FD.github.config?.(),
      github = level >= 2 && !!g?.token && g.provider !== 'gitlab';
    return TOKEN_EXP.lines(TOKEN_EXP.readCache(), Date.now(), poste, github, g?.provider === 'gitlab' ? 'GitLab' : 'GitHub').map(l => ({
      k: l.k,
      text: l.text(t),
      short: l.short ? l.short(t) :
      '', // la phrase brève du résumé d'un pli et du titre du ⚙ (SOG-0362 : un point a TOUJOURS sa phrase)
      level: l.level,
      go: l.go === 'pilot-tokens' ? pilotsGo : l.go,
      attn: l.level !== 'info'
    }));
  }
  /** Relit ce qui est dû (au plus une fois par jour : son jeton, les jetons des pilotes), repeint la puce et dit une fois par jour, en notification
   *  flottante, que SON jeton expire (ou a expiré). Sans réseau ni lanceur, rien ne change : la dernière date connue reste dite. */
  async function watchTokens() {
    TOKEN_EXP ||= await import(new URL('frame/lib/token_expiry.js', ROOT).href).catch(() => null);
    const TE = TOKEN_EXP;
    if (!TE) return;
    const now = Date.now(),
      cache = TE.readCache(),
      cfg = FD.github.config?.();
    if (cfg?.provider === 'gitlab' && TE.due(cache.own?.at, now)) try {
      const who = await FD.gitlab(cfg).whoami();
      TE.recordOwn(who.expiresAt, now, undefined, who.bot === true ? 'project' :
        'personal'); // la nature du jeton dit la phrase de l'alerte (SOG-0926)
    } catch {
      /* hors ligne ou jeton refusé : la dernière date connue reste */
    }
    if (launcherHere && !launcherHere.lan && TE.due(cache.pilots?.at, now)) try {
      const r = await launcherRequest('gitlab/tokens/count');
      if (r?.body?.ok) TE.recordPilots(r.body, now);
    } catch {
      /* le lanceur ne répond pas : rien */
    }
    paintStatus();
    FD.status().then(paintLimit).catch(() => {}); // la bande dit un jeton expiré (SOG-0362)
    const own = TE.lines(TE.readCache(), Date.now(), false, false, cfg?.provider === 'gitlab' ? 'GitLab' : 'GitHub').find(l => l.k ===
      'token-own');
    if (own && TE.readCache().own?.toldOn !== new Date().toISOString().slice(0, 10)) {
      notify(own.text(t), own.level === 'soon' ? 'info' : own.level === 'urgent' ? 'warn' : 'err'); // rouge expiré (SOG-0362)
      TE.recordTold();
    }
  }
  /** L'adresse où mène une ligne de fin de cycle : le module Données est dans l'application Maintenance ; depuis une autre, la ligne y mène (même onglet).
   *  Les lignes elles-mêmes : frame/lib/cycle_line.js (sorti d'ici, 21 déc. 2026). */
  const cycleGo = () => launcherHere && !launcherHere.lan && level >= 3 ? APP.modules.some(m => m.id === 'data') ? '#data' :
    '?app=maintenance#data' : '';

  // ---------------------------------------------------------------- clés d'adresse consommées (ctx.consume, INTEGRATION § 6.1)
  const FRAME_KEYS = new Set(['with', 'from', 'pane']); // clés du cadre (vue double, retour, volet) : jamais retirées par un module
  /** Valeurs des clés demandées (celles de query) ; elles sont retirées de l'adresse du module principal, si elle est la sienne,
   *  par un seul history.replaceState (pas de hashchange : le module n'est pas remonté) ; une requête consommée ne se rejoue
   *  donc ni au rechargement ni au retour. */
  function consumeQuery(id, query, keys, inPane) {
    const ks = keys.filter(k => typeof k === 'string' && k && !FRAME_KEYS.has(k)),
      got = {};
    for (const k of ks)
      if (Object.prototype.hasOwnProperty.call(query, k)) got[k] = query[k];
    if (inPane || !Object.keys(got).length) return got;
    const m = /^#([\w-]+)\?(.*)$/.exec(location.hash);
    if (!m || m[1] !== id) return got;
    const q = new URLSearchParams(m[2]);
    for (const k of ks) q.delete(k);
    const s = q.toString(),
      hash = `#${id}${s ? `?${s}` : ''}`;
    if (location.hash !== hash) {
      history.replaceState(history.state, '', hash);
      if (lastScreen?.id === id) lastScreen.hash = hash;
    }
    return got;
  }

  /** Contexte d'un module : son adaptateur de données (ses préfixes déclarés), aerodb, textes, notifications, questions,
   *  appels sortants, identité et compagnie en lecture seule, suite de l'adresse (query). */
  /** La raison pour laquelle un geste qui passe par le lanceur ne part pas (none, down, lan, undeclared), en une notification, la même pour tous les
   *  modules (SOG-0208) ; « Réessayer » (none, down) cherche le lanceur de nouveau : trouvé, il le dit et rappelle `retry`, sinon la raison revient,
   *  avec son « Réessayer ». */
  let launcherNote = null;
  const sayLauncher = (why, retry, together) => (launcherNote ||= window.FrameLauncherNote
    .create({ // les gestes en attente et « Réessayer » : frame/lib/launcher_note.js
      notify,
      dismissNote,
      text: k => t(T.need[k], {
        quoi: relaunchWhat()
      }),
      recheck: recheckLauncher,
      state: launcherState
    })).say(why === 'down' && launcherStopped() ? 'stopped' : why, retry, together);

  function ctxFor(entry, meta, query = Object.freeze({}), root = null, inPane = false, life = null, keptOverlay = undefined) {
    let lcOf = null,
      lcMod = null;
    const moduleLauncher = () => {
      const c = meta.launcher && !launcherHere?.lan ? launcherClient() : null;
      if (c && lcOf !== c) {
        lcOf = c;
        lcMod = c.forModule(LC.withScreen(meta.launcher, entry.id), {
          life,
          author: () => identity.trigram || ''
        });
      }
      return c ? lcMod : null;
    };
    return {
      app: APP.id,
      data: FD.adapter({
        id: entry.id,
        reads: meta.reads || [],
        writes: meta.writes || []
      }),
      aerodb,
      signal: life, // SOG-0874 : le signal de VIE de ce montage (aborté au démontage, jamais à la suspension) : les requêtes lui passent leur signal, un montage abandonné s'arrête ; null pour un ctx sans montage
      t,
      lang,
      notify,
      dismissNote,
      ask,
      askText,
      reportProblem: seed => reportProblem(seed, entry
        .id), // SOG-0878 : ouvre Signaler avec ce brouillon (kind, title, text, screen, airfield), que le pilote lit et change
      writeFailure, // SOG-0606 : la cause d'une écriture refusée ({ code: 'full' | 'unknown', raw, text }) ; raw va au diagnostic, jamais dans une phrase
      writeFailText, // SOG-0606 : « {tête} : {cause} » — le propriétaire donne sa tête (+ le nom du fichier refusé), le cadre écrit la cause et la range au diagnostic
      readFailure, // SOG-0828 : le détail d'une lecture en échec, pour le diagnostic des Réglages
      memoryOnly, // SOG-0607 : déclare un travail tenu en mémoire seulement ({ fr, en, de, es }), rend la fonction qui le relâche ; l'avertissement du navigateur est armé tant qu'il en tient un
      net,
      feeds: window.FrameFeeds.of(net), // flux IVAO / VATSIM : UNE lecture pour le cadre (net_feeds.js)
      weather,
      // le lanceur du poste (INTEGRATION § 15.1) : ce que meta.launcher déclare ({ routes, read }) ; null sans lanceur, sur un
      // appareil appairé du réseau local (ses routes y sont refusées) ou sans déclaration
      get launcher() {
        return moduleLauncher();
      },
      // l'état du lanceur ('up', 'down', 'none', 'lan') et l'aide commune d'un geste qui en dépend (INTEGRATION § 15.3, SOG-0208) :
      // needLauncher({ retry }) rend ctx.launcher, ou null en disant POURQUOI (la même notification pour tous, avec « Réessayer ») ;
      // un geste qui passe par le lanceur ne reste jamais muet
      launcherState,
      // l'arrêt voulu dans cet onglet (SOG-0984) : launcherStopping(true) AVANT l'ordre d'arrêt, launcherStopping(false) si l'ordre est refusé ; launcherStopped() : armé et le lanceur
      // ne répond plus ; relaunchWhat() : le fragment « quoi relancer » (lancer.cmd, la suite depuis le menu, le lanceur…) pour une phrase
      launcherStopping,
      launcherStopped,
      relaunchWhat,
      // sayLauncher('down', { retry }) : un appel du module vient d'échouer alors que le cadre croit le lanceur présent ('up') : la même note que needLauncher, UNE fois ; les `retry`
      // de tous les appelants sont rappelés, chacun une fois, quand « Réessayer » retrouve le lanceur. Seul 'down' est accepté (faux, rien de dit, un avertissement en console)
      sayLauncher: (code, o) => code === 'down' ? (sayLauncher('down', o?.retry, true), true) : (console.warn(`sayLauncher: only 'down' is accepted (the module ${entry.id} said ${JSON.stringify(code)})`), false),
      needLauncher: ({
        retry
      } = {}) => {
        const st = launcherState(),
          c = st === 'up' && meta.launcher ? launcherClient() : null;
        if (c) return moduleLauncher();
        if (st === 'up') console.error(`needLauncher: the module ${entry.id} declares no meta.launcher`);
        sayLauncher(st === 'up' ? 'undeclared' : st, retry);
        return null;
      },
      // publication de fichiers générés par l'accès GitHub de l'appareil (INTEGRATION § 15.2) : chemins de meta.publish
      publish: (groups, opts) => publishFor(entry.id, meta, groups, opts),
      get identity() {
        return identity;
      },
      get airline() {
        return airline;
      },
      get dataPlace() {
        return placeRank; // SOG-0828 : change avec le dépôt des données ; un travail pas encore écrit ne le suit pas
      },
      placeholder, // la place d'un bloc dont le contenu arrive plus tard (§ 7.1 règle 22)
      // la compagnie du travail que le module montre (un compte rendu, un vol préparé : celle que l'objet garde, SOG-0181) ; '' ou null : aucune. Quand elle diffère de la
      // compagnie courante, l'en-tête le dit (« ITF ≠ SOG ») : changer de compagnie ne réécrit rien en silence (SOG-0213, INTEGRATION § 15.5)
      workAirline: code => {
        workAirline = code ? {
          module: entry.id,
          code: String(code).slice(0, 20)
        } : null;
        paintCo();
      },
      get live() {
        return liveApi(life);
      },
      // niveau d'usage de l'appareil (1 Découverte, 2 Courant, 3 Complet), en lecture : un module y réserve ce qui engage la compagnie
      get level() {
        return level;
      },
      query,
      atc: window.FrameAtcWatch?.of(life), // ctx.atc : la couche des contrôleurs en ligne (atc_watch.js)
      // SOG-0458 : ctx.unsaved(() => booléen) — la fonction que le cadre interroge au moment de quitter (changement d'écran, « Retour », fermeture de l'onglet) ;
      // vrai : le cadre pose sa question avant de démonter le module et le navigateur avertit à la fermeture de l'onglet ; ctx.unsaved(null) retire la déclaration
      askLeave: leaveQuestion, // la question de sortie du cadre (vraie : on quitte), pour le « Annuler » d'un module : les mêmes mots que le menu
      unsaved: fn => {
        const key = entry.id + (inPane ? '#pane' : '');
        if (typeof fn !== 'function') return void unsavedBy.delete(key);
        const mine = {
          fn
        };
        unsavedBy.set(key, mine);
        life?.addEventListener('abort', () => unsavedBy.get(key) === mine && unsavedBy.delete(key), {
          once: true
        });
      },
      // ctx.consume(clés) : les valeurs de ces clés de ctx.query, retirées de l'adresse en une seule écriture (replaceState, sans remonter le module) ; with, from et
      // pane restent au cadre ; dans un volet, l'adresse n'est pas la sienne : rien n'est réécrit (INTEGRATION § 6.1)
      consume: (...keys) => consumeQuery(entry.id, query, keys.flat(), inPane),
      // l'onglet de la barre du bas qui groupe ce module (id de APP.tabs), null s'il n'en a pas
      tab: tabOf(entry.id)?.id || null,
      // module fixe seulement : la couche de superposition de sa carte (colonnes gauche et droite, boutons ronds ; le bouton
      // plein écran est ajouté par le cadre à la colonne de droite, sauf dans un volet) ; null sinon (INTEGRATION § 9.3)
      overlay: keptOverlay !== undefined ? keptOverlay : meta.fixed === true && root ? makeOverlay(root, !inPane).api :
      null, // une reprise rend la couche gardée : jamais une seconde
      // vue double : { with } le module montré à côté (ou null) ; l'événement « frame-layout » (window) suit chaque changement
      // titre : vrai quand l'en-tête du téléphone porte le titre de ce module (meta.title) ; le module donne alors à sa grande
      // ligne de titre la classe f-sr (lecteurs d'écran seulement) ; « frame-titled » sur window suit chaque changement
      get titled() {
        return nameFor === entry.id && document.documentElement.classList.contains('f-titled');
      },
      get layout() {
        return Object.freeze({
          with: besideOf(entry.id)
        });
      },
      help: Object.freeze({
        joinLink: () => need('help').then(() => SogHelp.joinLink(helpCtx())).catch(() => null),
        open: subject => window.SogHelp ? SogHelp.forModule(entry.id, $('fView')).open(subject) : false,
        link: (m = entry.id) => `#help?m=${encodeURIComponent(m)}`
      }),
      // ctx.helpAnchor(id | () => id | null) : l'ancre du chapitre du module pour l'écran ou le pas affiché ; le « ? » de
      // l'en-tête ouvre l'aide à ce paragraphe (sans ancre : au début du chapitre). Valable jusqu'au démontage.
      helpAnchor: a => void(helpAnchors[entry.id] = a || null),
      // ctx.view(nom | '') : le module change de VUE sans changer de page (Missions › Registre : deux entrées du rail pour un même module) ; l'adresse (#module?view=nom) et l'entrée marquée du rail
      // suivent, comme après un clic dans le rail ; le retour du navigateur revient à l'écran d'avant (SOG-0338). Sans effet si ce module n'est plus affiché.
      view: name => setModuleView(entry.id, name)
    };
  }
  /** Contexte de l'aide (frame/help/help.js) : textes, langue, documents de l'appareil, racine de la suite. */
  // le dépôt de données pour « Signaler » : un document par signalement, sous le dossier du pilote seulement (rien d'écrit sans trigramme) ; lu : pilot/ (le poste de l'ergonome liste ceux des pilotes)
  const signalAdapters = new Map();
  const signalData = () => {
    const tri = /^[A-Za-z0-9]{2,8}$/.test(identity.trigram || '') ? identity.trigram : '';
    if (!signalAdapters.has(tri)) {
      const ad = FD.adapter({
        id: 'frame-signaler',
        reads: ['pilot/'],
        writes: tri ? [{
          prefix: `pilot/${tri}/signalements/`,
          merge: 'record'
        }] : []
      });
      // SOG-0335 : les bornes sont aussi refusées ICI, à l'écriture, pas seulement dans l'écran : un signalement (8 Ko) ou une image réduite d'un signalement
      // (pilot/<tri>/signalements/<id>/<n>.json : type par la signature des octets, base64 vérifié avant décodage, dimensions, 400 Ko, pas d'EXIF), rien d'autre
      signalAdapters.set(tri, {
        ...ad,
        put: async (path, value, opts) => {
          const SI = await import(new URL('frame/lib/signal_image.js', ROOT).href),
            r = SI.checkWrite(path, value, tri);
          if (!r.ok) throw new Error(`signaler: write refused (${r.why})`);
          return ad.put(path, value, opts);
        }
      });
    }
    return signalAdapters.get(tri);
  };
  // le dépôt de données pour la RECETTE d'un appareil sans lanceur (SOG-0357) : UN fichier, pilot/<trigramme>/recette/verdicts.json, dans le dossier du trigramme de l'appareil ; lu : pilot/ ;
  // les bornes sont refusées ICI (le chemin, le schéma, chaque entrée aux règles, la taille), pas seulement par l'écran ; `sendNow` ne part que de cette écriture déclarée
  const recetteAdapters = new Map();
  const recetteData = () => {
    const tri = /^[A-Za-z0-9]{2,8}$/.test(identity.trigram || '') ? identity.trigram : '';
    if (!recetteAdapters.has(tri)) {
      const ad = FD.adapter({
        id: 'frame-recette',
        reads: ['pilot/'],
        writes: tri ? [{
          prefix: `pilot/${tri}/recette/`,
          merge: 'record'
        }] : []
      });
      recetteAdapters.set(tri, {
        ...ad,
        put: async (path, value, opts) => {
          const RV = await import(new URL('frame/lib/recette_verdicts.js', ROOT).href),
            r = RV.checkWrite(path, value, tri);
          if (!r.ok) throw new Error(`recette: write refused (${r.why})`);
          return ad.put(path, value, opts);
        }
      });
    }
    return recetteAdapters.get(tri);
  };
  /** Le tutoriel du premier démarrage (aussi `SogFrame.tutorial` : une ligne d'un module, « Revoir le tutoriel », le rouvre ; non fait, il se termine et se marque comme au premier démarrage). */
  function startTutorial(again) {
    return need('help').then(() => window.SogTutorial?.start(helpCtx(), {}, again));
  }
  const helpCtx = () => ({
    t,
    lang,
    own,
    ask, // « Voir la démo » : la question du cadre avant de remplacer un vol en préparation
    flightData: () => [liveData,
      flightPathOf()
    ], // le vol courant [adaptateur, chemin], pour le vol d'exemple (frame/lib/demo_flight.js)
    root: ROOT,
    notify,
    modal, // SOG-0689 : la fenêtre du cadre, pour l'image d'un signalement en grand
    unsentRow: r => void(unsentRow = r) || paintStatus(), // SOG-0717 : Signaler dit ce qui attend, le bloc d'état le montre
    // le lanceur du poste pour la feuille de route (roadmap/priorities, regen/job) ; null sans lanceur ou sur un appareil appairé
    launcher: launcherJobs,
    launcherInfo: () => launcherHere, // Signaler : data/ sous git ? (lu aussi sur un téléphone appairé, sans lanceur à lui)
    // Signaler (SOG-0316) : de quoi noter d'où l'on vient et laisser un signalement de pilote dans le dépôt de données
    from: () => current?.id || '',
    fromLabel: id => t((APP.modules || []).find(x => x.id === (id || current?.id))?.label ||
      ''), // le nom du module d'où l'on vient (sa langue) ; id : celui qu'un écran a donné à ctx.reportProblem
    takeSeed: takeReportSeed, // SOG-0878 : le brouillon proposé par un écran (une fois), pour l'écran Signaler
    launcherStopping, // SOG-0984 : l'arrêt voulu dans cet onglet (voir ctx.launcherStopping)
    launcherStopped,
    relaunchWhat,
    needLauncher: o => (sayLauncher(launcherState(), o?.retry),
      null), // SOG-0691 : la note du cadre quand le lanceur est parti, avec « Réessayer » (comme ctx.needLauncher d'un module)
    version: () => suiteVersion,
    trigram: () => identity.trigram || '',
    data: signalData(),
    recData: recetteData(), // la recette d'un appareil sans lanceur : son fichier dans le dépôt (SOG-0357)
    app: APP.id, // le manuel de l'application affichée (frame/help/<app>.<langue>.md)
    tutorials: APP.welcome !== false, // les tutoriels sont ceux de Pilote
    design: () => design, // SOG-0924 : la carte d'accueil propose l'affichage (densité) une fois
    saveDesign,
    // le tutoriel du premier démarrage (frame/help/tutorial_start.js) : relire l'appareil après une écriture, recharger la page (la langue), le niveau, l'identité, la base
    reload: loadDevice,
    reloadApp,
    level: () => level,
    identity: () => identity,
    aerodb: () => aerodb,
    // « Toute l'aide » : le manuel de chaque application que l'appareil ouvre (son niveau), à son adresse
    apps: () => Object.values(APPS).filter(p => p === APP || (p.level || 1) <= deviceLevel).map(p => ({
      id: p.id,
      name: t(p.name),
      href: appHref(p).replace(/#.*$/, '#help')
    }))
  });

  // ---------------------------------------------------------------- écran des conflits (frame/lib/conflicts_screen.js)
  /** L'écran #conflicts, chargé à sa première ouverture comme les Réglages. */
  async function renderConflicts(view) {
    const tok = navSeq,
      at = location.hash;
    try {
      await need('conflicts');
    } catch (e) {
      return notify(t(T.loadErr, {
        m: 'conflicts',
        e: e.message || e
      }), 'err');
    }
    if (tok !== navSeq || location.hash !== at || !view.isConnected) return; // écran quitté pendant le chargement
    return SogConflicts.render({
      FD,
      t,
      esc,
      tz,
      notify
    }, view);
  }

  // ---------------------------------------------------------------- écran des réglages (frame/settings/settings.js)
  /** Réglages de l'appareil : écran du cadre (il règle transport et jeton), avec son contexte privilégié. */
  async function renderSettings(view) {
    const tok = navSeq,
      at = location.hash;
    waiting(view, 'settings', t, () => giveUp('settings', view)); // SOG-0893
    try {
      await need('settings');
    } catch (e) {
      return loadFailed(view, 'settings', e, new URL(`frame/${LAZY.settings[0]}`, ROOT)
        .href); // la carte de SOG-0267, comme l'aide et la feuille de route (SOG-0893)
    }
    if (tok !== navSeq || location.hash !== at || !view.isConnected) return; // écran quitté pendant le chargement
    if (!window.SogSettings) return view.replaceChildren();
    return SogSettings.render(view, {
      t,
      notify,
      ask,
      FD,
      own,
      reload: loadDevice,
      reloadApp, // SOG-0484 : recharger la page par le cadre (la langue de Réglages) : noté, jamais pris pour une boucle
      identity: () => identity,
      icon: (n, o) => Icons?.svg(n, o) || '', // SOG-0884 : un symbole du jeu du design (une chaîne SVG) pour un écran
      usages: () => usages,
      launcher: () => launcherHere,
      launcherRequest, // routes du lanceur (kit.js, setup) : par le client du cadre (INTEGRATION § 15)
      jobs: launcherJobs, // ses travaux (regen/job)
      jobsRow: r => void(jobsRow = r) || paintStatus(), // SOG-0916 : « Travaux du lanceur »
      launcherStopping, // SOG-0984 : l'arrêt voulu dans cet onglet, les mêmes trois clés que celles du contexte d'un écran (Réglages › Arrêter la suite arme avant l'ordre)
      launcherStopped,
      relaunchWhat,
      transport: () => configured,
      aerodb: () => aerodb,
      syncNow,
      errText, // la dernière erreur de la couche dans la langue de l'appli (Réglages › Synchronisation : « GitLab 429: » vide devient la phrase de la limite, SOG-0337)
      level: () => level,
      modules: async () => (await levelsP, APP.modules.map(m => ({
        id: m.id,
        label: m.label,
        level: moduleLevel[m.id] ?? 1
      }))),
      cutAccess,
      // bloc « État » de tête (lignes de l'ancien pop-up « i ») : html() donne la carte à la valeur du moment, bind(carte) la rend vivante (voir statusBlock, bindStatus)
      status: Object.freeze({
        html: statusBlock,
        bind: bindStatus
      }),
      weatherKey,
      ivao,
      // heures de l'appli (frame/lib/time.js) : « 16:30Z », date UTC et heure Z
      time: Object.freeze({
        fmtZ: iso => tz('fmtZ', iso),
        fmtZLocal: iso => tz('fmtZLocal', iso),
        fmtDateZ: iso => tz('fmtDateZ', iso)
      }),
      // accès des appareils du réseau local : seulement sur le poste qui sert la page (pas depuis un appareil appairé)
      lan: () => launcherHere && !launcherHere.lan ? {
        state: () => lanCall(),
        open: () => lanCall({
          open: true
        }),
        // les autres adresses privées de ce poste (VPN, machines virtuelles…), seulement sur demande
        openAll: () => lanCall({
          open: true,
          all: true
        }),
        close: () => lanCall({
          open: false
        }),
        // un code sert une fois et dure 10 minutes ; il rouvre l'appairage fermé après trop d'essais
        newCode: () => lanCall({
          code: true
        }),
        // un appareil (son id) ou tous ceux du réseau local : la révocation de la liste unique (R-C2), puis l'état
        forget: async id => {
          const r = await launcherRequest('devices/revoke', {
            json: id ? {
              id
            } : {
              channel: 'lan'
            }
          });
          if (!r || r.status >= 400) throw new Error(`devices/revoke ${r ? r.status : 'offline'}`);
          return lanCall();
        }
      } : null,
      // après un clone ou une reprise de data/ par le lanceur : relevé de nouveau, transport rebranché
      redetect: async () => {
        launcherHere = await detectLauncher();
        await loadDevice();
        readVersion();
      },
      helpPanel: () => need('help').then(() => SogHelp.panel('settings', helpCtx())).catch(() => null),
      // carte Diagnostic : état de la couche de données et de la base aéronautique, à copier pour un rapport
      // la version de la suite ({ version, date } ou null) : la carte « À propos »
      version: () => suiteVersion,
      updateState, // SOG-0876 : la ligne « Version » de À propos (état, heure de la dernière vérification)
      checkUpdate,
      reloadNewVersion, // « Recharger » (nouvelle version prête) et « Recharger l'application » (niveau 3) : relit tous les fichiers, les données ne sont pas touchées
      // SOG-0430 (A2) : le profil de la page pendant un gel — son état et son interrupteur (Réglages › À propos › Diagnostic)
      profiler: () => LT?.profilerState(),
      setProfiler: on => LT?.setProfiler(on),
      // SOG-0828 : les lectures en échec, pour les Réglages seuls (peintes au diagnostic, prises par « Copier ») ; elles ne sont pas dans diagnostic()
      readFailures: () => readFails.map(f => ({
        ...f
      })),
      async diagnostic() {
        const d = await FD.diagnostic(),
          a = await aerodb?.status?.().catch(e => ({
            error: e?.message || String(e)
          }));
        return {
          suite: suiteVersion, // en tête : la version de la suite
          ...d,
          // la page : contexte sûr (https ou ce poste) ou non ; hors ligne (service worker) actif, absent ou impossible
          page: {
            secure: !!window.isSecureContext,
            offline: !navigator.serviceWorker ?
              'unavailable: page over http outside this computer (a service worker needs https or localhost)' : navigator
              .serviceWorker.controller ? 'active' : 'not yet active',
            launcher: launcherHere ? {
              host: launcherHere.host,
              lan: launcherHere.lan
            } : null,
            // SOG-0209 : les rechargements du cadre (dix dernières secondes), la série arrêtée avec sa cause, les dernières adresses routées
            reloads: reloadsState(),
            // SOG-0430 : les tâches de 100 ms et plus du fil de la page (durée, instant, écran) : de cette page (`now`) et des précédentes (`before`), les cent dernières
            longTasks: LT?.longState(),
            // SOG-0430 (A2) : le profil de la page pendant une tâche d'une seconde et plus (les quinze fonctions les plus chargées), ou la raison pour laquelle il n'y en a pas
            profiler: LT?.profilerState(),
            // SOG-0606 : les écritures refusées par le navigateur (les dix dernières : code et texte brut, le texte brut ne va que là)
            writeFailures: writeFails.slice(),
            // SOG-0607 : les travaux tenus en mémoire seulement en ce moment (ce que le pilote perdrait en fermant la page)
            memoryOnly: memoryOnlyList()
          },
          aerodb: a ? {
            source: a.source,
            zones: Object.keys(a.published || {}),
            loaded: Object.keys(a.loaded || {}),
            missing: a.missing,
            error: a.error
          } : null
        };
      },
      // carte Design : jeux proposés, choix actuel, enregistrement (device/design.json, appliqué aussitôt) carte Design : hors ordinateur, pas de design d'ordinateur
      // (desktop) ; applied = design posé (standard quand le choix mémorisé est un design d'ordinateur et que l'appareil n'en est pas un)
      designs: () => DESIGNS.filter(d => !d.desktop || document.documentElement.classList.contains('f-desk')),
      design: () => ({
        ...design,
        applied: appliedDesign()
      }),
      saveDesign
    });
  }

  // ---------------------------------------------------------------- écrans de service (APP.screens, INTEGRATION § 13)
  const screenData = {}; // adaptateur de données de chaque écran de service, fait à sa première ouverture
  /** Écran de service s (une entrée d'APP.screens) : ses scripts chargés à la première ouverture, le niveau d'usage vérifié,
   *  puis son dessin (window.SogScreens[id].screen) avec son contexte ; rien si l'adresse a changé entre-temps. Le cadre
   *  ne connaît que la déclaration : aucun nom de service ici. */
  async function renderScreen(s, view) {
    const tok = navSeq,
      at = location.hash;
    try {
      for (const p of s.scripts || []) await script(p);
    } catch (e) {
      return notify(t(T.loadErr, {
        m: s.id,
        e: e.message || e
      }), 'err');
    }
    if (tok !== navSeq || location.hash !== at || !view.isConnected) return; // écran quitté pendant le chargement
    if ((s.level || 1) > level) return void(view.innerHTML = `<p class="f-card f-muted" data-screen-level="${esc(s.id)}">${esc(t(T.screenLevel))}</p>`);
    // ses routes du lanceur : toutes publiées par celui de ce poste (sa table, lue une fois), sinon un lanceur plus ancien,
    // dit ici plutôt qu'une « route inconnue » à chaque geste ; un lanceur sans table (plus ancien encore) : rien de vérifié
    if (s.launcher?.routes?.length && launcherHere && !launcherHere.lan) {
      const have = await launcherRoutes();
      if (tok !== navSeq || location.hash !== at || !view.isConnected) return;
      if (have && s.launcher.routes.some(r => !published(r, have))) return void(view.innerHTML =
        `<p class="f-card f-msg" data-kind="warn" data-screen-old="${esc(s.id)}">${esc(relaunch.screenOld())}</p>`);
    }
    const impl = window.SogScreens?.[s.id];
    if (typeof impl?.screen !== 'function') return notify(t(T.loadErr, {
      m: s.id,
      e: 'SogScreens'
    }), 'err');
    screenData[s.id] ||= FD.adapter({
      id: `screen-${s.id}`,
      reads: s.reads || [],
      writes: s.writes || []
    });
    return impl.screen(view, {
      t,
      lang,
      notify,
      ask,
      data: screenData[s.id],
      aerodb,
      level: () => level,
      launcher: () => launcherHere,
      // routes du lanceur déclarées par l'écran (launcher: { routes }), par le même client que les modules ; null sans lanceur sur ce poste (ou depuis un appareil appairé)
      ...(s.launcher ? {
        routes: () => {
          const c = launcherHere && !launcherHere.lan ? launcherClient() : null;
          return c ? c.forModule(s.launcher, {
            author: () => identity.trigram || ''
          }) : null;
        }
      } : {}),
      // le transport GitHub de l'appareil (head, tree, commit), seulement si la déclaration le demande ; jamais le jeton
      ...(s.github ? {
        github: () => FD.github.config() ? FD.github() : null,
        githubInfo: () => {
          const c = FD.github.config();
          return c ? {
            repo: c.repo,
            branch: c.branch || 'main'
          } : null;
        }
      } : {})
    });
  }

  // ---------------------------------------------------------------- position réelle pendant un vol démarré
  // actif tant que pilot/<tri>/current_flight.json porte started (remis à null par l'annulation de fuel ou
  // l'enregistrement du compte rendu), démarré il y a moins de 24 h (un vol oublié ne garde pas le GPS allumé), quel que
  // soit le module ouvert ; sources, dans l'ordre :
  //   0. page servie par un lanceur : le simulateur de ce poste (GET /__setup/sim/position, toutes les 5 s : X-Plane 12
  //      puis Little Navmap, tools/sim_position.py), source 'xplane' ou 'lnm' ; le GPS et le réseau attendent tant
  //      qu'il a donné une position il y a moins de 15 s ;
  //   1. GPS de l'appareil (watchPosition) : permission demandée seulement par un geste (pastille de l'en-tête,
  //      ctx.live.enable()), jamais au démarrage ; ensuite repris de lui-même si le navigateur l'accorde déjà ;
  //   2. réseau, sans GPS récent : session en ligne du pilote, IVAO (whazzup public, VID de l'identité) puis VATSIM (flux
  //      de données, CID) par ctx.net — toutes les 15 s avec un lanceur (relais), toutes les 60 s en appel direct (0,7 à
  //      1,7 Mo par appel sur un téléphone) ; 3. rien.
  // Écrit progress.actual = { at, lat, lon, altFt, gsKt, iasKt, trackDeg, source, … } dans le vol courant (ce seul champ, by
  // 'frame'), au plus une fois par 10 s et seulement si la position a bougé (30 m, 50 ft) ; aucune synchronisation forcée
  // (la file locale et la synchronisation habituelle suffisent). La trace volée (frame/lib/trail.js : un point par NM ou
  // par minute, virages gardés, 500 points au plus) reste sur l'appareil : device/trail.json, jamais synchronisée ni dans
  // une sauvegarde (décision de l'utilisateur du 30 oct.), lue par les modules avec ctx.live.trail().
  const TRAIL_DOC = 'device/trail.json';
  let trailWatch = null,
    liveTrail = {
      from: '',
      trail: []
    };
  /** Trace de l'appareil relue (document device/trail.json) : { from: started.at, trail } ; vide si illisible. */
  const trailFrom = doc => doc && typeof doc.from === 'string' && Array.isArray(doc.trail) ? {
    from: doc.from,
    trail: doc.trail
  } : {
    from: '',
    trail: []
  };
  const LIVE_WRITE = 10e3,
    LIVE_SIM = 5e3,
    LIVE_SIM_TIMEOUT = 8e3, // SOG-0622 : une requête au simulateur qui ne répond pas est abandonnée ; le tour suivant part quand même
    LIVE_LOST = 120e3, // SOG-0622 : sans relevé depuis 2 min, la position est dite perdue
    LIVE_SIM_FRESH = 15e3,
    LIVE_NET_RELAY = 15e3,
    LIVE_NET_DIRECT = 60e3,
    LIVE_GPS_FRESH = 30e3,
    LIVE_MAX_AGE = 24 * 3600e3;
  const liveData = FD.adapter({
    id: 'frame-live',
    reads: ['pilot/'],
    writes: [{
      prefix: 'pilot/',
      merge: 'record'
    }]
  });
  let live = {
      active: false,
      source: '',
      last: null
    },
    liveGps = false, // choix de l'appareil : utiliser le GPS (device/live.json)
    gpsState = 'off', // off, asking, on, denied, unavailable
    gpsWatch = null,
    gpsPoll = null, // relève toutes les 10 s en plus des mesures que le navigateur envoie de lui-même
    gpsAt = 0,
    simAt = 0, // dernière position du simulateur de ce poste
    simTimer = null,
    netTimer = null,
    flightPath = '',
    unwatchFlight = null,
    lastWrite = null,
    liveLater = null; // écriture différée (position venue moins de 10 s après la précédente)
  const flightPathOf = () => `pilot/${identity.trigram || 'ANON'}/current_flight.json`;
  // ce dont le vol a BESOIN (frame/lib/need_flight.js, K3071 ; la règle de l'utilisateur du 23 déc. : « un pays se lit dès qu'un vol en a besoin ») : chaque lecture du vol courant va à la veille, qui appelle UNE fois
  // `aerodb.reference.need` puis `take` quand ce que le vol demande a CHANGÉ ; jamais à la touche, jamais pour l'exemple, rien sans les deux fonctions (le détail : need_flight.js, needFeeder)
  let needF = null;
  const needFeed = f => (needF ||= import(new URL('frame/lib/need_flight.js?v=0', ROOT).href).then(NF => NF.needFeeder({
    aerodb: () => aerodb,
    root: ROOT
  }), () => null)).then(feed => feed?.(f, identity.home));
  /** Vol démarré (started non nul), il y a moins de 24 h. */
  const flying = f => !!f?.started?.at && Date.now() - Date.parse(f.started.at) < LIVE_MAX_AGE;
  /** Suit le vol courant du trigramme (rebranché quand l'identité change). */
  function liveWatch() {
    const p = flightPathOf();
    if (p === flightPath) return liveCheck();
    unwatchFlight?.();
    flightPath = p;
    unwatchFlight = liveData.watch(p, () => liveCheck());
    liveCheck();
  }
  /** Démarre ou arrête le service selon le vol courant. */
  async function liveCheck() {
    const cur = await liveData.get(flightPath).catch(() => null),
      on = flying(cur);
    lastFlight = cur;
    // le terrain habituel entre dans la veille avec le vol : une lecture de l'identité (loadDevice → liveWatch) la relance aussi
    needFeed(cur);
    paintStatus(); // la pastille du ⚙ et le bloc d'état suivent le vol courant
    // une position plus ancienne que le départ (vol précédent, laissée par un appareil qui n'a pas pu l'effacer) : remise à null, la carte ne la montre jamais au
    // nouveau départ comparée en instants (comme flying), jamais en texte : « …50Z » se range après « …50.400Z » et « 09:…+02:00 » après « 07:…Z » (SOG-0037)
    const stale = on && cur?.progress?.actual?.at && Date.parse(cur.progress.actual.at) < Date.parse(cur.started.at);
    if ((stale || !on) && cur?.progress?.actual) await clearActual(cur); // vol arrêté (ici ou ailleurs) : plus de position
    if (on && !live.active) {
      live = {
        active: true,
        source: '',
        last: null
      };
      lastWrite = null;
      await simTick(); // le simulateur d'abord : le GPS ne passe pas devant lui au démarrage
      if (live.active && liveGps && await gpsGranted()) gpsStart();
      netTick();
    } else if (!on && live.active) {
      live.active = false;
      gpsStop();
      clearTimeout(simTimer);
      clearTimeout(netTimer);
      clearTimeout(liveLater);
      lostStop();
    }
    paintLive();
  }
  /** Position réelle remise à null dans le vol courant (service arrêté : compte rendu enregistré, départ annulé, vol de
   *  plus de 24 h ; ou position d'avant le départ) : seul progress.actual, par la fusion commune. */
  async function clearActual(cur) {
    clearTimeout(liveLater);
    lastWrite = null;
    live.last = null;
    const CF = await import(new URL('frame/lib/current_flight.js', ROOT).href),
      // relu après l'attente, juste avant d'écrire : l'enregistrement lu plus tôt ramènerait la route d'avant une écriture de Carburant
      // (mise à jour perdue, R-F4 du 5 nov. 2026, F16)
      fresh = await liveData.get(flightPath).catch(() => null);
    // plus de position à retirer (déjà effacée ailleurs, enregistrement illisible) : rien à écrire, jamais l'ancienne lecture réécrite ;
    // le prochain changement du vol relance liveCheck
    if (!fresh?.progress?.actual) return;
    await liveData.put(flightPath, CF.merge(fresh, {
      progress: {
        actual: null
      }
    }, {
      progressKeys: ['actual'],
      by: 'frame'
    })).catch(e => console.warn('live', e));
  }
  /** Permission de position déjà accordée (aucune demande affichée). */
  async function gpsGranted() {
    try {
      return (await navigator.permissions?.query({
        name: 'geolocation'
      }))?.state === 'granted';
    } catch {
      return false;
    }
  }

  function gpsStart() {
    if (!navigator.geolocation || gpsWatch !== null) return;
    if (!window.isSecureContext) { // page en http depuis le réseau local : le navigateur refuserait sans rien demander
      gpsState = 'unavailable';
      notify(t(T.live.insecure), 'warn');
      return paintLive();
    }
    gpsState = 'asking';
    const got = p => {
      gpsState = 'on';
      gpsAt = Date.now();
      if (simFresh()) return paintLive(); // le simulateur de ce poste passe devant
      const c = p.coords;
      onFix('gps', {
        lat: c.latitude,
        lon: c.longitude,
        altFt: c.altitude == null ? null : Math.round(c.altitude * 3.28084),
        aglFt: null, // SOG-0447 : le GPS du navigateur ne donne ni la hauteur sol, ni « au sol », ni le cap vrai : inconnus
        onGround: null,
        headingDeg: null,
        gsKt: c.speed == null ? null : Math.round(c.speed * 1.943844),
        trackDeg: Number.isFinite(c.heading) ? Math.round(c.heading) : null
      });
    };
    // le navigateur n'envoie une mesure que s'il en a une nouvelle : une relève toutes les 10 s tient la cadence
    gpsPoll = setInterval(() => navigator.geolocation.getCurrentPosition(got, () => {}, {
      enableHighAccuracy: true,
      maximumAge: 5e3,
      timeout: 20e3
    }), LIVE_WRITE);
    gpsWatch = navigator.geolocation.watchPosition(got, e => {
      gpsState = e.code === 1 ? 'denied' : 'unavailable';
      if (e.code === 1) {
        gpsStop(gpsState);
        notify(t(T.live.denied), 'warn');
      }
      paintLive();
    }, {
      enableHighAccuracy: true,
      maximumAge: LIVE_WRITE,
      timeout: 30e3
    });
    paintLive();
  }

  function gpsStop(state = 'off') {
    if (gpsWatch !== null) navigator.geolocation.clearWatch(gpsWatch);
    clearInterval(gpsPoll);
    gpsPoll = null;
    gpsWatch = null;
    gpsState = state;
  }
  /** Le simulateur de ce poste a donné une position il y a moins de 15 s. */
  const simFresh = () => Date.now() - simAt < LIVE_SIM_FRESH;
  /** Simulateur de ce poste (page servie par un lanceur) : toutes les 5 s ; 204 : aucun simulateur, la main au reste. */
  async function simTick() {
    clearTimeout(simTimer);
    if (!live.active || !launcherHere) return;
    let p = null;
    try {
      const r = await launcherRequest('sim/position', {
        signal: AbortSignal.timeout?.(LIVE_SIM_TIMEOUT)
      });
      p = r?.status === 200 ? r.body : null;
      if (live.active && (p?.source === 'xplane' || p?.source === 'lnm')) {
        simAt = Date.now();
        onFix(p.source, {
          lat: p.lat,
          lon: p.lon,
          altFt: p.altFt ?? null,
          // SOG-0447 : hauteur au-dessus du sol, « au sol » et cap vrai tels que la source les donne ; null = inconnu (jamais 0 ni « en vol » par défaut)
          aglFt: Number.isFinite(p.aglFt) ? p.aglFt : null,
          onGround: typeof p.onGround === 'boolean' ? p.onGround : null,
          headingDeg: Number.isFinite(p.headingDeg) ? p.headingDeg : null,
          gsKt: p.gsKt ?? null,
          iasKt: p.source === 'xplane' && Number.isFinite(p.iasKt) ? p.iasKt : null,
          trackDeg: p.trackDeg ?? null
        });
      }
    } catch {
      /* lanceur fermé : nouvel essai au tour suivant */
    }
    if (live.active) simTimer = setTimeout(simTick, CAD?.delay(p) ?? LIVE_SIM);
  }
  /** Session en ligne du pilote, sans simulateur ni GPS récents : IVAO puis VATSIM, lus dans la copie UNIQUE du cadre (frame/lib/net_feeds.js : la période de l'éditeur, aucune demande page cachée, l'écart qui
   *  grandit après un échec). Le tour revient toutes les 15 s avec un lanceur, 60 s en appel direct, et s'arrête page cachée (la visibilité le relance). */
  async function netTick() {
    clearTimeout(netTimer);
    if (!live.active) return;
    if (!simFresh() && Date.now() - gpsAt > LIVE_GPS_FRESH) try {
      const fix = await window.FrameFeeds.of(net).pilotFix(identity, {
        one: document.visibilityState === 'hidden'
      });
      if (fix && !simFresh() && Date.now() - gpsAt > LIVE_GPS_FRESH) onFix(...fix);
    } catch (e) {
      console.warn('live', e);
    }
    const every = window.FrameFeeds.rhythm({
      visible: document.visibilityState !== 'hidden',
      map: current?.id === 'maps' || pane?.id === 'maps',
      launcher: !!launcherHere,
      started: flying(lastFlight) // les 24 h : jugées à chaque tour (aucune minuterie de plus)
    }).every;
    netTimer = every ? setTimeout(netTick, every) : null;
  }
  /** Distance en mètres entre deux points (haversine). */
  const metres = (a, b) => {
    const r = Math.PI / 180,
      s = Math.sin((b.lat - a.lat) * r / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lon - a.lon) * r / 2) ** 2;
    return 2 * 6371e3 * Math.asin(Math.sqrt(s));
  };
  // SOG-0447 : l'abonnement aux relevés (ctx.live.watch) — UN abonnement du cadre vaut mieux qu'une minuterie par module : chaque relevé valide, au rythme où le cadre le reçoit (toutes les 5 s du simulateur), est
  // remis à chaque abonné (une copie gelée) ; un abonné qui lève ne gêne ni les autres ni le cadre ; au plus WATCH_MAX abonnés ; le démontage du module (life) désabonne.
  const WATCH_MAX = 50,
    fixWatchers = new Set();

  function watchFixes(fn, life) {
    if (typeof fn !== 'function' || fixWatchers.size >= WATCH_MAX || life?.aborted) return () => {};
    const w = {
      fn,
      life
    };
    fixWatchers.add(w);
    const off = () => fixWatchers.delete(w);
    life?.addEventListener?.('abort', off, {
      once: true
    });
    return off;
  }
  // SOG-0622 : « Position perdue » — le vol est démarré, le suivi actif, un relevé est déjà venu, et plus aucun depuis LIVE_LOST : le cadre le dit, sur tout écran (notify, clé live-lost), UNE fois par
  // épisode ; la note est retirée dès qu'un relevé revient. Le lanceur ne rend une position que d'une lecture faite avec des id frais (sinon 204) : « pas de relevé » dit la vérité, un avion à l'arrêt qui
  // répond n'est jamais « perdu ». Un seul minuteur, réarmé à chaque relevé valide (réagit à une ABSENCE d'événement : il n'y a pas d'autre moyen de la voir).
  let lostTimer = 0,
    lostTold = false,
    fixAt = 0,
    writeTold = false; // « Trace du vol non enregistrée » dite pour cet épisode d'écriture

  function fixSeen() {
    fixAt = Date.now();
    if (lostTold) {
      lostTold = false;
      dismissNote('live-lost');
    }
    armLost();
  }
  /** Le minuteur de « Position perdue » : jamais dit page cachée (une pause n'est pas une perte) ; au retour à l'écran il repart de zéro, après la lecture qui revient d'abord. */
  function armLost() {
    clearTimeout(lostTimer);
    lostTimer = setTimeout(() => {
      lostTimer = 0;
      if (!live.active || lostTold || document.visibilityState === 'hidden') return;
      lostTold = true;
      notify(t(T.live.lost, {
        n: Math.max(2, Math.round((Date.now() - fixAt) / 6e4))
      }), 'warn', {
        key: 'live-lost'
      });
    }, LIVE_LOST);
  }

  function lostStop() {
    clearTimeout(lostTimer);
    lostTimer = 0;
    if (lostTold) dismissNote('live-lost');
    lostTold = false;
    writeTold = false;
  }
  /** Nouvelle position : gardée, montrée, écrite au plus une fois par 10 s si elle a bougé. */
  async function onFix(source, pos) {
    // position nulle (0°, 0° : pilote en cours de connexion) ou illisible : ignorée
    if (!live.active || !Number.isFinite(pos.lat) || !Number.isFinite(pos.lon) || (Math.abs(pos.lat) < .01 && Math.abs(pos.lon) < .01))
      return;
    const a = {
      at: new Date().toISOString(),
      iasKt: null, // SOG-0048 : la vitesse indiquée (Badin), que seul X-Plane donne ; null = inconnue, jamais 0 par défaut
      ...pos,
      source
    };
    live.source = source;
    live.last = a;
    fixSeen();
    paintLive();
    if (fixWatchers.size) {
      const frozen = Object.freeze({
        ...a
      });
      for (const w of [...fixWatchers]) try {
        if (w.life && heldLives.has(w.life)) { // page suspendue : rien ne lui est remis, le dernier relevé l'attend à la reprise
          w.missed = frozen;
          continue;
        }
        w.fn(frozen);
      } catch (e) {
        console.warn('live.watch', e); // un abonné en échec ne gêne ni les autres ni le suivi
      }
    }
    const moved = !lastWrite || metres(lastWrite, a) > 30 || Math.abs((a.altFt ?? 0) - (lastWrite.altFt ?? 0)) >= 50;
    if (!moved) return;
    // au plus une écriture par 10 s : une position venue trop tôt est écrite à la fin du délai (la plus récente)
    const wait = lastWrite ? LIVE_WRITE - (Date.now() - lastWrite.t) : 0;
    if (wait > 0) {
      clearTimeout(liveLater);
      liveLater = setTimeout(() => live.last === a && onFix(source, pos), wait);
      return;
    }
    const prevWrite = lastWrite;
    lastWrite = {
      ...a,
      t: Date.now()
    };
    try {
      await writeFix(a);
      writeTold = false;
    } catch (e) {
      // SOG-0622 : l'écriture a échoué (IndexedDB fermée, disque plein) : « écrite » ne doit pas rester vrai, le prochain relevé la retente ; l'échec est dit, une fois par épisode, sans le texte du navigateur
      lastWrite = prevWrite;
      if (!writeTold) {
        writeTold = true;
        notify(writeFailText(e, t(T.live.notSaved), flightPath), 'warn', {
          key: 'live-write'
        });
      }
    }
  }
  /** Écrit la position `a` dans le vol courant (la fusion commune, relue juste avant) et dans la trace de l'appareil ; lève si une écriture échoue. */
  async function writeFix(a) {
    const cur = await liveData.get(flightPath).catch(() => null);
    if (!flying(cur)) return;
    // fusion commune du vol courant (frame/lib/current_flight.js) : relu juste avant, seul progress.actual remplacé (la position seule : une trace d'avant le 30 oct. y
    // est retirée) ; la trace de l'appareil continue seulement pour ce départ (from = started.at, à l'identique : deux écritures d'une même heure, en Z et en +02:00,
    // ne se comparent pas comme des chaînes), et reprend une fois celle qu'un enregistrement d'avant portait pour ce même départ
    const [CF, TR] = await Promise.all([import(new URL('frame/lib/current_flight.js', ROOT).href), import(new URL('frame/lib/trail.js',
        ROOT).href)]),
      prev = cur.progress?.actual,
      base = liveTrail.from === cur.started.at ? liveTrail.trail : prev?.trailFrom === cur.started.at && Array.isArray(prev.trail) ?
      prev.trail : [];
    liveTrail = {
      from: cur.started.at,
      trail: TR.next(base, a, cur.started.at)
    };
    await own.put(TRAIL_DOC, {
      ...liveTrail,
      updated_at: a.at
    });
    // relu juste avant d'écrire (après les attentes ci-dessus) : seul progress.actual change, la route et le niveau écrits entre-temps
    // par Carburant ou la Carte restent (mise à jour perdue, R-F4 du 5 nov. 2026, F16)
    const fresh = await liveData.get(flightPath).catch(() => null);
    if (!flying(fresh)) return;
    await liveData.put(flightPath, CF.merge(fresh, {
      progress: {
        actual: {
          ...a
        }
      }
    }, {
      progressKeys: ['actual'],
      by: 'frame'
    }), {
      quiet: true // toutes les 10 s : pas un commit à chaque fois, le passage de fond l'emporte
    });
  }
  /** ctx.live : état, source, dernière position, trace volée de l'appareil, et le GPS de l'appareil (activé par un geste,
   *  gardé sur l'appareil). */
  function liveApi(life = null) {
    return {
      /** (SOG-0447) Appelle fn(relevé) à chaque relevé valide (une copie gelée) ; rend la fonction qui désabonne ; le démontage du module désabonne de lui-même. */
      watch: fn => watchFixes(fn, life),
      /** (SOG-0753) Demande la cadence rapide des relevés du simulateur ({ everyMs }, 1 à 5 s) : le cadre l'applique au sol en mouvement, page visible ; rend la levée (aussi faite au démontage). */
      want: o => CAD?.want(o, life) ?? (() => {}),
      wanted: () => CAD?.wanted() ?? 0,
      watchers: () => fixWatchers.size,
      status: !live.active ? 'off' : live.source ? 'tracking' : 'waiting',
      source: live.source,
      sourceName: LIVE_NAMES[live.source] ||
        '', // SOG-0617 : le nom propre de la source (X-Plane, Little Navmap, GPS, IVAO, VATSIM), le même dans les quatre langues ; '' sans source
      last: live.last,
      // trace du vol en cours, sur cet appareil seulement : { from: started.at, trail: [[lat, lon, altFt, s], …] } ou null
      trail: () => liveTrail.from ? {
        from: liveTrail.from,
        trail: liveTrail.trail.slice()
      } : null,
      gps: gpsState,
      enable: async () => {
        liveGps = true;
        await own.put('device/live.json', {
          gps: true,
          updated_at: new Date().toISOString()
        });
        if (live.active) gpsStart();
        paintLive();
      },
      disable: async () => {
        liveGps = false;
        await own.put('device/live.json', {
          gps: false,
          updated_at: new Date().toISOString()
        });
        gpsStop();
        // la dernière position GPS reste lisible (last), mais la source n'est plus le GPS
        if (live.source === 'gps') live.source = '';
        gpsAt = 0;
        netTick();
        paintLive();
      }
    };
  }
  // nom de chaque source dans la pastille (noms propres, les mêmes dans les quatre langues)
  const LIVE_NAMES = {
    xplane: 'X-Plane',
    lnm: 'Little Navmap',
    gps: 'GPS',
    ivao: 'IVAO',
    vatsim: 'VATSIM'
  };
  /** Pastille « Lanceur de <poste> » : la page vient du lanceur d'un autre poste du réseau local (son data/, son
   *  simulateur, son relais) ; écrite seulement si elle change. */
  function paintHost() {
    const b = $('fHost'),
      show = !!launcherHere?.lan;
    if (!b) return;
    if (b.hidden === show) b.hidden = !show;
    if (!show) return;
    const h = launcherHere.host || location.hostname,
      html = `${Icons?.svg('link') || ''}<span>${esc(t(T.host, { h }))}</span>`,
      title = t(T.hostTitle, {
        h
      });
    if (b.innerHTML !== html) b.innerHTML = html;
    if (b.title !== title) b.title = title;
  }
  /** Accès des appareils du réseau local, réglé depuis ce poste (GET / POST /__setup/lan du lanceur) : { on, urls,
   *  code, devices, host }. */
  async function lanCall(body) {
    const r = await launcherRequest('lan', body ? {
      json: body
    } : {});
    if (!r || r.status >= 400) throw new Error(`lan ${r ? r.status : 'offline'}`);
    return r.body;
  }
  /** Pastille de l'en-tête pendant un vol : la source (X-Plane, Little Navmap, GPS, IVAO, VATSIM, — en attente) ;
   *  bascule du GPS de l'appareil. */
  function paintLive() {
    paintStatus(); // la position réelle est une ligne du bloc d'état (téléphone)
    const b = $('fLive');
    if (!b) return;
    const show = live.active;
    if (b.hidden === show) b.hidden = !show;
    if (!show) return;
    const src = live.source ? LIVE_NAMES[live.source] || live.source.toUpperCase() : '—',
      html = `${Icons?.svg('pin') || ''}<span>${esc(src)}</span>`,
      title = (live.last ? t(T.live.title, {
        s: src,
        t: tz('fmtZ', live.last.at)
      }) : t(launcherHere ? T.live.waitingSim : T.live.waiting)) + ' — ' + t(gpsWatch !== null ? T.live.gpsOff : T.live.gpsOn),
      on = gpsWatch !== null;
    if (b.innerHTML !== html) b.innerHTML = html;
    if (b.title !== title) b.title = title;
    if (b.getAttribute('aria-pressed') !== String(on)) b.setAttribute('aria-pressed', String(on));
  }

  // ---------------------------------------------------------------- icônes (frame/lib/icons.js)
  let Icons = null;
  /** Icône au trait d'un nom (menu, en-tête) ; sans le jeu d'icônes : le nom tel quel, en caractère décoratif. */
  const icon = name => Icons?.svg(name) || `<span aria-hidden="true">${esc(name ? '•' : '')}</span>`;
  /** Icône d'un bouton de l'en-tête (posée au démarrage, seulement si elle change). */
  const headIcon = (id, name) => {
    const b = $(id),
      html = Icons?.svg(name);
    if (b && html && b.innerHTML !== html) b.innerHTML = html;
  };

  // ---------------------------------------------------------------- impression : sections repliées ouvertes le temps
  // d'imprimer (réaction à l'événement, refermées ensuite)
  let printOpened = [];
  window.addEventListener('beforeprint', () => {
    printOpened = [...document.querySelectorAll('#fView details:not([open])')];
    for (const d of printOpened) d.open = true;
  });
  window.addEventListener('afterprint', () => {
    for (const d of printOpened) d.open = false;
    printOpened = [];
  });

  // ---------------------------------------------------------------- démarrage
  let aerodb = null,
    configured = null; // transport branché (missing : usages d'échange sans moyen d'échange ici)
  const LAUNCHER_SEEN = 'sog.launcher.seen',
    DETECT_WAIT_MS = 600;
  /** Le dernier état connu du lanceur de cette adresse (SOG-0133) : l'objet de détection, null (« pas de lanceur » vu), ou undefined (jamais vu, ou page hors http). */
  function readLauncherSeen() {
    if (location.protocol !== 'http:') return undefined;
    try {
      const v = JSON.parse(localStorage.getItem(LAUNCHER_SEEN) || 'null');
      if (v === null) return undefined;
      if (v && v.none === true) return null;
      // les empreintes du code que le lanceur sert ne sont jamais reprises du passé : le cartouche « Version ancienne » (SOG-0168, SOG-0407) ne se fonde que sur la détection du moment
      return v && typeof v === 'object' && typeof v.host === 'string' && typeof v.data === 'boolean' ? {
        ...v,
        app: '',
        suite: ''
      } : undefined;
    } catch {
      return undefined;
    }
  }
  /** Garde le résultat de la détection pour le prochain démarrage (écrit seulement s'il change). */
  function keepLauncherSeen(found) {
    if (location.protocol !== 'http:') return;
    try {
      const v = JSON.stringify(found || {
        none: true
      });
      if (localStorage.getItem(LAUNCHER_SEEN) !== v) localStorage.setItem(LAUNCHER_SEEN, v);
    } catch {
      /* stockage indisponible : le prochain démarrage attendra la détection */
    }
  }
  async function boot() {
    if (window.sogLostScripts?.length) await import(`${ROOT}frame/lib/classic_replay.js`).then(m => m.replayLost()).catch(console.warn);
    if (window.FrameJobsView) APPS.maintenance.links.push(...window.FrameJobsView.railLinks);
    noteLoad();
    try {
      Icons = await import(new URL('frame/lib/icons.js', ROOT).href);
    } catch (e) {
      console.warn('frame/lib/icons.js', e);
    }
    PLURAL = await import(new URL('frame/lib/plural.js', ROOT).href).catch(() => null);
    KM = await import(new URL('frame/lib/mission_categories.js', ROOT).href).catch(() => null);
    headIcon('fHelp', 'help');
    headIcon('fSignal', 'bug');
    headIcon('fDevice', 'settings');
    document.title = `${t(APP.name)} — SOG`;
    $('fName').textContent = t(APP.name);
    // identité de l'application (icône dans sa teinte, posée à la source) et sélecteur d'application
    $('fAppIco').style.setProperty('--f-app-tint', APP.tint ||
      ''
    ); // la teinte de l'application : un jeton ; l'icône de l'en-tête la prend (frame.css), sauf là où un design a son encre (Swiss, Metro : SOG-0276)
    paintAppIcon(); // le logo de la compagnie pour Compagnie, sinon l'icône teintée
    $('fApp').title = t(T.appSwitch);
    $('fApp').onclick = toggleAppPop;
    $('fCo').onclick = toggleCoPop; // la puce de la compagnie : sa liste (SOG-0213)
    paintFavicon();
    paintStatus();
    $('fHelp').setAttribute('aria-label', t(T.help));
    $('fHelp').title = t(T.help);
    $('fHelp').onclick = openHelp;
    $('fSignal').setAttribute('aria-label', t(T.report));
    $('fSignal').title = t(T.report);
    $('fSignal').onclick = openSignal;
    paintSignal();
    $('fDevice').onclick = () => {
      if (over && ['settings', 'device'].includes(over.id)) return leaveOver();
      location.hash = '#settings';
    };
    // Échap (INTEGRATION § 9.4), dans l'ordre : ce que le module a ouvert (il prend la touche : preventDefault), le popover du
    // groupe, l'écran du cadre ouvert par-dessus, le plein écran ; une fenêtre de question ouverte la garde pour elle. Écouté
    // sur window, donc après les écouteurs du module (sur son élément ou sur document) : une touche déjà prise est ignorée
    window.addEventListener('keydown', e => {
      if (e.key !== 'Escape' || e.defaultPrevented || document.querySelector('.f-modal')) return;
      if (tabPop) closeTabPop(true);
      else if (over) leaveOver();
      else if (full) setFull(false);
      else return;
      e.preventDefault();
    });
    $('fPane').onclick = () => togglePane();
    $('fLive').onclick = () => gpsWatch !== null ? liveApi().disable() : liveApi().enable();
    $('fBack').onclick = () => {
      const o = origin;
      if (!o) return;
      viaMenu = true; // un retour n'appelle pas de retour vers l'écran quitté
      if (o.back && history.length > 1) history.back();
      else location.hash = o.hash;
    };
    // un verbe de la colonne ou un onglet de la barre : un choix dans le menu, pas un passage entre modules (pas de « ← » vers l'écran quitté) ; la même adresse que
    // l'actuelle ne change rien, elle ne note donc rien (second toucher sur l'onglet choisi : le popover du groupe, ou rien ; il remplace la navigation, qui perdrait
    // la suite de l'adresse)
    $('fTabs').addEventListener('click', e => {
      const a = e.target.closest('a'),
        tb = a && APP.tabs.find(x => x.id === a.dataset.tab);
      if (!tb || a.getAttribute('aria-current') !== 'page' || over) return;
      e.preventDefault();
      if (tb.modules) toggleTabPop(a, tb);
    });
    for (const nav of [$('fMenu'), $('fTabs')]) nav.addEventListener('click', e => {
      const a = e.target.closest('a');
      if (a && !e.defaultPrevented && a.getAttribute('href') !== location.hash) viaMenu = true;
    });
    // écran devenu étroit : volet démonté (son état reste gardé) ; redevenu large : rouvert s'il l'était
    const onWidth = () => {
      const entry = APP.modules.find(m => m.id === current?.id);
      if (!wide.matches) closePane();
      else if (entry && !pane) {
        const want = paneWanted(entry);
        if (want && want !== entry.id) openPane(entry, want);
      }
      paintPaneButton(entry || null);
    };
    wide.addEventListener('change', onWidth);
    wideAuto.addEventListener('change', onWidth);
    $('fWho').onclick = () => location.hash = '#settings?card=identity';
    $('fUnsaved').onclick = () => memoryHeld.forEach((it, i) => notify(unsavedNote(it),
      'err', { // SOG-0607 : la phrase complète, une note par travail
        key: `unsaved-${i}`
      }));
    // un passage qui a lu l'arbre du dépôt peut y trouver un pilot/ANON/ d'avant la règle : repris aussi
    let anonSync = '';
    FD.onStatus(s => {
      if (!s.lastSync || s.lastSync === anonSync || !identity.trigram) return;
      anonSync = s.lastSync; // une fois par passage réussi, jamais à chaque écriture
      adoptAnon();
    });
    // le cartouche « Version ancienne » : recharge (page plus ancienne que le lanceur), ou prend la version suivante prête (appareil sans lanceur)
    $('fStale').onclick = () => $('fStale').dataset.go === 'update' ? reloadNewVersion() : selfNavigate('reload: stale cartouche', () =>
      location.reload());
    window.addEventListener('resize', fitStale);
    $('fSync').onclick = async () => {
      if (over?.id === 'conflicts') return leaveOver();
      if (/^work/.test($('fSync').dataset.state) && JP()?.go()) return;
      const s = await FD.status();
      if (s.conflicts) location.hash = '#conflicts';
      else syncNow();
    };
    LC = await import(new URL('frame/lib/launcher.js?v=0', ROOT).href).catch(e => (console.warn('launcher', e), null));
    // SOG-0133 : le cadre se dessine TOUT DE SUITE avec le dernier état connu du lanceur (gardé sur l'appareil) quand c'est un lanceur, pendant que la détection (GET /__setup/status, lente par un relais ou un téléphone)
    // continue derrière ; seule une différence (lanceur arrêté, autre, plus à jour) rebranche le transport après coup.
    // SOG-0603 : le cadre ne décide JAMAIS « sans lanceur » parce que le démarrage a fini le premier : sans lanceur connu (jamais vu, ou « aucun » gardé), il attend la RÉPONSE de la détection,
    // au plus 600 ms. Un hôte statique répond non en une requête (quelques ms) ; en https il n'y en a aucune. Si le lanceur répond après la borne, l'écran ne se redessine pas sous les mains du pilote :
    // une notification propose de recharger.
    const seen = readLauncherSeen(),
      detectP = detectLauncher();
    let detectLate = false;
    launcherHere = seen ? seen : await Promise.race([detectP, new Promise(r => setTimeout(() => {
      detectLate = true;
      r(null);
    }, DETECT_WAIT_MS))]);
    let bootLoaded;
    const bootLoadedP = new Promise(r => bootLoaded = r);
    detectP.then(async found => {
      keepLauncherSeen(found);
      await bootLoadedP;
      const same = (x, y) => JSON.stringify(x && {
        ...x,
        app: '',
        suite: ''
      }) === JSON.stringify(y && {
        ...y,
        app: '',
        suite: ''
      });
      const staleCheck = !!found && (found.app !== launcherHere
        ?.app || found.suite !== launcherHere?.suite
      ); // les empreintes du moment : le cartouche « Version ancienne » (SOG-0168, SOG-0407) les compare à celles de la page
      if (same(found, launcherHere)) {
        if (staleCheck) {
          launcherHere = found;
          readVersion();
          paintStatus();
          paintStale();
        }
        return;
      }
      const absent = !launcherHere; // l'écran a été monté sans lanceur : il ne le sait pas encore
      launcherHere = found;
      await loadDevice(); // le transport suit le lanceur trouvé
      readVersion();
      paintStatus();
      paintStale();
      if (absent && found && detectLate) notify(t(T.launcherFound), 'info', {
        key: 'launcher-found',
        action: {
          label: t(U.reload),
          run: () => selfNavigate('reload: launcher found after the first screen', () => location.reload())
        }
      });
    }).catch(() => {});
    await timeP; // les heures du cadre (synchronisation, pastilles) en UTC dès leur premier dessin
    await textP; // le pliage des textes, prêt pour SogFrame.text avant le premier écran
    await foldP; // le pli <details>, prêt pour SogFrame.fold avant le premier écran
    await themeP; // le thème, prêt pour SogFrame.theme avant le premier écran
    await loadDevice();
    bootLoaded();
    readVersion(); // en fond : la version de la suite, dernière ligne du bloc d'état
    await takeIvaoReturn(); // retour de l'OpenID d'IVAO : avant le premier routage (l'adresse est remplacée)
    // (accès réglé ou coupé dans un autre onglet : device/keys.json change et own.watch('device/'), plus bas, rebranche ici)
    // demande au navigateur de ne pas effacer le stockage du site (Safari le fait pour un site peu visité), au premier geste de
    // l'utilisateur et non au chargement : une demande de stockage pendant le démarrage décale les cartes (essai D7)
    document.addEventListener('pointerdown', () => navigator.storage?.persist?.().catch(() => {}), {
      once: true,
      passive: true
    });
    // aerodb : un service, une instance, lecteur = la couche de données (frame/aerodb/INTEGRATION.md § 3)
    try {
      // préfixes d'aerodb (base SIA, types, registre des aéronefs : fiches, flotte, référence) donnés par aerodb lui-même
      aerodb = window.AeroDB ? AeroDB.create({
        reader: FD.adapter(AeroDB.declaration()),
        access: () => dataAccess().set,
        // le lanceur du poste (fiches .lnmperf) : par le client du cadre, jamais par un fetch d'aerodb
        launcher: {
          request: launcherRequest,
          info: () => launcherHere,
          // travail long du lanceur (fetchProcedures : regen/job) : par le client du cadre, routes de la déclaration d'aerodb
          // (AeroDB.declaration().launcher) ; null sans lanceur ou sur un appareil appairé (INTEGRATION § 15.1)
          job: (route, body, opts) => (launcherHere?.lan ? null : launcherClient()?.forModule(AeroDB.declaration().launcher || {
            routes: []
          }, {
            author: () => identity.trigram || ''
          }).job(route, body, opts)) ?? Promise.resolve(null)
        }
      }) : null;
      aerodb?.on('state', syncBase);
      aerodb?.on('change', syncBase);
      aerodb?.on('change', readPublication);
      readPublication();
    } catch (e) {
      console.error(e);
    }
    FD.onStatus(s => {
      paintSync(s);
      // un seul utilisateur : la file devient le cache aussitôt (rien à envoyer)
      if (s.transport === 'local' && s.pending && !s.syncing) FD.sync({
        reason: 'local'
      });
    });
    // SOG-0409 : seulement un document que loadDevice lit le relance — avant, tout document écrit sous device/ (le brouillon du Signaler à chaque signe, la trace d'un vol) refaisait tout le chargement de l'appareil
    own.watch('device/', paths => paths.some(p => DEVICE_DOCS.has(p)) && loadDevice());
    airlineP = loadAirline(); // en fond : le premier module ne l'attend pas
    airlineData.watch('airline/', () => loadAirline(1e4));
    window.addEventListener('frame-data-airline', () =>
      loadAirline()); // un autre choix de compagnie (Réglages) : nom, site, logo suivent
    setInterval(() => FD.status().then(paintSync), 30e3); // « il y a 4 min » vieillit
    // le lanceur est revu chaque minute et au retour au premier plan : relancé en moins d'une passe, il change de version sans que la page l'apprenne (SOG-0215) ; parti, c'est dit (SOG-0692)
    setInterval(() => void(launcherHere && (!launcherDown || stopWanted.armed()) && recheckLauncher()),
      60e3); // arrêt voulu dans cet onglet : la veille de 8 s est coupée, celle-ci cherche le retour
    setTimeout(checkAsk, 4e3); // SOG-0347 : ce que le lanceur retient, dit dès le chargement puis chaque minute
    setInterval(checkAsk, 60e3);
    window.addEventListener('hashchange', route);
    window.navigation?.addEventListener('currententrychange', e => {
      cameFrom = e.from; // SOG-0458 : l'entrée quittée, pour la remettre si l'utilisateur refuse de quitter
    });
    // SOG-0458 : fermer l'onglet, recharger ou quitter la page avec des changements non enregistrés : l'avertissement du navigateur (son texte, pas le nôtre)
    window.addEventListener('beforeunload', e => {
      if (!unsavedNow() && !memoryHeld.size)
        return; // SOG-0607 : aussi tant qu'un module tient un travail en mémoire seulement (memoryOnly)
      e.preventDefault();
      e.returnValue = '';
    });
    infoData.watch('cache/', paths => {
      if (paths.some(p => /^cache\/[\w-]+\/status\.json$/.test(p))) readModuleLines();
      if (paths.includes(PENDING_REPORTS)) readPending();
      if (paths.includes(WEATHER_LEDGER)) readWeather();
    });
    readWeather();
    readModuleLines(), void reportsBack(true); // un signalement non envoyé : sa ligne du bloc d'état, sans le renvoyer (SOG-0717)
    readPending();
    watchTokens(); // l'expiration des jetons (SOG-0277) : en fond, une relecture par jour au plus
    window.addEventListener('online', async () => {
      FD.status().then(paintSync);
      // le réseau revient : une base lue sans réponse (hors ligne, au lancement) ou vide est relue à la prochaine question
      // `absent` aussi : un poste neuf (lanceur ici, rien de publié) qui retrouve le réseau doit construire (K2326)
      aerodb?.state().then(b => ['offline', 'unpublished', 'absent'].includes(b.state) && aerodb.refresh()).catch(() => {});
      // démarrée sans réseau : le lanceur est recherché de nouveau, le transport suit
      if (!launcherHere && (launcherHere = await detectLauncher())) loadDevice();
    });
    window.addEventListener('offline', () => FD.status().then(paintSync));
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible') {
        FD.status().then(paintSync), void reportsBack(); // téléphone rallumé : état du moment, et un signalement non envoyé repart
        if (launcherHere) void recheckLauncher();
        // au retour à l'écran : une lecture d'abord, le jugement « position perdue » ensuite
        if (live.active) {
          void netTick();
          if (fixAt) armLost();
        }
      }
    });
    offlineApp();
    levelsP = readLevels();
    startWatchers(); // SOG-0617
    FD.holdRules(levelsP); // la première synchronisation attend les règles de fusion de tous les modules
    FD.start();
    await landing();
    // SOG-0484 (2) : rechargée par Réglages ouverts sur un module : le module d'abord, l'écran ensuite, par-dessus
    const back = takeOver();
    if (!back) return void route();
    history.replaceState(history.state, '', back.under);
    await route();
    if (location.hash === back.under) location.hash = back.at; // le chemin d'un clic : hashchange → route → openOver
  }
  /** Maintenance s'ouvre sur l'assistant de l'administrateur (Réglages, #settings?card=assistant) tant que la compagnie
   *  n'est pas installée (§ 10.36, Réglages, 1er nov. 2026) : installée = data/ est un dépôt git avec un distant (lanceur :
   *  dataGit, puis l'adresse de GET sync-remote) et airline/settings.json porte un nom. Seulement à l'ouverture sans
   *  adresse (un écran demandé est servi tel quel), avec le lanceur de ce poste ; sans lui (site, appareil appairé), ou la
   *  compagnie pas lue à temps (3 s), Maintenance s'ouvre comme avant. L'adresse est remplacée : le retour arrière ne la
   *  rejoue pas. */
  async function landing() {
    if (APP.id !== 'maintenance' || parseHash().id || !launcherHere || launcherHere.lan) return;
    let installed = false;
    if (launcherHere.dataGit && (await launcherRequest('sync-remote'))?.body?.url) {
      const v = await Promise.race([airlineData.get(AIRLINE, {
        wait: true
      }).catch(() => null), new Promise(res => setTimeout(() => res(undefined), 3000))]);
      installed = v === undefined || !!airlineOf(v).name;
    }
    if (!installed) history.replaceState(null, '', `${location.pathname}${location.search}#settings?card=assistant`);
  }
  // ---------------------------------------------------------------- appli installable et hors ligne
  const U = {
    update: ['Nouvelle version de l’appli prête. Le vol en cours et les écritures en attente sont gardés au rechargement.',
      'A new version of the app is ready. The flight in progress and the pending writes are kept when reloading.',
      'Eine neue Version der App ist bereit. Der laufende Flug und die ausstehenden Schreibvorgänge bleiben beim Neuladen erhalten.',
      'Nueva versión de la aplicación lista. El vuelo en curso y las escrituras pendientes se conservan al recargar.'
    ],
    line: ['Nouvelle version disponible · Recharger', 'New version available · Reload', 'Neue Version verfügbar · Neu laden',
      'Nueva versión disponible · Recargar'
    ],
    reload: ['Recharger', 'Reload', 'Neu laden', 'Recargar']
  };
  /** Service worker du cadre (page servie en http(s), pas dans une coque native qui embarque déjà le code) : nouvelle
   *  version proposée au rechargement ; points d'entrée des modules de l'appli gardés dès la première visite. */
  function offlineApp() {
    if (!navigator.serviceWorker || !/^https?:$/.test(location.protocol)) return;
    navigator.serviceWorker.addEventListener('message', e => {
      if (e.data?.type !== 'sog-frame-update') return;
      update.ready = true;
      updChanged();
      paintStatus(); // la ligne « Nouvelle version disponible » du bloc d'état, et la pastille du ⚙
      sayUpdate(true);
    });
    // différée (✕), la note revient au prochain moment calme : retour de l'appli au premier plan (ici), changement de module (route) ; jamais de rechargement sans geste
    document.addEventListener('visibilitychange', () => document.visibilityState === 'visible' && sayUpdate());
    // orientation verrouillée en portrait en appli installée (V3_SPECIFICATION.md § 7.1, 24 oct 2026) : effective seulement avec le manifeste « orientation » ou la
    // coque Capacitor ; Safari ne l'honore pas, d'où la disposition en paysage (f-land, au début de ce fichier) ; en page de navigateur l'appel échoue et c'est attendu
    try {
      if (matchMedia('(display-mode: standalone)').matches) screen.orientation?.lock?.('portrait')?.catch?.(() => {});
    } catch {
      /* navigateur sans verrouillage */
    }
    navigator.serviceWorker.register(new URL('frame/sw.js', ROOT), {
      scope: new URL('frame/', ROOT).pathname
    }).then(() => navigator.serviceWorker.ready).then(async reg => reg.active?.postMessage({
      type: 'precache',
      urls: [...await moduleFiles(), ...await helpFiles()]
    })).catch(e => console.warn('service worker', e));
  }
  // ---- coupe-boucle des rechargements que le cadre déclenche lui-même (SOG-0209, « refresh en boucle ») : un rechargement ou une redirection de page
  // (version nouvelle, redirection d'une application à l'autre, écran déplacé) passe par selfNavigate, qui le note dans sessionStorage (il survit
  // au rechargement, pas à l'onglet fermé). Au troisième en dix secondes, un geste de l'utilisateur passe toujours, mais un rechargement SANS geste
  // (`auto`) est refusé : la page reste, le dit (notification) et garde la cause dans le diagnostic (page.reloads). Une redirection est « sans geste »
  // seulement quand elle est un maillon d'une chaîne : faite au PREMIER routage d'une page elle-même née d'une redirection du cadre (moins de 5 s) ; un
  // changement d'adresse fait dans la page (un bouton, « Préparer ce vol » trois fois de suite) ne l'est jamais (SOG-0209, régression N4 / N13 / N14).
  // Chaque chargement de page par rechargement (type « reload ») est noté aussi : trois en dix secondes dont le cadre n'est pas l'auteur (le navigateur,
  // un autre script) sont dits de même.
  const NAV_KEY = 'sog-frame-nav',
    NAV_WINDOW_MS = 10000,
    NAV_MAX = 3;
  let navStopped = null, // { cause, at } : la série arrêtée de cette page
    bootedBySelf = false, // cette page est née d'un rechargement ou d'une redirection du cadre (moins de 5 s)
    routed = false; // le premier routage de la page a eu lieu
  const routeLog = []; // les dernières adresses routées (diagnostic) : { t, h }
  const navLog = () => {
    try {
      return (JSON.parse(sessionStorage.getItem(NAV_KEY) || '[]') || []).filter(e => e && Date.now() - e.t < NAV_WINDOW_MS);
    } catch {
      return []; // stockage indisponible : pas de coupe-boucle, jamais d'erreur
    }
  };
  const navNote = e => {
    try {
      sessionStorage.setItem(NAV_KEY, JSON.stringify([...navLog(), e].slice(-8)));
    } catch {
      /* stockage indisponible */
    }
  };

  function navStop(cause) {
    navStopped = {
      cause,
      at: new Date().toISOString(),
      log: navLog()
    };
    console.warn('reload loop stopped:', cause, navStopped.log);
    notify(t(T.loop, {
      c: cause
    }), 'err', {
      key: 'reload-loop'
    });
  }
  /** Recharge la page sur le geste de l'utilisateur, par le cadre : noté comme un rechargement du cadre (le garde de boucle ne le prend pas pour un rechargement étranger, SOG-0484). */
  const reloadApp = cause => selfNavigate(String(cause || 'reload: user'), () => {
    noteOver();
    location.reload();
  });
  // SOG-0484 (2) : un écran du cadre (Réglages) ouvert par-dessus un module qui recharge la page la rouvre par-dessus le MÊME module : reloadApp note l'adresse
  // du module dessous et celle de l'écran (sa carte comprise) ; le chargement suivant, s'il arrive à cette adresse en moins de 30 s, monte d'abord le module
  // comme un routage ordinaire, puis ouvre l'écran par le chemin d'un clic (location.hash). La note sert une fois ; un autre rechargement n'en pose pas.
  const OVER_KEY = 'sog-frame-over',
    OVER_MS = 30000,
    // l'adresse d'un module de cette application : « #id » et une suite de requête simple, jamais un texte libre
    UNDER_RE = /^#([a-z][a-z0-9_-]{0,40})(?:\?[\w%=&.,:+-]{0,200})?$/;
  /** Au rechargement demandé par un geste : l'écran du cadre ouvert et le module dessous (rien sans les deux). */
  function noteOver() {
    try {
      if (over && current && isModule(current.id)) sessionStorage.setItem(OVER_KEY, JSON.stringify({
        t: Date.now(),
        under: over.returnHash,
        at: location.hash
      }));
      else sessionStorage.removeItem(OVER_KEY);
    } catch {
      /* stockage indisponible : la page rouvre l'adresse seule, comme avant */
    }
  }
  /** Au démarrage : la note de noteOver, prise une seule fois ; rendue seulement si elle a moins de 30 s, que la page est à son adresse et que les deux adresses
   *  sont valides (un module de cette application dessous, un écran du cadre dessus) ; null sinon. */
  function takeOver() {
    let n = null;
    try {
      n = sessionStorage.getItem(OVER_KEY);
      sessionStorage.removeItem(OVER_KEY);
      n = JSON.parse(n || 'null');
    } catch {
      return null; // stockage indisponible ou note illisible (déjà retirée)
    }
    if (!n || typeof n.under !== 'string' || typeof n.at !== 'string' || typeof n.t !== 'number') return null;
    const age = Date.now() - n.t,
      m = UNDER_RE.exec(n.under),
      at = UNDER_RE.exec(n.at);
    if (!(age >= 0 && age < OVER_MS) || !m || !at || n.at !== location.hash || !isModule(m[1]) || !SCREENS.includes(at[1])) return null;
    return {
      under: n.under,
      at: n.at
    };
  }

  /** Le cadre recharge ou redirige la page : go() est appelé, sauf pour un rechargement sans geste (auto) qui serait le troisième en dix secondes
   *  (ou après un arrêt) : rend false, la page reste. cause : technique, en anglais (« redirect: elsewhere missions → company »). */
  function selfNavigate(cause, go, {
    auto = false
  } = {}) {
    const before = navLog().filter(e => e.k === 'self').length;
    if (auto && (navStopped || before >= NAV_MAX - 1)) {
      if (!navStopped) navStop(cause);
      return false;
    }
    navNote({
      t: Date.now(),
      k: 'self',
      cause,
      auto
    });
    go();
    return true;
  }
  /** Ce que le diagnostic de la page en garde (et window.SogFrame.reloads) : la série arrêtée avec sa cause, les rechargements des dix dernières
   *  secondes, les dernières adresses routées. */
  const reloadsState = () => ({
    stopped: navStopped,
    recent: navLog(),
    routes: routeLog.slice(-10)
  });
  /** Au chargement : noté ; trois chargements en dix secondes : la série est dite (le cadre arrête alors ses rechargements sans geste). */
  function noteLoad() {
    let type = '';
    try {
      type = performance.getEntriesByType('navigation')[0]?.type || '';
    } catch {
      /* pas de chronologie de navigation */
    }
    bootedBySelf = navLog().some(e => e.k === 'self' && Date.now() - e.t < 5000);
    // SOG-0484 : un rechargement que le cadre a lui-même demandé (le choix de langue de Réglages) est celui d'une note « self » de moins de cinq secondes PAS ENCORE prise par un chargement :
    // chaque note ne sert qu'une fois (un rechargement du navigateur tout de suite après n'est pas le sien) ; le cadre a déjà sa propre garde (selfNavigate) pour ceux qu'il fait sans geste
    const before = navLog(),
      mine = [...before].reverse().find(e => e.k === 'self' && Date.now() - e.t < 5000 && !before.some(l => l.k === 'load' && l.of === e
        .t));
    navNote({
      t: Date.now(),
      k: 'load',
      type,
      ...(mine ? {
        own: true,
        of: mine.t
      } : {})
    });
    const log = navLog();
    if (log.filter(e => e.k === 'load' && e.type === 'reload' && !e.own).length >= NAV_MAX) {
      navStop(t(T
        .loopForeign, { // ceux que le cadre n'a pas demandés : le navigateur, un autre script (les siens ont leur garde, selfNavigate)
          type: type || 'unknown'
        }));
    }
  }
  /** Nouvelle version prête (le service worker l'a relue entière) : ready ; at : quand la note l'a dite la dernière fois. */
  const update = {
    ready: false,
    at: 0
  };
  /** La note « Nouvelle version » (une seule : même clé) ; reproposée au plus une fois toutes les 5 minutes tant que la
   *  nouvelle version n'est pas prise ; now : tout de suite (son arrivée). Jamais de rechargement automatique. */
  function sayUpdate(now = false) {
    if (!update.ready || (!now && Date.now() - update.at < 5 * 60e3)) return;
    update.at = Date.now();
    notify(t(U.update), 'info', {
      key: 'frame-update',
      action: {
        label: t(U.reload),
        run: reloadNewVersion
      }
    });
  }
  /** « Recharger » après une nouvelle version : un service worker en attente prend la main (controllerchange) ; sinon
   *  toutes les copies sont relues sans cache ; puis la page recharge (8 s au plus d'attente : recharge quand même). */
  async function reloadNewVersion() {
    const sw = navigator.serviceWorker,
      reg = await sw?.getRegistration(new URL('frame/', ROOT).pathname).catch(() => null),
      within = p => Promise.race([p, new Promise(r => setTimeout(r, 8e3))]);
    try {
      if (reg?.waiting) {
        const changed = new Promise(r => sw.addEventListener('controllerchange', r, {
          once: true
        }));
        reg.waiting.postMessage({
          type: 'skip-waiting'
        });
        await within(changed);
      } else if (sw?.controller) {
        const ch = new MessageChannel(),
          done = new Promise(r => ch.port1.onmessage = r);
        sw.controller.postMessage({
          type: 'refresh'
        }, [ch.port2]);
        await within(done);
      }
    } catch (e) {
      console.warn('reload', e);
    }
    selfNavigate('reload: new version', () => location.reload());
  }
  /** Fichiers de tous les modules de l'application, à garder dès l'installation (frame/lib/module_files.js). */
  const moduleFiles = async () => (await import(new URL('frame/lib/module_files.js', ROOT).href)).moduleFiles(APP, APPS, ROOT);

  window.SogFrame = {
    tutorial: () => startTutorial(true),
    APP,
    t,
    notify,
    launcherParts: () => [launcherJobs, () => `${launcherHere?.host}|${identity.trigram}`, launcherRequest, () => identity.trigram || '', launcherState],
    repaint: () => FD.status().then(paintSync).catch(() => {}),
    reportProblem: seed => reportProblem(
      seed), // SOG-0878 (essais, diagnostic) : comme ctx.reportProblem, l'écran d'origine étant le module courant
    dismissNote,
    writeFailure,
    writeFailText,
    writeFailures: () => writeFails.slice(), // SOG-0606 (diagnostic, tests) : une copie, jamais la liste vivante
    memoryOnly,
    memoryOnlyList,
    ask,
    askText,
    net,
    syncNow,
    reloads: reloadsState,
    reloadApp, // SOG-0484 (aussi donné à Réglages) : le rechargement demandé par un geste, noté par le cadre
    get fold() {
      return FLD; // frame/lib/fold.js (fold, wireFolds, foldOf, openFold), figé ; prêt avant le premier écran ; null si son chargement a échoué
    },
    get theme() {
      return THM; // frame/lib/theme.js (themeOf, resolveTone, onTheme), figé ; prêt avant le premier écran ; null si son chargement a échoué
    },
    get text() {
      return TXT; // frame/lib/text.js (stripMarks, foldUpper, foldLower, foldAlnum, wordsOf, slug), figé ; prêt avant le premier écran ; null si son chargement a échoué
    },
    unsaved: unsavedNow, // SOG-0458 (diagnostic, tests)
    longTasks: () => LT?.longState(),
    profiler: () => LT?.profilerState(),
    setProfiler: on => LT?.setProfiler(on),
    airline: () => airline,
    cutAccess,
    get aerodb() {
      return aerodb;
    },
    get live() {
      return liveApi();
    }
  };
  boot().then(() => JP()?.start(), e => window.sogBootFailed?.(
    e)); // SOG-0986 : un démarrage qui s'arrête ouvre la carte d'index.html (Détails, Copier le diagnostic)
})();
