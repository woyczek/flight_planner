(() => {
  'use strict';
  // V3 — Réglages, accès et transport (frame/settings/SPEC.md § 3.6, 3.7) : la carte Accès d'un appareil sans lanceur
  // (dépôt GitHub, branche, jeton jamais réaffiché ; tester ; couper l'accès) et la carte Synchronisation (dernière réussite,
  // écritures en attente, réseau, dernière erreur ; « Synchroniser maintenant »), vivante par FD.onStatus.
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
  // textes de ce fichier, ajoutés aux textes communs des Réglages (window.SogSettingsT)
  Object.assign(T, {
    // accès
    repo: ['Dépôt (compte/dépôt GitHub, ou adresse d’un projet GitLab)',
      'Repository (GitHub account/repository, or the address of a GitLab project)',
      'Repository (GitHub-Konto/Repository oder Adresse eines GitLab-Projekts)',
      'Repositorio (cuenta/repositorio de GitHub, o dirección de un proyecto GitLab)'
    ],
    // fournisseur GitLab (configuration reçue ou accès de l'appareil) : champ du dépôt et aide du jeton
    repoGl: ['Adresse du projet GitLab', 'GitLab project address', 'Adresse des GitLab-Projekts', 'Dirección del proyecto GitLab'],
    expires: ['Ce jeton expire le (facultatif)', 'This token expires on (optional)', 'Dieses Token läuft ab am (optional)',
      'Este token caduca el (opcional)'
    ],
    expiresNever: ['Ce jeton n’expire pas', 'This token does not expire', 'Dieses Token läuft nicht ab', 'Este token no caduca'],
    expiresHint: [
      'GitHub ne donne pas la date d’expiration à une page : si vous la saisissez, elle est gardée sur cet appareil seulement (jamais dans le dépôt) et vous êtes prévenu {n} jours avant, comme avec GitLab.',
      'GitHub does not give a page the expiry date: if you enter it, it is kept on this device only (never in the repository) and you are warned {n} days before, as with GitLab.',
      'GitHub gibt einer Seite das Ablaufdatum nicht: Wenn Sie es eingeben, bleibt es nur auf diesem Gerät (nie im Repository) und Sie werden {n} Tage vorher gewarnt, wie bei GitLab.',
      'GitHub no da la fecha de caducidad a una página: si la introduce, se guarda solo en este dispositivo (nunca en el repositorio) y se le avisa {n} días antes, como con GitLab.'
    ],
    expiresSaved: ['Date d’expiration gardée sur cet appareil.', 'Expiry date kept on this device.',
      'Ablaufdatum auf diesem Gerät gespeichert.', 'Fecha de caducidad guardada en este dispositivo.'
    ],
    tokenHintGl: [
      'GitLab : collez l’adresse du projet et le jeton d’accès de projet que l’administrateur vous a donné (rôle Developer, portée api) ; il n’est envoyé qu’à cette instance. Gardé sur cet appareil seulement, jamais réaffiché ; ne le collez dans aucun message.',
      'GitLab: paste the project’s address and the project access token the administrator gave you (Developer role, api scope); it is sent to that instance only. Kept on this device only, never shown again; never paste it in a message.',
      'GitLab: Adresse des Projekts und das Projektzugangstoken einfügen, das der Administrator Ihnen gegeben hat (Rolle Developer, Umfang api); es wird nur an diese Instanz gesendet. Nur auf diesem Gerät gespeichert, nie wieder angezeigt; in keine Nachricht einfügen.',
      'GitLab: pegue la dirección del proyecto y el token de acceso de proyecto que le dio el administrador (rol Developer, alcance api); solo se envía a esa instancia. Guardado solo en este dispositivo, nunca se vuelve a mostrar; no lo pegue en ningún mensaje.'
    ],
    branch: ['Branche', 'Branch', 'Zweig', 'Rama'],
    token: ['Jeton', 'Token', 'Token',
      'Token'
    ], // pas « personnel » : chez GitLab, c'est souvent le jeton de projet que l'administrateur donne (SOG-0926)
    tokenSet: ['Jeton enregistré sur cet appareil (jamais réaffiché). Pour le remplacer, collez le nouveau ci-dessus.',
      'Token saved on this device (never shown again). To replace it, paste the new one above.',
      'Token auf diesem Gerät gespeichert (nie wieder angezeigt). Zum Ersetzen fügen Sie oben das neue ein.',
      'Token guardado en este dispositivo (nunca se vuelve a mostrar). Para sustituirlo, pegue el nuevo arriba.'
    ],
    tokenHint: [
      'GitHub : jeton personnel « classique » avec la case « repo » pour le dépôt d’un utilisateur, à grain fin (ce seul dépôt, « Contents » en lecture et écriture) pour celui d’une organisation ; un an au plus. GitLab (gitlab.com, framagit…) : collez l’adresse du projet et le jeton d’accès de projet que l’administrateur vous a donné, il n’est envoyé qu’à cette instance. Gardé sur cet appareil seulement, jamais réaffiché ; ne le collez dans aucun message.',
      'GitHub: a “classic” personal token with the “repo” box for a user’s repository, fine-grained (this repository only, “Contents” read and write) for an organisation’s; one year at most. GitLab (gitlab.com, framagit…): paste the project’s address and the project access token the administrator gave you, it is sent to that instance only. Kept on this device only, never shown again; never paste it in a message.',
      'GitHub: persönliches Token „klassisch“ mit dem Kästchen „repo“ für das Repository eines Benutzers, feingranular (nur dieses Repository, „Contents“ lesen und schreiben) für das einer Organisation; höchstens ein Jahr. GitLab (gitlab.com, framagit…): Adresse des Projekts und das Projektzugangstoken einfügen, das der Administrator Ihnen gegeben hat; es wird nur an diese Instanz gesendet. Nur auf diesem Gerät gespeichert, nie wieder angezeigt; in keine Nachricht einfügen.',
      'GitHub: token personal «clásico» con la casilla «repo» para el repositorio de un usuario, de grano fino (solo este repositorio, «Contents» lectura y escritura) para el de una organización; un año como máximo. GitLab (gitlab.com, framagit…): pegue la dirección del proyecto y el token de acceso de proyecto que le dio el administrador; solo se envía a esa instancia. Guardado solo en este dispositivo, nunca se vuelve a mostrar; no lo pegue en ningún mensaje.'
    ],
    testOk: ['Dépôt joignable, branche {b} trouvée.', 'Repository reachable, branch {b} found.',
      'Repository erreichbar, Zweig {b} gefunden.',
      'Repositorio accesible, rama {b} encontrada.'
    ],
    newTarget: ['Nouvel hôte ou nouveau dépôt : {h} — collez le jeton pour celui-ci (l’ancien jeton n’y est jamais envoyé).',
      'New host or new repository: {h} — paste the token for it (the previous token is never sent there).',
      'Neuer Host oder neues Repository: {h} — fügen Sie das Token dafür ein (das bisherige Token wird nie dorthin gesendet).',
      'Nuevo alojamiento o nuevo repositorio: {h} — pegue el token para este (el token anterior nunca se envía allí).'
    ],
    needRepo: ['Dépôt et jeton nécessaires.', 'Repository and token needed.', 'Repository und Token nötig.',
      'Repositorio y token necesarios.'
    ],
    cut: ['Couper l’accès', 'Cut access', 'Zugang trennen', 'Cortar el acceso'],
    cutAsk: [
      'Couper l’accès ? Le jeton est effacé de cet appareil ; vos écritures en attente restent ici et partiront quand l’accès sera de nouveau réglé. Téléphone perdu ou volé : supprimez aussi le jeton chez l’hébergeur du dépôt (github.com, gitlab.com…).',
      'Cut access? The token is erased from this device; your pending writes stay here and will leave once access is set again. Lost or stolen phone: also delete the token at the repository’s host (github.com, gitlab.com…).',
      'Zugang trennen? Das Token wird von diesem Gerät gelöscht; ausstehende Änderungen bleiben hier und gehen hinaus, sobald der Zugang wieder eingestellt ist. Telefon verloren oder gestohlen: das Token auch beim Anbieter des Repositorys löschen (github.com, gitlab.com…).',
      '¿Cortar el acceso? El token se borra de este dispositivo; sus escrituras pendientes se quedan aquí y saldrán cuando el acceso vuelva a configurarse. Teléfono perdido o robado: borre también el token en el alojamiento del repositorio (github.com, gitlab.com…).'
    ],
    cutDone: ['Accès coupé : jeton effacé de cet appareil.', 'Access cut: token erased from this device.',
      'Zugang getrennt: Token von diesem Gerät gelöscht.', 'Acceso cortado: token borrado de este dispositivo.'
    ],
    // synchronisation
    sync: ['Synchronisation', 'Synchronisation', 'Synchronisation', 'Sincronización'],
    syncHint: [
      'Automatique au démarrage, toutes les 10 minutes en ligne et au retour du réseau ; vos écritures partent ensemble, en un envoi.',
      'Automatic at start, every 10 minutes online and when the network comes back; your writes leave together, in one sending.',
      'Automatisch beim Start, alle 10 Minuten online und bei Rückkehr des Netzes; Ihre Änderungen gehen zusammen, in einem Versand.',
      'Automática al inicio, cada 10 minutos en línea y al volver la red; sus escrituras salen juntas, en un envío.'
    ],
    never: ['jamais', 'never', 'nie', 'nunca'],
    // écritures en attente (sync_summary.js) : ✕ pour une suppression, « … et n de plus »
    queueDel: ['suppression', 'deletion', 'Löschung', 'eliminación'],
    queueMore: ['… et {n} de plus', '… and {n} more', '… und {n} weitere', '… y {n} más'],
    lastError: ['Dernière erreur', 'Last error', 'Letzter Fehler', 'Último error'],
    network: ['Réseau', 'Network', 'Netz', 'Red'],
    online: ['en ligne', 'online', 'online', 'en línea'],
    offline: ['hors ligne', 'offline', 'offline', 'sin conexión'],
    // SOG-0879 : l'accès est TOUJOURS enregistré, mais « Enregistrer » ne se tait plus sur un dépôt qui ne répond pas ni sur un jeton qui lit sans écrire
    saveOffline: [
      'Accès enregistré, mais le dépôt n’a pas été joint : hors ligne, ou adresse injoignable. Essayez « Tester » au retour du réseau.',
      'Access saved, but the repository was not reached: offline, or an unreachable address. Try “Test” when the network is back.',
      'Zugang gespeichert, aber das Repository wurde nicht erreicht: offline oder Adresse nicht erreichbar. Versuchen Sie „Testen“, sobald das Netz wieder da ist.',
      'Acceso guardado, pero no se pudo contactar con el repositorio: sin conexión, o dirección inaccesible. Pruebe «Probar» cuando vuelva la red.'
    ],
    saveNoAnswer: ['Accès enregistré, mais le dépôt ne répond pas : {m}. Vérifiez l’adresse, la branche et le jeton avec « Tester ».',
      'Access saved, but the repository does not answer: {m}. Check the address, the branch and the token with “Test”.',
      'Zugang gespeichert, aber das Repository antwortet nicht: {m}. Prüfen Sie Adresse, Zweig und Token mit „Testen“.',
      'Acceso guardado, pero el repositorio no responde: {m}. Compruebe la dirección, la rama y el token con «Probar».'
    ],
    saveReadOnly: [
      'Accès enregistré : ce jeton lit, il n’écrit pas. Pour envoyer vos écritures, il faut un jeton avec écriture{w}.',
      'Access saved: this token reads, it does not write. To send your writes, a token with write access is needed{w}.',
      'Zugang gespeichert: Dieses Token liest, es schreibt nicht. Zum Senden Ihrer Änderungen braucht es ein Token mit Schreibrecht{w}.',
      'Acceso guardado: este token lee, no escribe. Para enviar sus escrituras hace falta un token con escritura{w}.'
    ],
    // la fin de la phrase suit le transport, avec les mots de l'aide déjà à l'écran (SOG-0879, ergonome) ; un transport sans précision connue : rien
    writeGithub: [' (« Contents » en lecture et écriture)', ' (“Contents” read and write)', ' („Contents“ lesen und schreiben)',
      ' («Contents» lectura y escritura)'
    ],
    writeGitlab: [' (rôle Developer, portée api)', ' (Developer role, api scope)', ' (Rolle Developer, Umfang api)',
      ' (rol Developer, alcance api)'
    ],
    syncNow: ['Synchroniser maintenant', 'Synchronise now', 'Jetzt synchronisieren', 'Sincronizar ahora'],
    // ce que la garde de publication tient sur ce poste, dit AVANT le geste (A1d) : un état, en encre ordinaire ; `{b}` est le libellé du bouton de la carte tel qu'il est à l'écran
    heldOne: ['1 fichier de la base gardé sur ce poste : « {b} » l’envoie.',
      '1 file of the database kept on this workstation: “{b}” sends it.',
      '1 Datei der Datenbasis bleibt auf diesem Rechner: „{b}“ sendet sie.',
      '1 archivo de la base guardado en este puesto: «{b}» lo envía.'
    ],
    heldMany: ['{n} fichiers de la base gardés sur ce poste : « {b} » les envoie.',
      '{n} files of the database kept on this workstation: “{b}” sends them.',
      '{n} Dateien der Datenbasis bleiben auf diesem Rechner: „{b}“ sendet sie.',
      '{n} archivos de la base guardados en este puesto: «{b}» los envía.'
    ],
    guardedLine: ['{c} : gardé sur ce poste (sources réservées à l’usage personnel).',
      '{c}: kept on this workstation (sources reserved for personal use).',
      '{c}: auf diesem Rechner behalten (für den persönlichen Gebrauch reservierte Quellen).',
      '{c}: guardado en este puesto (fuentes reservadas al uso personal).'
    ],
    // l'adresse du dépôt saisie, lue avant toute écriture (SogConfig.normalizeRepo)
    repoIncomplete: [
      'Adresse incomplète : hôte/compte/dépôt (par exemple gitlab.com/groupe/projet ou github.com/compte/dépôt). Rien n’est enregistré.',
      'Incomplete address: host/account/repository (for example gitlab.com/group/project or github.com/account/repository). Nothing is saved.',
      'Unvollständige Adresse: Host/Konto/Repository (zum Beispiel gitlab.com/gruppe/projekt oder github.com/konto/repository). Nichts wird gespeichert.',
      'Dirección incompleta: host/cuenta/repositorio (por ejemplo gitlab.com/grupo/proyecto o github.com/cuenta/repositorio). No se guarda nada.'
    ],
    // un GitLab hors de la table (gitlab.com, framagit.org) : la page sans lanceur ne le contacte pas (CSP), le lanceur ou le relais oui
    repoOtherGitlab: [
      'Cet appareil ne peut contacter que les fournisseurs prévus par la page (gitlab.com, framagit.org) ; un autre GitLab marche par le lanceur ou le relais.',
      'This device can only reach the providers the page allows (gitlab.com, framagit.org); another GitLab works through the launcher or the relay.',
      'Dieses Gerät erreicht nur die von der Seite vorgesehenen Anbieter (gitlab.com, framagit.org); ein anderes GitLab funktioniert über den Starter oder das Relais.',
      'Este dispositivo solo puede contactar con los proveedores previstos por la página (gitlab.com, framagit.org); otro GitLab funciona a través del lanzador o del relé.'
    ],
    conflicts: ['Voir les conflits ({n})', 'See the conflicts ({n})', 'Konflikte ansehen ({n})', 'Ver los conflictos ({n})'],
  });

  /** Le champ facultatif « Ce jeton expire le … » (GitHub seulement, SOG-0277) : une date (AAAA-MM-JJ) ou « n'expire pas », gardés sur l'appareil par frame/lib/token_expiry.js ; rien quand le module n'est pas chargé. */
  function expiresHtml(env) {
    const {
      t
    } = env;
    const TE = window.SogSettingsKit.expiry?.(),
      own = TE?.readCache().own;
    if (!TE) return '';
    return `<div data-expires><label class="f-field">${esc(t(T.expires))}<input data-f="tokenExpires" type="date" value="${esc(own?.declared === 'date' ? own.expiresAt : '')}" autocomplete="off"></label>
        <label class="f-check"><input type="checkbox" data-f="tokenNever" ${own?.declared === 'none' ? 'checked' : ''}><span>${esc(t(T.expiresNever))}</span></label><p class="f-muted">${esc(t(T.expiresHint, { n: TE.SOON_DAYS }))}</p></div>`;
  }
  /** Carte Synchronisation : montrée si un échange est coché ou tant que des écritures attendent (suit l'état). */
  function syncHtml(env) {
    const {
      t,
      exchange,
      st
    } = env;
    // le statut en 3e argument : sans lui, la carte se dessinerait en forme « direct » avant le premier `paint` (I142)
    const lb = window.SogSyncSummary?.labels(env, st.late, st);
    return `<div class="f-card" data-card="sync"${exchange || st.pending || st.late?.remote ? '' : ' hidden'}><h2>${esc(t(T.sync))}</h2><p data-sync-head></p><div data-sync-held></div><p class="f-muted" data-sync-last></p><dl class="f-dl" data-sync></dl><div data-sync-timings-box></div><div data-queue></div><div data-pushed-box></div><p class="f-muted" data-sync-hint>${esc(t(lb ? lb.hint : T.syncHint))}</p>
        <div class="f-row">${lb?.gesture === false ? '' : `<button type="button" class="primary" data-act="sync"${lb?.noTrigram ? ' disabled' : ''}>${esc(t(lb ? lb.btn : T.sendAll))}</button>`}${st.conflicts ? `<a href="#conflicts">${esc(t(T.conflicts, { n: st.conflicts }))}</a>` : ''}</div><p data-sync-need${lb?.noTrigram ? '' : ' hidden'}>${lb?.noTrigram ? `<a href="#settings?card=identity">${esc(t(T.syncNeedTrigram))}</a>` : ''}</p><div data-sync-stopped hidden><p class="f-warn" data-sync-stopped-line></p><div class="f-row"><button type="button" data-act="syncUnsent"></button></div></div></div>`;
  }
  /** Ce que la garde de publication tient sur ce poste (`s.guardedHeld`, le nombre de fichiers ; `s.guarded`, { zone : [sources] }, le pays par `AeroDB.zoneName`) : un état dit AVANT le geste, jamais une note ; rien d'écrit si le texte est le même (SOG-0359). Sans dépôt (forme sans dépôt, sans geste d'envoi) : aucune ligne. */
  function paintHeld(env, s, lb) {
    const box = env.view.querySelector('[data-sync-held]');
    if (!box) return;
    // sans dépôt (forme `nodeposit`) rien ne peut partir : aucune ligne, ni le compte ni les pays (la décision de l'ergonome, 24 déc. 2026)
    if (lb?.gesture === false) {
      if (box.__html) {
        box.innerHTML = '';
        box.__html = '';
      }
      return;
    }
    // l'envoi est ARRÊTÉ par la garde (`guardPass.code === 'guard-unpushed'`, l'état du cadre) : les fichiers de la zone sont déjà commités, « {bouton} les envoie » serait faux ; la ligne d'état et le geste de sortie du cadre
    // (`[data-sync-stopped]`) le disent à ma place, les deux ne se disent jamais ensemble ; au passage suivant (`guard-held`) l'état change et la ligne revient
    if (s?.guardPass?.code === 'guard-unpushed') {
      if (box.__html) {
        box.innerHTML = '';
        box.__html = '';
      }
      return;
    }
    const {
      t,
      c
    } = env,
    n = Number.isFinite(s?.guardedHeld) ? s.guardedHeld : 0,
      lang = t(['fr', 'en', 'de', 'es']), // la langue de l'écran (le même geste que airlineLive)
      aero = c.aerodb?.(),
      zones = Object.keys(s?.guarded || {}).filter(k => Array.isArray(s.guarded[k]) && s.guarded[k].length).sort(),
      lines = [
        ...(n > 0 ? [t(n === 1 ? T.heldOne : T.heldMany, {
          n,
          b: t(lb ? lb.btn : T.sendAll)
        })] : []),
        ...zones.map(z => t(T.guardedLine, {
          c: aero?.zoneName?.(z, lang) || z.toUpperCase()
        }))
      ],
      html = lines.map(l => `<p>${esc(l)}</p>`).join('');
    if (box.__html === html) return;
    box.innerHTML = html;
    box.__html = html;
  }
  /** Synchronisation vivante : chiffres et écritures en attente, redessinés à chaque changement d'état. */
  function live(env) {
    const {
      view,
      c,
      t,
      FD,
      exchange,
      st
    } = env;
    // le fournisseur de l'adresse en cours de frappe, dit sous le champ avant l'enregistrement (ou la raison du refus)
    const repoIn = view.querySelector('[data-card="access"] [data-f="repo"]'),
      repoLine = view.querySelector('[data-card="access"] [data-repo-provider]');
    /** Écrit sous le champ du dépôt ce qui manque ou ce qu'on ne sait pas lire dans la saisie ; rien pour un champ vide ou lisible (le fournisseur est dit par la phrase de tête de la carte, SOG-0926). */
    const paintRepo = () => {
      if (!repoIn || !repoLine) return;
      const v = repoIn.value.trim(),
        n = v ? SogConfig.normalizeRepo(v, env.known || []) : null;
      repoLine.textContent = !n || n.ok ? '' : t(n.error === 'provider' ? T.providerUnknown : T.repoIncomplete);
      repoLine.dataset.state = !n ? '' : n.ok ? n.provider : n.error;
      // un GitLab hors des hôtes publics de la table : averti, jamais refusé (le lanceur ou le relais le joignent)
      const warn = view.querySelector('[data-card="access"] [data-repo-warn]'),
        other = !!n?.ok && n.provider === 'gitlab' && !SogConfig.PROVIDER_TABLE.gitlab.hosts.includes(n.host);
      if (warn) {
        warn.hidden = !other;
        warn.textContent = other ? t(T.repoOtherGitlab) : '';
      }
    };
    repoIn?.addEventListener('change', paintRepo); // à la sortie du champ, jamais à la frappe (K3057)
    paintRepo();
    /** La phrase du refus de la garde (`shelf-failed` : la copie de secours a échoué, rien n'a été envoyé), la MÊME que celle de la note (frame/lib/guard_words.js), lue une fois par langue ; elle reste
     *  dans la ligne « Dernière erreur » tant que le passage de l'état la porte, c'est-à-dire jusqu'au prochain envoi réussi. */
    let shelf = {
      key: '',
      text: ''
    };
    const shelfOf = s => {
      const gw = window.FrameGuardWords;
      if (s.guardPass?.code !== 'shelf-failed' || !gw) return '';
      const key = `${t(['fr', 'en', 'de', 'es'])}|${!!env.L?.lan}`;
      if (shelf.key !== key) {
        shelf = {
          key,
          text: ''
        };
        gw.noteOf(s.guardPass, t, !!env.L?.lan, ROOT).then(n => {
          if (n && shelf.key === key) {
            shelf.text = n.text;
            paintSync(s);
          }
        });
      }
      return shelf.text;
    };
    /** Redessine la carte de synchronisation d'après l'état du transport. */
    const paintSync = s => {
      const dl = view.querySelector('[data-sync]');
      if (!dl) return;
      const lb = window.SogSyncSummary?.labels(env, s.late, s),
        err = s.lastError ? c.errText ? c.errText(s.lastError) : s.lastError : s.exchangeError ? window.SogSyncSummary.exchangeText(s
          .exchangeError, t) : ''; // un échange avec le dépôt qui a échoué se dit tout de suite ici, par sa cause (SOG-0911)
      const html = [
        // sans dépôt (forme `nodeposit`), « Dernier envoi » n'a pas de texte : la ligne n'est pas dessinée (I142)
        ...(lb && t(lb.last) === '' ? [] : [
          [lb ? lb.last : T.lastWrite, s.lastSync ? window.FrameDayText.moment(s.lastSync, t, {
            glue: true
          }) : t(T.never)]
        ]),
        [T.network, t(s.online === false ? T.offline : T.online)],
        ...(shelfOf(s) ? [
          [T.lastError, shelf.text, ' data-sync-shelf']
        ] : []),
        ...(err ? [
          [T.lastError, err]
        ] : [])
      ].map(([k, v, a = '']) => `<dt>${esc(t(k))}</dt><dd${a}>${esc(v)}</dd>`).join('');
      if (dl.__html !== html) { // une écriture dans le DOM n'a lieu que si la valeur change (SOG-0359)
        dl.innerHTML = html;
        dl.__html = html;
      }
      // la tête (un compte par sorte) et les listes repliées des éléments qui attendent : la synthèse (sync_summary.js)
      window.SogSyncSummary?.paint(env, s);
      paintHeld(env, s, lb);
      const gw = window.FrameGuardWords;
      if (gw && shelf.text && gw.said.delete('guard:shelf-failed')) window.SogFrame?.dismissNote?.(
        'guard:shelf-failed'); // la carte dit la phrase : la note qui la redisait (arrivée avant que la carte se dessine) s'en va
    };
    paintSync(st);
    const off = FD.onStatus(s => view.isConnected ? paintSync(s) : off?.());
  }
  /** Actions des cartes Accès (sans lanceur) et Synchronisation. */
  async function run(env, act, b, e) {
    const {
      c,
      t,
      FD,
      gh,
      card,
      val,
      say,
      again
    } = env;
    /** Ce que le jeton GitLab dit de lui (§ 10.36, whoami du transport) en avertissements à lire dans le message de la carte, jamais un refus : un jeton personnel, une expiration absente ou à plus d'un an, des droits en trop ;
     *  vide pour un jeton de projet en règle, pour un autre fournisseur, ou quand la lecture échoue (le test et l'enregistrement disent déjà leurs échecs). */
    const warnings = async (cfg, keep = false) => {
      if (cfg.provider !== 'gitlab') return [];
      try {
        const who = await FD.gitlab(cfg).whoami(),
          K = window.SogSettingsKit;
        await K
          .teReady; // SOG-0277 : l'expiration dans les 30 jours se dit aussi ; la date du jeton ENREGISTRÉ est gardée sur l'appareil (jamais le jeton)
        if (keep) K.recordOwn(who);
        return [...(who.bot === true ? [] : [t(T.tokenPersonal)]), ...K.tokenWarnings(t, who)];
      } catch {
        return [];
      }
    };
    /** GitHub : la date d'expiration DÉCLARÉE (ou « n'expire pas ») du formulaire, gardée sur l'appareil ; GitLab : rien (la date vient du fournisseur) ; un autre fournisseur : la date gardée est oubliée. */
    const keepDeclared = async (r, cfg) => {
      const K = window.SogSettingsKit;
      await K.teReady;
      const TE = K.expiry?.();
      if (!TE) return;
      if (cfg.provider === 'gitlab') return;
      TE.recordDeclared(r.querySelector('[data-f="tokenExpires"]')?.value || '', !!r.querySelector('[data-f="tokenNever"]')
        ?.checked);
    };
    /** SOG-0879 : après l'enregistrement, la phrase de ce qui ne va pas — « '' » si tout va : le dépôt ne répond pas (hors ligne, ou le refus du serveur, 160 signes), ou le jeton lit sans écrire. */
    const probe = async cfg => {
      let tr;
      try {
        tr = FD.github(cfg);
        await tr.head();
      } catch (err) {
        return err?.offline || err?.unreachable ? t(T.saveOffline) : t(T.saveNoAnswer, {
          m: String(err?.message || err).slice(0, 160).replace(/[.\s]+$/,
            '') // le point est dans la phrase, après ce texte tiers
        });
      }
      try {
        if (await tr.canWrite?.() === false) return t(T.saveReadOnly, {
          w: cfg.provider === 'gitlab' ? t(T.writeGitlab) : t(T
            .writeGithub
          ) // GitHub : le fournisseur n'est pas écrit dans la configuration (comme plus haut : tout ce qui n'est pas gitlab)
        });
      } catch {
        return ''; // la lecture du droit échoue seule : rien à dire de plus que ce que « Tester » dira
      }
      return '';
    };
    if (act === 'access' || act === 'test') {
      const r = card('access'),
        // l'adresse saisie, normalisée d'abord : illisible ou sans fournisseur connu, refusée et rien n'est écrit
        n = SogConfig.normalizeRepo(val('repo', r), env.known || []);
      if (!n.ok) return say('access', t(n.error === 'provider' ? T.providerUnknown : T.repoIncomplete));
      // adresse d'un projet : l'instance et son api en viennent ; le jeton enregistré n'est repris que pour la même
      // cible (FD.github.resolve : fournisseur, origine de l'API, projet), jamais vers un nouvel hôte
      const cfg = FD.github.resolve({
        repo: n.value,
        branch: val('branch', r) || 'main',
        token: val('token', r),
        ...(gh?.api && gh.provider !== 'gitlab' ? {
          api: gh.api
        } : {})
      });
      if (!cfg.repo) return say('access', t(T.needRepo));
      if (!cfg.token) {
        r.querySelectorAll('[data-token-box], [data-repo-box], [data-save-row]').forEach(n => n.removeAttribute(
          'hidden')); // le jeton enregistré ne vaut pas pour cette cible : son champ s'ouvre
        r.querySelector('[data-f="token"]')?.focus();
        return say('access', gh ? t(T.newTarget, {
          h: cfg.newTarget
        }) : t(T.needRepo));
      }
      if (act === 'test') {
        say('access', '…', 'ok');
        try {
          await FD.github(cfg).head();
          const warn = await warnings(cfg);
          return say('access', [t(T.testOk, {
            b: cfg.branch
          }), ...warn].join(' '), warn.length ? 'warn' : 'ok');
        } catch (err) {
          return say('access', err?.offline ? t(T.testOffline) : err?.message || String(err), err?.offline ? 'warn' : 'err');
        }
      }
      say('access',
        ''); // la phrase d'un enregistrement d'avant ne reste pas pendant celui-ci (un jeton qui lit, puis un jeton qui écrit)
      const warn = await warnings(
        cfg, true); // dit après l'enregistrement : jamais bloquant (seul avec son dépôt, un jeton personnel est le bon)
      FD.github.save(cfg);
      await keepDeclared(r, cfg);
      await c.reload();
      // la première synchronisation sur le nouveau dépôt, proposée par le bouton de la notification (jamais une fenêtre bloquante)
      c.notify(t(T.saved), 'ok', {
        key: 'access-saved',
        action: {
          label: t(T.syncNow),
          run: () => c.syncNow()
        }
      });
      await again();
      // SOG-0879 : l'enregistrement a eu lieu ; le dépôt répond-il, et ce jeton écrit-il ? Un échec est DIT (la carte et une notification), jamais tu
      const gap = await probe(cfg);
      if (gap) window.SogFrame?.dismissNote?.(
        'access-saved'
      ); // l'alerte dit déjà « Accès enregistré, mais… » (le dépôt ne répond pas, ou le jeton ne fait que lire) : la note « Enregistré » et son « Synchroniser maintenant » sont retirées, elles ne reviennent pas derrière (un geste, une seule note : l'ergonome, 29 déc. 2026)
      if (gap) c.notify(gap, 'warn');
      if (warn.length || gap) say('access', [...warn, gap].filter(Boolean).join(' '), 'warn');
      return;
    }
    if (act === 'cut') {
      if (!await c.ask(t(T.cutAsk))) return;
      await c.cutAccess();
      window.SogSettingsKit.expiry?.()?.clearOwn(); // la date de ce jeton (déclarée ou lue) n'a plus d'objet
      c.notify(t(T.cutDone), 'ok');
      return again();
    }
    if (act === 'sync') return c.syncNow();
    if (act === 'syncUnsent') return window.SogSyncUnsent?.run(env, again);
  }

  // ---- Compagnie (V3_SPECIFICATION § 10.38 étape 1, SOG-0039) : le choix de la compagnie courante parmi celles de data/airline/index.json et « Personnel », et « Ajouter une compagnie ».
  // Chaque fichier lu de data/airline/ est une entrée non fiable (§ 10.36) : codes ^[a-z0-9]{2,8}$, noms par esc(), au plus AIRLINE_MAX compagnies, réseaux par liste fermée, flotte en nombre borné.
  const AIRLINE_CODE = /^[a-z0-9]{2,8}$/,
    AIRLINE_MAX = 20,
    AIRLINE_NETWORKS = ['ivao', 'vatsim', 'offline'],
    PERSO = 'perso',
    INDEX = 'airline/index.json';
  const TA = {
    title: ['Compagnie de cet appareil', 'This device’s airline', 'Fluggesellschaft dieses Geräts', 'Compañía de este dispositivo'],
    ficheFold: ['Genre et familles de missions · {n} sur {m}', 'Kind and mission families · {n} of {m}',
      'Art und Missionsfamilien · {n} von {m}', 'Tipo y familias de misiones · {n} de {m}'
    ],
    moreLine: ['Créer ou rejoindre une compagnie : « Mise en route », en bas.', 'Create or join an airline: “Getting started”, below.',
      'Gesellschaft gründen oder beitreten: „Einrichtung“, unten.', 'Crear o unirse a una compañía: «Puesta en marcha», abajo.'
    ],
    onboardTitle: ['Créer ou rejoindre une compagnie', 'Create or join an airline', 'Gesellschaft gründen oder beitreten',
      'Crear o unirse a una compañía'
    ],
    hint: [
      'La compagnie courante de cet appareil : les missions, le compte rendu et la flotte lisent celle-ci. Le choix est propre à l’appareil.',
      'This device’s current airline: the missions, the report and the fleet read this one. The choice is per device.',
      'Die aktuelle Fluggesellschaft dieses Geräts: Missionen, Bericht und Flotte lesen diese. Die Wahl gilt pro Gerät.',
      'La compañía actual de este dispositivo: las misiones, el informe y la flota leen esta. La elección es por dispositivo.'
    ],
    perso: ['Personnel', 'Personal', 'Persönlich', 'Personal'],
    // un nom avec ses deux formes par langue (fr, en, de, es) : le nombre l'accorde (frame/lib/plural.js), jamais « (s) »
    noun: {
      aircraft: [
        ['aéronef', 'aéronefs'],
        ['aircraft', 'aircraft'],
        ['Luftfahrzeug', 'Luftfahrzeuge'],
        ['aeronave', 'aeronaves']
      ],
      theme: [
        ['famille', 'familles'],
        ['family', 'families'],
        ['Familie', 'Familien'],
        ['familia', 'familias']
      ],
      operator: [
        ['opérateur', 'opérateurs'],
        ['operator', 'operators'],
        ['Betreiber', 'Betreiber'],
        ['operador', 'operadores']
      ]
    },
    unavailable: ['Le choix n’est pas encore disponible dans ce cadre.', 'Choosing is not yet available in this frame.',
      'Die Auswahl ist in diesem Rahmen noch nicht verfügbar.', 'La elección aún no está disponible en este marco.'
    ],
    none: ['Aucune compagnie dans data/airline/index.json : ajoutez-en une.', 'No airline in data/airline/index.json: add one.',
      'Keine Fluggesellschaft in data/airline/index.json: Fügen Sie eine hinzu.',
      'Ninguna compañía en data/airline/index.json: añada una.'
    ],
    add: ['Créer une compagnie', 'Create an airline', 'Fluggesellschaft anlegen', 'Crear una compañía'],
    join: ['Rejoindre une compagnie', 'Join an airline', 'Einer Fluggesellschaft beitreten', 'Unirse a una compañía'],
    jnHint: [
      'Copiez la page « Flotte » du site de la compagnie et collez-la ici : elle est lue sur cet appareil, et ce qu’elle contient vous est montré avant que rien ne soit écrit.',
      'Copy the “Fleet” page of the airline’s website and paste it here: it is read on this device, and what it holds is shown to you before anything is written.',
      'Kopieren Sie die Seite „Flotte“ der Webseite der Gesellschaft und fügen Sie sie hier ein: Sie wird auf diesem Gerät gelesen, und ihr Inhalt wird gezeigt, bevor etwas geschrieben wird.',
      'Copie la página «Flota» del sitio de la compañía y péguela aquí: se lee en este dispositivo y se le muestra lo que contiene antes de escribir nada.'
    ],
    jnPage: ['Collez la page de la flotte', 'Paste the fleet page', 'Seite der Flotte einfügen', 'Pegue la página de la flota'],
    jnClip: ['Lire le presse-papiers', 'Read the clipboard', 'Zwischenablage lesen', 'Leer el portapapeles'],
    jnRead: ['Lire la page', 'Read the page', 'Seite lesen', 'Leer la página'],
    jnGo: ['Rejoindre', 'Join', 'Beitreten', 'Unirse'],
    jnEmpty: ['Collez d’abord la page de la flotte.', 'Paste the fleet page first.', 'Fügen Sie zuerst die Seite der Flotte ein.',
      'Pegue primero la página de la flota.'
    ],
    jnNone: ['Aucun aéronef lu : collez la page « Flotte » du site (le tableau des aéronefs).',
      'No aircraft read: paste the “Fleet” page of the website (the table of aircraft).',
      'Kein Luftfahrzeug gelesen: Fügen Sie die Seite „Flotte“ der Webseite ein (die Tabelle der Luftfahrzeuge).',
      'Ningún avión leído: pegue la página «Flota» del sitio (la tabla de aeronaves).'
    ],
    jnCounts: ['{a} · {b}', '{a} · {b}', '{a} · {b}', '{a} · {b}'],
    jnSite: ['Adresse du site (facultatif, pour la relire plus tard)', 'Website address (optional, to read it again later)',
      'Adresse der Webseite (optional, zum späteren erneuten Lesen)', 'Dirección del sitio (opcional, para releerla más tarde)'
    ],
    jnBadSite: ['Adresse refusée : une adresse https:// de 200 signes au plus.',
      'Address refused: an https:// address of 200 characters at most.',
      'Adresse abgelehnt: eine https://-Adresse mit höchstens 200 Zeichen.',
      'Dirección rechazada: una dirección https:// de 200 caracteres como máximo.'
    ],
    jnTaken: [
      'Cette compagnie est déjà dans la liste : la flotte se met à jour par le collage du site, dans l’écran du site de la compagnie.',
      'This airline is already in the list: its fleet is refreshed by pasting the website, in the airline website screen.',
      'Diese Gesellschaft steht schon in der Liste: ihre Flotte wird durch Einfügen der Webseite aktualisiert, im Bildschirm der Webseite der Gesellschaft.',
      'Esta compañía ya está en la lista: su flota se actualiza pegando el sitio, en la pantalla del sitio de la compañía.'
    ],
    jnMissionsN: ['Registre : {n} mission(s) déjà à ce code.', 'Registry: {n} mission(s) already at this code.',
      'Register: {n} Mission(en) schon mit diesem Code.', 'Registro: {n} misión(es) ya con este código.'
    ],
    jnMissionsNone: ['Aucune mission du registre n’est encore à ce code : Missions permet de changer la compagnie d’une mission.',
      'No mission of the registry is at this code yet: Missions lets you change a mission’s airline.',
      'Noch keine Mission des Registers hat diesen Code: in Missionen lässt sich die Gesellschaft einer Mission ändern.',
      'Ninguna misión del registro tiene aún este código: en Misiones puede cambiar la compañía de una misión.'
    ],
    jnMissions: ['Les missions préparées de cette compagnie sont dans Missions, une fois la compagnie choisie.',
      'This airline’s prepared missions are in Missions, once the airline is chosen.',
      'Die vorbereiteten Missionen dieser Gesellschaft stehen unter Missionen, sobald die Gesellschaft gewählt ist.',
      'Las misiones preparadas de esta compañía están en Misiones, una vez elegida la compañía.'
    ],
    name: ['Nom', 'Name', 'Name', 'Nombre'],
    code: ['Code (2 à 8 lettres ou chiffres)', 'Code (2 to 8 letters or digits)', 'Code (2 bis 8 Buchstaben oder Ziffern)',
      'Código (2 a 8 letras o cifras)'
    ],
    networks: ['Réseaux', 'Networks', 'Netzwerke', 'Redes'],
    net: {
      ivao: ['IVAO', 'IVAO', 'IVAO', 'IVAO'],
      vatsim: ['VATSIM', 'VATSIM', 'VATSIM', 'VATSIM'],
      offline: ['hors ligne', 'off-line', 'offline', 'sin conexión']
    },
    save: ['Créer la compagnie', 'Create the airline', 'Fluggesellschaft anlegen', 'Crear la compañía'],
    steps: {
      identity: ['Identité', 'Identity', 'Identität', 'Identidad'],
      themes: ['Familles de vols', 'Flight families', 'Flugfamilien', 'Familias de vuelos'],
      fleet: ['Flotte', 'Fleet', 'Flotte', 'Flota'],
      summary: ['Résumé', 'Summary', 'Zusammenfassung', 'Resumen']
    },
    wzFleetTitle: ['Flotte · {x}', 'Fleet · {x}', 'Flotte · {x}', 'Flota · {x}'],
    wzFleetHint: [
      'Choisissez un type dans la base des fiches, puis tapez l’immatriculation. Vous pouvez aussi ajouter les aéronefs plus tard, depuis Aéronefs.',
      'Choose a type in the sheets base, then type the registration. You can also add the aircraft later, from Aircraft.',
      'Wählen Sie einen Typ in der Datenblatt-Basis, dann tippen Sie das Kennzeichen. Sie können die Luftfahrzeuge auch später unter Luftfahrzeuge hinzufügen.',
      'Elija un tipo en la base de fichas y escriba la matrícula. También puede añadir las aeronaves más tarde, desde Aeronaves.'
    ],
    wzSheetQ: ['Type ou nom d’aéronef', 'Aircraft type or name', 'Typ oder Name des Luftfahrzeugs', 'Tipo o nombre de aeronave'],
    wzReg: ['Immatriculation', 'Registration', 'Kennzeichen', 'Matrícula'],
    wzRegAdd: ['Ajouter l’aéronef', 'Add the aircraft', 'Luftfahrzeug hinzufügen', 'Añadir la aeronave'],
    wzLater: ['Plus tard', 'Later', 'Später', 'Más tarde'],
    wzNoSheets: ['Aucune fiche d’aéronef lue : ajoutez les aéronefs plus tard.', 'No aircraft sheet read: add the aircraft later.',
      'Kein Datenblatt gelesen: Luftfahrzeuge später hinzufügen.', 'Ninguna ficha leída: añada las aeronaves más tarde.'
    ],
    wzNoHit: ['Aucune fiche ne correspond.', 'No sheet matches.', 'Kein Datenblatt passt.', 'Ninguna ficha coincide.'],
    wzPickFirst: ['Choisissez d’abord un type dans la liste.', 'Choose a type in the list first.',
      'Wählen Sie zuerst einen Typ aus der Liste.',
      'Elija primero un tipo de la lista.'
    ],
    wzRegBad: ['Immatriculation refusée : 2 à 10 lettres, chiffres ou tirets.',
      'Registration refused: 2 to 10 letters, digits or dashes.',
      'Kennzeichen abgelehnt: 2 bis 10 Buchstaben, Ziffern oder Bindestriche.',
      'Matrícula rechazada: 2 a 10 letras, cifras o guiones.'
    ],
    wzRegDup: ['Cette immatriculation est déjà dans la liste.', 'This registration is already in the list.',
      'Dieses Kennzeichen steht schon in der Liste.', 'Esta matrícula ya está en la lista.'
    ],
    wzThemeHint: [
      'Celles du genre sont cochées d’avance : décochez ce que vous ne volez pas.',
      'The kind’s own are ticked in advance: untick what you do not fly.',
      'Die der Art sind vorab angekreuzt: entfernen Sie, was Sie nicht fliegen.',
      'Las del tipo vienen marcadas: desmarque lo que no vuela.'
    ],
    next: ['Suivant', 'Next', 'Weiter', 'Siguiente'],
    back: ['Retour', 'Back', 'Zurück', 'Atrás'],
    resume: ['Reprendre', 'Resume', 'Fortsetzen', 'Reanudar'],
    fly: ['Voler pour cette compagnie', 'Fly for this airline', 'Für diese Gesellschaft fliegen', 'Volar para esta compañía'],
    stay: ['Rester ici', 'Stay here', 'Hier bleiben', 'Quedarme aquí'],
    noKind: ['Choisissez un genre.', 'Choose a kind.', 'Wählen Sie eine Art.', 'Elija un tipo.'],
    dirExists: [
      'Un dossier existe déjà pour ce code mais la compagnie n’est pas dans la liste : « Reprendre cette compagnie » la remet dans la liste (rien d’autre n’est écrit), ou choisissez un autre code.',
      'A folder already exists for this code but the airline is not in the list: “Take this airline back” puts it back in the list (nothing else is written), or choose another code.',
      'Für diesen Code gibt es schon einen Ordner, aber die Gesellschaft steht nicht in der Liste: „Diese Gesellschaft übernehmen“ setzt sie zurück in die Liste (sonst wird nichts geschrieben), oder wählen Sie einen anderen Code.',
      'Ya existe una carpeta para este código pero la compañía no está en la lista: «Recuperar esta compañía» la vuelve a poner en la lista (no se escribe nada más), o elija otro código.'
    ],
    adopt: ['Reprendre cette compagnie', 'Take this airline back', 'Diese Gesellschaft übernehmen', 'Recuperar esta compañía'],
    adopted: ['Compagnie reprise : {n}.', 'Airline taken back: {n}.', 'Gesellschaft übernommen: {n}.', 'Compañía recuperada: {n}.'],
    part: {
      settings: ['les réglages', 'the settings', 'die Einstellungen', 'los ajustes'],
      themes: ['les familles', 'the families', 'die Familien', 'las familias'],
      fleet: ['la flotte', 'the fleet', 'die Flotte', 'la flota'],
      index: ['l’inscription dans la liste', 'the entry in the list', 'der Eintrag in der Liste', 'la inscripción en la lista']
    },
    partial: [
      'Création interrompue. Déjà écrit : {done}. Il reste : {todo}. « Reprendre » finit sans rien écraser.',
      'Creation interrupted. Already written: {done}. Left: {todo}. “Resume” finishes without overwriting anything.',
      'Anlegen unterbrochen. Bereits geschrieben: {done}. Offen: {todo}. „Fortsetzen“ beendet es, ohne etwas zu überschreiben.',
      'Creación interrumpida. Ya escrito: {done}. Falta: {todo}. «Reanudar» termina sin sobrescribir nada.'
    ],
    badName: ['Donnez un nom (60 caractères au plus).', 'Give a name (60 characters at most).',
      'Geben Sie einen Namen an (höchstens 60 Zeichen).', 'Indique un nombre (60 caracteres como máximo).'
    ],
    badCode: ['Code refusé : 2 à 8 lettres minuscules ou chiffres.', 'Code refused: 2 to 8 lower-case letters or digits.',
      'Code abgelehnt: 2 bis 8 Kleinbuchstaben oder Ziffern.', 'Código rechazado: 2 a 8 letras minúsculas o cifras.'
    ],
    taken: ['Ce code est déjà pris.', 'This code is already taken.', 'Dieser Code ist schon vergeben.', 'Este código ya está en uso.'],
    full: ['Vingt compagnies au plus.', 'Twenty airlines at most.', 'Höchstens zwanzig Fluggesellschaften.',
      'Veinte compañías como máximo.'
    ],
    // le genre de la compagnie et ses catégories de missions (SOG-0041, § 10.38)
    kindLabel: ['Genre', 'Kind', 'Art', 'Tipo'],
    kindHelp: {
      va: [
        'Une compagnie commerciale : la famille Commercial (fret, passagers, rapatriement à vide, VIP, entraînement, transit, essais en vol).',
        'A commercial airline: the Commercial family (cargo, passengers, empty leg, VIP, training, transit, test flights).',
        'Eine kommerzielle Gesellschaft: die Familie Kommerziell (Fracht, Passagiere, Leerflug, VIP, Training, Transit, Testflüge).',
        'Una compañía comercial: la familia Comercial (carga, pasajeros, vuelo en vacío, VIP, entrenamiento, tránsito, vuelos de prueba).'
      ],
      sog: ['Une escadrille SO : ses missions préparées, les seize familles militaires.',
        'An SO squadron: its prepared missions, the sixteen military families.',
        'Eine SO-Staffel: ihre vorbereiteten Missionen, die sechzehn militärischen Familien.',
        'Un escuadrón SO: sus misiones preparadas, las dieciséis familias militares.'
      ]
    },
    kindUnset: ['Choisissez le genre : les familles cochées d’avance en dépendent.',
      'Choose the kind: the families ticked in advance depend on it.',
      'Wählen Sie die Art: die vorab angekreuzten Familien hängen davon ab.',
      'Elija el tipo: las familias marcadas de antemano dependen de él.'
    ],
    persoNote: ['Personnel : vos vols hors compagnie, avec toutes les familles ; rien à régler ici.',
      'Personal: your flights outside any airline, with every family; nothing to set here.',
      'Persönlich: Ihre Flüge ohne Gesellschaft, mit allen Familien; hier ist nichts einzustellen.',
      'Personal: sus vuelos fuera de toda compañía, con todas las familias; nada que ajustar aquí.'
    ],
    ficheTitle: ['Compagnie choisie : {n}', 'Chosen airline: {n}', 'Gewählte Gesellschaft: {n}', 'Compañía elegida: {n}'],
    kindSaved: ['Genre enregistré.', 'Kind saved.', 'Art gespeichert.', 'Tipo guardado.'],
    // les thèmes de missions de la compagnie (SOG-0202 T3, V3_SPECIFICATION § 10.48) : cochés d'avance par le genre, écrits seulement quand on coche autrement
    themeSummary: ['Familles de missions ({n} sur {m})', 'Mission families ({n} of {m})', 'Missionsfamilien ({n} von {m})',
      'Familias de misiones ({n} de {m})'
    ],
    themeHint: ['Les familles que cette compagnie vole : ses missions et le compte rendu ne proposent que celles-là.',
      'The families this airline flies: its missions and the report offer only these.',
      'Die Familien, die diese Gesellschaft fliegt: ihre Missionen und der Bericht bieten nur diese an.',
      'Las familias que vuela esta compañía: sus misiones y el informe solo ofrecen estas.'
    ],
    themeOne: ['Gardez au moins une famille.', 'Keep at least one family.', 'Behalten Sie mindestens eine Familie.',
      'Conserve al menos una familia.'
    ],
    themeAdd: ['Ajouter une famille', 'Add a family', 'Familie hinzufügen', 'Añadir una familia'],
    themeShort: ['Sigle (2 à 8 lettres ou chiffres)', 'Acronym (2 to 8 letters or digits)', 'Kürzel (2 bis 8 Buchstaben oder Ziffern)',
      'Sigla (2 a 8 letras o cifras)'
    ],
    themeName: ['Nom de la famille', 'Family name', 'Name der Familie', 'Nombre de la familia'],
    seriesAdd: ['Ajouter une série', 'Add a series', 'Serie hinzufügen', 'Añadir una serie'],
    seriesName: ['Nom de la série', 'Series name', 'Name der Serie', 'Nombre de la serie'],
    seriesOf: ['Famille de la série', 'Family of the series', 'Familie der Serie', 'Familia de la serie'],
    themeBad: ['Refusé : un sigle de 2 à 8 lettres ou chiffres (une lettre d’abord) et un nom de 1 à 40 caractères.',
      'Refused: an acronym of 2 to 8 letters or digits (a letter first) and a name of 1 to 40 characters.',
      'Abgelehnt: ein Kürzel aus 2 bis 8 Buchstaben oder Ziffern (zuerst ein Buchstabe) und ein Name von 1 bis 40 Zeichen.',
      'Rechazado: una sigla de 2 a 8 letras o cifras (primero una letra) y un nombre de 1 a 40 caracteres.'
    ],
    themeDup: ['Ce sigle est déjà pris par une famille.', 'This acronym is already taken by a family.',
      'Dieses Kürzel ist schon von einer Familie belegt.', 'Esa sigla ya la usa una familia.'
    ],
    // la lettre qui numérote les comptes rendus d'une famille ajoutée (SOG-0202, l'utilisateur : « oui, avec anti recouvrement »)
    themeLetter: ['Lettre des comptes rendus', 'Letter of the reports', 'Buchstabe der Berichte', 'Letra de los informes'],
    themeLetterOf: ['lettre {l}', 'letter {l}', 'Buchstabe {l}', 'letra {l}'],
    themeLetterSet: ['Fixer la lettre', 'Set the letter', 'Buchstabe festlegen', 'Fijar la letra'],
    themeLetterBad: ['Refusé : une seule lettre, de A à Z.', 'Refused: a single letter, A to Z.',
      'Abgelehnt: ein einzelner Buchstabe, A bis Z.',
      'Rechazado: una sola letra, de la A a la Z.'
    ],
    themeLetterTaken: ['La lettre {l} est déjà prise (une famille de la table, M, D, X ou une autre famille ajoutée). Libres : {free}.',
      'The letter {l} is already taken (a family of the table, M, D, X or another added family). Free: {free}.',
      'Der Buchstabe {l} ist schon belegt (eine Familie der Tabelle, M, D, X oder eine andere hinzugefügte Familie). Frei: {free}.',
      'La letra {l} ya está tomada (una familia de la tabla, M, D, X u otra familia añadida). Libres: {free}.'
    ],
    themeLetterNone: ['Plus aucune lettre libre : supprimez d’abord une famille ajoutée.',
      'No free letter left: remove an added family first.',
      'Kein Buchstabe mehr frei: entfernen Sie zuerst eine hinzugefügte Familie.',
      'No queda ninguna letra libre: elimine antes una familia añadida.'
    ],
    themeFull: ['Huit familles ajoutées au plus.', 'Eight added families at most.', 'Höchstens acht hinzugefügte Familien.',
      'Ocho familias añadidas como máximo.'
    ],
    seriesBad: ['Refusé : un nom de 1 à 40 caractères (lettres, chiffres, espace, . / ( ) -).',
      'Refused: a name of 1 to 40 characters (letters, digits, space, . / ( ) -).',
      'Abgelehnt: ein Name von 1 bis 40 Zeichen (Buchstaben, Ziffern, Leerzeichen, . / ( ) -).',
      'Rechazado: un nombre de 1 a 40 caracteres (letras, cifras, espacio, . / ( ) -).'
    ],
    seriesDup: ['Cette série existe déjà dans cette famille.', 'This series already exists in this family.',
      'Diese Serie gibt es in dieser Familie schon.', 'Esa serie ya existe en esta familia.'
    ],
    seriesFull: ['Vingt séries ajoutées au plus par famille.', 'Twenty added series at most per family.',
      'Höchstens zwanzig hinzugefügte Serien je Familie.', 'Veinte series añadidas como máximo por familia.'
    ],
    themeSaved: ['Familles enregistrées.', 'Families saved.', 'Familien gespeichert.', 'Familias guardadas.'],
    del: ['Retirer', 'Remove', 'Entfernen', 'Quitar'],
    added: ['Compagnie ajoutée : {n}.', 'Airline added: {n}.', 'Fluggesellschaft hinzugefügt: {n}.', 'Compañía añadida: {n}.'],
    failed: ['Écriture impossible.', 'Could not write.', 'Schreiben nicht möglich.', 'No se pudo escribir.'],
    // la migration de la compagnie unique d'aujourd'hui vers son dossier (verbe airline/migrate du lanceur)
    migHint: [
      'Votre compagnie est encore à la racine de data/airline/ : le lanceur peut la ranger dans son propre dossier. Il montre d’abord ce qu’il ferait ; rien n’est supprimé ni écrasé.',
      'Your airline is still at the root of data/airline/: the launcher can move it into its own folder. It first shows what it would do; nothing is deleted or overwritten.',
      'Ihre Fluggesellschaft liegt noch im Stammordner von data/airline/: Der Launcher kann sie in einen eigenen Ordner legen. Er zeigt zuerst, was er täte; nichts wird gelöscht oder überschrieben.',
      'Su compañía sigue en la raíz de data/airline/: el lanzador puede pasarla a su propia carpeta. Primero muestra lo que haría; nada se borra ni se sobrescribe.'
    ],
    migCode: ['Code de la compagnie (laissez vide : proposé d’après le nom)', 'Airline code (leave empty: proposed from the name)',
      'Code der Gesellschaft (leer lassen: nach dem Namen vorgeschlagen)',
      'Código de la compañía (vacío: propuesto según el nombre)'
    ],
    migPlan: ['Voir ce qui serait fait', 'See what would be done', 'Anzeigen, was geschähe', 'Ver lo que se haría'],
    migGo: ['Migrer vers « {c} »', 'Migrate to “{c}”', 'Nach „{c}“ migrieren', 'Migrar a «{c}»'],
    migPlanned: ['« {n} » ira dans data/airline/{c}/ :', '“{n}” will go to data/airline/{c}/:', '„{n}“ kommt nach data/airline/{c}/:',
      '«{n}» irá a data/airline/{c}/:'
    ],
    migFile: ['{f} ({b} o)', '{f} ({b} B)', '{f} ({b} B)', '{f} ({b} B)'],
    migFleet: ['La flotte y sera vide : celle d’aujourd’hui reste dans les fiches. Les fichiers actuels restent en place comme copie.',
      'The fleet will be empty there: today’s fleet stays in the sheets. The current files stay in place as a copy.',
      'Die Flotte ist dort leer: die heutige bleibt in den Fiches. Die jetzigen Dateien bleiben als Kopie liegen.',
      'La flota estará vacía allí: la de hoy sigue en las fichas. Los archivos actuales quedan como copia.'
    ],
    migDone: ['Compagnie migrée vers {c}.', 'Airline migrated to {c}.', 'Gesellschaft nach {c} migriert.', 'Compañía migrada a {c}.'],
    migWhy: {
      'no-source': ['Pas de data/airline/settings.json lisible : rien à migrer.',
        'No readable data/airline/settings.json: nothing to migrate.',
        'Keine lesbare data/airline/settings.json: nichts zu migrieren.',
        'No hay data/airline/settings.json legible: nada que migrar.'
      ],
      'bad-code': ['Code refusé ou impossible à proposer : donnez 2 à 8 lettres minuscules ou chiffres.',
        'Code refused or impossible to propose: give 2 to 8 lower-case letters or digits.',
        'Code abgelehnt oder nicht vorschlagbar: 2 bis 8 Kleinbuchstaben oder Ziffern angeben.',
        'Código rechazado o imposible de proponer: indique 2 a 8 letras minúsculas o cifras.'
      ],
      exists: ['Cette compagnie a déjà son dossier : rien n’est écrit.', 'This airline already has its folder: nothing is written.',
        'Diese Gesellschaft hat schon ihren Ordner: nichts wird geschrieben.',
        'Esta compañía ya tiene su carpeta: no se escribe nada.'
      ],
      partial: ['Fait en partie : un fichier existait déjà et n’a pas été écrasé.',
        'Partly done: a file already existed and was not overwritten.',
        'Teilweise erledigt: eine Datei gab es schon, sie wurde nicht überschrieben.',
        'Hecho en parte: ya existía un archivo y no se sobrescribió.'
      ],
      failed: ['Écriture impossible.', 'Could not write.', 'Schreiben nicht möglich.', 'No se pudo escribir.'],
      none: ['Le lanceur n’a pas répondu (ou ne connaît pas encore cette opération).',
        'The launcher did not answer (or does not know this operation yet).',
        'Der Launcher hat nicht geantwortet (oder kennt diese Operation noch nicht).',
        'El lanzador no respondió (o aún no conoce esta operación).'
      ]
    }
  };
  const MIG_FILES = ['settings.json', 'map_profiles.json', 'fleet.json'];
  let airlineA = null;
  /** L'adaptateur (créé une fois) qui lit data/airline/ et écrit l'index et les dossiers des compagnies ; l'index est fusionné par code. */
  const airlineData = FD => airlineA ||= FD.adapter({
    id: 'settings-company',
    reads: ['airline/'],
    writes: [{
      prefix: INDEX,
      merge: 'keyed:airlines:code'
    }, {
      prefix: 'airline/',
      merge: 'record'
    }]
  });
  /** Les compagnies de l'index, bornées : [{ code, name }] (code selon la règle, nom en texte de 60 caractères, un code une fois, vingt au plus). */
  function airlineList(index) {
    const out = [],
      seen = new Set();
    for (const x of Array.isArray(index?.airlines) ? index.airlines.slice(0, AIRLINE_MAX * 2) : []) {
      const code = typeof x?.code === 'string' && AIRLINE_CODE.test(x.code) ? x.code : '';
      if (!code || seen.has(code) || code === PERSO) continue;
      seen.add(code);
      out.push({
        code,
        name: typeof x.name === 'string' ? x.name.slice(0, 60) : code
      });
      if (out.length >= AIRLINE_MAX) break;
    }
    return out;
  }
  /** Les réseaux d'une compagnie (settings.networks : { ivao, vatsim, offline } en booléens) : la liste fermée, dans l'ordre ; sans réglage, rien. */
  const airlineNets = s => AIRLINE_NETWORKS.filter(k => s?.networks?.[k] === true);
  /** Le nombre d'appareils de la flotte (fleet.aircraft) : un entier borné, 0 sans fichier. */
  const airlineFleet = f => Array.isArray(f?.aircraft) ? Math.min(f.aircraft.length, 9999) : 0;
  /** La liste des compagnies, SANS rien lire de plus que l'index (SOG-0218 : la liste se dessine aussitôt, les détails viennent après) : { list: [{ code, name }], known } — la liste du cadre quand il la donne (FrameData.airlines() : celles de l'index, ou « default » avant la migration), sinon l'index lu ici. */
  async function readAirlineList(FD) {
    const ad = airlineData(FD),
      known = typeof FD.airlines === 'function' ? await Promise.resolve(FD.airlines()).catch(() => null) : null;
    return {
      known: !!known,
      list: known ? airlineList({
        airlines: known
      }) : airlineList(await ad.get(INDEX, {
        wait: true
      }).catch(() => null))
    };
  }
  /** Les lignes d'après la liste, sans détail encore (réseaux, flotte et genre viennent de la lecture suivante), puis « Personnel » : { code, name, nets: [], fleet: null, kind: '', cats: null, loading: true }. */
  const quickRows = (list, t) => [...list.map(a => ({
    ...a,
    nets: [],
    fleet: null,
    kind: '',
    themes: null,
    loading: true
  })), {
    code: PERSO,
    name: t(TA.perso),
    nets: [],
    fleet: null
  }];
  /** Les détails de chaque compagnie de la liste, tous en même temps (réglages, flotte, catégories de chacune) : les lignes [{ code, name, nets, fleet, kind, cats }] puis « Personnel ». Un fichier illisible : la ligne sans ses détails. */
  async function readAirlines(FD, t, {
    list,
    known
  }) {
    const ad = airlineData(FD),
      rows = await Promise.all(list.map(async a => {
        // avant la migration, la compagnie d'aujourd'hui (« default ») est à la racine de data/airline/
        const base = known && a.code === 'default' ? 'airline/' : `airline/${a.code}/`,
          [s, f, themes] = await Promise.all([ad.get(`${base}settings.json`, {
            wait: true
          }).catch(() => null), ad.get(`${base}fleet.json`, {
            wait: true
          }).catch(() => null), ad.get(`${base}themes.json`, {
            wait: true
          }).catch(() => null)]);
        return {
          ...a,
          name: typeof s?.name === 'string' && s.name ? s.name.slice(0, 60) : a.name,
          nets: airlineNets(s),
          fleet: airlineFleet(f),
          kind: KINDS.includes(s?.kind) ? s.kind : '',
          themes // le themes.json lu, tel quel : le module des thèmes le filtre (cleanThemes)
        };
      }));
    return [...rows, {
      code: PERSO,
      name: t(TA.perso),
      nets: [],
      fleet: null
    }];
  }
  const KINDS = ['va', 'sog'];
  let plP = null;
  /** Le module pur de l'accord (frame/lib/plural.js), chargé une fois ; null s'il ne se charge pas (les noms restent alors au pluriel). */
  const plLib = () => plP ||= import(new URL('frame/lib/plural.js', ROOT).href).catch(() => null);
  let catLibP = null;
  /** Les modules purs des thèmes de missions (frame/lib/mission_themes.js) et du genre de la compagnie (frame/lib/airline.js), chargés une fois et réunis ; null s'ils ne se chargent pas (la ligne n'a alors ni genre ni thèmes). */
  const catLib = () => catLibP ||= Promise.all([import(new URL('frame/lib/mission_themes.js', ROOT).href), import(new URL(
    'frame/lib/airline.js', ROOT).href)]).then(([T, A]) => ({
    ...T,
    KIND_NAMES: A.KIND_NAMES,
    kindOf: A.kindOf
  })).catch(() => null);
  /** Le dossier d'une compagnie sous data/ : « airline/ » avant la migration (code default), sinon « airline/<code>/ ». */
  const airlineBase = code => code === 'default' ? 'airline/' : `airline/${code}/`;
  /** La ligne de la liste (jamais un bouton « Choisir ») : bouton radio, nom, code, puis une ligne grise : le genre dit en toutes lettres, les réseaux, la flotte. Le HTML ne dit rien de l'état courant (posé ensuite sur le nœud) : deux dessins qui ne diffèrent que par le choix donnent le même texte. */
  function airlineRowParts(r, t, can, CL, aircraft = n => String(n)) {
    const KN = CL?.KIND_NAMES,
      kind = KN ? t(KN[r.code === PERSO ? 'perso' : r.kind || 'none']) : '',
      meta = [kind, ...r.nets.map(k => t(TA.net[k])), ...(r.fleet === null ? [] : [aircraft(r.fleet)])].join(' · '),
      code = esc(r.code);
    return [`<label class="f-co" data-airline="${code}"><input type="radio" name="co-current" value="${code}" data-act="companyChoose" data-code="${code}"${can ? '' : ' disabled'}><span class="f-co-name"><b>${esc(r.name)}</b> <code>${code}</code></span>`, meta];
  }
  /** Les thèmes dans l'ordre d'AFFICHAGE : COMMERCIAL en tête (le thème d'une compagnie commerciale), puis ceux de la table dans son ordre. */
  const themesShown = (CL, lang, added = []) => {
    const all = CL.themes(lang),
      i = Math.max(0, CL.LANGS.indexOf(lang)),
      own = added.map(a => ({
        id: a.id,
        short: a.short,
        name: a.labels[i] || a.labels[0],
        label: `${a.short} · ${a.labels[i] || a.labels[0]}`,
        added: true
      }));
    return [...all.filter(x => x.id === 'COMMERCIAL'), ...all.filter(x => x.id !== 'COMMERCIAL'), ...own];
  };
  /** Des identifiants de thèmes dans l'ordre d'ÉCRITURE (celui de la table de frame/lib/mission_themes.js), sans doublon. */
  const themesInTableOrder = (CL, ids, added = []) => [...CL.themes('fr').map(x => x.id), ...added.map(a => a.id)].filter(id => ids
    .includes(id));
  /** La fiche de la compagnie CHOISIE (les autres n'en ont pas) : le genre en deux boutons radio, une ligne d'explication chacun ; puis les thèmes de missions, un par case (le sigle, le nom), cochés d'après son fichier ou, sans fichier, d'après le genre (rien n'est écrit tant qu'on ne coche pas). « Personnel » : une ligne, rien à régler. `lang` : la langue des noms. */
  function airlineFicheHtml(r, CL, lang, t, open = false) {
    if (!r) return '';
    if (r.code === PERSO) return `<p class="f-muted" data-fiche-perso>${esc(t(TA.persoNote))}</p>`;
    if (!CL) return '';
    const doc = CL.cleanThemes(r.themes),
      added = doc?.added || {
        themes: [],
        series: {}
      },
      list = themesShown(CL, lang, added.themes),
      free = CL.freeLetters(doc),
      lacking = added.themes.filter(a => !CL.letterOf(a.id, doc)).map(a => a
        .id), // une famille ajoutée avant les lettres : une lettre libre proposée, rien n'est écrit sans geste
      letterHtml = x => {
        if (!x.added) return '';
        const l = CL.letterOf(x.id, doc);
        if (l) return ` <span class="f-muted" data-letter="${esc(l)}">${esc(t(TA.themeLetterOf, { l }))}</span>`;
        return ` <span class="f-letter-set" data-letter-set="${esc(x.id)}"><input type="text" maxlength="1" size="2" data-f="th-letterof-${code}-${esc(x.id)}" value="${esc(free[lacking.indexOf(x.id)] || '')}" autocomplete="off" autocapitalize="characters" spellcheck="false" aria-label="${esc(t(TA.themeLetter))}"> <button type="button" data-act="companyThemeLetter" data-code="${code}" data-theme="${esc(x.id)}">${esc(t(TA.themeLetterSet))}</button></span>`;
      },
      chosen = new Set(CL.chosenOf(r.themes, r.kind)),
      code = esc(r.code),
      li = CL.LANGS.indexOf(lang) < 0 ? 0 : CL.LANGS.indexOf(lang),
      seriesList = id => (added.series[id] || []).map(x => `<li data-series="${esc(x.value)}">${esc(x.labels[li] || x.labels[0])} <button type="button" data-act="companySeriesDel" data-code="${code}" data-theme="${esc(id)}" data-series="${esc(x.value)}">${esc(t(TA.del))}</button></li>`).join('');
    const body = `<h3>${esc(t(TA.ficheTitle, { n: r.name }))}</h3>
      <fieldset data-kind-set><legend>${esc(t(TA.kindLabel))}</legend>${KINDS.map(k => `<label class="f-check f-kind"><input type="radio" name="co-kind" value="${k}" data-act="companyKind" data-code="${code}" data-kind="${k}"${r.kind === k ? ' checked' : ''}><span><b>${esc(t(CL.KIND_NAMES[k]))}</b><span class="f-muted">${esc(t(TA.kindHelp[k]))}</span></span></label>`).join('')}</fieldset>
      <h4 data-themes-title>${esc(t(TA.themeSummary, { n: list.filter(x => chosen.has(x.id)).length, m: list.length }))}</h4>${r.kind ? '' : `<p class="f-muted">${esc(t(TA.kindUnset))}</p>`}<p class="f-muted">${esc(t(TA.themeHint))}</p>
      <ul class="f-themes" data-themes>${list.map(x => `<li data-theme="${esc(x.id)}"><label class="f-check"><input type="checkbox" data-act="companyTheme" data-code="${code}" data-theme="${esc(x.id)}"${chosen.has(x.id) ? ' checked' : ''}><span>${esc(x.label)}</span></label>${letterHtml(x)}${x.added ? ` <button type="button" data-act="companyThemeDel" data-code="${code}" data-theme="${esc(x.id)}">${esc(t(TA.del))}</button>` : ''}${added.series[x.id]?.length ? `<ul class="f-series" data-series-list="${esc(x.id)}">${seriesList(x.id)}</ul>` : ''}</li>`).join('')}</ul>
      <details data-theme-add><summary>${esc(t(TA.themeAdd))}…</summary>
        <label class="f-field">${esc(t(TA.themeShort))}<input type="text" maxlength="8" data-f="th-short-${code}" autocomplete="off" autocapitalize="characters" spellcheck="false"></label>
        <label class="f-field">${esc(t(TA.themeName))}<input type="text" maxlength="40" data-f="th-name-${code}" autocomplete="off" spellcheck="false"></label>
        <label class="f-field">${esc(t(TA.themeLetter))}<input type="text" maxlength="1" size="2" data-f="th-letter-${code}" value="${esc(free[0] || '')}" autocomplete="off" autocapitalize="characters" spellcheck="false"></label>
        <div class="f-row"><button type="button" class="primary" data-act="companyThemeAdd" data-code="${code}">${esc(t(TA.themeAdd))}</button></div></details>
      <details data-series-add><summary>${esc(t(TA.seriesAdd))}…</summary>
        <label class="f-field">${esc(t(TA.seriesOf))}<select data-f="sr-theme-${code}">${list.map(x => `<option value="${esc(x.id)}">${esc(x.label)}</option>`).join('')}</select></label>
        <label class="f-field">${esc(t(TA.seriesName))}<input type="text" maxlength="40" data-f="sr-name-${code}" autocomplete="off" spellcheck="false"></label>
        <div class="f-row"><button type="button" class="primary" data-act="companySeriesAdd" data-code="${code}">${esc(t(TA.seriesAdd))}</button></div></details><p class="f-msg" data-fiche-msg></p>`;
    // SOG-0320 : sur l'écran des Réglages la fiche (genre, familles de missions) est UNE ligne repliée ; sa page (#settings?card=company) la montre ouverte
    return `<details data-fiche-fold${open ? ' open' : ''}><summary>${esc(t(TA.ficheFold, { n: list.filter(x => chosen.has(x.id)).length, m: list.length }))}</summary>${body}</details>`;
  }
  /** Écrit le genre d'une compagnie dans son settings.json (le fichier lu, le champ `kind` posé ou retiré) ; faux si le fichier manque ou ne s'écrit pas. */
  async function writeKind(env, code, kind) {
    const ad = airlineData(env.FD),
      path = `${airlineBase(code)}settings.json`,
      s = await ad.get(path, {
        wait: true
      }).catch(() => null);
    if (s === null || typeof s !== 'object' || Array.isArray(s)) return false;
    const next = {
      ...s,
      updated_at: now(),
      by: env.id?.trigram || ''
    };
    if (KINDS.includes(kind)) next.kind = kind;
    else delete next.kind;
    try {
      await ad.put(path, next);
      return true;
    } catch {
      return false;
    }
  }
  /** Le pliage de texte du cadre (SogFrame.text, frame/lib/text.js : prêt avant le premier écran, figé) ; sans repli : s'il manque, le cadre est en panne. */
  const txt = () => window.SogFrame.text;
  /** Un identifiant d'après un nom : minuscules sans accent, tirets, 24 signes au plus ; '' si rien ne reste (sert à proposer le code d'une compagnie). */
  const catId = name => txt().slug(name, 24);
  /** Modifie le themes.json d'une compagnie : le fichier lu (filtré) ou, sans fichier, les thèmes du genre ; `edit(doc, CL)` change { chosen, added: { themes, series } } et rend '' (fait) ou la clé du refus ; écrit { schema, chosen (ordre de la table, puis les thèmes ajoutés), added, updated_at, by } ; au moins un thème. Rend '' ou la clé du refus. */
  async function writeThemes(env, code, edit) {
    const CL = await catLib();
    if (!CL) return 'failed';
    const ad = airlineData(env.FD),
      path = `${airlineBase(code)}themes.json`,
      raw = await ad.get(path, {
        wait: true
      }).catch(() => null),
      kind = AIR.get(env.view)?.rows.find(r => r.code === code)?.kind || '',
      old = CL.cleanThemes(raw),
      doc = {
        chosen: [...CL.chosenOf(raw, kind)],
        added: {
          themes: [...(old?.added.themes || [])],
          series: Object.fromEntries(Object.entries(old?.added.series || {}).map(([k, v]) => [k, [...v]]))
        }
      },
      refused = edit(doc, CL);
    if (refused) return refused;
    const chosen = themesInTableOrder(CL, doc.chosen, doc.added.themes);
    if (!chosen.length) return 'themeOne';
    try {
      await ad.put(path, {
        schema: 1,
        chosen,
        added: doc.added,
        updated_at: now(),
        by: env.id?.trigram || ''
      });
      return '';
    } catch {
      return 'failed';
    }
  }
  /** Le texte d'un libellé saisi : sans caractères de contrôle ni < >, espaces réduits, 40 signes au plus (comme le filtre du fichier). */
  const themeText = v => String(v ?? '').replace(/[\p{Cc}\p{Zl}\p{Zp}<>]/gu, ' ').replace(/\s+/g, ' ').trim().slice(0, 41);
  /** Écrit themes.json par `edit` (writeThemes) puis le dit : le refus sous la fiche (la fiche se repeint d'après la dernière lecture : une case décochée pour rien revient), ou « Thèmes enregistrés » et la relecture. */
  async function themeWrite(env, code, edit, repaint = false, said = {}) {
    const why = await writeThemes(env, code, edit);
    if (why) {
      const host = env.view.querySelector('[data-airline-fiche]');
      if (host && repaint) { // une case refusée revient ; un formulaire d'ajout reste tel que saisi
        host.__html = '';
        paintFiche(env);
      }
      return ficheSay(env, env.t(TA[why] || TA.failed).replace('{l}', said.l || '').replace('{free}', said.free || ''));
    }
    env.c.notify(env.t(TA.themeSaved), 'ok');
    return airlineLive(env);
  }
  /** La carte Compagnie : « Compagnie de cet appareil" (la liste à boutons radio, remplie par airlineLive), la fiche de la compagnie choisie, puis trois gestes dans cet ordre : « Créer une compagnie », « Rejoindre une compagnie », la migration quand elle s'applique ; le niveau Complet, ou l'adresse #settings?card=company. */
  function airlineHtml(env) {
    const {
      t,
      lvl,
      focus,
      fld
    } = env;
    if (lvl !== 3 && focus !== 'company') return '';
    return `<div class="f-card" data-card="company"><h2>${esc(t(TA.title))}</h2><p class="f-muted">${esc(t(TA.hint))}</p><div class="f-cos" role="radiogroup" aria-label="${esc(t(TA.title))}" data-airlines></div><p class="f-warn" data-airline-note hidden></p><div class="f-fiche" data-airline-fiche></div>
      <p class="f-muted" data-company-more>${esc(t(TA.moreLine))}</p></div>`;
  }
  /** « Créer ou rejoindre une compagnie » (SOG-0320) : ce qui ne sert qu'une fois, sorti de la carte Compagnie pour la rangée « Mise en route » en bas de l'écran ; le même niveau que la carte Compagnie. */
  function onboardHtml(env) {
    const {
      t,
      lvl,
      focus
    } = env;
    if (lvl !== 3 && focus !== 'company' && focus !== 'onboard') return '';
    return `<div class="f-card" data-card="onboard"><h2>${esc(t(TA.onboardTitle))}</h2>
      ${wizardHtml(env)}
      ${joinHtml(env)}
      <div data-mig hidden></div></div>`;
  }
  // les pas de « Créer une compagnie » (V3_SPECIFICATION § 10.38 bis) ; les thèmes et la flotte s'y ajoutent avant le résumé (lots B2 et B3, SOG-0202 T3)
  const WZ_STEPS = ['identity', 'themes', 'fleet', 'summary'];
  const WZ_REG = /^[A-Z0-9][A-Z0-9-]{1,9}$/,
    WZ_FLEET_MAX = 200;
  // par vue : le pas montré et la reprise d'une création interrompue
  const WZ = new WeakMap();
  const WZ_ADOPT = new WeakMap(); // par vue : le code dont le dossier existe sans être dans la liste
  /** Le stepper « Créer une compagnie » : un bloc construit une fois, à hauteur réservée (règle 22), un volet par pas ; rien n'est écrit avant le dernier bouton. Le genre est préchoisi « Commerciale ». */
  function wizardHtml(env) {
    const {
      t,
      fld
    } = env;
    return `<details data-airline-add><summary>${esc(t(TA.add))}</summary><div class="f-wizard" data-wizard data-step="identity">
      <ol class="f-steps" data-steps>${WZ_STEPS.map((k, i) => `<li data-step-dot="${k}"${i === 0 ? ' data-current' : ''}>${i + 1}. ${esc(t(TA.steps[k]))}</li>`).join('')}</ol>
      <section data-step-pane="identity">${fld('co-name', TA.name, '')}${fld('co-code', TA.code, '')}
        <fieldset data-wz-kind><legend>${esc(t(TA.kindLabel))}</legend>${KINDS.map(k => `<label class="f-check f-kind"><input type="radio" name="wz-kind" value="${k}"${k === 'va' ? ' checked' : ''}><span><b data-kind-name="${k}"></b><span class="f-muted">${esc(t(TA.kindHelp[k]))}</span></span></label>`).join('')}</fieldset>
        <fieldset><legend>${esc(t(TA.networks))}</legend>${AIRLINE_NETWORKS.map(k => `<label class="f-check"><input type="checkbox" data-co-net="${k}"> ${esc(t(TA.net[k]))}</label>`).join('')}</fieldset></section>
      <section data-step-pane="themes" hidden></section>
      <section data-step-pane="fleet" hidden><h4 data-wz-fleet-title></h4><p class="f-muted">${esc(t(TA.wzFleetHint))}</p>
        ${fld('wz-sheet-q', TA.wzSheetQ, '')}<div data-wz-results></div>
        <div data-wz-pick hidden><p data-wz-picked></p>${fld('wz-reg', TA.wzReg, '', { cap: true })}<div class="f-row"><button type="button" data-act="companyWzReg">${esc(t(TA.wzRegAdd))}</button></div></div>
        <ul class="f-cats" data-wz-fleet></ul><div class="f-row"><button type="button" data-act="companyWzLater">${esc(t(TA.wzLater))}</button></div></section>
      <section data-step-pane="summary" hidden><p data-wz-summary></p></section>
      <section data-step-pane="done" hidden><p data-wz-done></p><div class="f-row"><button type="button" class="primary" data-act="companyFly">${esc(t(TA.fly))}</button><button type="button" data-act="companyStay">${esc(t(TA.stay))}</button></div></section>
      <p class="f-msg" data-msg></p>
      <p data-adopt hidden><button type="button" data-act="companyAdopt">${esc(t(TA.adopt))}</button></p>
      <div class="f-row" data-wz-nav><button type="button" data-act="companyBack" hidden>${esc(t(TA.back))}</button><button type="button" class="primary" data-act="companyNext">${esc(t(TA.next))}</button><button type="button" class="primary" data-act="companyAdd" hidden>${esc(t(TA.save))}</button><button type="button" class="primary" data-act="companyResume" hidden>${esc(t(TA.resume))}</button></div></div></details>`;
  }
  /** Montre le pas `name` (identity, summary, done) : les volets, les pastilles, les boutons de navigation ; rien d'autre ne change. */
  function wizardShow(view, name) {
    const w = view.querySelector('[data-wizard]');
    if (!w) return;
    // la hauteur du bloc ne diminue jamais d'un pas à l'autre : ce qui est dessous ne bouge pas (règle 22) ; « Rester ici » la libère
    w.style.minHeight = `${Math.max(w.offsetHeight, parseFloat(w.style.minHeight) || 0)}px`;
    w.dataset.step = name;
    for (const pane of w.querySelectorAll('[data-step-pane]')) pane.hidden = pane.dataset.stepPane !== name;
    WZ_STEPS.forEach(k => {
      const dot = w.querySelector(`[data-step-dot="${k}"]`);
      if (dot) dot.toggleAttribute('data-current', k === name);
    });
    const nav = w.querySelector('[data-wz-nav]'),
      resume = !!WZ.get(view)?.resume,
      on = {
        companyBack: name !== 'identity',
        companyNext: name === 'identity' || name === 'themes' || name === 'fleet',
        companyAdd: name === 'summary' && !resume,
        companyResume: name === 'summary' && resume
      };
    for (const [act, show] of Object.entries(on)) nav.querySelector(`[data-act="${act}"]`).hidden = !show;
    nav.hidden = name === 'done';
  }
  /** Le volet « Thèmes de vols » : les thèmes du genre cochés d'avance (CL.defaultChosen), les autres décochés ; construit quand le genre change seulement : une coche ne se perd pas d'un aller-retour. */
  function wizardThemesBuild(env, kind) {
    const {
      view,
      t
    } = env, pane = view.querySelector('[data-step-pane="themes"]'), A = AIR.get(view), CL = A?.CL, lang = A?.lang || 'fr';
    if (!pane || pane.dataset.kind === kind) return;
    pane.dataset.kind = kind;
    const on = new Set(CL ? CL.defaultChosen(kind) : []);
    pane.innerHTML = `<p class="f-muted">${esc(t(TA.wzThemeHint))}</p>
      <ul class="f-themes" data-wz-themes>${CL ? themesShown(CL, lang).map(x => `<li><label class="f-check"><input type="checkbox" data-wz-theme="${esc(x.id)}"${on.has(x.id) ? ' checked' : ''}><span>${esc(x.label)}</span></label></li>`).join('') : ''}</ul>`;
  }
  /** Les thèmes cochés au pas ② : { chosen: [identifiants dans l'ordre de la table], n }. */
  function wizardThemes(view) {
    const CL = AIR.get(view)?.CL,
      ticked = [...view.querySelectorAll('[data-step-pane="themes"] [data-wz-theme]')].filter(b => b.checked).map(b => b.dataset
        .wzTheme);
    const chosen = CL ? themesInTableOrder(CL, ticked) : ticked; // l'ordre d'écriture est celui de la table, pas celui de l'affichage
    return {
      chosen,
      n: chosen.length
    };
  }
  /** Le fichier themes.json du stepper ; null quand les thèmes cochés sont ceux du genre (rien n'est alors écrit : le genre reste la règle). */
  function wizardThemesFile(view, v, now_, by) {
    const CL = AIR.get(view)?.CL,
      c = wizardThemes(view);
    if (!CL || !c.n) return null;
    const def = CL.defaultChosen(v.kind);
    if (def.length === c.n && def.every(id => c.chosen.includes(id))) return null;
    return {
      schema: 1,
      chosen: c.chosen,
      added: {
        themes: [],
        series: {}
      },
      updated_at: now_,
      by
    };
  }
  /** Les fiches d'appareils de la base (aerodb, aircraft().sheets.list()), lues une fois par vue : [{ id, name, type }] bornées (texte de 60 signes, 500 fiches) ; [] sans aerodb. */
  async function wizardSheets(env) {
    const st = WZ.get(env.view) || {};
    if (st.sheets) return st.sheets;
    let list = [];
    try {
      const A = await env.c.aerodb?.()?.aircraft?.();
      list = ((await A?.sheets?.list?.()) || []).filter(x => x?.example !==
        true
      ); // une fiche d'exemple livrée n'est jamais proposée à une compagnie : elle la copie d'abord en fiche du poste (l'ergonome, 21 déc. 2026)
    } catch {
      list = [];
    }
    const sheets = (Array.isArray(list) ? list : []).slice(0, 500).map(x => ({
      id: String(x?.id ?? '').slice(0, 24),
      name: String(x?.name ?? x?.id ?? '').slice(0, 60),
      type: String(x?.icao ?? x?.type ?? x?.id ?? '').toUpperCase().slice(0, 8)
    })).filter(x => x.id);
    WZ.set(env.view, {
      ...st,
      sheets
    });
    return sheets;
  }
  /** Le titre du pas ③ et sa pastille disent combien d'appareils sont ajoutés (« Flotte · 3 appareils »), le bouton « Plus tard » ne se montre que sans appareil. */
  function wizardFleetPaint(view, t) {
    const n = view.querySelectorAll('[data-wz-fleet] li').length,
      title = n ? t(TA.wzFleetTitle, {
        x: nounText(view, 'aircraft', n)
      }) : t(TA.steps.fleet),
      h = view.querySelector('[data-wz-fleet-title]'),
      dot = view.querySelector('[data-step-dot="fleet"]'),
      later = view.querySelector('[data-act="companyWzLater"]');
    if (h) h.textContent = title;
    if (dot) dot.textContent = `${WZ_STEPS.indexOf('fleet') + 1}. ${title}`;
    if (later) later.hidden = n > 0;
    return n;
  }
  /** Les fiches qui répondent à la recherche (nom, type ou identifiant), huit au plus, une ligne chacune ; la dernière demande seule est dessinée. */
  async function wizardSheetSearch(env) {
    const {
      view,
      t
    } = env, box = view.querySelector('[data-wz-results]'), q = (view.querySelector('[data-wizard] [data-f="wz-sheet-q"]')?.value || '')
      .trim().toLowerCase(),
      seq = (view.__wzSeq = (view.__wzSeq || 0) + 1), all = await wizardSheets(env);
    if (!box || seq !== view.__wzSeq) return;
    const hits = all.filter(x => !q || `${x.id} ${x.name} ${x.type}`.toLowerCase().includes(q)).slice(0, 8);
    box.innerHTML = !all.length ? `<p class="f-muted">${esc(t(TA.wzNoSheets))}</p>` : hits.length ? `<ul class="f-queue">${hits.map(x => `<li><button type="button" data-act="companyWzSheet" data-id="${esc(x.id)}">${esc(x.name)}${x.type && x.type !== x.name ? ` · ${esc(x.type)}` : ''}</button></li>`).join('')}</ul>` : `<p class="f-muted">${esc(t(TA.wzNoHit))}</p>`;
  }
  /** Un type choisi dans la liste : il attend l'immatriculation (le champ prend le focus). */
  async function wizardSheetPick(env, id) {
    const {
      view
    } = env, x = (await wizardSheets(env)).find(s => s.id === id), pick = view.querySelector('[data-wz-pick]');
    if (!x || !pick) return;
    pick.dataset.type = x.type;
    pick.dataset.variant = x.name;
    pick.querySelector('[data-wz-picked]').textContent = `${x.name}${x.type && x.type !== x.name ? ` · ${x.type}` : ''}`;
    pick.hidden = false;
    pick.querySelector('[data-f="wz-reg"]')?.focus();
  }
  /** « Ajouter l'appareil » : l'immatriculation (majuscules, 2 à 10 signes, une fois) avec le type choisi, ajoutée à la liste du pas ③ ; rien n'est écrit. */
  function wizardRegAdd(env) {
    const {
      view,
      t
    } = env, pick = view.querySelector('[data-wz-pick]'), field = pick.querySelector('[data-f="wz-reg"]'), reg = field.value.trim()
      .toUpperCase();
    wizardSay(view, '');
    if (!pick.dataset.type) return wizardSay(view, t(TA.wzPickFirst));
    if (!WZ_REG.test(reg)) return wizardSay(view, t(TA.wzRegBad));
    const list = view.querySelector('[data-wz-fleet]');
    if ([...list.children].some(li => li.dataset.reg === reg)) return wizardSay(view, t(TA.wzRegDup));
    if (list.children.length >= WZ_FLEET_MAX) return wizardSay(view, t(TA.full));
    const li = document.createElement('li');
    li.dataset.reg = reg;
    li.dataset.type = pick.dataset.type;
    li.dataset.variant = pick.dataset.variant || '';
    li.append(`${reg} · ${pick.dataset.type} `);
    const b = document.createElement('button');
    b.type = 'button';
    b.dataset.act = 'companyWzRegDel';
    b.textContent = t(TA.del);
    li.append(b);
    list.append(li);
    field.value = '';
    field.focus();
    wizardFleetPaint(view, t);
  }
  /** Les appareils du pas ③ : [{ registration, type, variant }]. */
  const wizardFleet = view => [...view.querySelectorAll('[data-wz-fleet] li')].map(li => ({
    registration: li.dataset.reg,
    type: li.dataset.type,
    variant: li.dataset.variant
  }));
  /** Ce que l'utilisateur a saisi : { name, code, kind, nets } (la valeur des champs, jamais écrite avant le dernier bouton). */
  function wizardValues(view) {
    const w = view.querySelector('[data-wizard]'),
      v = k => w.querySelector(`[data-f="${k}"]`)?.value.trim() ?? '';
    return {
      name: v('co-name').slice(0, 61),
      code: v('co-code'),
      kind: w.querySelector('input[name="wz-kind"]:checked')?.value || '',
      nets: Object.fromEntries(AIRLINE_NETWORKS.map(k => [k, !!w.querySelector(`[data-co-net="${k}"]`)?.checked]))
    };
  }
  /** Dit un message dans le stepper (vide : l'efface). */
  function wizardSay(view, text, adopt = '') {
    const m = view.querySelector('[data-wizard] [data-msg]'),
      b = view.querySelector('[data-wizard] [data-adopt]');
    if (m) {
      m.textContent = text || '';
      if (adopt) delete m.dataset.kind; // une OFFRE, pas une erreur : texte neutre (SOG-0235, retouche de l'ergonome)
      else m.dataset.kind = 'err';
    }
    // tant que le code est celui d'un dossier existant, « Reprendre cette compagnie » est l'action principale, « Suivant » passe en secondaire
    view.querySelector('[data-wizard] [data-act="companyNext"]')?.classList.toggle('primary', !adopt);
    b?.querySelector('button')?.classList.toggle('primary', !!adopt);
    if (b) { // « Reprendre cette compagnie » : seulement quand le dossier du code existe et que la compagnie manque à la liste (SOG-0235)
      b.hidden = !adopt;
      b.dataset.code = adopt;
    }
  }
  /** Le code proposé d'après le nom (le premier mot passé par catId, sans tirets, 8 signes au plus) ; '' si rien ne s'y prête. */
  const proposeCode = name => catId(name.split(/\s+/)[0] || '').replace(/-/g, '').slice(0, 8);
  /** La vérification du pas « Identité » : le nom, le code (règle, pas `perso`, pas déjà pris, pas de dossier orphelin), le genre, vingt compagnies au plus ; rend '' ou la phrase du refus. `resume` : une création interrompue (son dossier est le nôtre). */
  async function wizardCheck(env, v, resume = false) {
    const {
      t,
      FD
    } = env;
    if (!v.name || v.name.length > 60) return t(TA.badName);
    if (!AIRLINE_CODE.test(v.code) || v.code === PERSO) return t(TA.badCode);
    if (!KINDS.includes(v.kind)) return t(TA.noKind);
    const ad = airlineData(FD),
      list = airlineList(await ad.get(INDEX, {
        wait: true
      }).catch(() => null));
    if (list.some(a => a.code === v.code)) return t(TA.taken);
    if (list.length >= AIRLINE_MAX) return t(TA.full);
    if (!resume && await ad.get(`airline/${v.code}/settings.json`, {
        wait: true
      }).catch(() => null)) {
      WZ_ADOPT.set(env.view, v.code); // le dossier existe, la compagnie manque à la liste : « Reprendre cette compagnie » (SOG-0235)
      return t(TA.dirExists);
    }
    WZ_ADOPT.delete(env.view);
    return '';
  }
  /** Le résumé du dernier pas, en mots de pilote : « Rennes Motoculture · Commerciale · IVAO » (les pas de la catégorie et de la flotte s'y ajoutent). */
  function wizardSummary(env, v) {
    const KN = AIR.get(env.view)?.CL?.KIND_NAMES,
      nets = AIRLINE_NETWORKS.filter(k => v.nets[k]).map(k => env.t(TA.net[k]));
    return [v.name, KN ? env.t(KN[v.kind]) : '', ...nets, nounText(env.view, 'theme', wizardThemes(env.view).n), nounText(env.view,
      'aircraft', wizardFleet(env.view).length)].filter(Boolean).join(' · ');
  }
  /** « Suivant » et « Retour » : d'un pas à l'autre (l'identité est vérifiée en quittant le premier), sans rien perdre ; le résumé est composé en y arrivant. */
  async function wizardMove(env, dir) {
    const {
      view
    } = env, w = view.querySelector('[data-wizard]'), at = w?.dataset.step, i = WZ_STEPS.indexOf(at), to = WZ_STEPS[i + dir];
    if (!w || !to) return;
    wizardSay(view, '');
    if (dir > 0 && at === 'identity') {
      const v = wizardValues(view),
        why = await wizardCheck(env, v);
      if (why) return wizardSay(view, why, WZ_ADOPT.get(view) === v.code ? v.code : '');
      wizardThemesBuild(env, v.kind);
    }
    if (to === 'fleet') {
      wizardFleetPaint(view, env.t);
      wizardSheetSearch(env);
    }
    if (to === 'summary') w.querySelector('[data-wz-summary]').textContent = wizardSummary(env, wizardValues(view));
    wizardShow(view, to);
  }
  /** Les noms des genres dans les boutons du stepper (une seule source : KIND_NAMES), posés quand le module des catégories est là. */
  function wizardKindNames(view, CL, t) {
    if (!CL?.KIND_NAMES) return;
    for (const b of view.querySelectorAll('[data-wizard] [data-kind-name], [data-join] [data-kind-name]')) b.textContent = t(CL
      .KIND_NAMES[b.dataset.kindName]);
  }
  /** « Créer la compagnie » (ou « Reprendre ») : les fichiers dans l'ordre — réglages, flotte, puis l'INDEX en dernier (une compagnie n'est dans la liste que complète) — sans jamais écraser un fichier existant ; un échec à mi-chemin dit ce qui est fait et propose « Reprendre ». */
  async function createAirline(env, resume) {
    const {
      view,
      t,
      FD,
      c
    } = env, v = wizardValues(view);
    wizardSay(view, '');
    const why = await wizardCheck(env, v, resume);
    if (why) return wizardSay(view, why, WZ_ADOPT.get(view) === v.code ? v.code : '');
    const ad = airlineData(FD),
      list = airlineList(await ad.get(INDEX, {
        wait: true
      }).catch(() => null)),
      stamp = {
        updated_at: now(),
        by: env.id?.trigram || ''
      },
      themesFile = wizardThemesFile(view, v, stamp.updated_at, stamp.by),
      FL = await import(new URL('modules/aircraft/fleet.js', ROOT).href).catch(() => null),
      fleet = wizardFleet(view).map(a => FL ? FL.normalize(a) : a),
      todo = [
        ['settings', `airline/${v.code}/settings.json`, {
          schema: 1,
          name: v.name,
          networks: v.nets,
          kind: v.kind,
          ...stamp
        }],
        ...(themesFile ? [
          ['themes', `airline/${v.code}/themes.json`, themesFile]
        ] : []),
        ['fleet', `airline/${v.code}/fleet.json`, {
          schema: 1,
          aircraft: fleet,
          ...stamp
        }],
        ['index', INDEX, {
          schema: 1,
          airlines: [...list, {
            code: v.code,
            name: v.name
          }],
          ...stamp
        }]
      ],
      done = [];
    try {
      for (const [part, path, body] of todo) {
        // un fichier déjà là (une création reprise) n'est jamais réécrit ; l'index se fusionne par code
        if (part !== 'index' && await ad.get(path, {
            wait: true
          }).catch(() => null)) {
          done.push(part);
          continue;
        }
        await ad.put(path, body);
        done.push(part);
      }
    } catch {
      WZ.set(view, {
        resume: true
      });
      wizardShow(view, 'summary');
      return wizardSay(view, t(TA.partial, {
        done: done.map(k => t(TA.part[k])).join(', ') || '—',
        todo: todo.map(x => x[0]).filter(k => !done.includes(k)).map(k => t(TA.part[k])).join(', ')
      }));
    }
    WZ.set(view, {
      resume: false,
      code: v.code
    });
    view.querySelector('[data-wz-done]').textContent = t(TA.added, {
      n: v.name
    });
    wizardShow(view, 'done');
    c.notify(t(TA.added, {
      n: v.name
    }), 'ok');
    return airlineLive(env);
  }
  /** « Rester ici » : le stepper se vide et revient au premier pas. */
  function wizardReset(view) {
    const w = view.querySelector('[data-wizard]');
    if (!w) return;
    for (const i of w.querySelectorAll('input[data-f]')) {
      i.value = '';
      delete i.dataset.touched;
    }
    for (const i of w.querySelectorAll('[data-co-net]')) i.checked = false;
    w.querySelector('[data-wz-fleet]')?.replaceChildren();
    w.querySelector('[data-wz-results]')?.replaceChildren();
    const pick = w.querySelector('[data-wz-pick]');
    if (pick) {
      pick.hidden = true;
      delete pick.dataset.type;
    }
    const pane = w.querySelector('[data-step-pane="themes"]');
    if (pane) {
      pane.innerHTML = '';
      delete pane.dataset.kind;
    }
    const va = w.querySelector('input[name="wz-kind"][value="va"]');
    if (va) va.checked = true;
    WZ.set(view, {
      resume: false
    });
    wizardSay(view, '');
    w.style.minHeight = '';
    wizardShow(view, 'identity');
    w.style.minHeight = '';
  }
  /** Les saisies du stepper : le code se propose d'après le nom tant qu'il n'a pas été touché (une écoute par vue). */
  const WZ_WIRED = new WeakSet(),
    WZ_ENV = new WeakMap();

  function wizardWire(view) {
    if (WZ_WIRED.has(view)) return;
    WZ_WIRED.add(view);
    // la page de la flotte collée : le HTML du presse-papiers est gardé (les tableaux et les titres d'opérateur), meilleur que le texte
    view.addEventListener('paste', e => {
      if (e.target?.dataset?.f !== 'jn-page') return;
      JN.set(view, {
        ...JN.get(view),
        html: e.clipboardData?.getData('text/html') || ''
      });
    });
    view.addEventListener('input', e => {
      if (e.target?.dataset?.f === 'jn-page' && !e.target.value) JN.set(view, {
        ...JN.get(view),
        html: ''
      });
      const f = e.target?.dataset?.f;
      if (f === 'co-code') e.target.dataset.touched = '1';
      // À LA FRAPPE, seule la recherche d'un type (une liste qui filtre ce qui est déjà sur l'appareil) : la règle de l'utilisateur du 24 déc. 2026, « jamais rien pendant la frappe » (K3057) —
      // le compte des missions d'un code et le code proposé d'après le nom partent à la SORTIE du champ (`change`)
      if (f === 'wz-sheet-q' && WZ_ENV.get(view)) wizardSheetSearch(WZ_ENV.get(view));
    });
    view.addEventListener('change', e => {
      const f = e.target?.dataset?.f;
      if (f === 'jn-code' && WZ_ENV.get(view)) joinMissionsPaint(WZ_ENV.get(
        view)); // le code de « Rejoindre » est quitté : le compte des missions à ce code suit
      if (f !== 'co-name') return;
      const code = view.querySelector('[data-wizard] [data-f="co-code"]');
      if (code && !code.dataset.touched) code.value = proposeCode(e.target.value);
    });
  }
  // « Rejoindre une compagnie » (§ 10.38 bis) : la page de la flotte collée, lue sur cet appareil, montrée avant d'écrire
  const JN = new WeakMap(); // par vue : { aircraft (lus), html (la page collée en HTML), resume, code }
  const JN_MAX = 2000;
  /** L'assistant « Rejoindre » : un bloc construit une fois, deux pas (la page, ce qui en a été lu) et une fin. */
  function joinHtml(env) {
    const {
      t,
      fld
    } = env;
    return `<details data-airline-join><summary>${esc(t(TA.join))}</summary><div class="f-wizard" data-join data-step="site">
      <section data-jn-pane="site"><p class="f-muted">${esc(t(TA.jnHint))}</p>
        <label class="f-field">${esc(t(TA.jnPage))}<textarea data-f="jn-page" rows="6" autocomplete="off" spellcheck="false"></textarea></label>
        <div class="f-row"><button type="button" data-act="companyJnClip">${esc(t(TA.jnClip))}</button></div></section>
      <section data-jn-pane="read" hidden><p data-jn-counts></p>${fld('jn-name', TA.name, '')}${fld('jn-code', TA.code, '')}
        <fieldset><legend>${esc(t(TA.kindLabel))}</legend>${KINDS.map(k => `<label class="f-check f-kind"><input type="radio" name="jn-kind" value="${k}"${k === 'sog' ? ' checked' : ''}><span><b data-kind-name="${k}"></b><span class="f-muted">${esc(t(TA.kindHelp[k]))}</span></span></label>`).join('')}</fieldset>
        <fieldset><legend>${esc(t(TA.networks))}</legend>${AIRLINE_NETWORKS.map(k => `<label class="f-check"><input type="checkbox" data-jn-net="${k}"> ${esc(t(TA.net[k]))}</label>`).join('')}</fieldset>
        ${fld('jn-site', TA.jnSite, '')}<p class="f-muted" data-jn-missions>${esc(t(TA.jnMissions))}</p></section>
      <section data-jn-pane="done" hidden><p data-jn-done></p><div class="f-row"><button type="button" class="primary" data-act="companyJnFly">${esc(t(TA.fly))}</button><button type="button" data-act="companyJnStay">${esc(t(TA.stay))}</button></div></section>
      <p class="f-msg" data-jn-msg></p>
      <div class="f-row" data-jn-nav><button type="button" data-act="companyJnBack" hidden>${esc(t(TA.back))}</button><button type="button" class="primary" data-act="companyJnNext">${esc(t(TA.jnRead))}</button><button type="button" class="primary" data-act="companyJnGo" hidden>${esc(t(TA.jnGo))}</button><button type="button" class="primary" data-act="companyJnResume" hidden>${esc(t(TA.resume))}</button></div></div></details>`;
  }
  /** Montre un pas de l'assistant (site, read, done) : volets et boutons ; la hauteur du bloc ne diminue pas (règle 22). */
  function joinShow(view, name) {
    const w = view.querySelector('[data-join]');
    if (!w) return;
    w.style.minHeight = `${Math.max(w.offsetHeight, parseFloat(w.style.minHeight) || 0)}px`;
    w.dataset.step = name;
    for (const pane of w.querySelectorAll('[data-jn-pane]')) pane.hidden = pane.dataset.jnPane !== name;
    const resume = !!JN.get(view)?.resume,
      nav = w.querySelector('[data-jn-nav]'),
      on = {
        companyJnBack: name === 'read',
        companyJnNext: name === 'site',
        companyJnGo: name === 'read' && !resume,
        companyJnResume: name === 'read' && resume
      };
    for (const [act, show] of Object.entries(on)) nav.querySelector(`[data-act="${act}"]`).hidden = !show;
    nav.hidden = name === 'done';
  }
  /** Dit un message dans l'assistant (vide : l'efface). */
  function joinSay(view, text) {
    const m = view.querySelector('[data-jn-msg]');
    if (m) {
      m.textContent = text || '';
      m.dataset.kind = 'err';
    }
  }
  /** Un appareil lu de la page, ramené à des textes bornés (la page est une entrée non fiable) : l'immatriculation, le type, la variante, l'opérateur, les indicatifs, la base, l'emplacement. */
  function joinClean(a) {
    const tx = (v, n) => String(v ?? '').replace(/[\p{Cc}\p{Zl}\p{Zp}]/gu, ' ').trim().slice(0, n);
    return {
      registration: tx(a?.registration, 12).toUpperCase(),
      type: tx(a?.type, 12).toUpperCase(),
      variant: tx(a?.variant, 40),
      operator: tx(a?.operator, 60),
      callsigns: (Array.isArray(a?.callsigns) ? a.callsigns : []).slice(0, 6).map(c => tx(c, 12).toUpperCase()).filter(Boolean),
      base: tx(a?.base, 40),
      tacticalNumber: tx(a?.tacticalNumber, 20),
      number: tx(a?.number, 20),
      operational: a?.operational !== false,
      location: tx(a?.location, 40)
    };
  }
  /** Lit la page collée (le HTML copié s'il y en a, sinon le texte) par l'analyseur du module Site : les appareils, bornés. */
  async function joinParse(view) {
    const st = JN.get(view) || {},
      raw = String(st.html || view.querySelector('[data-f="jn-page"]')?.value || '').slice(0, 2e6);
    if (!raw.trim()) return null;
    const M = await import(new URL('modules/website/model.js', ROOT).href).catch(() => null);
    return M ? M.parseFleet(raw).slice(0, JN_MAX).map(joinClean).filter(a => a.registration) : [];
  }
  /** « Lire la page » : les appareils lus, avec leur nombre et celui des opérateurs, le nom et le code proposés (l'opérateur le plus présent), puis le pas « ce qui a été lu » ; rien n'est écrit. */
  async function joinNext(env) {
    const {
      view,
      t
    } = env;
    joinSay(view, '');
    const list = await joinParse(view);
    if (list === null) return joinSay(view, t(TA.jnEmpty));
    if (!list.length) return joinSay(view, t(TA.jnNone));
    JN.set(view, {
      ...JN.get(view),
      aircraft: list
    });
    const ops = new Map();
    for (const a of list) ops.set(a.operator, (ops.get(a.operator) || 0) + 1);
    const top = [...ops.entries()].sort((x, y) => y[1] - x[1])[0]?.[0] || '',
      w = view.querySelector('[data-join]'),
      name = w.querySelector('[data-f="jn-name"]'),
      code = w.querySelector('[data-f="jn-code"]');
    w.querySelector('[data-jn-counts]').textContent = t(TA.jnCounts, {
      a: nounText(view, 'aircraft', list.length),
      b: nounText(view, 'operator', ops.size)
    });
    if (!name.value) name.value = top.slice(0, 60);
    if (!code.value) code.value = proposeCode(name.value);
    joinShow(view, 'read');
    joinMissionsPaint(env); // combien de missions du registre sont déjà à ce code (sans attendre : la ligne se complète)
  }
  let missionsA = null,
    msLibP = null;
  /** L'accès en lecture au registre des missions (missions/mission_registry.yaml). */
  const missionsData = FD => missionsA ||= FD.adapter({
    id: 'settings-company-missions',
    reads: ['missions/'],
    writes: []
  });
  /** Le module des missions du cadre (frame/lib/mission.js : readRegistry, missionsFor), chargé une fois ; null s'il ne se charge pas. */
  const msLib = () => msLibP ||= import(new URL('frame/lib/mission.js', ROOT).href).catch(() => null);
  /** Le nombre de missions du registre qui sont à ce code (la règle de Missions : un champ airline nommé, sinon « Personnel »), les organisations exclues ; null si le registre ne se lit pas (pas de registre, YAML invalide). */
  async function missionsOf(FD, code) {
    try {
      const [MS, r] = await Promise.all([msLib(), missionsData(FD).read('missions/mission_registry.yaml', {
        wait: true
      })]);
      let doc = r?.value ?? r?.text ?? null;
      if (typeof doc === 'string') {
        if (!globalThis.jsyaml) await import(new URL('frame/lib/js-yaml.min.js', ROOT).href);
        doc = globalThis.jsyaml.load(doc);
      }
      if (!MS || !doc || typeof doc !== 'object') return null;
      return MS.missionsFor(MS.readRegistry(doc).filter(x => !x.organisation), code).length;
    } catch {
      return null;
    }
  }
  /** La ligne des missions du pas « ce qui a été lu » : combien sont déjà à ce code (registre lu sur cet appareil) ; la phrase d'attente quand le registre ne se lit pas ou que le code n'est pas valide. */
  async function joinMissionsPaint(env) {
    const {
      view,
      t,
      FD
    } = env,
    line = view.querySelector('[data-jn-missions]'),
      code = view.querySelector('[data-join] [data-f="jn-code"]')?.value.trim() || '';
    if (!line) return;
    const n = AIRLINE_CODE.test(code) && code !== PERSO ? await missionsOf(FD, code) : null;
    if (!line.isConnected || code !== (view.querySelector('[data-join] [data-f="jn-code"]')?.value.trim() || ''))
      return; // le code a changé pendant la lecture
    line.textContent = n === null ? t(TA.jnMissions) : n === 0 ? t(TA.jnMissionsNone) : t(TA.jnMissionsN, {
      n
    });
  }
  /** Les saisies du pas « ce qui a été lu » : { name, code, kind, nets, site }. */
  function joinValues(view) {
    const w = view.querySelector('[data-join]'),
      v = k => w.querySelector(`[data-f="${k}"]`)?.value.trim() ?? '';
    return {
      name: v('jn-name').slice(0, 61),
      code: v('jn-code'),
      kind: w.querySelector('input[name="jn-kind"]:checked')?.value || '',
      nets: Object.fromEntries(AIRLINE_NETWORKS.map(k => [k, !!w.querySelector(`[data-jn-net="${k}"]`)?.checked])),
      site: v('jn-site')
    };
  }
  /** Le site d'une compagnie, écrit par SON verbe (POST /__setup/company-site { site, author, code } → { ok, host, head }, tools/company_site.py) : le lanceur l'écrit et le commite lui-même, jamais un lot du
   *  cadre (qui change `site` : refusé en entier). Il ne crée pas le dossier airline/<code>/ : le lot des fichiers de la compagnie doit être ARRIVÉ au lanceur (FrameData.sendPending : la passe d'écriture,
   *  pas la poussée vers le dépôt), puis le verbe, puis une passe qui tire ce qu'il a commité (le magasin relit la tête du lanceur à chaque passage : aucun `head` à lui rendre). `env` : { c, FD, id } ;
   *  `author` : le trigramme, 2 à 5 signes sans blanc, jamais ANON (sinon rien n'est envoyé). Rend { ok: true, host, head } ou { ok: false, why: 'author' | 'fault', fault } (`fault` : { code } de la
   *  liste fermée du lanceur, dite par l'écran). */
  async function companySite(env, site, code = 'default') {
    const {
      FD,
      id
    } = env, author = String(id?.trigram || '');
    if (!/^\S{2,5}$/.test(author) || author.toUpperCase() === 'ANON') return {
      ok: false,
      why: 'author'
    };
    const sent = await Promise.resolve(FD?.sendPending?.()).catch(() => null);
    if (sent && sent.ok === false) return {
      ok: false,
      why: 'fault',
      fault: {
        ok: false,
        code: 'failed'
      }
    };
    const r = await setup('company-site', {
      site,
      author,
      code
    });
    if (!r) return {
      ok: false,
      why: 'fault',
      fault: {
        ok: false,
        code: 'network'
      }
    };
    if (r.ok !== true) return {
      ok: false,
      why: 'fault',
      fault: r
    };
    await Promise.resolve(FD?.sync?.({
      reason: 'write'
    })).catch(() => null);
    return {
      ok: true,
      host: r.host,
      head: r.head,
      warning: typeof r.warning === 'string' ? r.warning : ''
    };
  }
  /** `companySite` dit son échec par une note (la compagnie est rejointe quand même : le site est facultatif, il se règle aussi dans le module Site) : le mot d'Identité pour un trigramme absent, sinon la
   *  phrase de la liste fermée des fautes du lanceur (jamais la sienne). */
  async function companySiteSay(env, site, code) {
    const {
      t,
      c
    } = env, K = window.SogSettingsKit, r = await companySite(env, site, code);
    if (r.ok) {
      // l'avertissement d'une réussite (`merge-pending` : le site est écrit sur ce poste, le commit suivra) : UNE note d'information, les mots du cadre (frame/lib/fault_text.js, warningWords) ; un code inconnu ne dit rien
      const FT = r.warning ? await import(new URL('frame/lib/fault_text.js', window.SogSettingsKit.ROOT).href).catch(() => null) : null,
        words = FT?.warningWords?.(r.warning);
      if (words) c.notify(t(words), 'info');
      return r;
    }
    await K.ftReady;
    const say = r.why === 'author' ? t(T.syncNeedTrigram) : K.faultLine(c, t, r.fault, 'companySite');
    if (say) c.notify(say, 'warn');
    return r;
  }
  /** « Rejoindre » (ou « Reprendre ») : la compagnie vérifiée comme à la création (une compagnie déjà dans la liste n'est pas rejointe), puis les réglages (avec le genre et, s'il est valable, l'adresse du site), la flotte lue et l'INDEX en dernier ; aucun fichier existant n'est réécrit. */
  async function joinGo(env, resume) {
    const {
      view,
      t,
      FD,
      c
    } = env, v = joinValues(view), aircraft = JN.get(view)?.aircraft || [];
    joinSay(view, '');
    if (!aircraft.length) return joinSay(view, t(TA.jnNone));
    let site = '';
    if (v.site) {
      try {
        const u = new URL(v.site);
        if (u.protocol !== 'https:' || v.site.length > 200) throw new Error('site');
        site = u.origin + u.pathname.replace(/\/$/, '');
      } catch {
        return joinSay(view, t(TA.jnBadSite));
      }
    }
    const why = await wizardCheck(env, v, resume);
    if (why) return joinSay(view, why === t(TA.taken) ? t(TA.jnTaken) : why);
    const ad = airlineData(FD),
      list = airlineList(await ad.get(INDEX, {
        wait: true
      }).catch(() => null)),
      stamp = {
        updated_at: now(),
        by: env.id?.trigram || ''
      },
      todo = [
        ['settings', `airline/${v.code}/settings.json`, {
          schema: 1,
          name: v.name,
          networks: v.nets,
          kind: v.kind,
          ...stamp
        }],
        ['fleet', `airline/${v.code}/fleet.json`, {
          schema: 1,
          aircraft,
          ...stamp
        }],
        ['index', INDEX, {
          schema: 1,
          airlines: [...list, {
            code: v.code,
            name: v.name
          }],
          ...stamp
        }]
      ],
      done = [];
    try {
      for (const [part, path, body] of todo) {
        if (part !== 'index' && await ad.get(path, {
            wait: true
          }).catch(() => null)) {
          done.push(part);
          continue;
        }
        await ad.put(path, body);
        done.push(part);
      }
    } catch {
      JN.set(view, {
        ...JN.get(view),
        resume: true
      });
      joinShow(view, 'read');
      return joinSay(view, t(TA.partial, {
        done: done.map(k => t(TA.part[k])).join(', ') || '—',
        todo: todo.map(x => x[0]).filter(k => !done.includes(k)).map(k => t(TA.part[k])).join(', ')
      }));
    }
    if (site) await companySiteSay(env, site, v
      .code); // le site : par SON verbe, jamais dans le lot (le lanceur refuse un lot qui change `site`)
    JN.set(view, {
      ...JN.get(view),
      resume: false,
      code: v.code
    });
    view.querySelector('[data-jn-done]').textContent = t(TA.added, {
      n: v.name
    });
    joinShow(view, 'done');
    c.notify(t(TA.added, {
      n: v.name
    }), 'ok');
    return airlineLive(env);
  }
  /** Le presse-papiers lu par frame/lib/clipboard.js (readClipboard, chargé à la demande) : le HTML garde l'état, le texte (sinon le HTML) va dans la zone, jamais inséré en HTML ; rien de lisible (refus, vide, trop grand) : « collez d'abord la page ». */
  async function joinClip(env) {
    const {
      view,
      t
    } = env;
    let html = '',
      text = '';
    try {
      ({
        html,
        text
      } = await (await import(new URL('frame/lib/clipboard.js', ROOT).href)).readClipboard());
    } catch {
      html = text = '';
    }
    if (!html && !text) return joinSay(view, t(TA.jnEmpty));
    JN.set(view, {
      ...JN.get(view),
      html
    });
    view.querySelector('[data-f="jn-page"]').value = (text || html).slice(0, 2e6);
    return joinNext(env);
  }
  /** « Rester ici » : l'assistant se vide et revient à la page. */
  function joinReset(view) {
    const w = view.querySelector('[data-join]');
    if (!w) return;
    for (const i of w.querySelectorAll('input[data-f], textarea')) i.value = '';
    for (const i of w.querySelectorAll('[data-jn-net]')) i.checked = false;
    const sog = w.querySelector('input[name="jn-kind"][value="sog"]');
    if (sog) sog.checked = true;
    JN.set(view, {});
    joinSay(view, '');
    w.style.minHeight = '';
    joinShow(view, 'site');
    w.style.minHeight = '';
  }
  // par vue : ce que la dernière lecture a rendu (lignes, module des catégories, langue, choix possible, compagnie courante), pour repeindre la fiche sans relire
  const AIR = new WeakMap();
  /** « 3 appareils », « 1 appareil » : le nombre et le nom accordé (TA.noun) dans la langue de l'écran. */
  function nounText(view, key, n) {
    const A = AIR.get(view),
      i = Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(A?.lang || 'fr')),
      forms = TA.noun[key][i];
    return `${n} ${A?.PL ? A.PL.plural(A.lang, n, forms) : forms[1]}`;
  }
  /** Met la liste à jour SANS la redessiner : une ligne dont le HTML est inchangé garde son nœud (le focus, la hauteur, rien ne bouge) ; seule une ligne qui change est remplacée, une ligne nouvelle insérée, une ligne disparue retirée. */
  function paintRows(box, rows, t, can, CL, aircraft) {
    const metaSpan = m => `<span class="f-muted" data-co-meta>${esc(m)}</span></label>`;
    const keys = new Set(rows.map(r => r.code));
    for (const n of [...box.children])
      if (!keys.has(n.dataset.airline)) n.remove();
    rows.forEach((r, i) => {
      const [head, meta] = airlineRowParts(r, t, can, CL, aircraft),
        html = head + metaSpan(meta),
        cur = box.children[i];
      if (cur && cur.dataset.airline === r.code && cur.__html === html) return;
      // la même ligne dont seul le texte gris change (les détails arrivent) : le texte est remplacé EN PLACE, rien ne bouge et le bouton radio garde son focus
      if (cur && cur.dataset.airline === r.code && cur.__head === head) {
        cur.querySelector('[data-co-meta]').textContent = meta;
        cur.__html = html;
        return;
      }
      const tpl = document.createElement('template');
      tpl.innerHTML = html;
      const n = tpl.content.firstElementChild;
      n.__html = html;
      n.__head = head;
      if (cur && cur.dataset.airline === r.code) cur.replaceWith(n);
      else box.insertBefore(n, cur || null);
    });
  }
  /** La compagnie courante : le bouton radio coché et `data-current` sur sa ligne, rien d'autre ne change. */
  function markCurrent(view, now) {
    for (const row of view.querySelectorAll('[data-airlines] [data-airline]')) {
      const on = row.dataset.airline === now;
      row.toggleAttribute('data-current', on);
      row.querySelector('input').checked = on;
    }
  }
  /** Repeint la fiche de la compagnie choisie d'après la dernière lecture ; le nœud n'est touché que si son HTML change, et le focus d'un bouton radio du genre est rendu. */
  function paintFiche(env) {
    const {
      view,
      t
    } = env, host = view.querySelector('[data-airline-fiche]'), s = AIR.get(view);
    if (!host || !s) return;
    const html = airlineFicheHtml(s.rows.find(r => r.code === s.now), s.CL, s.lang, t, env.focus === 'company');
    if (host.__html === html) return;
    const kind = document.activeElement?.closest?.('[data-airline-fiche]') ? document.activeElement.dataset?.kind : '';
    host.innerHTML = html;
    host.__html = html;
    if (kind) host.querySelector(`[data-kind="${kind}"]`)?.focus();
  }
  /** Dit un message sous la fiche (vide : l'efface). */
  function ficheSay(env, text) {
    const m = env.view.querySelector('[data-fiche-msg]');
    if (m) m.textContent = text || '';
  }
  /** Lit les compagnies et peint : la liste à boutons radio (sans redessin des lignes inchangées), la compagnie courante, sa fiche ; la migration et la note comme avant. Le choix passe par FrameData.setAirline, absent : boutons gris et dit. */
  async function airlineLive(env) {
    const {
      view,
      t,
      FD
    } = env,
    box = view.querySelector('[data-airlines]');
    if (!box) return;
    const lang = env.t(['fr', 'en', 'de',
        'es'
      ]), // la langue de l'écran : le texte de la ligne qui lui correspond (le contexte n'en donne pas toujours la fonction)
      token = (view.__airToken = (view.__airToken || 0) + 1), // une lecture plus récente (un geste vient d'écrire) reprend la main
      libs = Promise.all([catLib(), plLib()]), // les deux modules se chargent pendant les lectures, jamais l'un après l'autre
      can = typeof FD.setAirline === 'function',
      // la compagnie courante se lit en même temps que la liste, mais la liste ne l'attend pas (elle lit les réglages de la compagnie : lente sur un appareil lent)
      nowP = typeof FD.airline === 'function' ? Promise.resolve(FD.airline()).then(a => String(a?.code || '')).catch(() => '') : Promise
      .resolve(''),
      // 1) la liste se dessine aussitôt (SOG-0218) : l'index seul, la ligne grise vient après
      index = await readAirlineList(FD);
    if (!view.isConnected || token !== view.__airToken) return;
    const prev = AIR.get(view),
      // la compagnie courante connue sans attendre : celle du dessin précédent, sinon celle que le cadre a déjà lue
      now0 = prev?.now || String(env.c?.airline?.code || ''),
      quick = prev?.rows?.length && prev.token !== undefined ? prev.rows.filter(r => r.code === PERSO || index.list.some(a => a.code ===
        r.code)) : quickRows(index.list, t);
    // les lignes déjà lues le restent (un nouveau dessin ne les vide pas) ; celles que la liste a de plus sont sans détail
    const first = quickRows(index.list, t).map(r => quick.find(q => q.code === r.code) || r);
    AIR.set(view, {
      rows: first,
      CL: prev?.CL || null,
      PL: prev?.PL || null,
      lang,
      now: now0,
      token
    });
    WZ_ENV.set(view, env);
    wizardWire(view);
    paintRows(box, first, t, can, prev?.CL || null, n => nounText(view, 'aircraft', n));
    markCurrent(view, now0);
    paintAirlineNotes(env, index.list, can);
    // la place gardée (règle 22) n'est JAMAIS gardée pour toujours (SOG-0361) : si les détails tardent (un dépôt qui attend sa limite de requêtes), elle est rendue au bout de 3 s au plus ; une fiche qui arrive ensuite pousse ce qui est dessous une fois
    const settle = () => {
        for (const h of [box, view.querySelector('[data-airline-fiche]')]) h?.setAttribute('data-settled', '');
      },
      late = setTimeout(settle, 3000);
    // 2) les détails de chaque compagnie (et les deux modules) : la ligne grise, la fiche de la compagnie choisie
    let got = null;
    try {
      got = await Promise.all([readAirlines(FD, t, index), libs, nowP]);
    } catch {
      got = null; // la lecture a échoué : la liste d'après l'index reste, la place est rendue
    }
    clearTimeout(late);
    if (!view.isConnected || token !== view.__airToken) return;
    if (!got) return settle();
    const [rows, [CL, PL], now] = got;
    AIR.set(view, {
      rows,
      CL,
      PL,
      lang,
      now,
      token
    });
    wizardKindNames(view, CL, t);
    paintRows(box, rows, t, can, CL, n => nounText(view, 'aircraft', n));
    markCurrent(view, now);
    paintFiche(env);
    // la lecture est finie : la place gardée (règle 22) est rendue quand la liste ou la fiche reste vide (aucune compagnie choisie : SOG-0320)
    settle();
  }
  /** La migration (seulement sur le poste du lanceur et tant que la compagnie d'aujourd'hui est encore à la racine de data/airline/) et la note sous la liste (le choix pas encore possible, ou aucune compagnie). */
  function paintAirlineNotes(env, list, can) {
    const {
      view,
      t
    } = env, mig = view.querySelector('[data-mig]');
    if (mig) {
      const L = env.L && !env.L.lan,
        pending = L && list.some(r => r.code === 'default');
      mig.hidden = !pending;
      if (pending && !mig.firstChild) mig.innerHTML = migHtml(env);
    }
    const note = view.querySelector('[data-airline-note]'),
      n = list.length + 1;
    if (note) {
      note.hidden = can && n > 1 && list.length > 0;
      note.textContent = !can ? t(TA.unavailable) : list.length ? '' : t(TA.none);
    }
  }
  /** Lance airline/migrate sur le lanceur du poste et attend sa fin (quelques secondes) : le résultat (objet) ou null (pas de lanceur, pas de réponse, travail en échec). */
  async function runMigrate(c, args) {
    const r = await c.launcherRequest('regen/job', {
      json: {
        set: 'airline',
        verb: 'migrate',
        args
      }
    }).catch(() => null);
    const id = r?.body?.job;
    if (!id || r.status >= 400) return null;
    for (let i = 0; i < 40; i++) {
      await new Promise(ok => setTimeout(ok, 400));
      const st = (await c.launcherRequest(`regen/job?id=${encodeURIComponent(id)}`).catch(() => null))?.body;
      if (st?.state && st.state !== 'running') return st.state === 'done' && st.result && typeof st.result === 'object' ? st.result :
        null;
    }
    return null;
  }
  /** Le résultat du lanceur lu en liste fermée (audit 157) : { ok, code, name, files: [{ name, bytes }], reason }. */
  const migResult = r => ({
    ok: r?.ok === true,
    code: typeof r?.code === 'string' && AIRLINE_CODE.test(r.code) ? r.code : '',
    name: typeof r?.name === 'string' ? r.name.slice(0, 80) : '',
    files: (Array.isArray(r?.files) ? r.files : []).filter(f => MIG_FILES.includes(f?.name)).slice(0, 3).map(f => ({
      name: f.name,
      bytes: Number.isInteger(f.bytes) && f.bytes >= 0 ? Math.min(f.bytes, 1e9) : 0
    })),
    reason: typeof r?.reason === 'string' && Object.hasOwn(TA.migWhy, r.reason) ? r.reason : r ? '' : 'none',
    site: r?.site === 'confirmed' ? 'confirmed' : 'none' // fermé : 'confirmed' | 'none' (tout autre mot est 'none')
  });
  /** Le bloc de migration (compagnie encore à la racine de data/airline/ : « default » dans la liste du cadre) : un code facultatif, « Voir ce qui serait fait », puis « Migrer ». */
  function migHtml(env) {
    const {
      t,
      fld
    } = env;
    return `<p class="f-muted">${esc(t(TA.migHint))}</p>${fld('mig-code', TA.migCode, '')}<div class="f-row"><button type="button" data-act="companyPlan">${esc(t(TA.migPlan))}</button></div><div data-mig-plan></div><p class="f-msg" data-msg></p>`;
  }
  /** Après une migration RÉELLE dont l'hôte confirmé n'a pas suivi : si la compagnie migrée a un site, une note d'information dit qu'il reste à confirmer. Une LECTURE du site, à part de `airlineRun`
   *  (qui écrit d'autres fichiers) : la garde de l'écriture du site (K2804) ne doit pas y voir un écrivain. La phrase est celle du cadre (UNE source, frame/lib/need_words.js, avec le geste qui confirme) ;
   *  aucune copie ici ; Réglages n'a pas le ctx des modules (`needSiteConfirm`), il lit la fonction comme la synthèse (sync_summary.js). */
  async function siteToConfirmSay(env, res) {
    const {
      t,
      FD,
      c
    } = env;
    if (res.site !== 'none') return;
    const set = await airlineData(FD).get(`airline/${res.code}/settings.json`, {
      wait: true
    }).catch(() => null);
    const need = typeof set?.site === 'string' && set.site ? window.FrameNeedWords?.siteConfirmFor(t, !!c.launcher?.()?.lan) : null;
    if (need?.text) c.notify(need.text, 'info');
  }
  /** Les gestes de la carte : « Choisir » (FrameData.setAirline(code), le code revérifié) et « Ajouter » (nom, code, réseaux : les dossiers et l'index écrits, jamais un fichier existant écrasé). */
  async function airlineRun(env, act, b) {
    const {
      t,
      FD,
      c,
      card,
      val,
      say,
      again
    } = env;
    if (act === 'companyChoose') {
      const code = b.dataset.code || '';
      if (!(AIRLINE_CODE.test(code) || code === PERSO) || typeof FD.setAirline !== 'function') return;
      // le choix s'applique à l'appui : seuls l'état des radios et la fiche changent (aucun redessin de la liste) ; refusé (faux), la lecture dit ce qui est
      const ok = await FD.setAirline(code),
        s = AIR.get(env.view);
      if (ok === false || !s) return airlineLive(env);
      s.now = code;
      markCurrent(env.view, code);
      return paintFiche(env);
    }
    if (act === 'companyKind' || act === 'companyTheme') {
      const code = b.dataset.code || '';
      if (!AIRLINE_CODE.test(code)) return;
      if (act === 'companyKind') {
        const k = KINDS.includes(b.dataset.kind) ? b.dataset.kind : '';
        if (!k) return;
        if (!await writeKind(env, code, k)) {
          // le radio a changé d'état pour rien : la fiche se repeint d'après la dernière lecture, puis le dit
          const host = env.view.querySelector('[data-airline-fiche]');
          if (host) host.__html = '';
          paintFiche(env);
          return ficheSay(env, t(TA.failed));
        }
        c.notify(t(TA.kindSaved), 'ok');
        return airlineLive(env);
      }
      // un thème coché ou décoché : les cases de la fiche sont le nouveau choix (au moins un) ; themes.json est écrit, `added` gardé
      return themeWrite(env, code, (d, CL) => {
        d.chosen = [...env.view.querySelectorAll('[data-airline-fiche] [data-themes] input[data-theme]')].filter(i => i.checked)
          .map(i => i.dataset.theme);
        return '';
      }, true);
    }
    if (act === 'companyThemeAdd' || act === 'companyThemeDel' || act === 'companyThemeLetter' || act === 'companySeriesAdd' || act ===
      'companySeriesDel') {
      const code = b.dataset.code || '',
        root = card('company');
      if (!AIRLINE_CODE.test(code)) return;
      if (act === 'companyThemeDel') {
        const id = b.dataset.theme || '';
        return themeWrite(env, code, d => {
          d.added.themes = d.added.themes.filter(x => x.id !== id);
          delete d.added.series[id];
          d.chosen = d.chosen.filter(x => x !== id);
          return '';
        });
      }
      if (act === 'companySeriesDel') {
        const id = b.dataset.theme || '',
          value = b.dataset.series || '';
        return themeWrite(env, code, d => {
          d.added.series[id] = (d.added.series[id] || []).filter(x => x.value !== value);
          if (!d.added.series[id].length) delete d.added.series[id];
          return '';
        });
      }
      // la lettre d'une famille : une lettre A-Z, jamais prise (la table, M, D, X, une autre famille ajoutée) ; relue dans le fichier au moment d'écrire
      const letterRule = (d, CL, letter, said, keepId = '') => {
        const taken = CL.takenLetters(d),
          free = CL.freeLetters(d, keepId);
        if (!/^[A-Z]$/.test(letter)) return 'themeLetterBad';
        if (!taken.has(letter) || free.includes(letter)) return '';
        said.l = letter;
        said.free = free.join(' ');
        return free.length ? 'themeLetterTaken' : 'themeLetterNone';
      };
      if (act === 'companyThemeLetter') {
        const id = b.dataset.theme || '',
          letter = val(`th-letterof-${code}-${id}`, root).trim().toUpperCase(),
          said = {};
        return themeWrite(env, code, (d, CL) => {
          const own = d.added.themes.find(x => x.id === id);
          if (!own) return 'failed';
          const why = letterRule(d, CL, letter, said, id);
          if (why) return why;
          own.letter = letter;
          return '';
        }, false, said);
      }
      if (act === 'companyThemeAdd') {
        const short = txt().foldAlnum(val(`th-short-${code}`, root)),
          name = themeText(val(`th-name-${code}`, root));
        if (!/^[A-Z][A-Z0-9]{1,7}$/.test(short) || !name || name.length > 40) return ficheSay(env, t(TA.themeBad));
        const letter = val(`th-letter-${code}`, root).trim().toUpperCase(),
          said = {};
        return themeWrite(env, code, (d, CL) => {
          if (CL.THEMES.some(x => x.id === short || x.short === short) || d.added.themes.some(x => x.id === short || x.short ===
              short)) return 'themeDup';
          if (d.added.themes.length >= CL.ADDED_MAX.themes) return 'themeFull';
          const why = letterRule(d, CL, letter, said);
          if (why) return why;
          d.added.themes.push({
            id: short,
            short,
            labels: [name, name, name, name],
            letter
          });
          d.chosen.push(short);
          return '';
        }, false, said);
      }
      // une série ajoutée à un thème : la valeur est le nom sans accent (la forme permise du fichier), le libellé est le nom tel que saisi, recopié dans les quatre langues
      const theme = root.querySelector(`[data-f="sr-theme-${code}"]`)?.value || '',
        name = themeText(val(`sr-name-${code}`, root)),
        value = txt().stripMarks(name).replace(/[^A-Za-z0-9 _.\/()-]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 40);
      if (!name || name.length > 40 || !/^[A-Za-z0-9][A-Za-z0-9 _.\/()-]{0,39}$/.test(value)) return ficheSay(env, t(TA.seriesBad));
      return themeWrite(env, code, (d, CL) => {
        const known = new Set([...(CL.themeOf(theme)?.series || []).map(x => x.value), ...(d.added.series[theme] || []).map(x => x
          .value)].map(x => x.toLowerCase()));
        if (!CL.themeOf(theme) && !d.added.themes.some(x => x.id === theme)) return 'failed';
        if (known.has(value.toLowerCase())) return 'seriesDup';
        if ((d.added.series[theme] || []).length >= CL.ADDED_MAX.seriesPerTheme) return 'seriesFull';
        (d.added.series[theme] ||= []).push({
          value,
          labels: [name, name, name, name]
        });
        return '';
      });
    }
    if (act === 'companyPlan' || act === 'companyMigrate') {
      const root = card('onboard') || card('company'),
        out = root.querySelector('[data-mig-plan]'),
        typed = val('mig-code', root),
        // le message de la migration se dit dans son propre bloc (celui de « Créer une compagnie » est replié)
        migSay = text => {
          const m = root.querySelector('[data-mig] [data-msg]');
          if (m) {
            m.textContent = text || '';
            m.dataset.kind = 'err';
          }
        };
      if (typed && !AIRLINE_CODE.test(typed)) return migSay(t(TA.badCode));
      const dry = act === 'companyPlan',
        res = migResult(await runMigrate(c, {
          dry,
          ...(typed ? {
            code: typed
          } : {})
        }));
      if (dry && res.ok && res.code) {
        out.innerHTML = `<p>${esc(t(TA.migPlanned, { n: res.name, c: res.code }))}</p><ul>${res.files.map(f => `<li>${esc(t(TA.migFile, { f: f.name, b: f.bytes }))}</li>`).join('')}</ul><p class="f-muted">${esc(t(TA.migFleet))}</p>
          <div class="f-row"><button type="button" class="primary" data-act="companyMigrate">${esc(t(TA.migGo, { c: res.code }))}</button></div>`;
        const field = root.querySelector('[data-f="mig-code"]');
        if (field) field.value = res.code;
        return migSay('');
      }
      if (!dry && res.ok) {
        c.notify(t(TA.migDone, {
          c: res.code
        }), 'ok');
        // l'hôte confirmé n'a pas suivi et la compagnie a un site : il reste à confirmer (rien à dire sans site, ni pour un simple plan)
        await siteToConfirmSay(env, res);
        return again();
      }
      if (out) out.innerHTML = '';
      return migSay(t(TA.migWhy[res.reason || 'failed']));
    }
    if (act === 'companyNext' || act === 'companyBack') return wizardMove(env, act === 'companyNext' ? 1 : -1);
    if (act === 'companyAdd' || act === 'companyResume') return createAirline(env, act === 'companyResume');
    if (act === 'companyStay') return wizardReset(env.view);
    if (act === 'companyJnClip') return joinClip(env);
    if (act === 'companyJnNext') return joinNext(env);
    if (act === 'companyJnBack') return joinShow(env.view, 'site');
    if (act === 'companyJnGo' || act === 'companyJnResume') return joinGo(env, act === 'companyJnResume');
    if (act === 'companyJnStay') return joinReset(env.view);
    if (act === 'companyJnFly') {
      const code = JN.get(env.view)?.code || '';
      if (AIRLINE_CODE.test(code) && typeof FD.setAirline === 'function') await FD.setAirline(code);
      joinReset(env.view);
      location.hash = '#missions';
    }
    if (act === 'companyWzSheet') return wizardSheetPick(env, b.dataset.id || '');
    if (act === 'companyWzReg') return wizardRegAdd(env);
    if (act === 'companyWzRegDel') {
      b.closest('li')?.remove();
      return wizardFleetPaint(env.view, env.t);
    }
    if (act === 'companyWzLater') return wizardMove(env, 1);
    if (act === 'companyAdopt') {
      const code = b.closest('[data-adopt]')?.dataset.code || '';
      if (!AIRLINE_CODE.test(code) || code === PERSO) return;
      const ad = airlineData(FD),
        list = airlineList(await ad.get(INDEX, {
          wait: true
        }).catch(() => null)),
        mine = await ad.get(`airline/${code}/settings.json`, {
          wait: true
        }).catch(() => null);
      if (!mine || typeof mine !== 'object') return wizardSay(env.view, t(TA.failed));
      if (!list.some(a => a.code === code)) {
        const name = typeof mine.name === 'string' && mine.name.trim() ? mine.name.replace(/[\p{Cc}\p{Zl}\p{Zp}<>]/gu, ' ').trim()
          .slice(0, 60) : code;
        try {
          await ad.put(INDEX, {
            schema: 1,
            airlines: [...list, {
              code,
              name
            }],
            updated_at: now(),
            by: env.id?.trigram || ''
          });
        } catch {
          return wizardSay(env.view, t(TA.failed));
        }
        c.notify(t(TA.adopted, {
          n: name
        }), 'ok');
      }
      WZ_ADOPT.delete(env.view);
      wizardSay(env.view, '');
      return airlineLive(env);
    }
    if (act === 'companyFly') {
      // « Voler pour cette compagnie » : la compagnie devient la courante, puis Missions
      const code = WZ.get(env.view)?.code || '';
      if (AIRLINE_CODE.test(code) && typeof FD.setAirline === 'function') await FD.setAirline(code);
      wizardReset(env.view);
      location.hash = '#missions';
    }
  }

  (window.SogSettingsParts ||= {}).airline = {
    acts: ['companyChoose', 'companyAdd', 'companyNext', 'companyBack', 'companyResume', 'companyStay', 'companyFly',
      'companyJnClip', 'companyJnNext', 'companyJnBack', 'companyJnGo', 'companyJnResume', 'companyJnStay', 'companyJnFly',
      'companyWzSheet', 'companyWzReg', 'companyWzRegDel', 'companyWzLater', 'companyAdopt', 'companyPlan',
      'companyMigrate', 'companyKind', 'companyTheme', 'companyThemeAdd', 'companyThemeDel', 'companyThemeLetter', 'companySeriesAdd',
      'companySeriesDel'
    ],
    html: airlineHtml,
    onboard: onboardHtml,
    live: airlineLive,
    list: airlineList,
    run: airlineRun
  };
  (window.SogSettingsParts ||= {}).access = {
    acts: ['access', 'test', 'cut', 'sync', 'syncUnsent'],
    expiresHtml,
    syncHtml,
    live,
    run,
    companySiteSay
  };
})();
