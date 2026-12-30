// V3 cpco — UN geste de « Mes disponibilités », écrit sur la semaine telle qu'elle est (l'ergonome, 30 déc. 2026 ; banc test/gesture.html, N368).
//
// Le même pilote a deux appareils : la semaine peut changer pendant qu'une feuille est ouverte, ou entre la lecture et l'écriture. Un geste ne
// touche que SES plages : la semaine est relue, la plage tenue par la feuille retrouvée par ses heures et sa catégorie (dispos.js removeRange),
// le geste appliqué, puis l'écriture est CONDITIONNELLE (ctx.data.put avec expect : le texte lu). Refusée, tout recommence, sans question au
// pilote. Pas de heldDoc (frame/lib/held_doc.js) : sa question fait choisir entre deux semaines entières, ici il n'y a rien à choisir.
//
// writeGesture(data, ops, change, held) → { ok, gone, unreadable, doc, error }
//   data       : la couche de données du cadre (read, get, put, remove) ;
//   ops        : le contexte de dispos.js ({ tri, week, now, cats }) ;
//   change(doc): la semaine lue (motifs remis ; sans held, null quand elle n'a pas de fichier) → le document à écrire, null : rien ;
//   held       : la plage que le geste remplace ou supprime ({ start, end, cat }), déjà ôtée du document donné à change.
//   ok : écrit ; gone : la plage tenue n'existe plus, rien n'est écrit ; doc : la semaine lue ou écrite, quand elle est connue ; error : l'écriture en échec ;
//   unreadable : le fichier de la semaine a un texte qui n'est pas du JSON (tronqué, marqueurs de fusion) : rien n'est écrit par-dessus.
// restartWeek(data, ops, text) → { ok, changed, doc, error } : « Recommencer cette semaine à vide » (l'ergonome, 30 déc. 2026 ; N379), le seul
//   geste qui écrit par-dessus un fichier illisible, après la question de l'écran. text : le texte illisible que le pilote a vu ; un fichier qui
//   a changé depuis, ou qui se lit, reste tel quel (changed). Rien n'est perdu sur l'appareil : le texte et les motifs sont d'abord gardés à
//   côté (dispos.js unreadablePath, une copie par semaine, la dernière) ; sans cette copie, rien n'est écrit. Aucun écran ne la montre : elle
//   attend « Reprendre la dernière version lisible ». Les motifs partent après l'écriture, jamais avant.
// Le motif d'une indisponibilité s'écrit d'abord, sur l'appareil seul (dispos.js splitReasons) ; un geste qui n'aboutit pas remet ceux d'avant.
import * as D from './dispos.js';
import {
  isBroken
} from './register.js'; // un texte qui n'est pas du JSON n'est pas « pas de fichier »

const TEXT_MAX = 8 * 1024 *
  1024; // ce qu'une lecture d'un document accepte (frame/store/frame_data.js READ_CAP) : au-delà, pas de copie, donc pas d'écriture
const TRIES = 5; // reprises au plus : un fichier qui change sans fin ne retient pas l'écran

export async function writeGesture(data, ops, change, held = null) {
  const path = D.weekPath(ops.tri, ops.week),
    why = D.reasonsPath(ops.tri, ops.week);
  if (!path || !why) return {
    ok: false
  };
  const keep = reasons => reasons ? data.put(why, reasons) : data.remove(why),
    before = await Promise.resolve().then(() => data.get(why)).catch(() => null);
  let touched = false;
  /** Les motifs d'avant, remis quand le geste n'aboutit pas. */
  const restore = async () => {
    if (touched) await Promise.resolve().then(() => keep(before)).catch(() => {});
  };
  try {
    for (let n = 0; n < TRIES; n++) {
      const env = await Promise.resolve().then(() => data.read(path)).catch(() => null);
      if (isBroken(env)) {
        await restore();
        return {
          ok: false,
          unreadable: true
        };
      }
      const doc = D.joinReasons(env?.value ?? null, before, ops),
        base = held ? D.removeRange(doc, ops, held) : doc;
      if (held && !base) {
        await restore();
        return {
          ok: false,
          gone: true,
          doc
        };
      }
      const next = change(base),
        out = next && D.splitReasons(next, ops);
      if (!out) {
        await restore();
        return {
          ok: false,
          doc
        };
      }
      if (out.reasons || before) {
        touched = true;
        await keep(out.reasons);
      }
      const r = await data.put(path, out.shared, {
        expect: {
          text: env?.text ?? null
        }
      });
      if (!r?.stale) return {
        ok: true,
        doc: next
      };
    }
    throw new Error(`the week changed ${TRIES} times while it was written`);
  } catch (error) {
    await restore();
    return {
      ok: false,
      error
    };
  }
}

/** La semaine illisible remplacée par une semaine sans plage (voir l'en-tête). */
export async function restartWeek(data, ops, text) {
  const path = D.weekPath(ops.tri, ops.week),
    why = D.reasonsPath(ops.tri, ops.week),
    aside = D.unreadablePath(ops.tri, ops.week),
    doc = D.putBack(null, ops, []);
  if (!path || !why || !doc) return {
    ok: false
  };
  try {
    const env = await data.read(path);
    if (!isBroken(env) || env.text !== text) return {
      ok: false,
      changed: true
    };
    if (text.length > TEXT_MAX) throw new Error(`${path}: too large to be kept`);
    const last = await data.get(aside);
    await data.put(aside, {
      schema: 1,
      path,
      text,
      reasons: await data.get(why),
      kept_at: new Date(ops.now).toISOString()
    });
    const r = await data.put(path, doc, {
      expect: {
        text
      }
    });
    if (r?.stale) {
      await (last ? data.put(aside, last) : data.remove(aside)); // rien n'a été remplacé : la copie d'avant reste la dernière
      return {
        ok: false,
        changed: true
      };
    }
  } catch (error) {
    return {
      ok: false,
      error
    };
  }
  await Promise.resolve().then(() => data.remove(why)).catch(() => {}); // un motif resté là ne se rattache à aucune plage
  return {
    ok: true,
    doc
  };
}
