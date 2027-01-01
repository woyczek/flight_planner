// V3 fuel — le brief du vol (SPEC § 9.9) : UNE page qui rassemble ce que Carburant sait déjà du vol. Calcul pur (ni page, ni stockage, ni
// réseau) : le brief ne calcule RIEN de neuf et ne lit RIEN de neuf — chaque chiffre vient du devis en mémoire, de la carte météo, de la
// carte des procédures, du plan de navigation, des aides ; ce fichier les met en ordre et dit ce qui mérite l'attention. brief_ctl.js
// rassemble les données de l'écran, brief_view.js dit les phrases et dessine.
//
// API :
//   buildBrief(d, h) → le modèle du brief (voir plus bas) ; d : les données rassemblées, h : les aides de langue et d'unités.
//   pointsOf(d, h) → les points d'attention : [{ level ('red' | 'amber'), text, source }], les rouges d'abord, dans l'ordre FERMÉ des règles ;
//     vide : rien à signaler (le brief dit alors UNE phrase).
//   d.cabin : { engine ('piston' | 'turboprop' | 'jet' | ''), pressurized (la fiche dit VRAI) } — pour le point de l'oxygène ;
//   d.terrain : { ft, cells, unknown } | null — la plus haute MORA de la route (auto_limits.js routeMoraFt), null tant qu'elle n'est pas lue ;
//   routeOf(d, h) → la partie « Route » (exportée pour les cas) ;
//   hoursOf(d, h) → la partie « Heures » : { rows: [{ k, v, halves? }] } (halves : les moitiés insécables d'une ligne du soleil) (le bloc, le décollage, l'atterrissage, le soleil aux deux bouts, le jour et la
//     nuit du vol) ; null sans horloge.
//   RULES → la liste fermée des règles, dans l'ordre ; chacune est une fonction PURE (d, h) → [point].
//   setBriefSource(name, fn) / briefSource(name) : le registre des sources que d'autres lots branchent (« sigmet » : fn(d) → { read, on: [{ text,
//     source }] } ; non branchée ou ne disant pas qu'elle a lu : SIGMET reste dans la liste « Non lus »). Aucun import d'un fichier qui n'existe pas.
//
// d (rassemblé par brief_ctl.js ; une valeur inconnue est null, jamais une valeur par défaut qui aurait l'air mesurée) :
//   now (ms), flight { dep, arr, altn, text, distanceNm, plannedMs (null : part maintenant), levelFt, type, registration },
//   q (le devis, FuelModel.quote + q.mass), unit (l'unité de la fiche), taxiMin, load (FuelLoad.view : { pax, fuel, result } ou null),
//   mass { status ('ok' | 'noEmpty' | 'noLoad' | null), sources, fromMission }, altnJudge { id, state, text } (le juge du dégagement, altn_check),
//   wx { read, at, oldS { metar, taf }, stations [{ id, role ('dep' | 'arr' | 'altn'), when (s), st (weather.js station), metar, taf, windOn }] },
//   enroute { windSrc, windTop (la phrase du plus haut niveau lu, ou ''), runSec, wind { dirDeg, speedKt }, comp ({ head } : la composante sur la route, frame/lib/wind.js ; head < 0 : arrière), isaSpan, isaDev, passing [s, s] }, procs { dep, arr } (procedures.js viewOf), ils (HTML
//   sûr de la ligne de l'ILS), clock { blockOff, takeoff, landing } (s), nav { rows } (nav_plan.js), aids [..] | null, pastDate (la phrase du cadre),
//   endurance (endurance.js : { min, range, … } | null),
//   light { dep, arr ({ id, day } : daylight.js sunDay au décollage, à l'atterrissage), flight (daylight.js flightLight) } | null sans positions.
//
// h : { tt, TX (les textes de module.js : taxi, trip, block, altnLine, altnNone, altnPending, altnUnread, altnUnknown, wxFor, wxRwy, windRange),
//   lang, paxKg (le forfait par passager), kgTxt (kg → texte), fuelTxt (v, unit), fuelNum (v, unit : le nombre seul), hmm (min → h:mm), distTxt, distNum, flTxt, tripTxt (q),
//   hhmmZ (s → « 14:20Z »), isaSpanTxt, fuelUnit }.

import {
  TX
} from './brief_view.js';
import {
  navMora
} from './auto_limits.js';
import * as MV from './mass_view.js';
import {
  planPoints
} from '../../frame/lib/vertical_path.js'; // SOG-1033 : le TOC et le TOD du trait, ceux de la Carte, de la navlog et d'Atmosphère
import * as LV from './load_view.js';
import * as PVT from './policy_view.js';
import * as PT from './procedures_texts.js';
import * as TR from './brief_trend.js';
import {
  fmtDur
} from '../../frame/lib/time.js';

// ---------------------------------------------------------------- le registre des sources branchées par d'autres lots
const SOURCES = new Map();

/** Branche (ou débranche, fn absente) une source du brief par son nom ; seule « sigmet » est lue aujourd'hui. */
export function setBriefSource(name, fn) {
  if (typeof fn === 'function') SOURCES.set(String(name), fn);
  else SOURCES.delete(String(name));
}

/** La source branchée sous ce nom, ou null. */
export const briefSource = name => SOURCES.get(String(name)) || null;

/** Ce que dit la source SIGMET pour ce vol : { read: false } tant qu'elle n'est pas branchée, qu'elle plante ou qu'elle ne dit pas avoir lu. */
function sigmetOf(d) {
  const fn = briefSource('sigmet');
  if (!fn) return {
    read: false,
    on: []
  };
  try {
    const r = fn(d);
    const later = r && typeof r.later === 'string' && r.later ? r.later : null; // une ligne propre, en encre ordinaire : pas un manque
    return r && r.read === true ? {
      read: true,
      on: Array.isArray(r.on) ? r.on.filter(x => x && x.text) : [],
      later
    } : {
      read: false,
      on: [],
      later
    };
  } catch {
    return {
      read: false,
      on: []
    };
  }
}

// ---------------------------------------------------------------- petites aides
const RED = 'red',
  AMBER = 'amber',
  isNum = v => v !== null && v !== undefined && v !== '' && Number.isFinite(+v),
  pt = (level, text, source) => ({
    level,
    text,
    source
  }),
  // un pourcentage ou des minutes sans zéro inutile (5, 7,5), comme la ligne du devis
  nTxt = (n, lang) => (Math.round((+n || 0) * 10) / 10).toLocaleString(lang || undefined);

/** Des pieds en nombre de la langue (« 4 300 »). */
const ftNum = (ft, h) => Math.round(+ft).toLocaleString(h.lang);

/** « MORA 8 350 ft », ou « MORA ≥ 8 350 ft » quand des cases de la route ne sont pas lues (l'ergonome, 29/12 : une lecture partielle est un
 *  minimum connu, les cases non lues peuvent être plus hautes — elle ne s'écrit pas comme une valeur complète). */
const moraTxt = (t, h) => h.tt(t.unknown > 0 ? TX.moraMin : TX.moraVal, {
  n: ftNum(t.ft, h)
});

/** « 800 ft » ou « aucun » : le plafond d'un groupe météo. */
const ceilWords = (h, ft) => isNum(ft) ? h.tt(TX.ceilFt, {
  n: Math.round(+ft).toLocaleString(h.lang)
}) : h.tt(TX.ceilNone);

/** La visibilité d'un groupe météo en mots, comme la carte météo (km ; ≥ 10 km pour 6+ SM). */
function visWords(h, v) {
  if (!v || !isNum(v.sm)) return h.tt(TX.visNone);
  return v.plus && v.sm >= 6 ? h.tt(TX.visFar) : h.tt(TX.visKm, {
    v: (v.sm * 1.609).toLocaleString(h.lang, {
      maximumFractionDigits: v.sm < 3 ? 1 : 0,
      minimumFractionDigits: v.sm < 3 ? 1 : 0
    })
  });
}

const BAD = c => c === 'IFR' || c === 'LIFR';
/** Un groupe météo pire qu'un autre : LIFR avant IFR, puis le plafond le plus bas, puis la visibilité la plus courte (une valeur inconnue ne départage pas). */
const worse = (a, b) => a.cat !== b.cat ? a.cat === 'LIFR' : isNum(a.ceil) && isNum(b.ceil) && +a.ceil !== +b.ceil ? +a.ceil < +b.ceil :
  isNum(a.vis?.sm) && isNum(b.vis?.sm) && +a.vis.sm < +b.vis.sm;

/** L'heure pour laquelle une ligne météo se lit : « TAF pour 12:27Z » ou « METAR 10:30Z · pour 12:27Z » (la phrase de la carte météo) ;
 *  sans date de vol (when null), la source et l'heure du message. */
function forTxt(h, s) {
  const st = s.st;
  if (!st) return '';
  if (s.when == null) return `${st.source} ${h.hhmmZ(st.at)}`;
  return st.source === 'TAF' ? `TAF ${h.tt(h.TX.wxFor, {
    t: h.hhmmZ(s.when)
  })}` : `METAR ${h.hhmmZ(st.at)} · ${h.tt(h.TX.wxFor, {
    t: h.hhmmZ(s.when)
  })}`;
}

// ---------------------------------------------------------------- les règles des points d'attention (la liste fermée, dans l'ordre)

/** ROUGE 1 : le carburant emporté est sous le devis (la phrase du bloc « Chargement »). */
function ruleFuelShort(d, h) {
  const f = d.load?.fuel;
  if (!f || !f.short || f.overCap) return [];
  return [pt(RED, LV.fuelSaid(h, f), h.tt(TX.srcFuelCarried, {
    kg: h.kgTxt(f.valueKg)
  }))];
}

/** ROUGE 2 : le devis dépasse la capacité des réservoirs (la phrase de la barre du résultat). */
function ruleOverCap(d, h) {
  const text = LV.capLine(h, d.load);
  return text ? [pt(RED, text, h.tt(TX.srcFuelQuote, {
    kg: h.kgTxt(d.load.result.requiredKg)
  }))] : [];
}

/** ROUGE 3 : une limite de masse dépassée (les phrases de mass_view.js ; la masse sans carburant dite par les passagers quand ce sont eux). */
function ruleMass(d, h) {
  const over = (d.q?.mass?.kg?.checks || []).filter(c => c.over),
    rows = {
      zfm: MV.TX.overZfm,
      tow: MV.TX.overTow,
      ldw: MV.TX.overLdw,
      fuel: MV.TX.overFuel
    },
    src = d.mass?.sources?.length ? h.tt(TX.srcMasses, {
      s: d.mass.sources.join(', ')
    }) : h.tt(TX.srcMassesNoSrc);
  return over.map(c => pt(RED, c.k === 'zfm' && d.load?.pax?.bad ? h.tt(LV.TX.paxOver, {
    v: h.kgTxt(d.load.pax.overKg),
    n: d.load.pax.fits
  }) : h.tt(rows[c.k], {
    v: h.kgTxt(c.kg),
    l: h.kgTxt(c.limit)
  }), src));
}

/** ROUGE 4 : le dégagement refusé par la vérification existante (altn_check.js : la phrase de la ligne du dégagement). */
function ruleAltnRefused(d, h) {
  const a = d.altnJudge;
  return a && a.state === 'err' && a.text ? [pt(RED, a.text, h.tt(TX.srcAltn, {
    id: a.id
  }))] : [];
}

/** ORANGE : le départ, l'arrivée ou le dégagement en IFR ou LIFR à son heure (UNE règle pour les trois, l'ergonome, 29/12) — la catégorie de la carte
 *  météo (le TAF lu à l'heure du terrain d'abord, sinon le METAR), plafond et visibilité en mots ; un groupe TEMPO dit « par moments », un PROB sa
 *  probabilité en chiffre (« probabilité 30 % », jamais « probable » : la donnée a un chiffre ; sans chiffre, « probabilité non donnée ») ; UN point par
 *  terrain : le groupe de base et le pire des groupes temporaires en une ligne (« IFR, LIFR par moments ») ; sans TAF lu et sans point, la tendance du
 *  METAR (brief_trend.js). */
function ruleWxCategory(d, h) {
  const out = [],
    wheres = {
      dep: TX.whereDep,
      arr: TX.whereArr,
      altn: TX.whereAlt
    };
  for (const s of d.wx?.stations || []) {
    if (!(s.role in wheres)) continue;
    const where = h.tt(wheres[s.role]),
      src = forTxt(h, s),
      say = (cat, mode, ceil, vis) => h.tt(TX.ptCat, {
        id: s.id,
        where,
        cat,
        mode,
        c: ceilWords(h, ceil),
        v: visWords(h, vis)
      }),
      n = out.length;
    if (s.st) {
      // UN point par terrain (l'ergonome, 29/12), qui dit le plus pénalisant — le TAF brut dit le détail. Le groupe de base et le PIRE des groupes
      // temporaires IFR ou LIFR : un temporaire d'une catégorie PIRE que la base est dit après elle, avec son mot et ses valeurs (« IFR, LIFR par
      // moments ») ; de la même catégorie, la base seule avec les valeurs du pire des deux ; MEILLEUR que la base, la base seule (un point d'attention
      // n'annonce pas une amélioration passagère). La source du temporaire suit celle de la base dès que les valeurs viennent de lui.
      const base = BAD(s.st.cat) ? s.st : null,
        g = (s.st.tempo || []).filter(x => BAD(x.cat)).reduce((w, x) => !w || worse(x, w) ? x : w, null),
        gSrc = g ? `${src} · ${g.change || 'TEMPO'}` : src;
      if (g && !(base && base.cat === g.cat) && !(base && base.cat === 'LIFR')) {
        const isProb = /^PROB/.test(g.change || ''),
          p = g.prob ?? (/^PROB(\d+)/.exec(g.change || '') || [])[1],
          mode = !isProb ? h.tt(TX.modeTempo) : p ? h.tt(TX.modeProb, {
            n: p
          }) : h.tt(TX.modeProbNone);
        out.push(pt(AMBER, say(base ? `${base.cat}, ${g.cat}` : g.cat, mode, g.ceil, g.vis), gSrc));
      } else if (base) {
        const v = g && g.cat === base.cat && worse(g, base) ? g : base;
        out.push(pt(AMBER, say(base.cat, '', v.ceil, v.vis), v === g ? gSrc : src));
      }
    }
    // la tendance du METAR (l'ergonome, 29/12) : seulement sans TAF lu pour le terrain (elle comble le TAF absent, ne le double jamais) ; jamais un second
    // point de catégorie pour un terrain qui en a déjà un
    const g = out.length === n && !s.taf ? TR.trendBad(s) : null;
    if (g) out.push(pt(AMBER, say(g.cat, h.tt(g.type === 'TEMPO' ? TX.modeTempo : TX.modeBecmg), g.ceil, g.vis), `METAR ${h.hhmmZ(+s.metar.obsTime)} · ${g.type}`));
  }
  return out;
}

/** ORANGE : un vent arrière ou de travers au-delà des seuils sur la piste choisie (la carte des procédures : ses raisons, sa piste la mieux
 *  orientée quand elle existe, « Prendre la 31L (vent de face) »). */
function ruleRunwayWind(d, h) {
  const out = [];
  for (const side of ['dep', 'arr']) {
    const p = d.procs?.[side],
      w = p?.wind;
    if (!w || !w.why?.length) continue;
    const take = w.better ? ` ${h.tt(PT.TX.procRwyTakeHead, {
      rwy: w.better.rwy
    })}` : '',
      src = w.src && w.at ? `${w.src} ${w.at.slice(0, 2)}:${w.at.slice(2)}Z` : w.src || '';
    out.push(pt(AMBER, h.tt(TX.ptRwy, {
      id: p.icao,
      r: w.rwy,
      why: w.why.join(' · ')
    }) + take, h.tt(TX.srcRwy, {
      id: p.icao,
      r: w.rwy,
      src
    })));
  }
  return out;
}

/** ORANGE : les points que d'autres lots branchent (SIGMET en vigueur sur le vol) ; rien tant que la source n'a pas lu. */
function ruleRegistered(d) {
  return sigmetOf(d).on.map(x => pt(AMBER, String(x.text), String(x.source || 'SIGMET')));
}

/** ORANGE : une météo plus ancienne que sa validité (un METAR d'une heure, un TAF de sept heures : les bornes de la lecture automatique). */
function ruleWxOld(d, h) {
  const out = [],
    now = d.now,
    old = d.wx?.oldS || {};
  for (const s of d.wx?.stations || []) {
    const m = +s.metar?.obsTime,
      tf = +s.taf?.validTimeFrom;
    if (m > 0 && old.metar > 0 && now - m * 1000 > old.metar * 1000) out.push(pt(AMBER, h.tt(TX.ptOldMetar, {
      id: s.id,
      t: h.hhmmZ(m)
    }), `METAR ${h.hhmmZ(m)}`));
    else if (tf > 0 && old.taf > 0 && now - tf * 1000 > old.taf * 1000) out.push(pt(AMBER, h.tt(TX.ptOldTaf, {
      id: s.id,
      t: h.hhmmZ(tf)
    }), `TAF ${h.hhmmZ(tf)}`));
  }
  return out;
}

/** ORANGE : la date du vol est dans le passé (la phrase du cadre, celle de l'étape Vol). */
const rulePast = d => d.pastDate ? [pt(AMBER, d.pastDate, '')] : [];

/** ORANGE : aucune météo lue du tout (« Météo non lue »). */
const ruleNoWx = (d, h) => (d.wx?.stations || []).some(s => s.st) ? [] : [pt(AMBER, h.tt(TX.ptNoWx), '')];

/** ORANGE : le niveau du vol sous le relief de la route (d.terrain : la plus haute MORA des cases d'un degré traversées, lue de la base
 *  locale). Sous la MORA on n'est pas sous le relief mais sous la marge : le point dit « sous la MORA ». Dit, jamais refusé — la même règle que « Minimum : FL… » sous le champ Niveau (auto_limits.js floorLine) : un vol à vue dans une
 *  vallée est le choix du pilote. Une MORA lue sur une partie de la route seulement compare ce qui est lu. */
const ruleUnderTerrain = (d, h) => {
  const t = d.terrain,
    lv = +d.flight?.levelFt;
  return t && t.ft > 0 && lv > 0 && lv < t.ft ? [pt(AMBER, h.tt(TX.ptUnderTerrain, {
    fl: h.flTxt(lv),
    m: moraTxt(t, h)
  }), h.tt(TX.srcMora))] : [];
};

/** ORANGE : l'oxygène (R5 de PREFLIGHT_GAPS.md ; l'ergonome, 29/12). UN seuil, un fait à surveiller et non un règlement : la croisière
 *  au-dessus de 10 000 ft, moteur à pistons (d.cabin.engine, la classe que le devis connaît), quand la fiche ne dit pas « Cabine
 *  pressurisée » VRAI — FAUX et absent ne se distinguent pas (FAUX est le défaut du champ), d'où la phrase conditionnelle, vraie dans tous
 *  les cas. Turbine, réacteur, classe inconnue : rien (un turbopropulseur non pressurisé n'a pas le point : limite admise). */
export const OXYGEN_ABOVE_FT = 10000;
const ruleOxygen = (d, h) => {
  const lv = +d.flight?.levelFt;
  return d.cabin?.engine === 'piston' && d.cabin.pressurized !== true && lv > OXYGEN_ABOVE_FT ? [pt(AMBER, h.tt(TX.ptOxygen, {
    fl: h.flTxt(lv)
  }), h.tt(TX.srcSheet))] : [];
};

/** La liste fermée des règles, dans l'ordre : les rouges, puis les oranges. */
export const RULES = [ruleFuelShort, ruleOverCap, ruleMass, ruleAltnRefused, ruleWxCategory, ruleRunwayWind, ruleUnderTerrain, ruleOxygen,
  ruleRegistered,
  ruleWxOld, rulePast, ruleNoWx
];

/** Les points d'attention (voir l'en-tête) : chaque règle est lue ; une règle qui plante est écartée (jamais un brief qui ne s'ouvre pas). */
export function pointsOf(d, h) {
  const all = [];
  for (const r of RULES) {
    try {
      all.push(...r(d, h));
    } catch {
      /* une règle illisible ne retire pas les autres */
    }
  }
  return [...all.filter(p => p.level === RED), ...all.filter(p => p.level === AMBER)];
}

// ---------------------------------------------------------------- les parties

/** La liste « Non lus pour ce vol » : NOTAM, SIGMET (tant que sa source n'a pas lu), activité réelle des zones. */
export function unreadOf(d, h) {
  const sg = sigmetOf(d),
    T = d.terrain,
    // le relief (l'ergonome, 29/12) : non lu — pas encore, ou aucune case connue — ou lu en partie, il est dit ICI, par ce bandeau ; « Copier »
    // ou « Imprimer » pressés avant l'arrivée de la lecture ne sortent donc jamais un brief muet sur le relief
    names = ['notam', ...(sg.read || sg.later ? [] : ['sigmet']), 'zones', ...(!T || !(T.ft > 0) ? ['terrain'] : T.unknown > 0 ? [
      'terrainPart'
    ] : []), ...TR.unreadNames(d.wx?.stations)];
  return {
    names,
    later: sg.later || null,
    text: h.tt(TX.unread, {
      l: names.map(n => h.tt(TX.unreadNames[n])).join(', ')
    })
  };
}

/** La tête : « LFXC → LFXD », la date, le bloc, l'arrivée, le type et l'immatriculation, le niveau, le dégagement. */
function headOf(d, h) {
  const f = d.flight || {},
    c = d.clock,
    date = f.plannedMs ? new Date(f.plannedMs).toLocaleDateString(h.lang, {
      weekday: 'short',
      day: 'numeric',
      month: 'short',
      year: 'numeric',
      timeZone: 'UTC'
    }) : h.tt(TX.noDate),
    bits = [date, c ? h.tt(TX.blockOff, {
        t: h.hhmmZ(c.blockOff)
      }) : '', c ? h.tt(TX.arrives, {
        t: h.hhmmZ(c.landing)
      }) : '', [f.type, f.registration].filter(Boolean).join(' '), isNum(f.levelFt) && +f.levelFt > 0 ? h.flTxt(+f.levelFt) : '',
      f.altn ? h.tt(TX.altnOf, {
        id: f.altn
      }) : ''
    ].filter(Boolean);
  return {
    title: [f.dep, f.arr].filter(Boolean).join(' → ') || '—',
    line: bits.join(' · ')
  };
}

/** Le carburant : les lignes du devis comme l'étape Résultat les nomme, le total, l'emport, les trois repères. Une quantité inconnue n'a pas de ligne. */
function fuelOf(d, h) {
  const q = d.q,
    u = d.unit;
  if (!q?.hasFuel) return null;
  const range = !q.windKnown && isNum(q.blockLow) && isNum(q.blockHigh) && Math.round(q.blockLow) !== Math.round(q.blockHigh),
    F = v => h.fuelTxt(v, u),
    rows = [],
    add = (k, label, note, value) => rows.push({
      k,
      label,
      note,
      value
    });
  add('taxi', h.tt(h.TX.taxi), isNum(d.taxiMin) ? `${nTxt(d.taxiMin, h.lang)} min` : '', F(q.taxi?.fuel ?? q.taxi));
  add('trip', h.tt(h.TX.trip), isNum(q.minutes) ? h.hmm(q.minutes) : '', h.tripTxt(q));
  // la réserve de route et la réserve finale : les phrases de policy_view.js, qui disent leur règle
  const hold = q.contingencyRule === 'hold',
    cont = hold ? h.tt(PVT.TEXTS.contHold, {
      m: nTxt(q.contingencyHoldMin, h.lang),
      p: nTxt(q.contingencyPct, h.lang),
      f: F(q.contingencyPctFuel)
    }) : h.tt(q.contingencySrc === 'sheet' ? PVT.TEXTS.contPctSheet : PVT.TEXTS.contPct, {
      p: nTxt(q.contingencyPct, h.lang)
    });
  add('cont', cont, '', F(q.contingency));
  const a = q.alternate || {
    state: 'none'
  };
  if (a.state === 'ok') add('altn', h.tt(h.TX.altnLine, {
    id: a.id
  }), isNum(a.nm) ? h.distTxt(a.nm) : '', F(a.fuel));
  else add('altn', h.tt(a.state === 'none' ? h.TX.altnNone : a.state === 'pending' ? h.TX.altnPending : a.state === 'unread' ? h.TX
    .altnUnread : h.TX
    .altnUnknown, {
      id: a.id
    }), '', '');
  const res = h.tt({
    setting: PVT.TEXTS.resSetting,
    piston: PVT.TEXTS.resPiston,
    turbine: PVT.TEXTS.resTurbine
  } [q.reserveSrc] || PVT.TEXTS.resUnknown, {
    m: nTxt(q.reserveMin, h.lang)
  });
  add('reserve', res, '', F(q.reserve));
  if (q.extra > 0) add('extra', h.tt(q.extraSrc === 'sheet' ? PVT.TEXTS.extraRowSheet : PVT.TEXTS.extraRowEntry), '', F(q.extra));
  // l'emport : suit le devis, ou celui du pilote ; rouge sous le devis (sa phrase, jamais la couleur seule)
  const f = d.load?.fuel,
    carried = f ? {
      k: 'carried',
      label: h.tt(TX.carried),
      note: '',
      value: h.kgTxt(f.valueKg),
      say: LV.fuelSaid(h, f),
      bad: !!f.bad
    } : {
      k: 'carried',
      label: h.tt(TX.carried),
      note: '',
      value: '',
      say: '',
      bad: false
    };
  return {
    unit: h.fuelUnit,
    rows,
    total: {
      label: h.tt(TX.quote),
      note: range ? h.tt(h.TX.windRange) : '',
      value: range ? `${F(q.blockLow)} – ${F(q.blockHigh)}` : F(q.block)
    },
    carried,
    reperes: PVT.reperesOf(q, h.tt).map(r => ({
      k: r.k,
      label: r.label,
      value: F(r.fuel),
      why: r.why
    }))
  };
}

/** Les masses : la charge, sans carburant, décollage, atterrissage contre leurs limites ; absente quand rien n'est calculé, avec la phrase qui dit pourquoi. */
function massOf(d, h) {
  const st = d.mass?.status,
    q = d.q;
  if (!st || !q?.hasFuel) return null;
  if (st !== 'ok' || !q.mass) return {
    side: '',
    absent: h.tt(st === 'noLoad' ? MV.TX.noLoad : MV.TX.noEmpty),
    rows: [],
    notes: []
  };
  const kg = q.mass.kg,
    by = Object.fromEntries(kg.checks.map(c => [c.k, c])),
    line = (k, label, v, c, note) => ({
      k,
      label: h.tt(label),
      note: note || '',
      value: c?.limit ? h.tt(MV.TX.withMax, {
        v: h.kgTxt(v),
        l: h.kgTxt(c.limit)
      }) : h.kgTxt(v),
      bad: !!c?.over
    }),
    ld = q.mass.load,
    pax = d.load?.pax,
    // la charge : les passagers au forfait et le fret de la mission, dits comme le bloc « Chargement »
    loadNote = pax && pax.value > 0 ? h.tt(LV.TX.paxKg, {
      kg: h.kgTxt(pax.loadKg - pax.cargoKg),
      p: h.kgTxt(h.paxKg)
    }) : '',
    unknown = kg.checks.filter(c => c.limit === null).map(c => h.tt(MV.TX.limitNames[c.k])).join(', '),
    notes = [];
  if (pax?.cargoKg > 0) notes.push(h.tt(LV.TX.cargo, {
    kg: h.kgTxt(pax.cargoKg)
  }));
  if (d.mass.sources?.length) notes.push(h.tt(MV.TX.limits, {
    s: d.mass.sources.join(', ')
  }));
  if (unknown) notes.push(h.tt(MV.TX.unknownLimits, {
    l: unknown
  }));
  return {
    side: '',
    absent: '',
    rows: [line('load', MV.TX.loadLine, kg.load ?? ld?.kg, null, loadNote), line('zfm', MV.TX.zfm, kg.zfm, by.zfm), line('tow', MV.TX.tow,
      kg.tow, by.tow), line('ldw',
      MV.TX.ldw, kg.ldw, by.ldw)],
    notes
  };
}

/** La météo : un bloc par terrain (départ, arrivée, dégagement) — la catégorie, la source et l'heure, le message brut de chaque METAR et TAF lu,
 *  le vent sur la piste choisie — puis « En route ». */
function wxOf(d, h) {
  const order = {
      dep: 0,
      arr: 1,
      altn: 2
    },
    roleTx = {
      dep: TX.roleDep,
      arr: TX.roleArr,
      altn: TX.roleAlt
    },
    kinds = {
      VFR: 'ok',
      MVFR: 'accent',
      IFR: 'warn',
      LIFR: 'err'
    },
    stations = (d.wx?.stations || []).filter(s => s.role in order).sort((a, b) => order[a.role] - order[b.role]).map(s => {
      const lines = [];
      if (s.metar?.rawOb) lines.push({
        k: 'metar',
        label: h.tt(TX.metar, {
          t: h.hhmmZ(+s.metar.obsTime)
        }),
        raw: String(s.metar.rawOb)
      });
      if (s.taf?.rawTAF) lines.push({
        k: 'taf',
        label: h.tt(TX.tafValid, {
          a: h.hhmmZ(+s.taf.validTimeFrom),
          b: h.hhmmZ(+s.taf.validTimeTo)
        }),
        raw: String(s.taf.rawTAF)
      });
      const p = d.procs?.[s.role === 'dep' ? 'dep' : s.role === 'arr' ? 'arr' : ''],
        w = p?.wind;
      return {
        id: s.id,
        role: h.tt(roleTx[s.role]),
        cat: s.st?.cat || '',
        kind: kinds[s.st?.cat] || 'accent',
        forText: forTxt(h, s),
        lines,
        // la RVR puis la tendance du METAR, en clair, sous le METAR brut (rien pour NOSIG, une liste vide ou un champ non lu)
        says: s.metar ? [...TR.rvrLines(s, h, TX), ...TR.trendLines(s, h, {
          TX,
          ceilWords,
          visWords
        })] : [],
        say: w ? h.tt(TX.rwyWind, {
          r: w.rwy,
          t: w.text
        }) : s.st || lines.length ? '' : h.tt(TX.wxNoData)
      };
    }),
    e = d.enroute,
    enroute = e ? enrouteOf(d, h) : null;
  return {
    side: d.wx?.at ? h.tt(TX.wxRead, {
      t: h.hhmmZ(Date.parse(d.wx.at) / 1000)
    }) : '',
    stations,
    none: stations.length ? '' : h.tt(TX.ptNoWx), // rien de lu : la partie le dit, au lieu de rester vide
    enroute
  };
}

/** « En route » : le vent moyen et sa composante sur la route, l'écart ISA, la source et le calcul de la prévision, les heures de passage. */
export function enrouteOf(d, h) {
  const e = d.enroute,
    lines = [],
    w = e.wind;
  let head = '';
  if (w && isNum(w.speedKt) && isNum(w.dirDeg)) {
    // la composante de face (positive) ou arrière sur la route : la règle de frame/lib/wind.js, le mot de la carte des procédures
    const c = e.comp ?? null;
    head = h.tt(TX.meanWind, {
      d: String(Math.round(+w.dirDeg)).padStart(3, '0'),
      kt: Math.round(+w.speedKt),
      c: c === null || c === undefined ? '' : h.tt(c.head >= 0 ? PT.TX.windHead : PT.TX.windTail, {
        kt: Math.abs(c.head)
      })
    }).replace(/,\s*$/, '');
  } else head = h.tt(TX.windUnknown);
  const isa = e.isaSpan ? h.isaSpanTxt(e.isaSpan) : isNum(e.isaDev) ? h.tt(TX.isaOne, {
    a: (e.isaDev > 0 ? '+' : e.isaDev < 0 ? '\u2212' : '') + Math.abs(Math.round(e.isaDev))
  }) : '';
  if (isa) lines.push(isa);
  const src = [e.windSrc, isNum(e.runSec) ? h.tt(TX.windRun, {
    t: h.hhmmZ(e.runSec)
  }) : ''].filter(Boolean).join(', ');
  if (src) lines.push(src);
  if (e.windTop) lines.push(e.windTop); // le plus haut niveau lu, quand le niveau prévu le dépasse (winds.js topSaid)
  if (e.passing) lines.push(h.tt(TX.passing, {
    a: h.hhmmZ(e.passing[0]),
    b: h.hhmmZ(e.passing[1])
  }));
  return {
    head,
    lines
  };
}

/** La route : le texte, la distance, la piste et la SID, la STAR et l'approche, l'ILS, TOC et TOD. */
export function routeOf(d, h) {
  const f = d.flight || {},
    q = d.q,
    dep = d.procs?.dep,
    arr = d.procs?.arr,
    rows = [];
  const depTxt = dep ? [dep.rwy ? h.tt(TX.rwyOf, {
      r: dep.rwy
    }) : '', dep.main].filter(Boolean).join(' · ') : '',
    arrTxt = arr ? [arr.main, arr.app, arr.rwy && !arr.app ? h.tt(TX.rwyOf, {
      r: arr.rwy
    }) : ''].filter(Boolean).join(' · ') : '';
  rows.push({
    k: h.tt(TX.dep),
    v: depTxt || h.tt(TX.noProc)
  });
  rows.push({
    k: h.tt(TX.arr),
    v: arrTxt || h.tt(TX.noProc)
  });
  if (d.ils) rows.push({
    k: h.tt(TX.ils),
    html: d.ils
  });
  // SOG-1033 (l'ergonome, 01/01/2027) : le point du trait (profile.marks, planPoints), le même que la Carte ; sans lui, le devis
  const vp = planPoints(f.profile),
    tocNm = vp.tocNm ?? q?.climb?.nm,
    todNm = vp.todBeforeNm ?? q?.descent?.nm;
  if (isNum(tocNm) && isNum(todNm)) rows.push({
    k: h.tt(TX.tocTod),
    v: h.tt(TX.tocTodVal, {
      a: h.distTxt(tocNm),
      b: h.distTxt(todNm)
    })
  });
  // le relief de la route (d.terrain, lu une fois par route de la base locale) : la plus haute MORA des cases traversées ; lue sur une
  // partie seulement, c'est dit ; lue nulle part, c'est dit aussi (jamais une ligne qui manque sans mot). Absente tant qu'elle n'est pas lue.
  const T = d.terrain;
  // En moitiés insécables sous son libellé, comme le soleil : à côté de lui, ce libellé long élargissait la colonne et serrait toutes les
  // valeurs de « Route » (vu sur capture à 1280).
  if (T && T.cells > 0) {
    const halves = T.ft > 0 ? [moraTxt(T, h), T.unknown > 0 ? h.tt(TX.moraPart) : ''].filter(Boolean) : [h.tt(TX.moraNone)];
    rows.push({
      k: h.tt(TX.terrain),
      v: halves.join(' · '),
      halves
    });
  }
  return {
    side: isNum(f.distanceNm) && +f.distanceNm > 0 ? h.distTxt(+f.distanceNm) : '',
    text: f.text || [f.dep, f.arr].filter(Boolean).join(' '),
    rows
  };
}

/** Le soleil à un terrain (daylight.js sunDay), en DEUX moitiés que l'écran ne coupe pas (l'ergonome, 29/12 : une ligne quand la place y est,
 *  deux sinon, jamais un point médian en fin de ligne) : le matin (aube, lever), le soir (coucher, nuit). Une heure qui n'existe pas ce
 *  jour-là est DITE (le soleil ne se lève pas, pas de nuit), jamais laissée vide ; la nuit de toute la journée est une seule moitié. */
function sunHalves(day, h) {
  const one = (k, s) => s == null ? null : h.tt(TX[k], {
      t: h.hhmmZ(s).replace('Z', '')
    }),
    half = list => list.filter(Boolean).join(' · ');
  if (day.light === 'night') return [h.tt(TX.nightAll)];
  return [half([one('sunDawn', day.dawn), day.sun === 'night' ? h.tt(TX.sunNever) : day.sun === 'day' ? h.tt(TX.sunAlways) : one('sunRise',
      day.rise)]),
    half([day.sun ? null : one('sunSet', day.set), day.light === 'day' ? h.tt(TX.nightNone) : one('sunDusk', day.dusk)])
  ].filter(Boolean);
}

/** Le jour et la nuit du vol, en une ligne (daylight.js flightLight) : de jour, de nuit, ou l'heure de chaque changement puis le temps de nuit. */
function lightLine(f, h) {
  if (!f.changes.length) return h.tt(f.depNight ? TX.allNight : TX.allDay);
  return [...f.changes.map(c => h.tt(c.to === 'night' ? TX.toNight : TX.toDay, {
    t: h.hhmmZ(c.t).replace('Z', '')
  })), h.tt(TX.nightTime, {
    d: fmtDur(f.nightMin) // une durée en mots d'unités (« 47 min », « 1 h 05 ») : jamais la forme d'une heure à côté d'une heure
  })].join(' · ');
}

/** Les heures (UTC) : le bloc, le décollage (bloc + roulage), l'atterrissage ; puis le soleil au départ et à l'arrivée et le jour et la nuit du
 *  vol (d.light, calculés : aucune source), absents sans position. L'autonomie n'a pas de source (autonomy.js compare des quantités, il ne
 *  donne aucune durée) : elle n'est pas dite. */
export function hoursOf(d, h) {
  const c = d.clock;
  if (!c) return null;
  const rows = [{
      k: h.tt(TX.hBlock),
      v: h.hhmmZ(c.blockOff).replace('Z', '')
    }, {
      k: h.tt(TX.hTakeoff),
      v: h.hhmmZ(c.takeoff).replace('Z', '')
    }, {
      k: h.tt(TX.hLanding),
      v: h.hhmmZ(c.landing).replace('Z', '')
    }],
    L = d.light,
    E = d.endurance;
  // l'autonomie : la durée en mots d'unités, puis l'heure jusqu'à laquelle le carburant tient (depuis le décollage) ; vent inconnu : la borne
  // prudente, dite avec les mots des repères. En moitiés insécables, comme le soleil : dans la cellule étroite à côté du libellé (95 px à
  // 1280) la valeur tombait sur quatre lignes.
  if (E) {
    const halves = [h.tt(TX.hUntil, {
      d: fmtDur(E.min),
      t: h.hhmmZ(c.takeoff + E.min * 60).replace('Z', '')
    }), E.range ? h.tt(PVT.TEXTS.repLow) : ''].filter(Boolean);
    rows.push({
      k: h.tt(TX.hEndurance),
      v: halves.join(' · '),
      halves
    });
  }
  for (const side of ['dep', 'arr']) {
    const x = L?.[side];
    if (x?.day) rows.push({
      k: h.tt(TX.sunAt, {
        id: x.id
      }),
      v: sunHalves(x.day, h).join(' · '),
      halves: sunHalves(x.day, h)
    });
  }
  if (L?.flight) rows.push({
    k: h.tt(TX.dayNight),
    v: lightLine(L.flight, h)
  });
  return {
    rows
  };
}

/** Le plan de navigation : les lignes de nav_plan.js (point, route magnétique, NM, heure, carburant, à bord) ; absent sans lignes. */
// la MORA de chaque ligne du plan : auto_limits.js navMora, la même pour la Carte (nav_view.js) ; exportée ici aussi (F512 la lit de brief.js)
export {
  navMora
};

function navOf(d, h) {
  const rows = d.nav?.rows;
  if (!Array.isArray(rows) || !rows.length || !d.clock) return null;
  const u = d.unit,
    t0 = d.clock.takeoff,
    mora = navMora(rows, d.terrain, h);
  return {
    rows: rows.map((r, i) => ({
      to: r.to,
      cells: [isNum(r.magDeg) ? `${String(Math.round(r.magDeg) % 360).padStart(3, '0')}°` : '—', isNum(r.legNm) ? h.distNum(r.legNm) : '—',
        isNum(r.cum) ? h.hhmmZ(t0 + r.cum * 60).replace('Z', '') : '—', isNum(r.fuel) ? h.fuelNum(r.fuel, u) : '—', isNum(r
          .remaining) ? h.fuelNum(r.remaining,
          u) : '—', mora[i] ?? '—'
      ]
    }))
  };
}

/** Cartes et aides : les liens que la carte des procédures affiche déjà (rien de composé ici), les aides de la route (aids.js). */
function chartsOf(d, h) {
  const links = [];
  for (const side of ['dep', 'arr']) {
    const p = d.procs?.[side];
    for (const c of p?.charts || []) links.push({
      url: c.url,
      label: `${p.icao} ${h.tt(TX.chartKinds[c.kind] || TX.chartKinds.ALL)}${c.name && c.kind !== 'ALL' && c.kind !== 'RWY' ? ` ${c.name}` : ''}`
    });
  }
  const aids = (d.aids || []).map(a => `${a.id} ${a.kind} ${a.freq}`).join(' · ');
  return {
    links,
    aids: aids ? h.tt(TX.aids, {
      l: aids
    }) : ''
  };
}

/** Le brief entier (voir l'en-tête). parts : les noms des parties présentes, dans l'ordre de la maquette. */
export function buildBrief(d, h) {
  const m = {
    at: d.now,
    head: headOf(d, h),
    unread: unreadOf(d, h),
    points: pointsOf(d, h),
    fuel: fuelOf(d, h),
    mass: massOf(d, h),
    wx: wxOf(d, h),
    route: routeOf(d, h),
    hours: hoursOf(d, h),
    nav: navOf(d, h),
    charts: chartsOf(d, h),
    foot: h.tt(TX.foot, {
      t: h.hhmmZ(d.now / 1000)
    })
  };
  m.parts = ['head', 'unread', 'points', ...['fuel', 'mass', 'wx', 'route', 'hours', 'nav'].filter(k => m[k]), 'charts', 'foot'];
  return m;
}
