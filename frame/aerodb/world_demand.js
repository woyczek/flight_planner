// V3 aerodb — la météo du monde (GFS) À LA DEMANDE (l'utilisateur, 24 déc. 2026 : « Météo à la demande, au plus toutes les 6h »). La page dit seulement « j'en ai besoin » (`POST weather/demand`, aucun argument) ; le lanceur
// décide et borne SEUL (une copie de moins de 6 h sert, au plus une édition par 6 h : tools/weather_keep.py). Appelée par l'écran Météo quand il est AU PREMIER PLAN (jamais à l'ouverture de l'application, jamais d'un onglet caché,
// jamais d'une couche éteinte, jamais seule à l'échéance des 6 h : l'écran qui reste affiché ne redemande pas). Rend { state } et JAMAIS d'exception : le mot du lanceur (fresh | started | waiting | busy | refused) ou
// `launcher` (ni lanceur, ni droit : le relais, un lanceur plus ancien, aucune réponse) ; l'écran montre alors la copie gardée avec son âge, sans note ni erreur.
(() => {
  if (window.AeroDBWorldDemand) return;
  const STATES = ['fresh', 'started', 'waiting', 'busy', 'refused'];
  const asking = new WeakMap(); // lanceur → la demande en vol : deux écrans qui demandent ensemble n'en font qu'une
  /** { state } d'après la réponse du lanceur : un mot de la liste fermée, rien d'autre du corps ne passe. */
  async function ask(launcher) {
    if (typeof launcher?.call !== 'function' || !launcher.info?.()) return {
      state: 'launcher'
    };
    const r = await Promise.resolve(launcher.call('weather/demand', {})).catch(() => null);
    return {
      state: r?.ok === true && STATES.includes(r.state) ? r.state : 'launcher'
    };
  }

  function demand(launcher) {
    if (launcher && typeof launcher === 'object' && asking.has(launcher)) return asking.get(launcher);
    const p = ask(launcher);
    if (launcher && typeof launcher === 'object') {
      asking.set(launcher, p);
      p.finally(() => asking.delete(launcher));
    }
    return p;
  }
  window.AeroDBWorldDemand = {
    demand,
    STATES
  };
})();
