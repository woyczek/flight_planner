// V3 data — « Mettre à jour » de la base (SPEC § 5.8, § 5.9, V3_SPECIFICATION § 10.44, SOG-0071) : le verbe qui télécharge puis ne reconstruit que les zones que le LANCEUR dit pas à jour (base/status) et constructibles. Il agit sur toute la couverture, ou sur les pays d'un paquet
// ou d'un pays à réessayer : il n'y a plus de sélection à la main (SOG-0262 ; S.ticked n'est plus que « toute la couverture »).
import * as M from './model.js';
import {
  TX
} from './texts.js';
import {
  count,
  lang,
  li,
  S,
  touched,
  tt
} from './state.js';
import {
  buildZones,
  gateOf,
  renderBuild,
  selectionOf
} from './panels.js';
import {
  xplaneAfterUpdate
} from './xplane.js';
import {
  launch,
  runChunks,
  settle
} from './follow.js';
import {
  fetchStatus,
  reasonText,
  statusKnown
} from './status.js';
import {
  openCountryById
} from './countries.js';
import {
  refuseBusy
} from './busy.js';
import {
  eadReadable,
  eadUpdate,
  wantEadPlan
} from './ead.js';
import {
  packageUpdate
} from './package.js';

/** Ce que « Mettre à jour » prend : { ids, partial, known, counts, plan, todo, n } — toute la couverture (`partial` reste faux : plus de sélection partielle).
 *  `counts` : le bilan des zones prises (M.balanceOf) et `plan` ce que le bouton va faire (M.downloadPlan), tous deux null sans état du lanceur ; `todo` : les zones que le bouton traite (à télécharger ou à reconstruire : celles à reconstruire, en échec ou sans état ; une zone qui attend un fichier déposé à la main n'en est pas) ; `n` : leur nombre, null sans état du lanceur. */
export function updateScope() {
  const {
    ids
  } = buildZones(), partial = false, scope = ids,
    known = !!S.status && statusKnown(),
    counts = known ? M.balanceOf(S.status, scope) : null,
    plan = known ? M.downloadPlan(S.status, scope) : null,
    todo = plan ? [...new Set([...plan.fetch, ...plan.build, ...(eadReadable() ? plan.ead : [])])] :
  [], // SOG-0772 : les pays lus avec l'EAD font partie de la mise à jour quand l'accès est configuré
    pkg = plan ? plan.pkg :
  []; // SOG-0746 amendé : les pays dont le paquet complet attend sont pris par la mise à jour (pas pour la construction : ils ne sont construits qu'une fois le paquet pris)
  return {
    ids: scope,
    partial,
    known,
    counts,
    plan,
    todo,
    pkg,
    n: known ? todo.length + pkg.length : null
  };
}
/** L'état du bouton « Mettre à jour » : celui de « Télécharger » ET de « Construire », et le lanceur doit connaître base/status (sa raison : la première qui grise). `ids` : les zones d'un paquet ou d'une zone à réessayer ; sans elles, la portée du bouton (updateScope : toute la couverture quand rien n'est coché). */
export function updateGate(ids = null) {
  const g = gateOf('base', (ids || updateScope().ids).length);
  return {
    disabled: g.verbs.fetch.disabled || g.verbs.build.disabled || !statusKnown(),
    reason: g.verbs.fetch.reason || g.verbs.build.reason || (statusKnown() ? null : 'unknown-verb')
  };
}
/** La taille d'une sélection en texte (« 78,0 Mo ») ; « + » quand certaines zones n'ont pas de taille connue ; '' sans aucune taille. */
export function sizeText(ids) {
  const s = M.sizeKb(ids, S.d?.zones);
  return s.known ? `${M.fmtBytes(s.kb * 1024, lang())}${s.known < s.total ? '+' : ''}` : '';
}
/** Les raisons de la construction en texte : regroupées par raison quand elles sont communes à plusieurs zones (« 45 zones : construites avec un ancien analyseur (v21, actuel v22) »), sinon zone par zone (« France : jamais construite »). */
function whyText(build) {
  const name = z => M.zoneName(S.d.zones, z, li());
  return M.groupReasons(build.map(b => ({
    zone: b.zone,
    reasons: b.reasons
  }))).map(g => g.zones.length > 3 ? tt(TX.upd.whyMany, {
    n: count('zone', g.zones.length),
    r: reasonText(g.reason)
  }) : g.zones.map(z => `${name(z)} : ${reasonText(build.find(b => b.zone === z).reasons[0] || g.reason)}`).join(' ; ')).join(' ; ');
}
/** Les zones qui attendent un fichier de Téléchargements (pas constructibles) en une phrase ; '' sans. */
function waitingText(waiting) {
  if (!waiting.length) return '';
  return tt(TX.upd.waiting, {
    n: count('zone', waiting.length),
    z: waiting.map(w => `${M.zoneName(S.d.zones, w.zone, li())} : ${w.reasons[0] ? reasonText(w.reasons[0]) : ''}`).join(' ; ')
  });
}
/** Les zones qui attendent la coche d'usage personnel (rien à télécharger ni à reconstruire) en une phrase ; '' sans. */
function personalText(personal) {
  return personal.length ? tt(TX.bal.personal[personal.length === 1 ? 0 : 1], {
    n: count('zone', personal.length)
  }) + '.' : '';
}
/** La ligne d'avant le départ : « 3 zones à télécharger, 5 zones à reconstruire, 52 zones déjà à jour » (les parts vides ne sont pas dites). */
export function planText(dp) {
  const z = n => count('zone', n);
  return [
    [dp.fetch, TX.upd.planDl],
    [dp.build, TX.upd.planBuild],
    [dp.upToDate, TX.upd.planOk],
    [dp.waiting, TX.upd.planWait],
    [eadReadable() ? [] : dp.ead || [], TX.upd
      .planEad
    ], // sans compte ou pendant le blocage : « à lire avec l'EAD » (le plan de l'EAD dit pourquoi)
    [dp.personal, TX.upd.planTick]
  ].filter(([l]) => l.length).map(([l, t]) => tt(t, {
    z: z(l.length)
  })).join(', ');
}
/** « Mettre à jour » : lit d'abord l'état (base/status), saute les zones à jour et ne télécharge que celles dont les sources du cycle ne sont pas là (comme « Télécharger ») (comme « Télécharger »), lire l'état au lanceur (base/status), puis, parmi les zones cochées, UNE question qui nomme celles qu'on va reconstruire, pourquoi (par raison commune quand elles sont nombreuses), leur poids, et la construction de celles-là
 *  seules. Les zones qui attendent un fichier de Téléchargements sont dites (« Prendre le fichier téléchargé » d'abord) et ne sont pas construites. Rien à reconstruire : une phrase, sans question. Un téléchargement en échec ou arrêté arrête le verbe (sa fin est déjà dite) ; un état
 *  illisible aussi (on le dit : jamais une construction à l'aveugle). */
export async function startUpdate(zones = null) {
  const me = S,
    gesture =
    touched(); // le toucher du bouton, lu ICI (avant tout await) : le téléchargement plus bas porte `gesture: true` (la liste des hélistations de la France, AeroDB 0b72afc2e5) ; jamais une reprise ni une prise d'office
  if (updateGate(zones).disabled) return;
  const sel = selectionOf(zones || updateScope()
    .ids
  ); // `zones` : le « Mettre à jour » d'un paquet (SOG-0188), les seuls pays de ce paquet qui sont dans la couverture ; sans elles, la portée du bouton (les cochées si la sélection est partielle, sinon toute la couverture) ; la sélection cochée ne bouge pas
  S.updating = zones ? 'zones' :
    true; // vrai : « Tout mettre à jour » de la base ; 'zones' : « Mettre à jour » de quelques pays (un paquet, « Réessayer ») — busyName() nomme le bouton pressé
  renderBuild();
  S.lastOp = null;
  await wantEadPlan(true); // SOG-0772 : le plan de l'EAD est relu AVANT le départ (une lecture : aucune requête vers l'EAD)
  if (S !== me) return;
  // 1) l'état d'abord (SOG-0180) : « Mettre à jour » ne refait que ce qui n'est pas à jour — une zone à jour est sautée, une zone dont les sources du cycle sont là n'est pas téléchargée de nouveau
  const st0 = await fetchStatus(sel.ids);
  if (S !== me) return;
  if (!st0) {
    S.updating = false;
    renderBuild();
    if (refuseBusy(S.statusRefused, S.at))
      return; // « une autre opération est en cours » : la carte de cette opération, à l'endroit du geste
    return S.ctx.notify(tt(TX.upd.noStatus), 'err');
  }
  const dp = M.downloadPlan(st0, sel.ids);
  if (dp.fetch.length || dp.build.length) S.ctx.notify(planText(
      dp
    ), // SOG-0746 amendé : rien sur le paquet ici — l'en-tête de la base et « Ce que fait ce bouton » le disent déjà ; la ligne du paquet dit son pays et son poids au moment de la prise
    'info'); // la ligne d'avant le départ : ce qui va être fait
  let verdict = 'ok';
  if (dp.fetch
    .length
  ) { // 2) le téléchargement des seules zones qui en ont besoin ; un échec (partiel) ne retient pas la suite : les zones sont indépendantes (SOG-0180)
    const fsel = {
      ...sel,
      ids: dp.fetch,
      gesture
    };
    verdict = fsel.ids.length > M.MAX_ZONES ? await runChunks(me, 'base', 'fetch', fsel) : (await settle(me, await launch('base', 'fetch',
      M.setArgs('base', 'fetch', fsel), fsel.ids), true), S.lastOp ? M.chunkVerdict('fetch', S.lastOp.out) : 'stop');
  }
  if (S !== me) return;
  if (verdict === 'stop') {
    S.updating = false;
    return renderBuild();
  }
  // 2 bis) l'EAD (SOG-0772) : UNE session pour tous les pays de la mise à jour, jamais sans elle ; un refus de l'hôte l'arrête, le reste continue
  if (eadReadable()) {
    const er = await eadUpdate(me, sel.ids);
    if (S !== me) return;
    if (er?.lines.length) S.ctx.notify(er.lines.join(' '), er.level);
  }
  // 2 ter) le paquet complet (SOG-0746 amendé, 11 déc. 2026 ; décision de l'ergonome du 13 : pas de question) : les zones dont il attend (`dp.pkg`) — le plan lu, le pays et le poids dits sur la ligne de la mise à jour, puis la prise
  // sans attendre, un paquet à la fois, annulable sans couper la mise à jour ; ce qui n'est pas pris est une réserve de cette ligne ; jamais ailleurs
  await packageUpdate(me, dp.pkg);
  if (S !== me) return;
  const st = await fetchStatus(sel.ids);
  if (S !== me) return;
  const plan = st ? M.updatePlan(st, sel.ids) : null;
  if (!plan || !plan.build.length) {
    S.updating = false;
    renderBuild();
    if (!plan && refuseBusy(S.statusRefused, S.at)) return;
    S.ctx.notify(!plan ? tt(TX.upd.noStatus) : [plan.upToDate || !plan.unknown ? tt(TX.upd
      .none, { // le nombre dit est celui des zones que le lanceur a dites à jour (jamais toutes les cochées)
        n: count('zone', plan.upToDate)
      }) : '', plan.waiting.length ? waitingText(plan.waiting) : '', personalText(plan.personal), plan.unknown ? tt(TX.upd
      .noState, {
        n: count('zone', plan.unknown)
      }) : ''].filter(Boolean).join(' '), plan ? plan.unknown ? 'warn' : 'ok' : 'err');
    return plan ? xplaneAfterUpdate() :
      undefined; // rien à reconstruire : le réseau X-Plane peut pourtant être à relire (le cycle du dossier a changé)
  }
  const ids = plan.build.map(b => b.zone);
  S.asking = true; // une opération à la fois : les boutons restent gris pendant la question
  renderBuild();
  const yes = await S.ctx.ask(tt(TX.upd.ask, {
    n: ids.length,
    t: sel.ids.length,
    s: sizeText(ids) || tt(TX.upd.sizeUnknown),
    l: whyText(plan.build)
  }) + (ids.length > M.MAX_ZONES ? ` ${tt(TX.chunksAsk, { n: ids.length, k: M.chunksOf(ids).length, z: M.MAX_ZONES })}` : '') + (ids.length >= 10 ? ` ${tt(TX.upd.long)}` : '') + (plan.waiting.length ? ` ${waitingText(plan.waiting)}` : ''), {
    ok: tt(TX.upd.update)
  });
  if (S !== me) return;
  S.asking = false;
  S.updating = false;
  if (!yes) return renderBuild();
  if (ids.length > M.MAX_ZONES) {
    if (await runChunks(me, 'base', 'build', {
        ...sel,
        ids
      }) === 'stop') return;
  } else {
    await settle(me, await launch('base', 'build', M.setArgs('base', 'build', {
      ...sel,
      ids
    }), ids), true);
    if (S !== me || !S.lastOp || M.chunkVerdict('build', S.lastOp.out) === 'stop')
      return; // un arrêt, une interruption : la lecture du réseau ne part pas
  }
  if (S === me)
    await xplaneAfterUpdate(); // la fin normale de la construction : le réseau X-Plane est relu si le cycle du dossier a changé (son échec ne change rien au verdict)
}
/** Le lien `#data?zone=<id>` (SOG-0143 : « cette zone est à reconstruire ») : à demander avant le premier dessin ; il ouvre le groupe de la base et la fiche de la zone. Une seule fois par montage. */
export function wantZone() {
  const z = S.ctx.query?.zone;
  if (S.zoneAsked || typeof z !== 'string' || !/^[a-z0-9]{2,8}$/.test(z)) return;
  S.zoneAsked = true;
  S.zoneLink = z;
  S.manual.base = true;
  if ((S.d.zones || []).some(x => x.id === z)) openCountryById(z); // une zone que la suite connaît : sa fiche s'ouvre
}
/** Après ce dessin : amène à la fiche de la zone (ou à « Ajouter un pays » si elle n'est pas dans la couverture) et le dit. Une seule fois. */
export function showZone() {
  const z = S.zoneLink;
  if (!z) return;
  S.zoneLink = null;
  const name = M.zoneName(S.d.zones, z, li()),
    inCov = S.d.cov.ids.includes(z),
    el = inCov ? S.body?.querySelector('[data-sheet]') : S.body?.querySelector('[data-coverage]');
  el?.scrollIntoView({
    block: 'center'
  });
  S.ctx.notify(tt(inCov ? TX.upd.zoneLink : TX.upd.zoneLinkOut, {
    z: name
  }), inCov ? 'info' : 'warn');
}
