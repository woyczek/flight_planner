// V3 cadre — le champ d'aéronef commun (alpha 7, l'ergonome, 21 déc. 2026 : « un champ commun d'aéronef sur suggest_list, sur la
// recherche du registre, qui rende l'appareil entier ») : un champ où l'on tape un nom, un type, une immatriculation ou un indicatif,
// et une liste de sept propositions au plus, posée par-dessus la page par suggest_list.js. Chaque ligne dit en gras ce que le champ
// recevra (l'immatriculation, le type, le code), puis son type, son indicatif et son origine avec les mots déjà à l'écran (« dernier
// choisi », « ma fiche », « flotte », « aéronef connu (journal) », « type publié »). Au-delà de sept, une dernière ligne qui ne se
// choisit pas dit « {n} autres ». Aucun « code libre » (l'utilisateur, 21 déc. 2026 : « code oaci 4 lettres, si inexistant, on l'écarte ;
// si inexistant, mais que geste volontaire (création de fiche, ou de flotte), on garde ») : rien ne correspond, la liste dit les mots
// existants « Aucun aéronef ne correspond. » et, pour un texte en forme de code de type, le geste « Créer la fiche ZZZC » (Maintenance ›
// Fiches, éteint avec sa raison à Découverte) quand l'écran le mène (host.createHref) ; rien n'entre dans le vol. Ni réseau ni stockage à lui : le registre vient du contexte que l'écran lui passe
// (ctx.aerodb.aircraft), jamais d'une globale.
//
// Interface étroite (createAircraftField(host) → api) :
//   host = {
//     ctx,          contexte du montage (t, lang, aerodb)
//     body(),       le corps de l'écran (null une fois démonté) ; il porte le champ [data-k="<key>"] dans un <label>, et UN élément
//                   [data-acsug] (la liste) dans le conteneur positionné du champ
//     gone(),       le montage a-t-il été démonté ou remplacé
//     key,          la clé du champ ('ac')
//     value(),      le texte du champ pour l'appareil retenu (immatriculation, sinon type, sinon nom ; '' sans appareil)
//     pick(hit),    l'appareil choisi : une ligne du registre (search), ou la ligne { last: true } du dernier choisi
//     clear(),      le champ laissé vide : l'appareil est retiré
//     last(),       facultatif : le dernier appareil choisi { name, type, registration, callsign } ou null
//     fleet(),      facultatif : la flotte de la compagnie courante [{ registration, type, callsign }] — en tête, tant que le registre
//                   ne classe pas lui-même la flotte d'abord (lot d'AeroDB)
//     idPrefix      facultatif : le préfixe des identifiants des propositions ('ac-sug')
//     createHref(code) facultatif : l'adresse de la création de la fiche d'un type (« Créer la fiche ZZZC ») ; sans elle, pas de geste
//     typed(text)   facultatif : le texte laissé sans proposition exacte ; vrai s'il est gardé tel quel (« Nouvelle fiche » : un code
//                   absent de la liste, ou un texte que l'écran refuse lui-même avec sa ligne) — sinon le champ reprend l'appareil retenu
//     quietNone     facultatif : rien ne correspond, la liste ne s'ouvre pas (la ligne sous le champ de l'écran le dit déjà)
//     personal()    facultatif : la flotte « Personnel » du pilote [{ registration, type, callsign }] quand la compagnie courante en est
//                   une autre — après la flotte, origine « personnel » (un aéronef gardé depuis le registre se retrouve)
//     registry(reg) facultatif : le registre français (l'utilisateur, 31 déc. 2026 : « toujours pas de recherche des aéronefs français
//                   depuis l'imat ? ») — Promise<{ hits?, says?, create?, absent? } | null>, branché par l'écran sur
//                   modules/aircraft/registry_ask.js (le champ n'a ni réseau ni stockage à lui). Appelé seulement à la SORTIE du champ
//                   (Entrée, focus perdu ; jamais à la frappe : la règle de l'utilisateur du 24 déc. 2026), pour un texte de la forme
//                   française complète (« F-BHHH ») qu'aucune proposition ne porte. `hits` : une proposition par type candidat
//                   (origine « registre français ») ; `says` et `create` { text, where, href } : la ligne du registre et « Créer F-BHHH —
//                   Compagnie › Flotte » (éteint sous le niveau Courant) ; `absent` { text, link, href } : le registre non déposé, dit
//                   à chaque sortie du champ (la réponse à ce geste). Un échec vaut « rien » : la ligne « Aucun aéronef ne correspond. » reste. Entrée : la réponse
//                   dans la liste ; le champ quitté (Tab, toucher ailleurs) : dans l'élément [data-acreg] de l'écran, sous le champ, avec
//                   ses gestes (`hits[].line` : `says`, `take`), le texte gardé ; en attendant, registry.waitText() là où la réponse
//                   viendra ; une frappe rend la réponse attendue périmée (jamais dessinée) ; le champ quitté et rien à dire (échec,
//                   réponse vide, « absent » déjà dit) : le champ reprend l'appareil retenu. Une adresse du crochet (`create.href`,
//                   `absent.href`) n'est posée ou suivie que si elle reste sur ce site (http(s), même origine). `retry: true` avec `says`
//                   (le registre n'a pas pu être lu, un lanceur est là) : « Réessayer » à la suite de la phrase — sous le champ, ou en ligne
//                   de la liste quand le pilote y est encore — et un toucher repose la question avec le texte gardé ; tout autre `retry` : la phrase seule.
//     registryRows(start) facultatif : le registre français EN COMPLÉTION (l'utilisateur, 31 déc. 2026 : « il faut le faire en complétion, pas en
//                   appuyant sur entrée ») — Promise<la même réponse que registry(reg) | null>, pour un DÉBUT d'immatriculation (« F-BH » : F, deux
//                   à quatre lettres ; jamais un autre texte tapé), lu sur le poste (aucun appel amont, aucun délai de repos). Appelé à la frappe
//                   seulement : une question à la fois, la dernière gagne (une question en attente que la frappe suivante rend inutile n'est pas
//                   posée), les réponses gardées par préfixe le temps du montage (sauf « pas pu être lu » et « non déposé », que le poste peut
//                   changer). `hits` : leurs lignes sont posées SOUS celles de la suite, hors du plafond « {n} autres », sans doublon d'une
//                   immatriculation que la suite propose, sans déplacer la ligne surlignée ; rien dans `hits` et `says` / `absent` : UNE ligne de
//                   pied de la liste (la phrase, son lien, « Réessayer » si `retry: true`), posée avec la première forme française qui ne donne
//                   rien, qui reste tant que la liste est ouverte sur cette forme sans clignoter, et que la première ligne du registre remplace.
//                   La sortie du champ sur un texte déjà proposé (réponse gardée avec sa phrase `line` et ses `hits`) ne pose plus la question.
//   }
//   api = { onInput, onFocusIn, onKey, onFocusOut, onPointerDown, onClick, rows, texts, isPicking, stop }
//   rows(text, n, { registry }) : les propositions d'un texte (avec `registry: true`, les lignes du registre en complétion à la suite : le champ
//   n'en passe jamais à la vue Fiches), dans l'ordre, chacune { key, text, label, origin, hit } — la vue Fiches de Carburant
//   les montre en liste, sans champ
//
// Règle du champ (celle du champ de terrain, l'ergonome) : vidé pendant la frappe, c'est une recherche ; laissé vide, l'appareil est
// retiré ; laissé avec un texte non choisi, il est pris si UNE proposition porte exactement ce texte (immatriculation, type ou code
// complet), sinon le champ reprend l'appareil retenu. Champ vide au focus : les entrées du pilote
// seulement (le dernier choisi, la flotte, ses fiches) — rien sur un poste nu.
import {
  createSuggestList
} from './suggest_list.js'; // la liste de propositions, commune à tous les champs qui proposent

/** Les mots d'origine d'une proposition (ceux de Carburant ; « flotte » court : l'ergonome, 21 déc. 2026, la ligne tient à 390). */
export const ORIGINS = Object.freeze({
  last: ['dernier choisi', 'last chosen', 'zuletzt gewählt', 'último elegido'],
  sheet: ['ma fiche', 'my sheet', 'mein Datenblatt', 'mi ficha'],
  fleet: ['flotte', 'fleet', 'Flotte', 'flota'],
  reference: ['aéronef connu (journal)', 'known aircraft (log)', 'bekanntes Luftfahrzeug (Flugbuch)', 'aeronave conocida (diario)'],
  type: ['type publié', 'published type', 'veröffentlichter Typ', 'tipo publicado'],
  // une fiche d'exemple livrée avec la suite (frame/aerodb/demo_sheets.json, lecture seule) : jamais « ma fiche »
  example: ['exemple', 'example', 'Beispiel', 'ejemplo'],
  // une immatriculation lue au registre français (les mots de la Flotte, modules/aircraft/registry_ask.js : regLine)
  registry: ['registre français', 'French register', 'französisches Register', 'registro francés'],
  // la flotte « Personnel » du pilote (le nom de la compagnie personnelle, frame/lib/airline.js : KIND_NAMES.perso)
  personal: ['personnel', 'personal', 'persönlich', 'personal']
});
/** La forme française complète d'une immatriculation (« F-BHHH », « fbhhh ») : la seule que l'on demande au registre (Sécurisation,
 *  31 déc. 2026). */
const FRENCH_REG = /^F-?([A-Z]{4})$/;
/** Le début d'une immatriculation française (« F » et deux à quatre lettres, le tiret facultatif) : la seule forme que le registre reçoit en
 *  complétion (jamais un autre texte tapé), rendue sous sa forme « F-BH ». */
const FRENCH_START = /^F-?([A-Z]{2,4})$/;
const startOf = text => (m => m ? `F-${m[1]}` : '')(FRENCH_START.exec(upper(text)));
/** Un texte en forme de code de type OACI (Doc 8643 : deux à quatre signes, une lettre d'abord) : « ZZZC », « C30J », jamais « F-ZZZZ ». */
export const TYPE_CODE = /^[A-Z][A-Z0-9]{1,3}$/;
const TX = {
  listLabel: ['Aéronefs proposés', 'Suggested aircraft', 'Vorgeschlagene Luftfahrzeuge', 'Aeronaves propuestas'],
  more: ['{n} autres', '{n} more', '{n} weitere', '{n} más'],
  // les mots existants de Maintenance (modules/aircraft, SOG-0269) et de la liste des fiches (« Créer la fiche »)
  noHit: ['Aucun aéronef ne correspond.', 'No aircraft matches.', 'Kein Luftfahrzeug passt.', 'Ninguna aeronave coincide.'],
  // le même mot, sous le champ, avec le texte que la sortie du champ a jeté (une sortie qui jette ce que le pilote a tapé le dit : l'ergonome, 31 déc. 2026)
  noHitFor: ['Aucun aéronef ne correspond à « {q} ».', 'No aircraft matches “{q}”.', 'Kein Luftfahrzeug passt zu „{q}“.',
    'Ninguna aeronave coincide con «{q}».'
  ],
  createSheet: ['Créer la fiche {code}', 'Create the sheet {code}', 'Datenblatt {code} anlegen', 'Crear la ficha {code}'],
  where: ['Maintenance › Fiches', 'Maintenance › Sheets', 'Wartung › Datenblätter', 'Mantenimiento › Fichas'],
  // la raison d'un geste éteint sous son niveau : les mots du cadre (frame/app.js, appNeeds et levelNames)
  needs: ['Au niveau {l} (Réglages)', 'At the {l} level (Settings)', 'Auf der Stufe {l} (Einstellungen)', 'En el nivel {l} (Ajustes)'],
  levelCourant: ['Courant', 'Everyday', 'Alltag', 'Habitual'],
  // « Réessayer » aux fins muettes du registre : le crochet dit `retry: true` quand reposer la question peut changer quelque chose (un lanceur est là)
  retry: ['Réessayer', 'Retry', 'Wiederholen', 'Reintentar']
};
/** Les noms des niveaux 2 et 3, ceux du bloc « Niveau » du cadre (frame/lib/level_block.js) quand il est chargé, sinon les mêmes mots. */
const LEVEL_NAMES = {
  2: TX.levelCourant,
  3: ['Complet', 'Full', 'Vollständig', 'Completo']
};
/** La raison d'un geste éteint sous son niveau (l'ergonome, 21 déc. 2026 : UN motif pour tous les gestes fermés par le niveau — « Créer la
 *  fiche » à Découverte, le lien du RAD sous Complet…) : « Au niveau {nom} (Réglages) » ; `tr` rend une rangée de quatre textes dans la
 *  langue de l'écran. */
export function levelReason(n, tr) {
  const name = window.FrameLevelBlock?.LEVELS?.[n - 1]?.[0] || LEVEL_NAMES[n] || LEVEL_NAMES[3];
  return tr(TX.needs).replace('{l}', tr(name));
}
/** Le niveau où l'on crée une fiche (Maintenance › Fiches, modules/aircraft/meta.js : level 2). */
const CREATE_LEVEL = 2;
/** La ligne du geste « Créer la fiche {code} — Maintenance › Fiches » (Carburant sous le champ de l'aéronef, Compagnie › Flotte : mêmes mots, même niveau, UN endroit) : { code, text, where, on, why }
 *  — `text` « Créer la fiche C30J », `where` « Maintenance › Fiches », `on` vrai à partir du niveau Courant, `why` la raison du niveau quand la ligne est éteinte (sinon '') ; null quand le texte n'a pas la
 *  forme d'un code de type. `tr` rend une rangée de quatre textes dans la langue de l'écran ; l'adresse de la création est celle de l'écran (host.createHref). */
export function createSheetLine(code, {
  level,
  tr
}) {
  const c = upper(code).replace(/\s+/g, '');
  if (!TYPE_CODE.test(c)) return null;
  const on = (Number(level) || 1) >= CREATE_LEVEL;
  return {
    code: c,
    text: tr(TX.createSheet).replace('{code}', c),
    where: tr(TX.where),
    on,
    why: on ? '' : levelReason(CREATE_LEVEL, tr)
  };
}
/** Nombre de propositions au plus (la règle du champ de terrain : sept). */
const MAX_SUGGESTIONS = 7;
/** Une immatriculation, un type ou un indicatif lisible (lettres, chiffres, espace, tiret ; douze signes au plus). */
const SAFE = /^[A-Z0-9][A-Z0-9 -]{0,11}$/;
/** Un texte en majuscules, sans espaces autour. */
const upper = v => String(v ?? '').trim().toUpperCase();
/** Un texte borné et sans caractère de commande (le registre lit des fichiers de data/ : entrée non fiable). */
const clean = (v, n = 60) => String(v ?? '').replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, n);
/** Le nom d'un type sans son code entre parenthèses (« Cessna 172 Skyhawk (C172) » → « Cessna 172 Skyhawk »). */
const typeName = (label, code) => clean(label).replace(new RegExp(`\\s*\\(${code}\\)$`), '');

/** Crée le champ d'aéronef d'un montage (voir l'en-tête). */
export function createAircraftField(host) {
  const {
    ctx,
    body,
    gone,
    key
  } = host,
  owns = el => !!el && el.matches?.(`input[data-k="${key}"]`) && !!body()?.contains(el),
    tr = row => ctx.t(row),
    shown = new Map(), // les propositions de la liste ouverte, par clé
    list = createSuggestList({
      body,
      box: '[data-acsug]',
      attr: 'ac',
      idPrefix: host.idPrefix || 'ac-sug',
      fields: () => [...(body()?.querySelectorAll(`input[data-k="${key}"]`) || [])],
      owns,
      write: (input, k) => {
        const r = shown.get(k);
        if (!r) return false;
        if (r.create) { // « Créer la fiche ZZZC » : l'écran de création, rien n'entre dans le vol
          location.assign(host.createHref(r.create));
          return false;
        }
        if (r.go) { // « Créer F-BHHH — Compagnie › Flotte » : la Flotte sur cette immatriculation, rien n'entre dans le vol
          if (sameSite(r.go)) location.assign(sameSite(r.go));
          return false;
        }
        if (r.retry) { // « Réessayer » : la question repart avec le texte gardé, une fois la liste fermée (rien n'entre dans le vol)
          queueMicrotask(() => !stopped && !gone() && askRegistry(input, upper(input.value)));
          return false;
        }
        input.value = r.text;
        host.pick(r.hit);
        return true;
      }
    });
  let stopped = false,
    regSeq = 0, // la dernière question au registre : une frappe ou une autre sortie rend périmée la réponse d'avant
    comp = new Map(), // les réponses du registre en complétion, par début d'immatriculation (« F-BH »), le temps du montage
    chain = Promise.resolve(), // les questions de la complétion, une à la fois
    wanted = '', // le dernier début demandé : une question en attente d'un autre début n'est jamais posée
    foot =
    null, // la ligne de pied de la liste ouverte { text, link?, retry? } : « non déposé » / « pas pu être lu », jusqu'à une ligne du registre
    lineHits = new Map(); // les gestes de la ligne sous le champ (« Prendre F-BHHH », un type) : clé → proposition

  /** Les mots d'origine d'une ligne du registre : toutes ses origines (une ligne fusionnée par immatriculation). */
  const originOf = h => h?.example ? ['example'] : [...new Set((h.sources?.length > 1 ? h.sources : [h.source]).map(x => /^fleet/.test(x) ?
    'fleet' : x))].filter(x => Object.hasOwn(ORIGINS, x));

  /** Une proposition dite pour l'œil : en gras ce que le champ recevra, puis le reste de ce qu'on sait, puis l'origine. */
  function rowOf(h, origin) {
    const type = upper(h.type),
      reg = upper(h.registration),
      cs = upper(h.callsign),
      text = h.kind === 'aircraft' ? reg || clean(h.name, 24) : h.kind === 'sheet' ? type || clean(h.name, 24) : type,
      // une ligne du registre dit son libellé (« ROBIN DR 400-140 B ») à la place de l'indicatif qu'elle n'a pas
      tail = h.kind === 'aircraft' ? [type, h.source === 'registry' ? clean(h.label) : cs] : h.kind === 'sheet' ? [clean(h.name)] : h
      .kind === 'type' ? [typeName(h.label, type)] : [],
      words = origin.map(o => tr(ORIGINS[o])).join(' + ');
    return {
      key: h.key,
      text,
      label: `— ${[...tail.filter(x => x && x !== text), words].filter(Boolean).join(' · ')}`,
      origin,
      hit: h
    };
  }

  /** Les propositions d'un texte (voir l'en-tête), toutes, dans l'ordre : le dernier choisi (texte vide), la flotte de la compagnie,
   *  puis le registre (fiches, flotte, référence, types ; jamais le code libre). Texte vide : les entrées du pilote seulement. */
  async function rows(text = '', n = 30, {
    registry = false
  } = {}) {
    const reg = await Promise.resolve().then(() => ctx.aerodb?.aircraft?.()).catch(() => null),
      found = reg && typeof reg.search === 'function' ? await Promise.resolve().then(() => reg.search(text, n)).catch(() => []) : [],
      q = upper(text),
      out = [],
      seen = new Set();
    const put = (h, origin) => {
      if (!h || seen.has(h.registration ? `reg:${upper(h.registration)}` : h.key)) return;
      seen.add(h.registration ? `reg:${upper(h.registration)}` : h.key);
      out.push(rowOf(h, origin));
    };
    const last = !q && host.last?.();
    if (last && (last.name || last.registration || last.type)) put({
      kind: last.registration ? 'aircraft' : 'type',
      key: 'last',
      last: true,
      type: last.type,
      registration: last.registration,
      callsign: last.callsign,
      name: last.name,
      label: last.name
    }, ['last']);
    // § 10.38 : la flotte de la compagnie courante d'abord (la ligne du registre s'il connaît l'immatriculation, sinon une ligne faite
    // de la flotte) — jusqu'à ce que le registre la classe lui-même
    // l'immatriculation se compare sans le tiret, comme on la tape au registre (« fxqra » trouve F-XQRA) et avec (« F-XQR »), pour la flotte
    // de la compagnie comme pour celle de « Personnel »
    const bare = v => upper(v).replace(/[^A-Z0-9]/g, ''),
      bq = bare(q),
      has = a => [a.registration, a.type, a.callsign].some(v => upper(v).includes(q) || (bq && bare(v).includes(bq)));
    for (const a of host.fleet?.() || []) {
      if (q && !has(a)) continue;
      const h = (Array.isArray(found) ? found : []).find(x => upper(x.registration) === upper(a.registration)) || {
        kind: 'aircraft',
        source: 'fleet',
        key: `co:${upper(a.registration)}`,
        type: a.type,
        registration: a.registration,
        callsign: a.callsign,
        name: a.type || a.registration
      };
      put(h, ['fleet']);
    }
    // la flotte « Personnel » du pilote, quand la compagnie courante en est une autre : comme la flotte, son mot à elle
    for (const a of host.personal?.() || []) {
      if (q && !has(a)) continue;
      put((Array.isArray(found) ? found : []).find(x => upper(x.registration) === upper(a.registration)) || {
        kind: 'aircraft',
        source: 'personal',
        key: `pe:${upper(a.registration)}`,
        type: a.type,
        registration: a.registration,
        callsign: a.callsign,
        name: a.type || a.registration
      }, ['personal']);
    }
    for (const h of Array.isArray(found) ? found : []) {
      if (h?.kind === 'free') continue; // un code que rien ne connaît n'est jamais proposé (la règle de l'utilisateur, en-tête)
      // texte vide : ses fiches et sa flotte, jamais la référence du journal ni un type publié
      if (!q && !(h.kind === 'sheet' || (h.sources || [h.source]).some(x => x === 'sheet' || /^fleet/.test(x)))) continue;
      put(h, originOf(h));
    }
    // le registre en complétion (jamais pour la vue Fiches : elle n'en passe pas l'option)
    const start = registry && typeof host.registryRows === 'function' ? startOf(q) : '';
    if (start)
      for (const h of (await completion(start))?.hits || []) put(h, ['registry']);
    return out.filter(r => r.text && SAFE.test(upper(r.text)));
  }

  /** La réponse du registre pour un début d'immatriculation, ou `undefined` (une question en attente que la frappe suivante a rendue inutile
   *  n'est pas posée). Une seule en vol, la dernière gagne ; gardée par début le temps du montage, sauf « pas pu être lu » et « non déposé »
   *  (le poste peut changer) et un échec du crochet (null). */
  function completion(start) {
    if (comp.has(start)) return Promise.resolve(comp.get(start));
    wanted = start;
    const p = chain.then(async () => {
      if (comp.has(start)) return comp.get(start);
      if (start !== wanted || stopped) return undefined;
      const r = await Promise.resolve().then(() => host.registryRows(start)).catch(() => null);
      if (r && typeof r === 'object' && !r.says && !r.absent && !r.retry) {
        if (comp.size >= 64) comp.delete(comp.keys().next().value); // la mémoire du montage reste bornée
        comp.set(start, r);
      }
      return r;
    });
    chain = p.catch(() => {});
    return p;
  }

  /** Dessine la liste du texte tapé : sept lignes au plus, puis « {n} autres » qui ne se choisit pas. */
  async function suggest(input, text) {
    const seq = list.ticket(),
      all = await rows(text);
    if (!list.live(seq) || stopped || gone()) return;
    shown.clear();
    const start = typeof host.registryRows === 'function' ? startOf(text) : '';
    // rien ne correspond : la liste le dit (et porte « Créer la fiche ») ; un écran dont la ligne sous le champ le dit déjà (host.quietNone,
    // « Nouvelle fiche ») ne l'ouvre pas (l'ergonome, 21 déc. 2026), sauf pour un début d'immatriculation : les lignes du registre l'ouvrent
    if (!all.length && upper(text)) {
      if (!host.quietNone) none(input, text);
      else if (start) list.show(input, []);
      else return list.close();
    } else showRows(input, all);
    if (!start) {
      foot = null;
      return;
    }
    footDraw(); // la ligne de pied d'avant, aussitôt (ni clignotement, ni nouvelle annonce à chaque frappe)
    const r = await completion(start);
    if (r === undefined || !list.live(seq) || stopped || gone() || upper(input.value) !== upper(text)) return;
    completionDraw(input, r);
  }

  /** Remonte la liste posée au-dessus de son champ de la hauteur que `fn` a retirée ou ajoutée. */
  function reflow(box, fn) {
    const h0 = box.offsetHeight;
    fn();
    if (box.dataset.side === 'above') box.style.top = `${parseFloat(box.style.top) - (box.offsetHeight - h0)}px`;
  }

  /** La ligne de pied (`foot`) en fin de la liste ouverte : la phrase, son lien, « Réessayer » ; une seule. */
  function footDraw() {
    const box = body()?.querySelector('[data-acsug]'),
      cur = box?.querySelector('[data-note="regfoot"]'),
      id = JSON.stringify(foot);
    if (!box || box.hidden || (foot && cur?.dataset.foot === id)) return; // la même ligne est déjà là : rien n'est réécrit
    if (cur) reflow(box, () => cur.remove());
    if (!foot) return;
    noteLine('regfoot', foot.text, foot.link, true);
    const note = box.querySelector('[data-note="regfoot"]');
    if (!note) return;
    note.dataset.foot = id;
    if (foot.retry) reflow(box, () => note.append(' ', lineButton(tr(TX.retry), {
      retry: true
    })));
  }

  /** La réponse du registre à un début d'immatriculation, dans la liste ouverte : ses lignes SOUS celles de la suite (sans doublon, hors du
   *  plafond) ; sans ligne, la phrase du registre en pied ; la première ligne du registre ôte la ligne de pied et « Aucun aéronef ne correspond ». */
  function completionDraw(input, r) {
    const box = body()?.querySelector('[data-acsug]');
    if (!box || !r || typeof r !== 'object') return;
    const have = new Set([...shown.values()].map(x => upper(x.hit?.registration)).filter(Boolean)),
      gave = Array.isArray(r.hits) && r.hits.length,
      add = (gave ? r.hits : []).map(h => rowOf(h, ['registry'])).filter(x => x.text && SAFE.test(upper(x.text)) && !have.has(upper(x.hit
          .registration)) &&
        !shown.has(x.key));
    if (gave) foot = null;
    else foot = r.says ? {
      text: String(r.says),
      retry: r.retry === true
    } : r.absent ? {
      text: String(r.absent.text || ''),
      link: {
        text: String(r.absent.link || ''),
        href: String(r.absent.href || '')
      }
    } : null;
    if (add.length) {
      for (const x of add) shown.set(x.key, x);
      list.append(input, add.map(x => ({
        value: x.key,
        text: x.text,
        label: x.label
      })));
      for (const s of [...box.querySelectorAll('button[role="option"] span')].slice(-add.length)) s.style.whiteSpace =
        'normal'; // se lit en entier à 390
      reflow(box, () => box.querySelector('[data-note="none"]')?.remove());
      // « Créer la fiche FBH » (un début d'immatriculation de la forme d'un code de type) passe APRÈS ce que le registre rend : ce qui existe avant
      // ce qu'on crée (l'ergonome, 31 déc. 2026) ; sans ligne du registre, elle reste à sa place
      const make = box.querySelector('button[data-ac^="create:"], button[data-locked="level"]');
      if (make) {
        box.append(make);
        list.resync();
      }
    }
    footDraw(); // ôtée si le registre a donné des lignes, changée si sa phrase a changé, sinon laissée telle quelle
  }

  /** Pose les propositions `all` sous le champ : sept au plus, puis « {n} autres » qui ne se choisit pas. */
  function showRows(input, all) {
    const top = all.slice(0, MAX_SUGGESTIONS);
    for (const r of top) shown.set(r.key, r);
    list.show(input, top.map(r => ({
      value: r.key,
      text: r.text,
      label: r.label
    })));
    const box = body()?.querySelector('[data-acsug]'),
      more = all.length - top.length;
    if (!box || box.hidden || more <= 0) return;
    // la ligne qui ne se choisit pas (option désactivée, sans data-ac : ni clic, ni clavier), comme la ligne d'état de suggest_list
    const note = document.createElement('div');
    note.setAttribute('role', 'option');
    note.setAttribute('aria-disabled', 'true');
    note.className = 'f-muted fu-sugnote';
    note.dataset.note = 'more';
    note.style.padding = '8px 12px';
    note.textContent = tr(TX.more).replace('{n}', String(more));
    box.append(note);
    if (box.dataset.side === 'above') box.style.top = `${parseFloat(box.style.top) - note.offsetHeight}px`; // posée au-dessus : elle remonte
  }

  /** Rien ne correspond au texte : « Aucun aéronef ne correspond. », puis, pour un texte en forme de code de type et un écran qui
   *  mène à la création, « Créer la fiche ZZZC — Maintenance › Fiches », éteint avec sa raison sous le niveau Courant. */
  function none(input, text) {
    const line = typeof host.createHref === 'function' ? createSheetLine(text, {
        level: ctx.level,
        tr
      }) : null,
      can = !!line,
      on = !!line?.on,
      code = line?.code,
      why = line?.why;
    if (on) shown.set(`create:${code}`, {
      create: code
    });
    // la ligne du geste, ou une ligne vide que la phrase remplace (la liste se pose alors comme pour une proposition)
    list.show(input, [can ? {
      value: `create:${code}`,
      text: line.text,
      label: `— ${on ? line.where : why}`
    } : {
      value: '',
      text: '',
      label: ''
    }]);
    const box = body()?.querySelector('[data-acsug]');
    if (!box || box.hidden) return;
    const first = box.querySelector('[role="option"]');
    if (!can) first?.remove();
    else if (!on && first) { // éteint : ni clic ni clavier, sa raison écrite à la suite (un téléphone n'a pas d'infobulle)
      first.disabled = true;
      first.removeAttribute('data-ac');
      first.setAttribute('aria-disabled', 'true');
      first.dataset.locked = 'level';
      const span = first.querySelector('span'); // la raison se lit en entier à 390 : la ligne passe à la ligne au lieu de se couper
      if (span) span.style.whiteSpace = 'normal';
    }
    const note = document.createElement('div');
    note.setAttribute('role', 'option');
    note.setAttribute('aria-disabled', 'true');
    note.className = 'f-muted fu-sugnote';
    note.dataset.note = 'none';
    note.style.padding = '8px 12px';
    note.textContent = tr(TX.noHit);
    const h0 = box.offsetHeight;
    box.prepend(note);
    if (box.dataset.side === 'above') box.style.top = `${parseFloat(box.style.top) - (box.offsetHeight - h0)}px`; // posée au-dessus : elle remonte
  }

  /** Une ligne qui ne se choisit pas, en tête de la liste ouverte (ou à sa fin : `end`) ; `link` { text, href }, facultatif, à sa suite. */
  function noteLine(name, text, link = null, end = false) {
    const box = body()?.querySelector('[data-acsug]');
    if (!box || box.hidden) return;
    const note = document.createElement('div');
    note.setAttribute('role', 'option');
    note.setAttribute('aria-disabled', 'true');
    note.className = 'f-muted fu-sugnote';
    note.dataset.note = name;
    note.style.padding = '8px 12px';
    note.style.whiteSpace = 'normal'; // la ligne se lit en entier à 390
    note.textContent = text;
    if (sameSite(link?.href)) {
      const a = document.createElement('a');
      a.href = sameSite(link.href);
      a.textContent = link.text;
      note.append(' ', a);
    }
    const h0 = box.offsetHeight;
    if (end) box.append(note);
    else box.prepend(note);
    if (box.dataset.side === 'above') box.style.top = `${parseFloat(box.style.top) - (box.offsetHeight - h0)}px`; // posée au-dessus : elle remonte
  }

  /** La forme française complète d'un texte (« F-BHHH »), '' sinon. */
  const frenchReg = text => (m => m ? `F-${m[1]}` : '')(FRENCH_REG.exec(upper(text)));

  /** La réponse du registre dite dans la liste du champ : une proposition par type candidat ; sinon « Aucun aéronef ne correspond. »,
   *  la ligne du registre et « Créer F-BHHH — Compagnie › Flotte » ; ou le registre non déposé (à chaque sortie). Faux : rien à dire
   *  (la liste n'est pas ouverte). */
  function showRegistry(input, r) {
    shown.clear();
    const hits = (Array.isArray(r?.hits) ? r.hits : []).map(h => rowOf(h, ['registry'])).filter(x => x.text && SAFE.test(upper(x.text)));
    if (hits.length) {
      showRows(input, hits);
      // la ligne du registre se lit en entier à 390 (« registre français » ne se coupe pas) : elle passe à la ligne
      for (const s of body()?.querySelectorAll('[data-acsug] [role="option"] span') || []) s.style.whiteSpace = 'normal';
      return true;
    }
    const absent = r?.absent || null; // « registre non déposé » : la réponse à CE geste, dite à chaque sortie
    if (!r?.says && !absent) return false;
    const c = r?.says && sameSite(r.create?.href) ? r.create : null,
      on = (Number(ctx.level) || 1) >= CREATE_LEVEL,
      retry = r?.says && r.retry === true, // le registre n'a pas pu être lu et un lanceur est là : « Réessayer » repose la question
      out = [];
    if (c && on) shown.set('regcreate', {
      go: c.href
    });
    if (c) out.push({
      value: 'regcreate',
      text: c.text,
      label: `— ${on ? c.where : levelReason(CREATE_LEVEL, tr)}`
    });
    if (retry) {
      shown.set('regretry', {
        retry: true
      });
      out.push({
        value: 'regretry',
        text: tr(TX.retry),
        label: ''
      });
    }
    list.show(input, out.length ? out : [{
      value: '',
      text: '',
      label: ''
    }]);
    const box = body()?.querySelector('[data-acsug]');
    if (!box || box.hidden) return false;
    const first = box.querySelector('[role="option"]');
    if (!out.length) first?.remove();
    else if (c && !on && first) { // éteint : ni clic ni clavier, sa raison écrite à la suite (comme « Créer la fiche »)
      first.disabled = true;
      first.removeAttribute('data-ac');
      first.setAttribute('aria-disabled', 'true');
      first.dataset.locked = 'level';
      const span = first.querySelector('span');
      if (span) span.style.whiteSpace = 'normal';
    }
    if (r?.says) noteLine('registry', String(r.says));
    noteLine('none', tr(TX.noHit));
    if (absent) {
      noteLine('absent', String(absent.text || ''), {
        text: String(absent.link || ''),
        href: String(absent.href || '')
      }, true);
    }
    return true;
  }

  /** La ligne sous le champ (host : un élément [data-acreg] dans le corps de l'écran), ou null si l'écran n'en a pas. */
  const regBox = () => body()?.querySelector('[data-acreg]') || null;
  /** Une adresse donnée par un crochet, si elle reste sur ce site (http ou https, même origine) ; '' sinon (`javascript:`, un autre
   *  domaine : jamais posée ni suivie). */
  function sameSite(h) {
    try {
      const u = new URL(String(h || ''), location.href);
      return h && /^https?:$/.test(u.protocol) && u.origin === location.origin ? String(h) :
        ''; // l'adresse telle quelle (relative), vérifiée
    } catch {
      return '';
    }
  }
  /** Vide la ligne sous le champ (une frappe, un choix, une autre sortie) ; aucune écriture quand elle est déjà vide et cachée. */
  function lineClear() {
    const box = regBox();
    lineHits.clear();
    if (box && (box.childElementCount || !box.hidden)) {
      box.replaceChildren();
      box.hidden = true;
    }
  }
  /** Un bouton de la ligne sous le champ : `key` un choix (lineHits), `go` une adresse ; `off` : éteint (sa raison est dans le texte). */
  function lineButton(text, {
    key = '',
    go = '',
    retry = false,
    off = false
  } = {}) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'f-linkbtn';
    b.textContent = text;
    if (off) b.disabled = true;
    else if (key) b.dataset.acregpick = key;
    else if (go) b.dataset.acreggo = go;
    else if (retry) b.dataset.acregretry = '1';
    return b;
  }
  /** La réponse du registre dite sous le champ, quand le pilote l'a quitté : (1) « F-BHHH : DR40 · … (registre français). » et « Prendre
   *  F-BHHH » ; (2a) « … Quel type ? » et un bouton par type ; (2b) la ligne du registre et « Créer F-BHHH — Compagnie › Flotte » ; (4) le
   *  registre non déposé (à chaque sortie) ; `r` 'wait' : « Recherche dans le registre français… » ; rien à dire : la ligne se vide. */
  function lineShow(r) {
    const box = regBox();
    if (!box) return false;
    lineClear();
    const p = document.createElement('p'),
      add = (...n) => box.append(...n);
    p.className = 'f-muted';
    if (r === 'wait') {
      p.textContent = String(host.registry.waitText?.() || '');
      if (!p.textContent) return false;
    } else if (r?.thrown) { // le texte que la sortie du champ jette (aucune proposition exacte, ni forme française)
      p.textContent = tr(TX.noHitFor).replace('{q}', () => clean(r.thrown, 24));
    } else if (r?.hits?.length && r.line?.says) {
      p.textContent = String(r.line.says);
      for (const h of r.hits) lineHits.set(h.key, h);
      add(p, ...(r.hits.length === 1 ? [lineButton(String(r.line.take || ''), {
        key: r.hits[0].key
      })] : r.hits.map(h => lineButton(upper(h.type), {
        key: h.key
      }))));
    } else if (r?.says) {
      p.textContent = String(r.says);
      const on = (Number(ctx.level) || 1) >= CREATE_LEVEL;
      add(p);
      if (r.retry === true) add(lineButton(tr(TX.retry), {
        retry: true
      }));
      if (sameSite(r.create?.href)) add(lineButton(`${r.create.text} — ${on ? r.create.where : levelReason(CREATE_LEVEL, tr)}`, on ? {
        go: sameSite(r.create.href)
      } : {
        off: true
      }));
    } else if (r?.absent) {
      p.textContent = `${r.absent.text || ''} `;
      if (sameSite(r.absent.href)) {
        const a = document.createElement('a');
        a.href = sameSite(r.absent.href);
        a.textContent = String(r.absent.link || '');
        p.append(a);
      }
    } else return false;
    if (!box.childElementCount) add(p);
    box.hidden = false;
    return true;
  }

  /** La sortie du champ sur une immatriculation française qu'aucune proposition ne porte : le registre est demandé (host.registry). Le
   *  pilote est encore dans le champ (Entrée) : la réponse dans la liste ; il l'a quitté : sous le champ (lineShow), le texte gardé. En
   *  attendant, « Recherche dans le registre français… » là où la réponse viendra. Vrai si la question part. */
  function askRegistry(input, text) {
    const reg = frenchReg(text);
    if (!reg || typeof host.registry !== 'function') return false;
    list.ticket(); // une réponse de la complétion encore en route n'est plus dessinée : la réponse d'Entrée remplace la ligne de pied
    foot = null;
    const seq = ++regSeq,
      inside = document.activeElement === input;
    lineClear();
    if (inside) {
      list.show(input, []);
      shown.clear();
    }
    // le texte est déjà proposé (le registre a répondu à la complétion avec sa phrase et ses lignes) : la recherche s'arrête, aucune nouvelle question
    const kept = comp.get(reg),
      again = kept?.hits?.length && kept.line?.says ? kept : null,
      wait = again ? '' : String(host.registry.waitText?.() || '');
    if (inside && wait) {
      list.show(input, [{
        value: '',
        text: '',
        label: ''
      }]);
      body()?.querySelector('[data-acsug] [role="option"]')?.remove();
      noteLine('wait', wait);
    } else if (!inside && !again) lineShow('wait');
    Promise.resolve().then(() => again || host.registry(reg)).catch(() => null).then(r => {
      if (stopped || gone() || seq !== regSeq || upper(input.value) !== upper(text)) return;
      if (document.activeElement === input) {
        if (!showRegistry(input, r)) none(input, text);
        return;
      }
      // le pilote a quitté le champ : la ligne dessous dit la réponse, le texte gardé ; rien à dire (échec du crochet, registre muet,
      // « absent » déjà dit) : un échec vaut « rien », le champ redit l'aéronef retenu du vol (Frame, 31 déc. 2026)
      if (!lineShow(r)) {
        lineClear();
        input.value = host.value();
      }
    });
    return true;
  }

  /** Entrée dans le champ, sans proposition surlignée : la sortie du champ pour le registre (voir askRegistry). */
  async function enterRegistry(e) {
    const input = e.target,
      text = upper(input.value);
    if (!frenchReg(text) || typeof host.registry !== 'function') return false;
    const all = await rows(text);
    if (stopped || gone() || all.some(r => upper(r.text) === text)) return false;
    return askRegistry(input, text);
  }

  /** Clavier : celui de la liste ouverte ; sinon Entrée sur une immatriculation française demande le registre. Vrai si la touche est prise. */
  function onKey(e) {
    if (list.onKey(e)) return true;
    if (e.key !== 'Enter' || !owns(e.target) || stopped || typeof host.registry !== 'function' || !frenchReg(e.target.value)) return false;
    e.preventDefault();
    enterRegistry(e);
    return true;
  }

  /** Clic : un geste de la ligne sous le champ (« Prendre F-BHHH », un type, « Créer F-BHHH »), sinon la liste. Vrai si le clic est pris. */
  function onClick(e) {
    const again = e.target.closest?.(
      '[data-acsug] button[data-acregretry]'); // « Réessayer » du pied de la liste : le même début, redemandé
    if (again && body()?.contains(again) && !stopped) {
      const field = body()?.querySelector(`input[data-k="${key}"]`);
      return !!field && (suggest(field, field.value), true);
    }
    const b = e.target.closest?.('[data-acreg] button');
    if (b && body()?.contains(b) && !stopped) {
      const h = lineHits.get(b.dataset.acregpick || ''),
        input = body()?.querySelector(`input[data-k="${key}"]`);
      if (b.dataset.acreggo) return sameSite(b.dataset.acreggo) && location.assign(sameSite(b.dataset.acreggo)), true;
      if (b.dataset.acregretry) { // « Réessayer » : la même question, le texte gardé
        return !!input && askRegistry(input, upper(input.value));
      }
      if (!h || !input) return false;
      input.value = upper(h.registration);
      lineClear();
      host.pick(h);
      return true;
    }
    return list.onClick(e);
  }

  /** Frappe dans le champ : la liste suit (un choix de la liste ne la rouvre pas). */
  function onInput(e) {
    if (!owns(e?.target) || stopped || list.picking()) return;
    regSeq++; // une réponse du registre attendue est périmée
    lineClear();
    suggest(e.target, e.target.value);
  }

  /** Le champ prend le focus vide : les entrées du pilote. */
  function onFocusIn(e) {
    if (!owns(e?.target) || stopped) return;
    if (e.target.value.trim()) return;
    suggest(e.target, '');
  }

  /** Le champ perd le focus (pas vers la liste) : la règle du champ (voir l'en-tête). */
  async function onFocusOut(e) {
    const input = e?.target;
    if (!owns(input) || stopped) return;
    if (body()?.querySelector('[data-acsug]')?.contains(e.relatedTarget)) return;
    list.onFocusOut(e);
    foot = null; // la liste est fermée : sa ligne de pied avec elle
    const text = upper(input.value),
      was = upper(host.value());
    if (text === was) return;
    if (!text) return host.clear();
    const all = await rows(text),
      exact = all.filter(r => upper(r.text) === text);
    if (stopped || gone()) return;
    if (exact.length === 1) {
      input.value = exact[0].text;
      return host.pick(exact[0].hit);
    }
    if (host.typed?.(input.value)) return; // l'écran garde le texte (« Nouvelle fiche ») et dit lui-même ce qu'il en fait
    // une immatriculation française : le texte reste dans le champ, le registre est demandé (rien n'entre dans le vol sans un choix)
    if (document.activeElement !== input && askRegistry(input, text)) return;
    if (document.activeElement !==
      input) { // le pilote n'est pas revenu taper entre-temps : l'aéronef du vol revient, et la ligne dit ce qui est jeté
      lineShow({
        thrown: text
      });
      input.value = host.value();
    }
  }

  return {
    onInput,
    onFocusIn,
    onKey,
    onFocusOut,
    onPointerDown: list.onPointerDown,
    onClick,
    rows,
    texts: TX,
    /** Vrai pendant qu'un choix de la liste est rendu au champ. */
    isPicking: list.picking,
    /** Le montage s'en va : plus aucune liste dessinée. */
    stop: () => {
      stopped = true;
      foot = null;
      list.close();
    }
  };
}
