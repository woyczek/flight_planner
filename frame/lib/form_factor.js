/* La forme de la fenêtre : <html class="f-land"> (paysage sur un téléphone) et <html class="f-desk"> (mise en page de l'ordinateur), sortis de frame/app.js en bloc (commit de déplacement,
 * 26 déc. 2026 : le plafond de taille, I65) : le même code, sans changement de comportement. Script classique : window.FrameFormFactor, chargé avant app.js ; start() pose les
 * deux classes et les tient à jour (resize, orientationchange, le pointeur) ; app.js l'appelle là où le code se trouvait. */
(() => {
  'use strict';
  // paysage sur un téléphone (V3_SPECIFICATION.md § 7.1 règle 7) : <html class="f-land"> quand la fenêtre est plus large que haute et de moins de 1024 px (téléphone ou
  // petite tablette tournée) ; la barre du bas devient un rail à gauche, la feuille d'un module fixe une colonne à droite (frame.css, design/primitives.css). Posée au
  // démarrage (la page de index.html l'a déjà posée avant le premier affichage, même règle), puis sur resize et orientationchange, en une seule écriture quand la valeur
  // change ; « frame-orientation » (detail: { land }) le dit ensuite aux primitives du cadre (la feuille). Un clavier à l'écran qui rendrait une fenêtre de téléphone
  // portrait plus large que haute n'y change rien : l'orientation de l'écran, quand le navigateur la donne, doit être celle d'un paysage. Jamais avec un pointeur précis
  // qui survole (souris, pavé tactile) : une fenêtre d'ordinateur plus large que haute garde le rail à libellés et son design (30 oct. : sans cela, en élargissant une
  // fenêtre, on passait téléphone → ordinateur → rail d'icônes sans Aqua → ordinateur). SOG-0274 (the ergonomist, 12 Nov): « phone turned » is a window wider than high
  // AND of a PHONE's height (500 px at most), not the width alone: a touch window of 900 × 700 has the 56 px icon rail and the full content width; the phone mode starts
  // at 760 px wide as before
  const LAND_MAX_H = 500,
    fineQ = matchMedia('(pointer: fine) and (hover: hover)'),
    landNow = () => innerWidth > innerHeight && innerWidth < 1024 && innerHeight <= LAND_MAX_H && !fineQ.matches && !/^portrait/.test(
      screen.orientation?.type || '');

  function paintLand() {
    const h = document.documentElement,
      on = landNow();
    if (h.classList.contains('f-land') === on) return;
    h.classList.toggle('f-land', on);
    window.dispatchEvent(new CustomEvent('frame-orientation', {
      detail: {
        land: on
      }
    }));
  }
  // ordinateur (frame/INTEGRATION.md § 9.1) : <html class="f-desk"> exactement quand la mise en page est celle de l'ordinateur, le rail à libellés — plus de 760 px et
  // pas le paysage de téléphone (f-land) ; un seul critère pour la mise en page et le design d'ordinateur (Aqua) qui s'y accroche, jamais sur le rail d'icônes ni sur la
  // barre du bas. Même règle dans index.html avant le premier affichage ; recalculée sur resize, orientationchange et au changement du pointeur (une tablette à laquelle
  // on branche une souris), en une seule écriture quand la valeur change ; « frame-desk » (detail: { desk }) le dit ensuite.
  const deskNow = () => innerWidth > 760 && !landNow();

  function paintDesk() {
    const h = document.documentElement,
      on = deskNow();
    if (h.classList.contains('f-desk') === on) return;
    h.classList.toggle('f-desk', on);
    window.dispatchEvent(new CustomEvent('frame-desk', {
      detail: {
        desk: on
      }
    }));
  }
  const paintForm = () => {
    paintLand();
    paintDesk();
  };
  window.FrameFormFactor = {
    start() {
      paintForm();
      window.addEventListener('resize', paintForm);
      window.addEventListener('orientationchange', paintForm);
      fineQ.addEventListener('change', paintForm); // le pointeur décide aussi du paysage : les deux classes ensemble
    }
  };
})();
