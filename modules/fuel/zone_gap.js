// V3 fuel — « zone manquante » (SOG-0142, SOG-0143) : partout où une zone de la base manque dans le chemin du pilote (un point de route
// inconnu, un terrain sans procédures), la même ligne en trois temps — ce qui manque (l'état de la zone), le geste (Données, la zone
// nommée), et les replis externes du poste dits tels (Little Navmap si ses bases sont sur ce poste, Navigraph, ChartFox : des liens ou un
// nom, jamais de données copiées). Trois éléments au plus (règle 13).
//
// API :
//   STATES : les états qui font une ligne — absent (zone non installée), stale (installée, fichier du cycle absent : à reconstruire),
//     empty (installée, sa source ne porte ni points ni voies) ; ok (la zone est là) n'en fait pas.
//   zoneHref(id) → l'adresse de Données sur la zone (application Maintenance ; la clé zone est lue par l'écran Données).
//   zoneAt(zones, p) → la zone d'une position (le plus petit cadre qui la contient, sinon le plus proche) ; null sans zones.
//   keptOf(data, cycle) → Promise<kept | null> : SOG-0739, le dernier état par zone gardé sur l'appareil par Données
//     (cache/data/status-last.json, lu par ../data/status_kept.js, entrée NON FIABLE) ; `cycle` : le cycle AIRAC en vigueur « AAAA-MM-JJ »
//     (par défaut celui d'AeroDB) — gardé sous un autre cycle, il ne dit rien ; null sans fichier lisible.
//   zoneState(aerodb, z, p, kept) → Promise<'absent' | 'stale' | 'empty' | 'ok'> : pas publiée ; « à reconstruire » seulement si l'état
//     gardé (keptOf) le dit, comme Données le montre (SOG-0739 : plus jamais déduit des cycles publiés, aveugle au rythme de la source) —
//     sans état connu, rien n'est dit du cycle ; aucun point publié à 60 NM de p.
//   gapOf(aerodb, p, lang, zones, kept) → Promise<{ id, name, state } | null> : la zone d'une position et son état.
//   stateText(gap, tt) → la phrase de l'état ; gapHtml(gap, { tt, esc, icao, lnm }) → la ligne en trois temps ('' pour ok).
//   READABLE : les motifs d'un État dont les procédures se lisent à la demande (eAIP du SIA, EAD Basic) — le bouton de lecture dit
//     « Lire à la demande » ; procHtml(state, { tt, esc, icao, lnm, lang }) → pour un État dont les procédures ne se lisent pas (tables en
//     images, étiquettes seules, points, texte, VFR seulement, aucune : SOG-0157), son motif tel que Données le dit et les replis externes ;
//     '' pour un État lisible ou détenu.

import {
  zoneAt,
  isIcaoAlpha
} from '../../frame/lib/ad_field.js'; // la zone d'une position, sortie avec le champ de terrain (SOG-0465)
import {
  keptStatus,
  keptZoneState,
  STATUS_LAST
} from '../data/status_kept.js'; // SOG-0739 : l'état gardé par Données, lu par le petit fichier commun (jamais modules/data entier)
export {
  zoneAt
};
export const STATES = ['absent', 'stale', 'empty'];
export const TX = {
  absent: ['{z} : base non installée', '{z}: database not installed', '{z}: Datenbank nicht installiert', '{z}: base no instalada'],
  stale: ['{z} : base installée, fichier du cycle absent — à reconstruire',
    '{z}: database installed, the cycle’s file missing — to rebuild',
    '{z}: Datenbank installiert, Datei des Zyklus fehlt — neu aufzubauen',
    '{z}: base instalada, falta el archivo del ciclo — por reconstruir'
  ],
  empty: ['{z} : base installée, mais sa source ne porte ni points ni voies',
    '{z}: database installed, but its source carries no points or airways',
    '{z}: Datenbank installiert, aber ihre Quelle enthält weder Punkte noch Luftstraßen',
    '{z}: base instalada, pero su fuente no tiene puntos ni aerovías'
  ],
  add: ['Ajouter {z}', 'Add {z}', '{z} hinzufügen', 'Añadir {z}'],
  update: ['Mettre à jour {z}', 'Update {z}', '{z} aktualisieren', 'Actualizar {z}'],
  elsewhere: ['Ailleurs :', 'Elsewhere:', 'Anderswo:', 'En otro sitio:'],
  lnm: ['Little Navmap sur ce poste', 'Little Navmap on this computer', 'Little Navmap auf diesem Rechner',
    'Little Navmap en este equipo'
  ]
};

export const READABLE = ['sia', 'ead'];
/** Les motifs qui laissent la lecture possible (lisible à la demande, détenu, lu en partie, non relevé) : le bouton de lecture reste. */
export const KEEP_READ = ['sia', 'ead', 'held', 'partial', 'unknown'];

export const zoneHref = id => `?app=maintenance#data?zone=${encodeURIComponent(id)}`;

/** SOG-0739 : l'état gardé sur l'appareil (voir l'en-tête). Carburant n'attend pas de réponse du lanceur : un état gardé depuis moins de
 *  deux minutes est la dernière lecture complète, celle que Données montre alors — il compte (l'instant passé est sans fin) ; un
 *  autre cycle AIRAC que celui de l'écriture : rien (keptStatus). */
export async function keptOf(data, cycle = window.AeroDB?.airacCycles?.(1)?.[0]) {
  const file = await Promise.resolve().then(() => data?.get?.(STATUS_LAST)).catch(() => null);
  return keptStatus(file, Infinity, cycle);
}

/** L'état d'une zone pour une position qu'elle devrait porter (voir l'en-tête) ; `kept` : celui de keptOf, null sans état connu. */
export async function zoneState(aerodb, z, p, kept = null) {
  if (!z.published) return 'absent';
  if (keptZoneState(kept, z.id) === 'stale') return 'stale'; // Données la dit « à reconstruire »
  const near = await Promise.resolve().then(() => aerodb.points({
    lat: +p.lat,
    lon: +p.lon,
    radiusNm: 60
  })).catch(() => null);
  return Array.isArray(near) && !near.length ? 'empty' : 'ok';
}

/** La zone d'une position et son état (voir l'en-tête) ; null sans zones ou sans position. */
export async function gapOf(aerodb, p, lang = 'fr', zones = null, kept = null) {
  const list = zones || await Promise.resolve().then(() => aerodb?.zones?.()).catch(() => null),
    z = Array.isArray(list) ? zoneAt(list, p) : null;
  if (!z) return null;
  const i = Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(lang));
  return {
    id: z.id,
    name: z.names?.[i] || z.id,
    state: await zoneState(aerodb, z, p, kept)
  };
}

/** La phrase de l'état d'une zone ; '' pour ok. */
export const stateText = (g, tt) => STATES.includes(g?.state) ? tt(TX[g.state], {
  z: g.name
}) : '';

/** La ligne en trois temps (voir l'en-tête) : ce qui manque, le geste (Ajouter ou Mettre à jour : Données sur la zone ; rien pour une
 *  source sans points ni voies), les replis externes ; '' pour une zone qui est là. `icao` : le terrain concerné (les cartes de Navigraph
 *  et de ChartFox s'ouvrent sur lui) ; `lnm` : les bases de Little Navmap sont sur ce poste (le lanceur le dit). */
export function gapHtml(g, {
  tt,
  esc,
  icao = '',
  lnm = false
}) {
  if (!STATES.includes(g?.state)) return '';
  const code = isIcaoAlpha(String(icao || '')) ? String(icao) : '',
    ext = a => `<a href="${esc(a[1])}" target="_blank" rel="noopener noreferrer" data-ext="${esc(a[0])}">${esc(a[0])}</a>`,
    outs = [lnm ? `<span data-ext="lnm">${esc(tt(TX.lnm))}</span>` : '', ext(['Navigraph', code ? `https://charts.navigraph.com/airport/${code}` : 'https://charts.navigraph.com/']),
      ext(['ChartFox', code ? `https://chartfox.org/${code}` : 'https://chartfox.org/'])
    ].filter(Boolean),
    gesture = g.state === 'absent' || g.state === 'stale' ? `<a class="fu-linkbtn" data-zonelink href="${esc(zoneHref(g.id))}">${esc(tt(g.state === 'absent' ? TX.add : TX.update, { z: g.name }))}</a>` : '';
  return `<div class="fu-zonegap" data-zonegap="${esc(g.id)}" data-zstate="${esc(g.state)}"><span class="f-warn" data-gapwhat>${esc(stateText(g, tt))}</span>${gesture}<span class="f-muted" data-gapelse>${esc(tt(TX.elsewhere))} ${outs.join(' · ')}</span></div>`;
}

/** La ligne des procédures d'un État qui ne se lisent pas (voir l'en-tête) : « Espagne : Étiquettes seules, sans table », puis les replis
 *  externes ; '' pour un État lisible, détenu ou inconnu. `state` : une entrée de aerodb.coverageByState() { reason, label, names }. */
export function procHtml(state, {
  tt,
  esc,
  icao = '',
  lnm = false,
  lang = 'fr'
}) {
  if (!state || KEEP_READ.includes(state.reason)) return '';
  const i = Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(lang)),
    code = isIcaoAlpha(String(icao || '')) ? String(icao) : '',
    ext = a => `<a href="${esc(a[1])}" target="_blank" rel="noopener noreferrer" data-ext="${esc(a[0])}">${esc(a[0])}</a>`,
    outs = [lnm ? `<span data-ext="lnm">${esc(tt(TX.lnm))}</span>` : '', ext(['Navigraph', code ? `https://charts.navigraph.com/airport/${code}` : 'https://charts.navigraph.com/']),
      ext(['ChartFox', code ? `https://chartfox.org/${code}` : 'https://chartfox.org/'])
    ].filter(Boolean),
    what = [state.names?.[i], state.label?.[i] || state.reason].filter(Boolean).join(' : ');
  return `<div class="fu-zonegap" data-procgap="${esc(code.slice(0, 2))}" data-preason="${esc(state.reason)}"><span class="f-warn" data-gapwhat>${esc(what)}</span><span class="f-muted" data-gapelse>${esc(tt(TX.elsewhere))} ${outs.join(' · ')}</span></div>`;
}
