// COPIE de shared/carto/aero_symbols.js (V2, studio cartographique), gardée telle quelle pour le module maps de la V3 :
// le service worker du cadre ne garde que frame/ et modules/. Recopier après une correction de l'original, sans l'éditer ici.
(() => {
  'use strict';
  // Symbologie des cartes aéronautiques (légende SIA / IGN au 1 : 500 000) pour le studio
  // cartographique : lecture de l'AIXM 4.5 du SIA (aérodromes, pistes, radionavigation, obstacles)
  // et dessin sur canvas — espaces aériens (classes, hachures R / D / P, RTBA, petite zone),
  // aérodromes, VOR / DME / TACAN / NDB, obstacles. Même code pour le PNG, le SVG et la carte de
  // contrôle. Coordonnées écran fournies par toCanvas(lat, lon) → { x, y } ; `scale` = facteur
  // des tailles (1 = 1600 px de large).

  // ---- lecture de l'AIXM 4.5
  const tag = (b, t) => {
    const m = new RegExp(`<${t}>([^<]*)</${t}>`).exec(b);
    return m ? m[1].trim() : '';
  };
  /** Nombre publié ; null quand la balise manque, est vide ou n'est pas un nombre (jamais 0 par défaut : un terrain sans déclinaison n'est pas un terrain à 0°, SOG-0928). */
  const published = s => s !== '' && Number.isFinite(+s) ? +s : null;
  /** L'année (dateMagVar) et la variation annuelle (valMagVarChg) de la déclinaison d'un terrain, quand le SIA les publie : elles ramènent la valeur à la date du cycle (grille de déclinaison, sia_base.js). */
  const magVarDate = b => {
    const y = published(tag(b, 'dateMagVar')),
      g = published(tag(b, 'valMagVarChg'));
    return {
      ...(y != null ? {
        magVarYear: y
      } : {}),
      ...(g != null ? {
        magVarChg: g
      } : {})
    };
  };

  /** Coordonnée AIXM en degrés-minutes-secondes (« 481530N ») → degrés décimaux. */
  function dms(v) {
    v = String(v || '').trim();
    if (!v) return NaN;
    const h = v.slice(-1).toUpperCase(),
      raw = v.slice(0, -1),
      deg = h === 'E' || h === 'W' ? 3 : 2;
    let x;
    if (raw.split('.')[0].length <= deg) x = +raw;
    else x = +raw.slice(0, deg) + +raw.slice(deg, deg + 2) / 60 + +raw.slice(deg + 2) / 3600;
    return h === 'S' || h === 'W' ? -x : x;
  }
  // Blocs d'un type, sans la référence à l'organisme (son txtName précède celui de l'objet).
  const blocks = (text, t) => text.split(`<${t}>`).slice(1).map(c => c.slice(0, c.indexOf(`</${t}>`)).replace(/<OrgUid[\s\S]*?<\/OrgUid>/,
    ''));
  /** Position { lat, lon } d'un bloc AIXM (geoLat / geoLong). */
  const geo = b => ({
    lat: dms(tag(b, 'geoLat')),
    lon: dms(tag(b, 'geoLong'))
  });
  const HARD = /^(ASPH|CONC|BITUM|BIT|PEM|ASPC|MACADAM|PAVED|CONC\+ASPH|ASPH\+CONC)/i;

  /** Lecture de l'export AIXM du SIA : aérodromes (pistes, fréquences, statut), radionavigation, points, obstacles, espaces aériens (anneaux, planchers, plafonds), sites à survol interdit, parcs. */
  function parseAixm(text) {
    // Pistes : longueur (m), revêtement, orientation (Rdn : relèvement vrai du premier seuil).
    const rwy = new Map(),
      brg = new Map();
    for (const b of blocks(text, 'Rwy')) {
      const ad = /<AhpUid[^>]*>\s*<codeId>([^<]+)/.exec(b)?.[1];
      if (!ad) continue;
      const len = +tag(b, 'valLen') * (/FT/i.test(tag(b, 'uomDimRwy')) ? .3048 : 1),
        comp = tag(b, 'codeComposition');
      const list = rwy.get(ad) || [];
      list.push({
        desig: /<txtDesig>([^<]+)/.exec(b)?.[1] || '',
        len,
        hard: HARD.test(comp),
        water: /WATE/i.test(comp)
      });
      rwy.set(ad, list);
    }
    const rdnBrg = new Map();
    for (const b of blocks(text, 'Rdn')) {
      const ad = /<AhpUid[^>]*>\s*<codeId>([^<]+)/.exec(b)?.[1],
        d = /<RwyUid[^>]*>[\s\S]*?<txtDesig>([^<]+)/.exec(b)?.[1],
        t = +tag(b, 'valTrueBrg');
      if (ad && d && Number.isFinite(t) && !brg.has(ad + '|' + d)) brg.set(ad + '|' + d, t);
      const thr = /<\/RwyUid>\s*<txtDesig>([^<]+)/.exec(b)?.[1];
      if (ad && thr && Number.isFinite(t)) rdnBrg.set(ad + '|' + thr, t);
    }
    const twr = new Set(),
      afis = new Set();
    for (const b of blocks(text, 'Uni')) {
      const ad = /<AhpUid[^>]*>\s*<codeId>([^<]+)/.exec(b)?.[1],
        t = tag(b, 'codeType');
      if (!ad) continue;
      if (t === 'TWR') twr.add(ad);
      else if (t === 'AFIS') afis.add(ad);
    }
    const aerodromes = [];
    for (const b of blocks(text, 'Ahp')) {
      const id = /<AhpUid[^>]*>\s*<codeId>([^<]+)/.exec(b)?.[1] || '',
        name = tag(b, 'txtName'),
        p = geo(b);
      if (!Number.isFinite(p.lat) || /CLOSED|FICTI/i.test(name + tag(b, 'txtDescrRefPt') + tag(b, 'txtRmk'))) continue;
      const runways = (rwy.get(id) || []).sort((a, c) => c.len - a.len),
        main = runways.find(r => r.hard) || runways[0];
      const admin = tag(b, 'txtNameAdmin'),
        type = tag(b, 'codeType');
      aerodromes.push({
        id,
        icao: tag(b, 'codeIcao'),
        name,
        type,
        ...p,
        elev: +tag(b, 'valElev') || 0,
        magVar: published(tag(b, 'valMagVar')),
        ...magVarDate(b),
        state: /MINIST[EÈ]RE DES ARM|DEFENCE|DEFENSE|MILIT/i.test(admin),
        public: type === 'AD' && !!tag(b, 'codeIcao'),
        controlled: twr.has(id),
        afis: afis.has(id),
        hardLen: Math.max(0, ...runways.filter(r => r.hard).map(r => r.len)),
        water: runways.some(r => r.water),
        bearing: main ? brg.get(id + '|' + main.desig) ?? +(main.desig.match(/^(\d{2})/)?.[1] || 0) * 10 : 0
      });
    }
    // Radionavigation : VOR (+ DME associé = VOR-DME ; TACAN co-implanté = VOR-TACAN), DME, TACAN, NDB.
    const navaids = [],
      vorByMid = new Map(),
      dmeChannel = new Map(), // canal de chaque DME (par mid) : celui du DME d'un ILS (SOG-0298)
      ilsDme = new Set([...text.matchAll(/<Ils>[\s\S]*?<DmeUid mid="(\d+)"/g)].map(m => m[1]));
    for (const b of blocks(text, 'Vor')) {
      const mid = /<VorUid mid="(\d+)"/.exec(b)?.[1],
        p = geo(b);
      if (!Number.isFinite(p.lat)) continue;
      const n = {
        kind: 'VOR',
        id: /<VorUid[^>]*>\s*<codeId>([^<]+)/.exec(b)?.[1] || '',
        name: tag(b, 'txtName'),
        freq: tag(b, 'valFreq'),
        ...p
      };
      navaids.push(n);
      if (mid) vorByMid.set(mid, n);
    }
    /** Vrai si deux positions sont voisines (≈ 2 km). */
    const near = (a, c) => Math.abs(a.lat - c.lat) < .02 && Math.abs(a.lon - c.lon) < .03;
    for (const b of blocks(text, 'Dme')) {
      const vor = vorByMid.get(/<VorUid mid="(\d+)"/.exec(b)?.[1]),
        p = geo(b);
      if (!Number.isFinite(p.lat)) continue;
      const dmeMid = /<DmeUid mid="(\d+)"/.exec(b)?.[1];
      if (dmeMid && tag(b, 'codeChannel')) dmeChannel.set(dmeMid, tag(b, 'codeChannel'));
      if (vor) {
        vor.dme = true;
        continue;
      }
      navaids.push({
        kind: 'DME',
        ils: ilsDme.has(/<DmeUid mid="(\d+)"/.exec(b)?.[1]),
        id: /<DmeUid[^>]*>\s*<codeId>([^<]+)/.exec(b)?.[1] || '',
        name: tag(b, 'txtName'),
        freq: tag(b, 'valGhostFreq'),
        channel: tag(b, 'codeChannel'),
        ...p
      });
    }
    for (const b of blocks(text, 'Tcn')) {
      const id = /<TcnUid[^>]*>\s*<codeId>([^<]+)/.exec(b)?.[1] || '',
        p = geo(b);
      if (!Number.isFinite(p.lat)) continue;
      const vor = navaids.find(n => n.kind === 'VOR' && n.id === id && near(n, p));
      if (vor) {
        vor.tacan = true;
        vor.channel = tag(b, 'codeChannel');
        continue;
      }
      navaids.push({
        kind: 'TACAN',
        id,
        name: tag(b, 'txtName'),
        channel: tag(b, 'codeChannel'),
        ...p
      });
    }
    for (const b of blocks(text, 'Ndb')) {
      const p = geo(b);
      if (!Number.isFinite(p.lat)) continue;
      navaids.push({
        kind: 'NDB',
        id: /<NdbUid[^>]*>\s*<codeId>([^<]+)/.exec(b)?.[1] || '',
        name: tag(b, 'txtName'),
        freq: tag(b, 'valFreq'),
        ...p
      });
    }
    for (const b of blocks(text, 'Ils')) {
      const ilz = /<Ilz>([\s\S]*?)<\/Ilz>/.exec(b)?.[1];
      if (!ilz) continue;
      const p = geo(ilz);
      if (!Number.isFinite(p.lat)) continue;
      const ad = /<AhpUid[^>]*>\s*<codeId>([^<]+)/.exec(b)?.[1] || '',
        thr = /<\/RwyUid>\s*<txtDesig>([^<]+)/.exec(b)?.[1] || '',
        cat = tag(b, 'codeCat'),
        gs = /<Igp>\s*<valFreq>([^<]+)/.exec(b)?.[1].trim(),
        dmeOf = /<DmeUid mid="(\d+)"[^>]*>\s*<codeId>([^<]+)/.exec(b),
        dmeCh = dmeOf && dmeChannel.get(dmeOf[1]);
      navaids.push({
        kind: 'ILS',
        id: tag(ilz, 'codeId'),
        name: `${ad} ${thr}`.trim(),
        freq: tag(ilz, 'valFreq'),
        ad,
        rwy: thr,
        bearing: rdnBrg.get(ad + '|' + thr),
        dme: /<DmeUid/.test(b),
        // ce que l'AIXM porte en plus (SOG-0298) : catégorie, fréquence du plan de descente, indicatif et canal du DME associé ; absents quand l'AIXM ne les donne pas
        ...(cat ? {
          cat
        } : {}),
        ...(gs ? {
          gs
        } : {}),
        ...(dmeOf ? {
          dmeId: dmeOf[2].trim()
        } : {}),
        ...(dmeCh ? {
          dmeChannel: dmeCh
        } : {}),
        ...p
      });
    }
    // Obstacles : altitude du sommet (AMSL) et hauteur (AGL) en ft, balisage, groupe, nature.
    const obstacles = [];
    for (const b of blocks(text, 'Obs')) {
      const p = geo(b),
        k = /^M$/i.test(tag(b, 'uomDistVer')) ? 3.28084 : 1;
      if (!Number.isFinite(p.lat)) continue;
      obstacles.push({
        ...p,
        elev: Math.round(+tag(b, 'valElev') * k) || 0,
        hgt: Math.round(+tag(b, 'valHgt') * k) || 0,
        lit: tag(b, 'codeLgt') === 'Y',
        group: tag(b, 'codeGroup') === 'Y',
        wind: /olienne/i.test(tag(b, 'txtDescrType'))
      });
    }
    // Points désignés (Dpn : points RNAV, points de report) : pour les cheminements.
    const points = [];
    for (const b of blocks(text, 'Dpn')) {
      const p = geo(b);
      if (Number.isFinite(p.lat)) points.push({
        id: /<DpnUid[^>]*>\s*<codeId>([^<]+)/.exec(b)?.[1] || '',
        type: tag(b, 'codeType'),
        ...p
      });
    }
    // Voies aériennes (Rsg : segments de route ATS) : extrémités (point RNAV ou balise), niveaux ; pour le calcul
    // des routes (shared/mission_routing.js). Niveau en ft : FL × 100, sinon valeur (ft ou m).
    const airways = [];
    const lvl = (b, w) => {
      const v = +tag(b, `valDistVer${w}`),
        u = tag(b, `uomDistVer${w}`).toUpperCase();
      return !Number.isFinite(v) || !tag(b, `valDistVer${w}`) ? null : u === 'FL' ? v * 100 : u === 'M' ? Math.round(v * 3.28084) : v;
    };
    for (const b of blocks(text, 'Rsg')) {
      const route = /<RteUid[^>]*>\s*<txtDesig>([^<]+)/.exec(b)?.[1] || '',
        end = w => {
          const m = new RegExp(`<(\\w+)Uid${w}[^>]*>([\\s\\S]*?)</\\1Uid${w}>`).exec(b);
          return m ? {
            id: tag(m[2], 'codeId'),
            ...geo(m[2])
          } : null;
        },
        a = end('Sta'),
        z = end('End');
      if (!a || !z || !Number.isFinite(a.lat) || !Number.isFinite(z.lat)) continue;
      airways.push({
        route,
        a,
        b: z,
        lower: lvl(b, 'Lower'),
        upper: lvl(b, 'Upper'),
        nm: +tag(b, 'valLen') || null
      });
    }
    return {
      aerodromes,
      navaids,
      obstacles,
      points,
      airways
    };
  }

  // ---- limites verticales (numériques, ft) et libellés « carte »
  /** Lecture unique d'une limite verticale du SIA (« 800 ASFC », « 1500 ft AMSL », « FL 065 », « 2500 M », « SFC », « UNL »,
   *  sans ou avec espaces, en minuscules) : { ft, rel, unl, ok }. `ft` : valeur en pieds, telle qu'écrite (le nombre seul,
   *  sans le relief) ; `rel` : comptée depuis le sol (ASFC, AGL, SFC, GND, et jamais avec AMSL / MSL) ; `unl` : sans limite
   *  (UNL, ou 66 000 ft et plus comme les voies) ; `ok` : faux si le texte est vide ou illisible (alors `ft` vaut 0 pour un
   *  plancher et l'infini pour un plafond : un filtre garde l'espace, mais un dessin doit le marquer « ? » et ne pas le
   *  prendre pour UNL). Le nombre se lit avant le mot : « ASFC » contient « SFC », ce n'est pas le sol (0 ft). */
  function limitRead(text, top) {
    const t = String(text == null ? '' : text).toUpperCase().trim(),
      bad = {
        ft: top ? Infinity : 0,
        rel: false,
        unl: false,
        ok: false
      };
    if (!t) return bad;
    if (/UNL/.test(t)) return {
      ft: Infinity,
      rel: false,
      unl: true,
      ok: true
    };
    const m = /(FL)?\s*(\d+(?:[.,]\d+)?)/.exec(t);
    if (!m) return /\b(SFC|GND|GROUND|SOL)\b/.test(t) ? {
      ft: 0,
      rel: true,
      unl: false,
      ok: true
    } : bad;
    const n = +m[2].replace(',', '.'),
      ft = m[1] ? n * 100 : /\d\s*M\b/.test(t) ? n * 3.28084 : n,
      rel = !m[1] && /ASFC|AGL|AAL|GND|\bSFC\b/.test(t) && !/AMSL|\bMSL\b/.test(t);
    return {
      ft,
      rel,
      unl: ft >= 66000,
      ok: true
    };
  }
  /** Limite verticale en pieds (nombre seul : le relief d'une limite ASFC n'est pas ajouté, voir limitRead). */
  function limitFt(text, top) {
    const r = limitRead(text, top);
    return r.unl ? Infinity : r.ft;
  }
  /** Règle d'affichage du 25 octobre 2026 (utilisateur : « La règle, pour simplifier l'affichage, c'est « pas d'espace de la
   *  surface au plafond ». Ne pas afficher les SIV, FIR, dans le profil vertical ») : vrai pour un espace qui n'a pas à être dessiné
   *  en coupe ni listé « sur ce point » — les types SIV, FIR, UIR et CTL (secteurs de contrôle, sans limites publiées), et tout
   *  espace qui va de la surface au plafond (plancher SFC / GND ou illisible, plafond UNL, illisible ou vide : ce qui reviendrait à
   *  cela). Une seule fonction pour la coupe (profile.js) et la liste (render.js, airspacesAt). La carte ne s'en sert pas.
   *  SOG-0801 (l'ergonome, 4 décembre 2026 : une information de sécurité que la coupe taisait) : un espace de la famille de la
   *  couche « Zones D / R / P » n'est jamais écarté pour ses limites — une R de SFC à UNL ou aux limites illisibles est sur la coupe
   *  et sur une ligne numérotée de la liste ; les types sont ceux de LAYER_GROUPS.asDrp, définis ICI (plus bas) pour que toute coupe
   *  qui appelle cette fonction les trouve, la Carte comme la coupe intégrée (lib/profile_embed.js, sans layers.js). */
  const FLAT_TYPES = new Set(['SIV', 'FIR', 'UIR', 'CTL']);
  /** Familles d'espaces des couches de la Carte (SPEC § 6.7) ; « autres » : tout type hors de ces trois listes. Définies ici, dans le
   *  script que charge toute coupe (SOG-0801) : la règle « de la surface au plafond » les lit sans dépendre de la page ; layers.js, les
   *  couches de la Carte, les lit de SiaAero.LAYER_GROUPS — une seule définition. */
  const LAYER_GROUPS = Object.freeze({
    asTma: Object.freeze(['TMA', 'CTR', 'CTA', 'TMZ', 'RMZ', 'RMZ-TMZ']),
    asDrp: Object.freeze(['R', 'D', 'P', 'TRA', 'TSA', 'CBA', 'PJE', 'TRVL', 'TRPVL', 'ZIT']),
    asFir: Object.freeze(['FIR', 'UIR', 'UTA', 'LTA', 'OCA', 'FRA'])
  });
  /** Le type écrit d'un espace : son code, sauf un code inconnu (« OTHER » : un espace publié sans genre, openAIP type 0, le
   *  lecteur geojson 36) qui ne s'écrit pas (l'ergonome, 03/12). Défini ici, dans le script que charge toute coupe (SOG-0813, comme
   *  LAYER_GROUPS pour SOG-0801) : la fiche, la liste, la bulle, l'étiquette de la carte ET celle de la coupe le lisent ; MapsRender
   *  (render_airspace.js) le rend tel quel. */
  const shownType = a => {
    const t = String(a?.type || '');
    return t.toUpperCase() === 'OTHER' ? '' : t;
  };
  /** Le nom écrit d'un espace : « TMA LYON », « TMA BARCELONA AREA 1 » — le type une fois, même quand le nom le porte déjà (bases
   *  étrangères) ; le seul écrivain du nom d'un espace (bulles, étiquette, fiche, liste du point, titre d'un bloc de la pile, « Aussi
   *  ici » : SOG-0794 ; étiquette de la coupe : SOG-0813). Une voie ne passe pas par lui : elle garde son nom (jamais « AWY »). */
  const typed = a => {
    const t = shownType(a),
      n = String(a.name || '');
    return t && !n.toUpperCase().startsWith(`${t.toUpperCase()} `) ? [t, n].filter(Boolean).join(' ') : n || t;
  };

  function surfaceToCeiling(a) {
    const t = String(a?.type || '').toUpperCase();
    if (FLAT_TYPES.has(t)) return true;
    if (LAYER_GROUPS.asDrp.includes(t)) return false;
    const lo = limitRead(a?.lower, false),
      up = limitRead(a?.upper, true);
    return (!lo.ok || lo.ft <= 0) && (!up.ok || up.unl);
  }
  /** Limite verticale au format carte (FL 065, 1500 ft AMSL…). */
  const chartLimit = t => String(t || '').replace(/^FL\s*(\d+)$/, (_, n) => 'FL ' + n.padStart(3, '0')).replace(/ ft /, ' ').replace(
    / m /, ' m ');

  // ---- placement des libellés : un rectangle n'est posé que s'il ne recouvre aucun autre
  // Grille de cases de 64 px : un rectangle n'est comparé qu'à ceux des cases qu'il touche (des milliers
  // de villes restent rapides) ; les très grands rectangles sont tenus à part.
  function placer(cell = 64) {
    const grid = new Map(),
      big = [],
      /** Vrai si deux rectangles se chevauchent. */
      hit = (r, q) => r.x0 < q.x1 && r.x1 > q.x0 && r.y0 < q.y1 && r.y1 > q.y0;
    /** Cellules de la grille couvertes par un rectangle. */
    const span = r => [Math.floor(r.x0 / cell), Math.floor(r.x1 / cell), Math.floor(r.y0 / cell), Math.floor(r.y1 / cell)];
    /** Vrai pour un rectangle trop grand pour la grille (liste à part). */
    const large = ([i0, i1, j0, j1]) => (i1 - i0 + 1) * (j1 - j0 + 1) > 256;
    return {
      /** Vrai si le rectangle r ne chevauche aucun élément déjà placé. */
      free(r) {
        if (big.some(q => hit(r, q))) return false;
        const sp = span(r),
          [i0, i1, j0, j1] = sp;
        if (large(sp)) {
          for (const l of grid.values())
            if (l.some(q => hit(r, q))) return false;
          return true;
        }
        for (let i = i0; i <= i1; i++)
          for (let j = j0; j <= j1; j++) {
            const l = grid.get(i + ',' + j);
            if (l && l.some(q => hit(r, q))) return false;
          }
        return true;
      },
      /** Réserve le rectangle r dans la grille de placement. */
      add(r) {
        const sp = span(r),
          [i0, i1, j0, j1] = sp;
        if (large(sp)) big.push(r);
        else
          for (let i = i0; i <= i1; i++)
            for (let j = j0; j <= j1; j++) {
              const k = i + ',' + j;
              if (!grid.has(k)) grid.set(k, []);
              grid.get(k).push(r);
            }
        return true;
      },
      /** Réserve r s'il est libre ; vrai si réservé. */
      take(r) {
        return this.free(r) ? this.add(r) : false;
      }
    };
  }
  let place = null; // placeur de l'image en cours (drawPoints)
  let symbolsNow = []; // the beacon symbols of the last drawPoints, as drawn (beaconSymbols)
  /** Une demande d'étiquette (refonte R-M2 de la Carte, modules/maps/SPEC.md § 3) : { layer, rank, key, anchor, boxes: [rect, …],
   *  paint(rect), force, around } — boxes : les places candidates dans l'ordre de glissement de la couche (around : des places de
   *  repli que la Carte n'essaie que pour ne pas couvrir le trait de la route, render.js) ; la première libre est prise et
   *  l'étiquette peinte là ; sans place : force 'paint' la peint à la première sans la réserver, 'reserve' la réserve et la peint
   *  quand même, sinon elle se tait. Sans placeur (pl null) : peinte à la première place. Rend la place, ou null. Dans la passe
   *  unique (pass), le placeur répond lui-même (pl.ask) : au premier tour il note la demande, au second il rend sa décision. */
  function ask(pl, req) {
    if (pl?.ask) return pl.ask(req);
    const boxes = (req.boxes || []).filter(Boolean);
    if (!boxes.length) return null;
    if (!pl) {
      req.paint?.(boxes[0]);
      return boxes[0];
    }
    for (const r of boxes)
      if (pl.take(r)) {
        req.paint?.(r);
        return r;
      }
    if (!req.force) return null;
    if (req.force === 'reserve') pl.add(boxes[0]);
    req.paint?.(boxes[0]);
    return boxes[0];
  }

  // ---- la passe unique (refonte R-M2, lot c ; modules/maps/SPEC.md § 3) : le dessin est joué deux fois. Le premier tour, sur un
  // contexte muet (rien n'est peint, les mesures de texte sont vraies), recense les demandes ; elles sont placées dans l'ordre de la
  // liste fermée de l'appelant (rankOf), une seule boîte par clé ; le second tour peint, chaque demande retrouvant sa décision.
  const MUTE = new WeakMap(),
    STUB = Object.freeze({
      addColorStop() {},
      setTransform() {}
    });
  let MEASURE = null,
    measured = ''; // la police posée sur MEASURE (partagé par tous les contextes muets)
  /** Contexte muet du premier tour, un par canevas (les motifs mis en cache par contexte le restent) : toute méthode de dessin ne
   *  fait rien, measureText mesure vraiment. */
  function muted(real) {
    const cv = real?.canvas || null,
      had = cv && MUTE.get(cv);
    if (had) return had;
    MEASURE ||= document.createElement('canvas').getContext('2d');
    const m = {
      canvas: cv,
      font: '10px sans-serif',
      measureText(t) {
        if (measured !== this.font) MEASURE.font = measured = this.font;
        return MEASURE.measureText(t);
      },
      createPattern: () => STUB,
      createLinearGradient: () => STUB,
      createRadialGradient: () => STUB,
      createConicGradient: () => STUB,
      getLineDash: () => []
    };
    const proto = window.CanvasRenderingContext2D?.prototype || {};
    for (const k of Object.getOwnPropertyNames(proto))
      if (!(k in m) && typeof Object.getOwnPropertyDescriptor(proto, k).value === 'function') m[k] = () => {};
    if (cv) MUTE.set(cv, m);
    return m;
  }
  /** Joue run(ctx, pl, first) deux fois (first : vrai au tour muet) et rend ce que rend le second tour. rankOf(rank) : la place
   *  d'un rang dans la liste fermée (plus petit d'abord) ; une réservation directe pl.add(r, rank), un symbole, prend la place de
   *  son rang, avant tout sans rang. Une clé (req.key, non vide) n'a qu'une boîte : celle de la demande du meilleur rang, les autres
   *  se taisent ; une demande dont le parent (req.parent, une clé) s'est tu se tait aussi. Au second tour, une demande retrouve sa décision par couche, clé et rang d'apparition ; une demande que le premier tour
   *  n'a pas vue (son code a pris un autre chemin) prend une place encore libre, sans rien déplacer. */
  function pass(ctx, run, rankOf) {
    // the runway bands drawn at this image (pl.band({ hits(rect) }), the screen's test, paint_aids.js reserveBands): a request marked `offBands` (the labels of the
    // tracks, the boxes of the beacons) never takes a place that one touches — the ergonomist, 21 Dec 2026: « un texte ne couvre jamais une bande »; the names of
    // the aerodromes and the runway numbers are not concerned (their anchor is on the runway)
    // the ergonomist, 21 Dec 2026 (the DME TG and TBN of LFBO silent at 13.5, their only corner on a band): a request whose own corner touches a band tries the
    // other corners it keeps for the route (`around`) before its places along an ILS axis — one mechanism, two reasons to leave the corner; none free, silent
    const bands = [],
      onBand = r => bands.some(b => b.hits(r)),
      off = (req, boxes) => {
        if (!req.offBands || !bands.length) return boxes;
        const lead = boxes.filter(r => !r.beyond),
          more = lead[0] && onBand(lead[0]) ? (req.around || []).filter(Boolean) : [];
        return [...lead, ...more, ...boxes.filter(r => r.beyond)].filter(r => !onBand(r));
      };
    // the places the screen keeps for its floating buttons (keepOut, draw.js: pl.add(r, 'keepOut'), K2116): no label ever lands there, a forced one neither — it takes
    // another place (its corners kept for the route included), free first, else one at least clear of every button; none, it is silent (the relay, 23 Dec 2026, K2699:
    // the name of LFXD, an end of the route, painted under the « i » of the attribution)
    const hard = [],
      underBtn = r => hard.some(h => r.x0 < h.x1 && r.x1 > h.x0 && r.y0 < h.y1 && r.y1 > h.y0),
      forced = (req, boxes) => {
        const all = [...boxes, ...(req.around || []).filter(Boolean)].filter(r => !underBtn(r));
        return all.find(r => pl.take(r)) || all[0] || null;
      };
    const seen = [],
      id = (counts, req) => {
        const k = `${req.layer || ''}|${req.key || ''}`,
          n = counts.get(k) || 0;
        counts.set(k, n + 1);
        return `${k}#${n}`;
      },
      c1 = new Map();
    run(muted(ctx), {
      ask(req) {
        const boxes = (req.boxes || []).filter(Boolean);
        if (!boxes.length) return null;
        seen.push({
          req,
          boxes,
          id: id(c1, req),
          at: seen.length
        });
        return boxes[0];
      },
      add(r, rank) {
        seen.push({
          fixed: r,
          rank,
          at: seen.length
        });
        return true;
      },
      band(b) {
        if (typeof b?.hits === 'function') bands.push(b);
        return true;
      },
      free: () => true,
      take: () => true
    }, true);
    const pl = placer(),
      rk = s => s.fixed ? s.rank ? rankOf(s.rank) ?? -Infinity : -Infinity : rankOf(s.req.rank) ?? Infinity,
      won = new Map(), // clé → place de la demande retenue (null : elle s'est tue)
      done = new Map(); // identifiant de la demande → place prise, ou null
    for (const s of seen.sort((a, b) => rk(a) - rk(b) || a.at - b.at)) {
      if (s.fixed) {
        pl.add(s.fixed);
        if (s.rank === 'keepOut') hard.push(s.fixed);
        continue;
      }
      const {
        req,
        boxes
      } = s;
      let got = null;
      if (!(req.key && won.has(req.key)) && !(req.parent && !won.get(req.parent))) {
        got = off(req, boxes).find(r => pl.take(r)) || null;
        if (!got && req.force) {
          got = forced(req, boxes);
          if (got && req.force === 'reserve') pl.add(got);
        }
      }
      if (req.key && !won.has(req.key)) won.set(req.key, got);
      done.set(s.id, got);
    }
    const c2 = new Map(),
      same = (a, b) => Math.abs(a.x0 - b.x0) < .01 && Math.abs(a.y0 - b.y0) < .01 && Math.abs(a.x1 - b.x1) < .01 && Math.abs(a.y1 -
        b.y1) < .01;
    return run(ctx, {
      ask(req) {
        const boxes = (req.boxes || []).filter(Boolean);
        if (!boxes.length) return null;
        const k = id(c2, req);
        let got;
        if (done.has(k)) {
          const d = done.get(k);
          // the place decided may be a corner kept for the route (off: a band on the own corner): looked for there too
          got = d && ([...boxes, ...(req.around || []).filter(Boolean)].find(r => same(r, d)) || boxes.find(r => pl.take(r)));
        } else got = off(req, boxes).find(r => pl.take(r)) || (req.force ? forced(req, boxes) : null);
        if (!got) return null;
        req.paint?.(got);
        return got;
      },
      add: () => true,
      band: () => true,
      free: r => pl.free(r),
      take: r => pl.take(r)
    }, false);
  }

  // ---- dessin
  const C = {
    red: '#d6173f',
    redPale: '#f6c7d1',
    blue: '#1d4a9e',
    bluePale: '#c9d6ef',
    bandBCD: 'rgba(78,112,196,.55)',
    bandE: 'rgba(158,195,238,.75)',
    lineE: '#5b86c8'
  };
  const patterns = new WeakMap();
  /** Les carreaux de hachures, un par type pour toute la page : le contexte de dessin est refait à chaque image (MapsRender.themed),
   *  seul le motif en dépend (SOG-0067 : un canvas jeté à chaque dessin). */
  const tiles = {};

  /** Motif de hachures d'un type d'espace (zone réglementée, dangereuse, interdite…), mis en cache par contexte. */
  function hatch(ctx, kind) {
    let m = patterns.get(ctx);
    if (!m) patterns.set(ctx, m = {});
    if (m[kind]) return m[kind];
    if (tiles[kind]) return m[kind] = ctx.createPattern(tiles[kind], 'repeat');
    const c = tiles[kind] = document.createElement('canvas'),
      n = kind === 'rtba' ? 10 : 7;
    c.width = c.height = n;
    const g = c.getContext('2d');
    if (kind === 'rtba') {
      g.fillStyle = C.red;
      g.fillRect(0, 0, n, n);
      g.strokeStyle = 'rgba(255,255,255,.75)';
      g.lineWidth = 2;
    } else {
      g.strokeStyle = C.red;
      g.lineWidth = 1.4;
    }
    g.beginPath();
    g.moveTo(-1, n + 1);
    g.lineTo(n + 1, -1);
    g.moveTo(-1, 1);
    g.lineTo(1, -1);
    g.moveTo(n - 1, n + 1);
    g.lineTo(n + 1, n - 1);
    if (kind === 'cross') {
      g.moveTo(-1, -1);
      g.lineTo(n + 1, n + 1);
    }
    g.stroke();
    return m[kind] = ctx.createPattern(c, 'repeat');
  }
  /** Trace un anneau (lat, lon) dans le contexte, projection toC. Un sommet à moins de 0,6 px du dernier tracé est sauté (à petit
   *  zoom un contour de milliers de sommets tient en quelques centaines de points : le trait est le même, le canevas en a moins à
   *  faire) ; le dernier sommet est toujours tracé. */
  const ringPath = (ctx, ring, toC) => {
    let lx = NaN,
      ly = NaN;
    const last = ring.length - 1;
    ring.forEach(([lat, lon], i) => {
      const p = toC(lat, lon);
      if (i && i < last && Math.abs(p.x - lx) < .6 && Math.abs(p.y - ly) < .6) return;
      i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y);
      lx = p.x;
      ly = p.y;
    });
    ctx.closePath();
  };
  /** Anneau principal (le plus grand) d'un espace aérien. */
  const bigRing = a => a.rings.reduce((best, r) => r.length > best.length ? r : best, []);

  /** Emprise géographique d'un anneau, calculée une fois (les anneaux d'une base lue ne changent pas). */
  const GEO = new WeakMap();
  const geoBox = ring => {
    let g = GEO.get(ring);
    if (!g) {
      g = {
        s: Infinity,
        w: Infinity,
        n: -Infinity,
        e: -Infinity
      };
      for (const [lat, lon] of ring) {
        if (lat < g.s) g.s = lat;
        if (lat > g.n) g.n = lat;
        if (lon < g.w) g.w = lon;
        if (lon > g.e) g.e = lon;
      }
      GEO.set(ring, g);
    }
    return g;
  };
  /** Rectangle écran englobant un anneau : les deux coins de son emprise géographique (Mercator : x croît avec la longitude, y décroît
   *  avec la latitude) tant que la projection les prend à la même copie du monde (toC ramène chaque longitude vers le centre de la
   *  vue : un anneau à cheval sur la limite des copies, ou de plus de 180°, se mesure sommet par sommet). */
  function screenBox(ring, toC) {
    const g = geoBox(ring);
    if (g.n >= g.s && g.e - g.w < 180) {
      const a = toC(g.n, g.w),
        b = toC(g.s, g.e),
        k = toC(0, 1).x - toC(0, 0).x,
        dx = k * (g.e - g.w);
      if (Math.abs(b.x - a.x - dx) <= 1e-6 * Math.max(1, Math.abs(dx)) + 1e-6 && b.y >= a.y) return {
        x0: a.x,
        y0: a.y,
        x1: b.x,
        y1: b.y,
        w: b.x - a.x,
        h: b.y - a.y
      };
    }
    let x0 = Infinity,
      y0 = Infinity,
      x1 = -Infinity,
      y1 = -Infinity;
    for (const [lat, lon] of ring) {
      const p = toC(lat, lon);
      x0 = Math.min(x0, p.x);
      y0 = Math.min(y0, p.y);
      x1 = Math.max(x1, p.x);
      y1 = Math.max(y1, p.y);
    }
    return {
      x0,
      y0,
      x1,
      y1,
      w: x1 - x0,
      h: y1 - y0
    };
  }

  // Espaces aériens au formalisme de la carte : bande intérieure (clip + trait double largeur).
  function drawAirspaces(ctx, zones, toC, {
    W,
    H,
    scale = 1,
    font = 10,
    labels = true,
    shapes = true,
    limits = true,
    smallCross = true,
    smallPx = 14,
    placer: pl = null,
    alpha = .6,
    abbrev = false
  } = {}) {
    abbrevNames = abbrev;
    const band = Math.max(2.5, 4.5 * scale),
      todo = [];
    const order = {
        E: 0,
        D: 1,
        C: 1,
        B: 1,
        A: 2
      },
      isRdp = a => a.type === 'R' || a.type === 'D' || a.type === 'P' || a.type === 'W' || a.type ===
      'A'; // W, A : zones d'alerte et d'avertissement (autres pays)
    const sorted = [...zones].sort((a, c) => (isRdp(a) ? 3 : order[a.cls] ?? 1) - (isRdp(c) ? 3 : order[c.cls] ?? 1));
    for (const a of sorted) {
      const ring = bigRing(a);
      if (!ring.length) continue;
      const box = screenBox(ring, toC);
      if (box.x1 < 0 || box.y1 < 0 || box.x0 > W || box.y0 > H) continue;
      const restricted = isRdp(a);
      if (smallCross && restricted && Math.max(box.w, box.h) < smallPx * scale) { // zone de faible superficie : croix rouge
        const x = (box.x0 + box.x1) / 2,
          y = (box.y0 + box.y1) / 2,
          s = 6 * scale;
        if (shapes) {
          ctx.save();
          ctx.strokeStyle = C.red;
          ctx.lineWidth = Math.max(1.5, 2.2 * scale);
          ctx.beginPath();
          ctx.moveTo(x - s, y);
          ctx.lineTo(x + s, y);
          ctx.moveTo(x, y - s);
          ctx.lineTo(x, y + s);
          ctx.stroke();
          ctx.restore();
        }
        if (labels) todo.push({
          a,
          box,
          spots: [{
            x: x + s + 2,
            y,
            align: 'left'
          }]
        });
        continue;
      }
      if (shapes)
        for (const r of a.rings) {
          ctx.save();
          ctx.beginPath();
          ringPath(ctx, r, toC);
          ctx.clip();
          let stroke, line, lineW = Math.max(1, 1.4 * scale);
          if (a.azba) {
            stroke = hatch(ctx, 'rtba');
            line = C.red;
          } else if (a.type === 'P') {
            stroke = hatch(ctx, 'cross');
            line = C.red;
          } else if (restricted) {
            stroke = hatch(ctx, 'diag');
            line = C.red;
          } else if (a.cls === 'A') {
            stroke = 'rgba(214,23,63,.8)';
            line = C.red;
          } else if (/^(RMZ|TMZ|RMZ-TMZ)$/.test(a.type)) {
            stroke = 'rgba(40,40,40,.18)';
            line = '#222';
          } else if (/^(TRA|TSA|MOA|MTR)$/.test(a.type)) { // TSA, MOA, routes MTR : zones militaires activables (autres pays)
            stroke = 'rgba(214,23,63,.25)';
            line = C.red;
          } else if (a.cls === 'E' || a.cls === 'G' || a.type === 'SIV') {
            stroke = C.bandE;
            line = C.lineE;
            lineW = Math.max(1, scale);
          } else {
            stroke = C.bandBCD;
            line = C.blue;
            lineW = Math.max(1.4, 2 * scale);
          }
          ctx.beginPath();
          ringPath(ctx, r, toC);
          ctx.lineWidth = band * 2;
          ctx.strokeStyle = stroke;
          ctx.globalAlpha = alpha;
          ctx.stroke();
          ctx.restore();
          ctx.save();
          ctx.beginPath();
          ringPath(ctx, r, toC);
          ctx.lineWidth = lineW;
          ctx.strokeStyle = line;
          if (/^(RMZ|TMZ|RMZ-TMZ|TRA|TSA|MOA|MTR)$/.test(a.type)) ctx.setLineDash([6 * scale, 3 * scale, 1.5 * scale, 3 * scale]);
          ctx.stroke();
          ctx.restore();
        }
      if (labels) todo.push({
        a,
        box,
        ring
      });
    }
    if (!labels) return;
    const pl2 = pl || placer(),
      cx = b => (b.x0 + b.x1) / 2,
      cy = b => (b.y0 + b.y1) / 2;
    todo.sort((a, b) => b.box.w * b.box.h - a.box.w * a.box.h); // plus la zone est grande, plus son libellé est prioritaire
    for (const t of todo) {
      const size = labelSize(ctx, t.a, font, limits);
      // Candidats : centre de l'emprise, puis le long du contour, un peu vers l'intérieur.
      const spots = t.spots || [{
        x: cx(t.box),
        y: cy(t.box)
      }, ...(t.ring || []).filter((_, k, all) => k % Math.max(1, Math.floor(all.length / 16)) === 0).map(([lat, lon]) => {
        const q = toC(lat, lon);
        return {
          x: q.x + (cx(t.box) - q.x) * .22,
          y: q.y + (cy(t.box) - q.y) * .22
        };
      })];
      ask(pl2, {
        layer: 'zoneLabels',
        rank: 'zone',
        // un espace par type, clé, nom et limites (la clé du SIA seule n'identifie pas un espace : LF600 est un SUR et un PRN)
        key: `zone:${t.a.type}|${t.a.key || ''}|${t.a.name || ''}|${t.a.lower || ''}|${t.a.upper || ''}`,
        anchor: spots[0],
        boxes: spots.map(sp => {
          const x0 = sp.align === 'left' ? sp.x - size.left : sp.x - size.w / 2 - size.left / 2;
          return {
            x0: x0 - 3,
            y0: sp.y - size.h / 2 - 2,
            x1: x0 + size.w + size.left + 3,
            y1: sp.y + size.h / 2 + 2,
            sy: sp.y
          };
        }).filter(r => r.x0 >= 0 && r.y0 >= 0 && r.x1 <= W && r.y1 <= H),
        paint: r => zoneLabel(ctx, t.a, r.x0 + 3 + size.left, r.sy, font, 'left', limits)
      });
    }
  }

  /** Taille de l'étiquette d'un espace (titre, limites verticales) dans une police donnée. */
  function labelSize(ctx, a, font, limits = true) {
    const red = a.type === 'R' || a.type === 'D' || a.type === 'P',
      up = limits ? chartLimit(a.upper) : '',
      low = limits ? chartLimit(a.lower) : '';
    ctx.save();
    ctx.font = `700 ${font}px Arial,sans-serif`;
    const wt = ctx.measureText(zoneTitle(a)).width;
    ctx.font = `italic 700 ${font * .9}px Arial,sans-serif`;
    const wl = Math.max(ctx.measureText(up).width, ctx.measureText(low).width);
    ctx.restore();
    return {
      w: Math.max(wt, wl),
      h: font * 1.15 * (up || low ? 3 : 1),
      left: !red && a.cls && /^[A-G]$/.test(a.cls) ? font * 1.2 + 4 : 0
    };
  }
  // Noms abrégés (option du profil) : nom seul, sans le type de zone.
  let abbrevNames = false;
  /** Titre d'un espace : type + nom, ou nom seul (option noms abrégés). */
  // un nom qui porte déjà son type (« TMA BARCELONA AREA 1 », bases étrangères) s'écrit comme un nom français (« LYON ») : le type
  // une seule fois, des deux côtés d'une frontière (une ligne d'écart avec la bibliothèque)
  const bareName = a => {
    const n = String(a.name ?? ''),
      t = String(a.type ?? '').toUpperCase();
    return t && n.toUpperCase().startsWith(`${t} `) ? n.slice(t.length + 1) : n;
  };
  // SOG-0813 (l'ergonome) : la famille « Zones D / R / P » (LAYER_GROUPS.asDrp, celle du calque) garde son type même en noms abrégés,
  // comme la liste et la coupe (« R 98 TEST ») : la lettre dit interdite, réglementée ou dangereuse, la couleur seule ne le dit pas
  const zoneTitle = a => abbrevNames && !LAYER_GROUPS.asDrp.includes(String(a.type || '').toUpperCase()) ? bareName(a) : (a.type ===
    'SIV' ? 'SIV ' : a.type + ' ') + bareName(a);
  // Installations portant une marque distinctive (survol interdit < 1000 m / 3300 ft, type SUR) :
  // contour et symbole ⊗ rouge ; parcs et réserves naturels (PRN) : contour vert tireté.
  // Les symboles ne se recouvrent pas (entre eux ni avec ce qui est déjà posé) : les plus grands
  // sites d'abord, un symbole sans place n'est pas dessiné (le contour, lui, reste).
  // Parcs et réserves réduits à un point dans l'AIXM : symbole vert (cercle et sapin).
  function drawSites(ctx, zones, toC, {
    W,
    H,
    scale = 1,
    placer: pl = null
  } = {}) {
    const own = placer(),
      items = [];
    for (const a of zones) {
      const ring = bigRing(a);
      if (!ring.length) continue;
      const box = screenBox(ring, toC);
      if (box.x1 < 0 || box.y1 < 0 || box.x0 > W || box.y0 > H) continue;
      items.push({
        a,
        box,
        sur: a.type === 'SUR',
        point: ring.length < 3
      });
    }
    items.sort((x, y) => (y.box.w * y.box.h) - (x.box.w * x.box.h));
    for (const {
        a,
        sur
      }
      of items) {
      const col = sur ? '#c2185b' : '#2e7d32';
      ctx.save();
      ctx.strokeStyle = col;
      ctx.fillStyle = col;
      ctx.lineWidth = Math.max(1, 1.3 * scale);
      if (!sur) ctx.setLineDash([5 * scale, 3 * scale]);
      for (const r of a.rings) {
        if (r.length < 3) continue;
        ctx.beginPath();
        ringPath(ctx, r, toC);
        ctx.stroke();
        if (sur) {
          ctx.globalAlpha = .15;
          ctx.fill();
          ctx.globalAlpha = 1;
        }
      }
      ctx.restore();
    }
    for (const {
        box,
        sur,
        point
      }
      of items) {
      if (!sur && !point) continue;
      const x = (box.x0 + box.x1) / 2,
        y = (box.y0 + box.y1) / 2,
        s = 4 * scale + 2,
        k = s * .7,
        r = {
          x0: x - s - 1,
          y0: y - s - 1,
          x1: x + s + 1,
          y1: y + s + 1
        };
      if (!own.free(r) || (pl && !pl.free(r))) continue;
      own.add(r);
      if (pl) pl.add(r);
      ctx.save();
      ctx.lineWidth = Math.max(1.2, 1.6 * scale);
      if (sur) {
        ctx.strokeStyle = '#c2185b';
        ctx.beginPath();
        ctx.arc(x, y, s, 0, Math.PI * 2);
        ctx.moveTo(x - k, y - k);
        ctx.lineTo(x + k, y + k);
        ctx.moveTo(x + k, y - k);
        ctx.lineTo(x - k, y + k);
        ctx.stroke();
      } else {
        ctx.strokeStyle = ctx.fillStyle = '#2e7d32';
        ctx.beginPath();
        ctx.arc(x, y, s, 0, Math.PI * 2);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(x, y - s * .7);
        ctx.lineTo(x + s * .5, y + s * .35);
        ctx.lineTo(x - s * .5, y + s * .35);
        ctx.closePath();
        ctx.fill();
        ctx.fillRect(x - s * .1, y + s * .35, s * .2, s * .3);
      }
      ctx.restore();
    }
  }
  // Agglomérations (symbologie OACI) : grande ville = tache orange, ville = tache jaune cerclée
  // d'orange, localité = point jaune cerclé de noir.
  function cityGlyph(pop, scale = 1) {
    return pop >= 100000 ? {
        r: (4 + Math.min(4, Math.log10(pop / 100000) * 3)) * scale,
        fill: '#f39c34',
        stroke: '#b35c00'
      } :
      pop >= 20000 ? {
        r: 3.5 * scale,
        fill: '#f7d23e',
        stroke: '#d9861c'
      } : {
        r: 2.5 * scale,
        fill: '#f7d23e',
        stroke: '#17202a'
      };
  }

  function drawCity(ctx, pop, p, scale = 1) {
    const g = cityGlyph(pop, scale);
    ctx.save();
    ctx.beginPath();
    ctx.arc(p.x, p.y, g.r, 0, Math.PI * 2);
    ctx.fillStyle = g.fill;
    ctx.fill();
    ctx.lineWidth = Math.max(.8, scale);
    ctx.strokeStyle = g.stroke;
    ctx.stroke();
    ctx.restore();
    return g.r;
  }
  // Cartouche : « TMA ST-YAN 1 », plafond, trait, plancher, classe en carré ; R / D / P en rouge.
  function zoneLabel(ctx, a, x, y, font, align = 'center', limits = true) {
    const red = a.type === 'R' || a.type === 'D' || a.type === 'P',
      color = red ? C.red : C.blue,
      up = limits ? chartLimit(a.upper) : '',
      low = limits ? chartLimit(a.lower) : '';
    const title = zoneTitle(a);
    ctx.save();
    ctx.textBaseline = 'middle';
    ctx.lineJoin = 'round';
    const fTitle = `700 ${font}px Arial,sans-serif`,
      fLim = `italic 700 ${font * .9}px Arial,sans-serif`;
    ctx.font = fTitle;
    const wt = ctx.measureText(title).width;
    ctx.font = fLim;
    const wl = Math.max(ctx.measureText(up).width, ctx.measureText(low).width);
    const w = Math.max(wt, wl),
      lh = font * 1.15,
      hasLim = up || low,
      h = lh * (hasLim ? 3 : 1);
    const x0 = align === 'center' ? x - w / 2 : x,
      y0 = y - h / 2;
    ctx.fillStyle = 'rgba(255,255,255,.72)';
    ctx.fillRect(x0 - 3, y0 - 2, w + 6, h + 4);
    ctx.fillStyle = color;
    ctx.textAlign = 'center';
    ctx.font = fTitle;
    ctx.fillText(title, x0 + w / 2, y0 + lh / 2);
    if (hasLim) {
      ctx.font = fLim;
      ctx.fillText(up || '—', x0 + w / 2, y0 + lh * 1.5);
      ctx.fillText(low || '—', x0 + w / 2, y0 + lh * 2.5);
      ctx.strokeStyle = color;
      ctx.lineWidth = Math.max(1, font / 11);
      ctx.beginPath();
      ctx.moveTo(x0 + w / 2 - wl / 2, y0 + lh * 2);
      ctx.lineTo(x0 + w / 2 + wl / 2, y0 + lh * 2);
      ctx.stroke();
    }
    if (!red && a.cls && /^[A-G]$/.test(a.cls)) { // classe dans un carré, à gauche du cartouche
      const s = font * 1.2,
        cx = x0 - s - 4,
        cy = y0 + h / 2 - s / 2;
      ctx.fillStyle = color;
      ctx.fillRect(cx, cy, s, s);
      ctx.fillStyle = '#fff';
      ctx.font = `700 ${font}px Arial,sans-serif`;
      ctx.fillText(a.cls, cx + s / 2, cy + s / 2 + .5);
    }
    ctx.restore();
  }

  // Aérodromes : piste en dur > 2300 m (piste orientée), 1000–2300 m, < 1000 m, bande, hélistation,
  // hydrobase ; ouvert à la CAP (plein, 4 repères), agréé / restreint (clair, sans repère), État (rouge).
  /** Un terrain ouvert au public au sens du dessin : seul `public: false` dit « restreint » ; un statut que la base ne donne pas n'est pas une valeur, le terrain se dessine
   *  comme l'ordinaire (l'ergonome, 23 déc. 2026, règle (b) ; K2863). UNE règle pour le symbole (ses crans), sa place (adExtent), son rang (AD_RANK), le tri de loin
   *  (drawPoints) et la couleur de la couche « Procédures » (render.js coverPins, par SiaAero.adPublic). */
  const adPublic = a => a?.public !== false;

  function drawAerodrome(ctx, ad, p, s, labelFont) {
    if (labelFont && labelFont.labelOnly) return aerodromeLabel(ctx, ad, p, s, labelFont);
    // V3 maps (divergence de la copie du studio) : ad.cov { main, pale } — couche « Procédures », couleur du niveau de couverture
    const main = ad.cov?.main || (ad.state ? C.red : C.blue),
      pale = ad.cov?.pale || (ad.state ? C.redPale : C.bluePale),
      open = adPublic(ad) && !ad.state;
    const rot = (ad.bearing || 0) * Math.PI / 180;
    ctx.save();
    ctx.translate(p.x, p.y);
    ctx.lineWidth = Math.max(1, s / 5);
    ctx.strokeStyle = main;
    ctx.fillStyle = main;
    // the four marks of an aerodrome open to the public: of the colour of the stroke of its sign, whatever was filled before (the ergonomist, 23 Dec 2026, K2936:
    // white marks, after the white of a circle or of a bar, were not read on the light map)
    const ticks = () => {
      if (!open) return;
      ctx.fillStyle = main;
      for (let k = 0; k < 4; k++) {
        ctx.save();
        ctx.rotate(k * Math.PI / 2);
        ctx.fillRect(-s * .12, -s * 1.45, s * .24, s * .5);
        ctx.restore();
      }
    };
    const circle = (fill) => {
      ctx.beginPath();
      ctx.arc(0, 0, s, 0, Math.PI * 2);
      ctx.fillStyle = fill;
      ctx.fill();
      ctx.stroke();
    };
    const glyph = g => {
      ctx.fillStyle = main;
      ctx.font = `700 ${s * 1.3}px Arial,sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(g, 0, s * .06);
    };
    if (ad.type === 'HP' && ad.hosp) {
      // V3 maps (SOG-1026, l'ergonome, 01/01/2027) : une hélistation d'hôpital — la croix blanche du balisage d'une hélistation
      // d'hôpital, le H dedans, dans la famille des signes des terrains (le trait, le H) : une FORME à elle, pas une couleur ; sans les quatre
      // repères d'un terrain ouvert, que ses bras prolongeraient
      const a = s * .5,
        e = s * 1.35;
      ctx.beginPath();
      ctx.moveTo(-a, -e);
      [
        [a, -e],
        [a, -a],
        [e, -a],
        [e, a],
        [a, a],
        [a, e],
        [-a, e],
        [-a, a],
        [-e, a],
        [-e, -a],
        [-a, -a]
      ].forEach(([x, y]) => ctx.lineTo(x, y));
      ctx.closePath();
      ctx.fillStyle = '#fff';
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = main;
      ctx.font = `700 ${s * 1.1}px Arial,sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText('H', 0, s * .06);
    } else if (ad.type === 'HP') {
      circle('#fff');
      glyph('H');
      ticks();
    } else if (ad.water) {
      circle('#fff');
      glyph('⚓');
      ticks();
    } else if (ad.hardLen > 2300) { // piste orientée
      ctx.rotate(rot);
      ctx.beginPath();
      ctx.rect(-s * .55, -s * 1.7, s * 1.1, s * 3.4);
      ctx.fillStyle = open ? main : pale;
      ctx.fill();
      ctx.stroke();
      if (!open) {
        ctx.fillStyle = '#fff';
        ctx.fillRect(-s * .18, -s * 1.35, s * .36, s * 2.7);
      }
    } else if (ad.hardLen >= 1000) {
      circle(open ? main : pale);
      ctx.rotate(rot);
      ctx.fillStyle = open ? '#fff' : main;
      ctx.fillRect(-s * .22, -s * .95, s * .44, s * 1.9);
      ctx.rotate(-rot);
      ticks();
    } else if (ad.hardLen > 0) {
      circle('#fff');
      ctx.rotate(rot);
      ctx.fillStyle = main;
      ctx.fillRect(-s * .2, -s * .95, s * .4, s * 1.9);
      ctx.rotate(-rot);
      ticks();
    } else {
      circle('#fff');
      ticks();
    }
    ctx.restore();
    if (labelFont) aerodromeLabel(ctx, ad, p, s, labelFont);
  }

  /** La place que réserve le symbole d'un terrain, en fois sa taille (SOG-0569 : le symbole DESSINÉ tout entier) : les repères d'un terrain ouvert
   *  dépassent à 1,95 fois sa taille, le rectangle d'une longue piste à 1,7, un rond seul à 1,2. La même mesure pour la réservation du symbole
   *  (drawPoints) et pour la place de son étiquette (aerodromeLabel) : une seule règle, toutes natures. */
  /** A minor field (the ergonomist, 23 Dec 2026, K2864): a heliport, a ULM platform, a restricted aerodrome — the kinds the profiles do not light by default
   *  (render.js adOk, the zoom adMinor); its code comes after those of the other aerodromes. */
  const adMinor = a => a.type === 'HP' || a.type === 'LS' || (!a.state && a.public === false);

  const adExtent = a => a.hardLen > 2300 ? 1.7 : adPublic(a) && !a.state ? 1.95 : 1.2;

  /** Étiquette d'un aérodrome (code OACI, nom, altitude, fréquence) près de son symbole. */
  function aerodromeLabel(ctx, ad, p, s, labelFont) {
    const main = ad.cov?.main || (ad.state ? C.red : C.blue);
    const label = ad.label || ad.icao || (labelFont && labelFont.full ? ad.name : ''); // ad.label : posé par la Carte (code et nom)
    if (labelFont && label) {
      ctx.save();
      ctx.font = `700 ${+labelFont}px Arial,sans-serif`;
      const w = ctx.measureText(label).width;
      ctx.restore();
      const at = y => ({
        x0: p.x - w / 2 - 2,
        y0: y,
        x1: p.x + w / 2 + 2,
        y1: y + +labelFont + 2
      });
      ask(place, {
        layer: 'points',
        // a point of the route first, then the ordinary aerodromes, then the minor fields (render.js RANK, K2864)
        rank: ad.end ? 'aerodrome' : adMinor(ad) ? 'adMinor' : 'adCode',
        key: ad.icao || label,
        force: ad.end ? 'reserve' :
        false, // un terrain de la route : toujours écrit ET réservé (SOG-0760 : aucun nom de procédure ne le recouvre), la route n'en écrit pas un second
        anchor: p,
        // juste hors de la place réservée par son propre symbole (adExtent, plus 2 px, plus 1) : à 1,9 fois sa taille, l'étiquette d'un terrain
        // ouvert tombait dans les 1,95 de ses repères et se taisait, dessous comme dessus (le relais, 23 déc. 2026, K2698)
        boxes: [at(p.y + s * adExtent(ad) + 3)],
        around: [at(p.y - s * adExtent(ad) - 3 - +labelFont -
          2)], // au-dessus du symbole, quand la route traverse le dessous (SPEC § 3)
        // a minor field (K2937, the ergonomist, 23 Dec 2026): its code keeps off the lines drawn (render.js offLines), trying below, above, right, left, then the
        // four corners beside the symbol (right and left, lowered or raised by half its size): two lines that frame a symbol leave a corner free
        ...(adMinor(ad) && !ad.end ? {
          offLines: true,
          sides: [
            [1, 0],
            [-1, 0],
            [1, 1],
            [-1, 1],
            [1, -1],
            [-1, -1]
          ].map(([k, v]) => {
            const x = p.x + k * (s * adExtent(ad) + 3 + w / 2 + 2),
              y = p.y - (+labelFont + 2) / 2 + v * (s * adExtent(ad) * .5 + (+labelFont + 2) / 2);
            return {
              x0: x - w / 2 - 2,
              y0: y,
              x1: x + w / 2 + 2,
              y1: y + +labelFont + 2
            };
          })
        } : {}),
        paint: r => haloText(ctx, label, (r.x0 + r.x1) / 2, r.y0, +labelFont, main, 'center',
          'top') // the middle of its place: below, above or beside
      });
    }
  }
  // VOR (hexagone), VOR-DME (hexagone dans un carré), VOR-TACAN / TACAN (lobes), DME (carré), NDB
  // (cercles pointillés) ; cartouche « (D) ROA 110.25 » et nom en clair au-dessus.
  /** Vrai si une déclinaison est donnée (un nombre, 0 compris) : celle publiée d'une station, celle du cadre. */
  const own = v => v != null && v !== '' && Number.isFinite(+v);

  // n.ink : l'encre d'une balise qui n'est pas de la base officielle (lue dans X-Plane : l'encre atténuée du design, render.js) ; sinon le bleu de la légende
  function drawNavaid(ctx, n, p, s, labelFont, magVar = 0, rose = 3.2, labelOnly = false, rosePx = 0) {
    if (!labelOnly) {
      ctx.save();
      ctx.translate(p.x, p.y);
      ctx.strokeStyle = n.ink || C.blue;
      ctx.fillStyle = n.ink || C.blue;
      ctx.lineWidth = Math.max(1, s / 6);
      const hex = r => {
        ctx.beginPath();
        for (let k = 0; k < 6; k++) {
          const t = Math.PI / 3 * k;
          ctx.lineTo(r * Math.cos(t), r * Math.sin(t));
        }
        ctx.closePath();
        ctx.stroke();
      };
      const dot = r => {
        ctx.beginPath();
        ctx.arc(0, 0, r, 0, Math.PI * 2);
        ctx.fill();
      };
      if (n.kind === 'ILS') {
        ctx.rotate(((n.bearing ?? 0) + 180) * Math.PI / 180);
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(-s * .45, -s * 2.6);
        ctx.lineTo(0, -s * 2.2);
        ctx.lineTo(s * .45, -s * 2.6);
        ctx.closePath();
        ctx.globalAlpha = .75;
        ctx.fill();
        ctx.globalAlpha = 1;
        dot(s * .14);
      } else if (n.kind === 'NDB') {
        for (const r of [s * .55, s * .85, s * 1.15]) {
          ctx.setLineDash([1, 2.2]);
          ctx.beginPath();
          ctx.arc(0, 0, r, 0, Math.PI * 2);
          ctx.stroke();
        }
        ctx.setLineDash([]);
        ctx.beginPath();
        ctx.arc(0, 0, s * .3, 0, Math.PI * 2);
        ctx.stroke();
        dot(s * .12);
      } else if (n.kind === 'DME') {
        ctx.strokeRect(-s * .7, -s * .7, s * 1.4, s * 1.4);
        dot(s * .12);
      } else {
        if (n.kind === 'VOR' || n.tacan) hex(s * .7);
        if (n.kind === 'TACAN' || n.tacan)
          for (let k = 0; k < 3; k++) {
            ctx.save();
            ctx.rotate(Math.PI / 6 + k * 2 * Math.PI / 3 + Math.PI / 2);
            ctx.fillRect(-s * .35, s * .6, s * .7, s * .38);
            ctx.restore();
          }
        if (n.dme && !n.tacan) ctx.strokeRect(-s * .95, -s * .95, s * 1.9, s * 1.9);
        dot(s * .12);
        if (n.kind === 'VOR' && rose > 0 && s >= 4 && (own(n.magVar) || magVar !=
            null)) { // la rose au nord magnétique de la station (SOG-0175, d'après les cartes OACI : Pontoise, Melun, Deauville)
          // UN cercle fin et grand, un objet de la carte (son rayon est au sol : rosePx, 5 NM, il grandit avec le zoom ; sans lui, le double du pictogramme d'avant) ;
          // graduations vers l'intérieur tous les 10°, plus longues tous les 30° ; les seuls chiffres 0, 9, 18, 27 (dizaines de degrés), à l'intérieur au pied de leur
          // graduation, écrits le long du cercle (le haut des signes vers l'extérieur : le 18 se lit depuis le centre) ; une pointe pleine vers l'intérieur aux quatre points
          // cardinaux et la flèche du nord magnétique de la station vers le 0 ; tournée de la déclinaison publiée de la station, sinon de celle du cadre au point (SOG-0928 : magVarAt ; ni l'une ni l'autre : pas de rose)
          const R = rosePx > 0 ? rosePx : s * rose * 2,
            dec = own(n.magVar) ? +n.magVar : magVar;
          ctx.save();
          ctx.rotate(dec * Math.PI / 180);
          ctx.globalAlpha = .7;
          ctx.lineWidth = Math.max(.8, Math.min(1.4, R / 60));
          ctx.beginPath();
          ctx.arc(0, 0, R, 0, Math.PI * 2);
          ctx.stroke();
          // UNE échelle pour tout ce qui s'écrit sur le cercle (SOG-0302 : « les flèches devraient réduire au zoom, comme les chiffres ») : celle des chiffres, fs — la
          // hauteur d'une fois et demie celle des graduations longues, en gras, plafonnée à 15 px (SOG-0175 : le « 18 » devenait énorme à fort zoom) ; les graduations, les pointes
          // des points cardinaux et la flèche du nord en sont des fractions fixes, au lieu de grandir avec le rayon du cercle (au sol, 5 NM) sans plafond comme avant
          const fs = Math.min(15, Math.max(8, Math.max(5, R * .08) * 2.1)),
            long = fs / 2.1,
            short = long / 2;
          for (let k = 0; k < 36; k++) {
            const t = k * Math.PI / 18,
              sn = Math.sin(t),
              cs = -Math.cos(t),
              l = k % 3 === 0 ? long : short;
            ctx.lineWidth = Math.max(.6, Math.min(1.2, R / 80)) * (k % 3 === 0 ? 1.3 : 1);
            ctx.beginPath();
            ctx.moveTo(sn * R, cs * R);
            ctx.lineTo(sn * (R - l), cs * (R - l));
            ctx.stroke();
          }
          if (R >= 36) { // les quatre chiffres, tête vers l'extérieur
            ctx.font = `700 ${fs.toFixed(1)}px Arial,sans-serif`;
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.globalAlpha = .85;
            for (const [k, txt] of [
                [0, '0'],
                [9, '9'],
                [18, '18'],
                [27, '27']
              ]) {
              const a = k * Math.PI / 18,
                r = R - long - fs *
                .92; // un écart d'un quart de la hauteur du chiffre au moins entre sa tête et la base de la pointe pleine du point cardinal (SOG-0328)
              ctx.save();
              ctx.translate(Math.sin(a) * r, -Math.cos(a) * r);
              ctx.rotate(a);
              ctx.fillText(txt, 0, 0);
              ctx.restore();
            }
          }
          ctx.globalAlpha = .85;
          const tri = fs * .45; // la pointe pleine, vers l'intérieur, aux quatre points cardinaux
          for (let k = 0; k < 4; k++) {
            ctx.save();
            ctx.rotate(k * Math.PI / 2);
            ctx.beginPath();
            ctx.moveTo(0, -R);
            ctx.lineTo(-tri * .6, -R + tri * 1.4);
            ctx.lineTo(tri * .6, -R + tri * 1.4);
            ctx.closePath();
            ctx.fill();
            ctx.restore();
          }
          // la flèche du nord magnétique : de la station vers le 0
          ctx.lineWidth = Math.max(1, Math.min(2, R / 40));
          ctx.beginPath();
          // la pointe de la flèche, à l'échelle des chiffres, près du 0 (à 72 % du rayon sur une petite rose, au pied du chiffre sur une grande) ; la hampe va de la station à sa base
          const tip = Math.max(R * .72, R - long - fs * 1.95),
            hl = fs * 1.2,
            hw = fs * .25;
          ctx.moveTo(0, -s * 1.1);
          ctx.lineTo(0, -(tip - hl * .5));
          ctx.stroke();
          ctx.beginPath();
          ctx.moveTo(0, -tip);
          ctx.lineTo(-hw, -(tip - hl));
          ctx.lineTo(hw, -(tip - hl));
          ctx.closePath();
          ctx.fill();
          ctx.restore();
        }
      }
      ctx.restore();
    }
    if (!labelFont) return;
    const d = n.dme || n.tacan || n.kind === 'DME' || n.kind === 'TACAN' ? '(D) ' : '',
      f = n.freq ? ` ${n.freq}` : n.channel ? ` CH ${n.channel}` : '',
      pre = n.kind === 'ILS' ? `ILS ${n.rwy} ` : '';
    const text = `${pre}${d}${n.id}${f}`;
    ctx.save();
    ctx.font = `700 ${labelFont}px Arial,sans-serif`;
    const w = ctx.measureText(text).width,
      top = n.name && n.kind !== 'NDB' ? labelFont * .8 : 0, // le nom en clair au-dessus de la boîte
      at = (x, y) => ({
        x0: x - 1,
        y0: y - top - 3,
        x1: x + w + 2,
        y1: y + labelFont + 2,
        x,
        y
      }),
      xr = p.x + s * 1.5,
      xl = p.x - s * 1.5 - w,
      ya = p.y - s * 1.4 - labelFont,
      yb = p.y + s * 1.4 + top;
    ctx.restore();
    // the ILS (the ergonomist, 21 Dec 2026: « la place et non le rang »): its antenna stands beyond the opposite threshold, where that threshold's number,
    // vector and hand arrow are — places tried AFTER its own: along the axis, outward (the course, away from the runway), one side then the other, step by
    // step; the pass keeps them off the bands, numbers, vectors and hand arrows it holds (offBands, the reserved signs); none free, it stays silent
    const beyond = n.kind === 'ILS' && Number.isFinite(+n.bearing) ? ilsBeyond(p, +n.bearing, s, w + 3, labelFont + top + 5, at,
      labelFont - top - 1) : [];
    ask(place, {
      layer: 'points',
      rank: 'navaid',
      key: `${n.id}@${(+n.lat).toFixed(4)},${(+n.lon).toFixed(4)}`,
      offBands: true, // a beacon's box never on a runway band (the ergonomist, 21 Dec 2026), the same rule as the labels of the tracks
      anchor: p,
      boxes: [at(xr, ya), ...beyond],
      around: [at(xl, ya), at(xr, yb), at(xl, yb)], // les trois autres coins, quand la route traverse le premier (SPEC § 3)
      paint: r => navBox(ctx, n, text, r.x, r.y, w, labelFont)
    });
  }
  /** The places of an ILS box along its axis, outward (see drawNavaid): from the tip of its symbol to BEYOND_PX, every BEYOND_STEP px, the box beside the
   *  axis on one side then the other with 3 px of air; W × H the box, at(x, y) its rectangle from its text origin, dy the origin's offset from its centre
   *  (twice). The places carry `beyond` (render.js offRoute: after the corners kept for the route). */
  const PAIR_DEG = .08; // a DME and its ILS: the same ident within this (render.js ilsDmeOf)
  const BEYOND_PX = 120,
    BEYOND_STEP = 8;

  /** The ladder of places along a runway axis, ONE for the Map (the ergonomist, 21 Dec 2026: « pas de seconde échelle »): from `from` px outward to BEYOND_PX,
   *  every BEYOND_STEP px — the ILS box beyond its antenna (ilsBeyond) and the threshold vector that leaves a beacon symbol (paint_aids.js slideVectors). */
  function axisSteps(from = 0) {
    const out = [];
    for (let d = from; d <= BEYOND_PX; d += BEYOND_STEP) out.push(d);
    return out;
  }

  function ilsBeyond(p, bearing, s, W, H, at, dy) {
    const t = bearing * Math.PI / 180,
      u = {
        x: Math.sin(t),
        y: -Math.cos(t)
      }, // outward, on a north-up screen (the symbol is turned the same way)
      side = {
        x: -u.y,
        y: u.x
      },
      ha = Math.abs(u.x) * W / 2 + Math.abs(u.y) * H / 2, // the box's half-extent along the axis, and across it
      hp = Math.abs(side.x) * W / 2 + Math.abs(side.y) * H / 2,
      out = [];
    for (const d of axisSteps(s * 1.5))
      for (const k of [1, -1]) {
        const cx = p.x + u.x * (d + ha) + side.x * k * (hp + 3),
          cy = p.y + u.y * (d + ha) + side.y * k * (hp + 3);
        out.push({
          ...at(cx - (W - 2) / 2, cy - dy / 2),
          beyond: true
        });
      }
    return out;
  }
  /** La boîte d'une balise (« (D) TOU 117.7 », son nom en clair au-dessus), à la place que la demande a eue. */
  function navBox(ctx, n, text, x, y, w, labelFont) {
    ctx.save();
    ctx.font = `700 ${labelFont}px Arial,sans-serif`;
    ctx.fillStyle = 'rgba(255,255,255,.85)';
    ctx.fillRect(x - 2, y - 2, w + 4, labelFont + 4);
    ctx.strokeStyle = (n.ink || C.blue);
    ctx.lineWidth = 1;
    ctx.strokeRect(x - 2, y - 2, w + 4, labelFont + 4);
    ctx.fillStyle = (n.ink || C.blue);
    ctx.textBaseline = 'top';
    ctx.fillText(text, x, y);
    if (n.name && n.kind !== 'NDB') {
      ctx.font = `700 ${labelFont * .72}px Arial,sans-serif`;
      ctx.textBaseline = 'bottom';
      ctx.fillText(n.name, x, y - 3);
    }
    ctx.restore();
  }
  // Obstacles : ≥ 300 ft AGL, élevés ≥ 500 ft, groupe, balisé de nuit, éolienne ; cote AMSL et (hauteur).
  function drawObstacle(ctx, o, p, s, labelFont) {
    ctx.save();
    ctx.translate(p.x, p.y);
    ctx.strokeStyle = C.blue;
    ctx.fillStyle = C.blue;
    ctx.lineWidth = Math.max(1, s / 6);
    ctx.lineJoin = 'round';
    const tall = o.hgt >= 500,
      h = s * (tall ? 2.1 : 1.3);
    const spike = dx => {
      ctx.beginPath();
      ctx.moveTo(dx - s * .45, 0);
      ctx.lineTo(dx, -h);
      ctx.lineTo(dx + s * .45, 0);
      ctx.stroke();
    };
    if (o.wind) {
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(0, -h);
      ctx.stroke();
      for (let k = 0; k < 3; k++) {
        const t = -Math.PI / 2 + k * 2 * Math.PI / 3;
        ctx.beginPath();
        ctx.moveTo(0, -h);
        ctx.lineTo(Math.cos(t) * s * .8, -h + Math.sin(t) * s * .8);
        ctx.stroke();
      }
    } else {
      spike(0);
      if (o.group) spike(s * .55);
      ctx.beginPath();
      ctx.arc(0, -s * .05, s * .13, 0, Math.PI * 2);
      ctx.fill();
    }
    if (o.lit)
      for (const t of [-0.9, 0, 0.9]) {
        ctx.beginPath();
        ctx.moveTo(Math.sin(t) * (h * .12 + s * .25), -h - Math.cos(t) * (s * .25));
        ctx.lineTo(Math.sin(t) * (h * .12 + s * .7), -h - Math.cos(t) * s * .7);
        ctx.stroke();
      }
    ctx.restore();
    if (labelFont && tall) ask(place, {
      layer: 'points',
      rank: 'obstacle',
      key: `${o.id ?? ''}@${(+o.lat).toFixed(4)},${(+o.lon).toFixed(4)}`,
      anchor: p,
      boxes: [{
        x0: p.x + s * .8,
        y0: p.y - h - labelFont / 2,
        x1: p.x + s * .8 + labelFont * 3,
        y1: p.y - h + labelFont * 1.6
      }],
      paint: () => {
        haloText(ctx, String(o.elev), p.x + s * .8, p.y - h, labelFont, C.blue, 'left', 'middle', 'italic 700');
        haloText(ctx, `(${o.hgt})`, p.x + s * .8, p.y - h + labelFont * 1.05, labelFont * .85, C.blue, 'left', 'middle');
      }
    });
  }

  /** Texte avec halo clair (lisible sur le fond de carte). */
  function haloText(ctx, text, x, y, size, color, align = 'left', base = 'middle', weight = '700') {
    ctx.save();
    ctx.font = `${weight} ${size}px Arial,sans-serif`;
    ctx.textAlign = align;
    ctx.textBaseline = base;
    ctx.lineJoin = 'round';
    ctx.strokeStyle = '#fff';
    ctx.lineWidth = Math.max(2, size * .28);
    ctx.strokeText(text, x, y);
    ctx.fillStyle = color;
    ctx.fillText(text, x, y);
    ctx.restore();
  }
  // Points aéronautiques de l'emprise ; densité : obstacles filtrés par hauteur, libellés selon le zoom.
  const NAV_RANK = n => n.kind === 'TACAN' || n.tacan ? 6 : n.kind === 'VOR' ? 5 : n.kind === 'DME' ? (n.ils ? 1 : 4) : n.kind === 'NDB' ?
    3 : 2;
  /** Rang d'importance d'un aérodrome (contrôlé, longueur de piste en dur, public) : ordre de dessin et priorité des étiquettes. */
  /** Importance d'un terrain (SPEC § 3, « Density »), pour les montrer des plus gros aux plus petits : en tête, ceux qui ont un code OACI
   *  (le désignateur des terrains aux procédures publiées et aux vols IFR ; les petits terrains n'en ont pas), puis la tour (ou l'AFIS),
   *  la longueur de la plus longue piste en dur, le nombre de pistes, un terrain d'État ou public ; un héliport, un terrain d'eau et un
   *  terrain militaire fermé au public derrière. Un nombre fini, sans effet de bord ; une valeur du fichier hors norme ne compte pas. */
  const num = (v, max) => Number.isFinite(+v) ? Math.min(max, Math.max(0, +v)) : 0;
  // la tour et l'AFIS ne sont connus que des terrains du SIA (le fichier de la FAA, des Pays-Bas, de la Chine… ne les porte pas : le champ manque) : un champ absent n'est pas « non » —
  // à rang égal un petit terrain français à tour passait avant KJFK, et à zoom arrière on ne voyait plus que ceux du SIA (SOG-0227) ; sans le champ, la tour est déduite de la piste
  // (en dur, 2 000 m et plus), le même rang pour tous les pays
  const hasTwr = a => a.controlled !== undefined ? !!a.controlled : num(a.hardLen, 5000) >= 2000,
    hasAfis = a => a.afis !== undefined ? !!a.afis : false,
    AD_RANK = a => (/^[A-Z]{4}$/.test(a.icao || '') ? 1000 : 0) + (hasTwr(a) ? 400 : hasAfis(a) ? 150 : 0) + num(a.hardLen, 5000) /
    10 + 25 * Math.min(4,
      Array.isArray(a.runways) ? a.runways.length : num(a.hardLen, 1) > 0 ? 1 : 0) + (a.state ? 50 : 0) + (adPublic(a) ? 20 : 0) - (a
      .type === 'HP' ? 600 : 0) -
    (a.water ? 100 : 0) - (a.type === 'MIL' && !adPublic(a) ? 100 : 0);

  /** Dessine les points de la carte (aérodromes, radionavigation, obstacles, points de report) avec placement des étiquettes sans chevauchement. */
  function drawPoints(ctx, data, toC, {
    W,
    H,
    scale = 1,
    font = 10,
    aerodromes,
    navaids,
    obstacles,
    obstacleMin = 300,
    pxPerDegree = 100,
    placer: pl = null,
    rose = 3.2,
    adLabels = true,
    navLabels = true,
    // la taille des symboles de terrains (1 : pleine) et le nombre au plus montré dans la vue (null : sans plafond), SPEC § 3
    adScale = 1,
    adCap = null,
    // SOG-0928 : magVarAt(lat, lon) → la déclinaison du cadre (degrés, Est positif) ou null : celle de l'appelant (magVarCache de
    // frame/lib/mag_course.js, une lecture par case de 1°) ; sans elle, pas de rose
    magVarAt = null
  } = {}) {
    place = pl;
    /** Vrai si un point est dans le cadre (marge de 30 px). */
    const inside = p => p.x > -30 && p.y > -30 && p.x < W + 30 && p.y < H + 30,
      detailed = pxPerDegree >= 180,
      s = Math.max(4, 6 * scale),
      sa = Math.max(3, s * adScale); // le symbole d'un terrain suit le zoom
    /** SOG-0928 : la déclinaison au point, celle du cadre (magVarAt de l'appelant) ; null sans elle — jamais celle du terrain le plus proche, jamais 0
     *  par défaut (une rose tournée d'une déclinaison inventée montrerait un faux nord magnétique). */
    const nearestMag = (lat, lon) => {
      const v = typeof magVarAt === 'function' ? magVarAt(lat, lon) : null;
      return v != null && Number.isFinite(+v) ? +v : null;
    };
    // Aérodromes et balises se disputent la place chacun de leur côté (un aérodrome ne masque pas sa
    // balise) ; leurs symboles sont réservés pour les libellés (zones, villes…), qui les évitent.
    const adPl = placer(),
      navPl = placer(),
      sym = (p, k = 1.2, u = s) => ({
        x0: p.x - u * k,
        y0: p.y - u * k,
        x1: p.x + u * k,
        y1: p.y + u * k
      });
    /** Réserve la place d'un symbole (placement sans chevauchement) ; rank : son rang dans la passe unique (adSymbol, navSymbol). */
    const reserve = (r, rank) => {
      if (place) place.add(r, rank);
    };
    let adDrawn = [];
    if (aerodromes) {
      // V3 maps (divergence de la copie du studio) : un terrain gardé par l'écran (`end` : ceux du vol, l'épinglé, le consulté) à toute échelle
      const ads = (data.aerodromes || []).filter(a => detailed || adPublic(a) || a.state || a.end).map(a => ({
        a,
        p: toC(a.lat, a.lon)
      })).filter(x => inside(x.p)).sort((x, y) => (y.a.end ? 1e6 : 0) + AD_RANK(y.a) - (x.a.end ? 1e6 : 0) - AD_RANK(x.a));
      // les plus gros d'abord, au plus adCap dans la vue (les terrains de la route, bouts et dégagement, toujours) : les petits ne
      // viennent qu'en zoomant, la vue en contient alors moins
      const kept = adCap > 0 ? ads.filter((x, i) => x.a.end || i < adCap) : ads;
      const shown = kept.filter(x => adPl.take(sym(x.p, x.a.hardLen > 2300 ? 1.7 : 1.2, sa)));
      adDrawn = shown.map(x => x.a);
      // SOG-0569 : la place réservée est celle du symbole DESSINÉ tout entier (adExtent), plus 2 px ; réservée à 1,2 fois, un nom de procédure
      // venait se coller à lui
      shown.forEach(x => {
        drawAerodrome(ctx, x.a, x.p, sa, 0);
        const r = sym(x.p, adExtent(x.a), sa);
        reserve({
          x0: r.x0 - 2,
          y0: r.y0 - 2,
          x1: r.x1 + 2,
          y1: r.y1 + 2
        }, 'adSymbol');
      });
      if (adLabels) shown.forEach(x => drawAerodrome(ctx, x.a, x.p, sa, Object.assign(new Number(font * .85), {
        full: pxPerDegree >= 900,
        labelOnly: true
      })));
    }
    let navHits = [];
    symbolsNow = [];
    if (navaids) {
      // V3 maps (divergence de la copie du studio) : la place se prend du rang le plus haut au plus bas (TACAN, VOR,
      // DME, NDB, ILS) ; l'empennage d'un ILS compte dans sa place ; une balise sans place est rattachée à la balise
      // gardée la plus proche (infobulle de l'écran) ; de près (vue rapprochée), toutes sont dessinées sauf celles dont
      // le symbole tomberait sur celui d'une balise gardée (même endroit : ILS et VOR de Brest, ILS et DME de Calvi) ; le
      // dessin va du rang le plus bas au plus haut : un ILS reste dessous.
      const navs = (data.navaids || []).map(n => ({
        n,
        p: toC(n.lat, n.lon)
      })).filter(x => inside(x.p)).sort((a, b) => NAV_RANK(b.n) - NAV_RANK(a.n));
      const box = x => sym(x.p, x.n.kind === 'ILS' || x.n.kind === 'LOC' ? 2.6 : 1.2),
        shown = [];
      for (const x of navs) {
        if (navPl.take(box(x)) || (detailed && !shown.some(y => Math.hypot(y.p.x - x.p.x, y.p.y - x.p.y) < s * 1.5))) {
          shown.push(x);
          continue;
        }
        let host = null,
          hd = s * 6;
        for (const y of shown) {
          const d = Math.hypot(y.p.x - x.p.x, y.p.y - x.p.y);
          if (d < hd) {
            hd = d;
            host = y;
          }
        }
        if (host)(host.merged ||= []).push(x.n);
      }
      [...shown].reverse().forEach(x => {
        drawNavaid(ctx, x.n, x.p, s, 0, detailed ? nearestMag(x.n.lat, x.n.lon) : 0, detailed ? rose : 0, false,
          // le rayon au sol de la rose : 5 NM (rose / 3,2 : le réglage de la compagnie la grandit ou la réduit), en pixels à la latitude de la station
          pxPerDegree / (60 * Math.max(.2, Math.cos(x.n.lat * Math.PI / 180))) * 5 * (rose / 3.2));
        reserve(sym(x.p), 'navSymbol');
      });
      // the marks as drawn (an ILS with its feather, box), for the threshold vectors painted next in the same layer (draw.js, slideVectors)
      symbolsNow = shown.map(box);
      // the pair ILS-DME is ONE object (the ergonomist, 20 Dec 2026): the box of the ILS says « (D) » and the ident; a paired DME keeps its symbol, its channel
      // in the tooltip (tips.js navName), and no box of its own — only when its ILS is drawn here to name it (21 Dec 2026: an information removed is put
      // elsewhere, or not removed); an unpaired DME, or one whose ILS is not drawn, keeps its box
      const named = x => x.n.kind === 'DME' && x.n.ils && shown.some(y => y.n.kind === 'ILS' && y.n.id === x.n.id && Math.abs(y.n.lat - x
          .n.lat) < PAIR_DEG &&
        Math.abs(y.n.lon - x.n.lon) < PAIR_DEG * 1.5);
      if (navLabels) shown.forEach(x => named(x) || drawNavaid(ctx, x.n, x.p, s, font * .85, 0, 0, true));
      navHits = shown.map(x => ({
        n: x.n,
        x: x.p.x,
        y: x.p.y,
        merged: x.merged || []
      }));
    }
    // Obstacles regroupés à l'écran (cellule ~ 3 symboles) : le plus haut représente le groupe.
    if (obstacles) {
      const cell = s * (detailed ? 2.2 : 3.5),
        keep = new Map();
      for (const o of data.obstacles || []) {
        if (o.hgt < obstacleMin || (!detailed && o.hgt < 500)) continue;
        const p = toC(o.lat, o.lon);
        if (!inside(p)) continue;
        const k = Math.floor(p.x / cell) + '|' + Math.floor(p.y / cell),
          cur = keep.get(k);
        if (!cur) keep.set(k, {
          o,
          p,
          n: 1
        });
        else {
          cur.n++;
          if (o.elev > cur.o.elev) {
            cur.o = o;
            cur.p = p;
          }
        }
      }
      for (const {
          o,
          p,
          n
        }
        of keep.values()) drawObstacle(ctx, n > 1 ? {
        ...o,
        group: true
      } : o, p, s * .9, detailed ? font * .85 : 0);
    }
    place = null;
    return {
      navaids: navHits,
      aerodromes: adDrawn // les terrains dessinés, après l'éclaircissement de leurs symboles
    };
  }

  window.SiaAero = {
    screenBox,
    parseAixm,
    limitFt,
    limitRead,
    surfaceToCeiling,
    LAYER_GROUPS,
    shownType,
    typed,
    chartLimit,
    drawAirspaces,
    drawSites,
    cityGlyph,
    drawCity,
    zoneLabel,
    labelSize,
    placer,
    ask,
    pass,
    drawPoints,
    drawAerodrome,
    adPublic,
    adRank: a => AD_RANK(a),
    drawNavaid,
    drawObstacle,
    axisSteps,
    beaconSymbols: () => symbolsNow
  };
})();
