// V3 frame/lib (propriétaire : frame) — l'attente d'une page qui n'est pas gardée (SOG-0887, l'ergonome) : entre le clic sur un onglet et le premier dessin du module (import, lectures),
// la vue ne reste jamais vide. Le TITRE de la page est posé tout de suite ; la ligne « Chargement… » ne vient que si la vue est encore sans module après DELAY ms (un montage rapide
// ne la montre jamais, donc pas de clignotement). Le tout s'ôte dès qu'un autre nœud arrive dans la vue (le module, une erreur de chargement, une page gardée reprise) : l'observateur
// ne réagit qu'à cette arrivée, il n'écrit rien d'autre. Code sans stockage ; script classique (window.FramePageWait), chargé avant app.js.
//
// API : reset(view, label, t) → vide la vue (view.replaceChildren()) et, si label (le titre de la page, ses quatre langues) est donné, pose l'attente ; t : la traduction du cadre
//   (rangée de quatre textes → texte de la langue) ; LINE : la ligne « Chargement… » dans les quatre langues ; DELAY : son délai.
(function() {
  'use strict';
  const LINE = ['Chargement…', 'Loading…', 'Wird geladen…', 'Cargando…'],
    // SOG-0893 : les titres des écrans du cadre qui se chargent à la demande (Réglages, Aide, Feuille de route, Recette, Signaler) — LA table : leurs scripts la lisent pour leur propre titre,
    // si bien que le titre posé pendant l'attente est celui que l'écran affiche une fois monté ; réglages et appareil sont le même écran
    TITLES = {
      settings: ['Réglages', 'Settings', 'Einstellungen', 'Ajustes'],
      help: ['Aide', 'Help', 'Hilfe', 'Ayuda'],
      roadmap: ['Feuille de route', 'Roadmap', 'Fahrplan', 'Hoja de ruta'],
      recette: ['Recette', 'Acceptance', 'Abnahme', 'Recepción'],
      signaler: ['Signaler un problème ou une demande', 'Report a problem or make a request',
        'Ein Problem melden oder einen Wunsch äußern',
        'Informar de un problema o hacer una petición'
      ]
    },
    DELAY = 300,
    PROBE = 4000, // la sonde d'une adresse (carte d'erreur de chargement) : une réponse qui ne vient pas n'attend pas plus
    BLAME = 3000, // SOG-0900 : la lecture des dépendances d'un module en échec, en tout
    // SOG-0900 : la phrase qui nomme le fichier en cause (le navigateur ne nomme que le module de tête)
    DEP = ['Fichier en cause : {f} ({a}).', 'File at fault: {f} ({a}).', 'Betroffene Datei: {f} ({a}).', 'Archivo en causa: {f} ({a}).'];
  let node = null,
    timer = 0,
    cap = 0,
    watch = null;

  function drop() {
    clearTimeout(timer);
    clearTimeout(cap);
    watch?.disconnect();
    watch = null;
    node?.remove();
    node = null;
  }

  function reset(view, label, t, giveUp) {
    drop();
    view.replaceChildren();
    if (typeof label === 'string') label = TITLES[label === 'device' ? 'settings' : label]; // un écran du cadre, par son identifiant
    if (!label) return;
    const mine = node = document.createElement('div');
    mine.className = 'f-wait';
    mine.dataset.wait = '';
    const h = document.createElement('h1');
    // une page titrée par l'en-tête du téléphone (html.f-titled) garde son titre pour les lecteurs d'écran seulement
    h.className = document.documentElement.classList.contains('f-titled') ? 'f-sr' : '';
    h.textContent = t(label);
    mine.append(h);
    view.append(mine);
    timer = setTimeout(() => {
      if (node !== mine) return;
      const p = document.createElement('p');
      p.className = 'f-muted';
      p.dataset.waitLine = '';
      p.setAttribute('role', 'status');
      p.textContent = t(LINE);
      mine.append(p);
    }, DELAY);
    // SOG-0892 : jamais une attente sans fin — passé BOUND ms sans qu'un autre nœud soit arrivé, la vue passe à giveUp() (la carte d'erreur existante et « Réessayer ») ; l'observateur ci-dessous
    // ôte la minuterie dès qu'un nœud arrive, donc une réponse qui vient à temps n'est jamais devancée
    if (giveUp) cap = setTimeout(() => node === mine && giveUp(), api.BOUND);
    watch = new MutationObserver(() => {
      if ([...view.children].some(c => c !== mine)) drop();
    });
    watch.observe(view, {
      childList: true
    });
  }
  /** SOG-0900 : « Failed to fetch dynamically imported module » ne nomme que le module de TÊTE, même quand c'est une de ses dépendances qui n'a pas répondu (le module répond 200, l'import échoue). Relit, À L'ÉCHEC
   *  SEULEMENT, le graphe des imports statiques à partir de `href` (adresses relatives du même site ; une vague par niveau ; BLAME ms en tout) et rend { n, late, line, diag } : n fichiers lus, late non lus à temps,
   *  line la phrase de l'écran (t : la traduction du cadre) et diag la ligne du diagnostic — le premier fichier qui ne répond pas, répond une erreur ou répond autre chose que du script ; sans fautif, « aucun ne fait défaut maintenant ». */
  async function blame(href, t) {
    const end = Date.now() + BLAME,
      seen = new Set([href]),
      bad = [],
      name = u => new URL(u).pathname;
    let wave = [href],
      n = 0,
      late = 0;
    const one = async u => {
      let r;
      try {
        r = await fetch(u, {
          cache: 'no-store',
          signal: AbortSignal.timeout(Math.max(200, end - Date.now()))
        });
      } catch (e) {
        if (e?.name === 'TimeoutError') late++;
        else bad.push([u, `no answer (${e?.message || e})`]);
        return [];
      }
      n++;
      const type = r.headers.get('content-type') || '';
      if (!r.ok || r.headers.get('x-sog-offline')) return bad.push([u, r.headers.get('x-sog-offline') ?
        'no answer (offline, no copy kept)' : `HTTP ${r.status}`
      ]), [];
      if (type && !/javascript|ecmascript/i.test(type)) return bad.push([u, `served as ${type.split(';')[0]}`]), [];
      const src = await r.text().catch(() => '');
      // les imports statiques à la tête d'une ligne (`import … from '…'`, `import '…'`, `export … from '…'`), jamais `export const x = '…'` ni `import(…)`
      return [...src.matchAll(/^(?:import|export)\s[^'"`;=(]*?\bfrom\s*['"]([^'"]+)['"]|^import\s*['"]([^'"]+)['"]/gm)].map(m => m[
          1] || m[2])
        .filter(s => /^[./]/.test(s)).map(s => new URL(s, u).href);
    };
    while (wave.length && Date.now() < end && !bad.length) {
      const next = (await Promise.all(wave.map(one))).flat().filter(u => new URL(u).origin === location.origin && !seen.has(u) && seen
        .add(u));
      wave = next;
    }
    const [u, a] = bad[0] || [];
    return {
      n,
      late,
      line: u ? t(DEP).replace('{f}', name(u)).replace('{a}', a) : '',
      diag: u ? `${name(u)} → ${a}` : `${n} files read, none fails now${late ? `, ${late} not read in time` : ''}`
    };
  }
  const api = {
    reset,
    blame,
    LINE,
    TITLES,
    DELAY,
    BOUND: 12000,
    /** Une lecture de l'adresse pour la carte d'erreur (sans cache), bornée : un réseau muet ne la fait pas attendre. */
    probe: href => fetch(href, {
      cache: 'no-store',
      signal: AbortSignal.timeout(PROBE)
    })
  };
  window.FramePageWait = api;
})();
