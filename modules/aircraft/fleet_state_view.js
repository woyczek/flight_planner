// V3 aircraft — la VUE de l'état des aéronefs (SOG-0988) : la carte, les blocs et leur style ; la lecture, les mots et la ligne sont
// fleet_state_read.js (découpé pour SOG-0992), le calcul fleet_state.js. Deux endroits, un seul rendu de la ligne d'état (sayHtml) : dans
// Flotte (Maintenance et Compagnie) la ligne entre dans la ligne existante de chaque aéronef et la carte « État des aéronefs » ne garde que
// la carte des positions (mapCard) ; dans Mes vols, le bloc replié sous « Activité » a ses lignes (stateHtml). La carte : le socle de la Carte
// (maps/lib/map_base.js : le fond uni tout de suite, sans réseau ; le fond à tuiles ensuite, demandé seulement quand la carte est à l'écran)
// et les signes des familles de frame/lib/icons.js. Rien n'est écrit.
//   TX, loadFleetState, sayHtml : ceux de fleet_state_read.js, rendus aussi d'ici pour les hôtes de la vue
//   stateHtml(ctx, st, { wide, mapOpen }) → le bloc de Mes vols ; mapCard(ctx, st, { wide, mapOpen }) → la carte de Flotte ;
//   hoursNote(ctx, st) → les phrases sous la liste ; summaryText(ctx, st) → la phrase repliée
//   mountMap(root, ctx, st, { alive, onPick }) → { st, update, stop } | null ; pick(root, ad, { toggle, scroll }) : un terrain choisi
//   heldMap(root) / syncMap(root, ctx, st, { held, alive, onPick }) : la carte gardée d'un redessin de l'hôte à l'autre
import '../../frame/lib/esc.js';
import {
  TX,
  loadFleetState,
  sayHtml,
  dueText,
  isLate,
  LINE_STYLE
} from './fleet_state_read.js';
import {
  svg
} from '../../frame/lib/icons.js';
import {
  fold
} from '../../frame/lib/fold.js';
import {
  themeOf
} from '../../frame/lib/theme.js'; // sombre ou clair : le thème résolu du cadre (design, ton, réglage de l'appareil), lu en un seul endroit
import {
  loadMapLibre,
  startTiles,
  styleFor,
  mapSize,
  loadRender,
  loadOutlines,
  plainView,
  drawPlain
} from '../maps/lib/map_base.js';

export {
  TX,
  loadFleetState,
  sayHtml
};

const esc = globalThis.FrameEsc;

/** Les terrains placés sur la carte : ceux dont AeroDB connaît la position. */
const placed = st => st.ads.filter(x => st.coords?.has(x.ad));

/** Une ligne du bloc de Mes vols : immatriculation et modèle, « hors service » (le badge de Flotte), puis la ligne d'état. */
function rowHtml(ctx, r, wide) {
  return `<li data-reg="${esc(r.reg)}"${r.at ? ` data-fs-ad="${esc(r.at.ad)}"` : ''}><b>${esc(r.reg)}${r.label ? `<small>${esc(r.label)}</small>` : ''}${r.out ? ` <span class="f-badge" data-kind="warn">${esc(ctx.t(TX.out))}</span>` : ''}</b>${sayHtml(ctx, r, { wide })}</li>`;
}
/** Les phrases sous la liste, une fois chacune : les heures comptées sur les comptes rendus seuls (sans acquisition notée : la phrase
 *  seule si aucun aéronef n'en a, les aéronefs nommés si certains en ont une) ; les aéronefs sans intervalle de révision
 *  (ni fiche du type, ni défaut de la compagnie : rien sur leur ligne), par immatriculation, au-delà de cinq leur nombre ; '' sinon. */
export function hoursNote(ctx, st) {
  if (!st) return '';
  const regs = l => l.length > 5 ? ctx.t(TX.acN, {
      n: l.length
    }) : l.join(', '),
    none = st.rows.filter(r => !r.due).map(r => r.reg),
    list = regs(none),
    // les heures : aucune acquisition notée, la phrase seule ; certaines, les autres aéronefs nommés ; toutes, rien
    bare = st.rows.filter(r => !r.acquired).map(r => r.reg),
    how = !bare.length ? '' : bare.length === st.rows.length ? ctx.t(TX.fromReports) : ctx.t(TX.fromReportsSome, {
      list: regs(bare)
    });
  const n = st.staleUnknown || 0,
    bad = n ? `<p class="f-muted fs-how" data-fs-bad>${esc(n === 1 ? ctx.t(TX.bad1) : ctx.t(TX.badN, { n }))}</p>` : '';
  return `${bad}${how ? `<p class="f-muted fs-how" data-fs-how>${esc(how)}</p>` : ''}${none.length ? `<p class="f-muted fs-how" data-fs-nointerval>${esc(ctx.t(TX.noInterval, { list }))}</p>` : ''}`;
}
const mapLine = (ctx, n) => n === 1 ? ctx.t(TX.map1) : ctx.t(TX.mapN, {
  n
});

/** Le bloc de Mes vols : les lignes rangées par terrain puis par immatriculation (la carte et les lignes se répondent ; les aéronefs sans
 *  position à la fin), la phrase des heures, la carte (à côté des lignes sur un grand écran ; repliée sous « Carte · n terrains » au
 *  téléphone). Aucun terrain placé : pas de carte. */
export function stateHtml(ctx, st, {
  wide = false,
  mapOpen = true
} = {}) {
  const n = placed(st).length,
    rows = [...st.rows].sort((x, y) => (x.at ? 0 : 1) - (y.at ? 0 : 1) || String(x.at?.ad || '').localeCompare(String(y.at?.ad || '')) ||
      x.key.localeCompare(y.key)),
    list = `<ul class="fs-list">${rows.map(r => rowHtml(ctx, r, wide)).join('')}</ul>${hoursNote(ctx, st)}`,
    map = '<div class="fs-map" data-fs-map></div>';
  if (!n) return `<div class="fs" data-fleet-state>${list}</div>`;
  return wide ? `<div class="fs fs-wide" data-fleet-state><div class="fs-cols"><div>${list}</div>${map}</div></div>` :
    `<div class="fs" data-fleet-state>${list}${fold({ cls: 'fs-mapfold', key: 'fs-map', open: mapOpen, title: mapLine(ctx, n), body: map })}</div>`;
}

/** La carte de Flotte : la carte des positions seule, au-dessus de la liste, OUVERTE d'office (« il faut qu'on voie une carte ») ; au téléphone,
 *  repliable sous « Carte · n terrains » (le repli est retenu par l'hôte) et haute d'un tiers de l'écran environ ; '' sans terrain placé. */
export function mapCard(ctx, st, {
  wide = false,
  mapOpen = true
} = {}) {
  const n = st ? placed(st).length : 0;
  if (!n) return '';
  const map = '<div class="fs-map" data-fs-map></div>';
  return wide ? `<section class="f-card fs-wide" data-fleet-block data-fleet-state><h2>${esc(ctx.t(TX.title))}</h2>${map}</section>` :
    `<section class="f-card fs-mapcard" data-fleet-block data-fleet-state>${fold({ cls: 'fs-mapfold', key: 'fs-map', open: mapOpen, title: mapLine(ctx, n), body: map })}</section>`;
}

/** La phrase du pli replié : « 4 aéronefs sur 2 terrains » (les aéronefs situés ; « 3 aéronefs » sans aucune position), suivie de la révision
 *  dépassée quand il y en a une (« · F-XQ34 : révision dépassée de 3 h » ; plusieurs : leur nombre) ; rien à signaler : rien de plus. */
export function summaryText(ctx, st) {
  const t = (row, v) => ctx.t(row, v),
    k = st.rows.filter(r => r.at).length,
    m = st.ads.length,
    acs = n => n === 1 ? t(TX.ac1) : t(TX.acN, {
      n
    }),
    a = !k ? acs(st.rows.length) : m === 1 ? t(TX.at1, {
      a: acs(k)
    }) : t(TX.atN, {
      a: acs(k),
      n: m
    }),
    late = st.rows.filter(r => isLate(r.due));
  return !late.length ? a : late.length === 1 ? t(TX.lateOne, {
    a,
    r: late[0].reg,
    d: dueText(ctx, late[0].due)
  }) : t(TX.lateN, {
    a,
    n: late.length
  });
}

/** Un terrain touché sur la carte : sa marque et les lignes de ce terrain (`data-fs-ad`, dans Flotte comme dans Mes vols) prennent le même
 *  surlignage, la première ligne ramenée à l'écran ; le reste démarqué. Avec toggle (Mes vols), la marque déjà choisie touchée de nouveau
 *  rend tout à sa place ; '' : rien de choisi. scroll faux (un redessin de l'hôte) : le surlignage seul, la page ne bouge pas — elle ne
 *  défile que quand le pilote vient de toucher la marque. */
export function pick(root, ad, {
  toggle = false,
  scroll = true
} = {}) {
  if (toggle && ad && root?.querySelector?.(`[data-fs-pick="${CSS.escape(ad)}"][data-fs-hit]`)) ad = '';
  let first = null;
  for (const el of root?.querySelectorAll?.('[data-fs-ad]') || []) {
    const on = !!ad && el.dataset.fsAd === ad;
    el.toggleAttribute('data-fs-hit', on);
    if (on && !first) first = el;
  }
  for (const b of root?.querySelectorAll?.('[data-fs-pick]') || []) b.toggleAttribute('data-fs-hit', !!ad && b.dataset.fsPick === ad);
  if (scroll) first?.scrollIntoView?.({
    block: 'nearest'
  });
  return ad;
}

/** La marque d'un terrain : une seule famille, son signe (un seul aéronef : le signe sans « 1 ») ; familles mêlées ou famille inconnue : le
 *  nombre seul, sans signe (jamais le signe de l'avion pour un hélicoptère). */
function markEl(ctx, st, x) {
  const rows = st.rows.filter(r => r.at?.ad === x.ad),
    sign = rows.every(r => r.sign && r.sign === rows[0].sign) ? rows[0].sign : '',
    b = document.createElement('button');
  b.type = 'button';
  b.className = 'fs-mark';
  b.dataset.fsPick = x.ad;
  b.setAttribute('aria-label', ctx.t(TX.mark, {
    ad: x.ad,
    a: rows.length === 1 ? ctx.t(TX.ac1) : ctx.t(TX.acN, {
      n: rows.length
    })
  }));
  b.innerHTML = `${sign ? svg(sign, { size: 18 }) : ''}${!sign || rows.length > 1 ? `<span class="fs-n">${rows.length}</span>` : ''}<span class="fs-ad">${esc(x.ad)}</span>`;
  return b;
}

/** L'emprise des terrains placés, avec une marge ; un seul terrain : un demi-degré autour. */
function fitOf(pts) {
  const lat = pts.map(p => p.lat),
    lon = pts.map(p => p.lon),
    pad = (lo, hi) => Math.max(0.25, (hi - lo) * 0.25);
  const s = Math.min(...lat),
    n = Math.max(...lat),
    w = Math.min(...lon),
    e = Math.max(...lon);
  return {
    s: s - pad(s, n),
    n: n + pad(s, n),
    w: w - pad(w, e),
    e: e + pad(w, e)
  };
}

/** L'emprise des terrains réunie à celle de l'hôte (overlay.bounds() → { s, n, w, e } ou null, une valeur fausse écartée). */
function withOverlay(f, overlay) {
  let b = null;
  try {
    b = overlay?.bounds?.() || null;
  } catch {
    b = null;
  }
  const ok = b && [b.s, b.n].every(v => Number.isFinite(v) && Math.abs(v) <= 90) && [b.w, b.e].every(v => Number.isFinite(v) && Math.abs(
      v) <= 180) &&
    b.s <= b.n && b.w <= b.e;
  if (!ok) return f;
  return f ? {
    s: Math.min(f.s, b.s),
    n: Math.max(f.n, b.n),
    w: Math.min(f.w, b.w),
    e: Math.max(f.e, b.e)
  } : {
    ...b
  };
}

/** Ce que la carte dessine d'un état : les terrains placés, leur position, le nombre et le signe de leurs aéronefs ; deux états de même
 *  empreinte donnent la même carte (rien n'est redessiné). */
function marksOf(st) {
  return placed(st).map(x => {
    const rows = st.rows.filter(r => r.at?.ad === x.ad);
    return [x.ad, st.coords.get(x.ad).lat, st.coords.get(x.ad).lon, rows.length, rows.map(r => r.sign || '-').join(',')];
  });
}
/** Le style du fond de la carte : celui de nuit quand le thème résolu du cadre est sombre (frame/lib/theme.js themeOf), sinon celui de jour. */
export const mapStyle = () => styleFor({
  dark: themeOf().dark
});

/** La carte du bloc, quand son cadre est à l'écran : le fond uni tout de suite (Mercator, contours des pays, aucun réseau), puis le fond à
 *  tuiles du socle s'il vient (UNE demande par montage) ; les marques sont des boutons (un toucher : onPick). La carte reste montée d'une
 *  relecture à l'autre : update(st) ne déplace que les marques, et ne fait rien quand elles n'ont pas changé ; stop() retire la carte. */
export function mountMap(root, ctx, st, {
  alive = () => true,
  onPick = ad => pick(root, ad, {
    toggle: true
  }),
  overlay = null
} = {}) {
  const box = root?.querySelector?.('[data-fs-map]');
  // à l'écran seulement : un pli fermé ne monte rien (aucune tuile demandée), même quand son contenu garde une boîte
  if (!box || box.dataset.fsOn || box.closest('details:not([open])') || !box.getClientRects().length) return box?._fs || null;
  box.dataset.fsOn = '1';
  let gone = false,
    map = null,
    taken = false,
    ready = false, // la projection du fond uni (maps/render.js) chargée
    sig = '',
    fit = null,
    pts = [], // les terrains placés du dernier état
    els = [],
    markers = [];
  const live = () => !gone && alive() && box.isConnected,
    canvas = document.createElement('canvas'),
    marks = document.createElement('div');
  canvas.className = 'fs-plain';
  marks.className = 'fs-marks';
  box.append(canvas, marks);
  // le fond uni et les marques placées par sa projection (tant que les tuiles n'ont pas pris la relève)
  const plain = () => {
    if (!live() || taken || !fit || !ready) return;
    const W = Math.max(1, box.clientWidth),
      H = Math.max(1, box.clientHeight),
      dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    canvas.style.width = `${W}px`;
    canvas.style.height = `${H}px`;
    const g = canvas.getContext('2d');
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    const v = plainView(fit, W, H, 28);
    drawPlain(g, v.toC, W, H);
    try {
      overlay?.plain?.(g, v.toC, {
        w: W,
        h: H
      }); // SOG-0993 : ce que l'hôte dessine sur le fond uni (les trajets), sous les marques
    } catch {
      // un dessin de l'hôte qui échoue ne casse pas la carte
    }
    for (const {
        p,
        el
      }
      of els) {
      const c = v.toC(p.lat, p.lon);
      el.style.left = `${c.x}px`;
      el.style.top = `${c.y}px`;
      if (el.parentNode !== marks) marks.append(el);
    }
  };
  // les marques sur le fond à tuiles
  const pin = () => {
    for (const m of markers) m.remove();
    markers = els.map(({
      p,
      el
    }) => {
      el.style.left = el.style.top = '';
      return new window.maplibregl.Marker({
        element: el
      }).setLngLat([p.lon, p.lat]).addTo(map);
    });
  };
  const handle = {
    st,
    /** Un nouvel état : rien quand ses marques sont les mêmes ; sinon les marques refaites et l'emprise recadrée, la carte gardée. */
    update(next) {
      handle.st = next;
      const k = JSON.stringify(marksOf(next));
      if (k === sig) return;
      sig = k;
      pts = placed(next).map(x => ({
        ...x,
        ...next.coords.get(x.ad)
      }));
      const chosen = els.find(x => x.el.hasAttribute('data-fs-hit'))?.p.ad ||
        ''; // le terrain choisi reste choisi quand les marques bougent
      for (const {
          el
        }
        of els) el.remove();
      els = pts.map(p => ({
        p,
        el: markEl(ctx, next, p)
      }));
      for (const x of els) x.el.toggleAttribute('data-fs-hit', !!chosen && x.p.ad === chosen);
      reframe();
      if (taken) pin();
    },
    /** SOG-0993 : ce que l'hôte dessine a changé (les journaux arrivent après la carte) : l'emprise refaite avec la sienne, le fond uni
     *  redessiné ; sur les tuiles, l'hôte redessine lui-même. */
    redraw() {
      if (live()) reframe();
    },
    stop() {
      gone = true;
      try {
        overlay?.stop?.();
      } catch {
        // rien à arrêter chez l'hôte
      }
      box.removeEventListener('click', onClick);
      try {
        map?.remove();
      } catch {
        // déjà retirée
      }
    }
  };
  // l'emprise : les terrains placés, réunis à celle de l'hôte (overlay.bounds) ; recadrée seulement quand elle a bougé
  function reframe() {
    const f = withOverlay(pts.length ? fitOf(pts) : null, overlay),
      moved = f && (!fit || ['s', 'n', 'w', 'e'].some(c => Math.abs(f[c] - fit[c]) > 1e-6));
    if (f) fit = f;
    if (taken) {
      if (moved) map.fitBounds([
        [fit.w, fit.s],
        [fit.e, fit.n]
      ], {
        padding: 28,
        animate: false
      });
    } else plain();
  }
  handle.update(st);
  loadRender().then(() => {
    ready = true;
    plain();
    loadOutlines(ctx.aerodb).then(plain, () => {});
  }, () => {});
  const onClick = e => {
    const b = e.target.closest?.('[data-fs-pick]');
    if (b) onPick(b.dataset.fsPick);
  };
  box.addEventListener('click', onClick);
  // le fond à tuiles : demandé maintenant que la carte est à l'écran (jamais plus tôt), une fois ; il remplace le fond uni s'il vient
  const gl = document.createElement('div');
  gl.className = 'fs-gl';
  box.append(gl);
  loadMapLibre().then(() => live() && startTiles(gl, {
    style: mapStyle(),
    bounds: [
      [fit.w, fit.s],
      [fit.e, fit.n]
    ],
    padding: 28,
    attributionControl: {
      compact: true
    },
    alive: live
  })).then(m => {
    if (!m) return gl.remove();
    if (!live()) return m.remove();
    map = m;
    gl.querySelector('.maplibregl-ctrl-attrib-button')?.setAttribute('aria-label', ctx.t(TX.mentions));
    mapSize(map, gl);
    // la relève une fois le fond à tuiles dessiné : jusque-là, le fond uni et ses marques restent (aucun instant de carte vide)
    const take = () => {
      if (!live()) return;
      taken = true;
      box.classList.add('fs-tiles');
      map.fitBounds([
        [fit.w, fit.s],
        [fit.e, fit.n]
      ], {
        padding: 28,
        animate: false
      }); // l'emprise a pu changer pendant le chargement
      pin();
      try {
        overlay?.tiles?.(map); // SOG-0993 : l'hôte dessine sur le fond à tuiles, une fois par montage
      } catch {
        // un dessin de l'hôte qui échoue ne casse pas la carte
      }
    };
    if (map.loaded?.()) take();
    else map.once('idle', take); // startTiles rend la carte à son « load » : « idle » vient quand ses tuiles sont dessinées
  }, () => gl.remove());
  box._fs = handle;
  return handle;
}

/** La carte montée de root, gardée hors du DOM le temps d'un redessin de l'hôte (innerHTML) : rendue par syncMap. */
export const heldMap = root => root?.querySelector?.('[data-fs-map][data-fs-on]') || null;
/** Après un redessin ou une relecture : la carte gardée reprend sa place et ne reçoit que le nouvel état (update : les marques seules,
 *  rien quand elles n'ont pas changé ; aucune tuile redemandée) ; sans place pour elle (plus de terrain placé), elle s'arrête ; sans carte
 *  montée, celle du dessin se monte si elle est à l'écran. */
export function syncMap(root, ctx, st, {
  held = null,
  alive = () => true,
  onPick,
  overlay = null
} = {}) {
  const slot = root?.querySelector?.('[data-fs-map]');
  if (held?._fs && slot && st) {
    if (held !== slot) slot.replaceWith(held);
    held._fs.update(st);
    return held._fs;
  }
  if (held && held !== slot) held._fs?.stop();
  return st && slot ? mountMap(root, ctx, st, {
    alive,
    overlay,
    ...(onPick ? {
      onPick
    } : {})
  }) : null;
}

/** Le style de la vue, posé par chaque hôte dans son <style> (jetons du cadre ; aucune règle propre à un hôte). */
export const FS_STYLE = `${LINE_STYLE}
[data-fleet-state] .fs-list{list-style:none;margin:0;padding:0}
[data-fleet-state] .fs-list>li{display:grid;gap:2px;padding:8px 4px;border-top:1px solid var(--sog-border)}
[data-fleet-state] .fs-list>li:first-child{border-top:0}
[data-fs-hit]{background:color-mix(in srgb, var(--sog-accent) 12%, var(--sog-surface))}
[data-fleet-state] .fs-list b small{font-weight:400;color:var(--sog-muted);margin-left:6px}
[data-fleet-state] .fs-list b .f-badge{font-weight:400}
.f-item .fs-say{flex-basis:100%;color:var(--sog-text)}
.fs-how{font-size:var(--sog-size-s);margin:8px 0 0}
[data-fleet-state] .fs-cols{display:grid;grid-template-columns:minmax(0,1fr) minmax(280px,420px);gap:12px;align-items:start}
[data-fleet-state] details.fs-mapfold>summary{padding:10px 4px}
[data-fleet-state] .fs-map{position:relative;height:clamp(160px, 33vh, 300px);border:1px solid var(--sog-border);background:var(--sog-surface-2, var(--sog-surface));overflow:hidden}
[data-fleet-state].fs-wide .fs-map{height:300px}
[data-fleet-state] .fs-plain,[data-fleet-state] .fs-gl,[data-fleet-state] .fs-marks{position:absolute;inset:0}
[data-fleet-state] .fs-marks{pointer-events:none}
[data-fleet-state] .fs-tiles .fs-plain{display:none}
[data-fleet-state] .fs-map:not(.fs-tiles) .fs-gl{visibility:hidden}
[data-fleet-state] .fs-mark{position:absolute;transform:translate(-50%,-50%);pointer-events:auto;display:flex;align-items:center;gap:4px;min-height:32px;min-width:32px;padding:2px 6px;margin:0;background:var(--sog-surface);color:var(--sog-text);border:1px solid var(--sog-border);font:inherit;font-size:var(--sog-size-s);cursor:pointer}
[data-fleet-state] .fs-mark .fs-n{font-weight:700}
[data-fleet-state] .fs-mark[data-fs-hit]{background:color-mix(in srgb, var(--sog-accent) 12%, var(--sog-surface));border-color:var(--sog-accent);box-shadow:0 0 0 2px var(--sog-accent)}
[data-fleet-state] .fs-mark .fs-ad{position:absolute;top:100%;left:50%;transform:translateX(-50%);font-size:11px;font-weight:400;color:var(--sog-muted);white-space:nowrap}`;
