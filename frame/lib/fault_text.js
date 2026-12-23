/* La phrase d'une FAUTE DU LANCEUR, dite par l'ÉCRAN : UNE fonction, quatre langues (alpha 7, l'ergonome, 23 déc. 2026).
   Règle : le lanceur donne le CODE (tools/launch.py FAULTS : denied, missing, network, invalid, failed, reserved), l'écran a les MOTS ; la phrase constante du lanceur (anglaise, faite pour sa
   console) ne se dessine jamais, dans aucune langue, et le texte d'une exception non plus. Tout écran qui montre une faute du lanceur passe par `faultWords`.
   Code pur : ni DOM, ni réseau, ni stockage. Rangs : [fr, en, de, es], comme les textes du cadre (t(row)). */

/** Les codes du lanceur, dans l'ordre de sa liste (tools/launch.py FAULTS ; `reserved` : un identifiant réservé (ANON), l'écran qui le sait dit lui-même quel champ, la phrase d'ici est celle des autres), puis `shelf-failed` : le refus RÉEL de la garde de publication (A1d, tools/data_sync.py : la copie de sauvegarde des fichiers gardés a échoué à l'étape de réception, avant l'envoi : rien n'est parti). */
export const FAULT_CODES = ['denied', 'missing', 'network', 'invalid', 'failed', 'reserved', 'shelf-failed'];

const NB = '\u202f'; // l'espace fine insécable du français avant les deux-points (écrite à la source)

/** Vrai pour la réponse du lanceur qui porte un code de la liste (`{ code: 'denied', message }`) : c'est elle que `faultWords` dit ; toute autre réponse garde son propre texte. Une réponse sans code de la liste n'est pas une faute pour un écran qui a sa propre liste de causes (il dit sa cause, ou « cause non reconnue » : jamais le code, ni « erreur du lanceur »). */
export const isFault = r => !!r && typeof r === 'object' && FAULT_CODES.includes(r.code);

/** La phrase d'un code, en rang [fr, en, de, es].
 *  - `code` : un code de FAULT_CODES, ou la réponse du lanceur ({ code, message } : seul le code est lu, jamais le message) ; tout autre (inconnu, absent, une réponse sans code) dit
 *    « erreur du lanceur » comme `failed` — jamais un texte recopié.
 *  - `action` : ce que l'écran appelant faisait, UN groupe nominal à majuscule (« L’enregistrement de la clé »), en rang [fr, en, de, es] ; une chaîne seule sert aux quatre langues.
 *  - `opts` : un nom de site (chaîne) ou { site, paired }. `site` : pour `network`, le site qui ne répond pas (« GitLab ne répond pas. ») ; sans lui, « {action} : pas de réseau. ». `paired` : vrai sur un appareil
 *    relié (sans fenêtre du lanceur) : le détail est « sur le poste du lanceur » au lieu de « dans la fenêtre noire du lanceur » (le mot du tutoriel d'installation). Les noms sont posés tels quels (aucun motif de remplacement). */
export function faultWords(code, action, opts) {
  const site = typeof opts === 'string' ? opts : opts?.site,
    paired = !!(opts && typeof opts === 'object' && opts.paired);
  const c = code && typeof code === 'object' ? code.code : code;
  const k = FAULT_CODES.includes(c) ? c : 'failed';
  const a = i => Array.isArray(action) ? String(action[i] ?? '') : String(action ?? '');
  if (k === 'network' && site) return [`${site} ne répond pas.`, `${site} does not answer.`, `${site} antwortet nicht.`, `${site} no responde.`];
  if (k === 'denied') return [`${a(0)}${NB}: accès refusé à un fichier de ce poste.`, `${a(1)}: access to a file on this computer was refused.`,
    `${a(2)}: Zugriff auf eine Datei dieses Rechners verweigert.`, `${a(3)}: acceso denegado a un archivo de este equipo.`
  ];
  if (k === 'missing') return [`${a(0)}${NB}: un fichier ou un dossier manque.`, `${a(1)}: a file or a folder cannot be found on this computer.`,
    `${a(2)}: Eine Datei oder ein Ordner fehlt.`, `${a(3)}: falta un archivo o una carpeta.`
  ];
  if (k === 'network') return [`${a(0)}${NB}: pas de réseau.`, `${a(1)}: no network.`, `${a(2)}: kein Netz.`, `${a(3)}: sin red.`];
  // un REFUS n'est pas une panne (l'ergonome, 23 déc. 2026) : la cause, puis la sortie, sans « erreur du lanceur » ni fenêtre noire
  if (k === 'invalid') return [`${a(0)} n’a pas abouti${NB}: une valeur saisie n’est pas acceptée. Vérifiez la saisie.`, `${a(1)} did not complete: a value you entered is not accepted. Check what you entered.`,
    `${a(2)} ist nicht gelungen: Ein eingegebener Wert wird nicht akzeptiert. Prüfen Sie Ihre Eingabe.`, `${a(3)} no se completó: un valor introducido no se acepta. Revise lo que ha introducido.`
  ];
  if (k === 'reserved') return [`${a(0)} n’a pas abouti${NB}: un identifiant saisi est réservé. Choisissez-en un autre.`, `${a(1)} did not complete: an identifier you entered is reserved. Choose another one.`,
    `${a(2)} ist nicht gelungen: Eine eingegebene Kennung ist reserviert. Wählen Sie eine andere.`, `${a(3)} no se completó: un identificador introducido está reservado. Elija otro.`
  ];
  // le détail n'est qu'à la console du lanceur : sa fenêtre noire (le mot du tutoriel d'installation) ; un appareil relié n'en a pas : le poste du lanceur
  const where = paired ? ['sur le poste du lanceur', 'on the launcher’s workstation', 'auf dem Rechner des Starters',
    'en el equipo del lanzador'
  ] : ['dans la fenêtre noire du lanceur', 'in the launcher’s black window', 'im schwarzen Fenster des Starters',
    'en la ventana negra del lanzador'
  ];
  // la garde de publication (A1d) : l'envoi s'est arrêté avant de partir (la phrase de l'ergonome, 30 déc. 2026) ; le mot « fusionné » ni « modifié » n'y est
  if (k === 'shelf-failed') return [`${a(0)} n’a pas abouti${NB}: rien n’a été envoyé. Le détail est ${where[0]}.`, `${a(1)} did not complete: nothing was sent. The detail is ${where[1]}.`,
    `${a(2)} ist nicht gelungen: nichts wurde gesendet. Die Einzelheiten stehen ${where[2]}.`, `${a(3)} no se completó: no se ha enviado nada. El detalle está ${where[3]}.`
  ];
  return [`${a(0)} n’a pas abouti${NB}: erreur du lanceur. Le détail est ${where[0]}.`, `${a(1)} did not complete: launcher error. The detail is ${where[1]}.`,
    `${a(2)} ist nicht gelungen: Fehler des Starters. Die Einzelheiten stehen ${where[2]}.`, `${a(3)} no se completó: error del lanzador. El detalle está ${where[3]}.`
  ];
}

/** Les codes d'AVERTISSEMENT d'une réponse réussie du lanceur (`{ ok: true, …, warning: '<code>' }`) : un code court, jamais une phrase. */
export const WARNING_CODES = ['merge-pending'];

/** La phrase d'un code d'avertissement, en rang [fr, en, de, es] ; `null` pour tout autre (absent, inconnu : l'écran ne dit rien, il ne recopie jamais un texte du lanceur).
 *  - `merge-pending` (verbe company-site, 23 déc. 2026) : le site est écrit et son hôte confirmé, le commit suivra. L'écran dit UNE NOTE d'information, donnée une fois, en encre ordinaire (jamais une alerte : le pilote n'a rien à faire) ; ni la fusion ni data/ ne sont nommés (la phrase de l'ergonome, 23 déc. 2026). */
export function warningWords(code) {
  const c = code && typeof code === 'object' ? code.warning : code;
  if (c !== 'merge-pending') return null;
  return ['Site enregistré sur ce poste. Il partira avec le reste à la prochaine synchronisation.',
    'Site saved on this computer. It will go out with the rest at the next synchronisation.',
    'Website auf diesem Rechner gespeichert. Sie wird mit dem Rest bei der nächsten Synchronisierung gesendet.',
    'Sitio guardado en este equipo. Saldrá con el resto en la próxima sincronización.'
  ];
}
