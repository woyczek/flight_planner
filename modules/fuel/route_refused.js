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

import {
  levelReason
} from '../../frame/lib/aircraft_field.js'; // la raison d'un geste fermé par le niveau : un motif, un texte (l'ergonome, 21 déc. 2026)

export const TX = {
  // SOG-0833 : un lanceur plus ancien que ses fichiers sur le disque (409 « code-changed ») — la phrase de Données (TX.refused['code-changed'],
  // 182de1f0b), mot pour mot dans les quatre langues
  codeChanged: ['Le lanceur de ce poste est plus ancien que ses fichiers sur le disque : relancez-le, puis recommencez.',
    'This workstation’s launcher is older than its files on the disk: restart it, then start again.',
    'Der Starter dieses Rechners ist älter als seine Dateien auf dem Datenträger: starten Sie ihn neu und beginnen Sie dann erneut.',
    'El lanzador de este equipo es más antiguo que sus archivos en el disco: reinícielo y vuelva a empezar.'
  ],
  // SOG-0658 (l'ergonome) : la demande qu'un poste occupé met en attente, son libellé dans « En attente : {libellé} » (le cadre) ; français
  // seul (SOG-0680)
  waitCompute: ['Calcul de la route'],
  waitCheck: ['Contrôle de la route'],
  waitNat: ['Relecture des routes NAT'],
  // SOG-0954 (l'ergonome, 18/12, ses mots dans les quatre langues) : une route calculée sans classeur RAD ; entre crochets, le lien vers la
  // ligne du RAD dans Données (SOG-0125)
  noRad: [
    'Route calculée sans contrôle RAD : le classeur RAD n’est pas importé. Le validateur d’EUROCONTROL peut la refuser. [Importez-le dans Données] pour la contrôler.',
    'Route calculated without RAD check: the RAD workbook is not imported. The EUROCONTROL validator may reject it. [Import it in Data] to check it.',
    'Route ohne RAD-Prüfung berechnet: Die RAD-Arbeitsmappe ist nicht importiert. Der EUROCONTROL-Validator kann sie ablehnen. [Importieren Sie sie unter Daten], um sie zu prüfen.',
    'Ruta calculada sin control RAD: el libro RAD no está importado. El validador de EUROCONTROL puede rechazarla. [Impórtelo en Datos] para controlarla.'
  ],
  // SOG-0206 : la cause quand le travail n'a rien rendu (jamais « n'a pas répondu » sans raison), avec « Réessayer »
  rWhy: {
    // SOG-0688 (le fait d'AeroDB) : les arguments refusés à la porte du lanceur (400) — la phrase de l'ergonome (27/11), français seul (SOG-0680)
    invalid: ['Le calcul de route a refusé la demande : une valeur du vol ou de la fiche de l’aéronef sort de ses bornes.'],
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
    ],
    failed: ['Le calcul a échoué sans donner de résultat (le journal du lanceur en dit la cause) : réessayez.',
      'The computation failed without a result (the launcher log says why): try again.',
      'Die Berechnung ist ohne Ergebnis fehlgeschlagen (das Launcher-Protokoll nennt die Ursache): erneut versuchen.',
      'El cálculo falló sin resultado (el registro del lanzador dice por qué): inténtelo de nuevo.'
    ]
  }
};

/** La ligne du RAD dans Données (application Maintenance, source eurocontrol_rad du catalogue d'AeroDB) : le lien de la ligne noRad. */
export const RAD_DATA_HREF = '?app=maintenance#data?source=eurocontrol_rad';

const escHtml = v => String(v ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
/** Le niveau où Données s'ouvre (Maintenance › Données) : en dessous, le lien de la ligne noRad est éteint avec sa raison. */
const DATA_LEVEL = 3;
/** SOG-0954 : la phrase noRad, son lien posé sur les mots entre crochets (HTML sûr : chaque morceau échappé). `level` : le niveau de
 *  l'appareil (ctx.level) ; sous Complet, Données est fermé : les mots du lien restent, éteints, et la phrase finit par la raison
 *  (« Au niveau Complet (Réglages) », le motif de tous les gestes fermés par le niveau, l'ergonome, 21 déc. 2026). */
export function noRadSpan(tt, level = DATA_LEVEL) {
  const [a = '', link = '', b = ''] = tt(TX.noRad).split(/[[\]]/);
  if ((Number(level) || 1) >= DATA_LEVEL) return `<span data-noradtext>${escHtml(a)}<a href="${RAD_DATA_HREF}" data-radlink>${escHtml(link)}</a>${escHtml(b)}</span>`;
  return `<span data-noradtext>${escHtml(a)}<span class="f-muted" data-radlink data-locked="level" aria-disabled="true">${escHtml(link)}</span>${escHtml(b)} ` +
    `<span class="f-muted" data-lockwhy>— ${escHtml(levelReason(DATA_LEVEL, tt))}</span></span>`;
}
/** SOG-0954 : la ligne d'une réponse calculée sans RAD (n.noRad, route_engine.js normalize), au-dessus du résultat ; « » sinon. */
export const noRadHtml = (n, tt, level) => n?.noRad === true ? `<p class="f-warn" data-rnorad>${noRadSpan(tt, level)}</p>` : '';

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
 *  (ou le message du lanceur sans phrase connue, ou « n'a pas répondu »), et « Réessayer » pour une raison passagère. */
export function refusedHtml(n, act, h, said = '', link = null) {
  const tt = h.tt,
    esc = h.esc;
  if (n.reason === 'busy' && said) return `<p class="f-warn" data-rrefused="busy" data-rwait>${esc(said)}${link ? ` <a href="${esc(link.href)}" data-jobslink>${esc(link.label)}</a>` : ''}</p>`;
  return `<p class="f-warn" data-rrefused="${esc(n.reason)}">${esc(!n.message && TX.rWhy[n.reason] ? tt(TX.rWhy[n.reason]) : n.message || tt(h.TX.rFail))}${!n.message && ['busy', 'offline', 'stopped', 'failed'].includes(n.reason) ? ` <button type="button" data-do="${act === 'compute' ? 'rcompute' : 'rcheck'}" data-rretry>${esc(tt(h.TX.rRetry))}</button>` : ''}</p>`;
}
