// V3 fuel — SOG-1005, the row above the route field: the two skeletons of a Y or Z flight. SOG-1029 (the user, 1 Jan 2027: « c'était sur
// la carte en sidecar … Là, on a une petite carte moche. »): the small local drawing of the route left; the route typed is written on the
// Map beside (routecomplete.js, the « route-draft » event). The completion does not depend on this row.
// Interface:
//   createRouteStrip(element, host) -> { templates(on), destroy() }
//     host = { t, onTemplate('Y' | 'Z') }
import '../../frame/lib/esc.js';
import {
  TEXTS as TX
} from './route_help_texts.js';

const esc = globalThis.FrameEsc;

const STYLE = `[data-rstrip] .fu-rsbar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:6px}
[data-rstrip] .fu-rsbar button{min-height:var(--sog-touch,44px)}
[data-rstrip] .fu-rsbar[data-off]{display:none}`;

export function createRouteStrip(element, host) {
  const say = key => host.t(TX[key]);
  element.innerHTML = `<style>${STYLE}</style>
<div class="fu-rsbar"><button type="button" data-do="rtpl" data-tpl="Y">${esc(say('tplY'))}</button><button type="button" data-do="rtpl" data-tpl="Z">${esc(say('tplZ'))}</button></div>`;
  // the route field keeps the cursor and its list while a skeleton is touched
  const keep = e => e.preventDefault(),
    click = e => {
      const tpl = e.target.closest?.('[data-tpl]');
      if (tpl) host.onTemplate(tpl.dataset.tpl);
    };
  element.addEventListener('mousedown', keep);
  element.addEventListener('click', click);
  return {
    /** The skeletons shown or not (the page says when no route is written); without them the row takes no height (the ergonomist,
     *  SOG-1029: an empty row left some sixty pixels blank under « Route »). */
    templates(on) {
      element.querySelector('.fu-rsbar')?.toggleAttribute('data-off', !on);
    },
    destroy() {
      element.removeEventListener('mousedown', keep);
      element.removeEventListener('click', click);
    }
  };
}
