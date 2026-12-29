// V3 fuel — « base absente » (les bêta-testeurs, l'ergonome, 14 déc. 2026) : la phrase et le geste d'AeroDB (baseAbsent), les mêmes que Données, en tête de la première étape du devis.
// Les mots du bloc sont ceux d'AeroDB ; ici seulement la ligne de l'étape Route (TX.line). Rien tant qu'une base de ce cycle existe. Rend la réponse d'AeroDB SEULEMENT quand aucune base n'existe (null : une base existe, même ancienne), que Carburant garde (S.noBase).
// Le bloc complet (21 déc. 2026, accord écrit de Features, l'ergonome) : `baseAbsent({ home })` (home = le terrain habituel de l'Identité) répond aussi pour une base ANCIENNE ou incomplète ;
// les états « périmée » et « absente » (avec ou sans terrain habituel) sont dessinés par `AeroDBBaseAbsent.paint` (mise à jour, avancement, arrêt, sources à la main) ; « en ligne » (aucun lanceur), par la phrase et le geste.
// Sous le bouton d'un état SANS base, la ligne « Vous rejoignez une compagnie ? Commencez ici » de la carte d'accueil (l'ergonome, 15 déc. 2026, lot B : elle est sur la maquette validée) :
// texte et geste de l'aide (ctx.help.joinLink, rendus tout de suite ou une fois l'aide chargée), posés tels quels, une fois ; jamais sous une base périmée.
/** La ligne de l'étape Route sans base (l'ergonome, 23 déc. 2026 : UNE cause à l'écran, le bloc de la base ; sous lui, ce que devient le vol). */
import {
  setLine
} from './plan_lines.js';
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
  return ask(ctx).then(a => {
    const box = a && body?.querySelector('[data-nobase]');
    if (box) {
      const f = box.querySelector('.f-card') || box.appendChild(Object.assign(document.createElement('div'), {
        className: 'f-card'
      }));
      // « absente » aussi SANS terrain habituel (sa phrase et son lien « Indiquer mon terrain habituel ») : le bloc suit le travail qu'un autre a lancé, le besoin du vol
      // ou le terrain habituel (K2472), « en construction… » et « Arrêter », et revient à ce dessin si ce travail échoue (l'ergonome, 29 déc. 2026, Q1 et Q3 ; K3305, K3306)
      if (a.state === 'stale' || a.state === 'absent') window.AeroDBBaseAbsent.paint(f, a, {
        tt,
        esc,
        api: ctx.aerodb.api || ctx.aerodb,
        launcher: ctx.launcher
      });
      else f.innerHTML = `<p>${esc(tt(a.text))}</p>${a.action ? `<p><a class="f-btn primary" href="${esc(tt(a.action.href))}"${a.action.newTab ? ' target="_blank" rel="noopener"' : ''}>${esc(tt(a.action.label))}</a></p>` : ''}`;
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
