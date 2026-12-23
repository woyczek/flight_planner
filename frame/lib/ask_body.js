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
    /** La rangée des deux boutons (libellés déjà échappés) : « ok » est plein, sauf pour une question qui détruit (`o.danger`) où le bouton plein est « non », celui qui ne perd rien. */
    buttons: (o, ok, no) => `<div class="f-row"><button type="button"${o.danger ? '' : ' class="primary"'} data-ok>${ok}</button><button type="button"${o.danger ? ' class="primary"' : ''} data-no>${no}</button></div>`,
    /** Le câblage de la boîte `m` (close : la fonction de fermeture du cadre) : « ok » rend vrai, « non » faux ; le départ est sur « non » pour une question qui détruit (`o.danger`) ou `o.focus: 'no'` (l'anneau se voit, même
     *  après un toucher) ; pour `o.danger`, un toucher sur le voile, hors de la boîte, vaut « non » comme Échap : la perte ne vient jamais d'un geste hors de la boîte. */
    wire: (m, close, o) => {
      const toNo = o.danger || o.focus === 'no';
      m.querySelector('[data-ok]').onclick = () => close(true);
      m.querySelector('[data-no]').onclick = () => close(false);
      if (o.danger) m.addEventListener('click', e => e.target === m && close(false));
      m.querySelector(toNo ? '[data-no]' : '[data-ok]').focus({
        focusVisible: !!toNo
      });
    },
    /** Un paragraphe par texte (`text` : un texte, ou une liste de textes). */
    paragraphs: (text, esc) => [].concat(text).map(x => `<p>${esc(x)}</p>`).join(''),
    /** Les groupes titrés et la note grise de `o`. */
    sections: (o, esc) => (Array.isArray(o.sections) ? o.sections : []).filter(g => g && typeof g === 'object').slice(0, 6).map(g => {
      const lines = (Array.isArray(g.lines) ? g.lines : []).slice(0, 500);
      return `<section data-ask-section="${esc(g.id || '')}"><h4>${esc(cut(g.title, 120))}</h4><ul class="f-ask-lines"${lines.length > 7 ? ` tabindex="0" aria-label="${esc(cut(g.title, 120))}"` : ''}>${lines.map(l => `<li>${esc(cut(l, 300))}</li>`).join('')}</ul></section>`;
    }).join('') + (o.note ? `<p class="f-muted">${esc(cut(o.note, 500))}</p>` : '')
  };
})();
