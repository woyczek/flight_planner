// V3 fuel — le contrôleur du bloc « Chargement » (SPEC « Chargement ») : l'état choisi (passagers, emport), les gestes des deux curseurs et leur
// mise en place à l'écran. module.js lui passe ce qu'il sait (la page, la traduction, le rafraîchissement, l'écriture des réglages) ; le calcul est
// load.js, le dessin load_view.js. Rien n'est lu ni écrit ici que les réglages du pilote.
//
// L'état { passengers, fuelKg } est gardé dans fuel.json (settings.load) : un document du pilote, synchronisé entre ses appareils. Il appartient
// au VOL, pas à la fiche : « Nouveau vol » le vide, un autre aéronef garde les passagers et rend l'emport au devis. Le vol courant
// (current_flight.json) ne peut pas encore porter une clé de plus (frame/lib/current_flight.js : FUEL_FIELDS) : voir SPEC « Chargement ».
//
// Règle des gestes : pendant le glissement (évènement `input` du curseur) l'état est tenu en mémoire et l'écran se refait au plus une fois par
// image, SANS toucher au bloc que le doigt tient (load_view.draw met à jour sur place) ; la valeur n'est écrite qu'à la fin du geste (`change`).
// La case se valide à `change` aussi, jamais à chaque frappe.

import * as LV from './load_view.js';
import {
  createAcStateCtl
} from './aircraft_state_ctl.js'; // SOG-0992 : l'état de l'aéronef sous l'aéronef, « à ajouter » sous l'emport

/** api = { S: () => la page, tt, esc, FU (frame/lib/fuel_units), unitOf(sheetUnit) → l'unité affichée, kgTxt(sheet) → (kg → texte),
 *  refresh(), saveSettings() }. Après chaque dessin du bloc — après un devis, et
 *  pendant un glissement — l'état de l'aéronef est redit (aircraft_state_ctl.js : « à ajouter » suit le curseur). */
export function createLoadCtl(api) {
  const FL = () => window.FuelLoad,
    st = () => FL().clean(api.S().settings.load),
    ACS = createAcStateCtl({
      S: api.S
    });

  /** Ce que le bloc sait de la fiche et des limites : l'unité affichée, les conversions, la capacité et les limites de la piste des passagers. */
  function ctxOf(C) {
    const sheet = C.sheet,
      mi = C.qIn?.mass || {},
      du = api.unitOf(sheet.unit) === 'lb' ? 'lb' : 'kg',
      toKgSheet = v => window.FuelModel.convertFuel(+v || 0, sheet.unit || 'kg', 'kg'),
      capKg = FL().capOf(mi.limits, sheet, toKgSheet),
      disp = kg => Math.round(du === 'lb' ? api.FU.fromKg(kg, 'lb') : kg),
      paxKg = window.FuelMass.PAX_KG;
    return {
      sheet,
      mi,
      du,
      toKgSheet,
      capKg,
      disp,
      paxKg,
      fromDisp: x => du === 'lb' ? api.FU.toKg(x, 'lb') : x,
      step: FL().stepOf(capKg != null ? disp(capKg) : 0)
    };
  }

  /** Dessine le bloc depuis le devis de C ; rend { v, h } pour la barre du résultat (null sans fiche ni bloc). force : voir load_view.draw. */
  function draw(C, force) {
    const S = api.S(),
      root = S?.body?.querySelector('[data-load]');
    if (!root || !FL()) return null;
    if (!C?.sheet) {
      root.hidden = true;
      ACS.after(null); // sans fiche : la ligne d'état sous l'aéronef seule
      return null;
    }
    root.hidden = false;
    const x = ctxOf(C),
      v = FL().view({
        q: C.q,
        passengers: x.mi.passengers,
        fuelKg: st().fuelKg,
        cargoKg: x.mi.cargoKg || 0,
        limits: x.mi.limits,
        capKg: x.capKg,
        toKg: x.toKgSheet,
        paxKg: x.paxKg
      }),
      h = {
        tt: api.tt,
        esc: api.esc,
        lang: S.ctx.lang(),
        unit: x.du,
        hasCap: x.capKg != null,
        disp: x.disp,
        kgTxt: api.kgTxt(C.sheet),
        step: x.step,
        paxKg: x.paxKg
      };
    LV.draw(root, h, v, force);
    const r = {
      v,
      h
    };
    ACS.after(r);
    return r;
  }

  /** Garde un morceau de l'état : un null retire la clé (le point de départ, ou « suit le devis »). */
  function put(part) {
    const S = api.S(),
      next = {
        ...st(),
        ...part
      };
    S.settings.load = next.passengers === null && next.fuelKg === null ? undefined : {
      ...(next.passengers !== null ? {
        passengers: next.passengers
      } : {}),
      ...(next.fuelKg !== null ? {
        fuelKg: next.fuelKg
      } : {})
    };
    if (S.settings.load === undefined) delete S.settings.load;
  }

  /** Un geste sur l'un des deux curseurs ou l'une des deux cases (voir l'en-tête). */
  function input(e) {
    const S = api.S(),
      C = S.C,
      k = e.target.dataset.k,
      box = k.endsWith('n'),
      which = k.startsWith('ldpax') ? 'pax' : 'fuel';
    if (!C?.sheet || !FL()) return;
    if (box && e.type === 'input') return; // une frappe n'est pas un geste : la case se valide à `change`
    const x = ctxOf(C),
      raw = box ? LV.parseBox(e.target.value) : +e.target.value;
    if (raw === null || !Number.isFinite(raw)) return void api.refresh(); // rien de lisible : la case reprend la valeur d'avant
    if (which === 'pax') {
      // une valeur tapée au-delà de la piste est GARDÉE (jusqu'à ce que la case accepte) : le rouge dit le dépassement, rien n'est ramené en silence
      put({
        passengers: Math.max(0, Math.min(Math.floor(raw), FL().BOX_MAX))
      });
    } else {
      // au sommet de la piste (geste du curseur), la valeur est la capacité elle-même (le dernier cran peut ne pas tomber juste) ;
      // une valeur TAPÉE au-delà de la capacité est gardée telle quelle : l'écran la marque, le devis n'en prend que la capacité
      let kg = x.fromDisp(raw);
      if (x.capKg != null && !box && raw + x.step > x.disp(x.capKg)) kg = x.capKg;
      put({
        fuelKg: Math.max(0, kg)
      });
    }
    if (e.type === 'input') return void schedule();
    cancel();
    S.loadDrag = false;
    live('polite'); // le geste est fini : la barre du résultat annonce de nouveau, une fois, la valeur retenue
    api.saveSettings();
    api.refresh();
    if (box) draw(S.C, which); // la case validée reprend la valeur retenue, même avec le focus
  }

  /** La région vive de la barre du résultat : 'off' tant qu'un curseur est tenu, 'polite' à la fin du geste (`change`) ou à la validation d'une valeur tapée. */
  function live(mode) {
    const res = api.S()?.body?.querySelector('[data-block="result"] > [data-res]');
    if (res && res.getAttribute('aria-live') !== mode) res.setAttribute('aria-live', mode);
  }

  /** Le glissement : l'écran se refait au plus une fois par image ; l'écriture du devis dans le vol attend la fin du geste (S.loadDrag). */
  function schedule() {
    const S = api.S();
    S.loadDrag = true;
    live('off'); // pendant le glissement la barre du résultat n'annonce rien (un lecteur d'écran ne doit pas lire chaque cran)
    if (S.loadRaf) return;
    const s = S;
    S.loadRaf = requestAnimationFrame(() => {
      s.loadRaf = 0;
      if (api.S() === s) api.refresh();
    });
  }

  function cancel() {
    const S = api.S();
    if (S?.loadRaf) cancelAnimationFrame(S.loadRaf);
    if (S) S.loadRaf = 0;
  }

  /** « Revenir au devis » : l'emport suit de nouveau le calcul. */
  function back() {
    const S = api.S();
    put({
      fuelKg: null
    });
    api.saveSettings();
    api.refresh();
    S.body?.querySelector('#fu-ldfuel')?.focus();
  }

  /** « Nouveau vol » : les deux valeurs effacées. Un autre aéronef : les passagers restent, l'emport suit de nouveau le devis. */
  function clear() {
    const S = api.S();
    if (S.settings.load) {
      delete S.settings.load;
      api.saveSettings();
    }
  }

  function newAircraft() {
    if (st().fuelKg !== null) {
      put({
        fuelKg: null
      });
      api.saveSettings();
    }
  }

  return {
    state: st,
    draw,
    input,
    back,
    clear,
    newAircraft,
    line: r => r ? LV.capLine(r.h, r.v) : ''
  };
}
