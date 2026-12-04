(() => {
  'use strict';
  // V3 maps — profil vertical du vol prévu (modules/maps/SPEC.md § 4 bis) : coupe de la route par SiaProfile (copie du
  // studio, lib/vertical_profile.js : échantillons, relief, espaces traversés, dessin) avec la trajectoire du vol :
  // montée et descente données par Carburant (profile : vario, vitesse, tocNm, todNm), sinon calculées par SiaProfile
  // aux taux reçus ou par défaut ; relief des tuiles Terrarium, ou, sans elles (hors ligne), les MORA des cases traversées.
  // Aucun texte d'interface : codes, niveaux et distances seulement.
  // API : window.MapsProfile = { build(points, { levelFt, profile, path, airspaces, elevation, mora }) → coupe,
  //   draw(ctx, coupe, { W, H, scale, window }) → géométrie, xOf(geo, s), sOf(geo, x), at(coupe, s) → { lat, lon, s, nm, alt,
  //   terrain, mora, zones }, posAt(coupe, s) → { lat, lon }, nearest(coupe, toC, x, y, maxPx) → s | null }.
  // Fenêtre (V3_SPECIFICATION § 7.1 règle 20) : `window` { from, to } en NM depuis le départ ; seule cette portion est dessinée,
  // l'axe vertical se recale sur ce qui y est visible. La géométrie rendue porte la fenêtre (w0, w1 en mètres) : xOf et sOf la
  // lisent, donc le curseur, les marques et la lecture des espaces (at, project, nearest travaillent en distance s et n'en dépendent
  // pas) restent justes sans que l'appelant s'en soucie.
  if (window.MapsProfile) return;
  const NM = 1852;
  const P = () => window.SiaProfile;

  /** Trajectoire de Carburant : montée de l'altitude de départ au niveau sur tocNm, palier, descente sur todNm jusqu'à
   *  l'altitude d'arrivée ; même forme que celle de SiaProfile (alt par échantillon, toc, tod, top, levels). */
  function fuelPlan(samples, total, level, tocNm, todNm) {
    const n = samples.length - 1,
      start = samples[0].center,
      end = samples[n].center,
      toc = Math.min(total, tocNm * NM),
      tod = Math.max(toc, total - todNm * NM),
      alt = samples.map(q => q.s <= toc ? start + (level - start) * (toc ? q.s / toc : 1) : q.s < tod ? level : level - (level - end) * (
        total > tod ? (q.s - tod) / (total - tod) : 1));
    return {
      alt,
      toc: {
        s: toc,
        alt: level
      },
      tod: {
        s: tod,
        alt: level
      },
      top: level,
      levels: [{
        s: (toc + tod) / 2,
        alt: level
      }],
      fuel: true
    };
  }

  /** Trajectoire que Carburant a calculée sous les contraintes des procédures (profile.path [{ nm, ft }], V3_SPECIFICATION
   *  § 10.20) : l'altitude de chaque échantillon est lue sur la polyligne du plan ; TOC / TOD = début et fin du plus haut palier
   *  (TOC : la première fois qu'il est atteint, à 100 ft près), paliers nommés comme ceux de planPath. Même forme que fuelPlan. */
  function pathPlan(samples, total, path) {
    const at = nm => {
      if (nm <= path[0].nm) return path[0].ft;
      for (let k = 1; k < path.length; k++) {
        if (nm <= path[k].nm) {
          const a = path[k - 1],
            b = path[k];
          return b.nm > a.nm ? a.ft + (b.ft - a.ft) * (nm - a.nm) / (b.nm - a.nm) : b.ft;
        }
      }
      return path[path.length - 1].ft;
    };
    const alt = samples.map(q => at(q.s / NM)),
      n = samples.length - 1,
      top = Math.max(...alt),
      start = alt[0],
      eps = 1,
      // le palier de Carburant dérive de quelques pieds (24 980 → 24 970) : TOC et TOD se lisent à 100 ft du sommet, sinon l'un
      // des deux colle à l'autre au bout du palier
      near = 100;
    let iToc = alt.findIndex(v => v >= top - near),
      iTod = alt.length - 1 - [...alt].reverse().findIndex(v => v >= top - near);
    if (iToc < 0) iToc = 0;
    if (iTod < iToc) iTod = iToc;
    const levels = [];
    let run = 0;
    for (let i = 1; i <= n + 1; i++) {
      if (i <= n && Math.abs(alt[i] - alt[i - 1]) < eps) continue;
      if (samples[Math.min(i, n)].s - samples[run].s > total * .02 && alt[run] > start + 100) levels.push({
        s: (samples[run].s + samples[Math.min(i - 1, n)].s) / 2,
        alt: alt[run]
      });
      run = i;
    }
    return {
      alt,
      toc: {
        s: samples[iToc].s,
        alt: alt[iToc]
      },
      tod: {
        s: samples[iTod].s,
        alt: alt[iTod]
      },
      top,
      levels,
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
   *  (niveau de croisière), profile (Carburant), path (profile.path de Carburant : la trajectoire sous les contraintes, quand il
   *  existe), airspaces (déjà choisis), elevation(lat, lon) → mètres (promesse ; rejet : relief inconnu), mora(lat, lon) → ft | null. */
  async function build(points, {
    levelFt = 0,
    profile = null,
    path = null,
    airspaces = [],
    elevation = null,
    mora = null,
    airways = []
  } = {}) {
    // niveaux des points (cheminement d'une mission : lvl, alt) ; sinon le niveau de croisière au départ
    const own = points.some(p => p.lvl || Number.isFinite(p.alt)),
      // SOG-0621 / SOG-0618 : un point dont l'identifiant est un mot de coordonnées (illisible) est nommé par son nom de lieu quand il en a un (le même mot que la carte : render_route.js)
      coordId = /^\d{2}(?:\d{2}(?:\d{2})?)?[NS]\d{3}(?:\d{2}(?:\d{2})?)?[EW]$/i,
      pts = points.map((p, i) => ({
        name: coordId.test(p.id || '') && (p.holdName || p.place) || p.id || p.name || '',
        lat: p.lat,
        lon: p.lon,
        ...(Number.isFinite(p.alt) ? {
          alt: p.alt
        } : {}),
        ...(p.lvl ? {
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
    // trajectoire de Carburant sous les contraintes des procédures (profile.path), sinon son plan à un seul niveau ; pas quand
    // les points portent leurs altitudes (paliers par tronçon)
    const planned = validPath(path, data.total / NM);
    if (planned) data.plan = pathPlan(data.samples, data.total, planned);
    else if (!own && levelFt > 0 && +profile?.tocNm > 0 && +profile?.todNm > 0) data.plan = fuelPlan(data.samples, data.total, levelFt,
      +
      profile
      .tocNm, +profile.todNm);
    if (data.plan) data.plan.steps = planSteps(data.samples, data.plan);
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
    // d'où vient la trajectoire verticale : 'path' (la trajectoire de Carburant sous les contraintes), 'fuel' (son plan à un niveau, TOC et
    // TOD de Carburant), 'rates' (les taux de montée et de descente de la fiche de l'appareil), 'default' (des taux fixes : 1 000 ft/min
    // à 140 kt, 800 ft/min à 160 kt) ; la Carte le dit (SPEC § 8.2) ; null sans trajectoire
    data.planSource = !data.plan ? null : planned ? 'path' : data.plan.fuel ? 'fuel' : ok2(rate(profile?.climbFpm, profile?.climbKt)) &&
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

  /** Les transitions intermédiaires de la trajectoire verticale (SOG-0008) : chaque point où le régime change — la fin d'une montée ou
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
  /** Limite d'une voie (pieds) au format des limites d'espaces : « SFC », « 4500 ft AMSL », « FL065 », « UNL ». */
  const awLimit = (ft, top) => !(ft > 0) ? top ? 'UNL' : 'SFC' : ft >= 66000 ? 'UNL' : ft >= 5000 ? `FL${String(Math.round(ft / 100)).padStart(3, '0')}` :
    `${Math.round(ft)} ft AMSL`;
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
            lower: awLimit(g.lo, false),
            upper: awLimit(g.up, true),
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

  window.MapsProfile = {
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
