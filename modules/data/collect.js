// V3 data — l'écran de collecte d'une source dont l'ENR 3.2 tient en plusieurs PDF (la Finlande ; SOG-0741, 1er déc. 2026), sur le verbe base/collect (tools/regen/base_collect.py) et l'envoi ordinaire (base/upload) :
// les PDF sont choisis un ou plusieurs à la fois, chacun est mis EN RÉSERVE par le lanceur (rien n'est converti ni installé), l'écran dit le nombre et les NOMS des voies lues et, tout de suite, les voies que le poste a aujourd'hui
// et que la collection n'a pas ; puis l'utilisateur DÉCLARE la collection complète (« Installer cette collection ») : le lanceur choisit par voie le PDF le plus récent qui n'est pas postérieur à aujourd'hui, nomme ceux qu'il
// remplace et ceux qui ne sont pas encore en vigueur (non installés), installe le jeu d'un seul bloc ; « Vider la réserve » la remet à zéro. Le poste ne prouve jamais la complétude : l'écran le dit, et le redit après un
// rechargement (l'état installé vient du lanceur : base/collect status). UN mot partout : « PDF ». UNE notification par geste de choix, jamais une par PDF ; les seuls refus sont listés sous « Ajouter des PDF… », nommés, avec leur cause.
// Quelles sources sont des collections ? Celles à qui le lanceur répond `collection: true` à `status` (leur profil) : aucun nom d'État n'est écrit ici ; la page ne le demande qu'aux sources à PDF de la zone ouverte.
//
// API : isCollection(id), collectHtml(id, zone) (le bloc de la fiche), wantCollect(zone) (lit l'état de la réserve des sources à PDF de la zone ouverte), stagedPiece(body) (un PDF reçu : l'envoi le dit ici),
//       collectGesture(btn) (« Installer », « Vider », « Arrêter »), pickCollect(zone, files, id) (plusieurs PDF choisis : un par un).
import * as M from './model.js';
import {
  TX
} from './texts.js';
import {
  busyNow,
  esc,
  lang,
  S,
  serial,
  tt
} from './state.js';
import {
  startUpload,
  uploadHtml,
  zoneUploadOff
} from './upload.js';
import {
  sourcesIndex
} from './sources_index.js';
import {
  forgetReads
} from './countries.js';
import {
  renderBuild,
  selectionOf
} from './panels.js';
import {
  buildOwn
} from './follow.js';

const ROUTE = 'regen/job';
const EMPTY = Object.freeze({
  collection: true,
  pieces: 0,
  bytes: 0,
  routes: [],
  known: [],
  installed: null
});
/** L'état de la collecte de l'écran monté : `src` (la réserve lue, par source), `msg` (ce que le dernier geste d'installation ou de vidage a dit), `refused` (les PDF refusés du dernier choix), `job` (l'assemblage ou le vidage en cours),
 *  `asked`, `tries` (les lectures de l'état), `batch` (le choix en cours : ce qui est reçu et refusé, dit une seule fois à la fin). */
const C = () => S.collect ||= {
  src: new Map(),
  msg: new Map(),
  refused: new Map(),
  job: null,
  asked: new Set(),
  tries: new Map(),
  batch: null
};
/** Cette source est-elle une collection (le lanceur l'a dit) ? */
export const isCollection = id => C().src.get(id)?.collection === true;
const SOURCE = /^[a-z][a-z0-9_]{1,23}$/;
const dayText = iso => M.dateText(String(iso).slice(0, 10), lang()) || String(iso);
const say = (id, level, lines) => C().msg.set(id, {
  level,
  lines: lines.slice(0, 40)
});
/** Le nom d'un PDF choisi par le pilote est un texte tiers : affiché tel quel (échappé), coupé à 40 signes avec « … ». */
const shortName = n => {
  const t = String(n ?? '?').replace(/[\p{Cc}\p{Zl}\p{Zp}]/gu, ' ').trim() || '?';
  return t.length > 40 ? t.slice(0, 40) + '…' : t;
};
const colon = () => lang() === 'fr' ? ' : ' : ': ';
const sentence = (key, vars = {}) => tt(TX.col[key], Object.fromEntries(Object.entries(vars).map(([k, v]) => [k, ['date', 'ancien',
  'nouveau'
].includes(k) ? dayText(v) : v])));
/** La phrase d'un refus de l'assemblage (la liste fermée de M.whyOf). */
const whyText = why => tt(why === 'directionUnread' ? TX.up.directionUnreadCol : why === 'mergePending' ? TX.up.why['merge-pending'] :
  why ===
  'disk' ? TX.up.why.disk : TX.col[why] || TX.col.failed);

/** Le bloc d'une source qui est une collection, à la place des gestes d'une source à la main : l'état installé (lu du lanceur, il survit au rechargement), le geste d'ajout et ses refus, la réserve (le nombre et les noms des voies lues),
 *  la comparaison avec ce que le poste a aujourd'hui, « Installer » et « Vider », ce que le dernier geste a dit. */
export function collectHtml(id, zone) {
  const c = C(),
    st = c.src.get(id) || EMPTY,
    job = c.job?.source === id ? c.job : null,
    off = zoneUploadOff(),
    idle = !busyNow() && !!S.ctx.launcher,
    msg = c.msg.get(id),
    refused = c.refused.get(id) || [],
    lack = st.pieces ? M.missingOf(st) : [],
    inst = st.installed;
  return `<div class="d-hand d-collect" data-hand="${esc(id)}" data-collect="${esc(id)}" data-collect-state="${job ? job.phase : st.pieces ? 'staged' : 'empty'}">${inst ? `
    <p data-collect-installed>${esc(tt(inst.verified ? TX.col.stateVerified : TX.col.state, { dep: dayText(inst.deposited), amd: dayText(inst.amendment), n: inst.routes ?? '?' }))}</p>` : ''}
    <p class="f-muted" data-collect-howto>${esc(tt(TX.col.howto))}</p>
    <p class="d-zact"><button type="button" data-act="zone-upload" data-zone="${esc(zone)}" data-source="${esc(id)}"${off ? ' disabled' : ''}>${esc(tt(TX.col.add))}</button></p>${uploadHtml(zone)}${refused.length ? `
    <ul class="f-muted d-crefused" data-collect-refused>${refused.map(r => `<li data-line>${esc(shortName(r.name))}${colon()}${esc(r.text)}</li>`).join('')}</ul>` : ''}
    <p data-collect-reserve>${esc(st.pieces ? tt(TX.col.reserve, { n: st.pieces, b: M.fmtBytes(st.bytes, lang()), r: st.routes.join(', ') || '…' }) : tt(TX.col.none))}</p>${lack.length ? `
    <p class="f-warn" data-collect-missing>${esc(tt(TX.col.missing, { r: lack.join(', ') }))}</p>` : ''}${st.pieces ? `
    <p class="f-muted" data-collect-declare>${esc(tt(TX.col.declare))}</p>
    <p class="d-zact"><button type="button" data-act="collect-install" data-source="${esc(id)}" data-zone="${esc(zone)}"${idle ? '' : ' disabled'}>${esc(tt(TX.col.install))}</button> <button type="button" class="d-link" data-act="collect-drop" data-source="${esc(id)}"${idle ? '' : ' disabled'}>${esc(tt(TX.col.drop))}</button></p>` : ''}${job?.phase === 'assembling' ? `
    <p class="d-zact" data-collect-running><span>${esc(tt(TX.col.running))}</span> <button type="button" data-act="collect-stop" data-source="${esc(id)}">${esc(tt(TX.col.stop))}</button></p>` : ''}${msg ? `
    <div class="f-muted d-zmsg" data-collect-msg data-level="${esc(msg.level)}">${msg.lines.map(l => `<p data-line>${esc(l)}</p>`).join('')}</div>` : ''}</div>`;
}
/** Lit la réserve d'une source (`status`) : une fois par montage et par source, et après chaque geste qui la change. Un lanceur absent, un poste occupé : rien n'est demandé (la lecture se refera au dessin suivant). */
async function readReserve(id, force = false) {
  const me = S;
  if (!S.ctx.launcher || !SOURCE.test(id) || (C().asked.has(id) && !force)) return;
  if (busyNow() && !C().job) return;
  C().asked.add(id);
  C().tries.set(id, (C().tries.get(id) || 0) + 1);
  let final = null;
  try {
    final = await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'base',
      verb: 'collect',
      why: 'update-data', // SOG-0916 b (c)
      args: {
        source: id,
        action: 'status'
      }
    }, {
      onProgress: () => {},
      signal: new AbortController().signal
    }));
  } catch {
    final = null; // jamais le texte de l'erreur
  }
  if (S !== me) return;
  const r = final?.state === 'done' ? M.reserveOf(final.result) : null;
  if (!r) {
    if (C().tries.get(id) < 3) C().asked.delete(
      id); // rien de lisible (poste occupé, lanceur ancien) : on redemandera, trois fois au plus par montage
    return;
  }
  C().src.set(id, r);
  renderBuild();
}
/** Après un dessin : les sources à PDF de la zone dont la fiche est ouverte, qu'on n'a pas encore interrogées (celles de l'index généré : jamais un nom écrit ici). */
export function wantCollect(zone) {
  if (!S?.cw || !S.ctx.launcher) return;
  for (const s of sourcesIndex()) {
    if (s.zone === zone && s.intake.includes('deposit-pdf') && !C().asked.has(s.id)) readReserve(s.id);
  }
}
/** Un PDF est arrivé en réserve (la réponse d'un envoi) : la réserve est mise à jour, le choix en cours le compte ; rien n'est dit ici (une notification à la fin du choix). Rend faux si la réponse n'est pas un PDF en réserve. */
export function stagedPiece(body) {
  const p = M.stagedOf(body);
  if (!p) return false;
  const c = C(),
    old = c.src.get(p.source) || EMPTY;
  c.src.set(p.source, {
    ...old,
    collection: true,
    pieces: p.pieces,
    bytes: p.known ? old.bytes : old.bytes + p.size,
    routes: p.routes
  });
  c.asked.add(p.source);
  if (c.batch) c.batch.received++;
  else S.ctx.notify(tt(TX.col.batch, {
    n: 1
  }), 'ok');
  return true;
}
/** Plusieurs PDF choisis à la fois : un par un, chacun mis en réserve, SANS notification par PDF ; un PDF qui passerait une borne n'est pas envoyé ; à la fin UNE notification (le compte), les refus listés sous le bouton, nommés,
 *  avec leur cause ; la réserve est relue pour des nombres exacts. */
export async function pickCollect(zone, files, id) {
  const me = S,
    c = C();
  c.msg.delete(id);
  c.refused.delete(id);
  const batch = c.batch = {
    received: 0,
    refused: []
  };
  for (const f of files.slice(0, M.COLLECT_LIMITS.pieces)) {
    if (S !== me) return;
    const gate = M.pieceGate(c.src.get(id), f.size);
    if (gate) {
      batch.refused.push({
        name: f.name,
        text: tt(TX.col[gate])
      });
      continue;
    }
    await startUpload(zone, f, id);
  }
  if (S !== me) return;
  c.batch = null;
  c.refused.set(id, batch.refused.slice(0, 120));
  S.ctx.notify(tt(!batch.refused.length ? TX.col.batch : batch.received ? TX.col.batchRefused : TX.col.noneReceived, {
    n: batch.received,
    r: batch.refused.length
  }), batch.refused.length ? 'warn' : 'ok');
  await readReserve(id, true);
  if (S === me) renderBuild();
}
/** « Installer cette collection » : l'assemblage, puis ce qu'il a dit ; une installation réussie enchaîne la construction du pays (comme le PDF de la Belgique). « Vider la réserve » : la réserve de cette source seule. */
async function run(id, zone, action) {
  const me = S,
    c = C(),
    ctrl = new AbortController();
  if (c.job || busyNow() || !S.ctx.launcher || !SOURCE.test(id)) return;
  c.job = {
    source: id,
    phase: action === 'assemble' ? 'assembling' : 'dropping',
    ctrl
  };
  c.msg.delete(id);
  c.refused.delete(id);
  renderBuild();
  let final = null;
  try {
    final = await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'base',
      verb: 'collect',
      why: 'update-data', // SOG-0916 b (c)
      args: {
        source: id,
        action
      }
    }, {
      onProgress: () => {},
      signal: ctrl.signal
    }));
  } catch {
    final = null;
  }
  if (S !== me) return;
  c.job = null;
  const out = M.installOf(final);
  if (!out) return renderBuild();
  if (out.kind === 'ok') {
    say(id, 'ok', M.lines(out).map(l => sentence(l.key, l.vars)));
    c.src.set(id, {
      ...(c.src.get(id) || EMPTY),
      pieces: 0,
      bytes: 0,
      routes: []
    });
  } else if (out.kind === 'dropped') {
    say(id, 'ok', [tt(TX.col.dropped, {
      n: out.n
    })]);
    c.src.set(id, {
      ...(c.src.get(id) || EMPTY),
      pieces: 0,
      bytes: 0,
      routes: []
    });
  } else say(id, out.kind === 'cancelled' ? 'warn' : 'err', [out.kind === 'cancelled' ? tt(TX.col.cancelled) : whyText(out.why)]);
  S.ctx.notify(c.msg.get(id)?.lines[0] || '', out.kind === 'ok' || out.kind === 'dropped' ? 'ok' : 'err');
  forgetReads(false, out.kind !==
    'ok'); // les fichiers ont bougé : la fiche relit ; sauf quand la construction suit (sa fin relit l'état)
  await readReserve(id, true); // le jeu installé (son état survit au rechargement) et la réserve, comme le lanceur les tient
  if (S !== me) return;
  if (out.kind === 'ok' && selectionOf([zone]).personal.includes(id)) {
    renderBuild();
    return buildOwn(zone); // le jeu est posé comme le PDF de l'ENR 3.2 de Belgique : la construction du pays suit
  }
  renderBuild();
}
/** Un geste du bloc : « Installer cette collection », « Vider la réserve », « Arrêter » ; rien ne part si le poste est occupé. */
export function collectGesture(btn) {
  const id = btn.dataset.source || '',
    act = btn.dataset.act;
  if (!SOURCE.test(id) || !isCollection(id)) return;
  if (act === 'collect-stop') return void C().job?.ctrl.abort();
  if (act === 'collect-install') return run(id, btn.dataset.zone || '', 'assemble');
  if (act === 'collect-drop') return run(id, '', 'drop');
}
