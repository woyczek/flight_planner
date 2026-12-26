/* Les notes au-dessus de la barre collante d'une vue (--f-bar-clear sur .f-notes), sorties de frame/app.js en bloc (commit de déplacement, 26 déc. 2026 : le plafond de taille, I65) : le même
 * code, sans changement de comportement. Script classique : window.FrameNotesClear.make({ $, noteQueue, t }) rend la mesure `later` (avec `later.now`) ; ce que le cadre sait lui est passé : `$` (getElementById),
 * la file des notes qui attendent (`noteQueue`) et la traduction (`t`). */
(() => {
  'use strict';
  /** Les notes au-dessus de la barre collante d'une vue (.f-bar, résultat ou enregistrement) quand elle est collée en bas de
   *  la fenêtre : --f-bar-clear sur .f-notes (frame.css) = la distance du haut de la barre au bas de la fenêtre, plus 8 px.
   *  Suivi seulement tant qu'une note est affichée (taille de la barre, fenêtre, défilement) ; écrit seulement si cela change. */
  function make({
    $,
    noteQueue,
    t
  }) {
    const watched =
      new Set(); // toutes les barres qui comptent sont suivies, pas seulement la plus haute : une autre qui grandit peut devenir la plus haute
    let clear = '',
      raf = 0,
      on = false;
    const ro = new ResizeObserver(() => later()),
      later = () => raf ||= requestAnimationFrame(measure),
      OPT = {
        capture: true,
        passive: true
      };

    function measure() {
      raf = 0;
      const box = $('fNotes'),
        h = innerHeight;
      window.FrameNotesMore?.paintFor(box, noteQueue, t); // SOG-0886 : « +n » ; N271 : aussi avec une note à action
      let best = null,
        top = h;
      // la barre visible la plus haute parmi celles collées dans la moitié basse de la fenêtre (une vue cachée n'a pas de boîte) : .f-bar, ou le pied qu'un écran déclare lui-même par data-f-foot (le pied de l'atelier des missions : SOG-0517)
      const all = box.childElementCount ? [...document.querySelectorAll('.f-bar, [data-f-foot]')] : [];
      for (const b of all) {
        const r = b.getClientRects().length ? b.getBoundingClientRect() : null;
        if (r && r.height && r.top > h / 2 && r.top < top && r.bottom <= h + 1) {
          best = b;
          top = r.top;
        }
      }
      // toutes sont observées (A45 : la barre d'un module est la plus haute, la barre d'un autre écran grandit et la dépasse : sans son observation les notes restaient sous elle)
      for (const b of watched)
        if (!all.includes(b)) {
          ro.unobserve(b);
          watched.delete(b);
        }
      for (const b of all)
        if (!watched.has(b)) {
          ro.observe(b);
          watched.add(b);
        }
      const v = best ? `${Math.ceil(h - top + 8)}px` : '';
      if (v !== clear) {
        clear = v;
        if (v) box.style.setProperty('--f-bar-clear', v);
        else box.style.removeProperty('--f-bar-clear');
      }
      const want = box.childElementCount > 0;
      if (want !== on) {
        on = want;
        const listen = on ? 'addEventListener' : 'removeEventListener';
        window[listen]('resize', later, OPT);
        document[listen]('scroll', later, OPT);
        if (!on) {
          for (const b of watched) ro.unobserve(b);
          watched.clear();
        }
      }
    }
    // `now` : la mesure tout de suite, avant que la note ait une première image (SOG-0605 : une note ne naît jamais sur une barre) ; la mesure en attente devient inutile
    later.now = () => {
      if (raf) cancelAnimationFrame(raf);
      measure();
    };
    return later;
  }
  window.FrameNotesClear = {
    make
  };
})();
