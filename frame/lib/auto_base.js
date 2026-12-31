// V3 cadre — « Tenir ma base à jour d'office » : UNE définition pour AeroDB, Features (la Carte, la Route) et Réglages (la case), pas trois lignes recopiées
// (l'ergonome, 31 déc. 2026). La case écrit `autoBase` (booléen) dans `device/settings.json` : PAR APPAREIL, jamais synchronisé ; absent = cochée ;
// seule la décoche écrit false. Décochée : rien n'est relu sans le geste et un cycle plus récent n'est plus signalé (les données gardées restent
// utilisables). Donc : coché pour tout sauf exactement `false` (fichier absent, illisible, clé absente, toute autre valeur).
//   import { autoBaseOf, readAutoBase } from '../../frame/lib/auto_base.js';
//   autoBaseOf(doc)         pur : la valeur d'un document de réglages déjà lu (doc?.autoBase !== false)
//   await readAutoBase(reader)   lit device/settings.json par `reader.read(path, { policy: 'cache' })` (le lecteur de la couche de données ou de
//                           son adaptateur, comme base_absent.js lit device/level.json) ; ne lève jamais : une lecture qui échoue vaut « coché »
// Pas de réseau, pas de stockage, pas d'écriture : la case de Réglages écrit le fichier, ce module le lit.

/** Le fichier des réglages de l'appareil. */
export const AUTO_BASE_PATH = 'device/settings.json';

/** Vrai pour tout sauf exactement `false` (un texte « false », 0, null : cochée). */
export const autoBaseOf = doc => doc?.autoBase !== false;

/** La valeur lue par `reader` (jamais une exception : un lecteur absent, qui lève ou qui rejette vaut « coché »). */
export async function readAutoBase(reader) {
  const r = await Promise.resolve().then(() => reader?.read?.(AUTO_BASE_PATH, {
    policy: 'cache'
  })).catch(() => null);
  return autoBaseOf(r?.value);
}
