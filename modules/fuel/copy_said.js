// V3 fuel — SOG-0736 (3) (l'ergonome, train 24) : la phrase du contrôle lancé par « Copier pour Eurocontrol ». La copie est faite d'abord
// (le presse-papiers écrit dans le geste), le contrôle part aussitôt ; son résultat est dit sous la route et par une notification.
// Sorti de module.js (plafond I65). Ce fichier ne lit ni n'écrit rien.
//
// API :
//   PORTAL, PORTAL_TX, portalLine(lang, esc) : le lien du portail d'Eurocontrol sous « Copier pour Eurocontrol » (31 déc. 2026).
//   TX : les quatre phrases, français seul (dette SOG-0680).
//   copySaid(out, tt, fail, rows = TX, step) → la phrase du résultat (rows : les quatre phrases ; SOG-0752 : celles d'IVAO et de
//     VATSIM, où {s} est step, le nom de l'étape Route tel que la barre des étapes le dit) : out = { n, incomplete } (le contrôle fait, n écarts dits sous la route ; 0 : aucun,
//     dit « aucun écart détecté » seulement d'un contrôle COMPLET, SOG-0081) ou { cause } (pas de contrôle : une phrase déjà dite à
//     l'écran, reprise sans son point final ; `fail` sans cause) ; tt(rangée, valeurs).
//   keptOf(route, rcheck, violations) → le résultat d'une route déjà contrôlée et inchangée, ou null : prise du calcul (route.from
//     'engine' : route.checkN, ses lignes d'écart comptées à la prise comme « Contrôler » les compte, sinon `violations` ; route.incomplete)
//     ou jugée par « Contrôler » sur CE texte (rcheck). route vient de data/ : une entrée non fiable, bornée.
//   good(out) → vrai d'un contrôle complet sans écart (la notification « ok »).
//
// SOG-0771 (l'ergonome, 01/12 : « un verdict gardé avec une route est un fait DATÉ, jamais une phrase au présent ») : une route prise du
// calcul garde, en valeurs fermées et sans rien du poste, `checked` = { on : le jour du calcul (AAAA-MM-JJ, UTC), rad : l'édition des
// règles RAD (rad.start, « Valid From »), reading : la lecture des règles par le moteur (rad.reading, l'entier RULES_READING d'AeroDB) }.
//   KEPT : les phrases de l'écran, quatre langues ; « copied » : la tête de la copie.
//   stampOf(rad, at) → { on, rad, reading } (les valeurs lues bornées ; '' ou null quand elles manquent).
//   nowOf(n) → { rad, reading, n } : les règles en vigueur, d'après une réponse du moteur reçue dans la séance (n : sa réponse lue).
//   keptState(route, rcheck, now, taken, lang) → null (rien de gardé) ou { state, out, key, d, r } :
//     1 : le contrôle de la séance (« Contrôler » sur CE texte, ou la route prise d'une réponse de la séance : taken) — out comme
//         keptOf, dit au présent ;
//     2 : mêmes règles et même lecture que celles de la séance, OU les règles en vigueur pas encore apprises dans la séance (now nul :
//         l'ergonome, choix A — « à refaire » affirmerait un besoin inconnu, et retirerait le seul verdict d'un téléphone ou d'un poste
//         sans classeurs) — out avec `d` (le jour dit) et `r` (le jour des règles dit), la phrase datée qui nomme ses règles ;
//     3 : verdict NON redit (out absent) — key 'redo' (un calcul ou un contrôle de la séance a appris d'autres règles ou une autre
//         lecture, d), 'redoOld' (la route n'a pas ces valeurs : prise avant SOG-0771).
//     4 : SOG-0954 (l'ergonome, 18/12) — la route prise d'un calcul SANS classeur RAD (route.noRad) : jamais un verdict « contrôlé » ;
//         sa ligne est celle de noRad (route_refused.js noRadSpan), jusqu'à ce qu'elle soit recalculée (aucun contrôle ne la valide après
//         coup) ; out : celui de la prise (incomplet), redit par la copie.
//   keptLine(k, tt) → la phrase de l'écran (états 2, 3 et 4), '' sinon.
//   takeStamp(R) → ce que la prise d'un itinéraire de la liste R (S.ralts) écrit sur la route : checked (stampOf) et noRad.
//   canCheck(engine, now) → « Contrôler » est-il possible : un lanceur qui sait calculer, et pas une réponse de la séance sans classeur RAD
//     (ni sans édition des règles, ni marquée noRad).
//   copyOut(k) → ce que la copie redit : l'out des états 1 et 2 ; en état 3 (l'ergonome : la copie copie TOUT DE SUITE, ne lance aucun
//     contrôle — un bouton fait ce que dit son nom, le presse-papiers peut être refusé après une attente, un même texte partout ; le
//     texte copié reste le message OACI seul, jamais un verdict) { redo: true, d } : « Route copiée. Le contrôle de la suite est à refaire
//     (dernier : {d}). », sans la parenthèse quand le jour n'a pas été gardé ; « Contrôler » est sous la ligne, la notification ne le
//     redonne pas ; null sans verdict gardé (la copie lance alors son contrôle, SOG-0736 (3)).
//   restamp(rcheck, n) → ce qu'un contrôle de la séance réécrit sur une route prise : checkN, incomplete, violations, checked (le jour
//     du résultat : celui du cache du poste quand la réponse en vient, sinon aujourd'hui).
//   keptItem(k, tt, canCheck, checkRow, level) → la ligne typée de l'écran (SOG-0924 temps 1, frame/lib/typed_lines.js) : son texte
//     [data-rkepttext], « Contrôler » [data-rkeptgo] à côté dans l'état 3 seulement, quand le contrôle est possible (sinon la cause en
//     place le dit) ; null dans l'état 1 ou sans route ; SOG-0787 (l'ergonome, A) : bloquante (au rouge de l'erreur) quand elle dit des
//     écarts (une règle connue enfreinte), un contrôle discret sinon.

import {
  noRadSpan,
  TX as RFX
} from './route_refused.js'; // SOG-0954 : la phrase noRad et son lien

/** Le portail d'Eurocontrol où coller la copie (l'utilisateur, 31 déc. 2026 : « ajouter le lien dans le volet ne mange pas de pain » ;
 *  l'ergonome, même jour : un lien que le pilote ouvre lui-même, https, nouvel onglet, sans référent, adresse FIXE sans paramètre, rien du
 *  vol dedans ; la suite ne contacte pas ce site, ni clic automatique ni surbrillance dans sa page). « Free Text Editor » : le libellé du
 *  site, en anglais partout. */
export const PORTAL = 'https://www.public.nm.eurocontrol.int/PUBPORTAL/gateway/spec/index.html';
export const PORTAL_TX = [
  ['À coller sur ', 'le portail d’Eurocontrol ↗', ', dans « Free Text Editor ».'],
  ['Paste it on ', 'the Eurocontrol portal ↗', ', in “Free Text Editor”.'],
  ['Im ', 'Eurocontrol-Portal ↗', ' unter „Free Text Editor“ einfügen.'],
  ['Péguelo en ', 'el portal de Eurocontrol ↗', ', en «Free Text Editor».']
];
/** La ligne sous « Copier pour Eurocontrol » : le lien du portail dans sa phrase ; lang : 'fr' | 'en' | 'de' | 'es'. */
export function portalLine(lang, esc) {
  const [a, link, b] = PORTAL_TX[['fr', 'en', 'de', 'es'].indexOf(lang)] || PORTAL_TX[0];
  return `<p class="f-muted" data-fplportal>${esc(a)}<a href="${PORTAL}" target="_blank" rel="noopener noreferrer">${esc(link)}</a>${esc(b)}</p>`;
}

export const TX = {
  // l'ergonome (30/11, à la lecture du diff) : l'écran dit « écart », pas « erreur » ; un contrôle incomplet ne dit jamais « aucun écart »
  copyChecked: ['Route copiée. Le contrôle y trouve {n} écart(s) : voir sous la route.',
    'Route copied. The check finds {n} deviation(s) there: see under the route.',
    'Route kopiert. Die Prüfung findet dort {n} Abweichung(en): siehe unter der Route.',
    'Ruta copiada. La comprobación encuentra allí {n} desviación(es): véase bajo la ruta.'
  ],
  copyCheckOk: ['Route copiée. Contrôle : aucun écart détecté.',
    'Route copied. Check: no deviation found.',
    'Route kopiert. Prüfung: keine Abweichung gefunden.',
    'Ruta copiada. Comprobación: ninguna desviación detectada.'
  ],
  copyIncomplete: ['Route copiée. Contrôle incomplet faute de données : à vérifier sous la route.',
    'Route copied. Check incomplete for lack of data: to check under the route.',
    'Route kopiert. Prüfung unvollständig wegen fehlender Daten: unter der Route zu prüfen.',
    'Ruta copiada. Comprobación incompleta por falta de datos: a comprobar bajo la ruta.'
  ],
  copyNoCheck: ['Route copiée sans contrôle : {cause}.',
    'Route copied without a check: {cause}.',
    'Route kopiert ohne Prüfung: {cause}.',
    'Ruta copiada sin comprobación: {cause}.'
  ]
};

/** SOG-0771 : les phrases du verdict gardé (voir l'en-tête), quatre langues. */
export const KEPT = {
  // l'ergonome : « à partir du » dit seul que des règles postérieures au contrôle sont celles à venir (le moteur lit les règles en
  // vigueur à la DATE DU VOL ; pas de garde)
  dated0: ['Contrôle du {d}, règles en vigueur à partir du {r} : aucun écart détecté.',
    'Check of {d}, rules in force from {r}: no deviation found.',
    'Prüfung vom {d}, Regeln gültig ab {r}: keine Abweichung gefunden.',
    'Comprobación del {d}, reglas vigentes a partir del {r}: ninguna desviación detectada.'
  ],
  datedN: ['Contrôle du {d}, règles en vigueur à partir du {r} : {n} écart(s).',
    'Check of {d}, rules in force from {r}: {n} deviation(s).',
    'Prüfung vom {d}, Regeln gültig ab {r}: {n} Abweichung(en).',
    'Comprobación del {d}, reglas vigentes a partir del {r}: {n} desviación(es).'
  ],
  datedInc: ['Contrôle du {d}, règles en vigueur à partir du {r} : non vérifiable.',
    'Check of {d}, rules in force from {r}: not verifiable.',
    'Prüfung vom {d}, Regeln gültig ab {r}: nicht überprüfbar.',
    'Comprobación del {d}, reglas vigentes a partir del {r}: no verificable.'
  ],
  redo: ['Contrôle du {d} à refaire : les règles ou leur lecture ont changé depuis.',
    'Check of {d} to be redone: the rules or their reading have changed since.',
    'Prüfung vom {d} zu wiederholen: die Regeln oder ihre Auslegung haben sich seitdem geändert.',
    'Comprobación del {d} por rehacer: las reglas o su lectura han cambiado desde entonces.'
  ],
  redoOld: ['Contrôle à refaire : il date d’une version précédente.', 'Check to be redone: it dates from an earlier version.',
    'Prüfung zu wiederholen: sie stammt aus einer früheren Version.', 'Comprobación por rehacer: data de una versión anterior.'
  ],
  copied: ['Route copiée.', 'Route copied.', 'Route kopiert.', 'Ruta copiada.'],
  redoLast: ['Le contrôle de la suite est à refaire (dernier : {d}).', 'The suite’s check must be redone (last: {d}).',
    'Die Prüfung der Suite ist zu wiederholen (zuletzt: {d}).', 'La comprobación de la suite debe rehacerse (última: {d}).'
  ],
  redoNoDay: ['Le contrôle de la suite est à refaire.', 'The suite’s check must be redone.', 'Die Prüfung der Suite ist zu wiederholen.',
    'La comprobación de la suite debe rehacerse.'
  ]
};

/** SOG-0736 (3) : la phrase du résultat (voir l'en-tête) ; une cause qui commence par une majuscule suivie d'une minuscule passe en
 *  minuscule après les deux-points (« Le poste… » → « le poste… »), un sigle reste tel quel. step : le nom de l'étape Route
 *  (TX.stepNames du module), {s} des phrases d'IVAO et de VATSIM (SOG-0752), jamais retapé. */
export function copySaid(out, tt, fail = '', rows = TX, step = null) {
  // SOG-0771 : un verdict gardé de l'état 2 se redit daté, tel que l'écran le dit, après la tête de la copie
  if (out?.redo) return `${tt(rows.copied || KEPT.copied)} ${tt(out.d ? KEPT.redoLast : KEPT.redoNoDay, { d: out.d })}`; // SOG-0771
  if (out?.d) return `${tt(rows.copied || KEPT.copied)} ${keptLine({ state: 2, out, d: out.d, r: out.r }, tt)}`;
  if (Number.isFinite(out?.n)) return tt(out.n ? rows.copyChecked : out.incomplete ? rows.copyIncomplete : rows.copyCheckOk, {
    n: out.n,
    s: step && tt(step)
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

/** SOG-0771 : une date AAAA-MM-JJ réelle, sinon ''. */
const dayOk = v => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v) && Number.isFinite(Date.parse(`${v}T00:00:00Z`)) ? v : '';
/** SOG-0771 : un entier de lecture des règles (0 à 1 000 000), sinon null. */
const readingOk = v => Number.isInteger(v) && v >= 0 && v <= 1e6 ? v : null;
/** SOG-0771 : le jour dit dans la langue de l'écran (UTC : le jour gardé, jamais décalé par le fuseau du poste). */
const dayWords = (on, lang) => new Date(`${on}T12:00:00Z`).toLocaleDateString(lang || 'fr', {
  timeZone: 'UTC'
});

/** SOG-0771 : les trois valeurs gardées à la prise (voir l'en-tête). */
export function stampOf(rad, at) {
  const t = Date.parse(at || '');
  return {
    on: Number.isFinite(t) ? new Date(t).toISOString().slice(0, 10) : '',
    rad: dayOk(rad?.start),
    reading: readingOk(rad?.reading)
  };
}

/** SOG-0771 : les règles en vigueur d'après une réponse de la séance (voir l'en-tête). */
export const nowOf = n => ({
  rad: dayOk(n?.rad?.start),
  reading: readingOk(n?.rad?.reading),
  n
});

/** SOG-0771 : l'état du verdict gardé (voir l'en-tête) ; route vient de data/ : une entrée non fiable, bornée. */
export function keptState(route, rcheck, now, taken, lang) {
  const r = route && typeof route === 'object' ? route : {};
  // SOG-0954 : une route prise d'un calcul sans RAD garde sa marque (vrai seulement si vrai : une entrée de data/), avant tout verdict
  if (r.from === 'engine' && r.noRad === true) return {
    state: 4,
    key: 'noRad',
    out: keptOf(r, null)
  };
  if (rcheck && rcheck.text === String(r.text || '') && Number.isFinite(rcheck.n)) return {
    state: 1,
    out: {
      n: rcheck.n,
      incomplete: rcheck.incomplete === true
    }
  };
  if (r.from !== 'engine') return null;
  const out = keptOf(r, null, Number.isInteger(r.violations) && r.violations > 0 && r.violations <= 300 ? r.violations : 0),
    k = r.checked && typeof r.checked === 'object' ? r.checked : {},
    on = dayOk(k.on),
    rad = dayOk(k.rad),
    reading = readingOk(k.reading),
    d = on ? dayWords(on, lang) : '';
  if (taken && taken === String(r.text || '')) return {
    state: 1,
    out
  };
  if (!on || !rad || reading === null) return {
    state: 3,
    key: 'redoOld'
  };
  if (now && (now.rad !== rad || now.reading !== reading)) return {
    state: 3,
    key: 'redo',
    d
  };
  const rw = dayWords(rad, lang);
  return {
    state: 2,
    out: {
      ...out,
      d,
      r: rw
    },
    d,
    r: rw
  };
}

/** SOG-0771 : « Contrôler » est-il possible (voir l'en-tête). */
export const canCheck = (engine, now) => !!engine && !(now && (!now.rad || now.n?.noRad === true));

/** SOG-0771 : ce que la copie redit d'un verdict gardé (voir l'en-tête). */
export const copyOut = k => k?.state === 3 ? {
  redo: true,
  d: k.d || ''
} : k?.out || null;

/** SOG-0771 : la phrase de l'écran d'un verdict gardé (états 2 et 3), '' sinon. */
export function keptLine(k, tt) {
  if (k?.state === 4) return tt(RFX.noRad).replace(/[[\]]/g, ''); // SOG-0954 : la phrase, sans les crochets du lien
  if (k?.state === 3) return tt(KEPT[k.key] || KEPT.redoOld, {
    d: k.d
  });
  if (k?.state !== 2) return '';
  const o = k.out || {};
  return tt(o.incomplete ? KEPT.datedInc : o.n ? KEPT.datedN : KEPT.dated0, {
    d: k.d,
    r: k.r,
    n: o.n
  });
}

/** SOG-0532 (4) : le nombre des règles connues que la route enfreint — celle prise d'un calcul (route.violations, une entrée de data/ :
 *  entier borné) seulement quand son verdict est celui de la séance (SOG-0771 : k, keptState, état 1 ; sinon il est dit daté ou à refaire),
 *  sinon le jugement de « Contrôler » sur CE texte ; 0 sinon. */
export function violationsOf(route, rcheck, k) {
  const r = route && typeof route === 'object' ? route : {},
    n = v => Number.isInteger(v) && v > 0 && v <= 300 ? v : 0;
  if (r.from === 'engine') return k?.state === 1 ? n(r.violations) : 0;
  return rcheck && rcheck.text === String(r.text || '') ? n(rcheck.violations) : 0;
}

/** SOG-0771 : ce qu'un contrôle de la séance réécrit sur une route prise (voir l'en-tête). */
export const restamp = (rcheck, n) => ({
  checkN: rcheck.n,
  incomplete: rcheck.incomplete === true,
  violations: rcheck.violations || 0,
  checked: stampOf(n?.rad, n?.cache?.at || new Date().toISOString()),
  ...(n?.noRad === true ? {
    noRad: true // SOG-0954 : un contrôle sans RAD marque la route ; aucun ne retire la marque (seul un nouveau calcul pris le fait)
  } : {})
});

/** SOG-0771, SOG-0954 : ce que la prise d'un itinéraire de la liste R (S.ralts : n, computed_at) écrit sur la route (voir l'en-tête). */
export const takeStamp = R => ({
  checked: stampOf(R?.n?.rad, R?.computed_at),
  noRad: R?.n?.noRad === true
});

/** SOG-0771 : la ligne du verdict gardé sous la route (voir l'en-tête). */
export function keptItem(k, tt, canCheck, checkRow, level) {
  const line = k?.state > 1 ? keptLine(k, tt) : '';
  if (!line) return null;
  const vio = k?.state === 2 && k.out?.n > 0 && !k.out.incomplete, // SOG-0787 : des règles connues enfreintes, dites datées
    esc = v => String(v ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  return {
    kind: vio ? 'block' : k.state === 4 ? 'reserve' : 'check',
    html: k.state === 4 ? `<span data-rkepttext data-rnorad>${noRadSpan(tt, level)}</span>` : `<span data-rkepttext>${esc(line)}</span>`,
    gesture: k.state === 3 && canCheck ? {
      label: tt(checkRow),
      act: 'rcheck',
      attrs: {
        'data-do': 'rcheck',
        'data-rkeptgo': true
      }
    } : null
  };
}

/** Un contrôle complet sans écart. */
export const good = out => out?.n === 0 && !out.incomplete;
