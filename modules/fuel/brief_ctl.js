// V3 fuel — le contrôleur du brief du vol (SPEC § 9.9) : il rassemble ce que l'écran sait déjà du vol (rien n'est calculé ni lu en plus),
// pose le bouton « Brief », ouvre et ferme le panneau (focus, Échap), l'imprime et le copie en texte (brief_text.js). Le modèle et ses règles sont brief.js, les phrases et le
// dessin brief_view.js. Le brief n'écrit nulle part.
//
// api = { S: () => la page, tt, esc, TX (les textes de module.js), lang(), kgTxt(sheet) → (kg → texte), fuelTxt(v, unit), fuelUnitOf(unit), hmm,
//   distTxt, distNum, flTxt, tripTxt(q, unit), isaSpanTxt(sp), windShort(), wxStations(), wxWhen(), flightClock(t0), pastDateText(),
//   wxOld : { metar, taf } (les bornes de la lecture automatique, en secondes) }.
// Ce que module.js pose dans la page pour le brief : S.loadView (la sortie du bloc « Chargement » au dernier dessin), S.altnSay (le juge du
// dégagement au dernier dessin : { id, state, text }), S.P.viewOf (la carte des procédures), S.flight.quote.nav (le plan de navigation).

import * as BR from './brief.js';
import * as BV from './brief_view.js';
import * as BT from './brief_text.js'; // « Copier » : le même brief en texte
import {
  copyText
} from '../../frame/lib/clipboard.js';
import * as DL from './daylight.js';
import {
  routeMoraFt
} from './auto_limits.js'; // le relief de la route : la même lecture que le plancher d'« Auto »
import {
  endurance
} from './endurance.js'; // l'autonomie : le temps du vol, puis l'attente possible avec ce qui reste // le jour et la nuit du vol : calculés, aucune source
import {
  trendOf,
  rvrOf
} from '../../frame/lib/metar.js'; // la tendance et la RVR d'un METAR : l'accès unique, aucun décodage ici
import * as WIND from '../../frame/lib/wind.js'; // la composante du vent sur la route : la règle du cadre, celle de la Carte
import {
  hhmmZ
} from './wx_hours.js';

/** Le style du brief, posé dans celui du module (un seul <style>). */
export const CSS = BV.CSS;

export function createBriefCtl(api) {
  const S = () => api.S();

  /** Le brief n'existe que pour un vol chiffré : sans devis, pas de bouton (jamais un bouton mort). */
  const available = () => !!S()?.C?.q?.hasFuel;

  /** L'emport du bloc « Chargement » dans l'unité du devis (il est tenu en kg) ; null quand il suit le devis ou n'existe pas : l'autonomie se
   *  lit alors du bloc du devis. */
  function carriedOf(load, unit) {
    const f = load?.fuel;
    if (!f || f.auto || !Number.isFinite(+f.valueKg)) return null;
    return window.FuelModel.convertFuel(+f.valueKg, 'kg', unit);
  }

  /** Le jour et la nuit du vol (daylight.js, calculés) : le soleil au premier et au dernier point placés du chemin, à l'heure du décollage et
   *  de l'atterrissage, et la part du vol de nuit ; null sans deux points placés. */
  function lightOf(r, t0, t1) {
    const pts = (Array.isArray(r.points) ? r.points : []).filter(p => Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon)),
      a = pts[0],
      b = pts[pts.length - 1];
    if (pts.length < 2 || !Number.isFinite(t0) || !Number.isFinite(t1)) return null;
    return {
      dep: {
        id: r.dep || String(a.id || ''),
        day: DL.sunDay(+a.lat, +a.lon, t0)
      },
      arr: {
        id: r.arr || String(b.id || ''),
        day: DL.sunDay(+b.lat, +b.lon, t1)
      },
      flight: DL.flightLight(pts, t0, t1)
    };
  }

  /** Le relief de la route (auto_limits.js routeMoraFt : la plus haute MORA des cases d'un degré traversées, de la base locale, aucun
   *  réseau), lu UNE fois par route ; null tant qu'il n'est pas lu, puis le brief ouvert se redessine. */
  const terrain = {
    key: null,
    v: null
  };

  function terrainOf(r) {
    const pts = (Array.isArray(r.points) ? r.points : []).filter(p => Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon)),
      k = pts.map(p => `${(+p.lat).toFixed(3)},${(+p.lon).toFixed(3)}`).join(';');
    if (k !== terrain.key) {
      terrain.key = k;
      terrain.v = null;
      const db = S()?.ctx?.aerodb;
      // la route entière, puis chaque tronçon (la colonne « MORA » du plan de navigation) : la même lecture, les cases déjà en mémoire
      const mora = (lat, lon) => db.mora(lat, lon);
      if (pts.length >= 2 && db?.mora) Promise.all([routeMoraFt(pts, mora), ...pts.slice(1).map((b, i) => routeMoraFt([pts[i], b], mora))])
        .then(([v, ...legs]) => {
          if (terrain.key !== k) return;
          terrain.v = {
            ...v,
            ids: pts.map(p => String(p.id || '')),
            legs
          };
          if (S()?.brief) draw();
        }, e => console.warn('fuel: the terrain of the route could not be read', e));
    }
    return terrain.v;
  }

  /** Ce que le brief lit, rassemblé depuis l'écran (voir brief.js pour la forme) ; une valeur inconnue est null. */
  function gather() {
    const s = S(),
      C = s.C,
      q = C.q,
      f = s.flight,
      r = f.route || {},
      sheet = C.sheet,
      FM = window.FuelMass,
      mi = C.qIn?.mass,
      t0 = api.wxWhen() ?? Math.round(Date.now() / 1000),
      ck = api.flightClock(t0),
      planned = Date.parse(f.planned_at || ''),
      w = f.wind && Number.isFinite(+f.wind.speedKt) && Number.isFinite(+f.wind.dirDeg) ? {
        dirDeg: +f.wind.dirDeg,
        speedKt: +f.wind.speedKt
      } : null,
      whens = Array.isArray(s.aloft?.whens) ? s.aloft.whens.filter(Number.isFinite) : [],
      aloft = f.windSource?.kind === 'aloft';
    return {
      now: Date.now(),
      flight: {
        dep: r.dep || '',
        arr: r.arr || '',
        altn: r.altn || '',
        text: r.text || '',
        distanceNm: Number.isFinite(+C.nm) && +C.nm > 0 ? +C.nm : +r.distanceNm || null,
        plannedMs: Number.isFinite(planned) ? planned : null,
        levelFt: q.levelFt || +f.level?.ft || null,
        type: f.aircraft?.type || sheet?.icao || '',
        registration: f.aircraft?.registration || ''
      },
      q,
      unit: sheet?.unit || 'kg',
      taxiMin: Number.isFinite(+s.settings.taxiMin) ? +s.settings.taxiMin : null,
      load: s.loadView?.v || null,
      mass: {
        status: FM && mi ? FM.status(mi) : null,
        sources: FM && mi ? FM.sourcesOf(mi.limits) : [],
        fromMission: !!s.mload?.id && s.mload.id === f.mission
      },
      altnJudge: s.altnSay?.id === String(r.altn || '').toUpperCase() ? s.altnSay : null,
      wx: {
        read: !!s.wx,
        at: s.wx?.at || null,
        oldS: api.wxOld,
        stations: api.wxStations().filter(x => x.role === 'dep' || x.role === 'arr' || x.role === 'altn').map(x => ({
          id: x.id,
          role: x.role,
          when: x.when,
          st: x.st,
          metar: s.wx?.metar?.[x.id] || null,
          taf: s.wx?.taf?.[x.id] || null,
          // undefined = non lu (le bandeau de tête le dit), [] = lu sans rien à dire
          trend: s.wx?.metar?.[x.id] ? trendOf(s.wx.metar[x.id]) : undefined,
          rvr: s.wx?.metar?.[x.id] ? rvrOf(s.wx.metar[x.id]) : undefined
        }))
      },
      enroute: {
        windSrc: api.windShort(),
        runSec: aloft ? +s.aloft?.run || null : null,
        wind: w,
        comp: w && Number.isFinite(+r.trackDeg) ? WIND.components(+r.trackDeg, w.dirDeg, w.speedKt) : null,
        isaSpan: q.cruise?.isaSpan || null,
        isaDev: Number.isFinite(+f.isaDev) ? +f.isaDev : null,
        passing: aloft && whens.length ? [Math.min(...whens), Math.max(...whens)] : null
      },
      procs: {
        dep: s.P?.viewOf?.('dep') || null,
        arr: s.P?.viewOf?.('arr') || null
      },
      ils: s.P?.approachAid?.() || '',
      clock: ck?.basis ? {
        blockOff: t0,
        takeoff: ck.at(0),
        landing: ck.at(1)
      } : null,
      nav: Array.isArray(f.quote?.nav?.rows) ? f.quote.nav : null,
      light: ck?.basis ? lightOf(r, ck.at(0), ck.at(1)) : null,
      endurance: endurance({
        q,
        carried: carriedOf(s.loadView?.v, sheet?.unit || 'kg')
      }),
      terrain: terrainOf(r),
      cabin: {
        engine: window.FuelPolicy?.engineClass?.(C.perf, sheet) || '',
        pressurized: sheet?.pressurized === true
      },
      aids: s.aidsRoute?.(r.points) || null,
      pastDate: api.pastDateText()
    };
  }

  /** Les aides de langue et d'unités du modèle (voir brief.js). */
  function helpers(d) {
    const s = S(),
      lang = api.lang(),
      u = d.unit;
    return {
      tt: api.tt,
      esc: api.esc,
      TX: api.TX,
      lang,
      paxKg: window.FuelMass?.PAX_KG,
      kgTxt: api.kgTxt(s.C.sheet),
      fuelTxt: api.fuelTxt,
      fuelNum: (v, unit) => api.fuelTxt(v, unit).replace(/\s(kg|lb)$/, ''),
      hmm: api.hmm,
      distTxt: api.distTxt,
      distNum: api.distNum,
      flTxt: api.flTxt,
      tripTxt: q => api.tripTxt(q, u),
      hhmmZ,
      isaSpanTxt: api.isaSpanTxt,
      fuelUnit: api.fuelUnitOf(u)
    };
  }

  const panelOf = () => S()?.el?.querySelector(':scope > [data-brief]');

  /** Le bouton « Brief » en tête de la carte de l'étape Départ et, à la fin de l'étape Résultat (où le pilote conclut), UNE ligne qui y mène :
   *  « Voir le brief du vol », en lien (même route data-do="brief", même condition : un devis existe) ; retirés sans devis ; le panneau ouvert
   *  sans devis se ferme. */
  function sync() {
    const s = S();
    for (const [sel, label, cls] of [
        ['[data-briefslot]', BV.TX.open, ''],
        ['[data-briefslot2]', BV.TX.openLink, ' class="fu-linkbtn"']
      ]) {
      const slot = s?.body?.querySelector(sel);
      if (!slot) continue;
      const html = available() ? `<button type="button"${cls} data-do="brief" aria-haspopup="dialog">${api.esc(api.tt(label))}</button>` : '';
      if (slot.dataset.h !== html) {
        slot.dataset.h = html;
        slot.innerHTML = html;
        slot.hidden = !html;
      }
    }
    if (s?.brief) available() ? draw() : close(false);
  }

  /** Reconstruit le panneau (à l'ouverture, et quand le devis change tant qu'il est ouvert) : rien n'est réécrit si le HTML ne change pas ; un
   *  pli ouvert par le pilote le reste. */
  function draw() {
    const s = S(),
      panel = panelOf();
    if (!panel || !available()) return;
    const d = gather(),
      h = helpers(d);
    let html;
    try {
      const m = BR.buildBrief(d, h);
      html = BV.html(m, h);
      s.brief.model = m; // ce que « Copier » met en texte : le brief tel qu'il est dessiné
    } catch (e) {
      console.warn('fuel: the brief could not be built', e);
      return;
    }
    if (panel.__html === html) return;
    const open = [...panel.querySelectorAll('details')].map(x => x.open),
      top = panel.scrollTop,
      had = panel.contains(document.activeElement) ? document.activeElement.dataset?.do : null;
    panel.__html = html;
    panel.innerHTML = html;
    panel.querySelectorAll('details').forEach((x, i) => x.open = !!open[i]);
    panel.scrollTop = top;
    if (had) panel.querySelector(`[data-do="${had}"]`)?.focus();
    s.brief.rebuilt = (s.brief.rebuilt || 0) + 1;
  }

  /** « Copier » : le brief dessiné, en texte (brief_text.js), dans le presse-papiers. Copié DANS le geste : rien n'est attendu avant. L'écran
   *  dit UNE chose, la vraie (l'ergonome, 29/12) : copié → la note « Brief copié. » (une information qui s'efface seule) et aucun champ à
   *  l'écran ; refusé (une tablette en http) → le texte montré, sélectionné, dans le champ sous la barre, et la phrase du module (copyManual).
   *  Les deux notes ont UNE clé : celle d'un geste remplace celle du geste d'avant, jamais « copié » à côté du champ d'un refus. Le champ
   *  s'en va seul : à la copie réussie suivante, au redessin, à la croix (close vide le panneau). */
  function copy() {
    const s = S(),
      m = s?.brief?.model,
      box = panelOf()?.querySelector('[data-brcopybox]') || null;
    if (!m) return;
    void copyText(BT.textOf(m, api.tt), {
      box
    }).then(how => {
      const shown = how === 'shown';
      if (!shown && box) box.hidden = true;
      s.ctx?.notify?.(api.tt(shown ? api.TX.copyManual : BV.TX.copied), shown ? 'warn' : 'ok', {
        key: 'fuel-brief-copy'
      });
    }, e => console.warn('fuel: the brief could not be copied', e));
  }

  /** Ouvre le brief : le panneau pris sur le Plan, le focus sur sa croix ; fermer rend le focus au bouton qui l'a ouvert. */
  function open(from) {
    const s = S();
    if (!s || !available()) return;
    let panel = panelOf();
    if (!panel) {
      panel = document.createElement('section');
      panel.className = 'fu-brief';
      panel.dataset.brief = '';
      panel.setAttribute('role', 'dialog');
      panel.setAttribute('aria-modal', 'true');
      panel.setAttribute('aria-label', api.tt(BV.TX.title));
      panel.tabIndex = -1;
      panel.onkeydown = e => e.key === 'Escape' && (e.stopPropagation(), close(true));
      panel.onclick = e => {
        const b = e.target.closest('[data-do]');
        if (b?.dataset.do === 'brclose') close(true);
        else if (b?.dataset.do === 'brprint') window.print();
        else if (b?.dataset.do === 'brcopy') copy();
      };
      s.el.append(panel);
    }
    s.brief = {
      from: from || document.activeElement
    };
    panel.__html = '';
    panel.hidden = false;
    draw();
    // l'impression déplie les parties repliées (le plan de navigation), puis les replie
    s.brief.before = () => {
      s.brief.folded = [...panel.querySelectorAll('details:not([open])')];
      s.brief.folded.forEach(x => x.open = true);
    };
    s.brief.after = () => (s.brief.folded || []).forEach(x => x.open = false);
    window.addEventListener('beforeprint', s.brief.before);
    window.addEventListener('afterprint', s.brief.after);
    s.stops?.push(() => close(false)); // le module démonté : les écouteurs d'impression sont retirés
    s.el.scrollIntoView?.({
      block: 'start'
    });
    panel.scrollTop = 0;
    panel.querySelector('[data-do="brclose"]')?.focus();
  }

  /** Ferme le brief ; refocus : le bouton qui l'a ouvert reprend le focus (le bouton de la carte, s'il a été redessiné). */
  function close(refocus) {
    const s = S(),
      panel = panelOf();
    if (!s?.brief) return;
    const from = s.brief.from;
    window.removeEventListener('beforeprint', s.brief.before);
    window.removeEventListener('afterprint', s.brief.after);
    s.brief = null;
    if (panel) {
      panel.hidden = true;
      panel.innerHTML = '';
      panel.__html = '';
    }
    if (refocus)(from?.isConnected ? from : s.body?.querySelector('[data-do="brief"]'))?.focus();
  }

  return {
    available,
    sync,
    open,
    close,
    gather,
    helpers
  };
}
