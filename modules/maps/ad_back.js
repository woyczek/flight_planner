// V3 maps — la fiche de terrain rendue au retour sur la Carte (SOG-0874 ; l'ergonome, 09/12 : « si la Carte ne peut pas être gardée au
// téléphone, son retour rend AU MOINS ce qu'il avait : position, zoom, couches, la fiche de terrain ouverte et son défilement »). La
// caméra (keep.cam, SPEC § 5) et les couches (cache/maps/ui.json) revenaient déjà ; la fiche épinglée et son défilement sont gardés ici,
// en mémoire de la page seulement (keep, jamais sur l'appareil), pour le même vol : un autre vol, une adresse qui choisit la vue
// (?mission=, ?choose=, ?tune=, ?flight=, ?view=) n'en rendent rien.
// API : adKeep() au démontage (avant que S soit effacé) ; adBack() à la fin du montage, le fond posé.

import {
  S,
  keep
} from './state.js';
import {
  flightSig
} from './screen.js';
import {
  pinAd
} from './vfr.js';

/** La fiche épinglée au moment du démontage, et son défilement ; rien sans fiche ouverte (la précédente est oubliée). */
export function adKeep() {
  const c = S?.vfrCard;
  keep.adPin = S?.vfrPin && c && S.dpanel === 'ad' ? {
    sig: flightSig(),
    icao: S.vfrPin,
    name: c.name,
    lat: c.lat,
    lon: c.lon,
    scroll: Math.max(0, Math.round(S.dbodyEl?.scrollTop || 0))
  } : null;
}

/** La fiche gardée rouverte, pour le même vol et sans adresse qui choisit la vue ; son contenu défilé où le pilote l'avait laissé dès qu'il
 *  est assez long (le contenu arrive par morceaux : essayé à chaque image, 3 s au plus). La caméra reste celle qui est rendue : le
 *  rapprochement des points de report (pinView) a déjà eu lieu au premier épinglage. */
export function adBack() {
  const k = keep.adPin,
    q = S?.ctx?.query || {};
  keep.adPin = null;
  if (!k || !S || S.choose || q.mission || q.choose || q.tune || q.flight || q.view || k.sig !== flightSig()) return;
  const me = S,
    t0 = performance.now();
  S.vfrZoomed = k.icao;
  pinAd({
    icao: k.icao,
    name: k.name,
    lat: k.lat,
    lon: k.lon
  });
  if (!k.scroll) return;
  const roll = () => {
    if (S !== me || S.vfrPin !== k.icao) return;
    const b = S.dbodyEl;
    if (b && b.scrollHeight - b.clientHeight >= k.scroll) return void(b.scrollTop = k.scroll);
    if (performance.now() - t0 < 3000) requestAnimationFrame(roll);
  };
  requestAnimationFrame(roll);
}
