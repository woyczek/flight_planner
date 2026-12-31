(() => {
  'use strict';
  // V3 maps — libellés de la route (réservés avant tout le reste) et son tracé : partie du rendu sortie de render.js le
  // 29 octobre 2026 (SPEC § 1 : aucun fichier du module au-delà de 60 Ko). Script classique chargé après render.js : il lit
  // les aides du noyau dans window.MapsRender.kit et y range ses dessins (draw() les appelle par K). Le code est celui de
  // render.js, déplacé tel quel.
  const R = window.MapsRender;
  if (!R?.kit || R.parts?.route) return;
  const {
    halo
  } = R.kit;
  /** Un identifiant qui est un mot de coordonnées (« 4630N00130W », « 46N001W », « 463000N0013000W ») : illisible, le point est montré sous son nom quand il en a un (même forme que FPL_COORD de lib/vertical_profile.js). */
  const COORD_ID = /^\d{2}(?:\d{2}(?:\d{2})?)?[NS]\d{3}(?:\d{2}(?:\d{2})?)?[EW]$/i;

  /** Branches de la route (paires d'identifiants consécutifs, dans les deux sens) : le cartouche d'une voie qui en suit une est
   *  dessiné au-dessus du trait de la route (qui le couvrirait sinon), toujours posé sur son tronçon. */
  const routeLegs = route => {
    const s = new Set();
    for (let i = 1; i < (route || []).length; i++) {
      const a = String(route[i - 1]?.id || ''),
        b = String(route[i]?.id || '');
      if (a && b) s.add(`${a}|${b}`).add(`${b}|${a}`);
    }
    return s;
  };
  /** Points de la trace à 16, 32, 48 et 64 px de q le long de chacun des tronçons q → b (bs : leurs autres bouts, à l'écran), en
   *  alternant les tronçons ; un point plus près de l'autre bout que 8 px n'est pas pris (jamais hors de la trace). */
  function along(q, bs) {
    const out = [];
    for (const d of [16, 32, 48, 64])
      for (const b of bs) {
        const len = b ? Math.hypot(b.x - q.x, b.y - q.y) : 0;
        if (len > d + 8) out.push({
          x: q.x + (b.x - q.x) * d / len,
          y: q.y + (b.y - q.y) * d / len
        });
      }
    return out;
  }
  /** Noms de TOC et TOD (plan : [{ name, q, w, along(d) }], w la largeur du nom) : au nord-est du losange, au sud-est, au
   *  nord-ouest, au sud-ouest, puis les mêmes places autour d'un point glissé le long de la trace (along, de 16 à 64 px de part et
   *  d'autre) ; sans place, le nom se tait (le losange reste). Rend [{ name, r }], r la place prise ({ x, y, align } du texte) ou
   *  null. */
  function planLabels(plan, pl) {
    const out = [],
      corners = (q, w) => [
        [8, -9, 'left'],
        [8, 10, 'left'],
        [-8, -9, 'right'],
        [-8, 10, 'right']
      ].map(([dx, dy, align]) => {
        const x0 = align === 'left' ? q.x + dx : q.x + dx - w;
        return {
          x0,
          x1: x0 + w,
          y0: q.y + dy - 7,
          y1: q.y + dy + 7,
          x: q.x + dx,
          y: q.y + dy,
          align
        };
      });
    for (const m of plan || []) {
      const o = {
        name: m.name,
        id: m.id ?? m.name,
        r: null
      };
      out.push(o);
      if (!m.name) continue; // le début d'un palier : le losange seul
      R.kit.ask(pl, {
        layer: 'routeLabels',
        rank: 'route',
        key: `plan:${m.id ?? m.name}`,
        anchor: m.q,
        boxes: [m.q, ...[16, -16, 32, -32, 48, -48, 64, -64].map(d => m.along?.(d))].filter(Boolean).flatMap(q => corners(q, m.w)),
        paint: r => o.r = r
      });
    }
    return out;
  }
  /** Libellés de la route (points : identifiant et niveau) réservés dans le placeur avant tout le reste :
   *  [{ text, x, y, size, align }] ; les extrémités sont toujours écrites. */
  function routeLabels(route, toC, scale, pl, level = null, env) {
    const pts = (route || []).filter(p => Number.isFinite(p?.lat) && Number.isFinite(p?.lon)),
      f0 = 12 * scale,
      out = [];
    if (pts.length < 2) return out;
    // SOG-0725 : un texte de rang (1) (le départ, l'arrivée) reste entièrement dans la vue (env.view) : seules ses places qui y tiennent sont
    // demandées (dans le même ordre), et s'il n'en est aucune toutes le restent ; il est écrit même sans place libre (force) : mieux vaut un
    // nom lisible par-dessus un autre texte qu'un nom coupé par le bord
    const v = env?.view,
      inView = (spots, end) => {
        if (!end || !v) return spots;
        const fits = b => b.x0 >= 0 && b.y0 >= 0 && b.x1 <= v.W && b.y1 <= v.H,
          fit = spots.filter(fits);
        return fit.length ? fit : spots;
      };
    // SOG-0954 (l'ergonome, 18/12) : la marque de la route (env.routeMark, « sans contrôle RAD ») — un cartouche à côté du plus long
    // tronçon vu, demandé avant les noms des points et toujours écrit (une mise en garde ne se tait pas faute de place)
    if (env?.routeMark) {
      const qs = pts.map(p => toC(p.lat, p.lon)),
        k = qs.slice(1).reduce((b, q, i) => Math.hypot(q.x - qs[i].x, q.y - qs[i].y) > Math.hypot(qs[b + 1].x - qs[b].x, qs[b + 1].y - qs[
          b].y) ? i : b, 0),
        a = qs[k],
        b = qs[k + 1],
        len = Math.hypot(b.x - a.x, b.y - a.y) || 1,
        nx = -(b.y - a.y) / len,
        ny = (b.x - a.x) / len,
        fm = 11 * scale,
        w = env.routeMark.length * fm * .6 + 8 * scale,
        h = fm + 6 * scale,
        at = (d, t = .5) => ({
          x: a.x + (b.x - a.x) * t + nx * d,
          y: a.y + (b.y - a.y) * t + ny * d
        });
      R.kit.ask(pl, {
        layer: 'routeLabels',
        rank: 'route',
        key: 'route:mark',
        anchor: at(0),
        force: 'reserve',
        boxes: [18, -18, 32, -32].flatMap(d => [.5, .35, .65].map(t => at(d * scale + Math.sign(d) * h / 2, t))).map(c => ({
          x0: c.x - w / 2,
          y0: c.y - h / 2,
          x1: c.x + w / 2,
          y1: c.y + h / 2
        })),
        paint: r => out.push({
          text: env.routeMark,
          x: (r.x0 + r.x1) / 2,
          y: (r.y0 + r.y1) / 2,
          size: fm,
          box: true,
          align: 'center',
          mark: true,
          color: env.theme?.dark ? '#f59e0b' :
            '#b45309' // l'ambre d'une mise en garde, ni la teinte de la route ni le rouge d'une erreur
        })
      });
    }
    // SOG-0723 : le départ et l'arrivée sont servis en premier (et réservés), puis les noms des autres points
    const order = [...pts.keys()].sort((a, b) => ((b === 0 || b === pts.length - 1) ? 1 : 0) - ((a === 0 || a === pts.length - 1) ? 1 :
      0));
    for (const i of order) {
      const p = pts[i],
        q = toC(p.lat, p.lon),
        end = i === 0 || i === pts.length - 1,
        // altitude à atteindre au point (alt), sinon niveau tenu à partir du point (lvl ; pas au départ, déjà en tête)
        h = Number.isFinite(p.alt) ? p.alt : i > 0 && !end && +p.lvl?.ft > 0 ? +p.lvl.ft : NaN,
        // niveau écrit comme dans toute la suite (formatLevel de frame/lib/route_text.js, donné par l'écran)
        alt = Number.isFinite(h) ? level ? level(h) : h >= 10000 ? `FL${Math.round(h / 100)}` : `${h} ft` : '',
        // le temps sur zone du point (« ⏱ 0:20 », Carburant : route.holds) à la suite de son nom
        hold = +p.hold > 0 ? `⏱ ${Math.floor(p.hold / 60)}:${String(p.hold % 60).padStart(2, '0')}` : '',
        // le nom du point dans la mission (« PT1 ») : seul quand l'identifiant est un mot de coordonnées (illisible), sinon à la suite de l'identifiant ;
        // SOG-0621 : un point dont l'identifiant est une coordonnée est montré sous son NOM (holdName, sinon `place`, le nom du lieu écrit par Carburant) quand il en a un, jamais sous la coordonnée seule
        coord = COORD_ID.test(p.id || ''),
        // a point of the mission shown (departure, turning point, target, arrival): the mission writes its name, only the level and the time on station stay here
        named = !!env?.missionNamed?.(p),
        title = named ? '' : coord ? p.holdName || p.place || p.id || '' : p.holdName ? `${p.id || ''} (${p.holdName})` : p.id || p.name || '',
        text = [title, alt, hold].filter(Boolean).join(' · '),
        // un terrain fermé au milieu de la route (l'ergonome, 24 déc. 2026) : « XXFE fermé », le mot d'env.closedWord (nature.js) ; sans place
        // pour lui, c'est le MOT qui cède, jamais le code (ses places viennent après celles du texte entier) ; les bouts : l'étiquette du terrain gardé le dit
        word = !named && !end && !coord && env?.closedWord ? env.closedWord(p.id) || '' : '',
        long = word ? [`${title} ${word}`, alt, hold].filter(Boolean).join(' · ') : '';
      if (!text) continue;
      const f = end ? 13 * scale : f0,
        // les quatre places d'un texte (nord-est, sud-est, nord-ouest, sud-ouest) ; said : le texte écrit à cette place
        spots = said => {
          const r = {
            x0: q.x + 7 * scale,
            y0: q.y + 2 * scale,
            x1: q.x + 9 * scale + said.length * f * .6,
            y1: q.y + 4 * scale + f * 1.2,
            said
          };
          return [r, {
            x0: r.x0,
            y0: q.y + 8 * scale,
            x1: r.x1,
            y1: q.y + 8 * scale + (r.y1 - r.y0),
            said
          }, {
            x0: q.x - 10 * scale - (r.x1 - r.x0),
            y0: r.y0,
            x1: q.x - 10 * scale,
            y1: r.y1,
            align: 'right', // à gauche du point le texte finit au bord de sa boîte, quelle que soit sa largeur : il ne mord jamais sur le losange
            said
          }, {
            x0: q.x - 10 * scale - (r.x1 - r.x0),
            y0: q.y + 8 * scale,
            x1: q.x - 10 * scale,
            y1: q.y + 8 * scale + (r.y1 - r.y0),
            align: 'right',
            said
          }];
        },
        r = spots(text)[0];
      // les deux bouts toujours écrits (sans place : quand même, sans la réserver)
      R.kit.ask(pl, {
        layer: 'routeLabels',
        rank: 'route',
        // un point qui est un terrain : la clé du terrain (son code), dont le nom est la seule boîte (SPEC § 3) ; un terrain que la carte
        // ne dessine pas garde ce libellé
        key: /^[A-Z]{4}$/.test(p.id || '') ? p.id : `${p.id || p.name}@${(+p.lat).toFixed(4)},${(+p.lon).toFixed(4)}`,
        anchor: q,
        force: end ? 'reserve' : false, // les deux bouts toujours écrits ET réservés : les autres textes les contournent
        // SOG-0723 : le nom du point passe avant « TOC » / « TOD » (le losange est réservé avant lui, jamais déplacé) : à sa place habituelle (nord-est), sinon sud-est, nord-ouest, sud-ouest
        boxes: inView([...(long ? spots(long) : []), ...spots(text)], end),
        paint: b => out.push({
          text: b.said || text,
          x: b.align === 'right' ? b.x1 : b.x0,
          y: b.y0 + (q.y + 3 * scale + f * .6 - r.y0),
          size: f,
          align: b.align || 'left'
        })
      });
      // heure estimée du point (vol démarré, de près : p.eta, posé par l'écran) : sous son nom, sinon au-dessus du point,
      // sinon à sa gauche, puis glissée le long des tronçons du point (le suivant d'abord), jamais hors de la trace ; sans place
      // elle se tait (le terrain et ses balises passent avant, rang route)
      if (p.eta) {
        const fe = f * .85,
          we = p.eta.length * fe * .6,
          spots = [
            [r.x0, r.y1 + 1 * scale, 'left'],
            [q.x + 7 * scale, q.y - 6 * scale - fe * 1.2, 'left'],
            [q.x - 9 * scale - we, q.y + 2 * scale, 'left'],
            [q.x - 9 * scale - we, q.y - 6 * scale - fe * 1.2, 'left']
          ];
        for (const s of along(q, [pts[i + 1], pts[i - 1]].map(n => n && toC(n.lat, n.lon))))
          spots.push([s.x + 4 * scale, s.y + 3 * scale, 'left'], [s.x + 4 * scale, s.y - 3 * scale - fe * 1.2, 'left']);
        R.kit.ask(pl, {
          layer: 'routeLabels',
          rank: 'route',
          key: `eta:${p.id || p.name}`,
          anchor: q,
          boxes: spots.map(([x, y, align]) => ({
            x0: x,
            y0: y,
            x1: x + we + 2 * scale,
            y1: y + fe * 1.2,
            x,
            y,
            align
          })),
          paint: e => out.push({
            text: p.eta,
            x: e.x,
            y: e.y + fe * .6,
            size: fe,
            align: e.align,
            color: env.theme.accent
          })
        });
      }
    }
    // le cartouche d'une voie aérienne au milieu de son tronçon (assez long à l'écran), sa place demandée comme celle des autres libellés de la route (SOG-0095)
    for (let i = 1; i < pts.length; i++) {
      const b = pts[i],
        a = pts[i - 1];
      if (!b.via) continue;
      const qa = toC(a.lat, a.lon),
        qb = toC(b.lat, b.lon),
        len = Math.hypot(qb.x - qa.x, qb.y - qa.y);
      if (len < 90 * scale) continue;
      const m = {
          x: (qa.x + qb.x) / 2,
          y: (qa.y + qb.y) / 2
        },
        w = b.via.length * 7.5 * scale + 8,
        h = 15 * scale;
      R.kit.ask(pl, {
        layer: 'routeLabels',
        rank: 'route',
        key: `via:${b.via}@${Math.round(m.x)},${Math.round(m.y)}`,
        anchor: m,
        boxes: [{
          x0: m.x - w / 2,
          y0: m.y - h / 2,
          x1: m.x + w / 2,
          y1: m.y + h / 2
        }],
        paint: () => out.push({
          text: b.via,
          x: m.x,
          y: m.y,
          size: 11 * scale,
          align: 'center',
          box: true
        })
      });
    }
    return out;
  }
  /** Route : trait violet, points, libellés réservés (routeLabels). */
  function drawRoute(ctx, route, toC, scale, labels = [], {
    color = null,
    lines = null
  } = {}, env) {
    color ||= env.pal.route;
    const pts = (route || []).filter(p => Number.isFinite(p?.lat) && Number.isFinite(p?.lon));
    if (pts.length < 2) return;
    ctx.save();
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    // lines : les suites de points que la route trace (la SID et la STAR choisies dessinent leurs propres tronçons) ; sans elles,
    // tous les points de la route
    // un tronçon direct (DCT : entre deux points de la route, sans voie aérienne qui y mène) en pointillé, un tronçon de voie aérienne en trait plein (son cartouche est écrit sur lui) ;
    // ce qui vient d'une procédure reste plein (SOG-0095)
    const direct = (a, b) => (a.origin || 'route') === 'route' && (b.origin || 'route') === 'route' && !b.via,
      // un tronçon qui mène à un point dont la position est inconnue sur cet appareil (b.gapBefore, SOG-0420) : en pointillé GRIS, à part du direct ; la Carte ne le trace jamais comme la route
      gapLeg = (a, b) => (b.origin || 'route') === 'route' && Array.isArray(b.gapBefore) && b.gapBefore.length > 0,
      kindOf = (a, b) => gapLeg(a, b) ? 'gap' : direct(a, b) ? 'dct' : 'full',
      dash = [Math.max(9, 11 * scale), Math.max(7, 8 * scale)],
      gapDash = [Math.max(3, 4 * scale), Math.max(6, 7 * scale)],
      line = second => {
        for (const run of lines || [pts]) {
          let seg = [],
            kind = null;
          const flush = () => {
            if (seg.length < 2) return;
            ctx.setLineDash(kind === 'gap' ? gapDash : kind === 'dct' ? dash : []);
            ctx.lineCap = kind === 'full' ? 'round' : 'butt';
            if (second) ctx.strokeStyle = kind === 'gap' ? env.pal.altn : color;
            ctx.beginPath();
            seg.forEach((p, i) => {
              const q = toC(p.lat, p.lon);
              i ? ctx.lineTo(q.x, q.y) : ctx.moveTo(q.x, q.y);
            });
            ctx.stroke();
          };
          run.forEach((p, i) => {
            if (!i) return void(seg = [p]);
            const d = kindOf(run[i - 1], p);
            if (kind === null) kind = d;
            if (d !== kind) {
              flush();
              seg = [run[i - 1]];
              kind = d;
            }
            seg.push(p);
          });
          flush();
        }
        ctx.setLineDash([]);
        ctx.lineCap = 'round';
      };
    // liseré du fond (détache la route des voies et des limites qu'elle croise), puis le trait : le plus épais de la carte
    ctx.strokeStyle = env.theme.bg;
    ctx.lineWidth = Math.max(5, 7.5 * scale);
    line();
    ctx.strokeStyle = color;
    ctx.lineWidth = Math.max(2.5, 4 * scale);
    line(true);
    for (const [i, p] of pts.entries()) {
      const q = toC(p.lat, p.lon),
        end = i === 0 || i === pts.length - 1;
      ctx.beginPath();
      ctx.arc(q.x, q.y, (end ? 6 : 4.5) * scale, 0, Math.PI * 2);
      ctx.fillStyle = env.theme.bg;
      ctx.fill();
      ctx.strokeStyle = color;
      ctx.lineWidth = Math.max(1.5, (end ? 2.5 : 2) * scale);
      ctx.stroke();
    }
    for (const l of labels) {
      if (l.box) { // le cartouche d'une voie aérienne, posé sur son tronçon : un petit panneau (papier, trait de la route, nom)
        ctx.save();
        ctx.font = `700 ${l.size}px Arial,sans-serif`;
        const w = ctx.measureText(l.text).width + 8,
          h = l.size + 6,
          lc = l.color || color; // SOG-0954 : la marque de la route a sa teinte
        ctx.fillStyle = env.theme.bg;
        ctx.fillRect(l.x - w / 2, l.y - h / 2, w, h);
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = lc;
        ctx.strokeRect(l.x - w / 2 + .75, l.y - h / 2 + .75, w - 1.5, h - 1.5);
        ctx.fillStyle = lc;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(l.text, l.x, l.y + .5);
        ctx.restore();
      } else halo(ctx, l.text, l.x, l.y, l.size, l.color || color, l.align);
    }
    ctx.restore();
  }

  /** Les directs sur instruction du contrôle (SOG-0326) : `trails` = [{ lost: [points], from, to }] (lost : le trajet abandonné, de
   *  l'ancre du direct au point où la route reprenait ; from → to : le direct). part 'lost' : le trajet initial abandonné, un trait
   *  fin dans la teinte de la route, sous elle ; part 'dct' : le direct, un trait PLEIN d'une teinte à lui (pal.direct), avec
   *  l'étiquette « DCT » — jamais la couleur seule, et jamais en pointillé (le pointillé dit le grand cercle). */
  function drawDirects(ctx, trails, toC, scale, env, part) {
    if (!trails?.length) return;
    ctx.save();
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    const stroke = pts => {
      ctx.beginPath();
      pts.forEach((p, i) => {
        const q = toC(p.lat, p.lon);
        i ? ctx.lineTo(q.x, q.y) : ctx.moveTo(q.x, q.y);
      });
      ctx.stroke();
    };
    for (const t of trails) {
      if (part === 'lost') {
        if (t.lost.length < 2) continue;
        ctx.globalAlpha = .6;
        ctx.strokeStyle = env.pal.route;
        ctx.lineWidth = Math.max(1.5, 2 * scale);
        stroke(t.lost);
        continue;
      }
      ctx.globalAlpha = 1;
      ctx.strokeStyle = env.theme.bg; // le liseré du fond, comme la route
      ctx.lineWidth = Math.max(5, 7.5 * scale);
      stroke([t.from, t.to]);
      ctx.strokeStyle = env.pal.direct;
      ctx.lineWidth = Math.max(2.5, 4 * scale);
      stroke([t.from, t.to]);
      const a = toC(t.from.lat, t.from.lon),
        b = toC(t.to.lat, t.to.lon),
        len = Math.hypot(b.x - a.x, b.y - a.y);
      if (len > 56) { // l'étiquette aux deux cinquièmes du direct, de côté (jamais sur le trait) ; un direct trop court ne la porte pas
        const nx = -(b.y - a.y) / len,
          ny = (b.x - a.x) / len,
          side = ny >= 0 ? 1 : -1; // du côté du bas de l'écran : les marques NM de la route sont au-dessus
        halo(ctx, 'DCT', a.x + (b.x - a.x) * .38 + nx * 15 * side, a.y + (b.y - a.y) * .38 + ny * 15 * side + 4, Math.max(11, 12 * scale),
          env.pal.direct, 'center');
      }
    }
    ctx.restore();
  }

  /** La route orthodromique (SOG-0145) : le grand cercle départ → arrivée, en pointillé fin dans la teinte atténuée de la route, sous
   *  elle. pts : ses points déjà en coordonnées de la vue (draw.js). */
  function drawGreatCircle(ctx, pts, scale, env) {
    if (!pts || pts.length < 2) return;
    ctx.save();
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.globalAlpha = .5;
    ctx.strokeStyle = env.pal.route;
    ctx.lineWidth = Math.max(1.2, 1.6 * scale);
    ctx.setLineDash([.1, Math.max(4, 6 * scale)]); // un point rond tous les quelques pixels : un pointillé fin
    ctx.beginPath();
    pts.forEach((q, i) => i ? ctx.lineTo(q.x, q.y) : ctx.moveTo(q.x, q.y));
    ctx.stroke();
    ctx.restore();
  }

  // son espace de noms, gelé (§ 10.29 e) : le noyau l'appelle par MapsRender.parts.route
  Object.defineProperty(R.parts, 'route', {
    value: Object.freeze({
      routeLegs,
      routeLabels,
      planLabels,
      drawRoute,
      drawDirects,
      drawGreatCircle
    }),
    enumerable: true
  });
})();
