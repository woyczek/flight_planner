// Squelette figé des maquettes d'habillage (frame/design/maquette) : l'en-tête, le rail et un écran d'exemple avec les classes du cadre,
// sans module, sans lanceur, sans donnée (tout ce qui s'affiche est inventé). Gestes : choisir un onglet, un pas, une pastille, une entrée du rail.
(() => {
  const h = document.documentElement,
    q = new URLSearchParams(location.search),
    PAGES = [['1_actuelle', '1 · Actuelle', 'Rien ne change : les mêmes cartes, le même rail et les mêmes onglets plats dans les trois designs.', 'L’onglet choisi ne s’éclaire pas ; les trois designs gardent le même squelette, repeint. Carnet de vol : les pas et les boutons secondaires restent en acier clair, et la pastille choisie est plus terne que ses voisines. Avantage : rien à entretenir de plus.'], ['2_lumiere', '2 · La lumière seule', 'L’élément choisi s’allume partout : onglet, pas, entrée du rail, pastille. Lampe chaude (Carnet de vol), halo de gel (Aqua), touche rétroéclairée (Tactique).', 'Les formes restent les mêmes : les designs se distinguent surtout par la couleur, et les pas et boutons secondaires du Carnet de vol restent en acier clair. Aucune image, peu d’entretien, rien ne casse au redimensionnement. De jour, le halo d’Aqua reste discret sur un fond clair.'], ['3_onglets_v2', '3 · Les onglets de la V2', 'Les objets de la V2 reviennent, et aussi sur le rail, qui a pris la place de ses onglets : étiquettes éclairées (Carnet de vol), gélules de gel sur leur gorge (Aqua), touches à voyant ambre (Tactique).', 'Carnet de vol : environ 105 ko d’images en plus (celles de la V2, déjà dans le dépôt), les pas et les boutons secondaires restent en acier clair, et un libellé long étire l’étiquette. Le rail est plus chargé, et réduit aux icônes (fenêtre de moins de 1 100 px) il perd ses étiquettes. Tactique n’avait pas d’image d’onglet en V2 : son voyant est dessiné, dans l’esprit de Cabinet et de Durci, et l’ambre est aussi la couleur des avertissements de la suite.'], ['4_trois_objets', '4 · Trois objets différents', 'Chaque design devient un objet : un carnet à intercalaires, un bureau de verre, un écran de bord. En-tête, rail, onglets et cartes changent de forme d’un design à l’autre.', 'Le plus loin de la V2 (le cadre d’acier et le bois s’en vont du Carnet de vol ; ses pas et ses boutons secondaires restent en acier clair). Trois habillages séparés à entretenir et à vérifier à chaque nouvel écran ; les intercalaires passent mal sur deux lignes si la fenêtre est étroite.']],
    DESIGNS = [['flightlog', 'Carnet de vol'], ['aqua', 'Aqua'], ['tactique', 'Tactique']],
    here = location.pathname.split('/').pop().replace('.html', '');
  const known = (v, list, d) => list.includes(v) ? v : d;
  h.className = 'f-desk';
  h.dataset.design = known(q.get('design'), DESIGNS.map(d => d[0]), 'flightlog');
  h.dataset.tone = known(q.get('tone'), ['day', 'night'], 'day');
  h.dataset.landmark = 'fuel';
  // plaques de titre du Carnet de vol : laiton (par défaut) ou l'alu brossé de la V2 (plaques.css) ; la proposition 4 n'a pas de plaque
  const plates = h.dataset.design === 'flightlog' && !here.startsWith('4');
  if (plates && q.get('plaque') === 'alu') h.dataset.plaque = 'alu';
  // voyant de Tactique, proposition 3 : ambre (par défaut) ou cyan
  const lamp = h.dataset.design === 'tactique' && here.startsWith('3');
  if (lamp && q.get('voyant') === 'cyan') h.dataset.voyant = 'cyan';
  const group = (cls, labels, on) => `<div class="${cls}" role="group">${labels.map((l, i) => `<button type="button" aria-pressed="${i === on}">${l}</button>`).join('')}</div>`;
  const field = (l, v) => `<label>${l}<input value="${v}"></label>`;
  document.body.innerHTML = `<header class="f-head">
  <button type="button" class="f-app" id="fApp" aria-haspopup="true" aria-expanded="false"><span class="f-app-ico" id="fAppIco" aria-hidden="true" data-logo="false"><svg class="f-icon" data-i="plane" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z"></path></svg></span><span class="f-name" id="fName">Pilote</span></button>
  <button type="button" class="f-pane-btn" id="fPane" aria-pressed="true"><svg class="f-icon" data-i="map" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2z"></path><path d="M9 4v14M15 6v14"></path></svg><span>Carte</span></button>
  <button type="button" class="f-sync" id="fSync" aria-label="Sur cet appareil"><span class="f-dot"></span><span class="f-lbl">Sur cet appareil</span></button>
  <button type="button" id="fSignal" aria-label="Signaler un problème ou une demande"><svg class="f-icon" data-i="bug" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M9 7.5V6a3 3 0 0 1 6 0v1.5"></path><rect x="7" y="7.5" width="10" height="12" rx="5"></rect><path d="M12 11v8M3 12h4M17 12h4M4 6l3 2.5M20 6l-3 2.5M4 19l3-2.5M20 19l-3-2.5"></path></svg></button>
  <button type="button" id="fHelp" aria-label="Aide"><svg class="f-icon" data-i="help" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9"></circle><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"></path></svg></button>
  <button type="button" id="fDevice" aria-label="Réglages"><svg class="f-icon" data-i="settings" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="3"></circle><circle cx="12" cy="12" r="7"></circle><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9 7 7M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"></path></svg></button>
</header>
<nav class="f-nav" id="fNav"><ul id="fMenu">
<li><a href="#fuel" data-id="fuel" data-menu-view="" data-landmark="fuel" title="Carburant" aria-current="page"><svg class="f-icon" data-i="fuel" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M4 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16M3 21h12M4 10h10"></path><path d="M14 8h2a2 2 0 0 1 2 2v6a1.5 1.5 0 0 0 3 0V8l-3-3"></path></svg><span class="f-nav-lab">Carburant</span></a></li>
<li><a href="#maps" data-id="maps" data-menu-view="" data-landmark="maps" title="Carte"><svg class="f-icon" data-i="map" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2z"></path><path d="M9 4v14M15 6v14"></path></svg><span class="f-nav-lab">Carte</span></a></li>
<li><a href="#atmosphere" data-id="atmosphere" data-menu-view="" data-landmark="atmosphere" title="Météo"><svg class="f-icon" data-i="layers" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="m12 2 10 5-10 5L2 7z"></path><path d="m2 12 10 5 10-5M2 17l10 5 10-5"></path></svg><span class="f-nav-lab">Météo</span></a></li>
<li><a href="#report" data-id="report" data-menu-view="" data-landmark="report" title="Compte rendu"><svg class="f-icon" data-i="edit" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M4 20h4L19 9l-4-4L4 16z"></path><path d="m13.5 6.5 4 4"></path></svg><span class="f-nav-lab">Compte rendu</span></a></li>
<li><a href="#flightlog" data-id="flightlog" data-menu-view="" data-landmark="flightlog" title="Mes vols"><svg class="f-icon" data-i="list" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01"></path></svg><span class="f-nav-lab">Mes vols</span></a></li>
<li><a href="#website" data-id="website" data-menu-view="" data-landmark="website" title="Site"><svg class="f-icon" data-i="globe" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9"></circle><path d="M3 12h18M12 3a14 14 0 0 1 0 18 14 14 0 0 1 0-18z"></path></svg><span class="f-nav-lab">Site</span></a></li></ul></nav>
<main class="f-view"><section class="f-module" data-module="maquette">
<h1>Écran d’exemple</h1>
${group('f-tabs', ['Devis', 'Fiches', 'Semaine', 'Journal'], 0)}
${group('f-steps', ['1 Vol', '2 Route', '3 Météo', '4 Résultat', '5 Départ'], 1)}
<div class="mq-cols">
<section class="f-card"><h2>Vol</h2><div class="f-grid">${field('Départ', 'Terrain A')}${field('Arrivée', 'Terrain B')}${field('Niveau', '120')}</div>
<p>Texte courant d’une carte, pour juger la lecture sur la matière.</p>
<p class="mq-row"><button type="button" class="primary">Calculer</button><button type="button">Nouveau vol</button><button type="button" class="f-danger">Effacer</button><button type="button" disabled>Éteint</button></p></section>
<section class="f-card"><h2>Affichage</h2><div class="f-pills" role="group"><button type="button" class="f-pill" aria-pressed="true">Disponible</button><button type="button" class="f-pill" aria-pressed="false">Exercice</button><button type="button" class="f-pill" aria-pressed="false">Occupé</button></div>
<p>Une seconde carte, plus courte. <a href="#">Un lien</a></p></section></div>
<section class="f-card"><h2>Étapes</h2><table class="f-table"><thead><tr><th>Étape</th><th>Appareil</th><th>État</th><th class="f-num">Distance</th><th class="f-num">Temps</th></tr></thead><tbody>
<tr><td>Terrain A → Terrain B</td><td>Appareil 1</td><td>Prêt</td><td class="f-num">120 NM</td><td class="f-num">0 h 40</td></tr>
<tr><td>Terrain B → Terrain C</td><td>Appareil 2</td><td>En attente</td><td class="f-num">85 NM</td><td class="f-num">0 h 30</td></tr>
<tr><td>Terrain C → Terrain A</td><td>Appareil 1</td><td>Prêt</td><td class="f-num">140 NM</td><td class="f-num">0 h 50</td></tr></tbody></table></section>
</section></main>`;
  // la barre de la maquette (jamais dans une capture : ?capture)
  if (!q.has('capture')) {
    const p = PAGES.find(x => x[0] === here) || PAGES[0],
      link = (page, design, tone, label, on, more = h.dataset.plaque === 'alu' ? '&plaque=alu' : h.dataset.voyant === 'cyan' ? '&voyant=cyan' : '') => `<a href="${page}.html?design=${design}&tone=${tone}${more}"${on ? ' aria-current="true"' : ''}>${label}</a>`,
      d = h.dataset;
    document.body.insertAdjacentHTML('beforeend', `<aside class="mq-bar"><nav>${PAGES.map(x => link(x[0], d.design, d.tone, x[1], x === p)).join('')}</nav>
<nav>${DESIGNS.map(x => link(p[0], x[0], d.tone, x[1], x[0] === d.design)).join('')}${link(p[0], d.design, d.tone === 'day' ? 'night' : 'day', d.tone === 'day' ? 'Voir la nuit' : 'Voir le jour', false)}</nav>${plates ? `<nav>${link(p[0], d.design, d.tone, 'Plaques : laiton gravé', d.plaque !== 'alu', '')}${link(p[0], d.design, d.tone, 'Plaques : alu brossé de la V2', d.plaque === 'alu', '&plaque=alu')}</nav>` : ''}${lamp ? `<nav>${link(p[0], d.design, d.tone, 'Voyant : ambre', d.voyant !== 'cyan', '')}${link(p[0], d.design, d.tone, 'Voyant : cyan', d.voyant === 'cyan', '&voyant=cyan')}</nav>` : ''}
<p>${p[2]}</p><p><b>Inconvénients :</b> ${p[3]}</p></aside>`);
  }
  document.addEventListener('click', e => {
    const a = e.target.closest('.f-nav a, .f-view a'),
      b = e.target.closest('.f-tabs > button, .f-steps > button, .f-pill');
    if (a) e.preventDefault();
    if (a?.closest('.f-nav')) {
      document.querySelector('.f-nav [aria-current]')?.removeAttribute('aria-current');
      a.setAttribute('aria-current', 'page');
      h.dataset.landmark = a.dataset.landmark;
    }
    if (b) for (const x of b.parentElement.children) x.setAttribute('aria-pressed', String(x === b));
  });
})();
