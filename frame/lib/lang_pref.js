/* La langue de l'écran choisie sur cet appareil (SOG-0477), UNE seule fois pour le cadre : Réglages (carte Affichage) et le tutoriel du premier démarrage la lisent, l'écrivent
 * et en dessinent le choix ici. Sortie de frame/settings/kit.js (qui ne se charge qu'avec les Réglages) pour que le tutoriel, avant eux, ait le même choix.
 * Script classique : window.FrameLang. */
(() => {
  'use strict';

  const LANGS = ['fr', 'en', 'de', 'es'],
    NAMES = { // chaque langue écrite dans sa langue
      fr: 'Français',
      en: 'English',
      de: 'Deutsch',
      es: 'Español'
    },
    LABEL = ['Langue', 'Language', 'Sprache', 'Idioma'],
    AUTO = ['Automatique', 'Automatic', 'Automatisch', 'Automático'];

  /** La langue enregistrée sur cet appareil, comme la lit le cadre (`lang()` de frame/app.js : sogFrame:lang, sinon repositoryLanguageMode) : 'auto' quand rien de valide n'est gardé. */
  const saved = () => {
    try {
      const l = localStorage.getItem('sogFrame:lang') || localStorage.getItem('repositoryLanguageMode') || '';

      return LANGS.includes(l) ? l : 'auto';
    } catch {
      return 'auto';
    }
  };

  /** Enregistre le choix de langue : 'auto' ou l'une des quatre langues, sinon rien. 'auto' efface sogFrame:lang (le cadre retombe sur le navigateur) et note 'auto' pour les pages V2 ;
   *  une langue est écrite dans les deux clés (le cadre lit sogFrame:lang, les pages V2 lisent repositoryLanguageMode). Rend vrai si l'écriture a eu lieu. */
  const save = v => {
    if (v !== 'auto' && !LANGS.includes(v)) return false;

    try {
      if (v === 'auto') {
        localStorage.removeItem('sogFrame:lang');
        localStorage.setItem('repositoryLanguageMode', 'auto');
      } else {
        localStorage.setItem('sogFrame:lang', v);
        localStorage.setItem('repositoryLanguageMode', v);
      }

      return true;
    } catch {
      return false; // stockage indisponible
    }
  };

  /** La liste de choix : « Automatique » (la langue du navigateur) puis les quatre langues ; `label` : le texte de son étiquette (une rangée de quatre textes). */
  const select = (t, esc, label = LABEL) => `<select class="f-select" data-lang-select aria-label="${esc(t(label))}">${[['auto', t(AUTO), '']].concat(LANGS.map(k => [k, NAMES[k], k])).map(([k, n, l]) => `<option value="${k}" data-lang-pick="${k}"${l ? ` lang="${l}"` : ''}${saved() === k ? ' selected' : ''}>${esc(n)}</option>`).join('')}</select>`;

  /** Le champ étiqueté, en tête de la première carte du tutoriel. */
  const html = (t, esc) => `<label class="f-field">${esc(t(LABEL))}${select(t, esc)}</label>`;

  window.FrameLang = Object.freeze({
    LANGS,
    LABEL,
    saved,
    save,
    select,
    html
  });
})();
