// V3 maps — la fiche d'une hélistation SANS CODE (modules/maps/SPEC.md § 3.3) : la base d'un poste peut tenir une hélistation hospitalière sans indicatif ni code de
// la liste du SIA (son `id` est alors son nom : « CAEN CENTRE HOSPITALIER », relevé sur le poste de l'utilisateur le 22 déc. 2026). Son symbole est dessiné ; le
// toucher ouvre la MÊME fiche qu'un terrain (le bloc « ad » de la feuille) : pour titre, le nom que la base écrit ; pour genre, « Hélistation » ; sa position. Pas
// d'étiquette inventée sur la Carte, pas d'écran jumeau (l'ergonome, par le relais, 22 déc. 2026 : « le clic n'est JAMAIS inerte »). Sans code, rien d'autre ne se
// lit : ni points de report, ni procédures, ni cartes (une VACH se range sous un code, AD-3.LFnnn).
// Sous la ligne, le bloc commun d'AeroDB « code d'une hélistation » (aerodb.heliportBlock, frame/aerodb/heli_block.js ; AeroDB, 22 déc. 2026) : la liste des
// hélistations du SIA peut donner le code ; dès qu'il est connu (lié par le nom, ou après « Prendre le fichier téléchargé »), la fiche devient celle du terrain
// de ce code (pinAd), avec la ligne de sa VACH. Le bloc n'écrit que dans sa boîte ; la fiche le défait (dispose) quand elle change ou se ferme.
// SOG-1049 (le relais et AeroDB, 2 janv. 2027 : le lac du Der, sans code, nature « hydro ») : un PLAN D'EAU sans code (nature.js isWater) a la même fiche — son nom,
// pour genre le mot de sa nature chez AeroDB (« Hydrobase »), à défaut celui de la surface (« plan d'eau »), sa position ; pas de bloc d'hélistation, aucune piste.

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
  pinAd,
  releaseAd,
  TAP_R
} from './vfr.js';
import {
  isWater,
  natureText
} from './nature.js';
import {
  hydroLines,
  hydroJoin
} from './hydro.js'; // a site of BASULM (SOG-0846, lot 2): its lines; joined to a water field of the base, its rows in that field's sheet

/** L'hélistation ou le plan d'eau sans code dessiné sous (x, y), à TAP_R près (la cible d'un terrain) : { id, icao, name, lat, lon, water, nature } du plus proche ;
 *  null sinon. Une hélistation (type HP) ou un plan d'eau (isWater) seulement, avec un nom et une position : un terrain sans code d'un autre genre n'est pas une fiche. */
export function bareAt(x, y) {
  let best = null,
    bd = TAP_R;
  for (const h of S.adHits || []) {
    const a = h.a,
      d = Math.hypot(h.x - x, h.y - y);
    if (d > bd || a?.type !== 'HP' && !isWater(a) || MapsRender.adCode(a) || !Number.isFinite(+a.lat) || !Number.isFinite(+a.lon)) continue;
    const name = String(a.name || a.id || '').trim();
    if (!name) continue;
    bd = d;
    best = {
      id: String(a.id || ''),
      icao: String(a.icao || ''),
      name,
      lat: +a.lat,
      lon: +a.lon,
      water: a.type !== 'HP',
      nature: S.ctx?.aerodb?.natureOf?.(a) || null,
      elev: Number.isFinite(a.elev) ? a.elev : null,
      basulm: a.basulm || null
    };
  }
  return best;
}
/** Ouvre la fiche de l'hélistation ou du plan d'eau sans code b ({ name, lat, lon, water, nature }) dans le bloc « ad » de la feuille, à la place d'un terrain épinglé. */
export function pinBare(b) {
  hideTips();
  releaseAd();
  bareRelease();
  const title = adLabel({
      icao: '',
      name: b.name
    }) || b.name,
    pos = `${MapsRender.geoLabel(b.lat, true)} ${MapsRender.geoLabel(b.lon)}`;
  const key = `bare:${b.lat},${b.lon}`,
    A = S.ctx?.aerodb,
    // the word of AeroDB opens the line, as « Hélistation »: its first letter in capital
    kind = (k => k.charAt(0).toUpperCase() + k.slice(1))(b.water ? natureText(b.nature) || (w => w ? tt(w) : '')(A?.surfaceWord?.('water',
      'full')) : tt(TX.adHeliKind));
  openData('ad', key, title, () => b.basulm ? hydroLines({
    ...b,
    pos
  }) : `<div class="mp-ad-bare" data-ad-bare>${kind ? `<b>${esc(kind)}</b> · ` : ''}${esc(pos)}</div>${b.water ? hydroJoin(b.id) : '<div data-heli-box></div>'}`, title);
  if (!b.water) heliBlock(b, key);
}
/** Le bloc « code d'une hélistation » d'AeroDB monté dans la boîte de la fiche ouverte (clé key) ; jamais deux fois sur la même boîte. Un code connu : la fiche
 *  devient celle du terrain de ce code. Une fiche fermée ou remplacée pendant l'attente : le bloc est défait à son arrivée et ne fait rien. */
function heliBlock(b, key) {
  const box = S.dbodyEl?.querySelector('[data-heli-box]'),
    A = S.ctx?.aerodb,
    me = S;
  if (!box || typeof A?.heliportBlock !== 'function') return;
  const mine = () => S === me && S.dpanel === 'ad' && S.dkey === key;
  Promise.resolve(A.heliportBlock(box, {
    heliport: { // its position too: AeroDB links a code by the name AND the place (AeroDBHeli.samePlace, 500 m; the ergonomist, 31 Dec 2026, Bordeaux Pellegrin)
      id: b.id,
      icao: b.icao,
      name: b.name,
      lat: b.lat,
      lon: b.lon
    },
    tt,
    esc,
    onCode: r => {
      if (!mine() || !r?.code) return;
      bareRelease();
      pinAd({
        icao: String(r.code),
        name: b.name,
        lat: b.lat,
        lon: b.lon,
        type: 'HP'
      }, null, true);
    },
    // the code of the list already another record's (AeroDB, 31 Dec 2026, `code-taken`): « {code} » opens THAT record's sheet — its name and place, the code of
    // the list; a carrier without a place opens nothing (the block never calls it then)
    onOpen: r => {
      if (!mine() || !r || !Number.isFinite(+r.lat) || !Number.isFinite(+r.lon)) return;
      bareRelease();
      pinAd({
        icao: r.code ? String(r.code) : '',
        name: String(r.name || ''),
        lat: +r.lat,
        lon: +r.lon,
        type: 'HP'
      }, null, true);
    }
  })).then(h => {
    if (!h) return;
    if (!mine()) return h.dispose?.(); // la fiche a changé pendant l'attente
    bareRelease();
    S.bareBlk = h;
  }, () => {});
}
/** Défait le bloc de la fiche d'une hélistation sans code (fiche fermée, remplacée, ou devenue celle d'un code). */
export function bareRelease() {
  if (!S?.bareBlk) return;
  S.bareBlk.dispose?.();
  S.bareBlk = null;
}
/** Le toucher en (x, y) : une hélistation sans code, sa fiche (vrai) ; sinon faux. */
export function bareTap(x, y) {
  const b = bareAt(x, y);
  if (!b) return false;
  pinBare(b);
  return true;
}
