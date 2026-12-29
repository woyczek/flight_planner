// V3 frame/lib (propriétaire : fuel ; carte et compte rendu peuvent s'en servir) — lecture des messages météo hors du
// lanceur, vers la forme JSON d'aviationweather.gov que lit modules/fuel/weather.js : METAR brut (metar.vatsim.net,
// texte, plusieurs terrains par appel) et METAR / TAF décodés d'avwx.rest. Code pur : ni page, ni stockage, ni réseau.
//
// API :
//   decodeMetar(raw, now) → { icaoId, obsTime (s), wdir (° | 'VRB'), wspd, wgst (kt), visib (SM, « 6+ » au-delà de 6),
//     clouds [{ cover, base (ft), type }], vertVis (ft), wxString, temp, dewp (°C), altim (hPa), fltCat, rawOb } ;
//     null si ce n'est pas un METAR. now (ms, défaut Date.now()) date le jour et l'heure du message.
//   decodeMetars(text, now) → [METAR décodés] : une ligne par message (réponse de metar.vatsim.net).
//   fromAvwxMetar(json) → même forme ; fromAvwxTaf(json) → { icaoId, validTimeFrom, validTimeTo, rawTAF,
//     fcsts [{ timeFrom, timeTo, fcstChange, probability, wdir, wspd, wgst, visib, clouds, vertVis, wxString }] }.
//   category(ceilFt, visSm, plus) → 'LIFR' | 'IFR' | 'MVFR' | 'VFR' | '' (règles de la FAA, comme weather.js).
//
// Tendance et RVR d'un METAR brut (29 déc. 2026, l'ergonome ; accords écrits de Features et de Pré-vol) : deux champs EN PLUS sur l'objet de decodeMetar, aucun champ ci-dessus ne change.
//   TROIS ÉTATS, jamais deux : champ ABSENT = non lu (jamais lu, ou forme refusée) ; [] = le message est lu et n'en porte pas ; [{ type: 'NOSIG' }] = l'éditeur dit « sans changement ».
//   trend [{ type: 'TEMPO' | 'BECMG', from, to, at (s, comme obsTime ; seulement ceux écrits FM / TL / AT), wdir, wspd, wgst, visib, clouds, vertVis, wxString (seulement ce que la tendance dit :
//       CAVOK = visib '6+', clouds [], wxString '' ; NSC / NCD / SKC / CLR = clouds [] ; NSW = wxString ''), partial: true et rest (le texte brut de ce qui n'a pas été lu) } | { type: 'NOSIG' }]
//   rvr [{ rwy ('24L'), min, max (m ou ft : unit ; égaux pour une valeur seule), less (M : moins que), more (P : plus que), trend ('U' | 'D' | 'N' | null), unit ('m' | 'ft') }] ;
//       capteur absent (R24L/////) : min et max null, jamais 0.
//   REFUSÉ (champ absent, jamais deviné) : indicateur PROB devant TEMPO / BECMG, FM / TL / AT d'une heure invalide ou sans heure de message pour la dater, TL avant FM, deux fois le même, NOSIG suivi
//       d'autres groupes ou après une tendance, une tendance vide, deux RMK, un message NIL ; RVR : piste hors 01-36, valeur non numérique, tendance autre que U / D / N, P devant la première valeur d'une
//       plage ou M devant la seconde. Un groupe de tendance que rien ne reconnaît : la tendance est GARDÉE jusque-là, marquée partial avec le reste brut (rien n'est lu au-delà).
//   trendOf(x), rvrOf(x) → le champ de l'objet s'il y est ; sinon lu de x.rawOb (un objet rangé tel quel d'aviationweather.gov, un ancien fichier du cache) ; sinon undefined (non lu). Tout lecteur
//       passe par eux : aucun ne décode lui-même ; rien n'est réécrit dans le cache.

const KT_PER_MPS = 1.943844,
  KT_PER_KMH = 0.539957,
  M_PER_SM = 1609.344,
  HPA_PER_INHG = 33.8639;
/** Groupes de temps présent (intensité, descripteur, phénomènes). */
const WX =
  /^(\+|-|VC)?(MI|PR|BC|DR|BL|SH|TS|FZ)?((DZ|RA|SN|SG|IC|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PY|PO|SQ|FC|SS|DS)+)$|^(\+|-|VC)?(TS|SH)$/;

/** Catégorie de vol : LIFR (plafond < 500 ft ou visibilité < 1 SM), IFR (< 1 000 ft ou < 3 SM), MVFR (≤ 3 000 ft ou
 *  ≤ 5 SM), sinon VFR ; '' sans aucune donnée. */
export function category(ceilFt, visSm, plus = false) {
  if (ceilFt == null && visSm == null) return '';
  if ((ceilFt != null && ceilFt < 500) || (visSm != null && visSm < 1)) return 'LIFR';
  if ((ceilFt != null && ceilFt < 1000) || (visSm != null && visSm < 3)) return 'IFR';
  if ((ceilFt != null && ceilFt <= 3000) || (visSm != null && visSm <= 5 && !plus)) return 'MVFR';
  return 'VFR';
}
/** Plafond (ft) : la plus basse couche BKN ou OVC, sinon la visibilité verticale ; null sans plafond. */
const ceilingOf = (clouds, vv) => {
  const c = clouds.filter(x => /^(BKN|OVC)$/.test(x.cover) && x.base != null).map(x => x.base);
  return c.length ? Math.min(...c) : vv ?? null;
};
/** Visibilité en SM pour la forme JSON : « 6+ » à 6 SM et plus (9999 m compris), sinon arrondie au centième. */
const visOut = sm => sm == null ? null : sm >= 6 ? '6+' : Math.round(sm * 100) / 100;
/** Heure du message (s) : jour et heure UTC du groupe JJHHMMZ, dans le mois de now ou le précédent s'il est à venir. */
function obsTime(dd, hh, mm, now) {
  const n = new Date(now);
  let t = Date.UTC(n.getUTCFullYear(), n.getUTCMonth(), dd, hh, mm);
  if (t > now + 36e5) t = Date.UTC(n.getUTCFullYear(), n.getUTCMonth() - 1, dd, hh, mm);
  return Math.round(t / 1000);
}
/** Vitesse en kt d'une unité de METAR. */
const toKt = (v, unit) => v == null ? null : Math.round(unit === 'MPS' ? v * KT_PER_MPS : unit === 'KMH' ? v * KT_PER_KMH : v);

/** Une partie d'un message (la principale ou une tendance) : ce que lisent les groupes de vent, de visibilité, de nuages et de temps présent. `seen` : ce que la partie dit. */
const newPart = () => ({
  wdir: null,
  wspd: null,
  wgst: null,
  visSm: null,
  cavok: false,
  clouds: [],
  vertVis: null,
  wx: [],
  seen: new Set()
});
/** Lit UN groupe de la partie p (words[i]) : vent, visibilité, nuages, temps présent. Rend le nombre de mots pris (0 : groupe que cette fonction ne reconnaît pas). needWind : la visibilité en mètres
 *  n'est lue qu'après un vent dans la partie principale ; une tendance la lit seule. C'est LE lecteur de groupe : la partie principale et chaque tendance passent par lui. */
function readGroup(p, words, i, needWind) {
  const w = words[i];
  let m;
  if ((m = /^(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?(KT|MPS|KMH)$/.exec(w))) {
    p.wdir = m[1] === 'VRB' ? 'VRB' : +m[1];
    p.wspd = toKt(+m[2], m[4]);
    p.wgst = m[3] ? toKt(+m[3], m[4]) : null;
    p.seen.add('wind');
    return 1;
  }
  if (/^\d{3}V\d{3}$/.test(w)) return 1; // secteur de vent variable
  if (w === 'CAVOK') {
    p.cavok = true;
    p.visSm = 10;
    ['vis', 'clouds', 'wx'].forEach(k => p.seen.add(k));
    return 1;
  }
  if ((m = /^(\d{4})(NDV|[NSEW]{1,2})?$/.exec(w)) && (!needWind || p.wspd != null) && p.visSm == null) {
    p.visSm = +m[1] >= 9999 ? 10 : +m[1] / M_PER_SM;
    p.seen.add('vis');
    return 1;
  }
  if ((m = /^(P|M)?(\d+)?(?:(\d)\/(\d))?SM$/.exec(w))) {
    // visibilité US : « 10SM », « 1/2SM », « P6SM », « M1/4SM »
    const whole = m[2] && !m[3] ? +m[2] : 0,
      frac = m[3] ? +m[3] / +m[4] : 0;
    p.visSm = (m[2] && m[3] ? +m[2] : whole) + frac + (m[1] === 'P' ? 0.01 : 0);
    p.seen.add('vis');
    return 1;
  }
  if (/^\d$/.test(w) && /^\d\/\dSM$/.test(words[i + 1] || '')) {
    // « 1 1/2SM » : le nombre entier d'abord
    const f = /^(\d)\/(\d)SM$/.exec(words[i + 1]);
    p.visSm = +w + +f[1] / +f[2];
    p.seen.add('vis');
    return 2;
  }
  if ((m = /^(FEW|SCT|BKN|OVC)(\d{3}|\/{3})(CB|TCU|\/{3})?$/.exec(w))) {
    p.clouds.push({
      cover: m[1],
      base: /\d/.test(m[2]) ? +m[2] * 100 : null,
      ...(m[3] && m[3] !== '///' ? {
        type: m[3]
      } : {})
    });
    p.seen.add('clouds');
    return 1;
  }
  if ((m = /^VV(\d{3}|\/{3})$/.exec(w))) {
    p.vertVis = /\d/.test(m[1]) ? +m[1] * 100 : null;
    p.seen.add('clouds');
    return 1;
  }
  if (/^(NSC|NCD|SKC|CLR)$/.test(w)) {
    p.seen.add('clouds');
    return 1;
  }
  if (w === 'NSW') { // plus de temps significatif (une tendance) : le temps présent est dit, vide
    p.seen.add('wx');
    return 1;
  }
  if (WX.test(w)) {
    p.wx.push(w);
    p.seen.add('wx');
    return 1;
  }
  return 0;
}
/** Une heure de tendance (FMhhmm, TLhhmm, ATHHMM) en secondes, datée d'après l'heure du message : celle qui suit, à une heure près avant elle ; undefined si elle est invalide ou sans heure de message. */
function trendTime(hh, mm, obs) {
  if (obs == null || mm > 59 || hh > 24 || hh === 24 && mm !== 0) return undefined;
  const day = Math.floor(obs / 86400) * 86400;
  let t = day + (hh * 60 + mm) * 60;
  if (t < obs - 3600) t += 86400;
  return t;
}
/** La RVR d'un groupe « R24L/0600V1000U » ; undefined si la forme n'est pas lue (jamais deviné). */
function rvrGroup(w) {
  const m = /^R(0[1-9]|[12]\d|3[0-6])([LCR])?\/(?:(\/{4})|([PM])?(\d{4})(?:V([PM])?(\d{4}))?(FT)?\/?([UDN])?)$/.exec(w);
  if (!m) return undefined;
  const rwy = m[1] + (m[2] || ''),
    unit = m[8] ? 'ft' : 'm';
  if (m[3]) return {
    rwy,
    min: null,
    max: null,
    less: false,
    more: false,
    trend: null,
    unit
  };
  const range = m[7] != null;
  if (range ? m[4] === 'P' || m[6] === 'M' : false) return undefined;
  return {
    rwy,
    min: +m[5],
    max: range ? +m[7] : +m[5],
    less: m[4] === 'M',
    more: range ? m[6] === 'P' : m[4] === 'P',
    trend: m[9] || null,
    unit
  };
}
/** Les tendances (à partir du premier TEMPO / BECMG / NOSIG) : la liste, ou undefined si une forme est refusée. */
function readTrends(words, i, obs) {
  const list = [];
  while (i < words.length && words[i] !== 'RMK') {
    const type = words[i];
    if (type === 'NOSIG') return list.length || i + 1 < words.length && words[i + 1] !== 'RMK' ? undefined : [{
      type
    }];
    if (/^PROB\d\d$/.test(words[i - 1] || ''))
      return undefined; // une probabilité n'est pas d'un METAR : jamais lue comme un TEMPO tout court
    let j = i + 1;
    while (j < words.length && !/^(TEMPO|BECMG|NOSIG|RMK)$/.test(words[j])) j++;
    const part = words.slice(i + 1, j),
      p = newPart(),
      t = {
        type
      },
      has = {};
    let k = 0;
    for (; k < part.length; k++) {
      const m = /^(FM|TL|AT)(\d{2})(\d{2})$/.exec(part[k]);
      if (m) {
        const key = m[1] === 'FM' ? 'from' : m[1] === 'TL' ? 'to' : 'at',
          s = trendTime(+m[2], +m[3], obs);
        if (s === undefined || has[key]) return undefined;
        t[key] = s;
        has[key] = true;
        continue;
      }
      const n = readGroup(p, part, k, false);
      if (!n) break;
      k += n - 1;
    }
    if (t.from != null && t.to != null && t.to < t.from) return undefined;
    if (p.seen.has('wind')) Object.assign(t, {
      wdir: p.wdir,
      wspd: p.wspd,
      wgst: p.wgst
    });
    if (p.seen.has('vis')) t.visib = visOut(p.visSm);
    if (p.seen.has('clouds')) {
      t.clouds = p.clouds;
      if (p.vertVis != null) t.vertVis = p.vertVis;
    }
    if (p.seen.has('wx')) t.wxString = p.cavok ? '' : p.wx.join(' ');
    if (k < part.length) {
      t.partial = true;
      t.rest = part.slice(k).join(' ');
    } else if (Object.keys(t).length === 1) return undefined; // une tendance vide : rien à lire
    list.push(t);
    i = j;
  }
  return list;
}
/** METAR brut → forme JSON d'aviationweather ; null si le texte n'en est pas un. La partie principale s'arrête aux tendances (TEMPO, BECMG,
 *  NOSIG) et aux remarques (RMK) ; les tendances et la RVR sont lues en plus (`trend`, `rvr` : l'en-tête). */
export function decodeMetar(raw, now = Date.now()) {
  const text = String(raw || '').trim().replace(/=$/, '').replace(/\s+/g, ' ');
  const words = text.split(' ').filter(Boolean);
  let i = 0;
  while (/^(METAR|SPECI)$/.test(words[i])) i++;
  if (!/^[A-Z][A-Z0-9]{3}$/.test(words[i] || '')) return null;
  const out = {
    icaoId: words[i++],
    obsTime: null,
    wdir: null,
    wspd: null,
    wgst: null,
    visib: null,
    clouds: [],
    vertVis: null,
    wxString: '',
    temp: null,
    dewp: null,
    altim: null,
    fltCat: '',
    rawOb: text
  };
  const part = newPart(),
    rvrWords = [];
  let nil = false;
  for (; i < words.length; i++) {
    const w = words[i];
    let m;
    if (/^(TEMPO|BECMG|NOSIG|RMK)$/.test(w)) break;
    if (/^(COR|AUTO|NIL)$/.test(w)) {
      if (w === 'NIL') nil = true;
      continue;
    }
    if ((m = /^(\d{2})(\d{2})(\d{2})Z$/.exec(w))) out.obsTime = obsTime(+m[1], +m[2], +m[3], now);
    else if (/^R\d{2}[LRC]?\//.test(w)) rvrWords.push(w); // portée visuelle de piste
    else if ((m = /^(M?\d{2})\/(M?\d{2})?$/.exec(w))) {
      const c = s => s ? (s[0] === 'M' ? -1 : 1) * +s.replace('M', '') : null;
      out.temp = c(m[1]);
      out.dewp = c(m[2]);
    } else if ((m = /^Q(\d{4})$/.exec(w))) out.altim = +m[1];
    else if ((m = /^A(\d{4})$/.exec(w))) out.altim = Math.round(+m[1] / 100 * HPA_PER_INHG * 10) / 10;
    else if (/^RE/.test(w) || /^WS$/.test(w)) continue; // temps récent, cisaillement
    else i += Math.max(0, readGroup(part, words, i, true) - 1);
  }
  Object.assign(out, {
    wdir: part.wdir,
    wspd: part.wspd,
    wgst: part.wgst,
    clouds: part.clouds,
    vertVis: part.vertVis
  });
  const visSm = part.visSm;
  out.visib = visOut(visSm);
  out.wxString = part.cavok ? '' : part.wx.join(' ');
  out.fltCat = category(ceilingOf(out.clouds, out.vertVis), visSm == null ? null : Math.min(visSm, 10), visSm != null && visSm >= 6);
  // tendances et RVR : lues en plus (trois états : l'en-tête) ; un message NIL ou à deux RMK n'est pas lu
  if (!nil && words.filter(x => x === 'RMK').length < 2) {
    const trend = readTrends(words, i, out.obsTime),
      rvr = rvrWords.map(rvrGroup);
    if (trend) out.trend = trend;
    if (!rvr.includes(undefined)) out.rvr = rvr;
  }
  return out;
}
/** Le METAR relu de son texte brut, une fois par objet (un objet rangé tel quel, d'aviationweather.gov ou d'un ancien fichier du cache, n'a pas les champs de tendance et de RVR). */
const reread = (() => {
  const memo = new WeakMap();
  return x => {
    if (!x || typeof x !== 'object') return null;
    if (!memo.has(x)) memo.set(x, typeof x.rawOb === 'string' && x.rawOb ? decodeMetar(x.rawOb, Number.isFinite(x.obsTime) ? x
      .obsTime * 1000 : Date.now()) : null);
    return memo.get(x);
  };
})();
/** La tendance d'un METAR (trois états : un tableau, [] si le message n'en porte pas, undefined s'il n'est pas lu) ; le champ de l'objet, sinon lu de son texte brut. L'accès de tous les lecteurs. */
export const trendOf = x => Array.isArray(x?.trend) ? x.trend : reread(x)?.trend;
/** La RVR d'un METAR (mêmes trois états que trendOf). */
export const rvrOf = x => Array.isArray(x?.rvr) ? x.rvr : reread(x)?.rvr;
/** Réponse texte de metar.vatsim.net (une ligne par terrain) → METAR décodés, lignes illisibles écartées. */
export const decodeMetars = (text, now = Date.now()) => String(text || '').split(/\r?\n/).map(l => decodeMetar(l, now))
  .filter(Boolean);

// ---------------------------------------------------------------- avwx.rest (JSON décodé)
/** Valeur d'un champ avwx ({ value, repr }) ou nombre ; null sinon. */
const val = x => x == null ? null : typeof x === 'object' ? x.value ?? null : x;
/** Heure avwx ({ dt: ISO }) → secondes ; null sinon. */
const secs = x => {
  const t = Date.parse(x?.dt || x || '');
  return Number.isFinite(t) ? Math.round(t / 1000) : null;
};
/** Partie commune d'un METAR ou d'une ligne de TAF avwx, selon ses unités : vent, visibilité, nuages, temps présent. */
function avwxCore(j, units = {}) {
  const vu = String(units.visibility || 'm').toLowerCase(),
    su = String(units.wind_speed || 'kt').toUpperCase(),
    v = val(j.visibility),
    visRepr = String(j.visibility?.repr || ''),
    sm = v == null ? (/CAVOK|P6SM|9999/.test(visRepr) ? 10 : null) : vu === 'sm' ? +v : +v / M_PER_SM,
    dir = j.wind_direction?.repr === 'VRB' ? 'VRB' : val(j.wind_direction),
    clouds = (j.clouds || []).map(c => ({
      cover: c.type,
      base: Number.isFinite(+c.altitude) ? +c.altitude * 100 : null,
      ...(c.modifier ? {
        type: c.modifier
      } : {})
    })).filter(c => /^(FEW|SCT|BKN|OVC)$/.test(c.cover)),
    vv = (j.clouds || []).find(c => c.type === 'VV');
  return {
    wdir: dir,
    wspd: toKt(val(j.wind_speed), su === 'M/S' || su === 'MPS' ? 'MPS' : su === 'KM/H' || su === 'KMH' ? 'KMH' : 'KT'),
    wgst: toKt(val(j.wind_gust), su === 'M/S' || su === 'MPS' ? 'MPS' : su === 'KM/H' || su === 'KMH' ? 'KMH' : 'KT'),
    visSm: sm != null && /^P/.test(visRepr) ? Math.max(sm, 6) : sm,
    clouds,
    vertVis: vv && Number.isFinite(+vv.altitude) ? +vv.altitude * 100 : null,
    wxString: (j.wx_codes || []).map(c => c.repr).filter(Boolean).join(' ')
  };
}
/** METAR décodé par avwx (GET /api/metar/<ICAO>) → forme JSON d'aviationweather. */
export function fromAvwxMetar(j) {
  if (!j || !j.station) return null;
  const c = avwxCore(j, j.units),
    alt = val(j.altimeter),
    au = String(j.units?.altimeter || 'hPa').toLowerCase();
  return {
    icaoId: String(j.station).toUpperCase(),
    obsTime: secs(j.time),
    wdir: c.wdir,
    wspd: c.wspd,
    wgst: c.wgst,
    visib: visOut(c.visSm),
    clouds: c.clouds,
    vertVis: c.vertVis,
    wxString: c.wxString,
    temp: val(j.temperature),
    dewp: val(j.dewpoint),
    altim: alt == null ? null : au === 'inhg' ? Math.round(alt * HPA_PER_INHG * 10) / 10 : +alt,
    fltCat: j.flight_rules || category(ceilingOf(c.clouds, c.vertVis), c.visSm, c.visSm != null && c.visSm >= 6),
    rawOb: j.raw || ''
  };
}
/** TAF décodé par avwx (GET /api/taf/<ICAO>) → forme JSON d'aviationweather : la première ligne est le groupe de base
 *  (sans changement), FROM → FM, BECMG, TEMPO, PROB (probabilité gardée), INTER → TEMPO. */
export function fromAvwxTaf(j) {
  if (!j || !j.station) return null;
  return {
    icaoId: String(j.station).toUpperCase(),
    validTimeFrom: secs(j.start_time),
    validTimeTo: secs(j.end_time),
    rawTAF: j.raw || '',
    fcsts: (j.forecast || []).map((f, i) => {
      const c = avwxCore(f, j.units),
        type = String(f.type || '').toUpperCase();
      return {
        timeFrom: secs(f.start_time),
        timeTo: secs(f.end_time),
        fcstChange: i === 0 ? null : type === 'FROM' ? 'FM' : type === 'INTER' ? 'TEMPO' : type === 'PROB' ? 'PROB' : type || null,
        probability: val(f.probability),
        wdir: c.wdir,
        wspd: c.wspd,
        wgst: c.wgst,
        visib: visOut(c.visSm),
        clouds: c.clouds,
        vertVis: c.vertVis,
        wxString: c.wxString
      };
    })
  };
}
