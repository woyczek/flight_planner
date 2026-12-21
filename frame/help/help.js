(() => {
  'use strict';
  // V3 — aide de l'application (frame/help/SPEC.md) : écran #help du cadre et panneau « Comment s'en servir » en tête de
  // chaque module.
  //   · source : le manuel de l'application affichée, assemblé frame/help/<app>.<langue>.md (pilot, maintenance ;
  //     frame/help/build_help.py, depuis modules/<id>/help/<langue>.md, dans l'ordre de son menu) ; chaque chapitre commence par <!-- chapter: <id> --> ;
  //   · panneau d'un module : la première section (## …) de son chapitre, repliée par défaut, état gardé par module sur
  //     l'appareil (device/help.json) ; lien « Lire tout le chapitre » vers #help?m=<id> ; le module n'écrit aucun code ;
  //   · écran #help : le texte d'abord (le chapitre du module d'où l'on vient), « Sommaire ▾ » replié sur téléphone,
  //     « ↑ Sommaire » en fin de chapitre ; les liens internes deviennent #help?a=<ancre> (le routeur garde la main) ;
  //   · ctx.help d'un module : open(sujet) ouvre son panneau au paragraphe dont le sujet en gras commence ainsi ;
  //     link(id) rend l'adresse de son chapitre ;
  //   · tutoriels (frame/help/tutorial/<id>.<langue>.md, anglais d'abord) : écran #help?t=<id>, captures dans img/ ;
  //     langue absente : l'anglais ; carte d'accueil à la première ouverture (welcome), jusqu'à sa fermeture ou à
  //     l'ouverture d'un tutoriel (device/help.json, welcomed) ; elle mène aussi à l'assistant « Rejoindre la compagnie »
  //     (#settings?join=1) ;
  //   · pages de docs/tutorial lues SUR PLACE (docs/tutorial/<id>.<langue>.md, une seule source avec leur .html lisible hors ligne ; DOCS, DOC_PAGES) : « update » est dans
  //     la liste des tutoriels, « installation » et « installation.mac-linux » n'y sont pas (#help?t=<id> les ouvre) ; les liens « autre langue » de la page ne sont pas
  //     rendus (une langue par écran), ses liens vers une autre page et vers le manuel ouvrent l'aide ; sans réponse, l'écran dit sa cause (jamais une page blanche).
  //   · carte « Comment s'en servir » : un ✕ (« Masquer ») la masque pour ce module sur l'appareil (device/help.json,
  //     hidden) ; l'écran d'aide propose « Revoir les premiers pas » dans le chapitre d'un module masqué ;
  //   · aide au bon paragraphe : #help?m=<module>&a=<ancre> ouvre le chapitre et défile jusqu'au paragraphe, surligné
  //     1,5 s (classe f-hl) ; les ancres sont des <a id="<module>-…"></a> du chapitre (le module publie l'ancre de son
  //     écran par ctx.helpAnchor, le cadre la met dans l'adresse du « ? »).
  // Contexte donné par frame/app.js : { t, lang, own (device/, politique cache), root }.
  const esc = s => window.FrameEsc(s);
  const LANGS = ['fr', 'en', 'de', 'es'];
  const T = {
    title: FramePageWait.TITLES.help, // la table du cadre (SOG-0893)
    roadmap: ['Feuille de route', 'Roadmap', 'Fahrplan', 'Hoja de ruta'],
    roadmapMore: [' : ce qui est livré, en cours, prévu', ': what is delivered, in progress, planned',
      ': was geliefert, in Arbeit, geplant ist',
      ': lo entregado, en curso, previsto'
    ], // la suite du nom, cachée à la largeur d'un téléphone (frame.css, .f-rm-more) : la barre tient sur une ligne
    report: ['Signaler un problème ou une demande', 'Report a problem or make a request', 'Ein Problem melden oder einen Wunsch äußern',
      'Informar de un problema o hacer una petición'
    ],
    reportShort: ['Signaler', 'Feedback', 'Melden', 'Informar'],
    label: ['{h} :', '{h}:', '{h}:', '{h}:'],
    contents: ['Sommaire', 'Contents', 'Inhalt', 'Índice'],
    back: ['↑ Sommaire', '↑ Contents', '↑ Inhalt', '↑ Índice'],
    // un document de la suite (licence, journal des changements, version) lu dans l'aide (SOG-0275)
    docMissing: ['Ce document n’a pas pu être lu : pas de réponse, et il n’est pas gardé sur cet appareil.',
      'This document could not be read: no answer, and it is not kept on this device.',
      'Dieses Dokument konnte nicht gelesen werden: keine Antwort, und es ist nicht auf diesem Gerät gespeichert.',
      'No se pudo leer este documento: sin respuesta y no está guardado en este dispositivo.'
    ],
    chapter: ['Lire tout le chapitre', 'Read the whole chapter', 'Ganzes Kapitel lesen', 'Leer todo el capítulo'],
    missing: ['L’aide n’est pas encore disponible sur cet appareil (hors ligne à la première visite ?).',
      'Help is not available on this device yet (offline at the first visit?).',
      'Die Hilfe ist auf diesem Gerät noch nicht verfügbar (beim ersten Besuch offline?).',
      'La ayuda aún no está disponible en este dispositivo (¿sin conexión en la primera visita?).'
    ],
    manual: ['← Le manuel', '← The manual', '← Das Handbuch', '← El manual'],
    welcome: ['Première fois ? Commencez par un tutoriel court :', 'First time here? Start with a short tutorial:',
      'Zum ersten Mal hier? Beginnen Sie mit einem kurzen Tutorial:', '¿Primera vez? Empiece con un tutorial corto:'
    ],
    // SOG-0924 : la densité proposée une fois, au-dessus de 760 px seulement (la ligne se cache dessous : frame/design/primitives.css)
    welcomeDensity: ['Espacement', 'Spacing', 'Abstand', 'Espaciado'],
    welcomeDensities: {
      comfort: ['Confortable', 'Comfortable', 'Komfortabel', 'Cómodo'],
      compact: ['Compact', 'Compact', 'Kompakt', 'Compacto']
    },
    // SOG-0924 (n° 11) : la note, une seule fois, de celui qui avait déjà vu la carte d'accueil avant que l'espacement n'existe (ordinateur seulement)
    densityNews: ['Nouveau : espacement compact.', 'New: compact spacing.', 'Neu: kompakter Abstand.', 'Novedad: espaciado compacto.'],
    // le geste de la note (le geste « action » des notifications : le même que « Annuler ») : il ouvre la carte Affichage des Réglages, où est le choix
    densityOpen: ['Ouvrir Réglages › Affichage', 'Open Settings › Display', 'Einstellungen › Anzeige öffnen',
      'Abrir Ajustes › Visualización'
    ],
    welcomeLater: ['Tous deux restent dans l’aide (?), en tête du manuel.', 'Both stay in the help (?), at the top of the manual.',
      'Beide bleiben in der Hilfe (?), am Anfang des Handbuchs.', 'Ambos quedan en la ayuda (?), al principio del manual.'
    ],
    close: ['Fermer', 'Close', 'Schließen', 'Cerrar'],
    hide: ['Masquer', 'Hide', 'Ausblenden', 'Ocultar'],
    showAgain: ['Revoir les premiers pas', 'Show the first steps again', 'Erste Schritte erneut anzeigen',
      'Volver a ver los primeros pasos'
    ],
    welcomeImport: ['Vous rejoignez une compagnie ? Commencez ici', 'Joining an airline? Start here',
      'Sie treten einer Fluggesellschaft bei? Hier beginnen', '¿Se une a una aerolínea? Empiece aquí'
    ],
    start: ['Commencer par…', 'Start with…', 'Beginnen Sie mit…', 'Empiece por…'],
    // « Revoir le tutoriel » (alpha 7) : les cartes du premier démarrage rouvertes ; rien n'est supprimé ni changé
    review: ['Revoir le tutoriel', 'Watch the tutorial again', 'Das Tutorial erneut ansehen', 'Volver a ver el tutorial'],
    reviewHint: ['Les cartes du premier démarrage, dans l’ordre. Rien n’est supprimé ni changé.',
      'The first-start cards, in order. Nothing is deleted or changed.',
      'Die Karten des ersten Starts, der Reihe nach. Nichts wird gelöscht oder geändert.',
      'Las tarjetas del primer inicio, en orden. No se borra ni se cambia nada.'
    ],
    yourLevel: ['votre niveau', 'your level', 'Ihre Stufe', 'su nivel'],
    next: ['Tutoriel suivant : {t} →', 'Next tutorial: {t} →', 'Nächstes Tutorial: {t} →', 'Siguiente tutorial: {t} →'],
    // une page de docs/tutorial que l'aide ne peut pas lire : sa cause, et le fichier lisible hors ligne ({f})
    docOffline: [
      'Cette page se lit avec le lanceur, qui ne répond pas pour le moment. Relancez-le, ou ouvrez le fichier {f} du dossier de la suite.',
      'This page is read through the launcher, which is not answering at the moment. Restart it, or open the file {f} in the suite folder.',
      'Diese Seite wird über den Starter gelesen, der gerade nicht antwortet. Starten Sie ihn neu oder öffnen Sie die Datei {f} im Suite-Ordner.',
      'Esta página se lee con el lanzador, que no responde por ahora. Reinícielo o abra el archivo {f} de la carpeta de la suite.'
    ],
    docAbsent: ['Cette page n’est pas livrée avec cette version de la suite.',
      'This page is not included in this version of the suite.',
      'Diese Seite gehört nicht zu dieser Version der Suite.', 'Esta página no está incluida en esta versión de la suite.'
    ],
    inEnglish: ['(en anglais)', '(in English)', '(auf Englisch)', '(en inglés)'],
    // une seule porte « Aide » par écran (le « ? » de l'en-tête) ; en tête du manuel, le lien vers l'index de toute l'aide
    all: ['Toute l’aide', 'All help', 'Gesamte Hilfe', 'Toda la ayuda'],
    allIntro: ['Les manuels des applications et les tutoriels.', 'The manuals of the applications and the tutorials.',
      'Die Handbücher der Anwendungen und die Tutorials.', 'Los manuales de las aplicaciones y los tutoriales.'
    ],
    manuals: ['Manuels', 'Manuals', 'Handbücher', 'Manuales'],
    manualOf: ['Manuel : {a}', 'Manual: {a}', 'Handbuch: {a}', 'Manual: {a}'],
    tutorials: ['Tutoriels', 'Tutorials', 'Tutorials', 'Tutoriales']
  };
  // tutoriels, dans l'ordre d'usage (fichiers frame/help/tutorial/<id>.<langue>.md, vérifiés par build_help.py)
  /** Le bouton « Signaler » de la barre d'en-tête (SOG-0316 : « pas trouvé le bug report »). */
  const reportBtn = c => `<a class="f-report" href="#signaler" data-report title="${esc(c.t(T.report))}">${esc(c.t(T.reportShort))}</a>`;
  const DOCS = 'docs/tutorial/';
  const TUTORIALS = [{
    id: 'join-airline',
    level: 2, // le niveau où l'on s'en sert : les tutoriels sont rangés par niveau dans le manuel
    title: ['Rejoindre la compagnie', 'Join the airline', 'Der Fluggesellschaft beitreten', 'Unirse a la aerolínea']
  }, {
    id: 'prepare-flight',
    level: 1,
    title: ['Préparer un vol', 'Prepare a flight', 'Einen Flug vorbereiten', 'Preparar un vuelo']
  }, {
    id: 'write-report',
    level: 1,
    title: ['Écrire un compte rendu', 'Write a report', 'Einen Bericht schreiben', 'Escribir un informe']
  }, {
    id: 'update',
    dir: DOCS, // lu sur place : docs/tutorial/update.<langue>.md (build_help.py le vérifie là)
    level: 3,
    title: ['Mettre à jour la suite', 'Update the suite', 'Die Suite aktualisieren', 'Actualizar la suite']
  }];
  /** Pages de docs/tutorial que #help?t=<id> ouvre sans être dans la liste (build_help.py vérifie leurs fichiers fr et en). */
  const DOC_PAGES = ['installation', 'installation.mac-linux'];
  /** La page d'un tutoriel ou d'une page de docs/tutorial : { id, dir?, title? } ; null pour un id inconnu. */
  const pageOf = id => TUTORIALS.find(x => x.id === id) || (DOC_PAGES.includes(id) ? {
    id,
    dir: DOCS
  } : null);
  const docs = {}; // « application.langue » → promesse du texte du manuel (null s'il est introuvable)
  /** Application dont le manuel est lu (c.app : pilot, maintenance ; frame/help/<app>.<langue>.md), Pilote par défaut. */
  const appOf = c => /^[a-z]+$/.test(c?.app || '') ? c.app : 'pilot';
  const tuts = {}; // « id.langue » → promesse du texte d'un tutoriel (null s'il est introuvable)
  let chaptersIndex; // promesse de frame/help/chapters.json (null s'il est introuvable)
  /** L'index de l'aide (frame/help/chapters.json, produit par build_help.py : quelques centaines d'octets) : le titre du pli de chaque
   *  chapitre et les langues de chaque tutoriel, de quoi poser le panneau « Comment s'en servir » et la carte d'accueil SANS lire le
   *  manuel (187 Ko) ni les tutoriels : le texte n'est lu qu'à la demande, au pli ouvert (SOG-0729). */
  const index = c => chaptersIndex ||= fetch(new URL('frame/help/chapters.json', c.root), {
    cache: 'no-cache'
  }).then(r => r.ok ? r.json() : null).catch(() => null);
  /** Langues où chercher un tutoriel, dans l'ordre : celle de l'appli, l'anglais (sa langue d'écriture), le français. */
  const tutorialLangs = c => [...new Set([LANGS.includes(c.lang()) ? c.lang() : 'fr', 'en', 'fr'])];

  /** Texte du manuel de l'application affichée dans la langue de l'appli (repli : français) ; null s'il est introuvable. */
  async function manual(c) {
    const app = appOf(c),
      get = l => docs[`${app}.${l}`] ||= fetch(new URL(`frame/help/${app}.${l}.md`, c.root), {
        cache: 'no-cache'
      }).then(r => r.ok ? r.text() : null).catch(() => null);
    const l = LANGS.includes(c.lang()) ? c.lang() : 'fr',
      text = (await get(l)) ?? (l === 'fr' ? null : await get('fr'));
    // typographie française, comme les textes du cadre : espace fine insécable avant : ; ! ? » et après «
    return text && (l === 'fr' || !(await get(l))) ? frTypo(text) : text;
  }
  /** Typographie française : espace fine insécable avant : ; ! ? » et après «. */
  const frTypo = s => s.replace(/ ([:;!?»])/g, ' $1').replace(/« /g, '« ');
  const fails = {}; // id → 'offline' | 'absent' : pourquoi la page d'un tutoriel n'a pas pu être lue (dite à l'écran)
  /** Tutoriel id : { text, lang } dans la langue de l'appli, sinon l'anglais (sa langue d'écriture), sinon le
   *  français ; null s'il est introuvable (fails[id] dit pourquoi : « offline » si le lanceur ne répond pas, « absent » si le site n'a pas la page). */
  async function tutorial(c, id) {
    const dir = pageOf(id)?.dir || 'frame/help/tutorial/';
    const get = l => tuts[`${id}.${l}`] ||= fetch(new URL(`${dir}${id}.${l}.md`, c.root), {
      cache: 'no-cache'
    }).then(r => r.ok ? r.text().then(text => ({
      text
    })) : {
      fail: r.status >= 500 ? 'offline' : 'absent'
    }).catch(() => ({
      fail: 'offline'
    })).then(v => {
      if (v.fail) delete tuts[`${id}.${l}`]; // un échec n'est pas gardé : la prochaine ouverture redemande
      return v;
    });
    let fail = 'absent';
    for (const l of tutorialLangs(c)) {
      const got = await get(l);
      if (got.text) return {
        text: l === 'fr' ? frTypo(got.text) : got.text,
        lang: l
      };
      if (got.fail === 'offline') fail = 'offline';
    }
    fails[id] = fail;
    return null;
  }
  /** Fichiers de l'aide pour une langue (chemins relatifs à frame/help/) : le manuel, et chaque tutoriel dans cette
   *  langue, plus l'anglais (sa langue d'écriture) quand elle n'est ni le français ni l'anglais ; le cadre les garde dès
   *  l'installation, les autres langues l'étant à leur première lecture. */
  function files(l, c = {}) {
    const lg = LANGS.includes(l) ? l : 'fr',
      tl = lg === 'fr' || lg === 'en' ? [lg] : [lg, 'en'];
    return ['chapters.json', `${appOf(c)}.${lg}.md`, ...(c.tutorials === false ? [] : TUTORIALS.filter(x => !x.dir).flatMap(x => tl.map(k =>
      `tutorial/${x.id}.${k}.md`)))];
  }
  /** Note la carte d'accueil comme vue (device/help.json : welcomed) ; elle ne revient plus, et celle encore posée sous
   *  l'écran d'aide (le module reste dessous) est retirée. */
  async function welcomed(c) {
    for (const n of document.querySelectorAll('[data-welcome]')) n.remove();
    const s = (await c.own.get('device/help.json').catch(() => null)) || {};
    if (s.welcomed) return;
    await c.own.put('device/help.json', {
      ...s,
      welcomed: new Date().toISOString(),
      updated_at: new Date().toISOString()
    }).catch(() => {});
  }
  /** Change l'état d'une carte « Comment s'en servir » dans device/help.json : hidden[id] (masquée pour de bon sur cet
   *  appareil) et, en la rouvrant, open[id] (dépliée). Lit puis écrit : welcomed et open[] des autres modules sont gardés. */
  async function setHidden(c, id, hidden) {
    const s = (await c.own.get('device/help.json').catch(() => null)) || {};
    await c.own.put('device/help.json', {
      ...s,
      hidden: {
        ...(s.hidden || {}),
        [id]: hidden
      },
      ...(hidden ? {} : {
        open: {
          ...(s.open || {}),
          [id]: true
        }
      }),
      updated_at: new Date().toISOString()
    }).catch(() => {});
  }
  /** « Revoir les premiers pas » : la carte du module id redevient visible (posée tout de suite si le module est affiché
   *  dessous, l'aide étant ouverte par-dessus), puis retour au module. */
  async function showAgain(c, id) {
    await setHidden(c, id, false);
    const el = document.querySelector(`.f-module[data-module="${CSS.escape(id)}"]`);
    if (el && !el.parentNode.querySelector(`[data-help="${CSS.escape(id)}"]`)) {
      const p = await panel(id, c);
      if (p && el.isConnected) el.parentNode.insertBefore(p, el);
    }
    location.hash = `#${id}`;
  }
  /** Surligne un paragraphe 1,5 s (classe f-hl, fondu par la feuille de style) : une seule fois, à l'arrivée. */
  function highlight(node) {
    const box = node?.closest?.('p, li, h1, h2, h3, h4, h5, h6') || node;
    if (!box) return;
    box.classList.add('f-hl');
    setTimeout(() => box.classList.remove('f-hl'), 1500);
  }
  /** Chapitres du manuel : { intro, chapters: { id: texte } } (marqueurs <!-- chapter: id -->). */
  function split(text) {
    const parts = String(text || '').split(/^<!-- chapter: ([\w-]+) -->\s*$/m),
      chapters = {};
    for (let i = 1; i < parts.length; i += 2) chapters[parts[i]] = parts[i + 1];
    return {
      intro: parts[0],
      chapters
    };
  }
  /** Première section (## …) d'un chapitre : { title, body } ; null s'il n'y en a pas. */
  function howTo(chapter) {
    const m = /^## +(.+)$/m.exec(chapter || '');
    if (!m) return null;
    const rest = chapter.slice(m.index + m[0].length),
      end = rest.search(/^#{1,2} /m);
    return {
      title: m[1].trim(),
      body: end < 0 ? rest : rest.slice(0, end)
    };
  }
  /** HTML d'un texte Markdown, liens internes ramenés à l'écran d'aide (#help?a=…) sauf les adresses d'aide déjà
   *  écrites (#help?t=…, #help?m=…), liens extérieurs dans un onglet ; images relatives à base (dossier des tutoriels). */
  /** Les documents Markdown de la suite que l'aide lit elle-même (jamais le fichier brut dans un onglet) : id → fichier à la racine du site (SOG-0275). */
  const SUITE_DOCS = {
    licence: 'LICENSE.md',
    changelog: 'docs/CHANGELOG.md',
    version: 'docs/VERSION.md'
  };
  /** L'adresse d'aide d'un lien vers un de ces documents (LICENSE.md, docs/CHANGELOG.md, VERSION.md), sinon null. */
  const suiteDocLink = href => {
    const m = /(?:^|\/)(LICENSE|CHANGELOG|VERSION)\.md(?:#.*)?$/i.exec(String(href).split('?')[0]);
    return m ? `#help?d=${m[1].toLowerCase() === 'license' ? 'licence' : m[1].toLowerCase()}` : null;
  };

  function md(text, base, link) {
    const r = window.DocMarkdown.render(text, {
      link: href => link?.(href) || (href.startsWith('#help?') ? href : href.startsWith('#') ? `#help?a=${encodeURIComponent(href.slice(1))}` : suiteDocLink(href) ||
        href),
      image: src => base && !/^[a-z]+:/i.test(src) ? new URL(src, base).href : src
    });
    return r;
  }
  /** Tableaux lisibles à 375 px : chaque cellule porte le titre de sa colonne (affiché en liste sur téléphone). */
  function labelTables(root, t) {
    for (const table of root.querySelectorAll('table')) {
      const heads = [...table.querySelectorAll('thead th')].map(th => th.textContent.trim());
      for (const tr of table.querySelectorAll('tbody tr'))[...tr.children].forEach((td, i) => heads[i] && td.setAttribute('data-label', t(
        T.label, {
          h: heads[i]
        })));
    }
    // permaliens des titres (« # » du rendu) : ramenés à l'écran d'aide, le routeur garde la main
    for (const a of root.querySelectorAll('a.doc-anchor')) a.setAttribute('href', `#help?a=${encodeURIComponent(a.getAttribute('href').slice(1))}`);
    for (const a of root.querySelectorAll('a[href^="http"]')) {
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
    }
  }

  const fills = new WeakMap(); // pli « Comment s'en servir » → sa lecture du manuel (une seule, à la première ouverture)
  /** Panneau replié « Comment s'en servir » d'un module (élément à poser avant le module) ; null sans chapitre. SOG-0729 : posé
   *  avec le titre de l'index (chapters.json) ; le manuel n'est lu qu'à l'ouverture du pli (tout de suite s'il était resté ouvert),
   *  jamais pour un pli masqué ; sans index (hors ligne avant la première copie), l'ancienne lecture du manuel. */
  async function panel(id, c) {
    const state = (await c.own.get('device/help.json').catch(() => null)) || {};
    if (state.hidden?.[id]) return null; // masquée sur cet appareil (✕) : rouverte par « Revoir les premiers pas » de l'aide
    const l = LANGS.includes(c.lang()) ? c.lang() : 'fr',
      ix = await index(c),
      titles = ix?.chapters?.[appOf(c)]?.[id];
    if (ix && !titles) return null; // pas de chapitre pour ce module
    const first = ix ? null : howTo(split(await manual(c)).chapters[id]);
    if (!ix && !first) return null;
    const raw = titles?.[l] || titles?.fr,
      title = first ? first.title : l === 'fr' || !titles[l] ? frTypo(raw) : raw,
      d = document.createElement('details');
    d.className = 'f-card f-help';
    d.dataset.help = id;
    d.open = !!state.open?.[id];
    d.innerHTML = `<summary><span>${esc(title)}</span><button type="button" class="f-help-x" data-x aria-label="${esc(c.t(T.hide))}" title="${esc(c.t(T.hide))}">✕</button></summary><div class="f-doc"></div><p><a href="#help?m=${encodeURIComponent(id)}">${esc(c.t(T.chapter))}</a></p>`;
    const body = d.querySelector('.f-doc');
    /** Le texte de la première section du chapitre, lu dans le manuel ; faux si le manuel est introuvable. */
    const fill = async () => {
      const sec = first || howTo(split(await manual(c)).chapters[id]);
      if (!sec) {
        body.innerHTML = `<p class="f-muted">${esc(c.t(T.missing))}</p>`;
        return false;
      }
      body.innerHTML = md(sec.body).html;
      labelTables(body, c.t);
      // le chapitre de l'écran d'aide porte les mêmes ancres : ici elles ne sont que des repères (data-a), jamais deux id
      for (const n of body.querySelectorAll('a[id]')) {
        n.dataset.a = n.id;
        n.removeAttribute('id');
      }
      return true;
    };
    let ready = null;
    fills.set(d, () => ready ||= fill().then(ok => ok || (ready = null)));
    d.querySelector('[data-x]').onclick = async e => {
      e.preventDefault(); // le bouton est dans le <summary> : il ne plie ni ne déplie
      e.stopPropagation();
      d.remove();
      await setHidden(c, id, true);
    };
    d.addEventListener('toggle', async () => {
      if (d.open) fills.get(d)();
      const s = (await c.own.get('device/help.json').catch(() => null)) || {};
      await c.own.put('device/help.json', {
        ...s,
        open: {
          ...(s.open || {}),
          [id]: d.open
        },
        updated_at: new Date().toISOString()
      });
    });
    if (d.open) await fills.get(d)(); // resté ouvert sur cet appareil : son texte est là dès qu'il est posé
    return d;
  }
  /** ctx.help d'un module : open(sujet) ouvre son panneau (au paragraphe dont le sujet en gras commence par sujet, l'aide est alors chargée) ;
   *  link(id) rend l'adresse d'un chapitre ; joinLink() (frame/app.js, SogHelp.joinLink) rend, par une promesse (il charge l'aide lui-même : la carte d'un module est dessinée avant), la ligne « Vous rejoignez une compagnie ? » de l'accueil, texte et geste ; null si l'aide ne se charge pas. */
  function forModule(id, view) {
    return Object.freeze({
      open(subject = '') {
        const d = view.querySelector(`[data-help="${CSS.escape(id)}"]`);
        if (!d) return false;
        d.open = true;
        const s = String(subject).toLowerCase();
        // SOG-0729 : le texte du pli est lu à la demande : on défile quand il est là
        (fills.get(d)?.() ?? Promise.resolve()).then(() => {
          const p = s && ([...d.querySelectorAll('p')].find(x => x.querySelector('strong')?.textContent.toLowerCase().startsWith(
              s)) ||
            d.querySelector(`[data-a="${CSS.escape(subject)}"]`)?.closest('p, li'));
          (p || d).scrollIntoView({
            block: 'start',
            behavior: 'smooth'
          });
        });
        return true;
      },
      link: (m = id) => `#help?m=${encodeURIComponent(m)}`
    });
  }

  /** Liste des tutoriels (liens #help?t=<id>), « (en anglais) » quand la langue de l'appli manque ; fromIndex : les langues
   *  viennent de l'index (chapters.json), aucun tutoriel n'est lu (la carte d'accueil, SOG-0729) ; first : seulement les tutoriels des premiers pas (pas ceux de docs/tutorial, comme « Mettre à jour »). */
  async function tutorialList(c, fromIndex = false, first = false, level = 0) {
    if (c.tutorials === false) return ''; // les tutoriels sont ceux de Pilote : pas dans le manuel d'une autre application
    const idx = (await index(c))?.tutorials,
      known = fromIndex ? idx : null;
    const items = await Promise.all(TUTORIALS.filter(x => !(first && x.dir) && (!level || x.level === level)).map(async x => {
      // une page de docs/tutorial n'est jamais lue pour être listée : ses langues viennent de l'index, et l'écran dit sa cause s'il ne peut pas la lire
      const langs = known?.[x.id] || (x.dir ? idx?.[x.id] : null),
        lang = langs && tutorialLangs(c).find(k => langs.includes(k)),
        got = langs ? lang && {
          lang
        } : await tutorial(c, x.id);
      return got ? `<li><a href="#help?t=${encodeURIComponent(x.id)}">${esc(c.t(x.title))}</a>${got.lang !== c.lang() ? ` <span class="f-muted">${esc(c.t(T.inEnglish))}</span>` : ''}</li>` : '';
    }));
    return items.join('');
  }
  /** La carte d'accueil vient d'être posée sur un écran : elle ne reviendra pas sur les suivants (SOG-0131, « UNE seule fois, sur le premier écran ouvert, puis dans l'aide ») ; la carte
   *  posée reste sous les yeux jusqu'à ce que l'écran change. */
  async function seen(c) {
    const s = (await c.own.get('device/help.json').catch(() => null)) || {};
    if (s.welcomed) return;
    await c.own.put('device/help.json', {
      ...s,
      welcomed: new Date().toISOString(),
      densityNoted: new Date()
        .toISOString(), // la carte porte la ligne « Espacement » : sa lectrice n'a pas besoin de la note (densityNews)
      updated_at: new Date().toISOString()
    }).catch(() => {});
  }
  /** SOG-0924 (n° 11) : une note, une seule fois, à l'ordinateur seulement, pour celui qui avait vu la carte d'accueil AVANT que l'espacement compact n'existe (device/help.json : welcomed sans
   *  densityNoted). Qui a vu la carte depuis (densityNoted posé à sa pose), qui est déjà en compact, ou qui est sur un téléphone (la ligne n'y est pas dessinée : le réglage est sans effet) n'en a
   *  pas ; un téléphone n'écrit rien, la note viendra à l'ordinateur. Le drapeau est écrit AVANT la note (une écriture qui échoue : pas de note, jamais deux). */
  let newsTold = false;
  async function densityNews(c) {
    if (newsTold || !document.documentElement.classList.contains('f-desk')) return;
    newsTold = true;
    const s = (await c.own.get('device/help.json').catch(() => null)) || {};
    if (!s.welcomed || s.densityNoted) return;
    const ok = await c.own.put('device/help.json', {
      ...s,
      densityNoted: new Date().toISOString(),
      updated_at: new Date().toISOString()
    }).then(() => true, () => false);
    if (ok && c.design?.()?.density !== 'compact') c.notify(c.t(T.densityNews), 'info', {
      key: 'density-news',
      action: { // sans délai (pas de ms) : la note reste jusqu'à sa fermeture ou à son geste
        label: c.t(T.densityOpen),
        run: () => void(location.hash = '#settings?card=display')
      }
    });
  }
  /** La ligne « Espacement : Confortable · Compact » de la carte d'accueil (SOG-0924) : deux boutons radio, le choix est appliqué et gardé aussitôt par le cadre (c.saveDesign) ; vide sans lui. */
  const densityRow = c => {
    if (typeof c.saveDesign !== 'function') return '';
    const cur = c.design?.()?.density === 'compact' ? 'compact' : 'comfort';
    return `<div data-density-row><span>${esc(c.t(T.welcomeDensity))} :</span><div class="f-pills" role="radiogroup" aria-label="${esc(c.t(T.welcomeDensity))}">${['comfort', 'compact'].map(k => `<label class="f-pill"><input type="radio" name="welcomeDensity" data-density-pick="${k}" ${cur === k ? 'checked' : ''}><span>${esc(c.t(T.welcomeDensities[k]))}</span></label>`).join('')}</div></div>`;
  };
  /** La ligne « Vous rejoignez une compagnie ? Commencez ici » (lien vers l'assistant « Rejoindre la compagnie ») : celle de la carte d'accueil, qui la pose, et celle que ctx.help.joinLink() rend à un module dont la carte
   *  remplace l'accueil (la carte « base absente » de Carburant, 15 déc. 2026, l'ergonome) : un seul texte, un seul geste. Importer une configuration vaut ouverture : l'accueil ne revient plus (welcomed). */
  function joinLink(c) {
    const p = document.createElement('p'),
      a = document.createElement('a');
    a.href = '#settings?join=1';
    a.dataset.import = '';
    a.textContent = c.t(T.welcomeImport);
    a.onclick = () => welcomed(c);
    p.append(a);
    return p;
  }
  /** Carte d'accueil de la première ouverture : les tutoriels ; null une fois vue (posée une fois, fermée, ou un tutoriel ouvert). */
  async function welcome(c) {
    const s = (await c.own.get('device/help.json').catch(() => null)) || {};
    if (s.welcomed) return null;
    // tant que la base aéronautique manque, la carte « base absente » d'AeroDB est la carte des premiers pas (l'état du poste et UN geste) : pas deux cartes sur l'écran ; la carte d'accueil
    // (les tutoriels) vient à la première base construite, son drapeau « welcomed » n'est pas touché (15 déc. 2026, l'ergonome)
    if (await c.firstStepsCard?.().catch(() => false)) return null;
    const list = await tutorialList(c, true, true);
    if (!list) return null;
    const d = document.createElement('div');
    d.className = 'f-card f-welcome';
    d.dataset.welcome = '';
    d.innerHTML = `<div class="f-row"><b>${esc(c.t(T.welcome))}</b><button type="button" data-x aria-label="${esc(c.t(T.close))}">✕</button></div><ul>${list}</ul><p class="f-muted">${esc(c.t(T.welcomeLater))}</p>${densityRow(c)}`;
    d.querySelector('[data-x]').onclick = () => {
      d.remove();
      welcomed(c);
    };
    d.querySelectorAll('[data-density-pick]').forEach(i => i.addEventListener('change', () => c.saveDesign({
      ...(c.design?.() || {}),
      density: i.dataset.densityPick
    })));
    d.append(joinLink(c));
    return d;
  }
  /** Écran d'un tutoriel (#help?t=<id>) : « ← Le manuel », le texte et ses captures, puis le tutoriel suivant ; la
   *  carte d'accueil ne revient plus. */
  /** Les liens d'une page de docs/tutorial lue dans l'aide : « <id>.<langue>.md » vers une page connue ouvre cette page (dans la langue de l'écran), « ../MANUEL_UTILISATEUR.md » le manuel du cadre. */
  const docsLink = href => {
    const m = /^([\w.-]+?)\.(?:fr|en|de|es)\.md(?:#(.*))?$/.exec(href);
    if (m && pageOf(m[1])) return `#help?t=${encodeURIComponent(m[1])}${m[2] ? `&a=${encodeURIComponent(m[2])}` : ''}`;
    return /^\.\.\/MANUEL_UTILISATEUR\.md(?:#.*)?$/.test(href) ? '#help' : null;
  };
  const SEP = ' · '; // le séparateur des liens d'une même ligne (docs/tutorial)
  /** Le texte d'une page de docs/tutorial sans ses liens « autre langue » (« *[English version](<id>.en.md) · … * » en tête) : l'aide a une langue par écran. */
  function withoutLangLinks(text, id) {
    const own = new RegExp(`^\\[[^\\]]*\\]\\(${id.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\.(?:fr|en|de|es)\\.md\\)$`),
      lines = text.split('\n');
    const head = lines.findIndex(l => l.startsWith('## '));
    return lines.flatMap((line, i) => {
      const m = (head < 0 || i < head) && /^\*(.+)\*$/.exec(line.trim());
      if (!m) return [line];
      const parts = m[1].split(SEP),
        kept = parts.filter(x => !own.test(x.trim()));
      return kept.length === parts.length ? [line] : kept.length ? ['*' + kept.join(SEP) + '*'] : [];
    }).join('\n');
  }
  async function tutorialScreen(view, c, id, q) {
    const x = pageOf(id),
      i = TUTORIALS.findIndex(t => t.id === id),
      got = x ? await tutorial(c, id) : null;
    if (!got) {
      // une page de docs/tutorial qui ne se lit pas dit sa cause et le fichier qui se lit hors ligne : jamais une page blanche
      const file = `${DOCS}${id}.${c.lang() === 'fr' ? 'fr' : 'en'}.html`,
        cause = x?.dir ? fails[id] || 'absent' : '';
      view.innerHTML = `<h1>${esc(c.t(x?.title || T.title))}</h1><p class="f-card"${cause ? ` data-tutorial-cause="${cause}"` : ''}>${esc(cause === 'offline' ? c.t(T.docOffline, { f: file }) : cause ? c.t(T.docAbsent) : c.t(T.missing))}</p>`;
      return;
    }
    welcomed(c);
    const r = x.dir ? md(withoutLangLinks(got.text, id), new URL(x.dir, c.root).href, docsLink) : md(got.text, new URL(
        'frame/help/tutorial/', c.root).href),
      next = i >= 0 && !TUTORIALS[i + 1]?.dir ? TUTORIALS[i + 1] :
      null, // « Tutoriel suivant » : un tutoriel des premiers pas, jamais « Mettre à jour »
      doc = document.createElement('article');
    doc.className = 'f-doc f-tut';
    doc.dataset.tutorial = id;
    if (got.lang !== c.lang()) doc.lang = got.lang;
    doc.innerHTML = r.html;
    const back = `<a href="#help">${esc(c.t(T.manual))}</a>`;
    view.innerHTML = `<div class="f-docbar"><p class="f-back">${back}</p>${reportBtn(c)}</div>`;
    view.append(doc);
    view.insertAdjacentHTML('beforeend', `<p class="f-back">${next ? `<a href="#help?t=${encodeURIComponent(next.id)}">${esc(c.t(T.next, { t: c.t(next.title) }))}</a> · ` : ''}${back}</p>`);
    labelTables(doc, c.t);
    // permaliens des titres : restent sur ce tutoriel
    for (const a of doc.querySelectorAll('a.doc-anchor')) a.setAttribute('href', a.getAttribute('href').replace('#help?', `#help?t=${encodeURIComponent(id)}&`));
    const target = q.a ? doc.querySelector(`[id="${CSS.escape(q.a)}"]`) : null;
    // la page s'ouvre en haut (le routeur l'y a remise) : on ne défile que vers une ancre demandée, dont le titre garde sa marge sous l'en-tête collant (scroll-margin-top) ;
    // défiler vers la zone elle-même cachait la barre « ← Le manuel / Signaler » sous l'en-tête
    if (target) setTimeout(() => target.scrollIntoView({
      block: 'start'
    }), 0);
  }

  /** « Toute l'aide » (#help?all=1) : les manuels des applications que l'appareil ouvre, puis les tutoriels (ceux de Pilote,
   *  à l'adresse de Pilote quand on est ailleurs). */
  async function indexScreen(view, c) {
    const apps = c.apps?.() || [],
      pilot = apps.find(a => a.id === 'pilot');
    const tuts = await tutorialList({
      ...c,
      tutorials: true
    });
    const list = c.tutorials === false && pilot ? tuts.replace(/href="#help\?t=/g, `href="${esc(pilot.href)}?t=`) : tuts;
    view.innerHTML = `<div class="f-docbar"><p class="f-back"><a href="#help">${esc(c.t(T.manual))}</a></p>${reportBtn(c)}</div><div class="f-doc" data-help-index><h1>${esc(c.t(T.all))}</h1><p class="f-muted">${esc(c.t(T.allIntro))}</p>
      <h2>${esc(c.t(T.manuals))}</h2><ul data-help-manuals>${apps.map(a => `<li><a href="${esc(a.href)}" data-app="${esc(a.id)}">${esc(c.t(T.manualOf, { a: a.name }))}</a></li>`).join('')}</ul>
      ${list ? `<h2>${esc(c.t(T.tutorials))}</h2><ul data-help-tutorials>${list}</ul>` : ''}</div>`;
  }

  /** Écran d'aide : le manuel entier, texte d'abord, ouvert au chapitre q.m ou à l'ancre q.a ; en tête, le lien « Toute
   *  l'aide » et le sommaire (replié sur un téléphone) ; « Commencer par… » (les tutoriels) au début du manuel ; q.t : un
   *  tutoriel ; q.all : l'index de toute l'aide. */
  /** Un document de la suite (licence, journal des changements, version) lu dans l'aide : mis en forme, dans le cadre, avec le retour à l'aide ; jamais le fichier brut dans un onglet (SOG-0275). */
  async function suiteDocScreen(view, c, id) {
    const path = SUITE_DOCS[id];
    let text = '';
    try {
      const r = path ? await fetch(new URL(path, c.root), {
        cache: 'no-cache'
      }) : null;
      text = r?.ok ? await r.text() : '';
    } catch {
      text = '';
    }
    if (!text) {
      view.innerHTML = `<p class="f-back"><a href="#help">${esc(c.t(T.manual))}</a></p><h1>${esc(c.t(T.title))}</h1><p class="f-card" data-doc-missing>${esc(c.t(T.docMissing))}</p>`;
      return;
    }
    const doc = document.createElement('article');
    doc.className = 'f-doc';
    doc.dataset.suiteDoc = id;
    doc.innerHTML = md(text, new URL(path, c.root).href).html;
    view.innerHTML = `<div class="f-docbar"><p class="f-back"><a href="#help">${esc(c.t(T.manual))}</a></p>${reportBtn(c)}</div>`;
    view.append(doc);
    labelTables(doc, c.t);
    for (const a of doc.querySelectorAll(
        'a[href]')) { // un lien du texte vers un fichier de la suite (LICENSES/*.txt) : le site, dans un onglet
      const h = a.getAttribute('href');
      if (!/^(#|https?:)/i.test(h)) {
        a.href = new URL(h, new URL(path, c.root)).href;
        a.target = '_blank';
        a.rel = 'noopener';
      }
    }
  }
  async function screen(view, c, q = {}) {
    // chaque vue d'aide s'ouvre en haut : le routeur ne remet pas la page en haut d'une vue d'aide à l'autre (du manuel défilé à un tutoriel, du pied d'un tutoriel au suivant) ;
    // une ancre demandée défile ensuite jusqu'à elle (après la mise en page)
    scrollTo(0, 0);
    if (q.d && SUITE_DOCS[q.d]) return suiteDocScreen(view, c, q.d);
    if (q.t) return tutorialScreen(view, c, q.t, q);
    if (q.all) return indexScreen(view, c);
    const text = await manual(c);
    if (!text) {
      view.innerHTML = `<h1>${esc(c.t(T.title))}</h1><p class="f-card">${esc(c.t(T.missing))}</p>`;
      return;
    }
    const hidden = ((await c.own.get('device/help.json').catch(() => null)) || {}).hidden || {}; // cartes masquées (✕)
    // une seule passe de rendu : ancres uniques dans tout le manuel ; un chapitre = son titre « # » (un seul par
    // chapitre, vérifié par build_help.py), dans l'ordre des marqueurs <!-- chapter: <id> --> ; les titres « # » de
    // l'introduction viennent avant
    const {
      intro: introText,
      chapters
    } = split(text);
    // les images des chapitres (img/<id>.<langue>.png, frame/help/manual/shots.json) : relatives au dossier du manuel ; chargées à la vue (loading="lazy" du rendu), jamais dans le pli « Comment s'en servir »
    const r = md(text, new URL('frame/help/', c.root).href),
      heads = r.headings.filter(h => h.level <= 2),
      ids = Object.keys(chapters),
      introH1 = (introText.match(/^# /gm) || []).length,
      chapterOf = Object.fromEntries(r.headings.filter(h => h.level === 1).slice(introH1).map((h, i) => [h.id, ids[i]]));
    const toc = `<details class="f-card f-toc" data-toc ${innerWidth > 760 ? 'open' : ''}><summary>${esc(c.t(T.contents))} ▾</summary><ul>${heads.map(h => `<li class="f-toc${h.level}"><a href="#help?a=${encodeURIComponent(h.id)}">${esc(h.text)}</a></li>`).join('')}</ul></details>`;
    const back = `<p class="f-back"><a href="#help?a=top">${esc(c.t(T.back))}</a></p>`;
    const tmp = document.createElement('div');
    tmp.innerHTML = r.html;
    const intro = document.createElement('div'),
      sections = [];
    intro.className = 'f-doc';
    intro.dataset.doc = '';
    for (const n of [...tmp.childNodes]) {
      const m = n.nodeName === 'H1' && chapterOf[n.id];
      if (m) {
        const sec = document.createElement('section');
        sec.className = 'f-doc';
        sec.dataset.chapter = m;
        sections.push(sec);
      }
      (sections.at(-1) || intro).append(n);
    }
    for (const sec of sections) {
      sec.insertAdjacentHTML('beforeend', back);
      const id = sec.dataset.chapter;
      // « Revoir les premiers pas » sous le titre d'un chapitre dont la carte est masquée sur cet appareil
      if (hidden[id]) sec.querySelector('h1').insertAdjacentHTML('afterend',
        `<p class="f-howto-show"><a href="#${esc(id)}" data-howto-show="${esc(id)}">${esc(c.t(T.showAgain))}</a></p>`);
    }
    view.replaceChildren(intro);
    intro.insertAdjacentHTML('afterbegin', `<div class="f-docbar"><p class="f-rm-link">${document.querySelector('meta[name="sog-absent"][content~="roadmap"]') ? '' : `<a href="#roadmap">${esc(c.t(T.roadmap))}<span class="f-rm-more">${esc(c.t(T.roadmapMore))}</span></a>`}</p>${reportBtn(c)}</div>`);
    // « Commencer par… » : les tutoriels, après le titre du manuel
    // les tutoriels rangés par niveau (le niveau de l'appareil ouvert), et en tête « Revoir le tutoriel » : les cartes du premier démarrage, sans rien changer
    const groups = c.tutorials === false ? '' : (await Promise.all([1, 2, 3].map(async n => {
      const l = await tutorialList(c, false, false, n);
      return l ? `<details class="f-tgroup" data-level-group="${n}"${n === (c.level?.() || 1) ? ' open' : ''}><summary><b>${esc(c.t(window.FrameLevelBlock.LEVELS[n - 1][0]))}</b>${n === (c.level?.() || 1) ? `<small>${esc(c.t(T.yourLevel))}</small>` : ''}</summary><ul>${l}</ul></details>` : '';
    }))).join('');
    if (groups)(intro.querySelector('h1 ~ p:not(.f-rm-link)') || intro.querySelector('h1') || intro.firstChild).insertAdjacentHTML(
      'afterend',
      `<div class="f-card f-start" data-start><b>${esc(c.t(T.start))}</b>${window.SogTutorial ? `<p data-review><button type="button" data-review-tutorial>${esc(c.t(T.review))}</button> <span class="f-muted">${esc(c.t(T.reviewHint))}</span></p>` : ''}${groups}</div>`);
    view.querySelector('[data-review-tutorial]')?.addEventListener('click', () => window.SogTutorial.start(c, {
      review: true
    }));
    // en tête : « Toute l'aide », puis le sommaire de ce manuel ; le chapitre demandé vient au haut de l'écran plus bas
    intro.insertAdjacentHTML('beforebegin', `<p class="f-help-all"><a href="#help?all=1" data-help-all>${esc(c.t(T.all))}</a></p>${toc}`);
    view.append(...sections);
    labelTables(view, c.t);
    // texte d'abord : le chapitre demandé (ou l'ancre) en tête de l'écran ; « ↑ Sommaire » ouvre le sommaire
    for (const a of view.querySelectorAll('[data-howto-show]')) a.onclick = e => {
      e.preventDefault();
      showAgain(c, a.dataset.howtoShow);
    };
    // l'ancre demandée (une ancre inconnue retombe sur le chapitre) ; surlignée seulement quand elle vient du « ? » d'un
    // module (m et a ensemble), pas d'un lien du sommaire
    const byId = a => view.querySelector(`[id="${CSS.escape(a)}"]`) || view.querySelector(`a[id="${CSS.escape(a)}"]`),
      chapter = q.m ? view.querySelector(`[data-chapter="${CSS.escape(q.m)}"]`) : null,
      target = q.a === 'top' ? view.querySelector('[data-toc]') : (q.a && byId(q.a)) || chapter;
    if (q.a === 'top') target.open = true;
    // après la mise en page (pas requestAnimationFrame : arrêté dans un onglet en arrière-plan)
    if (target) setTimeout(() => {
      const mark = q.m && q.a && target !== chapter ? target.closest('p, li, h1, h2, h3, h4, h5, h6') || target : null;
      (mark || target).scrollIntoView({
        block: 'start'
      });
      if (mark) highlight(mark);
    }, 0);
  }

  window.SogHelp = {
    panel,
    forModule,
    files,
    screen,
    welcome,
    joinLink,
    seen,
    densityNews,
    split,
    howTo,
    T
  };
})();
