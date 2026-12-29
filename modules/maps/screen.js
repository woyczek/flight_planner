// V3 maps — l'écran (modules/maps/SPEC.md § 4, § 5, § 17) : les boutons posés sur la carte (couche de superposition du
// cadre), l'état vide, les notes de la feuille et les notifications, le résumé du vol, la caméra, le fond MapLibre (ou le
// fond uni), les jetons de dessin du design et de la nuit, l'ancre de l'aide en ligne.

import {
  overWords
} from '../fuel/ceiling.js'; // la phrase de Carburant au-dessus du plafond, une seule source (l'ergonome, 30/12)
import {
  onTheme as onFrameTheme
} from '../../frame/lib/theme.js?v=0'; // la même adresse que le cadre (app.js) : un seul module, un seul observateur
import {
  S,
  keep,
  esc,
  tt,
  show,
  got,
  need,
  onMission,
  level,
  setHtml,
  MODULE_MOVE
} from './state.js';
import {
  svg
} from '../../frame/lib/icons.js';
import {
  TX
} from './texts.js';
import {
  withClosed
} from './nature.js'; // « fermé » à côté du code d'un terrain fermé (l'ergonome, 24 déc. 2026)
import {
  startTiles as baseTiles,
  styleFor as baseStyle,
  isOwnResize
} from './lib/map_base.js';
import {
  altnPoints
} from './altn.js';
import {
  schedule,
  moving,
  settle,
  mapSize,
  mapBase,
  relief,
  baseNames
} from './draw.js';
import {
  homeFrame
} from './data.js';
import {
  toggleModes,
  closePanels,
  toggleLayers,
  fillLayers,
  reprofile
} from './layers.js';
import {
  dataHead,
  redrawSheet,
  notesChip
} from './sheet_view.js';
import {
  drawProfile
} from './profile_view.js';
import {
  sigNote
} from './sigmet_coupe.js';
import {
  isStarted,
  isArrived,
  setFollow
} from './flight_time.js';
import {
  hideTips,
  hoverMap,
  linger,
  tapAt,
  fromTouch
} from './tips.js';
import {
  previewAd
} from './vfr.js';
import {
  viewSave
} from './view_state.js';
import {
  gapNote
} from './procs.js';

/** Bibliothèques du dossier du module (scripts classiques, une fois par page) : [variable globale (chemin pointé), fichier]. */
const LIBS = [
  ['SogVlimit', '../../frame/lib/vlimit.js'], // SOG-0785 : l'écrivain unique des limites verticales, avant les scripts qui le lisent
  ['SiaAero', 'lib/aero_symbols.js'],
  ['SiaProfile', 'lib/vertical_profile.js'],
  ['MapsRender', 'render.js'],
  ['MapsRender.parts.airspace', 'render_airspace.js'], // les parties du rendu, après son noyau (SPEC § 1)
  ['MapsRender.parts.route', 'render_route.js'],
  ['MapsProfile', 'profile.js'],
  ['MapsMission', 'mission.js'],
  ['MapsContours', 'contours.js'],
  ['MAPS_PROFILES', 'lib/profiles.js'],
  ['jsyaml', '../../frame/lib/js-yaml.min.js']
];
/** Charge les bibliothèques (une fois par page). Le service worker les garde : elles sont dans meta.files, que le cadre
 *  conserve dès l'installation. */
export async function loadLibs() {
  for (const [glob, file] of LIBS)
    if (!glob.split('.').reduce((o, k) => o?.[k], window)) await import(new URL(`${file}?v=0`, import.meta.url).href);
}
/** Style du fond : celui du profil d'affichage, de jour ; la nuit, le style sombre. */
export const styleFor = () => baseStyle({
  dark: S.theme?.dark,
  base: S.topoDown && S.profile?.base === 'otm-topo' ? 'ofm-liberty' : S.profile
    ?.base // le fond topographique qui ne vient pas : le fond de repli (SOG-0300)
});
/** SOG-0715 (l'ergonome revient sur SOG-0512 : hors connexion la carte se déplace et se zoome comme en ligne) : le style du fond quand le réseau manque — un OBJET sans source, ni glyphes, ni sprite
 *  (map_base.needsNetwork le sait local), d'un fond uni de la couleur de la mer : MapLibre, qui est dans le dépôt et dans le service worker, tourne alors hors ligne ; les contours des terres et des
 *  frontières sont peints par la Carte (draw.js, drawPlain) ; la note de la feuille dit que le fond manque. */
const blankStyle = () => ({
  version: 8,
  name: 'offline',
  sources: {},
  layers: [{
    id: 'background',
    type: 'background',
    paint: {
      'background-color': S.theme?.page || '#dfe6ec'
    }
  }]
});
/** Le style du fond en ce moment : celui sans réseau tant que la Carte est montée sur lui (S.blank), sinon celui du profil. */
export const styleNow = () => S?.blank ? blankStyle() : styleFor();
/** Une erreur du fond topographique (tuile refusée, hôte injoignable) : après trois erreurs sans qu'une seule tuile soit venue, le fond de repli (OpenFreeMap et nos courbes de niveau)
 *  prend la place, une fois, et la Carte le dit en une ligne. */
function topoError(e) {
  if (!S || S.topoDown || S.topoOk || e?.sourceId !== 'otm') return;
  S.topoErr = (S.topoErr || 0) + 1;
  if (S.topoErr < 3) return;
  S.topoDown = true;
  S.ctx.notify?.(tt(TX.topoDown), 'warn');
  (S.map || S.mapNew)?.setStyle(
    styleFor()); // le relief et les courbes de niveau de la Carte reviennent au chargement du style (relief), au prochain dessin (courbes)
  reprofile(); // le relief et les courbes de la Carte reviennent avec le fond de repli : le profil est refait, les cases le disent
  schedule();
  if (S.dpanel === 'layers') fillLayers();
}

// ---------------------------------------------------------------- boutons sur la carte
/** Couche de superposition hors du cadre (page d'essai, sans ctx.overlay) : les deux colonnes construites dans la boîte de la
 *  carte avec les classes du cadre. */
function ownOverlay() {
  const layer = document.createElement('div');
  layer.className = 'f-overlay';
  layer.style.inset = '0';
  layer.innerHTML = '<div class="f-ov-col f-ov-left"></div><div class="f-ov-col f-ov-right"></div>';
  S.box.append(layer);
  const [left, right] = layer.children;
  return {
    left,
    right,
    button({
      icon,
      label = '',
      onClick,
      pressed,
      side = 'right'
    } = {}) {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'f-ov-btn';
      b.innerHTML = svg(icon, {
        size: 22
      });
      b.title = label;
      b.setAttribute('aria-label', label);
      if (pressed !== undefined) b.setAttribute('aria-pressed', String(!!pressed));
      if (onClick) b.addEventListener('click', onClick);
      (side === 'left' ? left : right).append(b);
      return b;
    },
    over() {}
  };
}
/** Boutons de la carte (SPEC § 4) : à droite Modifier la route, Recentrer, le mode, Édition, Suivre, puis « + » et Annuler du
 *  mode Édition (le plein écran du cadre est le dernier) ; Couches est sur la ligne du volet (module.js). Le panneau des modes est posé dans la couche
 *  elle-même (rien sur la carte hors de la couche du cadre). */
export function buildOverlay(ctx, modesHtml) {
  const ov = ctx.overlay || ownOverlay(),
    btn = (key, o) => {
      const b = ov.button(o);
      b.dataset.mp = key; // crochet des règles du module et des essais
      return b;
    };
  ov.over(S.box);
  S.routeBtn = btn('route', {
    icon: 'edit',
    label: ctx.t(TX.edit),
    onClick: () => {
      closePanels();
      location.hash = '#fuel?from=maps&focus=route';
    }
  });
  S.fitBtn = btn('fit', {
    icon: 'target',
    label: ctx.t(TX.fit),
    onClick: () => {
      closePanels();
      S.userMoved = false; // « Recentrer » : la carte suit de nouveau le vol, le cadrage gardé est oublié
      keep.cam = null;
      viewSave();
      if (S.map) frameFlight(true);
      schedule(); // redessinée même quand le cadrage n'a pas changé (frameFlight ne pose alors aucune caméra)
    }
  });
  // la recherche d'une voie, d'un poste, d'une attente (SOG-0297 : « j'ai perdu le bouton recherche »): le champ de filtre du panneau Sol, jusque-là derrière le bouton « Sol » de la fiche du terrain ; caché
  // tant que la vue ne montre pas le départ ou l'arrivée du vol (ground.js groundBtnSync lui pose le terrain dans data-ground : le clic est celui des fiches)
  S.groundBtn = btn('ground', {
    icon: 'list', // pas la loupe de la recherche d'un lieu (SOG-0491) : une liste de voies, de postes, d'attentes
    label: ctx.t(TX.gSearch)
  });
  S.groundBtn.hidden = true;
  // la fenêtre de la mission en préparation, repliée (SOG-0311 : « comment la faire réapparaître ? ») : ce bouton la rouvre (mission_view.js missionEvents) ; caché tant qu'elle est ouverte
  S.missionBtn = btn('mission', {
    icon: 'clipboard',
    label: ctx.t(TX.mbOpen)
  });
  S.missionBtn.hidden = true;
  S.modeBtn = btn('mode', {
    icon: 'map',
    label: ctx.t(TX.preset),
    onClick: () => toggleModes()
  });
  S.modeBtn.setAttribute('aria-expanded', 'false');
  S.modeBtn.setAttribute('aria-controls', 'mp-mode-opts');
  S.editBtn = btn('edit', {
    icon: 'move4',
    label: ctx.t(TX.editHelp),
    pressed: false,
    onClick: () => need('edit').then(m => m.setEdit(!S.edit.on), () => ctx.notify?.(ctx.t(TX.saveFailed, {
      m: 'edit.js'
    }), 'err'))
  });
  S.followBtn = btn('follow', {
    icon: 'plane',
    label: ctx.t(TX.followHelp),
    pressed: false,
    onClick: () => {
      closePanels();
      setFollow(!S.follow);
    }
  });
  // la loupe (SOG-0491) : chercher un terrain, une balise, un point ou une ville, centrer la carte dessus
  S.findBtn = btn('find', {
    icon: 'search',
    label: ctx.t(TX.findHelp),
    pressed: false,
    onClick: () => {
      closePanels();
      need('find').then(m => m.setFind(!S.find.on), () => ctx.notify?.(ctx.t(TX.saveFailed, {
        m: 'find.js'
      }), 'err'));
    }
  });
  S.addBtn = btn('add', {
    icon: 'plus',
    label: ctx.t(TX.addPoint),
    pressed: false,
    onClick: () => got('edit')?.setAdding(!S.edit.adding)
  });
  S.undoBtn = btn('undo', {
    icon: 'undo',
    label: ctx.t(TX.undoHelp),
    onClick: () => got('edit')?.undoEdit()
  });
  // Couches ouvre le volet du bas : son bouton est sur la ligne du volet, à gauche de la poignée (l'utilisateur, 30 octobre : un
  // bouton et ce qu'il ouvre sont voisins) ; le coin de la carte ne garde que les commandes de la vue
  S.layersBtn = S.dheadEl.querySelector('[data-mp="layers"]');
  S.layersBtn.addEventListener('click', () => toggleLayers());
  // SOG-0617 : la puce « Mission <ID> » de la ligne d'en-tête mène à la fiche de la mission dans Carburant (le volet s'ouvre : #fuel?focus=mission)
  S.mslotEl.addEventListener('click', e => {
    if (!e.target.closest('.fu-mchip')) return;
    closePanels();
    location.hash = '#fuel?focus=mission';
  });
  S.undoBtn.disabled = true;
  // panneau des modes, dans la couche (elle a la taille de la carte et suit la feuille)
  const layer = ov.right.parentNode,
    tmp = document.createElement('div');
  tmp.innerHTML = modesHtml;
  S.modeOpts = tmp.firstElementChild;
  layer.append(S.modeOpts);
  syncButtons();
}
/** Boutons montrés selon l'état (SPEC § 4) : sans carte (pas de vol, mission vide) seul Couches reste ; une carte de mission
 *  n'a ni la route, ni le mode, ni l'Édition ; en mode Édition seuls Édition, « + », Annuler et Recentrer restent (avec le
 *  plein écran du cadre) ; Suivre seulement pendant un vol démarré, pas arrivé, et de position réelle connue (S.hasPos, posé par
 *  progressUpdate). Écrit seulement ce qui change. */
export function syncButtons() {
  if (!S?.routeBtn) return;
  const on = !!S.boxOn,
    pick = !!S.choose, // mode « choisir sur la carte » : seul Recentrer reste (Couches, mode, Édition, Suivre : hors sujet)
    flight = on && !onMission() && !pick,
    edit = flight && S.edit.on;
  show(S.fitBtn, on);
  show(S.findBtn, on && !pick && !S.edit.on);
  show(S.layersBtn, !pick);
  show(S.routeBtn, flight && !edit);
  show(S.modeBtn, flight && !edit);
  show(S.editBtn, flight);
  // sans position réelle, pas de « Suivre » du tout (SOG-0207)
  show(S.followBtn, flight && !edit && isStarted(S.route.flight) && !isArrived(S.route.flight) && !!S.hasPos);
  show(S.addBtn, edit);
  show(S.undoBtn, edit);
  if (!flight) closePanels();
}
/** Carte montrée ou état vide (pas de vol, mission sans carte) : les boutons suivent ; sans vol le mode Édition se ferme. */
export function showBox(on) {
  S.boxOn = on;
  if (!(on && !onMission()) && S.edit.on) got('edit')?.setEdit(false);
  syncButtons();
  dataHead(); // sans carte, la feuille reste réduite à sa ligne (Couches)
}

// ---------------------------------------------------------------- notes, notifications, état vide
/** Notification flottante dite une fois par montage ; la ligne reste lisible dans les notes de la feuille. */
export function noteOnce(k, text, kind = 'warn', o = undefined) {
  if (S.noted[k]) return;
  S.noted[k] = true;
  S.ctx.notify?.(text, kind, o);
}
/** Base absente, dite hors des notes de la feuille : là où elles ne sont PAS affichées (un téléphone, feuille à sa position normale ou réduite), une note flottante
 *  dit ce que dit le bloc des notes (baseBox : la réponse de baseAbsent({ home }), le terrain habituel compris, K3007) : sa phrase et son geste, jamais
 *  « Indiquer mon terrain habituel » quand le terrain est donné ; rien tant qu'une construction tourne : la ligne des travaux du cadre la dit (K3304, K3010). Elle reste jusqu'au geste ou à la
 *  croix, n'est redite que si le bloc dit autre chose (S.baseSaid : un retour sur la Carte la redit, D5b) et se retire seule quand les notes sont affichées, quand la
 *  base est prête ou devant la note à action d'un autre (N271). Sans vol, le bloc est la ligne 2 de la carte de l'état vide, toujours en vue : jamais de note
 *  flottante (l'ergonome, 24 déc. 2026). */
const BASE_KEY = 'maps-nobase';
// la réponse dessinée par AeroDB (paint : ses états, ses gestes, son avancement) ; sinon le bloc est sa phrase et son geste
const painted = ab => ab.state === 'stale' || ab.canUpdate || ab.ids?.length;
/** Ce que dit le bloc : { text, label, run } ; null quand il ne dit rien encore (le dessin d'AeroDB pas encore là) ou que la base est faite. Le geste dessiné
 *  qui fait avancer la base ([data-update]) est repris tel quel : la note le touche ; « Arrêter » reste au bloc. */
function blockSays() {
  const ab = S.baseAb,
    st = S.baseEl?.querySelector('[data-state]');
  if (!painted(ab)) return ab.text ? {
    text: tt(ab.text),
    label: ab.action ? tt(ab.action.label) : '',
    run: () => ab.action.newTab ? window.open(tt(ab.action.href), '_blank', 'noopener') : location.hash = tt(ab.action.href)
  } : null;
  // une construction qui court (ou qui se tait, « stuck ») : la note se retire, la ligne des travaux du cadre la dit — sur un téléphone elle cède à tout
  // avertissement, la note la cachait (l'ergonome, 29 déc. 2026 : « pendant la construction c'est la ligne des travaux qui parle, pas cette note »)
  if (!st || ['done', 'building', 'stuck'].includes(st.dataset.state)) return null;
  const btn = S.baseEl.querySelector('[data-update]');
  return {
    text: st.textContent.trim(),
    label: btn ? btn.textContent.trim() : '',
    run: () => btn.click()
  };
}
export function baseNote() {
  const me = S;
  if (!S?.ctx?.notify) return;
  const shown = innerWidth >= 1000 || S.sh?.pos === 'expanded' || !S.route.points.length,
    says = S.baseAb && !shown && !S.baseYield ? blockSays() : null;
  if (!says) return S.ctx.dismissNote?.(BASE_KEY);
  const sig = says.text + '|' + says.label;
  if (S.baseSaid === sig) return;
  const first = !S.baseSaid;
  S.baseSaid = sig;
  S.ctx.notify(says.text, 'warn', {
    key: BASE_KEY,
    ...(says.label ? {
      action: {
        label: says.label,
        run: says.run
      }
    } : {})
  });
  if (!first) return;
  // une note à action d'un autre (« Ouvrir » d'un message de la mission) passe devant : la note de la base se retire (un téléphone n'en montre qu'une,
  // et la sienne attendrait derrière celle-ci) ; elle n'est pas redite dans ce montage, le bloc des notes la dit feuille agrandie. Un choix de la
  // Carte (N271), que l'ergonome peut revoir
  const yieldTo = e => {
    const d = e.detail || {};
    if (d.key === BASE_KEY || !d.label) return;
    stop();
    me.baseYield = true;
    me.ctx.dismissNote?.(BASE_KEY);
  };
  const stop = () => removeEventListener('frame-note', yieldTo);
  addEventListener('frame-note', yieldTo);
  me.stops?.push(stop);
}
/** Notes de la feuille (SPEC § 7.6) : la progression du vol, puis les manques, puis l'information ; écrites seulement si elles
 *  changent. */
export function writeNotes() {
  const html = [S.progHtml, S.warnHtml, S.softHtml, gapNote()].filter(Boolean).join('');
  setHtml(S.notesEl, html);
  baseBox();
  notesChip(); // le bouton des notes et la hauteur de la feuille agrandie suivent ce qu'elles sont
}
/** Le nœud du bloc, suivi pour la note flottante : chaque redessin d'AeroDB (une construction qui démarre, avance ou finit) la redemande à baseNote ; sans vol, le
 *  cadrage du terrain habituel suit sa hauteur (homeFrame). */
function follow(box) {
  const me = S,
    obs = new MutationObserver(() => S === me && (baseNote(), homeFrame(), notesChip()));
  obs.observe(box, {
    childList: true,
    subtree: true
  });
  me.stops?.push(() => obs.disconnect());
  return box;
}
/** Le bloc de la base absente (S.baseAb, la réponse de baseAbsent({ home })) à sa place dans les notes, ou sans vol dans la carte de l'état vide (sa ligne 2) : UN
 *  nœud gardé d'une écriture à l'autre, redessiné seulement quand la réponse change ; une base ancienne ou un pays connu à construire : le dessin d'AeroDB (paint,
 *  ses gestes et son avancement), sinon sa phrase et son geste. */
function baseBox() {
  const slot = S.stEl?.querySelector('[data-nobase-slot]') || S.notesEl?.querySelector('[data-nobase-slot]'),
    ab = S.baseAb;
  if (!slot || !ab) return;
  const box = S.baseEl ||= follow(Object.assign(document.createElement('div'), {
      className: 'f-card'
    })),
    sig = JSON.stringify(ab);
  box.dataset.nobase = '';
  slot.replaceWith(box);
  if (box.dataset.sig === sig) return;
  box.dataset.sig = sig;
  // un pays connu à construire (la réponse porte ses zones, `ids`) passe AUSSI par le dessin d'AeroDB, même sans bouton : le terrain habituel
  // donné, son pays se construit seul et le bloc doit suivre CE travail (« en construction… », « Arrêter » ; tutoriel, étape 16, K2472)
  if (painted(ab) && window.AeroDBBaseAbsent?.paint) window.AeroDBBaseAbsent.paint(box, ab, {
    tt,
    esc,
    api: S.ctx.aerodb.api || S.ctx.aerodb,
    launcher: S.ctx.launcher
  });
  else box.innerHTML = `<p>${esc(tt(ab.text))}</p>${ab.action ? `<p><a class="f-btn primary" href="${esc(tt(ab.action.href))}"${ab.action.newTab ? ' target="_blank" rel="noopener noreferrer"' : ''}>${esc(tt(ab.action.label))}</a></p>` : ''}`;
}
/** Ligne de l'état de la base aéronautique « en lecture » (les zones lues entre parenthèses). */
/** La lecture lente des zones (aerodb.readStatus, SOG-0349) : « Lecture de n zones… », puis « n zones n'ont pas pu être lues : nouvelle tentative dans s s » ; rien quand tout est lu. */
const readLine = rs => {
  if (!(rs?.pending > 0)) return '';
  const wait = (rs.entries || []).map(e => e.retryIn).filter(Number.isFinite),
    t = rs.unreadable > 0 ? tt(TX.readFailed, {
      n: rs.unreadable,
      s: wait.length ? Math.round(Math.min(...wait)) : '…'
    }) : tt(TX.reading, {
      n: rs.pending
    });
  return `<p class="f-muted" data-readstate>${esc(t)}</p>`;
};
const loadingLine = st => `<p class="f-muted">${esc(tt(TX.loading, { z: st.loading?.length ? ` (${st.loading.join(', ')})` : '' }))}</p>`;
// Carburant déjà à l'écran (vue double : { with } du cadre) : le bouton « Ouvrir Carburant » n'a plus rien à ouvrir
/** « Ouvrir Carburant » : le pas de plus d'un manque que seul Carburant règle (l'état vide, le profil et la coupe météo sans niveau) ; rien quand Carburant est à côté. */
/** « Ouvrir Carburant » sous une phrase qui dit un manque du vol (pas de vol, pas de niveau) : UNE forme, le bouton sur sa ligne sous la phrase
 *  entière (.mp-tofuel, l'ergonome, 29 déc. 2026) ; rien quand Carburant est déjà à côté. */
export const toFuelBtn = () => S.ctx.layout?.with === 'fuel' ? '' : `<button type="button" class="f-btn mp-tofuel" data-go="fuel">${esc(tt(TX.toFuel))}</button>`;
/** État du vol, de la base, de la mission et du fond : l'état vide est une carte posée au milieu de la zone de la carte ; les
 *  manques sont dits une fois par notification et restent dans les notes ; écrits seulement s'ils changent. */
export async function status() {
  if (!S) return;
  // a write never goes back in time (K2869): a call still waiting on the base (baseAbsent, state) when a newer call has already written does not write its
  // older card over the newer one (« Aucun vol prévu » over « Position de LFXC inconnue ») ; with nothing newer written, it writes (no call starves another)
  const me = S,
    gen = S.statusGen = (S.statusGen || 0) + 1,
    stale = () => S !== me || gen < (S.statusWritten || 0);
  const empty = [],
    warn = [];
  if (S.missionError) empty.push(`<p>${esc(S.missionError)}</p>`);
  else if (onMission() && S.mission) {
    if (!S.mission.maps.length) empty.push(`<p class="f-muted">${esc(tt(TX.noMaps))}</p>`);
    if (S.profileSource === 'builtin-id') warn.push(`<p class="f-muted">${esc(tt(TX.builtin, {
      p: S.profile?.name || S.profile?.id || ''
    }))}</p>`);
    const cyc = S.mapDef?.cycle,
      now = cyc ? (await S.ctx.aerodb?.status().catch(() => null))?.cycle : null;
    if (stale()) return;
    if (cyc && now && cyc !== now) warn.push(`<p class="f-muted">${esc(tt(TX.cycleDiff, {
      a: cyc,
      b: now
    }))}</p>`);
  } else if (!onMission() && !S.route.points.length) {
    // trois états : aucun vol ; un vol sans départ ou sans arrivée (un devis sur une distance seule) ; départ et arrivée écrits dont les positions
    // ne sont pas encore connues ici (rien à dire : la ligne droite arrive avec elles)
    const r = S.route.raw?.route,
      ends = !!(r && (String(r.dep || '').trim() || String(r.arr || '').trim() || +r.distanceNm > 0 || String(r.text || '').trim())),
      both = !!(r && String(r.dep || '').trim() && String(r.arr || '').trim());
    S.baseAb = null; // sans route, le bloc des notes d'un vol n'est pas là
    if (!both) {
      // aucun vol : la ligne 2 de la même carte dit l'état de la base, le bloc d'AeroDB (baseAbsent({ home }) : sa phrase et son geste, ceux de Carburant) — jamais
      // une seconde carte ni une note flottante (l'ergonome, 24 déc. 2026) ; rien quand une base est là ou périmée (le bloc des notes d'un vol n'en dit pas plus)
      let ab = null;
      if (!ends && S.ctx.aerodb?.baseAbsent) {
        const id = typeof S.ctx.identity === 'function' ? S.ctx.identity() : S.ctx.identity;
        ab = await Promise.resolve(S.ctx.aerodb.baseAbsent({
          home: typeof id?.home === 'string' ? id.home : ''
        })).catch(() => null);
        if (stale()) return;
      }
      S.baseAb = ab && ab.state !== 'stale' ? ab : null;
      // la ligne 1 écrite APRÈS la réponse : son bouton suit la vue double de cet instant (une écriture plus ancienne, finie plus tard, ne le remet pas, K2718)
      empty.push(`<p>${esc(tt(ends ? TX.noEnds : TX.noFlight))}${toFuelBtn()}</p>`);
      if (S.baseAb) empty.push('<div data-nobase-slot></div>');
    }
    // la base a répondu et ne connaît pas ce code : dit, jamais de silence (« Aucun vol prévu » n'est pas dit : le vol a ses deux bouts)
    else
      for (const k of [String(r.dep).trim().toUpperCase(), String(r.arr).trim().toUpperCase()])
        if (S.directPos?.get(k) === false) empty.push(`<p>${esc(tt(TX.posUnknown, {
        c: k
      }))}</p>`);
  }
  if (!S.missionError && S.route.points.length && S.ctx.aerodb) {
    const a = S.ctx.aerodb,
      read = a.status().catch(() => null), // lance la lecture de la liste publiée (attendue plus bas)
      was = await a.state?.().catch(() => null);
    if (stale()) return;
    if (was?.state === 'loading') { // lecture en cours : dite tout de suite, la note change à la fin
      S.warnHtml = [...warn, loadingLine(was)].join('');
      writeNotes();
    }
    const st = await read,
      now = await a.state?.().catch(() => null);
    if (stale()) return;
    S.baseAb = null; // redit plus bas si la base est toujours absente
    const rs = a.readStatus?.();
    if (rs?.pending > 0) { // une lecture lente ou tenue : dite, et redite toutes les 2 s tant qu'elle dure (le compte à rebours)
      warn.push(readLine(rs));
      clearTimeout(S.readTick);
      S.readTick = setTimeout(() => S && status(), 2000);
    }
    if (now?.state === 'loading') warn.push(loadingLine(now));
    else if (!st?.published || !Object.keys(st.published).length) {
      // la cause d'abord : accès non réglé ici, hors ligne ; sinon aucune base : le bloc commun d'AeroDB (baseAbsent : la phrase et le geste
      // de Données et de Carburant ; l'ergonome, 21 déc. 2026 : la ligne propre de la Carte, « Base aéronautique non publiée » et son bouton
      // vers Réglages, était une phrase jumelle, elle part) ; rien quand AeroDB n'affirme rien (publication illisible)
      const noAccess = now?.state === 'noaccess',
        offline = now?.state === 'offline';
      if (noAccess || offline) {
        const tx = noAccess ? TX.noAccess : TX.noZone;
        warn.push(`<p>${esc(tt(tx))} <button type="button" class="f-btn" data-go="settings">${esc(tt(noAccess ? TX.toAccess : TX.toSettings))}</button></p>`);
        noteOnce(noAccess ? 'noAccess' : 'offline', tt(tx));
      } else {
        // le bloc COMPLET, celui de Carburant (baseAbsent({ home }), l'ergonome, 21 déc. 2026 : mêmes phrase et geste ; « Construire une base »
        // reste à Données seul) ; son nœud est gardé hors du HTML des notes (baseBox) : un travail lancé depuis le bloc survit à leur réécriture
        const id = typeof S.ctx.identity === 'function' ? S.ctx.identity() : S.ctx.identity,
          ab = await Promise.resolve(a.baseAbsent?.({
            home: typeof id?.home === 'string' ? id.home : ''
          })).catch(() => null);
        if (stale()) return;
        S.baseAb = ab && ab.state !== 'stale' ? ab : null;
        if (S.baseAb) {
          warn.push('<div data-nobase-slot></div>');
          // sa conséquence ici, ligne propre de la Carte sous le bloc (l'ergonome, 21 déc. 2026 : info retirée, remise ailleurs)
          warn.push(`<p class="f-muted" data-routeonly>${esc(tt(TX.routeOnly))}</p>`);
        }
      }
    } else if (S.data?.empty && navigator.onLine === false) {
      warn.push(`<p>${esc(tt(TX.noZone))} <button type="button" class="f-btn" data-go="settings">${esc(tt(TX.toSettings))}</button></p>`);
      noteOnce('offline', tt(TX.noZone));
    }
  }
  // pour information : fond uni, relief absent (l'état normal hors ligne)
  const soft = [];
  // les SIGMET des deux coupes : hors de l'horizon ou rien de lu, UNE ligne en encre ordinaire (les mots de Carburant, sigmet_coupe.js) ;
  // une coupe sans hachure ne se lit jamais « aucun SIGMET » : la première des notes, lue sans faire défiler la feuille
  const sig = S.prof ? sigNote() : null;
  if (sig) soft.push(`<p data-sigstate="${sig.state}">${esc(sig.text)}</p>`);
  if ((S.plain || S.blank) && S.route.points.length) soft.push(`<p>${esc(tt(TX.plain))}</p>`);
  // sans base, il n'y a aucun espace à masquer : la ligne ne se dit pas
  if (S.corrNote > 0 && !onMission() && !S.baseAb) soft.push(
    `<p>${esc(tt(TX.corrNote, {
    n: S.corrNote
  }))}</p>`); // des espaces hors du couloir du vol sont masqués à ce zoom (SOG-0169)
  if (S.corrEmpty && !onMission()) soft.push(
    `<p>${esc(tt(TX.corrEmpty))}</p>`); // « Autour du vol seulement » cochée et rien autour du vol dans cette vue (SOG-0246)
  if (S.natNote && S.profile?.elements?.natTracks) soft.push(`<p>${esc(S.natNote)}</p>`); // la validité des routes NAT affichées (SOG-0266)
  if (S.worldView) soft.push(`<p>${esc(tt(TX.worldNote))}</p>`); // plus de 3 000 NM de large : pas de barbules (SOG-0156)
  if (S.prof && !S.prof.terrainOk) soft.push(`<p>${esc(tt(TX.noTerrain))}</p>`); // tant que rien n'est arrivé, ou faute de relief
  // la trajectoire verticale : ce qui manque quand elle n'est pas tracée (le niveau), ce qui est estimé quand elle l'est (SOG-0006)
  if (S.prof && !onMission()) {
    // au-dessus du plafond déclaré (profil réduit) : la phrase de la barre de Carburant, la même forme que la coupe sans niveau
    if (S.profOver) soft.push(`<p data-overceil>${esc(overWords(S.profOver, tt))}${toFuelBtn()}</p>`);
    else if (!S.prof.plan) soft.push(`<p>${esc(tt(TX.planNoLevel))}${toFuelBtn()}</p>`);
    else if (window.MapsProfile?.planNote(S.prof)) soft.push(`<p>${esc(tt(window.MapsProfile.planNote(S.prof) === 'rates' ? TX.planRates : TX.planEstimated))}</p>`);
  }
  // la route n'est que la ligne droite départ → arrivée : dit ; le lien vers l'étape Route de Carburant SEULEMENT là où la route peut se calculer (pas en
  // ligne : la décision d'AeroDB, baseAbsent, état « online », la même que le bloc « Version en ligne » de Carburant)
  if (S.route.direct && !onMission()) {
    const ba = await Promise.resolve(S.ctx.aerodb?.baseAbsent?.({
      home: ''
    })).catch(() => null);
    if (stale()) return;
    soft.push(`<p>${esc(tt(TX.direct))}${ba?.state === 'online' ? '' : ` <button type="button" class="f-btn" data-go="fuel?focus=route">${esc(tt(TX.directGo))}</button>`}</p>`);
  }
  if (gen < (S.statusWritten || 0)) return;
  S.statusWritten = gen;
  S.baseNote = baseNote;
  baseNote(); // la note flottante de la base absente : dite, ou retirée
  const html = empty.join('');
  S.warnHtml = warn.join('');
  S.softHtml = soft.join('');
  setHtml(S.stEl, html);
  show(S.stEl, !!html);
  writeNotes();
  homeFrame(); // sans vol : le terrain habituel cadré sous le bloc qui vient d'être écrit
}
/** Résumé du vol (ou de la carte de mission) : titre de la poignée devant un dessin, la ligne entière en infobulle (SPEC
 *  § 7.2) ; écrit seulement s'il change. */
export function header() {
  let text, tip;
  if (onMission()) {
    const m = S.mapDef;
    text = tip = [S.mission?.id, S.mission?.title, m ? m.description || m.file : ''].filter(Boolean).join(' · ');
  } else {
    const f = S.route.flight,
      r = f?.route || {},
      lvl = S.route.levelFt ? level(S.route.levelFt) : '',
      // la distance du chemin volé (route et procédures choisies), la même que celle du profil
      d = S.route.flown?.length > 1 ? S.route.flown.at(-1).nm : S.route.points.length >= 2 ? MapsRender.distances(S.route.points).pop() : 0,
      state = S.route.points.length ? tt(isStarted(f) ? TX.stFlying : TX.stPlanned) : '',
      // un terrain fermé du vol : « fermé » à côté de son code (nature.js)
      ends = r.dep || r.arr ? tt(TX.summary, {
        dep: r.dep ? withClosed(r.dep) : '?',
        arr: r.arr ? withClosed(r.arr) : '?'
      }) : '',
      dist = d ? tt(TX.dist, {
        d: Math.round(d)
      }) : '';
    // une ligne de téléphone : niveau, distance, état ; départ → arrivée, dégagement et appareil en infobulle
    text = [lvl, dist, state].filter(Boolean).join(' · ');
    tip = [ends, r.altn ? tt(TX.altn, {
      a: withClosed(r.altn)
    }) : '', lvl, dist, f?.aircraft?.type || '', state].filter(Boolean).join(' · ');
  }
  if (S.sum === text && S.sumTip === tip) return;
  S.sum = text;
  S.sumTip = tip;
  dataHead();
}
/** Ancre de l'aide en ligne pour ce qui est montré (SPEC § 4), lue par le « ? » de l'en-tête du cadre. */
export function helpAnchor() {
  if (!S) return null;
  if (S.edit.on) return 'maps-edit';
  if (S.choose) return 'maps-choose';
  const k = S.dpanel;
  if (k === 'layers') return 'maps-layers';
  if (k === 'weather') return 'maps-weather';
  if (k === 'lv') return 'maps-airspaces';
  if (k === 'ad') return 'maps-vfr';
  if (!k && S.prof && S.axw?.zoomed) return 'maps-profile-zoom';
  if (isStarted(S.route.flight)) return 'maps-started';
  return null;
}

// ---------------------------------------------------------------- caméra et fond MapLibre
/** Signature du vol que la carte cadre : départ, arrivée, texte de la route, procédures choisies (sans leur date) ; un cadrage
 *  de l'utilisateur n'est gardé que pour elle (SPEC § 5, retour cadré). Le texte sans « DCT » ni blancs en trop (SOG-0874) : Préparer
 *  écrit « LUGEN DCT NEPIX » pour « LUGEN NEPIX », le même tracé — la caméra et la fiche ouverte n'étaient plus rendues au retour. */
export const flightSig = () => {
  if (S?.missionId) return JSON.stringify(['mission', S.missionId, S.mapDef?.file ||
    ''
  ]); // une carte de mission : le cadrage gardé est celui de CETTE carte (SOG-0184 b)
  const r = S?.route?.flight?.route || {},
    p = r.procedures || {},
    t = String(r.text || '').split(/\s+/).filter(w => w && w.toUpperCase() !== 'DCT').join(' ');
  return JSON.stringify([r.dep || '', r.arr || '', t, p.dep || null, p.arr || null]);
};
/** Le cadrage de la carte, son seul écrivain (SPEC § 5, retour cadré) : le cadrage que l'utilisateur a donné à ce même vol pendant
 *  la page (keep.cam), sinon le vol avec ses procédures (S.fit) ; le mode choix et une emprise imposée (#maps?view=) cadrent la
 *  leur. */
export function frameFlight(animate) {
  if (!S?.map) return;
  const c = keptCam();
  if (c) {
    S.userMoved = true;
    if (sameCam(c.center, c.zoom)) return; // déjà là : aucune caméra posée (une ouverture, une seule image)
    S.selfMove = true;
    S.map.jumpTo({
      center: c.center,
      zoom: c.zoom
    }, MODULE_MOVE);
    S.selfMove = false;
    return;
  }
  fitMap(animate);
}
/** Le cadrage gardé de ce vol (keep.cam), s'il vaut pour la carte montrée (ni le mode choix ni une emprise imposée) ; null sinon. */
const keptCam = () => {
  const c = keep.cam;
  return c && !S.choose && !S.ctx.query?.view && c.sig === flightSig() ? c : null;
};
/** Vrai si la caméra de la carte est déjà center ([lon, lat]) et zoom. */
const sameCam = (center, zoom) => {
  const m = S.map.getCenter();
  return Math.abs(m.lng - center[0]) < 1e-7 && Math.abs(m.lat - center[1]) < 1e-7 && Math.abs(S.map.getZoom() - zoom) < 1e-6;
};
/** Le cadrage de l'utilisateur gardé à la fin de son geste (S.gesture, posé à son début), pour ce vol (hors du mode choix, qui cadre
 *  le sien) : une fin de mouvement qui n'est pas la sienne (remise à taille, lecture du vol) ne garde rien. */
function keepCam() {
  if (!S?.map || !S.gesture) return;
  S.gesture = false;
  if (S.choose) return;
  const c = S.map.getCenter();
  keep.cam = {
    sig: flightSig(),
    center: [c.lng, c.lat],
    zoom: S.map.getZoom()
  };
  viewSave(); // le cadrage de l'utilisateur se retrouve au montage suivant (SOG-0353)
}
/** La marge du cadrage : 12 px ; avec les terrains proposés dessinés (SOG-0398, lot 2) plus à droite (la colonne de boutons, les indicatifs) et en bas (le bouton d'information et les crédits). */
const fitPad = () => altnPoints().length ? {
  top: 12,
  left: 12,
  right: 72,
  bottom: 44
} : 12;
/** Cadre la carte sur le vol (S.fit) : le seul mouvement de caméra du module avec « Suivre », marqué pour ne pas passer pour
 *  celui de l'utilisateur ; appelé par frameFlight. */
function fitMap(animate) {
  if (!S.fit) return; // pas d'emprise (le vol n'est pas lu, ou la Carte vient d'être remontée) : rien à cadrer, jamais « reading 'w' »
  const want = S.map.cameraForBounds([
    [S.fit.w, S.fit.s],
    [S.fit.e, S.fit.n]
  ], {
    padding: fitPad()
  });
  if (want && sameCam(want.center.toArray ? want.center.toArray() : [want.center.lng, want.center.lat], want.zoom)) return; // déjà cadrée
  S.selfMove = true;
  S.map.once('moveend', () => {
    if (S) S.selfMove = false;
  });
  S.map.fitBounds([
    [S.fit.w, S.fit.s],
    [S.fit.e, S.fit.n]
  ], {
    padding: fitPad(),
    animate
  }, MODULE_MOVE);
  if (!animate) S.selfMove = false;
}
/** Fond MapLibre sur l'emprise du vol (lib/map_base.js) ; false s'il ne vient pas (pas de réseau, pas de WebGL, hôte
 *  refusé, délai dépassé) : le fond uni le remplace. */
export async function startTiles() {
  // une ouverture, une caméra (SPEC § 5) : le cadrage gardé de ce vol, sinon le vol, décidé avant la première image, sur la taille
  // finale du cadre (la feuille posée avant, module.js)
  const cam = keptCam();
  if (cam) S.userMoved = true;
  S.blank = navigator.onLine ===
    false; // hors connexion : MapLibre sur un fond uni sans tuiles (SOG-0715), pas le fond uni sans gestes de S.plain
  const map = await baseTiles(S.mapEl, {
    style: styleNow(),
    bounds: [
      [S.fit.w, S.fit.s],
      [S.fit.e, S.fit.n]
    ],
    padding: fitPad(),
    ...(cam ? {
      center: cam.center,
      zoom: cam.zoom
    } : {}),
    worldCopies: true, // une route de 177° à 195° : la vue passe la ligne de changement de date
    // la mention des sources de MapLibre, repliée (« i ») : celle du SIA s'y ajoute, un seul texte de crédit
    attributionControl: {
      compact: true,
      customAttribution: tt(TX.credit)
    },
    // D401 : en bas à GAUCHE — la colonne des boutons flottants (couche du cadre) descend le bord droit ; sur un écran court elle
    // atteignait le coin du bas à droite, et le « i » passait sous « Plein écran »
    attributionPosition: 'bottom-left',
    alive: () => !!S,
    onCreate: m => {
      S.mapNew = m;
      m.on('error', topoError); // dès la création : les erreurs du fond topographique avant le chargement comptent aussi (SOG-0300)
      m.on('data', e => {
        if (S && e.sourceId === 'otm' && e.tile) S.topoOk = true; // une tuile est venue : le fond topographique est là
      });
    },
    onStyleLoad: map => {
      if (S?.map !== map) return;
      mapBase(map);
      mapSize();
      relief();
      // nouveau style : ses couches de noms de lieux sont à relever et à régler de nouveau
      S.placeIds = null;
      S.placeOff = null;
      baseNames(S.placeWant);
    },
    onLoad: map => {
      if (S?.mapNew === map && S
        .blank
      ) { // le réseau revient : le vrai fond prend la place du fond uni (le style se recharge, ses couches sont reposées par onStyleLoad)
        const back = () => {
          if (!S?.map || !S.blank) return;
          S.blank = false;
          S.map.setStyle(styleFor());
          status();
          schedule();
        };
        addEventListener('online', back);
        S.stops.push(() => removeEventListener('online', back));
      }
      if (!S || S.mapNew !==
        map) { // la carte d'un montage qui n'est plus le courant (la Carte a été remontée pendant le chargement) : abandonnée
        try {
          map.remove();
        } catch {
          /* déjà retirée */
        }
        return;
      }
      S.map = map;
      S.mapNew = null;
      mapBase(map);
      // le cadre a pu changer de taille pendant le chargement des tuiles : recadré alors (frameFlight ne pose une caméra que si elle
      // change ; la même taille : rien)
      mapSize();
      frameFlight(false);
      relief();
      // pendant le geste l'image suit (draw.js), le dessin complet au repos ; pas pour le redimensionnement du module lui-même (mapSize, lancé PAR un dessin : il peint déjà à la nouvelle taille) : il redemandait un
      // dessin pour chaque redimensionnement (D146 : deux dessins de plus quand le volet change de hauteur)
      map.on('move', () => {
        if (!isOwnResize(map)) moving();
      });
      map.on('moveend', () => {
        if (!isOwnResize(map))
          settle(); // repos : le dessin complet — le resize du module lance 'move' puis 'moveend' de lui-même, l'un après l'autre : les deux sont à écarter (D146 : le second redessinait encore)
      });
      map.on('moveend', keepCam);
      map.on('click', e => S && tapAt(e.point.x, e.point.y, e.lngLat.lat, e.lngLat.lng));
      // survol à la souris seulement (les événements souris qui suivent un toucher sont ignorés)
      map.on('mousemove', e => {
        if (S && !fromTouch(e.originalEvent)) hoverMap(e.point.x, e.point.y);
      });
      map.on('mouseout', e => {
        if (!S || fromTouch(e.originalEvent)) return;
        linger('map');
        previewAd(null);
      });
      // un geste du pilote SUR la carte (le doigt, la souris, la molette, le clavier : pas un mouvement du module, ni la remise à taille de la
      // carte) : le suivi ne reprendra pas seul au retour de la position, ni sur la demande de l'adresse (la carte ne bouge jamais seule sous son doigt)
      for (const ev of ['pointerdown', 'touchstart', 'wheel', 'keydown']) S.mapEl.addEventListener(ev, () => {
        if (!S) return;
        S.followBack = false;
        S.followAsk = false;
      }, {
        passive: true
      });
      map.on('movestart', e => {
        hideTips(isOwnResize(map)); // la remise à taille du module : la bulle du profil reste (SOG-0790)
        // un mouvement qui n'est ni un cadrage du module (MODULE_MOVE) ni la remise à taille : celui de l'utilisateur, sa caméra est gardée
        if (S && !e.module && !S.selfMove && !isOwnResize(map)) {
          S.userMoved = true;
          S.gesture = true;
          if (S.follow) setFollow(false);
        }
      });
    }
  });
  if (S) {
    S.mapNew = null;
    if (!map) S.blank =
      false; // le fond sans réseau n'est pas venu non plus (pas de MapLibre, pas de WebGL) : S.plain, le fond uni sans gestes
  }
  return !!map;
}

// ---------------------------------------------------------------- design, ton, nuit
/** Design, ton ou thème du système changés : jetons relus, fond de nuit ou de jour, tout redessiné. L'observateur des
 *  attributs de <html> réagit à l'événement et n'écrit rien dans la page. Rend la fonction d'arrêt. */
export function watchTheme() {
  const onTheme = () => {
    if (!S) return;
    const t = MapsRender.tokens();
    if (JSON.stringify(t) === JSON.stringify(S.theme)) return;
    const night = t.dark !== S.theme.dark;
    S.theme = t;
    if (night && S.map) S.map.setStyle(styleNow());
    drawProfile();
    redrawSheet();
    schedule();
  };
  return onFrameTheme(
    onTheme); // le thème du cadre (frame/lib/theme.js, SOG-0720) : un seul observateur pour la page, rend la fonction qui arrête celui-ci
}
