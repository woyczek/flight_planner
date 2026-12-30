// V3 flightlog — les vols des comptes rendus du dépôt, de TOUS les auteurs (SOG-0988) : les enregistrements V3 de cr/reports/**.json et le
// registre V2 cr/missions.yaml (lu comme texte puis par js-yaml), chacun par model.js fromReport. UNE lecture, deux lecteurs : Mes vols
// (qui garde les siens, byMe) et l'état des aéronefs (aircraft/fleet_state.js, qui compte tous ceux d'un aéronef partagé).
// crFlights(ctx, alive) → { v3: [vol], v2: [vol], bad: [immatriculation | ''] } ; alive() faux (écran quitté) : la lecture s'arrête là et rend
// ce qu'elle a. bad : un compte rendu illisible (passé) par entrée — son immatriculation quand elle se lit, '' sinon (l'état des aéronefs le dit).
// Jamais le nom du fichier : il ne va pas à l'écran.
import * as F from './model.js';

/** L'immatriculation d'un compte rendu illisible, si elle se lit encore (un texte) ; '' sinon. Rien d'autre n'en est lu. */
function regOf(r) {
  try {
    const x = r?.aircraft?.[0]?.registration ?? r?.registration;
    return typeof x === 'string' ? x.replace(/\s+/g, '').toUpperCase().slice(0, 12) : '';
  } catch {
    return '';
  }
}

/** Les vols des comptes rendus du dépôt ; un fichier illisible ou sans métadonnées est passé, jamais une erreur. */
export async function crFlights(ctx, alive = () => true) {
  const v3 = [],
    v2 = [],
    bad = [],
    empty = []; // les .json listés dont la lecture ne rend rien (pas du JSON, lecture échouée) : jugés après la boucle
  // UNE passe du cadre (data.heldDocs, frame/INTEGRATION.md sous `data.cached`) quand l'appareil tient TOUS les comptes rendus à la révision
  // de l'arbre : chaque valeur vient de la Map, aucune lecture un à un ; rien de la Map n'est gardé au-delà de cette lecture. Sinon (null : un
  // compte rendu pas encore descendu, ou une couche sans heldDocs) : la liste et les lectures, comme avant.
  const docs = typeof ctx.data.heldDocs === 'function' ? await Promise.resolve().then(() => ctx.data.heldDocs('cr/reports/')).catch(() =>
      null) : null,
    pass = docs instanceof Map,
    read = pass ? async p => docs.get(p) ?? null: p => ctx.data.get(p);
  if (!alive()) return {
    v3,
    v2,
    bad
  };
  for (const p of ((pass ? [...docs.keys()] : await ctx.data.list('cr/reports/')) || []).filter(x => x.endsWith('.json'))) {
    if (!alive()) return {
      v3,
      v2,
      bad
    };
    // un compte rendu à la fois : un fichier mal formé (posé par n'importe quel pilote du dépôt partagé) est passé seul, les autres restent
    let r = null;
    try {
      r = await read(p);
      if (r === null || r === undefined || typeof r === 'string') empty.push(
        p); // un .json lisible qui n'est pas un compte rendu : passé, pas compté
      else if (r?.metadata) v3.push(F.fromReport(r, p));
    } catch {
      bad.push(regOf(r)); // ce compte rendu manque ; l'état de son aéronef le dit
    }
  }
  if (!alive()) return {
    v3,
    v2,
    bad
  };
  // Sécurisation, 30 déc. 2026 : un .json qui ne se lit pas compte comme un compte rendu illisible dont l'aéronef ne se lit pas — s'il est TENU
  // par l'appareil (heldPaths) : un fichier de l'arbre pas encore descendu, ou supprimé entre la liste et la lecture, n'est pas illisible.
  // Sans heldPaths (la couche réduite de Carburant, qui ne sert que ce que l'appareil tient), ou servi par la passe (tout y est tenu), tout
  // rien lu compte.
  if (empty.length) {
    const held = !pass && typeof ctx.data.heldPaths === 'function' ? new Set(await Promise.resolve().then(() => ctx.data.heldPaths(
        'cr/reports/'))
      .catch(() => [])) : null;
    if (!alive()) return {
      v3,
      v2,
      bad
    };
    for (const p of empty)
      if (!held || held.has(p)) bad.push('');
  }
  const text = await ctx.data.get('cr/missions.yaml');
  if (alive() && typeof text === 'string' && text.trim()) {
    try {
      if (!globalThis.jsyaml) await import(new URL('../../frame/lib/js-yaml.min.js', import.meta.url).href);
      const doc = globalThis.jsyaml.load(text);
      for (const m of Array.isArray(doc?.missions) ? doc.missions : []) {
        try {
          if (m && typeof m === 'object') v2.push(F.fromReport(m));
        } catch {
          bad.push(regOf(m)); // cette ligne du registre manque, les suivantes restent
        }
      }
    } catch {
      // registre V2 illisible : ses vols manquent, rien d'autre
    }
  }
  return {
    v3,
    v2,
    bad
  };
}
/** Les vols de `me` (trigramme), ou sans auteur noté ; tous sans trigramme. */
export const byMe = (list, me) => list.filter(f => !me || !f.by || f.by === me);
