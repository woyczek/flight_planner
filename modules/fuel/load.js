// V3 fuel — le chargement du vol choisi à l'étape « Vol » : les passagers et l'emport de carburant (SPEC « Chargement »). Code pur : ni DOM,
// ni stockage, ni texte d'écran, ni réseau. Dépend de window.FuelMass seulement par ce que le module lui passe (le devis q avec q.mass).
//
// Rôles :
//   paxMax(limits, cargoKg, paxKg) → { known, fits, slider, box } : combien de passagers tiennent sous la MZFW (fits), et la fin de la piste.
//   stepOf(capShown) → le pas du curseur d'emport (dans l'unité affichée) d'après la capacité : 50 au-dessus de 2 000, 10 dessous, 1 sous 200.
//   capOf(limits, sheet, toKg) → la capacité en kg : le plus PETIT du carburant maximal du type et du carburant utilisable de la fiche ; null si aucun n'est connu.
//   clean(raw) → l'état gardé du vol { passengers, fuelKg } : un entier ≥ 0 ou null, un nombre de kg ≥ 0 ou null (null = suit le devis).
//   view(a) → ce que l'écran dit des deux curseurs et de la barre du résultat (voir plus bas) ; aucune phrase : des clés et des nombres.
//
// Règles : les rouges disent ce qui fait déborder (voir view) ; l'emport par défaut SUIT le devis (fuelKg null) ; la capacité inconnue n'est
// jamais remplacée par un nombre (pas de piste, pas de vérification).

(() => {
  'use strict';
  if (window.FuelLoad) return;

  /** La marge de la piste des passagers au-delà de ce qui tient (pour que le rouge puisse être atteint et dit), la piste sans limite connue,
   *  et ce que la case accepte alors. */
  const PAX_OVER = 0.2,
    DEFAULT_MAX = 20,
    BOX_MAX = 999,
    num = v => v !== null && v !== undefined && v !== '' && Number.isFinite(+v) ? +v : null;

  /** Les passagers : fits = floor((MZFW − masse à vide − fret) / forfait) quand la MZFW et la masse à vide sont connues ; la piste va
   *  jusqu'à fits + 20 % (au moins un de plus) ; sinon 0 à 20, et la case accepte jusqu'à 999. */
  function paxMax(limits, cargoKg, paxKg) {
    const mz = limits?.mzfw?.kg,
      oew = limits?.oew?.kg;
    if (!(mz > 0) || !(oew > 0) || !(paxKg > 0)) return {
      known: false,
      fits: null,
      slider: DEFAULT_MAX,
      box: BOX_MAX
    };
    const fits = Math.max(0, Math.floor((mz - oew - (num(cargoKg) || 0)) / paxKg)),
      slider = Math.max(fits + 1, Math.round(fits * (1 + PAX_OVER)));
    return {
      known: true,
      fits,
      slider,
      box: BOX_MAX
    };
  }

  /** Le pas du curseur d'emport, d'après la capacité dans l'unité affichée : 50 au-dessus de 2 000, 10 de 200 à 2 000, 1 sous 200. */
  const stepOf = capShown => capShown > 2000 ? 50 : capShown >= 200 ? 10 : 1;

  /** La capacité en kg : le carburant maximal du type (SimBrief), sinon le carburant utilisable de la fiche (toKg : unité de la fiche → kg) ;
   *  null quand ni l'un ni l'autre n'est connu. */
  function capOf(limits, sheet, toKg) {
    // le plus petit des deux connus : un bloc entre la capacité de la fiche et celle du type doit être dit (l'ancienne ligne ambre le disait)
    const u = +sheet?.usableFuel,
      all = [limits?.maxFuel?.kg, u > 0 ? toKg(u) : null].filter(v => v > 0);
    return all.length ? Math.min(...all) : null;
  }

  /** L'état gardé du vol : passengers (entier ≥ 0 ou null : le point de départ de la mission), fuelKg (kg ≥ 0, ou null : suit le devis).
   *  Une valeur illisible est null, jamais un nombre inventé. */
  function clean(raw) {
    const p = num(raw?.passengers),
      f = num(raw?.fuelKg);
    return {
      passengers: p !== null && p >= 0 ? Math.min(BOX_MAX, Math.floor(p)) : null,
      fuelKg: f !== null && f >= 0 ? Math.round(f * 10) / 10 : null
    };
  }

  /** Ce que l'écran dit. a = { q (le devis final, avec q.mass quand les masses sont calculées), passengers (entier), fuelKg (null : suit le devis),
   *  cargoKg (le fret de la mission, 0 sans), limits (FuelMass.limitsOf), capKg (capOf), toKg (unité de la fiche → kg), paxKg }.
   *  → { pax, fuel, result } :
   *    pax  = { value, sliderMax, boxMax, known, fits, noEmpty, bad, overKg, cargoKg, loadKg } ; bad : la masse sans carburant dépasse la MZFW
   *           (c'est LE curseur des passagers qui est rouge) ; noEmpty : la masse à vide du type est inconnue (rien n'est calculé) ;
   *    fuel = null sans devis chiffré, sinon { auto, valueKg, requiredKg, capKg, short, missingKg, moreKg, heavy ('tow' | 'ldw' | null),
   *           heavyKg, overCap, overTyped (la valeur tapée dépasse la capacité), typedKg (cette valeur tapée, sinon null), bad } ;
   *           bad : sous le devis, ou une masse dépassée par l'emport (et pas déjà par les passagers), ou une valeur tapée au-delà de la capacité ;
   *    result = { overCap, requiredKg, capKg } : le devis demande plus que la capacité (la barre du résultat est rouge). */
  function view(a) {
    const {
      q,
      cargoKg,
      limits,
      capKg,
      toKg,
      paxKg
    } = a,
    m = q?.mass || null,
      check = k => m?.kg?.checks?.find(c => c.k === k),
      pm = paxMax(limits, cargoKg, paxKg),
      value = Math.max(0, Math.floor(+a.passengers || 0)),
      zfm = check('zfm'),
      pax = {
        value,
        sliderMax: pm.slider,
        boxMax: pm.box,
        known: pm.known,
        fits: pm.fits,
        noEmpty: !limits?.oew,
        bad: !!zfm?.over,
        overKg: zfm?.over ? zfm.kg - zfm.limit : 0,
        cargoKg: num(cargoKg) || 0,
        loadKg: value * paxKg + (num(cargoKg) || 0)
      };
    if (!q?.hasFuel) return {
      pax,
      fuel: null,
      result: null
    };
    const required = m?.requiredKg ?? toKg(q.block),
      auto = a.fuelKg === null || a.fuelKg === undefined,
      valueKg = auto ? (capKg ? Math.min(required, capKg) : required) : capKg ? Math.min(a.fuelKg, capKg) : a.fuelKg,
      // une valeur tapée au-delà de la capacité est gardée telle quelle à l'écran (typedKg) ; le devis, lui, n'en prend que la capacité (valueKg)
      overTyped = !auto && capKg !== null && capKg !== undefined && a.fuelKg > capKg + 0.5,
      short = valueKg < required - 0.5,
      tow = check('tow'),
      ldw = check('ldw'),
      heavy = !pax.bad && tow?.over ? 'tow' : !pax.bad && ldw?.over ? 'ldw' : null,
      overCap = capKg !== null && capKg !== undefined && required > capKg;
    return {
      pax,
      fuel: {
        auto,
        valueKg,
        requiredKg: required,
        capKg: capKg ?? null,
        short,
        missingKg: Math.max(0, required - valueKg),
        moreKg: valueKg - required,
        heavy,
        overTyped,
        typedKg: overTyped ? a.fuelKg : null,
        heavyKg: heavy === 'tow' ? tow.kg - tow.limit : heavy === 'ldw' ? ldw.kg - ldw.limit : 0,
        overCap,
        bad: short || !!heavy || overTyped
      },
      result: {
        overCap,
        requiredKg: required,
        capKg: capKg ?? null
      }
    };
  }

  window.FuelLoad = {
    PAX_OVER,
    DEFAULT_MAX,
    BOX_MAX,
    paxMax,
    stepOf,
    capOf,
    clean,
    view
  };
})();
