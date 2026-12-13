// V3 data — la LIGNE D'AVANCEMENT UNIQUE de l'écran Données : le gabarit de `.d-prog` (l'étape en mots, son compte, la barre `.d-bar`), écrit ICI et nulle part ailleurs. Deux appelants, le même dessin : l'avancement de la fiche d'un pays
// (zoneop.js `progressHtml` : les étapes de « Mettre à jour ce pays », « Arrêter ») et la ligne du paquet complet (package.js `packageUpdateHtml` : le pays et le poids, « Annuler ce paquet »), sous la barre d'état de la base comme sur la fiche.
// Pur : des textes déjà traduits en entrée (échappés ICI), un balisage en sortie ; ni état, ni lanceur.
import {
  esc
} from './state.js';
/** La ligne d'avancement : `step` (l'étape en mots), `count` (son compte, texte : « 2 sur 4 », « : 150 Mo sur 412 Mo » ; '' sans), `gap` (ce qui sépare l'étape de son compte : une espace, ou rien quand le compte porte la sienne), `inline` (un geste qui suit
 *  l'étape sur la même ligne : « Annuler ce paquet », déjà balisé), `max` / `now` / `pct` / `indeterminate` (la barre), `attrs` (les attributs de la ligne, déjà échappés, avec leur espace de tête), `after` (ce qui suit la barre : les étapes, « Arrêter »). */
export function progressLineHtml({
  step,
  count = '',
  gap = ' ',
  inline = '',
  max = 0,
  now = 0,
  pct = 0,
  indeterminate = false,
  attrs = '',
  after = ''
}) {
  return `<div class="d-prog"${attrs} role="status" aria-live="polite">
    <p><b data-prog-step>${esc(step)}</b>${count ? `${gap}<span class="f-muted" data-prog-count>${esc(count)}</span>` : ''}${inline}</p>
    <div class="d-bar" role="progressbar" aria-valuemin="0" aria-valuemax="${max}" aria-valuenow="${now}"${indeterminate ? ' data-indeterminate' : ''}><i style="width:${pct}%"></i></div>
    ${after}</div>`;
}
