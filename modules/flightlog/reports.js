// V3 flightlog — les vols des comptes rendus du dépôt, de TOUS les auteurs (SOG-0988) : les enregistrements V3 de cr/reports/**.json et le
// registre V2 cr/missions.yaml (lu comme texte puis par js-yaml), chacun par model.js fromReport. UNE lecture, deux lecteurs : Mes vols
// (qui garde les siens, byMe) et l'état des aéronefs (aircraft/fleet_state.js, qui compte tous ceux d'un aéronef partagé).
// crFlights(ctx, alive) → { v3: [vol], v2: [vol] } ; alive() faux (écran quitté) : la lecture s'arrête là et rend ce qu'elle a.
import * as F from './model.js';

/** Les vols des comptes rendus du dépôt ; un fichier illisible ou sans métadonnées est passé, jamais une erreur. */
export async function crFlights(ctx, alive = () => true) {
  const v3 = [],
    v2 = [];
  for (const p of ((await ctx.data.list('cr/reports/')) || []).filter(x => x.endsWith('.json'))) {
    if (!alive()) return {
      v3,
      v2
    };
    // un compte rendu à la fois : un fichier mal formé (posé par n'importe quel pilote du dépôt partagé) est passé seul, les autres restent
    try {
      const r = await ctx.data.get(p);
      if (r?.metadata) v3.push(F.fromReport(r, p));
    } catch {
      // ce compte rendu manque, rien d'autre
    }
  }
  if (!alive()) return {
    v3,
    v2
  };
  const text = await ctx.data.get('cr/missions.yaml');
  if (alive() && typeof text === 'string' && text.trim()) {
    try {
      if (!globalThis.jsyaml) await import(new URL('../../frame/lib/js-yaml.min.js', import.meta.url).href);
      const doc = globalThis.jsyaml.load(text);
      for (const m of Array.isArray(doc?.missions) ? doc.missions : []) {
        try {
          if (m && typeof m === 'object') v2.push(F.fromReport(m));
        } catch {
          // cette ligne du registre manque, les suivantes restent
        }
      }
    } catch {
      // registre V2 illisible : ses vols manquent, rien d'autre
    }
  }
  return {
    v3,
    v2
  };
}
/** Les vols de `me` (trigramme), ou sans auteur noté ; tous sans trigramme. */
export const byMe = (list, me) => list.filter(f => !me || !f.by || f.by === me);
