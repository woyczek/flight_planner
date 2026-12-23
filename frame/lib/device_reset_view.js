// « Tout réinitialiser sur cet appareil » (alpha 7) : la fenêtre du geste (Réglages › Appareil). Ce qui s'efface, et sur quelle origine, est dans device_reset.js ; ici,
// ce que le pilote voit : ce qui part, ce qui ne bouge pas, les refus (hors ligne, envois en attente) et le résultat quand la page ne redémarre pas.
//
// Règles (Sécurisation, 21 déc. 2026) : le bouton rouge ne prend PAS le focus à l'ouverture (le départ est sur « Annuler ») ; il n'agit que sur un geste réel de la
// personne (`event.isTrusted`) ; sur une origine partagée la fenêtre ne dit jamais « tout est effacé » (seul ce que la suite y a écrit l'est) ; le texte parle de « clés du
// poste », jamais de « secrets ».
import {
  originClass,
  resetDevice,
  unsavedMissions
} from './device_reset.js';

const TX = {
  title: ['Tout réinitialiser sur cet appareil ?', 'Reset everything on this device?', 'Alles auf diesem Gerät zurücksetzen?',
    '¿Restablecer todo en este dispositivo?'
  ],
  leaves: ['Sera effacé de cet appareil :', 'Erased from this device:', 'Wird von diesem Gerät gelöscht:',
    'Se borrará de este dispositivo:'
  ],
  profile: ['votre profil : trigramme {tri}, clés à ressaisir (jeton, météo, IVAO) ;',
    'your profile: trigram {tri}, keys to enter again (token, weather, IVAO);',
    'Ihr Profil: Trigramm {tri}, Schlüssel neu einzugeben (Token, Wetter, IVAO);',
    'su perfil: trigrama {tri}, claves que volver a introducir (token, meteorología, IVAO);'
  ],
  profileNone: ['votre profil : clés à ressaisir (jeton, météo, IVAO) ;', 'your profile: keys to enter again (token, weather, IVAO);',
    'Ihr Profil: Schlüssel neu einzugeben (Token, Wetter, IVAO);',
    'su perfil: claves que volver a introducir (token, meteorología, IVAO);'
  ],
  settings: ['vos réglages ;', 'your settings;', 'Ihre Einstellungen;', 'sus ajustes;'],
  missions: ['vos missions et brouillons gardés dans le navigateur ;', 'your missions and drafts kept in the browser;',
    'Ihre im Browser gehaltenen Missionen und Entwürfe;', 'sus misiones y borradores guardados en el navegador;'
  ],
  // les marques d'accord (s) sont résolues par ctx.t d'après {n} (frame/lib/plural.js) : « 1 document gardé », « 3 documents gardés »
  docs: ['{n} document(s) gardé(s) sur cet appareil ;', '{n} document(s) kept on this device;',
    '{n} Dokument(e) auf diesem Gerät gehalten;',
    '{n} documento(s) guardado(s) en este dispositivo;'
  ],
  caches: ['les cartes et bases gardées pour le hors ligne.', 'the charts and bases kept for offline use.',
    'die für offline gehaltenen Karten und Basen.',
    'los mapas y bases guardados para trabajar sin conexión.'
  ],
  stays: ['Ne sera pas touché : les données du poste (vols, verdicts, bases, cartes, clés du poste).',
    'Not touched: the data of the workstation (flights, verdicts, bases, charts, keys of the workstation).',
    'Nicht angetastet: die Daten des Rechners (Flüge, Urteile, Basen, Karten, Schlüssel des Rechners).',
    'No se tocará: los datos del equipo (vuelos, veredictos, bases, mapas, claves del equipo).'
  ],
  shared: ['Cette adresse est partagée avec d’autres sites : seul ce que la suite y a écrit est effacé.',
    'This address is shared with other sites: only what the suite wrote there is erased.',
    'Diese Adresse wird mit anderen Websites geteilt: nur was die Suite dort geschrieben hat, wird gelöscht.',
    'Esta dirección se comparte con otros sitios: solo se borra lo que la suite escribió en ella.'
  ],
  paired: ['Cet appareil devra être appairé de nouveau au poste.', 'This device will have to be paired with the workstation again.',
    'Dieses Gerät muss erneut mit dem Rechner gekoppelt werden.', 'Este dispositivo tendrá que emparejarse de nuevo con el equipo.'
  ],
  after: ['Ensuite la page redémarre sur le tutoriel.', 'Then the page restarts on the tutorial.',
    'Danach startet die Seite mit der Einführung neu.',
    'Después la página se reinicia con el tutorial.'
  ],
  // des missions modifiées que le navigateur tient seul (defaLocalStore:pending) : la confirmation les NOMME, avec les brouillons, et donne la sortie (« Enregistrer d'abord ») ;
  // ce n'est pas un refus : le geste sert à tout effacer
  // deux phrases sans marque d'accord : le pluriel espagnol de « misión » perd son accent (« misiones »), ce que « (es) » ne sait pas faire (K2331)
  unsavedOne: ['1 mission modifiée et vos brouillons ne sont enregistrés que dans ce navigateur : ils seront perdus.',
    '1 changed mission and your drafts are saved only in this browser: they will be lost.',
    '1 geänderte Mission und Ihre Entwürfe sind nur in diesem Browser gespeichert: Sie gehen verloren.',
    '1 misión modificada y sus borradores solo están guardados en este navegador: se perderán.'
  ],
  unsaved: ['{n} missions modifiées et vos brouillons ne sont enregistrés que dans ce navigateur : ils seront perdus.',
    '{n} changed missions and your drafts are saved only in this browser: they will be lost.',
    '{n} geänderte Missionen und Ihre Entwürfe sind nur in diesem Browser gespeichert: Sie gehen verloren.',
    '{n} misiones modificadas y sus borradores solo están guardados en este navegador: se perderán.'
  ],
  unsavedSome: ['Des missions modifiées et vos brouillons ne sont enregistrés que dans ce navigateur : ils seront perdus.',
    'Changed missions and your drafts are saved only in this browser: they will be lost.',
    'Geänderte Missionen und Ihre Entwürfe sind nur in diesem Browser gespeichert: Sie gehen verloren.',
    'Misiones modificadas y sus borradores solo están guardados en este navegador: se perderán.'
  ],
  saveFirst: ['Enregistrer d’abord', 'Save first', 'Zuerst speichern', 'Guardar primero'],
  goAnyway: ['Réinitialiser quand même', 'Reset anyway', 'Trotzdem zurücksetzen', 'Restablecer de todos modos'],
  cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
  go: ['Tout réinitialiser', 'Reset everything', 'Alles zurücksetzen', 'Restablecer todo'],
  close: ['Fermer', 'Close', 'Schließen', 'Cerrar'],
  sync: ['Synchroniser', 'Synchronise', 'Synchronisieren', 'Sincronizar'],
  reload: ['Recharger', 'Reload', 'Neu laden', 'Recargar'],
  offline: ['Hors ligne : rien n’a été effacé. La page ne pourrait pas se recharger. Revenez avec du réseau.',
    'Offline: nothing was erased. The page could not reload. Come back with a network.',
    'Offline: es wurde nichts gelöscht. Die Seite könnte nicht neu laden. Kommen Sie mit Netz zurück.',
    'Sin conexión: no se borró nada. La página no podría recargarse. Vuelva con red.'
  ],
  pending: ['{n} envoi(s) en attente : rien n’a été effacé. Synchronisez d’abord, puis recommencez.',
    '{n} waiting send(s): nothing was erased. Synchronise first, then try again.',
    '{n} wartende Sendung(en): es wurde nichts gelöscht. Zuerst synchronisieren, dann erneut versuchen.',
    '{n} envío(s) en espera: no se borró nada. Sincronice primero y vuelva a intentarlo.'
  ],
  // la vue ne ferme pas les bases des autres fenêtres : le profil et les réglages sont déjà effacés quand une base se révèle tenue ouverte, la phrase le dit
  blocked: [
    'Tout n’a pas pu être effacé : une autre fenêtre de la suite garde une base ouverte. Une partie l’est déjà (profil, réglages). Fermez cette fenêtre, puis recommencez.',
    'Not everything could be erased: another window of the suite holds a database open. Part of it is already gone (profile, settings). Close that window, then try again.',
    'Nicht alles ließ sich löschen: ein anderes Fenster der Suite hält eine Datenbank offen. Ein Teil ist schon gelöscht (Profil, Einstellungen). Schließen Sie dieses Fenster und versuchen Sie es erneut.',
    'No se pudo borrar todo: otra ventana de la suite tiene una base abierta. Una parte ya se borró (perfil, ajustes). Cierre esa ventana y vuelva a intentarlo.'
  ],
  forgetFailed: [
    'Cet appareil est vidé, mais le poste n’a pas pu être joint pour l’oublier. Sur le poste : Maintenance › Appareils connectés, retirez-le.',
    'This device is emptied, but the workstation could not be reached to forget it. On the workstation: Maintenance › Connected devices, remove it.',
    'Dieses Gerät ist geleert, aber der Rechner war nicht erreichbar, um es zu vergessen. Am Rechner: Wartung › Verbundene Geräte, entfernen Sie es.',
    'Este dispositivo está vaciado, pero no se pudo contactar con el equipo para olvidarlo. En el equipo: Mantenimiento › Dispositivos conectados, quítelo.'
  ]
};

/** Ce que la fenêtre dit de l'inventaire : { tri, docs } (rien n'est inventé : ce que le cadre sait). */
const inventory = async c => {
  const docs = typeof c.FD?.cached === 'function' ? (await Promise.resolve(c.FD.cached('')).catch(() => [])).length : 0;

  return {
    tri: String(c.identity?.()?.trigram || ''),
    docs
  };
};

/** Les envois en attente (écritures non parties + retenues) du magasin du cadre. */
const pendingOf = async c => {
  const s = await Promise.resolve(c.FD?.status?.()).catch(() => null);

  return (s?.pending || 0) + (s?.held || 0);
};

/** Ouvre la fenêtre. `c` : le contexte des Réglages (t, FD, identity, launcher, launcherRequest, reloadApp, esc). Rend une promesse (fin de la fenêtre). */
export async function openReset(c) {
  const t = (row, v) => c.t(row, v),
    esc = x => window.FrameEsc(x), // l'échappement du cadre : un seul pour toute la page (A598)
    cls = originClass(location),
    paired = !!c.launcher?.()?.lan,
    inv = await inventory(c);
  const m = document.createElement('div'),
    previous = document.activeElement;

  m.className = 'f-modal';
  m.dataset.deviceReset = '';
  const body = html => {
    m.innerHTML = `<div role="dialog" aria-modal="true" aria-labelledby="f-reset-title"><h2 id="f-reset-title">${esc(t(TX.title))}</h2>${html}</div>`;
  };
  const done = () => {
    m.remove();
    document.removeEventListener('keydown', key);
    previous?.focus?.();
  };
  const key = e => {
    if (e.key !== 'Escape') return;
    e.preventDefault();
    done();
  };
  const note = (text, buttons) => body(`<p class="f-msg" data-state="err" data-reset-note>${esc(text)}</p><div class="f-row">${buttons}</div>`);
  const confirm = () => {
    const un = unsavedMissions(),
      // la sauvegarde existante est la « Sauvegarde totale » de Paramètres › Maintenance (page V2, ?m=backup) : « Enregistrer d'abord » y mène (même onglet), il ne réinitialise rien
      canSave = !!un;

    body(`${un ? `<p class="f-msg" data-kind="warn" data-unsaved>${esc(un.n ? t(un.n === 1 ? TX.unsavedOne : TX.unsaved, {
      n: un.n
    }) : t(TX.unsavedSome))}</p>` : ''}<p><b>${esc(t(TX.leaves))}</b></p><ul>
      <li>${esc(inv.tri ? t(TX.profile, {
        tri: inv.tri
      }) : t(TX.profileNone))}</li>
      <li>${esc(t(TX.settings))}</li>
      <li>${esc(t(TX.missions))}</li>
      ${inv.docs ? `<li>${esc(t(TX.docs, {
        n: inv.docs
      }))}</li>` : ''}
      <li>${esc(t(TX.caches))}</li></ul>
      <p>${esc(t(TX.stays))}</p>${cls === 'shared' ? `<p>${esc(t(TX.shared))}</p>` : ''}${paired ? `<p>${esc(t(TX.paired))}</p>` : ''}
      <p class="f-muted">${esc(t(TX.after))}</p>
      <div class="f-row"><button type="button" data-no>${esc(t(TX.cancel))}</button>${canSave ? `<button type="button" data-save>${esc(t(TX.saveFirst))}</button>` : ''}<button type="button" class="f-danger" data-go>${esc(t(un ? TX.goAnyway : TX.go))}</button></div>`);
    m.querySelector('[data-no]').onclick = done;
    m.querySelector('[data-save]')?.addEventListener('click', e => {
      const to = new URL('apps/settings/maintenance.html?m=backup', window.SogSettingsKit?.ROOT || document.baseURI);

      // chemin et requête constants ; jamais ailleurs que sur cette origine (une racine posée par un autre script ne mène pas la page ailleurs)
      if (e.isTrusted && to.origin === location.origin) location.assign(to.href);
    });
    // le départ sur « Annuler » : le geste qui efface n'a jamais le focus à l'ouverture ; et il n'agit que sur un geste réel de la personne
    m.querySelector('[data-go]').onclick = e => e.isTrusted && run();
    m.querySelector('[data-no]').focus();
  };
  const run = async () => {
    const go = m.querySelector('[data-go]');

    if (go) go.disabled = true;
    const r = await resetDevice({
      env: {
        localStorage,
        sessionStorage,
        indexedDB,
        caches: globalThis.caches,
        serviceWorker: navigator.serviceWorker,
        root: window.SogSettingsKit?.ROOT || document.baseURI
      },
      loc: location,
      online: navigator.onLine,
      pending: () => pendingOf(c),
      paired,
      forget: async () => {
        const res = await c.launcherRequest?.('devices/forget-me', {
          method: 'POST'
        });

        return res?.status === 200 && res.body?.ok === true;
      },
      reload: () => typeof c.reloadApp === 'function' ? c.reloadApp('reload: reset device') : location.reload()
    });
    if (r.state === 'done') return;
    const close = `<button type="button" data-no>${esc(t(TX.close))}</button>`;

    if (r.state === 'offline') note(t(TX.offline), close);
    else if (r.state === 'pending') note(t(TX.pending, {
      n: r.n
    }), `${close}<button type="button" data-sync>${esc(t(TX.sync))}</button>`);
    else if (r.state === 'blocked') note(t(TX.blocked), close);
    else note(t(TX.forgetFailed), `<button type="button" data-reload>${esc(t(TX.reload))}</button>`);
    m.querySelector('[data-no]')?.addEventListener('click', done);
    m.querySelector('[data-sync]')?.addEventListener('click', async () => {
      await Promise.resolve(c.FD?.sync?.()).catch(() => null);
      done();
    });
    m.querySelector('[data-reload]')?.addEventListener('click', () => typeof c.reloadApp === 'function' ? c.reloadApp(
      'reload: reset device') : location.reload());
    (m.querySelector('[data-no]') || m.querySelector('[data-reload]'))?.focus();
  };

  document.addEventListener('keydown', key);
  document.body.append(m);
  // hors ligne ou avec des envois en attente : la fenêtre le dit tout de suite, sans proposer le geste (rien n'est touché)
  if (navigator.onLine === false) {
    note(t(TX.offline), `<button type="button" data-no>${esc(t(TX.close))}</button>`);
    m.querySelector('[data-no]').onclick = done;
    m.querySelector('[data-no]').focus();
    return;
  }
  const n = await pendingOf(c);

  if (n > 0) {
    note(t(TX.pending, {
      n
    }), `<button type="button" data-no>${esc(t(TX.close))}</button><button type="button" data-sync>${esc(t(TX.sync))}</button>`);
    m.querySelector('[data-no]').onclick = done;
    m.querySelector('[data-sync]').onclick = async () => {
      await Promise.resolve(c.FD?.sync?.()).catch(() => null);
      done();
    };
    m.querySelector('[data-no]').focus();
    return;
  }
  confirm();
}
