// V3 maps — le plan de navigation, une vue de la feuille de la Carte (SOG-0928 ; maquette 6 validée par l'utilisateur le 13 déc. 2026, « bon pour moi ») : une ligne par
// tronçon du chemin volé, coupée au TOC et au TOD, d'abord ce qu'on tient — le cap magnétique, la Vi, le temps du tronçon —, puis, en second,
// la route vraie et magnétique, les vitesses vraie et sol, le cumul (une ligne dessous sur un téléphone, des colonnes à droite quand la feuille
// est large). La Carte ne calcule RIEN : tout est lu dans le plan que Carburant écrit dans le vol (quote.nav, modules/fuel/nav_plan.js) ; sans
// lui, rien n'est dessiné. Blocs du cadre seulement : le tableau .f-table, les lignes typées (frame/lib/typed_lines.js), la légende .f-dl.
// Sa place (l'ergonome, 13 déc. 2026, D86) : une VUE de la feuille, la quatrième puce à côté du profil et de la météo, le même mécanisme
// de bascule (keep.view, le temps de la page) ; le plan a tout le corps, rien ne défile dans la feuille qui se tire ; le titre est celui
// de la feuille.
//
// Sans vitesse vraie lue (l'ergonome, 14 déc. 2026) : le plan garde ses tronçons, la distance et la route ; cap, Vi et temps « — » ; la cause est
// dite UNE fois en tête, par la phrase commune de Carburant (modules/fuel/sheet_gaps.js sayRaw, depuis nav.missing), avec « Compléter la fiche ».
//
// API :
//   navHtml(nav, t, { gapSaid, mora }) → le HTML du plan (t : la traduction d'une ligne [fr, en, de, es] du module) ; '' sans ligne ; gapSaid : le
//     suivi déplié dit déjà la cause d'un vol sans temps (S.followGap) : la tête ne la répète pas ; mora : la MORA de chaque ligne (navMora d'auto_limits.js,
//     « 2 500 », « ≥ 8 350 », null) — la dernière colonne « MORA ft », et « MORA … ft » dans la ligne du dessous sur un téléphone (l'ergonome, 29 déc. 2026).
//   canNav() : vrai si le vol de la Carte a un plan (S.route.flight.quote.nav) ; showNav() : la vue « Plan de navigation » de la feuille.
import {
  typedLines
} from '../../frame/lib/typed_lines.js';
import {
  S,
  tt,
  esc,
  level
} from './state.js';
import {
  TX
} from './texts.js';
import {
  withClosed
} from './nature.js'; // « fermé » à côté du code d'un terrain fermé (l'ergonome, 24 déc. 2026)
import {
  openData
} from './sheet_view.js';
import * as SG from '../fuel/sheet_gaps.js'; // la phrase commune d'une fiche incomplète (Carburant)
import {
  routeLegsMoraFt,
  navMora
} from '../fuel/auto_limits.js'; // la MORA des tronçons : la lecture et la règle du brief de Carburant, jamais une seconde

/** Un cap ou une route en trois chiffres (« 007° ») ; « — » sans valeur. */
const deg = x => x == null || !Number.isFinite(+x) ? '—' : `${String(((Math.round(+x) % 360) + 360) % 360 || 360).padStart(3, '0')}°`,
  /** Des minutes entières en H:MM ; « — » sans temps (la vitesse vraie manque). */
  hmn = m => m == null || !Number.isFinite(+m) ? '—' : `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`,
  kt = v => v == null ? '—' : `${v} kt`,
  /** D'où vient la vitesse qui a fait le temps, quand la Vi manque. */
  SRC = {
    default: TX.navSrcDefault,
    sheetTas: TX.navSrcSheet,
    model: TX.navSrcModel
  };

/** Le HTML du plan (voir l'en-tête). */
export function navHtml(nav, t, {
  gapSaid = false,
  mora = []
} = {}) {
  const rows = Array.isArray(nav?.rows) ? nav.rows : [];
  if (!rows.length) return '';
  // la vitesse vraie manque (sheet_gaps.js) : la phrase commune, une réserve en tête, « Compléter la fiche » au bout ; la ligne du vent
  // inconnu ne se dit pas (elle parle d'une vitesse sol égale à la vitesse vraie, qu'il n'y a pas)
  const gap = SG.sayRaw('time', nav.missing, t, SG.editLink),
    mag = !!nav.magKnown,
    // sans vitesse, le cap n'est pas calculé : là où les colonnes de droite (Rv, Rm) ne sont PAS à l'écran (sous 600 px), la route (vraie, ou
    // magnétique quand la déclinaison est connue) prend sa colonne — à 390 la ligne garde une valeur vraie ; là où elles le sont, la colonne
    // reste le cap, ses tirets et son en-tête : une colonne ne change de sens que si l'information n'a pas d'autre place (l'ergonome, 14/12)
    noSpeed = !!gap || rows.every(r => r.tasKt == null && r.gsKt == null),
    head = [gap && !gapSaid && {
      kind: 'reserve',
      text: gap.main,
      attrs: {
        'data-navgap': true
      },
      gesture: {
        label: gap.link.label,
        href: gap.link.href,
        attrs: {
          'data-sheetgap': 'fill'
        }
      }
    }, gap ? null : nav.windKnown ? {
      kind: 'fact',
      text: t(TX.navFact)
    } : {
      kind: 'reserve',
      text: t(TX.navNoWind)
    }, !nav.windKnown && !gap && {
      kind: 'fact',
      text: t(TX.navViFact)
    }, !mag && {
      kind: 'reserve',
      text: t(TX.navNoMag)
    }].filter(Boolean),
    said = new Set(), // la raison d'une Vi absente, dite une fois par phase
    body = rows.map((r, i) => {
      // le TOC et le TOD : leur niveau sur la ligne de leur nom (« TOC · FL270 »), écrit par level(), celle du titre de la feuille et du
      // profil — le niveau s'écrit une seule fois par écran, d'une seule façon (l'ergonome, 14 déc. 2026)
      const name = r.kind === 'point' ? `<span class="mp-nav-pt">${esc(withClosed(r.to))}</span>` :
        `<span class="f-muted mp-nav-mark">${esc(r.ft != null ? `${r.to} · ${level(r.ft)}` : r.to)}</span>`,
        cap = mag ? r.headingMagDeg : r.headingTrueDeg,
        capCell = noSpeed ? `<span class="mp-nav-narrow">${deg(mag ? r.magDeg : r.trueDeg)}</span><span class="mp-nav-wide">${deg(cap)}</span>` : deg(cap),
        why = r.iasKt == null && r.iasWhy && !said.has(r.phase) ? (said.add(r.phase), t(r.phase === 'climb' ? TX.navWhyClimb : TX
          .navWhyDescent, {
            v: r.tasKt ?? '—',
            src: t(SRC[r.iasWhy] || TX.navSrcDefault)
          })) : '',
        sub = [`${t(TX.navRv)} ${deg(r.trueDeg)}`, `${t(TX.navRm)} ${deg(r.magDeg)}`, `${t(TX.navVv)} ${kt(r.tasKt)}`, `${t(TX.navVs)} ${kt(r.gsKt)}`,
          `${t(TX.navCum)} ${hmn(r.cum)}`, mora[i] && t(TX.mora, {
            h: `${mora[i]} ft`
          }).replace(/ /g, '\u00a0') // « MORA ≥ 8 350 ft » ne se coupe pas : « ft » jamais seul à la ligne
        ].filter(Boolean).join(' · ');
      return `<tr class="mp-nav-main" data-nav="${esc(r.kind)}"><td>${name}</td><td class="f-num mp-nav-big">${capCell}</td><td class="f-num mp-nav-big">${r.iasKt == null ? '<span class="f-muted">—</span>' : kt(r.iasKt)}</td><td class="f-num mp-nav-big">${hmn(r.min)}</td>` +
        `<td class="f-num mp-nw">${deg(r.trueDeg)}</td><td class="f-num mp-nw">${deg(r.magDeg)}</td><td class="f-num mp-nw">${kt(r.tasKt)}</td><td class="f-num mp-nw">${kt(r.gsKt)}</td><td class="f-num mp-nw">${hmn(r.cum)}</td><td class="f-num mp-nw" data-navmora>${esc(mora[i] ?? '—')}</td></tr>` +
        (why ? `<tr class="mp-nav-why"><td colspan="10">${typedLines([{ kind: 'reserve', text: why }], { t })}</td></tr>` : '') +
        `<tr class="mp-nav-sub"><td colspan="10" class="f-muted">${esc(sub)}</td></tr>`;
    }).join('');
  // l'ergonome, 14 déc. 2026 : les valeurs d'abord — les réserves (vent, déclinaison inconnus) au-dessus du tableau, la ligne de fait
  // dessous, avant la légende, à toutes les largeurs (une seule disposition)
  // l'ergonome, 14 déc. 2026 : le vent connu corrige le cap, mais l'horaire du devis ne l'applique qu'en croisière — en montée et en
  // descente il ne change ni les temps ni la vitesse sol ; une réserve le dit, sous le tableau, la première des lignes du dessous (au-dessus
  // ne restent que les réserves qui changent la lecture du cap). La fiche du vent en montée et en descente la retirera.
  const above = head.filter(l => l.kind === 'reserve'),
    below = (nav.windKnown ? [{
      kind: 'reserve',
      text: t(TX.navPhaseWind)
    }] : []).concat(head.filter(l => l.kind !== 'reserve'));
  return `${typedLines(above, { t })}` +
    `<table class="f-table mp-nav-table"><thead><tr><th>${esc(t(TX.navTo))}</th><th class="f-num">${noSpeed ? `<span class="mp-nav-narrow">${esc(t(mag ? TX.navRm : TX.navRv))}</span><span class="mp-nav-wide">${esc(t(mag ? TX.navCapMag : TX.navCapTrue))}</span>` : esc(t(mag ? TX.navCapMag : TX.navCapTrue))}</th><th class="f-num">${esc(t(TX.navVi))}</th><th class="f-num">${esc(t(TX.navTime))}</th>` +
    `<th class="f-num mp-nw">${esc(t(TX.navRv))}</th><th class="f-num mp-nw">${esc(t(TX.navRm))}</th><th class="f-num mp-nw">${esc(t(TX.navVv))}</th><th class="f-num mp-nw">${esc(t(TX.navVs))}</th><th class="f-num mp-nw">${esc(t(TX.navCum))}</th><th class="f-num mp-nw">${esc(t(TX.navMoraCol))}</th></tr></thead>` +
    `<tbody>${body}<tr class="mp-nav-total"><td>${esc(t(TX.navTotal))}</td><td></td><td></td><td class="f-num mp-nav-big">${hmn(rows.at(-1).cum)}</td><td class="mp-nw" colspan="6"></td></tr></tbody></table>` +
    `${typedLines(below, { t })}` +
    `<dl class="f-dl mp-nav-legend"><dt>${esc(t(TX.navVi))}</dt><dd>${esc(t(TX.navLgVi))}</dd><dt>${esc(t(TX.navRv))} · ${esc(t(TX.navRm))}</dt><dd>${esc(t(TX.navLgR))}</dd>` +
    `<dt>${esc(t(TX.navVv))} · ${esc(t(TX.navVs))}</dt><dd>${esc(t(TX.navLgV))}</dd></dl>`;
}

/** Le plan du vol de la Carte, écrit par Carburant. */
const planOf = () => S?.route?.flight?.quote?.nav;
/** Vrai si le vol de la Carte a un plan : sa puce est active (désactivée sans lui, jamais retirée). */
export const canNav = () => Array.isArray(planOf()?.rows) && planOf().rows.length > 0;
/** La MORA des tronçons du vol (auto_limits.js routeLegsMoraFt : la base locale, aucun réseau), lue UNE fois par route ; null tant qu'elle n'est pas lue, puis la
 *  vue ouverte se redessine. Les points sont ceux du vol que Carburant écrit, ceux du brief (la même colonne, la même règle, navMora). */
function legsMora() {
  const me = S,
    pts = (S.route?.flight?.route?.points || []).filter(p => Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon)),
    k = pts.map(p => `${p.id || ''}@${(+p.lat).toFixed(3)},${(+p.lon).toFixed(3)}`).join(';'),
    db = S.ctx?.aerodb;
  if (S.navMora?.key === k) return S.navMora.v;
  S.navMora = {
    key: k,
    v: null
  };
  if (pts.length >= 2 && db?.mora) routeLegsMoraFt(pts, (lat, lon) => db.mora(lat, lon)).then(v => {
    if (S !== me || S.navMora?.key !== k) return;
    S.navMora.v = v;
    if (S.dpanel === 'nav' && S.dkey === 'nav') showNav();
  }, e => console.warn('maps: the MORA of the legs could not be read', e));
  return null;
}
/** La vue « Plan de navigation » de la feuille (voir l'en-tête) : openData la réécrit seulement quand le plan change. */
export function showNav() {
  S.navRedraw = showNav; // le suivi redessine la vue ouverte quand il se met à dire (ou cesse de dire) la cause
  openData('nav', 'nav', tt(TX.navTitle), () => {
    const nav = planOf();
    return `<div class="mp-nav">${navHtml(nav, (row, v) => tt(row, v), {
      gapSaid: !!S.followGap,
      mora: navMora(Array.isArray(nav?.rows) ? nav.rows : [], legsMora(), {
        lang: S.ctx.lang()
      })
    })}</div>`;
  }, tt(TX.navTitle));
}
