// V3 fuel — « base absente » (les bêta-testeurs, l'ergonome, 14 déc. 2026) : la phrase et le geste d'AeroDB (baseAbsent), les mêmes que Données, en tête de la première étape du devis.
// Aucun texte ici ; rien tant qu'une zone est publiée. Rend la réponse d'AeroDB (null : une base existe), que Carburant garde (S.noBase).
export function card(ctx, body, tt, esc) {
  return Promise.resolve(ctx.aerodb?.baseAbsent?.()).then(a => {
    const box = a && body?.querySelector('[data-nobase]');
    if (box) box.innerHTML = `<div class="f-card"><p>${esc(tt(a.text))}</p>${a.action ? `<p><a class="f-btn primary" href="${esc(tt(a.action.href))}"${a.action.newTab ? ' target="_blank" rel="noopener"' : ''}>${esc(tt(a.action.label))}</a></p>` : ''}</div>`;
    return a || null;
  }).catch(() => null);
}
