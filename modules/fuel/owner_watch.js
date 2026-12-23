/** K2924 : un abonnement à un chemin du pilote (pilot/<trigramme>/…) qui suit le trigramme. Carburant monté avant le trigramme (les cartes de bienvenue d'un
 *  premier démarrage) écoutait pilot/ANON/ pour toujours : aucune écriture du vol faite par un autre module ne lui parvenait. Le cadre dit le
 *  changement de propriétaire (l'événement frame-owner de window, frame/INTEGRATION.md « Whose work ») : si le chemin a changé, l'ancien
 *  abonnement est retiré, le nouveau posé, et le document relu une fois (le même correctif que la Carte, 83926f6ccc). */

/**
 * @param {object} ctx le contexte du module (ctx.data.watch rend sa fonction d'arrêt)
 * @param {() => string} pathOf le chemin de CE MOMENT (le trigramme relu à chaque appel)
 * @param {() => void} fn l'écouteur, appelé aussi une fois après un changement de chemin
 * @returns {() => void} l'arrêt : l'abonnement et l'écoute de frame-owner retirés
 */
export function watchOwned(ctx, pathOf, fn) {
  let at = pathOf(),
    off = ctx.data.watch(at, fn);
  const owner = () => {
    if (pathOf() === at) return;
    off();
    at = pathOf();
    off = ctx.data.watch(at, fn);
    fn();
  };
  window.addEventListener('frame-owner', owner);
  return () => {
    off();
    window.removeEventListener('frame-owner', owner);
  };
}
