// V3 aerodb — la prise automatique du RAD d'EUROCONTROL : `radEnsure(facts)` demande au lanceur de prendre le RAD d'un vol, `radState()` dit où il en est (lecture seule, aucun réseau).
// Le contrat est fermé (cadrage de l'ergonome, 23 déc. 2026) : états et causes ci-dessous, rien d'autre ne sort de ce fichier. AeroDB ne juge RIEN du vol (VFR, niveau, zone, cycle) :
// c'est le lanceur, avant tout réseau, qui répond `not-needed` ou `out-of-range`. Ce fichier envoie les cinq faits, jamais autre chose, et rend toujours `{ state, reason?, status? }`.
(() => {
  'use strict';
  if (window.AeroDBRadTake) return;
  // les états que la page lit (la ligne de Carburant, le panneau de Données) : held = le livre du cycle est là ; read = il vient d'être lu ; unchanged = déjà tenu, rien demandé ;
  // queued = mis en file derrière un autre travail ; running = la prise tourne ; refused = l'hôte a refusé (status) ; failed = n'a pas abouti (reason) ; not-needed, out-of-range = rien à faire
  const STATES = ['held', 'read', 'unchanged', 'queued', 'running', 'refused', 'failed', 'not-needed', 'out-of-range'];
  // les points FRA (31 déc. 2026, BUGS : le MÊME verbe, la clé `fra` de sa réponse quand la prise des points FRA est allumée côté lanceur) : held = le classeur du cycle était là ; read = il vient d'être lu ; refused, failed comme ci-dessus
  const FRA_STATES = ['held', 'read', 'refused', 'failed'];
  // ce que la prise prend (1er janv. 2027, Carburant : ne pas écrire « RAD » quand seuls les points FRA sont pris) : `taking` (la lecture de l'état, PENDANT le travail), `took` (la réponse de la prise, à la fin : ce que l'appel a demandé au réseau), `counted` (un échec
  // dont l'essai est compté : plus d'essai d'office avant le cycle suivant ; faux = rien de retenu, hors ligne) ; listes fermées, une autre valeur est omise
  const PARTS = ['rad', 'fra'];
  const TOOK = ['rad', 'fra', 'both'];
  const REASONS = ['http', 'network', 'too-large', 'too-slow', 'format', 'archive', 'no-book', 'cycle', 'shape', 'write', 'child'];
  const ICAO = /^[A-Z0-9]{4}$/;
  const DAY = /^\d{4}-\d{2}-\d{2}$/;
  const RULES = /^[A-Za-z]{1,3}$/; // la lettre du plan de vol, ou le mot que porte la ligne de route : le lanceur juge (`rules != 'V'`)
  const none = () => ({
    state: 'not-needed'
  });
  const usable = launcher => typeof launcher?.job === 'function' && !!launcher.info?.() && !launcher.info().lan;
  /** Les faits du vol, ramenés à la liste fermée du verbe ; null si un fait manque ou est mal formé (rien n'est alors envoyé). `noRad` et toute autre clé sont ignorés. */
  const factsOf = f => {
    if (!f || typeof f !== 'object') return null;
    const dep = String(f.dep || '').trim().toUpperCase(),
      arr = String(f.arr || '').trim().toUpperCase(),
      fl = Number(f.fl),
      date = String(f.date || '');
    if (!ICAO.test(dep) || !ICAO.test(arr) || !Number.isInteger(fl) || fl < 0 || fl > 999 || !DAY.test(date)) return null;
    const rules = typeof f.rules === 'string' && RULES.test(f.rules) ? f.rules : undefined;
    return {
      dep,
      arr,
      fl,
      date,
      ...(rules ? {
        rules
      } : {})
    };
  };
  /** Un état fermé { state, reason?, status? } : un état hors liste est un échec, une cause hors liste est omise, un code HTTP n'est gardé que sous 100 à 599 ; un `refused` porte toujours `http`. */
  const closed = (s, states) => {
    const state = states.includes(s.state) ? s.state : 'failed',
      out = {
        state
      };
    let reason = REASONS.includes(s.reason) ? s.reason : undefined;
    if (state === 'refused') reason = 'http';
    if (['refused', 'failed'].includes(state) && reason) out.reason = reason;
    if (reason === 'http' && Number.isInteger(s.status) && s.status >= 100 && s.status <= 599) out.status = s.status;
    if (['refused', 'failed'].includes(s.state) && typeof s.counted === 'boolean') out.counted = s
      .counted; // un état inconnu devenu échec ne dit pas « compté »
    return out;
  };
  /** Ce que dit le lanceur (le `result` d'un travail, ou la réponse d'un `rad-state`), ramené à la forme fermée ; `fra` (un objet, quand le lanceur prend aussi les points FRA) y est ramené de même, sa forme sans autre clé ;
   *  absent (ou d'une autre forme, la liste des cycles tenus de `rad-state`) : rien. */
  const cleaned = res => {
    const s = res && typeof res === 'object' ? res : {};
    if (s.state === 'off') return {
      state: 'not-needed'
    }; // `off` : l'interrupteur de la prise automatique du lanceur est éteint (avant tout réseau) : « rien à faire », jamais un échec ; rien d'autre ne sort avec `off`: ni cause, ni code
    const out = closed(s, STATES);
    if (PARTS.includes(s.taking)) out.taking = s.taking;
    if (TOOK.includes(s.took)) out.took = s.took;
    if (s.fra && typeof s.fra === 'object' && !Array.isArray(s.fra)) out.fra = closed(s.fra, FRA_STATES);
    return out;
  };
  /** Un lanceur PLUS ANCIEN que ce verbe : il répond 400 `unknown operation <jeu>/<verbe>` (tools/regen_jobs.py, `start`, la même phrase depuis octobre ; le client la rend telle quelle, `{ ok: false, status: 400, message }`). Ce n'est pas un échec du pilote : « rien à faire », comme `off`. */
  const older = (r, sent) => r?.status === 400 && r.message === `unknown operation ${sent.set}/${sent.verb}`;
  const inflight = new Map(); // faits → demande en cours : deux appels pour les mêmes faits n'en font qu'une
  // `on('rad')` (sans charge ; l'écran relit `radState()`) : dit au départ d'une demande et à sa fin ; une prise `queued` / `running` finit sans que l'appel le sache : UN suivi, borné (`W`), relit l'état au pas de `pollMs` et le dit à chaque changement, jusqu'à un état final
  const W = {
    pollMs: 3000,
    polls: 20
  };
  let following = false;
  const follow = (launcher, say) => {
    if (following) return;
    following = true;
    (async () => {
      try {
        let last = '';
        for (let i = 0; i < W.polls; i++) {
          await new Promise(res => setTimeout(res, W.pollMs));
          const s = await window.AeroDBRadTake.state(launcher),
            now = JSON.stringify(s);
          if (now !== last) say();
          last = now;
          if (!['queued', 'running'].includes(s.state)) break;
        }
      } finally {
        following = false;
      }
    })();
  };
  window.AeroDBRadTake = {
    STATES,
    FRA_STATES,
    PARTS,
    TOOK,
    REASONS,
    W,
    /** Demande la prise du RAD pour ces faits : `{ dep, arr, fl, rules, date }` → `{ state, reason?, status? }` ; jamais d'exception. Sans lanceur de ce poste (version en ligne, appareil appairé) : `not-needed`.
     *  Le travail est marqué `auto` par ce fichier et cède à tout geste ; occupé : `queued` (mis en file par le lanceur) ou `running` (c'est la prise elle-même qui tourne déjà). La réponse arrive à la fin
     *  du travail ; `radState()` dit entre-temps où il en est. */
    async ensure(launcher, facts, notify) {
      const say = () => {
        try {
          notify?.();
        } catch {
          /* écouteur en échec */
        }
      };
      try {
        const f = factsOf(facts);
        if (!f || !usable(launcher)) return none();
        const key = JSON.stringify(f);
        if (inflight.has(key)) return await inflight.get(key);
        const run = (async () => {
          say();
          const res = await (async () => {
            const sent = {
              set: 'route',
              verb: 'rad-take',
              auto: true,
              why: 'flight-plan',
              args: f
            };
            const r = await launcher.job('regen/job', sent);
            if (!r) return {
              state: 'failed',
              reason: 'network'
            };
            if (r.status === 403 || older(r, sent))
              return none(); // un appareil appairé : la prise est celle du poste ; un lanceur plus ancien ne connaît pas le verbe : rien à faire
            if (r.status === 409 || r.reason === 'busy') return {
              state: r.running?.set === 'route' && r.running?.verb === 'rad-take' ? 'running' : 'queued'
            };
            if (r.offline) return {
              state: 'failed',
              reason: 'network'
            };
            return cleaned(r.result);
          })();
          if (res.state === 'queued' || res.state === 'running') follow(launcher, say);
          return res;
        })();
        inflight.set(key, run);
        try {
          return await run;
        } finally {
          inflight.delete(key);
        }
      } catch {
        return {
          state: 'failed',
          reason: 'child'
        };
      } finally {
        // la fin est TOUJOURS dite (prise, refusée, éteinte, en échec, sans lanceur, sans réponse) : l'écran qui attend n'est jamais sans signal
        say();
      }
    },
    /** L'état de la prise, lu au lanceur (verbe `route/rad-state`, lecture seule, aucun réseau) : même forme que `ensure`. Sans lanceur de ce poste : `not-needed`. Jamais d'exception. */
    async state(launcher) {
      try {
        if (!usable(launcher)) return none();
        const sent = {
          set: 'route',
          verb: 'rad-state',
          args: {}
        };
        const r = await launcher.job('regen/job', sent);
        if (older(r, sent)) return none();
        return r?.result?.ok === false ? {
          state: 'failed',
          reason: 'child'
        } : cleaned(r?.result);
      } catch {
        return {
          state: 'failed',
          reason: 'child'
        };
      }
    }
  };
})();
