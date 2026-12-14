// V3 data — le PAQUET complet d'une source qui le prend sur le site de l'éditeur (les Pays-Bas, l'Estonie : lot E réseau, SOG-0746, 1er déc. 2026), sur le verbe base/package et son plan base/package-plan (tools/regen/base_package.py : AeroDB) — AUCUN
// verbe nouveau, rien dans tools/. Un régime de plus, `package`, tiré de la voie d'entrée { fetch, deposit-package } de l'index généré (jamais « autoFallback » : il laisserait croire à une prise automatique) ; OUVRIR UNE FICHE OU L'ÉCRAN NE FAIT
// AUCUNE REQUÊTE vers l'éditeur : seul un GESTE de mise à jour en fait.
// SOG-0746 AMENDÉ (le mot de l'utilisateur, 11 déc. 2026 : « zip: oui, vous pouvez télécharger automatiquement… aucune valeur ajoutée à faire prendre le fichier par l'utilisateur » ; la décision de l'ergonome, 13 déc. : pas de question, son oui
// est d'avoir appuyé sur « Mettre à jour » ; même mot pour « Mettre à jour ce pays » de la fiche, qui ne garde plus de geste manuel pour le paquet — le dépôt à la main reste la sortie de tous les refus) : « Mettre à jour » et « Mettre à jour ce pays »
// prennent le paquet complet des zones qui l'attendent par UNE seule fonction, `packageUpdate`, un pas de plus de la mise à jour (après le téléchargement et l'EAD, avant l'état final), jamais en tâche de fond ni à l'ouverture de l'écran. Elle LIT le plan
// (`base/package-plan`), dit le pays et le poids dès qu'il est connu et PART SANS ATTENDRE ; la même ligne porte l'avancement et « Annuler ce paquet » (qui ne coupe pas la mise à jour) ; une place insuffisante, une édition changée, un refus ou une
// annulation sont des RÉSERVES (lignes typées du cadre) et la mise à jour continue. Chaque pays reçoit son issue (`{ zone, st, text }`) : la fiche la dit dans l'étape « paquet complet » de son fil.
//
// API : isPackage(id) (le régime), packageUpdate(me, zones) (le pas, appelé par les deux boutons), packageProgress() (ce que la ligne dit : l'étape, le compte, la barre ; lu par la fiche et par la ligne de la base), packageCancelHtml(source)
// (« Annuler ce paquet »), packageStop() (l'annulation, aussi par « Arrêter » de la fiche), packageUpdateHtml() (la ligne et ses réserves, sous la barre d'état de la base), packageGesture(btn) (« Annuler ce paquet »).
import * as M from './model.js';
import {
  TX
} from './texts.js';
import {
  esc,
  lang,
  li,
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
  renderBuild
} from './panels.js';
import {
  progressLineHtml
} from './progress_line.js';
import {
  typedLines
} from '../../frame/lib/typed_lines.js';

const ROUTE = 'regen/job';
const SOURCE = /^[a-z][a-z0-9_]{1,23}$/;
const HOST = /^[a-z0-9][a-z0-9.-]{2,79}$/i;
/** Les refus que la page sait dire (la liste fermée de AeroDB : package_fetch, base_package) ; tout autre motif est « la prise a échoué ». `refused` a sa phrase : l'éditeur refuse, avec son code. */
const WHY = Object.freeze(['changed', 'network', 'deadline', 'space', 'too-large', 'merge-pending', 'not-a-package', 'failed']);
/** L'état de la prise de l'écran monté : `job` (la prise en cours : { source, ctrl, done, total }), `max` (le plafond du lanceur par source, d'après le plan), `upd` (le pas de la mise à jour : { lines: les réserves, cur: le paquet en cours }). */
const P = () => S.pkg ||= {
  max: new Map(),
  job: null,
  upd: null
};
/** Cette source prend-elle son paquet par geste ? (la voie d'entrée { fetch, deposit-package } de l'index généré : jamais un nom d'État écrit ici) */
export const isPackage = id => M.isPackageSource(id);
const int = v => Number.isInteger(v) && v >= 0 && v < 2 ** 40 ? v : null;
/** « 412 Mo », « 40 Go », « 1,3 Go » : jamais « 412,0 Mo » (R6 de l'ergonome). */
const bytes = n => M.fmtBytes(n, lang()).replace(/[.,]0(?!\d)/, '');
/** Le texte d'un balisage déjà échappé (la phrase d'une réserve dite aussi dans l'étape du fil de la fiche). */
const textOf = html => new DOMParser().parseFromString(html, 'text/html').body.textContent;
/** L'hôte que la phrase nomme : celui de l'index généré, à défaut l'éditeur ; jamais un nom écrit ici. */
const hostOf = id => {
  const s = sourcesIndex().find(x => x.id === id);
  return s?.host || s?.publisher || '';
};
/** Un refus d'un résultat : { why, code } ; le code est celui que le site a dit (un nombre à trois chiffres), jamais un texte libre. */
function refusalOf(r) {
  const why = typeof r?.reason === 'string' && (r.reason === 'refused' || WHY.includes(r.reason)) ? r.reason : 'failed';
  const raw = String(r?.code || '') + ' ' + String(r?.message || ''),
    code = (/\b([45]\d\d)\b/.exec(raw) || [])[1] || '';
  return {
    why,
    code
  };
}
/** La phrase d'un refus (déjà échappée) : le refus de l'éditeur dit l'hôte et le code ; les autres, leur motif fermé. */
function refusalLine(id, ref) {
  const h = hostOf(id),
    max = P().max.get(id);
  if (ref.why === 'refused') return esc(tt(ref.code ? TX.pkg.refused : TX.pkg.refusedNoCode, { // sans code, pas de parenthèse (R3)
    h,
    code: ref.code
  }));
  if (ref.why === 'merge-pending') return esc(tt(TX.up.why['merge-pending'])); // la phrase déjà en place pour le dépôt à la main (R8)
  const why = ref.why === 'too-large' && !max ? 'failed' : WHY.includes(ref.why) ? ref.why : 'failed';
  return esc(tt(TX.pkg.why[why], {
    h,
    max: max ? bytes(max) : ''
  }));
}
/** Lance la prise `base/package take` de l'édition du plan et rend sa fin (la vue du travail) ; `false` si rien n'est parti (une prise tourne déjà, sans lanceur, écran changé, ÉDITION ABSENTE OU ILLISIBLE : la prise est liée à l'édition du plan, aucun appelant ne part sans), `null` si le travail n'a rien rendu de lisible. */
export async function runTake(id, edition) {
  const me = S,
    p = P(),
    ctrl = new AbortController();
  if (p.job || !S.ctx.launcher || !SOURCE.test(id) || !/^\d{4}-\d{2}-\d{2}$/.test(String(edition)))
    return false; // « Mettre à jour » tient déjà le poste (S.updating, S.zop) : c'est lui qui appelle
  p.job = {
    source: id,
    ctrl,
    done: 0,
    total: 0
  };
  renderBuild();
  let final = null;
  try {
    final = await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'base',
      verb: 'package',
      why: 'import-files', // SOG-0916 b (c)
      args: {
        source: id,
        action: 'take',
        edition
      }
    }, {
      onProgress: st => {
        if (S !== me || !P().job) return;
        const done = int(st?.done),
          total = int(st?.total);
        if (done !== null && total !== null && total > 1) {
          Object.assign(P().job, {
            done,
            total
          });
          renderBuild();
        }
      },
      signal: ctrl.signal
    }));
  } catch {
    final = null; // jamais le texte de l'erreur
  }
  if (S !== me) return false;
  P().job = null;
  if (ctrl.signal.aborted && final?.state !== 'done')
    final = { // « Annuler ce paquet » : le suivi du lanceur rend alors { ok: false, cancelled: true } SANS `state` (launcher.js, follow), et un suivi coupé qui rejette est dans le catch : ce n'est pas un échec, c'est le geste du pilote (la prise le dit : annulé, rien n'est installé)
      state: 'cancelled'
    };
  return final;
}
/** La prise d'un paquet de « Mettre à jour » : l'édition est celle du plan ; une annulation, une édition changée ou un refus sont des RÉSERVES de la ligne (jamais une notification) et rien n'arrête la mise à jour. Rend l'issue de CE pays :
 *  { st: 'done' | 'stop' | 'fail', text } (`text` : la phrase de la réserve, vide quand le paquet est pris). */
async function take(id, up) {
  const p = P(),
    final = await runTake(id, up.edition),
    head = esc(tt(TX.pkg.updStep, {
      z: up.zoneName
    }));
  const reserve = (st, html) => {
    p.upd?.lines.push({
      source: id,
      html: `${head}${html}`
    });
    return {
      st,
      text: textOf(`${head}${html}`)
    };
  };
  if (final === false) return reserve('fail', esc(tt(TX.pkg.updSkip, { // rien n'est parti : la ligne le dit, sans rien inventer
    why: tt(TX.pkg.updWhy.unavailable)
  })));
  const r = final?.state === 'done' ? final.result : null,
    h = HOST.test(r?.host || '') ? r.host : hostOf(id);
  let out;
  if (final?.state === 'cancelled' || r?.cancelled === true) out = reserve('stop', esc(tt(TX.pkg.updCancelled, {
    size: up.size ? bytes(up.size) : ''
  })));
  else if (r?.ok === true) {
    out = {
      st: 'done',
      text: ''
    };
    S.ctx.notify(tt(TX.pkg.done, { // l'origine est dite ICI, une fois ; la ligne du paquet s'efface avec la prise
      h
    }), 'ok', {
      key: `pkg:${id}`
    });
  } else {
    const ref = refusalOf(r);
    out = reserve('fail', ref.why === 'changed' && /another edition/.test(String(r?.message)) ? esc(tt(TX.pkg.updChanged)) : esc(tt(TX.pkg
      .updColon)) + refusalLine( // la phrase d'un refus est entière : la même étiquette, le même deux-points
      id, ref));
  }
  forgetReads(false, true);
  renderBuild();
  return out;
}
/** Les états d'une ligne du plan (la liste fermée de AeroDB : tools/aip/package_run.py). */
const STATES = Object.freeze(['to-take', 'installed', 'unannounced', 'too-large', 'no-space', 'unavailable']);
/** `base/package-plan { zones }` : ce que « Mettre à jour » prendrait, SANS rien prendre (deux requêtes par éditeur, une quand l'édition est installée, dites par le lanceur) ; { rows, requests, bytes } ou null. Un travail du lanceur
 *  (il parle à l'éditeur), jamais une lecture. */
async function planOf(me, zones) {
  let final = null;
  try {
    final = await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'base',
      verb: 'package-plan',
      why: 'update-data', // SOG-0916 b (c)
      args: {
        zones
      }
    }, {
      onProgress: () => {},
      signal: new AbortController().signal
    }));
  } catch {
    return null; // jamais le texte de l'erreur
  }
  const r = final?.state === 'done' ? final.result : null;
  if (!r || r.ok !== true || !Array.isArray(r.sources)) return null;
  return {
    rows: r.sources.slice(0, 8).filter(x => x && SOURCE.test(String(x.source)) && STATES.includes(x.state)).map(x => ({
      source: x.source,
      zone: String(x.zone || '').slice(0, 12),
      state: x.state,
      edition: /^\d{4}-\d{2}-\d{2}$/.test(String(x.edition)) ? String(x.edition) : '',
      size: int(x.size),
      free: int(x.free),
      max: int(x.max)
    })),
    requests: int(r.requests) ?? 0,
    bytes: int(r.bytes) ?? 0
  };
}
/** Le pas « paquet complet » de « Mettre à jour » ET de « Mettre à jour ce pays » (SOG-0746 amendé ; décision de l'ergonome du 13 déc. 2026 : pas de question, une seule fonction pour les deux boutons) : pour les zones dont le paquet attend
 *  (`zones`, le plan d'avant le départ), le plan est LU, puis chaque paquet est pris, un à la fois, SANS ATTENDRE, avec les bornes du lanceur et l'édition que le plan a annoncée ; la ligne (packageUpdateHtml, ou l'avancement de la fiche) dit
 *  le pays et le poids, porte l'avancement et « Annuler ce paquet » (qui ne coupe pas la mise à jour) ; ce qui n'est pas pris (place insuffisante, édition changée, refus, annulation, site muet) devient une réserve de cette ligne, et la mise à jour
 *  continue. Rend l'issue de chaque pays : [{ zone, st: 'done' | 'same' | 'stop' | 'fail', text }]. Appelée à chaque geste : les réserves du précédent s'effacent. Jamais sans le geste de l'utilisateur, jamais sans lanceur. */
export async function packageUpdate(me, zones) {
  const p = P(),
    out = [];
  p.upd = {
    lines: [],
    cur: null
  };
  if (!S.ctx.launcher || !zones?.length || p.job) return out;
  const ids = sourcesIndex().filter(x => isPackage(x.id) && zones.includes(x.zone)).slice(0, 8);
  if (!ids.length) return out;
  const name = z => M.zoneName(S.d.zones, z, li());
  const skip = (r, html) => {
    p.upd.lines.push({
      source: r.source,
      html: `${esc(tt(TX.pkg.updStep, { z: name(r.zone) }))}${html}`
    });
    out.push({
      zone: r.zone,
      st: 'fail',
      text: textOf(`${esc(tt(TX.pkg.updStep, { z: name(r.zone) }))}${html}`)
    });
  };
  const pl = await planOf(me, [...new Set(ids.map(x => x.zone))].slice(0, 8));
  if (S !== me) return out;
  if (!pl) { // le plan n'a pas pu être lu : rien n'est pris, la ligne le dit (le site ne répond pas comme attendu)
    for (const x of ids) skip({
      source: x.id,
      zone: x.zone
    }, esc(tt(TX.pkg.updSkip, {
      why: tt(TX.pkg.updWhy.unavailable)
    })));
    renderBuild();
    return out;
  }
  const mine = pl.rows.filter(r => ids.some(x => x.id === r.source)),
    takable = r => r.state === 'to-take' && /^\d{4}-\d{2}-\d{2}$/.test(r
      .edition), // une ligne `to-take` sans édition valide n'est pas prenable : la prise est liée à l'édition du plan, jamais sans elle
    stateOf = r => r.state === 'to-take' && !takable(r) ? 'unavailable' : r.state;
  for (const r of mine) {
    if (r.max) p.max.set(r.source, r.max);
    if (r.state === 'installed') out.push({
      zone: r.zone,
      st: 'same',
      text: ''
    });
    else if (!takable(r)) skip(r, esc(stateOf(r) === 'no-space' && r.size !== null && r.free !== null ? tt(TX.pkg.updNoRoom, {
      size: bytes(r.size),
      free: bytes(r.free)
    }) : tt(TX.pkg.updSkip, {
      why: tt(TX.pkg.updWhy[stateOf(r)])
    })));
  }
  renderBuild();
  for (const r of mine.filter(takable)) {
    p.upd.cur = {
      source: r.source,
      zone: r.zone,
      size: r.size
    };
    renderBuild();
    const res = await take(r.source, {
      edition: r.edition,
      zoneName: name(r.zone),
      size: r.size
    });
    if (S !== me) return out;
    p.upd.cur = null;
    out.push({
      zone: r.zone,
      ...res
    });
  }
  renderBuild();
  return out;
}
/** Ce que la ligne du paquet en cours dit : { source, step, count, max, now, pct, indeterminate } d'après le plan (le poids) et la prise (les octets pris) ; null sans paquet en cours. Lu par la ligne de la base (packageUpdateHtml) et par l'avancement de
 *  la fiche (zoneop.js progressHtml) : le même texte, la même barre. */
export function packageProgress() {
  const u = S.pkg?.upd;
  if (!u?.cur) return null;
  const job = S.pkg.job && S.pkg.job.source === u.cur.source ? S.pkg.job : null,
    known = !!job && job.total > 1,
    m = known ? job.total : u.cur.size || 0,
    n = known ? Math.min(job.done, job.total) : 0;
  return {
    source: u.cur.source,
    step: tt(TX.pkg.updStep, {
      z: M.zoneName(S.d.zones, u.cur.zone, li())
    }),
    count: m ? tt(known ? TX.pkg.updCount : TX.pkg.updWeight, {
      done: bytes(n),
      total: bytes(m),
      size: bytes(m)
    }) : '',
    max: m,
    now: n,
    pct: known && m ? Math.round(n / m * 100) : 0,
    indeterminate: !known
  };
}
/** Le geste de la ligne du paquet, à la suite de l'étape : « Annuler ce paquet » (annule ce paquet et PAS la mise à jour). */
export const packageCancelHtml = source => ` <button type="button" data-act="pkg-stop" data-source="${esc(source)}">${esc(tt(TX.pkg.updCancel))}</button>`;
/** La ligne de « Mettre à jour » pour le paquet complet, sous la barre d'état de la base : tant qu'un paquet se prend, « Paquet complet · {pays} : {poids} » puis « {pris} sur {total} » avec la barre et « Annuler ce paquet » (la ligne d'avancement
 *  unique : progress_line.js) ; ensuite les réserves, en lignes typées du cadre (frame/lib/typed_lines.js). '' sans rien à dire. */
export function packageUpdateHtml() {
  const u = S.pkg?.upd;
  if (!u) return '';
  const pk = packageProgress(),
    prog = pk ? progressLineHtml({
      step: pk.step,
      count: pk.count,
      gap: '',
      inline: packageCancelHtml(pk.source),
      max: pk.max,
      now: pk.now,
      pct: pk.pct,
      indeterminate: pk.indeterminate,
      attrs: ` data-pkg-line data-pkg-source="${esc(pk.source)}"`
    }) : '',
    lines = u.lines.length ? typedLines(u.lines.map(l => ({
      kind: 'reserve',
      html: l.html,
      key: l.source
    })), {
      t: row => tt(row)
    }) : '';
  return prog || lines ? `<div data-pkg-upd>${prog}${lines}</div>` : '';
}
/** Annule la prise en cours (« Annuler ce paquet », ou « Arrêter » de la fiche pendant son étape du paquet) : rien n'est installé ; la mise à jour continue. */
export const packageStop = () => void P().job?.ctrl.abort();
/** Le geste de la ligne : « Annuler ce paquet » ; rien d'autre (« Chercher… » et « Prendre ce paquet » n'existent plus : le paquet se prend par « Mettre à jour »). */
export function packageGesture(btn) {
  if (btn.dataset.act === 'pkg-stop') packageStop();
}
