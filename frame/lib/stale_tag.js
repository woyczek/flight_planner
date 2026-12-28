/* Le cartouche de l'en-tête « Version ancienne · Recharger » (SOG-0168 : paintStale) et sa mise à la taille de l'en-tête (fitStale), sortis de frame/app.js en bloc (commit de déplacement,
 * 28 déc. 2026 : le plafond de taille, I65) : le même code, sans changement de comportement. Script classique : window.FrameStaleTag.make({ $, t, T, pageOlder, update }) rend { paintStale, fitStale } ;
 * ce que le cadre sait lui est passé : `$`, `t`, `T`, `pageOlder()` et `update()` (l'état de la version suivante, défini plus bas dans le cadre : un lecteur). */
(() => {
  'use strict';

  function make({
    $,
    t,
    T,
    pageOlder,
    update: getUpdate
  }) {
    /** Le cartouche de l'en-tête « Version ancienne · Recharger » (SOG-0168) : seulement quand la page est plus ancienne que le lanceur, ou qu'une
     *  version suivante est prête sur un appareil sans lanceur ; absent (hidden), il n'occupe rien. Écrit seulement si l'état change. */
    function paintStale() {
      const el = $('fStale');
      if (!el) return;
      const next = pageOlder() ? 'reload' : getUpdate().ready ? 'update' : '';
      if ((el.dataset.go || '') !== next) {
        el.dataset.go = next;
        el.hidden = !next;
      }
      if (!next) return void fitStale(); // pas de cartouche : la puce de la compagnie reprend sa place si elle tient
      // le libellé entier reste en aria-label à tout palier, la phrase en infobulle
      const tag = t(T.info.staleTag),
        full = t(T.info.stale);
      if (el.title !== full) el.title = full;
      if (el.getAttribute('aria-label') !== tag) el.setAttribute('aria-label', tag);
      fitStale();
    }
    /** Le cartouche tient dans sa cellule de l'en-tête sans recouvrir un voisin ni en couper un (SOG-0168) : le libellé entier, puis « Recharger »,
     *  puis une pastille ; le palier retenu est le premier où aucun rectangle de l'en-tête n'en coupe un autre, où l'en-tête ne déborde pas et où le
     *  bouton de synchronisation montre tout son texte (au dernier palier, il tronque avec des points de suspension). Écrit seulement si le texte change. */
    function fitStale() {
      const el = $('fStale'),
        head = el?.parentElement,
        co = $('fCo');
      if (!el || !head) return;
      if (co && co.dataset.want) co.hidden = false; // la puce voulue est montrée d'abord ; elle cède en dernier recours (SOG-0213)
      const sync = $('fSync'),
        texts = [t(T.info.staleTag), t(T.info.staleShort), ''],
        clash = () => {
          const boxes = [...head.children].filter(x => !x.hidden && x.getClientRects().length).map(x => x.getBoundingClientRect());
          for (let i = 0; i < boxes.length; i++)
            for (let j = i + 1; j < boxes.length; j++) {
              const a = boxes[i],
                b = boxes[j];
              if (a.left < b.right - .5 && b.left < a.right - .5 && a.top < b.bottom - .5 && b.top < a.bottom - .5) return true;
            }
          // un voisin dont le texte est tronqué (le nom de l'application réduit à « P… », la synchronisation en points de suspension) est un conflit
          // aussi : le cartouche cède avant lui
          const name = $('fName'),
            cut = [...head.children].some(x => x !== el && x !== co && !x.hidden && x.getClientRects().length && x.scrollWidth > x
              .clientWidth + 1);
          return head.scrollWidth > head.clientWidth + 1 || sync.scrollWidth > sync.clientWidth + 1 || cut || (name && name.scrollWidth >
            name.clientWidth + 1);
        };
      /** Les paliers du cartouche, du libellé entier à la pastille ; vrai si l'un tient. */
      const tiers = () => {
        for (let tier = 0; tier < texts.length; tier++) {
          if (el.dataset.tier !== String(tier)) el.dataset.tier = String(tier);
          if (el.textContent !== texts[tier]) el.textContent = texts[tier];
          if (!clash()) return true;
        }
        return false;
      };
      if (el.hidden) {
        if (co && !co.hidden && clash()) co.hidden = true; // pas de cartouche : la puce seule cède si l'en-tête ne tient pas
        return;
      }
      if (tiers()) return;
      // rien ne tient avec la puce : elle cède, en dernier recours, au profit du cartouche et de l'état de synchronisation
      if (co && !co.hidden) {
        co.hidden = true;
        tiers();
      }
    }
    return {
      paintStale,
      fitStale
    };
  }
  window.FrameStaleTag = {
    make
  };
})();
