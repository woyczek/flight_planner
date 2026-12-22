// V3 maps — la fiche d'une hélistation SANS CODE (modules/maps/SPEC.md § 3.3) : la base d'un poste peut tenir une hélistation hospitalière sans indicatif ni code de
// la liste du SIA (son `id` est alors son nom : « CAEN CENTRE HOSPITALIER », relevé sur le poste de l'utilisateur le 22 déc. 2026). Son symbole est dessiné ; le
// toucher ouvre la MÊME fiche qu'un terrain (le bloc « ad » de la feuille) : pour titre, le nom que la base écrit ; pour genre, « Hélistation » ; sa position. Pas
// d'étiquette inventée sur la Carte, pas d'écran jumeau (l'ergonome, par le relais, 22 déc. 2026 : « le clic n'est JAMAIS inerte »). Sans code, rien d'autre ne se
// lit : ni points de report, ni procédures, ni cartes (une VACH se range sous un code, AD-3.LFnnn).

import {
  S,
  esc,
  tt
} from './state.js';
import {
  TX
} from './texts.js';
import {
  openData
} from './sheet_view.js';
import {
  adLabel
} from '../../frame/lib/adnames.js';
import {
  hideTips
} from './tips.js';
import {
  releaseAd,
  TAP_R
} from './vfr.js';

/** L'hélistation sans code dessinée sous (x, y), à TAP_R près (la cible d'un terrain) : { name, lat, lon } de la plus proche ; null sinon. Une hélistation (type HP)
 *  seulement, avec un nom et une position : un terrain sans code d'un autre genre n'est pas une fiche. */
export function bareAt(x, y) {
  let best = null,
    bd = TAP_R;
  for (const h of S.adHits || []) {
    const a = h.a,
      d = Math.hypot(h.x - x, h.y - y);
    if (d > bd || a?.type !== 'HP' || MapsRender.adCode(a) || !Number.isFinite(+a.lat) || !Number.isFinite(+a.lon)) continue;
    const name = String(a.name || a.id || '').trim();
    if (!name) continue;
    bd = d;
    best = {
      name,
      lat: +a.lat,
      lon: +a.lon
    };
  }
  return best;
}
/** Ouvre la fiche de l'hélistation sans code b ({ name, lat, lon }) dans le bloc « ad » de la feuille, à la place d'un terrain épinglé. */
export function pinBare(b) {
  hideTips();
  releaseAd();
  const title = adLabel({
      icao: '',
      name: b.name
    }) || b.name,
    pos = `${MapsRender.geoLabel(b.lat, true)} ${MapsRender.geoLabel(b.lon)}`;
  openData('ad', `bare:${b.lat},${b.lon}`, title, () => `<div class="mp-ad-bare" data-ad-bare><b>${esc(tt(TX.adHeliKind))}</b> · ${esc(pos)}</div>`, title);
}
/** Le toucher en (x, y) : une hélistation sans code, sa fiche (vrai) ; sinon faux. */
export function bareTap(x, y) {
  const b = bareAt(x, y);
  if (!b) return false;
  pinBare(b);
  return true;
}
