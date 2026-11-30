// V3 frame/lib (propriétaire : frame) — la cadence des relevés du SIMULATEUR de ce poste (SOG-0753). Code pur : ni page, ni stockage, ni réseau ; la visibilité de la page est donnée
// par l'appelant (`visible`), jamais lue ici sans qu'on puisse la remplacer.
//
// La règle (le mot de l'utilisateur : « au sol, il faut des relevés plus fréquents sur la vue carte » et « à l'arrêt, pas la peine de refresh toutes les secondes ») :
//   • un module (la Carte) DEMANDE la cadence rapide : `want({ everyMs })` → la fonction de levée ; levée aussi par `life` (le démontage) ; `everyMs` est borné à [1 s, 5 s], plusieurs
//     demandes : la plus petite l'emporte ; sans demande, 5 s, comme avant ;
//   • le cadre DÉCIDE : au sol (`onGround === true`) ET gs ≥ 2 kt sur un relevé → la cadence demandée, quelle que soit la vitesse ensuite (de 1 à 2 kt, l'état précédent reste) ;
//     au sol avec gs < 1 kt sur DEUX relevés de suite → 5 s ; en vol, gs ou « au sol » inconnus, relevé absent → 5 s (l'inconnu n'est jamais « au sol en mouvement ») ;
//   • page non visible : 5 s, quelle que soit la demande (rien ne se dessine, rien n'est à rafraîchir).
// Les relevés du GPS de l'appareil et d'IVAO / VATSIM ne passent pas ici : ils gardent leur rythme.
//
// API : liveCadence({ slowMs = 5000, visible = () => document.visibilityState === 'visible' }) → {
//   want({ everyMs = 2000 } = {}, life = null) → off,  // la demande ; `life` : un AbortSignal, la levée est faite à son abandon
//   delay(fix) → ms,  // le délai avant le relevé suivant d'après le relevé du simulateur qui vient d'arriver ({ onGround, gsKt }) ; null (pas de relevé) : 5 s
//   wanted() → ms }  // la cadence rapide demandée en ce moment (0 : aucune demande)

const FAST_MIN = 1e3,
  FAST_MAX = 5e3,
  GO_KT = 2, // au sol et au moins ce nombre de nœuds : en mouvement
  STILL_KT = 1; // au sol et moins que ce nombre de nœuds, deux relevés de suite : à l'arrêt

export function liveCadence({
  slowMs = 5e3,
  visible = () => document.visibilityState === 'visible'
} = {}) {
  const wants = new Set(); // un jeton { ms } par demande : deux demandes de la même valeur se lèvent chacune de son côté
  let moving = false,
    still = 0; // les relevés « à l'arrêt » de suite
  const wanted = () => wants.size ? Math.min(...[...wants].map(w => w.ms)) : 0;
  return {
    wanted,
    want({
      everyMs = 2e3
    } = {}, life = null) {
      if (life?.aborted) return () => {};
      const w = {
          ms: Math.min(FAST_MAX, Math.max(FAST_MIN, Number(everyMs) || 2e3))
        },
        off = () => wants.delete(w);
      wants.add(w);
      life?.addEventListener?.('abort', off, {
        once: true
      });
      return off;
    },
    delay(fix) {
      const g = fix?.onGround === true && Number.isFinite(fix.gsKt) ? fix.gsKt : null;
      if (g === null) {
        moving = false;
        still = 0;
      } else if (g >= GO_KT) {
        moving = true;
        still = 0;
      } else if (g < STILL_KT) {
        if (++still >= 2) moving = false;
      } else still = 0;
      return moving && wants.size && visible() ? wanted() : slowMs;
    }
  };
}
