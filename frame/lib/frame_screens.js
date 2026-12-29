/* Les écrans du cadre par-dessus un module (aide, feuille de route, réglages, conflits…), sortis de frame/app.js (29 déc. 2026, la mise en classes de la navigation : déplacement seul, le même
 * comportement). Script classique : window.FrameScreens, chargé avant app.js.
 *
 * Ouverts depuis un module, ils se montrent dans la zone du module sans le démonter (il est seulement masqué) ; le bouton qui les a ouverts (enfoncé tant qu'ils le sont), Échap ou le retour du
 * navigateur les referment, et l'on retrouve le module tel quel : même adresse, même étape, même défilement.
 *
 * La classe tient l'écran ouvert (`over` : { id, returnHash, scroll, stack: [adresses des écrans du cadre ouverts], sig }). Elle n'appelle ni la navigation (route), ni le volet, ni les pages
 * gardées : `close()` rend VRAI quand le module doit être remonté (réglages changés pendant que l'écran était ouvert), et c'est l'appelant qui relance la navigation. Ce que le cadre lui donne :
 *   $, APP, DOCS, ROUTES()           le DOM du cadre, l'application, la liste des écrans de documents, la table des écrans dessinés (lue à l'usage)
 *   current(), lastScreen()          le module courant et le dernier écran affiché (lecture seule)
 *   mountSig()                       la signature de ce qu'un module lit à son montage (identité, usages, niveau, langue, transport)
 *   paintModule, renderMenu, paintFixed, paintBack, paintPane, showDoc    ce que le cadre repeint autour d'un écran (en-tête, menu, vue fixe, retour, bouton du volet), et le dessin d'un document */
(() => {
  'use strict';
  class FrameScreens {
    constructor(env) {
      this.env = env;
      this.over = null; // { id, returnHash, scroll, stack, sig }
    }
    /** Ouvre (ou change) l'écran du cadre id par-dessus le module courant. */
    async open(id, h) {
      const {
        $,
        DOCS,
        current,
        lastScreen,
        mountSig,
        paintModule,
        renderMenu,
        paintFixed,
        paintBack,
        paintPane,
        showDoc
      } = this.env;
      if (!this.over) this.over = {
        returnHash: lastScreen()?.id === current()?.id && lastScreen()?.hash ? lastScreen().hash : `#${current()?.id || ''}`,
        scroll: scrollY,
        stack: [],
        sig: mountSig()
      };
      const over = this.over;
      // retour du navigateur d'un écran du cadre au précédent : la pile recule ; sinon elle avance
      const k = over.stack.indexOf(location.hash);
      k >= 0 ? over.stack.length = k + 1 : over.stack.push(location.hash);
      over.id = id;
      paintModule(id);
      const view = $('fView');
      let scr = view.querySelector(':scope > .f-screen');
      if (!scr) {
        scr = document.createElement('div');
        scr.className = 'f-screen';
        view.append(scr);
        view.classList.add('f-over');
      }
      scr.replaceChildren();
      scr.onclick = null;
      renderMenu(current()?.id || '', id);
      paintFixed(''); // un écran du cadre défile comme une page, même sur un module fixe (masqué, toujours monté)
      paintBack();
      this.paintToggles();
      paintPane(null);
      scrollTo(0, 0);
      if (DOCS.includes(id)) return showDoc(id, scr, h.query);
      return this.env.ROUTES()[id]?.(scr);
    }
    /** Retire l'écran du cadre ; restore : le module réapparaît à son défilement d'avant. Rend VRAI quand le module est à remonter (les réglages ont changé pendant que l'écran était
     *  ouvert) : la navigation, qui seule la lance, le fait. */
    close(restore = true) {
      const {
        $,
        APP,
        current,
        mountSig,
        paintModule,
        renderMenu,
        paintFixed,
        paintBack,
        paintPane
      } = this.env;
      const o = this.over;
      if (!o) return false;
      this.over = null;
      const view = $('fView');
      view.querySelector(':scope > .f-screen')?.remove();
      view.classList.remove('f-over');
      paintBack();
      this.paintToggles();
      paintPane(APP.modules.find(m => m.id === current()?.id) || null);
      if (!restore) return false;
      paintModule(current()?.id);
      if (o.sig !== mountSig()) return true; // réglages changés : le module est remonté avec eux
      renderMenu(current()?.id || '', '');
      paintFixed(current()?.id || '');
      requestAnimationFrame(() => scrollTo(0, o.scroll));
      return false;
    }
    /** Ferme l'écran du cadre (second clic sur son bouton, Échap) : retour du navigateur s'il n'y a eu qu'un écran, sinon l'adresse du module remise en place. Rend VRAI quand le module est à
     *  remonter (voir close). */
    leave() {
      const over = this.over;
      if (!over) return false;
      if (over.stack.length === 1 && history.length > 1) {
        history.back();
        return false;
      }
      history.replaceState(history.state, '', over.returnHash);
      return this.close();
    }
    /** Boutons de l'en-tête enfoncés tant que leur écran est ouvert. */
    paintToggles() {
      const {
        $,
        DOCS
      } = this.env;
      const over = this.over;
      const set = (b, on) => b && b.getAttribute('aria-pressed') !== String(on) && b.setAttribute('aria-pressed', String(on));
      set($('fHelp'), !!over && DOCS.includes(over.id) && over.id !== 'signaler'); // l'écran Signaler a son propre bouton (SOG-0335)
      set($('fSignal'), over?.id === 'signaler');
      set($('fDevice'), !!over && ['settings', 'device'].includes(over.id));
    }
  }
  window.FrameScreens = FrameScreens;
})();
