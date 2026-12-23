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
    '<path d="M13.41 12.36 21.83 20.77 20.72 21.88 12.31 13.46zM9.59 13.46 1.18 21.88 0.07 20.77 8.49 12.36zM8.49 9.64 0.07 1.23 1.18 0.12 9.59 8.54zM12.31 8.54 20.72 0.12 21.83 1.23 13.41 9.64z"/><path d="M9.25 11a1.7 1.7 0 1 0 3.4 0a1.7 1.7 0 1 0 -3.4 0z"/><path fill-rule="evenodd" d="M10.95 3.5C12.4 3.5 13.5 5 13.5 8.2C13.5 10 12.7 11.2 12.7 12.4C13.4 13.4 13.8 15 13.7 16.6C13.6 18.4 12.3 19.6 11.75 21.2L11.65 31.4H10.25L10.15 21.2C9.6 19.6 8.3 18.4 8.2 16.6C8.1 15 8.5 13.4 9.2 12.4C9.2 11.2 8.4 10 8.4 8.2C8.4 5 9.5 3.5 10.95 3.5zM9.4 6.5a1.55 2 0 1 0 3.1 0a1.55 2 0 1 0 -3.1 0z"/><path d="M6.6 4.8 7.4 4.8 7.4 18.4 6.6 18.4zM14.5 4.8 15.3 4.8 15.3 18.4 14.5 18.4zM7.2 24.4 14.7 24.4 14.7 26.2 7.2 26.2zM12.5 27 13.3 27 13.3 31.6 12.5 31.6z"/>'
  ],
  'ac-plane': [41, 32,
    '<path d="M1 8.9H40Q41 8.9 41 9.9V14Q41 15 40 14.9L23 14.5H18L1 14.9Q0 15 0 14V9.9Q0 8.9 1 8.9z"/><path fill-rule="evenodd" d="M18 4.6C18 3 18.9 2.3 20.5 2.3C22.1 2.3 23 3 23 4.6V9L23.4 17.5L21.2 31.5L20.5 32L19.8 31.5L17.6 17.5L18 9zM18.7 7.9C18.9 6.9 19.6 6.6 20.5 6.6C21.4 6.6 22.1 6.9 22.3 7.9C22.1 8.5 21.4 8.8 20.5 8.8C19.6 8.8 18.9 8.5 18.7 7.9zM18.7 17.4C18.9 16.5 19.6 16.2 20.5 16.2C21.4 16.2 22.1 16.5 22.3 17.4L22.1 19.2C21.6 19.5 21.1 19.6 20.5 19.6C19.9 19.6 19.4 19.5 18.9 19.2z"/><path d="M13.5 1.1Q20.5 .5 27.5 1.1Q27.6 1.8 27.5 2.1Q20.5 1.6 13.5 2.1Q13.4 1.8 13.5 1.1zM20.5 0L21.3 1.6L20.5 2.6L19.7 1.6z"/><path d="M13 26.7L19.2 25.7V30.6L13.5 30.3Q12.8 30.2 12.9 29.6zM28 26.7L21.8 25.7V30.6L27.5 30.3Q28.2 30.2 28.1 29.6z"/>'
  ],
  'ac-glider': [48, 32,
    '<path fill-rule="evenodd" d="M24 2C25.4 2 26.1 4.6 26.1 7.6V11L47.3 11.8C47.8 11.9 48 12.3 48 12.8C48 13.3 47.7 13.7 47.2 13.8L26.1 15.8L24.9 17V26.3L29.8 26.8V28.7L24.7 28.5L24 30.4L23.3 28.5L18.2 28.7V26.8L23.1 26.3V17L21.9 15.8L0.8 13.8C0.3 13.7 0 13.3 0 12.8C0 12.3 0.2 11.9 0.7 11.8L21.9 11V7.6C21.9 4.6 22.6 2 24 2zM22.95 7.9a1.05 3.3 0 1 0 2.1 0a1.05 3.3 0 1 0 -2.1 0z"/>'
  ],
  'ac-tug': [32, 48,
    '<path d="M4.4 5.6H27.2Q28.3 5.6 28.3 6.7V8.7Q28.3 9.8 27.2 9.7L17.7 9.4H14.3L4.8 9.7Q3.7 9.8 3.7 8.7V6.7Q3.7 5.6 4.4 5.6z"/><path fill-rule="evenodd" d="M16 2.4C17.2 2.4 17.7 3.2 17.7 4.6V9.6L18.1 12.6L17 18L16.4 18.8L16 19.2L15.6 18.8L15 18L13.9 12.6L14.3 9.6V4.6C14.3 3.2 14.8 2.4 16 2.4zM14.9 4.9C15.1 4.3 15.5 4.1 16 4.1C16.5 4.1 16.9 4.3 17.1 4.9C16.9 5.4 16.5 5.6 16 5.6C15.5 5.6 15.1 5.4 14.9 4.9z"/><path d="M12.6 .7Q16 .3 19.4 .7Q19.5 1.3 19.4 1.6Q16 1.3 12.6 1.6Q12.5 1.3 12.6 .7zM16 -.2L16.6 .9L16 1.9L15.4 .9z"/><path d="M11.6 15.1L15.2 14.4V17.6L12 17.5Q11.3 17.4 11.4 16.8zM20.4 15.1L16.8 14.4V17.6L20 17.5Q20.7 17.4 20.6 16.8z"/><path d="M15.6 20.2H16.4V29.6H15.6z"/><path fill-rule="evenodd" d="M16 30.3C16.9 30.3 17.3 31.6 17.3 33.4V35.6L31.2 36.2C31.7 36.3 32 36.6 32 37.1C32 37.6 31.7 37.9 31.2 37.9L17.3 38.7L16.7 39.6V45.2L19.9 45.5V47.0L16.6 46.9L16 48L15.4 46.9L12.1 47.0V45.5L15.3 45.2V39.6L14.7 38.7L0.8 37.9C0.3 37.9 0 37.6 0 37.1C0 36.6 0.3 36.3 0.8 36.2L14.7 35.6V33.4C14.7 31.6 15.1 30.3 16 30.3zM15.2 33a0.8 2.1 0 1 0 1.6 0a0.8 2.1 0 1 0 -1.6 0z"/>'
  ],
  'ac-microlight': [48, 32,
    '<path d="M24 8.1L47.4 22.8Q48 23.3 47.8 24.1L47.6 24.5Q47.3 24.9 46.8 24.6L24 18.8L1.2 24.6Q0.7 24.9 0.4 24.5L0.2 24.1Q0 23.3 0.6 22.8z"/><path d="M24 2.8C25.3 2.8 25.9 5 25.9 8.3H22.1C22.1 5 22.7 2.8 24 2.8z"/><path d="M22.2 19.6Q24 19 25.8 19.6V26.5Q24 27.2 22.2 26.5zM22.2 21.2L21.4 21.9L16.6 25.3L15.9 24.4zM25.8 21.2L26.6 21.9L31.4 25.3L32.1 24.4zM15.1 24.6 16.7 24.6 16.7 29 15.1 29zM31.3 24.6 32.9 24.6 32.9 29 31.3 29z"/><path d="M19.6 28.1Q24 27.7 28.4 28.1Q28.5 28.6 28.4 28.9Q24 28.6 19.6 28.9Q19.5 28.6 19.6 28.1z"/>'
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
