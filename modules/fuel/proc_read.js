// V3 fuel — la lecture des procédures d'un terrain à la demande (aerodb.fetchProcedures), UN bloc partagé par Carburant (procedures.js : la ligne du
// terrain, « Relire », le dégagement) et la Carte (la fiche d'un terrain orange, SOG-0948 : « si on n'a aucun chemin pour les lire, on ne risque pas de
// le faire », l'utilisateur, 18 déc. 2026). Mêmes mots, mêmes états, mêmes refus des deux côtés : une seule lecture à la fois sur l'appareil (`reading`,
// hors de toute instance : elle survit au démontage, sa fin est dite quand même), son bouton occupé partout où il est dessiné.
import {
  TX
} from './procedures_texts.js';
// SOG-0825 : le motif d'un refus de la porte EAD et la fin d'une suspension (avec Données)
import * as EAD from '../../frame/lib/ead_reasons.js';
import {
  faultWords
} from '../../frame/lib/fault_text.js'; // alpha 7 : la phrase d'une faute du lanceur

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);

/** Lecture de procédures à la demande en cours, hors de l'instance : elle survit au démontage (le travail du poste continue, sa
 *  fin est dite quand même) ; { icao, text (texte du bouton, avancement compris) }. */
let reading = null;
/** Les terrains dont le site de l'éditeur a refusé la lecture (4xx) depuis le chargement de la page : { t (le traducteur du moment, la langue se lit au dessin), r (le code) }. */
const refused = new Map();
/** B2 (b) : le site de l'éditeur a-t-il refusé ce terrain depuis le chargement ? (la Carte ne relit pas d'elle-même un terrain refusé, décision 43) */
export const wasRefused = icao => refused.has(icao);
/** La lecture en cours, ou null. */
export const procReading = () => reading;

/** Ce que l'appareil peut faire d'une lecture : 'ok' (un lanceur sur ce poste), 'paired' (appairé : la lecture se fait sur le poste), 'none' (pas de
 *  lanceur). La même règle qu'aerodb (canRead) ; lu à chaque appel. */
export function launcherState(ctx) {
  try {
    const i = ctx?.launcher?.info?.();
    if (typeof ctx?.launcher?.job !== 'function' || !i) return 'none';
    return i.lan ? 'paired' : 'ok';
  } catch {
    return 'none';
  }
}

/** Le bouton de lecture d'un terrain (data-do procfetch : un seul chemin, readProcedures) ; occupé tant que la lecture de ce terrain est en cours. */
export function readButtonHtml(icao, text, again = false, cls = 'fu-linkbtn') {
  const ref = refused.get(icao);
  // le site a refusé (4xx) : jamais de « Réessayer » ; la phrase, avec son code, prend la place du bouton jusqu'à la page suivante (le lanceur garde le refus pour le terrain et le cycle)
  if (ref) return `<span class="f-muted" data-proc-refused="${esc(icao)}">${esc(ref.t(TX.procReasons['site-refused'], {
    icao,
    r: ref.r
  }))}</span>`;
  const busy = reading?.icao === icao;
  return `<button type="button" class="${esc(cls)}" data-do="procfetch"${again ? ' data-again="1"' : ''} data-icao="${esc(icao)}"${busy ? ' disabled aria-busy="true"' : ''}>${esc(busy ? reading.text : text)}</button>`;
}

/** SOG-0948 : ce qu'un écran hors de Carburant offre pour lire les procédures d'un terrain (la fiche d'un terrain de la Carte) : le bouton « Lire les procédures de
 *  {icao} » quand ce poste a un lanceur ; sans lanceur (ou appairé), pas de bouton, la phrase de Carburant pour ce cas ; '' sans aerodb.fetchProcedures. */
export function readOfferHtml(ctx, icao, cls = 'f-btn') {
  if (typeof ctx?.aerodb?.fetchProcedures !== 'function') return '';
  const st = launcherState(ctx);
  if (st !== 'ok') return `<p class="f-muted" data-proc-read="${st}">${esc(ctx.t(TX.procReasons[st === 'paired' ? 'paired' : 'no-launcher'], {
    icao
  }))}</p>`;
  return readButtonHtml(icao, ctx.t(TX.procRead, {
    icao
  }), false, cls);
}

/** La VAC de ce terrain est-elle sur ce poste ? (AeroDB.chartsLocal : `vacAt`, les terrains dont la VAC de l'atlas est sur le disque) ; false quand on ne sait pas. */
async function vacKept(ctx, icao) {
  const l = await Promise.resolve().then(() => ctx.aerodb?.chartsLocal?.()).catch(() => null);
  return l?.state === 'ok' && Array.isArray(l.vacAt) && l.vacAt.includes(icao);
}

/** Les codes de `notices` d'une lecture que ce bloc dit (une information, jamais un échec) : la liste fermée. */
const NOTICES = ['vac-index-unread'];
/** Les avis d'une lecture lus : les codes connus, une fois chacun (une entrée non fiable du lanceur, par AeroDB : bornée). */
export const noticesOf = res => [...new Set((Array.isArray(res?.notices) ? res.notices : []).slice(0, 4).map(n => n && typeof n ===
    'object' ? n.code : null)
  .filter(c => NOTICES.includes(c)))];

/** « Lire les procédures de LFXX » et « Relire » : un seul geste, aerodb.fetchProcedures (un terrain par geste, rien en silence) ;
 *  un refus montre sa raison (reason, wait, message : la forme unique d'un refus du lanceur) dans une notification flottante (sans
 *  lanceur : la lecture se fait sur le poste, l'OFP SimBrief reste la source du vol). Un échec qui a vu des pages dit ses comptes
 *  (stats) après la raison. SOG-0948 : un avis de la lecture (`notices`, « l'index des VAC du SIA n'a pas pu être lu ») est dit après sa fin, pour CE terrain
 *  et seulement quand sa VAC manque sur ce poste (procVacIndexAd, SOG-1002).
 *  o : { adopted (SOG-0438 : la lecture retrouvée, { a, sink }), adState (ce que la page sait du code : 'unknown' | 'pending' | 'known'), started (l'écran
 *  redessine son bouton, occupé) }. Rend la réponse d'aerodb, ou null quand une autre lecture court (le refus est dit). */
export async function readProcedures(ctx, icao, o = {}) {
  const {
    adopted = null, adState = null, started = null
  } = o;
  const say = (row, v, level) => ctx.notify(ctx.t(row, v), level); // ctx du montage de départ : dit même après le démontage
  if (reading) {
    say(TX.procReasons.busy, {
      icao: reading.icao
    }, 'warn'); // jamais un appui sans réponse
    return null;
  }
  reading = {
    icao,
    text: ctx.t(TX.procReading, {
      icao
    })
  };
  // texte du bouton : la source dès qu'aerodb la dit (eAIP du SIA, EAD Basic), sinon le terrain ; « 3/12 » : l'avancement ; le bouton
  // est retrouvé à chaque fois (la carte se redessine pendant la lecture)
  let src = null;
  const label = (n = '') => {
    if (!reading) return;
    reading.text = (TX.procReadingSrc[src] ? ctx.t(TX.procReadingSrc[src]) : ctx.t(TX.procReading, {
      icao
    })) + n;
    // tous les boutons de ce terrain, ceux de Carburant et celui de la fiche de la Carte (code venu du groupe : échappé)
    for (const b of document.querySelectorAll(`[data-do="procfetch"][data-icao="${CSS.escape(String(icao))}"]`)) b.textContent = reading.text;
  };
  say(adopted ? TX.procResumed : TX.procStarted, {
    icao
  }, 'info');
  if (adopted) { // SOG-0438 : la lecture retrouvée — sa source, son avancement, puis ceux que le suivi dira
    src = adopted.a.source;
    label(adopted.a.total ? ` ${adopted.a.done || 0}/${adopted.a.total}` : '');
    adopted.sink.fn = p => {
      if (p?.source) src = p.source;
      label(p && p.total ? ` ${p.done || 0}/${p.total}` : '');
    };
  }
  started?.(); // l'écran qui a lancé redessine son bouton, occupé
  let res;
  try {
    res = adopted ? await adopted.a.result : ctx.aerodb?.fetchProcedures ? await ctx.aerodb.fetchProcedures(icao, {
      announced: true, // SOG-1002 (Frame, K3666) : ce bloc dit la fin ; le suivi des travaux ne la redit pas (un échec reste dit par lui)
      onProgress: p => {
        if (p?.source) src = p.source;
        label(p && p.total ? ` ${p.done || 0}/${p.total}` : '');
      }
    }) : {
      ok: false,
      reason: 'unavailable'
    };
  } catch (e) {
    res = {
      ok: false,
      reason: 'failed',
      message: e?.message || String(e || '')
    };
  }
  reading = null;
  if (res?.reason === 'site-refused') refused.set(icao, {
    t: ctx.t,
    r: Number.isInteger(res.status) ? res.status : '4xx'
  });
  else if (res?.ok) refused.delete(icao);
  // libellés des motifs de lecture (codes d'aerodb) ; un code inconnu tel quel
  const why = await readWhy(ctx),
    none = noneReadParams(res, why);
  const wn = Array.isArray(res?.warnings) && res.warnings.length ? ctx.t(TX.procWarnings, {
    n: res.warnings.length
  }) : '';
  if (res?.ok) {
    const n = Array.isArray(res.procedures) ? res.procedures.length : +res.procedures || 0,
      st = res.stats;
    say(st && +st.pages > 0 ? TX.procFetchedPages : TX.procFetched, {
      icao,
      n,
      p: +st?.pages || 0,
      dbt: Number.isInteger(+st?.doubt) && +st.doubt > 0 ? ctx.t(TX.procDoubtTail, {
        d: Math.min(9999, +st.doubt)
      }) : '',
      rej: +st?.rejected > 0 ? ctx.t(TX.procRejected, {
        r: +st.rejected,
        why: why(st.reasons?.[0]?.[0])
      }) : '',
      drop: +st?.dropped > 0 ? ctx.t(TX.procDropped, {
        d: +st.dropped
      }) : ''
    }, 'ok');
  } else if (none) {
    // SOG-0433 : la phrase écrite ici, dans la langue de l'écran ; la phrase anglaise du lanceur (`message`) n'est qu'un repli
    say(noneRow(none), {
      icao,
      ...none,
      wn
    }, 'warn');
  } else {
    // SOG-0688 (l'ergonome) : « unknown-aerodrome », la phrase choisie par ce que la page sait du code (la base a répondu, ou pas encore)
    // SOG-0825 : un refus de la porte EAD dit son motif dans la forme de procReasons.other (« Lecture de {icao} refusée ({r}). »), les
    // mots de frame/lib/ead_reasons.js (un seul écrivain, avec Données) ; pendant une suspension, la phrase datée suit (`until` borné
    // par aerodb.js, relu par untilParts). Un code inconnu de ce fichier : '' — la page dit ce qu'elle disait. La phrase datée écrite,
    // c'est elle le motif (l'ergonome) : procReasons.refusedUntil, sans la parenthèse
    const ua = res?.reason === 'unknown-aerodrome' ? adState?.(icao) : null,
      ead = EAD.reasonText(res?.reason, ctx.t),
      until = ead ? EAD.suspendedText(res.until, ctx.t, ctx.lang?.() || 'fr') : '',
      // alpha 7 (l'ergonome par le relais, 23 déc. 2026) : une lecture en faute sans comptes est une faute du lanceur, dite par faultWords
      fault = res?.reason === 'failed' && !noneReadOld(res) && !(+res?.stats?.pages > 0),
      row = fault ? faultWords('failed', TX.procReadAction.map(a => a.replace('{icao}', icao)), {
        paired: !!ctx.launcher?.info?.()?.lan
      }) : res?.reason === 'site-refused' ? TX.procReasons['site-refused'] : ua === 'unknown' ? TX.procAdNotInBase : ua === 'pending' ?
      TX.procAdPending : noneReadOld(res) ? TX.procReasons[
        'none-read'] : until ? TX.procReasons.refusedUntil : ead ? TX.procReasons.other :
      TX.procReasons[res?.reason] || TX.procReasons.other,
      st = res?.stats;
    say(row, {
      icao,
      r: res?.reason === 'site-refused' ? refused.get(icao).r : ead || res?.reason || '?',
      m: '', // alpha 7 (l'ergonome par le relais, 23 déc. 2026) : le texte du lanceur ne va jamais à l'écran (faultWords, frame/lib/fault_text.js)
      c: (st && +st.pages > 0 ? ctx.t(+st.read > 1 ? TX.procCountRead : TX
        .procCountRead1, { // les comptes de la lecture, après la raison
          read: +st.read || 0,
          pages: +st.pages
        }) : '') + (until ? ` ${until}` : ''),
      wn,
      w: Math.max(1, Math.ceil(+res?.wait || 30)), // too-soon : secondes avant la lecture suivante (EAD Basic, 30 s entre deux)
      s: res?.reason === 'no-tables' && Array.isArray(res.state) && res.state.length === 4 ? ctx.t(TX.procState, {
        s: ctx.t(res.state)
      }) : '',
      l: res?.reason === 'no-tables' && res.lnm ? ctx.t(TX.procLnm) : '' // indice : les bases de Little Navmap du poste (§ 10.21)
    }, 'warn');
  }
  // SOG-0948 : les avis de la lecture (réussie ou non), après sa phrase. SOG-1002 (l'ergonome, 31 déc. 2026, LFTH) : l'index des VAC non lu ne se dit pas quand la VAC
  // de CE terrain est déjà sur ce poste (chartsLocal vacAt : rien ne lui manque) ; sinon une phrase pour CE terrain, une fois par geste, sans « refaites l'opération »
  if (noticesOf(res).includes('vac-index-unread') && !(await vacKept(ctx, icao))) say(TX.procVacIndexAd, {
    icao
  }, 'warn');
  return res;
}

/** Le libellé d'un code de motif de lecture (codes d'aerodb, AeroCatalogue.READ_REASONS[code] = [fr, en, de, es]) ; un code inconnu tel
 *  quel. Lu à chaque appel (le catalogue peut changer). */
export async function readWhy(ctx) {
  const cat = await Promise.resolve().then(() => ctx.aerodb?.sources?.()).catch(() => null);
  return code => cat?.READ_REASONS?.[code] ? ctx.t(cat.READ_REASONS[code]) : String(code || '?');
}
/** SOG-0433 : l'échec « rien de lu » dit par le lanceur en code et en entiers (tools/regen/proc.py) → les paramètres de procNoneRead (sans
 *  icao ni wn), la phrase écrite ici dans la langue de l'écran ; null pour une autre réponse. Entrée non fiable : bornée. SOG-0374 (c) :
 *  l'échec « tout refusé » (code 'all-refused', counts.refused en plus) rend aussi `refused` : la phrase est alors procAllRefused
 *  (noneRow). */
export function noneReadParams(res, why) {
  if (!['none-read', 'all-refused'].includes(res?.code) || !res.counts || typeof res.counts !== 'object') return null;
  const n = v => Math.max(0, Math.min(9999, Math.round(+v || 0))),
    rs = (Array.isArray(res.reasons) ? res.reasons : []).slice(0, 3).filter(x => Array.isArray(x) && /^[a-z-]{1,20}$/.test(String(x[
        0])) &&
      +x[1] > 0).map(([c, k]) => `${why(c)} ×${n(k)}`).join(' ; ');
  return {
    d: n(res.counts.docs),
    read: n(res.counts.read),
    pages: n(res.counts.pages),
    ...(res.code === 'all-refused' ? {
      refused: n(res.counts.refused)
    } : {}),
    why: rs ? ` (${rs})` : ''
  };
}
/** SOG-0374 (c) : la phrase d'un échec lu en codes (noneReadParams) — « tout refusé » quand il porte `refused`, sinon « rien de lu ». */
export const noneRow = p => p && p.refused !== undefined ? TX.procAllRefused : TX.procNoneRead;
/** La phrase anglaise « no procedure could be read » d'un lanceur plus ancien, sans codes : le repli procReasons['none-read']. */
export const noneReadOld = res => res?.reason === 'failed' && /no procedure could be read/i.test(res.message || '');
