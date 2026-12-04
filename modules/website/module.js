// V3 website — « Site » de l'appli Pilote (niveau 2), monté par le cadre (frame/SPEC.md § 3.2 ;
// modules/website/SPEC.md, INTEGRATION.md) : le site de la compagnie, sans API, par collage. Trois cartes :
//   · Mon journal des vols : la page « Log des vols » collée (HTML du presse-papiers d'abord, texte sinon) → mes lignes
//     (trigramme) dans pilot/<trigramme>/site_log.json, après l'aperçu de ce qui change ;
//   · Flotte de la compagnie : la page « Flotte » collée → airline/fleet.json (règles de fusion de la V2), après aperçu ;
//   · « Lire depuis le lanceur » sur ces deux cartes : la page du site par ctx.net (GET, relais du lanceur), mêmes
//     analyseurs, même aperçu ; site injoignable d'ici : « collage seulement » ;
//   · Compagnie : airline/settings.json (nom, adresse du site, pages), modifiable sur écran d'ordinateur, en lecture sur
//     téléphone ; le cadre l'expose aux modules en ctx.airline.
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

export {
  meta
};

const SETTINGS = 'airline/settings.json',
  FLEET = 'airline/fleet.json';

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
  apply: ['Enregistrer', 'Save', 'Speichern', 'Guardar'],
  cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
  logPreview: ['{a} nouvelle(s) ligne(s), {c} modifiée(s), {s} inchangée(s) ; {o} ligne(s) d’autres pilotes ignorée(s).',
    '{a} new row(s), {c} changed, {s} unchanged; {o} row(s) of other pilots ignored.',
    '{a} neue Zeile(n), {c} geändert, {s} unverändert; {o} Zeile(n) anderer Piloten ignoriert.',
    '{a} fila(s) nueva(s), {c} modificada(s), {s} sin cambios; {o} fila(s) de otros pilotos ignorada(s).'
  ],
  fleetPreview: ['{a} appareil(s) nouveau(x), {u} sur la page dont {c} modifié(s), {k} gardé(s) hors de la page.',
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
  noTrigram: ['Trigramme à régler (⚙) : il choisit vos lignes du journal.', 'Trigram to set (⚙): it picks your rows of the log.',
    'Trigramm einstellen (⚙): es wählt Ihre Zeilen im Flugbuch.', 'Trigrama por ajustar (⚙): elige sus filas del diario.'
  ],
  savedLog: ['Journal enregistré : {n} vol(s).', 'Log saved: {n} flight(s).', 'Flugbuch gespeichert: {n} Flug/Flüge.',
    'Diario guardado: {n} vuelo(s).'
  ],
  savedFleet: ['Flotte enregistrée : {n} appareil(s).', 'Fleet saved: {n} aircraft.', 'Flotte gespeichert: {n} Luftfahrzeug(e).',
    'Flota guardada: {n} aeronave(s).'
  ],
  kept: ['Gardé : {n} vol(s) au journal, mis à jour {d}.', 'Kept: {n} flight(s) in the log, updated {d}.',
    'Gespeichert: {n} Flug/Flüge, aktualisiert {d}.',
    'Guardado: {n} vuelo(s), actualizado {d}.'
  ],
  keptFleet: ['Gardée : {n} appareil(s), mise à jour {d}.', 'Kept: {n} aircraft, updated {d}.',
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
    aircraft: ['Page d’un appareil ({id})', 'Aircraft page ({id})', 'Luftfahrzeug-Seite ({id})', 'Página de una aeronave ({id})']
  },
  pathHint: ['Chemin sous le site (/log_vols.php) ou adresse complète.', 'Path under the website (/log_vols.php) or full address.',
    'Pfad unter der Website (/log_vols.php) oder vollständige Adresse.', 'Ruta bajo el sitio (/log_vols.php) o dirección completa.'
  ],
  saveAirline: ['Enregistrer la compagnie', 'Save the airline', 'Fluggesellschaft speichern', 'Guardar la aerolínea'],
  savedAirline: ['Compagnie enregistrée : elle partira à la prochaine synchronisation.',
    'Airline saved: it will leave at the next synchronisation.',
    'Fluggesellschaft gespeichert: sie geht bei der nächsten Synchronisation hinaus.',
    'Aerolínea guardada: saldrá en la próxima sincronización.'
  ],
  readOnly: ['Se modifie sur un écran d’ordinateur.', 'Edited on a computer screen.', 'Wird an einem Computerbildschirm bearbeitet.',
    'Se modifica en una pantalla de ordenador.'
  ],
  unset: ['non réglé', 'not set', 'nicht eingestellt', 'sin ajustar'],
  clipboardDenied: ['Presse-papiers refusé : collez dans la zone (Ctrl+V).', 'Clipboard refused: paste into the box (Ctrl+V).',
    'Zwischenablage verweigert: in das Feld einfügen (Strg+V).', 'Portapapeles denegado: pegue en el recuadro (Ctrl+V).'
  ]
};

let S = null;

/** Échappe un texte pour le HTML. */
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
/** Texte d'une ligne [fr, en, de, es]. */
const tt = (row, v) => S.ctx.t(row, v);
/** Trigramme de l'identité, majuscules. */
const tri = () => String(S.ctx.identity.trigram || '').trim().toUpperCase();
/** Chemin de mon journal du site. */
const logPath = () => `pilot/${tri()}/site_log.json`;
/** Écran d'ordinateur (la carte Compagnie s'y modifie). */
const wide = () => matchMedia('(min-width: 980px)').matches;
/** Date et heure UTC lisibles (« 23/10/2026 16:57Z »). */
const when = iso => iso ? fmtDateZ(iso, S.ctx.lang()) || '—' : '—';

// ---------------------------------------------------------------- écran
// placement seulement (primitives et jetons du cadre : frame/design/INTEGRATION.md) : aperçu borné en hauteur
const STYLE = `
[data-module="website"] .f-callout .f-scroll{max-height:260px;overflow-y:auto}`;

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
    pv = S.preview?.kind === kind ? S.preview : null;
  return `<div class="f-card" data-kind="${kind}"><h2>${esc(tt(isLog ? TX.log : TX.fleet))}</h2>
    <p class="f-muted">${esc(tt(isLog ? TX.logHelp : TX.fleetHelp))}${url ? ` <a href="${esc(url)}" target="_blank" rel="noopener">${esc(tt(TX.openPage))}</a>` : ''}</p>
    ${isLog && !tri() ? `<p class="f-warn">${esc(tt(TX.noTrigram))}</p>` : ''}
    <p class="f-muted">${esc(kept)}</p>
    <label class="f-field"><textarea rows="4" data-paste="${kind}" aria-label="${esc(tt(isLog ? TX.log : TX.fleet))}"></textarea></label>
    <div class="f-row">${url && S.canFetch ? `<button type="button" data-do="fetch">${esc(tt(TX.fetchSite))}</button>` : ''}${canPaste() ? `<button type="button" data-do="clip">${esc(tt(TX.clipboard))}</button>` : ''}<button type="button" class="primary" data-do="read">${esc(tt(TX.read))}</button></div>
    ${url && !S.canFetch ? `<p class="f-muted">${esc(tt(TX.pasteOnly))}</p>` : ''}
    ${pv ? `<div class="f-callout"><p>${esc(pv.summary)}</p>${pv.rows.length ? `<div class="f-scroll"><table class="f-table"><tbody>${pv.rows.map(r => `<tr>${r.map(c => `<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>` : ''}
      <div class="f-row" style="margin-top:8px"><button type="button" class="primary" data-do="apply">${esc(tt(TX.apply))}</button><button type="button" data-do="cancel">${esc(tt(TX.cancel))}</button></div></div>` : ''}
  </div>`;
}
/** Carte Compagnie : formulaire sur écran d'ordinateur, lecture seule sur téléphone. */
function airlineCard() {
  const a = S.airline,
    keys = ['recordFlight', 'log', 'fleet', 'aircraft'];
  if (!wide()) return `<div class="f-card"><h2>${esc(tt(TX.airline))}</h2><dl class="f-dl">
      <dt>${esc(tt(TX.name))}</dt><dd>${esc(a.name || tt(TX.unset))}</dd><dt>${esc(tt(TX.site))}</dt><dd>${esc(a.site || tt(TX.unset))}</dd>
      ${keys.map(k => `<dt>${esc(tt(TX.pages[k], { id: '{id}' }))}</dt><dd>${esc(a.pages[k] || tt(TX.unset))}</dd>`).join('')}</dl>
      <p class="f-muted">${esc(tt(TX.readOnly))}</p></div>`;
  const fld = (k, label, v, hint = '') => `<label class="f-field"><span>${esc(label)}</span><input data-a="${k}" value="${esc(v)}"${hint ? ` placeholder="${esc(hint)}"` : ''}></label>`;
  return `<div class="f-card"><h2>${esc(tt(TX.airline))}</h2><div class="f-grid" style="--f-min:220px">
      ${fld('name', tt(TX.name), a.name)}${fld('site', tt(TX.site), a.site, 'https://…')}
      ${keys.map(k => fld(`pages.${k}`, tt(TX.pages[k], { id: '{id}' }), a.pages[k], '/…')).join('')}</div>
      <p class="f-muted">${esc(tt(TX.pathHint))}</p>
      <button type="button" class="primary" data-do="airline">${esc(tt(TX.saveAirline))}</button></div>`;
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
  read(kind);
}
/** Analyse le collage d'une carte et prépare l'aperçu de ce qui change (rien n'est écrit). */
function read(kind) {
  const src = S.html[kind] || S.text[kind] || '';
  try {
    if (kind === 'log') {
      if (!tri()) return S.ctx.notify(tt(TX.noTrigram), 'warn');
      const rows = W.parseLog(src);
      if (!rows.length) return S.ctx.notify(tt(TX.nothing), 'warn');
      const m = W.mergeLog(W.keptLog(S.logDoc), rows, tri());
      S.preview = {
        kind,
        result: m,
        summary: tt(TX.logPreview, {
          a: m.added,
          c: m.changed,
          s: m.same,
          o: m.others
        }),
        rows: m.news.slice(0, 30).map(r => [r.date, r.time, r.callsign, r.registration, [r.dep, r.arr].filter(Boolean).join(' → '), r
          .mission
        ])
      };
    } else {
      const page = W.parseFleet(src);
      if (!page.length) return S.ctx.notify(tt(TX.nothing), 'warn');
      const before = W.keptFleet(S.fleetDoc),
        m = W.mergeFleet(before, page),
        old = new Set(before.map(a => a.registration));
      S.preview = {
        kind,
        result: m,
        summary: tt(TX.fleetPreview, {
          a: m.added,
          u: m.updated + m.added,
          c: m.changed.length,
          k: m.kept
        }),
        rows: m.aircraft.filter(a => !old.has(a.registration) || m.changed.includes(a.registration)).slice(0, 30).map(a => [a
          .registration, a.type,
          a.operator, a.base, a.location
        ])
      };
    }
  } catch (e) {
    return sayReadFailure(kind, e);
  }
  drop('log'); // un seul aperçu à la fois : celui qu'on tenait en mémoire est remplacé
  drop('fleet');
  render();
}
/** SOG-0828 : une lecture en échec — la phrase de son code ; hors « colonnes », le détail va au diagnostic (ctx.readFailure). */
function sayReadFailure(kind, e) {
  if (e?.code === 'columns') return S.ctx.notify(tt(TX.readColumns), 'err');
  const kept = e?.code === 'kept';
  S.ctx.readFailure?.(e, {
    head: tt(kind === 'log' ? TX.log : TX.fleet),
    file: kept ? kind === 'log' ? logPath() : FLEET : ''
  });
  S.ctx.notify(tt((kept ? TX.readKept : TX.readFailed)[kind]), 'err');
}
// SOG-0828 : « Enregistrer » refusé par le navigateur. Le travail (l'aperçu, ou les champs de la compagnie) reste en mémoire du MODULE, il survit au démontage ;
// le cadre le dit avec ses phrases « Travail non gardé » (ctx.memoryOnly) ; relâché à l'écriture confirmée, ou quand le pilote l'abandonne.
const HELD = new Map(); // 'log' | 'fleet' | 'airline' → { work, release }
function drop(kind) {
  HELD.get(kind)?.release?.();
  HELD.delete(kind);
}

function hold(s, kind, e, work, file) {
  const title = TX[kind];
  s.ctx.writeFailure?.(e, {
    head: s.ctx.t(title),
    file
  });
  drop(kind);
  HELD.set(kind, {
    work,
    release: s.ctx.memoryOnly?.(title, e, {
      say: true
    })
  });
}
/** Écrit ce que l'aperçu montre : mon journal (pilot/<trigramme>/site_log.json) ou la flotte (airline/fleet.json). */
async function apply() {
  const s = S,
    p = s?.preview;
  if (!p) return;
  const at = new Date().toISOString(),
    log = p.kind === 'log',
    file = log ? logPath() : FLEET,
    doc = log ? {
      schema: 1,
      updated_at: at,
      by: 'website',
      entries: p.result.entries
    } : {
      schema: 1,
      updated_at: at,
      by: tri() || 'website',
      aircraft: p.result.aircraft
    };
  try {
    await s.ctx.data.put(file, doc);
  } catch (e) {
    return hold(s, p.kind, e, p, file); // l'aperçu reste, « Enregistrer » avec lui ; la ligne « Gardé » dit ce qui est écrit
  }
  drop(p.kind);
  s.ctx.notify(tt(log ? TX.savedLog : TX.savedFleet, {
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
/** Enregistre la compagnie (champs de la carte), normalisée. */
async function saveAirline() {
  const s = S,
    v = {
      pages: {}
    };
  for (const i of s.body.querySelectorAll('[data-a]')) {
    const k = i.dataset.a;
    k.startsWith('pages.') ? v.pages[k.slice(6)] = i.value : v[k] = i.value;
  }
  const airline = s.airline = W.airlineSettings(v);
  try {
    await s.ctx.data.put(SETTINGS, {
      ...((await s.ctx.data.get(SETTINGS)) || {}),
      ...airline,
      schema: 1,
      updated_at: new Date().toISOString(),
      by: tri()
    });
  } catch (e) {
    return hold(s, 'airline', e, airline, SETTINGS);
  }
  drop('airline');
  s.ctx.notify(tt(TX.savedAirline), 'ok');
  if (S === s) render();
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
      return apply();
    case 'cancel':
      drop(S.preview?.kind);
      S.preview = null;
      return render();
    case 'airline':
      return saveAirline();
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
  const settings = await ctx.data.get(SETTINGS);
  if (S !== s) return;
  S.airline = HELD.get('airline')?.work || W.airlineSettings(settings || ctx.airline || {});
  S.preview = (HELD.get('log') || HELD.get('fleet'))?.work || null; // SOG-0828 : un travail non écrit revient avec le module
  // compagnie lue en fond par le cadre (frame INTEGRATION § 6) : arrivée ou changée après le montage (premier passage
  // d'un dépôt), le fichier est relu et les cartes redessinées ; pas pendant une saisie dans le module
  S.onAirline = async () => {
    const self = S;
    if (!self?.body || self.body.contains(document.activeElement) || HELD.has('airline')) return;
    const v = await Promise.resolve().then(() => ctx.data.read(SETTINGS)).then(r => r?.value).catch(() => null);
    if (S !== self || !S.body || S.body.contains(document.activeElement)) return;
    S.airline = W.airlineSettings(v || ctx.airline || {});
    render();
  };
  window.addEventListener('frame-airline', S.onAirline);
  const logDoc = tri() ? await ctx.data.get(logPath()) : null;
  if (S !== s) return;
  S.logDoc = logDoc;
  const fleetDoc = await ctx.data.get(FLEET);
  if (S !== s) return;
  S.fleetDoc = fleetDoc;
  render();
  // passage écran ↔ téléphone : carte Compagnie redessinée
  S.mq = matchMedia('(min-width: 980px)');
  S.onMq = () => render();
  S.mq.addEventListener('change', S.onMq);
}

export function unmount() {
  if (!S) return;
  window.removeEventListener('frame-titled', S.srTitle);
  S.mq?.removeEventListener('change', S.onMq);
  window.removeEventListener('frame-airline', S.onAirline);
  S.body = null;
  S = null;
}
