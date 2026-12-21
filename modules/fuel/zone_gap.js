// V3 fuel — « zone manquante » (SOG-0142, SOG-0143) : partout où une zone de la base manque dans le chemin du pilote (un point de route
// inconnu, un terrain sans procédures), la même ligne en trois temps — ce qui manque (l'état de la zone), le geste (Données, la zone
// nommée), et les replis externes du poste dits tels (Little Navmap si ses bases sont sur ce poste, Navigraph, ChartFox : des liens ou un
// nom, jamais de données copiées). Trois éléments au plus (règle 13).
//
// API :
//   STATES : les états qui font une ligne — absent (zone non installée), stale (installée, fichier du cycle absent : à reconstruire),
//     empty (installée, sa source ne contient ni points ni voies) ; ok (la zone est là) n'en fait pas.
//   zoneHref(id) → l'adresse de Données sur la zone (application Maintenance ; la clé zone est lue par l'écran Données).
//   zoneAt(zones, p) → la zone d'une position (le plus petit cadre qui la contient, sinon le plus proche) ; null sans zones.
//   keptOf(data, cycle) → Promise<kept | null> : SOG-0739, le dernier état par zone gardé sur l'appareil par Données
//     (cache/data/status-last.json, lu par ../data/status_kept.js, entrée NON FIABLE) ; `cycle` : le cycle AIRAC en vigueur « AAAA-MM-JJ »
//     (par défaut celui d'AeroDB) — gardé sous un autre cycle ou depuis moins de deux minutes, il ne dit rien (la règle de Données :
//     keptStatus) ; null sans fichier lisible.
//   zoneState(aerodb, z, p, kept) → Promise<'absent' | 'stale' | 'empty' | 'ok'> : pas publiée ; « à reconstruire » seulement si l'état
//     gardé (keptOf) le dit, comme Données le montre (SOG-0739 : plus jamais déduit des cycles publiés, aveugle au rythme de la source) —
//     sans état connu, rien n'est dit du cycle ; aucun point publié à 60 NM de p.
//   gapOf(aerodb, p, lang, zones, kept) → Promise<{ id, name, state } | null> : la zone d'une position et son état.
//   stateText(gap, tt) → la phrase de l'état ; gapHtml(gap, { tt, esc, icao, lnm }) → la ligne en trois temps ('' pour ok).
//   READABLE : les motifs d'un État dont les procédures se lisent à la demande (eAIP du SIA, EAD Basic) — le bouton de lecture dit
//     « Lire à la demande » ; procHtml(state, { tt, esc, icao, lnm, lang }) → pour un État dont les procédures ne se lisent pas (tables en
//     images, étiquettes seules, points, texte, VFR seulement, aucune : SOG-0157), son motif tel que Données le dit et les replis externes ;
//     '' pour un État lisible ou détenu.
//   onClick(ctx, body, e, tt, esc) → vrai si le clic est le geste « Ajouter {z} » / « Mettre à jour {z} » d'une ligne SOUS le niveau
//     Complet (ctx.level < 3) : Données y est fermé à l'appareil (l'utilisateur, 21 déc. 2026, capture « Cette page demande le niveau
//     Complet » ; l'ergonome, voie 1 : aucun geste qui propose les données d'un pays ne mène à un écran fermé). Le geste se fait SUR
//     PLACE : le bloc d'AeroDB (baseAbsent({ zone }), AeroDBBaseAbsent.paint : la phrase, les sites nommés avant, « Ajouter {pays} »,
//     l'avancement et « Arrêter ») se pose sous la ligne et y reste d'un dessin à l'autre ; au niveau Complet, le lien vers Données reste.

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
  empty: ['{z} : base installée, mais sa source ne contient ni points ni voies',
    '{z}: database installed, but its source carries no points or airways',
    '{z}: Datenbank installiert, aber ihre Quelle enthält weder Punkte noch Luftstraßen',
    '{z}: base instalada, pero su fuente no tiene puntos ni aerovías'
  ],
  add: ['Ajouter {z}', 'Add {z}', '{z} hinzufügen', 'Añadir {z}'],
  // le geste sur place n'a rien à faire : la zone est arrivée entre-temps (ou la suite ne la connaît pas)
  nothing: ['Rien à ajouter sur ce poste pour {z}.', 'Nothing to add on this computer for {z}.',
    'Nichts hinzuzufügen auf diesem Rechner für {z}.',
    'Nada que añadir en este equipo para {z}.'
  ],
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
/** Le niveau d'usage où Données s'ouvre (l'application Maintenance, son module de données) : en dessous, le geste se fait sur place. */
const DATA_LEVEL = 3;
/** Les blocs posés sur place, par corps d'écran : Map(zone → élément) ; l'élément garde le travail en cours (AeroDB y écrit). */
const placed = new WeakMap();

/** Pose chaque bloc sous la première ligne de sa zone (une ligne redessinée l'a perdu : il revient), son lien caché. */
function place(body) {
  for (const [z, el] of placed.get(body) || []) {
    const g = [...body.querySelectorAll('[data-zonegap]')].find(x => x.dataset.zonegap === z);
    if (!g) continue;
    const link = g.querySelector('a[data-zonelink]');
    if (link && link.style.display !== 'none') link.style.display = 'none';
    if (g.nextElementSibling !== el) g.after(el);
  }
}

/** Le geste d'une ligne sous le niveau Complet (voir l'en-tête) ; faux pour tout autre clic (le lien vers Données suit son cours). */
export function onClick(ctx, body, e, tt, esc) {
  const a = e.target?.closest?.('a[data-zonelink]');
  if (!a || !body?.contains(a) || (Number(ctx.level) || 1) >= DATA_LEVEL || typeof ctx.aerodb?.baseAbsent !== 'function') return false;
  e.preventDefault();
  const g = a.closest('[data-zonegap]'),
    z = g?.dataset.zonegap || '';
  if (!z) return true;
  let m = placed.get(body);
  if (!m) {
    placed.set(body, m = new Map());
    // la ligne est redessinée avec son écran (procédures, points inconnus) : le bloc revient sous elle, son travail intact
    new MutationObserver(() => place(body)).observe(body, {
      childList: true,
      subtree: true
    });
  }
  if (m.has(z)) return place(body), true;
  const el = Object.assign(document.createElement('div'), {
    className: 'f-card fu-zoneblock'
  });
  el.dataset.zoneblock = z;
  m.set(z, el);
  Promise.resolve(ctx.aerodb.baseAbsent({
    zone: z
  })).then(r => {
    if (!r) {
      m.delete(z);
      return ctx.notify?.(tt(TX.nothing, {
        z: g.querySelector('[data-gapwhat]')?.textContent.split(':')[0].trim() || z
      }), 'info');
    }
    window.AeroDBBaseAbsent.paint(el, r, {
      tt,
      esc,
      api: ctx.aerodb.api || ctx.aerodb,
      launcher: ctx.launcher
    });
    place(body);
  }).catch(() => m.delete(z));
  return true;
}

/** SOG-0739 : l'état gardé sur l'appareil (voir l'en-tête), jugé comme Données le montre (keptStatus) : gardé depuis moins de deux
 *  minutes ou sous un autre cycle AIRAC, il n'est pas montré — Carburant se tait alors (le relais : le côté sûr). */
export async function keptOf(data, cycle = window.AeroDB?.airacCycles?.(1)?.[0]) {
  const file = await Promise.resolve().then(() => data?.get?.(STATUS_LAST)).catch(() => null);
  return keptStatus(file, Date.now(), cycle);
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
