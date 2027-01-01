// V3 data — Maintenance › Cartes, « Livrer mes verdicts » (d'abord « Livrer mes calages ») (maquette modules/data/maquette/livrer_v2_*, bon de l'ergonome du 15/12/2026).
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
/** Les fichiers qu'AeroDB peut mettre en cause quand il refuse l'export (liste fermée), dans l'ordre où ils se disent ; sept cartes au plus par fichier. */
const FILES = ['verdicts', 'export', 'delivered'],
  CARDS_MAX = 7;
/** Les fichiers qu'AeroDB dit non lus (liste fermée : ceux de l'export et l'index des cartes), et pourquoi ; « busy » ne s'écrit pas (la page le dit d'après le cadre). */
const UNREAD = ['index', ...FILES],
  WHYS = ['absent', 'unreadable', 'bad-file', 'too-large'];

/** Les fichiers non lus (`cause` du plan ou d'un export refusé), bien formés : [{ file, why }] ; null s'il n'en reste aucun. */
function unreadOf(list) {
  if (!Array.isArray(list)) return null;
  const out = list.filter(c => UNREAD.includes(c?.file) && WHYS.includes(c.why)).slice(0, UNREAD.length).map(c => ({
    file: c.file,
    why: c.why
  }));
  return out.length ? out : null;
}

/** Le dernier refus d'export qui a dit sa cause : [{ file, count, cards, more }], ou null. Il reste tant que l'export est bloqué, d'un affichage de la page
 *  à l'autre ; seul un export écrit (ou plus rien à exporter) le retire. */
let blocked = null;

/** Une carte en cause, si elle a au moins un terrain : de quoi composer sa ligne. Le nom est un titre lu dans un PDF : borné ici, écrit en texte seulement. */
function culprit(c) {
  if (!c || typeof c !== 'object' || !/^[A-Z0-9]{2,5}$/.test(String(c.icao))) return null;
  const page = Number(c.page),
    ok = Number.isInteger(page) && page >= 1 && page <= 2000 ? page : null;
  return {
    icao: String(c.icao),
    page: ok,
    sha: /^[0-9a-f]{64}$/.test(String(c.sha256)) ? String(c.sha256) : '',
    card: {
      page: ok,
      kind: Object.hasOwn(TXP.kinds, c.kind) ? c.kind : 'OTHER',
      name: typeof c.name === 'string' ? c.name.slice(0, 80) : '',
      runway: typeof c.runway === 'string' ? c.runway.slice(0, 4) : '',
      drawing: c.drawing === 'plan' ? 'plan' : ''
    }
  };
}

/** Les causes d'un refus « invalid », bien formées, fichier par fichier ; null s'il n'en reste aucune (le refus se dit alors par sa phrase courte). */
function causesOf(list) {
  if (!Array.isArray(list)) return null;
  const out = FILES.map(file => {
    const g = list.find(c => c?.file === file);
    if (!Number.isInteger(g?.count) || g.count < 1) return null;
    const all = (Array.isArray(g.cards) ? g.cards : []).map(culprit).filter(Boolean),
      cards = all.slice(0, CARDS_MAX);
    return {
      file,
      count: g.count,
      cards,
      more: (Number.isInteger(g.more) && g.more > 0 ? g.more : 0) + all.length - cards.length
    };
  }).filter(Boolean);
  return out.length ? out : null;
}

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
/* l'export bloqué : le bloc prend la borne de la liste de l'export et défile dedans ; liste ouverte, il la partage avec elle (une seule zone) */
[data-planches] .pl-ship [data-ship-blocked],[data-planches] .pl-ship [data-ship-zone]{display:grid;gap:6px;align-content:start;max-height:min(26vh,260px);overflow:auto}
[data-planches] .pl-ship [data-ship-absent]{color:var(--sog-muted);margin:4px 0 0}
[data-planches] .pl-ship [data-ship-blocked]{border-left:3px solid var(--sog-warn,#b26a00);padding-left:8px}
[data-planches] .pl-ship [data-ship-zone] [data-ship-blocked]{max-height:none;overflow:visible}
[data-planches] .pl-ship [data-ship-blocked] ul,[data-planches] .pl-ship [data-ship-zone] ul{max-height:none;overflow:visible}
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
  // la feuille : absente = la page, `plan` ; toute autre valeur refuse l'entrée (jamais lue comme la page)
  if (e.drawing !== undefined && e.drawing !== 'plan') return null;
  if (!withdrawn && !VERDICTS.includes(verdict) || was !== null && !VERDICTS.includes(was) || withdrawn && was === null) return null;
  return {
    sha: String(e.sha256),
    icao: String(e.icao),
    page,
    drawing: e.drawing === 'plan' ? 'plan' : '',
    verdict,
    was,
    card: {
      kind: String(e.kind ?? ''),
      name: typeof e.name === 'string' ? e.name.slice(0, 40) : '',
      runway: typeof e.runway === 'string' ? e.runway.slice(0, 4) : '',
      page,
      drawing: e.drawing === 'plan' ? 'plan' : ''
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
  cards = () => [], // la file des cartes que la page a reçue : de quoi dire si le document d'une ligne a plusieurs pages
  signal
}) {
  let plan = null, // { entries, exported, toExport, tracks: { toExport, exported } } quand le poste livre
    cause =
    null, // { kind, tone, text, link } : pourquoi le plan ne se lit pas, d'après le cadre ; null quand il se lit (ou que le poste ne livre pas)
    open = false,
    writing = false,
    reading = null, // la lecture du plan en cours, ou null
    again = false, // une relecture demandée pendant elle
    drawnGroups = null; // les groupes du bloc dessiné, pour poser le texte de leurs cartes
  const n = v => M.num(v, lang(), 0),
    /** Le gabarit {n} avec le nombre en gras (le reste est échappé). */
    withN = (row, v) => esc(M.fill(t(row), {
      n: '\u0001',
      m: '\u0001'
    })).replace('\u0001', `<strong>${esc(n(v))}</strong>`),
    one = (v, a, b) => v === 1 ? a : b,
    /** Les retraits parmi ce que le plan liste, dans l'état donné (`todo` à exporter, `exported` dans l'export) : la ligne du plan dit « retrait », la carte dit où il en est. */
    /** L'état du retrait d'une ligne : la marque de sa carte ; sans marque, un verdict plus récent qui ne peut pas partir laisse le retrait dans l'export. */
    stateOf = c => c?.withdrawal ?? (!c || c.delivery === 'local-only' ? 'exported' : ''),
    withdrawals = state => plan.entries.filter(e => e.verdict === 'withdrawn' && stateOf(cardOf(M.entryKey(e))) === state).length,
    /** La phrase de `total` entrées de calage dont `m` retraits, et de `q` verdicts de tracés (SOG-0960) : un genre seul, ou plusieurs (chaque nom à son nombre, le
     *  verbe au pluriel ; trois genres : « a, b et c »). Les calages sont `total - m`. */
    sentence = (total, m, q, rows) => {
      const k = total - m,
        noun = (v, names) => withN(one(v, ...names), v),
        parts = [k && ['calibrations', 'calibration', k], m && ['withdrawals', 'withdrawal', m], q && ['tracks', 'track', q]].filter(
          Boolean);
      if (parts.length === 1) return noun(parts[0][2], rows[parts[0][0]]);
      const words = parts.map(([, one1, v]) => noun(v, rows[one1]));
      return esc(t(q ? rows.bothTracks : rows.both)).replace('{a}', words.slice(0, -1).join(', ')).replace('{b}', words.at(-1));
    },
    /** Le bloc « vos calages restent sur ce poste » : une tête dite UNE fois (avec le geste, jamais sous le défilement) ; dessous, une ligne courte par fichier en cause,
     *  ses cartes (lignes vides ici : leur texte est posé par fillBlocked), puis `tail` (la cause du cadre, quand aucune n'est servie par fichier). */
    blockHtml = (head, groups, tail = '', attrs = '') => {
      drawnGroups = groups;
      return `<div data-ship-blocked role="status"${attrs}><p data-ship-head>${esc(head)}</p>${(groups || []).map((g, i) => g.why ? `<p data-ship-cause="${g.file}">${esc(M.fill(t(T.unreadLine), {
        where: t(T.blockedWhere[g.file]),
        why: t(T.why[g.why]),
        end: g.file === 'delivered' ? t(T.blockedSuite) : ''
      }))}</p>` : `<p data-ship-cause="${g.file}">${esc(M.fill(t(one(g.count, T.blocked1, T.blockedN)), {
        n: n(g.count),
        where: t(T.blockedWhere[g.file]),
        end: g.file === 'delivered' ? t(T.blockedSuite) : ''
      }))}</p>${g.cards.length || g.more ? `<ul>${g.cards.map((_, j) => `<li data-ship-card="${i}:${j}"></li>`).join('')}${g.more ?
        `<li data-ship-more>${esc(M.fill(t(one(g.more, T.more1, T.moreN)), { n: n(g.more) }))}</li>` : ''}</ul>` : ''}`).join('')}${tail}</div>`;
    },
    /** L'export bloqué, ou rien. */
    blockedHtml = () => blocked ? blockHtml(t(T.blockedHead), blocked) : '',
    /** Sous les boutons de la liste ouverte. Export bloqué : le bloc et la liste partagent UNE zone qui défile, à la borne de la liste, pour que les puces et la
     *  file restent à l'écran ; sinon la liste seule, à sa borne. */
    zone = list => blocked ? `<div data-ship-zone>${blockedHtml()}${list}</div>` : list,
    /** Les lignes des cartes en cause, en TEXTE seulement : « LFXA · nom de la carte, page n ». */
    fillBlocked = () => {
      for (const li of host.querySelectorAll('[data-ship-card]')) {
        const [i, j] = li.dataset.shipCard.split(':'),
          c = drawnGroups?.[i]?.cards[j];
        if (c) li.textContent = `${c.icao} · ${M.titleOf(c.card, t, TXP, M.severalOf(cards(), c.sha, true))}`;
      }
    },
    set = html => {
      host.hidden = !html;
      if (host.dataset.html !== html) {
        host.dataset.html = html;
        host.innerHTML = html;
      }
      fillBlocked();
    };

  /** L'action d'une ligne de la liste : « calage faux », « retrait du verdict livré (calage faux) », « …, remplace le verdict livré (…) ». Un
   *  remplacement se lit en joignant l'entrée à sa carte, par la même clé (empreinte, page, terrain) : `deliveredBehind` de la carte dit le verdict
   *  livré qu'il remplace : `true` = un verdict livré est remplacé (« …, remplace le verdict livré »), un verdict nommé s'ajoute entre parenthèses ;
   *  sans carte reçue, ou sans verdict livré derrière, la ligne dit seulement le verdict. */
  function actionOf(e) {
    const word = v => t(T.act[v]),
      behind = cardOf(M.entryKey(e))?.deliveredBehind,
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
      // occupé (rien à signaler : le cadre le dit et donne le lien des travaux) ou défaut de la page : une phrase ; sinon le plan n'a pas pu être lu : le MÊME bloc
      // que l'export bloqué, un seul à la fois (l'export bloqué, s'il l'est, dit déjà le geste et ses cartes)
      if (cause.kind === 'busy' || cause.kind === 'bug') return set(`${blockedHtml()}<p data-ship-state="${esc(cause.kind)}">${esc(cause.text)}</p>${cause.link ? `<p><a href="${esc(cause.link.href)}">${esc(cause.link.label)}</a></p>` : ''}`);
      return set(blocked ? blockedHtml() : blockHtml(t(T.planHead), cause.groups, cause.groups || !cause.say ? '' : `<p data-ship-frame>${esc(cause.say)}</p>`,
        ` data-ship-state="${esc(cause.kind)}"`));
    }
    if (!plan) return set('');
    // `entries` = tout ce que l'export contiendra (les calages à exporter ET ceux qui y sont déjà) ; « attend d'être livré » ne compte que ceux qui n'y sont PAS
    const q = plan.tracks,
      w = plan.toExport + q.toExport, // UN seul compte « reste à enregistrer » : les calages et les verdicts de tracés pas encore exportés
      x = plan.exported + q.exported,
      // les calages livrés que le lanceur ne trouve pas dans son dossier : une ligne grise, sans chiffre (tout compte alors comme non livré)
      absent = plan.absent ? `<p data-ship-absent><small>${esc(t(T.deliveredAbsent))}</small></p>` : '';
    if (open && w) {
      // les deux boutons AVANT la liste : elle peut compter des dizaines de lignes (elle défile seule)
      return set(`<div class="pl-row-btns"><button type="button" class="f-btn primary" data-ship-write ${writing ? 'disabled' : ''}>${
        esc(M.fill(t(T.write), { n: n(plan.entries.length + q.toExport + q.exported) }))}</button><button type="button" class="f-btn" data-ship-cancel ${writing ? 'disabled' : ''}>${esc(t(TXP.cancel))}</button></div>${zone(`<p><strong>${
        esc(t(T.listTitle))}</strong></p><ul data-ship-list>${plan.entries.map(e =>
        `<li><b>${esc(`${e.icao} · ${M.titleOf(e.card, t, TXP, M.severalOf(cards(), e.sha, true))}`)}</b><span>${esc(actionOf(e))}</span></li>`
      ).join('')}${q.toExport + q.exported ? `<li data-ship-tracks><b>${esc(M.fill(t(T.listTracks), { n: n(q.toExport + q.exported) }))}</b></li>` : ''}</ul><small>${esc(t(T.listNote))}</small>`)}${absent}`);
    }
    const lines = [];
    if (w) lines.push(`<p data-ship-waiting>${sentence(plan.toExport, Math.min(plan.toExport, withdrawals('todo')), q.toExport, {
      calibrations: [T.waiting1, T.waitingN],
      withdrawals: [T.withdrawalWaiting1, T.withdrawalWaitingN],
      tracks: [T.tracksWaiting1, T.tracksWaitingN],
      calibration: [T.proofread1, T.proofreadN],
      withdrawal: [T.withdrawal1, T.withdrawalN],
      track: [T.tracks1, T.tracksN],
      both: T.waitingBoth,
      bothTracks: T.waitingBothTracks
    })}</p><div class="pl-row-btns"><button type="button" class="f-btn primary" data-ship-open>${
      esc(t(T.deliver))}</button></div>${blockedHtml()}`);
    if (x) lines.push(`<p data-ship-exported><small>${sentence(plan.exported, Math.min(plan.exported, withdrawals('exported')), q.exported, {
      calibrations: [T.inExport1, T.inExportN],
      withdrawals: [T.withdrawalInExport1, T.withdrawalInExportN],
      tracks: [T.tracksInExport1, T.tracksInExportN],
      calibration: [T.calibration1, T.calibrationN],
      withdrawal: [T.withdrawal1, T.withdrawalN],
      track: [T.tracks1, T.tracksN],
      both: T.inExportBoth,
      bothTracks: T.inExportBothTracks
    })}</small></p>`);
    host.dataset.tone = 'info';
    set(lines.join('') + absent);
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
    // « n'accepte pas » ne se dit que d'un lanceur qui n'a pas le verbe (400, 404) : un plan que le lanceur refuse de calculer n'a pas de cause à redire
    const noVerb = [400, 404].includes(r?.answer?.status);
    return {
      kind: st.kind,
      tone: st.tone,
      text: st.text,
      say: st.kind === 'refused' && !noVerb ? '' : st.text,
      groups: causesOf(r?.causes) ?? unreadOf(r?.cause),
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
        exported: Number.isInteger(r.exported) && r.exported > 0 ? r.exported : 0,
        absent: r.deliveredAbsent === true, // un lanceur d'avant ne rend pas ce champ : inconnu, rien à dire
        // les verdicts de tracés (SOG-0960) : absents quand il n'y en a aucun, ou d'un lanceur d'avant
        tracks: ['toExport', 'exported'].reduce((o, k) => ({
          ...o,
          [k]: Number.isInteger(r.tracks?.[k]) && r.tracks[k] > 0 ? r.tracks[k] : 0
        }), {})
      };
      if (!plan.tracks.toExport && (!plan.toExport || !plan.entries.length)) {
        open = false;
        blocked = null; // plus rien à exporter : rien n'est bloqué
      }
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
    if (writing || !plan || !plan.entries.length && !plan.tracks.toExport) return;
    writing = true;
    draw();
    const r = await Promise.resolve().then(() => aerodb.chartDeliver()).catch(() => null);
    if (signal?.aborted) return;
    writing = false;
    // `written` compte les calages écrits : 0 quand seuls les verdicts de tracés sont neufs (`tracks: n`), ce qui n'est PAS « rien livré »
    if (r?.ok !== true || !(Number.isInteger(r.written) && r.written >= 1 || r.written === 0 && Number.isInteger(r.tracks) && r.tracks >=
        1)) {
      // un refus qui dit sa cause devient un BLOC qui reste ; sinon une note, une phrase par raison de la liste fermée (le plan est relu, il a peut-être changé)
      const causes = (r?.reason === 'invalid' ? causesOf(r.causes) : null) ?? unreadOf(r?.cause);
      if (causes) blocked = causes;
      else if (r?.reason === 'nothing' || r?.reason === 'invalid') blocked = null;
      draw();
      if (!causes) notify(t(T.reasons[r?.reason] ?? (r?.reason === 'busy' ? T.busy : T.failed)), r?.reason === 'nothing' ? 'info' :
        'warn', {
          key: NOTE
        });
      return refresh();
    }
    open = false;
    blocked = null;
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
    wasOf: c => plan?.entries.find(e => e.verdict === 'withdrawn' && M.entryKey(e) === M.keyOf(c))?.was ??
      null,
    /** Ce poste livre-t-il (le plan a été lu) ? Le geste « Retirer le verdict livré » n'est dessiné que s'il livre. */
    delivers: () => !!plan
  };
}
