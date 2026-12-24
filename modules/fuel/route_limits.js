// V3 fuel — « Ce que le contrôle ne couvre pas » (V3 § 10.31, le contrat du contrôle : « aucune incompatibilité » ne vaut que pour ce
// qui est contrôlé) : la phrase du moteur, ses domaines hors contrôle et les règles du RAD qui citent un terrain du vol, repliés. Sorti de
// module.js (règle « on extrait ce qu'on touche », SOG-0669), sans changer le comportement. Ce fichier ne lit ni n'écrit rien.
//
// API : limitsHtml(n, h) → le HTML du pli (« » sans rien à dire, sauf la ligne des performances par défaut) ; n : la réponse normalisée
//   (route_engine.js normalize : limitation, gaps, rad) ; h = { tt(rangée, valeurs), esc, TX (les textes de module.js : rLimits), ROWS
//   (route_reasons.js : terrainRules, terrainRules1, more), perfDefault() (la ligne des performances par défaut de module.js) }. Tout ce
//   qui vient du moteur ou du RAD est échappé (esc). SOG-0669 : h.states() (la table des préfixes OACI d'aerodb, null tant qu'elle n'est pas
//   lue) nomme les États du sens des voies ; TX : ses textes, quatre langues. SOG-0735 (2) : en tête du pli, « Voies et points
//   périmés : … » (stale_line.js, d'après les raisons stale_cycle des itinéraires n.plans ; h.lang(), h.zones()). SOG-0788 : la
//   `limitation` et les `gaps` (des textes du moteur sans code) avec la mention de leur langue (route_reasons.js engineText).

import {
  stateName,
  engineText,
  engineMention
} from './route_reasons.js';
import {
  staleLine
} from './stale_line.js'; // SOG-0735 (2) : « Voies et points périmés », en tête du pli
import {
  fold
} from '../../frame/lib/fold.js'; // SOG-0718 : le pli commun de la suite

export const TX = {
  // SOG-0735 (2), choix (c) de l'ergonome : le pli reste fermé, son TITRE dit le fait quand il contient « Voies et points périmés »
  staleTitle: ['{t} · données périmées', '{t} · out-of-date data', '{t} · veraltete Daten', '{t} · datos desactualizados'],
  // SOG-0669 (l'ergonome, 26/11) : le sens des voies, par État — vérifié où la base l'a, inconnu ailleurs ; la partie « Inconnu » ne
  // s'écrit que s'il y en a ; les limites de vitesse ont leur propre ligne (celle du moteur)
  // les phrases arrêtées par l'ergonome (26/11) : sans préposition (les États en liste), un point-virgule avant la conséquence
  dirAll: ['Sens des voies vérifié sur toute la route.', 'Airway direction checked along the whole route.',
    'Richtung der Luftstraßen auf der ganzen Route geprüft.', 'Sentido de las aerovías verificado en toda la ruta.'
  ],
  dirBoth: ['Sens des voies vérifié : {k}. Inconnu : {u} ; une voie peut y être prise à contresens.',
    'Airway direction checked: {k}. Unknown: {u}; an airway may be flown the wrong way there.',
    'Richtung der Luftstraßen geprüft: {k}. Unbekannt: {u}; eine Luftstraße kann dort in Gegenrichtung beflogen werden.',
    'Sentido de las aerovías verificado: {k}. Desconocido: {u}; una aerovía puede tomarse allí en sentido contrario.'
  ],
  dirNone: ['Sens des voies inconnu : {u} ; une voie peut y être prise à contresens.',
    'Airway direction unknown: {u}; an airway may be flown the wrong way there.',
    'Richtung der Luftstraßen unbekannt: {u}; eine Luftstraße kann dort in Gegenrichtung beflogen werden.',
    'Sentido de las aerovías desconocido: {u}; una aerovía puede tomarse allí en sentido contrario.'
  ],
  // SOG-0748 (l'ergonome) : un État dont le sens vient du réseau X-Plane local n'est JAMAIS dit « vérifié » — « Sens des voies vérifié :
  // {k}. Repris d’X-Plane : {x}. Inconnu : {u} ; une voie peut y être prise à contresens. », chaque partie seulement si sa liste n'est pas
  // vide ; la phrase entière, les noms d'État compris, dans la langue de l'écran (une langue par phrase)
  dirHead: ['Sens des voies', 'Airway direction', 'Richtung der Luftstraßen', 'Sentido de las aerovías'],
  dirK: ['vérifié : {l}', 'verified: {l}', 'geprüft: {l}', 'verificado: {l}'],
  dirX: ['repris d’X-Plane : {l}', 'taken from X-Plane: {l}', 'aus X-Plane übernommen: {l}', 'tomado de X-Plane: {l}'],
  dirU: ['inconnu : {l} ; une voie peut y être prise à contresens',
    'unknown: {l}; an airway may be flown the wrong way there',
    'unbekannt: {l}; eine Luftstraße kann dort entgegen ihrer Richtung beflogen werden',
    'desconocido: {l}; una aerovía puede recorrerse allí en sentido contrario'
  ]
};

/** SOG-0669 : des États (préfixes OACI) relus — deux à quatre signes, chacun une fois, quarante au plus (la copie gardée sur l'appareil
 *  passe aussi par ici). */
const statesOf = list => [...new Set((Array.isArray(list) ? list : []).filter(x => typeof x === 'string' && /^[A-Z0-9]{2,4}$/.test(x)))]
  .slice(0, 40);

/** Une ligne des domaines hors contrôle : le nom et la phrase du moteur ; SOG-0669 : le sens des voies, écrit ici dans la langue de
 *  l'écran, les États nommés d'après la table d'aerodb (un préfixe hors d'elle : son code). */
function gapHtml(g, h) {
  if (g?.code === 'direction') {
    const k = statesOf(g.known),
      x = statesOf(g.fallback),
      u = statesOf(g.unknown),
      names = typeof h.states === 'function' ? h.states() : null,
      say = (l, t = h.tt) => l.map(p => stateName(p, t, names)).join(', ');
    if (!k.length && !x.length && !u.length) return '';
    if (x.length) { // SOG-0748 : un sens repris d'X-Plane — la phrase par parties, dans la langue de l'écran (ses noms d'État aussi)
      const fr = (row, v) => h.tt(row, v), // la dette SOG-0680 soldée : la langue de l'écran, noms d'État compris
        parts = [
          [TX.dirK, k],
          [TX.dirX, x],
          [TX.dirU, u]
        ].filter(([, l]) => l.length).map(([row, l]) => fr(row, {
          l: say(l, fr)
        }));
      return `<p class="f-muted" data-gapdir>${h.esc(`${fr(TX.dirHead)} ${parts.map((p, i) => i ? p[0].toUpperCase() + p.slice(1) : p)
        .join('. ')}.`)}</p>`;
    }
    return `<p class="f-muted" data-gapdir>${h.esc(h.tt(!u.length ? TX.dirAll : k.length ? TX.dirBoth : TX.dirNone, {
      k: say(k),
      u: say(u)
    }))}</p>`;
  }
  // SOG-0788 : un domaine hors contrôle du moteur, sans code : la mention de langue d'abord (engineText), son nom en gras
  const head = engineMention(h.tt, h.lang());
  return g?.name ? `<p class="f-muted">${head ? `${h.esc(head)} ` : ''}<b>${h.esc(g.name)}</b> ${h.esc(g.reason)}</p>` : '';
}

/** Ce que le contrôle ne couvre pas (le contrat le demande : « aucune incompatibilité » ne vaut que pour ce qui est contrôlé) : la phrase
 *  du moteur et ses domaines hors contrôle, repliés. */
export const limitsHtml = (n, h, st = staleLine(n.plans, h)) => h.perfDefault() + (st || n.limitation || n.gaps.length || n.rad ? fold({
  cls: 'fu-rlimits',
  attrs: {
    'data-rlimits': true
  },
  title: st ? h.tt(TX.staleTitle, {
    t: h.tt(h.TX.rLimits)
  }) : h.tt(h.TX.rLimits),
  sumCls: st ? 'f-warn' : 'f-muted',
  body: `${st ? `<p class="f-warn" data-gapstale>${h.esc(st)}</p>` : ''}${n.limitation ? `<p class="f-muted">${h.esc(engineText(n.limitation, h.tt, h.lang()))}</p>` : ''}${n.gaps.map(g => gapHtml(g, h)).join('')}${terrainHtml(n.rad?.terrain_rules, h)}${n.rad ? '<div data-radlist></div>' : ''}`
}) : '');
/** SOG-0539 (l'ergonome) : les règles du RAD qui citent un terrain du vol et un espace non lu — un fait du VOL, hors de tout verdict : une
 *  fois par écran, dans « Ce que le contrôle ne couvre pas » (liste et « Contrôler »), le départ d'abord, aucune ligne à 0 ; chaque ligne
 *  est un repli (le chevron seul) qui s'ouvre sur ses références à la suite (esc : elles viennent du RAD), 40 au plus, « et N autres » à
 *  la fin. */
function terrainHtml(list, h) {
  return (Array.isArray(list) ? list : []).filter(x => x.total > 0).map(x => fold({
    cls: 'fu-faultmore fu-rterrain',
    attrs: {
      'data-terrainrules': true,
      'data-role': x.role
    },
    title: h.tt(x.total === 1 ? h.ROWS.terrainRules1 : h.ROWS.terrainRules, {
      ad: x.ad,
      n: x.total
    }),
    body: `<p class="f-muted" data-terrainrefs>${h.esc(x.rules.slice(0, 40).join(', '))}${x.total > 40 ? ` <span data-terrainmore>${h.esc(h.tt(h.ROWS.more, { n: x.total - 40 }))}</span>` : ''}</p>`
  })).join('');
}
