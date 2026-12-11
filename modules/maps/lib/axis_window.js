// V3 maps — fenêtre sur l'axe des distances d'un dessin vertical (V3_SPECIFICATION § 7.1, règle 20 : « zoomer le profil pour être précis »).
// Une aide, écrite une fois, pour le profil de la Carte et, plus tard, la coupe météo d'Atmosphère : le même geste sur les deux dessins.
// Sans état de module : chaque appel crée sa fenêtre ; elle ne dessine rien, n'écrit rien dans la page, n'arme aucun minuteur et ne garde
// rien (la fenêtre est une commodité de lecture que l'appelant garde pour la vie de la page, jamais sur l'appareil).
//   import { createAxisWindow } from '../maps/lib/axis_window.js';
//   const win = createAxisWindow(el, { total: () => totalNm, onChange: (from, to) => redraw(), min: 5, plot: () => ({ x0, x1 }) });
//   win.from, win.to        la fenêtre en NM (0 et total tant qu'elle est entière) ; win.zoomed : faux tant qu'elle est entière
//   win.set(from, to)       pose la fenêtre (bornée) ; win.reset() : le vol entier ; onChange n'est appelée que si la fenêtre change
//   win.active              vrai tant qu'un geste de la fenêtre est en cours : l'appelant ne traite alors pas ses propres pointeurs
//   win.stop()              retire les écouteurs
//   onPreview(from, to)     (facultatif, SOG-0910 (b)) : pendant un pincement, la fenêtre change SANS onChange ; l'appelant transforme son
//                           dessin (aucune réécriture à chaque mouvement) ; à la levée des doigts, onChange UNE fois (le vrai dessin)
// Les gestes (écouteurs de `el`, en capture) :
//   · deux pointeurs (deux doigts) : pincement = zoom autour du centre des doigts, qui suivent aussi la fenêtre ; au moins `min` NM
//     visibles, jamais hors [0, total] ; deux doigts qui glissent ENSEMBLE déplacent la fenêtre SANS la zoomer (SOG-0910, l'utilisateur
//     le 10/12 : « si on veut scroller à deux doigts, le zoom change. comme si un doigt restait en place. ») :
//       - le geste est lu une fois par image, quand les deux doigts ont donné leur mouvement (lu au mouvement d'un seul doigt, l'autre
//         semblait rester en place : l'écart changeait, le zoom aussi) ;
//       - il est classé à ses premiers GESTURE_PX (WAIT_PX tant qu'un seul doigt a bougé : l'autre arrive souvent à l'image suivante) :
//         l'écart des doigts a plus changé que leur centre n'a bougé = pincement, sinon glissement, dont l'étendue reste ; un écart qui change franchement ensuite (SPREAD, 30 %) en fait un pincement, reparti de là ;
//   · double toucher (deux appuis courts proches, 350 ms) ou double clic : le vol entier ;
//   · molette : zoom autour du pointeur — avec Ctrl (le pincement d'un pavé tactile aussi) toujours ; sans Ctrl quand le profil ne défile pas
//     avec sa page (la feuille de la Carte, la carte : la molette y serait perdue), la molette seule reste à la page quand elle défile
//     (Carburant, profil dans la page, SOG-0004) ; la molette horizontale (deltaX) fait glisser la fenêtre resserrée ;
//   · souris : glisser (au-delà de 4 px) déplace la fenêtre quand elle est resserrée ; entière, il n'y a rien à déplacer et le glisser reste
//     à l'appelant ;
//   · souris, Maj + glisser (fenêtre entière ou resserrée ; règle 20 amendée le 6 novembre 2026) : un rectangle sur l'axe des distances,
//     zoomé à la levée du bouton (au moins `min` NM) ; `onSelect({ from, to })` à chaque changement du rectangle (l'appelant le montre),
//     puis `onSelect(null)` à la levée ou à l'annulation ; un Maj + clic sans glisser ne fait rien (le glisser nu reste le curseur de lecture) ;
//   · UN SEUL doigt (toucher, stylet) n'est jamais pris : c'est le curseur de lecture de l'appelant.
// Un doigt resté posé après un pincement ne rend pas la main à l'appelant avant que tous les doigts soient levés (pas de saut du curseur).
// `plot` rend { x0, x1 } : les abscisses (pixels, par rapport au bord gauche de `el`) du cadre de tracé, qui porte la fenêtre ; sans lui, la
// largeur de `el`. `enabled` : faux désarme tout (le mode Modifier de la Carte donne le glisser à ses propres gestes).

const EPS = 1e-6;
const TAP_MS = 350,
  TAP_PX = 12,
  DOUBLE_PX = 40,
  DRAG_PX = 4,
  GESTURE_PX = 10, // à deux doigts : en deçà, ni zoom ni glissement (le geste n'est pas encore classé)
  WAIT_PX = 24, // un doigt immobile : le geste attend l'autre jusque-là (au-delà : un pincement autour d'un doigt posé)
  SPREAD = .3; // un glissement devient un pincement quand l'écart des doigts change de 30 %

export function createAxisWindow(el, {
  total,
  onChange = () => {},
  min = 5,
  plot,
  onSelect = () => {},
  enabled = () => true,
  onPreview = null
} = {}) {
  const tot = () => Math.max(0, +(typeof total === 'function' ? total() : total) || 0);
  let w = null; // null : le vol entier ; sinon { from, to } en NM
  const pointers = new Map(); // pointerId → { x, y, type, x0, y0, t0, moved }
  let pinch = null, // { f, span, nm, d, cx, cy, a0, b0, mode } au moment où le second doigt se pose ; mode : null, 'pan' ou 'zoom'
    pinchRaf = 0, // l'image où le geste à deux doigts sera lu (une lecture par image, les deux doigts à jour)
    drag = null, // { x, f, t } glisser à la souris
    sel = null, // { id, x, a, b, on } Maj + glisser : le rectangle (a, b en NM) ; on une fois au-delà de DRAG_PX
    latched = false, // un pincement a eu lieu : la main n'est rendue qu'à la levée de tous les doigts
    lastTap = null;

  /** Fenêtre bornée : au moins `min` NM (jamais plus que le vol), dans [0, total], autour du centre demandé ; null si entière. */
  const bound = (from, to) => {
    const T = tot();
    if (!(T > 0) || !Number.isFinite(from) || !Number.isFinite(to)) return null;
    const least = Math.min(min, T);
    let span = Math.min(T, Math.max(least, to - from));
    const c = (from + to) / 2;
    let f = c - span / 2;
    f = Math.min(T - span, Math.max(0, f));
    const t = f + span;
    return f <= EPS && t >= T - EPS ? null : {
      from: f,
      to: t
    };
  };
  const same = (a, b) => (!a && !b) || (a && b && Math.abs(a.from - b.from) < EPS && Math.abs(a.to - b.to) < EPS);
  const api = {
    get from() {
      return w ? w.from : 0;
    },
    get to() {
      return w ? w.to : tot();
    },
    get zoomed() {
      return !!w;
    },
    get active() {
      return !!pinch || !!drag?.on || !!sel?.on || latched;
    },
    /** Pose la fenêtre ; vrai si elle a changé. quiet : sans appeler onChange (l'appelant redessine lui-même). */
    set(from, to, {
      quiet = false
    } = {}) {
      const n = bound(from, to);
      if (same(w, n)) return false;
      w = n;
      if (!quiet) onChange(api.from, api.to);
      return true;
    },
    reset(opts) {
      return api.set(0, tot(), opts);
    },
    stop() {
      for (const [ev, fn, o] of listeners) el.removeEventListener(ev, fn, o);
      pointers.clear();
      if (pinchRaf) cancelAnimationFrame(pinchRaf);
      pinchRaf = 0;
      pinch = drag = sel = lastTap = null;
      latched = false;
    }
  };

  const plotOf = () => {
    const r = el.getBoundingClientRect(),
      p = plot?.();
    return {
      left: r.left,
      x0: p ? p.x0 : 0,
      x1: p ? p.x1 : r.width
    };
  };
  /** La distance (NM) sous l'abscisse x de la page, bornée au cadre de tracé. */
  const nmAt = x => {
    const p = plotOf(),
      frac = Math.min(1, Math.max(0, (x - p.left - p.x0) / Math.max(1, p.x1 - p.x0)));
    return api.from + frac * (api.to - api.from);
  };
  /** Zoom d'un facteur autour de la distance nm, qui reste sous l'abscisse x (pixels du cadre de tracé : frac = fraction de sa largeur). */
  const zoomAround = (nm, frac, span) => {
    const s = Math.min(tot(), Math.max(Math.min(min, tot()), span));
    return api.set(nm - frac * s, nm - frac * s + s);
  };

  function down(e) {
    if (!enabled() || !(tot() > 0)) return;
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    pointers.set(e.pointerId, {
      x: e.clientX,
      y: e.clientY,
      type: e.pointerType,
      x0: e.clientX,
      y0: e.clientY,
      t0: e.timeStamp,
      moved: false
    });
    if (e.pointerType === 'mouse' && e.shiftKey && pointers.size ===
      1) { // le rectangle : l'appelant ne voit pas cet appui (pas de curseur, pas de glisser)
      const a = nmAt(e.clientX);
      sel = {
        id: e.pointerId,
        x: e.clientX,
        a,
        b: a,
        on: false
      };
      try {
        el.setPointerCapture(e.pointerId); // le rectangle suit la souris hors du dessin
      } catch {}
      e.stopImmediatePropagation();
      return;
    }
    if (pointers.size === 2) {
      const [a, b] = [...pointers.values()],
      p = plotOf(),
        pw = Math.max(1, p.x1 - p.x0),
        mx = (a.x + b.x) / 2 - p.left,
        from = api.from,
        span = api.to - api.from;
      pinch = {
        f: from,
        span,
        nm: from + (mx - p.x0) / pw * span, // la distance sous le centre des doigts : elle y reste
        d: Math.max(8, Math.hypot(a.x - b.x, a.y - b.y)),
        cx: (a.x + b.x) / 2, // le centre des doigts (page) : un glissement le déplace, un pincement le garde à peu près
        cy: (a.y + b.y) / 2,
        a0: [a.x, a.y], // où chaque doigt s'est posé : un doigt qui n'a pas encore bougé ne fait pas classer le geste
        b0: [b.x, b.y],
        mode: null, // SOG-0910 : 'pan' (deux doigts qui glissent ensemble, l'étendue reste) ou 'zoom', classé à GESTURE_PX
        shown: false // SOG-0910 (b) : un aperçu a été donné pendant ce pincement (onChange à la levée)
      };
      latched = true;
      drag = null;
      lastTap = null;
      e.stopImmediatePropagation(); // le second doigt ne place pas le curseur de l'appelant
    } else if (e.pointerType === 'mouse' && w) drag = {
      x: e.clientX,
      f: w.from,
      t: w.to,
      on: false
    };
  }

  function move(e) {
    const q = pointers.get(e.pointerId);
    if (!q) return;
    q.x = e.clientX;
    q.y = e.clientY;
    if (Math.abs(q.x - q.x0) > TAP_PX || Math.abs(q.y - q.y0) > TAP_PX) q.moved = true;
    if (sel && e.pointerId === sel.id) {
      if (!sel.on && Math.abs(e.clientX - sel.x) > DRAG_PX) sel.on = true;
      if (sel.on) {
        const b = nmAt(e.clientX);
        if (b !== sel.b) {
          sel.b = b;
          onSelect({
            from: Math.min(sel.a, b),
            to: Math.max(sel.a, b)
          });
        }
      }
      e.stopImmediatePropagation();
      return;
    }
    if (pinch && pointers.size >= 2) {
      if (!pinchRaf) pinchRaf = requestAnimationFrame(pinchStep); // SOG-0910 : lu à l'image, les deux doigts à jour
      e.stopImmediatePropagation();
    } else if (drag && e.pointerId === [...pointers.keys()][0]) {
      if (!drag.on && Math.abs(e.clientX - drag.x) > DRAG_PX) drag.on = true;
      if (drag.on) {
        const p = plotOf(),
          span = drag.t - drag.f,
          shift = (e.clientX - drag.x) / Math.max(1, p.x1 - p.x0) * span;
        api.set(drag.f - shift, drag.t - shift);
        e.stopImmediatePropagation();
      }
    } else if (latched) e.stopImmediatePropagation();
  }

  /** Le geste à deux doigts, lu une fois par image (SOG-0910) : classé (glissement ou pincement) à ses premiers GESTURE_PX, puis la
   *  fenêtre suit les doigts — l'étendue tenue pour un glissement, l'écart des doigts pour un pincement. */
  function pinchStep() {
    pinchRaf = 0;
    if (!pinch || pointers.size < 2) return;
    const [a, b] = [...pointers.values()],
    p = plotOf(),
      pw = Math.max(1, p.x1 - p.x0),
      mx = (a.x + b.x) / 2 - p.left,
      d = Math.max(8, Math.hypot(a.x - b.x, a.y - b.y)),
      T = tot(),
      frac = (mx - p.x0) / pw,
      dd = Math.abs(d - pinch.d),
      dc = Math.hypot((a.x + b.x) / 2 - pinch.cx, (a.y + b.y) / 2 - pinch.cy);
    if (!pinch.mode) { // pincement ou glissement, classé une fois ; rien ne bouge avant
      const m = Math.max(dd, dc),
        still = Math.min(Math.hypot(a.x - pinch.a0[0], a.y - pinch.a0[1]), Math.hypot(b.x - pinch.b0[0], b.y - pinch.b0[1]));
      // un seul doigt a bougé : son mouvement est peut-être arrivé avant celui de l'autre (deux images) ; attendu jusqu'à WAIT_PX
      if (m < GESTURE_PX || (still < 4 && m < WAIT_PX)) return;
      pinch.mode = dd > dc ? 'zoom' : 'pan';
    } else if (pinch.mode === 'pan' && dd > SPREAD * pinch.d) { // un écart franc : le glissement devient un pincement, reparti d'ici
      pinch.mode = 'zoom';
      pinch.span = api.to - api.from;
      pinch.nm = api.from + frac * pinch.span;
      pinch.d = d;
    }
    const span = pinch.mode === 'pan' ? pinch.span : Math.min(T, Math.max(Math.min(min, T), pinch.span * pinch.d / d));
    // SOG-0910 (b) : avec onPreview, la fenêtre suit les doigts sans redessin ; le dessin vient à la levée
    if (!onPreview) api.set(pinch.nm - frac * span, pinch.nm - frac * span + span);
    else if (api.set(pinch.nm - frac * span, pinch.nm - frac * span + span, {
        quiet: true
      })) {
      pinch.shown = true;
      onPreview(api.from, api.to);
    }
  }

  function up(e) {
    const q = pointers.get(e.pointerId);
    if (!q) return;
    if (pinchRaf) { // le dernier mouvement des doigts compte avant la levée
      cancelAnimationFrame(pinchRaf);
      pinchStep();
    }
    pointers.delete(e.pointerId);
    if (sel && e.pointerId === sel.id) { // fin du rectangle : zoomé (levée), jamais annulé par un simple clic
      const r = sel;
      sel = null;
      if (r.on) {
        onSelect(null);
        if (e.type === 'pointerup') api.set(Math.min(r.a, r.b), Math.max(r.a, r.b));
      }
      return e.stopImmediatePropagation();
    }
    const was = !!pinch || latched || drag?.on;
    if (pinch?.shown && pointers.size < 2) onChange(api.from, api.to); // SOG-0910 (b) : le vrai dessin, une fois, à la levée
    if (pointers.size < 2) pinch = null;
    if (!pointers.size) latched = false;
    if (drag && e.pointerId) drag = null;
    if (was) return e.stopImmediatePropagation();
    // double toucher : deux appuis courts et proches (doigt ou stylet) ; la souris a son double clic
    if (e.type === 'pointerup' && q.type !== 'mouse' && !q.moved && e.timeStamp - q.t0 < TAP_MS) {
      const t = lastTap;
      if (t && e.timeStamp - t.at < TAP_MS && Math.hypot(e.clientX - t.x, e.clientY - t.y) < DOUBLE_PX) {
        lastTap = null;
        api.reset();
      } else lastTap = {
        at: e.timeStamp,
        x: e.clientX,
        y: e.clientY
      };
    } else lastTap = null;
  }

  /** Vrai si le profil est dans une page qui défile (un ancêtre défilable, ou la page elle-même) : la molette seule lui revient.
   *  Un panneau collant ou fixe (Carburant : la carte et son profil à côté du formulaire) reste en place quand la page défile : la
   *  page ne défile pas sous le profil, la molette seule le zoome (retour de l'utilisateur, 5 novembre 2026, SOG-0005 rouverte). */
  const pageScrolls = () => {
    for (let n = el.parentElement; n && n !== document.documentElement; n = n.parentElement) {
      const cs = getComputedStyle(n),
        o = cs.overflowY;
      if ((o === 'auto' || o === 'scroll') && n.scrollHeight > n.clientHeight + 1) return true;
      if (cs.position === 'sticky' || cs.position === 'fixed') return false;
    }
    const d = document.scrollingElement;
    return !!d && d.scrollHeight > d.clientHeight + 1;
  };

  function wheel(e) {
    if (!enabled() || !(tot() > 0)) return;
    // molette horizontale : la fenêtre resserrée glisse (le trait de la molette, en pixels, devient une part de la largeur du tracé)
    if (!e.ctrlKey && Math.abs(e.deltaX) > Math.abs(e.deltaY)) {
      if (!w) return;
      e.preventDefault();
      const p = plotOf(),
        span = api.to - api.from,
        shift = e.deltaX * (e.deltaMode === 1 ? 16 : 1) / Math.max(1, p.x1 - p.x0) * span;
      api.set(api.from + shift, api.to + shift);
      return;
    }
    if (!e.ctrlKey && pageScrolls()) return; // la molette seule reste à la page qui défile
    e.preventDefault();
    const p = plotOf(),
      pw = Math.max(1, p.x1 - p.x0),
      frac = Math.min(1, Math.max(0, (e.clientX - p.left - p.x0) / pw)),
      span = api.to - api.from,
      k = Math.exp(Math.max(-200, Math.min(200, e.deltaY * (e.deltaMode === 1 ? 16 : 1))) * .003);
    zoomAround(api.from + frac * span, frac, span * k);
  }

  function dbl(e) {
    if (!enabled() || e.pointerType === 'touch') return;
    api.reset();
  }

  const listeners = [
    ['pointerdown', down, true],
    ['pointermove', move, true],
    ['pointerup', up, true],
    ['pointercancel', up, true],
    ['wheel', wheel, {
      capture: true,
      passive: false
    }],
    ['dblclick', dbl, true]
  ];
  for (const [ev, fn, o] of listeners) el.addEventListener(ev, fn, o);
  return api;
}
