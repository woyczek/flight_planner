// V3 data — « Ajuster la planche » : déplacer, agrandir et tourner à la main une planche posée sur une carte (Maintenance › Cartes ;
// la maquette validée cartes_v2_ajuster_*). La planche bouge, la carte reste.
//
// Module PUR, sans import ni export (comme frame/lib/esc.js) : il pose `PlateAdjust` sur la page. Un module ES le charge par
// `import './plate_adjust.js'`, un paquet classique le colle tel quel (le futur cadre satellite du volet « Relevés », chargé dans un bac
// à sable sans same-origin). Il ne connaît ni la Carte, ni l'application, ni MapLibre : l'hôte lui donne `project([lon, lat]) → {x, y}`
// et `unproject([x, y]) → [lon, lat]` en pixels de son cadre.
//
// Souris et stylet : glisser n'importe où déplace la planche, la molette l'agrandit autour du pointeur, la poignée ronde la tourne, un
// coin carré l'agrandit autour de son centre. Toucher : deux doigts manipulent la planche, un doigt reste à la carte de l'hôte
// (`onGesture(vrai)` lui dit de suspendre son déplacement le temps du geste à deux doigts). Les pas fins (`step`) marchent dans les
// deux cas.
//
// Tout le calcul est une SIMILITUDE accumulée en Mercator : `apply(points)` la rejoue sur n'importe quels points [lon, lat] (les quatre
// coins du calage, ceux du dessin posé, les tracés). `reset()` revient au départ.
(function() {
  'use strict';
  if (globalThis.PlateAdjust) return;
  const PX_STEP = 1, // un pas fin de déplacement, en pixels du cadre
    SCALE_STEP = 1.005, // un pas fin d'échelle
    TURN_STEP = .1, // un pas fin de rotation, en degrés
    WHEEL = 1.0015, // l'échelle par unité de molette
    R_EARTH = 6371008.8, // rayon moyen de la Terre, en mètres
    PT_M = .0254 / 72; // un point PDF, en mètres de papier
  const rad = d => d * Math.PI / 180;

  /** [lon, lat] → Mercator normalisé (x vers l'est, y vers le SUD, comme à l'écran). */
  const toMerc = ([lon, lat]) => [lon / 360 + .5, (1 - Math.log(Math.tan(rad(lat)) + 1 / Math.cos(rad(lat))) / Math.PI) / 2];
  /** Mercator normalisé → [lon, lat]. */
  const toLL = ([x, y]) => [(x - .5) * 360, Math.atan(Math.sinh(Math.PI * (1 - 2 * y))) * 180 / Math.PI];
  /** La similitude m = { a, b, x, y } appliquée à un point de Mercator. */
  const apply1 = (m, [x, y]) => [m.a * x - m.b * y + m.x, m.b * x + m.a * y + m.y];
  /** La similitude « d'abord m, puis n ». */
  const then = (m, n) => {
    const [x, y] = apply1(n, [m.x, m.y]);
    return {
      a: n.a * m.a - n.b * m.b,
      b: n.b * m.a + n.a * m.b,
      x,
      y
    };
  };
  const identity = () => ({
    a: 1,
    b: 0,
    x: 0,
    y: 0
  });
  /** La similitude d'échelle f et de rotation t (radians, sens des aiguilles d'une montre à l'écran) autour du point p de Mercator. */
  const about = (p, f, t) => {
    const a = f * Math.cos(t),
      b = f * Math.sin(t);
    return {
      a,
      b,
      x: p[0] - (a * p[0] - b * p[1]),
      y: p[1] - (b * p[0] + a * p[1])
    };
  };
  /** La distance au sol entre deux [lon, lat], en mètres (haversine). */
  const metres = (p, q) => {
    const h = Math.sin(rad(q[1] - p[1]) / 2) ** 2 + Math.cos(rad(p[1])) * Math.cos(rad(q[1])) * Math.sin(rad(q[0] - p[0]) / 2) ** 2;
    return 2 * R_EARTH * Math.asin(Math.min(1, Math.sqrt(h)));
  };

  /** Ce qu'on lit d'une planche posée : `corners` = les coins [lon, lat] de (x0, y0), (x1, y0), (x1, y1), (x0, y1) de son cadre,
   *  `widthPt` = la largeur de ce cadre en points PDF. Rend { scale : le dénominateur de l'échelle, rotation : degrés, sens des
   *  aiguilles d'une montre, dans (-180, 180] }. */
  function read(corners, widthPt) {
    const [bl, br] = corners,
    a = toMerc(bl),
      b = toMerc(br);
    return {
      scale: widthPt > 0 ? metres(bl, br) / (widthPt * PT_M) : null,
      rotation: Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI
    };
  }

  /** La similitude seule, sans page : move, zoom et turn en PIXELS du cadre de l'hôte, apply sur des [lon, lat]. */
  function transform(corners, {
    project,
    unproject
  }) {
    let m = identity();
    const merc = xy => toMerc(unproject(xy));
    const apply = points => points.map(p => toLL(apply1(m, toMerc(p))));
    const current = () => apply(corners);
    /** Le centre de la planche, en pixels du cadre. */
    const centre = () => {
      const pts = current().map(project);
      return [pts.reduce((s, p) => s + p.x, 0) / 4, pts.reduce((s, p) => s + p.y, 0) / 4];
    };
    /** Déplacer de (dx, dy) pixels. */
    const move = (dx, dy) => {
      const o = merc([0, 0]),
        q = merc([dx, dy]);
      m = then(m, {
        a: 1,
        b: 0,
        x: q[0] - o[0],
        y: q[1] - o[1]
      });
    };
    /** Agrandir de f et tourner de `deg` degrés autour du point `at` (pixels ; absent : le centre de la planche). */
    const zoomTurn = (f, deg, at) => {
      if (!(f > 0) || !Number.isFinite(f) || !Number.isFinite(deg)) return;
      m = then(m, about(merc(at || centre()), f, rad(deg)));
    };
    return {
      apply,
      current,
      centre,
      move,
      zoom: (f, at) => zoomTurn(f, 0, at),
      turn: (deg, at) => zoomTurn(1, deg, at),
      zoomTurn,
      reset: () => {
        m = identity();
      },
      changed: () => m.a !== 1 || m.b !== 0 || m.x !== 0 || m.y !== 0,
      /** Un pas fin : 'left' 'right' 'up' 'down' 'smaller' 'bigger' 'ccw' 'cw'. */
      step(kind) {
        const moves = {
          left: [-PX_STEP, 0],
          right: [PX_STEP, 0],
          up: [0, -PX_STEP],
          down: [0, PX_STEP]
        };
        if (moves[kind]) move(...moves[kind]);
        else if (kind === 'bigger') zoomTurn(SCALE_STEP, 0);
        else if (kind === 'smaller') zoomTurn(1 / SCALE_STEP, 0);
        else if (kind === 'cw') zoomTurn(1, TURN_STEP);
        else if (kind === 'ccw') zoomTurn(1, -TURN_STEP);
      }
    };
  }

  const STYLE = `.pa-layer{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:3;overflow:visible}
.pa-layer polygon{fill:none;stroke:var(--sog-accent,#1d6fd8);stroke-width:2}
.pa-layer line{stroke:var(--sog-accent,#1d6fd8);stroke-width:2}
.pa-layer [data-pa]{pointer-events:auto;fill:#fff;stroke:var(--sog-accent,#1d6fd8);stroke-width:2;cursor:nwse-resize}
.pa-layer [data-pa=turn]{cursor:grab}
.pa-layer text{fill:var(--sog-accent,#1d6fd8);font:600 15px system-ui,sans-serif;text-anchor:middle;dominant-baseline:central;pointer-events:none}
.pa-layer .pa-finger{fill:var(--sog-accent,#1d6fd8);fill-opacity:.25;stroke:var(--sog-accent,#1d6fd8);stroke-width:2}
.pa-layer .pa-hint{fill:none}`;

  /** Branche les gestes sur `box` (le cadre positionné qui contient la carte de l'hôte) pour la planche dont les quatre coins sont
   *  `corners`. opts : project, unproject, onChange() (la planche a bougé), onGesture(vrai | faux) (un geste à deux doigts commence ou
   *  finit), coarse (l'écran est tactile : ni poignées ni molette annoncées, les deux doigts dessinés tant qu'aucun geste n'a eu lieu),
   *  ignore (sélecteur des éléments du cadre qui gardent leurs gestes). Rend la similitude (voir transform) avec redraw() et stop(). */
  function attach(box, {
    corners,
    project,
    unproject,
    onChange = () => {},
    onGesture = () => {},
    coarse = false,
    ignore = '[data-pa-ignore]'
  }) {
    const T = transform(corners, {
        project,
        unproject
      }),
      NS = 'http://www.w3.org/2000/svg',
      svg = document.createElementNS(NS, 'svg'),
      off = new AbortController(),
      opt = {
        capture: true,
        passive: false,
        signal: off.signal
      };
    let drag = null, // le glisser en cours à la souris : { kind, x, y, id }
      pinch = null, // le geste à deux doigts en cours : les deux derniers points
      touched = false; // un geste à deux doigts a déjà eu lieu : le dessin des doigts ne revient plus
    if (!document.querySelector('style[data-plate-adjust]')) {
      const st = document.createElement('style');
      st.dataset.plateAdjust = '';
      st.textContent = STYLE;
      document.head.append(st);
    }
    svg.setAttribute('class', 'pa-layer');
    svg.setAttribute('aria-hidden', 'true');
    box.append(svg);

    const at = e => {
      const r = box.getBoundingClientRect();
      return [e.clientX - r.left, e.clientY - r.top];
    };
    const skip = e => !!(ignore && e.target?.closest?.(ignore));

    /** Redessine le contour et les poignées (après un geste, ou quand la carte de l'hôte a bougé). */
    function redraw() {
      const p = T.current().map(project),
        pts = p.map(q => `${q.x},${q.y}`).join(' '),
        // le haut de la planche : le milieu des coins (x1, y1) et (x0, y1), la poignée ronde au-delà
        top = [(p[2].x + p[3].x) / 2, (p[2].y + p[3].y) / 2],
        c = T.centre(),
        len = Math.hypot(top[0] - c[0], top[1] - c[1]) || 1,
        knob = [top[0] + (top[0] - c[0]) / len * 28, top[1] + (top[1] - c[1]) / len * 28];
      let html = `<polygon points="${pts}"/>`;
      if (!coarse) html += `<line x1="${top[0]}" y1="${top[1]}" x2="${knob[0]}" y2="${knob[1]}"/>` + p.map(q =>
          `<rect data-pa="corner" x="${q.x - 7}" y="${q.y - 7}" width="14" height="14"/>`).join('') +
        `<circle data-pa="turn" cx="${knob[0]}" cy="${knob[1]}" r="11"/><text x="${knob[0]}" y="${knob[1]}">↻</text>`;
      else if (!touched) html += [
        [c[0] + 70, c[1] - 75],
        [c[0] - 70, c[1] + 75]
      ].map(([x, y]) => `<circle class="pa-finger" cx="${x}" cy="${y}" r="42"/>`).join('');
      svg.innerHTML = html;
    }

    const changed = () => {
      redraw();
      onChange();
    };

    box.addEventListener('pointerdown', e => {
      if (e.pointerType === 'touch' || e.button !== 0 || skip(e)) return;
      const kind = e.target.closest?.('[data-pa]')?.dataset.pa || 'move',
        [x, y] = at(e);
      // preventDefault d'un pointerdown retient aussi le mousedown de compatibilité : la carte de l'hôte ne bouge pas
      e.preventDefault();
      e.stopPropagation();
      drag = {
        kind,
        x,
        y,
        id: e.pointerId
      };
      try {
        box.setPointerCapture(e.pointerId);
      } catch {
        /* pointeur déjà relâché */
      }
    }, opt);
    box.addEventListener('pointermove', e => {
      if (!drag || e.pointerId !== drag.id) return;
      const [x, y] = at(e),
        c = T.centre();
      if (drag.kind === 'move') T.move(x - drag.x, y - drag.y);
      else if (drag.kind === 'turn') T.turn((Math.atan2(y - c[1], x - c[0]) - Math.atan2(drag.y - c[1], drag.x - c[0])) * 180 / Math
        .PI, c);
      else {
        const was = Math.hypot(drag.x - c[0], drag.y - c[1]),
          now = Math.hypot(x - c[0], y - c[1]);
        if (was > 4 && now > 4) T.zoom(now / was, c);
      }
      drag.x = x;
      drag.y = y;
      changed();
    }, opt);
    const drop = e => {
      if (drag && e.pointerId === drag.id) drag = null;
    };
    box.addEventListener('pointerup', drop, opt);
    box.addEventListener('pointercancel', drop, opt);
    box.addEventListener('wheel', e => {
      if (skip(e)) return;
      e.preventDefault();
      e.stopPropagation();
      T.zoom(WHEEL ** -Math.max(-300, Math.min(300, e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY)), at(e));
      changed();
    }, opt);
    box.addEventListener('dblclick', e => {
      if (skip(e)) return;
      e.preventDefault();
      e.stopPropagation();
    }, opt);

    const two = e => [0, 1].map(i => at(e.touches[i]));
    box.addEventListener('touchstart', e => {
      if (e.touches.length < 2) return;
      e.preventDefault();
      e.stopPropagation();
      if (!pinch) onGesture(true);
      pinch = two(e);
    }, opt);
    box.addEventListener('touchmove', e => {
      if (!pinch || e.touches.length < 2) return;
      e.preventDefault();
      e.stopPropagation();
      const now = two(e),
        mid = pts => [(pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2],
        span = pts => Math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]),
        angle = pts => Math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0]) * 180 / Math.PI,
        from = mid(pinch),
        to = mid(now);
      if (span(pinch) > 8 && span(now) > 8) {
        let turn = angle(now) - angle(pinch);
        turn = ((turn + 540) % 360) - 180;
        T.zoomTurn(span(now) / span(pinch), turn, from);
      }
      T.move(to[0] - from[0], to[1] - from[1]);
      pinch = now;
      touched = true;
      changed();
    }, opt);
    const lift = e => {
      if (!pinch || e.touches.length >= 2) return;
      pinch = null;
      onGesture(false);
      redraw();
    };
    box.addEventListener('touchend', lift, opt);
    box.addEventListener('touchcancel', lift, opt);

    redraw();
    return {
      ...T,
      redraw,
      step(kind) {
        T.step(kind);
        changed();
      },
      stop() {
        off.abort();
        svg.remove();
        if (pinch) onGesture(false);
        pinch = drag = null;
      }
    };
  }

  globalThis.PlateAdjust = Object.freeze({
    attach,
    transform,
    read,
    PX_STEP,
    SCALE_STEP,
    TURN_STEP
  });
})();
