// V3 fuel — SOG-0752 lot 1 (la demande de l'utilisateur : « envoyer le FPL sur IVAO … en un clic, préenregistré » ; décision de
// l'ergonome du 30/11) : « Déposer sur IVAO ↗ », un LIEN vers la page officielle de dépôt d'IVAO, ouvert par le geste du pilote dans
// un nouvel onglet ; le pilote s'y connecte et valide lui-même. Aucune requête de la suite vers cet hôte, aucun jeton, aucun secret :
// ce fichier ne fait que composer une adresse. Le plan sort de la MÊME fabrique que le texte copié pour Eurocontrol (fpl.js message,
// `fields`) : les mêmes cases, ZZZZ et TYP/ compris.
//
// Le lien (documentation officielle d'IVAO, lue par Sécurisation le 30/11) : https://fpl.ivao.aero/flight-plans/create?flightPlan=<JSON
// en base64>, le JSON aux champs de l'API de plan de vol d'IVAO (CreateFlightPlanDto, api.ivao.aero/docs/fpl-json), tous facultatifs :
// seuls les champs du plan sont écrits. Le JSON est encodé en UTF-8 puis en base64, puis échappé pour l'adresse. Une adresse plus
// longue que MAX_URL n'est pas faite (jamais une route tronquée) : le lien est refait sans la route (linkOf).
//
// API :
//   HOST, MAX_URL ; TX : les mots (français seul, dette SOG-0680 ; la ligne sous le bouton et la route périmée, clés communes avec
//     fpl_vatsim.js au réseau en paramètre {r}, en quatre langues : l'ergonome, 15/12/2026).
//   planOf(fields) → l'objet du plan (CreateFlightPlanDto) : callsign (absent quand l'identifiant est le neutre de la copie),
//     flightRules, flightType, aircraftId, aircraftWakeTurbulence, aircraftEquipments, aircraftTransponderTypes, departureId,
//     departureTime (secondes depuis 0 h UTC), cruisingSpeedType « N », cruisingSpeed (kt), altitudeType « F », altitude (en centaines de
//     pieds, le niveau de la case 15), route (la case 15 sans son groupe vitesse-niveau de tête), arrivalId, eet (s), alternativeId,
//     remarks (la case 18 ; REG/ retiré quand l'immatriculation est la neutre de la copie).
//   b64(text) → le base64 de son UTF-8.
//   urlOf(fields, drop) → l'adresse, ou '' (pas de plan, ou adresse trop longue) ; drop : les champs du plan à ne pas écrire.
//   linkOf(m, cause) → { url, gone, doubt, rest } (SOG-0752 rouverte ; l'utilisateur, 07/12 : « le bouton ivao existe toujours,
//     mais avec un warn que le plan ne sera pas copié/collé. Le reste (appareil, date de vol, etc...) le sera. », « une route périmée
//     est une route. libre à ivao d'accepter ou non. ok pour le warn, mais tu envoies. », puis « champ refusé par le contrôle (mal
//     formé) ne part pas. ») ; m = fpl.js message (même sans route ni terrains). OMIS (gone, dans cet ordre) : faute de donnée, la
//     route et sa durée sans route (cause « noRoute » : pas de texte de route ; ou « route vide »), la route seule quand l'adresse
//     serait trop longue avec elle (jamais tronquée) ; puis chaque champ refusé par sa règle de forme (OMIT), dans l'ordre du plan ;
//     un caractère hors de l'alphabet est cherché dans chacun des deux champs libres, la route et les remarques, et seul celui qui le
//     contient est omis (les deux si aucun). DOUTEUX (doubt), écrit tel quel : la route périmée (cause « stale »). Listes de [clé] ;
//     rest : un champ du pilote reste écrit.
//   listText(items, tt) → la liste dite, sans article : « route et durée (pas encore de route) », « route (trop longue pour
//     l’adresse) », « route (périmée) », « {nom} (forme refusée) » (le nom du champ tel que fpl.js TX.err le dit).
//   warnLine(lk, h) → les lignes d'avertissement (l'ergonome, 07/12), deux au plus, celle de l'omission d'abord : « Ne sera pas
//     prérempli sur IVAO : {liste}. Le reste du plan le sera. » (la seconde phrase tombe quand rien d'autre n'est écrit) ; « Prérempli
//     tel quel, à vérifier sur la page IVAO : route (périmée). » ; '' pour un plan sain ; h = { tt, esc }.
//   saidOf(lk) → la phrase après le geste : un champ omis, « incomplet » ; la route périmée, « à vérifier » ; sinon la tête de la copie.
//   rowParts({ show, online, url }, h) → { btn, line } : le bouton (à côté de la copie) et sa ligne dessous ; h = { tt, esc }.
//   open(url) → ouvre l'onglet (noopener, noreferrer : la page d'IVAO ne voit pas la suite) ; à appeler DANS le geste.
//   watchNet(redraw) → redessine quand la connexion change ; rend la fonction qui arrête.

import * as FPL from './fpl.js';

export const HOST = 'https://fpl.ivao.aero/flight-plans/create';
/** La longueur au plus de l'adresse (les navigateurs et les serveurs en acceptent bien plus ; un plan réel en fait moins de 1 500). */
export const MAX_URL = 8000;

export const TX = {
  // le bouton, nommé dans le manuel des quatre langues avec celui de VATSIM (15/12/2026)
  button: ['Déposer sur IVAO ↗', 'File on IVAO ↗', 'Bei IVAO aufgeben ↗', 'Presentar en IVAO ↗'],
  // l'ergonome, 15/12/2026 : UNE clé pour IVAO et VATSIM (fpl_vatsim.js), {r} : le réseau ; la phrase tournée sans élision
  line: ['Nouvel onglet : connexion {r} requise, plan de vol prérempli. Rien n’est déposé sans votre validation sur la page {r}.',
    'New tab: {r} sign-in required, flight plan prefilled. Nothing is filed without your confirmation on the {r} page.',
    'Neuer Tab: {r}-Anmeldung erforderlich, Flugplan vorausgefüllt. Ohne Ihre Bestätigung auf der {r}-Seite wird nichts aufgegeben.',
    'Pestaña nueva: inicio de sesión en {r} necesario, plan de vuelo prerrellenado. Nada se presenta sin su validación en la página de {r}.'
  ],
  offline: ['Hors connexion : la page d’IVAO ne peut pas s’ouvrir.',
    'Offline: the IVAO page cannot open.',
    'Offline: Die IVAO-Seite lässt sich nicht öffnen.',
    'Sin conexión: la página de IVAO no se puede abrir.'
  ],
  // SOG-0752 (l'ergonome, 07/12) : sous le bouton, deux lignes au plus (warnLine) ; la liste : listText
  gone: ['Ne sera pas prérempli sur IVAO : {l}.',
    'Will not be prefilled on IVAO: {l}.',
    'Wird bei IVAO nicht vorausgefüllt: {l}.',
    'No se prerrellenará en IVAO: {l}.'
  ],
  rest: ['Le reste du plan le sera.', 'The rest of the plan will be.', 'Der Rest des Plans schon.', 'El resto del plan sí.'],
  // l'ergonome, 15/12/2026 : clé commune à IVAO et VATSIM (fpl_vatsim.js), {r} : le réseau
  doubt: ['Prérempli tel quel, à vérifier sur la page {r} : {l}.', 'Prefilled as it is, to check on the {r} page: {l}.',
    'Unverändert vorausgefüllt, auf der {r}-Seite zu prüfen: {l}.', 'Prerrellenado tal cual, a comprobar en la página de {r}: {l}.'
  ],
  item: {
    // SOG-0752 (l'ergonome, 07/12) : un champ ABSENT n'est jamais « forme refusée » ; les champs groupés par cause, la plus en amont
    // emporte ceux qui en découlent ; « pas de devis » : le mot de l'écran (TX.noFuel du module)
    noRoute: ['route et durée (pas encore de route)',
      'route and time (no route yet)',
      'Route und Dauer (noch keine Route)',
      'ruta y duración (aún sin ruta)'
    ],
    noRouteSpeed: ['route, durée et vitesse de croisière (pas encore de route)',
      'route, time and cruise speed (no route yet)',
      'Route, Dauer und Reisegeschwindigkeit (noch keine Route)',
      'ruta, duración y velocidad de crucero (aún sin ruta)'
    ],
    noQuote: ['durée et vitesse de croisière (pas de devis)',
      'time and cruise speed (no quote)',
      'Dauer und Reisegeschwindigkeit (keine Berechnung)',
      'duración y velocidad de crucero (sin cálculo)'
    ],
    noQuoteEet: ['durée (pas de devis)', 'time (no quote)', 'Dauer (keine Berechnung)', 'duración (sin cálculo)'],
    long: ['route (trop longue pour l’adresse)',
      'route (too long for the address)',
      'Route (zu lang für die Adresse)',
      'ruta (demasiado larga para la dirección)'
    ],
    stale: ['route (périmée)', 'route (stale)', 'Route (veraltet)', 'ruta (caducada)'],
    blank: ['route (un trou à remplir)', 'route (a blank to fill)', 'Route (eine Lücke zu füllen)',
      'ruta (un hueco por rellenar)'
    ] // SOG-1006
  },
  refused: ['{n} (forme refusée)', '{n} (form refused)', '{n} (Form abgelehnt)', '{n} (forma rechazada)'],
  // le nom de chaque champ, tel que le contrôle le dit (fpl.js TX.err) ; « remarques » : aucun texte du contrôle ne les nomme
  name: {
    id: ['identifiant', 'identification', 'Kennung', 'identificación'],
    type: ['type OACI de l’aéronef', 'ICAO aircraft type', 'ICAO-Luftfahrzeugmuster', 'tipo OACI de la aeronave'],
    dep: ['départ', 'departure', 'Abflug', 'salida'],
    arr: ['arrivée', 'arrival', 'Ankunft', 'llegada'],
    altn: ['dégagement', 'alternate', 'Ausweichflugplatz', 'alternativo'],
    speed: ['vitesse de croisière', 'cruise speed', 'Reisegeschwindigkeit', 'velocidad de crucero'],
    level: ['niveau de croisière', 'cruise level', 'Reiseflugfläche', 'nivel de crucero'],
    routeword: ['route', 'route', 'Route', 'ruta'],
    alphaRoute: ['route', 'route', 'Route', 'ruta'],
    reg: ['immatriculation', 'registration', 'Kennzeichen', 'matrícula'],
    eet: ['durée estimée', 'estimated time', 'geschätzte Dauer', 'duración estimada'],
    alphaRemarks: ['remarques', 'remarks', 'Bemerkungen', 'observaciones']
  },
  // après le geste : un champ omis ; du douteux (rien d'omis) ; un plan sain : les phrases de la copie (said)
  saidPartial: ['Plan de vol ouvert sur IVAO, incomplet : à compléter sur la page d’IVAO.',
    'Flight plan opened on IVAO, incomplete: complete it on the IVAO page.',
    'Flugplan bei IVAO geöffnet, unvollständig: auf der IVAO-Seite zu ergänzen.',
    'Plan de vuelo abierto en IVAO, incompleto: complételo en la página de IVAO.'
  ],
  saidDoubt: ['Plan de vol ouvert sur IVAO : à vérifier avant de déposer.',
    'Flight plan opened on IVAO: check it before filing.',
    'Flugplan bei IVAO geöffnet: vor der Aufgabe zu prüfen.',
    'Plan de vuelo abierto en IVAO: compruébelo antes de presentarlo.'
  ],
  // les quatre phrases de la copie (copy_said.js), « Plan de vol ouvert sur IVAO » à la place de « Route copiée »
  said: {
    copied: ['Plan de vol ouvert sur IVAO.', 'Flight plan opened on IVAO.', 'Flugplan bei IVAO geöffnet.',
      'Plan de vuelo abierto en IVAO.'
    ], // SOG-0771 : la tête d'un verdict gardé redit daté (copy_said.js)
    copyChecked: ['Plan de vol ouvert sur IVAO. Le contrôle y trouve {n} écart(s) : voir l’étape {s}.',
      'Flight plan opened on IVAO. The check finds {n} deviation(s) there: see the {s} step.',
      'Flugplan bei IVAO geöffnet. Die Prüfung findet dort {n} Abweichung(en): siehe Schritt {s}.',
      'Plan de vuelo abierto en IVAO. La comprobación encuentra allí {n} desviación(es): véase el paso {s}.'
    ], // SOG-0752 (07/12) : {s}, TX.stepNames
    copyCheckOk: ['Plan de vol ouvert sur IVAO. Contrôle : aucun écart détecté.',
      'Flight plan opened on IVAO. Check: no deviation found.',
      'Flugplan bei IVAO geöffnet. Prüfung: keine Abweichung gefunden.',
      'Plan de vuelo abierto en IVAO. Comprobación: ninguna desviación detectada.'
    ],
    copyIncomplete: ['Plan de vol ouvert sur IVAO. Contrôle incomplet faute de données : à vérifier à l’étape {s}.',
      'Flight plan opened on IVAO. Check incomplete for lack of data: to check at the {s} step.',
      'Flugplan bei IVAO geöffnet. Prüfung unvollständig wegen fehlender Daten: im Schritt {s} zu prüfen.',
      'Plan de vuelo abierto en IVAO. Comprobación incompleta por falta de datos: a comprobar en el paso {s}.'
    ],
    copyNoCheck: ['Plan de vol ouvert sur IVAO sans contrôle : {cause}.',
      'Flight plan opened on IVAO without a check: {cause}.',
      'Flugplan bei IVAO ohne Prüfung geöffnet: {cause}.',
      'Plan de vuelo abierto en IVAO sin comprobación: {cause}.'
    ]
  }
};

/** Le groupe vitesse-niveau de tête de la case 15 (« N0330F270 », « M078F350 », « K0600S1200 », « N0120VFR »). */
const SPEED_LEVEL = /^[NKM]\d{3,4}(?:[FA]\d{3}|[SM]\d{4}|VFR)\s+/;
/** Un code de la case 10 en codes d'IVAO : « SDGRWY » → S, D, G, R, W, Y (« E2 », « J1 » gardent leur chiffre). */
const codes = v => String(v ?? '').toUpperCase().match(/[A-Z]\d?/g) || [];
/** Un texte du plan : dans l'alphabet du message, borné. */
const word = (v, n) => String(v ?? '').toUpperCase().replace(/[^A-Z0-9/ ]+/g, ' ').replace(/ +/g, ' ').trim().slice(0, n);

/** Les champs du plan qu'une règle de forme en échec (fpl.js errors) retire de l'adresse ; 'reg' : REG/ des remarques ; « route vide »
 *  est l'absence de route (linkOf) ; l'alphabet est cherché par champ libre (linkOf). */
const OMIT = {
  id: ['callsign'],
  type: ['aircraftId'],
  dep: ['departureId'],
  arr: ['arrivalId'],
  altn: ['alternativeId'],
  speed: ['cruisingSpeedType', 'cruisingSpeed'],
  level: ['altitudeType', 'altitude'],
  routeword: ['route'],
  blank: ['route',
    'flightRules'
  ], // SOG-1006 : un trou du gabarit resté dans la route : ni la route ni la règle de vol (jamais déduite d'un texte troué)
  reg: ['reg'],
  eet: ['eet']
};
/** L'ordre du plan, pour la liste des champs refusés. */
const ORDER = ['id', 'type', 'dep', 'speed', 'level', 'routeword', 'blank', 'alphaRoute', 'arr', 'eet', 'altn', 'reg', 'alphaRemarks'];
/** Les champs du pilote : l'un d'eux écrit, « Le reste du plan le sera. » est vrai. */
const PILOT = ['callsign', 'aircraftId', 'departureId', 'departureTime', 'cruisingSpeed', 'altitude', 'route', 'arrivalId', 'eet',
  'alternativeId'
];
/** Les remarques du plan (la case 18 ; REG/ retiré quand l'immatriculation est la neutre de la copie, ou refusée). */
const remarksOf = (f, drop) => (Array.isArray(f.item18) ? f.item18 : []).filter(x => !((f.regNeutral || drop.has('reg')) && /^REG\//.test(
    x)))
  .join(' ');

/** Le plan d'IVAO d'après les cases du message (voir l'en-tête) ; drop : les champs à ne pas écrire. */
export function planOf(f, drop = new Set()) {
  if (!f || typeof f !== 'object') return null;
  const at = f.at instanceof Date && Number.isFinite(f.at.getTime()) ? f.at : null,
    remarks = remarksOf(f, drop),
    p = {
      ...(f.neutralId ? {} : {
        callsign: word(f.id, 7)
      }),
      flightRules: ['I', 'V', 'Y', 'Z'].includes(f.rules) ? f.rules :
      'I', // SOG-1006 : la lettre de la case 8 du message (fpl.js), Y et Z compris
      flightType: ['S', 'N', 'G', 'M', 'X'].includes(f.kind) ? f.kind : 'G',
      aircraftId: word(f.type, 4),
      aircraftWakeTurbulence: ['L', 'M', 'H', 'J'].includes(f.wake) ? f.wake : 'M',
      aircraftEquipments: codes(f.equipment),
      aircraftTransponderTypes: codes(f.transponder),
      departureId: word(f.dep, 4),
      ...(at ? {
        departureTime: at.getUTCHours() * 3600 + at.getUTCMinutes() * 60
      } : {}),
      cruisingSpeedType: 'N',
      cruisingSpeed: Math.round(+f.speedKt || 0),
      altitudeType: 'F',
      altitude: Math.round(+f.levelFl || 0),
      route: String(f.route ?? '').replace(SPEED_LEVEL, '').trim(),
      arrivalId: word(f.arr, 4),
      eet: Math.round(+f.eetMin || 0) * 60,
      ...(f.altn ? {
        alternativeId: word(f.altn, 4)
      } : {}),
      ...(remarks ? {
        remarks
      } : {})
    };
  for (const k of drop) delete p[k];
  for (const k of ['aircraftId', 'departureId', 'arrivalId', 'route'])
    if (p[k] === '') delete p[k]; // vide : pas écrit
  return p;
}

/** Le base64 de l'UTF-8 d'un texte. */
export function b64(text) {
  const bytes = new TextEncoder().encode(String(text ?? ''));
  let bin = '';
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}

/** L'adresse du dépôt prérempli, ou '' (voir l'en-tête). */
export function urlOf(f, drop) {
  const p = planOf(f, drop);
  if (!p) return '';
  const u = `${HOST}?flightPlan=${encodeURIComponent(b64(JSON.stringify(p)))}`;
  return u.length <= MAX_URL ? u : '';
}

/** La liste dite (voir l'en-tête). */
export const listText = (items, tt) => items.map(([k]) => TX.item[k] ? tt(TX.item[k]) : tt(TX.refused, {
  n: tt(TX.name[k])
})).join(', ');

/** SOG-0752 : les règles qui tombent d'elles-mêmes sans route (sans devis : la durée et la vitesse), dites par leur cause, jamais
 *  « (forme refusée) ». */
const NOROUTE = ['eet', 'routeword', 'speed'],
  NOQUOTE = ['eet', 'speed'];

/** Le lien d'IVAO : ce qui existe et tient sa forme écrit, l'omis et le douteux dits (voir l'en-tête). */
export function linkOf(m, cause = '') {
  const f = m?.fields;
  if (!f) return {
    url: '',
    gone: [],
    doubt: [],
    rest: false
  };
  const all = m.errors || [],
    none = cause === 'noRoute' || all.includes('route'),
    // une route sans devis : la durée manque (elle ne vient que du devis), et la vitesse avec elle quand elle manque aussi
    quoteless = !none && all.includes('eet'),
    fold = none ? NOROUTE : quoteless ? NOQUOTE : [],
    errs = all.filter(e => OMIT[e] && !fold.includes(e)),
    drop = new Set([...all.filter(e => OMIT[e]).flatMap(e => OMIT[e]), ...(none ? ['route', 'eet'] : [])]),
    refused = errs.map(e => [e]);
  if (all.includes('alphabet')) { // le champ libre qui contient le caractère ; aucun des deux trouvé : les deux
    const inR = !FPL.ALPHABET.test(String(f.route ?? '')),
      inM = !FPL.ALPHABET.test(remarksOf(f, drop));
    if ((inR || !inM) && !drop.has('route')) drop.add('route'), refused.push(['alphaRoute']);
    if (inM || !inR) drop.add('remarks'), refused.push(['alphaRemarks']);
  }
  let url = urlOf(f, drop),
    long = false;
  if (!url && !drop.has('route')) {
    drop.add('route');
    url = urlOf(f, drop);
    long = !!url;
  }
  const p = planOf(f, drop) || {};
  return {
    url,
    gone: [...(none ? [
      [all.includes('speed') ? 'noRouteSpeed' : 'noRoute']
    ] : long ? [
      ['long']
    ] : []), ...(quoteless ? [
      [all.includes('speed') ? 'noQuote' : 'noQuoteEet']
    ] : []), ...refused.sort((a, b) => ORDER.indexOf(a[0]) - ORDER.indexOf(b[0]))],
    doubt: cause === 'stale' && !drop.has('route') ? [
      ['stale']
    ] : [],
    rest: PILOT.some(k => p[k] !== undefined && p[k] !== '' && p[k] !== 0)
  };
}

/** La phrase après le geste (voir l'en-tête). */
export const saidOf = lk => lk?.gone?.length ? TX.saidPartial : lk?.doubt?.length ? TX.saidDoubt : TX.said.copied;

/** Les lignes d'avertissement sous le bouton (voir l'en-tête). */
export function warnLine(lk, h) {
  const gone = lk?.gone?.length ? [h.tt(TX.gone, {
      l: listText(lk.gone, h.tt)
    }), lk.rest ? h.tt(TX.rest) : ''].filter(Boolean).join(' ') : '',
    doubt = lk?.doubt?.length ? h.tt(TX.doubt, {
      r: 'IVAO',
      l: listText(lk.doubt, h.tt)
    }) : '';
  return `${gone ? `<p class="f-warn" data-ivaowarn>${h.esc(gone)}</p>` : ''}${doubt ? `<p class="f-warn" data-ivaodoubt>${h.esc(doubt)}</p>` : ''}`;
}

/** Le bouton « Déposer sur IVAO ↗ », à poser à côté de « Copier pour Eurocontrol » (btn), et sa ligne dessous (line) ; hors
 *  connexion, grisé avec sa raison à côté ; { btn: '', line: '' } quand show est faux (pas d'identifiant IVAO dans Réglages › Identité). */
export function rowParts({
  show,
  online,
  url
}, h) {
  if (!show) return {
    btn: '',
    line: ''
  };
  const off = !online || !url;
  return {
    btn: `<button type="button" data-do="fplivao"${off ? ' aria-disabled="true"' : ''}>${h.esc(h.tt(TX.button))}</button>${online ? '' : `<span class="f-muted" data-ivaooff>${h.esc(h.tt(TX.offline))}</span>`}`,
    line: `<p class="f-muted" data-ivaoline>${h.esc(h.tt(TX.line, { r: 'IVAO' }))}</p>`
  };
}

/** Ouvre l'onglet d'IVAO (voir l'en-tête). */
export function open(url) {
  if (url) window.open(url, '_blank', 'noopener,noreferrer');
}

/** La connexion qui change redessine le bouton (voir l'en-tête). */
export function watchNet(redraw) {
  addEventListener('online', redraw);
  addEventListener('offline', redraw);
  return () => {
    removeEventListener('online', redraw);
    removeEventListener('offline', redraw);
  };
}
