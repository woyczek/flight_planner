// V3 data — « Ajuster la planche » : déplacer, agrandir et tourner à la main une planche posée sur une carte (Maintenance › Cartes ;
// la maquette validée cartes_v2_ajuster_*). La planche bouge, la carte reste.
//
// Module PUR, sans import ni export (comme frame/lib/esc.js) : il pose `PlateAdjust` sur la page. Un module ES le charge par
// `import './plate_adjust.js'`, un paquet classique le colle tel quel (le futur cadre satellite du volet « Relevés », chargé dans un bac
// à sable sans same-origin). Il ne connaît ni la Carte, ni l'application, ni MapLibre : l'hôte lui donne `project([lon, lat]) → {x, y}`
// et `unproject([x, y]) → [lon, lat]` en pixels de son cadre.
//
// Souris et stylet : SUR la planche, glisser la déplace et la molette change son échelle autour du point visé (2 % par cran, 0,2 % avec Maj) ;
// HORS de la planche, glisser et molette restent à la carte de l'hôte (la vue entière, la planche suivant la carte) ; Espace maintenue rend la
// vue à la carte où que soit le curseur (la planche peut couvrir tout l'écran, de près). La poignée ronde tourne la planche, un coin carré
// l'agrandit autour de son centre. Le curseur le dit avant le clic (« déplacer » sur la planche, « main » hors d'elle) et le cadre s'épaissit au
// survol. Toucher : un doigt sur la planche la déplace (`onGesture(vrai)` dit à l'hôte de suspendre son déplacement le temps de ce geste), un doigt
// hors d'elle et DEUX doigts n'importe où restent à la carte ; l'échelle et la rotation au doigt passent par les poignées et les boutons.
// Clavier (hors d'un champ de saisie) : flèches = déplacer, + et − = l'échelle, Maj = dix fois plus ; aucune touche de rotation (les boutons).
//
// Tout le calcul est une SIMILITUDE accumulée en Mercator : `apply(points)` la rejoue sur n'importe quels points [lon, lat] (les quatre
// coins du calage, ceux du dessin posé, les tracés). `reset()` revient au départ.
(function() {
  'use strict';
  if (globalThis.PlateAdjust) return;
  // La justification des pas : planche entière à l'écran, elle fait quelque 600 px de large, soit une demi-diagonale de 350 px ; un pas fin doit
  // bouger le BORD de la planche d'environ 1 px d'écran : 1 px de déplacement, 0,2 % d'échelle (0,7 px au bord), 0,1° de rotation (0,6 px au bord).
  // La finesse suit le zoom de la vue : un pixel d'écran est de moins en moins de terrain à mesure qu'on zoome. Maj : dix fois plus (le « gros » pas).
  const PX_STEP = 1, // un pas fin de déplacement, en pixels du cadre
    SCALE_STEP = 1.002, // un pas fin d'échelle : 0,2 %
    TURN_STEP = .1, // un pas fin de rotation, en degrés
    BIG = 10, // Maj : dix fois plus
    WHEEL_NOTCH = 1.02, // l'échelle d'un cran de molette : 2 %
    WHEEL_FINE = 1.002, // avec Maj : 0,2 %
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
      /** Un pas fin : 'left' 'right' 'up' 'down' 'smaller' 'bigger' 'ccw' 'cw' ; `big` (Maj) : dix fois plus. Un bouton vaut exactement sa touche. */
      step(kind, big = false) {
        const k = big ? BIG : 1,
          moves = {
            left: [-PX_STEP * k, 0],
            right: [PX_STEP * k, 0],
            up: [0, -PX_STEP * k],
            down: [0, PX_STEP * k]
          };
        if (moves[kind]) move(...moves[kind]);
        else if (kind === 'bigger') zoomTurn(SCALE_STEP ** k, 0);
        else if (kind === 'smaller') zoomTurn(1 / SCALE_STEP ** k, 0);
        else if (kind === 'cw') zoomTurn(1, TURN_STEP * k);
        else if (kind === 'ccw') zoomTurn(1, -TURN_STEP * k);
      }
    };
  }

  const STYLE = `.pa-layer{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:3;overflow:visible}
.pa-layer polygon{fill:none;stroke:var(--sog-accent,#1d6fd8);stroke-width:2}
.pa-layer line{stroke:var(--sog-accent,#1d6fd8);stroke-width:2}
.pa-layer [data-pa]{pointer-events:auto;fill:#fff;stroke:var(--sog-accent,#1d6fd8);stroke-width:2;cursor:nwse-resize}
.pa-layer [data-pa=turn]{cursor:grab}
.pa-layer [data-pa]{touch-action:none}
.pa-layer.pa-hot polygon{stroke-width:4}
.pa-on canvas{cursor:move !important}
.pa-off canvas{cursor:grab !important}
.pa-layer text{fill:var(--sog-accent,#1d6fd8);font:600 15px system-ui,sans-serif;text-anchor:middle;dominant-baseline:central;pointer-events:none}
.pa-layer .pa-hint{fill:none}`;

  /** Branche les gestes sur `box` (le cadre positionné qui contient la carte de l'hôte) pour la planche dont les quatre coins sont
   *  `corners`. opts : project, unproject, onChange() (la planche a bougé), onGesture(vrai | faux) (un doigt déplace la planche : l'hôte suspend son
   *  déplacement le temps du geste), coarse (l'écran est tactile : poignées plus grandes), ignore (sélecteur des éléments du cadre qui gardent leurs
   *  gestes). Rend la similitude (voir transform) avec redraw(), step(kind, big) et stop(). */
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
      },
      HANDLE = coarse ? 28 : 14, // le côté d'un coin carré
      KNOB = coarse ? 22 : 11; // le rayon de la poignée ronde
    let drag = null, // le glisser en cours à la souris : { kind, x, y, id }
      finger = null, // le doigt qui déplace la planche : { id, x, y }
      space = false, // Espace est maintenue : les gestes vont à la carte, où que soit le curseur
      spaceUsed = false; // un geste a eu lieu pendant qu'elle était maintenue (le relâcher ne doit rien activer)
    if (!document.querySelector('style[data-plate-adjust]')) {
      const st = document.createElement('style');
      st.dataset.plateAdjust = '';
      st.textContent = STYLE;
      document.head.append(st);
    }
    svg.setAttribute('class', 'pa-layer');
    svg.setAttribute('aria-hidden', 'true');
    box.append(svg);
    box.classList.add('pa-off');

    const at = e => {
      const r = box.getBoundingClientRect();
      return [e.clientX - r.left, e.clientY - r.top];
    };
    const skip = e => !!(ignore && e.target?.closest?.(ignore));
    /** Le point (pixels du cadre) est-il sur la planche ? (le quadrilatère de ses quatre coins) */
    const inside = ([x, y]) => {
      const p = T.current().map(project);
      let hit = false;
      for (let i = 0, j = 3; i < 4; j = i++)
        if ((p[i].y > y) !== (p[j].y > y) && x < (p[j].x - p[i].x) * (y - p[i].y) / (p[j].y - p[i].y) + p[i].x) hit = !hit;
      return hit;
    };
    /** Le curseur le dit avant le clic : « déplacer » sur la planche, « main » hors d'elle (ou Espace maintenue) ; le cadre s'épaissit au survol. */
    const hover = on => {
      const hot = !!on && !space;
      box.classList.toggle('pa-on', hot);
      box.classList.toggle('pa-off', !hot);
      svg.classList.toggle('pa-hot', hot);
    };
    const isField = t => !!t?.closest?.('input,textarea,select,[contenteditable]:not([contenteditable=false])');

    /** Redessine le contour et les poignées (après un geste, ou quand la carte de l'hôte a bougé). */
    function redraw() {
      const p = T.current().map(project),
        pts = p.map(q => `${q.x},${q.y}`).join(' '),
        // le haut de la planche : le milieu des coins (x1, y1) et (x0, y1), la poignée ronde au-delà
        top = [(p[2].x + p[3].x) / 2, (p[2].y + p[3].y) / 2],
        c = T.centre(),
        len = Math.hypot(top[0] - c[0], top[1] - c[1]) || 1,
        knob = [top[0] + (top[0] - c[0]) / len * (KNOB + 17), top[1] + (top[1] - c[1]) / len * (KNOB + 17)];
      svg.innerHTML = `<polygon points="${pts}"/><line x1="${top[0]}" y1="${top[1]}" x2="${knob[0]}" y2="${knob[1]}"/>` + p.map(q =>
          `<rect data-pa="corner" x="${q.x - HANDLE / 2}" y="${q.y - HANDLE / 2}" width="${HANDLE}" height="${HANDLE}"/>`).join('') +
        `<circle data-pa="turn" cx="${knob[0]}" cy="${knob[1]}" r="${KNOB}"/><text x="${knob[0]}" y="${knob[1]}">↻</text>`;
    }

    const changed = () => {
      redraw();
      onChange();
    };

    box.addEventListener('pointerdown', e => {
      if (e.button !== 0 || skip(e)) return;
      const handle = e.target.closest?.('[data-pa]'),
        pos = at(e);
      // un doigt sur la planche passe par touchstart ; hors de la planche (ou Espace maintenue), le geste reste à la carte de l'hôte
      if (e.pointerType === 'touch' ? !handle : !handle && (space || !inside(pos))) return;
      if (space) spaceUsed = true;
      // preventDefault d'un pointerdown retient aussi le mousedown de compatibilité : la carte de l'hôte ne bouge pas
      e.preventDefault();
      e.stopPropagation();
      drag = {
        kind: handle?.dataset.pa || 'move',
        x: pos[0],
        y: pos[1],
        id: e.pointerId
      };
      hover(true);
      try {
        box.setPointerCapture(e.pointerId);
      } catch {
        /* pointeur déjà relâché */
      }
    }, opt);
    box.addEventListener('pointermove', e => {
      if (!drag) {
        if (e.pointerType !== 'touch' && !skip(e)) hover(inside(at(e)));
        return;
      }
      if (e.pointerId !== drag.id) return;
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
      if (!drag || e.pointerId !== drag.id) return;
      drag = null;
      if (e.pointerType !== 'touch') hover(inside(at(e)));
    };
    box.addEventListener('pointerup', drop, opt);
    box.addEventListener('pointercancel', drop, opt);
    box.addEventListener('wheel', e => {
      // hors de la planche, ou Espace maintenue : la molette reste à la carte (la vue entière, la planche avec elle)
      if (skip(e) || space || !inside(at(e))) return;
      e.preventDefault();
      e.stopPropagation();
      // un cran de molette : 2 % (0,2 % avec Maj) ; Maj fait souvent passer le défilement en horizontal (deltaX) ; un défilement fin (pavé tactile) compte au prorata
      const raw = e.deltaY || e.deltaX,
        notches = Math.max(-3, Math.min(3, e.deltaMode === 1 ? raw / 3 : raw / 100));
      T.zoom((e.shiftKey ? WHEEL_FINE : WHEEL_NOTCH) ** -notches, at(e));
      changed();
    }, opt);
    box.addEventListener('dblclick', e => {
      if (skip(e) || !inside(at(e))) return;
      e.preventDefault();
      e.stopPropagation();
    }, opt);

    // Toucher : un doigt sur la planche la déplace ; un doigt hors d'elle, ou deux doigts, restent à la carte
    box.addEventListener('touchstart', e => {
      if (skip(e) || e.target.closest?.('[data-pa]')) return;
      if (e.touches.length === 1 && inside(at(e.touches[0]))) {
        const [x, y] = at(e.touches[0]);
        finger = {
          id: e.touches[0].identifier,
          x,
          y
        };
        onGesture(true);
      } else if (finger) {
        finger = null;
        onGesture(false);
      }
    }, opt);
    box.addEventListener('touchmove', e => {
      if (!finger || e.touches.length !== 1) return;
      const t = [...e.touches].find(x => x.identifier === finger.id);
      if (!t) return;
      if (e.cancelable) e.preventDefault();
      const [x, y] = at(t);
      T.move(x - finger.x, y - finger.y);
      finger.x = x;
      finger.y = y;
      changed();
    }, opt);
    const lift = e => {
      if (!finger || [...e.touches].some(x => x.identifier === finger.id)) return;
      finger = null;
      onGesture(false);
      redraw();
    };
    box.addEventListener('touchend', lift, opt);
    box.addEventListener('touchcancel', lift, opt);

    // Clavier, hors d'un champ de saisie : flèches = déplacer, + et − = l'échelle ; Maj = dix fois plus aux flèches et au pavé numérique SEULEMENT :
    // « + » et « − » de la rangée du haut gardent toujours le pas fin (sur un clavier français Maj + « − » frappe un « 6 », et « + » demande Maj) ;
    // Espace maintenue = les gestes vont à la carte
    const KEYS = {
      ArrowLeft: 'left',
      ArrowRight: 'right',
      ArrowUp: 'up',
      ArrowDown: 'down',
      '+': 'bigger',
      '=': 'bigger',
      NumpadAdd: 'bigger',
      '-': 'smaller',
      _: 'smaller',
      NumpadSubtract: 'smaller'
    };
    document.addEventListener('keydown', e => {
      if (isField(e.target) || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === ' ') {
        e.preventDefault();
        space = true;
        hover(false);
        return;
      }
      const kind = KEYS[e.key] || KEYS[e.code];
      if (!kind) return;
      // la carte de l'hôte a ses propres flèches et + − (elle se déplacerait et zoomerait) : en capture, ces touches sont à la planche seule
      e.preventDefault();
      e.stopPropagation();
      step(kind, e.shiftKey && /^Numpad|^Arrow/.test(e.code));
    }, {
      signal: off.signal,
      capture: true
    });
    document.addEventListener('keyup', e => {
      if (e.key !== ' ' || !space) return;
      space = false;
      if (spaceUsed) e.preventDefault();
      spaceUsed = false;
    }, {
      signal: off.signal
    });
    globalThis.addEventListener('blur', () => {
      space = false;
    }, {
      signal: off.signal
    });

    /** Un pas fin (clavier ou bouton) : la planche bouge, le contour suit, l'hôte est prévenu. */
    function step(kind, big = false) {
      T.step(kind, big);
      changed();
    }

    redraw();
    return {
      ...T,
      redraw,
      step,
      stop() {
        off.abort();
        svg.remove();
        box.classList.remove('pa-on', 'pa-off');
        if (finger) onGesture(false);
        finger = drag = null;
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
