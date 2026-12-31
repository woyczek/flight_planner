(() => {
  'use strict';
  // V3 — Réglages, la sauvegarde complète de l'appareil, côté écran (frame/settings/SPEC.md § 9, Q-0450) : les deux gestes de la carte « Sauvegarde de cet appareil » et ses lignes d'état. Le fichier
  // se construit et se lit dans backup.js (des fonctions pures) ; ce fichier-ci les appelle avec le stockage du navigateur et le cadre, dit le résultat, et ne garde rien d'autre que `lastBackup`
  // dans `device/settings.json` (de CET appareil, jamais synchronisé : les nombres de la ligne d'état sont ceux de CE navigateur et ne vont dans aucun fichier du dépôt).
  //   · « Sauvegarder » : le fichier `sog-appareil-<trigramme>-<date>.json` (le cadre par FrameData.dump(), le travail et les préférences du navigateur par le registre) est téléchargé ; une borne
  //     dépassée n'écrit AUCUN fichier et le dit ; un refus n'écrit rien, pas même `lastBackup`.
  //   · « Reprendre une sauvegarde… » : le fichier est lu en entier et vérifié AVANT toute écriture ; une question dit ce que la reprise fait (elle AJOUTE ce qui manque, ne remplace que ce qui est plus ancien ici ; ses comptes sont ceux de l'essai à blanc du cadre, `load(…, { dry: true })`) ; le compte
  //     qui suit dit ce qui a été ajouté ; la page propose de recharger. L'ancien fichier du cadre seul est repris, pour ses seuls documents.
  const {
    esc,
    now,
    T
  } = window.SogSettingsKit;
  const SELF = document.currentScript?.src || '';

  // textes de ce fichier, ajoutés aux textes communs des Réglages (window.SogSettingsT)
  Object.assign(T, {
    bkNever: ['Jamais sauvegardé. Vos missions et brouillons ne sont gardés que sur cet appareil.',
      'Never backed up. Your missions and drafts are kept only on this device.',
      'Noch nie gesichert. Ihre Missionen und Entwürfe werden nur auf diesem Gerät aufbewahrt.',
      'Nunca se ha guardado una copia. Sus misiones y borradores solo se conservan en este dispositivo.'
    ],
    // la phrase de la dernière sauvegarde et celle du résultat : {w} est la date et ce qui y était (voir `counts`), JAMAIS un « 0 » (le zéro se tait)
    bkLast: ['Dernière sauvegarde : {w}.', 'Last backup: {w}.', 'Letzte Sicherung: {w}.', 'Última copia: {w}.'],
    bkMis: ['{n} mission(s)', '{n} mission(s)', 'Missionen: {n}', 'misiones: {n}'],
    bkRep: ['{n} compte(s) rendu(s)', '{n} report(s)', 'Berichte: {n}', 'informes: {n}'],
    // ce que la V2 tient (le miroir `missionRegistry:v1`, `missionEditDraft:v1`, la base `defaIndex`) se dit « des anciennes pages » ; la ligne compte d'abord ce que la V3 a écrit (documents missions/…, cr/reports/…, brouillons)
    bkOld: ['Des anciennes pages : {w}.', 'From the old pages: {w}.', 'Aus den alten Seiten: {w}.', 'De las páginas antiguas: {w}.'],
    // un magasin des anciennes pages trop gros est laissé de côté SEUL et dit ; la sauvegarde n'est jamais refusée pour lui
    bkMissionsBig: ['Les missions des anciennes pages ne sont pas dans ce fichier : elles sont trop volumineuses.',
      'The missions of the old pages are not in this file: they are too large.',
      'Die Missionen der alten Seiten sind nicht in dieser Datei: Sie sind zu groß.',
      'Las misiones de las páginas antiguas no están en este archivo: son demasiado grandes.'
    ],
    bkReportsBig: ['Les comptes rendus des anciennes pages ne sont pas dans ce fichier : ils sont trop volumineux.',
      'The reports of the old pages are not in this file: they are too large.',
      'Die Berichte der alten Seiten sind nicht in dieser Datei: Sie sind zu groß.',
      'Los informes de las páginas antiguas no están en este archivo: son demasiado grandes.'
    ],
    // les comptes rendus des anciennes pages (V2, magasin `reports` de defaIndex) : portés par le fichier, jamais repris (le Compte rendu de la V3 écrit des documents cr/reports/, déjà repris avec les autres) ; dits AVANT d'accepter, redits à la fin
    bkAskReports: ['Les comptes rendus des anciennes pages ne sont pas repris : gardez ce fichier, ils y restent.',
      'The reports of the old pages are not restored: keep this file, they stay in it.',
      'Die Berichte der alten Seiten werden nicht übernommen: Bewahren Sie diese Datei auf, sie bleiben darin.',
      'Los informes de las páginas antiguas no se recuperan: conserve este archivo, siguen en él.'
    ],
    bkDra: ['{n} brouillon(s)', '{n} draft(s)', 'Entwürfe: {n}', 'borradores: {n}'],
    bkMissionsOut: ['Les missions des anciennes pages ne sont pas dans ce fichier.',
      'The missions of the old pages are not in this file.',
      'Die Missionen der alten Seiten sind nicht in dieser Datei.', 'Las misiones de las páginas antiguas no están en este archivo.'
    ],
    // ce qui a changé depuis la sauvegarde : les missions, comptes rendus et brouillons de la V3 comparés à leur empreinte d'alors ; la ligne se TAIT quand elle ne voit rien (jamais « rien de nouveau » : la sauvegarde porte aussi d'autres documents que ces trois genres) ou ne peut pas comparer
    bkSinceTodo: ['Depuis : {w} à sauvegarder.', 'Since then: {w} to back up.', 'Seitdem zu sichern – {w}.',
      'Por guardar desde entonces — {w}.'
    ],
    bkSaved: ['Sauvegardé : {w}.', 'Backed up: {w}.', 'Gesichert: {w}.', 'Copia hecha: {w}.'],
    bkWithheld: ['{x} élément(s) n’ont pas été mis dans le fichier (secrets, chemins).',
      '{x} item(s) were left out of the file (secrets, paths).',
      '{x} Element(e) wurden nicht in die Datei übernommen (Geheimnisse, Pfade).',
      '{x} elemento(s) no se pusieron en el fichero (secretos, rutas).'
    ],
    bkBound: ['Cet appareil dépasse la taille d’une sauvegarde : aucun fichier n’a été écrit.',
      'This device is over the size of a backup: no file was written.',
      'Dieses Gerät überschreitet die Größe einer Sicherung: Es wurde keine Datei geschrieben.',
      'Este dispositivo supera el tamaño de una copia: no se ha escrito ningún fichero.'
    ],
    bkAsk: ['Reprendre la sauvegarde du {d} ?', 'Restore the backup of {d}?', 'Sicherung vom {d} übernehmen?',
      '¿Recuperar la copia del {d}?'
    ],
    // la reprise AJOUTE ce qui manque ici et ne REMPLACE que ce qui est plus ancien ici (un document du cadre dont la copie du fichier est plus récente) ; les clés du navigateur et la base des anciennes pages : ajout seul
    bkAskWhat: ['Cela ajoute ce qui manque ici et ne remplace que ce qui est plus ancien ici.',
      'This adds what is missing here and only replaces what is older here.',
      'Das fügt hinzu, was hier fehlt, und ersetzt nur, was hier älter ist.',
      'Esto añade lo que falta aquí y solo reemplaza lo que aquí es más antiguo.'
    ],
    // la ligne des comptes de la question, qui ANNONCE ce que la note de fin dira (l'essai à blanc du cadre, 30 déc., l'ergonome) : « 1 élément à ajouter, 2 à mettre à jour, 3 gardés tels quels, 1 conflit. » (les zéros tus, le premier compte non nul prend le mot « élément » ; un conflit : le mot de la note de fin)
    bkAskAdd: ['{n}\u00a0élément(s) à ajouter', '{n}\u00a0item(s) to add', '{n}\u00a0Element(e) hinzuzufügen',
      '{n}\u00a0elemento(s) por añadir'
    ],
    bkAskDiff: ['{n}\u00a0élément(s) à mettre à jour', '{n}\u00a0item(s) to update', '{n}\u00a0Element(e) zu aktualisieren',
      '{n}\u00a0elemento(s) por actualizar'
    ],
    bkAskKept: ['{n}\u00a0élément(s) gardé(s) tel(s) quel(s)', '{n}\u00a0item(s) kept as they are',
      '{n}\u00a0Element(e) unverändert behalten',
      '{n}\u00a0elemento(s) conservado(s) tal cual'
    ],
    bkAskDiffS: ['{n}\u00a0à mettre à jour', '{n}\u00a0to update', '{n}\u00a0zu aktualisieren', '{n}\u00a0por actualizar'],
    bkAskKeptS: ['{n}\u00a0gardé(s) tel(s) quel(s)', '{n}\u00a0kept as they are', '{n}\u00a0unverändert behalten',
      '{n}\u00a0conservado(s) tal cual'
    ],
    // le fichier vient d'un AUTRE pilote : dit en tête, et « Annuler » est le bouton plein (la reprise met en file des écritures vers les fichiers communs de la compagnie)
    bkAskOther: ['Cette sauvegarde a été faite par {w}, pas par vous.', 'This backup was made by {w}, not by you.',
      'Diese Sicherung wurde von {w} erstellt, nicht von Ihnen.', 'Esta copia la hizo {w}, no usted.'
    ],
    // une conséquence que le pilote lit AVANT d'accepter : les documents du cadre que le fichier porte partent au dépôt à la prochaine synchronisation (le nombre est un plafond : ceux que l'appareil a déjà ne repartent pas)
    // l'envoi au dépôt : le nombre EXACT d'écritures que la reprise met en file (l'essai à blanc du cadre) ; sans essai, seul le total est connu : un plafond (« Jusqu'à »)
    bkAskRepo: ['{d}\u00a0élément(s) à renvoyer au dépôt de données à la prochaine synchronisation.',
      '{d}\u00a0item(s) will be sent to the data repository at the next synchronisation.',
      '{d}\u00a0Element(e) zum Senden an das Daten-Repository bei der nächsten Synchronisierung.',
      '{d}\u00a0elemento(s) se enviará(n) al repositorio de datos en la próxima sincronización.'
    ],
    bkAskRepoMax: ['Jusqu’à {d}\u00a0élément(s) à renvoyer au dépôt de données à la prochaine synchronisation.',
      'Up to {d}\u00a0item(s) will be sent to the data repository at the next synchronisation.',
      'Bis zu {d}\u00a0Element(e) zum Senden an das Daten-Repository bei der nächsten Synchronisierung.',
      'Hasta {d}\u00a0elemento(s) se enviará(n) al repositorio de datos en la próxima sincronización.'
    ],
    bkGo: ['Reprendre', 'Restore', 'Übernehmen', 'Recuperar'],
    bkAskOld: ['Ce fichier est une ancienne sauvegarde : seuls les documents du cadre sont repris.',
      'This file is an old backup: only the documents of the frame are taken.',
      'Diese Datei ist eine alte Sicherung: Nur die Dokumente des Rahmens werden übernommen.',
      'Este fichero es una copia antigua: solo se recuperan los documentos del marco.'
    ],
    // la question : un zéro se tait (« Rien à ajouter ni à mettre à jour : 2 gardés tels quels. »)
    bkAskNone: ['Rien à ajouter ni à mettre à jour : {k}\u00a0gardé(s) tel(s) quel(s)',
      'Nothing to add or update: {k}\u00a0kept as they are',
      'Nichts hinzuzufügen oder zu aktualisieren: {k}\u00a0unverändert behalten',
      'Nada que añadir ni actualizar: {k}\u00a0conservado(s) tal cual'
    ],
    // la note de fin : UNE liste, les zéros tus ; un seul compte non nul, l'ajout : « 1 élément ajouté » ; tout à zéro : « rien de nouveau »
    bkDone: ['Sauvegarde reprise : {w}.', 'Backup restored: {w}.', 'Sicherung übernommen: {w}.', 'Copia recuperada: {w}.'],
    bkDoneNone: ['Sauvegarde reprise : rien de nouveau dans ce fichier.', 'Backup restored: nothing new in this file.',
      'Sicherung übernommen: Nichts Neues in dieser Datei.', 'Copia recuperada: nada nuevo en este archivo.'
    ],
    // le PREMIER compte non nul prend le nom : l'ajout (« 1 élément ajouté »), puis « 2 mis à jour, 1 gardé tel quel, 1 conflit »
    bkSumAddedAlone: ['{n} élément(s) ajouté(s)', '{n} item(s) added', '{n} Element(e) hinzugefügt', '{n} elemento(s) añadido(s)'],
    bkSumUpdated: ['{n} mis à jour', '{n} updated', '{n} aktualisiert', '{n} actualizado(s)'],
    bkSumKept: ['{n} gardé(s) tel(s) quel(s)', '{n} kept as they were', '{n} unverändert behalten', '{n} conservado(s) tal cual'],
    // un conflit du fichier est l'enregistrement d'un conflit PASSÉ, ajouté à la liste : « 3 conflits » dans la question se lirait « la reprise va en créer trois » (l'ergonome, 30 déc.) ; le même mot dans la question et dans la note de fin ; l'allemand sans « frühere(r) » (la marque (r) n'existe pas dans frame/lib/plural.js : « 1 früherer », « 3 frühere »)
    bkSumConflicts: ['{n}\u00a0conflit(s) passé(s)', '{n}\u00a0past conflict(s)', '{n}\u00a0Konflikt(e) von früher',
      '{n}\u00a0conflicto(s) anterior(es)'
    ],
    bkTakenFailed: ['{n} élément(s) n’ont pas pu être écrits : le navigateur manque de place.',
      '{n} item(s) could not be written: the browser is out of room.',
      '{n} Element(e) konnten nicht geschrieben werden: Dem Browser fehlt der Platz.',
      '{n} elemento(s) no se pudieron escribir: al navegador le falta espacio.'
    ],
    // la reprise des missions de la base : ajout seulement ; deux causes de refus, sans promesse et sans le texte du navigateur
    // la base des missions absente : ce qu'on sait AVANT se dit AVANT (la question ne compte pas ces missions) ; la V3 ne crée jamais cette base (Création de missions) et la reprise ne demande aucun geste ; la note de fin redit la phrase de l'écriture refusée (une seule phrase pour les deux échecs)
    bkAskNoIdx: ['Les missions des anciennes pages ne seront pas reprises sur cet appareil : gardez ce fichier, elles y restent.',
      'The missions of the old pages will not be restored on this device: keep this file, they stay in it.',
      'Die Missionen der alten Seiten werden auf diesem Gerät nicht übernommen: Bewahren Sie diese Datei auf, sie bleiben darin.',
      'Las misiones de las páginas antiguas no se recuperarán en este dispositivo: conserve este archivo, siguen en él.'
    ],
    // la note de fin quand la base n'existe pas : « une seconde fois » n'y servirait à rien
    bkIdxAbsent: ['Les missions des anciennes pages n’ont pas été reprises sur cet appareil : elles restent dans ce fichier.',
      'The missions of the old pages were not restored on this device: they stay in this file.',
      'Die Missionen der alten Seiten wurden auf diesem Gerät nicht übernommen: Sie bleiben in dieser Datei.',
      'Las misiones de las páginas antiguas no se recuperaron en este dispositivo: siguen en este archivo.'
    ],
    // l'écriture refusée : le reste est repris (ses comptes non nuls devant), les missions des anciennes pages non ; une seconde reprise peut réussir
    bkIdxRefused: [
      'Sauvegarde reprise{w}, sauf les missions des anciennes pages : cet appareil n’a pas pu les enregistrer. Reprenez ce fichier une seconde fois.',
      'Backup restored{w}, except the missions of the old pages: this device could not save them. Restore this file a second time.',
      'Sicherung übernommen{w}, außer den Missionen der alten Seiten: Dieses Gerät konnte sie nicht speichern. Übernehmen Sie diese Datei ein zweites Mal.',
      'Copia recuperada{w}, salvo las misiones de las páginas antiguas: este dispositivo no pudo guardarlas. Recupere este archivo una segunda vez.'
    ],
    bkReload: ['Recharger', 'Reload', 'Neu laden', 'Recargar'],
    bkHash: ['Ce fichier est abîmé : rien n’a été repris.', 'This file is damaged: nothing was taken.',
      'Diese Datei ist beschädigt: Es wurde nichts übernommen.', 'Este fichero está dañado: no se ha recuperado nada.'
    ],
    bkNewer: [
      'Ce fichier vient d’une version plus récente de la suite : mettez-la à jour, puis reprenez-le. Rien n’a été repris.',
      'This file comes from a newer version of the suite: update it, then restore it. Nothing was taken.',
      'Diese Datei stammt aus einer neueren Version der Suite: Aktualisieren Sie sie und übernehmen Sie die Datei dann. Es wurde nichts übernommen.',
      'Este fichero viene de una versión más reciente de la suite: actualícela y recupérelo. No se ha recuperado nada.'
    ],
    bkUseTake: ['Ce fichier est une sauvegarde complète : « Reprendre une sauvegarde… » le reprend. Rien n’a été remplacé.',
      'This file is a full backup: “Restore a backup…” restores it. Nothing was replaced.',
      'Diese Datei ist eine vollständige Sicherung: „Sicherung übernehmen…“ übernimmt sie. Es wurde nichts ersetzt.',
      'Este fichero es una copia completa: «Recuperar una copia…» la recupera. No se ha sustituido nada.'
    ]
  });

  /** Le compteur des modifications pas encore sauvegardées (`defaLocalStore:pending`, écrit par les pages V2), lu STRICTEMENT comme `unsavedMissions` de frame/lib/device_reset.js (un entier de 1 à 1 000 000 ;
   *  tout autre texte dit la phrase générique, jamais le silence) : null (rien de nouveau), { n } ou { n: null }. Le cas de ce lot compare les deux lectures. */
  const pending = (store = window.localStorage) => {
    let v;

    try {
      v = store?.getItem?.('defaLocalStore:pending');
    } catch {
      return null;
    }
    if (v === null || v === undefined || v === '0') return null;
    return /^[1-9]\d{0,6}$/.test(String(v)) && Number(v) <= 1000000 ? {
      n: Number(v)
    } : {
      n: null
    };
  };

  /** Ce que la sauvegarde tenait, en une suite : « 2 missions, 1 brouillon » ; un zéro se tait (« 0 brouillon » ne dit rien d'utile), « » quand il n'y a rien. */
  const num = x => Number.isInteger(x) && x >= 0 ? x : 0;
  const counts = (say, missions, reports, drafts) => [missions > 0 ? say(T.bkMis, {
    n: missions
  }) : '', reports > 0 ? say(T.bkRep, {
    n: reports
  }) : '', drafts > 0 ? say(T.bkDra, {
    n: drafts
  }) : ''].filter(Boolean).join(', ');

  /** Ce que les anciennes pages tenaient : « Des anciennes pages : 5 missions, 1 brouillon. » (rien quand il n'y a rien). */
  const oldCounts = (say, o) => {
    const w = counts(say, num(o?.missions), 0, num(o?.drafts));

    return w ? say(T.bkOld, {
      w
    }) : '';
  };
  /** Ce que les anciennes pages n'ont PAS mis dans le fichier, en phrases : un magasin trop gros (`big`) se dit « trop nombreux » ; des missions hors du fichier (`missions: null`) se disent sans nombre (jamais « 0 missions »). */
  const oldWarnings = (c, o, big) => [big?.missions ? T.bkMissionsBig : o?.missions === null ? T.bkMissionsOut : null, big?.reports ? T
      .bkReportsBig : null
    ]
    .filter(Boolean).map(w => c.t(w));

  /** Les lignes d'état de la carte (SPEC § 9), en encre ordinaire : jamais sauvegardé, ou la dernière sauvegarde (date de la langue, nombres de CE navigateur) et ce qui a changé depuis. */
  function statusHtml(env) {
    const {
      c,
      prefs
    } = env,
    say = window.SogSettingsKit.agreeT(c.t),
      last = prefs?.lastBackup;

    if (!last || typeof last.at !== 'string') return `<div data-backup-status><p data-backup-last>${esc(c.t(T.bkNever))}</p></div>`;
    const d = last.docs && typeof last.docs === 'object' ? last.docs : {},
      o = last.old && typeof last.old === 'object' ? last.old : {},
      line = [say(T.bkLast, {
        w: [window.FrameDayText.moment(last.at, c.t), counts(say, num(d.missions), num(d.reports), num(d.drafts))].filter(Boolean)
          .join(' · ')
      }), oldCounts(say, o), ...oldWarnings(c, o, last.big)].filter(Boolean).join(' ');

    if (last.seen && typeof last.seen === 'object') setTimeout(() => fillSince(env, last.seen),
      0); // la ligne « depuis » : calculée à part, une fois la carte dessinée

    return `<div data-backup-status><p data-backup-last>${esc(line)}</p>${last.seen && typeof last.seen === 'object' ? '<p data-backup-since></p>' : ''}</div>`;
  }
  /** La ligne « depuis » : les missions, comptes rendus et brouillons de la V3 d'aujourd'hui (les copies du cadre) comparés à l'empreinte de la dernière sauvegarde. « Depuis : 1 compte rendu, 2 missions à sauvegarder. » (un zéro se tait) ; la ligne reste VIDE quand elle ne voit rien dans ces trois genres ou ne peut pas comparer : aucune phrase de « rien », la sauvegarde porte aussi d'autres documents (fiches, flotte…) qu'elle ne compare pas encore. `data-since-done` dit que le calcul est fini (l'élément est attendu : la carte entre dans la page après son dessin). */
  async function fillSince(env, seen) {
    if (typeof document === 'undefined' || typeof window.FrameData?.cached !== 'function') return;
    let el = null;

    // la carte est posée dans la page APRÈS son dessin (`statusHtml` ne rend que du texte) : l'élément est attendu, 2 s au plus ; absent, la carte n'est plus à l'écran
    for (let i = 0; i < 40 && !(el = document.querySelector('[data-card=backup] [data-backup-since]')); i++) await new Promise(r =>
      setTimeout(r, 50));
    if (!el) return;
    let rows;
    const done = () => {
      el.dataset.sinceDone = '1';
    };

    try {
      // trois lectures par préfixe (jamais toute la base à chaque dessin de la carte)
      rows = (await Promise.all(['missions/', 'cr/reports/', 'cache/missions/'].map(p => window.FrameData.cached(p)))).flat();
    } catch {
      return done();
    }
    const n = window.SogBackup.sinceCounts(seen, rows),
      say = window.SogSettingsKit.agreeT(env.c.t),
      w = n ? counts(say, n.missions, n.reports, n.drafts) : '';

    if (w) el.textContent = say(T.bkSinceTodo, {
      w
    });
    done();
  }

  /** « Sauvegarder » : le fichier est construit (le cadre puis le navigateur) et téléchargé ; `lastBackup` et le compteur ne bougent qu'après. Rien n'est écrit si le fichier n'a pas pu se construire. */
  async function save(env) {
    const {
      c,
      bytes,
      again
    } = env,
    say = window.SogSettingsKit.agreeT(c.t),
      B = window.SogBackup;
    const dump = await c.FD.dump(),
      reset = await import(new URL('../lib/device_reset.js', SELF).href);
    const idx = await B.readIndexed(), // la base des pages V2 (lue seulement) : dans le fichier, par son schéma fermé
      // le fichier dépasserait sa borne à cause de la base des anciennes pages : le magasin qui le fait dépasser est laissé de côté SEUL (les comptes rendus d'abord, puis les missions), et dit ; jamais la sauvegarde entière refusée pour lui
      fit = await B.buildFitting({
        storage: window.localStorage,
        databases: idx.ok ? idx.databases : {},
        frame: JSON.parse(dump.text),
        release: c.version?.()?.version || '',
        originClass: reset.originClass(),
        hostName: location.hostname
      }),
      {
        built
      } = fit,
      big = {
        ...idx.big,
        ...fit.big
      };

    if (!built.ok) return c.notify(c.t(T.bkBound), 'err');
    const link = Object.assign(document.createElement('a'), {
      href: URL.createObjectURL(new Blob([built.text], {
        type: 'application/json'
      })),
      download: dump.name
    });

    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 1e4);
    const inIndex = built.file.databases?.defaIndex?.missions?.length || 0,
      mirror = B.workCounts(built.file.local),
      out = await B.missionsOut(built.file.local, window.localStorage, undefined, inIndex),
      // ce que la V3 a écrit (les documents du fichier), et ce que les anciennes pages tenaient (le miroir et la base : la plus fournie dit le nombre ; `null` : hors du fichier)
      docs = B.frameCounts(built.file.frame),
      seen = B.docStamps(built.file.frame?.docs),
      old = {
        missions: out ? null : Math.max(mirror.missions, inIndex),
        drafts: mirror.drafts
      },
      bigOnly = Object.fromEntries(Object.entries(big).filter(([, v]) => v)),
      prefs = (await c.own.get('device/settings.json', {
        cached: true
      })) || {};

    await c.own.put('device/settings.json', {
      ...prefs,
      lastBackup: {
        at: built.file.createdAt,
        docs,
        old,
        ...(seen ? {
          seen
        } : {}),
        ...(Object.keys(bigOnly).length ? {
          big: bigOnly
        } : {})
      },
      updated_at: now()
    });
    try {
      window.localStorage.setItem('defaLocalStore:pending', '0'); // le seul compteur : remis à zéro par une sauvegarde réussie
    } catch {
      /* le navigateur refuse : la ligne dira que des modifications ont eu lieu depuis */
    }
    const withheld = (built.dropped.secret || 0) + (built.dropped.place || 0) + (built.dropped.unreadable || 0) + (built.dropped
      .databases?.rows || 0);

    c.notify(say(T.bkSaved, {
      w: [counts(say, docs.missions, docs.reports, docs.drafts), bytes(built.counts.bytes, c.t, c.lang)].filter(Boolean)
        .join(', ')
    }) + [oldCounts(say, old), withheld ? say(T.bkWithheld, {
      x: withheld
    }) : ''].filter(Boolean).map(s => ` ${s}`).join(''), 'ok');
    for (const w of oldWarnings(c, old, bigOnly)) c.notify(w, 'warn'); // une sauvegarde qui ne tient pas tout ne se tait jamais
    return again();
  }

  /** Combien de documents du cadre le fichier porte et qui repartiront au dépôt (hors `device/`, jamais envoyé ; hors cache et référence, locaux) : les documents, puis les écritures en attente (hors suppressions). */
  /** Les documents du cadre que le fichier porte et que la reprise écrit ici (pas `device/`, ni les copies de cache ou de référence, ni une suppression en attente) : Map chemin → texte, l'écriture en attente l'emportant sur la copie. */
  const repoPaths = frame => new Map([...(Array.isArray(frame?.docs) ? frame.docs : []).filter(d => typeof d?.path === 'string' && !d.path
      .startsWith(
        'device/') && d.policy !== 'cache' && d.policy !== 'reference' && typeof d.text === 'string'), ...(Array.isArray(frame
      ?.pending) ? frame.pending : [])
    .filter(p => typeof p?.path === 'string' && !p.path.startsWith('device/') && typeof p.text === 'string')
  ].map(d => [d.path, d.text]));

  const REFUSALS = {
    hash: 'bkHash',
    newer: 'bkNewer'
  };

  /** L'essai à blanc de la reprise du cadre : `FrameData.load(frame, { mode: 'merge', dry: true })` rend les MÊMES comptes que la vraie reprise (ajoutés, mis à jour, gardés, à renvoyer, conflits) sans rien écrire ni mettre en file. Une SONDE d'abord, avec un fichier VIDE (sans effet même si le cadre ignorait `dry`) : sans `dry: true` en retour,
   *  le cadre ne connaît pas l'essai et le vrai fichier ne lui est jamais donné (il serait repris pour de bon, avant la question). null : pas de compte (cadre pas prêt, fichier refusé, essai inconnu) ; sinon les cinq comptes, des entiers. */
  async function rehearse(c, frame) {
    const num = v => Number.isInteger(v) && v > 0 ? v : 0;

    try {
      if ((await c.FD.load({
          format: 'sog-frame-export/1',
          docs: [],
          pending: [],
          conflicts: []
        }, {
          mode: 'merge',
          dry: true
        }))?.dry !== true) return null;
      const f = await c.FD.load(frame, {
        mode: 'merge',
        dry: true
      });

      return f?.dry === true ? {
        added: num(f.added),
        updated: num(f.updated),
        kept: num(f.kept),
        pending: num(f.pending),
        conflicts: num(f.conflicts)
      } : null;
    } catch {
      return null;
    }
  }
  /** La ligne des comptes de la question, celle que la note de fin dira ensuite : « 1 élément à ajouter, 2 à mettre à jour, 3 gardés tels quels, 1 conflit. », les zéros tus, le premier compte non nul prend le mot « élément » (le conflit garde le mot de la note de fin) ; ni à ajouter ni à mettre à jour : « Rien à ajouter ni à mettre à jour : 2 gardés tels quels. » (les conflits à la suite) ; rien du tout : pas de ligne. */
  function askLine(say, a, d, k, cf = 0) {
    if (!a && !d && !k && !cf) return '';
    const conflicts = cf ? say(T.bkSumConflicts, {
      n: cf
    }) : '';

    if (!a && !d && k) return `${[say(T.bkAskNone, {
      k
    }), conflicts].filter(Boolean).join(', ')}.`;
    const items = [
      [a, T.bkAskAdd, T.bkAskAdd],
      [d, T.bkAskDiff, T.bkAskDiffS],
      [k, T.bkAskKept, T.bkAskKeptS]
    ].filter(x => x[0]);

    return `${[...items.map((x, i) => say(i ? x[2] : x[1], {
      n: x[0]
    })), conflicts].filter(Boolean).join(', ')}.`;
  }

  /** La note de la reprise : UNE liste des comptes qui sont des NOUVELLES (ajouté, mis à jour, conflit ; « gardé tel quel » n'en est pas une, il suit seulement), les zéros tus, le premier compte non nul prend le nom (« 1 élément ajouté, 2 mis à jour ») ; « rien de nouveau dans ce fichier » SEULEMENT quand rien n'est nouveau ET que rien n'a échoué, rien n'a été écarté, rien ne manque (base des missions absente, comptes rendus des anciennes pages) ; sinon la phrase de ce qui n'est pas repris, seule ou derrière la liste. Rend { text, warn }. */
  function endNote(c, say, got, r) {
    const f = got.frame,
      parts = [],
      n = {
        a: (f?.added || 0) + got.keys.added + (got.index?.added || 0),
        u: f?.updated || 0,
        k: f?.kept || 0,
        c: f?.conflicts || 0
      },
      list = n.a || n.u || n.c ? [n.a ? say(T.bkSumAddedAlone, {
        n: n.a
      }) : '', n.u ? say(T.bkSumUpdated, {
        n: n.u
      }) : '', n.k ? say(T.bkSumKept, {
        n: n.k
      }) : '', n.c ? say(T.bkSumConflicts, {
        n: n.c
      }) : ''].filter(Boolean).join(', ') : '',
      state = got.index?.state,
      refused = !!got.index && state !== 'ok' && state !== 'absent',
      absent = state === 'absent',
      gaps = got.keys.failed || f?.skipped > 0 || refused || absent || r.reports;

    // l'écriture refusée porte sa propre phrase (« Sauvegarde reprise : …, sauf les missions des anciennes pages… »)
    if (refused) parts.push(say(T.bkIdxRefused, {
      w: list ? ` : ${list}` : ''
    }));
    else if (list) parts.push(say(T.bkDone, {
      w: list
    }));
    else if (!gaps) parts.push(c.t(T.bkDoneNone));
    // les missions de la base : une cause dite, jamais le texte du navigateur
    if (absent) parts.push(c.t(T.bkIdxAbsent));
    if (r.reports) parts.push(c.t(T.bkAskReports)); // redit à la fin
    if (got.keys.failed) parts.push(say(T.bkTakenFailed, {
      n: got.keys.failed
    }));
    if (f?.skipped > 0) parts.push(say(T.skipped, {
      n: f.skipped
    }));
    return {
      text: parts.filter(Boolean).join(' '),
      warn: !!(got.keys.failed || refused || absent || r.reports),
      changed: !!(n.a || n.u || n
        .c) // la reprise a changé quelque chose ici : seul cas où « Recharger » sert (sinon c'est un geste pour rien)
    };
  }

  /** « Reprendre une sauvegarde… » : le fichier est lu et vérifié ENTIER avant toute écriture ; un refus dit sa cause (liste fermée) et n'écrit rien. La question dit ce que la reprise fait ; le compte
   *  qui suit dit ce qui a été AJOUTÉ. */
  async function restore(env, file) {
    const {
      c,
      again
    } = env,
    say = window.SogSettingsKit.agreeT(c.t),
      B = window.SogBackup;
    const r = await B.read(file, window.localStorage);

    if (!r.ok) return c.notify(c.t(Object.hasOwn(REFUSALS, r.reason) ? T[REFUSALS[r.reason]] : T.badFile), 'err');
    const idxOk = r.index?.state === 'ok',
      lines = [say(T.bkAsk, {
        d: r.at ? window.FrameDayText.date(r.at, c.t) : '?'
      }), say(T.bkAskWhat)];
    let added = Object.keys(r.plan.add).length + (idxOk ? r.index.add : 0), // les missions de la base comptent avec les clés
      kept = r.plan.kept.length + (idxOk ? r.index.present : 0);
    const countAt = lines.length;

    if (r.legacy) lines.push(say(T.bkAskOld));
    const repo = repoPaths(r.frame);
    let diff = 0,
      cf = 0,
      toSend = repo.size;
    const mineTri = typeof env.id?.trigram === 'string' ? env.id.trigram : '';

    let f = null; // l'essai à blanc du cadre : sans lui, le nombre à renvoyer est le total du fichier (un plafond)

    if (r.frame) {
      // les documents du cadre comptent aussi, et par l'ESSAI À BLANC du cadre (`load(…, { dry: true })` : les mêmes décisions que la vraie reprise, donc les mêmes comptes que la note de fin, rien d'écrit) ; sans essai (cadre qui ne le connaît pas, pas prêt, fichier refusé) : on ne dit rien de faux, le plafond du dépôt est dit avec le total
      f = await rehearse(c, r.frame);

      if (f) {
        if (!r.legacy) {
          added += f.added;
          diff = f.updated;
          kept += f.kept;
          cf = f.conflicts;
        }
        toSend = f.pending;
      }
    }
    // l'envoi au dépôt, dit AVANT : N éléments (le nombre exact de l'essai à blanc), « Jusqu’à N » sans essai
    if (toSend) lines.push(say(f ? T.bkAskRepo : T.bkAskRepoMax, {
      d: toSend
    }));
    // le compte vient APRÈS celui du cadre, juste sous la phrase du geste ; rien du tout : pas de ligne
    if (!r.legacy && (added || diff || kept || cf)) lines.splice(countAt, 0, askLine(say, added, diff, kept, cf));
    // le fichier d'un AUTRE pilote : dit EN TÊTE ; les deux trigrammes doivent être renseignés et différer
    const other = !!(r.origin && mineTri && r.origin !== mineTri);

    if (other) lines.unshift(say(T.bkAskOther, {
      w: r.origin
    }));
    if (r.databases?.defaIndex?.missions?.length && r.index?.state === 'absent') lines.push(c.t(T
      .bkAskNoIdx)); // la base n'existe pas : dit AVANT, et ces missions ne sont pas comptées
    if (r.reports) lines.push(c.t(T.bkAskReports)); // les comptes rendus des anciennes pages : dit AVANT
    if (!await c.ask(lines, {
        ok: c.t(T.bkGo),
        danger: other // le fichier d'un autre pilote : « Annuler » est le bouton plein et le départ du clavier
      })) return;
    let got;

    try {
      got = await B.take(r, {
        storage: window.localStorage,
        load: (frame, o) => c.FD.load(frame, o)
      });
    } catch {
      return c.notify(c.t(T.badFile), 'err'); // le cadre a refusé le fichier : rien n'a été écrit ici
    }
    await c.reload();
    const end = endNote(c, say, got, r);

    c.notify(end.text, end.warn ? 'warn' : 'ok', end.changed ? {
      action: {
        label: c.t(T.bkReload),
        run: () => location.reload()
      }
    } : undefined);
    return again();
  }

  (window.SogSettingsParts ||= {}).backup = {
    statusHtml,
    save,
    restore,
    endNote,
    rehearse,
    askLine,
    pending
  };
})();
