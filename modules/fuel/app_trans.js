// V3 fuel — la transition d'approche choisie par défaut (SOG-0751, règle SOG-0569 : l'approche dans la continuité de l'arrivée). Quand
// une approche est choisie, la transition dont le premier point est le DERNIER POINT CONNU de l'arrivée (la fin de la STAR choisie,
// sinon le dernier point de la route avant le terrain) est prise d'elle-même ; s'il y en a plusieurs, ou aucune, rien n'est pris ; un
// choix du pilote n'est jamais remplacé (l'appelant ne l'applique qu'au choix de l'approche, avant toute transition). Module pur, aucune
// écriture ; les fiches et la route sont des entrées non fiables (identifiants bornés).
//
// API :
//   lastKnownFix(star, points, arr) → l'identifiant du dernier point connu de l'arrivée, ou '' : le dernier point de la STAR (fiche
//     choisie, hors approche interrompue et seuils), sinon le dernier point de la route qui n'est pas le terrain d'arrivée.
//   defaultAppTrans(transitions, fix) → l'identifiant de la SEULE transition dont le premier point est `fix`, sinon null.

/** Un identifiant de point lisible (2 à 12 signes), en capitales ; '' sinon. */
const fixId = v => {
  const s = String(v ?? '').trim().toUpperCase();
  return /^[A-Z0-9]{2,12}$/.test(s) ? s : '';
};

/** Le dernier point connu de l'arrivée (voir l'en-tête). */
export function lastKnownFix(star, points, arr) {
  const pts = (Array.isArray(star?.points) ? star.points : []).filter(p => p?.phase !== 'missed' && !/^RW\d/i.test(String(p?.id ?? '')));
  const end = fixId(pts.at(-1)?.id);
  if (end) return end;
  const ad = fixId(arr),
    route = (Array.isArray(points) ? points : []).map(p => fixId(p?.id)).filter(Boolean);
  while (route.length && route.at(-1) === ad) route.pop();
  return route.at(-1) || '';
}

/** La transition qui commence au dernier point connu, quand elle est la seule (voir l'en-tête). */
export function defaultAppTrans(transitions, fix) {
  const f = fixId(fix);
  if (!f) return null;
  const hit = (Array.isArray(transitions) ? transitions : []).filter(r => typeof r?.id === 'string' && fixId(r.points?.[0]?.id) === f);
  return hit.length === 1 ? hit[0].id : null;
}
