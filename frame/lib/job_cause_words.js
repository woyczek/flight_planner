// V3 frame/lib (propriétaire : frame) — les MOTS que le cadre dit quand un travail du lanceur a ÉCHOUÉ, un par CAUSE (l'ergonome, 29 déc. 2026, décision « le fragment est la source, la phrase se compose » ; la cause est posée par le lanceur
// à la fin du travail, tools/job_cause.py de BUGS : `view().cause`, UN mot d'une liste fermée de six, jamais un texte, une adresse, un chemin ni un numéro HTTP).
// UN jeu de FRAGMENTS par cause (`reason`), quatre langues dans l'ordre [fr, en, de, es], gelés : sans `{name}`, sans point final, sans « Signalez-le ». La phrase se COMPOSE : « {name} : {fragment}. » (fr « {name} : », en/de/es « {name}: »)
// puis le « Signalez-le » du cadre (`report`) pour les causes de `reported` (unreadable, internal) ; `row(cause)` rend cette phrase, quatre langues, `{name}` à résoudre par celui qui lit (`K.t`, `K.tf`). Sans réseau, sans état, rien d'écrit.
// Les fragments sont les mots de Données d'avant (« pas de réseau », « téléchargement refusé », « fichier illisible »), `unreachable` « le site ne répond pas » (« le réseau ne répond pas » se confondait avec offline) ; Données les lit ici
// (`reason`) et garde sa ligne de zone : « échec, {fragment} » (la casse allemande est celle des deux emplois : après « : » comme après « , »).
//   offline     NOTRE réseau manque ;      unreachable  le site ne répond pas (délai, connexion refusée, 5xx) ;   refused     le site répond et refuse (4xx) ;
//   unreadable  le fichier reçu ne se lit plus (format changé, ou le nôtre) : « Signalez-le », JAMAIS « Réessayer » (reprendre le même fichier ne change rien et charge le site) ;
//   internal    le nôtre, ou un doute : la phrase d'avant, inchangée (« {name} : échec. Signalez-le. »), `FrameJobsView.T.endFailed` ;
//   input       ce que le pilote a donné ne peut pas être pris : RIEN du cadre, le module qui a reçu le geste le dit déjà (null : le mot existe, le cadre n'a rien à dire).
// Defines window.JobCauseWords = { reason: { internal, unreadable, refused, unreachable, offline, input }, report, reported, row(cause) }. Chargé avant frame/lib/jobs_view.js.
(() => {
  'use strict';
  if (window.JobCauseWords) return;
  const row = (...r) => Object.freeze(r),
    reason = Object.freeze({
      internal: row('échec', 'failed', 'fehlgeschlagen', 'ha fallado'),
      unreadable: row('fichier illisible', 'unreadable file', 'Datei nicht lesbar', 'archivo ilegible'),
      refused: row('téléchargement refusé', 'download refused', 'Download abgelehnt', 'descarga rechazada'),
      unreachable: row('le site ne répond pas', 'the site does not answer', 'die Website antwortet nicht', 'el sitio no responde'),
      offline: row('pas de réseau', 'no network', 'kein Netzwerk', 'sin red'),
      input: null
    }),
    report = row('Signalez-le.', 'Please report it.', 'Bitte melden Sie es.', 'Notifíquelo.'),
    reported = Object.freeze(['unreadable', 'internal']),
    made = new Map();
  window.JobCauseWords = Object.freeze({
    reason,
    report,
    reported,
    /** La phrase de la cause, quatre langues, `{name}` à résoudre : « {name} : {fragment}. » + « Signalez-le. » pour `unreadable` et `internal` ; null pour `input` ou un mot hors de la liste. */
    row(cause) {
      const f = Object.hasOwn(reason, cause) ? reason[cause] : null;
      if (!f) return null;
      if (!made.has(cause)) made.set(cause, row(...f.map((s, i) => `{name}${i ? ':' : ' :'} ${s}.${reported.includes(cause) ? ` ${report[i]}` : ''}`)));
      return made.get(cause);
    }
  });
})();
