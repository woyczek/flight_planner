// V3 data — l'avancement des lecteurs officiels par État et par type, pour le calque « Lecteurs » de la carte (SOG-0754, la règle de l'ergonome du 1er et du 2 décembre 2026).
// Pur : aucun import, aucun accès à la page, au stockage ni au réseau ; la lecture du fichier est dans readers.js. La SOURCE est frame/aerodb/reader_progress.json (GÉNÉRÉ par
// tools/build_reader_progress.py, du dépôt seul : rien du lanceur, rien du poste). Le document vient du dépôt, mais il se lit comme une entrée non fiable : codes d'État et de type
// d'une liste fermée, valeurs d'une liste fermée, tailles bornées ; une entrée mal formée est écartée, jamais devinée.
//
// L'unité est le TYPE de lecteur : NEUF types en QUATRE familles (liste close, l'ordre est fixe, jamais trié par score). Le fichier en décrit QUATRE (SID, STAR, APP, Voies et
// points), et deux de plus quand il porte les couches d'espaces (Espaces, Zones P R D) ; les autres ne sont ni comptés, ni listés dans l'infobulle ni dans le résumé (SOG-0836 : trois couches de plus, Sol, VAC et VACH). Pour un État, un type est « fini » (tout ce qui est connu est lu,
// sans écart déclaré), « commencé » (lu en partie, ou écart déclaré, ou degré non prouvé) ou « à écrire » (connu, aucun lecteur) ; un type que l'État n'a pas (hors référence et non lu) n'existe pas pour lui.
//
// API :
//   FAMILIES, TYPES, DESCRIBED, describedOf(rd), familyOf(type) ; les listes closes ;
//   parseProgress(doc) → { zones: { [État]: { types: { [type]: 'done' | 'part' | 'none' }, gap: 'AAAA-MM-JJ' | null } } } (vide sans document valide) ;
//   knownOf(rd, zone, fam) → les types DÉCRITS connus de l'État dans la famille ('all' ou l'identifiant d'une famille), dans l'ordre fixe ;
//   countsOf(rd, zone, fam) → { known, done, part, none } ; stepOf(rd, zone, fam) → 0 (pas de source) … 4 (complet) : 1 à écrire, 2 commencé, 3 plus de la moitié, 4 complet ;
//   percentOf(rd, fam) → { known, done, pct } sur tous les États du fichier ; summaryOf(rd, fam) → une ligne par type, dans l'ordre fixe ;
//   tipOf(rd, zone, fam) → { none, known, done, pct, finished[], begun[], toWrite[] } (les types dans l'ordre fixe) ; describedFamilies(rd) ; fraState().

export const FAMILIES = Object.freeze([
  Object.freeze({
    id: 'proc',
    types: Object.freeze(['sid', 'star', 'app'])
  }),
  Object.freeze({
    id: 'route',
    types: Object.freeze(['route'])
  }),
  Object.freeze({
    id: 'space',
    types: Object.freeze(['airspace', 'prd'])
  }),
  Object.freeze({
    id: 'ground',
    types: Object.freeze(['ground', 'vac', 'vach'])
  })
]);
export const TYPES = Object.freeze(FAMILIES.flatMap(f => [...f.types]));
/** Les types que le relevé décrit depuis le premier lot ; les couches d'espaces (SOG-0782 : `airspace`, `prd`) s'y ajoutent quand le fichier les porte (`rd.described`). Un type que le fichier ne décrit pas n'est ni compté ni listé. */
export const DESCRIBED = Object.freeze(['sid', 'star', 'app', 'route']);
/** Les types décrits par CE relevé (dans l'ordre fixe des familles) : ceux du premier lot, et les couches d'espaces que le fichier porte. */
export const describedOf = rd => rd?.described || DESCRIBED;
/** Les couches d'espaces du fichier : { clé du fichier = type de l'écran } ; chacune a la forme des procédures ({ layer, sections, states }). */
const LAYERS = Object.freeze(['airspace', 'prd', 'ground', 'vac',
  'vach'
]); // SOG-0836 : Sol, VAC et VACH, décrits par État dans le fichier des lecteurs (AeroDB, `tools/chart_register.py`)
/** Les types dont les sortes lues et non lues sont nommées (les deux couches d'espaces). */
const SORTED = Object.freeze(['airspace', 'prd']);
const SORT_CODE = /^[A-Z]{1,6}$/;
const codes = v => Array.isArray(v) ? v.filter(x => typeof x === 'string' && SORT_CODE.test(x)).slice(0, 16) : [];
/** L'état du lecteur FRA (route libre : points et limites, UN document pour toute l'Europe, UN seul lecteur) : « commencé » PAR DÉFAUT ; « fini » seulement quand un cas du dépôt prouve chaque sorte lue, sur un document inventé (la règle de l'ergonome, 2 déc. 2026). Le seul endroit à changer. */
export const fraState = () => 'part';
export const familyOf = type => FAMILIES.find(f => f.types.includes(type)) || null;
/** Les familles qui ont au moins un type décrit (les pastilles du filtre) : Procédures et Route ; Espaces quand le fichier porte une couche d'espaces. */
export const describedFamilies = rd => FAMILIES.filter(f => f.types.some(t => describedOf(rd).includes(t)));
const ZONE = /^[a-z0-9_-]{2,12}$/;
const DAY = /^20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/;
const MAX_ZONES = 400;
/** Les sortes de procédures du fichier (« IAC » : les approches, « APP » à l'écran) et le type de lecteur qu'elles font. */
const KIND = Object.freeze({
  SID: 'sid',
  STAR: 'star',
  IAC: 'app'
});
const obj = v => v !== null && typeof v === 'object' && !Array.isArray(v);
const list = v => Array.isArray(v) ? v.filter(x => typeof x === 'string').slice(0, 16) : [];
const ROUTE_STATE = Object.freeze({
  'up-to-date': 'done',
  'to-resume': 'part',
  'to-do': 'none'
});

/** Le tableau normalisé d'un document `reader_progress.json` lu : voir l'en-tête. */
export function parseProgress(doc) {
  const zones = Object.create(null);
  if (!obj(doc) || doc.schema !== 1) return {
    zones
  };
  const slot = z => zones[z] ||= {
    types: {},
    gap: null
  };
  // « Voies et points » : fini quand tout est lu, commencé quand une section reste à lire ou qu'un écart est déclaré, à écrire quand aucun lecteur ne lit l'État
  const vp = obj(doc.states) ? doc.states : {};
  for (const z of Object.keys(vp).slice(0, MAX_ZONES)) {
    const e = vp[z];
    if (!ZONE.test(z) || !obj(e) || !Object.hasOwn(ROUTE_STATE, e.state)) continue;
    slot(z).types.route = e.cause === 'gap-declared' ? 'part' : ROUTE_STATE[e.state];
    const gap = Array.isArray(e.gaps) ? e.gaps.find(g => obj(g) && typeof g.edition === 'string' && DAY.test(g.edition)) : null;
    if (gap) zones[z].gap = gap.edition;
  }
  // les procédures : une sorte lue est finie, une sorte connue non lue est à écrire ; un degré que le lecteur ne prouve pas (`kinds-unproved`) fait de chaque sorte un type commencé
  const pr = obj(doc.procedures) && obj(doc.procedures.states) ? doc.procedures.states : {};
  for (const z of Object.keys(pr).slice(0, MAX_ZONES)) {
    const e = pr[z];
    if (!ZONE.test(z) || !obj(e)) continue;
    const read = list(e.read),
      unread = list(e.unread);
    if (e.cause === 'kinds-unproved') {
      for (const t of Object.values(KIND)) slot(z).types[t] = 'part';
      continue;
    }
    for (const k of Object.keys(KIND)) {
      if (read.includes(k)) slot(z).types[KIND[k]] = 'done';
      else if (unread.includes(k)) slot(z).types[KIND[k]] = 'none';
    }
    if (!Object.hasOwn(zones, z)) slot(z); // un État sans type connu : présent, sans source
  }
  // les espaces (SOG-0782) : une couche par type ; un État a le type quand le fichier le dit : fini (toutes les sortes connues lues), commencé (une sorte reste), à écrire ; les sortes lues et non lues sont NOMMÉES dans la fiche (les dénominateurs varient d'un État à l'autre : UIR et zones de route libre ne comptent que prouvées)
  const added = [];
  for (const type of LAYERS) {
    const layer = obj(doc[type]) && obj(doc[type].states) ? doc[type].states : null;
    if (!layer) continue;
    added.push(type);
    for (const z of Object.keys(layer).slice(0, MAX_ZONES)) {
      const e = layer[z];
      if (!ZONE.test(z) || !obj(e) || !Object.hasOwn(ROUTE_STATE, e.state)) continue;
      const s = slot(z);
      s.types[type] = ROUTE_STATE[e.state];
      // SOG-0836 : « Lues / Non lues » seulement pour les types d'espaces (FIR, CTA… ; P, R, D…) ; Sol, VAC et VACH disent l'état seul, jamais les identifiants de leurs sections (POINTS, SEQ, NAMES…)
      if (SORTED.includes(type))(s.sorts ||= {})[type] = {
        read: codes(e.read),
        unread: codes(e.unread)
      };
    }
  }
  return {
    zones,
    described: TYPES.filter(t => DESCRIBED.includes(t) || added.includes(t))
  };
}
const inFamily = (t, fam) => fam === 'all' || familyOf(t)?.id === fam;
/** Les types décrits que l'État connaît dans la famille, dans l'ordre fixe des quatre familles. */
export function knownOf(rd, zone, fam = 'all') {
  const e = rd && Object.hasOwn(rd.zones || {}, zone) ? rd.zones[zone] : null;
  return e ? TYPES.filter(t => describedOf(rd).includes(t) && Object.hasOwn(e.types, t) && inFamily(t, fam)) : [];
}
const statusOf = (rd, zone, t) => rd.zones[zone].types[t];
export function countsOf(rd, zone, fam = 'all') {
  const ks = knownOf(rd, zone, fam),
    n = s => ks.filter(t => statusOf(rd, zone, t) === s).length;
  return {
    known: ks.length,
    done: n('done'),
    part: n('part'),
    none: n('none')
  };
}
/** Le pas de la teinte : 0 pas de source, 1 à écrire, 2 commencé, 3 plus de la moitié, 4 complet. */
export function stepOf(rd, zone, fam = 'all') {
  const c = countsOf(rd, zone, fam);
  if (!c.known) return 0;
  if (c.done === c.known) return 4;
  if (c.done * 2 > c.known) return 3;
  return c.done || c.part ? 2 : 1;
}
/** « {y} % des types connus ont un lecteur officiel fini » : tous les États du fichier, les types décrits de la famille. */
export function percentOf(rd, fam = 'all') {
  let known = 0,
    done = 0;
  for (const z of Object.keys(rd?.zones || {})) {
    const c = countsOf(rd, z, fam);
    known += c.known;
    done += c.done;
  }
  return {
    known,
    done,
    pct: known ? Math.round(100 * done / known) : 0
  };
}
/** Le résumé PAR TYPE : une ligne par type COMPTÉ de la famille (dans l'ordre fixe ; un type que le fichier ne porte pas n'a pas de ligne, SOG-0836) : { type, done: n, part: [États], none: [États] }. */
export function summaryOf(rd, fam = 'all') {
  const zs = Object.keys(rd?.zones || {}).sort();
  return TYPES.filter(t => inFamily(t, fam) && describedOf(rd).includes(t)).map(type => {
    const of = s => zs.filter(z => Object.hasOwn(rd.zones[z].types, type) && rd.zones[z].types[type] === s);
    return {
      type,
      done: of('done').length,
      part: of('part'),
      none: of('none')
    };
  });
}
/** Ce que dit l'infobulle d'un État : sans type connu, « aucune source » ; sinon les comptes et les types finis, commencés, à écrire (dans l'ordre fixe, un groupe vide n'est pas écrit). */
export function tipOf(rd, zone, fam = 'all') {
  const ks = knownOf(rd, zone, fam);
  if (!ks.length) return {
    none: true,
    known: 0,
    done: 0,
    pct: 0,
    finished: [],
    begun: [],
    toWrite: []
  };
  const of = s => ks.filter(t => statusOf(rd, zone, t) === s);
  return {
    none: false,
    known: ks.length,
    done: of('done').length,
    pct: Math.round(100 * of('done').length / ks.length),
    finished: of('done'),
    begun: of('part'),
    toWrite: of('none')
  };
}
