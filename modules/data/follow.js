// V3 data — suit les travaux du lanceur (SPEC § 11) : départ, suivi, fin unique (finishOp) et plan unique (finishPlan), refus, prise du fichier téléchargé. Ne dessine rien
// lui-même : il écrit l'état et demande le dessin à panels.js.
import * as M from './model.js';
import {
  TX
} from './texts.js';
import {
  ask,
  count,
  kind,
  lang,
  refusedText,
  ROUTE,
  S,
  serial,
  tt,
  withSaid
} from './state.js';
import {
  holdGesture,
  opName
} from './busy.js'; // SOG-0711 : la file du cadre tient le départ refusé
import {
  journalWrite,
  load
} from './screen.js';
import {
  worldEnd,
  worldView
} from './world.js';
import {
  forgetReads
} from './countries.js';
import {
  threadRecord
} from './zoneop.js';
import {
  chartsBackground,
  chartsCrowded,
  chartsQueued,
  crowdedSentences,
  readCharts
} from './charts.js';
import {
  readVatsimAfterBuild
} from './vatsim.js';
import {
  buildZones,
  fetchSummary,
  gateOf,
  knownSources,
  NO_RUN,
  openGroup,
  pickupAsk,
  pickupSummary,
  pickupProblems,
  purgeAsk,
  procWarnings,
  purgeSummary,
  renderBuild,
  selection,
  selectionOf,
  setHandMsgs,
  setZoneMsgs,
  sheetsSummary,
  summary
} from './panels.js';

/** Une seconde de plus : met à jour le seul temps écoulé de la marche (dans le panneau de son jeu). */
function tick() {
  const run = S?.run,
    el = S?.body?.querySelector('[data-running] [data-elapsed]');
  if (run && el) el.textContent = tt(TX.elapsed, {
    t: M.clock((Date.now() - run.t0) / 1e3)
  });
}
/** Arrête le minuteur du temps écoulé. */
export function stopTimer() {
  clearInterval(S?.timer);
  if (S) S.timer = 0;
}
/** Commence une marche (la nôtre ou un travail trouvé en route) : jeu, verbe, éléments, minuteur, groupe ouvert. `dry` : le plan d'une purge ou
 *  d'une publication de fiches ; `args` : les arguments du travail réel (sans dry), que la question d'un plan renvoie une fois confirmée. */
function beginRun(ids, ctrl, set = 'base', verb = 'build', dry = false, args = null) {
  S.run = {
    phase: 'running',
    t0: Date.now(),
    ctrl,
    set,
    verb,
    dry,
    args
  };
  S.ids = ids;
  S.view = null;
  S.result = null;
  stopTimer();
  S.timer = setInterval(tick, 1000);
  openGroup(set, verb);
}
/** Les éléments d'une vue de travail d'un jeu (les zones, les États, les types, le cycle), dans l'ordre de la vue. */
const viewIds = (set, v) => Object.keys(M.normView(set, v)?.zones || {});
/** Une vue du travail arrive : elle remplace la précédente et le panneau se redessine. Un travail connu (n'importe quel jeu et verbe : construction,
 *  téléchargement, purge, fiches) trouvé en route (resume) est adopté à sa première vue, avec son jeu et son verbe ; le travail d'une autre
 *  opération n'est que signalé. */
export function onView(me, v, ctrl) {
  if (S !== me || !v) return;
  if (v.state === 'waiting')
    return; // le suivi d'un travail cédé à un geste le dit UNE fois (state 'waiting', yielded, sans step ni total : frame/lib/launcher.js) : ce n'est ni une opération ni la fin d'une autre — un état inconnu s'ignore ; sans cette garde viewOp(v) est nul et `S.other = v` écraserait l'« autre opération » connue
  if (S.busy && v.id === S.busy.running.id) S.busy.running = M.mergeRunning(S.busy.running, M.runningOf(
    v)); // la carte de l'opération en cours suit ses signes de vie
  if (M.isWorldView(v)) return worldView(me,
    v); // SOG-0429 : le synoptique monde est retrouvé par SA ligne, pas pris pour « une autre opération »
  // SOG-0929 : la lecture des cartes que le lanceur lit en tâche de fond cède à tout geste : l'écran ne la compte pas comme « l'opération en cours » (pas d'adoption, pas de grisé) ; seule la ligne « Cartes du poste » la dit
  if (v.background === true && !S.run) return chartsBackground(v);
  const op = M.viewOp(v);
  if (!op) {
    S.other = v;
    return renderBuild();
  }
  if (!S.run) beginRun(viewIds(op.set, v), ctrl, op.set, op.verb, M.opDry(v));
  S.view = v;
  if (S.ids.length === 0) S.ids = viewIds(S.run.set, v);
  renderBuild();
}
/** Fin d'un travail, quel que soit son jeu et son verbe : l'état de la marche est rendu, puis la fin propre au verbe (construction,
 *  téléchargement, plan de purge, purge, plan et publication de fiches). `live` : la fin s'est produite sous nos yeux (sinon c'est celle d'un
 *  travail déjà fini). */
async function endRun(me, final, live) {
  const run = S.run,
    op = M.viewOp(final),
    set = run?.set || op?.set || 'base',
    verb = run?.verb || op?.verb || 'build',
    dry = (verb === 'purge' || verb === 'publish' || verb === 'pickup') && (run ? run.dry : M.opDry(final)),
    seconds = run ? (Date.now() - run.t0) / 1e3 : null;
  if (!S.ids.length) S.ids = viewIds(set, final);
  stopTimer();
  S.run = null;
  S.other = null;
  S.busy = null;
  S.view = final;
  forgetReads(false, verb === M.PICKUP.verb ||
    dry
  ); // les fichiers ont peut-être bougé (une prise, un téléchargement, une construction) : la liste du cycle et la fiche ouverte se relisent dès que l'écran est libre
  // SOG-0843 : la ligne « Cartes du poste » se relit après une lecture des cartes et après une construction des procédures (qui finit par elle)
  if (verb === M.CHARTS.verb || set === 'proc' && verb === 'build' || final?.result?.chartsNext === true) readCharts(
    true); // SOG-0941 (2) : après un téléchargement qui a posé des cartes aussi
  if (final?.result?.chartsNext === true)
    chartsQueued(); // SOG-0929 : « Construire » est FINI ; la lecture des cartes vient seule, en tâche de fond (le lanceur la met en file)
  if (verb === M.CHARTS.verb) return endCharts(final, live);
  if (dry && !live) return renderBuild(); // le plan terminé avant l'ouverture : il n'est plus à poser
  if (dry && verb === 'purge' && set === 'base' && S
    .planSink) { // la purge de plus de 60 zones : le plan de cette tranche est gardé, la question vient une fois tous les plans lus
    const out = M.setOutcome(set, 'purge', final).out;
    if (out.kind === 'done') {
      S.planSink.push(out);
      return renderBuild();
    }
  }
  if (verb === 'publish') return dry ? endSheetsPlan(me, final) : endSheets(final, live, seconds);
  if (verb === 'pickup') return dry ? endPickupPlan(me, final) : endPickup(final, live, seconds);
  if (verb === 'fetch') return endFetch(final, live, seconds, set);
  if (verb === 'purge') return dry ? endPlan(me, final, run) : endPurge(final, live, seconds, set);
  return endBuild(final, live, seconds, set);
}
/** La fin d'une lecture des cartes du poste (base/charts-build, SOG-0843) : la ligne « Cartes du poste » dit le nouvel état (relu par endRun) ; un arrêt
 *  y est dit (« lecture arrêtée »). La FIN d'un travail (réussite, arrêt, échec) est dite par le CADRE, une fois, sur toute page (17 déc. 2026, l'ergonome) :
 *  ici, aucune notification de fin ; la phrase d'un échec est dans meta.js (`jobFail`). */
function endCharts(final, live) {
  const r = final?.result;
  const crowded = M.crowdedOf(
    r
  ); // SOG-0895 : un dossier de téléchargement plus plein que la borne : dit (une note par dossier, et écrit sous la ligne « Cartes du poste »), jamais coupé en silence
  chartsCrowded(crowded);
  if (live)
    for (const s of crowdedSentences(crowded)) S.ctx.notify(s, 'warn');
  return renderBuild();
}
/** L'heure de fin d'un travail (ms) d'après la vue du lanceur (`ended`, secondes, posée à la fin y compris pour un travail interrompu) : null si le lanceur ne la dit pas ou dit n'importe quoi (la vue vient du lanceur, sans confiance). */
const endedAt = final => Number.isFinite(final?.ended) && final.ended > 0 && final.ended < 4e9 ? Math.round(final.ended * 1000) : null;
/** La fin commune d'une opération réelle (construction, téléchargement, purge, prise du fichier, fiches) : le résultat dans le panneau du jeu et son dessin, UNE notification (seulement si la fin
 *  s'est produite sous nos yeux, `live`), l'entrée du journal, puis la relecture de ce qui est publié. Chaque verbe donne ce qui le distingue : `sm` (son résumé : texte et niveau), `note` (les
 *  phrases de la notification), `entry` (l'entrée de son constructeur) et `reload` (faux : la prise du fichier ne change rien de publié). Dans la chaîne « Tout mettre à jour » (S.chain) la fin se
 *  tait : ni notification, ni entrée, ni relecture par opération ; la chaîne lit S.lastOp. */
async function finishOp(set, verb, out, live, {
  sm,
  note,
  entry,
  reload = true,
  at = null
}) {
  // SOG-0774 : la fin est un fait DATÉ (l'heure de fin que le lanceur rend, `ended`) ; une fin RÉUSSIE trouvée à l'ouverture (travail déjà fini) n'est pas montrée : l'état des zones la dit et le journal la garde ; une fin où RIEN n'a tourné (NO_RUN) ne revient jamais à l'ouverture ; les autres fins (partielle, en échec, arrêtée, interrompue) restent, datées, jusqu'à l'opération suivante
  // SOG-0776 b : `live` dit si la fin s'est produite sous nos yeux ; retrouvée à l'ouverture (faux), une fin partielle ne liste que les zones NON construites (panels.resultHtml)
  if (live && set === 'base' && verb === 'build' && out.kind === 'done') S.settling =
    true; // l'état des zones n'est pas encore relu (absentHeadHtml)
  S.result = !live && (out.kind === 'done' || NO_RUN.has(out.kind)) ? null : {
    set,
    verb,
    out,
    at,
    live: !!live
  };
  keepSources(set, verb, out);
  renderBuild();
  const quiet = !!S.chain;
  S.lastOp = {
    set,
    verb,
    out,
    text: sm.text
  };
  threadRecord(set, verb,
    out
  ); // le fil de chaque pays de l'opération : ce qui a été fait, ou ce qui a échoué et pourquoi (reste sur la fiche jusqu'à l'opération suivante)
  if (live && !quiet && !S.zop) S.ctx.notify(note.filter(Boolean).join(' · '), sm
    .level); // un geste « Mettre à jour ce pays » ne dit rien en notification : son fil est sur la fiche
  if (!quiet) journalWrite(entry);
  if (live && !quiet && reload) await load(true); // les états des lignes ont changé : même chemin de lecture que l'ouverture
}
/** Retient la dernière connaissance des sources datées (S.srcKept) : celle d'une fin de la base qui en porte (téléchargement, construction) ; une prise réelle du fichier retire celles qu'elle a prises (leur cycle est
 *  à relire par le prochain téléchargement ou la prochaine construction, il n'est plus celui qu'on avait). Rien ne part pour les lire. */
function keepSources(set, verb, out) {
  if (set !== 'base') return;
  if (out.sources?.length) S.srcKept = out.sources;
  else if (verb === M.PICKUP.verb && !out.dry && out.taken?.length) S.srcKept = knownSources().filter(s => !out.taken.some(t => t.source ===
    s.id));
}
/** L'entrée du journal d'une opération réelle d'un jeu : celle de son verbe (M.setEntry), pour les éléments du travail (S.ids) et la durée de la marche. */
const opEntry = (set, verb, out, final, seconds) => M.setEntry(set, verb, {
  at: Date.now(),
  ids: S.ids,
  seconds,
  out,
  job: final.job || final.id
});
/** Fin d'une construction : le résumé et ses notes dans le panneau. */
async function endBuild(final, live, seconds, set = 'base') {
  const out = M.setOutcome(set, 'build', final).out,
    sm = summary(out, set);
  await finishOp(set, 'build', out, live, {
    sm,
    note: [sm.text, ...(sm.notes || [])],
    entry: opEntry(set, 'build', out, final, seconds),
    at: endedAt(final)
  });
  // SOG-0864, SOG-0866 : les avertissements d'une construction de Procédures (noBase, indexReset, kept, replaced) : une notification chacun, et les mêmes phrases restent sous « Dernière opération » (panels.resultHtml) jusqu'à l'opération suivante
  if (live && !S.zop && set === 'proc')
    for (const w of procWarnings(out)) S.ctx.notify(w.text, w.tone);
}
/** Fin d'un téléchargement : le résumé, les sources manuelles et les lignes dans le panneau ; la notification dit aussi les fichiers hors synchronisation (journal : verbe « download »). */
async function endFetch(final, live, seconds, set = 'base') {
  const out = M.setOutcome(set, 'fetch', final).out,
    sm = fetchSummary(out, set);
  if (set === 'base') setHandMsgs(out.hand); // l'édition lue d'un fichier pris à la main, écrite sur la ligne de sa zone (SOG-0244)
  await finishOp(set, 'fetch', out, live, {
    sm,
    note: [sm.text, sm.outside],
    entry: opEntry(set, 'fetch', out, final, seconds),
    at: endedAt(final)
  });
  if (live && set === 'proc')
    for (const w of procWarnings(out)) S.ctx.notify(w.text, w.tone); // SOG-0948 : l'index des cartes VAC du SIA n'a pas pu être lu
  if (live)
    for (const s of crowdedSentences(out.crowded)) S.ctx.notify(s,
      'warn'
    ); // SOG-0895 : un dossier de téléchargement plus plein que la borne de la recherche des paquets : dit (une note par dossier, même dans la chaîne ; la phrase reste sous « Dernière opération »), jamais coupé en silence
}
/** Fin d'une purge réelle : le résumé et les phrases des avertissements dans le panneau. */
async function endPurge(final, live, seconds, set = 'base') {
  const out = M.setOutcome(set, 'purge', final).out,
    sm = purgeSummary(out);
  return finishOp(set, 'purge', out, live, {
    sm,
    note: [sm.text, ...sm.notes],
    entry: opEntry(set, 'purge', out, final, seconds),
    at: endedAt(final)
  });
}
/** Fin d'une publication de fiches réelle : le résumé dans le panneau. */
async function endSheets(final, live, seconds) {
  const out = M.sheetsOutcome(final),
    sm = sheetsSummary(out);
  return finishOp(M.SHEETS.set, M.SHEETS.verb, out, live, {
    sm,
    note: [sm.text],
    entry: M.sheetsEntry({
      at: Date.now(),
      seconds,
      out,
      job: final.job || final.id
    }),
    at: endedAt(final)
  });
}
/** Fin d'une prise réelle : le résumé et le conseil « Lancez maintenant Construire » dans le panneau, avec les zips du plan que la prise n'a pas lancés ; rien de publié ne change (pas de relecture). */
async function endPickup(final, live, seconds) {
  const out = {
      ...M.setOutcome('base', M.PICKUP.verb, final).out,
      blocked: S.pickupBlocked || []
    },
    sm = pickupSummary(out);
  S.pickupBlocked = null;
  setZoneMsgs(S.ids,
    out
  ); // ce qui reste à dire (un fichier encore absent, un nom à renommer) est écrit sur la ligne de chaque zone : la notification s'efface
  await finishOp('base', M.PICKUP.verb, out, live, {
    sm,
    note: [sm.text, sm.hint, ...(out.kind === 'done' ? pickupProblems(out) :
  [])], // la construction qui suit remplace le panneau : ce qui reste à dire (un fichier encore absent, un nom à renommer) l'est aussi dans la notification
    entry: opEntry('base', M.PICKUP.verb, out, final, seconds),
    reload: false,
    at: endedAt(final)
  });
  // prendre le fichier lance de lui-même la construction des zones prises (SOG-0180) : aucune consigne « cliquez ensuite sur… »
  const zones = [...new Set(out.taken.map(t => t.zone).filter(Boolean))];
  if (live && !S.chain && !S.zop && zones.length && out.kind === 'done') await buildAfterPickup(
    zones); // dans « Mettre à jour ce pays » la construction est l'étape suivante de la chaîne
}
/** « Réessayer » sur la ligne d'une zone en échec (SOG-0180) : la construction de cette zone seule, avec la case « usage personnel » ; rien si le bouton de construction est gris. */
export const retryZone = zone => /^[a-z0-9]{2,8}$/.test(zone || '') ? buildAfterPickup([zone]) : undefined;
/** La construction d'une zone seule, avec ses coches d'usage personnel : ce qui suit l'ENR 3.2 de Belgique reçue (SOG-0541, upload.js) ; rien si le bouton de construction est gris. */
export const buildOwn = zone => /^[a-z0-9]{2,8}$/.test(zone || '') ? buildAfterPickup([zone], true) : undefined;
/** Le téléchargement de la zone puis, si sa source déposée est bonne, sa construction (SOG-0180) : la couche NASR de la FAA n'est pas produite par la construction mais par base/fetch, qui lit les trois jeux déposés (FIX, AWY, NAV) ; la zone se construit ensuite d'après ce fichier. Un échec de la source `faa` se dit (le téléchargement l'a dit) et rien ne se construit ; celui de `faaclass` seul n'empêche pas la construction. */
export async function fetchThenBuild(zone, own = false) {
  const me = S,
    personal = own ? selectionOf([zone]).personal : selection('base')
    .personal; // `own` : la zone de la ligne seule (un fichier choisi à la main, SOG-0244), cochée ou non dans la liste
  if (!/^[a-z0-9]{2,8}$/.test(zone || '') || !S.d?.cov?.ids?.includes(zone) || gateOf('base', 1).verbs.fetch.disabled) return;
  S.lastOp = null;
  await settle(me, await launch('base', 'fetch', M.setArgs('base', 'fetch', {
    ids: [zone],
    personal
  }), [zone]), true);
  if (S !== me) return; // l'écran a été quitté pendant le travail : rien de ce que le travail dit n'est lu
  const out = S.lastOp?.out;
  if (!out || ['cancelled', 'interrupted', 'no-codes', 'no-script'].includes(out.kind)) return;
  if (out.failed.some(f => f.zone === zone && f.source === 'faa')) return;
  await buildAfterPickup([zone], own);
}
/** La construction qui suit une prise de fichier (SOG-0180) : les zones prises, de la couverture, avec la case « usage personnel » ; rien si le bouton de construction est gris (une autre opération, pas de lanceur). */
async function buildAfterPickup(zones, own = false) {
  const me = S,
    personal = own ? selectionOf(zones).personal : selection('base').personal,
    ids = zones.filter(z => S.d?.cov?.ids?.includes(z));
  if (!ids.length || gateOf('base', ids.length).verbs.build.disabled) return;
  if (ids.length > M.MAX_ZONES) return void await runChunks(me, 'base', 'build', {
    ids,
    personal
  });
  await settle(me, await launch('base', 'build', M.setArgs('base', 'build', {
    ids,
    personal
  }), ids), true);
}
/** La fin commune du plan à blanc d'une opération (purge, fiches, prise du fichier ; jamais journalisé) : un plan arrêté ne dit rien ; sans rien à faire (`result` : ce qu'on montre à la place, avec
 *  `note` et `level` pour la notification) on le dit sans question ; sinon UNE question (`question`, confirmée par `ok`) et `go(yes)` : la suite choisie (lancer l'opération réelle si oui). */
async function finishPlan(me, {
  cancelled,
  result,
  note,
  level,
  question,
  ok,
  go
}) {
  if (cancelled) { // « Arrêter » pendant le plan : rien n'a été fait
    S.result = null;
    return renderBuild();
  }
  if (result) {
    S.result = result;
    renderBuild();
    S.ctx.notify(note, level);
    return;
  }
  S.result = null;
  if (S.zop) return go(true); // « Mettre à jour ce pays » : le geste est la réponse, la fiche dit ce qui a été fait (aucune question)
  S.asking = true; // les boutons restent gris pendant la question : une opération à la fois
  renderBuild();
  // une question à groupes titrés (SOG-0197 : { text, sections, note }) ou une phrase
  const yes = await S.ctx.ask(typeof question === 'object' ? question.text : question, {
    ok,
    ...(typeof question === 'object' ? {
      sections: question.sections,
      note: question.note
    } : {})
  });
  if (S !== me) return;
  S.asking = false;
  if (!yes) renderBuild(); // non : rien n'est fait, rien n'est dit
  return go(yes);
}
/** Fin du plan d'une purge : rien à retirer, on le dit sans question ; sinon UNE question (les fichiers, la taille, les éléments, les phrases des avertissements) et, si oui, la purge réelle sur les
 *  mêmes éléments. Un plan arrêté, échoué ou interrompu ne pose aucune question. `run` : la marche du plan (son jeu et les arguments du travail réel). */
async function endPlan(me, final, run) {
  const set = run?.set || 'base',
    out = M.setOutcome(set, 'purge', final).out,
    ask = out.kind === 'done' && !out.nothing,
    sm = ask ? null : purgeSummary(out, out.kind === 'done');
  return finishPlan(me, {
    cancelled: out.kind === 'cancelled',
    result: ask ? null : {
      set,
      verb: 'purge',
      out,
      ...(out.kind === 'done' ? {
        nothing: true
      } : {})
    },
    note: sm && [sm.text, ...sm.notes].join(' · '),
    level: sm?.level,
    question: ask ? purgeAsk(out, set) : '',
    ok: tt(TX.purge),
    go: async yes => {
      if (!yes) return;
      const real = run?.args || M.setArgs(set, 'purge', {
        ids: S.ids
      });
      await settle(me, await launch(set, 'purge', set === 'base' ? real : {
        ...real,
        dry: false
      }, S.ids), true);
    }
  });
}
/** Fin du plan d'une publication de fiches (aircraft/publish à blanc) : rien à copier ni à retirer, on le dit sans question ; sinon UNE question (les fiches à copier et à retirer) et, si oui, la
 *  publication réelle, sans dry. Un plan arrêté, échoué ou interrompu ne pose aucune question. */
async function endSheetsPlan(me, final) {
  const out = M.sheetsOutcome(final),
    plan = M.sheetsPlan(final),
    ask = out.kind === 'done' && !!(plan.copied || plan.removed),
    shown = out.kind === 'done' ? {
      ...out,
      copied: 0,
      removed: 0
    } : out,
    sm = ask ? null : sheetsSummary(shown, out.kind === 'done');
  return finishPlan(me, {
    cancelled: out.kind === 'cancelled',
    result: ask ? null : {
      set: M.SHEETS.set,
      verb: M.SHEETS.verb,
      out: shown,
      nothing: out.kind === 'done'
    },
    note: sm?.text,
    level: sm?.level,
    question: ask ? tt(TX.sheetsAsk, {
      c: count('sheet', plan.copied),
      r: count('sheet', plan.removed),
      s: M.fmtBytes(plan.bytes, lang())
    }) : '',
    ok: tt(TX.publish),
    go: async yes => {
      if (yes) await settle(me, await launch(M.SHEETS.set, M.SHEETS.verb, {
        dry: false
      }, []), true);
    }
  });
}
/** Un départ refusé (409 : une autre opération ; 429 : trop tôt ; 404 : lanceur ancien…) : la phrase, une notification. Après un
 *  409 on suit l'opération qui tourne, pour que le bouton redevienne actif à sa fin. */
function refused(me, r, g = null) {
  const f = M.refusal(r),
    set = S.run?.set || 'base',
    verb = S.run?.verb || 'build';
  if (set === 'base' && verb === M.PICKUP.verb)
    for (const z of S.ids) S.zoneMsg.set(z, { // la prise refusée au départ : la raison est écrite sur la ligne de la zone
      level: 'err',
      lines: [refusedText(f)]
    });
  stopTimer();
  S.run = null;
  S.result = {
    set,
    verb,
    refused: f
  };
  if (f.key === 'busy' && !M.noPlace(r)) S.other = S.other || {}; // une opération tourne : le bouton reste gris pendant qu'on la rejoint
  S.busy = f.key === 'busy' && f.running ? {
    running: f.running,
    panel: M.panelOf(set, verb),
    at: S.at || 'head'
  } : null; // la carte de l'opération qui tourne, à l'endroit du geste (SOG-0245)
  if (f.key === 'busy' && !f.running) S.otherAt = S.at || 'head';
  S.busyHidden = null;
  renderBuild();
  if (!S.busy) S.ctx.notify(refusedText(f), 'err'); // la carte dit déjà quelle opération tourne : pas de notification de plus
  if (f.key === 'busy') {
    if (g) holdLaunch(me, g);
    follow();
  }
}
/** SOG-0711 : le départ refusé parce que le poste est occupé repart seul, par la file du cadre (busy.js : holdGesture) ; une tranche de plus de 60 zones ou une étape de la chaîne ne
 *  reprend que son propre départ (le suivi du reste ne repart pas) : la fin du travail rejoué se dit comme toute fin. */
function holdLaunch(me, g) {
  holdGesture(me, opName({
    set: g.set,
    verb: g.verb,
    args: g.plain || g.args || {}
  }), async () => settle(me, await launch(g.set, g.verb, g.args, g.ids, g.dry, g.plain), true));
}
/** Termine d'après ce que rend ctx.launcher.job ou .resume : une fin (état connu), un arrêt demandé (on attend la vraie fin du
 *  travail), un suivi détaché (démontage : rien), ou un refus. */
export async function settle(me, r, live = true) {
  const g = S === me ? S.launched :
    null; // le départ dont c'est la fin (launch), pour le reprendre s'il est refusé parce que le poste est occupé
  if (S === me) S.launched = null;
  if (S !== me || !r || r.detached) return;
  if (r.cancelled && !r.state) {
    // « Arrêter » : le cadre a envoyé l'annulation et rend la main ; la construction finit sa zone en cours, on suit sa vraie fin
    if (S.run) {
      S.run.phase = 'stopping';
      renderBuild();
    }
    const e = await S.ctx.launcher.resume(ROUTE, {
      onProgress: v => onView(me, v)
    });
    if (S !== me) return;
    return endRun(me, e?.state && e.state !== 'running' ? e : {
      ...S.view,
      state: 'cancelled',
      job: r.job
    }, live);
  }
  if (r.state && r.state !== 'running' && M.isWorldView(r)) return worldEnd(me,
    r); // SOG-0429 : la fin du synoptique monde, retrouvée au retour de la page
  if (r.state && r.state !== 'running') {
    if (M.viewOp(r) || S.run) return endRun(me, r, live);
    S.other = null; // la fin d'une autre opération : le bouton redevient actif
    S.busy = null;
    return renderBuild();
  }
  if (r.aborted) return;
  const said = await withSaid(r); // un lanceur sans réponse : la phrase du cadre, dite à l'instant de l'échec
  if (S !== me) return;
  return refused(me, said, g);
}
/** Suit le travail connu (n'importe quel jeu et verbe) que le lanceur fait tourner (page rechargée, ou départ refusé pour cause d'opération
 *  en cours) ; si le dernier s'est terminé, en dit la fin. Ne bloque pas le montage. */
export async function follow() {
  if (!S) return; // le module est démonté : rien à suivre
  const me = S,
    L = S.ctx.launcher;
  if (!L) return;
  const ctrl = new AbortController();
  S.following = true; // « Voir » ne relance pas un suivi qui tourne
  const r = await L.resume(ROUTE, {
    onProgress: v => onView(me, v, ctrl),
    signal: ctrl.signal
  });
  if (S === me) S.following = false;
  if (S !== me || !r) return;
  if (r.ok === false && !r.state && !r.cancelled) return; // pas de réponse : l'écran reste tel quel
  S.other = null;
  S.busy = null;
  return settle(me, r, !!S.run);
}
/** Lance un travail d'un jeu sur le lanceur (regen/job) et le suit par ses vues : la marche commence aussitôt ; rend la fin que
 *  ctx.launcher.job donne (à passer à settle). `args` : le corps du travail (avec dry pour un plan) ; `plain` : les arguments du travail réel
 *  (sans dry) que la fin d'un plan réutilise. */
export async function launch(set, verb, args, ids, dry = false, plain = null) {
  const me = S,
    ctrl = new AbortController();
  S.launched = {
    set,
    verb,
    args,
    ids,
    dry,
    plain
  };
  beginRun(ids, ctrl, set, verb, dry, plain);
  renderBuild();
  return M.postRetrying(a => {
    S.launched = { // la demande renvoyée sans `gesture` (un lanceur à l'ancien code) est celle que l'écran garde
      ...S.launched,
      args: a
    };
    return serial(() => S.ctx.launcher.job(
      ROUTE, { // à la file de l'écran : les lectures du lanceur (état, liste du cycle) ne partent pas en même temps (il ne tient qu'un travail à la fois)
        set,
        verb,
        args: a,
        why: M.jobWhy(verb) // SOG-0916 b (c) : la liste des travaux du lanceur dit pourquoi
      }, {
        onProgress: v => onView(me, v, ctrl),
        signal: ctrl.signal
      }));
  }, args);
}
/** Un geste sur un panneau : « Télécharger » (fetch), « Construire » (build) ou « Purger » (purge, d'abord le plan à blanc dont la fin pose la
 *  question) d'un jeu, ou « Publier » les fiches (aircraft/publish, plan à blanc puis la copie). Rien ne part si le bouton est gris ; des types
 *  OACI refusés sont dits dans le panneau, sans appel au lanceur. */
export async function startOp(set, verb) {
  const me = S,
    sheets = set === M.SHEETS.set && verb === M.SHEETS.verb,
    sel = sheets ? {
      ids: []
    } : selection(set);
  if (sheets) {
    if (gateOf(set, undefined, [verb]).verbs[verb].disabled) return;
  } else {
    const gate = gateOf(set, M.SETS[set].free ? undefined : sel.ids.length);
    if (gate.verbs[verb].disabled) return;
  }
  if (sel.bad?.length && verb !==
    'purge') { // un type OACI refusé (la purge ne prend pas de types) : on le dit, on n'appelle pas le lanceur
    S.codesBad = sel.bad;
    renderBuild();
    S.ctx.notify(tt(TX.codesBad, {
      c: sel.bad.join(', ')
    }), 'err');
    return;
  }
  if (set === 'vfr' && !sel.cycle) return; // le cycle en vigueur est inconnu : rien à demander
  const args = sheets ? {} : M.setArgs(set, verb, sel),
    dry = verb === 'purge' || sheets,
    // les appareils : les lignes d'une construction ou d'un téléchargement sont les trois étapes ; la purge ne compte rien par élément
    ids = set === 'aircraft' ? verb === 'purge' || sheets ? [] : M.SETS.aircraft.steps : sel.ids;
  if (set === 'base' && (verb === 'fetch' || verb === 'build') && ids.length > M.MAX_ZONES) {
    const verdict = await runChunks(me, set, verb, sel);
    if (verb === 'build' && verdict === 'ok') await afterBuild(me);
    return;
  }
  if (set === 'base' && verb === 'purge' && ids.length > M.MAX_ZONES) return void await purgeChunks(me, sel);
  await settle(me, await launch(set, verb, dry ? {
    ...args,
    dry: true
  } : args, ids, dry, args), true);
  if (set === 'base' && verb === 'build') await afterBuild(me);
}
/** SOG-0914 : à la fin d'une construction RÉUSSIE de la base (le geste « Construire »), la lecture des limites VATSIM (vatsim.js) ; rien après un échec, un arrêt ou un autre écran. */
export async function afterBuild(me) {
  if (S === me && S.lastOp?.set === 'base' && S.lastOp.verb === 'build' && S.lastOp.out?.kind === 'done') await readVatsimAfterBuild(me);
}
/** Un verbe de la base sur plus de 60 zones : des tranches de 60 au plus, construites ou téléchargées l'une après l'autre (le lanceur tient UN travail à la fois : la suivante part à la fin de la précédente). Les zones sont indépendantes (SOG-0180) : une tranche en échec (ou en échec partiel)
 *  ne retient pas les suivantes, ses zones sont des lignes avec leur raison ; seuls un arrêt demandé, une interruption ou un motif propre à tout le travail (M.chunkVerdict : 'stop') arrêtent. `sel` : la sélection (ids, personal) ; rend 'ok' | 'stop' ('failed' des tranches se rend 'ok' : le bilan dit
 *  les échecs ; la fin la plus grave, ou celle de la dernière tranche, reste dans S.lastOp). */
export async function runChunks(me, set, verb, sel) {
  const parts = M.chunksOf(sel.ids);
  let verdict = 'ok',
    worst = null;
  for (let i = 0; i < parts.length && verdict === 'ok'; i++) {
    S.chunk = parts.length > 1 ? {
      i: i + 1,
      n: parts.length
    } : null;
    S.lastOp = null;
    await settle(me, await launch(set, verb, M.setArgs(set, verb, {
      ...sel,
      ids: parts[i]
    }), parts[i]), true);
    if (S !== me) return 'stop';
    verdict = S.lastOp ? M.chunkVerdict(verb, S.lastOp.out) : 'stop';
    if (verdict === 'stop' || verdict === 'failed' && !worst) worst = S.lastOp;
    if (verdict === 'failed') verdict = 'ok'; // la tranche suivante part
  }
  S.chunk = null;
  if (worst) S.lastOp = worst;
  renderBuild();
  return verdict;
}
/** « Relire tous les pays (n) » (SOG-0568) : les pays à jour dont une relecture apporterait quelque chose sont reconstruits d'un seul travail du lanceur (une seule instance de navigateur, aucun téléchargement), tranche par tranche au-delà
 *  de 60 ; jamais lancé tout seul. La page dit « Relecture » en tête de la marche (S.reread). Rien si moins de deux pays, ou si une autre opération tient le lanceur. */
export async function rereadAll() {
  const me = S,
    ids = M.rereadIds(S.status, S.d?.cov?.ids || []);
  if (ids.length < 2 || gateOf('base', Math.min(ids.length, M.MAX_ZONES)).verbs.build.disabled) return;
  S.reread = true;
  try {
    await runChunks(me, 'base', 'build', {
      ids,
      personal: selectionOf(ids).personal
    });
  } finally {
    if (S === me) S.reread = false;
  }
  if (S === me) renderBuild();
}
/** La purge de la base sur plus de 60 zones (SOG-0071 temps 3) : le plan à blanc de chaque tranche de 60 au plus, l'un après l'autre (le lanceur tient UN travail à la fois), puis UNE question qui somme les
 *  plans (les fichiers, la taille, les zones, les avertissements) et, si oui, les purges réelles tranche par tranche (runChunks). Un plan qui ne finit pas bien (échec, arrêt) s'arrête là et se dit comme
 *  celui d'une purge simple ; rien n'est retiré sans la réponse. `sel` : la sélection (ids). */
async function purgeChunks(me, sel) {
  const parts = M.chunksOf(sel.ids);
  S.planSink = [];
  try {
    for (let i = 0; i < parts.length && S.planSink.length === i; i++) {
      S.chunk = {
        i: i + 1,
        n: parts.length,
        purge: true
      };
      const args = M.setArgs('base', 'purge', {
        ...sel,
        ids: parts[i]
      });
      await settle(me, await launch('base', 'purge', {
        ...args,
        dry: true
      }, parts[i], true, args), true);
      if (S !== me) return;
    }
  } finally {
    if (S === me) S.chunk = null;
  }
  const plans = S.planSink;
  S.planSink = null;
  if (S !== me || plans.length < parts.length) return renderBuild(); // un plan arrêté ou échoué a déjà été dit
  const out = M.mergePurge(plans),
    ask = !out.nothing,
    sm = ask ? null : purgeSummary(out, true);
  return finishPlan(me, {
    cancelled: false,
    result: ask ? null : {
      set: 'base',
      verb: 'purge',
      out,
      nothing: true
    },
    note: sm && [sm.text, ...sm.notes].join(' · '),
    level: sm?.level,
    question: ask ? `${purgeAsk(out, 'base')} ${tt(TX.purgeChunksAsk, { n: sel.ids.length, k: parts.length, z: M.MAX_ZONES })}` : '',
    ok: tt(TX.purge),
    go: async yes => {
      if (yes) await runChunks(me, 'base', 'purge', sel);
    }
  });
}
/** « Prendre le fichier téléchargé » : le plan d'abord (base/pickup à blanc, dry envoyé explicitement), dont la fin pose la question puis la prise réelle. `zonesAttr` :
 *  les zones des sources du résultat d'un téléchargement (séparées par des virgules), sinon les zones cochées. Rien ne part si le bouton est gris. */
export async function startPickup(zonesAttr) {
  const me = S,
    known = new Set(S.d?.cov?.ids || []),
    zones = zonesAttr ? zonesAttr.split(',').filter(z => known.has(z)) : buildZones().ticked;
  if (!zones.length || gateOf('base', zones.length, [M.PICKUP.verb]).verbs[M.PICKUP.verb].disabled) return;
  const personal = selection('base')
    .personal; // la case « personnel » (SOG-0150) : sans elle le lanceur ne dit pas ce qui est là sans être lu
  await settle(me, await launch('base', M.PICKUP.verb, {
    zones,
    personal,
    dry: true
  }, zones, true, {
    zones,
    personal
  }), true);
}
/** Fin du plan d'une prise (jamais journalisé) : rien à prendre, ou aucun zip dont le nom soit dans la règle (un zip hors de la règle est dit mais jamais lancé : le lanceur prendrait « le plus récent » sans
 *  contrôle), on le dit sans question ; sinon UNE question (les zips trouvés, ce qui manque, où vont les fichiers) et, si oui, la prise réelle (dry false) sur les zones et les zips du plan montré, jamais
 *  relu. Un plan arrêté ne pose aucune question. */
async function endPickupPlan(me, final) {
  const out = M.setOutcome('base', M.PICKUP.verb, final).out,
    split = M.pickupSplit(out.taken),
    // openAIP (SOG-0027) : le plan montre `shown.openaip`, renvoyé tel quel à la prise réelle ; sans lui, rien d'openAIP n'est pris (le lanceur refuserait « not-shown »)
    oa = M.openaipShown(final?.result),
    oaTaken = out.taken.filter(t => t.source === M.OPENAIP),
    shown = {
      ...out,
      taken: [...split.ready, ...(oa ? oaTaken : [])],
      blocked: split.blocked
    },
    ask = out.kind !== 'cancelled' && out.taken.length > 0 && (split.ready.length > 0 || !!oa && oaTaken.length > 0),
    res = out.taken.length ? {
      ...shown,
      kind: 'blocked'
    } : out,
    sm = ask ? null : pickupSummary(res);
  setZoneMsgs(S.ids, ask ? {
      kind: 'done',
      taken: [],
      missing: [],
      failed: [],
      unread: [],
      skipped: [],
      blocked: [],
      inPlace: []
    } :
    res
  ); // le plan ne trouve rien ou refuse : la ligne de la zone le dit (le bilan du haut d'écran n'est pas sous les yeux) ; une question posée efface ce qu'elle remplace
  if (ask) {
    S.pickupBlocked = split.blocked;
    S.pickupPlan = {
      personal: selection('base').personal,
      zones: [...new Set([...split.zones, ...(oa ? split.openaip : [])])],
      zips: {
        ...split.zips,
        ...(oa ? {
          [M.OPENAIP]: oa
        } : {})
      }
    }; // le plan montré : la prise réelle n'envoie que ces zips (nom et taille), jamais un plan relu ; le lanceur refuse la source dont le zip a changé entre-temps
  }
  return finishPlan(me, {
    cancelled: out.kind === 'cancelled',
    result: ask ? null : {
      set: 'base',
      verb: M.PICKUP.verb,
      out: res
    },
    note: sm?.text,
    level: sm?.level,
    question: ask ? pickupAsk(shown) : '',
    ok: tt(TX.pickup),
    go: async yes => {
      const plan = S.pickupPlan;
      S.pickupPlan = null;
      if (yes && plan) await settle(me, await launch('base', M.PICKUP.verb, {
        zones: plan.zones,
        personal: plan.personal,
        dry: false,
        zips: plan.zips
      }, plan.zones), true);
    }
  });
}
