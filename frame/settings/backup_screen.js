(() => {
  'use strict';
  // V3 — Réglages, la sauvegarde complète de l'appareil, côté écran (frame/settings/SPEC.md § 9, Q-0450) : les deux gestes de la carte « Sauvegarde de cet appareil » et ses lignes d'état. Le fichier
  // se construit et se lit dans backup.js (des fonctions pures) ; ce fichier-ci les appelle avec le stockage du navigateur et le cadre, dit le résultat, et ne garde rien d'autre que `lastBackup`
  // dans `device/settings.json` (de CET appareil, jamais synchronisé : les nombres de la ligne d'état sont ceux de CE navigateur et ne vont dans aucun fichier du dépôt).
  //   · « Sauvegarder » : le fichier `sog-appareil-<trigramme>-<date>.json` (le cadre par FrameData.dump(), le travail et les préférences du navigateur par le registre) est téléchargé ; une borne
  //     dépassée n'écrit AUCUN fichier et le dit ; un refus n'écrit rien, pas même `lastBackup`.
  //   · « Reprendre une sauvegarde… » : le fichier est lu en entier et vérifié AVANT toute écriture ; une question dit ce que la reprise fait (elle AJOUTE ce qui manque, n'écrase rien) ; le compte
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
    bkDra: ['{n} brouillon(s)', '{n} draft(s)', 'Entwürfe: {n}', 'borradores: {n}'],
    bkMissionsOut: ['Les missions de cet appareil ne sont pas dans ce fichier.', 'The missions on this device are not in this file.',
      'Die Missionen dieses Geräts sind nicht in dieser Datei.', 'Las misiones de este dispositivo no están en este archivo.'
    ],
    bkSince: ['{k} modification(s) depuis.', '{k} change(s) since.', '{k} Änderung(en) seitdem.', '{k} cambio(s) desde entonces.'],
    bkSinceNone: ['Rien de nouveau depuis.', 'Nothing new since.', 'Seitdem nichts Neues.', 'Nada nuevo desde entonces.'],
    bkSinceUnknown: ['Des modifications ont eu lieu depuis.', 'Changes have been made since.', 'Seitdem gab es Änderungen.',
      'Ha habido cambios desde entonces.'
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
    bkAskWhat: ['Cela ajoute ce qui manque ici et garde ce que cet appareil a déjà : rien n’est écrasé.',
      'This adds what is missing here and keeps what this device already has: nothing is overwritten.',
      'Das fügt hinzu, was hier fehlt, und behält, was dieses Gerät schon hat: Nichts wird überschrieben.',
      'Esto añade lo que falta aquí y conserva lo que este dispositivo ya tiene: no se sobrescribe nada.'
    ],
    bkAskCount: ['{a} élément(s) à ajouter, {k} déjà ici.', '{a} item(s) to add, {k} already here.',
      '{a} Element(e) hinzuzufügen, {k} schon hier.', '{a} elemento(s) por añadir, {k} ya aquí.'
    ],
    // une conséquence que le pilote lit AVANT d'accepter : les documents du cadre que le fichier porte partent au dépôt à la prochaine synchronisation (le nombre est un plafond : ceux que l'appareil a déjà ne repartent pas)
    bkAskRepo: ['Jusqu’à {d} document(s) à renvoyer au dépôt de données à la prochaine synchronisation.',
      'Up to {d} document(s) will be sent to the data repository at the next synchronisation.',
      'Bis zu {d} Dokument(e) zum Senden an das Daten-Repository bei der nächsten Synchronisierung.',
      'Hasta {d} documento(s) se enviará(n) al repositorio de datos en la próxima sincronización.'
    ],
    bkGo: ['Reprendre', 'Restore', 'Übernehmen', 'Recuperar'],
    bkAskOld: ['Ce fichier est une ancienne sauvegarde : seuls les documents du cadre sont repris.',
      'This file is an old backup: only the documents of the frame are taken.',
      'Diese Datei ist eine alte Sicherung: Nur die Dokumente des Rahmens werden übernommen.',
      'Este fichero es una copia antigua: solo se recuperan los documentos del marco.'
    ],
    bkTaken: ['{n} élément(s) ajouté(s).', '{n} item(s) added.', '{n} Element(e) hinzugefügt.', '{n} elemento(s) añadido(s).'],
    bkTakenNone: ['Rien à ajouter : tout est déjà ici.', 'Nothing to add: everything is already here.',
      'Nichts hinzuzufügen: Alles ist schon hier.', 'Nada que añadir: todo está ya aquí.'
    ],
    bkTakenFailed: ['{n} élément(s) n’ont pas pu être écrits : le navigateur manque de place.',
      '{n} item(s) could not be written: the browser is out of room.',
      '{n} Element(e) konnten nicht geschrieben werden: Dem Browser fehlt der Platz.',
      '{n} elemento(s) no se pudieron escribir: al navegador le falta espacio.'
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
  const counts = (say, missions, drafts) => [missions > 0 ? say(T.bkMis, {
    n: missions
  }) : '', drafts > 0 ? say(T.bkDra, {
    n: drafts
  }) : ''].filter(Boolean).join(', ');

  /** Les lignes d'état de la carte (SPEC § 9), en encre ordinaire : jamais sauvegardé, ou la dernière sauvegarde (date de la langue, nombres de CE navigateur) et ce qui a changé depuis. */
  function statusHtml(env) {
    const {
      c,
      prefs
    } = env,
    say = window.SogSettingsKit.agreeT(c.t),
      last = prefs?.lastBackup;

    if (!last || typeof last.at !== 'string') return `<div data-backup-status><p data-backup-last>${esc(c.t(T.bkNever))}</p></div>`;
    // PAS de ligne « depuis » (l'ergonome, 30 déc.) : le compteur n'est écrit que par les anciennes pages, « Rien de nouveau depuis » serait faux pour un pilote qui écrit en V3 ; elle reviendra en comptant les vrais changements de la V3
    const n = Number.isInteger(last.missions) && last.missions >= 0 ? last.missions : 0,
      m = Number.isInteger(last.drafts) && last.drafts >= 0 ? last.drafts : 0;

    // les missions étaient HORS du fichier (`missions: null`) : jamais « 0 missions » à leur place
    return `<div data-backup-status><p data-backup-last>${esc(say(T.bkLast, {
      w: [window.FrameDayText.moment(last.at, c.t), counts(say, last.missions === null ? 0 : n, m)].filter(Boolean).join(' · ')
    }) + (last.missions === null ? ` ${c.t(T.bkMissionsOut)}` : ''))}</p></div>`;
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
    const built = await B.build({
      storage: window.localStorage,
      frame: JSON.parse(dump.text),
      release: c.version?.()?.version || '',
      originClass: reset.originClass(),
      hostName: location.hostname
    });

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
    const work = B.workCounts(built.file.local),
      out = await B.missionsOut(built.file.local, window.localStorage),
      prefs = (await c.own.get('device/settings.json')) || {};

    await c.own.put('device/settings.json', {
      ...prefs,
      lastBackup: {
        at: built.file.createdAt,
        missions: out ? null : work.missions,
        drafts: work.drafts
      },
      updated_at: now()
    });
    try {
      window.localStorage.setItem('defaLocalStore:pending', '0'); // le seul compteur : remis à zéro par une sauvegarde réussie
    } catch {
      /* le navigateur refuse : la ligne dira que des modifications ont eu lieu depuis */
    }
    const withheld = (built.dropped.secret || 0) + (built.dropped.place || 0) + (built.dropped.unreadable || 0);

    c.notify(say(T.bkSaved, {
      w: [counts(say, out ? 0 : work.missions, work.drafts), bytes(built.counts.bytes, c.t, c.lang)].filter(Boolean).join(', ')
    }) + (withheld ? ` ${say(T.bkWithheld, { x: withheld })}` : ''), 'ok');
    if (out) c.notify(c.t(T.bkMissionsOut), 'warn'); // une sauvegarde qui ne tient pas les missions ne se tait jamais
    return again();
  }

  /** Combien de documents du cadre le fichier porte et qui repartiront au dépôt (hors `device/`, jamais envoyé ; hors cache et référence, locaux) : les documents, puis les écritures en attente (hors suppressions). */
  const toRepository = frame => (Array.isArray(frame?.docs) ? frame.docs : []).filter(d => typeof d?.path === 'string' && !d.path
      .startsWith('device/') && d.policy !== 'cache' && d.policy !== 'reference').length +
    (Array.isArray(frame?.pending) ? frame.pending : []).filter(p => typeof p?.path === 'string' && !p.path.startsWith('device/') && p
      .text !== null && p.text !== undefined).length;

  const REFUSALS = {
    hash: 'bkHash',
    newer: 'bkNewer'
  };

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
    const added = Object.keys(r.plan.add).length,
      lines = [say(T.bkAsk, {
        d: r.at ? window.FrameDayText.date(r.at, c.t) : '?'
      }), say(T.bkAskWhat)];

    if (r.legacy) lines.push(say(T.bkAskOld));
    else lines.push(say(T.bkAskCount, {
      a: added,
      k: r.plan.kept.length
    }));
    const repo = toRepository(r.frame);

    if (repo) lines.push(say(T.bkAskRepo, {
      d: repo
    }));
    if (!await c.ask(lines, {
        ok: c.t(T.bkGo)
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
    const f = got.frame,
      parts = [];

    if (f) parts.push(say(T.imported, {
      a: f.added,
      u: f.updated,
      k: f.kept,
      c: f.conflicts
    }));
    if (got.keys.added) parts.push(say(T.bkTaken, {
      n: got.keys.added
    }));
    else if (!f) parts.push(c.t(T.bkTakenNone));
    if (got.keys.failed) parts.push(say(T.bkTakenFailed, {
      n: got.keys.failed
    }));
    if (f?.skipped > 0) parts.push(say(T.skipped, {
      n: f.skipped
    }));
    c.notify(parts.filter(Boolean).join(' '), got.keys.failed ? 'warn' : 'ok', {
      action: {
        label: c.t(T.bkReload),
        run: () => location.reload()
      }
    });
    return again();
  }

  (window.SogSettingsParts ||= {}).backup = {
    statusHtml,
    save,
    restore,
    pending
  };
})();
