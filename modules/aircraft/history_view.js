// V3 aircraft — le groupe « Historique » de l'éditeur d'un aéronef (SOG-0989, SPEC § 3 bis L6 ; maquette regardée par l'ergonome le
// 30 déc. 2026) : les évènements saisis (le plus récent en haut), les atterrissages durs lus des comptes rendus (discrets, sans bouton), la
// ligne des vols au-delà de la révision (en tête et en orange tant qu'aucune révision ne l'a suivie, sinon rangée à sa date, discrète), le
// bouton « Ajouter » et sa ligne de saisie. Rien n'est écrit ici : l'éditeur garde les évènements à enregistrer et les écrit avec
// « Enregistrer » (fleet_history.js addEvent / removeEvent). Le calcul est fleet_history.js ; les mots, ici seulement.
//   TX ; historyHtml(ctx, { hist, row, open, currency, now }) → le groupe ; listOf(hist) → les évènements après les gestes en cours
//   pushEvent(hist, form) → { ok } | { refused } ; dropEvent(hist, key) ; pendingText(ctx, hist, due) → la phrase des changements
//   HIST_STYLE : le style du groupe, posé par l'hôte
import '../../frame/lib/esc.js';
import {
  cleanEvent
} from './fleet_history.js';
import {
  svg
} from '../../frame/lib/icons.js';
import {
  dayOf,
  dueText
} from './fleet_state_read.js';

const esc = globalThis.FrameEsc,
  NB = '\u00a0';

export const TX = {
  legend: ['Historique', 'History', 'Verlauf', 'Historial'],
  // les mots des fiches et de Réglages (« Révision rapide tous les (h) », sheets_texts.js), dans les quatre langues
  acquisition: ['Acquisition', 'Acquisition', 'Übernahme', 'Adquisición'],
  check: ['Révision rapide', 'Check', 'Kleine Inspektion', 'Revisión menor'],
  overhaul: ['Grande révision', 'Overhaul', 'Grundüberholung', 'Revisión general'],
  service: ['État\u202f: en service', 'State: in service', 'Zustand: in Betrieb', 'Estado: en servicio'],
  maintenance: ['État\u202f: en maintenance', 'State: in maintenance', 'Zustand: in Wartung', 'Estado: en mantenimiento'],
  hard: ['Atterrissage dur (compte rendu)', 'Hard landing (report)', 'Harte Landung (Bericht)', 'Aterrizaje duro (informe)'],
  derog1: ['1 vol au-delà de la révision depuis le {d}', '1 flight beyond the check since {d}',
    '1 Flug über die Inspektion hinaus seit {d}',
    '1 vuelo más allá de la revisión desde el {d}'
  ],
  derogN: ['{n} vols au-delà de la révision depuis le {d}', '{n} flights beyond the check since {d}',
    '{n} Flüge über die Inspektion hinaus seit {d}', '{n} vuelos más allá de la revisión desde el {d}'
  ],
  empty: ['Aucun évènement.', 'No event.', 'Kein Ereignis.', 'Ningún evento.'],
  del: ['Supprimer cet évènement', 'Delete this event', 'Dieses Ereignis löschen', 'Eliminar este evento'],
  add: ['Ajouter', 'Add', 'Hinzufügen', 'Añadir'],
  addTo: ['Ajouter à l’historique', 'Add to the history', 'Zum Verlauf hinzufügen', 'Añadir al historial'],
  cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
  kind: ['Nature', 'Kind', 'Art', 'Tipo'],
  date: ['Date', 'Date', 'Datum', 'Fecha'],
  counter: ['Compteur (h)', 'Counter (h)', 'Zähler (h)', 'Contador (h)'],
  cost: ['Coût ({c})', 'Cost ({c})', 'Kosten ({c})', 'Coste ({c})'],
  costBare: ['Coût', 'Cost', 'Kosten', 'Coste'],
  optional: ['facultatif', 'optional', 'optional', 'opcional'],
  note: ['Note', 'Note', 'Notiz', 'Nota'],
  oneLine: ['une ligne', 'one line', 'eine Zeile', 'una línea'],
  acqDone: ['Acquisition (déjà notée)', 'Acquisition (already noted)', 'Übernahme (bereits erfasst)', 'Adquisición (ya anotada)'],
  bad: ['Évènement incomplet : la date et le compteur (en heures, 0 ou plus) sont demandés ; le coût, s’il est donné, est un nombre.',
    'Incomplete event: the date and the counter (in hours, 0 or more) are required; the cost, if given, is a number.',
    'Unvollständiges Ereignis: Datum und Zähler (in Stunden, 0 oder mehr) sind nötig; die Kosten, falls angegeben, sind eine Zahl.',
    'Evento incompleto: se piden la fecha y el contador (en horas, 0 o más); el coste, si se da, es un número.'
  ],
  twoAcq: ['Une seule acquisition par aéronef.', 'One acquisition per aircraft.', 'Nur eine Übernahme pro Luftfahrzeug.',
    'Una sola adquisición por aeronave.'
  ],
  // la ligne des changements, avant « Enregistrer » (l'ergonome : jamais « … après Enregistrer »)
  toSave1: ['1 évènement à enregistrer.', '1 event to save.', '1 Ereignis zu speichern.', '1 evento por guardar.'],
  toSaveN: ['{n} évènements à enregistrer.', '{n} events to save.', '{n} Ereignisse zu speichern.', '{n} eventos por guardar.'],
  toDel1: ['1 évènement à supprimer.', '1 event to delete.', '1 Ereignis zu löschen.', '1 evento por eliminar.'],
  toDelN: ['{n} évènements à supprimer.', '{n} events to delete.', '{n} Ereignisse zu löschen.', '{n} eventos por eliminar.'],
  next: ['Prochaine échéance\u202f: {d}.', 'Next due: {d}.', 'Nächste Fälligkeit: {d}.', 'Próximo vencimiento: {d}.']
};

const LANGS = ['fr', 'en', 'de', 'es'];
/** Un nombre dans l'écriture de la langue (au dixième au plus). */
const qty = (ctx, v) => Number(v).toLocaleString(LANGS[Math.max(0, LANGS.indexOf(ctx.lang?.() || 'fr'))] || 'fr', {
  maximumFractionDigits: 2
});

/** Les évènements de l'éditeur après les gestes en cours : ceux du fichier non supprimés (clé « b<rang> ») et les ajoutés (« a<rang> »). */
export function listOf(hist) {
  return [...hist.base.map((e, i) => ({
    e,
    key: `b${i}`
  })).filter(x => !hist.removed.includes(x.key)), ...hist.added.map((e, i) => ({
    e,
    key: `a${i}`
  }))];
}

/** La ligne de saisie lue : un évènement entier, ou un refus (rien d'ajouté). */
export function pushEvent(hist, form) {
  const num = v => String(v ?? '').replace(/[\s\u00a0\u202f]/g, '').replace(',', '.');
  const e = cleanEvent({
    kind: form.kind,
    date: form.date,
    hours: num(form.hours) === '' ? null : num(form.hours),
    note: form.note,
    cost: num(form.cost)
  });
  if (!e || e.kind === 'state') return {
    refused: 'bad'
  };
  if (e.kind === 'acquisition' && listOf(hist).some(x => x.e.kind === 'acquisition')) return {
    refused: 'twoAcq'
  };
  hist.added.push(e);
  return {
    ok: true
  };
}
/** Un évènement supprimé de l'éditeur : un ajouté s'en va, un du fichier sera supprimé à l'enregistrement. */
export function dropEvent(hist, key) {
  if (/^a\d+$/.test(key)) hist.added.splice(Number(key.slice(1)), 1);
  else if (/^b\d+$/.test(key) && !hist.removed.includes(key) && hist.base[Number(key.slice(1))]) hist.removed.push(key);
}

/** La phrase des changements de l'historique : « 1 évènement à enregistrer. Prochaine échéance : grande révision dans 186 h. » ; '' sans geste. */
export function pendingText(ctx, hist, due) {
  const t = (row, v) => ctx.t(row, v),
    a = hist.added.length,
    r = hist.removed.length,
    parts = [a ? a === 1 ? t(TX.toSave1) : t(TX.toSaveN, {
      n: a
    }) : '', r ? r === 1 ? t(TX.toDel1) : t(TX.toDelN, {
      n: r
    }) : ''].filter(Boolean);
  if (!parts.length) return '';
  if (due && !due.none) parts.push(t(TX.next, {
    d: dueText(ctx, due)
  }));
  return parts.join(' ');
}

/** Les deux morceaux d'un évènement (l'ergonome, 30 déc. 2026 : jamais coupés en leur milieu, côte à côte comme la ligne d'état de la flotte,
 *  sans « · » entre eux ; le second passe dessous quand la ligne est étroite) : « 1er mai · Révision rapide » et « 1 204 h · 350 EUR » (le coût
 *  sans monnaie si la compagnie n'en a pas choisi). */
function eventHtml(ctx, e, currency) {
  const kind = e.kind === 'state' ? ctx.t(e.state === 'maintenance' ? TX.maintenance : TX.service) : ctx.t(TX[e.kind]),
    nums = [`${qty(ctx, e.hours)}${NB}h`, e.cost !== undefined ? `${qty(ctx, e.cost)}${currency ? `${NB}${currency}` : ''}` : ''].filter(Boolean)
    .join(' · ');
  return `<span class="ac-hline"><span><b>${esc(dayOf(ctx, e.date))}</b> · ${esc(kind)}</span><span>${esc(nums)}</span></span>`;
}

/** Le groupe « Historique ». hist : { base, added, removed } ; row : la ligne d'état de l'aéronef (hards, derog) ou null ; open : la ligne
 *  de saisie ouverte ; now : le jour (AAAA-MM-JJ) prérempli ; hoursNow : les heures prérempliées du compteur. */
export function historyHtml(ctx, {
  hist,
  row = null,
  open = false,
  currency = '',
  now = '',
  hoursNow = null
}) {
  const t = (r, v) => ctx.t(r, v),
    items = listOf(hist),
    entries = [...items.map(x => ({
      date: x.e.date,
      html: `<li data-ev="${esc(x.key)}">${eventHtml(ctx, x.e, currency)}<button type="button" class="ac-hdel" data-do="hist-del" data-ev="${esc(x.key)}" aria-label="${esc(t(TX.del))}" title="${esc(t(TX.del))}">${svg('trash', { size: 18 })}</button>${x.e.note ? `<small>${esc(x.e.note)}</small>` : ''}</li>`
    })), ...(row?.hards || []).map(h => ({
      date: h.date,
      html: `<li class="ac-hquiet" data-hard><span class="ac-hline"><span><b>${esc(dayOf(ctx, h.date))}</b> · ${esc(t(TX.hard))}</span></span>${h.note ? `<small>« ${esc(h.note)} »</small>` : ''}</li>`
    }))];
  // les vols au-delà de la révision : une alerte tant qu'aucune révision ne les a suivis ; après une révision, un fait passé à sa date
  const d = row?.derog;
  let head = '';
  if (d?.n) {
    const text = d.n === 1 ? t(TX.derog1, {
        d: dayOf(ctx, d.since)
      }) : t(TX.derogN, {
        n: d.n,
        d: dayOf(ctx, d.since)
      }),
      past = items.some(x => (x.e.kind === 'check' || x.e.kind === 'overhaul') && x.e.date >= d.since);
    if (past) entries.push({
      date: d.since,
      html: `<li class="ac-hquiet" data-derog="past"><span>${esc(text)}</span></li>`
    });
    else head = `<li class="ac-hlate" data-derog="open"><span>${esc(text)}</span></li>`;
  }
  // le plus récent en haut ; le même jour, le dernier noté en haut
  entries.forEach((x, i) => x.i = i);
  entries.sort((x, y) => y.date.localeCompare(x.date) || y.i - x.i);
  const acq = items.some(x => x.e.kind === 'acquisition'),
    list = head || entries.length ? `<ul class="ac-hist">${head}${entries.map(x => x.html).join('')}</ul>` : `<p class="f-muted">${esc(t(TX.empty))}</p>`,
    form = open ? `<div class="ac-hadd" data-histform>
      <label class="f-field">${esc(t(TX.kind))}<select data-h="kind"><option value="check">${esc(t(TX.check))}</option><option value="overhaul">${esc(t(TX.overhaul))}</option><option value="acquisition"${acq ? ' disabled' : ''}>${esc(t(acq ? TX.acqDone : TX.acquisition))}</option></select></label>
      <label class="f-field">${esc(t(TX.date))}<input type="date" data-h="date" value="${esc(now)}"></label>
      <label class="f-field">${esc(t(TX.counter))}<input data-h="hours" inputmode="decimal" autocomplete="off" value="${hoursNow === null ? '' : esc(qty(ctx, hoursNow))}"></label>
      <label class="f-field">${esc(currency ? t(TX.cost, { c: currency }) : t(TX.costBare))}<input data-h="cost" inputmode="decimal" autocomplete="off" placeholder="${esc(t(TX.optional))}"></label>
      <label class="f-field ac-hwide">${esc(t(TX.note))}<input data-h="note" maxlength="200" autocomplete="off" placeholder="${esc(t(TX.oneLine))}"></label>
      <div class="f-row ac-hwide"><button type="button" data-do="hist-push">${esc(t(TX.addTo))}</button><button type="button" data-do="hist-cancel">${esc(t(TX.cancel))}</button></div></div>` :
    `<div class="f-row"><button type="button" data-do="hist-open">${esc(t(TX.add))}</button></div>`;
  return `<fieldset class="ac-group" data-hist><legend>${esc(t(TX.legend))}</legend>${list}${form}</fieldset>`;
}

/** Le style du groupe (jetons du cadre) : une ligne par évènement, la corbeille étroite à droite ; la saisie sur deux colonnes au
 *  téléphone, quatre sur un grand écran. */
export const HIST_STYLE = `[data-module="aircraft"] .ac-hist{list-style:none;margin:0;padding:0}
[data-module="aircraft"] .ac-hist>li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 8px;align-items:center;padding:8px 0;border-top:1px solid var(--sog-border)}
[data-module="aircraft"] .ac-hist>li:first-child{border-top:0}
[data-module="aircraft"] .ac-hist b{font-weight:600}
[data-module="aircraft"] .ac-hist small{grid-column:1;color:var(--sog-muted)}
[data-module="aircraft"] .ac-hline{display:flex;flex-wrap:wrap;gap:0 1em}
[data-module="aircraft"] .ac-hline>span{white-space:nowrap}
[data-module="aircraft"] .ac-hist .ac-hquiet{color:var(--sog-muted)}
[data-module="aircraft"] .ac-hist .ac-hlate{color:var(--sog-warn)}
[data-module="aircraft"] .ac-hdel{min-width:var(--sog-touch);min-height:var(--sog-touch);padding:0;display:inline-flex;align-items:center;justify-content:center}
[data-module="aircraft"] .ac-hadd{display:grid;grid-template-columns:1fr 1fr;gap:8px 12px;margin-top:8px}
[data-module="aircraft"] .ac-hadd .ac-hwide{grid-column:1/-1}
@container (min-width: 700px){[data-module="aircraft"] .ac-hadd{grid-template-columns:12em 11em 8em 8em}}`;
