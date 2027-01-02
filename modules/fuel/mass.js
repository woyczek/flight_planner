// V3 fuel — les masses du vol et leur effet sur le débit (SPEC « Masses »). Code pur : ni DOM, ni stockage, ni texte d'écran, ni réseau.
// Dépend de window.FuelModel (le devis) ; lit le modèle de performances par l'objet `perf` du devis (veMd, atm), jamais une seconde
// atmosphère.
//
// Rôles :
//   limitsOf(apd) → les limites du type lues dans les catalogues déjà sur l'appareil (la fiche d'aerodb : apd.simbrief, apd.takeoff,
//     apd.airframedb), chacune avec sa source ; une limite inconnue est null, sa vérification n'est pas faite.
//   loadOf({ passengers, cargoKg }) → la charge du vol : fret + passagers × PAX_KG (forfait) ; kg null quand ni l'un ni l'autre n'est donné.
//   status(mass) → 'ok' | 'noEmpty' (masse à vide du type inconnue) | 'noLoad' (aucune charge donnée) : seul 'ok' calcule des masses.
//   masses(...) → sans carburant, rampe, décollage, atterrissage et les quatre vérifications.
//   factor(x, r), holdFactor(r) → le facteur du débit à la masse r = m / m_ref (la physique décidée, voir factor).
//   quote(M, input, ctx) → FuelModel.quote autour d'un point fixe (le bloc dépend de la masse, la masse du bloc), avec q.mass.
//
// Règle d'invariant : sans masse calculée, quote() rend EXACTEMENT le devis de FuelModel.quote (même objet, aucune clé ajoutée).

(() => {
  'use strict';
  if (window.FuelMass) return;

  /** Passager avec ses bagages, en kg : un forfait (dit « forfait » à l'écran), pas une mesure. */
  const PAX_KG = 100,
    /** Les passes du point fixe au plus, et l'écart du bloc sous lequel on s'arrête (0,1 %). */
    MAX_PASSES = 3,
    EPS = 0.001,
    pos = v => Number.isFinite(+v) && +v > 0 ? +v : null;

  /** Une limite { kg, src } de la première source qui la donne, dans l'ordre ; null sinon. */
  const pick = (...cands) => {
    for (const [v, src] of cands) {
      const kg = pos(v);
      if (kg) return {
        kg,
        src
      };
    }
    return null;
  };

  /** Les limites du type (voir l'en-tête). SimBrief d'abord, puis la fiche EUROCONTROL (MTOW), puis l'Airframe DB (masse à vide et MTOW :
   *  valeurs reprises de Wikipédia, la source le dit). */
  function limitsOf(apd) {
    const sb = apd?.simbrief || {},
      adb = apd?.airframedb || {};
    return {
      oew: pick([sb.oewKg, 'SimBrief'], [adb.emptyKg, 'Airframe DB']),
      mtow: pick([sb.mtowKg, 'SimBrief'], [apd?.takeoff?.mtowKg, 'EUROCONTROL'], [adb.mtowKg, 'Airframe DB']),
      mzfw: pick([sb.mzfwKg, 'SimBrief']),
      mlw: pick([sb.mlwKg, 'SimBrief']),
      maxFuel: pick([sb.maxFuelKg, 'SimBrief'])
    };
  }

  /** Les noms des sources des limites données, sans doublon, dans l'ordre : « SimBrief, EUROCONTROL ». */
  function sourcesOf(limits) {
    return [...new Set(Object.values(limits || {}).filter(Boolean).map(x => x.src))];
  }

  /** La charge du vol : fret (cargoKg) + passagers × PAX_KG (le passager et ses bagages : un forfait). Un des deux donné suffit (0 permis) ;
   *  ni l'un ni l'autre : { kg: null } (aucune charge donnée, rien n'est calculé). */
  function loadOf({
    passengers,
    cargoKg
  } = {}) {
    const ok = v => v !== null && v !== undefined && v !== '' && Number.isFinite(+v) && +v >= 0;
    if (!ok(passengers) && !ok(cargoKg)) return {
      kg: null
    };
    const n = ok(passengers) ? Math.floor(+passengers) : 0,
      c = ok(cargoKg) ? +cargoKg : 0;
    return {
      kg: c + n * PAX_KG,
      passengers: n,
      cargoKg: c
    };
  }

  /** Ce que les entrées permettent : 'noEmpty' sans masse à vide du type (rien n'est calculé), 'noLoad' sans charge donnée (rien n'est
   *  calculé : le devis reste celui d'aujourd'hui), sinon 'ok'. mass = { limits, passengers, cargoKg }. */
  function status(mass) {
    if (!mass?.limits?.oew) return 'noEmpty';
    if (loadOf(mass).kg === null) return 'noLoad';
    return 'ok';
  }

  /** La masse de référence : celle où les débits de la fiche sont justes (la fiche les demande « au poids moyen ») = (MZFW + MTOW) / 2,
   *  quand les deux sont connues et cohérentes ; null sinon. */
  function refMass(limits) {
    const a = limits?.mzfw?.kg,
      b = limits?.mtow?.kg;
    return a > 0 && b > a ? (a + b) / 2 : null;
  }

  /** Les masses du vol (kg) et leurs vérifications. blockKg : le carburant au bloc (alternat compris), taxiKg : le roulage, tripKg : l'étape.
   *  sans carburant = vide + charge ; rampe = sans carburant + bloc ; décollage = rampe − roulage ; atterrissage = décollage − étape.
   *  checks : [{ k: 'zfm' | 'tow' | 'ldw' | 'fuel', kg, limit, src, over }], limit null (et over false) quand la limite est inconnue.
   *  blockKg est ici le carburant À BORD (l'emport choisi, sinon le bloc exigé). */
  function masses({
    limits,
    loadKg,
    blockKg,
    taxiKg,
    tripKg
  }) {
    const zfm = limits.oew.kg + loadKg,
      ramp = zfm + blockKg,
      tow = ramp - taxiKg,
      ldw = tow - tripKg,
      check = (k, kg, lim) => ({
        k,
        kg,
        limit: lim?.kg ?? null,
        src: lim?.src ?? null,
        over: !!lim && kg > lim.kg
      });
    return {
      zfm,
      ramp,
      tow,
      ldw,
      load: loadKg,
      block: blockKg,
      checks: [check('zfm', zfm, limits.mzfw), check('tow', tow, limits.mtow), check('ldw', ldw, limits.mlw), check('fuel', blockKg,
        limits
        .maxFuel)]
    };
  }

  /** Le facteur du débit à la masse m = r × m_ref, au même niveau et à la même vitesse (la physique décidée) : la traînée normalisée par
   *  le poids vaut a·Ve² + b/Ve² ; la partie parasite ne dépend pas du poids, l'induite croît comme le poids au carré. Avec
   *  x = Ve / veMd (veMd : vitesse équivalente de traînée minimale), p = x⁴ / (1 + x⁴) et i = 1 / (1 + x⁴) : traînée(m) / traînée(m_ref)
   *  = p + i × r². Le débit est pris proportionnel à la traînée en palier. r = 1 donne 1. */
  function factor(x, r) {
    const x4 = x ** 4,
      i = 1 / (1 + x4),
      p = x4 / (1 + x4);
    return p + i * r * r;
  }

  /** Le facteur du débit d'attente (réserve finale, approche du dégagement) : à l'attente près de la traînée minimale, x = 1, p = i = 0,5. */
  const holdFactor = r => factor(1, r);

  /** Le carburant brûlé (kg) avant la distance x (NM), d'après un devis déjà fait : la montée (linéaire sur sa distance), puis la croisière
   *  par portion quand le devis la donne tronçon par tronçon (cruise.pieces), sinon répartie à distance égale (palier compris).
   *  SOG-1036 : quand le devis compte un palier imposé au départ (q.levelOffs), la montée ET ce palier finissent au TOC du trait
   *  (levelOffs.tocNm), où la croisière commence, et leur carburant est brûlé avant elle — linéaire sur cette distance, le palier étant
   *  pris dans la montée. Le palier de l'arrivée vient après la croisière : il ne pèse sur aucune portion. */
  function burnProfile(q, toKg) {
    const off = q.levelOffs?.dep,
      cl = toKg((q.climb?.fuel || 0) + (+off?.fuel || 0)),
      cn = (+q.climb?.nm || 0) + (+off?.nm || 0),
      pieces = Array.isArray(q.cruise?.pieces) && q.cruise.pieces.length ? q.cruise.pieces : null,
      cruise = toKg((q.cruise?.fuel || 0) + (q.steps?.fuel || 0)),
      cruiseNm = +q.cruise?.nm || 0;
    return x => {
      if (x <= cn) return cn > 0 ? cl * Math.max(0, x) / cn : 0;
      if (pieces) {
        let b = cl;
        for (const p of pieces) {
          if (x >= p.nm1) b += toKg(p.fuel);
          else if (x > p.nm0) b += toKg(p.fuel) * (x - p.nm0) / (p.nm1 - p.nm0);
        }
        return b;
      }
      return cl + (cruiseNm > 0 ? cruise * Math.min(1, (x - cn) / cruiseNm) : 0);
    };
  }

  /** FuelModel.quote autour du point fixe de la masse (voir l'en-tête). input.mass (voir ci-dessous) ; input.massExtra === 0 : sans le
   *  carburant du dégagement (la série des niveaux) ; ctx.extra(q) → le carburant du dégagement (unité de la fiche) ou null.
   *  input.mass = { limits, passengers, cargoKg, loadedFuel } : loadedFuel (unité de la fiche, facultatif) est l'emport choisi par le pilote ;
   *  absent, le carburant à bord est le bloc exigé. Avec lui : décollage = sans carburant + emport − roulage.
   *  Le devis rendu porte q.mass = { kg: masses, limits, corr: { state, depart, arrive, ref, holdFactor }, passes } quand les masses sont
   *  calculées ; sinon c'est le devis de FuelModel, tel quel. */
  function quote(M, input, ctx = {}) {
    const q0 = M.quote(input),
      m0 = input?.mass,
      load = loadOf(m0),
      m = m0 ? {
        ...m0,
        loadKg: load.kg
      } : null;
    if (!q0 || !q0.hasFuel || !m || status(m) !== 'ok') return q0;
    const unit = input.sheet?.unit || 'kg',
      toKg = v => M.convertFuel(+v || 0, unit, 'kg'),
      perf = input.perf,
      ref = refMass(m.limits),
      model = perf && perf.veMd > 0 && typeof perf.atm === 'function',
      state = !ref ? 'noRef' : !model ? 'noModel' : 'on',
      // le carburant du dégagement : ajouté au bloc par l'écran après le devis, mais déjà à bord au décollage
      extra = input.massExtra === 0 || !ctx.extra ? 0 : toKg(ctx.extra(q0) || 0),
      zfm = m.limits.oew.kg + m.loadKg,
      // le bloc exigé (dégagement compris) et le carburant à bord : l'emport du pilote s'il en donne un, sinon le bloc exigé
      blockOf = q => toKg(q.block) + extra,
      loaded = m.loadedFuel !== null && m.loadedFuel !== undefined && m.loadedFuel !== '' && Number.isFinite(+m.loadedFuel) && +m
      .loadedFuel >= 0 ?
      toKg(m.loadedFuel) : null,
      onBoard = q => loaded ?? blockOf(q),
      /** Le rapport Ve / veMd d'une croisière à la vitesse vraie tas au niveau ft : Ve = TAS × √σ (la conversion du modèle). */
      xOf = (ft, tas) => tas * Math.sqrt(perf.atm(ft).sigma) / perf.veMd;
    let q = q0,
      block = onBoard(q0),
      passes = 0;
    if (state === 'on')
      while (passes < MAX_PASSES) {
        const tow = zfm + block - toKg(q.taxi),
          ldw = tow - toKg(q.trip),
          burn = burnProfile(q, toKg),
          qn = M.quote({
            ...input,
            massFx: {
              // la masse d'une portion : celle du milieu (décollage − carburant brûlé avant elle)
              cruise: seg => factor(xOf(seg.ft, seg.tas), (tow - burn((seg.nm0 + seg.nm1) / 2)) / ref),
              reserve: holdFactor(ldw / ref)
            }
          }),
          bn = onBoard(qn),
          moved = Math.abs(bn - block) / Math.max(1, block);
        q = qn;
        block = bn;
        passes++;
        if (moved < EPS) break;
      }
    const need = blockOf(q),
      kg = masses({
        limits: m.limits,
        loadKg: m.loadKg,
        blockKg: block,
        taxiKg: toKg(q.taxi),
        tripKg: toKg(q.trip)
      });
    // les drapeaux que l'écran colore : l'emport plus faible que le bloc exigé ; le carburant (emport, sinon bloc exigé) au-dessus de la capacité
    const caps = [m.limits.maxFuel?.kg, +input.sheet?.usableFuel > 0 ? toKg(input.sheet.usableFuel) : null].filter(v => v > 0),
      cap = caps.length ? Math.min(...caps) : null; // le plus petit des deux connus (comme load.js capOf)
    let corr = {
      state,
      ref
    };
    if (state === 'on') {
      const tas = +q.cruise?.tas > 0 ? +q.cruise.tas : 0,
        top = kg.tow - toKg(q.climb?.fuel || 0),
        end = kg.ldw + toKg(q.descent?.fuel || 0);
      corr = {
        ...corr,
        // l'écart du débit de croisière à la masse du début et de la fin de la croisière, par rapport au débit de la fiche
        depart: factor(xOf(q.levelFt, tas), top / ref) - 1,
        arrive: factor(xOf(q.endFt ?? q.levelFt, tas), end / ref) - 1,
        holdFactor: holdFactor(kg.ldw / ref)
      };
    }
    q.mass = {
      kg,
      load,
      limits: m.limits,
      corr,
      passes,
      requiredKg: need,
      short: loaded !== null && loaded < need - 0.5,
      overCapacity: cap !== null && Math.max(loaded ?? 0, need) > cap
    };
    return q;
  }

  window.FuelMass = {
    PAX_KG,
    limitsOf,
    sourcesOf,
    loadOf,
    status,
    refMass,
    masses,
    factor,
    holdFactor,
    burnProfile,
    quote
  };
})();
