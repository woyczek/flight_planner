// V3 website — « Site » de l'appli Pilote (niveau 2), monté par le cadre (frame/SPEC.md § 3.2 ;
// modules/website/SPEC.md, INTEGRATION.md) : le site de la compagnie, sans API, par collage. Trois cartes :
//   · Mon journal des vols : la page « Log des vols » collée (HTML du presse-papiers d'abord, texte sinon) → mes lignes
//     (trigramme) dans pilot/<trigramme>/site_log.json, après l'aperçu de ce qui change ;
//   · Flotte de la compagnie : la page « Flotte » collée → fleet.json du dossier de la compagnie courante (ctx.airline.root), après aperçu ;
//   · « Lire depuis le lanceur » sur ces deux cartes : la page du site par ctx.net (GET, relais du lanceur), mêmes
//     analyseurs, même aperçu ; site injoignable d'ici : « collage seulement » ;
//   · Compagnie : settings.json du même dossier (nom, adresse du site, pages), un formulaire à toutes les largeurs (une colonne sur un
//     téléphone) ; le cadre l'expose aux modules en ctx.airline.
// Jamais de POST vers le site, jamais la connexion du pilote, aucune adresse dans le code. « Inscrire le vol » (report)
// est servi par frame/lib/website.js. Calcul pur dans model.js.
import {
  meta
} from './meta.js'; // SOG-0728 : la meta du module (littéraux, sans import), lue par le cadre sans ouvrir ce fichier
import * as W from './model.js';
import {
  canPaste
} from '../../frame/lib/clipboard.js'; // marche aussi en http (tablette servie par le poste)
import {
  fmtDateZ
} from '../../frame/lib/time.js'; // heures en UTC (« 16:30Z »)
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition
import {
  faultWords,
  warningWords
} from '../../frame/lib/fault_text.js'; // BUGS n° 8 : la phrase d'un refus du lanceur (faultWords) et les mots d'un avertissement d'une réponse réussie (warningWords)

export {
  meta
};

// le rangement par compagnie (Frame 5c9a908fd9, BUGS 15c08f0b74) : le dossier de la compagnie courante tel que le cadre le calcule (ctx.airline.root : airline/,
// airline/<code>/, pilot/<TRI>/airline/perso/), jamais une copie de sa règle ; son code va au verbe du site (`default` : celle d'avant les compagnies)
const rootOf = s => s.ctx.airline?.root || 'airline/',
  codeOf = s => s.ctx.airline?.code || 'default',
  settingsOf = s => `${rootOf(s)}settings.json`,
  fleetOf = s => `${rootOf(s)}fleet.json`;

// ---------------------------------------------------------------- textes [fr, en, de, es]
const TX = {
  title: ['Site de la compagnie', 'Airline website', 'Website der Fluggesellschaft', 'Sitio de la aerolínea'],
  log: ['Mon journal des vols', 'My flight log', 'Mein Flugbuch', 'Mi diario de vuelos'],
  logHelp: [
    'Sur le site, page « Log des vols » : tout sélectionner, copier, puis coller ici. Seules vos lignes (trigramme) sont gardées.',
    'On the website, “Log des vols” page: select all, copy, then paste here. Only your rows (trigram) are kept.',
    'Auf der Website, Seite „Log des vols“: alles markieren, kopieren, hier einfügen. Nur Ihre Zeilen (Trigramm) werden behalten.',
    'En el sitio, página «Log des vols»: seleccionar todo, copiar y pegar aquí. Solo se conservan sus filas (trigrama).'
  ],
  fleet: ['Flotte de la compagnie', 'Airline fleet', 'Flotte der Fluggesellschaft', 'Flota de la aerolínea'],
  fleetHelp: ['Sur le site, page « Flotte » : tout sélectionner, copier, puis coller ici.',
    'On the website, “Flotte” page: select all, copy, then paste here.',
    'Auf der Website, Seite „Flotte“: alles markieren, kopieren, hier einfügen.',
    'En el sitio, página «Flotte»: seleccionar todo, copiar y pegar aquí.'
  ],
  openPage: ['Ouvrir la page ↗', 'Open the page ↗', 'Seite öffnen ↗', 'Abrir la página ↗'],
  fetchSite: ['Lire depuis le lanceur', 'Read through the launcher', 'Über den Starter lesen', 'Leer a través del lanzador'],
  pasteOnly: ['Le site n’est pas joignable d’ici (pas de lanceur, ou site refusé) : collage seulement.',
    'The website cannot be reached from here (no launcher, or website refused): paste only.',
    'Die Website ist von hier nicht erreichbar (kein Starter oder Website abgelehnt): nur Einfügen.',
    'El sitio no es accesible desde aquí (sin lanzador o sitio rechazado): solo pegar.'
  ],
  offline: ['Hors ligne : rien n’a été demandé.', 'Offline: nothing was requested.', 'Offline: nichts wurde angefragt.',
    'Sin conexión: no se pidió nada.'
  ],
  siteError: ['Le site a répondu {s} : collez la page.', 'The website answered {s}: paste the page.',
    'Die Website antwortete {s}: Seite einfügen.',
    'El sitio respondió {s}: pegue la página.'
  ],
  clipboard: ['Coller depuis le presse-papiers', 'Paste from the clipboard', 'Aus der Zwischenablage einfügen',
    'Pegar desde el portapapeles'
  ],
  read: ['Lire', 'Read', 'Lesen', 'Leer'],
  // SOG-0050 : d'où viennent les données lues sur le site (l'hôte de l'adresse lue) ; et l'avertissement quand ce n'est plus l'hôte du dernier import enregistré
  from: ['Lu sur le site : {h}', 'Read from the website: {h}', 'Von der Website gelesen: {h}', 'Leído del sitio: {h}'],
  fromChanged: ['Attention : le dernier import enregistré venait de {p}, celui-ci vient de {h}.',
    'Warning: the last saved import came from {p}, this one comes from {h}.',
    'Achtung: Der zuletzt gespeicherte Import stammte von {p}, dieser stammt von {h}.',
    'Atención: la última importación guardada venía de {p}; esta viene de {h}.'
  ],
  apply: ['Enregistrer', 'Save', 'Speichern', 'Guardar'],
  cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
  logPreview: ['{a} nouvelle(s) ligne(s), {c} modifiée(s), {s} inchangée(s) ; {o} ligne(s) d’autres pilotes ignorée(s).',
    '{a} new row(s), {c} changed, {s} unchanged; {o} row(s) of other pilots ignored.',
    '{a} neue Zeile(n), {c} geändert, {s} unverändert; {o} Zeile(n) anderer Piloten ignoriert.',
    '{a} fila(s) nueva(s), {c} modificada(s), {s} sin cambios; {o} fila(s) de otros pilotos ignorada(s).'
  ],
  fleetPreview: ['{a} aéronef(s) nouveau(x), {u} sur la page dont {c} modifié(s), {k} gardé(s) hors de la page.',
    '{a} new aircraft, {u} on the page of which {c} changed, {k} kept outside the page.',
    '{a} neue(s) Luftfahrzeug(e), {u} auf der Seite, davon {c} geändert, {k} außerhalb der Seite behalten.',
    '{a} aeronave(s) nueva(s), {u} en la página de las que {c} cambian, {k} conservada(s) fuera de la página.'
  ],
  nothing: ['Rien de lisible : copiez la page entière du site.', 'Nothing readable: copy the whole page of the website.',
    'Nichts lesbar: die ganze Seite der Website kopieren.', 'Nada legible: copie la página entera del sitio.'
  ],
  // SOG-0828 : une lecture en échec est dite par son code, jamais par le texte du navigateur (il va au diagnostic)
  readColumns: [
    'Journal non lu : ce texte n’a pas les colonnes d’un journal des vols. Copiez la page entière du site. Rien n’a été modifié.',
    'Log not read: this text does not have the columns of a flight log. Copy the whole page of the website. Nothing was changed.',
    'Flugbuch nicht gelesen: Dieser Text hat nicht die Spalten eines Flugbuchs. Die ganze Seite der Website kopieren. Nichts wurde geändert.',
    'Diario no leído: este texto no tiene las columnas de un diario de vuelos. Copie la página entera del sitio. No se modificó nada.'
  ],
  readFailed: {
    log: ['La lecture du journal a échoué. Rien n’a été modifié. Le détail est dans le diagnostic.',
      'Reading the log failed. Nothing was changed. The detail is in Diagnostics.',
      'Das Lesen des Flugbuchs ist fehlgeschlagen. Nichts wurde geändert. Die Einzelheiten stehen in der Diagnose.',
      'La lectura del diario ha fallado. No se modificó nada. El detalle está en el diagnóstico.'
    ],
    fleet: ['La lecture de la flotte a échoué. Rien n’a été modifié. Le détail est dans le diagnostic.',
      'Reading the fleet failed. Nothing was changed. The detail is in Diagnostics.',
      'Das Lesen der Flotte ist fehlgeschlagen. Nichts wurde geändert. Die Einzelheiten stehen in der Diagnose.',
      'La lectura de la flota ha fallado. No se modificó nada. El detalle está en el diagnóstico.'
    ]
  },
  readKept: {
    log: [
      'Le journal déjà enregistré est illisible : la page collée n’est pas lue. Rien n’a été modifié. Le détail est dans le diagnostic.',
      'The log already saved cannot be read: the pasted page is not read. Nothing was changed. The detail is in Diagnostics.',
      'Das bereits gespeicherte Flugbuch ist unlesbar: Die eingefügte Seite wird nicht gelesen. Nichts wurde geändert. Die Einzelheiten stehen in der Diagnose.',
      'El diario ya guardado es ilegible: la página pegada no se lee. No se modificó nada. El detalle está en el diagnóstico.'
    ],
    fleet: [
      'La flotte déjà enregistrée est illisible : la page collée n’est pas lue. Rien n’a été modifié. Le détail est dans le diagnostic.',
      'The fleet already saved cannot be read: the pasted page is not read. Nothing was changed. The detail is in Diagnostics.',
      'Die bereits gespeicherte Flotte ist unlesbar: Die eingefügte Seite wird nicht gelesen. Nichts wurde geändert. Die Einzelheiten stehen in der Diagnose.',
      'La flota ya guardada es ilegible: la página pegada no se lee. No se modificó nada. El detalle está en el diagnóstico.'
    ]
  },
  // SOG-0828 : ce qui n'est pas encore écrit ne vaut que pour le trigramme, le dépôt et l'enregistrement qui l'ont vu
  moved: [
    'Le trigramme ou le dépôt des données a changé depuis la lecture : cette lecture est abandonnée. Rien n’a été modifié. Refaites « Lire ».',
    'The trigram or the data repository has changed since the read: this read is dropped. Nothing was changed. “Read” again.',
    'Das Trigramm oder das Datenrepository wurde seit dem Lesen geändert: Dieses Lesen wird verworfen. Nichts wurde geändert. Erneut „Lesen“.',
    'El trigrama o el repositorio de datos cambió desde la lectura: esta lectura se descarta. No se modificó nada. Vuelva a pulsar «Leer».'
  ],
  movedAirline: [
    'Le trigramme ou le dépôt des données a changé : votre saisie dans « {card} » est abandonnée. Rien n’a été modifié.',
    'The trigram or the data repository has changed: what you typed in “{card}” is dropped. Nothing was changed.',
    'Das Trigramm oder das Datenrepository wurde geändert: Ihre Eingabe in „{card}“ wird verworfen. Nichts wurde geändert.',
    'El trigrama o el repositorio de datos cambió: lo que usted escribió en «{card}» se descarta. No se modificó nada.'
  ],
  // le rangement par compagnie : la compagnie courante a changé (seule), ce qui n'est pas écrit était celui de l'autre — phrases du module, aucune du cadre ne le dit
  movedCo: ['La compagnie a changé depuis la lecture : cette lecture est abandonnée. Rien n’a été modifié. Refaites « Lire ».',
    'The airline has changed since the read: this read is dropped. Nothing was changed. “Read” again.',
    'Die Fluggesellschaft wurde seit dem Lesen gewechselt: Dieses Lesen wird verworfen. Nichts wurde geändert. Erneut „Lesen“.',
    'La aerolínea cambió desde la lectura: esta lectura se descarta. No se modificó nada. Vuelva a pulsar «Leer».'
  ],
  movedCoAirline: ['La compagnie a changé : votre saisie dans « {card} » est abandonnée. Rien n’a été modifié.',
    'The airline has changed: what you typed in “{card}” is dropped. Nothing was changed.',
    'Die Fluggesellschaft wurde gewechselt: Ihre Eingabe in „{card}“ wird verworfen. Nichts wurde geändert.',
    'La aerolínea cambió: lo que usted escribió en «{card}» se descarta. No se modificó nada.'
  ],
  // « Personnel » n'a pas de site (tools/company_site.code_fault : `perso` refusé) : la cause sous le champ éteint — phrase du module, le cadre n'en a aucune
  persoSite: ['« Personnel » n’a pas de site de compagnie.', '“Personal” has no airline website.',
    '„Persönlich“ hat keine Website einer Fluggesellschaft.', '«Personal» no tiene sitio de aerolínea.'
  ],
  readChanged: {
    log: [
      'Le journal enregistré a changé depuis la lecture : les nombres affichés sont recalculés. Rien n’a été modifié. Vérifiez-les, puis « Enregistrer ».',
      'The saved log has changed since the read: the numbers shown have been recalculated. Nothing was changed. Check them, then “Save”.',
      'Das gespeicherte Flugbuch wurde seit dem Lesen geändert: Die angezeigten Zahlen sind neu berechnet. Nichts wurde geändert. Zahlen prüfen, dann „Speichern“.',
      'El diario guardado cambió desde la lectura: las cifras mostradas se han recalculado. No se modificó nada. Compruébelas y pulse «Guardar».'
    ],
    fleet: [
      'La flotte enregistrée a changé depuis la lecture : les nombres affichés sont recalculés. Rien n’a été modifié. Vérifiez-les, puis « Enregistrer ».',
      'The saved fleet has changed since the read: the numbers shown have been recalculated. Nothing was changed. Check them, then “Save”.',
      'Die gespeicherte Flotte wurde seit dem Lesen geändert: Die angezeigten Zahlen sind neu berechnet. Nichts wurde geändert. Zahlen prüfen, dann „Speichern“.',
      'La flota guardada cambió desde la lectura: las cifras mostradas se han recalculado. No se modificó nada. Compruébelas y pulse «Guardar».'
    ]
  },
  airlineChanged: [
    'Les réglages de la compagnie ont changé depuis leur affichage. Rien n’a été modifié. Un second « Enregistrer la compagnie » les remplace par votre saisie.',
    'The airline settings have changed since they were shown. Nothing was changed. A second “Save the airline” replaces them with what you typed.',
    'Die Einstellungen der Fluggesellschaft wurden seit der Anzeige geändert. Nichts wurde geändert. Ein zweites „Fluggesellschaft speichern“ ersetzt sie durch Ihre Eingabe.',
    'Los ajustes de la aerolínea cambiaron desde que se mostraron. No se modificó nada. Un segundo «Guardar la aerolínea» los reemplaza por lo que usted escribió.'
  ],
  readResult: {
    log: [
      'Cette page donnerait un journal illisible : elle n’est pas lue. Rien n’a été modifié. Le détail est dans le diagnostic.',
      'This page would give an unreadable log: it is not read. Nothing was changed. The detail is in Diagnostics.',
      'Diese Seite ergäbe ein unlesbares Flugbuch: Sie wird nicht gelesen. Nichts wurde geändert. Die Einzelheiten stehen in der Diagnose.',
      'Esta página daría un diario ilegible: no se lee. No se modificó nada. El detalle está en el diagnóstico.'
    ],
    fleet: [
      'Cette page donnerait une flotte illisible : elle n’est pas lue. Rien n’a été modifié. Le détail est dans le diagnostic.',
      'This page would give an unreadable fleet: it is not read. Nothing was changed. The detail is in Diagnostics.',
      'Diese Seite ergäbe eine unlesbare Flotte: Sie wird nicht gelesen. Nichts wurde geändert. Die Einzelheiten stehen in der Diagnose.',
      'Esta página daría una flota ilegible: no se lee. No se modificó nada. El detalle está en el diagnóstico.'
    ]
  },
  noTrigram: ['Trigramme à régler (⚙) : il choisit vos lignes du journal.', 'Trigram to set (⚙): it picks your rows of the log.',
    'Trigramm einstellen (⚙): es wählt Ihre Zeilen im Flugbuch.', 'Trigrama por ajustar (⚙): elige sus filas del diario.'
  ],
  savedLog: ['Journal enregistré : {n} vol(s).', 'Log saved: {n} flight(s).', 'Flugbuch gespeichert: {n} Flug/Flüge.',
    'Diario guardado: {n} vuelo(s).'
  ],
  savedFleet: ['Flotte enregistrée : {n} aéronef(s).', 'Fleet saved: {n} aircraft.', 'Flotte gespeichert: {n} Luftfahrzeug(e).',
    'Flota guardada: {n} aeronave(s).'
  ],
  kept: ['Gardé : {n} vol(s) au journal, mis à jour {d}.', 'Kept: {n} flight(s) in the log, updated {d}.',
    'Gespeichert: {n} Flug/Flüge, aktualisiert {d}.',
    'Guardado: {n} vuelo(s), actualizado {d}.'
  ],
  keptFleet: ['Gardée : {n} aéronef(s), mise à jour {d}.', 'Kept: {n} aircraft, updated {d}.',
    'Gespeichert: {n} Luftfahrzeug(e), aktualisiert {d}.',
    'Guardada: {n} aeronave(s), actualizada {d}.'
  ],
  airline: ['Compagnie', 'Airline', 'Fluggesellschaft', 'Aerolínea'],
  name: ['Nom', 'Name', 'Name', 'Nombre'],
  site: ['Adresse du site', 'Website address', 'Website-Adresse', 'Dirección del sitio'],
  pages: {
    recordFlight: ['Page « Enregistrer mon vol »', '“Record my flight” page', 'Seite „Flug eintragen“', 'Página «Registrar mi vuelo»'],
    log: ['Page du journal des vols', 'Flight log page', 'Flugbuch-Seite', 'Página del diario de vuelos'],
    fleet: ['Page de la flotte', 'Fleet page', 'Flotten-Seite', 'Página de la flota'],
    aircraft: ['Page d’un aéronef ({id})', 'Aircraft page ({id})', 'Luftfahrzeug-Seite ({id})', 'Página de una aeronave ({id})']
  },
  pathHint: ['Chemin sous le site (/log_vols.php) ou adresse complète.', 'Path under the website (/log_vols.php) or full address.',
    'Pfad unter der Website (/log_vols.php) oder vollständige Adresse.', 'Ruta bajo el sitio (/log_vols.php) o dirección completa.'
  ],
  // BUGS n° 8 : ce que l'écran faisait, nommé dans la phrase d'une faute du lanceur (faultWords)
  siteAction: ['L’enregistrement du site de la compagnie', 'Saving the airline’s website',
    'Das Speichern der Website der Fluggesellschaft',
    'El guardado del sitio de la aerolínea'
  ],
  saveAirline: ['Enregistrer la compagnie', 'Save the airline', 'Fluggesellschaft speichern', 'Guardar la aerolínea'],
  saveConfirm: ['Enregistrer et confirmer le site', 'Save and confirm the website', 'Speichern und Website bestätigen',
    'Guardar y confirmar el sitio'
  ],
  // l'état « à confirmer » (décision J ; Sécurisation et l'ergonome, 24 déc. 2026) : sous le champ du site, le nom du site tel que le lanceur le lira (company.host, et sa forme ASCII pour un IDN)
  toConfirm: ['À confirmer, vérifiez l’adresse : {site}', 'To be confirmed, check the address: {site}',
    'Zu bestätigen, prüfen Sie die Adresse: {site}',
    'Pendiente de confirmar, compruebe la dirección: {site}'
  ],
  // BUGS n° 8 : le champ du site vidé par le pilote, le verbe l'a retiré (`site: ''` → host '')
  siteRemoved: ['Site de la compagnie retiré.', 'Airline website removed.', 'Website der Fluggesellschaft entfernt.',
    'Sitio de la aerolínea retirado.'
  ],
  savedAirline: ['Compagnie enregistrée : elle partira à la prochaine synchronisation.',
    'Airline saved: it will leave at the next synchronisation.',
    'Fluggesellschaft gespeichert: sie geht bei der nächsten Synchronisation hinaus.',
    'Aerolínea guardada: saldrá en la próxima sincronización.'
  ],
  clipboardDenied: ['Presse-papiers refusé : collez dans la zone (Ctrl+V).', 'Clipboard refused: paste into the box (Ctrl+V).',
    'Zwischenablage verweigert: in das Feld einfügen (Strg+V).', 'Portapapeles denegado: pegue en el recuadro (Ctrl+V).'
  ]
};

let S = null;

/** Échappe un texte pour le HTML. */
const esc = globalThis.FrameEsc;
/** Texte d'une ligne [fr, en, de, es]. */
const tt = (row, v) => S.ctx.t(row, v);
/** Trigramme de l'identité, majuscules. */
const tri = () => String(S.ctx.identity.trigram || '').trim().toUpperCase();
/** Pourquoi le site ne peut pas s'enregistrer ici (BUGS n° 8 : il passe par le verbe du lanceur, signé du trigramme) : null s'il le peut ; sinon { why, text, href? }, le
 *  lanceur d'abord — why : l'état du lanceur ('none', 'lan', 'down', 'undeclared') —, puis 'trigram'. Les mots sont ceux du cadre, lus et jamais recopiés (Frame baa3e92d58) :
 *  ctx.needLauncherText() (la phrase de needLauncher, sans note) et ctx.needTrigram() ({ text, href } de « Indiquez votre trigramme », le lien de la carte Identité). */
const siteCause = s => {
  if (codeOf(s) === 'perso') return { // « Personnel » d'abord : jamais de site, avec ou sans lanceur
    why: 'perso',
    text: s.ctx.t(TX.persoSite)
  };
  // un appareil relié ou du réseau local (Frame d5252ea65e : ctx.needSiteConfirm().here faux) ne confirme jamais un site (décision J : un geste de CE poste) : un site montré, le champ
  // est éteint avec la phrase du cadre, qui renvoie à l'ordinateur ; sans site, la cause du lanceur ci-dessous
  const where = s.ctx.needSiteConfirm();
  if (!where.here && s.shownSite) return {
    why: 'elsewhere',
    text: where.text
  };
  const need = s.ctx.needLauncherText(),
    st = s.ctx.launcherState?.() || 'none',
    tri = s.ctx.needTrigram();
  return need ? {
    why: st === 'up' ? 'undeclared' : st,
    text: need
  } : tri ? {
    why: 'trigram',
    ...tri
  } : null;
};
/** La forme ASCII d'un nom de site (le punycode d'un IDN, en minuscules), par l'analyseur d'adresses du navigateur ; '' si ce n'en est pas un. */
const asciiHost = h => {
  try {
    return new URL(`https://${h}/`).hostname;
  } catch {
    return '';
  }
};
/** Le nom de site (forme ASCII) d'une adresse https ; '' sinon. */
const httpsHost = v => {
  try {
    const u = new URL(String(v || '').trim());
    return u.protocol === 'https:' ? u.hostname : '';
  } catch {
    return '';
  }
};
/** L'état « à confirmer » (décision J ; Sécurisation, 24 déc. 2026) : la ligne `company` de GET /__setup/sites?code= (tools/company_site.view), { host, confirmed } SEULS — le reste
 *  de la vue (les sites autorisés sur ce poste) n'est ni lu ni gardé. null : une cause du champ (siteCause), pas de réponse, pas de site réglé, ou un site montré qui n'est pas celui
 *  que le lanceur lira (formes ASCII comparées) ; sinon { confirmed, name } — name : le nom du site tel que le lanceur le lira, « unicode (ascii) » quand les deux formes diffèrent. */
async function readConfirm(s) {
  const L = !siteCause(s) && s.ctx.launcher;
  if (!L) return null;
  const c = (await L.call(`sites?code=${encodeURIComponent(codeOf(s))}`))?.company,
    host = typeof c?.host === 'string' ? c.host.toLowerCase() : '',
    ascii = host && asciiHost(host);
  return ascii && typeof c.confirmed === 'boolean' && ascii === httpsHost(s.shownSite) ? {
    confirmed: c.confirmed,
    name: ascii === host ? ascii : `${host} (${ascii})`
  } : null;
}
/** Chemin de mon journal du site. */
const logPath = () => `pilot/${tri()}/site_log.json`;
/** Pour qui, pour quel dépôt et pour quelle compagnie l'écran travaille : le trigramme, le rang du lieu des données (ctx.dataPlace, SOG-0828) et le dossier de la
 *  compagnie courante (ce qui n'est pas écrit n'est jamais écrit sous une autre). */
const stamp = s => `${String(s.ctx.identity.trigram || '').trim().toUpperCase()}|${s.ctx.dataPlace ?? ''}|${rootOf(s)}`;
/** Seule la compagnie a changé entre deux tampons (même trigramme, même dépôt) : ses phrases à elle. */
const coOnly = (a, b) => !!a && !!b && a !== b && a.split('|').slice(0, 2).join('|') === b.split('|').slice(0, 2).join('|');
/** La compagnie telle que son fichier la dit (ou, sans fichier, telle que le cadre la connaît). */
const fromFile = (s, v) => W.airlineSettings(v || s.ctx.airline || {});
/** Les champs de la carte Compagnie, tels qu'ils sont à l'écran ; null quand la carte n'est pas un formulaire. */
function typed(s) {
  const fields = [...s.body?.querySelectorAll('[data-a]') || []],
    v = {
      pages: {}
    };
  for (const i of fields) {
    const k = i.dataset.a;
    k.startsWith('pages.') ? v.pages[k.slice(6)] = i.value : v[k] = i.value;
  }
  return fields.length ? W.airlineSettings(v) : null;
}
/** Date et heure UTC lisibles (« 23/10/2026 16:57Z »). */
const when = iso => iso ? fmtDateZ(iso, S.ctx.lang()) || '—' : '—';

// ---------------------------------------------------------------- écran
// placement seulement (primitives et jetons du cadre : frame/design/INTEGRATION.md) : aperçu borné en hauteur
const STYLE = `
[data-module="website"] .f-callout .f-scroll{max-height:260px;overflow-y:auto}
[data-module="website"] .f-grid{align-items:start}
[data-module="website"] .f-grid>div>.f-field{margin:0}`; // la cause sous le champ du site : le champ voisin n'est ni étiré ni décalé

/** Carte de collage d'une page du site (kind : log | fleet) : aide, lien vers la page, zone, boutons, aperçu. */
function pasteCard(kind) {
  const isLog = kind === 'log',
    url = W.pageUrl(S.airline, isLog ? 'log' : 'fleet'),
    doc = isLog ? S.logDoc : S.fleetDoc,
    list = isLog ? doc?.entries : doc?.aircraft, // SOG-0828 : un fichier gardé illisible ne casse pas la carte
    kept = tt(isLog ? TX.kept : TX.keptFleet, {
      n: Array.isArray(list) ? list.length : 0,
      d: when(typeof doc?.updated_at === 'string' ? doc.updated_at : '')
    }),
    pv = S.preview?.kind === kind ? S.preview : null,
    prev = W.keptHost(doc?.source_host);
  return `<div class="f-card" data-kind="${kind}"><h2>${esc(tt(isLog ? TX.log : TX.fleet))}</h2>
    <p class="f-muted">${esc(tt(isLog ? TX.logHelp : TX.fleetHelp))}${url ? ` <a href="${esc(url)}" target="_blank" rel="noopener">${esc(tt(TX.openPage))}</a>` : ''}</p>
    ${isLog && !tri() ? `<p class="f-warn">${esc(tt(TX.noTrigram))}</p>` : ''}
    <p class="f-muted">${esc(kept)}</p>
    <label class="f-field"><textarea rows="4" data-paste="${kind}" aria-label="${esc(tt(isLog ? TX.log : TX.fleet))}"></textarea></label>
    <div class="f-row">${url && S.canFetch ? `<button type="button" data-do="fetch">${esc(tt(TX.fetchSite))}</button>` : ''}${canPaste() ? `<button type="button" data-do="clip">${esc(tt(TX.clipboard))}</button>` : ''}<button type="button" class="primary" data-do="read">${esc(tt(TX.read))}</button></div>
    ${url && !S.canFetch ? `<p class="f-muted">${esc(tt(TX.pasteOnly))}</p>` : ''}
    ${pv ? `<div class="f-callout">${pv.host ? `<p data-source>${esc(tt(TX.from, { h: pv.host }))}</p>${prev && prev !== pv.host ? `<p class="f-warn" data-source-changed>${esc(tt(TX.fromChanged, { p: prev, h: pv.host }))}</p>` : ''}` : ''}<p>${esc(pv.summary)}</p>${pv.rows.length ? `<div class="f-scroll"><table class="f-table"><tbody>${pv.rows.map(r => `<tr>${r.map(c => `<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>` : ''}
      <div class="f-row" style="margin-top:8px"><button type="button" class="primary" data-do="apply">${esc(tt(TX.apply))}</button><button type="button" data-do="cancel">${esc(tt(TX.cancel))}</button></div></div>` : ''}
  </div>`;
}
/** Carte Compagnie : un formulaire à toutes les largeurs, une voie unique (l'ergonome, 24 déc. 2026) ; la grille du cadre passe en une colonne sur un téléphone. */
function airlineCard() {
  const a = S.airline,
    keys = ['recordFlight', 'log', 'fleet', 'aircraft'];
  const fld = (k, label, v, hint = '', more = '') => `<label class="f-field"><span>${esc(label)}</span><input data-a="${k}" value="${esc(v)}"${hint ? ` placeholder="${esc(hint)}"` : ''}${more}></label>`,
    // le site : une borne de longueur contre un corps absurde (le module ne coupe jamais le texte, le lanceur valide) ; s'il ne peut pas s'enregistrer ici, le champ est
    // éteint et sa cause dite dessous, avant tout geste (le trigramme : un lien vers la carte Identité)
    why = siteCause(S),
    // à confirmer : un ÉTAT, pas une saisie fautive (l'ergonome) — le champ est décrit par la phrase dessous (aria-describedby), jamais marqué aria-invalid ; la phrase à l'encre
    // ordinaire (celle du formulaire, pas le gris des aides) ; le libellé du bouton dit l'effet du clic. Il ne change qu'au dessin (une réponse du lanceur, un geste), jamais à la frappe
    ask = !why && S.confirm?.confirmed === false,
    need = !why ? '' : `<p class="f-muted" data-site-need="${esc(why.why)}">${why.href ? `<a href="${esc(why.href)}">${esc(why.text)}</a>` : esc(why.text)}</p>`,
    confirm = ask ? `<p id="website-site-confirm" data-site-confirm>${esc(tt(TX.toConfirm, { site: S.confirm.name }))}</p>` : '';
  return `<div class="f-card"><h2>${esc(tt(TX.airline))}</h2><div class="f-grid" style="--f-min:220px">
      ${fld('name', tt(TX.name), a.name)}<div>${fld('site', tt(TX.site), a.site, 'https://…', ` maxlength="2048"${why ? ' disabled' : ''}${ask ? ' aria-describedby="website-site-confirm"' : ''}`)}${need}${confirm}</div>
      ${keys.map(k => fld(`pages.${k}`, tt(TX.pages[k], { id: '{id}' }), a.pages[k], '/…')).join('')}</div>
      <p class="f-muted">${esc(tt(TX.pathHint))}</p>
      <button type="button" class="primary" data-do="airline">${esc(tt(ask ? TX.saveConfirm : TX.saveAirline))}</button></div>`;
}
/** Dessine les trois cartes. */
function render() {
  if (!S?.body) return;
  S.body.innerHTML = `<div class="f-cols" style="--f-cols:2"><div>${pasteCard('log')}${pasteCard('fleet')}</div><div>${airlineCard()}</div></div>`;
  for (const ta of S.body.querySelectorAll('[data-paste]')) {
    if (S.text[ta.dataset.paste]) ta.value = S.text[ta.dataset.paste];
    ta.onpaste = e => {
      // HTML de la page (tableaux, liens) quand le presse-papiers en a : meilleur que le texte
      const html = e.clipboardData?.getData('text/html');
      S.html[ta.dataset.paste] = html || '';
      setTimeout(() => S.text[ta.dataset.paste] = ta.value, 0);
    };
    ta.oninput = () => {
      S.text[ta.dataset.paste] = ta.value;
      if (!ta.value) S.html[ta.dataset.paste] = '';
    };
  }
}
/** Lit le presse-papiers (HTML d'abord, texte sinon) dans la zone de la carte. */
async function fromClipboard(kind) {
  try {
    let html = '',
      text = '';
    if (navigator.clipboard?.read) {
      for (const item of await navigator.clipboard.read()) {
        if (item.types.includes('text/html')) html = await (await item.getType('text/html')).text();
        if (item.types.includes('text/plain')) text = await (await item.getType('text/plain')).text();
      }
    } else text = await navigator.clipboard.readText();
    S.html[kind] = html;
    S.text[kind] = text || html;
    render();
    return read(kind);
  } catch {
    S.ctx.notify(tt(TX.clipboardDenied), 'warn');
  }
}
/** Lit la page du site (journal ou flotte) par ctx.net — GET seulement, sans connexion : le lanceur la relaie ; sans
 *  lanceur, le navigateur ne peut pas la lire (autre origine) — puis la passe aux mêmes analyseurs que le collage, avec
 *  le même aperçu. Site injoignable d'ici : le bouton disparaît (« collage seulement ») pour la session. */
async function fromSite(kind) {
  const url = W.pageUrl(S.airline, kind === 'log' ? 'log' : 'fleet');
  if (!url) return;
  const r = await S.ctx.net.fetch(url, {
    headers: {
      accept: 'text/html'
    }
  });
  // hors ligne pour de bon : on garde le bouton ; 503 sans réseau coupé (refus, CORS) ou injoignable : collage seulement
  if (r.headers.get('x-sog-offline') && S.ctx.net.online?.() === false) return S.ctx.notify(tt(TX.offline), 'warn');
  if (r.headers.get('x-sog-unreachable') || r.headers.get('x-sog-offline')) {
    S.canFetch = false;
    S.ctx.notify(tt(TX.pasteOnly), 'warn');
    return render();
  }
  if (!r.ok) return S.ctx.notify(tt(TX.siteError, {
    s: r.status
  }), 'warn');
  const html = await r.text();
  S.html[kind] = html;
  S.text[kind] = '';
  S.from[kind] = {
    html,
    host: W.hostOf(url)
  }; // d'où vient CE texte : tout autre texte (collage, presse-papiers) n'a pas d'hôte
  read(kind);
}
/** L'aperçu d'une page collée (p : kind, pasted, trigram, file, at) sur le document gardé tel qu'il vient d'être lu. */
function compare(s, p, doc) {
  const m = W.mergeKept(p.kind, doc, p.pasted, {
      trigram: p.trigram,
      stamp: p.when
    }),
    t = (row, v) => s.ctx.t(row, v);
  if (p.kind === 'log') return {
    result: m,
    summary: t(TX.logPreview, {
      a: m.added,
      c: m.changed,
      s: m.same,
      o: m.others
    }),
    rows: m.news.slice(0, 30).map(r => [r.date, r.time, r.callsign, r.registration, [r.dep, r.arr].filter(Boolean).join(' → '), r
      .mission
    ])
  };
  const old = new Set(W.keptFleet(doc).map(a => a.registration)),
    changed = new Set(m.changed);
  return {
    result: m,
    summary: t(TX.fleetPreview, {
      a: m.added,
      u: m.updated + m.added,
      c: m.changed.length,
      k: m.kept
    }),
    rows: m.aircraft.filter(a => !old.has(a.registration) || changed.has(a.registration)).slice(0, 30).map(a => [a.registration, a
      .type, a.operator, a.base, a.location
    ])
  };
}
/** Relit le fichier d'un aperçu et refait la fusion. Vrai : l'aperçu dit toujours la même chose ; faux : il est refait (et
 *  dit), ou le fichier ne se lit plus (dit aussi). Le document lu devient celui de la carte. */
async function recheck(s, p) {
  try {
    const doc = await s.ctx.data.get(p.file);
    if (p.at !== stamp(s)) return false; // changé pendant la relecture : rien n'en est gardé ni dit, l'appelant abandonne
    p.kind === 'log' ? s.logDoc = doc : s.fleetDoc = doc;
    const now = compare(s, p, doc);
    if (JSON.stringify(now.result) === JSON.stringify(p.result)) return true;
    Object.assign(p, now); // le même objet : un travail tenu en mémoire suit
    s.ctx.notify(s.ctx.t(TX.readChanged[p.kind]), 'warn');
  } catch (e) {
    sayReadFailure(s, p.kind, e, p.file);
  }
  return false;
}
/** Le trigramme ou le dépôt des données a-t-il changé depuis que l'écran a été rempli ? */
const moved = s => !!s.at && s.at !== stamp(s);
/** Abandonne ce qui n'est pas écrit et ne vaut plus (lecture, travail tenu en mémoire, saisie de la compagnie) ; le dit. */
function abandon(s, at) {
  const stale = [...HELD].filter(([, h]) => h.at !== at),
    read = !!s.preview && s.preview.at !== at,
    form = s.at && s.at !== at && typed(s),
    edited = !!form && JSON.stringify(form) !== s.base;
  const co = coOnly(s.at, at);
  for (const [kind] of stale) drop(kind);
  if (read) s.preview = null;
  if (read || stale.some(([k]) => k !== 'airline')) s.ctx.notify(s.ctx.t(co ? TX.movedCo : TX.moved), 'warn');
  if (edited || stale.some(([k]) => k === 'airline')) s.ctx.notify(s.ctx.t(co ? TX.movedCoAirline : TX.movedAirline, {
    card: s.ctx.t(TX.airline) // la carte, nommée par son titre
  }), 'warn');
}
// Le cadre dit que le trigramme ou le lieu des données a changé (« frame-owner ») : les nombres d'une lecture et leur « Enregistrer »
// partent à ce moment, les Réglages ouverts par-dessus compris ; module quitté, le travail tenu en mémoire est abandonné de même.
window.addEventListener('frame-owner', () => {
  if (S) return void(moved(S) && load(S));
  const stale = [...HELD].filter(([, h]) => h.at !== stamp(h));
  if (stale.length) abandon({
    ctx: stale[0][1].ctx
  }, stamp(stale[0][1]));
});
/** Analyse le collage d'une carte et prépare l'aperçu de ce qui change (rien n'est écrit). */
async function read(kind) {
  const s = S,
    src = s.html[kind] || s.text[kind] || '';
  if (moved(s) && !await load(s)) return;
  const log = kind === 'log';
  if (log && !tri()) return s.ctx.notify(tt(TX.noTrigram), 'warn');
  const p = {
    kind,
    trigram: tri(),
    at: stamp(s),
    file: log ? logPath() : fleetOf(s),
    when: new Date().toISOString().replace(/\.\d+Z$/, 'Z'),
    host: s.html[kind] && s.from[kind]?.html === s.html[kind] ? s.from[kind].host :
      '' // SOG-0050 : l'hôte lu, seulement pour un texte venu du site
  };
  try {
    p.pasted = log ? W.parseLog(src) : W.parseFleet(src);
    if (!p.pasted.length) return s.ctx.notify(tt(TX.nothing), 'warn');
    const doc = await s.ctx.data.get(p.file); // le fichier tel qu'il est maintenant, jamais celui du montage
    if (S !== s) return;
    if (p.at !== stamp(s)) { // changé pendant la lecture : ses nombres seraient ceux d'avant
      s.ctx.notify(s.ctx.t(TX.moved), 'warn');
      return load(s);
    }
    log ? s.logDoc = doc : s.fleetDoc = doc;
    Object.assign(p, compare(s, p, doc));
  } catch (e) {
    return sayReadFailure(s, kind, e, p.file);
  }
  s.preview = p;
  drop('log'); // un seul aperçu à la fois : celui qu'on tenait en mémoire est remplacé
  drop('fleet');
  render();
}
/** SOG-0828 : une lecture en échec — la phrase de son code ; hors « colonnes », le détail va au diagnostic (ctx.readFailure). */
function sayReadFailure(s, kind, e, file) {
  if (e?.code === 'columns') return s.ctx.notify(s.ctx.t(TX.readColumns), 'err');
  const kept = e?.code === 'kept';
  s.ctx.readFailure?.(e, {
    head: s.ctx.t(kind === 'log' ? TX.log : TX.fleet),
    file: kept ? file : ''
  });
  s.ctx.notify(s.ctx.t((kept ? TX.readKept : e?.code === 'result' ? TX.readResult : TX.readFailed)[kind]), 'err');
}
// SOG-0828 : « Enregistrer » refusé par le navigateur. Le travail (l'aperçu, ou les champs de la compagnie) reste en mémoire du MODULE, il survit au démontage ;
// le cadre le dit avec ses phrases « Travail non gardé » (ctx.memoryOnly) ; relâché à l'écriture confirmée, ou quand le pilote l'abandonne.
const HELD = new Map(); // 'log' | 'fleet' | 'airline' → { work, at (trigramme et dépôt), base (compagnie), release }
function drop(kind) {
  HELD.get(kind)?.release?.();
  HELD.delete(kind);
}

function hold(s, kind, e, work, file, at, base) {
  const title = TX[kind];
  s.ctx.writeFailure?.(e, {
    head: s.ctx.t(title),
    file
  });
  drop(kind);
  HELD.set(kind, {
    work,
    at,
    base,
    ctx: s.ctx,
    release: s.ctx.memoryOnly?.(title, e, {
      say: true
    })
  });
}
/** Un « Enregistrer » à la fois : la relecture du fichier le rend assez long pour un second toucher. */
async function once(s, work) {
  if (!s || s.busy) return;
  s.busy = true;
  try {
    await work();
  } finally {
    s.busy = false;
  }
}
/** SOG-0050 : l'hôte du dernier import enregistré, gardé dans le fichier : celui de cet import s'il vient du site, sinon celui qui y était (un collage ne l'efface pas). */
const sourceOf = (p, doc) => {
  const h = p.host || W.keptHost(doc?.source_host);
  return h ? {
    source_host: h
  } : {};
};
/** Écrit ce que l'aperçu montre : mon journal (pilot/<trigramme>/site_log.json) ou la flotte (airline/fleet.json). */
async function apply(s) {
  const p = s.preview;
  if (!p) return;
  if (moved(s) || p.at !== stamp(s)) return load(s); // abandon, dit
  const same = await recheck(s, p);
  if (p.at !== stamp(s)) return load(s); // changé pendant la relecture : rien n'est écrit
  if (!same) return S === s && render(); // rien n'est écrit : l'aperçu à jour se relit d'abord
  const at = new Date().toISOString(),
    log = p.kind === 'log',
    doc = log ? {
      schema: 1,
      updated_at: at,
      by: 'website',
      ...sourceOf(p, s.logDoc),
      entries: p.result.entries
    } : {
      schema: 1,
      updated_at: at,
      by: p.trigram || 'website',
      ...sourceOf(p, s.fleetDoc),
      aircraft: p.result.aircraft
    };
  try {
    await s.ctx.data.put(p.file, doc);
  } catch (e) {
    return hold(s, p.kind, e, p, p.file, p.at); // l'aperçu reste, « Enregistrer » avec lui ; la ligne « Gardé » dit ce qui est écrit
  }
  drop(p.kind);
  s.ctx.notify(s.ctx.t(log ? TX.savedLog : TX.savedFleet, {
    n: (log ? doc.entries : doc.aircraft).length
  }), 'ok');
  if (S !== s) return;
  if (log) s.logDoc = doc;
  else s.fleetDoc = doc;
  s.preview = null;
  s.text[p.kind] = '';
  s.html[p.kind] = '';
  render();
}
/** BUGS n° 8 (décision J) : le champ `site` s'écrit par le verbe du lanceur SEUL, POST /__setup/company-site { site, author, code } (tools/company_site.py) :
 *  le lanceur l'écrit là où il le lit et confirme son hôte. Rend la réponse { ok: true, host, head, warning? }, ou null après avoir dit le refus (faultWords) ;
 *  sans réponse (ou le lanceur parti depuis le dessin de la carte), la note du cadre dit pourquoi. L'appelant n'appelle qu'avec un trigramme qui signe (siteCause). */
async function companySite(s, site, author, code) {
  const L = s.ctx.needLauncher();
  if (!L) return null;
  const r = await L.call('company-site', {
    site,
    author,
    code // la compagnie de la carte quand le pilote a cliqué (ctx.airline.code), jamais une constante
  });
  // pas de réponse : le lanceur est parti, le cadre le dit (sa note, une fois, avec « Réessayer ») ; jamais « pas de réseau » d'ici
  if (r?.offline) return void s.ctx.sayLauncher('down');
  // une erreur HTTP ou `ok: false` : la phrase de faultWords par le code, jamais le message du lanceur
  if (r?.ok !== true) return void s.ctx.notify(s.ctx.t(faultWords(r, TX.siteAction)), 'err');
  return r;
}
/** Enregistre la compagnie (champs de la carte), normalisée ; jamais sur des réglages que ces champs n'ont pas vus. Le site ne passe jamais par
 *  l'écriture générique (le lot du cadre refuse en entier tout changement de `site`) : elle garde celui du fichier tel quel ; le verbe du site n'est
 *  appelé que si le pilote l'a tapé ou changé (comparé au site enregistré). */
async function saveAirline(s) {
  if (moved(s)) return load(s); // abandon, dit
  const airline = typed(s),
    at = s.at,
    by = tri(),
    where = settingsOf(s), // le dossier et le code de la compagnie de la carte, pris au clic
    code = codeOf(s),
    // l'état « à confirmer » MONTRÉ au clic : le clic confirme, avec la valeur du champ telle qu'elle est (Sécurisation (d)), même inchangée
    ask = !siteCause(s) && s.confirm?.confirmed === false,
    raw = s.body?.querySelector('[data-a="site"]')?.value ?? '';
  if (!airline) return;
  s.airline = airline;
  let stored;
  try {
    const file = await s.ctx.data.get(where),
      was = fromFile(s, file),
      now = JSON.stringify(was);
    if (stamp(s) !== at) return load(s); // changé pendant la relecture : rien n'est écrit
    if (now !== s.base && now !== JSON.stringify(airline)) {
      s.base = now;
      if (HELD.has('airline')) HELD.get('airline').base = now;
      return s.ctx.notify(s.ctx.t(TX.airlineChanged), 'warn');
    }
    stored = was.site;
    const {
      site: _typed, // le site tapé : au verbe seul, plus bas
      ...rest
    } = airline;
    // confirmer seul (les autres champs tels qu'enregistrés) : aucun autre octet du réglage n'est écrit
    if (!ask || JSON.stringify({
        ...was,
        site: ''
      }) !== JSON.stringify({
        ...airline,
        site: ''
      })) await s.ctx.data.put(where, {
      ...(file || {}), // `site` du fichier gardé tel quel, sa forme écrite comprise
      ...rest,
      schema: 1,
      updated_at: new Date().toISOString(),
      by
    });
  } catch (e) {
    return hold(s, 'airline', e, airline, where, at, s.base);
  }
  drop('airline');
  // le pilote a tapé ou changé le site : différent de celui que la carte a montré (s.shownSite, le fichier lu) ET de celui qui est enregistré ; un site
  // changé ailleurs pendant la saisie (« Les réglages de la compagnie ont changé… », puis un second « Enregistrer ») n'est pas une saisie : il reste
  const touched = airline.site !== stored && airline.site !== s.shownSite,
    // le trigramme ôté depuis le dessin de la carte : le site tapé n'est pas envoyé, il reste dans son champ, la cause est redessinée sous lui
    waits = touched && siteCause(s)?.why === 'trigram',
    // à confirmer : le clic envoie toujours (la valeur exacte du champ) ; sinon la règle J : seulement un site tapé ou changé
    r = ask && !waits ? await companySite(s, raw, by, code) : touched && !waits ? await companySite(s, airline.site, by, code) : true;
  if (!r) {
    s.base = JSON.stringify({ // les autres champs sont écrits ; le site tapé reste dans son champ, le prochain « Enregistrer » le renvoie
      ...airline,
      site: stored
    });
    if (S === s) render();
    return;
  }
  // la tête de data/ après le commit du verbe (pose comme retrait) : la couche des données l'ADOPTE (ctx.data.adoptHead, Frame : l'arbre relu à cette tête, la copie du
  // fichier la suit) — sans elle, un second « Enregistrer » trouvait la copie ancienne et disait à tort que les réglages avaient changé ; faux sans lanceur, rien changé
  if (r !== true && r.head) await s.ctx.data.adoptHead?.(r.head);
  const saved = r === true ? { // le site n'a pas été envoyé : la carte montre celui qui est enregistré
    ...airline,
    site: stored
  } : airline;
  s.airline = waits ? airline : saved;
  s.base = JSON.stringify(saved);
  s.shownSite = saved.site;
  if (r !== true) s.confirm = await readConfirm(s); // la réponse du lanceur : l'état se relit chez lui (confirmé, ou un autre site)
  // un champ vidé (un site était montré : `touched`) est le RETRAIT, `site: ''` — host '' : aucun site ; sa phrase, une fois, à la place de « Compagnie enregistrée »
  s.ctx.notify(s.ctx.t(r !== true && !airline.site && r.host === '' ? TX.siteRemoved : TX.savedAirline), 'ok');
  // un avertissement d'une réponse réussie (`warning: 'merge-pending'`) : les mots du cadre (warningWords), une note d'information, une fois ; aucun code inconnu n'est dit
  const warn = r !== true && warningWords(r);
  if (warn) s.ctx.notify(s.ctx.t(warn), 'info');
  if (S === s) render();
}
/** (Re)lit ce que l'écran montre, au montage et quand le trigramme ou le dépôt a changé : ce qui n'est pas écrit et ne vaut
 *  plus est abandonné, un aperçu tenu en mémoire est refait sur le fichier relu. Faux : ce montage n'est plus le courant. */
async function load(s) {
  const at = stamp(s),
    logDoc = tri() ? await s.ctx.data.get(logPath()) : null;
  if (S !== s) return false;
  const fleetDoc = await s.ctx.data.get(fleetOf(s));
  if (S !== s) return false;
  const settings = await s.ctx.data.get(settingsOf(
    s)); // lue en dernier : un « frame-airline » arrivé pendant les autres lectures est dedans
  if (S !== s) return false;
  abandon(s, at);
  const held = HELD.get('airline');
  s.at = at;
  s.airline = held?.work || fromFile(s, settings);
  s.shownSite = fromFile(s, settings).site; // le site enregistré quand la carte se remplit : un site tapé en diffère
  s.confirm = await readConfirm(s);
  if (S !== s) return false;
  s.base = held ? held.base : JSON.stringify(s.airline);
  s.logDoc = logDoc;
  s.fleetDoc = fleetDoc;
  s.preview ||= (HELD.get('log') || HELD.get('fleet'))?.work || null; // SOG-0828 : un travail non écrit revient avec le module
  if (s.preview) await recheck(s, s.preview);
  if (S !== s) return false;
  render();
  return moved(s) ? load(s) : true; // changé pendant les lectures
}
/** Gestes des cartes. */
function onClick(e) {
  const b = e.target.closest('button');
  if (!b) return;
  const kind = b.closest('[data-kind]')?.dataset.kind;
  switch (b.dataset.do) {
    case 'clip':
      return fromClipboard(kind);
    case 'fetch':
      return fromSite(kind);
    case 'read':
      return read(kind);
    case 'apply':
      return once(S, () => apply(S));
    case 'cancel':
      drop(S.preview?.kind);
      S.preview = null;
      return render();
    case 'airline':
      return once(S, () => saveAirline(S));
  }
}

export async function mount(el, ctx) {
  // ce montage-ci : après chaque lecture, s'il n'est plus le montage courant (une autre page choisie pendant la lecture : unmount
  // a remis S à null, ou un nouveau montage l'a remplacé), il s'arrête — rien n'est posé sur un état démonté (A66 :
  // « Cannot set properties of null (setting 'onAirline') », une fois sur deux en passe groupée)
  const s = S = {
    el,
    ctx,
    text: {},
    html: {},
    from: {},
    preview: null,
    canFetch: !!ctx.net // le premier refus du site le coupe pour la session
  };
  el.innerHTML = `<style>${STYLE}</style><h1>${esc(tt(TX.title))}</h1><div data-body></div>`;
  // titre : sur un téléphone l'en-tête du cadre porte celui du module (ctx.titled) ; le h1 reste alors pour les lecteurs
  // d'écran seulement (f-sr), et suit « frame-titled » (frame/INTEGRATION.md § 6)
  S.srTitle = () => el.querySelector(':scope > h1')?.classList.toggle('f-sr', !!ctx.titled);
  S.srTitle();
  window.addEventListener('frame-titled', S.srTitle);
  S.body = el.querySelector('[data-body]');
  S.body.addEventListener('click', onClick);
  // compagnie lue en fond par le cadre (frame INTEGRATION § 6) : arrivée ou changée après le montage (premier passage
  // d'un dépôt), le fichier est relu et les cartes redessinées ; pas pendant une saisie dans le module
  S.onAirline = async () => {
    const self = S;
    if (self && moved(self)) return void load(self); // le dépôt a changé : tout est relu, ce qui n'est pas écrit abandonné
    if (!self?.body || !self.at || self.body.contains(document.activeElement) || HELD.has('airline')) return;
    const v = await Promise.resolve().then(() => ctx.data.read(settingsOf(S))).then(r => r?.value).catch(() => null);
    if (S !== self || !S.body || moved(S) || S.body.contains(document.activeElement)) return;
    S.airline = fromFile(S, v);
    S.shownSite = S.airline.site;
    S.confirm = await readConfirm(S); // un site réécrit (la synchronisation) : à confirmer de nouveau, le lanceur le dit
    if (S !== self) return;
    S.base = JSON.stringify(S.airline);
    render();
  };
  window.addEventListener('frame-airline', S.onAirline);
  // le lanceur arrive, part ou revient : la cause sous le champ du site suit (siteCause), sans attendre un geste ; pas pendant une saisie dans le module
  S.onLauncher = async () => {
    const self = S;
    if (!self?.body || self.body.contains(document.activeElement)) return;
    self.confirm = await readConfirm(self);
    if (S === self) render();
  };
  window.addEventListener('frame-launcher', S.onLauncher);
  await load(s);
}

export function unmount() {
  if (!S) return;
  window.removeEventListener('frame-titled', S.srTitle);
  window.removeEventListener('frame-airline', S.onAirline);
  window.removeEventListener('frame-launcher', S.onLauncher);
  S.body = null;
  S = null;
}
