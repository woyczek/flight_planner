// V3 frame — l'écran #conflicts : les fichiers modifiés ici et ailleurs en même temps, et les écritures refusées. Script classique chargé à la
// première ouverture de l'écran (frame/app.js, LAZY.conflicts) ; sorti d'app.js pour son plafond (I65, SOG-0678). Il ne connaît que ce que le
// cadre lui donne : la couche de données, la traduction, l'échappement, la date de l'appareil, les notifications.
(() => {
  'use strict';
  const C = {
    title: ['Conflits', 'Conflicts', 'Konflikte', 'Conflictos'],
    intro: [
      'Fichiers modifiés ici et ailleurs en même temps : la version la plus récente a été gardée ; l’autre est ici, vous pouvez la reprendre.',
      'Files changed here and elsewhere at the same time: the newest version was kept; the other one is here, you can take it back.',
      'Hier und anderswo gleichzeitig geänderte Dateien: die neueste Version wurde behalten; die andere ist hier, Sie können sie zurücknehmen.',
      'Archivos modificados aquí y en otro lugar a la vez: se conservó la versión más reciente; la otra está aquí, puede recuperarla.'
    ],
    none: ['Aucun conflit.', 'No conflict.', 'Kein Konflikt.', 'Ningún conflicto.'],
    all: ['Montrer aussi les conflits déjà vus', 'Also show conflicts already seen', 'Auch gesehene Konflikte zeigen',
      'Mostrar también los conflictos ya vistos'
    ],
    lostLocal: ['Version écartée : celle de cet appareil', 'Set aside: this device’s version', 'Verworfen: die Version dieses Geräts',
      'Descartada: la versión de este dispositivo'
    ],
    lostRemote: ['Version écartée : celle d’un autre appareil', 'Set aside: another device’s version',
      'Verworfen: die Version eines anderen Geräts', 'Descartada: la versión de otro dispositivo'
    ],
    kept: ['Version gardée', 'Kept version', 'Behaltene Version', 'Versión conservada'],
    refused: ['Écriture refusée : {p} — reprendre ou écarter', 'Write refused: {p} — take it back or set it aside',
      'Schreibvorgang abgelehnt: {p} — zurücknehmen oder verwerfen', 'Escritura rechazada: {p} — recuperarla o descartarla'
    ],
    refusedWhy: ['Refusée par {s} : {w}. Rien n’a été écrit ; voici ce qui devait l’être.',
      'Refused by {s}: {w}. Nothing was written; here is what was to be.',
      'Abgelehnt von {s}: {w}. Nichts wurde geschrieben; hier ist, was geschrieben werden sollte.',
      'Rechazada por {s}: {w}. No se escribió nada; esto es lo que debía escribirse.'
    ],
    refusedDel: ['(une suppression)', '(a deletion)', '(eine Löschung)', '(una eliminación)'],
    restore: ['Reprendre cette version', 'Take this version back', 'Diese Version zurücknehmen', 'Recuperar esta versión'],
    seen: ['Vu', 'Seen', 'Gesehen', 'Visto'],
    allSeen: ['Tout marquer comme vu ({n})', 'Mark all as seen ({n})', 'Alle als gesehen markieren ({n})',
      'Marcar todo como visto ({n})'
    ],
    diff: ['Ce qui diffère (− écartée, + gardée)', 'What differs (− set aside, + kept)',
      'Was sich unterscheidet (− verworfen, + behalten)', 'Lo que difiere (− descartada, + conservada)'
    ],
    emptyText: ['(vide)', '(empty)', '(leer)', '(vacío)'],
    sameText: ['(les deux versions disent la même chose)', '(both versions say the same thing)', '(beide Versionen sagen dasselbe)',
      '(las dos versiones dicen lo mismo)'
    ],
    restored: ['Version reprise : elle partira à la prochaine synchronisation.',
      'Version taken back: it will leave at the next synchronisation.',
      'Version zurückgenommen: sie geht bei der nächsten Synchronisation hinaus.',
      'Versión recuperada: saldrá en la próxima sincronización.'
    ],
    // aucun dépôt rattaché (FrameData.status().noRepo, K1750) : rien ne part, la version reprise reste sur ce poste
    restoredHere: ['Version reprise : elle est enregistrée sur ce poste.', 'Version taken back: it is saved on this workstation.',
      'Version zurückgenommen: sie ist auf diesem Rechner gespeichert.', 'Versión recuperada: queda guardada en este equipo.'
    ]
  };
  /** Le texte d'une version dans l'écran des conflits : « (vide) » quand il n'y a rien (jamais un bloc blanc sans un mot). */
  const shownText = (t, v) => v == null || !String(v).trim() ? t(C.emptyText) : String(v);
  /** Les lignes qui diffèrent entre la version gardée et l'écartée (plus longue sous-suite commune, 400 lignes au plus de chaque côté, 80 lignes dites) :
   *  « − » la ligne de l'écartée, « + » celle de la gardée ; les fins de ligne ne comptent pas. « (les deux versions disent la même chose) » quand rien ne diffère. */
  function diffText(t, kept, lost) {
    const split = v => (v == null ? '' : String(v)).replace(/\r\n?/g, '\n').split('\n').slice(0, 400),
      A = split(lost),
      B = split(kept),
      n = A.length,
      m = B.length,
      L = Array.from({
        length: n + 1
      }, () => new Array(m + 1).fill(0));
    for (let i = n - 1; i >= 0; i--)
      for (let j = m - 1; j >= 0; j--) L[i][j] = A[i] === B[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
    const out = [];
    let i = 0,
      j = 0;
    while (i < n || j < m) {
      if (i < n && j < m && A[i] === B[j]) {
        i++;
        j++;
      } else if (j < m && (i >= n || L[i][j + 1] > L[i + 1][j])) out.push(`+ ${B[j++]}`);
      else out.push(`− ${A[i++]}`);
    }
    return out.length ? out.slice(0, 80).join('\n') + (out.length > 80 ? '\n…' : '') : t(C.sameText);
  }
  async function render(deps, view, all = false) {
    const {
      FD,
      t,
      esc,
      tz,
      notify
    } = deps;
    const every = await FD.conflicts(),
      unseen = every.filter(c => !c.seen).length, // le compte de la carte Synchronisation : les non vus, tous
      list = every.filter(c => all || !c.seen).sort((a, b) => String(b.at).localeCompare(String(a.at)));
    view.innerHTML = `<h1>${esc(t(C.title))}</h1><p class="f-muted">${esc(t(C.intro))}</p><label class="f-check"><input type="checkbox" data-all ${all ? 'checked' : ''}>${esc(t(C.all))}</label>${unseen ? `<div class="f-row"><button type="button" data-allseen>${esc(t(C.allSeen, { n: unseen }))}</button></div>` : ''}${list.length ? list.map(c => `<div class="f-card" data-id="${c.id}">${c.side === 'refused' ? `<b>${esc(t(C.refused, { p: c.path }))}</b> <span class="f-muted">${esc(tz('fmtDateZ', c.at))}</span><p class="f-muted">${esc(t(C.refusedWhy, { s: c.by || '?', w: c.why || '?' }))}</p><details><summary>${esc(c.path)}</summary><pre>${esc(c.lost || t(C.refusedDel))}</pre></details>` : `<b>${esc(c.path)}</b> <span class="f-muted">${esc(tz('fmtDateZ', c.at))}</span><details><summary>${esc(t(c.side === 'local' ? C.lostLocal : C.lostRemote))}</summary><pre>${esc(shownText(t, c.lost))}</pre></details><details><summary>${esc(t(C.kept))}</summary><pre>${esc(shownText(t, c.kept))}</pre></details><details><summary>${esc(t(C.diff))}</summary><pre data-diff>${esc(diffText(t, c.kept, c.lost))}</pre></details>`}<div class="f-row">${c.restored ? '' : `<button type="button" class="primary" data-restore>${esc(t(C.restore))}</button>`}${c.seen ? '' : `<button type="button" data-seen>${esc(t(C.seen))}</button>`}</div></div>`).join('') : `<p class="f-card">${esc(t(C.none))}</p>`}`;
    view.querySelector('[data-all]').onchange = e => render(deps, view, e.target.checked);
    view.onclick = async e => {
      if (e.target.closest(
          '[data-allseen]')) { // tous les non vus d'un coup (les anciens conflits d'un appareil) : « Vu » sur chacun
        for (const c of (await FD.conflicts()).filter(x => !x.seen)) await FD.conflictSeen(c.id);
        return render(deps, view, all);
      }
      const card = e.target.closest('[data-id]');
      if (!card) return;
      const id = +card.dataset.id;
      if (e.target.closest('[data-restore]')) {
        await FD.restore(id);
        notify(t((await FD.status()).noRepo ? C.restoredHere : C.restored), 'ok');
      } else if (e.target.closest('[data-seen]')) await FD.conflictSeen(id);
      else return;
      render(deps, view, all);
    };
  }

  window.SogConflicts = {
    render
  };
})();
