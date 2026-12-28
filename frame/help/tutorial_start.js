/* Le tutoriel du premier démarrage (alpha 7, décisions de l'utilisateur et de l'ergonome du 21 déc. 2026) : trois cartes, une à la fois, SOUS les doigts sur un téléphone
 * (feuille du bas) et centrées sur un écran large ; « Passer » est toujours là. « Bienvenue » (la langue, trois lignes, « Régler la suite à ma main »), « Votre trigramme »,
 * « Votre terrain habituel » (le même bloc que Réglages › Identité). La fin ouvre « Préparer un vol » (Carburant).
 *
 * Il remplace la carte d'accueil de l'aide et la pastille « Trigramme ? » : un appareil NEUF (frame/lib/first_start.js) le voit une fois ; l'aide le rouvre (`review`) sans rien changer.
 * Un seul tutoriel à la fois : un rechargement des documents de l'appareil (le niveau, l'identité) ne le relance pas. Le rang de la carte survit au rechargement de la page (la langue).
 *
 * Aucun texte n'est réécrit après coup : chaque carte est dessinée avec sa valeur (le niveau et la langue d'abord choisis, l'identité lue). Script classique : window.SogTutorial. */
(() => {
  'use strict';

  const STEP = 'sogFrame:tutorialStep', // le rang de la carte, gardé le temps d'un rechargement de la page (le changement de langue)
    HAND = 'sogFrame:tutorialHand'; // « Régler la suite à ma main » ouvert
  const SETTLE_MS = 300; // la carte qui vient d'arriver ne répond à aucun appui avant ce délai (un double appui n'est qu'un appui)

  const T = {
    step: ['Carte {i} sur {n}', 'Card {i} of {n}', 'Karte {i} von {n}', 'Tarjeta {i} de {n}'],
    skip: ['Passer', 'Skip', 'Überspringen', 'Omitir'],
    close: ['Fermer', 'Close', 'Schließen', 'Cerrar'],
    back: ['Retour', 'Back', 'Zurück', 'Atrás'],
    next: ['Suivant', 'Next', 'Weiter', 'Siguiente'],
    prepare: ['Préparer un vol', 'Prepare a flight', 'Einen Flug vorbereiten', 'Preparar un vuelo'],
    welcomeTitle: ['Bienvenue dans Pilote', 'Welcome to Pilot', 'Willkommen bei Pilot', 'Bienvenido a Piloto'],
    lines: [
      ['Pilote rassemble la préparation et le suivi d’un vol : carburant et niveau, carte, compte rendu, vos vols.',
        'Pilot brings together the preparation and follow-up of a flight: fuel and level, map, report, your flights.',
        'Pilot vereint Vorbereitung und Nachbereitung eines Fluges: Treibstoff und Flugfläche, Karte, Bericht, Ihre Flüge.',
        'Piloto reúne la preparación y el seguimiento de un vuelo: combustible y nivel, mapa, informe, sus vuelos.'
      ],
      ['Elle marche sur un téléphone comme sur un ordinateur.', 'It works on a phone as well as on a computer.',
        'Sie läuft auf einem Telefon wie auf einem Computer.', 'Funciona en un teléfono igual que en un ordenador.'
      ],
      ['Rien à créer pour commencer.', 'Nothing to create to get started.', 'Zum Anfangen ist nichts anzulegen.',
        'No hay nada que crear para empezar.'
      ]
    ],
    demo: ['Voir la démo', 'See the demo', 'Die Demo ansehen', 'Ver la demo'],
    demoTitle: ['Un vol d’exemple', 'An example flight', 'Ein Beispielflug', 'Un vuelo de ejemplo'],
    demoLead: [
      'Déjà rempli, de Toulouse à Bordeaux : le devis, la carte et le profil, sans compte ni réglage.',
      'Already filled in, from Toulouse to Bordeaux: the quote, the map and the profile, with no account and no setting.',
      'Schon ausgefüllt, von Toulouse nach Bordeaux: die Berechnung, die Karte und das Profil, ohne Konto und ohne Einstellung.',
      'Ya rellenado, de Toulouse a Burdeos: el cálculo, el mapa y el perfil, sin cuenta ni ajuste.'
    ],
    demoFailed: [
      'Le vol d’exemple n’a pas pu être ouvert.', 'The example flight could not be opened.',
      'Der Beispielflug konnte nicht geöffnet werden.',
      'No se pudo abrir el vuelo de ejemplo.'
    ],
    hand: ['Régler la suite à ma main', 'Set the suite up my way', 'Die Suite nach meinen Wünschen einstellen',
      'Configurar la suite a mi manera'
    ],
    handSmall: ['pour qui sait déjà', 'for those who already know', 'für alle, die es schon wissen', 'para quien ya sabe'],
    allSettings: ['Tous les réglages', 'All settings', 'Alle Einstellungen', 'Todos los ajustes'],
    spacing: ['Espacement', 'Spacing', 'Abstand', 'Espaciado'],
    densities: {
      comfort: ['Confortable', 'Comfortable', 'Komfortabel', 'Cómodo'],
      compact: ['Compact', 'Compact', 'Kompakt', 'Compacto']
    },
    whoTitle: ['Votre trigramme', 'Your trigram', 'Ihr Kürzel', 'Su trigrama'],
    who: ['Trigramme', 'Trigram', 'Kürzel', 'Trigrama'],
    whoHint: [
      'Trois lettres qui signent vos documents. Sans lui, ils restent sur cet appareil. Vous pouvez le régler plus tard : ⚙ Réglages › Identité.',
      'Three letters that sign your documents. Without it they stay on this device. You can set it later: ⚙ Settings › Identity.',
      'Drei Buchstaben, die Ihre Dokumente unterzeichnen. Ohne sie bleiben sie auf diesem Gerät. Sie können es später einstellen: ⚙ Einstellungen › Identität.',
      'Tres letras que firman sus documentos. Sin él se quedan en este dispositivo. Puede indicarlo más tarde: ⚙ Ajustes › Identidad.'
    ],
    whoBad: ['Deux à cinq lettres ou chiffres.', 'Two to five letters or digits.', 'Zwei bis fünf Buchstaben oder Ziffern.',
      'De dos a cinco letras o cifras.'
    ],
    levelTitle: ['Niveau', 'Level', 'Stufe', 'Nivel'],
    homeTitle: ['Votre terrain habituel', 'Your home airfield', 'Ihr Heimatflugplatz', 'Su aeródromo habitual'],
    homeLead: ['Les aérodromes et une liste d’aéronefs sont déjà là, sans compte : tapez un code ou un nom, choisissez dans la liste.',
      'The airfields and a list of aircraft are already there, no account needed: type a code or a name, pick from the list.',
      'Die Flugplätze und eine Liste von Luftfahrzeugen sind schon da, ohne Konto: Tippen Sie einen Code oder Namen und wählen Sie aus der Liste.',
      'Los aeródromos y una lista de aeronaves ya están, sin cuenta: escriba un código o un nombre y elija en la lista.'
    ],
    homeHint: ['Facultatif. Vous pourrez le régler plus tard : ⚙ Réglages › Identité.',
      'Optional. You can set it later: ⚙ Settings › Identity.',
      'Optional. Sie können es später einstellen: ⚙ Einstellungen › Identität.',
      'Opcional. Puede indicarlo más tarde: ⚙ Ajustes › Identidad.'
    ]
  };

  let open = null, // le tutoriel en cours (un seul)
    suspended =
    false; // « Voir la démo » l'a suspendu (ni passé ni fait) : un rechargement des documents de la page ne le rouvre pas ; `again` (« Revoir le tutoriel » d'un module) le rouvre

  /** Le tutoriel : `ctx` est le contexte de l'aide du cadre ; `o.review` : relu depuis l'aide, rien n'est marqué fait. Rend une promesse résolue à la fermeture. */
  function start(ctx, o = {}, again = false) {
    // un lien « Rejoindre la compagnie » ou une configuration reçue passe avant le tutoriel ; un seul tutoriel à la fois
    if (open) return open.done;
    if (suspended && !again) return Promise.resolve();
    suspended = false;
    if (!o.review && /[?&](join|config)=/.test(location.hash)) return Promise.resolve();
    const t = (row, v) => ctx.t(row, v),
      esc = s => window.FrameEsc(s),
      lang = ctx.lang(),
      review = !!o.review;
    // la carte du terrain habituel ne se pose que si AeroDB sait lire la liste des aérodromes (`reference`) : sans lui, le tutoriel n'a que deux cartes, puis trois dès qu'il existe
    const deck = () => ctx.aerodb?.()?.reference ? ['first', 'who', 'home'] : ['first', 'who'];
    let i = Math.min(deck().length - 1, Math.max(0, +(sessionStorage.getItem(STEP) || 0))),
      handOpen = sessionStorage.getItem(HAND) === '1',
      homeMount = null;
    const host = document.createElement('div');
    host.className = 'f-tuto';
    host.dataset.tutorial = review ? 'review' : 'first';
    let finish;
    const done = new Promise(res => finish = res);

    let ended = false, // la carte ne part qu'une fois : un second appui sur « Préparer un vol » ou « Passer » ne marque pas deux fois
      shut =
      0; // un appui = une étape : tant que Date.now() < shut (ou qu'un geste est en cours : Infinity), un autre appui, sur la carte qui part comme sur la nouvelle, ne fait rien
    /** Le geste d'un bouton de navigation (« Suivant », « Retour », « Passer », « Préparer un vol ») : UN seul à la fois, et la carte qui vient d'arriver ne répond pas avant SETTLE_MS (un double appui
     *  tombait sur « Suivant » de la carte 2 et sautait « Votre trigramme »). Le moteur le fait pour tous les boutons, jamais bouton par bouton. */
    const once = fn => async ev => {
      if (Date.now() < shut) return;
      shut = Infinity;
      try {
        await fn(ev);
      } finally {
        shut = Date.now() + SETTLE_MS;
      }
    };

    /** La fin : la carte part, le tutoriel est marqué fait (sauf relu), le rang gardé s'efface ; `go` : une adresse où aller. */
    const end = async (go, keep) => {
      if (ended) return;
      ended = true;
      const at = location
        .hash; // l'adresse au moment où la carte part : si le pilote en change pendant l'écriture de la marque, sa navigation reste (K3258)
      if (homeMount) homeMount.stop();
      document.removeEventListener('keydown', onKey);
      host.remove();
      sessionStorage.removeItem(STEP);
      sessionStorage.removeItem(HAND);
      if (keep) suspended = true; // la démo : le tutoriel n'est pas fait, il revient au prochain démarrage
      else if (!review) await window.FrameFirstStart.finish(ctx.own).catch(() => {});
      // le garde ne tombe qu'après la marque « fait » : la page qui relit ses documents (le terrain habituel vient d'être écrit) ne rouvre pas un second tutoriel pendant l'écriture
      open = null;
      if (go && location.hash === at) location.hash = go;
      finish();
    };
    const onKey = e => {
      if (e.key !== 'Escape' || document.querySelector('.f-modal'))
        return; // une question ouverte (« Voir la démo ») prend Échap, le tutoriel reste
      e.preventDefault();
      end();
    };

    const stepline = () => `<div class="f-tuto-step" aria-hidden="true">${deck().map((_, k) => `<i${k <= i ? ' data-on' : ''}></i>`).join('')}<span>${esc(t(T.step, { i: i + 1, n: deck().length }))}</span></div>`;

    const densityRow = () => {
      const cur = ctx.design?.()?.density === 'compact' ? 'compact' : 'comfort';

      return typeof ctx.saveDesign !== 'function' ? '' : `<div data-density-row><span>${esc(t(T.spacing))} :</span><div class="f-pills" role="radiogroup" aria-label="${esc(t(T.spacing))}">${['comfort', 'compact'].map(k => `<label class="f-pill"><input type="radio" name="sogTutoDensity" data-density-pick="${k}"${k === cur ? ' checked' : ''}><span>${esc(t(T.densities[k]))}</span></label>`).join('')}</div></div>`;
    };

    const body = {
      first: () => `<h2>${esc(t(T.welcomeTitle))}</h2>${window.FrameLang.html(t, esc)}
        <div class="f-tuto-lines">${T.lines.map(l => `<p>${esc(t(l))}</p>`).join('')}</div>
        <section class="f-tuto-demo" data-demo><h3>${esc(t(T.demoTitle))}</h3><p>${esc(t(T.demoLead))}</p><button type="button" class="primary" data-demo-go>${esc(t(T.demo))}</button></section>
        ${window.SogFrame.fold.fold({ // le pli du cadre (frame/lib/fold.js)
          cls: 'f-tuto-hand',
          attrs: { 'data-hand': true },
          open: !!handOpen,
          head: `<b>${esc(t(T.hand))}</b><small>${esc(t(T.handSmall))}</small>`,
          body: `<div>${window.FrameLevelBlock.html(t, esc, T.levelTitle, ctx.level(), () => '')}${densityRow()}<p><a href="#settings" data-all>${esc(t(T.allSettings))}</a></p></div>`
        })}`,
      who: () => `<h2>${esc(t(T.whoTitle))}</h2><label class="f-field">${esc(t(T.who))}<input data-tuto-tri value="${esc(ctx.identity().trigram || '')}" maxlength="5" placeholder="ABC" autocomplete="off" autocapitalize="characters" spellcheck="false"></label>
        <p class="f-muted" data-tuto-says>${esc(t(T.whoHint))}</p>`,
      home: () => `<h2>${esc(t(T.homeTitle))}</h2><p>${esc(t(T.homeLead))}</p><div data-home-slot data-value="${esc(ctx.identity().home || '')}"></div><p class="f-muted">${esc(t(T.homeHint))}</p>
        <div data-join></div>`
    };

    /** Le trigramme saisi à la carte 2 : vide, rien ; de la bonne forme, écrit avec l'identité ; sinon dit pourquoi et reste sur la carte. Rend vrai si l'on peut avancer. */
    async function saveTrigram() {
      const el = host.querySelector('[data-tuto-tri]'),
        v = String(el?.value || '').trim().toUpperCase();
      if (!el || !v || v === (ctx.identity().trigram || '')) return true;
      if (!/^[A-Z0-9]{2,5}$/.test(v)) {
        el.setAttribute('aria-invalid', 'true');
        host.querySelector('[data-tuto-says]').textContent = t(T.whoBad);
        return false;
      }
      await ctx.own.put('device/identity.json', {
        ...ctx.identity(),
        trigram: v,
        updated_at: new Date().toISOString()
      });
      await ctx.reload();
      return true;
    }

    /** Le bloc « Terrain habituel » de la carte 3 : le même que Réglages › Identité (frame/lib/home_field.js), posé après le dessin. */
    async function mountHome() {
      const slot = host.querySelector('[data-home-slot]');
      if (!slot) return;
      const H = await import(new URL('frame/lib/home_field.js', ctx.root).href).catch(() => null);
      if (!H || !slot.isConnected) return;
      slot.innerHTML = H.homeHtml(ctx.t, window.FrameEsc, slot.dataset.value);
      homeMount = H.mountHome(slot, {
        t: ctx.t,
        aerodb: ctx.aerodb?.(),
        // un lanceur sert cet appareil (le poste), pas un appareil appairé : le cadre l'a détecté avant de dessiner le tutoriel (SOG-0603)
        canBuild: () => {
          const L = ctx.launcherInfo?.();

          return !!L && !L.lan;
        },
        value: slot.dataset.value,
        save: async code => {
          await ctx.own.put('device/identity.json', {
            ...ctx.identity(),
            home: code,
            updated_at: new Date().toISOString()
          });
          await ctx.reload();
        }
      });
    }

    function paint() {
      if (homeMount) homeMount.stop();
      homeMount = null;
      const last = i === deck().length - 1,
        key = deck()[i];
      host.innerHTML = `<div class="f-tuto-card" role="dialog" aria-modal="true" aria-label="${esc(t(T.welcomeTitle))}">${stepline()}${body[key]()}
        <div class="f-row f-tuto-foot"><button type="button" class="f-link" data-skip>${esc(t(review ? T.close : T.skip))}</button><span></span>${i > 0 ? `<button type="button" data-back>${esc(t(T.back))}</button>` : ''}<button type="button" class="primary" data-next>${esc(t(last ? T.prepare : T.next))}</button></div></div>`;
      sessionStorage.setItem(STEP, String(i));
      wire(key);
      if (key === 'home') {
        mountHome();
        // « Vous rejoignez une compagnie ? » : la ligne de l'aide, un seul texte et un seul geste ; il emmène ailleurs, le tutoriel se ferme
        const join = window.SogHelp?.joinLink?.(ctx);
        if (join) {
          join.addEventListener('click', () => end());
          host.querySelector('[data-join]').append(join);
        }
      }
      (host.querySelector('[data-next]'))?.focus({
        preventScroll: true
      });
    }

    /** « Voir la démo » (frame/lib/demo_flight.js) : le vol d'exemple devient le vol en cours de cet appareil, Carburant s'ouvre dessus ; le pilote qui garde son vol reste sur la carte. */
    async function demo(ev) {
      const b = ev.currentTarget;
      b.disabled = true;
      try {
        const D = await import(new URL('frame/lib/demo_flight.js', ctx.root).href);
        if (await D.run(ctx) === 'placed') {
          await end('#fuel?step=result',
            true); // Carburant s'ouvre au pas « 4 Résultat » (l'adresse que Carburant lit une fois au montage, K2799)
        }
      } catch {
        ctx.notify?.(t(T.demoFailed), 'err');
      } finally {
        b.disabled = false;
      }
    }

    /** Les gestes d'une carte : la langue et le niveau écrivent aussitôt (le niveau sans recharger la page, la langue la recharge) ; l'espacement est appliqué par le cadre. */
    function wire(key) {
      host.querySelector('[data-skip]').onclick = once(() => end());
      host.querySelector('[data-back]')?.addEventListener('click', once(() => {
        i--;
        paint();
      }));
      host.querySelector('[data-next]').onclick = once(async () => {
        if (key === 'who' && !await saveTrigram()) return;
        if (i === deck().length - 1) return end('#fuel');
        i++;
        paint();
      });
      if (key === 'first') host.querySelector('[data-demo-go]').onclick = demo;
      if (key !== 'first') return;
      host.querySelector('[data-hand]').addEventListener('toggle', ev => sessionStorage.setItem(HAND, ev.target.open ? '1' : '0'));
      host.querySelector('select[data-lang-select]').addEventListener('change', ev => {
        if (!window.FrameLang.save(ev.target.value)) return;
        sessionStorage.setItem(HAND, host.querySelector('[data-hand]').open ? '1' : '0');
        ctx.reloadApp('reload: language'); // le cadre note ses propres rechargements (jamais pris pour une boucle)
      });
      window.FrameLevelBlock.wire(host);
      host.querySelectorAll('input[data-level]').forEach(r => r.addEventListener('change', async () => {
        await ctx.own.put('device/level.json', {
          level: +r.dataset.level,
          updated_at: new Date().toISOString()
        });
        await ctx.reload();
      }));
      host.querySelectorAll('[data-density-pick]').forEach(r => r.addEventListener('change', () => ctx.saveDesign({
        ...(ctx.design?.() || {}),
        density: r.dataset.densityPick
      })));
      host.querySelector('[data-all]').addEventListener('click', () => end());
    }

    open = {
      done
    };
    document.addEventListener('keydown', onKey);
    document.body.append(host);
    paint();

    return done;
  }

  window.SogTutorial = Object.freeze({
    start
  });
})();
