// V3 frame/lib (propriétaire : design) — icônes au trait de la suite, reprises de la V2 (shared/icons/repository_icons.js :
// dessins dans le style de Lucide, licence ISC) : grille 24 × 24, trait 2, extrémités arrondies, couleur = currentColor
// (elles prennent la couleur du texte, donc du design et du jour / de la nuit). Code pur : rend une chaîne SVG, aucune
// page, aucun stockage ; le cadre s'en sert pour le menu et l'en-tête, un module l'importe s'il veut une icône
// (import { svg } from '../../frame/lib/icons.js').
//
// Variantes pleines (barre d'onglets du téléphone : l'onglet choisi change de forme, pas seulement de couleur) : fuel,
// map, edit, list, cloud (Météo, 24 oct 2026), settings, mêmes dessins et même grille, formes remplies (currentColor) avec les détails en creux ;
// overlay (SOG-0850 : « Superposer » en contour, « Retirer » en plein : le carré de devant se remplit, le pointillé reste un pointillé).
//
// API : svg(nom, { size, title, filled }) → chaîne SVG (vide si le nom est inconnu, ou si filled est demandé sans variante
// pleine ; décorative sauf si title est donné ; filled : la variante pleine, marquée data-filled) ; has(nom) ;
// hasFilled(nom) ; names().
//
// SILHOUETTES (ac-helicopter, ac-plane, ac-glider, ac-tug, ac-microlight : les types de tour de piste, vus de dessus) : des signes PLEINS d'une grille de 32 de haut, pas des traits ; `size` est la
// hauteur en px d'une grille de 32 (22 → 22 px de haut, le remorqueur 33) ; voir la table `S`. Cas K2330.
import './esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition
const P = {
  // navigation / applications
  target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
  map: '<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2z"/><path d="M9 4v14M15 6v14"/>',
  wrench: '<path d="M14.5 3.2a5 5 0 0 0-4.4 6.7L3.4 16.6a2 2 0 0 0 2.8 2.8l6.7-6.7a5 5 0 0 0 6.7-4.4l-3 3-2.9-.6-.6-2.9z"/>',
  clipboard: '<rect x="5" y="4" width="14" height="17" rx="1.5"/><path d="M9 4V2.5h6V4M9 10h6M9 14h6M9 18h3"/>',
  chart: '<path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 6-7"/>',
  'trending-up': '<path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
  fuel: '<path d="M4 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16M3 21h12M4 10h10"/><path d="M14 8h2a2 2 0 0 1 2 2v6a1.5 1.5 0 0 0 3 0V8l-3-3"/>',
  plane: '<path d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z"/>',
  settings: '<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="7"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9 7 7M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/>',
  bug: '<path d="M9 7.5V6a3 3 0 0 1 6 0v1.5"/><rect x="7" y="7.5" width="10" height="12" rx="5"/><path d="M12 11v8M3 12h4M17 12h4M4 6l3 2.5M20 6l-3 2.5M4 19l3-2.5M20 19l-3-2.5"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/>',
  layers: '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 12 10 5 10-5M2 17l10 5 10-5"/>',
  // SOG-0850 : « Superposer » (une carte posée sur la Carte) : deux carrés décalés, celui de derrière (en haut à droite) en pointillé, caché là où celui de devant le couvre
  overlay: '<rect x="3" y="9" width="12" height="12" rx="2.5"/><path stroke-dasharray="0 3.55" d="M9 6.5V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2"/>',
  // fichiers et données
  file: '<path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z"/><path d="M14 3v5h5"/>',
  'file-text': '<path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z"/><path d="M14 3v5h5M9 13h6M9 17h6M9 9h1"/>',
  // `note` (l'ergonome, 24 déc. 2026) : la bulle à lignes, silhouette LARGE (les feuilles debout, `file` `file-text` `clipboard`, sont des jumeaux à 18 px) ; elle ne sert QU'AUX REMARQUES DE LA SUITE
  // au pilote (le bouton « Notes » de la feuille de la Carte) tant qu'un second usage n'a pas été montré à l'ergonome : ni « commentaire » ni « signalement » avec le même signe
  note: '<path d="M4 5h16a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-8l-4 4v-4H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z"/><path d="M7 9.5h10M7 12.5h6"/>',
  upload: '<path d="M12 13v8M8 17l4-4 4 4"/><path d="M20 16.6A5 5 0 0 0 18 7h-1.3A8 8 0 1 0 4 15.3"/>',
  download: '<path d="M12 4v11M7 10l5 5 5-5"/><path d="M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4"/>',
  database: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
  folder: '<path d="M3 6a1 1 0 0 1 1-1h5l2 2h9a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1z"/>',
  printer: '<path d="M7 9V3h10v6"/><rect x="3" y="9" width="18" height="8" rx="1.5"/><path d="M7 14h10v7H7z"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  trash: '<path d="M4 7h16M10 11v6M14 11v6M9 7V4h6v3"/><path d="M6 7l1 13a1 1 0 0 0 1 1h8a1 1 0 0 0 1-1l1-13"/>',
  palette: '<path d="M12 3a9 9 0 1 0 0 18c1.4 0 2-1 2-2 0-.8-.5-1.3-.5-2s.6-1.5 1.5-1.5H17a4 4 0 0 0 4-4C21 6.6 17 3 12 3z"/><circle cx="7.5" cy="11" r="1.2"/><circle cx="10.5" cy="7" r="1.2"/><circle cx="15" cy="7.5" r="1.2"/>',
  edit: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="m13.5 6.5 4 4"/>',
  save: '<path d="M5 3h11l5 5v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M7 3v5h8M7 21v-7h10v7"/>',
  bookmark: '<path d="M6 3h12v18l-6-4-6 4z"/>',
  link: '<path d="M10 14a4 4 0 0 0 5.7 0l3-3A4 4 0 0 0 13 5.3l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
  // actions
  plus: '<path d="M12 5v14M5 12h14"/>',
  x: '<path d="M18 6 6 18M6 6l12 12"/>',
  refresh: '<path d="M20 11a8 8 0 0 0-14.3-4.9L4 8"/><path d="M4 3v5h5"/><path d="M4 13a8 8 0 0 0 14.3 4.9L20 16"/><path d="M20 21v-5h-5"/>',
  eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  send: '<path d="M22 2 11 13"/><path d="M22 2 15 22l-4-9-9-4z"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
  maximize: '<path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/>',
  minimize: '<path d="M4 14h6v6M20 10h-6V4M14 10l7-7M3 21l7-7"/>',
  wand: '<path d="m3 21 12-12M14 6l4 4"/><path d="M19 2v4M17 4h4M8 3v2M7 4h2M20 12v2M19 13h2"/>',
  'wand-sparkles': '<path d="m21.64 3.64-1.28-1.28a1.21 1.21 0 0 0-1.72 0L2.36 18.64a1.21 1.21 0 0 0 0 1.72l1.28 1.28a1.2 1.2 0 0 0 1.72 0L21.64 5.36a1.2 1.2 0 0 0 0-1.72"/><path d="m14 7 3 3M5 6v4M19 14v4M10 2v2M7 8H3M21 16h-4M11 3H9"/>',
  sparkles: '<path d="m12 3 1.8 4.9L19 9.5l-5.2 1.7L12 16l-1.8-4.8L5 9.5l5.2-1.6z"/><path d="M19 15v4M17 17h4M5 17v3M3.5 18.5h3"/>',
  'arrow-right': '<path d="M5 12h14M13 6l6 6-6 6"/>',
  'chevron-left': '<path d="m15 18-6-6 6-6"/>',
  'chevron-right': '<path d="m9 18 6-6-6-6"/>',
  'chevron-up': '<path d="m18 15-6-6-6 6"/>',
  'chevron-down': '<path d="m6 9 6 6 6-6"/>',
  move: '<path d="M12 3v18M9 6l3-3 3 3M9 18l3 3 3-3"/>',
  move4: '<path d="M12 2v20M2 12h20M5 9l-3 3 3 3M9 5l3-3 3 3M15 19l-3 3-3-3M19 9l3 3-3 3"/>',
  undo: '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
  redo: '<path d="m15 14 5-5-5-5"/><path d="M20 9H9.5a5.5 5.5 0 0 0 0 11H13"/>',
  // outils de dessin de la carte (SOG-0471, l'atelier de missions) : sélection, point, tracé, zone ronde, zone en contour, objet, relief
  pointer: '<path d="m4 4 6.5 17 2.6-7.4L20.5 11z"/>',
  dot: '<circle cx="12" cy="12" r="5" fill="currentColor"/>',
  route: '<circle cx="5" cy="18" r="2"/><circle cx="12" cy="6" r="2"/><circle cx="19" cy="14" r="2"/><path d="m6 16.2 4.9-8.4M13.7 7.4l4.1 5.2"/>',
  circle: '<circle cx="12" cy="12" r="9"/>',
  polygon: '<path d="m12 3 8.6 6.2-3.3 10.1H6.7L3.4 9.2z"/>',
  person: '<circle cx="12" cy="7" r="3.5"/><path d="M5 21v-1a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v1"/>',
  mountain: '<path d="m3 20 6-11 4 6 2.5-4L21 20z"/>',
  cloud: '<path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/>',
  // champs
  box: '<path d="M12 2 3 7v10l9 5 9-5V7z"/><path d="m3 7 9 5 9-5M12 12v10"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18 14 14 0 0 1 0-18z"/>',
  list: '<path d="M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01"/>',
  // SOG-0928 (l'ergonome) : un tableau : un cadre, une ligne d'en-tête d'un seul tenant, deux lignes et trois colonnes dessous ; ce n'est pas « list » (l'icône de « Vols » de la barre du bas)
  table: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M3 15h18M9 9v12M15 9v12"/>',
  headset: '<path d="M4 15v-3a8 8 0 0 1 16 0v3"/><path d="M4 14h3v6H5.5A1.5 1.5 0 0 1 4 18.5zM20 14h-3v6h1.5a1.5 1.5 0 0 0 1.5-1.5z"/><path d="M17 20c0 1-1.5 2-4 2"/>',
  users: '<circle cx="9" cy="8" r="3.5"/><path d="M2 20c0-3.6 3.1-6 7-6s7 2.4 7 6M16 4.5a3.5 3.5 0 0 1 0 7M18 14c2.4.6 4 2.6 4 6"/>',
  hash: '<path d="M5 9h15M4 15h15M10 3 8 21M16 3l-2 18"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
  today: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/><circle cx="12" cy="15.5" r="2" fill="currentColor"/>',
  pin: '<path d="M12 22s7-6.4 7-12a7 7 0 0 0-14 0c0 5.6 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/>',
  // états
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 16v-5M12 8h.01"/>',
  alert: '<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17h.01"/>',
  shield: '<path d="M12 3 4 6v6c0 4.5 3.4 8 8 9 4.6-1 8-4.5 8-9V6z"/>',
  check: '<path d="m5 12 5 5L20 7"/>',
  // cadre V3
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>'
};
// variantes pleines : racine remplie et cernée de currentColor (trait 1, jointures rondes) ; ce qui doit rester un trait
// (tuyau, socle, rayons) le dit (fill="none", trait 2)
const F = {
  // SOG-0284 : les icônes d'onglet de Maintenance (Données, Fiches) ont leur variante pleine ; une icône sans variante garde son trait sur l'onglet choisi (frame.css)
  database: '<path d="M4 5c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3z"/><path d="M4 7.4c0 1.7 3.6 3 8 3s8-1.3 8-3v3c0 1.7-3.6 3-8 3s-8-1.3-8-3z"/><path d="M4 12.8c0 1.7 3.6 3 8 3s8-1.3 8-3V19c0 1.7-3.6 3-8 3s-8-1.3-8-3z"/>',
  plane: '<path d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z"/>',
  cloud: '<path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/>',
  fuel: '<path fill-rule="evenodd" d="M4 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16zM6.5 6h5v4h-5z"/><path fill="none" stroke-width="2" d="M3 21h12M14 8h2a2 2 0 0 1 2 2v6a1.5 1.5 0 0 0 3 0V8l-3-3"/>',
  map: '<path d="M3 6 8 4.33v14L3 20z"/><path d="M10 4.33 14 5.67v14l-4-1.34z"/><path d="M16 5.67 21 4v14l-5 1.67z"/>',
  edit: '<path d="M12 8 16 12 8 20H4v-4z"/><path d="m15 5 4 4-1.5 1.5-4-4z"/>',
  list: '<path fill="none" stroke-width="3" d="M9 6h11M9 12h11M9 18h11"/><circle cx="4" cy="6" r="1.8"/><circle cx="4" cy="12" r="1.8"/><circle cx="4" cy="18" r="1.8"/>',
  // SOG-0850 : « Retirer » : le carré de devant plein ; le pointillé garde son trait
  overlay: '<rect x="3" y="9" width="12" height="12" rx="2.5"/><path fill="none" stroke-width="2" stroke-dasharray="0 3.55" d="M9 6.5V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2"/>',
  settings: '<path fill-rule="evenodd" d="M12 5a7 7 0 1 0 0 14 7 7 0 0 0 0-14zm0 4.2a2.8 2.8 0 1 1 0 5.6 2.8 2.8 0 0 1 0-5.6z"/><path fill="none" stroke-width="2" d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9 7 7M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/>'
};
// SILHOUETTES (alpha 7, l'ergonome et l'utilisateur, 23 déc. 2026 : les types de tour de piste de la Carte, vus de dessus) : des signes PLEINS, pas des traits — un dessin par signe, redessiné d'après
// les pictogrammes de l'utilisateur (courbes, ailes effilées, proportions), les détails qui survivent à 22 px (verrière en réserve claire, moyeu et pales, chariot et roues, câble) et rien de plus fin.
// [largeur, hauteur, tracés] en unités d'une grille de 32 de haut ; `size` est la hauteur en px d'une grille de 32 : le même `size` donne la même échelle à tous les signes (22 → 22 px de haut, le
// remorqueur, 48 de haut, en fait 33). Largeur : 1,5 fois la hauteur au plus. Encre : currentColor (celle du tracé), jamais une couleur écrite ici ; les réserves sont des creux (fill-rule evenodd),
// pas une couleur de fond. Pas de variante pleine : ils le sont déjà.
const S = {
  'ac-helicopter': [22, 32,
    '<path fill-rule="evenodd" d="M0.95 0.03 0.24 0.76 0.29 1.01 6.81 7.45 6.83 7.6 6.55 7.98 6.55 13.36 6.86 13.82 6.23 14.55 0.19 20.56 0.11 20.84 0.77 21.54 0.97 21.59 1.12 21.52 5.57 17 6.43 16.21 6.58 16.24 6.66 16.39 6.63 17.53 6.78 17.68 6.96 17.65 7.09 17.38 7.06 16.39 6.96 16.21 6.68 16.04 6.71 15.86 6.83 15.73 7.06 15.71 7.41 15.96 8.4 15.96 8.6 16.04 8.75 16.24 9.13 17.35 9.86 18.49 9.96 18.77 10.24 24.25 10.09 24.47 9.94 24.52 7.44 24.55 7.29 24.78 7.29 25.79 7.39 25.96 7.54 26.01 10.01 26.01 10.27 26.17 10.34 26.57 10.47 29.68 10.9 30.96 11.1 31.29 11.23 31.27 11.33 31.04 11.51 29.93 11.76 29.78 12.24 29.8 12.36 29.95 12.34 31.75 12.44 31.95 12.59 31.97 12.72 31.77 12.69 29.88 12.87 29.5 12.84 29.2 12.69 28.84 12.72 27.05 12.59 26.85 12.46 26.85 12.34 27.05 12.34 28.87 12.09 29.02 11.68 28.97 11.53 28.74 11.66 26.27 11.76 26.12 11.96 26.04 14.46 26.01 14.64 25.94 14.71 25.76 14.71 24.75 14.56 24.52 11.99 24.5 11.76 24.25 12.01 18.82 12.11 18.51 12.84 17.33 13.25 16.16 13.53 15.99 14.38 15.94 14.71 15.73 14.91 15.81 15.19 16.16 14.97 16.62 14.97 17.48 15.04 17.63 15.27 17.68 15.39 17.58 15.47 16.82 15.6 16.69 15.75 16.69 20.72 21.64 20.88 21.72 21.05 21.7 21.76 20.96 21.68 20.74 15.17 14.27 15.17 14.07 15.45 13.76 15.45 8.51 15.14 8.18 15.12 8.06 15.19 7.91 21.78 1.26 21.86 0.96 21.3 0.28 21.13 0.18 20.93 0.23 15.7 5.56 15.45 5.56 15.14 4.82 14.99 4.7 14.79 4.72 14.71 5 14.91 5.63 15.17 5.94 15.14 6.11 13.05 8.31 12.84 8.33 12.49 7.85 11.45 7.5 11.23 7.22 11.23 5.05 11.28 4.93 11.48 4.8 12.26 5 12.84 5.35 13.27 5.96 13.5 6.92 13.6 7 13.75 6.82 13.6 5.86 13.27 5 12.84 4.29 12.19 3.66 11.4 3.33 10.72 3.31 10.17 3.46 9.76 3.69 9.28 4.12 8.88 4.7 8.55 5.38 8.25 6.57 8.04 6.69 7.87 6.62 7.01 5.73 7.01 5.61 7.31 5.05 7.31 4.85 7.21 4.72 7.01 4.7 6.88 4.77 6.68 5.2 6.38 5.18 1.28 0.08 1.12 0zM14.16 10.28 14.76 10.3 14.97 10.56 14.97 13.61 14.84 13.79 14.59 13.74 13.6 12.75 13.83 12.25 13.85 10.58 13.93 10.41zM7.79 10.28 7.94 10.33 8.1 10.56 8.12 12.2 8.27 12.63 7.44 13.28 7.19 13.34 7.03 13.13 7.06 10.56 7.26 10.3zM14.91 8.46 14.99 8.61 14.91 9.7 14.76 9.82 13.98 9.77 13.85 9.57 13.8 9.09 14.61 8.49zM7.24 7.96 7.49 8.06 8.35 8.89 8.37 9.04 8.15 9.29 8.07 9.62 7.94 9.77 7.29 9.8 7.06 9.62 7.06 8.13zM10.62 4.82 10.75 4.95 10.8 5.18 10.72 7.35 10.57 7.48 9.54 7.78 9.23 7.98 9 7.96 8.32 7 8.35 6.84 8.58 6.57 8.85 5.73 9.08 5.43 9.46 5.13 10.04 4.87z"/>'
  ],
  'ac-plane': [41, 32,
    '<path fill-rule="evenodd" d="M20.57 0 20.24 0.16 19.81 0.92 19.58 1.09 17.76 0.99 16.35 1.02 15.62 1.12 15.36 1.29 15.46 1.48 15.82 1.58 17.37 1.71 19.31 1.61 19.48 1.68 19.64 1.88 19.64 2.11 19.45 2.31 18.82 2.5 18.52 2.7 18.26 3 18.09 3.36 17.86 5.08 17.7 8.17 17.63 8.44 17.44 8.63 17.24 8.7 10.84 8.7 1.32 9.1 0.89 9.23 0.46 9.62 0.23 10.12 0.1 10.81 0.1 11.67 0.27 13.51 0.43 13.91 0.83 14.2 1.52 14.24 1.98 14.4 9.33 15.56 9.86 15.59 10.25 15.52 10.78 15.69 17.57 15.69 17.76 15.85 19.25 24.91 19.28 25.57 19.08 25.8 18.19 25.94 14.01 26.76 13.45 26.96 13.18 27.22 13.02 27.72 13.08 29.53 13.28 30.06 13.68 30.32 18.23 30.98 18.69 30.91 18.89 30.71 19.38 29.76 19.61 29.59 19.77 29.59 19.97 29.76 20.04 29.92 20.3 31.74 20.5 31.97 20.63 31.9 20.73 31.64 20.96 29.89 21.03 29.73 21.23 29.56 21.36 29.56 21.59 29.73 22.05 30.58 22.31 30.88 22.68 30.95 27.29 30.29 27.68 30.06 27.92 29.46 27.95 27.68 27.85 27.32 27.52 26.96 26.93 26.73 21.98 25.84 21.69 25.57 23.14 16.05 23.33 15.72 23.5 15.65 24.06 15.72 30.29 15.69 30.75 15.56 31.41 15.59 38.82 14.43 39.38 14.24 40.04 14.24 40.41 14.04 40.67 13.61 40.77 13.22 40.87 11.96 40.87 10.97 40.7 9.95 40.5 9.56 40.24 9.29 39.88 9.13 30.32 8.7 23.73 8.7 23.4 8.54 23.27 8.24 23.1 5.14 22.84 3.26 22.71 2.97 22.44 2.67 21.52 2.24 21.42 2.11 21.42 1.88 21.55 1.68 21.75 1.58 24.29 1.68 25.34 1.55 25.51 1.48 25.61 1.29 25.21 1.09 24.26 0.99 21.49 1.09 21.23 0.92 20.9 0.26zM21.98 15.98 22.21 16.08 22.41 16.28 22.48 16.48 22.48 17.14 22.38 17.63 21.88 18.16 21.49 18.32 21.03 18.32 20.83 18.16 20.76 17.99 20.8 16.25 20.99 16.02 21.19 15.95zM18.85 16.02 19.28 15.92 19.84 15.95 20.04 16.02 20.24 16.25 20.3 16.68 20.27 17.99 20.2 18.16 19.97 18.36 19.68 18.39 19.15 18.22 18.79 17.93 18.59 17.6 18.46 17.04 18.46 16.64 18.59 16.28zM18.23 7.91 18.56 7.51 19.21 7.18 20.01 6.99 20.66 6.95 21.55 7.12 22.35 7.48 22.71 7.88 22.77 8.47 22.54 9.06 22.21 9.26 18.82 9.23 18.59 9.16 18.32 8.87 18.19 8.34z"/>'
  ],
  'ac-glider': [48, 32,
    '<path fill-rule="evenodd" d="M0.37 11.95 0.12 12.38 0 13.03 0.06 13.4 0.34 13.55 1.57 13.67 2.46 13.64 3.91 13.86 10.47 14.41 11.09 14.35 11.52 14.47 21.41 15.18 22.46 15.37 22.71 15.71 22.89 16.94 23.2 21.41 23.41 26.21 23.23 26.43 20.27 26.89 18.7 27.2 18.52 27.35 18.42 27.57 18.33 28.46 18.42 28.59 18.67 28.68 23.29 28.99 23.51 29.14 23.72 29.85 23.94 30.13 24.15 30 24.43 29.2 24.68 28.99 29.18 28.71 29.48 28.62 29.61 28.46 29.55 27.63 29.42 27.35 29.21 27.2 25.05 26.49 24.71 26.37 24.55 26.15 25.08 16.82 25.23 15.8 25.51 15.37 25.88 15.25 36.39 14.47 36.85 14.35 37.4 14.38 40.27 14.11 43.66 13.89 45.2 13.74 45.47 13.64 46.24 13.67 47.35 13.58 47.82 13.49 47.97 13.24 47.88 12.5 47.69 12.07 47.35 11.76 46.71 11.58 28.47 10.93 28.44 10.59 26.19 10.5 26.09 10.35 26.03 7.73 25.73 5.11 25.14 2.92 24.74 2.03 24.59 1.84 23.38 1.84 23.2 2.09 22.8 3.01 22.4 4.49 22.09 6.31 21.91 8.5 21.87 10.35 21.78 10.5 19.47 10.62 19.44 10.93 1.17 11.58 0.77 11.67zM23.97 5.2 24.22 5.54 24.4 6.28 24.59 8.31 24.55 10.19 24.37 10.47 24.18 10.53 23.85 10.53 23.57 10.44 23.45 10.25 23.38 9.82 23.38 8.44 23.57 6.37 23.75 5.51z"/>'
  ],
  'ac-tug': [32, 48,
    '<path fill-rule="evenodd" d="M0.71 36.65 0.55 36.99 0.52 37.39 0.65 37.55 0.83 37.61 14.58 38.67 14.93 38.82 15.14 39.2 15.27 40.13 15.58 45.45 15.36 45.7 12.78 46.16 12.5 46.44 12.44 46.88 12.5 47.04 12.72 47.16 15.42 47.38 15.67 47.56 15.92 47.97 16.11 47.94 16.33 47.53 16.64 47.35 19.22 47.19 19.44 47.1 19.53 46.94 19.47 46.41 19.22 46.16 16.76 45.73 16.45 45.45 16.48 43.58 16.79 39.6 16.89 39.13 17.17 38.76 18.32 38.57 31.07 37.61 31.35 37.52 31.45 37.39 31.45 37.05 31.26 36.58 31.1 36.43 30.64 36.27 20.5 35.93 20.46 35.62 17.57 35.53 17.48 35.37 17.48 34.5 17.32 32.94 17.07 31.7 16.67 30.64 16.39 30.33 16.08 30.21 15.8 30.24 15.42 30.52 14.96 31.61 14.68 32.88 14.52 34.47 14.52 35.37 14.43 35.53 11.47 35.62 11.44 35.93 1.3 36.3 0.99 36.4zM15.95 32.35 16.23 32.51 16.39 32.88 16.61 34.47 16.54 35.53 16.45 35.74 16.14 35.99 15.86 35.99 15.58 35.77 15.39 35 15.55 33.1 15.77 32.48zM15.46 19.22 15.27 19.29 15.05 19.54 15.05 29.43 15.27 29.71 15.42 29.77 16.45 29.8 16.76 29.68 16.95 29.4 16.92 19.54 16.76 19.32 16.51 19.22zM15.49 0 15.3 0.25 13.12 0.25 12.84 0.34 12.62 0.59 12.66 0.9 13 1.15 13.5 1.24 14.99 1.24 14.65 1.43 14.4 1.68 14.24 1.99 14.12 2.68 13.96 4.92 13.9 5.01 11.47 4.98 11.44 5.29 4.38 5.32 4.13 5.41 3.95 5.6 3.82 5.88 3.76 7.5 3.82 7.99 3.91 8.18 4.23 8.43 8.67 9.39 11.44 9.49 11.47 9.8 14.09 9.74 14.27 10.45 14.86 14.59 14.65 14.71 12.1 15.15 11.6 15.37 11.47 15.49 11.47 17.64 11.78 17.86 12.16 17.95 14.34 18.2 14.96 18.17 15.39 17.83 15.61 18.45 15.8 18.6 16.05 18.63 16.23 18.57 16.42 18.38 16.61 17.73 17.01 18.14 17.6 18.2 19.78 17.95 20.25 17.83 20.46 17.67 20.43 15.4 20 15.18 17.35 14.71 17.14 14.56 17.88 9.8 17.94 9.74 20.46 9.8 20.5 9.49 22.02 9.49 22.73 9.36 23.2 9.39 27.71 8.43 27.99 8.24 28.18 7.81 28.21 6.1 28.05 5.63 27.84 5.41 27.59 5.32 20.5 5.29 20.46 4.98 18.1 5.01 18.04 4.92 17.82 2.08 17.66 1.74 17.35 1.43 17.07 1.28 18.63 1.24 19.16 1.12 19.41 0.87 19.34 0.5 19.1 0.31 18.66 0.22 16.73 0.28 16.54 0zM15.05 5.01 15.42 4.73 16.14 4.6 16.79 4.82 16.92 4.95 16.95 5.2 16.89 5.32 16.45 5.26 15.11 5.32z"/>'
  ],
  'ac-microlight': [48, 32,
    '<path fill-rule="evenodd" d="M-0 22.38 -0 24.01 0.21 24.38 2.09 25.01 2.89 25.14 6.27 24.13 16.26 20.95 16.98 20.91 18.61 21.96 18.77 22.17 18.82 22.38 18.19 23.63 17.23 25.3 16.98 25.6 16.85 25.64 16.68 25.51 16.43 24.89 16.06 24.59 15.64 24.59 15.39 24.72 15.09 25.14 15.01 25.68 15.01 28.15 15.14 28.61 15.3 28.82 15.64 28.98 16.14 28.94 16.47 28.65 16.64 28.27 16.72 27.44 17.1 27.02 21.07 25.51 21.45 25.51 21.62 25.68 21.78 26.47 21.95 26.81 22.45 27.14 23.12 27.23 23.33 27.44 23.29 27.77 22.95 27.98 19.48 28.02 19.02 28.15 18.94 28.23 18.94 28.4 19.02 28.48 19.61 28.69 21.24 28.86 23.16 28.73 23.79 29.11 24.17 29.11 24.71 28.77 28.35 28.73 28.85 28.61 28.93 28.52 28.93 28.36 28.85 28.27 28.18 28.06 26.93 27.94 24.84 27.94 24.59 27.73 24.54 27.52 24.67 27.31 25.42 27.14 25.92 26.81 26.13 26.39 26.26 25.72 26.47 25.51 26.76 25.51 30.23 26.72 30.98 27.06 31.23 27.39 31.28 28.15 31.44 28.65 31.9 28.98 32.28 28.98 32.49 28.9 32.74 28.65 32.91 28.19 32.91 25.64 32.74 24.89 32.4 24.59 31.86 24.59 31.4 25.05 31.23 25.64 31.07 25.76 30.94 25.72 30.65 25.34 29.06 22.46 29.14 22.08 29.44 21.79 30.61 21.08 31.02 20.91 31.4 20.91 34.62 21.96 44.95 25.14 45.53 25.09 47.62 24.43 47.87 24.22 47.96 23.97 47.92 22.29 47.79 22 47.62 21.83 44.53 19.95 44.11 19.87 43.32 19.2 36.29 14.98 34.79 13.68 34.45 13.6 34.03 13.64 33.62 13.47 25.38 8.54 24.21 7.95 23.71 7.95 23.04 8.24 18.19 11.05 14.38 13.39 14.09 13.51 13.55 13.51 13.25 13.6 12.21 14.56 11.58 15.02 10.29 15.73 4.47 19.24 3.76 19.87 3.18 20.03 0.42 21.75 0.13 22.04zM26.38 23.92 26.72 23.55 28.06 22.71 28.43 22.75 28.77 23.13 30.19 25.64 30.19 25.85 29.94 26.01 26.63 24.89 26.34 24.55 26.3 24.22zM21.45 23.76 21.57 24.09 21.57 24.38 21.45 24.68 21.24 24.84 18.02 26.06 17.77 26.1 17.6 25.97 17.6 25.76 17.77 25.39 19.02 23.21 19.44 22.71 19.78 22.67 21.03 23.38zM17.52 20.75 17.81 20.49 19.99 19.87 23.29 18.74 23.79 18.61 24.21 18.61 30.02 20.49 30.27 20.66 30.31 20.91 30.02 21.16 29.1 21.67 28.77 21.67 28.43 21.37 28.14 20.87 27.68 20.41 27.47 20.41 27.43 20.7 28.01 21.79 28.06 22.21 27.64 22.63 26.97 23.05 26.55 23.17 26.3 22.88 26.3 20.33 26.22 20.08 25.92 19.91 25.38 19.87 24.88 19.45 24.54 19.28 24.17 19.2 23.62 19.24 23.21 19.41 22.66 19.87 21.99 19.91 21.7 20.08 21.57 20.62 21.62 22.79 21.45 23.09 21.2 23.13 20.03 22.42 19.82 22.08 19.86 21.79 20.45 20.66 20.45 20.37 20.2 20.37 19.86 20.7 19.4 21.41 19.11 21.67 18.69 21.62 17.73 21.12 17.52 20.91zM23.71 2.89 23.33 3.1 23 3.48 22.41 4.52 22.2 5.11 21.78 5.74 21.78 6.11 21.87 6.32 21.78 7.16 21.83 7.57 21.95 7.78 22.16 7.91 22.54 7.91 23.29 7.49 23.96 7.32 24.54 7.45 25.38 7.91 25.84 7.91 26.01 7.83 26.17 7.57 26.17 7.11 26.05 6.53 26.13 6.07 26.09 5.65 25.76 5.15 25.13 3.77 24.84 3.35 24.33 2.93 24 2.85z"/>'
  ]
};
const esc = globalThis.FrameEsc,
  own = (t, k) => typeof k === 'string' && Object.prototype.hasOwnProperty.call(t, k);

/** SVG d'une icône (chaîne) ; décorative (aria-hidden) sauf si title est donné ; nom inconnu : chaîne vide. filled : la
 *  variante pleine (data-filled), vide si l'icône n'en a pas. */
export function svg(name, {
  size = 20,
  title = '',
  filled = false
} = {}) {
  const sil = !filled && own(S, name) ? S[name] : null;
  if (sil) {
    const k = size / 32,
      px = v => +(v * k).toFixed(2),
      a11 = title ? `role="img" aria-label="${esc(title)}"` : 'aria-hidden="true" focusable="false"';
    return `<svg class="f-icon" data-i="${esc(name)}" data-solid="" viewBox="0 0 ${sil[0]} ${sil[1]}" width="${px(sil[0])}" height="${px(sil[1])}" fill="currentColor" stroke="none" ${a11}>${title ? `<title>${esc(title)}</title>` : ''}${sil[2]}</svg>`;
  }
  const body = filled ? F[name] : P[name];
  if (!body) return '';
  const a11y = title ? `role="img" aria-label="${esc(title)}"` : 'aria-hidden="true" focusable="false"',
    paint = filled ? 'fill="currentColor" stroke="currentColor" stroke-width="1"' : 'fill="none" stroke="currentColor" stroke-width="2"';
  return `<svg class="f-icon" data-i="${esc(name)}"${filled ? ' data-filled' : ''} viewBox="0 0 24 24" width="${size}" height="${size}" ${paint} stroke-linecap="round" stroke-linejoin="round" ${a11y}>${title ? `<title>${esc(title)}</title>` : ''}${body}</svg>`;
}
/** Vrai si l'icône existe. */
export const has = name => own(P, name) || own(S, name);
/** Vrai si l'icône a une variante pleine. */
export const hasFilled = name => Object.prototype.hasOwnProperty.call(F, name);
/** Noms de toutes les icônes. */
export const names = () => [...Object.keys(P), ...Object.keys(S)];
