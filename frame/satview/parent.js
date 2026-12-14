// The satellite view in a screen of the suite (frame/SPEC.md, « Satellite view »): a sandboxed frame (opaque origin, its own policy, served by the launcher of this computer
// only) and ONE port. The screen gives data and gets back what was moved; the texts, the buttons and every write are the screen's.
import './protocol.js';

const P = globalThis.SogSatProtocol;

/** mount(host, { title, night, on: { ready(), marker(m), axis(a), sheet(s), fail(code) }, timeout }) → { show, view, sheet, opacity, theme, destroy }.
 *  fail codes: 'no-view' (no launcher of this computer, or the view did not start in time: the frame is removed), 'reloaded' (the document changed: removed),
 *  'tiles' (the imagery does not come: the view stays, its marks too).
 *  show({ markers, axes }), view(at, zoom), sheet({ id, image, corners, edit } | null: `image`, an ImageBitmap, is transferred), opacity(0..1), theme(night):
 *  a call made before `ready` is kept (the last of each) and sent then. */
export function mount(host, {
  title = '',
  night = false,
  on = {},
  timeout = 20000
} = {}) {
  const frame = document.createElement('iframe'),
    channel = new MessageChannel(),
    port = channel.port1,
    pending = new Map(),
    known = {
      markers: new Set(),
      axes: new Set(),
      sheet: null
    };
  let ready = false,
    loads = 0,
    gone = false;
  frame.setAttribute('sandbox', 'allow-scripts');
  frame.setAttribute('referrerpolicy', 'no-referrer');
  frame.title = title;
  frame.className = 'f-satview';
  frame.src = '/__setup/satview'; // a route of the launcher of this computer (tools/satview_page.py)

  const destroy = () => {
    if (gone) return;
    gone = true;
    clearTimeout(late);
    port.close();
    frame.remove();
  };
  const fail = code => {
    destroy();
    on.fail?.(code);
  };
  const late = setTimeout(() => fail('no-view'), timeout);
  const post = (m, transfer = []) => {
    if (gone) return;
    if (ready) port.postMessage(m, transfer);
    else pending.set(m.t, [m, transfer]);
  };
  port.onmessage = e => {
    const m = P.fromView(e.data, known);
    if (!m || gone) return;
    if (m.t === 'ready') {
      if (ready) return;
      ready = true;
      clearTimeout(late);
      // the order of the first sending: the theme and the place before the marks and the sheet
      for (const t of ['theme', 'view', 'items', 'sheet', 'opacity'])
        if (pending.has(t)) port.postMessage(...pending.get(t));
      pending.clear();
      on.ready?.();
    } else if (m.t === 'tiles-failed') on.fail?.('tiles');
    else on[m.t]?.(m);
  };
  frame.addEventListener('load', () => {
    if (++loads > 1) return fail('reloaded');
    // the frame's origin is opaque: '*' is the only target that reaches it, and the port is all that is given
    frame.contentWindow.postMessage('sog-satview', '*', [channel.port2]);
  });
  post({
    t: 'theme',
    night: !!night
  });
  host.append(frame);

  return {
    show({
      markers = [],
      axes = []
    } = {}) {
      known.markers = new Set(markers.filter(m => m.edit).map(m => m.id));
      known.axes = new Set(axes.filter(a => a.edit).map(a => a.id));
      post({
        t: 'items',
        markers,
        axes
      });
    },
    view(at, zoom) {
      post({
        t: 'view',
        at,
        zoom
      });
    },
    sheet(s) {
      known.sheet = s?.edit ? s.id : null;
      post(s ? {
        t: 'sheet',
        id: s.id,
        image: s.image,
        corners: s.corners,
        edit: !!s.edit
      } : {
        t: 'sheet',
        id: null
      }, s ? [s.image] : []);
    },
    opacity(value) {
      post({
        t: 'opacity',
        value
      });
    },
    theme(n) {
      post({
        t: 'theme',
        night: !!n
      });
    },
    destroy
  };
}
