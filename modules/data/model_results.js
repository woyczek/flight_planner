// V3 data — le calcul pur de la fin d'un travail, pour chaque verbe (SPEC § 11) : les fins (outcome, fetchOutcome, purgeOutcome, pickupOutcome, setOutcome…), le refus d'un départ, la prise de fichiers, le plan des fiches, les entrées et la liste du journal.
// Ni état, ni page, ni appel : ne choisit pas les jeux ni les verbes (model_sets.js) et ne dessine rien.
import {
  dayIso
} from './zone_stale.js'; // LE lecteur d'une date de Données (SOG-0927 n° 8) : « AAAA-MM-JJ » ou null, jamais ''

import {
  hostOf,
  normView,
  num,
  own,
  PICKUP_BY_CONTENT,
  PICKUP_DEST,
  SETS,
  SHEETS
} from './model_sets.js';
import {
  runningOf
} from './model_busy.js';
import {
  entryHead,
  jobOf,
  obj
} from './model_kit.js';

/** Dernières opérations gardées dans cache/data/journal.json. */
export const JOURNAL_MAX = 50;
/** Les motifs du lanceur qui sont chacun une fin à part d'une construction (une phrase chacun) : le navigateur, X-Plane, les appareils (aucun type,
 *  script absent), les points VFR (pypdf manque, aucune carte en cache, plan refusé) et, pour tous les jeux, une fusion qui attend dans data/
 *  (rien n'est écrit : « merge-pending »). */
const EXTRA_KINDS = ['no-browser', 'xplane-in-page', 'no-codes', 'no-script', 'no-types', 'no-pypdf', 'no-cache', 'invalid',
  'merge-pending'
];
/** Unités de taille par langue (base 1024). */
const SIZE_UNITS = {
  fr: ['o', 'Ko', 'Mo', 'Go'],
  en: ['B', 'KB', 'MB', 'GB'],
  de: ['B', 'KB', 'MB', 'GB'],
  es: ['B', 'KB', 'MB', 'GB']
};
/** Le genre de la fin d'un travail, la chaîne commune à tous les lecteurs de fin : interrompu, arrêté (l'état de la vue, ou le motif « cancelled »), un motif du lanceur
 *  renommé par `map` (motif → genre) ou repris tel quel s'il est dans `pass`, échec (l'état « error » de la vue ou `ok: false`), sinon `fallback` (le genre que les champs
 *  propres au verbe donnent). `final` : la dernière vue ; `r` : son résultat (un objet). */
function kindOf(final, r, pass, fallback, map = {}) {
  if (final?.state === 'interrupted') return 'interrupted';
  if (final?.state === 'cancelled' || r.reason === 'cancelled') return 'cancelled';
  const named = own(map, r.reason);
  if (named !== undefined) return named;
  if (pass.includes(r.reason)) return r.reason;
  if (final?.state === 'error' || r.ok === false) return 'failed';
  return fallback;
}
/** Les cycles par zone d'un résultat de construction : { zone: date | null } ; null (zone sans source datée : jamais « dépassée ») est gardé, une valeur qui n'est ni une date ni null est écartée. */
export function cyclesOf(raw) {
  const out = {};
  for (const [zone, v] of Object.entries(obj(raw))) {
    if (!zone || zone === '__proto__') continue;
    if (v === null) out[zone] = null;
    else if (dayIso(v)) out[zone] = v;
  }
  return out;
}
/** Les zones construites d'une source d'un cycle passé : [{ zone, source, cycle }] ; une entrée sans zone, sans source ou sans date de cycle est écartée. */
export function blockingOf(raw) {
  return (Array.isArray(raw) ? raw : []).filter(b => b && typeof b === 'object' && typeof b.zone === 'string' && b.zone && typeof b
    .source === 'string' && b.source && dayIso(b.cycle)).map(b => ({
    zone: b.zone,
    source: b.source,
    cycle: b.cycle
  }));
}
/** Le cycle tenu par source datée, d'après `sources` d'aerodb ({ sia | nats | enaire: { cycle | null, current, stale } }) : [{ id, cycle (null : aucun fichier), current, stale }] ; une valeur qui n'est pas
 *  un objet est écartée, une date mal formée vaut null, stale ne vaut vrai que par aerodb ou par un cycle connu plus ancien que le cycle en vigueur. */
export function sourcesOf(raw) {
  return Object.entries(obj(raw)).filter(([id, v]) => id && v && typeof v === 'object' && !Array.isArray(v)).map(([id, v]) => {
    const cycle = dayIso(v.cycle),
      current = dayIso(v.current);
    return {
      id,
      cycle,
      current,
      stale: !!cycle && (v.stale === true || !!current && cycle < current)
    };
  });
}
/** Les sources comme le journal les garde : { id: { cycle, current, stale } }, ou rien (undefined) sans source. */
export function sourcesDoc(list) {
  return Array.isArray(list) && list.length ? Object.fromEntries(list.map(s => [s.id, {
    cycle: s.cycle,
    current: s.current,
    stale: s.stale
  }])) : undefined;
}
/** L'adresse d'une source pour un cycle : celle du catalogue (une chaîne, ou une fonction du cycle) si elle est en https://, sinon ''. */
function srcUrl(src, current) {
  let u = src?.url;
  try {
    if (typeof u === 'function') u = current ? u(current) : '';
  } catch {
    u = '';
  }
  return typeof u === 'string' && isHttps(u) ? u : '';
}
/** Le nom du fichier attendu d'une source manuelle pour le cycle en vigueur : `fetch.name` du catalogue, sa date « <AAAA-MM-JJ> » remplacée par `current`. */
function srcFile(src, current) {
  const name = typeof src?.fetch?.name === 'string' ? src.fetch.name : '';
  return current ? name.replace(/<AAAA-MM-JJ>/g, current) : name;
}
/** Où prendre une source : { url, file } d'après le catalogue (`byId`) et le cycle en vigueur ; url '' si le catalogue n'en donne pas d'https://, file '' sans nom. */
export function sourceTarget(byId, id, current) {
  const src = typeof byId === 'function' ? byId(id) : null;
  return {
    url: srcUrl(src, current),
    file: srcFile(src, current)
  };
}
/** Les sources manuelles et datées dont le cycle en vigueur manque : celles de `sources` qui sont dépassées (stale) ou sans fichier daté (cycle null) ET que le catalogue (`byId`) dit à prendre à la
 *  main (fetch.how 'pick') et cyclées ; `zones` (facultatif) ne garde que celles qui nourrissent une de ces zones. [{ id, cycle, current, zones, url, file }], dans l'ordre de `sources`. */
export function missingSources(sources, byId, zones = null) {
  const out = [];
  for (const s of Array.isArray(sources) ? sources : []) {
    const src = typeof byId === 'function' ? byId(s.id) : null;
    if (!src || src.fetch?.how !== 'pick' || src.cycled !== true || !(s.stale || s.cycle === null) || !s.current) continue;
    const feeds = strs(src.zones);
    if (Array.isArray(zones) && !feeds.some(z => zones.includes(z))) continue;
    out.push({
      id: s.id,
      cycle: s.cycle,
      current: s.current,
      zones: feeds,
      ...sourceTarget(byId, s.id, s.current)
    });
  }
  return out;
}
/** Les sources qui bloquent une construction, une ligne chacune : le résultat `blocking` regroupé par source et cycle passé, avec les zones qu'elle nourrit : [{ source, cycle, zones }], dans l'ordre. */
export function blockingSources(blocking) {
  const out = [];
  for (const b of Array.isArray(blocking) ? blocking : []) {
    const row = out.find(o => o.source === b.source && o.cycle === b.cycle);
    if (row) row.zones.push(b.zone);
    else out.push({
      source: b.source,
      cycle: b.cycle,
      zones: [b.zone]
    });
  }
  return out;
}
/** La fin d'un travail de construction, d'après sa dernière vue : { kind, built: [zone], failed: [{ zone, error }] } ; kind :
 *  'done' | 'partial' | 'failed' | 'cancelled' | 'interrupted' | 'no-browser' | 'xplane-in-page'. Le résultat du lanceur
 *  (result.built, result.failed, result.reason) l'emporte, à défaut l'état des zones. */
export function outcome(final) {
  const r = final?.result && typeof final.result === 'object' ? final.result : {},
    zs = final?.zones && typeof final.zones === 'object' ? final.zones : {};
  const built = Array.isArray(r.built) ? r.built.filter(z => typeof z === 'string') : Object.keys(zs).filter(z => zs[z]?.state === 'built'),
    failed = Array.isArray(r.failed) ? r.failed.filter(f => f && f.zone).map(f => ({
      zone: f.zone,
      error: f.error
    })) : Object.keys(zs).filter(z => zs[z]?.state === 'failed').map(z => ({
      zone: z,
      error: zs[z].error
    }));
  const kind = kindOf(final, r, [...EXTRA_KINDS, 'partial', 'failed', 'stopped'], failed.length ? built.length ? 'partial' : 'failed' :
    'done');
  if (EXTRA_KINDS.includes(kind) && !Array.isArray(r.failed)) failed.length =
    0; // un motif propre (pypdf manque…) : la zone « en échec » de la vue n'est pas un échec de plus
  // aerodb 294ffc1b8 : le cycle d'une zone est celui de SA source datée (null : aucune, jamais « dépassée »), `blocking` nomme les zones construites d'une source
  // d'un cycle passé, `sources` le cycle tenu par source datée ; `cycle` reste celui des fichiers du SIA, il ne se dit pour aucune zone. Absents ou mal formés : vides
  const blocking = blockingOf(r.blocking);
  // SOG-0837 : ce qui a arrêté TOUTE la construction (le code du lanceur : page-error, browser-failed, browser-exited, timeout) et les pays qu'elle n'a pas traités : ils n'ont pas échoué, ils restent à reconstruire
  const halt = kind === 'stopped' ? obj(r.stopped) : {},
    pending = kind === 'stopped' ? (Array.isArray(halt.zones) ? halt.zones.filter(z => typeof z === 'string') : Object.keys(zs).filter(z =>
      zs[z]?.state === 'stopped')).slice(0, 400) : [];
  return {
    kind,
    why: typeof halt.why === 'string' && /^[a-z-]{1,24}$/.test(halt.why) ? halt.why : '',
    pending,
    built,
    failed,
    current: dayIso(r.current),
    cycles: cyclesOf(r.cycles),
    blocking,
    sources: sourcesOf(r.sources),
    stale: blocking.length > 0
  };
}
/** Le résultat d'une opération pour le journal : 'done' | 'partial' | 'failed' | 'cancelled' | 'interrupted' | 'nothing' (rien à télécharger). */
export const journalResult = kind => ['done', 'partial', 'cancelled', 'interrupted', 'stopped', 'nothing'].includes(kind) ? kind : 'failed';
/** Une lecture refusée faute de PLACE (les places des lectures du lanceur, ou sa voie rapide : `max_reads`, `max_waiting`), sans travail nommé : ce n'est pas une opération en cours, elle ne grise rien et se redemande seule. */
export const noPlace = r => r?.status === 409 && !r.running && (Number.isInteger(r.max_reads) || Number.isInteger(r.max_waiting));
/** Le refus d'un départ (la forme d'un refus de ctx.launcher) en { key, wait } ; key : busy | tooSoon | unknown-route | bad-args |
 *  offline | refused | failed. */
export function refusal(r) {
  const key = r?.status === 409 && r.reason === 'updating' ? 'updating' : r?.status === 409 && r.reason === 'code-changed' ?
    'code-changed' : r?.status === 409 ? 'busy' : r?.status === 429 && r.reason ===
    'too-soon' ? 'tooSoon' : r?.status === 404 ? 'unknown-route' :
    r?.status === 400 ? 'bad-args' : r?.refused ? 'refused' : r?.offline ? 'offline' : 'failed';
  // la raison que le lanceur donne (son `message`, au plus 160 signes, sans caractère de commande) : relayée, jamais « arguments invalides » tout court ; les textes sont les siens, pas des phrases de la page
  const why = typeof r?.message === 'string' ? r.message.replace(/[\p{Cc}\p{Zl}\p{Zp}]/gu, ' ').trim().slice(0, 160) : '';
  return {
    key,
    wait: key === 'tooSoon' ? Math.max(1, Math.ceil(num(r.wait) ?? 1)) : null,
    why: ['bad-args', 'failed', 'refused'].includes(key) ? why : '',
    said: key === 'offline' && typeof r?.said === 'string' ? r.said.replace(/[\p{Cc}\p{Zl}\p{Zp}]/gu, ' ').trim().slice(0, 200) :
    '', // la phrase du cadre (withSaid) : « ne répond pas » seulement de l'injoignable
    running: key === 'busy' ? runningOf(r?.running) :
      null // ce que le lanceur dit de l'opération en cours (SOG-0245), lu sans confiance ; null d'un lanceur ancien
  };
}
/** Une entrée du journal : { at (UTC ISO), set, verb, zones, seconds, result, built, failed, job? }. `at` : instant en ms ; `set` et `key` : pour un autre jeu que la base. */
export function journalEntry({
  at,
  zones,
  seconds,
  out,
  job,
  set = 'base',
  key
}) {
  return {
    ...entryHead({
      at,
      set,
      verb: 'build',
      ids: zones,
      key,
      seconds,
      result: journalResult(out.kind),
      reason: EXTRA_KINDS.includes(out.kind) ? out.kind : out.kind === 'stopped' && out.why ? out.why :
        undefined // stopped (SOG-0837) : le code de ce qui a arrêté la construction
    }),
    built: [...out.built],
    failed: out.failed.map(f => ({
      zone: f.zone,
      error: f.error ?? null
    })),
    ...(sourcesDoc(out.sources) ? {
      sources: sourcesDoc(out.sources)
    } : {}),
    ...(out.blocking?.length ? {
      blocking: out.blocking.map(b => ({
        ...b
      }))
    } : {}),
    ...jobOf(job)
  };
}
/** Les textes d'une liste, sinon []. */
const strs = v => Array.isArray(v) ? v.filter(x => typeof x === 'string' && x) : [];
/** Les avertissements d'un résultat : [{ code, count }] (count : un nombre, 0 sans). */
function warningsOf(r) {
  return (Array.isArray(r.warnings) ? r.warnings : []).filter(w => w && typeof w.code === 'string').map(w => ({
    code: w.code,
    count: num(w.count) ?? 0
  }));
}
/** Le total d'un avertissement d'un code donné. */
const warned = (list, code) => list.filter(w => w.code === code).reduce((a, w) => a + w.count, 0);
/** Un texte du lanceur borné, sans caractère de commande ('' sinon). */
const clean = (v, n) => typeof v === 'string' ? v.replace(/[\p{Cc}\p{Cf}\p{Zl}\p{Zp}]/gu, ' ').trim().slice(0, n) : '';
/** Ce que la ligne d'une source dit d'un fichier pris à la main (SOG-0244, K177) : [{ zone, source, edition (AAAA-MM-JJ ou null), from (le NOM du fichier, jamais un chemin), future, older (édition plus ancienne que le cycle en vigueur),
 *  routes (routes sans nom, non lues), refused ['nom : raison'] (cinq au plus) }] ; seulement les lignes qui portent une édition ou des fichiers refusés. Entrée non fiable : dates, nombres et textes bornés. */
function handOf(zones) {
  const out = [];
  for (const [zone, z] of Object.entries(obj(zones)).slice(0, 90)) {
    for (const [source, s] of Object.entries(obj(obj(z).sources)).slice(0, 20)) {
      const e = obj(s),
        refused = (Array.isArray(e.refused) ? e.refused : []).slice(0, 5).map(x => clean(x, 160)).filter(Boolean);
      if (!dayIso(e.edition) && !refused.length) continue;
      out.push({
        zone,
        source,
        edition: dayIso(e.edition),
        from: clean(e.from, 120).replace(/^.*[\\/]/, ''),
        future: e.future === true,
        older: e.older_than_cycle === true,
        routes: Math.max(0, Math.min(num(obj(e.skipped).routes_without_name) ?? 0, 1e6)),
        refused
      });
    }
  }
  return out;
}
/** Le détail d'un échec de prise (SOG-0368), lu sans confiance : `message` (l'adresse essayée), `stopped` (la phrase du serveur), 240 caractères au plus, sans caractère de commande ; `pages` { read, of, missing } (« 29 pages lues sur 31 »), des entiers bornés. Rien d'autre ; {} sans. */
function failDetail(f) {
  const o = obj(f),
    out = {},
    message = clean(o.message, 240),
    stopped = clean(o.stopped, 240),
    pg = obj(o.pages),
    read = num(pg.read),
    of = num(pg.of);
  if (message) out.message = message;
  if (o.offline === true) out.offline = true;
  if (hostOf(o.host)) out.host = hostOf(o.host);
  if (stopped) out.stopped = stopped;
  if (Number.isInteger(read) && Number.isInteger(of) && read >= 0 && of > 0 && of <= 1e4 && read <= of) out.pages = {
    read,
    of,
    missing: Array.isArray(pg.missing) ? Math.min(pg.missing.length, 1e4) : Math.max(0, Math.min(num(pg.missing) ?? 0, 1e4))
  };
  return out;
}
/** La fin d'un téléchargement, d'après sa dernière vue : { kind, fetched: [zone], unchanged: [zone], failed: [{ zone, source, error,
 *  status? }], manual: [{ zone, source, url, name }], outside, level } ; kind : 'done' | 'partial' | 'failed' | 'cancelled' |
 *  'interrupted' | 'nothing' (rien à télécharger pour ces zones) ; outside : les fichiers suivis par git que le travail a modifiés
 *  (result.outside_sync) ; level : 'ok' | 'warn' | 'err'. Le résultat du lanceur l'emporte, à défaut l'état des zones de la vue. */
export function fetchOutcome(final) {
  const r = obj(final?.result),
    zs = obj(final?.zones),
    keys = Object.keys(zs),
    hasLists = ['fetched', 'unchanged', 'failed'].some(k => Array.isArray(r[k]));
  let fetched, unchanged, failed;
  if (hasLists) {
    fetched = strs(r.fetched);
    unchanged = strs(r.unchanged);
    failed = (Array.isArray(r.failed) ? r.failed : []).filter(f => f && f.zone).map(f => ({
      zone: f.zone,
      source: f.source ?? null,
      error: f.error ?? null,
      ...(num(f.status) !== null ? {
        status: f.status
      } : {}),
      ...failDetail(f)
    }));
  } else {
    const srcs = z => Object.entries(obj(zs[z]?.sources)).map(([id, s]) => [id, obj(s)]);
    failed = keys.filter(z => zs[z]?.state === 'failed').map(z => {
      const [id, s] = srcs(z).find(([, x]) => x.state === 'failed') || [null, {}];
      return {
        zone: z,
        source: id,
        error: s.error ?? zs[z].error ?? null,
        ...(num(s.status) !== null ? {
          status: s.status
        } : {}),
        ...failDetail(s)
      };
    });
    const done = keys.filter(z => zs[z]?.state === 'done');
    fetched = done.filter(z => srcs(z).some(([, x]) => x.state === 'downloaded'));
    unchanged = done.filter(z => !fetched.includes(z));
  }
  const manual = (Array.isArray(r.manual) ? r.manual : []).filter(m => m && m.zone && m.source).map(m => ({
      zone: m.zone,
      source: m.source,
      url: typeof m.url === 'string' ? m.url : '',
      name: Array.isArray(m.name) ? m.name.map(x => String(x ?? '')) : [],
      pickup: m.pickup === true,
      expected: typeof m.expected === 'string' ? m.expected : ''
    })),
    warns = warningsOf(r),
    outside = num(r.outside_sync) ?? warned(warns, 'outside-sync');
  const kind = kindOf(final, r, ['no-codes', 'no-script', 'partial', 'failed'], failed.length ? fetched.length || unchanged.length ?
    'partial' : 'failed' : 'done', {
      'nothing-to-fetch': 'nothing'
    });
  const level = kind === 'failed' || kind === 'no-codes' || kind === 'no-script' ? 'err' : kind === 'done' && outside <= 0 ? 'ok' : 'warn';
  return {
    kind,
    fetched,
    unchanged,
    failed,
    manual,
    outside: Math.max(0, outside),
    sources: sourcesOf(r.sources ?? final?.sources),
    hand: handOf(final?.zones), // l'édition lue et les fichiers pris à la main (SOG-0244), dits sur la ligne de la zone
    level
  };
}
/** Une adresse de source manuelle est-elle un lien ? Seulement en https:// (jamais javascript:, data:, http:…). */
export const isHttps = url => /^https:\/\/[^\s"'<>]+$/i.test(String(url ?? ''));
/** Une entrée du journal pour un téléchargement : { at, set, verb ('download' : le verbe du lanceur est « fetch »), zones, seconds,
 *  result, fetched, unchanged, failed, job? }. */
export function fetchEntry({
  at,
  zones,
  seconds,
  out,
  job,
  set = 'base',
  key
}) {
  return {
    ...entryHead({
      at,
      set,
      verb: 'download',
      ids: zones,
      key,
      seconds,
      result: journalResult(out.kind)
    }),
    ...(sourcesDoc(out.sources) ? {
      sources: sourcesDoc(out.sources)
    } : {}),
    fetched: [...out.fetched],
    unchanged: [...out.unchanged],
    failed: out.failed.map(f => ({
      zone: f.zone,
      source: f.source ?? null,
      error: f.error ?? null,
      ...(num(f.status) !== null ? {
        status: f.status
      } : {})
    })),
    ...jobOf(job)
  };
}
/** Une taille en octets écrite dans la langue : « 13,8 Mo » (virgule en fr, de, es ; point en en), une décimale, base 1024 ; les octets
 *  entiers sous 1 Ko ; vide si ce n'est pas un nombre. */
export function fmtBytes(n, lang = 'fr') {
  if (!Number.isFinite(n) || n < 0) return '';
  const units = SIZE_UNITS[lang] || SIZE_UNITS.fr,
    sep = lang === 'en' ? '.' : ',';
  if (n < 1024) return `${Math.round(n)} ${units[0]}`;
  let i = 1,
    v = n / 1024;
  while (i < units.length - 1 && Math.round(v * 10) / 10 >= 1024) { // 1023,96 Ko s'écrit 1,0 Mo, jamais « 1024,0 Ko »
    v /= 1024;
    i++;
  }
  return `${v.toFixed(1).replace('.', sep)} ${units[i]}`;
}
/** Le plan ou la fin d'une purge, d'après la dernière vue du travail : { kind, files, bytes, zones, removed, shared, kept, unsafe, nothing,
 *  level } ; kind : 'done' | 'partial' | 'failed' | 'cancelled' | 'interrupted' ; files / bytes : le total de result.removed (à défaut les
 *  zones de la vue) ; zones : celles qui ont des fichiers ; shared : l'avertissement 'shared-fr' ; kept : les fichiers suivis par git
 *  gardés (le total des 'kept-tracked') ; judged : les PDF jugés ou calés à la main, gardés
 *  (le total des 'kept-judged') ; unread : les PDF gardés faute de lire les verdicts ('kept-unread') ; unsafe : les chemins refusés ; nothing : réussi et rien à retirer ; level : 'ok' | 'warn' | 'err'. */
export function purgeOutcome(final) {
  const r = obj(final?.result),
    zs = obj(final?.zones),
    from = r.removed && typeof r.removed === 'object' ? 'files' in r.removed || 'bytes' in r.removed ? {
      '*': r.removed
    } : r.removed : zs, // aircraft/purge : { files, bytes } sans élément (clé '*')
    removed = {};
  for (const [z, e] of Object.entries(obj(from))) removed[z] = {
    files: num(e?.files) ?? 0,
    bytes: num(e?.bytes) ?? 0
  };
  const warns = warningsOf(r),
    files = Object.values(removed).reduce((a, e) => a + e.files, 0),
    bytes = Object.values(removed).reduce((a, e) => a + e.bytes, 0),
    kept = warned(warns, 'kept-tracked'),
    judged = warned(warns, 'kept-judged'), // SOG-0941 : les PDF épargnés (verdict ou calage à la main)
    unread = warned(warns, 'kept-unread'), // les PDF gardés parce que la liste des verdicts ne se lit pas
    unsafe = warned(warns, 'unsafe-path'),
    shared = warns.some(w => w.code === 'shared-fr');
  const kind = kindOf(final, r, ['partial', 'failed'], 'done');
  return {
    kind,
    files,
    bytes,
    zones: Object.keys(removed).filter(z => removed[z].files > 0),
    removed,
    shared,
    kept,
    judged,
    unread,
    unsafe,
    nothing: kind === 'done' && files === 0,
    level: kind === 'failed' ? 'err' : kind === 'done' && unsafe <= 0 ? 'ok' : 'warn'
  };
}
/** Les plans de purge de plusieurs tranches (purgeOutcome de chacun) sommés en UN seul : les fichiers et les octets s'additionnent, les zones se réunissent (une fois chacune), l'avertissement
 *  « partagé » vaut dès qu'une tranche le porte, les fichiers gardés et les chemins refusés s'additionnent ; le genre est celui de la pire tranche, « rien à retirer » seulement si aucune tranche n'a de fichier. */
export function mergePurge(outs) {
  const list = (outs || []).filter(Boolean),
    removed = {};
  for (const o of list)
    for (const [z, e] of Object.entries(o.removed || {})) {
      const had = removed[z] || {
        files: 0,
        bytes: 0
      };
      removed[z] = {
        files: had.files + e.files,
        bytes: had.bytes + e.bytes
      };
    }
  const files = list.reduce((a, o) => a + o.files, 0),
    unsafe = list.reduce((a, o) => a + Math.max(0, o.unsafe || 0), 0),
    kind = list.every(o => o.kind === 'done') ? 'done' : (list.find(o => o.kind !== 'done') || {
      kind: 'failed'
    }).kind;
  return {
    kind,
    files,
    bytes: list.reduce((a, o) => a + o.bytes, 0),
    zones: Object.keys(removed).filter(z => removed[z].files > 0),
    removed,
    shared: list.some(o => o.shared),
    kept: list.reduce((a, o) => a + Math.max(0, o.kept || 0), 0),
    judged: list.reduce((a, o) => a + Math.max(0, o.judged || 0), 0),
    unread: list.reduce((a, o) => a + Math.max(0, o.unread || 0), 0),
    unsafe,
    nothing: kind === 'done' && files === 0,
    level: kind === 'failed' ? 'err' : kind === 'done' && unsafe <= 0 ? 'ok' : 'warn'
  };
}
/** Une entrée du journal pour une purge réelle (le plan n'y est jamais) : { at, set, verb: 'purge', zones, seconds, result, files, bytes,
 *  job? }. */
export function purgeEntry({
  at,
  zones,
  seconds,
  out,
  job,
  set = 'base',
  key
}) {
  return {
    ...entryHead({
      at,
      set,
      verb: 'purge',
      ids: zones,
      key,
      seconds,
      result: journalResult(out.kind)
    }),
    files: out.files,
    bytes: out.bytes,
    ...jobOf(job)
  };
}
/** Les opérations lues du fichier journal (un tableau, ou { ops }) : les entrées lisibles seulement, de la plus ancienne à la plus
 *  récente. */
export function journalList(doc) {
  const list = Array.isArray(doc) ? doc : Array.isArray(doc?.ops) ? doc.ops : [];
  return list.filter(e => e && typeof e === 'object' && typeof e.at === 'string' && typeof e.verb === 'string');
}
/** Le journal avec une opération de plus, à la fin, borné aux `max` dernières ; inchangé si le travail (job) y est déjà. */
export function journalAdd(list, entry, max = JOURNAL_MAX) {
  if (entry.job && list.some(e => e.job === entry.job)) return list;
  return [...list, entry].slice(-max);
}
/** La source des exports openAIP déposés dans Téléchargements (AeroDB, SOG-0027) : pas de zip (`zip: null`), des fichiers un à un. */
export const OPENAIP = 'openaip';
/** Les raisons pour lesquelles un export openAIP n'est pas lu (`skipped[].why`, AeroDB) : 'format' (un XML openAIP 1.1, format que la suite ne lit
 *  pas : à exporter en GeoJSON ou JSON), 'layer' (la couche « hot », non utilisée). Toute autre valeur est écartée. */
export const SKIP_WHY = Object.freeze(['format', 'layer']);
/** Des noms de fichiers simples d'un dossier que l'utilisateur remplit (la règle 157 : jamais repris tels quels) : lettres, chiffres, point, tiret, souligné, espace,
 *  parenthèses ; 120 caractères au plus, 40 noms au plus ; tout autre est écarté. */
const fileNames = v => (Array.isArray(v) ? v : []).filter(x => typeof x === 'string' && /^[A-Za-z0-9_ .()+-]{1,120}$/.test(x)).slice(0, 40);
/** Ce que le plan a montré pour openAIP, à renvoyer tel quel dans `zips.openaip` : { name: 'openaip', size } avec une taille entière positive ou nulle ; sinon null. */
export function openaipShown(r) {
  const s = obj(obj(r).shown).openaip;
  return s && s.name === OPENAIP && Number.isInteger(s.size) && s.size >= 0 ? {
    name: OPENAIP,
    size: s.size
  } : null;
}
/** La fin d'une prise de fichiers (base/pickup), plan à blanc ou réelle, d'après la dernière vue : { kind, dry, taken [{ zone, source, zip, files [noms], bytes }],
 *  missing [{ zone, source, expected }], failed [{ zone, source, error }], files (nombre de fichiers pris), bytes, level } ; kind : 'done' | 'partial' | 'failed' |
 *  'cancelled' | 'interrupted' | 'nothing' (rien de pris ni d'en échec : aucun fichier au nom attendu dans Téléchargements). */
export function pickupOutcome(final) {
  const r = obj(final?.result),
    list = v => (Array.isArray(v) ? v : []).filter(x => x && x.zone && x.source),
    taken = list(r.taken).map(t => t.source === OPENAIP ? {
      // openAIP : pas de zip, des fichiers un à un (from : pris dans Téléchargements, files : écrits, converted : le JSON converti, unchanged : déjà là)
      zone: t.zone,
      source: OPENAIP,
      zip: null,
      size: num(t.size),
      from: fileNames(t.from),
      files: fileNames(t.files),
      converted: fileNames(t.converted),
      unchanged: fileNames(t.unchanged),
      bytes: num(t.bytes) ?? 0
    } : {
      zone: t.zone,
      source: t.source,
      zip: String(t.zip ?? ''),
      size: num(t.size),
      files: strs(t.files),
      bytes: num(t.bytes) ?? 0
    }),
    // les fichiers openAIP non lus, dits : { zone, name, why } ; une raison hors de la liste fermée ou un nom hors de la règle est écarté
    skipped = (Array.isArray(r.skipped) ? r.skipped : []).filter(x => x && x.source === OPENAIP && x.zone && SKIP_WHY.includes(x.why) &&
      fileNames([x.name]).length).slice(0, 80)
    .map(x => ({
      zone: x.zone,
      name: x.name,
      why: x.why
    })),
    missing = list(r.missing).map(m => ({
      zone: m.zone,
      source: m.source,
      expected: String(m.expected ?? '')
    })),
    // SOG-0150 : les jeux déjà en place (inPlace) et ceux qui sont là mais que la construction ne lira pas, la case « personnel » ne déclarant pas la source (unread) ; une source hors de la table, une raison autre que « personal » est écartée
    inPlace = list(r.inPlace).filter(x => Object.hasOwn(PICKUP_DEST, x.source)).slice(0, 80).map(x => ({
      zone: x.zone,
      source: x.source,
      sets: strs(x.sets).slice(0, 12)
    })),
    unread = list(r.unread).filter(x => x.why === 'personal' && Object.hasOwn(PICKUP_DEST, x.source)).slice(0, 80).map(x => ({
      zone: x.zone,
      source: x.source,
      cycle: dayIso(x.cycle),
      sets: strs(x.sets).slice(0, 12)
    })),
    failed = list(r.failed).map(f => ({
      zone: f.zone,
      source: f.source,
      error: f.error ?? null,
      ...(typeof f.zip === 'string' ? {
        zip: f.zip
      } : {}),
      ...(num(f.size) !== null ? {
        size: f.size
      } : {})
    }));
  const kind = kindOf(final, r, ['partial', 'failed'], taken.length ? failed.length ? 'partial' : 'done' : failed.length ? 'failed' :
    'nothing');
  return {
    kind,
    dry: r.dry === true,
    taken,
    missing,
    failed,
    skipped,
    inPlace,
    unread,
    files: taken.reduce((a, t) => a + t.files.length, 0),
    bytes: taken.reduce((a, t) => a + t.bytes, 0),
    level: kind === 'done' && !unread.length ? 'ok' : kind === 'failed' ? 'err' : kind === 'nothing' && inPlace.length && !unread.length ?
      'ok' : 'warn'
  };
}
/** Les zips que le plan a montrés, pour la prise réelle : { <source>: { name, size } } construit des seules entrées `taken` du plan (jamais relu), une par source (la première),
 *  seulement pour une source connue, un nom de fichier simple (le motif du lanceur : lettres, chiffres, espace, point, parenthèses, + et -) et une taille entière positive ou nulle.
 *  Le lanceur refuse la source dont le zip le plus récent n'est plus celui-là (« changed »). */
export function pickupZips(taken) {
  return pickupSplit(taken).zips;
}
/** Le zip d'une entrée du plan peut-il être envoyé au lanceur ? Source connue, nom de fichier simple (le motif du lanceur), taille entière positive ou nulle. */
const zipSendable = t => !!t && t.source !== OPENAIP && Object.hasOwn(PICKUP_DEST, t.source) && typeof t.zip === 'string' &&
  /^[A-Za-z0-9_ .()+-]{1,150}$/.test(t
    .zip) && Number
  .isInteger(t.size) && t.size >= 0;
/** Une entrée du plan d'une source prise par son CONTENU (NAV Portugal) : prenable telle quelle, sans zip à renvoyer ni règle de nom (SOG-0370) ; seule la zone doit être sûre. */
const contentTakable = t => !!t && PICKUP_BY_CONTENT.includes(t.source) && typeof t.zone === 'string' && /^[a-z0-9_-]{2,12}$/.test(t.zone);
/** Le nom d'un fichier que la règle du lanceur pour les sources à jeux (SIA, NATS, LFV) laisse passer ? Lettres, chiffres, espace, point, parenthèses, + et - : « sans espace ni accent » ne dit donc plus que ce qui est VRAIMENT refusé. */
export const pickupNameOk = name => typeof name === 'string' && /^[A-Za-z0-9_ .()+-]{1,150}$/.test(name);
/** Refus d'une prise qui appellent un nouveau plan : le zip a changé depuis le plan (changed), ou la source n'y figurait pas
 *  (not-shown, lanceur 8965e8c47) ; dits avec « Relancer le plan ». */
export const REPLAN_ERRORS = Object.freeze(['changed', 'not-shown']);
/** Ce que la prise réelle peut faire du plan montré : { ready (les entrées dont le zip peut être envoyé), blocked (les autres : un nom hors de la règle, une taille absente… ; la prise
 *  réelle ne les lance pas, car le lanceur prendrait « le plus récent » sans contrôle), zips (celui de chaque source prête : { name, size }, le premier par source), zones (les zones
 *  à lancer : celles qui ont une entrée prête et aucune entrée bloquée) }. */
export function pickupSplit(taken) {
  const list = (Array.isArray(taken) ? taken : []).filter(t => t && typeof t === 'object'),
    ready = list.filter(t => zipSendable(t) || contentTakable(t)),
    // openAIP : ni envoyable par zip, ni bloqué : il se prend par `shown.openaip` (openaipShown), jamais par un nom de zip ; une source prise par son contenu est prête sans zip (SOG-0370)
    blocked = list.filter(t => !zipSendable(t) && !contentTakable(t) && t.source !== OPENAIP),
    zips = {};
  for (const t of ready)
    if (!PICKUP_BY_CONTENT.includes(t.source) && !Object.hasOwn(zips, t.source)) zips[t.source] = {
      name: t.zip,
      size: t.size
    };
  const bad = new Set(blocked.map(t => t.zone));
  return {
    ready,
    blocked,
    zips,
    zones: [...new Set(ready.map(t => t.zone))].filter(z => !bad.has(z)),
    openaip: [...new Set(list.filter(t => t.source === OPENAIP).map(t => t.zone))].filter(z => !bad.has(
      z)) // les zones dont des exports openAIP sont à prendre
  };
}
/** Une entrée du journal pour une prise réelle (le plan n'y est jamais) : { at, set: 'base', verb: 'pickup', zones, seconds, result, files, bytes, failed, job? }. */
export function pickupEntry({
  at,
  zones,
  seconds,
  out,
  job,
  set = 'base',
  key
}) {
  return {
    ...entryHead({
      at,
      set,
      verb: 'pickup',
      ids: zones,
      key,
      seconds,
      result: journalResult(out.kind)
    }),
    files: out.files,
    bytes: out.bytes,
    failed: out.failed.map(f => ({
      zone: f.zone,
      source: f.source,
      error: f.error ?? null
    })),
    ...jobOf(job)
  };
}
/** Un compte : le nombre d'une liste, ou le nombre lui-même ; 0 sinon. */
const countOf = v => Array.isArray(v) ? v.length : num(v) ?? 0;
/** La fin d'un téléchargement des cartes VAC (vfr/fetch), d'après la vue ramenée à la base : { kind, fetched, unchanged, failed [{ zone (l'OACI),
 *  error }], manual, outside, level, counts { fetched, unchanged, notPublished } } ; kind : 'done' | 'partial' | 'failed' | 'cancelled' |
 *  'interrupted' | 'no-base' (aucune base SIA de ce cycle sur le poste) | 'not-published' (le SIA ne publie pas encore le cycle). fetched et
 *  unchanged sont des nombres (de cartes) chez le lanceur ; une carte absente compte dans notPublished, jamais comme un échec. */
export function vfrFetchOutcome(final) {
  const r = obj(final?.result),
    failed = (Array.isArray(r.failed) ? r.failed : []).filter(f => f && f.zone).map(f => ({
      zone: f.zone,
      error: f.error ?? null
    })),
    counts = {
      fetched: countOf(r.fetched),
      unchanged: countOf(r.unchanged),
      notPublished: countOf(r.notPublished)
    };
  const kind = kindOf(final, r, ['no-base', 'not-published', 'partial', 'failed'], failed.length ? counts.fetched || counts.unchanged ?
    'partial' : 'failed' : 'done');
  return {
    kind,
    fetched: [],
    unchanged: [],
    failed,
    manual: [],
    outside: 0,
    level: kind === 'failed' || kind === 'no-base' ? 'err' : kind === 'done' && !counts.notPublished ? 'ok' : 'warn',
    counts
  };
}
/** La fin d'une opération d'un jeu : { verb, out }, `out` calculé par outcome, fetchOutcome ou purgeOutcome sur la vue ramenée à la base
 *  (normView) ; pour un jeu à un seul élément dont le résultat ne liste rien, l'élément (le cycle) est compté d'après la fin. */
export function setOutcome(set, verb, final) {
  const v = normView(set, final),
    out = set === 'vfr' && verb === 'fetch' ? vfrFetchOutcome(v) : verb === 'fetch' ? fetchOutcome(v) : verb === 'purge' ? purgeOutcome(v) :
    verb ===
    'pickup' ? pickupOutcome(v) : outcome(v);
  if (SETS[set]?.single && out.kind === 'done' && verb === 'build' && !out.built.length) out.built = Object.keys(obj(v?.zones));
  if (set === 'proc' && verb === 'fetch') { // proc/fetch : fetched et unchanged sont des nombres de terrains (ou des listes d'États)
    const r = obj(v?.result);
    out.vacIndex = vacIndexOf(r); // SOG-0948 : l'index des cartes VAC du SIA n'a pas pu être lu pendant le téléchargement
    out.crowded = crowdedOf(
      r); // SOG-0895 : un dossier du lanceur plus plein que la borne de la recherche des paquets : le nombre d'entrées regardées, 0 sans
    if (typeof r.fetched === 'number' || typeof r.unchanged === 'number') out.counts = {
      fetched: countOf(r.fetched),
      unchanged: countOf(r.unchanged)
    };
  }
  if (set === 'proc' && verb === 'build') {
    out.noBase = noBaseOf(obj(v
      ?.result)); // SOG-0864 : les États construits sans la base SIA de leur cycle
    out.indexReset = indexResetOf(obj(v
      ?.result)); // SOG-0866 : l'index d'un cycle était illisible, refait avec les États de cette construction
    out.kept = keptOf(obj(v?.result)); // SOG-0866 : des terrains gardés d'une autre source, non remplacés par l'eAIP
    out.replaced = replacedOf(obj(v?.result)); // Q-0357 : des terrains d'une autre source remplacés par l'eAIP, plus récent
    out.noVac = noVacOf(obj(v?.result)); // SOG-0909 : des États construits sans une seule VAC (atlas du cycle absent de ce poste)
    out.vacIndex = vacIndexOf(obj(v?.result)); // SOG-0948 : l'index des cartes VAC du SIA n'a pas pu être lu
  }
  if (set === 'vfr' && verb === 'build') { // sans trigramme le lanceur ne commite pas (commit null, warning) : la page le dit
    const r = obj(v?.result);
    out.commit = typeof r.commit === 'string' && r.commit ? r.commit : null;
    out.noCommit = out.kind === 'done' && !out.commit;
  }
  return {
    verb,
    out
  };
}
/** `noBase` du résultat de proc/build (AeroDB 463a7e153, SOG-0864) : les États construits sans la base SIA de leur cycle, [{ state, cycle (AAAA-MM-JJ), unplaced (points en route non placés), aerodromes }] ; entrée non fiable :
 *  un État de la forme d'un préfixe, une date de cycle, des nombres entiers bornés ; le reste est écarté ; [] sans. */
export function noBaseOf(result) {
  const out = [];
  for (const [state, v] of Object.entries(obj(obj(result).noBase)).slice(0, 20)) {
    const e = obj(v),
      n = x => Number.isInteger(x) && x >= 0 && x <= 1e7 ? x : 0;
    if (/^[A-Z0-9]{1,4}$/.test(state) && dayIso(e.cycle)) out.push({
      state,
      cycle: e.cycle,
      unplaced: n(e.unplaced),
      aerodromes: n(e.aerodromes)
    });
  }
  return out;
}
/** `indexReset` du résultat de proc/build (AeroDB 5701abf8b, SOG-0866) : { <État>: <cycle> } — l'index.json de ce cycle était illisible, refait avec les États de cette construction ; [{ state, cycle (AAAA-MM-JJ) }], l'État de la forme d'un préfixe et la date
 *  d'un cycle, vingt au plus ; le reste est écarté ; [] sans (une construction sans ce champ n'affiche rien). */
export function indexResetOf(result) {
  const out = [];
  for (const [state, cycle] of Object.entries(obj(obj(result).indexReset)).slice(0, 20))
    if (/^[A-Z0-9]{1,4}$/.test(state) && dayIso(cycle)) out.push({
      state,
      cycle
    });
  return out;
}
/** `crowded` du résultat de proc/fetch ou de base/charts-build (SOG-0895) : [{ folder, n }], un par dossier du lanceur que la recherche des paquets a coupé (il en contenait plus que la borne) ; `folder` : son nom COURT (jamais un chemin : ni séparateur, 60 signes au plus, sans caractère de contrôle), `n` : la borne,
 *  un entier de 1 à 100000 (jamais le vrai nombre d'entrées). Dix au plus, un par nom ; le reste est écarté ; [] sans. */
export function crowdedOf(result) {
  const out = [];
  for (const f of (Array.isArray(obj(result).crowded) ? result.crowded : []).slice(0, 50)) {
    if (out.length >= 10) break;
    const e = obj(f);
    if (typeof e.folder === 'string' && e.folder.length >= 1 && e.folder.length <= 60 && !/[\u0000-\u001f\u007f\\\/]/.test(e.folder) &&
      Number.isInteger(e.n) && e.n >= 1 && e.n <= 1e5 && !out.some(o => o.folder === e.folder)) out.push({
      folder: e.folder,
      n: e.n
    });
  }
  return out;
}
/** `kept` du résultat de proc/build (AeroDB 5701abf8b, SOG-0866) : { <État>: { count, aerodromes: [20 au plus], sources } } — les fichiers de ces terrains viennent d'une autre source et l'eAIP ne les a PAS remplacés ; [{ state, count }] (le nombre, entier borné,
 *  strictement positif), l'État de la forme d'un préfixe, vingt au plus ; le reste est écarté ; [] sans. Les terrains et les sources sont dans le journal, pas sur la page. */
export function keptOf(result) {
  const out = [];
  for (const [state, v] of Object.entries(obj(obj(result).kept)).slice(0, 20)) {
    const n = obj(v).count;
    if (/^[A-Z0-9]{1,4}$/.test(state) && Number.isInteger(n) && n > 0 && n <= 1e7) out.push({
      state,
      count: n
    });
  }
  return out;
}
/** `replaced` du résultat de proc/build (AeroDB, Q-0357) : { <État>: { count, aerodromes: [20 au plus] } } — des fichiers d'une autre source, d'un cycle plus ancien, remplacés par l'eAIP (le fichier remplacé est mis de côté
 *  par le lanceur, jamais détruit) ; [{ state, count }], le compte entier strictement positif, l'État de la forme d'un préfixe, vingt au plus ; le reste est écarté ; [] sans. Les terrains sont dans le journal, pas sur la page. */
export function replacedOf(result) {
  const out = [];
  for (const [state, v] of Object.entries(obj(obj(result).replaced)).slice(0, 20)) {
    const n = obj(v).count;
    if (/^[A-Z0-9]{1,4}$/.test(state) && Number.isInteger(n) && n > 0 && n <= 1e7) out.push({
      state,
      count: n
    });
  }
  return out;
}
/** `warnings` du résultat de proc/build ou de proc/fetch (SOG-0948) : [{ code }] ; vrai quand l'un d'eux est 'vac-index-unread' (l'index des cartes VAC du SIA n'a pas pu être lu : la phrase est celle de la page, jamais celle du lanceur). */
export function vacIndexOf(result) {
  return (Array.isArray(obj(result).warnings) ? result.warnings : []).slice(0, 20).some(w => obj(w).code === 'vac-index-unread');
}
/** `noVac` du résultat de proc/build (SOG-0909) : { <État>: { cycle, aerodromes } } — les États construits sans une seule VAC (l'atlas du cycle n'est pas sur ce poste) ; [{ state, cycle (AAAA-MM-JJ), aerodromes }], l'État de la forme d'un préfixe,
 *  une date de cycle, un nombre entier borné, vingt au plus ; le reste est écarté ; [] sans. */
export function noVacOf(result) {
  const out = [];
  for (const [state, v] of Object.entries(obj(obj(result).noVac)).slice(0, 20)) {
    const e = obj(v);
    if (/^[A-Z0-9]{1,4}$/.test(state) && dayIso(e.cycle) && Number.isInteger(e.aerodromes) && e.aerodromes > 0 && e.aerodromes <= 1e7) out
      .push({
        state,
        cycle: e.cycle,
        aerodromes: e.aerodromes
      });
  }
  return out;
}
/** Une entrée du journal pour une opération d'un jeu : celle de la base (journalEntry, fetchEntry, purgeEntry : le verbe de téléchargement s'écrit
 *  « download ») ; pour un autre jeu, `set` à sa valeur et les éléments sous `items` (au lieu de `zones`). `ids` : les éléments du travail. */
export function setEntry(set, verb, {
  at,
  ids,
  seconds,
  out,
  job
}) {
  const base = set === 'base';
  return {
    ...({
      build: journalEntry,
      fetch: fetchEntry,
      purge: purgeEntry,
      pickup: pickupEntry
    } [verb])({
      at,
      zones: ids,
      seconds,
      out,
      job,
      set,
      key: base ? 'zones' : 'items'
    }),
    ...(!base && out.counts ? {
      counts: out.counts
    } : {}) // vfr/fetch : les cartes téléchargées, déjà là, pas encore publiées
  };
}
/** Le plan d'une publication de fiches (aircraft/publish à blanc), d'après la dernière vue : { remove: [..], copy: [..] } ; le plan est
 *  `result.plan`, à défaut le résultat lui-même ; { removed, copied } sont les comptes. */
export function sheetsPlan(final) {
  const r = obj(final?.result),
    p = obj(r.plan && typeof r.plan === 'object' ? r.plan : r),
    list = v => Array.isArray(v) ? v : [];
  const size = l => list(l).reduce((a, x) => a + (num(x?.size) ?? 0), 0);
  return {
    remove: list(p.remove),
    copy: list(p.copy),
    removed: countOf(p.remove),
    copied: countOf(p.copy),
    bytes: size(p.remove) + size(p.copy)
  };
}
/** La fin d'une publication de fiches, d'après la dernière vue : { kind, copied, removed, nothing, level } ; kind : 'done' | 'failed' |
 *  'cancelled' | 'interrupted' | 'no-author' (trigramme non réglé) ; copied et removed : les comptes (de `result.copied` / `result.removed`, à défaut du plan) ; nothing : réussi,
 *  rien à copier ni à retirer. */
export function sheetsOutcome(final) {
  const r = obj(final?.result),
    p = sheetsPlan(final),
    copied = num(r.copied) ?? (Array.isArray(r.copied) ? r.copied.length : p.copied),
    removed = num(r.removed) ?? (Array.isArray(r.removed) ? r.removed.length : p.removed);
  const kind = kindOf(final, r, ['no-author', 'merge-pending', 'failed'], 'done');
  return {
    kind,
    copied,
    removed,
    nothing: kind === 'done' && copied === 0 && removed === 0,
    level: kind === 'failed' || kind === 'no-author' || kind === 'merge-pending' ? 'err' : kind === 'done' ? 'ok' : 'warn'
  };
}
/** Une entrée du journal pour une publication de fiches réelle (le plan n'y est jamais) : { at, set: 'aircraft', verb: 'publish', items: [],
 *  seconds, result, copied, removed, job? }. */
export function sheetsEntry({
  at,
  seconds,
  out,
  job
}) {
  return {
    ...entryHead({
      at,
      set: SHEETS.set,
      verb: SHEETS.verb,
      ids: [],
      key: 'items',
      seconds,
      result: journalResult(out.kind)
    }),
    copied: out.copied,
    removed: out.removed,
    ...jobOf(job)
  };
}
