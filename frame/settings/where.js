(() => {
  'use strict';
  // V3 — Réglages, la carte « Où vivent vos données » (SOG-0926, maquette validée par l'ergonome et par l'utilisateur) : UNE carte à la place des deux cartes Usages et Accès. Les cases d'usage, la phrase qui dit où vivent les données,
  // puis — dès qu'un échange est coché ou qu'un accès est réglé — le dépôt, la branche et le jeton de l'appareil. Le jeton se dit par UNE ligne d'état (jamais sa valeur) : « Jeton enregistré · expire le 9 janvier (dans 28 jours) » ;
  // à cinq jours de l'échéance ou une fois expiré, le champ du nouveau jeton est déjà ouvert (toucher l'alerte de « État », coller, « Enregistrer »). Rien ici n'écrit : access.js reçoit les gestes (access, test, cut) ; ce fichier dessine
  // la carte (sans lanceur ; avec un lanceur, launcher.js pose les mêmes cases puis sa propre phrase) et ouvre les champs fermés (editRepo, editToken).
  const {
    esc,
    T,
    link
  } = window.SogSettingsKit;

  Object.assign(T, {
    where: ['Où vivent vos données', 'Where your data lives', 'Wo Ihre Daten liegen', 'Dónde viven sus datos'],
    editRepo: ['Modifier le dépôt', 'Change the repository', 'Repository ändern', 'Cambiar el repositorio'],
    addRepo: ['Ajouter l’accès à un dépôt, pour lire les bases publiées', 'Add access to a repository, to read the published bases',
      'Zugang zu einem Repository hinzufügen, um die veröffentlichten Datenbanken zu lesen',
      'Añadir el acceso a un repositorio, para leer las bases publicadas'
    ],
    replaceToken: ['Remplacer le jeton', 'Replace the token', 'Token ersetzen', 'Sustituir el token'],
    newToken: ['Nouveau jeton', 'New token', 'Neues Token', 'Nuevo token'],
    newTokenPh: ['collez le nouveau jeton', 'paste the new token', 'neues Token einfügen', 'pegue el nuevo token'],
    tokenLapsed: ['Jeton expiré', 'Token expired', 'Token abgelaufen', 'Token caducado'],
    tokenCreate: ['Créer un jeton chez {p}', 'Create a token at {p}', 'Token bei {p} erstellen', 'Crear un token en {p}'],
    rightsGitlab: ['rôle Developer, portée api', 'Developer role, api scope', 'Rolle Developer, Umfang api',
      'rol Developer, alcance api'
    ],
    rightsGithub: ['case « repo » (jeton classique) ou « Contents » en lecture et écriture (grain fin)',
      '“repo” box (classic token) or “Contents” read and write (fine-grained)',
      'Kästchen „repo“ (klassisches Token) oder „Contents“ lesen und schreiben (feingranular)',
      'casilla «repo» (token clásico) o «Contents» lectura y escritura (grano fino)'
    ],
    keptHint: ['Gardé sur cet appareil seulement, jamais réaffiché ; ne le collez dans aucun message.',
      'Kept on this device only, never shown again; never paste it in a message.',
      'Nur auf diesem Gerät gespeichert, nie wieder angezeigt; in keine Nachricht einfügen.',
      'Guardado solo en este dispositivo, nunca se vuelve a mostrar; no lo pegue en ningún mensaje.'
    ],
    projectHint: ['Le nouveau jeton vient de l’administrateur de la compagnie (jeton de projet : rôle Developer, portée api).',
      'The new token comes from the airline administrator (project token: Developer role, api scope).',
      'Das neue Token kommt vom Administrator der Fluggesellschaft (Projekttoken: Rolle Developer, Umfang api).',
      'El nuevo token lo da el administrador de la compañía (token de proyecto: rol Developer, alcance api).'
    ]
  });

  /** Le fournisseur de l'accès (github, gitlab) : celui de l'accès réglé, sinon celui de la configuration reçue. */
  const providerOf = env => window.SogConfig.kind(env.gh?.provider ? env.gh : env.jd || {});
  /** Le nom montré d'un fournisseur (GitHub, GitLab), de la table fermée des fournisseurs. */
  const labelOf = p => window.SogConfig.PROVIDER_TABLE[p].label;
  /** Le nom du fournisseur de l'accès de cet appareil, pour les phrases d'alerte du jeton (la bannière de tête des Réglages, la ligne d'« État »). */
  const providerName = env => window.SogConfig ? labelOf(providerOf(env)) : 'GitHub';

  /** Les cases d'usage et la phrase qui dit où vivent les données (« Seul sur cet appareil… », « Échange par le dépôt GitLab acme/data. ») : le haut de la carte, avec ou sans lanceur. Une phrase qui nomme le fournisseur le nomme juste. */
  function usagesBlock(env) {
    const {
      t,
      us,
      L,
      remote,
      exchange,
      gh
    } = env;
    const how = !exchange ? t(L?.data ? T.aloneLauncher : T.alone) : L?.data ? t(T.viaLauncher, {
      g: t(!L.dataGit ? T.viaLauncherNoGit : remote && !remote.url ? T.viaLauncherNoRemote : T.viaLauncherGit)
    }) : gh ? t(T.viaGithub, {
      p: labelOf(providerOf(env)),
      r: gh.repo
    }) : t(T.viaNone);
    const chk = (k, row, dis) => `<label class="f-check"><input type="checkbox" data-u="${k}" ${us[k] ? 'checked' : ''} ${dis ? 'disabled' : ''}>${esc(t(row))}</label>`;
    return `<p><b>${esc(how)}</b></p><p class="f-muted">${esc(t(T.usagesHint))}</p>
      ${chk('devices', T.devices)}${chk('users', T.users)}${chk('backend', T.backend, true)}${us.users && L?.data && !remote?.url ? `<p class="f-warn">${esc(t(T.needRemote))}</p>` : ''}`;
  }

  /** Ce que la date gardée dit du jeton enregistré : { level ('' sans date, ok, soon, urgent, expired), line (la phrase de la ligne : « Jeton enregistré · expire le … »), warn (la date se lit en alerte) } ; le jeton lui-même n'est jamais lu. */
  function tokenLine(env) {
    const {
      t
    } = env;
    const TE = window.SogSettingsKit.expiry?.(),
      own = TE?.readCache().own,
      s = own?.expiresAt ? TE.stateOf(own.expiresAt) : null;
    if (!TE) return {
      level: '',
      head: t(T.tokenSet),
      rest: '',
      warn: false
    };
    const day = s && FrameDayText.long(s.date, t),
      rest = s ? s.level === 'expired' ? t(TE.TX.cardSince, {
        d: day
      }) : t(TE.TX.cardExpires, {
        d: day,
        w: t(...TE.whenRow(s))
      }) : t(own?.declared === 'none' ? TE.TX.cardNever : TE.TX.cardUnknown);
    return {
      level: s?.level || '',
      head: t(s?.level === 'expired' ? T.tokenLapsed : TE.TX.cardSaved),
      rest,
      warn: s?.level === 'soon' || s?.level === 'urgent' || s?.level === 'expired'
    };
  }

  /** Le lien « Créer un jeton chez GitLab » : vers la page du fournisseur (table fermée : jamais une adresse saisie) ; '' quand l'hôte n'est pas un hôte public de la table. */
  function tokenLink(env, gl) {
    const {
      gh,
      t
    } = env;
    let host = 'github.com';
    if (gl) try {
      host = new URL(gh.api).host;
    } catch {
      return '';
    }
    const P = window.SogConfig.PROVIDER_TABLE[gl ? 'gitlab' : 'github'];
    if (!P.hosts.includes(host)) return '';
    const url = window.SogConfig.links({
      host,
      repo: gh.repo,
      provider: gl ? 'gitlab' : 'github'
    }).tokenNew;
    return `${link(url, t(T.tokenCreate, { p: P.label }))} ↗`;
  }

  /** La carte sans lanceur : les cases, puis (échange coché ou accès réglé) le dépôt et la branche — fermés une fois l'accès enregistré, rouverts par « Modifier le dépôt » —, la ligne du jeton, « Enregistrer » (seulement
   *  si un champ est ouvert), et en gestes secondaires « Tester » et « Couper l'accès ». Sans échange ni accès : rien dessous, sauf la porte « Ajouter l'accès à un dépôt » (lire les bases publiées). */
  function accessHtml(env) {
    const {
      t,
      gh,
      jd,
      exchange
    } = env;
    const gl = providerOf(env) === 'gitlab',
      table = window.SogConfig.PROVIDER_TABLE,
      ph = gl ? (jd && !gh ? window.SogConfig.webUrl(jd) : table.gitlab.placeholder) : table.github.placeholder,
      door = !exchange && !gh; // ni échange ni accès : tout reste fermé derrière « Ajouter l'accès à un dépôt »
    return `<div class="f-card" data-card="access"><h2>${esc(t(T.where))}</h2>${usagesBlock(env)}${door ? `<p><button type="button" class="f-door" data-act="editRepo" data-door>${esc(t(T.addRepo))}</button></p>` : ''}${box(env, gl, ph, door)}</div>`;
  }
  /** Le bas de la carte (dépôt, branche, jeton, gestes). `door` : tout est fermé derrière la porte. */
  function box(env, gl, ph, door) {
    const {
      t,
      gh,
      fld
    } = env;
    const saved = !!gh?.token,
      tk = saved ? tokenLine(env) : null,
      tokenOpen = !saved || tk.warn, // pas encore de jeton, ou une alerte : le champ est déjà ouvert
      repoOpen = !saved, // sans accès enregistré : les champs sont ouverts d'emblée ; avec, « Modifier le dépôt » les ouvre
      kind = gl ? window.SogSettingsKit.expiry?.()?.readCache().own?.kind || '' :
      'personal', // un jeton GitHub est toujours celui d'une personne
      hostLink = saved && kind === 'personal' ? tokenLink(env, gl) : '',
      rights = `${esc(t(gl ? T.rightsGitlab : T.rightsGithub))}. ${esc(t(T.keptHint))}`,
      hint = !saved ? esc(t(gl ? T.tokenHintGl : T.tokenHint)) : kind === 'personal' ? `${hostLink ? `${hostLink} · ` : ''}${rights}` : `${esc(t(T.projectHint))} ${esc(t(T.keptHint))}`,
      declared = !gl ? window.SogSettingsParts.access.expiresHtml(env) :
      '', // GitHub : la date d'expiration n'est pas lisible par une page, l'utilisateur la déclare (facultatif)
      saveOpen = repoOpen || tokenOpen || !!declared;
    return `<div data-where${door ? ' hidden' : ''}>
      ${saved ? `<p><button type="button" class="f-door" data-act="editRepo">${esc(t(T.editRepo))}</button></p>` : ''}
      <div data-repo-box${repoOpen ? '' : ' hidden'}>${fld('repo', gl ? T.repoGl : T.repo, window.SogConfig.repoField(gh), { ph })}<p class="f-warn" data-repo-warn hidden></p><p class="f-muted" data-repo-provider aria-live="polite"></p>${fld('branch', T.branch, gh?.branch || 'main')}</div>
      ${saved ? `<div data-token-line${tk.warn ? ' data-warn' : ''} style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px 10px;margin:10px 0 6px"><span style="min-width:0;overflow-wrap:anywhere"><b>${esc(tk.head)}</b> · <span${tk.warn ? ` class="${tk.level === 'expired' || tk.level === 'urgent' ? 'f-err' : 'f-warn'}"` : ''}>${esc(tk.rest)}</span></span>${tokenOpen ? '' : `<button type="button" data-act="editToken" style="flex:none;margin-left:auto">${esc(t(T.replaceToken))}</button>`}</div>` : ''}
      <div data-token-box${tokenOpen ? '' : ' hidden'}>${fld('token', saved ? T.newToken : T.token, '', { type: 'password', ph: saved ? t(T.newTokenPh) : '' })}<p class="f-muted" data-token-hint>${hint}</p></div>
      ${declared}<p class="f-msg" data-msg></p>
      <div data-save-row${saveOpen ? '' : ' hidden'}><div class="f-row"><button type="button" class="primary" data-act="access">${esc(t(T.save))}</button></div></div>
      <div class="f-row" data-secondary style="margin-top:12px"><button type="button" data-act="test">${esc(t(T.test))}</button>${gh ? `<button type="button" data-act="cut">${esc(t(T.cut))}</button>` : ''}</div></div>`;
  }

  /** Ouvre ce qui est fermé : la porte « Ajouter l'accès à un dépôt » (tout), « Modifier le dépôt » (dépôt et branche), « Remplacer le jeton » (le champ) ; « Enregistrer » apparaît avec le premier champ ouvert. */
  function run(env, act, b, e) {
    e?.preventDefault?.();
    const card = env.card('access'),
      show = sel => card.querySelectorAll(sel).forEach(n => n.removeAttribute('hidden'));
    if (b.hasAttribute('data-door')) {
      show('[data-where]');
      show('[data-repo-box]');
      show('[data-token-box]');
    } else if (act === 'editRepo') show('[data-repo-box]');
    else show('[data-token-box]');
    show('[data-save-row]');
    // ce qui vient de s'ouvrir n'a plus sa porte : le lien ou le bouton qui l'ouvrait s'efface, le premier champ ouvert prend le foyer
    (b.closest('p') || b).remove();
    card.querySelector(act === 'editToken' ? '[data-f="token"]' : '[data-f="repo"]')?.focus();
  }

  (window.SogSettingsParts ||= {}).where = {
    acts: ['editRepo', 'editToken'],
    usagesBlock,
    providerName,
    accessHtml,
    run
  };
})();
