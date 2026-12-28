// V3 fuel — le plan de navigation du vol (SOG-0928) : une ligne par tronçon du chemin volé, coupée au TOC et au TOD, avec le cap à tenir, la
// Vi à surveiller et le temps du tronçon. Calcul pur (ni page, ni stockage, ni réseau) : Carburant l'écrit dans le vol (quote.nav), la Carte le
// lit et ne calcule rien. Tout vient des calculs uniques qui existent déjà :
//   - le temps : l'horaire prévu du devis (progress.js plan : montée, croisière tronçon par tronçon avec son vent, attentes, descente), celui
//     de quote.legs et du suivi ; les minutes sont arrondies sur le cumul, si bien que les temps des lignes s'additionnent exactement ;
//   - le TOC et le TOD : les marques du chemin vertical (frame/lib/vertical_path.js verticalPlan, profile.marks), l'altitude de croisière : son
//     chemin (verticalAt) ;
//   - le triangle des vitesses : windTriangle de model.js (la correction de dérive), le vent du tronçon : celui du devis (legWindsOf) ;
//   - la vitesse vraie de croisière : celle du plan de vol (fpl.js planTasKt, la case 15) ; la Vi de croisière : iasFromTas du cadre, au
//     niveau, dans l'atmosphère du vol (l'écart ISA des températures prévues aux deux bouts du tronçon, 0 sans elles) ; la Vi de montée et de
//     descente : celle de la fiche, sinon de la fiche EUROCONTROL (q.climb.iasKt, q.descent.iasKt) ; sans elle, null et la raison (iasWhy) ;
//   - la déclinaison : course(a, b) de l'appelant (frame/lib/mag_course.js magVarCache, la case de 1° du milieu du tronçon) ; null : le cap
//     magnétique est null, jamais estimé.
//
// API :
//   navRows({ points, P, marks, path, q, planTasKt, legWinds, wind, triangle, course }) → { rows, windKnown, magKnown, tasKt } ou null
//     points : le chemin volé ({ id, lat, lon, wind? }), P : l'horaire de progress.js plan sur ces points, marks : profile.marks, path :
//     profile.path, q : le devis, planTasKt : la vitesse vraie du plan de vol, legWinds : le vent de chaque tronçon ({ dirDeg, kt } ou null),
//     wind : le vent du vol en repli ({ dirDeg, speedKt }), triangle : FuelModel.windTriangle, course(a, b) → { magVar }.
//     ligne : { to, kind ('point' | 'toc' | 'tod'), nm (depuis le départ), legNm, phase ('climb' | 'cruise' | 'descent'), ft (le niveau de
//     croisière, l'altitude d'un TOC ou d'un TOD), trueDeg, magDeg, magVar, wind ({ dirDeg, kt } ou null), tasKt, iasKt, iasWhy (null, ou
//     'default' | 'sheetTas' | 'model' : la vitesse qui a fait le temps quand la Vi manque), wcaDeg, headingMagDeg, headingTrueDeg, gsKt,
//     min (minutes entières), cum (minutes entières depuis le lâcher des freins), fuel (le carburant brûlé sur le tronçon), remaining (le
//     carburant à bord au point : bloc − roulage − brûlé depuis le départ) } — les deux dans l'unité du devis, arrondis au dixième sur le
//     cumul (comme les minutes : la somme des fuel de toutes les lignes est exactement l'étape du devis, à l'arrondi du dixième).
//   navLegs({ points, distanceNm, legWinds, wind, course, missing }) → { rows, windKnown, magKnown, tasKt: null, missing } ou null : le plan SANS
//     horaire (l'ergonome, 14/12 : la vitesse vraie manque, aucun temps n'est inventé) — une ligne par point, la distance et la route
//     (vraie, magnétique), le vent ; cap, vitesses, temps, fuel et remaining à null (« — » à l'écran) ; missing : ce qui manque à la fiche (sheet_gaps.js
//     carry : champs, libellés, fiche), dit une fois en tête du plan par la Carte.
//   timeless(nav, S) → le résumé du devis écrit dans le vol quand la vitesse vraie manque : { block, trip, minutes, legs: null, nav, … } — aucun
//     carburant ni temps (null), le plan sans horaire ; null sans plan. S : l'état de Carburant (S.C.sheet, S.C.nm, S.flight.level, S.settings).
import {
  rhumbCourse,
  rhumbNm
} from '../../frame/lib/geo.js';
import {
  iasFromTas,
  isaDeviation,
  verticalAt
} from '../../frame/lib/vertical_path.js';

const placed = p => Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon),
  finite = v => v !== null && v !== undefined && v !== '' && Number.isFinite(+v),
  turn = d => (d % 360 + 360) % 360,
  r1 = x => Math.round(x * 10) / 10;

/** Le temps (min depuis le lâcher des freins) où l'horaire atteint la distance d : le premier instant, comme progress.js etas. */
function timeAt(P, d) {
  const s = P.segs.find(x => x.phase !== 'taxi' && d <= x.d1 + 1e-6) || P.segs.at(-1),
    f = s.d1 > s.d0 ? Math.max(0, Math.min(1, (d - s.d0) / (s.d1 - s.d0))) : 1;
  return s.t0 + f * (s.t1 - s.t0) - (P.segs[0]?.phase === 'taxi' ? P.segs[0].t1 : 0);
}

/** Le carburant brûlé (unité du devis) à la distance d depuis le lâcher des freins, roulage exclu : le même premier instant que timeAt, la
 *  montée, la croisière et la descente chacune à son propre débit (f0 → f1 du segment, comme le temps t0 → t1 : le carburant de la montée
 *  se répartit donc sur ses lignes au prorata de leurs minutes). */
function fuelAt(P, d) {
  const s = P.segs.find(x => x.phase !== 'taxi' && d <= x.d1 + 1e-6) || P.segs.at(-1),
    f = s.d1 > s.d0 ? Math.max(0, Math.min(1, (d - s.d0) / (s.d1 - s.d0))) : 1;
  return s.f0 + f * (s.f1 - s.f0) - (P.segs[0]?.phase === 'taxi' ? P.segs[0].f1 : 0);
}

/** La phase de l'horaire à la distance d (le segment qui la contient, hors roulage et attente). */
function phaseAt(P, d) {
  const s = P.segs.find(x => x.phase !== 'taxi' && x.phase !== 'hold' && d <= x.d1 + 1e-6) || P.segs.at(-1);
  return s.phase === 'cruise' || s.phase === 'climb' || s.phase === 'descent' ? s.phase : 'cruise';
}

/** L'écart ISA moyen (°C) des températures prévues de deux points (wind.tempC au niveau wind.levelFt) ; 0 sans elles. */
function deltaIsa(a, b) {
  const d = [a, b].map(p => isaDeviation(p?.wind?.levelFt, p?.wind?.tempC)).filter(v => v != null);
  return d.length ? d.reduce((s, v) => s + v, 0) / d.length : 0;
}

/** Le plan de navigation (voir l'en-tête). */
export function navRows({
  points,
  P,
  marks,
  path,
  q,
  planTasKt,
  legWinds,
  wind,
  triangle,
  course
}) {
  const pts = (points || []).filter(placed);
  if (!P || !q || pts.length < 2 || !Array.isArray(P.cum) || P.cum.length !== pts.length || typeof triangle !== 'function') return null;
  const D = P.D,
    near = nm => P.cum.some(c => Math.abs(c - nm) < .05),
    cuts = P.cum.slice(1).map((nm, k) => ({
      nm,
      to: String(pts[k + 1].id || ''),
      kind: 'point'
    }));
  for (const m of Array.isArray(marks) ? marks : [])
    if ((m?.kind === 'toc' || m?.kind === 'tod') && finite(m.nm) && +m.nm > .05 && +m.nm < D - .05 && !near(+m.nm)) cuts.push({
      nm: +m.nm,
      to: m.kind.toUpperCase(),
      kind: m.kind,
      ft: finite(m.ft) ? Math.round(+m.ft) : null
    });
  cuts.sort((x, y) => x.nm - y.nm);
  const fallback = finite(wind?.dirDeg) && finite(wind?.speedKt) ? {
      dirDeg: +wind.dirDeg,
      kt: +wind.speedKt
    } : null,
    rows = [],
    // le carburant à bord au départ du vol (après le roulage) : le bloc du devis (avec le dégagement et le supplément) moins le roulage ;
    // vent inconnu, le bloc nominal (le devis dit sa fourchette à part)
    onBoard = Number.isFinite(+q.block) ? +q.block - (+q.taxi || 0) : null;
  let prev = 0,
    prevCum = 0,
    prevFuel = 0;
  for (const c of cuts) {
    const mid = (prev + c.nm) / 2,
      i = Math.max(0, P.cum.findIndex((x, k) => k > 0 && mid <= x + 1e-9) - 1),
      a = pts[i],
      b = pts[i + 1],
      phase = phaseAt(P, mid),
      trueDeg = rhumbCourse(a, b),
      w = legWinds?.[i] && finite(legWinds[i].dirDeg) && finite(legWinds[i].kt) ? {
        dirDeg: +legWinds[i].dirDeg,
        kt: +legWinds[i].kt
      } : fallback,
      cruiseFt = verticalAt(path, mid),
      tas = phase === 'climb' ? +q.climb?.tasKt : phase === 'descent' ? +q.descent?.tasKt : +planTasKt,
      ias = phase === 'climb' ? q.climb?.iasKt : phase === 'descent' ? q.descent?.iasKt : tas > 0 && finite(cruiseFt) ? iasFromTas(tas,
        cruiseFt, deltaIsa(a, b)) : null,
      tri = tas > 0 ? triangle(tas, trueDeg, w ? w.dirDeg : null, w ? w.kt : null) : null,
      mv = typeof course === 'function' ? course(a, b)?.magVar ?? null : null,
      wca = tri ? tri.wcaDeg : 0,
      exact = timeAt(P, c.nm) - timeAt(P, prev),
      cum = Math.round(timeAt(P, c.nm)),
      burnt = r1(fuelAt(P, c.nm));
    rows.push({
      to: c.to,
      kind: c.kind,
      nm: r1(c.nm),
      legNm: r1(c.nm - prev),
      phase,
      ft: c.kind === 'point' ? phase === 'cruise' && finite(cruiseFt) ? Math.round(cruiseFt) : null : c.ft,
      trueDeg: r1(turn(trueDeg)),
      magDeg: mv == null ? null : r1(turn(trueDeg - mv)),
      magVar: mv,
      wind: w ? {
        dirDeg: Math.round(w.dirDeg),
        kt: Math.round(w.kt)
      } : null,
      tasKt: tas > 0 ? Math.round(tas) : null,
      iasKt: finite(ias) && +ias > 0 ? Math.round(+ias) : null,
      iasWhy: finite(ias) && +ias > 0 ? null : phase === 'climb' ? q.climb?.tasFrom || 'default' : phase === 'descent' ? q.descent
        ?.tasFrom ||
        'default' : null,
      wcaDeg: r1(wca),
      headingTrueDeg: r1(turn(trueDeg + wca)),
      headingMagDeg: mv == null ? null : r1(turn(trueDeg + wca - mv)),
      gsKt: exact > 0 ? Math.round((c.nm - prev) / exact * 60) : null,
      min: cum - prevCum,
      cum,
      fuel: r1(burnt - prevFuel),
      // du carburant EXACT brûlé jusqu'au point, arrondi une seule fois : retranché du cumul déjà arrondi, il s'écartait jusqu'à 0,1 (F475)
      remaining: onBoard == null ? null : r1(onBoard - fuelAt(P, c.nm))
    });
    prev = c.nm;
    prevCum = cum;
    prevFuel = burnt;
  }
  return {
    rows,
    windKnown: rows.some(r => r.wind),
    magKnown: rows.some(r => r.magVar != null),
    tasKt: +planTasKt > 0 ? Math.round(+planTasKt) : null
  };
}

/** Le plan sans horaire (voir l'en-tête) : les distances au compas, mises à l'échelle de distanceNm comme l'horaire de progress.js. */
export function navLegs({
  points,
  distanceNm,
  legWinds,
  wind,
  course,
  missing
}) {
  const pts = (points || []).filter(placed);
  if (pts.length < 2) return null;
  const raw = [0];
  for (let i = 1; i < pts.length; i++) raw.push(raw[i - 1] + rhumbNm(pts[i - 1], pts[i]));
  const k = +distanceNm > 0 && raw.at(-1) > 0 ? +distanceNm / raw.at(-1) : 1,
    fallback = finite(wind?.dirDeg) && finite(wind?.speedKt) ? {
      dirDeg: +wind.dirDeg,
      kt: +wind.speedKt
    } : null,
    rows = pts.slice(1).map((b, j) => {
      const a = pts[j],
        trueDeg = rhumbCourse(a, b),
        mv = typeof course === 'function' ? course(a, b)?.magVar ?? null : null,
        w = legWinds?.[j] && finite(legWinds[j].dirDeg) && finite(legWinds[j].kt) ? {
          dirDeg: Math.round(+legWinds[j].dirDeg),
          kt: Math.round(+legWinds[j].kt)
        } : fallback && {
          dirDeg: Math.round(fallback.dirDeg),
          kt: Math.round(fallback.kt)
        };
      return {
        to: String(b.id || ''),
        kind: 'point',
        nm: r1(raw[j + 1] * k),
        legNm: r1((raw[j + 1] - raw[j]) * k),
        phase: null,
        ft: null,
        trueDeg: r1(turn(trueDeg)),
        magDeg: mv == null ? null : r1(turn(trueDeg - mv)),
        magVar: mv,
        wind: w || null,
        tasKt: null,
        iasKt: null,
        iasWhy: null,
        wcaDeg: null,
        headingTrueDeg: null,
        headingMagDeg: null,
        gsKt: null,
        min: null,
        cum: null,
        fuel: null,
        remaining: null
      };
    });
  return {
    rows,
    windKnown: rows.some(r => r.wind),
    magKnown: rows.some(r => r.magVar != null),
    tasKt: null,
    missing: missing && typeof missing === 'object' ? missing : null
  };
}

/** Le résumé du devis sans vitesse vraie (voir l'en-tête). */
export function timeless(nav, S) {
  if (!nav?.rows?.length) return null;
  return {
    block: null,
    trip: null,
    unit: S?.C?.sheet?.unit || 'kg',
    minutes: null,
    levelFt: +S?.flight?.level?.ft || null,
    approx: false,
    taxiMin: +S?.settings?.taxiMin || 0,
    distanceNm: Math.round((+S?.C?.nm || 0) * 10) / 10,
    legs: null,
    nav
  };
}
