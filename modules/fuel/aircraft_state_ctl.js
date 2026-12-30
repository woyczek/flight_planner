// V3 fuel — l'état de l'aéronef du vol À L'ÉCRAN (SOG-0992 ; l'ergonome, 30 déc. 2026) : sous l'aéronef choisi, où il est, ce qu'il a à bord et sa
// prochaine révision — la ligne de modules/aircraft/fleet_state_read.js (`sayHtml`, ses mots, sans les heures de vol) ; dessous, quand il n'est
// pas au départ du vol, « F-XQ34 est à LFXD, pas à LFXC, le départ du vol. » ; sous le curseur Emport, « à ajouter : 2 046 kg (640 kg à bord au
// 06-10) ». Le calcul propre au vol est aircraft_state.js (pur) ; rien n'est écrit, rien ne bloque.
//
// LA LECTURE : `stateOf` de Features — la flotte d'abord, les comptes rendus seulement si l'immatriculation est dans la flotte courante. Elle ne
// part que si le vol a une IMMATRICULATION (un type seul : aucune lecture), APRÈS le dessin du devis (after()), jamais devant lui, UNE fois par
// ouverture de l'écran et par immatriculation (un autre aéronef choisi : la sienne). Hors flotte, hors ligne, dépôt non lu, lecture qui échoue :
// pas de ligne, pas de message. Une réponse arrivée après un changement d'aéronef ou d'écran est jetée (alive).
// SEULEMENT CE QUE L'APPAREIL TIENT (heldCtx) : `stateOf` reçoit une couche de données dont la liste est `heldPaths` (les chemins tenus, jamais
// l'arbre du dépôt) et la lecture `read(…, { cached: true })` (la copie tenue, même ancienne ; jamais un accès au dépôt) — V3 Frame, c6e149a1d1.
// Choisir un aéronef ne fait donc descendre aucun compte rendu. Pour la même raison Carburant ne DÉCLARE pas cr/ ni airline/ dans ses lectures
// (meta.js) : un préfixe déclaré est descendu en entier par la passe de synchronisation. Ce que le poste tient vient des écrans qui les
// déclarent (Mes vols, Compte rendu, Flotte) : les données s'accumulent par l'usage. Une couche sans `heldPaths` : aucune lecture, pas de ligne.
//
// Monté par load_ctl.js (le bloc « Chargement » est redessiné après chaque devis et à chaque geste du curseur : c'est le moment des deux lignes ;
// module.js, à son plafond I65, n'y gagne aucune ligne). api = { S: () => la page, read(ctx, reg, { alive }) → { row, settings } | null (par
// défaut stateOf), wide: () => l'écran est large (par défaut 700 px et plus) }.
import * as AS from './aircraft_state.js';
import {
  stateOf,
  sayHtml,
  dayOf,
  LINE_STYLE
} from '../aircraft/fleet_state_read.js';

export const CSS = `${LINE_STYLE}
[data-module="fuel"] [data-acstate],[data-module="fuel"] [data-acaway]{margin:2px 0 0}
[data-module="fuel"] [data-acaway]{font-size:var(--sog-size-s)}
[data-module="fuel"] [data-acadd]{margin:2px 0 0;font-size:var(--sog-size-s);color:var(--sog-text)}`;

const PARTS = ['at', 'fuel', 'due']; // sans les heures de vol : inutiles pour préparer un vol
const up = v => String(v || '').trim().toUpperCase();

/** Le contexte de la page dont la couche de données ne sert que ce que l'appareil TIENT ; null quand la couche ne sait pas le dire. */
export function heldCtx(ctx) {
  const d = ctx?.data;
  if (typeof d?.heldPaths !== 'function' || typeof d?.read !== 'function') return null;
  return Object.create(ctx, {
    data: {
      value: {
        list: prefix => d.heldPaths(prefix),
        get: async path => (await d.read(path, {
          cached: true
        }))?.value ?? null
      }
    }
  });
}

export function createAcStateCtl({
  S: page,
  read = stateOf,
  wide = () => window.innerWidth >= 700
}) {
  const api = {
    S: page,
    read,
    wide
  };
  /** L'état lu pour l'aéronef du vol de la page, ou null (rien de lu, pas encore, ou un autre aéronef). */
  const gotOf = S => S?.acState && S.acState.reg === up(S.flight?.aircraft?.registration) ? S.acState.got : null;

  /** Une ligne sous `anchor` : créée, mise à jour sur place, ou retirée quand `html` est vide. */
  function line(S, attr, anchor, html, tag = 'div') {
    let el = S.body?.querySelector(`[${attr}]`);
    if (!html || !anchor) return void el?.remove();
    if (!el) {
      el = document.createElement(tag);
      el.setAttribute(attr, '');
    }
    if (el.previousElementSibling !== anchor) anchor.after(el);
    if (el.innerHTML !== html) el.innerHTML = html;
    return el;
  }

  /** Sous l'aéronef : la ligne d'état, puis la ligne « ailleurs ». */
  function draw() {
    const S = api.S(),
      got = gotOf(S),
      under = S?.body?.querySelector('[data-acline]');
    if (!under) return;
    const ctx = S.ctx,
      state = line(S, 'data-acstate', under, got ? sayHtml(ctx, got.row, {
        wide: api.wide(),
        parts: PARTS
      }) : ''),
      away = got ? AS.awaySaid({
        tt: ctx.t
      }, AS.awayOf(got.row, S.flight?.route?.dep)) : '';
    line(S, 'data-acaway', state || under, away ? globalThis.FrameEsc(away) : '');
  }

  /** Sous le curseur Emport : « à ajouter » pour l'emport que le curseur montre. r = { v, h } de load_ctl.draw (null : pas de bloc). */
  function drawAdd(r) {
    const S = api.S(),
      got = gotOf(S),
      host = S?.body?.querySelector('#fu-ldfuelsay'),
      a = got && r && S.C?.sheet ? AS.addOf({
        row: got.row,
        dep: S.flight?.route?.dep,
        carriedKg: r.v?.fuel?.valueKg,
        sheet: S.C.sheet,
        airline: got.settings
      }) : null,
      said = a ? AS.addSaid({
        tt: S.ctx.t,
        kgTxt: r.h.kgTxt,
        qty: x => Number(x).toLocaleString(r.h.lang, {
          maximumFractionDigits: 0
        })
      }, a, dayOf(a.onboard.date, api.wide())) : '';
    line(S, 'data-acadd', host?.lastElementChild?.hasAttribute('data-acadd') ? host.lastElementChild.previousElementSibling : host
      ?.lastElementChild, said ? globalThis.FrameEsc(said) : '', 'p');
  }

  /** Après le dessin du devis : les lignes de ce qui est déjà lu, et la lecture si elle n'est pas partie pour cet aéronef. */
  function after(r) {
    const S = api.S();
    if (!S?.body) return;
    const reg = up(S.flight?.aircraft?.registration);
    if (S.acState?.reg !== reg) {
      const mine = S.acState = {
          reg,
          got: null
        },
        alive = () => api.S() === S && S.acState === mine;
      const held = reg ? heldCtx(S.ctx) : null;
      if (held) Promise.resolve().then(() => api.read(held, reg, {
        alive
      })).then(got => {
        if (!alive() || !got?.row) return;
        mine.got = got;
        draw();
        drawAdd(S.loadView);
      }).catch(() => {}); // illisible : pas de ligne, pas de message
    }
    draw();
    drawAdd(r);
  }

  return {
    after,
    drawAdd
  };
}
