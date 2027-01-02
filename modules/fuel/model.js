// les valeurs du modèle quand la fiche n'en donne pas : celles du cadre, une seule fois (SOG-0927, frame/lib/vertical_path.js)
import {
  tasFromIas,
  VERTICAL_DEFAULTS
} from '../../frame/lib/vertical_path.js'; // SOG-0928 : la seule conversion Badin → vitesse vraie, celle du cadre
import './policy.js'; // les règles de la réserve de route et du supplément (window.FuelPolicy) : le devis les appelle

(() => {
  'use strict';
  // V3 fuel — modèle pur du devis carburant (modules/fuel/SPEC.md). Repris de la V2 (apps/planner/flight_planner.js :
  // convertFuel, windComponent, finiteProfileNumber, normalize, interpRange, cruiseSource, modelProfile, calculate) :
  // même arithmétique, mais tout ce que la page V2 lisait dans ses champs (distance, niveau, vent, roulage, réserve,
  // contingence, saisie du vol, base des types, fiche EUROCONTROL) est passé en entrée. Ni DOM, ni stockage, ni texte
  // d'interface : les libellés et les formats sont ceux du module (index.js) et du frame.
  // Dépend de window.FlightPerfModel (modules/fuel/performance_model.js, copie de la V2) pour le modèle calibré.
  // API (window.FuelModel) :
  //   KG_PER_LB, KMH_PER_KT, M_PER_FT, KM_PER_NM, SM_PER_NM, convertFuel(v, from, to), convertSpeed(v, from, to) (kt, kmh),
  //   convertAlt(v, from, to) (ft, m), convertDist(v, from, to) (NM, km, SM), windComponent(track, from, speed), finite(v), normalizeSheet(sheet, name),
  //   windTriangle(tas, course, from, speed) → { gs, wcaDeg, headKt, crossKt } (SOG-0928) ; groundSpeed(tas, course, from, speed) la lit,
  //   interpRange(curve, rpm, altFt), cruiseSource({ sheet, altFt, entryKg, apd, simbrief, estimate, pollSchumann }),
  //   modelSheet(sheet, source, apd), perfModel(sheet, source, { apd, db, dIsa }), perfGaps(sheet, source, { apd }),
  //   quote(input) → devis (voir quote).
  if (window.FuelModel) return;
  const KG_PER_LB = 0.45359237,
    KMH_PER_KT = 1.852, // 1 kt = 1.852 km/h (1 NM = 1.852 km exactly)
    M_PER_FT = 0.3048,
    KM_PER_NM = 1.852,
    SM_PER_NM = 1.150779, // statute miles in a nautical mile
    // quantité de chaque unité pour une unité de base du modèle (kt, ft, NM) ; le modèle garde toujours ces unités,
    // la conversion vers l'unité affichée (et retour, à la saisie) appartient à l'écran
    UNIT_PER_BASE = {
      speed: {
        kt: 1,
        kmh: KMH_PER_KT
      },
      alt: {
        ft: 1,
        m: M_PER_FT
      },
      dist: {
        NM: 1,
        km: KM_PER_NM,
        SM: SM_PER_NM
      }
    };

  /** Convertit une quantité de carburant entre kg et lb (from → to) ; inchangée si l'unité est la même ou absente. */
  function convertFuel(value, from, to) {
    if (!Number.isFinite(value) || !from || !to || from === to) return value;
    return from === 'kg' ? value / KG_PER_LB : value * KG_PER_LB;
  }
  /** Convertit v d'une unité à l'autre d'une grandeur de UNIT_PER_BASE ; inchangé si les unités sont égales, absentes ou
   *  inconnues, ou si v n'est pas un nombre fini. */
  function convertUnit(kind, value, from, to) {
    const t = UNIT_PER_BASE[kind];
    if (!Number.isFinite(value) || !from || !to || from === to || !(from in t) || !(to in t)) return value;
    return value / t[from] * t[to];
  }
  /** Vitesse entre kt et kmh (from → to). */
  const convertSpeed = (value, from, to) => convertUnit('speed', value, from, to);
  /** Altitude (ou hauteur) entre ft et m. */
  const convertAlt = (value, from, to) => convertUnit('alt', value, from, to);
  /** Distance entre NM, km et SM. */
  const convertDist = (value, from, to) => convertUnit('dist', value, from, to);
  /** Composante de vent sur la route (kt ; positive = arrière) : route vraie, direction d'où vient le vent, vitesse. */
  const windComponent = (track, from, speed) => speed * Math.cos((from - track) * Math.PI / 180) * -1;
  /** Le triangle des vitesses d'un tronçon (SOG-0281, rendu entier par SOG-0928) : tas (kt), course : la route vraie du tronçon (sa
   *  loxodromie), from, speed : le vent (d'où il vient, kt). → { gs : la vitesse sol (kt), wcaDeg : la correction de dérive (degrés, positive à
   *  droite : le cap vrai à tenir est course + wcaDeg), headKt : la composante de face (positive de face), crossKt : la composante de travers
   *  (positive venue de la droite) }. Sans vent (from ou speed absent ou pas un nombre) : la TAS, sans correction ; sans TAS : null. Un
   *  travers plus fort que la TAS est borné (la correction s'arrête à 90°). Le SEUL triangle des vitesses : le devis, le plan de
   *  progression et le plan de navigation de la Carte (quote.nav) le lisent. */
  const windTriangle = (tas, course, from, speed) => {
    const t = +tas || 0;
    if (!(t > 0)) return null;
    if (from === null || from === undefined || speed === null || speed === undefined || !Number.isFinite(+from) || !Number.isFinite(+
        speed)) return {
      gs: t,
      wcaDeg: 0,
      headKt: 0,
      crossKt: 0
    };
    const r = (+from - +course) * Math.PI / 180,
      head = +speed * Math.cos(r),
      cross = +speed * Math.sin(r),
      s = Math.max(-1, Math.min(1, cross / t));
    return {
      gs: t * Math.cos(Math.asin(s)) - head,
      wcaDeg: Math.asin(s) * 180 / Math.PI,
      headKt: head,
      crossKt: cross
    };
  };
  /** Vitesse sol d'un tronçon (kt) : celle de windTriangle, 80 kt au moins (la règle du devis) ; sans TAS : 80. La SEULE fonction du temps
   *  d'un tronçon : le devis et le plan de progression la lisent. */
  const groundSpeed = (tas, course, from, speed) => {
    const w = windTriangle(tas, course, from, speed);
    return w ? Math.max(80, w.gs) : 80;
  };
  /** La croisière découpée par niveau et par tronçon (SOG-0281) : segs [{ nm0, nm1, tas, ff }] (les portions de croisière à leur niveau),
   *  legs [{ nm0, nm1, course, wind: { dirDeg, speedKt } | null }] (les tronçons du chemin, sur la même échelle de distance), fallback : le
   *  vent du vol (un tronçon sans vent lu le prend ; sans lui, sans vent). → [{ nm0, nm1, leg, tas, gs, min, fuel }] dans l'ordre.
   *  cruiseAt(ft, isaDev) → { tas, ff } | null (facultatif) : la croisière à l'écart ISA d'un tronçon (legs[].isaDev, sa température prévue),
   *  quand le tronçon en porte un ; null ou absent : la TAS et le débit du niveau, ceux du vol.
   *  fx(portion { nm0, nm1, ft, tas }) → facteur de masse du débit de cette portion (facultatif : modules/fuel/mass.js). */
  function cruisePieces(segs, legs, fallback = null, cruiseAt = null, fx = null) {
    const ok = w => w && Number.isFinite(+w.dirDeg) && Number.isFinite(+w.speedKt),
      out = [];
    for (const g of segs || [])
      for (let i = 0; i < (legs || []).length; i++) {
        const L = legs[i],
          a = Math.max(+g.nm0, +L.nm0),
          b = Math.min(+g.nm1, +L.nm1);
        if (!(b > a)) continue;
        const pc = cruiseAt && finite(L.isaDev) ? cruiseAt(g.ft, +L.isaDev) : null,
          tas = pc ? pc.tas : g.tas,
          ff = pc ? pc.ff : g.ff,
          w = ok(L.wind) ? L.wind : ok(fallback) ? fallback : null,
          gs = groundSpeed(tas, +L.course || 0, w ? +w.dirDeg : null, w ? +w.speedKt : null);
        out.push({
          nm0: a,
          nm1: b,
          leg: i,
          tas,
          gs,
          min: (b - a) / gs * 60,
          // masse (FuelMass) : le débit de la portion, corrigé de la masse à son milieu ; sans correction, le calcul d'avant
          fuel: (b - a) / gs * (ff || 0) * (fx ? fx({
            nm0: a,
            nm1: b,
            ft: g.ft,
            tas
          }) : 1),
          ...(pc ? {
            isa: finite(L.isaMean) ? +L.isaMean : +L.isaDev // l'écart ISA du tronçon : ce qui a servi, et de quoi le dire
          } : {})
        });
      }
    return out.sort((x, y) => x.nm0 - y.nm0);
  }
  /** Vrai si v est un nombre fini non vide (chaîne numérique acceptée). */
  const finite = v => v !== null && v !== undefined && String(v).trim() !== '' && Number.isFinite(Number(v));

  /** Fiche normalisée (copie de normalize de la V2) : identifiant, nom, unité, phases, roulage, TOD, table RPM. */
  function normalizeSheet(p, name = 'sheet') {
    p.id = p.id || p.icao || name.replace(/\.[^.]+$/, '');
    p.name = p.name || p.aircraft || p.id;
    p.unit = p.unit || 'kg';
    p.cruise = p.cruise || {};
    p.climb = p.climb || {};
    p.descent = p.descent || {};
    p.taxi = p.taxi || {};
    p.tod = p.tod || {
      gradientFtPerNm: 300,
      bufferNm: 5
    };
    p.rpmFuelCurve = (p.rpmFuelCurve || []).map(x => ({
      ...x,
      _rowId: x._rowId || (globalThis.crypto?.randomUUID?.() || String(Math.random()).slice(2))
    }));
    return p;
  }

  /** Plage de débit { min, nominal, max } lue dans la table RPM au régime rpm (table de l'altitude altFt si la table en
   *  a plusieurs, FlightPerfModel.mapAt) ; null sans table ou sans régime. */
  function interpRange(curve, rpm, h) {
    if (Number.isFinite(h) && window.FlightPerfModel?.mapAt) curve = window.FlightPerfModel.mapAt(curve, h);
    const c = [...curve].filter(p => Number.isFinite(p.rpm) && [p.fuelFlowMin, p.fuelFlowPerHour, p.fuelFlowMax].some(Number.isFinite))
      .sort((a, b) => a.rpm - b.rpm);
    if (!c.length || !Number.isFinite(rpm)) return null;
    /** Plage de la ligne k : la règle de repli unique du modèle de performances (sans nominal, le milieu de la plage ; K2882). */
    const at = k => window.FlightPerfModel.flowRange(c[k]);
    if (rpm <= c[0].rpm) return at(0);
    if (rpm >= c.at(-1).rpm) return at(c.length - 1);
    for (let i = 1; i < c.length; i++)
      if (rpm <= c[i].rpm) {
        const a = c[i - 1],
          b = c[i],
          t = (rpm - a.rpm) / (b.rpm - a.rpm),
          va = at(i - 1),
          vb = at(i);
        return {
          min: va.min + t * (vb.min - va.min),
          nominal: va.nominal + t * (vb.nominal - va.nominal),
          max: va.max + t * (vb.max - va.max)
        };
      }
    return null;
  }

  /** Ce que la table RPM a servi à lire au régime rpm et au niveau h (SOG-0028, « Source ») : les deux courbes d'altitude qui encadrent
   *  h (les lignes de même altFt ; une seule quand h est hors des altitudes de la table ; aucune quand la table n'a pas deux altitudes :
   *  la même règle que FlightPerfModel.mapAt), puis les deux régimes de la table qui encadrent rpm (un seul hors de la table ou sur une
   *  ligne). { alts: [a0, a1] | [a] | [], rpms: [r0, r1] | [r] } ; null sans ligne valide. Lecture seule : le calcul ne change pas. */
  function mapUsed(curve, rpm, h) {
    const num = v => v === null || v === undefined || v === '' ? NaN : +v,
      rows = (Array.isArray(curve) ? curve : []).filter(r => r && Number.isFinite(num(r.rpm)) && [r.fuelFlowMin, r.fuelFlowPerHour, r
        .fuelFlowMax
      ].some(v => Number.isFinite(num(v)))),
      alts = [...new Set(rows.map(r => num(r.altFt)).filter(Number.isFinite))].sort((a, b) => a - b);
    if (!rows.length || !Number.isFinite(rpm)) return null;
    let used = [];
    if (alts.length >= 2 && Number.isFinite(h)) {
      const hh = Math.min(alts.at(-1), Math.max(alts[0], h));
      let k = 1;
      while (k < alts.length - 1 && alts[k] < hh) k++;
      used = hh === alts[k - 1] ? [alts[k - 1]] : hh === alts[k] ? [alts[k]] : [alts[k - 1], alts[k]];
    }
    const rpms = [...new Set((used.length ? rows.filter(r => !Number.isFinite(num(r.altFt)) || used.includes(num(r.altFt))) : rows)
        .map(r => num(r.rpm)))].sort((a, b) => a - b),
      lo = rpms.filter(r => r <= rpm).at(-1),
      hi = rpms.find(r => r >= rpm);
    return {
      alts: used,
      rpms: lo === undefined ? [hi] : hi === undefined || lo === hi ? [lo] : [lo, hi]
    };
  }

  /** Le débit de la table RPM au régime rpm, seulement quand la table le lit vraiment (SOG-0053) : deux lignes chiffrées qui
   *  encadrent le régime, ou une ligne à ce régime même (mapUsed). Une table qui ne l'encadre pas (une seule ligne chiffrée, un régime
   *  au-delà de ses lignes, une autre référence de puissance : N1 % contre rpm) ne prolonge jamais sa ligne extrême à la place du débit
   *  saisi de la fiche : null, et le débit de la phase s'applique. */
  function tableAt(curve, rpm, h) {
    const m = interpRange(curve, rpm, h),
      u = m ? mapUsed(curve, rpm, h) : null;
    return m && u && (u.rpms.length === 2 || u.rpms[0] === rpm) ? m : null;
  }

  /** Consommation et TAS de croisière retenues pour une fiche, avec leur origine (cruiseSource de la V2). Entrées :
   *  sheet (fiche normalisée) ; altFt (niveau du plan) ; entryKg (saisie du vol, kg/h, qui remplace la fiche) ; apd
   *  (fiche EUROCONTROL du type, aerodb) ; simbrief (apd.simbrief) ; estimate (aerodb.aircraft().estimate(codes)) ;
   *  pollSchumann(altFt, mach | null, tasKt | null) → { kg, massKg, how, mach } | null (facultatif). Ordre : saisie,
   *  fiche (table RPM au régime de croisière, sinon débit), puis Poll-Schumann, SimBrief (≈ hors précision « high »),
   *  estimation (≈). TAS : fiche, EUROCONTROL, SimBrief, estimation, 300 kt. Sortie : { ff (unité de la fiche) | null,
   *  kind, approx, profileFF, auto, est, tas, tasKind }. */
  function cruiseSource({
    sheet: pr,
    altFt = 0,
    entryKg = 0,
    apd = null,
    simbrief: sb = null,
    estimate: est = null,
    pollSchumann = null
  } = {}) {
    if (!pr) return {
      ff: null,
      kind: null,
      approx: false,
      profileFF: null,
      auto: null,
      est: null,
      tas: null,
      tasKind: null
    };
    const u = pr.unit || 'kg',
      cr = pr.cruise || {},
      alt = Math.max(0, +altFt || 0),
      rpm = finite(cr.rpmNominal) ? Number(cr.rpmNominal) : null,
      map = rpm !== null ? tableAt(pr.rpmFuelCurve || [], rpm, alt) : null,
      own = +cr.fuelFlowPerHour > 0 ? +cr.fuelFlowPerHour : null,
      profileFF = map?.nominal > 0 ? map.nominal : own,
      isaA = h => window.FlightPerfModel.isa(h).a;
    const sbTas = +sb?.speedKt > 0 ? +sb.speedKt : +sb?.mach > 0 ? +sb.mach * isaA(alt) : 0;
    // la TAS des lignes de la table (tasKt, SOG-0028 (4)), lue par la même règle que le débit (tableAt : deux lignes qui encadrent le
    // régime, ou une ligne à ce régime, à la courbe du niveau) ; sinon la TAS de croisière de la fiche
    const tasRows = (pr.rpmFuelCurve || []).filter(r => +r?.tasKt > 0).map(r => ({
        rpm: r.rpm,
        altFt: r.altFt,
        fuelFlowPerHour: +r.tasKt
      })),
      tasMap = rpm !== null && tasRows.length ? tableAt(tasRows, rpm, alt) : null;
    const [tas, tasKind] = tasMap?.nominal > 0 ? [tasMap.nominal, 'map'] : +cr.tasKt > 0 ? [+cr.tasKt, 'profile'] : +apd?.cruise?.tasKt >
      0 ? [+apd.cruise.tasKt, 'apd'] : sbTas > 0 ? [
        sbTas, 'simbrief'
      ] : est?.tasKt > 0 ? [est.tasKt, 'estimate'] : [null,
        null
      ]; // l'ergonome, 14/12 : aucune vitesse inventée (l'ancien défaut de 300 kt), « absente »
    let auto = null;
    if (pollSchumann && alt > 0) {
      // Mach tiré de la TAS connue (fiche, EUROCONTROL, SimBrief), sinon Mach de conception du modèle
      const known = ['profile', 'apd', 'simbrief'].includes(tasKind),
        r = pollSchumann(alt, known ? tas / isaA(alt) : null, known ? tas : null);
      if (r) auto = {
        kg: r.kg,
        kind: 'ps',
        approx: false,
        ps: {
          ...r,
          alt
        }
      };
    }
    if (!auto && +sb?.fuelflowKgh > 0) auto = {
      kg: +sb.fuelflowKgh,
      kind: 'simbrief',
      approx: sb.accuracy !== 'high'
    };
    if (!auto && est?.kgPerHour > 0) auto = {
      kg: est.kgPerHour,
      kind: 'estimate',
      approx: true
    };
    if (auto) auto.ff = convertFuel(auto.kg, 'kg', u);
    const [ff, kind, approx] = entryKg > 0 ? [convertFuel(entryKg, 'kg', u), 'entry', false] : profileFF ? [profileFF, map?.nominal > 0 ?
      'map' : 'profile', false
    ] : auto ? [auto.ff, auto.kind, auto.approx] : [null, null, false];
    return {
      ff,
      kind,
      approx,
      profileFF,
      auto,
      est,
      tas,
      tasKind,
      // la table RPM lue (SOG-0028) : le régime de croisière et ce qui l'encadre, dit par « Source »
      used: kind === 'map' ? {
        rpm,
        ...mapUsed(pr.rpmFuelCurve || [], rpm, alt)
      } : null
    };
  }

  /** SOG-0928 : les vitesses d'une phase de la fiche complétée (montée ou descente) pour le plan de navigation : { tasKt : la TAS qui a fait le
   *  temps, iasKt : la Vi à tenir (celle de la fiche, sinon de la fiche EUROCONTROL que modelSheet y a mise ; null sans elle), tasFrom : d'où
   *  vient la TAS ('model' : le modèle de performances ; 'ias' : la Vi convertie ; 'sheetTas' : la TAS de la fiche ; 'default' : celle de
   *  VERTICAL_DEFAULTS) }. */
  function phaseSpeeds(phase, tasKt, modelled) {
    const ias = +phase?.iasKt > 0 ? +phase.iasKt : null;
    return {
      tasKt: Number.isFinite(+tasKt) && +tasKt > 0 ? +tasKt : null,
      iasKt: ias,
      tasFrom: modelled ? 'model' : +phase?.tasKt > 0 ? 'sheetTas' : ias ? 'ias' : 'default'
    };
  }
  /** Vitesse vraie (kt) d'une phase de la fiche complétée (montée ou descente : { tasKt, iasKt }) : sa TAS ; sinon son Badin (celui de
   *  la fiche, ou celui de la fiche EUROCONTROL que modelSheet y a mis) converti en TAS à meanFt, l'altitude moyenne de la phase, par
   *  tasFromIas du cadre (vitesse conventionnelle, compressibilité comprise, atmosphère standard) ; sinon fallback. SOG-0928 : la conversion
   *  Badin ↔ vitesse vraie du dépôt est celle du cadre, dans les deux sens (la Vi du plan de navigation en vient aussi) ; FlightPerfModel.tasOf
   *  reste la vitesse équivalente de la physique du modèle de performances, qui ne lit pas un Badin de fiche. */
  function phaseTas(phase, meanFt, fallback) {
    if (+phase?.tasKt > 0) return +phase.tasKt;
    const ias = +phase?.iasKt;
    return ias > 0 ? tasFromIas(ias, Math.max(0, +meanFt || 0)) ?? fallback : fallback;
  }

  /** Fiche passée au modèle de performances (modelProfile de la V2) : croisière complétée par la consommation et la TAS
   *  retenues (source) quand il lui en manque ou qu'une saisie du vol la remplace ; montée et descente complétées par
   *  la fiche EUROCONTROL quand la fiche ne les donne pas. Copie superficielle : la fiche n'est pas modifiée. */
  function modelSheet(sheet, s, apd = null) {
    if (!sheet) return sheet;
    const cr = sheet.cruise || {},
      cl = sheet.climb || {},
      de = sheet.descent || {},
      aCl = apd?.climb150 || apd?.climbInitial || null,
      aDe = apd?.descent || null,
      ownFF = +cr.fuelFlowPerHour > 0,
      ownTas = +cr.tasKt > 0,
      fillCl = !!aCl && (!(+cl.iasKt > 0) || !(Math.abs(+cl.rateFpm) > 0)),
      fillDe = !!aDe && !(Math.abs(+de.rateFpm) > 0);
    if (s?.kind !== 'entry' && s?.tasKind !== 'map' && ownFF && ownTas && !fillCl && !fillDe) return sheet;
    return {
      ...sheet,
      cruise: {
        ...cr,
        tasKt: s?.tasKind === 'map' ? s.tas : ownTas ? +cr.tasKt : s?.tas, // la TAS de la table, quand elle la donne (SOG-0028 (4))
        fuelFlowPerHour: s?.kind === 'entry' || !ownFF ? s?.ff : +cr.fuelFlowPerHour
      },
      climb: fillCl ? {
        ...cl,
        iasKt: +cl.iasKt > 0 ? +cl.iasKt : +aCl.iasKt || cl.iasKt,
        rateFpm: Math.abs(+cl.rateFpm) > 0 ? +cl.rateFpm : +aCl.rocFpm || cl.rateFpm
      } : cl,
      descent: fillDe ? {
        ...de,
        rateFpm: -Math.abs(+aDe.rodFpm || 0) || de.rateFpm,
        iasKt: +de.iasKt > 0 ? +de.iasKt : +aDe.iasKt || de.iasKt
      } : de
    };
  }

  /** Modèle de performances calibré (FlightPerfModel.create) de la fiche complétée ; null s'il ne peut pas être fait
   *  (TAS ou débit de croisière manquants). db : { CODE: { description } } pour la motorisation (aerodb), dIsa : écart
   *  ISA (°C, borné à ±60). */
  function perfModel(sheet, source, {
    apd = null,
    db = null,
    dIsa = 0
  } = {}) {
    try {
      return window.FlightPerfModel.create(modelSheet(sheet, source, apd), {
        db,
        dIsa: Math.max(-60, Math.min(60, +dIsa || 0)),
        apd
      });
    } catch {
      return null;
    }
  }

  /** Ce qui manque à la fiche pour le modèle de performances (sheet_gaps.js, l'ergonome 14/12) : les chemins que FlightPerfModel refuse
   *  (son erreur `fields`, « cruise.tasKt », « cruise.fuelFlowPerHour »), sur la fiche complétée comme perfModel ; [] s'il se fait. */
  function perfGaps(sheet, source, {
    apd = null
  } = {}) {
    try {
      window.FlightPerfModel.create(modelSheet(sheet, source, apd), {
        apd
      });
      return [];
    } catch (e) {
      return Array.isArray(e?.fields) ? e.fields.slice() : [];
    }
  }

  /** Devis carburant (calculate de la V2, sans la page). Entrées :
   *  sheet (fiche normalisée), source (cruiseSource), perf (perfModel ou null), apd (EUROCONTROL, pour les varios de
   *  repli et la MTOW), distanceNm, levelFt (niveau retenu, épingle comprise), trackDeg, wind { dirDeg, speedKt }
   *  (direction et vitesse connues : vent connu ; vitesse seule : fourchette ±vitesse ; rien : fourchette
   *  ±sheet.typicalWindKt, 25 kt par défaut), taxiMin, reserveMin, contingencyPct, contingencyMinHoldMin (5 : policy.js), extraFuel (le
   *  supplément du vol), climbLaw (loi de montée réglée, perf.manualLaw…, facultative), takeoffMass (unité de la fiche, facultative), mtowKg, steps (paliers facultatifs :
   *  [{ nm, ft }], le niveau pris à nm NM du départ et tenu jusqu'au palier suivant ; le vol part au niveau retenu), massFx
   *  (facultatif, rien sans masse : modules/fuel/mass.js) { cruise(portion { nm0, nm1, ft, tas }) → facteur du débit de croisière de cette
   *  portion, reserve → facteur du débit de la réserve finale } ; montée et descente ne sont pas corrigées.
   *  Carburants dans l'unité de la fiche. Sortie : { hasFuel, approx, windKnown, wc, low, high, levelFt, endFt, ceiling,
   *  climb, cruise, descent ({ min, nm, ff, fuel, map }), cruise.fuelLow / fuelHigh, steps ({ min, nm, fuel, levels }
   *  ou null), taxi, trip, tripLow, tripHigh (SOG-0553 : l'étape aux bornes de la fourchette de vent), contingency (contingencyRule 'pct' | 'hold', contingencyPctFuel, contingencyHoldFuel),
   *  reserve, extra, block, blockLow, blockHigh, minutes, lawUsed, lawFailed (le début de descente est descent.nm : SOG-0927, Q-0383),
   *  landingMass, overMtow, levelOffs (SOG-1036) }. Sans palier, le devis est celui d'un niveau unique. */
  function quote(input) {
    const {
      sheet,
      source: src = {},
      perf = null,
      apd = null,
      distanceNm = 0,
      levelFt = 0,
      trackDeg = 0,
      wind = null,
      taxiMin = 0,
      reserveMin = 0,
      contingencyPct = 0,
      // policy.js : la réserve de route ne descend pas sous ces minutes d'attente (0 : aucun minimum, pour un devis de dégagement) et le
      // supplément de ce vol (unité de la fiche), ajouté au bloc après la réserve finale
      contingencyMinHoldMin = window.FuelPolicy.CONTINGENCY_MIN_HOLD_MIN,
      extraFuel = 0,
      sources =
      null, // d'où viennent la réserve finale, le pourcentage et le supplément (policy.js) : rendus tels quels, pour que le devis les dise
      holds = [], // le temps sur zone par point (CONCEPTION 11/11 § 1 bis) : [{ id, min, max, count (minutes comptées), ft }]
      climbLaw = null,
      takeoffMass = 0,
      mtowKg = 0,
      steps = null,
      massFx = null,
      // SOG-0281 : les tronçons du chemin [{ nm0, nm1, course, wind, isaDev, isaMean }] sur l'échelle de distanceNm ; sans eux, un seul cap (trackDeg) ;
      // isaDev : l'écart ISA de la température prévue du tronçon (météo réelle seulement), isaMean : le même, pour le dire
      legs = null,
      // perfAt(dIsa) → modèle de performances à cet écart ISA (le module le tient dans le cache borné de performance_model.js) ; absent : la
      // croisière de tous les tronçons est celle du modèle du vol, un seul écart (la courbe de décision des niveaux ne le donne pas)
      perfAt = null,
      // SOG-1036 : les paliers que les contraintes des procédures imposent au chemin montré (level_offs.js les lit sur le trait de frame/lib/vertical_path.js) :
      // { dep: [{ ft, nm }] (sous un plafond de SID, dans la montée), arr: [{ ft, nm }] (sous une contrainte de STAR, dans la descente) } ; rien sans contrainte
      levelOffs = null
    } = input || {};
    // sans vitesse vraie de croisière lue (fiche, table, catalogue, SimBrief, estimation), pas de devis : aucun temps n'est inventé
    // (l'ergonome, 14/12 ; sheet_gaps.js dit le champ manquant)
    if (!sheet || !(+src.tas > 0)) return null;
    const D = +distanceNm || 0,
      alt = +levelFt || 0,
      hasFuel = src.ff > 0,
      tas = src.tas;
    // vent : connu (direction et vitesse), sinon fourchette sur la composante route
    const windKnown = finite(wind?.dirDeg) && finite(wind?.speedKt);
    let wc = 0,
      low = 0,
      high = 0;
    if (windKnown) {
      wc = windComponent(+trackDeg || 0, +wind.dirDeg, +wind.speedKt);
      low = high = wc;
    } else {
      const band = finite(wind?.speedKt) ? Math.abs(+wind.speedKt) : (sheet.typicalWindKt ?? 25);
      low = -band;
      high = band;
    }
    /** Régime nominal d'une phase et débit lu dans la table RPM ({ rpm, map, ff }), sinon débit de la phase. */
    const mappedPhase = name => {
      const phase = sheet[name] || {},
        rpm = finite(phase.rpmNominal) ? Number(phase.rpmNominal) : null,
        map = rpm !== null ? tableAt(sheet.rpmFuelCurve || [], rpm, name === 'cruise' ? alt : alt / 2) : null;
      return {
        rpm,
        map,
        ff: map?.nominal ?? (+phase.fuelFlowPerHour > 0 ? +phase.fuelFlowPerHour : null)
      };
    };
    const climbPhase = mappedPhase('climb'),
      cruisePhase = mappedPhase('cruise'),
      descentPhase = mappedPhase('descent');
    // montée et croisière : modèle calibré (loi de montée réglée si elle atteint le niveau), sinon valeurs de la fiche
    const lawClimb = perf && climbLaw && alt > 0 ? perf.climbTo(Math.min(alt, perf.ceiling), {
        speed: climbLaw
      }) : null,
      pClimb = lawClimb || (perf && alt > 0 ? perf.climbTo(Math.min(alt, perf.ceiling)) : null);
    // paliers : niveaux successifs { nm (depuis le départ), ft }, le premier au niveau retenu ; seuls les changements
    // comptent, et seulement entre le départ et l'arrivée
    const levels = [{
      nm: 0,
      ft: alt
    }];
    for (const st of (Array.isArray(steps) ? steps : []).filter(x => +x?.nm > 0 && +x.nm < D && +x?.ft > 0).sort((a, b) =>
        a.nm - b.nm))
      if (+st.ft !== levels.at(-1).ft) levels.push({
        nm: +st.nm,
        ft: +st.ft
      });
    const endFt = levels.at(-1).ft;
    const mpf = modelSheet(sheet, src, apd),
      DEF = VERTICAL_DEFAULTS,
      climbRate = Math.abs(+mpf.climb?.rateFpm) || DEF.climb.rateFpm,
      descentRate = Math.abs(+mpf.descent?.rateFpm) || DEF.descent.rateFpm,
      // vitesses vraies de la montée (jusqu'au niveau retenu) et de la descente (depuis le dernier niveau), à mi-hauteur de la phase
      climbTas = phaseTas(mpf.climb, alt / 2, DEF.climb.tasKt),
      descentTas = phaseTas(mpf.descent, endFt / 2, DEF.descent.tasKt),
      climbMin = pClimb ? pClimb.minutes : alt / climbRate,
      descentMin = endFt / descentRate,
      climbNm = pClimb ? pClimb.nm : climbTas * climbMin / 60,
      descentNm = descentTas * descentMin / 60;
    /** Carburant d'une phase : durée (min) × débit horaire. */
    const phaseFuel = (mins, ff) => mins / 60 * (ff || 0);
    const cruiseFF = hasFuel ? src.ff : 0,
      climbFF = climbPhase.ff ?? cruiseFF,
      descentFF = descentPhase.ff ?? (cruiseFF * .45);
    /** Montée modélisée jusqu'à h (ft), sous le plafond ; null sans modèle. */
    // SOG-1036 (l'ergonome, 1 janv. 2027 : là où une valeur manque, le devis prend le côté qui consomme le plus ET le dit ; aucune valeur inventée). Un palier
    // du départ : à la vitesse indiquée de MONTÉE de la fiche (une montée interrompue, pas une croisière ; aucune règle de 250 kt ajoutée), au débit du modèle à
    // cette vitesse, gaz réduits pour tenir le palier (manualLaw à vario nul, régime de montée compris) ; le modèle manque, ou dit le palier non tenu à cette
    // vitesse (vario hors de ± 50 ft/min) : le débit de MONTÉE de la fiche pendant la durée du palier — by 'climbFlow', que le devis dit. Un palier de l'arrivée :
    // la croisière du modèle à cette altitude, sinon celle de la source — le devis le dit. Air calme, comme la montée et la descente. Entrée bornée.
    const offRows = (list, dep) => (Array.isArray(list) ? list : []).filter(o => +o?.ft > 0 && +o?.nm > .05 && +o.nm < D).slice(0, 6).map(
        o => {
          const ft = +o.ft,
            nm = +o.nm,
            ias = +mpf.climb?.iasKt,
            p = dep ? perf && ias > 0 ? perf.manualPoint(ft, perf.manualLaw(ias, 1e-6)) : null : perf ? perf.cruise(ft, 'normal') : null,
            held = dep ? !!p && Math.abs(p.roc) <= 50 && p.tas > 0 && Number.isFinite(p.ff) : !!p?.ok,
            v = held ? p.tas : dep ? phaseTas(mpf.climb, ft, DEF.climb.tasKt) : tas,
            ff = held ? p.ff : dep ? climbFF : cruiseFF,
            min = nm / Math.max(80, v) * 60;
          return {
            ft,
            nm,
            min,
            tas: v,
            ff,
            fuel: phaseFuel(min, ff),
            by: held ? 'model' : dep ? 'climbFlow' : 'source'
          };
        }),
      offSum = rows => ({
        nm: rows.reduce((t, r) => t + r.nm, 0),
        min: rows.reduce((t, r) => t + r.min, 0),
        fuel: rows.reduce((t, r) => t + r.fuel, 0),
        rows
      });
    let offDep = offSum(offRows(levelOffs?.dep, true)),
      offArr = offSum(offRows(levelOffs?.arr, false));
    const climbAt = h => perf && h > 0 ? perf.climbTo(Math.min(h, perf.ceiling)) : null;
    // changements de niveau : montée (écart de deux montées du modèle, sinon vario de la fiche) ou descente
    const trans = levels.slice(1).map((l, i) => {
      const a = levels[i].ft,
        b = l.ft;
      if (b > a) {
        const ca = climbAt(a),
          cb = climbAt(b);
        if (ca && cb) return {
          min: cb.minutes - ca.minutes,
          nm: cb.nm - ca.nm,
          fuel: Number.isFinite(cb.fuel) && Number.isFinite(ca.fuel) ? cb.fuel - ca.fuel : phaseFuel(cb.minutes - ca.minutes,
            climbFF)
        };
        const m = (b - a) / climbRate;
        return {
          min: m,
          nm: climbTas * m / 60,
          fuel: phaseFuel(m, climbFF)
        };
      }
      const m = (a - b) / descentRate;
      return {
        min: m,
        nm: descentTas * m / 60,
        fuel: phaseFuel(m, descentFF)
      };
    });
    // SOG-1036 : les paliers des contraintes prennent sur la croisière du premier niveau (départ) et du dernier (arrivée) ; s'ils n'y tiennent pas, aucun n'est
    // compté et le devis le rend (offShort) : jamais une croisière négative ni un palier rogné en silence
    const roomOf = i => (levels[i + 1]?.nm ?? D) - levels[i].nm - (i ? trans[i - 1].nm : climbNm) - (i === levels.length - 1 ? descentNm :
        0),
      offShort = offDep.nm + offArr.nm > 0 && (levels.length === 1 ? offDep.nm + offArr.nm > roomOf(0) : offDep.nm > roomOf(0) || offArr
        .nm > roomOf(
          levels.length - 1));
    if (offShort) offDep = offSum([]), offArr = offSum([]);
    const upNm = climbNm + offDep.nm, // la montée et son palier : là où la croisière commence (le TOC du trait)
      downNm = descentNm + offArr.nm; // la descente et son palier : là où la croisière finit (le TOD du trait)
    // tronçons de croisière : longueur moins la montée (premier), le changement de niveau (suivants) et la descente
    // (dernier) ; vitesse vraie et débit du modèle à leur niveau, sinon ceux de la source
    const segs = levels.map((l, i) => {
      const end = levels[i + 1]?.nm ?? D,
        pc = perf ? perf.cruise(l.ft, 'normal') : null,
        used = (i ? trans[i - 1].nm : upNm) + (i === levels.length - 1 ? downNm : 0),
        // SOG-0281 : la portion de croisière de ce niveau sur l'axe des distances (pour la découper par tronçon)
        nm0 = l.nm + (i ? trans[i - 1].nm : upNm);
      return {
        ft: l.ft,
        nm: Math.max(0, end - l.nm - used),
        nm0,
        nm1: Math.max(nm0, end - (i === levels.length - 1 ? downNm : 0)),
        tas: pc?.ok ? pc.tas : tas,
        ff: pc?.ok ? pc.ff : cruiseFF
      };
    });
    const climbFuel = pClimb && Number.isFinite(pClimb.fuel) ? pClimb.fuel : phaseFuel(climbMin, climbFF),
      descentFuel = phaseFuel(descentMin, descentFF),
      taxiFuel = phaseFuel(+taxiMin || 0, sheet.taxi?.fuelFlowPerHour || cruiseFF * .25),
      stepMin = trans.reduce((t, x) => t + x.min, 0),
      stepNm = trans.reduce((t, x) => t + x.nm, 0),
      stepFuel = trans.reduce((t, x) => t + x.fuel, 0),
      cruiseNm = segs.reduce((t, g) => t + g.nm, 0);
    /** Carburant de croisière avec une composante de vent w (vitesse sol de 80 kt au moins), tronçon par tronçon. */
    const cruiseFuelFor = w => segs.reduce((t, g) => t + g.nm / Math.max(80, g.tas + w) * g.ff * (massFx?.cruise ? massFx.cruise(g) : 1),
      0);
    // SOG-0281 : avec les tronçons du chemin et un vent connu (le vol, ou un tronçon), la croisière par niveau ET par tronçon, au triangle
    // des vitesses ; sans vent connu nulle part, la fourchette ± sur le cap unique reste
    const legList = Array.isArray(legs) ? legs.filter(l => l && finite(l.nm0) && finite(l.nm1) && +l.nm1 > +l.nm0) : [],
      legWind = legList.some(l => l.wind && finite(l.wind.dirDeg) && finite(l.wind.speedKt)),
      byLeg = legList.length > 0 && (windKnown || legWind),
      // la croisière d'un tronçon à SON écart ISA : le modèle du vol s'il est à moins de 2,5 °C (même objet : rien de changé), sinon le modèle
      // de l'écart arrondi à 5 °C (au plus quelques modèles par vol) ; sans modèle calibré, la source, comme avant
      cruiseAt = perf && typeof perfAt === 'function' ? (ft, dev) => {
        const m = Math.abs(dev - (+perf.dIsa || 0)) < 2.5 ? perf : perfAt(Math.max(-60, Math.min(60, Math.round(dev / 5) * 5))),
          pc = m ? m.cruise(ft, 'normal') : null;
        return pc?.ok ? pc : null;
      } : null,
      pieces = byLeg ? cruisePieces(segs, legList, windKnown ? wind : null, cruiseAt, massFx?.cruise || null) : null,
      // l'écart ISA de la croisière, dit seulement quand les tronçons diffèrent de 3 °C ou plus : { from (premier tronçon), to (dernier) }
      isaVals = pieces ? pieces.filter(p => p.isa !== undefined).map(p => p.isa) : [],
      isaSpan = isaVals.length && Math.max(...isaVals) - Math.min(...isaVals) >= 3 ? {
        from: isaVals[0],
        to: isaVals.at(-1)
      } : null;
    const cNom = byLeg ? pieces.reduce((t, p) => t + p.fuel, 0) : cruiseFuelFor(windKnown ? wc : 0),
      cLo = byLeg ? cNom : cruiseFuelFor(low),
      cHi = byLeg ? cNom : cruiseFuelFor(high),
      reserve = phaseFuel(+reserveMin || 0, sheet.reserveFuelFlowPerHour || cruiseFF * .65) * (massFx?.reserve > 0 ? massFx.reserve : 1),
      // temps sur zone : au débit d'attente de la fiche s'il existe, sinon à la croisière du niveau du point (le modèle, sinon la source) ;
      // dans l'étape, donc avant la contingence (§ 1 bis : « la somme entre dans le bloc avant la contingence »)
      holdRows = (Array.isArray(holds) ? holds : []).filter(h => +h?.count > 0).slice(0, 40).map(h => {
        const ft = +h.ft > 0 ? +h.ft : alt,
          pc = perf && ft > 0 ? perf.cruise(ft, 'normal') : null,
          ff = +sheet.holding?.fuelFlowPerHour > 0 ? +sheet.holding.fuelFlowPerHour : pc?.ok ? pc.ff : cruiseFF;
        return {
          id: String(h.id || ''),
          min: +h.min > 0 ? +h.min : +h.count,
          max: +h.max > 0 ? +h.max : +h.count,
          count: +h.count,
          ft,
          fuel: phaseFuel(+h.count, ff)
        };
      }),
      holdFuel = holdRows.reduce((t, h) => t + h.fuel, 0),
      holdMin = holdRows.reduce((t, h) => t + h.count, 0),
      offFuel = offDep.fuel + offArr.fuel, // SOG-1036 : les paliers des contraintes, dans l'étape (donc avant la réserve de route)
      trip = climbFuel + cNom + stepFuel + descentFuel + holdFuel + offFuel,
      // policy.js : la réserve de route est le plus grand du pourcentage de l'étape et de contingencyMinHoldMin minutes au débit
      // d'attente (celui de la réserve finale) ; aux deux bornes de la fourchette de vent, l'étape de chaque borne
      holdFf = window.FuelPolicy.holdFlow(sheet, cruiseFF),
      contOf = t => window.FuelPolicy.contingency({
        trip: t,
        pct: +contingencyPct || 0,
        holdFlow: holdFf,
        minHoldMin: contingencyMinHoldMin
      }),
      contRule = contOf(trip),
      contingency = contRule.fuel,
      extra = Math.max(0, +extraFuel || 0),
      block = taxiFuel + trip + contingency + reserve + extra,
      tLo = climbFuel + cLo + stepFuel + descentFuel + holdFuel + offFuel,
      tHi = climbFuel + cHi + stepFuel + descentFuel + holdFuel + offFuel,
      bLo = taxiFuel + tLo + contOf(tLo).fuel + reserve + extra,
      bHi = taxiFuel + tHi + contOf(tHi).fuel + reserve + extra,
      cruiseMin = byLeg ? pieces.reduce((t, p) => t + p.min, 0) : segs.reduce((t, g) => t + g.nm / Math.max(80, g.tas + (windKnown ? wc :
          0)) *
        60, 0),
      // la composante équivalente du vent par tronçon (vitesse sol moyenne pondérée par la distance, moins la TAS) : pour ce qui la lit
      wcLeg = byLeg && cruiseNm > 0 ? pieces.reduce((t, p) => t + (p.gs - p.tas) * (p.nm1 - p.nm0), 0) / cruiseNm : 0,
      tasAlt = isaVals.length && cruiseNm > 0 ? pieces.reduce((t, p) => t + p.tas * (p.nm1 - p.nm0), 0) / cruiseNm : cruiseNm > 0 ? segs
      .reduce((t, g) => t + g.tas * g.nm, 0) / cruiseNm : segs[0].tas,
      ffAlt = cruiseMin > 0 ? cNom / (cruiseMin / 60) : segs[0].ff;
    const mtow = convertFuel(+mtowKg || 0, 'kg', sheet.unit || 'kg'),
      tow = +takeoffMass || 0;
    return {
      hasFuel,
      approx: !!src.approx,
      windKnown: windKnown || byLeg,
      wc: byLeg ? wcLeg : windKnown ? wc : 0,
      low,
      high,
      levelFt: alt,
      endFt,
      ceiling: perf?.ceiling ?? null,
      lawUsed: !!lawClimb,
      lawFailed: !!climbLaw && !lawClimb,
      modelled: !!pClimb,
      climb: {
        min: climbMin,
        nm: climbNm,
        ff: climbFF,
        fuel: climbFuel,
        map: climbPhase.map ? climbPhase : null,
        // SOG-0928 : les vitesses de la montée, pour le plan de navigation (nav_plan.js) : la TAS qui a fait le temps (celle du modèle de
        // performances quand il fait la montée : sa distance sur son temps), la Vi à tenir (celle de la fiche, sinon de la fiche EUROCONTROL ;
        // null sans elle) et d'où vient la TAS quand la Vi manque ('model', 'sheetTas', 'default')
        ...phaseSpeeds(mpf.climb, pClimb ? climbMin > 0 ? climbNm / climbMin * 60 : null : climbTas, !!pClimb)
      },
      cruise: {
        min: cruiseMin,
        nm: cruiseNm,
        ff: ffAlt,
        tas: tasAlt,
        fuel: cNom,
        fuelLow: cLo,
        fuelHigh: cHi,
        map: cruisePhase.map ? cruisePhase : null,
        byLeg, // SOG-0281 : le vent compté tronçon par tronçon
        pieces, // [{ nm0, nm1, leg, tas, gs, min, fuel, isa? }] ou null
        ...(isaSpan ? {
          isaSpan
        } : {}) // l'écart ISA au départ et à l'arrivée de la croisière, quand il change de 3 °C ou plus
      },
      steps: trans.length ? {
        min: stepMin,
        nm: stepNm,
        fuel: stepFuel,
        levels: segs.map((g, i) => ({
          nm: levels[i].nm,
          ft: g.ft
        }))
      } : null,
      descent: {
        min: descentMin,
        nm: descentNm,
        ff: descentFF,
        fuel: descentFuel,
        map: descentPhase.map ? descentPhase : null,
        ...phaseSpeeds(mpf.descent, descentTas, false) // SOG-0928 : comme la montée
      },
      taxi: taxiFuel,
      trip,
      contingency,
      contingencyRule: contRule.rule, // 'pct' : le pourcentage de l'étape ; 'hold' : le minimum d'attente (policy.js)
      contingencyPctFuel: contRule.pctFuel, // ce que le pourcentage donnait, pour dire ce que l'autre règle aurait donné
      contingencyHoldFuel: contRule.holdFuel, // ce que les minutes d'attente donnaient
      contingencyPct: +contingencyPct || 0,
      contingencyHoldMin: Math.max(0, +contingencyMinHoldMin || 0),
      reserve,
      reserveMin: +reserveMin || 0,
      reserveSrc: sources?.reserve || '',
      contingencySrc: sources?.contingency || '',
      extraSrc: sources?.extra || '',
      extra, // le supplément de ce vol (0 : aucun), dans le bloc après la réserve finale
      block,
      // SOG-0553 : l'étape aux deux bornes de la même fourchette que le bloc (vent inconnu) ; égales à trip quand le vent est connu
      tripLow: Math.min(tLo, tHi),
      tripHigh: Math.max(tLo, tHi),
      blockLow: Math.min(bLo, bHi),
      blockHigh: Math.max(bLo, bHi),
      minutes: climbMin + cruiseMin + stepMin + descentMin + holdMin + offDep.min + offArr.min,
      // SOG-1036 : les paliers des contraintes comptés ({ nm, min, fuel, rows [{ ft, nm, min, tas, ff, fuel, by }] } au départ et à l'arrivée ; by 'model', 'climbFlow'
      // (débit de montée de la fiche : le devis le dit) ou 'source'), et le TOC / TOD du devis, ceux du trait ; climb et descent restent la montée et la descente
      // SANS contrainte (la base que lit verticalPlan). null sans palier ; offShort : des paliers donnés ne tenaient pas dans la croisière, aucun compté
      levelOffs: offDep.nm + offArr.nm > 0 ? {
        dep: offDep,
        arr: offArr,
        tocNm: upNm,
        todNm: downNm
      } : null,
      ...(offShort ? {
        offShort: true
      } : {}),
      holds: holdRows, // le temps sur zone, point par point (§ 1 bis) ; holdFuel / holdMin : leurs sommes, dans trip et minutes
      holdFuel,
      holdMin,
      landingMass: tow > 0 ? tow - trip : null,
      overMtow: tow > 0 && mtow > 0 && tow > mtow
    };
  }

  window.FuelModel = {
    KG_PER_LB,
    KMH_PER_KT,
    M_PER_FT,
    KM_PER_NM,
    SM_PER_NM,
    convertFuel,
    convertSpeed,
    convertAlt,
    convertDist,
    windComponent,
    windTriangle,
    groundSpeed,
    cruisePieces,
    finite,
    normalizeSheet,
    interpRange,
    mapUsed,
    tableAt,
    cruiseSource,
    modelSheet,
    perfModel,
    perfGaps,
    quote
  };
})();
