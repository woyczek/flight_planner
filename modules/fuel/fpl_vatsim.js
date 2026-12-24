// V3 fuel — SOG-0752 lot 2, puis le préremplissage (l'utilisateur, 15/12/2026 : « remplir le fpl vatsim. utiliser
// « ?raw=<CHAINE_ICAO_FPL> ». on sait déjà faire le fpl icao. url : https://my.vatsim.net/pilots/flightplan/beta ») : « Déposer sur
// VATSIM ↗ », à l'étape Départ : le plan est copié (le texte même de la copie, fpl.js message().text), puis la page de dépôt de VATSIM
// s'ouvre dans un nouvel onglet, dans le geste, son formulaire prérempli par ce texte ; le pilote s'y connecte et valide lui-même.
//
// Avis écrit de Sécurisation du 15/12/2026 (FAVORABLE), ses six points, tenus ici :
//   1. constante : l'hôte et son chemin sont HOST, une constante de ce fichier ; une seule fonction compose l'adresse (urlOf), une seule
//      clé (« raw »), jamais de CID, de jeton ni de « & » ;
//   2. alphabet et éteint : le texte est celui de la copie, tenu par ses règles de forme (fpl.js, l'alphabet compris) ; un champ refusé
//      éteint le bouton, avec sa cause (« mal formé ne part pas ») ; le texte entier est échappé par encodeURIComponent, retours à la
//      ligne compris ;
//   3. 8000 : le plafond d'IVAO (MAX_URL, l'adresse complète) ; au-delà, l'adresse SANS paramètre, jamais une route tronquée ;
//   4. copie gardée : la copie part d'abord, inchangée, dans le même geste (copyOpen) ;
//   5. noopener noreferrer : nouvel onglet, la page de VATSIM ne voit pas la suite ; éteint hors connexion ; aucune requête de la
//      suite vers cet hôte, aucun secret : ce fichier ne fait qu'ouvrir un onglet ;
//   6. le cas : K1748.
//
// API :
//   HOST, MAX_URL ; TX : les mots (le bouton, « aussi copié », « trop long » : quatre langues ; la ligne sous le bouton et la route
//     périmée sont les clés communes d'IVAO, fpl_ivao.js TX.line et TX.doubt, au réseau en paramètre {r}).
//   urlOf(text) → { url, long } : HOST?raw=<le texte échappé>, ou HOST seul (long) quand l'adresse passerait MAX_URL.
//   rowParts({ show, online }, h) → { btn, line } : le bouton et sa ligne dessous ; hors connexion, grisé avec sa raison à côté ;
//     { btn: '', line: '' } quand show est faux (pas d'identifiant VATSIM dans Réglages › Identité) ; h = { tt, esc }.
//   netRow(ctx, ivaoUrl, tt, esc, vsOff) → { btn, line } : les boutons des deux réseaux (IVAO, fpl_ivao.js, puis VATSIM), chacun visible
//     avec son identifiant dans Réglages › Identité (ctx.identity.ivao, ctx.identity.vatsim), grisés hors connexion (ctx.net.online) ;
//     VATSIM aussi quand vsOff.
//   departHtml(ctx, lk, plan, tt, esc, names) → le bloc de l'étape Départ (SOG-0752 rouverte, l'ergonome, 07/12) : sans aucun
//     identifiant de réseau, une ligne et son lien vers la carte Identité des réglages ; sinon le bouton de chaque réseau renseigné.
//     IVAO (lk = fpl_ivao.js linkOf) n'est éteint que hors connexion, ses lignes d'avertissement dessous (warnLine). VATSIM envoie
//     TOUT le texte du plan : plan = [errs, l, stale, text] (errs : les règles de forme en échec, l : leur liste dite par la copie,
//     text : le texte de la copie) ou null ; aucun plan : éteint, « Pas encore de plan de vol : … » ; un champ refusé : éteint, la
//     cause nomme les champs et l'étape où ils se corrigent (STEP) ; une route périmée : part telle quelle, « Prérempli tel quel, à
//     vérifier sur la page VATSIM : route (périmée). » ; trop long pour l'adresse : « Trop long pour l'adresse : … » ; hors
//     connexion, éteint.
//   copyOpen(copying, url) → ouvre l'onglet (noopener, noreferrer) APRÈS le départ de la copie, et rend la copie (sa promesse) ; à
//     appeler DANS le geste, la copie déjà lancée (copyText(text), sans attente avant).

import * as IV from './fpl_ivao.js';

export const HOST = 'https://my.vatsim.net/pilots/flightplan/beta';
/** La longueur au plus de l'adresse complète : celle d'IVAO (Sécurisation, 15/12/2026). */
export const MAX_URL = IV.MAX_URL;

export const TX = {
  // l'ergonome, 15/12/2026 : le verbe d'IVAO ; sous le bouton, la ligne commune d'IVAO (fpl_ivao.js TX.line), puis « aussi copié »
  button: ['Déposer sur VATSIM ↗', 'File on VATSIM ↗', 'Bei VATSIM aufgeben ↗', 'Presentar en VATSIM ↗'],
  also: ['Le plan est aussi copié : collez-le si la page ne l’a pas repris.',
    'The plan is also copied: paste it if the page did not take it.',
    'Der Plan ist auch kopiert: Fügen Sie ihn ein, falls die Seite ihn nicht übernommen hat.',
    'El plan también se ha copiado: péguelo si la página no lo ha recogido.'
  ],
  long: ['Trop long pour l’adresse : le plan est copié, à coller sur la page.',
    'Too long for the address: the plan is copied, paste it on the page.',
    'Zu lang für die Adresse: Der Plan ist kopiert, fügen Sie ihn auf der Seite ein.',
    'Demasiado largo para la dirección: el plan se ha copiado, péguelo en la página.'
  ],
  offline: ['Hors connexion : la page de VATSIM ne peut pas s’ouvrir.',
    'Offline: the VATSIM page cannot open.',
    'Offline: Die VATSIM-Seite lässt sich nicht öffnen.',
    'Sin conexión: la página de VATSIM no se puede abrir.'
  ],
  // SOG-0752 (l'ergonome, 07/12) : à l'étape Départ, sans identifiant de réseau ; {link} : le lien, au titre de la carte des réglages
  // (les mots du cadre : « Réglages » et « Identité » dans chaque langue) ; quatre langues depuis K1749 (Essais, alpha.6, 15/12)
  noId: ['Pour déposer le plan sur IVAO ou VATSIM, renseignez votre identifiant dans {link}.',
    'To file the plan on IVAO or VATSIM, enter your identifier in {link}.',
    'Um den Plan bei IVAO oder VATSIM aufzugeben, tragen Sie Ihre Kennung unter {link} ein.',
    'Para presentar el plan en IVAO o VATSIM, introduzca su identificador en {link}.'
  ],
  profile: ['Réglages › Identité', 'Settings › Identity', 'Einstellungen › Identität', 'Ajustes › Identidad'],
  // SOG-0752 (l'ergonome, 07/12) : les causes du bouton VATSIM éteint à l'étape Départ (aucun plan ; un champ refusé, et l'étape où
  // il se corrige) ; la route périmée : la ligne commune d'IVAO (fpl_ivao.js TX.doubt). {s}, {a}, {b} : les noms des étapes, ceux de
  // la barre des étapes (TX.stepNames du module), jamais retapés ici
  noPlan: ['Pas encore de plan de vol : choisissez une route à l’étape {s}.',
    'No flight plan yet: choose a route at the {s} step.',
    'Noch kein Flugplan: Wählen Sie eine Route im Schritt {s}.',
    'Aún no hay plan de vuelo: elija una ruta en el paso {s}.'
  ],
  bad: ['Le plan ne peut pas être copié pour VATSIM : {l}. À corriger {s}.',
    'The plan cannot be copied for VATSIM: {l}. To fix {s}.',
    'Der Plan kann für VATSIM nicht kopiert werden: {l}. Zu korrigieren {s}.',
    'El plan no se puede copiar para VATSIM: {l}. A corregir {s}.'
  ],
  at: ['à l’étape {a}', 'at the {a} step', 'im Schritt {a}', 'en el paso {a}'],
  atBoth: ['aux étapes {a} et {b}', 'at the {a} and {b} steps', 'in den Schritten {a} und {b}', 'en los pasos {a} y {b}'],
  // les quatre phrases de la copie (copy_said.js), « Plan de vol copié, page de VATSIM ouverte » à la place de « Route copiée »
  said: {
    copied: ['Plan de vol copié, page de VATSIM ouverte.',
      'Flight plan copied, VATSIM page opened.',
      'Flugplan kopiert, VATSIM-Seite geöffnet.',
      'Plan de vuelo copiado, página de VATSIM abierta.'
    ], // SOG-0771 : la tête d'un verdict gardé redit daté
    copyChecked: ['Plan de vol copié, page de VATSIM ouverte. Le contrôle y trouve {n} écart(s) : voir l’étape {s}.',
      'Flight plan copied, VATSIM page opened. The check finds {n} deviation(s) there: see the {s} step.',
      'Flugplan kopiert, VATSIM-Seite geöffnet. Die Prüfung findet dort {n} Abweichung(en): siehe Schritt {s}.',
      'Plan de vuelo copiado, página de VATSIM abierta. La comprobación encuentra allí {n} desviación(es): véase el paso {s}.'
    ], // SOG-0752 (07/12)
    copyCheckOk: ['Plan de vol copié, page de VATSIM ouverte. Contrôle : aucun écart détecté.',
      'Flight plan copied, VATSIM page opened. Check: no deviation found.',
      'Flugplan kopiert, VATSIM-Seite geöffnet. Prüfung: keine Abweichung gefunden.',
      'Plan de vuelo copiado, página de VATSIM abierta. Comprobación: ninguna desviación detectada.'
    ],
    copyIncomplete: ['Plan de vol copié, page de VATSIM ouverte. Contrôle incomplet faute de données : à vérifier à l’étape {s}.',
      'Flight plan copied, VATSIM page opened. Check incomplete for lack of data: to check at the {s} step.',
      'Flugplan kopiert, VATSIM-Seite geöffnet. Prüfung unvollständig wegen fehlender Daten: im Schritt {s} zu prüfen.',
      'Plan de vuelo copiado, página de VATSIM abierta. Comprobación incompleta por falta de datos: a comprobar en el paso {s}.'
    ],
    copyNoCheck: ['Plan de vol copié, page de VATSIM ouverte, sans contrôle : {cause}.',
      'Flight plan copied, VATSIM page opened, without a check: {cause}.',
      'Flugplan kopiert, VATSIM-Seite geöffnet, ohne Prüfung: {cause}.',
      'Plan de vuelo copiado, página de VATSIM abierta, sin comprobación: {cause}.'
    ]
  }
};

/** L'adresse de la page de dépôt, préremplie par le texte de la copie, ou la page seule quand elle serait trop longue (voir l'en-tête). */
export function urlOf(text) {
  const t = String(text ?? ''),
    url = `${HOST}?raw=${encodeURIComponent(t)}`;
  if (!t) return {
    url: HOST,
    long: false
  };
  return url.length <= MAX_URL ? {
    url,
    long: false
  } : {
    url: HOST,
    long: true
  };
}

/** Le bouton « Déposer sur VATSIM ↗ » et sa ligne dessous (voir l'en-tête). */
export function rowParts({
  show,
  online
}, h) {
  if (!show) return {
    btn: '',
    line: ''
  };
  return {
    btn: `<button type="button" data-do="fplvatsim"${online ? '' : ' aria-disabled="true"'}>${h.esc(h.tt(TX.button))}</button>${online ? '' : `<span class="f-muted" data-vatsimoff>${h.esc(h.tt(TX.offline))}</span>`}`,
    line: `<p class="f-muted" data-vatsimline>${h.esc(h.tt(IV.TX.line, { r: 'VATSIM' }))} ${h.esc(h.tt(TX.also))}</p>`
  };
}

/** Les boutons des deux réseaux (voir l'en-tête) ; vsOff : VATSIM éteint par une cause dite dessous. */
export function netRow(ctx, ivaoUrl, tt, esc, vsOff = false) {
  const id = ctx?.identity || {},
    online = ctx?.net?.online?.() !== false,
    has = v => !!String(v ?? '').trim(),
    iv = IV.rowParts({
      show: has(id.ivao),
      online,
      url: ivaoUrl
    }, {
      tt,
      esc
    }),
    vs = rowParts({
      show: has(id.vatsim),
      online
    }, {
      tt,
      esc
    }),
    dim = h => vsOff ? h.replace(/(data-do="fplvatsim")(?! aria-disabled)/, '$1 aria-disabled="true"') : h;
  return {
    btn: iv.btn + dim(vs.btn),
    line: iv.line + vs.line
  };
}

/** L'étape où se corrige chaque règle de forme de fpl.js, son rang dans TX.stepNames (0 Vol, 1 Route ; l'identifiant : son champ
 *  est dans le pli de la copie, à Route). Table close : une règle absente se corrige à Route. */
const STEP = {
  id: 1,
  type: 0,
  dep: 0,
  arr: 0,
  altn: 0,
  speed: 0,
  level: 0,
  route: 1,
  routeword: 1,
  alphabet: 1,
  reg: 0,
  eet: 1
};

/** Le bloc des réseaux à l'étape Départ (voir l'en-tête) ; names : TX.stepNames du module, les noms des étapes à l'écran. */
export function departHtml(ctx, lk, plan, tt, esc, names) {
  const id = ctx?.identity || {},
    has = v => !!String(v ?? '').trim(),
    online = ctx?.net?.online?.() !== false;
  if (!has(id.ivao) && !has(id.vatsim)) {
    const [a, b] = esc(tt(TX.noId, {
      link: '\u0001'
    })).split('\u0001');
    return `<p class="f-muted" data-netnone>${a}<a href="#settings?card=identity" data-netprofile>${esc(tt(TX.profile))}</a>${b ?? ''}</p>`;
  }
  const vs = has(id.vatsim),
    [errs = [], l, stale, text] = plan || [],
    steps = [...new Set(errs.map(e => STEP[e] ?? 1))].sort().map(i => tt(names[i])),
    r = netRow(ctx, lk?.url || '', tt, esc, vs && (!plan || errs.length > 0)),
    iv = has(id.ivao) && online ? IV.warnLine(lk, {
      tt,
      esc
    }) : '',
    why = !plan ? tt(TX.noPlan, {
      s: tt(names[1])
    }) : errs.length ? tt(TX.bad, {
      l,
      s: tt(steps.length > 1 ? TX.atBoth : TX.at, {
        a: steps[0],
        b: steps[1]
      })
    }) : '',
    // une route périmée part telle quelle, dite ; trop long pour l'adresse : la page s'ouvre sans paramètre, dit (urlOf)
    vl = !vs || !online ? '' : why ? `<p class="f-warn" data-netcause>${esc(why)}</p>` : `${stale ?
    `<p class="f-warn" data-vatsimdoubt>${esc(tt(IV.TX.doubt, { r: 'VATSIM', l: IV.listText([['stale']], tt) }))}</p>` : ''}${urlOf(text).long ?
    `<p class="f-warn" data-vatsimlong>${esc(tt(TX.long))}</p>` : ''}`;
  return `<div class="f-row">${r.btn}</div>${iv}${vl}${r.line}`;
}

/** Ouvre l'onglet de VATSIM après le départ de la copie, et rend la copie (voir l'en-tête). */
export function copyOpen(copying, url) {
  if (url) window.open(url, '_blank', 'noopener,noreferrer');
  return copying;
}
