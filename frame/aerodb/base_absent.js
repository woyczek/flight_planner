// V3 aerodb — « base absente » (les bêta-testeurs, l'ergonome, 14 déc. 2026) : UNE phrase et UN geste, les mêmes pour Données, Carburant et la Carte. Lu par AeroDB.baseAbsent().
(() => {
  'use strict';
  if (window.AeroDBBaseAbsent) return;
  const HERE = document.currentScript?.src; // l'adresse de ce fichier : la notice d'installation s'en déduit, https sur Pages
  const TEXT = {
    // au poste avec son lanceur : la base s'y construit
    here: ['Base aéronautique pas encore construite sur ce poste.', 'Aeronautical base not built yet on this computer.',
      'Luftfahrtbasis auf diesem Rechner noch nicht aufgebaut.',
      'Base aeronáutica aún no construida en este equipo.'
    ],
    // ailleurs (site, appli, appareil appairé) : dite sans geste
    elsewhere: ['Aucune base aéronautique : elle se construit sur un poste avec le lanceur.',
      'No aeronautical base: it is built on a computer with the launcher.',
      'Keine Luftfahrtbasis: Sie wird auf einem Rechner mit Starter erstellt.',
      'Ninguna base aeronáutica: se construye en un equipo con el lanzador.'
    ],
    // en ligne (ni lanceur ni accès réglé) : le devis marche (fiches d'exemple, terrains embarqués, ligne droite) ; le calcul d'une route (voies aériennes, départs et arrivées) se fait sur un ordinateur ; rien sur la météo tant qu'elle n'est pas établie (l'ergonome, 23 déc. 2026, à la place de « pour regarder »)
    online: [
      'Version en ligne : le devis marche ici, en ligne droite. Pour calculer une route, avec les voies aériennes, les départs et les arrivées, installez la suite sur un ordinateur.',
      'Online version: the quote works here, in a straight line. To calculate a route, with the airways, the departures and the arrivals, install the suite on a computer.',
      'Online-Version: Die Berechnung funktioniert hier als Luftlinie. Um eine Route zu berechnen, mit den Luftstraßen sowie den Abflug- und Anflugverfahren, installieren Sie die Suite auf einem Computer.',
      'Versión en línea: el cálculo funciona aquí, en línea recta. Para calcular una ruta, con las aerovías, las salidas y las llegadas, instale la suite en un ordenador.'
    ]
  };
  // le geste en ligne : la notice d'installation (elle n'existe qu'en français et en anglais : de et es l'ouvrent en anglais, et le disent)
  const HOW = ['Comment installer la suite', 'How to install the suite', 'So installieren Sie die Suite (auf Englisch)',
    'Cómo instalar la suite (en inglés)'
  ];
  const NOTICE = ['fr', 'en', 'en', 'en'].map(l => HERE ? new URL(`../../docs/tutorial/installation.${l}.html`, HERE).href : `docs/tutorial/installation.${l}.html`);
  const BUILD = ['Construire une base', 'Build a base', 'Eine Basis aufbauen', 'Construir una base'];
  // le geste : Données (application Maintenance), le choix du pays montré — SEULEMENT si Données est ouvert au niveau de l'appareil (le 3, Complet : `dataClosed`) ; sinon le geste se fait sur place, ou c'est « Indiquer mon terrain habituel »
  const HREF = '?app=maintenance#data?base=build';
  // le geste d'un poste avec lanceur et SANS terrain habituel (l'ergonome, 21 déc. 2026) : Réglages › Identité, le champ « Terrain habituel » (adresse du cadre, K2308)
  const HOME_HREF = '#settings?card=identity&field=home';
  const HOME = ['Indiquer mon terrain habituel', 'Set my home aerodrome', 'Meinen Heimatflugplatz angeben',
    'Indicar mi aeródromo habitual'
  ];
  const NB = '\u202f'; // l'espace fine insécable du français avant les deux-points (écrite à la source)

  // le bloc complet (`baseAbsent({ home })`) : les états du poste avec sa base, du plus simple au plus long ; les mots sont ceux de l'ergonome (15 captures, 21 déc. 2026)
  const W = {
    building: p => p ? [`Base aéronautique en construction${NB}: ${p[0]} pays sur ${p[1]}…`, `Aeronautical base being built: ${p[0]} of ${p[1]} ${p[1] > 1 ? 'countries' : 'country'}…`,
      `Luftfahrtbasis wird aufgebaut: ${p[0]} von ${p[1]} Ländern…`, `Base aeronáutica en construcción: ${p[0]} de ${p[1]} países…`
    ] : ['Base aéronautique en construction…', 'Aeronautical base being built…', 'Luftfahrtbasis wird aufgebaut…',
      'Base aeronáutica en construcción…'
    ],
    stale: (h, n) => [`Base aéronautique${NB}: cycle ${h}, le ${n} est en vigueur.`, `Aeronautical base: cycle ${h}; cycle ${n} is in force.`,
      `Luftfahrtbasis: Zyklus ${h}, Zyklus ${n} ist gültig.`, `Base aeronáutica: ciclo ${h}; el ciclo ${n} está en vigor.`
    ],
    unbuilt: z => [`Base aéronautique${NB}: rien de construit pour ${z[0]}.`, `Aeronautical base: nothing built yet for ${z[1]}.`,
      `Luftfahrtbasis: für ${z[2]} noch nichts aufgebaut.`, `Base aeronáutica: nada construido aún para ${z[3]}.`
    ],
    unbuiltMore: z => [`Rien de construit pour${NB}: ${z[0]}.`, `Nothing built yet for: ${z[1]}.`, `Noch nichts aufgebaut für: ${z[2]}.`, `Nada construido aún para: ${z[3]}.`],
    onlyLauncher: ['Elle se met à jour sur un poste avec le lanceur.', 'It is updated on a computer with the launcher.',
      'Sie wird auf einem Rechner mit Starter aktualisiert.',
      'Se actualiza en un equipo con el lanzador.'
    ],
    button: ['Mettre à jour ma base', 'Update my base', 'Meine Basis aktualisieren', 'Actualizar mi base'],
    // le geste qui DÉSIGNE un pays (`baseAbsent({ zone })` : un trou de zone dans Carburant ou la Carte) : sur place, jamais un écran fermé à l'appareil
    zoneMissing: c => [`Les données de ${c[0]} ne sont pas sur ce poste.`, `The data of ${c[1]} is not on this computer.`, `Die Daten von ${c[2]} sind nicht auf diesem Rechner.`,
      `Los datos de ${c[3]} no están en este equipo.`
    ],
    add: c => [`Ajouter ${c[0]}`, `Add ${c[1]}`, `${c[2]} hinzufügen`, `Añadir ${c[3]}`],
    sites: (c, s) => [`Les données de ${c[0]} seront téléchargées depuis ${s[0]}, puis la base sera construite. Rien n'est envoyé.`,
      `The data of ${c[1]} will be downloaded from ${s[1]}, then the base will be built. Nothing is sent.`,
      `Die Daten für ${c[2]} werden von ${s[2]} heruntergeladen, danach wird die Basis aufgebaut. Es wird nichts gesendet.`,
      `Los datos de ${c[3]} se descargarán desde ${s[3]} y luego se construirá la base. No se envía nada.`
    ],
    nSites: n => [`${n} sites`, `${n} sites`, `${n} Sites`, `${n} sitios`],
    nCountries: n => [`${n} pays`, `${n} countries`, `${n} Länder`, `${n} países`],
    // n : le cycle tenu par la base construite ; vide (openAIP seul) : la phrase s'arrête là, aucun numéro inventé
    done: n => n ? [`Base aéronautique à jour${NB}: cycle ${n}.`, `Aeronautical base up to date: cycle ${n}.`, `Luftfahrtbasis aktuell: Zyklus ${n}.`, `Base aeronáutica al día: ciclo ${n}.`] : ['Base aéronautique à jour.', 'Aeronautical base up to date.',
      'Luftfahrtbasis aktuell.', 'Base aeronáutica al día.'
    ],
    failed: ['La mise à jour de la base n’a pas abouti.', 'The base update did not complete.',
      'Die Aktualisierung der Basis ist nicht abgeschlossen.', 'La actualización de la base no se completó.'
    ],
    pollMs: 1500, // le pas du suivi d'un travail lancé par un autre geste (le lanceur n'envoie rien tout seul)
    unreadMax: 20, // combien de lectures de suite, sans réponse lisible, avant de cesser de suivre (≈ 30 s) : une réponse illisible n'est pas la fin du travail, mais le bloc ne reste pas « en construction… » pour toujours
    // la cause d'un échec de téléchargement (l'ergonome, 23 déc. 2026), seulement quand le lanceur la donne par un code de sa liste fermée (`offline`, `network`, `http` d'une source de `fetched.failed`) ; jamais un texte du lanceur
    failedNever: [`La base n’a pas été construite${NB}: pas de réseau.`, 'The base was not built: no network.', 'Die Basis wurde nicht aufgebaut: kein Netz.',
      'La base no se construyó: no hay red.'
    ],
    failedOffline: [`La mise à jour de la base n’a pas abouti${NB}: pas de réseau. La base en place reste.`, 'The base update did not complete: no network. The base in place stays.',
      'Die Aktualisierung der Basis ist nicht abgeschlossen: kein Netz. Die vorhandene Basis bleibt.',
      'La actualización de la base no se completó: no hay red. La base actual se conserva.'
    ],
    failedSite: h => [`La mise à jour de la base n’a pas abouti${NB}: ${h} ne répond pas.`, `The base update did not complete: ${h} does not answer.`,
      `Die Aktualisierung der Basis ist nicht abgeschlossen: ${h} antwortet nicht.`, `La actualización de la base no se completó: ${h} no responde.`
    ],
    causes: {
      cancelled: ['Arrêtée : ce qui est téléchargé est gardé.', 'Stopped: what was downloaded is kept.',
        'Angehalten: Heruntergeladenes bleibt erhalten.', 'Detenida: lo descargado se conserva.'
      ],
      busy: ['Un autre travail est en cours sur ce poste.', 'Another job is running on this computer.',
        'Auf diesem Rechner läuft bereits ein anderer Auftrag.', 'Otro trabajo está en curso en este equipo.'
      ]
    },
    stuck: m => [`La construction de la base ne répond plus depuis ${m} min.`, `The base build has not answered for ${m} min.`, `Der Aufbau der Basis antwortet seit ${m} Min. nicht mehr.`,
      `La construcción de la base no responde desde hace ${m} min.`
    ],
    retry: window.AeroDBWords.retry, // le mot commun : words.js (une seule copie)
    stop: ['Arrêter', 'Stop', 'Anhalten', 'Detener'],
    stopping: ['Arrêt demandé…', 'Stop requested…', 'Anhalten angefordert…', 'Detención solicitada…'],
    codeChanged: ['Le lanceur de ce poste est plus ancien que ses fichiers sur le disque : relancez-le, puis recommencez.',
      'This workstation’s launcher is older than its files on the disk: restart it, then start again.',
      'Der Starter dieses Rechners ist älter als seine Dateien auf dem Datenträger: starten Sie ihn neu und beginnen Sie dann erneut.',
      'El lanzador de este equipo es más antiguo que sus archivos en el disco: reinícielo y vuelva a empezar.'
    ],
    pickup: ['Prendre le fichier téléchargé', 'Take the downloaded file', 'Heruntergeladene Datei übernehmen',
      'Tomar el archivo descargado'
    ],
    handPage: window.AeroDBWords.handPage, // les mots communs : words.js (une seule copie)
    handOld: (l, c, f) => [`${lab(l, 0)} est resté au cycle ${c}${NB}: téléchargez son fichier ${f} sur la page de l'éditeur.`, `${lab(l, 1)} is still at cycle ${c}: download its file ${f} from the publisher's page.`,
      `${lab(l, 2)} ist beim Zyklus ${c} geblieben: Laden Sie seine Datei ${f} auf der Seite des Herausgebers herunter.`,
      `${lab(l, 3)} sigue en el ciclo ${c}: descargue su archivo ${f} en la página del editor.`
    ],
    waiting: l => [`Un fichier plus récent de ${lab(l, 0)} attend dans vos Téléchargements.`, `A newer file of ${lab(l, 1)} is waiting in your Downloads.`,
      `Eine neuere Datei von ${lab(l, 2)} wartet in Ihren Downloads.`, `Un archivo más reciente de ${lab(l, 3)} espera en sus Descargas.`
    ],
    // une source qui ne se télécharge pas seule et dont rien n'est pris (21 déc. 2026, l'utilisateur : « proposer le lien de téléchargement, puis prendre »)
    handNew: (l, f) => [`${lab(l, 0)} se prend à la main${NB}: téléchargez son fichier ${f} sur la page de l'éditeur.`, `${lab(l, 1)} is taken by hand: download its file ${f} from the publisher's page.`,
      `${lab(l, 2)} wird von Hand übernommen: Laden Sie seine Datei ${f} auf der Seite des Herausgebers herunter.`,
      `${lab(l, 3)} se toma a mano: descargue su archivo ${f} en la página del editor.`
    ],
    // la liste des hélistations : un fichier qui n'est pas la liste, ou qui n'a pas pu être pris (les mêmes mots que le bloc de la fiche, heli_block.js)
    heli: {
      'not-the-list': ['Ce fichier n’est pas la liste des hélistations du SIA.', 'This file is not the SIA list of heliports.',
        'Diese Datei ist nicht die SIA-Liste der Hubschrauberlandeplätze.',
        'Este archivo no es la lista de helipuertos del SIA.'
      ],
      failed: ['Le fichier n’a pas pu être pris.', 'The file could not be taken.', 'Die Datei konnte nicht übernommen werden.',
        'No se pudo tomar el archivo.'
      ]
    },
    // « Prendre » sans fichier n'est pas un échec (l'ergonome, 22 déc. 2026) : la ligne, et les deux boutons restent
    noFile: window.AeroDBWords.noFile,
    file: f => [`Fichier attendu${NB}: ${f}`, `Expected file: ${f}`, `Erwartete Datei: ${f}`, `Archivo esperado: ${f}`],
    // ce qui reste une fois la base faite (les voies de France, le RAD) : dit à la fin de la mise à jour
    rest: ['Il reste à prendre à la main' + NB + ':', 'Still to take by hand:', 'Noch von Hand zu übernehmen:',
      'Queda por tomar a mano:'
    ],
    restMore: n => [`… et ${n} autre${n > 1 ? 's' : ''} source${n > 1 ? 's' : ''} à la main.`, `… and ${n} more source${n > 1 ? 's' : ''} by hand.`, `… und ${n} weitere Quelle${n > 1 ? 'n' : ''} von Hand.`,
      `… y ${n} fuente${n > 1 ? 's' : ''} más a mano.`
    ],
    // les voies de France lues dans les cinq pages publiques du SIA (le lanceur donne deux ENTIERS, la phrase se compose ici ; la seconde moitié seulement s'il y a des tronçons non joints, ceux dont une extrémité n'a pas de position imprimée)
    routes: (n, m) => [`Voies de France${NB}: ${n} tronçon${n > 1 ? 's' : ''} lu${n > 1 ? 's' : ''} dans les pages du SIA` + (m > 0 ? `, dont ${m} non joint${m > 1 ? 's' : ''} (à vérifier).` : '.'),
      `France airways: ${n} leg${n > 1 ? 's' : ''} read from the SIA pages` + (m > 0 ? `, ${m} not joined (to be checked).` : '.'),
      `Strecken Frankreichs: ${n} Abschnitt${n > 1 ? 'e' : ''} aus den SIA-Seiten gelesen` + (m > 0 ? `, davon ${m} nicht verbunden (zu prüfen).` : '.'),
      `Aerovías de Francia: ${n} tramo${n > 1 ? 's' : ''} leído${n > 1 ? 's' : ''} de las páginas del SIA` + (m > 0 ? `, ${m} sin unir (a revisar).` : '.')
    ],
    // quand les cinq pages du SIA n'ont pas pu être prises ou lues (le lanceur donne UN code fermé, `result.fetched.routes.fr.failed` ; la page ne dit jamais un texte du lanceur) : host, absent et network → « réessayez plus tard » ; size et read → « reçues mais illisibles » ; disk → « disque ». `{a}` est le libellé EXISTANT du bouton de mise à jour (W.button), jamais un mot retapé
    routesFailed: {
      later: [`Voies de France${NB}: le site du SIA n’a pas donné ses pages. Rien n’est changé sur ce poste. Réessayez plus tard avec «${NB}{a}${NB}».`,
        'France airways: the SIA site did not give its pages. Nothing is changed on this computer. Try again later with “{a}”.',
        'Strecken Frankreichs: Die SIA-Website hat ihre Seiten nicht geliefert. Auf diesem Rechner wurde nichts geändert. Versuchen Sie es später erneut mit „{a}“.',
        'Aerovías de Francia: el sitio del SIA no ha dado sus páginas. No se ha cambiado nada en este equipo. Inténtelo más tarde con «{a}».'
      ],
      unread: [`Voies de France${NB}: les pages du SIA sont reçues, mais elles n’ont pas pu être lues. Rien n’est changé sur ce poste. Signalez-le${NB}: c’est un défaut de la suite, pas de votre poste.`,
        'France airways: the SIA pages were received, but they could not be read. Nothing is changed on this computer. Please report it: it is a fault of the suite, not of your computer.',
        'Strecken Frankreichs: Die SIA-Seiten wurden empfangen, konnten aber nicht gelesen werden. Auf diesem Rechner wurde nichts geändert. Bitte melden Sie es: Es ist ein Fehler der Suite, nicht Ihres Rechners.',
        'Aerovías de Francia: las páginas del SIA se han recibido, pero no se han podido leer. No se ha cambiado nada en este equipo. Comuníquelo: es un fallo de la suite, no de su equipo.'
      ],
      disk: [`Voies de France${NB}: les pages du SIA n’ont pas pu être écrites sur ce poste. Vérifiez la place libre sur le disque, puis «${NB}{a}${NB}».`,
        'France airways: the SIA pages could not be written on this computer. Check the free space on the disk, then “{a}”.',
        'Strecken Frankreichs: Die SIA-Seiten konnten auf diesem Rechner nicht gespeichert werden. Prüfen Sie den freien Speicherplatz, dann „{a}“.',
        'Aerovías de Francia: las páginas del SIA no se han podido escribir en este equipo. Compruebe el espacio libre en el disco y después «{a}».'
      ]
    },
    // le code fermé du lanceur → le groupe de phrases ; un autre mot ne dit rien (jamais un texte du lanceur)
    routesGroup: {
      host: 'later',
      absent: 'later',
      network: 'later',
      size: 'unread',
      read: 'unread',
      disk: 'disk'
    },
    radNone: ['Le RAD d\'EUROCONTROL n\'est pas chargé.', 'The EUROCONTROL RAD is not loaded.',
      'Das RAD von EUROCONTROL ist nicht geladen.', 'El RAD de EUROCONTROL no está cargado.'
    ]
  };
  const lab = (l, i) => Array.isArray(l) ? l[i] || l[0] || '' : String(l ||
    ''); // un libellé de source [fr, en, de, es] : la valeur de la langue, jamais le tableau collé
  /** Le nom court d'un cycle (« 2611 ») d'une date de cycle (« 2026-11-26 »). */
  const short = d => {
    const at = Date.parse(`${d}T00:00:00Z`),
      y = new Date(at).getUTCFullYear(),
      REF = Date.UTC(2024, 0, 25),
      C = 28 * 864e5,
      first = REF + Math.ceil((Date.UTC(y, 0, 1) - REF) / C) * C;
    return `${String(y).slice(2)}${String(Math.round((at - first) / C) + 1).padStart(2, '0')}`;
  };
  const newest = z => Object.keys(z?.cycles || {}).filter(c => /^\d{4}-\d{2}-\d{2}$/.test(c)).sort().at(-1) || '';
  const names = (zs, one) => zs.length > 3 ? W.nCountries(zs.length) : [0, 1, 2, 3].map(i => zs.map(n => n[i] || n[0]).join(', '));
  const CLOSED = (x, o) => typeof x === 'string' && Object.hasOwn(o, x) ? x :
    null; // un code du lanceur n'entre que s'il est de la liste fermée

  // le dernier échec de téléchargement dont la cause est connue (vit avec la page : Carburant et la Carte relisent le même bloc, le même mot)
  let lastFail = null;
  const HOSTNAME = /^[a-z0-9](?:[a-z0-9.-]{0,78}[a-z0-9])?$/i;
  /** La cause d'un échec de « Mettre à jour » d'après ce que le lanceur rend (`result.fetched.failed` : [{ zone, source, error: 'offline' | 'network' | 'http' | …, host? }]) : { code: 'offline' } (pas de réseau : le lanceur le dit,
   *  ou le navigateur le dit pour une source qui ne répond pas) | { code: 'site', host } (le ou les sites qui ne répondent pas, un à trois : celui que le lanceur nomme, sinon le seul site du plan) | null (cause inconnue : la phrase d'avant). */
  const causeOf = (end, a) => {
    const list = (Array.isArray(end?.result?.fetched?.failed) ? end.result.fetched.failed : []).filter(e => e && typeof e === 'object')
      .slice(0, 60),
      net = list.filter(e => ['offline', 'network', 'http'].includes(e.error));
    if (!net.length) return null;
    if (net.some(e => e.error === 'offline') || (net.some(e => e.error === 'network') && typeof navigator !== 'undefined' && navigator
        .onLine === false)) return {
      code: 'offline'
    };
    const named = [...new Set(net.map(e => e.host).filter(h => typeof h === 'string' && HOSTNAME.test(h)))].slice(0, 3),
      planned = Array.isArray(a?.sites?.hosts) && a.sites.hosts.length === 1 && typeof a.sites.hosts[0] === 'string' && HOSTNAME.test(a
        .sites.hosts[0]) ? [a.sites.hosts[0]] : [],
      hosts = named.length ? named : planned;
    return hosts.length ? {
      code: 'site',
      host: hosts.join(', ')
    } : null;
  };
  /** La phrase d'un échec dont la cause est connue ({ code, host?, held }) : [fr, en, de, es]. */
  const failText = f => f.code === 'offline' ? f.held ? W.failedOffline : W.failedNever : W.failedSite(f.host);
  /** UNE demande `base/cycle` ou `base/hosts` en cours par page et par lanceur, partagée par tous les appels qui la font en même temps (Carburant, la Carte à cinq endroits, Données, Réglages relisent le même bloc :
   *  sept relevés du cycle à la fois, le 31 déc. 2026). Rien n'est gardé après la réponse : l'entrée sort de la table dès que la demande est finie (réussie ou non), donc un geste du pilote, `aerodb:basestate` ou l'appel
   *  suivant fait une lecture neuve, jamais un état d'avant une mise à jour. Ce n'est pas un cache : c'est la jointure des demandes simultanées aux mêmes arguments. */
  const flying = new WeakMap();
  /** Vide la table d'un lanceur : à chaque DÉBUT et chaque FIN d'une mise à jour, avant `aerodb:basestate` (le Relais, 31 déc. 2026 : une demande `base/cycle` partie AVANT la mise à jour serait rejointe par l'écran qui
   *  relit APRÈS, et rendrait l'état d'avant). Les appels déjà en cours gardent leur demande ; seuls les NOUVEAUX appels n'y sont plus joints. */
  const unjoin = launcher => {
    if (launcher && typeof launcher === 'object') flying.delete(launcher);
  };
  const shared = (launcher, verb, args) => {
    const key = verb + JSON.stringify(args);
    let table = flying.get(launcher);
    if (!table) flying.set(launcher, table = new Map());
    let p = table.get(key);
    if (!p) {
      p = (async () => launcher.job('regen/job', {
        set: 'base',
        verb,
        args
      }, {
        onProgress: () => {}
      }))();
      const done = () => {
        if (table.get(key) === p) table.delete(key);
      };
      p.then(done, done);
      table.set(key, p);
    }
    return p;
  };
  /** Le bloc d'un poste avec lanceur : ce qu'il faut mettre à jour (`ids`), la phrase, la ligne des sites (base/hosts : lecture, rien d'écrit, aucun réseau), les sources à la main.
   *  `ead: false` pour le terrain habituel (jamais lu d'un réglage ni d'une page : écrit ici). */
  async function plan(api, launcher, info, {
    ids,
    head,
    ead,
    rows
  }) {
    const here = !!info && !info.lan,
      text = [0, 1, 2, 3].map(i => head.map(p => p[i]).join(' ') + (here ? '' : ' ' + W.onlyLauncher[i])),
      verbs = here ? (await Promise.resolve(launcher.request?.('regen/verbs')).catch(() => null))?.body : null,
      canUpdate = here && (verbs?.verbs || []).includes('base/update'),
      cyc = here && launcher.job ? await shared(launcher, 'cycle', {}).catch(() => null) : null,
      late = new Set(rows.map(r => r.z)),
      mine = (cyc?.state === 'done' && Array.isArray(cyc.result?.items) ? cyc.result.items : []).filter(i => (i.zones || []).some(z =>
        late.has(z))),
      // une prise automatique qui reste à faire : le bouton ; si seules des sources à la main sont dépassées, le bouton n'a rien à prendre
      autoTake = cyc?.state === 'done' ? mine.some(i => i.regime === 'auto' && ['late', 'missing'].includes(i.steps?.download
        ?.state)) || !mine.length : true,
      extras = await handOf(api, mine);
    let sites = null;
    if (canUpdate && autoTake) {
      const res = await shared(launcher, 'hosts', {
        zones: ids,
        ...(ead === false ? {
          ead: false
        } : {})
      }).catch(() => null);
      sites = res?.state === 'done' && Array.isArray(res.result?.hosts) && res.result.hosts.length ? res.result : null;
    }
    return {
      text,
      ids,
      ead: ead === false ? false : undefined,
      sites,
      canUpdate: !!sites,
      extras,
      names: ids.map(z => api.zoneNames(z)),
      here
    };
  }

  /** L'adresse d'une page d'éditeur : https seulement (celle du catalogue, ou celle que le lanceur donne) ; '' sinon. */
  const httpsOf = u => typeof u === 'string' && /^https:\/\/[^\s"'<>]{1,400}$/.test(u) ? u : '';
  /** Un nom de fichier lisible à l'écran : aucun « <cycle> » ni « <date> » : le cycle en vigueur (« 2612 ») s'il est connu, sinon des points de suspension. */
  const plain = (n, cyc) => String(n || '').replace(/<cycle>/g, cyc || '…').replace(/<[^>]*>/g, '…');
  const four = g => Array.isArray(g) && g.length === 4 && g.every(s => typeof s === 'string') ? g : null;
  /** Les sources à la main qui restent à prendre (base/cycle : état late, waiting ou missing) : ce que le lanceur dit (le fichier qu'il accepte, l'état) ET ce que le CATALOGUE dit de la page de l'éditeur
   *  pour le cycle en vigueur (le lien, ce que le fichier apporte) : jamais écrits ici (21 déc. 2026, l'utilisateur : « proposer le lien de téléchargement, puis prendre »). */
  async function handOf(api, items) {
    const cat = await Promise.resolve(api.sources?.()).catch(() => null),
      inForce = window.AeroDB?.airacCycles?.(1)?.[0],
      cyc = inForce ? short(inForce) : '';
    return items.filter(i => i.regime === 'hand' && ['late', 'waiting', 'missing'].includes(i.steps?.download?.state)).map(i => {
      let st = null;
      try {
        st = cat?.stepsOf?.(i.id, inForce) || null;
      } catch {
        st = null;
      }
      const f = st?.files?.[0];
      return {
        id: i.id,
        label: i.label,
        state: i.steps.download.state,
        cycle: i.steps.download.cycle || '',
        // le motif du lanceur (export_xml_bd_SIA_*.zip) se lit « export_xml_bd_SIA_….zip » : les points de suspension, jamais l'étoile ; à défaut, le nom que dit le catalogue
        file: String((i.hand?.expected || [])[0] || '').replace(/\*/g, '…') || (typeof f?.file === 'string' ? plain(f.file, cyc) :
          ''),
        link: httpsOf(st?.page?.url) || httpsOf(i.hand?.link),
        gives: four(f?.gives)
      };
    });
  }
  const HELI = 'sia_helistations';
  /** La liste du SIA des hélistations, à prendre à la main (l'ergonome, 22 déc. 2026) : [la ligne de « Il reste à prendre à la main »] quand ce poste a son lanceur AVEC le verbe `helistations/import` et que la liste n'est pas
   *  encore lue ; [] sinon. Ce que le CATALOGUE dit (le nom, le lien de la page, ce que le fichier apporte) : jamais écrit ici ; le geste est celui du bloc de la fiche (heli_block.js). */
  async function heliList(api, launcher) {
    try {
      const info = launcher?.info?.();
      if (!info || info.lan || typeof launcher.job !== 'function') return [];
      const verbs = (await Promise.resolve(launcher.request?.('regen/verbs')).catch(() => null))?.body?.verbs;
      if (!Array.isArray(verbs) || !verbs.includes('helistations/import') || (await Promise.resolve(api.hospitalHeliports?.()).catch(
          () => null))?.ok === true) return [];
      const cat = await Promise.resolve(api.sources?.()).catch(() => null),
        src = cat?.byId?.(HELI),
        st = cat?.stepsOf?.(HELI),
        f = st?.files?.[0];
      return src && f ? [{
        id: HELI,
        label: src.n,
        state: 'missing',
        cycle: '',
        file: 'code_helistations_….pdf',
        link: httpsOf(st.page?.url),
        gives: four(f.gives)
      }] : [];
    } catch {
      return [];
    }
  }
  /** Ce qui reste à prendre à la main une fois la base faite pour `a.ids` : les sources à la main (handOf) et, sur un poste avec son lanceur, le RAD d'EUROCONTROL quand aucun classeur n'est chargé
   *  (`publication().route.rad` vide ; il ne se prend pas par ce bloc : sa page et son fichier seulement). → { extras, rad: { label, link, file, gives } | null }. */
  async function remaining(api, launcher, a) {
    const cyc = launcher?.job ? await shared(launcher, 'cycle', {}).catch(() => null) : null,
      zones = new Set(a.ids || []),
      items = (cyc?.state === 'done' && Array.isArray(cyc.result?.items) ? cyc.result.items : []).filter(i => (i.zones || []).some(z =>
        zones.has(z))),
      pub = a.here && a.radShown ? await api.publication().catch(() => null) : null,
      cat = a.here && a.radShown && pub && !pub.route?.rad?.length ? await Promise.resolve(api.sources?.()).catch(() => null) : null;
    let rad = null;
    try {
      const src = cat?.byId?.('eurocontrol_rad'),
        st = cat?.stepsOf?.('eurocontrol_rad', window.AeroDB?.airacCycles?.(1)?.[0]),
        f = st?.files?.[0];
      if (src && f) rad = {
        link: httpsOf(st.page?.url),
        file: typeof f.file === 'string' ? plain(f.file, window.AeroDB?.airacCycles?.(1)?.[0] ? short(window.AeroDB.airacCycles(1)[
          0]) : '') : '',
        gives: four(f.gives)
      };
    } catch {
      rad = null;
    }
    return {
      extras: [...await handOf(api, items), ...(zones.has('fr') ? await heliList(api, launcher) : [])],
      rad
    };
  }

  /** Les zones CONSTRUITES de la publication (au moins un cycle : `AeroDB.zoneBuilt`) : une zone aux fichiers sans cycle (construction interrompue) n'en est pas, elle n'entre ni dans la couverture ni dans l'état « périmée ». */
  const builtOf = pub => Object.keys(pub?.base || {}).filter(z => window.AeroDB.zoneBuilt(pub.base[z]));

  /** Le cycle (court) que tient la base construite pour les pays du poste, le plus ancien des pays ; '' quand elle n'en dit aucun. */
  async function builtCycle(api) {
    const pub = await api.publication().catch(() => null),
      cov = await api.stationCoverage?.().catch(() => null),
      ids = (cov?.ids || builtOf(pub)).filter(z => z !== 'nat'),
      held = ids.map(z => newest(pub?.base?.[z])).filter(Boolean).sort()[0];
    return held ? short(held) : '';
  }

  /** L'état « base périmée » pour les pays du poste (null : tout est du cycle en vigueur). */
  async function stale(api, launcher, pub, info) {
    const inForce = window.AeroDB.airacCycles(1)[0],
      cov = await api.stationCoverage?.().catch(() => null),
      ids = (cov?.ids || builtOf(pub)).filter(z => z !== 'nat'),
      rows = ids.map(z => ({
        z,
        cycle: newest(pub.base?.[z])
      })),
      late = rows.filter(r => !r.cycle || r.cycle < inForce);
    if (!late.length) return null;
    const held = rows.filter(r => r.cycle).map(r => r.cycle).sort()[0],
      unbuilt = late.filter(r => !r.cycle).map(r => api.zoneNames(r.z)),
      old = late.some(r => r.cycle),
      head = [old && W.stale(short(held), short(inForce)), unbuilt.length && (old ? W.unbuiltMore : W.unbuilt)(names(unbuilt))].filter(
        Boolean);
    return {
      state: 'stale',
      // POURQUOI (l'ergonome, 31 déc. 2026 : sans que personne lise les phrases) : `cycle` = tout est tenu mais d'un cycle passé (de la fraîcheur) ; `missing` = un pays couvert jamais construit (un MANQUE : il gagne si les deux sont vrais)
      why: unbuilt.length ? 'missing' : 'cycle',
      inForce,
      ...await plan(api, launcher, info, {
        ids,
        head,
        rows: late
      })
    };
  }

  /** null quand une zone est publiée (les tracks NAT, que l'appli lit d'elle-même, ne comptent pas) ou quand la publication n'a pas pu être lue (rien n'est affirmé) ;
   *  sinon { text: [fr, en, de, es], action: { label: [fr, en, de, es], href, newTab? } | null } — action « Construire » seulement sur un poste avec son lanceur ;
   *  EN LIGNE (état noaccess, aucun lanceur et aucune base tenue en copie : rien ne peut être publié ici) : action « Comment installer la suite », href = [fr, en, en, en] (tt(href) comme le libellé), newTab.
   *  `opts` { home } : le BLOC COMPLET (Carburant ; `home` = le terrain habituel que l'appelant lit de l'Identité, '' sans) : des réponses avec `state` ('online' | 'absent' | 'stale'), et une base
   *  PÉRIMÉE ou incomplète répond au lieu de null ; sans `opts`, rien ne change (Données, la Carte, Réglages, le cadre : ils lisent « une base existe » dans null). */
  const answer = async (api, launcher, opts, reader) => {
    const full = !!opts && typeof opts === 'object',
      home = full && typeof opts.home === 'string' ? opts.home.toUpperCase() : '',
      info = launcher?.info?.();
    // « Couper l'accès » garde les bases déjà copiées : un appareil qui en tient une n'est pas « en ligne » (K1744)
    if (!info && (await api.state?.().catch(() => null))?.state === 'noaccess' && !(await api.offline?.zones?.().catch(() => null) ||
        []).some(z => z.cachedKb > 0)) return {
      ...(full ? {
        state: 'online'
      } : {}),
      text: TEXT.online,
      action: {
        label: HOW,
        href: NOTICE,
        newTab: true
      }
    };
    const pub = await api.publication().catch(() => null);
    if (!pub) return null;
    if (full && typeof opts.zone === 'string' && opts.zone) return one(api, launcher, pub, info, reader, opts);
    if (builtOf(pub).some(z => z !== 'nat')) return full ? stale(api, launcher, pub, info) : null;
    const here = !!info && !info.lan;
    if (!full) return {
      text: here ? TEXT.here : TEXT.elsewhere,
      action: here ? await dataClosed(reader) ? {
        label: HOME,
        href: HOME_HREF
      } : {
        label: BUILD,
        href: HREF
      } : null
    };
    if (!here) return {
      state: 'absent',
      why: 'missing',
      text: TEXT.elsewhere,
      action: null
    };
    // sur un poste avec lanceur : sans terrain habituel, le geste est de l'indiquer (Données n'est pas ouvert à Découverte) ; avec un terrain connu, la base se construit pour son pays
    const zone = home && api.reference?.preview ? (await api.reference.ready?.().catch(() => null), api.reference.preview(home)
      ?.zone) : null;
    if (!zone) return {
      state: 'absent',
      why: 'missing',
      text: TEXT.here,
      action: {
        label: HOME,
        href: HOME_HREF
      }
    };
    return {
      state: 'absent',
      why: 'missing',
      ...await plan(api, launcher, info, {
        ids: [zone],
        head: [TEXT.here],
        ead: false,
        rows: [{
          z: zone
        }]
      })
    };
  };
  // Le bloc du RAD « à la main » ne se montre qu'au niveau Complet (l'ergonome, 22 déc. 2026) : sous ce niveau (Données fermé) il se tait ; un fichier de niveau illisible ne ferme rien
  window.AeroDBBaseAbsent = async (...args) => {
    const a = await answer(...args);
    if (a && typeof a === 'object') a.radShown = !(await dataClosed(args[3])), Object.defineProperty(a, 'launcher', {
      value: args[1],
      enumerable: false,
      writable: true
    }); // le lanceur d'AERODB (celui de `reference.add` : regen/verbs, regen/job, regen/job/cancel, déclarés par aerodb) : le bloc s'en sert, jamais de celui de l'écran qui l'héberge (la Carte ne déclare aucune route : 403)
    // la cause est celle d'UN pays : le bloc d'un AUTRE pays absent ne la reprend pas, ni son « Réessayer » (un faux message, et le bouton ne viserait pas le travail échoué) ; sans pays connu d'un côté ou de l'autre, comme avant
    if (a && lastFail && ['absent', 'stale'].includes(a.state) && a.canUpdate && (!lastFail.zones?.length || !a.ids?.length ||
        lastFail.zones.some(z => a.ids.includes(z)))) a.label = lastFail.retry === false ? a.label : W.retry,
      a.text = failText({
        ...lastFail,
        held: a.state === 'stale'
      }); // un échec dont la cause est connue : le bloc relu (Carburant, la Carte) dit la même chose que celui qui a lancé le travail
    return a;
  };
  window.AeroDBBaseAbsent.W = W;
  window.AeroDBBaseAbsent.heliList = heliList;

  /** Écrit le HTML du bloc en gardant la ligne « Vous rejoignez une compagnie ? Commencez ici » (celle de l'aide : un lien `[data-import]` posé sous le bloc par `join` ou par l'écran qui l'héberge ; l'ergonome, 24 déc. 2026 :
   *  une information retirée se retrouve ailleurs, ou ne se retire pas) : le nœud est repris tel quel après chaque redessin (« en construction… », avancement, fin), sauf sous une base périmée, où la ligne n'a pas sa place. */
  const setHtml = (box, html, keepJoin = true) => {
    const line = box.querySelector?.('[data-import]')?.parentElement,
      own = keepJoin && line && line.parentElement === box;
    box.innerHTML = html;
    if (own) box.append(line);
  };
  window.AeroDBBaseAbsent.setHtml = setHtml;
  /** Dessine un état du bloc complet dans `box` ; le geste part du bouton (base/update), le bloc reste en place et dit l'état VRAI après. */
  window.AeroDBBaseAbsent.paint = (box, a, {
    tt,
    esc,
    api,
    launcher,
    join
  }) => {
    if (!a || typeof a !== 'object')
      return;
    launcher = a.launcher ||
      launcher; // une réponse absente (l'état qui n'a pas encore répondu, un appelant qui n'a rien reçu) : rien à dessiner, jamais une exception chez le pilote
    const sitesLine = s => {
        const hosts = s.hosts,
          sl = hosts.length > 3 ? W.nSites(hosts.length) : [0, 1, 2, 3].map(() => hosts.join(', ')),
          cs = names(a.names);
        return `<p class="f-muted" data-sites>${esc(tt(W.sites(cs, sl)))}</p>` + (hosts.length > 3 ? `<details data-sites-more><summary>${esc(tt(W.nSites(hosts.length)))}</summary><ul>${hosts.map(h => `<li>${esc(h)}</li>`).join('')}</ul></details>` : '');
      },
      // PLEIN : ce qui fait avancer la base ; CONTOUR (`f-btn` seul) : ce qui sort de l'appli ou arrête
      // la phrase de la France quand les pages du SIA n'ont pas pu être prises ou lues : le lanceur donne UN code fermé, jamais un texte ; `{a}` est le libellé du bouton de mise à jour (W.button), dit dans la langue du pilote
      frFailed = code => `<p class="f-muted" data-routes-failed="${esc(code)}">${esc(tt(W.routesFailed[W.routesGroup[code]]).replace('{a}', tt(W.button)))}</p>`,
      full = (attr, label) => `<p><button type="button" class="f-btn primary" ${attr}>${esc(tt(label))}</button></p>`,
      outline = (attr, label) => `<p><button type="button" class="f-btn" ${attr}>${esc(tt(label))}</button></p>`,
      // le lien de la page de l'éditeur TOUJOURS avant le bouton « prendre » ; le fichier attendu est dit (dans la phrase, ou sur sa ligne quand la phrase ne le nomme pas)
      link = x => x.link ? `<p><a class="f-btn" data-hand-link href="${esc(x.link)}" target="_blank" rel="noopener noreferrer">${esc(tt(W.handPage))}</a></p>` : '',
      gives = x => x.gives ? `<p class="f-muted" data-hand-gives>${esc(tt(x.gives))}</p>` : '',
      // « Prendre » sans fichier : la ligne sous la phrase de la source, les deux boutons restent
      noted = x => note?.id === x.id ? `<p class="f-muted" data-hand-none>${esc(tt(note.why ? W.heli[note.why] : W.noFile(note.file)))}</p>` : '',
      extra = x => `<div data-hand-block="${esc(x.id)}">` + (x.state === 'waiting' ? `<p data-hand="waiting">${esc(tt(W.waiting(x.label)))}</p>${noted(x)}${gives(x)}${link(x)}${x.file ? `<p class="f-muted" data-hand-file>${esc(tt(W.file(x.file)))}</p>` : ''}` :
        x.state === 'missing' ? `<p data-hand="new">${esc(tt(W.handNew(x.label, x.file || '…')))}</p>${noted(x)}${gives(x)}${link(x)}` :
        `<p data-hand="old">${esc(tt(W.handOld(x.label, short(x.cycle || a.inForce), x.file || '…')))}</p>${noted(x)}${gives(x)}${link(x)}`) + full(`data-pickup="${esc(x.id)}"`, W.pickup) + '</div>',
      // une fois la base faite : ce qui reste à prendre à la main, les sources à la main (4 au plus) puis le RAD (sa page et son fichier : aucun bouton, ce bloc ne le prend pas)
      restHtml = r => {
        const shown = r.extras.slice(0, 4),
          more = r.extras.length - shown.length;
        return !shown.length && !r.rad ? '' : `<p data-rest>${esc(tt(W.rest))}</p>` + shown.map(extra).join('') + (more > 0 ? `<p class="f-muted" data-rest-more>${esc(tt(W.restMore(more)))}</p>` : '') +
          (r.rad ? `<div data-hand-block="eurocontrol_rad"><p data-hand="rad">${esc(tt(W.radNone))}</p>${gives(r.rad)}${link(r.rad)}${r.rad.file ? `<p class="f-muted" data-hand-file>${esc(tt(W.file(r.rad.file)))}</p>` : ''}</div>` : '');
      },
      draw = html => setHtml(box, html, a.state !== 'stale'),
      // un état « absent » SANS bouton (aucun terrain habituel : le geste est de l'indiquer) garde son lien : ce dessin peut remplacer la phrase courte de l'écran, et le bloc y revient quand un travail qu'il n'a pas lancé a échoué (l'ergonome, 29 déc. 2026)
      idle = () => (view = idle, draw(`<p data-state="${a.state}">${esc(tt(a.text))}</p>` + (a.canUpdate ? full('data-update', a.label || W.button) + sitesLine(a.sites) : a
          .state === 'absent' && a.action ? `<p><a class="f-btn primary" href="${esc(tt(a.action.href))}"${a.action.newTab ? ' target="_blank" rel="noopener"' : ''}>${esc(tt(a.action.label))}</a></p>` : '') +
        (
          a.extras || []).map(
          extra).join(''))),
      // la dernière vue dessinée (l'état du bloc, ou la fin d'une construction) : « Prendre » sans fichier la redessine avec sa ligne
      done = async () => {
        const r = await remaining(api, launcher, a).catch(() => ({
          extras: [],
          rad: null
        }));
        view = () => draw(`<p data-state="done">${esc(tt(W.done(doneCycle)))}</p>` + (routes ? routes.failed ? frFailed(routes.failed) : `<p class="f-muted" data-routes>${esc(tt(W.routes(routes.read, routes.unjoined)))}</p>` : '') + restHtml(r));
        known = r.extras;
        view();
      };
    let ctl = null,
      following = false,
      reading =
      false, // `adopt` lit `regen/job` au dessin : un signal `aerodb:building` reçu PENDANT cette lecture est retenu (`pending`), il ne part qu'une fois par travail
      pending = false,
      stopper = null,
      lost = false,
      note = null,
      doneCycle = '',
      routes =
      null, // les deux entiers des voies de France lues dans les pages du SIA (`result.fetched.routes.fr`), seulement s'ils sont des entiers bornés
      known = [],
      view = null;
    // The state of the base, true after a job: `aerodb:basestate` on window, detail.state = 'ok' (a base of the cycle in force) | 'stale' | 'absent' (the card that asked reads again).
    const announce = state => window.dispatchEvent?.(new CustomEvent('aerodb:basestate', {
      detail: {
        state
      }
    }));
    // `retry` : « Réessayer » n'est dessiné que s'il rejoue EXACTEMENT le travail échoué (l'ergonome, 29 déc. 2026) : toujours pour un travail du bloc ; pour un travail trouvé à l'ouverture, seulement s'il est le pays entier de son bouton
    const failed = (end, retry = true) => {
      const why = CLOSED(end?.reason ?? end?.result?.reason, W.causes),
        cause = why ? null : causeOf(end, a);
      lastFail = cause ? {
        ...cause,
        held: a.state === 'stale',
        retry,
        zones: (Array.isArray(end?.args?.zones) ? end.args.zones : a.ids || []).filter(z => typeof z === 'string').slice(0, 60)
      } : null; // gardée tant que la page vit : la Carte et Carburant disent la même chose (le bloc relu part de là)
      const fr = CLOSED(end?.result?.fetched?.routes?.fr?.failed, W
        .routesGroup); // la cause fermée de la France (aucun texte du lanceur)
      draw(`<p data-state="failed">${cause ? esc(tt(failText(lastFail))) : esc(tt(W.failed)) + (why ? ' ' + esc(tt(W.causes[why])) : '')}</p>${fr ? frFailed(fr) : ''}${retry ? full('data-update', W.retry) : ''}`);
    };
    /** Lance un travail du lanceur (la mise à jour, ou la prise d'un fichier téléchargé), suit son avancement, puis dit l'état VRAI relu après. */
    const run = async (verb, args, hand) => {
      ctl = new AbortController();
      note = null;
      draw(`<p data-state="building">${esc(tt(W.building(null)))}</p>` + (launcher.job ? outline('data-stop', W.stop) : ''));
      let end = null;
      unjoin(launcher); // une mise à jour commence : aucune demande en vol ne sera plus jointe
      try {
        end = await launcher.job('regen/job', {
          set: 'base',
          verb,
          args,
          why: 'update-data'
        }, {
          signal: ctl.signal,
          onProgress: st => {
            if (ctl.signal.aborted) return;
            // le travail n'existe plus (son processus a disparu) ou a fini en erreur : la phrase d'échec et « Réessayer », jamais l'écran de construction
            if (st?.alive === 'gone' || st?.state === 'error' || st?.state === 'failed') return lost = true, failed(st);
            if (st?.state === 'waiting') return; // une cession (V3 Frame) : rien à redessiner, le compte déjà dit reste
            if (st?.alive === 'stuck') return draw(`<p data-state="stuck">${esc(tt(W.stuck(Math.round((st.silent || 0) / 60))))}</p>${outline('data-stop', W.stop)}`);
            // `done` du lanceur = les pays TERMINÉS (« 1 zones sur 3 ») : dit tel quel, jamais « le pays en cours » deviné ; rien de terminé : la phrase sans compte
            const p = Number.isInteger(st?.done) && Number.isInteger(st?.total) && st.total > 0 && st.done > 0 && st.done <=
              st.total && st.unit === 'zones' ? [st.done, st.total] : null;
            if (builds(st) && st.state === 'running' && st.id !== SEEN.stopped) SEEN.job = st, SEEN.launcher = launcher;
            draw(`<p data-state="building">${esc(tt(W.building(p)))}</p>${outline('data-stop', W.stop)}`);
          }
        });
      } catch {
        end = null;
      }
      return finish(end, verb, hand);
    };
    /** La fin d'un travail de la base (le sien, ou celui d'un autre geste suivi par `adopt`) : l'état VRAI relu, dit, annoncé. */
    const finish = async (end, verb, hand, adopted) => {
      forget(); // le travail est fini (ou arrêté, ou plus lisible) : un redessin ne le fait pas revivre
      if (lost && end?.state !== 'done') return; // l'écran d'échec est déjà dit
      if (end?.status === 409 && end.reason === 'code-changed') return draw(`<p data-state="code-changed">${esc(tt(W.codeChanged))}</p>`);
      if (end?.cancelled || end?.state === 'cancelled')
        return view(); // arrêté par le pilote : rien n'est dit, le bloc retombe sur l'état d'avant
      // un travail que le bloc n'a PAS lancé (le besoin d'un vol, le terrain habituel) qui échoue : le bloc revient au dessin d'avant, sans « Réessayer » : la note du cadre dit l'échec et porte le seul (l'ergonome, 29 déc. 2026, Q3)
      if (end?.state !== 'done' || end.result?.ok === false) {
        if (!adopted)
          for (const z of Array.isArray(a.ids) ? a.ids.slice(0, 60) : []) keep(z, {
            verb: 'update',
            state: 'error',
            result: end?.result,
            reason: end?.reason,
            args: {
              zones: a.ids
            }
          });
        return adopted ? (view || idle)() : failed(end);
      }
      for (const z of Array.isArray(a.ids) ? a.ids.slice(0, 60) : []) keep(z, null);
      lastFail = null;
      routes = ((x, int) => int(x?.read) && int(x?.unjoined) ? {
        read: x.read,
        unjoined: x.unjoined
      } : CLOSED(x?.failed, W.routesGroup) ? {
        failed: x.failed
      } : null)(end.result?.fetched?.routes?.fr, v => Number.isInteger(v) && v >= 0 && v <= 1e6);
      api.refresh?.();
      // « Prendre » : aucun fichier au nom attendu dans Téléchargements (`missing`, rien de pris, rien d'échoué) n'est PAS un échec : la ligne, et les deux boutons restent
      const r = end.result;
      if (verb === 'pickup' && r && Array.isArray(r.missing) && r.missing.length && !(r.taken || []).length && !(r.failed || [])
        .length) {
        const x = [...(a.extras || []), ...known].find(e => e.id === hand);
        if (x) return note = {
          id: x.id,
          file: x.file || '…'
        }, view();
      }
      unjoin(launcher); // la mise à jour est finie : la relecture qui suit ne rejoint rien de parti avant elle
      const again = await (a.again ? a.again() : window.AeroDBBaseAbsent(api, launcher, {
        home: ''
      })).catch(() => null);
      announce(again ? again.state : 'ok');
      if (!again) return doneCycle = await builtCycle(api), done();
      if (again.state !== 'stale') return failed(end);
      again.radShown = a.radShown; // le niveau de l'appareil ne change pas avec une mise à jour
      a = again;
      idle();
    };
    /** Un travail de la base qui tourne, quel que soit le geste qui l'a lancé (l'ergonome et le Relais, 23 déc. 2026, étape 16 du tutoriel : le terrain habituel construit son pays sans bouton, le bloc doit le dire) : lu au dessin,
     *  et quand le terrain habituel démarre (`aerodb:building`) ; dit « en construction… » et « Arrêter » (qui annule CE travail), suivi jusqu'à sa fin, puis l'état VRAI relu. Un travail d'un autre jeu est ignoré. */
    // `UNREAD` : la réponse n'a pas pu être lue (la requête coupée, un 500, un corps illisible) : ce n'est PAS « aucun travail » (le suivi continue, seule une réponse lisible le termine)
    const UNREAD = Object.freeze({
        unread: true
      }),
      current = async () => {
          let s;
          try {
            if (launcher?.call) {
              s = await launcher.call('regen/job');
              if (s?.ok === false && ('offline' in s || 'status' in s || 'aborted' in s || 'refused' in s))
                return UNREAD; // la forme d'un appel qui a échoué (frame/lib/launcher.js `call`)
            } else if (launcher?.request) {
              const r = await launcher.request('regen/job');
              if (!r || r.unreadable || typeof r.status === 'number' && r.status >= 400 || !r.body || typeof r.body !== 'object')
                return UNREAD;
              s = r.body;
            }
          } catch {
            return UNREAD;
          }
          const j = s && typeof s.job === 'object' && s.job ? s.job : s;
          return j && typeof j === 'object' && typeof j.id === 'string' && j.set === 'base' ? j : null;
        },
        // la lecture du dessin : une réponse illisible se relit (au même pas, au plus `unreadMax` fois) ; sans réponse lisible : aucun travail connu
        settled = async () => {
          for (let i = 0;; i++) {
            const j = await current();
            if (j !== UNREAD) return j;
            if (i >= W.unreadMax) return null;
            await new Promise(res => setTimeout(res, W.pollMs));
            if (!alive()) return null;
          }
        };
    // UN écouteur et UNE boucle de suivi au plus par boîte (la Carte redessine quand la réponse change, Carburant à son retour) : ce dessin remplace celui d'avant sur la même boîte, une boîte retirée du document arrête sa boucle
    box.__abPaint?.stop?.();
    const mine = box.__abPaint = {
      dead: false
    };
    const alive = () => !mine.dead && box.isConnected;
    mine.stop = () => {
      mine.dead = true;
      window.removeEventListener?.('aerodb:building', onBuilding);
    };
    // « en construction… » et « Arrêter » pour CE travail (qui annule CE travail, par son id) ; gardé comme dernier travail vu en cours
    let memo = false;
    const showBuilding = j => {
      const p = Number.isInteger(j.done) && Number.isInteger(j.total) && j.total > 0 && j.done > 0 && j.done <= j.total && j.unit ===
        'zones' ? [j.done, j.total] : null,
        id = j.id;
      if (j.id !== SEEN.stopped) {
        SEEN.job = j;
        SEEN.launcher = launcher;
      }
      stopper = () => {
        SEEN.stopped = id;
        forget(); // arrêté : oublié aussitôt
        return Promise.resolve(launcher.call ? launcher.call('regen/job/cancel', {
          id
        }) : launcher.request?.('regen/job/cancel', {
          json: {
            id
          }
        })).catch(() => {});
      };
      draw(`<p data-state="building">${esc(tt(W.building(p)))}</p>${outline('data-stop', W.stop)}`);
    };
    const adopt = async () => {
      if (following || ctl || !alive()) {
        if (reading) pending = true;
        return;
      }
      following = true;
      reading = true;
      pending = false;
      let j;
      try {
        j = await settled();
        // un travail a démarré pendant la lecture (le signal est parti une fois, la réponse lue est peut-être d'avant) : relue avant de conclure
        while (pending && alive() && !(builds(j) && j.state === 'running')) {
          pending = false;
          j = await settled();
        }
      } finally {
        following = false;
        reading = false;
      }
      if (!alive() || following || ctl) return;
      // le DERNIER travail de la base a échoué (la page s'est ouverte après sa fin) : la même phrase, avec sa cause, que si le bloc l'avait lancé ; la mise à jour d'après (« Réessayer ») la remplace
      // « Réessayer » seulement s'il rejoue ce travail même : le pays entier du bouton (aucune tranche : le besoin d'un vol ne se rejoue pas par ce bouton, il ne sait relancer que le pays entier) et le même pays
      const replays = x => !!a.canUpdate && !(Array.isArray(x.args?.slices) && x.args.slices.length) && Array.isArray(x.args
        ?.zones) && Array.isArray(a.ids) && x.args.zones.length === a.ids.length && x.args.zones.every(z => a.ids.includes(z));
      // le dernier travail du lanceur n'est pas toujours celui de CE bloc : une mise à jour qui ne porte aucun de ses pays (la lecture des routes NAT) n'en dit rien ; le dernier échec que la page a gardé pour ses pays le dit alors
      const concerns = x => builds(x) && x.args.zones.some(z => z !== 'nat' && (!a.ids
          ?.length || a.ids.includes(z))),
        kept = () => [...KEPT.entries()].filter(([z]) => !a.ids?.length || a.ids.includes(z)).map(([, v]) => v).sort((p, q) => q
          .at - p.at)[0]?.job;
      if (!builds(j) || j.state !== 'running') {
        if (
          memo
        ) { // un travail gardé que le lanceur ne dit plus (réponse LISIBLE : aucun travail, ou fini) : oublié, le dessin normal revient
          memo = false;
          forget();
          idle();
        }
        const last = j && concerns(j) ? j : kept();
        return last && BUILDS.includes(last.verb) && (last.state === 'error' || last.state === 'done' && last.result?.ok ===
            false) ?
          failed(last, replays(last)) : undefined;
      }
      following = true;
      let end = null,
        unread = 0;
      try {
        for (;;) {
          memo = false;
          showBuilding(j);
          await new Promise(res => setTimeout(res, W.pollMs));
          if (!alive()) return;
          const n = await current();
          if (!alive()) return;
          if (n === UNREAD) { // une réponse illisible n'est pas la fin : on relit, jusqu'à la borne
            if (++unread > W.unreadMax) break;
            continue;
          }
          unread = 0;
          if (n && n.state === 'running') {
            j = n;
            continue;
          }
          end = n && n.id === j.id ? n : null;
          break;
        }
      } finally {
        following = false;
        stopper = null;
      }
      await finish(end, 'update', '', true);
    };
    const onBuilding = () => alive() ? adopt() : mine.stop();
    window.addEventListener?.('aerodb:building', onBuilding);
    box.onclick = e => {
      if (e.target.closest('[data-update]')) Promise.resolve(a.before?.()).catch(() => {}).then(() => run('update', {
        zones: a.ids,
        fetch: true,
        gesture: true, // le geste du pilote (un booléen fermé du lanceur) : seul lui prend la liste des hélistations du SIA
        ...(a.ead === false ? {
          ead: false
        } : {})
      }));
      else if (e.target.closest('[data-pickup]') && e.target.closest('[data-pickup]').dataset.pickup === HELI) Promise.resolve(api
        .heliportTake()).then(res => {
        // la liste des hélistations (le job `helistations/import`, pas celui de la base) : rien de pris n'est pas un échec ; la ligne dit pourquoi, les deux boutons restent
        if (res?.ok) return api.refresh?.(), done();
        note = {
          id: HELI,
          file: 'code_helistations_….pdf',
          why: res?.reason === 'not-the-list' ? 'not-the-list' : res?.reason === 'no-file' ? '' : 'failed'
        };
        view();
      });
      else if (e.target.closest('[data-pickup]')) run('pickup', {
        zones: a.ids,
        dry: false,
        build: true
      }, e.target.closest('[data-pickup]').dataset.pickup);
      else if (e.target.closest('[data-stop]') && ctl) {
        const b = e.target.closest('[data-stop]');
        b.disabled = true;
        b.textContent = tt(W.stopping);
        ctl.abort();
      } else if (e.target.closest('[data-stop]') && stopper) {
        const b = e.target.closest('[data-stop]');
        b.disabled = true;
        b.textContent = tt(W.stopping);
        stopper();
      }
    };
    idle();
    // un travail de la base vu en cours par un dessin d'avant, qui concerne ce bloc (un de ses pays ; jamais une lecture NAT seule) : « en construction… » aussitôt, puis le suivi reprend
    if (SEEN.job && SEEN.launcher === launcher && builds(SEEN.job) && SEEN.job.args.zones.some(z => z !== 'nat' && (!a.ids?.length || a
        .ids.includes(z)))) {
      memo = true;
      showBuilding(SEEN.job);
    }
    adopt();
    // la ligne de l'aide « Vous rejoignez une compagnie ? Commencez ici » sous le bloc, posée UNE fois par l'écran qui le dessine (`join` : ctx.help.joinLink, une promesse d'un nœud) et gardée à chaque redessin (setHtml) ; jamais sous une base périmée
    if (typeof join === 'function' && a.state !== 'stale') Promise.resolve().then(join).then(l => l && alive() && !box.querySelector(
      '[data-import]') && box.append(l), () => {});
  };

  /** Les pays CONSTRUITS sur ce poste, par le lanceur : UN `base/status` sans zones (lecture seule ; le lanceur répond pour les dossiers qu'il tient), les zones que la suite connaît dont l'état n'est pas
   *  `never-built`, une fois chacune ; null quand le lanceur ne répond pas, est occupé (409) ou n'existe pas (l'appelant revient aux pays publiés). Gardé 15 s par lanceur (le bloc le demande à chaque dessin). */
  const BUILT = new WeakMap();
  const builtHere = (launcher, zones) => {
    const info = launcher?.info?.();
    if (!info || info.lan || typeof launcher.job !== 'function') return Promise.resolve(null);
    const kept = BUILT.get(launcher);
    if (kept && Date.now() - kept.at < 15000) return kept.p;
    const zonesOf = res => res?.state === 'done' && res.result?.ok === true && res.result.zones && typeof res.result.zones ===
      'object' ? [
        ...new Set(Object.entries(res.result.zones).filter(([z, s]) => Object.hasOwn(zones, z) && s?.state !== 'never-built').map(([
          z
        ]) => z))
      ].slice(0, 60) : null;
    // bornée à 3 s : un lanceur qui ne répond pas ne suspend pas le bloc (les pays publiés, comme avant)
    const p = new Promise(res => {
      const timer = setTimeout(() => res(null), 3000);
      Promise.resolve().then(() => launcher.job('regen/job', {
        set: 'base',
        verb: 'status',
        args: {}
      }, {
        onProgress: () => {}
      })).then(r => res(zonesOf(r)), () => res(null)).finally(() => clearTimeout(timer));
    });
    BUILT.set(launcher, {
      at: Date.now(),
      p
    });
    return p;
  };

  /** Les pays que le poste définit pour sa base : { ids, stored, built? } (`aerodb.stationCoverage()`, déplacé ici d'aerodb.js : plafond I65, 21 déc. 2026). Sans fichier : les pays CONSTRUITS sur le poste quand son lanceur les dit
   *  (`built: true` ; 23 déc. 2026, la règle du besoin : le lanceur construit exactement les pays qu'il reçoit, « tous les pays publiés » élargissait la base à chaque « Mettre à jour »), sinon les pays publiés. */
  window.AeroDBBaseAbsent.covered = async (api, reader, zones, valueOf, launcher) => {
    const v = valueOf(await reader.read('cache/data/coverage.json', {
      policy: 'cache',
      kept: true
    }).catch(() => null));
    if (Array.isArray(v?.zones)) return {
      ids: [...new Set(v.zones.filter(z => typeof z === 'string' && Object.hasOwn(zones, z)))].slice(0, 60),
      stored: true
    };
    const built = await builtHere(launcher, zones);
    if (built?.length) return {
      ids: built,
      stored: false,
      built: true
    };
    return {
      ids: builtOf(await api.publication().catch(() => null)).filter(z => z !== 'nat'),
      stored: false
    };
  };

  /** Ce que le terrain habituel demande, SANS écran : le pays de CE terrain, le lanceur de CE poste, rien d'autre. `api`, `launcher`, `reader` : ceux d'aerodb.js. Jamais d'exception.
   *  → { zone, p } : la zone du catalogue du terrain (`api.reference.preview`) ; `state` quand il n'y a rien à faire : 'error' (terrain ou pays inconnu), 'already' (la zone est publiée ici),
   *  'launcher' (cet appareil n'a pas de lanceur qui le serve : ni lanceur, ni appareil appairé, ni verbe `base/update`). */
  async function homeZone(api, launcher, code) {
    await api.reference.ready();
    const p = api.reference.preview(String(code || '').toUpperCase());
    if (!p?.zone || !p.can) return {
      state: 'error'
    };
    if (p.already) return {
      state: 'already',
      zone: p.zone
    };
    const info = launcher?.info?.();
    if (!info || info.lan || typeof launcher.job !== 'function') return {
      state: 'launcher',
      zone: p.zone
    };
    const verbs = (await Promise.resolve(launcher.request?.('regen/verbs')).catch(() => null))?.body?.verbs;
    return Array.isArray(verbs) && verbs.includes('base/update') ? {
      zone: p.zone
    } : {
      state: 'launcher',
      zone: p.zone
    };
  }
  /** Données est-il FERMÉ à cet appareil ? Vrai seulement quand `device/level.json` dit 1 (Découverte) ou 2 (Courant) : Données est du niveau 3 (Complet) ; un fichier illisible ne ferme rien (le lien d'avant). */
  async function dataClosed(reader) {
    const r = await Promise.resolve(reader?.read?.('device/level.json', {
      policy: 'cache'
    })).catch(() => null);
    const v = r?.value?.level;
    return Number.isInteger(v) && v < 3;
  }
  /** Le pays est ajouté à la couverture du poste (cache/data/coverage.json) : AJOUT seulement (l'accord de BUGS, 21 déc. 2026) : la liste du fichier telle qu'elle est (rien retiré, même une zone que cette
   *  suite ne connaît pas) ; SANS fichier, ce pays SEUL (23 déc. 2026, la règle du besoin de l'utilisateur par l'ergonome : la couverture ne s'ÉLARGIT jamais seule, avant : toutes les zones publiées plus celle-ci) ;
   *  une écriture qui échoue n'arrête rien. */
  async function cover(api, reader, zone) {
    const cov = await api.stationCoverage().catch(() => null);
    const file = cov?.stored ? await Promise.resolve(reader?.read?.('cache/data/coverage.json', {
        policy: 'cache',
        kept: true
      })).catch(() => null) : null,
      had = file && Array.isArray(file.value?.zones) ? file.value.zones.filter(z => typeof z === 'string') : cov?.stored || cov?.built ?
      cov.ids : [];
    if (cov && !had.includes(zone) && typeof reader?.put === 'function') await Promise.resolve().then(() => reader.put(
      'cache/data/coverage.json', {
        zones: [...had, zone],
        updated_at: new Date().toISOString()
      })).catch(
      () => {}
    ); // une écriture refusée par le magasin LÈVE tout de suite (déclarée dans aerodb.js) : jamais une exception qui arrête la construction
  }
  /** Le geste qui DÉSIGNE un pays (`baseAbsent({ zone })`, 21 déc. 2026, l'ergonome : « aucun geste qui propose les données d'un pays ne mène à un écran fermé ») : le même bloc que le terrain habituel, SUR PLACE,
   *  pour cette zone seule (`ead: false`) : la phrase, les sites nommés avant le geste, « Ajouter {pays} », l'avancement et « Arrêter » dans le bloc. null : zone inconnue de la suite, ou déjà au cycle en vigueur. */
  async function one(api, launcher, pub, info, reader, opts) {
    const zone = opts.zone.toLowerCase(),
      nm = /^[a-z0-9-]{1,24}$/.test(zone) ? api.zoneNames(zone) : [];
    if (nm.length < 2) return null;
    const inForce = window.AeroDB.airacCycles(1)[0],
      cycle = newest(pub.base?.[zone]);
    if (cycle && cycle >= inForce) return null;
    const c = names([nm]);
    return {
      state: cycle ? 'stale' : 'absent',
      why: cycle ? 'cycle' : 'missing',
      ...await plan(api, launcher, info, {
        ids: [zone],
        head: [cycle ? W.stale(short(cycle), short(inForce)) : W.zoneMissing(c)],
        ead: false,
        rows: [{
          z: zone
        }]
      }),
      label: W.add(c),
      before: () => cover(api, reader, zone),
      again: () => window.AeroDBBaseAbsent(api, launcher, opts, reader)
    };
  }

  /** Le terrain habituel enregistré, son pays se construit sans bouton (l'utilisateur, 21 déc. 2026 : « la construction de ce pays se fait dès que c'est renseigné ») : la MÊME mise à jour que « Mettre à
   *  jour ma base » (base/update, `fetch: true`), pour ce pays SEUL, `ead: false` (jamais l'EAD sans compte). → { state: 'started' | 'already' | 'busy' | 'auto-running' | 'auto-nothing' | 'auto-gave-up' | 'auto-invalid' | 'auto-limit' | 'launcher' | 'error' } : 'started' : le travail est
   *  parti (son avancement : la pastille des travaux, le bloc complet), rien n'est attendu jusqu'à sa fin ; 'already' : la zone est publiée, aucune demande ; 'busy' : un travail tourne, aucune demande ; 'auto-running' (un travail d'office tourne déjà), 'auto-nothing' (tout est déjà pris pour ce cycle), 'auto-gave-up' (l'office a échoué deux fois ou a été interrompu deux fois : abandon), 'auto-invalid' (demande non admise ou catalogue illisible), 'auto-limit' (le plafond de requêtes) : les cinq mots, UNE cause chacun, que le lanceur refuse d'office, passés TELS QUELS (jamais « busy » : la page dirait qu'un autre travail est en cours d'une demande automatique arrêtée) ; 'launcher' :
   *  rien à lancer sur cet appareil. Ajoute le pays à la couverture du poste (cache/data/coverage.json, le format de Données : { zones, updated_at }) AVANT de lancer. */
  /** Le dernier échec de CHAQUE pays que cette page a demandé (le dernier travail du lanceur n'est pas toujours celui du bloc : la lecture des routes NAT à l'ouverture d'un écran est un vrai `base/update` qui le devient, 29 déc. 2026) :
   *  pays → { at, job } (un travail à la forme du lanceur : verbe, état, résultat, arguments), oublié à la réussite suivante de ce pays. Au plus 80 pays (le catalogue en compte moins) ; la page vivante seulement. */
  const KEPT = new Map();
  /** Les travaux que le bloc SUIT et dont il dit l'échec : ceux qui CONSTRUISENT ou mettent à jour la base d'un pays (l'ergonome, 29 déc. 2026 : une liste fermée de verbes, ici seulement). Une LECTURE (les routes NAT d'un écran qui s'ouvre : un `update` de la zone `nat` ;
   *  `status`, `scope`, `hosts`, `cycle`, la météo, les procédures d'un terrain, les cartes) n'en est pas : le bloc n'en dit rien, n'offre pas de l'arrêter, et elle n'est pas le « dernier travail » qui cacherait un échec. Un travail doit porter au moins un pays autre que `nat`. */
  const BUILDS = Object.freeze(['update', 'build', 'pickup', 'fetch']),
    builds = x => BUILDS.includes(x?.verb) && Array.isArray(x.args?.zones) && x.args.zones.some(z => z !== 'nat');
  // le dernier travail de la base vu EN COURS, gardé au niveau du module (l'ergonome et Features, 29 déc. 2026, K3318 : Carburant redessine son corps pendant le travail, `paint` dessine une boîte NEUVE) : un nouveau dessin montre « en construction… » aussitôt, pour ce travail, s'il concerne le bloc ; oublié dès qu'il est fini, arrêté, ou qu'une réponse LISIBLE dit qu'il n'est plus
  const SEEN = {
      job: null,
      launcher: null,
      stopped: '' // l'id du dernier travail ARRÊTÉ par le pilote : le lanceur peut le dire encore en cours un instant, il n'est pas gardé de nouveau
    },
    forget = () => {
      SEEN.job = SEEN.launcher = null;
    };
  const keep = (zone, job) => {
    if (job) KEPT.set(zone, {
      at: Date.now(),
      job
    });
    else KEPT.delete(zone);
    while (KEPT.size > 80) KEPT.delete(KEPT.keys().next().value);
  };
  const REREAD_MS =
    4000; // la relecture de l'arbre n'est attendue que ce temps : un réseau qui décroche ne retient ni la fin du travail (la file de `take`, le `add` du même pays qui le rejoint) ni `refresh()` (Sécurisation, 29 déc. 2026)
  /** LA base relit MAINTENANT (l'ergonome, 29 déc. 2026 : le travail fini, la base du pays répond sans attendre la synchronisation de fond, dix minutes plus tard ; le vol demande ses données, la route se calcule, sans terrain habituel) : appelée UNE fois par travail
   *  qui a RÉUSSI, par celui qui voit sa fin (`launch` : `take` du besoin d'un vol, `add` du terrain habituel) ; un échec ou un arrêt ne déclenche rien. Le même geste que le passage de fond pour les références : l'arbre du dépôt relu (l'index de la base, une lecture du poste ou du dépôt
   *  des données, jamais un site d'éditeur), puis `refresh()` de la base, qui dit `refreshed` (l'événement que Carburant et la Carte écoutent). Ni minuterie ni sondage ; ne lève jamais. */
  async function reread(api, reader) {
    let timer;
    try {
      // une BORNE sur une attente (pas un rattrapage) : passé le délai, `refresh()` part quand même, la relecture en retard continue sans rien retenir
      await Promise.race([Promise.resolve(reader?.revalidate?.(['sia/base/index.json'])).catch(() => null), new Promise(res => timer =
        setTimeout(res, REREAD_MS))]);
      api.refresh?.();
    } catch {} finally {
      clearTimeout(timer);
    }
  }
  /** La mise à jour d'UN pays, le chemin commun du terrain habituel et du besoin d'un vol : rien en cours, la couverture du poste d'abord, puis UN `base/update` de ce pays seul (`fetch`, `ead: false`) ; `auto` : la page le lance SANS
   *  geste (le besoin d'un vol) et le lanceur le cède au geste du pilote (la clé n'est lue que pour sa liste d'office). → { state: 'started' | 'busy' | 'launcher' | 'error' | 'auto-running' | 'auto-nothing' | 'auto-gave-up' | 'auto-invalid' | 'auto-limit', end } : `state` dit le travail
   *  parti (au premier avancement) ou pourquoi il n'est pas parti ; `end` : promesse de sa fin, { ok: boolean }, jamais rejetée ; `auto-*` : les cinq mots, UNE cause chacun, que le lanceur refuse d'office (tools/regen_auto.py AUTO_WORDS). */
  async function startJob(api, launcher, reader, zone, auto, slices) {
    const cur = await Promise.resolve(launcher.current?.('regen/job')).catch(() => null);
    if (cur?.id) return {
      state: 'busy'
    };
    await cover(api, reader, zone);
    let told = false,
      over,
      code;
    const end = new Promise(r => over = r),
      // la cause d'un échec, dans la liste fermée du lanceur (frame/lib/fault_text.js FAULT_CODES) : jamais son texte, jamais un code hors liste
      faultOf = x => ['denied', 'missing', 'network', 'invalid', 'failed'].includes(x?.code) ? x.code : undefined,
      // les mots fermés du refus d'office du lanceur (tools/regen_auto.py AUTO_WORDS), UNE cause chacun : passés TELS QUELS (tout autre 409 : `busy`)
      stateOf = e => e?.status === 409 ? ['auto-gave-up', 'auto-invalid', 'auto-limit', 'auto-nothing', 'auto-running', 'manual',
        'not-personal'
      ].includes(e
        .reason) ? e.reason :
      'busy' : e
      ?.offline || e?.refused ? 'launcher' :
      e?.ok === false && !e.cancelled ? 'error' : 'started',
      state = await new Promise(res => {
        // le suivi reste ouvert tant que la page vit (l'arrêter ARRÊTERAIT le travail) ; la page rechargée le retrouve par la pastille des travaux
        unjoin(launcher); // une mise à jour commence
        Promise.resolve(launcher.job('regen/job', {
          set: 'base',
          verb: 'update',
          args: {
            zones: [zone],
            fetch: true,
            ead: false,
            ...(Array.isArray(slices) && slices.length ? {
              slices
            } : {})
          },
          why: 'update-data',
          ...(auto === true ? {
            auto: true
          } : {})
        }, {
          onProgress: () => (told || (told = true, window.dispatchEvent?.(new CustomEvent('aerodb:building'))), res('started'))
        })).then(e => {
          unjoin(launcher); // elle est finie : la relecture (`reread`, `over`) lit à neuf
          code = faultOf(e);
          res(stateOf(e));
          // un travail ANNULÉ n'est pas une réussite (Sécurisation, R1 : sinon la copie serait « tenue » une minute) ; ni un travail fini (`state: 'done'`, donc `ok: true` en haut) dont le RÉSULTAT dit `ok: false` (un site a échoué : la forme réelle du lanceur)
          const ok = stateOf(e) === 'started' && e?.cancelled !== true && e?.result?.ok !== false;
          // seul un travail qui a VRAIMENT tourné s'inscrit (réussi ou échoué) : un refus du lanceur (`busy`, `auto-*`) ou un lanceur absent n'est pas un échec, il n'inscrit rien et n'efface pas un vrai échec déjà gardé
          if (['started', 'error'].includes(stateOf(e)) && !e?.cancelled) keep(zone, ok ? null : {
            verb: 'update',
            state: 'error',
            result: e?.result,
            reason: e?.reason,
            args: {
              zones: [zone],
              ...(Array.isArray(slices) && slices.length ? {
                slices
              } : {})
            }
          });
          (ok ? reread(api, reader) : Promise.resolve()).then(() => over({
            ok
          }));
        }, x => {
          unjoin(launcher);
          code = faultOf(x);
          res('error');
          over({
            ok: false
          });
        });
      });
    return {
      state,
      end,
      code
    };
  }
  /** LA BORNE de `add` (l'ergonome, 29 déc. 2026 ; Sécurisation : une demande sans `auto` échappe au plafond du lanceur) : par pays et par session, AUCUN refus sous trois essais : (1) le travail du pays tourne : la demande le REJOINT (même réponse,
   *  aucun appel de plus) ; (2) moins d'une minute après une RÉUSSITE : la copie est tenue (`already`), rien n'est redemandé ; (3) moins d'une minute après un ÉCHEC : elle repart vraiment (redire l'échec sans essayer serait un refus déguisé) ;
   *  (4) au-delà de `tries` essais RÉELS du même pays dans la minute : `auto-limit`, rien n'est demandé. Un `busy` ou un lanceur absent n'est pas un essai. UNE seule constante. */
  const ADD_BOUND = Object.freeze({
      tries: 3,
      ms: 60000
    }),
    ADDED = new WeakMap(); // api → pays → { tries: [horloges], flight: la réponse tant que le travail tourne, okAt }
  /** UN travail par pays, quel que soit le chemin qui le demande (le démarrage à froid de K2472 : un vol saisi, puis le terrain habituel donné : `take` et `add` demandaient deux fois le même pays, 29 déc. 2026) : un travail de ce pays qui TOURNE et le COUVRE (le pays entier, sans tranche) est REJOINT
   *  par l'autre chemin : même réponse, aucun appel de plus, dans les deux sens ; un travail de quelques tranches ne couvre pas le pays entier (le pays entier est demandé comme avant) ; un travail fini n'est plus rejoint. `joined: true` dit qu'aucun appel n'est parti. */
  const FLYING = new WeakMap(); // api → pays → { whole, p } le travail demandé et en cours
  function launch(api, launcher, reader, zone, auto, slices) {
    const book = FLYING.get(api) || FLYING.set(api, new Map()).get(api),
      live = book.get(zone);
    // un GESTE (sans `auto`) ne reçoit jamais le refus d'office qu'une demande AUTOMATIQUE rejointe vient d'essuyer (`auto-limit`, `auto-gave-up`… : la garde du lanceur ne juge pas le geste) : il part pour lui-même
    if (live?.whole) return live.p.then(r => auto !== true && /^auto-/.test(r?.state || '') ? startJob(api, launcher, reader, zone, auto,
      slices) : {
      ...r,
      joined: true
    });
    const p = startJob(api, launcher, reader, zone, auto, slices);
    if (!live) {
      const mine = {
          whole: !(Array.isArray(slices) && slices.length),
          p
        },
        free = () => book.get(zone) === mine && book.delete(zone);
      book.set(zone, mine);
      p.then(r => r?.state === 'started' && r.end ? r.end.then(free, free) : free(), free);
    }
    return p;
  }
  window.AeroDBBaseAbsent.start = async (api, launcher, reader, code) => {
    try {
      const h = await homeZone(api, launcher, code);
      if (h.state) return {
        state: h.state
      };
      const book = ADDED.get(api) || ADDED.set(api, new Map()).get(api),
        z = book.get(h.zone) || book.set(h.zone, {
          tries: [],
          flight: null,
          okAt: -Infinity
        }).get(h.zone),
        now = Date.now();
      z.tries = z.tries.filter(t => now - t < ADD_BOUND.ms);
      if (z.flight) return await z.flight; // (1) le travail du pays tourne : la demande le rejoint
      if (now - z.okAt < ADD_BOUND.ms) return {
        state: 'already'
      }; // (2) une réussite d'il y a moins d'une minute : la copie est tenue
      if (z.tries.length >= ADD_BOUND.tries) return {
        state: 'auto-limit'
      }; // (4) trois essais réels dans la minute
      z.flight = launch(api, launcher, reader, h.zone).then(r => {
        if ((r.state === 'started' || r.state === 'error') && !r.joined) z.tries.push(Date
          .now()
        ); // un essai RÉEL : une demande partie (pas une demande jointe à un travail en cours : aucun appel) ; (3) un échec ne ferme rien
        if (r.state === 'started') r.end.then(x => {
          z.flight = null;
          if (x?.ok && !r.joined) z.okAt = Date
            .now(); // une demande jointe n'a rien appelé : ni essai ni réussite inscrits ici (Sécurisation)
        });
        else z.flight = null;
        return {
          state: r.state
        };
      }, () => {
        z.flight = null;
        return {
          state: 'error'
        };
      });
      return await z.flight;
    } catch {
      return {
        state: 'error'
      };
    }
  };
  /** Le pays dont un VOL a besoin (l'utilisateur, 23 déc. 2026, « un pays se lit dès qu'un vol en a besoin » ; le lot de l'ergonome du 24) : les codes du vol dans l'ordre (départ, arrivée, dégagements), le pays de chacun par le
   *  chemin du terrain habituel (`launch`), UN travail d'office à la fois : le premier part, les autres attendent la fin du précédent, réussie ou non. Un pays déjà demandé dans la session n'est pas redemandé, qu'il ait réussi ou échoué
   *  (le lanceur tient sa propre mémoire : l'échec ne se retente pas avant sa session suivante). Rien ne part pour un pays déjà publié, un code inconnu, sans lanceur, ou quand un travail tourne (non retenu : le vol suivant redemande).
   *  → { started: [zones parties], waiting: [zones à la suite], skipped: [{ icao, why }] } avec why ∈ unknown, already, launcher, busy, tried, auto-running, auto-nothing, auto-gave-up, auto-invalid, auto-limit, failed ; jamais d'exception. */
  const takeMem = new WeakMap(),
    TAKEN = ['spaces',
      'airways'
    ], // les couches que `base/update` prend par `slices` (les noms de LAYERS de tools/scope_rows.py ; procedures, ground_vfr, fra-rad ont leurs verbes)
    ZONE_ID = /^[a-z0-9][a-z0-9_-]{1,11}$/,
    // la liste des hélistations : trois refus du lanceur ne disent RIEN du poste et n'arrêtent pas la suite (la liste est déjà tenue pour ce cycle, ou ce pays n'a aucune source qui la donne) ; la demande est retenue (`tried`), jamais redemandée dans la session
    HELD = ['auto-nothing', 'manual', 'not-personal'],
    held = (x, st) => x?.slices?.[0] === 'heliports' && HELD.includes(st);
  /** Ce que `need` a décidé, EXÉCUTÉ (l'ergonome, 24 déc. 2026) : `take(needs)`, `needs` = [{ zone, layer, icao? }] de `need` (ou des codes de terrains : l'ancien transport, le pays entier). Les couches `spaces` et `airways` d'une même
   *  zone font UNE demande `base/update { zones: [zone], fetch, ead: false, slices }` (les couches dans l'ordre de TAKEN ; jamais `personal`) ; les autres couches (procedures, ground_vfr, fra-rad, pelicandromes) ont leurs verbes : elles sont rendues
   *  dans `left`, rien n'est lancé pour elles ici. UN travail d'office à la fois : le premier part, les autres attendent la fin du précédent, réussie ou non. Une zone et ses couches déjà demandées dans la session ne sont pas redemandées
   *  (le lanceur tient sa propre mémoire : l'échec ne se retente pas avant sa session suivante). Rien ne part sans lanceur, ou quand un travail tourne (non retenu : le vol suivant redemande).
   *  → { started, waiting: [{ zone, layer }] (un code de terrain : la zone seule), skipped: [{ zone?, icao?, layer?, why, code? }] (`code` : avec `why: 'failed'` seulement, la cause du lanceur dans sa liste fermée denied, missing, network, invalid, failed), left: [{ zone?, layer, icao? }] } avec why ∈ unknown, already, launcher, busy, tried, auto-running, auto-nothing, auto-gave-up, auto-invalid, auto-limit, failed ; jamais d'exception. */
  window.AeroDBBaseAbsent.take = async (api, launcher, reader, needs, opts) => {
    const out = {
      started: [],
      waiting: [],
      skipped: [],
      left: []
    };
    try {
      const mem = takeMem.get(api) || takeMem.set(api, {
          asked: new Set(),
          queue: [],
          running: false,
          nat: false,
          rad: null
        }).get(api),
        list = Array.isArray(needs) ? needs : [],
        // LE GESTE du pilote (« Réessayer », 29 déc. 2026 : un geste n'est jamais refusé) : `{ gesture: true }` ne consulte pas la mémoire de la session (`tried`) et n'envoie pas `auto` (il passe la garde d'office du lanceur) ;
        // le reste est `take` : mêmes tranches, UN travail à la fois, `busy` quand un travail tourne ; ce que le geste relance est retenu (le vol suivant ne le redemande pas)
        // Sécurisation (29 déc. 2026, C1) : le lanceur ne sait pas si c'est un clic, c'est la page qui l'affirme : `gesture: true` n'est honoré que pendant l'activation transitoire du navigateur ; elle est lue par aerodb.js à
        // l'ENTRÉE de l'appel (avant le chargement de ce fichier : la fenêtre n'est que de quelques secondes), `opts.gesture` n'est vrai que si elle l'était ; sinon l'appel est d'office (`auto: true`, `tried`, les gardes du lanceur)
        auto = opts?.gesture !== true,
        // le pays ENTIER d'un code de terrain (le terrain habituel : une ligne de `need` au rôle `home` { zone, role, icao } ; l'ancien transport : un code seul)
        codes = [...new Set(list.map(x => typeof x === 'string' ? x : x?.role === 'home' ? x.icao : '').filter(x => typeof x ===
          'string' && x.trim()).map(x => x.trim().toUpperCase()))].slice(0, 12),
        seen = new Set(),
        todo = [],
        // ce qui est dit d'une demande : une zone seule (un code de terrain), ou { zone, layer } par couche
        said = x => x.slices ? x.slices.map(layer => ({
          zone: x.zone,
          layer
        })) : [x.zone];
      for (const code of codes) {
        const h = await homeZone(api, launcher, code);
        if (h.state === 'error') out.skipped.push({
          icao: code,
          why: 'unknown'
        });
        else if (!seen.has(h.zone)) {
          seen.add(h.zone);
          if (h.state) out.skipped.push({
            icao: code,
            why: h.state === 'already' ? 'already' : 'launcher'
          });
          else if (auto && (mem.asked.has(h.zone) || mem.queue.some(q => q.key === h.zone))) out.skipped.push({
            icao: code,
            why: 'tried'
          });
          else todo.push({
            zone: h.zone,
            icao: code,
            key: h.zone,
            auto
          });
        }
      }
      // les couches de `need` : par zone, les couches prises par `slices` ensemble ; les autres sont rendues
      const by = new Map(),
        // la liste des hélistations (`heliports`, le besoin d'un vol en hélicoptère, 29 déc. 2026) : une demande à part par pays (`slices: ['heliports']`, jamais avec les autres tranches : le lanceur la prend seule, en UNE requête)
        heli = new Set();
      // les routes NAT (une ligne `{ layer: 'nat' }` de `need`, sans pays) : rendues à `natEnsure` de la base, qui garde ses bornes ; après les travaux des pays du vol (le lanceur ne fait qu'une opération à la fois)
      const wantNat = list.some(x => x && typeof x === 'object' && x.layer === 'nat' && !x.zone) && typeof api.natEnsure ===
        'function',
        // la prise du RAD (une ligne `{ layer: 'fra-rad', wait, dep, arr, fl, rules, date }` de `need`, l'ergonome, 29 déc. 2026) : `radEnsure` de la base, le SEUL appelant ; une fois par faits dans la session ; `wait` est dit au
        // lecteur (`out.rad.wait`) : `take` ne l'attend jamais (comme le travail d'un pays), c'est l'écran qui attend la fin (`on('rad')`, `radState()`) quand `wait` est vrai ; sans les cinq faits, la ligne reste dans `left`
        radLine = typeof api.radEnsure === 'function' ? list.find(x => x && typeof x === 'object' && x.layer === 'fra-rad' && !x
          .zone && typeof x.dep === 'string' && typeof x.arr === 'string' && Number.isInteger(x.fl) && typeof x.date === 'string') :
        null,
        radFacts = radLine ? {
          dep: radLine.dep,
          arr: radLine.arr,
          fl: radLine.fl,
          ...(radLine.rules ? {
            rules: radLine.rules
          } : {}),
          date: radLine.date
        } : null,
        radKey = radFacts ? 'rad|' + JSON.stringify(radFacts) : '',
        // sans lanceur de ce poste (aucun, appairé : `lan`), rien n'est demandé et AUCUNE attente n'est promise : `skipped` le dit
        radUsable = !!launcher?.info?.() && !launcher.info().lan && typeof launcher.job === 'function',
        // un travail à la fois : les routes NAT d'abord, puis la prise du RAD (le lanceur ne fait qu'une opération à la fois)
        tail = (n, r) => Promise.resolve(n ? api.natEnsure({
          why: 'flight-plan'
        }) : null).catch(() => null).then(() => r ? api.radEnsure(r) : null).catch(() => null),
        askNat = () => {
          if (wantNat) out.nat = 'asked';
          if (radFacts && !radUsable) out.skipped.push({
            layer: 'fra-rad',
            why: 'launcher'
          });
          else if (radFacts && !(auto && mem.asked.has(radKey))) {
            mem.asked.add(radKey);
            out.rad = {
              asked: true,
              wait: radLine.wait === true
            };
          } else if (radFacts) out.skipped.push({
            layer: 'fra-rad',
            why: 'tried'
          });
          const r = out.rad ? radFacts : null;
          if (mem.running) {
            mem.nat = mem.nat || wantNat;
            mem.rad = r || mem.rad;
          } else if (wantNat || r) tail(wantNat, r);
        };
      for (const o of list.filter(x => x && typeof x === 'object' && !(x.layer === 'nat' && !x.zone)).slice(0, 200)) {
        const zone = typeof o.zone === 'string' && ZONE_ID.test(o.zone) ? o.zone : '';
        if (zone && TAKEN.includes(o.layer)) by.set(zone, new Set([...(by.get(zone) || []), o.layer]));
        else if (zone && o.layer === 'heliports') heli.add(zone);
        else if (o === radLine) continue; // la prise du RAD : `radEnsure`, jamais rendue dans `left`
        else if (typeof o.layer === 'string' && o.layer.length <= 20 && !out.left.some(l => l.zone === (zone || undefined) && l
            .layer === o.layer && l.icao === (typeof o.icao === 'string' ?
              o.icao.slice(0, 8) : undefined))) out.left.push({
          ...(zone ? {
            zone
          } : {}),
          layer: o.layer,
          ...(typeof o.icao === 'string' ? {
            icao: o.icao.slice(0, 8)
          } : {})
        });
      }
      if (by.size || heli.size) {
        const info = launcher?.info?.(),
          here = !!info && !info.lan && typeof launcher.job === 'function' && ((await Promise.resolve(launcher.request?.(
            'regen/verbs')).catch(() => null))?.body?.verbs || []).includes('base/update');
        for (const [zone, set] of [...by, ...[...heli].map(z => [z, new Set(['heliports'])])]) {
          const slices = set.has('heliports') ? ['heliports'] : TAKEN.filter(l => set.has(l)),
            key = `${zone}|${slices.join()}`;
          if (!here) out.skipped.push(...slices.map(layer => ({
            zone,
            layer,
            why: 'launcher'
          })));
          else if (auto && (mem.asked.has(key) || mem.queue.some(q => q.key === key))) out.skipped.push(...slices.map(layer => ({
            zone,
            layer,
            why: 'tried'
          })));
          else todo.push({
            zone,
            slices,
            key,
            auto
          });
        }
      }
      if (!todo.length) {
        if (wantNat || radFacts) askNat();
        return out;
      }
      if (!auto) // le geste relance ce que la file d'attente tenait déjà : une seule fois
        for (let i = mem.queue.length - 1; i >= 0; i--)
          if (todo.some(t => t.key === mem.queue[i].key)) mem.queue.splice(i, 1);
      if (mem.running) { // le vol d'avant a encore des demandes à la suite : celles-ci se mettent derrière
        mem.queue.push(...todo);
        out.waiting.push(...todo.flatMap(said));
        if (wantNat || radFacts) askNat();
        return out;
      }
      const first = todo.shift();
      mem.running = true;
      if (wantNat || radFacts) askNat();
      const r = await launch(api, launcher, reader, first.zone, first.auto, first.slices).catch(() => ({
        state: 'error'
      }));
      if (r.state === 'started' || r.state === 'error' || held(first, r.state)) mem.asked.add(first
        .key); // demandé : réussi ou échoué, jamais redemandé dans la session ; busy, launcher : jamais demandé
      if (r.state === 'started') out.started.push(...said(first));
      else {
        const why = r.state === 'error' ? 'failed' : r.state,
          more = why === 'failed' && r.code ? {
            code: r.code
          } : {}, // la cause de l'échec (liste fermée du lanceur), pour la note de l'écran
          fail = x => x.slices ? x.slices.map(layer => ({
            zone: x.zone,
            layer,
            why,
            ...more
          })) : [{
            icao: x.icao,
            why,
            ...more
          }];
        out.skipped.push(...fail(first));
        if (r.state !== 'error' && !held(first, r
            .state)) { // un travail tourne, pas de lanceur, plafond ou refus : la suite ne part pas non plus
          mem.running = false;
          mem.nat = false;
          mem.rad = null;
          out.skipped.push(...todo.flatMap(fail));
          return out;
        }
      }
      mem.queue.push(...todo);
      out.waiting.push(...todo.flatMap(said));
      // la suite, en fond : un travail à la fois, chacun après la fin du précédent ; un travail d'un autre, le plafond ou un refus arrêtent la suite (non redemandée : le vol suivant la redemande)
      (async () => {
        try {
          if (r.end) await r.end;
          while (mem.queue.length) {
            const x = mem.queue.shift(),
              n = await launch(api, launcher, reader, x.zone, x.auto, x.slices).catch(() => ({
                state: 'error'
              }));
            if (n.state === 'started' || n.state === 'error' || held(x, n.state)) mem.asked.add(x.key);
            if (n.state !== 'started' && n.state !== 'error' && !held(x, n.state)) {
              mem.queue.length = 0;
              break;
            }
            if (n.end) await n.end;
          }
        } finally {
          mem.running = false;
          if (mem.nat || mem.rad) {
            const n = mem.nat,
              r = mem.rad;
            mem.nat = false;
            mem.rad = null;
            tail(n, r);
          }
        }
      })();
      return out;
    } catch {
      return out;
    }
  };
  /** Les sites qui servent le pays de ce terrain ([{ name }], `base/hosts` avec `ead: false`, rien d'écrit, aucun réseau) : [] sans pays, sans lanceur, quand la zone est déjà publiée ou sur toute réponse illisible. */
  window.AeroDBBaseAbsent.sites = async (api, launcher, reader, code) => {
    try {
      const h = await homeZone(api, launcher, code);
      if (h.state) return [];
      const res = await shared(launcher, 'hosts', {
        zones: [h.zone],
        ead: false
      });
      const hosts = res?.state === 'done' && Array.isArray(res.result?.hosts) ? res.result.hosts : [];
      return hosts.filter(n => typeof n === 'string' && n).slice(0, 12).map(n => ({
        name: n.slice(0, 80)
      }));
    } catch {
      return [];
    }
  };
})();
