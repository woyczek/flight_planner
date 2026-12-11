// V3 data — la fiche d'une source dont le PAQUET complet se prend sur le site de l'éditeur AU GESTE de l'utilisateur (les Pays-Bas, l'Estonie : lot E réseau, SOG-0746, 1er déc. 2026), sur le verbe base/package
// (tools/regen/base_package.py : AeroDB) — AUCUN verbe nouveau, rien dans tools/. La décision de l'ergonome : un régime de plus, `package`, tiré de la voie d'entrée { fetch, deposit-package } de l'index généré
// (jamais « autoFallback » : il laisserait croire à une prise automatique) ; OUVRIR LA FICHE NE FAIT AUCUNE REQUÊTE vers l'éditeur : seul le geste « Chercher le paquet sur {hôte} » (action `find`) en fait ; il dit
// l'édition en vigueur, son poids, la place libre, l'édition suivante (nommée, sans bouton) ; alors seulement « Prendre ce paquet » (action `take`), sous la fiche du dépôt à la main, qui RESTE (la sortie de tous
// les refus) ; jamais dans « Mettre à jour » ni « Tout mettre à jour » ; un refus n'est jamais contourné ; la prise est annulable (« Annuler », rien n'est installé) et les autres mises à jour attendent sa fin.
//
// API : isPackage(id) (le régime), packageHtml(id, zone, item) (le bloc de la fiche), packageGesture(btn) (« Chercher… », « Prendre ce paquet », « Annuler »), tookOf(id) (la prise de cette session : { host, dep }).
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
const HOST = /^[a-z0-9][a-z0-9.-]{2,79}$/i;
/** Les refus que la page sait dire (la liste fermée de AeroDB : package_fetch, base_package) ; tout autre motif est « la prise a échoué ». `refused` a sa phrase : l'éditeur refuse, avec son code. */
const WHY = Object.freeze(['changed', 'network', 'deadline', 'space', 'too-large', 'merge-pending', 'not-a-package', 'failed']);
/** L'état de la prise de l'écran monté : `find` (le dernier `find` par source : { state: 'finding' | 'found' | 'refused', r, why }), `job` (le geste en cours : { source, kind, ctrl, done, total }), `msg` (ce que le dernier geste a dit), `got` (les paquets pris dans cette session). */
const P = () => S.pkg ||= {
  find: new Map(),
  msg: new Map(),
  job: null,
  got: new Map(),
  max: new Map()
};
/** Cette source prend-elle son paquet par geste ? (la voie d'entrée { fetch, deposit-package } de l'index généré : jamais un nom d'État écrit ici) */
export const isPackage = id => M.isPackageSource(id);
export const tookOf = id => S.pkg?.got.get(id) || null;
const int = v => Number.isInteger(v) && v >= 0 && v < 2 ** 40 ? v : null;
const dayText = iso => M.dateText(String(iso).slice(0, 10), lang()) || String(iso);
/** « 412 Mo », « 40 Go », « 1,3 Go » : jamais « 412,0 Mo » (R6 de l'ergonome). */
const bytes = n => M.fmtBytes(n, lang()).replace(/[.,]0(?!\d)/, '');
/** L'hôte que la fiche nomme : celui que `find` a rendu, à défaut celui de l'index généré, à défaut l'éditeur ; jamais un nom écrit ici. */
const hostOf = id => {
  const r = S.pkg?.find.get(id)?.r,
    s = sourcesIndex().find(x => x.id === id);
  return (HOST.test(r?.host || '') ? r.host : s?.host) || s?.publisher || '';
};
/** La date du jeu installé d'après la ligne du cycle de la source (`set.inForce.deposited`) ; '' sans. */
const depOf = item => String(item?.set?.inForce?.deposited || '').slice(0, 10);
/** Le détail lisible d'un résultat de `find` : { edition, size, max, free, installed, over, space, next } bornés ; null si la forme n'est pas celle qu'on attend (jamais deviné). */
function foundOf(r) {
  const c = r && typeof r === 'object' ? r.current : null;
  if (!r || r.ok !== true || !c || typeof c !== 'object' || !/^\d{4}-\d{2}-\d{2}$/.test(String(c.edition))) return null;
  return {
    edition: String(c.edition),
    size: c.size === null ? null : int(c.size),
    installed: c.installed === true,
    over: c.over === true,
    space: r.space === true,
    ok: c.ok === true,
    max: int(r.max),
    free: int(r.free),
    next: r.next && /^\d{4}-\d{2}-\d{2}$/.test(String(r.next.edition)) ? String(r.next.edition) : ''
  };
}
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
function refusalLine(id, ref, action = 'take') {
  const h = hostOf(id),
    max = S.pkg?.max.get(id);
  if (ref.why === 'refused') return esc(tt(ref.code ? TX.pkg.refused : TX.pkg.refusedNoCode, { // sans code, pas de parenthèse (R3)
    h,
    code: ref.code
  }));
  if (ref.why === 'merge-pending') return esc(tt(TX.up.why['merge-pending'])); // la phrase déjà en place pour le dépôt à la main (R8)
  const why0 = ref.why === 'too-large' && !max ? 'failed' : WHY.includes(ref.why) ? ref.why : 'failed',
    why = why0 === 'failed' && action === 'find' ? 'findFailed' : why0; // la recherche qui échoue ne dit pas « la prise a échoué »
  return esc(tt(TX.pkg.why[why], {
    h,
    max: max ? bytes(max) : ''
  }));
}
/** Les lignes d'un `find` lu : l'édition en vigueur et ce qu'on peut en faire, la place libre, l'édition suivante ; `take` : le bouton « Prendre ce paquet » est-il offert ? */
function foundLines(id, f, item) {
  const d = dayText(f.edition),
    h = hostOf(id),
    lines = [];
  let take = false;
  if (f.installed) {
    const dep = depOf(item);
    lines.push(tt(dep ? TX.pkg.installedOn : TX.pkg.installed, {
      d,
      dep: dep ? dayText(dep) : ''
    }));
  } else if (f.size === null) lines.push(tt(TX.pkg.noSize, {
    d
  }));
  else if (f.over) lines.push(tt(TX.pkg.over, {
    d,
    size: bytes(f.size),
    max: bytes(f.max)
  }));
  else if (!f.space) lines.push(tt(TX.pkg.noRoom, {
    d,
    size: bytes(f.size),
    free: bytes(f.free)
  }));
  else {
    lines.push(tt(TX.pkg.found, {
      d,
      size: bytes(f.size),
      h
    }));
    take = f.ok;
  }
  if (f.free !== null && f.size !== null && f.space && !f.installed && !f.over) lines.push(tt(TX.pkg.free, {
    free: bytes(f.free)
  }));
  if (f.next) lines.push(tt(TX.pkg.next, {
    d: dayText(f.next)
  }));
  return {
    lines,
    take
  };
}
/** La progression d'une prise : « {pris} sur {total} Mo » (les octets que le lanceur dit, jamais plus que le total). */
const progressText = job => {
  const unit = tt(TX.pkg.unit),
    mb = n => (Math.round(n / 1048576 * 10) / 10).toLocaleString(lang() === 'fr' ? 'fr-FR' : lang() === 'de' ? 'de-DE' : lang() === 'es' ?
      'es-ES' : 'en-US');
  return tt(TX.pkg.progress, {
    done: mb(Math.min(job.done, job.total)),
    total: mb(job.total),
    unit
  });
};
/** Le bloc de la fiche : le geste « Chercher… » (aucune requête avant lui), ce que `find` a dit, « Prendre ce paquet », la prise en cours, ce que le dernier geste a dit. */
export function packageHtml(id, zone, item) {
  const p = P(),
    job = p.job?.source === id ? p.job : null,
    fd = p.find.get(id),
    msg = p.msg.get(id),
    idle = !busyNow() && !!S.ctx.launcher,
    h = hostOf(id),
    f = fd?.state === 'found' ? foundOf(fd.r) : null,
    shown = f ? foundLines(id, f, item) : null,
    state = job ? job.kind === 'take' ? 'taking' : 'finding' : msg?.level === 'err' ? 'refused' : tookOf(id) ? 'done' : fd?.state ===
    'found' ? 'found' : 'idle',
    again = !fd || fd.state === 'refused' && ['network', 'failed', 'space'].includes(fd.why) || !!f && !shown.take && (f.installed || f
      .size !== null && !f.over && !f.space);
  return `<div class="d-hand d-pkg" data-pkg="${esc(id)}" data-pkg-state="${state}">${job?.kind === 'find' ? `
    <p class="f-muted" data-pkg-finding>${esc(tt(TX.pkg.finding, { h }))}</p>` : ''}${shown ? shown.lines.map((l, i) => `
    <p${i ? ' class="f-muted"' : ''} data-pkg-line="${i}">${esc(l)}</p>`).join('') : ''}${job?.kind === 'take' ? `
    <p class="d-zact" data-pkg-running><progress data-pkg-progress value="${job.total > 1 ? Math.min(job.done, job.total) : 0}" max="${job.total > 1 ? job.total : 1}"></progress> <span data-pkg-bytes>${esc(job.total > 1 ? progressText(job) : tt(TX.pkg.starting))}</span> <button type="button" data-act="pkg-stop" data-source="${esc(id)}">${esc(tt(TX.pkg.cancel))}</button></p>
    <p class="f-muted" data-pkg-waits>${esc(tt(TX.pkg.waits))}</p>` : ''}${!job && !tookOf(id) && again ? `
    <p class="d-zact"><button type="button" data-act="pkg-find" data-source="${esc(id)}" data-zone="${esc(zone)}"${idle ? '' : ' disabled'}>${esc(tt(TX.pkg.find, { h }))}</button></p>` : ''}${!job && shown?.take ? `
    <p class="d-zact"><button type="button" data-act="pkg-take" data-source="${esc(id)}" data-zone="${esc(zone)}"${idle ? '' : ' disabled'}>${esc(tt(TX.pkg.take))}</button></p>` : ''}${msg ? msg.lines.map(l => `
    <p data-pkg-msg data-level="${esc(msg.level)}">${l}</p>`).join('') : ''}</div>`;
}
/** Une phrase du dernier geste (déjà échappée). */
const say = (id, level, lines) => P().msg.set(id, {
  level,
  lines: lines.slice(0, 3)
});
/** Lance un travail `base/package` et rend sa fin (la vue du travail) ; `false` si rien n'est parti (poste occupé, sans lanceur, écran changé), `null` si le travail n'a rien rendu de lisible. */
async function run(id, action, onProgress) {
  const me = S,
    p = P(),
    ctrl = new AbortController();
  if (p.job || busyNow() || !S.ctx.launcher || !SOURCE.test(id)) return false;
  p.job = {
    source: id,
    kind: action,
    ctrl,
    done: 0,
    total: 0
  };
  S.ctx.dismissNote?.(`pkg:${id}`); // la note du geste d'avant se ferme dès le geste suivant
  renderBuild();
  let final = null;
  try {
    final = await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'base',
      verb: 'package',
      why: 'import-files', // SOG-0916 b (c)
      args: {
        source: id,
        action
      }
    }, {
      onProgress: st => {
        if (S !== me || !P().job) return;
        const done = int(st?.done),
          total = int(st?.total);
        if (action === 'take' && done !== null && total !== null && total > 1) {
          Object.assign(P().job, {
            done,
            total
          });
          onProgress?.();
        }
      },
      signal: ctrl.signal
    }));
  } catch {
    final = null; // jamais le texte de l'erreur
  }
  if (S !== me) return false;
  P().job = null;
  return final;
}
/** « Chercher le paquet sur {hôte} » : DEUX requêtes à l'éditeur (la page, puis un octet), dites par le lanceur ; rien n'est écrit. */
async function find(id, zone) {
  const p = P();
  p.msg.delete(id);
  p.find.set(id, {
    state: 'finding'
  });
  const final = await run(id, 'find');
  if (final === false) return void(p.find.delete(id), renderBuild()); // rien n'est parti : le poste est occupé
  const r = final?.state === 'done' ? final.result : null;
  if (foundOf(r)) {
    p.find.set(id, {
      state: 'found',
      r
    });
    if (foundOf(r).max) p.max.set(id, foundOf(r).max);
  } else {
    const ref = refusalOf(r);
    p.find.set(id, {
      state: 'refused',
      why: ref.why,
      r
    });
    say(id, 'err', [refusalLine(id, ref, 'find')]);
  }
  renderBuild();
}
/** « Prendre ce paquet » : l'édition en vigueur seulement, jamais sans le geste ; une prise réussie relit la fiche (la case montre la ligne ordinaire du dépôt, l'origine est dite par la notification). */
async function take(id, zone) {
  const p = P();
  p.msg.delete(id);
  const final = await run(id, 'take', () => renderBuild());
  if (final === false) return;
  const r = final?.state === 'done' ? final.result : null,
    h = HOST.test(r?.host || '') ? r.host : hostOf(id);
  let level = 'err';
  if (final?.state === 'cancelled' || r?.cancelled === true) {
    level = 'warn';
    say(id, level, [esc(tt(TX.pkg.cancelled))]);
    p.find.delete(id); // rien n'est installé : le prochain geste est un nouveau « Chercher »
  } else if (r?.ok === true) {
    level = 'ok';
    p.got.set(id, {
      host: h,
      dep: String(r.deposited || new Date().toISOString().slice(0, 10)).slice(0, 10)
    });
    p.find.delete(id); // l'origine est dite une fois, par la notification : la case montre la ligne ordinaire du dépôt (R5)
  } else {
    const ref = refusalOf(r);
    say(id, level, [refusalLine(id, ref)]);
    if (ref.why === 'refused') p.find.set(id, {
      state: 'refused',
      why: 'refused'
    }); // l'éditeur refuse : rien n'est offert de plus, le dépôt à la main est la sortie
    else p.find.delete(id);
  }
  S.ctx.notify(level === 'ok' ? tt(TX.pkg.done, {
    h
  }) : P().msg.get(id)?.lines[0]?.replace(/<[^>]*>/g, '') || '', level, {
    key: `pkg:${id}`
  });
  forgetReads(false, true);
  renderBuild();
  // le paquet est posé : la construction du pays suit si l'usage personnel est coché pour cette source (comme le PDF de la Belgique, la collection de la Finlande et la lecture EAD) ; sinon l'état du haut le dit
  if (level === 'ok' && selectionOf([zone]).personal.includes(id)) return buildOwn(zone);
}
/** Un geste du bloc : « Chercher… », « Prendre ce paquet », « Annuler » ; rien ne part si le poste est occupé. */
export function packageGesture(btn) {
  const id = btn.dataset.source || '',
    act = btn.dataset.act;
  if (!SOURCE.test(id) || !isPackage(id)) return;
  if (act === 'pkg-stop') return void P().job?.ctrl.abort();
  if (act === 'pkg-find') return find(id, btn.dataset.zone || '');
  if (act === 'pkg-take') return take(id, btn.dataset.zone || '');
}
