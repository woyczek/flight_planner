/* La carte d'un écran qui ne se charge pas (SOG-0267, SOG-0985 : loadFailed — la cause, le diagnostic copiable, « Réessayer », la reprise de lui-même), sortie de frame/app.js en bloc (commit
 * de déplacement, 28 déc. 2026 : le plafond de taille, I65) : le même code, sans changement de comportement. Script classique : window.FrameLoadFailed.make({ ROOT, T, esc, t, notify,
 * launcherState, launcherStopped, launcherHere, metaFailed, recheckLauncher, relaunch, reloadApp, route }) rend loadFailed(box, id, e, href) ; ce que le cadre sait lui est passé (`launcherHere()` et
 * `reloadApp(cause)` sont des lecteurs : l'un change, l'autre est défini plus bas). */
(() => {
  'use strict';
  /** SOG-0267 : un écran qui ne se charge pas (un script du cadre ou un module). La carte dit la CAUSE et quoi faire — le lanceur de ce poste ne répond plus (la page n'est plus servie : adresse demandée sans réponse
   *  alors que la page vient d'une adresse locale), ou le réseau manque, ou une autre erreur dite telle quelle —, garde le diagnostic (écran, adresse demandée, réponse reçue, état du lanceur, erreur) derrière « Copier le
   *  diagnostic », et charge l'écran de lui-même au retour (toutes les 5 s tant que la carte est là et que l'adresse n'a pas changé, et à l'événement frame-launcher). */
  function make({
    ROOT,
    T,
    esc,
    t,
    notify,
    launcherState,
    launcherStopped,
    launcherHere,
    metaFailed,
    recheckLauncher,
    relaunch,
    reloadApp,
    route
  }) {
    async function loadFailed(box, id, e, href) {
      const at = location.hash;
      let answer = '';
      try {
        const r = await FramePageWait.probe(href);
        // le service worker répond 503 + x-sog-offline quand il n'a pas de copie et que le réseau ne répond pas : c'est « pas de réponse »
        answer = r.headers.get('x-sog-offline') ? 'no answer (the network does not answer and no copy is kept)' : `HTTP ${r.status}`;
      } catch (x) {
        answer = `no answer (${x?.message || x})`;
      }
      const noAnswer = answer.startsWith('no answer'),
        local = ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname),
        down = noAnswer && (local || launcherState() === 'down'),
        metaDown = metaFailed.has(id),
        bl = noAnswer ? null : await FramePageWait.blame(href, t).catch(() =>
          null), // SOG-0900 : le fichier qui échoue vraiment (le navigateur ne nomme que le module de tête)
        msg = metaDown ? t(T.loadMetaDown).replace('{m}', id) : down ? relaunch.loadDown(id, launcherStopped()) : noAnswer && navigator
        .onLine === false ? t(T.loadOffline, {
          m: id
        }) : t(T.loadErr, {
          m: id,
          e: String(e?.message || e).replaceAll(location.origin, '').replace(/\?retry=\d+/, '') // le chemin seul
        }),
        diag = Object.entries({
          screen: id,
          requested: href,
          answer,
          error: e?.message || e,
          ...(bl ? {
            files: bl.diag
          } : {}),
          launcher: launcherState(),
          page: `${location.origin}${location.pathname}${at.split('?')[0]}`, // la route seule : ce qui suit « ? » peut porter les jetons du retour d'IVAO (SOG-0986 C1)
          online: navigator.onLine,
          at: new Date().toISOString()
        }).map(([k, v]) => `${k}: ${v}`).join('\n');
      if (!box.isConnected || location.hash !== at) return;
      box.innerHTML = `<div class="f-card" role="alert" data-loadfail="${metaDown ? 'reload' : down ? 'launcher' : noAnswer ? 'offline' : 'error'}"><p>${esc(msg)}</p>${bl?.line ? `<p class="f-muted" data-dep>${esc(bl.line)}</p>` : ''}<details><summary>${esc(t(T.loadDetails))}</summary><pre>${esc(diag)}</pre></details>
      <p class="f-row">${metaDown ? `<button type="button" data-reload>${esc(t(T.loadReload))}</button>` : `<button type="button" data-retry>${esc(t(T.need.retry))}</button>`} <button type="button" data-copy>${esc(t(T.loadCopy))}</button></p></div>`;
      if (metaDown) box.querySelector('[data-reload]').onclick = () => reloadApp('reload: meta.js');
      const retry = () => {
        clearInterval(timer);
        window.removeEventListener('frame-launcher', onLauncher);
        if (box.isConnected && location.hash === at) route();
      };
      const onLauncher = ev => ev.detail?.state === 'up' && retry();
      const timer = metaDown ? 0 : setInterval(async () => {
        if (!box.isConnected || location.hash !== at) {
          clearInterval(timer);
          window.removeEventListener('frame-launcher', onLauncher);
          return;
        }
        if (!launcherHere())
          void recheckLauncher(); // SOG-0900 : la détection du démarrage a échoué (lanceur occupé) et « sans lanceur » restait pour la vie de la page : sa réponse relance l'écran (frame-launcher)
        try {
          const r = await FramePageWait.probe(href);
          if (r.ok) retry();
        } catch {
          /* toujours rien : on reste sur la carte */
        }
      }, 5000);
      if (!metaDown) window.addEventListener('frame-launcher', onLauncher);
      if (!metaDown) box.querySelector('[data-retry]').onclick = retry;
      box.querySelector('[data-copy]').onclick = async () => {
        // SOG-0468 (1) : la copie de frame/lib/clipboard.js (presse-papiers, puis execCommand, puis le diagnostic montré sélectionné dans un champ de la carte) et le dit : « copié »
        // seulement si c'est copié, sinon « copiez-le à la main » (la carte disait « copié » même quand les deux chemins échouaient)
        const card = box.querySelector('[data-loadfail]'),
          field = card?.querySelector('textarea[data-diagbox]') || card?.appendChild(Object.assign(document.createElement(
            'textarea'), {
            readOnly: true,
            hidden: true,
            rows: 9
          }));
        if (field && !field.hasAttribute('data-diagbox')) {
          field.dataset.diagbox = '';
          field.style.cssText =
            'width:100%;box-sizing:border-box;margin-top:6px;font:inherit'; // caché (hidden) tant que la copie réussit
        }
        const say = {
          ok: t(T.loadCopied),
          manual: t(T.loadCopyManual),
          box: field || null
        };
        try {
          await (await import(new URL('frame/lib/clipboard.js', ROOT).href)).copyAndTell({
            notify
          }, diag, say);
        } catch {
          // la bibliothèque n'a pas pu être chargée (hors ligne, pas encore gardée) : le même ordre ici
          let ok = false;
          try {
            await navigator.clipboard.writeText(diag);
            ok = true;
          } catch {
            const ta = document.createElement('textarea');
            ta.value = diag;
            ta.style.cssText = 'position:fixed;opacity:0';
            document.body.append(ta);
            ta.select();
            try {
              ok = document.execCommand('copy');
            } catch {
              ok = false;
            }
            ta.remove();
          }
          if (!ok && field) {
            field.value = diag;
            field.hidden = false;
            field.focus({
              preventScroll: true
            });
            field.select();
          }
          notify(ok ? say.ok : say.manual, ok ? 'ok' : 'warn');
        }
      };
    }
    return loadFailed;
  }
  window.FrameLoadFailed = {
    make
  };
})();
