// V3 fuel — la tendance (TEMPO, BECMG) et la RVR d'un METAR dans le brief du vol (l'ergonome, 29 déc. 2026). Code pur : ni page, ni stockage, ni réseau,
// ni décodage — les deux champs viennent de trendOf / rvrOf de frame/lib/metar.js (brief_ctl.js les pose sur chaque terrain : s.trend, s.rvr).
// TROIS ÉTATS : champ ABSENT (undefined) = non lu, dit par le bandeau « Non lus pour ce vol » ; [] = lu, rien à dire ; NOSIG = aucune ligne (le METAR
// brut, montré juste au-dessus, le dit déjà : une ligne qui n'apprend rien ne s'affiche pas).
//
//   rvrLines(s, h, TX) → ['RVR piste 27 : 800 m, en hausse', …] : une par piste mesurée (capteur absent : rien), l'unité de l'éditeur, jamais convertie.
//   trendLines(s, h, W) → ['Tendance : par moments de 15:00 à 16:00 Z — 270° / 15 kt, visibilité 3,0 km, RA, plafond 800 ft', …] : une par groupe, dans
//     l'ordre du message ; un groupe lu en partie finit par « · non lu : <reste brut> ». W : { TX, ceilWords, visWords } (les mots du brief).
//   trendBad(s) → le premier groupe qui donne IFR ou LIFR à l'heure où l'aéronef est sur le terrain (s.when), { type, cat, ceil, vis } ; null sinon.
//   unreadNames(stations) → [] | ['trend'] | ['rvr'] | ['trendRvr'] : un seul nom, quel que soit le nombre de terrains.
import {
  visibility,
  ceiling,
  category
} from './weather.js';

/** Durée de validité d'une tendance après l'observation (secondes) : deux heures. */
export const TREND_VALID_S = 7200;
const isNum = v => v != null && v !== '' && Number.isFinite(+v);
const BAD = c => c === 'IFR' || c === 'LIFR';
/** « 15:00 » d'une heure en secondes (l'aide du brief rend « 15:00Z » : le « Z » est dans la phrase). */
const hm = (h, t) => String(h.hhmmZ(t)).replace(/\s*Z$/, '');
const num = (h, n) => Math.round(+n).toLocaleString(h.lang);

export function rvrLines(s, h, TX) {
  return (Array.isArray(s?.rvr) ? s.rvr : []).filter(r => isNum(r?.min) && isNum(r?.max)).map(r => {
    const u = r.unit === 'ft' ? 'ft' : 'm',
      lo = r.less ? h.tt(TX.trLess, {
        v: num(h, r.min)
      }) : num(h, r.min),
      hi = r.more ? h.tt(TX.trMore, {
        v: num(h, r.max)
      }) : num(h, r.max),
      v = +r.min === +r.max ? `${r.more && !r.less ? hi : lo} ${u}` : `${h.tt(TX.trRange, {
        a: lo,
        b: hi
      })} ${u}`,
      t = {
        U: TX.trUp,
        D: TX.trDown,
        N: TX.trSame
      } [r.trend];
    return h.tt(TX.trRvr, {
      r: String(r.rwy || ''),
      v
    }) + (t ? `, ${h.tt(t)}` : '');
  });
}

/** Les heures d'un groupe en mots : « de 15:00 à 16:00 Z », « à partir de 15:00 Z », « jusqu’à 16:00 Z », « à 15:30 Z » ; '' sans heures écrites. */
function hoursTxt(g, h, TX) {
  if (isNum(g.from) && isNum(g.to)) return h.tt(TX.trFromTo, {
    a: hm(h, g.from),
    b: hm(h, g.to)
  });
  if (isNum(g.from)) return h.tt(TX.trFrom, {
    a: hm(h, g.from)
  });
  if (isNum(g.to)) return h.tt(TX.trUntil, {
    b: hm(h, g.to)
  });
  return isNum(g.at) ? h.tt(TX.trAt, {
    a: hm(h, g.at)
  }) : '';
}

/** Ce que le groupe dit, dans l'ordre du message : vent (« 270° / 15 kt », rafales « 270° / 15G25 kt » : le format du vent moyen du brief), visibilité, temps
 *  présent, nuages. Les CODES restent des codes (l'ergonome, 29/12) : RA, BR, mais aussi CAVOK, NSW, NSC et une couche sans plafond (« FEW040 ») ; seuls
 *  une visibilité et un plafond chiffrés reçoivent un mot. CAVOK se reconnaît à ce que le décodeur en rend : visibilité « 6+ », aucun nuage, aucun temps. */
function saidTxt(g, h, W) {
  const out = [],
    noCloud = Array.isArray(g.clouds) && !g.clouds.length && !isNum(g.vertVis),
    cavok = g.visib === '6+' && noCloud && g.wxString === '';
  if (isNum(g.wspd)) out.push(`${g.wdir === 'VRB' ? 'VRB' : isNum(g.wdir) ? `${String(Math.round(+g.wdir) % 360 || 360).padStart(3, '0')}°` : '—'} / ${Math.round(+g.wspd)}${isNum(g.wgst) ? `G${Math.round(+g.wgst)}` : ''} kt`);
  if (cavok) out.push('CAVOK');
  else {
    if (g.visib != null) out.push(h.tt(W.TX.trVis, {
      v: W.visWords(h, visibility(g.visib))
    }));
    if (g.wxString) out.push(String(g.wxString));
    else if (g.wxString === '') out.push('NSW');
    const ceil = Array.isArray(g.clouds) || isNum(g.vertVis) ? ceiling(g.clouds || [], g.vertVis ?? null) : undefined;
    if (isNum(ceil)) out.push(h.tt(W.TX.trCeil, {
      c: W.ceilWords(h, ceil)
    }));
    else if (noCloud) out.push('NSC');
    else if (Array.isArray(g.clouds)) out.push(g.clouds.map(c => `${c?.cover || ''}${isNum(c?.base) ? String(Math.round(+c.base / 100)).padStart(3, '0') : ''}${c?.type || ''}`).filter(Boolean).join(' '));
  }
  return out.filter(Boolean).join(', ');
}

export function trendLines(s, h, W) {
  const TX = W.TX;
  return (Array.isArray(s?.trend) ? s.trend : []).filter(g => g && (g.type === 'TEMPO' || g.type === 'BECMG')).map(g => {
    const head = [h.tt(g.type === 'TEMPO' ? TX.modeTempo : TX.trBecmg).trim(), hoursTxt(g, h, TX)].filter(Boolean).join(' '),
      said = saidTxt(g, h, W),
      rest = g.partial && g.rest ? h.tt(TX.trRest, {
        raw: String(g.rest)
      }) : '';
    return h.tt(TX.trTrend, {
      t: [
        [head, said].filter(Boolean).join(' — '), rest
      ].filter(Boolean).join(' · ')
    });
  });
}

/** La fenêtre d'un groupe (secondes) : ses heures écrites ; sans elles, de l'observation à deux heures après. Un BECMG vaut au-delà de sa fin écrite
 *  (les conditions sont alors établies), jusqu'à la fin de validité de la tendance. */
export function windowOf(g, obs) {
  const end = obs + TREND_VALID_S,
    a = isNum(g.from) ? +g.from : isNum(g.at) ? +g.at : obs;
  return g.type === 'BECMG' ? [a, Math.max(end, isNum(g.to) ? +g.to : 0)] : [a, isNum(g.to) ? +g.to : end];
}

export function trendBad(s) {
  const m = s?.metar,
    obs = +m?.obsTime;
  if (!Array.isArray(s?.trend) || !(obs > 0)) return null;
  for (const g of s.trend) {
    if (!g || (g.type !== 'TEMPO' && g.type !== 'BECMG')) continue;
    const saysVis = g.visib != null,
      saysCeil = Array.isArray(g.clouds) || isNum(g.vertVis);
    if (!saysVis && !saysCeil) continue; // un groupe de vent seul ne change pas la catégorie
    // ce que le groupe ne dit pas reste celui du METAR
    const vis = visibility(saysVis ? g.visib : m.visib),
      ceil = saysCeil ? ceiling(g.clouds || [], g.vertVis ?? null) : ceiling(m.clouds, m.vertVis),
      cat = category(ceil, vis),
      [a, b] = windowOf(g, obs);
    if (BAD(cat) && (s.when == null || (+s.when >= a && +s.when <= b))) return {
      type: g.type,
      cat,
      ceil,
      vis
    };
  }
  return null;
}

export function unreadNames(stations) {
  const withMetar = (stations || []).filter(s => s?.metar),
    t = withMetar.some(s => s.trend === undefined),
    r = withMetar.some(s => s.rvr === undefined);
  return t && r ? ['trendRvr'] : t ? ['trend'] : r ? ['rvr'] : [];
}
