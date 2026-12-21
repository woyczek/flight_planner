// V3 data — la ligne « Cartes du poste » du panneau Procédures (SOG-0843, les mots de l'ergonome du 9 déc. 2026) : l'état des cartes de CE poste, lu par
// AeroDB.chartsLocal() (base/charts { action: 'local' } : les noms, tailles et dates des cartes sur le disque comparés à ce que le lanceur a lu, sans lire de
// PDF), sous les États, avant les trois boutons ; et le geste « Lire les cartes » / « Reprendre la lecture » (base/charts-build), suivi comme les autres travaux
// de l'écran (la marche du panneau, « Arrêter » et la phrase sous lui). Rien n'est gardé : l'état est relu à l'ouverture du panneau et à la fin d'une lecture ou
// d'une construction des procédures (qui finit par la lecture des cartes).
//
// SOG-0889 (b) : sous elle, la ligne « Tracés relus » (les mots de l'ergonome, 10 déc. 2026) : les trois comptes de la relecture de l'auteur lus par AeroDB.chartsReview() (base/charts
// { action: 'review' }) — relus, à relire (leur VAC a changé), pas encore relus, chacun écrit seulement s'il n'est pas nul —, le lien « Vérification des cartes » collé dessous dès
// qu'un terrain reste à relire ou pas encore relu (il ouvre l'atelier sur le premier), et, si la relecture est plus récente que la dernière lecture des cartes, le pourquoi puis « Lire les cartes ».
//
// API : chartsLineHtml() (la ligne, ou rien), readCharts(force) (relit l'état puis redessine la ligne), startCharts() (le geste).
import * as M from './model.js';
import {
  keepInView
} from './route.js';
import {
  plural
} from '../../frame/lib/plural.js';
import {
  TX
} from './texts.js';
import {
  busyNow,
  count,
  esc,
  frozen,
  lang,
  S,
  tt
} from './state.js';
import {
  chap
} from './chapters.js'; // le niveau de chaque chapitre : meta.js (LEVELS), rien n'est dessiné au-dessus du niveau de la page
import {
  follow,
  launch,
  settle
} from './follow.js';

/** L'état lu de l'écran monté : `state` (la réponse de chartsLocal, ou null), `review` (la réponse de chartsReview, ou null), `asked` (la lecture est demandée ou faite). */
const C = () => S.charts ||= {
  state: null,
  review: null,
  asked: false,
  linked: false, // l'adresse a déjà été lue pour ce montage (wantCharts)
  focus: false, // l'adresse demandait cette ligne (?source=charts) : groupe ouvert, ligne amenée à l'écran dès qu'elle est dessinée (showCharts)
  target: false // la même adresse : la ligne porte la marque d'une cible de lien (data-target) tant que l'écran est monté
};
/** SOG-0895 : les phrases d'une recherche des paquets qui a coupé un dossier du lanceur (`crowded` d'un résultat : [{ folder, n }]), UNE par dossier, le dossier standard dit comme le poste l'affiche ; [] sans. */
export function crowdedSentences(list) {
  return (Array.isArray(list) ? list : []).map(f => tt(TX.crowded, {
    f: f.folder === 'Downloads' ? tt(TX.crowdedDownloads) : f.folder,
    n: f.n
  }));
}
/** Les mêmes phrases en lignes d'avertissement (sous « Dernière opération » et sous la ligne « Cartes du poste ») : la teinte des avertissements, comme les lignes de Procédures (Q-0357) ; '' sans. */
export const crowdedHtml = list => crowdedSentences(list).map(s => `<p class="f-warn" data-line data-crowded data-tone="warn">${esc(s)}</p>`).join('');
/** La fin d'une lecture des cartes : ce que la recherche des paquets a coupé reste écrit sous la ligne « Cartes du poste » jusqu'à la lecture suivante. */
export function chartsCrowded(list) {
  C().bg = null; // la lecture est finie : plus de lecture de fond à dire
  C().next = false;
  C().crowded = list;
  renderCharts();
}
/** SOG-0929 : la lecture des cartes que le lanceur lit en tâche de fond cède à tout geste : la vue du travail que l'écran suit (`onView`) n'est pas « l'opération en cours », elle ne grise rien ;
 *  la ligne « Cartes du poste » dit le rang et le compte. */
export function chartsBackground(v) {
  const r = M.runningOf(v),
    c = C();
  c.next = false;
  c.bg = r && r.ranks ? {
    rank: r.rank,
    ranks: r.ranks,
    done: r.done,
    total: r.total
  } : {};
  watch();
  renderCharts();
}
/** « Construire » est fini et dit `chartsNext` : la lecture des cartes vient seule ; la ligne le dit en attendant qu'elle démarre (le lanceur la lance après quelques secondes de calme). */
export function chartsQueued() {
  C().next = true;
  watch();
  renderCharts();
}
/** Relit l'état tant qu'une lecture est annoncée ou en cours (rien ne pousse l'état de la lecture de fond vers la page : une question toutes les 5 s, bornée à 10 minutes d'attente d'un départ), puis se tait. */
const POLL_MS = 5000,
  MAX_WAIT_POLLS = 120;

function watch() {
  const c = C(),
    me = S;
  if (c.poll) return;
  c.polls = 0;
  c.poll = setInterval(async () => {
    if (S !== me) return clearInterval(c.poll);
    c.polls++;
    await readCharts(true);
    if (S !== me) return;
    if (c.state?.reading || c.bg || c.next && c.polls <= MAX_WAIT_POLLS) return;
    c.next = false;
    c.bg = null;
    clearInterval(c.poll);
    c.poll = 0;
    renderCharts();
  }, POLL_MS);
}
/** Le lanceur connaît-il ce verbe ? (regen/verbs, lu au montage) */
const knows = v => Array.isArray(S.known) && S.known.includes(v);

/** Relit l'état des cartes de CE poste (une fois par ouverture ; `force` : après une lecture ou une construction), puis redessine la ligne. Ne lève jamais. */
export async function readCharts(force = false) {
  const me = S,
    c = C();
  if ((c.asked && !force) || !knows('base/charts') || typeof S.ctx.aerodb?.chartsLocal !== 'function') return;
  c.asked = true;
  let r = null;
  try {
    r = await S.ctx.aerodb.chartsLocal();
  } catch {
    r = null;
  }
  let rv = null;
  if (r?.state === 'ok' && typeof S.ctx.aerodb?.chartsReview === 'function') try {
    rv = await S.ctx.aerodb.chartsReview(); // les comptes de la relecture : lus avec l'état, redessinés ensemble
  } catch {
    rv = null;
  }
  if (S !== me) return;
  c.state = r?.state === 'ok' ? r : null;
  c.review = rv?.state === 'ok' ? rv : null;
  if (c.state?.reading) {
    c.next = false;
    c.bg ||= {};
    watch();
    if (!S.following) follow(); // la vue de la lecture de fond : son rang et son compte
  } else c.bg = null;
  if (r?.state === 'busy') c.asked = false; // « pas maintenant » : redemandé au prochain dessin, jamais dit « aucune carte »
  renderCharts();
}

/** Le pli « Procédures » (screen.js, foldView) : son en-tête dit le PIRE état de ses lignes (l'ergonome, 19 déc. 2026). Si la ligne « Cartes du poste » demande un geste (« Lire les cartes », « Reprendre la lecture »), ses mots,
 *  TELS QUELS (ceux de la ligne, jamais réécrits) ; null sinon (rien lu, rien à faire, une lecture qui tourne : aucun geste ; des cartes « à relire » : le bouton n'est là que par confort, l'en-tête se tait). Le pli ne s'ouvre pas tout seul. */
export function chartsFoldNeed() {
  const l = lineOf(C().state);
  return l && l[1] && l[2] !== 'comfort' ? l[0] : null;
}

/** Redessine la ligne en place, seulement si son texte change. */
function renderCharts() {
  const el = S.body?.querySelector('[data-charts-line]'),
    html = chartsLineHtml(false);
  if (!el) return;
  const t = document.createElement('template');
  t.innerHTML = html;
  const fresh = t.content.firstElementChild;
  if (!fresh) return el.remove();
  if (fresh.outerHTML !== el.outerHTML) el.replaceWith(fresh);
  S.onCharts?.(); // l'en-tête du pli redit son état d'après la ligne (une écriture seulement si le mot change : refreshFoldStates)
  showCharts();
}
/** L'adresse `#data?source=charts` (le lien derrière « Lire les cartes » de Cartes et de Fiches, Features SOG) : à demander avant le premier dessin, elle ouvre le groupe des procédures et marque la ligne « Cartes du poste ». Une seule fois par montage ; la ligne Route n'est pas touchée. */
export function wantCharts() {
  if (C().linked) return;
  C().linked = true;
  if (S.ctx.query?.source !== 'charts') return;
  C().focus = true;
  C().target = true;
  S.manual.proc = true;
}
/** Après un dessin : amène la ligne « Cartes du poste » à l'écran, une fois, dès qu'elle est dessinée (son état est lu après l'ouverture : la place cachée n'est pas amenée). */
export function showCharts() {
  if (!C().focus || !S.body?.querySelector('[data-charts-line]:not([hidden])')) return;
  C().focus = false;
  keepInView('[data-charts-line]');
}

/** Le texte de la ligne et son bouton ('go', 'resume' ou '') d'après l'état lu ; null : pas de ligne. Le cycle est dit par son numéro AIRAC (« 2612 »). */
function lineOf(st) {
  if (!st) return null;
  if (st.onDisk === 0) return [tt(TX.chartsLine.none), ''];
  const c = C();
  // SOG-0929 : la lecture de fond tourne (ou vient seule) : jamais « pas encore lues » ni un bouton qui serait refusé ; le rang et le compte quand la vue les donne
  if (st.reading || c.bg) return [c.bg?.ranks && c.bg.total ? tt(TX.chartsLine.readingN, {
    a: c.bg.rank,
    b: c.bg.ranks,
    r: c.bg.done ?? 0,
    n: c.bg.total
  }) : tt(TX.chartsLine.reading), ''];
  if (c.next && (st.read < st.onDisk || st.stale > 0 || st.read === 0)) return [tt(TX.chartsLine.queued), ''];
  // l'ergonome (20 déc. 2026) : la relecture de fond que le lanceur a lancée seul est tombée en panne et ne revient pas avant son prochain lancement : la ligne le dit, avec la cause (des codes du lanceur, dits par chartsLine.cause), garde « Lire les cartes »
  // et n'est PAS un confort : l'en-tête du pli parle (chartsFoldNeed) ; le bouton suit la logique de la ligne (« Reprendre la lecture » après un passage partiel arrêté). Elle disparaît quand une lecture des cartes réussit (le lanceur n'envoie plus `failed`).
  if (st.failed) return [tt(TX.chartsLine.failed, {
    c: tt(M.own(TX.chartsLine.cause, st.failed.reason) || TX.zoneError.unknown)
  }), st.stopped && st.read < st.onDisk ? 'resume' : 'go'];
  // SOG-0863 : les cartes sont celles d'AUTRES lecteurs (`stale`, l'empreinte des lecteurs a changé) : lues, encore servies, à relire ; jamais « pas encore lues » (après un arrêt `stale` retombe à 0 : l'état mixte garde ses mots)
  if (st.read === 0 && !st.stopped && Number.isInteger(st.stale) && st.stale > 0) return [tt(TX.chartsLine.stale, {
      n: st.stale
    }), 'go',
    'comfort'
  ]; // « à relire » : la ligne le dit et garde « Lire les cartes » comme un confort ; l'en-tête du pli se tait (chartsFoldNeed, l'ergonome, 19 déc. 2026)
  if (st.read === 0 && !st.stopped) return [tt(TX.chartsLine.unread), 'go'];
  if (st.read < st.onDisk) return st.stopped ? [tt(TX.chartsLine.stopped, {
    r: st.read,
    n: st.onDisk
  }), 'resume'] : [tt(TX.chartsLine.partial, {
    r: st.read,
    n: st.onDisk,
    m: st.onDisk - st.read
  }), 'go'];
  return [tt(TX.chartsLine.read, {
    n: st.read,
    k: st.calibrated ? tt(TX.chartsLine.cal, {
      k: st.calibrated
    }) : tt(TX.chartsLine.cal0),
    c: st.cycle && S.airac ? M.cycleName(S.airac, st.cycle) : st.cycle || '',
    e: tt(st.outdated ? st.read === 1 ? TX.chartsLine.old1 : TX.chartsLine.old : TX.chartsLine.end)
  }), ''];
}

/** La ligne « Tracés relus » (SOG-0889 (b)) d'après les comptes lus (`rv`, la réponse de chartsReview) ; `chartsVerb` : le bouton que la ligne des cartes porte déjà (jamais deux « Lire les cartes »). Rien sans comptes lus.
 *  Trois comptes qui s'excluent, chacun écrit seulement s'il n'est pas nul ; seul « à relire » est en teinte d'avertissement ; « n relus depuis la dernière lecture des cartes » (ou, sans compte, « relecture plus récente que… » :
 *  jamais « récente » tout court) puis « Lire les cartes » quand la relecture est plus récente que la dernière lecture. Le lien « Vérification des cartes » (la porte de l'outil de l'auteur, pas un bouton d'action : l'ergonome, 10 déc.)
 *  est collé sous la ligne (même paragraphe, sans marge) quand ce poste a un lot ; SANS lot (`present` faux), rien n'est écrit, ni la ligne, ni la phrase, ni le lien (l'ergonome, 21 déc. 2026, qui retire son « TOUJOURS, y compris sans lot » du 10) ; il ouvre l'atelier sur le premier terrain à relire, sinon pas encore relu, s'il y en a un. */
function reviewHtml(rv, chartsVerb) {
  if (!rv?.present)
    return ''; // sans lot sur ce poste, le lien ouvrirait une page vide : ni ligne, ni phrase, ni lien (l'ergonome, 21 déc. 2026)
  const T = TX.chartsReview,
    href = new URL(`../__setup/chart-review/?${rv.first ? `icao=${encodeURIComponent(rv.first)}&` : ''}lang=${lang()}`, location.href).href,
    link = `<br><a href="${esc(href)}" target="_blank" rel="noopener noreferrer" data-review-link>${esc(tt(T.link))}</a>`; // la porte de l'outil de l'auteur : là quand ce poste a un lot
  if (rv.reviewed + rv.stale + rv.notYet === 0) return `<p data-review-text>${esc(tt(T.none))}${link}</p>`;
  const newer = rv.outdated && (rv.since === null || rv.since > 0),
    parts = [esc(tt(T.head, {
      k: rv.reviewed ? count('aerodrome', rv.reviewed) : tt(T.zero)
    }))];
  if (rv.stale) parts.push(`<span class="f-warn">${esc(tt(plural(lang(), rv.stale, [T.stale1, T.stale]), { n: rv.stale }))}</span>`);
  if (rv.notYet) parts.push(esc(tt(T.notYet, {
    n: rv.notYet
  })));
  if (newer) parts.push(esc(rv.since === null ? tt(T.sinceUnknown) : tt(T.since, {
    n: rv.since
  })));
  const btn = newer && !chartsVerb && knows(`${M.CHARTS.set}/${M.CHARTS.verb}`) ? `<p class="d-verbs"><button type="button" data-verb="charts-read" data-charts-act="go"${frozen() || busyNow() ? ' disabled' : ''}>${esc(tt(TX.chartsLine.go))}</button></p>` : '';
  return `<p data-review-text>${parts.join(' · ')}.${link}</p>${btn}`;
}

/** La ligne « Cartes du poste », sous les États du panneau Procédures : le texte, puis le bouton aligné à gauche comme les trois boutons du panneau ; gris pendant
 *  une opération. `ask` : la première fois, la lecture de l'état est demandée (la ligne vient quand l'état est lu). */
export const chartsLineHtml = (ask = true) => chap('charts-line', chartsLineBlock(ask));

function chartsLineBlock(ask) {
  if (!knows('base/charts')) return ''; // un lanceur qui ne dit pas l'état des cartes : pas de ligne
  if (ask && !C().asked) queueMicrotask(() => readCharts());
  const l = lineOf(C().state);
  if (!l) return '<div data-charts-line hidden></div>'; // la place de la ligne, remplie quand l'état est lu
  const [text, verb] = l,
  btn = verb && knows(`${M.CHARTS.set}/${M.CHARTS.verb}`) ? `<p class="d-verbs"><button type="button" data-verb="charts-read" data-charts-act="${verb}"${frozen() || busyNow() ? ' disabled' : ''}>${esc(tt(verb === 'resume' ? TX.chartsLine.resume : TX.chartsLine.go))}</button></p>` : '';
  return `<div class="d-charts" data-charts-line${C().target ? ' data-target' : ''}><p data-charts-text>${esc(text)}</p>${crowdedHtml(C().crowded)}${btn}${chap('planches-author', reviewHtml(C().review, verb))}</div>`;
}

/** La ligne d'un point de la carte des États (zonemap.js showInfo) : « … · cartes pas encore lues » quand les cartes de ce terrain sont sur le disque et pas
 *  encore lues (l'état par terrain de chartsLocal, le même état du lanceur, aucune lecture de plus) ; le texte tel quel sinon. */
export const chartsPoint = (text, icao) => {
  const k = C().state?.aerodromes?.[icao];
  return k === 'unread' || k === 'stale' ? tt(k === 'stale' ? TX.chartsLine.pointStale : TX.chartsLine
    .point, { // 'stale' : lues par d'autres lecteurs, à relire (SOG-0863)
      s: text
    }) : text;
};

/** « Lire les cartes » / « Reprendre la lecture » : la lecture des cartes du poste (base/charts-build, sans argument), suivie dans le panneau des procédures ;
 *  la fin relit la ligne (follow.js : endCharts). Rien si une opération tourne. */
export async function startCharts() {
  const me = S;
  if (frozen() || busyNow() || !knows(`${M.CHARTS.set}/${M.CHARTS.verb}`)) return;
  C().crowded = []; // une lecture neuve : ce qu'une lecture ancienne avait dit d'un dossier coupé s'efface
  await settle(me, await launch(M.CHARTS.set, M.CHARTS.verb, {}, []), true);
}
