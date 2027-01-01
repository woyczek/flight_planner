// V3 fuel — le contrôleur des SIGMET du vol (SPEC § 11 bis) : il lit les SIGMET par la couche météo du cadre (ctx.weather.sigmet), au geste
// (« Lire la météo », ouverture du brief) et D'OFFICE dès que le vol a une route (SOG-1003 lot 2 : `auto: true`, le cadre tient la garde de 30 min
// après tout essai, le repos et le verrou entre les pages) ; il dessine la carte « SIGMET » de l'étape Météo et donne au brief sa
// source « sigmet ». Le classement et les phrases sont sigmet_route.js (pur, importé aussi par la Carte) ; l'horizon est wx_hours.js.
//
// api = { S: () => la page, gone(s), tt, esc, fold, distTxt, ageHtml, wxCause(e) (la cause d'un échec, liste close), wxWhen(), flightClock(t0),
//   fpNow(), briefSync() }.
// createSigmetCtl(api) → { TX (les textes de la carte), fetch(gesture) (lance la lecture sans l'attendre), byBrief(), render() (redessine, et
//   prévoit la lecture d'office : la route, le niveau ou l'heure ont changé) }.
// Ce que le contrôleur pose dans la page : S.sigmet (la lecture), S.sigFail, S.sigReading, S.sigBusy, S.sigRes (le classement gardé), S.sigFir.

import * as SR from './sigmet_route.js';
import * as WH from './wx_hours.js';
import * as WD from './winds.js';
import * as CF from '../../frame/lib/current_flight.js';
import {
  rhumbAt,
  rhumbNm,
  wrapLon
} from '../../frame/lib/geo.js';
import {
  setBriefSource
} from './brief.js'; // le registre des sources du brief

// l'attente des FIR de la route avant une lecture des SIGMET (ergonome, 24 déc. 2026, valeur gardée) : au-delà, c'est un échec de firsAlong
// (décision sur les terrains seuls). Le fait d'AeroDB : « non mesuré ; lecture locale avec lanceur, réseau sinon ». Le cas lent (un appareil sans
// base locale, un hôte qui limite) est déjà dit sans silence par la règle (« pas encore lus pour cette route » si les FIR arrivent après).
const SIG_FIR_WAIT_MS = 10e3;
/** SOG-1003 lot 2 : la lecture d'office se tente au plus une fois par minute et par page (après un échec, ou une page qui se redessine) ; le cadre
 *  n'envoie rien à l'hôte moins de 30 min après le dernier essai de toutes les pages (weather_store.js, `auto`). */
const SIG_AUTO_GAP_MS = 60e3;
/** Un champ de saisie a la main (le pilote écrit : « jamais rien pendant la frappe, en sortant du champ ») : la lecture d'office attend sa sortie. */
const TYPING =
  'textarea, select, [contenteditable="true"], input:not([type="checkbox"]):not([type="radio"]):not([type="button"]):not([type="submit"])';
/** La dernière lecture réussie des SIGMET : { readAt (ms), us (le flux américain était demandé), read (S.sigmet) } ; gardée entre deux montages. */
let sigLast = null;

export function createSigmetCtl(api) {
  const S = () => api.S(),
    {
      gone,
      tt,
      esc,
      fold,
      distTxt,
      ageHtml,
      wxCause,
      wxWhen,
      flightClock,
      fpNow
    } = api;
  /** Lit les SIGMET par la couche météo du cadre (ctx.weather.sigmet, attendue du cadre : sans elle, la carte n'existe pas et rien ne se passe) ;
   *  un échec dit sa cause de la liste close de wxCause, jamais le texte de l'exception. Règle de l'hôte (aviationweather.gov) : seulement avec un
   *  vol, par le bouton « Lire la météo » ou à l'ouverture du brief, JAMAIS d'office ni à la date saisie (corriger le vol n'est pas demander les
   *  SIGMET) : toute autre lecture de la météo des terrains ne demande que ce que le cadre a gardé (cacheOnly, aucune requête) ; au plus une lecture réussie par 30 min (sigLast, gardé entre deux
   *  montages, indépendant de la réserve du cadre) ; le flux américain n'est demandé que si le vol touche les États-Unis (option families: ['isigmet', 'airsigmet'] ; sans elle le cadre ne lit que isigmet,
   *  SR.touchesUs : le seul test, la Carte importe le même). gesture : la lecture vient du bouton ou du brief. */
  async function sigFetch(gesture = false, auto = false) {
    const s = S();
    // pendant toute la lecture (l'attente des FIR puis la demande) la carte dit « lecture en cours », jamais un verdict
    s.sigReading = (s.sigReading || 0) + 1;
    sigRender();
    try {
      await sigRead(gesture, auto);
    } finally {
      s.sigReading--;
      if (!gone(s)) sigRender();
    }
  }
  async function sigRead(gesture, auto = false) {
    const s = S(),
      W = s.ctx.weather,
      offline = s.ctx.net?.online?.() === false || !gesture && !auto;
    if (typeof W?.sigmet !== 'function' || !s.flight) return void(s.sigmet = null);
    if (sigWindow() !== 'ok') return; // hors de l'horizon : aucune requête, ni par le bouton ni par le brief, pas même la copie gardée
    // UN chemin (ergonome, 24 déc. 2026) : la lecture attend que les FIR de la route soient connues, ou déclarées inconnues (pas de base, échec),
    // puis décide de la famille américaine et fait UNE demande
    const firs = await sigFirsReady();
    if (gone(s) || sigWindow() !== 'ok') return;
    const us = sigUs(firs);
    // le pilote a pris un champ pendant l'attente des FIR : rien n'est parti, la minute est rendue et la demande part à la sortie du champ
    if (auto && sigTyping()) return void(s.sigAutoAt = 0);
    // lue il y a moins de 30 min : pas de nouvelle lecture (sauf si le vol touche maintenant les États-Unis et que la lecture n'avait pas le flux américain)
    if (!offline && sigLast && !SR.readDue(sigLast.readAt, Date.now()) && (sigLast.us || !us)) return void(s.sigmet = sigLast.read);
    try {
      const r = await W.sigmet({
        cacheOnly: offline,
        ...(auto && !offline ? {
          auto: true
        } : {}), // SOG-1003 lot 2 : la lecture d'office, que le cadre garde (30 min après tout essai, repos, verrou des pages)
        ...(us ? {
          families: ['isigmet', 'airsigmet']
        } : {}) // le défaut du cadre : isigmet seul
      });
      if (gone(s)) return;
      const missing = SR.missingOf(r?.missing);
      // hors ligne et rien de gardé (items [], at 0) : pas une lecture, la carte dit « non lus », jamais « aucun SIGMET » ; mais une copie
      // gardée vide n'efface jamais une lecture déjà là (une lecture automatique qui finit après celle d'un geste)
      if (!(+r?.at > 0) && offline && s.sigmet) return;
      s.sigmet = +r?.at > 0 ? {
        items: Array.isArray(r?.items) ? r.items : [],
        at: +r.at,
        cached: !!r?.cacheOnly,
        us, // la famille américaine était demandée (sigmetOf : une route qui touche ensuite les États-Unis la dit manquante)
        missing,
        // les éléments que le lecteur du cadre a écartés (une heure non représentable…) : comptés dans le total lu, jamais montrés ; la tête perd alors
        // son total par la règle existante (SR.cardHtml « whole ») — un SIGMET écarté ne disparaît pas en silence (ergonome, 1er janv. 2027 ; K3713)
        skipped: Number.isSafeInteger(+r?.skipped) && +r.skipped > 0 ? +r.skipped : 0
      } : null;
      // une lecture partielle ne compte pas pour la garde de 30 min : le geste suivant relit, l'automatique attend une minute
      if (missing.length) s.wxFailAt = Date.now();
      if (!offline && !r?.cacheOnly && s.sigmet && !missing.length) sigLast = {
        readAt: Date.now(),
        us,
        read: s.sigmet
      }; // seule une lecture réussie en ligne compte pour la garde
      s.sigFail = null;
    } catch (e) {
      if (gone(s)) return;
      // la lecture d'office que le cadre retient (essayée il y a moins de 30 min, ou au repos) : aucune demande n'est partie, rien n'a échoué —
      // la copie gardée sert, sans phrase d'échec ; le geste du pilote, lui, part toujours
      if (auto && e?.paused) return void await sigRead(false);
      s.sigFail = wxCause(e);
      if (s.sigmet) s.sigmet.cached = true; // les anciens SIGMET restent, datés
      s.wxFailAt = Date.now(); // la lecture automatique attend une minute (WX_RETRY_MS), le geste relit aussitôt
      console.warn('fuel: SIGMET not read', e);
      s.ctx.readFailure?.(e, {
        head: tt(SR.TX.failedPlain)
      });
    }
  }
  /** SOG-1003 lot 2 (l'ergonome et Réglages, 31 déc. 2026 : « SIGMET : d'office dès que le vol a une route, au plus toutes les 30 min ») : au
   *  dessin (les dessins d'un même tour réunis, aucune minuterie ni délai de repos), si aucun champ n'a la main, que le vol a une route (deux points placés au moins)
   *  dans l'horizon des SIGMET, en ligne, sans lecture en cours, et que la dernière lecture réussie de cette page a 30 min ou que le vol touche
   *  maintenant les États-Unis : une lecture d'office (`auto: true`). Un champ qui a la main : la lecture part à sa sortie, jamais pendant la frappe. */
  function sigAutoSoon() {
    const s = S();
    if (!s || s.sigAutoTimer) return;
    s.sigAutoTimer = true; // décidée au dessin, sans minuterie : les dessins d'un même tour de code réunis en une décision
    queueMicrotask(() => {
      s.sigAutoTimer = false;
      if (!gone(s)) sigAuto();
    });
  }
  /** Un champ de la page a-t-il la main ? Si oui, la lecture d'office est remise à sa sortie (une seule attente à la fois) : true. */
  function sigTyping() {
    const s = S(),
      f = document.activeElement;
    if (!f || !s.body?.contains(f) || !f.matches?.(TYPING)) return false;
    if (s.sigAutoField !== f) {
      s.sigAutoField = f;
      f.addEventListener('focusout', () => {
        if (s.sigAutoField === f) s.sigAutoField = null;
        if (!gone(s)) sigAutoSoon();
      }, {
        once: true
      });
    }
    return true;
  }

  function sigAuto() {
    const s = S();
    if (!s?.flight || typeof s.ctx.weather?.sigmet !== 'function' || s.ctx.net?.online?.() === false || sigTyping()) return;
    if (s.sigReading > 0 || s.sigBusy || s.wxBusy || Date.now() - (s.sigAutoAt || 0) < SIG_AUTO_GAP_MS) return;
    if (sigPoints().length < 2 || sigWindow() !== 'ok') return;
    if (sigLast && !SR.readDue(sigLast.readAt, Date.now()) && (sigLast.us || !sigUs(s.sigFir?.seen || null))) return;
    s.sigAutoAt = Date.now();
    sigFetch(false, true).then(() => !gone(s) && api.briefSync(), e => console.warn('fuel: SIGMET read', e));
  }
  /** Le vol est-il dans l'horizon des SIGMET (wx_hours.js sigmetWindow) : 'ok', 'early' (départ à plus de SIGMET_HORIZON_H heures) ou 'past'
   *  (arrivée passée). Un vol sans date part maintenant : 'ok', toujours — sans devis ses points ont tous l'heure « maintenant » ARRONDIE à la
   *  seconde, qu'une seconde plus tard disait « passée » : la lecture d'office ouverte à cet instant s'arrêtait après l'attente des FIR, sans
   *  requête, et sa minute de garde la retenait (F486 rouge sous charge, 1er janv. 2027 ; K3717). */
  function sigWindow() {
    const t = wxWhen();
    if (t == null) return 'ok';
    const pts = sigPoints();
    return WH.sigmetWindow(pts[0]?.when ?? t, pts.at(-1)?.when ?? t, Date.now() / 1000);
  }
  /** Le brief ouvert lit les SIGMET (son ouverture est un geste) : sous la garde de 30 min, puis la carte et le brief sont redessinés. */
  async function sigByBrief() {
    const s = S();
    if (s.sigBusy || s.wxBusy) return; // une lecture de la météo est en cours : elle lit déjà ou relira au geste
    s.sigBusy = true;
    try {
      await sigFetch(true);
    } finally {
      s.sigBusy = false;
    }
    if (gone(s)) return;
    sigRender();
    api.briefSync();
  }
  /** Les points du vol pour les SIGMET : position, altitude du profil (comme la lecture en altitude) et heure de passage (wx_hours.js).
   *  Sans argument, les points de la route seuls (les FIR de la route, l'horizon). withProfile (le jugement, classify) : en plus, les ruptures
   *  du chemin vertical (montée, croisière, paliers, descente : profile.path, sinon flightVertical) ramenées sur la route, chacune à sa
   *  position, avec la même altitude du profil et la même heure ; classify interpole en ligne droite entre deux points : sans elles, un vol
   *  direct n'avait d'altitude qu'au départ et à l'arrivée, et un SIGMET traversé en croisière n'était que compté (ergonome, 1er janv. 2027 ;
   *  K3712). Entre deux de ces points, l'altitude du profil est droite : rien d'autre n'est ajouté. */
  function sigPoints(withProfile = false) {
    const pts = (S().flight.route?.points || []).filter(p => Number.isFinite(+p.lat) && Number.isFinite(+p.lon)),
      plan = +S().flight.level?.ft || 0,
      nm = [0];
    for (let i = 1; i < pts.length; i++) nm.push(nm[i - 1] + rhumbNm(pts[i - 1], pts[i]));
    const fp = fpNow(),
      toF = CF.routeNmToFlown(S().flight, fp),
      clock = flightClock(wxWhen() ?? Math.round(Date.now() / 1000)),
      total = nm.at(-1) || 0,
      // le point à d NM de la route (au compas point à point) : l'altitude du profil et l'heure de passage à cette distance
      at = (lat, lon, d) => {
        const c = plan > 0 ? WD.levelAt(pts, nm, plan, d) : null,
          a = c == null ? null : CF.altitudeAt(S().flight, toF(d), {
            cruiseFt: c,
            flown: fp
          });
        return {
          lat,
          lon,
          altFt: c == null ? null : a == null ? c : Math.round(a / 100) * 100,
          when: clock.at(total > 0 ? d / total : 0)
        };
      },
      out = pts.map((p, i) => at(+p.lat, +p.lon, nm[i]));
    if (!withProfile || !(plan > 0) || !(total > 0)) return out;
    // les ruptures du chemin vertical sont en NM du chemin volé : ramenées en NM de la route (toF ne fait que croître : par dichotomie)
    // profile.path vient du fichier du vol (entrée non fiable) : ses entrées lues comme verticalAt les lit (nm ET ft finis), et deux au moins ;
    // sinon le chemin du devis (flightVertical), comme CF.altitudeAt — un chemin abîmé ne ramène jamais le vol direct au sol (Sécurisation, K3714)
    const f = S().flight,
      own = (Array.isArray(f.profile?.path) ? f.profile.path : []).filter(x => Number.isFinite(+x?.nm) && Number.isFinite(+x?.ft)),
      vp = (own.length >= 2 ? own : CF.flightVertical(f, {
        cruiseFt: plan,
        flown: fp
      })?.path) || [],
      back = x => {
        let lo = 0,
          hi = total;
        for (let k = 0; k < 40; k++) {
          const m = (lo + hi) / 2;
          if (toF(m) < x) lo = m;
          else hi = m;
        }
        return (lo + hi) / 2;
      },
      extra = [...new Set(vp.map(v => +v?.nm).filter(Number.isFinite))].map(back).filter(d => d > 0.05 && d < total - 0.05 && !nm.some(x =>
        Math.abs(x - d) < 0.05));
    if (!extra.length) return out;
    return [...nm.map((d, i) => ({
      d,
      p: out[i]
    })), ...extra.map(d => {
      let i = 1;
      while (i < nm.length - 1 && nm[i] < d) i++;
      const a = pts[i - 1],
        z = pts[i],
        g = rhumbAt({
          lat: +a.lat,
          lon: +a.lon
        }, {
          lat: +z.lat,
          lon: +z.lon
        }, nm[i] > nm[i - 1] ? (d - nm[i - 1]) / (nm[i] - nm[i - 1]) : 0);
      return {
        d,
        p: at(g.lat, wrapLon(g.lon), d)
      };
    })].sort((x, y) => x.d - y.d).map(x => x.p);
  }
  /** L'état des SIGMET du vol, pour la carte et pour le brief du vol : { state ('absent' | 'early' | 'past' | 'reading' | 'unread' | 'failed' | 'ok'), fail, res (les SIGMET qui
   *  concernent le vol : items { s, cls, reason, fromNm, toNm, whenS }, undrawn), n, at (ms), cached } ; le classement est gardé tant que
   *  la lecture et les points n'ont pas changé. */
  function sigmetOf() {
    const A = S().sigmet,
      typed = typeof S().ctx.weather?.sigmet === 'function';
    if (!typed) return {
      state: 'absent'
    };
    // hors de l'horizon : un état neutre, jamais le verdict d'une lecture gardée (un SIGMET d'aujourd'hui ne dit rien d'un vol de vendredi)
    const win = sigWindow();
    if (win !== 'ok') return {
      state: win
    };
    // une lecture en cours (l'attente des FIR puis la demande), même sans rien de lu encore : « lecture en cours », jamais « pas encore lus »
    if (S().sigReading > 0) return {
      state: 'reading'
    };
    if (!A) return S().sigFail ? {
      state: 'failed',
      fail: S().sigFail
    } : {
      state: 'unread'
    };
    const pts = sigPoints(),
      judged = sigPoints(true), // le jugement lit le profil entre les points de la route (K3712) ; les FIR, la route seule
      key = JSON.stringify(judged);
    if (pts.length < 2) return {
      state: 'noroute'
    };
    const firs = sigFirs(pts),
      mine = S().sigFir?.key === sigFirKey(pts) ? S().sigFir : null;
    // une lecture en cours, ou les FIR de la route pas encore connues : pas de verdict, pas de phrase verte
    if (S().sigReading > 0 || mine && !mine.done) return {
      state: 'reading'
    };
    // la route touche les États-Unis (terrain ou FIR) et la lecture n'avait pas demandé leur famille (route changée depuis, FIR arrivées après la
    // borne) : la carte et le brief le disent, la phrase verte ne s'affiche jamais ; le bouton « Lire la météo » les lit
    const usUnread = !A.us && sigUs(mine ? mine.seen :
      null); // le fait brut ; les lignes à dire sont à SR.sigmetLines (la règle à un seul endroit)
    if (S().sigRes?.A !== A || S().sigRes.key !== key || S().sigRes.firs !== firs) S().sigRes = {
      A,
      key,
      firs,
      res: SR.classify(A.items, judged, {
        firs
      })
    };
    return {
      state: 'ok',
      res: S().sigRes.res,
      n: A.items.length + (A.skipped || 0),
      at: A.at,
      cached: A.cached,
      missing: A.missing || [],
      skipped: A.skipped || 0, // SR.sigmetLines : la ligne des écartés (jamais une relecture : relire ne les rendrait pas lisibles)
      usUnread,
      ...(S().sigFail ? {
        fail: S().sigFail
      } : {})
    };
  }
  /** Lecture D'OFFICE admise par l'ergonome (24 déc. 2026) sous deux conditions : (1) firsAlong lit les espaces au dépôt des données du pilote par
   *  data.read, aucun autre hôte, une fois par tracé, le résultat gardé (S().sigFir, clé sigFirKey) ; (2) les limites VATSIM ne servent que déjà
   *  gardées sur le poste, jamais par une requête vers VATSIM (tenu par AeroDB ; cas F494).
   *  Les codes des FIR que la route traverse (aerodb.firsAlong), pour ne garder des SIGMET sans zone tracée que ceux de ces FIR ; null tant
   *  que la base ne sait pas le dire, pendant la lecture, ou quand une partie de la route n'est dans aucune FIR connue (uncovered > 0 : la
   *  liste peut être incomplète, on ne trie alors pas). Demandée une fois par route ; sa réponse redessine la carte. */
  function sigFirs(pts) {
    const fn = S().ctx.aerodb?.firsAlong,
      key = sigFirKey(pts);
    if (typeof fn !== 'function') return null;
    if (S().sigFir?.key === key) return S().sigFir.codes;
    const s = S(),
      mine = s.sigFir = {
        key,
        codes: null, // pour le tri des SIGMET sans zone : null si la liste peut être incomplète
        seen: null, // toutes les FIR vues, même si la liste est incomplète : une FIR américaine vue est traversée (sigUs)
        done: false,
        ready: null
      };
    const draw = () => !gone(s) && s.sigFir === mine && sigRender(),
      ask = Promise.resolve().then(() => fn.call(s.ctx.aerodb, pts.slice(0, 500).map(p => ({
        lat: p.lat,
        lon: p.lon
      })))).then(r => {
        if (!r?.ok) return;
        // « seen » sert à UNE décision : demander ou non un flux officiel de plus (airsigmet). Pour elle seule, l'ergonome (24 déc. 2026) admet les
        // limites VATSIM et une liste incomplète (une FIR américaine vue compte ; sans FIR américaine, on décide sur ce qui est connu et sur les
        // terrains, rien de deviné). Jamais pour le tri ni pour un affichage : « codes » reste null dans ces deux cas.
        mine.seen = (r.firs || []).map(f => String(f.code || '').toUpperCase()).filter(Boolean);
        if (!(r.uncovered > 0) && !r.vatsim) mine.codes = mine.seen;
        if (mine.done) draw(); // arrivées après la borne : la carte dit les SIGMET des États-Unis pas encore lus si la route les touche
      }).catch(() => {}); // une base qui ne répond pas : FIR déclarées inconnues, la décision se prend sur les terrains seuls
    // la borne : à SIG_FIR_WAIT_MS, comme un échec de firsAlong (aucun mot neuf)
    mine.ready = Promise.race([ask, new Promise(res => setTimeout(res, SIG_FIR_WAIT_MS))]).then(() => {
      mine.done = true;
      draw();
      return mine.seen;
    });
    return null;
  }
  /** La clé des FIR d'une route : ses positions seules (les heures de passage changent à chaque seconde pour un vol sans date, pas les FIR). */
  const sigFirKey = pts => JSON.stringify(pts.map(p => [p.lat, p.lon]));
  /** Les FIR de la route du moment, attendues : les codes vus, ou null (pas de base, pas de route, échec, ou la borne
   *  SIG_FIR_WAIT_MS passée : traitée comme un échec). */
  async function sigFirsReady() {
    const pts = sigPoints();
    if (pts.length < 2) return null;
    const key = sigFirKey(pts);
    sigFirs(pts);
    return S().sigFir?.key === key ? S().sigFir.done ? S().sigFir.seen : await S().sigFir.ready : null;
  }
  /** Le vol touche-t-il les États-Unis : SR.touchesUs (le seul test) sur ses terrains et sur les FIR données. */
  function sigUs(firs) {
    const r = S().flight.route || {};
    return SR.touchesUs([r.dep, r.arr, r.altn], firs);
  }
  /** SOG-1028 : l'adresse du lien « temps significatif prévu », lue UNE fois au catalogue des sources (ctx.aerodb.sources(), données seules, aucune requête) ; tant qu'elle n'est
   *  pas lue, ou si l'entrée ou le catalogue manque : null, le lien n'est pas dessiné. La carte se redessine quand la lecture rend une adresse. */
  let sigwx; // undefined : pas demandée ; null : en cours ou absente ; chaîne : l'adresse
  function sigwxUrl() {
    if (sigwx !== undefined) return sigwx;
    sigwx = null;
    const s = S();
    Promise.resolve().then(() => s.ctx.aerodb?.sources?.()).then(src => {
      const u = src?.byId?.(SR.SIGWX_SOURCE)?.url;
      if (typeof u === 'string' && u && !gone(s)) sigwx = u, sigRender();
    }).catch(() => {});
    return sigwx;
  }
  /** La carte « SIGMET » de l'étape Météo. */
  function sigRender() {
    sigAutoSoon(); // la route, le niveau ou l'heure ont changé : la lecture d'office y pense (à la sortie du champ s'il y en a un)
    const box = S().body?.querySelector('[data-sigmet]'),
      card = S().body?.querySelector('[data-block="sigmet"]');
    // sans ctx.weather.sigmet la carte n'existe pas : ni titre ni phrase (le brief dit déjà « Non lus pour ce vol : … SIGMET »)
    if (card) card.hidden = sigmetOf().state === 'absent';
    if (!box) return;
    // SOG-1003 lot 3 : le pli « {o} que votre vol ne rencontre pas » fermé est dessiné vide ; son contenu s'écrit à l'ouverture, pour la lecture de ce dessin
    const h = {
        tt,
        esc,
        fold,
        distTxt,
        ageHtml,
        lazy: true,
        isOpen: k => !!S().ui?.open?.[k]
      },
      st = sigmetOf();
    box.innerHTML = SR.cardHtml(h, {
      ...st,
      nowMs: Date.now()
    }) + (st.state === 'absent' ? '' : SR.sigwxHtml(h, sigwxUrl()));
    const off = box.querySelector('details[data-sigoff]');
    if (off && !off.open) off.addEventListener('toggle', () => {
      if (off.open && !off.dataset.filled) off.dataset.filled = '1', off.insertAdjacentHTML('beforeend', SR.offHtml(h, st.res));
    });
  }
  /** Le brief du vol lit les SIGMET du vol par son registre : lus (la liste « Non lus » les quitte) dès que la lecture a répondu, et chaque
   *  SIGMET « sur la route » y devient un point d'attention, de la même ligne que la carte. */
  setBriefSource('sigmet', () => {
    const st = sigmetOf();
    // vol trop loin : pas « non lus, à vérifier ailleurs », une ligne propre en encre ordinaire
    if (st.state === 'early') return {
      read: false,
      later: tt(SR.TX.briefEarly, {
        h: WH.SIGMET_HORIZON_H
      })
    };
    // vol passé : on ne part plus, donc pas « à vérifier ailleurs avant de partir » ; la même liste propre, la MÊME phrase que la carte
    if (st.state === 'past') return {
      read: false,
      later: tt(SR.TX.past)
    };
    if (st.state !== 'ok' || st.fail) return {
      read: false
    };
    // les mêmes lignes que la carte (SR.sigmetLines) : l'avertissement devient un point d'attention, « pas encore lus » va dans la liste propre
    const lines = SR.sigmetLines(tt, st),
      later = lines.find(l => l.kind === 'usUnread');
    return {
      read: true,
      ...(later ? {
        later: later.text
      } : {}),
      on: [...lines.filter(l => l.kind === 'missing' || l.kind === 'skipped').map(l => ({
        text: l.text,
        source: 'aviationweather.gov'
      })), ...(st.res?.items || []).filter(x => x.cls === 'on').map(x => ({
        text: `SIGMET : ${SR.headOf({ tt, distTxt }, x)}`,
        source: [x.s.firName || x.s.icaoId, SR.validOf(tt, x.s, x.whenS)].filter(Boolean).join(' · ')
      }))]
    };
  });
  return {
    TX: SR.TX,
    // lancée, jamais attendue par l'appelant : la météo des terrains se dessine sans attendre les FIR de la route ni les SIGMET (la carte
    // « SIGMET » dit « lecture en cours » et se redessine seule à la fin)
    fetch: gesture => void sigFetch(gesture).catch(e => console.warn('fuel: SIGMET read', e)),
    byBrief: sigByBrief,
    render: sigRender
  };
}
