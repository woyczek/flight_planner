// V3 frame/lib (propriétaire : frame) — une synchronisation qui ne part plus doit se voir (SOG-0911, risque de perte de données). Le lanceur du poste dit ce qui attend
// (GET /__setup/sync-status : ahead = commits à envoyer, changedTotal = modifiés pas encore commités, behind = commits du dépôt distant pas encore repris, last = le dernier passage,
// lastPush = le dernier envoi RÉUSSI, fetchOk) ; jusqu'ici la page n'en lisait que `ask` : « à jour il y a n min » (le lot écrit dans data/) cachait un dépôt distant qui ne recevait plus rien (SOG-0902).
// Code pur et textes, sans stockage ; script classique (window.FrameSyncLate), chargé avant app.js. La couche de données le consulte à chaque lecture de sync-status (FrameData.noteSyncStatus) et dit
// le résultat dans son état (status().late) ; le cadre en tire le signal global (bouton de synchronisation, pastille du ⚙), la carte Réglages › Synchronisation la ligne « Dernier envoi réussi ».
//
// API : of(j, now) → null | { waiting, behind, sendAt, pass, stale, behindStale } d'après la réponse du lanceur (entrée non fiable : nombres bornés, dates ISO seulement) ;
//   form(launcher, exchange, late) → 'direct' (jeton, sans lanceur) | 'exchange' | 'off' (dépôt avec un distant, échange non coché) | 'none' (pas de dépôt) ;
//   line(late, t) → la phrase du signal global (envoi en retard d'abord, puis réception) ; row(late, t) → « Dernier envoi réussi : 02/11/2026 à 14 h 20 · 7 modifications en attente » ;
//   behindLine(late, t) → « 4 modifications reçues d'un autre appareil, pas encore reprises » ; LATE_MS : le seuil, 24 h.
(function() {
  'use strict';
  const LATE_MS = 864e5,
    MAX = 1e6,
    T = {
      // {n} modifications · {d} : le jour (« 02/11/2026 »)
      sendOne: ['1 modification n’est pas partie depuis le {d} : voir Synchronisation.',
        '1 change has not left since {d}: see Synchronisation.',
        '1 Änderung ist seit dem {d} nicht abgegangen: siehe Synchronisation.',
        '1 modificación no ha salido desde el {d}: ver Sincronización.'
      ],
      sendMany: ['{n} modifications ne sont pas parties depuis le {d} : voir Synchronisation.',
        '{n} changes have not left since {d}: see Synchronisation.',
        '{n} Änderungen sind seit dem {d} nicht abgegangen: siehe Synchronisation.',
        '{n} modificaciones no han salido desde el {d}: ver Sincronización.'
      ],
      sendUnknown: ['{n} modifications ne sont pas parties depuis plus de 24 h : voir Synchronisation.',
        '{n} changes have not left for over 24 h: see Synchronisation.',
        '{n} Änderungen sind seit über 24 Std. nicht abgegangen: siehe Synchronisation.',
        '{n} modificaciones no han salido en más de 24 h: ver Sincronización.'
      ],
      recvOne: ['1 modification reçue d’un autre appareil, pas encore reprise : voir Synchronisation.',
        '1 change received from another device, not taken in yet: see Synchronisation.',
        '1 Änderung von einem anderen Gerät empfangen, noch nicht übernommen: siehe Synchronisation.',
        '1 modificación recibida de otro dispositivo, aún no incorporada: ver Sincronización.'
      ],
      recvMany: ['{n} modifications reçues d’un autre appareil, pas encore reprises : voir Synchronisation.',
        '{n} changes received from another device, not taken in yet: see Synchronisation.',
        '{n} Änderungen von einem anderen Gerät empfangen, noch nicht übernommen: siehe Synchronisation.',
        '{n} modificaciones recibidas de otro dispositivo, aún no incorporadas: ver Sincronización.'
      ],
      go: ['Synchronisation', 'Synchronisation', 'Synchronisation', 'Sincronización'],
      // la ligne « Dépôt » : le dernier envoi réussi, ou « à jour » quand rien n'attend
      last: ['Dépôt : dernier envoi réussi le {m}', 'Repository: last successful send on {m}',
        'Repository: letzter erfolgreicher Versand am {m}',
        'Repositorio: último envío correcto el {m}'
      ],
      upToDate: ['Dépôt : à jour, dernier envoi le {m}', 'Repository: up to date, last send on {m}',
        'Repository: aktuell, letzter Versand am {m}',
        'Repositorio: al día, último envío el {m}'
      ],
      lastUnknown: ['Dépôt : dernier envoi réussi inconnu', 'Repository: last successful send unknown',
        'Repository: letzter erfolgreicher Versand unbekannt',
        'Repositorio: último envío correcto desconocido'
      ],
      // l'envoi n'est pas activé sur ce poste (data/ est un dépôt avec un distant, mais l'échange n'est pas coché)
      off: ['Dépôt : l’envoi n’est pas activé sur ce poste', 'Repository: sending is not enabled on this workstation',
        'Repository: Das Senden ist auf diesem Rechner nicht aktiviert', 'Repositorio: el envío no está activado en este equipo'
      ],
      never: ['{n} modification(s) jamais envoyée(s)', '{n} change(s) never sent', '{n} Änderung(en) nie gesendet',
        '{n} modificación(es) nunca enviada(s)'
      ],
      neverOne: ['1 modification n’a jamais été envoyée au dépôt : l’envoi n’est pas activé sur ce poste. Voir Synchronisation.',
        '1 change was never sent to the repository: sending is not enabled on this workstation. See Synchronisation.',
        '1 Änderung wurde nie an das Repository gesendet: Das Senden ist auf diesem Rechner nicht aktiviert. Siehe Synchronisation.',
        '1 modificación nunca se envió al repositorio: el envío no está activado en este equipo. Ver Sincronización.'
      ],
      neverMany: ['{n} modifications n’ont jamais été envoyées au dépôt : l’envoi n’est pas activé sur ce poste. Voir Synchronisation.',
        '{n} changes were never sent to the repository: sending is not enabled on this workstation. See Synchronisation.',
        '{n} Änderungen wurden nie an das Repository gesendet: Das Senden ist auf diesem Rechner nicht aktiviert. Siehe Synchronisation.',
        '{n} modificaciones nunca se enviaron al repositorio: el envío no está activado en este equipo. Ver Sincronización.'
      ],
      enable: ['Activer', 'Enable', 'Aktivieren', 'Activar'],
      lastPass: ['{r} (dernier passage : {m})', '{r} (last pass: {m})', '{r} (letzter Durchlauf: {m})', '{r} (último paso: {m})'],
      wait: ['{n} modification(s) en attente', '{n} change(s) waiting', '{n} Änderung(en) warten', '{n} modificación(es) en espera'],
      recvRow: ['{n} modification(s) reçue(s) d’un autre appareil, pas encore reprise(s)',
        '{n} change(s) received from another device, not taken in yet',
        '{n} Änderung(en) von einem anderen Gerät empfangen, noch nicht übernommen',
        '{n} modificación(es) recibida(s) de otro dispositivo, aún no incorporada(s)'
      ]
    },
    num = v => Number.isFinite(v) ? Math.min(MAX, Math.max(0, Math.trunc(v))) : 0,
    iso = v => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(v) && Number.isFinite(Date.parse(v)) ? v.slice(0, 32) : '',
    fill = (row, t, o) => t(row, o); // le cadre remplace {n} et accorde les marques « (s) » d'après le nombre

  /** Ce que la réponse du lanceur dit de l'envoi et de la réception ; null sans dépôt (rien à dire). L'âge se compte depuis le dernier envoi réussi (lastPush, ou le dernier
   *  passage s'il a poussé), à défaut depuis le dernier passage : un envoi dont la date est inconnue n'allume que si plus aucun passage n'a eu lieu depuis plus de 24 h. */
  function of(j, now = Date.now(), opts = {}) {
    if (!j || typeof j !== 'object' || j.repo === false) return null;
    const last = j.last && typeof j.last === 'object' ? j.last : {},
      pass = iso(last.at),
      sendAt = iso(j.lastPush?.at) || (last.ok === true && last.pushed === true ? pass : ''),
      waiting = num(j.ahead) + num(j.changedTotal),
      behind = num(j.behind),
      age = at => now - Date.parse(at) > LATE_MS,
      // un dépôt avec un distant, et l'échange coché (usages) ou non : sans échange rien ne part jamais, le signal s'allume dès qu'une modification attend
      remote = !!(j.upstream || j.remote),
      exchange = !!opts.exchange,
      off = remote && !exchange;
    return {
      waiting,
      behind,
      sendAt,
      pass,
      remote,
      exchange,
      off,
      stale: remote && waiting > 0 && (off || !!(sendAt || pass) && age(sendAt || pass)),
      // `behind` n'est juste que si le fetch a réussi (fetchOk faux : l'écart n'est pas connu)
      behindStale: behind > 0 && j.fetchOk !== false && !!pass && age(pass)
    };
  }
  /** Le jour et l'heure dits dans la langue de `t` (FrameDayText.moment), le jour seul pour « depuis le … ». */
  const moment = (iso, t) => window.FrameDayText.moment(iso, t),
    day = (iso, t) => window.FrameDayText.date(iso, t);
  /** La phrase du signal global : l'envoi en retard d'abord, puis la réception ; '' quand rien n'est en retard. */
  function line(late, t) {
    if (late?.stale && late.off) return fill(late.waiting === 1 ? T.neverOne : T.neverMany, t, {
      n: late.waiting
    });
    if (late?.stale) return late.sendAt ? fill(late.waiting === 1 ? T.sendOne : T.sendMany, t, {
      n: late.waiting,
      d: day(late.sendAt, t)
    }) : fill(T.sendUnknown, t, {
      n: late.waiting
    });
    return late?.behindStale ? behindLine(late, t) : '';
  }
  /** « 4 modifications reçues d'un autre appareil, pas encore reprises : voir Synchronisation. » */
  const behindLine = (late, t) => fill(late.behind === 1 ? T.recvOne : T.recvMany, t, {
    n: late.behind
  });
  /** La ligne « Dépôt » de la carte : « Dépôt : dernier envoi réussi le 02/11/2026 à 14 h 20 · 7 modifications en attente » (rien en attente : « Dépôt : à jour, dernier envoi le … »), ou
   *  « Dépôt : l'envoi n'est pas activé sur ce poste · 7 modifications jamais envoyées » ; + ce qui est reçu et pas repris ; date inconnue : le dernier passage la remplace ; '' sans dépôt distant. */
  function row(late, t) {
    if (!late?.remote) return '';
    const recv = late.behind ? fill(T.recvRow, t, {
      n: late.behind
    }) : '';
    if (late.off) return [t(T.off), late.waiting ? fill(T.never, t, {
      n: late.waiting
    }) : '', recv].filter(Boolean).join(' · ');
    const known = late.sendAt ? fill(late.waiting ? T.last : T.upToDate, t, {
        m: moment(late.sendAt, t)
      }) : late.pass ? fill(T.lastPass, t, {
        r: t(T.lastUnknown),
        m: moment(late.pass, t)
      }) : t(T.lastUnknown),
      wait = late.waiting ? fill(T.wait, t, {
        n: late.waiting
      }) : '';
    return [known, wait, recv].filter(Boolean).join(' · ');
  }
  /** Le lien de la ligne « Dépôt » quand l'envoi n'est pas activé : « Activer » (la case des usages) ; '' sinon. */
  const link = (late, t) => late?.off ? t(T.enable) : '';
  /** La forme de la carte : 'direct' (jeton, sans lanceur : l'envoi au dépôt est le geste), 'exchange' (lanceur, échange coché), 'off' (lanceur, data/ est un dépôt avec un distant, échange non coché),
   *  'none' (lanceur, pas de dépôt distant, ou pas encore lu). */
  function form(launcher, exchange, late) {
    if (!launcher) return 'direct';
    if (late && !late.remote) return 'none';
    return exchange ? 'exchange' : late ? 'off' : 'none';
  }
  /** À l'ouverture de la page (la première fois que le lanceur le dit) : une notification par sens, avec « Synchronisation » (l'écran des Réglages) ; une fois par chargement, jamais à chaque minute. Un événement de la couche
   *  de données (onStatus), pas un minuteur. */
  const told = new Set();
  window.FrameData?.onStatus?.(s => {
    const f = window.SogFrame,
      late = s?.late;
    if (!f?.notify || !late) return;
    for (const [k, on, text] of [
        ['send', late.stale, () => line(late, f.t)],
        ['recv', late.behindStale, () => behindLine(late, f.t)]
      ]) {
      if (!on || told.has(k)) continue;
      told.add(k);
      f.notify(text(), 'warn', {
        key: `sync-late-${k}`,
        action: {
          label: f.t(T.go),
          run: () => {
            location.hash = '#settings';
          }
        }
      });
    }
  });
  window.FrameSyncLate = Object.freeze({
    of,
    line,
    row,
    link,
    form,
    behindLine,
    LATE_MS
  });
})();
