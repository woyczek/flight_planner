// Carburant — les noms de la route sans position, et ce que la base n'a pas pu lire (14 déc. 2026, sorti de module.js).
// API : TEXTS (les phrases « non vérifié », étalées dans TX) ; unreadOf(aerodb, noms) → ceux que la base n'a pas pu vérifier ;
// baseBack(S, resolveRoute, refresh) : la base relue, ce qui n'avait pas été vérifié se relit ; unresolvedZones(s, seq, points, lent) et
// zoneNote(s, seq, points, ligne, lent) : la zone d'un nom inconnu ; lent = [gone, renderPts, tt, esc, lineOf, setLine, TX].
import * as ZG from './zone_gap.js'; // « zone manquante » : ce qui manque, le geste, les replis externes (SOG-0143)
import {
  said
} from './plan_lines.js';
import {
  isIcaoAlpha
} from '../../frame/lib/ad_field.js';

export const TEXTS = {
  altnUnread: ['Dégagement {id} : position non vérifiée (base aéronautique indisponible), non compté',
    'Alternate {id}: position not checked (aeronautical database unavailable), not counted',
    'Ausweichflugplatz {id}: Position nicht geprüft (Luftfahrtdatenbank nicht verfügbar), nicht gezählt',
    'Alternativo {id}: posición sin verificar (base aeronáutica no disponible), no contado'
  ],
  directWhyUnread: ['{id} : non vérifié, base aéronautique indisponible.', '{id}: not checked, aeronautical database unavailable.',
    '{id}: nicht geprüft, Luftfahrtdatenbank nicht verfügbar.', '{id}: sin verificar, base aeronáutica no disponible.'
  ],
  ptUnread: ['{id} : non vérifié, base aéronautique indisponible', '{id}: not checked, aeronautical database unavailable',
    '{id}: nicht geprüft, Luftfahrtdatenbank nicht verfügbar',
    '{id}: sin verificar, base aeronáutica no disponible'
  ],
  ptUnreadRow: ['non vérifié : base aéronautique indisponible', 'not checked: aeronautical database unavailable',
    'nicht geprüft: Luftfahrtdatenbank nicht verfügbar',
    'sin verificar: base aeronáutica no disponible'
  ],
  unreadPts: ['Points non vérifiés (base aéronautique indisponible) : {l}', 'Points not checked (aeronautical database unavailable): {l}',
    'Nicht geprüfte Punkte (Luftfahrtdatenbank nicht verfügbar): {l}', 'Puntos sin verificar (base aeronáutica no disponible): {l}'
  ],
};

/** Les noms sans position que la base n'a pas pu vérifier (limite du dépôt, hors ligne) : jamais dits « inconnus ». */
export async function unreadOf(A, names) {
  if (!names.length || !A?.unread) return [];
  const got = await Promise.all(names.map(n => Promise.resolve(A.unread(n)).catch(() => false)));
  return names.filter((_, i) => got[i] === true);
}

/** La base relue : ce que l'écran n'avait pas pu vérifier se relit seul, sans que le pilote retape. */
export function baseBack(S, resolveRoute, refresh) {
  if (!S?.body) return;
  let draw = false;
  if (S.altnData?.unread) {
    S.altnData = null;
    draw = true;
  }
  if (S.altnGeo?.state === 'unread') {
    S.altnGeo = null;
    draw = true;
  }
  if (S.unreadNames?.length) resolveRoute(false);
  if (draw) refresh();
}

/** La zone probable de chaque point inconnu (celle du point résolu qui le précède, sinon du départ) et son état, sur sa ligne. */
export async function unresolvedZones(s, seq, points, [gone, renderPts, tt, esc]) {
  const A = s.ctx.aerodb;
  if (!A?.zones || !s.unres?.rows?.length) return;
  const zones = await Promise.resolve().then(() => A.zones()).catch(() => null);
  if (!Array.isArray(zones) || gone(s) || seq !== s.routeSeq) return;
  const lang = Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(s.ctx.lang?.() || 'fr')),
    memo = new Map(),
    kept = await ZG.keptOf(s.ctx.data); // SOG-0739 : « à reconstruire » seulement si l'état gardé par Données le dit
  for (const row of s.unres.rows) {
    const p = points[row.i] || points[0],
      z = !row.unread && ZG.zoneAt(zones, p); // un nom non vérifié n'accuse aucune zone
    if (!z) continue;
    if (!memo.has(z.id)) memo.set(z.id, ZG.zoneState(A, z, p, kept));
    const state = await memo.get(z.id);
    if (gone(s) || seq !== s.routeSeq) return;
    row.gap = {
      id: z.id,
      name: z.names?.[lang] || z.id,
      state
    };
  }
  renderPts();
  // SOG-0143 : une ligne en trois temps par zone en cause, sous la route (ce qui manque, le geste, les replis externes)
  const box = s.body?.querySelector('[data-zonegaps]'),
    seen = new Set();
  if (box) box.innerHTML = s.unres.rows.map(x => x.gap).filter(g => g && ZG.STATES.includes(g.state) && !seen.has(g.id) && seen.add(g.id))
    .map(g => ZG.gapHtml(g, {
      tt,
      esc,
      lnm: s.lnm
    })).join('');
}

/** Des noms inconnus : quand la base n'a aucun point publié à 60 NM d'un terrain du vol, la ligne le dit (la zone manque, pas le point ;
 *  SOG-0012 : la zone EI de la base n'a que des terrains et des navaids). */
export async function zoneNote(s, seq, points, line, [gone, renderPts, tt, , lineOf, setLine, TX]) {
  const ends = [points[0], points.at(-1)].filter(p => p && isIcaoAlpha(p.id || '') && Number.isFinite(+p.lat));
  for (const p of ends) {
    const near = await Promise.resolve().then(() => s.ctx.aerodb?.points?.({
      lat: +p.lat,
      lon: +p.lon,
      radiusNm: 60
    })).catch(() => null);
    if (gone(s) || seq !== s.routeSeq) return;
    if (Array.isArray(near) && !near.length) {
      if (s.unres) {
        s.unres.zone = {
          icao: p.id,
          st: p.id.slice(0, 2)
        };
        renderPts();
      }
      if (lineOf('unres', s)?.text === line) setLine('unres', said('reserve', line + tt(TX.noPointsNear, {
        icao: p.id,
        st: p.id.slice(0, 2)
      })), s);
      return;
    }
  }
}
