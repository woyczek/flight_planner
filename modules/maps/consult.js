// V3 maps — la procédure CONSULTÉE d'un terrain où rien ne s'écrit dans le vol (l'utilisateur, 15/12 : « on ne peut pas lire les procédures
// d'approche, ni le sol, si ce n'est pas un AD de la route, ou un AD de dégagement ? corriger. » ; l'ergonome, 15/12 : la voie (A)). Le volet de
// choose.js, en consultation (son paramètre `consult` : 'off' hors du vol, 'altn' le dégagement), en montre UNE ; à « Terminer » elle reste
// dessinée, du trait d'une candidate cochée du volet (strokeTrace, le même peintre), sous la bannière « Consultation : {terrain} · {procédure} —
// {rôle} ». Le ✕ de la bannière la retire, désépingler ou fermer la fiche du terrain aussi ; une nouvelle consultation remplace l'ancienne (une
// seule à la fois, tous terrains confondus). Elle n'entre dans aucun calcul (carburant, coupe, temps) : elle vit dans S.consult seul, jamais dans
// le vol ni dans S.procs, et n'est rendue à personne.

import {
  S,
  tt,
  esc,
  onMission
} from './state.js';
import {
  TX
} from './texts.js';
import {
  schedule
} from './draw.js';
import {
  strokeTrace
} from './choose.js';
import {
  refreshAdCard
} from './vfr.js';

/** Pose la procédure consultée v ({ icao, role, name, n, lines: [{ pts: [{ lat, lon }], dash }] }) ou plus rien (null). */
export function consultSet(v) {
  if (!S) return;
  S.consult = v || null;
  consultChip();
  schedule();
}
/** Retire la procédure consultée ; refresh : la fiche épinglée le redit (« aucune affichée » : le ✕ de la bannière, la fiche reste ouverte). */
export function consultClear(refresh = false) {
  if (!S?.consult) return;
  consultSet(null);
  if (refresh) refreshAdCard();
}
/** La procédure consultée de ce terrain, ou null. */
export const consultOf = icao => S?.consult && S.consult.icao === String(icao || '').toUpperCase() ? S.consult : null;

/** Le dessin de la procédure consultée (rien pendant le choix sur la carte ni sur une carte de mission) : { paint(c) } ou null. Sa teinte est
 *  celle de son numéro dans le volet (les huit jetons --sog-proc-1…8). */
export function consultLayout(toC) {
  const K = S?.consult;
  if (!K || S.choose || onMission()) return null;
  return {
    paint(c) {
      const P = MapsRender.palette(!!S.theme?.dark),
        col = P.procHues[(K.n - 1) % P.procHues.length];
      c.save();
      c.lineJoin = 'round';
      c.lineCap = 'round';
      for (const l of K.lines)
        if (l.pts.length > 1) strokeTrace(c, l.pts.map(p => toC(p.lat, p.lon)), {
          halo: 6,
          col,
          width: 3.5,
          dash: !!l.dash
        });
      c.setLineDash([]);
      c.globalAlpha = 1;
      c.restore();
      K.drawn = (K.drawn || 0) + 1;
    }
  };
}

/** La bannière de la procédure consultée, en haut de la carte (la forme de celle de la carte posée, chart_overlay.js : sous elle quand les deux
 *  sont là) : « Consultation : LFXQ · ILS 27 — hors de votre vol », et ✕ qui la retire. Retirée sans consultation ou pendant le choix. */
export function consultChip() {
  const box = S?.box;
  if (!box) return;
  let el = box.querySelector(':scope > .mp-cs-chip');
  const K = S.consult;
  if (!K || S.choose) {
    el?.remove();
    return;
  }
  if (!el) {
    el = document.createElement('div');
    el.className = 'mp-cs-chip';
    el.addEventListener('click', e => {
      if (e.target.closest('[data-cs-off]')) consultClear(true);
    });
    box.append(el);
  }
  const text = tt(TX.csBanner, {
      ad: K.icao,
      p: K.name,
      role: tt(K.role === 'altn' ? TX.csAltn : TX.csOff)
    }),
    html = `<span class="mp-lay-c"><span class="mp-cs-t">${esc(text)}</span></span><button type="button" data-cs-off aria-label="${esc(tt(TX.csRemove))}">×</button>`;
  if (el.dataset.html !== html) {
    el.dataset.html = html;
    el.innerHTML = html;
  }
  const lay = box.querySelector(':scope > .mp-lay-chip'),
    top = lay ? `${lay.offsetTop + lay.offsetHeight + 6}px` : '';
  if (el.style.top !== top) el.style.top = top;
}
