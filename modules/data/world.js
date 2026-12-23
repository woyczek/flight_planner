// V3 data — la ligne « Synoptique monde (GFS) » du groupe Météo (SPEC § 5.11, SOG-0138) : l'état de la publication que le lanceur tient (weather/world { action: 'status' } : le run, l'âge, le poids, sans réseau) et « Construire » (le même travail, `build` : environ 2 minutes la première fois, 13 s
// quand le run est déjà là). La publication est LOCALE au poste (data/weather/world/) : jamais synchronisée ni commitée, la ligne le dit. Même gabarit que les autres jeux (résumé, pastille, détail replié) ; ne calcule aucune prévision : le lanceur l'a faite.
import * as M from './model.js';
import {
  TX
} from './texts.js';
import {
  greyReasonHtml
} from './busy.js';
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne bouge ni le défilement ni la frappe
import {
  busyNow,
  esc,
  kind,
  lang,
  ROUTE,
  runText,
  S,
  tt,
  withSaid
} from './state.js';
import {
  renderBuild
} from './panels.js';

/** L'état de la ligne au montage : aucune phase, ni état lu, ni fin. */
export const worldInit = () => ({
  phase: null, // null | 'reading' | 'running'
  step: '',
  status: null, // la dernière publication lue : M.worldOf
  result: null, // la dernière fin d'une construction : { kind: 'done' | 'kept' | 'failed' | 'refused', ... }
  read: false // l'état a été demandé à l'ouverture
});
/** L'état du bouton : le lanceur du poste, rien d'autre en cours (la nôtre comprise), le lanceur qui connaît weather/world. */
export function worldGate() {
  const reason = !S.ctx.launcher ? 'no-launcher' : S.world.phase || busyNow() ? 'busy' : !S.known.includes(M.WORLD_JOB.key) ?
    'unknown-verb' : M.worldGap(S.world.status, Date.now()) ? 'gap' :
    ''; // « gap » : une lecture vient de partir, le lanceur refuserait un départ avant dix minutes (SOG-0666)
  return {
    disabled: !!reason,
    reason
  };
}
/** Lance le travail du lanceur (regen/job) pour une action et le suit ; rend la vue finale ou la réponse d'un refus. */
function runJob(action, ctrl) {
  return S.ctx.launcher.job(ROUTE, {
    set: M.WORLD_JOB.set,
    verb: M.WORLD_JOB.verb,
    why: 'update-data', // SOG-0916 b (c)
    args: {
      action
    }
  }, {
    onProgress: v => {
      S.world.step = typeof v?.step === 'string' ? v.step.replace(/[\p{Cc}]/gu, ' ').slice(0, 120) : '';
      S.world.resumedNow = M.worldResumed(v);
      renderWorld();
    },
    signal: ctrl.signal
  });
}
/** Lit l'état de la publication (action « status », sans réseau) à l'ouverture et quand on le demande ; silencieux si le lanceur ne répond pas ou est occupé. */
export async function readWorld() {
  const me = S;
  if (!S.ctx.launcher || !S.known.includes(M.WORLD_JOB.key) || S.world.phase || busyNow()) return;
  S.world.phase = 'reading';
  renderWorld(); // le bouton est gris pendant la lecture
  const final = await runJob('status', new AbortController());
  if (S !== me) return;
  if (S.world.phase === 'reading') S.world.phase = null; // la marche retrouvée (worldView) pendant la lecture n'est pas effacée
  const w = M.worldOf(final);
  if (w) S.world.status = w;
  renderWorld();
}
/** Ce que dit le résumé de la ligne : « run 10 nov. 06:00Z · 25 étapes · 17,1 Mo · construit il y a 3 h ». */
function metaText() {
  const w = S.world.status;
  if (!w || !w.exists) return w?.partial ? `${tt(TX.world.none)} · ${tt(TX.world.partial, { k: w.partial.have, n: w.partial.of })}` : tt(TX.world.none);
  const parts = [tt(TX.world.run, {
    r: runText(w.run) || tt(TX.noDate)
  })];
  if (w.steps !== null) parts.push(tt(TX.world.steps, {
    n: w.steps
  }));
  if (w.bytes !== null) parts.push(M.fmtBytes(w.bytes, lang()));
  const h = M.worldAgeHours(w, S.now ?? Date.now());
  if (h !== null) parts.push(tt(h === 0 ? TX.world.ageNow : TX.world.age, {
    n: h
  }));
  if (w.partial) parts.push(tt(TX.world.partial, {
    k: w.partial.have,
    n: w.partial.of
  }));
  return parts.join(' · ');
}
/** SOG-0525 : la cause de la dernière lecture ratée que le lanceur a gardée : « Dernière lecture ratée il y a 7 min : La construction a échoué… (code 503) Adresse essayée : nomads.ncep.noaa.gov » (ALPHA 7 : le motif fermé, le code et l'hôte de la table fermée, jamais le texte de l'outil) ; rien si elle a réussi ou si le lanceur n'en dit rien. */
function lastHtml() {
  const l = S.world.status?.last;
  if (!l || l.ok || !l.reason) return '';
  const a = M.ago(l.at, S.now ?? Date.now()),
    when = a ? tt(a.unit === 'h' ? TX.world.agoH : TX.world.agoMin, {
      n: a.n
    }) : '',
    why = tt(M.own(TX.world.why, l.reason) || TX.world.why.failed);
  return `<p class="f-warn" data-world-last>${esc(tt(TX.world.last, { when, why }))}${l.http ? ` ${esc(tt(TX.world.lastCode, { s: l.http }))}` : ''}${l.host ? ` <span class="f-muted">${esc(tt(TX.world.lastAddr, { a: l.host }))}</span>` : ''}</p>`;
}
/** SOG-0525 (3) : ce que le lanceur fait lui-même : tenir le synoptique à jour ; l'heure de sa prochaine tentative (publication en retard) ou de son prochain regard (à jour) ; rien si le lanceur ne le dit pas. */
/** SOG-0666 : pendant l'attente de dix minutes entre deux lectures, PAS de bouton (il serait refusé) et UNE ligne : « Lecture lancée à 14:02. Nouvelle demande possible à 14:12. » ; l'écran se redessine à l'heure dite. */
function gapHtml() {
  const g = M.worldGap(S.world.status, Date.now());
  if (!g) return '';
  clearTimeout(S.world.gapT);
  S.world.gapT = setTimeout(() => S && renderWorld(), Math.max(1000, g.until - Date.now() + 1000));
  return `<p class="f-muted" data-world-gap>${esc(tt(TX.world.gapLine, { t: M.clockOf(g.started), u: M.clockOf(g.until) }))}</p>`;
}

/** La météo du monde est prise À LA DEMANDE (l'utilisateur, 24 déc. 2026 : « au plus toutes les 6 h ») : l'écran Météo la demande à son affichage, le lanceur borne seul. La ligne le dit, une phrase fixe : plus d'heure de « prochaine lecture » (le lanceur ne lit plus jamais seul). Le mot de l'écran est celui de l'onglet Météo (TX.world.screenName). */
function demandHtml() {
  return `<p class="f-muted" data-world-demand>${esc(tt(TX.world.demand, { screen: tt(TX.world.screenName) }))}</p>`;
}
/** La fin d'une construction en phrases : ce qu'elle a publié, ou la raison de l'échec. */
function resultHtml() {
  const r = S.world.result;
  if (!r) return '';
  const head = r.kind === 'done' ? tt(TX.world.done, {
    r: runText(r.run) || tt(TX.noDate),
    n: r.steps ?? '?',
    s: r.bytes !== null ? M.fmtBytes(r.bytes, lang()) : '?',
    t: r.seconds ?? '?'
  }) + (r.kept ? ` ${tt(TX.world.kept)}` : '') + (r.resumed ? ` ${tt(TX.world.resumed, { k: r.resumed, n: r.of ?? r.steps ?? '?' })}` : '') : r.kind === 'refused' ? r.key === 'offline' && r.said ? r.said : tt(r
    .key === 'tooSoon' ? TX.world.tooSoon : TX
    .refused[r.key] || TX.refused.failed, {
      n: r.wait,
      t: M.lastStartClock(r.wait, r.at ?? Date.now()),
      u: M.clockOf((r.at ?? Date.now()) + (r.wait ?? 0) * 1000)
    }) : tt(M.own(TX.world.why, r.reason) || TX.world.why.failed);
  return `<div data-world-result data-result="${esc(r.kind)}"><p${r.kind === 'done' ? '' : ' class="f-warn"'}><b>${esc(head)}</b></p></div>`;
}
/** Le détail replié : où la publication vit (locale au poste), d'où viennent les données, le bouton et sa raison, la marche ou la fin. */
function bodyHtml() {
  const gate = worldGate(),
    r = S.world;
  return `<p class="f-muted" data-world-hint>${esc(tt(TX.world.hint))}</p><p class="f-muted" data-world-local>${esc(tt(TX.world.local))}</p>
    ${lastHtml()}
    ${gate.reason === 'gap' ? gapHtml() : demandHtml()}
    ${gate.reason === 'gap' ? '' : `<p><button type="button" data-verb="world-build"${gate.disabled ? ' disabled' : ''}>${esc(tt(TX.world.build))}</button></p>`}
    ${gate.reason && gate.reason !== 'gap' && !r.phase ? `<p class="f-muted" data-reason="${gate.reason}">${greyReasonHtml(gate.reason)}</p>` : ''}
    ${r.phase === 'running' ? `<div data-world-running><span>${esc(r.step || tt(TX.world.running))}</span>${r.resumedNow ? `<span class="f-muted" data-world-resumed>${esc(tt(TX.world.resumed, { k: r.resumedNow.have, n: r.resumedNow.of }))}</span>` : ''}<div class="d-bar" role="progressbar" data-indeterminate><i></i></div></div>` : resultHtml()}`;
}
/** La ligne : le même gabarit que les autres jeux. */
export function worldRowHtml() {
  if (!S.world) return '';
  const st = M.worldState(S.world.status, S.now ?? Date.now()),
    pill = `<span class="f-badge"${kind(st.level)} data-pill>${esc(tt(TX.world.state[st.state]))}</span>`,
    open = S.world.phase === 'running' || !!S.world.result || !!lastHtml();
  return `<details class="f-card" data-set="world" data-status="used" data-phase="${esc(S.world.phase || '')}" data-state="${esc(st.state)}"${open ? ' open' : ''}>
    <summary><span class="d-sum"><b>${esc(tt(TX.world.name))}</b><span class="f-muted" data-world-meta>${esc(metaText())}</span></span>${pill}</summary>${bodyHtml()}</details>`;
}
/** Redessine la ligne seule ; l'état ouvert ou replié laissé à la main est gardé hors d'une marche ou d'une fin. */
export function renderWorld() {
  const el = S?.body?.querySelector('[data-set="world"]');
  if (!el) return;
  const was = el.open;
  keepScroll(S.body, () => {
    const t = document.createElement('template');
    t.innerHTML = worldRowHtml();
    const fresh = t.content.firstElementChild;
    if (!fresh) return;
    if (!S.world.phase && !S.world.result) fresh.open = was;
    el.replaceWith(fresh);
  });
}
/** « Construire » : le travail du lanceur (action build), suivi par ses vues ; la fin dit ce qui est publié ou pourquoi rien ne l'est ; l'état est celui de la fin (la publication qu'elle rend). */
export async function startWorld() {
  const me = S;
  if (worldGate().disabled) return;
  S.world = {
    ...S.world,
    phase: 'running',
    step: '',
    result: null
  };
  renderBuild();
  renderWorld();
  const final = await runJob('build', new AbortController());
  return worldEnd(me, final);
}
/** SOG-0429 : le travail du lanceur est le synoptique monde et il tourne (la page est revenue, ou rechargée) : la ligne le retrouve — la marche, son avancement, la reprise dite — comme les autres jeux. */
export function worldView(me, v) {
  if (S !== me || !S.world || !M.isWorldView(v)) return;
  S.world.phase = 'running';
  S.world.result = null;
  S.world.step = typeof v.step === 'string' ? v.step.replace(/[\p{Cc}]/gu, ' ').slice(0, 120) : '';
  S.world.resumedNow = M.worldResumed(v);
  renderBuild();
  renderWorld();
}
/** La fin du travail (la construction lancée ici, ou celle que la page a retrouvée en revenant) : ce qui est publié, ou pourquoi rien ne l'est. Un suivi détaché (la page est partie) ne dit rien : le travail continue. */
export async function worldEnd(me, final) {
  if (S !== me || final?.detached) return;
  S.world.step = '';
  S.world.resumedNow = null;
  S.world.phase = null;
  const w = M.worldOf(final);
  if (!final?.state) {
    const f = M.refusal(await withSaid(final));
    if (S !== me) return;
    S.world.result = {
      kind: 'refused',
      key: f.key,
      wait: f.wait,
      said: f.said, // la phrase du cadre d'un lanceur sans réponse, dite à l'instant de l'échec
      at: Date.now() // l'instant du refus : les heures dites ne glissent pas à chaque dessin
    };
    S.ctx.notify(f.key === 'offline' && f.said ? f.said : tt(f.key === 'tooSoon' ? TX.world.tooSoon : TX.refused[f.key] || TX.refused
      .failed, {
        n: f.wait,
        t: M.lastStartClock(f.wait, S.world.result.at),
        u: M.clockOf(S.world.result.at + (f.wait ?? 0) * 1000)
      }), 'err');
  } else if (w?.ok) {
    S.world.status = w;
    S.world.result = {
      kind: 'done',
      ...w
    };
    S.ctx.notify(tt(TX.world.done, {
      r: runText(w.run) || tt(TX.noDate),
      n: w.steps ?? '?',
      s: w.bytes !== null ? M.fmtBytes(w.bytes, lang()) : '?',
      t: w.seconds ?? '?'
    }), 'ok');
  } else {
    S.world.result = {
      kind: 'failed',
      reason: w?.reason || 'failed'
    };
    S.ctx.notify(tt(M.own(TX.world.why, w?.reason) || TX.world.why.failed), 'err');
  }
  renderBuild();
  renderWorld();
  if (!w?.ok) readWorld(); // une interruption a gardé ses échéances : la ligne le dit (« interrompue : 14 échéances sur 25 gardées »)
}
