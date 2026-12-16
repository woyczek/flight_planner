// V3 data — Maintenance › Cartes, « Livrer mes calages » (maquette modules/data/maquette/livrer_v2_*, bon de l'ergonome du 15/12/2026).
// Sous le titre de la file : le compte vivant des verdicts relus qui attendent d'être livrés et un bouton ; le bouton montre d'abord ce qui
// sera écrit dans l'export (terrain, page, action), puis l'écrit. L'export est CUMULATIF : il reprend ce qui est déjà livré et ajoute le
// neuf ; après lui, le compte des verdicts « dans l'export, pas encore dans la suite » reste affiché.
// Lectures et écriture par ctx.aerodb (contrat : modules/data/SPEC.md, « Planches », livraison) : chartDeliveryPlan(), chartDeliver().
// Le bloc n'est dessiné que sur le poste qui livre (lanceur, niveau Maintenance, dépôt présent) : ailleurs, ni bouton ni grisé.
import * as M from './planches_model.js';
import {
  TXP
} from './planches_texts.js';
import {
  esc
} from './state.js';

const T = TXP.ship;
/** Les verdicts du vocabulaire fermé ; une entrée du plan qui en sort est ignorée. */
const VERDICTS = ['good', 'bad', 'manual', 'not-a-map'];
/** Les états du plan où le poste ne livre pas (AeroDB le dit, ce n'est pas une réponse du lanceur) : le bloc n'est pas dessiné, sans un mot (il n'y a
 *  rien à faire ici). Tout autre état qui n'est pas « ok » a une cause que le CADRE dit, d'après la réponse du lanceur (`answer` du plan, ctx.launcher.state). */
const QUIET = ['no-repo', 'no-launcher', 'paired'];
const NOTE = 'planches-ship';

export const SHIP_STYLE = `
[data-planches] .pl-ship{border-left:3px solid var(--sog-accent);background:var(--sog-surface,#fff);padding:8px 12px;margin:0 0 var(--sog-gap-s);display:grid;gap:8px}
[data-planches] .pl-ship[hidden]{display:none}
[data-planches] .pl-ship[data-tone=ok]{border-left-color:var(--sog-ok)}
[data-planches] .pl-ship p{margin:0}
[data-planches] .pl-ship ul{list-style:none;margin:0;padding:0;display:grid;gap:4px;font-size:var(--sog-size-s);max-height:min(26vh,260px);overflow:auto}
[data-planches] .pl-ship li{display:grid;border-top:1px solid var(--sog-line,#d8dde3);padding-top:4px}
[data-planches] .pl-ship li span,[data-planches] .pl-ship small{color:var(--sog-muted)}
[data-planches] .pl-ship small{font-size:var(--sog-size-s)}
/* les deux boutons de la confirmation tiennent sur UNE ligne, à toute largeur */
[data-planches] .pl-ship .pl-row-btns{display:flex;gap:6px}
[data-planches] .pl-ship .pl-row-btns button{min-width:0;padding-inline:8px}
`;

/** Une entrée du plan, si elle est bien formée : la clé de la carte, de quoi composer son titre, le verdict écrit et celui qu'il remplace
 *  ou retire. Une entrée qui n'est pas de cette forme est ignorée (le plan vient du lanceur : donnée non fiable). */
function entryOf(e) {
  if (!e || typeof e !== 'object' || !/^[0-9a-f]{64}$/.test(String(e.sha256)) || !/^[A-Z0-9]{2,5}$/.test(String(e.icao))) return null;
  const page = Number(e.page),
    verdict = e.verdict,
    was = e.was ?? null,
    withdrawn = verdict === 'withdrawn';
  if (!Number.isInteger(page) || page < 1 || page > 2000) return null;
  if (!withdrawn && !VERDICTS.includes(verdict) || was !== null && !VERDICTS.includes(was) || withdrawn && was === null) return null;
  return {
    sha: String(e.sha256),
    icao: String(e.icao),
    page,
    verdict,
    was,
    card: {
      kind: String(e.kind ?? ''),
      name: typeof e.name === 'string' ? e.name.slice(0, 40) : '',
      runway: typeof e.runway === 'string' ? e.runway.slice(0, 4) : '',
      part: Number.isInteger(e.part) ? e.part : ''
    }
  };
}

/**
 * Le bloc de livraison dans `host`. `ctx` : { aerodb, t, lang, notify, reload (relit la file des cartes), signal }.
 * Rend { refresh } ; refresh() relit le plan (après un verdict, une annulation, une relecture de la file).
 */
export function createShip(host, {
  aerodb,
  t,
  lang,
  notify,
  reload,
  changed,
  state = null, // ctx.launcher.state : la réponse d'UNE demande → { kind, tone, text } (le cadre dit la cause, une fois)
  busyLink = () => null, // ctx.launcher.busy.link : { label, href } du panneau des travaux, ou null (rien à dessiner)
  cardOf = () => null, // la carte d'une clé (empreinte:page:terrain) dans ce que la page a reçu, ou null
  signal
}) {
  let plan = null, // { entries, exported, toExport } quand le poste livre
    cause =
    null, // { kind, tone, text, link } : pourquoi le plan ne se lit pas, d'après le cadre ; null quand il se lit (ou que le poste ne livre pas)
    open = false,
    writing = false,
    reading = null, // la lecture du plan en cours, ou null
    again = false; // une relecture demandée pendant elle
  const n = v => M.num(v, lang(), 0),
    /** Le gabarit {n} avec le nombre en gras (le reste est échappé). */
    withN = (row, v) => esc(M.fill(t(row), {
      n: '\u0001'
    })).replace('\u0001', `<strong>${esc(n(v))}</strong>`),
    one = (v, a, b) => v === 1 ? a : b,
    set = html => {
      host.hidden = !html;
      if (host.dataset.html !== html) {
        host.dataset.html = html;
        host.innerHTML = html;
      }
    };

  /** L'action d'une ligne de la liste : « calage faux », « retrait du verdict livré (calage faux) », « …, remplace le verdict livré (…) ». Un
   *  remplacement se lit en joignant l'entrée à sa carte, par la même clé (empreinte, page, terrain) : `deliveredBehind` de la carte dit le verdict
   *  livré qu'il remplace : `true` = un verdict livré est remplacé (« …, remplace le verdict livré »), un verdict nommé s'ajoute entre parenthèses ;
   *  sans carte reçue, ou sans verdict livré derrière, la ligne dit seulement le verdict. */
  function actionOf(e) {
    const word = v => t(T.act[v]),
      behind = cardOf(`${e.sha}:${e.page}:${e.icao}`)?.deliveredBehind,
      named = e.was ?? (VERDICTS.includes(behind) ? behind : null);
    if (e.verdict === 'withdrawn') return M.fill(t(T.withdraw), {
      was: word(e.was)
    });
    return named || behind === true ? M.fill(t(T.replace), {
      what: word(e.verdict),
      was: named ? ` (${word(named)})` : ''
    }) : word(e.verdict);
  }

  /** Le bloc, dans son état : rien, la ligne d'attente, la liste de ce qui part, ou ce qui est dans l'export (le bandeau est le seul à compter). */
  function draw() {
    if (cause) {
      host.dataset.tone = cause.tone === 'warn' ? 'warn' : 'info';
      return set(`<p data-ship-state="${esc(cause.kind)}">${esc(cause.text)}</p>${cause.link ? `<p><a href="${esc(cause.link.href)}">${esc(cause.link.label)}</a></p>` : ''}`);
    }
    if (!plan) return set('');
    // `entries` = tout ce que l'export contiendra (les calages à exporter ET ceux qui y sont déjà) ; « attend d'être livré » ne compte que ceux qui n'y sont PAS
    const w = plan.toExport,
      x = plan.exported;
    if (open && w) {
      // les deux boutons AVANT la liste : elle peut compter des dizaines de lignes (elle défile seule)
      return set(`<div class="pl-row-btns"><button type="button" class="f-btn primary" data-ship-write ${writing ? 'disabled' : ''}>${
        esc(M.fill(t(T.write), { n: n(plan.entries.length) }))}</button><button type="button" class="f-btn" data-ship-cancel ${writing ? 'disabled' : ''}>${esc(t(TXP.cancel))}</button></div><p><strong>${
        esc(t(T.listTitle))}</strong></p><ul data-ship-list>${plan.entries.map(e =>
        `<li><b>${esc(`${e.icao} · ${M.titleOf(e.card, t, TXP)}`)}</b><span>${esc(`${M.fill(t(TXP.part), { n: e.page })} · ${actionOf(e)}`)}</span></li>`
      ).join('')}</ul><small>${esc(t(T.listNote))}</small>`);
    }
    const lines = [];
    if (w) lines.push(`<p data-ship-waiting>${withN(one(w, T.waiting1, T.waitingN), w)}</p><div class="pl-row-btns"><button type="button" class="f-btn primary" data-ship-open>${
      esc(t(T.deliver))}</button></div>`);
    if (x) lines.push(`<p data-ship-exported><small>${withN(one(x, T.inExport1, T.inExportN), x)}</small></p>`);
    host.dataset.tone = 'info';
    set(lines.join(''));
  }

  /** La cause d'un plan qui ne se lit pas, dite par le cadre d'après la réponse du lanceur que le plan a gardée (`r.answer`) : « ne répond pas » seulement de
   *  l'injoignable, « le lanceur travaille (…) » avec le lien des travaux de l'occupé. Une réponse lue mais refusée par le contrôle de forme (`refused`) est
   *  « répondu, illisible ». Sans réponse du lanceur à passer au cadre, ce n'est pas le lanceur : c'est un défaut de la page, dit comme tel (jamais « ne répond pas »). */
  async function causeOf(r) {
    if (QUIET.includes(r?.state)) return null;
    const answer = r?.state === 'refused' ? {
      status: 200,
      body: null,
      unreadable: true
    } : r?.answer;
    const st = answer && typeof state === 'function' ? await Promise.resolve(state(answer)).catch(() => null) : null;
    if (!st?.text) {
      console.warn('chartDeliveryPlan: no answer of the launcher to read', r?.state);
      return {
        kind: 'bug',
        tone: 'warn',
        text: t(T.bug)
      };
    }
    return {
      kind: st.kind,
      tone: st.tone,
      text: st.text,
      link: st.kind === 'busy' ? busyLink() || null : null
    };
  }

  /** Relire le plan. UNE lecture à la fois : deux demandes en même temps au lanceur (la file relue, puis l'export fini) reviennent l'une « indisponible », l'autre à
   *  zéro partout, et le bandeau disparaît sans rien dire ; une demande faite pendant une lecture en fait une seule autre, après elle. */
  function refresh() {
    if (reading) {
      again = true;
      return reading;
    }
    reading = (async () => {
      try {
        do {
          again = false;
          await readPlan();
        } while (again && !signal?.aborted);
      } finally {
        reading = null;
      }
    })();
    return reading;
  }

  /** Lire le plan (chartDeliveryPlan). Sans le verbe, ou sur un poste qui ne livre pas, rien n'est dessiné ; si le lanceur ne répond pas, on le dit. */
  async function readPlan() {
    if (typeof aerodb?.chartDeliveryPlan !== 'function') {
      plan = null;
      return draw();
    }
    const r = await Promise.resolve().then(() => aerodb.chartDeliveryPlan()).catch(() => null);
    if (signal?.aborted) return;
    cause = null;
    if (r?.repo === false) {
      // pas de dépôt à la racine : le poste ne livre pas (le verbe d'export le refuserait), rien n'est dessiné
      plan = null;
      open = false;
    } else if (r?.state === 'ok' && Array.isArray(r.entries)) {
      plan = {
        toExport: Number.isInteger(r.toExport) && r.toExport > 0 ? r.toExport : 0,
        entries: r.entries.map(entryOf).filter(Boolean),
        exported: Number.isInteger(r.exported) && r.exported > 0 ? r.exported : 0
      };
      if (!plan.toExport || !plan.entries.length) open = false;
    } else {
      plan = null;
      open = false;
      cause = await causeOf(r);
      if (signal?.aborted) return;
    }
    draw();
    changed?.();
  }

  /** Écrire l'export (chartDeliver), relire la file (les cartes passent à « dans l'export ») et le plan, puis le dire en note flottante, sans nombre : `written` compte
   *  les calages écrits CETTE FOIS, le bandeau compte tout le fichier, et deux nombres côte à côte se contredisent. Un refus est dit, jamais muet. */
  async function write() {
    if (writing || !plan?.entries.length) return;
    writing = true;
    draw();
    const r = await Promise.resolve().then(() => aerodb.chartDeliver()).catch(() => null);
    if (signal?.aborted) return;
    writing = false;
    if (r?.ok !== true || !Number.isInteger(r.written) || r.written < 1) {
      draw();
      // une phrase par raison de la liste fermée (busy, no-repo, too-large, bad-file, unwritable, nothing) ; le plan est relu, il a peut-être changé
      notify(t(T.reasons[r?.reason] ?? (r?.reason === 'busy' ? T.busy : T.failed)), r?.reason === 'nothing' ? 'info' : 'warn', {
        key: NOTE
      });
      return refresh();
    }
    open = false;
    // la note AVANT la relecture : elle est au cadre, et reste même si la file relue remplace l'écran (lanceur occupé, réponse illisible)
    notify(t(T.saved), 'info', {
      key: NOTE
    });
    await reload?.();
    if (signal?.aborted) return;
    await refresh();
  }

  host.addEventListener('click', e => {
    const b = e.target.closest('button');
    if (!b || b.disabled) return;
    if ('shipOpen' in b.dataset) {
      open = true;
      draw();
    } else if ('shipCancel' in b.dataset) {
      open = false;
      draw();
    } else if ('shipWrite' in b.dataset) write();
  }, {
    signal
  });
  return {
    refresh,
    /** Le verdict livré que le plan dit retiré pour cette carte (le `was` de son entrée « withdrawn »), ou null. */
    wasOf: c => plan?.entries.find(e => e.verdict === 'withdrawn' && e.sha === c.sha256 && e.page === c.page && e.icao === c.icao)?.was ??
      null,
    /** Ce poste livre-t-il (le plan a été lu) ? Le geste « Retirer le verdict livré » n'est dessiné que s'il livre. */
    delivers: () => !!plan
  };
}
