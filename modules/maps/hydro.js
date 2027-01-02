// V3 maps — the seaplane water areas of BASULM on the Map (SOG-0846, lot 2; the ergonomist, 8 Dec 2026 and 2 Jan 2027). AeroDB reads them (`aerodb.hydrosurfaces()`:
// the published file, else the one delivered with the application — on every device, the phone too; no site contacted). ONE box for the water, the one that
// exists (« Plan d'eau » of « Terrains », adfWater, K3558): a site is an aerodrome on water without code, the sign « Plan d'eau » (the anchor), its sheet that of an
// aerodrome without code (ad_bare.js). The water field of the base first, then BASULM: one site, one sign — a site is left out when the base has the same code, or
// a water field (nature.js isWater) within SAME_KM. The status is said in OUR words only (TX.hydroStatus, the closed table of AeroDB); the © mention is the
// catalogue's (`credit` of the entry `basulm`), never doubled.
//
// API:
//   hydroRead()      -> reads the sites at mount (S.hydro); the Map is redrawn when they arrive
//   withHydro(data)  -> the data of the drawing with the sites of BASULM among its aerodromes (the same object without a site to add)
//   hydroLines(b)    -> the HTML of the sheet of a site b (ad_bare.js pinBare), '' for another aerodrome without code
import {
  S,
  esc,
  tt,
  altTxt
} from './state.js';
import {
  TX
} from './texts.js';
import {
  isWater
} from './nature.js';
import {
  schedule
} from './draw.js';
import {
  fmtDateZ
} from '../../frame/lib/time.js';

/** The sites kept at most (AeroDB's bound), the distance under which a water field of the base is the same site, a metre in feet. */
const MAX_SITES = 500,
  SAME_KM = 3,
  FT = 3.28084;

/** Reads the sites (at mount): S.hydro = { sites, exportDate, credit }; without the function, a file or on a refusal there is none (nothing drawn, nothing said:
 *  the water fields of the base stay). */
export async function hydroRead() {
  const me = S,
    A = me?.ctx.aerodb,
    [h, src] = await Promise.all([
      typeof A?.hydrosurfaces === 'function' ? A.hydrosurfaces().catch(() => null) : null,
      typeof A?.sources === 'function' ? A.sources().catch(() => null) : null
    ]);
  if (S !== me) return;
  const credit = (Array.isArray(src?.SOURCES) ? src.SOURCES : []).find(s => s?.id === 'basulm')?.credit;
  S.hydro = {
    sites: h?.ok && Array.isArray(h.sites) ? h.sites.slice(0, MAX_SITES) : [],
    exportDate: h?.ok ? h.exportDate || null : null,
    credit: Array.isArray(credit) ? credit : null
  };
  S.hydroAds = null;
  if (S.hydro.sites.length) schedule();
}

const km = (a, b) => {
  const r = Math.PI / 180,
    x = (b.lon - a.lon) * r * Math.cos((a.lat + b.lat) * r / 2),
    y = (b.lat - a.lat) * r;
  return 6371 * Math.hypot(x, y);
};
/** A site as an aerodrome of the drawing: on water, without code (its id is never a code: MapsRender.adCode gives ''), public only when BASULM says it open to
 *  public air traffic (HCOF), its elevation in feet; `basulm` carries what its sheet says. */
const adOf = s => ({
  id: `basulm:${s.code || s.name}`,
  icao: '',
  name: s.name,
  type: 'AD',
  lat: s.lat,
  lon: s.lon,
  elev: Number.isFinite(s.ele) ? Math.round(s.ele * FT) : null,
  hardLen: 0,
  water: true,
  public: s.status === 'HCOF',
  basulm: {
    code: s.code,
    status: s.status
  }
});
/** The data of the drawing with the sites of BASULM that the base does not already hold (same code, or a water field within SAME_KM); kept while the data and the
 *  sites are the same objects. */
export function withHydro(data) {
  const sites = S?.hydro?.sites;
  if (!sites?.length) return data;
  const ads = data?.aerodromes || [],
    memo = S.hydroAds;
  if (memo?.ads === ads && memo.sites === sites) return memo.out;
  const codes = new Set(ads.flatMap(a => [a.icao, a.id]).map(v => String(v || '').toUpperCase()).filter(Boolean)),
    water = ads.filter(a => isWater(a) && Number.isFinite(+a.lat) && Number.isFinite(+a.lon)).map(a => ({
      lat: +a.lat,
      lon: +a.lon
    })),
    add = sites.filter(s => !(s.code && codes.has(s.code)) && !water.some(w => km(w, s) < SAME_KM)).map(adOf),
    out = add.length ? {
      ...data,
      aerodromes: [...ads, ...add]
    } : data;
  S.hydroAds = {
    ads,
    sites,
    out
  };
  return out;
}
/** The lines of the sheet of a site of BASULM (the ergonomist, 8 Dec 2026): « code · statut » in our words, the position and the elevation, « Export BASULM du
 *  {date}. » (the date of the export, never of a commit; none without it), the reminder, the © mention of the catalogue. */
export function hydroLines(b) {
  const k = b?.basulm;
  if (!k) return '';
  const st = TX.hydroStatus[k.status],
    head = [k.code, st ? tt(st) : ''].filter(Boolean).join(' · '),
    pos = [b.pos, Number.isFinite(b.elev) ? altTxt(b.elev) : ''].filter(Boolean).join(' · '),
    d = S.hydro?.exportDate,
    date = d ? fmtDateZ(`${d}T00:00:00Z`, S.ctx?.lang?.() || 'fr').split(' ')[0] : '',
    credit = S.hydro?.credit;
  return `<div class="mp-ad-bare" data-ad-bare data-basulm>${head ? `<b>${esc(head)}</b>` : ''}</div><div data-hydro-pos>${esc(pos)}</div>` +
    `${date ? `<div class="f-muted" data-hydro-date>${esc(tt(TX.hydroExport, { date }))}</div>` : ''}<div class="mp-vfr-warn" data-hydro-warn>${esc(tt(TX.hydroWarn))}</div>` +
    `${credit ? `<div class="f-muted" data-hydro-credit>${esc(tt(credit))}</div>` : ''}`;
}
