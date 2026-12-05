// V3 missions — l'écran de l'éditeur de missions (SOG-0287 ; sorti de module.js le 17 nov. 2026, sans changement de comportement, pour
// devenir l'atelier : SOG-0444, modules/missions/EDITOR.md). Propriétaire : la session « Création de missions ». Le calcul pur est dans
// editor.js, les textes de cette session dans editor_texts.js ; ceux des six étapes (TX) et les règles de style restent dans module.js.
//
// API :
//   init(tools) : une fois, au chargement de module.js — ce que l'écran emploie du module et qui y reste (partagé avec la liste, la
//     fiche et le registre) : REGISTRY, TX, allRows, coSelect, cut, draw, esc, famChoices, famHtml, famLetter, regLoad,
//     subChoices, yamlFile ; et state() → l'état du module en cours (réaffecté à chaque montage).
//   edClick, edHtml, edInput : l'écran (s.ed), une saisie, un clic « ed… » — appelés par l'aiguillage de module.js.
//   edAfter(s | null) : après chaque dessin, et au démontage — la carte du socle (voir « La carte ») ; le brouillon (voir « Le brouillon »).
//   La reprise d'un brouillon : un bouton `data-do="eddraft" data-key="<CLE>"` touché pendant que le registre est ouvert (l'aiguillage
//     de module.js rend à edClick tout « ed… ») ; la liste des brouillons et leur effacement : draft.js (listDrafts, dropDraft).
//
// La carte (SOG-0444, lot P2, première brique) : la mission dessinée sur le socle de carte de la suite (editor_map.js) dans un cadre de
// taille fixe, le croquis dessous tant qu'elle n'est pas là (et sans carte) ; module.js appelle edAfter(s) après chaque dessin (la
// carte, qui vit dans un hôte à elle, est reposée) et edAfter(null) au démontage (elle est retirée).
// Les outils (deuxième brique) : au-dessus de la carte, Sélection, Point, Zone, Objet (s.ed.tool ; pris en main SUR PLACE), « Annuler le
// geste » (s.ed.mapUndo : createUndo du socle, les états des lignes des Lieux d'avant chaque geste de la carte) et « Recentrer » ; le
// lieu choisi (s.ed.mapSel, son rang) ; les gestes finis de la carte retouchent les lignes par ED.newPlace, movePlace, placeRadius.
// Le contour (troisième brique) : la forme d'une zone dans sa fiche (« Changer en polygone » / « Changer en cercle » : ED.toContour,
// toRound) ; les sommets du contour choisi sur la carte (ED.moveVertex, insertVertex ; s.ed.mapVertex : le sommet choisi, pour
// « Retirer ce sommet ») ; « Dessiner sur la carte » depuis la fiche d'un tiroir (s.ed.drawFor : sa lettre — ce qui est posé devient sa
// clé) ; une ligne de l'itinéraire ouverte est le lieu choisi sur la carte.
// Tracé (push 3b) : la route du départ, dans les lignes de l'itinéraire (s.ed.route : ses identifiants retouchés, ED.withRoute dans
// edDoc) ; l'outil « Tracé » de la carte ajoute le lieu touché à la route choisie — celle du départ, ou la suite de route du tiroir
// choisi dans le déroulé — et reste en main ; la suite de route du tiroir choisi est dessinée sur la carte.
// Les repères de la base aéronautique : quand la vue s'arrête (au zoom 7 et au-delà), l'écran demande à ctx.aerodb les aérodromes,
// balises, points et points VFR du cadre et les rend à la carte (EM.refData les borne) ; un repère touché en Sélection (s.ed.mapRef)
// dit ce qu'il est dans la ligne et « Ajouter comme point » se montre à côté — le toucher ne crée rien.
// « Chercher un repère » par son nom : un champ sous le cadre (s.ed.refSeek, s.ed.seekRows) ; la vue se centre sur le repère trouvé,
// dit et cerclé comme un repère touché (edRefSeek, edSeekGo) — la base confirme chaque candidat, jamais un lieu à marqueur local.
// « Vue du pilote » (SOG-0448) : le sélecteur « Vue de la carte » sous le cadre (s.ed.mapView : -1 tout, 0 au départ, n après le
// tiroir n) ; en vue du pilote la carte ne dessine que ce que MS.pilotView garde (edPilotRows) et ne fait que montrer.
// Les outils en icônes (SOG-0471, points 1 à 3) : chaque outil, « Annuler le geste », « Rétablir », « Recentrer », « Rapide » et
// « Relief » est un bouton du jeu d'icônes de la suite (frame/lib/icons.js : ED_ICONS, l'icône de « Recentrer » est celle de la Carte),
// avec son nom lu (aria-label) et en infobulle (title) en quatre langues. Tant qu'une icône du jeu manque, les boutons gardent leur nom
// écrit (edIcons : tout ou rien, jamais une rangée mêlée). L'outil « Zone » porte la forme de la zone qu'il pose (s.ed.zoneShape :
// 'round' ou 'contour', ED.toContour) ; un second toucher sur l'outil déjà choisi, ou un appui long (edToolHold), en change.
// « Rétablir » (s.ed.mapRedo, le même createUndo, les mêmes états qu'« Annuler le geste » : edMapSnap) rejoue le dernier geste annulé ;
// tout geste neuf, toute retouche de la fiche le vide (edUndoClear).
// « Placer l'avion ici » : pendant un essai des clés, un bouton à côté de la ligne de l'outil (s.ed.trial.putting) ; le toucher suivant
// de la carte ajoute une pose à s.ed.trial.puts ({ min, lat, lon } à la minute du curseur) ; le moteur de l'essai la joue.
//
// L'écran (SOG-0444, lot P1 ; modules/missions/EDITOR.md « Porting the workshop ») : la carte de la mission (lot P1 : le croquis des
// lieux, sans outil) et le déroulé (« Au départ », puis les tiroirs du fichier, lus tels quels) ; la fiche du départ — les six étapes
// en six groupes repliables, un seul déplié (s.ed.step ; '' : tous repliés) ; le pied : « Enregistrer », « À compléter (n) » qui ouvre
// la liste nommée, « Annuler ». Rien de ce qu'on peut presser n'est redessiné pendant la frappe (SOG-0449 : edRefresh).
//
// Les tiroirs (SOG-0445) : une ligne du déroulé se touche (s.ed.sel : 'start', ou la lettre du tiroir) et la fiche du tiroir prend la
// place de celle du départ — la clé, les textes, la suite de route ; « ＋ Tiroir » ; « Retirer ce tiroir ». Les lignes des tiroirs
// (s.ed.drawers, editor_drawers.js) ne sont créées qu'à la première retouche et s'écrivent dans edDoc avant que les références
// suivent les lieux ; ils comptent dans « À compléter ».
// Le déroulé est une LISTE VERTICALE (SOG-0467 ; l'utilisateur : « je préfère réduire le texte secondaire et étirer en hauteur ») — les
// lignes de liste de la suite (f-list, f-item, celles de la liste des missions) : « Au départ », un tiroir par ligne (sa marque, « Tiroir n
// · son titre », sa clé en une ligne), « ＋ Tiroir · Choisir une brique » ; aucun défilement en largeur.
// La fenêtre des briques (SOG-0508, le geste de la maquette de l'utilisateur ; elle remplace le choix « sur place » de SOG-0467) :
// « ＋ Tiroir » ouvre une fenêtre modale « Choisir une brique de tiroir » (s.ed.kinds = 'new') — la boîte du cadre (.f-modal), posée
// dans document.body (KW, kwSync après chaque dessin : la vue du cadre est un conteneur de requêtes, une boîte « fixed » posée dans le
// module n'en sortirait pas), plein écran au téléphone. Elle porte « Fermer » (Échap aussi : rien n'est créé), « Rechercher une
// brique… » (s.ed.kq : la liste seule est refaite à la frappe), une ligne de compte (familles et briques proposées, appareil, famille
// de la mission) et la liste en plis de la suite (frame/lib/fold.js, importé ici ; s.ed.kfold retient ce que
// l'auteur ouvre ou ferme) — « Actions transverses » d'abord (les briques de toute mission), puis les thèmes de la maquette › une
// famille › ses briques, puis « Une clé seule » (DR.offered : une clé sans texte). Seules les briques dont le vol juge la clé
// (SOG-0500 (c)) ; le catalogue livré (modules/missions/catalog.yaml, lu une fois par page par edCatalog, borné par CAT.readCatalog).
// UN toucher sur une brique crée le tiroir (CAT.drawerFrom : sa clé — ce que DR.keyed devine, rien n'est inventé : les lieux restent
// « à placer » —, son titre, son message et son heure de repli), ferme la fenêtre, choisit le tiroir (sa fiche s'ouvre, son titre en
// main) et le dit dans une notification qui porte « Annuler » (edAddUndo) ; douze tiroirs au plus. « Changer la clé », dans la fiche
// d'un tiroir, ouvre LA MÊME fenêtre (s.ed.kinds = 'drawer') : une brique y change la clé et ses réglages, jamais les textes de
// l'auteur ; une clé seule, la clé (DR.keyed).
// Le modèle de la mission (lot « modèles de mission », décisions B et D ; la variante #modele de la maquette) : dans l'atelier ENTIER,
// une ligne sous le titre dit le modèle (« Modèle : Recherche sur un glacier », ou « aucun ») et porte « Changer de modèle » (« Choisir
// un modèle » sans modèle), qui ouvre SUR PLACE la liste des modèles (s.ed.modelOpen) : ceux du catalogue livré puis les modèles
// personnels du pilote (s.ed.mine, edMine), du TYPE de la mission (sa famille, choisie d'abord ; un modèle sans type va à toute
// famille). Un modèle touché qui remplacerait quelque chose le dit avant, par la question du cadre (ses groupes « Remplacé » et
// « Gardé » : CAT.modelChange) ; il pose ses tiroirs et ses lieux « à placer » (CAT.applyModel) et la clé `mission_model` { id, placed }
// (s.ed.model, écrite par CAT.withModel dans edDoc ; undefined : celle du fichier, inchangée). Les lieux posés par l'ancien modèle et
// placés depuis restent, comme les lieux de l'auteur ; le Cadre, les Équipes, le Récit, les Risques et la Chronologie ne bougent pas.
// « Enregistrer comme modèle » (décision C), sur la même ligne, dans l'atelier ENTIER seulement : un nom demandé (la question du cadre),
// puis le fichier pilot/<TRI>/modeles/<id>.yaml écrit par ctx.data.put (comme edSave écrit une mission ; il part avec l'envoi groupé) —
// les tiroirs complets et les lieux sans position (CAT.modelFromSession), ni identifiant de mission, ni équipes, ni indicatifs ; relu par
// CAT.readCatalog avant d'être écrit. Le même nom remplace le modèle après la question du cadre (l'historique du dépôt des données garde
// l'ancien) ; le nom d'un modèle de la suite est refusé. Le modèle écrit est relu aussitôt parmi « Vos modèles » (edMine).
//
// « Itinéraire » dans la colonne de droite (SOG-0482, lot 1) : UNE liste ordonnée (edItinHtml, ED.itinRows) — le départ, les lieux de la route du départ, chaque
// tiroir suivi, en retrait, du lieu que sa clé cite et de sa suite de route, l'arrivée, puis « Hors itinéraire » ; la fiche de la ligne touchée s'ouvre SOUS elle (un
// seul pli à la fois) et les flèches de la route sont dans cette fiche. Carte et liste sont liées : un lieu touché sur la carte ouvre sa ligne et la fait venir à
// l'écran (edPlShow) ; une ligne touchée choisit le lieu sur la carte. La fiche « Mission » est toujours présente, sous la liste. Au téléphone, le cadre se met sous la carte.
//
// Moins de texte (SOG-0467, l'avis de l'ergonome qui fait règle : on COUPE plutôt que rapetisser) : une phrase d'explication ne reste à
// l'écran que dans un état vide, une alerte ou une question ; les autres sont dans l'aide « Comment s'en servir » (missions-editor). Au
// plus UNE ligne de texte secondaire par groupe (une carte, un groupe de la fiche, la rangée d'outils de la carte), à la taille de
// f-muted, jamais plus petite ; la ligne qui dit le contenu d'un groupe ne se montre que replié. EDITOR.md § 7 octotricies.
//
// L'atelier voilé (SOG-0459 ; l'utilisateur, 18 nov. : « l'existence même des tiroirs est cachée par défaut, à tout le monde, auteur
// compris ; on choisit de dévoiler ») : une mission EXISTANTE ouverte par « Modifier » ou « Dupliquer » s'ouvre voilée (s.ed.veil,
// ED.veiledAt : sauf `state().fullView === true`) ; une mission créée est entière. Voilé, l'atelier ne montre que ce que le pilote voit
// au départ : le déroulé dit « Au départ » seul et porte « Dévoiler la mission complète » (sur TOUTE mission voilée : sa présence ne
// dit rien) ; ni tiroir, ni « Vue de la carte », ni essai ; les Lieux, la carte, le croquis, la route, les listes de lieux et
// « À compléter » ne montrent que les lignes que ED.veilHidden ne cache pas (s.ed.veilHide, pris à l'ouverture). LE VOILE EST UN
// FILTRE D'AFFICHAGE : les lignes cachées restent dans s.ed.places à leur rang, jamais retirées ni retouchées ; les tiroirs ne sont
// pas chargés (s.ed.drawers reste nul : ils ne sont pas réécrits). Pour TOUS les lieux d'une mission existante, la même règle : textes
// et positions se retouchent, retirer un lieu ou changer son identifiant demande de dévoiler (une notification, la même phrase) ; un
// lieu ajouté dans la séance (i = -1) se retire et se renomme librement.
//
// Départ et Arrivée du Cadre (SOG-0465) : LE champ de terrain de la suite, celui de Carburant (frame/lib/ad_field.js, appelé tel quel :
// sa complétion, sa liste, la ligne « XTST — Base Test » sous le champ). Un bloc par montage de l'atelier (edAd : créé au premier
// dessin, arrêté hors de l'atelier et au démontage, edAfter) ; module.js ne rend à l'atelier que input, change et click d'un bouton
// « ed… » : l'atelier pose ses propres écoutes (keydown, focusout, pointerdown, click) sur s.el, une fois par montage, et rend la
// main au bloc d'abord dans edInput. Le champ montre le CODE d'un terrain (ED.fieldText), le texte tel qu'écrit d'un lieu qui n'en est
// pas un ; un texte ne passe en majuscules et n'est un terrain que si la base le connaît (AD.known) ; ce qui est écrit ne change pas de
// forme (ED.withCadre) et rien ne l'est tant que le champ n'est pas touché.
//
// Un point tournant, une cible, un rendez-vous se choisissent aussi parmi les points de la base (SOG-0480) : le champ NOM de leur fiche
// est un SECOND bloc du même champ commun (createAdField, `points: true`, `near()` : la position du lieu, sinon le centre de la carte,
// sinon le départ), comme Départ et Arrivée. Un texte libre y reste tel quel ; le choix rend le CODE (le nom du lieu, comme « Ajouter
// comme point ») et la POSITION de la base (lat, lon du lieu) ; le format du fichier ne change pas (id, name, lat, lon). Écoutes, arrêt :
// celles du bloc des terrains (edAd), la liste cherchée dans la fiche (data-adform).
//
// L'indicatif d'une équipe (SOG-0488) : le champ d'indicatif de la suite (frame/lib/callsign_field.js), un TROISIÈME bloc du même montage, créé
// par edAd et branché sur les mêmes écoutes (celles dont la cible est dans [data-edteams]) ; le choix écrit l'indicatif et, quand un seul type
// est connu, le type OACI de la ligne (évènement input, que edInput enregistre) ; rien n'est écrit tant que l'auteur ne tape ni ne choisit.
//
// Le brouillon (SOG-0486 ; l'utilisateur : « Ne jamais enregistrer, même après beaucoup d'étapes, c'est gênant ») : l'atelier garde la
// mission en cours SUR L'APPAREIL (draft.js : cache/missions/draft_<CLE>.json, la politique `cache` du cadre, jamais publiée) — après
// chaque dessin et chaque frappe (edAfter, edRefresh) un écrit est demandé, au plus un par seconde (edDraftSoon), fait seulement si
// l'atelier est « changé » au sens de la question de sortie (edDirty, le même test que ctx.unsaved) et si le document diffère du
// dernier écrit ; une dernière fois à la sortie de l'atelier (edLeave, et le démontage du module : edAfter(null)). Le texte est celui
// qu'« Enregistrer » écrirait (edSaveCadre, edDoc, ED.yamlText), voilé ou non. « Enregistrer » réussi efface le brouillon ; « Quitter
// sans enregistrer » le garde. « eddraft » (edResume) rouvre l'atelier sur un brouillon, dans son mode : une modification relit le
// fichier de la mission (le point de comparaison de « changé ») puis prend le document du brouillon ; une création ou une copie le
// prend tel quel (une copie reste voilée). Le contrat pour le registre : EDITOR.md § 7 octoquadragies.
//
// L'essai des clés (SOG-0444, lot P4) : « Essayer les clés », dans l'en-tête du déroulé, met le volet de l'essai à la place de la
// fiche (s.ed.trial : { on, min, max, speed, alt, declares, hands }) ; le calcul est celui de editor_trial.js sur le document de la
// séance ; la carte se déplie d'elle-même et montre l'avion et sa trace ; chaque carte du déroulé dit « ouvert à H + 6 min » ou
// « fermé » ; rien n'est écrit dans la mission.
import {
  createCallsignField
} from '../../frame/lib/callsign_field.js'; // SOG-0488 : le champ d'indicatif de la suite (les Équipes)
import * as ADD from './add.js';
import * as CAT from './catalog.js'; // le catalogue des briques et des modèles (lot « modèles de mission »)
import * as DF from './draft.js'; // SOG-0486 : le brouillon de l'atelier, sur l'appareil
import * as DR from './editor_drawers.js';
import * as ED from './editor.js';
import * as EF from './editor_flow.js'; // SOG-0620 : le déroulé (lignes d'événement, écriture)
import * as FV from './editor_flow_view.js'; // SOG-0620 : le bloc « Déroulé » et la fiche d'un événement
import * as EM from './editor_map.js';
import {
  createUndo
} from '../maps/lib/map_edit.js';
import * as MS from '../../frame/lib/mission.js';
import * as MT from '../../frame/lib/mission_themes.js';
import * as IC from '../../frame/lib/icons.js';
// SOG-0508 : les plis de la fenêtre des briques (fold, wireFolds) ; le fichier est dans meta.files de module.js (cas I26)
import * as FD from '../../frame/lib/fold.js';
import *
as RO from '../../frame/lib/reorder.js'; // SOG-0482 (lot 3) : LE bloc des flèches « ↑ Plus tôt » / « ↓ Plus tard » (V3 Frame) — trois listes simples
import * as RG from './registry.js';
import * as SK from './skeleton.js'; // SOG-0664 : le squelette de « Créer une mission »
import * as TR from './editor_trial.js';
import {
  createAdField
} from '../../frame/lib/ad_field.js'; // SOG-0465 : le champ de terrain de la suite (Départ, Arrivée), celui de Carburant
import {
  foldLower
} from '../../frame/lib/text.js'; // SOG-0508 : la recherche de la fenêtre des briques (accents et capitales ignorés)
import {
  EDTX,
  citedText,
  removedText,
  todoText
} from './editor_texts.js';

let REGISTRY, TX, allRows, coSelect, cut, draw, esc, famChoices, famHtml, famLetter, regLoad, subChoices, yamlFile, state;

/** Reçoit de module.js ce que l'écran en emploie (voir l'en-tête). */
export function init(tools) {
  ({
    REGISTRY,
    TX,
    allRows,
    coSelect,
    cut,
    draw,
    esc,
    famChoices,
    famHtml,
    famLetter,
    regLoad,
    subChoices,
    yamlFile,
    state
  } = tools);
}

/** Le catalogue livré (catalog.yaml) : la promesse de sa lecture, une fois par page (une lecture en échec la laisse à refaire). */
let CATALOG = null;

/** Lit le catalogue livré (une fois par page) et le pose dans la séance (s.ed.cat) ; refusé ou absent (hors ligne sans copie) : un
 *  catalogue vide — l'atelier marche sans briques. À son arrivée, l'écran n'est redessiné que si la fenêtre des briques ou la liste des
 *  modèles est ouverte (jamais un champ en cours de frappe : la fenêtre ne réécrit son contenu que s'il change, kwSync). */
async function edCatalog(s) {
  const e = s.ed;
  if (!e) return;
  if (!CATALOG) CATALOG = (async () => {
    try {
      if (!globalThis.jsyaml) await edYamlReady();
      const r = await s.ctx.net.fetch(new URL('./catalog.yaml', import.meta.url).href, {
        cache: 'no-cache'
      });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return CAT.readCatalog(await r.text(), globalThis.jsyaml);
    } catch {
      CATALOG = null; // à relire à la prochaine ouverture de l'atelier
      return CAT.readCatalog('');
    }
  })();
  const cat = await CATALOG,
    mine = await edMine(s);
  if (state() !== s || s.ed !== e) return;
  e.cat = cat;
  e.mine = mine;
  if (['new', 'drawer'].includes(e.kinds) || e.modelOpen) return draw(s);
  // la ligne du modèle dit son nom, désormais connu : sur place (aucun bouton n'est remplacé)
  const name = s.el?.querySelector('[data-atmodelname]');
  put(name, edModelLine(s));
}

/** Les modèles personnels de ce pilote (pilot/<TRI>/modeles/<id>.yaml, écrits par « Enregistrer comme modèle ») : chacun lu par le même
 *  CAT.readCatalog que le catalogue (une entrée non fiable : n'importe quel appareil du pilote a pu l'écrire), vingt fichiers au plus,
 *  un modèle par fichier, dont l'identifiant est celui du nom du fichier ; sans trigramme, aucun. */
async function edMine(s) {
  const path = CAT.modelPath(s.ctx.identity?.trigram, 'x');
  if (!path) return [];
  const prefix = path.slice(0, -'x.yaml'.length),
    re = /^pilot\/[A-Z]{3}\/modeles\/([a-z0-9-]{1,40})\.yaml$/,
    list = await Promise.resolve().then(() => s.ctx.data.list(prefix)).catch(() => null),
    paths = (Array.isArray(list) ? list : []).filter(p => typeof p === 'string' && p.startsWith(prefix) && re.test(p)).sort().slice(0,
      CAT.LIMITS.models),
    out = [];
  if (paths.length && !globalThis.jsyaml) await edYamlReady();
  for (const p of paths) {
    const r = await Promise.resolve().then(() => s.ctx.data.read(p)).catch(() => null),
      v = r?.value ?? r?.text ?? null,
      m = CAT.readCatalog(typeof v === 'string' ? v : '', globalThis.jsyaml).models[0];
    if (m && m.id === re.exec(p)[1]) out.push({
      ...m,
      own: true
    });
  }
  return out;
}

/** Le modèle de la séance : celui posé dans la séance (s.ed.model), sinon celui du fichier (CAT.modelOf) ; null : aucun. */
const edModelNow = e => e.model !== undefined ? e.model : CAT.modelOf(e.base);

/** Un modèle lu (le catalogue d'abord, puis les modèles personnels) par son identifiant ; `own` : parmi les personnels seulement. */
function edModelFind(e, id, own = null) {
  const all = [...(own === true ? [] : e.cat?.models || []), ...(own === false ? [] : e.mine || [])];
  return all.find(m => m.id === id) || null;
}

/** Le texte de la ligne du modèle : « Modèle : <son titre> » (son identifiant tant que le catalogue n'est pas lu), « Modèle : aucun ». */
function edModelLine(s) {
  const e = s.ed,
    now = edModelNow(e),
    m = now ? edModelFind(e, now.id) : null;
  return s.tt(EDTX.mdLine, {
    name: !now ? s.tt(EDTX.mdNone) : m ? CAT.textIn(m.title, s.ctx.lang?.() || 'fr') : now.id
  });
}

/** La ligne du modèle sous le titre (l'atelier entier seulement), et sous elle, ouverte, la liste des modèles (edModelListHtml). */
function edModelHtml(s) {
  const e = s.ed;
  if (e.veil) return '';
  return `<div class="ms-atmodel" data-atmodel><p class="ms-atmodelline"><span class="f-muted" data-atmodelname>${esc(edModelLine(s))}</span> <span class="ms-nowrap"><span aria-hidden="true">· </span><button type="button" class="f-linkbtn" data-do="edmodel" aria-expanded="${!!e.modelOpen}">${esc(s.tt(edModelNow(e) ? EDTX.mdChange : EDTX.mdChoose))}</button></span> <span class="ms-nowrap"><span aria-hidden="true">· </span><button type="button" class="f-linkbtn" data-do="edmodelsave"${e.busy ? ' disabled' : ''}>${esc(s.tt(EDTX.mdSave))}</button></span></p>${e.modelOpen ? edModelListHtml(s) : ''}</div>`;
}

/** La liste des modèles du type de la mission : un modèle sans type va à toute famille ; sans famille choisie, ceux-là seuls et une
 *  ligne qui demande la famille d'abord (l'ordre de la création : le type, puis le modèle, puis les briques). Deux groupes de sept au
 *  plus — le catalogue, puis « Vos modèles » — chacun son titre et ce qu'il pose en une ligne ; le modèle en vigueur est marqué. */
function edModelListHtml(s) {
  const e = s.ed,
    lang = s.ctx.lang?.() || 'fr',
    fam = e.cadre.family,
    fits = m => !m.type || m.type === fam,
    cur = edModelNow(e)?.id || '',
    item = m => `<button type="button" class="f-item ms-kind" data-do="edmodelpick" data-model="${esc(m.id)}" data-own="${m.own ? '1' : ''}" aria-pressed="${m.id === cur}"><b>${esc(CAT.textIn(m.title, lang))}</b><span class="f-muted">${esc(s.tt(EDTX.mdPoses, { n: m.drawers.length, m: m.places.length }))}</span></button>`,
    cat = (e.cat?.models || []).filter(fits).slice(0, 7),
    mine = (e.mine || []).filter(fits).slice(0, 7);
  return `<div class="f-list ms-kinds ms-models" data-models role="group" aria-label="${esc(s.tt(EDTX.mdList))}">${fam ? '' : `<p class="f-muted" data-modelfam>${esc(s.tt(EDTX.mdFamilyFirst))}</p>`}${cat.map(item).join('')}${mine.length ? `<p class="f-muted ms-modelsmine">${esc(s.tt(EDTX.mdMine))}</p>${mine.map(item).join('')}` : ''}<button type="button" class="f-linkbtn ms-kindoff" data-do="edmodeloff">${esc(s.tt(TX.cancel))}</button></div>`;
}

/** Le nombre de textes de la séance que le modèle écrit n'a pas gardés (un tiroir : titre, message, briefing ; un lieu : son nom) : ce que le
 *  lecteur du catalogue refuse (une balise, une adresse) ne se recopie pas ici, la différence entre ce que l'atelier avait et ce qui est
 *  écrit le dit. Un texte seulement raccourci ou nettoyé n'est pas écarté ; un titre de tiroir écarté devient « — » dans le modèle. */
function edModelDropped(drawers, places, model) {
  const txt = v => typeof v === 'string' || typeof v === 'number' ? String(v).trim() : '',
    outP = new Map((model.places || []).map(p => [p.id, p]));
  let n = 0;
  (Array.isArray(drawers) ? drawers : []).slice(0, model.drawers.length).forEach((r, i) => {
    const o = model.drawers[i] || {};
    if (txt(r.title) && txt(r.title) !== '—' && (!o.title || o.title === '—')) n++;
    if (txt(r.message) && !o.message) n++;
    if (txt(r.brief) && !o.brief) n++;
  });
  for (const p of Array.isArray(places) ? places : []) {
    const o = outP.get(p?.id);
    if (o && txt(p.name) && !o.name) n++;
  }
  return n;
}

/** « Enregistrer comme modèle » (voir l'en-tête) : le nom demandé, le fichier du modèle personnel écrit sur l'appareil, puis relu parmi
 *  « Vos modèles ». Sans trigramme, un nom sans lettre ni chiffre, le nom d'un modèle de la suite : rien n'est écrit, l'atelier le dit. */
async function edModelSave(s) {
  const e = s.ed;
  if (!e || e.veil || e.busy) return;
  const tri = s.ctx.identity?.trigram;
  if (!CAT.modelPath(tri, 'x')) return s.ctx.notify(s.tt(EDTX.mdNoTrigram), 'warn');
  const name = await s.ctx.askText(`${s.tt(EDTX.mdSaveAsk)} ${s.tt(EDTX.mdSecret)}`, { // le cadre n'a qu'un texte : la phrase « pas secret » le suit
    value: String(e.cadre.title || '').slice(0, CAT.LIMITS.title),
    ok: s.tt(EDTX.mdSaveOk),
    cancel: s.tt(TX.cancel)
  });
  if (name === null || state() !== s || s.ed !== e) return;
  const title = String(name).trim().slice(0, CAT.LIMITS.title),
    id = CAT.slug(title),
    path = CAT.modelPath(tri, id);
  if (!path) return s.ctx.notify(s.tt(EDTX.mdSaveBad), 'warn');
  if ((e.cat?.models || []).some(m => m.id === id)) return s.ctx.notify(s.tt(EDTX.mdSaveSuite, {
    name: title
  }), 'warn');
  const mine = await edMine(s);
  if (state() !== s || s.ed !== e) return;
  if (mine.some(m => m.id === id) && !(await s.ctx.ask(s.tt(EDTX.mdReplaceAsk, {
      name: title
    }), {
      ok: s.tt(EDTX.mdReplaceOk),
      cancel: s.tt(EDTX.mdReplaceKeep)
    }))) return;
  if (state() !== s || s.ed !== e) return; // l'écran a changé pendant la question
  const srcDrawers = edDrawers(e),
    srcPlaces = e.places || ED.placesOf(edDoc(e)),
    model = CAT.modelFromSession({
      id,
      title,
      family: e.cadre.family,
      drawers: srcDrawers,
      places: srcPlaces
    }),
    dropped = edModelDropped(srcDrawers, srcPlaces, model);
  if (!globalThis.jsyaml) await edYamlReady();
  const text = CAT.modelText(model, globalThis.jsyaml);
  // ce qui ne se relirait pas (un nom refusé par le lecteur, une balise) n'est pas écrit
  if (!model.title || CAT.readCatalog(text, globalThis.jsyaml).models[0]?.id !== id) return s.ctx.notify(s.tt(EDTX.mdSaveBad), 'warn');
  e.busy = true;
  draw(s);
  try {
    await s.ctx.data.put(path, text, {
      module: 'missions'
    });
    const again = await edMine(s);
    if (state() !== s || s.ed !== e) return;
    e.mine = again;
    if (dropped) s.ctx.notify(s.tt(EDTX.mdDropped, {
      n: dropped
    }), 'warn'); // le modèle est écrit, mais sans ces textes : l'atelier le dit
    else s.ctx.notify(s.tt(EDTX.mdSaved, {
      name: title
    }), 'ok');
  } catch (x) {
    s.ctx.notify(edFailText(s, x, EDTX.saveFailed, path), 'err');
  } finally {
    e.busy = false;
    if (state() === s && s.ed === e) draw(s);
  }
}

/** Un modèle touché dans la liste : ce qu'il remplace est dit d'abord, par la question du cadre (« Remplacé », « Gardé ») quand il
 *  remplace quelque chose (un tiroir, un lieu du modèle d'avant encore à placer) ; sur oui, ses tiroirs et ses lieux sont posés
 *  (CAT.applyModel) et la mission retient le modèle (s.ed.model). Un modèle que la liste ne porte pas (une page forgée) : rien. */
async function edModelPick(s, id, own) {
  const e = s.ed;
  if (!e || e.veil || !e.modelOpen) return;
  const model = edModelFind(e, id, own),
    lang = s.ctx.lang?.() || 'fr';
  if (!model || model.type && model.type !== e.cadre.family) return;
  const places = e.places || ED.placesOf(edDoc(e)),
    prior = edModelNow(e),
    change = CAT.modelChange(places, edDrawers(e), prior),
    name = CAT.textIn(model.title, lang),
    ids = list => list.slice(0, 12).join(', ') + (list.length > 12 ? ' …' : '');
  if (change.drawers || change.gone.length) {
    const gone = [...(change.drawers ? [s.tt(EDTX.mdGoneDrawers, {
        n: change.drawers
      })] : []), ...(change.gone.length ? [s.tt(EDTX.mdGonePlaces, {
        ids: ids(change.gone)
      })] : [])],
      kept = [s.tt(EDTX.mdKeptSheet), ...(change.mine.length ? [s.tt(EDTX.mdKeptMine, {
        ids: ids(change.mine)
      })] : []), ...(change.kept.length ? [s.tt(EDTX.mdKeptPlaced, {
        ids: ids(change.kept)
      })] : [])];
    if (!(await s.ctx.ask(s.tt(EDTX.mdAsk, {
        name
      }), {
        sections: [{
          id: 'gone',
          title: s.tt(EDTX.mdGone),
          lines: gone
        }, {
          id: 'kept',
          title: s.tt(EDTX.mdKept),
          lines: kept
        }],
        ok: s.tt(EDTX.mdOk),
        cancel: s.tt(EDTX.mdKeepOld)
      }))) return;
    if (state() !== s || s.ed !== e) return; // l'écran a changé pendant la question
  }
  const out = CAT.applyModel({
    places: e.places || ED.placesOf(edDoc(e)),
    base: e.base,
    prior
  }, model, lang);
  edUndoClear(e); // une retouche des lieux et des tiroirs : « Annuler le geste » n'a plus rien à rendre
  e.places = out.places;
  e.drawers = out.drawers.map(r => ({
    ...r,
    said: edSaid(s, r)
  }));
  e.model = {
    id: model.id,
    placed: out.placed
  };
  Object.assign(e, {
    modelOpen: false,
    kinds: '',
    sel: 'start',
    mapSel: -1,
    mapVertex: -1,
    drawFor: '',
    plus: '',
    placeFor: -1,
    kwAt: -1,
    chipSel: null,
    drawerAsk: ''
  });
  draw(s);
  s.ctx.notify(s.tt(EDTX.mdDone, {
    name,
    n: out.drawers.length,
    m: out.placed.length
  }), 'ok');
}

// ---------------------------------------------------------------- l'éditeur de missions (SOG-0287), dans la forme de l'atelier (SOG-0444)
// Les règles de l'atelier (SOG-0444, lot P1) : la carte, le déroulé, la fiche du départ en six groupes, le pied. Dans la fiche (une colonne
// étroite, même sur un grand écran), les lignes d'équipe et d'événement gardent leur forme étroite. Les règles des champs
// de chaque étape (ms-edteam, ms-pl…) restent dans module.js. Module large : la carte et le déroulé à gauche, la fiche à droite.
const AT_STYLE = `[data-module="missions"] .ms-at{display:flex;flex-direction:column;min-height:calc(100dvh - 160px)}
[data-module="missions"] .ms-atgrid{display:flex;flex-direction:column} /* lot 6 : la réserve de 6 rem du pied (il est collant, dans le flux, jamais par-dessus la fin de la page) est retirée */
[data-module="missions"] .ms-atmain,[data-module="missions"] .ms-atside{display:contents} /* au téléphone : la carte, les Lieux, le déroulé, la fiche */
[data-module="missions"] .ms-atmap{order:1}
[data-module="missions"] .ms-atprof{order:1}
[data-module="missions"] .ms-atitin{order:3;padding-left:0;padding-right:0;padding-bottom:0}
[data-module="missions"] .ms-atitin>.ms-pladd{margin-top:0}
[data-module="missions"] .ms-atitin>.ms-pladd>.f-linkbtn{display:inline-flex;align-items:center;padding-left:10px} /* lot 6 : le lien « Sur la carte » mène à la page Cartes de la suite pour cette mission ; son texte est centré dans sa cible de 44 px, sans blanc dessous */ /* moins de retrait autour de la liste, comme la maquette : les libellés de la fiche tiennent à leur taille, sans rien rapetisser */
[data-module="missions"] .ms-atsheet{order:4}
[data-module="missions"] .ms-atsheet[data-trial]{order:2}
[data-module="missions"] .ms-atplhead{display:grid;grid-template-columns:auto auto minmax(0,1fr);gap:8px;align-items:center;margin:0 0 8px}
[data-module="missions"] .ms-atplhead>h3{margin:0}
[data-module="missions"] .ms-itinhead{grid-template-columns:auto auto minmax(0,1fr) auto}
[data-module="missions"] .ms-itin-list{position:relative;margin:0;gap:0;border:1px solid var(--sog-line,#ddd)} /* gap:0 — les lignes se touchent, la bande et la fiche forment un seul bloc */
[data-module="missions"] .ms-itin-list>.ms-plrow{display:block;padding:0;border-bottom:1px solid var(--sog-line,#ddd);scroll-margin-top:calc(var(--f-head-h,57px) + var(--ms-tabs-h) + 8px);scroll-margin-bottom:6rem}
[data-module="missions"] .ms-itin-list>.ms-plrow.ms-itin-in{margin-left:1.25rem;border-left:2px solid var(--sog-line,#ddd)}
[data-module="missions"] .ms-itin-list>.ms-atpart{display:block;width:100%;margin:0;border-radius:0;border-top:0;border-right:0;border-bottom:1px solid var(--sog-line,#ddd);text-align:left}
[data-module="missions"]{--ms-key:color-mix(in srgb,#8a3ffc 75%,var(--sog-fg,#222))} /* le violet du tiroir : un jeton du module, éclairci par le texte du cadre en mode sombre */
[data-module="missions"] .ms-badge-key{color:var(--ms-key);background:color-mix(in srgb,var(--ms-key) 12%,var(--sog-surface,#fff))}
[data-module="missions"] .ms-plrow[data-kind=dep] .ms-plbadge,[data-module="missions"] .ms-plrow[data-kind=arr] .ms-plbadge{color:var(--sog-ok,#1e7e34);background:color-mix(in srgb,var(--sog-ok,#1e7e34) 12%,var(--sog-surface,#fff))}
[data-module="missions"] .ms-itin-list>.ms-atpart,[data-module="missions"] .ms-itin-list>.ms-atpart:hover{border-left:4px solid var(--ms-key)} /* la barre du tiroir */
[data-module="missions"] .ms-itin-list>.ms-plrow.ms-itin-in{border-left:2px solid var(--ms-key)} /* et celle de sa suite */
[data-module="missions"] .ms-itin-list>.ms-atpart[aria-current],[data-module="missions"] .ms-itin-list>.ms-plrow:has(>[aria-current]){background:color-mix(in srgb,var(--sog-accent,#1a73e8) 10%,var(--sog-surface,#fff));box-shadow:inset 3px 0 0 var(--sog-accent,#1a73e8)} /* la ligne choisie prend le fond d'accent */
[data-module="missions"] .ms-itin-out{margin:0;padding:10px 8px 4px;background:color-mix(in srgb,var(--sog-fg,#222) 6%,var(--sog-surface,#fff));font-weight:700}
[data-module="missions"] .ms-itin-add{display:block;margin:0;padding:6px 8px;border-bottom:1px solid var(--sog-line,#ddd)}
[data-module="missions"] .ms-itin-mv{display:flex;flex-direction:column;align-items:flex-start;gap:0;padding:6px 8px 0;background:color-mix(in srgb,var(--sog-accent,#1a73e8) 10%,var(--sog-surface,#fff));border-left:3px solid var(--sog-accent,#1a73e8);margin:0} /* la bande et la fiche : UN bloc, une seule barre */
[data-module="missions"] .ms-itin-mv>button{min-height:44px}
[data-module="missions"] .ms-itin-list>.ms-plrow[data-reorder-row]{display:flex;align-items:stretch} /* lot 7b : la poignée du glisser, puis la ligne */
[data-module="missions"] .ms-itin-list>.ms-plrow[data-reorder-row]>.ms-plpick{flex:1 1 0;width:auto;min-width:0}
[data-module="missions"] .ms-itin-list .f-reorder-handle{align-self:center}
[data-module="missions"] .ms-atpart .f-reorder-handle{margin:-6px 4px -6px -6px}
[data-module="missions"] .ms-itin-mvrow{display:flex;gap:8px;align-self:stretch;width:100%}
[data-module="missions"] .ms-itin-mvrow>.f-reorder{flex:1 1 auto} /* les deux flèches du bloc du cadre */
[data-module="missions"] .ms-itin-plus{flex:0 0 56px;min-height:44px;margin:0;font-size:22px;font-weight:600;color:var(--sog-accent,#1a73e8)} /* « ＋ » : le bouton du module, dans la rangée des flèches (la maquette : .mv .plus) */
[data-module="missions"]{--ms-tabs-h:48px} /* la hauteur de la rangée collante des onglets : une ligne amenée à l'écran se place sous elle */
[data-module="missions"] .ms-attabs{order:0;position:sticky;top:var(--f-head-h,57px);z-index:4;background:var(--sog-bg,#fff);align-items:stretch;display:flex;gap:0;margin:0 0 8px;border-bottom:1px solid var(--sog-line,#ddd)}
[data-module="missions"] .ms-attabs>.ms-hist{align-self:center;gap:4px;padding-left:4px}
[data-module="missions"] .ms-attab{flex:1 1 0;min-width:0;padding-left:2px;padding-right:2px;min-height:44px;border:0;border-bottom:3px solid transparent;border-radius:0;background:none;font:inherit;font-weight:600;color:var(--sog-muted,#555)}
[data-module="missions"] .ms-attab[aria-selected=true]{color:var(--sog-accent,#1a73e8);border-bottom-color:var(--sog-accent,#1a73e8)}
[data-module="missions"] .ms-at[data-tab=itin] .ms-atmap,[data-module="missions"] .ms-at[data-tab=itin] .ms-atprof,[data-module="missions"] .ms-at[data-tab=itin] .ms-atsheet:not([data-trial]){display:none}
[data-module="missions"] .ms-at[data-tab=map] .ms-atitin,[data-module="missions"] .ms-at[data-tab=map] .ms-atsheet:not([data-trial]){display:none}
[data-module="missions"] .ms-at[data-tab=mission] .ms-atmap,[data-module="missions"] .ms-at[data-tab=mission] .ms-atprof,[data-module="missions"] .ms-at[data-tab=mission] .ms-atitin{display:none}
[data-module="missions"] .ms-seebar{display:flex;gap:8px;align-items:center;justify-content:space-between;padding:6px 8px;margin:0 0 8px;background:color-mix(in srgb,var(--sog-accent,#1a73e8) 10%,var(--sog-surface,#fff));border-left:3px solid var(--sog-accent,#1a73e8)}
[data-module="missions"] .ms-itin-veil{padding:6px 8px;border-bottom:1px solid var(--sog-line,#ddd)}
[data-module="missions"] .ms-itin-menu{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;align-self:stretch;width:100%;padding:8px 0;box-sizing:border-box}
[data-module="missions"] .ms-itin-menu>button{min-width:0;padding:0 6px}
[data-module="missions"] .ms-itin-mcap{grid-column:1 / -1;margin:4px 0 0;font-size:var(--sog-size-s,13px);font-weight:700;color:var(--sog-muted,#555)}
[data-module="missions"] .ms-itin-wide{grid-column:1 / -1;justify-content:flex-start;text-align:left}
[data-module="missions"] .ms-itin-addplus{display:flex;align-items:center;justify-content:center;width:100%;min-height:48px;margin:0;border:0;border-bottom:1px dashed var(--sog-line,#ddd);border-radius:0;background:var(--sog-surface,#fff);color:var(--sog-accent,#1a73e8);font-size:22px;font-weight:600} /* « ＋ » au-dessus de l'Arrivée : la maquette .add */
@media (max-width:520px){[data-module="missions"] .ms-itin-menu{grid-template-columns:repeat(2,minmax(0,1fr))}}
[data-module="missions"] .ms-itin-lim{margin:0;padding:8px 8px 6px;font-size:var(--sog-size-s,13px);font-weight:600;color:var(--sog-muted,#555);background:color-mix(in srgb,var(--sog-fg,#222) 6%,var(--sog-surface,#fff));border-bottom:1px solid var(--sog-line,#ddd)} /* « Au départ — visible par le pilote » / « Les tiroirs — cachés jusqu'à leur ouverture » */
[data-module="missions"] .ms-itin-list .f-row.ms-ll{flex-wrap:nowrap} /* latitude et longitude sur UNE rangée, à toutes les largeurs */
[data-module="missions"] .ms-itin-list .f-row.ms-ll>.f-field{flex:1 1 0;min-width:0}
[data-module="missions"] .ms-itin-list .ms-plform .f-row:not(.ms-ll)>.f-field{flex:1 1 100%} /* Nom, Identifiant, Rôle… : toute la largeur */
[data-module="missions"] .ms-itin-list>.ms-itin-sheet{margin:0;padding-left:12px;padding-right:12px;border:0;border-left:3px solid var(--sog-accent,#1a73e8);border-bottom:1px solid var(--sog-line,#ddd);border-radius:0;box-shadow:none;scroll-margin-top:calc(var(--f-head-h,57px) + var(--ms-tabs-h) + 8px)}
[data-module="missions"] .ms-plpick{display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 12px;align-items:center;width:100%;min-height:48px;margin:0;padding:6px 8px;border:0;border-radius:0;background:none;font:inherit;color:inherit;text-align:left;cursor:pointer}
[data-module="missions"] .ms-plpick>*{pointer-events:none}
[data-module="missions"] .ms-plpick[aria-current]{background:var(--sog-surface-2,#eef);box-shadow:inset 3px 0 0 var(--sog-accent,#1a73e8)}
[data-module="missions"] .ms-itin-list>.ms-plform{padding:8px 8px 8px 8px;border-left:3px solid var(--sog-accent,#1a73e8);border-bottom:1px solid var(--sog-line,#ddd)}
[data-module="missions"] .ms-atmap{margin:0 0 12px}
[data-module="missions"] .ms-atmapbody{display:none;margin-top:8px}
[data-module="missions"] .ms-atprof{margin:0 0 12px}
[data-module="missions"] .ms-atprofbtn{min-height:44px}
[data-module="missions"] .ms-atprofbody{display:none;margin-top:8px}
[data-module="missions"] .ms-atprof[data-open="1"] .ms-atprofbody{display:block}
[data-module="missions"] .ms-atprofcv{display:block;width:100%;height:160px;box-sizing:border-box;border:1px solid var(--sog-line,#ddd);background:#fff}
[data-module="missions"] .ms-atprofcv[data-empty="1"]{visibility:hidden}
  [data-module="missions"] .ms-atprofsay{margin:4px 0 0;min-height:1.5em} /* la ligne a sa place avant sa phrase : rien ne bouge quand le relief arrive */
[data-module="missions"] .ms-atmap[data-open="1"] .ms-atmapbody{display:block}
[data-module="missions"] .ms-atmapframe{position:relative;height:300px;overflow:hidden;box-sizing:border-box;border:1px solid var(--sog-line,#ddd)}
[data-module="missions"] .ms-atmapslot,[data-module="missions"] .ms-atsketch{position:absolute;inset:0}
${EM.MAP_CSS}[data-module="missions"] .ms-atsketch{display:flex;align-items:center;justify-content:center;background:var(--sog-bg,#fff)}
[data-module="missions"] .ms-atsketch[hidden]{display:none}
[data-module="missions"] .ms-atsketch .ms-thumb{margin-top:0;width:100%;height:100%;border:0}
[data-module="missions"] .ms-atmaptools{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 6px}
[data-module="missions"] .ms-atmaptools button{min-height:44px;padding-left:10px;padding-right:10px}
[data-module="missions"] .ms-atmaptools button[aria-pressed="true"]{border-color:var(--sog-accent);box-shadow:inset 0 0 0 1px var(--sog-accent)}
[data-module="missions"] .ms-atmaptools .ms-atmapend{margin-left:auto}
[data-module="missions"] .ms-crumbrow{display:flex;align-items:center;justify-content:space-between;gap:8px} /* SOG-0542 : « ↶ ↷ » à droite de la ligne du fil */
[data-module="missions"] .ms-crumbrow>.ms-crumb{margin:0;min-width:0}
[data-module="missions"] .ms-hist{display:flex;gap:8px;flex:0 0 auto}
[data-module="missions"] .ms-atico{-webkit-touch-callout:none;user-select:none;-webkit-user-select:none}
[data-module="missions"] .ms-atico[data-icon]{min-width:44px;padding:0 10px;display:inline-flex;align-items:center;justify-content:center}
[data-module="missions"] .ms-atico>svg{pointer-events:none}
[data-module="missions"] .ms-atseek{display:flex;flex-wrap:wrap;align-items:flex-end;gap:8px;margin:8px 0 0}
[data-module="missions"] .ms-atseek>label{flex:1 1 160px;margin:0}
[data-module="missions"] .ms-atseek input{width:100%;min-height:44px}
[data-module="missions"] .ms-atseek>button{flex:0 0 auto;min-height:44px}
[data-module="missions"] .ms-atseekout{flex:1 1 100%;display:flex;flex-wrap:wrap;align-items:center;gap:8px}
[data-module="missions"] .ms-atseekout:empty{display:none}
[data-module="missions"] .ms-atseekout>p{flex:1 1 100%;margin:0}
[data-module="missions"] .ms-atseekout>button{min-height:44px}
[data-module="missions"] .ms-atmapview{margin:8px 0 0}
[data-module="missions"] .ms-atmapview select{width:100%;min-height:44px}
[data-module="missions"] .ms-atmaphintrow[hidden]{display:none} /* sans phrase ni bouton montré : pas de blanc */
[data-module="missions"] .ms-atmaphintrow{display:flex;align-items:center;gap:8px;margin:0 0 6px;min-height:44px}
[data-module="missions"] .ms-atmaphint{margin:0;flex:1 1 auto}
[data-module="missions"] .ms-atmaphintrow>button{flex:0 0 auto;min-height:44px}
[data-module="missions"] .ms-atmaphintrow>button[hidden]{display:none}
[data-module="missions"] .ms-atmaphintrow>button[aria-pressed="true"]{border-color:var(--sog-accent);box-shadow:inset 0 0 0 1px var(--sog-accent)}
[data-module="missions"] .ms-atpart{font:inherit;cursor:pointer;border-left:4px solid var(--sog-muted,#888)}
[data-module="missions"] .ms-atpart[data-kind=start]{border-left-color:var(--ok,#1e7e34)}
[data-module="missions"] .ms-atpart[aria-current]{outline:2px solid var(--sog-accent,#1a73e8);outline-offset:-2px}
[data-module="missions"] .ms-atpart>*,[data-module="missions"] .ms-kind>*{pointer-events:none;min-width:0}
[data-module="missions"] .ms-atpart .f-reorder-handle{pointer-events:auto} /* lot 7b : la poignée du glisser est DANS la ligne-bouton, dont les enfants n'ont pas de pointeur (la touche irait au bouton, et la page défilerait à la main) */
[data-module="missions"] .ms-atparthead{display:flex;gap:6px;align-items:baseline}
[data-module="missions"] .ms-atparthead>b{overflow-wrap:anywhere}
[data-module="missions"] .ms-atpart>.f-muted,[data-module="missions"] .ms-kind>.f-muted{grid-column:1 / -1}
[data-module="missions"] .ms-atpart .ms-stepmark{display:inline-block;font-size:.9em}
[data-module="missions"] .ms-keyblock{margin:6px 0;padding:6px 8px 4px;border-left:3px solid var(--ms-key,#8a3ffc);background:color-mix(in srgb,var(--ms-key,#8a3ffc) 8%,var(--sog-surface,#fff))}
[data-module="missions"] .ms-itin-list .ms-keyrow>.f-field{flex:1 1 0} /* la portée et l'heure de repli sur UNE rangée, sous le bloc de l'objet */
[data-module="missions"] .ms-itin-list .f-row.ms-keyrow{margin-top:8px;align-items:flex-end} /* les deux champs alignés par le bas, même si le libellé de la portée passe sur deux lignes */
[data-module="missions"] .ms-keyblock .ms-dwdraw{margin:2px 0 4px}
[data-module="missions"] .ms-keyblock .f-field,[data-module="missions"] .ms-keyblock .f-row{margin-top:0;margin-bottom:8px} /* les champs du bloc de l'objet : le rythme de la maquette #tiroir, sans grand blanc entre eux */
[data-module="missions"] .ms-atitin{padding-top:0} /* la liste commence à la bordure de sa carte, comme la maquette */
[data-module="missions"] .ms-keyblock>.f-muted[data-dwnone]{margin:0 0 4px}
[data-module="missions"] .ms-keynote{margin:0 0 6px;font-weight:600;color:var(--ms-key,#8a3ffc)}
[data-module="missions"] .ms-stepmark[data-kind=ok]{display:none} /* lot 5 : plus de ✓ — seul « ! » est dessiné, les noms regagnent la largeur */
[data-module="missions"] .ms-plrow[data-outbad] .ms-plbody>b::before,[data-module="missions"] .ms-plrow[data-needs] .ms-plbody>b::before{content:"!";display:inline-block;width:1.6em;height:1.6em;line-height:1.6em;margin-right:6px;border-radius:50%;text-align:center;font-size:.9em;font-weight:600;background:color-mix(in srgb,var(--sog-warn,#b06f00) 14%,transparent);color:var(--sog-warn,#b06f00)} /* « ! » : rien ne cite ce lieu, le pilote ne le verra pas */ [data-module="missions"] [data-itinfrom]{margin:0;padding:8px} [data-module="missions"] [data-itinfrom="deduced"]{color:var(--sog-warn,#b06f00)} /* SOG-0684 : l'ordre déduit, à vérifier */
[data-module="missions"] .ms-itin-list>.ms-plrow[data-at^="out:"] .ms-plbody>.f-muted{white-space:normal;overflow:visible;text-overflow:clip} /* « Hors itinéraire » : ce qui cite le lieu se lit en entier */
[data-module="missions"] button.ms-atadd{grid-template-columns:minmax(0,1fr);justify-items:center;border-style:dashed;border-left-width:1px;font-weight:600}
[data-module="missions"] .ms-kinds{margin:0 0 0 16px;padding-left:10px;border-left:2px solid var(--sog-accent,#1a73e8)}
[data-module="missions"] .ms-kind{font:inherit;cursor:pointer}
[data-module="missions"] .ms-kind>b{font-weight:600}
[data-module="missions"] .ms-kind>b::first-letter{text-transform:uppercase}
[data-module="missions"] .ms-kind[aria-pressed="true"]{border-color:var(--sog-accent,#1a73e8);box-shadow:inset 0 0 0 1px var(--sog-accent,#1a73e8)}
[data-module="missions"] .ms-kinds>.ms-kindoff{justify-self:start;min-height:44px}
/* SOG-0508 : la fenêtre des briques, posée dans document.body (hors du module) : la boîte du cadre (.f-modal), plus large ; plein écran
   jusqu'à 760 px ; la liste défile dans la fenêtre, le titre et la recherche restent à la vue ; toutes les touches à 44 px */
.f-modal.ms-brickdlg>div{width:min(760px,100%);max-height:min(90vh,calc(100dvh - 32px));overflow:hidden;gap:8px}
.f-modal.ms-brickdlg>div>.ms-kwpool{flex:1 1 auto;min-height:0;overflow:auto;overscroll-behavior:contain}
.ms-brickdlg .ms-kwhead{display:flex;align-items:center;justify-content:space-between;gap:8px}
.ms-brickdlg .ms-kwhead h3{margin:0;min-width:0;overflow-wrap:anywhere}
.ms-brickdlg .ms-kwhead button{flex:none;min-height:var(--sog-touch,44px)}
.ms-brickdlg input[data-kwq]{width:100%;min-height:var(--sog-touch,44px);box-sizing:border-box}
.ms-brickdlg .ms-kwpool summary{display:flex;align-items:center;gap:6px;min-height:var(--sog-touch,44px);cursor:pointer;font-weight:600}
.ms-brickdlg .ms-kwgrp{border-bottom:1px solid var(--sog-border,#ddd)}
.ms-brickdlg .ms-kwfam{margin-left:12px}
.ms-brickdlg .ms-kwfam>summary{font-weight:400}
.ms-brickdlg .ms-kwitem{display:flex;align-items:flex-start;gap:10px;width:100%;min-height:var(--sog-touch,44px);padding:8px 6px;margin:0;border:0;border-bottom:1px solid var(--sog-border,#ddd);border-radius:0;background:transparent;color:inherit;font:inherit;text-align:left;cursor:pointer}
.ms-brickdlg .ms-kwitem>*{pointer-events:none;min-width:0}
.ms-brickdlg .ms-kwsym{flex:none;width:22px;font-size:18px;line-height:1.2;color:var(--sog-accent,#1a73e8)}
.ms-brickdlg .ms-kwtext>b{display:block;font-weight:600}
.ms-brickdlg .ms-kwtext>b::first-letter{text-transform:uppercase}
.ms-brickdlg .ms-kwtext>.f-muted{display:block}
.ms-brickdlg .ms-kwitem[aria-pressed="true"]{box-shadow:inset 3px 0 0 var(--sog-accent,#1a73e8)}
@media (max-width:760px){.f-modal.ms-brickdlg{padding:0;place-items:stretch}.f-modal.ms-brickdlg>div{width:100%;height:100dvh;max-height:none;border-radius:0;box-sizing:border-box}}
[data-module="missions"] .ms-kindchg{color:var(--sog-link,var(--sog-accent,#1a73e8));font-size:.9em}
[data-module="missions"] .ms-atmodel{margin:0 0 10px} /* le modèle de la mission, sous le titre (lot « modèles de mission ») */
[data-module="missions"] .ms-nowrap{white-space:nowrap} /* lot 7a : le point médian et le lien qui le suit ne se coupent pas */
[data-module="missions"] .ms-atmodelline{display:block;margin:0} /* lot 6 (la maquette #cadre) : une phrase, ses deux liens EN LIGNE */
[data-module="missions"] .ms-atmodelline .f-linkbtn{display:inline;min-height:0;min-width:0;padding:0;margin:0;border:0;background:none;font:inherit;text-align:left;text-decoration:underline}
  [data-module="missions"] .ms-atmodelline .f-linkbtn{padding-left:0;padding-right:0} /* retouche de l'ergonome : sans le retrait latéral du lien (le bord gauche reste aligné sur « Modèle : … »), mais gardant les 44 px de haut de la cible tactile */
[data-module="missions"] .ms-models{margin:4px 0 0 0;max-width:40em}
[data-module="missions"] .ms-models>p{margin:4px 0}
[data-module="missions"] .ms-dgrp{border-top:1px solid var(--sog-line,#ddd);padding:8px 0 4px}
[data-module="missions"] .ms-itin-sheet>.ms-dgrp:first-child,[data-module="missions"] [data-steps]>.ms-atgrp:first-child{border-top:0} /* lot 6 : la bande ou le titre de la fiche suffit ; les traits ENTRE groupes restent */
[data-module="missions"] .ms-dgrp>h4{margin:4px 0 8px}
[data-module="missions"] .ms-dgrp .f-row{align-items:flex-start}
[data-module="missions"] .ms-dgrp .f-row>.f-field{flex:1 1 10em;min-width:0}
[data-module="missions"] .ms-dgrp textarea,[data-module="missions"] .ms-dgrp select,[data-module="missions"] .ms-dgrp input:not([type=checkbox]){width:100%;box-sizing:border-box;font:inherit}
[data-module="missions"] .ms-dgrp textarea{resize:vertical}
[data-module="missions"] .ms-dgrp[data-open=""]>.ms-dbody{display:none}
[data-module="missions"] .ms-dsum{grid-template-columns:auto minmax(0,1fr)}
[data-module="missions"] .ms-chips{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px}
[data-module="missions"] .ms-edsub{margin-top:12px;padding-top:10px;border-top:1px solid var(--sog-line,#ddd)}
[data-module="missions"] .ms-edsub>h4{margin:0 0 4px}
[data-module="missions"] .ms-pilot{border:1px solid var(--sog-line,#ddd);padding:8px 10px;margin:0 0 8px;background:var(--sog-bg,#fff)}
[data-module="missions"] .ms-pilot p{margin:.3em 0}
[data-module="missions"] .ms-pilot p:empty{display:none}
[data-module="missions"] .ms-pilot .ms-pre{white-space:pre-wrap;overflow-wrap:anywhere}
[data-module="missions"] .ms-pilot .ms-attag{font-size:var(--sog-size-s);font-weight:600}
[data-module="missions"] .ms-chip{display:inline-flex;align-items:center;gap:2px;border:1px solid var(--sog-line,#ddd);padding:0 0 0 10px;min-height:44px}
[data-module="missions"] .ms-chip>button{min-width:44px;min-height:44px;border:0;background:none;font:inherit;color:inherit}
[data-module="missions"] .ms-chip:has(>.ms-chipname){padding:0}
[data-module="missions"] .ms-chip>.ms-chipname{padding:0 4px 0 10px;text-align:left}
[data-module="missions"] .ms-chip.ms-chipfixed{padding:0 10px;background:color-mix(in srgb,var(--sog-line,#ddd) 35%,transparent)}
[data-module="missions"] .ms-chip[data-chipsel]{border-color:var(--sog-accent,#1a6fd4);box-shadow:inset 0 0 0 1px var(--sog-accent,#1a6fd4)}
[data-module="missions"] .ms-chip[data-chipsel]>.ms-chipname{font-weight:600}
[data-module="missions"] .ms-trstate{display:block;font-size:var(--sog-size-s);font-weight:600;color:var(--sog-muted,#666)}
[data-module="missions"] .ms-trstate:empty{display:none}
[data-module="missions"] .ms-trstate[data-open="1"]{color:var(--ok,#1e7e34)}
[data-module="missions"] .ms-trrange{width:100%;min-height:44px}
[data-module="missions"] [data-trial] .f-row{align-items:flex-start}
[data-module="missions"] [data-trial] .f-row>.f-field{flex:1 1 8em;min-width:0}
[data-module="missions"] [data-trial] .f-field input:not([type=checkbox]):not([type=range]){width:100%;box-sizing:border-box}
[data-module="missions"] .ms-trlog{max-height:40dvh;overflow:auto}
[data-module="missions"] .ms-atgrp{border-top:1px solid var(--sog-line,#ddd)}
[data-module="missions"] .ms-skel{display:flex;flex-direction:column;gap:10px} /* SOG-0664 : le squelette (la maquette du 04/12) */
[data-module="missions"] .ms-skel>p{margin:0}
[data-module="missions"] .ms-skel .f-field{margin:0}
[data-module="missions"] .ms-skelradios{display:flex;flex-wrap:wrap;gap:0 18px}
[data-module="missions"] .ms-atbody .f-row.ms-cadrepair>.f-field{flex:1 1 14em;min-width:0} /* SOG-0664 (l'ergonome, 05/12) : « Théâtre » et « Durée estimée » jamais rognés ; empilés s'ils ne tiennent pas côte à côte */
[data-module="missions"] .ms-skelradios>label{display:inline-flex;align-items:center;gap:6px;min-height:44px;margin:0}
[data-module="missions"] .ms-skelsays{border-left:3px solid var(--sog-accent,#1a73e8);padding:2px 0 2px 10px}
[data-module="missions"] .ms-skelsays>p{margin:0 0 2px;font-weight:600}
[data-module="missions"] .ms-skelsays>ul{margin:0;padding-left:18px}
[data-module="missions"] .ms-skelbtns{display:flex;flex-wrap:wrap;gap:8px}
[data-module="missions"] .ms-atgrp:last-child{border-bottom:1px solid var(--sog-line,#ddd)}
[data-module="missions"] .ms-atsum{display:grid;grid-template-columns:auto auto minmax(0,1fr);gap:8px;align-items:center;width:100%;min-height:48px;text-align:left;border:0;background:none;padding:4px 0;font:inherit;color:inherit}
[data-module="missions"] .ms-atsum>b{white-space:nowrap}
[data-module="missions"] .ms-atline{text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:var(--sog-size-s)}
[data-module="missions"] :is(.ms-atgrp, .ms-dgrp)[data-open="1"]>.ms-atsum>.ms-atline{display:none} /* déplié, le groupe montre son contenu : sa ligne se tait */
[data-module="missions"] .ms-atgrp>.ms-atsum{scroll-margin-top:calc(var(--f-head-h,57px) + var(--ms-tabs-h) + 8px)} /* lot 7a : un groupe qui s'ouvre sous la rangée collante vient se placer sous elle, jamais derrière */
[data-module="missions"] .ms-atgrp>.ms-atsum{grid-template-columns:auto minmax(0,1fr);column-gap:0;row-gap:0;align-content:center} /* lot 5 (la maquette #cadre) : le résumé sous le titre */
[data-module="missions"] .ms-atgrp>.ms-atsum>.ms-stepmark{grid-column:1;grid-row:1 / span 2;margin-right:8px}
[data-module="missions"] .ms-atgrp>.ms-atsum>b{grid-column:2;grid-row:1}
[data-module="missions"] .ms-atgrp>.ms-atsum>.ms-atline{grid-column:2;grid-row:2;text-align:left}
[data-module="missions"] .ms-atgrp[data-grp=cadre][data-open="1"]>.ms-atsum>.ms-atline{display:block} /* le Cadre déplié garde son résumé sous son titre (la maquette #cadre) */
[data-module="missions"] .ms-atgrp[data-open="1"]>.ms-atsum{font-size:1.05em}
[data-module="missions"] .ms-atbody{padding:2px 0 10px;min-width:0}
[data-module="missions"] .ms-atbody>h3{display:none}
[data-module="missions"] .ms-atbody .f-row{align-items:flex-start}
[data-module="missions"] .ms-atbody .f-row>.f-field{flex:1 1 10em;min-width:0}
[data-module="missions"] .ms-atbody .f-row.ms-adrow{position:relative} /* SOG-0465 : la liste des terrains proposés s'y pose */
[data-module="missions"] .ms-atsheet{scroll-margin-top:calc(var(--f-head-h,57px) + var(--ms-tabs-h) + 8px)}
[data-module="missions"] .ms-adrow>.f-field{scroll-margin-top:calc(var(--f-head-h,57px) + var(--ms-tabs-h) + 8px)} /* monté en haut de la vue au focus (edAdRoom), sous l'en-tête */
[data-module="missions"] .ms-adname{display:block;height:1.4em;line-height:1.4;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:var(--sog-size-s);color:var(--sog-muted)} /* hauteur réservée, même vide : rien ne bouge */
[data-module="missions"] .ms-adname[data-state="unknown"]{font-style:italic}
[data-module="missions"] .ms-atbody .ms-edteams{position:relative} /* SOG-0488 : la liste des indicatifs proposés s'y pose */
[data-module="missions"] .ms-adsug{position:absolute;left:0;right:0;z-index:30;display:grid;grid-template-columns:minmax(0,1fr);gap:0;margin:0;background:var(--sog-surface,#fff);border:1px solid var(--sog-border,#ccc);box-shadow:var(--sog-shadow)} /* par-dessus la fiche, jamais dans la mise en page */
[data-module="missions"] .ms-adsug[hidden]{display:none}
[data-module="missions"] .ms-adsug .fu-sugitem{display:block;width:100%;min-height:44px;text-align:left;border-width:0 0 1px;border-radius:0;background:transparent}
[data-module="missions"] .ms-adsug .fu-sugitem:last-child{border-bottom-width:0}
[data-module="missions"] .ms-adsug .fu-sugitem[aria-selected="true"]{background:var(--sog-surface-2);box-shadow:inset 3px 0 0 var(--sog-accent)}
[data-module="missions"] .ms-adsug .fu-sugitem span{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
[data-module="missions"] .ms-atbody textarea{width:100%;box-sizing:border-box;resize:vertical;font:inherit}
[data-module="missions"] .ms-plcheck{display:flex;gap:8px;align-items:center;min-height:44px;margin:4px 0}
[data-module="missions"] .ms-plform input[readonly]{background:var(--sog-surface-2,#eef);color:var(--sog-muted,#555);border-style:dashed} /* SOG-0506 : la position verrouillée par la base */
[data-module="missions"] .ms-plsrc{margin:4px 0 8px}
[data-module="missions"] .ms-atbody .ms-plbody>.f-muted{white-space:normal;overflow:visible} /* le détail d'un lieu n'est jamais coupé */
[data-module="missions"] .ms-plcheck>input{flex:0 0 auto;width:20px;height:20px}
[data-module="missions"] .ms-plfold{margin:4px 0 8px}
[data-module="missions"] .ms-plfold>summary{min-height:44px;display:flex;align-items:center;cursor:pointer}
[data-module="missions"] .ms-atbody .ms-edteam{grid-template-columns:minmax(0,1fr) minmax(0,1fr) auto}
[data-module="missions"] .ms-atbody .ms-edteam>.ms-edtdel{grid-column:3;grid-row:1 / span 2}
[data-module="missions"] .ms-atbody .ms-edthead{display:none}
[data-module="missions"] .ms-atbody .ms-tlabel{display:block;font-size:var(--sog-size-s)} /* SOG-0467 : jamais plus petit que f-muted */
[data-module="missions"] .ms-at :is(.ms-atbody,.ms-itin-sheet,.ms-plform) :is(input,select,textarea,button){scroll-margin-top:calc(var(--f-head-h,57px) + var(--ms-tabs-h) + 16px);scroll-margin-bottom:7rem} /* un champ amené à l'écran se place sous la rangée collante et au-dessus du pied */
[data-module="missions"] .ms-attodo .ms-lines>li.ms-todomore{border-top:0}
[data-module="missions"] .ms-todofold{display:flex;align-items:center;gap:.5em;width:100%;min-height:44px;padding:8px 12px;text-align:left;font:inherit;color:inherit;border:0;background:none;text-decoration:none} /* lot 7c : « Voir les n autres » a l'allure d'un repli de la suite (« ▸ Voir les aperçus »), pas d'un point de plus : le même triangle que les replis du cadre, la couleur du texte */
[data-module="missions"] .ms-todofold>[aria-hidden]{font-size:.9em}
[data-module="missions"] .ms-todogo{display:flex;align-items:center;width:100%;min-height:44px;padding:8px 12px;text-align:left;font:inherit;border:0;background:none;text-decoration:underline;color:var(--sog-accent,#1a73e8)} /* lot 6 : un point de « À compléter » est un lien-bouton qui mène à sa place */
[data-module="missions"] .ms-atfoot{position:sticky;bottom:var(--f-tab-space,0px);margin-top:auto;background:var(--sog-bg,#fff);border-top:1px solid var(--sog-line,#ddd);z-index:2}
[data-module="missions"] .ms-atbar{display:flex;gap:8px;align-items:center;padding:8px 0}
[data-module="missions"] .ms-atbar>.ms-attodobtn{margin-left:auto} /* « Enregistrer » et « Annuler » collés, « À compléter » au bout (SOG-0454) */
[data-module="missions"] .ms-attodobtn:has(.ms-attodowarn){background:color-mix(in srgb,var(--sog-warn,#b06f00) 16%,var(--sog-surface,#fff));border-color:var(--sog-warn,#b06f00)} /* lot 5 : « À compléter (n) » en jaune quand n > 0, comme la maquette */
[data-module="missions"] .ms-attodobtn>*,[data-module="missions"] .ms-atsum>*{pointer-events:none}
[data-module="missions"] .ms-attodo{margin:0;padding:0;border:1px solid var(--sog-border,var(--sog-line,#ddd));border-width:1px 0 0;border-radius:0;box-shadow:var(--sog-shadow-up,var(--sog-shadow-card,none));max-height:60dvh;overflow:auto;overscroll-behavior:contain} /* lot 6 : posée juste au-dessus du pied, sur toute sa largeur, bornée, elle défile en elle-même (la maquette itin_completer) */
[data-module="missions"] .ms-attodo .ms-lines{list-style:none;margin:0;padding:0}
[data-module="missions"] .ms-attodo .ms-lines>li{margin:0;padding:0;border-top:1px solid var(--sog-line,#ddd)}
[data-module="missions"] .ms-attodo .ms-lines>li:first-child{border-top:0}
[data-module="missions"] .ms-attodo>.f-muted,[data-module="missions"] .ms-attodo>p{margin:0;padding:8px 12px}
[data-module="missions"] .ms-attodo[hidden]{display:none}
/* SOG-0482 : la fiche d'un lieu s'ouvre sous sa ligne, dans la colonne étroite de l'itinéraire, à toute largeur : la sorte y est toujours sur sa propre rangée */
[data-module="missions"] .ms-itin-list .f-row>.f-field.ms-plkind{flex:1 1 100%}
/* SOG-0521 (règle de la page) : au téléphone, la sorte d'un objet est sur sa propre rangée, pleine largeur, quelle que soit la sorte
   (« Station de retardant » n'est plus coupée) ; sur un module large, la rangée d'avant */
@container (max-width: 849.98px){
  [data-module="missions"] .ms-atbody .f-row>.f-field.ms-plkind{flex:1 1 100%} /* plus précis que « .ms-atbody .f-row>.f-field » */
}
@container (min-width: 850px){
  [data-module="missions"] .ms-atgrid{display:grid;grid-template-columns:minmax(0,1fr) minmax(22em,26em);gap:16px;align-items:start}
  [data-module="missions"] .ms-atmain,[data-module="missions"] .ms-atside{display:block}
  [data-module="missions"] .ms-atprofbtn{display:none}
  [data-module="missions"] .ms-at[data-tab] .ms-atmap,[data-module="missions"] .ms-at[data-tab] .ms-atprof{display:block}
  [data-module="missions"] .ms-at[data-tab=map] .ms-atitin{display:block}
  [data-module="missions"] .ms-attab[data-tab=map]{display:none}
  [data-module="missions"] .ms-at[data-tab=map] .ms-atsheet:not([data-trial]){display:none}
  [data-module="missions"] .ms-atprofbody{display:block;margin-top:0}
  [data-module="missions"] .ms-atprofcv{height:200px}
  [data-module="missions"] .ms-atmapbody{display:block;margin-top:0}
  [data-module="missions"] .ms-atmapframe{height:min(46dvh,440px)}
  /* la carte et le déroulé restent en vue pendant que la fiche défile (l'ergonome, 18 nov.) */
  [data-module="missions"] .ms-atmain{position:sticky;top:var(--f-pane-top,70px);align-self:start;max-height:calc(100dvh - var(--f-pane-top,70px) - 72px);overflow-y:auto;overscroll-behavior:contain} /* SOG-0464 : avec le profil, la colonne est plus haute que l'écran ; bornée, elle défile en elle-même et reste collée (sinon elle devenait la plus haute de la grille et ne collait plus) */
  [data-module="missions"] .ms-attodo{position:absolute;right:0;bottom:100%;margin:0;width:min(26em,100%);max-height:50dvh;border-width:1px;background:var(--sog-surface,#fff)} /* la liste s'ouvre dans la colonne de droite, au-dessus du bouton : la carte reste découverte */
  /* la fiche d'un tiroir sur un module large : ses trois groupes dépliés, leurs titres ne se touchent pas */
  [data-module="missions"] .ms-dgrp[data-open=""]>.ms-dbody{display:block}
  [data-module="missions"] .ms-dsum{pointer-events:none;min-height:0;padding:4px 0 8px}
  [data-module="missions"] .ms-dsum>.ms-atline{display:none}
}`;

/** La lettre d'une famille pour l'éditeur (famLetter, les identifiants des lignes de la famille). */
const edLetter = (s, fam) => famLetter(fam, allRows(s).filter(r => r.family === fam).map(r => r.id));
/** Les familles de l'éditeur : celles des thèmes et celles des lignes, « T · AIRLIFT · … » (SOG-0292). La famille commerciale attend la
 *  décision de l'ergonome sur son Cadre réduit (SOG-0287, ajout du 13 nov.). */
const edFamilies = (s, lang) => famChoices([...MT.THEMES.map(t => ({
  id: '',
  family: t.id
})), ...allRows(s)], lang);
/** Les sous-types de l'éditeur : la liste de la famille (les séries du thème, comme la V2), puis ceux des lignes. */
function edSubtypes(s, fam, lang) {
  const li = Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(lang)),
    theme = (MT.themeOf(fam)?.series || []).map(x => ({
      code: x.value,
      label: x.labels[li] || x.value
    }));
  const all = [...theme, ...subChoices(allRows(s), fam, lang).filter(x => !theme.some(t => t.code === x.code))],
    cur = s.ed?.cadre.subtype;
  // le sous-type du fichier, même hors de la liste de la famille, reste montré et choisi (jamais effacé en silence)
  return cur && !all.some(x => x.code === cur) ? [...all, {
    code: cur,
    label: cur.slice(0, 60)
  }] : all;
}

/** Lit le fichier d'une mission pour l'éditeur : le texte en schéma CORE (les dates restent des textes) ; { doc, pending } ou { err }. */
async function edRead(s, path) {
  if (!globalThis.jsyaml) await edYamlReady();
  const r = await Promise.resolve().then(() => s.ctx.data.read(path, {
      wait: true
    })).catch(e => ({
      err: e
    })),
    v = r?.value ?? r?.text ?? null;
  if (r?.err || v === null) return {
    err: String(r?.err?.message || r?.err || s.tt(TX.regUnread)).slice(0, 120)
  };
  if (typeof v === 'string' && v.length > ADD.LIMITS.bytes) return {
    err: 'size'
  };
  try {
    const doc = typeof v === 'string' ? globalThis.jsyaml.load(v, {
      schema: globalThis.jsyaml.CORE_SCHEMA
    }) : structuredClone(v);
    const shape = doc && typeof doc === 'object' ? ED.shapeOf(doc) : '';
    if (shape) return {
      err: s.tt(shape === 'alias' ? TX.edAlias : TX.edHuge)
    };
    return doc && typeof doc === 'object' && !Array.isArray(doc) ? {
      doc,
      pending: !!r.pending
    } : {
      err: s.tt(TX.regUnread)
    };
  } catch (e) {
    return {
      err: String(e?.message || e).split('\n')[0].slice(0, 120)
    };
  }
}

/** Ouvre l'éditeur : « new » (Créer), « edit » (Modifier) ou « dup » (Dupliquer) une ligne du registre. `draft` (SOG-0486) : le
 *  document d'un brouillon repris (edResume) — une création ou une copie le prend pour base, une modification relit d'abord le fichier
 *  de la mission (ce que « changé » et « Enregistrer » comparent) puis travaille sur le brouillon. */
async function edOpen(s, mode, line = null, draft = null) {
  if (mode === 'new' || (mode === 'dup' && draft)) {
    const base = draft || ED.blank();
    s.ed = {
      mode,
      step: 'cadre',
      base,
      cadre: ED.cadreOf(base),
      path: '',
      regIdx: -1,
      regId: '',
      origId: '',
      pending: false
    };
    if (draft) Object.assign(s.ed, {
      cadreAuto: {
        dep: s.ed.cadre.dep,
        arr: s.ed.cadre.arr
      },
      // une copie reprise reste voilée, comme à son ouverture (SOG-0459) ; une création est entière
      veil: ED.veiledAt(mode, state()?.fullView),
      veilHide: ED.veilHidden(base),
      draftKey: DF.keyOf(mode, '')
    });
    // ce qu'« Annuler » compare : rien de saisi, rien à perdre (SOG-0454) ; un brouillon repris, la mission vierge — il a à perdre
    if (mode === 'new') s.ed.places = ED.withEnds(ED.placesOf(edDoc(s
      .ed))); // lot 4 : l'itinéraire d'une mission neuve dit son Départ et son Arrivée, à remplir
    s.ed.start = draft ? edDoc({
      base: ED.blank(),
      cadre: ED.cadreOf(ED.blank())
    }) : edDoc(s.ed);
    if (edSkelOn(s.ed)) Object.assign(s
      .ed, { // SOG-0664 : une mission neuve s'ouvre sur le squelette (l'onglet « Mission »), le Cadre replié dessous
        step: 'skel',
        tab: 'mission'
      });
    edDeclare(s);
    edCatalog(s); // les briques et les modèles : lus pendant que l'atelier se dessine
    return draw(s);
  }
  const path = RG.pathOf(line?.row);
  if (!path) return s.ctx.notify(s.tt(TX.edUnreadable, {
    e: s.tt(TX.regRefused)
  }), 'warn');
  const got = await edRead(s, path);
  if (state() !== s) return;
  if (got.err) return s.ctx.notify(s.tt(TX.edUnreadable, {
    e: got.err
  }), 'warn');
  const base = mode === 'dup' ? ED.duplicate(got.doc) : mode === 'edit' && draft ? draft : got.doc,
    cadre = ED.cadreOf(base);
  // audit 182 : rien n'est prérempli d'ailleurs que du fichier (sinon « Enregistrer » sans rien toucher l'écrirait) ; la série du
  // registre, quand le fichier n'en porte pas, n'est montrée qu'en indication dans le champ ; la famille de la ligne sert à la copie seule
  const regSeries = /^\d{1,5}$/.test(String(line.raw?.series ?? '')) ? String(line.raw.series) : '';
  if (mode === 'dup' && !cadre.family) cadre.family = line.row.family;
  if (mode === 'dup') cadre.id = ED.numbering(allRows(s), cadre.family, edLetter(s, cadre.family)).id;
  s.ed = {
    mode,
    // une mission qu'on modifie sur un téléphone : tous les groupes repliés, chacun dit son contenu en une ligne ; une copie s'ouvre
    // sur son Cadre, comme une mission neuve (son identifiant et son titre sont à donner)
    step: mode === 'dup' || edWide(s) ? 'cadre' : '',
    base,
    cadre,
    // le départ et l'arrivée tels que le Cadre les montrait à l'ouverture : ce que la réponse de la base remplace (edRecode), sauf une saisie
    cadreAuto: {
      dep: cadre.dep,
      arr: cadre.arr
    },
    path: mode === 'edit' ? path : '',
    regIdx: mode === 'edit' ? line.idx : -1,
    regId: mode === 'edit' ? cut(line.raw?.id, 40) : '',
    origId: mode === 'edit' ? line.row.id : '',
    pending: mode === 'edit' && got.pending,
    regSeries,
    // SOG-0459 : une mission existante s'ouvre voilée — la règle ne dépend jamais de ce que la mission cache (ED.veiledAt)
    veil: ED.veiledAt(mode, state()?.fullView),
    veilHide: ED.veilHidden(base)
  };
  if (mode === 'dup') s.ed.start = edDoc(s.ed); // une copie pas encore retouchée se quitte sans question (SOG-0454)
  // SOG-0486 : le brouillon repris est « changé » par rapport au fichier, que « Enregistrer » compare aussi
  if (mode === 'edit' && draft) {
    s.ed.start = got.doc;
    s.ed.draftKey = DF.keyOf(mode, s.ed.origId);
  }
  edDeclare(s);
  edCatalog(s);
  draw(s);
}

/** L'étape Cadre (sept éléments au plus : famille et sous-type, série et identifiant, titre, théâtre, départ et arrivée). */
function edCadreHtml(s) {
  const e = s.ed,
    c = e.cadre,
    lang = s.ctx.lang?.() || 'fr',
    letter = edLetter(s, c.family),
    num = ED.numbering(allRows(s), c.family, letter),
    subs = c.family ? edSubtypes(s, c.family, lang) : [],
    theatres = [...new Set([...ED.THEATRES, c.theatre].filter(Boolean))],
    field = (k, label, input, hint = '') => `<label class="f-field"><span>${esc(s.tt(label))}</span>${input}${hint ? `<small class="f-muted" data-hint="${k}">${esc(hint)}</small>` : ''}</label>`,
    text = (k, v, extra = '') => `<input data-k="${k}" value="${esc(v)}" autocomplete="off"${extra}>`,
    sel = (k, list, v, empty = true) => `<select data-k="${k}">${empty ? '<option value=""></option>' : ''}${list.map(x => `<option value="${esc(x.code)}"${x.code === v ? ' selected' : ''}>${esc(x.label)}</option>`).join('')}</select>`,
    // SOG-0467 : une indication au plus — en modification, « l'ancien est gardé » quand l'identifiant change ; sinon la série suivante
    idHint = e.mode === 'edit' && c.id.toUpperCase() !== e.origId ? s.tt(TX.edIdKept) : '',
    seriesHint = e.mode === 'edit' ? '' : s.tt(TX.edNextSeries, {
      n: num.nextSeries
    });
  if (ED.liaison(c.family)) // une liaison (famille commerciale) : le Cadre réduit (décision du 13 nov.), six éléments
    return `<h3>1. ${esc(s.tt(TX.stepCadre))}</h3>
    <div class="f-row" data-liaison>${field('edfam', TX.edFamily, sel('edfam', edFamilies(s, lang), c.family))}${subs.length ? field('edsub', TX.edCharge, sel('edsub', subs, c.subtype)) : ''}</div>
    <div class="f-row">${field('edco', TX.edAirline, coSelect(s, 'edco', c.airline || MS.PERSONAL))}${field('edac', TX.edAircraft, text('edac', c.aircraft, ' maxlength="12" autocapitalize="characters" placeholder="A320"'))}</div>
    ${field('edtitle', TX.edTitle, text('edtitle', c.title, ' maxlength="200"'))}
    <div class="f-row">${field('edid', TX.edId, text('edid', c.id, ' maxlength="5" autocapitalize="characters"'), idHint)}${field('edser', TX.edSeries, text('edser', c.series, ` inputmode="numeric" maxlength="5"${e.regSeries ? ` placeholder="${esc(e.regSeries)}"` : ''}`), idHint ? '' : seriesHint)}</div>`;
  return `<h3>1. ${esc(s.tt(TX.stepCadre))}</h3>
    <div class="f-row">${field('edfam', TX.edFamily, sel('edfam', edFamilies(s, lang), c.family))}${subs.length ? field('edsub', TX.edSubtype, sel('edsub', subs, c.subtype)) : ''}</div>
    <div class="f-row">${field('edser', TX.edSeries, text('edser', c.series, ` inputmode="numeric" maxlength="5"${e.regSeries ? ` placeholder="${esc(e.regSeries)}"` : ''}`), idHint ? '' : seriesHint)}${field('edid', TX.edId, text('edid', c.id, ' maxlength="5" autocapitalize="characters"'), idHint)}</div>
    ${field('edtitle', TX.edTitle, text('edtitle', c.title, ' maxlength="200"'))}
    <div class="f-row ms-cadrepair">${field('edth', TX.edTheatre, sel('edth', theatres.map(t => ({ code: t, label: t })), c.theatre))}${field('edest', EDTX.skDuration, edDurSelect(s, 'edest', c.duration))}</div>
    ${FV.orderHtml(s, FLOW_H)}
`;
}

/** SOG-0664 : la liste de la durée estimée (le Cadre et le squelette : la même) — « Sans », puis les durées de la V2 (SK.DURATIONS) ; une
 *  valeur du fichier hors de la liste y reste, choisie (elle se lit, rien n'est réécrit tant que l'auteur n'y touche pas). */
function edDurSelect(s, k, cur, attrs = '') {
  const v = String(cur ?? ''),
    list = ['', ...SK.DURATIONS.map(String)];
  if (v && !list.includes(v)) list.push(v);
  return `<select data-k="${k}"${attrs}>${list.map(x => `<option value="${x}"${x === v ? ' selected' : ''}>${esc(x ? SK.durText(+x) : s.tt(EDTX.skNone))}</option>`).join('')}</select>`;
}

/** Le document en cours d'édition : le fichier lu, puis le cadre, les équipes et les lieux retouchés (une étape jamais ouverte ne
 *  retouche rien ; les lieux après le cadre : le nom du départ vient du Cadre, sa position des Lieux). */
function edDoc(e, cadre = e.cadre) {
  let d = ED.withCadre(e.base, cadre);
  if (e.teams) d = ED.withTeams(d, e.teams);
  if (e.places) d = ED.withPlaces(d, e.places);
  if (e.route) d = ED.withRoute(d, e.route); // SOG-0444, Tracé : la route du départ retouchée (avant que les références suivent les lieux)
  if (e.story) d = ED.withStory(d, e.story);
  if (e.risks) d = ED.withRisks(d, e.risks);
  d = EF.withDeroule(d, e.flow, e.orderMin); // SOG-0620 : le déroulé et « Ordre reçu » du Cadre
  if (e.mapsAdd?.length) d = ED.withMaps(d, e.mapsAdd);
  if (e.mapWant) d = ED.withMapLook(d, e.mapWant); // SOG-0456 : le fond et la couche de la carte, choisis par l'auteur
  if (e.model !== undefined) d = CAT.withModel(d, e.model); // le modèle posé dans la séance (lot « modèles de mission », décision D)
  if (e.drawers) d = DR.withDrawerRows(d, e.drawers); // SOG-0445 : les tiroirs retouchés (une zone et un objet y sont cités, jamais écrits)
  return ED.withRefs(d, e.base, e.places); // SOG-0439 : après toutes les étapes, les références suivent les lieux renommés ou retirés
}

/** Les lignes des Lieux que l'écran montre (SOG-0459) : toutes, sauf dans l'atelier voilé où une ligne cachée au départ devient null
 *  (ED.veilRows : les rangs ne bougent pas, rien n'est retiré de s.ed.places). */
const edShown = (e, rows) => e?.veil ? ED.veilRows(rows, e.veilHide) : rows;

/** Vrai quand la ligne de rang `i` des Lieux de la séance est cachée par le voile (une page forgée ne la retouche pas). */
function edHid(e, i) {
  if (!e?.veil || !Number.isInteger(i)) return false;
  const rows = e.places || ED.placesOf(edDoc(e));
  return !!rows[i] && edShown(e, rows)[i] === null;
}

/** Écrit un texte dans le DOM SEULEMENT s'il change (SOG-0468 : la règle du dépôt, en un seul endroit — une écriture qui ne change rien
 *  relance les observateurs et dérange les lecteurs d'écran). `node` absent : rien. */
function put(node, text) {
  if (node && node.textContent !== text) node.textContent = text;
}

/** Idem pour un attribut (sa valeur, dite en texte). */
function putAttr(node, name, value) {
  const v = String(value);
  if (node && node.getAttribute(name) !== v) node.setAttribute(name, v);
}

/** Idem pour un attribut `data-<key>`. */
function putData(node, key, value) {
  const v = String(value);
  if (node && node.dataset[key] !== v) node.dataset[key] = v;
}

/** Idem pour une propriété du nœud (`value`, `disabled`, `hidden`). */
function putProp(node, prop, value) {
  if (node && node[prop] !== value) node[prop] = value;
}

// document → { clé → valeur } : ce qu'edOnce a déjà calculé (le document parti, la ligne part avec lui)
const ONCE = new WeakMap();

/** Ce qu'on calcule d'UN document, une seule fois (SOG-0468) : `make()` au premier appel pour (doc, key), la même valeur ensuite. Un
 *  document est neuf à chaque edDoc — un nouveau dessin ou une nouvelle frappe donne un nouveau document, donc rien de périmé — ; ce
 *  qu'on garde se lit sans être retouché. Une valeur qui dépend d'autre chose que du document porte cette chose dans `key`. */
function edOnce(doc, key, make) {
  if (!doc || typeof doc !== 'object') return make();
  let m = ONCE.get(doc);
  if (!m) ONCE.set(doc, m = new Map());
  if (!m.has(key)) m.set(key, make());
  return m.get(key);
}

/** La mission lue (MS.readMission) d'un document, une fois (edOnce) : le déroulé, « À compléter », la mise à jour sur place et le
 *  profil la lisaient chacun. */
const edMission = doc => edOnce(doc, 'read', () => MS.readMission(doc));

/** Ce que les tiroirs ont « à compléter » (DR.drawersTodo) pour un document, une fois (edOnce). */
const edDrawersTodo = doc => edOnce(doc, 'dtodo', () => DR.drawersTodo(doc));

/** « À compléter » de la séance : ED.todo, ou dans l'atelier voilé ED.veilTodo (rien du caché, ni tiroir ni lieu caché). Calculé une
 *  fois par document (edOnce ; dans l'atelier voilé la clé porte les lieux cachés) : cinq marques d'étape, six lignes, la liste et le
 *  bouton le demandaient chacun. */
function edTodos(e, doc) {
  const list = edOnce(doc, e?.veil ? `todo:${(e.veilHide || []).join()}` : 'todo', () => e?.veil ? ED.veilTodo(doc, edShown(e, e.places || ED.placesOf(doc))) : ED
      .todo(
        doc)),
    s = state();
  if (!s || !list.some(t => t.key === 'origin' || t.key === 'destination')) return list;
  // SOG-0506 (la réserve de l'utilisateur) : un départ ou une arrivée que la base place (un code connu, écrit sans position) n'est pas « à placer » — la
  // carte le dessine déjà là ; hors de edOnce, car la base répond après le premier calcul (adPosOf redessine à sa réponse)
  const at = ED.endsAt(doc, k => adPosOf(s, k)),
    placed = key => Number.isFinite(+at?.[key]?.lat) && Number.isFinite(+at?.[key]?.lon) && at[key].lat !== null && at[key].lon !== null;
  return list.filter(t => !(t.key === 'origin' && placed('origin') || t.key === 'destination' && placed('destination')));
}

/** Le document où l'on cherche QUI CITE un lieu avant de le retirer (SOG-0459, retouche de Sécurisation) : celui de la séance ; dans
 *  l'atelier voilé, sans ses `phases` — un lieu neuf à qui l'on donne l'identifiant qu'un tiroir caché cite (« ZONE-1 » se devine)
 *  ne doit pas faire dire « cité par : clé du tiroir 2 » (une sonde). Le document enregistré, lui, garde ses tiroirs intacts : seul
 *  le message change (withRefs ne suit que les lieux du fichier). */
function edCiteDoc(e) {
  const d = edDoc(e);
  if (!e?.veil || !d || typeof d !== 'object') return d;
  const out = {
    ...d
  };
  delete out.phases;
  return out;
}

/** Vrai quand une étape de la fiche n'a rien à compléter (edTodos : la marque ✓ ou !). */
const edStepOk = (e, doc, step) => !edTodos(e, doc).some(t => t.step === step);

/** L'étape Équipes : une ligne par équipe (indicatif, service, type OACI, rôle), « Retirer » ; « + Équipe » ajoute une ligne. */
function edTeamsHtml(s) {
  const rows = s.ed.teams || [],
    inp = (i, f, v, label, extra = '') => `<label class="f-field"><span class="ms-tlabel f-muted">${esc(s.tt(label))}</span><input data-k="edteam" data-i="${i}" data-f="${f}" value="${esc(v)}" placeholder="${esc(s.tt(label))}" autocomplete="off"${extra}></label>`;
  return `<h3>2. ${esc(s.tt(TX.stepTeams))}</h3>
    <div class="f-list ms-edteams" data-edteams>${rows.length ? `<div class="ms-edteam ms-edthead f-muted" aria-hidden="true">${[TX.edTeamName, TX.edTeamType, TX.edTeamService, TX.edTeamRole].map(l => `<span>${esc(s.tt(l))}</span>`).join('')}<span></span></div>` : ''}${rows.length ? rows.map((r, i) => `<div class="ms-edteam" data-team="${i}">${inp(i, 'name', r.name, TX.edTeamName, ' maxlength="80"')}${inp(i, 'type', r.type, TX.edTeamType, ' maxlength="60" autocapitalize="characters"')}${inp(i, 'service', r.service, TX.edTeamService, ' maxlength="120"')}${inp(i, 'role', r.role, TX.edTeamRole, ' maxlength="200"')}<button type="button" class="ms-edtdel" data-do="edteamdel" data-i="${i}" title="${esc(s.tt(TX.edTeamDel))}" aria-label="${esc(s.tt(TX.edTeamDel))}">✕</button></div>`).join('') : `<p class="f-muted" data-noteam>${esc(s.tt(TX.edTeamNone))}</p>`}<div class="ms-adsug" id="ed-cssug" data-cssug role="listbox" aria-label="${esc(s.tt(edAdCs(s).texts.listLabel))}" hidden></div></div>
    ${rows.length < ED.TEAMS_MAX ? `<button type="button" data-do="edteamadd">${esc(s.tt(TX.edTeamAdd))}</button>` : ''}`;
}

/** Une coordonnée en degrés et minutes : « 44°36′N 1°24′E » ; « à placer » sans position. */
function dms(s, lat, lon) {
  // la saisie telle quelle (« 44,9 » : la virgule décimale), hors bornes ou illisible : « à placer », comme à l'écriture (withPlaces)
  const num = (v, max) => {
      const n = Number(String(v ?? '').trim().replace(',', '.'));
      return String(v ?? '').trim() !== '' && Number.isFinite(n) && Math.abs(n) <= max ? n : null;
    },
    la = num(lat, 90),
    lo = num(lon, 180);
  if (la === null || lo === null) return s.tt(TX.plUnplaced);
  lat = la;
  lon = lo;
  const f = (v, p, n) => {
    const a = Math.abs(+v),
      d = Math.floor(a),
      m = Math.round((a - d) * 60);
    return `${m === 60 ? d + 1 : d}°${String(m === 60 ? 0 : m).padStart(2, '0')}′${+v < 0 ? n : p}`;
  };
  return `${f(lat, 'N', 'S')} ${f(lon, 'E', 'W')}`;
}

/** Un nombre écrit dans une phrase (« portée 0,3 NM ») : la virgule décimale, sauf en anglais ; le champ, lui, garde sa saisie. */
const dec = (s, v) => (s.ctx.lang?.() || 'fr') === 'en' ? String(v ?? '') : String(v ?? '').replace('.', ',');
/** Ce que dit un champ de la fiche d'un lieu (SOG-0482) : les champs numériques — position, rayon, portée, hauteurs — prennent la virgule décimale en français ;
 *  la saisie accepte la virgule ET le point (ED.coord, edNum), le fichier garde un nombre. */
const edNumShown = (s, f, v) => ['lat', 'lon', 'radius', 'range', 'height', 'alt'].includes(f) ? dec(s, v) : String(v ?? '');

/** Ce que dit une ligne des Lieux, en texte (SOG-0468) : { title(r), detail(r, i), zk, ok } — UNE source pour la liste (edItinHtml) et pour
 *  la mise à jour sur place d'edRefresh, qui ne fabrique plus la liste en HTML pour n'en relire que ces deux textes. `rows` : les lignes de
 *  la séance ; `doc` : le document de la séance (qui cite une zone ou un objet comme clé). */
function edPlaceTexts(s, rows, doc) {
  const e = s.ed,
    zk = v => TX[`zk_${v}`] ? s.tt(TX[`zk_${v}`]) : v,
    ok = v => EDTX[`ok_${v}`] ? s.tt(EDTX[`ok_${v}`]) : v,
    // qui emploie une zone ou un objet comme clé : « clé du tiroir 2 » (SOG-0445 : un tiroir CITE une zone ou un objet de la mission)
    // dans l'atelier voilé, rien ne dit qu'un tiroir cite un lieu (SOG-0459)
    usedBy = i => e.veil ? [] : ED.citedBy(doc, rows, i).filter(c => c.where === 'drawerKey' || c.where === 'drawerActor').map(c => s.tt(
      EDTX.plKeyOf, {
        name: c.name
      })),
    // la position que dit la ligne d'une étape : jamais pour une zone (lot 4, décision d'ergonome : « recherche · clé du tiroir 1 · cercle 5 km ») ; « à remplir » pour un départ ou une arrivée sans rien
    posText = r => {
      if (r.kind === 'zone') return '';
      const d = dms(s, ...edLinePos(s, r));
      return d === s.tt(TX.plUnplaced) && (r.kind === 'dep' || r.kind === 'arr') ? s.tt(EDTX.itFill) : d;
    },
    // ce que dit la ligne d'une ÉTAPE de route (les phrases de ce qui la cite, `cl`, à leur place) : sa sorte ou son rôle, sa forme, sa position
    build = (r, cl) => [r.kind === 'zone' ? zk(r.zkind) : '', r.role, ...cl, r.kind === 'zone' && r.poly ? s.tt(TX.plPoly, {
      n: r.poly
    }) : r.kind === 'zone' && r.radius ? s.tt(TX.plCircle, {
      r: dec(s, r.radius)
    }) : '', r.kind === 'zone' && r.tot ? s.tt(TX.plTot, {
      n: r.tot
    }) : '', r.kind === 'rdv' ? r.participants : '', posText(r)].filter(Boolean).join(' · '),
    detail = (r, i) => build(r, r.kind === 'zone' ? usedBy(i) : []);
  // « Hors itinéraire » (lot 3) : un lieu qui n'est NI une étape NI la clé d'un tiroir dit sa sorte ou son rôle et ce qui le cite — la carte qui le montre, la chronologie, la route d'une cible, un
  // tiroir — ou « rien ne cite ce lieu : le pilote ne le verra pas » (avec « ! ») ; rien d'autre (pas de position, de rayon ni de portée : la fiche les dit)
  const cite = c => c.where === 'map' ? s.tt(EDTX.itCiteMap, {
      n: ED.mapsOf(doc).findIndex(m => m.id === c.name) + 1 || ''
    }) : c.where === 'event' ? s.tt(EDTX.itCiteEvent) : c.where === 'objectRoute' ? s.tt(EDTX.itCiteTarget, {
      name: c.name
    }) : c.where === 'alert' ? s.tt(EDTX.itCiteAlert, {
      name: c.name
    }) : c.where === 'drawerKey' ? s.tt(EDTX.plKeyOf, {
      name: c.name
    }) : ['drawer', 'drawerActor', 'drawerStop'].includes(c.where) ? s.tt(EDTX.itCiteDrawer, {
      name: c.name
    }) : '',
    outDetail = (r, i) => {
      const who = e.veil ? [] : ED.citedBy(doc, rows, i).map(cite).filter(Boolean);
      return {
        bad: !who.length,
        text: [r.kind === 'zone' ? zk(r.zkind) : r.kind === 'object' ? ok(r.okind) : r.role, ...(who.length ? who : [s.tt(EDTX[
            `itNoCite_${['zone', 'object', 'rdv', 'target'].includes(r.kind) ? r.kind : 'pt'}`])])]
          .filter(Boolean).join(' · ')
      };
    };
  return {
    zk,
    ok,
    detail,
    outDetail,
    // « ! » : un lieu à remplir ou à placer (le départ et l'arrivée sans nom ni position, une position qui manque ; un contour a ses sommets)
    needs: r => !(r.kind === 'zone' && r.poly) && !edPos({
      lat: edLinePos(s, r)[0],
      lon: edLinePos(s, r)[1]
    }) || (r.kind === 'dep' || r.kind === 'arr') && !String(r.name ?? '').trim(),
    title: r => [r.id, r.name].filter(Boolean).join(' · ') || (r.kind === 'dep' ? s.tt(EDTX.itNewDep) : r.kind === 'arr' ? s.tt(EDTX
      .itNewArr) : s.tt(TX.plUnplaced))
  };
}

/** La fiche d'un lieu (ses champs, « OK », « Retirer ») : celle d'aujourd'hui, extraite de la liste des Lieux — l'itinéraire (SOG-0482) la pose SOUS
 *  la ligne choisie. `said` : { zk, ok } de edPlaceTexts. Tout texte du fichier passe par esc(). */
/** Le champ commun de la suite pour Départ et Arrivée (frame/lib/ad_field.js ; SOG-0465, SOG-0480) : le code d'un terrain ou d'une hélistation, ou un nom ; son nom dessous (data-adline), la liste posée dessous (data-adsug). */
function edAdFieldHtml(s, k, label, v) {
  return `<label class="f-field"><span>${esc(s.tt(label))}</span><input data-k="${k}" value="${esc(ED.fieldText(v))}" maxlength="160" autocomplete="off" spellcheck="false" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="ed-adsug" placeholder="${esc(s.tt(TX.edPlaceHint))}"><small class="ms-adname" data-adline="${k}"></small></label><div class="ms-adsug" id="ed-adsug" data-adsug role="listbox" aria-label="${esc(s.tt(edAd(s).texts.listLabel))}" hidden></div>`;
}

function edPlaceFormHtml(s, r, i, {
  zk,
  ok
}, embedded = false, extra = '', outside = false) {
  const e = s.ed,
    field = (i, f, label, v, extra = '') => `<label class="f-field"><span>${esc(s.tt(label))}</span><input data-k="edplace" data-i="${i}" data-f="${f}" value="${esc(edNumShown(s, f, v))}" autocomplete="off"${extra}></label>`;
  const fixed = r.kind === 'dep' || r.kind === 'arr',
    num = ' inputmode="decimal" maxlength="12"',
    // lot 4 : un lieu « à placer » (sans position) offre « Placer sur la carte » sous ses coordonnées (au téléphone, la carte est repliée : le bouton la déplie)
    onMapBtn = !r.poly && ['pt', 'target', 'rdv', 'zone', 'object'].includes(r.kind) && !edPos(r) ? `<div class="f-row ms-plonmap"><button type="button" data-do="edplaceonmap" data-i="${i}">${esc(s.tt(EDTX.plPlaceOnMap))}</button></div>` : '';
  // un objet à trouver : son identifiant est donné par l'atelier (jamais saisi) ; sept champs
  if (r.kind === 'object') {
    // la règle des sept : le nom, la sorte, la latitude, la longitude, la portée, « trouvé sur la parole du pilote », et UN repli
    // « Hauteur — facultatif » (la hauteur de détection et l'altitude de l'objet), fermé d'office, qui dit son contenu quand il est rempli
    const heights = [r.height ? s.tt(EDTX.plHeightIs, {
        h: dec(s, r.height)
      }) : '', r.alt ? s.tt(EDTX.plAltIs, {
        a: dec(s, r.alt)
      }) : ''].filter(Boolean).join(' · '),
      // SOG-0521 : une station de retardant ne se « trouve » pas — ni portée, ni « trouvé sur la parole du pilote », ni hauteurs ; ce que
      // le fichier en porte reste tel quel (rien n'est réécrit tant qu'on n'y touche pas)
      station = r.okind === 'refill';
    return `<div class="ms-plform" data-plform="${i}">
        <div class="f-row">${field(i, 'name', TX.plName, r.name, ' maxlength="120"')}<label class="f-field ms-plkind"><span>${esc(s.tt(EDTX.plOKind))}</span><select data-k="edplace" data-i="${i}" data-f="okind"><option value=""></option>${[...new Set([...MS.OBJECT_KINDS, r.okind].filter(Boolean))].map(v => `<option value="${esc(v)}"${v === r.okind ? ' selected' : ''}>${esc(ok(v))}</option>`).join('')}</select></label></div>
        <div class="f-row ms-ll">${field(i, 'lat', TX.plLat, r.lat, num)}${field(i, 'lon', TX.plLon, r.lon, num)}</div>${onMapBtn}
        ${station ? extra : `${outside ? '' : `<div class="f-row">${field(i, 'range', EDTX.plRange, r.range, num)}${extra}</div>`}
        <label class="ms-plcheck"><input type="checkbox" data-k="edplace" data-i="${i}" data-f="confirm"${r.confirm ? ' checked' : ''}><span>${esc(s.tt(EDTX.plConfirm))}</span></label>
        <details class="ms-plfold" data-plheights><summary>${esc(heights ? `${s.tt(EDTX.plHeightsOf)} — ${heights}` : s.tt(EDTX.plHeights))}</summary>
          <div class="f-row">${field(i, 'height', EDTX.plHeight, r.height, num)}${field(i, 'alt', EDTX.plAlt, r.alt, num)}</div></details>`}
        ${embedded && !r.moving ? '' : `<p class="f-muted" data-plid>${esc([embedded ? '' : r.id, r.moving ? s.tt(EDTX.plMoving) : ''].filter(Boolean).join(' · '))}</p>`}
        ${embedded ? '' : `<div class="f-row"><button type="button" data-do="edplaceok">${esc(s.tt(TX.plDone))}</button><button type="button" class="f-linkbtn" data-do="edplacedel" data-i="${i}">${esc(s.tt(e.placeAsk === i ? EDTX.itDelAnyway : EDTX.itDelObject))}</button></div>`}</div>`;
  }
  // SOG-0480 : le Nom d'un point tournant, d'une cible ou d'un rendez-vous est le champ commun de la suite (points de la base compris) ;
  // sa liste est posée dans la rangée (data-adsug) ; les autres champs du lieu gardent data-k="edplace"
  // SOG-0506 : un point nommé de la base, à la position de la base, est verrouillé — ses champs de position en lecture seule, la source dite
  const named = ['pt', 'target', 'rdv'].includes(r.kind),
    src = edSrcOf(s, r),
    lock = src ? ' readonly' : '',
    srcLine = named || fixed ? `<p class="f-muted ms-plsrc" data-plsrc${src ? '' : ' hidden'}>${esc(edSrcText(s, src))}</p>` : '',
    nameField = named ? `<label class="f-field"><span>${esc(s.tt(TX.plName))}</span><input data-k="edplname" data-i="${i}" data-f="name" value="${esc(r.name ?? '')}" maxlength="120" autocomplete="off" spellcheck="false" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="ed-ptsug" placeholder="${esc(s.tt(EDTX.plNameHint))}"></label><div class="ms-adsug" id="ed-ptsug" data-adsug role="listbox" aria-label="${esc(s.tt(EDTX.plNameList))}" hidden></div>` : field(i, 'name', TX.plName, r.name, ' maxlength="120"');
  return `<div class="ms-plform" data-plform="${i}"${named ? ' data-adform' : ''}>${fixed ? `<div class="f-row ms-adrow">${edAdFieldHtml(s, r.kind === 'dep' ? 'eddep' : 'edarr', r.kind === 'dep' ? TX.edDep : TX.edArr, r.kind === 'dep' ? e.cadre.dep : e.cadre.arr)}</div>` : `<div class="f-row${named ? ' ms-adrow' : ''}">${nameField}</div>`}
        ${r.kind === 'zone' && r.poly ? `<p class="f-muted" data-plshape="${r.ring ? 'contour' : 'kept'}">${esc(r.ring ? s.tt(EDTX.plContour, { n: r.poly }) : s.tt(TX.plPolyKept, { n: r.poly }))}</p>` : `<div class="f-row ms-ll">${field(i, 'lat', TX.plLat, r.lat, num + lock)}${field(i, 'lon', TX.plLon, r.lon, num + lock)}</div>${onMapBtn}${srcLine}`}
        ${r.kind === 'zone' ? `<div class="f-row"><label class="f-field"><span>${esc(s.tt(TX.plKind))}</span><select data-k="edplace" data-i="${i}" data-f="zkind"><option value=""></option>${[...new Set(['search', 'mission', 'exclusion', r.zkind].filter(Boolean))].map(v => `<option value="${esc(v)}"${v === r.zkind ? ' selected' : ''}>${esc(zk(v))}</option>`).join('')}</select></label>${field(i, 'role', TX.plRole, r.role, ' maxlength="200"')}</div>` : fixed ? '' : field(i, 'role', TX.plRole, r.role, ' maxlength="200"')}
        ${r.kind === 'zone' ? `<div class="f-row">${r.poly ? '' : field(i, 'radius', TX.plRadius, r.radius, num)}${field(i, 'tot', TX.plTotF, r.tot, ' inputmode="numeric" maxlength="5"')}</div>` : ''}
        ${r.kind === 'rdv' ? field(i, 'participants', TX.plParticipants, r.participants, ' maxlength="400"') : ''}
        ${fixed || embedded ? '' : `<div class="f-row">${field(i, 'id', TX.plId, r.id, ' maxlength="40"')}</div>`}
        <div class="f-row">${embedded ? '' : `<button type="button" data-do="edplaceok">${esc(s.tt(TX.plDone))}</button>`}${r.kind === 'zone' && (!r.poly || r.ring) ? `<button type="button" data-do="edzoneshape" data-i="${i}">${esc(s.tt(r.poly ? EDTX.plToRound : EDTX.plToContour))}</button>` : ''}${fixed || embedded ? '' : `<button type="button" class="f-linkbtn" data-do="edplacedel" data-i="${i}">${esc(s.tt(e.placeAsk === i ? EDTX.itDelAnyway : r.kind === 'zone' ? EDTX.itDelZone : EDTX.itDelPlace))}</button>`}</div></div>`;
}

/** La route du départ de la séance : ses identifiants (s.ed.route quand elle a été retouchée, sinon ceux du fichier). */
const edRoute = e => e.route || ED.routeShown(edDoc(e)).ids; // SOG-0684 : l'ordre que le lecteur lit (écrit, profil vertical ou déduit)

/** L'étape Récit (cinq éléments : résumé, description, objectif principal, objectifs secondaires, charge). */
function edStoryHtml(s) {
  const t = s.ed.story || {},
    area = (f, label, v, rows, extra = '') => `<label class="f-field"><span>${esc(s.tt(label))}</span><textarea data-k="edstory" data-f="${f}" rows="${rows}"${extra}>${esc(v)}</textarea>${f === 'summary' ? `<small class="f-muted" data-stcount>${esc(s.tt(TX.stCount, { n: String(v).length, m: ED.SUMMARY_MAX }))}</small>` : ''}</label>`,
    inp = (f, label, v, extra = '') => `<label class="f-field"><span>${esc(s.tt(label))}</span><input data-k="edstory" data-f="${f}" value="${esc(v)}" autocomplete="off"${extra}></label>`;
  return `<h3>4. ${esc(s.tt(TX.stepStory))}</h3>
    ${area('summary', TX.stSummary, t.summary, 4)}
    ${area('description', TX.stDescription, t.description, 8, ` maxlength="${ED.TEXT_MAX}"`)}
    ${area('primary', TX.stPrimary, t.primary, 2, ' maxlength="2000"')}
    ${area('secondary', TX.stSecondary, t.secondary, 3)}
    <div class="f-row ms-stload">${inp('payload', TX.stPayload, t.payload, ' maxlength="2000"')}${inp('mass', TX.stMass, t.mass, ' inputmode="decimal" maxlength="7"')}${inp('pax', TX.stPax, t.pax, ' inputmode="numeric" maxlength="4"')}</div>`;
}

/** L'étape Risques : une ligne « danger → parade » par risque, « Modifier » en ouvre les champs sur place ; « + Risque ». */
function edRisksHtml(s) {
  const e = s.ed,
    rows = e.risks || [],
    field = (i, f, label, v) => `<label class="f-field"><span>${esc(s.tt(label))}</span><input data-k="edrisk" data-i="${i}" data-f="${f}" value="${esc(v ?? '')}" maxlength="300" autocomplete="off"></label>`;
  return `<h3>5. ${esc(s.tt(TX.stepRisks))}</h3>
    <div class="f-list" data-edrisks>${rows.length ? rows.map((r, i) => `<div class="ms-plrow ms-rkrow" data-risk="${i}"><span class="ms-plbody"><b>${esc(r.hazard || s.tt(TX.rkNoHazard))}${r.mitigation ? ` → ${esc(r.mitigation)}` : ''}</b>${r.consequence ? `<span class="f-muted">${esc(r.consequence)}</span>` : ''}</span><button type="button" class="f-linkbtn" data-do="edrisk" data-i="${i}">${esc(s.tt(TX.edModify))}</button>${e.riskEdit === i ? `<div class="ms-plform" data-rkform="${i}">${field(i, 'hazard', TX.rkHazard, r.hazard)}${field(i, 'consequence', TX.rkConsequence, r.consequence)}${field(i, 'mitigation', TX.rkMitigation, r.mitigation)}<div class="f-row"><button type="button" data-do="edriskok">${esc(s.tt(TX.plDone))}</button><button type="button" data-do="edriskdel" data-i="${i}">${esc(s.tt(TX.plRemove))}</button></div></div>` : ''}</div>`).join('') : `<p class="f-muted" data-norisk>${esc(s.tt(TX.rkNone))}</p>`}</div>
    ${rows.length < ED.RISKS_MAX ? `<div class="f-row ms-pladd"><button type="button" data-do="edriskadd">${esc(s.tt(TX.rkAdd))}</button></div>` : ''}`;
}

/** L'étape Chronologie et cartes : le déroulé (editor_flow_view.js : les événements et les tiroirs rangés par l'heure, « ＋ Événement »,
 *  « ＋ Tiroir », la fiche d'un événement) ; puis les cartes déclarées et « Proposer les cartes depuis les lieux » (des entrées : les
 *  images se font au studio de la V2). */
function edTimelineHtml(s) {
  const e = s.ed,
    doc = edDoc(e),
    maps = ED.mapsOf(doc),
    // les cartes proposées nomment les zones par leur rang : dans l'atelier voilé, elles ne se proposent pas (un rang dirait le caché)
    missing = e.veil ? [] : ED.proposedMaps(doc);
  return `<h3>6. ${esc(s.tt(TX.stepTimeline))}</h3>
    ${FV.flowHtml(s, FLOW_H)}
    <div class="ms-edsub" data-edmapsgrp><h4>${esc(s.tt(TX.mpTitle))}</h4>
    <div class="f-list" data-edmaps>${maps.length ? maps.map(m => `<div class="ms-plrow ms-rkrow" data-map="${esc(m.id)}"><span class="ms-plbody"><b>${esc(TX[`mt_${m.type}`] ? s.tt(TX[`mt_${m.type}`]) : m.type || m.id)}</b><span class="f-muted">${esc([m.description || m.id, m.unplaced ? s.tt(TX.mpUnplaced) : ''].filter(Boolean).join(' · '))}</span></span></div>`).join('') : `<p class="f-muted" data-nomap>${esc(s.tt(TX.mpNone))}</p>`}</div>
    ${missing.length ? `<div class="f-row ms-pladd"><button type="button" data-do="edmapspropose">${esc(s.tt(TX.mpPropose, { n: missing.length }))}</button></div>` : ''}</div>`;
}

/** Ce que le déroulé (editor_flow_view.js) prend de l'atelier : le document de la séance, les lignes montrées (atelier voilé), les tiroirs,
 *  le dessin, le rafraîchissement sur place et « Annuler le geste » vidé. */
const FLOW_H = {
  doc: edDoc,
  shown: edShown,
  drawers: e => edDrawers(e),
  draw: s => draw(s),
  refresh: s => edRefresh(s),
  clear: e => edUndoClear(e),
  remember: e => edMapRemember(e),
  said: (s, r) => edSaid(s, r) // SOG-0620 : « Annuler le geste » rend l'état d'avant (edMapSnap) ; la clé dite en clair
};

/** Vrai sur un module large (la fiche à côté de la carte) : à l'ouverture, le premier groupe de la fiche est déplié ; sur un module
 *  étroit (un téléphone) tous les groupes sont repliés et disent leur contenu en une ligne (l'ergonome, 17 nov.). */
const edWide = s => (s.el?.clientWidth || 0) >= 850;

/** Les noms des six groupes de la fiche du départ (les six étapes de l'éditeur). */
const edNames = () => ({
  cadre: TX.stepCadre,
  teams: TX.stepTeams,
  places: TX.stepPlaces,
  story: TX.stepStory,
  risks: TX.stepRisks,
  timeline: TX.stepTimeline
});

/** Ce qu'un groupe de la fiche contient, dit en une ligne (un groupe replié ne cache pas ce qu'il porte). « à remplir » seulement pour un groupe
 *  que `ED.todo` exige (équipes, récit, risques, chronologie) : « Lieux » sans lieu propre dit « aucun lieu », sa marque est ✓. */
function edLine(s, doc, k) {
  const c = s.ed.cadre;
  if (k === 'cadre') return [c.family, c.series !== '' ? s.tt(TX.edSeriesN, {
    n: c.series
  }) : '', ED.liaisonTitle(c.dep, c.arr)].filter(Boolean).join(' · ');
  if (k === 'teams') {
    const t = ED.teamsOf(doc);
    return t.length ? `${s.tt(EDTX.atLine_teams, { n: t.length })} · ${t.slice(0, 2).map(x => x.name).filter(Boolean).join(', ')}${t.length > 2 ? '…' : ''}` : s.tt(EDTX.atLine_none);
  }
  if (k === 'places') {
    const n = edShown(s.ed, ED.placesOf(doc)).filter(p => p && !['dep', 'arr'].includes(p.kind)).length; // SOG-0459 : le visible seul
    return n ? s.tt(EDTX.atLine_places, {
      n
    }) : s.tt(EDTX.atLine_noplace); // pas « à remplir » : ED.todo n'exige aucun lieu, la marque dit ✓ (SOG-0500)
  }
  if (k === 'story') {
    const n = ED.storyOf(doc).summary.length;
    return n ? s.tt(EDTX.atLine_story, {
      n
    }) : s.tt(EDTX.atLine_none);
  }
  if (k === 'risks') {
    const n = ED.risksOf(doc).length;
    return n ? s.tt(EDTX.atLine_risks, {
      n
    }) : s.tt(EDTX.atLine_none);
  }
  const n = ED.eventsOf(doc).length,
    m = ED.mapsOf(doc).length;
  return n || m ? s.tt(EDTX.atLine_timeline, {
    n,
    m
  }) : s.tt(EDTX.atLine_none);
}

/** Le contenu d'un groupe déplié : le formulaire de son étape (inchangé). L'itinéraire a son cadre (edItinHtml). */
const edGroupBody = (s, k) => k === 'teams' ? edTeamsHtml(s) : k === 'story' ? edStoryHtml(s) : k === 'risks' ? edRisksHtml(s) : k ===
  'timeline' ? edTimelineHtml(s) : edCadreHtml(s);

/** Ce que dit la ligne d'un tiroir de sa clé (lot 3 : la clé n'est plus une ligne en retrait, elle est dite ici) : « clé : objet à trouver · OBJ-1 Naufragé »,
 *  « clé : heure · H + 60 min », « clé : zone de passage · ZONE-1 » — les phrases de clé d'aujourd'hui (atKey_<sorte>), puis ce qu'elle désigne. `d` : un tiroir du lecteur. */
function edKeyLine(s, d, rows = []) {
  // lot 4 : la clé de la fiche — le lecteur la lit « geste du pilote » quand l'objet ou la zone manque ; la ligne dit alors la clé de la fiche, « à placer » (« à dessiner » pour une zone)
  const row = rows.find(x => x.id === d?.id);
  if (row && ['object', 'zone'].includes(row.key) && !['object', 'zone'].includes(d?.key?.kind)) return `${s.tt(EDTX[`atKey_${row.key}`])} · ${s.tt(row.key === 'zone' ? EDTX.itKeyToDraw : EDTX.itKeyToPlace)}`;
  const k = d?.key || {},
    base = s.tt(EDTX[`atKey_${k.kind}`] || EDTX.atKey_hand),
    n = Number.isFinite(+k.delayMin) ? +k.delayMin : 0,
    more = k.kind === 'object' ? [k.object?.id, k.object?.name].filter(Boolean).join(' ') : k.kind === 'zone' ? String(k.zoneId || '') : k
    .kind === 'time' ?
    k.point && k.point !== 'ORIGIN' ? s.tt(n ? EDTX.dwSaid_time : EDTX.dwSaid_time0, {
      n: dec(s, n),
      p: k.point
    }) : s.tt(EDTX.trAt, {
      m: dec(s, n)
    }) : '';
  return more ? `${base} · ${more}` : base;
}

/** Ce que dit la ligne d'un lieu de la SUITE de route d'un tiroir (lot 4, décision d'ergonome : comme la maquette, sans coordonnées) : « suite de route du tiroir 2 » ;
 *  '' pour une autre ligne. `at` : l'adresse de la ligne (« drawer:C:0 »). */
function edSuiteText(s, doc, at) {
  const m = /^drawer:([^:]+):\d+$/.exec(String(at || ''));
  const d = m && !s.ed.veil ? (edMission(doc)?.drawers || []).find(x => x.id === m[1]) : null;
  return d ? s.tt(EDTX.itSuiteOf, {
    n: d.rank
  }) : '';
}

/** Où le « ＋ » d'une ligne ajoute (lot 4) : { list: 'route' | <id d'un tiroir>, idx: la place dans cette liste, drawer: la place d'un tiroir ajouté dans l'ordre des tiroirs } ; null si l'adresse ne désigne rien.
 *  « arr » (le « ＋ » au-dessus de l'Arrivée) : la fin de la route du départ (avant l'arrivée qu'elle termine) ; « start:n » : juste après le lieu n de la route ; « drawer:T:n » : juste après le lieu n de la suite du
 *  tiroir T ; « drawer:T » (la ligne d'un tiroir) : au début de sa suite. Un tiroir ajouté ne coupe jamais une route : depuis la route du départ il va avant le premier tiroir (depuis « arr » : après le dernier),
 *  depuis un tiroir ou sa suite il va APRÈS ce tiroir et sa suite. */
function edPlusTarget(e, at) {
  const route = edRoute(e),
    drawers = edDrawers(e),
    pos = id => drawers.findIndex(r => r.id === id);
  if (at === 'arr') return {
    list: 'route',
    idx: ED.routeAddStart(route, '\u0000').lastIndexOf('\u0000'),
    drawer: drawers.length
  };
  let m = /^start:(\d+)$/.exec(at);
  if (m) return {
    list: 'route',
    idx: +m[1] + 1,
    drawer: 0
  };
  m = /^drawer:([^:]+):(\d+)$/.exec(at);
  if (m) return pos(m[1]) < 0 ? null : {
    list: m[1],
    idx: +m[2] + 1,
    drawer: pos(m[1]) + 1
  };
  m = /^drawer:([^:]+)$/.exec(at);
  return m && pos(m[1]) >= 0 ? {
    list: m[1],
    idx: 0,
    drawer: pos(m[1]) + 1
  } : null;
}

/** Le jeton posé dans la liste visée par `tg` (edPlusTarget) : l'adresse de la ligne qu'il devient (« start:2 », « drawer:C:0 »), ou '' quand la liste est pleine (rien n'est changé). */
function edPlusInsert(e, tg, token) {
  if (tg.list === 'route') {
    const route = edRoute(e);
    if (route.length >= ED.ROUTE_MAX) return '';
    e.route = [...route.slice(0, tg.idx), token, ...route.slice(tg.idx)];
    return `start:${tg.idx}`;
  }
  const r = edDrawerRowOf(e, tg.list);
  if (!r || r.route.length >= 60) return '';
  r.route = [...r.route.slice(0, tg.idx), token, ...r.route.slice(tg.idx)];
  return `drawer:${tg.list}:${tg.idx}`;
}

/** Le « ＋ » (lot 4 ; le bouton du module, dans la rangée des flèches : le bloc du cadre ne le dessine pas, INTEGRATION § 12h) et son menu — ne propose que le possible :
 *  Point, Zone, Rendez-vous, Cible (s'il n'y en a pas), Tiroir (jamais dans l'atelier voilé, ni quand les douze lettres sont prises), puis, sous « Hors itinéraire », les lieux de cette liste
 *  (jamais un objet : le lecteur ne le résout pas dans une route). `at` : l'adresse de la ligne choisie, ou « arr ». → { btn, menu } */
function edPlusHtml(s, at, rows, lines, reader, title, end = false) {
  const e = s.ed,
    open = e.plus === at,
    items = [
      ['pt', EDTX.itMenuPt],
      ['zone', EDTX.itMenuZone],
      ['rdv', EDTX.itMenuRdv]
    ];
  if (!e.veil && !rows.some(r => r && r.kind === 'target')) items.push(['target', EDTX.itMenuTarget]);
  if (!e.veil && reader.length < MS.DRAWER_IDS.length) items.push(['drawer', EDTX.itMenuDrawer]);
  const outs = lines.filter(l => l.kind === 'place' && l.where === 'out' && rows[l.i] && rows[l.i].kind !== 'object'),
    label = s.tt(end ? EDTX.itPlusEnd : EDTX.itPlus);
  return {
    btn: `<button type="button" class="${end ? 'ms-itin-addplus' : 'ms-itin-plus'}" data-do="edplus" data-at="${esc(at)}" aria-label="${esc(label)}" aria-expanded="${open}">＋</button>`,
    menu: open ? `<div class="ms-itin-menu" data-plusmenu data-at="${esc(at)}">${items.map(([k, tx]) => `<button type="button" data-do="edplusadd" data-add="${k}">${esc(s.tt(tx))}</button>`).join('')}${outs.length ? `<p class="ms-itin-mcap" data-plusout>${esc(s.tt(EDTX.atOut))}</p>${outs.map(l => `<button type="button" class="ms-itin-wide" data-do="edplusadd" data-add="out" data-i="${l.i}">${esc(title(rows[l.i]))}</button>`).join('')}` : ''}</div>` : ''
  };
}

/** Un clic (ou un toucher qui en fait un) qui tombe SUR une poignée du glisser n'est jamais un geste de la ligne (SOG-0482, lot 7b) : sans cela, la poignée d'un tiroir étant dans son bouton, un
 *  simple toucher dessus — ou un glisser relâché à son point de départ — remonterait au bouton (edsel) et choisirait la ligne. Arrêté ici, au plus près (écouteur de capture de la racine du module,
 *  avant le geste délégué du module) ; le glisser lui-même est au bloc (frame/lib/reorder.js), qui ne reçoit que des pointeurs. */
function edHandleClick(e) {
  if (e.target instanceof Element && e.target.closest('.f-reorder-handle')) e.stopPropagation();
}

/** La poignée du glisser d'une ligne de l'itinéraire (SOG-0482, lot 7b ; le bloc frame/lib/reorder.js, handleHtml) : sur CHAQUE ligne des trois listes qui ont les flèches — la route du
 *  départ (liste « route »), la suite de route d'un tiroir (« suite:<tiroir> »), les tiroirs entre eux (« tiroirs ») —, jamais sur le Départ, l'Arrivée ni « Hors itinéraire » ; le bloc
 *  trouve les lignes d'une liste par leurs poignées, donc une liste dont une ligne n'en a pas ne se glisse pas : rien ici ne dépend de la ligne choisie. '' quand le geste ne vaut pas
 *  (l'essai en cours, l'atelier voilé pour les tiroirs et leur suite). Même identifiant que les flèches : le rang du lieu dans sa route, l'identifiant du tiroir. */
function edHandleHtml(s, run, l, reader) {
  if (run || s.ed.trial?.on) return '';
  const lang = s.ctx.lang?.() || 'fr';
  if (l.kind === 'drawer') {
    const d = reader.find(x => x.id === l.drawer);
    return d && !s.ed.veil ? RO.handleHtml({
      lang,
      list: 'tiroirs',
      id: d.id,
      name: s.tt(EDTX.atDrawer, {
        n: d.rank
      })
    }) : '';
  }
  if (l.kind !== 'place' || l.where !== 'start' && l.where !== 'drawer') return '';
  if (l.where === 'drawer' && (s.ed.veil || !(reader.find(x => x.id === l.drawer) || {}).rank)) return '';
  return RO.handleHtml({
    lang,
    list: l.where === 'start' ? 'route' : `suite:${l.drawer}`,
    id: String(l.n),
    name: (s.ed.places || [])[l.i]?.id || ''
  });
}

/** Les flèches d'une liste de l'itinéraire (SOG-0482, lot 3 ; le bloc frame/lib/reorder.js : ses deux boutons, la flèche au bord GRISÉE avec son titre, jamais cachée) : sous la
 *  ligne choisie d'un lieu de la route du départ (liste « route ») ou de la suite d'un tiroir (liste « suite:<tiroir> »), au-dessus de sa fiche, puis « Retirer … de l'itinéraire »
 *  (le geste d'aujourd'hui : edroutedel, eddrchipdel ; `data-it` l'adresse à la ligne choisie). Le départ et l'arrivée n'ont pas de flèches, ni les lieux « hors itinéraire ».
 *  `id` d'une flèche : le rang du lieu dans sa route (il se lit sur la ligne, un lieu peut y figurer deux fois). */
function edItinMoveHtml(s, l, lines, reader, plus) {
  if (l.where !== 'start' && l.where !== 'drawer') return '';
  const start = l.where === 'start',
    mates = lines.filter(x => x.kind === 'place' && x.where === l.where && (start || x.drawer === l.drawer)),
    i = mates.findIndex(x => x.at === l.at),
    rank = start ? 0 : (reader.find(x => x.id === l.drawer) || {}).rank;
  if (i < 0 || !start && !rank) return '';
  const w = start ? 'start' : 'drawer',
    attrs = `data-where="${w}" data-it="1"${start ? '' : ` data-dr="${esc(l.drawer)}"`}`,
    arrows = RO.arrowsHtml({
      lang: s.ctx.lang?.() || 'fr',
      list: start ? 'route' : `suite:${l.drawer}`,
      id: String(l.n),
      n: mates.length,
      i,
      name: (s.ed.places || [])[l.i]?.id || '',
      why: i === mates.length - 1 ? {
        down: start ? s.tt(EDTX.itLimRoute) : s.tt(EDTX.itLimSuite, {
          n: rank
        })
      } : {}
    });
  return `<div class="ms-itin-mv" data-chipmove="${w}"><div class="ms-itin-mvrow">${arrows}${plus.btn}</div>${plus.menu}<button type="button" class="f-linkbtn" data-do="${start ? 'edroutedel' : 'eddrchipdel'}" ${attrs} data-n="${l.n}">${esc(s.tt(EDTX.itRemove))}</button></div>`;
}

/** Les flèches d'un tiroir (liste « tiroirs ») : sous sa ligne choisie, au-dessus de sa fiche ; « ↑ » grisé pour le premier (« rien ne s'ouvre avant lui »), « ↓ » grisé pour le dernier
 *  (« l'Arrivée reste à la fin »). Un tiroir bouge AVEC sa suite : sa ligne de route est dans le même élément. `d` : le tiroir du lecteur ; `reader` : les tiroirs montrés. */
function edItinDrawerMoveHtml(s, d, reader, plus) {
  const i = reader.findIndex(x => x.id === d.id);
  if (i < 0) return '';
  return `<div class="ms-itin-mv" data-chipmove="drawers"><div class="ms-itin-mvrow">${RO.arrowsHtml({
    lang: s.ctx.lang?.() || 'fr',
    list: 'tiroirs',
    id: d.id,
    n: reader.length,
    i,
    name: s.tt(EDTX.atDrawer, {
      n: d.rank
    }),
    why: {
      up: s.tt(EDTX.itFirstDrawer),
      down: s.tt(EDTX.itLastDrawer)
    }
  })}${plus.btn}</div>${plus.menu}</div>`;
}

/** Un geste d'une flèche du bloc (frame/lib/reorder.js, `bind`) : { list: 'route' | 'suite:<tiroir>' | 'tiroirs', id, dir }. L'état d'avant est gardé (edMapRemember : « Annuler le geste » le rend,
 *  l'ordre des tiroirs compris), le lieu ou le tiroir déplacé RESTE choisi, sa fiche ouverte ; après le redessin le focus revient sur la même flèche (RO.focusAfter). Aucune flèche ne franchit une limite :
 *  le déplacement se fait dans la liste des lignes MONTRÉES (un jeton que le lecteur ne résout pas reste où il est). */
function edReorder(s, m) {
  // lot 6 : la flèche touchée garde sa place à l'écran — la ligne a changé de rang, la page se décale d'autant (plus de saut)
  const arrow = () => document.activeElement?.matches?.('button[data-reorder]') ? document.activeElement : s.el?.querySelector?.(
      '.ms-itin-mv'),
    top0 = arrow()?.getBoundingClientRect().top,
    out = edReorderDo(s, m),
    top1 = arrow()?.getBoundingClientRect().top;
  if (Number.isFinite(top0) && Number.isFinite(top1) && Math.abs(top1 - top0) > 1) window.scrollBy(0, top1 - top0);
  return out;
}

/** Un lâcher de poignée du bloc (frame/lib/reorder.js, `bind` : onDrop) : { list, id, from, to }, `to` l'indice d'arrivée dans la liste des lignes MONTRÉES une fois la ligne retirée. Le même chemin
 *  qu'une flèche (edReorderDo) : l'état d'avant est gardé (edMapRemember : ↶ le rend), le lieu ou le tiroir déplacé RESTE choisi, l'itinéraire est redessiné, puis le focus revient (RO.focusAfter).
 *  Un tiroir bouge AVEC sa suite (sa ligne du module porte sa route) ; le bloc ne fait jamais sortir un geste de sa liste. Les éléments montrés gardent leurs places entre eux, ce qui est caché
 *  (un jeton que le lecteur ne résout pas) reste où il est. */
function edReorderDrop(s, m) {
  const e = s.ed;
  if (!e || state() !== s || e.trial?.on || !Number.isInteger(m?.to) || !Number.isInteger(m?.from)) return;
  const doc = edDoc(e),
    {
      lines,
      reader
    } = edItinLines(s, doc),
    land = (items, shownIds, idOf) => {
      const r = RO.moveIdTo(shownIds, m.id, m.to, x => x.id),
        spots = shownIds.map(x => items.findIndex((y, k) => idOf(y, k) === x.pos));
      if (!r || spots.some(k => k < 0)) return null;
      const out = [...items];
      r.items.forEach((x, n) => {
        out[spots[n]] = items[spots[shownIds.findIndex(y => y.pos === x.pos)]];
      });
      return {
        out,
        at: shownIds[r.to].pos // la place où la ligne a atterri (les places ne bougent pas, les éléments si)
      };
    },
    dir = m.to < m.from ? 'up' : 'down';
  if (m.list === 'route') {
    const shownIds = lines.filter(l => l.kind === 'place' && l.where === 'start').map(l => ({
        id: String(l.n),
        pos: l.n
      })),
      r = land(edRoute(e), shownIds, (x, k) => k);
    if (!r) return;
    edMapRemember(e);
    e.route = r.out;
    e.itAt = `start:${r.at}`;
    edItinRepaint(s);
    return RO.focusAfter(s.el, {
      list: m.list,
      id: String(r.at),
      dir
    });
  }
  const suite = /^suite:(.+)$/.exec(m.list || '');
  if (suite) {
    const row = edDrawerRowOf(e, suite[1]);
    if (!row || e.veil) return;
    const shownIds = lines.filter(l => l.kind === 'place' && l.where === 'drawer' && l.drawer === suite[1]).map(l => ({
        id: String(l.n),
        pos: l.n
      })),
      r = land(row.route, shownIds, (x, k) => k);
    if (!r) return;
    edMapRemember(e);
    row.route = r.out;
    e.itAt = `drawer:${row.id}:${r.at}`;
    edItinRepaint(s);
    return RO.focusAfter(s.el, {
      list: m.list,
      id: String(r.at),
      dir
    });
  }
  if (m.list === 'tiroirs' && !e.veil) {
    edDrawerRowOf(e, e.sel); // les lignes de la séance naissent à la première retouche
    const shownIds = reader.map(d => ({
        id: d.id,
        pos: d.id
      })),
      r = land(edDrawers(e), shownIds, x => x.id);
    if (!r) return;
    edMapRemember(e);
    e.drawers = r.out;
    edItinRepaint(s);
    return RO.focusAfter(s.el, {
      list: m.list,
      id: m.id,
      dir
    });
  }
}

function edReorderDo(s, m) {
  const e = s.ed;
  if (!e || state() !== s || e.trial?.on || !['up', 'down'].includes(m.dir)) return;
  const doc = edDoc(e),
    {
      lines,
      reader
    } = edItinLines(s, doc);
  // l'ordre d'un jeu d'éléments montrés dans un tableau complet : les deux éléments échangent leurs places, ce qui est caché entre eux reste où il est
  const swap = (items, shownIds, idOf) => {
    const r = RO.moveId(shownIds, m.id, m.dir, x => x.id);
    if (!r) return null;
    const a = items.findIndex((x, k) => idOf(x, k) === shownIds[r.from].pos),
      b = items.findIndex((x, k) => idOf(x, k) === shownIds[r.to].pos);
    if (a < 0 || b < 0) return null;
    const out = [...items];
    [out[a], out[b]] = [out[b], out[a]];
    return {
      out,
      from: r.from,
      to: r.to
    };
  };
  if (m.list === 'route') {
    const route = edRoute(e),
      shownIds = lines.filter(l => l.kind === 'place' && l.where === 'start').map(l => ({
        id: String(l.n),
        pos: l.n
      })),
      r = swap(route, shownIds, (x, k) => k);
    if (!r) return;
    edMapRemember(e);
    e.route = r.out;
    e.itAt = `start:${shownIds[r.to].pos}`;
    edItinRepaint(s);
    return RO.focusAfter(s.el, {
      list: m.list,
      id: String(shownIds[r.to].pos),
      dir: m.dir
    });
  }
  const suite = /^suite:(.+)$/.exec(m.list);
  if (suite) {
    const row = edDrawerRowOf(e, suite[1]);
    if (!row || e.veil) return;
    const shownIds = lines.filter(l => l.kind === 'place' && l.where === 'drawer' && l.drawer === suite[1]).map(l => ({
        id: String(l.n),
        pos: l.n
      })),
      r = swap(row.route, shownIds, (x, k) => k);
    if (!r) return;
    edMapRemember(e);
    row.route = r.out;
    e.itAt = `drawer:${row.id}:${shownIds[r.to].pos}`;
    edItinRepaint(s);
    return RO.focusAfter(s.el, {
      list: m.list,
      id: String(shownIds[r.to].pos),
      dir: m.dir
    });
  }
  if (m.list === 'tiroirs' && !e.veil) {
    edDrawerRowOf(e, e.sel); // les lignes de la séance naissent à la première retouche
    const rowsAll = edDrawers(e),
      shownIds = reader.map(d => ({
        id: d.id,
        pos: d.id
      })),
      r = swap(rowsAll, shownIds, x => x.id);
    if (!r) return;
    edMapRemember(e);
    e.drawers = r.out;
    edItinRepaint(s);
    return RO.focusAfter(s.el, {
      list: m.list,
      id: m.id,
      dir: m.dir
    });
  }
}

/** L'itinéraire (SOG-0482, lot 1 ; la maquette : modules/missions/maquette/atelier_itineraire.html) : UNE liste ordonnée — le départ, les lieux de la
 *  route du départ, chaque tiroir avec en retrait le lieu que sa clé cite et sa suite de route, l'arrivée, puis « Hors itinéraire » (les lieux que
 *  rien ne cite) — qui REMPLACE les Lieux, le déroulé et la route du départ en pastilles. Choisir une ligne ouvre sa fiche SOUS elle (un lieu : edPlaceFormHtml ;
 *  un tiroir : edDrawerHtml), une seule à la fois. L'ordre vient de ED.itinRows (pure) ; le voile (SOG-0459) : une ligne cachée n'a pas de ligne, aucun
 *  tiroir. En bas, jusqu'au lot 3, les boutons d'ajout d'aujourd'hui. Les lignes sont des boutons : rien n'y est remplacé pendant la frappe (edRefresh). */
/** Les lignes de l'itinéraire et ce qui les fait : { rows, shown, reader, drows, lines } (ED.itinRows ; le voile : aucun tiroir). */
function edItinLines(s, doc) {
  const e = s.ed,
    rows = e.places || ED.placesOf(doc),
    shown = edShown(e, rows),
    reader = e.veil ? [] : edMission(doc)?.drawers || [],
    drows = e.veil ? [] : edDrawers(e),
    lines = ED.itinRows(rows, edRoute(e), reader.map(d => ({
      ...(drows.find(r => r.id === d.id) || {}),
      id: d.id
    })), {
      shown: i => !!shown[i],
      now: id => ED.refNow(id, e.base, e.places)
    });
  return {
    rows,
    shown,
    reader,
    drows,
    lines
  };
}

function edItinHtml(s, doc, run = null) {
  const e = s.ed,
    {
      rows,
      shown,
      reader,
      drows,
      lines
    } = edItinLines(s, doc),
    said = edPlaceTexts(s, rows, doc),
    badge = {
      dep: TX.plDep,
      arr: TX.plArr,
      target: TX.plTarget,
      zone: TX.plZone,
      pt: TX.plPt,
      rdv: TX.plRdv,
      object: EDTX.plObject
    },
    route = edRoute(e),
    from = ED.routeShown(doc).from,
    ok = edStepOk(e, doc, 'places') && !lines.some(l => l.kind === 'place' && l.where !== 'out' && said.needs(rows[l
      .i])), // lot 4 : « ! » dès qu'une ligne est à remplir ou à placer
    todo = new Set(edDrawersTodo(doc).map(t => t.name)),
    sel = e.sel || 'start',
    id = e.cadre.id.trim().toUpperCase(),
    placeOn = e.placeEdit >= 0 && rows[e.placeEdit] && shown[e.placeEdit] ? e.placeEdit : -1;
  // la ligne dont la fiche est ouverte : celle que l'auteur a touchée (e.itAt), sinon la première du lieu (choisi sur la carte)
  let openAt = placeOn < 0 ? -1 : lines.findIndex(l => l.kind === 'place' && l.i === placeOn && l.at === e.itAt);
  if (openAt < 0 && placeOn >= 0) openAt = lines.findIndex(l => l.kind === 'place' && l.i === placeOn);
  const mapOn = placeOn < 0 ? edMapSel(e) : -1,
    mapAt = mapOn < 0 ? -1 : lines.findIndex(l => l.kind === 'place' && l.i === mapOn),
    firstOf = new Set(),
    html = [];
  let strip = false, // une bande (flèches, « ＋ ») est dessinée : le « ＋ » au-dessus de l'Arrivée n'y est pas
    outDone = false,
    headDone = false,
    drawDone = false;
  lines.forEach((l, k) => {
    // lot 3 : la limite « connu au départ / caché jusqu'au tiroir » — deux intitulés
    if (!headDone) {
      html.push(`<h4 class="ms-itin-lim" data-itinlim="start">${esc(s.tt(EDTX.itHeadStart))}</h4>`);
      // SOG-0684 : d'où vient l'ordre, quand la séance n'a pas sa route : le profil (gris) ou une déduction (orange, « Garder cet ordre » la pose)
      if (!e.route && from === 'profile') html.push(`<p class="f-muted" data-itinfrom="profile">${esc(s.tt(EDTX.itFromProfile))}</p>`);
      if (!e.route && from === 'deduced') html.push(`<p data-itinfrom="deduced">${esc(s.tt(EDTX.itFromDeduced))} <button type="button" class="f-linkbtn" data-do="edkeeporder">${esc(s.tt(EDTX.itKeepOrder))}</button></p>`);
      headDone = true;
    }
    if (l.kind === 'drawer' && !drawDone) {
      html.push(`<h4 class="ms-itin-lim" data-itinlim="drawers">${esc(s.tt(EDTX.itHeadDrawers))}</h4>`);
      drawDone = true;
    }
    if (l.where === 'out' && !outDone) {
      html.push(`<h4 class="ms-itin-out" data-itinout>${esc(s.tt(EDTX.atOut))}</h4>`);
      outDone = true;
    }
    if (l.kind === 'drawer') {
      const d = reader.find(x => x.id === l.drawer);
      if (!d) return;
      const drag = edHandleHtml(s, run, l, reader);
      html.push(`<button type="button" class="f-item ms-atpart ms-itin-pick" data-do="edsel" data-sel="${esc(d.id)}" data-part="${d.rank}" data-kind="drawer"${drag ? ' data-reorder-row' : ''}${sel === d.id ? ' aria-current="true"' : ''}><span class="ms-atparthead">${drag}<span class="ms-plbadge ms-badge-key">${esc(s.tt(EDTX.itBadgeDrawer))}</span><span class="ms-stepmark" data-kind="${todo.has(String(d.rank)) ? 'warn' : 'ok'}" data-dmark="${d.rank}" aria-hidden="true">${todo.has(String(d.rank)) ? '!' : ''}</span><b data-dtitle="${d.rank}">${esc(s.tt(EDTX.atDrawer, { n: d.rank }))}${d.title ? ` · ${esc(d.title)}` : ''}</b></span><span class="ms-trstate" data-trstate="${d.rank}" data-open="${run?.ok && run.drawers.find(x => x.id === d.id)?.open ? '1' : ''}">${run?.ok ? esc(trState(s, run.drawers.find(x => x.id === d.id) || {})) : ''}</span><span class="f-muted" data-dkey="${d.rank}">${esc(edKeyLine(s, d, drows))}</span></button>`);
      if (sel === d.id && !run) {
        strip = true;
        html.push(edItinDrawerMoveHtml(s, d, reader, edPlusHtml(s, `drawer:${d.id}`, rows, lines, reader, said.title)), edDrawerHtml(s, doc));
      }
      return;
    }
    // lot 4 : sans bande, un « ＋ » AU-DESSUS de l'Arrivée (rien ne vient après elle) ; son menu s'ouvre dessous
    if (l.where === 'arr' && !strip && !run) {
      const pl = edPlusHtml(s, 'arr', rows, lines, reader, said.title, true);
      html.push(pl.btn, pl.menu);
    }
    const r = rows[l.i],
      first = !firstOf.has(l.i),
      od = l.where === 'out' ? said.outDetail(r, l.i) : null,
      needs = !od && said.needs(r);
    firstOf.add(l.i);
    const drag = edHandleHtml(s, run, l, reader);
    html.push(`<div class="ms-plrow${l.in ? ' ms-itin-in' : ''}" data-place="${l.i}" data-kind="${esc(r.kind)}" data-at="${esc(l.at)}"${drag ? ' data-reorder-row' : ''}${od?.bad ? ' data-outbad' : ''}${needs ? ' data-needs' : ''}>${drag}<button type="button" class="ms-plpick" data-do="edplace" data-i="${l.i}" data-at="${esc(l.at)}"${first ? ' data-first="1"' : ''}${k === openAt || k === mapAt ? ' aria-current="true"' : ''}><span class="ms-plbadge">${esc(s.tt(badge[r.kind]))}</span><span class="ms-plbody"><b>${esc(said.title(r))}</b><span class="f-muted">${esc(od ? od.text : l.where === 'drawer' ? edSuiteText(s, doc, l.at) : said.detail(r, l.i))}</span></span></button></div>`);
    if (k === openAt && !run) {
      const st = edItinMoveHtml(s, l, lines, reader, edPlusHtml(s, l.at, rows, lines, reader, said.title));
      if (st) strip = true;
      html.push(st, edPlaceFormHtml(s, r, l.i, said));
    }
  });
  return `<section class="f-card ms-atitin" data-atitin data-atflow data-atplaces data-grp="places">${e.veil ? `<div class="ms-itin-veil"><button type="button" data-do="edunveil" data-unveil>${esc(s.tt(EDTX.veilBtn))}</button></div>` : ''}
    <div class="f-list ms-itin-list" data-edplaces data-pllist>${html.join('')}</div>
</section>`;
}

/** Redessine l'itinéraire SEUL (un déplacement ou un retrait de route : la carte, le profil et les marques suivent par edRefresh) et rend le focus au
 *  bouton `focusSel` quand il existe encore et n'est pas désactivé — on presse « Plus tard → » plusieurs fois de suite sans le chercher (SOG-0449). */
function edItinRepaint(s, focusSel = '') {
  const sec = s.el?.querySelector?.('[data-atitin]');
  if (!sec || !s.ed) return;
  const doc = edDoc(s.ed);
  sec.outerHTML = edItinHtml(s, doc, edTrialRun(s, doc));
  const f = focusSel ? s.el.querySelector(`[data-atitin] ${focusSel}`) : null;
  if (f && !f.disabled) f.focus({
    preventScroll: true
  });
  edRefresh(s);
}

/** La fiche de la mission (SOG-0482 : « Mission », toujours là, jamais remplacée par la fiche d'un tiroir) : les étapes de l'éditeur en groupes repliables, un seul déplié à la fois ; chaque
 *  groupe dit son contenu en une ligne et porte sa marque (✓ ou !). */
function edSheetHtml(s, doc) {
  const names = edNames();
  return `<section class="f-card ms-atsheet" data-atsheet>${edModelHtml(s)}
    <div data-steps>${edSkelHtml(s)}${ED.STEPS.filter(k => k !== 'places').map(k => {
    const ok = edStepOk(s.ed, doc, k),
      open = s.ed.step === k;
    return `<div class="ms-atgrp" data-grp="${k}" data-open="${open ? '1' : ''}"><button type="button" class="ms-atsum" data-do="edstep" data-step="${k}" aria-expanded="${open}"${open ? ' aria-current="step"' : ''}><span class="ms-stepmark" data-kind="${ok ? 'ok' : 'warn'}" data-mark="${k}" aria-hidden="true">${ok ? '' : '!'}</span><b>${esc(s.tt(names[k]))}</b><span class="ms-atline f-muted" data-line="${k}">${esc(edLine(s, doc, k))}</span></button>${open ? `<div class="ms-atbody" data-edform>${edGroupBody(s, k)}</div>` : ''}</div>`;
  }).join('')}</div></section>`;
}

/** SOG-0664 : le squelette est offert à « Créer une mission » tant que la mission est VIDE (rien d'écrit : ni squelette, ni champ, ni
 *  modèle — le document est celui de l'ouverture) et que l'auteur ne l'a pas passé ; jamais à « Modifier », « Dupliquer », ni à un
 *  brouillon repris. Sans mémoire de séance : chaque « Créer une mission » le propose. */
const edSkelOn = (e, doc = edDoc(e)) => e?.mode === 'new' && !e.draftKey && !e.skelGone && !e.veil && ED.same(doc, e.start);
/** Les réglages du squelette de la séance (SK.settingsOf). */
const edSkelV = e => e.skel ||= SK.settingsOf({});
/** Les mots de l'atelier pour skeleton.js (EDTX.sk…) et ceux du déroulé (editor_flow_texts.js), dans la langue de l'écran. */
const edSkT = s => (k, v) => s.tt(EDTX[k], v);

/** SOG-0664 : les lignes de la séance avec le squelette des réglages posé (SK.pose) — l'atelier les prend à « Poser », l'aperçu les lit. */
function edSkelPosed(s, e) {
  return SK.pose({
    cadre: e.cadre,
    places: e.places || ED.withEnds(ED.placesOf(edDoc(e))),
    doc: edDoc(e)
  }, edSkelV(e), edSkT(s));
}

/** « Ce qui sera posé » : une ligne par chose posée (SK.says : écrites par les écrivains du déroulé, telles que le déroulé les montrera). */
function edSkelSays(s, e) {
  const p = edSkelPosed(s, e),
    doc = edDoc({
      ...e,
      ...p
    }),
    lines = SK.says(doc, edSkT(s), FV.flowT(s));
  return `<p>${esc(s.tt(EDTX.skSays))}</p><ul data-skellines>${lines.map(l => `<li>${esc(l)}</li>`).join('')}</ul>`;
}

/** SOG-0664 : le groupe « Squelette », premier des étapes d'une mission neuve et vide (edSkelOn) : la durée estimée, les équipes, le
 *  rendez-vous, le ravitaillement en vol, « Ce qui sera posé », « Poser le squelette » et « Passer ». */
function edSkelHtml(s) {
  const e = s.ed;
  if (!edSkelOn(e)) {
    if (e.step === 'skel') e.step = 'cadre'; // la mission n'est plus vide (un modèle posé) : le groupe part, le Cadre s'ouvre
    return '';
  }
  const v = edSkelV(e),
    open = e.step === 'skel',
    radio = (f, on) => `<span class="ms-skelradios" role="radiogroup">${[[0, EDTX.skNone], [1, EDTX.skWith]].map(([x, l]) => `<label><input type="radio" name="edsk-${f}" data-k="edsk" data-f="${f}" value="${x}"${!!x === on ? ' checked' : ''}><span>${esc(s.tt(l))}</span></label>`).join('')}</span>`,
    body = `<div class="ms-atbody ms-skel" data-skel>
    <p class="f-muted">${esc(s.tt(EDTX.skIntro))}</p>
    <label class="f-field"><span>${esc(s.tt(EDTX.skDuration))}</span>${edDurSelect(s, 'edsk', v.dur ? String(v.dur) : '', ' data-f="dur"')}</label>
    <label class="f-field"><span>${esc(s.tt(EDTX.skTeams))}</span><select data-k="edsk" data-f="teams">${Array.from({ length: SK.TEAMS[1] }, (_, i) => i + 1).map(n => `<option value="${n}"${n === v.teams ? ' selected' : ''}>${n}</option>`).join('')}</select></label>
    <div class="f-field" role="group" aria-label="${esc(s.tt(EDTX.skRdvLabel))}"><span>${esc(s.tt(EDTX.skRdvLabel))}</span>${radio('rdv', v.rdv)}</div>
    <div class="f-field" role="group" aria-label="${esc(s.tt(EDTX.skAarLabel))}"><span>${esc(s.tt(EDTX.skAarLabel))}</span>${radio('aar', v.aar)}</div>
    <div class="ms-skelsays" data-skelsays aria-live="polite">${edSkelSays(s, e)}</div>
    <div class="ms-skelbtns"><button type="button" class="primary" data-do="edskelpose">${esc(s.tt(EDTX.skPose))}</button><button type="button" data-do="edskelpass">${esc(s.tt(EDTX.skPass))}</button></div></div>`;
  return `<div class="ms-atgrp" data-grp="skel" data-open="${open ? '1' : ''}"><button type="button" class="ms-atsum" data-do="edstep" data-step="skel" aria-expanded="${open}"${open ? ' aria-current="step"' : ''}><span class="ms-stepmark" data-kind="ok" aria-hidden="true"></span><b>${esc(s.tt(EDTX.skStep))}</b><span class="ms-atline f-muted">${esc(s.tt(EDTX.skLine))}</span></button>${open ? body : ''}</div>`;
}

/** SOG-0664 : « Poser le squelette » — les lignes de la séance prennent le squelette (rien n'est écrit dans un fichier : « Enregistrer » reste le
 *  seul geste d'écriture) ; le déroulé s'ouvre ; la note « Squelette posé. » porte « Annuler », qui défait TOUT le squelette (edSkelUndo). */
function edSkelPose(s) {
  const e = s.ed;
  if (!edSkelOn(e)) return draw(s);
  const prev = structuredClone({
      cadre: e.cadre,
      teams: e.teams ?? null,
      places: e.places ?? null,
      route: e.route ?? null,
      flow: e.flow ?? null,
      flowSel: e.flowSel ?? -1
    }),
    p = edSkelPosed(s, e);
  Object.assign(e, {
    cadre: p.cadre,
    teams: p.teams,
    places: p.places,
    flow: p.flow,
    flowSel: -1,
    step: 'timeline',
    tab: 'mission'
  });
  if (p.route) e.route = p.route;
  edUndoClear(e);
  const posed = edDoc(e);
  SKEL_NOTE = null;
  draw(s);
  SKEL_NOTE = {
    s,
    e,
    posed
  };
  s.ctx.notify?.(s.tt(EDTX.skPosed), 'ok', {
    key: 'missions-skeleton',
    ms: 10000,
    action: {
      label: s.tt(EDTX.dwUndo),
      run: () => edSkelUndo(s, e, prev, posed)
    }
  });
  return s.el.querySelector('[data-steps] [aria-current]')?.scrollIntoView?.({
    block: 'nearest'
  });
}

/** « Annuler » de la note « Squelette posé. » : la mission redevient vide et le groupe revient, ouvert. Rien si l'atelier a changé (une
 *  autre mission, l'atelier fermé) ou si la mission n'est plus celle que le squelette a posée (une retouche depuis est à l'auteur). */
function edSkelUndo(s, e, prev, posed) {
  SKEL_NOTE = null;
  if (state() !== s || s.ed !== e || !ED.same(edDoc(e), posed)) return;
  Object.assign(e, structuredClone(prev), {
    step: 'skel',
    skelGone: false
  });
  for (const k of ['teams', 'places', 'flow'])
    if (e[k] === null) delete e[k];
  e.route = prev.route;
  edUndoClear(e);
  draw(s);
}

/** SOG-0664 : la note « Squelette posé. » en vie — { s, e, posed } ; null sans note. */
let SKEL_NOTE = null;

/** SOG-0664 (l'ergonome, 05/12) : « Annuler » ne refuse jamais en silence — la note part dès que la mission n'est plus celle que le squelette a
 *  posée (la première retouche), ou que l'atelier a changé ou s'est fermé. Appelé à chaque rafraîchissement et après chaque dessin. */
function edSkelNoteCheck(s) {
  const n = SKEL_NOTE;
  if (!n || (s && state() === n.s && n.s.ed === n.e && ED.same(edDoc(n.e), n.posed))) return;
  SKEL_NOTE = null;
  n.s.ctx.dismissNote?.('missions-skeleton');
}

/** SOG-0508 : la fenêtre des briques en vie — { s, el, sig, pool, fresh, off } ; une à la fois, posée dans document.body (kwSync). */
let KW = null;

/** Les thèmes de la fenêtre des briques (ceux de la maquette de l'utilisateur, SOG-0508) : leur clé (EDTX.dwDom_<clé>) et leurs
 *  familles dans l'ordre ; une famille du catalogue qui n'y est pas va dans « Autres familles ». */
const KW_DOMAINS = Object.freeze([
  ['help', ['HEMS', 'SAR', 'HADR']],
  ['sea', ['MARITIME', 'LE']],
  ['fire', ['FIRE']],
  ['lift', ['AIRLIFT', 'AIRBORNE', 'SPECIAL']],
  ['ops', ['COMBAT', 'ISR', 'COMMAND', 'AAR', 'SOF']],
  ['measure', ['FI', 'SURVEY']]
]);

/** Le symbole d'une sorte de clé (ceux de la maquette ; l'heure, qu'elle ne dessine pas : ◷) ; « + » pour une autre. */
const KW_SYM = Object.freeze({
  hand: '✓',
  time: '◷',
  zone: '◯',
  object: '◇',
  arrival: '⚑',
  landing: '⚑',
  hover: '⊙',
  overflight: '⌖',
  sequence: '⇅',
  event: '↗',
  refill: '⤓' // SOG-0521 : se poser à la station de retardant
});

/** Un pli de la fenêtre : celui de la suite (frame/lib/fold.js, importé ici et listé dans meta.files de module.js). */
function kwFold(o) {
  return FD.fold(o);
}

/** Ce que la fenêtre propose (SOG-0508) : les briques du catalogue dont le vol juge la clé (SOG-0500 (c)), les familles nommées dans la
 *  langue, la famille de la mission, et `cur` : la clé en cours du tiroir (« Changer la clé »), '' sous « ＋ Tiroir ». */
function kwOffer(s) {
  const e = s.ed,
    lang = s.ctx.lang?.() || 'fr';
  return {
    e,
    lang,
    bricks: (e.cat?.bricks || []).filter(b => DR.judgedKind(b.key)),
    // le nom d'une famille, celui de la table des thèmes (« Récupération de personnel ») ; une famille qu'elle ne connaît pas : celui du registre
    labels: new Map([...edFamilies(s, lang).map(f => [f.code, f.label]), ...MT.themes(lang).map(t => [t.id, t.name || t.short])]),
    cur: e.kinds === 'drawer' ? edDrawerRow(e)?.key || '' : '',
    fam: String(e.cadre?.family || '')
  };
}

/** La liste de la fenêtre pour le texte cherché (s.ed.kq) : « Actions transverses » d'abord (les briques de toute mission), puis un pli par
 *  thème › un pli par famille › ses briques (un bouton chacune : son symbole, son titre, sa clé en une ligne, son brief au survol), puis
 *  « Une clé seule » (ce que DR.offered propose : une clé sans texte ; la clé en cours d'un tiroir marquée). Sans texte cherché, ouverts :
 *  le thème et la famille de la mission (et « Une clé seule » pour changer une clé), sauf ce que l'auteur a ouvert ou fermé (s.ed.kfold) ;
 *  avec un texte, ce qui y répond (accents et capitales ignorés), tout ouvert ; rien : « Aucune brique correspondante. » */
function kwPoolHtml(s, o) {
  const {
    e,
    lang,
    bricks,
    labels,
    cur,
    fam
  } = o,
  q = foldLower(e.kq || ''),
    keyName = k => s.tt(EDTX[`dwKey_${k}`] || EDTX.dwKey_hand),
    famName = f => labels.get(f) || f,
    hit = text => !q || foldLower(text).includes(q),
    kept = e.kfold || {},
    open = (k, dflt) => q ? true : k in kept ? !!kept[k] : dflt,
    sym = k => `<span class="ms-kwsym" data-kwsym aria-hidden="true">${KW_SYM[k] || '+'}︎</span>`, // U+FE0E : le symbole en texte, jamais en emoji (⚑, ↗)
    brick = b => `<button type="button" class="ms-kwitem" data-do="edbrick" data-brick="${esc(b.id)}" title="${esc(CAT.textIn(b.message, lang))}">${sym(b.key)}<span class="ms-kwtext"><b>${esc(CAT.textIn(b.title, lang))}</b><span class="f-muted">${esc(keyName(b.key))}</span></span></button>`,
    found = bricks.filter(b => hit([CAT.textIn(b.title, lang), CAT.textIn(b.message, lang), famName(b.family), b.family, keyName(b.key)]
      .join(
        ' '))),
    common = found.filter(b => b.family === 'common'),
    fams = [...new Set(found.filter(b => b.family !== 'common').map(b => b.family))],
    known = new Set(KW_DOMAINS.flatMap(d => d[1])),
    types = DR.offered(cur).filter(x => hit(keyName(x.key))),
    out = [];
  if (common.length) out.push(kwFold({
    cls: 'ms-kwgrp',
    key: 'common',
    open: open('common', false),
    title: s.tt(EDTX.dwWinCommon),
    body: common.map(brick).join('')
  }));
  for (const [d, list] of [...KW_DOMAINS, ['other', fams.filter(f => !known.has(f))]]) {
    const here = list.filter(f => fams.includes(f));
    if (here.length) out.push(kwFold({
      cls: 'ms-kwgrp',
      key: `dom:${d}`,
      open: open(`dom:${d}`, here.includes(fam)),
      title: s.tt(EDTX[`dwDom_${d}`]),
      body: here.map(f => kwFold({
        cls: 'ms-kwfam',
        attrs: {
          'data-brickfam': f
        },
        key: `fam:${f}`,
        open: open(`fam:${f}`, f === fam),
        head: `<b>${esc(famName(f))}</b> <small class="f-muted">${esc(f)}</small>`,
        body: found.filter(b => b.family === f).map(brick).join('')
      })).join('')
    }));
  }
  if (types.length) out.push(kwFold({
    cls: 'ms-kwgrp',
    key: 'keys',
    open: open('keys', e.kinds === 'drawer'),
    title: s.tt(EDTX.dwWinKeys),
    body: types.map(x => `<button type="button" class="ms-kwitem" data-do="edkind" data-key="${x.key}" aria-pressed="${x.key === cur}">${sym(x.key)}<span class="ms-kwtext"><b>${esc(keyName(x.key))}</b>${x.judged ? '' : `<span class="f-muted">${esc(s.tt(EDTX.dwNotJudged))}</span>`}</span></button>`).join('')
  }));
  return out.join('') || `<p class="f-muted" data-kwnone>${esc(s.tt(EDTX.dwWinNone))}</p>`;
}

/** Le contenu de la fenêtre des briques (la maquette : « Choisir une brique de tiroir ») : son titre et « Fermer », le champ « Rechercher une
 *  brique… », la liste (kwPoolHtml) — plus de ligne de comptes (conforts 1-3 : elle ne servait pas le choix). */
function kwHtml(s, o) {
  return `<div role="dialog" aria-modal="true" aria-labelledby="ms-kw-title"><div class="ms-kwhead"><h3 id="ms-kw-title">${esc(s.tt(EDTX.dwWinTitle))}</h3><button type="button" data-do="edkindoff">${esc(s.tt(EDTX.dwWinClose))}</button></div>
    <input type="search" data-kwq value="${esc(o.e.kq || '')}" placeholder="${esc(s.tt(EDTX.dwWinSearch))}" aria-label="${esc(s.tt(EDTX.dwWinSearchLabel))}" maxlength="60" autocomplete="off" spellcheck="false">
    <div class="ms-kwpool" data-kwpool>${KW.pool = kwPoolHtml(s, o)}</div></div>`;
}

/** La fenêtre suit l'état de l'atelier, après chaque dessin (edAfter) : ouverte tant que s.ed.kinds vaut 'new' (« ＋ Tiroir ») ou
 *  'drawer' (« Changer la clé »), jamais dans l'atelier voilé ; son contenu n'est réécrit que si ce qu'elle montre change (la sorte, la
 *  clé en cours, le catalogue, la langue, la famille : la recherche garde sa frappe) ; à l'ouverture, la recherche prend le focus. */
function kwSync(s) {
  const e = s?.ed,
    on = !!e && !e.veil && ['new', 'drawer'].includes(e.kinds);
  if (!on || KW && KW.s !== s) kwStop();
  if (!on) return;
  const o = kwOffer(s),
    sig = [e.kinds, o.cur, o.bricks.length, o.lang, o.fam].join('|');
  if (!KW) KW = kwStart(s);
  if (KW.sig === sig) return;
  const had = KW.fresh || KW.el.contains(document.activeElement) && document.activeElement.matches('input[data-kwq]');
  KW.sig = sig;
  KW.el.dataset.kinds = e.kinds;
  KW.el.innerHTML = kwHtml(s, o);
  KW.fresh = false;
  if (had) KW.el.querySelector('input[data-kwq]')?.focus();
}

/** Pose la fenêtre dans la page, avec ses écoutes : un bouton « ed… » touché va à edClick (comme ceux de l'atelier), la frappe de la
 *  recherche refait la liste seule (si elle change), Échap ferme sans rien créer (avant l'Échap du cadre : la touche est prise), un pli
 *  ouvert ou fermé est retenu pour la séance (wireFolds). */
function kwStart(s) {
  const el = document.createElement('div');
  el.className = 'f-modal ms-brickdlg';
  const click = ev => {
      const b = ev.target.closest?.('button[data-do]');
      if (b && el.contains(b) && state() === s && s.ed) edClick(s, b);
    },
    input = ev => {
      if (!ev.target.matches?.('input[data-kwq]') || !s.ed || !KW) return;
      const q = String(ev.target.value ?? '').slice(0, 60);
      if (q === (s.ed.kq || '')) return;
      s.ed.kq = q;
      s.ed.kfold = {}; // un autre texte : ses plis s'ouvrent d'eux-mêmes (comme la maquette)
      const html = kwPoolHtml(s, kwOffer(s)),
        pool = el.querySelector('[data-kwpool]');
      if (pool && html !== KW.pool) {
        KW.pool = html;
        pool.innerHTML = html;
      }
    },
    key = ev => {
      if (ev.key !== 'Escape' || ev.defaultPrevented || !s.ed) return;
      ev.preventDefault();
      kwClose(s);
    },
    offFold = FD.wireFolds(el, (k, open) => {
      if (s.ed) s.ed.kfold = {
        ...(s.ed.kfold || {}),
        [k]: open
      };
    }, {
      get: k => s.ed?.kfold?.[k]
    });
  el.addEventListener('click', click);
  el.addEventListener('input', input);
  document.addEventListener('keydown', key);
  document.body.append(el);
  return {
    s,
    el,
    sig: '',
    pool: '',
    fresh: true,
    off: () => {
      el.removeEventListener('click', click);
      el.removeEventListener('input', input);
      document.removeEventListener('keydown', key);
      offFold();
      el.remove();
    }
  };
}

/** Retire la fenêtre et ses écoutes (fermée, hors de l'atelier, au démontage). */
function kwStop() {
  const k = KW;
  KW = null;
  k?.off();
}

/** Ouvre la fenêtre : 'new' (« ＋ Tiroir ») ou 'drawer' (« Changer la clé » du tiroir choisi) ; la recherche repart vide ; le catalogue
 *  est relu s'il ne l'est pas encore (la fenêtre se redessine à son arrivée). */
function kwOpen(s, where) {
  const e = s.ed;
  e.kinds = where;
  e.kq = '';
  if (!e.cat) edCatalog(s);
  draw(s);
}

/** « Fermer », Échap : la fenêtre se ferme sans rien créer ni changer ; le focus revient à ce qui l'a ouverte. */
function kwClose(s) {
  const was = s.ed?.kinds;
  if (!was) return;
  s.ed.kinds = '';
  s.ed.kwAt = -1;
  draw(s);
  s.el?.querySelector(was === 'drawer' ? '[data-drawer] [data-kindcur]' : '[data-atflow] [data-do=edplus]')?.focus();
}

/** Les lignes des Lieux que la « Vue du pilote » garde (SOG-0448) : au stade choisi, seulement ce que le lecteur rend au pilote
 *  (MS.pilotView : UNE règle, celle de la fiche, du Détail et de la Carte) — le départ et l'arrivée toujours, la cible si elle est
 *  montrée, un objet seulement quand le tiroir dont il est la clé est ouvert, les autres lieux par leur identifiant. Une ligne non
 *  gardée devient null : les rangs des autres ne bougent pas. En vue de l'auteur, ou pour une mission sans tiroir : toutes. La règle
 *  est dans editor.js (ED.pilotRows) : « À compléter » y lit aussi les lieux que rien ne cite (ED.uncited : le mot s'accorde à la sorte du lieu). */
function edPilotRows(e, doc, rows) {
  const n = edMapStage(e);
  return n < 0 ? rows : ED.pilotRows(doc, rows, n);
}

/** « Chercher un repère » se donne-t-il ? Avec la base aéronautique de la suite, hors d'un essai des clés et hors de la vue du pilote
 *  (la carte ne fait alors que montrer). */
const edSeekOn = (s, e) => !!s.ctx.aerodb && !e.trial?.on && edMapStage(e) < 0;

/** Les candidats d'une recherche de repère (s.ed.seekRows : cinq au plus), un bouton chacun ; rien sans candidat. */
function edSeekRowsHtml(s) {
  const rows = Array.isArray(s.ed.seekRows) ? s.ed.seekRows : [];
  return rows.length ? `<p class="f-muted">${esc(s.tt(EDTX.atSeekMany))}</p>${rows.map((r, i) => `<button type="button" data-do="edrefgo" data-i="${i}">${esc(r.label)}</button>`).join('')}` : '';
}

/** « Chercher un repère » par son nom, sous le cadre de la carte : un champ (un code ou un nom, quarante signes) et son bouton ; les
 *  candidats dessous quand il y en a plusieurs. Inactif tant que la carte n'est pas là (edMapShow le donne sur place). */
function edSeekHtml(s, live) {
  const e = s.ed;
  if (!edSeekOn(s, e)) {
    e.seekRows = null; // une liste de candidats ne survit pas à un essai ni à une vue du pilote
    return '';
  }
  return `<div class="ms-atseek" data-refseek><label class="f-field"><span class="f-muted">${esc(s.tt(EDTX.atSeek))}</span><input type="text" data-k="edrefseek" maxlength="40" autocomplete="off" autocapitalize="characters" spellcheck="false" enterkeyhint="search" placeholder="${esc(s.tt(EDTX.atSeekPh))}" value="${esc(e.refSeek || '')}"${live ? '' : ' disabled'}></label><button type="button" data-do="edrefseek"${live ? '' : ' disabled'}>${esc(s.tt(EDTX.atSeekGo))}</button><div class="ms-atseekout" data-refseekout>${edSeekRowsHtml(s)}</div></div>`;
}

/** Les candidats de la recherche, écrits sur place (le champ et son bouton ne sont pas redessinés). */
function edSeekShow(s) {
  const out = s.el.querySelector('[data-refseekout]');
  if (out) out.innerHTML = edSeekRowsHtml(s);
}

/** Le repère choisi d'une recherche : la vue se centre sur lui, au zoom des repères ; il est alors dit dans la ligne de l'outil et
 *  cerclé, comme un repère touché en Sélection — l'outil de pose en main est lâché ; « Ajouter comme point » se montre. RIEN N'EST
 *  CRÉÉ. */
function edSeekGo(s, e, r) {
  e.seekRows = null;
  edSeekShow(s);
  if (state() !== s || s.ed !== e || !edSeekOn(s, e) || !EM.centre(r.lat, r.lon)) return;
  e.tool = 'select';
  e.drawFor = '';
  edMapRefPick(s, e, r);
}

/** « Chercher » : le texte du champ (deux à quarante signes) est demandé à la base de la suite — les lieux qui portent ce code, les
 *  plus proches de la vue d'abord (coordsAll, pour un texte en forme de code), et ceux dont le nom y répond (find) ; EM.seekRows les
 *  borne (cinq candidats, jamais un lieu à marqueur local), puis LA BASE CONFIRME chacun dans un petit cadre autour de lui
 *  (EM.seekKeep : il doit être un repère que la carte dessinerait). Un seul : la vue y va ; plusieurs : ils se proposent sous le
 *  champ ; aucun : une notification. Une réponse en retard (une autre recherche, l'atelier quitté) est jetée. */
function edRefSeek(s) {
  const e = s.ed,
    a = s.ctx.aerodb,
    text = String(e.refSeek ?? '').replace(/\s+/g, ' ').trim().slice(0, 40);
  if (!edSeekOn(s, e) || !EM.stateOf(e)) return;
  if (text.length < 2) return s.ctx.notify?.(s.tt(EDTX.atSeekShort), 'warn');
  const tok = e.seekTok = (e.seekTok || 0) + 1,
    near = EM.centreOf(e),
    call = (f, ...args) => typeof a[f] === 'function' ? Promise.resolve().then(() => a[f](...args)).catch(() => []) : Promise.resolve([]),
    code = /^[A-Za-z0-9]{2,7}$/.test(text);
  Promise.all([code ? call('coordsAll', text, near ? {
    near: [near.lat, near.lon]
  } : {}) : [], call('find', text, 20)]).then(([exact, found]) => Promise.all(EM.seekRows(exact, found).map(r => call(EM.SEEK_LISTS[r
    .kind], {
    bbox: EM.seekBox(r)
  }).then(list => EM.seekKeep(r, {
    [EM.SEEK_LISTS[r.kind]]: list
  }))))).then(rows => {
    if (state() !== s || s.ed !== e || tok !== e.seekTok) return;
    const kept = rows.filter(Boolean);
    if (kept.length === 1) return edSeekGo(s, e, kept[0]);
    e.seekRows = kept.length ? kept : null;
    edSeekShow(s);
    if (!kept.length) s.ctx.notify?.(s.tt(EDTX.atSeekNone, {
      q: text
    }), 'warn');
  }).catch(() => {});
}

/** Le repli « Profil » sous la carte (SOG-0464) : le profil vertical de la Carte (modules/maps/lib/profile_embed.js) sous la route de la partie
 *  affichée. Au téléphone il est replié (le bouton le déplie) ; sur un module large il est ouvert, sans bouton. Le canvas est peint par edProfile. */
function edProfHtml(s) {
  const open = !!s.ed.profOpen;
  return `<section class="ms-atprof" data-atprof data-open="${open ? '1' : ''}"><button type="button" class="ms-atprofbtn" data-do="edprof" aria-expanded="${open}">${esc(s.tt(EDTX.atProf))}</button><div class="ms-atprofbody f-card" data-atprofbody><canvas class="ms-atprofcv" data-atprofcv role="img" aria-label="${esc(s.tt(EDTX.atProfAlt))}"></canvas><p class="f-muted ms-atprofsay" data-atprofsay></p></div></section>`;
}

/** Le chargeur de tuiles de relief du profil : celui de la Carte (tileLoader de maps/state.js), par ctx.net.fetch ; refusé, il lève (le profil le dit). Un seul par
 *  séance : le profil garde les tuiles lues par chargeur. */
function edTileLoad(s) {
  return s.ed.profLoad ||= async url => {
    const r = await s.ctx.net.fetch(url);
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.blob();
  };
}

/** Le profil vertical sous la route que la carte dessine (SOG-0464) : la liste est CELLE de la carte (la ligne `route` de e.mapFeats, pas recalculée), le niveau
 *  celui de croisière de la mission s'il est écrit. Appelé par edRefresh (le chemin de redessin, au plus une fois par image pendant un geste : edLive) et après chaque
 *  dessin de l'écran. Rien n'est refait si la route, le niveau et la largeur n'ont pas changé (la clé gardée sur le canvas) ; replié (largeur nulle) : rien.
 *  Un dessin plus récent a pris la place (stale) : rien. Sans relief : le dire ; sous deux lieux : l'état vide. */
function edProfile(s, doc = null) {
  const e = s.ed,
    cv = s.el.querySelector('[data-atprofcv]'),
    say = s.el.querySelector('[data-atprofsay]'),
    W = cv?.clientWidth || 0;
  if (!cv || !say || !W) return;
  const named = e.mapFeats?.points ||
  [], // le nom sous l'axe : l'identifiant du lieu (à défaut son nom) qui est à la même position (SOG-0464, retouche)
    pts = (e.mapFeats?.lines?.find(l => l.id === 'route')?.points || []).map(p => ({
      lat: p.lat,
      lon: p.lon,
      id: named.find(q => q.lat === p.lat && q.lon === p.lon && q.label && !['handle', 'vertex', 'mid'].includes(q.kind))?.label || ''
    })),
    lv = edMission(doc || edDoc(e))?.cruiseLevelFt,
    levelFt = Number.isFinite(lv) && lv > 0 ? Math.min(lv, 60000) : 0,
    key = JSON.stringify([pts, levelFt, W]),
    paint = (text, empty) => {
      put(say, text);
      if (empty || cv.dataset.empty) putData(cv, 'empty', empty ? '1' : ''); // absent = vide : l'attribut n'est pas créé pour rien
    };
  if (cv.__profKey === key) return;
  cv.__profKey = key;
  if (pts.length < 2) {
    cv.__profRun = (cv.__profRun || 0) + 1; // un dessin encore en route ne peint plus
    import('../maps/lib/profile_embed.js').then(m => m.clearLine(cv,
      null)); // et la ligne de la marge sur le relief (écrite par le bloc du profil) s'efface
    return paint(s.tt(EDTX.atProfEmpty), true);
  }
  import('../maps/lib/profile_embed.js').then(m => m.drawProfile(cv, pts, {
    load: edTileLoad(s),
    levelFt,
    t: (row, v) => s.tt(row,
      v
    ), // la ligne de la marge de la croisière sur le relief est écrite sous la coupe par le bloc du profil (SOG-0502), dans notre langue
    fmt: {
      nm: n => dec(s, n),
      ft: n => n.toLocaleString(s.ctx.lang?.() || 'fr')
    }
  })).then(r => {
    if (state() !== s || s.ed !== e || cv.__profKey !== key || r?.stale) return;
    if (!r) {
      cv.__profKey = ''; // les bibliothèques du profil ne sont pas venues : le prochain redessin réessaie
      return paint(s.tt(EDTX.atProfNoRelief), true);
    }
    paint(r.terrain ? s.tt(EDTX.atProfNm, {
      nm: dec(s, Math.round(r.nm * 10) / 10)
    }) : s.tt(EDTX.atProfNoRelief), false);
  }).catch(() => {
    if (cv.__profKey === key) paint(s.tt(EDTX.atProfNoRelief), true);
  });
}

/** Le sélecteur « Vue de la carte », sous le cadre : « Tout — la vue de l'auteur », puis la vue du pilote au départ et après chaque
 *  tiroir. Montré seulement quand la mission a des tiroirs, et hors d'un essai des clés (l'essai montre tout) ; inactif tant que la
 *  carte n'est pas là (elle arrive après le dessin : edMapShow le donne sur place). */
function edMapViewHtml(s, live) {
  const e = s.ed,
    n = edDrawers(e).length,
    stage = edMapStage(e),
    opt = (v, text) => `<option value="${v}"${stage === v ? ' selected' : ''}>${esc(text)}</option>`;
  if (!n || e.trial?.on || e.veil) return ''; // SOG-0459 : l'atelier voilé n'a qu'une vue, celle du départ
  return `<label class="f-field ms-atmapview" data-mapview><span class="f-muted">${esc(s.tt(EDTX.atView))}</span><select data-k="edmapview"${live ? '' : ' disabled'}>${opt(-1, s.tt(EDTX.atView_all))}${opt(0, s.tt(EDTX.atView_start))}${Array.from({ length: n }, (_, k) => opt(k + 1, s.tt(EDTX.atView_n, { n: k + 1 }))).join('')}</select></label>`;
}

/** Ce que la carte dessine de la séance (editor_map.js, pur) : les lignes des Lieux que l'écran montre, les sommets des contours lus
 *  dans le fichier d'origine, la route du départ (celle que suit l'essai), l'essai en cours. */
function edMapFeats(s, doc, run = null) {
  const e = s.ed,
    rows = e.places || ED.placesOf(doc);
  // SOG-0469 : les codes que le départ et l'arrivée pourraient porter (écrits ou saisis, quelle que soit la casse) sont demandés à la base ;
  // à sa réponse (adPosOf) le Cadre et la carte les lisent
  for (const t of [e.base?.origin?.name, e.base?.destination?.name, e.cadre?.dep, e.cadre?.arr])
    for (const k of ED.codeCands(t)) adPosOf(s, k);
  // SOG-0459 : le voile, puis la vue du pilote ; SOG-0506 : un lieu verrouillé par la base est marqué (la carte ne lui donne pas de poignée)
  const drawn = run ? rows : edPilotRows(e, doc, edShown(e, rows)).map(r => r && edSrcOf(s, r) ? {
    ...r,
    locked: true
  } : r);
  return EM.mapFeatures(drawn, {
    zones: e.base?.zones,
    // « XTST · Base Test » (placeText : le code d'abord) : la position de la base quand le fichier ne la dit pas
    adPos: name => adPosOf(s, ED.adCodeOf(name)), // le code d'un terrain quelle que soit la casse écrite (SOG-0469)
    // SOG-0506 : la route passe par le départ et l'arrivée là où la carte les montre — la position de la base quand le fichier n'en écrit pas
    path: TR.pathOf(edLocated(s, doc).m),
    run,
    sel: run ? -1 : edMapSel(e),
    // la suite de route du tiroir choisi, dessinée elle aussi (les identifiants d'aujourd'hui de ses lieux)
    onward: run ? [] : (edSelDrawer(e)?.row.route || []).map(id => ED.refNow(id, e.base, e.places))
  });
}

/** Le rang du lieu choisi sur la carte (s.ed.mapSel), -1 sinon. */
const edMapSel = e => Number.isInteger(e.mapSel) ? e.mapSel : -1;
/** L'outil de la carte : 'select' (la Sélection, à l'ouverture et après chaque pose), 'point', 'zone', 'object' ; 'view' pendant un
 *  essai des clés (la carte ne fait que montrer) ; 'put' pendant un essai, quand « Placer l'avion ici » est en main ; 'route' : Tracé,
 *  qui reste en main jusqu'à ce qu'on le quitte. */
const edMapTool = e => e.trial?.on ? (e.trial.putting ? 'put' : 'view') : edMapStage(e) >= 0 ? 'view' : ['point', 'route', 'zone', 'object']
  .includes(e.tool) ? e.tool : 'select';
/** Le stade de la « Vue du pilote » sur la carte (s.ed.mapView ; SOG-0448) : -1 — tout, la vue de l'auteur (le défaut) ; 0 — le
 *  pilote au départ ; n — le pilote une fois le tiroir n ouvert (les tiroirs 1 à n). Borné au nombre de tiroirs de la séance. */
const edMapStage = e => Number.isInteger(e.mapView) && e.mapView >= 0 ? Math.min(e.mapView, edDrawers(e).length) : -1;
/** Pendant un essai des clés (la carte montre, ou attend qu'on pose l'avion) : les outils d'édition ne se donnent pas. */
const edMapTrial = tool => tool === 'view' || tool === 'put';
/** Le tiroir choisi dans le déroulé (sa ligne et son rang), ou null quand c'est « Au départ ». */
const edSelDrawer = e => {
  const rows = (e.sel || 'start') === 'start' ? [] : edDrawers(e),
    at = rows.findIndex(r => r.id === e.sel);
  return at < 0 ? null : {
    row: rows[at],
    rank: at + 1
  };
};
/** Le nom d'un lieu comme la carte et sa ligne le disent : « PT2 · Point deux ». */
const edPlaceName = r => [r?.id, r?.name].filter(Boolean).join(' · ').slice(0, 60);

/** Le rang du sommet choisi du contour choisi (s.ed.mapVertex), -1 sinon. */
const edMapVertex = e => {
  const r = (e.places || [])[edMapSel(e)];
  return r?.kind === 'zone' && r.ring && Number.isInteger(e.mapVertex) && e.mapVertex >= 0 && e.mapVertex < r.poly ? e.mapVertex : -1;
};
/** Le repère de la base touché sur la carte (s.ed.mapRef : { id, kind, lat, lon }), en Sélection et sans lieu choisi ; null sinon. */
const edMapRef = e => edMapTool(e) === 'select' && edMapSel(e) < 0 && e.mapRef && ['aerodrome', 'navaid', 'fix', 'vrp'].includes(e.mapRef
    .kind) ? e
  .mapRef : null;
/** Le tiroir pour lequel on pose une zone ou un objet sur la carte (« Dessiner sur la carte », s.ed.drawFor : sa lettre) : sa ligne
 *  avec son rang, ou null. */
const edDrawFor = e => {
  const rows = e.drawFor ? edDrawers(e) : [],
    at = rows.findIndex(r => r.id === e.drawFor);
  return at < 0 ? null : {
    row: rows[at],
    rank: at + 1
  };
};

/** Une minute de l'essai comme l'écran la dit (un quart de minute au plus près, la virgule du français restant au cadre). */
const trMin = v => String(Math.round((+v || 0) * 100) / 100);

/** La ligne sous les outils : ce que fait l'outil en main, ou le lieu choisi et ce qu'un geste en fait — sans carte, que les lieux se
 *  placent par leurs champs. Un texte (posé par textContent, jamais redessiné avec un bouton). */
function edMapHint(s) {
  const e = s.ed,
    tool = edMapTool(e),
    r = (e.places || [])[edMapSel(e)];
  if (!EM.stateOf(e)) return s.tt(EDTX.atHint_none);
  if (tool === 'put') return s.tt(EDTX.atHint_put, {
    m: dec(s, trMin(e.trial.min)) // « H + 7,25 min » en français (SOG-0482, conforts 3)
  });
  if (tool === 'view' && !e.trial?.on) return s.tt(EDTX.atHint_pilot);
  if (['point', 'zone', 'object'].includes(tool) && e.placeFor >= 0 && (e.places || [])[e.placeFor]) return s.tt(EDTX.atHint_placeFor, {
    name: edPlaceName(e.places[e.placeFor])
  });
  if (['zone', 'object'].includes(tool) && edDrawFor(e)) return s.tt(EDTX.atHint_drawFor, {
    n: edDrawFor(e).rank
  });
  if (tool === 'route') return edSelDrawer(e) ? s.tt(EDTX.atHint_routeDrawer, {
    n: edSelDrawer(e).rank
  }) : s.tt(EDTX.atHint_route);
  if (tool === 'zone' && e.zoneShape === 'contour') return s.tt(EDTX.atHint_zoneContour);
  if (tool !== 'select') return s.tt(EDTX[`atHint_${tool}`]);
  if (!r && edMapRef(e)) return s.tt(EDTX[`atRef_${edMapRef(e).kind}`], {
    id: edMapRef(e).id
  });
  if (!r && e.mapFeats?.wide) return s.tt(EDTX.atHint_empty); // aucun lieu situé : l'état vide dit quoi faire (SOG-0469)
  if (!r)
    return ''; // conforts 1-3 : rien n'est choisi, la carte a des lieux — pas de phrase permanente (les consignes d'un geste en cours restent)
  if (r.kind === 'zone' && r.ring) return edMapVertex(e) >= 0 ? s.tt(EDTX.atHint_vertex, {
    k: edMapVertex(e) + 1,
    name: edPlaceName(r)
  }) : s.tt(EDTX.atHint_contour, {
    name: edPlaceName(r)
  });
  if (ED.MOVABLE.includes(r.kind) && edSrcOf(s, r)) return s.tt(EDTX.atHint_locked, { // SOG-0506 : verrouillé par la base
    name: edPlaceName(r)
  });
  return s.tt(!ED.MOVABLE.includes(r.kind) || (r.kind === 'zone' && r.poly) ? EDTX.atHint_fixed : r.kind === 'zone' && r.radius ? EDTX
    .atHint_round : EDTX.atHint_chosen, {
      name: edPlaceName(r)
    });
}

/** La carte de la mission (SOG-0444, lot P2, première brique) : un cadre de taille fixe — rien ne bouge quand la carte arrive — où la
 *  carte du socle (editor_map.js) prend la place du croquis dès qu'elle est là — hors ligne, sur un fond uni (une notification le
 *  dit, une fois par séance) ; sans carte (pas de WebGL, MapLibre jamais chargé), le croquis
 *  reste. « Recentrer » n'est montré qu'avec elle. Repliée derrière son bouton sur un module étroit, toujours montrée sur un module
 *  large. La carte elle-même est posée après le dessin (edAfter). */
/** Les icônes des boutons de la carte (SOG-0471), prises dans le jeu de la suite (frame/lib/icons.js) ; « Recentrer » : celle de la Carte
 *  (modules/maps/screen.js, 'target'). */
const ED_ICONS = Object.freeze({
  select: 'pointer',
  point: 'dot',
  route: 'route',
  zone_round: 'circle',
  zone_contour: 'polygon',
  object: 'person',
  undo: 'undo',
  redo: 'redo',
  fit: 'target',
  fast: 'map',
  relief: 'mountain'
});

/** Vrai quand le jeu de la suite a TOUTES les icônes des boutons de la carte : sinon ils gardent leur nom écrit (jamais une rangée mêlée). */
const edIcons = () => Object.values(ED_ICONS).every(n => IC.has(n));

/** Ce qu'un bouton de la carte montre : son icône (edIcons), sinon son nom écrit. */
const edIconOf = (icon, name) => edIcons() ? IC.svg(icon) : esc(name);

/** « ↶ » et « ↷ » (SOG-0542 : sur la ligne du fil, visibles sans la carte) sont éteints quand il n'y a rien à rendre ou à rejouer, ou pendant l'essai des clés. */
const edHistOff = (e, what) => !!e.trial?.on || !(what === 'undo' ? e.mapUndo : e.mapRedo)?.size();

/** Vrai quand la rangée de la phrase d'aide de la carte n'a rien à montrer : pas de phrase (edMapHint) et aucun de ses trois boutons
 *  (« Retirer ce sommet », « Ajouter comme point », « Placer l'avion ») n'est montré — les mêmes conditions que leurs `hidden`. */
const edHintRowOff = (s, e, tool, live) => !edMapHint(s) && !(edMapVertex(e) >= 0 && tool === 'select') && !edMapRef(e) && !(live && e.trial
  ?.on);

/** Un bouton de la carte (SOG-0471) : son icône ou son nom (edIconOf), son nom lu (aria-label) et en infobulle (title) ; `attrs` : ses
 *  attributs (data-do, aria-pressed, disabled…), `cls` : sa classe en plus. */
function edIconBtn(icon, name, attrs, cls = '') {
  return `<button type="button" class="ms-atico${cls ? ` ${cls}` : ''}"${edIcons() ? ' data-icon' : ''} ${attrs} aria-label="${esc(name)}" title="${esc(name)}">${edIconOf(icon, name)}</button>`;
}

/** L'outil « Zone » (SOG-0471) : { icon, text (ce qu'il montre sans icône), name (son nom lu et son infobulle : la forme en cours et
 *  « Changer en polygone » / « Changer en cercle », les mots de l'utilisateur) }. */
function edZoneTool(s) {
  const contour = s.ed.zoneShape === 'contour',
    text = s.tt(EDTX.atToolZoneIs, {
      shape: s.tt(contour ? EDTX.atZone_contour : EDTX.atZone_round)
    });
  return {
    icon: contour ? ED_ICONS.zone_contour : ED_ICONS.zone_round,
    text,
    name: `${text} — ${s.tt(contour ? EDTX.plToRound : EDTX.plToContour)}`
  };
}

/** Le bouton d'un outil de la carte (Sélection, Point, Tracé, Zone, Objet). */
function edToolBtn(s, t, tool, off) {
  const z = t === 'zone' ? edZoneTool(s) : null,
    attrs = `data-do="edtool" data-tool="${t}"${z ? ` data-shape="${s.ed.zoneShape === 'contour' ? 'contour' : 'round'}"` : ''} aria-pressed="${tool === t}"${off ? ' disabled' : ''}`;
  if (!z) return edIconBtn(ED_ICONS[t], s.tt(EDTX[`atTool_${t}`]), attrs);
  return `<button type="button" class="ms-atico"${edIcons() ? ' data-icon' : ''} ${attrs} aria-label="${esc(z.name)}" title="${esc(z.name)}">${edIconOf(z.icon, z.text)}</button>`;
}

function edMapHtml(s, doc, run = null) {
  const e = s.ed,
    thumb = thumbHtml(s, doc, run),
    live = EM.stateOf(e),
    tool = edMapTool(e),
    off = !live || edMapTrial(tool);
  e.mapFeats = edMapFeats(s, doc, run);
  const placing = e.placeFor >= 0 && (e.places || [])[e.placeFor] ? (e.places || [])[e.placeFor] : null;
  return `<div class="ms-atmap" data-atmap data-open="${edTab(e) === 'map' || run ? '1' : ''}">${placing ? `<div class="ms-seebar" data-seebar><b>${esc(edPlaceName(placing))} · ${esc(s.tt(TX.plUnplaced))}</b><button type="button" data-do="edseeitin">${esc(s.tt(EDTX.itSeeItin))}</button></div>` : ''}<div class="ms-atmapbody f-card" data-atmapbody data-edpreview data-map="${live}"><div class="ms-atmaptools" data-atmaptools>${['select', 'point', 'route', 'zone', 'object'].map(t => edToolBtn(s, t, tool, off)).join('')}${edIconBtn(ED_ICONS.fit, s.tt(EDTX.atMapFit), `data-do="edmapfit"${live ? '' : ' disabled'}`, 'ms-atmapend')}${e.veil ? '' : `<button type="button" data-do="${run ? 'edtrialoff' : 'edtrial'}" data-trbtn aria-pressed="${!!run}">${esc(s.tt(run ? EDTX.trClose : EDTX.trBtn))}</button>`}</div><div class="ms-atmaphintrow"${edHintRowOff(s, e, tool, live) ? ' hidden' : ''}><p class="f-muted ms-atmaphint" data-maphint>${esc(edMapHint(s))}</p><button type="button" data-do="edvertexdel" data-vertexdel${edMapVertex(e) >= 0 && tool === 'select' ? '' : ' hidden'}>${esc(s.tt(EDTX.atVertexDel))}</button><button type="button" data-do="edrefadd" data-refadd${edMapRef(e) ? '' : ' hidden'}>${esc(s.tt(EDTX.atRefAdd))}</button><button type="button" data-do="edtrput" data-trput aria-pressed="${tool === 'put'}"${live && e.trial?.on ? '' : ' hidden'}>${esc(s.tt(EDTX.atPut))}</button></div><div class="ms-atmapframe"><div class="ms-atmapslot" data-atmapslot></div><div class="ms-atsketch" data-atsketch${live ? ' hidden' : ''}>${thumb || `<p class="f-muted">${esc(s.tt(EDTX.atMapNone))}</p>`}</div></div>${edLookHtml(s)}${edSeekHtml(s, live)}${edMapViewHtml(s, live)}</div></div>`;
}

/** Le fond et la couche de la carte de la mission en cours (SOG-0456) : le choix de la séance, sinon ce que le fichier dit. */
function edMapWant(e) {
  return e.mapWant || ED.mapLookOf(e.base);
}

/** Ce que la rangée « Fond / Espaces » dit de plus : « Relief » voulu qui n'est pas venu, et pour la couche des espaces ce que la
 *  vue en montre (leur nombre, aucun, la vue trop large, la base qui ne répond pas). */
function edLookSaid(s) {
  const e = s.ed,
    w = edMapWant(e),
    sp = e.spacesSaid,
    out = [];
  if (w.base === 'relief' && EM.reliefMissing(e)) out.push(s.tt(EDTX.atReliefOff));
  if (w.airspaces && sp) out.push(sp === 'far' ? s.tt(EDTX.atSpacesFar) : sp === 'nobase' ? s.tt(EDTX.atSpacesNoBase) : sp.n > 0 ? s.tt(
    EDTX.atSpacesN, {
      n: sp.n
    }) : s.tt(EDTX.atSpacesNone));
  return out.join(' ');
}

/** « Fond » et « Espaces » de la carte de la mission (SOG-0456), sous son cadre : le choix de l'AUTEUR pour sa mission, écrit dans
 *  le fichier (`mission_map`) — le fond « Rapide » (celui de la suite, sinon uni ; il marche hors ligne) ou « Relief » (le fond
 *  topographique du socle), et la couche des espaces aériens (zones R, D, P et RTBA), éteinte d'office et lue à la demande. */
function edLookHtml(s) {
  const w = edMapWant(s.ed),
    btn = b => edIconBtn(ED_ICONS[b], s.tt(EDTX[`atBase_${b}`]), `data-do="edmapbase" data-base="${b}" aria-pressed="${w.base === b}"`);
  return `<div class="ms-atlook" data-maplook><span class="f-muted ms-lbl">${esc(s.tt(EDTX.atBase))}</span>${btn('fast')}${btn('relief')}<label><input type="checkbox" data-k="edmapspaces"${w.airspaces ? ' checked' : ''}><span>${esc(s.tt(EDTX.atSpaces))}</span></label><small class="f-muted ms-atlooksaid" data-maplooksaid>${esc(edLookSaid(s))}</small></div>`;
}

/** Les espaces aériens du cadre de la vue (la couche « Espaces » est allumée, la vue vient de s'arrêter) : demandés à la base de la
 *  suite (ctx.aerodb.airspaces, par l'emprise), bornés et triés par le bloc (EM.setSpaces : zones R, D, P et RTBA), et la rangée dit
 *  combien sont dessinés. Une réponse en retard est jetée ; sans base : dit, sans autre message. */
function edMapSpacesAsk(s, e, v) {
  if (state() !== s || s.ed !== e) return;
  const a = s.ctx.aerodb,
    tok = e.spTok = (e.spTok || 0) + 1,
    say = x => {
      e.spacesSaid = x;
      const el = s.el.querySelector('[data-maplooksaid]'),
        text = edLookSaid(s);
      put(el, text);
    };
  if (v?.far) return say('far');
  if (typeof a?.airspaces !== 'function' || !Array.isArray(v?.bbox) || v.bbox.length !== 4) return say('nobase');
  Promise.resolve().then(() => a.airspaces({
    bbox: v.bbox
  })).catch(() => null).then(list => {
    if (state() !== s || s.ed !== e || e.spTok !== tok) return;
    say(Array.isArray(list) ? {
      n: EM.setSpaces(e, list)
    } : 'nobase');
  });
}

/** Pose ou met à jour la carte du socle dans l'emplacement du dessin courant, et dit son état à l'écran SUR PLACE (des attributs et un
 *  texte : aucun bouton n'est redessiné, SOG-0449) : avec elle, le croquis se cache et les outils se donnent ; l'outil en main est
 *  marqué, « Annuler le geste » n'est donné que s'il y a un geste à annuler, la ligne dit ce que fait l'outil. */
function edMapShow(s) {
  const e = s.ed,
    q = sel => s.el.querySelector(sel),
    slot = q('[data-atmapslot]'),
    mark = () => {
      const live = EM.stateOf(e),
        tool = edMapTool(e),
        off = !live || edMapTrial(tool),
        body = q('[data-atmapbody]'),
        sketch = q('[data-atsketch]'),
        hint = q('[data-maphint]'),
        text = edMapHint(s);
      putData(body, 'map', live);
      if (live === 'plain' && !e.plainSaid) { // le fond uni (hors ligne, ou les tuiles ne sont pas venues) : dit une fois par séance
        e.plainSaid = true;
        s.ctx.notify?.(s.tt(EDTX.atMapPlain), 'info');
      }
      putProp(sketch, 'hidden', !!live);
      for (const b of s.el.querySelectorAll('[data-atmaptools] button')) {
        if (b.hasAttribute('data-trbtn')) continue; // « Essayer les clés » (lot 5 : dans la barre de la carte) ne dépend pas de la carte
        const t = b.dataset.tool,
          dis = b.dataset.do === 'edmapfit' ? !live : b.dataset.do === 'edmapundo' ? off || !e.mapUndo?.size() : b.dataset.do ===
          'edmapredo' ?
          off || !e.mapRedo?.size() : off;
        putProp(b, 'disabled', !!dis);
        if (t) putAttr(b, 'aria-pressed', tool === t);
        if (t === 'zone') edZoneShow(s, b);
      }
      for (const b of s.el.querySelectorAll('[data-athist] button')) putProp(b, 'disabled', edHistOff(e, b.dataset.do === 'edmapundo' ?
        'undo' : 'redo'));
      put(hint, text);
      putProp(q('.ms-atmaphintrow'), 'hidden', edHintRowOff(s, e, tool, live));
      const del = q('[data-vertexdel]'),
        add = q('[data-refadd]');
      putProp(del, 'hidden', !(edMapVertex(e) >= 0 && tool === 'select'));
      putProp(add, 'hidden', !edMapRef(e));
      const view = q('[data-mapview] select'),
        said = q('[data-maplooksaid]'),
        saidText = edLookSaid(s);
      putProp(view, 'disabled', !live);
      put(said, saidText);
      for (const x of s.el.querySelectorAll('[data-refseek] input, [data-refseek] > button')) putProp(x, 'disabled', !live);
      const trput = q('[data-trput]');
      putProp(trput, 'hidden', !(live && e.trial?.on));
      putAttr(trput, 'aria-pressed', tool === 'put');
    };
  if (!slot || !e.mapFeats) return mark();
  if (e.mapLook?.key !== EM.lookKey()) e.mapLook = EM.lookOf(s.el); // relue seulement si le design a changé de ton (SOG-0468)
  EM.show(slot, e.mapFeats, {
    owner: e,
    dark: e.mapLook.dark,
    colors: e.mapLook.colors,
    mode: edMapTool(e),
    edit: true, // la carte de l'atelier (edAfter la retire hors de l'atelier)
    base: edMapWant(e).base,
    spaces: edMapWant(e).airspaces,
    onSpaces: v => edMapSpacesAsk(s, e, v),
    sel: edMapSel(e),
    selLabel: edPlaceName((e.places || [])[edMapSel(e)]),
    ref: edMapRef(e),
    onPick: i => edMapPick(s, e, i),
    onMove: m => edSrcOf(s, edPlaces(e)[m.i]) ? edRefresh(s) : edMapGesture(s, e, rows => ED.movePlace(rows, m.i, m), m.i, -1, m.drag),
    onRadius: m => edMapGesture(s, e, rows => ED.placeRadius(rows, m.i, m.km), m.i, -1, m.drag),
    onVertex: m => edMapGesture(s, e, rows => ED.moveVertex(rows, m.i, m.k, m), m.i, m.k, m.drag),
    onDragCancel: () => edMapDragCancel(s, e),
    onInsert: m => edMapGesture(s, e, rows => ED.insertVertex(rows, m.i, m.k, m), m.i, m.k + 1),
    onVertexPick: m => edMapVertexPick(s, e, m),
    onPose: p => edMapPose(s, e, p),
    onRoute: i => edMapRoute(s, e, i),
    onPut: p => edTrialPut(s, e, p),
    onView: v => edMapRefsAsk(s, e, v),
    onRef: r => edMapRefPick(s, e, r),
    onState: () => state() === s && s.ed === e && mark(),
    alive: () => state() === s && s.ed === e
  });
  mark();
}

/** « Placer l'avion ici » : le toucher de la carte pose l'avion de l'essai là, à la minute du curseur (une pose à la même minute
 *  remplace la précédente ; vingt au plus, sinon une notification) ; l'outil est lâché ; l'essai est recalculé (le même moteur :
 *  poser n'est pas voler). Rien n'est écrit dans la mission. */
function edTrialPut(s, e, p) {
  const t = e.trial;
  if (state() !== s || s.ed !== e || !t?.on || !t.putting) return;
  t.putting = false;
  const puts = (t.puts || []).filter(x => x.min !== t.min);
  if (puts.length >= TR.TRIAL.puts) {
    s.ctx.notify?.(s.tt(EDTX.atPutFull), 'warn');
    return edMapShow(s);
  }
  t.puts = [...puts, {
    min: t.min,
    lat: p.lat,
    lon: p.lon
  }];
  draw(s);
}

/** Les repères de la base aéronautique du cadre de la vue (la vue vient de s'arrêter, au zoom des repères) : demandés à la base de la
 *  suite (ctx.aerodb : aérodromes, balises, points, points VFR), bornés (EM.refData), puis rendus à la carte. Une réponse en retard
 *  (la vue a bougé depuis, l'atelier est quitté) est jetée ; sans base, ou si elle ne répond pas : pas de repère, sans message. */
function edMapRefsAsk(s, e, v) {
  const a = s.ctx.aerodb;
  if (!a || state() !== s || s.ed !== e || !Array.isArray(v?.bbox) || v.bbox.length !== 4) return;
  const tok = e.refTok = (e.refTok || 0) + 1,
    ask = (f, extra = {}) => typeof a[f] === 'function' ? Promise.resolve().then(() => a[f]({
      bbox: v.bbox,
      ...extra
    })).catch(() => []) : Promise.resolve([]);
  Promise.all([ask('aerodromes'), ask('navaids'), ask('points'), ask('vrp')]).then(([aerodromes, navaids, points, vrp]) => {
    if (state() !== s || s.ed !== e || tok !== e.refTok) return;
    EM.setRefs(e, EM.refData({
      aerodromes,
      navaids,
      points,
      vrp
    }));
  });
}

/** Un repère de la base touché en Sélection : il dit ce qu'il est dans la ligne de l'outil et « Ajouter comme point » se montre à
 *  côté ; LE TOUCHER NE CRÉE RIEN. Plus aucun lieu n'est choisi. Sur place. */
function edMapRefPick(s, e, r) {
  if (state() !== s || s.ed !== e || e.trial?.on || !r) return;
  e.mapRef = {
    id: String(r.id || '').slice(0, 24),
    kind: r.kind,
    lat: r.lat,
    lon: r.lon
  };
  e.mapVertex = -1;
  if (edMapSel(e) >= 0) {
    e.mapSel = -1;
    return edRefresh(s);
  }
  edMapShow(s);
}

/** Un lieu ajouté à la route du départ — à la fin, ou juste avant l'arrivée quand elle la termine (ED.routeAddStart) — par son
 *  jeton (« ORIGIN », « DESTINATION » ou son identifiant) ; soixante au plus :
 *  au-delà, une notification et rien n'est ajouté. → vrai s'il est ajouté. */
function edRouteAdd(s, e, token) {
  const route = edRoute(e);
  if (route.length >= ED.ROUTE_MAX) {
    s.ctx.notify?.(s.tt(EDTX.rtFull), 'warn');
    return false;
  }
  e.route = ED.routeAddStart(route, token); // avant l'arrivée quand elle termine la route : elle reste dernière
  return true;
}

/** Un choix du menu du « ＋ » (lot 4) — à la place que dit la ligne du « ＋ » (edPlusTarget) : un lieu NEUF (Point, Zone, Rendez-vous, Cible) est créé « à placer », entre dans la route ou la suite visée,
 *  sa fiche ouverte, son premier champ en main ; un lieu de « Hors itinéraire » y entre et quitte « Hors itinéraire » ; « Tiroir » ouvre le choix d'une brique et le tiroir créé prend la place dite
 *  (edKind). Chaque ajout s'annule (edMapRemember). Avec un repère de la base choisi sur la carte, Point et Cible ajoutent CE point (SOG-0481). Une liste pleine : une notification, rien n'est changé. */
function edPlusAdd(s, b) {
  const e = s.ed,
    menu = b.closest('[data-plusmenu]'),
    tg = menu ? edPlusTarget(e, menu.dataset.at || '') : null,
    kind = String(b.dataset.add || '');
  if (!tg || state() !== s) return;
  e.plus = '';
  if (kind === 'drawer') {
    if (e.veil) return;
    if (!DR.blankDrawer(edDrawers(e), e.base)) return s.ctx.notify(s.tt(EDTX.dwMax), 'info');
    e.kwAt = tg.drawer;
    return kwOpen(s, 'new');
  }
  const room = tg.list === 'route' ? edRoute(e).length < ED.ROUTE_MAX : (edDrawerRowOf(e, tg.list)?.route.length ?? 60) < 60;
  if (!room) {
    s.ctx.notify?.(s.tt(EDTX.rtFull), 'warn');
    return draw(s);
  }
  if (kind === 'out') {
    const i = +b.dataset.i,
      rows = edPlaces(e),
      token = Number.isInteger(i) && rows[i] && edShown(e, rows)[i] && rows[i].kind !== 'object' ? ED.routeToken(rows[i]) : '';
    if (!token) return draw(s);
    edMapRemember(e); // SOG-0542 : l'entrée d'un lieu de « Hors itinéraire » s'annule
    const at = edPlusInsert(e, tg, token);
    e.mapSel = -1;
    e.placeEdit = i;
    e.itAt = at;
    e.sel = 'start';
    return draw(s);
  }
  if (!['pt', 'zone', 'rdv', 'target'].includes(kind) || e.veil && kind === 'target') return;
  // SOG-0481 : avec un repère de la base choisi sur la carte, Point et Cible ajoutent CE point (le même chemin qu'« Ajouter comme point ») ; sans repère, une ligne neuve à placer
  const ref = ['pt', 'target'].includes(kind) ? edMapRef(e) : null;
  if (ref) {
    const at = edPlaceFromBase(s, e, {
      kind,
      code: ref.id,
      lat: ref.lat,
      lon: ref.lon,
      from: ref.kind, // SOG-0506 : le genre du repère, la source du lieu
      rec: ref // le repère de la carte (EM.refData l'a déjà passé par EM.publishable)
    });
    if (at < 0) return edMapShow(s);
    edPlusInsert(e, tg, ED.routeToken(edPlaces(e)[at]));
    return edMapPick(s, e, at);
  }
  const made = ED.newPlace(edPlaces(e), kind, e.base);
  if (!made) return draw(s);
  const token = ED.routeToken(made.rows[made.at]);
  edMapRemember(e); // SOG-0542 : l'ajout d'un lieu s'annule
  e.places = made.rows;
  const at = token ? edPlusInsert(e, tg, token) : '';
  e.mapSel = -1;
  e.placeEdit = made.at;
  e.itAt = at;
  e.sel = 'start';
  draw(s);
  return s.el.querySelector(`[data-plform="${made.at}"] input`)?.focus();
}

/** Tracé : un lieu touché sur la carte rejoint la route choisie — la suite de route du tiroir choisi dans le déroulé, sinon la route du
 *  départ. L'outil reste en main (on trace plusieurs lieux de suite). Un lieu sans identifiant, une route pleine : une notification. */
function edMapRoute(s, e, i) {
  if (state() !== s || s.ed !== e || e.trial?.on || edHid(e, i)) return;
  const token = ED.routeToken(edPlaces(e)[i]);
  if (!token) return s.ctx.notify?.(s.tt(EDTX.rtNoId), 'warn');
  // un lieu ajouté par un toucher de la carte est un geste de la carte (l'ergonome, 18 nov.) : « Annuler le geste » le rend
  if (edSelDrawer(e)) {
    const r = edDrawerRow(e);
    if (!r) return;
    if (r.route.length >= ED.ROUTE_MAX) return s.ctx.notify?.(s.tt(EDTX.rtFull), 'warn');
    edMapRemember(e);
    r.route = [...r.route, token];
  } else {
    if (edRoute(e).length >= ED.ROUTE_MAX) return s.ctx.notify?.(s.tt(EDTX.rtFull), 'warn');
    edMapRemember(e);
    edRouteAdd(s, e, token);
  }
  draw(s);
}

/** L'état que « Annuler le geste » garde AVANT un geste de la carte (createUndo du socle le clone) : les lignes des Lieux, la route du
 *  départ, et ce qu'un geste de la carte change d'un tiroir — sa suite de route (Tracé), la zone ou l'objet qu'il cite (« Dessiner sur
 *  la carte »). Vingt états au plus. */
function edMapRemember(e) {
  (e.mapUndo ||= createUndo(20)).push(edMapSnap(e));
  e.mapRedo?.clear(); // SOG-0471 : un geste neuf vide « Rétablir »
}

/** L'état de la séance que gardent « Annuler le geste » et « Rétablir » (SOG-0471 : la même forme, la même pile du socle) : les lignes
 *  des Lieux, la route du départ, la suite de route et la clé des tiroirs. */
function edMapSnap(e) {
  return {
    places: edPlaces(e),
    route: e.route || null,
    drawers: edDrawers(e).map(r => ({ // dans l'ORDRE des tiroirs (lot 3 : un tiroir se déplace, « Annuler le geste » le remet à son rang)
      id: r.id,
      route: [...r.route],
      zone: r.zone,
      object: r.object
    })),
    rows: edDrawers(e).map(r => structuredClone(
      r)), // lot 4 : les tiroirs eux-mêmes — « ＋ Tiroir » s'annule (le tiroir part), et « Rétablir » le rend
    flow: e.flow ? structuredClone(e.flow) : null, // SOG-0620 : le déroulé (un événement ajouté, retiré ou retouché s'annule)
    flowSel: e.flowSel ?? -1
  };
}

/** Rend un état gardé (edMapSnap) à la séance : le lieu choisi le reste quand il existe encore à son rang (le même identifiant, la même
 *  sorte), sinon plus aucun ; puis le dessin. */
function edMapBack(s, e, snap) {
  const was = (e.places || [])[edMapSel(e)],
    now = snap.places[edMapSel(e)],
    same = !!was && !!now && now.kind === was.kind && now.id === was.id;
  e.places = snap.places;
  if (snap.flow)[e.flow, e.flowSel] = [snap.flow, snap.flowSel ?? -1]; // SOG-0620
  e.route = Array.isArray(snap.route) ? snap.route : null;
  if (e.drawers && Array.isArray(snap
      .rows
    )) { // lot 4 : les tiroirs d'avant, dans leur ordre (un tiroir ajouté depuis part, un tiroir retiré revient) ; le tiroir choisi reste, sinon plus aucun
    e.drawers = snap.rows.map(r => structuredClone(r));
    if (e.sel && e.sel !== 'start' && !e.drawers.some(r => r.id === e.sel)) e.sel = 'start';
  } else if (e.drawers && Array.isArray(snap.drawers)) { // l'ordre d'avant d'abord (les tiroirs que l'état gardé ne connaît pas suivent)
    const order = snap.drawers.map(d => e.drawers.find(x => x.id === d.id)).filter(Boolean);
    e.drawers = [...order, ...e.drawers.filter(x => !order.includes(x))];
  }
  if (e.drawers)
    for (const d of snap.drawers || []) {
      const r = e.drawers.find(x => x.id === d.id);
      if (r) Object.assign(r, {
        route: [...(d.route || [])],
        zone: d.zone,
        object: d.object
      });
    }
  if (!same) e.mapSel = -1;
  if (!same || e.placeEdit !== e.mapSel) e.placeEdit = -1;
  e.mapVertex = -1;
  e.placeAsk = -1;
  if (!same) e.itAt = ''; // la ligne choisie de l'itinéraire ne désigne plus le même lieu
  return draw(s);
}

/** Une retouche de la fiche (une saisie, une liste, un lieu ajouté ou retiré) : « Annuler le geste » et « Rétablir » n'ont plus rien à rendre
 *  (ils ne défont jamais une saisie). */
function edUndoClear(e) {
  e.mapUndo?.clear();
  e.mapRedo?.clear();
}

/** L'outil « Zone » dit la forme qu'il pose (SOG-0471), sur place : son icône ou son nom, son nom lu, son infobulle — écrits seulement
 *  s'ils changent. */
function edZoneShow(s, b) {
  const z = edZoneTool(s),
    shape = s.ed.zoneShape === 'contour' ? 'contour' : 'round',
    html = edIconOf(z.icon, z.text);
  if (b.dataset.shape === shape) return;
  b.dataset.shape = shape;
  b.setAttribute('aria-label', z.name);
  b.title = z.name;
  b.innerHTML = html;
}

/** La forme de la zone que pose l'outil « Zone » change (SOG-0471 : rond ↔ polygone), l'outil en main. */
function edZoneFlip(s) {
  const e = s.ed;
  e.zoneShape = e.zoneShape === 'contour' ? 'round' : 'contour';
  e.tool = 'zone';
  e.drawFor = '';
  e.mapRef = null;
  edMapShow(s);
}

/** L'appui long sur l'outil « Zone » (SOG-0471) : au bout d'une demi-seconde, la forme change (comme un second toucher) ; le clic qui
 *  termine l'appui ne fait rien de plus (s.ed.holdDone). Une réaction à pointerdown, posée avec les écoutes de l'atelier (edAd). */
function edToolHold(s, ev) {
  const e = s.ed,
    b = ev.target?.closest?.('[data-do="edtool"][data-tool="zone"]');
  if (!e) return;
  e.holdDone = false;
  clearTimeout(e.holdT);
  if (!b || b.disabled || state() !== s) return;
  const stop = () => {
    clearTimeout(e.holdT);
    for (const t of ['pointerup', 'pointerleave', 'pointercancel']) b.removeEventListener(t, stop);
  };
  for (const t of ['pointerup', 'pointerleave', 'pointercancel']) b.addEventListener(t, stop);
  e.holdT = setTimeout(() => {
    stop();
    if (state() !== s || s.ed !== e || b.disabled) return;
    e.holdDone = true;
    edZoneFlip(s);
  }, 500);
}

/** Les lignes des Lieux de la séance, créées à la première retouche (comme l'étape « Lieux »). */
function edPlaces(e) {
  if (!e.places) e.places = ED.placesOf(edDoc(e));
  return e.places;
}

/** Un lieu choisi sur la carte (son rang, -1 : la carte nue) : il dit son nom sur la carte, et sa ligne des Lieux est choisie, ses champs
 *  ouverts sous la liste, la ligne en vue DANS la liste (SOG-0472 : la fiche affichée à côté ne change pas). La carte nue ne choisit plus
 *  rien (sur place). Une carte d'une autre séance : rien. */
/** Le tiroir qui cite le lieu de la ligne `i` comme CLÉ quand ce lieu n'est pas une étape de route (il est « hors itinéraire », et sa fiche est dans celle de son tiroir) ; '' sinon. */
function edKeyDrawerOf(s, e, i) {
  if (e.veil) return '';
  const doc = edDoc(e),
    {
      rows,
      lines,
      drows
    } = edItinLines(s, doc),
    r = rows[i];
  if (!r || !['zone', 'object'].includes(r.kind) || lines.some(l => l.kind === 'place' && l.i === i))
    return ''; // une étape de route garde sa ligne et sa fiche
  const up = v => String(v ?? '').toUpperCase();
  return drows.find(d => d.key === r.kind && up(ED.refNow(d[r.kind], e.base, e.places)) === up(r.id))?.id || '';
}

function edMapPick(s, e, i) {
  if (state() !== s || s.ed !== e || e.trial?.on) return;
  if (edHid(e, i)) return; // SOG-0459 : une ligne cachée ne se choisit pas (elle n'est pas dessinée)
  const hadRef = !!e.mapRef;
  e.mapRef = null; // un lieu choisi, ou la carte nue : plus de repère touché
  const rows = edPlaces(e);
  e.mapVertex = -1;
  if (!Number.isInteger(i) || !rows[i]) {
    if (edMapSel(e) < 0) return hadRef ? edMapShow(s) : undefined;
    e.mapSel = -1;
    return edRefresh(s);
  }
  e.tab = 'itin'; // lot 5 : un geste de carte qui ouvre une fiche (un lieu, ou le tiroir d'un objet) mène à l'onglet Itinéraire
  // lot 3 : un lieu qu'un tiroir cite comme clé et qui n'a pas de ligne (un objet à trouver) : toucher sa marque sur la carte ouvre la fiche de SON tiroir
  const keyOf = edKeyDrawerOf(s, e, i);
  if (keyOf) {
    e.mapSel = i;
    e.placeAsk = -1;
    e.placeEdit = -1;
    e.itAt = '';
    e.sel = keyOf;
    e.drawerAsk = '';
    e.dopen = {};
    e.itScroll = true;
    draw(s);
    return edSheetShow(s);
  }
  e.mapSel = i;
  e.placeAsk = -1;
  e.placeEdit = i;
  e.itAt = ''; // SOG-0482 : la fiche s'ouvre sous la PREMIÈRE ligne du lieu
  e.sel = 'start'; // une seule fiche ouverte : celle d'un tiroir se ferme
  e.itScroll = true;
  draw(s); // edAfter → edPlShow : la ligne vient à l'écran si elle n'y est pas, rien d'autre ne défile
  edMapFocus(e, i);
}

/** Après un dessin : un lieu choisi SUR LA CARTE (e.itScroll, posé par edMapPick) dont la ligne n'est pas à l'écran y est amené par un
 *  défilement au plus court (`block: 'nearest'`) — jamais un autre défilement (SOG-0482 : la page défile, la liste ne défile plus en elle-même). */
function edPlShow(s) {
  const e = s.ed;
  if (!e?.itScroll) return;
  e.itScroll = false;
  s.el?.querySelector?.('[data-edplaces] [data-place] [aria-current]')?.closest?.('[data-place]')?.scrollIntoView?.({
    block: 'nearest'
  });
}

/** Une zone à contour choisie est cadrée sur la carte, avec une marge (l'ergonome, 18 nov. : ses poignées s'entassent quand elle est
 *  petite dans une mission étendue) ; « Recentrer » revient à la mission. Un lieu d'une autre sorte, ou un simple déplacement, ne
 *  recadre jamais. À appeler après le dessin (la carte a alors les éléments du jour). */
function edMapFocus(e, i) {
  const r = (e.places || [])[i];
  if (r?.kind === 'zone' && r.ring) EM.focus(i);
}

/** Un sommet touché du contour choisi : il est choisi (sur place : la ligne le dit, « Retirer ce sommet » se montre). */
function edMapVertexPick(s, e, m) {
  if (state() !== s || s.ed !== e || e.trial?.on || edMapSel(e) !== m.i) return;
  e.mapVertex = m.k;
  edMapShow(s);
}

/** Un geste de la carte qui retouche les lignes (déplacer un lieu ou un sommet, régler un rayon, poser un sommet) : `change(lignes)` rend de NOUVELLES lignes, ou les
 *  mêmes quand le geste est refusé (ED.movePlace, ED.placeRadius : alors rien ne change, la carte revient à ce qu'elle montrait).
 *  L'état d'avant est gardé pour « Annuler le geste » ; le lieu reste choisi.
 *  SOG-0478 : LE SEUL chemin de toutes les poignées. `live` (vrai) : le geste n'est pas fini — les lignes prennent la position du doigt
 *  SANS rien garder (l'état d'avant reste dans e.dragBase) et ce qui en dépend est redessiné aussitôt (edLive) ; à la fin du geste,
 *  l'état d'avant est rendu à `change`, qui repart de lui comme avant. */
function edMapGesture(s, e, change, i, vertex = -1, live = false) {
  if (state() !== s || s.ed !== e || e.trial?.on) return;
  if (live) {
    e.dragBase ||= edPlaces(e);
    e.places = change(e.dragBase);
    return edLive(s, e);
  }
  const before = e.dragBase || edPlaces(e);
  edLiveStop(e);
  e.places = before;
  const after = change(before);
  if (after === before) return edRefresh(s);
  edMapRemember(e);
  e.places = after;
  e.mapSel = i;
  e.mapVertex = vertex; // le sommet déplacé ou posé reste choisi (« Retirer ce sommet » le concerne)
  e.placeAsk = -1;
  if (e.placeEdit !== i) e.placeEdit = -1; // une autre ligne ouverte se referme : ses champs ne diraient plus ce que la carte montre
  draw(s);
}

/** Un geste en cours : ce qui dépend du lieu que le doigt porte (le rond, le contour, la route, la liste des Lieux, le compte, l'aperçu)
 *  est redessiné, au plus une fois par image — par les mêmes écritures sur place que la frappe d'un champ (edRefresh), la liste des Lieux
 *  remplaçant ses lignes seulement quand elles ont changé. Un geste achevé entre-temps (ou l'atelier quitté) : rien. */
function edLive(s, e) {
  if (e.liveAsk) return;
  e.liveAsk = requestAnimationFrame(() => {
    e.liveAsk = 0;
    if (state() !== s || s.ed !== e || !e.dragBase) return;
    edRefresh(s); // SOG-0482 : le titre et la ligne de chaque ligne du lieu suivent le doigt, sur place (edRefresh)
  });
}

/** La fin d'un geste en cours (fini, ou lâché) : l'image demandée et pas encore dessinée est annulée, et il n'y a plus d'état d'avant à rendre. */
function edLiveStop(e) {
  if (e.liveAsk) cancelAnimationFrame(e.liveAsk);
  e.liveAsk = 0;
  e.dragBase = null;
}

/** Un geste lâché sans fin (le doigt est parti, la poignée a disparu) : les lignes reprennent leur état d'avant le geste, tout est
 *  redessiné. */
function edMapDragCancel(s, e) {
  if (state() !== s || s.ed !== e || !e.dragBase) return;
  e.places = e.dragBase;
  edLiveStop(e);
  draw(s);
}

/** Un toucher de la carte nue avec un outil de pose : le lieu neuf (ED.newPlace : identifiant libre, à la place de sa sorte) est posé
 *  là — une zone, ronde, d'un rayon d'un huitième de la largeur de la vue (1 à 100 km) —, PUIS L'OUTIL REVIENT À SÉLECTION (aucune
 *  création par accident) ; le lieu est choisi, sa ligne ouverte pour dire son nom. Une sorte pleine : une notification, rien de créé. */
function edMapPose(s, e, p) {
  if (state() !== s || s.ed !== e || e.trial?.on) return;
  const kind = {
      point: 'pt',
      zone: 'zone',
      object: 'object'
    } [edMapTool(e)],
    before = edPlaces(e);
  if (!kind) return;
  // lot 4 : « Placer sur la carte » — le lieu armé (e.placeFor) prend la position touchée, rien n'est créé ; l'outil revient à Sélection, le lieu reste choisi
  const pf = e.placeFor;
  if (Number.isInteger(pf) && pf >= 0 && before[pf]) {
    e.placeFor = -1;
    e.tool = 'select';
    let after = ED.movePlace(before, pf, {
      lat: p.lat,
      lon: p.lon
    });
    if (after[pf]?.kind === 'zone' && !after[pf].poly && !after[pf].radius) after = after.map((x, k) => k === pf ? {
      ...x,
      radius: String(Math.min(100, Math.max(1, Math.round((p.spanKm || 40) / 8))))
    } : x);
    if (after === before) return edMapShow(s);
    edMapRemember(e);
    e.places = after;
    return edMapPick(s, e, pf);
  }
  const made = ED.newPlace(before, kind, e.base, {
    lat: p.lat,
    lon: p.lon,
    ...(kind === 'zone' ? {
      radius: Math.min(100, Math.max(1, Math.round((p.spanKm || 40) / 8)))
    } : {})
  });
  e.tool = 'select';
  if (!made) {
    s.ctx.notify?.(s.tt(EDTX.atPoseFull), 'warn');
    return edMapShow(s);
  }
  edMapRemember(e);
  // SOG-0471 : l'outil « Zone » en forme polygone pose une zone en contour (ED.toContour, à son rayon) — un seul geste à annuler
  e.places = kind === 'zone' && e.zoneShape === 'contour' ? ED.toContour(made.rows, made.at) : made.rows;
  const forDrawer = ['zone', 'object'].includes(kind) ? edDrawFor(e) : null;
  e.drawFor = '';
  if (!forDrawer) return edMapPick(s, e, made.at);
  // « Dessiner sur la carte » depuis la fiche d'un tiroir : ce qui vient d'être posé devient sa clé ; on reste sur sa fiche
  e.sel = forDrawer.row.id;
  const r = edDrawerRow(e);
  if (r) r[kind] = made.rows[made.at].id;
  e.mapSel = made.at;
  e.mapVertex = -1;
  draw(s);
}

/** Le champ de terrain de l'atelier en vie : { s, el, ad, pt, off } — un par montage de l'atelier (SOG-0465) ; `pt` : le même champ
 *  commun, avec les points de la base, pour le Nom d'un point tournant, d'une cible ou d'un rendez-vous (SOG-0480). */
let AF = null;

/** Le champ de terrain de la suite pour Départ et Arrivée du Cadre (frame/lib/ad_field.js, appelé tel quel) : créé au premier besoin
 *  pour ce montage (le dessin du Cadre, edAfter, une saisie), avec les écoutes que module.js ne rend pas à l'atelier — keydown (↑ ↓
 *  Entrée Échap), focusout, pointerdown et le toucher d'une proposition (qui n'est pas un bouton « ed… ») — posées UNE fois sur s.el. */
function edAd(s) {
  if (AF && AF.s === s && AF.el === s.el) return AF.ad;
  edAdStop();
  const el = s.el,
    ad = createAdField({
      ctx: s.ctx,
      body: () => state() === s && s.ed ? el : null,
      gone: () => state() !== s || !s.ed,
      keys: ['eddep', 'edarr'],
      idPrefix: 'ed-sug',
      texts: {
        unknown: EDTX
          .itUnknownAd // lot 7c : sous Départ et Arrivée, un code que la base ne connaît pas dit quoi faire (cette seule monture ; Carburant garde « inconnu »)
      }
    }),
    // SOG-0480 : le Nom d'un point tournant, d'une cible, d'un rendez-vous, le même champ commun avec les points de la base ; sa liste
    // est cherchée dans la fiche du lieu (data-adform), pas dans tout l'atelier : une liste par bloc, jamais celle du Cadre
    pt = createAdField({
      ctx: s.ctx,
      body: () => state() === s && s.ed ? el.querySelector('[data-adform]') : null,
      gone: () => state() !== s || !s.ed,
      keys: ['edplname'],
      idPrefix: 'ed-pt',
      points: true,
      near: () => edPtNear(s)
    }),
    // SOG-0488 : l'indicatif d'une équipe, le champ d'indicatif de la suite (frame/lib/callsign_field.js) ; sa liste (data-cssug) est
    // posée dans la liste des équipes ; le choix écrit l'indicatif, et le type OACI de la même ligne (avec son évènement input, que
    // edInput enregistre) quand UN seul type est connu ; rien n'est écrit tant que l'auteur ne choisit ni ne tape rien
    cs = createCallsignField({
      ctx: s.ctx,
      body: () => state() === s && s.ed ? el.querySelector('[data-edteams]') : null,
      gone: () => state() !== s || !s.ed,
      owns: f => !!f?.matches?.('[data-k="edteam"][data-f="name"]') && !!el.contains(f),
      typeOf: f => f.closest('[data-team]')?.querySelector('[data-k="edteam"][data-f="type"]') || null,
      idPrefix: 'ed-cs'
    }),
    // l'évènement va au bloc dont le champ (ou la liste) est la cible : la liste des équipes, la fiche d'un lieu à nom commun, sinon le Cadre
    of = ev => ev.target?.closest?.('[data-edteams]') ? cs : ev.target?.closest?.('[data-adform]') ? pt : ad,
    on = [
      ['keydown', ev => of(ev).onKey(ev)],
      ['focusout', ev => of(ev).onFocusOut(ev)],
      ['pointerdown', ev => of(ev).onPointerDown(ev)],
      ['pointerdown', ev => edToolHold(s, ev)], // SOG-0471 : l'appui long sur l'outil « Zone »
      ['click', ev => of(ev).onClick(ev)],
      ['focusin', ev => edAdRoom(el, ev)]
    ];
  for (const [t, f] of on) el.addEventListener(t, f);
  AF = {
    s,
    el,
    ad,
    pt,
    cs,
    off: () => {
      for (const [t, f] of on) el.removeEventListener(t, f);
      ad.stop();
      pt.stop();
      cs.stop();
    }
  };
  return ad;
}

/** Le bloc de l'indicatif d'une équipe (SOG-0488) du montage en vie, créé avec celui des terrains (edAd). */
function edAdCs(s) {
  edAd(s);
  return AF.cs;
}

/** Le bloc du Nom d'un lieu (points de la base compris, SOG-0480) du montage en vie, créé avec celui des terrains (edAd). */
function edAdPt(s) {
  edAd(s);
  return AF.pt;
}

/** SOG-0506 (la réserve de l'utilisateur) : la position que la ligne d'un lieu DIT — [lat, lon] telles que le lieu les porte ; pour le départ ou
 *  l'arrivée d'un fichier qui n'écrit qu'un code connu de la base, SANS position (on n'y écrit rien : ouvrir une mission ne la change pas), celle
 *  que la base donne à ce code, la même que la carte dessine : la ligne ne dit plus « à placer » un lieu que la carte place. */
function edLinePos(s, r) {
  const at = edPos(r) ? null : r && (r.kind === 'dep' || r.kind === 'arr') ? adPosOf(s, ED.adCodeOf(r.name)) : null;
  return at ? [at.lat, at.lon] : [r.lat, r.lon];
}

/** Une position valide d'un lieu des Lieux (champs en texte : un champ vide n'est pas 0) : { lat, lon } ou null. */
function edPos(r) {
  const ok = v => v !== '' && v !== null && v !== undefined && Number.isFinite(+v),
    lat = +r?.lat,
    lon = +r?.lon;
  return r && ok(r.lat) && ok(r.lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? {
    lat,
    lon
  } : null;
}

/** La position de référence du Nom d'un lieu (SOG-0480, near() du champ commun : les homonymes d'un point sont classés par
 *  distance) : celle du lieu ouvert s'il en a une, sinon le centre de la carte de l'atelier, sinon le départ (sa ligne des Lieux, ou
 *  le terrain que la base a donné) ; null sans rien de tout cela. */
function edPtNear(s) {
  const e = s.ed;
  if (!e) return null;
  const rows = e.places || [];
  return edPos(rows[e.placeEdit]) || EM.centreOf(e) || edPos(rows.find(r => r && r.kind === 'dep')) || adPosOf(s, ED.adCodeOf(e.cadre
    ?.dep));
}

/** Un champ de terrain prend le focus : s'il n'y a pas sous lui la place des sept propositions avant le pied de l'atelier (un téléphone,
 *  le Cadre bas dans la fiche), il monte en haut de la vue — la liste n'est jamais coupée par le bord de l'écran. Une réaction au focus,
 *  rien n'est réécrit. */
function edAdRoom(el, ev) {
  const k = ev.target?.dataset?.k,
    label = k === 'eddep' || k === 'edarr' || k === 'edplname' ? ev.target.closest('label') : null;
  if (!label) return;
  const foot = el.querySelector('.ms-atfoot')?.getBoundingClientRect().top ?? innerHeight;
  if (foot - label.getBoundingClientRect().bottom < 7 * 44 + 8) label.scrollIntoView?.({
    block: 'start'
  });
}

/** La fiche d'une ligne du déroulé choisie (SOG-0467) : si son haut n'est pas à l'écran (sous l'en-tête, ou près du pied de l'atelier),
 *  la colonne défile jusqu'à elle — le même geste que le champ de terrain (edAdRoom : scrollIntoView, la marge sous l'en-tête posée en
 *  CSS) ; une fiche déjà vue ne bouge pas. Une réaction au toucher, rien n'est réécrit. */
function edSheetShow(s) {
  const sheet = s.el?.querySelector?.('[data-drawer]');
  if (!sheet) return;
  const top = sheet.getBoundingClientRect().top,
    foot = s.el.querySelector('.ms-atfoot')?.getBoundingClientRect().top ?? innerHeight;
  if (top < 57 + 48 + 8 || top > foot - 44) sheet.scrollIntoView?.({
    block: 'start'
  });
}

/** Arrête le champ de terrain de l'atelier : ses écoutes retirées, son abonnement à la base arrêté ; sans effet s'il n'y en a pas. */
function edAdStop() {
  const f = AF;
  AF = null;
  f?.off();
}

/** La saisie de Départ ou d'Arrivée (SOG-0465), le bloc ayant déjà pris la frappe : le texte que le cadre retient, ou null si rien ne
 *  change. Le terrain du fichier retapé garde son texte (rien n'est écrit) ; un choix de la liste, ou un code tapé que la base connaît
 *  (AD.known), devient le CODE en majuscules, avec le nom de la base dès qu'elle l'a dit ; tout autre texte reste tel que tapé. */
function edAdValue(s, key, ev) {
  const e = s.ed,
    input = ev.target,
    t = String(input.value ?? ''),
    T = t.trim().toUpperCase(),
    ad = edAd(s),
    was = ED.cadreOf(e.base)[key];
  if (t === ED.fieldText(e.cadre[key])) return null; // le champ dit déjà ce que le cadre retient (un « change », le même choix)
  if (T && ED.fieldCode(was) === T) return was; // le terrain du fichier : son texte tel qu'écrit
  const picked = ad.isPicking();
  if (picked) ED.noteAerodrome(T, true); // la liste ne propose que des terrains de la base
  else if (!ad.isCode(T)) return t; // un lieu qui n'est pas un code : tel que tapé (le test du champ : quatre signes ou une hélistation)
  const now = picked ? T : t;
  ad.known(T).then(ok => {
    ED.noteAerodrome(T, ok);
    // la réponse ne vaut que pour ce même texte, dans ce même atelier
    if (!ok || state() !== s || s.ed !== e || e.cadre[key] !== now || input.value.trim().toUpperCase() !== T) return;
    const name = ad.nameKnown(T);
    edCadreSet(s, key, typeof name === 'string' && name ? `${T} · ${name}` : T);
    putProp(input, 'value', T); // connu de la base : en majuscules
    edRefresh(s);
  });
  return now;
}

/** UN point de la base devient un lieu de la mission (le seul chemin de SOG-0480 le champ « Point de la base », SOG-0481 « + Point
 *  tournant » et « + Cible » avec un repère choisi sur la carte, « Ajouter comme point », SOG-0495 un nom tapé qui est un code de la
 *  base) : le lieu prend la POSITION de la base et le CODE comme nom. `at` : le rang d'une ligne qui existe (retouchée), sinon une ligne
 *  neuve de la sorte `kind` (ED.newPlace, « Annuler le geste » la défait) ; `{ code, lat, lon }` : le point de la base. → le rang du
 *  lieu, -1 sans lieu neuf possible (sorte pleine : une notification), et -1 sans rien changer si la position ou le code de la base n'est pas borné. */
function edPlaceFromBase(s, e, {
  kind = 'pt',
  at = -1,
  code,
  lat,
  lon,
  from = '',
  rec
}) {
  // garde de Sécurisation : la base est un fichier du dépôt, non fiable — position dans les limites, code court, sinon rien n'est écrit
  const bound = (v, max) => v !== null && v !== undefined && String(v).trim() !== '' && Number.isFinite(+v) && Math.abs(+v) <= max;
  const clean = String(code ?? '').trim().toUpperCase();
  // SOG-0506 (Sécurisation) : `rec`, le lieu de la base d'où vient la position, est obligatoire — une source locale (X-Plane, Eurocontrol,
  // Little Navmap, `local`) n'écrit jamais sa position dans la mission (EM.publishable, la garde de la carte)
  if (!EM.publishable(rec)) return -1;
  if (!bound(lat, 90) || !bound(lon, 180) || !/^[A-Z0-9][A-Z0-9 ./-]{0,23}$/.test(clean)) return -1;
  const num = v => String(+(+v).toFixed(5));
  let i = at;
  if (i < 0) {
    const made = ED.newPlace(edPlaces(e), kind, e.base, {
      lat,
      lon
    });
    if (!made) {
      s.ctx.notify?.(s.tt(EDTX.atPoseFull), 'warn');
      return -1;
    }
    edMapRemember(e);
    e.places = made.rows;
    i = made.at;
  } else edUndoClear(e); // une retouche de la fiche : « Annuler le geste » n'a plus rien à rendre
  const row = e.places[i];
  if (!row) return -1;
  Object.assign(row, {
    name: clean,
    lat: num(lat),
    lon: num(lon)
  });
  // les champs de la fiche ouverte disent ce que le lieu retient (un champ n'est réécrit que si sa valeur change)
  for (const f of ['name', 'lat', 'lon']) {
    const input = s.el.querySelector(`[data-plform="${i}"] input[data-f="${f}"]`);
    putProp(input, 'value', edNumShown(s, f, row[f]));
  }
  // SOG-0506 : la base vient de donner cette position à ce code — le lieu est verrouillé sans attendre de la redemander
  if (from) edPtSrcKnow(s, clean, edPos(row), from);
  edSrcPaint(s);
  return i;
}

/** SOG-0506 : les genres de points de la base que la fiche d'un lieu nomme (aerodb.coordsAll : aerodrome, navaid, point, vrp ; un repère
 *  de la carte dit « fix » pour un point du réseau). Tout autre genre : le code seul. */
const SRC_KINDS = Object.freeze({
  aerodrome: 'aerodrome',
  navaid: 'navaid',
  point: 'point',
  fix: 'point',
  vrp: 'vrp'
});

/** SOG-0506 : deux positions à moins de 1e-4 degré l'une de l'autre (la base est écrite à cinq décimales dans le lieu). */
const edSamePos = (a, b) => !!a && !!b && Math.abs(+a.lat - +b.lat) <= 1e-4 && Math.abs(+a.lon - +b.lon) <= 1e-4;

/** SOG-0506 : la clé du cache des sources des points (le code et la position du lieu). */
const edPtKey = (code, at) => `${code}@${(+at.lat).toFixed(4)},${(+at.lon).toFixed(4)}`;

/** SOG-0506 : retient que la base place `code` à `at` (genre `kind`) — le cache des sources des points, borné à 400 entrées (vidé au-delà). */
function edPtSrcKnow(s, code, at, kind) {
  if (!at) return;
  s.ptSrc ||= new Map();
  if (s.ptSrc.size >= 400) s.ptSrc.clear();
  s.ptSrc.set(edPtKey(code, at), {
    kind: Object.hasOwn(SRC_KINDS, kind) ? SRC_KINDS[kind] : ''
  });
}

/** SOG-0506 : la base place-t-elle le point `code` à la position `at` ? Demandé UNE fois par code et par position (aerodb.coordsAll, les
 *  homonymes du plus proche au plus lointain) : { kind } quand un lieu de ce code est à cette position, null sinon ou tant que la
 *  réponse n'est pas venue (à sa réponse, l'atelier est redessiné sur place). La base est un fichier du dépôt, non fiable : une
 *  position hors bornes ne compte pas. */
function edPtSrc(s, code, at) {
  const a = s.ctx.aerodb;
  if (!at || typeof a?.coordsAll !== 'function') return null;
  s.ptSrc ||= new Map();
  const k = edPtKey(code, at);
  if (!s.ptSrc.has(k)) {
    if (s.ptSrc.size >= 400) s.ptSrc.clear();
    s.ptSrc.set(k, undefined);
    Promise.resolve().then(() => a.coordsAll(code, {
      near: [+at.lat, +at.lon]
    })).catch(() => []).then(all => {
      // SOG-0506 (Sécurisation) : un lieu de source locale ne verrouille rien (EM.publishable)
      const hit = (Array.isArray(all) ? all : []).find(x => EM.publishable(x) && edPos(x.item) && edSamePos(x.item, at));
      const v = hit ? {
        kind: Object.hasOwn(SRC_KINDS, hit.kind) ? SRC_KINDS[hit.kind] : ''
      } : null;
      s.ptSrc.set(k, v);
      if (v && state() === s && s.ed) edRefresh(s);
    });
  }
  return s.ptSrc.get(k) || null;
}

/** SOG-0506 : la SOURCE d'un lieu — { code, kind } quand c'est un point nommé de la base À LA POSITION DE LA BASE, null sinon. La source
 *  n'est pas une clé du fichier : c'est le nom égal au code (un point tournant, une cible, un rendez-vous ; le code du terrain pour le
 *  départ et l'arrivée) et la position égale à celle que la base donne à ce code. Un tel lieu est verrouillé : ses champs de position
 *  en lecture seule, pas de poignée sur la carte. L'auteur le libère en effaçant le code : le lieu garde sa position, comme point libre
 *  (le geste de SOG-0495 : un nom tapé ne déplace pas un lieu situé). */
function edSrcOf(s, r) {
  const at = edPos(r);
  if (!r || !at) return null;
  if (r.kind === 'dep' || r.kind === 'arr') {
    const code = ED.adCodeOf(r.name),
      p = code ? adPosOf(s, code) : null;
    return p && edSamePos(p, at) ? {
      code,
      kind: 'aerodrome'
    } : null;
  }
  if (!['pt', 'target', 'rdv'].includes(r.kind)) return null;
  const code = String(r.name ?? '').trim();
  if (!/^[A-Z0-9][A-Z0-9./-]{1,23}$/.test(code)) return null; // le nom qu'edPlaceFromBase écrit : le code, en majuscules
  const v = edPtSrc(s, code, at);
  return v ? {
    code,
    kind: v.kind
  } : null;
}

/** SOG-0506 : ce que la fiche d'un lieu verrouillé dit de sa source (« Position de la base aéronautique : le terrain XTST —
 *  verrouillée. … ») ; '' sans source. */
function edSrcText(s, src) {
  if (!src) return '';
  const what = s.tt(EDTX[`plSrc_${src.kind}`] || EDTX.plSrc_plain, {
    code: src.code
  });
  return s.tt(EDTX.plSrc, {
    src: what
  });
}

/** SOG-0506 : la fiche ouverte d'un lieu dit SUR PLACE s'il est verrouillé (la frappe de son Nom, la réponse de la base) : ses champs de
 *  position en lecture seule ou non, la ligne de sa source ; rien n'est écrit qui ne change. */
function edSrcPaint(s) {
  const e = s.ed,
    i = e?.placeEdit,
    form = Number.isInteger(i) && i >= 0 ? s.el.querySelector(`[data-plform="${i}"]`) : null;
  if (!form) return;
  const src = edSrcOf(s, (e.places || [])[i]),
    line = form.querySelector('[data-plsrc]');
  for (const f of ['lat', 'lon']) putProp(form.querySelector(`input[data-f="${f}"]`), 'readOnly', !!src);
  put(line, edSrcText(s, src));
  putProp(line, 'hidden', !src);
}

/** SOG-0506 : le départ ou l'arrivée (`key`) que l'auteur vient de saisir au Cadre, quand c'est un terrain que la base connaît et que sa
 *  ligne des Lieux n'a pas de position : la position de la base y est ÉCRITE (elle part dans le fichier avec le code, et le lieu est
 *  verrouillé). Un terrain du fichier que l'auteur n'a pas retouché n'est pas réécrit (ouvrir une mission n'y change rien : la carte le
 *  place par la base, ED.endsAt). → vrai quand la position a été écrite. */
function edEndFill(s, e, key) {
  if (!e || key !== 'dep' && key !== 'arr' || String(e.cadre?.[key] ?? '') === String(ED.cadreOf(e.base)[key] ?? '')) return false;
  const rows = edPlaces(e),
    at = rows.findIndex(r => r?.kind === key),
    r = rows[at];
  if (!r || edPos(r) || edHid(e, at)) return false;
  const p = adPosOf(s, ED.adCodeOf(r.name));
  if (!p) return false;
  r.lat = String(+(+p.lat).toFixed(5));
  r.lon = String(+(+p.lon).toFixed(5));
  for (const f of ['lat', 'lon']) putProp(s.el.querySelector(`[data-plform="${at}"] input[data-f="${f}"]`), 'value', edNumShown(s, f, r[f]));
  return true;
}

/** SOG-0495, SOG-0506 : le nom d'un point tournant, d'une cible ou d'un rendez-vous venu d'être tapé (un « change ») ou choisi dans la
 *  liste est-il un point de la base ? Un mot seul est demandé à la base (aerodb.coordsAll, le plus proche d'abord) ; si elle connaît un
 *  lieu PUBLIABLE de ce code (EM.publishable : jamais une source locale), le lieu prend sa position et son code (edPlaceFromBase), et il
 *  est verrouillé. Décision de l'utilisateur (SOG-0506, « choisir un point nommé donne les coordonnées, mais les bloque ») : un lieu DÉJÀ
 *  placé ailleurs est DÉPLACÉ à la position de la base — une notification le dit, avec « Annuler » (edNameUndo : l'ancienne position et
 *  le nom d'avant). `pick` : le point choisi dans la liste du Nom ({ code, lat, lon } du champ commun, qui ne dit pas sa source) — seul
 *  CE lieu de la base, à cette position, est retenu ; `was` : le nom du lieu avant la frappe. Une seule demande à la fois par lieu (le
 *  « change » qui suit un choix ne la refait pas) ; rien n'est changé si le nom a changé entre-temps, si une demande plus récente l'a
 *  remplacée ou si la base ne connaît rien de publiable (un nom libre ne déplace rien). Un nom TAPÉ (sans `pick`) n'agit que si la base n'a
 *  qu'UN point publiable de ce code : avec des homonymes (relais, SOG-0506), rien ne bouge — un lieu placé reste où il est, un lieu sans
 *  position reste « à placer » — et la liste du champ commun les propose ; le CHOIX d'un point dans la liste déplace et verrouille. */
function edNameBase(s, e, i, {
  pick = null,
  was
} = {}) {
  const row = e.places?.[i],
    word = String(row?.name || '').trim().toUpperCase(),
    a = s.ctx.aerodb;
  if (!row || !['pt', 'target', 'rdv'].includes(row.kind) || !/^\S{2,24}$/.test(word) || typeof a?.coordsAll !== 'function') return;
  const at = pick ? edPos(pick) : null;
  if (pick && (!at || String(pick.code ?? '').trim().toUpperCase() !== word)) return;
  const near = at || edPtNear(s),
    key = `${row.id}|${word}|${at ? `${at.lat},${at.lon}` : ''}`,
    asks = e.nameAsks ||= new Map(),
    name = typeof was === 'string' ? was : String(row.name ?? '');
  if (asks.get(i) === key) return; // la même demande est en cours (le « change » qui suit un choix de la liste)
  asks.set(i, key);
  Promise.resolve().then(() => a.coordsAll(word, near ? {
    near: [near.lat, near.lon]
  } : {})).catch(() => []).then(all => {
    if (asks.get(i) !== key) return; // une demande plus récente pour ce lieu
    asks.delete(i);
    // SOG-0506 (Sécurisation) : le premier lieu publiable, borné (et, pour un choix de la liste, celui-là même)
    const pubs = (Array.isArray(all) ? all : []).filter(x => EM.publishable(x) && edPos(x.item)),
      hit = pubs.find(x => !at || edSamePos(x.item, at));
    // SOG-0506 (relais) : un nom TAPÉ ne déplace ni ne verrouille que si la base n'a qu'UN point publiable de ce code ; avec des homonymes
    // (positions distinctes) rien ne bouge et la liste du champ commun les propose : seul un CHOIX de la liste (`at`) tranche
    if (!at && hit && pubs.some(x => !edSamePos(x.item, hit.item))) return;
    const now = state() === s && s.ed === e ? e.places?.[i] : null;
    if (!hit || !now || now.id !== row.id || String(now.name || '').trim().toUpperCase() !== word) return;
    const from = edPos(now),
      to = edPos(hit.item);
    if (from && edSamePos(from, to) && now.name === word) return; // déjà là, sous son code (le « change » après un choix)
    const before = {
      name,
      lat: now.lat,
      lon: now.lon
    };
    const done = edPlaceFromBase(s, e, {
      at: i,
      code: word,
      lat: to.lat,
      lon: to.lon,
      from: hit.kind, // SOG-0506 : le genre du point dans la base, pour nommer la source
      rec: hit
    });
    if (done >= 0 && from && !edSamePos(from, to)) s.ctx.notify?.(s.tt(EDTX.plMoved, {
      name: edPlaceName(now)
    }), 'info', {
      key: 'missions-moved',
      ms: 10000,
      action: {
        label: s.tt(EDTX.plMovedUndo),
        run: () => edNameUndo(s, e, now, before, to)
      }
    });
    edRefresh(s);
  });
}

/** SOG-0506 : « Annuler » de la notification d'un lieu déplacé à la position de la base — le lieu `row` reprend sa position et son nom
 *  d'avant (`before` : { name, lat, lon }, les champs tels qu'ils étaient) ; il redevient libre si ce nom n'est pas un code de la base à
 *  cette position (edSrcOf). Rien n'est fait si l'atelier a changé, si le lieu n'est plus dans les Lieux ou s'il a été retouché depuis
 *  (une autre position que celle de la base `to`). */
function edNameUndo(s, e, row, before, to) {
  const i = state() === s && s.ed === e ? (e.places || []).indexOf(row) : -1;
  if (i < 0 || !edSamePos(edPos(row), to)) return;
  edUndoClear(e); // une retouche de la fiche : « Annuler le geste » n'a plus rien à rendre
  Object.assign(row, {
    name: before.name,
    lat: before.lat,
    lon: before.lon
  });
  for (const f of ['name', 'lat', 'lon']) putProp(s.el.querySelector(`[data-plform="${i}"] input[data-f="${f}"]`), 'value', edNumShown(s, f, row[f]));
  edRefresh(s);
}

/** Le Nom d'un lieu qui peut être un point de la base vient d'être retouché (SOG-0480, le champ commun ayant déjà la main) : un CHOIX
 *  de la liste donne au lieu le code (son nom) et la position de la base (positionOf) — SOG-0506 : par edNameBase, qui fait confirmer
 *  par la base que ce point est publiable (la liste du champ commun ne dit pas sa source) et déplace un lieu déjà placé ; un terrain
 *  choisi n'a pas de position dans la liste, sa position est demandée comme à un code tapé (edNameBase). Un texte libre reste tel quel et
 *  rien n'est écrit tant qu'aucun point n'est choisi ; le « change » qui suit un choix ne refait rien (la même demande, ou le lieu déjà
 *  là). */
function edPlName(s, e, ev, i) {
  const pt = edAdPt(s),
    row = e.places?.[i];
  pt.onInput(ev);
  if (!pt.isPicking() || !row || !['pt', 'target', 'rdv'].includes(row.kind)) return;
  edNameBase(s, e, i, {
    pick: pt.positionOf('edplname'),
    was: edNameWas(e, row)
  });
}

/** SOG-0506 : le nom qu'avait le lieu `row` avant la frappe en cours dans son Nom (gardé à la première touche, edInput), puis oublié —
 *  ce que « Annuler » d'un déplacement lui rend ; undefined sans frappe gardée pour ce lieu. */
function edNameWas(e, row) {
  const w = e.nameWas;
  e.nameWas = null;
  return w && w.row === row ? w.name : undefined;
}

/** Un champ du Cadre retenu : la valeur (`key` : dep, arr, family…), le titre proposé d'une liaison qui suit les deux bouts, et la ligne
 *  des Lieux d'un départ ou d'une arrivée retouchés. */
function edCadreSet(s, key, value) {
  const e = s.ed,
    auto = ED.liaison(e.cadre.family) && (!e.cadre.title || e.cadre.title === ED.liaisonTitle(e.cadre.dep, e.cadre.arr));
  e.cadre[key] = value;
  // une liaison : tant que le titre est celui que proposent les deux bouts (ou vide), il les suit (« LFPO → LFRS »)
  if (auto && (key === 'dep' || key === 'arr' || key === 'family')) {
    e.cadre.title = ED.liaisonTitle(e.cadre.dep, e.cadre.arr);
    const t = s.el.querySelector('input[data-k=edtitle]');
    putProp(t, 'value', e.cadre.title);
  }
  // un départ ou une arrivée retouchés au Cadre : leur ligne des Lieux suit (sa position ne reste que si le code OACI ne change pas)
  if ((key === 'dep' || key === 'arr') && e.places) {
    const fresh = ED.placesOf(ED.withCadre(e.base, e.cadre)).find(r => r.kind === key),
      at = e.places.findIndex(r => r.kind === key);
    if (at >= 0) e.places = fresh ? e.places.map((r, i) => i === at ? fresh : r) : e.mode === 'new' ? ED.withEnds(e.places.filter((_, i) =>
      i !== at)) : e.places.filter((_, i) => i !== at); // une mission neuve garde son Départ et son Arrivée (vides)
    else if (fresh) e.places = [fresh, ...e.places];
  }
  if (key === 'dep' || key === 'arr') edEndFill(s, e, key); // SOG-0506 : un terrain que la base connaît prend sa position
}

/** Après chaque dessin de la page (module.js l'appelle à la fin de son dessin, et au démontage avec null) : dans l'atelier, la carte
 *  du socle est reposée dans l'emplacement neuf ; hors de l'atelier, elle est retirée avec son contexte WebGL. Les conditions du
 *  propriétaire de module.js (Features SOG, 18 nov. 2026), puisque cet appel est sur le chemin de chaque dessin : il ne lève JAMAIS
 *  (une erreur de la carte ne casse pas le dessin de la page) ; hors de l'atelier il ne fait rien — sans carte en vie, EM.stop() rend
 *  aussitôt, sans toucher la page ni rien charger (MapLibre n'est chargé qu'à l'ouverture de l'atelier) ; appelé deux fois, il est sans
 *  effet la seconde. */
export function edAfter(s) {
  try {
    edSkelNoteCheck(s); // SOG-0664 : la note du squelette part à la première retouche
    if (!s) { // au démontage : la carte en vie, quelle qu'elle soit, et le champ de terrain (SOG-0465) ; le brouillon, une dernière fois
      const live = DRAFT_LIVE;
      DRAFT_LIVE = null;
      if (live?.ed) {
        const dirty = edDirty(live.ed);
        // SOG-0607 : la mission en cours survit au départ du module (la mémoire de CETTE page, jamais le stockage) : le retour sur Missions la
        // rouvre — seulement quand elle a changé ET que le stockage a refusé son brouillon (le cas où le cadre n'a rien demandé et où le
        // travail serait perdu) ; un atelier intact, ou quitté sur « Quitter sans enregistrer », n'a pas à revenir
        if (dirty && live.ed.draftRefused) KEPT_ED = live.ed;
        else edMemDone(live.ed); // SOG-0607 : la séance part avec le module, elle n'est plus en mémoire
        // le cadre a laissé partir un atelier changé (son brouillon le garde, edDeclare) : une seule notification, une fois l'écrit CONFIRMÉ
        if (edDraftLast(live, live.ed) && dirty) edDraftSaid(live, live.ed);
      }
      edAdStop();
      kwStop(); // SOG-0508 : la fenêtre des briques, posée hors du module
      return EM.stop();
    }
    // hors de l'atelier : la carte de l'ATELIER seulement — celle d'un bloc en lecture (mission_map.js : le Brief, la liseuse) reste
    // SOG-0607 : le retour sur Missions rouvre l'atelier laissé par le démontage — la MÊME séance, rien de rouvert à neuf
    if (!s.ed && KEPT_ED) {
      const e = KEPT_ED;
      KEPT_ED = null;
      clearTimeout(e.draftTimer); // l'attente d'avant le départ parlait de l'ancien écran
      e.draftTimer = 0;
      s.ed = e;
      edDeclare(s);
      edCatalog(s);
      draw(s); // ce dessin rappelle edAfter(s), cette fois avec s.ed : la carte et le reste reviennent comme à un dessin ordinaire
      return edDraftKeep(s, e); // et UN écrit du brouillon est retenté (SOG-0607 : un refus d'avant le départ n'arrête jamais les essais)
    }
    if (!s.ed) {
      edAdStop();
      kwStop();
      return EM.editing() ? EM.stop() : undefined;
    }
    if (KEPT_ED && KEPT_ED !== s.ed) edMemDone(KEPT_ED); // SOG-0607 : la séance gardée d'avant ne revient plus, son signe part
    KEPT_ED = null; // un atelier ouvert à neuf : celui d'avant n'a plus lieu de revenir
    // lot 3 : les flèches du bloc du cadre ; lot 7b : la poignée du glisser (UN écouteur délégué sur la racine du module, par séance) ; `edges` : la sonde du bloc suffit
    // (la rangée d'onglets collante et le pied de l'atelier sont fixed / sticky : le bloc commence le défilement SOUS eux) ; un clic sur une poignée ne choisit jamais la ligne
    if (!s.edReorderOff) {
      s.el.addEventListener('click', edHandleClick, true);
      s.edReorderOff = RO.bind(s.el, {
        onMove: m => edReorder(s, m),
        onDrop: m => edReorderDrop(s, m)
      });
    }
    kwSync(s); // SOG-0508 : la fenêtre des briques suit l'état (ouverte, fermée, son contenu)
    edDraftSoon(s); // SOG-0486 : ce que ce dessin montre est gardé sur l'appareil (au plus un écrit par seconde)
    edAd(s).paint(); // SOG-0465 : les lignes de nom sous Départ et Arrivée
    edMapShow(s);
    edProfile(s); // SOG-0464 : le canvas du profil est neuf à chaque dessin de l'écran
    edPlShow(s); // SOG-0472 : la liste des Lieux reprend sa place, la ligne choisie en vue
  } catch {
    /* la carte ne casse jamais le dessin : l'écran garde son croquis */
  }
}

/** « À compléter » : les points à compléter, nommés (jamais bloquants) — la liste que le bouton du pied ouvre : ceux du départ, puis
 *  une ligne par tiroir (SOG-0445). */
function edTodoHtml(s, doc) {
  const names = edNames(),
    todo = edTodos(s.ed, doc),
    drawers = s.ed.veil ? [] : edDrawerTodo(s, doc), // SOG-0459 : rien d'un tiroir dans l'atelier voilé
    go = text => `<button type="button" class="f-linkbtn ms-todogo" data-do="edtodogo">${esc(text)}</button>`, // lot 6 : le point mène à SA place
    lines = [...todo.map(t => `<li data-todo="${t.key}">${go(`${todoWhere(s, names, t)} — ${lowerFirst(todoText(s.tt, t) || s.tt(TX[`todo_${t.key}`]))}`)}</li>`), ...drawers.map(t => `<li data-dtodo="${esc(t.name)}" data-dkey="${esc(t.key)}">${go(dashed(t.text))}</li>`)];
  // lot 7a : 8 points ou moins, tous ; au-delà, les 7 premiers puis une rangée « Voir les n autres » (jamais « Voir 1 autre ») qui déplie le reste
  const all = lines.length <= 8 || s.ed.todoAll,
    more = all ? '' : `<li class="ms-todomore"><button type="button" class="ms-todofold" data-do="edtodomore" aria-expanded="false"><span aria-hidden="true">▸</span><span class="ms-todofoldtext">${esc(s.tt(EDTX.atTodoMore, { n: lines.length - 7 }))}</span></button></li>`;
  return lines.length ? `<ul class="ms-lines">${(all ? lines : lines.slice(0, 7)).join('')}${more}</ul>` : `<p>${esc(s.tt(TX.edNothing))}</p>`;
}

/** Où mène un point de « À compléter » (lot 6) : { tab, step?, sel?, group?, line?, focus? } ; null si rien ne le dit. */
function edTodoTarget(s, li) {
  const e = s.ed,
    doc = edDoc(e);
  if (li.dataset.dtodo !== undefined) { // un tiroir : la ligne du tiroir, le groupe concerné, le champ quand il y en a un
    const x = (MS.readMission(doc)?.drawers || []).find(d => String(d.rank) === li.dataset.dtodo),
      key = li.dataset.dkey;
    if (!x) return null;
    return {
      tab: 'itin',
      sel: x.id,
      group: ['noMessage', 'noBrief'].includes(key) ? 'texts' : 'key',
      focus: {
        noFallback: '[data-drawer] [data-f=fallback]',
        noMessage: '[data-drawer] textarea[data-f=message]',
        noBrief: '[data-drawer] textarea[data-f=brief]'
      } [key] || ''
    };
  }
  const t = edTodos(e, doc).find(x => x.key === li.dataset.todo);
  if (!t) return null;
  const end = k => ({
    tab: 'itin',
    line: `[data-atflow] [data-at="${k}"] [data-do=edplace]`,
    focus: `[data-plform] input[data-k=ed${k}]`
  });
  if (t.key === 'dep' || t.key === 'origin') return end('dep'); // le Départ : sa ligne, son champ commun
  if (t.key === 'arr' || t.key === 'destination') return end('arr');
  if (t.key === 'unplaced') { // un lieu « à placer » : sa ligne, sa fiche
    const i = edPlaces(e).findIndex(p => !['dep', 'arr'].includes(p.kind) && !p.poly && (p.lat === '' || p.lon === ''));
    return i < 0 ? {
      tab: 'itin'
    } : {
      tab: 'itin',
      line: `[data-atflow] [data-do=edplace][data-i="${i}"]`,
      focus: '[data-plform] input[data-f=lat]'
    };
  }
  if (t.step === 'places') return {
    tab: 'itin'
  };
  const own = {
    title: 'input[data-k=edtitle]',
    theatre: '[data-k=edth]',
    aircraft: '[data-k=edac]'
  } [t.key];
  return {
    tab: 'mission',
    step: t.step,
    focus: `[data-steps] [data-grp="${t.step}"] ${own || 'input, select, textarea, button:not([data-do=edstep])'}`
  };
}

/** Le bouton « À compléter (n) » du pied : son compte (les points du départ et les tiroirs qui en ont), et sur un module large le
 *  premier point. */
function edTodoBtnHtml(s, doc) {
  const todo = edTodos(s.ed, doc),
    drawers = s.ed.veil ? [] : edDrawerTodo(s, doc),
    count = todo.length + drawers.length,
    label = esc(s.tt(EDTX.atTodo, {
      n: count
    }));
  return `${count ? `<span class="ms-attodowarn">${label}</span>` : label}`;
}

/** Le texte d'un point après « — » : sans majuscule (« L'objet » aussi), sauf devant un code (« XTST » reste tel quel). */
const lowerFirst = x => /^\p{Lu}['’]?\p{Ll}/u.test(x) ? x[0].toLowerCase() + x.slice(1) : x;

/** « Tiroir 4 : clé sans heure de repli » → « Tiroir 4 — clé sans heure de repli » : la même forme « place — point » que les autres points (le texte source ne change pas). */
const dashed = x => String(x).replace(/\s*:\s+/, ' — ');

/** Où se complète un point de « À compléter » : le Cadre, l'étape ; le départ et l'arrivée se complètent dans LEUR LIGNE de l'itinéraire (lot 5 : ils ne sont plus des champs du Cadre) — le point la nomme. */
const todoWhere = (s, names, t) => t.step === 'places' && !['origin', 'destination'].includes(t.key) ? s.tt(String(t.key).startsWith(
    'uncited_') ? EDTX.atOut : EDTX.atItin) : t.key === 'origin' ? s.tt(EDTX.itNewDep) : t.key === 'destination' ? s.tt(EDTX.itNewArr) : s
  .tt(names[t
    .step]);

/** Les tiroirs de la séance en lignes (editor_drawers.js) : celles déjà retouchées, sinon celles du fichier. */
const edDrawers = e => e.drawers || DR.drawerRowsOf(e.base);

/** La ligne du tiroir choisi, prête à être retouchée (les lignes de la séance sont créées à la première retouche : choisir un tiroir
 *  sans rien y changer n'écrit rien). → la ligne, ou null. */
function edDrawerRow(e) {
  return edDrawerRowOf(e, e.sel);
}

/** La ligne du tiroir d'identifiant `id` (comme edDrawerRow : les lignes de la séance naissent à la première retouche). → la ligne, ou null. */
function edDrawerRowOf(e, id) {
  if (!e.drawers) e.drawers = DR.drawerRowsOf(e.base).map(r => structuredClone(r)); // une copie entière : les règles et leurs étapes aussi
  return e.drawers.find(r => r.id === id) || null;
}

/** Le rang, dans sa route, du lieu de la ligne choisie de l'itinéraire (e.itAt : « start:2 » ou « drawer:B:1 ») ; -1 quand la ligne choisie n'est pas
 *  de la route (ou de la suite du tiroir `where`) demandée. */
function edItN(e, where) {
  const m = String(e.itAt || '').split(':');
  return where === 'start' && m[0] === 'start' && /^\d+$/.test(m[1] || '') ? +m[1] : m[0] === 'drawer' && m[1] === where && /^\d+$/.test(m[
    2] || '') ? +m[2] : -1;
}

/** La clé d'un tiroir dite en clair (`trigger`, que la V2 imprime sur le pli scellé : le pilote la lit AVANT l'ouverture) — des mots
 *  qui ne nomment ni la zone ni l'objet ; l'heure garde la forme de la V2 (« 10 min après PT1 »). */
function edSaid(s, r) {
  if (r.key === 'time') {
    const p = !r.point || r.point.toUpperCase() === 'ORIGIN' ? s.tt(EDTX.dwAtTakeoff) : r.point,
      n = /^\d+(\.\d+)?$/.test(String(r.delay).trim()) ? +r.delay : 0;
    return n > 0 ? s.tt(EDTX.dwSaid_time, {
      n,
      p
    }) : s.tt(EDTX.dwSaid_time0, {
      p
    });
  }
  return s.tt(EDTX[`dwSaid_${r.key}`] || EDTX.dwSaid_hand);
}

/** Ce que les tiroirs ont « à compléter », une ligne par tiroir : [{ name (le rang), text }]. */
function edDrawerTodo(s, doc) {
  const by = new Map(),
    firstKey = new Map(); // la première chose qui manque d'un tiroir : là où le point de « À compléter » mène
  for (const t of edDrawersTodo(doc))
    if (!firstKey.has(t.name)) firstKey.set(t.name, t.key);
  for (const t of edDrawersTodo(doc)) by.set(t.name, [...(by.get(t.name) || []), s.tt(EDTX[`dwTodo_${t.key}`] || EDTX.dwTodo_keyUnread, {
    what: edMissText(s, t.what)
  })]);
  return [...by].map(([name, what]) => ({
    name,
    key: firstKey.get(name),
    text: s.tt(EDTX.dwTodoOf, {
      name,
      what: what.join(', ')
    })
  }));
}

/** Le libellé d'un champ d'une règle (SOG-0500) : celui que la fiche lui donne. */
const RULE_LABEL = Object.freeze({
  at: 'dwMiss_at',
  radiusM: 'dwRadiusM',
  radiusNm: 'dwArrRadius',
  duration: 'dwDuration',
  gap: 'dwGap',
  tol: 'dwTol',
  speed: 'dwArrSpeed',
  hMin: 'dwHMin',
  hMax: 'dwHMax',
  hOrder: 'dwMiss_hOrder',
  confirmation: 'dwStepConfirm',
  kind: 'dwStepKind',
  steps: 'dwMiss_steps',
  event: 'dwMiss_event',
  heading: 'dwRefillHeading', // SOG-0521 : le cap d'accostage d'un ravitaillement et sa tolérance
  headTol: 'dwRefillTol'
});
/** Les champs d'une règle qui se saisissent au clavier (un nombre, le nom d'une étape, son mot de confirmation ; le cap d'un
 *  ravitaillement et sa tolérance). */
const RULE_TYPED = new Set(['radiusM', 'radiusNm', 'duration', 'gap', 'speed', 'tol', 'hMin', 'hMax', 'label', 'confirmation', 'heading',
  'headTol'
]);

/** Ce qui manque à une condition (DR.condMissing), dit par les libellés de la fiche (« étape 2 : Durée (s) ») ; '' sans rien. */
function edMissText(s, what) {
  const one = k => {
    const m = /^(\d+)\.(\w+)$/.exec(k),
      l = m ? one(m[2]) : RULE_LABEL[k] ? s.tt(EDTX[RULE_LABEL[k]]) : '';
    return m && l ? s.tt(EDTX.dwMissStep, {
      n: m[1],
      what: l
    }) : l;
  };
  return (Array.isArray(what) ? what : []).map(one).filter(Boolean).join(', ');
}

/** Les étapes d'une suite (SOG-0500) : une seule ouverte à la fois (s.ed.stepOpen ; la première par défaut) — sa sorte (un
 *  stationnaire, un poser, un survol), son nom, les champs de sa règle (edRuleHtml), son mot de confirmation, « Retirer l'étape » ; les
 *  autres en une ligne (son rang, sa sorte, son nom, son lieu), touchée elle s'ouvre ; « ＋ Étape » jusqu'à la borne du lecteur
 *  (MS.DRAWER_BOUNDS.steps). */
function edStepsHtml(s, r, opts) {
  const steps = Array.isArray(r.steps) ? r.steps : [],
    open = Math.min(Number.isInteger(s.ed.stepOpen) ? s.ed.stepOpen : 0, steps.length - 1),
    kind = st => s.tt(EDTX[`dwKey_${st.kind}`] || EDTX.dwKey_hover),
    card = (st, n) => `<div class="ms-dwstep" data-step="${n + 1}" data-open="1"><h4 class="ms-dwstephead">${esc(s.tt(EDTX.dwStep, { n: n + 1 }))}</h4><label class="f-field"><span>${esc(s.tt(EDTX.dwStepKind))}</span><select data-k="eddr" data-f="step.kind" data-n="${n}">${DR.HOLDS.map(k => `<option value="${k}"${k === st.kind ? ' selected' : ''}>${esc(s.tt(EDTX[`dwKey_${k}`]))}</option>`).join('')}</select></label>
      <label class="f-field"><span>${esc(s.tt(EDTX.dwStepLabel))}</span><input data-k="eddr" data-f="step.label" data-n="${n}" value="${esc(st.label || '')}" maxlength="120" autocomplete="off"></label>
      ${edRuleHtml(s, st, st.kind, 'step', n, opts)}
      ${st.kind === 'landing' ? '' : `<label class="f-field"><span>${esc(s.tt(EDTX.dwStepConfirm))}</span><input data-k="eddr" data-f="step.confirmation" data-n="${n}" value="${esc(st.confirmation || '')}" maxlength="24" autocomplete="off"></label>`}
      <button type="button" class="f-linkbtn" data-do="eddrstepdel" data-n="${n}">${esc(s.tt(EDTX.dwStepDel))}</button></div>`,
    line = (st, n) => `<button type="button" class="f-item ms-dwstep" data-do="eddrstep" data-n="${n}" data-step="${n + 1}"><b>${esc(s.tt(EDTX.dwStep, { n: n + 1 }))}</b><span class="f-muted">${esc([kind(st), st.label, opts.now(st.point || st.object || '')].filter(Boolean).join(' · '))}</span></button>`;
  return `<div class="f-field ms-dwsteps" data-dwsteps><span>${esc(s.tt(EDTX.dwSteps))}</span>${steps.map((st, n) => n === open ? card(st, n) : line(st, n)).join('')}${steps.length < MS.DRAWER_BOUNDS.steps ? `<button type="button" class="f-linkbtn" data-do="eddrstepadd">${esc(s.tt(EDTX.dwStepAdd))}</button>` : ''}</div>`;
}

/** D'où vient le message qu'un tiroir attend (SOG-0500) : le tiroir de la mission qui l'envoie à son ouverture (son rang), sinon un
 *  autre équipage. */
function edEventFrom(s, rows, r) {
  const want = String(r.event ?? '').trim(),
    n = want ? rows.findIndex(x => x.id !== r.id && String(x.emit ?? '').trim() === want) : -1;
  return n >= 0 ? s.tt(EDTX.dwEventFrom, {
    n: n + 1
  }) : s.tt(EDTX.dwEventOther);
}

/** Le message qu'un tiroir attend (SOG-0500) : son identifiant (les messages qu'envoient les autres tiroirs de la mission sont
 *  proposés), et d'où il vient (edEventFrom, suivi à la frappe). */
function edEventHtml(s, rows, r) {
  const ids = [...new Set(rows.filter(x => x.id !== r.id && x.emit).map(x => x.emit))];
  return `<label class="f-field"><span>${esc(s.tt(EDTX.dwEvent))}</span><input data-k="eddr" data-f="event" value="${esc(r.event || '')}" maxlength="80" autocomplete="off" list="ms-dwevents"></label><datalist id="ms-dwevents">${ids.map(x => `<option value="${esc(x)}"></option>`).join('')}</datalist><p class="f-muted" data-dwemitter>${esc(edEventFrom(s, rows, r))}</p>`;
}

/** Le message qu'un tiroir envoie en s'ouvrant (`emit_event`, SOG-0500) : son identifiant seul se saisit. Les destinataires ne se saisissent
 *  plus (l'ergonome tranche ce que contient `to` : indicatif, rôle ou « all ») : l'atelier écrit `to: ['all']` ; ceux qu'un fichier porte déjà
 *  sont gardés tels quels et dits (jamais réécrits tant que l'auteur n'y touche pas). */
function edEmitHtml(s, r) {
  const to = String(r.emitTo || '').trim(),
    line = !to || to.toLowerCase() === 'all' ? s.tt(EDTX.dwEmitAll) : s.tt(EDTX.dwEmitKept, {
      to
    });
  return `<div data-dwemit><label class="f-field"><span>${esc(s.tt(EDTX.dwEmit))}</span><input data-k="eddr" data-f="emit" value="${esc(r.emit || '')}" maxlength="80" autocomplete="off"></label><p class="f-muted" data-dwemitto>${esc(line)}</p></div>`;
}

/** La ligne qui dit de quoi un poser est jugé en vol, au lieu d'un rayon à saisir (SOG-0507) : « Jugé par paliers : partiel 0,5 NM · réussi
 *  0,2 NM · parfait 0,1 NM · excellent 0,05 NM » pour un point ou un objet, « Jugé à 1 NM du terrain » quand il vise le départ ou l'arrivée.
 *  Les chiffres sont lus de drawers.js (DR.precisionTiers, DR.toleranceNm), jamais écrits ici. */
function edJudgedLine(s, rule) {
  const word = {
    excellent: EDTX.dwTier_excellent,
    parfait: EDTX.dwTier_parfait,
    'réussi': EDTX.dwTier_reussi,
    partiel: EDTX.dwTier_partiel
  };
  if (DR.landingJudge(rule) === 'field') return `<p class="f-muted" data-dwjudged="field">${esc(s.tt(EDTX.dwJudgedField, { nm: dec(s, DR.toleranceNm().field) }))}</p>`;
  const tiers = DR.precisionTiers().map(t => s.tt(EDTX.dwTierItem, {
    tier: s.tt(word[t.tier]),
    nm: dec(s, t.nm)
  })).join(' · ');
  return `<p class="f-muted" data-dwjudged="tiers">${esc(s.tt(EDTX.dwJudgedTiers, { tiers }))}</p>`;
}

/** Les champs d'une règle de maintien ou de survol (SOG-0500) : son lieu — un point de la mission OU un objet suivi (deux listes : en
 *  choisir un vide l'autre ; la valeur du fichier y figure toujours, suivie d'un « ? » quand elle ne désigne plus rien) —, puis les
 *  nombres que sa sorte lit (DR.RULE_USE), deux par rangée, et pour un survol la confirmation du pilote. `pre` : 'rule' (la condition
 *  du tiroir) ou 'step' (une étape d'une suite ; `n` son rang). Un atterrissage, un survol et un stationnaire ne proposent que les objets IMMOBILES (`still`). Tout texte
 *  du fichier passe par esc(). */
function edRuleHtml(s, rule, kind, pre, n, {
  points,
  objects,
  still,
  now
}) {
  let wide =
    false; // un objet mobile et sa mention : le lieu passe seul sur sa rangée (un téléphone ne tient pas le nom et la mention en demi-rangée)
  const use = DR.RULE_USE[kind] || [],
    at = n === null ? '' : ` data-n="${n}"`,
    num = (f, text) => use.includes(f) ? `<label class="f-field"><span>${esc((kind === 'landing' || kind === 'hover') && f === 'gap' ? s.tt(EDTX.dwGapMin, { min: DR.landingGapMin() }) : s.tt(text))}</span><input data-k="eddr" data-f="${pre}.${f}"${at} value="${esc(rule[f] ?? '')}" inputmode="decimal" maxlength="8" autocomplete="off"></label>` : '',
    pick = (f, text, options) => {
      const cur = now(rule[f] || '') || '',
        // la valeur du fichier ne figure pas dans la liste : un objet MOBILE (la liste des objets immobiles ne l'offre pas) dit « s'ouvre au geste ou à l'heure de repli »,
        // toute autre valeur « ? » (elle ne désigne plus rien) ; la valeur du fichier n'est pas réécrite
        gone = cur && !options.some(o => o[0].toUpperCase() === cur.toUpperCase()),
        moving = gone && f === 'object' ? objects.find(o => o[0].toUpperCase() === cur.toUpperCase()) : null,
        all = (wide = wide || !!moving, gone) ? [...options, moving ? [cur, `${moving[1]} (${s.tt(EDTX.dwNotJudged)})`] : [cur, `${cur} ?`]] : options;
      return `<label class="f-field"><span>${esc(s.tt(text))}</span><select data-k="eddr" data-f="${pre}.${f}"${at}><option value="">${esc(s.tt(EDTX.dwChoose))}</option>${all.map(o => `<option value="${esc(o[0])}"${o[0].toUpperCase() === cur.toUpperCase() ? ' selected' : ''}>${esc(o[1])}</option>`).join('')}</select></label>`;
    },
    row = (...cells) => cells.some(Boolean) ? `<div class="f-row">${cells.join('')}</div>` : '',
    place = list => {
      const a = pick('point', EDTX.dwRulePoint, points),
        b = pick('object', EDTX.dwRuleObject, list);
      return wide ? row(a) + row(b) : row(a, b);
    };
  return `<div class="ms-dwrule" data-dwrule="${pre}"${at} data-rulekind="${esc(kind)}">${place(kind === 'landing' || kind === 'overflight' || kind === 'hover' ? still : objects)}${row(num('radiusM', EDTX.dwRadiusM), num('radiusNm', EDTX.dwArrRadius), num('duration', EDTX.dwDuration))}${row(num('gap', EDTX.dwGap), num('tol', EDTX.dwTol), num('speed', EDTX.dwArrSpeed))}${row(num('hMin', EDTX.dwHMin), num('hMax', EDTX.dwHMax))}${kind === 'landing' ? edJudgedLine(s, rule) : ''}${use.includes('confirm') ? `<label class="ms-plcheck"><input type="checkbox" data-k="eddr" data-f="${pre}.confirm"${at}${rule.confirm !== false ? ' checked' : ''}><span>${esc(s.tt(EDTX.dwConfirm))}</span></label>` : ''}</div>`;
}

/** La durée minimale d'un ravitaillement, en minutes pour son champ : les secondes de la ligne divisées par 60 (deux décimales au plus) ;
 *  un texte qui n'est pas un nombre est rendu tel quel (« À compléter » le dit). */
function refillMin(v) {
  const t = String(v ?? '').trim();
  return /^\d+(\.\d+)?$/.test(t) ? String(Math.round(+t / 60 * 100) / 100) : t;
}

/** La règle d'un ravitaillement en retardant dite en une ligne (SOG-0521) : « Se poser, s'arrêter à 15 m de la station, 5 min au moins,
 *  puis repartir » — avec « , au cap 270° ± 15° » quand un cap est saisi, sans « puis repartir » quand le fichier ne l'exige pas. Un nombre
 *  vide ou hors de ses bornes (DR.ruleBounds, celles du lecteur) est dit par le paramètre du lecteur (MS.REFILL_RULE) : la ligne dit ce
 *  que le pilote devra faire, « À compléter » dit ce qui est à reprendre. */
function edRefillLine(s, rule) {
  const R = MS.REFILL_RULE,
    r = rule && typeof rule === 'object' ? rule : DR.blankRule(),
    num = (f, dflt) => {
      const t = String(r[f] ?? '').trim(),
        [lo, hi] = DR.ruleBounds('refill', f);
      return /^\d+(\.\d+)?$/.test(t) && +t >= lo && +t <= hi ? +t : dflt;
    },
    hdg = num('heading', null);
  return s.tt(r.depart === false ? EDTX.dwRefillStay : EDTX.dwRefillRule, {
    r: dec(s, num('radiusM', R.radiusM)),
    min: dec(s, Math.round(num('duration', R.durationSec) / 60 * 10) / 10),
    hdg: hdg === null ? '' : s.tt(EDTX.dwRefillHdg, {
      hdg: dec(s, hdg),
      tol: dec(s, num('headTol', R.headingTolDeg))
    })
  });
}

/** La fiche d'un ravitaillement en retardant (SOG-0521) : la station — une liste des SEULS objets de genre refill des Lieux (la valeur
 *  du fichier y figure toujours, suivie d'un « ? » quand elle n'en désigne plus une ; sans station, la fiche le dit et mène aux Lieux) —,
 *  la durée minimale en MINUTES (écrite en secondes) et le cap d'accostage, facultatif ; le rayon, l'écart, la tolérance de cap et la
 *  vitesse ne se montrent que lorsque la ligne les porte (le fichier les écrit : vides, le lecteur prend MS.REFILL_RULE) ; puis la règle
 *  en une ligne (edRefillLine). Tout texte du fichier passe par esc(). */
function edRefillHtml(s, rule, places, now) {
  const r = rule && typeof rule === 'object' ? rule : DR.blankRule(),
    stations = places.filter(p => p.id && p.kind === 'object' && p.okind === 'refill').map(p => [p.id, [p.id, p.name].filter(Boolean).join(
      ' · ')]),
    cur = now(r.object || '') || '',
    all = cur && !stations.some(o => o[0].toUpperCase() === cur.toUpperCase()) ? [...stations, [cur, `${cur} ?`]] : stations,
    field = (f, text, v, mode = 'decimal', hint = '') => `<label class="f-field"><span>${esc(s.tt(text))}</span><input data-k="eddr" data-f="rule.${f}" value="${esc(v ?? '')}" inputmode="${mode}" maxlength="8" autocomplete="off"${hint ? ` placeholder="${esc(hint)}"` : ''}></label>`,
    extra = [
      ['radiusM', EDTX.dwRadiusM],
      ['gap', EDTX.dwGap],
      ['headTol', EDTX.dwRefillTol],
      ['speed', EDTX.dwArrSpeed]
    ].filter(([f]) => String(r[f] ?? '').trim() !== '').map(([f, text]) => field(f, text, r[f])),
    pairs = extra.reduce((out, x, n) => n % 2 ? [...out.slice(0, -1), out[out.length - 1] + x] : [...out, x], []),
    pick = all.length ? `<label class="f-field"><span>${esc(s.tt(EDTX.dwRefillStation))}</span><select data-k="eddr" data-f="rule.object"><option value="">${esc(s.tt(EDTX.dwChoose))}</option>${all.map(o => `<option value="${esc(o[0])}"${o[0].toUpperCase() === cur.toUpperCase() ? ' selected' : ''}>${esc(o[1])}</option>`).join('')}</select></label>` : `<p class="f-muted" data-dwnone>${esc(s.tt(EDTX.dwNoRefill))} <button type="button" class="f-linkbtn" data-do="eddrplaces">${esc(s.tt(EDTX.dwToPlaces))}</button></p>`;
  return `<div class="ms-dwrule" data-dwrule="rule" data-rulekind="refill">${pick}<div class="f-row">${field('durMin', EDTX.dwRefillMin, refillMin(r.duration))}${field('heading', EDTX.dwRefillHeading, r.heading, 'numeric', s.tt(EDTX.dwRefillOptional))}</div>${pairs.map(x => `<div class="f-row">${x}</div>`).join('')}<p class="f-muted" data-dwrefill>${esc(edRefillLine(s, r))}</p></div>`;
}

/** Ce que « Les textes » et « La suite de route » d'un tiroir contiennent, dit en une ligne (un groupe replié ne cache pas ce qu'il
 *  porte) : { texts, route }. */
function edDrawerLines(s, r, now, read = null, rows = []) {
  // « La clé » repliée dit la clé et le repli : « objet à trouver · OBJ-1 Naufragé · repli à H + 90 min » (la ligne du tiroir, sans « clé : »)
  const keyWords = (edKeyLine(s, read, rows) || '').replace(/^[^:]*:[\s\u00a0\u202f]*/, ''),
    fb = String(r.fallback ?? '').trim();
  return {
    key: [keyWords, fb ? s.tt(EDTX.itFallbackLine, {
      n: dec(s, fb)
    }) : ''].filter(Boolean).join(' · '),
    texts: [r.title.trim() || s.tt(EDTX.dwLineNoTitle), r.message.trim() ? s.tt(EDTX.dwLineMsg, {
      n: r.message.trim().length
    }) : s.tt(EDTX.dwTodo_noMessage), r.brief.trim() ? s.tt(EDTX.dwLineBrief, {
      n: r.brief.trim().length
    }) : s.tt(EDTX.dwTodo_noBrief)].join(' · '),
    pilot: s.tt(EDTX.dwPilotLine)
  };
}

/** Ce que le pilote voit d'un tiroir (SOG-0445 ; SOG-0459) : fermé — RIEN (le pilote ne sait pas que le tiroir existe : ni titre, ni
 *  clé, ni compte ; la fiche le dit en une phrase fixe) ; ouvert — son titre, son message, le début de son briefing, sa suite de route.
 *  Lu du DOCUMENT de la séance par le lecteur (bornes, caractères invisibles retirés), jamais des lignes en mémoire (Sécurisation,
 *  18 nov.). → { name, msg, brief, route } (des textes). */
function edPilotView(s, doc, id) {
  const d = (MS.readMission(doc)?.drawers || []).find(x => x.id === id);
  if (!d) return {
    name: '',
    msg: '',
    brief: '',
    route: ''
  };
  return {
    name: d.title,
    msg: d.message || s.tt(EDTX.dwPilotNoMsg),
    brief: d.brief.length > 600 ? `${d.brief.slice(0, 600)}…` : d.brief,
    route: d.route.length ? s.tt(EDTX.dwPilotRoute, {
      r: d.route.map(p => p.name || p.id).join(' → ')
    }) : ''
  };
}

/** La fiche d'un tiroir (SOG-0445 ; la maquette : modules/missions/maquette/tiroirs_*.png) : trois groupes — la clé, les textes, la
 *  suite de route —, « Ce que le pilote voit » (le tiroir fermé, puis ouvert : edPilotView), puis « Retirer ce tiroir ». Sur un module étroit, « La clé » est dépliée, « Les textes » et « La suite de route »
 *  sont repliés et disent leur contenu en une ligne (l'ergonome, 17 nov.) ; sur un module large, tout est déplié. Une zone et un
 *  objet se CHOISISSENT parmi ceux de la mission (ses Lieux) : un tiroir les cite, il ne les porte pas ; sans zone ni objet à
 *  choisir, la fiche le dit et mène aux Lieux. Tout texte du fichier passe par esc(). */
function edDrawerHtml(s, doc) {
  const e = s.ed,
    rows = edDrawers(e),
    at = rows.findIndex(r => r.id === e.sel),
    r = rows[at];
  if (!r) return '';
  // lot 3 : les lieux DE LA SÉANCE (créés ici s'ils ne le sont pas encore) — le lieu de la clé s'y retouche ; sans eux, la saisie d'un champ de la clé ne trouvait aucune ligne et se perdait
  const places = edPlaces(e),
    now = id => ED.refNow(id, e.base, e.places), // l'identifiant d'aujourd'hui d'un lieu cité par le fichier
    label = p => [p.id, p.name].filter(Boolean).join(' · '),
    of = kind => places.filter(p => p.id && p.kind === kind).map(p => [p.id, label(p)]),
    points = places.filter(p => p.id && !['dep', 'arr', 'object'].includes(p.kind)).map(p => [p.id, label(p)]),
    field = (f, text, v, extra = '') => `<label class="f-field"><span>${esc(s.tt(text))}</span><input data-k="eddr" data-f="${f}" value="${esc(v ?? '')}" autocomplete="off"${extra}></label>`,
    // une liste : la valeur du fichier y figure toujours, même quand elle ne désigne plus rien (suivie d'un « ? »)
    select = (f, text, v, options) => {
      const cur = now(v),
        all = cur && !options.some(o => o[0].toUpperCase() === cur.toUpperCase()) ? [...options, [cur, `${cur} ?`]] : options;
      return `<label class="f-field"><span>${esc(s.tt(text))}</span><select data-k="eddr" data-f="${f}"><option value="">${esc(s.tt(EDTX.dwChoose))}</option>${all.map(o => `<option value="${esc(o[0])}"${o[0].toUpperCase() === cur.toUpperCase() ? ' selected' : ''}>${esc(o[1])}</option>`).join('')}</select></label>`;
    },
    check = (f, text, on) => `<label class="ms-plcheck"><input type="checkbox" data-k="eddr" data-f="${f}"${on ? ' checked' : ''}><span>${esc(s.tt(text))}</span></label>`,
    // rien à choisir : la fiche le dit et mène aux Lieux, où la zone ou l'objet se crée
    none = text => `<p class="f-muted" data-dwnone>${esc(s.tt(text))}</p>`, // lot 4 : la phrase nomme le geste de cet écran (« Poser sur la carte »), plus de lien vers les Lieux
    // avec la carte : la zone ou l'objet se pose aussi sur elle, et devient la clé de ce tiroir
    onMap = (kind, text) => `<p class="ms-dwdraw"><button type="button" class="f-linkbtn" data-do="eddrdraw" data-kind="${kind}">${esc(s.tt(text))}</button></p>`, // lot 4 : au téléphone la carte est repliée, « Poser sur la carte » la déplie
    num = ' inputmode="decimal" maxlength="8"',
    // SOG-0500 : les lieux d'une règle (un point, ou un objet suivi), pour la condition et pour chaque étape d'une suite
    ruleOpts = {
      points: [
        ['DESTINATION', s.tt(EDTX.dwDest)],
        ['ORIGIN', s.tt(EDTX.dwDep)], ...points
      ],
      objects: of('object'),
      // un atterrissage, un survol ou un stationnaire ne se juge que sur un point ou un objet IMMOBILE (follows de drawers.js) : sa liste ne propose que ceux-là
      still: places.filter(p => p.id && p.kind === 'object' && !p.moving).map(p => [p.id, label(p)]),
      now
    },
    // le message envoyé à l'ouverture : montré quand le tiroir en envoie un (dans le fichier ou la séance)
    fileRow = DR.drawerRowsOf(e.base).find(x => x.id === r.id),
    emits = !!(r.emit || r.emitTo || fileRow?.emit || fileRow?.emitTo),
    fallback = field('fallback', EDTX.dwFallback, r.fallback, ' inputmode="numeric" maxlength="4"'),
    zones = of('zone'),
    // lot 3 : le lieu de la clé (la zone de passage, l'objet à trouver) se modifie dans la fiche du tiroir, par le MÊME bloc que la fiche d'un lieu (sans « OK » ni « Supprimer »)
    keyPlace = (kind, id, extra = '', outside = false) => {
      const k = places.findIndex(p => p.kind === kind && p.id && String(now(id)).toUpperCase() === String(p.id).toUpperCase());
      return k < 0 ? '' : edPlaceFormHtml(s, places[k], k, edPlaceTexts(s, places, doc), true, extra, outside);
    },
    // lot 5 (la maquette #tiroir, décision (c)) : le bloc de l'objet — « L'objet OBJ-1, caché au pilote jusqu'à l'ouverture », « Objet de la mission », puis les champs de l'objet, la portée et l'heure de repli sur UNE rangée
    objBlock = () => {
      const kp = keyPlace('object', r.object, '', true),
        k = places.findIndex(p => p.kind === 'object' && p.id && String(now(r.object)).toUpperCase() === String(p.id).toUpperCase()),
        o = k < 0 ? null : places[k],
        // la portée de détection et l'heure de repli sont à la clé, pas à l'objet : sous le bloc violet, sur UNE rangée (la maquette #tiroir)
        range = o && o.okind !== 'refill' ? `<label class="f-field"><span>${esc(s.tt(EDTX.plRange))}</span><input data-k="edplace" data-i="${k}" data-f="range" value="${esc(edNumShown(s, 'range', o.range))}" autocomplete="off" inputmode="decimal" maxlength="8"></label>` : '';
      return `<div class="ms-keyblock" data-keyblock>${o ? `<p class="ms-keynote" data-keynote>${esc(s.tt(EDTX.itKeyHidden, { id: o.id }))}</p>` : ''}${findable.length || r.object ? select('object', EDTX.dwObject, r.object, findable) : none(EDTX.dwNoObject)}${o ? '' : onMap('object', EDTX.plPlaceOnMap)}${kp}</div>
        <div class="f-row ms-keyrow" data-keyrow>${range}${field('fallback', EDTX.dwFallbackRow, r.fallback, ' inputmode="numeric" maxlength="4"')}</div>`;
    },
    // SOG-0521 : un objet à trouver n'est jamais une station de retardant (elle ne se « trouve » pas : le lecteur refuse la clé)
    findable = places.filter(p => p.id && p.kind === 'object' && p.okind !== 'refill').map(p => [p.id, label(p)]),
    read = (MS.readMission(doc)?.drawers || []).find(x => x.id === r.id),
    body = r.key === 'time' ? `<div class="f-row">${select('point', EDTX.dwPoint, r.point || 'ORIGIN', [['ORIGIN', s.tt(EDTX.dwAtTakeoff)], ...points])}${field('delay', EDTX.dwDelay, r.delay, ' inputmode="numeric" maxlength="4"')}</div>` :
    r.key === 'zone' ? `${zones.length || r.zone ? select('zone', EDTX.dwZone, r.zone, zones) : none(EDTX.dwNoZone)}${onMap('zone', EDTX.dwDraw)}${keyPlace('zone', r.zone)}${check('shown', EDTX.dwShown, r.shown === true)}${fallback}` :
    r.key === 'object' ? objBlock() :
    r.key === 'arrival' ? `${select('arrPoint', EDTX.dwArrPoint, r.arrPoint, [['DESTINATION', s.tt(EDTX.dwDest)], ['ORIGIN', s.tt(EDTX.dwDep)], ...points])}
        <p class="f-muted" data-dwjudged="arrival">${esc(s.tt(EDTX.dwArrJudged, { nm: dec(s, DR.toleranceNm().field) }))}</p>
        <div class="f-row">${field('arrSpeed', EDTX.dwArrSpeed, r.arrSpeed, num)}</div>${check('arrGround', EDTX.dwArrGround, r.arrGround === true)}
        <div class="f-field"><span data-dwjudged="stops">${esc(s.tt(EDTX.dwStops, { nm: dec(s, DR.toleranceNm().transit) }))}</span><div class="ms-chips" data-dwstops>${r.stops.map((w, n) => now(w) ? `<span class="ms-chip" data-stop="${esc(now(w))}">${esc(now(w))}<button type="button" data-do="eddrstopdel" data-n="${n}" aria-label="${esc(s.tt(EDTX.dwStopDel, { id: now(w) }))}">×</button></span>` : '').join('')}</div></div>
        ${r.stops.length < 20 ? `<label class="f-field"><span class="f-muted">${esc(s.tt(EDTX.dwStopAdd))}</span><select data-k="eddr" data-f="stopadd"><option value=""></option>${points.map(o => `<option value="${esc(o[0])}">${esc(o[1])}</option>`).join('')}</select></label>` : ''}
        ${fallback}` :
    r.key === 'refill' ? `${edRefillHtml(s, r.rule, places, now)}${fallback}` : // SOG-0521 : le ravitaillement en retardant
    DR.HOLDS.includes(r.key) ? `${edRuleHtml(s, r.rule || DR.blankRule(), r.key, 'rule', null, ruleOpts)}${fallback}` :
    r.key === 'sequence' ? `${edStepsHtml(s, r, ruleOpts)}${fallback}` :
    r.key === 'event' ? `${edEventHtml(s, rows, r)}${fallback}` :
    r.key === 'kept' ? `<p class="f-muted" data-dwkept>${esc(s.tt(EDTX.dwKept, { why: s.tt(EDTX[`dwWhy_${r.keptWhy}`] || EDTX.dwWhy_condition) }))}</p>${fallback}` : '',
    route = r.route.map(now).filter(Boolean),
    lines = edDrawerLines(s, r, now, read, rows),
    pv = edPilotView(s, doc, r.id),
    open = e.dopen || {},
    // un groupe repliable : son titre est un bouton qui dit son contenu en une ligne (replié sur un module étroit seulement)
    group = (k, title, inner) => `<div class="ms-dgrp" data-dgrp="${k}" data-open="${(k === 'key' ? open.key !== false : open[k]) ? '1' : ''}"><button type="button" class="ms-atsum ms-dsum" data-do="eddrgrp" data-grp="${k}" aria-expanded="${k === 'key' ? open.key !== false : !!open[k]}"><b>${esc(s.tt(title))}</b><span class="ms-atline f-muted" data-dline="${k}">${esc(lines[k])}</span></button><div class="ms-dbody">${inner}</div></div>`;
  return `<section class="f-card ms-itin-sheet" data-drawer="${esc(r.id)}">
    ${group('key', EDTX.dwGrpKey, `<div class="f-field"><span>${esc(s.tt(EDTX.dwKey))}</span><button type="button" class="f-item ms-kind" data-do="edkindopen" data-kindcur="${esc(r.key)}" aria-haspopup="dialog"><b>${esc(s.tt(EDTX[`dwKey_${r.key}`] || EDTX.dwKey_kept))}</b><span class="ms-kindchg" data-kindchg>${esc(s.tt(EDTX.dwKeyChange))}</span>${read && MS.notJudgedYet(read.key) || DR.KEYS.includes(r.key) && !DR.judgedKind(r.key) ? `<span class="f-muted" data-dwnotjudged>${esc(s.tt(EDTX.dwNotJudged))}</span>` : ''}</button></div>
      ${body}${emits || DR.judgedKind('event') ? edEmitHtml(s, r) : ''}`)}
    ${group('texts', EDTX.dwGrpTexts, `${field('title', EDTX.dwTitle, r.title, ' maxlength="120"')}
      <label class="f-field"><span>${esc(s.tt(EDTX.dwMessage))}</span><textarea data-k="eddr" data-f="message" rows="3" maxlength="2000">${esc(r.message)}</textarea></label>
      <label class="f-field"><span>${esc(s.tt(EDTX.dwBrief))}</span><textarea data-k="eddr" data-f="brief" rows="6" maxlength="20000">${esc(r.brief)}</textarea></label>`)}
    ${group('pilot', EDTX.dwGrpPilot, `<div class="ms-pilot" data-pvbefore><span class="ms-attag f-muted">${esc(s.tt(EDTX.dwPilotBefore))}</span><p data-pvnothing>${esc(s.tt(EDTX.dwPilotNothing))}</p></div>
      <div class="ms-pilot" data-pvafter><span class="ms-attag f-muted">${esc(s.tt(EDTX.dwPilotAfter))}</span><p><b data-pvname>${esc(pv.name)}</b></p><p class="ms-pre" data-pvmsg>${esc(pv.msg)}</p><p class="ms-pre f-muted" data-pvbrief>${esc(pv.brief)}</p><p class="f-muted" data-pvroute>${esc(pv.route)}</p></div>`)}
    ${FV.switchHtml(s, r)}<div class="f-row"><button type="button" data-do="eddrdel">${esc(s.tt(e.drawerAsk === r.id ? EDTX.itDelAnyway : EDTX.dwRemove))}</button></div></section>`;
}

/** Une saisie de la fiche d'un tiroir. Une liste (la clé, un lieu, la suite de route) ne joue qu'à son « change » et redessine l'écran ;
 *  un texte, un nombre, une case suivent la frappe sans rien redessiner de pressable (SOG-0449). */
function edDrawerInput(s, ev) {
  const e = s.ed,
    t = ev.target,
    f = t.dataset.f,
    list = t.tagName === 'SELECT';
  if (list && ev.type !== 'change') return;
  const r = edDrawerRow(e);
  if (!r) return;
  edUndoClear(e); // une saisie vide l'historique
  // SOG-0500 : un champ d'une règle (la condition du tiroir)
  const rf = /^rule\.([a-zA-Z]+)$/.exec(f || '');
  if (rf) return edRuleInput(s, r.rule, rf[1], t, list);
  // une étape d'une suite : sa sorte (une liste : l'étape reprend ce que la sorte devine, son nom gardé), ou un champ de sa règle
  const sf = /^step\.([a-zA-Z]+)$/.exec(f || ''),
    n = +t.dataset.n;
  if (sf) {
    const st = Number.isInteger(n) && n >= 0 && Array.isArray(r.steps) ? r.steps[n] : null;
    if (!st) return;
    if (sf[1] !== 'kind') return edRuleInput(s, st, sf[1], t, list);
    if (!list || !DR.HOLDS.includes(t.value)) return;
    r.steps[n] = {
      kind: t.value,
      ...DR.holdRow(t.value, e.places || ED.placesOf(edDoc(e))),
      label: st.label,
      confirmation: t.value === 'landing' ? '' : st.confirmation
    };
    return draw(s);
  }
  if (['event', 'emit'].includes(f) && !list) {
    r[f] = String(t.value).slice(0, 80);
    return edRefresh(s);
  }
  if (['point', 'zone', 'object', 'arrPoint'].includes(f) && list) {
    r[f] = String(t.value).slice(0, 40);
    if (f === 'point') r.said = edSaid(s, r);
    return draw(s);
  }
  if (f === 'stopadd' && list) {
    if (t.value) r.stops = [...r.stops, String(t.value).slice(0, 40)].slice(0, 20);
    return draw(s);
  }
  if (['shown', 'arrGround'].includes(f) && t.type === 'checkbox') r[f] = t.checked === true;
  else if (['title', 'message', 'brief', 'delay', 'fallback', 'arrSpeed'].includes(f) && !list) {
    r[f] = t.value;
    if (f === 'delay') r.said = edSaid(s, r);
  }
  return edRefresh(s);
}

/** Un champ d'une règle saisi (SOG-0500) : son lieu (une liste : un point choisi vide l'objet, et l'inverse ; l'écran se redessine),
 *  la confirmation du pilote (une case), un nombre ou un mot (suivis à la frappe, rien de pressable redessiné). Un champ que la
 *  règle ne porte pas (une page forgée) : rien. */
function edRuleInput(s, rule, k, t, list) {
  if (!rule) return;
  if (k === 'point' || k === 'object') {
    if (!list) return;
    rule[k] = String(t.value).slice(0, 40);
    if (rule[k]) rule[k === 'point' ? 'object' : 'point'] = '';
    return draw(s);
  }
  // SOG-0521 : la durée minimale d'un ravitaillement se saisit en minutes et s'écrit en secondes ; un texte qui n'est pas un nombre reste
  // tel quel (« À compléter » le dit), jamais ramené dans ses bornes
  if (k === 'durMin' && !list) {
    const v = String(t.value).slice(0, 12).trim().replace(',', '.');
    rule.duration = /^\d+(\.\d+)?$/.test(v) ? String(Math.round(+v * 60)) : v;
    return edRefresh(s);
  }
  if (k === 'confirm' && t.type === 'checkbox') rule.confirm = t.checked === true;
  else if (!list && RULE_TYPED.has(k)) rule[k] = String(t.value).slice(0, 120);
  else return;
  return edRefresh(s);
}

/** Un geste sur les étapes d'une suite (SOG-0500) : ouvrir l'étape `n`, en ajouter une (jusqu'à la borne du lecteur), retirer
 *  l'étape `n`. Le tiroir choisi n'a pas de suite (une page forgée), un rang hors liste : rien. */
function edStepDo(s, what, n) {
  const e = s.ed,
    r = edDrawerRow(e);
  if (!r || r.key !== 'sequence' || !Array.isArray(r.steps)) return;
  edUndoClear(e);
  if (what === 'eddrstepadd') {
    if (r.steps.length >= MS.DRAWER_BOUNDS.steps) return;
    r.steps.push({
      kind: 'hover',
      ...DR.holdRow('hover', e.places || ED.placesOf(edDoc(e)))
    });
    e.stepOpen = r.steps.length - 1;
  } else {
    if (!Number.isInteger(n) || n < 0 || n >= r.steps.length) return;
    if (what === 'eddrstepdel') {
      r.steps.splice(n, 1);
      e.stepOpen = Math.max(0, n - 1);
    } else e.stepOpen = n;
  }
  return draw(s);
}

/** Un nombre saisi dans un champ de l'essai, ou undefined (l'essai prend alors sa valeur par défaut : une altitude inconnue). */
const trNum = v => /^\s*-?\d+(\.\d+)?\s*$/.test(String(v ?? '')) ? +v : undefined;

/** L'essai des clés en cours (SOG-0444, lot P4), calculé par editor_trial.js sur le document de la séance LU par le lecteur ; null
 *  quand l'essai est fermé. Rien n'est écrit dans la mission. */
function edTrialRun(s, doc) {
  const t = s.ed.trial;
  if (!t?.on) return null;
  // SOG-0625 : l'essai part du terrain de départ — la mission située par la base comme la carte (edLocated) ; un code que la base lit ENCORE n'est pas « inconnu » :
  // l'essai attend (why « wait », aucune phrase) et la réponse de la base (adPosOf) redessine ; inconnu, « Pas d'essai : … » (editor_trial.js)
  const {
    m,
    reading
  } = edLocated(s, doc), run = TR.trialRun(m, {
    untilMin: t.min,
    speedKt: trNum(t.speed),
    altFt: trNum(t.alt),
    declares: t.declares !== false,
    hands: t.hands,
    puts: t.puts // « Placer l'avion ici » : les poses de l'auteur (le moteur les borne)
  });
  return reading && !run.ok ? {
    ...run,
    why: 'wait'
  } : run;
}

/** La mission lue avec son départ et son arrivée SITUÉS par la base (ED.endsAt, adPosOf) : celle que la carte dessine et que l'essai suit — une seule règle. `reading` : la base
 *  lit encore un de ces codes (adPosOf répond plus tard et redessine). */
function edLocated(s, doc) {
  let reading = false;
  const m = MS.readMission(ED.endsAt(doc, k => {
    const p = adPosOf(s, k);
    if (!p && s.adPos?.has(k) && s.adPos.get(k) === undefined) reading = true;
    return p;
  }));
  return {
    m,
    reading
  };
}

/** « H + 6 min » : une minute de l'essai. */
const trAt = (s, min) => s.tt(EDTX.trAt, {
  m: Math.floor(min)
});

/** Le journal de l'essai, en phrases (les faits viennent de editor_trial.js : { min, ev, rank, how, why }). */
function edTrialLines(s, run) {
  if (!run.ok) return run.why === 'wait' ? [] : [s.tt(EDTX
    .trNoRoute)]; // « wait » : la base lit encore le code du départ ou de l'arrivée (aucune phrase)
  return run.log.map(l => {
    const row = l.ev === 'start' ? EDTX.trStart : l.ev === 'open' ? EDTX[`trOpen_${l.how}`] || EDTX.trOpen_hand : l.ev === 'unknown' ? EDTX[
      `trUnknown_${l.why}`] || EDTX.trUnknown_data : l.ev === 'order' ? EDTX[`trOrder_${l.why}`] || EDTX.trUnknown_data : EDTX[
      `trEv_${l.ev}`] || EDTX.trUnknown_data;
    return `${trAt(s, l.min)} — ${s.tt(row, { n: l.ev === 'start' ? run.drawers.length : l.rank, first: l.first })}`;
  });
}

/** Ce que l'essai dit d'un tiroir sur sa carte du déroulé : « ouvert à H + 6 min », ou « fermé ». */
const trState = (s, d) => d.open ? s.tt(EDTX.trOpenAt, {
  m: Math.floor(d.min)
}) : s.tt(EDTX.trClosed);

/** Le volet de l'essai des clés : à la place de la fiche, à côté de la carte (jamais une fenêtre par-dessus) — le temps au curseur,
 *  l'altitude et la vitesse de l'avion de l'essai, « le pilote dit Objet en vue », le journal, « Ouvrir à la main », « Recommencer »,
 *  « Fermer l'essai ». Le curseur et les champs ne redessinent rien de pressable (SOG-0449 : edRefresh). */
function edTrialHtml(s, run) {
  const t = s.ed.trial,
    first = run.ok ? run.drawers.find(d => !d.open) : null;
  return `<section class="f-card ms-atsheet" data-atsheet data-trial><h3>${esc(s.tt(EDTX.trTitle))}</h3>
    <label class="f-field"><span>${esc(s.tt(EDTX.trTime))} — <b data-trlabel>${esc(trAt(s, t.min))}</b></span><input type="range" class="ms-trrange" data-k="edtr" data-f="min" min="0" max="${t.max}" step="0.25" value="${t.min}"></label>
    <div class="f-row"><label class="f-field"><span>${esc(s.tt(EDTX.trAlt))}</span><input data-k="edtr" data-f="alt" value="${esc(t.alt)}" inputmode="numeric" maxlength="6" autocomplete="off"></label><label class="f-field"><span>${esc(s.tt(EDTX.trSpeed))}</span><input data-k="edtr" data-f="speed" value="${esc(t.speed)}" inputmode="numeric" maxlength="4" autocomplete="off"></label></div>
    <label class="ms-plcheck"><input type="checkbox" data-k="edtr" data-f="declares"${t.declares !== false ? ' checked' : ''}><span>${esc(s.tt(EDTX.trDeclares))}</span></label>
    <ul class="ms-lines ms-trlog" data-trlog>${edTrialLines(s, run).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
    <div class="f-row"><button type="button" data-do="edtrhand" data-trhand${first ? '' : ' disabled'}>${esc(first ? s.tt(EDTX.trHandBtn, { n: first.rank }) : s.tt(EDTX.trHandNone))}</button><button type="button" data-do="edtrreset">${esc(s.tt(EDTX.trReset))}</button><button type="button" class="f-linkbtn" data-do="edtrialoff">${esc(s.tt(EDTX.trClose))}</button></div></section>`;
}

/** Une saisie du volet de l'essai : le temps, l'altitude, la vitesse, « Objet en vue » — tout se met à jour sur place. */
function edTrialInput(s, ev) {
  const t = s.ed.trial,
    el = ev.target,
    f = el.dataset.f;
  if (!t?.on) return;
  if (f === 'min') t.min = Math.min(t.max, Math.max(0, Number.isFinite(+el.value) ? +el.value : 0));
  else if (f === 'alt' || f === 'speed') t[f] = String(el.value).slice(0, 6);
  else if (f === 'declares' && el.type === 'checkbox') t.declares = el.checked === true;
  return edRefresh(s);
}

/** L'onglet en vue (lot 5) : « itin » (d'office, aussi à la réouverture), « map » ou « mission » ; sur un module large la carte est toujours là, « map » y vaut « itin ». */
const edTab = e => ['itin', 'map', 'mission'].includes(e.tab) ? e.tab : 'itin';

/** Les onglets (la maquette) : « Itinéraire », « Carte », « Mission » au téléphone ; sur un module large la carte est à gauche, toujours visible, et deux onglets seulement (CSS). Aucune marque sur un onglet (relecture § 2.10). */
function edTabsHtml(s) {
  const e = s.ed,
    tab = edTab(e),
    on = k => (k === tab) || (k === 'itin' && tab === 'map' && edWide(s));
  return `<div class="ms-attabs" role="tablist" data-attabs>${[['itin', EDTX.atItin], ['map', EDTX.itTabMap], ['mission', EDTX.atMission]].map(([k, tx]) => `<button type="button" role="tab" class="ms-attab" data-do="edtab" data-tab="${k}" aria-selected="${tab === k}">${esc(s.tt(tx))}</button>`).join('')}<span class="ms-hist" data-athist>${edIconBtn(ED_ICONS.undo, s.tt(EDTX.atMapUndo), `data-do="edmapundo"${edHistOff(e, 'undo') ? ' disabled' : ''}`)}${edIconBtn(ED_ICONS.redo, s.tt(EDTX.atMapRedo), `data-do="edmapredo"${edHistOff(e, 'redo') ? ' disabled' : ''}`)}</span></div>`;
}

/** L'écran de l'atelier (SOG-0444, lot P1 ; la maquette : modules/missions/maquette/atelier_*.png) : la carte et le déroulé, la fiche du
 *  départ en six groupes, le pied (« Enregistrer » et « Annuler » collés, comme dans les autres formulaires de la suite — SOG-0454 —
 *  puis « À compléter (n) »). */
export function edHtml(s) {
  const e = s.ed,
    doc = edDoc(e),
    run = edTrialRun(s, doc); // l'essai des clés en cours, ou null
  return `<style>${AT_STYLE}</style><div class="ms-ed ms-at" data-pane="editor" data-mode="${e.mode}" data-step="${e.step}" data-veil="${e.veil ? '1' : ''}" data-tab="${edTab(e)}"><div class="ms-crumbrow"><p class="f-muted ms-crumb">${esc(s.tt(EDTX.atCrumb))}</p></div>
    <h2 data-edhead>${esc([e.cadre.id || s.tt(TX.edNewTitle), e.cadre.title].filter(Boolean).join(' · '))}</h2>
    ${e.pending ? `<span class="f-badge ms-edpend" data-kind="warn" data-edpending>${esc(s.tt(TX.edPending))}</span>` : ''}
    <div class="ms-atgrid"><div class="ms-atmain">${edMapHtml(s, doc, run)}${edProfHtml(s)}</div><div class="ms-atside">${edTabsHtml(s)}${run ? edTrialHtml(s, run) : ''}${edItinHtml(s, doc, run)}${edSheetHtml(s, doc)}</div></div>
    <div class="ms-atfoot" data-f-foot><div class="f-card ms-attodo" data-edtodo${e.todoOpen ? '' : ' hidden'}>${e.lastTodo = edTodoHtml(s, doc)}</div>
    <div class="ms-atbar"><button type="button" class="primary" data-do="edsave"${e.busy ? ' disabled' : ''}>${esc(s.tt(TX.edSave))}</button><button type="button" class="ms-edcancel" data-do="edcancel">${esc(s.tt(EDTX.dwWinClose))}</button><button type="button" class="ms-attodobtn" data-do="edtodo" data-edtodobtn aria-expanded="${!!e.todoOpen}">${edTodoBtnHtml(s, doc)}</button></div></div></div>`;
}

/** Une saisie de l'éditeur : un texte met à jour l'aperçu, les pastilles et l'en-tête seuls (le champ garde son curseur) ; une liste
 *  redessine l'écran (la famille propose son identifiant suivant et sa série à une mission neuve ou dupliquée). */
export function edInput(s, ev) {
  const e = s.ed,
    k = ev.target?.dataset?.k;
  if (k === 'eddr') return e.veil ? undefined : edDrawerInput(s, ev); // la fiche d'un tiroir (jamais dans l'atelier voilé)
  if (k === 'edsk') { // SOG-0664 : un réglage du squelette — « Ce qui sera posé » suit, rien d'autre n'est redessiné
    if (ev.type !== 'change' || !edSkelOn(e)) return;
    const f = ev.target.dataset.f,
      v = edSkelV(e),
      x = ev.target.value;
    if (!['dur', 'teams', 'rdv', 'aar'].includes(f)) return;
    e.skel = SK.settingsOf({
      ...v,
      [f]: f === 'rdv' || f === 'aar' ? x === '1' : Number(x)
    });
    const box = s.el.querySelector('[data-skelsays]');
    if (box) box.innerHTML = edSkelSays(s, e);
    return;
  }
  if (k === 'edrefseek') { // « Chercher un repère » : le texte est gardé ; Entrée (un « change » le champ encore en main) cherche
    e.refSeek = String(ev.target.value ?? '').slice(0, 40);
    if (e.seekRows) { // le texte a changé : les candidats de l'ancien ne se proposent plus
      e.seekRows = null;
      edSeekShow(s);
    }
    if (ev.type === 'change' && document.activeElement === ev.target) edRefSeek(s);
    return;
  }
  if (k === 'edmapspaces') { // « Espaces » : la couche des espaces aériens — le choix de l'auteur, écrit dans le fichier
    if (ev.type !== 'change' || ev.target.type !== 'checkbox') return;
    e.mapWant = {
      ...edMapWant(e),
      airspaces: ev.target.checked === true
    };
    e.spacesSaid = null;
    return edMapShow(s); // sur place : la carte allume ou éteint sa couche, rien n'est redessiné
  }
  if (k === 'edmapview') { // « Vue de la carte » : tout (l'auteur), ou ce que le pilote voit à un stade ; plus de lieu choisi
    if (ev.type !== 'change' || ev.target.tagName !== 'SELECT' || e.veil) return;
    const n = Number(ev.target.value);
    e.mapView = Number.isInteger(n) && n >= 0 && n <= edDrawers(e).length ? n : -1;
    e.mapSel = -1;
    e.mapVertex = -1;
    e.mapRef = null;
    e.drawFor = '';
    return draw(s);
  }
  if (k === 'edtr') return edTrialInput(s, ev); // le volet de l'essai des clés
  if (k === 'edflow') return FV.input(s, ev, FLOW_H); // SOG-0620 : la fiche d'un événement du déroulé
  if (k === 'edrisk') { // un risque : le champ retouché en place, la ligne redessinée à « OK »
    const row = e.risks?.[+ev.target.dataset.i],
      f = ev.target.dataset.f;
    if (row && ['hazard', 'consequence', 'mitigation'].includes(f)) row[f] = ev.target.value;
    return edRefresh(s);
  }
  if (k === 'edstory') { // le récit : le champ retouché en place ; le compte du résumé suit la frappe
    const f = ev.target.dataset.f;
    if (e.story && ['summary', 'description', 'primary', 'secondary', 'payload', 'mass', 'pax'].includes(f)) e.story[f] = ev.target.value;
    const n = s.el.querySelector('[data-stcount]');
    if (n && f === 'summary') {
      put(n, s.tt(TX.stCount, {
        n: ev.target.value.length,
        m: ED.SUMMARY_MAX
      }));
      putData(n, 'over', ev.target.value.length > ED.SUMMARY_MAX ? '1' : '');
    }
    return edRefresh(s);
  }
  if (k === 'edplace' || k ===
    'edplname') { // un lieu : le champ retouché en place, la ligne redessinée à « OK » (edplname : son Nom, champ commun)
    const row = e.places?.[+ev.target.dataset.i],
      f = ev.target.dataset.f;
    if (edHid(e, +ev.target.dataset.i)) return; // SOG-0459 : une ligne cachée n'est jamais retouchée
    // SOG-0459 : l'identifiant d'un lieu du fichier ne change pas dans l'atelier voilé — la même phrase pour tous
    if (e.veil && row && row.i >= 0 && f === 'id') {
      putProp(ev.target, 'value', row.id);
      return s.ctx.notify(s.tt(EDTX.veilLocked), 'warn', {
        key: 'missions-veil'
      });
    }
    // SOG-0506 : la position d'un lieu verrouillé par la base ne se saisit pas (le champ est en lecture seule ; une page forgée non plus)
    if (row && (f === 'lat' || f === 'lon') && edSrcOf(s, row)) return putProp(ev.target, 'value', edNumShown(s, f, row[f]));
    edUndoClear(e); // « Annuler le geste » ne défait jamais une saisie : après elle, il n'a plus rien à rendre
    // SOG-0506 : le nom d'avant la frappe, gardé à sa première touche — « Annuler » d'un déplacement par un code le rend
    if (row && f === 'name' && e.nameWas?.row !== row) e.nameWas = {
      row,
      name: String(row.name ?? '')
    };
    // l'identifiant d'un objet est donné par l'atelier : il ne se saisit pas, même par une page forgée (Sécurisation, 18 nov.)
    if (row && ['id', 'name', 'role', 'lat', 'lon', 'zkind', 'radius', 'tot', 'participants'].includes(f) && !(row.kind === 'object' &&
        f ===
        'id')) row[f] = ev.target.value;
    // un objet à trouver : son identifiant ne se saisit pas ; « trouvé sur la parole du pilote » est une case
    else if (row?.kind === 'object' && ['okind', 'range', 'height', 'alt'].includes(f)) {
      row[f] = ev.target.value;
      // SOG-0521 : une sorte qui devient (ou cesse d'être) une station de retardant redessine la fiche, quand ses champs de détection
      // montrés ne lui vont plus (lu sur la fiche : l'événement « input » de la liste a déjà posé la sorte)
      if (f === 'okind' && ev.type === 'change' && !!ev.target.closest('[data-plform]')?.querySelector('[data-f="range"]') === (row
          .okind === 'refill')) {
        edRefresh(s);
        return draw(s);
      }
    } else if (row?.kind === 'object' && f === 'confirm') row.confirm = ev.target.checked === true;
    if (k === 'edplname') edPlName(s, e, ev, +ev.target.dataset
      .i); // SOG-0480 : un choix de la liste donne le code et la position de la base
    // SOG-0495 : un code tapé de la base prend sa position ; SOG-0506 : le point choisi dans la liste, s'il l'est encore, et le nom d'avant
    if (f === 'name' && ev.type === 'change') edNameBase(s, e, +ev.target.dataset.i, {
      pick: k === 'edplname' ? edAdPt(s).positionOf('edplname') : null,
      was: edNameWas(e, row)
    });
    return edRefresh(s);
  }
  if (k === 'edteam') { // une équipe : la ligne retouchée en place (le champ garde son curseur)
    const row = e.teams?.[+ev.target.dataset.i],
      f = ev.target.dataset.f;
    if (f === 'name') edAdCs(s).onInput(ev); // SOG-0488 : le champ d'indicatif prend la frappe d'abord (sa liste)
    if (row && ['name', 'service', 'type', 'role'].includes(f)) row[f] = ev.target.value;
    return edRefresh(s);
  }
  const key = {
    edfam: 'family',
    edsub: 'subtype',
    edser: 'series',
    edid: 'id',
    edtitle: 'title',
    edth: 'theatre',
    edest: 'duration', // SOG-0664 : la durée estimée
    eddep: 'dep',
    edarr: 'arr',
    edco: 'airline',
    edac: 'aircraft'
  } [k];
  if (!key) return;
  if (key === 'dep' || key === 'arr') { // SOG-0465 : le champ de terrain de la suite prend la frappe d'abord (sa ligne, sa liste)
    edAd(s).onInput(ev);
    const v = edAdValue(s, key, ev);
    if (v === null) return;
    edCadreSet(s, key, v);
    if (ev.type === 'input') edRefresh(s);
    return;
  }
  const v = ev.target.value;
  edCadreSet(s, key, key === 'id' || key === 'aircraft' ? v.toUpperCase() : key === 'airline' && v === MS.PERSONAL ? '' : v);
  if (ev.target.tagName === 'SELECT') {
    if (ev.type !== 'change') return;
    if (key === 'family') {
      e.cadre.subtype = '';
      if (e.mode !== 'edit') {
        const n = ED.numbering(allRows(s), e.cadre.family, edLetter(s, e.cadre.family));
        e.cadre.id = n.id;
        e.cadre.series = String(n.series);
      }
    }
    return draw(s);
  }
  if (ev.type !== 'input') return;
  edRefresh(s);
}
/** SOG-0469 : la base aéronautique vient de dire qu'elle connaît un terrain — le départ et l'arrivée, que le Cadre montrait tels qu'écrits
 *  (« xtst »), se lisent maintenant avec leur code en majuscules (« XTST »). Seuls les textes que l'auteur n'a pas touchés changent : un
 *  champ saisi, ou en cours de saisie, n'est jamais remplacé ; leur ligne des Lieux suit. Le texte du groupe et la carte sont
 *  redessinés SUR PLACE par l'appelant (edRefresh). */
function edRecode(s) {
  const e = s.ed,
    was = e.cadreAuto || {},
    now = ED.cadreOf(e.base);
  for (const [k, field] of [
      ['dep', 'eddep'],
      ['arr', 'edarr']
    ]) {
    if (e.cadre[k] === was[k] && now[k] !== was[k]) {
      e.cadre[k] = now[k];
      const input = s.el.querySelector(`input[data-k=${field}]`);
      // SOG-0465 : le champ montre le code d'un terrain (son nom dessous), le texte d'un autre lieu
      if (document.activeElement !== input) putProp(input, 'value', ED.fieldText(now[k]));
      if (e.places) e.places = e.places.map(r => r && r.kind === k && r.name === was[k] ? {
        ...r,
        name: now[k]
      } : r);
    }
  }
  e.cadreAuto = {
    dep: now.dep,
    arr: now.arr
  };
  edAd(s).paint();
}
/** SOG-0287 (fin) : la position d'un terrain de liaison d'après la base publiée (aerodb.aerodromes), demandée une fois par code ; null
 *  (inconnu), absente tant que la réponse n'est pas venue ; l'aperçu redessiné à la réponse. */
function adPosOf(s, icao) {
  const k = String(icao || '').toUpperCase();
  if (!ED.isCode(k)) return null; // le test du champ de terrain de la suite (ED.isCode)
  s.adPos = s.adPos || new Map();
  if (!s.adPos.has(k) && typeof s.ctx.aerodb?.aerodromes === 'function') {
    s.adPos.set(k, undefined);
    Promise.resolve().then(() => s.ctx.aerodb.aerodromes({
      icao: k
    })).then(list => {
      const at = a => {
          const lat = +a?.lat,
            lon = +a?.lon;
          return Number.isFinite(lat) && Number.isFinite(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? {
            lat,
            lon
          } : null;
        },
        all = Array.isArray(list) ? list.slice(0, 50) : [];
      // SOG-0506 (Sécurisation) : la position du premier terrain PUBLIABLE de ce code (EM.publishable) — un terrain de source locale n'en
      // donne aucune, ni au Cadre, ni à la carte, ni au verrou ; le code reste un terrain connu (SOG-0469)
      return {
        v: at(all.find(a => EM.publishable(a) && at(a))),
        known: all.some(a => at(a))
      };
    }).catch(() => ({
      v: null,
      known: false
    })).then(({
      v,
      known
    }) => {
      s.adPos.set(k, v);
      ED.noteAerodrome(k, known); // un texte n'est un terrain que si la base le connaît (SOG-0469)
      if (state() === s && s.ed && (known || s.ed.trial?.on)) {
        if (known) {
          edRecode(s);
          for (const key of ['dep', 'arr']) edEndFill(s, s.ed, key); // SOG-0506 : la position de la base écrite au terrain saisi
        }
        edRefresh(
          s
        ); // SOG-0625 : un essai en attente de la base se redessine à sa réponse, connue ou non (« Pas d'essai » seulement une fois le code dit inconnu)
      }
    });
  }
  return s.adPos.get(k) || null;
}
/** SOG-0287 (fin, maquette editeur_lieux_1280.png) : la vignette de carte de l'aperçu — un croquis, pas une carte : départ et arrivée
 *  (bleu ; la position du fichier, sinon celle de la base), la cible (rouge), les zones à cercle (pointillé, leur rayon), une zone sans
 *  rayon (un carré pointillé), les points tournants et le rendez-vous ; projection équirectangulaire autour de la latitude moyenne. Rien
 *  sans au moins un lieu placé. */
function thumbHtml(s, doc, run = null) {
  const pts = [];
  for (const p of edShown(s.ed, ED.placesOf(doc)).filter(Boolean)) { // SOG-0459 : l'atelier voilé ne dessine pas le caché
    let lat = p.lat === '' ? NaN : +p.lat,
      lon = p.lon === '' ? NaN : +p.lon;
    if ((p.kind === 'dep' || p.kind === 'arr') && !(Number.isFinite(lat) && Number.isFinite(lon))) {
      // « XTST · Base Test » (placeText : le code d'abord, en majuscules ; SOG-0469 : quelle que soit la casse)
      const q = adPosOf(s, ED.adCodeOf(p.name));
      if (q)[lat, lon] = [q.lat, q.lon];
    }
    if (!Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) continue;
    pts.push({
      k: p.kind,
      lat,
      lon,
      r: p.kind === 'zone' && p.radius !== '' && +p.radius > 0 ? Math.min(+p.radius, 2000) / 111.2 : 0
    });
  }
  if (!pts.length) return '';
  // l'essai des clés : la trace de l'avion de l'essai entre dans le cadre du croquis
  const extra = run?.ok ? run.trail.map(([lat, lon]) => ({
      lat,
      lon,
      r: 0
    })) : [],
    all = [...pts, ...extra];
  const W = 200,
    H = 120,
    P = 12,
    lat0 = pts.reduce((t, p) => t + p.lat, 0) / pts.length,
    kx = Math.max(0.1, Math.cos(lat0 * Math.PI / 180)),
    X = p => p.lon * kx,
    Y = p => -p.lat,
    x0 = Math.min(...all.map(p => X(p) - p.r)),
    x1 = Math.max(...all.map(p => X(p) + p.r)),
    y0 = Math.min(...all.map(p => Y(p) - p.r)),
    y1 = Math.max(...all.map(p => Y(p) + p.r)),
    dx = Math.max(x1 - x0, 0.05),
    dy = Math.max(y1 - y0, 0.05),
    k = Math.min((W - 2 * P) / dx, (H - 2 * P) / dy),
    ox = (W - dx * k) / 2 - (x0 - (dx - (x1 - x0)) / 2) * k,
    oy = (H - dy * k) / 2 - (y0 - (dy - (y1 - y0)) / 2) * k,
    sx = p => (X(p) * k + ox).toFixed(1),
    sy = p => (Y(p) * k + oy).toFixed(1),
    COL = {
      dep: 'var(--sog-accent)',
      arr: 'var(--sog-accent)',
      target: 'var(--sog-err)',
      pt: 'var(--sog-muted)',
      rdv: 'var(--sog-warn)'
    },
    shape = p => p.k === 'zone' ? p.r ? `<circle cx="${sx(p)}" cy="${sy(p)}" r="${Math.max(3, p.r * k).toFixed(1)}" fill="none" stroke="var(--sog-ok)" stroke-width="1.5" stroke-dasharray="4 3"/>` :
    `<rect x="${(sx(p) - 6).toFixed(1)}" y="${(sy(p) - 6).toFixed(1)}" width="12" height="12" fill="none" stroke="var(--sog-ok)" stroke-width="1.5" stroke-dasharray="3 2"/>` :
    p.k === 'object' ? `<path data-thobject d="M${sx(p)} ${(sy(p) - 5).toFixed(1)}l5 5l-5 5l-5 -5z" fill="var(--sog-fg, #222)"/>` :
    `<circle cx="${sx(p)}" cy="${sy(p)}" r="${p.k === 'pt' ? 3 : 4}" fill="${COL[p.k] || 'var(--sog-muted)'}"/>`;
  // les zones dessous, les points dessus
  return `<svg class="ms-thumb" data-edthumb viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(s.tt(TX.edThumb))}">${[...pts.filter(p => p.k === 'zone'), ...pts.filter(p => p.k !== 'zone')].map(shape).join('')}${extra.length ? `<polyline data-trtrail points="${extra.map(p => `${sx(p)},${sy(p)}`).join(' ')}" fill="none" stroke="var(--sog-accent)" stroke-width="1.5"/><circle data-trplane cx="${sx(extra[extra.length - 1])}" cy="${sy(extra[extra.length - 1])}" r="4.5" fill="var(--sog-accent)" stroke="#fff" stroke-width="1.5"/>` : ''}</svg>`;
}
/** Ce qui suit la frappe, mis à jour SUR PLACE (SOG-0449 : on ne redessine pas ce que le doigt est en train de presser — les pastilles
 *  d'étape, remplacées à chaque saisie et à chaque sortie de champ, perdaient le clic qui suivait) : le titre, la ligne et la marque de
 *  chaque groupe, le déroulé, le croquis, « À compléter », les lignes des Lieux (titre et détail). Aucun bouton n'est remplacé ; seuls des textes et des attributs changent. */
/** Aucune ligne de l'itinéraire n'est à remplir ni à placer (lot 4 : la marque de l'en-tête « Itinéraire » suit ses lignes). */
function edItinOk(s, doc) {
  const {
    rows,
    lines
  } = edItinLines(s, doc),
    said = edPlaceTexts(s, rows, doc);
  return !lines.some(l => l.kind === 'place' && l.where !== 'out' && said.needs(rows[l.i]));
}

function edRefresh(s) {
  edSkelNoteCheck(s); // SOG-0664 : la note du squelette part à la première retouche
  const e = s.ed,
    doc = edDoc(e),
    q = sel => s.el.querySelector(sel);
  put(q('[data-edhead]'), [e.cadre.id || s.tt(TX.edNewTitle), e.cadre.title].filter(Boolean).join(' · '));
  putProp(q('[data-grp="skel"]'), 'hidden', !edSkelOn(e, doc)); // SOG-0664 : une chose écrite, le squelette n'est plus offert
  for (const k of ED.STEPS) {
    const ok = edStepOk(e, doc, k) && (k !== 'places' || edItinOk(s, doc)),
      mark = q(`[data-mark="${k}"]`);
    put(q(`[data-line="${k}"]`), edLine(s, doc, k));
    put(mark, ok ? '' : '!'); // lot 5 : plus de ✓, seul « ! » reste
    putData(mark, 'kind', ok ? 'ok' : 'warn');
  }
  const drow = (e.sel || 'start') === 'start' ? null : edDrawers(e).find(r => r.id === e.sel);
  if (drow) {
    const lines = edDrawerLines(s, drow, id => ED.refNow(id, e.base, e.places));
    put(q('[data-dline="texts"]'), lines.texts);
    const pv = edPilotView(s, doc, drow.id);
    for (const k of ['name', 'msg', 'brief', 'route']) put(q(`[data-pv${k}]`), pv[k]);
    if (drow.key === 'event') put(q('[data-dwemitter]'), edEventFrom(s, edDrawers(e), drow)); // SOG-0500 : d'où vient le message
    if (drow.key === 'refill') put(q('[data-dwrefill]'), edRefillLine(s, drow.rule)); // SOG-0521 : la règle suit la frappe
  }
  const dtodo = new Set(edDrawersTodo(doc).map(t => t.name));
  for (const d of e.veil ? [] : edMission(doc)?.drawers || []) {
    const mark = q(`[data-dmark="${d.rank}"]`),
      bad = dtodo.has(String(d.rank));
    put(q(`[data-dtitle="${d.rank}"]`), `${s.tt(EDTX.atDrawer, { n: d.rank })}${d.title ? ` · ${d.title}` : ''}`);
    put(q(`[data-dkey="${d.rank}"]`), edKeyLine(s, d, edDrawers(e)));
    put(mark, bad ? '!' : '');
    putData(mark, 'kind', bad ? 'warn' : 'ok');
  }
  // le croquis et la liste « À compléter » ne portent aucun bouton : leur contenu se remplace ; la carte du socle suit sur place
  const map = q('[data-atsketch]'),
    todo = q('[data-edtodo]'),
    btn = q('[data-edtodobtn]'),
    run = edTrialRun(s, doc),
    thumb = thumbHtml(s, doc, run) || `<p class="f-muted">${esc(s.tt(EDTX.atMapNone))}</p>`,
    list = edTodoHtml(s, doc),
    label = edTodoBtnHtml(s, doc);
  if (map && e.lastThumb !== thumb) map.innerHTML = e.lastThumb = thumb;
  e.mapFeats = edMapFeats(s, doc, run);
  edSrcPaint(s); // SOG-0506 : la fiche ouverte dit si son lieu est verrouillé par la base
  edMapShow(s);
  edProfile(s, doc); // SOG-0464 : le profil suit la route que la carte vient de recevoir (au plus un dessin par route : sa clé)
  if (run) {
    // l'essai : l'heure, le journal (des textes), l'état de chaque carte, le bouton « Ouvrir à la main » (le même élément)
    const log = q('[data-trlog]'),
      lines = edTrialLines(s, run).map(x => `<li>${esc(x)}</li>`).join(''),
      hand = q('[data-trhand]'),
      first = run.ok ? run.drawers.find(d => !d.open) : null;
    put(q('[data-trlabel]'), trAt(s, e.trial.min));
    if (log && e.lastLog !== lines) log.innerHTML = e.lastLog = lines;
    for (const d of run.ok ? run.drawers : []) {
      const st = q(`[data-trstate="${d.rank}"]`);
      put(st, trState(s, d));
      putData(st, 'open', d.open ? '1' : '');
    }
    if (hand) {
      put(hand, first ? s.tt(EDTX.trHandBtn, {
        n: first.rank
      }) : s.tt(EDTX.trHandNone));
      putProp(hand, 'disabled', !first);
    }
  }
  if (todo && e.lastTodo !== list) todo.innerHTML = e.lastTodo = list;
  // SOG-0480 : le titre et le détail de chaque ligne des Lieux disent la ligne EN COURS d'édition (un point pris dans la base, une
  // saisie), pas celle de l'ouverture ; sur place, la fiche ouverte n'est pas touchée (pas de second chemin de redessin)
  const places = q('[data-edplaces]');
  if (places) {
    const rows = e.places || ED.placesOf(doc),
      shown = edShown(e, rows),
      said = edPlaceTexts(s, rows, doc);
    rows.forEach((r, i) => {
      if (!shown[i]) return; // une ligne cachée par le voile n'a pas de ligne à l'écran
      for (const live of places.querySelectorAll(`[data-place="${i}"]`)) { // SOG-0482 : un lieu cité deux fois a deux lignes
        put(live.querySelector('.ms-plbody > b'), said.title(r));
        const od = live.dataset.at?.startsWith('out:') ? said.outDetail(r, i) :
          null; // lot 3 : « Hors itinéraire » dit ce qui cite le lieu
        put(live.querySelector('.ms-plbody > .f-muted'), od ? od.text : edSuiteText(s, doc, live.dataset.at) || said.detail(r, i));
        if (od) live.toggleAttribute('data-outbad', od.bad); // « ! » : rien ne cite ce lieu
        else live.toggleAttribute('data-needs', said.needs(r)); // « ! » : un lieu à remplir ou à placer
      }
    });
  }
  // le libellé du bouton : ses nœuds de texte seulement (le bouton reste le même élément)
  if (btn && e.lastTodoBtn !== label) btn.innerHTML = e.lastTodoBtn = label;
  edDraftSoon(s); // SOG-0486 : la frappe est gardée sur l'appareil (au plus un écrit par seconde)
}

/** La phrase d'une écriture refusée (SOG-0606) : « {tête} : {cause} », la cause dite par le cadre (ctx.writeFailText, qui range le texte
 *  brut et le nom du fichier au diagnostic) ; le texte brut du navigateur n'est jamais montré. Sans le cadre de SOG-0606 : la tête seule. */
function edFailText(s, x, head, file) {
  const h = s.tt(head);
  return s.ctx.writeFailText ? s.ctx.writeFailText(x, h, file) : h;
}

/** La cause seule d'une écriture refusée, dite par le cadre (ctx.writeFailure, rangée au diagnostic avec la tête et le fichier) ; '' sans
 *  le cadre de SOG-0606 (le texte brut n'est jamais montré). */
function edFailCause(s, x, head, file) {
  return s.ctx.writeFailure ? s.ctx.writeFailure(x, {
    head: s.tt(head),
    file
  }).text : '';
}

/** Le signe du cadre relâché (SOG-0607) : la séance n'est plus tenue en mémoire seulement — son brouillon est écrit, la mission
 *  enregistrée, ou la séance n'existe plus. Idempotent. */
function edMemDone(e) {
  const release = e?.memRelease;
  if (!release) return;
  e.memRelease = null;
  try {
    release();
  } catch {
    // le cadre n'a plus rien à relâcher
  }
}

/** Le registre retouché par l'éditeur : relu d'abord (un autre pilote a pu l'écrire), `change(doc)` → { doc } | { error } ; une seule
 *  écriture, sur l'appareil (elle part avec l'envoi groupé, SOG-0279). → '' ou le mot de l'échec. */
async function edRegister(s, change) {
  let got = await yamlFile(s.ctx, REGISTRY);
  if (got.why === 'late') got = await got.later;
  if (got.why && got.why !== 'missing') return got.err || s.tt(TX.regUnread);
  const out = change(got.doc && typeof got.doc === 'object' ? got.doc : {});
  if (out.error) return out.error === 'taken' ? s.tt(TX.edBlock_idTaken) : s.tt(TX.regStale);
  await s.ctx.data.put(REGISTRY, RG.withHeader(out.doc, globalThis.jsyaml), {
    module: 'missions'
  });
  s.rows = MS.readRegistry(out.doc).filter(x => !x.organisation).sort((a, b) => b.id.localeCompare(a.id));
  s.idx = null;
  return '';
}

/** « Enregistrer » : ce qui bloque est dit (famille, identifiant) ; sinon le fichier de la mission puis sa ligne du registre, écrits sur
 *  l'appareil par data.put (bornés aux écritures déclarées du module) ; ils partent avec l'envoi groupé (réponse de l'ergonome, 13 nov.).
 *  Un identifiant changé écrit un nouveau fichier ; l'ancien n'est jamais effacé, la ligne garde l'ancien identifiant (formerId). */
async function edSave(s) {
  const e = s.ed;
  if (!e || e.busy) return;
  const c = edSaveCadre(e),
    letter = edLetter(s, c.family),
    block = ED.blocking(c, {
      rows: allRows(s),
      letter,
      own: [e.origId, e.regId].filter(Boolean)
    });
  if (block.length) return s.ctx.notify(s.tt(TX[`edBlock_${block[0]}`], {
    l: letter
  }), 'warn');
  // audit 182 : « Enregistrer » sans rien toucher n'écrit rien (le fichier reste identique, octet pour octet)
  // (un brouillon repris compare au fichier lu à la reprise, `start` : SOG-0486)
  if (e.mode === 'edit' && ED.same(edDoc(e, c), e.start || e.base)) return s.ctx.notify(s.tt(TX.edSame), 'info');
  const path = e.mode === 'edit' && c.id === e.origId && e.path ? e.path : ED.pathFor(letter, c.family, c.id);
  if (!path) return s.ctx.notify(s.tt(TX.edBlock_idForm), 'warn');
  e.busy = true;
  draw(s);
  try {
    if (!globalThis.jsyaml) await edYamlReady();
    const doc = ED.withShownRoute(edDoc(e, c)); // SOG-0684 : route_order écrit depuis l'ordre montré
    await s.ctx.data.put(path, ED.yamlText(doc, globalThis.jsyaml), {
      module: 'missions'
    });
    s.tree?.add(path); // SOG-0365 : écrit sur cet appareil, il y est jouable
    edDraftDone(s, e); // SOG-0486 : la mission est écrite, son brouillon n'a plus lieu d'être
    const regErr = await edRegister(s, reg => {
      if (e.mode !== 'edit' || !e.regId) return ED.regAdd(reg, RG.entryOfMission(doc, path, undefined, RG.seriesRows(RG.entries(
        reg))));
      const list = Array.isArray(reg.missions) ? reg.missions : [],
        idx = cut(list[e.regIdx]?.id, 40) === e.regId ? e.regIdx : list.findIndex(x => cut(x?.id, 40) === e.regId);
      return ED.regEdit(reg, idx, e.regId, c, path);
    }).catch(x => edFailCause(s, x, EDTX.saveFailed, REGISTRY));
    if (state() !== s || s.ed !== e) return;
    // la mission enregistrée devient celle qu'on modifie (Enregistrer ne ferme pas l'éditeur)
    const line = RG.entries(regErr ? {} : (await yamlFile(s.ctx, REGISTRY)).doc || {}).find(x => x.row.id === c.id);
    Object.assign(e, {
      mode: 'edit',
      base: doc,
      start: null, // « Annuler » compare désormais au fichier enregistré
      cadre: ED.cadreOf(doc),
      teams: null,
      // le groupe « Lieux » resté déplié garde sa liste : ses lignes sont relues du fichier enregistré (sans cela la liste se vidait
      // jusqu'à ce qu'on replie et rouvre le groupe)
      places: e.step === 'places' ? ED.placesOf(doc) : null,
      placeEdit: -1,
      route: null,
      // la carte : plus de lieu choisi, plus de geste à annuler (un état d'avant désignerait les rangs de l'ancien fichier)
      mapWant: null, // le fond et la couche sont désormais ceux du fichier enregistré
      mapSel: -1,
      mapView: -1,
      mapRef: null,
      seekRows: null,
      chipSel: null,
      mapVertex: -1,
      mapUndo: null,
      mapRedo: null,
      tool: 'select',
      drawFor: '',
      plus: '',
      placeFor: -1,
      kwAt: -1,
      story: null,
      risks: null,
      riskEdit: -1,
      events: null,
      mapsAdd: null,
      drawers: null,
      drawerAsk: '',
      kinds: '',
      model: undefined, // le modèle est désormais celui du fichier enregistré
      modelOpen: false,
      path,
      origId: c.id,
      regIdx: line ? line.idx : e.regIdx,
      regId: line ? cut(line.raw.id, 40) : e.regId,
      pending: true
    });
    // SOG-0485 : le groupe resté déplié (Récit, Équipes, Risques, Chronologie) relit ses lignes du fichier enregistré — sans cela ses
    // champs se montraient vides (« le brief est vidé ») et ce qu'on y tapait ensuite n'était jamais écrit
    edLoadStep(e);
    s.ctx.notify(regErr ? s.tt(TX.edRegLater, {
      e: regErr
    }) : s.tt(TX.edSaved), regErr ? 'warn' : 'ok');
  } catch (x) {
    s.ctx.notify(edFailText(s, x, EDTX.saveFailed, path), 'err');
  } finally {
    e.busy = false;
    if (state() === s && s.ed === e) draw(s);
  }
}

/** Les lignes du groupe déplié de la fiche, lues du fichier à sa première ouverture et après « Enregistrer » (SOG-0485) ; des lignes
 *  déjà dans la séance sont gardées telles quelles (les retouches passent d'une étape à l'autre). Un groupe montré sans ses lignes
 *  dans la séance affichait des champs vides, et ce qu'on y tapait n'était jamais écrit. */
function edLoadStep(e) {
  // la première ouverture des Équipes, du Récit, des Risques et de la Chronologie lit ceux du fichier
  if (e.step === 'teams' && !e.teams) e.teams = ED.teamsOf(e.base);
  // les lieux lus du document au cadre déjà retouché (le départ et l'arrivée portent le nom saisi au Cadre)
  if (e.step === 'places' && !e.places) e.places = ED.placesOf(edDoc(e));
  if (e.step === 'story' && !e.story) e.story = ED.storyOf(e.base);
  if (e.step === 'risks' && !e.risks) e.risks = ED.risksOf(e.base);
  if (e.step === 'timeline' && !e.flow) e.flow = EF.read(e.base);
}

/** Les gestes de l'éditeur et ses entrées depuis le Registre. */
/** La commande touchée, retrouvée après le dessin (lot 6, plus de saut de page) : son sélecteur est fait de son `data-do` et de ses `data-*` d'identité. */
let ED_ANCHOR = null;
const ANCHOR_KEYS = ['at', 'i', 'sel', 'part', 'step', 'grp', 'tab', 'n', 'id', 'rank', 'kind', 'k', 'f', 'dir', 'first', 'key', 'model',
  'brick'
];

function anchorOf(b) {
  if (!b?.dataset?.do || b.closest('.ms-atfoot, .ms-attabs'))
    return null; // une commande collante (le pied, la rangée des onglets) ne bouge pas avec la page
  const q = v => String(v).replace(/["\\]/g, '\\$&');
  return ANCHOR_KEYS.reduce((sel, k) => b.dataset[k] !== undefined ? `${sel}[data-${k}="${q(b.dataset[k])}"]` : sel, `[data-do="${q(b.dataset.do)}"]`);
}

/** Avant un dessin de l'atelier : où est la page, et où est la commande touchée (null hors de l'atelier : un autre écran ne garde rien). */
export function edScrollKeep(s) {
  const was = s.ed && s.el?.querySelector?.('.ms-ed[data-pane=editor]'),
    a = ED_ANCHOR;
  ED_ANCHOR = null;
  if (!was) return null;
  const el = a ? s.el.querySelector(a) : null;
  return {
    y: window.scrollY,
    sel: a,
    top: el ? el.getBoundingClientRect().top : null
  };
}

/** Après le dessin : la page reprend sa place, puis se décale de ce que la commande touchée a bougé (la ligne touchée garde sa place à quelques pixels près) ;
 *  un changement d'onglet reprend la position de l'onglet d'arrivée. */
export function edScrollBack(s, keep) {
  if (!keep) return;
  const e = s.ed,
    tab = e?.tabGo;
  if (e) delete e.tabGo;
  const apply = () => {
    window.scrollTo(0, tab !== undefined ? tab : keep.y);
    const el = tab === undefined && keep.sel ? s.el.querySelector(keep.sel) : null;
    if (el && keep.top !== null) {
      const d = el.getBoundingClientRect().top - keep.top;
      if (Math.abs(d) > 1) window.scrollBy(0, d);
    }
  };
  apply();
  const y1 = window.scrollY;
  // la carte et le profil prennent leur hauteur un instant après le dessin : si personne d'autre n'a défilé la page entre-temps, elle reprend sa place une fois encore
  requestAnimationFrame(() => requestAnimationFrame(() => state() === s && s.ed === e && window.scrollY === y1 && apply()));
}

export function edClick(s, b) {
  ED_ANCHOR = s.ed ? anchorOf(b) : null;
  const r = s.reg,
    idx = Number.isInteger(+b.dataset.rid) ? +b.dataset.rid : -1,
    line = r?.lines.find(x => x.idx === idx);
  // SOG-0459 : dans l'atelier voilé, rien d'un tiroir ni de l'essai ne joue — même d'une page forgée
  if (s.ed?.veil && VEILED_OFF.has(b.dataset.do)) return;
  if (FV.act(s, b, FLOW_H)) return; // SOG-0620 : les gestes du déroulé (une ligne, « ＋ Événement », « Retirer cet événement »)
  switch (b.dataset.do) {
    case 'edcreate':
      return edOpen(s, 'new');
    case 'edmodify':
      return line && edOpen(s, 'edit', line);
    case 'eddup':
      return line && edOpen(s, 'dup', line);
    case 'eddraft': // SOG-0486 : « reprendre » un brouillon, depuis le registre (le bouton de la ligne du brouillon, module.js)
      return edResume(s, String(b.dataset.key || ''));
    case 'edsave':
      return edSave(s);
    case 'edkeeporder': // SOG-0684 : « Garder cet ordre » — la route de la séance devient l'ordre déduit ; ↶ la rend
      edMapRemember(s.ed);
      s.ed.route = ED.routeShown(edDoc(s.ed)).ids;
      return draw(s);
    case 'edtrial': { // « Essayer les clés » : le volet de l'essai prend la place de la fiche ; rien n'est écrit dans la mission
      const e = s.ed,
        m = edLocated(s, edDoc(e)).m, // le départ et l'arrivée situés par la base, comme la carte et l'essai (SOG-0625)
        full = TR.trialRun(m, {
          untilMin: TR.TRIAL.maxMin
        }),
        // le curseur va jusqu'au posé (ou à la dernière heure de repli), dix minutes de plus
        last = Math.max(full.landedMin ?? 120, ...(m?.drawers || []).map(d => Number.isFinite(d.key?.fallbackMin) ? d.key.fallbackMin : 0));
      e.trial = {
        on: true,
        min: 0,
        max: Math.min(TR.TRIAL.maxMin, Math.ceil(last) + 10),
        speed: m?.cruiseSpeedKt != null ? String(m.cruiseSpeedKt) : '',
        alt: m?.cruiseLevelFt != null ? String(m.cruiseLevelFt) : '',
        declares: true,
        hands: {},
        puts: [],
        putting: false
      };
      return draw(s);
    }
    case 'edtrialoff':
      s.ed.trial = null;
      return draw(s);
    case 'edtrreset':
      if (s.ed.trial) Object.assign(s.ed.trial, {
        min: 0,
        hands: {},
        puts: [], // « Recommencer » oublie aussi les poses de l'avion
        putting: false
      });
      return draw(s);
    case 'edtrput': // « Placer l'avion ici » : pris en main sur place (repris, il est lâché) ; le toucher suivant de la carte pose l'avion
      if (!s.ed.trial?.on) return;
      s.ed.trial.putting = !s.ed.trial.putting;
      return edMapShow(s);
    case 'edtrhand': { // « Ouvrir à la main » : le premier tiroir encore fermé, à la minute du curseur (le geste du pilote, dans l'essai)
      const e = s.ed,
        run = edTrialRun(s, edDoc(e)),
        d = run?.ok ? run.drawers.find(x => !x.open) : null;
      if (d && MS.DRAWER_IDS.includes(d.id)) e.trial.hands = {
        ...e.trial.hands,
        [d.id]: e.trial.min
      };
      return draw(s);
    }
    case 'edsel': { // une ligne de tiroir de l'itinéraire : sa fiche s'ouvre sous elle (jamais dans l'atelier voilé) ; celle d'un lieu se ferme
      const id = String(b.dataset.sel || '');
      s.ed.sel = !s.ed.veil && id !== 'start' && edDrawers(s.ed).some(r => r.id === id) ? id : 'start';
      if (s.ed.sel !== 'start') {
        s.ed.placeEdit = -1; // une seule fiche ouverte (SOG-0482)
        s.ed.mapSel = -1;
        s.ed.itAt = '';
      }
      s.ed.drawerAsk = '';
      s.ed.dopen = {};
      s.ed.kinds = '';
      if (s.ed.sel !== 'start') s.ed.tab =
        'itin'; // SOG-0620 : une ligne du déroulé ouvre la fiche du tiroir, dans l'onglet de l'itinéraire
      draw(s);
      return edSheetShow(s); // SOG-0467 : la fiche choisie vient à l'écran
    }
    case 'edkindopen': // « Changer la clé » d'un tiroir : LA MÊME fenêtre
      if (!edDrawerRow(s.ed)) return;
      return kwOpen(s, 'drawer');
    case 'edkindoff': // « Fermer » : la fenêtre se ferme, rien n'est créé ni changé
      return kwClose(s);
    case 'edkind':
      return edKind(s, b.dataset.key);
    case 'edmodel': // « Changer de modèle » / « Choisir un modèle » : la liste s'ouvre sous la ligne, retouché il la referme
      if (s.ed.veil) return;
      s.ed.modelOpen = !s.ed.modelOpen;
      if (s.ed.modelOpen && !s.ed.cat) edCatalog(s);
      return draw(s);
    case 'edmodeloff': // « Annuler » : la liste se referme, rien n'est changé
      s.ed.modelOpen = false;
      return draw(s);
    case 'edmodelpick':
      return edModelPick(s, b.dataset.model, b.dataset.own === '1');
    case 'edmodelsave': // « Enregistrer comme modèle » (l'atelier entier seulement)
      return edModelSave(s);
    case 'edbrick': { // une brique de la fenêtre : le tiroir naît d'elle, ou la clé du tiroir devient la sienne (une brique que le catalogue lu ne porte pas : rien)
      const brick = (s.ed.cat?.bricks || []).find(x => x.id === b.dataset.brick && DR.judgedKind(x.key));
      return brick ? edKind(s, brick.key, brick) : undefined;
    }
    case 'eddrdel': { // « Retirer ce tiroir », en deux temps : le second appui est inerte une seconde (comme pour un lieu cité)
      const e = s.ed,
        r = edDrawerRow(e);
      if (!r) return;
      if (e.drawerAsk !== r.id) {
        e.drawerAsk = r.id;
        e.drawerAskAt = Date.now();
        return draw(s);
      }
      if (Date.now() - e.drawerAskAt < ED.REMOVE_ARM_MS) return;
      e.drawers = e.drawers.filter(x => x !== r);
      e.sel = 'start';
      e.drawerAsk = '';
      s.ctx.notify(s.tt(EDTX.dwRemoved), 'ok');
      return draw(s);
    }
    case 'eddrgrp': { // « Les textes », « La suite de route » : un groupe de la fiche d'un tiroir se déplie et se replie
      const k = ['route', 'pilot', 'key'].includes(b.dataset.grp) ? b.dataset.grp : 'texts';
      s.ed.dopen = {
        ...(s.ed.dopen || {}),
        [k]: k === 'key' ? s.ed.dopen?.key === false : !s.ed.dopen?.[k] // « La clé » est ouverte d'office
      };
      return draw(s);
    }
    case 'eddrplaces': { // rien à choisir : la fiche du départ, ses Lieux dépliés (une zone ou un objet s'y crée)
      const e = s.ed;
      e.sel = 'start';
      e.step = 'places';
      if (!e.places) e.places = ED.placesOf(edDoc(e));
      draw(s);
      return s.el.querySelector('[data-atplaces]')?.scrollIntoView?.({
        block: 'nearest'
      });
    }
    case 'eddrstep': // SOG-0500 : une étape d'une suite touchée s'ouvre (une seule à la fois)
    case 'eddrstepadd': // « ＋ Étape » : un stationnaire, ce que la sorte devine ; il s'ouvre
    case 'eddrstepdel': // « Retirer l'étape »
      return edStepDo(s, b.dataset.do, +b.dataset.n);
    case 'eddrstopdel': { // un arrêt retiré de ceux qu'une arrivée demande
      const r = edDrawerRow(s.ed),
        n = +b.dataset.n;
      if (r && Number.isInteger(n) && n >= 0) r.stops = r.stops.filter((_, i) => i !== n);
      return draw(s);
    }
    case 'edroutedel': { // un lieu retiré de la route du départ (sa pastille, ou la ligne choisie de l'itinéraire)
      const n = +b.dataset.n,
        route = edRoute(s.ed);
      s.ed.chipSel = null;
      s.ed.itAt = ''; // la fiche reste ouverte sous la première ligne du lieu (il peut être passé « hors itinéraire »)
      // le départ en tête et l'arrivée en queue ne se retirent pas (une route sans départ n'a pas de sens) : leur croix n'est pas
      // donnée, et une page forgée ne les retire pas non plus
      if (Number.isInteger(n) && n >= ED.routeFree(route).lo && n <= ED.routeFree(route).hi) {
        edMapRemember(s.ed); // SOG-0542 : « Retirer de l'itinéraire » s'annule
        s.ed.route = route.filter((_, k) => k !== n);
      }
      return draw(s);
    }
    case 'eddrchipdel': { // un lieu retiré de la suite de route (sa pastille, ou la ligne choisie de l'itinéraire)
      const r = b.dataset.it ? edDrawerRowOf(s.ed, b.dataset.dr) : edDrawerRow(s.ed),
        n = +b.dataset.n;
      s.ed.chipSel = null;
      s.ed.itAt = '';
      if (r && Number.isInteger(n) && n >= 0) {
        edMapRemember(s.ed); // SOG-0542 : « Retirer de l'itinéraire » s'annule
        r.route = r.route.filter((_, i) => i !== n);
      }
      return draw(s);
    }
    case 'edtodo':
      s.ed.todoOpen = !s.ed.todoOpen;
      if (!s.ed.todoOpen) s.ed.todoAll = false; // refermée, la liste reprend sa forme courte
      return draw(s);
    case 'edtodomore': { // lot 7a : « Voir les n autres » déplie le reste dans le même panneau, puis disparaît ; le focus va au premier point déplié
      s.ed.todoAll = true;
      draw(s);
      const first = s.el.querySelector('[data-edtodo] .ms-lines > li:nth-child(8) .ms-todogo');
      first?.focus({
        preventScroll: true
      });
      return first?.scrollIntoView?.({
        block: 'nearest'
      });
    }
    case 'edtodogo': { // lot 6 : un point de « À compléter » mène à SA place — l'onglet, la ligne ou le groupe, le champ en main ; la liste se ferme
      const e = s.ed,
        li = b.closest('[data-todo], [data-dtodo]'),
        to = li ? edTodoTarget(s, li) : null;
      ED_ANCHOR = null;
      e.todoOpen = false;
      if (!to) return draw(s);
      e.tab = to.tab;
      if (to.step) {
        e.step = to.step;
        edLoadStep(e);
      }
      if (to.sel) { // la fiche d'un tiroir, son groupe ouvert
        Object.assign(e, {
          sel: to.sel,
          placeEdit: -1,
          mapSel: -1,
          itAt: '',
          drawerAsk: '',
          kinds: '',
          dopen: {
            [to.group]: true
          }
        });
      } else if (to.line) { // la ligne d'un lieu (le Départ, l'Arrivée, un lieu à placer), sa fiche ouverte
        const lb = s.el.querySelector(to.line);
        if (lb) Object.assign(e, {
          placeEdit: +lb.dataset.i,
          itAt: String(lb.dataset.at || '').slice(0, 60),
          sel: 'start',
          mapSel: +lb.dataset.i,
          mapVertex: -1
        });
      }
      draw(s);
      const el = to.focus ? s.el.querySelector(to.focus) : null;
      if (el) { // le champ en main, UN seul défilement (preventScroll puis scrollIntoView sous la rangée collante)
        el.focus({
          preventScroll: true
        });
        el.scrollIntoView({
          block: 'center'
        });
      } else if (to.sel) edSheetShow(s);
      else s.el.querySelector('[data-plform]')?.scrollIntoView?.({
        block: 'center'
      });
      return;
    }
    case 'edtab': { // un onglet : sur place, rien n'est perdu (les sections restent dans la page, la carte reprend sa taille)
      const k = ['itin', 'map', 'mission'].includes(b.dataset.tab) ? b.dataset.tab : 'itin';
      if (s.ed.tab === k) return;
      s.ed.tabY = {
        ...s.ed.tabY,
        [edTab(s.ed)]: window.scrollY
      }; // la position de l'onglet quitté est gardée
      s.ed.tab = k;
      s.ed.tabGo = s.ed.tabY[k] ?? 0; // et celle de l'onglet d'arrivée reprise (sa première visite : le haut)
      draw(s);
      return k === 'map' ? edMapShow(s) : undefined;
    }
    case 'edseeitin': // « Voir dans l'itinéraire » : l'onglet Itinéraire, la ligne du lieu choisie ; l'outil armé est lâché
      s.ed.tab = 'itin';
      s.ed.placeFor = -1;
      s.ed.tool = 'select';
      return draw(s);
    case 'edprof': // SOG-0464 : le repli « Profil » (au téléphone) ; le dessin se refait avec l'écran (edAfter)
      s.ed.profOpen = !s.ed.profOpen;
      return draw(s);
    case 'edmapfit': // « Recentrer » : la vue revient au cadre de la mission (rien n'est redessiné)
      return EM.fit();
    case 'edtool': // un outil de la carte pris en main : sur place (le bouton pressé n'est pas redessiné) ; le même outil repris le lâche
      if (s.ed.holdDone) { // le clic qui termine un appui long sur « Zone » : la forme a déjà changé
        s.ed.holdDone = false;
        return;
      }
      if (b.dataset.tool === 'zone' && edMapTool(s.ed) === 'zone' && !s.ed.drawFor) return edZoneFlip(s); // SOG-0471 : la forme change
      s.ed.tool = ['point', 'route', 'zone', 'object'].includes(b.dataset.tool) && s.ed.tool !== b.dataset.tool ? b.dataset.tool : 'select';
      s.ed.drawFor = ''; // un outil pris à la main ne pose plus pour un tiroir
      s.ed.placeFor = -1;
      s.ed.mapRef = null;
      return edMapShow(s);
    case 'edrefseek': // « Chercher » : le repère de ce nom (sur place : le bouton pressé n'est pas redessiné)
      return edRefSeek(s);
    case 'edrefgo': { // un candidat de la recherche choisi : la vue y va
      const e = s.ed,
        i = Number(b.dataset.i),
        r = Number.isInteger(i) && i >= 0 && Array.isArray(e.seekRows) ? e.seekRows[i] : null;
      return r ? edSeekGo(s, e, r) : undefined;
    }
    case 'edrefadd': { // « Ajouter comme point » : le repère touché devient un point tournant de la mission, à sa position, sous son nom
      const e = s.ed,
        r = edMapRef(e);
      if (!r) return edMapShow(s);
      const at = edPlaceFromBase(s, e, { // le chemin commun : un point de la base devient un lieu (SOG-0481)
        kind: 'pt',
        code: r.id,
        lat: r.lat,
        lon: r.lon,
        from: r.kind, // SOG-0506 : le genre du repère, la source du lieu
        rec: r // le repère de la carte (EM.refData l'a déjà passé par EM.publishable)
      });
      if (at < 0) return edMapShow(s);
      return edMapPick(s, e, at);
    }
    case 'eddrdraw': { // « Dessiner sur la carte » (une zone) ou « Poser sur la carte » (un objet) depuis la fiche d'un tiroir : l'outil
      // en main, la carte dépliée ; ce qui sera posé deviendra la clé de ce tiroir
      const e = s.ed,
        kind = b.dataset.kind === 'object' ? 'object' : 'zone';
      if (!edDrawerRow(e)) return;
      e.tool = kind;
      e.drawFor = e.sel;
      e.placeFor = -1;
      e.tab = 'map'; // lot 5 : « Placer sur la carte » mène à l'onglet Carte (au téléphone), l'outil armé
      draw(s);
      return s.el.querySelector('[data-atmap]')?.scrollIntoView?.({
        block: 'nearest'
      });
    }
    case 'edvertexdel': { // « Retirer ce sommet » : le sommet choisi du contour choisi (jamais sous trois)
      const e = s.ed,
        before = edPlaces(e),
        after = ED.removeVertex(before, edMapSel(e), edMapVertex(e));
      if (after === before) {
        s.ctx.notify?.(s.tt(EDTX.atVertexMin), 'warn');
        return edMapShow(s);
      }
      edMapRemember(e);
      e.places = after;
      e.mapVertex = -1;
      return draw(s);
    }
    case 'edzoneshape': { // la forme d'une zone, dans sa fiche : ronde → un contour de six sommets à son rayon ; contour → ronde
      const e = s.ed,
        i = +b.dataset.i;
      if (edHid(e, i)) return; // SOG-0459 : une ligne cachée n'est jamais retouchée
      const before = edPlaces(e),
        after = before[i]?.poly ? ED.toRound(before, i) : ED.toContour(before, i);
      if (after === before) return s.ctx.notify?.(s.tt(EDTX.plShapeNeeds), 'warn');
      edMapRemember(e);
      e.places = after;
      e.mapSel = i;
      e.mapVertex = -1;
      draw(s);
      return edMapFocus(e, i); // « Changer en polygone » cadre la vue sur la zone
    }
    case 'edmapundo': { // « Annuler le geste » : l'état d'avant le dernier geste de la carte — les lignes des Lieux, la route du
      // départ, la suite de route et la clé des tiroirs (edMapRemember) ; le lieu choisi le reste quand il existe encore à son rang
      // (le même identifiant, la même sorte), sinon plus aucun
      const e = s.ed,
        snap = e.mapUndo?.undo();
      if (!snap || !Array.isArray(snap.places)) return edMapShow(s);
      (e.mapRedo ||= createUndo(20)).push(edMapSnap(e)); // SOG-0471 : l'état d'après, pour « Rétablir »
      return edMapBack(s, e, snap);
    }
    case 'edmapredo': { // « Rétablir » (SOG-0471) : le dernier geste annulé est rejoué — l'état d'après revient, celui d'avant retourne à
      // « Annuler le geste » (la même pile, sans vider « Rétablir »)
      const e = s.ed,
        snap = e.mapRedo?.undo();
      if (!snap || !Array.isArray(snap.places)) return edMapShow(s);
      (e.mapUndo ||= createUndo(20)).push(edMapSnap(e));
      return edMapBack(s, e, snap);
    }
    case 'edskelpose': // SOG-0664
      return edSkelPose(s);
    case 'edskelpass': // SOG-0664 : rien n'est posé ; le groupe part, le Cadre s'ouvre
      s.ed.skelGone = true;
      s.ed.step = 'cadre';
      return draw(s);
    case 'edstep':
      if (!ED.OPEN.includes(b.dataset.step) && !(b.dataset.step === 'skel' && edSkelOn(s.ed))) return;
      // un groupe touché se déplie ; déjà déplié, il se replie (un seul à la fois)
      s.ed.step = s.ed.step === b.dataset.step ? '' : b.dataset.step;
      edLoadStep(s.ed);
      draw(s);
      // le groupe déplié vient à l'écran (sans faire sauter la page)
      return s.el.querySelector('[data-steps] [aria-current]')?.scrollIntoView?.({
        inline: 'nearest',
        block: 'nearest'
      });
    case 'edplace':
      if (edHid(s.ed, +b.dataset.i)) return; // SOG-0459 : une ligne cachée ne s'ouvre pas
      edPlaces(s.ed); // SOG-0472 : la liste est toujours montrée, les lignes de la séance naissent quand on en ouvre une
      s.ed.placeAsk = -1;
      {
        // SOG-0482 : la fiche s'ouvre sous la ligne TOUCHÉE (un lieu cité deux fois a deux lignes) ; la même ligne touchée la referme
        const i = +b.dataset.i,
          at = String(b.dataset.at || '').slice(0, 60),
          same = s.ed.placeEdit === i && (s.ed.itAt ? s.ed.itAt === at : b.dataset.first === '1');
        s.ed.placeEdit = same ? -1 : i;
        s.ed.itAt = same ? '' : at;
        s.ed.sel = 'start'; // une seule fiche ouverte : celle d'un tiroir se ferme
      }
      // la liste et la carte disent le même lieu : la ligne ouverte est le lieu choisi sur la carte (refermée : plus aucun)
      s.ed.mapSel = s.ed.placeEdit;
      s.ed.mapVertex = -1;
      draw(s);
      return edMapFocus(s.ed, s.ed.placeEdit);
    case 'edflowdrawer': // SOG-0620 : « ＋ Tiroir » du déroulé — la même fenêtre des briques, le tiroir créé à la fin
      if (s.ed.veil) return;
      if (!DR.blankDrawer(edDrawers(s.ed), s.ed.base)) return s.ctx.notify(s.tt(EDTX.dwMax), 'info');
      s.ed.kwAt = -1;
      return kwOpen(s, 'new');
    case 'edmapspropose':
      // les cartes attendues d'après les lieux tels qu'ils sont à l'écran (des entrées ; une proposition ne se fait qu'une fois)
      s.ed.mapsAdd = [...(s.ed.mapsAdd || []), ...ED.proposedMaps(edDoc(s.ed))];
      return draw(s);
    case 'edrisk':
      s.ed.riskEdit = s.ed.riskEdit === +b.dataset.i ? -1 : +b.dataset.i;
      return draw(s);
    case 'edriskok':
      s.ed.riskEdit = -1;
      return draw(s);
    case 'edriskdel':
      s.ed.risks = (s.ed.risks || []).filter((_, i) => i !== +b.dataset.i);
      s.ed.riskEdit = -1;
      return draw(s);
    case 'edriskadd':
      s.ed.risks = [...(s.ed.risks || ED.risksOf(s.ed.base)), {
        i: -1,
        hazard: '',
        consequence: '',
        mitigation: ''
      }].slice(0, ED.RISKS_MAX);
      s.ed.riskEdit = s.ed.risks.length - 1;
      draw(s);
      return s.el.querySelector(`[data-rkform="${s.ed.riskEdit}"] input`)?.focus();
    case 'edplaceok':
      s.ed.placeEdit = s.ed.placeAsk = -1;
      return draw(s);
    case 'edplacedel': {
      // SOG-0439 : un lieu encore cité se retire en deux temps (editor.js removePlace) ; le premier appui dit qui le cite
      // (le second, inerte une seconde ; la notification reste jusqu'à sa croix ou au second appui, qui la remplace)
      const i = +b.dataset.i,
        row = edPlaces(s.ed)[i];
      // SOG-0459 : dans l'atelier voilé, un lieu du fichier ne se retire pas sans dévoiler — la même phrase pour TOUS (un refus au cas
      // par cas serait un indice) ; un lieu ajouté dans la séance (i = -1) se retire librement
      if (s.ed.veil && row && row.i >= 0) return s.ctx.notify(s.tt(EDTX.veilLocked), 'warn', {
        key: 'missions-veil'
      });
      const note = {
          key: 'missions-place-cited',
          ms: 3600e3
        },
        r = ED.removePlace(s.ed.places, i, edCiteDoc(s.ed), s.ed.placeAsk ?? -1, Date.now() - (s.ed.placeAskAt || 0));
      if (r.wait) return;
      // SOG-0482 : TOUTE suppression d'un lieu se fait en deux temps, cité ou non (décision de l'ergonome : une saisie vide l'historique, et ↶ peut défiler hors
      // de vue : l'annulation est un confort, pas un filet) : le premier toucher change le libellé en « Supprimer quand même » (sans phrase quand rien ne cite
      // le lieu), le second supprime — inerte pendant la première seconde ; SOG-0542 : cette suppression s'annule ensuite (edMapRemember plus bas)
      if (row && !r.cited.length) {
        if (s.ed.placeAsk !== i) {
          s.ed.placeAsk = i;
          s.ed.placeAskAt = Date.now();
          return draw(s);
        }
        if (Date.now() - (s.ed.placeAskAt || 0) < ED.REMOVE_ARM_MS) return;
      }
      if (r.ask >= 0) {
        s.ed.placeAskAt = Date.now();
        s.ctx.notify(citedText(s.tt, row, r.cited), 'warn', note);
      } else {
        s.ed.placeEdit = -1;
        edMapRemember(s
          .ed); // SOG-0542 : la suppression d'un lieu s'annule (↶ le rend, avec toutes ses citations : elles se déduisent des lignes)
        s.ed.mapSel = -1;
        if (r.cited.length) s.ctx.notify(removedText(s.tt, row), 'ok', {
          key: note.key
        });
      }
      s.ed.places = r.rows;
      s.ed.placeAsk = r.ask;
      return draw(s);
    }
    case 'edplus': // le « ＋ » d'une ligne (sa bande, ou au-dessus de l'Arrivée) : son menu s'ouvre, ou se referme
      s.ed.plus = s.ed.plus === String(b.dataset.at || '') ? '' : String(b.dataset.at || '');
      return draw(s);
    case 'edplusadd': // un choix du menu du « ＋ » : le lieu ou le tiroir naît à la place que la ligne dit
      return edPlusAdd(s, b);
    case 'edplaceonmap': { // « Placer sur la carte » (la fiche d'un lieu « à placer ») : l'outil de la carte armé pour CE lieu, la carte à l'écran ; un toucher sur la carte le pose
      const e = s.ed,
        i = +b.dataset.i,
        r = edPlaces(e)[i];
      if (!r || edHid(e, i) || !['pt', 'target', 'rdv', 'zone', 'object'].includes(r.kind)) return;
      e.tool = r.kind === 'zone' ? 'zone' : r.kind === 'object' ? 'object' : 'point';
      e.placeFor = i;
      e.drawFor = '';
      e.mapRef = null;
      e.tab = 'map'; // lot 5 : « Placer sur la carte » mène à l'onglet Carte (au téléphone), l'outil armé
      draw(s);
      return s.el.querySelector('[data-atmap]')?.scrollIntoView?.({
        block: 'nearest'
      });
    }
    case 'edteamadd':
      s.ed.teams = [...(s.ed.teams || ED.teamsOf(s.ed.base)), {
        i: -1,
        name: '',
        service: '',
        type: '',
        role: ''
      }].slice(0, ED.TEAMS_MAX);
      draw(s);
      return s.el.querySelector(`[data-team="${s.ed.teams.length - 1}"] input`)?.focus();
    case 'edteamdel':
      s.ed.teams = (s.ed.teams || []).filter((_, i) => i !== +b.dataset.i);
      return draw(s);
    case 'edmapbase': { // « Fond » : Rapide ou Relief — le choix de l'auteur, écrit dans le fichier ; la carte est refaite sur place
      const base = EM.baseOf(b.dataset.base);
      s.ed.mapWant = {
        ...edMapWant(s.ed),
        base
      };
      for (const x of s.el.querySelectorAll('[data-maplook] [data-do=edmapbase]')) putAttr(x, 'aria-pressed', x.dataset
        .base === base);
      return edMapShow(s);
    }
    case 'edunveil': // « Dévoiler la mission complète » (SOG-0459) : la question du cadre, puis l'atelier entier
      return edUnveil(s);
    case 'edcancel':
      return edLeave(s);
  }
}

/** Les gestes qui ne jouent pas dans l'atelier voilé (SOG-0459) : l'essai des clés, les tiroirs, les cartes proposées (elles nomment
 *  les zones par leur rang). */
const VEILED_OFF = new Set(['edtrial', 'edtrhand', 'edtrput', 'edtrreset', 'eddrdel', 'eddrgrp', 'eddrplaces', 'eddrstopdel',
  'eddrstep', 'eddrstepadd', 'eddrstepdel',
  'eddrchipdel', 'eddrdraw', 'edmapspropose', 'edflowdrawer', 'edkind', 'edkindopen', 'edkindoff', 'edbrick', 'edmodel',
  'edmodeloff', 'edmodelpick', 'edmodelsave'
]);

/** Une clé ou une brique touchée dans la fenêtre des briques (SOG-0508) : sous « ＋ Tiroir », le tiroir suivant naît avec cette clé
 *  (DR.keyed : ce qu'elle devine) — d'une brique, avec son titre, son message et son heure de repli (CAT.drawerFrom) —, il est choisi, sa
 *  fiche s'ouvre, son titre en main, et une notification le dit, avec « Annuler » (edAddUndo) ; par « Changer la clé », la clé du tiroir
 *  devient celle-ci (la même sorte sans brique : rien ne change) — d'une brique, sa clé et ses réglages, les textes, la suite de route et
 *  l'heure de repli de l'auteur gardés. Une brique qui crée des lieux (SOG-0521 : la station de retardant d'un ravitaillement) les pose
 *  « à placer » dans les Lieux (CAT.posePlaces : un identifiant libre, aucune position, rien d'inventé) et sa clé les cite ; « Annuler »
 *  les retire avec le tiroir s'ils sont encore à placer. La fenêtre se ferme. Une sorte que DR.offered ne propose pas (une page forgée) :
 *  rien. */
function edKind(s, key, brick = null) {
  const e = s.ed;
  // SOG-0500 (c) : seulement ce que le choix propose (une sorte que le vol ne juge pas : la clé en cours du tiroir, rien d'autre)
  if (!['new', 'drawer'].includes(e.kinds) || !DR.offered(e.kinds === 'drawer' ? edDrawerRow(e)?.key || '' : '').some(t => t.key === key))
    return;
  const lang = s.ctx.lang?.() || 'fr',
    // SOG-0521 : les lieux que la brique crée, posés « à placer » ; la ligne de tiroir cite leurs identifiants
    posed = brick?.places?.length ? CAT.posePlaces(e.places || ED.placesOf(edDoc(e)), brick.places, e.base, lang) : null,
    places = posed ? posed.rows : e.places || ED.placesOf(edDoc(e)),
    idOf = k => posed?.map.get(k) || '';
  if (e.kinds === 'new' && DR.blankDrawer(edDrawers(e), e.base)) edMapRemember(
    e); // lot 4 : « ＋ Tiroir » s'annule (l'ordre des tiroirs et les lieux que la brique pose, compris)
  if (posed && (e.kinds !== 'new' || DR.blankDrawer(edDrawers(e), e.base))) e.places = posed.rows;
  if (e.kinds === 'new') {
    const blank = DR.blankDrawer(edDrawers(e), e.base),
      prev = e.sel || 'start';
    e.kinds = '';
    if (!blank) {
      s.ctx.notify(s.tt(EDTX.dwMax), 'info');
      return draw(s);
    }
    edDrawerRow(e);
    const row = brick ? CAT.drawerFrom(blank, brick, places, lang, idOf) : DR.keyed(blank, key, places);
    row.said = edSaid(s, row);
    // lot 4 : à la place que le « ＋ » a dite (jamais au milieu d'une route : après un tiroir et sa suite, ou avant le premier tiroir), sinon à la fin
    const at = Number.isInteger(e.kwAt) && e.kwAt >= 0 && e.kwAt <= e.drawers.length ? e.kwAt : e.drawers.length;
    e.kwAt = -1;
    e.drawers = [...e.drawers.slice(0, at), row, ...e.drawers.slice(at)];
    e.sel = row.id;
    e.drawerAsk = '';
    e.dopen = {
      texts: true
    };
    draw(s);
    s.ctx.notify?.(s.tt(EDTX.dwAdded, {
      n: e.drawers.indexOf(row) + 1,
      title: row.title || s.tt(EDTX[`dwKey_${row.key}`] || EDTX.dwKey_hand)
    }), 'ok', {
      key: 'missions-drawer-added',
      ms: 10000,
      action: {
        label: s.tt(EDTX.dwUndo),
        run: () => edAddUndo(s, e, row.id, prev, posed?.made || [])
      }
    });
    return s.el.querySelector('[data-drawer] [data-f=title]')?.focus();
  }
  const r = edDrawerRow(e);
  e.kinds = '';
  if (r && (r.key !== key || brick)) {
    edUndoClear(e); // une retouche de la fiche d'un tiroir : « Annuler le geste » n'a plus rien à rendre
    let next = DR.keyed(r, key, places);
    if (brick) { // une brique pour la clé : sa clé et ses réglages ; les textes, la suite de route et l'heure de repli de l'auteur restent
      const b = CAT.drawerFrom(r, brick, places, lang, idOf);
      next = {
        ...b,
        title: r.title,
        message: r.message,
        brief: r.brief,
        route: r.route,
        fallback: b.fallback !== '' && String(r.fallback ?? '') !== '' ? String(r.fallback) : b.fallback
      };
    }
    next.said = edSaid(s, next);
    e.drawers[e.drawers.indexOf(r)] = next;
  }
  draw(s);
  s.el?.querySelector('[data-drawer] [data-kindcur]')?.focus();
}

/** SOG-0508 : « Annuler » de la notification d'un tiroir que la fenêtre des briques a créé — le tiroir `id` est retiré, la ligne choisie
 *  redevient celle d'avant (`prev`, si elle est encore là ; sinon « Au départ »). Les lieux que sa brique a posés (`made`, SOG-0521) partent
 *  avec lui tant qu'ils sont des lignes de la séance encore « à placer » (un lieu placé depuis est à l'auteur : il reste). Rien si l'atelier
 *  a changé (une autre mission, l'atelier fermé) ou si le tiroir n'y est plus. */
function edAddUndo(s, e, id, prev, made = []) {
  if (state() !== s || s.ed !== e || e.veil || !Array.isArray(e.drawers) || !e.drawers.some(r => r.id === id)) return;
  e.drawers = e.drawers.filter(r => r.id !== id);
  if (made.length && Array.isArray(e.places)) e.places = e.places.filter(p => !(p && p.i === -1 && made.includes(p.id) && CAT.unplaced(p)));
  if (e.sel === id) e.sel = e.drawers.some(r => r.id === prev) ? prev : 'start';
  e.kinds = '';
  e.drawerAsk = '';
  draw(s);
}

/** « Dévoiler la mission complète » (SOG-0459) : la question du cadre (« Dévoiler » / « Garder le secret ») ; sur oui, l'atelier
 *  d'aujourd'hui, entier — les saisies de la séance voilée sont gardées ; une mission qui ne cachait rien (aucun tiroir, aucune ligne
 *  cachée) le dit. Dévoiler n'est pas une saisie : la mission n'en devient pas « changée » (edDirty ne lit que le document). */
async function edUnveil(s) {
  const e = s.ed;
  if (!e?.veil) return;
  if (!(await s.ctx.ask(s.tt(EDTX.veilAsk), {
      ok: s.tt(EDTX.veilOk),
      cancel: s.tt(EDTX.veilKeep)
    }))) return;
  if (state() !== s || s.ed !== e) return; // l'écran a changé pendant la question
  const nothing = !DR.drawerRowsOf(e.base).length && !(e.veilHide || []).length;
  e.veil = false;
  e.sel = 'start';
  draw(s);
  if (nothing) s.ctx.notify(s.tt(EDTX.veilNothing), 'info');
}

/** Vrai quand la mission de l'atelier porte un changement non enregistré : son document n'est plus celui de l'ouverture (une
 *  mission neuve ou une copie : `start`, pris à l'ouverture) ni celui du dernier enregistrement (`base`). */
function edDirty(e) {
  return !ED.same(edDoc(e), e.start || e.base);
}

/** Déclare l'atelier au cadre (SOG-0458, `ctx.unsaved`) : la fonction que le cadre interroge au moment de quitter lit l'état À CE MOMENT-LÀ —
 *  vraie seulement si l'atelier est ouvert ET modifié (après « Enregistrer » l'état est à jour, un atelier fermé dit faux). Idempotente :
 *  la même clé côté cadre, une déclaration ne s'ajoute pas à l'autre. */
function edDeclare(s) {
  edYaml(); // le brouillon s'écrit tout de suite à la sortie : js-yaml est déjà là (jamais attendu au moment de quitter)
  // SOG-0486 + décision de l'ergonome (19 nov.) : un brouillon GARDÉ ne perd rien — la fonction dit FAUX quand tout ce qui a changé est dans le
  // brouillon (edDraftWrite l'écrit à l'instant, au besoin) ; sans brouillon (texte au-delà de la borne, clé hors forme, écrit refusé,
  // « Enregistrer » en cours) elle dit vrai et le cadre pose sa question (sans option : elle ne parle pas d'un brouillon)
  s.ctx.unsaved?.(() => !!s.ed && edDirty(s.ed) && (s.ed.busy || !edDraftWrite(s, s.ed)));
}

let YAML_LOAD = null; // le chargement de js-yaml en cours (une seule promesse partagée) ; null quand il n'y en a pas, ou après un échec
/** Charge js-yaml (une seule fois, une seule promesse pour tous) : rend le lecteur (`globalThis.jsyaml`) dès qu'il est là. Un échec REJETTE
 *  avec l'erreur de l'import et la promesse ratée est oubliée : l'appel suivant retente l'import. */
function edYamlReady() {
  if (globalThis.jsyaml) return Promise.resolve(globalThis.jsyaml);
  YAML_LOAD ??= import(new URL('../../frame/lib/js-yaml.min.js', import.meta.url).href).then(() => globalThis.jsyaml, err => {
    YAML_LOAD = null;
    throw err;
  });
  return YAML_LOAD;
}

/** Charge js-yaml (le texte du brouillon) sans l'attendre : l'atelier l'appelle à son ouverture. Jamais d'exception. */
function edYaml() {
  // un préchargement qui échoue ne laisse aucun rejet sans main : l'usage qui a besoin du lecteur le redemande
  if (!globalThis.jsyaml) edYamlReady().catch(() => 0);
}

/** « Annuler » (SOG-0454, SOG-0458) : quitte l'atelier et rend le registre ; avec un changement non enregistré, la question du cadre
 *  d'abord (`ctx.askLeave()` : les mots du cadre, « Quitter sans enregistrer » / « Rester », une promesse vraie quand on quitte) — rien
 *  n'est quitté sans le oui. L'atelier fermé, la déclaration au cadre est retirée : aucune seconde question. */
async function edLeave(s) {
  const e = s.ed;
  if (!e) return;
  let kept = false;
  if (edDirty(e)) {
    // le brouillon d'abord : écrit à l'instant, il garde tout ce qui a changé — rien à demander (décision de l'ergonome, 19 nov.)
    if (!globalThis.jsyaml) await edYamlReady().catch(() =>
      0); // sans le lecteur, aucun brouillon ne s'écrit : la sortie retombe sur la question du cadre, jamais sur rien
    if (state() !== s || s.ed !== e) return;
    // SOG-0607 : tant que le brouillon est refusé, rien ne garde le travail — la question du cadre est posée (jamais au changement de module)
    kept = !e.busy && !e.draftRefused && edDraftWrite(s, e);
    if (!kept && !(await s.ctx.askLeave())) return;
  }
  if (state() !== s || s.ed !== e) return; // l'écran a changé pendant la question
  s.ed = null;
  if (!kept) edDraftLast(s, e); // sans brouillon écrit, la sortie essaie une dernière fois (edDraftKeep) ; un brouillon gardé l'est déjà
  if (!kept) edMemDone(e); // SOG-0607 : quittée sans brouillon gardé, la séance n'est plus en mémoire (le signe du cadre part)
  s.ctx.unsaved?.(null); // l'atelier n'existe plus : plus rien à garder (le cadre ne pose pas une seconde question)
  draw(s);
  if (s.reg) regLoad(s);
  if (kept) edDraftSaid(s, e); // une seule fois, au départ de l'atelier, et seulement quand l'écrit est CONFIRMÉ (SOG-0607)
}

// ---------------------------------------------------------------- le brouillon (SOG-0486 ; voir l'en-tête, « Le brouillon »)
const DRAFT_MS = 1000; // au plus un écrit du brouillon par seconde
// la clé de la note « Brouillon non gardé : … » (SOG-0607) : l'écrit confirmé la retire avant de dire « Brouillon gardé » (jamais les deux
// à l'écran ensemble)
const DRAFT_NOTE = 'missions:draftRefused';
// la séance d'un atelier laissé par le démontage du module : rouverte au retour (SOG-0607) ; jamais après « Annuler » ni « Enregistrer »
let KEPT_ED = null;
let DRAFT_LIVE = null; // l'état du module dont l'atelier écrit un brouillon : le démontage l'écrit une dernière fois

/** Le cadre tel qu'« Enregistrer » l'écrit (identifiant et famille en majuscules) : le même pour la mission et pour son brouillon. */
function edSaveCadre(e) {
  return {
    ...e.cadre,
    id: e.cadre.id.trim().toUpperCase(),
    family: e.cadre.family.trim().toUpperCase()
  };
}

/** Demande un écrit du brouillon (après un dessin, une frappe) : un seul en attente à la fois, fait une seconde plus tard. */
function edDraftSoon(s) {
  const e = s?.ed;
  if (!e) return;
  DRAFT_LIVE = s;
  if (e.draftTimer) return;
  e.draftTimer = setTimeout(() => {
    e.draftTimer = 0;
    edDraftKeep(s, e);
  }, DRAFT_MS);
}

/** Écrit le brouillon de la séance `e` : seulement si l'atelier est « changé » (edDirty, le test de la question de sortie) et si son
 *  document n'est pas celui du dernier écrit ; rien pendant « Enregistrer ». `last` : la sortie de l'atelier (la séance n'est plus
 *  l'écran en cours). Un texte au-delà de la borne (draft.js) n'est pas écrit. */
async function edDraftKeep(s, e, last = false) {
  clearTimeout(e.draftTimer);
  e.draftTimer = 0;
  if (!last && (state() !== s || s.ed !== e)) return;
  if (e.busy || !edDirty(e)) return;
  const gen = e.draftGen || 0; // « Enregistrer » pendant l'attente ci-dessous : cet écrit n'a plus lieu d'être
  if (!DF.keyOf(e.mode, e.origId)) return;
  if (!globalThis.jsyaml) await edYamlReady();
  if ((e.draftGen || 0) !== gen || e.busy) return;
  edDraftWrite(s, e);
}

/** L'écrit du brouillon, SANS attente (js-yaml déjà chargé) : → vrai quand le brouillon de la séance garde le document tel qu'il est — il
 *  vient d'être écrit (la demande part, le refus d'après remet `draftDoc` à zéro : le prochain changement réessaie) ou l'était déjà ;
 *  faux sans brouillon : clé hors forme, js-yaml absent, texte au-delà de la borne (draft.js). Sert la sortie : la question du cadre et
 *  celle d'« Annuler » ne sont posées que si ce brouillon n'existe pas. */
function edDraftWrite(s, e) {
  const key = DF.keyOf(e.mode, e.origId),
    c = edSaveCadre(e),
    doc = edDoc(e, c);
  if (!key) return false;
  if (e.draftDoc && e.draftKey === key && ED.same(doc, e.draftDoc)) return true;
  if (!globalThis.jsyaml) return false;
  let text = '';
  try {
    text = ED.yamlText(doc, globalThis.jsyaml);
  } catch {
    return false;
  }
  const rec = DF.draftOf({
    key,
    mode: e.mode,
    title: c.title,
    text
  });
  if (!rec) return false;
  e.draftDoc = doc;
  e.draftKey = key;
  // SOG-0607 : la promesse de CET écrit reste sur la séance : vraie quand il est CONFIRMÉ, fausse quand il est refusé (« gardé » ne se dit qu'après)
  e.draftWrite = Promise.resolve().then(() => s.ctx.data.put(DF.draftPath(key), rec, {
    module: 'missions'
  })).then(() => {
    DF.pruneDrafts(s.ctx, key).catch(() => 0); // SOG-0486 : au-delà de 40 brouillons, les plus anciens s'effacent (jamais celui-ci)
    edMemDone(e); // SOG-0607 : écrit et confirmé, le travail n'est plus en mémoire seulement
    if (e.draftRefused) { // un refus a été dit : l'écrit confirmé le clôt et le dit (une fois)
      e.draftRefused = false;
      edKeptSay(s, e, doc);
    }
    return doc; // le document que cet écrit a confirmé (edDraftSaid le lit)
  }, x => {
    edDraftFailed(s, e, doc, x);
    return false;
  });
  return true;
}

/** « Brouillon gardé » (une notification), SEULEMENT quand le dernier écrit du brouillon de la séance est CONFIRMÉ (SOG-0607) : un écrit
 *  refusé ne dit jamais « gardé » (il a dit « Brouillon non gardé : … », edDraftFailed). */
function edDraftSaid(s, e) {
  (e.draftWrite || Promise.resolve(false)).then(doc => {
    if (doc) edKeptSay(s, e, doc);
  }).catch(() => 0);
}

/** Dit « Brouillon gardé » pour le document `doc` CONFIRMÉ, une seule fois pour ce document : la sortie et la fin d'un épisode de refus
 *  peuvent confirmer le même écrit (un démontage suivi d'un remontage) — il ne se dit pas deux fois. Un refus remet le compte à zéro. */
function edKeptSay(s, e, doc) {
  if (e.keptSaid === doc) return;
  e.keptSaid = doc;
  try {
    s.ctx.dismissNote?.(DRAFT_NOTE); // le refus d'avant n'est plus vrai : sa note part (SOG-0607)
    s.ctx.notify(s.tt(EDTX.draftKept), 'info');
  } catch {
    // le cadre n'a plus d'écran où le dire : rien de plus à faire
  }
}

/** L'écrit du brouillon est REFUSÉ (SOG-0607) : le prochain changement réessaie, et l'auteur l'apprend — « Brouillon non gardé : {cause} »
 *  (la cause du cadre, ctx.writeFailText), une note d'erreur, au PREMIER refus d'un épisode seulement, jamais en silence ; tant que le refus
 *  dure, l'atelier ne montre rien de plus : c'est le signe du cadre (ctx.memoryOnly : « Travail non gardé : brouillon de la mission. … »,
 *  le point du ⚙, la pastille), déclaré tant que la séance vit, relâché au premier écrit confirmé (edMemDone) ; « Mission non enregistrée »
 *  reste la tête de l'échec du bouton « Enregistrer ». */
function edDraftFailed(s, e, doc, x) {
  if (e.draftDoc === doc) e.draftDoc = null;
  e.keptSaid = null; // un refus : le prochain écrit confirmé se dira de nouveau
  if (e.draftRefused)
    return; // un épisode de refus se dit une fois ; un écrit confirmé le clôt (edDraftWrite), un nouveau refus le dit de nouveau
  e.draftRefused = true;
  // le signe du cadre, seulement pour une séance qui vit (l'atelier ouvert, ou gardé au démontage) : une séance quittée n'est plus en mémoire
  if (!e.memRelease && ((state() === s && s.ed === e) || KEPT_ED === e)) e.memRelease = s.ctx.memoryOnly?.(EDTX.draftWhat, x) || null;
  try {
    s.ctx.notify(edFailText(s, x, EDTX.draftNotKept, DF.draftPath(e.draftKey || DF.keyOf(e.mode, e.origId))), 'err', {
      key: DRAFT_NOTE
    });
  } catch {
    // le cadre n'a plus d'écran où le dire : rien de plus à faire
  }
}

/** La sortie de l'atelier (« Annuler », le démontage) : un atelier changé écrit son brouillon une dernière fois ; un atelier revenu
 *  à son point de départ efface le brouillon que CETTE séance a écrit ou repris (il ne garderait qu'un état abandonné). */
function edDraftLast(s, e) {
  if (edDirty(e)) {
    if (!e.busy && edDraftWrite(s, e)) return true;
    edDraftKeep(s, e, true);
    return false;
  }
  clearTimeout(e.draftTimer);
  e.draftTimer = 0;
  if (e.draftKey) DF.dropDraft(s.ctx, e.draftKey);
  return false;
}

/** « Enregistrer » a écrit la mission : le brouillon de la séance (sa clé d'AVANT l'enregistrement : « new » pour une création) est
 *  effacé, et l'écrit en attente oublié. */
function edDraftDone(s, e) {
  clearTimeout(e.draftTimer);
  e.draftTimer = 0;
  const key = DF.keyOf(e.mode, e.origId);
  for (const k of new Set([key, e.draftKey].filter(Boolean))) DF.dropDraft(s.ctx, k);
  e.draftGen = (e.draftGen || 0) + 1;
  e.draftDoc = null;
  e.draftKey = '';
  edMemDone(e); // SOG-0607 : la mission est enregistrée, elle n'est plus tenue en mémoire seulement
}

/** « Reprendre » un brouillon (SOG-0486, `data-do="eddraft"`, depuis le registre) : le brouillon de la clé lu et validé (draft.js
 *  readDraft) ; une modification demande la ligne de sa mission au registre (sinon : la mission n'y est plus) ; l'atelier s'ouvre dans
 *  le mode du brouillon (edOpen, `draft`), « changé ». Une clé hors forme, un atelier déjà ouvert : rien. */
async function edResume(s, key) {
  const path = DF.draftPath(key);
  if (!path || s.ed) return;
  if (!globalThis.jsyaml) await edYamlReady();
  const d = DF.readDraft(await Promise.resolve().then(() => s.ctx.data.get(path)).catch(() => null), globalThis.jsyaml);
  if (state() !== s || s.ed) return;
  if (!d || d.key !== key) return s.ctx.notify(s.tt(EDTX.draftUnread), 'warn');
  if (d.mode === 'edit') {
    const line = (s.reg?.lines || []).find(x => x.row?.id === key);
    if (!line) return s.ctx.notify(s.tt(EDTX.draftGone, {
      id: key
    }), 'warn');
    await edOpen(s, 'edit', line, d.doc);
  } else await edOpen(s, d.mode, null, d.doc);
  if (state() === s && s.ed?.draftKey === key) s.ctx.notify(s.tt(EDTX.draftBack), 'info');
}
