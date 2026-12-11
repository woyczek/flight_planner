// V3 missions — « Théâtre » : la carte de la mission dans le Brief (SOG-0457 ; le bloc en lecture seule de SOG-0456, mission_map.js).
// Une fiche ouverte (du tirage, du Registre « Brief » ou d'une mission affectée : la même fiche, module.js missionHtml) porte DEUX
// emplacements vides, cachés : `[data-theatre="phone"]` dans la première page, entre les risques et les équipes ; `[data-theatre="wide"]`
// en tête du Détail. La critère de l'ergonome (11 déc. 2026) : au téléphone, Résumé, risques, Théâtre, Équipes ; en vue large (la
// fiche sur deux colonnes, la règle du module : @container 850 px), la carte à droite, le Détail dessous. pose() est appelé après
// CHAQUE dessin : il choisit l'emplacement de la largeur du moment et y pose le bloc (le même bloc, la carte n'est pas refaite) ; une
// mission sans lieu situé n'a pas de rubrique. Au téléphone, la ligne des zones passe sous la carte (la règle 13 : sept éléments). Hors de la fiche, la carte est rendue (stopMap). Rien n'est écrit.
import * as MM from './mission_map.js';
import * as RUN from './drawers_run.js';

const CSS = '[data-module="missions"] .ms-theatre[hidden]{display:none}[data-module="missions"] .ms-theatre>h3{margin:12px 0 6px}';

/** L'emplacement d'une largeur (« phone » ou « wide »), caché tant que le bloc n'y est pas posé ; `title` : le mot de l'écran,
 *  déjà traduit et échappé par l'appelant. */
export const slotHtml = (where, title) =>
  `<section class="ms-theatre" data-theatre="${where === 'wide' ? 'wide' : 'phone'}" hidden><style>${CSS}</style><h3>${title}</h3><div data-msmap></div></section>`;

/** Les tiroirs ouverts de la mission pour CE pilote (la règle de drawers_run `known` : une mission à moi, les lettres lues) → le
 *  nombre que le bloc attend ; 0 au départ, et pour une mission qui n'est pas la mienne. */
function openedOf(id) {
  const c = RUN.stateOf(id),
    mine = !!c && c.mine === true && Array.isArray(c.states);
  return {
    mine,
    n: mine ? RUN.readIds(c).length : 0
  };
}

/** Pose la carte dans l'emplacement de la largeur du moment (`s.el` : l'écran ; `s.open` : la fiche ouverte, `doc` le document de la
 *  mission tel que lu) ; sans fiche, la carte est rendue. `alive` : faux dès que l'écran n'est plus celui-là. */
export function pose(s, alive) {
  const sheet = s.open && !s.ed ? s.el?.querySelector('.ms-sheet[data-pane=mission]') : null,
    doc = s.open?.doc;
  if (!sheet || !doc || typeof doc !== 'object') return MM.stopMap();
  const wide = getComputedStyle(sheet).display === 'grid',
    here = sheet.querySelector(`[data-theatre="${wide ? 'wide' : 'phone'}"]`),
    there = sheet.querySelector(`[data-theatre="${wide ? 'phone' : 'wide'}"]`);
  if (there) there.hidden = true;
  if (!here) return MM.stopMap();
  const k = openedOf(s.open.row?.id);
  here.hidden = false; // la carte se prend quand son cadre a une taille : l'emplacement est montré, puis caché s'il n'y a rien à dessiner
  here.hidden = !MM.readMap(here.querySelector('[data-msmap]'), {
    doc,
    opened: k.n,
    mine: k.mine,
    owner: s.open.mapOwner ||= {},
    ctx: s.ctx,
    tt: (row, v) => s.tt(row, v),
    alive
  });
  // la règle 13 (sept éléments au plus sur la première page, N9) : au téléphone, la ligne des zones passe sous la carte, dans « Théâtre »
  const zl = wide || here.hidden ? null : sheet.querySelector('[data-first] > [data-zones]');
  if (zl) here.append(zl);
  // la fiche passe d'une colonne à deux (ou l'inverse) sans être redessinée : la carte suit dans l'autre emplacement
  if (!s.theatreRO && typeof ResizeObserver === 'function') {
    let was = wide;
    s.theatreRO = new ResizeObserver(() => {
      const sh = s.el?.querySelector('.ms-sheet[data-pane=mission]'),
        now = !!sh && getComputedStyle(sh).display === 'grid';
      if (sh && now !== was && alive()) pose(s, alive);
      was = now;
    });
    s.theatreRO.observe(s.el);
  }
}

/** Le démontage du module : la carte et son contexte WebGL rendus, l'observation de la largeur arrêtée. */
export function stop(s) {
  s?.theatreRO?.disconnect?.();
  if (s) s.theatreRO = null;
  MM.stopMap();
}
