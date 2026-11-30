// V3 fuel — SOG-0736 (3) (l'ergonome, train 24) : la phrase du contrôle lancé par « Copier pour Eurocontrol ». La copie est faite d'abord
// (le presse-papiers écrit dans le geste), le contrôle part aussitôt ; son résultat est dit sous la route et par une notification.
// Sorti de module.js (plafond I65). Ce fichier ne lit ni n'écrit rien.
//
// API :
//   TX : les trois phrases, français seul (dette SOG-0680).
//   copySaid(out, tt, fail) → la phrase du résultat : out = { n } (le contrôle fait, n écarts dits sous la route ; 0 : aucun) ou
//     { cause } (pas de contrôle : une phrase déjà dite à l'écran, reprise sans son point final ; `fail` sans cause) ; tt(rangée, valeurs).

export const TX = {
  copyChecked: ['Route copiée. Le contrôle y trouve {n} erreur(s) : voir sous la route.'],
  copyCheckOk: ['Route copiée, contrôle sans erreur.'],
  copyNoCheck: ['Route copiée sans contrôle : {cause}.']
};

/** SOG-0736 (3) : la phrase du résultat (voir l'en-tête) ; une cause qui commence par une majuscule suivie d'une minuscule passe en
 *  minuscule après les deux-points (« Le poste… » → « le poste… »), un sigle reste tel quel. */
export function copySaid(out, tt, fail = '') {
  if (Number.isFinite(out?.n)) return out.n ? tt(TX.copyChecked, {
    n: out.n
  }) : tt(TX.copyCheckOk);
  const c = String(out?.cause || fail).trim().replace(/[\s.…]+$/, '');
  return tt(TX.copyNoCheck, {
    cause: /^\p{Lu}\p{Ll}/u.test(c) ? c[0].toLowerCase() + c.slice(1) : c
  });
}
