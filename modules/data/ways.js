// V3 data — les QUATRE VOIES d'une source, en un seul endroit (le mot de l'utilisateur, 24 déc. 2026 : « Dans données, comme pour tout le reste :
// * téléchargement auto * Téléchargement manuel * Lire le dossier téléchargements * Choisir le fichier. Toutes les sources doivent être uniformes sur ce modèle. »).
// Une ligne de source n'invente plus ses gestes : elle demande ici lesquels existent, dans cet ordre, et pourquoi un manque est justifié.
//
//   auto    « Téléchargement automatique » : le lanceur prend le fichier lui-même, sans qu'on le lui demande pour cette source (« Mettre à jour », l'entrée en vigueur d'un cycle, une demande de l'écran) ;
//   manual  « Télécharger maintenant » : un bouton, sur la ligne, qui télécharge ce fichier tout de suite ;
//   folder  « Prendre le fichier téléchargé » : le lanceur lit le dossier Téléchargements (le motif du nom vient du lanceur, jamais de la page) ;
//   choose  « Choisir le fichier… » : le sélecteur du système ; le lanceur reconnaît le fichier à son CONTENU (tout fichier lu est une entrée non fiable).
//
// Chaque voie d'une source vaut `1` (elle existe sur l'écran) ou un CODE FERMÉ (WHY) : pourquoi elle n'y est pas. La table est ÉCRITE ici (OWN) pour les sources qui ne sont pas des profils ; celle d'un profil se DÉDUIT
// de sa voie d'entrée (l'index généré, sources_index.js) et du catalogue (frame/aerodb/catalogue.js) : un profil ajouté a ses quatre voies sans qu'on touche à ce fichier. Le cas K3219 refuse une source du catalogue
// sans ligne ici, un code hors de la liste, une voie manquante.
//
// Dessin (la règle du bouton éteint, SPEC § 6.5) : voie `1` → bouton, éteint avec sa cause écrite UNE fois quand un préalable que le pilote peut lever manque (pas de lanceur, travail en cours, rien de coché) ;
// code `page`, `access`, `open`, `no-file` → RIEN n'est dessiné (rien à faire : le lien de la page, ou le geste d'une autre voie, est déjà là) ; code `not-built` / `no-reader` → rien n'est dessiné non plus : c'est
// un manque du code, dit ici et au tableau du lot, jamais à l'écran. Pur : aucun accès à la page, au lanceur ni au réseau.
import {
  sourcesIndex
} from './sources_index.js';

/** Les quatre voies, dans l'ordre de l'écran. */
export const WAYS = Object.freeze(['auto', 'manual', 'folder', 'choose']);
/** Pourquoi une voie n'existe pas pour une source (liste FERMÉE ; le texte est celui de la table du lot, pas de l'écran).
 *  page : l'éditeur ne donne le fichier que sur une page (commande, inscription, compte, adresse instable) : le lien de cette page est montré, rien d'autre ;
 *  access : il faut l'accès personnel de l'utilisateur (EAD) : jamais « automatique » ni sans son geste ;
 *  open : le fichier est ouvert et le lanceur le prend seul : aucun fichier à la main n'est jamais nécessaire, et la prise fait partie du geste de la ligne (VATSIM : « Construire », jamais un bouton de plus, SOG-0914) ;
 *  no-file : il n'y a aucun fichier à prendre (une donnée calculée, lue sur le réseau à la construction, ou un réglage du poste) ;
 *  licence : le fichier est un document officiel à en-tête : il n'entre jamais dans la suite, seul son lien (catalogue, https, nouvel onglet) ;
 *  delivered : la liste compilée est LIVRÉE avec la suite (« Livré avec la suite. ») : il n'y a rien à télécharger ; les voies fichier la mettent à jour en écrivant par-dessus dans le dépôt des données ;
 *  no-reader : le lanceur n'a aucun lecteur d'un fichier déposé pour cette source (à écrire) ;
 *  not-built : le geste est voulu et le lanceur sait le faire, la ligne ne l'offre pas encore (à écrire). */
export const WHY = Object.freeze(['page', 'access', 'open', 'no-file', 'licence', 'delivered', 'no-reader', 'not-built']);
/** Les codes qui ne sont PAS un manque du code : la voie est absente à bon droit. */
export const JUSTIFIED = Object.freeze(['page', 'access', 'open', 'no-file', 'licence', 'delivered']);

/** Les sources dont un fichier de Téléchargements est pris par le lanceur à ce jour, outre celles du catalogue qui le disent (`fetch.pick`) : base/pickup (sia, nats, lfv, openaip). */
const FOLDER_IDS = Object.freeze(['sia', 'nats', 'lfv', 'openaip']);
/** Les sources que « Choisir le fichier… » reconnaît à ce jour en dehors des voies de dépôt de leur profil (tools/base_upload.py, EXPECTED et les lecteurs propres). */
const CHOOSE_IDS = Object.freeze(['openaip', 'ukmil', 'dircam', 'eurocontrol_rad', 'basulm', 'registry_fr']);

/** Les sources qui ne sont pas des profils de l'index (ou que le catalogue seul ne dit pas bien) : leurs quatre voies, écrites. `1` : la voie existe sur l'écran. */
export const OWN = Object.freeze({
  // le travail route/import-rad : « Importer de Téléchargements » et « Choisir le fichier… » (SPEC § 5.7) ; EUROCONTROL ne donne ses classeurs qu'à un compte
  eurocontrol_rad: {
    auto: 'page',
    manual: 'page',
    folder: 1,
    choose: 1
  },
  // les plans d'eau BASULM : l'export du compte BASULM du pilote (SOG-0846) ; livré avec l'application, la voie fichier les met à jour
  basulm: {
    auto: 'delivered',
    manual: 'delivered',
    folder: 1,
    choose: 1
  },
  // les zones d'écopage : le document officiel à en-tête n'entre jamais (un lien) ; le lanceur sait lire le PDF déposé (scoop/import) mais l'écran n'a pas encore de ligne
  scoop: {
    auto: 'delivered',
    manual: 'licence',
    folder: 'not-built',
    choose: 'not-built'
  },
  // les pélicandromes : le fichier YAML de l'auteur (pelican/import lit Téléchargements) ; livrés avec l'application ; l'écran n'a pas encore de ligne
  pelicandromes: {
    auto: 'delivered',
    manual: 'delivered',
    folder: 'not-built',
    choose: 'not-built'
  },
  // le registre français des aéronefs : l'export de la DGAC se prend par un formulaire de leur page (registry.js : le lien, « Prendre le fichier téléchargé » = le travail registry/import, qui lit export.csv de Téléchargements, puis « Choisir le fichier… »)
  registry_fr: {
    auto: 'page',
    manual: 'page',
    folder: 1,
    choose: 1
  },
  // le synoptique monde (GFS ; la source `weather` du catalogue) : pris sur le réseau à la construction (world.js : « Construire », à la demande, au plus toutes les 6 h) ; aucun fichier à la main
  weather: {
    auto: 1,
    manual: 1,
    folder: 'no-file',
    choose: 'no-file'
  },
  // les zones VATSIM (VATSpy) : lues par « Construire » (au plus une lecture par heure) ; un fichier à la main ne servirait à rien
  vatsim: {
    auto: 1,
    manual: 'open',
    folder: 'no-file',
    choose: 'no-file'
  },
  // les routes NAT du jour : lues à l'étape Route d'un vol transatlantique, jamais à la main
  nat: {
    auto: 'no-file',
    manual: 'no-file',
    folder: 'no-file',
    choose: 'no-file'
  },
  // le module compilé du moteur de route (forme archive ; le pli « Moteur de route », engine.js) : le complément se prend sur la page de la version, puis dans Téléchargements ou par le sélecteur
  route_core: {
    auto: 'page',
    manual: 'page',
    folder: 1,
    choose: 1
  },
  // le dossier d'X-Plane : un réglage de ce poste, pas un fichier à prendre
  xplane: {
    auto: 'no-file',
    manual: 'no-file',
    folder: 'no-file',
    choose: 'no-file'
  },
  // le paquet eAIP du SIA (cartes AD 2 et atlas des VAC) : le SIA ne le livre que par un panier avec une licence à accepter (le lien de sa page) ; « Prendre le fichier téléchargé » = base/charts-build ; aucun lecteur d'un envoi choisi
  eaip_fr_package: {
    auto: 'page',
    manual: 'page',
    folder: 1,
    choose: 'not-built'
  },
  // les cartes VAC du SIA : les PDF « AD-2.*.pdf » de Téléchargements ; aucun envoi choisi ne les reconnaît encore
  vac: {
    auto: 'page',
    manual: 'page',
    folder: 1,
    choose: 'not-built'
  }
});

const REASON = (c, fallback) => WHY.includes(c) ? c : fallback;

/** Les quatre voies d'une source : { auto, manual, folder, choose }, chacune `1` ou un code de WHY.
 *  `facts` : { intake (la voie d'entrée de son profil, ou []), fetch (le `fetch` du catalogue, ou null), own (une entrée d'OWN) }.
 *  Une source de OWN dit tout elle-même ; sinon la table se déduit :
 *   auto    : `fetch` en tête de la voie d'entrée, ou le catalogue dit « le lanceur le prend » ; sinon `access` (l'EAD d'abord) ou `page` (un dépôt seul) ;
 *   manual  : un téléchargement du lanceur (`fetch`) ou une lecture par l'EAD ; sinon `page` ;
 *   folder  : le catalogue dit « pris dans Téléchargements » (`fetch.pick`, `fetch.how: pick`) ou base/pickup la prend ; sinon `not-built` s'il y a une voie de dépôt, `open` si le lanceur prend seul, `no-reader` sinon ;
 *   choose  : une voie de dépôt du profil, ou un lecteur propre (CHOOSE_IDS) ; sinon `open`, `access` (l'EAD seul) ou `no-reader`. */
export function waysOf(id, facts = {}) {
  const own = facts.own ?? OWN[id];
  if (own) return Object.fromEntries(WAYS.map(w => [w, own[w] === 1 ? 1 : REASON(own[w], 'not-built')]));
  const intake = Array.isArray(facts.intake) ? facts.intake : [],
    fetch = facts.fetch ?? null,
    launcher = intake[0] === 'fetch' || (intake.length === 0 && fetch?.how === 'launcher'),
    deposit = intake.some(w => String(w).startsWith('deposit-')),
    ead = intake.includes('ead'),
    picked = fetch?.how === 'pick' || !!fetch?.pick || FOLDER_IDS.includes(id),
    chooses = deposit || CHOOSE_IDS.includes(id);
  return {
    auto: launcher ? 1 : ead ? 'access' : 'page',
    manual: launcher || intake.includes('fetch') || ead || fetch?.how === 'launcher' ? 1 : 'page',
    folder: picked ? 1 : deposit ? 'not-built' : launcher ? 'open' : 'no-reader',
    choose: chooses ? 1 : launcher ? 'open' : ead ? 'access' : 'no-reader'
  };
}

/** Les quatre voies d'une source de l'écran d'après l'index lu et le catalogue (`cat` : l'entrée du catalogue de la source, ou null). */
export function waysFor(id, cat = null, idx = sourcesIndex()) {
  const prof = idx.find(s => s.id === id);
  return waysOf(id, {
    intake: prof ? prof.intake : [],
    fetch: cat?.fetch ?? null
  });
}

/** Les voies à DESSINER, dans l'ordre : celles qui existent (`1`). Les autres ne sont jamais dessinées (voir plus haut). */
export const drawnWays = ways => WAYS.filter(w => ways?.[w] === 1);
/** Les voies qui manquent au code : [{ way, why }] pour `not-built` et `no-reader` (le tableau du lot en vit, l'écran ne les dit pas). */
export const gaps = ways => WAYS.filter(w => ways?.[w] === 'not-built' || ways?.[w] === 'no-reader').map(w => ({
  way: w,
  why: ways[w]
}));

/** Les PARTIES de la ligne des voies d'une source, le seul gabarit (l'ergonome, 26 déc. 2026 : les voies se lisent dans la source OUVERTE, dans l'ordre ; la ligne fermée ne change pas) :
 *  { head, body, drawn } — `head` : la phrase de la voie 1 (ce que la ligne fermée montre) ; `body` : les voies 2 à 4 dans un bloc `d-ways` (un `div` : les phrases EAD de la famille sont des paragraphes) ; `drawn` : les voies dessinées (pour les cas).
 *  La famille de la source (une fiche de pays, la route, les plans d'eau…) donne ce que fait chaque geste ; le gabarit dit lesquels, dans quel ordre, éteints ou non, et jamais deux fois la même cause.
 *  `o` : { esc (l'échappement de la page), words: { autoOn, autoOff, delivered, page } (les mots de l'écran, déjà traduits), pageUrl (https, ou ''), gestures: { manual, folder, choose } chacun { label, attrs, off, why (HTML, ou '') },
 *  access (le HTML des phrases EAD de la famille, ou ''), note (« © BASULM » : ce qui suit « Livré avec la suite. », ou '') }.
 *  Voie 1 : `1` → autoOn ; `delivered` → delivered (+ note) ; `page`, `access`, `licence` → autoOff ; toute autre cause : rien.
 *  Voie 2 : `1` → le bouton ; `page`, `licence` → le lien « Ouvrir la page de l'éditeur » (si pageUrl) ; `access` → o.access ; les autres causes : rien.
 *  Voies 3 et 4 : `1` → le bouton (si la famille donne le geste) ; toute cause : rien (aucune phrase grise par ligne : la justification vit ici et dans l'aide). */
export function waysParts(sid, ways, o = {}) {
  const esc = o.esc ?? (x => String(x)),
    w = ways || {},
    words = o.words || {},
    g = o.gestures || {},
    drawn = [],
    causes = [],
    cells = [];
  const sentence = w.auto === 1 ? words.autoOn : w.auto === 'delivered' ? `${words.delivered || ''}${o.note ? ` ${o.note}` : ''}`.trim() : ['page', 'access', 'licence'].includes(w.auto) ?
    words.autoOff : '';
  if (sentence) drawn.push('auto');
  const button = way => {
    const x = g[way];
    if (w[way] !== 1 || !x || typeof x.label !== 'string' || !x.label) return;
    drawn.push(way);
    if (x.off && x.why && !causes.includes(x.why)) causes.push(x.why);
    cells.push(`<button type="button"${x.cls ? ` class="${esc(x.cls)}"` : ''} data-way="${way}"${x.attrs ? ` ${x.attrs}` : ''}${x.off ? ' disabled' : ''}>${esc(x.label)}</button>`);
  };
  if (w.manual === 1) button('manual');
  else if ((w.manual === 'page' || w.manual === 'licence') && /^https:\/\//.test(o.pageUrl || '') && words.page) {
    drawn.push('manual');
    cells.push(`<a data-way="manual" href="${esc(o.pageUrl)}" target="_blank" rel="noopener noreferrer">${esc(words.page)}</a>`);
  } else if (w.manual === 'access' && o.access) {
    drawn.push('manual');
    cells.push(o.access);
  }
  button('folder');
  button('choose');
  const body = cells.length ? `<div class="d-ways d-zact" data-ways="${esc(sid)}" data-ways-drawn="${drawn.filter(x => x !== 'auto').join(' ')}">${cells.join(' ')}${causes.length ? ` ${causes.join(' ')}` : ''}</div>` : '';
  return {
    head: sentence ? esc(sentence) : '',
    body,
    drawn
  };
}
