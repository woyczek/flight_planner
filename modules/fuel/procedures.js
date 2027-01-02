// V3 fuel — le bloc « Procédures » de la préparation (V3_SPECIFICATION § 10.20, § 10.23, § 10.29 d et e) : la carte des deux côtés
// (piste, SID, STAR, approche), la ligne « lu le … · Relire », le choix du pilote, la lecture à la demande des procédures d'un
// terrain et ce que « Charger mon OFP » y met. Sorti de module.js : l'écran garde le déroulé des pas, le devis, la progression et
// l'écriture du vol ; ici seulement les procédures choisies et leur affichage.
//
// Interface étroite (createProcedures(host) → api) :
//   host = {
//     ctx,                 contexte du montage (t, notify, aerodb)
//     flight(),            le vol courant (objet remplacé à chaque écriture : toujours relu, jamais gardé)
//     route(),             sa route, créée si le vol n'en a pas encore
//     body(), plan(),      le corps de l'écran (null une fois démonté), vrai si c'est l'écran Devis
//     started(),           le vol est-il démarré
//     key(),               clé des choix et des terrains (procsKey de module.js) : changée, la carte est relue
//     gone(),              le montage a-t-il été démonté ou remplacé
//     pending(),           l'écran attend-il encore le registre des aéronefs et les fiches (le focus ne se pose pas avant)
//     save(),              écrit le vol (saveFlight)
//     settled(),           fin d'une série de choix (400 ms sans nouveau choix) : un seul devis, une seule écriture
//     drop(),              les procédures lues du vol sont périmées (le chemin du devis est à relire)
//     refresh(),           redessine l'écran (devis compris)
//     zoneGap(icao),       la ligne « zone manquante » d'un terrain sans procédures, '' tant qu'elle n'est pas connue (SOG-0143)
//     procState(icao)      l'état des procédures de son État : { readable, demand } ou null tant qu'il n'est pas connu (SOG-0157)
//     adState(icao)        ce que la page sait du code : 'unknown' (la base ne le connaît pas), 'pending', 'known' (SOG-0688)
//     typed(side)          SOG-0703 : le code complet tapé dans le champ du côté ('dep' | 'arr') que le vol ne tient pas encore, '' sinon
//   L'aide de l'approche choisie (SOG-0176) : sous les listes de l'arrivée, « ILS 25 · DO 109.35 · axe 246° · DME » quand l'approche
//   est un ILS ou un LOC (son identifiant ARINC : I…, L…) et que la base porte l'ILS de sa piste (aerodb.navaids, kind ILS, même
//   terrain, même piste) ; aucune ligne sinon, rien d'inventé.
//   }
//   api = { sync, render, reset, choose, read, onChange, focus, applyFocus, textModel, snapshot, applyOfp, groundRetry, stop }
//
// La lecture du sol (SOG-0135, AeroDb.groundStatus) : la ligne discrète d'un terrain lu dit « Lecture du sol en cours… », « Sol lu » ou
// « Sol non lu : <raison> · Réessayer » (fetchGround, le sol seul) dans les mots du panneau Sol de la Carte ; SOG-0841 (2a) : ses
// procédures lues et son sol jamais tenté (procs: true), « Sol pas encore lu · Lire le sol » (le même geste) ; le poste occupé (busy),
// la phrase d'attente du cadre (ctx.launcher.busy.text), sans bouton ; rien tant qu'il n'est ni lu ni tenté et que ses procédures ne
// le sont pas.
//
// État : un seul objet par terrain (ads : fiches montrées au dernier dessin, comptes de la dernière lecture). La carte se met à
// jour sur place : quand seules les listes changent, les options des listes existantes sont remplacées, le focus n'est jamais
// déplacé ; la structure n'est refaite que si le terrain, le départ du vol ou la présence d'une liste de transition change.
import {
  isIcao,
  isIcaoAlpha
} from '../../frame/lib/ad_field.js'; // SOG-0468 (2) : les règles nommées du code de terrain
import * as CF from '../../frame/lib/current_flight.js';
import {
  faultWords
} from '../../frame/lib/fault_text.js'; // alpha 7 : la phrase d'une faute du lanceur (la lecture du sol)
import {
  svg
} from '../../frame/lib/icons.js'; // SOG-0906 : « Choisir sur la carte » en symbole au téléphone
import {
  fold as foldHtml
} from '../../frame/lib/fold.js'; // SOG-0718 : le pli commun de la suite (renommé : createProcedures a SA fonction fold(side), le pli de la carte, qui masquerait l'import)
import * as PR from '../../frame/lib/procedures.js';
import * as CN from '../../frame/lib/chart_notes.js'; // SOG-0821 : ce que la carte publiée d'une approche imprime (avec la Carte)
import * as AT from './app_trans.js'; // SOG-0751 : la transition d'approche qui commence au dernier point connu de l'arrivée
import * as RT from '../../frame/lib/route_text.js';
import {
  gcNm
} from '../../frame/lib/geo.js'; // SOG-0569 : la distance de la règle de la liaison (celle de la Carte, procs.js procGap)
import {
  adLabel
} from '../../frame/lib/adnames.js';
import {
  components as windComponents,
  runwayAxis,
  severity as windSeverity,
  crossOver,
  LIMITS as WIND_LIMITS
} from '../../frame/lib/wind.js';
import {
  fmtDayZ
} from '../../frame/lib/time.js';
import {
  TX
} from './procedures_texts.js';
import * as PRD from './proc_read.js'; // SOG-0948 : la lecture à la demande, partagée avec la Carte
import {
  keptPersonal
} from '../data/model_sets.js'; // la coche « usage personnel » mémorisée (cache/data/personal.json), règle du module Données

/** Champs de chaque côté de route.procedures. */
export const PROC_FIELDS = {
  dep: ['rwy', 'sid', 'trans'],
  arr: ['rwy', 'star', 'trans', 'app', 'appTrans']
};
/** Vrai si un côté de la vue des procédures porte un choix (une piste, une procédure, ou « aucune »). */
export const sideChosen = o => !!o && Object.values(o).some(v => v === null || typeof v === 'string' && v !== '');
/** Un côté sans champ vide : { rwy: '23', sid: null } ; undefined retiré. */
export const cleanSide = o => Object.fromEntries(Object.entries(o || {}).filter(([, v]) => v !== undefined && v !== ''));

/** Marque d'une procédure en conflit avec la piste choisie, après « périmé » : orange, jamais un mot. */
const PROC_CONFLICT = ' ⚠';
/** Délai (ms) sans nouveau choix avant d'écrire le vol et de refaire le devis : des choix faits à la suite sont écrits une fois. */
const SETTLE_MS = 400;

/** Échappe un texte pour le HTML. */
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
/** Côté d'une valeur de route.procedures laissée telle quelle : un « aucune » posé sur tout le côté (null) n'est pas changé. */
const keep = x => x === null ? null : cleanSide(x);

/** Lecture de Little Navmap en cours (SOG-0210), hors de l'instance comme `reading` : { icao, at (début, ms) }, null sinon. SOG-0432 :
 *  la marque a un âge, dit quand un second geste la rencontre, et une borne (LNM_PAGE_MAX_MS) au-delà de laquelle elle est rendue d'office
 *  (aerodb.fetchLnm est borné à 120 s : sa réponse est alors venue ou ne viendra plus). */
let lnmReading = null;
const LNM_PAGE_MAX_MS = 150000;
/** SOG-0374 : lecture du paquet du Royaume-Uni en cours (l'OACI, null sinon) et la dernière réponse de chaque terrain, dite dans sa ligne
 *  ({ k: 'ok' | 'not-personal' | 'no-package' | 'fail', n, m }), hors de l'instance comme `reading`. */
let ukReading = null;
const ukDone = new Map();
/** Ce que l'appareil a mémorisé de la coche « usage personnel » (module Données, Réglages › Sources). */
const PERSONAL_DOC = 'cache/data/personal.json';
/** L'instance du montage vivant : la fin d'une lecture lui est rendue même si elle a commencé sous un autre montage. */
let live = null;

/** Feuille de style de la carte (ajoutée à celle de module.js) : une grille fixe, la même des deux côtés (sous-grille de la boîte),
 *  piste · procédure · transition, dès 480 px de conteneur (la vue double à 1280 en a environ 515) ; une seule colonne en dessous, ou
 *  quand la grille déborderait (fu-one, posé par fitGrid : « jamais coupé » prime). Une liste est au moins aussi large que son libellé
 *  le plus long (colonnes minmax(max-content, 1fr)) : aucun libellé n'est coupé. */
export const PROC_STYLE = `
[data-module="fuel"] .fu-procbox{display:block}
[data-module="fuel"] .fu-proc{padding:6px 0;border-top:1px solid var(--sog-border)}
[data-module="fuel"] .fu-proc:first-child{border-top:0}
/* K3788 (l'ergonome, 2 janv. 2027) : dans la ligne repliée, « à choisir » (fu-procsum) et le code ne rétrécissent jamais ; seul le nom du terrain cède, avec « … ».
   K3836 (l'ergonome, 2 janv. 2027, F72 rouge : « périmé » écrit par-dessus « Arrivée LFML ») : jamais deux textes l'un sur l'autre. Ligne 1 : le repli, le mot et le
   code (jamais coupés), le nom (lui seul cède), la marque d'état, le bouton de la carte ; quand le nom a cédé en entier et que la ligne ne tient toujours pas, le
   résumé (ou « à choisir ») passe ENTIER sur la ligne 2 (fu-sum2, posé par fitTitles), rien n'est coupé. */
/* l'en-tête d'un côté : repli, « Départ LFRS Nantes Atlantique », « Choisir sur la carte » (un seul geste) */
[data-module="fuel"] .fu-proctitle{display:flex;align-items:center;column-gap:.4em;min-height:var(--sog-touch,44px);font-size:1.05em;cursor:pointer}
/* SOG-0906 (l'ergonome, 10/12) : le NOM du terrain cède le premier (rétrécit mille fois plus vite que la phrase), « Départ » et le
   code restent entiers (la taille mini de l'en-tête du côté) ; min-width:0 (SOG-1041, K3788) : sans lui, la boîte ne cédait pas sous son contenu,
   le nom long et le bouton de la carte sortaient du cadre */
[data-module="fuel"] .fu-procad{flex:1 1 auto;display:flex;align-items:baseline;column-gap:.3em;white-space:nowrap}
[data-module="fuel"] .fu-procad>.fu-prochead,[data-module="fuel"] .fu-procicao{flex:none}
/* K3836 : le nom ne compte pas dans la taille de l'en-tête (width:0) ; il prend la place qui reste et cède avec « … ». L'en-tête, lui, ne descend
   jamais sous « Départ » et le code (sa taille mini) : il ne peut plus passer sous la marque ni sous le résumé */
[data-module="fuel"] .fu-procname{flex:1 1 0;width:0;min-width:0;overflow:hidden;text-overflow:ellipsis}
/* K3839 (l'ergonome, 2 janv. 2027) : un nom qui céderait sous trois lettres visibles disparaît entier (fu-noname, posé par fitTitles) — le code OACI suffit */
[data-module="fuel"] .fu-procname.fu-noname{display:none}
[data-module="fuel"] .fu-procicao{font-weight:600}
[data-module="fuel"] .fu-procname{color:var(--sog-muted)}
[data-module="fuel"] .fu-procfold{flex:none;min-width:var(--sog-touch,44px);min-height:var(--sog-touch,44px);padding:0;margin:0 -8px 0 -12px;border:0;background:none;color:inherit;font:inherit;cursor:pointer}
[data-module="fuel"] .fu-onmap{flex:none;min-height:var(--sog-touch,44px);margin-left:auto;display:inline-flex;align-items:center;gap:6px}
[data-module="fuel"] .fu-onmap svg{flex:none}
/* SOG-0906 (l'ergonome, 10/12) : au téléphone, l'en-tête reste sur UNE ligne ; « Choisir sur la carte » devient son symbole, son nom
   gardé pour l'accessibilité (aria-label) — une cible de 44 px */
@container (max-width: 479px){
  [data-module="fuel"] .fu-onmaptxt{display:none}
  [data-module="fuel"] .fu-onmap{min-width:var(--sog-touch,44px);justify-content:center;padding:0 10px}
}
/* replié : la marque et la phrase DANS l'en-tête, avant le bouton, la phrase coupée à la fin (SOG-0906 : sur sa propre ligne, le
   cartouche fixe la couvrait) ; déplié : les lignes, la source au pied */
[data-module="fuel"] .fu-procsum{flex:none;display:flex;align-items:center;gap:6px;margin:0;font-size:.95em}
[data-module="fuel"] .fu-procsum>.fu-mark{flex:none}
[data-module="fuel"] .fu-procsum .fu-sumtext{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
/* K3836 : la ligne 2 — la marque reste sur la ligne 1, le résumé et le drapeau Little Navmap passent dessous, entiers, alignés sur les lignes du côté */
[data-module="fuel"] .fu-proctitle.fu-sum2{flex-wrap:wrap}
[data-module="fuel"] .fu-sum2 .fu-procsum{display:contents}
[data-module="fuel"] .fu-sum2 .fu-sumline{order:9;flex:1 0 100%;display:flex;flex-wrap:wrap;align-items:center;gap:6px;box-sizing:border-box;padding:0 0 4px 32px;font-size:.95em}
[data-module="fuel"] .fu-sum2 .fu-sumline .fu-sumtext{white-space:normal;overflow:visible}
[data-module="fuel"] .fu-sumline{display:contents}
[data-module="fuel"] .fu-procsum:empty,[data-module="fuel"] .fu-proc:not(.fu-folded) .fu-procsum{display:none}
[data-module="fuel"] .fu-proc.fu-folded>.fu-prows,[data-module="fuel"] .fu-proc.fu-folded>.fu-procfoot,[data-module="fuel"] .fu-proc.fu-folded>.fu-lnmline{display:none}
[data-module="fuel"] .fu-mark{flex:none;display:inline-grid;place-items:center;width:24px;height:24px;border-radius:50%;font-size:13px;font-weight:700}
[data-module="fuel"] .fu-mark[data-mark="ok"]{background:color-mix(in srgb,var(--sog-ok) 16%,transparent);color:var(--sog-ok)}
[data-module="fuel"] .fu-mark[data-mark="todo"],[data-module="fuel"] .fu-mark[data-mark="old"]{background:color-mix(in srgb,var(--sog-warn) 18%,transparent);color:var(--sog-warn)}
/* SOG-0705 : « périmé », un mot jamais coupé ; la phrase du côté cède la place */
[data-module="fuel"] .fu-mark[data-mark="old"]{width:auto;padding:0 8px;border-radius:12px;font-size:12px;white-space:nowrap}
[data-module="fuel"] .fu-sumtext{min-width:0;overflow-wrap:anywhere}
[data-module="fuel"] .fu-prows,[data-module="fuel"] .fu-procfoot,[data-module="fuel"] .fu-lnmline,[data-module="fuel"] .fu-proc>.fu-procmeta{margin-left:32px}
[data-module="fuel"] .fu-prow{display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:12px;row-gap:2px;align-items:center;padding:8px 0;border-top:1px solid var(--sog-border)}
[data-module="fuel"] .fu-prow:first-child{border-top:0}
[data-module="fuel"] .fu-prow>*{grid-column:1;min-width:0}
[data-module="fuel"] .fu-plab{font-size:.85em;color:var(--sog-muted)}
[data-module="fuel"] .fu-pval{font-weight:600}
[data-module="fuel"] .fu-pval[data-todo]{font-weight:400;color:var(--sog-muted)}
[data-module="fuel"] .fu-psrc{font-size:.85em;color:var(--sog-muted)}
[data-module="fuel"] .fu-psrc>[hidden]{display:none}
[data-module="fuel"] .fu-psrc>span:not(:empty)~span:not(:empty)::before{content:' · '}
[data-module="fuel"] .fu-prow>.fu-pchange{grid-column:2;grid-row:1 / span 3;min-height:var(--sog-touch,44px)}
[data-module="fuel"] .fu-prow>.fu-plist{grid-column:1 / -1}
/* la liste de la piste, seule dans sa ligne : son nom n'est pas redit (il reste lu par un lecteur d'écran) */
[data-module="fuel"] .fu-pf-rwy>.fu-pflab{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
/* l'avertissement déborde de 10 px de chaque côté : son texte et son « Changer » restent alignés sur les autres lignes (retouche c) */
[data-module="fuel"] .fu-prow.fu-pwarn{background:color-mix(in srgb,var(--sog-warn) 12%,transparent);padding:8px 10px;margin:4px -10px}
[data-module="fuel"] .fu-prow.fu-pwarn>.fu-pval{color:var(--sog-warn)}
[data-module="fuel"] .fu-procfoot:not([open])>:not(summary){display:none} /* fermé : rien de vu ni d'atteignable (sûr sous tous les moteurs) */
[data-module="fuel"] .fu-pchange[aria-expanded="false"]~.fu-chartonly:not(:has([data-appnone])){display:none} /* SOG-0308 tranche 3b : les approches par leur carte se choisissent dans la liste ; leurs lignes et leurs liens se lisent la liste de l'approche ouverte, « pas d'approche » reste dit */
[data-module="fuel"] .fu-procfoot>summary{min-height:var(--sog-touch,44px);display:flex;align-items:center;cursor:pointer;color:var(--sog-muted)}
/* le même signe de pli que les côtés (▸ / ▾), à la place du chevron du cadre (retouche c) */
[data-module="fuel"] .fu-procfoot>summary::before{content:'▸';border:0;width:auto;height:auto;transform:none;margin:0 .5em 0 0;font-size:.9em}
[data-module="fuel"] .fu-procfoot[open]>summary::before{content:'▾';transform:none}
[data-module="fuel"] .fu-rwyprob{margin:4px 0 0}
[data-module="fuel"] .fu-rwyline{display:block}
[data-module="fuel"] .fu-rwyline>button{margin-top:8px} /* SOG-0325 : deux gestes empilés ne se touchent pas */
[data-module="fuel"] .fu-procmeta{display:flex;flex-wrap:wrap;align-items:center;column-gap:.45em;font-size:.85em}
[data-module="fuel"] .fu-procmeta .fu-linkbtn{padding:0 2px}
[data-module="fuel"] .fu-appaid{font-variant-numeric:tabular-nums} /* l'aide de l'approche (SOG-0176) : « ILS 25 · DO 109.35 · axe 246° » */
[data-module="fuel"] .fu-procmeta [data-ground-slot]{display:contents} /* la part « sol » : chaque morceau est un élément de la ligne, la phrase longue passe seule à la ligne (SOG-0135) */
[data-module="fuel"] .fu-procmeta .fu-procbreak{flex-basis:100%;height:0} /* SOG-0841 (2a) : une ligne du sol commence sa rangée, sans « · » laissé seul en fin de la rangée d'avant */
[data-module="fuel"] .fu-procmeta .fu-procgroundrow{flex-basis:100%} /* la phrase d'attente du poste occupé : sa rangée */
[data-module="fuel"] .fu-procmeta [data-source-slot]{display:inline-flex;column-gap:.45em;white-space:nowrap} /* « · Toutes les cartes du terrain » : le « · » suit son lien */
[data-module="fuel"] .fu-procmeta:has(.fu-procgroundrow) [data-source-slot]>.fu-sep{display:none} /* après une rangée pleine, le lien commence la sienne */
[data-module="fuel"] .fu-proc .f-field{margin:6px 0 0;min-width:0}
[data-module="fuel"] .fu-proc select{width:100%;min-width:0}
[data-module="fuel"] .fu-proc option.outdated{color:var(--sog-muted)}
[data-module="fuel"] .fu-proc option.conflict{color:var(--sog-warn,#c2410c)}
[data-module="fuel"] .fu-proc .wind-ok{color:var(--sog-ok)}
[data-module="fuel"] .fu-proc .wind-warn{color:var(--sog-warn)}
[data-module="fuel"] .fu-proc .wind-alert{color:var(--sog-err)}
/* au téléphone, les lignes, la phrase repliée et le pied partent du bord de la carte, comme sur la maquette (retouches a et b ; après
   les règles de base, qu'elles remplacent) */
@container (max-width: 479px){
  [data-module="fuel"] .fu-prows,[data-module="fuel"] .fu-procfoot,[data-module="fuel"] .fu-lnmline,[data-module="fuel"] .fu-proc>.fu-procmeta{margin-left:0}
}
`;

/** Crée le bloc « Procédures » d'un montage de Carburant (voir l'interface en tête de fichier). */
export function createProcedures(host) {
  const ctx = host.ctx,
    /** Texte d'une ligne de TX dans la langue de l'appli. */
    tt = (row, v) => ctx.t(row, v),
    /** SOG-0705 (l'ergonome, 28/11) : la marque d'une procédure lue sous un cycle passé (fin de libellé, listes et notifications) — le mot
     *  de la Carte, « · périmé », jamais « ⌛ », qui se lit « calcul en cours » (SOG-0602). */
    procOld = () => ` · ${tt(TX.procStale)}`,
    /** Les motifs d'une lecture douteuse en clair (le champ `doubt` d'aerodb : codes séparés par des virgules, liste fermée de
     *  tools/proc_geometry.py DOUBT_CODES) ; un code inconnu n'est pas dit (SOG-0232). */
    doubtWhy = rec => String(rec?.doubt ?? '').split(',').map(c => c.trim()).filter(c => Object.hasOwn(TX.doubtWhy, c)).map(c => tt(TX
      .doubtWhy[c])).join(' ; ') || tt(TX.procDoubt),
    /** État des procédures d'un terrain (un seul objet par OACI) : recs, ses fiches montrées au dernier dessin (par identifiant :
     *  conflits, ordre, « périmé » des notifications) ; stats, les comptes de sa dernière lecture à la demande (fiches douteuses). */
    ads = new Map(),
    /** Ce que chaque élément dessiné montre (région ou liste) : le texte HTML posé, pour ne toucher que ce qui change. */
    painted = new WeakMap();
  let seq = 0, // dernière demande de dessin : seule elle est dessinée
    key = null, // clé de ce que la carte montre (null : à redessiner)
    timer = null; // fin de série de choix
  // l'état des côtés de la carte, un seul objet (refonte § 10.33 R-F6) : open, le côté déplié (§ 10.31 : deux lignes de résumé à
  // l'ouverture, un côté déplié à la fois ; '' : les deux repliés) ; focus, le côté dont la première liste prend le focus dès qu'il est
  // dessiné (« Changer » de la Carte, #fuel?focus=arr), vidé une fois donné
  const cardState = {
    open: '',
    focus: '',
    change: '' // SOG-0308 : « côté:ligne » dont « Changer » a ouvert la liste (une seule à la fois)
  };

  /** État d'un terrain, créé au besoin. */
  function adOf(icao) {
    const k = String(icao || '').trim().toUpperCase();
    if (!ads.has(k)) ads.set(k, {
      icao: k,
      recs: new Map(),
      stats: null
    });
    return ads.get(k);
  }
  /** Les fiches montrées des deux terrains du vol, par identifiant (départ puis arrivée). */
  function recsNow() {
    const r = host.flight()?.route || {};
    return new Map([...(ads.get(String(r.dep || '').toUpperCase())?.recs || []), ...(ads.get(String(r.arr || '').toUpperCase())?.recs ||
    [])]);
  }
  /** Les procédures d'un terrain ont changé (aerodb change { procedures: OACI }, lecture faite) : ses fiches montrées sont oubliées
   *  (les comptes de la lecture restent) ; sans OACI, tous les terrains (données publiées changées). Le dessin suivant relit aerodb.
   *  Vrai si un terrain du vol est touché : ses procédures lues le sont aussi. */
  function dropAd(icao) {
    const r = host.flight()?.route || {},
      k = icao ? String(icao).toUpperCase() : null,
      ours = [r.dep, r.arr].map(x => String(x || '').toUpperCase());
    for (const a of ads.values())
      if (!k || a.icao === k) a.recs = new Map();
    key = null;
    return !k || ours.includes(k);
  }

  // ------------------------------------------------------------ noms et libellés
  /** Nom d'une procédure d'après son identifiant (« LFBD.SID.ROYAN6P.RW23.NONE » → « ROYAN6P ») : PR.displayName, la règle du résumé
   *  (refonte § 10.33 R-F2) ; une finale parmi les lignes d'approche de son terrain. */
  function nameOfId(id, k) {
    const p = String(id || '').split('.'),
      rec = recsNow().get(id),
      finals = rec?.kind === 'APP' ? PR.appChoices([...recsNow().values()].filter(r => r.kind === 'APP' && String(r.id).split('.')[0] ===
        p[0])).list : [];
    // les transitions (k) se nomment par leur fiche quand elle est connue, comme le résumé
    const n = PR.displayName(rec, {
      key: k === 'trans' || k === 'appTrans' ? k : null,
      id,
      finals
    });
    if (n) return n;
    // sans nom dans la source : « STAR sans nom » (la sorte, deuxième champ), pas « NONAME »
    if (p[2] === 'NONAME') return tt(TX.procUnnamed, {
      k: tt({
        SID: TX.procSid,
        STAR: TX.procStar,
        APP: TX.procApp
      } [p[1]] || TX.procStar)
    });
    return p[2] || String(id);
  }
  /** Libellé d'un enregistrement dans une liste : son nom, sa piste seulement quand AUCUNE piste n'est choisie et que la procédure
   *  n'en dessert qu'une que le nom ne dit pas déjà (« MAN1A · 07 » ; « RNP RWY 02 » la porte) — avec une piste choisie, « OPALE 2E »
   *  seul —, « X-Plane, local » pour le repli du poste, puis « périmé » pour une lecture à la main dont le cycle est passé. ⚠ (conflit)
   *  est ajouté par l'appelant, après lui. o : le choix courant du côté. */
  /** La source d'une fiche du poste dite dans la liste : « Little Navmap, lue sur ce poste » (SOG-0210 ; une fiche lnm est aussi
   *  local), « X-Plane, local » pour le repli d'X-Plane ; '' pour une lecture officielle. */
  /** Une fiche lue de Little Navmap (statut lnm). */
  const isLnm = r => r?.status === 'lnm' || r?.lnm === true;

  function srcLabel(rec) {
    return rec?.status === 'lnm' || rec?.lnm === true ? tt(TX.procSrcLnm) : rec?.status === 'xplane' || rec?.local ? tt(TX.procXplane) : '';
  }
  /** SOG-0374 : une fiche lue EN PARTIE (`partial`, l'objet d'aerodb : ce qui est lu, ce qui ne l'est pas). */
  const isPartial = r => !!r?.partial && typeof r.partial === 'object';
  /** SOG-0817 (reprise de l'ergonome) : les seuls codes non lus qu'admet la phrase longue — le tracé, et la consigne en prose
   *  (source-instructions : lue aujourd'hui, non lue après SOG-0818 chez AeroDB ; la phrase longue la couvre). Écrits une seule fois. */
  const EXIT_ONLY_UNREAD = Object.freeze(['path', 'source-instructions']);
  /** SOG-0817 : le départ lu en partie à la forme britannique (SOG-0374), reconnu sur `partial` seul, jamais sur le pays : le point de
   *  sortie ET le niveau lus (read : exit, level), le tracé non lu (unread : path), et RIEN d'autre de non lu hors EXIT_ONLY_UNREAD (un
   *  test fermé : la phrase longue énumère ce qui manque, elle laisserait entendre que le reste est lu). */
  const isExitOnly = r => {
    const read = Array.isArray(r?.partial?.read) ? r.partial.read : [],
      unread = Array.isArray(r?.partial?.unread) ? r.partial.unread : [];
    const onlyAdmitted = unread.every(k => EXIT_ONLY_UNREAD.includes(k));
    return isPartial(r) && read.includes('exit') && read.includes('level') && unread.includes('path') && onlyAdmitted;
  };
  /** SOG-0374 : un cycle que la lecture n'a pas su dater (source.cycle_unknown, écrit « 1970-01-01 ») : dit « cycle inconnu », jamais 1970. */
  const cycleUnknown = r => r?.source?.cycle_unknown === true || /^1970-01-01/.test(String(r?.source?.cycle ?? ''));
  /** SOG-0822 : ce que le chemin a fait d'une fiche choisie — 'whole', 'traced', 'gap', 'dropped' (CF.procedureUses, lu par host.uses : la
   *  seule source, jamais redéduite ici) ; tant que le chemin n'est pas connu, l'usage de la fiche seule (CF.procedureUse). */
  const useOf = rec => host.uses?.()?.[rec?.id] || CF.procedureUse(rec);
  /** La source d'une fiche choisie, sur sa ligne : celle du poste (srcLabel), puis « lue en partie : … » et « cycle inconnu » (SOG-0374) ;
   *  une fiche lue en partie, selon ce que le chemin en a fait : écartée, « point de sortie et niveaux ; tracé non lu » pour le seul
   *  départ britannique (isExitOnly, SOG-0817), « non comptée dans la distance : voir la carte » pour toute autre ; tracée (SOG-0822),
   *  « le reste se lit sur la carte » sans tronçon en tireté, « tronçon non lu compté en ligne droite » avec. */
  const partialText = rec => {
    if (!isPartial(rec)) return '';
    const use = useOf(rec);
    return tt(use === 'gap' ? TX.procPartialGap : use === 'traced' ? TX.procPartialTraced : isExitOnly(rec) ? TX.procPartial : TX
      .procPartialRest);
  };
  const srcLine = rec => [srcLabel(rec), partialText(rec), cycleUnknown(rec) ? tt(TX.procCycleUnknown) : ''].filter(Boolean).join(' · ');

  function procLabel(rec, o) {
    const name = rec.name || nameOfId(rec.id),
      one = o?.rwy || PR.servesAll(rec) ? [] : [...new Set(rec.runways.map(PR.rwNum))];
    return [name, one.length === 1 && !name.toUpperCase().includes(one[0]) ? one[0] : '', srcLabel(rec), isPartial(rec) ? tt(TX
        .procPartialShort) : '']
      .filter(Boolean).join(' · ') + (rec.outdated ? procOld() : '');
  }
  /** Raisons (textes ×4) pour lesquelles une fiche est en conflit avec le choix courant o du côté ; [] sans conflit. La règle est celle
   *  de PR.conflictsOf (frame/lib/procedures.js, une seule pour Carburant et la Carte, § 10.23) : des données ; ici leurs textes. k :
   *  sid, star, app, trans ou appTrans. */
  function conflictsOf(k, rec, o) {
    return PR.conflictsOf(k, rec, o, recsNow()).map(c => c.kind === 'rwy' ? tt(TX.procConflictRwy, {
      rwy: c.rwy
    }) : tt(TX.procConflictStarApp, {
      app: c.app || nameOfId(c.appId)
    }));
  }
  /** Nom d'une procédure choisie (identifiant) pour une notification, avec « périmé » quand la fiche montrée l'est et, si le choix o du
   *  côté est donné, ⚠ quand elle est en conflit avec lui. */
  const procNameOf = (id, k, o) => nameOfId(id, k) + (recsNow().get(id)?.outdated ? procOld() : '') + (o && conflictsOf(k, recsNow().get(
      id),
    o).length ? PROC_CONFLICT : '');
  /** Libellé d'une valeur de route.procedures dans une notification : « — » (pas choisi), « aucune », la piste, ou le nom. */
  const valueText = (v, k, o) => v === undefined ? '—' : v === null ? tt(TX.procNone) : k === 'rwy' ? String(v) : procNameOf(v, k, o);

  // ------------------------------------------------------------ ce que montre un côté
  /** Une question à aerodb, posée à chaque dessin : aerodb est le seul cache (procedures(icao) mémoïsé par révision, V3 § 10.29) ;
   *  [] sans réponse ou en cas d'erreur. */
  const askAero = make => Promise.resolve().then(make).then(v => v || [], () => []);
  /** Pistes à proposer pour un terrain (PR.runwayChoices, règle pure) : l'enregistrement du terrain dans la base (aerodromes({ icao }),
   *  axe de piste) n'est demandé à aerodb que si ni ses pistes ni les noms des fiches n'en donnent. */
  async function runwayChoicesOf(icao, known, all) {
    const first = PR.runwayChoices(known, all, null);
    if (first.length) return first;
    return PR.runwayChoices(known, all, (await askAero(() => ctx.aerodb?.aerodromes?.({
      icao
    })))[0]);
  }
  /** The chart questions of an aerodrome (aerodb.chartOnly, approachSummary): each one reads the pages of its charts (base/charts, action
   *  'page'), and the card is drawn three or four times for a change of level. One question per aerodrome and per state of its charts,
   *  for the life of the screen: `charts`, what aerodb says of the aerodrome (its coverage, its records); the level is not an input (the
   *  ergonomist, 20 Dec 2026: « aucune question de cartes sans entrée changée : le terrain compte, le niveau non »). A question that
   *  failed is not kept: the next drawing asks again. */
  const chartAsks = new Map();
  const chartAsk = (key, ask) => {
    if (!chartAsks.has(key)) chartAsks.set(key, Promise.resolve().then(ask).catch(e => {
      chartAsks.delete(key);
      throw e;
    }));
    return chartAsks.get(key);
  };

  /** Ce qu'une ligne montre pour un côté : { icao, name, cov, rwys, all, unread, lists: { SID | STAR | APP: [enregistrements] }, nodata } ;
   *  null sans terrain de quatre caractères. Toutes les fiches du terrain sont lues en une fois (all) ; les listes en gardent les sortes
   *  du côté, toutes les fiches, jamais coupées par la piste (une fiche qui ne la dessert pas est marquée ⚠, pas retirée). name : le
   *  nom du terrain d'après aerodb (coords), '' s'il est inconnu. rwys : runwayChoices. nodata : ni fiche (de n'importe quelle sorte)
   *  ni piste d'aerodb. */
  async function sideModel(side) {
    const icao = icaoOfSide(side); // SOG-0703 : le code tapé d'abord
    if (!isIcao(icao)) return null;
    const kinds = side === 'dep' ? ['SID'] : ['STAR', 'APP'],
      [known, every, cov, place, cat] = await Promise.all([askAero(() => ctx.aerodb?.runways?.(icao)), askAero(() => ctx.aerodb
          ?.procedures?.(
            icao)),
        Promise.resolve().then(() => ctx.aerodb?.coverage?.(icao)).catch(() => null), Promise.resolve().then(() => ctx.aerodb?.coords?.(
          icao)).catch(() => null),
        Promise.resolve().then(() => ctx.aerodb?.sources?.()).catch(() =>
          null) // le catalogue : COVERAGE.partial, le libellé de « non lues »
      ]),
      all = every.filter(p => !PR.isDoubt(p)), // règle partagée avec la Carte (frame/lib/procedures.js)
      // SOG-0232, SOG-0816 : les fiches de lecture douteuse (statut doubt, avec un nom) des sortes du côté — SID au départ, STAR et
      // approche à l'arrivée — sont listées, marquées « ⚑ à vérifier » (procedures(icao, { doubt: true }) : aerodb ne les rend que sur
      // demande) ; une fiche sans nom ou « NONAME » jamais ; jamais dans un choix automatique (admit, PR.isDoubt). Une seule règle pour
      // les trois sortes.
      doubts = (await askAero(() => ctx.aerodb?.procedures?.(icao, {
        doubt: true
      }))).filter(p => kinds.includes(p?.kind) && p.status === 'doubt' && String(p.name ?? '').trim() && !/\.NONAME\./i.test(String(p
        .id ?? ''))),
      // les approches que l'AIP ne donne qu'en carte (aerodb.chartOnly, quand aerodb l'a : [{ name, runway, url }])
      // the state of the aerodrome's charts as aerodb tells it: a question is asked again only when it changes (chartAsk)
      charts = `${icao}|${JSON.stringify(cov ?? null)}|${every.length}`,
      chartOnly = side === 'arr' && typeof ctx.aerodb?.chartOnly === 'function' ? await chartAsk(`only|${charts}`, () => ctx.aerodb
        .chartOnly(icao)).catch(() => []) : [],
      // SOG-0374 lot C : au Royaume-Uni, les cartes SID (départ : celles d'où aucune SID n'est lue) ou STAR (arrivée : aucune n'est lue)
      // que le fichier du terrain liste, nommées par leur libellé (aerodb.chartOnly, adresse composée par aerodb, jamais ici)
      kindCharts = /^EG[A-Z]{2}$/.test(String(icao || '').toUpperCase()) && typeof ctx.aerodb?.chartOnly === 'function' ? await chartAsk(
        `${side}|${charts}`, () => ctx.aerodb.chartOnly(icao, {
          kind: side === 'dep' ? 'SID' : 'STAR'
        })).catch(() => []) : [],
      // SOG-0248 : « aucune approche » ne se dit que quand aerodb le sait (approachSummary.none : un terrain du SIA sans carte d'approche)
      // the list just read is given to it: the pages of the charts are read ONCE per drawing (AeroDB 212934dbaf)
      summary = side === 'arr' && typeof ctx.aerodb?.approachSummary === 'function' ? await chartAsk(`sum|${charts}`, () => ctx.aerodb
        .approachSummary(icao, {
          chartOnly
        })).catch(() => null) : null;
    return {
      icao,
      name: adLabel({
        ...(place || {}),
        icao
      }), // la règle du nom partagée avec la Carte (frame/lib/adnames.js)
      cov, // couverture du terrain : read_at (date de la dernière lecture), outdated
      wind: host.wind?.(icao) || host.wantWind?.(icao) ||
        null, // le vent du METAR connu (étape Départ) : { dir, kt, magVar }, null sans METAR (§ 10.30) ; SOG-0210 : sans lui, la lecture est demandée
      rwys: await runwayChoicesOf(icao, known, all),
      all,
      // procédures non lues (§ 10.26) : les fiches douteuses du terrain, jamais dans les listes. aerodb ne rend plus celles de statut
      // doubt (procedures() les écarte, sans `{ doubt: true }` demandé ici) : on compte celles qu'il a dites à la dernière lecture de cette
      // session (stats.doubt), cov.doubt s'il le donne un jour, et les fiches sans nom qui lui échapperaient (ceinture)
      // coverage().partial { pages, doubt } (aerodb : 567b94440) : les pages non lues et les fiches à vérifier du fichier détenu ; jamais
      // coverage().level pour savoir si le terrain détient des procédures (orange peut vouloir dire « lu en partie »), seulement les listes
      unread: (every.length - all.length) + Math.max((+cov?.partial?.pages || 0) + (+cov?.partial?.doubt || 0), +cov?.doubt || 0,
        (+ads.get(icao)?.stats?.doubt || 0) + (+ads.get(icao)?.stats?.rejected || 0)),
      partialLabel: cat?.COVERAGE?.partial ? ctx.t(cat.COVERAGE.partial) :
      '', // « Lu en partie : pages non lues ou procédures à vérifier »
      lists: Object.fromEntries(kinds.map(k => [k, [...all.filter(p => p.kind === k), ...doubts.filter(p => p.kind === k)]])),
      appNone: summary?.none === true,
      chartOnly: (Array.isArray(chartOnly) ? chartOnly : []).filter(x => x && typeof x.url === 'string' && /^https:\/\//.test(x.url))
        .slice(0, 20),
      kindCharts: (Array.isArray(kindCharts) ? kindCharts : []).filter(x => x && typeof x.url === 'string' && /^https:\/\/[^\s"'<>]+$/
        .test(x.url)).slice(0, 20),
      nodata: !known.length && !all.length
    };
  }

  // ------------------------------------------------------------ morceaux de la carte
  /** Options d'une liste PLATE : vide (pas choisi, « — »), « aucune » (null) si none, puis les enregistrements dans l'ordre de
   *  PR.orderProcedures (les compatibles avec le choix d'abord, puis les ⚠ ; dans chaque groupe le repli X-Plane en dernier, puis par
   *  piste, par nom, par transition ; jamais de groupe) ; le choix gardé hors liste (autre piste, OFP) reste proposé. cur : undefined,
   *  null ou un identifiant. Une fiche périmée : « périmé » et classe outdated ; une fiche en conflit avec la piste choisie : ⚠ après lui et
   *  classe conflict (orange) ; les deux se cumulent. Chaque option porte son libellé entier en infobulle (title), suivi de ses raisons.
   *  Une fiche en conflit reste choisissable. */
  function optionsHtml(recs, cur, k, none, o, lab) {
    const sub = k === 'trans' || k === 'appTrans',
      opt = (v, l, on, rec) => {
        const pub = lab && rec ? String(rec.name || '').trim() : '', // le nom publié, quand le libellé est court (« ILS 06 »)
          doubt = rec && PR.isDoubt(rec),
          why = rec ? [pub && !l.startsWith(pub) ? pub : '', doubt ? `${tt(TX.procDoubt)} : ${doubtWhy(rec)}` : '', rec.outdated ? tt(TX
            .procOutdatedTitle) : '', ...conflictsOf(k, rec, o)].filter(Boolean) : [],
          cls = [doubt ? 'doubt' : '', rec?.outdated ? 'outdated' : '', rec && conflictsOf(k, rec, o).length ? 'conflict' : ''].filter(
            Boolean).join(' ');
        return `<option value="${esc(v)}"${on ? ' selected' : ''}${cls ? ` class="${cls}"` : ''} title="${esc([l, ...why].join(' · '))}">${esc(l)}</option>`;
      },
      list = PR.orderProcedures([...new Map(recs.map(r => [r.id, r])).values()], k, o, recsNow()),
      html = [opt('', '—', cur === undefined), none ? opt('__none', tt(TX.procNone), cur === null) : ''],
      // une fiche en doute porte un seul panonceau, « ⚑ à vérifier » (retouche de F139 ; SOG-0816 : SID, STAR et leurs transitions
      // comme l'approche, dont le libellé (lab) le porte déjà) : pas de ⚠ en plus, ses conflits restent en infobulle
      mark = r => PR.isDoubt(r) ? lab ? '' : ` · ⚑ ${tt(TX.procDoubt)}` : conflictsOf(k, r, o).length ? PROC_CONFLICT : '';
    if (!lab && !sub) {
      // les fiches de même nom (une par piste : « AMOLO 7A » pour 14L et pour 14R) font UNE ligne avec ses pistes (« AMOLO 7A ·
      // 14L/14R ») : jamais deux libellés identiques ; la valeur est la fiche choisie, sinon celle qui dessert la piste choisie
      const fam = new Map();
      for (const r of list) {
        // SOG-0816 : une fiche en doute ne fait jamais une ligne avec une fiche sûre du même nom
        const n = RT.compactName(PR.nameOf(r) || r.id) + (PR.isDoubt(r) ? '\u0000doubt' : '');
        fam.set(n, [...(fam.get(n) || []), r]);
      }
      for (const g of fam.values()) {
        if (g.length === 1) {
          html.push(opt(g[0].id, procLabel(g[0], o) + mark(g[0]), g[0].id === cur, g[0]));
          continue;
        }
        const pick = g.find(r => r.id === cur) || PR.firstServing(g, o.rwy) || g[0],
          rw = [...new Set(g.flatMap(r => PR.servesAll(r) ? [] : r.runways.map(PR.rwNum)))].sort(PR.rwOrder).join('/');
        html.push(opt(pick.id, `${PR.nameOf(pick) || pick.id}${rw ? ` · ${rw}` : ''}${pick.outdated ? procOld() : ''}${mark(pick)}`, g.some(r =>
          r.id === cur), pick));
      }
    } else
      for (const r of list) html.push(opt(r.id, (lab ? lab(r) : (r.transition || r.name) + (r.outdated ? procOld() : '')) + mark(r), r
        .id ===
        cur, r));
    if (typeof cur === 'string' && cur && !list.some(r => r.id === cur)) html.push(opt(cur, nameOfId(cur, k), true));
    return html.join('');
  }
  /** Le vent sur une piste d'après le METAR connu du terrain (m.wind, celui de l'étape Départ) : { c, text, level, why } ou null sans
   *  METAR ou sans vent dirigé (VRB : rien d'inventé, § 10.30). Axe vrai : runwayAxis de frame/lib/wind.js, la règle de la Carte
   *  (refonte § 10.33 R-F1). level : severity de frame/lib/wind.js (vert, orange, rouge ; lim : la limite de travers de
   *  la fiche de l'appareil quand elle en a une) ; why : les raisons d'un orange ou d'un rouge, pour l'infobulle. */
  /** La piste probable d'un côté d'après son METAR (SOG-0090 ; l'utilisateur, Q-0033) : celle du plus fort vent de face, sans rouge
   *  (arrière ou travers au-delà des limites, celle de la fiche comprise) ; null par vent calme (moins de 3 kt), variable ou sans METAR :
   *  rien n'est dit sans preuve (§ 10.30). { r, w } */
  /** SOG-0301 : la règle « une piste sert-elle une procédure publiée du côté ? » — vrai pour toute piste sur un terrain qui ne publie ni
   *  SID (départ) ni STAR (arrivée) ; sinon seules les procédures elles-mêmes comptent, jamais leurs transitions. */
  function servedOf(m) {
    // SOG-0816 : une fiche en doute, listée, ne dit pas qu'une piste est servie
    const procs = [...(m?.lists?.SID || []), ...(m?.lists?.STAR || [])].filter(p => !p.transition && !PR.isDoubt(p));
    return r => !procs.length || procs.some(p => PR.servesRwy(p, r.id));
  }

  function probableRwy(m) {
    const w = m?.wind;
    if (!w || !(+w.kt >= 3) || !Number.isFinite(+w.dir)) return null;
    // SOG-0301 : sur un terrain qui publie des SID (au départ) ou des STAR (à l'arrivée), une piste qu'aucune ne sert n'est jamais probable ;
    // seules les procédures elles-mêmes comptent, pas leurs transitions (« NTS1A.RWALL.LUGEN » ne dit aucune piste : servesAll serait vrai)
    const served = servedOf(m);
    let best = null;
    for (const r of m.rwys || []) {
      if (!served(r)) continue;
      const x = runwayWind(m, r, +host.crossLimit?.() || 0);
      if (x && x.level !== 'alert' && x.c.head > 0 && (!best || x.c.head > best.w.c.head)) best = {
        r,
        w: x
      };
    }
    return best;
  }

  /** Le nom d'un réseau dans la ligne de l'ATIS (un nom propre, non traduit). */
  const NET_NAME = {
    ivao: 'IVAO',
    vatsim: 'VATSIM'
  };
  /** Une approche « finale seule » (SOG-0248) : la base n'a que le FAF et le seuil (la page DATA du SIA, sans table de codage), ses
   *  points synthétiques ; dite « ILS 23 — finale seule ». */
  function finalOnly(r) {
    const pts = Array.isArray(r?.points) ? r.points : [];
    return pts.length > 0 && pts.length <= 3 && pts.some(p => p?.synthetic === 'faf') && pts.every(p => p?.synthetic);
  }
  /** Les approches « carte seulement » d'un côté (aerodb.chartOnly), sans celles qu'une approche codée (finale seule comprise) porte
   *  déjà : même type (ILS, LOC, VOR, NDB, RNP…) et même piste — jamais deux lignes pour un même ILS. */
  function chartOnlyOf(m) {
    const kindOf = n => String(n || '').trim().toUpperCase().split(/[\s(]+/)[0],
      rw = v => PR.rwNum(String(v || '').replace(/^RWY?\s*/i, '')),
      coded = new Set((m?.lists?.APP || []).flatMap(r => (r.runways || []).map(x => `${kindOf(r.name)}|${rw(x)}`)));
    return (m?.chartOnly || []).filter(x => !coded.has(`${kindOf(x.name)}|${rw(x.runway)}`));
  }

  function runwayWind(m, r, lim) {
    const w = m.wind;
    if (!w) return null;
    const axis = runwayAxis(r, {
        list: m.rwys,
        magVar: w.magVar
      }),
      c = axis === null ? null : windComponents(axis, w.dir, w.kt);
    if (!c) return null;
    const L = {
        ...WIND_LIMITS,
        ...(lim > 0 ? {
          cross: lim
        } : {})
      },
      tail = c.head < 0 ? -c.head : 0;
    return {
      c,
      // l'ergonome, 30/12 : au-delà du seuil d'alerte, la ligne visible le dit en court (« travers 15 kt · limite 12 kt ») ; l'infobulle garde le motif
      text: [windWords(c), crossOver(c, lim, row => tt(row))].filter(Boolean).join(' · '),
      level: windSeverity(c, L),
      why: [tail > L.tail ? tt(TX.procWindTail, {
        kt: tail,
        max: L.tail
      }) : tail ? tt(TX.procWindTailSome, {
        kt: tail
      }) : '', c.cross > L.cross ? tt(lim > 0 ? TX.procWindCross : TX.procWindCrossOver, {
        kt: c.cross,
        max: L.cross
      }) : c.cross > L.crossWarn ? tt(TX.procWindCrossOver, {
        kt: c.cross,
        max: L.crossWarn
      }) : ''].filter(Boolean)
    };
  }
  /** SOG-0308 : le vent d'une piste en mots (« face 12 kt · travers 1 kt », « arrière 12 kt ») ; « vent nul » ; '' sans composantes.
   *  Le mot d'abord : plus de flèche seule (la Carte garde wind.label, son repère dessiné). */
  function windWords(c) {
    if (!c) return '';
    return [c.head ? tt(c.head > 0 ? TX.windHead : TX.windTail, {
      kt: Math.abs(c.head)
    }) : '', c.cross ? tt(TX.windCross, {
      kt: c.cross
    }) : ''].filter(Boolean).join(' · ') || tt(TX.windCalm);
  }
  /** Options de la liste des pistes : « — », les pistes de PR.orderProcedures, chacune suivie du vent du METAR connu (« 13R — face 12 kt
   *  · travers 6 kt », en vert, orange ou rouge selon severity, la raison en infobulle), puis la piste choisie si elle n'y est plus. */
  function runwayOptionsHtml(m, o, side) {
    // SOG-0308, tranche 2 : la mieux orientée en tête (la piste probable du METAR), puis le vent de face décroissant ; une piste qu'aucune
    // procédure publiée du côté ne sert en dernier, dite (SOG-0301) ; sans vent connu, l'ordre de toujours (PR.orderProcedures)
    const lim = +host.crossLimit?.() || 0,
      served = servedOf(m),
      p = probableRwy(m),
      head = r => runwayWind(m, r, lim)?.c?.head ?? -Infinity,
      base = PR.orderProcedures([...new Map(m.rwys.map(r => [r.id, r])).values()], 'rwy', o, recsNow()),
      rank = r => !served(r) ? 2 : p && r.id === p.r.id ? 0 : 1,
      rwys = base.map((r, i) => ({
        r,
        i
      })).sort((a, b) => rank(a.r) - rank(b.r) || (m.wind ? head(b.r) - head(a.r) : 0) || a.i - b.i).map(x => x.r),
      none = tt(side === 'dep' ? TX.procRwyNoSid : TX.procRwyNoStar),
      opt = r => {
        const w = runwayWind(m, r, lim),
          marks = [p && r.id === p.r.id ? tt(TX.procRwyBest) : '', w?.c?.head < 0 ? tt(TX.procRwyTailMark) : '', served(r) ? '' : none]
          .filter(Boolean),
          l = (w ? `${r.id} — ${w.text}` : String(r.id)) + (marks.length ? ` · ${marks.join(' · ')}` : '');
        return `<option value="${esc(r.id)}"${PR.rwNum(r.id) === PR.rwNum(o.rwy) ? ' selected' : ''}${w ? ` class="wind-${w.level}"` : ''}${w ? ` title="${esc([l, ...w.why].join(' · '))}"` : ''}>${esc(l)}</option>`;
      };
    return `<option value=""${o.rwy ? '' : ' selected'}>—</option>${rwys.map(opt).join('')}${o.rwy && !rwys.some(r => PR.rwNum(r.id) === PR.rwNum(o.rwy)) ? `<option value="${esc(o.rwy)}" selected>${esc(o.rwy)}</option>` : ''}`;
  }
  /** Les listes d'un côté, dans l'ordre de la grille : [{ k (data-k), cls, label, html }]. Départ : piste · SID · transition ; Arrivée :
   *  piste · STAR · transition, puis approche · transition d'approche (quand l'approche choisie en a). Sans donnée : aucune liste. */
  function fieldsOf(side, m) {
    if (m.nodata) return [];
    const o = {
        ...(CF.proceduresOf(host.flight())[side] || {})
      },
      out = [],
      add = (field, cls, label, html) => out.push({
        k: `p-${side}-${field}`,
        cls,
        label,
        html
      }),
      sel = (field, cls, label, recs, none = true, lab) => add(field, cls, label, optionsHtml(recs, o[field], field, none, o, lab)),
      main = recs => recs.filter(r => !r.transition);
    if (o.appTrans && o.appTrans === o.app) delete o.appTrans; // un ancien choix : la transition n'est pas l'approche elle-même
    add('rwy', 'rwy', TX.procRwy, runwayOptionsHtml(m, o, side));
    if (side === 'dep') {
      sel('sid', 'main', TX.procSid, main(m.lists.SID));
      const t = PR.transitionsOf(m.lists.SID, o.sid); // les transitions de la SID choisie
      if (t.length) sel('trans', 'trans', TX.procTrans, t, false);
    } else {
      sel('star', 'main', TX.procStar, main(m.lists.STAR));
      const t = PR.transitionsOf(m.lists.STAR, o.star);
      if (t.length) sel('trans', 'trans', TX.procTrans, t, false);
      // l'approche, listée une fois (une approche que l'eAIP donne par point d'entrée n'a que sa fiche finale), et ses transitions
      // (PR.appChoices : règle pure partagée avec la Carte)
      // les segments d'approche initiale du SIA (« INA RNAV RWY 06 ») ne sont jamais des lignes : ce sont les transitions de toutes
      // les finales de leur piste (§ 10.30, quatrième lecture) ; une finale par son libellé court (« ILS 06 »), le nom publié en
      // infobulle ; une transition « via ODILO · ODILO 1A »
      const ac = PR.appChoices(m.lists.APP),
        xp = r => srcLabel(r) ? ` · ${srcLabel(r)}` : '';
      sel('app', 'app', TX.procApp, ac.list, true, r => appWords(PR.labelOf(r, ac.list)) + (finalOnly(r) ? ` — ${tt(TX.procFinalOnly)}` : '') + xp(r) + (PR
        .isDoubt(r) ? ` · ⚑ ${tt(TX.procDoubt)}` : '') + (r.outdated ? procOld() : ''));
      // SOG-0248 : après les approches codées, chaque approche « carte seulement » de l'AIP, dite mais jamais choisie (son lien est sous
      // la liste)
      // SOG-0298 / SOG-0308 tranche 3b : elles se CHOISISSENT (« __chart:<rang> » dans la liste du terrain, jamais un identifiant)
      const co = chartOnlyOf(m),
        ach = appChartOf(o),
        gone = ach && o.app === undefined && !co.some(x => String(x.name || '').trim() === ach.name && (PR.rwNum(x.runway) || '') === ach
          .runway);
      adOf(m.icao).chartOnly = co;
      if (co.length || gone) out.at(-1).html += `<optgroup label="${esc(tt(TX.procChartOnly))}">${co.map((x, i) => {
          const on = ach && o.app === undefined && String(x.name || '').trim() === ach.name && (PR.rwNum(x.runway) || '') === ach.runway;
          return `<option value="__chart:${i}" data-chartopt${on ? ' selected' : ''}>${esc(tt(TX.procChartOnlyOne, { name: x.name }))}</option>`;
        }).join('')}${gone ? `<option value="__chart:gone" data-chartopt disabled selected>${esc(`${chartName(ach.name)} — ${tt(TX.procChartGone)}`)}</option>` : ''}</optgroup>`;

      const at = ac.transitionsOf(o.app);
      if (at.length) sel('appTrans', 'apptrans', TX.procAppTrans, at, false, r => PR.transitionLabelOf(r) + (r.outdated ? procOld() : ''));
    }
    return out;
  }
  /** Le résumé du choix d'un côté, la même règle que le volet de la Carte (PR.summaryOf, § 10.30) : « 13R · ↑ 12 kt · ← 6 kt »,
   *  « MEN1A via NEPIX », « I13R » ; « Aucune » dit avec sa sorte (« SID aucune ») ; '' sans choix. Le vent est celui de la piste
   *  choisie, du METAR connu (runwayWind), en couleur. */
  /** La fiche choisie d'une ligne quand elle est de lecture douteuse (SOG-0232 ; SOG-0816 : une seule règle pour les trois sortes), sa
   *  fiche des listes (m.all ne garde pas les douteuses) ; null sinon. row 'app' : l'approche ; 'main' : la SID (départ) ou la STAR
   *  (arrivée), puis sa transition. */
  function chosenDoubt(m, side = 'arr', row = 'app') {
    const o = CF.proceduresOf(host.flight())[side] || {},
      kind = row === 'app' ? 'APP' : side === 'dep' ? 'SID' : 'STAR',
      keys = row === 'app' ? ['app'] : [side === 'dep' ? 'sid' : 'star', 'trans'];
    for (const k of keys) {
      const rec = typeof o[k] === 'string' ? (m?.lists?.[kind] || []).find(r => r?.id === o[k]) : null;
      if (rec && PR.isDoubt(rec)) return rec;
    }
    return null;
  }

  /** Les procédures choisies d'un côté qui viennent de Little Navmap (SOG-0210 : dites là où on les choisit et là où on les voit) :
   *  [libellé]. Une fiche lnm est celle que srcLabel dit « Little Navmap, lue sur ce poste ». */
  function chosenLnm(side, m) {
    const o = CF.proceduresOf(host.flight())[side] || {},
      byId = adOf(m?.icao).recs || new Map(),
      lnm = r => r?.status === 'lnm' || r?.lnm === true;
    return ['sid', 'star', 'trans', 'app', 'appTrans'].map(k => typeof o[k] === 'string' ? byId.get(o[k]) : null).filter(lnm).map(r =>
      // une transition se dit par son nom de transition (« RIVER »), jamais par celui de sa procédure (« I06, I06 », l'utilisateur, EHAM, 31 déc. 2026)
      String(r.transition || r.name || r.id || '').slice(0, 40));
  }

  /** SOG-0308 : une approche en mots — un nom CIFP (« I13R », « R06-Y ») lu par son type (« ILS 13R », « RNP 06 Y ») ; tout autre
   *  libellé tel quel. Le type d'après la lettre ARINC 424 (PR.arincApp en est l'inverse). */
  const APP_TYPE = {
    I: 'ILS',
    L: 'LOC',
    R: 'RNP',
    V: 'VOR',
    D: 'VOR/DME',
    N: 'NDB',
    Q: 'NDB/DME',
    // retouche de SOG-0332 (KTPA « H01LZ ») : les autres lettres ARINC 424 d'une approche
    H: 'RNP AR',
    P: 'GPS',
    X: 'LDA',
    B: 'LOC BC'
  };

  /** L'approche choisie par sa carte (route.procedures.arr.appChart, SOG-0298) telle que le vol la porte — une entrée non fiable : un
   *  nom de 60 signes au plus sans caractère de contrôle, une piste à sa forme ; null sinon. */
  function appChartOf(o) {
    const a = o?.appChart,
      name = a && typeof a === 'object' && typeof a.name === 'string' ? a.name.replace(/[\u0000-\u001f<>]/g, ' ').replace(/\s+/g, ' ')
      .trim().slice(0, 60) : '';
    return name ? {
      name,
      runway: PR.rwNum(a.runway) || ''
    } : null;
  }
  /** La carte de la base qui porte l'approche choisie par sa carte (même nom, même piste), parmi celles du terrain ; null quand elle n'y
   *  est plus (la ligne le dit, rien n'est effacé : condition 5 de l'ergonome). */
  function chartOfChoice(m, ac) {
    return ac ? (m?.chartOnly || []).find(x => String(x.name || '').trim() === ac.name && (PR.rwNum(x.runway) || '') === ac.runway) ||
      null :
      null;
  }
  /** Le nom court d'une carte d'approche (« ILS RWY 31R » → « ILS 31R »). */
  const chartName = n => String(n || '').replace(/\bRWY\s*/i, '').replace(/\s+/g, ' ').trim();

  function appWords(label) {
    // « I13R », « R06-Y », « H01LZ » (la lettre de l'approche collée à la piste, sans tiret)
    const t = /^([ILRVDNQHPXB])(\d{2}[LRC]?)-?([A-Z])?$/.exec(String(label || '').trim());
    return t ? [APP_TYPE[t[1]], t[2], t[3] || ''].filter(Boolean).join(' ') : String(label || '');
  }
  /** SOG-0308 : les valeurs en mots des lignes d'un côté, la même règle pour la phrase repliée et les lignes ouvertes : { rwy, rwyWords,
   *  w (vent de la piste choisie), proc, app } ; proc / app : le nom (« MEN2B · transition MTL », « ILS 31L »), null pour « aucune »,
   *  undefined sans choix. */
  function valuesOf(side, m) {
    const o = CF.proceduresOf(host.flight())[side] || {},
      byId = adOf(m.icao).recs || new Map(),
      rwy = PR.rwNum(o.rwy),
      r = rwy ? m.rwys.find(x => PR.rwNum(x.id) === rwy) : null,
      w = r ? runwayWind(m, r, +host.crossLimit?.() || 0) : null,
      s = PR.summaryOf(o, {
        byId,
        via: `· ${tt(TX.procTransWord)}`
      }),
      finals = PR.appChoices(m.lists?.APP || []).list,
      appRec = typeof o.app === 'string' ? byId.get(o.app) || finals.find(x => x.id === o.app) : null,
      appTrans = typeof o.appTrans === 'string' && o.appTrans !== o.app ? byId.get(o.appTrans) : null,
      ac = appChartOf(o),
      app = ac && o.app === undefined ? `${chartName(ac.name)} — ${tt(chartOfChoice(m, ac) ? TX.procByChart : TX.procChartGone)}` :
      o.app === null ? null : appRec ? [appWords(PR.labelOf(appRec, finals)), appTrans ? `${tt(TX.procTransWord)} ${PR.transitionLabelOf(appTrans)}` : '']
      .filter(Boolean).join(' · ') : s.app && appWords(s.app);
    return {
      rwy,
      w,
      rwyText: rwy ? w ? `${rwy} — ${w.text}` : rwy : '',
      proc: s.proc,
      app
    };
  }
  /** La marque d'un côté replié : 'todo' (!) tant qu'une ligne attend son choix (la piste ; la SID ou la STAR quand le terrain en publie ;
   *  l'approche quand il en publie), 'old' (le mot « périmé », SOG-0705) quand tout est choisi sur des procédures d'un cycle passé, 'ok'
   *  (✓) sinon. */
  function markOf(side, m) {
    const o = CF.proceduresOf(host.flight())[side] || {},
      main = side === 'dep' ? 'sid' : 'star',
      needMain = (m.lists?.[side === 'dep' ? 'SID' : 'STAR'] || []).some(r => !r.transition),
      needApp = side === 'arr' && (m.lists?.APP || []).length > 0,
      done = !!PR.rwNum(o.rwy) && (!needMain || o[main] !== undefined) && (!needApp || o.app !== undefined || !!appChartOf(o));
    return !done ? 'todo' : m.cov?.outdated ? 'old' : 'ok';
  }
  /** La phrase du côté replié (SOG-0308) : la marque, puis « piste 31L · MEN2B · ILS 31L » — sans « Départ LFRS », déjà dans l'en-tête
   *  (retouche de l'ergonome) ; la marque Little Navmap au bout (SOG-0210). '' sans donnée (la ligne de lecture se voit). */
  function summaryHtml(side, m) {
    if (m.nodata) return '';
    const v = valuesOf(side, m),
      none = k => `${tt(TX[k])} ${tt(TX.procNone)}`,
      // une fiche en doute choisie : son panonceau dans le résumé replié aussi (retouche de F139 ; SOG-0816 : la SID et la STAR aussi)
      flag = side === 'arr' && v.app && chosenDoubt(m) ? ' ⚑' : '',
      mainFlag = v.proc && chosenDoubt(m, side, 'main') ? ' ⚑' : '',
      acf = side === 'arr' ? appChartOf(CF.proceduresOf(host.flight()).arr) : null,
      parts = [v.rwy ? tt(TX.procRwyWord, {
          r: v.rwy
        }) : '', v.proc === null ? none(side === 'dep' ? 'procSid' : 'procStar') : v.proc ? v.proc + mainFlag : '', acf && v.app ?
        chartName(acf.name) : v
        .app === null ?
        none('procApp') : v.app ? v.app + flag : ''
      ].filter(Boolean),
      mark = markOf(side, m),
      sign = {
        ok: '✓',
        todo: '!',
        old: tt(TX.procStale) // SOG-0705 (l'ergonome, 28/11) : le mot, comme partout, jamais « ⌛ »
      } [mark],
      title = tt({
        ok: TX.procMarkOk,
        todo: TX.procMarkTodo,
        old: TX.procMarkOld
      } [mark]),
      lnm = chosenLnm(side, m);
    return `<span class="fu-mark" data-mark="${mark}" title="${esc(title)}" aria-label="${esc(title)}">${esc(sign)}</span><span class="fu-sumline"><span class="fu-sumtext">${esc(parts.join(' · ') || tt(TX.procToChoose))}</span>${lnm.length ? `<span class="f-warn" data-lnmflag title="${esc(tt(TX.procLnmChosen, { list: lnm.join(', ') }))}">${esc(tt(TX.procLnmFlag))}</span>` : ''}</span>`;
  }
  /** L'en-tête d'un côté (SOG-0308) : le repli ▸ / ▾ (toute la ligne le fait aussi), « Départ LFPO Paris-Orly » (le code seul pour un
   *  terrain inconnu d'aerodb), « Choisir sur la carte » — un seul geste. */
  const titleHtml = (side, m) => `${m.nodata ? '' : `<button type="button" class="fu-procfold" data-do="procfold" data-side="${side}" aria-expanded="${cardState.open === side}" aria-label="${esc(tt(TX[side]))}">${cardState.open === side ? '▾' : '▸'}</button>`}<span class="fu-procad"><b class="fu-prochead">${esc(tt(TX[side]))}</b> <span class="fu-procicao">${esc(m.icao)}</span>${m.name ? ` <span class="fu-procname">${esc(m.name)}</span>` : ''}</span><span class="fu-procsum" data-r="sum" data-procsum></span>${m.nodata ? '' : `<button type="button" class="fu-onmap" data-do="onmap" data-side="${side}" data-icao="${esc(m.icao)}" aria-label="${esc(tt(TX.procOnMap))}">${svg('map', { size: 20 })}<span class="fu-onmaptxt">${esc(tt(TX.procOnMap))}</span></button>`}`;
  /** Un bouton de lecture (même geste « Lire » et « Relire » : data-do procfetch, un seul chemin dans read) ; occupé tant que la lecture
   *  de ce terrain est en cours. */
  const readButton = (icao, text, again) => PRD.readButtonHtml(icao, text, again); // SOG-0948 : le bouton du bloc partagé
  /** SOG-0527 (1) : le bouton de lecture d'un terrain HORS de la carte (la ligne du dégagement) — le même geste et les mêmes mots que la
   *  ligne du terrain : « Relire » pour une lecture qui existe (again), sinon « Lire les procédures de … » (« Lire à la demande » quand
   *  l'État se lit ainsi) ; rien quand les procédures de son État ne se lisent pas (le bouton échouerait). */
  // SOG-0548 (l'ergonome) : `action` — hors du bloc, le libellé dit l'action et son objet (« Lire les procédures de {ad} »), jamais le mode
  // « Lire à la demande » ; le même geste, le même appel
  function readButtonFor(icao, again = false, action = false) {
    const k = String(icao || '').toUpperCase();
    if (!/^[A-Z]{4}$/.test(k) || host.adState?.(k) === 'unknown') return ''; // SOG-0688 : un terrain inconnu de la base, rien à lire
    const ps = again ? null : host.procState?.(k);
    if (ps && !ps.readable) return '';
    return readButton(k, again ? tt(TX.procReread) : ps?.demand && !action ? tt(TX.procReadDemand) : tt(TX.procRead, {
      icao: k
    }), !!again);
  }
  /** SOG-0374 : le lanceur de CE poste répond (pas une paire distante) — le paquet du Royaume-Uni se lit dans ses Téléchargements. */
  const launcherHere = () => {
    try {
      const i = ctx.launcher?.info?.();
      return typeof ctx.launcher?.job === 'function' && !!i && !i.lan;
    } catch {
      return false;
    }
  };
  /** SOG-0374 : la ligne du paquet du Royaume-Uni, au départ d'un terrain EG.. avec le lanceur du poste : le geste, puis la dernière
   *  réponse DANS la ligne (jamais une notification seule) ; '' ailleurs. */
  function ukHtml(m, side) {
    const k = String(m.icao || '').toUpperCase();
    if (side !== 'dep' || !/^EG[A-Z]{2}$/.test(k) || typeof ctx.aerodb?.fetchProcedures !== 'function' || !launcherHere()) return '';
    const busy = ukReading === k,
      d = busy ? null : ukDone.get(k),
      // ce que l'appareil DÉTIENT du paquet (les fiches du terrain lues de lui : source ukpkg), dit même après un rechargement — la
      // réponse de la dernière lecture (ukDone) ne vit que dans la mémoire de la page ; la date est celle de la dernière lecture à la main
      held = (Array.isArray(m.all) ? m.all : []).filter(r => r?.kind === 'SID' && r?.source?.ref === 'ukpkg').length,
      when = held ? fmtDayZ(m.cov?.read_at) : '',
      said = !d ? held ? tt(when ? TX.procUkHeldAt : TX.procUkOk, {
        n: held,
        d: when
      }) : '' : d.k === 'ok' ? tt(TX.procUkOk, {
        n: d.n
      }) : d.k === 'not-personal' ? tt(TX.procUkPersonal) : d.k === 'no-package' ? tt(TX.procUkNoPkg) : d.k === 'released' ? tt(TX
        .procUkReleased) : d.k === 'none' ? d.p ? tt(PRD.noneRow(d.p), {
        icao: k,
        ...d.p,
        wn: ''
      }) : tt(TX.procReasons['none-read'], {
        icao: k,
        m: '',
        c: '',
        wn: ''
      }) : tt(faultWords('failed', TX.procUkAction.map(a => a.replace('{icao}', k)), { // alpha 7 : jamais le texte du lanceur
        paired: !!ctx.launcher?.info?.()?.lan
      }));
    return `<span class="fu-ukline" data-ukline><button type="button" class="fu-linkbtn" data-do="procukpkg" data-icao="${esc(k)}"${busy ? ' disabled aria-busy="true"' : ''}>${esc(tt(busy ? TX.procUkReading : held || d?.k === 'ok' ? TX.procUkReread : TX.procUkRead))}</button>${said ? ` <span class="${!d || d.k === 'ok' ? 'f-muted' : 'f-warn'}" data-ukres="${esc(d ? d.k : 'held')}">${esc(said)}</span>` : ''}</span>`;
  }
  /** Ce poste peut lire Little Navmap (AeroDb.lnmAvailable : un booléen, ni chemin ni nom de base) ; faux en cas de doute. */
  const lnmHere = () => {
    try {
      return ctx.aerodb?.lnmAvailable?.() === true;
    } catch {
      return false;
    }
  };
  /** « Lire depuis Little Navmap » (SOG-0210) : occupé tant que la lecture de ce terrain est en cours. */
  const lnmButton = icao => {
    const busy = lnmReading?.icao === icao;
    return `<button type="button" class="fu-linkbtn" data-do="proclnm" data-icao="${esc(icao)}"${busy ? ' disabled aria-busy="true"' : ''}>${esc(tt(busy ? TX.procLnmReading : TX.procLnmRead))}</button>`;
  };
  /** Date de la dernière lecture d'un terrain (aerodb coverage(icao).read_at), « lu le 28/10 18:01Z », « · périmé » quand ce qu'il détient est une
   *  lecture d'un cycle passé (coverage().outdated) ; '' sans date (read_at null, aerodb plus ancien). */
  function fileHtml(m) {
    const when = fmtDayZ(m.cov?.read_at); // « 29/10 16:53Z » ; '' sans date (read_at null) ou illisible
    if (!when) return '';
    return `<span class="fu-procfile">${esc(tt(TX.procFileAt, { d: when }) + (m.cov?.outdated ? procOld() : ''))}</span>`;
  }
  /** L'unique ligne discrète d'un côté (jamais plus) : « lu le 29/10 16:53Z · périmé · Relire · 3 non lues » ; sans donnée : « aucune
   *  procédure publiée · Lire les procédures de LFXX ». L'emplacement data-source-slot, à la fin, attend le lien « Source » (§ 10.25). */
  function metaHtml(m, side) {
    // SOG-0157 : l'état des procédures de l'État (Données, « Procédures par État »), connu de l'hôte : lisible à la demande → « Lire à la
    // demande » ; ne se lit pas (tables en images, étiquettes seules…) → pas de bouton qui échouerait, la ligne « zone manquante » le dit
    // SOG-0688 : un terrain inconnu de la base (son champ dit « inconnu ») n'a pas de bouton de lecture : EAD n'y trouverait rien
    // SOG-0703 (l'ergonome, 28/11) : un code que la base ne connaît pas — la phrase de SOG-0688, seule (ni bouton, ni zone, ni repli)
    if (m.nodata && host.adState?.(m.icao) === 'unknown') return `<span class="fu-procnone" data-procnotinbase>${esc(tt(TX.procAdNotInBase, {
      icao: m.icao
    }))}</span>`;
    const ps = m.nodata ? host.procState?.(m.icao) : null,
      parts = m.nodata ? [`<span class="fu-procnone">${esc(tt(TX.procNoData))}</span>`, ps && !ps.readable || host.adState?.(m.icao) === 'unknown' ? '' : readButton(m.icao, ps?.demand ? tt(TX
        .procReadDemand) : tt(TX.procRead, {
        icao: m.icao
      }), false)] : [fileHtml(m), readButton(m.icao, tt(TX.procReread), true)];
    // SOG-0210 : « Lire depuis Little Navmap » seulement là où la base n'a pas de procédure pour ce terrain (KDEN), et sur un poste qui
    // peut le faire : AeroDb.lnmAvailable() (lanceur local, non appairé, une base de Little Navmap trouvée ; AeroDB a8cc2ba8b)
    if (m.nodata && typeof ctx.aerodb?.fetchLnm === 'function' && lnmHere()) parts.push(lnmButton(m.icao));
    if (m.unread > 0) parts.push(`<span class="fu-procunread" title="${esc([m.partialLabel, tt(m.unread === 1 ? TX.procUnread1 : TX.procUnread, { n: m.unread })].filter(Boolean).join(' · '))}">${esc(tt(m.unread === 1 ? TX.procNotRead1 : TX.procNotRead, { n: m.unread }))}</span>`);
    // SOG-0143 : sans donnée, la ligne « zone manquante » du terrain (sa zone et son état, le geste, les replis externes), remplie à la
    // réponse ; hors de la suite des parties (pas de « · » devant un emplacement encore vide)
    const gap = m.nodata ? `<span data-gap-slot>${host.zoneGap?.(m.icao) || ''}</span>` : '';
    // la lecture du sol (SOG-0135) : hors de la suite des parties, son emplacement se remplit à la réponse d'aerodb
    const ground = m.nodata ? '' : `<span data-ground-slot>${groundHtml(m.icao)}</span>`;
    // SOG-0203 : les avertissements de la dernière lecture, en texte, repliés (« 2 avertissements » seuls ne disaient rien de LFOE) ; l'ergonome
    // (09/12) : au niveau Complet seul (ctx.level 3), fermé ; à Découverte et à Courant rien (la cause d'une lecture en échec reste dite à tous les
    // niveaux, par la phrase des motifs)
    const wl = +ctx.level >= 3 ? adOf(m.icao).warnings || [] : [],
      warn = wl.length ? foldHtml({
        cls: 'fu-procwarn',
        attrs: {
          'data-procwarn': true
        },
        title: tt(TX.procWarnList, {
          n: wl.length
        }),
        body: `<ul>${wl.map(w => `<li>${esc(w)}</li>`).join('')}</ul>`
      }) : '';
    const uk = ukHtml(m, side); // SOG-0374 : sur sa ligne, sous la ligne discrète
    return parts.filter(Boolean).join('<span class="fu-sep" aria-hidden="true"> · </span>') + ground + ` <span data-source-slot>${chartsHtml(m.icao)}</span>${gap}${warn}${uk ? `<br>${uk}` : ''}`;
  }
  // l'adresse des cartes officielles de chaque terrain, demandée une fois à aerodb (chartsUrl, lot C2) : une adresse, null (État inconnu
  // d'aerodb) ; absente tant que la réponse n'est pas venue. Les emplacements de ce terrain se remplissent à la réponse
  const charts = new Map();
  /** « Cartes » d'un terrain (SOG-0024, SOG-0031) : la page de l'aérodrome dans l'AIP officiel de son État, telle qu'aerodb la donne
   *  (chartsUrl : eAIP du SIA, ENAIRE, AirNav Ireland), jamais composée ici ; rien quand aerodb n'en connaît pas (pas de lien vide, pas
   *  de recherche inventée). Seule une adresse https:// est un lien. */
  function chartsHtml(icao) {
    const k = String(icao || '').toUpperCase();
    if (!isIcaoAlpha(k) || typeof ctx.aerodb?.chartsUrl !== 'function') return '';
    if (!charts.has(k)) {
      charts.set(k, undefined);
      Promise.resolve().then(() => ctx.aerodb.chartsUrl(k)).catch(() => null).then(url => {
        charts.set(k, typeof url === 'string' && /^https:\/\/[^\s"'<>]+$/.test(url) ? url : null);
        refillSlots(k);
      });
    }
    const url = charts.get(k);
    // SOG-0841 (2a) : le lien porte son « · », dans son emplacement (rien sans lien) : il ne reste jamais seul en fin de rangée
    return url ? `<span class="fu-sep" aria-hidden="true"> · </span><a class="fu-procsrc" data-charts href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(tt(TX.procCharts))}</a>` : '';
  }
  /** Remplit à nouveau l'emplacement « Cartes » / « Carte » des côtés d'un terrain (une réponse d'aerodb est venue). */
  // l'état de la lecture du sol de chaque terrain (AeroDb.groundStatus) : { state: none | reading | ok | failed, reason, message } ;
  // absent tant que la réponse n'est pas venue. Une lecture en cours est redemandée toutes les 3 s (aerodb n'annonce pas son début)
  const grounds = new Map(),
    groundTimers = new Map();
  const GROUND_WHY = ['busy', 'too-soon', 'failed', 'no-data'];
  /** Demande l'état du sol d'un terrain à aerodb, le garde borné (entrée non fiable : un texte du lanceur) et remplit ses emplacements. */
  function askGround(k) {
    if (typeof ctx.aerodb?.groundStatus !== 'function' || !isIcao(k)) return;
    clearTimeout(groundTimers.get(k));
    groundTimers.delete(k);
    Promise.resolve().then(() => ctx.aerodb.groundStatus(k)).catch(() => null).then(st => {
      if (host.gone()) return;
      const state = ['reading', 'failed', 'ok', 'none', 'busy'].includes(st?.state) ? st.state : 'none';
      grounds.set(k, {
        state,
        procs: st?.procs === true, // SOG-0841 (2a) : les procédures lues, le sol jamais tenté
        running: st?.running && typeof st.running === 'object' ? st.running :
        null, // lu par busy.text du cadre seulement (champs bornés)
        reason: GROUND_WHY.includes(st?.reason) ? st.reason :
          'failed' // alpha 7 : le message du lanceur n'est plus gardé (faultWords)
      });
      refillGround(k);
      if (state === 'reading') groundTimers.set(k, setTimeout(() => askGround(k), 3000));
    });
  }
  /** La part « sol » de la ligne discrète d'un terrain (précédée de « · ») ; '' tant que l'état n'est pas connu, et pour « none » sans
   *  procédures lues. */
  function groundHtml(icao) {
    const k = String(icao || '').toUpperCase();
    if (typeof ctx.aerodb?.groundStatus !== 'function') return '';
    if (!grounds.has(k)) {
      grounds.set(k, null);
      askGround(k);
    }
    const g = grounds.get(k),
      sep = '<span class="fu-sep" aria-hidden="true"> · </span>',
      // SOG-0841 (2a) : une ligne du sol (pas encore lu, non lu, poste occupé) commence sa rangée, sans « · » devant
      brk = '<span class="fu-procbreak" aria-hidden="true"></span>';
    if (!g) return '';
    const read = typeof ctx.aerodb?.fetchGround === 'function',
      busy = g.state === 'busy' && typeof ctx.launcher?.busy?.text === 'function' ? ctx.launcher.busy.text(g) : '';
    if (busy) return `${brk}<span class="fu-procground fu-procgroundrow" data-ground="busy" aria-live="polite">${esc(busy)}</span>`;
    // SOG-0841 (2a) : « Sol pas encore lu · Lire le sol », le bouton là seulement où « Réessayer » serait (fetchGround, un geste)
    if (g.state === 'none' && g.procs && read) return `${brk}<span class="fu-procgroundline"><span class="fu-procground" data-ground="notyet">${esc(tt(TX.groundNotYet))}</span>${sep}<button type="button" class="fu-linkbtn" data-do="groundretry" data-groundread data-icao="${esc(k)}">${esc(tt(TX.groundRead))}</button></span>`;
    if (g.state === 'none' || g.state === 'busy') return '';
    if (g.state === 'reading') return `${sep}<span class="fu-procground" data-ground="reading" aria-live="polite">${esc(tt(TX.groundReading))}</span>`;
    if (g.state === 'ok') return `${sep}<span class="fu-procground" data-ground="ok">${esc(tt(TX.groundOk))}</span>`;
    // l'échec et « Réessayer » dans un seul élément de la ligne : sur un téléphone, « Réessayer » suit la phrase au lieu d'aller seul à la ligne
    // alpha 7 (l'ergonome par le relais) : `failed` est une faute du lanceur, dite par faultWords comme sur la Carte ; jamais son message
    return `${brk}<span class="fu-procgroundline"><span class="fu-procground fu-procgroundfail" data-ground="failed">${esc(g.reason === 'failed' ? tt(
      faultWords('failed', TX.groundAction.map(a => a.replace('{icao}', k)), {
        paired: !!ctx.launcher?.info?.()?.lan
      })) : tt(TX.groundFailed, {
      r: tt(TX.groundWhy[g.reason] || TX.groundWhy.failed)
    }))}</span>${read ? `${sep}<button type="button" class="fu-linkbtn" data-do="groundretry" data-icao="${esc(k)}">${esc(tt(TX.groundRetry))}</button>` : ''}</span>`;
  }
  /** Les emplacements « sol » d'un terrain, refaits sur place (le focus des listes n'est pas touché). */
  function refillGround(k) {
    for (const el of host.body?.()?.querySelectorAll?.('[data-proc]') || []) {
      const slot = el.dataset.icao === k ? el.querySelector('[data-ground-slot]') : null;
      if (slot) slot.innerHTML = groundHtml(k);
    }
  }
  /** « Réessayer » : la lecture du sol seule (aerodb.fetchGround), sans relire les procédures ; « en cours » tout de suite, puis l'état
   *  que garde aerodb. */
  async function groundRetry(icao) {
    const k = String(icao || '').toUpperCase();
    if (typeof ctx.aerodb?.fetchGround !== 'function' || grounds.get(k)?.state === 'reading') return;
    grounds.set(k, {
      state: 'reading',
      reason: '',
      message: ''
    });
    refillGround(k);
    try {
      await ctx.aerodb.fetchGround(k, {
        why: 'flight-plan' // SOG-0916 b (c) : le sol relu pour le plan de vol de l'écran
      });
    } catch {
      /* l'état dit pourquoi */
    }
    if (!host.gone()) askGround(k);
  }

  function refillSlots(k) {
    for (const el of host.body?.()?.querySelectorAll?.('[data-proc]') || []) {
      if (el.dataset.icao !== k) continue;
      const slot = el.querySelector('[data-source-slot]');
      if (slot) slot.innerHTML = chartsHtml(k);
      // SOG-0308 : la carte de chaque choix, sur sa ligne
      for (const c of el.querySelectorAll('[data-chart-slot]')) c.innerHTML = rowChartHtml(k, el.dataset.proc, c.dataset.chartSlot);
    }
  }
  // l'adresse de la carte de chaque procédure choisie, demandée une fois à aerodb (chartUrl, SOG-0045) : une adresse, null (aucune
  // carte connue) ; absente tant que la réponse n'est pas venue. Clé : terrain, sorte, identifiant
  const chartOfProc = new Map();
  /** Les choix d'un côté qui ont une carte (SOG-0045) : la piste ({ icao, kind: 'RWY', id, name, runways } : aerodb y met l'ADC ou
   *  la VAC), puis la fiche de la SID (départ), de la STAR et de l'approche (arrivée) telles qu'aerodb les a données ; « aucune » et
   *  une fiche absente des lignes ne comptent pas. label : ce que dit le lien (« 13R », « SID », « STAR », « APP »). */
  function chosenOf(icao, side) {
    const o = CF.proceduresOf(host.flight())[side] || {},
      recs = adOf(icao).recs,
      out = [];
    if (typeof o.rwy === 'string' && o.rwy) out.push({
      label: o.rwy,
      proc: Object.freeze({
        icao,
        kind: 'RWY',
        id: `${icao}.RWY.${o.rwy}`,
        name: o.rwy,
        runways: [o.rwy]
      })
    });
    for (const f of side === 'dep' ? ['sid'] : ['star', 'app']) {
      const r = typeof o[f] === 'string' ? recs.get(o[f]) : null;
      if (r) out.push({
        label: f.toUpperCase(),
        proc: r
      });
    }
    return out;
  }
  /** L'adresse de la carte d'un choix (chartUrl d'aerodb, jamais composée ici) : une adresse https://, null, ou undefined tant que la
   *  réponse n'est pas venue (demandée à la première vue ; la réponse remplit les emplacements du terrain). */
  function chartOf(icao, it) {
    if (typeof ctx.aerodb?.chartUrl !== 'function') return null;
    const key = `${icao}|${it.proc.kind}|${it.proc.id}`;
    if (!chartOfProc.has(key)) {
      chartOfProc.set(key, undefined);
      Promise.resolve().then(() => ctx.aerodb.chartUrl(it.proc)).catch(() => null).then(url => {
        chartOfProc.set(key, typeof url === 'string' && /^https:\/\/[^\s"'<>]+$/.test(url) ? url : null);
        refillSlots(icao);
      });
    }
    return chartOfProc.get(key);
  }
  /** SOG-0308 : le lien « Carte » d'une ligne (rwy : la piste, main : la SID ou la STAR, app : l'approche), quand aerodb connaît la carte
   *  du choix (chartUrl) ; '' sinon, ou tant que la réponse n'est pas venue (l'emplacement se remplit à la réponse). */
  function rowChartHtml(icao, side, row) {
    const k = String(icao || '').toUpperCase();
    if (!isIcaoAlpha(k)) return ''; // sans chartUrl, la page de données reste (SOG-0330)
    // SOG-0298 : l'approche choisie par sa carte a sa carte sur sa ligne (l'adresse donnée par aerodb.chartOnly)
    const acx = row === 'app' && side === 'arr' ? appChartOf(CF.proceduresOf(host.flight()).arr) : null;
    if (acx && CF.proceduresOf(host.flight()).arr?.app === undefined) {
      const u = chartOfChoice({
        chartOnly: adOf(k).chartOnly || []
      }, acx)?.url;
      return u && /^https:\/\/[^\s"'<>]+$/.test(u) ? `<a class="fu-procsrc" data-chart="APPCHART" href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(tt(TX.procChartOne))}</a>` : '';
    }
    const kinds = {
        rwy: ['RWY'],
        main: ['SID', 'STAR'],
        app: ['APP']
      } [row] || [],
      it = chosenOf(k, side).find(x => kinds.includes(x.proc.kind)),
      url = it ? chartOf(k, it) : null,
      // SOG-0330 : « Carte » ouvre la page DESSINÉE ; la page de données de la procédure (source.url, LFLC ILS 26 : un tableau) est
      // « Données », un second lien ; une carte qui n'est que cette page n'est pas dite « Carte »
      data = /^https:\/\/[^\s"'<>]+$/.test(String(it?.proc?.source?.url || '')) ? String(it.proc.source.url) : '',
      chart = url && url !== data ? `<a class="fu-procsrc" data-chart="${esc(it.proc.kind)}" href="${esc(url)}" target="_blank" rel="noopener noreferrer" title="${esc(String(it.proc.name || it.label))}">${esc(tt(TX.procChartOne))}</a>` : '',
      dl = data ? `<a class="fu-procsrc" data-procdata="${esc(it.proc.kind)}" href="${esc(data)}" target="_blank" rel="noopener noreferrer">${esc(tt(TX.procDataOne))}</a>` : '';
    return [chart, dl].filter(Boolean).join('<span class="fu-sep" aria-hidden="true"> · </span>');
  }
  /** Les documents sans lien public des procédures choisies d'un côté (autre source que l'eAIP) : pour le title de la ligne. */
  function sourceTitle(m, side) {
    const o = CF.proceduresOf(host.flight())[side] || {};
    return (side === 'dep' ? ['sid'] : ['star', 'app']).map(k => typeof o[k] === 'string' ? (m.all || []).find(r => r.id === o[k]) : null)
      .filter(r => r && !/^https:\/\//.test(String(r.source?.url || '')) && r.source?.file).map(r => r.source.file).join(' · ');
  }

  // ------------------------------------------------------------ dessin sur place
  /** Pointeur grossier (écran tactile) : après un changement, le focus n'est jamais rendu à une liste — le sélecteur natif se
   *  rouvrirait aussitôt (utilisateur, 29/10 : « le choix d'une procédure réaffiche immédiatement le popdown »). */
  const coarse = () => !!window.matchMedia?.('(pointer: coarse)').matches;
  /** Trois colonnes seulement si rien n'y déborde : sinon une seule (fu-one) ; refait quand la largeur de la boîte change. */
  const fitted = new WeakSet();

  function fitGrid(box) {
    box.classList.remove('fu-one');
    if (box.scrollWidth > box.clientWidth + 1) box.classList.add('fu-one');
    fitTitles(box);
    if (fitted.has(box) || typeof ResizeObserver !== 'function') return;
    fitted.add(box);
    let w = box.clientWidth;
    const ro = new ResizeObserver(() => {
      if (!box.isConnected) return ro.disconnect();
      if (box.clientWidth !== w) {
        w = box.clientWidth;
        fitGrid(box);
      }
    });
    ro.observe(box);
  }
  /** K3836 : la ligne repliée d'un côté, sur une ligne tant qu'elle tient (le nom ayant cédé en entier) ; sinon le résumé passe sur la ligne 2 (fu-sum2).
   *  K3839 : puis, la ligne posée, le nom qui ne montre plus trois lettres et « … » disparaît entier (le code OACI suffit). */
  function fitTitles(box) {
    const g = fitTitles.g ||= document.createElement('canvas').getContext('2d');
    for (const t of box.querySelectorAll('.fu-proctitle')) {
      const n = t.querySelector('.fu-procname');
      t.classList.remove('fu-sum2');
      n?.classList.remove('fu-noname');
      if (t.closest('.fu-folded') && t.scrollWidth > t.clientWidth + 1) t.classList.add('fu-sum2');
      if (!n) continue;
      g.font = getComputedStyle(n).font;
      const three = [...n.textContent].slice(0, 3).join(''); // trois lettres (un nom plus court : entier)
      if (n.clientWidth + 0.5 < Math.min(g.measureText(n.textContent).width, g.measureText(`${three}…`).width)) n.classList.add('fu-noname');
    }
  }
  /** Pose un texte HTML dans un élément seulement s'il a changé ; le focus qui était dans l'élément (un bouton de la ligne) est rendu à
   *  son équivalent. */
  function setHtml(el, html) {
    if (painted.get(el) === html) return;
    const had = el.contains(document.activeElement) && el !== document.activeElement ? document.activeElement : null,
      sel = had ? (had.dataset?.k ? `[data-k="${had.dataset.k}"]` : had.dataset?.do ? `[data-do="${had.dataset.do}"]` : '') : '';
    el.innerHTML = html;
    painted.set(el, html);
    if (sel && !(coarse() && el.tagName === 'SELECT')) el.querySelector(sel)?.focus();
  }
  /** La ligne de la vue des procédures où va chaque liste (SOG-0308) : la piste ; la SID ou la STAR et sa transition ; l'approche et la
   *  sienne. */
  const ROW_OF = {
    rwy: 'rwy',
    sid: 'main',
    star: 'main',
    trans: 'main',
    app: 'app',
    appTrans: 'app'
  };
  /** Une ligne du côté ouvert (SOG-0308) : son nom, sa valeur en mots, sa source en petit, UN geste « Changer » à droite ; la liste
   *  qu'il ouvre est à sa place, dessous (les listes data-k de toujours). */
  const rowHtml = (side, row, label, fields) => `<div class="fu-prow" data-prow="${row}"><span class="fu-plab">${esc(tt(label))}</span><span class="fu-pval" data-r="v-${row}"></span><span class="fu-psrc" data-r="s-${row}">${row === 'app' ? '<span class="fu-appaid" data-r="aid" data-appaid hidden></span>' : ''}<span data-r="src-${row}"></span><span data-chart-slot="${row}"></span></span>${row === 'rwy' ? '<p class="fu-rwyprob" data-r="rwyprob" data-rwyprob hidden></p>' : ''}<button type="button" class="fu-pchange" data-do="procchange" data-side="${side}" data-row="${row}" aria-expanded="false">${esc(tt(TX.procChangeBtn))}</button><div class="fu-plist" data-r="l-${row}" hidden>${fields.map(f => `<label class="f-field fu-pf fu-pf-${f.cls}"><span class="fu-pflab">${esc(tt(f.label))}</span><select data-k="${f.k}"></select></label>`).join('')}</div>${row === 'main' ? '<p class="fu-kindcharts f-muted" data-r="kindcharts" data-kindcharts hidden></p><p class="fu-doubtline" data-r="doubt-main" data-doubtmain hidden></p>' : ''}${row === 'app' ? '<p class="fu-nolink f-muted" data-r="nolink" data-nolink hidden></p><p class="fu-doubtline" data-r="doubt" data-doubtline hidden></p><p class="fu-chartonly f-muted" data-r="chartonly" data-chartonly hidden></p>' : ''}</div>`;
  /** Squelette d'un côté (SOG-0308) : l'en-tête, la phrase du côté replié, puis, déplié, les trois lignes et le pied « Source et
   *  cartes » ; sans donnée, la ligne de lecture seule (« Lire les procédures »), toujours vue. patchSide remplit le tout. */
  const skeleton = (side, m, fields) => {
    const of = row => fields.filter(f => ROW_OF[f.k.split('-')[2]] === row),
      rows = m.nodata ? '' : `<div class="fu-prows">${rowHtml(side, 'rwy', TX.procRwy, of('rwy'))}${rowHtml(side, 'main', side === 'dep' ? TX.procSidRow : TX.procStarRow, of('main'))}${side === 'arr' ? rowHtml(side, 'app', TX.procApp, of('app')) + `<div class="fu-prow fu-pterrain" data-terrainrow><span class="fu-plab">${esc(tt(TX.procTerrain))}</span><span class="fu-pval" data-r="v-terrain" data-terrain></span></div>` : ''}</div>`;
    return `<div class="fu-proc${cardState.open === side || m.nodata ? '' : ' fu-folded'}"${m.nodata ? ' data-nodata="1"' : ''} data-proc="${side}" data-icao="${esc(m.icao)}"><div class="fu-proctitle" data-r="title" data-do="procfold" data-side="${side}"></div>${m.nodata ? '<div class="fu-procmeta f-muted" data-r="meta"></div>' : `${rows}<p class="fu-lnmline f-warn" data-r="lnm" data-lnmline hidden></p>${foldHtml({ cls: 'fu-procfoot', attrs: { 'data-procfoot': true }, title: tt(TX.procFoot), body: '<div class="fu-procmeta f-muted" data-r="meta"></div>' })}`}</div>`;
  };
  // l'ILS de la base pour une piste d'un terrain (SOG-0176) : clé « OACI|piste » → la fiche nettoyée, null (aucun), absente tant que la
  // réponse n'est pas venue (demandée une fois)
  const aids = new Map();
  /** L'ILS d'une piste, d'après la base publiée (aerodb.navaids autour du terrain ; une entrée non fiable : chaque champ vérifié). */
  function aidOf(icao, rwy) {
    const k = `${icao}|${rwy}`;
    if (!aids.has(k) && typeof ctx.aerodb?.navaids === 'function') {
      aids.set(k, undefined);
      Promise.resolve().then(async () => {
        const ad = (await ctx.aerodb.aerodromes({
          icao
        }))?.[0];
        if (!ad || !Number.isFinite(+ad.lat) || !Number.isFinite(+ad.lon)) return null;
        const list = await ctx.aerodb.navaids({
          lat: +ad.lat,
          lon: +ad.lon,
          radiusNm: 15
        });
        const x = (list || []).find(n => n?.kind === 'ILS' && String(n.ad || '').toUpperCase() === icao && PR.sameRwy(n.rwy, rwy));
        if (!x || !/^[A-Z0-9]{1,5}$/.test(String(x.id || '')) || !/^1[01]\d\.\d{1,3}$/.test(String(x.freq || ''))) return null;
        const axis = Number.isFinite(+x.bearing) && +x.bearing >= 0 && +x.bearing <= 360 ? Math.round(+x.bearing) % 360 || 360 : null;
        return {
          id: String(x.id),
          freq: String(x.freq),
          axis,
          dme: x.dme === true
        };
      }).catch(() => null).then(v => {
        aids.set(k, v || null);
        if (!host.gone() && v) {
          render(); // la ligne et le résumé du titre (une réponse par piste : pas de boucle)
          host.aidsChanged?.(); // le bloc « Aides radio » de l'étape Départ (SOG-0200)
        }
      });
    }
    return aids.get(k);
  }
  /** L'aide de l'approche choisie à l'arrivée : { t: [, I | L, piste], x: l'ILS } ; null sans approche ILS / LOC ou sans ILS en base
   *  (ou tant que la réponse n'est pas venue). */
  function aidFor(m) {
    const ac = appChartOf(CF.proceduresOf(host.flight()).arr),
      ct = ac && CF.proceduresOf(host.flight()).arr?.app === undefined ? /^(ILS|LOC)\b/i.exec(ac.name) : null;
    // SOG-0298 : une approche ILS / LOC choisie par sa carte lit le moyen de sa piste dans la base (condition 2 : jamais gardé dans le vol)
    if (ct && ac.runway) {
      const x = aidOf(m.icao, ac.runway);
      return x ? {
        t: [ct[0], ct[1].toUpperCase() === 'ILS' ? 'I' : 'L', ac.runway],
        x
      } : null;
    }
    const id = CF.proceduresOf(host.flight()).arr?.app,
      rec = id ? adOf(m.icao).recs?.get(id) : null,
      a = rec ? PR.arincApp(rec) : '',
      t = /^([IL])(\d{2}[LRC]?)/.exec(a),
      x = t ? aidOf(m.icao, t[2]) : null;
    return x ? {
      t,
      x
    } : null;
  }
  /** La ligne de l'aide de l'approche choisie à l'arrivée (voir l'en-tête) ; '' sans approche ILS / LOC ou sans ILS en base. */
  function aidHtml(m) {
    const f = aidFor(m);
    if (!f) return '';
    const {
      t,
      x
    } = f;
    const line = x.axis !== null ? tt(TX.appAid, {
      type: t[1] === 'I' ? 'ILS' : 'LOC',
      rwy: t[2],
      id: x.id,
      freq: x.freq,
      axis: String(x.axis).padStart(3, '0')
    }) : `${t[1] === 'I' ? 'ILS' : 'LOC'} ${t[2]} · ${x.id} ${x.freq}`;
    return esc(line + (x.dme ? ' · DME' : ''));
  }
  /** L'ILS de l'approche choisie à l'arrivée, pour le bloc « Aides radio » de l'étape Départ (SOG-0200) : le texte de la ligne de la
   *  carte des procédures (« ILS 13R · ITST 110.30 · axe 132° · DME »), '' sans approche ILS / LOC ou sans ILS en base (rien d'inventé). */
  function approachAid() {
    const icao = String(host.flight()?.route?.arr || '').toUpperCase();
    return isIcao(icao) ? aidHtml({
      icao
    }) : '';
  }
  /** SOG-0569 : « Aucune liaison publiée entre {fin} (fin de {arrivee}) et {debut} (début de l'approche). » — la fin de la STAR choisie
   *  (son dernier point situé) et le début de l'approche choisie (sa transition si elle en a une, sinon l'approche : son premier point
   *  situé) ne se rejoignent pas ; la règle de la Carte (procs.js procGap) : même nom à moins de 3 NM, sinon à moins de 0,3 NM. '' quand
   *  l'approche reprend la fin de la STAR, quand l'une des deux n'est pas choisie ou que ses points ne sont pas lus, et (l'ergonome,
   *  04/12/2026) quand l'une des fiches qu'elle nomme est écartée du chemin (useOf : 'dropped') — la ligne de l'approche dit déjà « non
   *  comptée dans la distance ». Texte brut (textContent). */
  function noLinkText(m) {
    const a = CF.proceduresOf(host.flight()).arr || {},
      recs = adOf(m.icao).recs,
      get = id => id && recs ? recs.get(id) || null : null,
      star = get(a.star),
      app = get(a.appTrans) || get(a.app),
      at = p => !!p && p.lat !== null && p.lon !== null && Number.isFinite(+p.lat) && Number.isFinite(+p.lon),
      e = [...(Array.isArray(star?.points) ? star.points : [])].reverse().find(at),
      b = (Array.isArray(app?.points) ? app.points : []).find(at);
    if (!get(a.app) || !e?.id || !b?.id) return '';
    if ([star, get(a.appTrans), get(a.app)].some(r => r && useOf(r) === 'dropped')) return '';
    if (gcNm(e, b) < (String(e.id).toUpperCase() === String(b.id).toUpperCase() ? 3 : .3)) return '';
    return tt(TX.procNoLink, {
      fin: String(e.id),
      arrivee: nameOfId(a.star, 'star'),
      debut: String(b.id)
    });
  }
  /** Pose la ligne de l'aide (cachée quand elle est vide : pas de place laissée). */
  function setAid(el, m) {
    // SOG-0308 : sur la ligne Approche, l'indicatif et la fréquence du moyen (« TST 110,30 », la virgule de la langue) ; la ligne
    // complète (type, piste, axe, DME) en infobulle
    const f = m ? aidFor(m) : null,
      freq = f ? Number(f.x.freq).toLocaleString(ctx.lang?.() || 'fr', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 3
      }) : '',
      html = f ? esc(`${f.x.id} ${freq}`) : '';
    setHtml(el, html);
    el.hidden = !html;
    if (html) el.title = aidHtml(m).replace(/&#(\d+);/g, (_, n) => String.fromCharCode(+n));
    else el.removeAttribute('title');
  }
  /** SOG-0308 : les valeurs des lignes d'un côté ouvert, leurs sources, la liste ouverte par « Changer » ; la ligne Piste passe en
   *  avertissement quand la piste choisie n'est pas la mieux orientée (le geste pour la prendre est sur la ligne). */
  function patchRows(el, side, m) {
    const v = valuesOf(side, m),
      p = probableRwy(m),
      todo = tt(TX.procToChoose),
      val = (row, text) => {
        const e = el.querySelector(`[data-r="v-${row}"]`);
        if (!e) return;
        setHtml(e, esc(text || todo));
        e.toggleAttribute('data-todo', !text);
      },
      src = (row, text) => {
        const e = el.querySelector(`[data-r="src-${row}"]`);
        if (e) setHtml(e, esc(text || ''));
      },
      byId = adOf(m.icao).recs || new Map(),
      o = CF.proceduresOf(host.flight())[side] || {},
      mainRec = byId.get(o[side === 'dep' ? 'sid' : 'star']);
    val('rwy', v.rwyText);
    const hm = /^(\d{2})(\d{2})$/.exec(String(m.wind?.at || ''));
    src('rwy', m.wind && Number.isFinite(+m.wind.dir) ? tt(m.wind.src === 'TAF' ? TX.procTafSrc : TX.procMetarSrc, {
      at: m.wind.src === 'TAF' && hm ? `${hm[1]}:${hm[2]}Z` : hm ? tt(TX.procMetarAt, {
        h: hm[1],
        m: hm[2]
      }) : m.wind.at ? `${m.wind.at}Z` : '—',
      dir: String(Math.round(+m.wind.dir)).padStart(3, '0'),
      kt: Math.round(+m.wind.kt)
    }) : '');
    // retouche de SOG-0332 (KDEN « 16L — face 3 kt » en avertissement) : l'avertissement est réservé au vent ARRIÈRE ; une piste de
    // vent de face qui n'est pas la mieux orientée garde sa ligne calme, la mieux orientée proposée dessous (« Prendre la 25 »)
    el.querySelector('[data-prow="rwy"]')?.classList.toggle('fu-pwarn', !!(v.rwy && p && PR.rwNum(p.r.id) !== v.rwy && v.w?.c && Math
      .round(-v.w.c.head) >= 1));
    val('main', v.proc === null ? tt(TX.procNone) : v.proc);
    // SOG-0210 (second refus) : la source sur la ligne — celle de la procédure choisie, sinon, avant tout choix, celle de toute la liste
    // quand elle vient de Little Navmap
    const listLnm = kinds => {
        const l = kinds.flatMap(k => m.lists?.[k] || []);
        return l.length && l.every(isLnm) ? tt(TX.procSrcLnm) : '';
      },
      appRec = byId.get(o.app);
    src('main', mainRec ? srcLine(mainRec) : o[side === 'dep' ? 'sid' : 'star'] === undefined ? listLnm([side === 'dep' ? 'SID' :
      'STAR'
    ]) : '');
    // SOG-0817 : la ligne de l'approche dit aussi qu'elle est lue en partie (srcLine), comme celle de la STAR
    // SOG-0821 : puis ce que sa carte publiée imprime, un segment après ce qu'elle écrit déjà (l'écrivain commun, chart_notes.js)
    if (side === 'arr') src('app', appRec ? [srcLine(appRec), CN.chartNote(appRec, tt)].filter(Boolean).join(' · ') : o.app === undefined ?
      listLnm(['APP']) : '');
    val('app', v.app === null ? tt(TX.procNone) : v.app);
    const tr = el.querySelector('[data-r="v-terrain"]');
    if (tr) setHtml(tr, terrainHtml(m));
    for (const c of el.querySelectorAll('[data-chart-slot]')) setHtml(c, rowChartHtml(m.icao, side, c.dataset.chartSlot));
    for (const row of el.querySelectorAll('[data-prow]')) {
      const on = cardState.change === `${side}:${row.dataset.prow}`,
        list = row.querySelector('.fu-plist'),
        b = row.querySelector('[data-do="procchange"]');
      if (list) list.hidden = !on;
      if (b) {
        b.setAttribute('aria-expanded', String(on));
        const label = tt(on ? TX.procCloseBtn : TX.procChangeBtn);
        if (b.textContent !== label) b.textContent = label; // SOG-1034 : réécrit seulement quand son mot change
      }
    }
  }
  /** SOG-0325 : la ligne « Terrain » de l'arrivée — l'altitude du terrain (la base), puis chaque QNH connu, celui de l'ATIS d'abord
   *  (« QNH 1016 (ATIS VATSIM F) · QNH 1015 (METAR de 14 h 25 Z) ») ; une valeur égale n'est dite qu'une fois ; sans METAR ni ATIS,
   *  « QNH inconnu ». Rien d'inventé : sans altitude dans la base, l'altitude n'est pas dite. */
  function terrainHtml(m) {
    const e = elevOf(m.icao),
      parts = Number.isFinite(e) ? [tt(TX.procElev, {
        e: Math.round(e).toLocaleString(ctx.lang?.() || 'fr')
      })] : [],
      seen = new Set();
    for (const a of host.atisInfo?.(m.icao, 'arr') || [])
      if (Number.isInteger(a?.qnh) && !seen.has(a.qnh)) {
        seen.add(a.qnh);
        parts.push(tt(TX.procQnhAtis, {
          q: a.qnh,
          net: NET_NAME[a.net] || '',
          letter: a.letter || ''
        }).replace(/\s+\)/, ')'));
      }
    const mq = host.metarQnh?.(m.icao),
      hm = /^(\d{2})(\d{2})$/.exec(String(mq?.at || ''));
    if (mq && !seen.has(mq.qnh)) {
      seen.add(mq.qnh);
      parts.push(tt(TX.procQnhMetar, {
        q: mq.qnh,
        at: hm ? tt(TX.procMetarAt, {
          h: hm[1],
          m: hm[2]
        }) : '—'
      }));
    }
    if (!seen.size) parts.push(tt(TX.procQnhUnknown));
    // SOG-0325 (l'ergonome) : sans QNH, le geste de l'étape Météo offert sur place (le pilote ne change pas d'écran pour remplir la ligne)
    const wx = !seen.size ? host.wxReadHtml?.() || '' : '';
    return esc(parts.join(' · ')) + (wx ? ` ${wx}` : '');
  }
  // SOG-0325 : l'altitude d'un terrain dans la base (aerodb.aerodromes, ft) : null (inconnue), absente tant que la réponse n'est pas venue
  const elevs = new Map();
  /** L'altitude du terrain (ft) d'après la base publiée, demandée une fois ; la ligne redessinée à la réponse. */
  function elevOf(icao) {
    if (!elevs.has(icao) && typeof ctx.aerodb?.aerodromes === 'function') {
      elevs.set(icao, undefined);
      Promise.resolve().then(() => ctx.aerodb.aerodromes({
        icao
      })).then(list => {
        const e = +list?.[0]?.elev;
        return Number.isFinite(e) && e > -1500 && e < 30000 ? e : null;
      }).catch(() => null).then(v => {
        elevs.set(icao, v);
        if (!host.gone() && v != null) render();
      });
    }
    return elevs.get(icao);
  }
  /** SOG-0325 : le vent d'un ATIS en mots (« 130° / 12 kt », « vent nul »). */
  const atisWind = w => w.kt === 0 ? tt(TX.windCalm) : `${String(w.dir).padStart(3, '0')}° / ${w.kt} kt`;
  /** « Changer » d'une ligne (SOG-0308) : ouvre la liste de CETTE ligne, à sa place, et ferme celle qui l'était ; « Fermer » la referme. */
  function change(side, row) {
    const k = `${side}:${row}`;
    cardState.change = cardState.change === k ? '' : k;
    for (const el of host.body()?.querySelectorAll('.fu-proc[data-proc]') || [])
      for (const r of el.querySelectorAll('[data-prow]')) {
        const on = cardState.change === `${el.dataset.proc}:${r.dataset.prow}`,
          list = r.querySelector('.fu-plist'),
          b = r.querySelector('[data-do="procchange"]');
        if (list) list.hidden = !on;
        if (b) {
          b.setAttribute('aria-expanded', String(on));
          const label = tt(on ? TX.procCloseBtn : TX.procChangeBtn);
          if (b.textContent !== label) b.textContent = label; // SOG-1034 : réécrit seulement quand son mot change
        }
      }
    if (cardState.change === k && !coarse()) host.body()?.querySelector(`[data-proc="${side}"] [data-prow="${row}"] select`)?.focus();
  }
  /** Met un côté à jour sur place : le titre, la ligne discrète et les options de chaque liste, chacun seulement s'il a changé. */
  function patchSide(el, side, m, fields) {
    el.classList.toggle('fu-folded', cardState.open !== side && !m.nodata); // sans donnée, la ligne de lecture reste visible
    setHtml(el.querySelector('[data-r="title"]'), titleHtml(side, m));
    setHtml(el.querySelector('[data-r="sum"]'), summaryHtml(side, m));
    if (!m.nodata) patchRows(el, side, m);
    const meta = el.querySelector('[data-r="meta"]');
    setHtml(meta, metaHtml(m, side));
    const t = sourceTitle(m, side);
    if (t) meta.title = t;
    else meta.removeAttribute('title');
    for (const f of fields) setHtml(el.querySelector(`select[data-k="${f.k}"]`), f.html);
    const aid = el.querySelector('[data-r="aid"]');
    if (aid) setAid(aid, m);
    // SOG-0569 : la liaison manquante entre l'arrivée et l'approche choisies, dite sous l'approche (jamais un trait inventé)
    const nl = el.querySelector('[data-r="nolink"]');
    if (nl) {
      const t = side === 'arr' ? noLinkText(m) : '';
      if (nl.textContent !== t) nl.textContent = t;
      nl.hidden = !t;
    }
    // SOG-0232 : les approches que l'AIP ne donne qu'en carte (sans table de codage : conventionnelles, ILS de LFST), chacune avec son
    // lien vers la carte (l'adresse composée par aerodb.chartOnly, jamais ici)
    // SOG-0090 : la piste probable d'après le METAR, dite en tête des listes avec son geste ; jamais posée d'office, cachée quand elle
    // est déjà celle du vol
    // SOG-0090, second lot : au-dessus, la piste en service d'après l'ATIS de chaque réseau du vol (host.atis : la piste, la lettre,
    // l'heure ; une ligne par réseau qui en a une, sans en préférer un) ; la ligne du METAR dessous quand elle diffère, tue quand elle
    // concorde ; rien de ce qui est déjà la piste du vol
    const rp = el.querySelector('[data-r="rwyprob"]');
    if (rp) {
      const cur = PR.rwNum(CF.proceduresOf(host.flight())[side]?.rwy),
        rwOf = k => (m.rwys || []).find(r => PR.rwNum(r.id) === k),
        atis = m.nodata ? [] : (host.atis?.(m.icao, side, (m.rwys || []).map(r => PR.rwNum(r.id))) || []).filter(a => a?.rwys?.length && a
          .rwys.every(rwOf)),
        said = new Set(atis.flatMap(a => a.rwys)),
        p = m.nodata ? null : probableRwy(m),
        // SOG-0325 : la ligne de l'ATIS porte tout — « ATIS F · VATSIM · piste 13R · QNH 1016 · 130° / 12 kt · 1655Z » ; une ligne par
        // réseau qui dit une piste, un QNH ou un vent, même quand sa piste est celle du vol (le geste seulement quand elle diffère)
        infos = m.nodata ? [] : (host.atisInfo?.(m.icao, side) || []).filter(i => i?.qnh != null || i?.wind),
        nets = [...new Set([...atis.map(a => a.net), ...infos.map(i => i.net)])],
        lines = nets.map(net => {
          const a = atis.find(x => x.net === net),
            i = infos.find(x => x.net === net) || {},
            letter = a?.letter || i.letter || '',
            parts = [letter ? `ATIS ${letter}` : 'ATIS', NET_NAME[net] || '', a ? tt(TX.procRwyWord, {
              r: a.rwys.join(', ')
            }) : '', Number.isInteger(i.qnh) ? `QNH ${i.qnh}` : '', i.wind ? atisWind(i.wind) : '', a?.at || i.at || ''].filter(Boolean),
            take = a && !a.rwys.includes(cur) ? a.rwys.map(k => `<button type="button" data-do="rwyprob" data-side="${side}" data-rwy="${esc(rwOf(k).id)}">${esc(a.rwys.length > 1 ? tt(TX.procAtisTakeOne, { rwy: k }) : tt(TX.procAtisTake))}</button>`).join(' ') : '';
          return `<span class="fu-rwyline" data-atisline="${esc(net)}"><span>${esc(parts.join(' · '))}</span>${take ? ` ${take}` : ''}</span>`;
        });
      // retouche de l'ergonome (23 h 36) : une ATIS qui donne une piste en service, son geste est le SEUL (le choix du contrôle) ; la
      // suggestion par le vent ne revient que sans piste d'ATIS
      if (p && !atis.length && PR.rwNum(p.r.id) !== cur && !said.has(PR.rwNum(p.r.id))) {
        const pw = runwayWind(m, p.r, +host.crossLimit?.() || 0);
        lines.push(`<span class="fu-rwyline" data-metarline><button type="button" data-do="rwyprob" data-side="${side}" data-rwy="${esc(p.r.id)}" title="${esc(tt(m.wind.src === 'TAF' ? TX.procRwyProbTaf : TX.procRwyProb, { rwy: PR.rwNum(p.r.id), at: m.wind.at ? m.wind.src === 'TAF' ? `${m.wind.at.slice(0, 2)}:${m.wind.at.slice(2)}Z` : `${m.wind.at}Z` : '—', dir: String(Math.round(+m.wind.dir)).padStart(3, '0'), kt: Math.round(+m.wind.kt) }))}">${esc(tt(pw?.c?.head > 0 ? TX.procRwyTakeHead : TX.procRwyTakeOne, { rwy: PR.rwNum(p.r.id) }))}</button></span>`);
      }
      rp.hidden = !lines.length;
      setHtml(rp, lines.join(''));
    }
    // SOG-0210 : une procédure choisie lue de Little Navmap, dite sous les listes (source, usage personnel) ; second refus (13/11) : dès
    // que les listes du côté en viennent, avant tout choix (« rien sur la zone de choix »)
    const ll = el.querySelector('[data-r="lnm"]');
    if (ll) {
      const lnm = chosenLnm(side, m),
        any = (m.all || []).some(isLnm);
      ll.hidden = !lnm.length && !any;
      setHtml(ll, lnm.length ? esc(tt(TX.procLnmChosen, {
        list: lnm.join(', ')
      })) : any ? esc(tt(TX.procLnmLists)) : '');
    }
    // retouche de F139 : une fiche en doute choisie, sa raison dite en clair sous sa liste (pas de survol sur un téléphone) ; SOG-0816 :
    // la SID ou la STAR (et sa transition) sous la sienne, la même ligne
    for (const [row, key] of [
        ['main', 'doubt-main'],
        ['app', 'doubt']
      ]) {
      const dl = el.querySelector(`[data-r="${key}"]`);
      if (!dl) continue;
      const rec = chosenDoubt(m, side, row);
      dl.hidden = !rec;
      setHtml(dl, rec ? `⚑ ${esc(tt(TX.procDoubt))} : ${esc(doubtWhy(rec))}` : '');
    }
    // SOG-0374 lot C : les cartes SID / STAR de l'AIP d'un terrain du Royaume-Uni, sur une ligne sous la liste ; jamais choisies (rien
    // n'en est lu), chacune un lien vers sa carte en ligne
    const kc = el.querySelector('[data-r="kindcharts"]');
    if (kc) {
      const list = m.kindCharts || [];
      kc.hidden = !list.length;
      setHtml(kc, list.length ? `${esc(tt(TX.procKindCharts, { kind: side === 'dep' ? 'SID' : 'STAR' }))} ${list.map(x => `<a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer" data-kindchart>${esc(String(x.name || '').slice(0, 40) || tt(TX.procChartLink))}</a>`).join('<span class="fu-sep" aria-hidden="true"> · </span>')}` : '');
    }
    const co = el.querySelector('[data-r="chartonly"]');
    if (co) {
      const list = chartOnlyOf(m),
        html = list.length ? list.map(x => `<span class="fu-chartline" data-chartline>${esc(tt(TX.procChartOnlyOne, { name: String(x.name || '').slice(0, 60) }))} · <a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer" data-chartonly-item>${esc(tt(TX.procChartLink))}</a></span>`).join('') :
        m.appNone && !(m.lists?.APP || []).length ? `<span data-appnone>${esc(tt(TX.procNoApp))}</span>` : '';
      co.hidden = !html;
      setHtml(co, html);
    }
  }
  /** Signature de la structure d'un côté : terrain, avec ou sans donnée, listes présentes. Changée, la boîte est refaite. */
  const structOf = (side, m, fields) => m ? `${side}:${m.icao}:${m.nodata ? 'n' : 'd'}:${fields.map(f => f.k).join(',')}` : `${side}:-`;
  /** Dessine les deux côtés dans la boîte : sur place quand la structure est celle déjà là, sinon la boîte est refaite (le champ au
   *  clavier est retrouvé par son data-k). */
  function paint(box, models) {
    const sides = ['dep', 'arr'].map((side, i) => {
        const m = models[i];
        return m?.wait ? {
          side,
          wait: m
        } : m ? {
          side,
          m,
          fields: fieldsOf(side, m)
        } : null;
      }),
      real = sides.filter(s => s?.m),
      // SOG-0345 : un côté en attente a sa ligne (« Lecture des procédures de LFML… », puis, à la borne, pas encore lues ou la limite)
      struct = sides.map((s, i) => s?.wait ? `${s.side}:wait:${s.wait.icao}:${s.wait.text}` : s ? structOf(s.side, s.m, s.fields) :
        structOf(['dep', 'arr'][i], null)).join('|');
    if (box.dataset.struct !== struct) {
      const k = box.contains(document.activeElement) ? document.activeElement.dataset?.k : null;
      box.innerHTML = sides.filter(Boolean).map(s => s.wait ? waitHtml(s.side, s.wait) : skeleton(s.side, s.m, s.fields)).join('');
      box.dataset.struct = struct;
      for (const s of real) patchSide(box.querySelector(`[data-proc="${s.side}"]`), s.side, s.m, s.fields);
      if (k && !coarse()) box.querySelector(`[data-k="${k}"]`)?.focus(); // ordinateur : la liste qui l'avait le retrouve
    } else
      for (const s of real) patchSide(box.querySelector(`[data-proc="${s.side}"]`), s.side, s.m, s.fields);
    fitGrid(box);
  }
  /** SOG-0345 : un côté dont le modèle n'est pas encore là — son terrain et une ligne qui dit pourquoi ; jamais un titre seul. */
  const waitHtml = (side, w) => `<div class="fu-proc" data-proc="${side}" data-procwait data-icao="${esc(w.icao)}"><div class="fu-proctitle"><b>${esc(tt(TX[side]))} ${esc(w.icao)}</b></div><p class="f-muted" data-procwaittext>${esc(w.text)}</p></div>`;
  /** SOG-0345 : la borne d'un côté (ms) : au-delà, la ligne d'attente dit que les procédures ne sont pas encore lues (ou la limite). */
  const SIDE_WAIT = 8000;
  // SOG-0345 (a) : le dernier modèle de chaque côté, par terrain — peint d'abord à la demande suivante, jamais remplacé par une attente
  const keptModels = new Map();
  /** Le terrain d'un côté du vol (4 signes), '' sinon ; SOG-0703 (l'ergonome, 28/11) : le code complet tapé dans son champ d'abord —
   *  dès que le code change, le côté se vide de ses procédures et dit la ligne d'attente, puis ce que la page choisit. */
  function icaoOfSide(side) {
    const r = host.flight().route || {},
      t = String(host.typed?.(side) || '').trim().toUpperCase(),
      v = String((side === 'dep' ? r.dep : r.arr) || '').trim().toUpperCase();
    return isIcao(t) ? t : isIcao(v) ? v : '';
  }
  /** SOG-0345 (b) : la phrase d'un côté en attente — la lecture en cours, puis, à la borne, la limite du dépôt (la phrase du bandeau du
   *  cadre, SOG-0337) ou « pas encore lues ; elles se lisent depuis le poste ». */
  async function waitText(icao, late) {
    if (!late) return tt(TX.procWaiting, {
      icao
    });
    const st = await Promise.resolve().then(() => ctx.data?.status?.()).catch(() => null),
      lim = st?.rateLimit;
    return lim ? tt(TX.procLimited, {
      who: String(lim.who || '').slice(0, 20),
      n: Math.max(1, Math.round(+lim.secs) || 1)
    }) : tt(TX.procNotYet, {
      icao
    });
  }
  /** Clé de ce que montrent les lignes : choix, terrains, vol démarré ; changée, sync redessine. */
  const rowsKey = () => JSON.stringify([host.key(), !!host.flight().started?.at, icaoOfSide('dep'), icaoOfSide('arr')]);
  /** SOG-0822 : ce que le chemin fait des fiches (host.uses), connu après la lecture des procédures du vol : changé seul, il ne change que
   *  les mots des lignes (la source d'une fiche lue en partie, procNoLink) — les deux côtés sont repeints de leurs derniers modèles, rien
   *  n'est redemandé à aerodb (SOG-0377 c, F234 : un choix de SID ne relit pas le terrain d'arrivée). */
  const usesKey = () => JSON.stringify(host.uses?.() || null);
  let usesDrawn = '';
  /** render(KEPT) : les deux côtés de leurs derniers modèles (keptModels), sans rien demander à aerodb ; un côté jamais lu l'est. */
  const KEPT = 'kept';
  /** Dessine la carte : à Route avant le départ, à Départ une fois le vol démarré (rien n'est verrouillé : départ et arrivée restent
   *  modifiables). Asynchrone (aerodb) ; la dernière demande seule est dessinée. SOG-0377 (c) : `only` ('dep' | 'arr') — un choix sur ce
   *  côté : l'autre reprend son dernier modèle (keptModels), sans rien redemander à aerodb sur son terrain. */
  async function render(only = '') {
    const body = host.body();
    if (!body || !host.plan()) return;
    const mine = ++seq,
      started = !!host.flight().started?.at,
      route = body.querySelector('[data-procbox="route"]'),
      start = body.querySelector('[data-procbox="start"]'),
      box = started ? start : route,
      other = started ? route : start;
    body.querySelector('[data-block="procs"]')?.classList.toggle('fu-hide', !started);
    body.querySelector('[data-block="procrows"]')?.classList.toggle('fu-hide',
      started); // la carte de l'étape Route n'existe qu'avant le départ
    if (other) {
      other.innerHTML = '';
      delete other.dataset.struct;
    }
    key = rowsKey();
    usesDrawn = usesKey();
    drawnWind = windKey(); // SOG-0377 (b) : le vent de chaque côté à ce dessin
    if (!box) return;
    // SOG-0345 (photo du 14/11 : le bloc réduit à son titre au téléphone) : chaque côté se peint dès que SON modèle est là ; ce que
    // l'appareil a déjà (le dernier modèle du terrain) d'abord ; ce qui manque dit « Lecture des procédures de LFML… », puis, à la
    // borne (SIDE_WAIT, la lecture continue), pas encore lues ou la limite du dépôt — jamais un titre seul
    const sides = ['dep', 'arr'],
      icaos = sides.map(icaoOfSide),
      got = icaos.map((k, i) => k ? keptModels.get(`${sides[i]}|${k}`) : null),
      waits = icaos.map(k => k ? tt(TX.procWaiting, {
        icao: k
      }) : ''),
      live = () => !host.gone() && mine === seq && !!host.body(),
      keep = m => {
        // toutes les fiches du terrain, retrouvées par leur identifiant quand une piste choisie en retire le choix
        adOf(m.icao).recs = new Map(m.all.map(r => [r.id, r]));
        adOf(m.icao).rwys = m.rwys.map(r => String(r.id)); // les pistes proposées : seules admises dans une proposition de la Carte
      },
      shown = () => got.map((m, i) => m !== undefined ? m : icaos[i] ? {
        wait: true,
        icao: icaos[i],
        text: waits[i]
      } : null);
    got.forEach(m => m && keep(m));
    if (got.some(m => m === undefined)) paint(box, shown());
    const late = setTimeout(async () => {
      const t = await Promise.all(icaos.map((k, i) => k && got[i] === undefined ? waitText(k, true) : waits[i]));
      if (!live()) return;
      t.forEach((x, i) => waits[i] = x);
      if (got.some(m => m === undefined)) paint(box, shown());
    }, SIDE_WAIT);
    const models = await Promise.all(sides.map((side, i) => (only && side !== only && got[i] ? Promise.resolve(got[i]) : sideModel(side))
      .catch(() => null).then(m => {
        if (!live()) return m;
        got[i] = m;
        if (m) {
          keptModels.set(`${side}|${m.icao}`, m);
          keep(m);
        }
        if (got.some(x => x === undefined)) paint(box, shown()); // l'autre côté attend encore : celui-ci est peint tout de suite
        return m;
      })));
    clearTimeout(late);
    if (!live()) return;
    paint(box, models);
    host.drawn?.(); // les fiches des deux terrains sont connues : le texte de route peut suivre le choix (§ 10.31)
    applyFocus();
    if (proposal)
      applyProposal(); // la proposition de la Carte, une fois les fiches des terrains connues (une piste unique suit son choix)
  }
  /** SOG-0377 (b) : le vent du METAR de chaque côté (host.wind), tel qu'un dessin le montre ; '' avant le premier dessin. */
  let drawnWind = '';
  const windKey = () => JSON.stringify(['dep', 'arr'].map(side => {
    const k = icaoOfSide(side);
    return k ? host.wind?.(k) || null : null;
  }));
  /** La météo est revenue (wxFetch) : la carte n'est redessinée que si le vent d'un côté a changé, ou qu'un côté l'attend encore (SOG-0210 :
   *  sa lecture redemandée, quatre fois au plus) ; sinon rien (SOG-0377 : un second dessin entier 2 s après chaque choix). */
  function windSync() {
    const k = windKey();
    if (k !== drawnWind || JSON.parse(k).some((w, i) => !w && icaoOfSide(['dep', 'arr'][i]))) render();
  }
  /** Redessine la carte si ce qu'elle montre a changé (appelée par chaque refresh de l'écran). */
  function sync() {
    adoptOnce();
    if (key !== rowsKey()) render();
    else if (usesDrawn !== usesKey()) render(KEPT);
  }
  /** SOG-0438 : une fois par couple de terrains du vol (la page rouverte), la lecture de procédures que le lanceur fait encore pour le
   *  départ ou l'arrivée est retrouvée (aerodb.adoptProcRead) et suivie comme une lecture lancée ici : le paquet du Royaume-Uni par
   *  readUk, l'eAIP et EAD Basic par read. Rien quand une lecture est déjà suivie par cette page, ni quand aerodb ne sait pas reprendre. */
  let adoptKey = '';

  function adoptOnce() {
    const r = host.flight()?.route || {},
      ids = [...new Set([r.dep, r.arr].map(x => String(x || '').toUpperCase()).filter(x => isIcao(x)))],
      k = ids.join('>');
    if (!k || k === adoptKey || typeof ctx.aerodb?.adoptProcRead !== 'function') return;
    adoptKey = k;
    (async () => {
      for (const icao of ids) {
        if (PRD.procReading() || ukReading || host.gone()) return;
        const sink = {
            fn: null
          },
          a = await Promise.resolve(ctx.aerodb.adoptProcRead(icao, {
            onProgress: p => sink.fn?.(p)
          })).catch(() => null);
        if (!a?.result) continue;
        return a.source === 'ukpkg' ? readUk(icao, {
          a,
          sink
        }) : read(icao, {
          a,
          sink
        });
      }
    })();
  }
  /** La carte est à refaire au prochain sync (le corps de l'écran est neuf). */
  function reset() {
    key = null;
    seq++;
  }
  /** Demande le focus du premier champ d'un côté (« Changer » de la Carte, #fuel?focus=arr), pris dès que le côté est dessiné. */
  function focus(side) {
    cardState.focus = side;
    cardState.open = side; // le côté demandé est déplié : sa première liste est visible
    cardState.change = `${side}:rwy`; // SOG-0308 : la liste de la piste, ouverte
  }
  /** Déplie un côté (et replie l'autre), ou le replie s'il l'était (une tape sur sa ligne de résumé, § 10.31). */
  function fold(side) {
    cardState.open = cardState.open === side ? '' : side;
    const body = host.body();
    for (const el of body?.querySelectorAll('.fu-proc[data-proc]') || []) {
      const on = el.dataset.proc === cardState.open,
        b = el.querySelector('.fu-procfold');
      el.classList.toggle('fu-folded', !on && !el.dataset.nodata);
      if (b) {
        b.setAttribute('aria-expanded', String(on));
        b.textContent = on ? '▾' : '▸';
      }
    }
    const box = body?.querySelector('.fu-procbox:not(:empty)');
    if (box) fitGrid(box);
  }
  /** Donne le focus à la première liste du côté demandé, dès qu'elle est dessinée et que l'écran n'est plus inerte. */
  function applyFocus() {
    const body = host.body();
    if (!cardState.focus || !body || body.inert || host.pending?.()) return; // pas avant l'écran complet : le dessin suivant le refait
    const row = body.querySelector(`[data-proc="${cardState.focus}"]`),
      el = row?.querySelector('select') || row?.querySelector('button:not([disabled])'); // la liste d'abord, pas « Relire »
    if (!el) return;
    cardState.focus = '';
    el.scrollIntoView?.({
      block: 'center'
    });
    el.focus();
  }

  // ------------------------------------------------------------ le choix du pilote
  /** Choix du pilote dans une liste (k = p-<côté>-<champ>) : route.procedures réécrite (by 'fuel', at), la transition d'une procédure
   *  changée retirée (rien d'autre : un choix en conflit avec un autre est gardé, marqué ⚠ dans les listes, sans notification), une
   *  procédure choisie sans piste qui n'en dessert qu'une posant cette piste. Les listes sont redessinées sur place aussitôt ; le vol
   *  est écrit et le devis refait UNE fois, SETTLE_MS après le dernier choix d'une série. */
  function choose(k, raw, quiet = false) {
    const [, side, field] = k.split('-'),
      f = host.flight(),
      r = host.route(),
      v = CF.proceduresOf(f),
      cur = {
        dep: {
          ...(v.dep || {})
        },
        arr: {
          ...(v.arr || {})
        }
      },
      o = cur[side],
      val = raw === '' ? undefined : raw === '__none' ? null : raw;
    if (!PROC_FIELDS[side]?.includes(field)) return;
    // SOG-0298 / SOG-0308 tranche 3b : une approche par sa carte, prise dans la liste des cartes de la base (jamais un texte libre) ;
    // elle remplace l'approche codée et sa transition, et une approche codée (ou « aucune ») la remplace (condition 3)
    const chart = side === 'arr' && field === 'app' && typeof raw === 'string' && raw.startsWith('__chart:');
    if (chart) {
      const x = adOf(String(host.route()?.arr || '').toUpperCase()).chartOnly?.[+raw.slice(8)];
      if (!x || !/^\d{1,2}$/.test(raw.slice(8))) return;
      o.appChart = {
        name: String(x.name || '').trim().slice(0, 60),
        runway: PR.rwNum(x.runway) || ''
      };
      delete o.app;
      delete o.appTrans;
      if (!o.rwy && o.appChart.runway) o.rwy = o.appChart.runway;
    } else {
      if (side === 'arr' && field === 'app') delete o.appChart;
      if (val === undefined) delete o[field];
      else o[field] = val;
    }
    // une procédure choisie avant la piste, qui n'en dessert qu'une, pose cette piste
    if (['sid', 'star', 'app'].includes(field) && typeof val === 'string' && !o.rwy) {
      const rec = recsNow().get(val),
        only = rec && !PR.servesAll(rec) ? [...new Set(rec.runways.map(PR.rwNum))] : [];
      if (only.length === 1) o.rwy = only[0];
    }
    // une piste choisie après une procédure publiée une fois par piste (« BOBSA 9E » pour 02, 06 et 07) : la fiche de la même famille qui
    // dessert cette piste remplace celle d'une autre piste (SOG-0021 : la 07 choisie gardait la fiche de la 02, « associée à une autre
    // piste ») ; sans fiche sœur pour cette piste, le choix reste et l'avertissement de conflit le dit
    if (field === 'rwy' && typeof val === 'string') {
      const all = [...recsNow().values()],
        key = rec => `${rec.kind}:${RT.compactName(PR.nameOf(rec) || rec.id)}:${rec.transition || ''}`;
      for (const f2 of ['sid', 'star', 'app']) {
        const rec = typeof o[f2] === 'string' ? recsNow().get(o[f2]) : null;
        if (!rec || PR.servesRwy(rec, val)) continue;
        const sib = all.find(x => x.icao === rec.icao && key(x) === key(rec) && !PR.servesAll(x) && PR.servesRwy(x, val));
        if (sib) o[f2] = sib.id;
      }
    }
    if (field === 'sid' || field === 'star') delete o.trans;
    if (field === 'app') {
      delete o.appTrans;
      // SOG-0751 (règle SOG-0569) : la transition qui commence au dernier point connu de l'arrivée (fin de la STAR choisie, sinon dernier
      // point de la route), quand elle est la seule, est prise avec l'approche ; le pilote en choisit une autre ensuite s'il veut
      const app = typeof val === 'string' ? recsNow().get(val) : null;
      if (side === 'arr' && app) {
        const apps = [...recsNow().values()].filter(x => x?.kind === 'APP' && x.icao === app.icao),
          star = typeof o.star === 'string' ? recsNow().get(o.star) : null,
          t = AT.defaultAppTrans(PR.appChoices(apps).transitionsOf(val), AT.lastKnownFix(star, r?.points, r?.arr));
        if (t) o.appTrans = t;
      }
    }
    if (o.appTrans && o.appTrans === o.app) delete o.appTrans; // la transition d'une approche n'est pas l'approche elle-même
    // l'autre côté reste tel quel : un « aucune » posé sur tout le côté (null) n'est pas changé en « pas choisi »
    r.procedures = {
      dep: side === 'dep' ? cleanSide(cur.dep) : keep(v.dep),
      arr: side === 'arr' ? cleanSide(cur.arr) : keep(v.arr),
      by: 'fuel',
      at: new Date().toISOString()
    };
    if (quiet) return; // plusieurs choix d'un coup (la proposition de la Carte) : un dessin et une écriture à la fin
    render(side); // SOG-0377 (c) : seul ce côté est relu ; l'autre garde son modèle
    settleSoon();
  }
  /** SOG-0377 : une série de choix attend sa fin (settleSoon) : le vol sera écrit à cette fin, pas avant. */
  const settling = () => !!timer;
  /** L'écriture différée des choix : une seule après le dernier d'une rafale (SETTLE_MS). */
  function settleSoon() {
    clearTimeout(timer);
    timer = setTimeout(() => {
      timer = null;
      if (!host.gone()) host.settled();
    }, SETTLE_MS);
  }

  // ------------------------------------------------------------ lecture à la demande
  /** « Lire les procédures de LFXX » et « Relire » : un seul geste, aerodb.fetchProcedures (un terrain par geste, rien en silence) ;
   *  un refus montre sa raison (reason, wait, message : la forme unique d'un refus du lanceur) dans une notification flottante (sans
   *  lanceur : la lecture se fait sur le poste, l'OFP SimBrief reste la source du vol). Un échec qui a vu des pages dit ses comptes
   *  (stats) après la raison. */
  async function read(icao, adopted = null) {
    // SOG-0948 : la lecture, ses mots et ses refus vivent dans le bloc partagé avec la Carte (proc_read.js)
    const res = await PRD.readProcedures(ctx, icao, {
      adopted,
      adState: host.adState,
      started: () => {
        if (!host.gone()) {
          key = null;
          render();
        }
      }
    });
    if (res === null) return; // une autre lecture court : le refus est dit
    live?.afterRead(icao, res);
  }
  /** Fin d'une lecture, rendue au montage vivant (peut être un autre que celui qui l'a lancée) : sur un succès, les comptes sont gardés
   *  et les fiches du terrain oubliées ; la carte est redessinée dans tous les cas (le bouton n'est plus occupé). */
  function afterRead(icao, res) {
    if (host.gone()) return;
    // SOG-0203 : les avertissements de cette lecture, gardés pour la ligne du terrain (textes du lecteur, bornés, échappés au dessin)
    adOf(icao).warnings = (Array.isArray(res?.warnings) ? res.warnings : []).slice(0, 20).map(w => String(w ?? '').replace(/\s+/g, ' ')
      .trim()
      .slice(0, 240)).filter(Boolean);
    if (res?.ok) {
      adOf(icao).stats = res.stats || null; // les fiches douteuses de cette lecture (stats.doubt) : comptées sur la ligne discrète
      if (dropAd(icao)) host.drop();
      host.refresh();
    }
    key = null;
    render();
  }
  /** Changement signalé par aerodb ('change') : des procédures ont été écrites ({ procedures: icao }, lecture à la demande) ou les
   *  données publiées ont changé ({ changed }, { refreshed }) : les réponses gardées sont jetées et la carte relue, sans attendre un
   *  autre geste ; pour des procédures d'un terrain du vol, celles lues du vol le sont aussi (leur géométrie a pu changer). Les
   *  autres signaux (fiches d'aéronef, zone ouverte) ne concernent pas la carte. */
  function onChange(e) {
    if (!e || host.gone() || !host.body()) return;
    // le sol d'un terrain lu ou en échec (on('change', { ground, groundFailed })) ; après ses procédures, aerodb lit son sol en
    // arrière-plan : l'état est redemandé une seconde plus tard (la lecture a commencé)
    const gk = String(e.ground || '').toUpperCase();
    if (gk && grounds.has(gk)) askGround(gk);
    const pk = String(e.procedures || '').toUpperCase();
    if (pk && grounds.has(pk)) groundTimers.set(pk, setTimeout(() => askGround(pk), 1000));
    if (!(e.procedures || e.changed || e.refreshed)) return;
    if (dropAd(e.procedures || null)) {
      host.drop();
      host.refresh(); // un terrain du vol : ses procédures lues aussi, le devis suit
    } else if (host.plan()) render();
  }

  // ------------------------------------------------------------ la proposition de la Carte (mode choix, § 10.23)
  /** Ce que la Carte a choisi (#fuel?focus=arr&rwy=13R&star=ID&app=ID : plusieurs clés d'un aller, consommées par module.js ; une
   *  clé absente laisse sa famille telle quelle, § 10.30) : { side, fields }, appliqué dès que le vol est lu. */
  let proposal = null;
  /** Reçoit la proposition d'un côté ; « none » vaut « Aucune » (null). explicit : le choix fait par le pilote sur la Carte (SOG-0654),
   *  sinon une proposition par défaut (l'itinéraire du moteur). */
  function propose(side, fields, explicit = false) {
    if (side !== 'dep' && side !== 'arr') return;
    proposal = {
      side,
      fields,
      explicit: explicit === true
    };
    applyProposal();
  }
  /** Le choix explicite de la Carte (#fuel?focus=dep|arr&sid=…, SOG-0654) : une fiche lue de Little Navmap y est admise. */
  function mapChoice(side, fields) {
    propose(side, fields, true);
  }
  /** Applique la proposition comme des choix faits ici (le même chemin que les listes : choose), dans l'ordre du côté (piste,
   *  procédure, transition, approche, transition d'approche), puis un seul dessin, une seule écriture différée et une seule ligne qui
   *  dit ce qui a changé (§ 10.30) ; rien tant que le vol n'est pas lu. */
  function applyProposal() {
    if (!proposal || host.pending?.() || !host.flight() || !ads.get(String((proposal.side === 'dep' ? host.route()?.dep : host.route()
          ?.arr) || '')
        .toUpperCase())?.recs
      ?.size) return; // le vol lu, l'écran complet (une écriture pendant le chargement du registre se perdrait) et les fiches du terrain
    // dessinées : render la rappelle
    const {
      side,
      fields,
      explicit
    } = proposal,
    before = snapshot();
    proposal = null;
    // l'adresse est modifiable par tout lien et ne porte pas l'OACI : n'est admis que « none », une piste proposée pour ce terrain, ou
    // l'identifiant d'une fiche du terrain DU VOL de ce côté, de la bonne sorte et non douteuse ; le reste est ignoré, rien n'est écrit,
    // et jamais la chaîne reçue telle quelle (la valeur écrite est celle de la fiche ou de la piste trouvée)
    const ad = ads.get(String((side === 'dep' ? host.route()?.dep : host.route()?.arr) || '').toUpperCase()),
      KIND = {
        sid: 'SID',
        star: 'STAR',
        app: 'APP',
        trans: side === 'dep' ? 'SID' : 'STAR',
        appTrans: 'APP'
      },
      admit = (k, raw) => {
        const v = String(raw ?? '').trim();
        if (!v) return null;
        if (v === 'none') return k === 'rwy' ? null : '__none';
        if (k === 'rwy') return /^\d{2}[LRC]?$/.test(v) ? (ad.rwys || []).find(r => PR.rwNum(r) === v) ?? null : null;
        const rec = ad.recs.get(v);
        // jamais une fiche douteuse ; une fiche lue de Little Navmap seulement choisie par le pilote sur la Carte (SOG-0654), jamais
        // comme proposition par défaut (SOG-0210)
        const lnm = rec?.status === 'lnm' || rec?.lnm === true;
        return rec && rec.kind === KIND[k] && !PR.isDoubt(rec) && (!lnm || explicit) && (k !== 'trans' && k !== 'appTrans' || rec
          .transition) ? rec.id : null;
      };
    let any = false;
    for (const k of PROC_FIELDS[side]) {
      const v = admit(k, fields[k]);
      if (v) {
        choose(`p-${side}-${k}`, v, true);
        any = true;
      }
    }
    if (!any) return; // rien d'admis : rien d'écrit, rien à dire
    render();
    settleSoon();
    const after = CF.proceduresOf(host.flight());
    for (const line of changeLines(before, after, [side])) ctx.notify(line, 'ok');
  }

  // ------------------------------------------------------------ le texte de route (§ 10.31)
  /** Ce que le texte de route sait des procédures : { recs (fiches par identifiant), sid / star : Map nom → [fiches principales] } ;
   *  null tant que les fiches du départ et de l'arrivée ne sont pas lues (le texte n'est alors ni réécrit ni relu). */
  function textModel() {
    const r = host.route(),
      d = ads.get(String(r.dep || '').toUpperCase())?.recs,
      a = ads.get(String(r.arr || '').toUpperCase())?.recs;
    if (!d || !a) return null;
    const by = (recs, kind) => {
      const m = new Map();
      for (const x of recs.values())
        if (x.kind === kind && !x.transition && PR.nameOf(x)) {
          const n = RT.compactName(PR.nameOf(x)); // l'indicatif OACI, sans espace (« AMOLO 7A » → « AMOLO7A »)
          m.set(n, [...(m.get(n) || []), x]);
        }
      return m;
    };
    return {
      recs: new Map([...d, ...a]),
      sid: by(d, 'SID'),
      star: by(a, 'STAR'),
      // SOG-0089 : les pistes proposées de chaque terrain (leurs identifiants, ceux des listes), pour « LFPO/07 » lu du texte
      depRwys: ads.get(String(r.dep || '').toUpperCase())?.rwys || [],
      arrRwys: ads.get(String(r.arr || '').toUpperCase())?.rwys || []
    };
  }

  // ------------------------------------------------------------ l'OFP
  /** La vue des procédures d'avant l'OFP, avec les terrains : { dep, arr, depIcao, arrIcao } (un côté d'un autre terrain n'est pas comparé). */
  function snapshot() {
    const f = host.flight();
    return {
      ...CF.proceduresOf(f),
      depIcao: f.route?.dep,
      arrIcao: f.route?.arr
    };
  }
  /** Ce que « Charger mon OFP » a mis, une ligne par côté rempli : « Arrivée : STAR ABC1A → ABC2B ». before : snapshot() d'avant
   *  l'OFP ; next : la vue écrite ; filled : les côtés remplis. */
  function changeLines(before, next, filled) {
    const r = host.flight().route || {},
      lines = [];
    for (const side of filled) {
      const same = side === 'dep' ? before.depIcao === r.dep : before.arrIcao === r.arr,
        a = same ? before[side] || {} : {},
        b = next[side] || {},
        // « SID → AMOLO 7A » quand rien n'était choisi, « SID AMOLO 7A → LACOU 7B » sinon (parcours de BUGS SOG, 30 octobre)
        parts = PROC_FIELDS[side].filter(k => a[k] !== b[k]).map(k => [tt(TX.procKinds[k]), a[k] === undefined ? '' : valueText(a[k], k, a),
          '→', valueText(b[k], k, b)
        ].filter(Boolean).join(' '));
      if (parts.length) lines.push(tt(TX.procChange, {
        side: tt(TX[side]),
        parts: parts.join(' · ')
      }));
    }
    return lines;
  }
  /** Les SID et STAR de l'OFP (les enregistrements qu'aerodb en a gardés) proposent le choix des SEULS côtés que le pilote n'a pas
   *  encore choisis (absent = pas choisi ; « aucune » est un choix) : identifiants, la piste seulement quand l'enregistrement n'en a
   *  qu'une. Un côté déjà choisi, ou sans procédure dans l'OFP, reste comme il est. Une ligne de notification par côté rempli, rien
   *  d'autre. */
  function applyOfp(pr, before) {
    const mk = (rec, k) => rec && typeof rec.id === 'string' ? {
        ...(Array.isArray(rec.runways) && rec.runways.length === 1 ? {
          rwy: String(rec.runways[0])
        } : {}),
        [k]: rec.id
      } : null,
      cur = CF.proceduresOf(host.flight()),
      offered = {
        dep: mk(pr?.sid, 'sid'),
        arr: mk(pr?.star, 'star')
      },
      next = {
        dep: cur.dep,
        arr: cur.arr
      },
      filled = ['dep', 'arr'].filter(side => offered[side] && cur[side] !== null && !sideChosen(cur[side]));
    if (!filled.length) return; // l'OFP n'apporte rien de nouveau : le choix du pilote reste tel quel
    for (const side of filled) next[side] = offered[side];
    host.route().procedures = {
      dep: keep(next.dep),
      arr: keep(next.arr),
      by: 'fuel',
      at: new Date().toISOString()
    };
    for (const line of changeLines(before, next, filled)) ctx.notify(line, 'ok');
  }

  /** Démontage : une série de choix en attente est écrite tout de suite (le vol courant ne perd rien) ; la lecture en cours continue. */
  function stop() {
    if (timer) {
      clearTimeout(timer);
      timer = null;
      host.save();
    }
    for (const t of groundTimers.values()) clearTimeout(t);
    groundTimers.clear();
    if (live === api) live = null;
  }

  /** SOG-0432 : un âge dit court, « 12 s » sous une minute et demie, sinon « 3 min ». */
  const ageText = ms => {
    const s = Math.max(0, Math.round(ms / 1000));
    return s < 90 ? ctx.t(TX.procAgeS, {
      n: s
    }) : ctx.t(TX.procAgeMin, {
      n: Math.round(s / 60)
    });
  };
  /** « Lire depuis Little Navmap » (SOG-0210) : la coche « usage personnel » d'abord (cache/data/personal.json, celle du module Données) ;
   *  sans elle, une ligne dit où la cocher et rien n'est lancé ; avec elle, AeroDb.fetchLnm(icao, { personal: true }) : les fiches
   *  restent en mémoire de la page (jamais écrites ; Carburant n'en garde que la référence, N2) et la carte se redessine. */
  async function readLnm(icao) {
    const k = String(icao || '').toUpperCase(),
      say = (row, v, level) => ctx.notify(ctx.t(row, v), level);
    if (!isIcao(k) || typeof ctx.aerodb?.fetchLnm !== 'function') return;
    // SOG-0432 : une marque plus vieille que la borne n'est plus une lecture en cours (page gelée, réponse perdue) : rendue d'office
    if (lnmReading && !(Date.now() - lnmReading.at < LNM_PAGE_MAX_MS)) lnmReading = null;
    if (lnmReading) return say(TX.procLnmBusyPage, {
      icao: lnmReading.icao,
      t: ageText(Date.now() - lnmReading.at)
    }, 'warn');
    const doc = await Promise.resolve().then(() => ctx.data.get(PERSONAL_DOC)).catch(() => null);
    if (!keptPersonal(doc)) return say(TX.procLnmPersonal, {}, 'warn');
    const mine = lnmReading = {
      icao: k,
      at: Date.now()
    };
    if (!host.gone()) render();
    let res;
    try {
      res = await ctx.aerodb.fetchLnm(k, {
        personal: true
      });
    } catch {
      res = {
        ok: false,
        reason: 'failed'
      };
    }
    if (lnmReading === mine) lnmReading = null; // rendue à la fin, à l'échec ; une marque rendue d'office entre-temps n'est pas touchée
    if (res?.ok) say(TX.procLnmDone, {
      icao: k,
      n: Math.max(0, Math.min(9999, +res.count || 0))
    }, 'ok');
    else say(TX.procLnmWhy[res?.reason] || TX.procLnmWhy.other, {
      icao: k,
      r: /^[a-z-]{1,30}$/.test(String(res?.reason || '')) ? res.reason : '?'
    }, 'warn');
    if (!host.gone()) {
      key = null;
      render();
    }
  }
  /** SOG-0374 : « Lire les départs dans le paquet du Royaume-Uni » — aerodb.fetchProcedures(icao, { source: 'ukpkg' }) (le lanceur lit le
   *  paquet eAIP de NATS décompressé dans ses Téléchargements) ; la réponse est gardée pour la ligne du terrain : le nombre de SID lues en
   *  partie, l'usage personnel à cocher, l'absence du paquet, ou la phrase du lanceur (texte borné, échappé au dessin). Un geste à la fois. */
  async function readUk(icao, adopted = null) {
    const k = String(icao || '').toUpperCase();
    if (!/^EG[A-Z]{2}$/.test(k) || ukReading || typeof ctx.aerodb?.fetchProcedures !== 'function') return;
    if (adopted) ctx.notify(ctx.t(TX.procResumed, {
      icao: k
    }), 'info'); // SOG-0438 : la lecture du paquet retrouvée
    ukReading = k;
    ukDone.delete(k);
    if (!host.gone()) {
      key = null;
      render();
    }
    let res;
    try {
      res = adopted ? await adopted.a.result : await ctx.aerodb.fetchProcedures(k, {
        source: 'ukpkg'
      });
    } catch (e) {
      res = {
        ok: false,
        reason: 'failed',
        message: e?.message || ''
      };
    }
    ukReading = null;
    const list = Array.isArray(res?.procedures) ? res.procedures : [],
      // « rien de lu » : la phrase de Carburant (procNoneRead, ses comptes), jamais la phrase anglaise du lanceur (le relais, 18/11, EGGW)
      none = !res?.ok ? PRD.noneReadParams(res, await PRD.readWhy(ctx)) : null;
    ukDone.set(k, res?.ok ? {
      k: 'ok',
      n: Math.min(999, list.filter(p => p?.kind === 'SID' && isPartial(p)).length)
    } : ['not-personal', 'no-package', 'released'].includes(res?.reason) ? {
      k: res.reason
    } : none ? {
      k: 'none',
      p: none
    } : PRD.noneReadOld(res) ? {
      k: 'none'
    } : {
      k: 'fail' // alpha 7 : la phrase de faultWords, le message du lanceur n'est plus gardé
    });
    if (res?.ok) {
      // SOG-0374 lot C : la page en ligne du terrain (chartsUrl, null avant la lecture : le cycle vient du fichier) et la carte de chaque
      // choix sont redemandées à aerodb
      charts.delete(k);
      for (const c of [...chartOfProc.keys()])
        if (c.startsWith(`${k}|`)) chartOfProc.delete(c);
    }
    if (res?.ok) live?.afterRead(k, res); // les SID lues entrent dans la liste
    else if (live && live !== api) live.render(); // un autre montage vivant : sa ligne aussi
    if (!host.gone()) {
      key = null;
      render();
    }
  }
  /** Le choix d'un côté tel que la carte le montre, pour le brief du vol (brief_ctl.js) : { icao, rwy, main (le nom de la SID ou de la STAR),
   *  app (le nom de l'approche), wind, charts } ; un champ non choisi ou non lu est absent (rien d'inventé). wind : le vent du METAR connu
   *  sur la piste choisie, calculé par runwayWind (la règle de la carte : { rwy, text, level, why, better }) ; better : la piste probable
   *  quand elle n'est pas la choisie et a le vent de face. charts : les liens que la carte affiche déjà, [{ kind, url, name }] (adresses
   *  données par aerodb, jamais composées ici). Lecture seule : aucune demande n'est lancée (les liens manquants ne sont pas attendus). */
  function viewOf(side) {
    const icao = icaoOfSide(side);
    if (!icao) return null;
    const o = CF.proceduresOf(host.flight())[side] || {},
      name = (v, k) => typeof v === 'string' && v ? nameOfId(v, k) : '',
      m = {
        wind: host.wind?.(icao) || null,
        rwys: ads.get(icao)?.rwys || []
      },
      lim = +host.crossLimit?.() || 0,
      chosen = o.rwy && m.wind ? m.rwys.find(r => PR.rwNum(r.id) === PR.rwNum(o.rwy)) : null,
      w = chosen ? runwayWind(m, chosen, lim) : null,
      best = w ? probableRwy(m) : null,
      https = u => typeof u === 'string' && /^https:\/\/[^\s"'<>]+$/.test(u) ? u : '',
      links = [],
      ac = side === 'arr' ? appChartOf(o) : null;
    if (ac && o.app === undefined) {
      const u = https(chartOfChoice({
        chartOnly: adOf(icao).chartOnly || []
      }, ac)?.url);
      if (u) links.push({
        kind: 'APP',
        url: u,
        name: ac.name
      });
    }
    for (const it of chosenOf(icao, side)) {
      const u = https(chartOfProc.get(`${icao}|${it.proc.kind}|${it.proc.id}`)); // la réponse déjà gardée : chartOf en demanderait une
      if (u && !links.some(x => x.url === u)) links.push({
        kind: it.proc.kind,
        url: u,
        name: String(it.proc.name || it.label || '').slice(0, 40)
      });
    }
    const all = https(charts.get(icao));
    if (all) links.push({
      kind: 'ALL',
      url: all
    });
    return {
      icao,
      rwy: typeof o.rwy === 'string' ? o.rwy : '',
      main: name(side === 'dep' ? o.sid : o.star, side === 'dep' ? 'sid' : 'star'),
      app: side === 'arr' ? name(o.app, 'app') || ac?.name || '' : '',
      wind: w ? {
        rwy: String(chosen.id),
        text: w.text,
        level: w.level,
        why: w.why,
        src: m.wind.src,
        at: m.wind.at,
        better: best && best.r.id !== chosen.id ? {
          rwy: PR.rwNum(best.r.id),
          text: best.w.text
        } : null
      } : null,
      charts: links
    };
  }
  const api = {
    approachAid,
    viewOf,
    readUk,
    readLnm,
    sync,
    render,
    windSync,
    settling,
    propose,
    mapChoice,
    reset,
    choose,
    read,
    readButtonFor,
    onChange,
    focus,
    fold,
    change,
    applyFocus,
    textModel,
    snapshot,
    applyOfp,
    afterRead,
    groundRetry,
    stop
  };
  live = api;
  return api;
}
