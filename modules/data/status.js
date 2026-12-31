// V3 data — l'état par zone du lanceur (SPEC § 5.9, V3_SPECIFICATION § 10.44, SOG-0071 temps 2) : la lecture de base/status (un travail du lanceur, une seule fois à la fois, refusé pendant une construction), les raisons traduites dans les quatre langues, la pastille de
// chaque zone de la liste (verte, orange avec sa raison au toucher, grise, rouge, bleue pendant que la page la traite). Le lanceur dit l'état, la page le dessine : aucun critère n'est calculé ici.
import * as M from './model.js';
import {
  wantScope
} from './scope.js';
import {
  beName
} from './belgium.js';
import {
  TX
} from './texts.js';
import {
  busyNow,
  catSource,
  dateWords,
  esc,
  frozen,
  kind,
  li,
  pickSource,
  ROUTE,
  S,
  serial,
  STATUS_LAST,
  launcherState,
  STATUS_RETRY_MS,
  tt,
  TIMING,
  untilPlace
} from './state.js';
import {
  keptStatus
} from './status_kept.js';
import {
  refreshRows
} from './screen.js';
import {
  greyReasonHtml
} from './busy.js';
import {
  uploadHtml,
  zoneUploadOff
} from './upload.js';
import {
  buildZones,
  gateOf,
  greyOnce,
  personalPicked,
  renderBuild,
  sourcesWhy,
  zoneRowInner
} from './panels.js';

/** Le verbe base/status est-il connu du lanceur de ce poste (regen/verbs) ? Sans lui, aucune zone n'a d'état dessiné et « Mettre à jour » reste grisé. */
export const statusKnown = () => !!S.known?.includes('base/status');
/** Lit l'état des zones données, de 60 au plus par appel (le lanceur n'en lit pas plus : MAX_ZONES) et, au-delà, par tranches l'une après l'autre (il tient UN travail à la fois), fusionnées en un seul état (M.statusOf) gardé dans S.status ; ou null (pas de lanceur, verbe inconnu,
 *  une construction en cours — le lanceur refuse —, une tranche illisible). SOG-0180 : une couverture de 78 zones n'était lue que sur les 60 premières — les autres n'avaient jamais d'état, donc jamais de construction proposée. L'ancien état reste
 *  tant qu'une lecture n'a pas abouti ; une lecture en cours pendant un autre appel rend le même résultat. Ne lève jamais. */
export function fetchStatus(ids) {
  if (!S.ctx.launcher || !statusKnown() || S.run) return Promise.resolve(null);
  const me = S,
    parts = ids?.length ? M.chunksOf(ids) : [
      []
    ],
    key = JSON.stringify([ids || [], S.certified ===
      true, S.certSources
    ]); // la même demande : la lecture en cours ; une autre (la case « usage personnel » a changé) : elle attend la fin de celle-là
  if (S.statusP) return S.statusKey === key ? S.statusP : S.statusP.then(() => S !== me ? null : fetchStatus(ids));
  S.statusKey = key;
  S.statusRefused = null; // un refus « une autre opération est en cours » de la lecture, pour que le geste en dessine la carte
  // le délai : une lecture qui ne revient pas est dite non revenue (jamais un « … » qui reste), avec la cause que le cadre dit d'une demande sans réponse ; si elle revient plus tard, son résultat remplace tout
  clearTimeout(S.statusLoadT);
  S.statusLoadT = setTimeout(async () => {
    if (S !== me || !S.statusP || S.status && !S.statusOld) return;
    const said = await launcherState(null);
    if (S !== me || !S.statusP || S.status && !S.statusOld) return;
    S.statusLate = true;
    S.statusState = said;
    renderBuild();
  }, TIMING.statusLoadMs);
  S.statusP = (async () => {
    let st = null,
      raw = null; // la dernière réponse du lanceur à la lecture : la cause d'un échec est dite d'après elle par le cadre
    try {
      for (const zones of parts) {
        const part = M.statusOf(raw = S.statusRefused = await serial(() => untilPlace(() => S.ctx.launcher.job(ROUTE, {
          set: 'base',
          verb: 'status',
          why: 'check-state', // SOG-0916 b (c) : un relevé que la page lance elle-même
          // `personal` : exactement ce que la construction envoie (la coche unique « Je certifie… » cochée : les sources personnelles de ces zones ; décochée : aucune) — sans lui une zone construite avec LFV, NATS, ENAIRE ou AirNav se disait « à reconstruire » pour toujours (inputs-changed)
          args: zones.length ? {
            zones,
            personal: personalPicked(zones)
          } : {}
        }, {
          onProgress: () => {},
          signal: new AbortController().signal
        }))));
        if (part) S.statusRefused = null;
        else {
          if (S.statusRefused?.status !== 409) S.statusRefused = null;
          st = null;
          break;
        }
        st = st ? {
          ...st,
          zones: {
            ...st.zones,
            ...part.zones
          }
        } : part;
      }
    } catch {
      st = null;
      raw = null;
    }
    const said = st ? null : await launcherState(raw); // UNE fois, par la fonction du cadre (les cinq états du lanceur)
    if (S !== me) return null;
    clearTimeout(S.statusLoadT);
    S.statusP = null;
    S.settling = false; // l'état lu après la construction est là (ou la lecture a échoué) : la tête ordinaire reprend
    const complete = !ids?.length || (S.d?.cov?.ids || []).every(id => ids.includes(id));
    if (st) {
      // une lecture COMPLÈTE (toute la couverture) remplace d'un coup l'état montré, même le dernier connu gardé sur l'appareil (SOG-0511) ; la lecture de quelques pays (un paquet, un pays) garde l'état des autres, et ne baisse pas le drapeau
      S.status = !(complete && S.statusOld) && ids?.length && S.status?.zones ? {
        ...st,
        zones: {
          ...S.status.zones,
          ...st.zones
        }
      } : st;
      // SOG-0834 : le lanceur dit qu'un pays attend la coche alors que sa déclaration n'a pas été lue (S.tickLauncher faux : lecture ratée) : la case est vide, quoi que dise le cache de la page ; rien n'est envoyé au lanceur sans le geste du pilote
      if (S.certified && !S.tickLauncher && M.balanceOf(S.status, buildZones().ids).personal.length) S.certified = false;
      if (complete) {
        S.statusOld = false;
        S.statusAt = null;
        S.statusTried = S.statusGaveUp = S.statusLate = false; // l'épisode d'échec est fini : ni relance, ni bouton
        S.statusState = null;
        clearTimeout(S.statusRetry);
        S.statusRetry = null;
        keepStatus(S.status);
      }
      renderBuild();
      wantScope(); // SOG-0754 lot 2 : l'état est lu, la table de l'état du poste (base/scope) peut partir ensuite, sans bloquer
      refreshRows(); // une ligne de jeu de la base lit aussi cet état (« à publier », SOG-0510)
    } else {
      if (complete) {
        S.statusState = said;
        S.statusLate = false; // la lecture est revenue (en échec) : la cause de cet échec remplace celle du silence
        readFailed();
      }
      if (S.statusOld || S.statusGaveUp)
        renderBuild(); // la lecture n'a pas abouti : la ligne de progression devient la ligne « état non lu » (avec « Réessayer » après la relance), le dernier état connu reste, les boutons restent gris
    }
    return st;
  })();
  return S.statusP;
}
/** Garde sur l'appareil le dernier état lu EN ENTIER (cache/data/status-last.json : les états sanitisés, cent zones au plus, l'instant de la lecture), seulement quand les zones ont changé depuis la dernière écriture ; ne lève jamais. */
function keepStatus(st) {
  try {
    const p = M.persistable(st);
    if (!Object.keys(p.zones).length || p.key === S.statusKept) return;
    S.statusKept = p.key;
    const w = S.ctx.data.put(STATUS_LAST, {
      at: Date.now(),
      current: p.current,
      parserVersion: p.parserVersion,
      scopeSorts: p.scopeSorts,
      zones: p.zones
    });
    if (w && typeof w.catch === 'function') w.catch(() => {});
  } catch {}
}
/** Au montage : le dernier état connu gardé sur l'appareil devient l'état montré (S.status, avec S.statusOld : aucune action ne part avant la lecture du lanceur), comme une entrée NON FIABLE (keptStatus, status_kept.js, que Carburant lit aussi) ; sans lanceur ni verbe base/status, avec un fichier illisible, sans date ou gardé depuis moins de deux minutes : rien. */
export function seedStatus(file) {
  if (S.status || !S.ctx.launcher || !statusKnown()) return;
  const kept = keptStatus(file, Date.now(), S.d?.cat?.airac?.cycleOf?.(Date.now())
    ?.date
  ); // un cycle a changé depuis l'écriture : « à jour » d'hier ne l'est plus, le dire en vert serait faux : rien n'est montré (status_kept.js, la même règle que Carburant)
  if (!kept) return;
  S.statusKept = kept.key; // ce que le fichier dit déjà : la même lecture ne le réécrit pas, montré ou non
  if (!kept.shown) return;
  S.status = kept.status;
  S.statusOld = true;
  S.statusAt = kept.at;
}
/** Une lecture COMPLÈTE de l'état n'a pas abouti (refus, lanceur muet, réponse illisible), alors que l'écran n'a pas d'état lu de ce poste (aucun, ou le dernier connu) : UNE relance automatique après STATUS_RETRY_MS ; si elle échoue aussi, le bouton « Réessayer » (statusGaveUp). Le minuteur s'arrête au démontage ; il ne repart pas si une lecture tourne ou a réussi entre-temps. */
function readFailed() {
  if (S.status && !S.statusOld) return; // un état lu par le lanceur reste montré : rien à rattraper
  if (S.statusTried) {
    S.statusGaveUp = true;
    return;
  }
  const me = S;
  S.statusTried = true;
  clearTimeout(S.statusRetry);
  S.statusRetry = setTimeout(() => {
    if (S !== me) return;
    S.statusRetry = null;
    if (!S.statusP && S.d?.cov?.ids && !(S.status && !S.statusOld)) fetchStatus(S.d.cov.ids);
  }, STATUS_RETRY_MS);
}
/** « Réessayer » de la ligne « état non lu » : relit l'état de toute la couverture, SEUL (ni construction, ni téléchargement, ni publication) ; le bouton est gris pendant la lecture. */
export function retryStatus() {
  if (S.statusP || !S.d?.cov?.ids) return;
  fetchStatus(S.d.cov.ids);
  renderBuild();
}
/** Relit l'état sans attendre (après une opération, à l'ouverture) : la page se redessine à la réponse. */
export function refreshStatus(ids) {
  fetchStatus(ids);
}
/** Ce que dit une raison d'une valeur d'état : un nombre (la version de l'analyseur) tel quel, une date de cycle (« 29 oct. 2026 ») par l'écrivain de date. */
const stamp = v => typeof v === 'number' ? String(v) : dateWords(v);
/** Le nom d'une source datée dans une raison : celui du catalogue sans sa parenthèse, à défaut son identifiant en majuscules. */
const sourceName = id => (catSource(id)?.n?.[li()] || beName(id) || String(id || '').toUpperCase()).replace(/\s*\(.*\)\s*$/, '');
/** La phrase d'une raison, dans la langue de l'appli (TX.zr) ; un code que la page ne connaît pas est dit avec son code (« Raison du lanceur : … »), jamais « non reconnue ». */
export function reasonText(r) {
  // SOG-0773 (point 8) : après la coche, un fichier personal lu pour la PREMIÈRE fois n'est pas une « modification » : la raison nomme la source (UNE phrase, avec ou sans fichiers modifiés) ; `modified` seul : la phrase d'aujourd'hui
  if (r.code === 'inputs-changed' && r.firstRead?.length) return tt(TX.zr[r.modified > 0 ? 'inputs-changed-first-read' :
    'inputs-first-read'], {
    count: r.modified ?? '',
    source: r.firstRead.map(sourceName).join(', ')
  }).replace(/\s+/g, ' ').trim();
  const row = (r.code === 'source-unbuilt' && M.isEadSource(r.source) ? TX.zr['source-unbuilt-ead'] : r.code === 'source-old' && M
      .isEadSource(r.source) ? TX.zr['source-old-ead'] : r.code === 'source-missing' && M
      .isEadSource(r.source) ? TX.zr['source-missing-ead'] : r.code === 'source-missing' && M
      .isPackageSource(r.source) ? TX.zr['source-missing-pkg'] : M.own(TX.zr, r.code)) || TX.zr
    .unknown; // SOG-0745 : une source EAD « reste à lire », elle ne « manque » pas
  return tt(row, {
    code: r.raw || '?',
    set: r.set,
    cycle: stamp(r.cycle),
    built: stamp(r.built),
    current: stamp(r.current),
    source: sourceName(r.source),
    count: r.count ?? '',
    names: r.names.join(', '),
    error: r.error,
    zip: r.zip,
    end: tt(S.ead?.upd?.configured === false ? TX.ead.regimeNone : TX.zr[
      'source-old-ead-end']) // la fin d'une source EAD au cycle dépassé : à relire, ou le régime sans accès
  }).replace(/\s+/g, ' ').trim();
}
/** L'état dessiné d'une zone de la base : celui du lanceur, ou « en cours » quand la page la traite ; null sans état connu. */
export function zoneState(id) {
  const running = !!S.run && S.run.set === 'base' && S.run.verb !== 'purge' && S.ids.includes(id);
  return M.drawnState(S.status, id, running);
}
/** Les raisons d'une zone, une phrase chacune ; « source lue seulement avec la coche » d'une source déjà nommée par « cochez… » ne le redit pas. */
export function zoneReasons(id) {
  const rs = S.status?.zones && Object.hasOwn(S.status.zones, id) ? S.status.zones[id].reasons : [],
    said = new Set(rs.filter(r => r.code === 'personal-undeclared').map(r => r.source));
  return rs.filter(r => !(r.code === 'source-unread' && said.has(r.source))).map(reasonText);
}
/** Les avis d'une zone (jamais une raison d'être périmée) : « Zone sans points ni voies : la source ne les porte pas (openAIP) » ; une phrase chacun. */
export const zoneNotices = id => (S.status?.zones && Object.hasOwn(S.status.zones, id) ? S.status.zones[id].notices || [] : []).map(
  reasonText);
/** La raison « un fichier attend dans Téléchargements » d'une zone quand c'est sa PREMIÈRE raison (celle qui bloque), sinon null. */
export function waitingFileOf(id) {
  const rs = S.status?.zones && Object.hasOwn(S.status.zones, id) ? S.status.zones[id].reasons : [];
  return rs[0]?.code === 'pickup-waiting' ? rs[0] : null;
}
/** La première raison d'une zone quand elle dit qu'un FICHIER est à prendre et que rien ne se reconstruit avant : `pickup-waiting` (un fichier est vu dans Téléchargements), `source-old` (le fichier du cycle en vigueur d'une source datée n'est pas là), `source-missing` (aucun fichier) ; null sinon (SOG-0370). */
export function needsFileOf(id) {
  const rs = S.status?.zones && Object.hasOwn(S.status.zones, id) ? S.status.zones[id].reasons : [];
  return ['pickup-waiting', 'source-old', 'source-missing'].includes(rs[0]?.code) ? rs[0] : null;
}
/** SOG-0823 : il ne manque à la zone que des documents à lire avec l'EAD : chaque raison qui dit un fichier à prendre nomme une source de l'EAD et aucun fichier n'attend dans Téléchargements (les fichiers se disent d'abord). */
export function eadDocsOnly(id) {
  const rs = (S.status?.zones && Object.hasOwn(S.status.zones, id) ? S.status.zones[id].reasons : []).filter(r => ['pickup-waiting',
    'source-old', 'source-missing'
  ].includes(r.code));
  return rs.length > 0 && rs.every(r => r.code !== 'pickup-waiting' && M.isEadSource(r.source));
}
/** Ce qui manque à une zone « périmée » dont la raison est un fichier (needsFileOf) : un fichier vu à prendre, des documents à lire avec l'EAD, ou des fichiers ; `short` : le mot de la ligne d'un paquet. */
export const missingWord = (id, short = false) => waitingFileOf(id) ? short ? TX.zst.waitingShort : TX.zst.waiting : eadDocsOnly(id) ?
  short ? TX.zst.eadDocsShort : TX.zst.eadDocs : short ? TX.zst.filesShort : TX.zst.files;
/** La pastille d'état d'une zone et, ouverte, ses raisons : la pastille d'une zone à reconstruire, jamais construite ou en échec est un bouton (le toucher dit pourquoi) ; vide sans état connu. */
export function zoneStateHtml(id) {
  const st = zoneState(id);
  if (!st) return '';
  const level = {
      'up-to-date': 'ok',
      stale: 'warn',
      failed: 'err'
    } [st] || null,
    reasons = st === 'up-to-date' || st === 'building' ? [] : zoneReasons(id),
    open = S.whyOpen.has(id) && reasons.length,
    // SOG-0370 : quand la raison réelle est un fichier qui attend dans Téléchargements (non constructible), l'étape qui BLOQUE se dit — « Un fichier à prendre » — et non « À reconstruire »
    gain = st === 'up-to-date' && S.status?.zones && Object.hasOwn(S.status.zones, id) ? M.gainLevel(S.status.zones[id]) :
    null, // SOG-0568 : à jour, mais une relecture ou un complément apporterait quelque chose : le même vert, strié (anneau), et le mot qui le dit
    label = gain ? tt(TX.gn[gain === 'redo' ? 'stateRedo' : 'stateUpd']) : tt(st === 'stale' && needsFileOf(id) ? missingWord(id) : TX.zst[
      st]);
  const dot = `<i class="f-dot" aria-hidden="true"${kind(level)}${gain ? ' data-redo' : ''}></i>`;
  return `${reasons.length ? `<button type="button" class="d-st" data-act="zone-why" data-zone="${esc(id)}" data-zstate="${esc(st)}" aria-expanded="${open ? 'true' : 'false'}">${dot}${esc(label)}<span class="d-whyhint" data-why-hint>${esc(tt(TX.whyHint))}<i class="d-chev" aria-hidden="true"></i></span></button>` :
    `<span class="d-st" data-zstate="${esc(st)}">${dot}${esc(label)}</span>`}
    ${open ? `<p class="f-muted d-zwhy" data-zone-why="${esc(id)}">${esc(reasons.join(' ; '))}</p>` : ''}${zoneNotices(id).map(n => `<p class="f-muted d-zwhy" data-zone-notice="${esc(id)}">${esc(n)}</p>`).join('')}`;
}
/** Les genres du bilan, dans l'ordre où la phrase d'état les dit : à jour, à reconstruire, en échec, attendent un fichier, attendent la coche d'usage personnel, sans état. */
export const ZONE_KEYS = ['upToDate', 'rebuild', 'failed', 'waiting', 'ead', 'pkg', 'personal',
  'unknown'
]; // `ead` : à lire avec l'EAD, au geste de la fiche (SOG-0745)
/** Le bilan des zones de la couverture d'après l'état du lanceur (SOG-0180) : { groups } — les identifiants par genre (ZONE_KEYS), dans l'ordre de la couverture ; null sans état connu (la phrase d'état le dit). Le genre ouvert qui se vide se referme.
 *  Une zone sans état du lanceur est comptée « sans état » : jamais cachée. */
export function balance() {
  if (!S.status || !statusKnown()) return {
    groups: null
  };
  const groups = M.balanceOf(S.status, buildZones().ids);
  if (S.zoneFilter && !groups[S.zoneFilter]?.length) S.zoneFilter = null; // plus aucune zone de ce genre : la liste se referme
  return {
    groups
  };
}
/** Le toucher d'un nombre de la phrase d'état : la liste de ses zones se déplie sur place, sous la phrase ; le même nombre la referme, un autre la remplace. Rien n'est coché, rien ne défile : la sélection est celle de la liste de la couverture. */
export function setZoneFilter(key) {
  const k = ZONE_KEYS.includes(key) ? key : null;
  S.zoneFilter = k && S.zoneFilter !== k ? k : null;
  renderBuild();
}
/** La page des abonnements du NASR de la FAA (le lien direct des trois jeux : FIX, AWY, NAV). */
const NASR_URL = 'https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/NASR_Subscription/';
/** La phrase de la FAA qui refuse le téléchargement : l'abonnement du cycle est UN fichier (`28DaySubscription_Effective_<date>.zip`) ; sa page et son nom sont ceux du catalogue (`stepsOf('adds', cycle)`), la page des abonnements en repli. */
export function nasrHint() {
  const st = typeof S.d?.cat?.stepsOf === 'function' ? S.d.cat.stepsOf('adds', S.cycleId || undefined) : null,
    file = String(st?.files?.[0]?.name || '').replace(/[\p{Cc}\p{Zl}\p{Zp}]/gu, ' ').trim().slice(0, 80) ||
    '28DaySubscription_Effective_<AAAA-MM-JJ>.zip';
  return tt(TX.up.nasr, {
    f: '',
    l: linkHtml(st?.page?.url || NASR_URL, tt(TX.up.nasrPage))
  }).replace('', () => `<code>${esc(file)}</code>`);
}
/** Un lien https en texte sûr : `<a>` ouvert dans un autre onglet seulement si l'adresse est en https:// (sinon le texte seul). */
const linkHtml = (url, label) => M.isHttps(url) ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(label)}</a>` : esc(label);
/** Le pas-à-pas d'une source que l'on dépose soi-même (SOG-0189, `AeroCatalogue.stepsOf`) sur la ligne de la zone qui l'attend : ① le lien DIRECT de la page (et, si elle ne répond plus, l'accueil du site), ② chaque fichier à prendre (son nom exact, son lien direct s'il en a un, ce qu'il apporte), ③ le bouton de la ligne ; '' sans pas-à-pas (une source que le lanceur télécharge) ou sans le catalogue. */
function stepsHtml(id, z, choose = false) {
  const r = z.reasons.find(x => x.source),
    stepsOf = typeof S.d?.cat?.stepsOf === 'function' ? S.d.cat.stepsOf : null,
    pick = pickSource(id),
    steps = (r && stepsOf ? stepsOf(r.source, r.cycle || undefined) : null) || (pick && stepsOf ? stepsOf(pick.id) :
      null); // une source choisie à la main d'emblée a son pas-à-pas même sans raison qui la nomme
  if (!steps) return '';
  const T = TX.steps,
    [pre, post] = tt(T.file, {
      f: '\u0000'
    }).split('\u0000'),
    files = (Array.isArray(steps.files) ? steps.files : []).slice(0, 6).map(f => `<li data-step-file><span>${esc(pre)}${f.url ? linkHtml(f.url, String(f.name)) : `<code>${esc(String(f.name))}</code>`}${esc(post ?? '')}</span>${Array.isArray(f.gives) ? ` <span class="f-muted">${esc(String(f.gives[li()] ?? f.gives[0] ?? ''))}</span>` : ''}</li>`).join('');
  return `<ol class="d-zsteps" data-pickup-steps="${esc(id)}"><li data-step-page>${tt(T.page, { l: linkHtml(steps.page?.url, tt(T.pageName)) })}${steps.page?.home ? ` <span class="f-muted">${tt(T.home, { l: linkHtml(steps.page.home, tt(T.homeName)) })}</span>` : ''}</li>${files}<li data-step-then>${esc(tt(choose ? T.thenChoose : T.then))}</li></ol>`;
}
/** Ce que la dernière prise ou le dernier envoi de fichier a dit de cette zone, écrit sur sa ligne tant qu'une autre tentative ne l'a pas remplacé (une notification s'efface) : ce qui a été reçu, ce qui manque ou a été refusé ; '' sans message. */
export function zoneMsgHtml(id) {
  const m = S.zoneMsg.get(id);
  return m ? `<div class="f-muted d-zmsg" data-zone-msg="${esc(id)}" data-level="${esc(m.level)}"${m.kind ? ` data-kind="${esc(m.kind)}"` : ''}>${m.lines.map(l => `<p data-line>${esc(l)}</p>`).join('')}</div>` : '';
}
/** La ligne d'une source qu'on choisit à la main d'emblée (`fetch.pick` du catalogue : le Portugal, SOG-0244), UN geste par but : un fichier VU dans Téléchargements (le statut du lanceur : `pickup-waiting`, avec son nom) — « Prendre le fichier téléchargé » est le geste principal et
 *  « Choisir un autre fichier… » un lien dessous ; rien de vu — « Choisir le fichier… » seul. Puis l'avancement de l'envoi, ce que la ligne dit (l'édition lue…) et le pas-à-pas de la source. */
function pickHtml(id, z, st, msg, main = 'data-zone-action') {
  const busy = busyNow(),
    g = gateOf('base', 1, [M.PICKUP.verb]).verbs[M.PICKUP.verb],
    seen = z.reasons.find(r => r.code === 'pickup-waiting' && r.zip),
    choose = (cls, label) => `<button type="button"${cls} data-act="zone-upload" data-zone="${esc(id)}"${zoneUploadOff() ? ' disabled' : ''}>${esc(tt(label))}</button>`;
  if (!seen) return `<p class="d-zact" ${main}="${esc(id)}" data-waiting data-pick><span class="f-muted">${esc(zoneReasons(id)[0] || tt(TX.zst[st]))}</span> ${choose('', TX.up.choose)}</p>${uploadHtml(id)}${msg}${stepsHtml(id, z, true)}`;
  const off = busy || g.disabled,
    grey = greyOnce(busy ? 'busy' : g.reason,
      'base'); // un bouton gris dit pourquoi, à côté de lui (la carte de l'opération en cours le dit déjà : pas deux fois)
  return `<p class="d-zact" ${main}="${esc(id)}" data-waiting data-pick data-seen><span class="f-muted">${esc(tt(TX.zm.seen, { zip: seen.zip }))}</span> <button type="button" data-verb="pickup" data-zones="${esc(id)}"${off ? ' disabled' : ''}>${esc(tt(TX.pickup))}</button>${off && grey ? ` <span class="f-muted" data-zone-grey="${esc(id)}">${greyReasonHtml(grey)}</span>` : ''}</p><p class="d-zact d-zalt" data-zone-alt="${esc(id)}">${choose(' class="d-link"', TX.up.chooseOther)}</p>${uploadHtml(id)}${msg}${stepsHtml(id, z)}`;
}
/** La ligne d'une zone qu'aucune construction ne traite faute de la coche d'usage personnel : ce que la coche ouvre (la source nommée) et le lien qui y mène — aucun fichier à prendre ni à choisir (la source est là). */
function personalHtml(id, z) {
  const names = [...new Set(z.reasons.filter(M.isPersonalReason).map(r => sourceName(r.source)).filter(Boolean))],
    line = tt(TX.zr['personal-undeclared'], {
      source: names.join(', ') || '…'
    });
  return `<p class="d-zact" data-zone-action="${esc(id)}" data-personal-wait><span class="f-muted">${esc(line)}</span> <button type="button" class="d-link" data-act="zone-certify">${esc(tt(TX.toCertify))}</button></p>`;
}
/** Amène à la case « Je certifie utiliser les données pour mon usage personnel » (sa carte, au pied de la base, jamais repliée) et lui donne le focus ; rien si elle n'est pas dessinée (aucune zone cochée ne porte de source personnelle). */
export function focusCertify() {
  const box = S.body?.querySelector('[data-certify]');
  if (!box) return;
  box.scrollIntoView({
    block: 'center'
  });
  box.focus();
  // SOG-0834 : le focus donné par un geste de souris ou de doigt n'a pas d'anneau (:focus-visible) : le geste en pose un sur la case jusqu'à ce qu'elle le perde
  const label = box.closest('label');
  if (label && !label.hasAttribute('data-focus-shown')) {
    label.setAttribute('data-focus-shown', '');
    box.addEventListener('blur', () => label.removeAttribute('data-focus-shown'), {
      once: true
    });
  }
}
/** Ce qu'une zone dit et propose SUR sa ligne (SOG-0180) : une zone qui attend un fichier que seul l'utilisateur dépose le dit (sa première raison) avec « Prendre le fichier » (la prise lance ensuite la construction de la zone) ; une zone en échec a « Réessayer » (la construction de cette zone seule) ;
 *  rien pour les autres. Les boutons sont gris pendant une opération. */
export function zoneActionHtml(id) {
  const st = zoneState(id),
    z = S.status?.zones && Object.hasOwn(S.status.zones, id) ? S.status.zones[id] : null;
  if (!z || !st) return '';
  const busy = busyNow(),
    msg = zoneMsgHtml(id);
  // un téléchargement de cette zone qui a échoué (SOG-0180) : ce que sa source a répondu, et « Réessayer » rejoue son téléchargement seul (puis sa construction)
  const ff = S.result?.set === 'base' && S.result.verb === 'fetch' ? (S.result.out?.failed || []).filter(f => f.zone === id) : [];
  const nasr = ff.some(f => f.source === 'faa' || f.source ===
      'faaclass'), // la FAA refuse : « Choisir le fichier… » et le lien direct des trois jeux (SOG-0180)
    pick = pickSource(id);
  if (ff.length && pick) return `<p class="d-zact" data-zone-action="${esc(id)}" data-fetch-failed><span class="f-muted">${esc(sourcesWhy(ff.map(f => ({
    source: f.source,
    code: f.error,
    status: f.status ?? null
  }))))}</span> <button type="button" data-verb="retry-fetch" data-zone="${esc(id)}"${busy || S.statusOld || !S.ctx.launcher ? ' disabled' : ''}>${esc(tt(TX.upd.retry))}</button></p>${pickHtml(id, z, st, msg, 'data-zone-pick')}`; // le site ne répond pas : le fichier pris à la main reste le chemin (le pas-à-pas est dessous)
  if (ff.length) return `<p class="d-zact" data-zone-action="${esc(id)}" data-fetch-failed><span class="f-muted">${esc(sourcesWhy(ff.map(f => ({
    source: f.source,
    code: f.error,
    status: f.status ?? null
  }))))}</span> <button type="button" data-verb="retry-fetch" data-zone="${esc(id)}"${busy || S.statusOld || !S.ctx.launcher ? ' disabled' : ''}>${esc(tt(TX.upd.retry))}</button>${nasr ? ` <button type="button" data-act="zone-upload" data-zone="${esc(id)}"${zoneUploadOff() ? ' disabled' : ''}>${esc(tt(TX.up.choose))}</button>` : ''}</p>${msg}${nasr ? `<p class="f-muted" data-nasr-hint>${nasrHint()}</p>${uploadHtml(id)}` : ''}`;
  if (st === 'failed') return `<p class="d-zact" data-zone-action="${esc(id)}"><button type="button" data-verb="retry-zone" data-zone="${esc(id)}"${busy || S.statusOld || !S.ctx.launcher ? ' disabled' : ''}>${esc(tt(TX.upd.retry))}</button></p>${msg}`;
  // la zone attend un fichier, ou une prise ou un envoi vient de lui dire ce qui manque : « Choisir le fichier… » reste sur sa ligne
  if ((st === 'stale' || st === 'never-built') && !z.buildable && !msg && M.waitKind(z) === 'personal') return personalHtml(id,
    z); // la coche manque : ni « Prendre le fichier » ni « Choisir le fichier… »
  // seule une raison de la main de l'utilisateur sur un fichier (prendre, choisir) offre ces deux boutons : une raison inconnue ou une coche manquante n'en a pas
  const byHand = z.reasons.some(M.isHandReason) || !!msg || !!
    pick; // une source à `fetch.pick` (le Portugal) offre le fichier choisi à la main d'emblée (SOG-0244)
  if ((st === 'stale' || st === 'never-built') && byHand) {
    if (pick) return pickHtml(id, z, st, msg);
    const g = gateOf('base', 1, [M.PICKUP.verb]).verbs[M.PICKUP.verb],
      off = busy || g.disabled,
      grey = greyOnce(busy ? 'busy' : g.reason,
        'base'); // un bouton gris dit pourquoi, à côté de lui (la carte de l'opération en cours le dit déjà : pas deux fois)
    return `<p class="d-zact" data-zone-action="${esc(id)}" data-waiting><span class="f-muted">${esc(zoneReasons(id)[0] || tt(TX.zst[st]))}</span> <button type="button" data-verb="pickup" data-zones="${esc(id)}"${off ? ' disabled' : ''}>${esc(tt(TX.pickup))}</button> <button type="button" data-act="zone-upload" data-zone="${esc(id)}"${zoneUploadOff() ? ' disabled' : ''}>${esc(tt(TX.up.choose))}</button>${off && grey ? ` <span class="f-muted" data-zone-grey="${esc(id)}">${greyReasonHtml(grey)}</span>` : ''}</p>${uploadHtml(id)}${msg}${stepsHtml(id, z)}`;
  }
  return st === 'up-to-date' && S.zoneMsg.get(id)?.kind === 'hand' ? msg :
    ''; // l'édition lue d'un fichier pris à la main reste dite quand la zone est à jour
}
/** Le toucher d'une pastille : ouvre ou ferme les raisons de la zone (SOG-0261). Seules les lignes de CETTE zone sont redessinées (dans la liste et dans le nombre déplié de la phrase) : la liste, qui défile dans son cadre sur grand écran, garde sa position, et la pastille
 *  garde le focus. Sans ligne dessinée : le redessin des panneaux. */
export function toggleWhy(id) {
  if (!id) return;
  if (S.whyOpen.has(id)) S.whyOpen.delete(id);
  else S.whyOpen.add(id);
  const rows = [...(S.body?.querySelectorAll('[data-zone-row]') || [])].filter(r => r.dataset.zoneRow === id);
  if (!rows.length || !S.d) return renderBuild();
  const had = rows.find(r => r.contains(document.activeElement) && document.activeElement.matches('[data-act="zone-why"]'));
  for (const r of rows) r.innerHTML = zoneRowInner(id, frozen());
  had?.querySelector('[data-act="zone-why"]')?.focus({
    preventScroll: true
  });
}
