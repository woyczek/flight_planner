// V3 data — l'écran en lecture seule (SPEC § 11) : l'en-tête, la couverture et ses États, les lignes des groupes, le journal, la lecture de ce qu'aerodb publie (load) et le dessin d'ensemble (render).
// Ne lance aucune opération et ne dessine pas les panneaux de jeux (panels.js).
import * as M from './model.js';
import {
  corrAfterDraw
} from './corrections.js';
import {
  watchHatch
} from './hatch.js';
import {
  TX
} from './texts.js';
import {
  fold as foldTag
} from '../../frame/lib/fold.js';
import {
  keepScroll
} from '../../frame/lib/dom.js'; // un rendu ne bouge ni le défilement ni la frappe
import {
  fmtDateZ
} from '../../frame/lib/time.js'; // heures en UTC (« 16:30Z »)
import {
  rectRedraw
} from './select.js'; // le rectangle de sélection en cours revient avec la carte redessinée
import {
  ask,
  catSource,
  count,
  COVERAGE,
  dateWords,
  esc,
  frozen,
  JOURNAL,
  kind,
  lang,
  li,
  PERSONAL,
  PERSONAL_ROUTE,
  S,
  tt,
  STATUS_LAST,
  VERBS_ROUTE
} from './state.js';
import {
  chap
} from './chapters.js'; // le niveau de chaque chapitre : meta.js (LEVELS), rien n'est dessiné au-dessus du niveau de la page
import {
  refreshStatus,
  seedStatus
} from './status.js';
import {
  pdfLibsHtml
} from './setstate.js';
import {
  showZone,
  wantZone
} from './update.js';
import {
  readWorld,
  worldRowHtml
} from './world.js';
import {
  hydroRowHtml,
  readHydro
} from './hydro.js';
import {
  readScoop,
  scoopRowHtml
} from './scoop.js';
import {
  covTableHtml
} from './covtable.js';
import {
  packsHtml,
  syncPackSwitches
} from './packs.js';
import {
  readRouteState,
  routeRowHtml,
  showRoute,
  wantRoute
} from './route.js';
import {
  engineChapter
} from './engine.js'; // le pli « Moteur de route », sous la ligne Route
import {
  chartsFoldNeed,
  showCharts,
  wantCharts
} from './charts.js';
import {
  itemName,
  panelsHtml,
  summary
} from './panels.js';
import {
  attachMaps
} from './zonemap.js';
import {
  readStatus,
  renderPublish
} from './publish.js';
import {
  chainName,
  hasRepo,
  rowsState,
  setRunning,
  setStateOf,
  todoCountOf
} from './chain.js';
import {
  launcherSetState
} from './setstate.js';
import {
  inventoryHtml
} from './inventory.js';
import {
  afterDraw,
  datasetUseful,
  forgetReads,
  shortDate
} from './countries.js';

// couleur d'un État → data-kind du point du cadre (.f-dot) ; statut d'une source du catalogue → data-kind du badge (.f-badge)
const LEVEL_KIND = {
  green: 'ok',
  orange: 'warn',
  red: 'err'
};
const STATUS_KIND = {
  used: 'ok',
  candidate: 'accent',
  abandoned: ''
};
// mise en page propre au module, aux jetons du cadre
export const STYLE = `
[data-module="data"] .d-sum{flex:1;min-width:0;display:grid;gap:2px}
[data-module="data"] .d-sum>b{overflow-wrap:anywhere}
[data-module="data"] .d-states{list-style:none;margin:0 0 8px;padding:0;display:grid;gap:6px}
[data-module="data"] .d-states li{display:flex;gap:8px;align-items:baseline;overflow-wrap:anywhere}
[data-module="data"] .d-states .f-dot{flex:none}
[data-module="data"] .d-zones{margin:0;padding-left:1.1em}
[data-module="data"] .d-url{overflow-wrap:anywhere}
[data-module="data"] details.d-more{margin-top:8px}
[data-module="data"] .f-group>.f-card{margin-top:var(--sog-gap-s)}
[data-module="data"] [data-data-head] p{margin:2px 0}
[data-module="data"] [data-data-head] p[data-newer][hidden]{display:none}
[data-module="data"] [data-build] h2,[data-module="data"] [data-build] h3{margin:8px 0 4px}
[data-module="data"] .d-choice{min-width:0}
[data-module="data"] .d-opts{display:grid;gap:0}
[data-module="data"] .d-packs{list-style:none;margin:0 0 8px;padding:0;display:grid;gap:6px}
[data-module="data"] .d-packs li{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:center;overflow-wrap:anywhere}
[data-module="data"] .d-packs button{min-height:var(--sog-touch)}
[data-module="data"] .d-packs[hidden],[data-module="data"] [data-pack-themes-box][hidden]{display:none}
[data-module="data"] details.d-pack{width:100%}
[data-module="data"] details.d-pack>.d-opts{margin:4px 0}
[data-module="data"] details.d-pack>.d-opts>.d-zrow:not(:first-child){padding-left:24px}
[data-module="data"] .d-choice [data-packs] details.d-pack-countries>.d-opts{max-height:min(40vh,260px);overflow-y:auto}
[data-module="data"] details.d-pack-countries>.d-opts>.d-zrow{padding-left:28px}
[data-module="data"] details.d-pack>summary.d-packline,[data-module="data"] details.d-pack>summary{min-height:var(--sog-touch);display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;cursor:pointer}
[data-module="data"] details.d-packs-fold>summary{min-height:var(--sog-touch);display:flex;align-items:center;cursor:pointer}
[data-module="data"] details.d-packs-fold>summary h3{margin:0}
[data-module="data"] [data-zones-title]{scroll-margin-top:72px}
[data-module="data"] .d-packname{flex:1 1 9em;min-width:0}
[data-module="data"] .d-switch{min-height:var(--sog-touch)}
[data-module="data"] .d-link{background:none;border:0;padding:0 4px;margin-left:auto;font-size:.875em;color:var(--sog-accent,currentColor);text-decoration:underline;cursor:pointer;min-height:var(--sog-touch)}
[data-module="data"] .d-link[disabled]{color:inherit;opacity:.5;cursor:default;text-decoration:none}
[data-module="data"] .d-old{display:inline-flex;align-items:center;min-height:var(--sog-touch);color:var(--sog-accent,currentColor)}
[data-module="data"] .d-choice>h4[data-zones-title]{margin:12px 0 4px;font-size:1rem}
[data-module="data"] .d-tabs{display:flex;gap:8px;margin:0 0 8px}
[data-module="data"] .d-tabs button{min-height:var(--sog-touch)}
[data-module="data"] .d-tabs button[aria-pressed="true"]{font-weight:600;outline:2px solid var(--sog-accent);outline-offset:-2px}
[data-module="data"] .d-zrow{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;column-gap:8px;border-bottom:1px solid var(--sog-line,transparent)}
[data-module="data"] .d-st{display:inline-flex;align-items:center;justify-content:flex-end;gap:6px;min-height:var(--sog-touch);padding:0 4px;border:0;background:none;color:inherit;font:inherit;font-size:var(--sog-size-s);white-space:nowrap}
[data-module="data"] button.d-st{cursor:pointer;text-decoration:underline dotted}
[data-module="data"] .d-whyhint{display:inline-flex;align-items:center;gap:4px;color:var(--sog-muted);font-size:var(--sog-size-xs,var(--sog-size-s));text-decoration:none}
[data-module="data"] .d-chev{width:0;height:0;border-left:4px solid transparent;border-right:4px solid transparent;border-top:5px solid currentColor;transition:transform .15s}
[data-module="data"] button.d-st[aria-expanded=true] .d-chev{transform:rotate(180deg)}
[data-module="data"] .d-zwhy{grid-column:1/-1;margin:0 0 4px 28px}
[data-module="data"] .d-zmsg{grid-column:1/-1;margin:0 0 4px 28px}
[data-module="data"] .d-zmsg p{margin:2px 0}
[data-module="data"] .d-collect .d-zmsg{margin:6px 0 0}
[data-module="data"] .d-collect .d-crefused{margin:4px 0 0;padding-left:18px}
/* le bilan en une ligne et l'action sur la ligne d'une zone (SOG-0180) : chaque nombre est un bouton, « Prendre le fichier » et « Réessayer » sont sur la ligne de leur zone */
[data-module="data"] details.d-covtable{margin:12px 0}
[data-module="data"] details.d-covtable>summary{min-height:var(--sog-touch);display:flex;align-items:center;cursor:pointer;font-weight:600}
[data-module="data"] .d-covscroll{overflow-x:auto}
[data-module="data"] .d-covtab{width:100%;border-collapse:collapse;font-size:var(--sog-size-xs)}
[data-module="data"] .d-covtab th,[data-module="data"] .d-covtab td{padding:2px 2px;text-align:right;white-space:nowrap;border-bottom:1px solid var(--sog-line,transparent)}
[data-module="data"] .d-covtab thead th{padding:0}
[data-module="data"] .d-covtab th:first-child,[data-module="data"] .d-covtab thead th:first-child{text-align:left}
[data-module="data"] .d-covtab tbody button,[data-module="data"] .d-covlist>li>button{min-height:var(--sog-touch);padding:0 2px;border:0;background:none;color:inherit;font:inherit;cursor:pointer;text-align:left;font-weight:600;text-decoration:underline dotted}
[data-module="data"] .d-covtab td[data-n="0"]{color:var(--sog-muted)}
[data-module="data"] .d-covdl{display:grid;grid-template-columns:auto 1fr;gap:2px 12px;margin:4px 0 8px;text-align:left;white-space:normal}
[data-module="data"] .d-covdl dd{margin:0}
[data-module="data"] .d-covsrc{margin:0;padding-left:16px}
[data-module="data"] .d-covlist{list-style:none;margin:0;padding:0}
[data-module="data"] .d-covlist>li{padding:2px 0 6px;border-bottom:1px solid var(--sog-border)}
[data-module="data"] .d-covnums{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:2px 8px;margin:0}
[data-module="data"] .d-covnums dt{color:var(--sog-muted);font-size:var(--sog-size-xs)}
[data-module="data"] .d-covnums dd{margin:0;font-variant-numeric:tabular-nums}
[data-module="data"] .d-covnums dd[data-n="0"]{color:var(--sog-muted)}
@media (pointer:fine){[data-module="data"] .d-covtab tbody button,[data-module="data"] .d-covlist>li>button{min-height:32px}}
[data-module="data"] .d-zsteps{grid-column:1/-1;margin:0 0 6px 28px;padding-left:20px;font-size:var(--sog-size-s)}
[data-module="data"] .d-zsteps li{min-height:0;margin:2px 0}
[data-module="data"] .d-zup{grid-column:1/-1;margin:0 0 4px 28px;display:flex;flex-wrap:wrap;gap:4px 8px;align-items:center}
[data-module="data"] .d-zup progress{width:min(100%,220px)}
[data-module="data"] .d-zup button{min-height:var(--sog-touch)}
[data-module="data"] .d-statehead{margin:4px 0 4px}
[data-module="data"] .d-statehead [data-state-sentence]{margin:0 0 4px;line-height:1.3}
[data-module="data"] .d-statehead [data-filter]{min-height:var(--sog-touch);padding:0 8px;margin:2px 0}
[data-module="data"] .d-statehead [data-filter][aria-expanded="true"]{font-weight:600;outline:2px solid var(--sog-accent);outline-offset:-2px}
[data-module="data"] .d-statezones{list-style:none;margin:4px 0 8px;padding:0}
[data-module="data"] .d-statehead p{margin:4px 0}
[data-module="data"] .d-zact{grid-column:1/-1;margin:0 0 4px 28px;display:flex;flex-wrap:wrap;gap:4px 8px;align-items:center}
[data-module="data"] .d-zact button{min-height:var(--sog-touch)}
[data-module="data"] .d-zact .d-link{margin-left:0;padding:0 4px}
[data-module="data"] .d-zalt{margin-top:-6px}
@media (pointer:fine){[data-module="data"] .d-statehead [data-filter],[data-module="data"] .d-zact button{min-height:32px}}
[data-module="data"] .d-opt{display:flex;gap:8px;align-items:center;min-height:var(--sog-touch);overflow-wrap:anywhere}
/* au pointeur fin (souris) une ligne de liste est une ligne de texte, pas une cible de doigt : 32 px ; au doigt, 44 px (SOG-0168) */
@media (pointer:fine){[data-module="data"] .d-opt{min-height:32px}[data-module="data"] .d-zrow{min-height:32px}}
[data-module="data"] .d-opt input{flex:none;width:20px;height:20px;margin:0}
[data-module="data"] .d-pers p{margin:0 0 4px 28px}
[data-module="data"] [data-build] [data-verb],[data-module="data"] [data-set-panel] [data-verb]{min-height:var(--sog-touch);min-width:var(--sog-touch, 44px)}
[data-module="data"] [data-build] [data-reason],[data-module="data"] [data-set-panel] [data-reason]{margin:6px 0 0}
[data-module="data"] [data-set-panel] h2,[data-module="data"] [data-set-panel] h3{margin:8px 0 4px}
[data-module="data"] .d-codes{display:grid;gap:4px;margin:4px 0}
[data-module="data"] .d-codes input{min-height:var(--sog-touch);max-width:100%;box-sizing:border-box;text-transform:uppercase}
[data-module="data"] .d-xplane{display:grid;gap:4px;margin:8px 0 0}
[data-module="data"] .d-xplane p{margin:0}
[data-module="data"] .d-xplane label{display:grid;gap:4px}
[data-module="data"] .d-xplane input{min-height:var(--sog-touch);max-width:100%;box-sizing:border-box}
[data-module="data"] .d-xplane .d-verbs{margin:2px 0 0}
[data-module="data"] .d-verbs{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 0}
[data-module="data"] .d-charts{margin:1em 0}
[data-module="data"] .d-charts>p:first-child{margin:0}
[data-module="data"] .d-charts>p[data-review-text]{margin-bottom:0}
[data-module="data"] .d-cache-row{display:flex;gap:.8em;align-items:center;justify-content:space-between}
[data-module="data"] .d-cache-sum{flex:1;min-width:0;display:flex;align-items:center;text-align:left;font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer}
[data-module="data"] .d-cache-sum .d-chev{flex:none;width:7px;height:7px;border:solid currentColor;border-width:0 2px 2px 0;transform:rotate(-45deg);margin:0 8px 0 2px}
[data-module="data"] .d-cache-sum[aria-expanded=true] .d-chev{transform:rotate(45deg)}
[data-module="data"] .d-cache-fold{margin:.4em 0 0 1.5em}
[data-module="data"] .d-cache-fold label{display:flex;gap:.5em;align-items:center}
[data-module="data"] .d-cache-fold input[type=number]{width:6em;flex:none}
[data-module="data"] .d-cache-fold .d-warn{color:var(--sog-warn);font-weight:600}
[data-module="data"] details.d-moreverbs{flex:1 1 auto}
[data-module="data"] details.d-moreverbs>summary{cursor:pointer;min-height:var(--sog-touch, 44px);display:inline-flex;align-items:center;padding:0 12px}
[data-module="data"] details.d-moreverbs>.d-verbs{margin-top:4px}
[data-module="data"] .d-sl{list-style:none;margin:2px 0 4px;padding:0;display:grid;gap:2px}
[data-module="data"] .d-sl li{overflow-wrap:anywhere}
[data-module="data"] .d-zl>li>div{min-width:0}
[data-module="data"] .d-manual{margin:6px 0 0;padding-left:1.1em}
[data-module="data"] .d-manual li{overflow-wrap:anywhere}
[data-module="data"] .d-run{margin-top:10px;display:grid;gap:6px}
[data-module="data"] .d-runhead{display:flex;flex-wrap:wrap;gap:4px 12px;align-items:baseline}
[data-module="data"] .d-busy{margin-top:10px;display:grid;gap:6px;padding:8px 10px;border:1px solid var(--sog-border)}
[data-module="data"] .d-busy p{margin:0}
[data-module="data"] .d-busy[data-alive=stuck],[data-module="data"] .d-busy[data-alive=gone]{border-color:var(--sog-warn)}
[data-module="data"] .d-busy [data-busy-act]{min-height:var(--sog-touch);min-width:var(--sog-touch, 44px)}
[data-module="data"] .d-bar{height:10px;border:1px solid var(--sog-border);background:var(--sog-surface);overflow:hidden}
[data-module="data"] .d-bar>i{display:block;height:100%;background:var(--sog-accent);transition:width .3s}
[data-module="data"] .d-bar[data-indeterminate]>i{width:30%;animation:d-slide 1.2s linear infinite}
@keyframes d-slide{from{margin-left:-30%}to{margin-left:100%}}
[data-module="data"] .d-zl{list-style:none;margin:0;padding:0;display:grid;gap:4px}
[data-module="data"] .d-zl li{display:flex;gap:8px;align-items:baseline;overflow-wrap:anywhere}
[data-module="data"] .d-zl .f-dot{flex:none}
[data-module="data"] [data-publish] h2{margin:8px 0 4px}
[data-module="data"] [data-publish] p{margin:2px 0}
[data-module="data"] [data-publish] [data-verb]{min-height:var(--sog-touch);min-width:var(--sog-touch, 44px);margin-top:6px}
[data-module="data"] [data-publish] [data-reason]{margin:6px 0 0}
[data-module="data"] [data-publish] [data-publishing]{margin-top:10px;display:grid;gap:6px}
[data-module="data"] [data-publish] [data-publish-result]{margin-top:10px;display:grid;gap:4px}
[data-module="data"] [data-move-box] button{min-height:var(--sog-touch);min-width:var(--sog-touch, 44px)}
[data-module="data"] [data-move-box] .f-row{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
[data-module="data"] [data-move-box] [data-move-state]{margin-top:8px;display:grid;gap:4px;overflow-wrap:anywhere}
[data-module="data"] [data-update-all] h2{margin:8px 0 4px}
[data-module="data"] [data-update-all] [data-verb]{min-height:var(--sog-touch);min-width:var(--sog-touch, 44px)}
[data-module="data"] [data-update-all] [data-reason]{margin:6px 0 0}
[data-module="data"] [data-update-all] [data-chain],[data-module="data"] [data-update-all] [data-chain-result]{margin-top:10px;display:grid;gap:6px}
[data-module="data"] .f-status-dot[data-attn]{display:inline-block;vertical-align:middle;margin-left:6px}
[data-module="data"] .d-map{margin:6px 0}
[data-module="data"] .d-map-host{position:relative;height:45vh;min-height:260px;border:1px solid var(--sog-line,var(--sog-muted));background:var(--sog-surface)}
[data-module="data"] .d-rect{position:absolute;box-sizing:border-box;border:2px dashed var(--sog-accent,currentColor);background:color-mix(in srgb,var(--sog-accent) 18%,transparent);pointer-events:none;z-index:6}
[data-module="data"] .d-rect-count{position:absolute;left:0;top:0;padding:2px 8px;background:var(--sog-surface);color:var(--sog-text,inherit);border:1px solid var(--sog-line,currentColor);font-weight:700;white-space:nowrap}
[data-module="data"] .d-map-row{margin:6px 0}
[data-module="data"] .d-map-row button{min-height:var(--sog-touch);min-width:var(--sog-touch, 44px)}
[data-module="data"] .d-mapgrid{display:grid;gap:8px;min-width:0}
@media (min-width:1024px){[data-module="data"] .d-mapgrid{grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:16px;align-items:start}[data-module="data"] .d-choice .d-opts{max-height:50vh;overflow:auto}[data-module="data"] .d-choice [data-packs]{margin-bottom:8px}[data-module="data"] .d-choice [data-packs] .d-opts{max-height:none;overflow:visible}}
[data-module="data"] .d-sw{display:inline-block;width:12px;height:12px;vertical-align:middle;margin:0 4px 0 8px;background:currentColor;border:1px solid}
[data-module="data"] .d-sw[data-tone=ok]{background:var(--sog-ok);border-color:var(--sog-ok)}
[data-module="data"] .d-sw[data-tone=warn]{background:var(--sog-warn);border-color:var(--sog-warn)}
[data-module="data"] .d-sw[data-tone=err]{background:var(--sog-err);border-color:var(--sog-err)}
[data-module="data"] .d-sw[data-tone=busy]{background:var(--sog-accent);border-color:var(--sog-accent)}
[data-module="data"] .d-sw[data-tone=unread]{background:color-mix(in srgb,var(--sog-muted) 12%,transparent);border:1px dashed var(--sog-muted)}
[data-module="data"] .d-sw[data-tone=accent]{background:var(--sog-accent);border-color:var(--sog-accent)}
[data-module="data"] .d-sw[data-tone=partial]{background:repeating-linear-gradient(135deg,var(--sog-ok) 0 2px,color-mix(in srgb,var(--sog-ok) 12%,transparent) 2px 5px);border-color:var(--sog-ok)}
[data-module="data"] .d-sw[data-tone=muted]{background:var(--sog-muted);border-color:var(--sog-muted)}
[data-module="data"] .d-journal{margin-top:var(--sog-gap-s)}
[data-module="data"] .d-journal summary{min-height:var(--sog-touch);display:flex;align-items:center}
[data-module="data"] .d-ops{list-style:none;margin:0;padding:0;display:grid;gap:4px}
[data-module="data"] .d-ops li{overflow-wrap:anywhere}
/* l'ordre vu de l'écran (la maquette validée, lot D2) : le cycle, puis la base (la carte, les groupes, « Publier »), puis la couverture, « Tout mettre à jour » et les autres jeux ; le code suit le même ordre (lot D3 : la tabulation du clavier aussi, plus de propriété CSS « order ») */
[data-module="data"] [data-body]{display:flex;flex-direction:column;min-width:0}
/* lot D4 : l'en-tête en une ligne, « Tout mettre à jour » et sa phrase, les autres jeux en plis d'une ligne, la sélection de pays sur la carte, les phrases longues de la fiche (que des jetons du cadre, aucune couleur écrite en dur) */
[data-module="data"] [data-world-map]>.d-sh{margin:4px 0 2px}
[data-module="data"] .d-groups>.d-sh{margin:2px 0 4px;padding-bottom:3px}
[data-module="data"] .d-headline{margin:0;font-size:var(--sog-size-s);line-height:1.4}
[data-module="data"] [data-data-head]{margin:0 0 2px}
[data-module="data"] .d-all{min-width:0}
[data-module="data"] .d-baseonly{margin:2px 0 0}
[data-module="data"] .d-baseonly .d-link{margin-left:0;padding:0}
[data-module="data"] details.f-group.d-fold{border:1px solid var(--sog-border);background:var(--sog-surface);padding:0 12px;margin:10px 0 0;min-width:0}
[data-module="data"] details.d-fold>summary{min-height:var(--sog-touch);display:flex;align-items:center;gap:8px;cursor:pointer;font-size:1em;font-weight:600}
[data-module="data"] details.d-fold>summary>span:first-child{flex:0 1 auto}
[data-module="data"] details.d-fold>summary>.d-fstate{flex:1;font-weight:400;color:var(--sog-muted)}
[data-module="data"] details.d-fold>summary>.d-fstate[data-fold-state=ok]{color:var(--sog-ok)}
[data-module="data"] details.d-fold>summary>.d-fstate[data-fold-state=todo]{color:var(--sog-warn);font-weight:600}
[data-module="data"] details.d-fold>summary>.d-chev{margin-left:auto;flex:none}
@container data (max-width:639px){
[data-module="data"] details.d-fold>summary{flex-wrap:wrap}
[data-module="data"] details.d-fold>summary>span:first-child{order:1}
[data-module="data"] details.d-fold>summary>[data-attn]{order:2;margin-left:auto}
[data-module="data"] details.d-fold>summary>.d-chev{order:3;margin-left:0}
[data-module="data"] details.d-fold>summary>[data-attn][hidden]+.d-chev{margin-left:auto}
[data-module="data"] details.d-fold>summary>.d-fstate{order:4;flex:1 0 100%;padding:0 0 8px}
}
[data-module="data"] details.d-fold[open]>summary{border-bottom:1px solid var(--sog-border);margin-bottom:8px}
[data-module="data"] details.d-fold[open]>summary>.d-chev{transform:rotate(180deg)}
[data-module="data"] details>summary>.d-chev{display:none}
[data-module="data"] details.d-fold>[data-set-panel],[data-module="data"] details.d-fold>.f-card{margin-bottom:var(--sog-gap)}
[data-module="data"] .d-gp[data-nocov] .d-gh,[data-module="data"] .d-gp[data-nocov] .d-grl{opacity:.6}   /* les États et l'état du paquet s'éteignent, pas les gestes (la porte « Ajouter ou retirer des pays » reste un lien normal) */
[data-module="data"] .d-selbar{margin:8px 0 0;padding:8px 10px;border:1px solid var(--sog-border);border-left:5px solid var(--sog-accent);background:var(--d-acc-bg)}
[data-module="data"] .d-selbar p{margin:2px 0}
[data-module="data"] .d-selbar .d-verbs{margin:6px 0 2px}
[data-module="data"] .d-selbar button{min-height:var(--sog-touch)}
[data-module="data"] .d-cellnotes{margin:0 0 6px}
[data-module="data"] .d-cellnote{margin:3px 0;font-size:.85rem;color:var(--sog-fg);overflow-wrap:anywhere}
[data-module="data"] .d-cellnote b{font-size:.7rem;font-weight:400;letter-spacing:.03em;text-transform:uppercase;color:var(--sog-muted)}
[data-module="data"] .d-why{margin:4px 0 6px;font-size:.85rem;overflow-wrap:anywhere}
[data-module="data"] .d-why b{display:block;font-size:.7rem;font-weight:400;letter-spacing:.03em;text-transform:uppercase;color:var(--sog-muted)}
[data-module="data"] details[data-target],[data-module="data"] .d-charts[data-target]{outline:2px solid var(--sog-accent);outline-offset:2px}
`;
/** Les opérations que le lanceur connaît (GET regen/verbs), lues une fois au montage : M.knownVerbs de sa réponse ; sans lanceur, sans réponse, sur
 *  un 404 ou un refus : celles d'un lanceur ancien (base/fetch, base/build, base/purge). Ne lève jamais. */
export async function readVerbs() {
  const L = S?.ctx.launcher;
  let r = null;
  try {
    r = L ? await L.call(VERBS_ROUTE) : null;
  } catch {
    r = null;
  }
  return M.knownVerbs(r);
}
/** Lit ce que l'écran montre : le catalogue, ce qui est publié, les zones, la couverture par État, la couverture du poste ; puis
 *  dessine, et à la première ouverture écrit la couverture. */
export async function load(fresh = false) {
  // après une construction ou une publication : la liste des zones publiées qu'aerodb garde en mémoire est périmée (les fichiers ont changé sous lui, le
  // lecteur ne le dit qu'à sa prochaine passe) : refresh() la fait relire à la question qui suit (SOG-0072 : « il faut ctrl-maj-F5 pour voir le pays vert »)
  if (fresh) {
    S.ctx.aerodb?.refresh?.();
    forgetReads(); // les fichiers ont bougé : la liste du cycle et les procédures se relisent
  }
  const me = S,
    [cat, pub, zones, byState, stored, kept, packsRaw, lastStatus] = await Promise.all([ask('sources'), ask('publication'), ask(
        'zones'), ask(
        'coverageByState'),
      S.ctx.data.get(COVERAGE).catch(() => null), S.personalRead ? null : S.ctx.data.get(PERSONAL).catch(() => null), ask('packs'), S
      .statusLastRead ? null : S.ctx.data.get(
        STATUS_LAST).catch(() => null)
    ]);
  const absent = await me.ctx.aerodb?.baseAbsent?.().catch(() =>
    null); // « base absente » : la phrase et le geste d'AeroDB (stateHeadHtml)
  if (S !== me) return; // démonté, ou remplacé, pendant la lecture
  // les sources sous licence personnelle cochées lors d'un passage d'avant (SOG-0079 : « garder cochées les cases cochées ») : lues une fois par montage, puis la case seule les change
  if (!S.personalRead) {
    S.personalRead = true;
    S.certified = M.keptPersonal(kept); // la coche unique (SOG-0162), migrée des anciennes cases par source
    S.certSources = M.keptSources(
      kept); // SOG-0883 : les sources qu'elle couvre (un fichier d'avant : toutes celles présentes au jour de la migration)
    await readLauncherTick(me);
    if (S !== me) return;
  }
  if (S.outlines === false) S.outlines = null; // un échec de lecture des contours : la lecture suivante réessaie
  // la liste des pays : ceux que « Mettre à jour » prend, puis ceux dont les fichiers n'ont aucun cycle construit (construction interrompue) — listés avec leur état et le geste
  // « Construire » de leur fiche, mais hors de la portée de « Mettre à jour » (buildZones, M.scopeOf) ; la couverture écrite est cette liste
  const list = Array.isArray(zones) ? zones : null,
    covRead = M.coverageIds(stored, list, pub),
    cov = {
      ids: M.listedOf(covRead),
      stored: covRead.stored
    };
  S.d = {
    cat,
    pub,
    zones: list,
    byState,
    cov,
    packs: M.packsOf(packsRaw), // les paquets de pays d'aerodb (packs()), [] sans lui : le bloc n'est alors pas dessiné (SOG-0065)
    absent
  };
  // les zones à construire : toute la couverture (plus aucune sélection à la main : SOG-0262)
  S.ticked = new Set(cov.ids);
  if (!S
    .statusLastRead
  ) { // le dernier état connu, gardé sur l'appareil : montré dès le premier dessin tant que la lecture du lanceur n'a pas abouti (SOG-0511)
    S.statusLastRead = true;
    seedStatus(lastStatus);
  }
  if (fresh || !S
    .statusAsked
  ) { // l'état par zone du lanceur : à l'ouverture, puis après chaque opération réelle (le pays orange passe au vert sur sa réponse, SOG-0072)
    S.statusAsked = true;
    refreshStatus(S.d.cov.ids);
  }
  // l'état de data/ pour « Publier » (GET sync-status, relevé refait : plus d'une seconde sur un dépôt de 10 000 fichiers) ne retient plus le premier dessin (SOG-0164) : la ligne du panneau dit « lecture » (place réservée), puis la réponse
  // la remplace ; au rechargement d'après une opération, l'ancien état reste affiché jusqu'à la réponse
  if (S.ctx.launcher) {
    if (S.pub.status === null) S.pub.reading = true;
    readStatus().then(st => {
      if (S !== me) return;
      S.pub.status = st;
      S.pub.reading = false;
      renderPublish();
      refreshRows(); // le dépôt est connu (ou non) : les lignes des jeux disent ou taisent la publication
    });
  }
  wantZone(); // le lien « #data?zone=<id> » : la base s'ouvre, la zone est cochée
  wantRoute(); // le lien « ?source=eurocontrol_rad » : le groupe des procédures et la ligne Route s'ouvrent
  wantCharts(); // le lien « ?source=charts » : le groupe des procédures s'ouvre, la ligne « Cartes du poste » est marquée
  render();
  readRouteState(); // le RAD de ce poste : la vue route/rad-state du lanceur ; la ligne Route seule se redessine à sa réponse
  showRoute();
  showCharts();
  showZone();
  if (!S.hydro.read) { // l'état des hydrosurfaces BASULM lues (aerodb, data/hydro/basulm.json), lu une fois à l'ouverture (SOG-0846)
    S.hydro.read = true;
    readHydro();
  }
  if (!S.scoop
    .read
  ) { // la liste des zones d'écopage que la suite lit (aerodb : livrée, publiée ou du poste), lue une fois à l'ouverture (SOG-0849)
    S.scoop.read = true;
    readScoop();
  }
  if (!S.world.read) { // l'état du synoptique monde que le lanceur tient (sans réseau), lu une fois à l'ouverture (SOG-0138)
    S.world.read = true;
    readWorld();
  }
  // première ouverture : toutes les zones publiées sont cochées et la couverture est écrite une fois (SPEC § 3.2) ; rien n'est
  // écrit d'une lecture dégradée (zones() en panne) ni d'un dépôt qui ne publie encore aucune zone
  if (!cov.stored && list && cov.ids.length) {
    S.ctx.data.put(COVERAGE, {
      zones: cov.ids,
      updated_at: new Date().toISOString()
    }).catch(() => {});
  }
}
/** Dessine l'écran sans bouger le défilement. */
function render() {
  if (!S?.body || !S.d) return;
  keepScroll(S.body, renderBody);
  syncPackSwitches(S
    .body); // « à moitié » ne s'écrit pas en HTML : posé après chaque dessin, aussi celui d'un pays coché dans un paquet (SOG-0186)
  attachMaps(); // les panneaux sont neufs : les cartes MapLibre reprennent la place de leur emplacement
  watchHatch(); // la carte des pays est neuve : ses hachures reprennent leur pas en pixels (SOG-0842)
  rectRedraw(); // la boîte du rectangle en cours et son nombre : redessinés avec la carte
  afterDraw(); // les procédures par pays (la hachure) et, fiche ouverte, la liste du cycle : lues une fois
  corrAfterDraw(); // le pli « Corrections (n) » : le nombre de son résumé est lu une fois (SOG-0882)
}
/** En-tête, UNE ligne : le cycle AIRAC en vigueur avec ses dates et le prochain, puis le lanceur du poste (la maquette n'a qu'un titre et sa barre ; ces trois lignes doublaient l'en-tête, elles tiennent en une). */
function headHtml() {
  const info = S.ctx.launcher?.info?.() || null,
    runner = `<span class="f-muted" data-runner="${info ? 'launcher' : 'none'}">${esc(tt(info ? TX.runnerLauncher : TX.runnerNone))}</span>`;
  if (!S.airac) return `<section class="f-card" data-data-head><p class="f-warn" data-error="catalogue">${esc(tt(TX.headError))}</p><p>${runner}</p></section>`;
  const h = M.cycleHead(S.airac, S.now),
    next = tt(h.daysToNext === 1 ? TX.nextOne : TX.nextMany, {
      c: h.next.id,
      n: h.daysToNext
    });
  return `<section class="f-card" data-data-head><p class="d-headline"><span class="f-muted">${esc(tt(TX.cycleNow))}</span> <b data-cycle-now>${esc(h.id)}</b>
    <span class="f-muted" data-cycle-dates>${esc(tt(TX.cycleDates, { a: dateWords(h.date), b: dateWords(h.end) }))} · ${esc(next)}</span> <span class="f-muted">·</span> ${runner}</p><p class="f-note" data-newer${S.newer ? '' : ' hidden'}>${esc(tt(TX.newer))}</p>${pdfLibsHtml()}</section>`;
}
/** Une ligne de la liste des États : le point de couleur (jamais la couleur seule : le libellé suit), le motif et les États. */
function stateLineHtml(l) {
  const names = l.items.map(i => i.held ? `${i.name} (${count('aerodrome', i.held)})` : i.name).join(', ');
  return `<li data-level="${esc(l.level)}" data-reason="${esc(l.reason)}"><i class="f-dot"${kind(M.own(LEVEL_KIND, l.level))} role="img" aria-label="${esc(tt(TX.levels[l.level]))}"></i>
    <span>${esc(tt(TX.stateLine, { l: l.label, n: names }))}</span></li>`;
}
/** La liste des États : sept lignes au plus par couleur et motif, le reste sous « n autres », puis la légende ; une ligne d'erreur
 *  si coverageByState() n'a pas répondu. */
export function statesHtml() {
  const {
    cat,
    byState
  } = S.d;
  if (!byState) return `<p class="f-warn" data-error="states">${esc(tt(TX.statesError))}</p>`;
  const {
    visible,
    more
  } = M.split(M.stateLines(byState, li(), Object.keys(cat?.COVERAGE || {})));
  return `<ul class="d-states" data-states>${visible.map(stateLineHtml).join('')}</ul>
      ${more.length ? `<details class="d-more" data-more><summary>${esc(tt(TX.moreStates, { n: more.length }))}</summary><ul class="d-states">${more.map(stateLineHtml).join('')}</ul></details>` : ''}
      <p class="f-muted" data-legend>${esc(tt(TX.legend))}</p>`;
}
/** À l'ouverture, avec un lanceur sur ce poste : la coche reflète SON fichier (GET personal : { certified, at }), pas le cache de la page. SOG-0834 (l'ergonome, 6 déc.) : aucune déclaration n'est envoyée au lanceur sans le geste du pilote :
 *  un lanceur sans fichier et un cache coché disent « pas cochée » (la case est vide, les pays qui en dépendent attendent), l'ancienne migration (POST { certified: true, migrated: true } à l'ouverture) n'existe plus. Sans lanceur, d'un lanceur plus ancien
 *  (404) ou d'un appareil appairé (403) : la réponse n'a pas de `certified` booléen, la coche reste celle du cache (S.tickLauncher faux). */
async function readLauncherTick(me) {
  S.tickLauncher = false;
  const cached = S.certified === true,
    r = await S.ctx.launcher?.call?.(PERSONAL_ROUTE).catch(() => null);
  if (S !== me || !r || r.ok === false || typeof r.certified !== 'boolean') return;
  S.tickLauncher = true;
  const was = S.certSources.join(',');
  S.certified = r.certified;
  // SOG-0883 : la liste du lanceur ; un fichier d'avant (sans liste) couvre les sources présentes au jour de la migration : celles que le cache gardait, sinon toutes celles que cette version connaît
  S.certSources = !S.certified ? [] : Array.isArray(r.sources) ? M.keptSources({
    certified: true,
    sources: r.sources
  }) : cached && S.certSources.length ? S.certSources : Object.keys(M.PERSONAL);
  if (S.certified !== cached || S.certSources.join(',') !== was) savePersonal(); // le cache de la page suit le fichier du lanceur
}
/** Mémorise la coche « je certifie utiliser les données pour mon usage personnel » (cache/data/personal.json, ce poste) : écrite à chaque changement, pour que la prochaine ouverture la retrouve cochée et que « Construire » envoie les
 *  sources à usage personnel sans qu'on y pense (SOG-0079, SOG-0162). `sources` est gardé (les sources que la coche débloquait) pour qu'un poste plus ancien relise la même chose. */
export function savePersonal() {
  S.ctx.data.put(PERSONAL, {
    certified: S.certified === true,
    sources: S.certified === true ? S.certSources : [], // SOG-0883 : les sources couvertes (avant : toutes les connues)
    updated_at: new Date().toISOString()
  }).catch(() => {});
}
/** Ajoute une zone connue à la couverture de ce poste : écrite aussitôt (cache/data/coverage.json), cochée pour « Construire » ; une
 *  zone que personne ne publie est construite et publiée par ce poste (SPEC § 3.2). */
export function addZone(id) {
  addZones([id]);
}
/** Ajoute des zones connues à la couverture de ce poste d'un seul coup (celles qui n'y sont pas déjà, jamais un doublon) : cochées pour « Construire », écrites une fois ; rend le nombre de zones ajoutées. Sans effet pendant une marche. */
export function addZones(list) {
  if (frozen() || !S.d) return 0;
  const known = new Set((S.d.zones || []).map(z => z.id)),
    have = new Set(S.d.cov.ids),
    add = [...new Set(list)].filter(id => known.has(id) && !have.has(id));
  if (!add.length) return 0;
  S.d.cov = {
    ...S.d.cov,
    ids: [...S.d.cov.ids, ...add],
    stored: true
  };
  S.ticked ||= new Set();
  for (const id of add) S.ticked.add(id);
  S.ctx.data.put(COVERAGE, {
    zones: S.d.cov.ids,
    updated_at: new Date().toISOString()
  }).catch(() => {});
  render();
  return add.length;
}
/** Retire des zones de la couverture de CE poste : décochées de la sélection, retirées de la liste, la couverture écrite une fois. **Jamais purgées** : leurs fichiers, publiés ou construits, restent où ils sont (une purge est un verbe du lanceur, avec sa propre question) ; une zone qu'un autre poste publie reste publiée. Rend le nombre de zones retirées ; sans effet pendant une marche. */
export function removeZones(list) {
  if (frozen() || !S.d) return 0;
  const gone = new Set(list),
    had = S.d.cov.ids.filter(id => gone.has(id));
  if (!had.length) return 0;
  S.d.cov = {
    ...S.d.cov,
    ids: S.d.cov.ids.filter(id => !gone.has(id)),
    stored: true
  };
  for (const id of had) S.ticked?.delete(id);
  S.ctx.data.put(COVERAGE, {
    zones: S.d.cov.ids,
    updated_at: new Date().toISOString()
  }).catch(() => {});
  render();
  return had.length;
}
/** Le nom d'une source datée (SIA France, NATS, ENAIRE) : celui du catalogue dans la langue, à défaut son identifiant. */
const sourceLabel = id => (catSource(id)?.n?.[li()] || id).replace(/\s*\(.*\)\s*$/, '');
/** « Cycle 2610 · publié il y a 3 jours · 12 zones » : ce que la ligne d'un jeu dit de lui-même, sans taille en octets
 *  (publication() n'en donne pas : seulement des nombres de zones, de terrains, de fichiers, de types). */
function metaText(r) {
  const parts = [];
  if (r.state === 'partial' && r.parts) parts.push(tt(TX.partial.line, { // SOG-0191 : jamais « à jour » : n en 2611, m en 2610
    parts: [...r.parts.list.map(x => tt(TX.partial.part, {
      n: x.n,
      c: x.cycle
    })), ...(r.parts.unknown ? [tt(TX.partial.unknown, {
      n: r.parts.unknown
    })] : [])].join(', ')
  }));
  else if (r.cycle) parts.push(tt(TX.cycle, {
    c: r.cycle
  }) + (r.state === 'stale-cycle' && r.oldestSource && r.oldestSource !== r.id ? tt(TX.staleBy, {
    s: sourceLabel(r.oldestSource)
  }) : '')); // dépassé : la source datée qui le dit, une fois (SOG-0026)
  else if (r.kind === 'aircraft' && r.at) parts.push(tt(TX.edition, {
    d: dateWords(r.at)
  }));
  else if (r.kind === 'base' && r.at && !r.dated) parts.push(tt(TX.datedOn, {
    d: dateWords(r.at)
  })); // aucune zone nourrie n'a de source datée : « datée du … », jamais « dépassée » (SOG-0026)
  if (r.ageDays !== null) parts.push(tt(r.ageDays === 0 ? TX.ageToday : r.ageDays === 1 ? TX.ageOne : TX.ageMany, {
    n: r.ageDays
  }));
  for (const [key, unit] of [
      ['zones', 'zone'],
      ['aerodromes', 'aerodrome'],
      ['types', 'type'],
      ['files', 'file']
    ])
    if (Number.isFinite(r.counts[key])) parts.push(count(unit, r.counts[key]));
  if (r.kind === 'none' && r.status === 'used') parts.push(tt(TX.withSite));
  return parts.join(' · ');
}
/** Adresse d'une source pour le cycle en vigueur (urlOf du catalogue). */
function urlOf(src) {
  return S.d.cat.urlOf ? S.d.cat.urlOf(src, S.cycleId) : typeof src.url === 'function' ? src.url(S.cycleId) : src.url;
}
/** Le lien « Ouvrir » (nouvel onglet, sans référent) avec son adresse écrite à côté ; une adresse qui n'est pas en https:
 *  (javascript:, data:, http:…) n'est jamais un lien, seulement écrite. */
export function linkHtml(src) {
  const url = String(urlOf(src) ?? '');
  if (!M.isHttps(url)) return url ? `<span class="d-url f-muted">${esc(url)}</span>` : '';
  return `<a class="f-btn" href="${esc(url)}" target="_blank" rel="noopener noreferrer" title="${esc(tt(TX.openTitle, { s: src.n[li()] }))}">${esc(tt(TX.open))}</a>
    <span class="d-url f-muted">${esc(url)}</span>`;
}
/** Ce qu'une zone publiée dit d'elle dans le détail d'une ligne : cycle, date, auteur, version de l'analyseur, format ancien. */
function zoneLine(z) {
  const bits = z.published ? [tt(TX.zoneCycle, {
    c: M.cycleName(S.airac, z.cycle)
  }), z.at ? tt(TX.zoneAt, {
    d: fmtDateZ(z.at, lang())
  }) : '', z.by ? tt(TX.zoneBy, {
    b: z.by
  }) : '', z.parserVersion !== null ? tt(TX.zoneParser, {
    p: z.parserVersion
  }) : '', z.format === 'whole' ? tt(TX.zoneWhole) : ''].filter(Boolean) : [tt(TX.zoneMissing)];
  return `<li data-zone-pub="${esc(z.zone)}">${esc(tt(TX.zoneLine, { z: M.zoneName(S.d.zones, z.zone, li()), d: bits.join(', ') }))}</li>`;
}
/** Détail d'une ligne, replié : le lien avec son adresse, la licence, le statut, les zones nourries et, pour la base, ce que
 *  chaque zone a publié. */
function detailHtml(r, src) {
  const fed = src.zones === '*' ? tt(TX.fedAll) : r.fed.length ? r.fed.map(id => M.zoneName(S.d.zones, id, li())).join(', ') : tt(TX
    .fedNone);
  return `<dl class="f-dl">
    ${src.id === 'nat' ? '' : `<dt>${esc(tt(TX.link))}</dt><dd>${linkHtml(src)}</dd>`}
    <dt>${esc(tt(TX.licence))}</dt><dd>${esc(src.lic[li()])}</dd>
    <dt>${esc(tt(TX.status))}</dt><dd>${esc(tt(TX.statuses[src.status]))}</dd>
    ${['base', 'proc'].includes(src.group) ? `<dt>${esc(tt(TX.fed))}</dt><dd>${esc(fed)}</dd>` : ''}
    ${r.zones.length ? `<dt>${esc(tt(TX.published))}</dt><dd><ul class="d-zones">${r.zones.map(zoneLine).join('')}</ul></dd>` : ''}
    ${r.byStatus ? `<dt>${esc(tt(TX.procByStatus))}</dt><dd>${esc(Object.entries(r.byStatus).map(([k, n]) => `${k} ${n}`).join(', '))}</dd>` : ''}
  </dl>`;
}
/** Une ligne de jeu de données. Un jeu utilisé : une carte repliable (nom, cycle ou édition, âge, taille, pastille d'état ; le détail
 *  sous le toucher). Un jeu envisagé ou écarté : une carte à plat, sans état, avec son lien, sa licence et son statut. */
function rowHtml(r) {
  const src = catSource(r.id),
    name = esc(src.n[li()]);
  if (r.status !== 'used') return `<div class="f-card" data-set="${esc(r.id)}" data-status="${esc(r.status)}"><p><b>${name}</b>
      <span class="f-badge"${kind(M.own(STATUS_KIND, r.status))}>${esc(tt(TX.statuses[r.status]))}</span></p>
      <p>${linkHtml(src)}</p><p class="f-muted">${esc(tt(TX.licenceLine, { l: src.lic[li()] }))}</p></div>`;
  const pill = r.state ? `<span class="f-badge"${kind(r.level)} data-pill>${esc(tt(TX.state[r.state]))}</span>` : '';
  return `<details class="f-card" data-set="${esc(r.id)}" data-status="used"${r.state ? ` data-state="${esc(r.state)}"` : ''} data-cycle="${esc(r.cycle)}">
    <summary><span class="d-sum"><b>${name}</b><span class="f-muted">${esc(metaText(r))}</span></span>${pill}</summary>${detailHtml(r, src)}</details>`;
}
/** Le mot d'état d'un pli : « à jour », « n à faire », « état inconnu » ; '' quand rien n'est suivi. */
function foldWord(st) {
  return st.k === 'ok' ? tt(TX.d4.stOk) : st.k === 'todo' ? tt(TX.d4.stTodo, {
    n: st.n
  }) : st.k === 'unknown' ? tt(TX.d4.stUnknown) : '';
}
const CHAIN_FOLDS = ['proc', 'vfr', 'aircraft'];
const DS_WHY_KEY = Object.freeze({
  absent: 'dsWhyAbsent',
  'older-than-cycle': 'dsWhyOlder',
  old: 'dsWhyOld',
  expired: 'dsWhyExpired'
});
/** Une raison d'un verbe d'état du lanceur (`proc/status`, `vfr/status`, `aircraft/status`) en mots : « LF : téléchargé, pas construit », « 5 sur 12 construits » ; '' pour un code que la page ne dit pas. */
function reasonWord(r) {
  // les points VFR disent combien, les procédures disent quel cycle ; base-changed dit le cycle de l'État (SOG-0862), la phrase sans cycle quand on ne l'a pas
  const key = r.code === 'older-than-cycle' && !r.cycle ? 'older-count' : r.code === 'base-changed' && !(r.cycle && S.airac) ?
    'base-changed-plain' : r.code,
    row = M.own(TX.ss, key);
  // SOG-0428 : le NOM de l'État (celui de la liste), jamais son code (« LF : … » devient « France : … ») ; le code seul quand aucun nom n'est connu
  return row ? `${r.prefix ? `${M.bulkName(S.d?.byState, r.prefix, li())} : ` : ''}${tt(row, {
    n: r.n,
    of: r.of,
    cycle: r.cycle ? shortDate(r.cycle) : '',
    c: r.code === 'base-changed' && r.cycle && S.airac ? M.cycleName(S.airac, r.cycle) : ''
  })}` : '';
}
/** « 14 terrains » : le nombre de terrains lus à la main d'un État et son unité, dans la langue. */
function heldCount(x) {
  const n = x.held?.n ?? 0;
  return `${n.toLocaleString(lang())} ${tt(TX.unit[x.prefix === 'LF' ? 'aerodrome' : 'aerodromeRead'][n === 1 ? 0 : 1])}`;
}
/** Ce que dit la ligne repliée d'un jeu : { k ('ok' | 'todo' | 'unknown' | 'none'), word, why } — le mot d'état et la raison en mots (« à faire — plus ancien que le cycle · le 05/10 ») quand le lanceur dit le jeu (`datasets` de base/cycle) ; sinon l'état tiré de la publication (foldWord). Un jeu à faire dit sa raison ;
 *  la publication à regarder (« n à faire ») reste dite quand le jeu est à jour ; plusieurs jeux à faire sous un pli : leur nombre. */
/** Le mot du pli d'un jeu : celui de foldViewOf ; pour « Procédures », le PIRE état de ses lignes (l'ergonome, 19 déc. 2026) : quand la ligne « Cartes du poste » demande un geste, l'en-tête reprend ses mots, tels quels, en ton « à faire »
 *  (sauf pendant un travail, ou quand le pli dit déjà « à faire »). « À jour » seul : aucune ligne du corps ne demande de geste. Le pli ne s'ouvre pas tout seul. */
function foldView(id, st) {
  const v = foldViewOf(id, st),
    need = id === 'proc' && v.k !== 'run' && v.k !== 'todo' ? chartsFoldNeed() : null;
  return need ? {
    k: 'todo',
    word: need,
    why: 'charts'
  } : v;
}

function foldViewOf(id, st) {
  if (setRunning(id)) return {
    k: 'run',
    word: tt(TX.d4.stRunning),
    why: ''
  }; // un seul état, une seule source : la carte d'avancement du jeu et sa ligne repliée disent la même chose pendant le travail (SOG-0929 e)
  const ls = launcherSetState(id); // le lanceur dit l'état du jeu (SOG-0119) : sa phrase prime sur ce que la page déduit de la publication
  if (ls && ls.state !== 'n/a') {
    const w = ls.reasons.map(reasonWord).filter(Boolean).slice(0, 3).join(' ; ');
    // SOG-0428 : un État qui n'a que des terrains lus à la main (à jour) le dit avec son nom : « France : 14 lus à la main, à jour (cycle 2611) — l'État entier n'est pas construit »
    const held = Object.values(ls.states || {}).filter(x => x.held && !x.built && x.state === 'up-to-date').slice(0, 3).map(x => tt(TX.d5
      .heldOnly, {
        s: M.bulkName(S.d?.byState, x.prefix, li()),
        n: heldCount(x),
        c: S.airac && x.held.cycle ? M.cycleName(S.airac, x.held.cycle) : ''
      })).join(' ; ');
    return ls.state === 'todo' ? {
      k: 'todo',
      word: tt(w ? TX.d5.dsTodo : TX.d5.dsTodoPlain, {
        w
      }),
      why: ls.reasons[0]?.code || ''
    } : ls.set === 'vfr' && ls.reasons.some(x => x.code === 'partial') ? {
      k: 'count',
      word: reasonWord(ls.reasons.find(x => x.code === 'partial')),
      why: 'partial'
    } : {
      k: 'ok',
      word: held ? `${tt(TX.d4.stOk)} · ${held}` : tt(TX.d4.stOk),
      why: ''
    };
  }
  const data = S.cw?.todo?.state === 'ready' ? S.cw.todo.data : null,
    f = M.foldDataset(data, id);
  if (!f) return {
    k: st.k,
    word: foldWord(st),
    why: ''
  };
  const d = f.ds,
    at = d.at ? ` · ${tt(TX.cw.on, { d: shortDate(d.at) })}` : '';
  if (f.k === 'todo') {
    const u = datasetUseful(d), // la date utile du jeu (« routes NAT périmées depuis le … », « cycle 2610 · 3 069 terrains »)
      w = d.why === 'expired' && u ? u : [Object.hasOwn(DS_WHY_KEY, d.why) ? tt(TX.d5[DS_WHY_KEY[d.why]]) : '', d.why === 'expired' ? '' :
        u
      ].filter(Boolean).join(' · '),
      named = f.secondary ? ` (${d.label[li()]})` : '',
      nTodo = CHAIN_FOLDS.includes(id) ? todoCountOf(id) : f
      .n; // le nombre des jeux de la chaîne est celui du bouton (todoCountOf), pas un second calcul
    return {
      k: 'todo',
      word: nTodo > 1 ? tt(TX.d4.stTodo, {
        n: nTodo
      }) : `${tt(w ? TX.d5.dsTodo : TX.d5.dsTodoPlain, { w: w + named })}${at}`,
      why: nTodo > 1 ? '' : d.why
    };
  }
  if (st.k === 'todo' || st.k === 'unknown') return {
    k: st.k,
    word: foldWord(st),
    why: ''
  };
  return {
    k: 'ok',
    word: `${[tt(d.state === 'n/a' ? TX.d5.dsNa : TX.d4.stOk), ...f.all.map(datasetUseful)].filter(Boolean).join(' · ')}${at}`, // « à jour · cycle 2611 · 3 069 terrains · le 05/10 »
    why: ''
  };
}
/** Le mot d'état d'un pli en balise (le mot, son ton, la raison) ; '' sans mot. */
const foldSpan = v => v.word ? ` <span class="d-fstate" data-fold-state="${v.k}"${v.why ? ` data-fold-why="${esc(v.why)}"` : ''}>${esc(v.word)}</span>` : '';
/** L'état tiré de la publication d'un pli de jeu (procédures, points VFR, aéronefs, météo) : celui que foldView complète de ce que le lanceur dit du jeu. */
function foldRowsState(id) {
  const g = (S.groups || []).find(x => x.id === id);
  return CHAIN_FOLDS.includes(id) ? setStateOf(id) : rowsState(g ? [...g.rows, ...g.more] : []);
}
/** Redit l'état des plis des jeux sur place, sans redessiner l'écran : la liste du cycle (`datasets`) arrive après le premier dessin, ou change après une opération. */
export function refreshFoldStates() {
  if (!S?.body || !S.groups) return;
  for (const id of ['proc', 'vfr', 'aircraft', 'weather']) {
    const sum = S.body.querySelector(`details.d-fold[data-group="${CSS.escape(id)}"] > summary`),
      first = sum?.querySelector(':scope > span');
    if (!first) continue;
    const v = foldView(id, foldRowsState(id)),
      now = sum.querySelector(':scope > .d-fstate');
    // une écriture seulement si le mot, son ton ou sa raison changent (renderBuild l'appelle à chaque dessin d'un panneau : le suivi d'un travail ne doit pas réécrire la ligne à chaque pas)
    if ((now?.textContent || '') !== v.word || (now?.dataset.foldState || '') !== (v.word ? v.k : '') || (now?.dataset.foldWhy || '') !== (v
        .word ? v.why : '')) {
      now?.remove();
      first.insertAdjacentHTML('afterend', foldSpan(v));
    }
    const attn = sum.querySelector(':scope > [data-attn]');
    if (attn && attn.hasAttribute('hidden') !== (v.k !== 'todo')) attn.toggleAttribute('hidden', v.k !== 'todo');
  }
}
/** Les autres jeux de l'écran : UNE ligne repliée chacun, avec son état (« Procédures · à jour », « Aéronefs · 1 à faire »…) ; rien n'est ouvert d'origine, l'ouverture à la main est gardée. Ouvert, le pli montre le panneau du jeu comme avant. Rend { base (le bloc de la base, que l'écran montre juste sous l'en-tête), rest (l'erreur éventuelle, puis les plis) } : le code suit l'ordre vu de l'écran, le clavier aussi (SOG-0262, lot D3). */
function groupsHtml() {
  const {
    cat,
    pub
  } = S.d;
  if (!cat || !S.airac) return {
    base: '',
    rest: `<p class="f-warn" data-error="catalogue">${esc(tt(TX.catError))}</p>`
  };
  const gid = id => S.groups.find(g => g.id === id),
    rows = g => g ? [...g.rows, ...g.more] : [],
    body = g => g ? `${g.rows.map(rowHtml).join('')}${g.more.length ? `<details class="d-more" data-more><summary>${esc(tt(TX.moreSets, { n: g.more.length }))}</summary>${g.more.map(rowHtml).join('')}</details>` : ''}` : '',
    fold = (id, title, st, inner) => {
      const open = id in S.manual ? S.manual[id] : false,
        v = foldView(id, st);
      return foldTag({
        cls: 'f-group d-fold',
        attrs: {
          'data-group': id
        },
        key: `group:${id}`,
        open,
        head: `<span>${esc(title)}</span>${foldSpan(v)}<i class="f-status-dot" data-attn${v.k === 'todo' ? '' : ' hidden'} title="${esc(tt(TX.attention))}"></i><i class="d-chev" aria-hidden="true"></i>`,
        body: inner
      });
    },
    proc = gid('proc'),
    air = gid('aircraft'),
    wx = gid('weather'),
    src = gid('base'),
    srcRows = rows(src).filter(r => r.kind !== 'vfr');
  const procBody = `${panelsHtml('proc')}${body(proc)}${routeRowHtml()}${engineChapter()}${hydroRowHtml()}${scoopRowHtml()}`,
    airBody = `${panelsHtml('aircraft')}${body(air)}`,
    wxBody = `${body(wx)}${worldRowHtml()}`,
    srcBody = body(src) || `<p class="f-muted">${esc(tt(TX.groupEmpty))}</p>`;
  return {
    base: `<section class="d-basegroup" data-group="base">${panelsHtml('base')}</section>`,
    rest: `${pub ? '' : `<p class="f-warn" data-error="publication">${esc(tt(TX.pubError))}</p>`}${S.d.zones ? '' : `<p class="f-warn" data-error="zones">${esc(tt(TX.zonesError))}</p>`}${S.d.byState ? '' : `<p class="f-warn" data-error="states">${esc(tt(TX.statesError))}</p>`}${[
      fold('proc', tt(TX.groups.proc), setStateOf('proc'), procBody),
      fold('vfr', tt(TX.d4.foldVfr), setStateOf('vfr'), panelsHtml('vfr')),
      fold('aircraft', tt(TX.groups.aircraft), setStateOf('aircraft'), airBody),
      fold('weather', tt(TX.groups.weather), rowsState(rows(wx)), wxBody),
      fold('sources', tt(TX.d4.foldSources), rowsState(srcRows), srcBody)
    ].join('')}`
  };
}
/** Les groupes de l'écran d'après la publication et l'état par zone du lanceur (S.status) : une zone reconstruite ici dont seule la publication est ancienne fait lire sa ligne « à publier » et non « Parseur ancien » (SOG-0510) ; null sans catalogue. */
function groupsOf() {
  const d = S.d;
  return d.cat && S.airac ? M.buildGroups(d.cat, {
    airac: S.airac,
    pub: d.pub,
    ids: d.cov.ids,
    now: S.now,
    parserVersion: d.cat.PARSER_VERSION,
    local: S.status?.zones || null,
    noPublish: !!S.ctx.launcher && !
      hasRepo() // un poste AVEC lanceur et sans dépôt de données : aucun mot de publication sur les lignes ; sans lanceur (l'app de pilote qui lit la base publiée), la ligne dit « Cycle dépassé » de cette base
  }) : null;
}
/** L'état par zone du lanceur vient d'arriver ou de changer (status.js) : si l'état d'une ligne de jeu en dépend, l'écran se redessine ; sinon rien ne bouge (le seul coût est le recalcul des groupes). */
export function refreshRows() {
  if (!S?.body || !S.d || !S.groups) return;
  const key = gs => JSON.stringify((gs || []).flatMap(g => [...g.rows, ...g.more].map(r => [r.id, r.state])));
  if (key(groupsOf()) !== key(S.groups)) render();
}
/** L'écran : l'en-tête, la couverture, « Tout mettre à jour », les groupes, le journal. */
function renderBody() {
  S.now = Date.now();
  S.airac = S.d.cat?.airac || null;
  S.cycleId = S.airac ? S.airac.cycleOf(S.now).id : undefined;
  const d = S.d;
  S.groups = groupsOf();
  S.onCharts = refreshFoldStates; // la ligne « Cartes du poste » dit son état : l'en-tête du pli « Procédures » le redit
  const myCov = S.body.querySelector('details.d-mycov');
  if (myCov) S.myCovOpen = myCov.open; // « Ma couverture » ouvert à l'instant : l'événement toggle n'est peut-être pas encore passé
  const grp = groupsHtml();
  S.body.innerHTML = `<input type="file" data-upload-input hidden tabindex="-1" aria-hidden="true">${headHtml()}${grp.base}${grp.rest}${baseDetailHtml()}`;
}
/** Le texte d'un mot du journal (verbe, résultat, jeu) dans la langue : celui de la table `map`, à défaut le mot tel que le journal le porte. */
const wordOf = (map, key) => tt(M.own(map, key) || [key, key, key, key]);
/** La ligne d'une opération du journal : heure UTC, jeu (hors base), verbe, éléments, résultat. */
function opHtml(e) {
  const set = e.set || 'base',
    items = e.set === 'all' ? (e.items || []).map(i => `${chainName(i.set)} : ${wordOf(TX.chainWord, i.result)}`).join(', ') :
    (e.items || e.zones || []).map(z => itemName(set, z)).join(', '),
    zs = e.verb === 'publish' ? count('file', M.num(e.committed) ?? 0) : items,
    label = set === 'base' || set === 'all' ? '' : `${wordOf(TX.setLabel, set)} · `;
  return `<li data-op data-result="${esc(e.result)}" data-op-verb="${esc(e.verb)}" data-op-set="${esc(set)}"><time datetime="${esc(e.at)}">${esc(fmtDateZ(e.at, lang()))}</time> · ${esc(label)}${esc(wordOf(TX.opVerb, e.verb))} · ${esc(e.set === 'aircraft' && e.verb === 'publish' ? count('sheet', M.num(e.copied) ?? 0) : zs)} · ${esc(wordOf(TX.opResult, e.result))}${e.result === 'stopped' && e.reason ? esc(' : ' + tt(M.own(TX.zoneError, e.reason) || TX.zoneError.unknown)) : ''}</li>`; // SOG-0837 : une construction arrêtée par une erreur dit son motif en MOTS (jamais le code du lanceur)
}
/** Le « Détail de la base » (SOG-0229, lot 4) : UN pli fermé, au pied de l'écran, qui range ce qui se lit sans rien faire — la couverture par pays, l'inventaire des données du poste, le journal ; chacun garde son propre pli et sa lecture à l'ouverture. */
function baseDetailHtml() {
  const parts = covTableHtml() + inventoryHtml() +
    journalHtml(); // chacun est un chapitre (detail-coverage, detail-inventory, detail-journal) : '' au-dessus du niveau de la page
  if (!parts) return ''; // aucun de ses trois chapitres n'est de ce niveau : pas même le pli
  return foldTag({
    cls: 'd-lc d-bdetail',
    attrs: {
      'data-base-detail': true
    },
    key: 'bdetail',
    open: S.baseDetailOpen,
    head: `<span class="d-lct">${esc(tt(TX.bdet.title))}</span><i class="d-chev" aria-hidden="true"></i>`,
    body: `
    <p class="f-muted">${esc(tt(TX.bdet.hint))}</p>${parts}`
  });
}
/** Le journal, replié, au pied de l'écran : les opérations les plus récentes d'abord. */
function journalHtml() {
  return chap('detail-journal', foldTag({
    cls: 'f-card d-journal',
    attrs: {
      'data-journal': true
    },
    key: 'journal',
    open: S.journalOpen,
    title: tt(TX.journal),
    body: `
    ${S.journal.length ? `<ul class="d-ops">${[...S.journal].reverse().map(opHtml).join('')}</ul>` : `<p class="f-muted">${esc(tt(TX.journalEmpty))}</p>`}`
  }));
}
/** Redessine le journal seul. */
function renderJournal() {
  const el = S?.body?.querySelector('[data-journal]');
  if (el && S.d) keepScroll(S.body, () => el.outerHTML = journalHtml());
}
/** Écrit l'opération au journal (cache/data/journal.json, les 50 dernières) et redessine le journal. */
export function journalWrite(entry, replace = false) {
  const list = replace ? M.journalSet(S.journal, entry) : M.journalAdd(S.journal, entry);
  if (list === S.journal) return;
  S.journal = list;
  S.ctx.data.put(JOURNAL, {
    ops: list,
    updated_at: new Date().toISOString()
  }).catch(() => {});
  renderJournal();
}
