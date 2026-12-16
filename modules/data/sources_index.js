// V3 data — la liste des sources À PROFIL, lue de l'index GÉNÉRÉ (frame/aerodb/sources/index.json, tools/build_sources_index.py : AeroDB, SOG-0741), jamais écrite ici (SOG-0743 point 2).
// Trois listes écrites à la main (les sources dont l'ENR 3.2 se dépose en PDF, celles dont la main est à l'utilisateur, celles que le tableau de couverture connaît) nommaient chaque
// État l'un après l'autre : un État ajouté comme profil (l'Autriche, la Finlande) n'y était pas. Elles se lisent désormais de l'index, qui vient du dépôt : ce que le lanceur ou le dépôt
// disent est une entrée non fiable (identifiants bornés, valeurs de listes fermées, textes bornés ; les textes montrés passent par esc au moment de l'écrire dans la page).
//
// API (pur, sauf `loadSourcesIndex` qui lit le fichier et `setSourcesIndex` qui garde la lecture) :
//   parseSourcesIndex(doc) → [{ id, zone, publisher, country, intake: [voies], hand, personal }] — les entrées valides seules, 64 au plus, sans doublon d'identifiant ;
//   setSourcesIndex(doc) / sourcesIndex() → garde / rend la dernière lecture (vide tant que rien n'est lu : les trois listes sont alors celles des sources écrites, sans profil) ;
//   loadSourcesIndex(fetchFn?) → lit le fichier une fois par montage (jamais d'exception : un fichier absent ou illisible laisse la lecture précédente) ;
//   profileIds(idx?), pdfEnrIds(idx?), handIds(idx?) → les identifiants : tous, ceux qui se déposent en PDF (voie deposit-pdf), ceux qui attendent un fichier (main « only » ET une voie de dépôt : PDF, paquet, pages).

import {
  setEadZones,
  setHandSources,
  setPackageZones
} from './model_status.js';
import {
  setEadDeposits,
  setEadSources,
  setPackageSources
} from './model_countries.js';

/** L'adresse de l'index, relative à ce fichier (déclaré dans meta.files : gardé hors ligne). */
export const INDEX_URL = '../../frame/aerodb/sources/index.json';
/** Un identifiant de source : le motif du schéma des profils et de `aero_cycles.SOURCE_ID` (2 à 24 signes). */
export const SOURCE_ID = /^[a-z][a-z0-9_]{1,23}$/;
const ZONE = /^[a-z0-9_-]{2,12}$/;
/** Les voies d'entrée que le schéma des profils connaît (liste fermée) et les mains que le lanceur dit. */
export const INTAKE_WAYS = Object.freeze(['deposit-pdf', 'deposit-package', 'deposit-pages', 'fetch', 'ead']);
export const HANDS = Object.freeze(['only', 'fallback', 'none']);
const MAX_SOURCES = 64;
/** Le nom d'un hôte, s'il est dans l'index généré (SOG-0746 : la phrase d'un refus de l'éditeur nomme l'hôte) ; '' sinon. */
const HOSTNAME = /^[a-z0-9][a-z0-9.-]{2,79}$/i;
/** Un texte du dépôt : une chaîne sans caractère de contrôle, bornée ; '' sinon. */
const text = (v, max = 80) => typeof v === 'string' ? v.replace(/[\p{Cc}\p{Zl}\p{Zp}]/gu, ' ').trim().slice(0, max) : '';

/** Les sources d'un document d'index lu du dépôt : une entrée mal formée est écartée, jamais devinée. */
export function parseSourcesIndex(doc) {
  const out = [],
    seen = new Set();
  if (doc === null || typeof doc !== 'object' || doc.schema !== 1 || !Array.isArray(doc.sources)) return out;
  for (const s of doc.sources.slice(0, MAX_SOURCES)) {
    if (s === null || typeof s !== 'object' || typeof s.id !== 'string' || !SOURCE_ID.test(s.id) || seen.has(s.id)) continue;
    if (typeof s.zone !== 'string' || !ZONE.test(s.zone) || !Array.isArray(s.intake) || s.intake.length < 1 || s.intake.length > 2)
      continue;
    if (!s.intake.every(w => INTAKE_WAYS.includes(w)) || !HANDS.includes(s.hand)) continue;
    seen.add(s.id);
    out.push({
      id: s.id,
      zone: s.zone,
      publisher: text(s.publisher),
      country: text(s.country),
      intake: [...s.intake],
      hand: s.hand,
      personal: s.personal === true,
      host: typeof s.host === 'string' && HOSTNAME.test(s.host) ? s.host : ''
    });
  }
  return out;
}

let kept = [];
/** Garde la lecture d'un document d'index (les entrées valides) ; rend la liste gardée. */
export function setSourcesIndex(doc) {
  kept = parseSourcesIndex(doc);
  setHandSources(handIds(
    kept)); // le calcul pur de l'état (model_status.js) n'importe rien : c'est ici qu'on lui dit quelles sources attendent un fichier
  setEadZones(eadIds(kept).map(id => kept.find(s => s.id === id).zone)); // et quelles zones se lisent par le geste EAD
  setEadSources(eadIds(kept)); // et quelles sources (leur régime est `ead`)
  setEadDeposits(eadIds(kept).filter(id => kept.find(s => s.id === id).intake.length ===
    2)); // celles dont le dépôt à la main reste possible (`[ead, dépôt]`)
  setPackageZones(packageIds(kept).map(id => kept.find(s => s.id === id).zone)); // les zones dont le paquet se prend au geste (SOG-0746)
  setPackageSources(packageIds(kept)); // et quelles sources (leur régime est `package`)
  return kept;
}
export const sourcesIndex = () => kept;
export const profileIds = (idx = kept) => idx.map(s => s.id);
export const pdfEnrIds = (idx = kept) => idx.filter(s => s.intake.includes('deposit-pdf')).map(s => s.id);
/** Les sources qui ATTENDENT un fichier : la main est à l'utilisateur seul ET une voie de dépôt (PDF de l'ENR 3.2, paquet comme le SIA, NATS…) ; aucun verbe du lanceur ne prend leur fichier : « cycle dépassé » ou « manquant » est dit par la ligne de la source, jamais promis au bouton. */
/** Les sources que le lanceur lit avec l'accès EAD de l'utilisateur : celles dont la PREMIÈRE voie d'entrée est `ead` (SOG-0745 : `[ead]` seul ; SOG-0772 : `[ead, dépôt]` aussi, le dépôt à la main restant possible). Un profil dont `ead` n'est pas la première voie reste à son régime. */
export const eadIds = (idx = kept) => idx.filter(s => s.intake[0] === 'ead').map(s => s.id);
/** Les sources dont le PAQUET complet se prend sur le site de l'éditeur au geste de l'utilisateur : EXACTEMENT les voies `fetch` et `deposit-package` (SOG-0746, lot E ; le dépôt à la main reste la sortie des refus). */
export const packageIds = (idx = kept) => idx.filter(s => s.intake.length === 2 && s.intake.includes('fetch') && s.intake.includes(
  'deposit-package')).map(s => s.id);
export const handIds = (idx = kept) => idx.filter(s => s.hand === 'only' && s.intake.some(w => w.startsWith('deposit-'))).map(s => s.id);

/** Lit l'index une fois (un montage) ; le fichier est du dépôt : une réponse de plus de 256 Ko n'est pas lue. Rend la liste gardée, vide si rien n'a pu être lu. */
export async function loadSourcesIndex(fetchFn = globalThis.fetch) {
  try {
    const r = await fetchFn(new URL(INDEX_URL, import.meta.url), AbortSignal.timeout ? {
      signal: AbortSignal.timeout(3000)
    } : undefined);
    if (!r?.ok) return kept;
    const t = await r.text();
    if (t.length > 262144) return kept;
    return setSourcesIndex(JSON.parse(t));
  } catch {
    return kept;
  }
}
