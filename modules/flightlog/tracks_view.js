// V3 flightlog — the VIEW of the tracks of the measured flights (SOG-0993: My flights, and Fleet for the tracks kept with the
// company's mission reports): the tracks on the map of « État des aéronefs », in plan or in a tilted view (curtains from the ground, a fixed camera), coloured by altitude, the selector (aircraft, period; the zone is the frame of the map), the list folded and the
// vertical profile of the chosen flight. The computation is modules/stats/tracks.js, the journals are read by phases.js and
// journals.js, the profile is the Carte's (maps/lib/profile_embed.js). Nothing is written, and a journal is read only when the map
// of the block is on screen. Every value of a journal reaches the screen as TEXT (textContent), never as markup.
//   createTracks(ctx, { alive, kept }) → { overlay, attach(root, st), load(entries, note), stop() }
//     kept: the tracks come from load() (entries of stats/tracks.js keptTracks: the reports), never from a journal — no folder, no
//     file button; without any track nothing is shown but the note. load(entries, note): note is a sentence already translated
//     (what could not be read), '' none.
//     overlay: what the map of fleet_state_view.js draws over its base: { bounds(), plain(g, toC, size), tiles(map), stop() } ;
//     attach(root, st): after each drawing of the screen, puts the selector before the map of root and the rest after it (st: the
//       state of the aircraft, for the registrations of the fleet).
//   drawTrackProfile(canvas, track, live) → le profil d'altitude d'un trajet, le dessin de la vue (partagé avec le débriefing, SOG-0869)
import {
  parseWindows
} from '../stats/phases.js';
import {
  journalText,
  outputJob,
  outputFiles
} from '../stats/journals.js';
import {
  ALTITUDE_BANDS,
  TRACK_LIMITS,
  tracksOf,
  keptTracks,
  mergeTracks,
  filesFor,
  periodStart,
  aircraftOf,
  selectTracks,
  bandPieces,
  tiltView,
  coupeOf
} from '../stats/tracks.js';
import {
  loadRender,
  loadOutlines,
  plainView,
  drawPlain
} from '../maps/lib/map_base.js';
import {
  loadProfile,
  profilePen,
  followTheme
} from '../maps/lib/profile_embed.js';
import {
  verticalAt
} from '../../frame/lib/vertical_path.js';
import {
  fold
} from '../../frame/lib/fold.js';
import {
  fmtDur
} from '../../frame/lib/time.js';
import {
  svg
} from '../../frame/lib/icons.js';
import '../../frame/lib/vlimit.js';
import {
  dayText
} from './model.js';

export const TX = {
  aircraft: ['Aéronef', 'Aircraft', 'Luftfahrzeug', 'Aeronave'],
  allAircraft: ['Tous les aéronefs', 'All aircraft', 'Alle Luftfahrzeuge', 'Todas las aeronaves'],
  period: ['Période', 'Period', 'Zeitraum', 'Periodo'],
  d30: ['30 jours', '30 days', '30 Tage', '30 días'],
  d7: ['7 jours', '7 days', '7 Tage', '7 días'],
  year: ['Cette année', 'This year', 'Dieses Jahr', 'Este año'],
  all: ['Tout', 'All', 'Alles', 'Todo'],
  // les mots du Compte rendu (modules/report, measFiles) : le même geste, les mêmes mots
  files: ['Choisir des journaux', 'Choose journals', 'Protokolle wählen', 'Elegir registros'],
  none: ['Trajets\u202f: les journaux du Fuel Phase Monitor sont sur le poste du simulateur.',
    'Tracks: the Fuel Phase Monitor journals are on the simulator computer.',
    'Strecken: Die Protokolle des Fuel Phase Monitor liegen auf dem Simulatorrechner.',
    'Trayectos: los registros del Fuel Phase Monitor están en el equipo del simulador.'
  ],
  reading: ['Lecture des journaux…', 'Reading the journals…', 'Protokolle werden gelesen…', 'Leyendo los registros…'],
  here: ['Vos vols mesurés sur ce poste.', 'Your flights measured on this computer.', 'Ihre auf diesem Rechner gemessenen Flüge.',
    'Sus vuelos medidos en este equipo.'
  ],
  chosen: ['Vos vols mesurés, lus dans les journaux choisis.', 'Your measured flights, read from the chosen journals.',
    'Ihre gemessenen Flüge aus den gewählten Protokollen.', 'Sus vuelos medidos, leídos en los registros elegidos.'
  ],
  keptFleet: ['Vols de la flotte gardés par les pilotes avec leur compte rendu.',
    'Fleet flights the pilots kept with their report.', 'Flüge der Flotte, von den Piloten mit ihrem Bericht gespeichert.',
    'Vuelos de la flota guardados por los pilotos con su informe.'
  ],
  noKept: ['Aucun trajet gardé sur la période choisie.', 'No kept track in the chosen period.',
    'Keine gespeicherte Strecke im gewählten Zeitraum.', 'Ningún trayecto guardado en el periodo elegido.'
  ],
  framed1: ['1 vol dans le cadre de la carte.', '1 flight within the map frame.', '1 Flug im Kartenausschnitt.',
    '1 vuelo dentro del encuadre del mapa.'
  ],
  framedN: ['{n} vols dans le cadre de la carte.', '{n} flights within the map frame.', '{n} Flüge im Kartenausschnitt.',
    '{n} vuelos dentro del encuadre del mapa.'
  ],
  flight1: ['1 vol', '1 flight', '1 Flug', '1 vuelo'],
  flightN: ['{n} vols', '{n} flights', '{n} Flüge', '{n} vuelos'],
  noFlight: ['Aucun vol sur cette période.', 'No flight in this period.', 'Kein Flug in diesem Zeitraum.',
    'Ningún vuelo en este periodo.'
  ],
  noFramed: ['Aucun vol dans le cadre de la carte.', 'No flight within the map frame.', 'Kein Flug im Kartenausschnitt.',
    'Ningún vuelo dentro del encuadre del mapa.'
  ],
  // les mots des Fiches (modules/aircraft/sheets_texts.js, measOutputEmpty)
  empty: ['Aucun journal FuelPhaseMonitor dans {l}.', 'No FuelPhaseMonitor journal in {l}.', 'Kein FuelPhaseMonitor-Protokoll in {l}.',
    'Ningún registro FuelPhaseMonitor en {l}.'
  ],
  outFleet: ['{r} (hors flotte)', '{r} (not in the fleet)', '{r} (nicht in der Flotte)', '{r} (fuera de la flota)'],
  noReg: ['Immatriculation absente', 'No registration', 'Kein Kennzeichen', 'Sin matrícula'],
  profile: ['Profil du vol', 'Flight profile', 'Flugprofil', 'Perfil del vuelo'],
  max: ['max {a}', 'max {a}', 'max. {a}', 'máx. {a}'],
  below: ['sous {a}', 'below {a}', 'unter {a}', 'por debajo de {a}'],
  above: ['au-dessus de {a}', 'above {a}', 'über {a}', 'por encima de {a}'],
  tilted: ['Vue inclinée', 'Tilted view', 'Schräge Ansicht', 'Vista inclinada'],
  flat: ['Vue en plan', 'Plan view', 'Draufsicht', 'Vista en planta'],
  times: ['Vue inclinée\u202f: hauteurs grossies {n} fois.', 'Tilted view: heights magnified {n} times.',
    'Schräge Ansicht: Höhen {n}-fach überhöht.', 'Vista inclinada: alturas ampliadas {n} veces.'
  ],
  scale: ['Vue inclinée\u202f: hauteurs à l’échelle.', 'Tilted view: heights to scale.', 'Schräge Ansicht: Höhen maßstabsgetreu.',
    'Vista inclinada: alturas a escala.'
  ],
  cut: ['Trajet incomplet\u202f: trop de sauts.', 'Incomplete track: too many jumps.', 'Unvollständige Strecke: zu viele Sprünge.',
    'Trayecto incompleto: demasiados saltos.'
  ],
  older: ['{n} vols plus anciens non montrés.', '{n} older flights not shown.', '{n} ältere Flüge nicht gezeigt.',
    '{n} vuelos anteriores no mostrados.'
  ],
  left: ['{n} journaux plus anciens non lus.', '{n} older journals not read.', '{n} ältere Protokolle nicht gelesen.',
    '{n} registros anteriores no leídos.'
  ],
  skipped: ['{n} lignes illisibles ignorées.', '{n} unreadable lines skipped.', '{n} unlesbare Zeilen übersprungen.',
    '{n} líneas ilegibles omitidas.'
  ],
  bad: ['{f}\u202f: {e}', '{f}: {e}', '{f}: {e}', '{f}: {e}']
};
const PERIODS = [
  ['30d', 'd30'],
  ['7d', 'd7'],
  ['year', 'year'],
  ['all', 'all']
];
const TAP = 14; // px around a finger

const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
};

/** The four colours of the altitude bands: one hue (the accent of the design), from light to dark by day, dim to bright by night. */
function ramp(host) {
  const probe = el('span');
  probe.style.display = 'none';
  host.append(probe);
  const rgb = v => {
      probe.style.color = `var(${v})`;
      const c = getComputedStyle(probe).color,
        n = (c.match(/[\d.]+/g) || [0, 0, 0]).slice(0, 3).map(Number);
      return c.startsWith('color(') ? n.map(x => x * 255) : n;
    },
    accent = rgb('--sog-accent'),
    surface = rgb('--sog-surface'),
    text = rgb('--sog-text'),
    mix = (a, b, k) => `rgb(${a.map((x, i) => Math.round(x * k + b[i] * (1 - k))).join(', ')})`;
  probe.remove();
  return {
    band: [mix(accent, surface, .45), mix(accent, surface, .7), mix(accent, surface, 1), mix(accent, text, .5)],
    casing: mix(text, surface, .3),
    none: mix(text, surface, .5),
    surface: mix(surface, surface, 1),
    text: mix(text, text, 1),
    edge: mix(text, surface, .2)
  };
}

export function createTracks(ctx, {
  alive = () => true,
  kept = false
} = {}) {
  const t = (row, v) => ctx.t(row, v),
    S = {
      tracks: [],
      period: '30d',
      key: null, // every aircraft
      chosen: '',
      listOpen: false,
      mode: kept ? 'kept' : '', // '' not read yet, 'output', 'files', 'none'; 'kept': the tracks of the reports, given by load()
      loaded: '', // what load() was last given
      busy: false,
      seq: 0, // a later read, or a gesture, wins over an earlier read
      cache: new Map(),
      folder: [],
      label: '',
      notes: [],
      zone: null, // the frame of the map, after a gesture of the pilot on the tiles
      tilt: false, // the tilted view: the pilot's choice, not kept
      view: null, // its geometry while it is drawn
      layer: null, // its canvas and marks, over the map
      btn: null,
      sizes: null, // the frame followed: a tilted view is drawn again when it changes size
      size: '',
      outlines: false,
      st: null,
      box: null,
      toC: null,
      map: null,
      bar: null,
      under: null
    };
  const live = () => alive() && !S.stopped;
  const alt = ft => ft === null ? '' : globalThis.SogVlimit.boundText(ft >= 6000 ? {
    kind: 'fl',
    value: Math.round(ft / 100)
  } : {
    kind: 'ft',
    value: Math.max(0, Math.round(ft / 100) * 100)
  });
  const fleet = () => new Set((S.st?.rows || []).map(r => r.key));
  const nameOf = tr => !tr.key ? t(TX.noReg) : fleet().has(tr.key) ? tr.reg : t(TX.outFleet, {
    r: tr.reg
  });
  const since = () => periodStart(S.period);
  /** There are tracks to choose among (journals read, or tracks kept with reports). */
  const ready = () => S.mode === 'output' || S.mode === 'files' || S.mode === 'kept' && S.tracks.length > 0;
  const drawn = () => selectTracks(S.tracks, {
    key: S.key,
    since: since()
  });
  const listed = () => S.zone && S.map ? selectTracks(drawn(), {
    bounds: S.zone
  }) : drawn();

  /** The rows of the journals read, into tracks; what was left out is said. */
  function build(rows, notes) {
    const r = tracksOf(rows);
    S.tracks = r.tracks;
    S.notes = [...notes, r.dropped ? t(TX.older, {
      n: r.dropped
    }) : ''].filter(Boolean);
  }

  /** The journals of the period from the Output folder of the workstation (launcher); one read at a time wins. */
  async function readFolder() {
    const seq = ++S.seq,
      {
        names,
        left
      } = filesFor(S.folder, since());
    S.busy = true;
    render();
    const rows = [],
      notes = [];
    let skipped = 0;
    for (const name of names) {
      let got = S.cache.get(name);
      if (!got) {
        const r = await outputJob(ctx.launcher, {
          action: 'read',
          name
        });
        try {
          if (!r?.ok || typeof r._text !== 'string') throw Error(String(r?.message || r?.reason || 'unreadable').slice(0, 200));
          got = parseWindows(r._text);
          S.cache.set(name, got);
        } catch (e) {
          notes.push(t(TX.bad, {
            f: name,
            e: String(e.message || e).slice(0, 200)
          }));
        }
      }
      if (!live() || seq !== S.seq) return;
      if (got) {
        skipped += got.skipped;
        for (const x of got.rows) rows.push(x);
      }
    }
    if (skipped) notes.push(t(TX.skipped, {
      n: skipped
    }));
    if (left) notes.push(t(TX.left, {
      n: left
    }));
    S.busy = false;
    build(rows, notes);
    render(true);
  }

  /** Journals chosen on the device (a gesture: it wins over a read of the folder under way). */
  async function readFiles(files) {
    const seq = ++S.seq,
      list = [...files].slice(0, TRACK_LIMITS.files),
      rows = [],
      notes = [];
    let skipped = 0;
    S.busy = true;
    render();
    for (const f of list) {
      try {
        const got = parseWindows(await journalText(f));
        skipped += got.skipped;
        for (const x of got.rows) rows.push(x);
      } catch (e) {
        ctx.notify(t(TX.bad, {
          f: String(f.name).slice(0, 80),
          e: String(e.message || e).slice(0, 200)
        }));
      }
      if (!live() || seq !== S.seq) return;
    }
    S.busy = false;
    if (skipped) notes.push(t(TX.skipped, {
      n: skipped
    }));
    if (files.length > list.length) notes.push(t(TX.left, {
      n: files.length - list.length
    }));
    if (rows.length) {
      S.mode = 'files';
      S.period = 'all'; // a chosen journal is shown whole
      S.chosen = '';
      S.zone = null;
    }
    build(rows, notes);
    render(true);
  }

  /** The first time the map is on screen: the folder of the workstation, when there is one. */
  async function start() {
    if (S.mode) return;
    S.mode = 'none';
    S.busy = true;
    const r = await outputJob(ctx.launcher, {
      action: 'status'
    });
    if (!live() || S.seq) return; // the pilot chose files meanwhile
    S.busy = false;
    if (r?.ok && r.exists === true) {
      S.folder = outputFiles(r);
      S.label = String(r.label || '').slice(0, 200);
      if (S.folder.length) {
        S.mode = 'output';
        return readFolder();
      }
    }
    render();
  }

  /** The box around some tracks. */
  function extentOf(list) {
    return list.reduce((b, tr) => ({
      s: Math.min(b.s, tr.box.s),
      n: Math.max(b.n, tr.box.n),
      w: Math.min(b.w, tr.box.w),
      e: Math.max(b.e, tr.box.e)
    }), {
      s: 90,
      n: -90,
      w: Infinity,
      e: -Infinity
    });
  }

  /** The box around every drawn track, or null. */
  function bounds() {
    const list = drawn();
    return list.length ? extentOf(list) : null;
  }

  /** The pieces of one colour of the drawn tracks: [{ band, chosen, pts }], the chosen flight last. */
  function pieces() {
    const out = [];
    for (const tr of [...drawn()].sort((a, b) => (a.id === S.chosen) - (b.id === S.chosen))) {
      for (const seg of tr.segments) {
        let cur = null;
        for (let i = 1; i < seg.length; i++)
          for (const {
              band,
              a,
              b
            }
            of bandPieces(seg[i - 1], seg[i])) {
            if (!cur || cur.band !== band) out.push(cur = {
              band,
              chosen: tr.id === S.chosen,
              pts: [a]
            });
            cur.pts.push(b);
          }
      }
    }
    return out;
  }

  function paintPlain(g) {
    if (!S.box || !S.toC) return;
    const c = ramp(S.box),
      list = pieces();
    g.save();
    g.lineJoin = g.lineCap = 'round';
    for (const casing of [true, false])
      for (const p of list) {
        g.strokeStyle = casing ? c.casing : p.band < 0 ? c.none : c.band[p.band];
        g.lineWidth = (p.chosen ? 4 : 2) + (casing ? 1.5 : 0);
        g.globalAlpha = S.chosen && !p.chosen ? .55 : 1;
        g.beginPath();
        p.pts.forEach((q, i) => {
          const xy = S.toC(q.lat, q.lon);
          if (i) g.lineTo(xy.x, xy.y);
          else g.moveTo(xy.x, xy.y);
        });
        g.stroke();
      }
    g.restore();
  }

  function paintTiles() {
    const map = S.map;
    if (!map || !S.box) return;
    const c = ramp(S.box),
      data = {
        type: 'FeatureCollection',
        features: pieces().map(p => ({
          type: 'Feature',
          properties: {
            c: p.band < 0 ? c.none : c.band[p.band],
            w: p.chosen ? 4 : 2,
            o: S.chosen && !p.chosen ? .55 : 1
          },
          geometry: {
            type: 'LineString',
            coordinates: p.pts.map(q => [q.lon, q.lat])
          }
        }))
      };
    try {
      const src = map.getSource('sog-tracks');
      if (src) return src.setData(data);
      map.addSource('sog-tracks', {
        type: 'geojson',
        data
      });
      const layout = {
        'line-join': 'round',
        'line-cap': 'round'
      };
      map.addLayer({
        id: 'sog-tracks-case',
        type: 'line',
        source: 'sog-tracks',
        layout,
        paint: {
          'line-color': c.casing,
          'line-width': ['+', ['get', 'w'], 1.5],
          'line-opacity': ['get', 'o']
        }
      });
      map.addLayer({
        id: 'sog-tracks',
        type: 'line',
        source: 'sog-tracks',
        layout,
        paint: {
          'line-color': ['get', 'c'],
          'line-width': ['get', 'w'],
          'line-opacity': ['get', 'o']
        }
      });
    } catch {
      // the map is being removed: nothing to draw on
    }
  }

  const overlay = {
    bounds,
    plain(g, toC) {
      S.toC = toC;
      paintPlain(g);
      start();
    },
    tiles(map) {
      S.map = map;
      S.zone = null; // a new map is framed afresh
      map.on('moveend', e => {
        if (!e.originalEvent) return; // a fit of ours is not a choice of zone
        const b = map.getBounds();
        S.zone = {
          s: b.getSouth(),
          n: b.getNorth(),
          w: b.getWest(),
          e: b.getEast()
        };
        render();
      });
      paintTiles();
      render(); // the sentence now counts the flights within the frame
      start();
    },
    stop() {
      S.map = S.toC = null;
    }
  };

  // ---------------------------------------------------------------- the tilted view
  /** The flights of the tilted view: those of the list (the frame chosen in the plan view), none before the journals are read. */
  const tiltable = () => ready() ? listed() : [];

  function tiltOff() {
    S.view = null;
    S.box?.classList.remove('trk-tilted');
    S.layer?.remove();
  }

  function tiltButton(box) {
    if (!S.btn) {
      S.btn = el('button', 'trk-3d');
      S.btn.type = 'button';
      S.btn.addEventListener('click', () => {
        S.tilt = !S.tilt;
        render();
      });
    }
    const text = S.tilt ? '2D' : '3D',
      label = t(S.tilt ? TX.flat : TX.tilted);
    if (S.btn.textContent !== text) S.btn.textContent = text;
    if (S.btn.title !== label) {
      S.btn.title = label;
      S.btn.setAttribute('aria-label', label);
    }
    if (S.btn.parentNode !== box) box.append(S.btn);
  }

  /** Where north is: a thin needle with its « N » at the tip. */
  function needle(g, [ux, uy], c) {
    const x = 28,
      y = 30,
      at = (d, side = 0) => [x + ux * d - uy * side, y + uy * d + ux * side];
    g.save();
    g.fillStyle = c.surface;
    g.strokeStyle = c.edge;
    g.lineWidth = 1;
    g.beginPath();
    g.arc(x, y, 21, 0, 2 * Math.PI);
    g.fill();
    g.stroke();
    g.strokeStyle = g.fillStyle = c.text;
    g.lineWidth = 1.5;
    g.beginPath();
    g.moveTo(...at(-17));
    g.lineTo(...at(2));
    g.stroke();
    g.beginPath();
    g.moveTo(...at(7));
    g.lineTo(...at(-3, 3.5));
    g.lineTo(...at(-3, -3.5));
    g.closePath();
    g.fill();
    g.font = '700 11px sans-serif';
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillText('N', ...at(14));
    g.restore();
  }

  /** The curtains of some flights (from the ground to the altitude), far ones first, on a layer of their own laid with one
   *  transparency: what stands in front never adds up. */
  function curtains(g, canvas, dpr, view, tracks, colour, alpha) {
    const layer = document.createElement('canvas');
    layer.width = canvas.width;
    layer.height = canvas.height;
    const c = layer.getContext('2d'),
      quads = [];
    c.setTransform(dpr, 0, 0, dpr, 0, 0);
    for (const tr of tracks)
      for (const seg of tr.segments)
        for (let i = 1; i < seg.length; i++)
          for (const {
              band,
              a,
              b
            }
            of bandPieces(seg[i - 1], seg[i])) {
            if (a.alt === null || b.alt === null) continue;
            const p = view.xy(a.lat, a.lon),
              q = view.xy(b.lat, b.lon);
            quads.push({
              depth: p.depth + q.depth,
              colour: colour(band),
              pts: [p, q, view.xy(b.lat, b.lon, b.alt), view.xy(a.lat, a.lon, a.alt)]
            });
          }
    for (const quad of quads.sort((a, b) => a.depth - b.depth)) {
      c.fillStyle = c.strokeStyle = quad.colour;
      c.lineWidth = .6;
      c.beginPath();
      quad.pts.forEach((p, i) => i ? c.lineTo(p.x, p.y) : c.moveTo(p.x, p.y));
      c.closePath();
      c.fill();
      c.stroke();
    }
    g.save();
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.globalAlpha = alpha;
    g.drawImage(layer, 0, 0);
    g.restore();
  }

  /** The lines of some flights, at their altitude (high) or on the ground, in the colours of the legend. */
  function paths(g, view, tracks, high, colour, width, alpha) {
    g.save();
    g.globalAlpha = alpha;
    g.lineCap = g.lineJoin = 'round';
    g.lineWidth = width;
    for (const tr of tracks)
      for (const seg of tr.segments)
        for (let i = 1; i < seg.length; i++)
          for (const {
              band,
              a,
              b
            }
            of bandPieces(seg[i - 1], seg[i])) {
            const p = view.xy(a.lat, a.lon, high ? a.alt : 0),
              q = view.xy(b.lat, b.lon, high ? b.alt : 0);
            g.strokeStyle = colour(band);
            g.beginPath();
            g.moveTo(p.x, p.y);
            g.lineTo(q.x, q.y);
            g.stroke();
          }
    g.restore();
  }

  /** The tilted view over the map and its button: our own drawing on the outlines of the countries, the same with or without the
   *  tiles. It takes no gesture (a finger on it scrolls the page); the map under it is hidden, not removed. */
  function drawTilt() {
    const box = S.box;
    if (!box || !live()) return;
    const list = tiltable();
    if (!list.length) {
      S.btn?.remove();
      return tiltOff();
    }
    tiltButton(box);
    if (!S.tilt) return tiltOff();
    if (!window.MapsRender) return loadRender().then(drawTilt, () => {});
    if (!window.MAPS_OUTLINES && !S.outlines) {
      S.outlines = true; // asked once: the view is drawn without them meanwhile
      loadOutlines(ctx.aerodb).then(drawTilt, () => {});
    }
    const W = box.clientWidth,
      H = box.clientHeight,
      dpr = Math.min(3, window.devicePixelRatio || 1),
      extent = extentOf(list),
      view = W && H ? tiltView(list, {
        W,
        H,
        plane: plainView(extent, 1000, 1000, 0).toC
      }) : null;
    if (!view) return tiltOff();
    S.view = view;
    if (!S.layer) {
      S.layer = el('div', 'trk-tilt');
      S.layer.append(el('canvas'), el('div', 'fs-marks'));
    }
    const [canvas, marks] = S.layer.children;
    if (S.layer.parentNode !== box) box.append(S.layer);
    box.classList.add('trk-tilted');
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    const g = canvas.getContext('2d'),
      c = ramp(box),
      colour = band => band < 0 ? c.none : c.band[band],
      mid = (extent.s + extent.n) / 2;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    // render.js measures the width of one degree on the equator (0,0 → 0,1) to repeat the world across the date line: the view
    // being turned, those two points are answered at the latitude drawn
    drawPlain(g, (lat, lon) => view.xy(lat === 0 && (lon === 0 || lon === 1) ? mid : lat, lon), W, H);
    const chosen = list.find(x => x.id === S.chosen),
      shown = chosen ? [chosen] : list;
    if (chosen) curtains(g, canvas, dpr, view, list.filter(x => x !== chosen), colour, .2);
    curtains(g, canvas, dpr, view, shown, colour, chosen ? .7 : .45);
    paths(g, view, shown, true, colour, chosen ? 3 : 2, 1);
    paths(g, view, list, false, colour, 2, chosen ? .7 : 1); // on the ground, over every curtain: no flight is ever hidden
    needle(g, view.north, c);
    // the aerodromes: a copy of each mark of the map, at its place in this view (a tap picks it as on the map)
    marks.replaceChildren();
    for (const m of box.querySelectorAll('.fs-mark')) {
      const at = !m.closest('.trk-tilt') && S.st?.coords?.get(m.dataset.fsPick),
        p = at && view.xy(at.lat, at.lon);
      if (!p || p.x < 0 || p.x > W || p.y < 0 || p.y > H) continue;
      const copy = m.cloneNode(true);
      copy.className = 'fs-mark';
      copy.style.cssText = `left:${p.x}px;top:${p.y}px`;
      marks.append(copy);
    }
    const say = S.under.querySelector('.trk-times'),
      words = view.times > 1 ? t(TX.times, {
        n: view.times
      }) : t(TX.scale);
    if (say && say.textContent !== words) say.textContent = words;
    S.size = `${W}x${H}`;
  }

  /** The flight under a tap: the nearest line within TAP px, '' none. */
  function hit(x, y) {
    // tilted: the path at its height and its line on the ground
    const view = S.tilt && S.view,
      projects = view ? [q => view.xy(q.lat, q.lon, q.alt), q => view.xy(q.lat, q.lon)] : S.map ? [q => S.map.project([q.lon, q.lat])] : S
      .toC ? [q => S.toC(q.lat, q.lon)] : [];
    let best = '',
      d = TAP;
    for (const project of projects)
      for (const tr of view ? tiltable() : drawn())
        for (const seg of tr.segments) {
          let a = project(seg[0]);
          for (let i = 1; i < seg.length; i++) {
            const b = project(seg[i]),
              dx = b.x - a.x,
              dy = b.y - a.y,
              k = Math.max(0, Math.min(1, ((x - a.x) * dx + (y - a.y) * dy) / (dx * dx + dy * dy || 1))),
              e = Math.hypot(x - a.x - k * dx, y - a.y - k * dy);
            if (e < d) {
              d = e;
              best = tr.id;
            }
            a = b;
          }
        }
    return best;
  }
  let down = null;
  const onDown = e => {
    down = [e.clientX, e.clientY];
  };
  const onClick = e => {
    if (e.target.closest('button, a, summary') || down && Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 6) return;
    const r = S.box.getBoundingClientRect();
    choose(hit(e.clientX - r.left, e.clientY - r.top));
  };

  function choose(id) {
    if (S.chosen === id) id = '';
    S.chosen = id;
    render(false, true);
  }

  function select(label, options, value, onChange) {
    const s = el('select');
    s.setAttribute('aria-label', label);
    for (const [v, text] of options) {
      const o = el('option', '', text);
      o.value = v;
      s.append(o);
    }
    s.value = value;
    s.addEventListener('change', () => onChange(s.value));
    return s;
  }

  function renderBar() {
    const bar = S.bar,
      key = JSON.stringify([aircraftOf(S.tracks).map(a => a.key), [...fleet()], S.period, S.key, S.mode, ctx.lang?.()]);
    if (bar.dataset.k === key) return;
    bar.dataset.k = key;
    bar.hidden = !ready();
    const who = [
      ['*', t(TX.allAircraft)], ...aircraftOf(S.tracks).map(a => [`=${a.key}`, nameOf(a)])
    ];
    const file = el('input');
    file.type = 'file';
    file.accept = '.csv,.gz,.txt';
    file.multiple = true;
    file.hidden = true;
    file.dataset.trk = 'file';
    file.addEventListener('change', () => readFiles(file.files));
    const pick = el('button', 'trk-pick');
    pick.type = 'button';
    pick.innerHTML = svg('folder', {
      size: 20
    });
    pick.setAttribute('aria-label', t(TX.files));
    pick.title = t(TX.files);
    pick.addEventListener('click', () => file.click());
    bar.replaceChildren(select(t(TX.aircraft), who, S.key === null ? '*' : `=${S.key}`, v => {
      S.key = v === '*' ? null : v.slice(1);
      changed();
    }), select(t(TX.period), PERIODS.map(([v, k]) => [v, t(TX[k])]), S.period, v => {
      S.period = v;
      changed();
      if (S.mode === 'output') readFolder();
    }), ...kept ? [] : [pick, file]);
  }

  /** The selector changed: the frame of the map is free again and follows the new tracks. */
  function changed() {
    S.zone = null;
    if (!drawn().some(x => x.id === S.chosen)) S.chosen = '';
    render(true);
  }

  function legend() {
    const c = ramp(S.under),
      marks = ALTITUDE_BANDS.map(alt),
      texts = [t(TX.below, {
        a: marks[0]
      }), `${marks[0]} – ${marks[1]}`, `${marks[1]} – ${marks[2]}`, t(TX.above, {
        a: marks[2]
      })],
      box = el('div', 'trk-legend');
    texts.forEach((text, i) => {
      const s = el('span'),
        mark = el('i');
      mark.style.background = c.band[i];
      s.append(mark, text);
      box.append(s);
    });
    return box;
  }

  const count = (n, one, many) => n === 1 ? t(one) : t(many, {
    n
  });
  const lineOf = tr => [nameOf(tr), dayText(String(tr.startUtc || '').slice(0, 10), row => t(row)), fmtDur(tr.minutes), alt(tr.topFt)]
    .filter(
      Boolean); // the day as My flights writes it
  /** What the line of a kept track also says: who kept it. */
  const whoOf = tr => kept && tr.by ? [tr.by] : [];

  const drawCoupe = (canvas, tr) => drawTrackProfile(canvas, tr, live);

  function renderUnder() {
    const parts = [];
    if (S.busy) parts.push(el('p', 'trk-say', t(TX.reading)));
    else if (S.mode === 'none') {
      const p = el('p', 'trk-say', S.folder.length || !S.label ? t(TX.none) : t(TX.empty, {
          l: S.label
        })),
        file = el('input'),
        b = el('button', '', t(TX.files));
      file.type = 'file';
      file.accept = '.csv,.gz,.txt';
      file.multiple = true;
      file.hidden = true;
      file.dataset.trk = 'file';
      file.addEventListener('change', () => readFiles(file.files));
      b.type = 'button';
      b.addEventListener('click', () => file.click());
      parts.push(p, b, file);
    } else if (ready()) {
      const list = listed(),
        framed = !!S.map,
        said = !drawn().length ? t(kept ? TX.noKept : TX.noFlight) : !list.length ? t(TX.noFramed) : [t(kept ? TX.keptFleet : S.mode ===
            'files' ? TX.chosen : TX
            .here), framed ?
          count(list.length, TX.framed1, TX.framedN) : ''
        ].filter(Boolean).join(' ');
      if (drawn().length) parts.push(legend()); // no track drawn: the colours would explain nothing
      if (S.tilt && list.length) parts.push(el('p', 'trk-say trk-times'));
      parts.push(el('p', 'trk-say', said));
      if (list.length) {
        const holder = el('div');
        holder.innerHTML = fold({
          cls: 'trk-fold',
          key: 'trk-list',
          open: S.listOpen,
          title: count(list.length, TX.flight1, TX.flightN),
          body: '<ul class="trk-list"></ul>'
        });
        const d = holder.firstElementChild;
        d.addEventListener('toggle', () => S.listOpen = d.open);
        for (const tr of list) {
          const li = el('li'),
            b = el('button');
          b.type = 'button';
          b.setAttribute('aria-pressed', String(tr.id === S.chosen));
          for (const bit of [...lineOf(tr), ...whoOf(tr)]) b.append(el('span', '', bit));
          b.addEventListener('click', () => choose(tr.id));
          li.append(b);
          d.querySelector('ul').append(li);
        }
        parts.push(d);
      }
    }
    const tr = drawn().find(x => x.id === S.chosen);
    let canvas = null;
    if (tr && !S.busy) {
      canvas = el('canvas', 'trk-coupe');
      parts.push(el('p', 'trk-head', [t(TX.profile), ...lineOf(tr).slice(0, 3), t(TX.max, {
        a: alt(tr.topFt)
      })].join(' · ')), canvas);
      if (tr.cut) parts.push(el('p', 'trk-say', t(TX.cut)));
    }
    for (const n of S.notes) parts.push(el('p', 'trk-say trk-note', n));
    S.under.replaceChildren(...parts);
    if (canvas) drawCoupe(canvas, tr);
  }

  /** Redraws what the state shows: fit = the drawn tracks changed (the map frames them again). */
  function render(fit = false, paint = false) {
    if (!live() || !S.under) return;
    renderBar();
    renderUnder();
    if (fit) S.box?._fs?.redraw?.();
    drawTilt();
    if (fit || paint) {
      if (S.map) paintTiles();
      else if (!fit) S.box?._fs?.redraw?.();
    }
  }

  return {
    overlay,
    load(entries, note = '') {
      const given = JSON.stringify([entries, note]);
      if (given === S.loaded) return; // the same reports read again: the frame and the choice stay
      S.loaded = given;
      const r = mergeTracks([], keptTracks(entries));
      S.tracks = r.tracks;
      S.notes = [r.dropped ? t(TX.older, {
        n: r.dropped
      }) : '', note].filter(Boolean);
      if (!S.tracks.some(x => x.key === S.key)) S.key = null;
      changed();
    },
    attach(root, st) {
      S.st = st;
      const box = root?.querySelector?.('[data-fs-map]');
      if (!box) return;
      // Fleet without any kept track (nor a report that could not be read): the map stays as it is, nothing is added
      if (kept && !S.under && !S.tracks.length && !S.notes.length) return;
      if (!S.bar) {
        S.bar = el('div', 'trk-bar');
        S.bar.hidden = true;
        S.under = el('div', 'trk');
      }
      if (box !== S.box) {
        S.box?.removeEventListener('pointerdown', onDown);
        S.box?.removeEventListener('click', onClick);
        tiltOff();
        S.sizes?.disconnect();
        S.box = box;
        S.sizes = new ResizeObserver(() => {
          if (S.view && S.size !== `${box.clientWidth}x${box.clientHeight}`) drawTilt();
        });
        S.sizes.observe(box);
        box.addEventListener('pointerdown', onDown);
        box.addEventListener('click', onClick);
      }
      // the selector, the map and what goes with it stay one column (at 1280 the map is the right column of the block)
      let col = box.closest('.trk-col');
      if (!col) {
        col = el('div', 'trk-col');
        box.replaceWith(col);
        col.append(box);
      }
      if (col.firstChild !== S.bar) col.prepend(S.bar);
      if (col.lastChild !== S.under) col.append(S.under);
      render();
    },
    stop() {
      S.stopped = true;
      S.sizes?.disconnect();
      S.box?.removeEventListener('pointerdown', onDown);
      S.box?.removeEventListener('click', onClick);
    }
  };
}

/** The style of the view, added by the host to its <style> (tokens of the frame). */
/** Le profil d'altitude mesuré d'un trajet le long de sa distance, dans `canvas` : le dessin des trajets de Mes vols, partagé avec le
 *  débriefing d'un vol (SOG-0869 ; accord de Trajets, 30 déc. 2026) ; live() faux (l'écran quitté) : rien n'est posé. Le canvas s'en va
 *  si le profil ne peut se dessiner (moins de deux points, une altitude inconnue, profil non chargé) ; il doit être visible et dimensionné
 *  à l'appel (.trk-coupe). */
export async function drawTrackProfile(canvas, tr, live = () => true) {
  const c = coupeOf(tr),
    L = c && await loadProfile();
  if (!L) return canvas.remove();
  let data;
  try {
    data = await L.MapsProfile.build(c.points.map((p, i) => ({
      lat: p.lat,
      lon: p.lon,
      noMark: i > 0 && i < c.points.length - 1
    })), {
      path: c.path,
      altAt: verticalAt
    });
  } catch {
    return canvas.remove();
  }
  if (!live() || !canvas.isConnected) return;
  const W = canvas.clientWidth,
    H = canvas.clientHeight,
    dpr = Math.min(3, window.devicePixelRatio || 1);
  if (!W || !H) return;
  canvas.width = Math.round(W * dpr);
  canvas.height = Math.round(H * dpr);
  const g = profilePen(canvas);
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  L.MapsProfile.draw(g, data, {
    W,
    H,
    scale: .8
  });
  followTheme(canvas, () => drawTrackProfile(canvas, tr, live)); // SOG-1021 : les couleurs du design et du ton, suivies à l'écran
}

export const TRK_STYLE = `.trk-col{min-width:0}
.trk-bar{display:flex;gap:6px;align-items:center;margin:0 0 6px}
.trk-bar[hidden]{display:none}
.trk-bar select{min-width:0;min-height:40px;flex:2}
.trk-bar select:first-child{flex:3}
.trk-bar .trk-pick{flex:none;min-width:44px;min-height:40px;padding:0;display:grid;place-items:center}
.trk-col .fs-map.trk-tilted>.fs-gl,.trk-col .fs-map.trk-tilted>.fs-marks{visibility:hidden}
.trk-tilt{position:absolute;inset:0;z-index:4}
.trk-tilt canvas{position:absolute;inset:0;width:100%;height:100%}
.trk-tilt .fs-marks{z-index:1}
.trk-3d{position:absolute;top:8px;right:8px;z-index:5;width:44px;height:44px;min-height:44px;margin:0;padding:0;border:1px solid var(--sog-border);border-radius:var(--sog-radius,8px);background:var(--sog-surface);color:var(--sog-text);font:inherit;font-weight:700;cursor:pointer}
.trk-say{font-size:var(--sog-size-s);color:var(--sog-muted);margin:6px 0 0}
.trk-legend{display:flex;flex-wrap:wrap;gap:0 10px;margin-top:6px;font-size:11px;color:var(--sog-muted)}
.trk-legend span{white-space:nowrap}
.trk-legend i{display:inline-block;width:12px;height:4px;vertical-align:middle;margin-right:4px}
.trk-fold>summary{padding:10px 4px}
.trk-list{list-style:none;margin:0;padding:0;max-height:50vh;overflow:auto}
.trk-list button{display:flex;gap:10px;width:100%;min-height:40px;align-items:center;text-align:left;border:0;border-top:1px solid var(--sog-border);border-radius:0;background:none;color:var(--sog-text);font:inherit;font-size:var(--sog-size-s);padding:0 4px;cursor:pointer}
.trk-list button span:first-child{font-weight:700}
.trk-list button[aria-pressed=true]{background:color-mix(in srgb, var(--sog-accent) 12%, var(--sog-surface))}
.trk-head{font-size:var(--sog-size-s);font-weight:600;margin:8px 0 4px}
.trk-coupe{display:block;width:100%;height:140px}
.trk-col .fs-mark .fs-ad{background:var(--sog-surface);padding:0 3px}
@media (min-width:980px){.trk-coupe{height:200px}}`;
