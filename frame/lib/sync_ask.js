/* La question du lanceur avant d'envoyer ce qui supprime (SOG-0347 : askQuestion) et « Tout jeter et reprendre le dépôt » (discardAll), sorties de frame/app.js en bloc (commit de
 * déplacement, 28 déc. 2026 : le plafond de taille, I65) : le même code, sans changement de comportement. Script classique : window.FrameSyncAsk.make({ FD, notify, t, T, esc, modal, ask,
 * askSections, errText }) rend askQuestion(a) ; ce que le cadre sait lui est passé ; `askShown` (l'empreinte de la dernière question montrée) vit ici. */
(() => {
  'use strict';

  function make({
    FD,
    notify,
    t,
    T,
    esc,
    modal,
    ask,
    askSections,
    errText
  }) {
    let askShown = '';
    /** SOG-0347 (Q-0058) : le lanceur demande avant d'envoyer ce qui supprime, ou plus de vingt fichiers changés à la main. La liste des
     *  fichiers est montrée (des textes, échappés) ; « Envoyer » ou « Remettre comme dans le dépôt » répond pour CETTE liste (son empreinte) ;
     *  « Plus tard » ne la redemande pas avant qu'elle change ; le geste « Tout jeter et reprendre le dépôt » est dessous. */
    async function askQuestion(a) {
      if (!a || a.fingerprint === askShown) return;
      askShown = a.fingerprint;
      const what = [a.why.includes('delete') ? t(T.sync.askDel, {
        n: a.deletedTotal
      }) : '', a.why.includes('many') ? t(T.sync.askMany, {
        n: a.changedTotal,
        l: a.limit
      }) : ''].filter(Boolean).join(t(T.sync.askAnd));
      const sections = [{
        id: 'deleted',
        title: t(T.sync.askDeleted),
        lines: a.deleted
      }, {
        id: 'changed',
        title: t(T.sync.askChanged),
        lines: a.changed.filter(x => !a.deleted.includes(x))
      }].filter(g => g.lines.length);
      const pick = await modal(`<p>${esc(t(T.sync.askHead, {
      what
    }))}</p>${askSections({
      sections,
      note: t(T.sync.askNote)
    })}<div class="f-row"><button type="button" data-pick="send">${esc(t(T.sync.askSend))}</button><button type="button" data-pick="restore">${esc(t(T.sync.askRestore))}</button><button type="button" data-pick="later">${esc(t(T.sync.askLater))}</button></div><p><button type="button" data-pick="discard">${esc(t(T.sync.askDiscard))}</button></p>`,
        (m, close) => {
          m.querySelectorAll('[data-pick]').forEach(b => b.onclick = () => close(b.dataset.pick));
          m.querySelector('[data-pick=later]').focus(); // jamais « Envoyer » par défaut : une suppression envoyée ne se rattrape pas
        });
      if (pick === 'send' || pick === 'restore') {
        const r = await FD.answerAsk(pick, a.fingerprint);
        if (r.ask?.stale) {
          notify(t(T.sync.askStale), 'warn');
          askShown = '';
          return askQuestion(r.ask);
        }
        if (r.ok) notify(t(pick === 'send' ? T.sync.askSent : T.sync.askRestored), 'ok');
        else notify(t(T.sync.askFailed, {
          e: errText(r.message || 'launcher')
        }), 'err');
      } else if (pick === 'discard') await discardAll();
    }
    /** « Tout jeter et reprendre le dépôt » : le plan d'abord (ce qui serait perdu, ce qui reste), une question avec la liste, puis le geste pour
     *  cette liste. Un fichier non suivi n'est jamais supprimé ni écrasé : le lanceur refuse sinon. */
    async function discardAll() {
      const plan = await FD.discardPlan();
      if (!plan) return notify(t(T.sync.askFailed, {
        e: errText('launcher')
      }), 'err');
      if (plan.blocked.length) return notify(t(T.sync.discardBlocked, {
        n: plan.blocked.length
      }) + ' ' + plan.blocked.slice(0, 3).join(', '), 'warn');
      if (!plan.ok) return notify(errText(plan.message || 'launcher'), 'warn');
      const yes = await ask(t(T.sync.discardAsk, {
        n: plan.lostTotal,
        k: plan.kept,
        c: plan.commits ? t(T.sync.discardCommits, {
          c: plan.commits
        }) : ''
      }), {
        ok: t(T.sync.discardGo),
        sections: [{
          id: 'lost',
          title: t(T.sync.discardLost),
          lines: plan.lost
        }].filter(g => g.lines.length)
      });
      if (!yes) return;
      const r = await FD.discard(plan.fingerprint);
      if (r.ok) notify(t(T.sync.discardDone, {
        n: plan.lostTotal
      }), 'ok');
      else notify(t(T.sync.askFailed, {
        e: errText(r.message || 'launcher')
      }), 'err');
    }
    return askQuestion;
  }
  window.FrameSyncAsk = {
    make
  };
})();
