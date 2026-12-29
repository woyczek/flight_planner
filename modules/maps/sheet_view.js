// V3 maps — la feuille sous la carte (modules/maps/SPEC.md § 7) : la primitive du cadre (frame/lib/sheet.js) et ce qu'elle
// porte — la ligne d'en-tête (nue ou titrée), les puces Profil · Météo · Plan de navigation · « i », la légende, un contenu à la fois
// (profil, coupe, Couches, espaces d'un point, terrain), sa fermeture, la touche Échap, la taille arrêtée (onSettle).

import * as MCH from '../fuel/mission_chip.js'; // SOG-0617 : la puce « Mission <ID> », un seul composant avec Carburant
import {
  colOf,
  procSwatch
} from './procs.js';
import {
  S,
  keep,
  tt,
  esc,
  show,
  setPressed,
  setOff,
  isOff,
  got,
  onMission,
  setHtml
} from './state.js';
import {
  createSheet
} from '../../frame/lib/sheet.js';
import {
  TX
} from './texts.js';
import {
  schedule,
  mapSize
} from './draw.js';
import {
  frameFlight
} from './screen.js';
import {
  drawProfile,
  winSync,
  clearSel
} from './profile_view.js';
import {
  toggleModes
} from './layers.js';
import {
  hideTips
} from './tips.js';
import {
  showLv,
  closeLv
} from './lv.js';
import {
  unpinAd
} from './vfr.js';
import {
  canWeather,
  wxName,
  showWeather,
  redrawWeather,
  legendRows as weatherRows
} from './weather.js';
import {
  altsLegendRows
} from './alts.js';
import {
  altnLegendRows
} from './altn.js';
import {
  covRows
} from './coverage.js';
import {
  chooseClose,
  chooseRender
} from './choose.js';
import {
  bannerFill
} from './mission_view.js';
import {
  canNav,
  showNav
} from './nav_view.js';

/** Positions de la feuille, dans l'ordre de la primitive. */
const SHEET_POS = ['collapsed', 'default', 'expanded'];
/** Les vues que leur puce montre dans le corps de la feuille, à la place du profil : la coupe météo et le plan de navigation
 *  (SOG-0928, l'ergonome, 13 déc. 2026 : le plan est une vue de la feuille, pas un bloc sous le profil). */
const isView = k => k === 'weather' || k === 'nav';
/** La vue k a-t-elle de quoi se montrer (sa puce est active ; désactivée sinon, jamais retirée) ? */
const canView = k => k === 'weather' ? canWeather() : k === 'nav' ? canNav() : !!S.prof;
/** Pourquoi la puce de la vue k est grisée : la ligne de texte qui le dit, null sans raison à dire (l'ergonome, 14 déc. 2026 : « une puce
 *  désactivée doit dire pourquoi » ; une seule règle pour toutes les puces de vue, lue par dataHead). */
const offWhy = k => k === 'weather' ? S.route.points.length < 2 ? TX.wxOffShort : !S.ctx.weather?.grid ? TX.wxOffNone : null :
  k === 'nav' ? TX.navOff : null;
// une carte de mission n'a pas de route à elle : la météo de la route et le plan n'y ont jamais rien à montrer — leurs puces n'y sont pas
// dessinées (la règle du bouton éteint : rien à faire, pas de bouton ; le relais, 14 déc. 2026)
const NO_MISSION = new Set(['weather', 'nav']);
/** Le toucher d'une puce grisée (le relais, 14 déc. 2026 : au téléphone, une infobulle est muette) : sa cause, la phrase de son titre, par
 *  la notification flottante du cadre (une note par puce : un second toucher la remplace) ; rien sans cause écrite. */
function sayOff(k) {
  const why = offWhy(k);
  if (why) S.ctx.notify?.(tt(why), 'info', {
    key: `mp-chip-off:${k}`
  });
}
/** Le nom d'une puce, pour l'œil (title) et pour un lecteur d'écran (aria-label) ; écrit seulement s'il change. */
function chipName(b, n) {
  if (b.title !== n) b.title = n;
  if (b.getAttribute('aria-label') !== n) b.setAttribute('aria-label', n);
}
/** Le nom d'une puce de vue active. */
const VIEW_NAME = {
  profile: TX.dataProfile,
  nav: TX.navTitle
};
/** Montre la vue k (force : le geste du pilote, la lecture de la météo est refaite). */
const showView = (k, force = false) => k === 'nav' ? showNav() : showWeather(force);
/** Le dessin montré : 'weather', 'nav', 'profile' ou null (un contenu). */
const drawingShown = () => isView(S.dpanel) ? S.dpanel : !S.dpanel && S.prof ? 'profile' : null;

/** Libellé de la poignée (infobulle, lecteur d'écran) : sur une poignée nue, quel dessin c'est et le résumé du vol, puis la
 *  hauteur de la feuille et sa position. */
const gripLabel = p => `${S?.bare ? [S.bare, S.sum].filter(Boolean).join(' · ') + ' · ' : ''}${tt(TX.sheetSize)} (${tt(TX.sheetNames[Math.max(0, SHEET_POS.indexOf(p))])})`;

/** La feuille du cadre posée sur la racine (SPEC § 7.1) : position gardée le temps de la page, verrouillée sur la page de
 *  réglage, en-tête refait à chaque position atteinte, taille arrêtée (onSettle). */
export function makeSheet(el) {
  el.classList.add('f-sheet');
  sheetGestures();
  return createSheet({
    root: el,
    panel: S.dataEl,
    head: S.dheadEl,
    grip: S.gripEl,
    pos: keep.sheet,
    ignore: '[data-dclose], .mp-chips, .mp-mslot', // la puce de la mission (SOG-0617) n'est pas la feuille non plus : sinon l'appui sur elle saisit le pointeur de l'en-tête et le clic ne lui arrive jamais (à la souris)
    labels: p => gripLabel(p),
    locked: () => el.classList.contains('mp-tuning'),
    onChange: p => {
      keep.sheet = p;
      // le geste du pilote l'emporte sur le repli de place (SOG-0363) : une position prise par son geste (toucher ou glissé de la poignée, clavier) n'est plus repliée par sheetFit ; elle est
      // oubliée quand il replie lui-même la feuille, ou quand le code la replie (le suivi du vol qui se déplie)
      const byUser = performance.now() - (S.sheetGestureAt || 0) < 400;
      if (byUser) S.sheetUser = p !== 'collapsed' ? userSize() :
        null; // la fenêtre où il l'a ouverte : son geste vaut pour cette fenêtre, pas pour une autre (le téléphone qui tourne, une vraie réduction)
      else if (p === 'collapsed') S.sheetUser = null;
      S.sheetBusyAt = performance
        .now(); // la taille de la feuille (et de la carte) va changer en plusieurs temps : draw() ne relit pas les données pour chacun (SOG-0185, D146)
      dataHead(); // nue sur un dessin à la position par défaut seulement
      S.notesBtn?.setAttribute('aria-pressed', String(p ===
        'expanded')); // le bouton des notes : pressé tant que la feuille est agrandie
      S.onSheetPos?.(p); // le suivi du vol se replie quand le volet s'ouvre (SOG-0363)
    },
    onSettle: onSheetSettled
  });
}
/** De combien la hauteur de la fenêtre peut changer, sans geste du pilote, sans que son geste sur la feuille cesse de valoir : la barre d'adresse (et la barre d'outils) d'un navigateur de téléphone qui se montre ou se
 *  cache change la hauteur de 50 à 100 px environ sans que le pilote ait rien fait (SOG-0416 : son volet se serait replié de nouveau) ; une vraie réduction (le clavier : 250 px et plus) est un autre cas. */
const BROWSER_BAR_PX = 100;
/** La fenêtre telle que le geste du pilote la voit : largeur et hauteur (l'orientation en découle). */
const userSize = () => ({
  w: innerWidth,
  h: innerHeight
});
/** Le pilote a-t-il ouvert la feuille dans une fenêtre qui est encore la même ? Même largeur, même orientation et une hauteur qui n'a changé que de BROWSER_BAR_PX au plus ; sinon son geste ne vaut plus : la
 *  règle de place s'applique de nouveau (SOG-0416). */
const userKept = () => {
  const u = S.sheetUser;
  return !!u && u.w === innerWidth && (u.h > u.w) === (innerHeight > innerWidth) && Math.abs(u.h - innerHeight) <= BROWSER_BAR_PX;
};
/** Le moment du dernier geste du pilote sur la poignée ou l'en-tête de la feuille (relâcher, clic, clavier), pris AVANT que la feuille ne change de position (SOG-0363). Posé par makeSheet, une fois par montage. */
function sheetGestures() {
  const mark = e => {
    // les puces d'espaces et la croix sont dans l'en-tête mais ne sont pas la feuille (le `ignore` de createSheet) : leur clic n'est pas un geste sur elle — sinon, juste avant un changement de fenêtre,
    // la position que le code prend d'elle-même passait pour celle du pilote (D4 : la puce « météo », puis 390 × 520)
    if (S && !e.target.closest?.('[data-dclose], .mp-chips, .mp-mslot')) S.sheetGestureAt = performance.now();
  };
  for (const el of [S.dheadEl, S.gripEl])
    for (const t of ['pointerup', 'click', 'keydown']) el?.addEventListener(t, mark, true);
}
/** Ce que la tête pleine (son titre, ses puces de 44 px) a de plus que la tête nue de la position normale, lu sur une copie vide hors du flux (sa hauteur est
 *  celle de sa règle, pas celle de ses enfants) ; 0 quand la tête n'est pas nue. */
function headGrowth() {
  const h = S.dheadEl;
  if (!h?.classList.contains('f-sheet-head-bare')) return 0;
  const k = h.cloneNode(false);
  k.classList.remove('f-sheet-head-bare');
  k.setAttribute('aria-hidden', 'true');
  k.style.cssText = 'position:absolute;visibility:hidden;left:0;right:0';
  h.after(k);
  const d = k.offsetHeight - h.offsetHeight;
  k.remove();
  return Math.max(0, d);
}
/** La hauteur de la boîte des notes telle qu'elle se montre dans la feuille agrandie (son plafond compris), lue sur une copie hors du flux, ni vue ni lue à voix haute :
 *  la boîte est cachée aux autres positions et n'est pas touchée (D250 : rien n'y change tant que son texte ne change pas) ; 0 sans note, ou quand la feuille montre une
 *  fiche (les notes n'y sont pas). */
function notesHeight() {
  const n = S.notesEl;
  if (!n?.childElementCount || S.dataEl.dataset.card === '1') return 0;
  const k = n.cloneNode(true);
  k.removeAttribute('aria-live');
  k.setAttribute('aria-hidden', 'true');
  k.style.cssText = 'display:block;position:absolute;visibility:hidden;left:0;right:0';
  n.after(k);
  const h = k.offsetHeight;
  k.remove();
  return h;
}
/** Le bouton « Notes » de l'en-tête (l'ergonome, 24 déc. 2026 : « un contenu qui ne s'atteint que par un glisser que rien n'annonce n'est pas atteignable ») : là seulement
 *  quand la feuille a des notes, nommé de leur nombre (« Notes : n ») ; puis la hauteur agrandie, qui les suit. */
export function notesChip() {
  const b = S?.notesBtn;
  if (!b) return;
  const n = S.notesEl.childElementCount,
    label = tt(TX.notesN, {
      n
    });
  b.hidden = !n;
  if (b.getAttribute('aria-label') !== label) b.setAttribute('aria-label', label), b.title = label;
  sheetFit();
}
/** Jetons de hauteur de la feuille que sheetFit pose sur la racine. */
const FIT_KEYS = ['--f-sheet-default', '--f-sheet-default-min', '--f-sheet-expanded', '--f-sheet-expanded-min'];
/** Longueur d'un jeton de la feuille : « 35% » une part de h, « 170px » des pixels (la lecture de frame/lib/sheet.js). */
const tokLen = (v, h) => String(v).includes('%') ? (parseFloat(v) || 0) * h / 100 : parseFloat(v) || 0;
/** Un téléphone en portrait montre la liste des espaces d'un point (SOG-0364) : la feuille y grandit avec son contenu jusqu'à la moitié de la vue (la ligne du suivi du vol en moins), la pile en haut, la fiche dessous. */
const lvOnPhone = () => innerWidth < 1000 && innerHeight > innerWidth && S.dpanel === 'lv';
const followRoom = () => S.followEl && !S.followEl.hidden && innerWidth < 1000 && !isLand() ? S.followEl.offsetHeight : 0;
/** Le paysage d'un téléphone (html.f-land, posé par le cadre) : la feuille y est une colonne à droite de la carte. */
const isLand = () => document.documentElement.classList.contains('f-land');
/** SOG-0843 (paysage, le choix (b) de l'ergonome, 09/12) : en paysage, un vol démarré dont le suivi a quelque chose à dire fait du suivi le
 *  contenu AU REPOS de la feuille (la colonne que le cadre range déjà à droite, ses largeurs, sa poignée) : aucune seconde colonne. Ce qui
 *  ouvrait la feuille (Couches, la fiche d'un objet touché, le profil ou la météo par leur puce) prend la colonne le temps de sa lecture,
 *  « × » la rend au vol ; une chose à la fois. Sans vol démarré, et en portrait, rien ne change. */
export const landFollow = () => isLand() && !!S?.followEl && !S.followEl.hidden;
/** Le suivi à sa place : dans la feuille (sous sa ligne d'en-tête) en paysage, sinon à côté de la carte ; puis la feuille suit (dataHead). */
export function landSync() {
  const el = S?.followEl;
  if (!el || !S.dataEl || !S.dheadEl) return;
  if (isLand()) {
    if (el.previousElementSibling !== S.dheadEl) S.dheadEl.after(el);
  } else {
    const main = S.el.querySelector('.mp-main');
    if (main && el.parentNode !== main) main.append(el);
    S.landProfile = false;
  }
  dataHead();
}
/** La hauteur de ce que la feuille montre (SPEC § 7.1, sixième lecture) : jamais plus haute que son contenu ni que la moitié de la
 *  vue, la carte prend le reste. Un dessin (profil, coupe) remplit le corps, la position agrandie à la moitié de la vue ; un contenu
 *  fait de la position agrandie son en-tête et sa propre hauteur, plafonnée, et de la normale la plus petite de celle du cadre et
 *  de celle-là. Jetons posés en pixels sur la racine, écrits seulement s'ils changent ; retirés en colonne (paysage) et sur la page
 *  de réglage. */
export function sheetFit() {
  const root = S?.dataEl?.parentElement;
  if (!root || !S.sh) return;
  const st = root.style,
    put = (k, v) => {
      if (st.getPropertyValue(k) !== v) {
        v ? st.setProperty(k, v) : st.removeProperty(k);
        S.sheetBusyAt = performance
          .now(); // un jeton de hauteur change : la feuille, et la carte avec elle, vont changer de taille (D146 : la marque venait trop tard, à la fin du premier changement)
      }
    };
  if (document.documentElement.classList.contains('f-land') || root.classList.contains('mp-tuning')) {
    for (const k of FIT_KEYS) put(k, '');
    return;
  }
  const cs = getComputedStyle(root),
    vh = root.clientHeight - (parseFloat(cs.paddingTop) || 0) - (parseFloat(cs.paddingBottom) || 0);
  // un contenu replié n'a pas de boîte : sa hauteur se lit quand il se voit
  if (!(vh > 0) || (S.dpanel && !isView(S.dpanel) && S.sh.pos === 'collapsed')) return;
  // la normale du cadre (35 % au-delà de 760 px, 30 % sinon, 170 px au moins), lue avant que sheetFit ne pose la sienne
  if (!st.getPropertyValue('--f-sheet-default')) S.sheetTok = {
    def: cs.getPropertyValue('--f-sheet-default').trim(),
    min: cs.getPropertyValue('--f-sheet-default-min').trim()
  };
  // la carte garde au moins la MOITIÉ de la hauteur utile (SOG-0363) : le suivi du vol (sa ligne) fait partie de ce qui n'est pas la carte
  const half = Math.max(0, Math.round(vh / 2) - followRoom()),
    nh = notesHeight();
  let exp = half;
  if (S.dpanel && !isView(S.dpanel)) { // une vue (la météo, le plan) a les hauteurs d'un dessin
    const r = document.createRange(),
      b = getComputedStyle(S.dbodyEl),
      panelTop = parseFloat(getComputedStyle(S.dataEl).borderTopWidth) || 0;
    r.selectNodeContents(S.dbodyEl);
    const own = r.getBoundingClientRect().height + (parseFloat(b.paddingTop) || 0) + (parseFloat(b.paddingBottom) || 0);
    exp = Math.min(half, Math.ceil(S.dheadEl.offsetHeight + panelTop + own) + (lvOnPhone() ? 12 :
      0
    )); // la liste des espaces sur un téléphone : sa dernière ligne ne touche pas le bord (bordures de la feuille et de la liste, SOG-0364)
  }
  // le bandeau de l'espace choisi (SOG-0790), une ligne au-dessus du tracé : la feuille grandit d'autant, la carte cède la hauteur ;
  // à la moitié de la vue (le plafond), c'est le tracé qui cède sa ligne
  const band = drawingShown() === 'profile' && S.selEl && !S.selEl.hidden ? S.selEl.offsetHeight + (parseFloat(getComputedStyle(S.selEl)
    .marginBottom) || 0) : 0;
  if (band && !S.dpanel) exp = Math.min(half, exp + band);
  let def = Math.min(Math.round(Math.max(tokLen(S.sheetTok?.def || '30%', vh), tokLen(S.sheetTok?.min || '170px', vh))) + band, exp);
  // un téléphone : le dessin (le profil, la coupe) garde 180 px de hauteur lisible, sinon il ne s'ouvre pas (SOG-0363) — la carte garde sa moitié, la place du dessin est ce qui reste
  if (innerWidth < 1000 && innerHeight > innerWidth && drawingShown()) { // un téléphone en portrait (en paysage la feuille est une colonne)
    const need = S.dheadEl.offsetHeight + 184 + band; // 180 px de dessin, et les bordures (et le bandeau de l'espace choisi)
    if (exp >= need) def = Math.max(def, need);
    else if (S.sh.pos !== 'collapsed' && !userKept()) queueMicrotask(() => S?.sh.pos !== 'collapsed' && !userKept() && S.sh.set(
      'collapsed', true)); // le geste du pilote l'emporte
  }
  if (
    lvOnPhone()
  ) { // les espaces d'un point sur un téléphone : normale = le contenu (les 80 % de la moitié s'il la dépasse), agrandie = la moitié de la vue : deux positions distinctes (SOG-0364)
    def = exp < half - 2 ? exp : Math.round(half * .8);
    exp = half;
  }
  // le dessin seul (le profil) avec des notes : agrandie = la normale + ce qu'ajoute la tête pleine (nue à la position normale) + la boîte des notes, jamais plus
  // que la moitié de la vue : le profil garde sa hauteur, les notes dessous (l'ergonome, 24 et 29 déc. 2026 : 301 px au lieu de 365 à 390) ; sans note, la moitié,
  // comme avant. La normale est celle de la position normale (S.defRest) : agrandie, la tête n'est plus nue et la règle des 180 px du dessin la relèverait
  if (S.sh.pos === 'default') S.defRest = [vh, def + headGrowth()]; // gardée pour CETTE hauteur de vue (un téléphone qui tourne la relit)
  if (nh && !S.dpanel) exp = Math.min(half, (S.defRest?.[0] === vh ? S.defRest[1] : def) + nh);
  put('--f-sheet-expanded', `${exp}px`);
  put('--f-sheet-expanded-min', '0px');
  put('--f-sheet-default', `${def}px`);
  put('--f-sheet-default-min', '0px');
}
/** La hauteur du corps à la position de la feuille (par défaut : le jeton du cadre, 35 % au-delà de 760 px, 30 % sinon, 170 px au moins ; agrandie : la moitié de la vue) moins l'en-tête : la place
 *  qu'un contenu qui se dessine à l'échelle de sa feuille (les espaces d'un point) peut prendre, SANS dépendre de la hauteur que la feuille a prise en s'ajustant à ce
 *  même contenu (SOG-0307 : le graphique se dessinait à la hauteur du corps moins 16 px, la feuille se réduisait au graphique, la taille arrêtée le redessinait 13 px
 *  plus petit, et ainsi de suite jusqu'au plancher, une carte redessinée à chaque pas). 0 tant que le jeton n'est pas lu, en colonne (paysage) et sur la page de réglage :
 *  l'appelant garde alors la hauteur du corps. */
export function bodyRoom() {
  const root = S?.dataEl?.parentElement;
  if (!root || !S.sheetTok || document.documentElement.classList.contains('f-land') || root.classList.contains('mp-tuning')) return 0;
  const cs = getComputedStyle(root),
    vh = root.clientHeight - (parseFloat(cs.paddingTop) || 0) - (parseFloat(cs.paddingBottom) || 0);
  if (!(vh > 0)) return 0;
  // normale : le jeton du cadre ; agrandie : la moitié de la vue (le plafond de sheetFit) ; l'une et l'autre ne dépendent pas du contenu
  const def = lvOnPhone() ? Math.max(0, Math.round(vh / 2) - followRoom()) : S.sh.pos === 'expanded' ? Math.round(vh / 2) : Math.round(Math
    .max(tokLen(S.sheetTok.def || '30%', vh), tokLen(S.sheetTok
      .min || '170px', vh)));
  // ce que la feuille met autour du corps (la poignée, l'en-tête, les bordures) : mesuré, il ne dépend pas du contenu
  const chrome = S.dataEl.getBoundingClientRect().height - S.dbodyEl.getBoundingClientRect().height;
  return S.dbodyEl.clientHeight > 0 && chrome >= 0 ? Math.max(0, def - chrome) : 0;
}
/** Taille arrêtée de la feuille et de la carte (fin d'un glissement, rotation, plein écran, volet) : le fond MapLibre reprend
 *  la taille du cadre, la route est recadrée tant que l'utilisateur n'a pas bougé la carte, tout est redessiné (SPEC § 7.5) ;
 *  rien si les tailles sont celles du dernier passage. */
function onSheetSettled() {
  if (!S) return;
  S.sheetBusyAt = 0; // la taille est arrêtée : le prochain dessin relit si la vue sort de ce qui est lu
  sheetFit(); // une vue d'une autre taille : la moitié change (un jeton changé relance la feuille, puis ce passage)
  fitTitle(); // une autre largeur : le titre reprend ses éléments, ou en perd (SOG-0792)
  S.baseNote?.
    (); // la feuille agrandie montre les notes (le bloc de la base y est) : la note flottante se retire ; réduite, elle revient dite une fois
  S.onSheetPos?.(S.sh.pos); // le volet ouvert (par un geste ou par le code) : le suivi du vol se replie (SOG-0363)
  const key = [S.box, S.dbodyEl, S.profBox].map(e => `${e.clientWidth}x${e.clientHeight}`).join(' ') +
    ` ${S.sh.pos} ${document.documentElement.classList.contains('f-land')}`;
  if (key === S.settledKey) return;
  S.settledKey = key;
  mapSize();
  // le suivi garde la vue (SOG-0633 : jamais de zoom) : un changement de taille (à 390 la ligne du suivi apparaît et la carte perd 8 px) ne recadre pas le vol sous lui
  if (S.map && S.fit && !S.userMoved && !S.follow && S.route.points.length) frameFlight(false);
  schedule();
  dataHead();
  drawProfile();
  if (S.dpanel === 'lv') showLv();
  else redrawSheet();
}

// ---------------------------------------------------------------- légende
/** Lignes de la légende du dessin montré : ce qui est réellement dessiné, avec son symbole (SPEC § 7.3) — pour le profil,
 *  geo.drawn de la coupe et ce que la feuille ajoute ; pour la coupe, la légende qu'Atmosphère rend. [[symbole, texte]]. */
function legendRows(view) {
  if (view === 'weather') return weatherRows();
  if (view === 'nav') return []; // le plan a sa légende à lui (.f-dl), sous le tableau
  // la lecture partielle se dit, jamais un blanc muet : cochée (ce que dessinent les données lues), ou imposée à une vue trop large
  const corr = +S.data?.corridor > 0 ? [
    [`<i class="mp-lg-sw mp-lg-dash" style="--c:${MapsRender.palette(!!S.theme?.dark).plan}"></i>`, esc(tt(S.profile?.corridorNm > 0 ? TX.lgCorr : TX.lgCorrWide))]
  ] : [];
  return legendOf(view).concat(corr); // la trajectoire prévue reste la première ligne
}
/** La légende d'une carte de mission (SOG-0137) : la route, chaque sorte de zone et chaque rôle de point qui sont dessinés. */
function missionLegend(sw) {
  const M = S.mission;
  if (!(onMission() || S.missionAside) || !M) return []; // une carte de mission, ou la mission d'un vol en surimpression de la vue vol
  const P = MapsRender.palette(!!S.theme?.dark),
    rows = [],
    kinds = [...new Set(M.zones.map(z => z.kind))],
    roles = [...new Set((S.missionPts || []).map(p => p.sub).filter(Boolean))];
  const KEY = {
    search: 'missionSearch',
    exclusion: 'missionExclusion',
    mission: 'missionZone'
  };
  for (const k of kinds) rows.push([sw('band', (P[KEY[k] || 'missionZone'] || [])[0] || ''), esc(tt(TX.mKinds[k] || TX.mKinds.mission))]);
  for (const r of roles) rows.push([sw('diamond', S.theme?.fg), esc(r)]);
  return rows;
}
/** Le groupe « Procédures » de la légende (l'ergonome, 20 déc. 2026, table validée ; alpha 7, « Légende obligatoire ») : son titre, puis une ligne par marque que la Carte
 *  DESSINE dans la vue (S.lgProc, procs.js procMarks, à chaque dessin) — le trait plein des procédures du vol, les tiretés, l'approche interrompue, le vecteur de seuil
 *  d'une piste choisie, celui d'une autre — puis les contraintes du profil (lgCons) ; six lignes au plus. Les échantillons sont des canevas peints par les peintres de la
 *  Carte (paintLegend, procs.js procSwatch). Rien sans marque dessinée. */
function procLegend(sw) {
  const on = S.lgProc || new Set(),
    cap = s => s.charAt(0).toUpperCase() + s.slice(1),
    cv = k => `<canvas class="mp-lg-sw" data-lgproc="${k}" aria-hidden="true"></canvas>`,
    rows = [
      ['solid', `${tt(TX.chFam.sid)} · ${tt(TX.chFam.star)} · ${tt(TX.chFam.app)}`],
      ['dash', tt(TX.lgProcDash)],
      ['missed', cap(tt(TX.procMissed))],
      ['rwChosen', tt(TX.lgRwChosen)],
      ['rwOther', tt(TX.lgRwOther)]
    ].filter(([k]) => on.has(k)).map(([k, t]) => [cv(k), esc(t)]);
  if (S.lgCons) rows.push([sw('cons', colOf('app')), esc(tt(TX.lgCons))]);
  return rows.length ? [
    ['', `<b>${esc(tt(TX.gToProcs))}</b>`], ...rows
  ] : [];
}
/** Peindre les échantillons des procédures de la légende écrite (procLegend) : chacun par le peintre de sa marque. */
function paintLegend() {
  const dpr = window.devicePixelRatio || 1;
  for (const cv of S.legendEl?.querySelectorAll('canvas[data-lgproc]') || []) {
    const w = 26,
      h = 12;
    cv.width = w * dpr;
    cv.height = h * dpr;
    cv.style.width = `${w}px`;
    cv.style.height = `${h}px`;
    const ctx = cv.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    procSwatch(ctx, w, h, cv.dataset.lgproc);
  }
}
/** Les lignes de la légende hors lecture partielle. */
function legendOf(view) {
  const sw = (k, c = '') => `<i class="mp-lg-sw mp-lg-${k}" style="--c:${c}"></i>`,
    d = S.geo?.drawn,
    // couche « Procédures » : une ligne par niveau, seulement quand elle est montrée (« périmé » s'écrit en toutes lettres : aucune ligne de signe à expliquer, SOG-0602)
    cov = covRows(sw);
  const mis = missionLegend(sw).concat(altsLegendRows(),
    altnLegendRows()); // les itinéraires proposés par Carburant (SOG-0134), quand ils sont dessinés
  if (!d) return mis.concat(cov);
  const rows = [].concat(mis);
  const P = MapsRender.palette(!!S.theme?.dark); // la palette de la Carte (§ 10.29 f)
  if (d.plan) rows.push([sw('line', P.plan), esc(tt(TX.lgPlan))]);
  if (d.tocTod) rows.push([sw('diamond', P.plan), esc(tt(TX.lgToc))]);
  // le détail de la phrase « trajectoire verticale estimée » des notes (une ligne dans les notes, son détail ici)
  const pn = window.MapsProfile?.planNote(S.prof);
  if (d.plan && pn) rows.push([sw('diamond', P.plan), esc(tt(pn === 'rates' ? TX.lgPlanRates : TX.lgPlanStd))]);
  if (S.route?.direct) rows.push([sw('dashdot', P.plan), esc(tt(TX
    .lgDirect))]); // la route n'est que la ligne droite départ → arrivée (trait tiret-point de la carte)
  if (d.terrain) rows.push([sw('relief', P.terrain), esc(tt(TX.lgTerrain))]);
  if (d.mora) rows.push([sw('dash', P.mora), esc(tt(TX.lgMora))]);
  // SOG-0797 : « #ctl », un espace contrôlé sans type (jamais « CTA ») ; un type non écrit (« OTHER »), la ligne sans mot de type
  for (const [type, col] of d.zones) rows.push([sw('band', col), type === '#ctl' ? esc(tt(TX.lgControlled)) : `${type ? `<b>${esc(type)}</b> ` : ''}${esc(
    tt(TX.lgZone))}`]);
  if (d.marks) rows.push([sw('vdash', S.theme?.fg), esc(tt(TX.lgPoints))]);
  if (S.lgFixes) rows.push([sw('tri', S.theme?.fg), esc(tt(TX.lgFixes))]);
  return rows.concat(procLegend(sw), cov);
}
/** Puce « i » et panneau de légende : la puce est toujours là, désactivée tant que le dessin n'a pas de légende ; le panneau
 *  couvre le dessin ; écrits seulement s'ils changent. */
export function legendSync() {
  if (!S?.legendBtn) return;
  // « i » donne la légende de la vue montrée (le relais, 14 déc. 2026) : celle du plan est sous son tableau, la puce y mène (navLegend)
  const view = drawingShown(),
    rows = view ? legendRows(view) : [],
    can = rows.length > 0 || view === 'nav',
    on = !!S.legend && rows.length > 0,
    html = on ? `<ul>${rows.map(([k, t]) => `<li>${k}<span>${t}</span></li>`).join('')}</ul>` : '';
  setOff(S.legendBtn, !can);
  chipName(S.legendBtn, tt(TX.legend));
  setPressed(S.legendBtn, on);
  show(S.legendEl, on);
  if (setHtml(S.legendEl, html)) paintLegend();
}

// ---------------------------------------------------------------- en-tête et contenus
/** En-tête de la feuille (SPEC § 7.2) : nu (poignée et puces) devant un dessin à la position par défaut hors colonne paysage,
 *  titré sinon ; les trois puces devant un dessin, la croix devant un contenu ; la feuille absente sans profil ni contenu.
 *  Écrit seulement ce qui change. */
/** SOG-0792 (l'ergonome) : le titre du volet ne se coupe pas — trop long pour sa ligne, il perd ses derniers éléments (« · »), jamais
 *  « … » ; le titre entier reste dans son infobulle. Écrit seulement s'il change ; une ligne sans largeur (cachée) garde le titre entier. */
function fitTitle(again = true) {
  const el = S?.dtitleEl;
  if (!el) return;
  // mesuré encore à l'image suivante, la ligne posée : un titre mesuré pendant un état passager de la ligne (une puce encore là, le contenu qui change dans la même
  // tâche) restait coupé alors que sa place revenait (l'ergonome, 20 déc. 2026 : « LFXA » seul au retour de Couches, la place de « · Grand Terrain Inventé » libre)
  const me = S;
  if (again && !me.titleFit) me.titleFit = requestAnimationFrame(() => {
    me.titleFit = 0;
    if (S === me) fitTitle(false);
  });
  const full = el.dataset.full || '',
    parts = full.split(' · '),
    put = t => {
      if (el.textContent !== t) el.textContent = t;
    };
  put(full);
  if (!(el.clientWidth > 0)) return;
  for (let n = parts.length - 1; n >= 1 && el.scrollWidth > el.clientWidth + 1; n--) put(parts.slice(0, n).join(' · '));
}
export function dataHead() {
  if (!S?.dataEl) return;
  const view = drawingShown(),
    wx = view === 'weather',
    nv = view === 'nav',
    // rien à montrer (pas de vol, mission sans carte) : la feuille reste pour Couches, dont le bouton est sur sa ligne, réduite à
    // cette ligne ; une carte dont le profil n'est pas encore là garde la règle d'avant (la feuille vient avec lui)
    // un vol dont la coupe est en route (deux points au moins, pas une carte de mission) : la feuille a sa hauteur dès l'ouverture,
    // la carte ne change pas de taille quand la coupe arrive (SPEC § 5, une ouverture, une image)
    coming = !S.prof && !S.missionId && (S.route?.points?.length || 0) >= 2,
    bareBox = !S.boxOn && !S.dpanel && !S.prof && !coming && !!S.layersBtn && !S.layersBtn.hidden,
    has = !!S.dpanel || !!S.prof || coming || bareBox,
    // SOG-0843 (paysage) : la colonne montre le vol au repos ; le profil choisi par sa puce, la météo ou un contenu la prennent, « × » la rend
    lf = landFollow(),
    rest = lf && !S.dpanel && !S.landProfile,
    bare = rest ? 'flight' : view && keep.sheet === 'default' && !document.documentElement.classList.contains('f-land') ? wx ? wxName() :
    tt(nv ? TX.navTitle : TX
      .dataProfile) : '',
    own = !!S.dpanel && !isView(S.dpanel), // contenu ouvert par openData : son titre
    lay = S.dpanel === 'layers', // « Couches · <vol> » : le contexte comme le profil
    // la lecture autour du vol seulement : dernier élément du titre de Couches (la case cochée le redit en tête du volet), et son infobulle
    corr = lay && S.profile?.corridorNm > 0 ? tt(TX.ttlCorr) : '',
    // « Couches · FL260 · 333 NM · autour du vol » : la lecture autour du vol seulement se lit dans le titre du volet
    title = own && !lay ? S.dtitle : [lay ? S.dtitle : tt(wx ? TX.ttlWeather : nv ? TX.navTitle : TX.ttlProfile), lay && onMission() ? '' :
      S.sum, corr
    ]
    .filter(Boolean).join(' · '),
    tip = own && !lay ? S.dlabel : [lay ? S.dlabel : wx || nv ? S.dlabel : tt(TX.dataProfile), S.sumTip, corr].filter(Boolean).join(' · ');
  show(S.dataEl, has);
  // en paysage la feuille est une colonne sans position réduite : rien à faire
  const empty = bareBox && !document.documentElement.classList.contains('f-land');
  if (S.sh && empty !== !!S.shEmpty) {
    if (empty && S.sh.pos !== 'collapsed') S.sh.set('collapsed', true);
    else if (!empty && S.sh.pos === 'collapsed') S.sh.set('default', true); // le profil arrive : sa hauteur revient
    S.shEmpty = empty;
  }
  setPressed(S.layersBtn, lay);
  // SOG-0617 : la puce « Mission <ID> » du vol (celle de Carburant) dans la ligne d'en-tête ; rien sans mission au vol ; le balisage est produit avec sa valeur par chipHtml, écrit seulement s'il change
  if (S.mslotEl) {
    const chip = MCH.chipHtml(tt, S.route?.flight?.mission, {
      action: 'mission',
      away: true
    });
    if (S.mchipHtml !== chip) {
      S.mchipHtml = chip;
      S.mslotEl.innerHTML = chip;
    }
  }
  if (S.bare !== bare) {
    S.bare = bare;
    S.dheadEl.classList.toggle('f-sheet-head-bare', !!bare);
  }
  const label = gripLabel(keep.sheet);
  if (S.gripEl.title !== label) S.gripEl.title = label;
  if (S.gripEl.getAttribute('aria-label') !== label) S.gripEl.setAttribute('aria-label', label);
  S.dtitleEl.dataset.full = bare ? '' : title;
  fitTitle();
  if (S.dtitleEl.title !== (bare ? '' : tip)) S.dtitleEl.title = bare ? '' : tip;
  show(S.dcloseEl, own || (lf && !rest));
  if (S.followEl && S.followEl.classList.contains('mp-fl-away') !== (lf && !rest)) S.followEl.classList.toggle('mp-fl-away', lf && !rest);
  if (!S.dpanel) show(S.dprofEl, !rest);
  // la fiche d'un espace (« n espaces sur ce point ») est une vue du profil, pas des Couches (SOG-0185) : les puces du dessin restent dans la ligne, celle du profil
  // pressée, et le titre et la croix sont ceux de la fiche ; les autres contenus (Couches, terrain, choix) gardent leur ligne titrée
  const lvView = S.dpanel === 'lv';
  show(S.segEl, !own || lvView);
  for (const b of S.segBtns) {
    // la fiche garde la puce du profil seule : le titre prend la place des autres, qui reviennent à la fermeture ; une carte de mission n'a
    // ni la météo de la route ni le plan (NO_MISSION)
    show(b, (!lvView || b.dataset.view === 'profile') && !(onMission() && NO_MISSION.has(b.dataset.view)));
    setPressed(b, rest ? false : lvView ? b.dataset.view === 'profile' : b.dataset.view === (isView(S.dpanel) ? S.dpanel : 'profile'));
    // jamais retirée : grisée sans objet, et elle dit pourquoi (offWhy), dans son titre et, touchée, par une notification (sayOff) ; active,
    // son nom — celui de la météo suit la prévision lue
    // (« · AROME 12 h »)
    const off = !canView(b.dataset.view),
      why = off ? offWhy(b.dataset.view) : null;
    setOff(b, off);
    chipName(b, why ? tt(why) : b.dataset.view === 'weather' ? wxName() : tt(VIEW_NAME[b.dataset.view] || TX.dataProfile));
  }
  if (S.legendBtn) show(S.legendBtn, !lvView);
  legendSync();
  winSync();
}
/** Ouvre ou remplace le contenu de la feuille (SPEC § 7.4) : une autre clé ouvre un contenu neuf (en haut), la même le
 *  redessine (défilement gardé, et ce que le pilote a déplié : un bloc `details` portant `data-keep="nom"`, ouvert, le reste, SOG-0804) ;
 *  build(w, h, el) rend le HTML (écrit seulement s'il change) ou dessine dans el. Un contenu neuf ouvre une feuille repliée à
 *  sa position par défaut, sans glissement. */
export function openData(kind, key, title, build, label = title) {
  const fresh = S.dkey !== key;
  if (fresh) hideTips(); // un contenu neuf prend la place de l'infobulle de la carte (SOG-0192)
  if (fresh && S.sh.pos === 'collapsed') S.sh.set('default', true);
  S.dpanel = kind;
  S.dkey = key;
  S.dtitle = title;
  S.dlabel = label;
  show(S.dprofEl, false);
  show(S.dbodyEl, true);
  if (S.dbodyEl.dataset.kind !== kind) S.dbodyEl.dataset.kind = kind;
  if (S.dbodyEl.getAttribute('aria-label') !== label) S.dbodyEl.setAttribute('aria-label', label);
  if (fresh) {
    S.dhtml = '';
    S.dbodyEl.textContent = '';
  }
  dataHead(); // d'abord : la ligne nue ou titrée fixe la hauteur que le contenu va prendre
  const w0 = S.dbodyEl.clientWidth || 360,
    h0 = S.dbodyEl.clientHeight || 200,
    put = (w, h) => {
      const html = build(w, h, S.dbodyEl);
      if (typeof html !== 'string') S.dhtml = null; // le constructeur a dessiné lui-même dans la zone
      else if (S.dhtml !== html) {
        // SOG-0804 (l'ergonome) : le même contenu réécrit (une autre taille, l'écran tourné) garde ce que le pilote a déplié — un
        // repli sans geste du pilote est un état perdu ; un contenu neuf part replié
        const open = fresh ? null : new Set([...S.dbodyEl.querySelectorAll('details[data-keep][open]')].map(d => d.dataset.keep));
        S.dhtml = html;
        S.dbodyEl.innerHTML = html;
        if (open?.size)
          for (const d of S.dbodyEl.querySelectorAll('details[data-keep]'))
            if (open.has(d.dataset.keep)) d.open = true;
      }
    };
  put(w0, h0);
  if (fresh) S.dbodyEl.scrollTop = 0;
  sheetFit(); // la feuille prend la hauteur du contenu, plafonnée
  // la feuille a sa hauteur : si le corps n'a plus la taille avec laquelle le contenu a été construit (il venait d'apparaître : 0 × 0), il est refait tout de suite à la bonne,
  // dans la même image — sinon un second dessin, à l'arrêt de la feuille, remplaçait le premier de quelques centaines de ms plus tard (SOG-0185 : « ça clignote »)
  const w1 = S.dbodyEl.clientWidth,
    h1 = S.dbodyEl.clientHeight;
  if (fresh && w1 && h1 && (w1 !== w0 || h1 !== h0)) put(w1, h1);
  legendSync();
  winSync();
}
/** Contenu fermé (kind : seulement s'il est de ce genre) ; le profil revient, redessiné à sa taille — ou la coupe, si c'est
 *  elle que l'utilisateur avait choisie avant d'ouvrir ce contenu. */
export function endData(kind = null) {
  if (!S?.dpanel || (kind && S.dpanel !== kind)) return;
  const back = !isView(S.dpanel) && isView(keep.view) && canView(keep.view);
  S.dpanel = null;
  S.dkey = null;
  S.dhtml = '';
  if (S.dataEl) S.dataEl.dataset.card = '0'; // les notes reviennent (SOG-0364)
  if (S.lvFrom) { // la fiche d'un espace avait agrandi la feuille (téléphone) : elle reprend sa place (SOG-0364)
    const from = S.lvFrom;
    S.lvFrom = null;
    if (S.sh && S.sh.pos !== from) S.sh.set(from, true);
  }
  if (back) return showView(keep.view);
  show(S.dbodyEl, false);
  S.dbodyEl.textContent = '';
  show(S.dprofEl, true);
  sheetFit(); // le dessin revient : la feuille reprend ses hauteurs de dessin
  drawProfile();
  dataHead();
}
/** Fermeture voulue (✕, Échap) : le contenu quel qu'il soit ; la coupe ferme sur le profil (et le choix suit). */
export function closeData() {
  if (landFollow()) { // SOG-0843 (paysage) : « × » rend la colonne au vol, quoi qu'elle montrait
    S.landProfile = false;
    if (!S.dpanel && !S.vfrPin) return dataHead();
  }
  if (S.dpanel === 'choose') return chooseClose(); // ✕ ou Échap : comme « Terminer », la seule sortie du volet
  if (S.dpanel === 'ad' || S.vfrPin) return unpinAd();
  if (isView(S.dpanel)) keep.view = 'profile';
  endData();
}
/** Dessin de la feuille redessiné sans relecture (taille, curseur, design) : la coupe si elle est montrée. */
export function redrawSheet() {
  if (S?.dpanel === 'choose') chooseRender(); // les teintes suivent le jour ou la nuit
  if (S?.dpanel === 'weather') redrawWeather();
}
/** Le vol a changé ou la feuille revient : la vue suit le choix « Profil · Météo · Plan » (jamais rejoué sur une feuille repliée) ;
 *  la vue montrée est redessinée avec le vol lu. */
export function syncView() {
  const k = isView(S.dpanel) ? S.dpanel : keep.view;
  if (!isView(k)) return dataHead();
  if (!canView(k)) {
    if (S.dpanel === k) endData(k);
    return dataHead();
  }
  if (S.dpanel === k) showView(k);
  else if (!S.dpanel && S.sh.pos !== 'collapsed') showView(k);
  else {
    if (!S.dpanel) keep.view = 'profile';
    dataHead();
  }
}
/** Échap (SPEC § 4) : ferme une chose par appui, la plus proche d'abord — la légende, le panneau des modes, le contenu de la
 *  feuille, la carte d'un point, le « + » armé, le mode Édition ; vrai si quelque chose l'a été. */
export function escapeKey() {
  const E = got('edit');
  if (S.mbarAsk) { // la question d'abandon de la mission : Échap garde la mission (SOG-0311)
    S.mbarAsk = false;
    bannerFill();
  } else if (!S.legendEl.hidden) {
    S.legend = false;
    legendSync();
    S.legendBtn.focus();
  } else if (!S.modeOpts.hidden) {
    toggleModes(false);
    S.modeBtn.focus();
  } else if (S.dpanel || S.vfrPin) {
    const layers = S.dpanel === 'layers';
    closeData();
    if (layers) S.layersBtn.focus();
  } else if (landFollow() && S.landProfile) closeData(); // SOG-0843 (paysage) : le profil choisi par sa puce rend la colonne au vol
  else if (!S.cardEl.hidden) hideTips();
  else if (S.edit.adding) E?.setAdding(false);
  else if (S.edit.on) E?.setEdit(false);
  else return false;
  return true;
}
/** « i » dans la vue Plan (le relais, 14 déc. 2026) : le plan porte sa légende sous son tableau ; la puce la fait venir dans le corps de la
 *  feuille, la feuille agrandie si elle n'y tient pas (rien ne défile à la position par défaut ; pas en paysage, une colonne sans position). */
function navLegend() {
  const body = S.dbodyEl,
    lg = () => body.querySelector('.mp-nav-legend'),
    out = () => {
      const x = lg()?.getBoundingClientRect(),
        y = body.getBoundingClientRect();
      return x ? x.bottom - y.bottom : 0;
    },
    go = () => {
      const d = out();
      if (d > 0) body.scrollTop += Math.ceil(d);
    };
  if (!lg() || out() <= 0) return;
  if (S.sh && S.sh.pos !== 'expanded' && !document.documentElement.classList.contains('f-land')) {
    S.sh.set('expanded', true);
    requestAnimationFrame(() => requestAnimationFrame(go)); // la hauteur nouvelle posée, le corps défile jusqu'à la légende
  } else go();
}
/** Gestes de l'en-tête : ✕ ; les puces Profil · Météo · Plan de navigation (une feuille repliée s'ouvre à sa position par défaut ; le choix est
 *  gardé le temps de la page) ; « i » et un toucher sur la légende. */
export function sheetEvents() {
  S.dheadEl.addEventListener('click', e => {
    if (e.target.closest('[data-dclose]')) closeData();
  });
  S.segEl.addEventListener('click', e => {
    hideTips(); // une puce (profil, météo, légende « i ») change ce qui est montré : l'infobulle de la carte ne reste pas (SOG-0192)
    if (!e.target.closest('[data-view="profile"]'))
      clearSel(); // ni la pastille de l'espace choisi sur le profil : « R 205 · Fiche » par-dessus la légende
    // les notes : un toucher agrandit la feuille (là où elles se lisent), un second rend la position normale ; un geste du pilote sur elle (sheetFit ne la replie pas)
    if (e.target.closest('[data-notes]')) {
      S.sheetGestureAt = performance.now();
      return S.sh.set(S.sh.pos === 'expanded' ? 'default' : 'expanded');
    }
    if (e.target.closest('[data-legend]')) {
      if (isOff(S.legendBtn)) return;
      if (drawingShown() === 'nav') return navLegend();
      if (!S.legend && S.sh.pos === 'collapsed') S.sh.set('default', true); // la légende se lit sur le dessin
      S.legend = !S.legend;
      return legendSync();
    }
    const b = e.target.closest('[data-view]'),
      v = b?.dataset.view;
    if (b && isOff(b)) return sayOff(v); // grisée : elle dit sa cause, la vue ne change pas
    if (S.dpanel === 'lv' && v === 'profile')
      return closeLv(); // la puce du profil est celle de la fiche : la refermer rend le profil
    if (landFollow() && v === 'profile') { // SOG-0843 (paysage) : la puce du profil lui donne la colonne, « × » la rend au vol
      S.landProfile = true;
      if (!S.dpanel) {
        dataHead();
        return drawProfile();
      }
    }
    const cur = isView(S.dpanel) ? S.dpanel : 'profile'; // la vue montrée
    if (!v || v === cur) return;
    if (S.sh.pos === 'collapsed') S.sh.set('default', true);
    keep.view = v;
    if (isView(v)) showView(v, true);
    else endData(cur);
  });
  S.legendEl.addEventListener('click', () => {
    S.legend = false;
    legendSync();
  });
}
