// V3 data — la fiche d'une source prise PAR GESTE avec l'accès EAD Basic de l'utilisateur (la Lituanie : le site de l'éditeur refuse, les documents viennent de l'EAD ; SOG-0745, 1er déc. 2026), sur le verbe
// base/ead (tools/regen/base_ead.py : AeroDB) — AUCUN verbe nouveau, rien dans tools/. La règle de l'ergonome : un cinquième régime, `ead`, tiré de la voie d'entrée `ead` SEULE ; la fiche n'a aucun dépôt
// (ni zone de dépôt, ni « fichiers à prendre », ni « Où : ») ; le compte des documents est dit AVANT le geste (base/ead status : « {n} documents seront lus avec votre accès EAD. »), puis le bouton « Lire avec
// l'EAD » ; jamais dans « Tout mettre à jour » ; la page ne montre et ne demande JAMAIS un identifiant : un refus `no-credentials` est dit et mène au panneau existant (« Clés d'API de la compagnie ») ; après
// la lecture, l'état vient du jeu installé (la ligne du cycle : set.inForce) : « Pages prises par EAD le {dep}. Dernier amendement lu : {amd}. ».
//
// API : isEad(id) (le régime), eadHtml(id, zone, item) (le bloc de la fiche), wantEad(zone) (lit le compte des documents des sources EAD de la zone ouverte), eadGesture(btn) (« Lire avec l'EAD », « Arrêter »).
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
const SOURCE = /^[a-z][a-z0-9_]{1,23}$/;
/** Les refus que la page sait dire (la liste fermée de AeroDB : base_upload) ; tout autre code est « la lecture a échoué ». */
const WHY = Object.freeze(['library-unavailable', 'country-or-section-unavailable', 'missing-or-ambiguous-documents',
  'document-unavailable-or-invalid', 'merge-pending', 'failed'
]);
/** L'état de la lecture EAD de l'écran monté : `plan` (le compte des documents, par source), `msg` (ce que le dernier geste a dit), `job` (le geste en cours), `asked` (les sources dont le compte est demandé). */
const E = () => S.ead ||= {
  plan: new Map(),
  msg: new Map(),
  job: null,
  asked: new Set(),
  points: new Map()
};
/** Cette source est-elle prise par le geste EAD ? (la voie d'entrée `ead` seule de l'index généré : jamais un nom d'État écrit ici) */
export const isEad = id => M.isEadSource(id);
const int = v => Number.isInteger(v) && v >= 0 && v < 1e6 ? v : null;
const dayText = iso => M.dateText(String(iso).slice(0, 10), lang()) || String(iso);
/** Le jeu installé d'après la ligne du cycle de la source (`set.inForce` : le jour des pages prises, le dernier amendement) ; null sans. */
const installedOf = item => {
  const s = item?.set?.inForce;
  return s && s.deposited ? {
    dep: s.deposited,
    amd: s.effective || s.amendment || ''
  } : null;
};
/** Le bloc de la fiche : l'état du jeu installé, le compte avant le geste, le bouton (ou son avancement), ce que le dernier geste a dit. */
export function eadHtml(id, zone, item) {
  const e = E(),
    job = e.job?.source === id ? e.job : null,
    n = e.plan.get(id),
    msg = e.msg.get(id),
    inst = installedOf(item),
    pts = e.points.get(id),
    idle = !busyNow() && !!S.ctx.launcher;
  return `<div class="d-hand d-ead" data-ead="${esc(id)}" data-ead-state="${job ? 'running' : msg?.level === 'err' ? 'refused' : inst ? 'done' : 'idle'}">${inst ? `
    <p data-ead-installed>${esc(tt(TX.ead.state, { dep: dayText(inst.dep), amd: inst.amd ? dayText(inst.amd) : '—' }))}</p>` : ''}${pts != null ? `
    <p class="f-muted" data-ead-points>${esc(tt(TX.ead.points, { n: pts }))}</p>` : ''}${n ? `
    <p class="f-muted" data-ead-count>${esc(tt(n === 1 ? TX.ead.countOne : TX.ead.count, { n }))}</p>` : ''}${job ? `
    <p class="d-zact" data-ead-running><span>${esc(tt(TX.ead.running))}</span> <button type="button" data-act="ead-stop" data-source="${esc(id)}">${esc(tt(TX.col.stop))}</button></p>` : `
    <p class="d-zact"><button type="button" data-act="ead-take" data-source="${esc(id)}" data-zone="${esc(zone)}"${idle ? '' : ' disabled'}>${esc(tt(TX.ead.read))}</button></p>`}${msg ? `
    <div class="f-muted d-zmsg" data-ead-msg data-level="${esc(msg.level)}">${msg.lines.map(l => `<p data-line>${l}</p>`).join('')}</div>` : ''}</div>`;
}
/** Une phrase du dernier geste (déjà échappée : une ligne peut porter le lien du panneau des clés). */
const say = (id, level, lines) => E().msg.set(id, {
  level,
  lines: lines.slice(0, 4)
});
/** Lit le compte des documents d'une source (`status` : { ok, source, zone, n }), une fois par montage et par source ; un poste occupé ou sans lanceur : rien n'est demandé. */
async function readPlan(id) {
  const me = S;
  if (!S.ctx.launcher || !SOURCE.test(id) || E().asked.has(id) || busyNow()) return;
  E().asked.add(id);
  let final = null;
  try {
    final = await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'base',
      verb: 'ead',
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
  const r = final?.state === 'done' ? final.result : null,
    n = r?.ok === true ? int(r.n) : null;
  if (n === null) {
    E().asked.delete(id); // rien de lisible (poste occupé, verbe absent) : on redemandera au prochain dessin
    return;
  }
  E().plan.set(id, n);
  renderBuild();
}
/** Après un dessin : les sources EAD de la zone dont la fiche est ouverte, dont le compte n'est pas encore lu (l'index généré dit lesquelles : aucun nom écrit ici). */
export function wantEad(zone) {
  if (!S?.cw || !S.ctx.launcher) return;
  for (const s of sourcesIndex()) {
    if (s.zone === zone && s.intake.length === 1 && s.intake[0] === 'ead' && !E().asked.has(s.id)) readPlan(s.id);
  }
}
/** Ce que la lecture a rendu : { kind: 'ok', points } | { kind: 'cancelled' } | { kind: 'refused', code } ; null quand rien n'est lisible. */
function outcomeOf(final) {
  if (!final) return null;
  if (final.state === 'cancelled') return {
    kind: 'cancelled'
  };
  const r = final.state === 'done' ? final.result : null;
  if (!r || typeof r !== 'object') return null;
  if (r.cancelled === true) return {
    kind: 'cancelled'
  };
  if (r.ok === true) return {
    kind: 'ok',
    points: int(r.points)
  };
  if (r.ok === false) return {
    kind: 'refused',
    code: String(r.code || r.reason || '').slice(0, 60)
  };
  return null;
}
/** « Lire avec l'EAD » : un geste, jamais une prise silencieuse ; une lecture réussie relit la fiche (le jeu installé, sa ligne). */
async function take(id, zone) {
  const me = S,
    e = E(),
    ctrl = new AbortController();
  if (e.job || busyNow() || !S.ctx.launcher || !SOURCE.test(id)) return;
  e.job = {
    source: id,
    ctrl
  };
  e.msg.delete(id);
  e.points.delete(id);
  S.ctx.dismissNote?.(`ead:${id}`); // un refus du geste d'avant (notification et ligne) se ferme dès le geste suivant
  renderBuild();
  let final = null;
  try {
    final = await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'base',
      verb: 'ead',
      args: {
        source: id,
        action: 'take'
      }
    }, {
      onProgress: () => {},
      signal: ctrl.signal
    }));
  } catch {
    final = null;
  }
  if (S !== me) return;
  e.job = null;
  const out = outcomeOf(final);
  if (!out) say(id, 'err', [esc(tt(TX.ead.refused, {
    r: tt(TX.ead.why.failed)
  }))]);
  else if (out.kind === 'ok') {
    if (out.points !== null) e.points.set(id, out.points);
    say(id, 'ok', [esc(tt(TX.ead.done))]);
  } else if (out.kind === 'cancelled') say(id, 'warn', [esc(tt(TX.ead.cancelled))]);
  else if (out.code === 'no-credentials') say(id, 'err', [`${esc(tt(TX.ead.noCredentials))} <a data-ead-keys href="#settings?card=admin">→ ${esc(tt(TX.ead.keys))}</a>`]);
  else say(id, 'err', [esc(tt(TX.ead.refused, {
    r: tt(TX.ead.why[WHY.includes(out.code) ? out.code : 'failed'])
  }))]);
  // UNE note par geste (la clé : la même note remplace la précédente, un refus ne reste jamais sous une lecture réussie) ; l'état des pays se relit toujours (SOG-0745 : l'état du haut dit « à reconstruire » une fois le jeu posé)
  S.ctx.notify(e.msg.get(id)?.lines[0]?.replace(/<[^>]*>/g, '') || '', out?.kind === 'ok' ? 'ok' : out?.kind === 'cancelled' ? 'warn' :
    'err', {
      key: `ead:${id}`
    });
  forgetReads(false, true);
  renderBuild();
  // le jeu est posé : la construction du pays suit si l'usage personnel est coché pour cette source (comme le PDF de la Belgique et la collection de la Finlande) ; sinon l'état du haut le dit et « Mettre à jour » se rallume
  if (out?.kind === 'ok' && selectionOf([zone]).personal.includes(id)) return buildOwn(zone);
}
/** Un geste du bloc : « Lire avec l'EAD », « Arrêter » ; rien ne part si le poste est occupé. */
export function eadGesture(btn) {
  const id = btn.dataset.source || '',
    act = btn.dataset.act;
  if (!SOURCE.test(id) || !isEad(id)) return;
  if (act === 'ead-stop') return void E().job?.ctrl.abort();
  if (act === 'ead-take') return take(id, btn.dataset.zone || '');
}
