// V3 fuel — la ligne d'instruments d'un vol démarré (SOG-0048 ; la maquette v2 et le oui de l'ergonome, 5 déc. 2026). Carburant la pose
// en tête de sa barre collante du résultat, HORS de la zone annoncée de la barre (aria-live) : un relevé toutes les 5 s n'est jamais lu à
// voix haute ; la perte de position l'est, par la note du cadre (#fNotes), une fois. Ce fichier ne lit ni n'écrit rien : il rend la
// ligne, son style et ses textes (module.js est à son plafond de lignes, I65).
//
// API :
//   lineHtml(fix, h) → le HTML de la ligne ; '' sans vol démarré ou sans relevé. fix : ctx.live.last du cadre (une entrée non fiable :
//     chaque valeur est lue dans ses bornes, sinon absente) ; h = { tt, started, pair, sourceName, speedTxt, flTxt, now } : tt(rangée,
//     valeurs) la traduction du module, started vrai pour un vol démarré, pair le couple de remember, sourceName le nom de la source (ctx.live.sourceName), speedTxt et
//     flTxt les écritures de vitesse et de niveau du module, now l'heure (Date.now() par défaut).
//   CSS : le style de la ligne (préfixé par le module) ; le module le pose dans son <style>.
//   TX : les textes, quatre langues.
//   remember(memo, fix) → { prev, last } : les deux dernières positions distinctes de la source (le module garde ce couple d'un relevé
//     à l'autre et le donne à lineHtml dans h.pair) ; derivedTrack(pair, fix) → la route suivie déduite, ou null.

import {
  gcNm,
  rhumbCourse
} from '../../frame/lib/geo.js'; // la distance et la route vraie entre deux positions, celles du cadre

// le nom court dans la case, le nom entier dans son title et son aria-label (lu par le lecteur d'écran)
export const TX = {
  gs: ['Vitesse sol', 'GS', 'GS', 'GS'],
  ias: ['Badin', 'IAS', 'IAS', 'IAS'],
  // la route SUIVIE, à comparer à la route vraie du plan (sa réponse du 5 déc.) ; de, es : la forme courte, le mot entier dans trkFull
  trk: ['Route suivie', 'True track', 'KüG', 'Derrota'],
  alt: ['Altitude', 'Altitude', 'Höhe', 'Altitud'],
  gsFull: ['Vitesse sol', 'Ground speed', 'Geschwindigkeit über Grund', 'Velocidad respecto al suelo'],
  iasFull: ['Badin', 'Indicated airspeed', 'Angezeigte Fluggeschwindigkeit', 'Velocidad indicada'],
  trkFull: ['Route suivie (vraie)', 'True track', 'Kurs über Grund (rechtweisend)', 'Derrota verdadera'],
  altFull: ['Altitude', 'Altitude', 'Höhe', 'Altitud'],
  src: ['Position : {s}', 'Position: {s}', 'Position: {s}', 'Posición: {s}'],
  ageS: ['{p} · il y a {n} s', '{p} · {n} s ago', '{p} · vor {n} s', '{p} · hace {n} s'],
  ageM: ['{p} · il y a {n} min', '{p} · {n} min ago', '{p} · vor {n} Min.', '{p} · hace {n} min'],
  lost: ['Position perdue depuis {n} min.', 'Position lost for {n} min.', 'Position seit {n} Min. verloren.',
    'Posición perdida desde hace {n} min.'
  ]
};

// le seuil de la position perdue est celui du cadre (LIVE_LOST, frame/app.js : 2 min, non exporté) ; sous 5 kt de vitesse sol la route
// vraie n'a pas de sens (l'ergonome, 5 déc.) ; le Badin borné à l'affichage (le lanceur n'a pas de plafond)
export const LOST_MS = 120e3,
  GS_MIN = 5,
  IAS_MAX = 600;

// SOG-0048 : Little Navmap (un cap magnétique), IVAO et VATSIM (le cap de l'avion) ne donnent pas la route suivie : elle se déduit de
// leurs deux dernières positions distinctes, « — » quand elles sont trop proches (du bruit de position) ou trop espacées dans le temps :
// 90 s, le relais (5 déc.) — une relève directe du réseau (toutes les 60 s sans lanceur) passe, une relève manquée non
export const DERIVED = ['lnm', 'ivao', 'vatsim'],
  TRK_MIN_NM = 0.2,
  TRK_MAX_MS = 90e3;

/** Les deux dernières positions DISTINCTES d'une même source, { prev, last } : une relève qui redonne la même position (le flux du
 *  réseau n'a pas changé) ne la remplace pas, une autre source repart de zéro. memo : le précédent rendu (ou rien) ; fix : le relevé. */
export function remember(memo, fix) {
  const ok = f => Number.isFinite(Date.parse(f?.at)) && inRange(f?.lat, -90, 90) != null && inRange(f?.lon, -180, 180) != null;
  if (!ok(fix)) return memo || null;
  const last = memo?.last;
  if (!last || last.source !== fix.source) return {
    prev: null,
    last: fix
  };
  if (last.lat === fix.lat && last.lon === fix.lon) return memo;
  return {
    prev: last,
    last: fix
  };
}

/** La route suivie déduite (degrés vrais) du couple { prev, last } pour le relevé fix, ou null : même source et même position que
 *  fix, au plus TRK_MAX_MS entre les deux, au moins TRK_MIN_NM de l'un à l'autre. */
export function derivedTrack(pair, fix) {
  const a = pair?.prev,
    b = pair?.last;
  if (!a || !b || b.source !== fix?.source || a.source !== b.source || b.lat !== fix.lat || b.lon !== fix.lon) return null;
  const dt = Date.parse(b.at) - Date.parse(a.at);
  if (!(dt > 0 && dt <= TRK_MAX_MS) || !(gcNm(a, b) >= TRK_MIN_NM)) return null;
  return rhumbCourse(a, b);
}

/** Quatre cases égales, le nom au-dessus, la valeur en grand ; « — » en gris. Téléphone couché (html.f-land) : une rangée, le nom et sa
 *  valeur à la suite, la source au bout si elle tient. */
export const CSS = `[data-module="fuel"] .fu-inst .fu-cells{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px}
[data-module="fuel"] .fu-inst .fu-cells>div{border:1px solid var(--sog-border);border-radius:var(--sog-radius-s);padding:3px 2px 4px;text-align:center;min-width:0}
[data-module="fuel"] .fu-inst .fu-cells span{display:block;font-size:var(--sog-size-xs);color:var(--sog-muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
[data-module="fuel"] .fu-inst .fu-cells b{display:block;font-size:var(--sog-h3);line-height:1.2;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
[data-module="fuel"] .fu-inst .fu-off b{color:var(--sog-muted);font-weight:400}
[data-module="fuel"] .fu-inst .fu-src{margin:2px 0 4px;font-size:var(--sog-size-xs);color:var(--sog-muted)}
[data-module="fuel"] .fu-inst .fu-src.fu-lost{color:var(--sog-warn);font-weight:600}
html.f-land [data-module="fuel"] .fu-inst:not([hidden]){display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 14px;margin-bottom:2px}
html.f-land [data-module="fuel"] .fu-inst .fu-cells{display:flex;gap:14px}
html.f-land [data-module="fuel"] .fu-inst .fu-cells>div{display:flex;align-items:baseline;gap:5px;border:0;padding:0}
html.f-land [data-module="fuel"] .fu-inst .fu-cells b{font-size:var(--sog-size-s);font-weight:700}
html.f-land [data-module="fuel"] .fu-inst .fu-src{margin:0}`;

/** Échappe un texte pour le HTML (le nom de la source et les valeurs viennent d'un relevé, une entrée non fiable). */
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);

/** Une valeur numérique lue dans ses bornes, sinon null (absente). */
const inRange = (v, lo, hi) => typeof v === 'number' && Number.isFinite(v) && v >= lo && v <= hi ? v : null;

/** La ligne (voir l'en-tête) : quatre cases toujours dans cet ordre (vitesse sol, Badin, route vraie, altitude), « — » pour une valeur
 *  absente (la case garde sa place), la source et l'âge du relevé dessous (sous 10 s la source seule, puis en secondes, au-delà d'une
 *  minute en minutes). Sans relevé depuis LOST_MS : les quatre cases à « — » et « Position perdue depuis {n} min. ». Badin : X-Plane
 *  seul ; route suivie (vraie) : celle de la source pour X-Plane (hpath) et le GPS, déduite des deux dernières positions (h.pair,
 *  derivedTrack) pour Little Navmap, IVAO et VATSIM dont le trackDeg est un cap (Q-0223) ; jamais sous GS_MIN. */
export function lineHtml(fix, {
  tt,
  started,
  pair = null,
  sourceName,
  speedTxt,
  flTxt,
  now = Date.now()
}) {
  const at = Date.parse(fix?.at);
  if (!started || !Number.isFinite(at)) return '';
  const age = Math.max(0, now - at),
    lost = age > LOST_MS,
    src = fix.source,
    gs = lost ? null : inRange(fix.gsKt, 0, 2000),
    ias = lost || src !== 'xplane' ? null : inRange(fix.iasKt, 0, IAS_MAX),
    trk = lost || gs == null || gs < GS_MIN ? null : DERIVED.includes(src) ? derivedTrack(pair, fix) : inRange(fix.trackDeg, 0, 360),
    alt = lost ? null : inRange(fix.altFt, -2000, 99999),
    cell = (k, v) => `<div role="group"${v == null ? ' class="fu-off"' : ''} title="${esc(tt(TX[k + 'Full']))}" aria-label="${esc(tt(TX[k + 'Full']))}"><span aria-hidden="true">${esc(tt(TX[k]))}</span><b>${esc(v ?? '—')}</b></div>`,
    name = tt(TX.src, {
      s: sourceName || src || ''
    }),
    line = lost ? tt(TX.lost, {
      n: Math.max(2, Math.round(age / 6e4))
    }) : age < 10e3 ? name : age < 60e3 ? tt(TX.ageS, {
      p: name,
      n: Math.round(age / 1e3)
    }) : tt(TX.ageM, {
      p: name,
      n: Math.round(age / 6e4)
    });
  return `<div class="fu-cells">${cell('gs', gs == null ? null : speedTxt(gs))}${cell('ias', ias == null ? null : speedTxt(ias))}${cell('trk', trk == null ? null : `${String(Math.round(trk) % 360 || 360).padStart(3, '0')}°`)}${cell('alt', alt == null ? null : flTxt(alt))}</div><p class="fu-src${lost ? ' fu-lost' : ''}" data-instsrc>${esc(line)}</p>`;
}
