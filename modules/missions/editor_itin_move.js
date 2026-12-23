// V3 missions — les flèches de l'itinéraire de l'atelier (SOG-0482, lot 3 ; le bloc frame/lib/reorder.js) : sous la ligne choisie d'un
// lieu de la route ou de la suite d'un tiroir, et sous un tiroir. editor_view.js les pose ; ce fichier les écrit. Sorti de editor_view.js
// le 23/12 (cas I65 : le plafond de editor_view.js ne monte jamais), déplacement seul.

import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition
import * as RO from '../../frame/lib/reorder.js';
import {
  EDTX
} from './editor_texts.js';
const esc = globalThis.FrameEsc;

/** Les flèches d'une liste de l'itinéraire (SOG-0482, lot 3 ; le bloc frame/lib/reorder.js : ses deux boutons, la flèche au bord GRISÉE avec son titre, jamais cachée) : sous la
 *  ligne choisie d'un lieu de la route du départ (liste « route ») ou de la suite d'un tiroir (liste « suite:<tiroir> »), au-dessus de sa fiche, puis « Retirer … de l'itinéraire »
 *  (le geste d'aujourd'hui : edroutedel, eddrchipdel ; `data-it` l'adresse à la ligne choisie). Le départ et l'arrivée n'ont pas de flèches, ni les lieux « hors itinéraire ».
 *  `id` d'une flèche : le rang du lieu dans sa route (il se lit sur la ligne, un lieu peut y figurer deux fois). */
export function edItinMoveHtml(s, l, lines, reader, plus) {
  if (l.where !== 'start' && l.where !== 'drawer') return '';
  const start = l.where === 'start',
    mates = lines.filter(x => x.kind === 'place' && x.where === l.where && (start || x.drawer === l.drawer)),
    i = mates.findIndex(x => x.at === l.at),
    rank = start ? 0 : (reader.find(x => x.id === l.drawer) || {}).rank;
  if (i < 0 || !start && !rank) return '';
  const w = start ? 'start' : 'drawer',
    attrs = `data-where="${w}" data-it="1"${start ? '' : ` data-dr="${esc(l.drawer)}"`}`,
    arrows = RO.arrowsHtml({
      lang: s.ctx.lang?.() || 'fr',
      list: start ? 'route' : `suite:${l.drawer}`,
      id: String(l.n),
      n: mates.length,
      i,
      name: (s.ed.places || [])[l.i]?.id || '',
      why: i === mates.length - 1 ? {
        down: start ? s.tt(EDTX.itLimRoute) : s.tt(EDTX.itLimSuite, {
          n: rank
        })
      } : {}
    });
  return `<div class="ms-itin-mv" data-chipmove="${w}"><div class="ms-itin-mvrow">${arrows}${plus.btn}</div>${plus.menu}<button type="button" class="f-linkbtn" data-do="${start ? 'edroutedel' : 'eddrchipdel'}" ${attrs} data-n="${l.n}">${esc(s.tt(EDTX.itRemove))}</button></div>`;
}

/** Les flèches d'un tiroir (liste « tiroirs ») : sous sa ligne choisie, au-dessus de sa fiche ; « ↑ » grisé pour le premier (« rien ne s'ouvre avant lui »), « ↓ » grisé pour le dernier
 *  (« l'Arrivée reste à la fin »). Un tiroir bouge AVEC sa suite : sa ligne de route est dans le même élément. `d` : le tiroir du lecteur ; `reader` : les tiroirs montrés. */
export function edItinDrawerMoveHtml(s, d, reader, plus) {
  const i = reader.findIndex(x => x.id === d.id);
  if (i < 0) return '';
  return `<div class="ms-itin-mv" data-chipmove="drawers"><div class="ms-itin-mvrow">${RO.arrowsHtml({
    lang: s.ctx.lang?.() || 'fr',
    list: 'tiroirs',
    id: d.id,
    n: reader.length,
    i,
    name: s.tt(EDTX.atDrawer, {
      n: d.rank
    }),
    why: {
      up: s.tt(EDTX.itFirstDrawer),
      down: s.tt(EDTX.itLastDrawer)
    }
  })}${plus.btn}</div>${plus.menu}</div>`;
}
