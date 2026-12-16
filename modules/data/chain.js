// V3 data — « Tout mettre à jour » (SPEC § 5.3, § 11) : le plan et sa question, la chaîne des jeux, sa fin. Lance ses opérations par follow.js et ne dessine que sa carte.
import * as M from './model.js';
import {
  eadSummary
} from './ead.js';
import {
  packageStop,
  packageUpdate
} from './package.js'; // SOG-0746 amendé : le paquet complet, pris par la chaîne comme par « Mettre à jour »
import {
  TX
} from './texts.js';
import {
  busyNow,
  count,
  esc,
  kind,
  li,
  refusedText,
  S,
  tt
} from './state.js';
import {
  journalWrite,
  load
} from './screen.js';
import {
  attnDot,
  staleSubject,
  itemName,
  missingList,
  renderBuild,
  selection,
  staleBy
} from './panels.js';
import {
  afterBuild,
  launch,
  runChunks,
  settle
} from './follow.js';
import {
  busyCardHtml
} from './busy.js';
import {
  updateGate,
  updateScope
} from './update.js';
import {
  publishGate,
  publishLines,
  publishReason,
  readStatus,
  startPublish,
  unreadText
} from './publish.js';
import {
  launcherSetState
} from './setstate.js';

/** Le nom d'un jeu dans les phrases de la chaîne : le groupe pour la base, le nom du jeu pour les autres. */
export const chainName = set => tt(set === 'base' ? TX.groups.base : TX.setLabel[set]);
/** Le texte d'une raison pour laquelle un jeu est ignoré par la chaîne (clé de TX.greyReason ; les types OACI refusés : leur phrase). */
const skipWhy = (key, sel) => key === 'bad-codes' ? tt(TX.codesBad, {
  c: sel.bad.join(', ')
}) : key === 'up-to-date' ? tt(TX.d4.setOk) : tt(TX.greyReason[key]);
/** Une opération de l'écran tient-elle CE jeu en ce moment ? (SOG-0929 e : la ligne repliée du jeu dit « en cours » tant que son travail tourne, au lieu de répéter l'état lu AVANT ce travail, que la carte d'avancement, elle, contredit) : l'étape de la chaîne qui est la sienne, ou sa propre
 *  opération (un plan à blanc ne compte pas). */
export function setRunning(set) {
  const row = S.chain?.rows?.find(r => r.set === set);
  if (row) return row.result === 'running';
  return !S.chain && S.run?.phase === 'running' && !S.run.dry && S.run.set === set;
}
/** L'état d'un jeu d'après ce que la page lit de sa publication (lignes des groupes du catalogue) : { k: 'ok' | 'todo' | 'unknown' | 'none', n (lignes à regarder) } ; 'none' : le jeu n'a aucune ligne suivie. Sert au pli de l'écran (« Procédures · à jour ») et à ce que « Tout mettre à jour » lance. */
export function setStateOf(set) {
  const ls = launcherSetState(
    set
  ); // le lanceur dit lui-même l'état du jeu (proc/status, vfr/status, aircraft/status : SOG-0119) : il prime sur ce que la page déduit de la publication
  if (ls && ls.state !== 'n/a') return {
    k: ls.state === 'todo' ? 'todo' : 'ok',
    n: ls.n
  };
  const st = rowsState((S.groups || []).flatMap(g => [...g.rows, ...g.more]).filter(r => r.kind === set)),
    f = M.foldDataset(S.cw?.todo?.state === 'ready' ? S.cw.todo.data : null,
      set
    ); // le lanceur dit lui-même qu'un jeu est à faire (absent, plus ancien que le cycle, périmé) : « Tout mettre à jour » ne le laisse pas de côté
  return f?.k === 'todo' ? {
    k: 'todo',
    n: st.n || f.n
  } : st;
}
const PUBLICATION_ONLY = new Set(['unpublished', 'stale-age']);
/** Le « n à faire » d'un jeu pour ce poste : ce que dit son repère (un jeu à faire en dit au moins un : une phrase seule vaut 1) ; 0 pour un jeu à jour, inconnu ou sans ligne suivie (son repère ne dit pas « à faire » : le bouton ne le compte pas, la ligne « Ce que fait le bouton » dit qu'il part). */
export function todoCountOf(set) {
  const s = setStateOf(set);
  return s.k === 'todo' ? Math.max(1, s.n || 0) : 0;
}
/** L'état d'une liste de lignes de jeux (les lignes utilisées dont la publication est suivie) : { k: 'ok' | 'todo' | 'unknown' | 'none', n }. */
export function rowsState(all) {
  const rows = all.filter(r => r.status === 'used' && r.kind !== 'none');
  if (!rows.length) return {
    k: 'none',
    n: 0
  };
  if (rows.some(r => r.unknown)) return {
    k: 'unknown',
    n: 0
  };
  // le repère dit ce qui est à refaire SUR CE POSTE : un état qui ne parle que de la publication (« à publier », « plus de 28 jours », un cycle publié dépassé alors que les zones du poste sont à jour) n'y est pas compté ; il est dit par sa ligne et par la carte « Publier la base »
  const n = rows.filter(r => r.attention && !(PUBLICATION_ONLY.has(r.state) || r.state === 'stale-cycle' && r.localDone)).length;
  return {
    k: n ? 'todo' : 'ok',
    n
  };
}
/** Ce que la chaîne ferait d'après les choix des panneaux : { runs: [{ set, sel, what }], skipped: [{ set, key, why }] } dans l'ordre publié. Un jeu sans
 *  éléments cochés, aux types OACI refusés ou dont l'un des deux verbes n'est pas connu du lanceur est ignoré, avec sa raison. */
export function chainPlan() {
  const runs = [],
    skipped = [];
  if (!S.d) return {
    runs,
    skipped,
    publish: false
  };
  const sc = updateScope();
  for (const set of M.CHAIN_SETS) {
    let sel = selection(set),
      fetchIds = null,
      pkgIds = []; // SOG-0746 amendé : les zones dont le paquet complet attend, pris par la chaîne comme par « Mettre à jour » (package.js), avant la construction
    const shown = () => [...sel.ids, ...pkgIds],
      names = () => shown().map(id => itemName(set, id)).join(', ');
    // la base ne retient que ce que le lanceur dit à faire (télécharger ce qui manque, reconstruire ce qui n'est pas à jour) ; les autres jeux, seulement quand leur publication n'est pas à jour
    const idle = set === 'base' ? sc.known && sc.n === 0 && sel.ids.length > 0 : !(set === 'proc' && sel.ids.length) && setStateOf(set)
      .k === 'ok'; // les États des procédures cochés à la main sont demandés : ils partent même à jour
    if (set === 'base' && sc.known && sc.n > 0) {
      sel = {
        ...sel,
        ids: sc.todo
      };
      fetchIds = sc.plan.fetch;
      pkgIds = sc.pkg;
    }
    const key = !M.CHAIN_VERBS.every(v => M.verbKnown(S.known, set, v)) ? 'unknown-verb' : set === 'base' && !shown().length ? 'no-zone' :
      set === 'proc' && !sel
      .ids.length ? 'no-state' : set === 'vfr' && !sel.cycle ? 'no-set' : sel.bad?.length ? 'bad-codes' : idle ? 'up-to-date' : null;
    if (key) {
      skipped.push({
        set,
        key,
        why: skipWhy(key, sel)
      });
      continue;
    }
    runs.push({
      set,
      sel,
      fetchIds,
      pkgIds,
      what: set === 'vfr' ? itemName(set, sel.cycle) : set === 'aircraft' && !sel.ids.length ? tt(TX.chainFleet) : `${count(M.SETS[set].unit, shown().length)} (${names()})`
    });
  }
  return {
    runs,
    skipped,
    publish: publishDue() // la publication est due : seule, elle est aussi ce que « Tout mettre à jour » fait (le compte la compte, la chaîne n'a alors aucun jeu et publie)
  };
}
/** Le poste a-t-il un dépôt où publier ? Sans lanceur ni dépôt (publishGate : no-launcher, no-repo), la base publiée n'est pas l'affaire de ce poste : aucune ligne orange, aucune publication due. */
export const hasRepo = () => !['no-launcher', 'no-repo'].includes(publishGate().reason);
/** Une publication est-elle due ? La base publiée est en retard sur le cycle en vigueur, le dépôt est là, le cadre ou le lanceur sait publier et il y a quelque chose à envoyer (« rien à publier » : non). Les zones du poste peuvent être à jour : c'est alors le seul geste qui reste (la carte « Publier la base »). */
export function publishDue() {
  return !!S.attn?.base && hasRepo() && !['no-gesture', 'nothing'].includes(publishGate().reason);
}
/** Le cycle publié dépassé du groupe, quand la ligne orange (et son point d'attention) le dit : son conseil est vrai. Sans dépôt : jamais ; la base : seulement tant que des zones du poste ne sont pas à jour (« télécharger puis reconstruire » est un conseil déjà suivi sinon : la publication, quand elle est due, est dite par la carte « Publier la base ») ; null sinon. */
export function attnOf(g) {
  if (busyNow() && !S.status)
    return null; // une opération tient le poste et l'état de la base n'est pas lu : on ne sait pas encore si ses zones sont à jour, la ligne se tait
  return S.attn?.[g] && hasRepo() && (g !== 'base' || !zonesLeft().zones) ? S.attn[g] : null;
}
/** L'état du bouton « Tout mettre à jour » : { disabled, reason } ; reason : no-launcher | busy | offline | no-set (aucun jeu à lancer, aucune publication due). */
export function chainGate(plan) {
  const reason = !S.ctx.launcher ? 'no-launcher' : busyNow() ? 'busy' : navigator.onLine === false ? 'offline' : S.statusOld ? 'reading' :
    plan.runs.length || plan.publish ?
    null : 'no-set'; // l'état de la base montré est le dernier connu : rien ne part avant la lecture du lanceur (SOG-0511)
  return {
    disabled: !!reason,
    reason
  };
}
/** Les lignes des jeux de la chaîne (en cours ou finie) : [{ set, result, why? }], result : done | nothing | failed | cancelled | skipped | notrun | running |
 *  waiting. */
function chainRows() {
  const ch = S.chain || S.chainEnd;
  if (!ch) return [];
  return ch.rows.map(r => ({
    ...r
  }));
}
/** La liste des jeux de la chaîne, une ligne chacun avec où il en est. */
function chainListHtml(ended = false) {
  return `<ul class="d-sl" data-chain-sets>${chainRows().map(r => `<li data-chain-set="${esc(r.set)}" data-result="${esc(r.result)}"><b>${esc(chainName(r.set))}</b> : ${esc(tt(TX.chainWord[r.result]))}${r.why ? ` (${esc(r.why)})` : ''}${ended && r.result === 'failed' ? ` <button type="button" data-verb="chain-retry" data-set="${esc(r.set)}"${busyNow() || !S.ctx.launcher ? ' disabled' : ''}>${esc(tt(TX.upd.retry))}</button>` : ''}</li>`).join('')}</ul>`;
}
/** La chaîne en cours (jeu, étape, « n / m jeux », « Arrêter » pour toute la chaîne) ou sa fin (le résumé et les jeux). */
function chainHtml() {
  const ch = S.chain;
  if (ch && ch.phase !== 'asking') {
    const run = ch.runs[ch.i],
      stopping = ch.phase === 'stopping';
    return `<div data-chain data-phase="${ch.phase}"><div class="d-runhead">${ch.runs.length ? `<b data-chain-count>${esc(tt(TX.chainCount, { n: Math.min(ch.i + 1, ch.runs.length), m: ch.runs.length }))}</b>` : ''}
      <span data-chain-step>${esc(stopping ? tt(TX.stopping) : ch.phase === 'publishing' ? tt(TX.pubRunning) : `${chainName(run.set)} : ${tt(ch.verb === 'fetch' ? TX.download : TX.build)}`)}</span></div>
      ${chainListHtml()}
      <p><button type="button" data-verb="stop-chain"${stopping ? ' disabled' : ''}>${esc(tt(TX.stop))}</button></p></div>`;
  }
  const end = S.chainEnd;
  if (!end) return S.chainNote ? `<p class="f-warn" data-chain-note>${esc(tt(TX.chainReload))}</p>` : '';
  return `<div data-chain-result data-result="${end.result}"><p class="${end.result === 'done' ? '' : 'f-warn'}"><b>${esc(end.text)}</b></p>${chainListHtml(true)}</div>`;
}
/** Ce que le bouton du haut va faire, en une phrase : ce que la base télécharge et reconstruit (le plan du lanceur), les autres jeux à mettre à jour, puis l'unique publication de la fin ; '' sans rien à lancer. */
function doesText(plan) {
  const sc = updateScope(),
    others = plan.runs.filter(r => r.set !== 'base').map(r => chainName(r.set)),
    dl = sc.plan?.fetch.length || 0,
    ead = eadSummary(), // SOG-0772 : ce que l'EAD lira (le compte est configuré, aucun blocage) ; les pays lus sont aussi construits
    pk = sc.plan?.pkg.length ||
    0, // SOG-0746 amendé : le paquet complet des zones qui l'attendent est pris par ce bouton, puis ces zones sont construites
    bd = (sc.plan?.build.length || 0) + (ead ? (sc.plan?.ead || []).length : 0) + pk,
    z = n => count('zone', n),
    parts = [dl ? tt(TX.upd.doDl, {
      z: z(dl)
    }) : '', ead ? tt(ead.docs === 1 ? TX.ead.doReadOne : TX.ead.doRead, {
      n: ead.docs,
      z: z(ead.zones)
    }) : '', pk ? tt(TX.upd.doPkg, {
      z: z(pk)
    }) : '', bd ? tt(TX.upd.doBuild, {
      z: z(bd)
    }) : '', others.length ? tt(TX.d4.doSets, {
      s: others.join(', ')
    }) : '', others.length && hasRepo() ? tt(TX.d4.doPublish) : '', plan.publish && !plan.runs.length ? tt(TX.d4.doPublishNow) : ''].filter(
      Boolean); // une seule publication, à la fin de la chaîne seulement ; seule (rien à reconstruire), elle est tout ce que le bouton fait
  return parts.length ? tt(TX.upd.doLine, {
    l: parts.join(', ')
  }) : '';
}
/** Le nombre du bouton : les zones de la base que le lanceur dit à traiter, plus un par autre jeu à mettre à jour ; sans état lu, seulement le nombre de jeux. */
export function chainCount(plan = chainPlan()) {
  const sc = updateScope(),
    others = plan.runs.filter(r => r.set !== 'base');
  // « n à faire » d'une section : UNE fonction, todoCountOf (sur setStateOf), lue par le repère du pli de la section et par ce compte (zones de la base, puis chaque autre jeu de la chaîne) ; la publication n'y est pas : elle est l'étape finale du bouton, comptée par la carte « Publier la base »
  return sc.known ? sc.n + others.reduce((s, r) => s + todoCountOf(r.set), 0) : null;
}
/** Le bouton « Tout mettre à jour (n) » de l'en-tête : la chaîne de tous les jeux (base, procédures, points VFR, appareils : une seule question, une seule publication) ; quand seule la base a quelque chose à faire, le même bouton lance la mise à jour de la base. Rend { plan, gate, html (le bouton, son point d'attention), what (la phrase qui dit ce qu'il fait) }. */
export function chainButton(off = false) {
  const plan = chainPlan(),
    only = !plan.runs.some(r => r.set !==
      'base'
    ) && !(plan.publish && !plan.runs
      .length
    ), // seule la base a quelque chose à faire : « tout » est la mise à jour de la base (son plan, sa question), sinon la chaîne de tous les jeux
    gate = only ? updateGate() : chainGate(plan),
    n = chainCount(plan);
  return {
    plan,
    gate,
    only,
    html: `<button type="button"${missingList().length ? '' : ' class="primary"'} data-verb="${only ? 'update' : 'all'}"${gate.disabled || off ? ' disabled' : ''}>${esc(off ? tt(TX.upd.update) : !n ? tt(TX.updateAll) : tt(TX.upd.updateN, { n }))}${attnDot(attnOf('base') || attnOf('proc'), attnOf('base') ? staleBy() : '')}</button>`,
    what: doesText(plan)
  };
}
/** Ce qui reste aux zones de la base d'après l'état du lanceur : { lone, none, fresh }. `lone` : les zones que le bouton ne traite pas mais qui attendent encore quelque chose (un fichier, la coche d'usage personnel, un état à lire) ; `none` : rien à lancer (état connu, aucune zone à traiter, aucun autre jeu dans la chaîne) ;
 *  `fresh` : none sans lone, le seul cas où l'écran dit « Tout est à jour. ». La condition est ici, pour que l'en-tête de la base (panels.js) et la ligne du cycle publié (chainBelowHtml) lisent la même. */
export function zonesLeft(sc = updateScope(), plan = chainPlan()) {
  const lone = sc.counts ? ['rebuild', 'failed', 'waiting', 'personal', 'unknown'].reduce((n, k) => n + sc.counts[k].length, 0) : 0,
    zonesDone = sc.known && sc.n === 0, // le lanceur ne dit aucune zone à traiter
    none = zonesDone && !plan.runs.length && !plan.publish; // rien à lancer, rien à publier
  return {
    lone,
    none,
    fresh: none && !lone,
    zones: zonesDone && !
      lone // les zones du poste sont toutes à jour, rien d'attendu : les autres jeux et la publication ne comptent pas ici
  };
}
/** Sous le bouton de l'en-tête : le cycle dépassé, la carte de l'opération qui a refusé le départ, la marche de la chaîne ou sa fin. La ligne orange du cycle dépassé ne s'écrit que quand son conseil (télécharger, puis reconstruire) est vrai (attnOf) : jamais sans dépôt, jamais quand les zones du poste sont à jour ; une publication due est dite par la carte « Publier la base » et comptée par « Tout mettre à jour (n) » (la ligne « publiez » de SOG-0505 est retirée, le 16 déc. 2026). */
export function chainBelowHtml(opsOnly = false) {
  const stale = opsOnly ? '' : ['base', 'proc'].filter(attnOf).map(g => `<p class="f-warn" data-stale="${g}">${esc(tt(TX.staleCycle, { s: staleSubject(g), x: S.attn[g], y: S.cycleId }) + (g === 'base' ? staleBy() : ''))}</p>`).join('');
  return `${stale}${busyCardHtml('base', 'chain')}${chainHtml()}`;
}

/** La question du plan de la chaîne : le cycle AIRAC, les jeux dans l'ordre avec ce qu'ils touchent, la taille inconnue des téléchargements, pas de purge, une seule
 *  publication ; puis les jeux ignorés avec leur raison. */
function chainAsk(plan) {
  if (!plan.runs.length) return tt(TX.chainAskPublish, {
    c: S.cycleId
  }); // les zones sont à jour : il ne reste que la publication
  return tt(hasRepo() ? TX.chainAsk : TX.chainAskLocal, { // sans dépôt, la question ne promet pas de publication
    c: S.cycleId,
    sets: plan.runs.map(r => `${chainName(r.set)} : ${r.what}`).join(' ; '),
    skipped: plan.skipped.length ? ` ${tt(TX.chainSkipped, { s: plan.skipped.map(s => `${chainName(s.set)} (${s.why})`).join(', ') })}` : ''
  });
}
/** Les lignes de départ de la chaîne : les jeux lancés « en attente », les ignorés « ignoré » avec leur raison, dans l'ordre publié. */
function chainStartRows(plan) {
  return M.CHAIN_SETS.map(set => {
    const sk = plan.skipped.find(s => s.set === set);
    return sk ? {
      set,
      result: 'skipped',
      why: sk.why
    } : {
      set,
      result: 'waiting'
    };
  });
}
/** Une opération de la chaîne : lance le verbe du jeu par le suiveur ordinaire (les fins se taisent : une seule notification, une seule entrée au journal) ;
 *  { verdict: 'ok' | 'nothing' | 'stop', kind, text } d'après sa fin, ou un refus de départ. */
async function chainOp(me, run, verb) {
  S.lastOp = null;
  const only = verb === 'fetch' && run.fetchIds ? run.fetchIds : null; // la base : le téléchargement ne prend que ce qui manque
  if (only && !only.length || run.set === 'base' && verb === 'build' && !run.sel.ids.length)
    return { // rien à télécharger, ou rien à construire (que des paquets non pris)
      verdict: 'nothing',
      kind: 'nothing',
      text: ''
    };
  const sel = only ? {
      ...run.sel,
      ids: only
    } : run.sel,
    ids = run.set === 'aircraft' ? M.SETS.aircraft.steps : sel.ids;
  if (run.set === 'base' && ids.length > M.MAX_ZONES) await runChunks(me, run.set, verb, sel);
  else await settle(me, await launch(run.set, verb, M.setArgs(run.set, verb, sel), ids), true);
  if (run.set === 'base' && verb === 'build') await afterBuild(
    me); // SOG-0914 : « Mettre à jour » construit aussi la base : les zones VATSIM sont lues au même endroit que par « Construire »
  if (S !== me) return null;
  const op = S.lastOp;
  if (op) return {
    verdict: M.chainVerdict(verb, op.out),
    kind: op.out.kind,
    text: op.text
  };
  const f = S.result?.refused;
  return {
    verdict: 'stop',
    kind: f ? 'refused' : 'failed',
    text: refusedText(f)
  };
}
/** Fin de la chaîne : le résumé dans la carte, une notification, l'entrée du journal (qui remplace le repère de départ), puis la relecture de ce qui est publié. */
async function endChain(me, ch, result, text, level) {
  S.chain = null;
  S.chainEnd = {
    result,
    text,
    rows: ch.rows,
    runs: ch.allRuns || ch.runs // pour « Réessayer » d'un jeu en échec
  };
  renderBuild();
  S.ctx.notify(text, level);
  journalWrite(M.chainEntry({
    at: Date.now(),
    items: ch.rows,
    seconds: (Date.now() - ch.t0) / 1e3,
    result,
    job: ch.job
  }), true);
  await load(true);
  if (S === me) {
    S.chainHold = null; // l'état est relu : les pays reprennent leur teinte
    renderBuild();
  }
}
/** La chaîne : pour chaque jeu, Télécharger puis Construire par le suiveur ; au premier échec, arrêt (ce qui est construit reste commité sur le poste, rien n'est
 *  publié) ; si tout a réussi, UNE publication sans autre question que celle du plan. */
async function runChain(me, plan, prevRows = null) {
  const ch = S.chain = {
    phase: 'running',
    runs: plan.runs,
    i: 0,
    verb: 'fetch',
    stopped: false,
    rows: prevRows ? prevRows.map(r => r.set === plan.runs[0]?.set && plan.runs.length === 1 ? {
      set: r.set,
      result: 'waiting'
    } : {
      ...r
    }) : plan.runs.length ? chainStartRows(plan) : [], // une reprise (« Réessayer ») garde ce que les autres jeux ont fait
    allRuns: prevRows ? S.chainEnd?.runs || plan.runs : plan.runs,
    t0: Date.now(),
    job: `chain-${Date.now()}`
  };
  S.chainEnd = null;
  S.chainNote = false;
  S.chainHold = new Set(plan.runs.filter(r => r.set === 'base').flatMap(r => r.sel?.ids ||
[])); // les pays de la base restent « en cours » jusqu'à la relecture de l'état, après la publication (SOG-0324)
  journalWrite(M.chainEntry({
    at: Date.now(),
    items: ch.rows,
    seconds: null,
    result: 'running',
    job: ch.job
  }), true);
  const row = set => ch.rows.find(r => r.set === set);
  let cancelled = null;
  // les jeux sont indépendants (SOG-0239 : « on continue ») : un échec arrête les étapes de CE jeu (pas de construction sans téléchargement), jamais les autres ; seul « Arrêter » arrête tout
  for (let i = 0; i < ch.runs.length && !cancelled; i++) {
    let run = ch.runs[i];
    ch.i = i;
    row(run.set).result = 'running';
    let failed = null;
    for (const verb of M.CHAIN_VERBS) {
      ch.verb = verb;
      if (ch.stopped) {
        cancelled = {
          set: run.set
        };
        break;
      }
      renderBuild();
      if (verb === 'build' && run.pkgIds
        ?.length
      ) { // SOG-0746 amendé : le paquet complet des zones qui l'attendent, par la même fonction que « Mettre à jour » ; celles dont il est pris (ou déjà installé) sont construites avec le reste
        ch.verb = 'fetch'; // c'est une prise : l'étape de la chaîne dit « Téléchargement »
        renderBuild();
        const got = (await packageUpdate(me, run.pkgIds)).filter(r => r.st === 'done' || r.st === 'same').map(r => r.zone);
        if (S !== me) return;
        ch.verb = verb;
        run = {
          ...run,
          sel: {
            ...run.sel,
            ids: [...new Set([...run.sel.ids, ...got])]
          }
        };
        if (ch.stopped) {
          cancelled = {
            set: run.set
          };
          break;
        }
        renderBuild();
      }
      const res = await chainOp(me, run, verb);
      if (S !== me || !res) return;
      if (res.verdict === 'stop') {
        if (ch.stopped || res.kind === 'cancelled') cancelled = {
          set: run.set
        };
        else failed = res.text;
        break;
      }
    }
    row(run.set).result = cancelled ? 'cancelled' : failed !== null ? 'failed' : 'done';
    if (failed !== null) row(run.set).why = failed;
  }
  if (cancelled) {
    for (const r of ch.rows)
      if (r.result === 'waiting') r.result = 'notrun';
    return endChain(me, ch, 'cancelled', tt(TX.chainStopped, {
      s: chainName(cancelled.set)
    }), 'warn');
  }
  const failures = ch.rows.filter(r => r.result === 'failed'),
    list = failures.map(r => `${chainName(r.set)} : ${r.why || tt(TX.chainWord.failed)}`).join(' ; '),
    made = ch.rows.filter(r => r.result === 'done').length;
  if (failures.length && !made) return endChain(me, ch, 'failed', tt(TX.chainFailedAll, {
    list
  }), 'err');
  // au moins un jeu a réussi : une seule publication, sans autre question que celle du plan (ce qui a échoué n'a rien commité de plus : il n'est pas publié)
  ch.phase = 'publishing';
  renderBuild();
  S.pub.status = await readStatus();
  if (S !== me) return;
  const gate = publishGate();
  let p, level = 'ok',
    result = 'done';
  if (gate.disabled) {
    const calm = gate.reason === 'nothing' || gate.reason ===
      'no-repo'; // rien à envoyer, ou aucun dépôt où l'envoyer : la base reste sur ce poste, ce n'est pas un échec
    p = calm ? publishReason(gate.reason) : tt(TX.chainNotPublished, {
      r: publishReason(gate.reason)
    });
    level = calm ? 'ok' : 'warn';
  } else {
    await startPublish(true);
    if (S !== me) return;
    const out = S.pub.result?.out;
    p = out ? publishLines(out)[0].text : S.pub.result?.unread ? unreadText() : publishReason('nothing');
    if (out && (out.kind === 'failed' || out.kind === 'no-exchange' || out.kind === 'no-author'))[result, level] = ['failed', 'err'];
    else if (out && out.kind !== 'done') level = 'warn';
  }
  if (failures.length) {
    if (result === 'done') result = 'partial';
    level = level === 'err' ? 'err' : 'warn';
    return endChain(me, ch, result, tt(TX.chainPartial, {
      n: made,
      f: failures.length,
      list,
      p
    }), level);
  }
  return endChain(me, ch, result, ch.runs.length ? tt(TX.chainDone, {
    n: count('set', ch.runs.length),
    p
  }) : p, level); // la publication seule : la phrase de la publication, sans « 0 jeu »
}
/** « Réessayer » sur un jeu en échec de la fin de la chaîne : ce jeu seul est relancé (télécharger puis construire), puis la publication ; les autres jeux gardent leur résultat. */
export async function retryChain(set) {
  const me = S,
    end = S.chainEnd,
    run = (end?.runs || []).find(r => r.set === set);
  if (!run || !end.rows.some(r => r.set === set && r.result === 'failed') || chainGate({
      runs: [run]
    }).disabled) return;
  await runChain(me, {
    runs: [run],
    skipped: []
  }, end.rows);
}
/** « Tout mettre à jour » : le plan, UNE question ; sur Non rien n'est appelé ; sur Oui la chaîne (runChain). */
export async function updateAll() {
  const me = S,
    plan = chainPlan();
  if (chainGate(plan).disabled) return;
  S.chain = {
    phase: 'asking',
    runs: plan.runs,
    rows: []
  }; // tous les boutons sont gris pendant la question
  renderBuild();
  const yes = await S.ctx.ask(chainAsk(plan), {
    ok: tt(TX.updateAll)
  });
  if (S !== me) return;
  if (!yes) {
    S.chain = null;
    renderBuild();
    return;
  }
  await runChain(me, plan);
}
/** « Arrêter » de la chaîne : l'opération en cours est arrêtée (la zone ou l'étape en cours se termine), puis la chaîne s'arrête ; ce qui est construit est gardé. */
export function stopChain() {
  const ch = S.chain;
  if (!ch || ch.phase === 'asking') return;
  ch.stopped = true;
  if (ch.phase === 'running') ch.phase = 'stopping';
  S.run?.ctrl.abort();
  packageStop(); // la prise d'un paquet en cours (la chaîne la fait elle aussi) : rien n'est installé
  renderBuild();
}
