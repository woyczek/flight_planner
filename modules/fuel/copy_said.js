// V3 fuel — SOG-0736 (3) (l'ergonome, train 24) : la phrase du contrôle lancé par « Copier pour Eurocontrol ». La copie est faite d'abord
// (le presse-papiers écrit dans le geste), le contrôle part aussitôt ; son résultat est dit sous la route et par une notification.
// Sorti de module.js (plafond I65). Ce fichier ne lit ni n'écrit rien.
//
// API :
//   TX : les quatre phrases, français seul (dette SOG-0680).
//   copySaid(out, tt, fail, rows = TX) → la phrase du résultat (rows : les quatre phrases ; SOG-0752 : celles d'IVAO) : out = { n, incomplete } (le contrôle fait, n écarts dits sous la route ; 0 : aucun,
//     dit « aucun écart détecté » seulement d'un contrôle COMPLET, SOG-0081) ou { cause } (pas de contrôle : une phrase déjà dite à
//     l'écran, reprise sans son point final ; `fail` sans cause) ; tt(rangée, valeurs).
//   keptOf(route, rcheck, violations) → le résultat d'une route déjà contrôlée et inchangée, ou null : prise du calcul (route.from
//     'engine' : route.checkN, ses lignes d'écart comptées à la prise comme « Contrôler » les compte, sinon `violations` ; route.incomplete)
//     ou jugée par « Contrôler » sur CE texte (rcheck). route vient de data/ : une entrée non fiable, bornée.
//   good(out) → vrai d'un contrôle complet sans écart (la notification « ok »).

export const TX = {
  // l'ergonome (30/11, à la lecture du diff) : l'écran dit « écart », pas « erreur » ; un contrôle incomplet ne dit jamais « aucun écart »
  copyChecked: ['Route copiée. Le contrôle y trouve {n} écart(s) : voir sous la route.'],
  copyCheckOk: ['Route copiée. Contrôle : aucun écart détecté.'],
  copyIncomplete: ['Route copiée. Contrôle incomplet faute de données : à vérifier sous la route.'],
  copyNoCheck: ['Route copiée sans contrôle : {cause}.']
};

/** SOG-0736 (3) : la phrase du résultat (voir l'en-tête) ; une cause qui commence par une majuscule suivie d'une minuscule passe en
 *  minuscule après les deux-points (« Le poste… » → « le poste… »), un sigle reste tel quel. */
export function copySaid(out, tt, fail = '', rows = TX) {
  if (Number.isFinite(out?.n)) return tt(out.n ? rows.copyChecked : out.incomplete ? rows.copyIncomplete : rows.copyCheckOk, {
    n: out.n
  });
  const c = String(out?.cause || fail).trim().replace(/[\s.…]+$/, '');
  return tt(rows.copyNoCheck, {
    cause: /^\p{Lu}\p{Ll}/u.test(c) ? c[0].toLowerCase() + c.slice(1) : c
  });
}

/** Le résultat d'une route déjà contrôlée et inchangée, ou null (voir l'en-tête). */
export function keptOf(route, rcheck, violations = 0) {
  const r = route && typeof route === 'object' ? route : {},
    n = Number.isInteger(r.checkN) && r.checkN >= 0 && r.checkN <= 300 ? r.checkN : violations;
  if (r.from === 'engine') return {
    n,
    incomplete: r.incomplete === true
  };
  return rcheck && rcheck.text === String(r.text || '') && Number.isFinite(rcheck.n) ? {
    n: rcheck.n,
    incomplete: rcheck.incomplete === true
  } : null;
}

/** Un contrôle complet sans écart. */
export const good = out => out?.n === 0 && !out.incomplete;
