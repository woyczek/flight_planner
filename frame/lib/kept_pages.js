/* Les pages gardées en mémoire (SOG-0874, cause 4 ; frame/INTEGRATION.md § 6.2), sorties de frame/app.js (29 déc. 2026, la mise en classes de la navigation : déplacement seul, le
 * même comportement). Script classique : window.FrameKeptPages, chargé avant app.js.
 *
 * Un module qui le déclare (meta.keepAlive: true, et exporte suspend() et resume()) n'est pas démonté quand on le quitte : sa page est SUSPENDUE (retirée de la vue, gardée en mémoire, l'état
 * intact : plis, champs, brouillons) puis REPRISE au retour, sans remontage. Suspendue, elle ne fait RIEN : les avis du cadre à son adaptateur de données et à ctx.live.watch sont retenus puis
 * remis d'un coup à la reprise. Au plus `max` pages gardées (la plus anciennement quittée est démontée pour de bon).
 *
 * Cette classe ne tient QUE la mémoire des pages gardées : elle n'appelle ni la navigation, ni le volet, ni les écrans du cadre, ni le menu, et ne remonte jamais vers eux (frame/SPEC.md § 3.1).
 * Ce que le cadre lui donne à la construction :
 *   max          combien de pages au plus (2 sur un téléphone, 3 ailleurs)
 *   mountSig()   la signature de ce que la page a lu à son montage (réglages, langue…) : gardée avec la page, comparée par la navigation à la reprise
 *   forget(key)  la déclaration « changements non enregistrés » de cette clé tombe avec la page démontée
 *   dropLayer(el) retire les couches de superposition de la page démontée (sa racine)
 *   watchers()   les abonnés de ctx.live.watch (leur dernier relevé manqué est remis à la reprise)
 * Les clés : l'id du module ; `id#pane` pour la page d'un volet. */
(() => {
  'use strict';
  class KeptPages {
    constructor({
      max,
      mountSig,
      forget,
      dropLayer,
      watchers
    }) {
      this.max = max;
      this.mountSig = mountSig;
      this.forget = forget;
      this.dropLayer = dropLayer;
      this.watchers = watchers;
      this.map = new Map(); // clé → { c (l'entrée current), nodes, sig, at, scroll }
      this.lives = new WeakSet(); // les signaux de vie des pages suspendues : ctx.live.watch ne leur remet rien
    }
    has(key) {
      return this.map.has(key);
    }
    get(key) {
      return this.map.get(key);
    }
    /** Sort la page de la mémoire SANS la démonter (la reprise la remet, ou l'appelant la remet par set()). */
    delete(key) {
      return this.map.delete(key);
    }
    set(key, k) {
      this.map.set(key, k);
    }
    /** Vrai quand ce signal de vie est celui d'une page suspendue. */
    held(life) {
      return this.lives.has(life);
    }
    /** Démonte pour de bon une page gardée. */
    drop(key) {
      const k = this.map.get(key);
      if (!k) return;
      this.map.delete(key);
      this.forget(key);
      k.c.life.abort();
      try {
        k.c.mod.unmount?.();
      } catch (e) {
        console.error(e);
      }
      this.dropLayer(k.c.el);
    }
    /** Suspend la page courante c (gardée) : rien de plus ne tourne de son fait dans le cadre ; sa vue est retirée par l'appelant. `at` : le défilement, lu par l'appelant AVANT de vider la vue (le document
     *  raccourcit et le navigateur ramène le défilement à 0) ; un volet gardé n'en rend aucun. */
    suspend(c, nodes, key = c.id, at = scrollY) {
      c.ctx.data.hold?.(true);
      this.lives.add(c.life.signal);
      try {
        c.mod.suspend?.();
      } catch (e) {
        console.error(e);
      }
      this.map.set(key, {
        c,
        nodes,
        sig: this.mountSig(),
        at: Date.now(),
        scroll: at
      });
      while (this.map.size > this.max) this.drop(this.map.keys().next().value); // la plus anciennement quittée
    }
    /** Les avis retenus pendant la suspension de c lui sont remis (les chemins changés ; le dernier relevé manqué de ctx.live.watch) ; rend les chemins changés. */
    release(c) {
      this.lives.delete(c.life.signal);
      for (const w of [...this.watchers()])
        if (w.life === c.life.signal && w.missed) try {
          const f = w.missed;
          w.missed = null;
          w.fn(f);
        } catch (e) {
          console.warn('live.watch', e);
        }
      return c.ctx.data.hold?.(false) || [];
    }
  }
  window.FrameKeptPages = KeptPages;
})();
