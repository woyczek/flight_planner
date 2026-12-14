// The closed list of messages between the frame of the suite and its satellite view (frame/SPEC.md, « Satellite view »).
// Classic script: the view inlines it, the parent imports it; it sets one global and reads nothing.
// Both directions REBUILD the message from the fields it names: an unknown type, an extra key, a number out of bounds or an unknown id gives null.
// Positions are [lat, lon] in degrees; the four corners of a sheet: top-left, top-right, bottom-right, bottom-left.
(() => {
  const ID = /^[A-Za-z0-9._-]{1,64}$/;
  const MAX = Object.freeze({
    markers: 200,
    axes: 50,
    label: 80,
    side: 8192
  });
  const STATES = Object.freeze(['check', 'ok', 'refused', 'stale']);
  const num = (v, lo, hi) => typeof v === 'number' && Number.isFinite(v) && v >= lo && v <= hi;
  const lat = v => num(v, -85, 85);
  const lon = v => num(v, -180, 180);
  const pos = p => Array.isArray(p) && p.length === 2 && lat(p[0]) && lon(p[1]) ? [p[0], p[1]] : null;
  const positions = (list, n) => {
    if (!Array.isArray(list) || list.length !== n) return null;
    const out = Array.from(list, pos); // (Array.from visits the holes of a sparse array; map and every skip them)
    return out.every(Boolean) ? out : null;
  };
  const id = v => typeof v === 'string' && ID.test(v);
  const cap = v => v === null || (num(v, 0, 360) && v < 360);
  const text = v => typeof v === 'string' && v.length <= MAX.label;
  const exact = (o, keys) => !!o && typeof o === 'object' && !Array.isArray(o) && Object.keys(o).length === keys.length && keys.every(k =>
    Object.hasOwn(o, k));
  // a list of items, each rebuilt by `one`; a bad item or a repeated id refuses the whole list
  const list = (v, max, one) => {
    if (!Array.isArray(v) || v.length > max) return null;
    const out = Array.from(v, one);
    return out.every(Boolean) && new Set(out.map(x => x.id)).size === out.length ? out : null;
  };
  const marker = m => exact(m, ['id', 'lat', 'lon', 'cap', 'label', 'state', 'edit']) && id(m.id) && lat(m.lat) && lon(m.lon) && cap(m
    .cap) && text(m.label) && STATES.includes(m.state) && typeof m.edit === 'boolean' ? {
    id: m.id,
    lat: m.lat,
    lon: m.lon,
    cap: m.cap,
    label: m.label,
    state: m.state,
    edit: m.edit
  } : null;
  const axis = a => {
    if (!exact(a, ['id', 'points', 'label', 'state', 'edit']) || !id(a.id) || !text(a.label) || !STATES.includes(a.state) || typeof a
      .edit !== 'boolean') return null;
    const points = positions(a.points, 2);
    return points && {
      id: a.id,
      points,
      label: a.label,
      state: a.state,
      edit: a.edit
    };
  };

  /** From the suite to the view. The image of a sheet is an ImageBitmap (transferred), each side at most MAX.side. */
  function toView(m) {
    switch (m?.t) {
      case 'theme':
        return exact(m, ['t', 'night']) && typeof m.night === 'boolean' ? {
          t: 'theme',
          night: m.night
        } : null;
      case 'view': {
        const at = pos(m.at);
        return exact(m, ['t', 'at', 'zoom']) && at && num(m.zoom, 3, 19) ? {
          t: 'view',
          at,
          zoom: m.zoom
        } : null;
      }
      case 'items': {
        if (!exact(m, ['t', 'markers', 'axes'])) return null;
        const markers = list(m.markers, MAX.markers, marker),
          axes = list(m.axes, MAX.axes, axis);
        return markers && axes ? {
          t: 'items',
          markers,
          axes
        } : null;
      }
      case 'sheet': {
        if (exact(m, ['t', 'id'])) return m.id === null ? {
          t: 'sheet',
          id: null
        } : null;
        const corners = positions(m.corners, 4),
          img = m.image;
        return exact(m, ['t', 'id', 'image', 'corners', 'edit']) && id(m.id) && corners && typeof m.edit === 'boolean' &&
          typeof ImageBitmap === 'function' && img instanceof ImageBitmap && num(img.width, 1, MAX.side) && num(img.height, 1, MAX.side) ?
          {
            t: 'sheet',
            id: m.id,
            image: img,
            corners,
            edit: m.edit
          } : null;
      }
      case 'opacity':
        return exact(m, ['t', 'value']) && num(m.value, 0, 1) ? {
          t: 'opacity',
          value: m.value
        } : null;
      default:
        return null;
    }
  }

  /** From the view to the suite. `known`: { markers: Set, axes: Set, sheet: id or null } of what the suite has sent and lets move. */
  function fromView(m, known) {
    switch (m?.t) {
      case 'ready':
      case 'tiles-failed':
        return exact(m, ['t']) ? {
          t: m.t
        } : null;
      case 'marker':
        return exact(m, ['t', 'id', 'lat', 'lon', 'cap']) && known.markers.has(m.id) && lat(m.lat) && lon(m.lon) && cap(m.cap) ? {
          t: 'marker',
          id: m.id,
          lat: m.lat,
          lon: m.lon,
          cap: m.cap
        } : null;
      case 'axis': {
        const points = positions(m.points, 2);
        return exact(m, ['t', 'id', 'points']) && known.axes.has(m.id) && points ? {
          t: 'axis',
          id: m.id,
          points
        } : null;
      }
      case 'sheet': {
        const corners = positions(m.corners, 4);
        return exact(m, ['t', 'id', 'corners']) && m.id !== null && m.id === known.sheet && corners ? {
          t: 'sheet',
          id: m.id,
          corners
        } : null;
      }
      default:
        return null;
    }
  }
  globalThis.SogSatProtocol = Object.freeze({
    MAX,
    toView,
    fromView
  });
})();
