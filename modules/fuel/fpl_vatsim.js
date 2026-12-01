// V3 fuel — SOG-0752 lot 2 (Q-0156, l'utilisateur : « c'est bien la bonne page » ; décision de l'ergonome du 30/11) : « Copier et ouvrir
// VATSIM ↗ » à côté de « Copier pour Eurocontrol » : le plan est copié (le texte même de la copie, fpl.js message), puis la page de
// dépôt de VATSIM s'ouvre dans un nouvel onglet, dans le geste ; le pilote s'y connecte et y saisit le plan lui-même. VATSIM n'a pas
// de préremplissage officiel : l'adresse est FIXE, aucun champ du plan n'y est mis (pas de paramètre sans l'avis écrit de Sécurisation
// et le mot de l'ergonome). Aucune requête de la suite vers cet hôte, aucun jeton, aucun secret : ce fichier ne fait qu'ouvrir un onglet.
//
// API :
//   HOST ; TX : les mots (français seul, dette SOG-0680).
//   rowParts({ show, online }, h) → { btn, line } : le bouton et sa ligne dessous ; hors connexion, grisé avec sa raison à côté ;
//     { btn: '', line: '' } quand show est faux (pas d'identifiant VATSIM dans Mon profil) ; h = { tt, esc }.
//   netRow(ctx, ivaoUrl, tt, esc) → { btn, line } : les boutons des deux réseaux (IVAO, fpl_ivao.js, puis VATSIM), chacun visible avec
//     son identifiant dans Mon profil (ctx.identity.ivao, ctx.identity.vatsim), grisés hors connexion (ctx.net.online).
//   copyOpen(copying, url) → ouvre l'onglet (noopener, noreferrer : la page de VATSIM ne voit pas la suite) APRÈS le départ de la copie,
//     et rend la copie (sa promesse) ; à appeler DANS le geste, la copie déjà lancée (copyText(text), sans attente avant).

import * as IV from './fpl_ivao.js';

export const HOST = 'https://my.vatsim.net/pilots/flightplan';

export const TX = {
  button: ['Copier et ouvrir VATSIM ↗'],
  line: ['VATSIM n’a pas de préremplissage officiel : le plan est copié, à saisir sur sa page.'],
  offline: ['Hors connexion : la page de VATSIM ne peut pas s’ouvrir.'],
  // les quatre phrases de la copie (copy_said.js), « Plan de vol copié, page de VATSIM ouverte » à la place de « Route copiée »
  said: {
    copied: ['Plan de vol copié, page de VATSIM ouverte.'], // SOG-0771 : la tête d'un verdict gardé redit daté
    copyChecked: ['Plan de vol copié, page de VATSIM ouverte. Le contrôle y trouve {n} écart(s) : voir sous la route.'],
    copyCheckOk: ['Plan de vol copié, page de VATSIM ouverte. Contrôle : aucun écart détecté.'],
    copyIncomplete: ['Plan de vol copié, page de VATSIM ouverte. Contrôle incomplet faute de données : à vérifier sous la route.'],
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

/** Les boutons des deux réseaux, à poser à côté de « Copier pour Eurocontrol » (voir l'en-tête). */
export function netRow(ctx, ivaoUrl, tt, esc) {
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
    });
  return {
    btn: iv.btn + vs.btn,
    line: iv.line + vs.line
  };
}

/** Ouvre l'onglet de VATSIM après le départ de la copie, et rend la copie (voir l'en-tête). */
export function copyOpen(copying, url) {
  if (url) window.open(url, '_blank', 'noopener,noreferrer');
  return copying;
}
