// V3 fuel — le calcul et le contrôle de route par le moteur RouteSim que le lanceur porte (SOG-0080, SOG-0081 ; AeroDB, travail
// route/compute dans « la forme de l'écran de Carburant », contrat : frame/aerodb/INTEGRATION.md « Route computation › The form of the
// Fuel screen »). La page ne calcule rien : elle envoie une demande fermée, puis lit une réponse qu'elle traite en entrée non fiable
// (bornée, nettoyée). La sorte d'un motif et le nom d'un itinéraire viennent du lanceur, qui lit les textes du moteur.
//
// API :
//   available(launcher) → Promise<boolean> : le lanceur connaît-il route/compute (regen/verbs) ; faux sans lanceur ou sans réponse.
//   dateOf(flight) → la date d'un calcul de route ; warm(launcher, flight, seen) → la préparation du contexte de la route (route/warm),
//   sans attendre, sans rien lire ; voir sa fonction.
//   request({ action, dep, arr, points, text, fl, date, depRunway, arrRunway }) → la demande (champs du contrat seulement, jamais
//     null) : compute = via, les points saisis entre les terrains (passages imposés, huit au plus) ; check = route, le texte saisi.
//   run(launcher, args) → Promise<object | null> : le résultat du travail, null sans réponse.
//   normalize(result, action, asked) → { ok, reason, running (SOG-0658 : l'opération d'un poste occupé), message, errors: [texte], plans: [plan], limitation, gaps: [{ name, reason } | { code: 'direction', known, unknown }],
//     level } : level = { fl, basis: 'request' | 'default' } (SOG-0389 : le niveau du calcul et d'où il vient — sections.fl / fl_basis
//     du moteur d'abord, puis `level` d'une réponse gardée, puis la demande `asked` : sans `fl`, le niveau par défaut du moteur) ou null ;
//     plan = { role ('primary' | 'alternative'), name, route, distanceNm, fl, accepted, errors: [texte], faults, sid, star,
//     segments: [{ from, to, via, state, reasons: [{ kind, text, ruleId }] }] } ; trois itinéraires au plus, un seul en check.
//   Un itinéraire au contrôle incomplet faute de données (RouteSim du 9 nov. 17 h 05 : incomplete: true, ses raisons dans les issues
//     « revue ») porte incomplete et reviews (les raisons, en check seulement : celles de la route contrôlée) ; il n'est jamais accepted.
//   Le contrôle par tronçon et par couche (SOG-0161, AeroDB « la plus longue route contrôlée ») : un plan porte control { controlledPct,
//     incompletePct, fallbackPct, errorPct, sections: [{ layer, control, from, to, nm, reason }] } (ou null), un segment control, layer,
//     controlReason ; control vaut controlled | incomplete | fallback | error, layer SID | LOW | HIGH | FRA | STAR | APP.
//   faultLines(plan) → [{ seg: 'FROM–TO' | '', kind, ruleId, text }] : un écart par ligne (SOG-0134) — chaque motif d'un segment fautif,
//     un segment fautif sans motif, puis les erreurs du moteur qu'aucun motif ne dit déjà (seg vide).

import {
  own,
  own as ownOf,
  plain
} from '../../frame/lib/untrusted.js'; // SOG-0468 (c) : la clé PROPRE d'un objet simple, définie une fois par le cadre
import {
  causeOf,
  floorOf,
  nearOf as nearAdOf,
  verifyOf
} from './route_none.js'; // lot (d) de l'alpha 7 : les causes d'un calcul qui ne rend rien, la marque des voies à vérifier
import {
  isFault
} from '../../frame/lib/fault_text.js'; // une FAUTE du lanceur : un code de sa liste fermée (denied, missing, network, invalid, failed)

export const VERB = 'route/compute';
/** SOG-0390 : un mot du texte de route rendu par le lanceur — identifiant, point NAT (« 54/50 »), ou nom de voie COMPOSÉ, lettres et
 *  chiffres reliés par des tirets (« N10A-N20B », les voies nord-américaines : quatre parts au plus) ; 24 signes au plus ; le reste
 *  est écarté. Le champ Route lit la voie composée (route_model AIRWAY_WORD). */
export const ROUTE_WORD = /^(?:[A-Z0-9/]{1,16}|[A-Z]{1,2}\d{1,4}[A-Z]?(?:-[A-Z]{1,2}\d{1,4}[A-Z]?){1,3})$/;
/** Le texte de route du lanceur, mot à mot (ROUTE_WORD), en majuscules, `max` signes au plus. */
export const routeWords = (v, max = 800) => String(v ?? '').toUpperCase().split(/\s+/).filter(t => t.length <= 24 && ROUTE_WORD.test(t))
  .join(' ').slice(0, max);
const KINDS = ['RAD', 'FRA', 'direction', 'floor', 'ceiling', 'continuity', 'altitude'];
export const CONTROLS = ['controlled', 'incomplete', 'fallback', 'error'];
export const LAYERS = ['SID', 'LOW', 'HIGH', 'FRA', 'STAR', 'APP'];

/** Le lanceur connaît-il le travail route/compute ? (regen/verbs, comme le module Données) */
/** Le lanceur répond-il encore, à l'instant d'un appui (SOG-0208) : available, borné à `ms` (un lanceur arrêté ne laisse pas l'appui
 *  sans suite) ; faux sans lanceur, sans réponse ou sans le verbe. */
export function answers(launcher, ms = 4000) {
  return Promise.race([available(launcher), new Promise(res => setTimeout(() => res(false), ms))]);
}
export async function available(launcher) {
  if (typeof launcher?.call !== 'function' || typeof launcher?.job !== 'function') return false;
  try {
    const r = await launcher.call('regen/verbs');
    return Array.isArray(r?.verbs) && r.verbs.includes(VERB);
  } catch {
    return false;
  }
}

const text = (v, n) => String(v ?? '').replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, n);
const ident = v => {
  const x = text(v, 12).toUpperCase();
  return /^[A-Z0-9]{1,12}$/.test(x) ? x : '';
};
/** SOG-0411 (D) : l'extrémité d'un tronçon — un identifiant, ou un point de coordonnées écrit comme dans le message NAT (« 51/50 »,
 *  « 5130/30 ») ; '' sinon (avant : « 51/50 » était refusé, la ligne lisait « RESNO– »). */
const endId = v => {
  const x = text(v, 12).toUpperCase();
  return /^(?:[A-Z0-9]{1,12}|\d{2,4}\/\d{2,3})$/.test(x) ? x : '';
};
/** SOG-0296 : ce que la réponse dit de son cache (AeroDB, `cache: { hit, computedAt, until }`) — { hit: true, at: ISO } quand le résultat
 *  vient du cache du poste, null sinon (une entrée non fiable : seule une date lisible passe). */
const cacheOf = c => c && typeof c === 'object' && c.hit === true && Number.isFinite(Date.parse(c.computedAt)) ? {
  hit: true,
  at: new Date(Date.parse(c.computedAt)).toISOString()
} : null;
const num = (v, lo, hi) => Number.isFinite(+v) && v !== null && v !== '' && +v >= lo && +v <= hi ? +v : null;

/** SOG-0514 : les vitesses de l'avion pour le moteur, tirées du devis de Carburant `q` (fiche de l'avion, fiche APD en référence, écart
 *  ISA du jour) et de la fiche APD `apd` — { speed_kt, climb_fpm, descent_fpm, terminal_speed_kt? }, entiers positifs ; null sans devis
 *  complet (le moteur prend alors ses défauts, 450 kt et 2 000 ft/min). Le moteur n'a qu'UNE pente de montée et UNE de descente : le
 *  vario MOYEN jusqu'au niveau déposé (niveau ÷ durée de la montée du devis ; la descente : le dernier niveau de croisière `endFt`, celui
 *  d'où le devis descend, palier compris, ÷ sa durée — comme verticalProfile) pose le sommet de montée
 *  et le début de descente au bon moment (AeroDB, 19/11) ; les mêmes chiffres que le profil écrit pour la Carte (verticalProfile).
 *  speed_kt : la TAS de croisière SANS vent, ce que l'IFPS juge. terminal_speed_kt : la Badin de montée initiale de la fiche APD (sous
 *  5 000 ft, là où sont les procédures), sinon omis. Entrées bornées (la fiche APD vient du dossier de données : non fiable). type : le
 *  code du type de la fiche APD, nommé dans la phrase de la vitesse terminale bornée (SOG-0721). */
export function perfFields(q, apd = null, type = '') {
  const lvl = num(q?.levelFt, 1, 70000),
    end = num(q?.endFt, 1, 70000) ?? lvl, // le niveau d'où le devis descend (model.js : levels.at(-1).ft), sinon le niveau déposé
    cm = num(q?.climb?.min, .1, 600),
    dm = num(q?.descent?.min, .1, 600),
    tas = +q?.cruise?.tas,
    ias = +apd?.climbInitial?.iasKt;
  if (!lvl || !cm || !dm || !(tas > 0)) return null;
  // SOG-0721 (l'ergonome) : une valeur hors de ce que le moteur accepte part à la BORNE la plus proche, jamais omise ; `bound` (non
  // énumérable : la demande ne le recopie pas) dit lesquelles, pour la phrase de la page (route_bounds.js)
  const raw = {
      speed_kt: tas,
      climb_fpm: lvl / cm,
      descent_fpm: end / dm,
      ...(ias > 0 ? {
        terminal_speed_kt: ias
      } : {})
    },
    out = {},
    bound = [];
  for (const [k, v] of Object.entries(raw)) {
    const [lo, hi] = PERF_BOUNDS[k],
      r = Math.round(v),
      used = Math.min(hi, Math.max(lo, r));
    out[k] = used;
    if (used !== r) bound.push({
      k,
      v: r,
      lo,
      hi,
      used,
      // SOG-0721 (l'ergonome) : la TAS du devis au niveau déposé et le vario MOYEN jusqu'à lui sont recalculés à ce niveau (fl) ; la
      // descente et la vitesse terminale partent telles que la fiche les écrit
      ...(k === 'speed_kt' || k === 'climb_fpm' ? {
        fl: Math.round(lvl / 100)
      } : {}),
      ...(k === 'terminal_speed_kt' ? {
        type: String(type || '').slice(0, 8)
      } : {})
    });
  }
  return Object.defineProperty(out, 'bound', {
    value: bound
  });
}
/** SOG-0721 : les bornes de la demande du moteur (tools/route_engine/plan.py check_request, SOG-0532), les mêmes que celles de la page. */
export const PERF_BOUNDS = {
  speed_kt: [30, 1500],
  climb_fpm: [50, 20000],
  descent_fpm: [50, 20000],
  terminal_speed_kt: [30, 400]
};
/** SOG-0514 : les quatre champs de vitesse du moteur, s'ils sont des entiers positifs (perfFields) — rien d'autre n'est recopié. */
const PERF_KEYS = ['speed_kt', 'climb_fpm', 'descent_fpm', 'terminal_speed_kt'];

/** La demande fermée du contrat (voir l'en-tête) : un champ absent est omis, jamais envoyé vide ou null (le lanceur refuserait). */
export function request({
  action,
  dep,
  arr,
  points,
  text: typed,
  fl,
  date,
  depRunway,
  arrRunway,
  alternatives = true,
  sections = false,
  perf = null
}) {
  const check = action === 'check',
    out = {
      action: check ? 'check' : 'compute',
      adep: ident(dep).slice(0, 4),
      adest: ident(arr).slice(0, 4),
      date: text(date, 25) || new Date().toISOString().slice(0, 16)
    };
  if (Number.isInteger(fl) && fl >= 10 && fl <= 660) out.fl = fl;
  if (/^[0-9]{2}[LRC]?$/.test(String(depRunway || ''))) out.rwyDep = String(depRunway);
  if (/^[0-9]{2}[LRC]?$/.test(String(arrRunway || ''))) out.rwyArr = String(arrRunway);
  // SOG-0514 : les vitesses de l'avion, au calcul comme au contrôle (perfFields) ; absentes : le défaut du moteur
  for (const k of PERF_KEYS)
    if (Number.isInteger(perf?.[k]) && perf[k] > 0) out[k] = perf[k];
  if (check) {
    // SOG-0380 : le mot « aérodrome/piste » du champ (« LFPO/02 », SOG-0089) n'est pas un point pour le moteur (« Point inconnu dans AeroDB :
    // LFPO/02 ») : le départ ou l'arrivée seul dans le texte, sa piste dans son champ quand aucune n'est choisie ; un autre terrain intact
    const words = text(typed, 600).toUpperCase().split(/\s+/).filter(Boolean);
    out.route = words.map(w => {
      const m = /^([A-Z]{4})\/([0-9]{2}[LRC]?)$/.exec(w);
      if (!m || (m[1] !== out.adep && m[1] !== out.adest)) return w;
      const k = m[1] === out.adep && (w === words[0] || m[1] !== out.adest) ? 'rwyDep' : 'rwyArr';
      if (!out[k]) out[k] = m[2];
      return m[1];
    }).join(' ');
  } else {
    out.via = (Array.isArray(points) ? points : []).slice(1, -1).map(p => ident(p?.id)).filter(Boolean).slice(0, 8);
    // SOG-0296 : la première demande sans variantes (la route de tête en 1 à 3 s), la seconde avec
    if (alternatives) out.alternatives = true;
    out.proposals = true; // un plan impossible rend les propositions de repli du moteur, marquées proposal (AeroDB 9a7f1dde3, SOG-0161)
    // SOG-0354 (L2b 3, AeroDB 39e81766c) : un vol qui traverse l'océan demande le découpage par sections (route NAT du jour publiée,
    // sections calculées de part et d'autre) ; le moteur rend view.sections, null quand l'option ne s'applique pas
    if (sections === true) out.sections = true;
  }
  return out;
}

/** Un appel du travail route/compute ; le résultat ({ ok, … }), ou, sans résultat, la RAISON dite (SOG-0206 : « le contrôle n'a pas répondu »
 *  sans cause) : { ok: false, reason: 'busy' (un autre travail du poste tourne : 409), 'offline' (lanceur injoignable), 'stopped' (travail
 *  arrêté ou interrompu), 'failed' (le travail a échoué sans résultat) } ; null sans lanceur (rien n'a été demandé). */
export async function run(launcher, args, {
  signal
} = {}) {
  if (typeof launcher?.job !== 'function') return null;
  try {
    // SOG-0296 : `signal` arrête le travail (regen/job/cancel) : la seconde demande, quand l'entrée change
    const r = await launcher.job('regen/job', {
      set: 'route',
      verb: 'compute',
      args,
      why: 'flight-plan' // SOG-0916 b (c) : pourquoi ce travail part (la liste des travaux du lanceur le dit) : le plan de vol de l'écran
    }, signal ? {
      signal
    } : undefined);
    if (r?.result && typeof r.result === 'object') return r.result;
    // SOG-0688 (le fait d'AeroDB) : un 400 est un refus des arguments à la porte (aucun travail) — « invalid », dit en français
    const reason = r?.status === 409 ? 'busy' : r?.status === 400 ? 'invalid' : r?.offline ? 'offline' : r?.cancelled || ['cancelled',
      'interrupted'
    ].includes(r?.state) ? 'stopped' : 'failed';
    return {
      ok: false,
      reason,
      // SOG-0688 : le statut et le message du lanceur gardés pour le diagnostic (jamais montrés : le message est anglais)
      ...(Number.isInteger(r?.status) ? {
        status: r.status
      } : {}),
      ...(typeof r?.message === 'string' ? {
        launcherSaid: r.message.slice(0, 200)
      } : {}),
      ...(isFault(r) ? {
        code: r
          .code // le CODE d'une faute du lanceur, gardé pour sa phrase (faultWords) : « un fichier manque » n'est pas « erreur du lanceur »
      } : {}),
      // SOG-0658 : l'opération que le poste occupé fait (le 409 du lanceur, bornée par frame/lib/launcher.js runningOf), pour la phrase du cadre
      ...(reason === 'busy' && r?.running && typeof r.running === 'object' ? {
        running: r.running
      } : {})
    };
  } catch {
    return {
      ok: false,
      reason: 'offline'
    };
  }
}

/** SOG-0529 (niveau « Auto ») : le travail route/levels d'AeroDB (frame/aerodb/INTEGRATION.md, « the levels of a trip in one call ») —
 *  au plus LEVELS_MAX niveaux par appel, dans l'ordre des préférences de l'appelant. */
export const LEVELS_MAX = 12;
const CONNECTORS = ['procedure', 'direct', 'none'],
  STOPS = ['first-valid', 'end', 'cancelled', 'time'],
  LEVEL_FAILS = ['invalid', 'failed', 'busy', 'offline',
    'stopped'
  ]; // SOG-0954 : plus de refus « no-rad » (le calcul se fait sans RAD, noRad)
/** Les arguments de route/levels : ceux de route/compute (forme de l'écran, `request`) sans `action`, `fl` ni `route`, plus `levels` (les
 *  FL dans l'ordre des préférences, LEVELS_MAX au plus) et `first_valid: false` (tous les niveaux jugés : le choix reste à Carburant). */
export function levelsArgs(computeArgs, levels, {
  firstValid = false
} = {}) {
  const {
    action,
    fl,
    route,
    ...rest
  } = computeArgs || {};
  return {
    ...rest,
    levels: (Array.isArray(levels) ? levels : []).filter(v => Number.isInteger(v) && v >= 10 && v <= 660).slice(0, LEVELS_MAX),
    // SOG-0908 (l'ergonome) : « Auto » s'arrête au premier niveau valide (le moteur ne cherche pas les suivants)
    first_valid: firstValid === true
  };
}
/** SOG-0908 b : les arguments de route/compute { action: 'parity' } (AeroDB) — les aérodromes et la date du calcul, et le niveau `fl`
 *  (centaines de pieds) qui dit quelle coupure compte (000°/180° sous le FL195, 090°/270° au-dessus). */
export function parityArgs(computeArgs, fl) {
  const {
    adep,
    adest,
    date
  } = computeArgs || {};
  return {
    action: 'parity',
    adep,
    adest,
    date,
    fl
  };
}
/** Les causes d'une parité « undecided » que le moteur peut donner (une liste fermée : toute autre valeur est oubliée). */
const PARITY_WHY = ['near-cut', 'hemisphere-change', 'no-table', 'unknown-airport', 'no-variation'];
/** SOG-0908 b : la parité de la route magnétique du tracé direct, demandée au moteur sans recherche de route — { ok: true, parity
 *  ('odd' | 'even' | 'undecided'), why (PARITY_WHY ou null) } ; { ok: false, reason } sans réponse lisible (un lanceur qui ne connaît
 *  pas l'action, un poste pris, un échec) : l'appelant cherche alors comme avant. Une entrée non fiable, lue bornée. */
export async function parity(launcher, args, {
  signal
} = {}) {
  if (typeof launcher?.job !== 'function' || !Number.isInteger(args?.fl) || args.fl < 10 || args.fl > 660) return {
    ok: false,
    reason: 'failed'
  };
  try {
    const r = await launcher.job('regen/job', {
        set: 'route',
        verb: 'compute',
        args
      }, signal ? {
        signal
      } : undefined),
      x = r?.result && typeof r.result === 'object' && !Array.isArray(r.result) ? r.result : null;
    if (!x || x.ok !== true || !['odd', 'even', 'undecided'].includes(x.parity)) return {
      ok: false,
      reason: r?.status === 409 ? 'busy' : 'failed'
    };
    const tm = Number.isFinite(x.track_mag) && x.track_mag >= 0 && x.track_mag <= 360 ? Math.round(x.track_mag) % 360 : null;
    return {
      ok: true,
      parity: x.parity,
      why: PARITY_WHY.includes(x.why) ? x.why : null,
      // SOG-0908 b (l'ergonome) : la route magnétique du tracé direct, en degrés entiers (0 à 359), pour la phrase ; null sinon
      trackMag: tm
    };
  } catch {
    return {
      ok: false,
      reason: 'offline'
    };
  }
}
/** SOG-0908 b : le niveau `fl` (centaines de pieds, milliers ronds) est-il de la série « odd » du moteur — 010, 030 … 190 sous le FL195,
 *  210, 230 … 390 au-dessus, puis 410, 450, 490 (le pas de 4 000 ft au-dessus du FL410) ; « even » : l'autre série. */
export function oddSeries(fl) {
  return fl < 410 ? fl / 10 % 2 === 1 : (fl - 410) % 40 === 0;
}
export const WARM = 'route/warm';
/** La date d'un calcul de route (route/compute, route/levels, route/warm) : celle du vol (planned_at), sinon maintenant, à la minute. */
export function dateOf(flight) {
  const when = Date.parse(flight?.planned_at || '');
  return new Date(Number.isFinite(when) ? when : Date.now()).toISOString().slice(0, 16);
}
/** Optimisation, 30 déc. 2026 (branche v3w-route-warm, décision du relais) : le lanceur prépare le contexte d'un calcul de route (la base, les
 *  voies, le RAD) du départ de `flight` (un code de quatre signes) pour sa date (dateOf), à côté de tout travail : jamais à la place d'un
 *  geste, jamais un 409 ; un calcul qui arrive pendant la préparation l'attend et la réutilise. La page ne lit RIEN de la réponse et ne dit
 *  rien : un échec se tait. Envoyée seulement à un lanceur qui annonce le verbe (regen/verbs, lu une fois par `seen`), une fois au plus par
 *  (départ, date) pour la vie de l'écran (`seen`, un Set de l'appelant). Deux déclencheurs (module.js) : le champ départ QUITTÉ (setAd,
 *  jamais à la frappe) ; le calcul automatique qui partira vraiment (levelAuto). Rend une promesse jamais rejetée, null sinon. */
export function warm(launcher, flight, seen) {
  const dep = String(flight?.route?.dep || ''),
    date = dateOf(flight),
    key = `${dep}|${date}`;
  if (typeof launcher?.job !== 'function' || typeof launcher?.call !== 'function' || !(seen instanceof Set) || !/^[A-Z0-9]{4}$/.test(dep) ||
    seen.has(key)) return null;
  seen.add(key);
  seen.verb ||= Promise.resolve().then(() => launcher.call('regen/verbs')).then(r => Array.isArray(r?.verbs) && r.verbs.includes(WARM),
    () => false);
  return seen.verb.then(ok => ok ? launcher.job('regen/job', {
    set: 'route',
    verb: 'warm',
    args: {
      date
    }
  }) : null).then(() => undefined, () => undefined);
}
/** Un appel de route/levels : le résultat BRUT ({ ok, … }), ou, sans résultat, { ok: false, reason } comme run ; null sans lanceur. */
export async function levels(launcher, args, {
  signal,
  onProgress
} = {}) {
  if (typeof launcher?.job !== 'function') return null;
  try {
    // SOG-0563 : le pas du travail (done, total : un niveau jugé de plus), lu borné, rendu à l'appelant
    const prog = typeof onProgress === 'function' ? st => {
        const d = Number.isInteger(st?.done) && st.done >= 0 && st.done <= LEVELS_MAX ? st.done : null,
          t = Number.isInteger(st?.total) && st.total > 0 && st.total <= LEVELS_MAX ? st.total : null;
        if (d !== null && t !== null) onProgress(d, t);
      } : undefined,
      r = await launcher.job('regen/job', {
        set: 'route',
        verb: 'levels',
        args,
        why: 'auto-level' // SOG-0916 b (c) : la lecture des niveaux du choix « Auto »
      }, signal || prog ? {
        ...(signal ? {
          signal
        } : {}),
        ...(prog ? {
          onProgress: prog
        } : {})
      } : undefined);
    if (r?.result && typeof r.result === 'object') return r.result;
    return {
      ok: false,
      reason: r?.status === 409 ? 'busy' : r?.status === 400 ? 'invalid' : r?.offline ? 'offline' : r?.cancelled || ['cancelled',
          'interrupted'
        ].includes(r?.state) ?
        'stopped' : 'failed',
      // SOG-0916 : l'opération que le poste occupé fait (le 409 du lanceur, bornée par frame/lib/launcher.js runningOf), pour la ligne du niveau
      ...(r?.status === 409 && r?.running && typeof r.running === 'object' ? {
        running: r.running
      } : {})
    };
  } catch {
    return {
      ok: false,
      reason: 'offline'
    };
  }
}
/** La réponse de route/levels lue bornée (une entrée non fiable) : { ok: true, levels: [{ fl, ok, valid, connector, reason,
 *  semicircular, verdict }], conformingTried, firstValidConforming, noConformingValid, stopped,
 *  asked, cache } — un niveau hors de FL10 à FL660 oublié, une raison de 200 signes au plus ; ou { ok: false, reason } (raison de la liste). */
export function levelsRead(res) {
  if (!res || typeof res !== 'object') return null;
  if (res.ok !== true) return {
    ok: false,
    reason: LEVEL_FAILS.includes(res.reason) ? res.reason : 'failed',
    // SOG-0916 : un poste occupé dit son opération (lue par frame/lib/busy.js opName, jamais écrite telle quelle)
    ...(res.reason === 'busy' && res.running && typeof res.running === 'object' && !Array.isArray(res.running) ? {
      running: res.running
    } : {})
  };
  const noRad = res.noRad === true, // SOG-0954 : chaque niveau calculé SANS contrôle RAD (aucun classeur sur le poste)
    list = (Array.isArray(res.levels) ? res.levels : []).slice(0, LEVELS_MAX).map(x => ({
      fl: Number.isInteger(x?.fl) && x.fl >= 10 && x.fl <= 660 ? x.fl : null,
      ok: x?.ok === true,
      valid: x?.valid === true,
      connector: CONNECTORS.includes(x?.connector) ? x.connector : 'none',
      reason: text(x?.reason, 200),
      // SOG-0530 (lot B) : warning | undecided | ok | no_table, null sans contrôle ; jamais un blocage (valid ne le lit pas)
      semicircular: SEMICIRCULAR.includes(x?.semicircular) ? x.semicircular : null,
      // SOG-0540 : le verdict du niveau (violates | unverifiable | conform, le mot de route/compute) ; null d'une réponse plus ancienne ;
      // SOG-0954 : sans RAD, jamais « conforme » (rien n'a été contrôlé), le niveau dit incomplet (noRad)
      verdict: VERDICTS.includes(x?.verdict) && !(noRad && x.verdict === 'conform') ? x.verdict : null,
      noRad,
      // SOG-0545 « Auto » (AeroDB K499, K504) : la route du niveau, sa distance, ses points (bornés comme ceux de route/compute) et les
      // comptes de ses deux listes (« Non vérifiable : N points », « enfreint N règles connues »)
      route: routeWords(text(x?.route, 800)),
      distanceNm: num(x?.distance_nm, 0, 19999),
      points: pointsOf(x?.points),
      unverifiableCount: count(x?.unverifiable_count),
      violationsCount: count(x?.violations_count)
    })).filter(x => x.fl !== null);
  const flIn = v => Number.isInteger(v) && v >= 10 && v <= 660;
  return {
    ok: true,
    noRad, // SOG-0954 : la réponse SANS contrôle RAD — la ligne d'avertissement d'« Auto » (route_refused.js noRadSpan)
    levels: list,
    // SOG-0530 lot C (AeroDB e3f5f476f) : les niveaux essayés qui suivent la règle semi-circulaire, le premier valide d'entre eux, et
    // « aucun niveau conforme n'a de route valide » — dits par le moteur, jamais déduits par l'écran
    conformingTried: (Array.isArray(res.conforming_tried) ? res.conforming_tried : []).slice(0, LEVELS_MAX).filter(flIn),
    firstValidConforming: flIn(res.first_valid_conforming) ? res.first_valid_conforming : null,
    noConformingValid: res.no_conforming_valid === true,
    stopped: STOPS.includes(res.stopped) ? res.stopped : 'end',
    asked: Number.isInteger(res.asked) && res.asked >= 0 && res.asked <= LEVELS_MAX ? res.asked : list.length,
    // SOG-0563 (AeroDB, cache des résultats) : comme route/compute, { hit: true, at } quand la réponse vient du cache du poste, sinon null
    cache: cacheOf(res.cache)
  };
}

/** Un compte entier de 0 à 999, sinon 0 (une entrée non fiable). */
const count = v => Number.isInteger(v) && v >= 0 && v <= 999 ? v : 0;
/** SOG-0545 « Auto » : la ligne d'un niveau de route/levels (lue par levelsRead) dans la forme d'un itinéraire de route/compute (altOf),
 *  pour la liste des routes : son verdict et ses comptes (uCount : les points non vérifiables ; violations : les règles enfreintes), la
 *  règle semi-circulaire (semiOut), son raccord ; sans nom (route/levels n'en donne pas) ni tronçons. */
export function levelPlan(x) {
  const p = altOf({
    route: x?.route,
    distanceNm: x?.distanceNm,
    fl: x?.fl,
    verdict: x?.verdict,
    incomplete: x?.noRad === true, // SOG-0954 : un niveau calculé sans RAD n'est jamais présenté comme contrôlé
    points: x?.points
  }, 'level', []);
  return {
    ...p,
    accepted: p.accepted && x?.valid === true,
    violations: p.faulty ? Math.max(1, count(x?.violationsCount)) : 0,
    uCount: p.verdict === 'unverifiable' ? Math.max(1, count(x?.unverifiableCount)) : 0,
    // le niveau hors de la règle semi-circulaire (dit sur la ligne ; route/levels n'en donne pas le détail : pas de pli)
    semiOut: x?.semicircular === 'warning',
    connector: CONNECTORS.includes(x?.connector) ? x.connector : 'none'
  };
}

/** Un tronçon de la réponse, borné : sa sorte prise dans la liste du contrat (sinon « altitude », comme le lanceur). */
function segOf(s) {
  return {
    from: endId(s?.from),
    to: endId(s?.to),
    via: text(s?.via, 24).toUpperCase(), // SOG-0390 : une voie composée tient
    state: s?.state === 'error' ? 'error' : 'ok',
    control: CONTROLS.includes(s?.control) ? s.control : '',
    layer: LAYERS.includes(s?.layer) ? s.layer : '',
    controlReason: text(s?.controlReason, 200),
    reasons: (Array.isArray(s?.reasons) ? s.reasons : []).slice(0, 5).map(x => ({
      kind: KINDS.includes(x?.kind) ? x.kind : 'altitude',
      text: text(x?.text, 200),
      // SOG-0787 (AeroDB 1686e1539) : le code et les valeurs de la raison, ceux de `violations`, bornés comme eux ; sans code : `other`
      code: /^[a-z][a-z_]{0,39}$/.test(text(own(x, 'code'), 40)) ? text(own(x, 'code'), 40) : 'other',
      values: valuesOf(own(x, 'values')),
      // la règle du livre RAD (ou d'un point FRA) : un identifiant court, rien d'autre (entrée non fiable)
      ruleId: /^[A-Z0-9][A-Z0-9_./-]{0,23}$/i.test(String(x?.ruleId ?? '')) ? String(x.ruleId).toUpperCase() : ''
    })).filter(x => x.text)
  };
}
/** Les écarts d'un itinéraire, un par ligne (voir l'en-tête) ; 200 au plus. */
export function faultLines(plan) {
  const out = [],
    said = new Set();
  for (const sg of plan?.segments || []) {
    if (sg.state !== 'error') continue;
    const seg = `${sg.from}–${sg.to}`;
    if (!sg.reasons.length) out.push({
      seg,
      kind: '',
      ruleId: '',
      text: ''
    });
    for (const r of sg.reasons) {
      said.add(r.text);
      out.push({
        seg,
        kind: r.kind,
        ruleId: r.ruleId,
        text: r.text
      });
    }
  }
  for (const e of plan?.errors || [])
    if (!said.has(e) && ![...said].some(t => e.includes(t) || t.includes(e))) out.push({
      seg: '',
      kind: '',
      ruleId: '',
      text: e
    });
  return out.slice(0, 200);
}
/** La procédure d'un côté (identifiant AeroDB « LFPO.SID.ELCOB2Q.RW24 », vérifié par sa forme) : { id, name } ou null. */
function procOf(p, kind) {
  const id = String(p?.id || '');
  return new RegExp(`^[A-Z0-9]{4}\\.${kind}\\.[A-Z0-9.]{1,60}$`).test(id) ? {
    id,
    name: text(p?.name, 20).toUpperCase()
  } : null;
}
/** Le contrôle d'un itinéraire (voir l'en-tête), borné : des pourcentages de 0 à 100, cinquante tronçons au plus ; null sans contrôle. */
function controlOf(c) {
  if (!c || typeof c !== 'object') return null;
  const pct = v => num(v, 0, 100) !== null ? Math.round(+v) : 0;
  return {
    controlledPct: pct(c.controlledPct),
    incompletePct: pct(c.incompletePct),
    fallbackPct: pct(c.fallbackPct),
    errorPct: pct(c.errorPct),
    sections: (Array.isArray(c.sections) ? c.sections : []).slice(0, 50).map(x => ({
      layer: LAYERS.includes(x?.layer) ? x.layer : '',
      control: CONTROLS.includes(x?.control) ? x.control : '',
      from: endId(x?.from),
      to: endId(x?.to),
      nm: num(x?.nm, 0, 20000) !== null ? Math.round(+x.nm) : null,
      reason: text(x?.reason, 200)
    })).filter(x => x.control)
  };
}
/** SOG-0263 : les routes NAT d'un itinéraire (view.nat_of du moteur) : { tracks: ['A'], issued: 'JJ/MM' | '', stale } ; null sans
 *  track. Lettres de track seules (une ou deux capitales, six au plus), date à sa forme, périmée seulement si vrai. */
/** SOG-0354 (L2b 3 et suite, AeroDB) : le découpage de la réponse (`sections` de la vue d'AeroDB : { candidates, tried, chosen, cost,
 *  source, free, rejected, depart, sections: [{ name, from, to, nm, cost, expanded, seconds, proof }] }, null sans l'option), lu comme une
 *  entrée non sûre — propriétés propres ; six sections au plus, la preuve « published », « computed » ou « created » (la route libre créée
 *  quand aucune route NAT du jour ne convient) seulement (une autre : la section est écartée), extrémités par motif, distance bornée, la
 *  lettre de la route NAT tirée du nom « track E » d'une section publiée ; les routes NAT écartées et pourquoi (`rejected` : six au plus,
 *  lettre par motif, phrase bornée à 160 signes, sans caractère de commande ni marque de format ; un « route NAT E : » en tête retiré, la
 *  page le dit) ; l'heure de départ absente de la demande (`depart.basis` = 'none' : la validité horaire des routes NAT n'a pas été vérifiée ;
 *  'request' sinon). Chaque route écartée garde son code (`direction`, `level`, `time`, `rad`, `network` ; '' sinon) et les niveaux
 *  qu'elle offre (SOG-0389 : `levels`, entiers de FL10 à FL660, vingt au plus, triés). { list, rejected, noTime } ; null sans rien. */
const REJ_CODES = ['direction', 'level', 'time', 'rad', 'network'];
/** SOG-0391 (b) : une heure UTC du moteur (« 2026-11-17T13:32Z », secondes et fraction admises) ou de la demande (« 2026-11-17T07:57 »,
 *  l'heure UTC de toISOString) ramenée à la minute, « AAAA-MM-JJTHH:MMZ » ; '' pour toute autre forme (un décalage horaire compris). */
export function isoMinute(v) {
  const m = /^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2})(?::\d{2}(?:\.\d{1,6})?)?Z?$/.exec(text(v, 32));
  return m && Number.isFinite(Date.parse(`${m[1]}Z`)) ? `${m[1]}Z` : '';
}

/** SOG-0411 (E) : une route écartée pour l'heure à une heure près (AeroDB 733af8fbf, `near`) — { minutes (1 à 60), side ('late' : partir
 *  au plus tard à `depart` ; 'early' : au plus tôt), depart (« AAAA-MM-JJTHH:MMZ ») } ; null pour toute autre forme. */
function nearOf(v) {
  const own = k => ownOf(v, k),
    m = own('minutes'),
    side = own('side'),
    depart = isoMinute(own(side === 'late' ? 'depart_until' : 'depart_from'));
  return Number.isInteger(m) && m >= 0 && m <= 60 && ['late', 'early'].includes(side) && depart ? {
    minutes: m,
    side,
    depart
  } : null;
}
/** SOG-0391 (b) : les champs de l'heure d'une route NAT écartée pour l'HEURE ou, SOG-0391 (b bis), pour le NIVEAU (AeroDB, champs de (a))
 *  — `at` (le passage de son entrée), `entry` (le point), `from` / `to` (la fenêtre du message) — lus comme une entrée non sûre ; rien pour
 *  un autre code. */
function timeOf(x) {
  const own = k => ownOf(x, k);
  if (own('code') !== 'time' && own('code') !== 'level') return {};
  const id = text(own('entry'), 12).toUpperCase();
  return {
    at: isoMinute(own('at')),
    // SOG-0403 R1 (AeroDB 733af8fbf) : où l'heure a été jugée — au 30° ouest (« 30W ») ou à l'entrée de la route (« entry ») ; '' sinon
    point: ['30W', 'entry'].includes(own('point')) ? own('point') : '',
    near: nearOf(own('near')),
    entry: PT_ID.test(id) ? id : '',
    from: isoMinute(own('from')),
    to: isoMinute(own('to'))
  };
}

function proofOf(v) {
  const list = own(v, 'sections');
  if (!own(v, 'sections') && !own(v, 'rejected')) return null;
  const end = x => {
      const t = text(x, 12).toUpperCase();
      return PT_ID.test(t) ? t : '';
    },
    out = [];
  for (const x of Array.isArray(list) ? list.slice(0, 6) : []) {
    const proof = own(x, 'proof'),
      from = end(own(x, 'from')),
      to = end(own(x, 'to'));
    if (!['published', 'computed', 'created'].includes(proof) || !from || !to) continue;
    const m = /^track\s+([A-Z]{1,2})$/i.exec(text(own(x, 'name'), 20));
    out.push({
      from,
      to,
      nm: num(own(x, 'nm'), 0, 20000),
      proof,
      track: proof === 'published' && m ? m[1].toUpperCase() : ''
    });
  }
  const rej = own(v, 'rejected'),
    raw = (Array.isArray(rej) ? rej : []).slice(0, 40),
    rejected = raw.slice(0, 6).map(x => {
      const t = text(own(x, 'track'), 4).toUpperCase(),
        why = text(own(x, 'text'), 160).replace(/\p{Cf}/gu, '').replace(/^route\s+NAT\s+[A-Z]{1,2}\s*:\s*/i, '').trim();
      const code = own(x, 'code'),
        lv = own(x, 'levels');
      return /^[A-Z]{1,2}$/.test(t) && why ? {
        track: t,
        why,
        code: REJ_CODES.includes(code) ? code : '',
        levels: [...new Set((Array.isArray(lv) ? lv : []).slice(0, 40).filter(n => Number.isInteger(n) && n >= 10 && n <= 660))]
          .sort((a, b) => a - b).slice(0, 20),
        ...timeOf(x)
      } : null;
    }).filter(Boolean),
    noTime = own(own(v, 'depart'), 'basis') === 'none',
    // SOG-0391 (b) : l'entrée de l'océan de la route PRISE (`sections.entry` : point et heure estimée ; rien sans heure de départ)
    en = own(v, 'entry'),
    entry = isoMinute(own(en, 'time')) ? {
      point: end(own(en, 'point')),
      time: isoMinute(own(en, 'time'))
    } : null,
    // SOG-0391 (b) : la cause, comptée sur toutes les routes écartées (quarante au plus) — l'heure, le niveau, le sens ; l'heure de passage
    // la plus tôt et la fenêtre du message, lues dans les champs des routes écartées pour l'heure, jamais dans leur phrase
    codes = raw.filter(x => /^[A-Z]{1,2}$/.test(text(own(x, 'track'), 4).toUpperCase())).map(x => own(x, 'code')),
    times = raw.filter(x => own(x, 'code') === 'time').map(timeOf),
    // SOG-0391 (b bis) : les niveaux offerts par les routes écartées pour le NIVEAU (entiers de FL10 à FL660, uniques, triés, vingt au plus)
    // — de CES routes seulement (règle de l'ergonome, 17/11) : le passage de son entrée dans sa fenêtre, ou sans ces champs (vol sans
    // heure : la validité n'est pas vérifiée) ; une borne absente laisse la fenêtre ouverte de ce côté
    inWindow = t => !t.at || (!t.from || t.at >= t.from) && (!t.to || t.at <= t.to),
    offered = [...new Set(raw.filter(x => own(x, 'code') === 'level' && inWindow(timeOf(x))).flatMap(x => (Array.isArray(own(x, 'levels')) ?
      own(x, 'levels') : []).slice(0, 40)).filter(n => Number.isInteger(n) && n >= 10 && n <= 660))].sort((a, b) => a - b).slice(0, 20),
    win = times.find(x => x.from && x.to) || {},
    cause = {
      time: codes.filter(c => c === 'time').length,
      level: codes.filter(c => c === 'level').length,
      direction: codes.filter(c => c === 'direction').length,
      levels: offered,
      at: times.map(x => x.at).filter(Boolean).sort()[0] || '',
      // le point du jugement de ce passage le plus tôt (30W | entry | '')
      point: (times.filter(x => x.at).sort((a, b) => a.at < b.at ? -1 : a.at > b.at ? 1 : 0)[0] || {}).point || '',
      from: win.from || '',
      to: win.to || ''
    };
  return out.length || rejected.length || noTime || entry ? {
    list: out,
    rejected,
    noTime,
    entry,
    cause,
    // SOG-0391 (b) : le sens du vol dit par le moteur (« east » | « west ») ; '' sinon (rien n'est deviné)
    direction: ['east', 'west'].includes(own(v, 'direction')) ? own(v, 'direction') : ''
  } : null;
}

function natOf(n) {
  if (!n || typeof n !== 'object') return null;
  const tracks = [...new Set((Array.isArray(n.tracks) ? n.tracks : []).map(t => String(t ?? '').toUpperCase()).filter(t =>
    /^[A-Z]{1,2}$/.test(t)))].slice(0, 6);
  return tracks.length ? {
    tracks,
    issued: /^\d{2}\/\d{2}$/.test(String(n.issued ?? '')) ? String(n.issued) : '',
    stale: n.stale === true
  } : null;
}
/** SOG-0372 (c, point 3) : les points d'un itinéraire tels que le moteur les a placés (`points`, view.points_of d'AeroDB, afac50be9) — une
 *  entrée non sûre : 600 au plus, propriétés propres seulement, identifiant par motif (nom de 2 à 12 signes, ou point NAT « 54/50 »),
 *  latitude ±90, longitude ±180, 5 décimales, un nom une fois ; un point illisible est écarté. */
const PT_ID = /^(?:[A-Z0-9]{2,12}|\d{2,4}\/\d{2,3})$/;

function pointsOf(list) {
  const out = [],
    seen = new Set();
  for (const p of (Array.isArray(list) ? list : []).slice(0, 600)) {
    if (!p || typeof p !== 'object') continue;
    const own = k => Object.hasOwn(p, k) ? p[k] : undefined,
      id = text(own('id'), 12).toUpperCase(),
      lat = num(own('lat'), -90, 90),
      lon = num(own('lon'), -180, 180);
    if (!PT_ID.test(id) || lat === null || lon === null || seen.has(id)) continue;
    seen.add(id);
    out.push({
      id,
      lat: Math.round(lat * 1e5) / 1e5,
      lon: Math.round(lon * 1e5) / 1e5
    });
  }
  return out;
}
/** SOG-0532 (3), SOG-0531 : les verdicts du moteur, jamais confondus. */
const VERDICTS = ['conform', 'unverifiable', 'violates'];
/** SOG-0530 (lot B d'AeroDB) : les avertissements du niveau de croisière (la règle semi-circulaire de l'AIP de France) — un niveau hors
 *  règle, une route trop près d'une coupure, une déclinaison inconnue : le groupe « Niveau de croisière », jamais le verdict. */
const LEVEL_CODES = ['level_semicircular', 'level_rule_near_limit', 'level_rule_no_variation'],
  SEMICIRCULAR = ['warning', 'undecided', 'ok', 'no_table'];
/** SOG-0530 : le contrôle semi-circulaire d'un itinéraire, de `levelRule` (une entrée non sûre ; AeroDB b083e967a) — { note, warnings } :
 *  note 'table_missing' (le tableau de la France n'est pas lu), 'abroad' (des tronçons de croisière hors de France ou d'un État inconnu :
 *  zones non vide ou unlocated > 0 ; vérifiée en France seulement) ou null ; warnings : le nombre des niveaux hors règle (le {n} du
 *  groupe), entier borné, null sans lui. */
function levelRuleOf(a) {
  const v = plain(own(a, 'levelRule')),
    zones = own(v, 'zones'),
    unlocated = own(v, 'unlocated'),
    n = own(v, 'warnings');
  return {
    note: own(v, 'table_missing') === true ? 'table_missing' : Array.isArray(zones) && zones.length || Number.isInteger(unlocated) &&
      unlocated > 0 ? 'abroad' : null,
    warnings: Number.isInteger(n) && n >= 0 && n <= 999 ? n : null
  };
}
/** SOG-0532 (3) : les valeurs d'une raison (une entrée non sûre) : seize clés au plus, nommées en minuscules (jamais __proto__) ; un
 *  nombre fini, un booléen, une chaîne (80 signes) ou une liste (douze) de chaînes (24 signes) ou de nombres finis (SOG-0530 : les
 *  niveaux proposés, `suggested`) ; le reste écarté. Jamais du HTML : l'écran les pose par textContent ou esc. */
function valuesOf(v) {
  const out = {};
  if (!v || typeof v !== 'object' || Array.isArray(v)) return out;
  for (const k of Object.keys(v).slice(0, 16)) {
    if (!/^[a-z][a-z_]{0,23}$/.test(k)) continue;
    const x = v[k];
    if (typeof x === 'number' && Number.isFinite(x)) out[k] = x;
    else if (typeof x === 'boolean') out[k] = x;
    else if (typeof x === 'string') out[k] = text(x, 80);
    else if (Array.isArray(x)) out[k] = x.slice(0, 12).filter(s => typeof s === 'string' || typeof s === 'number' && Number.isFinite(s))
      .map(s => typeof s === 'string' ? text(s, 24) : s).filter(s => s !== '');
  }
  return out;
}
/** SOG-0532 (3) : une liste de raisons { code, values, text } du moteur, bornée : quarante au plus, un code en minuscules (sinon
 *  'other'), le texte français à 300 signes. */
function reasonsOf(list) {
  return (Array.isArray(list) ? list : []).slice(0, 40).filter(x => x && typeof x === 'object').map(x => {
    const code = text(own(x, 'code'), 40); // la clé PROPRE (frame/lib/untrusted.js, K479 : pas de nouvelle copie du garde)
    return {
      code: /^[a-z][a-z_]{0,39}$/.test(code) ? code : 'other',
      values: valuesOf(own(x, 'values')),
      text: text(own(x, 'text'), 300)
    };
  });
}
/** SOG-0532 lot 2 (AeroDB c93f3cb25) : les règles du RAD non vérifiées d'un itinéraire, par État (une entrée non sûre) : quarante
 *  États au plus, un code d'État de deux lettres, les comptes entiers bornés, quarante règles au plus par État { id, reason } (la
 *  référence telle qu'Eurocontrol la cite, la raison en code ; la feuille et la ligne du classeur ne sont pas lues). */
function notVerifiedOf(list) {
  const int = v => Number.isInteger(v) && v >= 0 && v <= 99999 ? v : 0;
  return (Array.isArray(list) ? list : []).slice(0, 40).filter(x => x && typeof x === 'object').map(x => {
    const state = text(own(x, 'state'), 4).toUpperCase(), // la clé PROPRE (frame/lib/untrusted.js, K479)
      items = own(x, 'items');
    return {
      state,
      flown: int(own(x, 'flown')),
      spaces_only: int(own(x, 'spaces_only')),
      items: (Array.isArray(items) ? items : []).slice(0, 40).filter(i => i && typeof i === 'object').map(i => {
        const reason = own(i, 'reason');
        return {
          id: text(own(i, 'id') ?? '', 32),
          // l'endroit de la route (lot 2 bis d'AeroDB, 6c0987086 : un tronçon « UL607 KOK–BUPAL », 62 signes au plus) ; '' sans lui
          target: text(own(i, 'target') ?? '', 80),
          reason: typeof reason === 'string' && /^[a-z][a-z_]{0,31}$/.test(reason) ? reason : 'unread'
        };
      }).filter(i => i.id)
    };
  }).filter(x => /^[A-Z]{2}$/.test(x.state));
}
/** SOG-0669 : une liste d'États du moteur (une entrée non sûre) — des préfixes OACI (« LF », ou le code d'une zone sans aérodrome),
 *  majuscules, deux à quatre signes, chacun une fois, quarante au plus. */
function statesOf(list) {
  return [...new Set((Array.isArray(list) ? list : []).filter(x => typeof x === 'string' && /^[A-Z0-9]{2,4}$/.test(x)))].slice(0, 40);
}
/** Un itinéraire de la réponse, borné. */
function altOf(a, role, errors, reviews = []) {
  const segments = (Array.isArray(a?.segments) ? a.segments : []).slice(0, 800).map(segOf).filter(s => s.from && s.to),
    faults = Math.max(segments.filter(s => s.state === 'error').length, Math.round(num(a?.faults, 0, 999) || 0)),
    // SOG-0532 (3) : une route qui enfreint une règle connue (la meilleure rendue faute de route conforme : faulty, verdict 'violates',
    // ses violations) — jamais acceptée ; le nombre des règles enfreintes, borné (une violation sans tronçon n'est pas un tronçon en erreur)
    vio = Array.isArray(a?.violations) ? Math.min(a.violations.length, 300) : 0,
    faulty = a?.faulty === true || a?.verdict === 'violates' || vio > 0,
    unv = reasonsOf(a?.unverifiable),
    keep = unv.filter(r => r.code !== 'rad_unread' || (Number.isInteger(r.values.flown) && r.values.flown > 0));
  return {
    role,
    name: text(a?.name, 60),
    route: routeWords(text(a?.route, 800)), // SOG-0390 : la voie composée (« N10A-N20B ») gardée
    distanceNm: num(a?.distanceNm, 0, 19999),
    fl: num(a?.fl, 0, 700) !== null ? Math.round(+a.fl) : null,
    incomplete: a?.incomplete === true,
    proposal: a?.proposal === true, // une proposition de repli d'un plan impossible : jamais validée, montrée à part
    accepted: !faulty && !faults && !errors.length && a?.incomplete !== true && a?.proposal !==
      true, // un contrôle incomplet n'est jamais présenté comme contrôlé
    faulty, // SOG-0532 (3)
    violations: faulty ? vio || faults || 1 : 0,
    // SOG-0532 (3) : le verdict (le plus grave : enfreint > non vérifiable > conforme ; null d'une réponse plus ancienne) et ses raisons ;
    // lot 2 (l'ergonome) : une ligne d'État sans règle portant sur la route n'en est pas une, et des règles qui ne portent que sur des
    // espaces ne rendent jamais la route « non vérifiable » (une note à part, spacesOnly)
    verdict: faulty ? 'violates' : !VERDICTS.includes(a?.verdict) ? null : a.verdict === 'unverifiable' && unv.length && !keep.length ?
      'conform' : a.verdict,
    reasons: {
      violates: reasonsOf(a?.violations),
      unverifiable: keep
    },
    spacesOnly: unv.filter(r => r.code === 'rad_unread').reduce((n, r) => n + (Number.isInteger(r.values.spaces_only) && r.values
      .spaces_only >
      0 ? Math.min(r.values.spaces_only, 99999) : 0), 0),
    notVerified: notVerifiedOf(a?.notVerified), // SOG-0532 lot 2 : les règles du RAD non vérifiées, par État
    // SOG-0530 : les avertissements du niveau de croisière (à part des deux groupes du verdict) et la note hors compte
    levelWarn: reasonsOf(a?.warnings).filter(r => LEVEL_CODES.includes(r.code)),
    levelRule: levelRuleOf(a),
    errors,
    reviews: a?.incomplete === true ? reviews : [],
    faults,
    sid: procOf(a?.sid, 'SID'),
    star: procOf(a?.star, 'STAR'),
    control: controlOf(a?.control),
    nat: natOf(a?.nat),
    points: pointsOf(a?.points), // SOG-0372 (c, point 3) : les positions du moteur, connues du champ Route quand l'itinéraire est pris
    // lot (d) de l'alpha 7 (Optimisation, 23 déc. 2026) : la route emprunte des voies lues dans les pages du SIA, pas encore recoupées
    verify: verifyOf(a),
    segments
  };
}

/** La réponse du travail, nettoyée (voir l'en-tête). Les erreurs du moteur (issues de niveau error) vont à la route saisie en check ;
 *  en compute, sans itinéraire possible, la première dit pourquoi. */
/** SOG-0389 (b) : le niveau du calcul et d'où il vient, lu comme une entrée non sûre — `sections.fl` et `sections.fl_basis` du moteur
 *  ('request' | 'default') d'abord ; sinon `level` d'une réponse gardée sur l'appareil (route_alts.json) ; sinon la demande : sans `fl`,
 *  le moteur a pris son niveau par défaut. FL entier de 10 à 660 ou null ; null sans base connue. */
function levelOf(res, asked, plans) {
  const fl = n => Number.isInteger(n) && n >= 10 && n <= 660 ? n : null,
    sec = own(res, 'sections'),
    kept = own(res, 'level'),
    basis = ['request', 'default'].includes(own(sec, 'fl_basis')) ? own(sec, 'fl_basis') : ['request', 'default'].includes(own(kept,
      'basis')) ? own(kept, 'basis') : asked && typeof asked === 'object' ? (fl(asked.fl) !== null ? 'request' : 'default') : '';
  return basis ? {
    fl: fl(own(sec, 'fl')) ?? fl(own(kept, 'fl')) ?? plans[0]?.fl ?? null,
    basis
  } : null;
}

/** SOG-0391 (b) : l'heure de départ du calcul — celle que le moteur dit avoir prise (`sections.depart.time`), sinon celle d'une réponse
 *  gardée sur l'appareil (`depart`), sinon celle de la demande (`date`) — et si elle était l'heure présente faute d'heure du vol
 *  (`now` : posé par la page sur la demande, gardé avec la réponse). { time: « AAAA-MM-JJTHH:MMZ », now } ; null sans heure lisible. */
function departOf(res, asked) {
  const kept = own(res, 'depart');
  // le moteur dit n'avoir pris aucune heure (`depart.basis` = 'none') : aucune heure de départ n'est dite
  if (own(own(own(res, 'sections'), 'depart'), 'basis') === 'none') return null;
  const time = isoMinute(own(own(own(res, 'sections'), 'depart'), 'time')) || isoMinute(own(kept, 'time')) || isoMinute(own(asked, 'date'));
  return time ? {
    time,
    now: own(kept, 'now') === true || own(asked, 'now') === true
  } : null;
}
/** SOG-0391 (b) : ce que la page garde de `sections` avec la réponse (route_alts.json), pour que la preuve, la route libre et sa cause se
 *  relisent après un rechargement : les seules clés que proofOf et levelOf lisent, bornées comme ils les bornent ; relu par eux. */
export function sectionsKept(v) {
  // SOG-0470 (Sécurisation) : une valeur simple bornée — un texte de 200 signes, un nombre fini, un booléen ; rien d'autre
  const leaf = x => typeof x === 'string' ? x.slice(0, 200) : typeof x === 'number' ? Number.isFinite(x) ? x : null : typeof x ===
    'boolean' ?
    x :
    null,
    // un objet réduit à ses champs lus (liste blanche), chacun une valeur simple bornée ; null s'il n'est pas un objet
    pick = (o, keys, more = {}) => o && typeof o === 'object' && !Array.isArray(o) ? Object.fromEntries([...keys.filter(k => Object.hasOwn(
      o,
      k)).map(k => [k, leaf(o[k])]), ...Object.entries(more).filter(([k]) => Object.hasOwn(o, k)).map(([k, f]) => [k, f(o[k])])]) : null,
    levels = x => (Array.isArray(x) ? x : []).slice(0, 40).filter(n => Number.isInteger(n) && n >= 0 && n <= 1000),
    near = x => pick(x, ['minutes', 'side', 'depart_from', 'depart_until']);
  if (!v || typeof v !== 'object' || Array.isArray(v)) return null;
  return {
    sections: (Array.isArray(own(v, 'sections')) ? own(v, 'sections').slice(0, 6) : []).map(x => pick(x, ['proof', 'from', 'to', 'name',
      'nm'
    ])).filter(Boolean),
    rejected: (Array.isArray(own(v, 'rejected')) ? own(v, 'rejected').slice(0, 40) : []).map(x => pick(x, ['track', 'text', 'code',
      'entry', 'at', 'point', 'from', 'to'
    ], {
      levels,
      near
    })).filter(Boolean),
    depart: pick(own(v, 'depart'), ['basis', 'time', 'now']),
    entry: pick(own(v, 'entry'), ['point', 'time']),
    direction: leaf(own(v, 'direction')),
    fl: leaf(own(v, 'fl')),
    fl_basis: leaf(own(v, 'fl_basis'))
  };
}

/** SOG-0401 (AeroDB 9929e1afa) : ce que le contrôle RAD a décidé et ce qu'il a laissé à examiner (`res.rad`), lu comme une entrée non
 *  sûre : decided, review, findings, total, listed (entiers de 0 à 1 000 000), cut (vrai seulement si vrai), unknown_spaces (60 au plus :
 *  { space, rules: 30 identifiants au plus }), items (1 500 au plus : { id, reason, assessment, sheet }, textes bornés) ; null sans livre
 *  RAD. Les clés sont celles de l'entrée : relu tel quel depuis route_alts.json. */
export function radOf(v) {
  const int = x => Number.isInteger(x) && x >= 0 && x <= 1e6 ? x : 0;
  if (!v || typeof v !== 'object' || Array.isArray(v)) return null;
  const arr = (x, n) => Array.isArray(x) ? x.slice(0, n) : [];
  return {
    // SOG-0771 : l'édition des règles (« Valid From », une date AAAA-MM-JJ réelle, sinon '') et leur lecture par le moteur (l'entier
    // RULES_READING d'AeroDB, sinon null) : gardées avec une route prise, comparées à celles de la séance (copy_said.js keptState)
    start: (d => /^\d{4}-\d{2}-\d{2}$/.test(d) && Number.isFinite(Date.parse(`${d}T00:00:00Z`)) ? d : '')(text(own(v, 'start'), 10)),
    reading: Number.isInteger(own(v, 'reading')) && own(v, 'reading') >= 0 && own(v, 'reading') <= 1e6 ? own(v, 'reading') : null,
    decided: int(own(v, 'decided')),
    review: int(own(v, 'review')),
    findings: int(own(v, 'findings')),
    total: int(own(v, 'total')),
    listed: int(own(v, 'listed')),
    cut: own(v, 'cut') === true,
    unknown_spaces: arr(own(v, 'unknown_spaces'), 60).map(u => ({
      space: text(own(u, 'space'), 24),
      rules: arr(own(u, 'rules'), 30).map(r => text(r, 24)).filter(Boolean)
    })).filter(u => u.space),
    // SOG-0539 (AeroDB K500) : les règles du RAD qui nomment un terrain du vol ET visent un espace non lu, par terrain (départ, arrivée :
    // deux au plus) ; références de 20 signes, cent au plus ; `total` jamais sous le nombre listé (une entrée non fiable)
    terrain_rules: arr(own(v, 'terrain_rules'), 2).map(x => {
      const rules = arr(own(x, 'rules'), 100).map(r => text(r, 20)).filter(Boolean);
      return {
        role: own(x, 'role') === 'arr' ? 'arr' : own(x, 'role') === 'dep' ? 'dep' : '',
        ad: text(own(x, 'ad'), 8).toUpperCase(),
        rules,
        total: Math.max(int(own(x, 'total')), rules.length)
      };
    }).filter(x => x.role && x.ad && x.total > 0),
    items: arr(own(v, 'items'), 1500).map(x => ({
      id: text(own(x, 'id'), 32),
      reason: text(own(x, 'reason'), 200),
      assessment: text(own(x, 'assessment'), 40),
      sheet: text(own(x, 'sheet'), 40)
    })).filter(x => x.id)
  };
}

/** Une variante seule de la réponse `res` (altsMore), relue comme une réponse : elle garde `noRad` (SOG-0954 : une variante calculée sans RAD
 *  n'est jamais dite contrôlée — K2015). */
export const altAnswer = (res, a) => ({
  ok: true,
  alternatives: [a],
  noRad: res?.noRad === true
});
/** SOG-0401, SOG-0954 : ce qu'une réponse gardée sur l'appareil (route_alts.json) retient du RAD — le contrôle (radOf) et son absence
 *  (noRad : vrai seulement si vrai), relus par normalize. */
export const radKept = res => ({
  rad: radOf(res?.rad),
  noRad: res?.noRad === true
});

export function normalize(res, action = 'compute', asked = null) {
  if (!res || res.ok !== true) return {
    ok: false,
    reason: ['invalid', 'failed', 'busy', 'offline', 'stopped'].includes(res?.reason) ? res.reason : 'failed',
    cause: causeOf(res), // lot (d) : le calcul n'a rien rendu, sa cause dite par le CODE du moteur (route_none.js), jamais par son texte
    floor: floorOf(res), // `below-airways` : le plancher des voies, un entier borné, et le terrain proche (route_none.js)
    near: nearAdOf(res),
    ...(isFault(res) ? {
      code: res.code // une faute du lanceur : son code, lu par refusedText (route_refused.js)
    } : {}),
    ...(res?.reason === 'busy' && res?.running && typeof res.running === 'object' ? {
      running: res.running // SOG-0658 : lu par ctx.launcher.busy.text du cadre, jamais écrit tel quel
    } : {}),
    message: text(res?.message, 300),
    errors: [],
    plans: [],
    limitation: '',
    gaps: [],
    cache: null
  };
  const check = action === 'check',
    errors = (Array.isArray(res.issues) ? res.issues : []).slice(0, 300).filter(x => x?.level === 'error').map(x => text(x?.text, 300))
    .filter(Boolean).slice(0, 5),
    reviews = (Array.isArray(res.issues) ? res.issues : []).slice(0, 300).filter(x => x?.level === 'review').map(x => text(x?.text, 300))
    .filter(Boolean).slice(0, 5),
    plans = (Array.isArray(res.alternatives) ? res.alternatives : []).slice(0, check ? 1 : 3)
    .map((a, i) => altOf(a, i ? 'alternative' : 'primary', check ? errors : [], check ? reviews : []))
    .filter(p => p.route);
  // SOG-0354 (L2b 3) : le découpage est celui de l'itinéraire calculé (le premier) ; jamais pour une proposition de repli
  // SOG-0954 (l'ergonome, 18/12) : une réponse SANS classeur RAD (noRad) n'est jamais une route contrôlée — ses itinéraires sont dits
  // incomplets, sans verdict « conforme » ni « 0 écart contrôlé » (une route qui enfreint une règle connue le reste)
  if (res.noRad === true) plans.filter(p => !p.faulty).forEach(p => Object.assign(p, {
    incomplete: true,
    accepted: false,
    verdict: null
  }));
  const proof = check ? null : proofOf(res.sections);
  if (proof && plans[0] && plans[0].role === 'primary' && !plans[0].proposal) plans[0].proof = proof;
  return {
    ok: true,
    reason: '',
    cause: plans.length ? null : causeOf(res), // lot (d) : sans itinéraire, la cause dite par le code du moteur
    floor: plans.length ? null : floorOf(res),
    near: plans.length ? '' : nearAdOf(res),
    message: !plans.length && errors[0] ? errors[0] : text(res.message, 300),
    errors,
    // SOG-0788 (G, l'ergonome) : le code et les valeurs d'une erreur ou d'une revue, le jour où AeroDB leur en donne (reasonsOf :
    // `other` et {} sans code, le texte borné) ; l'écran les compose alors comme `violations` — d'ici là il lit `errors` et `reviews`
    issueReasons: {
      error: reasonsOf((Array.isArray(res.issues) ? res.issues : []).filter(x => x?.level === 'error')).slice(0, 5),
      review: reasonsOf((Array.isArray(res.issues) ? res.issues : []).filter(x => x?.level === 'review')).slice(0, 5)
    },
    plans,
    level: check ? null : levelOf(res, asked, plans),
    depart: check ? null : departOf(res, asked),
    rad: radOf(res.rad), // SOG-0401
    noRad: res.noRad ===
      true, // SOG-0954 : calculée sans contrôle RAD (aucun classeur sur le poste) : la ligne d'avertissement, la marque de la Carte
    limitation: text(res.limitation, 400),
    // SOG-0161 (AeroDB 329847a19) : ce que la réponse est — une route calculée, des propositions de repli, rien ; déduit des itinéraires
    // pour une réponse plus ancienne
    status: ['computed', 'proposal', 'none', 'faulty'].includes(res.status) ? res.status : !plans.length ? 'none' : plans[0].proposal ?
      'proposal' : plans[0].faulty ? 'faulty' : 'computed', // SOG-0532 (3) : 'faulty', la meilleure route rendue fautive
    cache: cacheOf(res.cache),
    // SOG-0669 (AeroDB) : le sens des voies est une entrée sans phrase — { code: 'direction', known, fallback, unknown }, les États en
    // préfixes OACI (quarante au plus, deux à quatre signes) ; écrite par l'écran dans sa langue (route_limits.js) ; SOG-0748 : fallback,
    // les États dont le sens vient du réseau X-Plane local (le pire état de leurs zones : unknown, puis fallback, puis known)
    gaps: (Array.isArray(res.gaps) ? res.gaps : []).slice(0, 8).map(g => own(g, 'code') === 'direction' ? {
      code: 'direction',
      known: statesOf(own(g, 'known')),
      fallback: statesOf(own(g, 'fallback')),
      unknown: statesOf(own(g, 'unknown'))
    } : {
      name: text(g?.name, 80),
      reason: text(g?.reason, 300)
    }).filter(g => g.code === 'direction' ? g.known.length + g.fallback.length + g.unknown.length > 0 : g.name)
  };
}
