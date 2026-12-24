// V3 fuel — les lignes dites sous le champ de la route après chaque lecture du texte (V3 § 10.31) : une voie écrite que la base ne
// relie pas (tronçon direct, SOG-0354), les points non reconnus, les points lointains, les homonymes et les sauts (SOG-0142 : jamais
// corrigés en silence). Sorti de resolveRoute de module.js (règle « on extrait ce qu'on touche », SOG-0679), sans changer le comportement.
// Ce fichier ne lit ni n'écrit rien : il écrit ces lignes dans l'écran qu'on lui donne.
//
// API : awyPaint(body, badAirways, h) ; notesPaint(body, { unresolved, unread, far, homonyms, jumps }, h) → le texte des points non reconnus
//   (h.setLine(clé, ligne) et h.lineOf(clé) : les lignes typées du groupe Route, SOG-0924 temps 1)
//   (« » sans eux) ; h = { tt(rangée, valeurs) (la traduction du module), TX (les textes de module.js : awyBad, unresolved, farPt,
//   homonyms, jump), esc (l'échappement de module.js), lang() (la langue du montage, pour les nombres) }.
//   jumpLines(jumps, text, h) : SOG-0735 (c), « Route à examiner : … » pour chaque saut de la DERNIÈRE lecture (jumps = { text, list },
//   gardé par module.js) quand elle est celle du texte de route courant ; [] sinon — la notification de la copie (la copie reste
//   possible : SOG-0532, SOG-0529 ; à l'écran, le saut n'est dit qu'une fois, sous la route : SOG-0735 (1)) ; TX.jumpReview, français
//   seul (dette SOG-0680).
//   readingLines(reading, flightFt, h) → { rrules, rsteps, rspeeds, rstays, rhead, rnotund, runplaced } : SOG-0679, les lignes typées
//   de la lecture en clair de la route (SOG-0924 : les règles et les paliers des faits, ce qui n'est pas appliqué, « Non compris » et
//   les points non situés des réserves ; null : la ligne n'a pas lieu d'être ; data-rl garde le nom de chaque ligne) (reading de
//   frame/lib/route_model.js, flightFt : le niveau du devis) — règles de vol, paliers, vitesses et montées en croisière, niveau de tête,
//   « Non compris », points non situés ; TX : ses textes, quatre langues (les lignes ajoutées depuis le 26/11 : français seul). Les noms viennent du texte du pilote ou du vol : textContent, esc.

import {
  formatLevel
} from '../../frame/lib/route_text.js';
import {
  said,
  saidHtml
} from './plan_lines.js';
import {
  flightRules
} from '../../frame/lib/route_model.js';

/** SOG-0354 (l'ergonome : « une notification passe, une ligne reste ») : une voie écrite que la base ne relie pas, tronçon direct, dite
 *  par une ligne fixe en sourdine sous la route, comme celle des routes NAT ; elle suit chaque lecture du texte (douze voies au plus). */
export function awyPaint(body, badAirways, h) {
  const bad = [...new Set((badAirways || []).map(x => x.w))].slice(0, 12).map(w => h.tt(h.TX.awyBad, {
    w
  })).join(' · ');
  if (body) h.setLine('awywarn', said('check', bad));
}

/** Les points non reconnus sur leur ligne, puis (SOG-0142) les points lointains, les homonymes et les sauts, dits sous la route ;
 *  rend le texte des points non reconnus (l'appelant le reprend pour la zone d'un point inconnu). */
export function notesPaint(body, {
  unresolved = [],
  unread = [],
  far = [],
  homonyms = [],
  jumps = []
}, h) {
  // 14 déc. 2026 : « inconnus » et « non vérifiés » (base non lue) se disent à part, sur la même ligne
  const ut = [unresolved.length ? h.tt(h.TX.unresolved, {
    l: unresolved.join(', ')
  }) : '', unread.length ? h.tt(h.TX.unreadPts, {
    l: unread.join(', ')
  }) : ''].filter(Boolean).join(' · ');
  if (!body) return ut;
  if ((h.lineOf('unres')?.text || '') !== ut) h.setLine('unres', said('reserve', ut));
  const rw = [...far.map(x => h.tt(h.TX.farPt, {
    ...x,
    nm: x.nm.toLocaleString(h.lang())
  })), ...homonyms.map(x => h.tt(h.TX.homonyms, x)), ...jumps.map(j => h.tt(h.TX.jump, {
    ...j,
    nm: j.nm.toLocaleString(h.lang())
  }))].map(x => `<span data-rw>${h.esc(x)}</span>`).join('<br>');
  h.setLine('rwarn', saidHtml('reserve', rw));
  return ut;
}

/** SOG-0735 (c) : les phrases « Route à examiner » des sauts de plus de JUMP_NM de la dernière lecture, si elle est celle du texte `text` ;
 *  trois au plus (la ligne du pli et la notification restent courtes). */
export function jumpLines(jumps, text, h) {
  if (!jumps || jumps.text !== String(text || '') || !Array.isArray(jumps.list)) return [];
  return jumps.list.slice(0, 3).map(j => h.tt(TX.jumpReview, {
    a: j.a,
    b: j.b,
    nm: Number(j.nm).toLocaleString(h.lang())
  }));
}

export const TX = {
  // SOG-0735 (c) (le relais, choix (A) : SOG-0532, SOG-0529) : un saut de plus de JUMP_NM rend la route « à examiner », dit par la copie
  jumpReview: ['Route à examiner : {a} → {b}, {nm} NM d’un point au suivant.',
    'Route to review: {a} → {b}, {nm} NM from one point to the next.',
    'Route zu prüfen: {a} → {b}, {nm} NM von einem Punkt zum nächsten.',
    'Ruta por revisar: {a} → {b}, {nm} NM de un punto al siguiente.'
  ],
  // SOG-0679 (l'ergonome, 26/11) : la lecture en clair de la route, sous son champ ; chaque ligne quand elle a lieu d'être
  rules: ['Règles de vol : {l} — {s}.', 'Flight rules: {l} — {s}.', 'Flugregeln: {l} — {s}.', 'Reglas de vuelo: {l} — {s}.'],
  ruleUntil: ['{r} jusqu’à {p}', '{r} up to {p}', '{r} bis {p}', '{r} hasta {p}'],
  ruleFromTo: ['{r} de {a} à {b}', '{r} from {a} to {b}', '{r} von {a} bis {b}', '{r} de {a} a {b}'],
  ruleThen: ['puis {r}', 'then {r}', 'danach {r}', 'después {r}'],
  steps: ['Niveaux écrits aux points : appliqués comme paliers.', 'Levels written at points: applied as steps.',
    'An Punkten geschriebene Flughöhen: als Stufen angewendet.', 'Niveles escritos en los puntos: aplicados como escalones.'
  ],
  speeds: ['Non appliqué au devis : les vitesses écrites dans la route.', 'Not applied to the quote: the speeds written in the route.',
    'Nicht in die Berechnung übernommen: die in der Route geschriebenen Geschwindigkeiten.',
    'No aplicado al presupuesto: las velocidades escritas en la ruta.'
  ],
  head: ['Niveau en tête de la route ({a}) non appliqué : le devis garde le niveau du vol ({b}).',
    'Level at the head of the route ({a}) not applied: the quote keeps the flight level ({b}).',
    'Flughöhe am Anfang der Route ({a}) nicht übernommen: die Berechnung behält die Flughöhe des Flugs ({b}).',
    'Nivel al inicio de la ruta ({a}) no aplicado: el presupuesto mantiene el nivel del vuelo ({b}).'
  ],
  // SOG-0679 (l'ergonome, 27/11) : la ligne des vitesses se compose avec les montées en croisière « C/… » (une forme valide, non
  // appliquée) ; le pluriel écrit en clair ; français seul (SOG-0680)
  climbOne: ['Non appliqué au devis : la montée en croisière écrite dans la route.',
    'Not applied to the quote: the cruise climb written in the route.',
    'Nicht in die Berechnung übernommen: der in der Route eingetragene Steigflug im Reiseflug.',
    'No aplicado al cálculo: el ascenso en crucero escrito en la ruta.'
  ],
  climbMany: ['Non appliqué au devis : les montées en croisière écrites dans la route.',
    'Not applied to the quote: the cruise climbs written in the route.',
    'Nicht in die Berechnung übernommen: die in der Route eingetragenen Steigflüge im Reiseflug.',
    'No aplicado al cálculo: los ascensos en crucero escritos en la ruta.'
  ],
  speedsClimbOne: ['Non appliqué au devis : les vitesses et la montée en croisière écrites dans la route.',
    'Not applied to the quote: the speeds and the cruise climb written in the route.',
    'Nicht in die Berechnung übernommen: die in der Route eingetragenen Geschwindigkeiten und der Steigflug im Reiseflug.',
    'No aplicado al cálculo: las velocidades y el ascenso en crucero escritos en la ruta.'
  ],
  speedsClimbMany: ['Non appliqué au devis : les vitesses et les montées en croisière écrites dans la route.',
    'Not applied to the quote: the speeds and the cruise climbs written in the route.',
    'Nicht in die Berechnung übernommen: die in der Route eingetragenen Geschwindigkeiten und Steigflüge im Reiseflug.',
    'No aplicado al cálculo: las velocidades y los ascensos en crucero escritos en la ruta.'
  ],
  // SOG-0679 (addendum, le relais) : un arrêt écrit dans la route n'est pas compté dans le temps du devis ; français seul (SOG-0680)
  stays: ['Non appliqué au devis : la durée des arrêts écrits dans la route (STAY).',
    'Not applied to the quote: the duration of the stops written in the route (STAY).',
    'Nicht in die Berechnung übernommen: die in der Route eingetragene Dauer der Aufenthalte (STAY).',
    'No aplicado al cálculo: la duración de las paradas escritas en la ruta (STAY).'
  ],
  notUnderstood: ['Non compris : {l}.', 'Not understood: {l}.', 'Nicht verstanden: {l}.', 'No comprendido: {l}.'],
  unplaced: ['Point non situé : {w} (relèvement et distance) : il n’est pas dans le tracé ni dans le devis.',
    'Point not located: {w} (bearing and distance): it is neither in the track nor in the quote.',
    'Punkt nicht verortet: {w} (Peilung und Entfernung): er ist weder im Streckenverlauf noch in der Berechnung.',
    'Punto no situado: {w} (marcación y distancia): no está en el trazado ni en el presupuesto.'
  ]
};

/** SOG-0679 : les mots d'une liste lue du texte, chacun une fois, tels qu'écrits, douze au plus. */
const wordsOf = list => [...new Set((Array.isArray(list) ? list : []).map(w => String(w ?? '')).filter(Boolean))].slice(0, 12);

/** alpha 7 (l'ergonome, 18 déc. 2026) : la lettre de la règle de vol lue dans le texte (I, V, Y, Z ; SOG-0679) écrite dans la route du vol, route.rules, pour la Carte
 *  (sa vue auto s'ouvre en VFR pour un vol qui a une partie VFR) ; sans « VFR » ni « IFR » écrit, aucune lettre : le vol se lit comme avant. Rend la lecture avec le
 *  départ et l'arrivée de la route, celle que readingLines attend. */
export function withRules(route, reading) {
  const R = {
      ...(reading && typeof reading === 'object' ? reading : {}),
      dep: route.dep,
      arr: route.arr
    },
    rule = flightRules(R.rules, R)?.letter;
  if (rule) route.rules = rule;
  else delete route.rules;
  return R;
}
/** SOG-0679 (l'ergonome, 26/11) : la lecture en clair de la route sous son champ ([data-rread]), dans l'ordre de l'ergonome — la règle
 *  de vol déduite et sa lettre, les niveaux tenus en paliers, les vitesses non appliquées, le niveau de tête quand il diffère de celui
 *  du devis (flightFt), puis en avertissement « Non compris » et chaque point par relèvement et distance ; une ligne n'est écrite que
 *  quand elle a lieu d'être, le bloc caché sans aucune. reading : celui de frame/lib/route_model.js ; les mots y sont écrits en texte. */
export function readingLines(reading, flightFt, h) {
  const R = reading && typeof reading === 'object' ? reading : {},
    out = {},
    line = (k, kind, text) => out[`r${k}`] = said(kind, text, {
      attrs: {
        'data-rl': k
      }
    }),
    fr = flightRules(R.rules, {
      dep: R.dep,
      arr: R.arr
    });
  if (fr) {
    const c = fr.changes,
      segs = !c.length ? [fr.start] : [h.tt(TX.ruleUntil, {
        r: fr.start,
        p: c[0].at
      }), ...c.slice(1).map((x, i) => h.tt(TX.ruleFromTo, {
        r: c[i].rule,
        a: c[i].at,
        b: x.at
      })), h.tt(TX.ruleThen, {
        r: c.at(-1).rule
      })];
    line('rules', 'fact', h.tt(TX.rules, {
      l: fr.letter,
      s: segs.join(', ')
    }));
  }
  if (R.steps) line('steps', 'fact', h.tt(TX.steps));
  // SOG-0679 (l'ergonome, 27/11) : UNE ligne pour ce qui n'est pas appliqué de la route — les vitesses, les montées en croisière, ou les deux
  const sp = Array.isArray(R.speeds) && R.speeds.length > 0,
    nc = Array.isArray(R.climbs) ? R.climbs.length : 0,
    spRow = nc ? sp ? nc > 1 ? TX.speedsClimbMany : TX.speedsClimbOne : nc > 1 ? TX.climbMany : TX.climbOne : sp ? TX.speeds : null;
  if (spRow) line('speeds', 'reserve', h.tt(spRow));
  if (Array.isArray(R.stays) && R.stays.length) line('stays', 'reserve', h.tt(TX.stays));
  if (+R.headLevel > 0 && +flightFt > 0 && Math.round(+R.headLevel / 100) !== Math.round(+flightFt / 100)) line('head', 'reserve', h.tt(TX
    .head, {
      a: formatLevel(+R.headLevel),
      b: formatLevel(+flightFt)
    }));
  const nu = wordsOf(R.notUnderstood);
  if (nu.length) line('notund', 'reserve', h.tt(TX.notUnderstood, {
    l: nu.join(', ')
  }));
  out.runplaced = saidHtml('reserve', wordsOf(R.unplaced).map(w => `<span>${h.esc(h.tt(TX.unplaced, { w }))}</span>`).join('<br>'), {
    attrs: {
      'data-rl': 'unplaced'
    }
  });
  for (const k of ['rules', 'steps', 'speeds', 'stays', 'head', 'notund']) out[`r${k}`] ??= null;
  return out;
}
