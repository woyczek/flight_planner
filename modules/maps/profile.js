(() => {
  'use strict';
  // V3 maps — profil vertical du vol prévu (modules/maps/SPEC.md § 4 bis) : coupe de la route par SiaProfile (copie du
  // studio, lib/vertical_profile.js : échantillons, relief, espaces traversés, dessin) avec la trajectoire du vol :
  // celle que le devis de Carburant a comptée (profile.path et ses repères, lus sans rien recalculer : SOG-0927), sinon calculée par
  // SiaProfile aux taux reçus ou par défaut ; relief des tuiles Terrarium, ou, sans elles (hors ligne), les MORA des cases traversées.
  // Aucun texte d'interface : codes, niveaux et distances seulement.
  // API : window.MapsProfile = { build(points, { levelFt, profile, path, altAt, airspaces, elevation, mora }) → coupe,
  //   draw(ctx, coupe, { W, H, scale, window }) → géométrie, xOf(geo, s), sOf(geo, x), at(coupe, s) → { lat, lon, s, nm, alt,
  //   terrain, mora, zones }, posAt(coupe, s) → { lat, lon }, nearest(coupe, toC, x, y, maxPx) → s | null }.
  // Fenêtre (V3_SPECIFICATION § 7.1 règle 20) : `window` { from, to } en NM depuis le départ ; seule cette portion est dessinée,
  // l'axe vertical se recale sur ce qui y est visible. La géométrie rendue porte la fenêtre (w0, w1 en mètres) : xOf et sOf la
  // lisent, donc le curseur, les marques et la lecture des espaces (at, project, nearest travaillent en distance s et n'en dépendent
  // pas) restent justes sans que l'appelant s'en soucie.
  if (window.MapsProfile) return;
  const NM = 1852;
  const P = () => window.SiaProfile;

  /** Trajectoire de Carburant (profile.path [{ nm, ft }], V3_SPECIFICATION § 10.20 ; SOG-0927, frame/DECISIONS.md du 12 décembre 2026) :
   *  l'altitude de chaque échantillon est lue sur le chemin par altAt (verticalAt de frame/lib/vertical_path.js, la seule interpolation) ;
   *  TOC, paliers et TOD sont les repères du devis (profile.marks, ceux de la tuile de Carburant), jamais relus sur la polyligne : un
   *  changement de niveau donne deux transitions, son début (kind 'leave', le niveau quitté) et sa fin (kind 'reach', le niveau atteint).
   *  Un vol écrit avant les repères : TOC et TOD de profile.tocNm et profile.todNm, sans transition. Paliers nommés : chaque croisière
   *  d'un repère au suivant. Même forme que la trajectoire de SiaProfile. */
  function pathPlan(samples, total, path, profile, altAt) {
    const alt = samples.map(q => altAt(q.s / NM)),
      D = path[path.length - 1].nm,
      put = (nm, ft) => Number.isFinite(nm) && Number.isFinite(ft) ? {
        s: Math.min(total, Math.max(0, nm * NM)),
        alt: ft
      } : null,
      marks = Array.isArray(profile?.marks) ? profile.marks.filter(m => m && Number.isFinite(+m.nm) && Number.isFinite(+m.ft)) : [],
      mark = kind => marks.find(m => m.kind === kind),
      old = (nm) => profile?.[nm] != null && Number.isFinite(+profile[nm]) ? +profile[nm] : null,
      tocNm = mark('toc') ? +mark('toc').nm : old('tocNm'),
      todNm = mark('tod') ? +mark('tod').nm : old('todNm') === null ? null : D - old('todNm'),
      toc = tocNm === null ? null : put(tocNm, mark('toc') ? +mark('toc').ft : altAt(tocNm)),
      tod = todNm === null ? null : put(todNm, mark('tod') ? +mark('tod').ft : altAt(todNm)),
      changes = marks.filter(m => m.kind === 'step' && Number.isFinite(+m.to) && Number.isFinite(+m.endNm)),
      steps = changes.flatMap(m => [{
        ...put(+m.nm, +m.ft),
        kind: 'leave'
      }, {
        ...put(+m.endNm, +m.to),
        kind: 'reach'
      }]),
      // les croisières : du TOC au premier changement, de la fin de chacun au début du suivant, de la fin du dernier au TOD
      ends = toc && tod ? [toc.s, ...changes.flatMap(m => [+m.nm * NM, +m.endNm * NM]), tod.s] : [],
      levels = [];
    for (let i = 0; i + 1 < ends.length; i += 2)
      if (ends[i + 1] - ends[i] > total * .02) {
        const s = (ends[i] + ends[i + 1]) / 2;
        levels.push({
          s,
          alt: altAt(s / NM)
        });
      }
    return {
      alt,
      toc,
      tod,
      top: Math.max(...alt),
      levels,
      steps,
      fuel: true,
      path: true
    };
  }
  /** profile.path utilisable : au moins deux { nm, ft } finis, nm croissants, qui couvrent la distance du vol (à 3 NM ou 3 % près :
   *  un chemin périmé, d'une autre route, est écarté) ; sinon null. */
  function validPath(path, totalNm) {
    if (!Array.isArray(path) || path.length < 2) return null;
    const p = path.map(x => ({
      nm: x?.nm,
      ft: x?.ft
    }));
    if (!p.every((x, i) => typeof x.nm === 'number' && typeof x.ft === 'number' && Number.isFinite(x.nm) && Number.isFinite(x.ft) && (!
        i || x
        .nm >= p[i - 1].nm))) return null;
    return Math.abs(p[p.length - 1].nm - totalNm) <= Math.max(3, totalNm * .03) ? p : null;
  }

  /** Coupe de la route : points [{ id, lat, lon, noMark? }] (noMark : un point de procédure, sans nom sous la coupe), levelFt
   *  (niveau de croisière), profile (Carburant), path (profile.path de Carburant : la trajectoire que le devis compte) et altAt(path,
   *  nm) → ft (verticalAt du cadre, qui le lit ; la Carte le passe), airspaces (déjà choisis), elevation(lat, lon) → mètres (promesse ; rejet : relief inconnu), mora(lat, lon) → ft | null. */
  async function build(points, {
    levelFt = 0,
    profile = null,
    path = null,
    altAt = null,
    airspaces = [],
    elevation = null,
    mora = null,
    airways = []
  } = {}) {
    // le vol de Carburant (son chemin et de quoi le lire) : SiaProfile ne calcule aucune trajectoire à lui (SOG-0927) ; sinon, niveaux
    // des points (cheminement d'une mission : lvl, alt), ou le niveau de croisière au départ
    const quoted = Array.isArray(path) && path.length >= 2 && typeof altAt === 'function',
      own = !quoted && points.some(p => p.lvl || Number.isFinite(p.alt)),
      // SOG-0621 / SOG-0618 : un point dont l'identifiant est un mot de coordonnées (illisible) est nommé par son nom de lieu quand il en a un (le même mot que la carte : render_route.js)
      coordId = /^\d{2}(?:\d{2}(?:\d{2})?)?[NS]\d{3}(?:\d{2}(?:\d{2})?)?[EW]$/i,
      pts = points.map((p, i) => ({
        name: coordId.test(p.id || '') && (p.holdName || p.place) || p.id || p.name || '',
        lat: p.lat,
        lon: p.lon,
        ...(!quoted && Number.isFinite(p.alt) ? {
          alt: p.alt
        } : {}),
        ...(quoted ? {} : p.lvl ? {
          lvl: p.lvl
        } : i === 0 && levelFt > 0 && !own ? {
          lvl: {
            ft: levelFt
          }
        } : {}),
        // SOG-0760 (d) : un point de la SID ou de la STAR du vol (proc), son rôle (jonction, autre bout, milieu) et s'il porte une contrainte dessinée : l'ordre de
        // ses noms sous la coupe quand la place manque (vertical_profile.js)
        ...(p.proc && p.role ? {
          proc: p.proc,
          role: p.role,
          cons: !!p.cons
        } : {})
      }));
    let terrainOk = !!elevation;
    // relief : une sonde d'abord ; en échec (hors ligne, hôte refusé), coupe sans relief et MORA à la place
    if (elevation) try {
      const h = await elevation(pts[0].lat, pts[0].lon);
      if (!Number.isFinite(h)) terrainOk = false;
    } catch {
      terrainOk = false;
    }
    const ok2 = r => !!r;
    const rate = (fpm, kt) => +fpm > 0 && +kt > 0 ? {
      fpm: +fpm,
      kt: +kt
    } : undefined;
    const data = await P().build({
      points: pts,
      elevation: terrainOk ? elevation : async () => NaN,
      airspaces,
      obstacles: [],
      climb: rate(profile?.climbFpm, profile?.climbKt),
      descent: rate(profile?.descentFpm, profile?.descentKt)
    });
    // la trajectoire du devis de Carburant (profile.path, ses repères) ; sinon celle que SiaProfile a calculée seul (une mission, une
    // route de la Carte sans devis), dont les transitions se lisent sur son tracé
    const planned = quoted ? validPath(path, data.total / NM) : null;
    if (planned) data.plan = pathPlan(data.samples, data.total, planned, profile, nm => altAt(planned, nm));
    else if (data.plan) data.plan.steps = planSteps(data.samples, data.plan);
    const allMarks = data.marks; // un repère par point, avant le retrait de ceux des procédures : les tronçons de voie s'y lisent
    // SOG-0760 (d) : le tronçon de la SID et celui de la STAR du vol (du premier au dernier de leurs points) et leur nom : la coupe l'écrit comme celui d'une voie
    data.procBands = ['sid', 'star'].map(o => {
      const idx = points.map((p, i) => p.proc === o ? i : -1).filter(i => i >= 0);
      return idx.length > 1 && points[idx[0]].procName && allMarks[idx[0]] && allMarks[idx.at(-1)] ? {
        origin: o,
        name: points[idx[0]].procName,
        s0: allMarks[idx[0]].s,
        s1: allMarks[idx.at(-1)].s
      } : null;
    }).filter(Boolean);
    // d'où vient la trajectoire verticale : 'path' (celle du devis de Carburant), 'rates' (les taux de montée et de descente de la fiche de l'appareil), 'default' (des taux fixes : 1 000 ft/min
    // à 140 kt, 800 ft/min à 160 kt) ; la Carte le dit (SPEC § 8.2) ; null sans trajectoire
    data.planSource = !data.plan ? null : planned ? 'path' : ok2(rate(profile?.climbFpm, profile?.climbKt)) &&
      ok2(rate(
        profile?.descentFpm, profile?.descentKt)) ? 'rates' : 'default';
    // les points de procédure tracent la coupe sans se nommer sous elle (les noms et distances sont ceux de la route)
    if (points.some(p => p.noMark)) data.marks = data.marks.filter((m, i) => !points[i].noMark);
    data.terrainOk = terrainOk;
    // règle d'affichage du 25 octobre : pas d'espace de la surface au plafond (SIV, FIR, UIR, secteurs sans limites, SFC → UNL)
    data.crossed = data.crossed.filter(c => !window.SiaAero.surfaceToCeiling(c.a));
    const regulated = data.crossed; // tous les espaces de la route, avant le tri par la trajectoire : ils recouvrent les voies
    // espaces gardés : ceux où entre la trajectoire prévue (limites ASFC au-dessus du relief) ; sur un téléphone, les
    // autres (au-dessus ou au-dessous du vol) rendent la coupe illisible ; sans trajectoire (pas de niveau) : tous
    const alt = data.plan?.alt,
      lim = window.SiaAero.limitFt,
      rel = t => window.SiaAero.limitRead(t).rel;
    if (alt && lim) data.crossed = data.crossed.filter(c => {
      for (let i = c.i0; i <= c.i1; i++) {
        const a = alt[i],
          q = data.samples[i];
        if (a == null) continue;
        const lo = (rel(c.a.lower) ? q.center : 0) + (lim(c.a.lower, false) || 0),
          up = lim(c.a.upper, true),
          hi = Number.isFinite(up) ? (rel(c.a.upper) ? q.center : 0) + up : Infinity;
        // traversé : le chemin vertical prévu à 500 ft près dans son emprise (utilisateur, 29 octobre : « la pollution par les CTA »)
        if (a >= lo - 500 && a <= hi + 500) return true;
      }
      return false;
    });
    data.crossed = families(data.crossed);
    if (airways?.length) data.crossed = data.crossed.concat(airwayBlocks(data, points, allMarks, airways, regulated)).sort((a, b) => a
      .i0 - b.i0);
    // MORA des cases traversées (sans relief) : une valeur par échantillon
    if (!terrainOk && mora) {
      const memo = new Map();
      for (const q of data.samples) {
        const k = `${Math.floor(q.lat)}|${Math.floor(q.lon)}`;
        if (!memo.has(k)) memo.set(k, await mora(q.lat, q.lon).catch(() => null));
        q.mora = memo.get(k);
      }
    }
    return data;
  }

  /** Les transitions intermédiaires d'une trajectoire que SiaProfile a calculée seul (SOG-0008 ; celles du devis de Carburant sont ses
   *  repères, pathPlan) : chaque point où le régime change — la fin d'une montée ou
   *  d'une descente (kind 'reach', l'altitude atteinte), le début de la suivante (kind 'leave') — hors TOC et TOD, qui ont les leurs ;
   *  [{ s (m), alt (ft), kind }]. Une seule liste, que la coupe et la carte dessinent du même symbole. */
  function planSteps(samples, plan) {
    const alt = plan.alt,
      total = samples[samples.length - 1].s,
      near = (s, m) => m && Math.abs(s - m.s) < total * .012, // TOC et TOD se lisent à 100 ft du sommet : un peu de marge
      out = [];
    let prev = null; // le régime du tronçon précédent : -1 descente, 0 palier, 1 montée
    for (let i = 1; i < alt.length; i++) {
      if (alt[i] == null || alt[i - 1] == null) {
        prev = null;
        continue;
      }
      const d = alt[i] - alt[i - 1],
        sg = Math.abs(d) < 1 ? 0 : Math.sign(d);
      if (prev !== null && sg !== prev) {
        const s = samples[i - 1].s;
        if (!near(s, plan.toc) && !near(s, plan.tod) && s > total * .005 && s < total * .995) out.push({
          s,
          alt: alt[i - 1],
          kind: sg === 0 || sg === -prev ? 'reach' : 'leave'
        });
      }
      prev = sg;
    }
    return out;
  }
  /** Rang de restriction d'une classe (A 5 … D 2, E 1 ; F et G 0 : un espace de classe F ne recouvre rien) ; les zones R, P, D et
   *  assimilées valent une classe C. */
  const classRank = a => ({
    A: 5,
    B: 4,
    C: 3,
    D: 2,
    E: 1
  })[String(a.cls || '').toUpperCase()] ?? (/^(R|P|D|TSA|TRA|CBA|ZIT)$/i.test(a.type || '') ? 3 : 0);
  /** Les voies que la route suit, en blocs de coupe (SPEC § 8.2, « Airways on the profile ») : chaque tronçon de la route dont les
   *  deux points sont les bouts d'un segment de voie (mêmes identifiants et mêmes positions, dans un sens ou l'autre) est un bloc de
   *  la voie, plancher – plafond du segment ; les tronçons voisins de la même voie aux mêmes limites ne font qu'un. Règle, pas liste :
   *  à chaque abscisse l'espace le plus restrictif gagne — là où un espace de classe plus haute (A à D, zones R, P, D) recouvre la
   *  voie, verticalement, la voie n'est pas dessinée ; un espace de classe F ou G ne la recouvre pas. */
  function airwayBlocks(data, points, marks, airways, regulated) {
    const SA = window.SiaAero,
      near = (p, q) => Math.abs(p.lat - q.lat) < .02 && Math.abs(p.lon - q.lon) < .02,
      idOf = p => String(p?.id ?? p?.name ?? ''),
      legs = [];
    for (let k = 1; k < points.length && k < marks.length; k++) {
      const pa = points[k - 1],
        pb = points[k],
        a = idOf(pa),
        b = idOf(pb);
      if (!a || !b) continue;
      // SOG-0815 : un segment n'a de bloc que si ses DEUX niveaux se lisent (MapsRender.awLevel : vide, 0 ou illisible ne se lit pas) ;
      // un niveau non lu n'est ni la surface ni l'illimité, et le bloc dessinerait une hauteur que la base ne donne pas
      const lv = window.MapsRender.awLevel,
        segs = airways.filter(s => s?.a && s?.b && (s.a.id === a && s.b.id === b && near(s.a, pa) && near(s.b, pb) || s.a.id === b &&
          s.b.id === a && near(s.a, pb) && near(s.b, pa)) && lv(s.lower) != null && lv(s.upper) != null);
      if (!segs.length) continue;
      // des voies superposées sur le même tronçon : la plus étendue en hauteur
      const lo = Math.min(...segs.map(s => Number.isFinite(+s.lower) ? +s.lower : 0)),
        up = Math.max(...segs.map(s => Number.isFinite(+s.upper) ? +s.upper : Infinity)),
        s0 = marks[k - 1].s,
        s1 = marks[k].s,
        i0 = data.samples.findIndex(q => q.s >= s0 - 1),
        i1 = data.samples.length - 1 - [...data.samples].reverse().findIndex(q => q.s <= s1 + 1);
      if (i0 < 0 || i1 < i0) continue;
      const route = String(segs[0].route || '').slice(0, 12);
      if (!route) continue;
      const last = legs.at(-1);
      if (last && last.route === route && last.lo === lo && last.up === up && i0 <= last.i1 + 1) last.i1 = Math.max(last.i1, i1);
      else legs.push({
        route,
        lo,
        up,
        i0,
        i1
      });
    }
    const out = [],
      limHi = (a, i) => {
        const v = SA.limitFt(a.upper, true);
        return Number.isFinite(v) ? (SA.limitRead(a.upper).rel ? data.samples[i].center : 0) + v : Infinity;
      },
      limLo = (a, i) => (SA.limitRead(a.lower).rel ? data.samples[i].center : 0) + (SA.limitFt(a.lower, false) || 0);
    for (const g of legs) {
      let run = null;
      const flush = () => {
        if (run) out.push({
          a: {
            type: 'AWY',
            name: g.route,
            cls: 'E',
            // SOG-0815 : l'écrivain unique du niveau d'une voie (MapsRender.awLimit), celui de la bulle
            lower: window.MapsRender.awLimit(g.lo),
            upper: window.MapsRender.awLimit(g.up),
            airway: true
          },
          i0: run.i0,
          i1: run.i1
        });
        run = null;
      };
      for (let i = g.i0; i <= g.i1; i++) {
        const covered = regulated.some(c => i >= c.i0 && i <= c.i1 && classRank(c.a) > 1 && limLo(c.a, i) < (g.up > 0 ? g.up :
          Infinity) && limHi(c.a, i) > g.lo);
        if (covered) flush();
        else if (run) run.i1 = i;
        else run = {
          i0: i,
          i1: i
        };
      }
      flush();
    }
    return out;
  }

  /** Famille d'un nom d'espace : sans son numéro, sa lettre ou son code de secteur en fin (« DUBLIN CTA 3 » → « DUBLIN CTA »,
   *  « VATA LOWER AIRSPACE A1 » → « VATA LOWER AIRSPACE »). */
  const familyOf = n => String(n || '').toUpperCase().replace(/(\s+(\d+[A-Z]?|[A-Z]\d*))+$/, '').trim();
  /** Secteurs d'une même famille de nom, de même type et de même classe qui se recouvrent sur la coupe : une seule enveloppe,
   *  nommée par la famille, du plancher le plus bas au plafond le plus haut (Dublin : openAIP code les CTA 3 à 6 sans leur trou
   *  intérieur ; donnée de la source, la coupe ne découpe rien) ; les autres tels quels. */
  function families(crossed) {
    const lim = window.SiaAero.limitFt,
      out = [],
      groups = new Map();
    for (const c of crossed) {
      const k = [c.a.type, c.a.cls || '', familyOf(c.a.name)].join('|');
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push(c);
    }
    for (const list of groups.values()) {
      list.sort((x, y) => x.i0 - y.i0);
      let cur = null;
      const flush = () => cur && out.push(cur.n > 1 ? {
        a: {
          ...cur.lo.a,
          name: familyOf(cur.lo.a.name),
          lower: cur.lo.a.lower,
          upper: cur.hi.a.upper,
          family: cur.n
        },
        i0: cur.i0,
        i1: cur.i1
      } : cur.first);
      for (const c of list) {
        if (cur && c.i0 <= cur.i1 + 1) {
          cur.i1 = Math.max(cur.i1, c.i1);
          cur.n++;
          if ((lim(c.a.lower, false) || 0) < (lim(cur.lo.a.lower, false) || 0)) cur.lo = c;
          const u = v => {
            const x = lim(v.a.upper, true);
            return Number.isFinite(x) ? x : Infinity;
          };
          if (u(c) > u(cur.hi)) cur.hi = c;
          continue;
        }
        flush();
        cur = {
          first: c,
          lo: c,
          hi: c,
          i0: c.i0,
          i1: c.i1,
          n: 1
        };
      }
      flush();
    }
    return out.sort((x, y) => x.i0 - y.i0);
  }
  /** Dessin de la coupe (SiaProfile.draw), puis, sans relief, les MORA en marches tiretées ; rend la géométrie. */
  function draw(ctx, data, {
    W,
    H,
    scale = .8,
    window: win = null,
    select = null, // l'espace choisi (surligné)
    reach = 0, // SOG-0694 : l'altitude qu'un palier glissé atteint (l'échelle monte jusque-là)
    levelFt = 0, // SOG-0694 : le niveau de croisière du vol (l'échelle monte jusqu'à lui)
    ceilFt = 0, // SOG-0694 : le plafond de l'aéronef (tracé s'il tombe dans l'échelle)
    ceilText = '', // SOG-0694 : ses mots
    lines = [], // le profil réduit au-dessus du plafond (l'ergonome, 30/12) : [{ ft, text, kind: 'limit' | 'level' }], tracés dans la coupe
    placer = null // le placeur de la passe de la coupe (profile_view.js)
  }) {
    const geo = P().draw(ctx, data, {
      W,
      H,
      scale,
      win: win && Number.isFinite(win.from) && Number.isFinite(win.to) ? {
        s0: win.from * NM,
        s1: win.to * NM
      } : null,
      limitFt: window.SiaAero.limitFt,
      abbrev: true,
      limits: false,
      strictLabels: true,
      select,
      reach,
      levelFt,
      ceilFt,
      ceilText,
      lines,
      maxLabels: 7, // au plus 7 espaces étiquetés par écran ; les autres dans la liste du dessous
      reserveBottom: 18 * scale, // marques NM posées par module.js au bas de la coupe
      placer,
      // SOG-0797 : la couleur de la famille (familyType), un objet une couleur ; la légende ne dit jamais « CTA » pour un espace sans type
      zoneFamily: a => window.MapsRender.familyType(a),
      zoneKey: a => window.MapsRender.familyType(a) !== String(a.type || '') ? '#ctl' : window.MapsRender.shownType(a)
    });
    geo.drawn.terrain = !!data.terrainOk;
    geo.drawn.mora = !data.terrainOk && data.samples.some(q => Number.isFinite(q.mora));
    if (!data.terrainOk && data.samples.some(q => Number.isFinite(q.mora))) {
      const X = s => xOf(geo, s),
        Y = ft => geo.padT + (geo.H - geo.padT - geo.padB) * (1 - (Math.min(Math.max(ft, geo.bottom), geo.top) - geo.bottom) / (geo.top -
          geo
          .bottom));
      ctx.save();
      if (geo.zoomed) { // fenêtre : les marches de MORA sont rognées au cadre
        ctx.beginPath();
        ctx.rect(geo.padL, geo.padT, geo.W - geo.padL - geo.padR, geo.H - geo.padT - geo.padB);
        ctx.clip();
      }
      ctx.strokeStyle = '#8b2d18';
      ctx.lineWidth = 1.5;
      ctx.setLineDash([5, 3]);
      ctx.beginPath();
      let pen = false;
      for (const q of data.samples) {
        if (!Number.isFinite(q.mora)) {
          pen = false;
          continue;
        }
        const x = X(q.s),
          y = Y(q.mora);
        pen ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
        pen = true;
      }
      ctx.stroke();
      ctx.restore();
    }
    return geo;
  }
  /** Abscisse de la distance s (mètres) et distance de l'abscisse x ; la fenêtre dessinée (g.w0 .. g.w1), tout le vol sans elle. */
  const xOf = (g, s) => g.padL + (g.W - g.padL - g.padR) * (s - (g.w0 || 0)) / ((g.w1 ?? g.total) - (g.w0 || 0));
  const sOf = (g, x) => {
    const a = g.w0 || 0,
      b = g.w1 ?? g.total;
    return Math.max(a, Math.min(b, a + (x - g.padL) / (g.W - g.padL - g.padR) * (b - a)));
  };
  /** Échantillon le plus proche de la distance s (mètres). */
  const sampleAt = (data, s) => {
    const n = data.samples.length - 1,
      i = Math.max(0, Math.min(n, Math.round(s / data.total * n)));
    return [i, data.samples[i]];
  };
  const posAt = (data, s) => {
    const [, q] = sampleAt(data, s);
    return {
      lat: q.lat,
      lon: q.lon
    };
  };
  /** Ce qui est sous le curseur à la distance s : position, distance (NM), altitude prévue, relief, MORA, espaces
   *  traversés (nom, type, limites). */
  function at(data, s) {
    const [i, q] = sampleAt(data, s);
    return {
      s: q.s,
      nm: q.s / NM,
      lat: q.lat,
      lon: q.lon,
      alt: data.plan?.alt?.[i] ?? null,
      terrain: data.terrainOk ? q.terrain : null,
      mora: q.mora ?? null,
      zones: data.crossed.filter(c => i >= c.i0 && i <= c.i1).map(c => ({
        type: c.a.type,
        name: c.a.name,
        // SOG-0801 : les limites telles que publiées ; l'écrivain unique (vlimit, par MapsRender.sia) écrit un plafond vide « ? »
        lower: c.a.lower,
        upper: c.a.upper,
        cls: c.a.cls || '',
        act: c.a.act || '',
        info: c.a.info || '',
        a: c.a // l'enregistrement complet : la fiche de l'espace (SOG-0163)
      }))
    };
  }
  /** Place d'un point sur la route : { s (mètres depuis le départ), offNm (écart à la route) } de l'échantillon le plus
   *  proche. */
  function project(data, lat, lon) {
    let best = null,
      d = Infinity;
    const k = Math.cos(lat * Math.PI / 180);
    for (const q of data.samples) {
      const dl = q.lon -
        lon, // modulo 360 : les échantillons sont sur la route déroulée (un point de l'autre côté de la ligne de changement de date)
        e = Math.hypot(q.lat - lat, (dl - 360 * Math.round(dl / 360)) * k);
      if (e < d) {
        d = e;
        best = q.s;
      }
    }
    return {
      s: best,
      offNm: d * 60
    };
  }
  /** Distance (mètres) de l'échantillon le plus proche du point d'écran (x, y), à moins de maxPx ; null sinon. */
  function nearest(data, toC, x, y, maxPx = 32) {
    let best = null,
      d = maxPx;
    for (const q of data.samples) {
      const p = toC(q.lat, q.lon),
        e = Math.hypot(p.x - x, p.y - y);
      if (e < d) {
        d = e;
        best = q.s;
      }
    }
    return best;
  }

  /** La trajectoire verticale de la coupe est-elle ESTIMÉE (SOG-0006) ? Vrai pour toute source autre que le chemin du devis de Carburant ('path') :
   *  les taux de la fiche de l'appareil ('rates') ou les taux standard ('default') ; faux sans trajectoire. L'UNE décision : les étiquettes TOC / TOD
   *  de la carte et de la coupe y mettent « ≈ » (la phrase sous la coupe, elle, ne dit que les taux standard). */
  const planEstimated = prof => !!planNote(prof);
  /** UNE fonction pour les trois états de la trajectoire verticale : calculée par Carburant (rien à dire, pas de « ≈ ») → null ; les taux de la fiche de l'aéronef
   *  → 'rates' ; les taux standard → 'default'. Le « ≈ » et la phrase vont toujours ensemble : l'un et l'autre lisent cette réponse. */
  const planNote = prof => !prof?.plan ? null : prof.planSource === 'rates' ? 'rates' : prof.planSource === 'default' ? 'default' : null;

  window.MapsProfile = {
    planEstimated,
    planNote,
    build,
    draw,
    xOf,
    sOf,
    at,
    posAt,
    nearest,
    project
  };
})();
