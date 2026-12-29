// V3 missions — « Ajouter des missions » (SOG-0212 b ; l'utilisateur, 10 nov. : « rajouter rapidement la possibilité d'ajouter une
// mission (ou un pool de missions) depuis un yaml ») : la lecture, pure, de textes YAML choisis ou collés, AVANT toute écriture. Ni page,
// ni stockage, ni réseau : le module lui donne les textes, le lecteur YAML du cadre et ce qui existe déjà ; il reçoit ce qu'il peut écrire
// et ce qui est refusé, avec la raison. Les textes viennent de l'appareil d'un pilote : entrée non fiable (§ 10.36) — bornes, identifiant et
// famille à la règle, le chemin écrit TOUJOURS construit ici (jamais un chemin venu du fichier), les textes à échapper par qui les affiche.
//
//   read(sources, { yaml, known, paths }) → { items, refused }
//     sources  [{ name, text }] (un fichier choisi, ou le texte collé)
//     yaml     le lecteur YAML du cadre (js-yaml : loadAll, dump)
//     known    Map id → { folder, file } des missions déjà listées ; paths : Set des fichiers déjà là sous missions/
//     items    [{ id, family, title, series, airline, path, text, doc, exists }] — path : celui d'une mission déjà là (même identifiant),
//              sinon missions/<lettre>_<FAMILLE>/<ID>/mission<ID>.yaml ; text : le texte du fichier quand il ne porte qu'une mission (ses
//              commentaires gardés), sinon la mission réécrite ; airline '' : personnelle (MS.ownerOf)
//              (couloir B, 23/12) un Markdown de mission (summary<ID>.md, mdread.js) est lu comme un document ; accompagné d'un YAML de la même
//              mission, il le complète (le YAML prime) ; les risques et objectifs écrits à la main sont remis en forme (mdread.tidy)
//     missing  [id] — les missions que l'opération (operation.missions) annonce et que ni la lecture ni la liste ne portent encore
//     refused  [{ name, id, reason, line?, msg? }] — reason : tooMany, tooBig, yaml (line, msg), noMission, badId, badFamily,
//              organisation, twice, alias (ancres YAML : jamais dépliées par Y.dump, audit 186)
//   Formes lues (un « pool ») : plusieurs documents séparés par « --- », une liste `missions:` de missions, une liste au premier niveau,
//   ou une seule mission (`mission: { id, type }`, la forme du CPCO).
import * as MS from '../../frame/lib/mission.js';
import * as MD from './mdread.js';

export const LIMITS = Object.freeze({
  files: 20,
  bytes: 1000000,
  missions: 200
});
/** L'identifiant d'une mission (voir frame/lib/mission.js : la règle y est écrite une fois, ici ré-exportée pour ceux qui l'importent d'ici). */
export const MISSION_ID = MS.MISSION_ID;
/** La famille d'une mission (mission.type) : « COMBAT », « MEDEVAC »… */
export const FAMILY = /^[A-Z][A-Z0-9_]{1,23}$/;
const clean = (v, n = 200) => String(v ?? '').replace(/\s+/g, ' ').trim().slice(0, n);

/** Les missions d'un texte (voir l'en-tête) ; single : le texte ne porte qu'une mission, au premier niveau. */
function docsOf(Y, text) {
  // SOG-0522 (Sécurisation) : au schéma CORE — une date non quotée reste un texte, aucune étiquette !!set, !!binary ni clé de fusion
  // « << » n'est construite ; une étiquette inconnue lève : le texte est refusé (raison yaml, à sa ligne)
  const raw = Y.loadAll(text, null, {
      schema: Y.CORE_SCHEMA
    }),
    all = raw.filter(d => d !== null && d !== undefined),
    docs = [];
  for (const d of all) {
    if (Array.isArray(d)) docs.push(...d);
    else if (d && typeof d === 'object' && !d.mission && Array.isArray(d.missions)) docs.push(...d.missions);
    else docs.push(d);
  }
  return {
    docs,
    // un « --- » laissé en tête ou en fin est un document vide de plus : ce texte ne se relit pas comme UN document, il est réécrit
    single: raw.length === 1 && all.length === 1 && docs.length === 1 && docs[0] === all[0]
  };
}

/** Lit les textes (voir l'en-tête). */
export function read(sources, {
  yaml: Y,
  known = new Map(),
  paths = new Set()
} = {}) {
  const items = [],
    refused = [],
    seen = new Set(),
    list = (Array.isArray(sources) ? sources : []).map(src => ({
      name: clean(src?.name, 120),
      text: String(src?.text ?? '')
    })),
    // un Markdown de mission n'est pas du YAML (« # Mission … » est un commentaire YAML) : il est lu à part, puis rejoint le YAML de sa mission
    isMd = x => x.text.length <= LIMITS.bytes && MD.isMissionMd(x.text) && !/^[ \t]*(schema|mission)[ \t]*:/m.test(x.text),
    mds = list.map((x, i) => isMd(x) ? {
      i,
      doc: MD.fromMarkdown(x.text)
    } : null).filter(Boolean),
    asDoc = new Map(); // index d'une source → { docs, single } déjà lus (Markdown, ou YAML complété par son Markdown)
  for (const m of mds) asDoc.set(m.i, {
    docs: [m.doc],
    single: false
  });
  // le Markdown d'une mission dont un YAML (une des sources) porte le même identifiant : fusionné sous le YAML, source du Markdown retirée
  for (const m of mds) {
    const id = clean(m.doc.mission?.id, 40);
    if (!id) continue;
    for (const [i, x] of list.entries()) {
      if (asDoc.has(i) && mds.some(o => o.i === i)) continue;
      let got = asDoc.get(i);
      if (!got) {
        try {
          got = docsOf(Y, x.text);
        } catch {
          continue;
        }
      }
      const at = got.docs.findIndex(d => clean(d?.mission?.id ?? d?.id, 40) === id);
      if (at < 0) continue;
      got.docs[at] = MD.mergeDoc(m.doc, got.docs[at]);
      got.single = false;
      asDoc.set(i, got);
      asDoc.delete(m.i);
      break;
    }
  }
  for (const [i, src] of list.entries()) {
    if (!asDoc.has(i) && mds.some(m => m.i === i)) continue;
    const name = src.name,
      text = src.text;
    if (i >= LIMITS.files) {
      refused.push({
        name,
        id: '',
        reason: 'tooMany'
      });
      continue;
    }
    if (text.length > LIMITS.bytes) {
      refused.push({
        name,
        id: '',
        reason: 'tooBig'
      });
      continue;
    }
    let got;
    try {
      got = asDoc.get(i) || docsOf(Y, text);
      // les risques et objectifs écrits à la main : un texte à une seule mission n'est réécrit que si la remise en forme a changé quelque chose
      for (const d of got.docs)
        if (MD.tidy(d)) got.single = false;
    } catch (e) {
      refused.push({
        name,
        id: '',
        reason: 'yaml',
        line: Number.isInteger(e?.mark?.line) ? e.mark.line + 1 : 0,
        msg: clean(e?.reason || e?.message, 120)
      });
      continue;
    }
    for (const doc of got.docs) {
      const m = MS.readMission(doc),
        id = clean(m?.id, 40),
        family = clean(m?.type, 40).toUpperCase(),
        no = reason => refused.push({
          name,
          id,
          reason
        });
      if (items.length >= LIMITS.missions) {
        no('tooMany');
        continue;
      }
      if (!m) no('noMission');
      else if (!MISSION_ID.test(id)) no('badId');
      else if (!FAMILY.test(family)) no('badFamily');
      else if (m.organisation) no('organisation');
      else if (seen.has(id)) no('twice');
      else if (MS.shapeOf(doc)) no('alias'); // audit 186 : jamais déplié par Y.dump (une bombe d'alias figerait l'écriture)
      else {
        seen.add(id);
        const k = known.get(id),
          own = k?.folder && k?.file ? `missions/${k.folder}/${k.file}` : '',
          path = own || `missions/${id[0]}_${family}/${id}/mission${id}.yaml`,
          out = got.single ? text : Y.dump(doc, {
            lineWidth: 160,
            noRefs: true
          });
        if (out.length > LIMITS.bytes) {
          no('tooBig');
          continue;
        }
        items.push({
          id,
          family,
          title: clean(m.title),
          series: clean(m.subtype, 80),
          airline: MS.airlineCode(doc?.mission?.airline ?? doc?.airline),
          path,
          text: out,
          doc,
          exists: !!k || paths.has(path)
        });
      }
    }
  }
  // les missions que l'opération annonce (operation.missions) : celles que la lecture ou la liste ne portent pas encore
  const have = new Set([...items.map(i => i.id), ...known.keys()]),
    missing = [...new Set(items.flatMap(i => Array.isArray(i.doc?.operation?.missions) ? i.doc.operation.missions : []).map(x => clean(x,
        40))
      .filter(x => MISSION_ID.test(x)))].filter(x => !have.has(x)).slice(0, 40);
  return {
    items,
    refused,
    missing
  };
}
