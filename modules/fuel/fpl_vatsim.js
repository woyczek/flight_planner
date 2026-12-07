// V3 fuel — SOG-0752 lot 2 (Q-0156, l'utilisateur : « c'est bien la bonne page » ; décision de l'ergonome du 30/11) : « Copier et ouvrir
// VATSIM ↗ » à côté de « Copier pour Eurocontrol » : le plan est copié (le texte même de la copie, fpl.js message), puis la page de
// dépôt de VATSIM s'ouvre dans un nouvel onglet, dans le geste ; le pilote s'y connecte et y saisit le plan lui-même. VATSIM n'a pas
// de préremplissage officiel : l'adresse est FIXE, aucun champ du plan n'y est mis (pas de paramètre sans l'avis écrit de Sécurisation
// et le mot de l'ergonome). Aucune requête de la suite vers cet hôte, aucun jeton, aucun secret : ce fichier ne fait qu'ouvrir un onglet.
//
// API :
//   HOST ; TX : les mots (français seul, dette SOG-0680).
//   rowParts({ show, online }, h) → { btn, line } : le bouton et sa ligne dessous ; hors connexion, grisé avec sa raison à côté ;
//     { btn: '', line: '' } quand show est faux (pas d'identifiant VATSIM dans Réglages › Identité) ; h = { tt, esc }.
//   netRow(ctx, ivaoUrl, tt, esc, vsOff) → { btn, line } : les boutons des deux réseaux (IVAO, fpl_ivao.js, puis VATSIM), chacun visible
//     avec son identifiant dans Réglages › Identité (ctx.identity.ivao, ctx.identity.vatsim), grisés hors connexion (ctx.net.online) ; VATSIM
//     aussi quand vsOff.
//   departHtml(ctx, lk, plan, tt, esc) → le bloc de l'étape Départ (SOG-0752 rouverte, l'ergonome, 07/12 : les deux boutons PASSENT
//     de l'étape Route à l'étape Départ, près de « Démarrer » ; « Copier pour Eurocontrol » reste à Route) : sans aucun identifiant de
//     réseau, une ligne et son lien vers la carte Identité des réglages ; sinon le bouton de chaque réseau renseigné. IVAO (lk =
//     fpl_ivao.js linkOf) n'est éteint que hors connexion, ses lignes d'avertissement dessous (warnLine). VATSIM copie TOUT le texte
//     du plan (on n'en retire pas un champ) : plan = [errs, l, stale] (errs : les règles de forme en échec, l : leur liste dite par
//     la copie) ou null ; aucun plan : éteint, « Pas encore de plan de vol : … » ; un champ refusé (l'utilisateur, 07/12 : « mal formé
//     ne part pas ») : éteint, la cause nomme les champs et l'étape où ils se corrigent (STEP) ; une route périmée : copiée telle
//     quelle, « Copié tel quel, à vérifier sur la page de VATSIM : route (périmée). » ; et hors connexion, éteint.
//   copyOpen(copying, url) → ouvre l'onglet (noopener, noreferrer : la page de VATSIM ne voit pas la suite) APRÈS le départ de la copie,
//     et rend la copie (sa promesse) ; à appeler DANS le geste, la copie déjà lancée (copyText(text), sans attente avant).

import * as IV from './fpl_ivao.js';

export const HOST = 'https://my.vatsim.net/pilots/flightplan';

export const TX = {
  button: ['Copier et ouvrir VATSIM ↗'],
  line: ['VATSIM n’a pas de préremplissage officiel : le plan est copié, à saisir sur sa page.'],
  offline: ['Hors connexion : la page de VATSIM ne peut pas s’ouvrir.'],
  // SOG-0752 (l'ergonome, 07/12) : à l'étape Départ, sans identifiant de réseau ; {link} : le lien, au titre de la carte des réglages
  noId: ['Pour déposer le plan sur IVAO ou VATSIM, renseignez votre identifiant dans {link}.'],
  profile: ['Réglages › Identité'],
  // SOG-0752 (l'ergonome, 07/12) : les causes du bouton VATSIM éteint à l'étape Départ (aucun plan ; un champ refusé, et l'étape où
  // il se corrige) ; une route périmée, copiée telle quelle, et sa ligne. {s}, {a}, {b} : les noms des étapes, ceux de la barre
  // des étapes (TX.stepNames du module), jamais retapés ici
  noPlan: ['Pas encore de plan de vol : choisissez une route à l’étape {s}.'],
  bad: ['Le plan ne peut pas être copié pour VATSIM : {l}. À corriger {s}.'],
  at: ['à l’étape {a}'],
  atBoth: ['aux étapes {a} et {b}'],
  doubt: ['Copié tel quel, à vérifier sur la page de VATSIM : {l}.'],
  // les quatre phrases de la copie (copy_said.js), « Plan de vol copié, page de VATSIM ouverte » à la place de « Route copiée »
  said: {
    copied: ['Plan de vol copié, page de VATSIM ouverte.'], // SOG-0771 : la tête d'un verdict gardé redit daté
    copyChecked: [
      'Plan de vol copié, page de VATSIM ouverte. Le contrôle y trouve {n} écart(s) : voir l’étape {s}.'
    ], // SOG-0752 (07/12)
    copyCheckOk: ['Plan de vol copié, page de VATSIM ouverte. Contrôle : aucun écart détecté.'],
    copyIncomplete: ['Plan de vol copié, page de VATSIM ouverte. Contrôle incomplet faute de données : à vérifier à l’étape {s}.'],
    copyNoCheck: ['Plan de vol copié, page de VATSIM ouverte, sans contrôle : {cause}.']
  }
};

/** Le bouton « Copier et ouvrir VATSIM ↗ » et sa ligne dessous (voir l'en-tête). */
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
    line: `<p class="f-muted" data-vatsimline>${h.esc(h.tt(TX.line))}</p>`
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
    [errs = [], l, stale] = plan || [],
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
    vl = !vs || !online ? '' : why ? `<p class="f-warn" data-netcause>${esc(why)}</p>` : stale ?
    `<p class="f-warn" data-vatsimdoubt>${esc(tt(TX.doubt, { l: IV.listText([['stale']], tt) }))}</p>` : '';
  return `<div class="f-row">${r.btn}</div>${iv}${vl}${r.line}`;
}

/** Ouvre l'onglet de VATSIM après le départ de la copie, et rend la copie (voir l'en-tête). */
export function copyOpen(copying, url) {
  if (url) window.open(url, '_blank', 'noopener,noreferrer');
  return copying;
}
