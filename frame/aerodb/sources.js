(() => {
  'use strict';
  // V3 aerodb — écran « Sources » (écran de service du cadre, #sources, niveau Complet : frame/app.js APP.screens, bouton de la
  // carte Administration des réglages ; frame/aerodb/SPEC.md § 5 sexies). Une ligne par source de données aéronautiques que la
  // suite utilise, envisage ou a écartée (catalogue.js, avec airac.js) : son lien, ce qu'elle donne, sa licence, son statut, le cycle AIRAC
  // en vigueur pour celles qui en dépendent. Un simple lien qui s'ouvre dans un nouvel onglet : aucune récupération, aucun
  // analyseur, aucune publication, aucun fetch (la politique de contenu n'a besoin d'aucun hôte pour cet écran). Il a remplacé le
  // laboratoire des données le 28 octobre 2026 (décision de l'utilisateur).
  // Contexte (frame/app.js renderScreen) : { t, lang, … } ; l'écran ne se sert que de t et lang.
  const BASE = document.currentScript.src;
  const esc = s => window.FrameEsc(s);
  let cssDone = false;
  const T = {
    account: [
      'Compte EUROCONTROL gratuit : inscription sur la page {l}, lien « Registration form (New Users) » ; les accès arrivent par courriel.',
      'Free EUROCONTROL account: register on the {l} page, link “Registration form (New Users)”; the access arrives by e-mail.',
      'Kostenloses EUROCONTROL-Konto: Anmeldung auf der Seite {l}, Link „Registration form (New Users)“; die Zugangsdaten kommen per E-Mail.',
      'Cuenta gratuita de EUROCONTROL: inscripción en la página {l}, enlace «Registration form (New Users)»; los accesos llegan por correo.'
    ],
    accountLink: ['EAD Basic d’EUROCONTROL', 'EUROCONTROL EAD Basic', 'EAD Basic von EUROCONTROL', 'EAD Basic de EUROCONTROL'],
    back: ['Réglages › Administration', 'Settings › Administration', 'Einstellungen › Verwaltung', 'Ajustes › Administración'],
    title: ['Sources et licences', 'Sources and licences', 'Quellen und Lizenzen', 'Fuentes y licencias'],
    intro: [
      'Les sources des données aéronautiques que la suite utilise, envisage ou a écartées, avec leur licence. Chaque lien s’ouvre dans un nouvel onglet : cet écran ne télécharge rien.',
      'The sources of aeronautical data the suite uses, considers or has set aside, with their licence. Each link opens in a new tab: this screen downloads nothing.',
      'Die Quellen der Luftfahrtdaten, die die Suite nutzt, erwägt oder zurückgestellt hat, mit ihrer Lizenz. Jeder Link öffnet sich in einem neuen Tab: dieser Bildschirm lädt nichts herunter.',
      'Las fuentes de datos aeronáuticos que la suite utiliza, considera o ha descartado, con su licencia. Cada enlace se abre en una pestaña nueva: esta pantalla no descarga nada.'
    ],
    cycle: ['Cycle AIRAC en vigueur : {c} (depuis le {d}) ; suivant : {n} (le {e}).',
      'AIRAC cycle in force: {c} (since {d}); next: {n} ({e}).',
      'Gültiger AIRAC-Zyklus: {c} (seit {d}); nächster: {n} ({e}).',
      'Ciclo AIRAC vigente: {c} (desde el {d}); siguiente: {n} (el {e}).'
    ],
    // 20 déc. 2026 (Sécurisation, règle 6) : les sites contactés SANS geste, dits au pilote ; {h} = AUTO_HOSTS, la même liste que tools/proc_sia.SIA_HOSTS (cas K2165 : un hôte dans l'une seulement = rouge)
    auto: [
      'Sans geste de votre part, l’ouverture de la fiche d’un terrain peut lire ses procédures publiées par le SIA, depuis {h} seulement : un terrain à la fois, au plus une lecture réussie par terrain et par cycle ; un échec est retenté une fois. EAD Basic n’est jamais lu sans geste.',
      'Without a gesture from you, opening an aerodrome card may read its procedures published by the SIA, from {h} only: one aerodrome at a time, at most one successful read per aerodrome and per cycle; a failure is retried once. EAD Basic is never read without a gesture.',
      'Ohne Ihr Zutun kann das Öffnen der Platzkarte die vom SIA veröffentlichten Verfahren des Platzes lesen, ausschließlich von {h}: ein Platz nach dem anderen, höchstens eine erfolgreiche Lesung je Platz und Zyklus; ein Fehlschlag wird einmal wiederholt. EAD Basic wird nie ohne Ihr Zutun gelesen.',
      'Sin un gesto suyo, abrir la ficha de un aeródromo puede leer sus procedimientos publicados por el SIA, solo desde {h}: un aeródromo a la vez, como máximo una lectura correcta por aeródromo y ciclo; un fallo se reintenta una vez. EAD Basic nunca se lee sin un gesto.'
    ],
    // 23 déc. 2026 (l'ergonome) : la météo du monde, lue par le gardien du lanceur sans geste ; {h} = WEATHER_HOSTS, l'hôte de tools/build_world_weather.FILTER (cas K2643) ; le QUAND n'est pas dit ici
    autoWeather: [
      'Sans geste de votre part, le lanceur peut lire la météo du monde (vents et températures du modèle GFS de la NOAA, source officielle, sans compte), depuis {h} seulement.',
      'Without a gesture from you, the launcher may read the world weather (winds and temperatures of the NOAA GFS model, official source, no account), from {h} only.',
      'Ohne Ihr Zutun kann der Starter das Weltwetter lesen (Winde und Temperaturen des GFS-Modells der NOAA, offizielle Quelle, ohne Konto), ausschließlich von {h}.',
      'Sin un gesto suyo, el lanzador puede leer el tiempo del mundo (vientos y temperaturas del modelo GFS de la NOAA, fuente oficial, sin cuenta), solo desde {h}.'
    ],
    used: ['Utilisée', 'Used', 'Genutzt', 'Utilizada'],
    candidate: ['Candidate', 'Candidate', 'In Erwägung', 'Candidata'],
    abandoned: ['Abandonnée', 'Set aside', 'Zurückgestellt', 'Descartada'],
    groupUsed: ['Utilisées', 'Used', 'Genutzt', 'Utilizadas'],
    groupCandidate: ['Candidates', 'Candidates', 'In Erwägung', 'Candidatas'],
    groupAbandoned: ['Abandonnées', 'Set aside', 'Zurückgestellt', 'Descartadas'],
    gives: ['Donne : {g}', 'Gives: {g}', 'Liefert: {g}', 'Da: {g}'],
    lic: ['Licence : {l}', 'Licence: {l}', 'Lizenz: {l}', 'Licencia: {l}'],
    pub: ['Éditeur : {p}', 'Publisher: {p}', 'Herausgeber: {p}', 'Editor: {p}'],
    credit: ['Crédit obligatoire : {c}', 'Required credit: {c}', 'Vorgeschriebene Quellenangabe: {c}', 'Crédito obligatorio: {c}'],
    date: ['Date : {d}', 'Date: {d}', 'Datum: {d}', 'Fecha: {d}'],
    local: ['Lu sur ce poste seulement : jamais publié, jamais exporté',
      'Read on this workstation only: never published, never exported',
      'Nur auf diesem Rechner gelesen: nie veröffentlicht, nie exportiert', 'Se lee solo en este puesto: nunca publicado ni exportado'
    ],
    how: ['Comment : {h}', 'How: {h}', 'Wie: {h}', 'Cómo: {h}'],
    cycled: ['Cycle {c}', 'Cycle {c}', 'Zyklus {c}', 'Ciclo {c}'],
    open: ['Ouvrir', 'Open', 'Öffnen', 'Abrir'],
    openTitle: ['Ouvrir {s} dans un nouvel onglet', 'Open {s} in a new tab', '{s} in einem neuen Tab öffnen',
      'Abrir {s} en una pestaña nueva'
    ]
  };
  const AUTO_HOSTS = ['www.sia.aviation-civile.gouv.fr']; // les hôtes contactés sans geste : la liste de tools/proc_sia.SIA_HOSTS
  const WEATHER_HOSTS = [
    'nomads.ncep.noaa.gov'
  ]; // la météo du monde, contactée sans geste par le gardien du lanceur : l'hôte de tools/build_world_weather.FILTER
  const GROUP = {
    used: 'groupUsed',
    candidate: 'groupCandidate',
    abandoned: 'groupAbandoned'
  };

  function css() {
    if (cssDone) return;
    cssDone = true;
    const l = document.createElement('link');
    l.rel = 'stylesheet';
    l.href = new URL('sources.css?v=0', BASE).href;
    document.head.append(l);
  }

  function screen(box, ctx) {
    css();
    const S = window.AeroSources,
      li = ['fr', 'en', 'de', 'es'].indexOf(ctx.lang ? ctx.lang() : 'fr'),
      L = a => a[li < 0 ? 0 : li],
      t = (a, p) => ctx.t(a, p),
      cyc = S.cycleOf(),
      day = iso => new Date(`${iso}T00:00:00Z`).toLocaleDateString(ctx.lang ? ctx.lang() : 'fr', {
        day: 'numeric',
        month: 'long',
        year: 'numeric',
        timeZone: 'UTC'
      });
    box.dataset.screen = 'sources';
    /** L'éditeur d'une source : son champ `pub` (texte ou [4]), à défaut le début de son nom (avant « ( » ou « — »). */
    const pub = s => typeof s.pub === 'string' ? s.pub : Array.isArray(s.pub) ? L(s.pub) : L(s.n).split(/\s+[(—]/)[0].trim();
    /** La date d'une source : son champ `date`, à défaut la date du cycle AIRAC en vigueur pour celles qui en dépendent ; '' sans. */
    const dateOf = s => typeof s.date === 'string' && s.date ? s.date : s.cycled ? day(cyc.date) : '';
    /** La ligne du compte EUROCONTROL (SOG-0237) : la page d'inscription EAD Basic en lien direct ; aucun identifiant n'est demandé. */
    const accountHtml = () => {
      const [pre, post] = t(T.account, {
        l: '\u0000'
      }).split('\u0000');
      return `${esc(pre)}<a href="https://www.ead.eurocontrol.int/cms-eadbasic/opencms/en/ead-solutions/ead-basic" target="_blank" rel="noopener noreferrer">${esc(t(T.accountLink))}</a>${esc(post ?? '')}`;
    };
    const row = s => {
      const url = S.urlOf(s, cyc.id),
        name = L(s.n);
      return `<li class="src-row" data-src="${esc(s.id)}" data-status="${esc(s.status)}">
        <h3>${esc(name)} <span class="src-status" data-status="${esc(s.status)}">${esc(t(T[s.status]))}</span>${s.cycled ? ` <span class="f-muted">${esc(t(T.cycled, { c: cyc.id }))}</span>` : ''}</h3>
        <p>${esc(t(T.gives, { g: L(s.gives) }))}</p>
        <p class="f-muted" data-pub>${esc(t(T.pub, { p: pub(s) }))}</p>
        <p class="f-muted" data-lic>${esc(t(T.lic, { l: L(s.lic) }))}</p>
        ${s.credit ? `<p class="f-muted" data-credit>${esc(t(T.credit, { c: L(s.credit) }))}</p>` : ''}
        ${dateOf(s) ? `<p class="f-muted" data-date>${esc(t(T.date, { d: dateOf(s) }))}</p>` : ''}
        ${s.localOnly === true ? `<p class="f-warn" data-local-only>${esc(t(T.local))}</p>` : ''}
        ${s.how ? `<p class="f-muted">${esc(t(T.how, { h: L(s.how) }))}</p>` : ''}
        ${s.id === 'eurocontrol' || s.id === 'eurocontrol_rad' ? `<p class="f-muted" data-account>${accountHtml()}</p>` : ''}
        <p><a class="f-btn" data-open href="${esc(url)}" target="_blank" rel="noopener noreferrer" title="${esc(t(T.openTitle, { s: name }))}">${esc(t(T.open))}</a>
        <span class="src-url">${esc(url)}</span></p></li>`;
    };
    box.innerHTML = `<p><a data-src-back href="#settings">${esc(t(T.back))}</a></p><h1>${esc(t(T.title))}</h1>
      <p class="f-muted">${esc(t(T.intro))}</p>
      <p data-cycle>${esc(t(T.cycle, { c: cyc.id, d: day(cyc.date), n: cyc.next.id, e: day(cyc.next.date) }))}</p>
      <p class="f-muted" data-auto>${esc(t(T.auto, { h: AUTO_HOSTS.join(', ') }))}</p>
      <p class="f-muted" data-auto-weather>${esc(t(T.autoWeather, { h: WEATHER_HOSTS.join(', ') }))}</p>
      ${S.ORDER.map(st => (list => list.length ? `<div class="f-card" data-group="${st}"><h2>${esc(t(T[GROUP[st]]))}</h2>
        <ul class="src-list">${list.map(row).join('')}</ul></div>` : '')(S.SOURCES.filter(s => s.status === st))).join('')}`;
  }
  window.AeroSourcesScreen = {
    screen,
    T,
    AUTO_HOSTS,
    WEATHER_HOSTS
  };
  (window.SogScreens ||= {}).sources = window.AeroSourcesScreen;
})();
