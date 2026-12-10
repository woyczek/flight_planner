// Module d'exemple d'une VUE FIXE GARDÉE (SOG-0874 ; frame/INTEGRATION.md § 6.3 et § 9.3) : une « carte » (un bloc qui prend la place) et un bouton de sa couche de superposition (ctx.overlay).
// Poste de développement seulement. Il ne lit ni n'écrit aucune donnée.
import {
  meta
} from './meta.js';
export {
  meta
};

let host = null;

export function mount(el, ctx) {
  host = el;
  el.dataset.clicks = '0';
  el.innerHTML = '<div data-map style="flex:1 1 auto;min-height:200px">keepmap</div>';
  ctx.overlay?.button({
    icon: 'layers',
    label: 'Couche',
    onClick: () => {
      el.dataset.clicks = String(+el.dataset.clicks + 1);
    }
  });
}

export function unmount() {
  host = null;
}

export function suspend() {
  if (host) host.dataset.kept = 'suspended';
}

export function resume() {
  if (host) host.dataset.kept = 'resumed';
}
