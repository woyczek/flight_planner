/* « Arrêt voulu dans cet onglet » (SOG-0984, cas K3249) : Réglages › Arrêter la suite arme launcherStopping() AVANT d'envoyer l'ordre ; le lanceur qui cesse alors de répondre est dit
 * « arrêté » dans cet onglet, une seule voix (la phrase de Réglages). Script classique : window.FrameLauncherStop, chargé avant app.js.
 *
 * create({ isDown, dismissNote, watch, announce }) → { stopping(on), stopped(), armed(), cleared() } ; isDown() : le cadre croit-il le lanceur parti ; dismissNote(clé) ; watch : { start(), stop() }
 * la veille de 8 s du cadre ; announce() : redit l'état (l'événement `frame-launcher`, le bloc d'état, le bouton).
 *   stopping(on = true) arme (avec false : désarme) ; stopped() : armé ET lanceur parti ; armed() : armé ; cleared() : le lanceur répond de nouveau, l'armement tombe.
 * L'armement tombe aussi au désarmement et après 30 s si le lanceur n'a pas cessé de répondre ; un rechargement de la page l'efface. Armé, la veille de 8 s est coupée. */
(() => {
  'use strict';
  const ARM_MS = 30e3;

  function create({
    isDown,
    dismissNote,
    watch,
    announce
  }) {
    let armed = false,
      timer = 0;
    const clear = () => {
        clearTimeout(timer);
        timer = 0;
      },
      lapse = () => {
        timer = 0;
        if (!isDown()) armed = false; // le lanceur répond toujours : l'ordre n'a pas abouti, l'armement tombe
      };
    return {
      armed: () => armed,
      stopped: () => armed && isDown(),
      cleared() {
        armed = false;
        clear();
      },
      stopping(on = true) {
        on = !!on;
        clear();
        if (on) timer = setTimeout(lapse, ARM_MS);
        if (on === armed) return;
        armed = on;
        if (on) dismissNote('launcher-gone'); // déjà parti avant l'ordre : la note du départ n'a plus lieu d'être
        if (!isDown()) return;
        if (on) watch.stop();
        else watch.start(); // finalement pas voulu : la veille reprend
        announce();
      }
    };
  }
  window.FrameLauncherStop = {
    create
  };
})();
