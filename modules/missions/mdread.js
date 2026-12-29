// V3 missions — lire le Markdown d'une mission et remettre en forme ce qu'une main a écrit (couloir B, 23/12). Ni page, ni stockage, ni
// réseau : un calcul pur, appelé par add.js AVANT sa lecture. Port de ce que la V2 savait (apps/cpco/mission_store.js : parseMarkdown,
// modernMdMetadata, extractMdMetadata, tidyMission) : un « summary<ID>.md » seul, au format actuel (« ## Introduction », tableaux,
// listes) ou à l'ancien (« TYPE: », « TURNING POINTS: »), devient un document de mission ; un YAML qui l'accompagne prime sur lui.
// Le texte est une entrée NON FIABLE (§ 10.36) : bornes partout, rien n'est évalué ; c'est l'écran qui échappe. Sécurisation, 29/12 (C1) :
// deux protections, car une seule ne suffit pas (cent lignes de 2 000 signes figeaient encore l'onglet) — une rubrique à motifs (listes,
// tableaux, « Clé : valeur », ancien format) ne lit que des lignes de LINE_MAX signes au plus ; et dans un motif, deux répétitions voisines
// ne se disputent jamais les mêmes signes (titres, puces, points et risques sont découpés à la main). Une ligne plus longue n'est ni
// coupée ni perdue : elle rejoint les notes, entière, comme un risque sans séparateur. Le résumé, la description et l'objectif
// principal ne passent par aucun motif de ligne : ils sont gardés à leur longueur.
//
// API :
//   isMissionMd(text) → vrai pour le Markdown d'une mission (titre « ## Introduction / Summary », ou bloc « TYPE: » / « TURNING POINTS: »).
//   fromMarkdown(text) → un document de mission { title, mission: { id?, type?, subtype?, series? }, summary?, detailed_description?,
//     turning_points?, rendezvous?, teams?, objectives?, risks?, notes?, origin?, destination?, aircraft?, payload? } (les seuls champs trouvés).
//   mergeDoc(base, extra) → extra complète et remplace base (fusion profonde, tableaux remplacés) ; le YAML se passe en extra.
//   riskOf(line) → { hazard, level?, consequence?, mitigation? } ou null (pas de séparateur : une note, pas un risque).
//   tidy(doc) → { risks, notes, objectives } : le nombre de valeurs remises en forme (le document est changé en place), ou null.

const MAX_TEXT = 1000000,
  MAX_ROWS = 200,
  LINE_MAX = 2000, // une ligne plus longue ne passe par aucun motif de rubrique
  HEAD_MAX = 200;

/** Clé de texte : minuscules sans accents, mots séparés par « _ ». */
const norm = s => String(s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(
  /^_|_$/g, '');
const clean = (v, n = 600) => String(v ?? '').replace(/\s+/g, ' ').trim().slice(0, n);
const lines = text => String(text ?? '').slice(0, MAX_TEXT).replace(/\r\n?|[\u2028\u2029]/g, '\n').split('\n');
/** Le titre d'une ligne « # titre » (n = 1) ou « ## titre » (n = 2), '' sinon ou au-delà de HEAD_MAX signes ; sans motif (C1). */
const headOf = (l, n) => {
  if (!l.startsWith('#'.repeat(n)) || l[n] !== ' ' && l[n] !== '\t') return '';
  const x = l.slice(n).trim();
  return x.length <= HEAD_MAX ? x : '';
};

// Les titres de section que la V2 GÉNÈRE (une table, quatre langues) : un brief rangé est un rendu du YAML, pas une source.
const SUMMARY = /^(summary|resume|synthese|zusammenfassung|resumen)$/,
  DETAILED =
  /^(description_detaillee|detailed_description|ausfuhrliche_beschreibung|descripcion_detallada|description_complete|deroulement)$/,
  PRIMARY = /^(objectif_principal|main_objective|primary_objective)$/,
  // les rubriques lues par des motifs de ligne : leurs lignes trop longues vont aux notes
  PATTERNED =
  /^(introduction|points_tournants|turning_points|rendez_vous|equipes.*|charge.*|objectifs_secondaires|secondary_objectives|risques.*|risks.*|notes|notizen|notas)$/;

/** Vrai pour le Markdown d'une mission (voir l'en-tête). */
export function isMissionMd(text) {
  const t = String(text ?? '').slice(0, MAX_TEXT);
  return /^##[ \t]+(introduction|summary|résumé|resume)\b/im.test(t) || /^[ \t]*(TYPE|TURNING POINTS|POINTS TOURNANTS)[ \t]*:/m.test(t);
}

/** Les sections « ## titre » : { title (normalisé), raw, body }. Le titre « # » du fichier est lu à part. Une ligne trop longue d'une
 *  rubrique à motifs n'y entre pas : elle est rendue dans `long`. */
function sectionsOf(all, long) {
  const out = [];
  let cur = null;
  for (const l of all) {
    const h = headOf(l, 2);
    if (h) {
      cur = {
        raw: h,
        title: norm(h),
        body: []
      };
      out.push(cur);
    } else if (cur && l.length > LINE_MAX && PATTERNED.test(cur.title)) long.push(l);
    else if (cur && !/^#[ \t]/.test(l)) cur.body.push(l);
  }
  return out.slice(0, 60).map(s => ({
    ...s,
    body: s.body.join('\n').trim()
  }));
}
const sectionOf = (secs, ...res) => secs.find(s => res.some(re => re.test(s.title)))?.body || '';

/** Lignes « Clé : valeur » d'une section (clé en gras tolérée) : { clé normalisée : valeur }. */
function pairsOf(block) {
  const out = {};
  for (const l of String(block).split('\n').slice(0, 400)) {
    const i = l.indexOf(':');
    if (i < 1) continue;
    const key = l.slice(0, i).replace(/^[ \t]*(?:[-*][ \t]+)?(?:\*\*)?/, '').replace(/\*\*$/, '').trim(),
      val = l.slice(i + 1).replace(/^[ \t]*(?:\*\*)?/, '').replace(/\*\*[ \t]*$/, '').trim();
    if (key && val && !/[|*\n]/.test(key) && !/^https?$/i.test(key)) out[norm(key)] = val;
  }
  return out;
}
/** Un tableau Markdown → lignes { colonne normalisée : valeur } (la ligne de séparation « --- » n'en est pas une). */
function tableOf(block) {
  const rows = String(block).split('\n').filter(l => /^[ \t]*\|/.test(l)).slice(0, MAX_ROWS + 2)
    .map(l => l.trim().replace(/^\||\|$/g, '').split('|').map(c => c.trim()));
  if (rows.length < 2) return [];
  const head = rows[0].map(norm);
  return rows.slice(1).filter(r => !r.every(c => /^:?-{2,}:?$/.test(c))).map(r => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ''])));
}
const listOf = block => String(block).split('\n').slice(0, 400).map(l => {
  const m = /^[ \t]*[-*•][ \t]/.exec(l);
  return m ? l.slice(m[0].length).trim() : '';
}).filter(Boolean);
const num = v => {
  const m = /^[-+]?\d+(?:[.,]\d+)?/.exec(String(v ?? '').trim().replace(/^[^\d+-]*/, ''));
  return m ? Number(m[0].replace(',', '.')) : NaN;
};

/** « Nom (OACI) — lat, lon » → { name, icao?, lat?, lon? } ; null si vide. */
function placeOf(text) {
  const s = String(text ?? '').trim().slice(0, 300),
    i = s.lastIndexOf('—'),
    tail = i >= 0 ? /^([-+]?\d+(?:\.\d+)?)[ \t]*,[ \t]*([-+]?\d+(?:\.\d+)?)$/.exec(s.slice(i + 1).trim()) : null,
    name = (tail ? s.slice(0, i) : s).trim();
  if (!name) return null;
  const out = {
    name
  };
  const icao = /\(([A-Z0-9]{4})\)$/.exec(name)?.[1];
  if (icao) out.icao = icao;
  if (tail) {
    out.lat = +tail[1];
    out.lon = +tail[2];
  }
  return out;
}

const COORD = /^-?\d+(?:[.,]\d+)?$/;
/** Points de l'ancien format : « - ID | nom | lat | lon | description ». */
function legacyPoints(block) {
  const out = [];
  for (const l of String(block).split('\n').slice(0, MAX_ROWS)) {
    const s = l.trim();
    if (s[0] !== '-') continue;
    const [id, name, lat, lon, ...rest] = s.slice(1).split('|').map(x => x.trim());
    if (!COORD.test(lat) || !COORD.test(lon)) continue;
    out.push({
      id,
      name,
      lat: +lat.replace(',', '.'),
      lon: +lon.replace(',', '.'),
      description: rest.join('|')
    });
  }
  return out;
}
/** La valeur d'une ligne « LIBELLÉ: valeur » (gras toléré) de l'ancien format. */
function legacyValue(text, label) {
  const up = label.toLowerCase();
  for (const l of Array.isArray(text) ? text : lines(text)) {
    const i = l.indexOf(':');
    if (i > 0 && l.slice(0, i).replace(/\*\*/g, '').trim().toLowerCase() === up) return l.slice(i + 1).replace(/\*\*/g, '').trim();
  }
  return '';
}
/** Le bloc de l'ancien format qui suit « START: » jusqu'au titre de bloc suivant (« FIN: » seul sur sa ligne). */
function legacyBlock(all, start, ends) {
  const isHead = (l, names) => names.some(n => l.trim().toUpperCase() === n + ':');
  const from = all.findIndex(l => isHead(l, [start]));
  if (from < 0) return '';
  let to = all.length;
  for (let i = from + 1; i < all.length; i++)
    if (isHead(all[i], ends)) {
      to = i;
      break;
    }
  return all.slice(from + 1, to).join('\n').trim();
}
const BLOCKS = ['TARGET', 'TURNING POINTS', 'POINTS TOURNANTS', 'RDV', 'ZONE', 'MAPS TO PRODUCE', 'MAPS', 'NOTES'];

/** Le document d'une mission en Markdown (voir l'en-tête). */
export function fromMarkdown(text) {
  const all = lines(text),
    long = [], // les lignes trop longues des rubriques à motifs
    secs = sectionsOf(all, long),
    first = all.findIndex(l => headOf(l, 2)),
    // l'ancien format n'a pas de « ## » : ses lignes trop longues (avant toute rubrique) vont aux notes elles aussi
    t = all.filter((l, i) => {
      if (l.length <= LINE_MAX) return true;
      if ((first < 0 || i < first) && !headOf(l, 1)) long.push(l);
      return false;
    }),
    title = clean(headOf(all.find(l => headOf(l, 1)) || '', 1), HEAD_MAX),
    doc = {
      mission: {}
    };
  if (title) doc.title = title;
  // l'identifiant du titre « Mission X-123A » (la forme de la V3 seule : un numéro nu n'est pas un identifiant)
  const id = /\bMission[ \t]+([A-Z]-\d{3}[A-Z]?)\b/i.exec(title)?.[1];
  if (id) doc.mission.id = id.toUpperCase();
  const strip = s => s.replace(/<!--[^>]{0,300}-->/g, '').trim(),
    sum = sectionOf(secs, SUMMARY),
    det = sectionOf(secs, DETAILED);
  if (sum) doc.summary = strip(sum);
  if (det) doc.detailed_description = strip(det);
  // ---- format actuel
  const intro = pairsOf(sectionOf(secs, /^introduction$/)),
    pick = (...k) => k.map(x => intro[x]).find(Boolean);
  for (const [key, names] of [
      ['type', ['type']],
      ['subtype', ['sous_type', 'subtype']],
      ['series', ['serie']]
    ])
    if (pick(...names)) doc.mission[key] = pick(...names);
  const plane = pick('aeronef', 'aeronef_concerne'),
    cs = pick('callsign', 'indicatif');
  if (plane || cs) {
    const [type, callsign] = String(plane || '').split(/\s+—\s+/);
    doc.aircraft = [{
      id: 'AC1',
      type: (type || '').trim(),
      callsign: (cs || callsign || '').trim(),
      role: 'aéronef principal'
    }];
  }
  const origin = placeOf(pick('depart')),
    destination = placeOf(pick('destination'));
  if (origin) doc.origin = origin;
  if (destination) doc.destination = destination;
  const tps = tableOf(sectionOf(secs, /^points_tournants$/, /^turning_points$/)).map(r => ({
    id: r.id || '',
    name: r.nom || r.name || '',
    lat: num(r.latitude ?? r.lat),
    lon: num(r.longitude ?? r.lon),
    role: r.role || ''
  })).filter(p => Number.isFinite(p.lat) && Number.isFinite(p.lon));
  if (tps.length) doc.turning_points = tps;
  // rendez-vous : « - **RDV-1 — Nom** — lat, lon — participants : A, B — rôle »
  const rdv = listOf(sectionOf(secs, /^rendez_vous$/)).map(item => {
    const m =
      /^\*\*(.{1,120}?)\*\*[ \t]*—[ \t]*([-+]?\d+(?:\.\d+)?)[ \t]*,[ \t]*([-+]?\d+(?:\.\d+)?)[ \t]*(?:—[ \t]*participants?[ \t]*:[ \t]*([^—]*))?(?:—[ \t]*(.*))?$/i
      .exec(item);
    if (!m) return null;
    const [rid, ...name] = m[1].split(/\s+—\s+/);
    return {
      id: rid.trim(),
      name: name.join(' — ').trim() || rid.trim(),
      lat: +m[2],
      lon: +m[3],
      participants: (m[4] || '').split(',').map(x => x.trim()).filter(Boolean),
      role: (m[5] || '').trim()
    };
  }).filter(Boolean);
  if (rdv.length) doc.rendezvous = rdv;
  const teams = tableOf(sectionOf(secs, /^equipes/)).map(r => ({
    name: r.nom_callsign || r.nom || '',
    service: r.arme_service || r.service || '',
    department: r.departement || '',
    type: r.type || '',
    role: r.role || ''
  })).filter(x => x.name);
  if (teams.length) doc.teams = teams;
  const load = sectionOf(secs, /^charge/);
  if (load) {
    const [head, tail = ''] = load.split(/contraintes[ \t]*:/i),
      kv = pairsOf(head),
      mass = num(kv.masse || kv.masse_fret || kv.masse_totale);
    doc.payload = {
      category: kv.categorie || '',
      description: kv.description || ''
    };
    if (Number.isFinite(mass)) doc.payload.mass_kg = mass;
    if (kv.passagers != null && Number.isFinite(num(kv.passagers))) doc.payload.passengers = num(kv.passagers);
    const cons = listOf(tail);
    if (cons.length) doc.payload.constraints = cons;
  }
  const primary = sectionOf(secs, PRIMARY).split('\n')[0].trim(),
    secondary = listOf(sectionOf(secs, /^objectifs_secondaires$/, /^secondary_objectives$/));
  if (primary || secondary.length) doc.objectives = {
    primary,
    secondary
  };
  // risques : « - **Danger** — conséquence : X — mesure : Y » (ou « … . Mesure : Y »), sinon la ligne entière est un danger
  const risks = listOf(sectionOf(secs, /^risques/, /^risks/)).map(item => {
    const m = /^\*\*(.{1,200}?)\*\*[ \t]*—[ \t]*cons[eé]quence[ \t]*:/i.exec(item),
      rest = m ? item.slice(m[0].length).trim() : '';
    if (!rest) return item.replace(/\*\*/g, '').trim();
    // la mesure, après « — mesure : » ou « . Mesure : » ; sans texte après elle, tout reste dans la conséquence
    const w = /[—.][ \t]*mesure[ \t]*:/i.exec(rest),
      measure = w && w.index > 0 ? rest.slice(w.index + w[0].length).trim() : '';
    return {
      hazard: m[1].trim(),
      consequence: (measure ? rest.slice(0, w.index) : rest).trim().replace(/\.$/, ''),
      mitigation: measure
    };
  });
  if (risks.length) doc.risks = risks;
  // ---- ancien format : ses valeurs priment sur celles du format actuel
  for (const [key, names] of [
      ['type', ['TYPE', 'Type']],
      ['subtype', ['SOUS-TYPE', 'Sous-type', 'Subtype']],
      ['series', ['SÉRIE', 'SERIE', 'Série', 'Serie']]
    ])
    for (const n of names) {
      const v = legacyValue(t, n);
      if (v) {
        doc.mission[key] = v;
        break;
      }
    }
  const tb = legacyBlock(t, 'TARGET', BLOCKS),
    tgt = {
      id: 'TARGET',
      name: legacyValue(tb, 'NAME') || legacyValue(tb, 'NOM') || 'Cible',
      lat: num(legacyValue(tb, 'LAT')),
      lon: num(legacyValue(tb, 'LON'))
    };
  if (Number.isFinite(tgt.lat) && Number.isFinite(tgt.lon)) doc.target = tgt;
  const lt = legacyPoints(legacyBlock(t, 'TURNING POINTS', BLOCKS) || legacyBlock(t, 'POINTS TOURNANTS', BLOCKS));
  if (lt.length) doc.turning_points = lt;
  const lr = legacyPoints(legacyBlock(t, 'RDV', BLOCKS));
  if (lr.length) doc.rendezvous = lr;
  const zb = legacyBlock(t, 'ZONE', BLOCKS),
    zone = {
      name: legacyValue(zb, 'NAME') || legacyValue(zb, 'NOM'),
      lat: num(legacyValue(zb, 'LAT')),
      lon: num(legacyValue(zb, 'LON')),
      radius_km: num(legacyValue(zb, 'RAYON') || legacyValue(zb, 'RADIUS'))
    };
  if (Number.isFinite(zone.lat) && Number.isFinite(zone.lon)) doc.zone = zone;
  const notes = legacyBlock(t, 'NOTES', []).split('\n').map(x => x.replace(/^[ \t]*-[ \t]*/, '').trim()).filter(Boolean).slice(0, 40);
  if (notes.length) doc.notes = notes;
  else {
    const n = listOf(sectionOf(secs, /^notes$/, /^notizen$/, /^notas$/)).slice(0, 40);
    if (n.length) doc.notes = n;
  }
  const kept = long.map(unlist).filter(Boolean);
  if (kept.length) doc.notes = [...(doc.notes || []), ...kept];
  if (!Object.keys(doc.mission).length) delete doc.mission;
  return doc;
}

/** Fusion profonde de deux documents (extra complète et remplace base ; un tableau est remplacé en entier). */
export function mergeDoc(base, extra) {
  const obj = v => v && typeof v === 'object' && !Array.isArray(v);
  if (!obj(extra)) return extra === undefined ? base : extra;
  const out = obj(base) ? base : {};
  for (const [k, v] of Object.entries(extra))
    if (k !== '__proto__' && k !== 'constructor') out[k] = obj(v) ? mergeDoc(out[k], v) : v;
  return out;
}

// ---- remise en forme des rubriques écrites à la main
const LEVELS = [
  ['Critique', /^(critique|critical|kritisch|cr[ií]tico)$/i],
  ['Élevé', /^([ée]lev[ée]|high|hoch|alto|elevado)$/i],
  ['Modéré', /^(mod[ée]r[ée]|moderate|medium|mittel|moderado|medio)$/i],
  ['Faible', /^(faible|low|niedrig|gering|bajo)$/i]
];
/** Le niveau d'un morceau de ligne (« élevé », « high* ») en français, astérisque gardé (risque fictif) ; '' sinon. */
function levelOf(part) {
  const s = String(part ?? '').trim();
  if (s.length > 20) return '';
  const star = s.endsWith('*') ? '*' : '',
    w = s.replace(/\*$/, '').trim(),
    hit = LEVELS.find(([, re]) => re.test(w));
  return hit ? hit[0] + star : '';
}
/** Le préfixe de liste retiré (« 1. », « 2) », « - », « • »). */
const unlist = s => String(s ?? '').replace(/^[ \t]*(?:\d{1,3}[.)]|[-*•])[ \t]+/, '').trim();

/** Une ligne de risque (voir l'en-tête ; plus de LINE_MAX signes : null, elle reste une note entière) : tabulation, « — », « | » ou « ; » ; la colonne du niveau se reconnaît où qu'elle soit ; deux
 *  colonnes restantes : danger et mesure ; trois : danger, conséquence, mesure. */
export function riskOf(line) {
  if (String(line ?? '').length > LINE_MAX) return null;
  // un seul blanc de chaque côté du tiret suffit : les morceaux sont débarrassés de leurs blancs, les vides retirés (C1)
  const s = unlist(line),
    sep = [/\t/, /[ \t][—–][ \t]/, /\|/, /;/].find(re => re.test(s));
  if (!s || !sep) return null;
  const parts = s.split(sep).map(x => x.trim()).filter(Boolean),
    li = parts.findIndex(p => levelOf(p)),
    level = li >= 0 ? levelOf(parts[li]) : '';
  if (li >= 0) parts.splice(li, 1);
  if (parts.length < (level ? 1 : 2)) return null;
  const [hazard, ...rest] = parts,
  out = {
    hazard
  };
  if (level) out.level = level;
  if (rest.length >= 2) {
    out.consequence = rest[0];
    out.mitigation = rest.slice(1).join(' — ');
  } else if (rest.length) out.mitigation = rest[0];
  return out;
}

/** Remet en forme un document (en place) : risques en chaînes → objets, lignes sans séparateur → notes ; objectif principal en liste
 *  numérotée → le premier item, les autres en tête des secondaires ; préfixes de liste retirés. Voir l'en-tête pour le retour. */
export function tidy(doc) {
  if (!doc || typeof doc !== 'object') return null;
  const done = {
    risks: 0,
    notes: 0,
    objectives: 0
  };
  if (Array.isArray(doc.risks) && doc.risks.some(r => typeof r === 'string')) {
    const risks = [],
      notes = [];
    for (const r of doc.risks) {
      if (typeof r !== 'string') {
        risks.push(r);
        continue;
      }
      const o = riskOf(r);
      if (o) {
        risks.push(o);
        done.risks++;
      } else if (unlist(r)) notes.push(unlist(r));
    }
    doc.risks = risks;
    if (notes.length) {
      doc.notes = [...(Array.isArray(doc.notes) ? doc.notes : doc.notes ? [doc.notes] : []), ...notes];
      done.notes = notes.length;
    }
  }
  const ob = doc.objectives;
  if (ob && typeof ob === 'object' && !Array.isArray(ob)) {
    const items = String(ob.primary ?? '').split('\n').filter(l => /^[ \t]*(?:\d{1,3}[.)]|[-*•])[ \t]+/.test(l)),
      sec = Array.isArray(ob.secondary) ? ob.secondary : ob.secondary ? [ob.secondary] : [];
    if (items.length >= 2) {
      ob.primary = unlist(items[0]);
      ob.secondary = [...items.slice(1).map(unlist), ...sec.map(x => typeof x === 'string' ? unlist(x) : x)];
      done.objectives += items.length;
    } else {
      if (typeof ob.primary === 'string' && unlist(ob.primary) !== ob.primary.trim()) {
        ob.primary = unlist(ob.primary);
        done.objectives++;
      }
      const s2 = sec.map(x => typeof x === 'string' ? unlist(x) : x),
        changed = s2.filter((x, i) => x !== sec[i]).length;
      if (changed) {
        done.objectives += changed;
        ob.secondary = s2;
      }
    }
  }
  return done.risks || done.notes || done.objectives ? done : null;
}

/** Les clés du premier niveau qui diffèrent entre deux documents (comparées en valeur : l'ordre des clés d'un objet n'y change rien) ; [] : identiques.
 *  Le titre, le résumé, les points… : de quoi dire « identique » ou « nouvelle version (différences : … ) » avant de remplacer. */
export function diffOf(a, b) {
  const canon = v => Array.isArray(v) ? v.map(canon) : v && typeof v === 'object' ? Object.fromEntries(Object.keys(v).sort().map(k => [k,
      canon(v[k])
    ])) : v,
    A = a && typeof a === 'object' ? a : {},
    B = b && typeof b === 'object' ? b : {};
  return [...new Set([...Object.keys(A), ...Object.keys(B)])].filter(k => JSON.stringify(canon(A[k])) !== JSON.stringify(canon(B[k])))
    .slice(0, 40);
}
