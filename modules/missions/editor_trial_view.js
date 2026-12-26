// V3 missions — l'essai des clés dans l'atelier (SOG-0444, lot P4) : le volet « Essayer les clés », qui prend la place de la fiche à côté
// de la carte — le temps au curseur, l'altitude et la vitesse de l'avion de l'essai, « le pilote dit Objet en vue », le journal,
// « Ouvrir à la main », « Recommencer », « Fermer l'essai ». Le calcul pur est dans editor_trial.js ; rien n'est écrit dans la mission.
// Sorti de editor_view.js le 26/12 (D4, bloc 19 du tableau validé par l'ergonome le 20/12 ; cas I65 : le plafond ne monte jamais).
//
// L'état de la séance (s.ed) : `trial` ({ on, min, max, speed, alt, declares, hands, puts, putting }), ou null quand l'essai est fermé.
// Les gestes de l'atelier viennent de editor_view.js (GESTES, le `h` de toutes ses vues sorties) : doc(e), draw(s), refresh(s),
// mapShow(s) et located(s, doc), la mission située par la base comme la carte la dessine (SOG-0625).
//
// API : KEY et DOES, le champ (data-k) et les gestes (data-do) du volet — la chaîne de l'atelier (VUES) lui rend la main sur eux ;
//   input(s, ev, h) → une saisie du volet ; act(s, b, h) → un geste du volet ; run(s, doc, h) → l'essai en cours, ou null ;
//   html(s, run) → le volet (une chaîne) ; lines(s, run) → le journal, en phrases ; at(s, min) → « H + 6 min » ;
//   stateOf(s, d) → ce que l'essai dit d'un tiroir (« ouvert à H + 6 min », « fermé »).
import * as MS from '../../frame/lib/mission.js';
import * as TR from './editor_trial.js';
import {
  EDTX
} from './editor_texts.js';
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition

const esc = globalThis.FrameEsc;

/** Le champ (data-k) des saisies du volet, et les gestes (data-do) qu'il joue : l'atelier lui rend la main sur eux. */
export const KEY = 'edtr';
export const DOES = ['edtrial', 'edtrialoff', 'edtrreset', 'edtrput', 'edtrhand'];

/** Un nombre saisi dans un champ de l'essai, ou undefined (l'essai prend alors sa valeur par défaut : une altitude inconnue). */
const trNum = v => /^\s*-?\d+(\.\d+)?\s*$/.test(String(v ?? '')) ? +v : undefined;

/** L'essai des clés en cours (SOG-0444, lot P4), calculé par editor_trial.js sur le document de la séance LU par le lecteur ; null
 *  quand l'essai est fermé. Rien n'est écrit dans la mission. */
function edTrialRun(s, doc, h) {
  const t = s.ed.trial;
  if (!t?.on) return null;
  // SOG-0625 : l'essai part du terrain de départ — la mission située par la base comme la carte (edLocated) ; un code que la base lit ENCORE n'est pas « inconnu » :
  // l'essai attend (why « wait », aucune phrase) et la réponse de la base (adPosOf) redessine ; inconnu, « Pas d'essai : … » (editor_trial.js)
  const {
    m,
    reading
  } = h.located(s, doc), run = TR.trialRun(m, {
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
function edTrialInput(s, ev, h) {
  const t = s.ed.trial,
    el = ev.target,
    f = el.dataset.f;
  if (!t?.on) return;
  if (f === 'min') t.min = Math.min(t.max, Math.max(0, Number.isFinite(+el.value) ? +el.value : 0));
  else if (f === 'alt' || f === 'speed') t[f] = String(el.value).slice(0, 6);
  else if (f === 'declares' && el.type === 'checkbox') t.declares = el.checked === true;
  return h.refresh(s);
}

/** Un geste du volet de l'essai (DOES) : ouvrir, fermer, recommencer, placer l'avion, ouvrir à la main. */
export function act(s, b, h) {
  switch (b.dataset.do) {
    case 'edtrial': { // « Essayer les clés » : le volet de l'essai prend la place de la fiche ; rien n'est écrit dans la mission
      const e = s.ed,
        m = h.located(s, h.doc(e)).m, // le départ et l'arrivée situés par la base, comme la carte et l'essai (SOG-0625)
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
      return h.draw(s);
    }
    case 'edtrialoff':
      s.ed.trial = null;
      return h.draw(s);
    case 'edtrreset':
      if (s.ed.trial) Object.assign(s.ed.trial, {
        min: 0,
        hands: {},
        puts: [], // « Recommencer » oublie aussi les poses de l'avion
        putting: false
      });
      return h.draw(s);
    case 'edtrput': // « Placer l'avion ici » : pris en main sur place (repris, il est lâché) ; le toucher suivant de la carte pose l'avion
      if (!s.ed.trial?.on) return;
      s.ed.trial.putting = !s.ed.trial.putting;
      return h.mapShow(s);
    case 'edtrhand': { // « Ouvrir à la main » : le premier tiroir encore fermé, à la minute du curseur (le geste du pilote, dans l'essai)
      const e = s.ed,
        run = edTrialRun(s, h.doc(e), h),
        d = run?.ok ? run.drawers.find(x => !x.open) : null;
      if (d && MS.DRAWER_IDS.includes(d.id)) e.trial.hands = {
        ...e.trial.hands,
        [d.id]: e.trial.min
      };
      return h.draw(s);
    }
  }
  return false;
}

export {
  edTrialRun as run,
  edTrialHtml as html,
  edTrialLines as lines,
  edTrialInput as input,
  trAt as at,
  trState as stateOf
};
