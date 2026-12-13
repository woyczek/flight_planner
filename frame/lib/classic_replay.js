// V3 frame/lib (propriétaire : frame) — le rejeu des scripts classiques de frame/index.html qui n'ont pas chargé (SOG-0887, trouvé par le rouge intermittent de F427).
// Un <script> qui échoue (hors ligne sans copie du service worker, connexion perdue, serveur qui lâche une requête) n'est pas rejoué par le navigateur : sa globale manque, et
// app.js, qui l'appelle, levait « FramePageWait is not defined » (page vide). index.html note l'adresse de chaque script en échec (window.sogLostScripts) ; boot() de app.js rejoue ceux-là UNE
// fois, avec cette fonction (même règle que importModule, SOG-0631 : jamais en silence, l'échec du second essai est dit en console). Ce qui manque encore après lui est gardé à l'appel, dans app.js.
//
// API : replayLost(urls = window.sogLostScripts) → les adresses rechargées, dans l'ordre où elles avaient échoué (un script après l'autre) ; un second échec est dit en console et passe.

/** Recharge les scripts classiques `urls` (adresses absolues relevées par index.html), un à un, une seule fois chacun ; rend ceux qui ont chargé. */
export async function replayLost(urls = window.sogLostScripts) {
  const loaded = [];
  for (const src of new Set(urls || [])) {
    const ok = await new Promise(res => {
      const s = document.createElement('script');
      s.src = src;
      s.onload = () => res(true);
      s.onerror = () => {
        s.remove();
        res(false);
      };
      document.head.append(s);
    });
    if (ok) loaded.push(src);
    else console.warn('classic script not loaded, even after a second try:', src);
  }
  return loaded;
}
