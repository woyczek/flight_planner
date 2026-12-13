// V3 data — le calque « Lecteurs » de la carte de Données (SOG-0754, la règle de l'ergonome du 1er et du 2 décembre 2026) : ce que la suite sait LIRE, État par État et type par type, d'après
// frame/aerodb/reader_progress.json (GÉNÉRÉ, du dépôt seul : la page le lit, jamais le lanceur ; le téléphone aussi). Le calque « Données » (ce qui est à jour sur CE poste) reste celui d'aujourd'hui ;
// le radio « Données | Lecteurs » choisit ce que la carte dit, un seul calque à la fois, avec les mêmes gestes (survol et focus : l'infobulle ; toucher et clic : la fiche du pays).
//
// Ce module construit les morceaux de la carte pour « Lecteurs » (le radio, le titre, la légende, les pastilles de famille, la ligne de compte, le résumé PAR TYPE, la fiche) ; countries.js les place
// et dessine les contours. Rien n'est écrit : ni dans data/, ni dans la page au-delà de son état (S.cw.layer, S.cw.fam, S.cw.rdOpen).
//
// API : loadReaders() (au premier choix de « Lecteurs », jamais au montage), readersReady(), readersOn(), layerRadioHtml(), subtitleHtml(), titleHtml(), legendItemsHtml(ids), pathTip(id), pathStep(id), familiesHtml(), countLineHtml(),
//   summaryHtml(), sheetHtml(id), setLayer(layer), setFamily(fam), toggleRow(type).

import * as R from './model_readers.js';
import {
  dateWords,
  esc,
  li,
  S,
  tt
} from './state.js';
import {
  TX
} from './texts.js';
import {
  nameOf
} from './countries.js';
import {
  renderBuild
} from './panels.js';
import {
  scopeCell,
  scopeHeadHtml,
  scopeHeadText,
  scopeOn,
  scopeRow
} from './scope.js';

/** L'adresse du fichier, relative à ce module (déclaré dans meta.files : gardé hors ligne). */
export const PROGRESS_URL = '../../frame/aerodb/reader_progress.json';
const MAX_BYTES = 524288;
/** Lit le relevé au PREMIER choix de « Lecteurs » (jamais au montage : la vue par défaut est « Données », un écran ne charge pas ce qu'il ne montre pas, SOG-0780) ; une lecture qui tourne ou qui a réussi n'est pas relancée ; un fichier absent, trop gros ou illisible : la carte revient sur « Données » et UNE notification le dit, « Lecteurs » reste offert (le choisir de nouveau relance la lecture). */
export function loadReaders() {
  const c = S.cw;
  if (c.rd?.state === 'loading' || c.rd?.state === 'ready') return;
  c.rd = {
    state: 'loading'
  };
  const me = S;
  (async () => {
    try {
      const r = await fetch(new URL(PROGRESS_URL, import.meta.url), AbortSignal.timeout ? {
        signal: AbortSignal.timeout(4000)
      } : undefined);
      if (!r?.ok) throw new Error('absent');
      const t = await r.text();
      if (t.length > MAX_BYTES) throw new Error('trop gros');
      const rd = R.parseProgress(JSON.parse(t));
      if (!Object.keys(rd.zones).length) throw new Error('vide');
      if (S === me) c.rd = {
        state: 'ready',
        rd
      };
    } catch {
      if (S === me) {
        c.rd = null; // rien n'est gardé : le prochain choix relance la lecture
        c.layer = 'data'; // le radio REVIENT sur « Données »
        S.ctx.notify(tt(TX.rd.failed, {
          d: tt(TX.rd.layer.data)
        }), 'warn'); // UNE notification flottante : la cause, puis la conséquence ; le nom du bouton est pris de TX.rd.layer.data
      }
    }
    if (S === me) renderBuild();
  })();
}
export const readersReady = () => S.cw.rd?.state === 'ready';
/** La lecture du relevé tourne pour un calque « Lecteurs » déjà choisi : la carte est `aria-busy`. */
export const readersBusy = () => S.cw.layer === 'readers' && S.cw.rd?.state === 'loading';
/** Le calque « Lecteurs » est-il celui de la carte ? */
export const readersOn = () => S.cw.layer === 'readers' && readersReady();
const rdOf = () => S.cw.rd.rd;
const fam = () => S.cw.fam || 'all';
const typeName = t => tt(TX.rd.type[t]);
const pct = n => String(n);

/** Le radio « Données | Lecteurs » (un seul calque à la fois) ; '' tant que le relevé n'est pas lu. */
export function layerRadioHtml() {
  return `<div class="d-layers" role="radiogroup" aria-label="${esc(tt(TX.rd.layerLabel))}" title="${esc(tt(TX.rd.sub))}" data-layers>${['data', 'readers'].map(k => `<button type="button" role="radio" aria-checked="${S.cw.layer === k || !S.cw.layer && k === 'data'}" data-act="layer" data-layer="${k}">${esc(tt(TX.rd.layer[k]))}</button>`).join('')}</div>`;
}
/** Le sous-titre de la carte (il dit les deux calques) ; '' sans le radio. */
export const subtitleHtml = () => `<p class="f-muted d-mapsub" data-map-sub>${esc(tt(TX.rd.sub))}</p>`;
/** « Lecteurs : {y} % des types connus ont un lecteur officiel fini. », ou « aucun type décrit dans cette famille ». */
export function titleHtml() {
  const p = R.percentOf(rdOf(), fam()),
    none = !p.known;
  return `<p class="d-rdtitle" data-rd-title><b>${esc(none ? tt(TX.rd.titleNone) : tt(TX.rd.title, {
    pc: pct(p.pct)
  }))}</b></p>`;
}
/** Le pas de la teinte d'un pays (0 : pas de source … 4 : complet) pour la famille choisie. */
export const pathStep = id => R.stepOf(rdOf(), id, fam());
/** L'infobulle d'un pays (quatre lignes au plus, une ligne vide n'est pas écrite) ; le même texte va en infobulle native et en aria-label. */
export function pathTip(id, family = fam()) {
  const t = R.tipOf(rdOf(), id, family),
    c = nameOf(id);
  if (t.none) return tt(TX.rd.tip.none, {
    c
  });
  const names = a => a.map(typeName).join(', ');
  return [tt(TX.rd.tip.head, {
    c,
    f: t.done,
    n: t.known,
    pc: pct(t.pct)
  }), t.finished.length ? tt(TX.rd.tip.finished, {
    s: names(t.finished)
  }) : '', t.begun.length ? tt(TX.rd.tip.begun, {
    s: names(t.begun)
  }) : '', t.toWrite.length ? tt(TX.rd.tip.toWrite, {
    s: names(t.toWrite)
  }) : ''].filter(Boolean).join('\n');
}
/** La légende : seules les marques PRÉSENTES sur la carte, du pâle au foncé puis « pas de source », chacune avec son nombre de pays. */
export function legendItemsHtml(ids) {
  const n = {};
  for (const id of ids) {
    const s = pathStep(id);
    n[s] = (n[s] || 0) + 1;
  }
  return [1, 2, 3, 4, 0].filter(s => n[s]).map(s => `<button type="button" class="d-lgi d-lgb" data-act="rd-leg" data-step="${s}" data-rd-leg="${s}" aria-expanded="${S.cw.rdLeg === s}"><span class="d-sw" data-rd="${s}"></span>${esc(tt(TX.rd.legend[s]))} <b>${n[s]}</b></button>`).join('');
}
/** Toucher une entrée de la légende déplie la liste de ses États, et chacun ouvre sa fiche : le pas se lit sans la carte. */
export function legendListHtml(ids) {
  const step = S.cw.rdLeg;
  if (step === null || step === undefined) return '';
  const zs = ids.filter(id => pathStep(id) === step);
  return zs.length ? `<ul class="d-rdleglist" data-rd-leg-list="${step}">${zs.map(id => ({
    id,
    n: nameOf(id)
  })).sort((a, b) => a.n.localeCompare(b.n, ['fr', 'en', 'de', 'es'][li()])).map(x => `<li><button type="button" class="d-link" data-act="open-country" data-zone="${esc(x.id)}">${esc(x.n)}</button></li>`).join('')}</ul>` : '';
}
export function toggleLegendStep(step) {
  const k = Number(step);
  if (![0, 1, 2, 3, 4].includes(k)) return;
  S.cw.rdLeg = S.cw.rdLeg === k ? null : k;
  renderBuild();
}
/** Les pastilles de famille (Toutes + les familles qui ont un type décrit) : elles filtrent la carte ET le résumé. */
export function familiesHtml() {
  return `<div class="d-rdfams" role="group" aria-label="${esc(tt(TX.rd.familyLabel))}" data-rd-fams>${['all', ...R.describedFamilies(rdOf()).map(f => f.id)].map(f => `<button type="button" data-act="rd-fam" data-fam="${f}" aria-pressed="${fam() === f}">${esc(tt(TX.rd.family[f]))}</button>`).join('')}</div>`;
}
/** « Compté sur {n} type(s). » puis « {types non comptés}, obstacles, MORA, villes : hors compte. » (sans type non compté : « Obstacles, MORA, villes : hors compte. »), puis la ligne de l'atlas pour les procédures (SOG-0836). */
export function countLineHtml() {
  const pool = R.TYPES.filter(t => fam() === 'all' || R.familyOf(t).id === fam()),
    ds = pool.filter(t => R.describedOf(rdOf()).includes(t)),
    nd = pool.filter(t => !R.describedOf(rdOf()).includes(t));
  return `<p class="f-muted" data-rd-count>${esc(tt(TX.rd.count, {
    n: ds.length
  }) + ' ' + (nd.length ? tt(TX.rd.outsideNamed, {
    s: nd.map(typeName).join(', ')
  }) : tt(TX.rd.outside)))}</p>${fam() === 'proc' ? `<p class="f-muted" data-rd-atlas>${esc(tt(TX.rd.atlas))}</p>` : ''}`;
}
/** La ligne FRA (route libre : points et limites, UN document pour l'Europe, UN seul lecteur), hors carte, à la fin de la famille Route, dans la vue ET dans le résumé ; son état vient d'UN seul endroit (model_readers.fraState). Deux phrases : l'état, puis où les points et les zones sont comptés par État. */
const fraShown = () => fam() === 'all' || fam() === 'route';

function fraText() {
  return `${esc(tt(TX.rd.fra.line, {
    s: tt(TX.rd.fra.state[R.fraState()])
  }))} <br>${esc(tt(TX.rd.fra.byState, {
    a: typeName('route'),
    b: typeName('airspace')
  }))}`;
}
/** Les noms des États, dans l'ordre alphabétique du nom dans la langue. */
const namesOf = zs => zs.map(z => ({
  z,
  n: nameOf(z)
})).sort((a, b) => a.n.localeCompare(b.n, ['fr', 'en', 'de', 'es'][li()])).map(x => x.n);
/** Le résumé « Par type de lecteur », sous la carte : les neuf types dans l'ordre fixe des familles (jamais triés par score), une ligne chacun qui se déplie et nomme les États commencés puis à écrire (les
 *  finis ne sont pas nommés) ; un type que le relevé ne porte pas n'a pas de ligne ; FRA : sa ligne hors carte, à la fin de la famille Route, tant que la question de sa place est ouverte. */
export function summaryHtml() {
  const rows = R.summaryOf(rdOf(), fam()),
    open = S.cw.rdOpen || (S.cw.rdOpen = new Set()),
    line = r => {
      const on = open.has(r.type),
        names = namesOf(r.part),
        todo = namesOf(r.none);
      return `<li class="d-rdrow" data-rd-row="${r.type}"><button type="button" class="d-rdhead" data-act="rd-row" data-type="${r.type}" aria-expanded="${on}">${esc(tt(TX.rd.sum.row, {
        t: typeName(r.type),
        f: r.done,
        c: r.part.length,
        a: r.none.length
      }))}<span class="d-rdchev" aria-hidden="true"></span></button>${on ? `<div class="d-rdmore" data-rd-more>${names.length ? `<p data-rd-begun>${esc(tt(TX.rd.sum.begun, {
        s: names.join(', ')
      }))}</p>` : ''}${todo.length ? `<p data-rd-towrite>${esc(tt(TX.rd.sum.toWrite, {
        s: todo.join(', ')
      }))}</p>` : ''}</div>` : ''}</li>`;
    },
    out = [];
  for (const r of rows) {
    out.push(line(r));
    if (r.type === 'route' && fraShown()) out.push(`<li class="d-rdrow" data-rd-row="fra" data-rd-fra><span class="d-rdhead">${fraText()}</span></li>`);
  }
  return `<section class="d-rdsum" data-rd-summary><h4 class="d-sh">${esc(tt(TX.rd.sum.title))}</h4><ul class="d-rdlist">${out.join('')}</ul></section>`;
}
/** La fiche d'un pays ouverte depuis « Lecteurs » : en tête la première ligne de l'infobulle, puis la colonne « Lecteur » par famille et par type (fini, commencé, à écrire ; un type que l'État n'a pas n'est pas
 *  listé, sauf si « Ce poste » y a un fait mesuré : la case « Lecteur » est alors un tiret gris, SOG-0836), l'écart déclaré, et la règle des parts égales. Les types que le relevé ne porte pas ne comptent pas. */
/** Sous le nom d'un type d'espaces : les sortes LUES et NON LUES, nommées par leurs codes (FIR, CTA, TMA, CTR… ; P, R, D…) : jamais seulement « 2 sur 4 » (les dénominateurs varient d'un État à l'autre) ; '' pour les autres types. */
const sortsLines = s => s ? ['read', 'unread'].filter(k => s[k].length).map(k => `<br><span class="f-muted d-rdsorts" data-rd-sorts="${k}">${esc(tt(TX.rd.sheet[k], {
  s: s[k].join(', ')
}))}</span>`).join('') : '';
/** Le tableau « Lecteur | Ce poste » d'un État, et la phrase des parts égales qui le suit : UN composant, le même dans la fiche ouverte depuis « Lecteurs » (ouvert) et depuis « Données » (replié sous « Ce poste : … ») ; '' sans
 *  entrée du relevé pour l'État. */
export function tableHtml(id) {
  const rd = rdOf(),
    t = R.tipOf(rd, id, 'all'),
    e = Object.hasOwn(rd.zones, id) ? rd.zones[id] : null;
  if (!e || t.none) return '';
  // SOG-0754 lot 2 : la colonne « Ce poste » (l'état de ce poste, type par type : un mot, puis un nombre avec son unité) s'ajoute à « Lecteur » dès que la table de base/scope est là ; les deux colonnes sont indépendantes
  const poste = scopeOn() && !!scopeRow(id),
    cols = poste ? 3 : 2,
    cell = x => {
      const c = scopeCell(id, x);
      return c === null ? null : `<td class="d-rdst d-rdpo" data-po-type="${x}">${c}</td>`;
    };
  const rows = R.FAMILIES.map(f => {
    const described = R.describedOf(rd),
      lines = f.types.map(x => {
        const po = poste ? cell(x) : null;
        if (described.includes(x) && Object.hasOwn(e.types, x)) {
          return `<tr data-rd-type="${x}" data-rd-state="${e.types[x]}"><td>${esc(typeName(x))}${sortsLines(e.sorts?.[x])}${x === 'route' && e.gap ? `<br><span class="f-muted">${esc(tt(TX.rd.sheet.gap, {
        d: dateWords(e.gap)
      }))}</span>` : ''}</td><td class="d-rdst">${esc(tt(TX.rd.sheet.state[e.types[x]]))}</td>${poste ? po ?? `<td class="d-rdst d-rdpo f-muted" data-po-type="${x}" data-po-unmeasured>${esc(tt(TX.sc.word.unmeasured))}</td>` : ''}</tr>`; // le fichier porte le type et ce poste ne le mesure pas : « non mesuré » dans SA case (SOG-0836)
        }
        // SOG-0836 (l'ergonome) : un type que l'entrée de cet État ne porte pas (le fichier le décrit ailleurs ou pas du tout) n'a sa ligne que si « Ce poste » y a un fait MESURÉ : la case « Lecteur » est alors un tiret gris (comme « — (sans objet) ») ; sans fait mesuré, pas de ligne
        return po ? `<tr data-rd-type="${x}" data-rd-measured-only><td class="f-muted">${esc(typeName(x))}</td><td class="d-rdst f-muted" data-rd-nolect>—</td>${po}</tr>` : '';
      }).filter(Boolean); // une famille sans ligne n'a pas de titre
    return lines.length ? `<tr class="d-rdfam"><th scope="rowgroup" colspan="${cols}">${esc(tt(TX.rd.family[f.id]))}</th></tr>${lines.join('')}` : '';
  }).join('');
  return `<table class="d-rdtable" data-rd-table><thead><tr><th scope="col"><span class="d-vh">${esc(tt(TX.rd.sheet.type))}</span></th><th scope="col" class="d-rdst">${esc(tt(TX.rd.sheet.col))}</th>${poste ? `<th scope="col" class="d-rdst">${esc(tt(TX.sc.col))}</th>` : ''}</tr></thead><tbody>${rows}</tbody></table><p class="f-muted" data-rd-equal>${esc(tt(TX.rd.sheet.equal, {
    n: t.known
  }))}</p>`;
}
/** La phrase des lecteurs d'un État, sans le nom du pays (déjà dans le titre de la fiche ; il reste dans l'infobulle) : « Lecteurs officiels : 4 types finis sur 4 (100 %) », ou « Aucune source officielle connue ». */
function readersHeadText(id) {
  const t = R.tipOf(rdOf(), id, 'all');
  return t.none ? tt(TX.rd.sheet.none) : tt(TX.rd.sheet.head, {
    f: t.done,
    n: t.known,
    pc: pct(t.pct)
  });
}
export function sheetHtml(id) {
  const table = tableHtml(id);
  return `<div class="d-rdsheet" data-sheet-readers><p><b data-rd-head>${esc(readersHeadText(id))}</b></p>${table ? scopeHeadHtml(id) + table : ''}</div>`;
}
/** Le tableau quand le relevé des lecteurs n'a PAS pu être lu (la notification l'a dit) : jamais un dépliage vide : la colonne « Ce poste » (elle vient de base/scope, déjà lu) est remplie, la colonne « Lecteur » reste vide ; ni
 *  phrase des lecteurs, ni phrase des parts égales (elles viennent du relevé). */
function postOnlyTableHtml(id) {
  const rows = R.FAMILIES.map(f => `<tr class="d-rdfam"><th scope="rowgroup" colspan="3">${esc(tt(TX.rd.family[f.id]))}</th></tr>${f.types.map(x => {
    const c = scopeCell(id, x);
    return `<tr data-rd-type="${x}"><td>${esc(typeName(x))}</td><td class="d-rdst" data-rd-nolect></td>${c === null ? `<td class="d-rdst d-rdpo f-muted" data-po-type="${x}" data-po-unmeasured>${esc(tt(TX.sc.word.unmeasured))}</td>` : `<td class="d-rdst d-rdpo" data-po-type="${x}">${c}</td>`}</tr>`;
  }).join('')}`).join('');
  return `<table class="d-rdtable" data-rd-table data-rd-noreader><thead><tr><th scope="col"><span class="d-vh">${esc(tt(TX.rd.sheet.type))}</span></th><th scope="col" class="d-rdst">${esc(tt(TX.rd.sheet.col))}</th><th scope="col" class="d-rdst">${esc(tt(TX.sc.col))}</th></tr></thead><tbody>${rows}</tbody></table>`;
}
/** La fiche ouverte depuis « Données » : « Ce poste : … » en gras est le titre dépliable (replié à l'ouverture, 44 px au doigt, le signe de dépliage des autres lignes de l'écran) ; déplié : la phrase des lecteurs (graisse
 *  normale, ce à quoi la phrase des parts égales se rapporte), puis le MÊME tableau ; le fichier des lecteurs n'est lu qu'au premier dépliage (un écran ne charge pas ce qu'il ne montre pas) ; illisible : le tableau sans la
 *  colonne des lecteurs. '' sans ligne de la table de l'état du poste pour l'État. */
export function dataSheetHtml(id) {
  const text = scopeHeadText(id);
  if (!text) return '';
  const open = !!S.cw.dnOpen?.has(id),
    loading = S.cw.rd?.state === 'loading';
  const body = !open ? '' : readersReady() ? `<p data-dn-rdhead>${esc(readersHeadText(id))}</p>${tableHtml(id)}` : loading ? '' : postOnlyTableHtml(id);
  return `<div class="d-rdsheet d-dnfold" data-dn-head><button type="button" class="d-dnt" data-act="dn-table" data-zone="${esc(id)}" aria-expanded="${open}"><i class="d-chev" aria-hidden="true"></i><b>${text}</b></button>${open ? `<div data-dn-body${loading ? ' aria-busy="true"' : ''}>${body}</div>` : ''}</div>`;
}
/** Un toucher sur « Ce poste : … » : le tableau s'ouvre ou se replie ; le premier dépliage lit le relevé des lecteurs. */
export function toggleDataTable(id) {
  const open = S.cw.dnOpen || (S.cw.dnOpen = new Set());
  if (open.has(id)) open.delete(id);
  else {
    open.add(id);
    loadReaders();
  }
  renderBuild();
}
/** « Données » ou « Lecteurs » : le calque de la carte. */
export function setLayer(layer) {
  if (!['data', 'readers'].includes(layer)) return;
  S.cw.layer = layer; // le radio bascule tout de suite
  if (layer === 'readers') loadReaders(); // la lecture part au premier choix (et reprend après un échec)
  renderBuild();
}
/** Une pastille de famille : la carte et le résumé suivent. */
export function setFamily(f) {
  if (f !== 'all' && !R.describedFamilies(rdOf()).some(x => x.id === f)) return;
  S.cw.fam = f;
  renderBuild();
}
/** Une ligne du résumé se déplie ou se replie. */
export function toggleRow(type) {
  if (!R.describedOf(rdOf()).includes(type)) return;
  const open = S.cw.rdOpen || (S.cw.rdOpen = new Set());
  if (open.has(type)) open.delete(type);
  else open.add(type);
  renderBuild();
}
