// V3 data — Maintenance › Cartes, volet « Planches » (#data?view=planches, poste du lanceur seulement) : la file des cartes publiées à
// vérifier à gauche, la planche posée sur la carte et les gestes à droite (maquette validée modules/data/maquette/cartes_v2_*).
// Le calcul est dans planches_model.js, les textes dans planches_texts.js, la carte dans planches_map.js, le calage à la main dans le
// module pur plate_adjust.js. Lectures et écritures par ctx.aerodb (contrat : modules/data/SPEC.md, « Planches ») :
// chartQueue(), chartVerdict(v), chartVerdictUndo(token), chartOriginal(sha256, page) ; la livraison des verdicts (planches_ship.js) :
// chartDeliveryPlan(), chartDeliver(). Rien n'est écrit ailleurs.
import {
  TXP
} from './planches_texts.js';
import * as M from './planches_model.js';
import {
  adjustLine,
  createPane
} from './planches_map.js';
import {
  readTraces,
  paintSwatches,
  LOOK,
  lookOfJudged
} from './planches_traces.js';
import {
  SHIP_STYLE,
  createShip
} from './planches_ship.js';
import {
  readAids,
  layersOf,
  groundWords,
  setLayer,
  hasLinked,
  getProcMode,
  setProcMode,
  shows,
  procKindOf,
  handInks
} from './planches_aids.js';
import {
  esc
} from './state.js';
import {
  svg as icon
} from '../../frame/lib/icons.js';
import {
  keptHtml,
  readKept,
  retryKept
} from './planches_kept.js';
import {
  createReread
} from './planches_reread.js'; // les cartes gardées sur ce poste et pas lues (chartsLocal().unread)

const NOTE = 'planches-verdict',
  // un bouton vaut exactement sa touche ; maintenu, il répète (après REPEAT_DELAY, puis toutes les REPEAT_MS)
  REPEAT_DELAY = 400,
  REPEAT_MS = 60,
  // les icônes des pas : des triangles PLEINS pour déplacer (en croix, comme les flèches du clavier), les icônes au trait du design pour le reste
  FILLED = {
    up: 'M12 5 21 19H3z',
    down: 'M12 19 3 5h18z',
    left: 'M5 12 19 3v18z',
    right: 'M19 12 5 3v18z'
  },
  KEY_ICON = {
    smaller: '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M5 12h14"/></svg>',
    bigger: icon('plus', {
      size: 22
    }),
    ccw: icon('undo', {
      size: 22
    }),
    cw: icon('redo', {
      size: 22
    })
  },
  STYLE = `[data-planches]{container-type:inline-size}
[data-planches] .pl-root{display:grid;grid-template-columns:296px minmax(0,1fr);gap:var(--sog-gap-l);align-items:start}
[data-planches] .pl-list{min-width:0;border-right:1px solid var(--sog-border);padding-right:var(--sog-gap-s);max-height:calc(100vh - 110px);display:flex;flex-direction:column;overflow:auto}
/* l'en-tête du volet (livraison, filtres, « Suivante ») reste en place : seules les cartes défilent. min-height : sur un écran très bas, c'est le volet entier qui défile */
[data-planches] .pl-list>*{flex:none}
[data-planches] .pl-list>[data-groups]{flex:0 1 auto;min-height:180px;overflow:auto}
[data-planches] .pl-list:has([data-ship-fold][open])>[data-groups]{min-height:64px}
[data-planches] .pl-list h2{margin:0 0 var(--sog-gap-s);font-size:1.15rem}
[data-planches] .pl-chips{display:flex;flex-wrap:wrap;gap:4px;margin-bottom:var(--sog-gap-s)}
[data-planches] .pl-chips button{min-height:var(--sog-touch);padding:0 8px;gap:8px;font-size:var(--sog-size-s)}
[data-planches] .pl-chips .pl-chips-label{align-self:center;padding-right:4px;font-size:var(--sog-size-s);color:var(--sog-muted)}
[data-planches] .pl-chips button small{color:var(--sog-muted)}
[data-planches] .pl-tpending{display:flex;flex-wrap:wrap;align-items:center;gap:var(--sog-gap-s);min-height:var(--sog-touch);margin:0 0 var(--sog-gap-s);font-size:var(--sog-size-s);color:var(--sog-muted)}
[data-planches] .pl-tpending [data-stuck]{color:var(--sog-warn)}
[data-planches] .pl-tpending[hidden]{display:none}
[data-planches] .pl-chips button[aria-pressed=true]{background:var(--sog-accent);color:var(--sog-accent-ink,#fff)}
[data-planches] .pl-chips button[aria-pressed=true] small{color:inherit}
[data-planches] .pl-filters{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:6px;margin-bottom:6px}
[data-planches] .pl-filters :is(select,input){min-height:var(--sog-touch);min-width:0;box-sizing:border-box}
[data-planches] .pl-next{width:100%;margin-bottom:4px}
[data-planches] .pl-next[hidden]{display:none}
[data-planches] .pl-ad{display:flex;flex-wrap:wrap;align-items:center;gap:4px 6px;margin:8px 0 4px;font-size:1rem}
[data-planches] .pl-ad span{color:var(--sog-muted);font-weight:400}
[data-planches] .pl-ad em{font-style:normal;font-weight:400;font-size:var(--sog-size-s);color:var(--sog-accent);border:1px solid currentColor;border-radius:4px;padding:0 6px}
[data-planches] .pl-row{display:flex;flex-wrap:wrap;align-items:center;gap:2px 8px;width:100%;min-height:var(--sog-touch);margin-bottom:4px;padding:4px 8px;text-align:left;background:var(--sog-surface,#fff);border:1px solid var(--sog-border);border-radius:6px;color:inherit;font:inherit;cursor:pointer}
[data-planches] .pl-rowwrap{display:grid;grid-template-columns:minmax(0,1fr) auto;box-sizing:border-box;min-height:var(--sog-touch);margin-bottom:4px;background:var(--sog-surface,#fff);border:1px solid var(--sog-border);border-radius:6px}
[data-planches] .pl-rowwrap:has(.pl-row[aria-current=true]){border-color:var(--sog-accent);box-shadow:var(--sog-row-on-mark)}
[data-planches] .pl-rowwrap .pl-row,[data-planches] .pl-rowwrap .pl-row[aria-current=true]{min-height:0;margin:0;border:0;border-radius:5px 0 0 5px;background:none;box-shadow:none}
[data-planches] .pl-rowwrap .pl-row .pl-t{min-width:0;overflow-wrap:anywhere}
[data-planches] .pl-row .pl-w-hand{white-space:nowrap;max-width:100%;overflow:hidden}
[data-planches] .pl-w-hand[data-tight] .pl-cause{visibility:hidden}
[data-planches] .pl-rowwrap .pl-handlink{display:flex;align-items:flex-end;justify-content:flex-end;box-sizing:border-box;min-width:var(--sog-touch);min-height:0;height:auto;margin:0;padding:0 9px 4px 4px;border:0;border-radius:0 5px 5px 0;background:none;color:var(--sog-accent);font:inherit;font-size:var(--sog-size-s);line-height:inherit;text-decoration:underline;cursor:pointer;white-space:nowrap}
[data-planches] .pl-row[aria-current=true]{border-color:var(--sog-accent);box-shadow:var(--sog-row-on-mark)}
[data-planches] .pl-dot{width:10px;height:10px;border-radius:50%;background:var(--sog-muted);flex:none}
[data-planches] .pl-dot[data-s=pending]{background:var(--sog-warn)}
[data-planches] .pl-dot[data-s=verified]{background:var(--sog-ok)}
[data-planches] .pl-dot[data-s=refused]{background:var(--sog-err)}
[data-planches] .pl-dot[data-s=reissued]{background:var(--sog-accent)}
[data-planches] .pl-row .pl-t{flex:1 1 calc(100% - 18px)}
[data-planches] .pl-row.pl-nogrid .pl-t{flex-basis:100%}
[data-planches] .pl-row .pl-dot{align-self:flex-start;margin-top:calc((1lh - 10px) / 2)}
[data-planches] .pl-row .pl-w{margin-left:auto;color:var(--sog-muted);font-size:var(--sog-size-s)}
[data-planches] .pl-fold{flex-wrap:nowrap;border-style:dashed;background:none;color:var(--sog-muted)}
[data-planches] .pl-row.pl-nogrid{padding-left:24px}
[data-planches] .pl-detail{min-width:0}
[data-planches] .pl-head{display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;margin-bottom:var(--sog-gap-s)}
[data-planches] .pl-head h2{margin:0;font-size:1.15rem}
[data-planches] .pl-badge{font-size:var(--sog-size-s);border:1px solid currentColor;border-radius:4px;padding:0 6px;color:var(--sog-muted)}
[data-planches] .pl-badge[data-tone=warn]{color:var(--sog-warn)}
[data-planches] .pl-badge[data-tone=ok]{color:var(--sog-ok)}
[data-planches] .pl-badge[data-tone=err]{color:var(--sog-err)}
[data-planches] .pl-badge[data-tone=accent]{color:var(--sog-accent)}
[data-planches] .pl-back{display:none}
[data-planches] .pl-cols{display:grid;grid-template-columns:minmax(0,1fr) 270px;gap:var(--sog-gap);align-items:start}
[data-planches] .pl-map{position:relative;height:calc(100vh - 142px);min-height:420px;overflow:hidden;border:1px solid var(--sog-border);border-radius:6px;background:#c9cdd2;touch-action:none}
[data-planches] .pl-map.adjusting{border:2px solid var(--sog-accent);height:calc(100vh - 192px)}
[data-planches] .pl-gl{position:absolute;inset:0}
[data-planches] .pl-traces{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:2}
[data-planches] .pl-page{position:absolute;inset:8px;display:flex;align-items:center;justify-content:center}
[data-planches] .pl-page canvas{max-width:100%;max-height:100%;width:auto;height:auto;border:1px solid #333}
[data-planches] .pl-page[hidden],[data-planches] .pl-gl[hidden]{display:none}
[data-planches] .pl-banner{position:absolute;inset:0 0 auto 0;z-index:4;background:var(--sog-accent);color:var(--sog-accent-ink,#fff);text-align:center;font-weight:600;padding:8px}
[data-planches] .pl-pages{position:absolute;top:8px;right:8px;z-index:4;display:flex;gap:2px}
[data-planches] .pl-pages[hidden]{display:none}
[data-planches] .pl-pages button[aria-pressed=true]{background:var(--sog-accent);color:var(--sog-accent-ink,#fff)}
[data-planches] .pl-msg{position:absolute;inset:40% 16px auto;z-index:4;margin:0 auto;max-width:28em;text-align:center;background:var(--sog-surface,#fff);border-radius:6px;padding:10px}
[data-planches] .pl-msg .f-btn{display:block;margin:8px auto 0}
[data-planches] .pl-fact.pl-dim{opacity:.55}
[data-planches] .pl-msg[hidden],[data-planches] .pl-banner[hidden],[data-planches] .pl-opacity[hidden]{display:none}
[data-planches] .pl-opacity{position:absolute;left:8px;bottom:8px;z-index:4;display:flex;align-items:center;gap:10px;min-height:var(--sog-touch);padding:0 10px;background:var(--sog-surface,#fff);border:1px solid var(--sog-border);border-radius:6px}
[data-planches] .pl-opacity output{min-width:3.2em;text-align:right}
[data-planches] .pl-vfr{font-weight:700;font-size:13px;color:#8a3b00;text-shadow:0 0 3px #fff,0 0 3px #fff}
[data-planches] .pl-drawn{width:var(--pl-dot,9px);height:var(--pl-dot,9px);box-sizing:border-box;border:2px solid var(--pl-ink,#111);border-radius:50%;background:var(--pl-ring,#fff)}
[data-planches] .pl-drawn span{position:absolute;left:9px;bottom:7px;font-weight:700;font-size:13px;color:var(--pl-ink,#111);white-space:nowrap;text-shadow:0 0 3px #fff,0 0 3px #fff}
[data-planches] .pl-fato{z-index:3;display:grid;place-items:center;width:28px;height:28px;box-sizing:border-box;border:3px solid #7b1fa2;border-radius:50%;background:#fff;color:#7b1fa2;font:700 16px/1 Arial,sans-serif;pointer-events:none}
[data-planches] .pl-keys{display:flex;flex-wrap:wrap;gap:12px 20px;margin:2px 0}
[data-planches] .pl-keygroup{display:flex;flex-direction:column;gap:4px}
[data-planches] .pl-keytitle{color:var(--sog-muted);font-size:var(--sog-size-s)}
[data-planches] .pl-keyrow{display:grid;grid-auto-flow:column;grid-auto-columns:var(--sog-touch,44px);gap:4px}
[data-planches] .pl-cross{display:grid;grid-template-columns:repeat(3,var(--sog-touch,44px));gap:4px}
[data-planches] .pl-cross [data-step=up]{grid-column:2}
[data-planches] .pl-cross [data-step=left]{grid-column:1;grid-row:2}
[data-planches] .pl-cross [data-step=down]{grid-column:2;grid-row:2}
[data-planches] .pl-cross [data-step=right]{grid-column:3;grid-row:2}
[data-planches] .pl-key{width:var(--sog-touch,44px);height:var(--sog-touch,44px);min-height:0;padding:0;display:inline-flex;align-items:center;justify-content:center}
[data-planches] .pl-side{display:flex;flex-direction:column;gap:6px}
[data-planches] .pl-fact{border-left:3px solid var(--sog-accent);background:var(--sog-surface,#fff);padding:8px 12px}
[data-planches] .pl-fact[data-tone=warn]{border-color:var(--sog-warn)}
[data-planches] .pl-fact[data-tone=err]{border-color:var(--sog-err)}
[data-planches] .pl-fact[data-tone=mute]{border-color:var(--sog-muted)}
[data-planches] .pl-fact strong{display:block}
[data-planches] .pl-fact span{display:block;color:var(--sog-muted);font-size:var(--sog-size-s);margin-top:2px}
[data-planches] .pl-gestures{display:flex;flex-direction:column;gap:6px}
[data-planches] .pl-gestures button{width:100%;min-height:var(--sog-touch)}
[data-planches] .pl-why,[data-planches] .pl-help{margin:0;color:var(--sog-muted);font-size:var(--sog-size-s)}
[data-planches] .pl-chiplink{display:inline;min-width:0;min-height:0;margin:0;padding:0;border:0;background:none;color:var(--sog-accent);font:inherit;text-decoration:underline;cursor:pointer}
[data-planches] .pl-legend{list-style:none;margin:6px 0 0;padding:0;color:var(--sog-muted);font-size:var(--sog-size-s)}
[data-planches] .pl-legend li{display:flex;align-items:center;gap:8px}
[data-planches] .pl-legend i{width:22px;height:4px;flex:none;background:#777}
[data-planches] .pl-legend i[data-k=runway]{background:#7b1fa2}
[data-planches] .pl-legend i[data-k=heli]{width:10px;height:10px;margin:0 6px;box-sizing:border-box;border:2px solid #7b1fa2;border-radius:50%;background:#fff}
[data-planches] .pl-legend i[data-k=traces],[data-planches] .pl-legend i[data-k=unreviewed]{width:28px;height:12px;margin:0 -3px;background:none}
[data-planches] .pl-legend i canvas{display:block;width:28px;height:12px}
[data-planches] .pl-legend li.pl-sub{padding-left:50px;margin-top:-2px}
[data-planches] .pl-legend li.pl-procmode{gap:6px}
[data-planches] .pl-legend li.pl-procmode button[aria-pressed=true]{background:var(--sog-accent);color:var(--sog-accent-ink,#fff)}
[data-planches] .pl-legend input{flex:none}
[data-planches] .pl-legend i[data-k=vfr]{width:10px;height:10px;margin:0 6px;border-radius:50%;background:#e8590c}
[data-planches] .pl-legend i[data-k=hands]{width:22px;height:4px;margin:0;background:#111;border-radius:2px}
[data-planches] .pl-legend i[data-k=aids]{width:10px;height:10px;margin:0 6px;background:#1d4a9e}
[data-planches] .pl-legend i[data-k=procedures]{background:#1565c0}
/* les espaces sont dessinés en bleu ou en rouge selon leur classe : la pastille garde un contour neutre */
[data-planches] .pl-legend i[data-k=airspaces]{height:8px;box-sizing:border-box;background:none;border:2px solid #555}
[data-planches] .pl-legend i[data-k=airways]{background:#5f3dc4}
[data-planches] .pl-legend i[data-k=ground]{background:#555}
[data-planches] .pl-legend li[data-empty=runway] i{opacity:.35}
[data-planches] .pl-attrib{position:absolute;right:6px;top:6px;z-index:3;font-size:11px;background:rgba(255,255,255,.85);color:#333;padding:1px 5px;border-radius:3px}
[data-planches] .pl-legend label{display:flex;align-items:center;gap:8px;cursor:pointer}
[data-planches] .pl-state{margin:var(--sog-gap) 0}
[data-planches] .pl-kept{margin-top:var(--sog-gap)}
[data-planches] .pl-kept-list{list-style:none;margin:var(--sog-gap-s) 0;padding:0}
[data-planches] .pl-kept-list li{margin:4px 0}
[data-planches] [data-reload-app]+.pl-why{margin:6px 0 var(--sog-gap)}
@container (max-width:720px){
  [data-planches] .pl-root{grid-template-columns:minmax(0,1fr)}
  [data-planches] .pl-list{border:0;padding:0;max-height:none;overflow:visible}
  [data-planches] .pl-list>[data-groups]{flex:none;min-height:0;overflow:visible}
  [data-planches] .pl-root[data-detail] .pl-list{display:none}
  [data-planches] .pl-root:not([data-detail]) .pl-detail{display:none}
  [data-planches] .pl-back{display:inline-flex;align-items:center;gap:8px;min-height:var(--sog-touch)}
  [data-planches] .pl-cols{grid-template-columns:minmax(0,1fr)}
  [data-planches] .pl-map,[data-planches] .pl-map.adjusting{height:60vh;min-height:320px}
  [data-planches] .pl-gestures{display:grid;grid-template-columns:1fr 1fr}
  [data-planches] .pl-gestures .pl-why{grid-column:1/-1}
}`;

let V = null; // l'écran monté : son état, ses nœuds, ses écouteurs

const t = row => V.ctx.t(row);
const lang = () => V.ctx.lang();
const $ = sel => V.el.querySelector(sel);
const note = (text, level = 'info', opts) => V.ctx.notify(text, level, opts);
/** Le délai avant de redemander au lanceur occupé (celui de la file du cadre). */
const ASK_AGAIN_MS = 5000;
/** La pause entre deux demandes des tracés en cours de lecture : le lanceur y travaille un budget de 0,5 s par réponse, la pause ne sert qu'à laisser la main aux autres demandes (mesuré le 21/12 sur 361 cartes à froid : 250 ms → 8,8 s jusqu'aux comptes, 50 ms → 5,6 à 6,2 s). */
const TRACKS_AGAIN_MS = 100;
/** L'écriture dans le DOM, seulement si le contenu change (CLAUDE.md). */
function put(node, html) {
  if (!node) return;
  if (node.dataset.html !== html) {
    node.dataset.html = html;
    node.innerHTML = html;
  }
  paintSwatches(node); // le peintre peut arriver après la légende : ses pastilles se peignent à chaque passage
}

/** La carte d'une clé, parmi celles lues. */
const cardOf = key => V.cards.find(c => M.keyOf(c) === key) || null;
/** La liste telle que l'écran la montre. */
const grouped = () => M.groups(V.cards, {
  chip: V.chip,
  type: V.type,
  q: V.q,
  flight: V.flight,
  airfields: V.airfields
});
const shownList = () => M.visible(grouped(), V.open);
/** Le titre d'une carte : sa feuille se nomme par sa page quand son document en a plusieurs (les mots de la feuille : kept_charts.js sheetPieces, ceux de la Carte). */
const titleOf = c => M.titleOf(c, t, TXP, M.severalOf(V.cards, c.sha256));
const nameOf = c => `${c.icao} · ${titleOf(c)}`;
/** Un verdict peut-il être écrit par ce poste ? Sinon les gestes qui jugent ou calent sont éteints, la cause dessous. */
const canWrite = () => typeof V.ctx.aerodb?.chartVerdict === 'function';

/** La file : les puces et leurs comptes, puis les groupes par terrain. Le champ de recherche et le menu du type ne sont pas redessinés
 *  (la frappe et le focus restent). */
function drawList() {
  // le titre du pli ne dit que ce qui a été lu (SOG-1051) : les pages sans grille, puis celles où aucun titre de carte n'est reconnu, chacune avec son nombre
  const foldTitle = pages => {
    const other = pages.filter(M.untitled).length,
      bare = pages.length - other,
      say = (one, many, n) => M.fill(t(n > 1 ? many : one), {
        n
      });
    if (!other) return say(TXP.noGrid1, TXP.noGridN, bare);
    if (!bare) return say(TXP.noTitle1, TXP.noTitleN, other);
    return `${say(TXP.noGrid1, TXP.noGridN, bare)} · ${say(TXP.alsoNoTitle, TXP.alsoNoTitle, other)}`;
  };
  const n = M.counts(V.cards, filters());
  // tant que le lanceur lit les tracés (`V.pend` : les cartes pas encore lues) les trois puces des tracés sont éteintes et SANS compte : un compte partiel serait faux, une liste qui grossit sous la main
  // aussi ; la ligne dessous est leur cause
  const chip = k => M.isTrackChip(k) && V.pend ?
    `<button type="button" class="f-btn" data-chip="${k}" aria-pressed="false" disabled aria-describedby="pl-tpending"><span>${esc(t(TXP.chips[k]))}</span></button>` :
    `<button type="button" class="f-btn" data-chip="${k}" aria-pressed="${V.chip === k}"><span>${esc(t(TXP.chips[k]))}</span> <small>${M.num(n[k], lang(), 0)}</small></button>`;
  put($('[data-chips]'), M.CHIPS.map(chip).join(''));
  // le second groupe : l'état des tracés trouvés, à part du calage ; un seul tour à la fois (une puce de l'un éteint l'autre : V.chip est unique)
  put($('[data-tchips]'), `<span class="pl-chips-label" aria-hidden="true">${esc(t(TXP.tracksChipsWord))}</span>${M.TRACK_CHIPS.map(chip).join('')}`);
  drawLine();
  const list = grouped(),
    // une carte à atteindre : un pli de pages sans grille n'est pas une carte à juger (sa ligne est repliée)
    cardsShown = list.some(g => g.cards.length),
    row = (c, cls = '') => {
      const k = M.keyOf(c),
        dot = M.folded(c) ? '' : `<span class="pl-dot" data-s="${esc(c.status === 'nogrid' ? 'uncalibrated' : c.status)}" aria-hidden="true"></span>`,
        word = M.wordOf(V.reread.view(c), t, TXP);
      const line = (w, tail = '') => `<button type="button" class="pl-row ${cls}" data-key="${esc(k)}" aria-current="${V.key === k}">${dot}<span class="pl-t">${esc(titleOf(c))}</span>${w}</button>${tail}`;
      // une page SANS calage, quelle qu'en soit la cause (pas de calage automatique, pas de cadre, pas de point, graduations trop rares d'une SID ou d'une STAR…) : le lien « Caler à la main »
      // suit la ligne DANS la ligne, sans hauteur de plus (l'ergonome, 22 et 23 déc. 2026 : une seule règle) ; il a sa colonne,
      // à droite, sur TOUTE la hauteur de la ligne : deux cibles côte à côte, le titre (sur deux lignes quand il ne tient pas avant la colonne, jamais coupé : SOG-1043) ouvre la carte, le lien son calage à la main, aucun recouvrement
      if ((c.status === 'uncalibrated' || c.status === 'nogrid' && !M.folded(c)) && !c.readFailed && c.box) {
        const go = esc(t(TXP.byHand));
        return `<div class="pl-rowwrap">${line(`<span class="pl-w pl-w-hand"><span class="pl-cause">${word ? `${esc(word)} · ` : ''}</span></span>`,
          `<button type="button" class="pl-handlink" data-hand="${esc(k)}">${go}</button>`)}</div>`;
      }
      return line(word ? `<span class="pl-w">${esc(word)}</span>` : '');
    };
  // « Suivante » sous « À vérifier » (le calage) et sous « À juger » (les tracés), chacune avec son mot ; sans carte où aller elle n'est pas dessinée (rien à faire :
  // l'état le dit, la phrase de la liste vide, SOG-0568)
  $('[data-next]').hidden = V.chip !== 'pending' && V.chip !== 'tracks-todo' || !cardsShown;
  $('[data-next]').textContent = t(V.chip === 'tracks-todo' ? TXP.nextTrack : TXP.nextOne);
  // la phrase de la liste vide se dit dès qu'AUCUNE carte n'est montrée, le pli des pages sans grille ne la remplace pas (la dernière carte jugée laissait une liste muette)
  put($('[data-groups]'), (cardsShown ? '' : emptyList(n)) + (list.length ? list.map(g => {
    const open = V.open.has(g.icao),
      n = g.noGrid.length;
    return `<h3 class="pl-ad"><b>${esc(g.icao)}</b> <span>${esc(g.name)}</span>${g.badge ? ` <em>${esc(t(g.badge === 'dep' ? TXP.flightDep : TXP.flightArr))}</em>` : ''}</h3>${g.cards.map(c => row(c)).join('')}${n ? `<button type="button" class="pl-row pl-fold" data-nogrid="${esc(g.icao)}" aria-expanded="${open}"><span aria-hidden="true">${open ? '▾' : '▸'}</span><span class="pl-t">${esc(foldTitle(g.noGrid))}</span></button>${open ? g.noGrid.map(c => row(c, 'pl-nogrid')).join('') : ''}` : ''}`;
  }).join('') : ''));
  fitHandLines();
}

/** Sur une fenêtre étroite le geste GAGNE : quand le mot de la cause et le lien « Caler à la main » ne tiennent pas ensemble sur la ligne, le mot de la cause la quitte
 *  (il reste dit sur la carte ouverte) ; jamais de retour à la ligne. */
function fitHandLines() {
  for (const w of V?.el?.querySelectorAll('.pl-w-hand') || []) {
    w.removeAttribute('data-tight');
    if (w.scrollWidth > w.clientWidth + 1) w.dataset.tight = '1';
  }
}

/** Les filtres posés (le type, le terrain cherché) : les comptes des puces les suivent. */
const filters = () => ({
  type: V.type,
  q: V.q,
  airfields: V.airfields
});

/** La liste vide sous la puce choisie, avec un filtre posé : elle dit où sont les cartes (« Aucune carte de LF354 sous « À vérifier ». 1 sous « Non calées ». »,
 *  chaque nom de puce est un lien qui y mène) ; sans carte nulle part sous ce filtre, la phrase de la carte absente de la file. Jamais une liste vide muette. */
function emptyList(n) {
  const q = V.q.trim(),
    mark = '\u0001',
    chipBtn = k => `<button type="button" class="pl-chiplink" data-chip="${k}">${esc(t(TXP.chips[k]))}</button>`,
    others = [...M.CHIPS, ...M.TRACK_CHIPS].filter(k => k !== V.chip && n[k] > 0),
    row = q ? TXP.emptyQ : V.type !== 'all' ? TXP.emptyType : TXP.emptyAny;
  if (!others.length) return `<p class="pl-why">${esc(q ? M.fill(t(TXP.notInQueueNone), {
    a: q
  }) : t(TXP.none))}</p>`;
  const where = k => esc(M.fill(t(TXP.emptyElsewhere), {
    n: M.num(n[k], lang(), 0),
    chip: mark
  })).replace(mark, chipBtn(k));
  return `<p class="pl-why" data-empty-list>${esc(M.fill(t(row), {
    q,
    chip: mark
  })).replace(mark, chipBtn(V.chip))} ${others.map(where).join(' ')}</p>`;
}

/** Un texte d'écran échappé, où `{go}` devient le lien vers le panneau « Données › Procédures » qui lit les cartes (jamais une parenthèse). */
function withGo(s) {
  return esc(s).replace('{go}', `<a href="?app=maintenance#data?source=charts" data-go-charts>${esc(t(TXP.goProcedures))}</a>`)
    .replace('{data}', `<a href="?app=maintenance#data" data-go-data>${esc(t(TXP.dataPage))}</a>`);
}

/** Un bouton de pas : son icône, son nom pour le lecteur d'écran et son infobulle (le même texte). */
function stepKey(k) {
  const name = esc(t(TXP.steps[k]));
  return `<button type="button" class="f-btn pl-key" data-step="${k}" aria-label="${name}" title="${name}">${FILLED[k] ?
    `<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="currentColor"><path d="${FILLED[k]}"/></svg>` : KEY_ICON[k]}</button>`;
}

/** Les trois groupes de boutons de l'ajustement, chacun avec son petit titre : « Déplacer » (quatre triangles pleins en croix), « Échelle » (− +),
 *  « Rotation » (↺ ↻). Chaque bouton vaut exactement sa touche. */
function stepKeys() {
  const group = (title, cls, keys) => `<div class="pl-keygroup" role="group" aria-label="${esc(t(title))}"><span class="pl-keytitle">${esc(t(title))}</span><div class="${cls}">${keys.map(stepKey).join('')}</div></div>`;
  return `<div class="pl-keys" data-keys>${group(TXP.groupMove, 'pl-cross', ['up', 'left', 'down', 'right'])}${group(TXP.groupScale, 'pl-keyrow', ['smaller', 'bigger'])}${group(TXP.groupTurn, 'pl-keyrow', ['ccw', 'cw'])}</div>`;
}

/** Les gestes d'une carte (ou de l'ajustement) et ce qui les éteint. */
function drawSide() {
  const c = cardOf(V.key),
    side = $('[data-side]');
  if (!c) return put(side, '');
  if (V.adjust) {
    const from = V.adjust.from === 'view' ? TXP.fromView : V.adjust.from === 'runway' ? TXP.fromRunway : V.adjust.fromNothing ? TXP
      .fromNothing : c.method === 'manual' ? TXP.fromManual : c
      .method === 'publisher' ? TXP
      .fromPublisher : TXP.fromAuto;
    return put(side,
      `<div class="pl-fact" data-tone="info"><strong data-scale>${esc(adjustLine(V.adjust.session.corners(), V.adjust.box, t, lang()))}</strong><span>${esc(t(from))}</span></div>
<p class="pl-help">${esc(t(TXP.adjustHelp))}</p>${stepKeys()}<div class="pl-gestures"><button type="button" class="f-btn primary" data-save ${V.writing ? 'disabled' : ''}>${esc(t(TXP.save))}</button><button type="button" class="f-btn" data-cancel>${esc(t(TXP.cancel))}</button></div>${legendHtml(legendRows())}${aidsNote(V.aids)}`
    );
  }
  const shown = V.plate,
    // un verdict se rend sur une planche VUE : tant qu'elle n'est pas affichée, les gestes qui jugent sont éteints, la raison dessous
    why = !canWrite() ? t(TXP.noVerdict) : !shown ? t(TXP.plateReading) : !shown.ok ? shown.noBox ? V.reread.text(c) || t(TXP.reading) : t(
      TXP
      .plateBad) : '',
    label = {
      good: TXP.good,
      bad: TXP.bad,
      byHand: TXP.byHand,
      notAMap: TXP.notAMap,
      pass: TXP.pass
    },
    // une page non mesurée est relue à son ouverture : « Caler à la main » n'est pas dessiné, aucun verdict ne se rend sur une page qu'on ne voit pas (« Passer » reste), la phrase est dite UNE fois, dans la zone du dessin
    noBox = !!shown && !shown.ok && !!shown.noBox,
    // sans position du terrain ni vue ouverte : « Caler à la main » n'est pas dessiné (rien à lever ici), la cause est dite, « Ce n'est pas un plan » et « Passer » restent
    noPlace = !c.georef && !!c.box && !startPlace(c),
    offered = M.gesturesOf(c).filter(g => !((noBox || noPlace) && g === 'byHand')),
    // le bloc ne parle d'un calage à la main que si son bouton est dessiné
    fact = M.factOf(V.reread.view(c), t, TXP, lang(), V.ship?.wasOf(c), offered.includes('byHand')),
    gestures = offered.map(g => gestureButton({
      g,
      label: label[g],
      // aucun calage automatique à attendre : « Caler à la main » en bouton principal
      main: g === 'byHand' && M.byHandFirst(c),
      off: g !== 'pass' && (V.writing || !canWrite() || !shown
        ?.ok), // un verdict demande le dessin ; « Passer » reste toujours vif (l'ergonome, 19 déc. 2026)
      why
    })).concat(withdrawGesture(c)),
    tr = shown?.ok && shown.onMap ? V.traces : null,
    legend = legendRows(),
    calage = verdictBlock({
      aria: TXP.gestures,
      buttons: gestures,
      notes: [why && !(noBox && canWrite()) ? greyLine('why', why) : '', noPlace && !noBox && c.cause !== 'no-position' ? greyLine(
        'noplace', t(TXP.noPosition)) : '']
    }),
    judging = `<div data-tracks-block>${tracksBlock(c, tr) || (c.tracksFound === true ? '' : staleLine(c))}</div>`; // dans le tour des tracés, le bloc des tracés passe AVANT celui du calage : pas de défilement à chaque page
  put(side,
    `<div class="pl-fact${V.reread.dimmed(c) ? ' pl-dim' : ''}" data-tone="${fact.tone}"><strong>${withGo(fact.text)}</strong>${fact.sub.map(s => `<span>${withGo(s)}</span>`).join('')}</div>
${M.isTrackChip(V.chip) ? judging + calage : calage + judging}${legendHtml(legend)}${tracesBlock(tr)}${aidsNote(shown?.ok && shown.onMap ? V.aids : null)}`
  );
}

/** Le bouton d'un geste : `g` son nom (data-gesture), `label` son texte [fr, en, de, es], `main` le bouton principal, `off` éteint (sa cause `why` en bulle ; sans `why`, pas de bulle). */
const gestureButton = ({
    g,
    label,
    main = false,
    off = false,
    why = null
  }) =>
  `<button type="button" class="f-btn${main ? ' primary' : ''}" data-gesture="${g}" ${off ? `disabled${why === null ? '' : ` title="${esc(why)}"`}` : ''}>${esc(t(label))}</button>`;

/** Une ligne grise sous les gestes (`attr` : son data-…, pour la retrouver) ; vide sans texte. */
const greyLine = (attr, text) => text ? `<p class="pl-why" data-${attr}>${esc(text)}</p>` : '';

/** Un bloc de verdict : le groupe des gestes (`buttons`, déjà dessinés) et les lignes grises dessous (`notes`) ; `aria` le nom du groupe pour le lecteur d'écran.
 *  Le même bloc sert chaque verdict de l'écran (le calage, et ce qui s'y ajoutera) : seuls ses gestes, son état et ses lignes changent. */
const verdictBlock = ({
    aria,
    buttons,
    notes = []
  }) =>
  `<div class="pl-gestures" role="group" aria-label="${esc(t(aria))}">${buttons.join('')}${notes.join('')}</div>`;

/** « Retirer ce verdict » (ou « Annuler le retrait ») : ce qu'il faut offrir sur cette carte, { undo, why } (`why` : la ligne grise qui dit la suite, vide quand rien n'est à
 *  dire), ou null quand le geste n'est pas offert. Ce qui n'écrit rien pour l'export (un verdict plus ancien revient, ou le verdict est simplement ôté) se fait partout ;
 *  le reste seulement sur le poste qui livre. */
function withdrawPlan(c) {
  const undo = c.withdrawal === 'todo',
    back = undo ? null : c.withdrawTo,
    never = !undo && !back && M.neverLeft(c);
  if (!(undo || M.withdrawable(c)) || typeof V.ctx.aerodb?.chartWithdraw !== 'function') return null;
  // un calage à la main qui ne vit que sur ce poste (« à exporter » ou refusé par l'export) serait perdu avec le verdict : pas de bouton (SOG-0940 le gardera)
  if (!undo && c.verdict === 'manual' && (c.delivery === 'todo' || c.delivery === 'local-only')) return null;
  if (!back && !never && !V.ship?.delivers()) return null;
  // la ligne grise : ce qui revient dessous, ou ce que l'export en fera ; rien quand le verdict est simplement ôté, ni quand le lanceur le refusera
  return {
    undo,
    why: back ? M.fill(t(TXP.withdrawBack[back.from]), {
      v: t(TXP.ship.act[back.v])
    }) : never ? '' : M.unshipped(c) ? t(TXP.withdrawSavedWhy) : c.source === 'delivered' || c.delivery === 'delivered' ? t(TXP
      .withdrawWhy) : ''
  };
}

/** Le bouton « Retirer ce verdict » / « Annuler le retrait » décidé par `plan` (withdrawPlan), et sa ligne grise sous lui (jamais sous « Annuler le retrait »). */
const withdrawButton = plan => plan ? gestureButton({
  g: plan.undo ? 'withdrawUndo' : 'withdraw',
  label: plan.undo ? TXP.withdrawUndo : TXP.withdraw,
  off: !!V.writing
}) + (plan.undo ? '' : greyLine('withdraw-why', plan.why)) : '';

/** Le verdict sur les tracés trouvés par le lecteur (SOG-0960), par page, à part du calage : aucun des deux verdicts ne commande l'autre. Le bloc n'existe que quand la page a des
 *  tracés trouvés ; ses gestes sont éteints quand leur calque est décoché (la cause est dite une fois) ; jugé, il dit l'état et offre « Retirer ce verdict ».
 *  Les mots de la base, venus d'un fichier, ne passent ici que par esc. */
function tracksBlock(c, tr) {
  if (tr?.reader !== 'ok' || !tr.candidates.length) return '';
  const A = V.ctx.aerodb,
    can = typeof A?.chartTracks === 'function' && typeof A?.chartTracksWithdraw === 'function',
    judged = c.tracks === 'good' || c.tracks === 'bad' ? c.tracks : '',
    hidden = !shows('unreviewed'),
    why = !can ? t(TXP.noVerdict) : hidden ? M.fill(t(TXP.tracksNeedLayer), {
      l: t(TXP.legendFound)
    }) : '',
    off = !!V.writing || !can || hidden,
    buttons = judged ? [gestureButton({
      g: 'tracksWithdraw',
      label: TXP.withdraw,
      off: !!V.writing
    })] : [
      ['tracksGood', TXP.tracksGood],
      ['tracksBad', TXP.tracksBad]
    ].map(([g, label]) => gestureButton({
      g,
      label,
      off,
      why
    }));
  return `<div class="pl-fact" data-tone="info" data-tracks><strong>${esc(t(TXP.tracksTitle))}</strong>${judged ? `<span data-tracks-state="${judged}">${esc(t(judged === 'good' ? TXP.tracksGood : TXP.tracksBad))}</span>` : ''}</div>${judged ? '' : staleLine(c)}${verdictBlock({
    aria: TXP.tracksTitle,
    buttons,
    notes: [!judged ? greyLine('tracks-why', why) : '']
  })}`;
}

/** La phrase d'un verdict de tracés qui ne vaut plus (`tracksWas` : ce qu'il disait, `tracksWhy` : `changed` = d'autres tracés, `old` = un mot d'avant l'empreinte), ou rien : la carte n'en
 *  porte que pour des tracés non jugés ; les gestes restent ceux d'une page à juger. Une page qui ne garde plus aucun tracé (pas de `tracksFound`) n'a rien à juger : le bloc
 *  des tracés n'est pas là, la phrase seule est dite, sans geste. */
function staleLine(c) {
  if (!['good', 'bad'].includes(c.tracksWas) || !['changed', 'old'].includes(c.tracksWhy)) return '';
  return `<div class="pl-fact" data-tone="warn" data-tracks-stale="${c.tracksWhy}"><strong>${esc(M.fill(t(c.tracksWhy === 'changed' ? TXP.tracksChanged : TXP.tracksOld), {
    w: t(c.tracksWas === 'good' ? TXP.tracksWasGood : TXP.tracksWasBad)
  }))}</strong></div>`;
}

/** Redessiner le seul bloc des tracés (la case de leur calque vient de changer : le legend ne bouge pas, le foyer du clavier non plus). */
function drawTracksBlock() {
  const c = cardOf(V.key),
    el = $('[data-tracks-block]');
  if (c && el) put(el, tracksBlock(c, V.plate?.ok && V.plate.onMap ? V.traces : null));
}

/** « Retirer ce verdict » sur toute carte qui porte un verdict de calage, et la ligne grise qui dit la suite. */
const withdrawGesture = c => withdrawButton(withdrawPlan(c));

/** Poser ou défaire le retrait d'un verdict livré (chartWithdraw / chartWithdrawUndo) ; la carte relue remplace l'ancienne, le plan est relu. */
async function withdraw(undo) {
  const me = V,
    c = cardOf(me.key);
  if (!c || me.writing) return;
  me.writing = true;
  drawSide();
  const A = me.ctx.aerodb,
    k = M.idOf(c),
    r = await Promise.resolve().then(() => undo ? A.chartWithdrawUndo(k) : A.chartWithdraw(k)).then(norm).catch(() => null);
  if (V !== me) return;
  me.writing = false;
  if (r?.ok !== true || !r.card) {
    drawSide();
    return refused(r?.reason);
  }
  replace(r.card);
  // la puce suit la carte, comme après « Annuler » : le compte et la liste disent la même chose
  me.chip = M.chipOf(r.card);
  if (M.folded(r.card)) me.open.add(r.card.icao);
  me.ship.refresh();
  draw();
  // rien n'est écrit pour l'export (verdict ôté, ou revenu au précédent) : le jeton rendu le fait revenir par « Annuler », comme après un verdict
  const back = r.withdrawTo;
  if (!undo && r.token) note(M.fill(t(back ? TXP.noteBack[back.from] : TXP.noteWithdrawn), {
    t: nameOf(r.card),
    v: back ? t(TXP.ship.act[back.v]) : ''
  }), 'ok', {
    key: NOTE,
    at: 'gesture',
    action: {
      label: t(TXP.undo),
      run: () => V === me && undoByToken(r.token)
    }
  });
}

/** Les lignes de la légende sous la carte : la piste, les repères VFR, les tracés lus, les calques de l'aide (avec leurs cases), la planche. La même en
 *  ajustement, où l'on en a le plus besoin : elle reste sous « Annuler », avec l'état choisi avant d'entrer. */
function legendRows() {
  const shown = V.plate,
    tr = shown?.ok && shown.onMap ? V.traces : null;
  const aids = aidsLegend(),
    a = V.aids,
    card = cardOf(V.key);
  // sous un SID, une STAR ou une approche : le calque des procédures reste écrit quand la base n'en a lu aucune (« Lire les cartes » le remplit)
  if (a && card && procKindOf(card) && a.layers.includes('procedures') && !a.procedures.length && !['noPainter', 'unread', 'noAirfield']
    .includes(a.note))
    aids.splice(aids.findIndex(([k]) => k === 'aids') + 1, 0, ['procedures', TXP.legendNoProcs, false, {
      empty: true,
      go: true
    }]);
  // les tracés lus du DESSIN de la carte (l'origine les range, pas le genre), sommets posés à la main compris : un calque à part des aides de la base ; ceux
  // qui sont placés par le calage d'origine le disent (ils ne suivent pas un recalage fait ici)
  const fixed = !!(tr?.reviewed.length || shown?.placed),
    traced = fixed ? ['traces', TXP.legendTraces, shows('traces'), tr?.reviewed.length || shown?.placed ? {
      note: TXP.tracesOrigin
    } : undefined] : tr?.read && !tr.note ? ['traces', TXP.legendNoTraces, false, {
      empty: true
    }] : tr?.lost && !reviewsBusy(tr) ? ['traces', TXP.legendTracesLost, false, {
      empty: true,
      cause: tr.reviewCause?.text
    }] : null;
  return shown?.ok && shown.onMap ? [shown.runway && (shown.heli ? ['heli', TXP.legendHeli] : ['runway', TXP.legendRunway]),
    // aucun seuil dans la base : la ligne reste écrite, éteinte, sans geste (une hélistation a sa propre phrase, sur la position du terrain)
    shown.noThreshold && !shown.runway && card?.kind !== 'VACH' && ['runway', TXP.legendNoRunway, false, {
      empty: true,
      still: true
    }],
    // les repères VFR ont leur case avec les calques de l'aide ; sans l'aide, leur ligne seule reste
    shown.vfr && !aids.some(([k]) => k === 'vfr') && ['vfr', TXP.legendVfr], ...aids, traced, readerRow(tr, card),
    // le cadre rouge n'est dit que s'il est là : un calage jugé faux (un calage bon ne dit rien)
    card?.status === 'refused' && ['frame', TXP.legendFrame],
    ['plate', TXP.legendPlate]
  ].filter(Boolean) : [];
}

/** La ligne de légende des tracés trouvés par le lecteur : allumée avec sa case quand il y en a, éteinte avec sa cause sinon ; rien tant que la réponse n'est pas là, ni tant que
 *  la page redemande à un lanceur occupé (rien n'est dit). L'état se pose sur ce qui est jugé : une ligne par état (« à juger », « jugés bons », « jugés faux »), la pastille est
 *  le trait réellement peint (le style de l'état) ; « relus » reste le mot du lot de l'atelier. */
function readerRow(tr, card) {
  if (tr?.reader === 'ok') {
    const judged = card?.tracks === 'good' || card?.tracks === 'bad' ? card.tracks : '',
      words = {
        good: TXP.legendFoundGood,
        bad: TXP.legendFoundBad
      } [judged] || TXP.legendFound;
    return ['unreviewed', words, shows('unreviewed'), {
      note: TXP.foundFollows,
      look: lookOfJudged(judged)
    }];
  }
  const why = {
    none: TXP.legendNoFound,
    'not-computed': TXP.legendFoundNotKept,
    lost: TXP.legendFoundLost
  } [tr?.reader];
  return why && !readerBusy(tr) ? ['unreviewed', why, false, {
    empty: true,
    cause: tr.cause?.text
  }] : null;
}

/** Les tracés du lecteur ne sont pas venus parce que le lanceur est occupé (la base le dit, ou le cadre d'après sa réponse). */
const readerBusy = tr => tr?.reader === 'busy' || tr?.cause?.kind === 'busy';

/** L'adresse qui ouvre la Carte cadrée sur un terrain ({ lat, lon }), ou '' sans position. */
const mapHref = p => p ? `?app=pilot#maps?view=${[p.lon - .022, p.lat - .015, p.lon + .022, p.lat + .015].map(v => v.toFixed(5)).join(',')}` : '';

/** Une phrase dont « {map} » devient le mot « Carte », en lien quand l'adresse existe. */
const withMap = (s, href) => esc(s).replace('{map}', href ? `<a href="${esc(href)}" data-go-map>${esc(t(TXP.mapWord))}</a>` : esc(t(TXP.mapWord)));

/** Les tracés relus ne sont pas venus parce que le lanceur est occupé : rien n'est dit, la page redemande. */
const reviewsBusy = tr => tr?.lost === 'busy' || tr?.reviewCause?.kind === 'busy';

/** Les lignes de légende de l'aide de calage : seulement ce que la base a donné (les aides et points, les procédures). */
function aidsLegend() {
  const words = {
    vfr: TXP.legendVfr,
    hands: TXP.legendHands,
    aids: TXP.legendAids,
    procedures: TXP.legendProcs,
    airspaces: TXP.legendAirspaces,
    airways: TXP.legendRoutes,
    ground: groundWords()?.name
  };
  const a = V.aids,
    // sous la case des procédures : le choix « De cette carte » | « Toutes » quand l'index en relie à la page ; sinon UNE ligne grise qui dit pourquoi le calque les montre toutes
    rows = layersOf(a).map(([k, on]) => [k, words[k], on, k === 'hands' ? {
      inks: handInks(a)
    } : k !== 'procedures' ? undefined : hasLinked(a) ? on ? {
      choice: true
    } : undefined : {
      note: TXP.legendProcsNone
    }]);
  // le sol que ce poste n'a pas : la ligne reste écrite, éteinte, avec sa cause
  if (a && !a.note && a.layers.includes('ground') && !rows.length) rows.push(['ground', TXP.legendNoGround, false, {
    empty: true,
    map: mapHref(a.place)
  }]);
  return rows;
}

/** Une légende : une ligne par ligne [clé, texte, allumé] ; une ligne qui porte « allumé » (vrai ou faux) est un calque, avec sa case ; rien
 *  quand il n'y a pas de ligne. */
const legendHtml = rows => rows.length ? `<ul class="pl-legend">${rows.map(([k, row, on, more]) => {
  // l'échantillon d'une flèche de main prend l'encre de sa famille (deux familles : moitié l'une, moitié l'autre), jamais un noir posé en dur
  const inks = more?.inks?.length ? more.inks.map(esc) : null,
    paint = inks ? ` style="background:${inks.length > 1 ? `linear-gradient(90deg,${inks[0]} 50%,${inks[1]} 50%)` : inks[0]}"` : '',
    look = more?.look || LOOK[k] || (k === 'frame' ? 'frame' : null),
    mark = `<i data-k="${k}"${paint} aria-hidden="true">${look ? `<canvas data-swatch="${look}"></canvas>` : ''}</i>`;
  // un calque vide que le pilote peut remplir reste écrit, éteint, avec sa cause : il ne se confond ni avec un calque éteint ni avec un défaut
  // éteinte et sans geste (la piste : ce n'est pas un calque, rien n'est à remplir d'ici)
  if (more?.still) return `<li data-empty="${k}">${mark}<span>${esc(t(row))}</span></li>`;
  if (more?.empty) return `<li data-empty="${k}"><input type="checkbox" data-layer="${k}" disabled aria-label="${esc(t(row).replace('{map}', t(TXP.mapWord)))}">${mark}<span>${withMap(t(row), more.map)}${more.go ? ` ${withGo(t(TXP.readGo))}` : ''}${more.cause ? ` <span data-cause>${esc(more.cause)}</span>` : ''}</span></li>`;
  const line = on === undefined ? `<li>${mark}${esc(t(row))}</li>` :
    `<li><label><input type="checkbox" data-layer="${k}" ${on ? 'checked' : ''}>${mark}${esc(t(row))}</label></li>`;
  const choice = more?.choice ? `<li class="pl-sub pl-procmode" role="group" aria-label="${esc(t(TXP.procMode.label))}">${['card', 'all'].map(m => `<button type="button" class="f-btn" data-procmode="${m}" aria-pressed="${getProcMode() === m}">${esc(t(TXP.procMode[m]))}</button>`).join('')}</li>` : '';
  return line + choice + (more?.note ? `<li class="pl-sub"${k === 'procedures' ? ' data-procnone' : ''}>${esc(t(more.note))}</li>` : '');
}).join('')}</ul>` : '';

/** La phrase de l'aide de calage quand il n'y en a pas à montrer (jamais une couche vide et muette). */
function aidsNote(a) {
  return (a?.noPosition && !V.plate?.runway ? `<p class="pl-why" data-aids-position>${esc(t(TXP.noPosition))}</p>` : '') + (a?.note ? `<p class="pl-why" data-aids-note>${esc(t(TXP.aidsNotes[a.note === 'noAirfield' && V.plate?.runway ? 'noAirfieldRunway' : a.note]))}</p>` : '');
}

/** Sous la légende : la phrase des tracés relus quand ils ne sont pas lus (ceux du lecteur le disent sur leur ligne). */
function tracesBlock(tr) {
  // des sommets posés à la main allument le calque : les tracés relus qui manquent se disent alors ici, jamais tus
  const lost = tr?.lost && !reviewsBusy(tr) && V.plate?.placed ? TXP.legendTracesLost : null,
    row = tr?.note ? TXP.traceNotes[tr.note] : lost;
  return row ? `<p class="pl-why" data-traces-note>${esc(t(row))}</p>` : '';
}

/** La carte avec les procédures que l'index relie à sa page (`links`, [{ id, by }], servi par AeroDB : chartQueue({ links: [terrain] }), calée ou non). Une seule
 *  lecture par terrain, gardée pour la visite ; une lecture qui échoue ne garde rien (la carte est alors sans procédure reliée, ce que la légende dit). */
async function withLinks(me, c) {
  const A = me.ctx.aerodb;
  if (Array.isArray(c.links) || !procKindOf(c) || typeof A?.chartQueue !== 'function') return c;
  me.linkRead ??= new Map();
  if (!me.linkRead.has(c.icao)) me.linkRead.set(c.icao, Promise.resolve().then(() => A.chartQueue({
    links: [c.icao]
  })).then(r => new Map((r?.state === 'ok' && Array.isArray(r.cards) ? r.cards : []).filter(x => x?.icao === c.icao && Array.isArray(x
      .links))
    .map(x => [`${x.sha256}:${x.page}`, x.links]))).catch(() => {
    me.linkRead.delete(c.icao);
    return new Map();
  }));
  return {
    ...c,
    links: (await me.linkRead.get(c.icao)).get(`${c.sha256}:${c.page}`) || []
  };
}

/** Lire les tracés de la carte affichée (sa page en cours, pas l'ancienne) et les faire peindre. */
async function loadTraces() {
  const me = V,
    c = cardOf(me.key);
  clearTimeout(me.ask); // la redemande des tracés du lecteur se repose à chaque lecture
  if (!c || !me.plate?.onMap || me.which === 'old') return;
  await placeRead(c);
  if (V !== me || cardOf(me.key) !== c) return;
  // l'aide de calage (les points de la base sous la planche) se lit avec les tracés : un genre qui n'en a pas rend null
  const corners = startGeoref(c)?.georef.corners,
    [data, aids] = await Promise.all([readTraces(me.ctx.aerodb, c), corners ? withLinks(me, c).then(k => readAids(me.ctx.aerodb, k,
      corners)) : null]);
  // les tracés du lecteur ne sont pas venus : la cause est celle du CADRE, d'après la réponse du lanceur que le service a gardée
  if (data.reader === 'lost' && data.answer) data.cause = await Promise.resolve(me.ctx.launcher?.state?.(data.answer)).catch(() => null);
  if (data.lost === 'lost' && data.reviewAnswer) data.reviewCause = await Promise.resolve(me.ctx.launcher?.state?.(data.reviewAnswer))
    .catch(() => null);
  if (V !== me || cardOf(me.key) !== c || !me.plate?.onMap || me.which === 'old') return;
  data.judged = c.tracks || '';
  me.traces = data;
  me.aids = aids;
  me.pane.traces(data);
  me.pane.aids(aids);
  drawSide();
  // six lectures à la fois, ou un lanceur suspendu : la page redemande seule, sans rien dire, une demande à la fois, pour la carte ouverte seulement
  if (readerBusy(data) || reviewsBusy(data)) me.ask = setTimeout(() => V === me && cardOf(me.key) === c && loadTraces(), ASK_AGAIN_MS);
}

/** Le titre et la pastille de la carte choisie, les pas fins, la bascule des pages. */
function drawHead() {
  const c = cardOf(V.key),
    root = $('.pl-root');
  $('[data-empty]').hidden = !!c;
  $('[data-card]').hidden = !c;
  if (!c) return;
  const b = M.badgeOf(c, !!V.adjust);
  put($('[data-head]'), `<h2>${esc(nameOf(c))}</h2><span class="pl-badge" data-tone="${b.tone}">${esc(t(TXP.badges[b.kind] || TXP.badges.pending))}</span>`);
  root.toggleAttribute('data-detail', V.detail);
  const pages = V.pane?.pages();
  if (pages) {
    const two = c.status === 'reissued' && !!c.previous && !V.adjust;
    pages.hidden = !two;
    put(pages, two ? [
        ['old', TXP.oldPage],
        ['new', TXP.newPage]
      ].map(([k, row]) => `<button type="button" class="f-btn" data-which="${k}" aria-pressed="${V.which === k}">${esc(t(row))}</button>`)
      .join('') : '');
  }
}

const draw = () => {
  drawList();
  drawHead();
  drawSide();
};

/** Montrer la planche de la carte choisie (ou son ancienne page), puis redessiner les gestes. */
async function showPlate(keepView = false) {
  const me = V,
    c = cardOf(me.key);
  if (!c) return;
  me.plate = null;
  me.traces = null;
  me.aids = null;
  drawSide();
  // l'échelle du départ lit la piste d'un terrain absent de la base : lue avant de dire si « Caler à la main » est offert
  await placeRead(c);
  if (V !== me || cardOf(me.key) !== c) return;
  const old = me.which === 'old' && c.previous,
    r = await me.pane.show(c, old ? {
      sha256: c.previous.sha256,
      page: c.previous.page,
      georef: c.previous.georef,
      keepView
    } : {
      keepView
    });
  if (V !== me || r.stale || cardOf(me.key) !== c) return;
  me.plate = r;
  me.reread.draw();
  // une page sans boîte est relue à l'ouverture (AeroDB.chartsRetry({ sha256 })), une fois ; un échec attend « Réessayer ». `no-frame` : le PDF a été lu et n'a pas de cadre pour cette page, relire n'y changerait rien
  if (r.noBox && c.cause !== 'no-frame' && !Array.isArray(c.box) && await me.reread.read(c)) return;
  await loadTraces();
}

/** Choisir une carte. `open` : en fenêtre étroite, passer au volet de carte. */
async function select(key, {
  open = true
} = {}) {
  if (V.adjust && !await leaveAdjust()) return;
  const changed = V.key !== key;
  if (changed) {
    V.reread.reset(); // la carte change : l'attente de l'ancienne tombe, sans rien dire
  }
  V.key = key;
  if (open) V.detail = true;
  if (changed) V.which = 'new';
  draw();
  $('.pl-root').toggleAttribute('data-detail', V.detail);
  if (changed || !V.plate) await showPlate();
  else V.pane.resize();
}

/** Le choix a changé (puce, type, recherche) : la carte choisie reste si la liste la montre encore, sinon la première (écran large). */
function reselect() {
  const list = shownList();
  drawList();
  if (list.some(c => M.keyOf(c) === V.key)) return;
  const first = list[0];
  if (first) return select(M.keyOf(first), {
    open: false
  });
  V.key = '';
  draw();
}

/** La réponse d'un geste d'AeroDB (chartVerdict, chartVerdictUndo, chartWithdraw, chartWithdrawUndo : `{ state: 'ok', card, token? }`, `card` nulle si la
 *  page n'existe plus, ou `{ state: 'busy' | 'unavailable' | 'refused', reason? }`) dans la forme que lit l'écran : `{ ok, card, token, reason }`. */
const norm = r => r?.state === 'ok' ? {
  ok: !!r.card,
  card: r.card,
  token: r.token,
  withdrawTo: r.withdrawTo,
  reason: r.card ? undefined : 'unknown'
} : r && Object.hasOwn(r, 'ok') ? r : {
  ok: false,
  reason: r?.state === 'busy' ? 'busy' : r?.state === 'refused' ? r.reason : undefined,
  answer: r?.answer // la réponse du lanceur que le service a gardée (ctx.launcher.state la lit)
};

/** Ce que la note dit d'un verdict enregistré, par sorte : les quatre du calage, les trois des tracés (`tracks-good`, `tracks-bad`, `tracks-withdraw` : le retrait). */
const SAID = {
  good: TXP.noteGood,
  bad: TXP.noteBad,
  manual: TXP.noteManual,
  'not-a-map': TXP.noteNotMap,
  'tracks-good': TXP.noteTracksGood,
  'tracks-bad': TXP.noteTracksBad,
  'tracks-withdraw': TXP.noteWithdrawn
};

/** La phrase de la note d'un verdict enregistré sur la carte `c`. */
const saidOf = (kind, c) => M.fill(t(SAID[kind]), {
  t: nameOf(c),
  v: ''
});

/** Envoie un verdict à AeroDB : celui du calage (`chartVerdict`), ou celui des tracés (`chartTracks`, ou `chartTracksWithdraw` pour `tracks-withdraw`) ; la réponse est dite dans la forme de l'écran (`norm`). */
const sendVerdict = (me, kind, v) => Promise.resolve().then(() => {
  const A = me.ctx.aerodb;
  if (kind === 'tracks-withdraw') return A.chartTracksWithdraw(v);
  return kind.startsWith('tracks-') ? A.chartTracks(v) : A.chartVerdict(v);
}).then(norm).catch(() => null);

/** La carte relue par un verdict remplace l'ancienne. */
function replace(card) {
  const i = V.cards.findIndex(c => M.keyOf(c) === M.keyOf(card));
  if (i >= 0) V.cards[i] = card;
}

/** Un verdict refusé : jamais muet, jamais perdu. La cause est celle du CADRE (ctx.launcher.state, d'après la réponse du lanceur que le service a gardée) : « le lanceur travaille (…) »,
 *  « ne répond pas » (l'injoignable seul), refusé, illisible. Un lanceur OCCUPÉ ne refuse pas pour de bon : le verdict est GARDÉ et renvoyé tout seul quand le poste se libère (la file du
 *  cadre, ctx.launcher.busy.later, comme un dépôt de fichier). Sans réponse du lanceur à lire, ce n'est pas le lanceur : un défaut de la page, dit comme tel. */
async function refusedVerdict(me, r, c, kind, v) {
  const reason = r?.reason;
  // « no-calage » : la page n'a plus le calage que la carte montrait (elle a été relue entre-temps) : la carte est rechargée dans son état vrai, dit une fois
  if (reason === 'changed' || reason === 'unknown' || reason === 'no-calage') return refused('changed');
  const st = r?.answer ? await Promise.resolve(me.ctx.launcher?.state?.(r.answer)).catch(() => null) : null;
  if (V !== me) return;
  if (reason === 'busy' || st?.kind === 'busy') {
    // gardé : « En attente : … » le dit déjà ; la phrase du cadre ne s'ajoute que si elle NOMME le travail en cours (sinon elle répète « En attente »)
    if (holdVerdict(me, c, kind, v)) return st?.named === true && st.text ? note(st.text, 'info', {
      key: NOTE
    }) : undefined;
    return note(t(TXP.writeBusy), 'info', {
      key: NOTE
    });
  }
  // le fichier des verdicts de tracés que le lanceur ne peut pas lire (`unreadable`) est un fichier refusé ; `bad-shape` est la réponse d'AeroDB que l'écran ne peut pas lire
  const tracksFile = reason === 'unreadable' && kind.startsWith('tracks-'),
    said = TXP.verdictRefused[reason === 'bad-shape' ? 'unreadable' : tracksFile ? 'bad-file' : reason];
  if (!said && !st?.text) console.warn('verdict refused with no answer of the launcher to read', reason);
  note(said ? t(said) : st?.text ? `${t(TXP.writeBad)} ${st.text}` : t(TXP.verdictBug), 'warn', {
    key: NOTE
  });
}

/** Garde un verdict que le lanceur occupé a refusé et demande au cadre de le renvoyer dès que le poste est libre (UNE demande par écran : elle rejoue tous les verdicts gardés, dans l'ordre,
 *  un verdict de la même page remplace le précédent). Faux sans file du cadre : le verdict reste refusé, la note le dit. */
function holdVerdict(me, c, kind, v) {
  const busy = me.ctx.launcher?.busy;
  if (typeof busy?.later !== 'function') return false;
  // le calage et les tracés d'une même page sont deux verdicts : l'un ne remplace pas l'autre
  const key = (kind.startsWith('tracks-') ? 'tracks:' : '') + M.keyOf(c);
  me.held = (me.held || []).filter(h => h.key !== key).concat({
    key,
    c,
    kind,
    v
  });
  const n = me.held.length;
  busy.later(n === 1 ? nameOf(c) : M.fill(t(TXP.heldMany), {
    n: M.num(n, lang(), 0)
  }), () => replayHeld(me), {
    key: 'planches-verdicts'
  });
  return true;
}

/** Renvoie les verdicts gardés : chacun s'enregistre comme à son geste ; si le lanceur travaille encore, la demande reste en file (le refus 409 la remet en attente) ; un refus pour de bon est dit. */
async function replayHeld(me) {
  while (V === me && me.held?.length) {
    const h = me.held[0],
      r = await sendVerdict(me, h.kind, h.v);
    if (V !== me) return;
    if (r?.ok === true && r.card) {
      me.held.shift();
      landed(me, h.kind, r.card);
      note(saidOf(h.kind, h.c), 'ok', {
        key: NOTE
      });
      continue;
    }
    const st = r?.answer ? await Promise.resolve(me.ctx.launcher?.state?.(r.answer)).catch(() => null) : null;
    if (V !== me) return;
    if (r?.reason === 'busy' || st?.kind === 'busy') return {
      status: 409,
      reason: 'busy'
    };
    me.held.shift();
    await refusedVerdict(me, r, h.c, h.kind, h.v);
  }
}

/** La carte relue d'un verdict enregistré, rejoué : elle remplace l'ancienne et l'écran se redessine (le verdict des tracés repeint aussi les tracés de la page choisie). */
function landed(me, kind, card) {
  replace(card);
  if (kind.startsWith('tracks-') && me.traces && M.keyOf(card) === me.key) me.traces.judged = card.tracks || '';
  me.ship.refresh();
  draw();
  if (kind.startsWith('tracks-') && M.keyOf(card) === me.key) me.pane?.traces(me.traces);
}

/** Écrire le verdict sur les tracés d'une page ('good' | 'bad'), ou le retirer (`kind` nul) : la carte relue remplace l'ancienne, les tracés sont repeints au style que
 *  dit le verdict, la note le dit, avec « Annuler » (AeroDB ne donne pas de jeton pour les tracés : l'annulation est l'écriture inverse, celle de l'état d'avant). `key` est la
 *  page du verdict (la page choisie par défaut), `undo` dit que c'est l'annulation elle-même (sa note n'en offre pas). Le calage de la carte n'est ni lu ni changé : les deux
 *  verdicts sont indépendants. */
async function tracksVerdict(kind, {
  key = V?.key,
  undo = false
} = {}) {
  const me = V,
    c = cardOf(key);
  if (!c || me.writing) return;
  // `was` : l'état d'avant, ce que l'annulation écrit ; `tour` : le tour des tracés, où la page qui quitte sa puce passe la main à la suivante (comme le tour du calage) ; hors du tour rien n'avance
  const was = c.tracks || null,
    tour = M.isTrackChip(me.chip),
    next = tour && !undo ? M.after(shownList(), key) : null;
  me.writing = true;
  drawSide();
  // `kind` nul : le retrait ; la sorte du verdict (SAID) dit aussi quoi envoyer
  const sort = kind ? `tracks-${kind}` : 'tracks-withdraw',
    v = {
      sha256: c.sha256,
      page: c.page,
      icao: c.icao,
      ...(kind ? {
        verdict: kind,
        // le verdict ne vaut que pour les tracés qu'il a jugés : l'écran envoie l'empreinte des tracés qu'il montre, le lanceur refuse `changed` si la page en a d'autres
        ...(c.tracksPrint ? {
          print: c.tracksPrint
        } : {})
      } : {})
    },
    r = await sendVerdict(me, sort, v);
  if (V !== me) return;
  me.writing = false;
  if (r?.ok !== true || !r.card) {
    drawSide();
    // le même chemin de refus que le calage : gardé et rejoué quand le lanceur est occupé, la cause du lanceur dite
    return refusedVerdict(me, r, c, sort, v);
  }
  landed(me, sort, r.card);
  if (tour && !undo && M.trackChipOf(r.card) !== me.chip) await openNext(me, next);
  if (tour && undo) {
    me.key = ''; // l'annulation ramène la page sous sa puce d'avant : elle redevient la page choisie
    me.plate = null;
    await select(M.keyOf(r.card), {
      open: me.detail
    });
  }
  if (V !== me) return;
  if (undo) return note(M.fill(t(TXP.undone), {
    t: nameOf(r.card)
  }), 'info', {
    key: NOTE
  });
  note(saidOf(sort, r.card), 'ok', {
    key: NOTE,
    at: 'gesture',
    action: {
      label: t(TXP.undo),
      run: () => V === me && tracksVerdict(was, {
        key,
        undo: true
      })
    }
  });
}

/** Ce qu'un verdict refusé dit, jamais muet. */
async function refused(reason) {
  const gone = reason === 'changed' || reason === 'unknown';
  note(t(gone ? TXP.changed : reason === 'busy' ? TXP.writeBusy : TXP.withdrawRefused[reason] ?? TXP.writeBad), 'warn', {
    key: NOTE
  });
  if (gone) await load();
}

/** Écrire un verdict ('good' | 'bad' | 'not-a-map' | 'manual') sur la carte choisie, puis la note avec « Annuler », et ouvrir la carte suivante. */
async function verdict(kind, georef) {
  const me = V,
    c = cardOf(me.key);
  if (!c || me.writing) return;
  const key = me.key,
    next = M.after(shownList(), key);
  me.writing = true;
  drawSide();
  const v = {
      ...M.idOf(c),
      verdict: kind,
      ...(c.print ? {
        print: c.print
      } : {}),
      ...(georef ? {
        georef
      } : {})
    },
    r = await Promise.resolve().then(() => me.ctx.aerodb.chartVerdict(v)).then(norm).catch(() => null);
  if (V !== me) return;
  me.writing = false;
  if (r?.ok !== true || !r.card) {
    drawSide();
    return refusedVerdict(me, r, c, kind, v);
  }
  replace(r.card);
  me.ship.refresh();
  // tout verdict enregistré, le calage à la main compris, fait avancer : la carte quitte sa puce, la suivante s'ouvre ; dans le tour des tracés le calage ne change pas
  // la puce de la carte : elle reste ouverte (son calage vient de changer, la planche est relue)
  if (kind === 'manual') endAdjust();
  await openNext(me, M.isTrackChip(me.chip) ? r.card : next);
  if (V !== me) return;
  note(saidOf(kind, c), 'ok', {
    key: NOTE,
    at: 'gesture', // en bas, près du geste (le mécanisme commun des notes)
    action: {
      label: t(TXP.undo),
      run: () => V === me && undo(r.token)
    }
  });
}

/** Ouvrir `next` (une carte, ou rien : le volet se ferme) après un verdict qui fait quitter sa puce à la carte. */
async function openNext(me, next) {
  me.key = '';
  if (next) return select(M.keyOf(next), {
    open: me.detail
  });
  me.detail = false;
  draw();
  $('.pl-root').removeAttribute('data-detail');
}

/** « Annuler » de la note : la carte revient à son état d'avant et redevient la carte choisie. */
async function undo(token) {
  const me = V,
    r = await Promise.resolve().then(() => me.ctx.aerodb.chartVerdictUndo(token)).then(norm).catch(() => null);
  if (V !== me) return;
  if (r?.ok !== true || !r.card) return refused(r?.reason);
  replace(r.card);
  me.ship.refresh();
  me.chip = M.chipOf(r.card);
  if (M.folded(r.card)) me.open.add(r.card.icao);
  me.key = '';
  me.plate = null;
  await select(M.keyOf(r.card), {
    open: me.detail
  });
  if (V === me) note(M.fill(t(TXP.undone), {
    t: nameOf(r.card)
  }), 'info', {
    key: NOTE
  });
}
/** Le même « Annuler », pour qui a déjà un nom `undo` à lui. */
const undoByToken = token => undo(token);

/** Le calage de départ d'une carte : le sien, ou la planche posée au centre du terrain. */
function startGeoref(c) {
  if (c.georef) return {
    georef: c.georef,
    fromNothing: false
  };
  const place = c.box && startPlace(c);
  if (!place) return null;
  return {
    georef: {
      frame: 'bl',
      box: c.box,
      corners: M.startCorners(c.box, place.at, M.startScale(c))
    },
    fromNothing: true,
    from: place.from
  };
}

/** La position du terrain dans la base, telle que la file la donne, ou null. */
const atBase = icao => {
  const a = V.airfields.find(x => x.icao === icao);
  return Number.isFinite(a?.lat) && Number.isFinite(a?.lon) ? a : null;
};

/** La piste d'un terrain d'après les procédures, lue une fois : `at` (null tant qu'elle n'est pas lue, ou sans piste à dessiner), `read` sa lecture. */
function runwayOf(icao) {
  let r = V.runways.get(icao);
  if (!r) {
    const A = V.ctx.aerodb;
    r = {
      at: null
    };
    r.read = Promise.resolve().then(() => A?.runways?.(icao)).then(M.runwayCentre).catch(() => null).then(at => {
      r.at = at;
    });
    V.runways.set(icao, r);
  }
  return r;
}

/** L'ÉCHELLE du départ d'une page sans calage, la seule : la position du terrain dans la base ; sinon la piste de ses procédures ; sinon le centre de la
 *  vue OUVERTE (le pilote l'a amenée sur le terrain) ; sinon nulle part (aucun lieu inventé : l'ajustement n'est pas proposé, la cause est dite). */
function startPlace(c) {
  const field = atBase(c.icao);
  if (field) return {
    at: field,
    from: 'field'
  };
  const runway = runwayOf(c.icao).at;
  if (runway) return {
    at: runway,
    from: 'runway'
  };
  const view = V.pane?.center?.();
  return view ? {
    at: view,
    from: 'view'
  } : null;
}

/** Ce que l'échelle doit avoir lu avant de répondre pour cette carte. */
const placeRead = c => !c || c.georef || atBase(c.icao) ? null : runwayOf(c.icao).read;

/** « Caler à la main » : la planche posée (au centre du terrain si elle n'avait pas de calage), puis l'ajustement. */
async function byHand() {
  const me = V,
    c = cardOf(me.key);
  await placeRead(c);
  if (V !== me || cardOf(me.key) !== c) return;
  const start = c && startGeoref(c);
  if (!start) return note(t(TXP.plateBad), 'warn', {
    key: NOTE
  });
  if (me.which === 'old') me.which = 'new';
  if (start.fromNothing || !me.plate?.onMap) {
    me.plate = null;
    drawSide();
    const r = await me.pane.show(c, {
      georef: start.georef
    });
    if (V !== me || r.stale) return;
    me.plate = r;
    if (!r.ok) return drawSide();
    await loadTraces();
  } else await showPlate(true);
  if (V !== me || cardOf(me.key) !== c) return;
  const session = me.pane.startAdjust(start.georef, corners => {
    const line = V === me && $('[data-scale]');
    if (line) line.textContent = adjustLine(corners, start.georef.box, t, lang());
  });
  if (!session) return;
  me.adjust = {
    session,
    box: start.georef.box,
    fromNothing: start.fromNothing,
    from: start.from,
    start: JSON.stringify(session.corners())
  };
  me.ctx.unsaved?.(() => moved());
  drawHead();
  drawSide();
  me.pane.resize();
}

/** La planche a-t-elle bougé depuis le début de l'ajustement ? */
const moved = () => !!V?.adjust && JSON.stringify(V.adjust.session.corners()) !== V.adjust.start;

function endAdjust() {
  if (!V.adjust) return;
  V.pane.endAdjust();
  V.adjust = null;
  V.ctx.unsaved?.(null);
}

/** Quitter l'ajustement pour une autre carte : la question du cadre si la planche a bougé. Vrai : on peut partir. */
async function leaveAdjust() {
  const me = V;
  if (moved() && me.ctx.askLeave && !await me.ctx.askLeave()) return false;
  if (V !== me || !me.adjust) return V === me;
  me.adjust.session.cancel();
  endAdjust();
  return true;
}

/** « Annuler » de l'ajustement : la planche revient, la carte aussi à son état d'avant. */
async function cancelAdjust() {
  if (!V.adjust) return;
  const fromNothing = V.adjust.fromNothing;
  V.adjust.session.cancel();
  endAdjust();
  drawHead();
  drawSide();
  if (fromNothing) await showPlate();
  else V.pane.resize();
}

function save() {
  if (!V.adjust) return;
  return verdict('manual', {
    frame: 'bl',
    box: V.adjust.box,
    corners: V.adjust.session.corners()
  });
}

function onClick(e) {
  const b = e.target.closest('button');
  if (!b || b.disabled || !V.el.contains(b)) return;
  const d = b.dataset;
  releaseLine();
  if (d.chip) {
    V.chip = d.chip;
    // entrer dans le tour des tracés coche leur calque (choisir la puce est le geste) ; en sortant il reste coché, rien n'est restauré
    if (M.isTrackChip(d.chip) && !shows('unreviewed')) {
      setLayer('unreviewed', true);
      V.pane?.aids(V.aids);
      drawSide();
    }
    return reselect();
  }
  if (d.key) return select(d.key);
  if (d.hand) { // le lien de la ligne : cette carte s'ouvre, puis son calage à la main (le chemin de `&hand=1`)
    const me = V;
    return select(d.hand, {
      open: true
    }).then(() => V === me && V.key === d.hand ? byHand() : undefined);
  }
  if (d.nogrid) {
    V.open.has(d.nogrid) ? V.open.delete(d.nogrid) : V.open.add(d.nogrid);
    return drawList();
  }
  if ('next' in d) {
    const n = M.after(shownList(), V.key);
    return n && select(M.keyOf(n));
  }
  if ('back' in d) {
    V.detail = false;
    return $('.pl-root').removeAttribute('data-detail');
  }
  if ('tretry' in d) return watchTracks(V);
  if ('retry' in d) return load();
  if ('keptDo' in d) return keptDo();
  if ('againRetry' in d) {
    const c = cardOf(V.key);
    return c && V.reread.read(c, true);
  }
  if ('reloadApp' in d) return window.SogFrame.reloadApp('reload: cartes');
  if (d.gesture === 'good' || d.gesture === 'bad') return verdict(d.gesture);
  if (d.gesture === 'notAMap') return verdict('not-a-map');
  if (d.gesture === 'tracksGood' || d.gesture === 'tracksBad') return tracksVerdict(d.gesture === 'tracksGood' ? 'good' : 'bad');
  if (d.gesture === 'tracksWithdraw') return tracksVerdict(null);
  if (d.gesture === 'withdraw' || d.gesture === 'withdrawUndo') return withdraw(d.gesture === 'withdrawUndo');
  if (d.gesture === 'byHand') return byHand();
  if (d.gesture === 'pass') {
    const n = M.after(shownList(), V.key);
    return n && select(M.keyOf(n));
  }
  if (d.which) {
    V.which = d.which;
    drawHead();
    return showPlate(true);
  }
  // un appui de pointeur a déjà fait son pas (pointerdown : il répète maintenu) ; seule l'activation au clavier (Entrée, Espace) passe ici
  if (d.step) return e.detail === 0 ? V.adjust?.session.step(d.step, e.shiftKey) : undefined;
  if ('save' in d) return save();
  if ('cancel' in d) return cancelAdjust();
}

/** La mise en page de l'écran, une fois la file lue. */
function frame() {
  put($('[data-body]'), `<div class="pl-root">
<section class="pl-list" aria-label="${esc(t(TXP.title))}"><h2>${esc(t(TXP.title))}</h2>
<div class="pl-ship" data-ship hidden></div>
<div class="pl-chips" data-chips role="group" aria-label="${esc(t(TXP.chipsLabel))}"></div>
<div class="pl-chips" data-tchips role="group" aria-label="${esc(t(TXP.tracksChipsLabel))}"></div>
<p class="pl-tpending" id="pl-tpending" data-tpending hidden></p>
<div class="pl-filters"><select data-type aria-label="${esc(t(TXP.typeLabel))}">${Object.keys(M.TYPES).map(k => `<option value="${k}"${V.type === k ? ' selected' : ''}>${esc(t(TXP.types[k]))}</option>`).join('')}</select><input type="search" data-q value="${esc(V.q)}" placeholder="${esc(t(TXP.search))}" aria-label="${esc(t(TXP.search))}" autocomplete="off" spellcheck="false"></div>
<button type="button" class="f-btn pl-next" data-next>${esc(t(TXP.nextOne))}</button><div data-groups></div><div data-kept-wrap></div></section>
<section class="pl-detail"><p class="pl-why" data-empty>${esc(t(TXP.none))}</p><div data-card>
<button type="button" class="f-btn pl-back" data-back><span aria-hidden="true">‹</span> ${esc(t(TXP.title))}</button>
<div class="pl-head" data-head></div><div class="pl-cols"><div><div class="pl-map" data-mapbox></div>
</div>
<div class="pl-side" data-side></div></div></div></section></div>`);
  V.pane = createPane($('[data-mapbox]'), {
    aerodb: V.ctx.aerodb,
    t,
    lang,
    onAidsFailed: () => drawSide()
  });
  window.addEventListener('resize', fitHandLines, {
    signal: V.off.signal
  }); // la place de la ligne change avec la fenêtre
  V.watch = new ResizeObserver(() => V?.pane.resize());
  V.watch.observe($('[data-mapbox]'));
  V.ship = createShip($('[data-ship]'), {
    aerodb: V.ctx.aerodb,
    t,
    lang,
    notify: note,
    reload: load,
    changed: () => V && drawSide(),
    // la cause d'un plan qui ne se lit pas est dite par le cadre, d'après la réponse du lanceur (jamais écrite ici à la main)
    state: res => V?.ctx.launcher?.state?.(res),
    busyLink: () => V?.ctx.launcher?.busy?.link?.() || null,
    cardOf: key => V.cards.find(c => M.keyOf(c) === key) || null,
    cards: () => V.cards,
    signal: V.off.signal
  });
}

/** Ce que le bloc des cartes gardées a besoin de l'écran : les mots, la langue, l'échappement ; `queue` : la file existe (le bloc est alors sous la liste). */
const keptCtx = queue => ({
  t,
  lang,
  TXP,
  esc,
  queue
});

/** Dessine, sous la liste, les cartes du poste pas encore lues (rien quand toutes le sont). */
function drawKept() {
  const el = $('[data-kept-wrap]');
  if (el) put(el, keptHtml(V.kept, keptCtx(true)));
}

/** Le geste des cartes gardées : relancer leur lecture (AeroDB.chartsRetry) ; « occupé » et le reste se disent, jamais muets ; une relance partie relit la file et la liste. */
async function keptDo() {
  const me = V,
    r = await retryKept(me.ctx.aerodb);
  if (V !== me) return;
  if (r.state === 'ok') return load();
  note(t(r.state === 'busy' ? TXP.busy : r.state === 'no-launcher' || r.state === 'paired' ? TXP.launcherOnly : TXP.unavailable),
    'warn', {
      key: 'planches-kept'
    });
}

/** La zone de la ligne : elle est là tant que la lecture dure ; la lecture finie, elle GARDE sa hauteur (vide) jusqu'au premier geste du pilote (`releaseLine`) : rien ne bouge sous le doigt
 *  qui vise une carte, et pas de vide permanent sur un téléphone. */
function drawLine() {
  put($('[data-tpending]'), V.pend ? pendingHtml() : '');
  $('[data-tpending]').hidden = !V.pend && !V.hold;
}

/** Le premier geste du pilote (une puce, un filtre, une carte, un verdict, « Réessayer ») referme la zone vide de la ligne. */
function releaseLine() {
  if (!V.hold) return;
  V.hold = false;
  drawLine();
}

/** La ligne des tracés en cours de lecture : leur nombre (qui baisse à chaque réponse), ou, quand il ne baisse plus, la cause en teinte d'avertissement et « Réessayer ». */
function pendingHtml() {
  const one = V.pend === 1,
    text = M.fill(t(V.stuck ? (one ? TXP.tracksStuckOne : TXP.tracksStuckMany) : one ? TXP.tracksPendingOne : TXP.tracksPendingMany), {
      n: M.num(V.pend, lang(), 0)
    });
  return `<span${V.stuck ? ' data-stuck' : ''}>${esc(text)}</span>${V.stuck ? `<button type="button" class="f-btn" data-tretry>${esc(t(TXP.retry))}</button>` : ''}`;
}

/** La redemande des tracés pendant que le lanceur les lit, un budget de temps par réponse : une seule suite à la fois (`gen`), la liste, la carte ouverte et le défilement ne sont pas touchés (seules les puces
 *  et leur ligne se redessinent) ; le nombre baisse, ou deux réponses de suite sans baisse arrêtent la boucle et le disent. Elle s'arrête quand l'écran est quitté. */
function watchTracks(me) {
  clearTimeout(me.tw);
  me.tgen = (me.tgen || 0) + 1;
  me.stuck = false;
  me.flat = 0;
  if (V === me) drawList();
  if (me.pend) me.tw = setTimeout(() => askTracks(me, me.tgen), TRACKS_AGAIN_MS);
}
async function askTracks(me, gen) {
  if (V !== me || me.tgen !== gen || !me.pend) return;
  const r = await Promise.resolve().then(() => me.ctx.aerodb.chartQueue()).catch(() => null);
  if (V !== me || me.tgen !== gen) return;
  // une réponse qui n'est pas « ok » ne fait pas baisser le compte : elle compte comme un pas sans progrès
  const n = r?.state === 'ok' && Array.isArray(r.cards) ? (Number.isInteger(r.tracksPending) ? r.tracksPending : 0) : me.pend;
  if (n === 0) {
    // tout est lu : les trois comptes d'un coup ; seuls les faits des tracés entrent (trouvés, empreinte, verdict qui s'applique ou qui ne vaut plus : un mot dont le fichier n'était pas
    // lu ne laissait aucun champ) ; la liste, un verdict écrit entre-temps et la carte ouverte restent tels quels
    for (const f of r.cards) {
      const c = cardOf(M.keyOf(f));
      if (!c || c.drawing || f.tracksFound !== true && !f.tracksWas) continue;
      if (f.tracksFound === true) Object.assign(c, {
        tracksFound: true,
        tracksPrint: f.tracksPrint
      });
      if (c.tracks) continue;
      for (const k of ['tracks', 'tracksWas', 'tracksWhy'])
        if (f[k]) c[k] = f[k];
    }
    me.pend = 0;
    me.hold = true; // la zone de la ligne reste jusqu'au premier geste du pilote
    return drawList();
  }
  me.flat = n < me.pend ? 0 : me.flat + 1;
  me.pend = n;
  me.stuck = me.flat >= 2;
  drawList();
  if (!me.stuck) me.tw = setTimeout(() => askTracks(me, gen), TRACKS_AGAIN_MS);
}

/** Lire la file (chartQueue) ; un état qui n'est pas « ok » est dit en clair, avec « Réessayer » quand cela peut changer. */
async function load() {
  const me = V,
    A = me.ctx.aerodb,
    state = (key, retry) => {
      me.pane?.destroy();
      me.pane = null;
      me.watch?.disconnect();
      // des versions mêlées : le geste est de recharger l'application, et de le signaler si cela ne suffit pas
      const reload = key === 'versionMismatch' ? `<button type="button" class="f-btn primary" data-reload-app>${esc(t(TXP.reload))}</button><p class="pl-why">${esc(t(TXP.reloadStill))}</p>` : '';
      put($('[data-body]'), `<p class="pl-state" role="status">${withGo(t(TXP[key]))}</p>${reload}${retry ? `<button type="button" class="f-btn" data-retry>${esc(t(TXP.retry))}</button>` : ''}`);
    };
  // sans la file, rien d'autre à montrer : au poste du lanceur c'est que l'API chargée est plus ancienne que la page, ailleurs on dit où aller
  if (typeof A?.chartQueue !== 'function') return state(['up', 'down'].includes(me.ctx.launcherState?.()) ? 'versionMismatch' :
    'launcherOnly',
    false);
  if (!me.pane) put($('[data-body]'), `<p class="pl-state" role="status">${esc(t(TXP.reading))}</p>`);
  const r = await Promise.resolve().then(() => A.chartQueue()).catch(() => null);
  if (V !== me) return;
  if (r?.state !== 'ok' || !Array.isArray(r.cards)) {
    const s = r?.state;
    // la file absente : si la lecture des cartes de ce poste tourne, c'est ce que l'écran dit (le signal de la Carte : chartsLocal().reading), sans geste à faire
    // la file absente : le poste n'a lu aucune carte. Ce qui est gardé et pas lu se dit avec sa cause (la liste commune des trois écrans), un poste sans carte dit où en ouvrir une ;
    // jamais « lancez Lire les cartes » : une carte ouverte est lue tout de suite
    if (s === 'absent') {
      const data = await readKept(A);
      if (V !== me) return;
      if (!data.local) return state('unavailable', true);
      me.pane?.destroy();
      me.pane = null;
      me.watch?.disconnect();
      return put($('[data-body]'), keptHtml(data, keptCtx(false)));
    }
    return state(s === 'busy' ? 'busy' : s === 'no-launcher' || s === 'paired' ? 'launcherOnly' :
      'unavailable', s === 'busy' || s === 'unavailable' || s === 'refused' || !s);
  }
  me.cards = r.cards;
  me.airfields = Array.isArray(r.airfields) ? r.airfields : [];
  // les tracés que le lanceur n'a pas fini de lire : les puces des tracés attendent (une carte sans `tracksFound` ne veut dire « sans tracés » que quand ce compte est absent)
  me.pend = Number.isInteger(r.tracksPending) ? r.tracksPending : 0;
  me.hold = false;
  if (me.pend && M.isTrackChip(me.chip)) me.chip = 'pending';
  // des cartes écartées par le contrôle de la file (`cardsDropped`) : dit en une ligne, la file n'est jamais vide et muette
  if (Number.isInteger(r.cardsDropped) && r.cardsDropped > 0) note(M.fill(t(r.cardsDropped === 1 ? TXP.droppedOne : TXP.droppedMany), {
    n: M.num(r.cardsDropped, lang(), 0)
  }), 'warn', {
    key: 'planches-dropped'
  });
  // à l'ouverture seulement (aucun saut ensuite : c'est le pilote qui change de puce) : la première puce qui n'est pas vide, « À vérifier » puis « Non calées »
  if (!me.pane && !me.want) {
    const n = M.counts(me.cards, filters());
    me.chip = ['pending', 'uncalibrated'].find(k => n[k] > 0) || 'pending';
  }
  if (!me.pane) frame();
  watchTracks(me); // la redemande des tracés pas encore lus (rien à faire quand le lanceur les a tous lus)
  me.ship.refresh();
  me.kept = await readKept(A);
  if (V !== me) return;
  drawKept();
  let handKey = ''; // la carte que l'adresse a fait choisir, si elle est à ouvrir à la main
  if (me.linked) {
    // l'adresse désignait une carte (le lien de la Carte) : sa puce, son terrain et elle-même, y compris sous « Vérifiées » ou « Refusées » ;
    // absente de la file : le terrain filtré, sa première puce non vide et UNE note qui le dit (jamais une liste vide sans phrase)
    const w = me.want ? cardOf(me.want) : null,
      mine = me.cards.filter(c => c.icao === me.q);
    me.linked = false;
    if (w) {
      me.chip = M.chipOf(w);
      me.key = M.keyOf(w);
      if (me.hand) handKey = me.key;
      me.detail = true;
      if (M.folded(w)) me.open.add(w.icao);
    } else {
      const n = M.counts(mine);
      me.chip = M.CHIPS.find(k => n[k] > 0) || 'pending';
      if (!M.CHIPS.some(k => n[k] > 0) && mine.length) me.open.add(me.q);
      if (me.want) note(M.fill(t(mine.length ? TXP.notInQueue : TXP.notInQueueNone), {
        a: me.q
      }), 'info', {
        key: NOTE
      });
    }
    me.want = '';
  } else me.hand = false; // l'adresse ne désignait pas de carte du lien : rien à ouvrir à la main
  const list = shownList(),
    kept = list.some(c => M.keyOf(c) === me.key) ? me.key : list[0] ? M.keyOf(list[0]) : '';
  me.key = '';
  me.plate = null;
  if (kept) await select(kept, {
    open: me.detail
  });
  else draw();
  // l'adresse demandait le calage à la main de CETTE carte : il s'ouvre une fois, si la carte l'offre et si c'est bien elle qui est choisie
  const byHandNow = me.hand && V === me && me.key === handKey && M.gesturesOf(cardOf(me.key) || {}).includes('byHand');
  me.hand = false;
  if (byHandNow) await byHand();
}

/** Le vol en cours du pilote (pour mettre ses terrains en tête) : lu du document du poste, rien n'en est écrit. */
async function flightOf(ctx) {
  const tri = ctx.identity?.trigram;
  if (!tri) return null;
  const f = await Promise.resolve().then(() => ctx.data.get(`pilot/${tri}/current_flight.json`)).catch(() => null);
  return f?.route ? {
    dep: String(f.route.dep || ''),
    arr: String(f.route.arr || '')
  } : null;
}

/** Ce que l'adresse désigne : `&icao=LFXA` (le terrain filtré) et, avec `&sha=<64 hex>` et `&page=2` (1 par défaut), la carte choisie (`&drawing=plan` : le plan du terrain de cette page ; `&hand=1` : ouverte en calage à la main). Une valeur qui n'a
 *  pas la forme attendue est ignorée sans un mot (l'adresse n'est pas une donnée fiable) ; une carte qui n'est plus dans la file laisse la page sur le terrain. */
function wantOf(query) {
  const icao = String(query?.icao ?? '').toUpperCase(),
    sha = String(query?.sha ?? '').toLowerCase(),
    page = query?.page === undefined ? 1 : Number(query.page),
    plan = query?.drawing === 'plan' ? ':plan' : '';
  if (!/^[A-Z0-9]{2,5}$/.test(icao)) return {
    icao: '',
    key: '',
    hand: false
  };
  const key = /^[0-9a-f]{64}$/.test(sha) && Number.isInteger(page) && page >= 1 && page <= 2000 ? `${sha}:${page}:${icao}${plan}` : '';
  return {
    icao,
    key,
    hand: !!key && query?.hand === '1' // le calage à la main ne s'ouvre que sur UNE carte désignée, jamais sur un terrain seul
  };
}

/** Monter l'écran dans `el` (module.js le fait pour #data?view=planches). */
export async function mountPlanches(el, ctx) {
  const want = wantOf(ctx.query);
  el.innerHTML = `<style>${STYLE}${SHIP_STYLE}</style><div data-planches><h1 class="f-sr">${esc(ctx.t(TXP.title))}</h1><div data-body></div></div>`;
  const off = new AbortController();
  V = {
    el,
    ctx,
    off,
    cards: [],
    airfields: [],
    runways: new Map(), // la piste (procédures) des terrains absents de la base, lue une fois
    kept: null, // les cartes gardées sur ce poste et pas lues (readKept)
    flight: null,
    chip: 'pending',
    type: 'all',
    q: want.icao, // le terrain de l'adresse (&icao=), dans le champ de recherche
    want: want.key, // la carte de l'adresse (&sha=&page=), choisie à la première lecture de la file
    hand: want.hand, // `&hand=1` : une fois choisie, la carte s'ouvre en calage à la main (une seule fois, à l'ouverture)
    linked: !!want.icao, // l'adresse désigne un terrain : la première lecture de la file s'y place
    open: new Set(),
    key: '',
    detail: false,
    which: 'new',
    plate: null, // ce que le volet de carte a affiché : { ok, onMap, runway, vfr }
    traces: null, // les tracés lus pour la planche affichée : { note, candidates, reviewed }
    aids: null, // l'aide de calage lue pour elle : { navaids, points, procedures, note } (null : ce genre n'en a pas)
    adjust: null,
    writing: false,
    pane: null,
    watch: null
  };
  // la relecture d'une carte sans boîte : son état est à elle (planches_reread.js), l'écran lui prête ses mots, sa carte et son redessin
  V.reread = createReread(V, {
    current: () => V,
    card: cardOf,
    redraw: drawSide,
    reload: load,
    node: () => $('[data-msg]'),
    t,
    TXP,
    M
  });
  const me = V,
    opt = {
      signal: off.signal
    };
  el.addEventListener('click', e => V === me && onClick(e), opt);
  // un bouton de pas vaut exactement sa touche : un appui fait un pas (Maj : dix fois plus), maintenu il répète
  let repeat = null;
  const stopRepeat = () => {
    clearTimeout(repeat?.wait);
    clearInterval(repeat?.tick);
    repeat = null;
  };
  el.addEventListener('pointerdown', e => {
    const b = V === me && e.button === 0 ? e.target.closest?.('[data-step]') : null;
    if (!b || b.disabled) return;
    stopRepeat();
    const kind = b.dataset.step,
      big = e.shiftKey,
      once = () => V === me && V.adjust?.session.step(kind, big);
    once();
    repeat = {
      wait: setTimeout(() => {
        repeat.tick = setInterval(once, REPEAT_MS);
      }, REPEAT_DELAY)
    };
  }, opt);
  document.addEventListener('pointerup', stopRepeat, opt);
  document.addEventListener('pointercancel', stopRepeat, opt);
  globalThis.addEventListener('blur', stopRepeat, opt);
  opt.signal.addEventListener('abort', stopRepeat);
  el.addEventListener('input', e => {
    if (V !== me || !e.target.matches('[data-q]')) return;
    me.q = e.target.value;
    releaseLine();
    reselect();
  }, opt);
  el.addEventListener('change', e => {
    // la case d'un calque de l'aide de calage : la planche est repeinte, la légende garde son état
    if (V === me && e.target.matches('[data-layer]')) {
      setLayer(e.target.dataset.layer, e.target.checked);
      me.pane?.aids(me.aids); // repeint les tracés, et montre ou cache les repères et les sommets
      if (e.target.dataset.layer === 'unreviewed') drawTracksBlock();
      return;
    }
    if (V !== me || !e.target.matches('[data-type]')) return;
    me.type = e.target.value;
    releaseLine();
    reselect();
  }, opt);
  // le choix « De cette carte » | « Toutes » sous la case des procédures : la planche est repeinte, la légende garde sa place
  el.addEventListener('click', e => {
    const b = V === me && e.target.closest?.('[data-procmode]');
    if (!b) return;
    setProcMode(b.dataset.procmode);
    me.pane?.aids(me.aids);
    drawSide();
  }, opt);
  me.flight = await flightOf(ctx);
  if (V === me) await load();
}

/** Démonter : la carte, les écouteurs, la note « Annuler ». */
export function unmountPlanches() {
  if (!V) return;
  V.off.abort();
  clearTimeout(V.tw); // la redemande des tracés s'arrête avec l'écran
  V.watch?.disconnect();
  V.pane?.destroy();
  V.ctx.dismissNote?.(NOTE);
  V = null;
}
