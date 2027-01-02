// V3 maps — module Carte de l'appli Pilote, monté par le cadre (frame/SPEC.md § 3.2 ; modules/maps/SPEC.md, INTEGRATION.md,
// READING.md). La carte de route du vol prévu ou démarré (pilot/<tri>/current_flight.json), son profil vertical et la route
// modifiée sur la carte ; les cartes d'une mission redessinées d'après son YAML (#maps?mission=<ID>&map=<fichier>) ; la page
// de réglage des seuils (#maps?tune=1).
// Ce fichier : la déclaration au cadre (meta), le montage (le squelette de l'écran, les écouteurs) et le démontage. Le reste
// est rangé par sujet (SPEC § 1) :
//   · state.js : l'état partagé, les aides communes, le chargement à la demande ; texts.js : les textes ×4 ; style.js ;
//   · screen.js : boutons de la carte, état vide, notes, fond MapLibre, thème ; draw.js : le dessin de la carte ;
//   · data.js : le vol, les données d'aerodb, la vue vivante ; layers.js : modes, seuils, contenu Couches ;
//   · sheet_view.js : la feuille ; profile_view.js : le profil vertical ; procs.js : SID, STAR et approche choisies ;
//     tips.js : infobulles, vents, toucher sur la carte ;
//   · lv.js : les espaces d'un point ; vfr.js : les points de report d'un terrain ; flight_time.js : heures et vol démarré ;
//   · view_state.js : la vue retrouvée d'un montage à l'autre (cache/maps/state.json, SOG-0353) ;
//   · mission_view.js : cartes de mission ; weather.js : la coupe météo ; à la demande : edit.js (mode Édition), tune.js
//     (réglage des seuils).

import {
  meta
} from './meta.js'; // SOG-0728 : la meta du module (littéraux, sans import), lue par le cadre sans ouvrir ce fichier
import {
  S,
  setS,
  keep,
  esc,
  got,
  need,
  flightPath,
  paintUnsaved
} from './state.js';
import {
  svg
} from '../../frame/lib/icons.js';
import {
  draftOf
} from './route_draft.js'; // SOG-1029 : la route écrite dans Carburant, bornée à la lecture
import {
  TX
} from './texts.js';
import {
  STYLE
} from './style.js';
import {
  schedule,
  cancelDraw,
  mapSize
} from './draw.js';
import {
  applyFlight,
  watchFlight,
  readSettings,
  loadProcs,
  invalidate
} from './data.js';
import {
  effectiveProfile,
  fillLayers,
  fillModes,
  layersHtml,
  layersEvents,
  modesHtml,
  setPreset,
  toggleModes
} from './layers.js';
import {
  buildOverlay,
  helpAnchor,
  loadLibs,
  startTiles,
  status,
  watchTheme
} from './screen.js';
import {
  atcStart
} from './atc.js';
import {
  pelRead
} from './pelican.js';
import {
  fireRead
} from './fire.js';
import {
  hydroRead
} from './hydro.js';
import {
  makeSheet,
  sheetEvents,
  escapeKey,
  dataHead,
  sheetFit
} from './sheet_view.js';
import {
  profileEvents,
  cancelProfile
} from './profile_view.js';
import {
  hoverMap,
  linger,
  tapAt,
  llAt
} from './tips.js';
import {
  applyMission,
  loadAside,
  deriveMission,
  retryMission,
  restoreProvided,
  retryLeave,
  missionEvents,
  pilotStart
} from './mission_view.js';
import {
  viewRead,
  viewAdopt,
  viewStop,
  viewSave
} from './view_state.js';
import {
  layAgain
} from './chart_overlay.js';
import {
  weatherEvents
} from './weather.js';
import {
  covClear,
  covEvents
} from './coverage.js';
import {
  refreshAdCard
} from './vfr.js'; // SOG-0948 : la fiche du terrain lu se redessine
import {
  followAsked
} from './flight_time.js';
import {
  chooseAsk,
  chooseLoad,
  chooseStart,
  chooseEvents
} from './choose.js';
import {
  adChartsEvents
} from './ad_charts.js'; // SOG-0850 : « Superposer » sur la fiche d'un terrain
import {
  circuitEvents,
  runwaysAgain
} from './circuits.js'; // SOG-0855 : « Signaler » du désaccord VAC lue / tracé extrait
import {
  groundEvents,
  groundChanged
} from './ground.js';
import {
  lvEvents
} from './lv.js';
import {
  directEvents
} from './tips.js';
import {
  altsStart,
  altsHover
} from './alts.js';
import {
  altnStart
} from './altn.js';
import {
  followStart
} from './follow.js';
import {
  liveStart
} from './live_view.js';
import {
  adKeep,
  adBack
} from './ad_back.js'; // SOG-0874 : la fiche de terrain ouverte, rendue au retour

export {
  meta
};

/** Squelette de l'écran (SPEC § 4, § 18) : le h1 invisible, la boîte de la carte (MapLibre, la surcouche, l'état vide,
 *  l'infobulle, la carte d'un point), la feuille (en-tête : Couches, poignée, titre, « Vol entier », les trois puces, ✕ ; légende ;
 *  profil et sa ligne ; corps des contenus ; notes). */
function skeleton(ctx) {
  const T = row => esc(ctx.t(row)),
    chip = (attr, icon, label, on) => `<button type="button" class="mp-chip" ${attr} aria-pressed="${on}" title="${T(label)}" aria-label="${T(label)}">${svg(icon, { size: 20 })}</button>`;
  return `<style>${STYLE}</style>
<h1 class="mp-sr">${T(TX.title)}</h1>
${ctx.query?.tune ? '<section class="mp-tune f-card" aria-live="off"></section>' : ''}
<div class="mp-main"><div class="mp-box"><div class="mp-map"></div><canvas class="mp-over" aria-hidden="true"></canvas>
<div class="mp-empty f-card" hidden aria-live="polite"></div>
<div class="mp-tip f-card" hidden role="tooltip"></div>
<div class="mp-tip mp-pcard f-card" hidden role="dialog"></div>
<div class="mp-mbar f-card" hidden></div>
<div class="mp-find f-card" hidden></div>
<div class="mp-alts f-card" hidden></div>
</div>
<div class="mp-follow" hidden></div></div>
<div class="mp-data f-sheet-panel" hidden><div class="mp-dhead f-sheet-head"><div class="mp-chips mp-chips-l">${chip('data-mp="layers"', 'layers', TX.layers, false).replace('class="mp-chip"', 'class="mp-lchip"')}</div><span class="mp-mslot" data-mchip></span><span class="mp-unsaved" data-mp-unsaved hidden title="${T(TX.unsaved)}">${svg('alert', { size: 16 })}<span>${T(TX.unsaved)}</span></span><button type="button" class="mp-grip f-sheet-grip" aria-expanded="true" aria-label="${T(TX.sheetSize)}"><b class="mp-dtitle f-sheet-title"></b></button><div class="mp-chips" role="group" aria-label="${T(TX.segLabel)}"><button type="button" class="mp-whole" hidden title="${T(TX.winWholeHelp)}" aria-label="${T(TX.winWholeHelp)}">${T(TX.winWhole)}</button>${chip('data-view="profile"', 'chart', TX.dataProfile, true)}${chip('data-view="weather" disabled aria-disabled="true"', 'cloud', TX.wxTitle, false)}${chip('data-view="nav" disabled aria-disabled="true"', 'table', TX.navTitle, false)}${chip('data-legend disabled aria-disabled="true"', 'info', TX.legend, false)}${chip('data-notes hidden', 'note', TX.notesN, false).replace('</button>', '<i class="f-dot" data-kind="accent" aria-hidden="true"></i></button>')}</div><button type="button" class="mp-dclose f-sheet-close" data-dclose hidden aria-label="${T(TX.close)}" title="${T(TX.close)}">✕</button></div><div class="mp-legend" role="region" hidden aria-label="${T(TX.legend)}"></div>
<div class="mp-dprof"><p class="mp-gapnote" hidden role="status"></p><div class="mp-spsel f-card" hidden></div><div class="mp-prof" hidden role="img" aria-label="${T(TX.profileLabel)}"><canvas class="mp-pc"></canvas><canvas class="mp-pcur"></canvas>
<div class="mp-tip f-card" hidden role="tooltip"></div></div>
<div class="mp-strip" aria-live="polite"></div></div>
<div class="mp-dbody f-sheet-body" hidden role="region" tabindex="-1"></div>
<div class="mp-notes f-muted f-scroll-hint f-snap-y" aria-live="polite"></div></div>`;
}

export async function mount(el, ctx) {
  performance.mark('maps:mount');
  setS({
    el,
    ctx,
    missionId: ctx.query?.mission || '', // l'adresse d'abord ; sinon la mission du vol (deriveMission, plus bas)
    stops: [],
    find: {
      on: false,
      pick: null,
      pin: null,
      list: null
    }, // la loupe (find.js, SOG-0491)
    edit: {
      on: false,
      undo: null, // posée au premier chargement du mode (edit.js, createUndo)
      drag: null
    },
    route: {
      points: []
    },
    map: null,
    plain: false,
    noted: {},
    // le mode « choisir sur la carte » (#maps?choose=dep|arr&icao=LFXX, V3 § 10.23) : la demande est lue et retirée de l'adresse
    // tout de suite ; null hors du mode
    choose: chooseAsk(ctx),
    // « Suivre » demandé par l'adresse (#maps?follow=1, le geste « Vol en cours › Carte », SOG-0207) : lu et retiré de l'adresse tout de suite
    followAsk: followAsked(ctx)
  });
  const me = S; // D349 : un montage abandonné pendant une attente (le volet quitté) ne continue jamais sur l'état du montage suivant
  el.innerHTML = skeleton(ctx);
  const q = s => el.querySelector(s),
    lay = document.createElement('div');
  lay.innerHTML = layersHtml(ctx);
  Object.assign(S, {
    box: q('.mp-box'),
    mapEl: q('.mp-map'),
    canvas: q('canvas.mp-over'),
    stEl: q('.mp-empty'),
    mbarEl: q('.mp-mbar'),
    findEl: q('.mp-find'),
    altsEl: q('.mp-alts'),
    followEl: q('.mp-follow'),
    profBox: q('.mp-prof'),
    pc: q('canvas.mp-pc'),
    pcur: q('canvas.mp-pcur'),
    stripEl: q('.mp-strip'),
    selEl: q('.mp-spsel'),
    layersEl: lay.firstElementChild, // le contenu Couches, gardé : posé dans la feuille à son ouverture
    cardEl: q('.mp-pcard'),
    dataEl: q('.mp-data'),
    dheadEl: q('.mp-dhead'),
    gripEl: q('.mp-grip'),
    notesEl: q('.mp-notes'),
    dtitleEl: q('.mp-dtitle'),
    dcloseEl: q('.mp-dclose'),
    mslotEl: q('.mp-mslot'), // SOG-0617 : la puce de la mission du vol
    unsavedEl: q('.mp-unsaved'), // SOG-0707 : le signe « Non gardé » (une édition tenue en mémoire seulement)
    segEl: q('.mp-chips:not(.mp-chips-l)'),
    segBtns: [...el.querySelectorAll('.mp-chip[data-view]')],
    legendBtn: q('.mp-chip[data-legend]'),
    notesBtn: q('.mp-chip[data-notes]'), // les notes de la feuille, atteintes d'un toucher (l'ergonome, 24 déc. 2026)
    wholeBtn: q('.mp-whole'),
    legendEl: q('.mp-legend'),
    dprofEl: q('.mp-dprof'),
    gapEl: q('.mp-gapnote'),
    dbodyEl: q('.mp-dbody'),
    tipEl: q('.mp-box .mp-tip:not(.mp-pcard)'),
    ptipEl: q('.mp-prof .mp-tip')
  });
  buildOverlay(ctx, modesHtml(ctx));
  ctx.helpAnchor?.(helpAnchor);
  if (ctx.query?.tune) el.classList.add('mp-tuning'); // la racine défile d'elle-même, la feuille est verrouillée
  S.sh = makeSheet(el);
  S.stops.push(() => S.sh?.stop());
  // le panneau des modes se ferme d'un toucher sur la feuille (la carte le ferme elle-même) ; ses choix
  el.addEventListener('pointerdown', e => {
    if (e.pointerType === 'touch') keep.touchAt = performance.now();
    if (!S.modeOpts.hidden && !e.target.closest('.mp-box')) toggleModes(false);
  }, true);
  S.modeOpts.addEventListener('click', e => {
    const m = e.target.closest('[data-mode]')?.dataset.mode;
    if (!m) return;
    toggleModes(false);
    if (m !== S.preset) setPreset(m);
  });
  S.stops.push(missionEvents(), ...profileEvents(), ...weatherEvents(), chooseEvents(), groundEvents(), adChartsEvents(), covEvents(),
    circuitEvents());
  layersEvents();
  sheetEvents();
  // fond uni (sans MapLibre) : la boîte reçoit le survol et le toucher
  // (rien avant que le rendu soit chargé : le survol d'une carte qui n'a pas ses bibliothèques lisait MapsRender, « MapsRender is not defined » à chaque mouvement)
  const plainUi = e => S.map || !window.MapsRender || e.target.closest('.mp-tip, .f-overlay');
  S.box.addEventListener('pointermove', e => {
    if (plainUi(e) || e.pointerType !== 'mouse') return;
    const r = S.box.getBoundingClientRect();
    hoverMap(e.clientX - r.left, e.clientY - r.top);
  });
  S.box.addEventListener('pointerleave', e => {
    if (e.pointerType !== 'mouse') return;
    if (S.tipEl && !S.tipEl.hidden) S.tipEl.hidden =
      true; // le pointeur quitte la carte : son infobulle ne le suit pas ailleurs (SOG-0192)
    linger('map');
    if (S.altHoverMap != null) altsHover(-1e5, -1e5); // le tracé survolé est lâché avec la carte
  });
  S.box.addEventListener('click', e => {
    if (plainUi(e)) return;
    const r = S.box.getBoundingClientRect(),
      x = e.clientX - r.left,
      y = e.clientY - r.top,
      ll = llAt(x, y);
    if (ll) tapAt(x, y, ll.lat, ll.lon);
  });
  // Échap, une chose par appui, en phase de capture (avant l'écouteur du cadre, qui quitterait le plein écran) ; retenue
  // seulement quand le module a fermé quelque chose
  const onKey = e => {
    if (e.key !== 'Escape' || !S || e.defaultPrevented || document.querySelector('.f-modal') || !S.el.getClientRects().length) return;
    if (escapeKey()) e.preventDefault();
  };
  document.addEventListener('keydown', onKey, true);
  S.stops.push(() => document.removeEventListener('keydown', onKey, true));
  // « Aussi ici » dépliée : sa ligne vient sous le doigt (le contenu défile dans la feuille)
  S.dbodyEl.addEventListener('toggle', e => {
    if (e.target.open) e.target.scrollIntoView({
      block: 'nearest'
    });
  }, true);
  // liens des notes et de l'état vide ; le bouton qui active la position (le geste est nécessaire à la permission)
  el.addEventListener('click', e => {
    if (e.target.closest('[data-live]')) return ctx.live?.enable?.();
    const go = e.target.closest('[data-go]')?.dataset.go;
    if (go) location.hash = `#${go}`;
  });
  try {
    await loadLibs();
  } catch (
    e) { // une bibliothèque qui ne vient pas (fichier absent ou d'une autre version) : la Carte le dit, elle n'est pas à demi montée
    if (S === me) ctx.notify?.(ctx.t(TX.libsFailed, {
      m: e?.message || String(e)
    }), 'err');
    return;
  }
  if (S !== me) return;
  S.theme = MapsRender.tokens();
  S.stops.push(watchTheme());
  const ui = (await ctx.data.get('cache/maps/ui.json').catch(() => null)) || {};
  if (S !== me) return; // la Carte a été quittée pendant la lecture (chaque reprise après une attente vérifie que S est encore le sien)
  await readSettings();
  if (S !== me) return;
  S.stops.push(ctx.data.watch('airline/map_profiles.json', async () => {
    if (S !== me) return;
    await readSettings();
    if (S !== me) return;
    if (!S.missionId) S.profile = effectiveProfile();
    invalidate();
    if (S.dpanel === 'layers') fillLayers();
    got('tune')?.tuneSrc();
    schedule();
  }));
  S.preset = TX.presets[ui.preset] ? ui.preset : 'auto';
  S.layers = ui.layers && typeof ui.layers === 'object' ? ui.layers : {};
  S.layOpacity = Number.isFinite(ui.opacity) && ui.opacity >= .1 && ui.opacity <= 1 ? ui.opacity :
    null; // un fichier de l'appareil : vérifié, borné
  S.mthemes = Object.fromEntries(Object.entries(ui.mission && typeof ui.mission === 'object' ? ui.mission : {}).filter(([k, v]) => k
    .length < 200 && ['vfr', 'ifr', 'base', 'yaml'].includes(v)).slice(-60));
  fillModes();
  await deriveMission();
  if (S !== me) return;
  // le vol nomme une mission que la liste du dépôt ne donne pas encore (premier chargement : l'arbre arrive après le montage) : la Carte la reprend dès que la liste
  // change, le bandeau apparaît sans rechargement (SOG-0196)
  if (!S.missionId && S.missionWanted) {
    S.missionWatch = true; // (dit pour les essais)
    S.stops.push(S.ctx.data.watch('missions/', () => retryMission()));
  }
  // la vue d'un montage précédent (cache/maps/state.json, SOG-0353) : la carte fournie qu'il montrait (si la mission la déclare encore ; l'adresse, ?flight=, passe avant), puis son cadrage
  const vst = await viewRead();
  if (S !== me) return;
  S.stops.push(viewStop());
  if (vst?.file && !S.missionId && !ctx.query?.flight) await restoreProvided(vst.file);
  if (S !== me) return;
  if (S.missionId) await applyMission(S.mission?.id === S.missionId);
  else {
    await applyFlight();
    if (S?.missionAside) loadAside(); // la surimpression arrive quand elle arrive : la carte du vol n'attend pas la mission
  }
  if (S !== me) return;
  viewAdopt(vst);
  // SOG-0966 : la carte posée revient avec la vue (sa clé cherchée dans l'index de CE poste, le calage en vigueur) ; poser ou retirer réécrit la vue
  S.laidChanged = () => viewSave();
  if (vst?.laid) layAgain(vst.laid);
  paintUnsaved(); // SOG-0707 : un travail tenu en mémoire seulement avant le démontage de la Carte : son signe est là dès le montage
  // SOG-0608 : ce que le stockage avait refusé avant que la Carte soit quittée (l'édition de la route, la sortie d'une mission) est réécrit au retour : au montage, et — Réglages étant un écran du
  // cadre posé PAR-DESSUS la Carte, qui reste montée (le pilote y va libérer de la place) — quand l'adresse redevient celle de la Carte
  retryHeld();
  const onReturn = () => {
    if (S && /^#maps(?:[?/]|$)/.test(location.hash)) retryHeld();
  };
  addEventListener('hashchange', onReturn);
  S.stops.push(() => removeEventListener('hashchange', onReturn));
  const onLayout = () => S && status(); // vue double ouverte ou fermée : « Ouvrir Carburant » paraît ou disparaît
  addEventListener('frame-layout', onLayout);
  S.stops.push(() => removeEventListener('frame-layout', onLayout));
  // mode « choisir sur la carte » : les procédures du terrain sont lues avant le fond, qui part de la vue qu'elles donnent (S.fit)
  if (S.choose) {
    await chooseLoad();
    if (S !== me) return;
  }
  // fond à tuiles si possible, sinon fond uni ; la feuille posée d'abord à sa hauteur (la carte a sa taille finale avant sa caméra),
  // rien dessiné pendant le chargement du fond : la première image est la bonne (SPEC § 5, une ouverture, une image)
  dataHead();
  sheetFit();
  S.tilesWait = true;
  // sans vol, le terrain habituel connu : le fond autour de lui (l'ergonome, 24 déc. 2026)
  const wantTiles = !!(S.route.points.length || S.missionId && S.mission || S.home),
    tiles = wantTiles ? await startTiles() : false;
  if (S !== me) return;
  S.tilesWait = false;
  if (!tiles) {
    S.plain = true;
    // le fond abandonné alors que le navigateur se dit en ligne (le style répond 5xx, une source ne vient pas, le délai) : dit une fois, en notification flottante (SOG-0512 : le fond uni n'a ni zoom ni déplacement, le pilote sait pourquoi) ;
    // hors ligne le fond uni est attendu, la note de la feuille suffit
    if (wantTiles && navigator.onLine !== false) ctx.notify?.(ctx.t(TX.plain), 'warn');
  }
  if (ctx.query?.tune) {
    const T = await need('tune').catch(() => null);
    if (S !== me) return;
    T?.tuneSetup(el.querySelector('.mp-tune'));
  }
  status();
  if (S.choose) chooseStart();
  schedule();
  adBack(); // SOG-0874 : la fiche de terrain laissée ouverte (même vol), et son défilement
  if (!S.missionId || S.missionAside) S.stops.push(...
    watchFlight()
  ); // la fenêtre d'un vol suit le vol même quand une carte fournie y est déjà montrée (le choix peut venir avant la fin du montage, SOG-0251)
  S.stops.push(altsStart()); // les itinéraires que Carburant propose (SOG-0134 a)
  S.stops.push(altnStart()); // les terrains de dégagement que Carburant propose (SOG-0398, lot 2)
  S.stops.push(pilotStart()); // les tiroirs ouverts de la mission montrée (SOG-0448 : le document d'Affectation)
  // les contrôleurs en ligne IVAO / VATSIM (SOG-0094) : la Carte prend la lecture du veilleur du cadre (ctx.atc, SOG-0381)
  S.stops.push(atcStart());
  pelRead(); // les pélicandromes de l'appareil : sans fichier, leur case le dit (groupe « Feu et secours »)
  fireRead(); // les zones d'écopage et les hôpitaux (SOG-1026, fire.js)
  hydroRead(); // les plans d'eau de BASULM, sous la case « Plan d'eau » (SOG-0846, lot 2)
  S.stops.push(lvEvents()); // la fiche d'un espace de la liste (SOG-0163)
  S.stops.push(followStart()); // le suivi du vol (SOG-0304) : sous la carte au téléphone, une colonne de 340 px dès 1 000 px
  S.stops.push(
    liveStart()); // SOG-0753 : le repère et la trace des relevés du simulateur, 2 s au sol en mouvement (frame : ctx.live.watch et want)
  S.stops.push(directEvents()); // « Direct vers ce point » des fiches : l'adresse de Carburant, jamais le vol (SOG-0088)
  if (ctx.aerodb?.on) S.stops.push(ctx.aerodb.on('change', e => {
    if (!S || (e?.aircraft && !e.zone && !e.changed)) return; // la base appareils ne touche pas la carte
    if (e?.ground) groundChanged(e.ground, !!e
      .groundFailed); // le sol d'un terrain lu à la suite de ses procédures : le panneau Sol le relit
    if (e?.coverage || e?.refreshed) covClear(); // couverture des procédures : redemandée au prochain dessin
    // procédures d'un terrain relues (« Lire » / « Relire » de Carburant : { procedures: OACI }) : celles du vol aussi, quand
    // c'est son départ ou son arrivée
    const r = S.route?.flight?.route,
      k = String(e?.procedures || '').toUpperCase();
    if (k) runwaysAgain(k); // B2 (a) : ses pistes relues (la première réponse, avant toute lecture, était gardée tout le montage)
    if (k && r && [r.dep, r.arr].some(x => String(x || '').toUpperCase() === k)) {
      S.procsKey = null;
      loadProcs();
    }
    // SOG-0948 : le terrain épinglé vient d'être lu (le bouton de sa fiche, ou Carburant) : sa fiche se redessine seule — sa section « Cartes » redemandée (la
    // ligne VAC vient de l'index que la lecture a pu construire), sa ligne de couverture avec covClear
    if (k && k === String(S.vfrPin || '').toUpperCase()) {
      S.adCharts = null;
      refreshAdCard();
    }
    if (e?.coverage && !e.refreshed && !e.zone && !e.changed) return schedule(); // ni zone ni fichier d'espaces : rien à relire
    S.dataEpoch = (S.dataEpoch || 0) + 1; // la base a changé : ce que l'appareil a gardé de ses lectures ne vaut plus
    invalidate(); // relue au prochain dessin, montrée telle quelle jusque-là
    if (e?.refreshed) { // la base a été relue (Paramètres) : les procédures du vol aussi
      S.procsKey = null;
      loadProcs();
    }
    schedule();
  }), ctx.aerodb.on('state', () => S && status()));
  // un seul observateur de taille : il ne dessine rien, il demande à la feuille sa taille arrêtée (onSettle, SPEC § 7.5)
  const ro = new ResizeObserver(() => S?.sh.settle());
  for (const e of [el, S.box, S.dbodyEl, S.profBox]) ro.observe(e);
  // retour d'un onglet caché ou d'une page gelée : taille reprise, surcouche redessinée
  const back = () => {
    if (document.hidden || !S) return;
    mapSize();
    schedule();
  };
  // un point de la route survolé ailleurs (la liste de la route de Carburant, le profil) : surligné sur la carte avec ses tronçons, sans recadrer (SOG-0321) ; contrat : window event
  // « route-point-hover » { detail: { id } } (id de la route, majuscules ou non ; null ou absent : plus de surlignage)
  const hl = e => {
    const id = String(e?.detail?.id ?? '').trim().toUpperCase().slice(0, 40) || null;
    if (!S || S.hlPoint === id) return;
    S.hlPoint = id;
    schedule();
  };
  // SOG-1029 : la route que Carburant écrit, pendant la frappe (routecomplete.js) : dessinée par-dessus, sans recadrer ni zoomer ; contrat : window
  // « route-draft » { detail: { route, cands, ray, airway } | null } (route_draft.js, INTEGRATION.md) ; null : plus rien
  const draft = e => {
    if (!S) return;
    const d = draftOf(e?.detail);
    if (!d && !S.draft) return;
    S.draft = d;
    schedule();
  };
  window.addEventListener('route-point-hover', hl);
  window.addEventListener('route-draft', draft);
  document.addEventListener('visibilitychange', back);
  window.addEventListener('pageshow', back);
  document.addEventListener('resume', back);
  S.stops.push(() => {
    window.removeEventListener('route-point-hover', hl);
    window.removeEventListener('route-draft', draft);
    document.removeEventListener('visibilitychange', back);
    window.removeEventListener('pageshow', back);
    document.removeEventListener('resume', back);
    ro.disconnect();
  });
}

/** SOG-0608 : réécrit ce que le stockage avait refusé pour ce vol (l'édition de la route, la sortie de la mission) ; sans effet s'il n'y a rien. */
function retryHeld() {
  if (!S) return;
  if (keep.refused.has(flightPath())) need('edit').then(m => m.retryRefused(), () => {});
  if (keep.refusedLeave.has(flightPath())) retryLeave();
}
export function unmount() {
  if (!S) return;
  adKeep(); // SOG-0874 : la fiche de terrain ouverte, gardée pour le retour (ad_back.js)
  for (const f of S.stops) try {
    f?.();
  } catch {
    /* déjà arrêté */
  }
  if (S.edit.saveT) {
    clearTimeout(S.edit.saveT);
    S.edit.flush?.(); // le dernier geste du mode Édition est écrit tout de suite
  }
  clearTimeout(S.adHoldT); // l'attente de la fiche d'un terrain (vfr.js) : la Carte quittée, plus rien à refaire
  clearTimeout(S.circSlotT);
  cancelDraw();
  cancelProfile();
  for (const c of [S.canvas, S.frame?.bmp, S.pc, S.pcur, S.under, S.chartCv, S.frame?.bmpU])
    if (c) c.width = c.height = 0; // les pixels rendus tout de suite, sans attendre le ramasse-miettes (SOG-0067)
  try {
    S.map?.remove();
  } catch {
    /* déjà retirée */
  }
  S.modeOpts?.remove();
  setS(null);
}
