// V3 data — Maintenance › Cartes, volet « Planches » : la relecture d'UNE carte dont la page n'a pas été mesurée (la lecture n'a pas gardé sa boîte). Elle est relue quand le pilote
// l'ouvre (AeroDB.chartsRetry({ sha256, signal })), une fois ; la lecture, l'attente d'un lanceur pris et l'échec avec sa cause se disent UNE fois, dans la zone du dessin, là où la
// carte va apparaître (le volet des gestes peut être sous l'écran à 390 px) ; l'échec porte « Réessayer ». Aucun appel ne part d'un minuteur ni d'un chargement : seulement de l'ouverture
// de la carte ou de « Réessayer » ; le signal tombe quand la carte change ou que la page se ferme ; une carte dont la dernière lecture a échoué n'est pas relue seule à la réouverture.
// Sécurisation, 19 déc. 2026 : une carte par geste, une demande en vol, jamais une boucle.
//
// API : createReread(me, h) → { text(c), dimmed(c), draw(), read(c, manual), reset() } ; `me` : l'état de l'écran monté (key, plate, off, ctx) ;
//   `h` : { current(), card(key), redraw(), reload(), node(), t, TXP, M } — l'écran garde son état, ce module garde celui de la relecture.
import {
  keptState
} from '../../frame/lib/kept_charts.js';
import {
  retryKept
} from './planches_kept.js';

/** Au-delà de ce délai, une relecture qui dure dit que le lanceur finit un autre travail (rien ne le dit avant que la promesse se résolve). */
const WAIT_SAYS_MS = 3000;

/** La relecture d'un écran monté. */
export function createReread(me, h) {
  const {
    t,
    TXP,
    M
  } = h;
  let again = null, // { key, waiting } pendant la lecture, { key, failed: { state, reason } } après un échec, null sinon
    ctl = null; // le signal de la demande en cours : il tombe quand la carte change ou que la page se ferme
  const done = new Set(), // les cartes relues avec succès pendant cette visite
    failed = new Map(), // les cartes dont la dernière lecture a échoué : jamais relues seules, « Réessayer » les relance
    live = () => h.current() === me;

  /** Le texte de la relecture de la carte `c` : la lecture, l'attente d'un lanceur pris, ou l'échec avec sa cause ; '' quand elle ne concerne pas cette carte. */
  function text(c) {
    if (!again || again.key !== M.keyOf(c)) return '';
    if (again.failed) {
      const st = keptState({
        why: 'failed',
        icao: c.icao,
        kind: c.kind,
        reason: again.failed.reason
      });
      return st ? t(st.line).replace('{s}', M.titleOf(c, t, TXP)) : t(TXP.unavailable);
    }
    return t(again.waiting ? TXP.kept.waiting : TXP.reading);
  }

  /** La carte `c` se relit-elle en ce moment (le bloc de son ancien état est alors estompé) ? */
  const dimmed = c => !!again && !again.failed && again.key === M.keyOf(c);

  /** Redessine le volet et dit la relecture dans la zone du dessin, avec « Réessayer » après un échec. */
  function draw() {
    h.redraw();
    const c = h.card(me.key),
      msg = h.node();
    if (!msg || !c || !me.plate || me.plate.ok || !me.plate.noBox)
      return; // une autre phrase de la zone (une page illisible) reste celle du dessin
    const words = text(c);
    msg.textContent = words;
    msg.hidden = !words;
    if (words && again.failed) { // la cause et sa sortie ensemble, visibles dans la zone du dessin
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'f-btn';
      b.dataset.againRetry = '';
      b.textContent = t(TXP.retry);
      msg.append(b);
    }
  }

  /** La carte change : l'attente de l'ancienne tombe, sans rien dire. */
  function reset() {
    ctl?.abort();
    again = null;
  }

  /** Relire UNE carte (AeroDB.chartsRetry({ sha256, signal })) : l'appel vient de l'ouverture de la carte par le pilote ou de son « Réessayer », jamais d'un minuteur ni d'un chargement.
   *  → true quand la carte a sa boîte (la page est redessinée par le rechargement de la file). */
  async function read(c, manual = false) {
    const key = M.keyOf(c);
    if (manual) failed.delete(key);
    if (done.has(key) && !failed.has(key)) failed.set(key, {
      reason: 'unknown'
    }); // lue de nouveau et toujours sans boîte : dit, jamais relue en boucle
    if (failed.has(key) || !/^[0-9a-f]{64}$/.test(c.sha256)) {
      again = {
        key,
        failed: failed.get(key) || {
          reason: 'unknown'
        }
      };
      draw();
      return false;
    }
    ctl?.abort();
    const mine = new AbortController(),
      timer = setTimeout(() => {
        if (live() && !mine.signal.aborted && again?.key === key && !again.failed) {
          again.waiting = true;
          draw();
        }
      }, WAIT_SAYS_MS);
    ctl = mine;
    me.off.signal.addEventListener('abort', () => mine.abort(), {
      once: true
    });
    again = {
      key,
      waiting: false
    };
    draw();
    const r = await retryKept(me.ctx.aerodb, {
      sha256: c.sha256,
      signal: mine.signal
    });
    clearTimeout(timer);
    if (!live() || mine.signal.aborted || me.key !== key || r.state === 'aborted') return false;
    if (r.state === 'ok' && !r.failed) {
      done.add(key);
      again = null;
      await h.reload(); // la file relue : la page a sa boîte, et le rechargement la montre
      return true;
    }
    failed.set(key, {
      state: r.state,
      reason: r.reason
    });
    again = {
      key,
      failed: failed.get(key)
    };
    draw();
    return false;
  }
  return {
    text,
    dimmed,
    draw,
    read,
    reset
  };
}
