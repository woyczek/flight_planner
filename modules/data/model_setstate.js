// V3 data — l'état des AUTRES jeux d'après les verbes d'état du lanceur (SOG-0119 ; AeroDB 345ad3c15) : `proc/status { states }`, `vfr/status {}` et `aircraft/status {}`, en lecture seule, comme `base/status`. « À jour » est toujours ce que le poste a PUBLIÉ
// pour le cycle en vigueur, jamais ce qu'il a seulement téléchargé. Pur : ni page, ni événement, ni stockage ; tout ce que dit le lanceur est une entrée non fiable, bornée ici (états d'une liste fermée, codes d'une liste fermée, entiers bornés).
import {
  dayIso
} from './zone_stale.js'; // LE lecteur d'une date de Données (SOG-0927 n° 8) : « AAAA-MM-JJ » ou null, jamais ''

/** Les verbes d'état, par jeu (le nom du verbe tel que `regen/verbs` le liste). */
export const SET_STATE_VERBS = Object.freeze({
  proc: 'proc/status',
  vfr: 'vfr/status',
  aircraft: 'aircraft/status',
  pdf: 'pdf/status' // les bibliothèques de lecture des PDF (SOG-0376) : un état, pas un jeu de données
});
const STATES = ['up-to-date', 'stale', 'missing', 'n/a'];
/** Les codes de raison que la page sait dire, par jeu (liste fermée du contrat) ; un autre code est écarté. */
const CODES = Object.freeze({
  proc: ['older-than-cycle', 'not-fetched', 'not-built', 'ead-per-aerodrome', 'no-source', 'held-older', 'reader-changed',
    'base-came', 'base-changed'
  ], // reader-changed, base-came (SOG-0864, AeroDB 463a7e153) : des procédures construites par un lecteur plus ancien ; l'eAIP construite avant l'arrivée de la base SIA du cycle ; base-changed (SOG-0862, AeroDB 029f78492) : l'eAIP dont la base du même cycle a été reconstruite depuis avec d'autres positions
  vfr: ['partial', 'older-than-cycle', 'unknown-cycle', 'no-base', 'not-fetched', 'not-built'],
  aircraft: ['no-db', 'fleet-types-missing']
});
const PREFIX = /^[A-Z0-9]{1,4}$/;
const int = v => Number.isInteger(v) && v >= 0 && v <= 1e7 ? v : 0;
/** Une raison lue : { code, n (le nombre que le code porte : have, count), of (expected), cycle } ; null pour un code hors de la liste fermée du jeu. */
function reasonOf(set, r) {
  const code = typeof r === 'string' ? r : r?.code;
  if (typeof code !== 'string' || !CODES[set].includes(code)) return null;
  const o = r !== null && typeof r === 'object' ? r : {};
  return {
    code,
    n: int(o.count ?? o.have),
    of: int(o.expected),
    cycle: dayIso(o.cycle)
  };
}
const reasonsOf = (set, a) => (Array.isArray(a) ? a : []).slice(0, 6).map(r => reasonOf(set, r)).filter(Boolean);
/** La fin d'un travail de lecture : son résultat, ou null (échec, refus, forme inattendue). */
const resultOf = final => final?.state === 'done' && final.result !== null && typeof final.result === 'object' && final.result.ok !==
  false ? final.result : null;
/** L'état d'un jeu lu : { set, state ('up-to-date' | 'todo' | 'n/a'), n (ce qui est à faire : États, lignes), reasons: [{ code, n, of, cycle }], cycle } ; null quand le lanceur n'a rien de lisible à dire.
 *  `todo` : le lanceur dit `stale` ou `missing` (le poste n'a rien publié, ou pas pour ce cycle) ; `n/a` : le jeu n'a rien à suivre (une source lue à la demande). */
export function setStateOf(set, final) {
  const r = resultOf(final);
  if (!r || !Object.hasOwn(SET_STATE_VERBS, set)) return null;
  if (set === 'pdf') return pdfOf(r);
  if (set === 'proc') {
    const per = r.states !== null && typeof r.states === 'object' && !Array.isArray(r.states) ? r.states : null;
    if (!per) return null;
    // SOG-0428 : l'enregistrement de chaque État est la vérité de la ligne, de la liste et de la carte : construit en entier (`built`), ou des terrains lus à la main (`held`, avec ceux d'un cycle passé : `older`)
    const counted = (o, key) => o !== null && typeof o === 'object' && !Array.isArray(o) && int(o[key]) > 0 ? {
      n: int(o[key]),
      cycle: dayIso(o.cycle),
      older: int(o.older)
    } : null;
    const rows = Object.entries(per).filter(([k, v]) => PREFIX.test(k) && v !== null && typeof v === 'object' && STATES.includes(v.state))
      .slice(0, 80).map(([k, v]) => ({
        prefix: k,
        state: v.state,
        reasons: reasonsOf('proc', v.reasons),
        built: counted(v.built, 'aerodromes'),
        held: counted(v.held, 'aerodromes'),
        cached: v.cached !== null && typeof v.cached === 'object' && v.cached.state === 'present'
      }));
    const todo = rows.filter(x => x.state === 'stale' || x.state === 'missing'),
      real = rows.filter(x => x.state !== 'n/a');
    return {
      set,
      state: todo.length ? 'todo' : real.length ? 'up-to-date' : 'n/a',
      n: todo.length,
      reasons: todo.flatMap(x => x.reasons.slice(0, 1).map(q => ({
        ...q,
        // base-changed ne porte pas son cycle : c'est celui de l'enregistrement de l'État (built.cycle), comme pour base-came (SOG-0862)
        cycle: q.cycle || (q.code === 'base-changed' ? x.built?.cycle || '' : ''),
        prefix: x.prefix
      }))).slice(0, 6),
      cycle: dayIso(r.cycle),
      states: Object.fromEntries(rows.map(x => [x.prefix, x]))
    };
  }
  if (!STATES.includes(r.state)) return null;
  const reasons = reasonsOf(set, r.reasons),
    // SOG-0952 (les mots de l'ergonome) : des points VFR construits pour une partie des terrains seulement, sans autre reste, ne sont pas « à faire » : sur un poste à la demande c'est l'état normal, dit en un compte gris
    onDemand = set === 'vfr' && r.state === 'stale' && reasons.length > 0 && reasons.every(x => x.code === 'partial'),
    todo = (r.state === 'stale' || r.state === 'missing') && !onDemand;
  return {
    set,
    state: todo ? 'todo' : onDemand ? 'up-to-date' : r.state,
    n: todo ? Math.max(1, reasons.length) : 0,
    reasons,
    cycle: dayIso(r.cycle),
    ...(set === 'vfr' && dayIso(r.viewer) ? {
      viewer: dayIso(r.viewer) // la compilation de l'ancienne visionneuse VFR, quand elle est sur le poste
    } : {}),
    // SOG-0951 : la dernière passe de téléchargement des VAC s'est arrêtée en route ('stopped' : par le geste du pilote ; 'interrupted' : sans lui) et il reste des cartes : { kind, have (dans le cache), of (attendues) }
    ...(set === 'vfr' && ['stopped', 'interrupted'].includes(r.pass) && int(r.cached?.expected) > int(r.cached?.have) ? {
      fetchPass: {
        kind: r.pass,
        have: int(r.cached.have),
        of: int(r.cached.expected)
      }
    } : {})
  };
}
const PKG = /^[A-Za-z0-9][A-Za-z0-9._-]{0,39}$/,
  VER = /^[0-9A-Za-z][0-9A-Za-z.+!_-]{0,39}$/,
  SCRIPT = /^[A-Za-z0-9_][A-Za-z0-9_.-]{0,59}$/,
  PKG_STATES = ['ok', 'missing', 'old', 'new'],
  GROUP_IDS = ['pdf', 'ocr'];
/** L'état des bibliothèques de lecture des PDF d'après `pdf/status` (SOG-0376) : { set, packages: [{ name, version, minimum, maximum, state }], groups: [{ id, packages (noms), ready }], ready: { text, vectors, ocr }, script (le NOM du script de la plateforme, '' s'il est illisible), bounds (le fichier des bornes est refusé : rien n'est prêt) }.
 *  Tout vient du lanceur : noms, versions et script sont bornés par une forme fermée (un autre texte est écarté), les listes sont plafonnées ; null sans rien de lisible. */
function pdfOf(r) {
  const packages = (Array.isArray(r.packages) ? r.packages : []).slice(0, 20).filter(p => p !== null && typeof p === 'object' && typeof p
      .name === 'string' && PKG.test(p.name) && PKG_STATES.includes(p.state))
    .map(p => ({
      name: p.name,
      version: typeof p.version === 'string' && VER.test(p.version) ? p.version : '',
      minimum: typeof p.minimum === 'string' && VER.test(p.minimum) ? p.minimum : '',
      maximum: typeof p.maximum === 'string' && VER.test(p.maximum) ? p.maximum : '',
      state: p.state
    })),
    groups = (Array.isArray(r.groups) ? r.groups : []).slice(0, 4).filter(g => g !== null && typeof g === 'object' && GROUP_IDS.includes(g
      .id)).map(g => ({
      id: g.id,
      packages: (Array.isArray(g.packages) ? g.packages : []).slice(0, 10).filter(n => typeof n === 'string' && PKG.test(n)),
      ready: g.ready === true
    })),
    ok = r.ready !== null && typeof r.ready === 'object' ? r.ready : {},
    bounds = r.error === 'bounds';
  if (!packages.length && !bounds) return null;
  return {
    set: 'pdf',
    packages,
    groups,
    ready: {
      text: ok.text === true && !bounds,
      vectors: ok.vectors === true && !bounds,
      ocr: ok.ocr === true && !bounds
    },
    script: typeof r.script === 'string' && SCRIPT.test(r.script) ? r.script : '',
    bounds
  };
}
/** Ce que la ligne « Lecture des PDF » dit : { kind ('ready' | 'need' | 'bounds'), bad: les paquets du groupe pdf qui ne sont pas bons (6 au plus), script } d'après l'état lu (pdfOf). Le groupe OCR n'y est pas : il est facultatif, la ligne ne le dit jamais. */
export function pdfLine(d) {
  if (!d || d.set !== 'pdf') return null;
  if (d.bounds) return {
    kind: 'bounds',
    bad: [],
    script: d.script
  };
  if (d.ready.text && d.ready.vectors) return {
    kind: 'ready',
    bad: [],
    script: d.script
  };
  const names = new Set(d.groups.find(g => g.id === 'pdf')?.packages || []);
  return {
    kind: 'need',
    bad: d.packages.filter(p => (names.size ? names.has(p.name) : true) && p.state !== 'ok').slice(0, 6),
    script: d.script
  };
}
/** Les États (préfixes) à demander à `proc/status` : ceux que l'utilisateur a cochés, à défaut tous ceux de la liste, bornés ; [] sans. */
export const procArgs = ids => [...new Set((ids || []).filter(x => typeof x === 'string' && PREFIX.test(x)))].slice(0, 60);

// SOG / Q-0108 : le dossier d'X-Plane (repli local), tel que le lanceur le dit (`__setup/xplane`). Tout vient du lanceur : états et codes d'une liste fermée, cycle de 4 chiffres, entier borné.
const XP_STATES = ['ok', 'missing', 'not-xplane', 'unreadable'];
const XP_REASONS = ['bad-body', 'too-long', 'refused', 'not-a-folder', 'not-xplane', 'not-personal'];
/** Les codes d'échec du verbe `xplane/build` (liste fermée du contrat du lanceur) ; tout autre code est dit « refused ». */
export const XP_BUILD_REASONS = Object.freeze(['not-personal', 'not-configured', 'missing', 'not-xplane', 'refused', 'unreadable',
  'too-big', 'nothing', 'no-zones'
]);
/** Ce que dit le GET du lanceur sur le dossier d'X-Plane : { configured, state (ok | missing | not-xplane | unreadable | null), cycle ('2610' ou ''), zones (0..100000 ou null), built? } ; null sans `ok: true` (404, 403, lanceur plus ancien, réponse illisible).
 *  `built` (le cycle du réseau construit : '2610' ou null) n'est écrit que si le lanceur le dit en forme valide ; absent sinon (xplaneStale lit alors `zones`). */
export function xplaneOf(r) {
  if (r === null || typeof r !== 'object' || Array.isArray(r) || r.ok !== true) return null;
  const built = Object.hasOwn(r, 'built') && (r.built === null || typeof r.built === 'string' && /^\d{4}$/.test(r.built));
  return {
    configured: r.configured === true,
    state: typeof r.state === 'string' && XP_STATES.includes(r.state) ? r.state : null,
    cycle: typeof r.cycle === 'string' && /^\d{4}$/.test(r.cycle) ? r.cycle : '',
    zones: Number.isInteger(r.zones) && r.zones >= 0 && r.zones <= 1e5 ? r.zones : null,
    // le chemin ENREGISTRÉ, que le lanceur ne dit qu'à ce poste (jamais à un appareil appairé : 403) ; la page ne l'écrit que dans la VALEUR du champ du dossier, nulle part ailleurs
    path: typeof r.path === 'string' && r.path.length <= 260 && !/[\u0000-\u001f]/.test(r.path) ? r.path : '',
    ...(built ? {
      built: r.built
    } : {}),
    // SOG-0521 (1) : ce que le dossier d'X-Plane porte, dit par le lanceur pour un dossier d'X-Plane (état 'ok') : Output (found | absent | own : un réglage propre ailleurs est gardé), outputRoot (le dossier a un Output : de quoi y revenir),
    // custom (found | absent | unread : sans la coche, ni Custom Data ni Resources ne sont ouverts), resources (Resources/default data porte les fichiers : avec la coche seulement)
    output: ['found', 'absent', 'own'].includes(r.output) ? r.output : null,
    outputRoot: r.outputRoot === true,
    chooseWhy: ['no-tkinter', 'no-display'].includes(r.chooseWhy) ? r.chooseWhy : null,
    xplaneFrom: r.xplaneFrom === 'output' ? 'output' :
    null, // le dossier d'X-Plane déduit du dossier Output donné (mot fermé, jamais un chemin)
    choose: r.choose ===
      true, // le lanceur sait ouvrir la boîte de choix d'un dossier (Tk et un affichage) : le bouton « Choisir le dossier… » n'est dessiné que s'il le dit
    custom: ['found', 'absent', 'unread'].includes(r.custom) ? r.custom : null,
    resources: typeof r.resources === 'boolean' ? r.resources : null
  };
}
/** Le réseau X-Plane est-il à relire pour le cycle du dossier ? Vrai quand le dossier est configuré, en état 'ok', de cycle connu, et que le réseau construit n'est pas de ce cycle : `built` s'il est dit (différent du cycle), sinon aucune zone construite (`zones` null). */
export function xplaneStale(d) {
  if (!d || !d.configured || d.state !== 'ok' || !d.cycle) return false;
  return Object.hasOwn(d, 'built') ? d.built !== d.cycle : d.zones === null;
}
/** Le code d'échec de `xplane/build`, ramené à la liste fermée du contrat ; tout autre est dit « refused ». */
export const xplaneBuildReason = code => typeof code === 'string' && XP_BUILD_REASONS.includes(code) ? code : 'refused';
/** La fin du travail `xplane/build` (ce que rend ctx.launcher.job) : { ok: true, cycle ('2610' ou ''), segs (la somme des tronçons des zones : entiers 0..1e7 par zone, 100 clés au plus de forme /^[a-z0-9_-]{2,12}$/) } ou { ok: false, reason (liste fermée) } ;
 *  null sans rien à dire (suivi interrompu, arrêt). Tout vient du lanceur : jamais un texte de lui, un nombre hors borne vaut 0. */
export function xplaneBuildOf(final) {
  if (final === null || typeof final !== 'object' || Array.isArray(final) || final.detached || final.aborted || final.cancelled)
    return null;
  const r = final.result !== null && typeof final.result === 'object' && !Array.isArray(final.result) ? final.result : null;
  if (final.state !== 'done' || r?.ok !== true) return {
    ok: false,
    reason: xplaneBuildReason(r?.reason)
  };
  const counts = r.counts !== null && typeof r.counts === 'object' && !Array.isArray(r.counts) ? r.counts : {};
  let segs = 0;
  for (const [k, v] of Object.entries(counts).slice(0, 100)) {
    if (!/^[a-z0-9_-]{2,12}$/.test(k) || v === null || typeof v !== 'object' || !Object.hasOwn(v, 'airways')) continue;
    segs += Number.isInteger(v.airways) && v.airways >= 0 && v.airways <= 1e7 ? v.airways : 0;
  }
  return {
    ok: true,
    cycle: typeof r.cycle === 'string' && /^\d{4}$/.test(r.cycle) ? r.cycle : '',
    segs
  };
}
/** Le code de refus d'un enregistrement, ramené à la liste fermée du contrat (bad-body, too-long, refused, not-a-folder, not-xplane, not-personal) ; tout autre est dit « refused ». */
export function xplaneReason(code) {
  return typeof code === 'string' && XP_REASONS.includes(code) ? code : 'refused';
}
