(() => {
  'use strict';
  // V3 — Réglages : la carte « Travaux du lanceur » (SOG-0916, l'ergonome, 11 déc. 2026). Ce que le lanceur fait, qui l'a demandé et pourquoi, et de quoi l'arrêter : la liste de BUGS (GET /__setup/regen/list, le poste seulement : un
  // appareil appairé a un 403 et ne voit pas la carte), dite par frame/lib/jobs_view.js (calcul pur, quatre langues). La carte se relit toutes les 3 s tant qu'elle est à l'écran et que la page est visible ; elle n'existe que sur
  // le poste qui a un lanceur (et pas avant sa première lecture : un lanceur plus ancien que la liste n'en montre rien). Une ligne de la carte « État » la dit en permanence (`c.jobsRow`, le compte « 4 en cours · 2 en attente »).
  // Chaque champ lu est un texte venu d'un corps de POST (zones, aéroport, étape) : il n'est JAMAIS posé en HTML brut, seulement par esc() ; `accept` ne garde que des mots courts, des nombres et des codes de listes fermées.
  // Les gestes : le « × » d'un travail PROPRE ouvre une question qui dit la conséquence ; celui d'un travail TARDIF demande l'arrêt sans question (la conséquence se dit sur l'écran qui a lancé le travail) ; un travail qui
  // ne se coupe pas n'a pas de « × » ; « Tout annuler » (à partir de deux travaux) dit le compte, les conséquences et ce qui reste. L'arrêt est coopératif : la liste est relue ensuite, « Arrêt demandé » vient d'elle.
  const {
    esc,
    setup
  } = window.SogSettingsKit;
  const EVERY_MS = 3000;
  const X =
    '<svg class="f-icon" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12"/></svg>';
  let owner = null; // la carte qui tient la ligne du bloc d'état

  /** La carte (vide, cachée jusqu'à la première lecture) ; '' sans lanceur sur ce poste, depuis un appareil appairé, ou à Découverte sans adresse. */
  function card(env) {
    const {
      L,
      c,
      lvl,
      focus,
      t
    } = env;
    if (!L || L.lan || typeof c.jobsRow !== 'function' || !window.FrameJobsView || lvl < 2 && focus !== 'jobs') return '';
    return `<div class="f-card" data-card="jobs" hidden><h2>${esc(t(window.FrameJobsView.T.title))}</h2><p class="f-muted" data-jobs-sum></p><ul class="f-jobs" data-jobs-list></ul><div class="f-row" data-jobs-all hidden><button type="button" data-jobs-act="all"></button></div></div>`;
  }

  /** Une ligne : deux lignes de texte (quoi et durée ; qui · pourquoi), une troisième pour une anomalie (orange) ou une explication (grise), le « × » seulement si le travail se coupe. */
  function lineHtml(l, t, V) {
    const cancel = l.cancel !== 'none',
      label = t(l.asked ? V.T.cancelAsked : V.T.cancelOne, {
        name: l.name
      });
    return `<li class="f-job" data-id="${esc(l.id)}" data-cancel="${l.cancel}"><div class="f-job-txt"><span>${esc(l.name)}<span class="f-job-dur"> — ${esc(l.dur)}</span></span>${l.by ? `<small>${esc(l.by)}</small>` : ''}${l.warn ? `<small class="f-job-warn">${esc(l.warn)}</small>` : ''}${l.note ? `<small>${esc(l.note)}</small>` : ''}</div>${cancel ? `<button type="button" class="f-job-x" data-jobs-act="one" data-job="${esc(l.id)}" aria-label="${esc(label)}" title="${esc(label)}"${l.asked ? ' disabled' : ''}>${X}</button>` : ''}</li>`;
  }

  /** Rend la carte vivante : lue, dessinée (seulement si elle change), relue toutes les 3 s ; les gestes. Ne lève jamais. */
  function live(env) {
    const {
      view,
      c,
      t
    } = env;
    const V = window.FrameJobsView,
      k = view.querySelector('[data-card="jobs"]');
    if (!k || !V) return;
    owner = k;
    let last = null,
      shown = '',
      busy = false,
      timer = 0;
    const me = () => c.identity?.().trigram || '',
      opts = () => ({
        t,
        me: me()
      }),
      stop = () => {
        clearInterval(timer);
        if (owner === k) {
          owner = null;
          c.jobsRow(null);
        }
      };
    /** Dessine (la liste lue, ou null : le lanceur ne la donne pas). N'écrit que ce qui change. */
    function paint(list) {
      last = list;
      if (!list) {
        // le lanceur ne donne pas la liste (plus ancien, ou refus) : la carte ne s'ouvre pas, la ligne de l'État le dit (jamais « aucun travail en cours »)
        if (!k.hidden) k.hidden = true;
        const row = {
          k: 'jobs',
          text: t(V.T.noList)
        };
        if (owner === k && shown !== 'none') c.jobsRow(row);
        shown = 'none';
        return;
      }
      const v = V.view(list, opts()),
        sig = JSON.stringify([v.sum, v.lines, v.cancellable >= 2]);
      if (sig !== shown) {
        shown = sig;
        k.querySelector('[data-jobs-sum]').textContent = v.sum;
        k.querySelector('[data-jobs-list]').innerHTML = v.lines.map(l => lineHtml(l, t, V)).join('');
        const all = k.querySelector('[data-jobs-all]');
        all.hidden = v.cancellable < 2;
        k.querySelector('[data-jobs-act="all"]').textContent = t(V.T.all);
        if (owner === k) c.jobsRow({
          k: 'jobs',
          text: t(V.T.title),
          sub: v.sum,
          go: 'card:jobs'
        });
      }
      if (k.hidden) k.hidden = false;
    }
    async function read() {
      if (!view.isConnected || !k.isConnected) return stop();
      if (document.hidden || busy) return;
      busy = true;
      let list = null;
      try {
        list = V.accept(await setup('regen/list'));
      } catch {
        list = null;
      }
      busy = false;
      if (k.isConnected) paint(list);
    }
    /** Envoie une annulation, dit un refus, relit la liste. */
    async function cancel(body) {
      const r = await setup('regen/job/cancel', {
        ...body,
        ...(body.id ? {
          via: 'list'
        } : {}),
        author: me()
      });
      if (!r) c.notify(t(V.T.failed), 'warn');
      else if (r.reason === 'forbidden') c.notify(V.refusal(r.cause, opts()) || t(V.T.failed), 'warn');
      else if (r.ok !== true) c.notify(t(V.T.gone), 'info');
      await read();
    }
    k.addEventListener('click', async e => {
      const b = e.target.closest('[data-jobs-act]');
      if (!b || b.disabled || !last) return;
      const v = V.view(last, opts());
      if (b.dataset.jobsAct === 'all') {
        const cut = v.lines.filter(l => l.cancel !== 'none' && !l.asked),
          rest = v.lines.filter(l => l.cancel === 'none' && !l.waiting).map(l => l.name);
        if (cut.length < 2) return;
        const ok = await c.ask([t(V.T.askAll, {
          n: cut.length
        }), ...cut.map(l => `${l.name} : ${l.effect}`.trim()), ...(rest.length ? [t(V.T.rest, {
          list: rest.join(', ')
        })] : [])], {
          ok: t(V.T.all),
          cancel: t(V.T.keep),
          focus: 'no'
        });
        if (ok) await cancel({
          all: true
        });
        return;
      }
      const id = b.dataset.job,
        l = v.lines.find(x => x.id === id);
      if (!l || l.cancel === 'none') return;
      if (l.cancel === 'clean' && !await c.ask([t(V.T.askOne), l.name, l.effect].filter(Boolean), {
          ok: t(V.T.okOne),
          cancel: t(V.T.keep),
          focus: 'no'
        })) return;
      await cancel({
        id
      });
    });
    const again = () => void read();
    document.addEventListener('visibilitychange', again);
    timer = setInterval(() => {
      if (!view.isConnected || !k.isConnected) {
        document.removeEventListener('visibilitychange', again);
        stop();
      } else read();
    }, EVERY_MS);
    read();
  }
  (window.SogSettingsParts ||= {}).jobs = {
    card,
    live
  };
})();
