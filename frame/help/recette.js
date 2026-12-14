(() => {
  'use strict';
  // V3 — la recette de la suite (écran #recette du cadre ; frame/help/SPEC.md § 5 bis, SOG-0167) : la liste des tests fonctionnels des fiches livrées, un par fiche, avec « Validé », « Refusé » et un commentaire (obligatoire
  // pour un refus). Source : frame/help/recette.json (schéma sog-recette/1, généré par tools/recette_build.py : { apps, tests: [{ id, app, title, test, since, state: todo | known | ok | ko, comment?, at? }] }) ; les verdicts
  // sont écrits par le lanceur (recette/verdict → organisation/RECETTE.json, même forme que roadmap/priorities), sinon l'appareil les garde, « non envoyé ». De haut en bas : un résumé, le filtre par application, « Tests du jour »
  // (livrés depuis la dernière recette), « Plus anciens », « En cours : ne pas retester » (un bug connu, dit sur son test : jamais remonté deux fois), « Déjà vus » ; sept tests visibles par section, puis « Voir les n autres ».
  // Contexte donné par frame/app.js : { t, lang, own, root, notify, launcher }. Le fichier et la réponse du lanceur sont des entrées non fiables : tout est échappé, borné et filtré.
  // SOG-0497 : ce qui est en vigueur pour une fiche ou une question est la plus récente des entrées (le magasin de l'appareil d'abord, puis le fichier du lanceur, le dépôt, la liste générée) ;
  // les travaux de l'écran au lanceur passent un par un (il n'en fait tourner qu'un qui écrit) et ce qui est refusé « occupé » ou sans réponse se retente seul ; un geste = un verdict.
  const esc = s => window.FrameEsc(s);
  const STORE = 'device/recette.json';
  const ID = /^SOG-\d{4}$/;
  const AT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,3})?Z$/;
  // lot (C) (Sécurisation, 8 déc. 2026) : une entrée du dépôt datée de plus de 5 min dans le futur n'est ni montrée ni versée (comptée et dite) — sinon elle l'emporterait jusqu'à 24 h (le plafond
  // de la lecture) sur la réponse donnée ensuite au poste ; elle n'est pas ramenée à « maintenant + 5 min » : ce plafond avance avec l'heure, l'entrée reprendrait le dessus à chaque lecture
  const AHEAD_MS = 5 * 60 * 1000;
  const ahead = v => !!v && typeof v.at === 'string' && Date.parse(v.at) > Date.now() + AHEAD_MS;
  const DELIVERED = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/; // la date de livraison d'une fiche : UTC, à la seconde
  const VERDICTS = ['ok', 'ko',
      'reserve', 'abandon'
    ], // SOG-0699 (Q-0219) : « abandonné » (un test qu'on ne fera pas : sans commentaire, rangé en fin de liste, « Rétablir ») ; SOG-0329 : « accepter avec réserves (pas de retest) » compte comme validé et ne revient pas en recette
    NEEDS_COMMENT = ['ko', 'reserve']; // un refus et des réserves se disent
  const MAX_ITEMS = 1000,
    MAX_COMMENT = 5000, // 5000 depuis le 26 nov. 2026 (SOG-0303 : 600, puis 2000) ; même limite côté lanceur
    COUNT_FROM = 4500, // le compteur discret apparaît à partir de là (90 % de la limite)
    ROWS_MIN = 4,
    ROWS_MAX = 12,
    SEVEN = 7,
    HIST_MAX = 20, // SOG-0351 : l'historique d'une fiche (tools/regen/recette.py dit la même limite)
    SECTIONS = ['today', 'older', 'known', 'seen', 'dropped'];
  /** Le bouton « Signaler » de la barre d'en-tête (SOG-0316 : « pas trouvé le bug report »). */
  /** Un morceau du résumé : le nombre dit avec la forme du singulier ou du pluriel de la langue. */
  const sumPart = (t, k, n) => t(T.sum[k].map(f => f[n === 1 ? 0 : 1])).replace('{n}', n);
  const reportBtn = t => `<a class="f-report" href="#signaler" data-report title="${esc(t(T.report))}">${esc(t(T.reportShort))}</a>`;
  const T = {
    report: ['Signaler un problème ou une demande', 'Report a problem or make a request', 'Ein Problem melden oder einen Wunsch äußern',
      'Informar de un problema o hacer una petición'
    ],
    reportShort: ['Signaler', 'Feedback', 'Melden', 'Informar'],
    title: FramePageWait.TITLES.recette, // la table du cadre (SOG-0893)
    intro: [
      'Un test fonctionnel par fiche livrée : où aller, quoi faire, quoi voir. « Validé », « Accepter avec réserves » ou « Refusé » (des réserves ou un refus demandent un commentaire ; des réserves ne demandent pas de nouveau test, un refus oui) : l’ergonome lit vos verdicts à chaque tour. Le « × » d’une fiche abandonne son test ; il se rétablit dans « Abandonnés », en bas de page.',
      'One functional test per delivered card: where to go, what to do, what to see. “Passed”, “Accept with reservations” or “Failed” (reservations or a failure need a comment; reservations need no retest, a failure does): the ergonomist reads your verdicts every round. The “×” of a card drops its test; it is restored in “Dropped”, at the bottom of the page.',
      'Ein Funktionstest je gelieferte Karte: wohin, was tun, was sehen. „Bestanden“, „Mit Vorbehalten akzeptieren“ oder „Abgelehnt“ (Vorbehalte oder eine Ablehnung brauchen einen Kommentar; Vorbehalte brauchen keinen neuen Test, eine Ablehnung schon): Die Ergonomie liest Ihre Urteile in jeder Runde. Das „×“ einer Karte gibt ihren Test auf; er wird unter „Aufgegeben“ am Seitenende wiederhergestellt.',
      'Una prueba funcional por ficha entregada: adónde ir, qué hacer, qué ver. «Válido», «Aceptar con reservas» o «Rechazado» (las reservas o un rechazo piden un comentario; las reservas no piden otra prueba, un rechazo sí): la ergonomía lee sus veredictos en cada ronda. La «×» de una ficha abandona su prueba; se restablece en «Abandonados», al final de la página.'
    ],
    // le résumé (SOG-0329) : « 2 validés (dont 1 avec réserves) · 1 refusé » — la réserve après les validés, le singulier quand il n'y en a qu'un ; un morceau par état, [une, plusieurs]
    sum: {
      todo: [
        ['{n} à valider', '{n} à valider'],
        ['{n} to check', '{n} to check'],
        ['{n} zu prüfen', '{n} zu prüfen'],
        ['{n} por comprobar', '{n} por comprobar']
      ],
      ok: [
        ['{n} validé', '{n} validés'],
        ['{n} passed', '{n} passed'],
        ['{n} bestanden', '{n} bestanden'],
        ['{n} válido', '{n} válidos']
      ],
      ko: [
        ['{n} refusé', '{n} refusés'],
        ['{n} failed', '{n} failed'],
        ['{n} abgelehnt', '{n} abgelehnt'],
        ['{n} rechazado', '{n} rechazados']
      ],
      drop: [
        ['{n} abandonné', '{n} abandonnés'],
        ['{n} dropped', '{n} dropped'],
        ['{n} aufgegeben', '{n} aufgegeben'],
        ['{n} abandonado', '{n} abandonados']
      ],
      known: [
        ['{n} en cours', '{n} en cours'],
        ['{n} in progress', '{n} in progress'],
        ['{n} in Arbeit', '{n} in Arbeit'],
        ['{n} en curso', '{n} en curso']
      ]
    },
    all: ['Toutes', 'All', 'Alle', 'Todas'],
    app: {
      pilote: ['Pilote', 'Pilot', 'Pilot', 'Piloto'],
      compagnie: ['Compagnie', 'Company', 'Gesellschaft', 'Compañía'],
      maintenance: ['Maintenance', 'Maintenance', 'Wartung', 'Mantenimiento'],
      stats: ['Stats', 'Stats', 'Statistik', 'Estadísticas']
    },
    section: {
      today: ['Tests du jour', 'Today’s tests', 'Tests von heute', 'Pruebas de hoy'],
      older: ['Plus anciens', 'Older', 'Ältere', 'Más antiguas'],
      known: ['En cours : ne pas retester', 'In progress: do not retest', 'In Arbeit: nicht erneut testen',
        'En curso: no volver a probar'
      ],
      seen: ['Déjà vus', 'Already seen', 'Bereits gesehen', 'Ya vistas'],
      dropped: ['Abandonnés', 'Dropped', 'Aufgegeben', 'Abandonados']
    },
    knownLine: ['En cours, ne pas retester : ce défaut est connu.', 'In progress, do not retest: this defect is known.',
      'In Arbeit, nicht erneut testen: Dieser Fehler ist bekannt.',
      'En curso, no volver a probar: este defecto es conocido.'
    ],
    since: ['livrée le {d}', 'delivered on {d}', 'geliefert am {d}', 'entregada el {d}'],
    comment: ['Commentaire', 'Comment', 'Kommentar', 'Comentario'],
    ok: ['Validé', 'Passed', 'Bestanden', 'Válido'],
    ko: ['Refusé', 'Failed', 'Abgelehnt', 'Rechazado'],
    reserve: ['Accepté avec réserves', 'Accepted with reservations', 'Mit Vorbehalten akzeptiert', 'Aceptado con reservas'],
    reserveBtn: ['Accepter avec réserves', 'Accept with reservations', 'Mit Vorbehalten akzeptieren', 'Aceptar con reservas'],
    withReserves: ['dont {r} avec réserves', 'including {r} with reservations', 'davon {r} mit Vorbehalten',
      'de ellos {r} con reservas'
    ],
    redo: ['Remettre à tester', 'Test again', 'Erneut testen', 'Volver a probar'],
    abandon: ['Abandonné', 'Dropped', 'Aufgegeben', 'Abandonado'],
    abandonBtn: ['Abandonner ce test', 'Drop this test', 'Diesen Test aufgeben', 'Abandonar esta prueba'],
    restore: ['Rétablir', 'Restore', 'Wiederherstellen', 'Restablecer'],
    // SOG-0351 : la note qui NOMME la fiche après un verdict (et offre « Annuler »), le dernier commentaire gardé sous le test, le champ qui dit sa fiche
    noted: {
      ok: ['{id} validée — {title}', '{id} passed — {title}', '{id} bestanden — {title}', '{id} válida — {title}'],
      reserve: ['{id} acceptée avec réserves — {title}', '{id} accepted with reservations — {title}',
        '{id} mit Vorbehalten akzeptiert — {title}',
        '{id} aceptada con reservas — {title}'
      ],
      ko: ['{id} refusée — {title}', '{id} failed — {title}', '{id} abgelehnt — {title}', '{id} rechazada — {title}'],
      redo: ['{id} remise à tester — {title}', '{id} put back to test — {title}', '{id} erneut zu testen — {title}',
        '{id} puesta de nuevo a prueba — {title}'
      ],
      abandon: ['{id} abandonnée — {title}', '{id} dropped — {title}', '{id} aufgegeben — {title}', '{id} abandonada — {title}'],
      restore: ['{id} rétablie — {title}', '{id} restored — {title}', '{id} wiederhergestellt — {title}', '{id} restablecida — {title}']
    },
    undo: ['Annuler', 'Undo', 'Rückgängig', 'Deshacer'],
    lastNote: {
      ok: ['Dernier verdict ({d}) : validée', 'Last verdict ({d}): passed', 'Letztes Urteil ({d}): bestanden',
        'Último veredicto ({d}): válida'
      ],
      reserve: ['Dernier verdict ({d}) : réserves — {c}', 'Last verdict ({d}): reservations — {c}',
        'Letztes Urteil ({d}): Vorbehalte — {c}', 'Último veredicto ({d}): reservas — {c}'
      ],
      ko: ['Dernier verdict ({d}) : refusée — {c}', 'Last verdict ({d}): failed — {c}', 'Letztes Urteil ({d}): abgelehnt — {c}',
        'Último veredicto ({d}): rechazada — {c}'
      ],
      abandon: ['Dernier verdict ({d}) : abandonnée', 'Last verdict ({d}): dropped', 'Letztes Urteil ({d}): aufgegeben',
        'Último veredicto ({d}): abandonada'
      ]
    },
    commentFor: ['{id} — {title} : votre commentaire', '{id} — {title}: your comment', '{id} — {title}: Ihr Kommentar',
      '{id} — {title}: su comentario'
    ],
    // un test livré de nouveau depuis son verdict : il revient à tester, et la ligne dit pourquoi (SOG-0167)
    redelivered: {
      koBare: ['Relivré depuis votre refus du {d}', 'Delivered again since your failure of {d}',
        'Erneut geliefert seit Ihrer Ablehnung vom {d}',
        'Entregada de nuevo desde su rechazo del {d}'
      ],
      ko: ['Relivré depuis votre refus du {d} : « {c} »', 'Delivered again since your failure of {d}: “{c}”',
        'Erneut geliefert seit Ihrer Ablehnung vom {d}: „{c}“', 'Entregada de nuevo desde su rechazo del {d}: «{c}»'
      ],
      ok: ['Relivré depuis votre validation du {d}', 'Delivered again since your pass of {d}',
        'Erneut geliefert seit Ihrer Bestätigung vom {d}',
        'Entregada de nuevo desde su validación del {d}'
      ],
      abandon: ['Relivré depuis votre abandon du {d}', 'Delivered again since you dropped it on {d}',
        'Erneut geliefert seit Ihrer Aufgabe vom {d}',
        'Entregada de nuevo desde su abandono del {d}'
      ],
      reserve: ['Relivré depuis vos réserves du {d} : « {c} »', 'Delivered again since your reservations of {d}: “{c}”',
        'Erneut geliefert seit Ihren Vorbehalten vom {d}: „{c}“', 'Entregada de nuevo desde sus reservas del {d}: «{c}»'
      ]
    },
    needReserve: ['Des réserves demandent un commentaire : dites lesquelles.', 'Reservations need a comment: say which.',
      'Vorbehalte brauchen einen Kommentar: Sagen Sie, welche.',
      'Las reservas piden un comentario: diga cuáles.'
    ],
    need: ['Un refus demande un commentaire : dites ce qui ne va pas.', 'A failure needs a comment: say what is wrong.',
      'Eine Ablehnung braucht einen Kommentar: Sagen Sie, was nicht stimmt.',
      'Un rechazo pide un comentario: diga qué falla.'
    ],
    more: ['Voir les {n} autres', 'Show the other {n}', 'Die anderen {n} zeigen', 'Ver las otras {n}'],
    moreOne: ['Voir l’autre', 'Show the other one', 'Den anderen zeigen', 'Ver la otra'],
    less: ['Réduire', 'Show fewer', 'Weniger zeigen', 'Reducir'],
    unsent: ['pas encore envoyé', 'not sent yet', 'noch nicht gesendet', 'aún no enviado'],
    sent: ['envoyé', 'sent', 'gesendet', 'enviado'],
    // SOG-0357 (note de Sécurisation) : un verdict lu du DÉPÔT porte son origine ; il ne passe pas pour un verdict donné sur ce poste (l'auteur du fichier du dépôt n'est pas signé)
    fromRepo: ['du téléphone', 'from the phone', 'vom Telefon', 'del teléfono'],
    noRepo: ['Le dépôt des données n’a pas reçu les verdicts : ils restent sur cet appareil et repartiront.',
      'The data repository did not get the verdicts: they stay on this device and will leave again.',
      'Das Datenarchiv hat die Urteile nicht erhalten: Sie bleiben auf diesem Gerät und gehen erneut.',
      'El repositorio de datos no recibió los veredictos: se quedan en este dispositivo y volverán a salir.'
    ],
    // lot (B) : un poste dont le lanceur n'a pas de dossier organisation/ envoie réponses et verdicts par le dépôt des données (les mots de SOG-0357 pour cette voie)
    // la ligne d'en-tête (la feuille de route refondue) : le plan en un chiffre, qui mène à l'écran #roadmap
    plan: ['Plan : {n} capacités livrées sur {m}', 'Plan: {n} capabilities delivered of {m}', 'Plan: {n} von {m} Funktionen geliefert',
      'Plan: {n} capacidades entregadas de {m}'
    ],
    noOrg: ['Pas de dossier « organisation » sur ce poste : les réponses et les verdicts partent par le dépôt des données.',
      'No “organisation” folder on this computer: the answers and the verdicts leave through the data repository.',
      'Auf diesem Rechner gibt es keinen Ordner „organisation“: Die Antworten und die Urteile gehen über das Datenarchiv.',
      'No hay carpeta «organisation» en este equipo: las respuestas y los veredictos salen por el repositorio de datos.'
    ],
    // un verdict du dépôt pour un test que cette liste ne porte pas n'est ni montré ni versé : compté, et dit (la règle des réponses)
    ignored: ['{n} verdict(s) du dépôt ignoré(s) : test inconnu de cette liste, ou daté de plus de 5 min dans le futur.',
      '{n} verdict(s) from the repository ignored: test unknown to this list, or dated more than 5 min ahead.',
      '{n} Urteil(e) aus dem Datenarchiv ignoriert: Test in dieser Liste unbekannt oder mehr als 5 Min. in der Zukunft datiert.',
      '{n} veredicto(s) del repositorio ignorado(s): prueba desconocida en esta lista, o fechada más de 5 min en el futuro.'
    ],
    noWrite: ['Le lanceur n’a pas pu écrire les verdicts : ils restent sur cet appareil.',
      'The launcher could not write the verdicts: they stay on this device.',
      'Der Launcher konnte die Urteile nicht schreiben: Sie bleiben auf diesem Gerät.',
      'El lanzador no pudo escribir los veredictos: se quedan en este dispositivo.'
    ],
    // SOG-0497 : un verdict que le lanceur n'a pas écrit ne se dit jamais « validée » tout court — la note dit qu'il n'est pas enregistré, et pourquoi ; il part de lui-même plus tard
    unrecorded: ['{note} — pas encore enregistrée. {why}', '{note} — not recorded yet. {why}', '{note} — noch nicht gespeichert. {why}',
      '{note} — aún no registrada. {why}'
    ],
    busy: ['Le lanceur est occupé par un autre travail : le verdict reste sur cet appareil et partira dès qu’il sera libre.',
      'The launcher is busy with another job: the verdict stays on this device and will leave as soon as it is free.',
      'Der Launcher ist mit einer anderen Aufgabe beschäftigt: Das Urteil bleibt auf diesem Gerät und geht, sobald er frei ist.',
      'El lanzador está ocupado con otro trabajo: el veredicto se queda en este dispositivo y saldrá en cuanto esté libre.'
    ],
    down: ['Le lanceur ne répond pas : le verdict reste sur cet appareil et partira à son retour.',
      'The launcher does not answer: the verdict stays on this device and will leave when it is back.',
      'Der Launcher antwortet nicht: Das Urteil bleibt auf diesem Gerät und geht, wenn er zurück ist.',
      'El lanzador no responde: el veredicto se queda en este dispositivo y saldrá cuando vuelva.'
    ],
    nothing: ['Aucun test à montrer avec ce choix.', 'No test to show with this choice.', 'Kein Test mit dieser Auswahl.',
      'Ninguna prueba con esta opción.'
    ],
    missing: ['La recette n’est pas encore disponible sur cet appareil (hors ligne à la première visite ?).',
      'The acceptance list is not available on this device yet (offline at the first visit?).',
      'Die Abnahmeliste ist auf diesem Gerät noch nicht verfügbar (beim ersten Besuch offline?).',
      'La lista de recepción aún no está disponible en este dispositivo (¿sin conexión en la primera visita?).'
    ]
  };
  // ---- l'onglet « À trancher » (SOG-0241) : les points que l'ergonome soumet à l'utilisateur, en QCM et choix libre ; même boucle que les verdicts (recette/decision → organisation/DECISIONS_REPONSES.json)
  T.tabTests = ['Tests', 'Tests', 'Tests', 'Pruebas'];
  T.tabDecide = ['À trancher ({n})', 'To decide ({n})', 'Zu entscheiden ({n})', 'Por decidir ({n})'];
  T.dIntro = ['Un point par carte.', 'One point per card.', 'Ein Punkt je Karte.', 'Un punto por tarjeta.'];
  T.dProposed = ['proposé par l’ergonome', 'proposed by the ergonomist', 'von der Ergonomie vorgeschlagen', 'propuesta por la ergonomía'];
  T.dFree = ['Votre réponse libre (facultatif)', 'Your own answer (optional)', 'Ihre eigene Antwort (optional)',
    'Su propia respuesta (opcional)'
  ];
  T.count = ['{n} / {max} signes', '{n} / {max} characters', '{n} / {max} Zeichen', '{n} / {max} caracteres'];
  T.dAnswer = ['Répondre', 'Answer', 'Antworten', 'Responder'];
  T.dModify = ['Modifier', 'Change', 'Ändern', 'Modificar'];
  T.dYours = ['Votre réponse', 'Your answer', 'Ihre Antwort', 'Su respuesta'];
  // une question qui a une réponse n'est plus « à trancher » : la réponse attend la reprise par les sessions (la question quitte la liste quand sa fiche est répartie) — règle de l'ergonome, 14 déc. 2026
  T.dTaken = ['Répondu le {d}, pas encore pris en compte.', 'Answered on {d}, not yet taken into account.',
    'Beantwortet am {d}, noch nicht berücksichtigt.',
    'Respondido el {d}, aún no tenido en cuenta.'
  ];
  T.dTakenNoDate = ['Répondu, pas encore pris en compte.', 'Answered, not yet taken into account.',
    'Beantwortet, noch nicht berücksichtigt.',
    'Respondido, aún no tenido en cuenta.'
  ];
  // sous le titre, seulement s'il y en a : le compte de ces réponses (le mot de l'utilisateur : « pris en compte »)
  T.dWaiting = ['{n} réponses pas encore prises en compte.', '{n} answers not yet taken into account.',
    '{n} Antworten noch nicht berücksichtigt.',
    '{n} respuestas aún no tenidas en cuenta.'
  ];
  T.dWaiting1 = ['1 réponse pas encore prise en compte.', '1 answer not yet taken into account.', '1 Antwort noch nicht berücksichtigt.',
    '1 respuesta aún no tenida en cuenta.'
  ];
  T.dNeed = ['Cochez une réponse ou écrivez la vôtre.', 'Tick an answer or write your own.',
    'Kreuzen Sie eine Antwort an oder schreiben Sie Ihre eigene.', 'Marque una respuesta o escriba la suya.'
  ];
  T.dNone = ['Rien à trancher pour l’instant.', 'Nothing to decide for now.', 'Im Moment nichts zu entscheiden.',
    'Nada que decidir por ahora.'
  ];
  T.dCopy = ['Copier l’identifiant', 'Copy the identifier', 'Kennung kopieren', 'Copiar el identificador'];
  T.dCopied = ['Identifiant copié.', 'Identifier copied.', 'Kennung kopiert.', 'Identificador copiado.'];
  T.dCopyManual = ['Copie impossible ici : l’identifiant est sélectionné sous la carte, copiez-le à la main.',
    'Could not copy here: the identifier is selected under the card, copy it by hand.',
    'Kopieren ist hier nicht möglich: Die Kennung ist unter der Karte markiert, kopieren Sie sie von Hand.',
    'No se puede copiar aquí: el identificador está seleccionado bajo la tarjeta, cópielo a mano.'
  ];
  T.dKept = ['{n} réponse(s) gardée(s) sur cet appareil, pas encore envoyée(s).', '{n} answer(s) kept on this device, not sent yet.',
    '{n} Antwort(en) auf diesem Gerät behalten, noch nicht gesendet.',
    '{n} respuesta(s) guardada(s) en este dispositivo, aún no enviada(s).'
  ];
  T.dUnknown = ['Non envoyé : le lanceur de ce poste ne connaît pas encore ce geste, relancez-le.',
    'Not sent: this workstation’s launcher does not know this gesture yet, restart it.',
    'Nicht gesendet: Der Starter dieses Arbeitsplatzes kennt diese Funktion noch nicht, starten Sie ihn neu.',
    'No enviado: el lanzador de este puesto aún no conoce este gesto, reinícielo.'
  ];
  T.dNoLauncher = ['Non envoyé : aucun lanceur ne répond sur ce poste.', 'Not sent: no launcher answers on this workstation.',
    'Nicht gesendet: Auf diesem Arbeitsplatz antwortet kein Starter.',
    'No enviado: ningún lanzador responde en este puesto.'
  ];
  T.dNoWrite = ['Le lanceur n’a pas pu écrire les réponses : elles restent sur cet appareil.',
    'The launcher could not write the answers: they stay on this device.',
    'Der Starter konnte die Antworten nicht schreiben: Sie bleiben auf diesem Gerät.',
    'El lanzador no pudo escribir las respuestas: se quedan en este dispositivo.'
  ];
  // lot (B) : sans lanceur, ou avec un lanceur sans dossier organisation/, une réponse part dans le dépôt des données comme un verdict (SOG-0357) ; la phrase des verdicts, dite des réponses
  T.dNoRepo = ['Le dépôt des données n’a pas reçu les réponses : elles restent sur cet appareil et repartiront.',
    'The data repository did not get the answers: they stay on this device and will leave again.',
    'Das Datenarchiv hat die Antworten nicht erhalten: Sie bleiben auf diesem Gerät und gehen erneut.',
    'El repositorio de datos no recibió las respuestas: se quedan en este dispositivo y volverán a salir.'
  ];
  // une réponse du dépôt à une question fermée ou inconnue de cette liste n'est ni montrée ni versée : elle est comptée, et dite
  T.dIgnored = ['{n} réponse(s) du dépôt ignorée(s) : question fermée ou inconnue, ou datée de plus de 5 min dans le futur.',
    '{n} answer(s) from the repository ignored: closed or unknown question, or dated more than 5 min ahead.',
    '{n} Antwort(en) aus dem Datenarchiv ignoriert: geschlossene oder unbekannte Frage oder mehr als 5 Min. in der Zukunft datiert.',
    '{n} respuesta(s) del repositorio ignorada(s): pregunta cerrada o desconocida, o fechada más de 5 min en el futuro.'
  ];
  // l'envoi a échoué dans la page elle-même (une exception) : la réponse est gardée, le geste le dit au lieu de se taire
  T.dRetry = ['Réponse gardée sur cet appareil, pas envoyée : rechargez la page pour réessayer.',
    'Answer kept on this device, not sent: reload the page to try again.',
    'Antwort auf diesem Gerät behalten, nicht gesendet: Laden Sie die Seite neu, um es erneut zu versuchen.',
    'Respuesta guardada en este dispositivo, no enviada: recargue la página para volver a intentarlo.'
  ];
  // ---- « Lecteurs à corriger » (l'utilisateur, 3 déc. 2026) : une LISTE des remarques sur les lecteurs, qui ne disparaissent pas sous les messages ; deux gestes, écrits comme la réponse
  // d'un point à trancher (recette/decision → organisation/DECISIONS_REPONSES.json : choix 0 « Pris en compte », choix 1 « Relivré »), aucune écriture de plus ; l'ergonome ferme l'entrée
  T.tabReaders = ['Lecteurs à corriger ({n})', 'Readers to fix ({n})', 'Zu korrigierende Leser ({n})', 'Lectores por corregir ({n})'];
  // ce que chaque section demande, en une ligne, en tête (l'utilisateur, 3 déc. 2026) : essayer, décider, corriger ; « résolu » n'est pas un geste : le relais ferme la ligne, qui sort de la liste
  T.askTests = ['À essayer : jouez le test, puis donnez votre verdict.', 'To try: play the test, then give your verdict.',
    'Zu testen: Test durchführen, dann urteilen.', 'Por probar: haga la prueba y dé su veredicto.'
  ];
  T.askDecide = ['À décider : cochez une réponse, ou écrivez la vôtre.', 'To decide: tick an answer, or write your own.',
    'Zu entscheiden: Antwort ankreuzen oder eigene schreiben.', 'Por decidir: marque una respuesta o escriba la suya.'
  ];
  // les lecteurs, mot pour mot de l'ergonome (3 déc. 2026) : la phrase en gras nomme les deux gestes avec les lignes de texte des boutons, la ligne grise dessous
  T.askReaders = ['À corriger : « {a} » quand vous commencez, « {b} » quand c’est livré.',
    'To fix: “{a}” when you start, “{b}” when it is delivered.',
    'Zu korrigieren: „{a}“, wenn Sie beginnen, „{b}“, wenn geliefert ist.',
    'Por corregir: «{a}» cuando empiece, «{b}» cuando esté entregado.'
  ];
  T.rHow = ['Une remarque par ligne. Elle sort d’ici une fois la livraison constatée.',
    'One remark per line. It leaves this list once the delivery has been seen.',
    'Eine Anmerkung je Zeile. Sie verschwindet, sobald die Lieferung festgestellt ist.',
    'Una observación por línea. Sale de aquí una vez comprobada la entrega.'
  ];
  T.rClosedBy = ['Attendu : {x}', 'Expected: {x}', 'Erwartet: {x}', 'Se espera: {x}'];
  T.rBlocks = ['Bloque : {x}', 'Blocks: {x}', 'Blockiert: {x}', 'Bloquea: {x}'];
  T.rTodo = ['À prendre', 'To take up', 'Offen', 'Por tomar'];
  T.rTaken = ['Pris en compte', 'Taken into account', 'Berücksichtigt', 'Tenido en cuenta'];
  T.rDone = ['Relivré', 'Delivered again', 'Neu geliefert', 'Entregado de nuevo'];
  T.rGestures = ['État de la remarque', 'State of the remark', 'Stand der Anmerkung', 'Estado de la observación'];
  // ---- chercher dans « À trancher » et « Lecteurs à corriger » (SOG-0829, l'utilisateur, 6 déc. 2026) : le champ de « Mes signalements » ; chaque mot tapé commence un mot de la ligne, l'ordre est libre ; on cherche dans ce que la ligne
  // montre et qu'un geste ne change pas, jamais dans l'état ni la réponse ; une seule ligne d'état (role status) dit « 3 remarques sur 14 », ou qu'aucune ne contient les mots tapés
  T.fRLabel = ['Chercher dans les remarques', 'Search the remarks', 'In den Anmerkungen suchen', 'Buscar en las observaciones'];
  T.fRMany = ['{n} remarques sur {of}', '{n} remarks of {of}', '{n} Anmerkungen von {of}', '{n} observaciones de {of}'];
  T.fROne = ['{n} remarque sur {of}', '{n} remark of {of}', '{n} Anmerkung von {of}', '{n} observación de {of}'];
  T.fRNone = ['Aucune remarque ne contient « {q} » ({n} cherchées).', 'No remark contains “{q}” ({n} searched).',
    'Keine Anmerkung enthält „{q}“ ({n} durchsucht).',
    'Ninguna observación contiene «{q}» ({n} buscadas).'
  ];
  T.fRNoneOne = ['Aucune remarque ne contient « {q} » ({n} cherchée).', 'No remark contains “{q}” ({n} searched).',
    'Keine Anmerkung enthält „{q}“ ({n} durchsucht).',
    'Ninguna observación contiene «{q}» ({n} buscada).'
  ];
  T.fDLabel = ['Chercher dans les points à trancher', 'Search the points to decide', 'In den zu entscheidenden Punkten suchen',
    'Buscar en los puntos por decidir'
  ];
  T.fDMany = ['{n} points sur {of}', '{n} points of {of}', '{n} Punkte von {of}', '{n} puntos de {of}'];
  T.fDOne = ['{n} point sur {of}', '{n} point of {of}', '{n} Punkt von {of}', '{n} punto de {of}'];
  T.fDNone = ['Aucun point à trancher ne contient « {q} » ({n} cherchés).', 'No point to decide contains “{q}” ({n} searched).',
    'Kein zu entscheidender Punkt enthält „{q}“ ({n} durchsucht).', 'Ningún punto por decidir contiene «{q}» ({n} buscados).'
  ];
  T.fDNoneOne = ['Aucun point à trancher ne contient « {q} » ({n} cherché).', 'No point to decide contains “{q}” ({n} searched).',
    'Kein zu entscheidender Punkt enthält „{q}“ ({n} durchsucht).', 'Ningún punto por decidir contiene «{q}» ({n} buscado).'
  ];
  /** Les mots de la recherche de chaque onglet de liste. */
  const FIND = {
    readers: {
      label: T.fRLabel,
      many: T.fRMany,
      one: T.fROne,
      none: T.fRNone,
      noneOne: T.fRNoneOne
    },
    decisions: {
      label: T.fDLabel,
      many: T.fDMany,
      one: T.fDOne,
      none: T.fDNone,
      noneOne: T.fDNoneOne
    }
  };
  // ---- les chemins de test (frame/lib/recette_paths.js ; décision de l'ergonome, Q4 du 21 nov. 2026) : quelques parcours qui valident beaucoup de fiches d'un coup, avant les essais isolés
  T.pathsTitle = ['Chemins de test', 'Test paths', 'Testpfade', 'Rutas de prueba'];
  T.majorsTitle = ['À voir en premier', 'To see first', 'Zuerst ansehen', 'Para ver primero'];
  T.restTitle = ['Les tests qu’aucun chemin ne couvre', 'The tests no path covers', 'Die Tests, die kein Pfad abdeckt',
    'Las pruebas que ninguna ruta cubre'
  ];
  T.noTestTitle = ['Sans test', 'No test', 'Ohne Test', 'Sin prueba'];
  T.covered = [
    ['{n} test couvert', '{n} tests couverts'],
    ['{n} test covered', '{n} tests covered'],
    ['{n} Test abgedeckt', '{n} Tests abgedeckt'],
    ['{n} prueba cubierta', '{n} pruebas cubiertas']
  ];
  T.stepsDone = ['{k} étape(s) jouée(s) sur {n}', '{k} of {n} step(s) played', '{k} von {n} Schritt(e) gespielt',
    '{k} de {n} paso(s) probado(s)'
  ]; // « 3 étapes jouées sur 4 » : les marques (s) sont accordées par le cadre (plural.js)
  T.stepOk = ['Bon', 'Good', 'Gut', 'Bien'];
  T.stepKo = ['Mauvais', 'Bad', 'Schlecht', 'Mal'];
  T.stepSkip = ['Non jouée', 'Not played', 'Nicht gespielt', 'No probado'];
  T.stepNeed = ['Dites ce qui ne va pas.', 'Say what is wrong.', 'Sagen Sie, was nicht stimmt.',
    'Diga qué falla.'
  ]; // sous un « Mauvais » sans mots : il n'y a pas de refus ici
  T.optional = ['si l’occasion se présente', 'if the opportunity arises', 'wenn sich die Gelegenheit bietet',
    'si se presenta la ocasión'
  ];
  T.pathAll = ['Tout le chemin est bon', 'The whole path is good', 'Der ganze Pfad ist gut', 'Todo el recorrido está bien'];
  T.pathRest = ['Les autres étapes sont bonnes', 'The other steps are good', 'Die anderen Schritte sind gut',
    'Los demás pasos están bien'
  ]; // dès qu’un pas est mauvais, le bouton reste actif et change de nom : il joue les pas sans verdict, jamais le mauvais
  T.stepResult = ['Résultat de l’étape {n}', 'Result of step {n}', 'Ergebnis von Schritt {n}', 'Resultado del paso {n}'];
  T.stepCommentFor = ['{p}, étape {n} : ce qui ne va pas', '{p}, step {n}: what is wrong', '{p}, Schritt {n}: was nicht stimmt',
    '{p}, paso {n}: qué falla'
  ];
  T.stepCommentAny = ['{p}, étape {n} : votre commentaire', '{p}, step {n}: your comment', '{p}, Schritt {n}: Ihr Kommentar',
    '{p}, paso {n}: su comentario'
  ];
  T.stepCommentAdd = ['Ajouter un commentaire', 'Add a comment', 'Kommentar hinzufügen', 'Añadir un comentario'];
  T.stepCommentEdit = ['Modifier le commentaire', 'Edit the comment', 'Kommentar ändern', 'Editar el comentario'];
  T.stepCommentHint = ['Le commentaire est enregistré avec « Bon » ou « Mauvais ».', 'The comment is saved with “Good” or “Bad”.',
    'Der Kommentar wird mit „Gut“ oder „Schlecht“ gespeichert.',
    'El comentario se guarda con «Bien» o «Mal».'
  ]; // sous le champ d'un pas pas encore joué : rien à enregistrer avant un verdict
  T.stepCommentSave = ['Enregistrer le commentaire', 'Save the comment', 'Kommentar speichern', 'Guardar el comentario'];
  T.pathNoted = {
    ok: ['Chemin {p} : {n} fiche(s) validée(s)', 'Path {p}: {n} card(s) passed', 'Pfad {p}: {n} Karte(n) bestanden',
      'Ruta {p}: {n} ficha(s) válida(s)'
    ],
    ko: ['Chemin {p} : {n} fiche(s) refusée(s)', 'Path {p}: {n} card(s) failed', 'Pfad {p}: {n} Karte(n) abgelehnt',
      'Ruta {p}: {n} ficha(s) rechazada(s)'
    ]
  };
  /** Ligne [fr, en, de, es] d'un texte du fichier ({ fr, en, de, es }) ; une langue absente reprend l'anglais, puis le français. */
  const row = o => {
    if (typeof o === 'string') return o;
    const en = o?.en || o?.fr || '';
    return [o?.fr || en, en, o?.de || en, o?.es || en];
  };
  /** Un titre court : entier s'il tient dans `n` signes, sinon coupé au dernier mot avec « … » (jamais au milieu d'un mot, jamais sans marque : Q-0167). */
  const short = (s, n) => {
    if (s.length <= n) return s;
    const cut = s.slice(0, n - 1),
      at = cut.lastIndexOf(' ');
    return `${(at > n / 2 ? cut.slice(0, at) : cut).replace(/[\s,;:.]+$/, '')}…`;
  };
  /** Un texte borné, sans caractère de commande. */
  const text = (s, n) => typeof s === 'string' ? s.replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, n) : '';
  /** Un verdict lu d'ailleurs (le fichier du lanceur, le magasin de l'appareil, le fichier généré) : { verdict, comment?, at? } aux règles, sinon null ; un refus sans commentaire n'est pas un verdict. */
  // les règles d'une entrée (un verdict, son historique, une fiche remise à tester) sont celles de frame/lib/recette_verdicts.js — les mêmes que celles de l'adaptateur qui écrit le fichier du dépôt (SOG-0357) ;
  // la bibliothèque est chargée au début de l'écran
  let R = null,
    TM = null,
    PA = null,
    IC = null, // frame/lib/icons.js : le symbole « × » de « Abandonner ce test »
    SW = null; // frame/lib/search_words.js : les mots d'une recherche et son champ (SOG-0829)
  const histItem = v => R.histItem(v);
  const histOf = h => R.histOf(h);
  const entryOf = v => R.entryOf(v);
  /** Le verdict qu'une nouvelle livraison a remplacé (donné par le générateur) : { verdict, comment?, at? } aux règles, sinon null ; contrairement à
   *  entryOf, un refus sans commentaire reste dicible (« Relivré depuis votre refus du … »). */
  const previousEntry = v => {
    if (!v || typeof v !== 'object' || !VERDICTS.includes(v.verdict)) return null;
    const e = {
        verdict: v.verdict
      },
      c = text(v.comment, MAX_COMMENT);
    if (c) e.comment = c;
    if (typeof v.at === 'string' && AT.test(v.at)) e.at = v.at;
    return e;
  };
  /** Une carte de verdicts lue d'ailleurs : seules les entrées aux règles (identifiant SOG-nnnn), 1000 au plus. */
  // SOG-0847 : une entrée du fichier du LANCEUR versée depuis le dépôt garde sa provenance (`from: 'repo'`, seule valeur) ; les comparaisons se font sans elle (bare)
  const bare = e => {
    if (!e || typeof e !== 'object' || !Object.hasOwn(e, 'from')) return e;
    const {
      from,
      ...rest
    } = e;
    return rest;
  };
  const same = (a, b) => JSON.stringify(bare(a) ?? null) === JSON.stringify(bare(b) ?? null);
  const noFrom = m => Object.fromEntries(Object.entries(m).map(([k, v]) => [k, bare(v)]));
  const withFrom = (out, m) => {
    for (const k of Object.keys(out))
      if (m?.[k]?.from === 'repo') out[k] = {
        ...out[k],
        from: 'repo'
      };
    return out;
  };
  const cleanMap = m => withFrom(R.cleanMap(m), m);
  /** Le magasin de l'appareil (device/recette.json) : { pending (id → verdict, ou null : à retirer), unsent, open (sections dépliées) }. */
  const readStore = async c => {
    let s = null;
    try {
      s = await c.own?.get(STORE);
    } catch {
      s = null;
    }
    const pending = {};
    if (s?.pending && typeof s.pending === 'object' && !Array.isArray(s.pending))
      for (const k of Object.keys(s.pending).slice(0, MAX_ITEMS)) {
        if (!ID.test(k)) continue;
        if (s.pending[k] === null) pending[k] = null;
        else if (entryOf(s.pending[k])) pending[k] = entryOf(s.pending[k]);
      }
    return {
      pending,
      unsent: (Array.isArray(s?.unsent) ? s.unsent : []).filter(k => typeof k === 'string' && Object.hasOwn(pending, k)),
      open: Object.fromEntries(SECTIONS.map(k => [k, s?.open?.[k] === true])),
      popen: s?.popen && typeof s.popen === 'object' && !Array.isArray(s.popen) ? s.popen :
      {}, // les chemins dépliés ou repliés (recette_paths.js)
      steps: s?.steps ?? null // les états de pas de l'appareil, relus par PA.stepsOf
    };
  };
  const STORE_MAX_MS = 3000;
  /** Une promesse bornée : sa valeur, ou `late` passé ms (une base de l'appareil qui ne répond pas ne retient jamais un geste). */
  const bounded = (p, ms, late) => {
    let timer;
    return Promise.race([Promise.resolve(p).finally(() => clearTimeout(timer)), new Promise(res => timer = setTimeout(() => res(late),
      ms))]);
  };
  const saveStore = async (c, part) => {
    try {
      // Recette (8 déc.) : la lecture et l'écriture de la base de l'appareil sont bornées ; un geste attendait sans fin une base muette, sans envoi ni note
      const s = (await bounded(c.own?.get(STORE), STORE_MAX_MS, null).catch(() => null)) || {};
      await bounded(c.own?.put(STORE, {
        ...s,
        ...part
      }), STORE_MAX_MS, null);
    } catch {
      /* le choix vaut pour cet affichage seulement */
    }
  };
  const QID = /^Q-\d{4}$/;
  const MAX_Q = 200;
  // SOG-0323 (Q-0048 : « truncated by design ») : 300 / 500 / 200 avant ; la question, son contexte et chaque réponse s'affichent en entier (tools/recette_build.py dit les mêmes bornes)
  const MAX_QUESTION = 2000,
    MAX_OPT = 600;
  /** Le chemin d'une maquette du dépôt, de forme fermée (décision de l'ergonome du 08/12 : au téléphone, ni localhost ni organisation/) :
   * il commence par modules/, frame/ ou apps/, il contient /maquette/, il finit par .png ou .html, sans « .. » ni « // ». */
  const MOCKUP = /^(?:modules|frame|apps)\/(?:[\w.-]+\/)*?maquette\/(?:[\w.-]+\/)*[\w.-]+\.(?:png|html)$/;
  /** L'adresse d'un chemin de maquette, résolue contre la racine de la suite ; null si la forme n'est pas la sienne ou si l'adresse sort de la racine (même origine vérifiée après la résolution). */
  const mockupUrl = (p, root) => {
    if (!MOCKUP.test(p) || p.includes('..') || p.includes('//')) return null;
    try {
      const base = new URL(root),
        u = new URL(p, base);
      return u.origin === base.origin && u.href.startsWith(base.href) ? u.href : null;
    } catch {
      return null; // pas de racine lisible : le chemin reste du texte
    }
  };
  /** Une adresse http(s) lisible, telle qu'elle est écrite ; sinon null. */
  const webUrl = u => {
    try {
      new URL(u);
      return u;
    } catch {
      return null; // pas une adresse : du texte
    }
  };
  /** Un texte de la feuille pour l'écran : échappé ; une adresse http(s) écrite dedans devient un lien, et le chemin d'une maquette du dépôt
   * aussi (résolu contre root, la racine de la suite), l'un et l'autre dans un autre onglet. Rien d'autre ne devient lien : ni javascript:, ni balise, ni un autre chemin. */
  const richText = (s, root) => {
    s = String(s ?? '');
    let out = '',
      i = 0;
    for (const m of s.matchAll(/https?:\/\/[^\s<>"'`]+|(?<![\w./-])(?:modules|frame|apps)\/[\w./-]+/g)) {
      const raw = m[0].replace(/[.,;:!?)\]]+$/, ''),
        web = /^https?:/.test(raw);
      const href = web ? webUrl(raw) : mockupUrl(raw, root);
      if (!href) continue;
      // SOG-0867 : la capture (.png) d'une maquette du dépôt se VOIT dans le texte (dans son lien, à la largeur de l'écran, jamais plus large ; un filet de 1 px du jeton --sog-border et un peu d'air : l'image d'un écran de l'appli ne se confond pas avec la page) : sur un téléphone le lien seul
      // ouvre un onglet que l'utilisateur ne voit pas ; l'image est du même site (img-src 'self'), chargée à la demande
      const img = !web && raw.endsWith('.png') ? `<img data-mockup-img src="${esc(href)}" alt="${esc(raw)}" loading="lazy" style="display:block;box-sizing:border-box;max-width:100%;height:auto;margin:4px 0;padding:4px;border:1px solid var(--sog-border)">` : '';
      out += `${esc(s.slice(i, m.index))}<a href="${esc(href)}" target="_blank" rel="noopener noreferrer"${web ? '' : ' data-mockup'}>${esc(raw)}${img}</a>`;
      i = m.index + raw.length;
    }
    return out + esc(s.slice(i));
  };
  /** Une réponse lue d'ailleurs (le fichier du lanceur, le magasin de l'appareil, le fichier généré) : { choice: 0 à 9 | null, text, at? } aux règles, sinon null (au moins un choix ou un texte). */
  const answerOf = v => {
    if (!v || typeof v !== 'object') return null;
    const choice = Number.isInteger(v.choice) && v.choice >= 0 && v.choice <= 9 ? v.choice : null,
      tx = text(v.text, MAX_COMMENT);
    if (choice === null && !tx) return null;
    return {
      choice,
      text: tx,
      ...(typeof v.at === 'string' && AT.test(v.at) ? {
        at: v.at
      } : {})
    };
  };
  const answerMap = m => {
    const out = {};
    if (!m || typeof m !== 'object' || Array.isArray(m)) return out;
    let n = 0;
    for (const k of Object.keys(m)) {
      const a = QID.test(k) && n < MAX_ITEMS ? answerOf(m[k]) : null;
      if (a) {
        out[k] = m[k].from === 'repo' ? {
          ...a,
          from: 'repo'
        } : a;
        n++;
      }
    }
    return out;
  };
  /** Les questions du fichier (non fiable) : identifiant Q-nnnn, fiche SOG-nnnn, textes bornés, 2 à 6 réponses, 200 au plus. */
  const questionsOf = list => (Array.isArray(list) ? list : []).filter(q => q && typeof q === 'object' && QID.test(q.id)).slice(0, MAX_Q)
    .map(q => {
      const options = (Array.isArray(q.options) ? q.options : []).map(o => text(typeof o === 'string' ? o : o?.text, MAX_OPT)).filter(
        Boolean).slice(0, 6);
      return {
        id: q.id,
        fiche: typeof q.fiche === 'string' && ID.test(q.fiche) ? q.fiche : '',
        app: typeof q.app === 'string' ? q.app.slice(0, 20) : '',
        question: text(q.question, MAX_QUESTION),
        context: text(q.context, MAX_QUESTION),
        options,
        recommended: Number.isInteger(q.recommended) && q.recommended >= 0 && q.recommended < options.length ? q.recommended : null,
        since: /^\d{4}-\d{2}-\d{2}$/.test(String(q.since)) ? q.since : '',
        gen: q.state === 'answered' ? answerOf({
          choice: q.choice,
          text: q.text,
          at: q.at
        }) : null
      };
    }).filter(q => q.question && q.options.length >= 2);
  /** Les remarques sur les lecteurs (non fiable) : identifiant Q-nnnn, textes bornés (tools/recette_build.py dit les mêmes bornes), une remarque au moins, 200 au plus. */
  const readersOf = list => (Array.isArray(list) ? list : []).filter(r => r && typeof r === 'object' && QID.test(r.id)).slice(0, MAX_Q)
    .map(r => ({
      id: r.id,
      file: text(r.file, 300),
      question: text(r.question, MAX_QUESTION),
      closes: text(r.closes, MAX_OPT),
      blocks: text(r.blocks, MAX_OPT),
      gen: r.state === 'taken' || r.state === 'redelivered' ? answerOf({
        choice: r.choice,
        text: r.text,
        at: r.at
      }) : null
    })).filter(r => r.question);
  const TABS = ['tests', 'decisions', 'readers'];
  /** Le magasin des réponses (même fichier device/recette.json) : { dpending (id → réponse, ou null : à retirer), dunsent, tab }. */
  const readStoreD = async c => {
    let s = null;
    try {
      s = await c.own?.get(STORE);
    } catch {
      s = null;
    }
    const dpending = {};
    if (s?.dpending && typeof s.dpending === 'object' && !Array.isArray(s.dpending))
      for (const k of Object.keys(s.dpending).slice(0, MAX_Q)) {
        if (!QID.test(k)) continue;
        if (s.dpending[k] === null) dpending[k] = null;
        else if (answerOf(s.dpending[k])) dpending[k] = answerOf(s.dpending[k]);
      }
    return {
      dpending,
      dunsent: (Array.isArray(s?.dunsent) ? s.dunsent : []).filter(k => typeof k === 'string' && Object.hasOwn(dpending, k)),
      tab: TABS.includes(s?.tab) ? s.tab : 'tests'
    };
  };
  /** Le plan en deux nombres { n: livrées, m: prévues } d'après frame/help/roadmap.json (les « pas prévues » ne comptent pas) ; null si le fichier manque : la ligne n'est alors pas montrée. */
  const planCount = c => fetch(new URL('frame/help/roadmap.json', c.root), {
    cache: 'no-cache'
  }).then(r => r.ok ? r.json() : null).catch(() => null).then(d => {
    const caps = Array.isArray(d?.plan?.caps) ? d.plan.caps.filter(x => x && typeof x.p === 'string' && x.p !== 'no') : [];
    return caps.length ? {
      n: caps.filter(x => x.p === 'done').length,
      m: caps.length
    } : null;
  });
  let docP = null;
  /** La liste des tests (JSON) ; null si elle est introuvable. */
  const load = c => docP ||= fetch(new URL('frame/help/recette.json', c.root), {
    cache: 'no-cache'
  }).then(r => r.ok ? r.json() : null).catch(() => null).then(d => (d || (docP = null), d));

  /** Dessine l'écran de la recette dans view. */
  async function screen(view, c) {
    const {
      t
    } = c;
    // une date « AAAA-MM-JJ » dans l'écriture de la langue (10/11/2026 ; 10.11.2026 en allemand), jamais en ISO ; une autre forme reste telle quelle
    const dayOf = d => /^\d{4}-\d{2}-\d{2}$/.test(String(d)) ? new Date(`${d}T00:00:00Z`).toLocaleDateString({
      fr: 'fr-FR',
      en: 'en-GB',
      de: 'de-DE',
      es: 'es-ES'
    } [c.lang?.() || 'fr'] || 'fr-FR', {
      timeZone: 'UTC',
      year: 'numeric',
      month: '2-digit',
      day: '2-digit'
    }) : String(d ?? '');
    const rich = s => richText(s, c.root); // les chemins de maquette résolus contre la racine de cette suite
    R ||= await import(new URL('frame/lib/recette_verdicts.js', c.root).href);
    SW ||= await import(new URL('frame/lib/search_words.js', c.root).href);
    IC ||= await import(new URL('frame/lib/icons.js', c.root).href).catch(() => null);
    TM ||= await import(new URL('frame/lib/time.js', c.root).href).catch(() => null);
    PA ||= await import(new URL('frame/lib/recette_paths.js', c.root).href).catch(() =>
      null); // sans elle : pas de chemins, la liste d'avant
    const [d, planN] = await Promise.all([load(c), planCount(c)]);
    if (!d || !Array.isArray(d.tests)) {
      view.innerHTML = `<h1>${esc(t(T.title))}</h1><p class="f-card">${esc(t(T.missing))}</p>`;
      return;
    }
    const P = PA ? PA.pathsOf(d.paths) : null; // les chemins de test : une entrée non fiable, relue ici
    const noTestIds = new Set(P?.noTest.map(n => n.id) || []); // sortis de la liste, avec leur raison
    const tests = d.tests.filter(x => x && typeof x === 'object' && ID.test(x.id)).slice(0, MAX_ITEMS).map(x => ({
      id: x.id,
      app: typeof x.app === 'string' ? x.app.slice(0, 20) : '',
      title: x.title,
      test: text(x.test, 700),
      since: /^\d{4}-\d{2}-\d{2}$/.test(String(x.since)) ? x.since : '',
      state: ['todo', 'known', ...VERDICTS].includes(x.state) ? x.state : 'todo',
      // la date de la dernière livraison de la fiche (UTC, « AAAA-MM-JJThh:mm:ssZ ») et le verdict qu'elle a remplacé : lus comme des entrées non fiables
      delivered: typeof x.delivered === 'string' && DELIVERED.test(x.delivered) ? x.delivered : '',
      previous: previousEntry(x.previous),
      history: histOf(x.history),
      gen: VERDICTS.includes(x.state) ? entryOf({
        verdict: x.state,
        comment: x.comment,
        at: x.at,
        history: x.history
      }) : null
    })).filter(x => !noTestIds.has(x.id));
    const apps = (Array.isArray(d.apps) ? d.apps : []).filter(a => typeof a === 'string' && tests.some(x => x.app === a));
    const saved = await readStore(c);
    const savedD = await readStoreD(c);
    const ui = {
      app: '',
      file: {},
      // les verdicts écrits par le lanceur
      fileRead: false,
      repo: {}, // SOG-0357 : les verdicts du fichier du dépôt (pilot/<trigramme>/recette/verdicts.json), entrée non fiable — lot (C) : ceux des tests de cette liste, pas datés dans le futur
      repoAll: {}, // le même fichier entier (aux règles) : ce qui est réécrit, rien n'y est perdu
      repoRead: false,
      ignored: 0, // lot (B) : ses verdicts pour un test inconnu de cette liste, comptés et dits, jamais versés
      noOrg: false, // lot (B) : le lanceur de ce poste a répondu « no-organisation » : réponses et verdicts partent par le dépôt des données
      local: saved.pending,
      // ceux de cet appareil, pas encore envoyés (null : à retirer)
      unsent: new Set(saved.unsent),
      lastGesture: '', // la fiche (ou la question) du dernier geste, tant qu'aucun autre bouton de geste n'a été touché (SOG-0497)
      why: '', // pourquoi le dernier verdict n'est pas parti (SOG-0497) : busy, offline, unknown, failed, ou la raison du lanceur (no-organisation…)
      open: saved.open,
      more: {},
      draft: {},
      need: '',
      // l'onglet « À trancher » (SOG-0241)
      tab: savedD.tab,
      rq: '', // SOG-0829 : la recherche tapée dans l'onglet ; le temps de l'écran, effacée au changement d'onglet
      dlocal: savedD.dpending,
      dunsent: new Set(savedD.dunsent),
      dfile: {},
      dfileRead: false,
      drepo: {}, // lot (B) : les réponses du fichier du dépôt de CE trigramme (pilot/<trigramme>/recette/decisions.json), entrée non fiable, aux questions de cette liste seulement
      drepoAll: {}, // le même fichier entier (aux règles) : ce qui est réécrit, rien n'y est perdu
      drepoRead: false,
      dignored: 0, // ses réponses à une question fermée ou inconnue : comptées, dites, jamais versées
      dedit: new Set(),
      ddraft: {},
      dneed: '',
      dwhy: '', // pourquoi la dernière réponse n'est pas partie : unknown (le lanceur n'a pas ce verbe), offline, busy, failed, none (pas de lanceur sur cet appareil), no-organisation (et les autres raisons du lanceur), repo (le dépôt n'a pas reçu), thrown (exception de l'envoi)
      // les chemins de test : les états de pas (clé « C1:3 »), le pas dont on écrit les mots, les chemins repliés ou dépliés, les replis ouverts (le temps de l'écran)
      steps: PA && P ? PA.stepsOf(saved.steps, P.paths) : {},
      sdraft: {},
      sopen: {}, // les pas dont le champ de commentaire est ouvert par « Ajouter un commentaire » (le temps de l'écran)
      sko: '',
      sneed: '',
      popen: Object.fromEntries(Object.entries(saved.popen).filter(([k, v]) => PA?.PID.test(k) && typeof v === 'boolean').slice(0,
        30)),
      copen: {}
    };
    // ---- ce que dit un test : son verdict en vigueur (l'appareil, puis le lanceur, puis le fichier généré), ou rien
    /** L'entrée en vigueur d'une fiche dans les FICHIERS : la plus récente, par son heure, de celle du lanceur (organisation/RECETTE.json) et de celle du dépôt (le téléphone) — SOG-0357. */
    // SOG-0497 : la liste générée entre aussi dans le départage — la plus récente des trois l'emporte (le fichier du lanceur d'abord à heure égale) ; un fichier lu ne fait jamais reculer un verdict plus récent
    const fileEntry = x => R.latest(ui.fileRead ? ui.file[x.id] : null, ui.repoRead ? ui.repo[x.id] : null, x.gen) || null;
    const rawEntry = x => Object.hasOwn(ui.local, x.id) ? ui.local[x.id] : fileEntry(x);
    /** Le verdict en vigueur vient-il du fichier du DÉPÔT (le téléphone), sur un poste qui a son propre fichier (un lanceur) ? Il le dit : « du téléphone » — il ne passe pas pour un verdict donné ici. */
    const fromRepoOf = x => ui.fileRead && !Object.hasOwn(ui.local, x.id) && (rawEntry(x)?.from === 'repo' || !!ui.repo[x.id] && same(
      rawEntry(
        x), ui.repo[x.id]));
    const rawVerdict = x => {
      const e = rawEntry(x);
      return e && e.verdict ? e : null; // une fiche remise à tester n'a plus de verdict en vigueur (SOG-0351)
    };
    /** L'historique d'une fiche : les verdicts qu'elle a remplacés ou qu'on a remis à tester, jamais effacés (SOG-0351). */
    const historyOf = x => rawEntry(x)?.history || x.history || [];
    // un verdict plus ancien que la dernière livraison de la fiche n'est plus en vigueur : le test revient à tester (comparaison des instants, jamais du texte)
    const superseded = (x, v) => !!(v?.at && x.delivered && Date.parse(v.at) < Date.parse(x.delivered));
    const verdictOf = x => {
      const v = rawVerdict(x);
      return superseded(x, v) ? null : v;
    };
    /** Le verdict que la dernière livraison a remplacé : celui qui est lu du lanceur ou de l'appareil, à défaut ce que le générateur en dit ; null sinon. */
    const previousOf = x => {
      const v = rawVerdict(x);
      return superseded(x, v) ? v : x.previous;
    };
    const known = x => x.state === 'known';
    // la dernière recette : le jour du dernier verdict d'avant aujourd'hui ; « du jour » = livré depuis (tout, sans verdict encore)
    let lastDay = '';
    const setLastDay = () => {
      const today = new Date().toISOString().slice(0, 10),
        days = tests.map(x => fileEntry(x)).filter((v, i) => v && v.verdict && !superseded(tests[i], v)).map(
          v => v.at
          ?.slice(0, 10)).filter(d => d && d < today)
        .sort(); // les verdicts d'aujourd'hui ne font pas de la recette d'hier
      lastDay = days[days.length - 1] || '';
    };
    setLastDay();
    const sectionOf = x => known(x) ? 'known' : verdictOf(x) ? verdictOf(x).verdict === 'abandon' ? 'dropped' : 'seen' : previousOf(
        x) || !lastDay || x.since > lastDay ? 'today' :
      'older';
    const shownTests = () => tests.filter(x => !ui.app || x.app === ui.app);
    const appName = a => T.app[a] ? t(T.app[a]) : a;
    // SOG-0303 : le champ de saisie grandit avec le texte (quatre lignes au départ, douze au plus, puis il défile) ; un compteur discret à partir de COUNT_FROM signes
    const counter = v => {
      const n = String(v ?? '').length;
      return `<small class="f-muted f-rc-count" data-count${n >= COUNT_FROM ? '' : ' hidden'}>${esc(t(T.count, { n, max: MAX_COMMENT }))}</small>`;
    };
    /** Hauteur du champ selon son texte, bornée à ROWS_MAX lignes ; sans effet sur un champ caché (un volet fermé : on le recalcule à l'ouverture). */
    const fit = ta => {
      if (!ta.offsetParent) return;
      const cs = getComputedStyle(ta),
        lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.4,
        edge = parseFloat(cs.borderTopWidth) + parseFloat(cs.borderBottomWidth),
        cap = ROWS_MAX * lh + parseFloat(cs.paddingTop) + parseFloat(cs.paddingBottom) + edge;
      ta.style.height = 'auto'; // la mesure : la hauteur naturelle des quatre lignes, puis celle du texte
      const h = `${Math.round(Math.min(Math.max(ta.scrollHeight + edge, ta.offsetHeight), cap))}px`;
      if (ta.style.height !== h) ta.style.height = h;
    };
    const fitAll = root => root.querySelectorAll('textarea[data-comment], textarea[data-dtext], textarea[data-step-comment]').forEach(
      fit);
    /** Le compteur du champ : écrit seulement si sa valeur change. */
    const count = ta => {
      const el = ta.parentElement?.querySelector('[data-count]');
      if (!el) return;
      const n = ta.value.length,
        txt = t(T.count, {
          n,
          max: MAX_COMMENT
        });
      if (el.textContent !== txt) el.textContent = txt;
      if (el.hidden !== (n < COUNT_FROM)) el.hidden = n < COUNT_FROM;
    };
    const item = (x, flat = false) => {
      const v = verdictOf(x);
      const redoBtn = `<button type="button" data-redo="${esc(x.id)}">${esc(t(v?.verdict === 'abandon' ? T.restore : T.redo))}</button>`; // « Rétablir » pour un test abandonné, sinon « Remettre à tester »
      const head = `<p><span class="f-rm-id">${esc(x.id)}</span> <b>${esc(t(row(x.title)))}</b>${x.since ? ` <small class="f-muted">${esc(t(T.since, { d: dayOf(x.since) }))}</small>` : ''}${ui.unsent.has(x.id) ? ` <small class="f-rm-unsent" data-unsent>${esc(t(T.unsent))}</small>` : ''}</p>
        <p class="f-rc-test" lang="fr" data-test>${esc(x.test)}</p>`;
      if (known(x)) return `<li class="f-rc-item" data-id="${esc(x.id)}" data-state="known">${head}<p class="f-muted" data-known>${esc(t(T.knownLine))}</p></li>`;
      if (v) return `<li class="f-rc-item" data-id="${esc(x.id)}" data-state="${v.verdict}">${head}${v.verdict === 'abandon' ? '<div class="f-rc-line">' : ''}<p data-verdict="${v.verdict}">${flat ? `<span class="f-rc-apptag" data-app-tag>${esc(appName(x.app))}</span> ` : ''}<b>${esc(t(T[v.verdict]))}</b>${v.at ? ` <small class="f-muted" data-verdict-at title="${esc(v.at)}">${esc(TM?.fmtMoment ? TM.fmtMoment(v.at, c.lang?.() || 'fr') : `${v.at.slice(0, 10)} ${v.at.slice(11, 16)}Z`)}</small>` : ''}${fromRepoOf(x) ? ` <small class="f-rm-origin" data-origin>${esc(t(T.fromRepo))}</small>` : ''}${ui.unsent.has(x.id) ? '' : ` <small class="f-rm-sent" data-sent>${esc(t(T.sent))}</small>`}${v.comment ? ` — ${esc(v.comment)}` : ''}</p>
        ${v.verdict === 'abandon' ? `${redoBtn}</div>` : `<div class="f-row">${redoBtn}</div>`}</li>`;
      const p = previousOf(x),
        why = p ? `<p class="f-muted" data-redelivered="${p.verdict}">${esc(t(T.redelivered[p.verdict === 'ko' && !p.comment ? 'koBare' : p.verdict === 'reserve' && !p.comment ? 'ok' : p.verdict], { d: (p.at || x.delivered || '').slice(0, 10), c: p.comment || '' }))}</p>` : '';
      const hist = historyOf(x),
        last = hist[hist.length - 1],
        // le dernier verdict gardé de la fiche, en gris sous le test (SOG-0351) : ce que l'utilisateur a écrit n'est jamais perdu en remettant à tester
        lastLine = last && !(p && p.comment === last.comment && p.verdict === last.verdict) ? `<p class="f-muted" data-last-note="${last.verdict}">${esc(t(T.lastNote[last.verdict], { d: (last.at || '').slice(0, 10), c: last.comment || '' }))}</p>` : '',
        who = t(T.commentFor, {
          id: x.id,
          title: t(row(x.title))
        });
      return `<li class="f-rc-item" data-id="${esc(x.id)}" data-state="todo"><button type="button" class="f-rc-drop" data-abandon="${esc(x.id)}" aria-label="${esc(t(T.abandonBtn))}" title="${esc(t(T.abandonBtn))}">${IC?.svg('x', { size: 18 }) || '×'}</button>${head}${why}${lastLine}
        <label class="f-field"><span data-comment-for>${esc(who)}</span><textarea data-comment="${esc(x.id)}" aria-label="${esc(who)}" placeholder="${esc(x.id)}" rows="${ROWS_MIN}" maxlength="${MAX_COMMENT}">${esc(ui.draft[x.id] || '')}</textarea>${counter(ui.draft[x.id])}</label>
        ${ui.need === x.id ? `<p class="f-warn" data-need>${esc(t(ui.needKind === 'reserve' ? T.needReserve : T.need))}</p>` : ''}
        <div class="f-row"><button type="button" class="primary" data-ok="${esc(x.id)}">${esc(t(T.ok))}</button><button type="button" data-reserve="${esc(x.id)}">${esc(t(T.reserveBtn))}</button><button type="button" data-ko="${esc(x.id)}">${esc(t(T.ko))}</button></div></li>`;
    };
    // ---- les chemins de test (frame/lib/recette_paths.js) : les pas, leurs trois états (bon, mauvais, non jouée) et le verdict de leurs fiches (la règle : derive)
    const cites = P ? PA.citesOf(P.paths) : new Map();
    const cover = P ? PA.coverage(P.paths, tests.filter(x => !known(x)).map(x => x.id)) :
      new Map(); // essai → le premier chemin qui le couvre : jamais listé deux fois
    const stepAt = new Map();
    for (const p of P?.paths || []) p.steps.forEach((s, i) => stepAt.set(PA.stepKey(p.id, i), {
      p,
      s,
      i
    }));
    const stepState = k => ui.steps[k]?.s || null;
    const usePaths = () => !!P && !ui.app; // filtré par application, la liste est celle d'avant : tous les essais de l'application
    const pathOpen = p => Object.hasOwn(ui.popen, p.id) ? ui.popen[p.id] : !p.folded;
    const cnt = (forms, n) => t(forms.map(f => f[n === 1 ? 0 : 1])).replace('{n}', n);
    const stepHtml = (p, s, i) => {
      const k = PA.stepKey(p.id, i),
        st = stepState(k),
        e = ui.steps[k],
        asking = ui.sko === k,
        open = asking || !!ui.sopen[
          k
        ], // le champ : ouvert de lui-même sur « Mauvais », ou par « Ajouter / Modifier le commentaire » (un pas a TOUJOURS son champ, comme un test unitaire)
        who = t(st === 'ko' || asking ? T.stepCommentFor : T.stepCommentAny, {
          p: p.id,
          n: i + 1
        }),
        draft = ui.sdraft[k] ?? e?.c ?? '',
        btn = (kind, label) => `<button type="button" data-sbtn="${kind}" data-skey="${esc(k)}" aria-pressed="${st === kind || (kind === 'skip' && !st)}">${esc(label)}</button>`;
      return `<li class="f-rc-item f-rc-step" data-step="${esc(k)}" data-state="${st || 'todo'}"${s.optional ? ' data-optional' : ''}>
        <p class="f-rc-gesture"><b class="f-rm-id">${i + 1}.</b> <span lang="fr" data-gesture>${esc(s.gesture)}</span>${s.optional ? ` <small class="f-muted" data-optional-tag>${esc(t(T.optional))}</small>` : ''}</p>
        ${s.expect ? `<p class="f-rc-test" lang="fr" data-expect>${esc(s.expect)}</p>` : ''}
        ${!open && e?.c ? `<p data-step-note>${esc(e.c)}</p>` : ''}
        ${open ? `<label class="f-field"><span data-comment-for>${esc(who)}</span><textarea data-step-comment="${esc(k)}" aria-label="${esc(who)}" rows="${ROWS_MIN}" maxlength="${MAX_COMMENT}">${esc(draft)}</textarea>${counter(draft)}</label>${ui.sneed === k ? `<p class="f-warn" data-need>${esc(t(T.stepNeed))}</p>` : ''}${!st && !asking ? `<p class="f-muted" data-step-comment-hint>${esc(t(T.stepCommentHint))}</p>` : ''}${st || asking ? `<div class="f-row"><button type="button" data-step-comment-save="${esc(k)}">${esc(t(T.stepCommentSave))}</button></div>` : ''}` : `<div class="f-row"><button type="button" data-step-comment-open="${esc(k)}">${esc(t(e?.c ? T.stepCommentEdit : T.stepCommentAdd))}</button></div>`}
        <div class="f-row" role="group" aria-label="${esc(t(T.stepResult, { n: i + 1 }))}">${btn('ok', t(T.stepOk))}${btn('ko', t(T.stepKo))}${btn('skip', t(T.stepSkip))}</div></li>`;
    };
    const pathHtml = p => {
      const played = p.steps.filter((s, i) => stepState(PA.stepKey(p.id, i))).length,
        mineT = tests.filter(x => cover.get(x.id) === p.id).sort((a, b) => a.id.localeCompare(b.id)),
        todoN = mineT.filter(x => !verdictOf(x)).length,
        toPlay = p.steps.some((s, i) => !s.optional && !stepState(PA.stepKey(p.id, i))),
        anyBad = p.steps.some((s, i) => stepState(PA.stepKey(p.id, i)) === 'ko');
      return `<details class="f-rc-sec f-rc-path" data-path="${esc(p.id)}"${pathOpen(p) ? ' open' : ''}><summary><b><span class="f-rm-id">${esc(p.id)}</span> <span lang="fr">${esc(p.title)}</span></b>${p.where ? ` <small class="f-muted" lang="fr" data-where>${esc(p.where)}</small>` : ''}${p.steps.length ? ` <small class="f-muted" data-progress>${esc(t(T.stepsDone, { k: played, n: p.steps.length }))}</small>` : ''}${p.note ? ` <small class="f-muted" lang="fr" data-summary-note>${esc(p.note)}</small>` : ''}</summary>
        ${p.note || p.ref ? `<p class="f-muted" data-path-note>${p.note ? `<span lang="fr">${esc(p.note)}</span>` : ''}${p.ref ? ` <span class="f-rm-id">${esc(p.ref)}</span>` : ''}</p>` : ''}
        ${p.steps.length ? `<ol class="f-rc-list" data-steps>${p.steps.map((s, i) => stepHtml(p, s, i)).join('')}</ol>` : ''}
        ${toPlay ? `<div class="f-row"><button type="button" class="primary" data-path-all="${esc(p.id)}">${esc(t(anyBad ? T.pathRest : T.pathAll))}</button></div>` : ''}
        ${mineT.length ? `<details class="f-rc-covered" data-covered="${esc(p.id)}"${ui.copen[p.id] ? ' open' : ''}><summary>${esc(cnt(T.covered, mineT.length))}${todoN ? ` · ${esc(sumPart(t, 'todo', todoN))}` : ''}</summary><ul class="f-rc-list">${mineT.map(x => item(x)).join('')}</ul></details>` : ''}</details>`;
    };
    /** Change l'état de pas ([{ key, state: 'ok' | 'ko' | null, comment? }]) et écrit le verdict de leurs fiches d'après tous les pas qui les citent (derive) : UN enregistrement, UNE note, UN « Annuler ». */
    const applySteps = async (changes, focus) => {
      const before = {
          steps: {},
          fich: {}
        },
        stamp = now();
      for (const ch of changes) {
        before.steps[ch.key] = ui.steps[ch.key] ?? null;
        if (ch.state) ui.steps[ch.key] = {
          s: ch.state,
          g: PA.gist(stepAt.get(ch.key).s.gesture),
          ...(ch.comment ? {
            c: ch.comment
          } : {}),
          at: stamp
        };
        else delete ui.steps[ch.key];
        delete ui.sdraft[ch.key];
        delete ui.sopen[ch.key];
      }
      ui.sko = '';
      ui.sneed = '';
      let n = 0,
        bad = false;
      for (const f of new Set(changes.filter(ch => ch.state).flatMap(ch => stepAt.get(ch.key).s.fiches))) {
        const x = tests.find(y => y.id === f),
          e = x && !known(x) ? PA.derive(cites.get(f), ui.steps) : null,
          cur = x ? verdictOf(x) : null;
        if (!e || (cur && cur.verdict === e.verdict && (e.verdict === 'ok' ? !e.comment || cur.comment === e.comment : cur
            .comment === e.comment))) continue;
        const prev = snapshot(f),
          hist = keepHistory(prev);
        before.fich[f] = prev;
        ui.local[f] = {
          ...e,
          at: stamp,
          ...(hist.length ? {
            history: hist
          } : {})
        };
        ui.unsent.add(f);
        delete ui.draft[f];
        n++;
        bad ||= e.verdict === 'ko';
      }
      await saveStore(c, {
        pending: ui.local,
        unsent: [...ui.unsent],
        steps: ui.steps
      });
      draw(focus);
      if (!n) return; // aucun verdict n'est écrit (« Non jouée », ou des pas encore à jouer) : l'état du pas est gardé, sans note
      const sent = await send(true);
      draw(focus);
      const note = t(T.pathNoted[bad ? 'ko' : 'ok'], {
        p: stepAt.get(changes[0].key).p.id,
        n
      });
      c.notify?.(sent ? note : t(T.unrecorded, {
        note,
        why: whyText()
      }), bad || !sent ? 'warn' : 'ok', {
        key: 'recette-undo',
        ms: 15000,
        action: {
          label: t(T.undo),
          run: async () => {
            for (const [k, v] of Object.entries(before.steps)) {
              if (v) ui.steps[k] = v;
              else delete ui.steps[k];
            }
            for (const [f, v] of Object.entries(before.fich)) {
              ui.local[f] = v; // l'état d'avant (null : la fiche n'avait aucune entrée)
              ui.unsent.add(f);
            }
            await saveStore(c, {
              pending: ui.local,
              unsent: [...ui.unsent],
              steps: ui.steps
            });
            draw();
            if (await send(false)) draw();
          }
        }
      });
    };
    /** Un toucher sur « Bon », « Mauvais » ou « Non jouée » d'un pas : « Mauvais » ouvre le champ des mots (obligatoires) puis enregistre ; « Non jouée » n'écrit rien. */
    const stepGesture = async (key, kind) => {
      if (!stepAt.has(key)) return;
      const sel = `[data-skey="${CSS.escape(key)}"][data-sbtn="${kind}"]`,
        ta = `[data-step-comment="${CSS.escape(key)}"]`,
        typed = () => text(ui.sdraft[key] ?? view.querySelector(ta)?.value,
          MAX_COMMENT); // ce qui est écrit dans le champ du pas (ouvert ou non)
      if (kind === 'ko') {
        const words = typed();
        if (ui.sko !== key && !words && !ui.sopen[
            key
          ]) { // premier toucher : le champ s'ouvre, et dit qu'il faut des mots (un pas déjà mauvais s'ouvre rempli, sans reproche)
          ui.sko = key;
          ui.sneed = ui.steps[key]?.s === 'ko' ? '' : key;
          return draw(ta);
        }
        const comment = words || text(ui.sdraft[key] === undefined ? ui.steps[key]?.c : '', MAX_COMMENT);
        if (!comment) {
          ui.sko = key;
          ui.sneed = key;
          return draw(ta);
        }
        return applySteps([{
          key,
          state: 'ko',
          comment
        }], sel);
      }
      if (kind === 'skip') {
        ui.sko = '';
        ui.sneed = '';
        delete ui.steps[key];
        delete ui.sdraft[key];
        delete ui.sopen[key];
        await saveStore(c, {
          steps: ui.steps
        });
        return draw(sel);
      }
      const comment = typed() || (ui.steps[key]?.s === 'ok' ? text(ui.steps[key].c, MAX_COMMENT) :
        ''); // « Bon » emporte le commentaire écrit (celui d'un pas déjà bon est gardé)
      return applySteps([{
        key,
        state: 'ok',
        comment
      }], sel);
    };
    const pathAll = pid => {
      const p = P?.paths.find(q => q.id === pid);
      if (!p) return;
      const changes = p.steps.map((s, i) => ({
        key: PA.stepKey(p.id, i),
        s
      })).filter(({
        key,
        s
      }) => !s.optional && !stepState(key)).map(({
        key
      }) => ({
        key,
        state: 'ok'
      }));
      if (changes.length) applySteps(changes, `[data-path="${CSS.escape(pid)}"] summary`);
    };
    /** Une section : ses tests par application, sept visibles puis « Voir les n autres » ; hors « Tests du jour » elle est repliée jusqu'à un toucher sur son titre. */
    const sectionHtml = (k, list) => {
      if (!list.length) return '';
      if (k === 'seen' || k ===
        'dropped'
      ) { // SOG-0355 : UNE suite, sans groupe par application, le dernier verdict en tête, l'application en étiquette et l'heure du verdict sur chaque ligne
        const flat = [...list].sort((a, b) => String(verdictOf(b)?.at || '').localeCompare(String(verdictOf(a)?.at || '')) || a.id
            .localeCompare(b.id)),
          all = ui.more[k],
          vis = all ? flat : flat.slice(0, SEVEN),
          rest = flat.length - vis.length;
        const more = rest > 0 ? `<p><button type="button" data-more="${k}">${esc(t(rest === 1 ? T.moreOne : T.more, { n: rest }))}</button></p>` : all && flat.length > SEVEN ? `<p><button type="button" data-more="${k}">${esc(t(T.less))}</button></p>` : '';
        return `<details class="f-rc-sec" data-section="${k}"${ui.open[k] ? ' open' : ''}><summary><b>${esc(t(T.section[k]))} <span class="f-muted" data-count>(${flat.length})</span></b></summary><ul class="f-rc-list" data-seen-list>${vis.map(x => item(x, true)).join('')}</ul>${more}</details>`;
      }
      // d'une application, les tests relivrés d'abord (ils reviennent après un verdict), puis les plus récents
      const sorted = [...list].sort((a, b) => apps.indexOf(a.app) - apps.indexOf(b.app) || (previousOf(b) ? 1 : 0) - (previousOf(a) ?
        1 : 0) || (b.since || '').localeCompare(a.since ||
        '') || a.id.localeCompare(b.id));
      const all = ui.more[k],
        vis = all ? sorted : sorted.slice(0, SEVEN),
        rest = sorted.length - vis.length;
      let last = null;
      const body = vis.map(x => {
        const h = x.app !== last ? `${last === null ? '' : '</ul>'}<h3 data-app-title>${esc(appName(x.app))}</h3><ul class="f-rc-list">` : '';
        last = x.app;
        return h + item(x);
      }).join('') + (last === null ? '' : '</ul>');
      const more = rest > 0 ? `<p><button type="button" data-more="${k}">${esc(t(rest === 1 ? T.moreOne : T.more, { n: rest }))}</button></p>` : all && sorted.length > SEVEN ? `<p><button type="button" data-more="${k}">${esc(t(T.less))}</button></p>` : '';
      const title = `${esc(t(T.section[k]))} <span class="f-muted" data-count>(${sorted.length})</span>`;
      return k === 'today' ? `<section class="f-rc-sec" data-section="${k}"><h2>${title}</h2>${body}${more}</section>` :
        `<details class="f-rc-sec" data-section="${k}"${ui.open[k] ? ' open' : ''}><summary><b>${title}</b></summary>${body}${more}</details>`;
    };
    // ---- l'onglet « À trancher » : une carte par question, les non répondues d'abord
    const questions = questionsOf(d.decisions);
    const readers = readersOf(d.readers);
    const answered = () => questions.length || readers.length; // ce qui se lit et s'écrit par recette/decision
    const tabNow = () => ui.tab === 'decisions' && questions.length || ui.tab === 'readers' && readers.length ? ui.tab : 'tests';
    // SOG-0497 : la réponse du fichier du lanceur et celle de la liste générée se départagent par l'heure (la plus récente) ; la liste n'est recompilée qu'à l'intégration
    const answerNow = q => Object.hasOwn(ui.dlocal, q.id) ? ui.dlocal[q.id] : R.latest(ui.dfileRead && Object.hasOwn(ui.dfile, q.id) ?
      ui
      .dfile[q.id] : null, ui.drepoRead && Object.hasOwn(ui.drepo, q.id) ? ui.drepo[q.id] : null, q.gen) || null;
    // lot (B), condition 4 de l'ergonome : la même question répondue sur un autre appareil et sur ce poste — la plus récente l'emporte, et la carte dit qu'elle vient du dépôt (la marque des verdicts)
    const fromRepoDec = q => ui.dfileRead && !Object.hasOwn(ui.dlocal, q.id) && (answerNow(q)?.from === 'repo' || Object.hasOwn(ui
      .drepo, q
      .id) && same(answerNow(q), ui.drepo[q.id]));
    const undecided = () => questions.filter(q => !answerNow(q)).length;
    const waitingN = () => questions.length -
      undecided(); // les réponses données que les sessions n'ont pas encore prises en compte (la question reste listée jusqu'à sa fermeture)
    const decisionItem = q => {
      const a = answerNow(q),
        editing = !a || ui.dedit.has(q.id),
        head = `<p><button type="button" class="f-rm-id" data-copy="${esc(q.fiche || q.id)}" title="${esc(t(T.dCopy))}">${esc(q.fiche || q.id)}</button> <small class="f-muted">${esc([q.fiche ? q.id : '', q.app ? appName(q.app) : ''].filter(Boolean).join(' · '))}</small>${Object.hasOwn(ui.dlocal, q.id) ? ` <small class="f-warn" data-unsent>${esc(t(ui.dwhy === 'unknown' ? T.dUnknown : T.unsent))}</small>` : ''}</p>
        <p><b>${rich(q.question)}</b></p>${q.context ? `<p class="f-muted" data-context>${rich(q.context)}</p>` : ''}`;
      if (!editing) return `<li class="f-rc-item" data-q="${esc(q.id)}" data-state="answered">${head}<p data-answer><b>${esc(t(T.dYours))}</b> : ${a.choice !== null && q.options[a.choice] ? rich(q.options[a.choice]) : ''}${a.choice !== null && a.text ? ' · ' : ''}${esc(a.text)}${fromRepoDec(q) ? ` <small class="f-rm-origin" data-origin>${esc(t(T.fromRepo))}</small>` : ''}</p>
        <p class="f-muted" data-taken>${esc(a.at ? t(T.dTaken, { d: dayOf(a.at.slice(0, 10)) }) : t(T.dTakenNoDate))}</p>
        <div class="f-row"><button type="button" data-dmod="${esc(q.id)}">${esc(t(T.dModify))}</button></div></li>`;
      const dr = ui.ddraft[q.id] || {
        choice: a?.choice ?? null,
        text: a?.text || ''
      };
      return `<li class="f-rc-item" data-q="${esc(q.id)}" data-state="todo">${head}
        <div role="radiogroup" aria-label="${esc(q.question)}">${q.options.map((o, i) => `<label class="f-rc-opt"><input type="radio" name="dq-${esc(q.id)}" value="${i}" data-dchoice="${esc(q.id)}"${dr.choice === i ? ' checked' : ''}> ${rich(o)}${q.recommended === i ? ` <small class="f-muted" data-proposed>(${esc(t(T.dProposed))})</small>` : ''}</label>`).join('')}</div>
        <label class="f-field">${esc(t(T.dFree))}<textarea data-dtext="${esc(q.id)}" rows="${ROWS_MIN}" maxlength="${MAX_COMMENT}">${esc(dr.text)}</textarea>${counter(dr.text)}</label>
        ${ui.dneed === q.id ? `<p class="f-warn" data-need>${esc(t(T.dNeed))}</p>` : ''}
        <div class="f-row"><button type="button" class="primary" data-dok="${esc(q.id)}">${esc(t(T.dAnswer))}</button></div></li>`;
    };
    /** L'état d'une remarque sur un lecteur : le choix de la réponse (0 « pris en compte », 1 « relivré »), sinon « à prendre ». */
    const readerState = r => ['taken', 'redelivered'][answerNow(r)?.choice] || 'todo';
    const unsentOf = list => list.filter(x => ui.dlocal[x.id]).length;
    /** Le bandeau des réponses gardées sur l'appareil, en tête d'un onglet qui en attend. */
    const keptBanner = list => unsentOf(list) ? `<p class="f-warn" data-dbanner role="status">${esc(t(T.dKept, { n: unsentOf(list) }))}${ui.dwhy === 'unknown' ? ` ${esc(t(T.dUnknown))}` : ui.dwhy === 'repo' ? ` ${esc(t(T.dNoRepo))}` : ui.dwhy === 'offline' && launcher() ? ` ${esc(t(T.dNoLauncher))}` : ''}</p>` : '';
    const readerItem = r => {
      const st = readerState(r),
        look = {
          todo: 'todo',
          taken: 'known',
          redelivered: 'ok'
        } [st], // le filet de gauche des cartes de la page
        gesture = (n, label, k) => `<button type="button" class="f-rm-btn" data-r${k}="${esc(r.id)}" aria-pressed="${answerNow(r)?.choice === n}">${esc(t(label))}</button>`;
      return `<li class="f-rc-item" data-q="${esc(r.id)}" data-state="${look}" data-reader="${st}">${r.file ? `<p><code data-file>${esc(r.file)}</code></p>` : ''}<p><b>${rich(r.question)}</b></p>${r.closes ? `<p class="f-muted" data-closes>${esc(t(T.rClosedBy)).replace('{x}', () => rich(r.closes))}</p>` : ''}${r.blocks ? `<p class="f-muted" data-blocks>${esc(t(T.rBlocks)).replace('{x}', () => rich(r.blocks))}</p>` : ''}
        <p><b data-rstate>${esc(t({ todo: T.rTodo, taken: T.rTaken, redelivered: T.rDone }[st]))}</b>${Object.hasOwn(ui.dlocal, r.id) ? ` <small class="f-warn" data-unsent>${esc(t(ui.dwhy === 'unknown' ? T.dUnknown : T.unsent))}</small>` : ''}</p>
        <div class="f-rm-bar" role="group" aria-label="${esc(t(T.rGestures))}">${gesture(0, T.rTaken, 'take')}${gesture(1, T.rDone, 'done')}</div></li>`;
    };
    const ask = (line, values) => `<p data-ask><b>${esc(t(line, values))}</b></p>`;
    // ---- SOG-0829 : chercher dans « À trancher » et « Lecteurs à corriger » (le champ de « Mes signalements », frame/lib/search_words.js) ; le texte tapé est celui de l'écran : ni gardé, ni envoyé, ni dans l'adresse
    /** Ce que la ligne MONTRE et qu'un geste ne change pas (jamais l'état ni la réponse) : l'identifiant et l'application d'un point, la question, son contexte, ses réponses proposées ; le fichier, la remarque, « Attendu » et « Bloque »
     *  d'un lecteur. Le numéro d'une remarque n'est pas montré : il ne la trouve que tapé en entier (le troisième argument de findIn). */
    const seenOf = {
      decisions: q => [q.fiche || q.id, q.fiche ? q.id : '', q.app ? appName(q.app) : '', q.question, q.context, ...q.options].join(
        ' '),
      readers: r => [r.file, r.question, r.closes && t(T.rClosedBy).replace('{x}', () => r.closes), r.blocks && t(T.rBlocks).replace(
        '{x}', () => r.blocks)].filter(Boolean).join(' ')
    };
    /** Les lignes d'un onglet qui répondent à la recherche tapée (l'ordre et la liste de l'onglet ne changent pas). */
    const found = (kind, list) => ui.rq.trim() ? list.filter(x => SW.findIn(ui.rq, seenOf[kind](x), kind === 'readers' ? x.id : '')) :
      list;
    /** La ligne d'état : combien de lignes sur combien, ou que rien ne contient les mots tapés ; vide sans recherche. */
    const foundLine = (kind, shown, total) => !ui.rq.trim() ? '' : t(shown ? FIND[kind][shown === 1 ? 'one' : 'many'] : FIND[kind][
      total === 1 ? 'noneOne' : 'none'
    ], {
      n: shown || total,
      of: total,
      q: text(ui.rq, 60)
    });
    const findBar = (kind, total, shown) => `${SW.searchField({ attr: 'data-find', label: t(FIND[kind].label), value: ui.rq })}<p class="f-muted f-rc-found" data-found role="status">${esc(foundLine(kind, shown, total))}</p>`;
    const sortedQuestions = () => [...questions].sort((a, b) => (answerNow(a) ? 1 : 0) - (answerNow(b) ? 1 : 0) || (b.since || '')
      .localeCompare(a
        .since || '') || a.id.localeCompare(b.id));
    const ignoredLine = () => ui.dignored ? `<p class="f-muted" data-dignored>${esc(t(T.dIgnored, { n: ui.dignored }))}</p>` : '';
    const readersPanel = () => `${keptBanner(readers)}${ignoredLine()}${ask(T.askReaders, { a: t(T.rTaken), b: t(T.rDone) })}<p class="f-muted" data-how>${esc(t(T.rHow))}</p>${findBar('readers', readers.length, found('readers', readers).length)}<ul class="f-rc-list" data-readers>${found('readers', readers).map(readerItem).join('')}</ul>`;
    const decisionsPanel = () => {
      const sorted = sortedQuestions(),
        shown = found('decisions', sorted);
      return `${keptBanner(questions)}${ignoredLine()}${ask(T.askDecide)}<p class="f-muted" data-dintro>${esc(t(T.dIntro))}${waitingN() ? ` <span data-waiting>${esc(t(waitingN() === 1 ? T.dWaiting1 : T.dWaiting, { n: waitingN() }))}</span>` : ''}</p>${sorted.length ? `${findBar('decisions', sorted.length, shown.length)}<ul class="f-rc-list" data-decisions>${shown.map(decisionItem).join('')}</ul>` : `<p class="f-muted" data-nothing>${esc(t(T.dNone))}</p>`}`;
    };
    /** Une frappe dans le champ : seules la liste et la ligne d'état se redessinent (le champ, son focus et son curseur ne bougent pas) ; une écriture seulement si la valeur change. */
    const paintFind = () => {
      const kind = tabNow(),
        list = kind === 'readers' ? readers : kind === 'decisions' ? sortedQuestions() : null,
        ul = list && view.querySelector(kind === 'readers' ? '[data-readers]' : '[data-decisions]'),
        line = view.querySelector('[data-found]');
      if (!ul || !line) return;
      const shown = found(kind, list),
        msg = foundLine(kind, shown.length, list.length);
      if ([...ul.children].map(li => li.dataset.q).join() !== shown.map(x => x.id).join()) {
        ul.innerHTML = shown.map(kind === 'readers' ? readerItem : decisionItem).join('');
        fitAll(ul);
      }
      if (line.textContent !== msg) line.textContent = msg;
    };
    const draw = focus => {
      // un redessin (réponse du lanceur, retour du lanceur…) ne coupe pas la frappe : le champ où l'on écrit reprend le focus et la position du curseur (SOG-0241)
      const ae = document.activeElement,
        typing = ae && view.contains(ae) && (ae.tagName === 'TEXTAREA' || ae.matches('input[data-find]')) ? {
          sel: ae.hasAttribute('data-find') ? 'data-find' : ae.hasAttribute('data-dtext') ? 'data-dtext' : ae.hasAttribute(
            'data-comment') ? 'data-comment' : ae.hasAttribute(
            'data-step-comment') ? 'data-step-comment' : '',
          id: ae.getAttribute('data-find') ?? ae.getAttribute('data-dtext') ?? ae.getAttribute('data-comment') ?? ae.getAttribute(
            'data-step-comment'),
          from: ae.selectionStart,
          to: ae.selectionEnd
        } : null;
      const mine = shownTests();
      const by = Object.fromEntries(SECTIONS.map(k => [k, mine.filter(x => sectionOf(x) === k)]));
      const n = k => by[k].length,
        verdictN = v => mine.filter(x => !known(x) && verdictOf(x)?.verdict === v).length;
      // les chemins d'abord, puis « À voir en premier » (les essais majeurs qu'aucun chemin ne couvre), puis les autres essais ; un essai couvert est sous son chemin, jamais deux fois
      const withPaths = usePaths();
      const majors = withPaths ? mine.filter(x => P.majors.includes(x.id) && !cover.has(x.id) && !known(x) && ['today', 'older']
        .includes(sectionOf(x))) : [];
      const shown = Object.fromEntries(SECTIONS.map(k => [k, withPaths ? by[k].filter(x => !cover.has(x.id) && !majors.includes(x)) :
        by[k]
      ]));
      const pathsPart = !withPaths ? '' : `${P.paths.length ? `<section class="f-rc-paths" data-paths><h2>${esc(t(T.pathsTitle))}</h2>${P.preamble ? `<p class="f-muted" lang="fr" data-preamble>${esc(P.preamble)}</p>` : ''}${P.paths.map(pathHtml).join('')}</section>` : ''}${majors.length || SECTIONS.some(k => shown[k].length) ? `<h2 class="f-rc-rest" data-rest>${esc(t(T.restTitle))}</h2>` : ''}${majors.length ? `<section class="f-rc-sec" data-majors><h3>${esc(t(T.majorsTitle))} <span class="f-muted" data-count>(${majors.length})</span></h3><ul class="f-rc-list">${majors.map(x => item(x)).join('')}</ul></section>` : ''}`;
      const noTestPart = withPaths && P.noTest.length ? `<details class="f-rc-sec f-rc-covered" data-covered="notest"${ui.copen.notest ? ' open' : ''}><summary><b>${esc(t(T.noTestTitle))} <span class="f-muted" data-count>(${P.noTest.length})</span></b></summary><ul class="f-rc-list">${P.noTest.map(n => `<li class="f-rc-item" data-id="${esc(n.id)}" data-state="notest"><p><span class="f-rm-id">${esc(n.id)}</span> <b>${esc(t(row(n.title)))}</b></p><p class="f-muted" lang="fr">${esc(n.reason)}</p></li>`).join('')}</ul></details>` : '';
      const shownTab = tabNow(),
        tabLabel = k => k === 'tests' ? t(T.tabTests) : k === 'decisions' ? t(T.tabDecide, {
          n: undecided()
        }) : t(T.tabReaders, {
          n: readers.filter(r => readerState(r) !== 'redelivered').length
        });
      const tabs = answered() ? `<div class="f-rm-bar" role="tablist" data-tabs>${TABS.filter(k => k === 'tests' || (k === 'decisions' ? questions : readers).length).map(k => `<button type="button" class="f-rm-btn" data-tab="${k}" aria-pressed="${shownTab === k}">${esc(tabLabel(k))}</button>`).join('')}</div>` : '';
      view.innerHTML = `<div class="f-docbar"><h1>${esc(t(T.title))}</h1>${reportBtn(t)}</div>${planN ? `<p class="f-muted" data-plan><a href="#roadmap">${esc(t(T.plan, planN))}</a></p>` : ''}${tabs}${ui.noOrg ? `<p class="f-muted" data-noorg role="status">${esc(t(T.noOrg))}</p>` : ''}${shownTab === 'tests' && ui.ignored ? `<p class="f-muted" data-ignored>${esc(t(T.ignored, { n: ui.ignored }))}</p>` : ''}${shownTab === 'decisions' ? decisionsPanel() : shownTab === 'readers' ? readersPanel() : `        ${ask(T.askTests)}<p class="f-muted">${esc(t(T.intro))}</p>
        <p data-summary>${esc([sumPart(t, 'todo', n('today') + n('older')), sumPart(t, 'ok', verdictN('ok') + verdictN('reserve')) + (verdictN('reserve') ? ` (${t(T.withReserves, { r: verdictN('reserve') })})` : ''), sumPart(t, 'ko', verdictN('ko')), ...(verdictN('abandon') ? [sumPart(t, 'drop', verdictN('abandon'))] : []), sumPart(t, 'known', n('known'))].join(' · '))}</p>
        <div class="f-rm-bar" data-apps>${[''].concat(apps).map(a => `<button type="button" class="f-rm-btn" data-app="${esc(a)}" aria-pressed="${ui.app === a}">${esc(a ? appName(a) : t(T.all))}</button>`).join('')}</div>
        ${pathsPart}${mine.length ? SECTIONS.map(k => sectionHtml(k, shown[k])).join('') : !pathsPart ? `<p class="f-muted" data-nothing>${esc(t(T.nothing))}</p>` : ''}${noTestPart}`}`;
      fitAll(view);
      if (focus) view.querySelector(focus)?.focus();
      else if (typing?.sel) {
        const ta = view.querySelector(`:is(textarea, input)[${typing.sel}="${CSS.escape(typing.id)}"]`);
        if (ta) {
          ta.focus();
          ta.setSelectionRange(typing.from, typing.to);
        }
      }
    };

    // ---- les verdicts : écrits par le lanceur (recette/verdict), sinon gardés sur l'appareil, « non envoyé »
    const launcher = () => {
      try {
        return c.launcher?.() || null;
      } catch {
        return null;
      }
    };
    // SOG-0497 : le lanceur ne fait tourner qu'UN travail qui écrit à la fois (tools/regen_jobs.py) et recette/verdict, recette/decision en sont : lancés ensemble (les deux lectures de
    // l'ouverture), le second était refusé « occupé » (409) et l'écran retombait sur la liste générée — les réponses et les verdicts du jour « revenaient » après un rafraîchissement.
    // Les travaux de cet écran passent donc l'un après l'autre ; un refus « occupé » ou un lanceur muet se retente plus tard (heal).
    let jobs = Promise.resolve();
    const job = (verb, args) => {
      const L = launcher();
      if (!L) return Promise.resolve(null);
      const p = jobs.then(() => L.job('regen/job', {
        set: 'recette',
        verb,
        args,
        why: 'other' // SOG-0916 b (c) : pourquoi ce travail part (la liste des travaux du lanceur le dit)
      })).catch(() => null);
      jobs = p.then(() => {}, () => {});
      return p;
    };
    /** La raison d'un travail refusé : busy (un autre travail tient la place), offline (le lanceur ne répond pas), unknown (verbe inconnu d'un lanceur plus ancien), failed (le reste). */
    const whyOf = r => r?.offline || !r ? 'offline' : r.status === 409 ? 'busy' : r.status === 400 && /unknown operation/.test(String(r
      .message || '')) ? 'unknown' : 'failed';
    /** Appel du verbe recette/verdict du lanceur : son résultat, ou null (pas de lanceur, lanceur sans ce verbe, travail en échec ; la raison dans ui.why). */
    const callRec = async args => {
      if (!launcher()) return null;
      const r = await job('verdict', args);
      ui.why = r?.ok ? r.result?.ok === false ? String(r.result.reason || 'failed').slice(0, 40) : '' : whyOf(r);
      if (ui.why === 'no-organisation') ui.noOrg = true;
      return r?.ok && r.result && typeof r.result === 'object' ? r.result : null;
    };
    let sending = Promise.resolve(); // les envois se suivent : jamais deux à la fois
    let pulling = Promise.resolve();
    /** Les verdicts du fichier avec ceux de l'appareil (un retrait : `null`) ; vrai si le lanceur les a écrits (les « non envoyé » disparaissent), faux sinon (avec la raison dite). */
    // un envoi en échec ne laisse jamais la chaîne rejetée : les suivants partent
    const send = quiet => sending = sending.catch(() => {}).then(async () => {
      await pulling; // ce que le fichier porte déjà est lu avant d'écrire
      if (!launcher()) return sendRepo(
        quiet); // SOG-0357 : sans lanceur, le verdict part dans le dépôt des données, dans le fichier du trigramme de l'appareil
      if (!ui
        .fileRead
      ) { // la lecture a échoué (lanceur occupé, redémarré) : on la refait ; jamais d'envoi sans avoir lu (le lanceur fusionne, mais un lanceur plus ancien remplace)
        const g = await callRec({
          action: 'get'
        });
        if (g?.ok) {
          ui.file = cleanMap(g.items);
          ui.fileRead = true;
        }
      }
      if (!ui.fileRead && ui.why === 'no-organisation') return sendRepo(
        quiet); // lot (B) : un lanceur sans dossier organisation/, le dépôt des données
      if (!ui.fileRead) return notSent(quiet, null);
      const fold = foldRec();
      if (!Object.keys(ui.local).length && !Object.keys(fold).length) return true; // rien à porter : pas d'écriture sans geste
      const mine = {
          ...ui.local
        },
        all = {
          ...ui.file,
          ...fold
        },
        drop = [];
      for (const [k, v] of Object.entries(mine)) {
        if (v) all[k] = v;
        else {
          delete all[k];
          drop.push(k); // une entrée ne sort du fichier que reprise par l'utilisateur
        }
      }
      const items = Object.fromEntries(Object.entries(all).slice(0, MAX_ITEMS)),
        extra = drop.length ? {
          drop
        } : {};
      let r = await callRec({
        action: 'set',
        items,
        ...extra
      });
      // SOG-0847 : un lanceur démarré avant la provenance refuse le champ `from` (bad-items) : le même envoi repart sans lui
      if (r?.reason === 'bad-items' && Object.values(items).some(v => v?.from)) r = await callRec({
        action: 'set',
        items: noFrom(items),
        ...extra
      });
      if (r?.ok) {
        ui.file = cleanMap(all);
        ui.fileRead = true;
        for (const k of Object.keys(mine)) {
          if (!Object.hasOwn(ui.local, k) || JSON.stringify(ui.local[k]) === JSON.stringify(mine[k])) delete ui.local[k];
          if (!Object.hasOwn(ui.local, k)) ui.unsent.delete(k);
        }
        await saveStore(c, {
          pending: ui.local,
          unsent: [...ui.unsent]
        });
        return true;
      }
      return notSent(quiet, r);
    });
    const LATE = {}; // une lecture du dépôt qui n'a pas répondu à temps
    /** Le fichier du dépôt pour cet appareil : `pilot/<trigramme>/recette/verdicts.json`, ou '' sans trigramme. */
    const repoPath = () => R.pathOf(c.trigram?.() || '');
    /** Relit le fichier du dépôt (entrée non fiable : aux règles, borné) ; les verdicts qu'il porte sont ceux de tout appareil de ce trigramme. */
    const readRepo = async () => {
      const path = repoPath();
      if (!path || !c.recData?.read) return false;
      try {
        const r = await bounded(c.recData.read(path, {
          wait: true
        }), 4000, LATE);
        if (r === LATE)
          return false; // lot (B) : avant, 4 s sans réponse valaient un fichier vide, et l'envoi suivant effaçait les verdicts des autres appareils
        const doc = R.readDoc(r?.value ?? r?.text ?? null),
          ids = new Set(tests.map(x => x.id));
        ui.repoAll = doc.items;
        ui.repo = Object.fromEntries(Object.entries(doc.items).filter(([k, v]) => ids.has(k) && !ahead(v)));
        ui.ignored = Object.keys(doc.items).length - Object.keys(ui.repo).length;
        ui.repoRead = true;
        return true;
      } catch {
        return false;
      }
    };
    /** Sans lanceur : les verdicts du dépôt avec ceux de l'appareil (un retrait : `null`), écrits dans le fichier du trigramme, envoyés tout de suite (sendNow, borné à cette écriture) ; vrai si partis. */
    const sendRepo = async quiet => {
      const fail = () => {
        ui.why = 'repo';
        if (!quiet) c.notify?.(t(T.noRepo), 'warn');
        return false;
      };
      const path = repoPath();
      if (!path || !c.recData?.put || !await readRepo()) return fail(); // jamais écrit sans l'avoir lu
      if (!Object.keys(ui.local).length) return true;
      const mine = {
          ...ui.local
        },
        all = {
          ...ui.repoAll
        };
      for (const [k, v] of Object.entries(mine)) {
        if (v) all[k] = v;
        else delete all[k];
      }
      const doc = R.docOf(all, now());
      if (!doc) return fail();
      try {
        await c.recData.put(path, doc, {
          force: true
        });
        const r = await c.recData.sendNow?.([path]);
        if (r && r.ok === false) throw new Error(r.error || 'send');
      } catch {
        return fail();
      }
      ui.why = '';
      await readRepo(); // ce qui vient d'être écrit, relu aux règles (les ignorés recomptés)
      for (const k of Object.keys(mine)) {
        if (!Object.hasOwn(ui.local, k) || JSON.stringify(ui.local[k]) === JSON.stringify(mine[k])) delete ui.local[k];
        if (!Object.hasOwn(ui.local, k)) ui.unsent.delete(k);
      }
      await saveStore(c, {
        pending: ui.local,
        unsent: [...ui.unsent]
      });
      return true;
    };
    /** Lot (B) : les verdicts du fichier du dépôt de CE trigramme plus récents que ceux du fichier du lanceur (ou absents de lui), pour un test de cette liste : ce que le poste qui a organisation/ y verse. */
    const foldRec = () => {
      const out = {};
      if (!ui.repoRead || !ui.fileRead) return out;
      const ids = new Set(tests.map(x => x.id));
      for (const [k, v] of Object.entries(ui.repo)) {
        if (!ids.has(k)) continue;
        const f = Object.hasOwn(ui.file, k) ? ui.file[k] : null;
        if (R.latest(f, v) === v && !same(f, v)) out[k] = {
          ...v,
          from: 'repo'
        }; // SOG-0847 : la provenance entre dans organisation/
      }
      return out;
    };
    /** Ce qu'on dit d'un verdict que le lanceur n'a pas écrit (SOG-0497 : jamais rien). */
    const whyText = () => t(!launcher() || ui.why === 'repo' ? T.noRepo : ui.why === 'no-organisation' ? T.noOrg : ui.why === 'busy' ? T
      .busy : ui.why ===
      'offline' ? T.down : T.noWrite);
    const notSent = (quiet, r) => {
      if (r?.reason) ui.why = String(r.reason);
      if (!quiet && launcher()) c.notify?.(whyText(), 'warn');
      heal();
      return false;
    };
    const pullRec = async () => {
      const r = await callRec({
        action: 'get'
      });
      if (!r?.ok) return heal();
      ui.file = cleanMap(r.items);
      ui.fileRead = true;
      setLastDay();
      draw();
    };
    // ---- SOG-0497 : ce qui n'a pas pu être lu ou écrit (le lanceur occupé ou muet) se retente de lui-même, toutes les HEAL_MS, HEAL_MAX fois au plus tant que l'écran est là ; le retour
    // du lanceur (frame-launcher up) relance aussi tout, verdicts et réponses
    const HEAL_MS = 4000,
      HEAL_MAX = 30;
    let healT = 0,
      healN = 0;
    const transient = w => w === 'busy' || w === 'offline';
    const owed = () => !ui.fileRead || (answered() && !ui.dfileRead) || Object.keys(ui.local).length || Object.keys(ui.dlocal)
      .length;

    function heal() {
      if (healT || healN >= HEAL_MAX || !view.isConnected || !launcher() || !(transient(ui.why) || transient(ui.dwhy)) || !owed())
        return;
      healT = setTimeout(() => {
        healT = 0;
        healN++;
        if (view.isConnected) resync();
      }, HEAL_MS);
    }
    /** Relit ce qui n'a pas été lu, puis envoie ce que l'appareil garde (verdicts et réponses). */
    async function resync() {
      if (!launcher()) return;
      if (!ui.fileRead) await (pulling = pulling.then(pullRec));
      if (answered() && !ui.dfileRead) await syncDec();
      else if (Object.keys(ui.dlocal).length && await sendDec(true)) draw();
      if (Object.keys(ui.local).length && await send(true)) draw();
    }
    pulling = pullRec();
    // le fichier du dépôt est lu à l'ouverture, et à chaque fois qu'il change (un autre appareil de ce trigramme y a écrit)
    const repoLoad = async () => {
      if (await readRepo()) {
        setLastDay();
        draw();
      }
    };
    pulling = pulling.then(repoLoad);
    /** Lot (B) : le fichier des réponses du dépôt a changé (un autre appareil de ce trigramme y a écrit) : relu, montré, et versé par le poste qui a le lanceur. */
    const drepoLoad = async () => {
      if (!answered() || !await readRepoDec()) return;
      draw();
      if (launcher() && Object.keys(foldOf()).length && await sendDec(true)) draw();
    };
    try {
      const dir = repoPath().replace(/verdicts\.json$/, '');
      if (dir && c.recData?.watch) {
        const off = c.recData.watch(dir, () => view.isConnected ? (repoLoad().then(foldNow), drepoLoad()) : off?.());
      }
    } catch {
      /* sans observation : la lecture de l'ouverture suffit */
    }
    /** Lot (B) : le poste qui a le lanceur et organisation/ verse sans geste les verdicts plus récents du dépôt de son trigramme. */
    const foldNow = () => launcher() && Object.keys(foldRec()).length ? send(true).then(ok => ok && draw()) : null;
    pulling.then(() => Object.keys(ui.local).length || Object.keys(foldRec()).length ? send(true).then(ok => ok && draw()) : null);
    /** Garde le verdict d'un test (`null` : le retirer) : sur l'appareil d'abord, puis on tente l'envoi. */
    /** Le verdict qui était là (ou la fiche remise à tester), avant un geste : de quoi « Annuler ». */
    const snapshot = id => {
      const x = tests.find(y => y.id === id);
      const e = x ? rawEntry(x) : null;
      return e ? JSON.parse(JSON.stringify(e)) : null;
    };
    /** L'historique qu'un geste conserve : celui d'avant, plus le verdict qu'il remplace (jamais en double), vingt au plus. */
    const keepHistory = old => {
      const hist = [...(old?.history || [])];
      if (old?.verdict) {
        const prior = histItem(old);
        if (prior && !hist.some(h => JSON.stringify(h) === JSON.stringify(prior))) hist.push(prior);
      }
      return hist.slice(-HIST_MAX);
    };
    /** Un geste de verdict : gardé avec son historique, puis la note NOMME la fiche et offre « Annuler » (l'état d'avant, le texte remis dans le champ). kind : ok | reserve | ko | redo. */
    const gesture = async (id, kind, e, typed) => {
      const before = snapshot(id),
        hist = keepHistory(before),
        x = tests.find(y => y.id === id);
      const sent = await commit(id, e === null ? {
        history: hist,
        at: now()
      } : {
        ...e,
        ...(hist.length ? {
          history: hist
        } : {})
      });
      const title = x ? short(String(t(row(x.title))), 70) : '',
        note = t(T.noted[kind], {
          id,
          title
        });
      // SOG-0497 : une seule note par geste ; si rien n'est enregistré, elle le dit (alerte) avec la raison, au lieu d'un « validée » trompeur
      c.notify?.(sent ? note : t(T.unrecorded, {
        note,
        why: whyText()
      }), kind === 'ko' || !sent ? 'warn' : 'ok', {
        key: 'recette-undo',
        ms: 15000, // l'occasion d'annuler dure quinze secondes, puis la note s'efface (sur un téléphone elle recouvre le bas de l'écran)
        action: {
          label: t(T.undo),
          run: async () => {
            ui.local[id] = before; // l'état d'avant (null : la fiche n'avait aucune entrée)
            ui.unsent.add(id);
            if (typed) ui.draft[id] = typed;
            await saveStore(c, {
              pending: ui.local,
              unsent: [...ui.unsent]
            });
            draw(typed ? `[data-comment="${CSS.escape(id)}"]` : '');
            if (await send(false)) draw();
          }
        }
      });
    };
    const commit = async (id, e) => {
      ui.local[id] = e;
      ui.unsent.add(id);
      delete ui.draft[id];
      ui.need = '';
      await saveStore(c, {
        pending: ui.local,
        unsent: [...ui.unsent]
      });
      draw();
      const ok = await send(true); // la note du geste dit le résultat (une seule note)
      draw();
      return ok;
    };
    // ---- les réponses : écrites par le lanceur (recette/decision), sinon gardées sur l'appareil, « non envoyé » (comme les verdicts)
    const callDec = async args => {
      const L = launcher();
      if (!L) {
        ui.dwhy = 'none'; // pas de lanceur sur cet appareil (le téléphone) : rien ne part, la note le dit
        return null;
      }
      const r = await job('decision', args);
      // la raison du lanceur (no-organisation, bad-items, …) est gardée comme pour les verdicts : avant, un travail fini sur un refus laissait dwhy vide, et la page ne disait pas pourquoi
      ui.dwhy = r?.ok ? r.result?.ok === false ? String(r.result.reason || 'failed').slice(0, 40) : '' : whyOf(r);
      if (ui.dwhy === 'no-organisation') ui.noOrg = true;
      if (!r?.ok) heal();
      return r?.ok && r.result && typeof r.result === 'object' ? r.result : null;
    };
    let dsending = Promise.resolve();
    let dpulling = Promise.resolve();
    /** La note d'une réponse qui ne s'est pas écrite (jamais un refus muet, avec ou sans lanceur) ; `quiet` : la relance sans geste, qui ne dit rien. */
    const decNote = (quiet, r) => {
      if (quiet) return;
      c.notify?.(t({
        repo: T.dNoRepo,
        unknown: T.dUnknown,
        thrown: T.dRetry
      } [ui.dwhy] || T.dNoWrite), 'warn');
    };
    // ---- lot (B) (l'ergonome, 8 déc. 2026 : « même voie, mêmes gardes, mêmes phrases que les verdicts ») : les réponses par le dépôt des données. Un appareil sans lanceur, ou un poste dont le lanceur n'a pas
    // de dossier organisation/ (tout autre poste que celui des sessions), écrit ses réponses dans pilot/<trigramme>/recette/decisions.json ; le poste qui a le lanceur et le dossier lit le fichier de SON trigramme
    // (jamais un autre dossier pilot/) et en verse les réponses plus récentes que les siennes dans organisation/DECISIONS_REPONSES.json.
    const drepoPath = () => R.dpathOf(c.trigram?.() || '');
    const knownIds = () => new Set([...questions.map(q => q.id), ...readers.map(r => r.id)]);
    /** Relit le fichier des réponses du dépôt de ce trigramme (entrée non fiable : aux règles, bornée) ; faux s'il n'a pas répondu (rien n'est alors écrit). */
    const readRepoDec = async () => {
      const path = drepoPath();
      if (!path || !c.recData?.read) return false;
      try {
        const r = await bounded(c.recData.read(path, {
          wait: true
        }), 4000, LATE);
        if (r === LATE) return false;
        const all = R.readAnswers(r?.value ?? r?.text ?? null).items,
          ids = knownIds(),
          mine = {};
        let ignored = 0;
        for (const k of Object.keys(all)) {
          if (ids.has(k) && !ahead(all[k])) mine[k] = all[k];
          else ignored++;
        }
        ui.drepoAll = all;
        ui.drepo = mine;
        ui.dignored = ignored;
        ui.drepoRead = true;
        return true;
      } catch {
        return false;
      }
    };
    /** Les réponses du dépôt plus récentes que celles du fichier du lanceur (ou absentes de lui) : ce que ce poste y verse. */
    const foldOf = () => {
      const out = {};
      if (!ui.drepoRead || !ui.dfileRead) return out;
      for (const [k, v] of Object.entries(ui.drepo)) {
        const f = Object.hasOwn(ui.dfile, k) ? ui.dfile[k] : null;
        if (R.latest(f, v) === v && !same(f, v)) out[k] = {
          ...v,
          from: 'repo'
        }; // SOG-0847 : la provenance entre dans organisation/
      }
      return out;
    };
    /** Les réponses de l'appareil versées dans le fichier du dépôt (lu d'abord : jamais écrit sans l'avoir lu), envoyées tout de suite (sendNow) ; vrai si parties. Rien n'est retiré de l'appareil avant. */
    const sendDecRepo = async quiet => {
      const fail = () => {
        ui.dwhy = 'repo';
        decNote(quiet);
        draw();
        return false;
      };
      const path = drepoPath();
      if (!path || !c.recData?.put || !await readRepoDec()) return fail();
      if (!Object.keys(ui.dlocal).length) return true;
      const mine = {
          ...ui.dlocal
        },
        all = {
          ...ui.drepoAll
        };
      for (const [k, v] of Object.entries(mine)) {
        if (v) all[k] = v;
        else delete all[k];
      }
      const doc = R.answersDocOf(all, now());
      if (!doc) return fail();
      try {
        await c.recData.put(path, doc, {
          force: true
        });
        const r = await c.recData.sendNow?.([path]);
        if (r && r.ok === false) throw new Error(r.error || 'send');
      } catch {
        return fail();
      }
      ui.dwhy = '';
      await readRepoDec(); // ce qui vient d'être écrit, relu aux règles (les ignorées recomptées)
      for (const k of Object.keys(mine)) {
        if (!Object.hasOwn(ui.dlocal, k) || JSON.stringify(ui.dlocal[k]) === JSON.stringify(mine[k])) delete ui.dlocal[k];
        if (!Object.hasOwn(ui.dlocal, k)) ui.dunsent.delete(k);
      }
      await saveStore(c, {
        dpending: ui.dlocal,
        dunsent: [...ui.dunsent]
      });
      return true;
    };
    // la chaîne des envois ne reste jamais rejetée (avant : une seule exception taisait tous les envois suivants jusqu'au rechargement) ; une exception de l'envoi est dite
    const sendDec = quiet => dsending = dsending.catch(() => {}).then(() => sendDecNow(quiet)).catch(() => {
      ui.dwhy = 'thrown';
      decNote(quiet);
      return false;
    });
    const sendDecNow = async quiet => {
      await dpulling.catch(() => {}); // ce que le fichier porte déjà est lu avant d'écrire
      if (!launcher()) return sendDecRepo(quiet); // lot (B) : sans lanceur, le dépôt des données
      if (!ui
        .dfileRead
      ) { // la lecture a échoué (lanceur occupé, redémarré, ou aucune question ouverte) : on la refait ; jamais d'envoi sans avoir lu — SOG-0241 : 14 réponses du matin perdues
        const g = await callDec({
          action: 'get'
        });
        if (g?.ok) {
          ui.dfile = answerMap(g.items);
          ui.dfileRead = true;
        }
      }
      if (!ui.dfileRead && ui.dwhy === 'no-organisation') return sendDecRepo(
        quiet); // lot (B) : un lanceur sans dossier organisation/, le dépôt des données
      if (!ui.dfileRead) {
        draw();
        decNote(quiet);
        return false;
      }
      const fold = foldOf();
      // un envoi en file derrière un autre qui a déjà tout porté n'a plus rien à dire : réécrire le fichier à l'identique serait une écriture sans geste
      if (!Object.keys(ui.dlocal).length && !Object.keys(fold).length) return true;
      const mine = {
          ...ui.dlocal
        },
        all = {
          ...ui.dfile,
          ...fold
        },
        drop = [];
      for (const [k, v] of Object.entries(mine)) {
        if (v) all[k] = v;
        else {
          delete all[k];
          drop.push(k);
        }
      }
      const items = Object.fromEntries(Object.entries(all).slice(0, MAX_ITEMS)),
        extra = drop.length ? {
          drop
        } : {};
      let r = await callDec({
        action: 'set',
        items,
        ...extra
      });
      // SOG-0847 : un lanceur démarré avant la provenance refuse le champ `from` (bad-items) : le même envoi repart sans lui
      if (r?.reason === 'bad-items' && Object.values(items).some(v => v?.from)) r = await callDec({
        action: 'set',
        items: noFrom(items),
        ...extra
      });
      if (r?.ok) {
        ui.dfile = answerMap(all);
        ui.dfileRead = true;
        for (const k of Object.keys(mine)) {
          if (!Object.hasOwn(ui.dlocal, k) || JSON.stringify(ui.dlocal[k]) === JSON.stringify(mine[k])) delete ui.dlocal[k];
          if (!Object.hasOwn(ui.dlocal, k)) ui.dunsent.delete(k);
        }
        await saveStore(c, {
          dpending: ui.dlocal,
          dunsent: [...ui.dunsent]
        });
        return true;
      }
      decNote(quiet, r);
      draw(); // la raison se dit sur les cartes et en tête de l'onglet
      return false;
    };
    /** Lit les réponses du fichier du lanceur, puis envoie celles que cet appareil garde : à l'ouverture, et au retour du lanceur (le verbe peut être connu depuis un redémarrage). */
    const syncDec = () => {
      dpulling = !answered() ? Promise.resolve() : (async () => { // ni question ni remarque : le lanceur n'est pas interrogé
        if (await readRepoDec()) draw(); // lot (B) : le fichier du dépôt de ce trigramme
        const r = await callDec({
          action: 'get'
        });
        if (!r?.ok) return;
        ui.dfile = answerMap(r.items);
        ui.dfileRead = true;
        draw();
      })();
      return dpulling.then(() => Object.keys(ui.dlocal).length || Object.keys(foldOf()).length ? sendDec(true).then(ok => ok &&
        draw()) : null);
    };
    syncDec();
    const onLauncher = e => {
      if (!view.isConnected) return window.removeEventListener('frame-launcher', onLauncher);
      if (e.detail?.state !== 'up') return;
      // le lanceur revient : les verdicts aussi repartent (SOG-0497 ; avant, seules les réponses), et les relances reprennent leur compte
      healN = 0;
      resync();
    };
    window.addEventListener('frame-launcher', onLauncher);
    /** Garde la réponse d'une question (`null` : la retirer) : sur l'appareil d'abord, puis on tente l'envoi. */
    const commitDec = async (id, a) => {
      ui.dlocal[id] = a;
      ui.dunsent.add(id);
      delete ui.ddraft[id];
      ui.dedit.delete(id);
      ui.dneed = '';
      await saveStore(c, {
        dpending: ui.dlocal,
        dunsent: [...ui.dunsent]
      });
      draw();
      if (await sendDec(false)) draw();
    };
    /** Copie l'identifiant d'une carte et le dit (SOG-0468 (1)) : copyAndTell de frame/lib/clipboard.js (presse-papiers, puis execCommand, puis l'identifiant montré
     *  sélectionné sous la ligne near) ; la copie n'avait pas de repli et se taisait quand elle échouait. */
    const copyId = async (text, near) => {
      const say = {
        ok: t(T.dCopied),
        manual: t(T.dCopyManual),
        near
      };
      try {
        await (await import(new URL('frame/lib/clipboard.js', c.root).href)).copyAndTell(c, text, say);
      } catch {
        // la bibliothèque n'a pas pu être chargée (hors ligne, pas encore gardée) : le presse-papiers seul, et le dire
        let ok = false;
        try {
          await navigator.clipboard.writeText(text);
          ok = true;
        } catch {
          ok = false;
        }
        if (!ok && near) { // montré sélectionné sous la ligne, comme la bibliothèque
          const f = near.nextElementSibling?.matches?.('input.sog-copybox') ? near.nextElementSibling : near.insertAdjacentElement(
            'afterend', Object.assign(document
              .createElement('input'), {
                className: 'sog-copybox',
                readOnly: true
              }));
          f.value = text;
          f.hidden = false;
          f.select();
        }
        c.notify?.(ok ? say.ok : say.manual, ok ? 'ok' : 'warn');
      }
    };
    const now = () => new Date().toISOString().replace(/\.\d{3}Z$/, 'Z');
    view.onclick = e => {
      const b = e.target.closest?.('button');
      // un toucher ailleurs (une réponse cochée, un champ) clôt la rafale du geste (SOG-0497)
      if (!b || !view.contains(b)) return void(ui.lastGesture = '');
      if (b.dataset.tab) {
        ui.tab = TABS.includes(b.dataset.tab) ? b.dataset.tab : 'tests';
        ui.rq = ''; // rien ne survit au changement d'onglet (SOG-0829)
        saveStore(c, {
          tab: ui.tab
        });
        return draw(`[data-tab="${ui.tab}"]`);
      }
      if (b.dataset.copy) return void copyId(b.dataset.copy, b.closest('p') || b);
      // SOG-0497 (« Je valide SOG-0474. les deux sont validées d'un seul coup ») : un geste redessine la liste, la fiche quitte sa place et la suivante (SOG-0475) remonte SOUS le
      // pointeur ; le second clic d'un double clic tombait sur son « Validé ». Un geste = un verdict : le clic suivant d'une même rafale (detail > 1) qui tombe sur une AUTRE fiche que
      // celle du geste n'en fait pas un second (un second toucher sur le même bouton, après un refus sans commentaire par exemple, reste un geste)
      const target = b.dataset.ok || b.dataset.ko || b.dataset.reserve || b.dataset.redo || b.dataset.abandon || b.dataset.dok || b
        .dataset.rtake || b
        .dataset.rdone;
      if (target && e.detail > 1 && ui.lastGesture && ui.lastGesture !== target) return;
      if (target) ui.lastGesture = '';
      const remark = readers.find(x => x.id === (b.dataset.rtake || b.dataset.rdone));
      if (
        remark
      ) { // « Pris en compte » (choix 0) ou « Relivré » (choix 1) : la réponse d'un point à trancher ; le même état redemandé n'écrit rien ; les mots d'une réponse d'avant sont gardés
        const choice = b.dataset.rdone ? 1 : 0,
          was = answerNow(remark);
        if (was?.choice === choice) return;
        ui.lastGesture = remark.id;
        return commitDec(remark.id, answerOf({
          choice,
          text: was?.text || '',
          at: now()
        }));
      }
      if (b.dataset.dmod && QID.test(b.dataset.dmod)) {
        ui.dedit.add(b.dataset.dmod);
        return draw(`[data-dtext="${CSS.escape(b.dataset.dmod)}"]`);
      }
      if (b.dataset.dok && QID.test(b.dataset.dok)) {
        const id = b.dataset.dok,
          q = questions.find(x => x.id === id),
          dr = ui.ddraft[id] || {},
          choice = Number.isInteger(dr.choice) ? dr.choice : Number(view.querySelector(`input[name="dq-${CSS.escape(id)}"]:checked`)?.value ?? NaN),
          a = answerOf({
            choice: Number.isInteger(choice) && q && choice < q.options.length ? choice : null,
            text: dr.text ?? view.querySelector(`[data-dtext="${CSS.escape(id)}"]`)?.value,
            at: now()
          });
        if (!a) { // ni choix ni texte : on le dit, on garde la place
          ui.dneed = id;
          return draw(`[data-dok="${CSS.escape(id)}"]`);
        }
        ui.lastGesture = id;
        return commitDec(id, a);
      }
      if (b.dataset.sbtn && b.dataset.skey) return void stepGesture(b.dataset.skey, b.dataset.sbtn);
      if (b.dataset.stepCommentOpen && stepAt.has(b.dataset
          .stepCommentOpen)) { // « Ajouter / Modifier le commentaire » : le champ s'ouvre, rempli de ce que le pas garde
        const key = b.dataset.stepCommentOpen;
        ui.sopen[key] = true;
        ui.sdraft[key] ??= ui.steps[key]?.c || '';
        return draw(`[data-step-comment="${CSS.escape(key)}"]`);
      }
      if (b.dataset.stepCommentSave && stepAt.has(b.dataset
          .stepCommentSave
        )) { // « Enregistrer le commentaire » : avec le verdict du pas (celui qu'il a, ou « Mauvais » quand on vient de l'ouvrir)
        const key = b.dataset.stepCommentSave,
          kind = ui.sko === key ? 'ko' : stepState(key);
        return kind ? void stepGesture(key, kind) : void 0;
      }
      if (b.dataset.pathAll) return void pathAll(b.dataset.pathAll);
      if (b.dataset.app !== undefined) {
        ui.app = b.dataset.app;
        return draw(`[data-app="${CSS.escape(ui.app)}"]`);
      }
      if (b.dataset.more) {
        ui.more[b.dataset.more] = !ui.more[b.dataset.more];
        return draw(`[data-more="${CSS.escape(b.dataset.more)}"]`);
      }
      if (b.dataset.redo) return (ui.lastGesture = b.dataset.redo), gesture(b.dataset.redo, verdictOf(tests.find(y => y.id === b
        .dataset.redo) || {})?.verdict === 'abandon' ? 'restore' : 'redo', null, '');
      if (b.dataset.abandon && ID.test(b.dataset.abandon)) return (ui.lastGesture = b.dataset.abandon), gesture(b.dataset.abandon,
        'abandon', {
          verdict: 'abandon',
          at: now()
        }, '');
      const id = b.dataset.ok || b.dataset.ko || b.dataset.reserve;
      if (!id || !ID.test(id)) return;
      const comment = text(ui.draft[id] ?? view.querySelector(`[data-comment="${CSS.escape(id)}"]`)?.value, MAX_COMMENT);
      if ((b.dataset.ko || b.dataset.reserve) && !
        comment) { // un refus ou des réserves sans commentaire : on le dit, on garde la place
        ui.need = id;
        ui.needKind = b.dataset.reserve ? 'reserve' : 'ko';
        return draw(`[data-comment="${CSS.escape(id)}"]`);
      }
      ui.lastGesture = id;
      return gesture(id, b.dataset.ok ? 'ok' : b.dataset.reserve ? 'reserve' : 'ko', {
        verdict: b.dataset.ok ? 'ok' : b.dataset.reserve ? 'reserve' : 'ko',
        ...(comment ? {
          comment
        } : {}),
        at: now()
      }, comment);
    };
    view.onchange = e => {
      const r = e.target.closest?.('input[data-dchoice]');
      if (!r || !QID.test(r.dataset.dchoice)) return;
      ui.ddraft[r.dataset.dchoice] = {
        ...(ui.ddraft[r.dataset.dchoice] || {}),
        choice: Number(r.value)
      };
      if (ui.dneed === r.dataset.dchoice) {
        ui.dneed = '';
        r.closest('li')?.querySelector('[data-need]')?.remove();
      }
    };
    view.oninput = e => {
      const fq = e.target.closest?.('input[data-find]');
      if (fq) {
        ui.rq = fq.value.slice(0, 200);
        return paintFind();
      }
      const dt = e.target.closest?.('textarea[data-dtext]');
      if (dt && QID.test(dt.dataset.dtext)) {
        ui.ddraft[dt.dataset.dtext] = {
          ...(ui.ddraft[dt.dataset.dtext] || {}),
          text: dt.value
        };
        fit(dt);
        count(dt);
        if (ui.dneed === dt.dataset.dtext && dt.value.trim()) {
          ui.dneed = '';
          dt.closest('li')?.querySelector('[data-need]')?.remove();
        }
        return;
      }
      const st = e.target.closest?.('textarea[data-step-comment]');
      if (st && stepAt.has(st.dataset.stepComment)) {
        ui.sdraft[st.dataset.stepComment] = st.value;
        fit(st);
        count(st);
        if (ui.sneed === st.dataset.stepComment && st.value.trim()) {
          ui.sneed = '';
          st.closest('li')?.querySelector('[data-need]')?.remove();
        }
        return;
      }
      const ta = e.target.closest?.('textarea[data-comment]');
      if (!ta || !ID.test(ta.dataset.comment)) return;
      ui.draft[ta.dataset.comment] = ta.value;
      fit(ta);
      count(ta);
      if (ui.need === ta.dataset.comment && ta.value.trim()) {
        ui.need = '';
        ta.closest('li')?.querySelector('[data-need]')?.remove();
      }
    };
    view.addEventListener('toggle', e => {
      const pd = e.target.matches?.('details[data-path]') ? e.target :
        null, // la cible elle-même : un repli couvert est DANS un chemin
        cd = e.target.matches?.('details[data-covered]') ? e.target : null;
      if (pd || cd) { // un chemin (retenu sur l'appareil) ou un repli de ses tests couverts (le temps de l'écran)
        const p = pd && P?.paths.find(q => q.id === pd.dataset.path);
        if (p && pathOpen(p) !== pd.open) {
          ui.popen[p.id] = pd.open;
          saveStore(c, {
            popen: ui.popen
          });
        } else if (cd) ui.copen[cd.dataset.covered] = cd.open;
        if ((pd || cd).open) fitAll(pd || cd);
        return;
      }
      const sec = e.target.closest?.('details[data-section]');
      if (!sec || !SECTIONS.includes(sec.dataset.section) || ui.open[sec.dataset.section] === sec.open) return;
      ui.open[sec.dataset.section] = sec.open;
      if (sec.open) fitAll(sec);
      saveStore(c, {
        open: ui.open
      });
    }, true);
    draw();
  }

  window.SogRecette = {
    screen,
    T
  };
})();
