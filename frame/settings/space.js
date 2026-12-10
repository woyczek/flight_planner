(() => {
  'use strict';
  // V3 — Réglages › Données hors ligne : la ligne « Sur le poste (lanceur) » (SOG-0903, ligne B ; l'ergonome, 10 déc. 2026). Ce que les données locales de ce poste pèsent, avec les cartes
  // que le lanceur garde (une carte ouverte depuis la Carte est gardée sur le poste) : « 1,3 Gio, dont 212 Mio de cartes gardées ». Lecture seule, sans bouton ; la
  // ligne n'existe qu'avec un lanceur sur ce poste (jamais depuis un appareil appairé) ; le lanceur ne répond pas, est occupé ou plus ancien que le verbe : pas de ligne, pas de message.
  // La lecture : le verbe base/space (lecture seule et parallèle : il ne retient rien, il ne demande aucun envoi). Sa réponse est une entrée non fiable : seuls les trois nombres sont lus
  // (octets de data/local/, octets des cartes gardées, « partial »), bornés ; les noms de dossiers qu'elle rend ne sont JAMAIS lus ni montrés (si un jour on en montre un : esc()).
  // Le total est data/local/ + les cartes gardées (elles vivent dans .launcher/chartcache/, hors de data/local/) : « dont » dit vrai. Unités binaires (Kio, Mio, Gio), comme le plafond des cartes.
  const {
    T,
    size
  } = window.SogSettingsKit;
  Object.assign(T, {
    spaceTitle: ['Sur le poste (lanceur)', 'On this workstation (launcher)', 'Auf diesem Rechner (Starter)',
      'En este equipo (lanzador)'
    ],
    // {a} : le total, {c} : les cartes gardées (l'ergonome : « Sur le poste (lanceur) : 1,3 Gio, dont 212 Mio de cartes gardées »)
    spaceLine: ['{a}, dont {c} de cartes gardées', '{a}, of which {c} of charts kept', '{a}, davon {c} gespeicherte Karten',
      '{a}, de los cuales {c} de cartas guardadas'
    ],
    spaceNone: ['{a}, aucune carte gardée', '{a}, no chart kept', '{a}, keine Karte gespeichert', '{a}, ninguna carta guardada'],
    // le lanceur a coupé la mesure (trop d'entrées ou trop long) : un minimum
    spaceAtLeast: ['au moins {a}', 'at least {a}', 'mindestens {a}', 'al menos {a}']
  });
  const MAX = 2 ** 50,
    num = v => Number.isFinite(v) && v >= 0 ? Math.min(MAX, Math.trunc(v)) : null;

  /** La réponse du verbe base/space revalidée : { bytes (data/local/ + cartes gardées), charts, partial } ; null si elle n'est pas de cette forme. */
  function accept(res) {
    if (!res || typeof res !== 'object' || res.ok !== true) return null;
    const l = res.local,
      k = res.charts;
    if (!l || typeof l !== 'object' || !k || typeof k !== 'object') return null;
    const a = num(l.bytes),
      c = num(k.bytes);
    return a === null || c === null ? null : {
      bytes: a + c,
      charts: c,
      partial: l.partial === true
    };
  }
  /** Le texte de la ligne (pur) : « 1,3 Gio, dont 212 Mio de cartes gardées » ; `t` : la traduction du cadre, `lang` : sa langue (fr, en, de, es). */
  function line(sp, t, lang) {
    const total = size(sp.bytes, t, lang);
    return t(sp.charts > 0 ? T.spaceLine : T.spaceNone, {
      a: sp.partial ? t(T.spaceAtLeast, {
        a: total
      }) : total,
      c: size(sp.charts, t, lang)
    });
  }
  /** Pose (ou retire) la ligne dans la carte « Données hors ligne » ; sans lanceur sur ce poste, rien. Ne lève jamais, n'attend personne : la carte est déjà dessinée. */
  async function paint(env) {
      const {
        view,
        c,
        t
      } = env;
      const jobs = c.jobs?.(),
        dl = view.querySelector('[data-offline]');
      if (!jobs || !dl) return;
      const sp = accept(await jobs.job('regen/job', {
        set: 'base',
        verb: 'space',
        args: {}
      }).then(x => x?.result, () => null));
      if (!dl.isConnected) return; // écran quitté pendant la lecture
      dl.querySelectorAll('[data-space]').forEach(n => n.remove());
      if (!sp) return;
      const dt = document.createElement('dt'),
        dd = document.createElement('dd');
      dt.dataset.space = dd.dataset.space = '';
      dt.textContent = t(T.spaceTitle);
      dd.textContent = line(sp, t, c.lang);
      dl.append(dt, dd);
    }
    (window.SogSettingsParts ||= {}).space = {
      paint,
      accept,
      line,
      size
    };
})();
