/* La sortie gardée (SOG-0458), sortie de frame/app.js (29 déc. 2026, la mise en classes de la navigation : déplacement seul, le même comportement). Script classique :
 * window.FrameExitGuard, chargé avant app.js.
 *
 * Un module dit « j'ai des changements non enregistrés » (ctx.unsaved) ; le cadre pose SA question avant de le démonter (menu, « Retour », précédent du navigateur : tout passe par
 * route()), et le navigateur avertit à la fermeture de l'onglet. Rien n'est demandé quand rien n'a changé ; la déclaration tombe avec le démontage du module (life), il n'y a rien à désarmer.
 *
 * La classe tient les déclarations (`by` : clé du module (id, ou id#pane) → { fn }), la question posée (`leaving`), l'entrée d'historique quittée (`cameFrom`) et l'adresse remise
 * (`restoring`). Elle n'appelle pas la navigation : `ask()` rend VRAI quand l'utilisateur quitte, et c'est la navigation qui rejoue alors l'adresse sans question. Ce que le cadre lui donne :
 *   ask(text, { ok, cancel }), t, T      la fenêtre de question du cadre, la traduction, ses textes
 *   kept(key), current()                 une page gardée (suspendue) ne perd rien en quittant ; le module courant (lecture seule) */
(() => {
  'use strict';
  class ExitGuard {
    constructor(env) {
      this.env = env;
      this.by = new Map(); // clé du module (id, ou id#pane) → { fn: () => booléen }
      this.leaving = false; // la question de sortie est posée : une autre adresse arrivée entre-temps n'en pose pas une seconde
      this.cameFrom =
        null; // l'entrée de l'historique que le dernier changement d'adresse a quittée (API Navigation, quand le navigateur l'a)
      this.restoring =
        null; // l'adresse que le cadre vient de remettre en traversant l'historique : le hashchange qui suit n'est pas une navigation
    }
    /** ctx.unsaved du module `key` : la déclaration, qui tombe avec sa vie (life) ; sans fonction, elle est retirée. */
    declare(key, fn, life) {
      if (typeof fn !== 'function') return void this.by.delete(key);
      const mine = {
        fn
      };
      this.by.set(key, mine);
      life?.addEventListener('abort', () => this.by.get(key) === mine && this.by.delete(key), {
        once: true
      });
    }
    /** La déclaration de ce module tombe (page gardée démontée, volet fermé). */
    forget(key) {
      this.by.delete(key);
    }
    /** Vrai quand un module dit avoir des changements non enregistrés (la fonction qu'il a déclarée répond vrai). Une fonction qui jette compte pour « non modifié ». */
    entry(forLeave = false) {
      const {
        kept,
        current
      } = this.env;
      for (const [key, u] of this.by) {
        // SOG-0874 : une page GARDÉE (suspendue, en mémoire) ne perd rien en quittant : la question de sortie ne la concerne pas (la fermeture de l'onglet, elle, la concerne)
        if (forLeave && (kept(key) || current()?.keep && current().ready && key === current().id)) continue;
        try {
          if (u.fn()) return u;
        } catch (e) {
          console.warn('ctx.unsaved:', e);
        }
      }
      return null;
    }
    now(forLeave = false) {
      return !!this.entry(forLeave);
    }
    /** La question de sortie, les mots du cadre (SOG-0458) : vraie si l'utilisateur quitte ; aussi donnée aux modules (ctx.askLeave) pour que leur propre « Annuler » dise les mêmes. */
    question() {
      const {
        ask,
        t,
        T
      } = this.env;
      return ask(t(T.leave.ask), {
        ok: t(T.leave.ok),
        cancel: t(T.leave.stay)
      });
    }
    /** Le cadre vient-il de remettre l'adresse d'avant (refus de quitter) ? Alors le hashchange qui suit n'est pas une navigation : vrai, et rien à router (SOG-0458). */
    settled() {
      if (this.restoring === null) return false;
      const was = this.restoring;
      this.restoring = null;
      return location.hash === was;
    }
    /** Pose la question de sortie. Oui : rend VRAI (la navigation rejoue l'adresse demandée sans question). Non : l'adresse d'avant est remise, sans rien démonter — en
     *  traversant l'historique jusqu'à l'entrée quittée (API Navigation : « précédent » refusé rend l'entrée, la pile ne change pas, un second
     *  « précédent » repose la question) ; sans cette API, par replaceState (l'entrée où le navigateur était allé est réécrite). */
    async ask() {
      if (this.leaving) return false;
      this.leaving = true;
      let yes = false;
      try {
        yes = await this.question();
      } finally {
        this.leaving = false;
      }
      if (yes) return true;
      const nav = window.navigation,
        from = this.cameFrom;
      if (!from?.url) return false;
      const back = new URL(from.url).hash;
      if (back === location.hash) return false;
      this.restoring = back; // le hashchange de la traversée n'est pas une navigation : route() le laisse passer
      if (nav?.traverseTo && nav.currentEntry && from.key !== nav.currentEntry.key) {
        try {
          nav.traverseTo(from.key).finished.catch(() => {
            this.restoring = null;
            history.replaceState(history.state, '', back);
          });
          return false;
        } catch {
          /* l'entrée n'existe plus : le repli ci-dessous */
        }
      }
      this.restoring = null;
      history.replaceState(history.state, '', back);
      return false;
    }
  }
  window.FrameExitGuard = ExitGuard;
})();
