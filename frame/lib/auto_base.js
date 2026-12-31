// V3 cadre — « Tenir ma base à jour d'office » : UNE définition pour AeroDB, Features (la Carte, la Route) et Réglages (la case), pas trois lignes recopiées
// (l'ergonome, 31 déc. 2026). La case écrit `autoBase` (booléen) dans `device/settings.json` : PAR APPAREIL, jamais synchronisé ; absent = cochée ;
// seule la décoche écrit false. Décochée : votre base n'est mise à jour qu'à votre geste et un cycle plus récent n'est plus signalé ; les données
// gardées restent utilisables ; la météo et les routes NAT du jour ne dépendent pas de cette case (les routes NAT se relisent à l'ouverture d'un
// écran, la météo à la demande, sans lire la case). Donc : coché pour tout sauf exactement `false` (fichier absent, illisible, clé absente, toute autre valeur).
//   import { autoBaseOf, readAutoBase } from '../../frame/lib/auto_base.js';
//   autoBaseOf(doc)         pur : la valeur d'un document de réglages déjà lu (doc?.autoBase !== false)
//   await readAutoBase(reader)   lit device/settings.json par `reader.read(path, { policy: 'cache', cached: true })` (le lecteur de la couche de données
//                           ou de son adaptateur) : ce que l'appareil TIENT, jamais le dépôt (un device/settings.json commité par un membre ne décoche rien chez qui
//                           ne l'a pas écrit : Sécurisation, 31 déc. 2026, comme aerodb/held.js) ; ne lève jamais : une lecture qui échoue vaut « coché »
// Pas de réseau, pas de stockage, pas d'écriture : la case de Réglages écrit le fichier, ce module le lit.

/** Le fichier des réglages de l'appareil. */
export const AUTO_BASE_PATH = 'device/settings.json';

/** Vrai pour tout sauf exactement `false` (un texte « false », 0, null : cochée). */
export const autoBaseOf = doc => doc?.autoBase !== false;

/** La valeur lue par `reader` (jamais une exception : un lecteur absent, qui lève ou qui rejette vaut « coché »). */
export async function readAutoBase(reader) {
  const r = await Promise.resolve().then(() => reader?.read?.(AUTO_BASE_PATH, {
    policy: 'cache',
    cached: true
  })).catch(() => null);
  return autoBaseOf(r?.value);
}
