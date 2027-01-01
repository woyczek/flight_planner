// V3 data — dessine les panneaux de jeux (SPEC § 11) : le choix, les boutons, la marche, la fin et ses résumés, le dessin d'un panneau seul (redrawPanel, renderBuild). Ne lance aucun travail
// (follow.js) et ne lit rien du lanceur.
import * as M from './model.js';
import {
  watchHatch
} from './hatch.js';
import {
  eadPlanHtml
} from './ead.js';
import {
  cacheLineHtml
} from './chart_cache.js';
import {
  chartsLineHtml,
  crowdedHtml
} from './charts.js';
import {
  siaPackageHtml,
  siaPackageIdle
} from './sia_package.js'; // la ligne « Paquet eAIP du SIA » (31 déc. 2026)
import {
  vatsimLineHtml
} from './vatsim.js';
import {
  correctionsHtml
} from './corrections.js';
import {
  beName
} from './belgium.js';
import {
  TX
} from './texts.js';
import {
  fold
} from '../../frame/lib/fold.js';
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne bouge ni le défilement ni la frappe
import {
  busyNow,
  catSource,
  count,
  dateText,
  dateWords,
  esc,
  frozen,
  kind,
  refusedText,
  lang,
  li,
  S,
  handFileCount,
  tt,
  zoneText
} from './state.js';
import {
  chap,
  pageLevel
} from './chapters.js'; // le niveau de chaque chapitre : meta.js (LEVELS), rien n'est dessiné au-dessus du niveau de la page
import {
  chapterShown
} from './levels.js';
import {
  attachMaps,
  zoneMapHtml
} from './zonemap.js';
import {
  launcherSetState
} from './setstate.js';
import {
  publishHtml,
  renderPublish
} from './publish.js';
import {
  laterHtml,
  renderLater
} from './later.js';
import {
  busyCardHtml,
  busyName,
  greyBusyHtml,
  greyReasonHtml
} from './busy.js';
import {
  refreshFoldStates
} from './screen.js';
import {
  rectRedraw
} from './select.js'; // le rectangle de sélection en cours revient après un redessin de la carte
import {
  chainBelowHtml,
  chainButton,
  zonesLeft
} from './chain.js';
import {
  updateGate,
  updateScope
} from './update.js';
import {
  countriesHtml,
  nameOf,
  readsIdle
} from './countries.js';
import {
  statusKnown,
  zoneStateHtml,
  zoneActionHtml,
  balance,
  ZONE_KEYS
} from './status.js';
import {
  packsHtml,
  syncPackSwitches
} from './packs.js';
import {
  cycleBarHtml
} from './todo.js';
import {
  xplaneReveal,
  xplaneRowHtml,
  xplaneFill
} from './xplane.js';
import {
  engineHtml
} from './engine.js'; // le pli « Moteur de route », redessiné par redrawPanel
import {
  packageUpdateHtml
} from './package.js';

/** L'assistant de première installation (page V2 servie par le lanceur : SPEC § 6.5), adresse fixe du dépôt, jamais prise d'une réponse. */
/** Les zones de la couverture dans l'ordre de zones() et, parmi elles, les cochées. */
export function buildZones() {
  const ids = M.orderZones(M.scopeOf(S.d.cov.ids, S.d.pub), S.d
    .zones); // sans les zones à fichiers sans cycle construit : leur fiche les reprend, « Mettre à jour » non
  return {
    ids,
    ticked: ids.filter(z => S.ticked?.has(z))
  };
}
/** L'état des boutons « Télécharger », « Construire » et « Purger » d'un panneau : { reason, verbs } (M.setGate). `set` : le jeu ; `items` : le
 *  nombre d'éléments cochés (absent : le jeu n'en coche pas) ; `verbs` : ceux du panneau (par défaut ceux du jeu). */
export function gateOf(set, items, verbs) {
  return M.setGate({
    set,
    verbs,
    launcher: !!S.ctx.launcher,
    known: S.known,
    busy: busyNow(),
    reading: set === 'base' && !!S
      .statusOld, // l'état montré est le dernier connu : aucun verbe de la base ne part avant la lecture du lanceur (SOG-0511)
    offline: navigator.onLine === false,
    items
  });
}
/** Le nom d'une source sous licence personnelle : celui du catalogue d'aerodb, à défaut un texte du module. */
function personalName(id) {
  return catSource(id)?.n?.[li()] || tt(TX.personalName[id]);
}
/** Les sources sous licence personnelle cochées ET proposées (celles d'une zone décochée ne partent pas). */
export function personalPicked(ticked) {
  return S.certified ? M.personalSources(ticked).filter(p => !M.isLocalOnly(p) && M.covers(S.certSources, p.id)).map(p => p.id) :
[]; // la certification débloque les sources à usage personnel des zones cochées qu'elle COUVRE (SOG-0883 : une source ajoutée après elle attend), sauf celles lues sur ce poste seulement (jamais envoyées)
}
/** Les sources sous licence personnelle que la carte de la coche NOMME : celles des pays cochés ; arrivé par #data?personal=1 sans pays coché qui en porte, celles du catalogue. La carte et le geste
 *  de la case lisent CETTE liste : ce que la carte nomme est ce que la coche enregistre (jamais une liste vide avec certified: true). */
const personalListed = () => M.personalSources(S.personalShown && !M.personalSources(buildZones().ticked).length ? buildZones().ids :
  buildZones().ticked);
/** Les sources proposées par la carte de la coche : leurs identifiants, celles que la certification couvre ou non (le geste de la case les couvre toutes). */
export const personalProposed = () => personalListed().map(p => p.id);
/** Une liste de noms dans la langue de la page : « A, B et C » (Intl.ListFormat) ; un seul nom, tel quel. */
const nameList = names => typeof Intl?.ListFormat === 'function' ? new Intl.ListFormat(lang(), {
  style: 'long',
  type: 'conjunction'
}).format(names) : names.join(', ');
/** Une case à cocher avec son libellé (44 px de haut) ; attr : l'attribut data- qui la repère ; extra : du HTML déjà sûr après le libellé (la ligne des terrains détenus d'un État). */
function optHtml(attr, id, label, checked, disabled, extra = '') {
  return `<label class="d-opt"><input type="checkbox" ${attr}="${esc(id)}"${checked ? ' checked' : ''}${disabled ? ' disabled' : ''}><span>${esc(label)}${extra}</span></label>`;
}
/** Ce que la ligne d'un État des procédures dit des terrains détenus (coverageByState().held, la même table que coverage(), lue une fois à l'ouverture et redemandée quand aerodb annonce { coverage: true }) :
 *  « — 3 069 terrains, cycle 2611 » pour la France (le cycle des procédures publiées en vigueur), « — n terrains relus » pour les autres États ; vide sans la valeur. */
function heldLine(id) {
  const n = M.own(S.d?.byState, id)?.held;
  if (!Number.isFinite(n)) return '';
  const num = `${n.toLocaleString(lang())} ${tt(TX.unit[id === 'LF' ? 'aerodrome' : 'aerodromeRead'][n === 1 ? 0 : 1])}`,
    mine = launcherSetState('proc')?.states?.[id];
  // SOG-0428 : un État qui n'a que des terrains lus à la main (le lanceur : rien de construit en entier) le dit — la liste, la ligne repliée et la carte disent la même chose
  if (mine?.held && !mine.built && mine.state === 'up-to-date') return ` <span class="f-muted" data-held="${esc(id)}">— ${esc(tt(TX.d5.heldHand, {
    n: Number.isFinite(mine.held.n) ? `${mine.held.n.toLocaleString(lang())} ${tt(TX.unit.aerodrome[mine.held.n === 1 ? 0 : 1])}` : num, // le nombre du lanceur (la même vérité que la ligne repliée), à défaut celui de la couverture
    c: S.airac && mine.held.cycle ? M.cycleName(S.airac, mine.held.cycle) : ''
  }))}</span>`;
  const inForce = id === 'LF' && S.airac ? S.d.pub?.proc?.inForce : null,
    cycle = inForce ? M.cycleName(S.airac, inForce) : '';
  return ` <span class="f-muted" data-held="${esc(id)}">— ${esc(cycle ? tt(TX.heldCycle, {
    n: num,
    c: cycle
  }) : num)}</span>`;
}
/** Le nom d'une source téléchargée : celui du catalogue d'aerodb, à défaut son identifiant. */
function sourceName(id) {
  return catSource(id)?.n?.[li()] || beName(id) || id;
}
/** Le nom court d'une source datée : celui du catalogue (×4) sans la parenthèse de ses formats (« SIA France »), à défaut son identifiant. */
function srcShort(id) {
  return String(catSource(id)?.n?.[li()] || beName(id) || id).replace(/\s*\(.*$/, '');
}
/** Les sources datées dont le cycle est connu, la dernière lecture : celle de la marche qui tourne (la vue du travail porte `sources` dès le plan), sinon celle de la dernière fin qui en portait (S.srcKept :
 *  un téléchargement ou une construction de la base ; une prise du fichier en retire les sources prises), sinon la dernière entrée de la base au journal qui en porte. Jamais un travail lancé pour la lire. */
export function knownSources() {
  const live = S.run && S.view ? M.sourcesOf(S.view.sources ?? S.view.result?.sources) : [];
  if (live.length) return live;
  if (S.srcKept) return S.srcKept;
  for (let i = (S.journal?.length || 0) - 1; i >= 0; i--) {
    const e = S.journal[i];
    if ((e.set ?? 'base') === 'base' && (e.verb === 'build' || e.verb === 'download') && e.sources) return M.sourcesOf(e.sources);
  }
  return [];
}
/** Les sources à prendre à la main dont le cycle en vigueur manque, pour les zones cochées : M.missingSources sur la dernière lecture et le catalogue. */
export function missingList() {
  return S.d?.cat ? M.missingSources(knownSources(), catSource, buildZones().ticked) : [];
}
/** Un texte (clé de TX) écrit en HTML sûr avec, à la place de {a} et {b}, du HTML déjà sûr : le texte est échappé, les deux repères remplacés ensuite. */
function textWith(row, v, a = '', b = '') {
  return esc(tt(row, {
    ...v,
    a: '\u0001',
    b: '\u0002'
  })).replace('\u0001', () => a).replace('\u0002', () => b);
}
/** Un nom en lien (https:// seulement) vers la page d'une source, `title` : le fichier attendu ; sans adresse le nom seul. */
function srcLink(label, url, file) {
  const title = file ? ` title="${esc(file)}"` : '';
  return M.isHttps(url) ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer"${title}>${esc(label)}</a>` : `<span${title}>${esc(label)}</span>`;
}
/** Les lignes « <source> <cycle> manquant : téléchargez <fichier> sur le site » : une par source manuelle et datée dont le cycle en vigueur manque (sous les boutons de la base, tant qu'une lecture le dit). */
function missingHtml() {
  return missingList().map(m => `<p class="f-warn" data-missing-source="${esc(m.id)}">${textWith(TX.srcMissing, {
    s: srcShort(m.id),
    c: M.cycleName(S.airac, m.current),
    f: m.file
  }, `<b>${esc(m.file)}</b>`, srcLink(tt(M.own(TX.srcSite, m.id) || TX.srcSiteAny), m.url, ''))}</p>`).join('');
}
/** La ligne unique d'une construction de la base dont des sources sont d'un cycle passé : chaque source une fois (son nom, son cycle passé, sa zone), en lien vers sa page avec le fichier attendu en infobulle. */
function blockingHtml(out) {
  const current = out.current || (S.airac ? S.airac.cycleOf(S.now).date : null),
    items = M.blockingSources(out.blocking).map(g => {
      const to = M.sourceTarget(catSource, g.source, current),
        names = g.zones.map(z => M.zoneName(S.d.zones, z, li())).join(', ');
      return `${srcLink(`${srcShort(g.source)} ${M.cycleName(S.airac, g.cycle)}`, to.url, to.file)} (${esc(names)})`;
    });
  return `<p class="f-warn" data-blocking>${textWith(TX.srcBlocking, {
    n: current ? M.cycleName(S.airac, current) : ''
  }, items.join(', '))}</p>`;
}
/** Le code d'échec d'une source (`failed[].error`, ce que le lanceur sait déjà) → la CAUSE du cadre (frame/lib/job_cause_words.js : les fragments « pas de réseau », « le site ne répond pas », « fichier illisible » y sont écrits UNE fois, ici lus). */
const CAUSE_OF = {
  network: 'unreachable',
  offline: 'offline',
  parse: 'unreadable'
};
/** Le fragment du cadre pour une cause (`JobCauseWords.reason`) ; « cause inconnue » tant que le fichier du cadre n'est pas chargé (jamais une copie ici). */
const causeReason = cause => tt(window.JobCauseWords?.reason?.[cause] || TX.fetchError.unknown);
/** Le motif d'un échec de source : « HTTP 404 » (code et statut), « le site ne répond pas »… */
export function fetchWhy(code, status, f = null) {
  if (code === 'http' && status !== null) return tt(TX.fetchError.httpN, {
    s: status
  });
  if (code === 'network' && f?.offline) return causeReason(
    'offline'); // ALPHA 7 : le lanceur dit « pas de réseau » (un code), jamais le texte de l'exception
  if (code === 'network' && f?.host) return tt(TX.fetchError.hostDown, {
    h: f.host
  }); // … ou le site qui ne répond pas
  if (CAUSE_OF[code]) return causeReason(CAUSE_OF[code]);
  const known = M.own(TX.fetchError, code);
  return code && !known ? itemWhy(code) : tt(known || TX.fetchError.unknown); // un code court d'un autre jeu : sa phrase, sinon tel quel
}
/** Le motif d'échec d'une zone dans un téléchargement, d'après ses sources en échec [{ source, code, status }] : chacune nommée avec ce qu'elle a répondu (« FAA : téléchargement refusé (403) », « UKMIL : HTTP 404 », « openAIP : le réseau ne répond pas »), trois au plus ; '' sans source nommée. */
export function sourcesWhy(list) {
  return (list || []).slice(0, 3).map(f => {
    const src = sourceName(f.source);
    if (f.status === 401 || f.status === 403) return tt(TX.fetchError.refused, {
      src,
      s: f.status
    });
    return tt(TX.fetchError.srcWhy, {
      src,
      r: fetchWhy(f.sentence ? 'failed' : f.code, f.status ??
        null, f
      ) // quand le lanceur a donné sa phrase (`sentence`), la raison est dans sa carte : « a échoué », jamais « fichier illisible » (SOG-0368)
    });
  }).join(' ; ');
}
/** Le motif d'un code d'erreur d'un élément propre aux jeux autres que la base (TX.itemError : « un terrain à la fois »…), sinon le code tel quel. */
const itemWhy = code => M.own(TX.itemError, code) ? tt(M.own(TX.itemError, code)) : code ?? '';
/** La ligne d'une source dans un téléchargement : son nom et son état en peu de mots (téléchargée : n fichiers, inchangée, échec :
 *  code et statut HTTP, ignorée : licence non déclarée, manuelle). */
function sourceLineHtml(s) {
  const size = s.bytes !== null ? M.fmtBytes(s.bytes, lang()) : '',
    word = s.state === 'downloaded' ? s.files !== null ? tt(TX.sourceState.downloaded, {
      n: count('file', s.files) + (size ? ` (${size})` : '')
    }) : tt(TX.sourceState.downloadedNo) : s.state === 'failed' ? tt(TX.sourceState.failed, {
      r: fetchWhy(s.code, s.status)
    }) : s.state === 'skipped' ? tt(s.code === 'personal' ? TX.sourceState.skippedPersonal : s.code === 'absent' ? TX.sourceState
      .skippedAbsent :
      TX.sourceState.skipped) : tt(M.own(TX
      .sourceState, s.state)),
    k = M.own({
      downloaded: 'ok',
      unchanged: 'ok',
      failed: 'err'
    }, s.state);
  return `<li data-source="${esc(s.id)}" data-state="${s.state}"><i class="f-dot"${kind(k)} aria-hidden="true"></i><span><b>${esc(sourceName(s.id))}</b> : ${esc(word)}</span></li>`;
}
/** La phrase d'une zone dans la marche d'un verbe : en attente, en cours (n / m sources), terminée, échec (le motif écrit en toutes lettres). */
function zoneWord(r, verb, set = 'base') {
  const T = verb === 'fetch' ? TX.fetchState : verb === 'purge' ? TX.purgeState : TX.zoneState;
  if (r.key === 'failed') return tt(T.failed, {
    r: verb === 'fetch' ? sourcesWhy(M.sourceRows(opView(set)?.zones?.[r.zone]).filter(x => x.state === 'failed').map(x => ({
        source: x.id,
        code: x.code,
        status: x.status,
        offline: x.offline,
        host: x.host
      }))) || fetchWhy(r.code, null) : verb !== 'purge' && M.own(TX.zoneError, r.code) ? tt(M.own(TX.zoneError, r.code)) : r.code ===
      'unknown' ? tt(TX
        .zoneError.unknown) : itemWhy(r
        .code) // un code que le module ne connaît pas (un jeu autre que la base) : sa phrase, sinon tel quel
  });
  if (/[NP]$/.test(r.key)) return tt(T[r.key], {
    n: r.n,
    m: r.m
  });
  if (verb === 'purge' && r.key === 'done') return tt(T.done, {
    n: count('file', r.files ?? 0),
    s: M.fmtBytes(r.bytes ?? 0, lang())
  });
  return tt(T[r.key]);
}
/** Le nom d'un élément d'un jeu dans la langue : la zone (base), l'État (procédures), « Cycle 2611 » (le cycle, désigné par sa date d'effet), le
 *  type OACI tel quel. */
export function itemName(set, id) {
  if (set === 'base') return zoneText(S.d?.zones, id);
  if (set === 'proc') return M.bulkName(S.d?.byState, id, li());
  if (set === 'vfr') return S.airac && /^\d{4}-\d{2}-\d{2}$/.test(id) ? tt(TX.cycle, {
    c: M.cycleName(S.airac, id)
  }) : id;
  return M.own(TX.stepName, id) ? tt(M.own(TX.stepName, id)) : id; // les appareils : les trois étapes
}
/** La vue du dernier travail du jeu, ramenée à la forme de la base (M.normView) pour les lignes d'éléments. */
const opView = set => M.normView(set, S.view);
/** La ligne d'un élément dans la marche : point de couleur, nom, phrase ; pour un téléchargement, dessous une ligne par source. `set` : le jeu
 *  (la base garde data-zone-state, les autres data-item-state). */
function zoneLineHtml(r, verb = 'build', set = 'base') {
  const word = zoneWord(r, verb, set),
    attr = set === 'base' ? 'data-zone-state' : 'data-item-state',
    k = {
      built: 'ok',
      done: 'ok',
      failed: 'err',
      building: 'accent',
      fetching: 'accent',
      purging: 'accent',
      stopped: 'warn',
      cancelled: 'warn'
    } [r.state],
    head = `<b>${esc(itemName(set, r.zone))}</b> : ${esc(word)}`;
  if (verb === 'fetch') {
    const src = M.sourceRows(opView(set)?.zones?.[r.zone]);
    return `<li ${attr}="${esc(r.zone)}" data-state="${r.state}"><i class="f-dot"${kind(k)} aria-hidden="true"></i><div>${head}${src.length ? `<ul class="d-sl" data-sources>${src.map(sourceLineHtml).join('')}</ul>` : ''}</div></li>`;
  }
  return `<li ${attr}="${esc(r.zone)}" data-state="${r.state}"><i class="f-dot"${kind(k)} aria-hidden="true"></i><span>${head}</span></li>`;
}
/** « 12 terrains » : le nombre fait, avec le nom de ce que le travail compte (la vue dit son unité : aerodromes, steps…) ; la base compte des zones ; un
 *  jeu dont l'unité est inconnue donne le nombre seul. */
export function runUnit(set, view, n) {
  if (set === 'base' && view?.unit !== 'charts' && view?.unit !== 'aerodromes') return count('zone',
    n); // la lecture des cartes (base/charts-build) compte des cartes
  const u = M.own({
    steps: 'step',
    aerodromes: 'aerodrome',
    files: 'file',
    types: 'type',
    states: 'state',
    zones: 'zone',
    cycles: 'cycle',
    sheets: 'sheet',
    charts: 'chart'
  }, view?.unit);
  return u ? count(u, n) : String(n);
}
/** La marche : barre, « n zones sur m », étape, temps écoulé, « Arrêter », une ligne par zone (par source pour un téléchargement). */
/** Le compte global des sources lues par le travail (job.data.inputs : { done, total }, aerodb cee79213e), une seule fois en tête de la
 *  marche ; rien sans total. */
function inputsHtml(v) {
  const i = v?.inputs,
    n = M.num(i?.done),
    m = M.num(i?.total);
  return n !== null && m !== null && m > 0 ? ` <span class="f-muted" data-inputs>${esc(tt(TX.inputsCount, { n, m }))}</span>` : '';
}

function runningHtml() {
  const run = S.run,
    set = run.set,
    p = M.progress(S.view, S.ids),
    stopping = run.phase === 'stopping',
    shown = run.verb !== M.PICKUP.verb && (p.total > 0 || set === 'base' && !M.SETS[set]
      .free
    ); // un jeu dont on ne connaît pas encore les éléments ne compte pas « 0 sur 0 » ; la prise de fichiers compte des fichiers à la fin
  return `<div class="d-run" data-running data-op="${run.verb}" data-run-set="${esc(set)}"${run.dry ? ' data-dry' : ''} data-phase="${run.phase}">
    <div class="d-runhead">${S.reread && set === 'base' && run.verb === 'build' ? `<b data-reread>${esc(tt(TX.gn.run))}</b> ` : ''}${shown ? `<b data-count>${esc(tt(TX.runCount, { n: runUnit(set, S.view, p.done), m: p.total }))}</b>` : ''}
      ${S.chunk ? `<span class="f-muted" data-chunk>${esc(tt(S.chunk.purge ? TX.chunkPurge : TX.chunk, { i: S.chunk.i, n: S.chunk.n, z: M.MAX_ZONES }))}</span>` : ''}<span data-step>${esc(stopping ? tt(TX.stopping) : S.reread && set === 'base' && run.verb === 'build' ? tt(TX.gn.runStep) : S.view?.step || '')}</span>${inputsHtml(S.view)}
      <span class="f-muted" data-elapsed>${esc(tt(TX.elapsed, { t: M.clock((Date.now() - run.t0) / 1e3) }))}</span></div>
    <div class="d-bar" role="progressbar" aria-valuemin="0" aria-valuemax="${p.total}" aria-valuenow="${p.done}"${S.view && p.pct !== null ? '' : ' data-indeterminate'}><i style="width:${p.pct ?? 0}%"></i></div>
    ${run.verb === M.PICKUP.verb ? '' : `<ul class="d-zl">${M.zoneRows(opView(set), S.ids, run.verb, set !== 'base').map(r => zoneLineHtml(r, run.verb, set)).join('')}</ul>`}
    <p><button type="button" data-verb="stop"${stopping ? ' disabled' : ''}>${esc(tt(TX.stop))}</button></p>${!stopping && M.chartsPhase(S.view) ? `
    <p class="f-muted" data-stop-note>${esc(tt(TX.chartsStop))}</p>` : ''}</div>`;
}
/** Les fins possibles d'une construction (les genres de M.outcome), une ligne par genre : le niveau, le conseil (clé de TX.advice pour la base, de TX.setAdvice pour les autres) et la phrase
 *  de la base [0] et des autres jeux [1] (absente : ce genre n'existe pas pour ce jeu). */
const SUM_KINDS = {
  done: {
    level: 'ok',
    text: [TX.sumDone, TX.setSum.buildDone]
  },
  partial: {
    level: 'warn',
    advice: 'partial',
    text: [TX.sumPartial, TX.setSum.buildPartial]
  },
  failed: {
    level: 'err',
    advice: 'failed',
    text: [TX.sumFailed, TX.setSum.buildFailed]
  },
  cancelled: {
    level: 'warn',
    advice: 'cancelled',
    text: [TX.sumCancelled, TX.setSum.buildStopped]
  },
  interrupted: {
    level: 'warn',
    advice: 'interrupted',
    text: [TX.sumInterrupted, TX.setSum.buildInterrupted]
  },
  stopped: {
    level: 'err',
    text: [TX.sumStopped] // SOG-0837 : propre à la base (les autres jeux n'ont pas ce genre de fin : l'échec)
  },
  'no-browser': {
    level: 'err',
    text: [TX.sumNoBrowser]
  },
  'xplane-in-page': {
    level: 'err',
    text: [TX.sumXplane]
  },
  'no-codes': {
    level: 'err',
    text: [null, TX.setSum.noCodes]
  },
  'no-script': {
    level: 'err',
    text: [null, TX.setSum.noScript]
  },
  'no-types': {
    level: 'err',
    text: [null, TX.setSum.noTypes]
  },
  'no-pypdf': {
    level: 'err',
    text: [null, TX.vfrSum.noPypdf]
  },
  'no-cache': {
    level: 'err',
    text: [null, TX.vfrSum.noCache]
  },
  invalid: {
    level: 'err',
    text: [null, TX.vfrSum.invalid]
  },
  'merge-pending': {
    level: 'err',
    text: [TX.mergePending, TX.mergePending]
  }
};
/** Le résumé de fin d'une construction (aussi le texte de la notification) : { text, advice, level, notes? } d'après la fin calculée par M.outcome. Un seul tableau de genres (SUM_KINDS) pour
 *  tous les jeux ; le nom des éléments et le libellé viennent du jeu (la base compte des zones, les autres leur propre unité). Un genre que ce jeu ne connaît pas est un échec. Sans trigramme le
 *  lanceur ne commite pas (points VFR) : une note le dit. */
export function summary(out, set = 'base') {
  const base = set === 'base',
    i = base ? 0 : 1,
    n = out.built.length,
    unit = base ? 'zone' : M.SETS[set].unit,
    v = {
      s: base ? '' : tt(TX.setLabel[set]),
      built: count(unit, n),
      failed: out.failed.length,
      zones: out.failed.map(f => nameOf(f.zone)).join(', '), // SOG-0776 (a) : le NOM du pays (« Royaume-Uni »), jamais son code (« gb »)
      items: out.failed.map(f => itemName(set, f.zone)).join(', '),
      why: out.kind === 'stopped' ? tt(M.own(TX.zoneError, out.why) || TX.zoneError.unknown) :
      '', // SOG-0837 : ce qui a arrêté la construction, avec les mots de la ligne d'un échec de zone
      n: base ? n : count(unit, n)
    },
    known = M.own(SUM_KINDS, out.kind),
    row = known?.text[i] ? known : SUM_KINDS.failed,
    bare = row === SUM_KINDS.failed && !(v.failed > 0 && (base ? v.zones : v
      .items)), // un échec sans zone en échec à nommer : « 0 en échec () » ne s'écrit jamais
    sm = {
      text: tt(bare ? (base ? TX.sumFailedBare : TX.setSum.buildFailedBare) : row.text[i], v),
      level: row.level,
      ...(row.advice ? {
        advice: (base ? TX.advice : TX.setAdvice)[row.advice]
      } : {})
    };
  return !base && out.noCommit ? {
    ...sm,
    level: sm.level === 'ok' ? 'warn' : sm.level,
    notes: [tt(TX.vfrNoCommit)]
  } : sm;
}
/** Les avertissements du résultat d'une construction de Procédures, en phrases (la même source pour la notification de fin et pour les lignes sous « Dernière opération ») : `noBase` (SOG-0864, une par cycle), `indexReset` (SOG-0866,
 *  une par cycle), `kept` (SOG-0866, une, le total), `replaced` (Q-0357, une, le total) et `noVac` (SOG-0909, une) ; [] sans ces champs. Chacune est `{ text, tone }` : 'warn' (orange) quand quelque chose reste à faire ou n'a pas été appliqué, 'info' (neutre) quand
 *  la règle a joué comme le pilote l'a voulu — `replaced` seulement (l'ergonome, 10 déc. : un avertissement qui s'allume quand tout va bien use tous les autres) ; la même teinte pour la ligne et pour la notification. */
export function procWarnings(out) {
  const cyc = cycle => S.airac ? M.cycleName(S.airac, cycle) : cycle,
    w = [];
  const warn = text => w.push({
    text,
    tone: 'warn'
  });
  for (const cycle of [...new Set((out.noBase || []).filter(b => b.unplaced > 0).map(b => b.cycle))]) warn(tt(TX.procNoBase, {
    c: cyc(cycle),
    n: out.noBase.filter(b => b.cycle === cycle).reduce((a, b) => a + b.unplaced, 0)
  }));
  for (const cycle of [...new Set((out.indexReset || []).map(r => r.cycle))]) warn(tt(TX.procIndexReset, {
    c: cyc(cycle)
  }));
  const kept = (out.kept || []).reduce((a, k) => a + k.count, 0);
  if (kept) warn(tt(TX.procKept, {
    n: kept
  }));
  const replaced = (out.replaced || []).reduce((a, k) => a + k.count, 0);
  if (replaced) w.push({
    text: tt(TX.procReplaced, {
      n: replaced
    }),
    tone: 'info'
  });
  if ((out.noVac || []).length) warn(tt(TX
    .procNoVac)); // SOG-0909 : une phrase, quel que soit le nombre d'États (orange : il reste à poser l'atlas)
  if (out.vacIndex) warn(tt(TX.procVacIndex)); // SOG-0948 : l'index des cartes VAC du SIA n'a pas pu être lu (Construire ou Télécharger)
  return w;
}
/** Une part de phrase au singulier ou au pluriel : TX[key] = [[singulier], [pluriel]]. */
const plural = (key, n) => tt(TX[key][n === 1 ? 0 : 1], {
  n
});
/** Le résumé d'un téléchargement : { text, outside (la phrase des fichiers hors synchronisation, vide sans), level }. */
export function fetchSummary(out, set = 'base') {
  if (set === 'vfr') {
    const v = {
      s: tt(TX.setLabel.vfr),
      c: out.counts.fetched,
      u: out.counts.unchanged,
      p: plural('vfrNotPublished', out.counts.notPublished),
      f: plural('fetchFails', out.failed.length)
    };
    return {
      text: tt(out.kind === 'no-base' ? TX.vfrSum.noBase : out.kind === 'not-published' ? TX.vfrSum.notPublished : out.kind ===
        'interrupted' ? TX.setSum
        .fetchInterrupted : out.kind === 'cancelled' ? TX.vfrSum.fetchStopped : TX.vfrSum.fetchDone, v),
      outside: '',
      level: out.level
    };
  }
  if (set !== 'base') {
    const T = TX.setSum,
      unit = M.SETS[set].unit,
      v = {
        s: tt(TX.setLabel[set]),
        c: out.counts ? count('aerodrome', out.counts.fetched) : count(unit, out.fetched.length), // proc/fetch compte des terrains
        u: out.counts ? count('aerodrome', out.counts.unchanged) : count(unit, out.unchanged.length),
        f: plural('fetchFails', out.failed.length)
      };
    return {
      text: tt(out.kind === 'nothing' ? T.fetchNothing : out.kind === 'interrupted' ? T.fetchInterrupted : out.kind === 'cancelled' ? T
        .fetchStopped : out.kind === 'no-codes' ? T.noCodes : out.kind === 'no-script' ? T.noScript : T.fetchDone, v),
      outside: out.outside > 0 ? plural('fetchOutside', out.outside) : '',
      level: out.level
    };
  }
  const v = {
      c: plural('fetchChanged', out.fetched.length),
      u: plural('fetchSame', out.unchanged.length),
      f: plural('fetchFails', new Set(out.failed.map(f => f.zone))
        .size) // des zones, pas des sources : une zone dont deux sources échouent est un échec
    },
    text = out.kind === 'nothing' ? tt(TX.fetchNothing) : out.kind === 'interrupted' ? tt(TX.fetchSumInterrupted) : out.kind ===
    'cancelled' ? tt(
      TX.fetchSumStopped, v) : tt(TX.fetchSum, v);
  return {
    text,
    outside: out.outside > 0 ? plural('fetchOutside', out.outside) : '',
    level: out.level
  };
}
/** Le résumé de la fin d'une purge : { text, notes (les phrases des avertissements), level } ; `none` : le plan n'avait rien à retirer. */
export function purgeSummary(out, none = false) {
  if (none) return out?.unread > 0 ?
  { // rien à retirer PARCE QUE les verdicts ne se lisent pas : une note qui le dit, pas « rien à purger » seul
    text: tt(TX.purgeNothingUnread),
    notes: [],
    level: 'warn'
  } : {
    text: tt(TX.purgeNothing),
    notes: [],
    level: 'ok'
  };
  const text = {
    done: TX.purgeDone,
    partial: TX.purgePartial,
    failed: TX.purgeFailed,
    cancelled: TX.purgeStopped,
    interrupted: TX.purgeInterrupted
  } [out.kind];
  return {
    text: tt(text, {
      n: count('file', out.files),
      s: M.fmtBytes(out.bytes, lang())
    }),
    notes: purgeNotes(out),
    level: out.level
  };
}
/** Les PDF de cartes gardés : la phrase des verdicts illisibles À LA PLACE de celle des cartes jugées, jamais les deux. */
function keptForReview(out) {
  return out.unread > 0 ? plural('purgeUnread', out.unread) : out.judged > 0 ? plural('purgeJudged', out.judged) : '';
}
/** Les phrases des avertissements d'une purge : les fichiers du SIA partagés (purger la France), les fichiers suivis par git gardés,
 *  les chemins refusés. */
function purgeNotes(out) {
  return [out.shared ? tt(TX.purgeShared) : '', out.kept > 0 ? plural('purgeKept', out.kept) : '', keptForReview(out), out.unsafe > 0 ?
    plural('purgeUnsafe', out.unsafe) : ''
  ].filter(Boolean);
}
/** La question de la purge, faite du plan (le résultat à blanc) : « Purger 12 fichiers (13,8 Mo) des sources de France, Espagne ? » puis,
 *  s'il y a lieu, la phrase des fichiers du SIA partagés et celle des fichiers suivis par git gardés. */
export function purgeAsk(out, set = 'base') {
  const names = set === 'base' ? M.orderZones(out.zones, S.d.zones).map(z => M.zoneName(S.d.zones, z, li())).join(', ') : out.zones.filter(
    z => z !== '*').map(z =>
    itemName(set, z)).join(', ') || tt(TX.setLabel[set]);
  return [tt(set === 'base' ? TX.purgeAsk : TX.purgeAskSet, {
    n: count('file', out.files),
    s: M.fmtBytes(out.bytes, lang()),
    z: names
  }), out.shared ? tt(TX.purgeShared) : '', out.kept > 0 ? plural('purgeKept', out.kept) : '', keptForReview(out)].filter(Boolean).join(
    ' ');
}
/** Les sources à déposer à la main : leur nom (×4) en lien seulement si l'adresse est en https://, sinon le nom seul. */
function manualHtml(list, set = 'base') {
  if (!list.length) return '';
  const item = m => {
    const name = esc(m.name?.[li()] || m.name?.[0] || sourceName(m.source)),
      label = M.isHttps(m.url) ? `<a href="${esc(m.url)}" target="_blank" rel="noopener noreferrer">${name}</a>` : `<span>${name}</span>`;
    return `<li data-manual="${esc(m.zone)}:${esc(m.source)}">${esc(itemName(set, m.zone))} : ${label}${m.pickup && m.expected ? ` <span class="f-muted">(${esc(m.expected)})</span>` : ''}</li>`;
  };
  const zones = [...new Set(list.filter(m => m.pickup).map(m => m.zone))],
    off = !zones.length || gateOf('base', zones.length, [M.PICKUP.verb]).verbs[M.PICKUP.verb].disabled ? ' disabled' : '';
  return `<p data-manual-hint>${esc(tt(TX.fetchManual))}</p><ul class="d-manual" data-manual-list>${list.map(item).join('')}</ul>
    ${set === 'base' && zones.length ? `<p><button type="button"${missingList().length ? ' class="primary"' : ''} data-verb="pickup" data-zones="${esc(zones.join(','))}"${off}>${esc(tt(TX.pickup))}</button></p>` : ''}`;
}
/** Les fins où RIEN n'a tourné (pas de navigateur, pas de script, rien à faire…) : une phrase, sans l'étiquette « Dernière opération » (aucune opération n'a eu lieu). */
export const NO_RUN = new Set(['nothing', 'no-codes', 'no-script', 'no-types', 'no-base', 'not-published', 'no-browser', 'xplane-in-page',
  'no-pypdf', 'no-cache', 'merge-pending'
]);
/** SOG-0774 (l'ergonome) : la fin d'une opération est un ÉVÉNEMENT : l'étiquette « DERNIÈRE OPÉRATION » et, en gris, son moment (« le 02/12/2026 à 14:05 », le jour comme la fiche le dit, l'heure du poste en 24 h), puis la phrase de fin, en graisse normale et dans la couleur de son niveau ; sans heure valable (le lanceur ne l'a pas dite) : l'étiquette seule. */
function resultHead(sm, at, kind = '') {
  const d = Number.isFinite(at) ? new Date(at) : null,
    p = n => String(n).padStart(2, '0'),
    when = d ? ` <span data-last-op-at>${esc(tt(TX.lastOp.at, {
      d: dateWords(`${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`),
      t: `${p(d.getHours())}:${p(d.getMinutes())}`
    }))}</span>` : '';
  return `${NO_RUN.has(kind) ? '' : `<p class="d-lastop" data-last-op><b>${esc(tt(TX.lastOp.label))}</b>${when}</p>`}<p class="${sm.level === 'ok' ? 'f-ok' : 'f-warn'}" data-result-text>${esc(sm.text)}</p>`;
}
/** SOG-0776 (b), la règle générale de l'ergonome : à la RÉOUVERTURE d'une fin (`r.live` faux), la liste des éléments se réduit aux NON faits SEULEMENT quand la phrase de fin dit le compte des faits
 *  (« Base construite : 25 zones ; 1 en échec », « … ; zones déjà construites : n », « Téléchargé : n nouveautés, n sans changement ») ; sinon elle reste entière, et en direct aussi. Les lignes « en cours »
 *  et « en attente » restent listées avec leur mot : elles disent où reprendre. `says` : les genres de fin dont la phrase dit ce compte, par verbe (la fin interrompue de la base le dit depuis SOG-0776 ;
 *  celle des autres jeux et celle d'un téléchargement ne le disent pas), `done` : l'état « fait » du verbe. */
const COUNTS_DONE = {
  build: {
    done: 'built',
    says: base => base ? ['partial', 'cancelled', 'interrupted', 'stopped'] : ['partial', 'cancelled']
  },
  fetch: {
    done: 'done',
    says: () => ['partial', 'cancelled']
  }
};

function undoneRows(r, rows, verb, base) {
  const rule = COUNTS_DONE[verb];
  return r?.live === false && rule && rule.says(base).includes(r.out?.kind) ? rows.filter(z => z.state !== rule.done) : rows;
}
/** La fin d'un téléchargement : le résumé, les fichiers hors synchronisation, les sources manuelles, les lignes des zones et de leurs sources. */
function fetchResultHtml(out, set = 'base', at = null, r = null) {
  const sm = fetchSummary(out, set),
    rows = ['nothing', 'no-codes', 'no-script', 'no-base', 'not-published'].includes(out.kind) ? [] : M.zoneRows(opView(set), S.ids,
      'fetch', set !==
      'base'), // rien n'a tourné : pas de lignes « en attente »
    shown = undoneRows(r, rows, 'fetch', set === 'base');
  return `<div data-build-result data-op="fetch" data-result="${out.kind}">${resultHead(sm, at, out.kind)}
    ${sm.outside ? `<p class="f-warn" data-outside>${esc(sm.outside)}</p>` : ''}
    ${crowdedHtml(out.crowded)}
    ${set === 'proc' ? procWarnings(out).map(n => `<p class="f-warn" data-line data-proc-warn data-tone="${n.tone}">${esc(n.text)}</p>`).join('') : ''}
    ${manualHtml(out.manual, set)}
    ${failedHtml(out, set)}
    ${shown.length ? `<ul class="d-zl">${shown.map(z => zoneLineHtml(z, 'fetch', set)).join('')}</ul>` : ''}</div>`;
}
/** Les échecs d'un téléchargement ou d'une construction des points VFR : une ligne par carte ou par problème du plan (l'OACI ou « plan », puis le motif),
 *  sept au plus, le reste sous « n autres ». */
function failedHtml(out, set) {
  if (set !== 'vfr' || !out.failed.length) return '';
  const {
    visible,
    more
  } = M.split(out.failed);
  return `<ul class="d-sl" data-failed>${visible.map(f => `<li data-failed-item="${esc(f.zone)}"><b>${esc(f.zone)}</b> : ${esc(itemWhy(f.error ?? ''))}</li>`).join('')}${more.length ? `<li>${esc(tt(TX.moreStates, { n: more.length }))}</li>` : ''}</ul>`;
}
/** La fin d'une purge (ou « Rien à purger » quand le plan est vide) : le résumé, les phrases des avertissements, les lignes des zones. */
function purgeResultHtml(r) {
  const set = r.set || 'base',
    v = opView(set),
    sm = purgeSummary(r.out, !!r.nothing),
    rows = !r.nothing && v?.zones ? M.zoneRows(v, S.ids, 'purge', set !== 'base') : [];
  return `<div data-build-result data-op="purge" data-result="${r.nothing ? 'nothing' : r.out.kind}">${resultHead(sm, r.at, r.nothing ? 'nothing' : r.out.kind)}
    ${sm.notes.map(n => `<p class="f-muted" data-line>${esc(n)}</p>`).join('')}
    ${rows.length ? `<ul class="d-zl">${rows.map(z => zoneLineHtml(z, 'purge', set)).join('')}</ul>` : ''}</div>`;
}
/** Le résumé de la fin d'une publication de fiches : { text, level } (aussi le texte de la notification) ; `none` : le plan n'avait rien à faire. */
export function sheetsSummary(out, none = false) {
  const v = {
    c: count('sheet', out.copied),
    r: count('sheet', out.removed)
  };
  if (none) return {
    text: tt(TX.sheetsNothing),
    level: 'ok'
  };
  return {
    text: tt({
      done: TX.sheetsDone,
      failed: TX.sheetsFailed,
      'no-author': TX.sheetsNoAuthor,
      'merge-pending': TX.mergePending,
      cancelled: TX.sheetsStopped,
      interrupted: TX.sheetsInterrupted
    } [out.kind], v),
    level: out.level
  };
}
/** La fin d'une publication de fiches (ou « Rien à publier » quand le plan est vide) : une phrase. */
function sheetsResultHtml(r) {
  const sm = sheetsSummary(r.out, !!r.nothing);
  return `<div data-build-result data-op="publish" data-result="${r.nothing ? 'nothing' : r.out.kind}">${resultHead(sm, r.at, r.nothing ? 'nothing' : r.out.kind)}</div>`;
}
/** La fin de la dernière opération du panneau `panel` (M.panelOf) : la phrase de résumé, ce qu'il y a à faire, puis les lignes des éléments (leurs
 *  derniers états, avec le motif des échecs) ; ou la phrase d'un départ refusé. Vide si la dernière opération est celle d'un autre panneau. */
function resultHtml(panel = 'base', carded = false) {
  const r = S.result;
  if (!r || M.panelOf(r.set || 'base', r.verb) !== panel) return '';
  if (r.verb === M.PICKUP.verb && !r.refused) return pickupResultHtml(r);
  if (r.refused && (carded || S.busy) && r.refused.key === 'busy')
    return ''; // la carte (ici ou à l'endroit du geste) dit déjà quelle opération tourne
  if (r.refused) return `<div data-build-result data-result="refused" data-refusal="${r.refused.key}"><p class="f-warn">${esc(refusedText(r.refused))}</p></div>`;
  const set = r.set || 'base';
  if (panel === 'sheets') return sheetsResultHtml(r);
  if (r.verb === 'fetch') return fetchResultHtml(r.out, set, r.at, r);
  if (r.verb === 'purge') return purgeResultHtml(r);
  const sm = summary(r.out, set),
    v = opView(set),
    rows = v?.zones && !['no-browser', 'xplane-in-page', 'no-codes', 'no-script', 'no-types', 'no-pypdf', 'no-cache', 'merge-pending']
    .includes(r.out
      .kind) ? M.zoneRows(
      v, S.ids,
      'build', set !== 'base') : []; // rien n'a tourné : pas de lignes « en attente »
  const shown = undoneRows(r, rows, 'build', set === 'base');
  // des sources d'un cycle passé (reconstruire sans télécharger refait l'ancien) : UNE ligne qui nomme chaque source une fois ; rien sinon (jamais « construit pour le cycle X » pour toutes les zones)
  const blocked = set === 'base' && r.out.blocking?.length ? blockingHtml(r.out) : '';
  return `<div data-build-result data-result="${r.out.kind}">${resultHead(sm, r.at, r.out.kind)}${blocked}
    ${(sm.notes || []).map(n => `<p class="f-warn" data-line>${esc(n)}</p>`).join('')}
    ${set === 'proc' ? procWarnings(r.out).map(n => `<p${n.tone === 'warn' ? ' class="f-warn"' : ''} data-line data-proc-warn data-tone="${n.tone}">${esc(n.text)}</p>`).join('') : ''}
    ${sm.advice ? `<p class="f-muted" data-advice>${esc(tt(sm.advice))}</p>` : ''}
    ${failedHtml(r.out, set)}
    ${shown.length ? `<ul class="d-zl">${shown.map(z => zoneLineHtml(z, 'build', set)).join('')}</ul>` : ''}</div>`;
}
/** La carte (ou, d'un lanceur qui ne dit pas laquelle, la phrase seule) d'une autre opération du lanceur à l'endroit `place` ; '' sans. */
export function cardAreaHtml(panel, place = 'head') {
  return busyCardHtml(panel, place) || (S.other && !S.other.id && !S.run && !S.busy && (S.otherAt || 'head') === place && S.other.step ?
    `<p class="f-muted" data-other>${esc(tt(TX.otherRunning, { s: S.other.step }))}</p>` : '');
}
/** Ce que dit un panneau sous ses boutons, à l'endroit `place` ('head' : la barre d'état, 'group' : le corps d'un paquet, 'todo' : le bloc du mois, 'publish', 'later' ; la fiche d'un pays a son propre fil, zoneop.js) : la carte d'une autre opération du lanceur (À L'ENDROIT du geste refusé), puis la marche
 *  (si c'est son jeu qui tourne) ou la dernière fin, là où le dernier geste a été fait (S.at ; la carte « Tout mettre à jour » rend la main à la barre d'état). */
export function opAreaHtml(panel, place = 'head') {
  const here = S.run && M.panelOf(S.run.set, S.run.verb) === panel,
    card = busyCardHtml(panel,
      place), // la carte de l'opération qui tourne remplace la phrase nue « une autre opération est en cours » (SOG-0245)
    at = S.at || 'head',
    mine = panel !== 'base' || at === place || place === 'head' && at === 'chain',
    bare = S.other && !S.other.id && !S.run && !S.busy && (S.otherAt || 'head') === place && S.other.step ? `<p class="f-muted" data-other>${esc(tt(TX.otherRunning, { s: S.other.step }))}</p>` :
    ''; // un lanceur qui ne dit pas laquelle : la phrase seule, au même endroit
  const pkgLine = panel === 'base' && mine && !here && !S.run && !S.zop ? packageUpdateHtml() :
    ''; // SOG-0746 amendé : la ligne du paquet complet de « Mettre à jour » (son avancement, ses réserves)
  return `${card || bare}
    ${!mine ? '' : here ? runningHtml() : S.run ? '' : pkgLine + resultHtml(panel, !!card)}`;
}
/** Les États proposés aux procédures : verts et oranges de coverageByState(), dans l'ordre de leurs noms, ET seulement ceux dont un pays est DÉFINI sur ce poste (la couverture, S.d.cov.ids) : rien n'est lu, téléchargé ni construit pour un pays que le pilote n'a pas défini (les États-Unis au premier lancement,
 *  où seule l'Europe est activée : la liste, la carte, la lecture d'état du lanceur et la chaîne partent toutes de cette liste). */
export function procList() {
  const cov = new Set(S.d?.cov?.ids || []);
  return M.procItems(S.d?.byState, li()).filter(i => M.PROC_ZONES[i.id]?.some(z => cov.has(z)));
}
/** Le choix d'un jeu de zones qui n'est PAS la sélection de la liste (le « Mettre à jour » d'un paquet, SOG-0188) : { ids, personal } avec la case « personnel » appliquée à ces zones ; la sélection cochée n'est pas touchée. */
export function selectionOf(ids) {
  return {
    ids,
    personal: personalPicked(ids)
  };
}
/** Ce qu'un panneau a choisi : { ids (les éléments, dans l'ordre), personal (base), cycle (date d'effet, points VFR), codes et bad (appareils : les
 *  types valides et les refusés) }. Les États cochés qui ne sont plus proposés ne comptent pas. */
export function selection(set) {
  if (set === 'base') {
    const {
      ticked
    } = buildZones();
    return {
      ids: ticked,
      personal: personalPicked(ticked)
    };
  }
  if (set === 'proc') return {
    ids: procList().map(i => i.id).filter(id => S.picked.has(id))
  };
  if (set === 'vfr') {
    const cycle = S.airac ? S.airac.cycleOf(S.now).date : null;
    return {
      ids: cycle ? [cycle] : [],
      cycle
    };
  }
  const p = M.parseCodes(S.codes);
  return {
    ids: p.codes,
    codes: p.codes,
    bad: p.bad
  };
}
/** La raison grise « une autre opération est en cours » : la carte de l'opération la dit déjà (son titre) quand elle est à l'écran du panneau, ou la tête de la base (headSaysBusy) pour tout autre endroit du panneau de la base ; jamais deux fois. null alors, sinon la raison telle quelle. `own` : l'appel de la tête elle-même. */
export const greyOnce = (reason, panel, place = 'head', own = false) => reason === 'busy' && (busyCardHtml(panel, place) || panel ===
    'base' && !own && headSaysBusy()) || reason === 'reading' ? null :
  reason; // « reading » : la ligne de lecture (ou « état non lu » avec « Réessayer ») le dit déjà, au-dessus : la même phrase sous chaque bouton gris la redirait (et dirait « Lecture… » sur un échec) (SOG-0511)
/** Ce que la tête de la base dit sous « Mettre à jour » : le compte des zones qu'il reste à traiter (`zonesLeft`), la raison grise du bouton (jamais deux fois : `greyOnce`) et le cas SOG-0834 (il ne reste que des pays qui attendent la coche d'usage personnel : « Tout mettre à jour » ne les prend pas, il est éteint avec sa cause, la phrase existante, et le lien qui mène à la coche, SOG-0568).
 *  UNE seule lecture de la règle : la tête (stateHeadHtml) et la prise du fichier téléchargé (verbsHtml, headSaysBusy) la partagent. */
function headReason(sc, all) {
  const {
    lone,
    none
  } = zonesLeft(sc, all.plan);
  return {
    lone,
    none,
    // la carte de l'opération, dans la tête OU sous la chaîne (le même panneau), dit déjà la phrase : jamais deux fois (a5bf19a8b5 : la marche dans le même panneau, pas de lien ; la phrase non plus)
    reason: ['head', 'chain'].some(p => greyOnce(all.gate.reason, 'base', p, true) === null) ? null : all.gate
      .reason, // la tête elle-même : la règle des autres endroits du panneau (headSaysBusy) ne la regarde pas
    tickOnly: none && lone > 0 && sc.counts?.personal.length === lone
  };
}
/** La tête de la base écrit-elle déjà « Une opération est en cours : … » sous « Mettre à jour » ? Alors la prise du fichier téléchargé ne la redit pas à côté de son bouton : une phrase, une fois dans le panneau (SOG-0929 c, la capture de l'utilisateur du 15 déc. 2026 : la même phrase, avec son lien, deux fois de suite). */
export function headSaysBusy() {
  const all = chainButton(),
    h = headReason(updateScope(), all);
  return statusPhase() !== 'loading' && all.gate.reason === 'busy' && !h.tickOnly && !h.none && !!h
    .reason; // pendant le chargement la tête ne dit que la lecture, sans sa raison grise : les autres blocs disent la leur
}
/** Les boutons Télécharger · Construire · Purger d'un panneau (gris pour la raison de M.setGate) ; pour la base, entre Télécharger et Construire, « Prendre le fichier téléchargé » (`pk` : l'état de
 *  son verbe base/pickup, grisé pour sa propre raison). */
function verbsHtml(gate, panel, pk) {
  const off = verb => gate.verbs[verb].disabled ? ' disabled' : '',
    miss = !!pk && missingList().length >
    0; // un cycle manuel manque : la prise du fichier passe avant Construire (qui referait l'ancien cycle)
  const base = panel === 'base';
  const dl = `<button type="button" data-verb="download"${off('fetch')}>${esc(tt(TX.download))}</button>`,
    pick = pk ? `<button type="button"${miss ? ' class="primary"' : ''} data-verb="pickup"${pk.disabled ? ' disabled' : ''}>${esc(tt(TX.pickup))}</button>` : '',
    pickWhy = pk?.disabled && greyOnce(pk.reason, panel) ? `<p class="f-muted" data-pickup-reason>${greyReasonHtml(pk.reason, `panel:${panel}`)}</p>` :
    '', // le bouton est gris : sa raison est écrite à côté de lui
    rebuild = `<button type="button"${miss || base ? '' : ' class="primary"'} data-verb="build"${off('build')}>${esc(tt(base ? TX.upd.recompute : TX.build))}</button>`,
    purge = chap('purge', `<button type="button" data-verb="purge"${off('purge')}>${esc(tt(TX.purge))}</button>`); // supprime : niveau 3
  if (!base) return `<p class="d-verbs">${dl}\n      ${pick}${rebuild}\n      ${purge}</p>`;
  // la base : « Mettre à jour » est dans la tête du panneau (stateHeadHtml), seule en vue et primaire (règle 13 : un seul primaire par écran) ; ici le reste sous « Plus », replié. Quand un cycle manuel manque, la prise du fichier, qui passe avant
  // tout, reste en vue et devient le primaire
  return `<div class="d-verbs" data-verbs-row>${miss ? pick + pickWhy : ''}
    ${fold({
      cls: 'd-moreverbs',
      attrs: { 'data-verbs-more': true },
      key: 'moreverbs',
      open: S.verbsOpen,
      title: tt(TX.upd.more),
      body: `<div class="d-verbs">${dl}${miss ? '' : pick}${rebuild}${purge}</div>${miss ? '' : pickWhy}`
    })}</div>`;
}
/** Ce qu'il y a dans la ligne d'une zone dans la liste dépliée de la phrase d'état : son nom (un bouton qui ouvre sa fiche), son état et ce qu'elle propose. */
export function zoneRowInner(z) {
  return `<span class="d-opt"><button type="button" class="d-link d-zname" data-act="open-country" data-zone="${esc(z)}" data-hz="${esc(z)}">${esc(M.zoneName(S.d.zones, z, li()))}</button></span>${zoneStateHtml(z)}${zoneActionHtml(z)}`;
}
/** Pourquoi l'état de la base n'est pas dit : le lanceur manque, ou il ne connaît pas base/status (rien ne peut être tenté) ; '' sinon (une lecture est possible : voir statusPhase). */
function stateWhy() {
  return !S.ctx.launcher ? tt(TX.greyReason['no-launcher']) : !statusKnown() ? tt(TX.greyReason['unknown-verb']) : '';
}
/** Où en est la lecture de l'état de la base quand AUCUN état n'est montré : 'blocked' (pas de lanceur, ou il ne connaît pas base/status : rien ne peut être tenté, stateWhy le dit), 'busy' (une opération tourne, une lecture en cours ou non : le lanceur ne lit pas l'état pendant ce temps, il est DIFFÉRÉ, pas inconnu ; la tête reste celle de tous les jours, sa phrase dit que l'état sera lu à la fin de l'opération en cours, nommée quand l'écran sait la nommer ; ses boutons sont gris pour leur raison), 'failed' (la lecture a échoué deux fois ou n'est pas revenue
 *  dans le délai : stateFailed et la cause du cadre), 'loading' (elle tourne, ou va partir : « Lecture de l'état de la base… », ni bouton ni « état non lu ») ; '' quand un état est montré. */
export function statusPhase() {
  if (S.status) return '';
  return !S.ctx.launcher || !statusKnown() ? 'blocked' : S.statusGaveUp || S.statusLate ? 'failed' : busyNow() ? 'busy' :
    'loading';
}
/** La phrase d'une lecture de l'état qui a échoué ou n'est pas revenue : la nôtre, puis la cause dite par le cadre (ctx.launcher.state : « ne répond pas » seulement de l'injoignable, le lanceur occupé nomme son travail ; rien pour 'ok' ni 'norepo'). */
const failedText = () => `${tt(TX.stateFailed)}${S.statusState?.text ? ` ${S.statusState.text}` : ''}`;
/** Ce que l'état à lire ne change pas, sous la phrase du chargement : la carte de l'opération qui tient le poste et la marche (ou la fin) de la chaîne, jamais cachées par une lecture qui tarde (la fin de « Tout mettre à jour », son « Réessayer » : des faits de l'opération) ; '' sans rien de tel. */
function loadingBelow() {
  const below = chainBelowHtml();
  return below ? `<div class="d-all" data-update-all>${below}</div>` : '';
}
/** La tête du panneau de la base (lot 1 de l'écran Données) : la phrase d'état (le cycle en vigueur et sa date d'effet, puis les zones de la base : n à jour · n à reconstruire · n en échec · n attendent un fichier · n sans état, chaque nombre un bouton qui déplie ses zones sur place, juste dessous),
 *  puis LE bouton « Mettre à jour » (le même verbe `update`) avec sa portée (toute la couverture, ou « la sélection » quand elle est partielle), ce qu'il va faire, la raison s'il est gris ; « Tout est à jour. » sans bouton quand il n'y a rien à faire ; enfin la marche et la fin de l'opération de la base. */
/** Sous la phrase d'état, les pays qui ne sont pas à jour, NOMMÉS, une ligne par sorte (à reconstruire, en échec, attendent un fichier, attendent la coche, sans état lu) avec la raison quand tous la partagent (SOG-0260 : huit pays
 *  ambre au milieu de soixante-seize verts ne disaient rien) ; six noms au plus, « et n autres » ensuite. '' quand tout est à jour. */
function stateNamesHtml(groups) {
  if (!groups) return '';
  const lines = ['rebuild', 'failed', 'waiting', 'ead', 'personal', 'unknown'].filter(k => groups[k].length).map(k => {
    const ids = groups[k],
      names = ids.slice(0, 6).map(nameOf).join(', '),
      more = ids.length > 6 ? ` ${tt(TX.sn.more, { n: ids.length - 6 })}` : '',
      // SOG-0773 (d, l'ergonome) : la raison de la ligne n'y est que si elle est COMMUNE à tous les pays nommés ; « inputs-changed » en porte trois : première lecture seule, fichier modifié seul, les deux ensemble (une raison chacune) ; mêlées : aucune raison sur la ligne, chaque fiche dit la sienne
      kindOf = id => {
        const r0 = S.status?.zones?.[id]?.reasons?.[0],
          first = r0?.code === 'inputs-changed' && r0.firstRead?.length > 0;
        return first ? r0.modified > 0 ? 'inputs-changed+first-read' : 'inputs-first-read' : r0?.code || '';
      },
      kinds = new Set(ids.map(kindOf)),
      code = kinds.size === 1 ? [...kinds][0] : '',
      key = `r_${code}`,
      // un cycle dépassé (la source du poste porte un cycle plus ancien que celui en vigueur) : la zone attend un fichier à déposer, et la ligne d'état le dit avec les mots de la ligne de sa source (un état, un endroit : plus de ligne orange)
      why = (k === 'rebuild' || k === 'failed') && code && M.own(TX.sn, key) ? ` — ${tt(TX.sn[key])}` : (k === 'waiting' || k === 'rebuild') &&
      code === 'source-old' ?
      ` — ${tt(TX.state['stale-cycle'])}` : '';
    return `<span data-state-names="${k}"><b>${esc(tt(TX.sn[k], { g: tt(TX.d4.foldSources) }))}</b> : ${esc(names)}${esc(more)}${esc(why)}</span>`;
  });
  // SOG-0834 (l'ergonome, 6 déc.) : UN seul lien « Aller à la coche » en tête, toujours à la même place : sur sa propre ligne sous le paragraphe des noms (il ne change pas son interligne), dans les deux états du bouton et aux deux largeurs
  return lines.length ? `<p class="f-muted d-names" data-state-names-box>${lines.join(' · ')}</p>${groups.personal.length ? `<p class="f-muted" data-names-go><button type="button" class="d-link" data-act="zone-certify">${esc(tt(TX.toCertify))}</button></p>` : ''}` : '';
}

/** La ligne sous la phrase d'état quand l'état montré est le dernier connu (SOG-0511) : « Lecture de l'état des zones… » tant que la lecture du lanceur tourne (role=status), puis, si elle n'a pas abouti, la ligne d'état non lu ; '' sinon. */
function statusLineHtml(groups) {
  if (S.statusGaveUp || S
    .statusLate
  ) { // la relance a échoué aussi, ou la lecture n'est pas revenue : « Réessayer » relit l'état seul ; sans état montré, la phrase d'état dit déjà l'échec et sa cause : le bouton seul
    const retry = `<button type="button" data-act="status-retry"${S.statusP && !S.statusLate ? ' disabled' : ''}>${esc(tt(TX.upd.retry))}</button>`;
    return groups ? `<p class="f-muted" data-status-unread>${esc(failedText())} ${retry}</p>` : `<p class="d-verbs" data-status-unread>${retry}</p>`;
  }
  if (!S.statusOld || !groups) return '';
  return S.statusP || S.statusRetry ? `<p class="f-muted" role="status" data-status-reading>${esc(tt(TX.stateReading))}</p>` : `<p class="f-muted" data-status-unread>${esc(failedText())}</p>`;
}

/** La tête quand il n'y a aucune base (AeroDB.baseAbsent) : sa phrase ; son geste ouvre ici le choix du pays, dont la fiche porte les gestes. Après la première construction de la page : « Base
 *  construite. » et « Préparer un vol » (Pilote › Carburant, chargé neuf : la base y est lue, sans avoir à le dire). '' : la tête ordinaire. */
let sawAbsent = false; // la page a vu le poste sans base : la construction qui suit est la première
function absentHeadHtml() {
  const a = S.d.absent;
  if (a) sawAbsent = true;
  const built = sawAbsent && Object.entries(S.status?.zones || {}).some(([z, v]) => z !== 'nat' && (v?.state === 'up-to-date' || v
    ?.state === 'stale'));
  // de la demande à « Base construite. » la tête le dit, sans trou : le travail en cours, puis la relecture de l'état (S.settling)
  if (sawAbsent && !built && (S.settling || S.zop || S.chain || S.run?.set === 'base' && S.run.verb !== 'purge'))
    return `<div class="d-statehead" data-state-head data-no-base="building"><p class="d-cap" data-state-sentence role="status">${esc(busyName() ? tt(TX.baseBuildingNamed, { op: busyName() }) : tt(TX.baseBuilding))}</p>${opAreaHtml('base', 'head')}</div>`;
  if (!built && (!a || S.d.cov.ids.some(z => z !== 'nat'))) return '';
  const list = (S.d.zones || []).filter(z => z.id !== 'nat').map(z => [z.id, nameOf(z.id)]).sort((x, y) => x[1].localeCompare(y[1]));
  const how = a?.action?.newTab && `<a class="f-btn primary" data-how-install href="${esc(tt(a.action.href))}" target="_blank" rel="noopener">${esc(tt(a.action.label))}</a>`; // en ligne : la notice, pas la construction
  const pick = how || S.baseAsk ? how || `<label>${esc(tt(TX.addZone))} <select data-pick-base><option value="">${esc(tt(TX.addZonePick))}</option>${list.map(([id, n]) => `<option value="${esc(id)}">${esc(n)}</option>`).join('')}</select></label>` :
    a?.action ? `<button type="button" class="primary" data-act="build-base">${esc(tt(a.action.label))}</button>` : '';
  // UNE vérité : sans le fichier à la main d'une source, la tête le dit (jamais « Base construite. » au-dessus d'une ligne « sans points ni voies »)
  const lackingIds = built ? [...new Set(Object.entries(S.status?.zones || {}).filter(([z, v]) => z !== 'nat' && v?.state === 'stale' && v
      .reasons?.[0]?.code === 'source-missing' && !M.isEadSource(v.reasons[0].source) && !M.isPackageSource(v.reasons[0].source)).map((
      [, v]) => v.reasons[0].source))] : [],
    lacking = lackingIds.map(srcShort),
    lackingN = lackingIds.reduce((n, s) => n + handFileCount(s),
      0); // le MÊME nombre que la fiche (encadré, bloc « fichiers à prendre »), le singulier suit
  const gesture = built ? `<a class="f-btn primary" data-base-plan href="?app=pilot#fuel">${esc(tt(TX.basePlan))}</a>` : a.action ? pick : '';
  return `<div class="d-statehead" data-state-head data-no-base="${built ? 'built' : 'absent'}"><p class="d-cap" data-state-sentence>${esc(built ? lacking.length ? tt(lackingN > 1 ? TX.baseBuiltNoFiles : TX.baseBuiltNoFile, { s: lacking.join(', ') }) : tt(TX.baseBuilt) : tt(a.text))}</p>
    ${gesture ? `<p class="d-verbs">${gesture}</p>` : ''}${opAreaHtml('base', 'head')}</div>`;
}

/** Sans lanceur (l'app de pilote qui lit la base publiée) : ce que savent les lignes des sources, avec le MÊME compte qu'elles — { n, html } : « Base publiée : n sources au cycle dépassé. Elle se met à jour sur le poste qui a le lanceur. » (le nombre ouvre le pli des sources),
 *  ou « Base publiée : à jour. » quand aucune ne l'est ; null sans lignes (catalogue absent : la phrase « état non connu »). */
function publishedLine() {
  const g = S.groups?.find(x => x.id === 'base');
  if (!g) return null;
  const n = [...g.rows, ...g.more].filter(r => r.kind !== 'vfr' && r.state === 'stale-cycle').length;
  if (!n) return {
    n,
    html: esc(tt(TX.d4.pubFresh))
  };
  const link = `<button type="button" class="d-link" data-act="open-fold" data-fold="sources">${n}</button>`;
  return {
    n,
    html: esc(tt(TX.d4.pubLate[n === 1 ? 0 : 1], {
      n: '\u0001'
    })).replace('\u0001', link)
  };
}

function stateHeadHtml() {
  const absent = absentHeadHtml();
  if (absent) return absent;
  const groups = balance().groups,
    z = n => count('zone', n),
    bal = (k, n) => tt(TX.bal[k][n === 1 ? 0 : 1], {
      n: z(n)
    });
  const pubLine = !groups && !S.ctx.launcher ? publishedLine() : null, // sans lanceur : la base publiée, dite comme les lignes des sources
    parts = groups ? ZONE_KEYS.filter(k => groups[k].length) : [],
    phase = statusPhase(),
    tail = !groups ? phase === 'busy' ? esc(tt(TX.stateDeferred)) : phase === 'loading' ? `<span data-state-loading role="status">${esc(tt(TX.stateLoading))}</span>` :
    phase === 'failed' ? esc(failedText()) : pubLine ? pubLine.html : esc(tt(TX.stateUnknown, {
      r: stateWhy()
    })) : parts.length ? `${esc(tt(TX.stateBase))} ${parts.map((k, i) => `<span class="d-pi">${i ? '<span class="d-sep" aria-hidden="true">· </span>' : ''}<button type="button" data-act="zone-filter" data-filter="${k}" aria-expanded="${S.zoneFilter === k}">${esc(bal(k, groups[k].length))}</button></span>`).join(' ')}` : esc(tt(TX.stateEmpty)),
    open = groups && S.zoneFilter && groups[S.zoneFilter]?.length ? S.zoneFilter : null;
  const list = open ? `<ul class="d-statezones" data-state-zones data-state-open="${open}">${groups[open].map(id => `<li class="d-zrow" data-zone-row="${esc(id)}">${zoneRowInner(id)}</li>`).join('')}</ul>` : '';
  const sc = updateScope(),
    gate = updateGate(),
    miss = missingList().length > 0, // un cycle manuel manque : la prise du fichier est le primaire, pas « Mettre à jour »
    all = chainButton(); // « Tout mettre à jour (n) » : la base ET les autres jeux, la chaîne (chain.js)
  // « Tout est à jour. » seulement quand rien n'est à reconstruire, en échec, attendu de l'utilisateur ou sans état dans la portée, et que la chaîne n'a aucun jeu à lancer ; sinon, sans zone que le bouton traite, ce que les zones attendent : jamais deux phrases qui se contredisent
  // (la condition est celle de zonesLeft, chain.js) ; une publication due (dépôt là, base publiée en retard, quelque chose à envoyer) est un geste qui reste : le bouton la compte (n) et la carte « Publier la base » la dit, jamais « Tout est à jour. » (la ligne orange du cycle ne s'écrit que si son conseil est vrai : attnOf)
  const {
    lone,
    none,
    reason,
    tickOnly
  } = headReason(sc, all),
    action = none ? tickOnly ? `<p class="d-verbs" data-update-row>${chainButton(true).html}</p>` : lone ? `<p class="f-muted" data-hand-alone>${esc(tt(TX.handAlone[lone === 1 ? 0 : 1], { z: z(lone) }))}</p>` : `<p class="f-ok" data-all-fresh>${esc(tt(TX.allFresh))}</p>` :
    `<p class="d-verbs" data-update-row>${all.html}</p>`,
    why = tickOnly ? `<p class="f-muted" data-update-reason="waits-tick">${esc(bal('personal', lone))}.</p>` : !none && reason ? `<p class="f-muted" data-update-reason="${esc(all.gate.reason)}">${all.gate.reason === 'busy' ? greyBusyHtml('chain', true) : greyReasonHtml(all.gate.reason, 'chain')}</p>` :
    ''; // sous le bouton et sa phrase, dans l'ordre du clavier comme dans celui de l'écran
  const left = sc.counts ? sc.counts.waiting.filter(id => !sc.todo.includes(id)) :
  [], // les zones qui attendent un fichier et que le bouton ne traite pas : à la main de l'utilisateur
    leftTick = sc.counts ? sc.counts.personal.filter(id => !sc.todo.includes(id)) : [], // celles qui attendent la coche d'usage personnel
    // « Pas dans cette mise à jour » (l'ergonome, 16 déc. 2026) : seulement ce que la ligne des NOMS ne dit pas — ses six premiers noms disent déjà ces zones (et, pour un fichier, où le prendre) ; le reste, une zone au-delà du sixième, reste dit ici
    named = (ids, k) => !!groups && ids.every(id => (groups[k] || []).slice(0, 6).includes(id)),
    notWaiting = left.length && !named(left, 'waiting') ? left.length : 0,
    notTick = leftTick.length && !named(leftTick, 'personal') ? leftTick.length : 0,
    notes = sc.counts && !tickOnly && (notWaiting || notTick) ? [tt(TX.upd
      .waitNote, { // SOG-0772 : les pays lus avec l'EAD ne sont plus un groupe « pas dans cette mise à jour » : le plan de l'EAD (ligne au-dessus) dit ce qui est lu ou non
        z: [notWaiting ? bal('waiting', notWaiting) : '', notTick ? bal('personal', notTick) : ''].filter(Boolean).join(' · ')
      })] : [];
  // le même verbe pour la base seule (SOG-0071) : un lien discret sous la phrase, jamais un second bouton primaire
  const baseOnly = !none && !all.only && sc.known && sc.n > 0 ? `<p class="d-baseonly" data-base-only><button type="button" class="d-link" data-verb="update"${gate.disabled ? ' disabled' : ''}>${esc(tt(TX.d4.baseOnly, { n: sc.n }))}</button></p>` : '';
  // la forme de la maquette validée (lot D2) : le titre du cycle et sa barre d'avancement, la légende en une ligne (la phrase d'état, ses nombres restent des boutons), puis le bouton avec, à côté, ce qu'il fait
  const what = [all.what ? `<p class="f-muted" data-update-plan>${esc(all.what)}</p>` : '', eadPlanHtml(sc.plan?.ead || []), notes.length ? `<p class="f-muted" data-update-notes>${esc(notes.join(' '))}</p>` : '', baseOnly].join('');
  // le chargement : la lecture de l'état tourne et rien n'est encore montré : la phrase seule, SANS bouton « Mettre à jour » (ni sa raison grise, ni la chaîne)
  if (phase === 'loading') return chap('head', `<div class="d-statehead" data-state-head data-state-phase="loading">${cycleBarHtml()}<p class="d-cap" data-state-sentence>${tail}</p>${loadingBelow()}${opAreaHtml('base', 'head')}</div>`);
  // sans lanceur, rien ne peut être tenté d'ici : ni « Tout mettre à jour », ni sa raison grise (l'en-tête dit « Sans lanceur : lecture seulement »)
  const verbs = S.ctx.launcher ? chap('head-update-local', `<div class="d-all" data-update-all><div class="d-go">${action}${what ? `<div class="d-what">${what}</div>` : ''}${why}</div>${chainBelowHtml()}</div>`) : '';
  return chap('head', `<div class="d-statehead" data-state-head>${cycleBarHtml()}<p class="${pubLine?.n ? 'd-cap f-warn' : 'd-cap'}" data-state-sentence${pubLine ? ` data-state-late="${pubLine.n}"` : ''}>${tail}</p>${list}${stateNamesHtml(groups)}${statusLineHtml(groups)}
    ${verbs}
    ${opAreaHtml('base', 'head')}</div>`);
}
/** Le choix d'éléments d'un panneau : les zones de la couverture à cocher puis les sources sous licence personnelle qu'elles proposent (base), les États à cocher (procédures), le cycle en
 *  vigueur (points VFR), le champ des types OACI (appareils). */
function choiceHtml(set, busy) {
  if (set === 'base') return `<div class="d-choice">${packsHtml()}</div>`;
  if (set === 'proc') {
    const list = procList();
    return list.length ? `<div class="d-opts" data-items>${list.map(i => optHtml('data-item', i.id, i.name, S.picked.has(i.id), busy, heldLine(i.id))).join('')}</div>` :
      `<p class="f-muted" data-no-items>${esc(tt(TX.noStates))}</p>`;
  }
  if (set === 'vfr') return S.cycleId ? `<p data-item-cycle><b>${esc(tt(TX.cycle, { c: S.cycleId }))}</b></p>` : '';
  return `<div class="d-codes"><label>${esc(tt(TX.codesLabel))}<input type="text" data-f="codes" value="${esc(S.codes)}" autocomplete="off" autocapitalize="characters" spellcheck="false"${busy ? ' disabled' : ''}></label>
    <p class="f-muted">${esc(tt(TX.codesHint))}</p>
    ${S.codesBad.length ? `<p class="f-warn" data-codes-error>${esc(tt(TX.codesBad, { c: S.codesBad.join(', ') }))}</p>` : ''}</div>`;
}
/** Ce qui est propre à l'habillage du panneau de chaque jeu : l'attribut qui le repère (la base garde `data-build`, les autres `data-set-panel`), son titre, celui de ses éléments (la base garde ses textes
 *  d'origine : TX.buildTitle, TX.buildZones) et la ligne d'aide sous ses boutons ([attribut, texte], ou une fonction qui rend [attribut, texte écrit] ou null). */
const PANEL_UI = {
  base: {
    attr: 'data-build',
    title: TX.buildTitle,
    items: TX.buildZones
  },
  proc: {
    title: TX.setTitle.proc,
    items: TX.setItems.proc,
    // la note EAD : seulement quand un État coché est lu par EAD Basic, et elle le nomme ; rien pour la France et les États-Unis (rapport de l'utilisateur du 08/12 :
    // « annoncé téléchargé via l'EAD, alors que ça devrait être pris dans l'eaip »)
    hint: () => {
      const names = M.eadPicked(S.d?.byState, selection('proc').ids, li());
      return names.length ? ['data-ead-note', tt(TX.eadNote, {
        s: names.join(', ')
      })] : null;
    }
  },
  vfr: {
    title: TX.setTitle.vfr,
    items: TX.setItems.vfr
  },
  aircraft: {
    title: TX.setTitle.aircraft,
    items: TX.setItems.aircraft,
    hint: ['data-hint', TX.aircraftHint]
  }
};
/** La ligne d'aide sous les boutons d'un panneau : [attribut, texte] ; une fonction rend [attribut, texte écrit] ou null (pas de ligne). */
function hintHtml(hint) {
  const h = typeof hint === 'function' ? hint() : hint ? [hint[0], tt(hint[1])] : null;
  return h ? `<p class="f-muted" ${h[0]}>${esc(h[1])}</p>` : '';
}
/** Le jeu (ou « sheets ») d'un panneau dessiné : celui de `data-set-panel`, sinon la base (son panneau porte `data-build`). */
export const panelId = box => box.dataset.setPanel || 'base';
/** L'intérieur du panneau d'un jeu, base comprise, ou des fiches publiées : le titre, le choix (avec la carte des zones pour les jeux qui en ont une), les boutons et leur raison (une seule), la ligne d'aide,
 *  la marche ou la fin. */
function setInner(panel) {
  if (panel === 'sheets') {
    const gate = gateOf(M.SHEETS.set, undefined, [M.SHEETS.verb]),
      why = greyOnce(gate.reason, 'sheets') ? greyReasonHtml(gate.reason, 'panel:sheets') : '';
    return `<h2>${esc(tt(TX.setTitle.sheets))}</h2>
      <p class="d-verbs"><button type="button" class="primary" data-verb="publish-sheets"${gate.verbs[M.SHEETS.verb].disabled ? ' disabled' : ''}>${esc(tt(TX.publish))}</button></p>
      ${why ? `<p class="f-muted" data-reason="${gate.reason}">${why}</p>` : ''}
      ${opAreaHtml('sheets')}`;
  }
  const upd = panel === 'base' || chapterShown(pageLevel(),
      'sets-update'
    ), // les verbes, le choix et les raisons d'un jeu (procédures, points VFR, aéronefs) sont du niveau 3 ; sa ligne « Cartes du poste » et son état, du 2 ; la base a ses propres chapitres (la tête)
    spec = M.SETS[panel],
    ui = PANEL_UI[panel],
    sel = selection(panel),
    gate = gateOf(panel, spec.free ? undefined : sel.ids.length),
    why = upd && greyOnce(gate.reason, panel) ? greyReasonHtml(gate.reason, `panel:${panel}`) : '',
    pk = panel === M.PICKUP.set ? gateOf(panel, sel.ids.length, [M.PICKUP.verb]).verbs[M.PICKUP.verb] :
    null; // « Prendre le fichier téléchargé » : le verbe base/pickup, grisé pour sa propre raison
  return `<h2${panel === 'base' ? ' class="f-sr"' : ''}>${esc(tt(ui.title))}</h2>
    ${panel === 'base' ? stateHeadHtml() : upd ? `<h3>${esc(tt(ui.items))}</h3>` : ''}
    ${panel === 'base' ? missingHtml() + countriesHtml() : !upd ? '' : spec.map ? `<div class="d-mapgrid">${zoneMapHtml(panel)}${choiceHtml(panel, frozen())}</div>` : choiceHtml(panel, frozen())}
    ${panel === 'proc' ? chartsLineHtml() + siaPackageHtml() + cacheLineHtml() : ''}
    ${panel === 'base' ? vatsimLineHtml() : ''}
    ${panel === 'vfr' && upd ? fetchPassHtml() : ''}
    ${upd ? verbsHtml(gate, panel, pk) : ''}
    ${upd && why ? `<p class="f-muted" data-reason="${gate.reason}">${why}</p>` : ''}
    ${upd ? hintHtml(ui.hint) : ''}
    ${panel === 'base' || !upd ? '' : opAreaHtml(panel)}${panel === 'vfr' && upd ? oldViewerHtml() : ''}`;
}
/** SOG-0951 (les mots de l'ergonome, 18 déc. 2026) : la dernière passe de téléchargement des VAC s'est arrêtée en route — « téléchargement arrêté : 7 sur 12 cartes » (par le geste du pilote) ou « interrompu » (sans lui) — et la ligne
 *  grise qui dit le geste pour reprendre : le bouton de téléchargement, sous son nom ; il saute les cartes déjà rangées. Jamais pendant un travail ; neutre, grise, sans mot qui dise qu'il manque des cartes. */
function fetchPassHtml() {
  const p = S.ctx.launcher && S.run?.phase !== 'running' ? launcherSetState('vfr')?.fetchPass : null;
  return p ? `<p class="f-muted" data-fetch-pass="${p.kind}">${esc(tt(TX.vfrPass[p.kind], {
    d: p.have.toLocaleString(lang()),
    n: p.of.toLocaleString(lang())
  }))}</p>
    <p class="f-muted" data-fetch-pass-hint>${esc(tt(TX.vfrPass.hint, {
      b: tt(TX.download)
    }))}</p>` : '';
}
/** La ligne provisoire vers l'ancienne visionneuse VFR, pour comparer : sur le poste du lanceur, quand il dit la date de la compilation qu'elle
 *  charge. Elle part avec tools/report-vfr/affichage-vfr.html. */
function oldViewerHtml() {
  const at = S.ctx.launcher ? launcherSetState('vfr')?.viewer : null;
  return at ? `<p data-old-viewer><a class="d-old" href="${esc(new URL('../../tools/report-vfr/affichage-vfr.html', import.meta.url).href)}" target="_blank" rel="noopener">${esc(tt(TX.d4.oldViewer, {
    date: dateWords(at)
  }))}</a></p>` : '';
}
/** La carte de la coche « Je certifie utiliser les données pour mon usage personnel » (SOG-0834) : les sources sous licence personnelle que les pays cochés proposent, UNE seule case dans toute la page, jamais repliée ; elle est au pied de la base, juste au-dessus de « Pays définis ». Sans source personnelle à proposer
 *  la carte est là, cachée (`hidden`) : elle se remplit au redessin d'un panneau quand un pays qui en porte est coché. */
function personalInner(busy) {
  // l'adresse #data?personal=1 (S.personalShown) : sans pays coché qui en porte, la carte propose celles du catalogue : le pilote arrive d'une phrase « usage personnel non coché » (procédures, Royaume-Uni, besoin du vol), il n'a rien coché ici
  const all = personalListed(),
    // SOG-0883 : déjà certifié, une source ajoutée depuis est redemandée SEULE, avec son nom ; les sources déjà certifiées ne sont jamais redemandées ni listées
    more = S.certified ? M.uncoveredSources(all, S.certSources) : [],
    pers = more.length ? more : all,
    names = nameList(more.map(p => personalName(p.id))),
    done = more.length ? all.filter(p => !more.includes(p)) : [], // déjà certifiées : discrètes, sous la liste
    checked = S.certified && !more.length;
  return pers.length ? `<h3>${esc(tt(TX.personalTitle))}</h3><div data-personal-box${more.length ? ' data-personal-more' : ''}>
      <label class="d-opt"><input type="checkbox" data-certify${checked ? ' checked' : ''}${busy ? ' disabled' : ''}><span><b>${esc(tt(more.length ? TX.certifyMore : TX.certify, {
    noms: names
  }))}</b></span></label>
      ${more.length ? `<p class="f-warn" data-personal-added>${esc(tt(more.length > 1 ? TX.personalAddedMany : TX.personalAddedOne))}</p>` : ''}
      <p class="f-muted">${esc(tt(TX.certifyHint))} <a href="#sources" data-licences-link>${esc(tt(TX.licencesLink))}</a></p>
      ${S.tickLauncher ? '' : `<p class="f-muted" data-tick-station>${esc(tt(TX.tickOnStation))}</p>`}
      <ul class="d-pers-list" data-personal-list>${pers.map(p => `<li data-personal-row="${p.id}"><b>${esc(personalName(p.id))}</b> <span class="f-muted" data-personal-line>${esc(tt(TX.personalLine[p.kind]))}</span></li>`).join('')}</ul>
      ${done.length ? `<p class="f-muted" data-personal-done>${esc(tt(TX.personalDone, {
    noms: nameList(done.map(p => personalName(p.id)))
  }))}</p>` : ''}
      ${checked ? `<p class="f-ok" data-personal-kept>${esc(tt(TX.personalKept))}</p>` : ''}</div>` : '';
}

function personalCardHtml() {
  const inner = personalInner(frozen());
  const html = `<section class="f-card" data-personal-card${inner ? '' : ' hidden'}>${inner}</section>`;
  return S.personalShown ? html.replace('<section ', '<section data-chapter="certify" ') : chap('certify',
    html); // arrivé par l'adresse, le pilote voit la carte à tout niveau : c'est sa sortie
}
/** L'adresse `#data?personal=1` : la carte de la coche d'usage personnel est amenée dans la vue, avec le focus sur la case (qui reste NON cochée : c'est le pilote qui coche). Rend vrai quand c'est fait (la case est dessinée) ;
 *  rien n'est inventé : sans source personnelle sur ce poste la carte reste cachée et l'écran s'ouvre comme d'habitude (l'appelant abandonne après quinze secondes). */
export function personalReveal() {
  const f = S?.body?.querySelector('[data-personal-card]:not([hidden]) [data-certify]');
  if (!f) return false;
  f.scrollIntoView({
    block: 'center'
  });
  f.focus({
    preventScroll: true
  });
  return true;
}
/** La coche d'usage personnel est-elle offerte (la carte de la coche a de quoi demander) ? */
const tickOffered = () => chapterShown(pageLevel(), 'certify') && M.personalSources(buildZones().ticked).length >
  0; // sans le chapitre « Je certifie » (niveau 3), il n'y a rien à certifier : la ligne « Certifier » n'est pas dite
/** La carte « X-Plane (personnel, local) » (SOG-0521 (1)) : à part de la carte de la coche, car le dossier d'X-Plane se règle AVEC ou SANS elle (il donne `Output`, les journaux du pilote) ; cachée tant que le lanceur n'a pas répondu. */
function xplaneCardInner() {
  return xplaneRowHtml(frozen(), tickOffered());
}

function xplaneCardHtml() {
  const inner = xplaneCardInner();
  return chap('xplane-folder', `<section class="f-card" data-xplane-card${inner ? '' : ' hidden'}>${inner}</section>`);
}
/** « Ma couverture », au pied de la base : un pli (les paquets de pays) dans une carte à part, redessinée comme un panneau (data-mycov-box). */
function myCovInner() {
  return fold({
    cls: 'd-mycov',
    attrs: {
      'data-my-coverage': true
    },
    key: 'mycov',
    open: S.myCovOpen,
    head: `<h3>${esc(tt(TX.lc.myCovTitle))}</h3>`,
    body: choiceHtml('base', frozen())
  });
}

function myCovHtml() {
  return chap('packs', `<section class="f-card" data-mycov-box>${myCovInner()}</section>`);
}
/** Le panneau d'un jeu (base comprise, repérée par `data-build`) ou celui des fiches publiées (`data-set-panel`). */
function setPanelHtml(panel) {
  return `<section class="f-card" ${M.own(PANEL_UI, panel)?.attr || `data-set-panel="${panel}"`}>${setInner(panel)}</section>`;
}
/** Les panneaux d'un groupe : base (Télécharger · Construire · Purger de la base, « Publier » partagé, puis les points VFR), procédures, appareils (puis
 *  les fiches publiées) ; aucun pour la météo, publiée avec le site. */
export function panelsHtml(group) {
  if (group === 'base')
    return `<div class="d-page" data-page>${setPanelHtml('base') + publishHtml() + laterHtml() + personalCardHtml() + xplaneCardHtml() + myCovHtml()}</div>`; // la barre d'état, la carte, ce qui reste à faire et les groupes de pays (le panneau de la base), puis « Publier », les trois blocs repliés et « Ma couverture » : en large, la colonne de gauche d'une page à deux colonnes (la fiche d'un pays est à droite, collante)
  if (group === 'proc') return setPanelHtml('proc');
  if (group === 'vfr') return chap('sets-update', setPanelHtml('vfr'));
  if (group === 'aircraft') return chap('sets-update', setPanelHtml('aircraft')) + chap('aircraft-corrections', correctionsHtml()) + chap(
    'aircraft-publish', setPanelHtml('sheets'));
  return '';
}
/** Redessine un panneau seul ; ce qui avait le focus (case, champ, bouton) le garde, avec sa sélection de texte. */
function redrawPanel(box) {
  const a = box.contains(document.activeElement) ? document.activeElement : null,
    q = (attr, v) => `[${attr}="${CSS.escape(v)}"]`,
    sel = a ? a.dataset.act === 'sheet-close' ? `[data-sheet] ${a.classList.contains('d-x') ? '.d-x' : '.d-back'}[data-act="sheet-close"]` : a.dataset.act === 'grp-toggle' ? q('data-gid', a
      .dataset.gid) + '[data-act="grp-toggle"]' : a.dataset.act === 'open-country' && a.closest('[data-cw-groups]') ? '[data-cw-groups] ' +
    q('data-zone', a.dataset.zone) + '[data-act="open-country"]' :
    a.dataset.act === 'row-toggle' ? '[data-cw-groups] ' + q('data-zone', a.dataset.zone) + '[data-act="row-toggle"]' : a.dataset.act ===
    'packs-open' ? '[data-act="packs-open"]' :
    a.dataset.act === 'world-toggle' ? '[data-act="world-toggle"]' :
    a.dataset.certify !== undefined ? '[data-certify]' : a.dataset.xplanePath !== undefined ? '[data-xplane-path]' : /^xplane-(save|clear)$/
    .test(a.dataset.act || '') ? `[data-xplane] [data-act="${a.dataset.act}"]` : a.dataset
    .item ? q('data-item', a.dataset.item) : a.dataset.f ? q('data-f', a.dataset.f) : a.dataset.verb ? q('data-verb', a.dataset.verb) : '' :
    '',
    from = a?.selectionStart ?? null,
    to = a?.selectionEnd ?? null;
  const inner = [...box.querySelectorAll('[data-sheet]')].map(e => [e
    .scrollTop
  ]); // la fiche d'un pays défile en elle-même : elle garde sa place à chaque redessin
  const myCov = box.querySelector('details.d-mycov');
  if (myCov) S.myCovOpen = myCov
    .open; // le pli « Ma couverture » ouvert à l'instant garde son état même si l'événement toggle n'est pas encore passé
  keepScroll(S.body, () => {
    if (box.matches('[data-personal-card]')) { // SOG-0834 : la carte de la coche : cachée sans source personnelle à proposer
      const inner = personalInner(frozen());
      box.hidden = !inner;
      box.innerHTML = inner;
    } else if (box.matches(
        '[data-xplane-card]')) { // SOG-0521 (1) : la carte du dossier d'X-Plane : cachée tant que le lanceur n'a pas répondu
      const inner = xplaneCardInner();
      box.hidden = !inner;
      box.innerHTML = inner;
    } else if (box.matches('[data-engine-box]')) box.innerHTML =
      engineHtml(); // le pli « Moteur de route » (engine.js) : sa réponse arrive après le premier dessin de l'écran, sa prise change son état
    else box.innerHTML = box.matches('[data-mycov-box]') ? myCovInner() : setInner(
      panelId(box));
    box.querySelectorAll('[data-sheet]').forEach((e, i) => {
      if (inner[i]) e.scrollTop = inner[i][0];
    });
    syncPackSwitches(box);
    attachMaps(box); // la carte MapLibre survit au redessin : son hôte reprend la place de l'emplacement
    xplaneFill(box); // le champ du dossier d'X-Plane : ce qui est tapé, sinon le chemin enregistré (valeur du champ seulement)
    const el = sel && box.querySelector(sel);
    if (el && !el.disabled) {
      el.focus({
        preventScroll: true
      });
      if (from !== null && el.setSelectionRange) el.setSelectionRange(from, to);
    }
  });
}
/** Redessine les panneaux (une marche s'y met à jour chaque seconde) ; la case ou le bouton qui avait le focus le garde. */
export function renderBuild() {
  renderPublish(); // le bouton « Publier » suit la construction (et l'inverse) : un seul point de redessin pour tous les panneaux
  if (!S?.body || !S.d) return;
  for (const box of S.body.querySelectorAll(
      '[data-build], [data-set-panel], [data-mycov-box], [data-personal-card], [data-xplane-card], [data-engine-box]'))
    redrawPanel(box);
  refreshFoldStates
    (); // la ligne repliée de chaque jeu suit son travail (« en cours » pendant qu'il tourne, SOG-0929 e), sans attendre un dessin complet de l'écran
  watchHatch(); // la carte des pays peut être neuve : ses hachures reprennent leur pas en pixels (SOG-0842)
  rectRedraw(); // la carte est neuve : la boîte du rectangle en cours et son nombre sont redessinés, la souris immobile
  if (S.personalReveal && (Date.now() > S.personalReveal || personalReveal())) S.personalReveal =
    0; // l'adresse #data?personal=1 : la carte de la coche, amenée dans la vue une fois dessinée
  if (S.xpReveal && (Date.now() > S.xpReveal || xplaneReveal())) S.xpReveal =
    0; // l'adresse #data?xplane=1 : le champ du dossier d'X-Plane, amené dans la vue une fois dessiné (SOG-0521 (1))
  renderLater(); // cycle suivant, quand ça change, vu pas encore lu : lus dans la liste du cycle, qui vient peut-être d'arriver
  readsIdle(); // l'écran est libre : ce qui était « à relire » (la liste du cycle, la fiche ouverte) se relit
  siaPackageIdle(); // la ligne du paquet eAIP du SIA, demandée pendant un travail, se lit maintenant
}
/** Ouvre un pli de l'écran par son identifiant (le nombre « n sources au cycle dépassé » de la tête sans lanceur ouvre « Sources de données »). */
export function openFold(id) {
  S.manual[id] = true;
  const g = S.body?.querySelector(`details.f-group[data-group="${CSS.escape(id)}"]`);
  if (g) {
    g.open = true;
    g.scrollIntoView?.({
      block: 'nearest'
    });
  }
}
/** Ouvre le groupe d'un panneau (une marche ou un résultat s'y montre) sans attendre un toucher. */
export function openGroup(set, verb) {
  const id = set === 'vfr' ? 'vfr' : M.groupOf(set, verb); // les points VFR ont leur pli
  S.manual[id] = true;
  const g = S.body?.querySelector(`details.f-group[data-group="${CSS.escape(id)}"]`);
  if (g) g.open = true;
}
/** Amène aux États des procédures (le pli « Procédures », ouvert) et donne le focus à la première case à cocher ; le lien « Cochez au moins un État » d'un geste grisé y mène. Rien si le pli n'est pas dessiné. */
export function focusStates() {
  openGroup('proc', 'fetch');
  const grp = S.body?.querySelector('details.f-group[data-group="proc"]');
  if (!grp) return;
  grp.scrollIntoView({
    block: 'start'
  });
  grp.querySelector('input[data-item]')?.focus({
    preventScroll: true
  });
}
/** Le motif d'un échec de prise : sa phrase pour les codes connus (rien d'utile dans le zip, zip illisible, chemin refusé), « zip de plus de 500 Mo » pour le
 *  message de taille du lanceur, sinon le texte tel que le lanceur le donne. */
function pickupWhy(error) {
  const big = /^zip over (\d+) MB$/.exec(String(error ?? ''));
  return big ? tt(TX.pickupTooLarge, {
    n: big[1]
  }) : M.own(TX.pickupError, error) ? tt(M.own(TX.pickupError, error)) : String(error ?? '');
}
/** Les phrases de ce que la prise n'a pas pu faire : un fichier au nom attendu introuvable dans Téléchargements (le motif est dit), un échec avec son motif. */
export function pickupProblems(out) {
  const who = x => ({
    z: itemName('base', x.zone),
    s: shortSource(x.source) // le nom court : « SIA France », jamais « SIA France (XML SIA + AIXM 4.5) » dans une parenthèse (SOG-0197)
  });
  return [...(out.unread || []).map(x => tt(TX.pickupUnread, { // présents, jamais lus : la case « personnel » ne déclare pas la source
    z: itemName('base', x.zone),
    n: x.sets.length,
    s: x.source.toUpperCase()
  })), ...(out.skipped || []).map(x => tt(M.own(TX.pickupSkipped, x.why), { // les exports openAIP non lus : dits, jamais pris
    z: itemName('base', x.zone),
    s: shortSource(M.OPENAIP),
    name: x.name
  })), ...(out.blocked || []).map(t => tt(TX
    .pickupRename, { // un zip dont le nom sort de la règle du lanceur n'est pas pris : à renommer
      ...who(t),
      zip: t.zip
    })), ...out.missing.map(m => tt(TX.pickupMissing, {
    ...who(m),
    e: m.expected
  })), ...out.failed.map(f => M.REPLAN_ERRORS.includes(f.error) ? tt(TX[f.error === 'changed' ? 'pickupChanged' :
    'pickupNotShown'
  ], { // le zip pris ne serait pas celui que le plan a montré (changé, ou absent du plan) : rien n'a été pris pour cette source
    ...who(f),
    zip: f.zip || '?'
  }) : tt(TX.pickupFailedLine, {
    ...who(f),
    r: pickupWhy(f.error)
  }))];
}
/** Le nom court d'une source (celui du catalogue sans sa parenthèse) : « LFV », pas « LFV (eAIP de Suède) ». */
const shortSource = id => sourceName(id).replace(/\s*\(.*\)\s*$/, '');
/** La question du plan de la prise (SOG-0197) : une introduction et trois groupes titrés, une ligne par fichier — « Sera pris (n) » (pays · fichier · taille), « Ignoré (n) » (pays · fichier : la raison), « À corriger (n) » (pays · source : ce qu'il faut faire) —, jamais une parenthèse dans une parenthèse ; la phrase sur
 *  l'endroit où vont les fichiers est une note grise. Rend { text, sections: [{ id, title, lines }], note } pour ctx.ask ; un groupe vide n'est pas là. */
export function pickupAsk(out) {
  const T = TX.pk,
    who = x => ({
      z: itemName('base', x.zone),
      s: shortSource(x.source)
    }),
    take = out.taken.map(t => t.source === M.OPENAIP ? tt(T.takeFiles, {
      z: itemName('base', t.zone),
      s: shortSource(t.source),
      n: count('file', t.files.length),
      b: M.fmtBytes(t.bytes, lang()),
      c: t.converted.length ? tt(TX.pickupConverted, {
        n: t.converted.length
      }) : ''
    }) : tt(T.takeZip, {
      z: itemName('base', t.zone),
      zip: t.zip,
      b: M.fmtBytes(t.bytes, lang())
    })),
    ignore = (out.skipped || []).map(x => tt(M.own(T, x.why === 'layer' ? 'skipLayer' : 'skipFormat'), {
      z: itemName('base', x.zone),
      name: x.name
    })),
    fix = [...(out.blocked || []).map(t => tt(T.fixRename, {
      ...who(t),
      zip: t.zip
    })), ...(out.unread || []).map(x => tt(T.fixUnread, {
      ...who(x),
      n: x.sets.length
    })), ...out.missing.map(m => tt(T.fixMissing, {
      ...who(m),
      e: m.expected
    })), ...out.failed.map(f => M.REPLAN_ERRORS.includes(f.error) ? tt(TX[f.error === 'changed' ? 'pickupChanged' : 'pickupNotShown'], {
      ...who(f),
      zip: f.zip || '?'
    }) : tt(TX.pickupFailedLine, {
      ...who(f),
      r: pickupWhy(f.error)
    }))],
    group = (id, title, lines) => lines.length ? [{
      id,
      title: tt(title, {
        n: lines.length
      }),
      lines
    }] : [];
  return {
    text: tt(T.title),
    sections: [...group('take', T.take, take), ...group('ignore', T.ignore, ignore), ...group('fix', T.fix, fix)],
    note: ''
  };
}
/** Le résumé de la fin d'une prise : { text, hint (« Lancez maintenant Construire » quand des fichiers ont été pris), level }. */
export function pickupSummary(out) {
  const placed = out.kind === 'nothing' && out.inPlace
    ?.length; // rien de nouveau, mais des jeux déjà pris : « Rien à prendre » les cacherait (SOG-0150)
  const text = placed ? tt(TX.pickupSum.inPlace, {
    n: out.inPlace.reduce((a, x) => a + x.sets.length, 0),
    s: [...new Set(out.inPlace.map(x => x.source.toUpperCase()))].join(', ')
  }) : tt(TX.pickupSum[out.kind], {
    n: count('file', out.files),
    s: M.fmtBytes(out.bytes, lang()),
    f: plural('fetchFails', out.failed.length)
  });
  return {
    text,
    hint: out.kind === 'done' && out.files > 0 ? tt(TX.pickupHint) :
    '', // la construction suit d'elle-même seulement quand tout est pris : un échec laisse l'écran à ses gestes (Relancer le plan)
    level: out.level
  };
}
/** Ce que la ligne d'UNE zone dit d'une prise qui n'a pas abouti pour elle : { level, lines } — le résumé quand rien n'a été pris, ce qui a été trouvé dans Téléchargements (le zip et sa taille), puis ce qui manque, est refusé ou a échoué (les mêmes phrases que le bilan) ;
 *  null quand la zone n'a plus rien à dire (prise faite). Écrit sur la ligne de la zone : une notification s'efface, la ligne reste. */
export function zoneMsgOf(out, zone) {
  const mine = list => (list || []).filter(x => x.zone === zone),
    part = {
      ...out,
      taken: mine(out.taken),
      missing: mine(out.missing),
      failed: mine(out.failed),
      unread: mine(out.unread),
      skipped: mine(out.skipped),
      blocked: mine(out.blocked),
      inPlace: mine(out.inPlace)
    },
    problems = pickupProblems(part);
  if (out.kind === 'done' && !problems.length) return null;
  const got = part.taken.map(t => tt(TX.zm.got, {
      zip: t.zip || count('file', (t.files || []).length),
      b: M.fmtBytes(t.size || t.bytes || 0, lang())
    })),
    alone = ['nothing', 'failed', 'blocked', 'interrupted', 'cancelled'].includes(out.kind) ? [pickupSummary(part).text] : [];
  const lines = [...new Set([...alone, ...got, ...problems])];
  return lines.length ? {
    level: out.kind === 'failed' ? 'err' : 'warn',
    lines
  } : null;
}
/** Retient (ou efface) ce que la ligne de chaque zone dit d'une prise : `zones` les zones demandées, `out` le résultat ; la ligne se redessine avec le panneau. */
export function setZoneMsgs(zones, out) {
  for (const z of zones) {
    const m = zoneMsgOf(out, z);
    if (m) S.zoneMsg.set(z, m);
    else S.zoneMsg.delete(z);
  }
}
/** Ce que la ligne d'une zone dit d'un fichier pris à la main, d'après le lanceur (SOG-0244) : { level, kind: 'hand', lines } — le fichier choisi (`chosen`, à l'envoi), l'édition lue (« Édition du 01/10/2026 », avec le NOM du fichier lu), puis ce que le lanceur compare au cycle
 *  en vigueur (plus ancien : « le cycle précédent » ; à venir : « il sera pris le … »), les routes sans nom non lues et chaque fichier refusé (« nom : raison ») ; null sans rien à dire. `h` : une entrée de `hand` (M.fetchOutcome) ou { edition } seul (la réponse de l'envoi). */
export function handMsgOf(h, chosen = '') {
  const T = TX.zm,
    d = dateText(h.edition),
    lines = [];
  if (chosen) lines.push(tt(T.chosen, {
    name: chosen
  }));
  if (d) lines.push(`${tt(T.edition, { d })}${h.from ? ` (${h.from})` : ''}`);
  if (h.older) lines.push(tt(T.older));
  if (h.future && d) lines.push(tt(T.future, {
    d
  }));
  if (h.routes > 0) lines.push(tt(T.routes, {
    n: h.routes
  }));
  for (const r of h.refused || []) lines.push(tt(T.refused, {
    r
  }));
  return lines.length ? {
    level: h.older || h.future || h.refused?.length ? 'warn' : 'ok',
    kind: 'hand',
    lines
  } : null;
}
/** Retient sur la ligne de chaque zone ce que la fin d'un téléchargement dit de son fichier pris à la main (`out.hand`, M.fetchOutcome) ; une zone sans édition ni refus garde ce que sa ligne disait. */
export function setHandMsgs(hand) {
  for (const h of hand || []) {
    const m = handMsgOf(h);
    if (m) S.zoneMsg.set(h.zone, m);
  }
}
/** La fin d'une prise (ou « Rien à prendre » quand le plan ne trouve rien) : le résumé, le conseil, puis ce qui manque ou a échoué. */
function pickupResultHtml(r) {
  const sm = pickupSummary(r.out);
  return `<div data-build-result data-op="pickup" data-result="${r.out.kind}">${resultHead(sm, r.at, r.out.kind)}
    ${sm.hint ? `<p class="f-muted" data-pickup-hint>${esc(sm.hint)}</p>` : ''}
    ${pickupProblems(r.out).map(t => `<p class="f-muted" data-line>${esc(t)}</p>`).join('')}
    ${replanHtml(r.out)}</div>`;
}
/** Le bouton « Relancer le plan » quand une source a été refusée parce que son zip a changé depuis le plan : il relance le plan à blanc sur les zones concernées. */
function replanHtml(out) {
  const zones = [...new Set(out.failed.filter(f => M.REPLAN_ERRORS.includes(f.error)).map(f => f.zone))];
  if (!zones.length) return '';
  const off = gateOf('base', zones.length, [M.PICKUP.verb]).verbs[M.PICKUP.verb].disabled ? ' disabled' : '';
  return `<p><button type="button" data-verb="pickup-replan" data-zones="${esc(zones.join(','))}"${off}>${esc(tt(TX.pickupReplan))}</button></p>`;
}
