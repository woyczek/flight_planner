// V3 missions — les bouts de l'itinéraire de l'atelier : la position qu'un lieu porte, et ce que disent les lignes du Départ et de l'Arrivée.
// Sorti de editor_view.js le 29/12 (cas I65 : son plafond ne monte jamais). Rien n'est écrit dans la mission.

import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition
import {
  adCodeOf,
  fieldCode
} from './editor.js';
const esc = globalThis.FrameEsc;

/** Une position valide d'un lieu des Lieux (champs en texte : un champ vide n'est pas 0) : { lat, lon } ou null. */
export function edPos(r) {
  const ok = v => v !== '' && v !== null && v !== undefined && Number.isFinite(+v),
    lat = +r?.lat,
    lon = +r?.lon;
  return r && ok(r.lat) && ok(r.lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? {
    lat,
    lon
  } : null;
}

/** La place de « Nom · fermé » sur la ligne d'un Départ ou d'une Arrivée de l'itinéraire (règle K2894 de l'ergonome : « fermé » suit un
 *  terrain partout où le vol le nomme) : un [data-adtext] du champ de terrain de la suite, qui le remplit et pose data-nature="ferme"
 *  pour un terrain fermé (rien n'est recopié ici) ; caché pour un terrain ouvert. Rien pour un autre lieu, ni pour un texte sans code. */
export function edShutHtml(r) {
  const code = r && (r.kind === 'dep' || r.kind === 'arr') ? fieldCode(r.name || '') : '';
  return code ? `<span class="f-muted ms-plclosed" data-adtext data-code="${esc(code)}"></span>` : '';
}

/** Le code de terrain d'un Départ ou d'une Arrivée sans position écrite (en majuscules, la clé de s.adPos) ; '' pour tout autre lieu. */
export function edEndKey(r) {
  return r && (r.kind === 'dep' || r.kind === 'arr') && !edPos(r) ? String(adCodeOf(r.name) || '').toUpperCase() : '';
}

/** Un Départ ou une Arrivée dont la base LIT encore le code (adPosOf l'a demandé, la réponse n'est pas venue) : sa ligne ne dit ni
 *  « à remplir » ni « ! » — une lecture n'est pas un lieu qui manque ; la réponse redessine l'itinéraire (adPosOf, connu ou non). */
export function edEndReading(s, r) {
  const k = edEndKey(r);
  return !!k && !!s.adPos?.has(k) && s.adPos.get(k) === undefined;
}
