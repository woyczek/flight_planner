// V3 frame/lib (propriétaire : frame) — le corps d'une question du cadre (ctx.ask, la question de la synchronisation), sorti d'app.js (plafond I65) : ses paragraphes, les groupes
// titrés (`o.sections` : [{ id, title, lines: [texte] }], six au plus, 500 lignes de 300 caractères au plus, un titre de 120) et la note grise (`o.note`, 500 caractères) :
// que des textes, échappés par `esc` (celui du cadre), jamais du HTML. Sept lignes visibles par groupe, le reste défile dans le groupe ; un groupe qui défile se prend au
// clavier (tabindex, nommé par son titre) : sans cela, un clavier ne pourrait pas lire la suite. Code sans stockage ; script classique (window.FrameAskBody), chargé avant app.js.
(function() {
  'use strict';
  const cut = (v, n) => {
    const s = String(v ?? '');
    return s.length > n ? `${s.slice(0, n - 1)}…` : s;
  };
  window.FrameAskBody = {
    /** Un paragraphe par texte (`text` : un texte, ou une liste de textes). */
    paragraphs: (text, esc) => [].concat(text).map(x => `<p>${esc(x)}</p>`).join(''),
    /** Les groupes titrés et la note grise de `o`. */
    sections: (o, esc) => (Array.isArray(o.sections) ? o.sections : []).filter(g => g && typeof g === 'object').slice(0, 6).map(g => {
      const lines = (Array.isArray(g.lines) ? g.lines : []).slice(0, 500);
      return `<section data-ask-section="${esc(g.id || '')}"><h4>${esc(cut(g.title, 120))}</h4><ul class="f-ask-lines"${lines.length > 7 ? ` tabindex="0" aria-label="${esc(cut(g.title, 120))}"` : ''}>${lines.map(l => `<li>${esc(cut(l, 300))}</li>`).join('')}</ul></section>`;
    }).join('') + (o.note ? `<p class="f-muted">${esc(cut(o.note, 500))}</p>` : '')
  };
})();
