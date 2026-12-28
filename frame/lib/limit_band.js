/* La bande sous l'en-tête (l'attente d'une mise en ordre de data/, le jeton expiré, la limite de requêtes du dépôt) et son annonce vocale, sorties de frame/app.js en bloc (commit de
 * déplacement, 28 déc. 2026 : le plafond de taille, I65) : le même code, sans changement de comportement. Script classique : window.FrameLimitBand.make({ $, t, T, JP, tokenExp }) rend paintLimit(s) ;
 * ce que le cadre sait lui est passé : `$` (getElementById), `t` la traduction, `T` ses textes, `JP()` la pastille des travaux, `tokenExp()` le lecteur d'expiration du jeton (chargé plus tard : null d'abord). */
(() => {
  'use strict';

  function make({
    $,
    t,
    T,
    JP,
    tokenExp
  }) {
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
      const TOKEN_EXP = tokenExp();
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
      sayState(s.rateLimit ? s.rateLimit.lasting ? 'lasting' : 'limit' : s.building && s.treeKnown ? 'building' : expired ? 'expired' :
        '',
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
    return paintLimit;
  }
  window.FrameLimitBand = {
    make
  };
})();
