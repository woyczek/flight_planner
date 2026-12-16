// V3 frame — le curseur d'opacité commun : « Planche ──●── 55 % » de Maintenance › Cartes (modules/data/planches_map.js) et la pastille d'une carte
// posée sur la Carte (modules/maps). Un seul composant, un seul réglage : le libellé et le nom pour le lecteur d'écran sont des paramètres, la valeur
// de départ (START) une constante exportée. Aucun état de module, aucun accès à une page : le composant rend un élément que l'appelant place et
// style (la place change d'un écran à l'autre), et rappelle `onChange(valeur de 0 à 1)` à chaque geste.
//   import { opacitySlider, START_OPACITY } from '../../frame/lib/opacity_slider.js';

/** L'opacité de départ d'une planche ou d'une carte posée (part de 1) : 55 %. */
export const START_OPACITY = .55;
/** Les bornes et le pas du curseur, en pour cent : jamais sous 10 % (une planche qu'on ne voit plus ne se règle plus). */
export const MIN_PERCENT = 10;
export const MAX_PERCENT = 100;
export const STEP_PERCENT = 5;

const STYLE_ID = 'sog-opacity-style';

/** La règle de base du curseur (une fois par page) ; la place et le fond restent à l'appelant (`className`). */
function ensureStyle() {
  if (document.getElementById(STYLE_ID)) return;
  const s = document.createElement('style');
  s.id = STYLE_ID;
  s.textContent =
    '.sog-opacity{display:flex;align-items:center;gap:10px;min-height:var(--sog-touch,44px)}.sog-opacity output{min-width:3.2em;text-align:right}.sog-opacity[hidden]{display:none}';
  document.head.append(s);
}

/** Crée le curseur dans `host` : { el, value(), set(part), refresh() }.
 *  options : `label` (le mot à gauche ; vide : aucun), `name` (le nom pour le lecteur d'écran, obligatoire), `lang` (la langue, ou une fonction qui la
 *  rend : la valeur s'écrit dans la langue de l'écran), `value` (part de 1 au départ, START_OPACITY par défaut), `className` (la place et le fond),
 *  `onChange(part)` (à chaque geste ; jamais au montage). Le texte est posé par textContent (rien venu d'ailleurs n'entre dans du HTML). */
export function opacitySlider(host, {
  label = '',
  name,
  lang = 'fr',
  value = START_OPACITY,
  className = '',
  onChange = null
} = {}) {
  ensureStyle();
  const el = document.createElement('label'),
    range = document.createElement('input'),
    out = document.createElement('output'),
    clamp = v => Math.min(MAX_PERCENT, Math.max(MIN_PERCENT, Math.round(Number(v) / STEP_PERCENT) * STEP_PERCENT)),
    tongue = () => typeof lang === 'function' ? lang() : lang;
  el.className = `sog-opacity ${className}`.trim();
  el.dataset.opacity = '';
  if (label) {
    const word = document.createElement('span');
    word.textContent = label;
    el.append(word);
  }
  range.type = 'range';
  range.min = String(MIN_PERCENT);
  range.max = String(MAX_PERCENT);
  range.step = String(STEP_PERCENT);
  range.value = String(clamp(value * 100));
  range.setAttribute('aria-label', name);
  el.append(range, out);
  const refresh = () => {
    out.textContent = `${Number(range.value).toLocaleString(tongue(), {
      maximumFractionDigits: 0
    })}\u202f%`;
  };
  range.addEventListener('input', () => {
    refresh();
    onChange?.(Number(range.value) / 100);
  });
  refresh();
  host.append(el);
  return {
    el,
    value: () => Number(range.value) / 100,
    set: v => {
      range.value = String(clamp(v * 100));
      refresh();
    },
    refresh
  };
}
