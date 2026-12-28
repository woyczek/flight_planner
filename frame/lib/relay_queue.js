/* La file des appels sortants relayés par le lanceur (SOG-0198 : deux appels à la fois par hôte, quatre en tout, les suivants attendent leur tour ; l'« occupé » rejoué après Retry-After) et la
 * réponse « hors ligne », sorties de frame/app.js en bloc (commit de déplacement, 28 déc. 2026 : le plafond de taille, I65) : le même code, sans changement de comportement. Script classique :
 * window.FrameRelayQueue = { offline, relayTake, busyDelay, BUSY_RETRIES }, chargé avant app.js ; aucune dépendance. */
(() => {
  'use strict';
  /** Réponse « hors ligne » immédiate (statut 503, en-tête x-sog-offline), jamais d'exception. */
  const offline = reason => new Response(null, {
    status: 503,
    statusText: 'offline',
    headers: reason ? {
      'x-sog-offline': '1',
      'x-sog-reason': reason
    } : {
      'x-sog-offline': '1'
    }
  });
  // SOG-0198 : le lanceur borne le relais (tools/launch.py NET_PER_HOST 2, NET_TOTAL 4) et refuse le suivant tout de suite (503, X-SOG-Reason: busy, Retry-After). Le
  // cadre fait donc la queue AVANT d'appeler : deux appels à la fois par hôte, quatre en tout, les suivants attendent leur tour (dans l'ordre d'arrivée) et un appelant
  // ne voit jamais « occupé » ; un « occupé » reçu quand même (un autre onglet, un autre poste) est rejoué après Retry-After, BUSY_RETRIES fois au plus, puis rendu tel
  // quel. Les mêmes bornes que le lanceur : tout changement d'un côté se fait de l'autre.
  const RELAY_PER_HOST = 2,
    RELAY_TOTAL = 4,
    BUSY_RETRIES = 3,
    BUSY_DEFAULT_S = 2,
    BUSY_MAX_S = 10,
    BUSY_MIN_S = .25;
  const relayQ = {
    all: 0,
    host: new Map(),
    wait: []
  };
  /** Les places libres : la plus ancienne attente qui peut partir part (l'ordre d'arrivée, sans qu'un hôte plein retienne les autres). */
  function relayPump() {
    for (let i = 0; i < relayQ.wait.length && relayQ.all < RELAY_TOTAL; i++) {
      const w = relayQ.wait[i];
      if ((relayQ.host.get(w.host) || 0) >= RELAY_PER_HOST) continue;
      relayQ.wait.splice(i--, 1);
      relayQ.all++;
      relayQ.host.set(w.host, (relayQ.host.get(w.host) || 0) + 1);
      w.go();
    }
  }
  /** Une place de relais pour cet hôte, attendue au besoin ; rend la fonction qui la libère (une fois). */
  function relayTake(host, signal) {
    return new Promise(res => {
      if (signal?.aborted) return res(null);
      const w = {
        host,
        go: () => {
          signal?.removeEventListener('abort', leave);
          let done = false;
          res(() => {
            if (done) return;
            done = true;
            relayQ.all--;
            relayQ.host.set(host, (relayQ.host.get(host) || 1) - 1);
            relayPump();
          });
        }
      };
      // un appelant qui renonce en attendant sa place la quitte : rien ne part, la place suivante est à celui d'après (null : abandonné)
      const leave = () => {
        const i = relayQ.wait.indexOf(w);
        if (i >= 0) relayQ.wait.splice(i, 1);
        res(null);
      };
      signal?.addEventListener('abort', leave, {
        once: true
      });
      relayQ.wait.push(w);
      relayPump();
    });
  }
  /** Retry-After du lanceur en secondes, borné (BUSY_MIN_S à BUSY_MAX_S) ; 2 s sans en-tête lisible. */
  const busyDelay = r => {
    const n = parseFloat(r.headers.get('retry-after'));
    return Math.min(BUSY_MAX_S, Math.max(BUSY_MIN_S, Number.isFinite(n) ? n : BUSY_DEFAULT_S)) * 1000;
  };
  window.FrameRelayQueue = {
    offline,
    relayTake,
    busyDelay,
    BUSY_RETRIES
  };
})();
