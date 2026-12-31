// V3 fuel — la ligne d'un calcul ou d'un contrôle de route que le lanceur n'a pas rendu (SOG-0206 : la cause, jamais « n'a pas répondu »
// sans raison, avec « Réessayer »). Sorti de routeAskRun de module.js (règle « on extrait ce qu'on touche », SOG-0658), sans changer le
// comportement. Ce fichier ne lit ni n'écrit rien. SOG-0954 (l'ergonome, 18/12) : sans classeur RAD, le calcul n'est plus refusé ; sa
// réponse porte noRad, et la LIGNE d'avertissement est ici (noRadHtml, noRadSpan), avec le lien vers la ligne du RAD dans Données (SOG-0125).
//
// API : refusedHtml(n, act, h, said) → le HTML de la ligne ; n : la réponse lue, refusée (route_engine.js normalize : { ok: false, reason,
//   message }) ; act : 'compute' | 'check' (le geste que « Réessayer » refait) ; h = { tt(rangée, valeurs), esc, TX (les textes de
//   module.js : rFail, rRetry) }. TX : les textes de ce fichier, quatre langues. Le message du lanceur, qui nomme un travail, n'est pas
//   montré au pilote quand la raison a sa phrase. waitFree(launcher, refus, libellé, relance) → la phrase du poste occupé (SOG-0658),
//   la demande mise en attente. noRadHtml(n, tt) → la ligne d'une réponse noRad (« » sinon) ; noRadSpan(tt) → la même phrase, pour une
//   ligne typée (sous la route prise, au niveau « Auto »).
//   Alpha 7 (l'ergonome par le relais, 23 déc. 2026) : une FAUTE DU LANCEUR (invalid, failed, toute raison sans phrase) est dite par faultWords
//   (frame/lib/fault_text.js, Frame), avec l'action que l'écran nomme (ACTION) ; le message du lanceur ne va jamais à l'écran. refusedText(n,
//   act, tt, launcher) → la phrase seule (la notification de la copie). Les causes de ROUTE (no-airways…) ont leur ligne : route_none.js.

import {
  faultWords,
  isFault
} from '../../frame/lib/fault_text.js'; // la phrase d'une faute du lanceur, par son code (alpha 7)
import * as RN from './route_none.js'; // une cause de route (classes 1 et 3) : ses mots, jamais « erreur du lanceur »
import * as RAD from './rad_need.js'; // alpha 7, RAD automatique : l'état de la prise que la ligne noRad dit
import {
  levelReason
} from '../../frame/lib/aircraft_field.js'; // la raison d'un geste fermé par le niveau : un motif, un texte (l'ergonome, 21 déc. 2026)

export const TX = {
  // une cause de route d'un contrôle ou d'un calcul refusé (l'ergonome, 23 déc. 2026, les trois classes) : l'action, puis la cause de route_none.js
  causeLine: ['{a}\u202f: {c}.', '{a}: {c}.', '{a}: {c}.', '{a}: {c}.'],
  // SOG-0833 : un lanceur plus ancien que ses fichiers sur le disque (409 « code-changed ») — la phrase de Données (TX.refused['code-changed'],
  // 182de1f0b), mot pour mot dans les quatre langues
  codeChanged: ['Le lanceur de ce poste est plus ancien que ses fichiers sur le disque : relancez-le, puis recommencez.',
    'This workstation’s launcher is older than its files on the disk: restart it, then start again.',
    'Der Starter dieses Rechners ist älter als seine Dateien auf dem Datenträger: starten Sie ihn neu und beginnen Sie dann erneut.',
    'El lanzador de este equipo es más antiguo que sus archivos en el disco: reinícielo y vuelva a empezar.'
  ],
  // SOG-0658 (l'ergonome) : la demande qu'un poste occupé met en attente, son libellé dans « En attente : {libellé} » (le cadre) ; français
  // seul (SOG-0680)
  waitCompute: ['Calcul de la route', 'Route computation', 'Routenberechnung', 'Cálculo de la ruta'],
  waitCheck: ['Contrôle de la route', 'Route check', 'Routenprüfung', 'Control de la ruta'],
  waitNat: ['Relecture des routes NAT', 'Reading the NAT tracks again', 'NAT-Tracks erneut lesen', 'Releer las rutas NAT'],
  // SOG-0954 (l'ergonome, 18/12, ses mots dans les quatre langues) : une route calculée sans classeur RAD ; entre crochets, le lien vers la
  // ligne du RAD dans Données (SOG-0125)
  noRad: [
    'Route calculée sans contrôle RAD : le classeur RAD n’est pas importé. Le validateur d’EUROCONTROL peut la refuser. [Importez-le dans Données] pour la contrôler.',
    'Route calculated without RAD check: the RAD workbook is not imported. The EUROCONTROL validator may reject it. [Import it in Data] to check it.',
    'Route ohne RAD-Prüfung berechnet: Die RAD-Arbeitsmappe ist nicht importiert. Der EUROCONTROL-Validator kann sie ablehnen. [Importieren Sie sie unter Daten], um sie zu prüfen.',
    'Ruta calculada sin control RAD: el libro RAD no está importado. El validador de EUROCONTROL puede rechazarla. [Impórtelo en Datos] para controlarla.'
  ],
  // alpha 7, RAD automatique (lot n° 10, décision D6 de l'ergonome, le français mot pour mot ; EN, DE, ES : nos traductions, à relire) : ce que dit la ligne
  // noRad quand le poste prend le RAD de lui-même (rad_need.js) — en cours, arrivé (avec « Recalculer avec le RAD »), refusé (code HTTP {r}), fichier
  // illisible, et la phrase générale d'une cause sans phrase propre (jamais le texte brut du lanceur)
  radRun: ['Route calculée sans les restrictions du RAD : téléchargement en cours.',
    'Route calculated without the RAD restrictions: download in progress.',
    'Route ohne die RAD-Beschränkungen berechnet: Download läuft.',
    'Ruta calculada sin las restricciones del RAD: descarga en curso.'
  ],
  radLanded: ['Les restrictions du RAD sont maintenant sur ce poste.',
    'The RAD restrictions are now on this workstation.',
    'Die RAD-Beschränkungen liegen jetzt auf diesem Rechner.',
    'Las restricciones del RAD están ahora en este puesto.'
  ],
  radRedo: ['Recalculer avec le RAD', 'Recompute with the RAD', 'Mit dem RAD neu berechnen', 'Recalcular con el RAD'],
  radRefused: ['RAD : le site d’Eurocontrol a refusé la demande. Aucune autre ne sera faite avant le prochain cycle AIRAC.',
    'RAD: the EUROCONTROL site refused the request. No other will be made before the next AIRAC cycle.',
    'RAD: Die Website von EUROCONTROL hat die Anfrage abgelehnt. Vor dem nächsten AIRAC-Zyklus wird keine weitere gestellt.',
    'RAD: el sitio de EUROCONTROL rechazó la solicitud. No se hará otra antes del próximo ciclo AIRAC.'
  ],
  radUnread: [
    'RAD : le fichier reçu n’a pas pu être lu. Il est gardé sur ce poste ; aucune autre demande ne sera faite avant le prochain cycle AIRAC.',
    'RAD: the received file could not be read. It is kept on this workstation; no other request will be made before the next AIRAC cycle.',
    'RAD: Die empfangene Datei konnte nicht gelesen werden. Sie wird auf diesem Rechner aufbewahrt; vor dem nächsten AIRAC-Zyklus wird keine weitere Anfrage gestellt.',
    'RAD: no se pudo leer el archivo recibido. Se conserva en este puesto; no se hará otra solicitud antes del próximo ciclo AIRAC.'
  ],
  radGeneral: ['RAD : le téléchargement automatique n’a pas abouti.',
    'RAD: the automatic download did not complete.',
    'RAD: Der automatische Download ist nicht abgeschlossen worden.',
    'RAD: la descarga automática no se completó.'
  ],
  // ce que l'écran faisait, pour la phrase commune des fautes du lanceur (faultWords) : « Le téléchargement automatique du RAD : pas de réseau. »
  radAction: ['Le téléchargement automatique du RAD', 'The automatic RAD download', 'Der automatische RAD-Download',
    'La descarga automática del RAD'
  ],
  // les mêmes états quand la prise prend les POINTS FRA (rad_need.js `what` : taking, took ; le relais et l'ergonome, 31 déc. 2026 : jamais « RAD » quand seuls les
  // points FRA sont pris ; le français mot pour mot de l'ergonome ; EN, DE, ES : nos traductions, à relire) ; « both » : le RAD et les points FRA arrivés ensemble
  fraRun: ['Route calculée sans les points FRA : téléchargement en cours.',
    'Route calculated without the FRA points: download in progress.',
    'Route ohne die FRA-Punkte berechnet: Download läuft.',
    'Ruta calculada sin los puntos FRA: descarga en curso.'
  ],
  fraLanded: ['Les points FRA sont maintenant sur ce poste.',
    'The FRA points are now on this workstation.',
    'Die FRA-Punkte liegen jetzt auf diesem Rechner.',
    'Los puntos FRA están ahora en este puesto.'
  ],
  bothLanded: ['Les restrictions du RAD et les points FRA sont maintenant sur ce poste.',
    'The RAD restrictions and the FRA points are now on this workstation.',
    'Die RAD-Beschränkungen und die FRA-Punkte liegen jetzt auf diesem Rechner.',
    'Las restricciones del RAD y los puntos FRA están ahora en este puesto.'
  ],
  fraRedo: ['Recalculer avec les points FRA', 'Recompute with the FRA points', 'Mit den FRA-Punkten neu berechnen',
    'Recalcular con los puntos FRA'
  ],
  bothRedo: ['Recalculer avec le RAD et les points FRA', 'Recompute with the RAD and the FRA points',
    'Mit dem RAD und den FRA-Punkten neu berechnen',
    'Recalcular con el RAD y los puntos FRA'
  ],
  fraRefused: ['Points FRA : le site d’EUROCONTROL a refusé la demande. Aucune autre ne sera faite avant le prochain cycle AIRAC.',
    'FRA points: the EUROCONTROL site refused the request. No other will be made before the next AIRAC cycle.',
    'FRA-Punkte: Die Website von EUROCONTROL hat die Anfrage abgelehnt. Vor dem nächsten AIRAC-Zyklus wird keine weitere gestellt.',
    'Puntos FRA: el sitio de EUROCONTROL rechazó la solicitud. No se hará otra antes del próximo ciclo AIRAC.'
  ],
  fraUnread: [
    'Points FRA : le fichier reçu n’a pas pu être lu. Il est gardé sur ce poste ; aucune autre demande ne sera faite avant le prochain cycle AIRAC.',
    'FRA points: the received file could not be read. It is kept on this workstation; no other request will be made before the next AIRAC cycle.',
    'FRA-Punkte: Die empfangene Datei konnte nicht gelesen werden. Sie wird auf diesem Rechner aufbewahrt; vor dem nächsten AIRAC-Zyklus wird keine weitere Anfrage gestellt.',
    'Puntos FRA: no se pudo leer el archivo recibido. Se conserva en este puesto; no se hará otra solicitud antes del próximo ciclo AIRAC.'
  ],
  fraGeneral: ['Points FRA : le téléchargement automatique n’a pas abouti.',
    'FRA points: the automatic download did not complete.',
    'FRA-Punkte: Der automatische Download ist nicht abgeschlossen worden.',
    'Puntos FRA: la descarga automática no se completó.'
  ],
  fraAction: ['Le téléchargement automatique des points FRA', 'The automatic FRA points download',
    'Der automatische Download der FRA-Punkte',
    'La descarga automática de los puntos FRA'
  ],
  fraImport: ['Les points FRA dans Données', 'The FRA points in Data', 'Die FRA-Punkte unter Daten', 'Los puntos FRA en Datos'],
  // un échec COMPTÉ (counted: true, le lanceur ne redemandera pas avant le prochain cycle) ; jamais hors ligne (counted: false : rien de gardé)
  counted: ['Aucune autre demande ne sera faite avant le prochain cycle AIRAC.',
    'No other request will be made before the next AIRAC cycle.',
    'Vor dem nächsten AIRAC-Zyklus wird keine weitere Anfrage gestellt.', 'No se hará otra solicitud antes del próximo ciclo AIRAC.'
  ],
  radImport: ['Importer le RAD dans Données', 'Import the RAD in Data', 'RAD unter Daten importieren', 'Importar el RAD en Datos'],
  // SOG-0206 : la cause quand le travail n'a rien rendu (jamais « n'a pas répondu » sans raison), avec « Réessayer »
  // alpha 7 : ce que l'écran faisait, nommé dans la phrase d'une faute du lanceur (faultWords)
  action: {
    compute: ['Le calcul de la route', 'The route computation', 'Die Routenberechnung', 'El cálculo de la ruta'],
    check: ['Le contrôle de la route', 'The route check', 'Die Routenprüfung', 'El control de la ruta']
  },
  // les raisons qui ne sont pas des fautes du lanceur : le poste occupé, le lanceur absent, le travail arrêté
  rWhy: {
    busy: ['Le poste termine une autre opération (lecture du sol, mise à jour des données…) : réessayez dans un instant.',
      'The workstation is finishing another operation (ground reading, data update…): try again in a moment.',
      'Der Rechner beendet gerade einen anderen Vorgang (Bodenlesung, Datenaktualisierung…): gleich noch einmal versuchen.',
      'El puesto está terminando otra operación (lectura del suelo, actualización de datos…): inténtelo de nuevo en un momento.'
    ],
    offline: ['Le lanceur du poste ne répond pas : vérifiez qu’il tourne, puis réessayez.',
      'The workstation launcher does not answer: check that it is running, then try again.',
      'Der Launcher des Rechners antwortet nicht: prüfen, ob er läuft, dann erneut versuchen.',
      'El lanzador del puesto no responde: compruebe que está en marcha y vuelva a intentarlo.'
    ],
    stopped: ['Le calcul a été arrêté avant la fin (lanceur relancé ou travail annulé) : réessayez.',
      'The computation was stopped before the end (launcher restarted or job cancelled): try again.',
      'Die Berechnung wurde vor dem Ende abgebrochen (Launcher neu gestartet oder Job abgebrochen): erneut versuchen.',
      'El cálculo se detuvo antes del final (lanzador reiniciado o trabajo cancelado): inténtelo de nuevo.'
    ]
  }
};

/** Un appareil relié à un lanceur (ctx.launcher.info().lan) : le détail d'une faute est « sur le poste du lanceur » (faultWords). */
const pairedOf = launcher => {
  try {
    return !!launcher?.info?.()?.lan;
  } catch {
    return false;
  }
};
/** La phrase d'un refus (voir l'en-tête) : une raison qui n'est pas une faute du lanceur a la sienne ; sinon faultWords, par le CODE de la
 *  faute (isFault : n.code, gardé par route_engine.js run et normalize), sinon la raison (invalid, failed), jamais le message. */
export function refusedText(n, act, tt, launcher = null) {
  const action = TX.action[act === 'check' ? 'check' : 'compute'];
  if (TX.rWhy[n?.reason]) return tt(TX.rWhy[n.reason]);
  // une cause de route (route_none.js : connue, ou « cause non reconnue ») n'est jamais une faute du lanceur
  if (!isFault(n) && RN.TX.cause[n?.cause]) return tt(TX.causeLine, {
    a: tt(action),
    c: RN.causeText(n.cause, n.floor, tt, n.near)
  });
  return tt(faultWords(isFault(n) ? n.code : n?.reason, action, {
    paired: pairedOf(launcher)
  }));
}

/** La ligne du RAD dans Données (application Maintenance, source eurocontrol_rad du catalogue d'AeroDB) : le lien de la ligne noRad. */
export const RAD_DATA_HREF = '?app=maintenance#data?source=eurocontrol_rad';

const escHtml = v => String(v ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
/** Le niveau où Données s'ouvre (Maintenance › Données) : en dessous, le lien de la ligne noRad est éteint avec sa raison. */
const DATA_LEVEL = 3;
/** Les mots de la prise du RAD (rad_need.js view), en ENCRE ORDINAIRE (ce sont des états, pas des alertes) : en cours ; arrivé (la phrase, puis dessous le bouton
 *  « Recalculer avec le RAD » : le geste « Calculer », rien d'affiché ne change avant) ; refusé, illisible, cause fermée du lanceur (la phrase commune des fautes) ou
 *  dernier recours (le lien « Importer le RAD dans Données », TOUJOURS ouvert : c'est la seule sortie, D6). */
/** Les mots de chaque prise, en clés ENTIÈRES (la garde de Sécurisation, K2827 : aucun nom composé à partir de « rad ») : le RAD, les points FRA, les deux ;
 *  une phrase absente d'une prise est celle du RAD. */
const WORDS = {
  rad: {
    Run: TX.radRun,
    Landed: TX.radLanded,
    Redo: TX.radRedo,
    Refused: TX.radRefused,
    Unread: TX.radUnread,
    General: TX.radGeneral,
    Action: TX.radAction,
    Import: TX.radImport
  },
  fra: {
    Run: TX.fraRun,
    Landed: TX.fraLanded,
    Redo: TX.fraRedo,
    Refused: TX.fraRefused,
    Unread: TX.fraUnread,
    General: TX.fraGeneral,
    Action: TX.fraAction,
    Import: TX.fraImport
  },
  both: {
    Landed: TX.bothLanded,
    Redo: TX.bothRedo
  }
};
const wordsOf = (what, name) => WORDS[what]?.[name] || WORDS.rad[name];
const radWords = (v, tt) => {
  const W = name => wordsOf(v.what, name), // les mots de ce qui est pris (le RAD, les points FRA, les deux), ceux du RAD à défaut
    one = v.kind === 'running' ? tt(W('Run')) : v.kind === 'landed' ? tt(W('Landed')) : v.kind === 'refused' ? tt(W('Refused')) : v
    .kind === 'unread' ? tt(W(
      'Unread')) : v.kind === 'fault' ? tt(faultWords(v.code, W('Action'))) : tt(W('General'));
  const said = v.counted && ['fault', 'general'].includes(v.kind) ? `${one} ${tt(TX.counted)}` : one;
  return v.then ? `${said} ${radWords(v.then, tt)}` : said; // le RAD arrivé, les points FRA en échec : les deux phrases
};

function radSpan(v, tt, level) {
  const fail = v.kind === 'landed' ? v.then : v.kind === 'running' ? null : v, // l'échec qui porte le lien vers Données
    link = fail ? ` ${dataLink(tt(wordsOf(fail.what, 'Import')), level, tt)}` : '';
  const extra = v.kind === 'landed' ? `${link}<br><button type="button" data-do="rcompute" data-radredo>${escHtml(tt(wordsOf(v.what, 'Redo')))}</button>` :
    link; // sous le niveau Complet Données est fermé : le lien reste, ÉTEINT, avec sa raison (la même fonction que la ligne noRad ordinaire)
  return `<span data-noradtext data-radstate="${v.kind}" data-radwhat="${v.what || 'rad'}">${escHtml(radWords(v, tt))}${extra}</span>`;
}
// la ligne change sur place quand l'état de la prise change (la liste, la route prise, le niveau Auto ne bougent pas) ; le résultat arrive SANS geste, parfois à une
// autre étape : UNE note flottante du cadre, une seule fois, à l'arrivée (« maintenant sur ce poste ») et UNE à l'échec (la phrase de la cause) ; la ligne de l'étape
// Route reste, avec sa sortie, en encre ordinaire (jamais la note ET une ligne colorée)
RAD.onChange((s, v) => {
  const t = (row, vals) => s.ctx.t(row, vals);
  for (const el of s.body?.querySelectorAll('[data-noradtext]') || []) {
    const tpl = document.createElement('template');
    tpl.innerHTML = noRadSpan(t, s.ctx.level);
    const host = el.closest('p[data-rnorad]');
    el.replaceWith(tpl.content.firstElementChild);
    if (host) host.classList.toggle('f-warn', !v);
  }
  const n = s.radNeed,
    route = s.body?.querySelector('[data-routealts]')?.closest('section.fu-step'); // l'étape Route
  // UNE seule fonction décide de la note : elle ne paraît que si l'étape Route n'est PAS à l'écran (si le pilote la regarde, la ligne suffit : jamais la même phrase deux fois)
  if (v && v.kind !== 'running' && n?.said && !n.said[v.kind] && !route?.getClientRects().length) {
    n.said[v.kind] = true;
    s.ctx.notify(radWords(v, t), v.kind === 'landed' ? 'ok' : 'warn');
  }
});
/** SOG-0954 : la phrase noRad, son lien posé sur les mots entre crochets (HTML sûr : chaque morceau échappé). `level` : le niveau de
 *  l'appareil (ctx.level) ; sous Complet, Données est fermé : les mots du lien restent, éteints, et la phrase finit par la raison
 *  (« Au niveau Complet (Réglages) », le motif de tous les gestes fermés par le niveau, l'ergonome, 21 déc. 2026). */
export function noRadSpan(tt, level = DATA_LEVEL) {
  const [a = '', link = '', b = ''] = tt(TX.noRad).split(/[[\]]/),
    v = RAD.view(); // la prise du RAD en cours, arrivée, refusée : ses mots, à la place de la phrase noRad (une seule ligne, ici)
  if (v) return radSpan(v, tt, level);
  return `<span data-noradtext>${escHtml(a)}${dataLink(link, level, tt, b)}</span>`;
}
/** Où le niveau se règle : la carte « Affichage » des Réglages, qui porte le bloc « Niveau » (frame/settings/cards.js, data-card="display"). */
const LEVEL_HREF = '#settings?card=display';
/** Le lien vers la ligne du RAD dans Données (SOG-0125) : ouvert au niveau Complet et au-dessus ; en dessous, Données est fermé : les mots du lien restent, éteints, et la
 *  raison est écrite une fois (« Au niveau Complet (Réglages) »). after : ce qui suit le lien dans sa phrase, avant la raison. UNE fonction pour la ligne noRad et celles de la prise. */
function dataLink(label, level, tt, after = '') {
  if ((Number(level) || 1) >= DATA_LEVEL) return `<a href="${RAD_DATA_HREF}" data-radlink>${escHtml(label)}</a>${escHtml(after)}`;
  return `<span class="f-muted" data-radlink data-locked="level" aria-disabled="true">${escHtml(label)}</span>${escHtml(after)} <span class="f-muted" data-lockwhy>— ${escHtml(levelReason(DATA_LEVEL, tt)).replace(/\(([^()]*)\)$/, `(<a href="${LEVEL_HREF}" data-lvllink>$1</a>)`)}</span>`; // « (Réglages) » ouvre le réglage du niveau, pas le haut de la page
}
/** SOG-0954 : la ligne d'une réponse calculée sans RAD (n.noRad, route_engine.js normalize), au-dessus du résultat ; « » sinon. */
export const noRadHtml = (n, tt, level) => n?.noRad === true ? `<p${RAD.view() ? '' : ' class="f-warn"'} data-rnorad>${noRadSpan(tt, level)}</p>` : '';

/** SOG-0658 : un refus parce que le poste est occupé — LA demande de l'écran mise en attente par le cadre (ctx.launcher.busy.later :
 *  « En attente : {libellé} » avec « Annuler », relancée seule quand le poste est libre, encore en attente si elle est refusée de nouveau),
 *  et la phrase du cadre (busy.text : l'opération en cours et son heure, que le refus dit). '' sans le client du cadre (la phrase d'avant). */
export function waitFree(launcher, refusal, label, again) {
  const b = launcher?.busy;
  if (typeof b?.text !== 'function' || typeof b?.later !== 'function') return '';
  b.later(label, again);
  return b.text(refusal, {
    waits: true // la demande repart seule : la phrase du cadre le promet (SOG-0916 b)
  });
}
/** SOG-0916 b : le lien « Travaux du lanceur (n) » du cadre (ctx.launcher.busy.link) ; null sans liste (appareil appairé, lanceur plus ancien) : rien à dessiner. */
export const linkOf = launcher => {
  const l = typeof launcher?.busy?.link === 'function' ? launcher.busy.link() : null;
  return l && l.href && l.label ? l : null;
};

/** La ligne d'un calcul refusé : le poste occupé (SOG-0658) : `said`, la phrase du cadre, sans « Réessayer » (la demande partira seule) ; sinon la phrase de la raison
 *  (refusedText : une faute du lanceur par faultWords, jamais son message), et « Réessayer » pour une raison passagère. */
export function refusedHtml(n, act, h, said = '', link = null, launcher = null) {
  const tt = h.tt,
    esc = h.esc;
  if (n.reason === 'busy' && said) return `<p class="f-warn" data-rrefused="busy" data-rwait>${esc(said)}${link ? ` <a href="${esc(link.href)}" data-jobslink>${esc(link.label)}</a>` : ''}</p>`;
  // « Réessayer » pour une raison passagère ; jamais pour des arguments refusés (invalid : la même demande serait refusée)
  return `<p class="f-warn" data-rrefused="${esc(n.reason)}">${esc(refusedText(n, act, tt, launcher))}${['busy', 'offline', 'stopped', 'failed'].includes(n.reason) ? ` <button type="button" data-do="${act === 'compute' ? 'rcompute' : 'rcheck'}" data-rretry>${esc(tt(h.TX.rRetry))}</button>` : ''}</p>`;
}
