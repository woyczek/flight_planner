// Le style de la vue des fiches (modules/aircraft/sheets.js), sorti tel quel de sheets.js (I65, 23 déc. 2026) : lu par module.js par
// sheets.js, qui le réexporte.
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
[data-module="aircraft"] .ac-rpmcell{display:inline-block;width:min-content;text-align:left;vertical-align:top} /* un champ de la table de l'ordinateur et sa phrase : à son bord gauche, à sa largeur */
[data-module="aircraft"] tfoot .ac-rpmcell{width:calc(7 * var(--sog-field-text));white-space:nowrap} /* l'aide au pied : la largeur du champ (7em à --sog-field-text), à gauche sous le premier débit */
/* la phrase sous un champ et l'aide « Au moins une des trois valeurs. » (K2856) : une seule taille aux deux largeurs, --sog-size-s du
   texte de la page (la table est déjà à --sog-size-s : 1em y vaut la même taille), l'encre ordinaire ; .f-field-say de Frame les reprendra */
.f-modal.ac-rpmdlg small[data-rpmhelp],.f-modal.ac-rpmdlg small[data-rpmfault]{display:block;font-size:var(--sog-size-s)}
[data-module="aircraft"] td small[data-rpmfault],[data-module="aircraft"] td small[data-rpmhelp]{display:block;font-size:1em}
[data-module="aircraft"] td small[data-rpmfault]{white-space:normal}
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
