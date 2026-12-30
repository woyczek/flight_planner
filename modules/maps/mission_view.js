// V3 maps — cartes de mission (modules/maps/SPEC.md § 15) : #maps?mission=<ID>&map=<fichier> redessine une carte d'après le
// YAML de la mission (mission.js) : son profil d'affichage, son emprise, ses points et zones, son cheminement ; le choix du vol
// ou de la mission et de sa carte est dans le contenu Couches.

import {
  S,
  esc,
  tt,
  flightPath,
  setData,
  setHtml,
  keep,
  four,
  failNote,
  holdMemory,
  releaseMemory
} from './state.js';
import {
  chipsTop
} from './chart_overlay.js';
import {
  unwrapLons
} from '../../frame/lib/geo.js';
import {
  textFromPoints
} from '../../frame/lib/route_text.js';
import {
  rewrite
} from '../../frame/lib/current_flight.js'; // lire, calculer, écrire sans écraser un autre écran (put conditionnel, Frame)
import {
  TX
} from './texts.js';
import {
  schedule,
  relief
} from './draw.js';
import {
  viewOf,
  saveUi,
  invalidate,
  applyFlight
} from './data.js';
import {
  themeProfile,
  effectiveProfile
} from './layers.js';
import {
  header,
  status,
  showBox,
  styleFor,
  frameFlight
} from './screen.js';
import {
  buildProfile
} from './profile_view.js';
import {
  viewSave,
  viewPending,
  viewAdopt
} from './view_state.js';
import {
  pilotRoot,
  routeRead,
  drawersState,
  stateKey,
  openDocPath
} from './pilot.js';

/** Chemin du YAML d'une mission : missions/<l>_<FAMILLE>/<ID>/mission<ID>.yaml (l'identifiant capturé). */
const MISSION_YAML = /^missions\/[^/]+\/([^/]+)\/mission[^/]*\.ya?ml$/i;
/** Missions du dépôt (chemins du YAML de chaque dossier ; liste de l'arbre, rien n'est lu) : [{ id, path }]. */
async function missionList() {
  const paths = await S.ctx.data.list('missions/').catch(() => null) || [];
  return paths.map(path => ({
    id: MISSION_YAML.exec(path)?.[1],
    path
  })).filter(x => x.id).sort((a, b) => a.id.localeCompare(b.id));
}
/** Le rôle d'un point de mission, dit dans la langue (départ, arrivée, cible, dégagement, rendez-vous) ; '' sans rôle connu. */
export const roleText = p => {
  const k = TX.mRoles[p.role] ? p.role : /^RDV|^RENDEZ/i.test(p.id || '') ? 'RDV' : '';
  return k ? tt(TX.mRoles[k]) : '';
};
/** Sans mission dans l'adresse : la Carte lit celle du vol courant (flight.mission, écrit par « Préparer ce vol ») et se montre comme
 *  pour #maps?mission=<ID> ; #maps?flight=1 (le bandeau retiré, ou le vol choisi dans Couches) garde le vol et ses couches. Une
 *  mission que le dépôt n'a pas (ou un mode « choisir sur la carte », un réglage) laisse le vol. Pose S.missionId. */
export async function deriveMission() {
  const q = S.ctx.query || {};
  if (S.missionId || q.flight || q.tune || q.choose) return;
  const f = await S.ctx.data.get(flightPath()).catch(() => null);
  if (!S) return;
  const id = typeof f?.mission === 'string' ? f.mission.trim() : '';
  if (!/^[A-Za-z0-9][A-Za-z0-9_.-]{0,40}$/.test(id) || f?.started?.at) return; // un vol démarré se regarde en vol
  const list = await missionList();
  if (!S) return;
  if (list.some(x => x.id === id)) {
    S.missionAside =
      id; // SOG-0193 L1 : le vol reste en vue vol, la mission passe en surimpression (zones, points à rôle, fenêtre) ; S.missionId ne vient que de l'adresse
    S.missionWanted = '';
  } else S.missionWanted =
    id; // le vol nomme une mission que la liste ne donne pas (encore) : l'arbre du dépôt peut arriver après le montage (SOG-0196)
}
/** La liste des missions a changé (l'arbre du dépôt est arrivé, une synchronisation a passé) : la mission que le vol nomme est cherchée de nouveau ; trouvée, la Carte
 *  se met sur elle (bandeau compris) sans qu'on la recharge. */
export async function retryMission() {
  if (!S || S.missionId || S.missionAside || !S.missionWanted) return;
  await deriveMission();
  if (!S?.missionAside) return;
  // la carte fournie d'un montage précédent, attendue avec la liste (SOG-0353) : reprise ici si la mission la déclare, sinon la fenêtre se lit comme avant
  const pend = viewPending();
  if (pend?.file && !S.missionId && await restoreProvided(pend.file)) {
    await applyMission(true);
    if (!S) return;
    viewAdopt(pend);
    if (S.map) {
      S.userMoved = false;
      frameFlight(false); // le cadrage de l'état s'il y en a un (viewAdopt), sinon la carte choisie
    }
    schedule();
    return;
  }
  await loadAside();
}
/** Points du cheminement de la mission : route_points écrits par le studio, sinon le texte (vertical_profile.route,
 *  sinon départ, points tournants, destination) résolu par les points de la mission, puis par aerodb. */
async function missionRoute(mission) {
  const v = mission.vprof;
  if (v.routePoints.length >= 2) return v.routePoints;
  const text = MapsMission.routeTokens(mission),
    own = new Map(),
    K = MapsMission.keyNorm;
  for (const p of mission.points) {
    if (p.id) own.set(K(p.id), p);
    if (p.name) own.set(K(p.name), p);
  }
  for (const z of mission.zones) own.set(K(z.id), z);
  const ext = new Map();
  if (S.ctx.aerodb)
    for (const tok of new Set(text.split(/[\s,;]+/).map(t => t.split('/')[0].trim()).filter(Boolean)))
      if (!own.has(K(tok)) && /^[A-Z0-9]{2,5}$/i.test(tok)) {
        const c = await S.ctx.aerodb.coords(tok).catch(() => null);
        if (c) ext.set(tok.toUpperCase(), c);
      }
  const resolve = name => {
    const p = own.get(K(name)) || ext.get(String(name).toUpperCase());
    return p ? {
      name: p.id || name,
      lat: p.lat,
      lon: p.lon
    } : null;
  };
  try {
    // niveaux du texte gardés (lvl : niveau de croisière à partir du point ; alt : altitude à atteindre au point)
    return SiaProfile.parseRoute(text, resolve).points.map(p => ({
      id: p.name,
      lat: p.lat,
      lon: p.lon,
      ...(Number.isFinite(p.alt) ? {
        alt: p.alt
      } : {}),
      ...(p.lvl ? {
        lvl: p.lvl
      } : {})
    }));
  } catch {
    return [];
  }
}
/** La mission lue (YAML du dépôt, analysé) dans S.mission, ou S.missionError ; commun à la vue mission (applyMission) et à la surimpression (loadAside). */
async function loadMission(id, reuse = false) {
  const me = S; // ce montage : une lecture qui finit après un remontage n'écrit pas dans le suivant (D172)
  // la mission de la fenêtre est déjà lue (loadAside) : le choix d'une carte fournie ne la relit pas (liste du dépôt, puis fichier attendu : lent sur un poste chargé, et la carte n'apparaissait qu'après un
  // aller-retour d'écran, SOG-0196 refusé le 11/11 à 20 h 17)
  if (reuse && S.mission && S.mission.id === id && !S.missionError) return;
  const q = {
      mission: id
    },
    list = await missionList(),
    hit = list.find(x => x.id === q.mission);
  if (S !== me) return;
  S.missions = list;
  S.mission = null;
  S.missionError = '';
  if (!hit) S.missionError = tt(TX.missionMissing, {
    m: q.mission
  });
  else try {
    const r = await S.ctx.data.read(hit.path, {
        policy: 'reference',
        wait: true
      }),
      text = typeof r?.value === 'string' ? r.value : r?.text;
    if (S !== me) return; // la Carte a été quittée pendant la lecture
    if (!text) throw new Error('empty');
    // ce que le pilote peut voir (SOG-0448) : les lieux d'un tiroir fermé ne sont ni lus ni dessinés ; une mission sans tiroir est lue comme avant
    const root = window.jsyaml.load(text),
      st = await drawersState(S.ctx, hit.id);
    if (S !== me) return;
    S.mission = MapsMission.parse(pilotRoot(root, st.opened, st.mine));
    S.mission.routeRead = routeRead(root, st.opened, st.mine); // l'ordre de la route : celui du lecteur (SOG-0684)
    S.missionShown = {
      id: hit.id,
      key: stateKey(st)
    };
    S.mission.id ||= hit.id;
    S.missionRev = r.rev || '';
  } catch (e) {
    S.missionError = tt(TX.missionBad, {
      e: e?.message || e
    });
  }
}
/** Ce que le pilote voit d'une mission à tiroirs change quand un tiroir s'ouvre (SOG-0448) : « Affectation » récrit son document sur l'appareil ; la mission montrée est
 *  alors relue, et dessinée de nouveau avec les lieux du tiroir. Rien n'est refait quand l'état lu est celui déjà montré. L'état est relu aussi UNE fois à la pose de
 *  l'écoute (comme altnStart) : le document a pu changer entre la lecture de la mission et la fin du montage. Rend l'arrêt. */
export function pilotStart() {
  const check = async paths => {
    const me = S,
      shown = S?.missionShown;
    if (!shown || (paths && !paths.some(p => p === openDocPath(shown.id)))) return;
    const st = await drawersState(S.ctx, shown.id);
    if (S !== me || S.missionShown?.id !== shown.id || stateKey(st) === S.missionShown.key) return;
    if (S.missionId === shown.id) serial(() => applyMission(false));
    else if (S.missionAside === shown.id) loadAside();
  };
  const stop = S?.ctx?.data?.watch?.('cache/missions/', check);
  check(null);
  return () => stop?.();
}
/** Le vol nomme une mission (SOG-0193 L1) : la Carte reste en vue vol (météo, procédures, Édition, couches, itinéraires) et la mission passe en surimpression : ses zones,
 *  ses points à rôle, sa fenêtre ; la carte de la mission (cartes fournies, vues) est un lien de la fenêtre. */
export async function loadAside() {
  const me = S; // ce montage : une lecture qui finit après un remontage n'écrit pas dans le suivant (D172)
  if (!S?.missionAside) return;
  const id = S.missionAside;
  bannerFill(); // la fenêtre est là avant la lecture : elle dit qu'elle charge (SOG-0312)
  await loadMission(id);
  if (S !== me) return;
  if (S.missionAside !== id) { // le vol a cessé de nommer cette mission pendant la lecture (SOG-0251) : elle ne revient pas
    if (!S.missionAside && !S.missionId) S.mission = null;
    return;
  }
  S.missionPts = S.mission ? S.mission.points.map(p => ({
    ...p,
    sub: roleText(p)
  })).filter(p => p.sub) : null; // ceux qui ont un rôle (départ, arrivée, cible, rendez-vous…) : les autres sont ceux du vol
  bannerFill();
  schedule();
}
/** Une carte fournie choisie dans la fenêtre d'un vol (SOG-0196) : montrée sur place, dans le volet de la Carte, sans changer l'adresse (Carburant reste à côté) ; la Carte
 *  passe en vue mission (S.missionId) tant que cette carte est montrée, le vol et ses couches reviennent par « Vol » (leaveProvided). */
export const showProvided = file => serial(async () => {
  if (!S?.missionAside || !S.mission) return;
  S.missionId = S.missionAside;
  S.mapWanted = file;
  await applyMission(true);
  if (!S) return;
  if (S.map) {
    S.userMoved = false;
    frameFlight(true); // la carte choisie est cadrée (SOG-0184 b)
  }
  schedule();
  viewSave(); // la carte montrée se retrouve au montage suivant (SOG-0353)
});
/** SOG-0353 : la carte fournie qu'un montage précédent montrait (cache/maps/state.json, vérifié par view_state.js) est montrée de nouveau au montage ; le fichier doit être UN de ceux
 *  que la mission déclare (jamais un chemin pris tel quel). Rend vrai si elle est posée (S.missionId, S.mapWanted : applyMission la dessine) ; la mission lue reste dans S.mission. */
export async function restoreProvided(file) {
  const me = S,
    id = S.missionAside;
  if (!id || !file) return false;
  await loadMission(id);
  if (S !== me || S.missionAside !== id || !S.mission || S.missionError || !S.mission.maps.some(x => x.file === file)) return false;
  S.missionId = id;
  S.mapWanted = file;
  return true;
}
/** Retour au vol depuis la carte fournie montrée sur place : le vol, ses couches et son fond reviennent, la mission en surimpression. */
export const leaveProvided = () => serial(async () => {
  if (!S?.missionAside || !S.missionId) return;
  const before = S.map ? styleFor() : '';
  S.missionId = '';
  S.mapWanted = '';
  S.mapDef = null;
  await applyFlight(false);
  if (!S) return;
  restyle(before);
  missionUi();
  await loadAside();
  viewSave();
});
/** Le vol nomme maintenant une mission que la Carte n'a pas (« Préparer ce vol » pendant que la Carte est ouverte à côté, SOG-0312 : « le sélecteur de carte n'apparaît qu'après un aller-retour ») :
 *  la mission est cherchée comme au montage, la fenêtre est là tout de suite (elle dit qu'elle charge), puis la mission se lit. */
export const gainMission = () => serial(async () => {
  if (!S || S.missionAside || S.missionId) return;
  const me = S;
  await deriveMission();
  if (S !== me || !S.missionAside) return;
  missionUi();
  await loadAside();
});
/** Le vol ne nomme plus la mission (« Nouveau vol », la croix de la fenêtre, un autre poste) : la Carte la quitte — plus de fenêtre, plus de points ni d'objets de mission, la carte fournie montrée
 *  sur place rend le vol (SOG-0251). Le vol est relu du dépôt : c'est lui qui dit quelle mission est active. */
export const followMission = () => serial(async () => {
  if (!S?.missionAside) return;
  const me = S,
    f = await S.ctx.data.get(flightPath()).catch(() => null);
  if (S !== me) return;
  const id = typeof f?.mission === 'string' ? f.mission.trim() : '';
  if (id === S.missionAside) return;
  const was = S.missionId,
    before = S.map ? styleFor() : '';
  S.missionAside = '';
  S.mission = null;
  S.missionPts = null;
  S.mapWanted = '';
  S.mapDef = null;
  S.missionId = '';
  if (was) {
    await applyFlight(false);
    if (S !== me) return;
    restyle(before);
  }
  if (id) await deriveMission(); // le vol nomme une autre mission : la fenêtre est celle-là
  missionUi();
  if (S.missionAside) await loadAside();
  bannerFill();
  schedule();
  viewSave();
});
/** Le vol `cur` sans sa mission ni ses verrous (mission: null, missionCategory vide, route.locks et lock / mission des points retirés) : pure, le calcul
 *  que rewrite refait sur le vol relu quand un autre écran a écrit entre la lecture et l'écriture. */
function leftOf(cur) {
  const r = {
    ...(cur.route || {})
  };
  delete r.locks;
  // les points que la mission imposait (lock « mission ») partent avec elle (SOG-0311 : « les tracés restent ») — sauf le départ et l'arrivée du vol, dont on ne retire que
  // la marque ; les points du pilote restent ; le texte de la route est refait des points restants
  const was = r.points || [],
    last = was.length - 1,
    pts = was.filter((p, i) => i === 0 || i === last || !(p && p.lock === 'mission')).map(({
      lock,
      mission,
      ...p
    }) => p);
  if (pts.length !== was.length) {
    const un = unwrapLons(pts);
    r.text = textFromPoints(pts, r.text || '', was);
    r.distanceNm = pts.length >= 2 ? Math.round(MapsRender.distances(un).pop() * 10) / 10 : 0;
    r.trackDeg = pts.length >= 2 ? Math.round(MapsRender.trackOf(pts[0], pts[pts.length - 1])) : r.trackDeg;
    r.from = 'points';
    r.manual = false;
  }
  r.points = pts;
  return {
    ...cur,
    mission: null,
    missionCategory: '',
    route: r,
    by: 'maps',
    updated_at: new Date(Math.max(Date.now(), (Date.parse(cur.updated_at || '') || 0) + 1))
      .toISOString() // jamais plus vieux que le vol lu : l'écriture la plus récente l'emporte
  };
}
/** La croix de la fenêtre d'un vol : le vol est écrit sans sa mission (leftOf) ; Carburant suit, la Carte rend le vol. L'écriture est CONDITIONNELLE (le relais,
 *  30 déc. 2026, D184) : rewrite relit et recalcule si un autre écran (Carburant, un niveau tapé au même instant) a écrit entre la lecture et l'écriture — rien
 *  de ce qu'il a écrit n'est effacé. Refusée par le stockage, ou relue trois fois sans aboutir : la sortie est gardée en mémoire et réécrite au retour sur la
 *  Carte (SOG-0608, retryLeave), dite une fois — jamais une perte muette. */
async function leaveMission() {
  const me = S,
    path = flightPath();
  let w;
  try {
    w = await rewrite(me.ctx.data, path, cur => cur && S === me ? leftOf(cur) : null);
    if (!w.ok) throw Object.assign(new Error('the current flight changed under the write, three times'), {
      stale: true
    });
  } catch (e) {
    // refusée : la sortie est gardée EN MÉMOIRE et réécrite au retour sur la Carte (SOG-0608), même si la Carte a changé d'écran pendant l'écriture
    // (l'ergonome, 30/12 : jamais perdue parce que l'écran a changé) ; seule la note dépend de l'écran : elle n'est levée que sur la Carte, au premier échec
    keep.refusedLeave.add(path);
    holdMemory(me.ctx, `leave:${path}`, four(TX.memLeave), e); // tenu en mémoire seulement : le cadre le sait, l'écriture confirmée le relâche
    if (S !== me) return;
    if (!leaveNoted) {
      leaveNoted = true;
      me.ctx.notify?.(failNote(me.ctx, me.ctx.t(TX.saveHead), e, path), 'err', {
        key: LEAVE_NOTE
      }); // ma tête ; la cause est celle du cadre
    }
    return;
  }
  if (S !== me || !w.value) return; // la Carte a changé de vol, ou plus de vol à réécrire
  keep.refusedLeave.delete(path);
  releaseMemory(`leave:${path}`);
  if (leaveNoted) me.ctx.dismissNote?.(LEAVE_NOTE); // le refus d'avant n'est plus vrai : sa note part (SOG-0607)
  leaveNoted = false;
  if (S === me) await followMission();
}
let leaveNoted = false;
const LEAVE_NOTE = 'maps:leaveRefused'; // la clé de la note du refus de la sortie de la mission
/** Au montage : la sortie de la mission que le stockage avait refusée est réécrite si le vol nomme encore sa mission (SOG-0608). */
export async function retryLeave() {
  const me = S,
    path = me && flightPath();
  if (!path || !keep.refusedLeave.has(path)) return;
  const cur = await me.ctx.data.get(path).catch(() => null);
  if (S !== me) return;
  if (!cur?.mission) {
    keep.refusedLeave.delete(path); // le vol ne nomme plus sa mission (écrit ailleurs) : rien à réécrire, plus rien en mémoire seulement
    releaseMemory(`leave:${path}`);
    if (leaveNoted) me.ctx.dismissNote?.(LEAVE_NOTE);
    leaveNoted = false;
    return;
  }
  await leaveMission();
}
/** Les passages vol ↔ carte fournie se font l'un après l'autre (un choix fait pendant le précédent attend qu'il ait fini). */
let turn = Promise.resolve();
const serial = fn => turn = turn.then(fn, fn);
/** Mission (re)lue et carte choisie : profil, emprise, cheminement tracé si la carte le demande, profil vertical. */
export async function applyMission(reuse = false) {
  const me = S; // ce montage : une lecture qui finit après un remontage n'écrit pas dans le suivant (D172)
  const q = {
    ...(S.ctx.query || {}),
    ...(S.mapWanted ? {
      map: S.mapWanted // la carte fournie choisie dans la fenêtre d'un vol : montrée sur place (SOG-0196), l'adresse ne change pas
    } : {}),
    mission: S.missionId
  };
  await loadMission(q.mission, reuse);
  if (S !== me) return;
  const M = S.mission,
    m = M ? M.maps.find(x => x.file === q.map) || M.maps[0] || null : null;
  S.mapDef = m;
  S.mwants = missionLayers(familyOf(S.missionId)); // les cases « Selon le vol » cochées d'origine, selon la famille (layers.js)
  S.mthemeAuto = themeOf(m, familyOf(S.missionId)); // la vue de l'usage de la carte, ou celle que l'appareil a retenue pour elle
  const kept = S.mthemes?.[themeKey()];
  S.mtheme = kept && (kept !== 'yaml' || S.mthemeAuto === 'yaml') ? kept : S.mthemeAuto;
  S.missionPts = M ? M.points.map(p => ({
    ...p,
    sub: roleText(p)
  })) : null;
  S.vprofProfile = M?.vprof.profileDef || window.MAPS_PROFILES.find(p => p.id === 'vprof') || null;
  const pts = unwrapLons(M ? await missionRoute(M) : []); // cheminement d'un seul tenant au-delà de la ligne de changement de date
  if (S !== me) return;
  const trace = m?.trace || (M?.vprof.onMap !== false && pts.length > 1 ? 'route' : 'none'),
    shown = trace === 'route' || trace === 'both' ? pts : [];
  S.route = {
    flight: {
      profile: M?.vprof.rates || null
    },
    points: shown,
    profilePoints: pts,
    altn: null,
    levelFt: M?.vprof.cruiseFt || 0,
    updated: `${q.mission}|${m?.file || ''}|${S.missionRev || ''}`
  };
  const before = S.map ? styleFor() : '';
  S.profile = missionProfile();
  restyle(before);
  // #maps?mission=…&zone=<id> : la vue est cette zone, sauf si l'adresse désigne une carte fournie (&map=, déjà centrée sur elle, à son échelle)
  const zoneFit = q.zone && !(q.map && M?.maps.some(x => x.file === q.map)) ? MapsMission.zoneBox(M, q.zone) : null;
  S.fit = viewOf() || zoneFit || m?.extent || MapsRender.bboxOf(unwrapLons([...pts, ...(M?.points || [])]), 10) || {
    w: -5,
    s: 41,
    e: 10,
    n: 51.5
  };
  S.linePts = shown;
  S.data = null;
  S.cursor = null;
  showBox(!!M);
  header();
  missionUi();
  status();
  schedule();
  buildProfile();
}
/** Les cartes de ces types, dans une mission d'une famille SO, s'ouvrent en VFR topographique (SOG-0171) ; le commercial garde la vue du vol. */
const SO_TYPE = /^(target|cible|detail|zone)/i,
  COMMERCIAL = /^(commercial|commerciale|civil|civile)$/i;
/** Les vues d'une carte de mission selon la famille de la mission (SOG-0300 T2, la liste de l'utilisateur) : civile (commerciale) VFR, IFR, fond seul ; militaire VFR, topographique, IFR, transit basse
 *  altitude (RTBA et ravitaillement) ; secours, recherche, douane (médicale, SAR, incendie, maritime, forces de l'ordre) VFR, topographique, IFR bas, IFR haut. La vue du profil de la carte (« yaml ») s'y
 *  ajoute en tête quand la carte en porte un ; la vue retenue ou d'usage l'est aussi si la liste ne la donne pas. */
const RESCUE = /^(medevac|sar|fire|le|maritime|douane|customs|secours|recherche|rescue|search)/i,
  VIEWS = {
    civil: ['vfr', 'ifr', 'base'],
    military: ['vfr', 'topo', 'ifr', 'transit'],
    rescue: ['vfr', 'topo', 'ifrlow', 'ifrhigh']
  };
export const viewsOf = fam => VIEWS[!fam || COMMERCIAL.test(fam) ? 'civil' : RESCUE.test(fam) ? 'rescue' : 'military'];
/** Les cases du groupe « Selon le vol » de Couches cochées d'origine sur la carte d'une mission, selon sa famille (l'ergonome,
 *  7 déc. 2026) : une table CLOSE, écrite ici, jamais lue d'un fichier. Feu (le dossier F_FIRE) : les pélicandromes ; toute autre
 *  famille opérationnelle, hors commercial : les axes de ravitaillement (SOG-0184 d, comme avant) ; commercial, ou sans famille : rien. */
const FIRE = /^fire$/i,
  MISSION_LAYERS = Object.freeze({
    fire: Object.freeze(['pelican']),
    military: Object.freeze(['aar']),
    none: Object.freeze([])
  });
export const missionLayers = fam => MISSION_LAYERS[!fam || COMMERCIAL.test(fam) ? 'none' : FIRE.test(fam) ? 'fire' : 'military'];
/** Le YAML de la carte porte-t-il un profil d'affichage (sa copie, ou l'id d'un profil intégré) ? Il l'emporte alors. */
const ownProfile = m => !!(m?.profileDef || (m?.profileId && window.MAPS_PROFILES.some(p => p.id === m.profileId)));
/** La vue d'une carte de mission, d'après son usage : son profil (YAML) ; sinon VFR topo pour les cartes cible / détail / rendez-vous / zone
 *  d'une famille SO ; sinon la vue du vol (VFR topo si le vol l'est, IFR sinon). */
export const themeOf = (m, fam) => {
  const t = ownProfile(m) ? 'yaml' : fam && !COMMERCIAL.test(fam) && SO_TYPE.test(m?.type || '') ? 'vfr' : ['vfr', 'topo'].includes(S
    .preset) ? 'vfr' : 'ifr';
  return t === 'ifr' && !viewsOf(fam).includes('ifr') ? 'ifrlow' :
    t; // le « IFR » d'usage d'une famille de secours, recherche ou douane est son IFR bas
};
/** Clef de la vue retenue : la mission et sa carte. */
const themeKey = () => `${S.missionId}|${S.mapDef?.file || ''}`;
/** Le profil d'affichage de la carte de mission montrée, selon sa vue. */
function missionProfile() {
  const m = S.mapDef;
  if (S.mtheme === 'yaml' && m) {
    const c = MapsMission.profileFor(m, window.MAPS_PROFILES);
    S.profileSource = c.source;
    S.mbase = c.profile;
    S.mbaseName = c.profile?.name || '';
  } else {
    S.profileSource = S.mtheme === S.mthemeAuto ? 'theme' : 'chosen';
    S.mbase = themeProfile(S.mtheme, S.route?.levelFt || 0);
    S.mbaseName = tt(TX.mbThemes[S.mtheme] || TX.mbThemes.ifr);
  }
  return effectiveProfile(); // la vue (le fond), puis les cases de Couches : les objets sont ceux de la mission et des cases, pas de la vue
}
/** Le fond suit la vue (SOG-0171 rouvert : « VFR topo » sur un fond IFR, sans relief) : le style MapLibre change quand celui du profil a changé (carte
 *  d'une autre vue, vue choisie dans le bandeau), le relief ombré est posé ou retiré sinon. Sans carte MapLibre encore, rien : elle naît avec le bon style. */
function restyle(before) {
  if (!S.map) return;
  if (styleFor() !== before) S.map.setStyle(styleFor(), {
    diff: false // un style entier rechargé : « style.load » vient toujours (la différence entre deux styles retirerait notre relief sans rien dire)
  });
  else relief();
}
/** Le choix de la vue (bandeau) : retenu pour cette carte sur l'appareil (seulement s'il diffère de la vue de son usage), la carte redessinée. */
function setTheme(v) {
  if (!TX.mbThemes[v] || (v === 'yaml' && S.mthemeAuto !== 'yaml') || (v !== 'yaml' && !viewsOf(familyOf(S.missionId)).includes(v) && v !==
      S.mtheme)) return;
  const all = S.mthemes ||= {},
    key = themeKey();
  if (v === S.mthemeAuto) delete all[key];
  else {
    delete all[key];
    all[key] = v;
    for (const k of Object.keys(all).slice(0, -60)) delete all[k];
  }
  saveUi();
  S.mtheme = v;
  const before = S.map ? styleFor() : '';
  S.profile = missionProfile();
  restyle(before);
  invalidate();
  bannerFill();
  status();
  schedule();
  buildProfile();
}
/** Adresse de la carte choisie (le cadre remonte le module sur sa nouvelle suite d'adresse). */
function go(mission, map) {
  location.hash = mission ? `#maps?mission=${encodeURIComponent(mission)}${map ? `&map=${encodeURIComponent(map)}` : ''}` : '#maps?flight=1';
}
/** Gestes de la fenêtre de la mission (le seul endroit du choix de la mission, de sa carte fournie et de sa vue, SOG-0185 c) ; et la mission montrée
 *  relue quand son YAML change. Rend la fonction d'arrêt de l'écoute. */
export function missionEvents() {
  S.mbarEl.addEventListener('change', e => {
    if (e.target.matches('.mp-mb-sel')) {
      if (S.missionAside) e.target.value ? showProvided(e.target.value) :
        leaveProvided(); // la fenêtre d'un vol : sur place, Carburant reste à côté
      else go(S.missionId, e.target.value);
    } else if (e.target.matches('.mp-mb-theme')) setTheme(e.target.value);
  });
  S.mbarEl.addEventListener('click', e => {
    if (e.target.closest('[data-mbmin]')) { // replier : rien n'est abandonné, un bouton de la colonne la rouvre (SOG-0311)
      S.mbarFold = true;
      S.mbarLine = false; // le geste du pilote : retirer la carte posée ne la rouvre pas (K1861)
      return bannerFill();
    }
    if (e.target.closest(
        '[data-mbline]')) { // la ligne de titre (une carte posée à l'écran étroit, K1861) : « + » rend la fenêtre entière
      S.mbarLine = false;
      return bannerFill();
    }
    if (e.target.closest('[data-mbkeep]')) { // la question d'abandon, dans la fenêtre : garder (le choix sûr, aussi Échap)
      S.mbarAsk = false;
      return bannerFill();
    }
    if (e.target.closest('[data-mbyes]')) {
      S.mbarAsk = false;
      bannerFill();
      return leaveMission();
    }
    if (e.target.closest('[data-mbx]')) S.missionAside ? askAbandon() : go('',
      ''
    ); // la croix quitte la mission pour de bon : le vol est écrit sans elle, la carte fournie montrée rend le vol (SOG-0251) ; « Vol » de la liste garde la mission
  });
  const open = () => { // le bouton de la colonne rouvre la fenêtre repliée
    S.mbarFold = false;
    bannerFill();
  };
  S.missionBtn?.addEventListener('click', open);
  S.mbarRefill =
    bannerFill; // la carte posée (chart_overlay.js) replie la fenêtre à sa ligne de titre et la rend, sans importer ce module (K1861)
  const off = () => S?.missionBtn?.removeEventListener('click', open),
    id = S.missionId || S.missionAside;
  if (!id) return off;
  const stop = S.ctx.data.watch('missions/', paths => {
    if (S && (paths || []).some(p => MISSION_YAML.exec(p)?.[1] === id)) S.missionId ? applyMission() : loadAside();
  });
  return () => {
    off();
    stop?.();
  };
}
/** Abandonner la préparation de la mission du vol (la croix de sa fenêtre) : la question est posée DANS la fenêtre (SOG-0311, « comme c'est un abandon de mission, il faut une confirmation ») avec
 *  « Garder la mission » en avant, le choix sûr — Échap garde aussi — et « Abandonner » en second ; refusée, rien ne change ; acceptée, la fenêtre, la carte choisie et les points imposés par la
 *  mission partent (leaveMission). Une fenêtre repliée garde sa question. */
function askAbandon() {
  S.mbarAsk = true;
  bannerFill();
  S.mbarEl?.querySelector('[data-mbkeep]')?.focus();
}
/** La famille d'une mission : celle du dossier missions/<n>_<FAMILLE>/<ID>/ (rien n'est lu pour la connaître). */
const familyOf = id => {
  const hit = (S.missions || []).find(x => x.id === id),
    m = /^missions\/[^/]*?_([^/]+)\//.exec(hit?.path || '');
  return m ? m[1] : '';
};
/** Le bandeau de mission (SOG-0137) : titre, identifiant, famille, la carte fournie montrée et le choix des cartes (sept au plus),
 *  et de quoi le retirer — les couches du vol reviennent. Écrit seulement s'il change. */
export function bannerFill() {
  const el = S?.mbarEl;
  if (!el) return;
  const M = S.mission,
    flightView = !S.missionId && !!S.missionAside && !!M, // la mission d'un vol, en surimpression de la vue vol (SOG-0193 L1)
    on = (!!S.missionId || flightView) && !!M,
    // la mission d'un vol est en lecture : la fenêtre est là, avec son identifiant et « Chargement… », au lieu de rien (SOG-0312)
    loading = !M && !!S.missionAside && !S.missionId && !S.missionError,
    id = S.missionId || S.missionAside,
    maps = (M?.maps || []).slice(0, 7),
    cur = flightView ? '' : S.mapDef?.file || '',
    fam = familyOf(id),
    // la liste des cartes : celle d'un vol commence par « Vol » (la vue vol, la mission par-dessus), choisir une carte fournie la montre sur place (SOG-0196)
    mapSel = S.missionAside || maps.length > 1 ? `<label class="mp-mb-map"><span>${esc(tt(TX.mbMap))}</span><select class="mp-mb-sel" aria-label="${esc(tt(TX.mbMap))}">${S.missionAside ? `<option value=""${flightView ? ' selected' : ''}>${esc(tt(TX.mbFlight))}</option>` : ''}${maps.map(m => `<option value="${esc(m.file)}"${m.file === cur ? ' selected' : ''}>${esc(m.description || m.file)}</option>`).join('')}</select></label>` : maps.length === 1 ? `<div class="mp-mb-sub">${esc(maps[0].description || maps[0].file)}</div>` : '',
    // la vue : celle de la carte fournie montrée ; sur la vue vol, la vue est celle du vol (liste grisée)
    themes = [...new Set([...(S.mthemeAuto === 'yaml' ? ['yaml'] : []), ...viewsOf(fam), S.mtheme].filter(k => TX.mbThemes[k]))],
    themeSel = `<label class="mp-mb-th"><span>${esc(tt(TX.mbTheme))}</span><select class="mp-mb-theme" aria-label="${esc(tt(TX.mbTheme))}"${flightView ? ' disabled' : ''}>${flightView ? `<option>${esc(tt(TX.mbFlight))}</option>` : themes.map(k => `<option value="${k}"${k === S.mtheme ? ' selected' : ''}>${esc(tt(TX.mbThemes[k]))}</option>`).join('')}</select></label>`,
    ask = on && S.mbarAsk && !!S.missionAside, // la question d'abandon, dans la fenêtre
    html = ask ? `<div class="mp-mb-top"><b class="mp-mb-t">${esc(M.title || M.id || id)}</b></div>
<p class="mp-mb-ask" role="alertdialog" aria-label="${esc(tt(TX.mbAbandonAsk, { id }))}">${esc(tt(TX.mbAbandonAsk, { id }))}</p>
<div class="mp-mb-act"><button type="button" class="f-btn primary" data-mbkeep>${esc(tt(TX.mbKeep))}</button><button type="button" class="f-btn" data-mbyes>${esc(tt(TX.mbAbandonOk))}</button></div>` : on ? `<div class="mp-mb-top"><b class="mp-mb-t">${esc(M.title || M.id || id)}</b>${S.mbarLine ? `<button type="button" class="mp-mb-x" data-mbline title="${esc(tt(TX.mbOpen))}" aria-label="${esc(tt(TX.mbOpen))}">+</button>` : ''}<button type="button" class="mp-mb-x mp-mb-min" data-mbmin title="${esc(tt(TX.mbFold))}" aria-label="${esc(tt(TX.mbFold))}">−</button><button type="button" class="mp-mb-x" data-mbx title="${esc(tt(TX.mbRemove))}" aria-label="${esc(tt(TX.mbRemove))}">×</button></div>
${S.mbarLine ? '' : `<div class="mp-mb-sub"><span class="mp-mb-id">${esc(M.id || id)}</span>${fam ? ` · <span class="mp-mb-fam">${esc(fam)}</span>` : ''}</div>${mapSel}${themeSel}`}` : loading ? `<div class="mp-mb-top"><b class="mp-mb-t">${esc(id)}</b></div>
<div class="mp-mb-sub" role="status">${esc(tt(TX.mbLoading))}</div>` : '';
  if (!on && !loading) S.mbarFold = S.mbarAsk = S.mbarLine = false; // plus de mission : plus de fenêtre repliée, plus de question
  const shown = (on || loading) && !S.mbarFold;
  if (el.hidden === shown) el.hidden = !shown;
  if (S.missionBtn && S.missionBtn.hidden === (on && !!S.mbarFold)) S.missionBtn.hidden = !(on && !!S
    .mbarFold); // la fenêtre repliée se rouvre par le bouton de la colonne
  setHtml(el, html);
  setData(el, 'maps', String(maps.length));
  chipsTop(); // les pastilles de la carte posée et de la procédure consultée, sous la fenêtre (K1860)
}
/** Ce qui change quand la Carte est sur une mission sans l'avoir demandée dans l'adresse : les cases des couches (le choix seul, comme
 *  pour une adresse), le nom du bouton, le bandeau. */
export function missionUi() {
  if (!S) return;
  const on = !!S.missionId,
    corr = S.layersEl?.querySelector(
      '.mp-layer-corr'); // « autour du vol seulement » n'a pas de sens sur une carte de mission ; les autres cases, si (SOG-0185)
  if (corr && corr.hidden !== on) corr.hidden = on;
  const name = tt(TX.layers),
    b = S.layersBtn;
  if (b && b.title !== name) {
    b.title = name;
    b.setAttribute('aria-label', name);
  }
  bannerFill();
}
