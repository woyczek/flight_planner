// V3 fuel — « base absente » (les bêta-testeurs, l'ergonome, 14 déc. 2026) : la phrase et le geste d'AeroDB (baseAbsent), les mêmes que Données, en tête de la première étape du devis.
// Les mots du bloc sont ceux d'AeroDB ; ici seulement la ligne de l'étape Route (TX.line). Rien tant qu'une base de ce cycle existe. Rend la réponse d'AeroDB SEULEMENT quand aucune base n'existe (null : une base existe, même ancienne), que Carburant garde (S.noBase).
// Le bloc complet (21 déc. 2026, accord écrit de Features, l'ergonome) : `baseAbsent({ home })` (home = le terrain habituel de l'Identité) répond aussi pour une base ANCIENNE ou incomplète ;
// les états « périmée » et « absente » (avec ou sans terrain habituel) sont dessinés par `AeroDBBaseAbsent.paint` (mise à jour, avancement, arrêt, sources à la main) ; « en ligne » (aucun lanceur), par la phrase et le geste.
// UNE BASE D'UN CYCLE PASSÉ n'est PAS un bloc (l'ergonome, 31 déc. 2026, sur les mots de l'utilisateur : les données périmées restent valides) : UNE note flottante, la phrase d'AeroDB et « Mettre à jour » (Données ;
// sous Complet, où Données est fermé, le bloc paraît alors ici, à ce geste), une fois par session et par couple de cycles ; rien quand `autoBase` (device/settings.json) est décoché ;
// sans lanceur sur ce poste, la phrase seule (elle dit « sur un poste avec le lanceur ») et aucun geste.
// Sous le bouton d'un état SANS base, la ligne « Vous rejoignez une compagnie ? Commencez ici » de la carte d'accueil (l'ergonome, 15 déc. 2026, lot B : elle est sur la maquette validée) :
// texte et geste de l'aide (ctx.help.joinLink, rendus tout de suite ou une fois l'aide chargée), posés tels quels, une fois ; jamais sous une base périmée.
/** La ligne de l'étape Route sans base (l'ergonome, 23 déc. 2026 : UNE cause à l'écran, le bloc de la base ; sous lui, ce que devient le vol). */
import {
  setLine
} from './plan_lines.js';
import {
  readAutoBase
} from '../../frame/lib/auto_base.js';
import {
  launcherState
} from './proc_read.js';
export const TX = {
  line: ['Sans base, le vol est compté en ligne droite de {dep} à {arr}.',
    'Without a base, the flight is counted on the straight line from {dep} to {arr}.',
    'Ohne Datenbasis wird der Flug auf der Geraden von {dep} nach {arr} gerechnet.',
    'Sin base, el vuelo se cuenta en línea recta de {dep} a {arr}.'
  ]
};
/** Le terrain habituel de l'Identité ('' sans), lu à chaque fois (ctx.identity suit le cadre). */
function homeOf(ctx) {
  const id = typeof ctx.identity === 'function' ? ctx.identity() : ctx.identity;
  return typeof id?.home === 'string' ? id.home : '';
}
/** UNE BASE D'UN CYCLE PASSÉ, et rien d'autre : l'état « stale » d'AeroDB couvre aussi un pays demandé jamais construit, qui est un MANQUE (son bloc et son geste
 *  restent). Rend le plus ancien cycle tenu (« AAAA-MM-JJ ») quand chaque pays du poste en tient un et qu'un au moins est passé ; '' sinon. Lu dans la publication et
 *  la couverture, les pays comme AeroDB les compte, jamais dans une phrase.
 *  TODO : remplacer cette lecture par le champ qu'AeroDB ajoutera à sa réponse `stale` pour distinguer les deux (nom pas encore fixé). */
async function pastCycleOnly(aerodb, state) {
  if (state?.state !== 'stale') return '';
  const api = aerodb.api || aerodb,
    pub = await api.publication().catch(() => null),
    cov = await api.stationCoverage?.().catch(() => null),
    ids = (cov?.ids || Object.keys(pub?.base || {}).filter(z => window.AeroDB.zoneBuilt(pub.base[z]))).filter(z => z !== 'nat'),
    held = ids.map(z => Object.keys(pub?.base?.[z]?.cycles || {}).filter(k => /^\d{4}-\d{2}-\d{2}$/.test(k)).sort().at(-1) || '').sort();
  return held[0] && held[0] < state.inForce ? held[0] : ''; // un pays sans cycle trie en tête : ''
}
const DATA = '?app=maintenance#data', // Données, en tête la base
  DATA_LEVEL = 3; // sous ce niveau Données est fermé à l'appareil (l'ergonome, 21 déc. 2026 : aucun geste vers un écran fermé)
let wanted = false; // « Mettre à jour » touché sous Complet depuis un autre écran : le prochain montage dessine le bloc
const SAID = new Set();
/** Une fois par session (l'onglet) et par couple de cycles : le couple gardé dans sessionStorage, qu'un passage par une autre appli ne vide pas ; en
 *  mémoire si le navigateur le refuse. Clé sous le préfixe `sogFrame:` (frame/lib/device_reset.js : « Tout réinitialiser » l'efface). */
function firstTime(couple) {
  if (SAID.has(couple)) return false;
  SAID.add(couple);
  try {
    if (sessionStorage.getItem('sogFrame:oldbase') === couple) return false;
    sessionStorage.setItem('sogFrame:oldbase', couple);
  } catch {
    return true;
  }
  return true;
}
/** La note d'une base d'un cycle passé : la phrase d'AeroDB telle qu'il la répond (`text`) ; `held` : le cycle tenu (pastCycleOnly). */
async function sayOld(ctx, body, a, held, tt, esc) {
  if (!ctx.notify || !await readAutoBase(ctx.data)) return;
  const {
    TX: D
  } = await import('../data/texts.js'); // « Mettre à jour », le mot de Données (table lourde : chargée alors seulement)
  if (!firstTime(`${held}:${a.inForce}`)) return;
  // sans lanceur sur ce poste (aucun, ou appairé), la phrase d'AeroDB dit déjà « sur un poste avec le lanceur » : aucun geste qui ne peut rien (l'ergonome, 31 déc. 2026)
  ctx.notify(tt(a.text), 'info', {
    key: 'fuel-oldbase',
    action: launcherState(ctx) !== 'ok' ? undefined : {
      label: tt(D.upd.update),
      run: () => {
        if ((Number(ctx.level) || 1) >= DATA_LEVEL) return void(location.href = DATA);
        const here = body.isConnected && location.hash.startsWith('#fuel');
        paintOld(ctx, body, a, tt, esc);
        if (!here) wanted = true, location.hash = '#fuel';
      }
    }
  });
}
/** La réponse dessinée par AeroDB dans la carte du bloc `box`. */
function paintFull(ctx, box, a, tt, esc) {
  const f = box.querySelector('.f-card') || box.appendChild(Object.assign(document.createElement('div'), {
    className: 'f-card'
  }));
  window.AeroDBBaseAbsent.paint(f, a, {
    tt,
    esc,
    api: ctx.aerodb.api || ctx.aerodb,
    launcher: ctx.launcher
  });
  return f;
}
/** Le bloc d'une base d'un cycle passé, au geste seulement : en tête de l'étape montrée. */
function paintOld(ctx, body, a, tt, esc) {
  const box = body?.querySelector('[data-nobase]');
  if (!box) return;
  paintFull(ctx, box, a, tt, esc);
  if (!box.getClientRects().length) {
    const shown = [...body.querySelectorAll('.fu-step')].find(x => x.getClientRects().length);
    shown?.prepend(box);
  }
  box.scrollIntoView({
    block: 'nearest'
  });
}
/** La réponse d'AeroDB pour ce poste : baseAbsent({ home }). Chaque relecture coûte au lanceur un `base/cycle` et un `base/hosts` : les demandes d'une même
 *  rafale (le même tour de la boucle d'événements : `state`, `aerodb:basestate` et le dessin du bloc qu'un même changement déclenche ensemble) partagent UNE
 *  relecture, partie au premier appel ; une demande d'un tour suivant en relance une, sans attendre (jamais une réponse plus ancienne que son tour) (le relais,
 *  29 déc. 2026 : 19 relectures en 25 s à l'ouverture d'un vol EINN → CYYT, « on limite le plus possible (on réutilise) »). */
const RUNS = new WeakMap();

function ask(ctx) {
  const r = RUNS.get(ctx);
  if (r) return r;
  const p = Promise.resolve().then(() => ctx.aerodb?.baseAbsent?.({
    home: homeOf(ctx)
  }));
  RUNS.set(ctx, p);
  setTimeout(() => RUNS.get(ctx) === p && RUNS.delete(ctx), 0); // la rafale finie : la demande suivante relit
  return p;
}

export function card(ctx, body, tt, esc) {
  return ask(ctx).then(async a => {
    const held = await pastCycleOnly(ctx.aerodb, a),
      box = a && body?.querySelector('[data-nobase]');
    if (held) {
      if (wanted) wanted = false, paintOld(ctx, body, a, tt, esc);
      else sayOld(ctx, body, a, held, tt, esc).catch(() => {});
    } else if (box) {
      // « absente » aussi SANS terrain habituel (sa phrase et son lien « Indiquer mon terrain habituel ») : le bloc suit le travail qu'un autre a lancé, le besoin du vol
      // ou le terrain habituel (K2472), « en construction… » et « Arrêter », et revient à ce dessin si ce travail échoue (l'ergonome, 29 déc. 2026, Q1 et Q3 ; K3305, K3306)
      let f;
      if (a.state === 'stale' || a.state === 'absent') f = paintFull(ctx, box, a, tt, esc);
      else {
        f = box.querySelector('.f-card') || box.appendChild(Object.assign(document.createElement('div'), {
          className: 'f-card'
        }));
        f.innerHTML = `<p>${esc(tt(a.text))}</p>${a.action ? `<p><a class="f-btn primary" href="${esc(tt(a.action.href))}"${a.action.newTab ? ' target="_blank" rel="noopener"' : ''}>${esc(tt(a.action.label))}</a></p>` : ''}`;
      }
      if (a.state !== 'stale') Promise.resolve(ctx.help?.joinLink?.()).then(j => j && f.isConnected && !f.querySelector(
          '[data-import]') && f.append(j))
        .catch(() => {});
    }
    return a && a.state !== 'stale' ? a : null;
  }).catch(() => null);
}

/** Le travail lancé depuis le bloc est fini (`aerodb:basestate` d'AeroDB, sur window : 'ok', 'stale' ou 'absent') : la base est relue
 *  (baseAbsent({ home }), comme card, sans redessiner le bloc : il garde ce qu'AeroDB y a écrit) et `onState(réponse ou null)` la rend à
 *  Carburant, qui lâche « pas de base » sans quitter l'écran (l'ergonome, 21 déc. 2026). Une construction qui DÉMARRE (`aerodb:building`, le
 *  terrain habituel de la carte 3 du tutoriel, posé quand Carburant était déjà monté derrière elle) : `repaint()` redessine le bloc, qui la suit
 *  (« en construction… », « Arrêter ») au lieu de garder la réponse d'avant le terrain (K3006) ; de même quand le cadre relit une Identité dont le terrain
 *  habituel a changé (`frame-identity`). Rend la fonction qui retire les écouteurs. */
export function watch(ctx, onState, repaint) {
  let home = homeOf(ctx);
  const h = () => ask(ctx).then(a => onState(a && a.state !== 'stale' ? a : null), () => {}),
    b = () => repaint?.(),
    // l'Identité relue par le cadre (`frame-identity`) : seul un terrain habituel CHANGÉ redessine le bloc (un appareil appairé, un poste sans lanceur : aucun travail ne part)
    i = () => homeOf(ctx) !== home && (home = homeOf(ctx), repaint?.()),
    off = ctx.aerodb?.on?.('state', h) || (() => {}); // l'état d'AeroDB (on('state')) : l'écran le suit sans rechargement
  window.addEventListener('aerodb:basestate', h);
  window.addEventListener('aerodb:building', b);
  window.addEventListener('frame-identity', i);
  return () => (window.removeEventListener('aerodb:basestate', h), window.removeEventListener('aerodb:building', b), window
    .removeEventListener(
      'frame-identity', i), off());
}
/** Le bloc de la base est UN seul : à l'étape Route d'un module étroit (une étape à la fois) il passe en tête de cette étape, sinon il reste en tête du Vol
 *  (le même nœud : ses gestes et son avancement le suivent). step : l'étape montrée. */
export function home(body, step) {
  const box = body?.querySelector('[data-nobase]'),
    s0 = body?.querySelector('.fu-step[data-s="0"]'),
    to = step === 1 && s0 && !s0.getClientRects().length ? body.querySelector('.fu-step[data-s="1"]') : s0;
  if (box && to && box.parentElement !== to) to.prepend(box);
}
/** Ce que l'absence de base change à l'étape Route : la ligne sous le bloc (le vol compté en ligne droite), les boutons « Auto », « Calculer A → B » et « Contrôler »
 *  grisés (aria-disabled, sans raison de plus : le bloc au-dessus la dit, avec son geste ; « Contrôler » : le moteur du lanceur lit la base, sans elle il ne peut rien juger),
 *  et la réserve « Points non vérifiés » retirée. Ils se rallument seuls quand l'état quitte « absent ». */
export function draw(S, tt, distOk) {
  const b = S.body,
    r = S.flight?.route || {},
    dep = String(r.dep || '').toUpperCase().trim(),
    arr = String(r.arr || '').toUpperCase().trim(),
    line = b?.querySelector('[data-nobaseline]');
  if (line) {
    line.hidden = !(S.noBase && dep && arr && distOk?.(r)); // jamais « en ligne droite » à côté de « la route ne se résout pas »
    line.textContent = line.hidden ? '' : tt(TX.line, {
      dep,
      arr
    });
  }
  // la réserve « Points non vérifiés » (une conséquence) ne se dit pas sans base ; la rubrique, si elle n'a rien d'autre, disparaît entière
  if (S.noBase && S.lines?.unres && S.unreadNames?.length && S.unreadNames.length === S.unresolvedNames?.length) setLine(S.lines, b,
    'unres', null, tt);
  for (const x of b?.querySelectorAll('[data-reng] [data-do="rcompute"], [data-reng] [data-do="rcheck"], [data-do="rauto"]') || []) {
    const was = x.hasAttribute('data-nboff');
    x.toggleAttribute('data-nboff', !!S.noBase);
    if (S.noBase) x.setAttribute('aria-disabled', 'true');
    else if (was && x.dataset.do === 'rauto') x.removeAttribute('aria-disabled'); // « Calculer » : rboundDraw (le niveau) vient de décider
  }
}
