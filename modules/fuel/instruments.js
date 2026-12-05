// V3 fuel — la ligne d'instruments d'un vol démarré (SOG-0048 ; la maquette v2 et le oui de l'ergonome, 5 déc. 2026). Carburant la pose
// en tête de sa barre collante du résultat, HORS de la zone annoncée de la barre (aria-live) : un relevé toutes les 5 s n'est jamais lu à
// voix haute ; la perte de position l'est, par la note du cadre (#fNotes), une fois. Ce fichier ne lit ni n'écrit rien : il rend la
// ligne, son style et ses textes (module.js est à son plafond de lignes, I65).
//
// API :
//   lineHtml(fix, h) → le HTML de la ligne ; '' sans vol démarré ou sans relevé. fix : ctx.live.last du cadre (une entrée non fiable :
//     chaque valeur est lue dans ses bornes, sinon absente) ; h = { tt, started, sourceName, speedTxt, flTxt, now } : tt(rangée, valeurs)
//     la traduction du module, started vrai pour un vol démarré, sourceName le nom de la source (ctx.live.sourceName), speedTxt et
//     flTxt les écritures de vitesse et de niveau du module, now l'heure (Date.now() par défaut).
//   CSS : le style de la ligne (préfixé par le module) ; le module le pose dans son <style>.
//   TX : les textes, quatre langues.

// le nom court dans la case, le nom entier dans son title et son aria-label (lu par le lecteur d'écran)
export const TX = {
  gs: ['Vitesse sol', 'GS', 'GS', 'GS'],
  ias: ['Badin', 'IAS', 'IAS', 'IAS'],
  // de, es : la forme courte de l'ergonome (5 déc.), à toute largeur ; le mot entier dans trkFull
  trk: ['Route vraie', 'True track', 'Rw. Kurs', 'Rumbo v.'],
  alt: ['Altitude', 'Altitude', 'Höhe', 'Altitud'],
  gsFull: ['Vitesse sol', 'Ground speed', 'Geschwindigkeit über Grund', 'Velocidad respecto al suelo'],
  iasFull: ['Badin', 'Indicated airspeed', 'Angezeigte Fluggeschwindigkeit', 'Velocidad indicada'],
  trkFull: ['Route vraie', 'True track', 'Rechtweisender Kurs', 'Rumbo verdadero'],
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
 *  seul ; route vraie : ni Little Navmap (son trackDeg est un cap magnétique, Q-0223) ni sous GS_MIN. */
export function lineHtml(fix, {
  tt,
  started,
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
    trk = lost || src === 'lnm' || gs == null || gs < GS_MIN ? null : inRange(fix.trackDeg, 0, 360),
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
