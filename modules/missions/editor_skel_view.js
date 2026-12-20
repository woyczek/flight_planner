// V3 missions — le squelette de « Créer une mission » dans l'atelier (SOG-0664) : le groupe « Squelette », premier des étapes d'une mission
// neuve et vide — la durée estimée, les équipes, le rendez-vous, le ravitaillement en vol, « Ce qui sera posé », « Poser le squelette » et
// « Passer » — et la note « Squelette posé. » avec son « Annuler ». Le calcul pur est dans skeleton.js ; le contrat dans EDITOR.md § 7
// duosexagies. Sorti de editor_view.js le 05/12 (cas I65 : le plafond de editor_view.js ne monte jamais).
//
// L'état de la séance (s.ed) : `step === 'skel'` (le groupe ouvert), `skel` (les réglages, SK.settingsOf), `skelGone` (« Passer » touché).
// Une retouche passe par les gestes de l'atelier, que editor_view.js donne : h = { doc(e), draw(s), state(), clear(e) } — le document
// de la séance, le dessin, l'état du module en cours, « Annuler le geste » vidé.
//
// API : STYLE (les règles du groupe, posées dans celles de l'atelier) ; durSelect(s, k, cur, attrs) → la liste de la durée estimée (le
//   Cadre et le squelette : la même) ; on(e, h, doc) → le squelette est offert ; html(s, h) → le groupe (une chaîne) ; input(s, ev, h) → un
//   réglage (data-k="edsk") ; act(s, b, h) → un geste du squelette (edskelpose, edskelpass) ; noteCheck(s, h) → la
//   note part à la première retouche (après chaque dessin et à chaque rafraîchissement) ; KEY et DOES : le champ (data-k) et
//   les gestes (data-do) que le groupe joue — la chaîne de l'atelier (VUES de editor_view.js) lui rend la main sur eux.
import * as ED from './editor.js';
import * as FV from './editor_flow_view.js'; // les mots du déroulé (flowT) : « Ce qui sera posé » les dit comme le déroulé les montrera
import * as SK from './skeleton.js';
import {
  EDTX
} from './editor_texts.js';
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition

const esc = globalThis.FrameEsc;

/** Le champ (data-k) des réglages du groupe, et les gestes (data-do) qu'il joue : l'atelier lui rend la main sur eux. */
export const KEY = 'edsk';
export const DOES = ['edskelpose', 'edskelpass'];

/** Les règles du groupe (la maquette du 04/12), posées dans le <style> de l'atelier. */
export const STYLE = `[data-module="missions"] .ms-skel{display:flex;flex-direction:column;gap:10px}
[data-module="missions"] .ms-skel>p{margin:0}
[data-module="missions"] .ms-skel .f-field{margin:0}
[data-module="missions"] .ms-skelradios{display:flex;flex-wrap:wrap;gap:0 18px}
[data-module="missions"] .ms-skelradios>label{display:inline-flex;align-items:center;gap:6px;min-height:var(--sog-touch, 44px);margin:0}
[data-module="missions"] .ms-skelsays{border-left:3px solid var(--sog-accent,#1a73e8);padding:2px 0 2px 10px}
[data-module="missions"] .ms-skelsays>p{margin:0 0 2px;font-weight:600}
[data-module="missions"] .ms-skelsays>ul{margin:0;padding-left:18px}
[data-module="missions"] .ms-skelbtns{display:flex;flex-wrap:wrap;gap:8px}`;

/** La liste de la durée estimée (le Cadre et le squelette : la même) — « Sans », puis les durées de la V2 (SK.DURATIONS) ; une valeur du
 *  fichier hors de la liste y reste, choisie (elle se lit, rien n'est réécrit tant que l'auteur n'y touche pas). */
export function durSelect(s, k, cur, attrs = '') {
  const v = String(cur ?? ''),
    list = ['', ...SK.DURATIONS.map(String)];
  if (v && !list.includes(v)) list.push(v);
  return `<select data-k="${k}"${attrs}>${list.map(x => `<option value="${x}"${x === v ? ' selected' : ''}>${esc(x ? SK.durText(+x) : s.tt(EDTX.skNone))}</option>`).join('')}</select>`;
}

/** Le squelette est offert à « Créer une mission » tant que la mission est VIDE (rien d'écrit : ni squelette, ni champ, ni modèle — le
 *  document est celui de l'ouverture) et que l'auteur ne l'a pas passé ; jamais à « Modifier », « Dupliquer », ni à un brouillon repris.
 *  Sans mémoire de séance : chaque « Créer une mission » le propose. */
export const on = (e, h, doc = h.doc(e)) => e?.mode === 'new' && !e.draftKey && !e.skelGone && !e.veil && ED.same(doc, e.start);
/** Les réglages du squelette de la séance (SK.settingsOf). */
const settings = e => e.skel ||= SK.settingsOf({});
/** Les mots de l'atelier pour skeleton.js (EDTX.sk…), dans la langue de l'écran. */
const words = s => (k, v) => s.tt(EDTX[k], v);

/** Les lignes de la séance avec le squelette des réglages posé (SK.pose) — l'atelier les prend à « Poser », l'aperçu les lit. */
function posed(s, e, h) {
  return SK.pose({
    cadre: e.cadre,
    places: e.places || ED.withEnds(ED.placesOf(h.doc(e))),
    doc: h.doc(e)
  }, settings(e), words(s));
}

/** « Ce qui sera posé » : une ligne par chose posée (SK.says : écrites par les écrivains du déroulé, telles que le déroulé les montrera). */
function says(s, e, h) {
  const p = posed(s, e, h),
    doc = h.doc({
      ...e,
      ...p
    }),
    lines = SK.says(doc, words(s), FV.flowT(s));
  return `<p>${esc(s.tt(EDTX.skSays))}</p><ul data-skellines>${lines.map(l => `<li>${esc(l)}</li>`).join('')}</ul>`;
}

/** Le groupe « Squelette », premier des étapes d'une mission neuve et vide (on) : la durée estimée, les équipes, le rendez-vous, le
 *  ravitaillement en vol, « Ce qui sera posé », « Poser le squelette » et « Passer ». */
export function html(s, h) {
  const e = s.ed;
  if (!on(e, h)) {
    if (e.step === 'skel') e.step = 'cadre'; // la mission n'est plus vide (un modèle posé) : le groupe part, le Cadre s'ouvre
    return '';
  }
  const v = settings(e),
    open = e.step === 'skel',
    radio = (f, on) => `<span class="ms-skelradios" role="radiogroup">${[[0, EDTX.skNone], [1, EDTX.skWith]].map(([x, l]) => `<label><input type="radio" name="edsk-${f}" data-k="edsk" data-f="${f}" value="${x}"${!!x === on ? ' checked' : ''}><span>${esc(s.tt(l))}</span></label>`).join('')}</span>`,
    body = `<div class="ms-atbody ms-skel" data-skel>
    <p class="f-muted">${esc(s.tt(EDTX.skIntro))}</p>
    <label class="f-field"><span>${esc(s.tt(EDTX.skDuration))}</span>${durSelect(s, 'edsk', v.dur ? String(v.dur) : '', ' data-f="dur"')}</label>
    <label class="f-field"><span>${esc(s.tt(EDTX.skTeams))}</span><select data-k="edsk" data-f="teams">${Array.from({ length: SK.TEAMS[1] }, (_, i) => i + 1).map(n => `<option value="${n}"${n === v.teams ? ' selected' : ''}>${n}</option>`).join('')}</select></label>
    <div class="f-field" role="group" aria-label="${esc(s.tt(EDTX.skRdvLabel))}"><span>${esc(s.tt(EDTX.skRdvLabel))}</span>${radio('rdv', v.rdv)}</div>
    <div class="f-field" role="group" aria-label="${esc(s.tt(EDTX.skAarLabel))}"><span>${esc(s.tt(EDTX.skAarLabel))}</span>${radio('aar', v.aar)}</div>
    <div class="ms-skelsays" data-skelsays aria-live="polite">${says(s, e, h)}</div>
    <div class="ms-skelbtns"><button type="button" class="primary" data-do="edskelpose">${esc(s.tt(EDTX.skPose))}</button><button type="button" data-do="edskelpass">${esc(s.tt(EDTX.skPass))}</button></div></div>`;
  return `<div class="ms-atgrp" data-grp="skel" data-open="${open ? '1' : ''}"><button type="button" class="ms-atsum" data-do="edstep" data-step="skel" aria-expanded="${open}"${open ? ' aria-current="step"' : ''}><span class="ms-stepmark" data-kind="ok" aria-hidden="true"></span><b>${esc(s.tt(EDTX.skStep))}</b><span class="ms-atline f-muted">${esc(s.tt(EDTX.skLine))}</span></button>${open ? body : ''}</div>`;
}

/** Un réglage du squelette (data-k="edsk") — « Ce qui sera posé » suit, rien d'autre n'est redessiné. */
export function input(s, ev, h) {
  const e = s.ed;
  if (ev.type !== 'change' || !on(e, h)) return;
  const f = ev.target.dataset.f,
    v = settings(e),
    x = ev.target.value;
  if (!['dur', 'teams', 'rdv', 'aar'].includes(f)) return;
  e.skel = SK.settingsOf({
    ...v,
    [f]: f === 'rdv' || f === 'aar' ? x === '1' : Number(x)
  });
  const box = s.el.querySelector('[data-skelsays]');
  if (box) box.innerHTML = says(s, e, h);
}

/** Les gestes du groupe (edClick : data-do « edskelpose » ou « edskelpass ») : « Poser le squelette » (pose) et « Passer » (rien n'est
 *  posé ; le groupe part, le Cadre s'ouvre). */
export function act(s, b, h) {
  if (b.dataset.do === 'edskelpose') return pose(s, h);
  s.ed.skelGone = true;
  s.ed.step = 'cadre';
  return h.draw(s);
}

/** « Poser le squelette » — les lignes de la séance prennent le squelette (rien n'est écrit dans un fichier : « Enregistrer » reste le seul
 *  geste d'écriture) ; le déroulé s'ouvre ; la note « Squelette posé. » porte « Annuler », qui défait TOUT le squelette (undo). */
function pose(s, h) {
  const e = s.ed;
  if (!on(e, h)) return h.draw(s);
  const prev = structuredClone({
      cadre: e.cadre,
      teams: e.teams ?? null,
      places: e.places ?? null,
      route: e.route ?? null,
      flow: e.flow ?? null,
      flowSel: e.flowSel ?? -1
    }),
    p = posed(s, e, h);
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
  h.clear(e);
  const done = h.doc(e);
  NOTE = null;
  h.draw(s);
  NOTE = {
    s,
    e,
    posed: done
  };
  s.ctx.notify?.(s.tt(EDTX.skPosed), 'ok', {
    key: 'missions-skeleton',
    ms: 10000,
    action: {
      label: s.tt(EDTX.dwUndo),
      run: () => undo(s, e, prev, done, h)
    }
  });
  return s.el.querySelector('[data-steps] [aria-current]')?.scrollIntoView?.({
    block: 'nearest'
  });
}

/** « Annuler » de la note « Squelette posé. » : la mission redevient vide et le groupe revient, ouvert. Rien si l'atelier a changé (une
 *  autre mission, l'atelier fermé) ou si la mission n'est plus celle que le squelette a posée (une retouche depuis est à l'auteur). */
function undo(s, e, prev, done, h) {
  NOTE = null;
  if (h.state() !== s || s.ed !== e || !ED.same(h.doc(e), done)) return;
  Object.assign(e, structuredClone(prev), {
    step: 'skel',
    skelGone: false
  });
  for (const k of ['teams', 'places', 'flow'])
    if (e[k] === null) delete e[k];
  e.route = prev.route;
  h.clear(e);
  h.draw(s);
}

/** La note « Squelette posé. » en vie — { s, e, posed } ; null sans note. */
let NOTE = null;

/** (l'ergonome, 05/12) « Annuler » ne refuse jamais en silence — la note part dès que la mission n'est plus celle que le squelette a posée
 *  (la première retouche), ou que l'atelier a changé ou s'est fermé. Appelé à chaque rafraîchissement et après chaque dessin. */
export function noteCheck(s, h) {
  const n = NOTE;
  if (!n || (s && h.state() === n.s && n.s.ed === n.e && ED.same(h.doc(n.e), n.posed))) return;
  NOTE = null;
  n.s.ctx.dismissNote?.('missions-skeleton');
}
