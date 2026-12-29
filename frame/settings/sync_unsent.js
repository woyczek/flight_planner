// V3 — Réglages › Synchronisation : le geste qui RETIRE la base des modifications en attente quand la garde de publication a arrêté l'envoi (`guard-unpushed`, A1d, décision de l'ergonome du 29 déc. 2026). Le lanceur fait le travail
// (tools/data_sync.py : GET /__setup/sync-unsent, le plan sans réseau ; POST avec l'empreinte du plan MONTRÉ) ; l'écran n'appelle le POST que sur le geste du pilote, après la boîte de confirmation commune, avec l'empreinte du plan
// qu'elle vient de montrer. Ce poste seulement (le lanceur répond 403 à un appareil relié). Rien d'un texte du lanceur ne se dessine : les mots sont frame/lib/guard_words.js et frame/lib/fault_text.js.
// Script classique ; l'API : window.SogSyncUnsent = { run(env, again) }.
(function() {
  'use strict';
  const {
    setup
  } = window.SogSettingsKit;
  const ACTION = ['Le retrait de la base', 'Removing the base', 'Das Entfernen der Basis', 'La retirada de la base'];
  /** Après le retrait, l'état se relit SANS rien envoyer (décision du relais, 30 déc. 2026) : le bouton et la boîte annoncent un retrait, pas un envoi, et ce qui part au dépôt ne se reprend pas ; l'envoi automatique suit
   *  si l'échange est coché, « Tout envoyer » est juste au-dessus. Ce que le dernier passage avait dit (`guardPass`) n'est plus vrai : il est effacé, sinon la ligne « Envoi arrêté » resterait jusqu'au passage suivant. */
  async function reread(FD) {
    FD.forgetGuardPass?.();
    await FD.askState?.().catch(() => null);
  }
  /** Le plan, la question, le retrait : une seule fois par geste. Un plan périmé (`stale`) est relu et redemandé une fois ; un refus du lanceur se dit par la phrase des fautes du lanceur, jamais par son texte. */
  let running = false; // un geste à la fois : un second toucher pendant la lecture du plan ou la boîte n’ouvre pas une seconde boîte
  async function run(env, again) {
    if (running) return;
    running = true;
    try {
      await go(env, again);
    } finally {
      running = false;
    }
  }
  async function go(env, again) {
    const {
      c,
      t,
      FD
    } = env;
    const GW = window.FrameGuardWords,
      tri = c.identity?.().trigram || '';
    const R = window.SogSettingsKit.ROOT,
      [FT, BY] = await Promise.all([import(new URL('frame/lib/fault_text.js?v=0', R).href).catch(() => null), import(new URL(
        'frame/lib/busy.js?v=0', R).href).catch(() => null)]);
    // `busy` (une synchronisation tourne : ce n'est pas une panne) dit le mot général de « reporté » du cadre (frame/lib/busy.js) ; tout autre refus, la phrase des fautes du lanceur : jamais son texte
    const fail = r => (words => words && c.notify(words, 'warn'))(r?.code === 'busy' && BY ? BY.stateText({
      kind: 'busy'
    }, t) : FT ? t(FT.faultWords(r?.code, ACTION, {
      paired: !!env.L?.lan
    })) : '');
    for (let round = 0; round < 2; round++) {
      const plan = await setup('sync-unsent');
      if (!plan?.ok) {
        if (plan?.code === 'nothing') await reread(FD); // plus rien à retirer : l'état se relit, rien n'est envoyé
        else fail(plan);
        return again?.();
      }
      // les noms des pays (la vue des travaux) ; sans eux (vue absente, zone sans nom connu) les codes en capitales, comme la carte : la ligne ne disparaît jamais sans rien dire
      const ids = GW.zonesOf(plan.zones),
        zones = (window.FrameJobsView?.zoneWords?.(ids, t) || '').trim() || ids.map(z => z.toUpperCase()).join(', ');
      if (!await c.ask(GW.ask(t, zones), {
          ok: GW.ok(t)
        })) return;
      const r = await setup('sync-unsent', {
        confirm: String(plan.fingerprint || ''),
        author: tri
      });
      if (r?.ok) {
        await reread(FD);
        return again?.();
      }
      if (r?.code === 'stale') continue; // la liste a changé depuis le plan montré : relire et redemander
      if (r?.code === 'nothing') await reread(FD);
      else fail(r);
      return again?.();
    }
    // la liste a encore changé au second tour : le geste s'arrête, mais par une phrase (celle des fautes, aucun mot neuf), jamais en silence
    fail({
      code: 'failed'
    });
    return again?.();
  }
  window.SogSyncUnsent = Object.freeze({
    run
  });
})();
