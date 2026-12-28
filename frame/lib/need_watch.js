// V3 frame — la veille de ce dont le vol a besoin (le lot « le pays dont le vol a besoin », 24 déc. 2026 ; la règle de l'utilisateur du 23 déc. : « un pays se lit dès qu'un vol en a BESOIN »).
// Chaque lecture du vol courant (la veille de frame/app.js) est donnée à `feed(vol)` ; `run(vol)` n'est appelé que si ce que le vol demande a CHANGÉ depuis le dernier appel. Pure : jamais d'écran, jamais de DOM, AUCUN minuteur.
//
//   · RÈGLE DE L'UTILISATEUR (24 déc. 2026) : « un champ n'agit jamais à la touche ; un délai de repos n'est pas une conformité ». Cette veille n'a donc aucun délai : elle ne réagit qu'aux
//     écritures du vol, et ce sont les ÉCRIVAINS du vol (Carburant, la Carte) qui n'écrivent qu'à la sortie du champ ou à la validation ; un écrivain qui écrit à la touche est CE QU'ON CORRIGE chez lui ;
//   · le vol d'exemple (`example: true`, la démo) ne construit rien : il n'est pas lu, pas gardé comme « dernier appel » ; dès que la marque tombe, le vol est un vol ordinaire ;
//   · une écriture qui ne change pas la clé (une heure, un niveau, un carburant, une position du GPS) n'appelle rien ; une clé revenue à celle du dernier appel non plus ;
//   · un échec de `run` est avalé (aerodb dit lui-même ce qui manque) et la même clé ne le relance pas ;
//   · deux demandes ne se chevauchent jamais : chacune attend la fin de la précédente (AeroDB prend un pays à la fois ; une lecture de `need` ne voit pas un travail qui n'est pas encore parti).
// Ce que `run` appelle (aerodb.reference.need puis take) est donné par app.js : la signature d'AeroDB est figée chez elle (frame/aerodb/INTEGRATION.md).
import {
  flightIcaos
} from './current_flight.js?v=0';

/** { feed(vol) } ; `run(vol)` : async ; `keyOf(vol)` : ce que le vol demande, en une chaîne (par défaut la liste de ses terrains) ; '' : rien à demander. */
export function createNeedWatch({
  run,
  keyOf = f => flightIcaos(f).join(',')
} = {}) {
  let last = '', // la clé du dernier appel
    chain = Promise.resolve(); // la file : une demande à la fois
  return {
    /** Le vol courant tel qu'il vient d'être lu (null : aucun). */
    feed(flight) {
      if (typeof run !== 'function') return;
      if (flight?.example === true) return; // la démo ne construit rien, et ne change pas ce qui a été appelé
      const k = keyOf(flight);
      if (!k || k === last) return;
      last = k;
      chain = chain.then(() => run(flight)).catch(() => {
        /* aerodb dit lui-même ce qui manque ; la même clé ne relance pas */
      });
    }
  };
}
