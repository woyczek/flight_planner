// V3 frame/lib (propriétaire : le cadre) — l'ÉCHAPPEMENT HTML, une seule définition (SOG-0927 n° 7, décision du cadre du 13/12/2026, frame/DECISIONS.md). Il y en avait 36 copies dans frame/ et modules/, en trois
// comportements : les entités numériques (`&#34;`, la majorité), des entités nommées (`&quot;`, une dizaine), et celle du rendu Markdown, qui ne protégeait pas l'apostrophe et rendait « null » pour une valeur absente. Un
// texte qui passe dans un attribut entre guillemets simples, ou venu des données du dépôt (data/), doit être échappé de la MÊME façon partout.
//
// Gardé : le comportement majoritaire. Le navigateur lit `&#34;` et `&quot;` de la même façon ; seule une chaîne comparée telle quelle les distingue (le banc de fold.html compare `data-fold="k&#34;1"`).
//
// API : esc(v) → `& < > " '` remplacés par `&#38;`, `&#60;`, `&#62;`, `&#34;`, `&#39;` ; null et undefined donnent le texte vide ; un nombre ou un booléen est écrit comme String() l'écrit.
//
// Un seul fichier pour les deux mondes : il n'a pas d'`export`, il pose `FrameEsc` sur la page. Un script classique (app.js, l'aide, les réglages…) le charge par une balise <script> et lit `window.FrameEsc` ;
// un module ES le charge par `import '../../frame/lib/esc.js'` (un import pour l'effet : il s'exécute une fois) puis lit `globalThis.FrameEsc` : un banc ou un module isolé n'a pas besoin d'index.html. Pur : ni page, ni état, ni réseau.
(function() {
  'use strict';
  globalThis.FrameEsc ||= Object.freeze(v => String(v ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`));
})();
