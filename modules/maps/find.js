// V3 maps — la loupe de la Carte (SOG-0491 ; modules/maps/SPEC.md § 4 ter), chargée au premier appui sur le bouton (meta.lazy) : un champ qui propose terrains, hélistations,
// balises, points et villes (aerodb.find, plus aerodb.suggest pour les terrains de toutes les zones publiées : un code, le début d'un nom, un pays), avec la liste commune du cadre
// (frame/lib/suggest_list.js : ↑ ↓ Entrée Échap, toucher) ; un choix CENTRE la carte, y pose un repère, et offre « Fiche du terrain » (un terrain) et « Ajouter à la route » (avec un
// vol, hors carte de mission). Rien n'est écrit sauf par ce dernier bouton (le seul écrivain du vol, edit.js). Les ESPACES (R 12, « Mont-Saint-Michel ») ne se cherchent pas encore :
// il faut un index des noms de zones chez AeroDB.
//   import { setFind, closeFind } from './find.js';

import {
  S,
  esc,
  tt,
  setPressed,
  onMission,
  outLon,
  need
} from './state.js';
import {
  text
} from './lib/safe_text.js';
import {
  stripMarks
} from '../../frame/lib/text.js';
import {
  TX
} from './texts.js';
import {
  createSuggestList
} from '../../frame/lib/suggest_list.js';
import {
  schedule
} from './draw.js';
import {
  pinAd
} from './vfr.js';
import {
  svg
} from '../../frame/lib/icons.js';

const MIN = 2,
  SHOWN = 6,
  DEBOUNCE = 150,
  /** Le zoom où la carte s'approche d'un lieu choisi (le zoom courant s'il est plus fort). */
  ZOOM = {
    aerodrome: 11,
    navaid: 9,
    point: 9.5,
    vrp: 11,
    city: 9
  };

// les noms viennent de la base (entrée externe) : le garde de texte du socle (lib/safe_text.js)
const clean = text;
/** Le lieu d'une réponse d'aerodb, nettoyé : { value, name, kind, code, lat, lon, nature? } ou null (sans position ou sans nom ni code) ; `nature` : celle qu'AeroDB
 *  donne au terrain (natureOf : la fiche ouverte la dit). */
function place(h, kind) {
  const lat = typeof h?.lat === 'number' ? h.lat : NaN,
    lon = typeof h?.lon === 'number' ? h.lon : NaN,
    code = clean(String(h?.code ?? ''), 12).toUpperCase(),
    name = clean(String(h?.name ?? ''), 60);
  if (!(Math.abs(lat) <= 90) || !(Math.abs(lon) <= 180) || !(code || name)) return null;
  return {
    value: code || name,
    name: name || code,
    kind,
    code,
    lat,
    lon,
    ...(h?.nature ? {
      nature: h.nature
    } : {})
  };
}
/** À rang égal : les terrains, puis les balises, les points, les points VFR, les villes. */
const KIND = {
  aerodrome: 0,
  navaid: 1,
  point: 2,
  vrp: 3,
  city: 4
};
// sans accents et en capitales, SANS rogner (foldUpper rognerait : une recherche garde son blanc) : la primitive du cadre
const fold = v => stripMarks(v).toUpperCase();
/** Le rang d'un lieu pour le texte q (déjà en capitales) : 0 l'identifiant EXACT (une balise, un point, un terrain), 1 un identifiant qui COMMENCE par le texte, 2 un nom (ou un mot du nom) qui commence par lui, 3 le reste. */
const rankOf = (p, q) => {
  const code = fold(p.code),
    name = fold(p.name);
  return code && code === q ? 0 : code && code.startsWith(q) ? 1 : name.startsWith(q) || name.split(/[^A-Z0-9]+/).some(w => w.startsWith(
    q)) ? 2 : 3;
};
/** Le rang d'un terrain proposé par la suggestion d'AeroDB (suggest.js : 0 code exact, 1 début de code, 2 pays, 3 début de nom, 4 début d'un mot,
 *  5 contenu ; une ligne de la liste livrée au-delà de 2 compte 3), ramené sans changer son ordre aux rangs des autres lieux (rankOf). */
const adRank = h => (k => k <= 1 ? k : k <= 4 ? 2 : 3)(h?.origin === 'list' && +h?.rank >= 3 ? 3 : Number.isFinite(+h?.rank) ? +h.rank : 3);
/** Ce qu'AeroDB dit d'un terrain trouvé ainsi : { shown, word } (AeroDB.proposal, la règle de la nature à UN endroit, la même que celle de sa suggestion ;
 *  how : 'code' son code tapé en entier, 'exact' son nom entier, 'name' sinon) ; le SEUL point d'appel de la loupe : elle ne fait que fusionner, aucune
 *  règle de nature ici (sans la fonction : proposé, sans mot). */
function said(A, h, Q) {
  const how = h?.code && fold(h.code) === Q ? 'code' : fold(h?.name || '').trim() === Q ? 'exact' : 'name';
  return A.proposal?.(h, how) || {
    shown: true,
    word: null
  };
}
/** Les propositions pour un texte (SOG-0491, refusée au test : « REN » donnait tout sauf la VOR REN) : l'identifiant EXACT d'abord, où qu'il soit — aerodb.find ne lit que les zones OUVERTES,
 *  coordsAll cherche l'identifiant dans toutes les zones publiées — puis les identifiants qui commencent par le texte, puis les noms ; aerodb.find (lieux des zones ouvertes, villes) et suggest
 *  (les terrains de toutes les zones) complètent ; SHOWN au plus, sans doublon (un identifiant donné par deux sources n'est proposé qu'une fois). */
export async function searchPlaces(q, A) {
  if (!A) return [];
  const Q = fold(q).trim(),
    [exact, found, ads] = await Promise.all([
      // un identifiant (3 à 5 signes) est demandé à TOUTES les zones publiées ; coordsAll les parcourt une à une jusqu'à le trouver : jamais plus de 1,5 s d'attente, et pas pour un texte qui n'en est pas un
      /^[A-Z0-9]{3,5}$/.test(Q) ? Promise.race([Promise.resolve(A.coordsAll?.(q.trim())), new Promise(ok => setTimeout(() => ok([]),
        1500))]).catch(() => []) : [],
      Promise.resolve(A.find?.(q, 40)).catch(() => []),
      Promise.resolve(A.suggest?.(q, {
        n: 10
      })).catch(() => [])
    ]),
    out = [],
    seen = new Set(),
    add = p => {
      if (!p) return;
      const k = `${p.kind}|${p.value}`;
      if (seen.has(k) || [...seen].some(s => s.endsWith(`|${p.value}`) && p.kind === 'aerodrome')) return;
      seen.add(k);
      out.push(p);
    };
  // les terrains (l'ergonome, 24 déc. 2026, voie A) : la suggestion d'AeroDB d'abord, dans son ordre ; puis ceux que seuls coordsAll et aerodb.find
  // connaissent (une plate-forme d'openAIP sans code OACI, ou un terrain à code que la suggestion n'a pas rendu : la Carte le dessine, la loupe ne le tait
  // pas — le relais, 30 déc., I141), à la suite, sans doublon (add) ; chacun passe par AeroDB.proposal (said) : proposé ou non, et son mot
  const oaci = c => /^[A-Z]{4}$/.test(String(c || '').toUpperCase()),
    more = [],
    take = (h, sr) => {
      const v = said(A, h, Q),
        p = v.shown ? place(h, 'aerodrome') : null;
      if (p) add({
        ...p,
        sr,
        word: v.word
      });
    };
  for (const x of Array.isArray(exact) ? exact.slice(0, 6) : []) {
    const it = x?.item || {};
    const h = {
      ...it,
      code: it.icao || it.id
    };
    if (x?.kind === 'aerodrome') more.push(h);
    else add(place(h, ['navaid', 'point', 'vrp'].includes(x?.kind) ? x.kind : 'point'));
  }
  for (const h of Array.isArray(found) ? found : [])
    if (h?.kind === 'aerodrome') more.push(h);
    else add(place(h, ['navaid', 'point', 'vrp', 'city'].includes(h?.kind) ? h.kind : 'point'));
  for (const h of Array.isArray(ads) ? ads : []) take(h, adRank(h));
  // après les terrains de la suggestion : sans code, au rang 3,5 ; à code, au rang de ce qui est tapé (son code exact reste en tête)
  for (const h of more) take(h, oaci(h.code) ? undefined : 3.5);
  // l'ordre : exact, début d'identifiant, noms ; à rang égal, l'ordre des sources (la même suite stable) ; un terrain garde le rang que la
  // suggestion lui donne (adRank), sans second tri chez nous ; ses compléments viennent après lui
  const shown = out.map((p, i) => ({
    p,
    i,
    r: p.sr ?? rankOf(p, Q)
  })).sort((a, b) => a.r - b.r || KIND[a.p.kind] - KIND[b.p.kind] || a.i - b.i).map(x => x.p).slice(0, SHOWN);
  // l'état de la recherche des terrains d'AeroDB (suggest.js : 'empty' quand aucune zone n'est publiée sur ce poste) : une liste vide
  // faute de base n'est pas « aucun lieu trouvé » (l'utilisateur, 21 déc. 2026, base vierge : « lfrn » sous LFRN dessiné par le vol)
  shown.state = typeof ads?.state === 'string' ? ads.state : '';
  return shown;
}
const search = q => searchPlaces(q, S.ctx?.aerodb);

const kindText = kind => tt(TX.findKinds[kind] || TX.findKinds.point);
/** La nature d'un terrain proposé : le mot qu'AeroDB.proposal lui donne (said), dans la langue de l'écran (l'ergonome, 23 et 24 déc. 2026), '' sans mot. */
const natureText = p => Array.isArray(p.word) ? tt(p.word) : '';
/** Le mot de nature d'une ligne proposée n'est jamais coupé (l'ergonome, 24 déc. 2026 : pas de proposition sans sa nature, et un mot coupé par « … »
 *  ne se lit pas) : la ligne d'un terrain qui a un mot est posée en trois morceaux sur la même ligne, la tête (son code, ou son nom sans code), le
 *  mot, la suite ; le mot ne rétrécit jamais, le NOM porte l'ellipse (dans la suite d'un terrain à code, en tête d'un terrain sans code), le code
 *  jamais. Le texte de la ligne ne change pas : les mêmes mots, dans le même ordre. */
function wholeWords(el, h) {
  const rows = el.querySelectorAll('.mp-find-sug [role=option][data-code]');
  h.forEach((p, i) => {
    const w = natureText(p),
      sp = rows[i]?.firstElementChild;
    if (!w || sp?.tagName !== 'SPAN') return;
    const named = p.name !== p.value,
      rest = [named ? p.name : '', kindText(p.kind)].filter(Boolean).join(' · ');
    sp.dataset.findRow = '';
    sp.innerHTML = `<b${named ? '' : ' data-find-cut'}>${esc(p.value)}</b> <span data-find-word>${esc(w)}</span>${rest ? ` <span${named ? ' data-find-cut' : ''}>· ${esc(rest)}</span>` : ''}`;
  });
}
/** Centre la carte sur le lieu (la caméra est ensuite celle de l'utilisateur) ; sur le fond uni, le cadre se pose autour de lui. */
function centerOn(p) {
  S.userMoved = true;
  if (S.map) {
    const z = Math.max(S.map.getZoom(), ZOOM[p.kind] || 9),
      here = S.map.getCenter().lng,
      lon = p.lon + 360 * Math.round((here - p.lon) / 360); // la copie du monde la plus proche de la vue
    S.map.easeTo({
      center: [lon, p.lat],
      zoom: Math.min(14, z),
      duration: 600
    });
  } else {
    const d = p.kind === 'aerodrome' ? .25 : .6;
    S.fit = {
      w: p.lon - d * 1.6,
      e: p.lon + d * 1.6,
      s: p.lat - d,
      n: p.lat + d
    };
  }
  schedule();
}

/** Ouvre ou ferme la loupe. */
export function setFind(on) {
  if (!S) return;
  if (!!S.find.on === !!on) return;
  S.find.on = !!on;
  setPressed(S.findBtn, !!on);
  if (on) open();
  else close();
}
/** Ferme la loupe sans rien d'autre (le repère part avec elle). */
export const closeFind = () => setFind(false);

function open() {
  const el = S.findEl;
  if (!el) return;
  S.find.pick = null;
  S.find.pin = null;
  el.hidden = false;
  el.style.top = `${S.mbarEl && !S.mbarEl.hidden ? S.mbarEl.offsetHeight + 16 : 8}px`; // sous la fenêtre de la mission quand elle est là
  el.innerHTML = `<label class="mp-find-f"><span class="mp-find-i" aria-hidden="true">${svg('search', { size: 20 })}</span><input type="search" class="mp-find-q" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="${esc(tt(TX.findHolder))}" aria-label="${esc(tt(TX.findHelp))}" aria-autocomplete="list" aria-controls="mp-find-sug" aria-expanded="false" role="combobox"><button type="button" class="mp-find-x" aria-label="${esc(tt(TX.findClose))}">${svg('x', { size: 18 })}</button></label><div id="mp-find-sug" class="mp-find-sug" data-mpsug role="listbox" hidden></div><div class="mp-find-act" hidden></div><p class="mp-find-none f-muted" hidden role="status"></p>`;
  const input = el.querySelector('.mp-find-q'),
    act = el.querySelector('.mp-find-act'),
    none = el.querySelector('.mp-find-none');
  let timer = 0,
    hits = [];
  const list = createSuggestList({
    body: () => S?.findEl || null,
    box: '[data-mpsug]',
    attr: 'code',
    idPrefix: 'mp-sug',
    fields: () => [input],
    owns: x => x === input,
    write: (inp, v) => {
      const p = hits.find(h => h.value === v);
      if (!p) return false;
      inp.value = `${p.code ? `${p.code} — ` : ''}${p.name !== p.code ? p.name : ''}`.replace(/ — $/, '');
      choose(p);
      return true;
    }
  });
  S.find.list = list;
  const showHits = h => {
    hits = h;
    none.hidden = true;
    if (!h.length) return list.close();
    list.show(input, h.map(p => ({
      value: p.value,
      // « XXUL plate-forme ULM · Nom · aérodrome » : la nature juste après le code, comme la ligne de la fiche (une ligne trop longue se coupe par la fin)
      label: [natureText(p), p.name !== p.value ? p.name : '', kindText(p.kind)].filter(Boolean).join(' · ')
    })));
    wholeWords(el, h);
  };
  const run = async () => {
    const q = input.value.split(' — ')[0].trim(), // un texte repris après un choix (« LFMT — LFMT TEST ») : le code seul
      seq = list.ticket();
    if (q.length < MIN) {
      hits = [];
      none.hidden = true;
      return list.close();
    }
    const h = await search(q);
    if (!list.live(seq) || !S?.find.on) return;
    showHits(h);
    if (!h.length) {
      // sans base sur ce poste : la phrase et le geste d'AeroDB (baseAbsent : les mêmes que Données et Carburant), jamais « Aucun lieu
      // trouvé », qui mentirait par omission ; la base lue : « Aucun lieu trouvé »
      const id = typeof S.ctx?.identity === 'function' ? S.ctx.identity() : S.ctx?.identity,
        a = h.state === 'empty' ? await Promise.resolve(S.ctx?.aerodb?.baseAbsent?.({ // le bloc complet, comme Carburant et la Carte
          home: typeof id?.home === 'string' ? id.home : ''
        })).catch(() => null) : null;
      if (!S?.find.on || input.value.split(' — ')[0].trim() !== q)
        return; // la liste fermée a changé son ticket : le texte, toujours le même
      none.innerHTML = a ? `${esc(tt(a.text))}${a.action ? ` <a class="f-btn" href="${esc(tt(a.action.href))}"${a.action.newTab ? ' target="_blank" rel="noopener noreferrer"' : ''}>${esc(tt(a.action.label))}</a>` : ''}` :
        esc(tt(TX.findNone));
      none.dataset.state = a ? 'nobase' : 'none';
      none.hidden = false;
    }
  };
  /** Un choix : la carte s'y centre, un repère y est posé, les actions s'offrent. */
  function choose(p) {
    S.find.pick = p;
    S.find.pin = {
      lat: p.lat,
      lon: p.lon
    };
    centerOn(p);
    const flight = !!S.boxOn && !onMission() && !S.choose && !!S.route?.flight && S.route.points.length >= 2,
      b = [];
    if (p.kind === 'aerodrome' && p.code) b.push(`<button type="button" class="f-btn f-primary" data-find="sheet">${esc(tt(TX.findSheet))}</button>`);
    if (flight && p.code && p.kind !== 'city') b.push(`<button type="button" class="f-btn" data-find="add">${esc(tt(TX.findAdd))}</button>`);
    act.innerHTML = b.join('');
    act.hidden = !b.length;
    none.hidden = true;
    if (b.length) need('edit').then(m => addWhy(m, p), () => {});
  }
  /** « Ajouter à la route » éteint, VISIBLE, sa raison dessous, quand le lieu est déjà sur la route (le départ, l'arrivée, un point) : la décision est celle
   *  d'addPlace (edit.js addRefusal), aucune seconde règle (relecture de Carte 01, 23 déc. 2026, cas I141 et K2929). */
  function addWhy(m, p) {
    const btn = act.querySelector('[data-find="add"]');
    if (!btn || S?.find.pick !== p) return;
    const why = m.addRefusal({
      id: p.code,
      lat: p.lat,
      lon: outLon(p.lon)
    });
    if (!TX.findAddWhy[why]) return;
    btn.disabled = true;
    act.querySelector('[data-find-why]')?.remove();
    btn.insertAdjacentHTML('afterend', `<p class="f-muted mp-find-why" data-find-why>${esc(tt(TX.findAddWhy[why], { c: p.code }))}</p>`);
  }
  // le champ garde le dernier choix : le toucher ou le focus le SÉLECTIONNE, la frappe suivante le remplace (SOG-0491, refus de recette : « la seconde fois, rien ne se passe »)
  const reselect = () => {
    if (S?.find.pick) input.select();
  };
  input.addEventListener('focus', reselect);
  input.addEventListener('pointerup', e => {
    if (S?.find.pick) {
      e.preventDefault();
      input.select();
    }
  });
  input.addEventListener('input', () => {
    if (list.picking()) return;
    S.find.pick = null;
    S.find.pin = null;
    act.hidden = true;
    clearTimeout(timer);
    timer = setTimeout(run, DEBOUNCE);
    schedule();
  });
  // les écouteurs du cadre de la loupe partent à sa fermeture (un signal) : sinon chaque ouverture en ajoutait une série, dont la liste d'une ouverture ANCIENNE vidait celle de la nouvelle au toucher
  // (SOG-0491, refus de recette : « la seconde fois, rien ne se passe »)
  S.find.ac?.abort();
  const ac = S.find.ac = new AbortController(),
    sig = {
      signal: ac.signal
    };
  el.addEventListener('keydown', e => {
    if (list.onKey(e)) return;
    if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      setFind(false);
    }
  }, sig);
  el.addEventListener('focusout', e => list.onFocusOut(e), sig);
  el.addEventListener('pointerdown', e => list.onPointerDown(e), sig);
  el.addEventListener('click', e => {
    if (list.onClick(e)) return;
    if (e.target.closest('.mp-find-x')) return setFind(false);
    const a = e.target.closest('[data-find]'),
      p = S.find.pick;
    if (!a || !p) return;
    if (a.dataset.find === 'sheet') pinAd({
      icao: p.code,
      name: p.name,
      lat: p.lat,
      lon: p.lon,
      nature: p.nature
    }, null, true);
    else need('edit').then(m => {
      if (S?.find.pick === p && m.addPlace({
          id: p.code,
          lat: p.lat,
          lon: outLon(p.lon)
        })) {
        S.ctx.notify?.(tt(TX.findAdded, {
          c: p.code
        }), 'info');
        addWhy(m, p); // il est maintenant sur la route : éteint, avec sa raison
      }
    }, () => S?.ctx.notify?.(tt(TX.saveFailed, {
      m: 'edit.js'
    }), 'err'));
  }, sig);
  input.focus();
  schedule();
}

function close() {
  const el = S.findEl;
  S.find.ac?.abort();
  S.find.ac = null;
  S.find.list?.close();
  S.find.list = null;
  S.find.pick = null;
  S.find.pin = null;
  if (el) {
    el.hidden = true;
    el.innerHTML = '';
  }
  schedule();
}
