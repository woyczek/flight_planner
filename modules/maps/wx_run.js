// V3 maps — le nom du run d'un modèle météo (SOG-0715) : « AROME 12 h » tant que le run est récent, « AROME, run du 29/11 à 12 h UTC (il y a 28 h) »
// quand il a plus de 12 heures (la prévision lue hors connexion est celle que le cadre garde sur l'appareil : son âge se dit en mots, la règle de
// SOG-0527 (3) : toute valeur de météo dit sa source et son âge, en alerte au-delà de 12 h). Code pur : ni page, ni stockage ; le texte
// (quatre langues) vient de texts.js par la fonction `say` que l'appelant passe ; l'âge est écrit par le formateur de durée de la suite
// (frame/lib/time.js, fmtDur : celui de l'âge de la météo de Carburant), jamais par un second.
//
// API :
//   RUN_OLD_S → 12 h, en secondes : au-delà, l'âge du run est dit ;
//   runOld(runSec, nowMs) → vrai si le run a plus de 12 h (la ligne est alors en alerte, comme l'âge de la météo de Carburant) ;
//   runLabel(name, runSec, nowMs, say) → le nom du run : '' sans nom de modèle ; le nom seul sans heure de run lisible ; « {nom} {h} h »
//     (l'heure UTC du run) jusqu'à 12 h ; au-delà say({ m: nom, d: « jj/mm » (jour UTC du run), h: « 12 h » (heure UTC), a: l'âge (« 28 h »,
//     « 30 h 15 ») }), le texte de la langue.

import {
  fmtDur
} from '../../frame/lib/time.js';

export const RUN_OLD_S = 12 * 3600;
const two = n => String(n).padStart(2, '0');

export const runOld = (runSec, nowMs) => +runSec > 0 && nowMs / 1000 - +runSec > RUN_OLD_S;

export function runLabel(name, runSec, nowMs, say) {
  if (!name) return '';
  const t = +runSec;
  if (!(t > 0)) return name;
  const d = new Date(t * 1000),
    age = nowMs / 1000 - t;
  if (!(age > RUN_OLD_S)) return `${name} ${d.getUTCHours()} h`;
  return say({
    m: name,
    d: `${two(d.getUTCDate())}/${two(d.getUTCMonth() + 1)}`,
    h: `${two(d.getUTCHours())} h`,
    a: fmtDur(age / 60, {
      wholeHour: true
    })
  });
}
