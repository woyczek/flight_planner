// V3 maps — le lien vers Maintenance › Cartes (la vue Planches de Données), où une carte se vérifie et se cale à la main : UNE fonction pour toute la Carte
// (SOG-0961, l'ergonome, 18 déc. 2026) — les lignes de cause des cartes non superposables (flight_charts.js), celles des tracés trouvés non dessinés
// (circuits.js) et la marque « calage automatique, à vérifier » de la carte posée (chart_overlay.js chipDraw). L'adresse est celle que Cartes lit
// (modules/data/planches.js wantOf, arrêtée avec Cartes le 18 déc. 2026) : &icao=…&sha=…&page=…&drawing=plan ; jamais un chemin, un nom de fichier ni un calage.

import {
  S,
  esc
} from './state.js';
import {
  isCode
} from '../../frame/lib/adnames.js'; // le code du champ commun : quatre signes, ou cinq pour une hélistation (LF418)

/** L'entrée Maintenance › Cartes. */
const MAINT_CHARTS = '?app=maintenance#data?view=planches';

/** L'adresse de Maintenance › Cartes sur une carte : at = { icao, sha, page, drawing } ; le terrain seul sans sha ; l'entrée nue sans terrain. Le sha est
 *  celui de l'index d'AeroDB (64 signes hexadécimaux), jamais recalculé ; la page 1 ne s'écrit pas (son absence la vaut chez Cartes) ; drawing 'plan' : la
 *  feuille plan de la page (la ligne `drawing: 'plan'` de la même clé), toute autre valeur n'est pas écrite. Une valeur mal formée n'est pas écrite. */
export function chartsHref(at) {
  const icao = isCode(at?.icao || '') ? at.icao : '', // le code du champ commun : une hélistation a cinq signes (LF418)
    sha = icao && /^[0-9a-f]{64}$/.test(at?.sha || '') ? at.sha : '',
    page = sha && Number.isInteger(at?.page) && at.page > 1 ? at.page : 0,
    plan = sha && at?.drawing === 'plan';
  return MAINT_CHARTS + (icao ? `&icao=${icao}` : '') + (sha ? `&sha=${sha}` : '') + (page ? `&page=${page}` : '') + (plan ? '&drawing=plan' : '');
}

/** Maintenance › Cartes est-elle atteignable d'ici ? Un lanceur sur ce poste, pas un appareil appairé (ctx.launcherState() 'up' ou 'down' ; 'lan' : appairé,
 *  'none' : sans lanceur) : c'est lui qui rend Cartes utile (les cartes du poste, le geste de calage) ; à tout niveau — l'adresse de Maintenance s'ouvre à
 *  tout niveau (l'application relève son plancher) et les lignes de cause avaient leur lien à tout niveau. Sinon le texte nu (SOG-0961, l'ergonome, 18 déc. 2026). */
export function chartsReach(ctx = S?.ctx) {
  const st = typeof ctx?.launcherState === 'function' ? ctx.launcherState() : 'none';
  return st === 'up' || st === 'down';
}

/** Le texte `label` en lien vers Maintenance › Cartes sur la carte `at` (HTML échappé) ; attrs : les attributs du lien (une classe, un marqueur) ; bare : le
 *  texte nu quand Cartes n'est pas atteignable (chartsReach), dans un <span> de la même classe si cls est donné. */
export function chartsAnchor(label, at, {
  cls = '',
  data = 'data-nocal-go'
} = {}) {
  const c = cls ? ` class="${esc(cls)}"` : '';
  return chartsReach() ? `<a href="${esc(chartsHref(at))}"${c} ${data}>${esc(label)}</a>` : cls ? `<span${c}>${esc(label)}</span>` : esc(label);
}
