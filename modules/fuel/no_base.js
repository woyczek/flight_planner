// V3 fuel — « base absente » (les bêta-testeurs, l'ergonome, 14 déc. 2026) : la phrase et le geste d'AeroDB (baseAbsent), les mêmes que Données, en tête de la première étape du devis.
// Aucun texte ici ; rien tant qu'une zone est publiée. Rend la réponse d'AeroDB (null : une base existe), que Carburant garde (S.noBase).
// Sous le bouton, la ligne « Vous rejoignez une compagnie ? Commencez ici » de la carte d'accueil (l'ergonome, 15 déc. 2026, lot B : elle est sur la
// maquette validée) : texte et geste de l'aide (ctx.help.joinLink, rendus tout de suite ou une fois l'aide chargée), posés tels quels, une fois.
export function card(ctx, body, tt, esc) {
  return Promise.resolve(ctx.aerodb?.baseAbsent?.()).then(a => {
    const box = a && body?.querySelector('[data-nobase]');
    if (box) box.innerHTML = `<div class="f-card"><p>${esc(tt(a.text))}</p>${a.action ? `<p><a class="f-btn primary" href="${esc(tt(a.action.href))}"${a.action.newTab ? ' target="_blank" rel="noopener"' : ''}>${esc(tt(a.action.label))}</a></p>` : ''}</div>`;
    const f = box && box.querySelector('.f-card');
    if (f) Promise.resolve(ctx.help?.joinLink?.()).then(j => j && f.isConnected && !f.querySelector('[data-import]') && f.append(j))
      .catch(() => {});
    return a || null;
  }).catch(() => null);
}
