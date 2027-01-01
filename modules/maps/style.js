// V3 maps — règles de style du module Carte (modules/maps/SPEC.md § 4, § 7, § 17), posées dans la racine au montage. Elles ne
// font que placer : les couleurs sont les jetons du cadre (--sog-…) et ses primitives (.f-sheet, .f-overlay, .f-card).
// Le panneau des modes et les icônes des modes sont dans la couche de superposition du cadre (.f-overlay, sœur de la racine) :
// leurs règles la nomment.

import *
as MCH from '../fuel/mission_chip.js'; // SOG-0617 : la puce « Mission <ID> » est celle de Carburant (un seul composant : son style est posé ici aussi)

export const STYLE = `
/* L'ÉCRAN EST FIXE (meta.fixed) : la racine est une colonne à la hauteur de la vue du cadre, rien n'en dépasse ni ne fait
   défiler la page — en-tête du cadre · carte (prend ce qui reste ; ses boutons sont dans la couche de superposition du cadre,
   frame/INTEGRATION.md § 9.3) · feuille de données de hauteur fixe · barre du cadre ; ce qui est plus grand défile DANS sa zone. La racine est isolée (z-index des boutons de la carte, 3 à 8,
   gardés sous l'en-tête et la barre du bas du cadre, dans le volet de la vue double aussi). Hors vue fixe (volet,
   page d'essai) la hauteur est donnée plus bas. */
[data-module="maps"]{display:flex;flex-direction:column;min-height:0;overflow:hidden;isolation:isolate}
[data-module="maps"] .mp-sr{position:absolute;top:0;left:0;width:1px;height:1px;margin:0;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
[data-module="maps"] .mp-main{flex:1 1 0;min-height:0;display:flex;flex-direction:column}
[data-module="maps"] .mp-follow{flex:none;background:var(--sog-surface);border-top:1px solid var(--sog-border);display:flex;flex-direction:column;min-width:0}
[data-module="maps"] .mp-follow[hidden]{display:none}
[data-module="maps"] .mp-follow .mp-fl-why{font-weight:400;font-size:14px;line-height:1.25;padding-top:4px;padding-bottom:4px;margin:0;align-items:center}
[data-module="maps"] .mp-fl-line{display:flex;flex-wrap:wrap;align-items:center;gap:2px 10px;min-height:48px;padding:6px 14px;font:inherit;font-weight:600;color:var(--sog-fg);background:none;border:0;text-align:left;cursor:pointer;width:100%;box-sizing:border-box}
[data-module="maps"] .mp-fl-a{flex:1 1 auto;min-width:0}
[data-module="maps"] .mp-fl-gps{flex:1 0 100%;order:3;font-weight:400;font-size:13px;color:var(--sog-warn,#7d4e00)} /* SOG-0906 : « D'après le plan … » sur sa propre ligne, sous le prochain point (dans la colonne de 340 px elle lui prenait toute la place : un mot par ligne) */
[data-module="maps"] .mp-fl-ch{flex:none;color:var(--sog-muted);font-size:14px}
/* SOG-0381 : l'entrée qui vient (l'état PROCHE, « Bientôt » et sa forme courte repliée « ZZEX_APP 2 min ») à l'encre d'avertissement du design, en gras :
   c'est l'information « c'est maintenant » ; « Dans » à l'encre du thème ; P3 (l'ergonome, 22 déc. 2026) : jamais à la teinte d'un réseau, la pastille du
   réseau devant chaque ligne le dit (atc.js atcChip : teinte, lettre et liseré blancs, comme sur la Carte) */
[data-module="maps"] .mp-fl-s.mp-fl-warn{color:var(--sog-warn,#7d4e00);font-weight:600}
[data-module="maps"] .mp-fl-s.mp-fl-atc{color:var(--sog-fg)}
[data-module="maps"] .mp-fl-s.mp-fl-atc[data-atc="soon"]{color:var(--sog-warn,#7d4e00);font-weight:600}
[data-module="maps"] .mp-fl-atcs{flex:none;color:var(--sog-warn,#7d4e00);font-weight:600;font-size:14px;white-space:nowrap}
[data-module="maps"] .mp-atc-chip{display:inline-block;box-sizing:border-box;width:15px;height:15px;margin:0 5px 0 0;border:1px solid #fff;vertical-align:-1px;text-align:center;font:600 10px/13px system-ui,sans-serif;color:#fff}
[data-module="maps"] .mp-atc-chip::before{content:attr(data-letter)}
/* SOG-0363 : déplié au téléphone, le suivi laisse à la carte la moitié de la hauteur utile du module (D239) : la moitié de la zone de la carte, moins la demi-poignée du volet replié
   qui est hors de cette zone (SOG-0843 L1 : « Direct vers… » et « Aides radio » l'allongent assez pour atteindre ce plafond ; il défile dedans) */
[data-module="maps"] .mp-follow{max-height:calc(50% - 28px);min-height:0}
[data-module="maps"] .mp-fl-full{padding:0 14px 12px;overflow:auto;min-height:0;flex:1 1 auto}
[data-module="maps"] .mp-fl-sec{border-top:1px solid var(--sog-border);padding:9px 0}
[data-module="maps"] .mp-fl-k{font-size:12px;letter-spacing:.04em;text-transform:uppercase;color:var(--sog-muted)}
[data-module="maps"] .mp-fl-v{font-weight:600;font-size:17px}
[data-module="maps"] .mp-fl-s{color:var(--sog-muted);font-size:14px}
[data-module="maps"] .mp-fl-band{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:4px}
[data-module="maps"] .mp-fl-band>div{border:1px solid var(--sog-border);border-radius:8px;padding:6px 8px;min-width:0}
[data-module="maps"] .mp-fl-band .mp-fl-k{font-size:11px}
[data-module="maps"] .mp-fl-band .mp-fl-v{font-size:14px;line-height:1.25}
/* SOG-0843 : la ligne d'instruments sous le bandeau (la maquette vol_en_cours.html) — le nom et sa valeur à la suite, la source et l'âge dessous ;
   le balisage est celui de Carburant (instruments.js : .fu-cells, .fu-off, .fu-src, .fu-lost), la mise en page celle de la Carte */
[data-module="maps"] .mp-fl-inst:not([hidden]){display:block;margin-top:8px;padding:6px 8px;background:color-mix(in srgb,var(--sog-fg) 4%,var(--sog-surface));border:1px solid var(--sog-border);font-variant-numeric:tabular-nums}
[data-module="maps"] .mp-fl-inst .fu-cells{display:flex;flex-wrap:wrap;gap:2px 14px;font-size:15px}
[data-module="maps"] .mp-fl-inst .fu-cells>div{display:flex;align-items:baseline;gap:5px;white-space:nowrap;min-width:0}
[data-module="maps"] .mp-fl-inst .fu-cells b{font-weight:600}
[data-module="maps"] .mp-fl-inst .fu-off b{color:var(--sog-muted);font-weight:400}
[data-module="maps"] .mp-fl-inst .fu-src{margin:3px 0 0;font-size:13px;color:var(--sog-muted)}
[data-module="maps"] .mp-fl-inst .fu-src.fu-lost{color:var(--sog-warn,#7d4e00);font-weight:600}
/* SOG-0843 L1 (la maquette modules/maps/maquette/vol_en_cours.html) : « Direct vers… » et « Aides radio » sous le bandeau ; une ligne d'aide : indicatif, fréquence et genre,
   relèvement et distance ; la ligne touchée : un contour et un fond ambrés (le point de la carte a le même anneau) */
[data-module="maps"] .mp-fl-grp{margin-top:18px;padding-top:12px;border-top:1px solid var(--sog-border)}
[data-module="maps"] .mp-fl-h{margin:0 0 6px;font-size:13px;letter-spacing:.04em;text-transform:uppercase;color:var(--sog-muted);font-weight:600}
[data-module="maps"] .mp-fl-btn{width:100%;min-height:var(--sog-touch,44px);padding:0 16px;text-align:left;font:inherit;color:var(--sog-fg);background:var(--sog-surface);border:1px solid var(--sog-border);cursor:pointer}
[data-module="maps"] .mp-fl-say{margin:2px 0 6px;color:var(--sog-muted);font-size:14px}
[data-module="maps"] .mp-fl-aids{list-style:none;margin:0;padding:0}
[data-module="maps"] .mp-fl-aid{display:grid;grid-template-columns:3.4em 1fr auto;gap:0 10px;align-items:center;width:100%;min-height:var(--sog-touch,44px);padding:4px 8px;font:inherit;color:var(--sog-fg);text-align:left;background:none;border:0;border-bottom:1px solid var(--sog-border);cursor:pointer;font-variant-numeric:tabular-nums}
[data-module="maps"] .mp-fl-aid b{font-size:16px}
[data-module="maps"] .mp-fl-aid>span:nth-child(2){white-space:nowrap}
[data-module="maps"] .mp-fl-f{font-weight:600}
[data-module="maps"] .mp-fl-g{color:var(--sog-muted);font-size:14px}
[data-module="maps"] .mp-fl-d{text-align:right;white-space:nowrap}
[data-module="maps"] .mp-fl-aid[aria-pressed="true"]{outline:2px solid #e8a100;outline-offset:-2px;background:#fff6dc;color:#1b1f24}
[data-module="maps"] .mp-fl-aid[aria-pressed="true"] .mp-fl-g{color:#4a3500}
@media (hover:hover) and (pointer:fine){
  [data-module="maps"] .mp-fl-aid:hover{background:var(--sog-hover,rgba(127,127,127,.12))}
}
/* SOG-0843 L2, SOG-0850 (la refonte du bloc, 09/12) : trois niveaux sans boîtes emboîtées — le pli d'un terrain (un bandeau teinté, en gras), le sous-pli (un
   intertitre léger, sans cadre), les lignes (des filets fins) ; le contenu d'un pli décalé à droite avec un filet vertical, le sous-pli une fois de plus */
[data-module="maps"] .mp-fl-fold{margin-bottom:6px}
/* le chevron du pli est celui de la suite (frame/design/primitives.css, summary::before) */
[data-module="maps"] .mp-fl-fold>summary{min-height:var(--sog-touch,44px);display:flex;align-items:center;gap:8px;padding:0 10px;cursor:pointer;font-weight:700;list-style:none;background:color-mix(in srgb,var(--sog-fg) 7%,var(--sog-surface));border:1px solid var(--sog-border)}
[data-module="maps"] .mp-fl-in{margin-left:10px;border-left:3px solid color-mix(in srgb,var(--sog-fg) 22%,var(--sog-surface))}
[data-module="maps"] .mp-ad-charts>.mp-fl-in{margin-left:0}
[data-module="maps"] .mp-fl-sub>summary{height:38px;line-height:38px;flex-wrap:wrap;row-gap:0;overflow:hidden;display:flex;align-items:center;gap:6px;padding:0 10px;cursor:pointer;list-style:none;font-size:13px;letter-spacing:.04em;text-transform:uppercase;color:var(--sog-muted);font-weight:600;border-bottom:1px solid var(--sog-border)}
[data-module="maps"] .mp-fl-sub>.mp-fl-charts{margin-left:12px;border-left:1px dashed color-mix(in srgb,var(--sog-fg) 30%,var(--sog-surface))}
[data-module="maps"] .mp-fl-n{color:var(--sog-muted);font-weight:400}
/* SOG-0851 : la ligne de tête « Cartes VAC pas encore sur ce poste » : l'avertissement des marques (périmé), sans cadre */
[data-module="maps"] .mp-fl-vac0{margin:0 0 8px;color:var(--sog-warn,#7d4e00);font-weight:600}
[data-module="maps"] .mp-fl-charts{list-style:none;margin:0;padding:0}
/* une ligne par carte, 38 px au téléphone : le titre (le lien, la cible : toute la ligne hors du symbole) coupé à la fin, « périmé », le symbole */
[data-module="maps"] .mp-fl-row{display:flex;flex-wrap:wrap;align-items:center;gap:0 8px;min-height:38px;box-sizing:border-box;padding:0 4px 0 10px;border-bottom:1px solid var(--sog-border)}
/* « Caler à la main » (f-tap du cadre, sa zone de 44) : la zone s'arrête au bas de SA ligne — un toucher sur la ligne suivante n'ouvre jamais le calage de celle-ci (l'ergonome, 22/12, K2420) */
[data-module="maps"] :is(.mp-fl-row,.mp-fl-say):has(a.f-tap[data-calibrate]){clip-path:inset(-8px -8px 0 -8px)}
[data-module="maps"] .mp-fl-row>.mp-fl-open{flex:1 1 0;min-width:0;align-self:stretch;display:flex;align-items:center;color:var(--sog-accent);text-decoration:none}
/* SOG-0903 : la ligne de la carte que le lanceur garde, sous son titre */
[data-module="maps"] .mp-fl-kept{flex:0 0 100%;order:9;box-sizing:border-box;padding:0 0 6px;font-size:12px;color:var(--sog-muted)}
[data-module="maps"] .mp-fl-row .mp-fl-t{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap} /* un titre d'une pièce ; celui d'une feuille est en deux morceaux (.mp-sn) */
/* le libellé d'une feuille (chart_overlay.js sheetLabelHtml, l'ergonome, 23 déc. 2026) : ce que c'est (a), puis quelle feuille (b) ; b passe à la ligne ENTIER quand les
   deux ne tiennent pas, seul a se coupe. Le « · » de b est dans sa marge de gauche : en tête de ligne, la boîte décalée (mp-sn-i) le pousse hors de mp-sn, qui le cache */
[data-module="maps"] .mp-sn{display:block;min-width:0;overflow:hidden}
[data-module="maps"] .mp-sn-i{display:flex;flex-wrap:wrap;margin-left:-.8em}
[data-module="maps"] .mp-sn-a{flex:0 1 auto;min-width:0;padding-left:.8em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
[data-module="maps"] .mp-sn-b{flex:none;padding-left:.8em;white-space:nowrap}
[data-module="maps"] .mp-sn-d{display:inline-block;width:.8em;margin-left:-.8em;text-align:center}
/* SOG-0850 : la section « Cartes » de la fiche d'un terrain (la maquette validée) : l'intitulé de piste d'un pli de plus de sept cartes, les lignes « non calées » et « pas encore lues », l'intertitre « Points de report VFR » */
[data-module="maps"] .mp-fl-charts>li.mp-fl-rwy{display:block;padding:10px 10px 2px;border-bottom:1px solid var(--sog-border);font-size:13px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;color:var(--sog-muted)}
[data-module="maps"] .mp-ad-charts{margin-top:6px}
[data-module="maps"] .mp-fl-say,[data-module="maps"] .mp-dbody .mp-fl-say{margin:6px 10px 8px;font-size:14px}
/* SOG-0850 (l'ergonome, 09/12) : « Cartes périmées : cycle du … » sous le titre, « · périmées » dans un intertitre, en couleur d'avertissement */
[data-module="maps"] .mp-fl-oldall,[data-module="maps"] .mp-dbody .mp-fl-oldall,[data-module="maps"] .mp-fl-subold,[data-module="maps"] .mp-fl-cyc{color:var(--sog-warn,#7d4e00);font-weight:600}
[data-module="maps"] .mp-dbody .mp-ad-charts .mp-fl-vac0{margin:0 0 8px}
[data-module="maps"] .mp-vfr-h{margin-top:14px}
/* SOG-0850 : « Superposer » / « Retirer », un symbole de 32 px à droite (plein et teinté quand la carte est posée) ; la pastille de la carte posée en haut à gauche de la carte */
[data-module="maps"] .mp-fl-lay{flex:none;width:32px;height:32px;min-height:0;min-width:0;display:inline-flex;align-items:center;justify-content:center;padding:0;border:1px solid var(--sog-border);background:var(--sog-surface);color:var(--sog-fg);cursor:pointer}
[data-module="maps"] .mp-fl-lay[aria-pressed="true"]{background:var(--sog-accent);border-color:var(--sog-accent);color:var(--sog-accent-ink,#fff)}
[data-module="maps"] .mp-lay-chip,[data-module="maps"] .mp-cs-chip{position:absolute;left:10px;top:10px;z-index:3;display:flex;align-items:stretch;gap:8px;max-width:calc(100% - 20px);padding:0 0 0 12px;background:var(--sog-surface);color:var(--sog-fg);border:1px solid var(--sog-border);box-shadow:0 1px 3px rgba(0,0,0,.2);font-weight:600;box-sizing:border-box}
/* la pastille de la carte posée : la ligne du titre (et son « × »), puis celle du curseur d'opacité commun (frame/lib/opacity_slider.js), sans libellé écrit ; la piste
   prend la largeur de la pastille et 44 px de haut (l'ergonome, 16 déc. 2026) */
[data-module="maps"] .mp-lay-chip{flex-direction:column;gap:0}
[data-module="maps"] .mp-lay-r{display:flex;align-items:stretch;gap:8px;min-width:0}
[data-module="maps"] .mp-lay-op{gap:8px;padding:0 12px 0 0;border-top:1px solid var(--sog-border);font-weight:600}
[data-module="maps"] .mp-lay-op input{flex:1 1 auto;min-width:96px;height:var(--sog-touch,44px);margin:0;cursor:pointer}
[data-module="maps"] .mp-lay-c{flex:1 1 auto;min-width:0;display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;padding:6px 0}
/* le titre (un bouton : il amène la vue sur la carte) : le libellé de la feuille en deux morceaux (.mp-sn) — le terrain et le genre en gras, le nom en maigre ; les marques sur une ligne quand elles tiennent */
[data-module="maps"] .mp-lay-t{display:flex;align-items:baseline;gap:0 6px;max-width:100%;min-width:0;min-height:var(--sog-touch,44px);padding:0;font:inherit;font-weight:600;color:inherit;background:none;border:0;text-align:left;cursor:pointer}
/* ce que c'est, sur la pastille : quand la place manque, le terrain et le genre (mp-lay-k) cèdent d'abord, la désignation (mp-lay-n) en dernier — la piste ne se perd pas */
[data-module="maps"] .mp-lay-t .mp-sn-a{display:flex;gap:0 .3em}
[data-module="maps"] .mp-lay-k{flex:0 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
[data-module="maps"] .mp-lay-n{flex:0 .001 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:400}
[data-module="maps"] .mp-lay-t>span{align-self:center}
[data-module="maps"] .mp-lay-m{display:flex;flex-wrap:wrap;gap:4px 8px;min-width:0}
[data-module="maps"] a.mp-lay-auto{position:relative;text-decoration:underline;text-underline-offset:2px}
/* SOG-0961 : la marque en lien, une cible de 44 px (--sog-touch) sans changer son dessin */
[data-module="maps"] a.mp-lay-auto::after{content:'';position:absolute;left:50%;top:50%;width:max(100%,var(--sog-touch,44px));height:var(--sog-touch,44px);transform:translate(-50%,-50%)}
[data-module="maps"] .mp-lay-old,[data-module="maps"] .mp-lay-auto{flex:none;padding:1px 6px;border:1px solid currentColor;color:var(--sog-warn,#7d4e00);font-size:13px;font-weight:600;white-space:nowrap}
[data-module="maps"] .mp-lay-chip [data-lay-off],[data-module="maps"] .mp-cs-chip [data-cs-off]{flex:none;min-width:var(--sog-touch,44px);min-height:var(--sog-touch,44px);border:0;border-left:1px solid var(--sog-border);background:none;color:inherit;font:inherit;font-size:20px;cursor:pointer}
/* la bannière de la procédure consultée (consult.js) : celle de la carte posée, hors de la colonne des boutons de droite ; son texte passe à la ligne plutôt que d'être coupé */
[data-module="maps"] .mp-cs-chip{max-width:calc(100% - 76px)}
[data-module="maps"] .mp-cs-t{min-width:0;overflow-wrap:anywhere}
/* SOG-0843 « périmé » : la marque de la maquette (vol_en_cours_perime_390.png), un contour ambré et le mot, à la suite du titre */
[data-module="maps"] .mp-fl-old{flex:none;display:inline-block;padding:0 5px;border:1px solid currentColor;color:var(--sog-warn,#7d4e00);font-size:12px;font-weight:600;white-space:nowrap;vertical-align:1px}
@media (min-width:1000px){
  [data-module="maps"] .mp-main{flex-direction:row}
  [data-module="maps"] .mp-main>.mp-box{flex:1 1 0;min-width:0}
  [data-module="maps"] .mp-follow{max-height:none;width:340px;border-top:0;border-left:1px solid var(--sog-border);overflow:auto}
  [data-module="maps"] .mp-fl-line{font-size:15px}
  [data-module="maps"] .mp-fl-full{max-height:none;flex:1}
  /* SOG-0843 L2 : la colonne du vol prend toute la hauteur du module, à côté de la carte ET de la feuille (le profil ouvert ne la coupe plus) :
     la racine devient une grille de deux colonnes, .mp-main s'efface (display: contents) et la feuille reste sous la carte seule ; jamais en
     paysage (html.f-land : la feuille y est déjà une colonne à droite, primitives.css), ni dans le volet ni dans une vue double (F128 : à 1280 le
     volet de 513 px laissait 173 px à la carte et la poignée de la feuille ne la déplaçait plus ; la Carte seule dans la vue, rien d'autre) */
  html:not(.f-land) [data-module="maps"].mp-has-follow:not(.mp-tuning):not(.f-pane>*,.f-split>*){display:grid;grid-template-columns:minmax(0,1fr) auto;grid-template-rows:minmax(0,1fr) auto}
  html:not(.f-land) [data-module="maps"].mp-has-follow:not(.mp-tuning):not(.f-pane>*,.f-split>*)>.mp-main{display:contents}
  html:not(.f-land) [data-module="maps"].mp-has-follow:not(.mp-tuning):not(.f-pane>*,.f-split>*) .mp-main>.mp-box{grid-column:1;grid-row:1}
  html:not(.f-land) [data-module="maps"].mp-has-follow:not(.mp-tuning):not(.f-pane>*,.f-split>*) .mp-main>.mp-follow{grid-column:2;grid-row:1/span 2;min-height:0}
  html:not(.f-land) [data-module="maps"].mp-has-follow:not(.mp-tuning):not(.f-pane>*,.f-split>*)>.mp-data{grid-column:1;grid-row:2;min-width:0}
}
/* à la souris, sur la colonne : des cibles de 32 px, comme les autres listes de la colonne (la maquette) ; au doigt elles gardent 44 px */
/* SOG-0843 (paysage) : le suivi est le contenu au repos de la colonne de la feuille ; il défile dedans ; écarté quand autre chose la prend */
html.f-land [data-module="maps"] .mp-data>.mp-follow{max-height:none;flex:1 1 auto;min-height:0;overflow:auto;border-top:0}
[data-module="maps"] .mp-follow.mp-fl-away{display:none}
@media (min-width:1000px) and (pointer:fine){
  [data-module="maps"] .mp-fl-btn,[data-module="maps"] .mp-fl-aid,[data-module="maps"] .mp-fl-fold>summary{min-height:32px}
  [data-module="maps"] .mp-fl-row{min-height:32px}
  [data-module="maps"] .mp-fl-sub>summary{height:32px;line-height:32px}
  [data-module="maps"] .mp-fl-lay{width:28px;height:28px}
  [data-module="maps"] .mp-lay-chip [data-lay-off],[data-module="maps"] .mp-cs-chip [data-cs-off]{min-width:32px;min-height:32px}
  [data-module="maps"] .mp-lay-chip .mp-lay-t{min-width:0}
}
[data-module="maps"] .mp-box{position:relative;flex:1 1 0;min-height:0;border:solid var(--sog-border);border-width:1px 0;overflow:hidden;background:var(--mp-base,var(--sog-bg));touch-action:none}
[data-module="maps"] .mp-map{position:absolute;inset:0}
[data-module="maps"] canvas.mp-over{position:absolute;left:0;top:0;pointer-events:none}
[data-module="maps"] svg.mp-live{position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none;overflow:hidden}
[data-module="maps"] svg.mp-live[hidden]{display:none}
[data-module="maps"] .mp-prof{position:relative;flex:1 1 0;min-height:0;border:1px solid var(--sog-border);border-radius:var(--sog-radius);overflow:hidden;background:var(--sog-chart-bg);touch-action:none;cursor:crosshair}
[data-module="maps"] .mp-prof canvas{position:absolute;inset:0;width:100%;height:100%}
/* la ligne du curseur, vide sans curseur, laisse sa hauteur au profil : pas de blanc entre le profil et les notes (l'ergonome, 29 déc. 2026) */
[data-module="maps"] .mp-strip:empty{display:none}
[data-module="maps"] .mp-strip{flex:none;height:34px;overflow-y:auto;font-size:var(--sog-size-xs);line-height:16px;padding:1px 0;font-variant-numeric:tabular-nums}
/* au téléphone en portrait, la ligne du curseur se pose SUR le haut du profil : le profil ne change pas de hauteur sous le doigt (l'ergonome, 23 déc. 2026) */
@media (max-width:999px) and (orientation:portrait){
[data-module="maps"] .mp-dprof{position:relative}
[data-module="maps"] .mp-strip{position:absolute;left:10px;right:10px;top:4px;z-index:2;height:auto;max-height:34px;padding:1px 6px;background:var(--sog-surface);border:1px solid var(--sog-border);pointer-events:none}
}
[data-module="maps"] .mp-box{container-type:inline-size}
:is([data-module="maps"],.f-overlay) .mp-choice{display:grid;place-items:center;width:var(--sog-touch);height:var(--sog-touch);min-height:0;padding:0;border:1px solid var(--sog-border);border-radius:var(--sog-radius);background:var(--sog-surface);color:var(--sog-fg);font:inherit;cursor:pointer}
.f-overlay .mp-mode-opts{position:absolute;right:60px;top:8px;z-index:8;pointer-events:auto;display:flex;gap:4px;padding:4px;width:max-content;max-width:calc(100cqw - 16px);flex-wrap:wrap;box-sizing:border-box;border:1px solid var(--sog-border);border-radius:var(--sog-radius);background:var(--sog-surface);box-shadow:0 4px 12px #0000001f}
.f-overlay .mp-mode-opts[hidden]{display:none}
:is([data-module="maps"],.f-overlay) .mp-choice{border-color:transparent;border-radius:var(--sog-radius-s)}
:is([data-module="maps"],.f-overlay) .mp-choice:hover{background:color-mix(in srgb,var(--sog-accent) 12%,var(--sog-surface))}
:is([data-module="maps"],.f-overlay) .mp-choice[aria-pressed=true]{color:var(--sog-accent);background:color-mix(in srgb,var(--sog-accent) 16%,var(--sog-surface));box-shadow:inset 0 0 0 1.5px var(--sog-accent),inset 0 2px 3px #0000002e}
:is([data-module="maps"],.f-overlay) .mp-ic{display:grid;place-items:center;width:24px;height:24px}
:is([data-module="maps"],.f-overlay) .mp-ic svg{width:20px;height:20px}
:is([data-module="maps"],.f-overlay) .mp-ifr{display:flex;align-items:center;justify-content:center;box-sizing:border-box;width:26px;height:20px;font-size:11px;font-weight:700;letter-spacing:.3px;line-height:1}
:is([data-module="maps"],.f-overlay) .mp-ceil{border-top:2px solid currentColor;padding-top:1px}
:is([data-module="maps"],.f-overlay) .mp-floor{border-bottom:2px solid currentColor;padding-bottom:1px}
:is([data-module="maps"],.f-overlay) .mp-topo{display:block;position:relative;box-sizing:border-box;width:29px;height:29px;overflow:hidden;transform:scale(.72)}
:is([data-module="maps"],.f-overlay) .mp-topo>span{position:absolute;box-sizing:border-box;border:1.6px solid currentColor;border-radius:46% 54% 36% 64% / 36% 62% 38% 64%;transform:rotate(-38deg)}
:is([data-module="maps"],.f-overlay) .mp-topo>span:nth-child(1){width:40px;height:53px;left:-11px;top:-8px}
:is([data-module="maps"],.f-overlay) .mp-topo>span:nth-child(2){width:30px;height:41px;left:-6px;top:0}
:is([data-module="maps"],.f-overlay) .mp-topo>span:nth-child(3){width:20px;height:29px;left:-1px;top:8px}
:is([data-module="maps"],.f-overlay) .mp-topo>span:nth-child(4){width:10px;height:16px;left:4px;top:16px}
:is([data-module="maps"],.f-overlay) .mp-mil{color:var(--sog-err)}
:is([data-module="maps"],.f-overlay) .mp-ic-cam svg{fill:currentColor}
:is([data-module="maps"],.f-overlay) .mp-mil:hover,:is([data-module="maps"],.f-overlay) .mp-choice.mp-mil[aria-pressed=true]{background:color-mix(in srgb,var(--sog-err) 12%,var(--sog-surface));color:var(--sog-err);box-shadow:inset 0 0 0 1.5px var(--sog-err),inset 0 2px 3px #0000002e}
[data-module="maps"] .mp-tip{position:absolute;z-index:4;max-width:min(92%,340px);padding:6px 8px;margin:0;font-size:.88em;line-height:1.35;pointer-events:none;box-shadow:0 2px 8px #0003}
[data-module="maps"] .mp-tip>div+div{margin-top:4px}
[data-module="maps"] .mp-howto{display:none;position:absolute;z-index:3;top:8px;left:8px;max-width:min(78%,360px);padding:4px 8px;font-size:12px;line-height:1.35;background:var(--sog-chart-bg);color:var(--sog-fg);border:1px solid var(--sog-border);border-radius:var(--sog-radius-s);box-shadow:0 2px 8px #0003}
[data-module="maps"].mp-editing .mp-howto{display:block}
[data-module="maps"] .mp-howto>summary{cursor:pointer;font-weight:600}
[data-module="maps"] .mp-howto>p{margin:6px 0 0}
[data-module="maps"] .mp-tip.mp-hover{max-width:min(80%,320px);padding:3px 6px;font-size:11.5px;line-height:1.3;background:color-mix(in srgb,var(--sog-chart-bg) 65%,transparent);color:var(--sog-fg);border:1px solid var(--sog-border);border-radius:var(--sog-radius-s);box-shadow:none}
[data-module="maps"] .mp-tip.mp-hover>div{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin:0}
[data-module="maps"] .mp-tip.mp-hover>.mp-also{color:var(--sog-muted)}
[data-module="maps"] .mp-tip.mp-hover>.mp-row{white-space:normal;overflow:visible;text-overflow:clip}
[data-module="maps"] .mp-prof .mp-tip.mp-hover,[data-module="maps"] .mp-dbody .mp-tip.mp-hover{background:var(--sog-surface)}
[data-module="maps"] .mp-prof .mp-tip.mp-hover b,[data-module="maps"] .mp-dbody .mp-tip.mp-hover b{font-weight:inherit}
[data-module="maps"] .mp-prof .mp-tip.mp-hover>div,[data-module="maps"] .mp-dbody .mp-tip.mp-hover>div{white-space:normal;overflow:visible;text-overflow:clip;overflow-wrap:anywhere}
/* les couches : un contenu de la feuille (grille de cases sur deux colonnes d'un téléphone, comme celle d'Atmosphère) */
[data-module="maps"] .mp-layers{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:0 16px;font-size:.92em}
[data-module="maps"] .mp-layers .mp-picks{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 0;padding-top:8px;border-top:1px solid var(--sog-border);min-width:0}
[data-module="maps"] .mp-layers .mp-picks select{min-height:var(--sog-touch);min-width:0;width:100%;flex:1 1 150px;text-overflow:ellipsis}
[data-module="maps"] .mp-layers .mp-picks select[hidden]{display:none}
[data-module="maps"] .mp-layer-set,[data-module="maps"] .mp-layer-cx{display:contents}
[data-module="maps"] .mp-layers .mp-layer-set[hidden]{display:none}
[data-module="maps"] .mp-layers [data-layers-reset]{grid-column:1/-1;justify-self:start;margin-top:8px}
/* le groupe « Selon le vol » : ses cases dans la grille, son titre sur toute la largeur, au-dessus d'un filet */
[data-module="maps"] .mp-layers .mp-layer-mission{display:contents}
[data-module="maps"] .mp-layers .mp-layer-mission[hidden],[data-module="maps"] .mp-layers [data-lm][hidden]{display:none}
[data-module="maps"] .mp-layers .mp-lm-title{grid-column:1/-1;margin-top:8px;padding-top:8px;border-top:1px solid var(--sog-border);font-weight:600}
/* le groupe « Feu et secours » (SOG-1026, fire.js) : une cellule par famille — sa case, puis, sous son libellé, « Pas encore sur ce poste · Données » ou les lignes de ses signes */
[data-module="maps"] .mp-layers .mp-layer-fire{display:contents}
[data-module="maps"] .mp-layers .mp-lf{display:flex;flex-direction:column;min-width:0}
[data-module="maps"] .mp-layers .mp-lf-none{display:block;margin:-6px 0 6px 26px}
[data-module="maps"] .mp-layers .mp-lf-none[hidden],[data-module="maps"] .mp-lf-lg[hidden]{display:none}
[data-module="maps"] .mp-lf-lg{list-style:none;margin:-4px 0 6px;padding:0 0 0 26px;color:var(--sog-muted);font-size:var(--sog-size-s,.9em)}
[data-module="maps"] .mp-lf-lg li{display:flex;align-items:center;gap:6px;min-height:20px}
[data-module="maps"] .mp-lf-lg canvas{display:block;flex:none}
[data-module="maps"] .mp-layers label{display:flex;gap:8px;align-items:center;min-height:32px}
/* la légende des tracés VFR sous « Tours de piste VFR » (la forme de Maintenance › Cartes : échantillon puis nom) : toute la largeur, sous sa case */
[data-module="maps"] .mp-layers .mp-circ-row{grid-column:1/-1}
[data-module="maps"] .mp-circ-lg{grid-column:1/-1;list-style:none;margin:0 0 6px;padding:0 0 0 26px;color:var(--sog-muted);font-size:var(--sog-size-s,.9em)}
[data-module="maps"] .mp-circ-lg[hidden]{display:none}
/* la ligne d'une couche cochée que le zoom coupe (layers.js ZOOM_UNDER) : toute la largeur, sous sa case, alignée sur son libellé, à l'encre ordinaire ; au-dessus du
   seuil sa place reste tenue (data-off : invisible), le volet ne saute pas au zoom (§ 3.14) ; décochée, elle part */
[data-module="maps"] .mp-l-under{grid-column:1/-1;margin:0;padding:0 0 0 26px;font-size:var(--sog-size-s,.9em)}
[data-module="maps"] .mp-l-under[hidden]{display:none}
[data-module="maps"] .mp-l-under[data-off]{visibility:hidden}
[data-module="maps"] .mp-circ-lg li{display:flex;align-items:center;gap:8px;min-height:22px}
[data-module="maps"] .mp-circ-lg i{flex:none;display:flex;gap:2px;width:52px;height:12px} /* la place de trois échantillons d'encre (vfr.js circLegendSync) : toutes les lignes alignées */
[data-module="maps"] .mp-circ-lg canvas{display:block;width:28px;height:12px}
/* la ligne « Terrains » en tête des couches et, sous elle, une case par signe de terrain (layers.js adLegendSync ; l'ergonome, 23/12 K2934 et 31/12 K3558) : la case
   dans la colonne des cases, puis le signe et son mot, à l'encre des libellés */
[data-module="maps"] .mp-layers .mp-ad-row{grid-column:1/-1;display:flex;align-items:center;min-height:32px;margin-top:8px} /* la marge des titres de groupe (.mp-lm-title) */
[data-module="maps"] .mp-layers .mp-ad-shut{grid-column:1/-1;display:block;margin:0 0 4px} /* K3336 : sous « Terrains », les terrains fermés */
[data-module="maps"] .mp-layers .mp-xp-lg{grid-column:1/-1;display:flex;align-items:center;gap:6px;margin:4px 0} /* K3337 : une zone sans réseau officiel à l'écran, ses points lus dans X-Plane ; son signe devant les mots, le trait pointillé atténué des voies (l'ergonome, 30 déc. 2026) */
[data-module="maps"] .mp-layers .mp-xp-sign{flex:none}
[data-module="maps"] .mp-layers .mp-xp-lg[hidden]{display:none}
[data-module="maps"] .mp-ad-lg{grid-column:1/-1;list-style:none;margin:0 0 6px;padding:0}
[data-module="maps"] .mp-ad-lg[hidden]{display:none}
[data-module="maps"] .mp-layers .mp-ad-lg label{min-height:24px}
[data-module="maps"] .mp-ad-lg i{flex:none;display:flex;justify-content:center;width:28px}
[data-module="maps"] .mp-ad-lg canvas{display:block;flex:none}
/* SOG-0845 : la case garde sa taille, à la souris comme au doigt (un libellé sur deux lignes la faisait rétrécir) */
[data-module="maps"] .mp-layers input[type="checkbox"]{flex:none}
@media (pointer:coarse),(max-width:700px){
  /* l'ergonome, 08/12 (l'utilisateur : « les coches […] sont beaucoup trop espacées et imposantes sur tel ») : une ligne tous les 36 px et une case de 18 px ; la cible est la ligne
     entière (le libellé, sur toute la largeur de sa colonne), jamais la case seule ; un libellé sur deux lignes tient dans ses 36 px et ne décale pas sa ligne. Le plancher de 36 px
     vaut pour cette liste de cases seulement ; la case principale garde --sog-touch */
  [data-module="maps"] .mp-layers label{min-height:var(--sog-touch)}
  [data-module="maps"] .mp-layers label:not(.mp-l-main):not(.mp-l-detail){height:36px;min-height:36px;padding:0;line-height:1.15;box-sizing:border-box}
  [data-module="maps"] .mp-layers input[type="checkbox"]{width:18px;height:18px;margin:0}
  [data-module="maps"] .mp-ad-lg{margin-bottom:0} /* D377 : ses rangées à cases suivent les autres, une tous les 36 px */
}
[data-module="maps"] .mp-layers .mp-l-main{grid-column:1/-1;align-items:flex-start;border-bottom:1px solid var(--sog-border);margin-bottom:4px;padding-bottom:4px;font-weight:600}
[data-module="maps"] .mp-layers .mp-l-main small{display:block;font-weight:400}
/* Complexité : libellé, valeur et curseur sur UNE ligne de 44 px (le bloc faisait 73 px, plus 51 de phrase d'aide) ; l'aide reste
   dans l'infobulle du libellé et pour le lecteur d'écran (.mp-l-help, hors page), sans réserver de hauteur */
[data-module="maps"] .mp-layers .mp-l-detail{grid-column:1/-1;flex-wrap:nowrap;min-height:var(--sog-touch,44px);margin:0 0 4px;padding:0 0 4px;border-bottom:1px solid var(--sog-border);box-sizing:border-box}
[data-module="maps"] .mp-layers .mp-l-detail input{flex:1 1 auto;min-width:90px;margin:0}
[data-module="maps"] .mp-layers .mp-cx-end{flex:none;font-size:var(--sog-size-xs);color:var(--sog-muted)} /* « moins » et « plus » aux bouts du curseur de Complexité */
[data-module="maps"] .mp-layers .mp-l-help{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
[data-module="maps"] .mp-tune h2{margin:0 0 4px;font-size:1.1em}
[data-module="maps"] .mp-tune-now{font-variant-numeric:tabular-nums;margin:4px 0}
[data-module="maps"] .mp-tune-tabs{display:flex;gap:4px;flex-wrap:wrap;margin:6px 0 10px}
[data-module="maps"] .mp-tune-row{display:grid;grid-template-columns:minmax(9em,1fr) minmax(140px,1.4fr);gap:2px 10px;align-items:center;padding:4px 0;border-top:1px solid var(--sog-border)}
[data-module="maps"] .mp-tune-name{font-size:.92em;display:flex;align-items:center;gap:6px;cursor:pointer}
[data-module="maps"] .mp-tune-name input{width:auto;min-height:0;margin:0}
[data-module="maps"] .mp-tune-off .mp-tune-dual,[data-module="maps"] .mp-tune-off .mp-tune-range{opacity:.4}
[data-module="maps"] .mp-tune-range{grid-column:1 / -1;font-size:.82em;font-variant-numeric:tabular-nums}
[data-module="maps"] .mp-tune-dual{position:relative;height:28px}
[data-module="maps"] .mp-tune-dual input{position:absolute;inset:0;width:100%;margin:0;padding:0;border:0;box-shadow:none;background:none;pointer-events:none;-webkit-appearance:none;appearance:none;height:28px;min-height:0}
[data-module="maps"] .mp-tune-dual input::-webkit-slider-thumb{pointer-events:auto;-webkit-appearance:none;width:18px;height:18px;border-radius:50%;background:var(--sog-accent);border:2px solid var(--sog-surface);box-shadow:0 0 0 1px var(--sog-accent);cursor:pointer}
[data-module="maps"] .mp-tune-dual input::-moz-range-thumb{pointer-events:auto;width:16px;height:16px;border-radius:50%;background:var(--sog-accent);border:2px solid var(--sog-surface);cursor:pointer}
[data-module="maps"] .mp-tune-dual input:disabled::-webkit-slider-thumb{background:var(--sog-muted);box-shadow:none;cursor:default}
[data-module="maps"] .mp-tune-dual::before{content:'';position:absolute;left:0;right:0;top:13px;height:2px;background:var(--sog-border)}
[data-module="maps"] .mp-tune-mark{position:absolute;top:6px;width:2px;height:16px;margin-left:-1px;background:var(--sog-err)}
/* page de réglage (#maps?tune=1) : une page qui défile, mais DANS la racine fixe (la vue du cadre ne défile pas) : blocs en
   hauteur naturelle, la carte retrouve une hauteur d'écran, le panneau de seuils à côté sur grand écran */
[data-module="maps"].mp-tuning{overflow:auto}
[data-module="maps"].mp-tuning>*{flex:none}
[data-module="maps"].mp-tuning .mp-box{height:52vh;min-height:260px}
[data-module="maps"].mp-tuning[data-sheet] .mp-data{height:auto;transition:none}
[data-module="maps"].mp-tuning .mp-dprof{flex:none}
[data-module="maps"].mp-tuning .mp-prof{flex:none;height:240px}
[data-module="maps"].mp-tuning .mp-dbody{flex:none;height:260px}
/* la règle de la vue fixe du cadre (display: flex) est sans poids (:where, frame/INTEGRATION.md § 9.2) : pas de !important */
@media (min-width:1000px){[data-module="maps"].mp-tuning{display:grid;grid-template-columns:minmax(380px,440px) minmax(0,1fr);column-gap:16px;align-items:start;align-content:start}[data-module="maps"].mp-tuning>*{grid-column:2}[data-module="maps"].mp-tuning>.mp-tune{grid-column:1;grid-row:1 / span 40;position:sticky;top:8px;max-height:calc(100dvh - 90px);overflow:auto}}
.f-overlay button.f-ov-btn[data-mp]:disabled{opacity:.5;cursor:default}
.f-overlay button.f-ov-btn[data-mp=ground][hidden]{display:none}
.f-overlay button.f-ov-btn[data-mp=mode]{color:var(--sog-accent)}
.f-overlay button.f-ov-btn[data-mp=mode].mp-mil{color:var(--sog-err)}
.f-overlay button.f-ov-btn[data-mp=mode][aria-expanded=true]{box-shadow:0 0 0 1px var(--sog-accent),0 2px 8px #0000002e}
.f-overlay button.f-ov-btn[data-mp=layers][aria-expanded=true]{border-color:var(--sog-accent)}
/* l'état vide (pas de vol, mission sans carte, erreur) : UNE carte posée en haut à gauche de la zone de la carte, sous l'en-tête, avant la colonne de boutons de droite —
   elle quitte le milieu, où la carte montre le terrain habituel (l'ergonome, 24 déc. 2026) ; compacte (28 déc. 2026 : 100 px au plus à 390) : rangée 1 la phrase à gauche,
   sur deux lignes s'il le faut, et son bouton à droite sur la MÊME rangée ; rangée 2 l'état de la base, en petit, à l'encre ordinaire, aligné à gauche */
[data-module="maps"] .mp-empty{position:absolute;left:8px;top:8px;z-index:4;box-sizing:border-box;width:min(380px,calc(100% - 68px));margin:0;padding:6px 8px;text-align:left}
[data-module="maps"] .mp-empty[hidden]{display:none}
[data-module="maps"] .mp-empty p{margin:0 0 4px}
[data-module="maps"] .mp-empty p:last-child{margin:0}
[data-module="maps"] .mp-empty p:has(button){display:flex;align-items:center;justify-content:space-between;gap:8px;line-height:1.25}
[data-module="maps"] .mp-empty p > .f-btn{flex:none}
/* sa rangée 2, sans vol : le bloc d'AeroDB à l'encre ordinaire, dans la carte (pas une carte dans la carte) ; sa phrase et son geste seuls — ni la ligne des sites ni
   les sources à la main ; « Mettre à jour ma base » à droite de la phrase, sur la même rangée ; « Indiquer mon terrain habituel » sur une 3e rangée ; pendant une
   construction, pas de second bouton */
[data-module="maps"] .mp-empty [data-nobase]{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:4px 8px;margin:4px 0 0;padding:0;border:0;background:none;box-shadow:none}
[data-module="maps"] .mp-empty [data-nobase] > p{margin:0}
[data-module="maps"] .mp-empty [data-nobase] > p:not(:has(.f-btn)){flex:1 1 0;min-width:0;font-size:.8em;line-height:1.3}
[data-module="maps"] .mp-empty [data-nobase] > p:has(a.f-btn){flex-basis:100%}
[data-module="maps"] .mp-empty [data-nobase] :is([data-sites],[data-sites-more],[data-hand-block],[data-rest],[data-rest-more],[data-routes]){display:none}
[data-module="maps"] .mp-empty [data-nobase]:has([data-state=building],[data-state=stuck]) p:has(button){display:none}
[data-module="maps"] .mp-notes p:has(button){display:flex;flex-wrap:wrap;align-items:center;gap:6px}
[data-module="maps"] .mp-notes b{font-weight:700}
[data-module="maps"] .mp-notes .mp-stale{color:var(--sog-muted)}
[data-module="maps"] .mp-pcard{pointer-events:auto;display:flex;flex-direction:column;gap:4px;min-width:140px}
[data-module="maps"] .mp-pcard[hidden]{display:none}
[data-module="maps"] .mp-vfr-focus{font-weight:700;background:color-mix(in srgb,var(--sog-accent) 12%,transparent)}
[data-module="maps"] .mp-pcard .f-btn{align-self:flex-start;margin-top:4px}
[data-module="maps"] .mp-vfr-ctext{margin:0 0 8px}
[data-module="maps"] .mp-vfr-ctext>p{margin:0 0 2px}
[data-module="maps"] .mp-vfr-ctext summary{cursor:pointer;min-height:var(--sog-touch,44px);display:flex;align-items:center}
[data-module="maps"] .mp-vfr-quote{margin:0 0 2px;padding:6px 10px;border-left:3px solid var(--sog-border);overflow-wrap:anywhere}
[data-module="maps"] .mp-vfr-warn{margin:0;font-size:.9em;color:#00695c;font-style:italic}
[data-module="maps"] .mp-vfr-circ-act{display:block;margin-top:.4em}
[data-module="maps"] .mp-vfr-cl{display:block} /* the lines of the VAC read: the head, then one line per runway (circuits.js vacLine; the ergonomist, 29 Dec 2026) */
/* the sign of a type in the block of the circuits sits in the line of text (the ergonomist, 31 Dec 2026: a sign 28 px high made each line 1.5 times taller at 390); the inline size of signHtml is the drawing's */
[data-module="maps"] .mp-vfr-cl svg{height:1.2em!important;width:auto!important;max-width:2.6em;vertical-align:-.25em!important}
[data-module="maps"] .mp-vfr-circslot{min-height:calc(2lh + 1em)} /* la place réservée de la ligne du tour de piste sur un poste lent (vfr.js circSlot) : deux lignes et leur marge */
[data-module="maps"] .mp-vfr-seq{margin:2px 0 4px;padding-left:1.2em}
[data-module="maps"] .mp-vfr-pts{margin:2px 0 6px;padding:0;list-style:none;column-width:19em;column-gap:16px}
[data-module="maps"] .mp-vfr-pts li{display:grid;grid-template-columns:auto minmax(0,1fr);column-gap:6px;align-items:baseline;break-inside:avoid}
/* SOG-1002 (the ergonomist, 31 Dec 2026, LFTH): a long name wraps INDENTED under its code, never back under the dot */
[data-module="maps"] .mp-vfr-pn{min-width:0;overflow-wrap:anywhere}
[data-module="maps"] .mp-vfr-dot{display:inline-block;width:.6em;height:.6em;border-radius:50%;flex:none}
[data-module="maps"] .mp-vfr-note summary{cursor:pointer}
[data-module="maps"] .mp-vfr-note>div{white-space:pre-wrap;font-size:.85em;max-height:14em;overflow:auto;border-left:2px solid var(--sog-border);padding-left:6px}
/* la feuille de données : la primitive du cadre (frame/design/primitives.css : .f-sheet, .f-sheet-panel, .f-sheet-head, .f-sheet-grip,
   hauteurs --f-sheet-*, glisser, positions) ; ici seulement ce qu'elle contient : en-tête de 44 px (la poignée : titre de ce qu'elle
   montre ; la bascule Profil · Météo ; le ✕ d'un contenu à droite), puis le profil vertical (sa bande dessous) ou le contenu ouvert
   à sa place, puis les notes ; le contenu défile dedans */
[data-module="maps"] .mp-gapnote{margin:10px 6px;font-size:13px;line-height:1.35;color:var(--sog-muted)}[data-module="maps"] .mp-gapnote[hidden]{display:none}
[data-module="maps"] .mp-dprof{flex:1 1 0;min-height:0;display:flex;flex-direction:column;padding:0 4px}
/* l'ergonome, 14 déc. 2026 : feuille agrandie, une ligne visible sépare le pied (ses notes, le même sous chaque vue) du corps qui défile */
[data-module="maps"] .mp-notes{flex:0 1 auto;min-height:0;max-height:5.5em;overflow:auto;padding:4px 8px 6px;border-top:1px solid var(--sog-border);font-size:var(--sog-size-xs);font-variant-numeric:tabular-nums}
[data-module="maps"] .mp-notes p{margin:0 0 2px}
/* la boîte des notes sans plafond quand elle porte le bloc de la base absente (son geste entier, K2920) : la feuille agrandie la prend entière (sheetFit), jusqu'à la moitié de
   la vue, le dessin cédant la place ; au-delà seulement elle défile, et le dit (.f-scroll-hint) ; sinon 5,5 em */
[data-module="maps"] .mp-notes:has([data-nobase]){max-height:none}
/* feuille agrandie : le dessin cède sa place aux notes, jamais toute (la ligne du curseur et 60 px de profil restent) ; au-delà, la boîte des notes défile */
[data-module="maps"].f-sheet[data-sheet="expanded"] .mp-dprof{min-height:94px}
/* le bouton des notes : la pastille du cadre dans le coin, hors de la bulle */
[data-module="maps"] .mp-chips .mp-chip[data-notes]{position:relative}
[data-module="maps"] .mp-chips .mp-chip[data-notes] .f-dot{position:absolute;top:0;right:0;width:8px;height:8px}
[data-module="maps"] .mp-notes:empty{display:none}
/* SOG-0928 : le plan de navigation sous le profil (nav_view.js), dans la feuille agrandie seulement (comme la ligne de texte) : il prend la
   place qu'il lui faut, jusqu'à la moitié de la feuille, et défile dedans ; le profil garde le reste. D'abord ce qu'on tient (cap, Vi, temps :
   grands et gras), puis le second (une ligne discrète dessous ; des colonnes à droite quand le bloc a la largeur, une ligne par tronçon) */
[data-module="maps"] .mp-dbody[data-kind=nav]{overflow:hidden;margin:0 4px;padding:0;border:0}
[data-module="maps"] .mp-nav{padding:4px 6px 8px;container-type:inline-size}
[data-module="maps"] .mp-nav-table{width:100%;margin-top:4px;font-variant-numeric:tabular-nums}
[data-module="maps"] .mp-nav-table tr.mp-nav-main>td,[data-module="maps"] .mp-nav-table tr.mp-nav-why>td{border-bottom:0}
[data-module="maps"] .mp-nav-table .mp-nav-big{font-size:17px;font-weight:700}
[data-module="maps"] .mp-nav-pt{font-weight:600}
[data-module="maps"] .mp-nav-mark{font-style:italic}
[data-module="maps"] .mp-nav-table tr.mp-nav-why>td{padding:0 6px 2px}
[data-module="maps"] .mp-nav-table tr.mp-nav-sub>td{font-size:12px;padding-top:0;padding-bottom:7px}
[data-module="maps"] .mp-nav-table .mp-nw{display:none}
[data-module="maps"] .mp-nav-table .mp-nav-wide{display:none}
[data-module="maps"] .mp-nav-legend{font-size:12px}
@container (min-width:600px){[data-module="maps"] .mp-nav-table .mp-nav-narrow{display:none}[data-module="maps"] .mp-nav-table .mp-nav-wide{display:inline}[data-module="maps"] .mp-nav-table .mp-nw{display:table-cell;font-size:15px;font-weight:500;color:var(--sog-muted)}[data-module="maps"] .mp-nav-table tr.mp-nav-sub{display:none}[data-module="maps"] .mp-nav-table tr.mp-nav-main>td{border-bottom:1px solid var(--sog-border)}}
/* Les puces Profil · Météo · « i » (§ 7.1.13, 4e affinement) : toujours trois, DANS la ligne d'en-tête, à droite (plus de colonne à droite du
   dessin, qui prend toute la largeur et toute la hauteur sous la ligne). Poignée nue (position par défaut) : puces de 28 px (la hauteur et
   la zone de toucher de 44 px sont celles de la primitive du cadre, frame/INTEGRATION.md § 11) ; ligne de titre (agrandie, réduite, colonne
   paysage) : puces de 40 px. Une puce sans contenu est désactivée (atténuée), jamais retirée. Les puces sont posées au-dessus du corps
   (z-index) : la zone de toucher de la primitive mord de 8 px sur lui, que le dessin positionné recouvrirait sinon. */
[data-module="maps"] .mp-chips{position:relative;z-index:2;flex:none;display:flex;flex-direction:row;align-items:center;gap:4px;padding-right:4px}
[data-module="maps"] .mp-chips.mp-chips-l{padding:0 0 0 4px}
[data-module="maps"] .mp-chips[hidden],[data-module="maps"] .mp-chips .mp-chip[hidden],[data-module="maps"] .mp-chips .mp-lchip[hidden]{display:none}
[data-module="maps"] .mp-chips .mp-chip,[data-module="maps"] .mp-chips-l .mp-lchip{box-sizing:border-box;display:grid;place-items:center;width:40px;height:40px;min-height:0;margin:0;padding:0;border:1px solid var(--sog-border);border-radius:min(50%,calc(var(--sog-radius) * 22));background:none;color:var(--sog-muted);box-shadow:none;cursor:pointer;touch-action:manipulation}
[data-module="maps"] .mp-dhead.f-sheet-head-bare .mp-chips .mp-chip,[data-module="maps"] .mp-dhead.f-sheet-head-bare .mp-chips-l .mp-lchip{width:28px}
[data-module="maps"] .mp-chips .mp-chip .f-icon,[data-module="maps"] .mp-chips-l .mp-lchip .f-icon{width:20px;height:20px}
[data-module="maps"] .mp-dhead.f-sheet-head-bare .mp-chips .mp-chip .f-icon,[data-module="maps"] .mp-dhead.f-sheet-head-bare .mp-chips-l .mp-lchip .f-icon{width:18px;height:18px}
[data-module="maps"] .mp-chips .mp-chip:disabled,[data-module="maps"] .mp-chips .mp-chip[aria-disabled=true],[data-module="maps"] .mp-chips-l .mp-lchip:disabled{opacity:.38;cursor:default}
/* « vol entier » : un texte-bouton (pas une puce de plus, règle 13), présent seulement tant que le profil est zoomé ; 44 px de haut dans
   la ligne titrée, 28 px dans la ligne nue avec la zone de toucher de 44 px de la primitive */
[data-module="maps"] .mp-dhead .mp-chips .mp-whole{box-sizing:border-box;min-height:0;height:var(--sog-touch,44px);min-width:var(--sog-touch,44px);margin:0;padding:0 10px;border:0;border-radius:var(--sog-radius);background:none;color:var(--sog-accent);font-family:inherit;font-size:var(--sog-size-xs);font-weight:600;line-height:1;white-space:nowrap;cursor:pointer;touch-action:manipulation}
[data-module="maps"] .mp-dhead.f-sheet-head-bare .mp-chips .mp-whole{height:28px}
[data-module="maps"] .mp-chips .mp-whole[hidden]{display:none}
/* légende : un panneau translucide sur le dessin (sous la ligne d'en-tête et ses puces), fermé par la puce, un toucher ou Échap */
[data-module="maps"] .mp-legend{position:absolute;z-index:1;left:4px;right:4px;bottom:0;top:calc(var(--f-sheet-head) - 1px);box-sizing:border-box;overflow:auto;padding:8px 10px;border:1px solid var(--sog-border);border-radius:var(--sog-radius);background:color-mix(in srgb,var(--sog-surface) 86%,transparent);font-size:var(--sog-size-xs);line-height:1.3;touch-action:pan-y}
[data-module="maps"] .mp-legend[hidden]{display:none}
[data-module="maps"] .mp-dhead.f-sheet-head-bare~.mp-legend{top:var(--f-sheet-head-bare)}
[data-module="maps"] .mp-legend ul{margin:0;padding:0;list-style:none}
[data-module="maps"] .mp-legend li{display:flex;align-items:center;gap:8px;min-height:20px}
[data-module="maps"] .mp-lg-sw{flex:none;position:relative;display:block;width:26px;height:12px;--c:#888}
[data-module="maps"] .mp-lg-sym{flex:none;width:26px;text-align:center;font-style:normal;color:var(--sog-muted)}
[data-module="maps"] .mp-lg-svg{width:28px;height:14px}
[data-module="maps"] .mp-lg-svg svg{display:block}
[data-module="maps"] .mp-lg-line::after{content:'';position:absolute;left:0;right:0;top:4px;height:3px;border-radius:2px;background:var(--c)}
[data-module="maps"] .mp-lg-dash::after{content:'';position:absolute;left:0;right:0;top:5px;border-top:2px dashed var(--c)}
[data-module="maps"] .mp-lg-dashdot::after{content:'';position:absolute;left:0;right:0;top:5px;height:2px;background:repeating-linear-gradient(90deg,var(--c) 0 6px,transparent 6px 9px,var(--c) 9px 11px,transparent 11px 14px)}
[data-module="maps"] .mp-lg-vdash::after{content:'';position:absolute;left:12px;top:-2px;height:16px;border-left:1.5px dashed var(--c)}
[data-module="maps"] .mp-lg-diamond::after{content:'';position:absolute;left:8px;top:1px;width:9px;height:9px;transform:rotate(45deg);background:var(--c)}
[data-module="maps"] .mp-lg-relief{background:linear-gradient(var(--c),color-mix(in srgb,var(--c) 45%,#fff));border-top:1.5px solid #7a5a32}
[data-module="maps"] .mp-lg-band{background:color-mix(in srgb,var(--c) 16%,transparent);border:1.2px solid var(--c);box-sizing:border-box}
[data-module="maps"] .mp-lg-cons::after{content:'';position:absolute;left:5px;right:5px;top:6px;border-top:2px solid var(--c)}
[data-module="maps"] .mp-lg-cons::before{content:'';position:absolute;left:10px;top:1px;border:3px solid transparent;border-bottom:4px solid var(--c);border-top:0}
/* SOG-1002 : la ligne coule comme un texte (plus de bloc qui passe entier à la ligne, « · » en tête) ; chaque « · » tient au mot d'avant (coverage.js) */
[data-module="maps"] .mp-ad-cov{margin:0 0 6px}
[data-module="maps"] .mp-ad-cov .mp-cov-dot{margin-right:6px}
/* le niveau en gras sans être un titre : les titres de la carte du terrain (b) restent ceux de ses blocs */
[data-module="maps"] .mp-ad-cov .mp-cov-lv{font-weight:700}
[data-module="maps"] .mp-cov-dot{display:inline-block;width:.7em;height:.7em;border-radius:50%;flex:none;background:var(--sog-muted)}
[data-module="maps"] .mp-lg-pin::after{content:'';position:absolute;left:8px;top:1px;width:10px;height:10px;border-radius:50%;background:var(--c)}
[data-module="maps"] .mp-ad-proc{margin:0 0 6px;display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 6px}
/* maps.20 : « non lues » mène au geste « Lire » de la même fiche — un lien dans la phrase, pas un bouton de plus (aucun habillage de bouton du design) */
[data-module="maps"] .mp-ad-proc button.mp-ad-golink{all:unset;display:inline;font:inherit;color:var(--sog-accent);text-decoration:underline;text-underline-offset:2px;cursor:pointer}
[data-module="maps"] .mp-ad-proc button.mp-ad-golink:focus-visible{outline:2px solid var(--sog-accent);outline-offset:2px}
@media (max-width:767px){[data-module="maps"] .mp-ad-choose{flex:1 1 100%;min-height:var(--sog-touch)}}
[data-module="maps"] .mp-lg-tri::after{content:'';position:absolute;left:8px;top:1px;border:5px solid transparent;border-bottom:9px solid var(--c);border-top:0}
[data-module="maps"] .mp-chips .mp-chip[aria-pressed=true],[data-module="maps"] .mp-chips-l .mp-lchip[aria-pressed=true]{color:var(--sog-accent);border-color:var(--sog-accent);background:color-mix(in srgb,var(--sog-accent) 16%,var(--sog-surface))}
[data-module="maps"] .mp-data[hidden],[data-module="maps"] .mp-dclose[hidden],[data-module="maps"] .mp-dprof[hidden],[data-module="maps"] .mp-dbody[hidden]{display:none}
/* la coupe est dessinée à la hauteur exacte du corps, sans bord ni remplissage (§ 7.1.13) : l'axe des distances est toujours visible ;
   le défilement n'est qu'un filet de sécurité si drawSection relevait un jour sa hauteur */
/* SOG-0928 (l'ergonome, 14 déc. 2026) : la vue Plan, feuille agrandie, défile par la règle de la coupe météo, la même ; à la position
   par défaut rien ne défile (la règle de la vue Plan plus bas) */
[data-module="maps"] .mp-dbody[data-kind=weather],[data-module="maps"].f-sheet[data-sheet="expanded"] .mp-dbody[data-kind=nav]{overflow-x:hidden;overflow-y:auto;margin:0 4px;padding:0;border:0}
/* position par défaut : le corps de la feuille ne montre que le dessin (profil ou coupe), à toute sa hauteur ; la ligne de texte
   et les notes n'apparaissent qu'agrandie, sous le dessin (spécification § 7.1.9). Repliée, le cadre cache déjà tout sauf la poignée.
   La page de réglage (mp-tuning) garde tout. Le profil est dessiné à la hauteur exacte de son bloc (pas de plancher, § 7.1.13). */
[data-module="maps"].f-sheet:not([data-sheet="expanded"],.mp-tuning) :is(.mp-strip,.mp-notes){display:none}
[data-module="maps"] .mp-dprof{overflow:hidden}
[data-module="maps"] .mp-dbody[data-kind=weather] svg{display:block;cursor:crosshair}
[data-module="maps"] .mp-dbody[data-kind=weather]{touch-action:none;position:relative}
[data-module="maps"] .mp-wxmsg{margin:0;padding:6px 0}
[data-module="maps"] .mp-tofuel{display:block;margin-top:6px} /* « Ouvrir Carburant » sur sa ligne, sous la phrase entière (toFuelBtn) */
[data-module="maps"] .mp-dbody .mp-wxrun{margin:0;padding:0 4px;height:18px;line-height:18px;font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
[data-module="maps"] .mp-chips .mp-chip[aria-busy="true"]{cursor:progress;opacity:.6}
[data-module="maps"] .mp-wxlink{display:flex;align-items:center;min-height:var(--sog-touch);color:var(--sog-fg);text-decoration:none}
[data-module="maps"] .mp-wxlink span{color:var(--sog-accent);text-decoration:underline}
[data-module="maps"] .mp-dbody{overscroll-behavior:contain;box-sizing:border-box;margin:0 8px 8px;padding:6px 8px;border:1px solid var(--sog-border);border-radius:var(--sog-radius);background:var(--sog-surface);font-size:.92em;line-height:1.35}
[data-module="maps"] .mp-dbody p{margin:2px 0}
[data-module="maps"] .mp-lv-wrap{display:flex;align-items:flex-start;gap:8px 12px}
[data-module="maps"] .mp-lv-wrap[data-wide="0"]{flex-direction:column;gap:6px}
[data-module="maps"] .mp-lv-stack{flex:none;position:sticky;top:-7px;padding-top:7px;z-index:2;background:var(--sog-surface)}
[data-module="maps"] .mp-lv-wrap[data-solo="1"] .mp-lv-list{display:none}
[data-module="maps"] .mp-data[data-card="1"] .mp-notes{display:none}
[data-module="maps"] .mp-lv-wrap[data-wide="0"] .mp-lv-stack{width:100%;padding-bottom:4px;border-bottom:1px solid var(--sog-border)}
[data-module="maps"] .mp-lv-side{flex:1 1 auto;min-width:0;width:100%}
[data-module="maps"] .mp-lv-col{cursor:pointer}
[data-module="maps"] .mp-lv-also{margin:8px 0 0}
[data-module="maps"] .mp-lv-fam{margin:6px 0 0;font-size:12px}
[data-module="maps"] .mp-lv-also>p{margin:0;overflow-wrap:anywhere}
[data-module="maps"] .mp-lv{display:block;font:600 9.5px Arial,sans-serif;fill:currentColor;color:var(--sog-fg)}
[data-module="maps"] .mp-lv-list{flex:1 1 calc(2.5em + 9ch);min-width:0;margin:0;padding:0;list-style:none;column-width:19em;column-gap:16px;font-size:.95em;line-height:1.25}
[data-module="maps"] .mp-lv-list li{display:flex;gap:6px;align-items:baseline;break-inside:avoid;margin-bottom:2px;min-width:0;white-space:nowrap}
/* le texte d'une ligne : le nom, puis les niveaux et la classe (SOG-0799, l'ergonome : ce qui distingue deux espaces est à la FIN du nom,
   « TMA BORDEAUX 3 » et « TMA BORDEAUX 4 ») — 1. le nom s'écrit entier tant qu'il tient dans sa colonne : sa base est sa longueur, et les
   niveaux passent dessous AVANT toute coupe du nom ; 2. un nom plus large que la colonne revient à la ligne, entier, jamais « … » ; les
   niveaux, repassés sous le nom, y sont alignés ; 3. (suite de SOG-0799, lot de SOG-0813) un nom qui revient à la ligne est équilibré,
   ses lignes de largeurs voisines, jamais son dernier signe seul sur la seconde (text-wrap: balance) */
[data-module="maps"] .mp-lv-txt{flex:1 1 auto;min-width:0;display:flex;flex-wrap:wrap;column-gap:10px;align-items:baseline;overflow:hidden}
[data-module="maps"] .mp-lv-name{flex:0 1 auto;max-width:100%;min-width:0;white-space:normal;overflow-wrap:anywhere;text-wrap:balance}
[data-module="maps"] .mp-lv-lim{flex:none;position:relative;font-size:.92em}
[data-module="maps"] .mp-lv-n::after{content:" ·";font-weight:400}
/* le point qui sépare le nom des niveaux est posé dans l'écart avant eux : en début de seconde ligne il sort du texte (rogné) */
[data-module="maps"] .mp-lv-lim::before{content:"·";position:absolute;right:100%;width:10px;text-align:center}
[data-module="maps"] .mp-lv-n{font-weight:700;min-width:1.4em;text-align:right}
/* mode « choisir sur la carte » (choose.js) : le fond MapLibre éteint (les couches de la Carte le sont dans le dessin), puis dans la feuille la
   consigne, puis un groupe par famille du côté (piste, SID ou STAR, approche) : « Aucune » d'abord, sept lignes au plus (--mp-ch-row chacune), le reste replié sous « N autres » (la feuille est la seule
   surface qui défile, V3 § 10.30) ; la ligne
   porte la teinte de la procédure (--c), « périmé » en gris, ⚠ en orange, la ligne surlignée (data-hl) comme son tracé */
[data-module="maps"] .mp-choosing .mp-map{opacity:.45}
[data-module="maps"] .mp-dbody[data-kind=choose]{--mp-ch-row:36px}
[data-module="maps"] .mp-ch-hint{margin:0 0 4px}
[data-module="maps"] .mp-ch-list{border-top:1px solid var(--sog-border)}
[data-module="maps"] .mp-ch-grp{margin:0 0 4px}
[data-module="maps"] .mp-ch-head{margin:4px 0 0;font-size:11px;line-height:16px;font-weight:600;color:var(--sog-muted);text-transform:uppercase;letter-spacing:.04em}
[data-module="maps"] .mp-ch-fold{display:block;width:100%;min-height:28px;margin:0;padding:0 8px;border:0;border-bottom:1px solid var(--sog-border);background:none;color:var(--sog-accent);font:inherit;font-size:var(--sog-size-s);text-align:left;cursor:pointer;touch-action:manipulation}
[data-module="maps"] .mp-ch-subs{margin:0 0 0 22px;border-left:2px solid var(--c,var(--sog-border))}
[data-module="maps"] .mp-ch-row.mp-ch-sub{font-weight:600}
[data-module="maps"] .mp-ch-sums{margin:0 0 4px;border:1px solid var(--sog-border);border-radius:var(--sog-radius-s,6px)}
[data-module="maps"] .mp-ch-sum{display:flex;align-items:center;gap:8px;min-height:32px;padding:0 0 0 8px;border-bottom:1px solid var(--sog-border);box-shadow:inset 3px 0 0 var(--c,var(--sog-fg))}
[data-module="maps"] .mp-ch-sum:last-child{border-bottom:0}
[data-module="maps"] .mp-ch-sum-k{flex:none;min-width:5.5em;min-height:0;margin:0;padding:0 4px 0 0;border:0;background:none;font:inherit;font-size:var(--sog-size-s);color:var(--sog-accent);text-align:left;cursor:pointer;touch-action:manipulation}
[data-module="maps"] .mp-ch-sum-v{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:700}
[data-module="maps"] .mp-ch-row[aria-pressed=true]{background:color-mix(in srgb,var(--c,var(--sog-accent)) 20%,var(--sog-surface));box-shadow:inset 3px 0 0 var(--c,var(--sog-accent))}
[data-module="maps"] .mp-ch-dir{flex:none;display:inline-block;width:16px;text-align:center;font-size:14px;font-weight:700;line-height:14px;color:var(--sog-muted);transform:rotate(var(--r))}
[data-module="maps"] .mp-ch-off{flex:none;font-size:11px;font-weight:600;color:var(--sog-muted)}
[data-module="maps"] .mp-ch-subh{padding:2px 8px 0;font-size:11px;line-height:16px;color:var(--sog-accent)}
[data-module="maps"] .mp-ch-tag{flex:none;padding:0 4px;border:1px solid var(--sog-border);border-radius:3px;font-size:11px;line-height:16px;font-weight:600;color:var(--sog-muted)}
[data-module="maps"] .mp-ch-wind{flex:none;font-weight:600;color:var(--sog-fg);font-variant-numeric:tabular-nums}
[data-module="maps"] .mp-ch-wind[data-sev=ok]{color:var(--sog-ok)}
[data-module="maps"] .mp-ch-wind[data-sev=warn]{color:var(--sog-warn)}
[data-module="maps"] .mp-ch-wind[data-sev=alert]{color:var(--sog-err)}
[data-module="maps"] .mp-ch-wind[data-tail="1"]{text-decoration:underline;text-underline-offset:2px}
[data-module="maps"] .mp-ch-lnm{margin:2px 0 4px;font-size:12px;line-height:1.35;color:var(--sog-warn)}
[data-module="maps"] .mp-ch-fix{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin:4px 0 0;color:var(--sog-warn)}
[data-module="maps"] .mp-ch-fix .f-btn{margin:0}
/* « Terminer » en pied, toujours visible : il colle au bas du corps qui défile (parcours du 30/10, point 7) */
[data-module="maps"] .mp-ch-done{position:sticky;bottom:0;z-index:1;display:block;width:100%;min-height:var(--sog-touch);margin:4px 0 0;box-shadow:0 -6px 8px -6px #0003}
[data-module="maps"] .mp-ch-row{box-sizing:border-box;display:flex;align-items:center;gap:8px;width:100%;height:var(--mp-ch-row);min-height:0;margin:0;padding:0 8px;border:0;border-bottom:1px solid var(--sog-border);border-radius:0;background:none;color:var(--c,var(--sog-fg));font:inherit;font-weight:700;text-align:left;cursor:pointer;touch-action:manipulation}
[data-module="maps"] .mp-ch-row[data-hl="1"]{background:color-mix(in srgb,var(--c,var(--sog-accent)) 14%,var(--sog-surface))}
[data-module="maps"] .mp-ch-none{color:var(--sog-fg)}
/* SOG-0654 : la pastille (le numéro dans la teinte de la candidate, celle de la route pour la choisie), un toucher choisit, la choisie en état (« choisie pour le vol » dessous), les candidates d'une famille « Aucune » estompées */
[data-module="maps"] .mp-ch-row[data-state]{color:var(--sog-fg);font-weight:600}
[data-module="maps"] .mp-ch-row[data-state=chosen]{height:auto;min-height:var(--mp-ch-row);padding-top:3px;padding-bottom:3px;cursor:default}
[data-module="maps"] .mp-ch-row[data-state=chosen] .mp-ch-sw{width:22px;height:4px}
[data-module="maps"] .mp-ch-row[data-state=chosen]{background:color-mix(in srgb,var(--c,var(--sog-accent)) 14%,var(--sog-surface))}
[data-module="maps"] .mp-ch-row[data-faded]{opacity:.55}
[data-module="maps"] .mp-ch-n{box-sizing:border-box;flex:none;display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;border:2px solid var(--sog-border);border-radius:50%;font-size:11px;line-height:1;font-weight:700;color:var(--ink,#fff)}
[data-module="maps"] .mp-ch-n[data-n]:not([data-n="0"]){border-color:var(--c);background:var(--c)}
[data-module="maps"] .mp-ch-name small{display:block;margin-top:1px;font-size:12px;font-weight:400;color:var(--sog-muted)}
[data-module="maps"] .mp-ch-gap{margin:0;padding:2px 8px 6px;font-size:12px;line-height:1.35;color:var(--sog-muted);border-bottom:1px solid var(--sog-border)}
[data-module="maps"] .mp-gd{display:flex;flex-direction:column;gap:6px;padding:6px 8px}
[data-module="maps"] .mp-gd-q{box-sizing:border-box;width:100%;min-height:36px;padding:0 8px;border:1px solid var(--sog-border);border-radius:6px;background:var(--sog-surface);color:var(--sog-fg);font:inherit}
[data-module="maps"] .mp-gd-chips{display:flex;gap:6px;flex-wrap:wrap}
[data-module="maps"] .mp-gd-chip{min-height:32px;padding:0 10px;border:1px solid var(--sog-border);border-radius:999px;background:var(--sog-surface);color:var(--sog-fg);font:inherit;cursor:pointer}
[data-module="maps"] .mp-gd-chip[aria-pressed="true"]{border-color:var(--sog-accent);background:color-mix(in srgb,var(--sog-accent) 14%,var(--sog-surface))}
[data-module="maps"] .mp-gd-list{display:flex;flex-direction:column}
[data-module="maps"] .mp-gd-row{box-sizing:border-box;display:flex;align-items:center;gap:8px;width:100%;min-height:34px;margin:0;padding:0 8px;border:0;border-bottom:1px solid var(--sog-border);background:none;color:var(--sog-fg);font:inherit;text-align:left;cursor:pointer}
@media (pointer:coarse){[data-module="maps"] .mp-gd-row{min-height:var(--sog-touch,44px)}}
[data-module="maps"] .mp-gd-row[data-hover="1"]{background:color-mix(in srgb,var(--sog-accent) 8%,var(--sog-surface));outline:1px solid color-mix(in srgb,var(--sog-accent) 45%,transparent)}
[data-module="maps"] .mp-gd-row[data-hl="1"]{background:color-mix(in srgb,var(--sog-accent) 14%,var(--sog-surface))}
[data-module="maps"] .mp-gd-k{color:var(--sog-muted);min-width:5.5em}
[data-module="maps"] .mp-gd-no{display:none;margin-left:auto;color:var(--sog-muted);font-size:11px}
[data-module="maps"] .mp-gd-row[data-drawn="0"] .mp-gd-no{display:inline}
[data-module="maps"] .mp-lv-list li[data-wrap]{white-space:normal}
[data-module="maps"] .mp-lv-list li[data-wrap] .mp-lv-lim{flex:1 1 100%}
[data-module="maps"] .mp-lv-list li[data-wrap] .mp-lv-lim::before{content:none}
[data-module="maps"] .mp-lv-list li[data-wrap] .mp-lv-say{flex:1 1 100%}
[data-module="maps"] .mp-lv-sigsw{display:inline-block;width:12px;height:12px;flex:none;border:1.5px solid #b3261e;background:repeating-linear-gradient(-45deg,rgba(179,38,30,.30) 0 2px,rgba(179,38,30,.10) 2px 4.2px)}
[data-module="maps"] .mp-lv-sig[data-sigcls=near] .mp-lv-sigsw{border-style:dashed;background:rgba(179,38,30,.05)}
[data-module="maps"] .mp-lv-list li[data-i]{cursor:pointer}
[data-module="maps"] .mp-lv-list li[data-open="1"]{background:color-mix(in srgb,var(--sog-accent) 12%,transparent)}
[data-module="maps"] .mp-lv-list li[data-i]{position:relative}
@media (pointer:coarse){[data-module="maps"] .mp-lv-list li[data-i]::after{content:'';position:absolute;inset:-9px 0}} /* a 44 px target without changing the row's height */
[data-module="maps"] .mp-spsel{flex:none;display:flex;align-items:center;gap:4px;margin:0 0 4px;padding:2px 4px 2px 8px;font-size:12px}
[data-module="maps"] .mp-spsel[hidden]{display:none}
[data-module="maps"] .mp-spsel span{flex:1 1 auto;min-width:0;overflow-wrap:anywhere}
[data-module="maps"] .mp-spsel .mp-sp-btn{flex:none}
[data-module="maps"] .mp-sp-btn{margin-left:4px;min-height:28px;padding:0 10px}
@media (pointer:coarse){[data-module="maps"] .mp-sp-btn{min-height:var(--sog-touch,44px)}}
[data-module="maps"] .mp-sp-card{margin:8px 0;padding:8px 10px;font-size:13px;line-height:1.35;white-space:normal}
[data-module="maps"] .mp-sp-card[hidden]{display:none}
[data-module="maps"] .mp-sp-card p{margin:2px 0}
[data-module="maps"] .mp-sp-sec{margin:6px 0 0}
[data-module="maps"] .mp-sp-h{font-weight:600;margin:0}
[data-module="maps"] .mp-sp-card ul{margin:1px 0 0;padding-left:1.15em}
[data-module="maps"] .mp-sp-card li{margin:1px 0}
[data-module="maps"] .mp-sp-no{color:#b71c1c}
[data-module="maps"] .mp-sp-src{color:var(--sog-muted)}
[data-module="maps"] .mp-sp-real{font-style:italic}
[data-module="maps"] .mp-gd-msg{margin:6px 0;color:var(--sog-muted)}
[data-module="maps"] .mp-alts{position:absolute;z-index:4;left:8px;bottom:8px;max-width:min(360px,calc(100% - 80px));padding:6px 8px;box-sizing:border-box}
[data-module="maps"] .mp-alts[hidden]{display:none}
[data-module="maps"] .mp-al-t{display:block;font-size:12px;color:var(--sog-muted);margin:0 0 2px}
[data-module="maps"] .mp-al-leg{margin:0 0 2px;font-size:11px}
[data-module="maps"] .mp-al-leg summary{cursor:pointer;color:var(--sog-muted);list-style:none}
[data-module="maps"] .mp-al-leg ul{margin:2px 0 0;padding:0;list-style:none}
[data-module="maps"] .mp-al-leg li{display:flex;align-items:center;gap:6px;line-height:1.5}
[data-module="maps"] .mp-al-sw{flex:none}
[data-module="maps"] .mp-al-key{display:block;font-size:11px;margin:0 0 2px}
[data-module="maps"] .mp-al-row{display:flex;align-items:center;gap:8px;width:100%;min-height:36px;margin:0;padding:0 6px;border:0;border-bottom:1px solid var(--sog-border);background:none;color:var(--sog-fg);font:inherit;font-size:13px;text-align:left;cursor:pointer}
[data-module="maps"] .mp-al-row[data-chosen="1"]{font-weight:700;background:color-mix(in srgb,var(--sog-accent) 12%,transparent)}
[data-module="maps"] .mp-al-row[data-shown="1"]{box-shadow:inset 3px 0 0 var(--sog-accent);background:color-mix(in srgb,var(--sog-accent) 8%,transparent)} /* le choix courant (SOG-0224) */
[data-module="maps"] .mp-al-row:disabled{cursor:default}
[data-module="maps"] .mp-al-n{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
[data-module="maps"] .mp-al-k{flex:none;font-size:11px;color:var(--sog-muted)}
[data-module="maps"] .mp-al-f{flex:none;font-size:11px;color:#d6173f}
@media (pointer:coarse){[data-module="maps"] .mp-al-row{min-height:var(--sog-touch,44px)}}
[data-module="maps"] .mp-mbar{position:absolute;z-index:4;left:8px;top:8px;right:72px;max-width:420px;padding:6px 10px;box-sizing:border-box;line-height:1.25}
[data-module="maps"] .mp-mbar[hidden]{display:none}
[data-module="maps"] .mp-find{position:absolute;z-index:6;left:8px;top:8px;right:72px;max-width:420px;padding:0;box-sizing:border-box;overflow:visible}
[data-module="maps"] .mp-find[hidden]{display:none}
[data-module="maps"] .mp-find.f-card{background:var(--sog-surface);border:1px solid var(--sog-border)}
[data-module="maps"] .mp-find-f{display:flex;align-items:center;gap:8px;padding:6px 6px 6px 10px;margin:0}
[data-module="maps"] .mp-find-q{flex:1;min-width:0;height:36px;border:0;background:transparent;font:inherit;font-size:16px;color:inherit;outline:0}
[data-module="maps"] .mp-find-x{width:36px;height:36px;border:0;background:transparent;border-radius:50%;display:flex;align-items:center;justify-content:center;color:inherit;cursor:pointer}
[data-module="maps"] .mp-find-sug{position:static;border-top:1px solid var(--sog-border)}
[data-module="maps"] .mp-find-sug .fu-sugitem{display:block;width:100%;min-height:var(--sog-touch,44px);text-align:left;border:0;border-bottom:1px solid var(--sog-border);border-radius:0;background:transparent;font:inherit;padding:6px 12px;cursor:pointer}
[data-module="maps"] .mp-find-sug .fu-sugitem:last-child{border-bottom:0}
[data-module="maps"] .mp-find-sug .fu-sugitem[aria-selected="true"]{background:var(--sog-surface-2);box-shadow:inset 3px 0 0 var(--sog-accent)}
[data-module="maps"] .mp-find-sug .fu-sugitem span{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
[data-module="maps"] .mp-find-sug .fu-sugitem span[data-find-row]{display:flex;gap:.3em}
[data-module="maps"] .mp-find-sug .fu-sugitem span[data-find-row]>*{flex:0 0 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
[data-module="maps"] .mp-find-sug .fu-sugitem span[data-find-row]>[data-find-cut]{flex-shrink:1}
[data-module="maps"] .mp-find-act{display:flex;flex-wrap:wrap;gap:8px;padding:8px 10px;border-top:1px solid var(--sog-border)}
[data-module="maps"] .mp-find-why{flex-basis:100%;margin:0}
[data-module="maps"] .mp-find-none{margin:0;padding:8px 12px;border-top:1px solid var(--sog-border)}
[data-module="maps"] .mp-find :is(.mp-find-act,.mp-find-none,.mp-find-sug)[hidden]{display:none}
[data-module="maps"] .mp-find-q::-webkit-search-cancel-button{display:none}
/* un panneau posé sur la carte est opaque dans tous les designs (SOG-0299) : swiss dessine ses cartes en filets, sans fond (« .f-card{background:transparent} »), la carte se voyait à travers ; la
   survol (.mp-hover) a sa propre translucidité voulue */
[data-module="maps"] :is(.mp-mbar,.mp-alts,.mp-empty,.mp-spsel,.mp-tip:not(.mp-hover)).f-card{background:var(--sog-surface);border:1px solid var(--sog-border)}
[data-module="maps"] .mp-mb-top{display:flex;align-items:flex-start;gap:6px}
[data-module="maps"] .mp-mb-t{flex:1 1 auto;min-width:0;font-size:14px;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
[data-module="maps"] .mp-mb-x{flex:none;width:32px;height:32px;margin:-4px -6px 0 0;border:0;background:none;color:var(--sog-muted);font:inherit;font-size:22px;cursor:pointer}
[data-module="maps"] .mp-mb-min{margin-right:2px}
[data-module="maps"] .mp-mb-ask{margin:6px 0 4px;font-size:13px;line-height:1.35}
[data-module="maps"] .mp-mb-act{display:flex;flex-wrap:wrap;gap:8px}
[data-module="maps"] .mp-mb-sub{font-size:12px;color:var(--sog-muted)}
[data-module="maps"] .mp-mb-th{display:flex;align-items:center;gap:6px;margin-top:4px;font-size:12px;color:var(--sog-muted)}
[data-module="maps"] .mp-mb-theme{flex:1 1 auto;min-width:0;min-height:32px;font:inherit;font-size:13px}
[data-module="maps"] .mp-mb-map{display:flex;align-items:center;gap:6px;margin-top:4px;font-size:12px;color:var(--sog-muted)}
[data-module="maps"] .mp-mb-sel{flex:1 1 auto;min-width:0;min-height:32px;font:inherit;font-size:13px}
@media (pointer:coarse){[data-module="maps"] .mp-mb-x{width:var(--sog-touch,44px);height:var(--sog-touch,44px)}[data-module="maps"] .mp-mb-sel,[data-module="maps"] .mp-mb-theme{min-height:var(--sog-touch,44px)}}
[data-module="maps"] .mp-gd-procs{margin-left:6px}
[data-module="maps"] .mp-ch-sw{flex:none;width:12px;height:12px;background:var(--c)}
[data-module="maps"] .mp-ch-name{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
[data-module="maps"] .mp-ch-old{flex:none;font-size:11px;font-weight:600;color:var(--sog-muted)}
[data-module="maps"] .mp-ch-warn{flex:none;color:var(--sog-warn)}
[data-module="maps"] .mp-ch-empty{margin:6px 0 0}
[data-module="maps"] .mp-lvl{display:flex;align-items:center;gap:8px}
[data-module="maps"] .mp-lvl .f-btn{margin:0;min-width:var(--sog-touch);font-weight:700}
[data-module="maps"].mp-editing .mp-prof{cursor:ns-resize}
/* hors de la vue fixe du cadre, la hauteur de la racine est celle du cadre (frame/INTEGRATION.md § 9.2) : le volet de la vue double et,
   carte à gauche d'un volet, la colonne de la vue ; ici seulement le plancher du module */
.f-pane>[data-module="maps"],.f-view.f-split>[data-module="maps"]{min-height:420px}
/* SOG-0617 : la puce de la mission du vol, dans la ligne d'en-tête de la feuille, à droite de Couches ; sans mission, l'emplacement est vide et ne prend aucune place */
[data-module="maps"] .mp-mslot{position:relative;z-index:2;flex:none;display:flex;align-items:center;padding-left:4px;max-width:42vw}
[data-module="maps"] .mp-mslot:empty{display:none}
[data-module="maps"] .mp-unsaved{position:relative;z-index:2;flex:none;display:flex;align-items:center;gap:4px;padding:0 4px;color:var(--sog-err);font-size:12px;font-weight:600}
[data-module="maps"] .mp-unsaved[hidden]{display:none}
@media (max-width:760px){[data-module="maps"] .mp-unsaved>span{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}}
[data-module="maps"] .mp-mslot .fu-mchip{max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
/* D401 : la mention des sources en bas à gauche ; ouverte, son texte s'arrête avant la colonne des boutons flottants du bord droit
   (deux colonnes de 44 px sur une carte courte) : jamais une cible sous une autre */
[data-module="maps"] .maplibregl-ctrl-bottom-left .maplibregl-ctrl-attrib{max-width:calc(100cqw - 128px);box-sizing:border-box}
${MCH.CSS}
`;
