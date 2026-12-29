// V3 frame/lib (propriétaire : frame) — les mots de la garde de publication (A1d, 30 déc. 2026, l'ergonome) : ce que le pilote lit quand l'envoi de ce poste est arrêté parce que des données d'usage personnel sont dans les modifications
// en attente (`guard-unpushed`), le bouton qui les retire de l'envoi et la boîte de confirmation. Le lanceur dit un CODE et des identifiants de zone (tools/data_sync.py) ; l'écran a les MOTS, en quatre langues : jamais le texte du
// lanceur. Script classique (window.FrameGuardWords), chargé avant app.js ; sans stockage ni DOM.
//
// API : noteOf(pass, t, paired, root) → Promise<{ key, kind, text } | null> : la note d'un passage (`pass` = status().guardPass : { code, zones }).
//         · `guard-unpushed` : la phrase de la ligne d'état ; `shelf-failed` : la phrase de frame/lib/fault_text.js (« … rien n'a été envoyé. Le détail est … ») ;
//         · `guard-held` : rien (le passage a continué, les fichiers gardés restent sur le poste : les Réglages le disent) ; tout autre code : rien.
//         `key` : la même clé ne se redit pas dans la session (le code et les zones).
//       line(t), button(t) : la ligne d'état et le bouton de la carte Synchronisation ; ask(t, zones) : les paragraphes de la boîte de confirmation (la phrase, puis les zones sur une ligne à part s'il y en a).
(function() {
  'use strict';
  const NB = '\u202f'; // l'espace fine insécable du français avant les deux-points (écrite à la source)
  const W = {
    line: ['Envoi arrêté : des données d’usage personnel sont dans les modifications en attente. Rien n’a été envoyé.',
      'Sending stopped: personal-use data are among the pending changes. Nothing was sent.',
      'Senden angehalten: Unter den ausstehenden Änderungen sind Daten zur persönlichen Nutzung. Nichts wurde gesendet.',
      'Envío detenido: hay datos de uso personal entre los cambios pendientes. No se ha enviado nada.'
    ],
    button: ['Retirer la base des modifications en attente', 'Remove the base from the pending changes',
      'Basis aus den ausstehenden Änderungen entfernen',
      'Quitar la base de los cambios pendientes'
    ],
    ask: [
      'Les modifications de la base aéronautique en attente d’envoi sont retirées. Les fichiers restent sur ce poste, rien n’est supprimé. Le prochain envoi partira sans les données d’usage personnel. L’ancien état est gardé sur ce poste, il n’est jamais envoyé.',
      'The pending changes of the aeronautical base are removed. The files stay on this computer, nothing is deleted. The next sending will go without the personal-use data. The previous state is kept on this computer; it is never sent.',
      'Die ausstehenden Änderungen der Luftfahrtbasis werden entfernt. Die Dateien bleiben auf diesem Rechner, nichts wird gelöscht. Das nächste Senden erfolgt ohne die Daten zur persönlichen Nutzung. Der vorherige Stand bleibt auf diesem Rechner gespeichert und wird nie gesendet.',
      'Se quitan los cambios pendientes de la base aeronáutica. Los archivos permanecen en este equipo, no se elimina nada. El próximo envío saldrá sin los datos de uso personal. El estado anterior se conserva en este equipo; nunca se envía.'
    ],
    // la ligne des pays de la boîte (l'ergonome, 30 déc. 2026 : « Pays concernés : France, Royaume-Uni », même forme en quatre langues) et le bouton de la boîte (« OK » sous un texte au présent laisse croire que c'est fait)
    zones: ['Pays concernés : {z}', 'Countries concerned: {z}', 'Betroffene Länder: {z}', 'Países afectados: {z}'],
    ok: ['Retirer', 'Remove', 'Entfernen', 'Quitar'],
    action: ['La synchronisation', 'The synchronisation', 'Die Synchronisierung', 'La sincronización']
  };
  const ZONE = /^[a-z0-9][a-z0-9_-]{1,11}$/;
  const zonesOf = v => (Array.isArray(v) ? v : []).filter(z => typeof z === 'string' && ZONE.test(z)).slice(0, 12);
  window.FrameGuardWords = {
    NB,
    said: new Set(), // les notes déjà dites dans cette session (la clé porte le code et les zones) ; la carte en retire la sienne quand elle dit la même phrase
    line: t => t(W.line),
    button: t => t(W.button),
    ok: t => t(W.ok),
    /** Dit la note d'un passage une fois par session (`said`) par `notify` ; une note que l'écran dit déjà (la carte) n'est pas « dite » : notify rend false, elle le sera si le pilote est ailleurs au passage suivant. */
    async say(pass, t, paired, root, notify) {
      const gn = await window.FrameGuardWords.noteOf(pass, t, paired, root);
      if (gn && !this.said.has(gn.key) && notify(gn.text, gn.kind, {
          key: gn.key,
          unlessOnScreen: gn.on
        }) !== false) this.said.add(gn.key);
    },
    // la clé de la note d'un passage (la même que `noteOf` donne) : la carte l'ôte quand elle montre déjà la phrase
    noteKey: pass => pass?.code === 'shelf-failed' ? 'guard:shelf-failed' : pass?.code === 'guard-unpushed' && zonesOf(pass.zones)
      .length ? `guard:${pass.code}:${zonesOf(pass.zones).join(',')}` : '',
    ask: (t, zones) => [t(W.ask), ...(zones ? [t(W.zones, {
      z: zones
    })] : [])],
    zonesOf,
    async noteOf(pass, t, paired, root) {
      const code = pass?.code,
        zones = zonesOf(pass?.zones);
      if (typeof t !== 'function') return null;
      if (code === 'guard-unpushed' && zones.length) return {
        key: `guard:${code}:${zones.join(',')}`,
        kind: 'warn',
        text: t(W.line),
        on: '[data-sync-stopped-line]' // la carte Synchronisation dit la même phrase : pas deux fois sur le même écran (FrameNotesMore.onScreen)
      };
      if (code !== 'shelf-failed') return null;
      const FT = await import(new URL('frame/lib/fault_text.js?v=0', root).href).catch(() => null);
      return FT ? {
        key: 'guard:shelf-failed',
        kind: 'warn',
        text: t(FT.faultWords('shelf-failed', W.action, {
          paired: !!paired
        })),
        on: '[data-sync-shelf]' // la carte Synchronisation, ligne « Dernière erreur », dit la même phrase jusqu'au prochain envoi réussi : pas deux fois sur le même écran
      } : null;
    }
  };
})();
