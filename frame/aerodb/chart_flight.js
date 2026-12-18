// AeroDB — une seule question en vol par clé, pour les lectures des cartes (Optimisation du lanceur, 19 déc. 2026 : à l'ouverture d'une fiche de la Carte, `page` partait 5 fois et `local` 2 fois, chaque lecture
// coûtant ~120 ms au lanceur sous son verrou). aerodb.js le charge avec chart_pages.js, dont `pages` et `local` passent par `flight.once`. Définit window.AeroDBChartFlight. Rien n'est gardé.
//
// La MÊME promesse est rendue aux appelants tant qu'elle n'a pas répondu, puis elle est OUBLIÉE : ce n'est pas un cache de résultat (une demande faite après la réponse repart). Chaque appelant reçoit sa COPIE de la
// réponse (jamais un objet partagé qu'un autre modifierait). Tout travail du lanceur qui n'est pas une LECTURE (`note`, appelé par le travail de aerodb.js chartsJob : un verdict, un calage, une remise à zéro)
// oublie les questions en vol : une lecture demandée après un geste ne rejoint jamais une lecture lancée avant lui. Un échec est rendu à chaque appelant et oublié.
(() => {
  if (window.AeroDBChartFlight)
    return; // loadOwn (aerodb.js) can run this file twice when two callers ask before the first load ends: the first file stays, its questions in flight with it
  const READ_ACTIONS = ['page', 'local', 'circuits', 'circuit-text', 'traces', 'review', 'published', 'queue', 'delivery', 'candidates',
    'status'
  ];

  // A READ of the launcher: a `charts` action that only reads, or `pdf/status` (read-only, sent by the Map in the same burst: measured by Optimisation on 18 Dec, it was taken for a write and forgot the `page` and `local` questions in flight).
  const isRead = body => body?.set === 'pdf' ? body.verb === 'status' : READ_ACTIONS.includes(body?.args?.action);

  function singleFlight() {
    const flying = new Map(),
      copy = v => {
        try {
          return structuredClone(v);
        } catch {
          return v;
        }
      };
    return {
      once(key, make) {
        let p = flying.get(key);
        if (!p) {
          p = Promise.resolve().then(make);
          flying.set(key, p);
          const done = () => {
            if (flying.get(key) === p) flying.delete(key);
          };
          p.then(done, done);
        }
        return p.then(copy);
      },
      note(body) {
        if (!isRead(body)) flying.clear();
      },
      get size() {
        return flying.size;
      }
    };
  }

  const flight = singleFlight();

  /** Le travail base/charts du lanceur de CE poste (aerodb.js chartsJob) : 'no-launcher', 'paired', ou `run(body)` → le résultat du verbe ; `run.answer` : la réponse du lanceur à la dernière demande de CETTE fonction
   *  (ctx.launcher.state). Chaque demande passe par `flight.note` : un travail qui n'est pas une lecture fait oublier les lectures en vol. */
  const jobOf = launcher => typeof launcher?.job !== 'function' || !launcher.info?.() ? 'no-launcher' : launcher.info().lan ? 'paired' :
    function run(body) {
      flight.note(body);
      return Promise.resolve(launcher.job('regen/job', body)).then(x => (run.answer = x)?.result);
    };

  window.AeroDBChartFlight = {
    singleFlight,
    flight,
    jobOf
  };
})();
