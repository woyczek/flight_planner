(() => {
  'use strict';
  // V3 — Réglages, les cartes de l'appareil (frame/settings/SPEC.md § 8) : un constructeur par carte, `(env) → html`, vide quand la carte n'est pas montrée à ce niveau ou pour cette adresse.
  // Il dessine seulement : aucun écouteur, aucune écriture, aucun appel du lanceur ; settings.js les ordonne et les pose, actions.js reçoit les gestes.
  const {
    esc,
    T
  } = window.SogSettingsKit;

  /** Carte « Configuration reçue » quand l'adresse #settings?config=… est refusée : le message et « Fermer » ; vide sans erreur. */
  const refused = env => {
    const {
      t,
      inErr
    } = env;
    if (inErr) return `<div class="f-card" data-card="cfg"><h2>${esc(t(T.cfgTitle))}</h2><p class="f-msg" data-kind="err">${esc(inErr)}</p>
      <div class="f-row"><button type="button" data-act="cfgCancel">${esc(t(T.close))}</button></div></div>`;
    return '';
  };
  /** Carte « Rejoindre la compagnie » à reprendre quand l'assistant est en cours ; vide sinon. */
  const joinResume = env => {
    const {
      t,
      join,
      access
    } = env;
    if (join.cfg && !join.finished && !join.quit) {
      const steps = SogJoin.stepsFor(access, join.cfg?.data);
      return `<div class="f-card" data-card="joinresume"><h2>${esc(t(SogJoin.T.title))}</h2><p>${esc(t(T.joinResume, { n: Math.max(1, steps.indexOf(join.step) + 1), m: steps.length }))}</p>
        <div class="f-row"><a class="f-btn primary" href="#settings?join=1">${esc(t(T.joinGo))}</a></div></div>`;
    }
    return '';
  };
  /** Carte de reprise des réglages de la V2 (une fois) ; vide sans réglages à reprendre. */
  const v2Import = env => {
    const {
      t,
      v2
    } = env;
    if (v2) return `<div class="f-card" data-card="v2"><h2>${esc(t(T.v2))}</h2><p class="f-muted">${esc(t(T.v2Intro))}</p>
      <ul>${Object.entries(v2.identity).map(([k, v]) => `<li>${esc(t(T.pair, { k: t(T[k]) }))} <b>${esc(v)}</b></li>`).join('')}${v2.access ? `<li>${esc(t(T.v2Access, { r: v2.access.repo, b: v2.access.branch }))}</li>` : ''}</ul>
      <div class="f-row"><button type="button" class="primary" data-act="v2take">${esc(t(T.v2Take))}</button><button type="button" data-act="v2no">${esc(t(T.v2No))}</button></div></div>`;
    return '';
  };
  /** Carte Identité : trigramme et identifiants de réseau. */
  const identity = env => {
    const {
      t,
      id,
      us,
      fld
    } = env;
    return `<div class="f-card" data-card="identity"><h2>${esc(t(T.identity))}</h2><p class="f-muted">${esc(t(T.identityHint))}</p>
      ${fld('trigram', T.trigram, id.trigram, { cap: true, ph: 'ABC' })}${fld('ivao', T.ivaoVid, id.ivao, { mode: 'numeric' })}${fld('vatsim', T.vatsim, id.vatsim, { mode: 'numeric' })}${fld('simbrief', T.simbrief, id.simbrief)}
      ${us.users && !id.trigram ? `<p class="f-warn">${esc(t(T.needTrigram))}</p>` : ''}<p class="f-msg" data-msg></p>
      <div class="f-row"><button type="button" class="primary" data-act="identity">${esc(t(T.save))}</button></div></div>`;
  };
  /** Carte Affichage (SOG-0320, la maquette validée) : UNE carte de pastilles — le niveau d'usage (trois pastilles, la phrase du seul niveau choisi dessous : le menu suit aussitôt), l'apparence (les noms des designs de cet appareil), le ton (automatique,
   *  jour, nuit) — et, derrière un pli fermé, les aperçus des designs. Le cadre applique et garde le choix (ctx.saveDesign) : rien n'est écrit ici ; sans jeu de design sur cet appareil, la carte n'a que le niveau. */
  const display = env => {
    const {
      c,
      t,
      lvl,
      mods
    } = env;
    const shows = n => mods.filter(m => m.level <= n).map(m => t(m.label)).join(', ') || t(T.levelNone),
      [name, desc] = T.levels[lvl - 1] || T.levels[0],
      levelBlock = `<h3>${esc(t(T.level))}</h3><div class="f-pills" role="radiogroup" aria-label="${esc(t(T.level))}">${T.levels.map(([n], k) => `<label class="f-pill"><input type="radio" name="sogLevel" data-level="${k + 1}" ${lvl === k + 1 ? 'checked' : ''}><span>${esc(t(n))}</span></label>`).join('')}</div>
        <p class="f-muted" data-level-says title="${esc(t(T.levelShows, { m: shows(lvl) }))}"><b>${esc(t(name))}</b> — ${esc(t(desc))}</p>`;
    // la langue de l'écran (SOG-0477) : le choix enregistré sur cet appareil ; « Automatique » = la langue du navigateur ; les noms des langues sont écrits dans leur langue
    const saved = window.SogSettingsKit.savedLang(),
      langBlock = `<h3>${esc(t(T.lang))}</h3><select class="f-select" data-lang-select aria-label="${esc(t(T.lang))}">${[['auto', t(T.langAuto), ''], ['fr', 'Français', 'fr'], ['en', 'English', 'en'], ['de', 'Deutsch', 'de'], ['es', 'Español', 'es']].map(([k, n, l]) => `<option value="${k}" data-lang-pick="${k}"${l ? ` lang="${l}"` : ''}${saved === k ? ' selected' : ''}>${esc(n)}</option>`).join('')}</select>`;
    const sets = c.designs?.() || [];
    let design = '';
    if (sets.length) {
      const cur = c.design?.() || {},
        night = window.SogFrame?.theme?.resolveTone(cur.tone) ===
        'night', // SOG-0720 : la règle du ton est celle du cadre (frame/lib/theme.js)
        nameOf = id => {
          const d = sets.find(x => x.id === id);
          return d ? t(d.label) : String(id || '').replace(/^./, ch => ch.toUpperCase());
        },
        desk = cur.applied && cur.design && cur.applied !== cur.design ? `<p class="f-muted" data-design-applied>${esc(t(T.designDesk, { d: nameOf(cur.design), a: nameOf(cur.applied) }))}</p>` : '',
        on = id => (cur.applied || cur.design) === id;
      design = `<h3>${esc(t(T.appearance))}</h3><select class="f-select" data-design-select aria-label="${esc(t(T.appearance))}">${sets.map(d => `<option value="${esc(d.id)}" data-design-pick="${esc(d.id)}"${on(d.id) ? ' selected' : ''}>${esc(t(d.label))}</option>`).join('')}</select>${desk}
        <h3>${esc(t(T.tone))}</h3><div class="f-pills" role="radiogroup" aria-label="${esc(t(T.tone))}">${['auto', 'day', 'night'].map(k => `<label class="f-pill"><input type="radio" name="sogTone" data-tone-pick="${k}" ${(cur.tone || 'auto') === k ? 'checked' : ''}><span>${esc(t(T.tones[k]).replace(/\s*\(.*\)\s*$/, ''))}</span></label>`).join('')}</div>
        <details class="f-previews" data-previews><summary>${esc(t(T.previews))}</summary><div class="f-designs">${sets.map(d => `<button type="button" class="f-design" data-design-preview="${esc(d.id)}" aria-pressed="${on(d.id)}">
          <span class="f-design-thumb" data-design="${esc(d.id)}" data-tone="${night ? 'night' : 'day'}"><span class="f-design-bar"></span><span class="f-design-card">${esc(t(T.sample))}<span class="f-design-chip"></span></span></span>
          <span class="f-design-name">${esc(t(d.label))}${d.textured ? ` <span class="f-muted">· ${esc(t(T.textured))}</span>` : ''}</span></button>`).join('')}</div></details>`;
    }
    return `<div class="f-card" data-card="display"><h2>${esc(t(T.groups.display))}</h2>${levelBlock}${langBlock}${design}</div>`;
  };
  /** Carte Usages : les échanges cochés (« Seul sur cet appareil » est l'état sans échange) et la phrase qui les résume. */
  const usages = env => {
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
      r: gh.repo
    }) : t(T.viaNone);
    const chk = (k, row, dis) => `<label class="f-check"><input type="checkbox" data-u="${k}" ${us[k] ? 'checked' : ''} ${dis ? 'disabled' : ''}>${esc(t(row))}</label>`;
    return `<div class="f-card" data-card="usages"><h2>${esc(t(T.usages))}</h2><p><b>${esc(how)}</b></p><p class="f-muted">${esc(t(T.usagesHint))}</p>
      ${chk('devices', T.devices)}${chk('users', T.users)}${chk('backend', T.backend, true)}${us.users && L?.data && !remote?.url ? `<p class="f-warn">${esc(t(T.needRemote))}</p>` : ''}</div>`;
  };
  /** Carte « Repartir de zéro sur cet appareil » (SOG-0324) : UN geste qui ne vide que les copies relisibles du dépôt ; les chiffres et la confirmation viennent au clic (actions.js). Vide sans le magasin du cadre. */
  const reset = env => {
    const {
      t,
      FD,
      lvl,
      focus
    } = env;
    if (typeof FD?.cached !== 'function' || typeof FD?.evict !== 'function' || (lvl < 2 && focus !== 'reset')) return '';
    return `<div class="f-card" data-card="reset"><h2>${esc(t(T.resetTitle))}</h2><p class="f-muted">${esc(t(T.resetHint))}</p><p class="f-msg" data-msg></p>
      <div class="f-row"><button type="button" data-act="resetDevice">${esc(t(T.resetBtn))}</button></div></div>`;
  };
  /** Carte Sauvegarde (export / import des données de l'appareil) — SOG-0880 : sans échange coché, à TOUS les niveaux (le navigateur tient la seule copie) ; avec un échange, au niveau Complet seulement (les données sont aussi dans le dépôt). À Découverte : « Exporter » et « Importer (fusion) » seulement, « Remplacer par un fichier » (le seul qui écrase) à partir de Courant. */
  /** SOG-0884 : « {date} à {heure} » d'un instant, dans l'écriture de la langue (la note d'un remplacement et la liste des états gardés disent la même chose). */
  const dayOf = iso => new Date(iso).toLocaleDateString({
    fr: 'fr-FR',
    en: 'en-GB',
    de: 'de-DE',
    es: 'es-ES'
  } [(document.documentElement.lang || 'fr').slice(0, 2)] || 'fr-FR', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  });
  const momentOf = (iso, t) => {
    const at = new Date(iso),
      two = n => String(n).padStart(2, '0');
    return t(T.momentAt, {
      d: dayOf(iso),
      h: t(T.momentHour, {
        hh: two(at.getHours()),
        mm: two(at.getMinutes())
      })
    });
  };
  /** SOG-0884 : les états gardés avant un remplacement (les trois derniers), une ligne chacun — la date, le nombre de fichiers, « Exporter » ; rien s'il n'y en a pas. */
  const archivesList = env => {
    const {
      t,
      archives
    } = env;
    if (!archives?.length) return '';
    const say = window.SogSettingsKit.agreeT(t);
    // une ligne par archive ; à droite, le symbole d'export (sans mot : on ne le confond pas avec « Exporter (un fichier) »), dont le nom dit de quelle archive il s'agit
    return `<div data-archives><h3>${esc(t(T.archivesTitle))}</h3>${archives.map(a => {
      const when = momentOf(a.at, t),
        name = esc(t(T.archiveExportRow, {
          m: when
        }));
      return `<div class="f-row" data-archive="${esc(a.path)}"><span>${esc(say(T.archiveRow, {
        d: when,
        n: a.counts?.docs ?? 0
      }))}</span><button type="button" data-act="archiveExport" data-path="${esc(a.path)}" aria-label="${name}" title="${name}">${env.c.icon?.('download') || ''}</button></div>`;
    }).join('')}</div>`;
  };
  const backup = env => {
    const {
      t,
      exchange,
      lvl,
      focus
    } = env;
    if (!exchange || lvl > 2 || focus === 'backup') return `<div class="f-card" data-card="backup"><h2>${esc(t(T.backup))}</h2><p class="f-muted">${esc(t(exchange ? T.backupHintShared : T.backupHint))}</p>
      <div class="f-row"><button type="button" class="primary" data-act="export">${esc(t(T.export))}</button><button type="button" data-act="import">${esc(t(T.import))}</button>${lvl > 1 ? `<button type="button" data-act="replace">${esc(t(T.replace))}</button>` : ''}<input type="file" accept="application/json,.json" data-file hidden></div>${archivesList(env)}</div>`;
    return '';
  };
  /** L'unique entrée « Rejoindre la compagnie… » de la carte Accès (en tête ; vide si le module des configurations n'est pas chargé) : le lien, le code QR ou le fichier reçu s'y traitent, sur l'écran de l'assistant. */
  const joinEntry = env => {
    const {
      t
    } = env;
    return window.SogConfig ? `<div class="f-row"><button type="button" data-act="cfgJoin">${esc(t(T.cfgJoin))}</button></div>` : '';
  };
  /** Les états de l'assistant de l'administrateur (cinq clés lues, jamais tapées) d'après ce que `readAssistant` a lu (env.assist) : { état: 'done' | 'todo' | 'optional' | 'unknown' } par étape. repo : un dépôt distant pour data/ (et, pour GitLab,
   *  le jeton d'administrateur posé sur ce poste) ; airline : un nom dans airline/settings.json ; base : une zone publiée au moins ; pilot : un jeton de projet actif (le compte du lanceur : { ok: true, active } ; un refus ou pas de lanceur : inconnu) ; devices : un appareil appairé ;
   *  keys : la clé IVAO ou les identifiants EAD réglés ; done : les trois premières faites. */
  function assistantStates(env) {
    const {
      L,
      remote,
      known,
      assist: a
    } = env;
    const gl = !!remote?.url && SogConfig.providerOf(remote.url, known).provider === 'gitlab',
      sec = a.secrets?.app || null,
      set = x => x?.set === true,
      s = {
        repo: !L ? 'unknown' : !remote?.url ? 'todo' : gl && !sec ? 'unknown' : gl && !set(sec.gitlab?.token) ? 'todo' : gl && a.branch
          ?.open ===
          false ? 'todo' : 'done', // une branche fermée aux Developers : à faire (les pilotes n'écriraient pas)
        airline: a.airline?.name ? 'done' : 'todo',
        base: a.zones == null ? 'unknown' : a.zones > 0 ? 'done' : 'todo',
        pilot: a.tokens?.ok === true && Number.isFinite(a.tokens.active) ? (a.tokens.active > 0 ? 'done' : 'todo') : 'unknown',
        devices: a.devices > 0 ? 'done' : 'optional',
        keys: set(sec?.ivao?.apiKey) || (set(sec?.ead?.user) && set(sec?.ead?.password)) ? 'done' : 'optional'
      };
    s.done = ['repo', 'airline', 'base'].every(k => s[k] === 'done') ? 'done' : 'todo';
    return s;
  }
  /** Carte « Assistant de l'administrateur » (`#settings?card=assistant`, atteinte par son adresse seulement : vide ailleurs) : une phrase, puis une ligne par étape — l'état lu, une phrase et un bouton vers la carte qui existe déjà — et, à la fin,
   *  le bloc d'état du cadre. La première étape « à faire » a le bouton principal. Elle n'écrit rien. */
  const assistant = env => {
    const {
      c,
      t,
      focus,
      assist: a
    } = env;
    if (focus !== 'assistant' || !a || !window.SogConfig) return '';
    const st = assistantStates(env),
      first = ['repo', 'airline', 'base', 'pilot'].find(k => st[k] === 'todo'),
      closed = a.branch?.open === false && st.repo === 'todo', // la branche à ouvrir : elle s'ouvre dans « Jetons des pilotes »
      go = {
        repo: closed ? '?app=maintenance#pilot-tokens' : '#settings?card=admin&panel=remote',
        airline: './#website',
        base: '?app=maintenance#data',
        pilot: '#settings?card=admin&panel=addPilot',
        devices: a.lan ? '#settings?card=lan' : '?app=maintenance#devices',
        keys: '#settings?card=admin&panel=keys'
      },
      says = {
        repo: closed ? T.asRepoBranch : T.asRepo,
        airline: T.asAirline,
        base: T.asBase,
        pilot: st.pilot !== 'unknown' ? T.asPilot : a.tokens?.reason === 'secret' ? T.asPilotSecret : T.asPilotLater,
        devices: T.asDevices,
        keys: T.asKeys
      },
      line = k => `<li data-step="${k}" data-state="${st[k]}"><b data-st>${esc(t(T.asState[st[k]]))}</b> <a class="f-btn${k === first ? ' primary' : ''}" href="${go[k]}">${esc(t(T.asGo[k]))}</a>
        <span class="f-muted">${esc(t(says[k], { b: a.branch?.name || 'main' }))}</span></li>`;
    return `<div class="f-card" data-card="assistant"><h2>${esc(t(T.asTitle))}</h2><p class="f-muted">${esc(t(T.asIntro))}</p>
      <ul class="f-admin">${['repo', 'airline', 'base', 'pilot', 'devices', 'keys'].map(line).join('')}
        <li data-step="done" data-state="${st.done}"><b data-st>${esc(t(T.asState[st.done]))}</b> <span class="f-muted">${esc(t(T.asFinish))}</span>${c.status?.html() || ''}</li></ul></div>`;
  };
  /** Carte Données hors ligne (squelette : l'état vivant est posé par settings.js) ; vide à Découverte. */
  const offline = env => {
    const {
      t,
      lvl,
      focus,
      L,
      gh
    } = env;
    if (lvl > 1 || focus === 'offline') return `<div class="f-card" data-card="offline"><h2>${esc(t(T.offlineData))}</h2><dl class="f-dl" data-offline><dt>${esc(t(T.zones))}</dt><dd>…</dd><dt>${esc(t(T.storage))}</dt><dd>…</dd></dl>
      <div data-zones></div>${!L?.data && !gh ? `<p class="f-warn">${esc(t(T.noBases))}</p>` : ''}<p class="f-muted">${esc(t(T.zoneHint))}</p></div>`;
    return '';
  };
  /** Carte Compte IVAO du pilote (par le relais) : avec un lanceur, à partir du niveau Courant ; le jeton n'est jamais montré. */
  const ivao = env => {
    const {
      c,
      t,
      L,
      lvl,
      focus
    } = env;
    const iv = c.ivao;
    if (iv && L && (lvl > 1 || focus === 'ivao')) {
      const st = iv.status();
      return `<div class="f-card" data-card="ivao"><h2>${esc(t(T.ivao))}</h2><p class="f-muted">${esc(t(T.ivaoHint))}</p>
        <p><b data-ivao-state="${st.connected ? 'on' : 'off'}">${esc(st.connected ? t(T.ivaoOn, { d: ((iso => `${FrameDayText(iso, t)} ${iso.slice(11, 16)}Z`)(new Date(st.expires_at * 1000).toISOString())) }) : t(T.ivaoOff))}</b></p>
        <p class="f-msg" data-msg></p><p data-ivao-app hidden><a href="#settings?card=ivaoapp">${esc(t(T.ivaoAppLink))}</a></p><div class="f-row"><button type="button" class="primary" data-act="ivaoConnect">${esc(t(st.connected ? T.ivaoAgain : T.ivaoConnect))}</button>${st.connected ? `<button type="button" data-act="ivaoOut">${esc(t(T.ivaoOut))}</button>` : ''}</div></div>`;
    }
    return '';
  };
  /** Carte Clé météo de l'appareil, avec ou sans lanceur (le cadre la garde hors de device/ et de toute sauvegarde). */
  const wx = env => {
    const {
      c,
      t,
      L,
      lvl,
      focus,
      fld
    } = env;
    const wk = c.weatherKey;
    if (wk && (lvl > 1 || focus === 'wx')) return `<div class="f-card" data-card="wx"><h2>${esc(t(T.wx))}</h2><p class="f-muted">${esc(t(T.wxHint))}</p>
      ${L ? `<p class="f-muted">${esc(t(T.wxLauncher))}</p>` : ''}<p><b>${esc(t(wk.has() ? T.wxSet : T.wxNone))}</b></p>
      ${fld('wxKey', T.wxKey, '', { type: 'password', ph: wk.has() ? t(T.wxKeySet) : '' })}<p class="f-msg" data-msg></p>
      <div class="f-row"><button type="button" class="primary" data-act="wxSave">${esc(t(T.save))}</button><button type="button" data-act="wxTest" ${wk.has() ? '' : 'disabled'}>${esc(t(T.test))}</button><button type="button" data-act="wxErase" ${wk.has() ? '' : 'disabled'}>${esc(t(T.erase))}</button></div>
      <p><a href="https://account.avwx.rest/" target="_blank" rel="noopener">${esc(t(T.wxSignup))}</a></p></div>`;
    return '';
  };
  /** Emplacement de la carte des fiches Little Navmap (écrite ensuite par aerodb) ; vide sans lanceur ou sans cette part. */
  const lnmperf = env => {
    const {
      c,
      L,
      lvl,
      focus
    } = env;
    if (L && (lvl > 1 || focus === 'lnmperf') && c.aerodb()?.lnmperf) return '<div class="f-card" data-card="lnmperf" hidden></div>';
    return '';
  };

  (window.SogSettingsParts ||= {}).cards = {
    refused,
    joinResume,
    v2Import,
    identity,
    display,
    usages,
    reset,
    backup,
    dayOf,
    momentOf,
    joinEntry,
    assistant,
    offline,
    ivao,
    wx,
    lnmperf
  };
})();
