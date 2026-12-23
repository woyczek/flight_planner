(() => {
  'use strict';
  // V3 fuel — les règles de carburant du devis qui ne sont que des règles (SPEC § 3 bis), en calcul pur : ni page, ni stockage, ni
  // réseau, ni texte d'interface (les phrases sont dans policy_texts.js). model.js en tire la réserve de route et le supplément du
  // bloc ; module.js en tire la réserve finale et le pourcentage par défaut, et les trois repères du pied du devis.
  //
  // API (window.FuelPolicy) :
  //   CONTINGENCY_MIN_HOLD_MIN (5), RESERVE_MIN_PISTON (45), RESERVE_MIN_OTHER (30),
  //   engineClass(perf, sheet) → 'piston' | 'turboprop' | 'jet' | '' (la classe que le devis connaît déjà : perf.kind, sinon la fiche),
  //   holdFlow(sheet, cruiseFF) → débit d'attente par heure (celui de la réserve finale),
  //   contingency({ trip, pct, holdFlow, minHoldMin }) → { fuel, rule ('pct' | 'hold'), pctFuel, holdFuel },
  //   reserveMinOf({ set, kind }) → { min, source ('setting' | 'piston' | 'turbine' | 'unknown') },
  //   contingencyPctOf({ set, sheetPct }) → { pct, source ('setting' | 'sheet' | 'default') },
  //   extraOf({ entryKg, sheet }) → { kg, source ('entry' | 'sheet' | 'none') } (kg : la quantité en kg, jamais inventée : null sans source),
  //   reperes(q) → { takeoff, landing, diversion, range, diversionKind } (voir reperes),
  //   inputsOf(settings, sheet, perf, toKg, convertFuel, num) → les entrées du devis (réserve, pourcentage, supplément, leurs sources),
  //   edit(settings, k, v, num, sheetId, toKg) → la saisie d'un champ des réglages du devis (reserveMin, contPct, extra, entry).
  if (window.FuelPolicy) return;

  /** La réserve de route ne descend jamais sous cette durée d'attente (la règle usuelle : le plus grand du pourcentage de l'étape et de
   *  5 minutes au débit d'attente). */
  const CONTINGENCY_MIN_HOLD_MIN = 5,
    /** La réserve finale quand le pilote n'a rien réglé : 45 min pour un moteur à pistons, 30 min sinon (turbine). */
    RESERVE_MIN_PISTON = 45,
    RESERVE_MIN_OTHER = 30,
    /** Le pourcentage de réserve de route quand ni le pilote ni la fiche n'en disent un. */
    CONTINGENCY_PCT_DEFAULT = 5;

  const finite = v => v !== null && v !== undefined && v !== '' && Number.isFinite(+v),
    // un moteur électrique ou un turbomoteur se classent comme le modèle de performances les classe (performance_model.js)
    CLASS_OF = {
      jet: 'jet',
      turboprop: 'turboprop',
      turboshaft: 'turboprop',
      piston: 'piston',
      electric: 'piston'
    };

  /** La classe de motorisation : celle du modèle de performances quand il existe (perf.kind), sinon celle que la fiche déclare
   *  (propulsion, puis l'ancien champ engineType) ; '' quand rien ne la dit (jamais devinée ici). */
  function engineClass(perf, sheet) {
    return CLASS_OF[perf?.kind] || CLASS_OF[sheet?.propulsion] || CLASS_OF[sheet?.engineType] || '';
  }

  /** Le débit d'attente (par heure) : celui de la fiche pour la réserve finale, sinon 65 % du débit de croisière. */
  function holdFlow(sheet, cruiseFF) {
    return +sheet?.reserveFuelFlowPerHour > 0 ? +sheet.reserveFuelFlowPerHour : (+cruiseFF || 0) * .65;
  }

  /** La réserve de route d'une étape `trip` : le plus grand du pourcentage de l'étape et de `minHoldMin` minutes au débit d'attente.
   *  rule dit lequel a compté ('pct' à égalité) ; pctFuel et holdFuel donnent les deux, pour dire ce que l'autre règle aurait donné. */
  function contingency({
    trip,
    pct,
    holdFlow: flow,
    minHoldMin = CONTINGENCY_MIN_HOLD_MIN
  }) {
    const pctFuel = (+trip || 0) * ((+pct || 0) / 100),
      holdFuel = Math.max(0, +minHoldMin || 0) / 60 * (+flow || 0);
    return {
      fuel: Math.max(pctFuel, holdFuel),
      rule: holdFuel > pctFuel ? 'hold' : 'pct',
      pctFuel,
      holdFuel
    };
  }

  /** La réserve finale en minutes : la valeur du pilote quand il en a tapé ou gardé une (`set`, un nombre ; undefined ou null : jamais
   *  réglée), sinon 45 min pour un moteur à pistons et 30 min pour une turbine ; 30 min aussi, dite « inconnue », quand la classe du
   *  moteur ne l'est pas (c'est la valeur d'avant ce lot, jamais présentée comme mesurée). */
  function reserveMinOf({
    set,
    kind
  }) {
    if (finite(set) && +set >= 0) return {
      min: +set,
      source: 'setting'
    };
    if (kind === 'piston') return {
      min: RESERVE_MIN_PISTON,
      source: 'piston'
    };
    if (kind === 'jet' || kind === 'turboprop') return {
      min: RESERVE_MIN_OTHER,
      source: 'turbine'
    };
    return {
      min: RESERVE_MIN_OTHER,
      source: 'unknown'
    };
  }

  /** Le pourcentage de réserve de route : celui du pilote, sinon celui de la fiche (`contingencyPercent`, s'il est positif : 0 est la
   *  valeur par défaut d'un fichier Little Navmap, pas un choix), sinon 5 %. */
  function contingencyPctOf({
    set,
    sheetPct
  }) {
    if (finite(set) && +set >= 0) return {
      pct: +set,
      source: 'setting'
    };
    if (finite(sheetPct) && +sheetPct > 0) return {
      pct: +sheetPct,
      source: 'sheet'
    };
    return {
      pct: CONTINGENCY_PCT_DEFAULT,
      source: 'default'
    };
  }

  /** Le supplément de ce vol, en kg : la saisie du pilote (`entryKg`, 0 permis : « rien », même si la fiche en porte un), sinon le
   *  carburant extra de la fiche (`extraFuel`, dans l'unité de la fiche, kg ou lb ; une fiche en volume n'est pas convertie, faute de
   *  densité sûre : null, jamais un nombre inventé). `toKg(v, unit)` convertit (frame/lib/fuel_units.js). */
  function extraOf({
    entryKg,
    sheet,
    toKg
  }) {
    if (finite(entryKg) && +entryKg >= 0) return {
      kg: +entryKg,
      source: 'entry'
    };
    const v = sheet?.extraFuel,
      u = sheet?.unit || 'kg';
    if (finite(v) && +v > 0 && (u === 'kg' || u === 'lb') && typeof toKg === 'function') {
      const kg = toKg(+v, u);
      if (finite(kg)) return {
        kg: +kg,
        source: 'sheet'
      };
    }
    return {
      kg: null,
      source: 'none'
    };
  }

  /** Les trois repères que le pilote vole avec, dans l'unité du devis :
   *   - takeoff : le carburant minimum au décollage = le bloc moins le roulage ;
   *   - landing : le carburant attendu à l'atterrissage = le bloc moins le roulage moins l'étape ;
   *   - diversion : le carburant minimum du déroutement à destination = le dégagement + la réserve finale (sans dégagement : la réserve
   *     finale seule ; diversionKind dit 'ok' | 'none' | 'unknown' : un dégagement dont le carburant n'est pas connu n'est pas compté).
   *  Vent inconnu, le bloc est une fourchette [blockLow, blockHigh] : la lecture PRUDENTE est la borne haute pour le décollage (il en
   *  faut assez dans le pire cas) et la borne basse pour l'atterrissage (le moins qu'on puisse avoir en arrivant : le plus petit de
   *  bloc − roulage − étape aux deux bornes) ; le déroutement n'en dépend pas. range dit si la fourchette a joué. */
  function reperes(q) {
    if (!q || !finite(q.block)) return null;
    const taxi = +q.taxi || 0,
      range = !q.windKnown && finite(q.blockLow) && finite(q.blockHigh) && Math.round(+q.blockLow) !== Math.round(+q.blockHigh),
      hi = range ? +q.blockHigh : +q.block,
      landing = range ? Math.min(+q.blockLow - taxi - (finite(q.tripLow) ? +q.tripLow : +q.trip), +q.blockHigh - taxi - (finite(q
          .tripHigh) ?
        +q.tripHigh : +q.trip)) : +q.block - taxi - +q.trip,
      a = q.alternate || {},
      kind = a.state === 'ok' && finite(a.fuel) ? 'ok' : a.state === 'none' || !a.state ? 'none' : 'unknown';
    return {
      takeoff: hi - taxi,
      landing,
      diversion: (kind === 'ok' ? +a.fuel : 0) + (+q.reserve || 0),
      range,
      diversionKind: kind,
      altnId: kind === 'ok' ? String(a.id || '') : ''
    };
  }

  /** Les entrées du devis qui viennent de ces règles : { reserveMin, contingencyPct, extraFuel (dans l'unité de la fiche), sources } d'après les
   *  réglages du pilote (`settings`, jamais complétés par un défaut), la fiche et le modèle de performances. num lit un nombre dans une
   *  valeur gardée (null si illisible), toKg(v, unit) et convertFuel(v, from, to) sont ceux du cadre et du modèle. */
  function inputsOf(settings, sheet, perf, toKg, convertFuel, num) {
    const rsv = reserveMinOf({
        set: settings.reserveMin,
        kind: engineClass(perf, sheet)
      }),
      cpc = contingencyPctOf({
        set: settings.contingencyPct,
        sheetPct: sheet.contingencyPercent
      }),
      ext = extraOf({
        entryKg: num(settings.extras?.[sheet.id]),
        sheet,
        toKg
      });
    return {
      reserveMin: rsv.min,
      contingencyPct: cpc.pct,
      extraFuel: ext.kg == null ? 0 : convertFuel(ext.kg, 'kg', sheet.unit || 'kg'),
      sources: {
        reserve: rsv.source,
        contingency: cpc.source,
        extra: ext.source
      }
    };
  }

  /** La saisie d'un champ des réglages du devis (voir module.js) : 'reserveMin' et 'contPct' (un champ vidé rend la main au défaut du moteur
   *  ou de la fiche, 0 est une valeur du pilote), 'extra' (le supplément de ce vol : 0 = aucun, même si la fiche en porte ; vide : la fiche)
   *  et 'entry' (le débit de croisière de ce vol : vide ou 0 = la fiche). Les deux derniers sont gardés en kg par fiche : `toKg` convertit
   *  la saisie, dans l'unité du devis. Rend false quand rien n'est écrit (pas de fiche), true sinon. */
  function edit(settings, k, v, num, sheetId, toKg) {
    const n = num(v);
    if (k === 'reserveMin' || k === 'contPct') {
      const key = k === 'contPct' ? 'contingencyPct' : k;
      n === null ? delete settings[key] : settings[key] = Math.max(0, n);
      return true;
    }
    if (!sheetId) return false;
    const bag = k === 'extra' ? 'extras' : 'entries',
      kg = n === null ? null : toKg(k === 'extra' ? Math.max(0, n) : n);
    settings[bag] = {
      ...settings[bag]
    };
    kg == null || k === 'entry' && !(kg > 0) ? delete settings[bag][sheetId] : settings[bag][sheetId] = Math.round(kg * 1000) / 1000;
    return true;
  }

  window.FuelPolicy = {
    CONTINGENCY_MIN_HOLD_MIN,
    RESERVE_MIN_PISTON,
    RESERVE_MIN_OTHER,
    CONTINGENCY_PCT_DEFAULT,
    engineClass,
    holdFlow,
    contingency,
    reserveMinOf,
    contingencyPctOf,
    extraOf,
    reperes,
    inputsOf,
    edit
  };
})();
