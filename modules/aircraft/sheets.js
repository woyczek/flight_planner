// V3 aircraft — la vue « Fiches » de l'application Maintenance (V3_SPECIFICATION § 10.34, lot A2, étape 3 ; SPEC.md § 4) :
// la liste des fiches de performances par famille, leur éditeur, les imports (fichier, texte collé, réponse de ChatGPT),
// l'aperçu champ par champ avant toute écriture, l'export .lnmperf et JSON, le retrait.
//
// Ce code vient de Fuel (modules/fuel/module.js, écran « Fiches » : renderSheets, onSheetsClick, renderEditor, review,
// applyReview…), déplacé et non réécrit : la logique des fiches est celle d'aerodb (AeroDBSheets, `aircraft().lib`), les
// écritures passent toutes par `aircraft().sheets.put(fiche, { source })` ; les globales de Fuel (S.sheets, S.A, S.body,
// S.edit, S.pending, S.queue, S.coTypes, tt…) sont ici l'état d'une fermeture, créée par module.js.
//
// Ajouts de ce module : l'origine et la date de chaque champ (`sheets.origins(id)`), la recherche de la liste.
//
// Interface : createSheetsView(host), host = { ctx, body() (l'élément où dessiner, null une fois démonté ou si la vue n'est
// pas affichée), gone() (vrai une fois démonté), back() (appelé au retour à la liste), changed() (appelé quand les fiches ou
// les types de la flotte ont changé : le module republie sa ligne d'état) } → { load, render(id?), onClick, onInput, onChange,
// onKey, onFocusIn, onFocusOut, onPointerDown, counts, editing, stop }.
//
// « Nouvelle fiche » (l'utilisateur, 21 déc. 2026 : « pas de complétion. on avait pourtant dit « le même champ partout » ») : le champ
// d'aéronef commun (frame/lib/aircraft_field.js), posé en tête de la liste, et non plus une boîte nue. Une proposition donne son type ;
// un code absent de la liste est accepté avec sa phrase (« Type absent de la liste : la fiche sera créée sous le code ZZZC. ») ; un
// texte sans forme de code est refusé, sa ligne sous le champ et « Créer la fiche » éteint. Une fois créée, la fiche porte le code :
// le registre le connaît partout.
import {
  copyText
} from '../../frame/lib/clipboard.js'; // marche aussi en http (tablette servie par le poste)
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne bouge ni le défilement ni la frappe
import * as FU from '../../frame/lib/fuel_units.js'; // les unités du carburant du cadre (SOG-0032 : jamais recodées ici)
import * as PH from '../stats/phases.js'; // les fenêtres de palier des journaux Fuel Phase Monitor (SOG-0052), en calcul pur
import * as J from '../stats/journals.js'; // la lecture des journaux (fichier choisi, dossier Output par le lanceur), partagée
import {
  TX,
  FIELD_TX,
  OPTION_TX,
  PATH_TX,
  FIELD_HINT,
  SRC_TX
} from './sheets_texts.js';
import {
  createAircraftField,
  TYPE_CODE
} from '../../frame/lib/aircraft_field.js'; // le champ d'aéronef commun (« Nouvelle fiche »)
import {
  openRpmDialog,
  flowFaults,
  markFaults
} from './rpm_dialog.js'; // la boîte d'une ligne de la table régime / débit au téléphone (la boîte du cadre, .f-modal)
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition

/** SOG-0521 (1) : l'adresse du champ « Dossier d'X-Plane » de Données (il vient dans la vue, avec le focus) : le dossier Output du poste s'en déduit, il n'y a plus de second réglage ici. */
const XP_DATA_HREF = '?app=maintenance#data?xplane=1';
/** Style de la vue (jetons et classes du cadre, quelques règles en plus ; repris des règles « fu- » de Fuel). */
// la grille des champs : deux colonnes au téléphone (150 px au moins par case : 96 px en faisait trois, libellés sur trois lignes,
// listes tronquées), chaque champ à sa hauteur (étirés à la rangée, les champs vides grandissaient : retour de l'utilisateur, 30/10) ;
// une case à cocher à sa taille (la largeur pleine des champs du cadre la prenait aussi : son libellé passait sur trois lignes) ; une
// ligne de la liste : le texte prend la largeur restante, sous 480 px les actions passent dessous, à droite (iPhone, cupertino, 30/10)
export const SHEETS_STYLE = `[data-module="aircraft"] .ac-g3{--f-min:150px;align-items:start}
[data-module="aircraft"] .ac-g3 .f-check input{width:auto;flex:none}
[data-module="aircraft"] .f-table .ac-txt{white-space:normal;overflow-wrap:anywhere;min-width:9em}
[data-module="aircraft"] .ac-hide{display:none}
[data-module="aircraft"] details.ac-rpmgroup>summary{cursor:pointer;margin:6px 0 2px;font-weight:600}
[data-module="aircraft"] details.ac-curves>summary{cursor:pointer;margin:4px 0;font-weight:600}
[data-module="aircraft"] .ac-rpmread{table-layout:fixed}
[data-module="aircraft"] .ac-rpmread tr[data-do="rpmrow"]{cursor:pointer}
[data-module="aircraft"] .ac-rpmread tr[data-do="rpmrow"]:focus{outline:none;background:color-mix(in srgb, var(--sog-accent) 12%, transparent)} /* la ligne en focus : un fond léger (le contour de la ligne était coupé sur les côtés) */
.f-modal.ac-rpmdlg .ac-g3{--f-min:150px;align-items:start} /* la boîte d'une ligne (posée hors du module) : deux champs de front au téléphone */
.f-modal.ac-rpmdlg input[aria-invalid="true"],[data-module="aircraft"] input[data-rpm][aria-invalid="true"]{border-color:var(--sog-err);outline:1px solid var(--sog-err)} /* une borne de débit incohérente avec le nominal (K2795, K2819) */
[data-module="aircraft"] td small[data-rpmfault]{display:block;white-space:normal;text-align:left;max-width:9em} /* sa phrase sous le champ, dans la cellule de la table de l'ordinateur */
[data-module="aircraft"] .ac-rpmfoot{margin-top:var(--sog-gap)} /* « + Altitude » et « Proposer depuis les mesures » : leur ligne, à part du dernier groupe */
[data-module="aircraft"] .ac-svg{display:block;max-width:640px;background:var(--sog-chart-bg);border-radius:var(--sog-radius-s)}
[data-module="aircraft"] .ac-svg text{fill:var(--sog-muted);font-size:11px}
[data-module="aircraft"] .ac-legend{display:flex;flex-wrap:wrap;gap:4px 12px;margin:4px 0 8px;font-size:var(--sog-size-s)}
[data-module="aircraft"] .ac-legend i{display:inline-block;width:12px;height:12px;margin-right:4px;vertical-align:-1px;border-radius:var(--sog-radius-s)}
[data-module="aircraft"] .ac-legend i.ac-meas{background:none;border:2px solid var(--sog-muted);border-radius:0}
/* SOG-0074 : la ligne de tête de l'éditeur reste en haut (nom de la fiche et unité, celle-ci menant à son choix) */
[data-module="aircraft"] .ac-edithead{position:sticky;top:0;z-index:5;background:var(--sog-bg);margin-bottom:var(--sog-gap);padding:4px 0}
[data-module="aircraft"] .ac-mark{color:var(--sog-muted);margin-left:4px;cursor:help;font-size:var(--sog-size-s)}
[data-module="aircraft"] .ac-sources{font-weight:400;margin-left:6px}
@media (max-width: 760px){[data-module="aircraft"] .ac-sources{display:block;margin:2px 0 0}}
[data-module="aircraft"] tr.ac-rpmwarn td{background:color-mix(in srgb, var(--sog-warn) 18%, transparent)}
[data-module="aircraft"] .ac-cat{margin:var(--sog-gap) 0 4px;font-size:1em;color:var(--sog-muted)}
[data-module="aircraft"] [data-sheets] .f-list .f-item>div:first-child{min-width:0}
[data-module="aircraft"] [data-sheets] .f-list .f-item:is([data-id],[data-type]){cursor:pointer} /* toute la ligne ouvre la fiche (SOG-0190) */
[data-module="aircraft"] [data-sheets] .ac-sheetname{min-height:0;min-width:0;padding:0;margin:0;border:0;background:none;box-shadow:none;font:inherit;font-weight:700;color:var(--sog-accent);text-align:start;cursor:pointer}
[data-module="aircraft"] [data-sheets] .ac-sheetname:hover,[data-module="aircraft"] [data-sheets] .ac-sheetname:focus-visible{text-decoration:underline}
[data-module="aircraft"] [data-sheets] .f-list .f-item>div:first-child>:is(a,b,button):first-child{display:inline-block;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;vertical-align:bottom}
[data-module="aircraft"] [data-sheets] .f-list .f-item>.f-row{justify-content:flex-end}
@container (max-width: 479px){[data-module="aircraft"] [data-sheets] .f-list .f-item>div:first-child{grid-column:1/-1} [data-module="aircraft"] [data-sheets] .f-list .f-item>.f-row{grid-column:1/3;grid-row:2} [data-module="aircraft"] [data-sheets] .f-list .f-item::after{grid-row:2}}
[data-module="aircraft"] .ac-origin{display:block}
/* « Nouvelle fiche » : la liste du champ prend sa place dans la carte et pousse « Créer la fiche » et « Annuler » au lieu de les couvrir (l'ergonome, 21 déc. 2026) */
[data-module="aircraft"] [data-newsheet] .ac-sug{position:static;margin:.25rem 0}
[data-module="aircraft"] [data-sheets] .f-badge[data-badge="example"]{margin-inline-start:.25rem}`;

/** Échappe un texte pour le HTML. */
const esc = globalThis.FrameEsc;
/** Nombre lu dans un champ (virgule décimale admise) ; null si vide ou illisible. */
const num = v => {
  const x = Number(String(v ?? '').trim().replace(/\s/g, '').replace(',', '.'));
  return String(v ?? '').trim() !== '' && Number.isFinite(x) ? x : null;
};
/** Copie d'une fiche sans ses clés de travail (« _… » : identifiants de ligne, marques d'origine). */
const plain = p => JSON.parse(JSON.stringify(p, (k, v) => k.startsWith('_') ? undefined : v));
/** Clé d'une ligne RPM (régime et altitude), comme celle de l'aperçu de la V2. */
const rpmKey = r => `${Math.round(Number(r.rpm) * 1000)}@${r.altFt ?? ''}`;
/** Table régime / débit en champs : écran d'ordinateur ; au téléphone, lue en table et saisie ligne par ligne dans une boîte. */
const rpmEditable = () => matchMedia('(min-width: 761px)').matches;

/** Propose au pilote un fichier créé ici (export). */
function download(name, text, type) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], {
    type
  }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

/** Crée la vue « Fiches » (voir l'interface en tête de ce fichier). */
/** SOG-0220, la règle de l'utilisateur (13 nov., 16 h 59 : « trois ou 4 chiffres avant la virgule, max 2 après si moins de 3 chiffres
 *  avant. au total, max 4 chiffres significatifs ») : une valeur CONVERTIE s'écrit avec quatre chiffres significatifs au plus, sans
 *  décimale dès que la partie entière a trois chiffres, deux décimales au plus sinon (12 407,616 → 12410 ; 847,36 → 847 ; 84,736 → 84.74 ;
 *  8,4736 → 8.47 ; 0,84736 → 0.85), sans écriture scientifique ; '' pour un nombre illisible. Pure. */
export function convShown(x) {
  if (typeof x !== 'number' || !Number.isFinite(x)) return '';
  const p4 = Number(x.toPrecision(4));
  return String(Math.abs(p4) >= 100 ? Math.round(p4) : Math.round(p4 * 100) / 100);
}

export function createSheetsView(host) {
  const ctx = host.ctx,
    tt = (row, v) => ctx.t(row, v),
    // état de la vue (celui de Fuel : S.A, S.sheets, S.coTypes, S.edit, S.pending, S.queue)
    st = {
      A: null,
      sheets: [],
      coTypes: [],
      edit: null,
      pending: null,
      queue: [],
      origins: {},
      originsId: '',
      q: '',
      loaded: false,
      seq: 0,
      stops: [],
      stopped: false,
      newOpen: false, // « Nouvelle fiche » : le champ ouvert en tête de la liste
      newText: '', // son texte (gardé quand la liste se redessine)
      newCode: '', // le code de type que « Créer la fiche » prendra ('' : éteint)
      newSeq: 0 // la dernière demande de la ligne du champ
    },
    body = () => st.stopped ? null : host.body(),
    /** Vrai si la vue est démontée : la suite d'une attente est abandonnée. */
    gone = () => st.stopped || host.gone();

  /** « Nouvelle fiche » : le champ d'aéronef commun ; une proposition donne son type, un texte gardé est jugé par newLine. */
  const NF = createAircraftField({
    ctx,
    body: () => body(),
    gone,
    key: 'newac',
    idPrefix: 'ac-newsug',
    value: () => st.newText,
    pick: h => {
      st.newText = String(h?.type || '').trim().toUpperCase();
      const i = body()?.querySelector('input[data-k="newac"]');
      if (i) i.value = st.newText;
      newLine();
    },
    clear: () => {
      st.newText = '';
      newLine();
    },
    typed: () => true, // le texte reste : sa ligne dit s'il sera pris
    quietNone: true // rien ne correspond : la ligne sous le champ le dit, la liste ne s'ouvre pas pour le répéter
  });
  st.stops.push(NF.stop);
  /** Le bloc « Nouvelle fiche » (HTML) : le champ, sa ligne, la liste, « Créer la fiche » (éteint tant que le code n'est pas pris). */
  const newBoxHtml = () => st.newOpen ? `<div class="f-card" data-newsheet style="position:relative">
      <label class="f-field">${esc(tt(TX.typeCode))}<input data-k="newac" value="${esc(st.newText)}" placeholder="${esc(tt(TX.typeExample))}" autocomplete="off" spellcheck="false" autocapitalize="characters" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="ac-newsug"><small class="f-muted" data-newline aria-live="polite"></small></label>
      <div class="ac-sug" id="ac-newsug" data-acsug role="listbox" aria-label="${esc(tt(NF.texts.listLabel))}" hidden></div>
      <div class="f-row"><button type="button" class="primary" data-do="newgo" disabled>${esc(tt(TX.createSheet))}</button><button type="button" data-do="newcancel">${esc(tt(TX.cancel))}</button></div>
    </div>` : '';
  /** La ligne sous le champ et l'état de « Créer la fiche » d'après le texte du champ : vide, éteint ; sans forme de code, refusé ; un
   *  type de la liste (ou d'une fiche), pris ; un code absent, pris avec sa phrase. La dernière demande seule est dessinée. */
  async function newLine() {
    const b = body(),
      input = b?.querySelector('input[data-k="newac"]');
    if (!input) return;
    st.newText = input.value;
    const code = input.value.trim().toUpperCase().replace(/\s+/g, ''),
      seq = ++st.newSeq;
    let line = '',
      ok = false;
    if (code && !TYPE_CODE.test(code)) line = tt(TX.notTypeCode);
    else if (code) {
      const rows = await NF.rows(code).catch(() => []);
      if (seq !== st.newSeq || gone()) return;
      ok = true;
      // la phrase ne se montre que si la liste n'a rien à proposer : tant qu'elle propose (« zzzw » → ZZZC), elle se tait (l'ergonome, 21 déc. 2026)
      if (!rows.length) line = tt(TX.typeAbsent, {
        code
      });
    }
    st.newCode = ok ? code : '';
    const l = b.querySelector('[data-newline]'),
      go = b.querySelector('[data-do="newgo"]');
    if (l) l.textContent = line;
    if (go) go.disabled = !ok;
  }

  /** Logique des fiches (lecture des formats, fusion, ChatGPT, .lnmperf) : celle d'aerodb (AeroDBSheets). */
  const SH = () => st.A?.lib || window.AeroDBSheets;

  /** Libellé traduit d'un champ de fiche (chemin) ; groupe compris si group. */
  function fieldLabel(path, group = false) {
    const f = SH().PROFILE_FIELDS.find(x => x[2] === path);
    if (!f) return PATH_TX[path] ? tt(PATH_TX[path]) : path;
    const tr = s => FIELD_TX[s] ? tt(FIELD_TX[s]) : s,
      label = f[1].split(' · ').map(tr).join(' · ');
    return group ? `${tr(f[0])} · ${label}` : label;
  }

  // ---------------------------------------------------------------- lecture
  /** Charge le texte du prompt de ChatGPT (celui de Fuel, une fois par page) : aerodb le lit dans window.PERF_PROMPT. */
  async function loadPrompt() {
    if (!window.PERF_PROMPT) await import(new URL('./perf_prompt.js?v=0', import.meta.url).href).catch(() => {});
  }
  /** Fiches du registre d'aerodb (les plus récentes d'abord) et types de la compagnie (flotte, référence) ; aucune sans aerodb. */
  async function readSheets() {
    const A = st.A,
      // les types de la compagnie sans fiche sont proposés « à compléter » (comme la V2) ; les deux lectures ensemble
      [list, co] = await Promise.all([A?.sheets ? A.sheets.list().catch(() => []) : [], A?.fleetTypes ? A.fleetTypes().catch(() => []) :
      []]);
    if (gone()) return;
    st.sheets = list;
    st.coTypes = co;
  }
  let loading = null;
  /** Lit le registre d'aerodb, règle la logique des fiches, lit les fiches et suit leurs changements ; une seule fois. */
  function load() {
    return loading ||= (async () => {
      await loadPrompt();
      st.A = ctx.aerodb?.aircraft ? await ctx.aerodb.aircraft().catch(() => null) : null;
      if (gone()) return;
      // logique des fiches d'aerodb : types, fiches et flotte réglés par aerodb ; ici la fiche active, la langue, les textes
      SH()?.configure?.({
        profiles: () => Object.fromEntries(st.sheets.map(p => [p.id, p])),
        active: () => st.edit || null,
        lang: () => ctx.lang(),
        t: row => ctx.t(row),
        tf: (row, vals) => ctx.t(row, vals)
      });
      await readSheets();
      if (gone()) return;
      st.loaded = true;
      // fiches changées ailleurs (synchronisation, autre onglet, Carburant) : relues, la liste redessinée si rien n'est ouvert
      st.stops.push(ctx.aerodb?.on?.('change', async e => {
        if (!e?.aircraft || gone()) return;
        st.A = await ctx.aerodb.aircraft().catch(() => st.A);
        await readSheets();
        if (gone()) return;
        host.changed?.();
        if (body() && !st.edit && !st.pending) keepScroll(body(), drawList);
      }));
      host.changed?.();
    })();
  }

  /** Enregistre une fiche par aerodb (champs changés tamponnés avec leur source, fichier aircraft/sheets/<id>.json et
   *  miroir V2 écrits par aerodb), puis relit la liste. */
  /** SOG-0385 : les champs qu'une réponse de ChatGPT DONNE (une valeur : ni null, ni vide), en chemins à plat comme ceux du registre
   *  (la table régime / débit comptée quand elle a une ligne) ; ni l'identité, ni les textes propres à la réponse, ni les champs « _ ». */
  const GPT_NOT_GIVEN = new Set(['id', 'name', 'icao', 'unit', 'notes', 'sources', 'estimated', 'estimatedFields', 'gptSources',
    'description',
    'source', 'updated_at', 'updatedAt'
  ]);

  function gptGiven(o, pre = '', out = []) {
    for (const [k, v] of Object.entries(o && typeof o === 'object' ? o : {})) {
      if (k.startsWith('_') || !pre && GPT_NOT_GIVEN.has(k)) continue;
      const path = pre + k;
      if (Array.isArray(v)) {
        if (v.length) out.push(path);
      } else if (v && typeof v === 'object') gptGiven(v, `${path}.`, out);
      else if (v !== null && v !== undefined && v !== '') out.push(path);
    }
    return out;
  }
  /** SOG-0385 : les lignes BRUTES de la table d'une réponse de ChatGPT (le JSON du bloc de code, ou le texte entier), cherchées sous une
   *  clé « rpmFuelCurve » (casse et séparateurs indifférents) à quatre niveaux au plus ; 200 au plus ; [] sans JSON lisible. Une lecture
   *  pour le dire, jamais pour remplir la fiche (c'est le lecteur d'aerodb qui la remplit). */
  function gptRawRows(txt) {
    const t = String(txt || '').slice(0, 200000),
      block = /```(?:json)?\s*([\s\S]*?)```/i.exec(t),
      src = block ? block[1] : t.slice(Math.max(0, t.indexOf('{')), t.lastIndexOf('}') + 1);
    let doc = null;
    try {
      doc = JSON.parse(src);
    } catch {
      return [];
    }
    const find = (o, d) => {
      if (!o || typeof o !== 'object' || d > 4) return null;
      if (Array.isArray(o)) {
        for (const x of o.slice(0, 50)) {
          const f = find(x, d + 1);
          if (f) return f;
        }
        return null;
      }
      for (const [k, v] of Object.entries(o)) {
        if (/^rpm[\s_-]*fuel[\s_-]*curve$/i.test(k) && Array.isArray(v)) return v;
        const f = v && typeof v === 'object' ? find(v, d + 1) : null;
        if (f) return f;
      }
      return null;
    };
    return (find(doc, 0) || []).slice(0, 200);
  }
  /** SOG-0385 : ce que l'aperçu dit de la table régime / débit d'une réponse de ChatGPT — aucune ligne lue, et chaque ligne que la
   *  réponse portait mais que la lecture a refusée (régime, ou débit — moyen, ou bas et haut —, illisible : la règle du lecteur), avec son
   *  régime tel qu'écrit (borné). */
  function gptTableNotes(incoming, txt) {
    const read = Array.isArray(incoming?.rpmFuelCurve) ? incoming.rpmFuelCurve.length : 0,
      raw = gptRawRows(txt),
      num = v => {
        const n = typeof v === 'number' ? v : parseFloat(String(v ?? '').replace(',', '.'));
        return Number.isFinite(n) ? n : null;
      },
      out = [];
    raw.forEach((r, i) => {
      const o = r && typeof r === 'object' && !Array.isArray(r) ? r : {},
        rpm = num(o.rpm),
        ff = num(o.fuelFlowPerHour) ?? (num(o.fuelFlowMin) !== null && num(o.fuelFlowMax) !== null ? 1 : null);
      if (rpm === null || rpm <= 0 || ff === null) out.push(tt(TX.gptRowRefused, {
        i: i + 1,
        v: String(o.rpm ?? '—').replace(/[\u0000-\u001f\u007f]|\p{Cf}/gu, '').slice(0, 20)
      }));
    });
    if (!read) out.unshift(tt(TX.gptNoTable));
    return out;
  }
  /** Écrit la fiche par le registre (stamp : chaque champ changé reçoit sa source) ; `given` (SOG-0385) : les champs qu'un import a DONNÉS,
   *  tamponnés de sa source même quand la valeur ne change pas (la source d'un champ est celle du dernier import qui l'a écrit) — par les
   *  _fields de la fiche suivante, que le registre garde (registry.js stamp). */
  async function storeSheet(p, source = 'edit', given = []) {
    const at = new Date().toISOString(),
      next = plain(p);
    if (given.length) next._fields = Object.fromEntries(given.map(k => [k, {
      at,
      source
    }]));
    await st.A.sheets.put(next, {
      source
    });
    if (gone()) return;
    await readSheets();
    if (gone()) return;
    host.changed?.();
    ctx.notify(tt(TX.saved), 'ok');
  }

  // ---------------------------------------------------------------- liste
  /** Types de la compagnie sans fiche (flotte, référence) : ceux que la liste propose « à compléter ». */
  function todoTypes() {
    const A = st.A || {},
      canon = c => String(A.canonical?.(c) || c || '').toUpperCase(),
      covered = new Set(st.sheets.flatMap(x => [x.icao, x.type, x.id].filter(Boolean).map(canon)));
    return (st.coTypes || []).filter(t => !covered.has(canon(t.type)));
  }
  /** Liste rangée comme la V2 : par catégorie (hélicoptères, turbopropulseurs, réacteurs, pistons, autres ; aerodb classify),
   *  les fiches, puis les types de la compagnie qui n'en ont pas (« à compléter ») ; par nom ; filtrée par la recherche. */
  function sheetGroups() {
    const A = st.A || {},
      catOf = c => A.classify?.(c)?.category || 'other',
      q = st.q.trim().toUpperCase(),
      hit = (...v) => !q || v.some(x => String(x ?? '').toUpperCase().includes(q)),
      rows = [...st.sheets.filter(s => hit(s.id, s.name, s.icao, s.type, s.registration, s.callsign)).map(sheet => ({
        sheet,
        cat: catOf(sheet.icao || sheet.type || sheet.id),
        name: String(sheet.name || sheet.id)
      })), ...todoTypes().filter(t => hit(t.type, A.label?.(t.type), ...(t.registrations || []))).map(todo => ({
        todo,
        cat: catOf(todo.type),
        name: String(A.label?.(todo.type) || todo.type)
      }))];
    return ['helico', 'turboprop', 'jet', 'piston', 'other'].map(cat => ({
      cat,
      rows: rows.filter(r => r.cat === cat).sort((a, b) => (!!a.todo - !!b.todo) || a.name.localeCompare(b.name, undefined, {
        numeric: true
      }))
    })).filter(g => g.rows.length);
  }
  /** Les rangées de la liste (groupes, fiches, types à compléter). */
  function rowsHtml() {
    const F = SH(),
      lang = ctx.lang(),
      groups = sheetGroups();
    if (!groups.length) return `<p class="f-card f-muted">${esc(tt(st.q.trim() ? TX.noHit : TX.noSheet))}</p>`;
    return groups.map(g => `<h3 class="ac-cat">${esc(tt(TX.sheetCats[g.cat]))}</h3>${g.rows.map(r => {
      // SOG-0190 : le nom est le bouton (toute la ligne aussi), aucun bouton seul à droite ; « Créer la fiche » dit en clair sous le nom
      if (r.todo) return `<div class="f-item" data-type="${esc(r.todo.type)}"><div><button type="button" class="ac-sheetname" data-do="newfor" title="${esc(tt(TX.createSheet))}">${esc(st.A.label?.(r.todo.type) || r.todo.type)}</button>
        <div class="f-muted">${esc(tt(TX.coType, { n: r.todo.registrations.length }))} · ${esc(tt(TX.createSheet))}</div></div></div>`;
      // une fiche d'exemple livrée (frame/aerodb/demo_sheets.json, lecture seule) : son badge, et « Modifier » en fait une copie à soi
      // (aerodb sheets.copyExample) ; l'ergonome, 21 déc. 2026
      if (r.sheet?.example === true) return `<div class="f-item" data-id="${esc(r.sheet.id)}" data-example><div><button type="button" class="ac-sheetname" data-do="copyex" title="${esc(tt(TX.edit))}">${esc(r.sheet.name || r.sheet.id)}</button> <span class="f-badge" data-badge="example">${esc(tt(TX.exampleBadge))}</span> <span class="f-muted">${esc(r.sheet.icao || '')}</span>
        <div class="f-muted">${esc(tt(TX.exampleHint))}</div></div></div>`;
      const p = F.normalize(structuredClone(r.sheet)),
        miss = F.sheetMissingFamilies(F.sheetMissingPaths(p)).map(f => tt(TX.missingFamily[f])),
        when = F.profileWhen(p);
      return `<div class="f-item" data-id="${esc(p.id)}"><div><button type="button" class="ac-sheetname" data-do="edit" title="${esc(tt(TX.edit))}">${esc(p.name || p.id)}</button> <span class="f-muted">${esc(p.icao || '')} · ${esc(p.unit)}</span>
        <div class="f-muted">${esc(F.profileSourceText(p))} · ${esc(miss.length ? tt(TX.missing, { list: miss.join(', ') }) : tt(TX.complete))}${when ? ` · ${esc(tt(TX.updated, { d: new Date(when).toLocaleDateString(lang) }))}` : ''}</div></div></div>`;
    }).join('')}`).join('');
  }
  /** Dessine la liste des fiches et les gestes d'import. */
  function drawList() {
    const b = body();
    if (!b) return;
    if (!st.loaded) return void(b.innerHTML = `<p class="f-muted">${esc(tt(TX.loading))}</p>`); // fiches pas encore là
    st.edit = null;
    st.pending = null;
    st.queue = [];
    if (!SH()) return void(b.innerHTML = `<p class="f-muted">${esc(tt(TX.noAero))}</p>`);
    b.innerHTML = `<div data-sheets-list><p class="f-muted">${esc(tt(TX.sheetsIntro))}</p>
    <div class="f-row" style="margin-bottom:var(--sog-gap)">
      <button type="button" class="primary" data-do="import">${esc(tt(TX.import))}</button>
      <button type="button" data-do="paste">${esc(tt(TX.paste))}</button>
      <button type="button" data-do="new">${esc(tt(TX.newSheet))}</button>
      <input type="file" data-file accept=".csv,.json,.lnmperf,.txt,.xml" multiple hidden>
    </div>${newBoxHtml()}
    <div class="f-card ac-hide" data-pastebox><label class="f-field">${esc(tt(TX.pasteAsk))}<textarea data-k="pastetext" rows="6"></textarea></label>
      <button type="button" class="primary" data-do="pasteread">${esc(tt(TX.read))}</button></div>
    <label class="f-field"><span class="f-sr">${esc(tt(TX.search))}</span><input type="search" data-k="q" value="${esc(st.q)}" placeholder="${esc(tt(TX.search))}" autocomplete="off"></label>
    <div class="f-list" data-list>${rowsHtml()}</div></div>`;
  }

  // ---------------------------------------------------------------- gestes
  /** Gestes de l'écran Fiches (liste, éditeur, aperçu des changements). */
  async function onClick(e) {
    if (NF.onClick(e)) return; // une proposition du champ de « Nouvelle fiche »
    const mk = e.target.closest?.('[data-origin]');
    if (mk && body()?.contains(
        mk)) { // la marque de provenance d'un champ (SOG-0057) : sa source dite d'une tape, le champ n'est pas pris
      e.preventDefault();
      return ctx.notify(mk.getAttribute('title') || '', 'info');
    }
    // un appui ailleurs sur la ligne d'une fiche fait le geste de son nom (SOG-0190 : toute la ligne ouvre la fiche)
    const b = e.target.closest('[data-do]') || e.target.closest('[data-sheets] .f-item:is([data-id],[data-type])')?.querySelector(
      '.ac-sheetname[data-do]');
    if (!b || !body() || !st.loaded) return;
    const F = SH(),
      id = b.closest('[data-id]')?.dataset.id,
      p = st.edit;
    switch (b.dataset.do) {
      case 'import':
        return body().querySelector('[data-file]').click();
      case 'paste': {
        const box = body().querySelector('[data-pastebox]');
        box.classList.toggle('ac-hide');
        if (!box.classList.contains('ac-hide')) box.querySelector('textarea').focus();
        return;
      }
      case 'pasteread': {
        const txt = body().querySelector('[data-k="pastetext"]').value;
        if (txt.trim()) await importText(txt, tt(TX.pasted));
        return;
      }
      case 'new': { // « Nouvelle fiche » : le champ d'aéronef commun en tête de la liste (un second appui le referme)
        st.newOpen = !st.newOpen;
        st.newText = '';
        st.newCode = '';
        drawList();
        const i = body()?.querySelector('input[data-k="newac"]');
        if (i) {
          i.focus();
          newLine();
        }
        return;
      }
      case 'newcancel':
        st.newOpen = false;
        return drawList();
      case 'newgo': { // le code pris par la ligne du champ (jamais un texte sans forme de code)
        const code = st.newCode;
        if (!code) return;
        st.newOpen = false;
        st.newText = '';
        st.newCode = '';
        return newFor(code);
      }
      case 'newfor': { // « Créer la fiche » d'un type de la compagnie : son code, sans le demander
        const code = (b.closest('[data-type]')?.dataset.type || '').trim().toUpperCase().replace(/[^A-Z0-9]/g, '');
        return newFor(code);
      }
      case 'edit':
        return editor(id);
      case 'copyex': { // « Modifier » sur un exemple : sa copie devient une fiche du poste, puis s'ouvre ; l'exemple s'efface devant elle
        const made = await st.A?.sheets?.copyExample?.(id).catch(e => (ctx.notify(tt(TX.exampleCopyFail, {
          e: e?.code || e?.message || e
        }), 'warn'), null));
        if (!made?.id || gone()) return;
        await readSheets();
        ctx.notify(tt(TX.exampleCopied, {
          id: made.id
        }), 'ok');
        return editor(made.id);
      }
      case 'back':
        drawList();
        return host.back?.();
      case 'rpmadd': // « + Ligne » d'un groupe : la ligne neuve dans ce groupe, son altitude posée (data-alt ; vide : sans altitude)
      case 'rpmaddalt': { // « + Altitude » : une ligne sans altitude, l'altitude à saisir (l'ergonome, 23 déc. 2026)
        const d = readEditor(p, true),
          h = b.dataset.do === 'rpmadd' ? num(b.dataset.alt) : null;
        d.rpmFuelCurve.push({
          rpm: null,
          altFt: h,
          fuelFlowPerHour: null
        });
        const nd = F.normalize(d),
          k = nd.rpmFuelCurve.length - 1;
        // la ligne de « + Altitude » reste sous le dernier groupe, là où est le bouton, tant que son altitude n'est pas saisie et le
        // champ quitté (rpmLeave) : rien ne saute pendant la frappe (l'ergonome, 23 déc. 2026)
        if (b.dataset.do === 'rpmaddalt') st.rpmFresh = nd.rpmFuelCurve[k]._rowId;
        await editor(p.id, nd);
        if (rpmEditable()) return void body()?.querySelector(`[data-rpm="${k}"][data-rk="${h === null ? 'altFt' : 'rpm'}"]`)?.focus();
        // au téléphone, la ligne neuve s'ouvre dans sa boîte ; le focus revient ensuite au même geste
        if (!rpmEditable() && st.edit?.id === p.id) rpmOpen(st.edit, st.edit.rpmFuelCurve.findIndex(r => r.rpm === null && num(r
            .altFt) === h),
          b.dataset.do === 'rpmadd' ? `[data-do="rpmadd"][data-alt="${b.dataset.alt}"]` : '[data-do="rpmaddalt"]');
        return;
      }
      case 'rpmrow': // au téléphone : une ligne lue s'ouvre dans sa boîte
        return rpmOpen(p, +b.dataset.i, null);
      case 'rpmdel': {
        const d = readEditor(p, true);
        d.rpmFuelCurve.splice(+b.dataset.i, 1);
        return editor(p.id, d);
      }
      case 'measure': // « Proposer depuis les mesures » (SOG-0052) : les journaux choisis sur cet appareil, jamais publiés
        return body().querySelector('[data-measfile]')?.click();
      case 'outopen': // le dossier Output du poste (SOG-0052 étape 2) : la liste de ses journaux
        st.output.open = !st.output.open;
        return editor(p.id, readEditor(p, true));
      case 'outread': { // les journaux cochés, lus par le lanceur ; le même calcul que les fichiers choisis
        const names = [...body().querySelectorAll('[data-outfile]:checked')].map(i => st.output?.files?.[+i.dataset.outfile]?.name)
          .filter(Boolean)
          .slice(0, 20);
        if (!names.length) return;
        return measureTexts(names.map(name => ({
          name,
          text: async () => {
            const r = await outputJob({
              action: 'read',
              name
            });
            if (!r?.ok || typeof r._text !== 'string') throw Error(String(r?.message || r?.reason || 'unreadable').slice(0,
              200));
            return r._text;
          }
        })));
      }
      case 'measadd': { // les points cochés vont dans le brouillon ; rien n'est écrit avant « Enregistrer » puis « Appliquer »
        const d = readEditor(p, true),
          ticked = [...body().querySelectorAll('[data-meas]:checked')].map(i => st.measured?.points?.[+i.dataset.meas]).filter(Boolean),
          phases = [...body().querySelectorAll('[data-measph]:checked')].map(i => i.dataset.measph);
        if (!ticked.length && !phases.length) return;
        // la montée ou la descente mesurée : son régime, son débit (unité de la fiche), son vario et ses vitesses dans la phase
        for (const k of phases) {
          const q = (st.measured?.phases || []).find(x => x.phase === (k === 'climb' ? 'CLIMB' : 'DESCENT'));
          if (!q) continue;
          const v = FU.fromKg(q.flowKgH, storeUnit(d), densityOf(d));
          d[k] = {
            ...(d[k] || {}),
            ...(q.rpm ? {
              rpmNominal: q.rpm
            } : {}),
            ...(v !== null ? {
              fuelFlowPerHour: Math.round(v * 10) / 10
            } : {}),
            ...(q.rateFpm ? {
              rateFpm: q.rateFpm
            } : {}),
            ...(q.iasKt ? {
              iasKt: q.iasKt
            } : {}),
            ...(q.tasKt ? {
              tasKt: q.tasKt
            } : {})
          };
        }
        for (const q of ticked) {
          const v = FU.fromKg(q.flowKgH, storeUnit(d), densityOf(d)),
            row = {
              rpm: q.rpm,
              altFt: q.altFt,
              fuelFlowPerHour: v === null ? null : Math.round(v * 10) / 10
            },
            i = d.rpmFuelCurve.findIndex(r => +r.rpm === q.rpm && r.altFt !== null && r.altFt !== '' && +r.altFt === q.altFt);
          if (i >= 0) d.rpmFuelCurve[i] = {
            ...d.rpmFuelCurve[i],
            ...row
          };
          else d.rpmFuelCurve.push(row);
        }
        d.rpmFuelCurve.sort((a, b) => (+a.altFt || 0) - (+b.altFt || 0) || (+a.rpm || 0) - (+b.rpm || 0));
        keepRaw(p.id, ticked.flatMap(q => q.records || [])); // SOG-0075 : les fenêtres brutes acceptées, gardées sur l'appareil
        st.measured = null;
        return editor(p.id, SH().normalize(d));
      }
      case 'save': {
        const out = readEditor(p),
          // un champ borné (6e élément de PROFILE_FIELDS : { min, max }, la densité) hors de sa plage : dit, rien n'est enregistré
          bad = F.PROFILE_FIELDS.find(f => f[5] && Number.isFinite(F.pathGet(out, f[2])) && (F.pathGet(out, f[2]) < f[5].min || F.pathGet(
            out,
            f[2]) > f[5].max));
        if (bad) return ctx.notify(tt(TX.outOfRange, {
          f: fieldLabel(bad[2]),
          v: F.pathGet(out, bad[2]),
          min: bad[5].min,
          max: bad[5].max
        }), 'err');
        // une ligne à la plage incohérente reste hors de la fiche, les autres entrent ; l'aperçu le dit (K2819). Jamais de perte muette
        // (l'ergonome, 23 déc. 2026, K2852, K2853) : une ligne en attente — la table de l'ordinateur, ou une boîte fermée au téléphone —
        // pose la question du cadre ; « Corriger la ligne » y mène, « Enregistrer sans elle » enregistre le reste, la saisie gardée
        const held = rpmHoldOut(out),
          pend = st.rpmHeld?.id === p.id ? [...st.rpmHeld.m] : [];
        if ((held.length || pend.length) && await ctx.ask(tt(TX.rpmPendingAsk), {
            ok: tt(TX.rpmFixRow),
            cancel: tt(TX.rpmSaveWithout)
          })) {
          if (gone() || st.edit?.id !== p.id) return;
          if (pend.length) return rpmOpen(st.edit, st.edit.rpmFuelCurve.findIndex(r => r._rowId === pend[0][0]), null);
          return void body()?.querySelector('input[data-rpm][aria-invalid="true"]')?.focus();
        }
        if (gone() || st.edit?.id !== p.id) return;
        st.rpmHeldRows = held.length ? {
          id: p.id,
          rows: held
        } : null;
        const where = r => `${r.rpm ?? '—'}${num(r.altFt) === null ? '' : ` @ ${num(r.altFt)} ft`}`;
        return review(st.sheets.find(x => x.id === p.id), out, {
          notes: [...held.map(h => h.row), ...pend.map(([, e]) => e.vals)].map(r => tt(TX.rpmHeldOut, {
            r: where(r)
          }))
        });
      }
      case 'apd': {
        const a = F.apdFor(p);
        if (!a) return ctx.notify(tt(TX.noApd), 'warn');
        const out = structuredClone(p),
          filled = new Set();
        for (const [path, x] of Object.entries(a.fields || {})) {
          const was = F.pathGet(p, path);
          if (was === null || was === undefined || was === '') filled.add(path);
          F.pathSet(out, path, x.v);
        }
        // une valeur déjà renseignée n'est remplacée que cochée par l'utilisateur
        return review(p, out, {
          checked: path => filled.has(path),
          src: 'EUROCONTROL',
          source: 'eurocontrol'
        });
      }
      case 'unitgo': { // SOG-0074 : l'unité de la ligne collante mène à son choix (« Carburant lu et saisi en »)
        const sel = body()?.querySelector('[data-vunitbox] select[data-k="vunit"]');
        sel?.scrollIntoView({
          block: 'center'
        });
        return sel?.focus();
      }
      case 'fillopen': { // SOG-0073 : rien n'est montré tant qu'on n'a pas choisi ; la recherche des appareils (celle du pas Vol)
        st.fillOpen = !st.fillOpen;
        await editor(p.id, readEditor(p, true));
        if (st.fillOpen) {
          body()?.querySelector('[data-k="fillq"]')?.focus();
          fillResults('');
        }
        return;
      }
      case 'fill': {
        st.fillOpen = false;
        const other = st.sheets.find(x => x.id === b.dataset.id && x.id !== p.id);
        if (!other) return;
        return review(p, F.fillProfileGaps(structuredClone(p), F.normalize(structuredClone(other))), {
          src: other.name || other.id,
          source: 'edit'
        });
      }
      case 'gpt':
      case 'gptmiss': {
        const txt = b.dataset.do === 'gpt' ? F.gptPrompt({
          id: p.id,
          p
        }) : F.gptMissingPrompt([{
          p,
          paths: F.sheetMissingPaths(p)
        }]);
        const box = body().querySelector('[data-k="gptprompt"]');
        box.value = txt;
        box.closest('label').classList.remove('ac-hide');
        // presse-papiers, sinon copie à l'ancienne, sinon la demande reste sélectionnée dans sa zone : « copiez-la » ; puis ChatGPT
        // ouvert dans un nouvel onglet, dans le même geste (SOG-0014, comme la V2 et l'ordre de mission) : la demande passe dans
        // l'adresse quand elle est assez courte, sinon elle est collée par le pilote. Copie d'abord : un onglet ouvert avant
        // retirerait le focus à la page, et le presse-papiers le refuse alors
        const how = await copyText(txt, {
          box
        });
        window.open(txt.length < 7000 ? `https://chatgpt.com/?q=${encodeURIComponent(txt)}` : 'https://chatgpt.com/', '_blank',
          'noopener');
        ctx.notify(tt(how === 'shown' ? TX.copyManual : TX.copied), how === 'shown' ? 'warn' : 'ok');
        return;
      }
      case 'gptread': {
        const txt = body().querySelector('[data-k="gptreply"]').value;
        if (!txt.trim()) return;
        try {
          const r = F.parseGptReply(txt, F.normalize(structuredClone(p)).icao),
            incoming = r.profile?.sheets ? r.profile.sheets.find(x => x.id === p.id) || r.profile.sheets[0] : r.profile;
          for (const w of r.warnings || []) ctx.notify(w, 'warn');
          return review(p, mergeInto(p, F.normalize(structuredClone(incoming))), {
            src: 'ChatGPT',
            source: 'chatgpt',
            given: gptGiven(incoming), // SOG-0385 : chaque valeur donnée se dit « ChatGPT », même égale à celle d'avant
            notes: gptTableNotes(incoming, txt) // et la table : aucune ligne lue, et chaque ligne refusée, dites dans l'aperçu
          });
        } catch (err) {
          return ctx.notify(String(err.message || err), 'err');
        }
      }
      case 'lnm':
        try {
          return download(`${p.id}.lnmperf`, F.toLnmperf(F.normalize(structuredClone(p))), 'application/xml');
        } catch (err) {
          return ctx.notify(String(err.message || err), 'err');
        }
      case 'json':
        return download(`${p.id}.json`, JSON.stringify(plain(p), null, 1), 'application/json');
      case 'del':
        if (!(await ctx.ask(tt(TX.removeAsk, {
            n: p.name || p.id
          })))) return;
        if (gone()) return;
        await st.A.sheets.remove(p.id);
        await readSheets();
        if (gone()) return;
        host.changed?.();
        return drawList();
      case 'apply':
        return applyReview();
      case 'skipsheet': // import de plusieurs fiches : celle-ci laissée telle quelle, la suivante
        st.pending = null;
        st.batch.skipped++;
        return proposeIncoming(st.queue || [], st.batch);
      case 'cancel': // la file d'un import est abandonnée avec l'aperçu (elle ne reprend jamais au prochain « Appliquer »)
        st.pending = null;
        st.rpmHeldRows = null;
        st.rpmHeld = null; // « Annuler » laisse tout le brouillon, les saisies en attente avec
        st.queue = null;
        st.batch = null;
        return st.edit ? editor(st.edit.id) : drawList();
    }
  }
  /** Saisie : la recherche de la liste (les rangées seules sont redessinées, la frappe reste en place). */
  function onInput(e) {
    if (e.target.dataset?.k === 'newac') return NF.onInput(e), newLine();
    if (e.target.dataset?.k === 'fillq') return fillResults(e.target.value);
    // un débit de la table de l'ordinateur : sa ligne relue contre la règle de la plage à chaque frappe (K2819)
    if (e.target.matches?.('input[data-rpm][data-fu]') && body()?.contains(e.target)) return rpmMark(body(), e.target.dataset.rpm);
    if (e.target.dataset?.k !== 'q' || !body()) return;
    st.q = e.target.value;
    const list = body().querySelector('[data-list]');
    if (list) list.innerHTML = rowsHtml();
  }
  /** « Compléter depuis une autre fiche… » (SOG-0073) : les fiches que la recherche des appareils d'aerodb trouve (celle du pas Vol de
   *  Carburant : fiches, flotte, référence ; une ligne par fiche, la fiche ouverte exceptée), sept au plus ; une tape lance la complétion
   *  (la revue habituelle). La dernière demande seule est dessinée. */
  async function fillResults(text) {
    const box = body()?.querySelector('[data-fillres]');
    if (!box || !st.edit) return;
    const seq = st.fillSeq = (st.fillSeq || 0) + 1,
      hits = st.A?.search ? await st.A.search(text, 30).catch(() => []) : [];
    if (seq !== st.fillSeq || gone()) return;
    const ids = [...new Set(hits.map(h => h.sheetId).filter(id => id && id !== st.edit.id))].slice(0, 7),
      rows = ids.map(id => st.sheets.find(x => x.id === id)).filter(Boolean);
    box.innerHTML = rows.length ? rows.map(x => `<button type="button" class="f-item" data-do="fill" data-id="${esc(x.id)}"><span><b>${esc(x.name || x.id)}</b> <span class="f-muted">${esc([x.icao, x.unit].filter(Boolean).join(' · '))}</span></span></button>`).join('') :
      `<p class="f-muted">${esc(tt(TX.fillNone))}</p>`;
  }
  /** Changement : le fichier choisi par « Importer ». */
  function onChange(e) {
    if (e.target.matches?.('[data-file]')) importFiles([...e.target.files]);
    if (e.target.matches?.('[data-measfile]') && st.edit) measureFiles([...e.target.files]);
    // l'unité de lecture et de saisie (SOG-0032) : ce qui est saisi est lu dans l'ancienne, puis l'éditeur redessiné dans la nouvelle
    if (e.target.dataset?.k === 'vunit' && st.edit) {
      const d = readEditor(st.edit, true);
      st.viewUnit = e.target.value;
      return editor(st.edit.id, d);
    }
  }

  // ---------------------------------------------------------------- mesures (SOG-0052)
  /** Lit les journaux Fuel Phase Monitor choisis, garde les fenêtres du type de la fiche ouverte, calcule les points de palier
   *  (PH.levelCurves) et leur écart à la courbe de même altitude de la fiche (PH.compare), puis redessine l'éditeur avec la liste à
   *  cocher. Un fichier illisible est dit, les autres restent ; aucun fichier n'est gardé ni envoyé. */
  async function measureFiles(files) {
    return measureTexts(files.slice(0, 20).map(f => ({
      name: f.name,
      text: () => J.journalText(f)
    })));
  }
  /** Le calcul commun aux journaux choisis et à ceux du dossier Output : chaque { name, text() } lu, ses fenêtres du type de la fiche
   *  gardées, puis les points comparés à la fiche et l'éditeur redessiné avec la liste à cocher (voir measureFiles). */
  async function measureTexts(list) {
    const p = st.edit,
      d = readEditor(p, true),
      code = String(d.icao || d.id || '').toUpperCase(),
      rows = [];
    for (const f of list) {
      try {
        rows.push(...PH.parseWindows(await f.text()).rows.filter(r => String(r.aircraft_icao || '').toUpperCase() === code));
      } catch (err) {
        ctx.notify(tt(TX.measBad, {
          f: f.name,
          e: err.message
        }), 'warn');
      }
    }
    if (gone() || st.edit?.id !== p.id) return;
    const points = PH.compare(PH.levelCurves(rows), d, {
      toKg: (v, s) => FU.toKg(v, storeUnit(s), densityOf(s))
    });
    // la montée et la descente mesurées (SOG-0052 suite, SOG-0061) : régime, débit, vario, vitesses, manette
    const phases = ['CLIMB', 'DESCENT'].map(ph => PH.phaseSummary(rows, ph)).filter(Boolean);
    st.measured = {
      id: p.id,
      points,
      phases
    };
    if (!points.length && !phases.length) ctx.notify(tt(TX.measNone, {
      icao: code
    }), 'warn');
    return editor(p.id, d);
  }
  // ---------------------------------------------------------------- le dossier Output du poste (SOG-0052 étape 2)
  /** Un appel du travail stats/output du lanceur (modules/stats/journals.js, partagé avec le compte rendu). */
  const outputJob = args => J.outputJob(ctx.launcher, args);
  /** L'état du dossier Output (une fois par éditeur ouvert) : { exists, label, files } bornés (le chemin n'est jamais rendu entier :
   *  label, les deux derniers noms) ; null sans lanceur ou sans travail stats/output (le bouton n'est pas montré). Redessine l'éditeur. */
  async function outputStatus(id) {
    const r = await outputJob({
      action: 'status'
    });
    if (gone() || st.edit?.id !== id) return;
    if (!r) return; // sans lanceur ou sans travail : rien à montrer, pas de nouveau dessin
    st.output = r.ok ? {
      id,
      exists: r.exists === true,
      label: String(r.label || '').slice(0, 120),
      files: J.outputFiles(r),
      open: st.output?.id === id ? st.output.open : false
    } : {
      id,
      none: true
    };
    return editor(id, readEditor(st.edit, true));
  }
  /** « Depuis le dossier Output » : le bouton (seulement quand le lanceur a le travail et le dossier existe), la liste des journaux à
   *  cocher (nom, taille, date) et « Lire les journaux cochés » ; sans dossier réglé, « Régler le dossier Output » et son champ. */
  function outputHtml(p) {
    const o = st.output?.id === p.id ? st.output : null;
    if (!o || o.none) return '';
    if (!o.exists)
      return ` <a class="f-btn" href="${XP_DATA_HREF}" data-outset>${esc(tt(TX.measOutputSet))}</a>`; // SOG-0521 (1) : UN seul réglage, le dossier d'X-Plane, dans Données (le champ y vient dans la vue, avec le focus)
    const kb = n => n === null ? '' : n >= 1048576 ? `${Math.round(n / 104857.6) / 10} Mo` : `${Math.max(1, Math.round(n / 1024))} ko`,
      day = t => t === null ? '' : new Date(t * (t < 1e12 ? 1000 : 1)).toLocaleString(ctx.lang?.() || undefined, {
        day: '2-digit',
        month: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
      });
    return ` <button type="button" data-do="outopen" aria-expanded="${o.open}">${esc(tt(TX.measOutput))}</button>${o.open ? `<div class="f-list" data-outlist><p class="f-muted">${esc(o.label)}</p>${o.files.length ? o.files.map((f, i) => `<label class="f-check"><input type="checkbox" data-outfile="${i}"> ${esc(f.name)} <small class="f-muted">${esc([kb(f.size), day(f.mtime)].filter(Boolean).join(' · '))}</small></label>`).join('') + `<button type="button" data-do="outread">${esc(tt(TX.measOutputRead))}</button>` : `<p class="f-muted">${esc(tt(TX.measOutputEmpty, { l: o.label }))}</p>`}</div>` : ''}`;
  }
  /** Les fenêtres brutes des points acceptés (SOG-0075 : « conserver les données brutes » pour changer de modèle plus tard) : sur
   *  l'appareil seulement (cache/aircraft/raw/<fiche>.json, politique cache : jamais synchronisé, jamais publié, jamais dans git), les
   *  champs utiles d'une fenêtre, 5 000 au plus par fiche (les plus anciennes retirées) ; la fiche reste la source des abaques. */
  async function keepRaw(id, rows) {
    if (!rows.length || !/^[\w.-]{1,80}$/.test(String(id))) return;
    const path = `cache/aircraft/raw/${id}.json`,
      keys = ['flight_id', 'start_utc', 'phase', 'duration_sec', 'mean_pressure_altitude_ft', 'mean_engine_rpm', 'mean_fuel_flow_kg_h',
        'mean_tas_kt', 'mean_ias_kt', 'mean_vertical_speed_fpm', 'mean_throttle_pct', 'registration', 'aircraft_icao'
      ],
      slim = rows.map(r => Object.fromEntries(keys.filter(k => r[k] !== undefined && r[k] !== '').map(k => [k, String(r[k]).slice(0,
        40)]))),
      old = await Promise.resolve(ctx.data.get(path)).catch(() => null),
      seen = new Set((old?.windows || []).map(w => `${w.flight_id}|${w.start_utc}`)),
      windows = [...(Array.isArray(old?.windows) ? old.windows : []), ...slim.filter(w => !seen.has(`${w.flight_id}|${w.start_utc}`))].slice(-5000);
    await Promise.resolve(ctx.data.put(path, {
      schema: 1,
      sheet: id,
      windows,
      updated_at: new Date().toISOString()
    })).catch(() => {});
  }
  /** La liste des points mesurés à cocher (dans la carte de la table RPM) : altitude, régime, débit mesuré dans l'unité de lecture,
   *  la fiche et l'écart, ou « ligne nouvelle » ; secondes et vols. Rien quand aucun point n'est là. */
  function measuredHtml(p) {
    const m = st.measured?.id === p.id ? st.measured.points : [],
      ph = st.measured?.id === p.id ? st.measured.phases || [] : [];
    if (!m.length && !ph.length) return '';
    const vu = viewUnit(p),
      shown = kg => {
        const x = FU.fromKg(kg, vu, densityOf(p));
        return x === null ? '—' : String(Math.round(x * 10) / 10);
      };
    return `<div class="f-list" data-measlist>${m.map((q, i) => `<label class="f-check${q.extrapolated ? ' f-muted' : ''}" data-measrow="${q.altFt}|${q.rpm}"${q.extrapolated ? ' data-extrapolated' : ''}><input type="checkbox" data-meas="${i}"> ${esc(`${q.altFt} ft · ${q.rpm} rpm · ${shown(q.flowKgH)} ${FLOW[vu]} · `)}${q.extrapolated ? `${esc(tt(TX.measExtrap))} · ` : ''}${esc(q.sheetKgH === null ? tt(TX.measNew) : tt(TX.measDelta, { v: shown(q.sheetKgH), d: q.deltaPct }))} <small class="f-muted">${esc(tt(TX.measSupport, { s: q.seconds, n: q.flights }))}</small></label>`).join('')}${ph.map(q => {
      const k = q.phase === 'CLIMB' ? 'climb' : 'descent',
        cur = p[k] || {},
        was = [cur.rpmNominal ? `${cur.rpmNominal} rpm` : '', cur.fuelFlowPerHour ? `${fuelShown(p, cur.fuelFlowPerHour)} ${FLOW[vu]}` : ''].filter(Boolean).join(' · ');
      return `<label class="f-check" data-measphase="${k}"><input type="checkbox" data-measph="${k}"> ${esc([tt(k === 'climb' ? TX.measClimb : TX.measDescent), q.rpm ? `${q.rpm} rpm` : '', `${shown(q.flowKgH)} ${FLOW[vu]}`, q.rateFpm ? `${q.rateFpm} ft/min` : '', q.iasKt ? `IAS ${q.iasKt} kt` : '', q.throttlePct !== null ? tt(TX.measThrottle, { p: q.throttlePct }) : ''].filter(Boolean).join(' · '))}${was ? ` <span class="f-muted">${esc(tt(TX.measSheetWas, { v: was }))}</span>` : ''} <small class="f-muted">${esc(tt(TX.measSupport, { s: q.seconds, n: q.flights }))}</small></label>`;
    }).join('')}</div><button type="button" data-do="measadd">${esc(tt(TX.measAdd))}</button>`;
  }

  // ---------------------------------------------------------------- imports
  /** Identifiant libre dans la base (suffixe -2, -3… si pris). */
  function uniqueId(id) {
    let out = id,
      k = 2;
    while (st.sheets.some(x => x.id === out)) out = `${id}-${k++}`;
    return out;
  }
  /** Fiche entrante ramenée à la fiche existante p : même identifiant et nom, carburant dans l'unité de p, champs vides de
   *  l'entrante complétés par p (la réponse l'emporte champ par champ, l'utilisateur choisit ensuite). */
  function mergeInto(p, incoming) {
    const F = SH();
    let src = structuredClone(incoming);
    if (src.unit && p.unit && src.unit !== p.unit && ['kg', 'lb'].includes(src.unit) && ['kg', 'lb'].includes(p.unit)) src = F
      .fuelConvertedCopy(src, src.unit, p.unit, true);
    src.id = p.id;
    src.name = p.name || src.name;
    src.unit = p.unit;
    return F.fillProfileGaps(F.normalize(src), F.normalize(structuredClone(p)));
  }
  /** Fiches lues (fichier, texte, OFP) : une fiche de même identifiant passe par l'aperçu des changements, une nouvelle
   *  aussi (créée à l'application) ; une à la fois. Un import de plusieurs fiches (retour de l'utilisateur du 1er nov. 2026 :
   *  treize fiches collées, un aperçu sans nom) : chaque aperçu nomme sa fiche et son rang, une fiche existante qui ne change
   *  pas est passée sans clic, « Passer cette fiche » va à la suivante, et la fin dit le bilan. La note d'une fiche existante
   *  n'est remplacée que cochée à la main (une réponse de ChatGPT y décrit souvent sa propre réponse). */
  function proposeIncoming(list, batch = null) {
    const F = SH();
    st.batch = batch || {
      n: list.length,
      i: 0,
      applied: 0,
      same: 0,
      skipped: 0
    };
    while (list.length) {
      const np = list.shift(),
        old = st.sheets.find(x => x.id === np.id),
        after = old ? mergeInto(F.normalize(structuredClone(old)), np) : np;
      st.batch.i++;
      if (old && !changes(old, after)) {
        st.batch.same++;
        continue;
      }
      st.queue = list;
      return review(old || null, after, {
        src: np.source?.format || np.source?.file || '',
        source: /lnm/i.test(np.source?.format || '') ? 'lnmperf' : np.calibration ? 'ofp' : 'import',
        checked: path => !(path === 'notes' && old?.notes),
        batch: st.batch
      });
    }
    st.queue = null;
    const b = st.batch;
    st.batch = null;
    if (b.n > 1 || b.same) ctx.notify(tt(TX.batchDone, {
      a: b.applied,
      s: b.same,
      k: b.skipped
    }), 'ok');
    return st.edit && st.sheets.some(x => x.id === st.edit.id) ? editor(st.edit.id) : drawList();
  }
  /** Ce que l'aperçu montrerait entre deux fiches : des champs changés, une ligne RPM ajoutée, changée ou retirée. */
  function changes(before, after) {
    const diff = SH().profileDiff(before, after, {}, '');
    return diff.rows.some(r => r.changed && !r.path.startsWith('source') && !r.path.startsWith('calibration') && r.path !== 'description' ||
        r.changed && r.path === 'description') || diff.curve.length > 0 ||
      (before.rpmFuelCurve || []).some(r => r.rpm !== null && r.rpm !== '' && !(after.rpmFuelCurve || []).some(a => rpmKey(a) === rpmKey(
        r)));
  }
  /** Lit des fichiers choisis (CSV, JSON, .lnmperf, OFP) puis propose leurs fiches. */
  async function importFiles(files) {
    const all = [];
    for (const file of files) {
      const txt = await file.text();
      all.push(...readText(txt, file.name));
    }
    if (all.length && !gone()) proposeIncoming(all);
  }
  /** Lit un texte collé (fiche, CSV, .lnmperf, OFP, réponse ChatGPT) puis propose ses fiches. */
  async function importText(txt, name) {
    const list = readText(txt, name);
    if (list.length) proposeIncoming(list);
  }
  /** Fiches d'un texte, selon sa forme : XML .lnmperf, JSON (base, fiche, OFP SimBrief calibré), CSV de performances,
   *  sinon réponse ChatGPT ; notification du nombre lu ou de l'échec. */
  function readText(txt, name) {
    const F = SH(),
      s = String(txt || '').replace(/^﻿/, '').trim();
    let list = [];
    try {
      if (/^<\?xml|<AircraftPerf/i.test(s)) list = [F.parseLnmperf(s, name)];
      else if (/^[{[]/.test(s) && (() => {
          try {
            JSON.parse(s);
            return true;
          } catch {
            return false;
          }
        })()) {
        const o = JSON.parse(s);
        if (F.isSimbriefOfp(o)) {
          const p = F.profileFromOFP(o),
            c = F.extractOfpCalibration(o);
          if (c) F.applyCalibration(p, c);
          list = [p];
        } else list = F.profilesFromJson(o, name);
      } else if (/aircraft/i.test(s.split(/\r?\n/)[0]) && /icao/i.test(s.split(/\r?\n/)[0])) {
        try {
          list = F.parsePerformanceCsvEnriched(s, name);
        } catch {
          list = F.parsePerformanceCsv(s, name);
        }
      } else {
        const r = F.parseGptReply(s);
        for (const w of r.warnings || []) ctx.notify(w, 'warn');
        list = r.profile?.sheets || [r.profile];
      }
      list = list.filter(Boolean).map(p => F.normalize(p, name));
      ctx.notify(tt(TX.imported, {
        n: list.length,
        f: name
      }), list.length ? 'ok' : 'warn');
    } catch (e) {
      ctx.notify(tt(TX.unreadable, {
        f: name,
        e: e.message || e
      }), 'err');
    }
    return list;
  }

  // ---------------------------------------------------------------- éditeur
  /** Date d'un champ pour la ligne d'origine : jour et mois (l'année en plus si ce n'est pas la présente) ; vide sans date. */
  function whenText(at) {
    const ms = Date.parse(at || '');
    if (!Number.isFinite(ms) || ms < 86400000) return '';
    const d = new Date(ms);
    return d.toLocaleDateString(ctx.lang(), d.getFullYear() === new Date().getFullYear() ? {
      day: '2-digit',
      month: '2-digit'
    } : {
      day: '2-digit',
      month: '2-digit',
      year: '2-digit'
    });
  }
  /** Origine d'une valeur : « lnmperf · 28/10 » (nom traduit de la source, puis la date). */
  function stampText(o) {
    const src = o?.source ? SRC_TX[o.source] ? tt(SRC_TX[o.source]) : String(o.source) : '',
      when = whenText(o?.at);
    return [src, when].filter(Boolean).join(' · ');
  }
  /** La marque de provenance d'un champ renseigné (SOG-0057, § 10.43) : un point en fin de libellé, sa source et sa date (et ses
   *  valeurs écartées) dans son title, dites aussi d'une tape ; rien pour un champ vide ou sans provenance. */
  function originHtml(p, path) {
    const F = SH(),
      v = F.pathGet(p, path),
      o = st.origins[path];
    if (!o || v === null || v === undefined || v === '') return '';
    const text = stampText(o);
    if (!text) return '';
    const kept = (o.kept || []).map(k => `${typeof k.value === 'object' ? JSON.stringify(k.value) : k.value} (${stampText(k)})`).join(' ; ');
    const title = kept ? `${text} — ${tt(TX.originKept, { l: kept })}` : text;
    return `<span class="ac-mark" data-origin="${esc(path)}" title="${esc(title)}" aria-label="${esc(title)}" role="img">•</span>`;
  }
  /** La ligne « Sources » d'une carte (SOG-0057) : les provenances distinctes de ses champs renseignés, dans l'ordre des champs ;
   *  '' si aucun n'en a. */
  function sourcesOf(p, paths) {
    const F = SH(),
      seen = [];
    for (const path of paths) {
      const v = F.pathGet(p, path),
        t = v === null || v === undefined || v === '' ? '' : stampText(st.origins[path]);
      if (t && !seen.includes(t)) seen.push(t);
    }
    return seen.length ? tt(TX.sourcesLine, {
      l: seen.slice(0, 6).join(', ') + (seen.length > 6 ? '…' : '')
    }) : '';
  }
  // ---------------------------------------------------------------- unités de lecture et de saisie (SOG-0032)
  /** Les noms des unités à l'écran : quantité et débit. */
  const MASS = {
      kg: 'kg',
      lb: 'lb',
      L: 'l',
      USG: 'US gal'
    },
    FLOW = {
      kg: 'kg/h',
      lb: 'lb/h',
      L: 'l/h',
      USG: 'gal/h'
    },
    FLOW_KEYS = new Set(['fuelFlowMin', 'fuelFlowPerHour', 'fuelFlowMax']);
  /** L'unité où la fiche est enregistrée (son champ unit : kg, lb ; gal d'une fiche Little Navmap en volume = USG), au nom des unités du
   *  cadre ; kg sans unité lisible. */
  const storeUnit = p => ({
    kg: 'kg',
    lb: 'lb',
    l: 'L',
    gal: 'USG',
    usg: 'USG'
  })[String(p?.unit || 'kg').toLowerCase()] || 'kg';
  /** L'unité de lecture et de saisie : celle choisie dans l'éditeur, sinon celle de la fiche. */
  const viewUnit = p => Object.hasOwn(MASS, st.viewUnit || '') ? st.viewUnit : storeUnit(p);
  /** Densité (kg/l) pour passer de la masse au volume : celle de la fiche, sinon la valeur type de sa sorte (frame/lib/fuel_units.js). */
  const densityOf = p => FU.density(p?.jetFuel === false ? 'avgas' : 'jet', {
    sheet: p
  });
  /** Une valeur de carburant de la fiche dans l'unité de lecture ; '' pour rien. Une valeur CONVERTIE — ramenée à l'unité de lecture, ou
   *  gardée par la fiche avec plus de trois décimales (le reste d'une conversion à l'import : « 12407.61611576491 lb/h », la S210 et le
   *  TBM9 du poste de l'utilisateur) — s'écrit selon convShown (SOG-0220, la règle de l'utilisateur du 13 nov.) ;
   *  une valeur saisie, telle qu'écrite. Seul l'affichage change : la fiche garde sa valeur tant que le champ n'est pas retouché (fuelRead). */
  function fuelShown(p, v) {
    if (v === null || v === undefined || v === '') return '';
    const su = storeUnit(p),
      vu = viewUnit(p);
    if (vu === su) return /\.\d{4,}$/.test(String(v)) ? convShown(+v) : String(v);
    const x = FU.fromKg(FU.toKg(v, su, densityOf(p)), vu, densityOf(p));
    return x === null ? '' : convShown(x);
  }
  /** Le débit d'une ligne de la table (fiche p) : le nominal d'abord, la plage entre parenthèses — « 40 (38–42) », « 49 (max 52) »,
   *  « 49 (min 45) », « 47 » seul (l'ergonome, 23 déc. 2026 : « 49 / 52 » ne disait pas si c'était min / nominal ou nominal / max).
   *  La seule écriture d'un débit de ligne : la table lue au téléphone et l'aperçu avant « Appliquer » (K2712, K2796). */
  function flowText(p, r) {
    const v = k => r?.[k] === null || r?.[k] === undefined || r?.[k] === '' ? '' : fuelShown(p, r[k]),
      [lo, nom, hi] = [v('fuelFlowMin'), v('fuelFlowPerHour'), v('fuelFlowMax')],
      range = lo && hi ? `${lo}\u2013${hi}` : hi ? `${tt(TX.rpmMaxWord)} ${hi}` : lo ? `${tt(TX.rpmMinWord)} ${lo}` : '';
    return range ? `${nom ? `${nom} ` : ''}(${range})` : nom;
  }
  /** Un nombre saisi dans l'unité de lecture, ramené à l'unité de la fiche (au millième) ; null si illisible. */
  function fuelStored(p, n) {
    const su = storeUnit(p),
      vu = viewUnit(p);
    if (n === null || vu === su) return n;
    const x = FU.fromKg(FU.toKg(n, vu, densityOf(p)), su, densityOf(p));
    return x === null ? null : Math.round(x * 1000) / 1000;
  }
  /** La valeur d'un champ de carburant de l'éditeur : inchangée (le texte affiché tel quel), celle de la fiche sans arrondi ; sinon le
   *  nombre saisi ramené à l'unité de la fiche. */
  const fuelRead = (p, input, was) => input.value.trim() === (input.dataset.shown ?? '') ? was ?? null : fuelStored(p, num(input.value));
  /** Le premier couple de régimes où le débit redescend quand le régime monte, courbe par courbe (SOG-0015, SOG-0028) : d'abord les
   *  lignes de la table sans altitude avec la croisière (au débit nominal), puis chaque altitude de la table à part (les lignes de même
   *  altFt sont la courbe de cette altitude ; les altitudes ne se mélangent jamais). { a, b, h } (a < b, débit(a) > débit(b) ; h :
   *  l'altitude de la courbe, null pour la courbe sans altitude) ; null sinon. Un indice, pas une règle : la fiche n'est jamais corrigée. */
  function notMonotone(p) {
    const n = v => v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v,
      table = p.rpmFuelCurve || [],
      curves = [
        [null, [...table.filter(r => n(r.altFt) === null).map(r => [n(r.rpm), n(r.fuelFlowPerHour)]), [n(p.cruise?.rpmNominal), n(p.cruise
          ?.fuelFlowPerHour)]]],
        ...[...new Set(table.map(r => n(r.altFt)).filter(h => h !== null))].sort((x, y) => x - y)
        .map(h => [h, table.filter(r => n(r.altFt) === h).map(r => [n(r.rpm), n(r.fuelFlowPerHour)])])
      ];
    for (const [h, raw] of curves) {
      const rows = raw.filter(([r, f]) => r > 0 && f > 0).sort((x, y) => x[0] - y[0]);
      for (let i = 0; i < rows.length; i++)
        for (let j = i + 1; j < rows.length; j++)
          if (rows[j][0] > rows[i][0] && rows[i][1] > rows[j][1]) return {
            a: rows[i][0],
            b: rows[j][0],
            h
          };
    }
    return null;
  }
  /** Vrai si la ligne r de la table est celle que l'indice de monotonie désigne (son régime, dans la courbe de son altitude). */
  const warnRow = (nm, r) => !!nm && +r.rpm === nm.a && (nm.h === null ? r.altFt === null || r.altFt === undefined || r.altFt === '' ||
    !Number.isFinite(+r.altFt) : +r.altFt === nm.h);
  /** Éditeur d'une fiche : champs par groupe (libellés traduits), table RPM (modifiable sur écran d'ordinateur),
   *  compléments, ChatGPT, exports ; sous chaque champ renseigné, son origine et sa date. draft : fiche en cours de saisie
   *  (ligne RPM ajoutée ou retirée), sinon celle de la base. */
  /** « Créer la fiche » d'un type (le geste de la liste, « Nouvelle fiche », SOG-0872 l'adresse new=<type>) : la fiche préremplie du type
   *  (SimBrief, sinon la base des types), montrée avant d'être écrite. */
  function newFor(code) {
    const F = SH();
    if (!code || gone() || !body()) return;
    const sb = F.simbriefRecordFor(code),
      model = st.A?.record?.(code)?.model, // nom du modèle (base des types) : « EC-145 » plutôt que « EC45 »
      np = sb ? F.profileFromSimbriefType(code, sb) : F.normalize({
        id: code,
        icao: code,
        name: model && st.A.displayName ? st.A.displayName(model).split(' — ')[0] : code
      });
    np.id = uniqueId(np.id || code);
    return review(null, F.normalize(np), {});
  }
  /** SOG-0872 : le champ demandé par l'adresse (st.focus) mis en vue dans l'éditeur dessiné : son groupe ouvert, le champ au centre et
   *  focalisé ; une fois. */
  function revealField(b) {
    const f = st.focus;
    st.focus = '';
    const el = f ? [...b.querySelectorAll('[data-path]')].find(i => i.dataset.path === f) : null;
    if (!el) return;
    const d = el.closest('details');
    if (d) d.open = true;
    el.scrollIntoView({
      block: 'center'
    });
    el.focus({
      preventScroll: true
    });
  }
  async function editor(id, draft = null) {
    const F = SH(),
      raw = st.sheets.find(x => x.id === id);
    if (!raw) return drawList();
    if (!draft || st.originsId !== id) {
      const o = await Promise.resolve(st.A.sheets.origins?.(id)).catch(() => ({}));
      if (gone()) return;
      st.origins = o || {};
      st.originsId = id;
    }
    const b = body();
    if (!b) return;
    // les groupes d'altitude ouverts ou fermés à la main restent tels quels d'un dessin à l'autre de la même fiche (SOG-0028 (3))
    if (st.edit?.id === id) {
      for (const d of b.querySelectorAll('details[data-rpmgroup]'))(st.rpmOpen ||= new Map()).set(d.dataset.rpmgroup, d.open);
      st.rpmCard = !!b.querySelector('details[data-rpmcard]')?.open; // la carte de la table, ouverte au téléphone, le reste
    } else {
      st.rpmOpen = new Map();
      st.rpmCard = false;
      st.rpmFresh = null;
      st.rpmHeld = null;
    }
    if (st.output?.id !== id && rpmEditable()) {
      st.output = {
        id,
        none: true
      };
      outputStatus(id);
    }
    const p = st.edit = draft || F.normalize(structuredClone(raw)),
      // les lignes telles qu'enregistrées, par _rowId (une ligne à la plage incohérente n'entre pas : rpmHoldOut)
      base = !draft ? st.rpmBase = new Map(p.rpmFuelCurve.map(r => [r._rowId, structuredClone(r)])) : st.rpmBaseId !== id ? st.rpmBase =
      new Map() : st.rpmBase,
      nm = notMonotone(p), // la courbe régime / débit qui redescend : dite, la ligne en orange, jamais corrigée seule (SOG-0015)
      vu = viewUnit(p),
      su = storeUnit(p),
      rpmCell = (i, k, v) => {
        const shown = FLOW_KEYS.has(k) ? fuelShown(p, v) : String(v ?? '');
        return `<td class="f-num"><input data-rpm="${i}" data-rk="${k}"${FLOW_KEYS.has(k) ? ` data-fu data-shown="${esc(shown)}"` : ''} inputmode="decimal" value="${esc(shown)}" style="width:7em" aria-label="${esc(k)}"></td>`;
      },
      // SOG-0028 (3) et (4) : la table groupée par altitude (une courbe par altitude, repliable ; une seule courbe : la table à plat,
      // comme avant) et une colonne TAS facultative par ligne ; l'état ouvert / fermé de chaque groupe est gardé d'un dessin à l'autre
      rpmTablesHtml = () => {
        const all = p.rpmFuelCurve.map((r, i) => ({
            r,
            i,
            h: r.altFt === null || r.altFt === undefined || r.altFt === '' || !Number.isFinite(+r.altFt) ? null : +r.altFt
          })),
          // la ligne née de « + Altitude », encore sans altitude : hors des groupes, sous le dernier (voir le geste rpmaddalt)
          freshRows = all.filter(x => x.h === null && st.rpmFresh && x.r._rowId === st.rpmFresh),
          rows = all.filter(x => !freshRows.includes(x)),
          keys = [...new Set(rows.map(x => x.h))].sort((a, b) => a === null ? -1 : b === null ? 1 : a - b),
          edit = rpmEditable(),
          head = edit ? `<tr><th class="f-num">RPM</th><th class="f-num">${esc(tt(TX.rpmAltHead))}</th><th class="f-num">${esc(FLOW[vu])} min</th><th class="f-num">${esc(FLOW[vu])}</th><th class="f-num">${esc(FLOW[vu])} max</th><th class="f-num">TAS kt</th><th></th></tr>` :
          `<tr><th class="f-num">RPM</th><th class="f-num">${esc(FLOW[vu])}</th><th class="f-num">TAS kt</th></tr>`, // lue : sans « ft », le groupe la dit
          line = ({
            r,
            i
          }) => edit ?
          `<tr${warnRow(nm, r) ? ' class="ac-rpmwarn" data-rpmwarn-row' : ''}>${rpmCell(i, 'rpm', r.rpm)}${rpmCell(i, 'altFt', r.altFt)}${rpmCell(i, 'fuelFlowMin', r.fuelFlowMin)}${rpmCell(i, 'fuelFlowPerHour', r.fuelFlowPerHour)}${rpmCell(i, 'fuelFlowMax', r.fuelFlowMax)}${rpmCell(i, 'tasKt', r.tasKt)}<td><button type="button" data-do="rpmdel" data-i="${i}" aria-label="${esc(tt(TX.remove))}">✕</button></td></tr>` :
          `<tr data-do="rpmrow" data-i="${i}" tabindex="0"><td class="f-num">${esc(r.rpm)}</td><td class="f-num">${rpmPend(p, r) ? `<span data-rpmpend>${esc(tt(TX.rpmToFix))}</span>` : esc(flowText(p, r))}</td><td class="f-num">${esc(r.tasKt ?? '')}</td></tr>`,
          // « + Ligne » sous la table d'un groupe : sa ligne neuve prend l'altitude du groupe (h ; null : sans altitude)
          add = h => `<button type="button" data-do="rpmadd" data-alt="${h === null ? '' : h}">${esc(tt(TX.rpmAdd))}</button>`,
          // la table lue (téléphone) : des colonnes de largeur fixe, les mêmes dans tous les groupes (l'ergonome, 23 déc. 2026 : « kg/h »
          // à droite dans un groupe, au milieu dans l'autre, quand chaque table prenait la largeur de ses chiffres)
          cols = edit ? '' :
          '<colgroup><col style="width:30%"><col style="width:45%"><col style="width:25%"></colgroup>',
          grid = list => `<div class="f-scroll"><table class="f-table${edit ? '' : ' ac-rpmread'}">${cols}<thead>${head}</thead><tbody>${list.map(line).join('')}</tbody></table></div>`,
          table = (list, h) => grid(list) + add(h),
          group = h => {
            const list = rows.filter(x => x.h === h),
              key = h === null ? '' : String(h),
              fresh = list.some(x => x.r.rpm === null || x.r.rpm === ''), // une ligne neuve, encore vide : son groupe s'ouvre toujours
              open = fresh || (st.rpmOpen?.has(key) ? st.rpmOpen.get(key) : keys.length <= 2 || list.some(x => warnRow(nm, x.r))),
              n = list.length;
            return `<details class="ac-rpmgroup" data-rpmgroup="${esc(key)}"${open ? ' open' : ''}><summary>${esc(`${h === null ? tt(TX.rpmNoAlt) : `${h} ft`} · ${tt(n === 1 ? TX.rpmN1 : TX.rpmN, { n })}`)}</summary>${table(list, h)}</details>`;
          },
          // une seule courbe : la table à plat, sauf lue avec une altitude (la colonne « ft » ôtée, son groupe la dit)
          body = (keys.length > 1 || (!edit && keys[0] != null) ? keys.map(group).join('') : rows.length || !freshRows.length ? table(
            rows, keys[0] ??
            null) : '') + (freshRows.length ? `<div data-rpmfresh>${grid(freshRows)}</div>` : '');
        // SOG-0385 : le pli de la table dit sa source, comme les autres
        const srcLine = (src => src ? ` <small class="f-muted ac-sources" data-rpmsources>${esc(src)}</small>` : '')(sourcesOf(p, ['rpmFuelCurve']));
        return `<details class="f-card" data-rpmcard${edit || st.rpmCard ? ' open' : ''}><summary>${esc(tt(TX.rpmTable))}${srcLine}</summary>${curvesHtml()}${body}<div class="f-row ac-rpmfoot"><button type="button" data-do="rpmaddalt">${esc(tt(TX.rpmAddAlt))}</button><button type="button" data-do="measure">${esc(tt(TX.measure))}</button></div><input type="file" data-measfile accept=".csv,.gz,.txt" multiple hidden>${outputHtml(p)}${measuredHtml(p)}</details>`;
      },
      // SOG-0055 : « Courbes », le débit selon le régime, une couleur par altitude (les lignes de même altFt), la légende, et les points
      // mesurés de « Proposer depuis les mesures » en surimpression (carrés) ; dans l'unité de lecture ; rien sous deux lignes chiffrées
      curvesHtml = () => {
        const n = v => v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v,
          view = v => {
            const x = vu === su ? v : FU.fromKg(FU.toKg(v, su, densityOf(p)), vu, densityOf(p));
            return x === null ? null : x;
          },
          rows = p.rpmFuelCurve.map(r => ({
            h: n(r.altFt),
            rpm: n(r.rpm),
            f: n(r.fuelFlowPerHour) === null ? null : view(n(r.fuelFlowPerHour))
          })).filter(r => r.rpm > 0 && r.f > 0),
          meas = (st.measured?.id === p.id ? st.measured.points : []).map(q => ({
            h: q.altFt,
            rpm: q.rpm,
            f: FU.fromKg(q.flowKgH, vu, densityOf(p))
          })).filter(q => q.rpm > 0 && q.f > 0);
        if (rows.length < 2) return '';
        const keys = [...new Set(rows.map(r => r.h))].sort((a, b) => a === null ? -1 : b === null ? 1 : a - b),
          color = h => `var(--sog-chart-${keys.indexOf(h) % 6 + 1})`,
          all = [...rows, ...meas],
          r0 = Math.min(...all.map(r => r.rpm)),
          r1 = Math.max(...all.map(r => r.rpm)),
          f1 = Math.max(...all.map(r => r.f)) * 1.1,
          W = 600,
          H = 240,
          pl = 52,
          pr = 12,
          pt = 10,
          pb = 30,
          x = v => pl + (r1 > r0 ? (v - r0) / (r1 - r0) : .5) * (W - pl - pr),
          y = v => pt + (1 - v / f1) * (H - pt - pb),
          tick = (a, b, k) => Array.from({
            length: k + 1
          }, (_, i) => a + (b - a) * i / k),
          lab = h => h === null ? tt(TX.rpmNoAlt) : `${h} ft`,
          path = h => rows.filter(r => r.h === h).sort((a, b) => a.rpm - b.rpm).map((r, i) => `${i ? 'L' : 'M'}${x(r.rpm).toFixed(1)},${y(r.f).toFixed(1)}`).join('');
        return `<details class="ac-curves" data-curves${meas.length ? ' open' : ''}><summary>${esc(tt(TX.curves))}</summary><svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="${esc(tt(TX.curves))}" class="ac-svg">
          ${tick(0, f1 / 1.1, 4).map(v => `<line x1="${pl}" x2="${W - pr}" y1="${y(v)}" y2="${y(v)}" stroke="var(--sog-chart-grid)"/><text x="${pl - 6}" y="${y(v) + 4}" text-anchor="end">${Math.round(v)}</text>`).join('')}
          ${tick(r0, r1, 4).map(v => `<text x="${x(v)}" y="${H - pb + 18}" text-anchor="middle">${Math.round(v)}</text>`).join('')}
          <text x="${pl}" y="${pt + 2}" dy="-2" font-size="10">${esc(FLOW[vu])}</text><text x="${W - pr}" y="${H - 2}" text-anchor="end" font-size="10">rpm</text>
          ${keys.map(h => `<g data-curve="${h === null ? '' : h}"><path d="${path(h)}" fill="none" stroke="${color(h)}" stroke-width="2"/>${rows.filter(r => r.h === h).map(r => `<circle cx="${x(r.rpm).toFixed(1)}" cy="${y(r.f).toFixed(1)}" r="3" fill="${color(h)}"><title>${esc(`${lab(h)} · ${r.rpm} rpm · ${Math.round(r.f * 10) / 10} ${FLOW[vu]}`)}</title></circle>`).join('')}</g>`).join('')}
          ${meas.map(q => `<rect data-measmark x="${(x(q.rpm) - 4).toFixed(1)}" y="${(y(q.f) - 4).toFixed(1)}" width="8" height="8" fill="none" stroke="${keys.includes(q.h) ? color(q.h) : 'var(--sog-muted)'}" stroke-width="2"><title>${esc(`${tt(TX.curvesMeasured)} · ${q.h} ft · ${q.rpm} rpm · ${Math.round(q.f * 10) / 10} ${FLOW[vu]}`)}</title></rect>`).join('')}
        </svg><div class="ac-legend" data-legend>${keys.map(h => `<span><i style="background:${color(h)}"></i>${esc(lab(h))}</span>`).join('')}${meas.length ? `<span><i class="ac-meas"></i>${esc(tt(TX.curvesMeasured))}</span>` : ''}</div></details>`;
      },
      groups = [...new Set(F.PROFILE_FIELDS.map(f => f[0]))],
      facts = F.catalogFacts(p), // ce que la base OACI donne de la cellule et de la propulsion
      fuelUnit = path => F.FUEL_PATHS.has(path) ? ` (${path.endsWith('fuelFlowPerHour') ? FLOW[vu] : MASS[vu]})` : '',
      input = ([, , path, type]) => {
        const v = F.pathGet(p, path),
          lab = esc(fieldLabel(path) + fuelUnit(path)),
          // la provenance en marque au bout du libellé (SOG-0057) ; sous deux champs, une ligne courte et « ? » vers l'aide
          mark = originHtml(p, path),
          hint = FIELD_HINT[path],
          org = hint ? `<small class="f-muted" data-help="${esc(path)}">${esc(tt(hint.text))} <a href="#help?m=aircraft&amp;a=${esc(hint.anchor)}" data-helplink="${esc(hint.anchor)}" aria-label="${esc(tt(TX.hintHelp))}">?</a></small>` : '';
        if (type === 'bool') return `<div class="f-field"><label class="f-check"><input type="checkbox" data-path="${path}" data-type="bool"${v ? ' checked' : ''}>${lab}${mark}</label>${org}</div>`;
        if (type.startsWith('select:')) {
          // cellule et propulsion : libellés traduits, case vide = « auto · valeur de la base OACI » quand elle la donne
          const deduced = facts[path],
            none = deduced ? `${tt(TX.auto)} · ${tt(OPTION_TX[deduced])}` : '';
          return `<label class="f-field"><span>${lab}${mark}</span><select data-path="${path}" data-type="text"><option value="">${esc(none)}</option>${type.slice(7).split(',').map(o => `<option value="${esc(o)}"${String(v ?? '') === o ? ' selected' : ''}>${esc(OPTION_TX[o] ? tt(OPTION_TX[o]) : o)}</option>`).join('')}</select>${org}</label>`;
        }
        if (type === 'textarea') return `<label class="f-field"><span>${lab}${mark}</span><textarea rows="2" data-path="${path}" data-type="text">${esc(v ?? '')}</textarea>${org}</label>`;
        if (F.FUEL_PATHS.has(path)) return `<label class="f-field"><span>${lab}${mark}</span><input data-path="${path}" data-type="${type}" data-fu data-shown="${esc(fuelShown(p, v))}" value="${esc(fuelShown(p, v))}" inputmode="decimal">${org}</label>`;
        return `<label class="f-field"><span>${lab}${mark}</span><input data-path="${path}" data-type="${type}" value="${esc(v ?? '')}"${type === 'number' ? ' inputmode="decimal"' : ''}>${org}</label>`;
      },
      others = st.sheets.filter(x => x.id !== p.id);
    b.innerHTML = `<div class="f-row ac-edithead" data-edithead><button type="button" data-do="back">${esc(tt(TX.back))}</button><b>${esc(p.name || p.id)}</b><button type="button" class="f-linkbtn" data-do="unitgo" title="${esc(tt(TX.viewUnit))}">${esc(`${MASS[vu]} · ${FLOW[vu]}`)}</button><span class="f-muted">${esc(F.profileSourceText(p))}</span></div>
    <div class="f-card"><div class="f-row">
      <button type="button" data-do="apd">${esc(tt(TX.eurocontrol))}</button>
      ${others.length ? `<button type="button" data-do="fillopen" aria-expanded="${!!st.fillOpen}">${esc(tt(TX.fillFrom))}…</button>` : ''}
    </div></div>
    ${st.fillOpen && others.length ? `<div class="f-card" data-fillbox><label class="f-field">${esc(tt(TX.fillFrom))}<input type="search" data-k="fillq" placeholder="${esc(tt(TX.fillSearch))}" autocomplete="off"></label><div class="f-list" data-fillres></div></div>` : ''}
    <details class="f-card"><summary>${esc(tt(TX.gpt))}</summary>
      <div class="f-row"><button type="button" data-do="gpt">${esc(tt(TX.gptPrompt))}</button><button type="button" data-do="gptmiss">${esc(tt(TX.gptMissing))}</button></div>
      <label class="f-field ac-hide">&nbsp;<textarea data-k="gptprompt" rows="4" readonly></textarea></label>
      <label class="f-field">${esc(tt(TX.gptReply))}<textarea data-k="gptreply" rows="4"></textarea></label>
      <button type="button" data-do="gptread">${esc(tt(TX.read))}</button>
    </details>
    <div class="f-card" data-vunitbox><label class="f-field">${esc(tt(TX.viewUnit))}<select data-k="vunit">${Object.keys(MASS).map(u => `<option value="${u}"${u === vu ? ' selected' : ''}>${esc(`${MASS[u]} · ${FLOW[u]}`)}</option>`).join('')}</select></label>${vu !== su ? `<small class="f-muted" data-vunitnote>${esc(tt(TX.viewUnitNote, { s: `${MASS[su]} · ${FLOW[su]}`, d: densityOf(p)?.toLocaleString(document.documentElement.lang || undefined) ?? '?' }))}</small>` : ''}</div>
    ${groups.map((g, i) => `<details class="f-card"${i < 2 ? ' open' : ''}><summary>${esc(FIELD_TX[g] ? tt(FIELD_TX[g]) : g)}${(src => src ? ` <small class="f-muted ac-sources" data-sources="${esc(g)}">${esc(src)}</small>` : '')(sourcesOf(p, F.PROFILE_FIELDS.filter(f => f[0] === g).map(f => f[2])))}</summary><div class="f-grid ac-g3">${F.PROFILE_FIELDS.filter(f => f[0] === g).map(input).join('')}</div></details>`).join('')}
    ${nm ? `<p class="f-warn" data-rpmwarn>${esc(nm.h === null ? tt(TX.rpmNotMonotone, { a: nm.a, b: nm.b }) : tt(TX.rpmNotMonotoneAt, { a: nm.a, b: nm.b, h: nm.h }))}</p>` : ''}
    ${rpmTablesHtml()}
    <div class="f-row"><button type="button" class="primary" data-do="save">${esc(tt(TX.save))}</button><button type="button" data-do="lnm">${esc(tt(TX.exportLnm))}</button><button type="button" data-do="json">${esc(tt(TX.exportJson))}</button><button type="button" data-do="del">${esc(tt(TX.remove))}</button></div>`;
    st.rpmBaseId = id;
    if (base instanceof Map && rpmEditable()) rpmMark(
      b); // la table de l'ordinateur : les plages incohérentes marquées dès le dessin (K2819)
    revealField(b); // SOG-0872
  }
  /** Le lecteur de la table : les champs data-rpm (ligne) / data-rk (clé) de root — la table de l'ordinateur ou la boîte d'une ligne au
   *  téléphone — écrits dans out.rpmFuelCurve (les débits dans l'unité de la fiche ; un champ vidé efface sa valeur). */
  function readRpm(p, out, root) {
    out.rpmFuelCurve = out.rpmFuelCurve.map(r => ({
      ...r
    }));
    for (const i of root.querySelectorAll('[data-rpm]')) {
      const row = out.rpmFuelCurve[+i.dataset.rpm],
        k = i.dataset.rk;
      if (!row) continue;
      const v = i.hasAttribute('data-fu') ? fuelRead(p, i, row[k]) : num(i.value);
      if (v !== null || (row[k] !== undefined && row[k] !== null && row[k] !== '')) row[k] = v;
    }
  }
  /** Au téléphone (l'ergonome, 23 déc. 2026) : la ligne i de la fiche en cours dans la boîte du cadre, ses champs étiquetés (ceux du
   *  lecteur, data-rpm) ; « Fermer » ou Échap écrit la ligne dans le brouillon (une ligne laissée sans régime est retirée), « Supprimer
   *  cette ligne » la retire ; l'éditeur est redessiné et le focus rendu à la ligne, sinon à `opener` (le sélecteur du geste). */
  function rpmOpen(p, i, opener) {
    const r = p.rpmFuelCurve[i];
    if (!r) return;
    st.rpmDlg?.drop();
    const vu = viewUnit(p),
      h = num(r.altFt),
      n = num(r.rpm),
      // la ligne gardée hors de la fiche (sa plage incohérente, K2795) : la boîte se rouvre sur ce qui avait été tapé
      held = rpmPend(p, r)?.vals ?? null,
      field = (k, label) => {
        const shown = FLOW_KEYS.has(k) ? fuelShown(p, r[k]) : String(r[k] ?? '');
        return `<label class="f-field"><span>${esc(label)}</span><input data-rpm="${i}" data-rk="${k}"${FLOW_KEYS.has(k) ? ` data-fu data-shown="${esc(shown)}"` : ''} inputmode="decimal" value="${esc(held?.[k] ?? shown)}"></label>`;
      };
    st.rpmDlg = openRpmDialog({
      title: h === null && n === null ? tt(TX.rpmAddAlt) : [h === null ? tt(TX.rpmNoAlt) : `${h} ft`, n === null ? '' : `${n} RPM`]
        .filter(Boolean).join(' · '),
      fields: [field('rpm', 'RPM'), field('altFt', tt(TX.rpmAlt)), field('fuelFlowPerHour', tt(TX.rpmFlow, {
        u: FLOW[vu]
      })), field('tasKt', tt(FIELD_TX['TAS (kt)'])), field('fuelFlowMin', tt(TX.rpmFlowMin)), field('fuelFlowMax', tt(TX
        .rpmFlowMax))].join(''),
      close: tt(TX.close),
      remove: tt(TX.rpmDelRow),
      faults: el => rpmFaults(el),
      onClose: el => rpmDone(p, i, el, false, opener),
      onRemove: el => rpmDone(p, i, el, true, opener)
    });
  }
  /** Les bornes de débit d'une ligne contre son nominal (la règle de rpm_dialog.js) : dans la boîte (el), ou la ligne i de la table de
   *  l'ordinateur (el : l'éditeur), lues telles que tapées (une seule unité) → [{ k, why, text }], la phrase dite sous le champ. */
  function rpmFaults(el, i = null) {
    const v = k => num(el.querySelector(`input${i === null ? '' : `[data-rpm="${i}"]`}[data-rk="${k}"]`)?.value);
    return flowFaults({
      min: v('fuelFlowMin'),
      nom: v('fuelFlowPerHour'),
      max: v('fuelFlowMax')
    }).map(f => ({
      ...f,
      text: tt(f.why === 'below' ? TX.rpmBelowNom : TX.rpmAboveNom)
    }));
  }
  /** Table de l'ordinateur (K2819) : les champs de débit de la ligne i (toutes sans i) marqués comme dans la boîte. */
  function rpmMark(b, i = null) {
    const rows = i === null ? [...new Set([...b.querySelectorAll('input[data-rpm][data-fu]')].map(x => x.dataset.rpm))] : [String(i)];
    for (const r of rows) markFaults(b.querySelectorAll(`input[data-rpm="${r}"][data-fu]`), rpmFaults(b, r), k => `ac-rpm-e-${r}-${k}`);
  }
  /** À l'enregistrement (K2819) : une ligne dont la plage tient mal (flowFaults) n'entre pas dans la fiche — sa ligne enregistrée
   *  (st.rpmBase, par _rowId) reste, une ligne neuve est retirée ; elles reviennent telles que tapées après « Appliquer » (rpmBack).
   *  Une ligne lue telle quelle dans la fiche n'est pas retenue : la fiche n'est jamais corrigée seule. → les lignes retenues. */
  function rpmHoldOut(out) {
    const held = [],
      bare = r => JSON.stringify(plain(r));
    out.rpmFuelCurve = out.rpmFuelCurve.flatMap(r => {
      const was = st.rpmBase?.get(r._rowId) || null;
      if (!flowFaults({
          min: num(r.fuelFlowMin),
          nom: num(r.fuelFlowPerHour),
          max: num(r.fuelFlowMax)
        }).length || (was && bare(was) === bare(r))) return [r];
      held.push({
        row: structuredClone(r),
        was
      });
      return was ? [structuredClone(was)] : [];
    });
    return held;
  }
  /** Après « Appliquer » : les lignes retenues reviennent dans le brouillon telles que tapées (à la place de leur ligne enregistrée, ou
   *  ajoutées), marquées ; elles n'entreront qu'une fois leur plage cohérente. */
  function rpmBack(p, held, pend = []) {
    const d = structuredClone(p),
      m = new Map();
    for (const {
        row,
        was
      }
      of held) {
      const j = was ? d.rpmFuelCurve.findIndex(r => rpmKey(r) === rpmKey(was)) : -1;
      if (j >= 0) d.rpmFuelCurve[j] = {
        ...row,
        _rowId: d.rpmFuelCurve[j]._rowId
      };
      else d.rpmFuelCurve.push(row);
    }
    // les saisies en attente de la boîte (téléphone) : rattachées à leur ligne relue, une ligne neuve remise vide pour se rouvrir
    for (const e of pend) {
      let j = e.was ? d.rpmFuelCurve.findIndex(r => rpmKey(r) === rpmKey(e.was)) : -1;
      if (j < 0) j = d.rpmFuelCurve.push({
        rpm: null,
        altFt: num(e.vals.altFt),
        fuelFlowPerHour: null,
        _rowId: globalThis.crypto?.randomUUID?.() || String(Math.random()).slice(2)
      }) - 1;
      m.set(d.rpmFuelCurve[j]._rowId, e);
    }
    st.rpmHeld = m.size ? {
      id: p.id,
      m
    } : null;
    return SH().normalize(d);
  }
  /** La saisie en attente de la ligne r de la fiche p (sa plage incohérente, gardée hors de la fiche) : { vals, was }, sinon undefined. */
  function rpmPend(p, r) {
    return st.rpmHeld?.id === p.id ? st.rpmHeld.m.get(r._rowId) : undefined;
  }
  async function rpmDone(p, i, el, remove, opener) {
    st.rpmDlg = null;
    const q = st.edit,
      F = SH();
    if (!q || q.id !== p.id || gone() || !body()) return;
    const d = readEditor(q, true),
      rowId = q.rpmFuelCurve[i]?._rowId,
      // une plage incohérente (min > nominal, max < nominal) n'entre pas dans la fiche : la ligne garde son ancienne valeur, ce qui a été
      // tapé reste à la boîte, qui se rouvre dessus (l'ergonome, 23 déc. 2026 : la plage fait la fourchette du devis de Fuel, K2795)
      held = !remove && rpmFaults(el).length > 0;
    // les saisies en attente de la fiche, par ligne (_rowId) : ce qui est tapé, et la ligne telle qu'enregistrée (pour la retrouver après
    // « Appliquer », où les lignes sont relues)
    if (st.rpmHeld?.id !== q.id) st.rpmHeld = {
      id: q.id,
      m: new Map()
    };
    if (held) st.rpmHeld.m.set(rowId, {
      vals: Object.fromEntries([...el.querySelectorAll('input[data-rk]')].map(x => [x.dataset.rk, x.value])),
      was: st.rpmBase?.get(rowId) || null
    });
    else st.rpmHeld.m.delete(rowId);
    if (!remove && !held) readRpm(q, d, el);
    const row = remove ? null : d.rpmFuelCurve[i];
    // une ligne neuve gardée hors de la fiche reste dans le brouillon, vide, pour se rouvrir (l'enregistrement la retire)
    if (remove || (num(row?.rpm) === null && !held)) d.rpmFuelCurve.splice(i, 1);
    if (remove || num(row?.altFt) !== null || num(row?.rpm) === null) st.rpmFresh = null; // la ligne de « + Altitude » a pris son rang
    await editor(q.id, F.normalize(d));
    const b = body(),
      j = row && num(row.rpm) !== null ? st.edit?.rpmFuelCurve.findIndex(r => rpmKey(r) === rpmKey(row)) : -1;
    (j >= 0 ? b?.querySelector(`[data-do="rpmrow"][data-i="${j}"]`) : opener ? b?.querySelector(opener) : null)?.focus();
  }
  /** La ligne née de « + Altitude » (table de l'ordinateur) rejoint son rang quand son altitude est saisie et le champ quitté : l'éditeur
   *  est redessiné, le curseur rendu au champ où il allait (même ligne et même clé, ou le même geste). */
  async function rpmLeave(e) {
    const i = e.target?.matches?.('input[data-rk="altFt"][data-rpm]') ? +e.target.dataset.rpm : -1,
      p = st.edit;
    if (i < 0 || !p || !st.rpmFresh || p.rpmFuelCurve[i]?._rowId !== st.rpmFresh || num(e.target.value) === null) return;
    const to = e.relatedTarget,
      sel = to?.dataset?.rpm !== undefined ? `[data-rpm="${to.dataset.rpm}"][data-rk="${to.dataset.rk}"]` : to?.dataset?.do ? `[data-do="${to
        .dataset.do}"]${to.dataset.alt !== undefined ? `[data-alt="${to.dataset.alt}"]` : ''}` : '';
    st.rpmFresh = null;
    await editor(p.id, readEditor(p, true));
    if (sel) body()?.querySelector(sel)?.focus();
  }
  /** Fiche de l'éditeur avec les valeurs des champs (nombres lus, vides → null). */
  function readEditor(p, keepEmpty = false) {
    const F = SH(),
      b = body(),
      out = structuredClone(p);
    // table RPM saisie (écran d'ordinateur) : chaque ligne reprend ses autres champs ; sans régime, retirée à
    // l'enregistrement
    if (b.querySelector('[data-rpm]')) {
      readRpm(p, out, b);
      if (!keepEmpty) out.rpmFuelCurve = out.rpmFuelCurve.filter(r => r.rpm !== null);
    }
    for (const i of b.querySelectorAll('[data-path]')) {
      const t = i.dataset.type,
        v = t === 'bool' ? i.checked : i.hasAttribute('data-fu') ? fuelRead(p, i, F.pathGet(p, i.dataset.path)) : t === 'number' ? num(i
          .value) : i.value.trim() || null;
      // case décochée d'un champ jamais renseigné : laissé vide (pas de « false » inventé)
      if (t === 'bool' && !v && F.pathGet(p, i.dataset.path) == null) continue;
      F.pathSet(out, i.dataset.path, v);
    }
    return F.normalize(out);
  }

  // ---------------------------------------------------------------- aperçu des changements
  /** Aperçu des changements before → after : une ligne cochable par champ et par ligne de table RPM ; o.checked(path) :
   *  coché d'office (tout sinon), o.src : origine affichée. Appliquer écrit la sélection (pickChanges). */
  function review(before, after, o = {}) {
    const F = SH(),
      b = body();
    if (!b) return;
    const diff = F.profileDiff(before, after, {}, o.src || ''),
      rows = diff.rows.filter(r => r.changed && !r.path.startsWith('source') && !r.path.startsWith('calibration') && r.path !==
        'description' || (r.changed && r.path === 'description' && before)),
      show = v => {
        if (v === undefined || v === null || v === '') return '—';
        try {
          if (typeof v === 'string' && v.startsWith('"')) v = JSON.parse(v);
        } catch {
          /* texte tel quel */
        }
        return esc(String(v));
      },
      // cellule d'une valeur : un nombre (ou une suite de nombres) aligné à droite sans retour à la ligne ; un texte (description,
      // nom) revient à la ligne dans sa colonne, sans pousser le tableau en défilement de côté
      cell = v => `<td class="${typeof v === 'number' || /^[-+\d\s.,/–%°]{0,24}$/.test(String(v ?? '')) ? 'f-num' : 'ac-txt'}">${show(v)}</td>`,
      box = (attr, on) => before ? `<td><input type="checkbox" ${attr}${on ? ' checked' : ''}></td>` : '<td></td>',
      // le débit d'une ligne écrit comme dans la table lue (flowText) ; une ligne remplacée ou ajoutée est relue dans sa fiche par sa clé,
      // pour que sa plage se voie aussi (un max changé seul ne se voyait pas : le nominal des deux côtés)
      ff = r => flowText(after, r) || '—',
      rowOf = (p, k) => (p?.rpmFuelCurve || []).find(r => rpmKey(r) === k),
      dropped = (before?.rpmFuelCurve || []).filter(r => r.rpm !== null && r.rpm !== '' && !(after.rpmFuelCurve || []).some(a => rpmKey(
          a) ===
        rpmKey(r)));
    st.pending = {
      source: o.source || 'edit',
      before,
      after,
      diff,
      gone: dropped,
      given: Array.isArray(o.given) ? o.given : []
    };
    const notes = (Array.isArray(o.notes) ? o.notes : []).map(n => `<p class="f-note" data-kind="warn" data-reviewnote>${esc(n)}</p>`).join('');
    const many = o.batch?.n > 1;
    b.innerHTML = `<div class="f-card" data-review><h2>${esc(before ? many ? tt(TX.reviewOf, { n: before.name || before.id }) : tt(TX.review) : tt(TX.reviewNew, { n: after.name || after.id }))}${o.src ? ` <span class="f-muted">· ${esc(o.src)}</span>` : ''}${many ? ` <span class="f-muted" data-rank>· ${o.batch.i} / ${o.batch.n}</span>` : ''}</h2>
    ${notes}${rows.length || diff.curve.length || dropped.length ? `<div class="f-scroll"><table class="f-table"><thead><tr><th></th><th>${esc(tt(TX.field))}</th><th class="f-num">${esc(tt(TX.before))}</th><th class="f-num">${esc(tt(TX.after))}</th></tr></thead><tbody>
      ${rows.map(r => `<tr>${box(`data-path="${esc(r.path)}"`, !o.checked || o.checked(r.path))}<td>${esc(fieldLabel(r.path, true))}</td>${cell(r.old)}${cell(r.now)}</tr>`).join('')}
      ${diff.curve.map(c => `<tr>${box(`data-curve="${esc(c.key)}"`, true)}<td>RPM ${esc(c.label)} <span class="f-muted">(${esc(tt(c.kind === 'added' ? TX.added : TX.replaced))})</span></td><td class="f-num">${esc(c.kind === 'added' ? '—' : ff(rowOf(before, c.key)))}</td><td class="f-num">${esc(ff(rowOf(after, c.key)))}</td></tr>`).join('')}
      ${dropped.map((r, i) => `<tr>${box(`data-gone="${i}"`, true)}<td>RPM ${esc(r.rpm)}${r.altFt !== null && r.altFt !== undefined && r.altFt !== '' ? ` @ ${esc(r.altFt)} ft` : ''} <span class="f-muted">(${esc(tt(TX.rpmGone))})</span></td><td class="f-num">${esc(ff(r))}</td><td class="f-num">—</td></tr>`).join('')}
    </tbody></table></div>` : `<p class="f-muted">${esc(tt(TX.reviewNone))}</p>`}
    <div class="f-row"><button type="button" class="primary" data-do="apply">${esc(tt(TX.apply))}</button>${many ? `<button type="button" data-do="skipsheet">${esc(tt(TX.skipSheet))}</button>` : ''}<button type="button" data-do="cancel">${esc(tt(TX.cancel))}</button></div></div>`;
  }
  /** Écrit la sélection de l'aperçu (champs décochés gardés tels qu'avant), puis la fiche suivante de la file. */
  async function applyReview() {
    const F = SH(),
      b = body(),
      {
        before,
        after,
        diff,
        given
      } = st.pending,
      skip = new Set([...b.querySelectorAll('[data-path]')].filter(i => !i.checked).map(i => i.dataset.path)),
      skipCurve = new Set([...b.querySelectorAll('[data-curve]')].filter(i => !i.checked).map(i => i.dataset.curve)),
      out = before ? F.pickChanges(before, after, diff, {
        skip,
        skipCurve
      }) : after;
    // lignes RPM retirées mais décochées : remises
    for (const i of b.querySelectorAll('[data-gone]'))
      if (!i.checked) out.rpmFuelCurve = [...(out.rpmFuelCurve || []), structuredClone(st.pending.gone[+i.dataset.gone])];
    if (!before) out.id = uniqueId(out.id);
    // SOG-0385 : les champs donnés par l'import et gardés (cochés) ; la table, si elle a des lignes
    await storeSheet(out, st.pending.source, (given || []).filter(k => !skip.has(k) && (k !== 'rpmFuelCurve' || (out.rpmFuelCurve || [])
      .length)));
    if (gone()) return;
    st.pending = null;
    if (st.batch) {
      st.batch.applied++;
      return proposeIncoming(st.queue || [], st.batch);
    }
    // SOG-0872 : une fiche créée depuis l'adresse (un champ à mettre en vue) s'ouvre dans son éditeur
    if (!before && st.focus && st.sheets.some(x => x.id === out.id)) return editor(out.id);
    if (!st.edit || !st.sheets.some(x => x.id === st.edit.id)) return drawList();
    const id = st.edit.id,
      held = st.rpmHeldRows?.id === id ? st.rpmHeldRows.rows : [],
      pend = st.rpmHeld?.id === id ? [...st.rpmHeld.m.values()] : [];
    st.rpmHeldRows = null;
    await editor(id);
    // les lignes retenues hors de la fiche reviennent telles que tapées, marquées (K2819) ; au téléphone, encore « à corriger » (K2852)
    if ((held.length || pend.length) && st.edit?.id === id && !gone()) await editor(id, rpmBack(st.edit, held, pend));
  }

  // ---------------------------------------------------------------- interface
  /** Dessine la liste, ou l'éditeur de la fiche id (la liste si elle n'existe pas) ; les fiches sont lues au premier appel. */
  async function render(id, o = {}) {
    const my = ++st.seq;
    if (!body()) return;
    if (!st.loaded) {
      drawList(); // « chargement… »
      await load();
      if (my !== st.seq || gone() || !body()) return;
    }
    // SOG-0872 : le champ à mettre en vue (o.field) ; o.newType : la création de la fiche de ce type, préremplie
    st.focus = o.field || '';
    if (o.newType) return newFor(o.newType);
    if (id && st.sheets.some(x => x.id === id)) await editor(id);
    else drawList();
  }
  return {
    load,
    render,
    onClick,
    onInput,
    onChange,
    // le champ de « Nouvelle fiche » : clavier, focus, appui sur la liste (les écouteurs du module)
    onKey: e => {
      // une ligne lue de la table (téléphone) s'ouvre aussi au clavier
      if ((e.key === 'Enter' || e.key === ' ') && e.target?.matches?.('[data-module="aircraft"] tr[data-do="rpmrow"]')) {
        e.preventDefault();
        return e.target.click();
      }
      return NF.onKey(e);
    },
    onFocusIn: e => NF.onFocusIn(e),
    onFocusOut: e => {
      rpmLeave(e);
      return NF.onFocusOut(e);
    },
    onPointerDown: e => NF.onPointerDown(e),
    /** Nombre de fiches et de types de la compagnie sans fiche (la ligne d'état) ; ready faux tant que rien n'est lu. */
    counts: () => ({
      ready: st.loaded,
      sheets: st.sheets.length,
      todo: todoTypes().length
    }),
    /** Vrai si l'éditeur d'une fiche (ou l'aperçu de ses changements) est ouvert. */
    editing: () => !!(st.edit || st.pending),
    /** Arrête le suivi des fiches. */
    stop() {
      st.stopped = true;
      st.rpmDlg?.drop(); // la boîte d'une ligne, posée hors du module
      for (const f of st.stops) try {
        f?.();
      } catch {
        /* déjà arrêté */
      }
    }
  };
}
