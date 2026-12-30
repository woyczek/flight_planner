// V3 frame/lib (propriétaire : le cadre) — le document tenu OUVERT par un formulaire (l'ergonome, 30 déc. 2026 : « je ne veux pas un correctif propre à un module »).
//
// Le défaut : un écran qui reste ouvert sur un document (un compte rendu, l'atelier d'une mission, une fiche d'aéronef) ne sait pas que la couche de données l'a
// changé sous lui — une synchronisation qui a tiré ou fusionné le fichier, un conflit résolu, un autre onglet. Il montre toujours la version perdante, et « Enregistrer »
// la réécrit par-dessus la gagnante sans question. Cet outil est la règle commune de tout formulaire qui reste ouvert, avec ses mots, UNE fois :
//   · à l'ouverture, il garde la version LUE (sa valeur, son texte, sa date) ;
//   · quand le document change ailleurs (ctx.data.watch) : le formulaire non modifié et sans champ au focus est rechargé (note ordinaire « Modifié sur un autre appareil :
//     la version la plus récente est affichée. ») ; un champ au focus attend sa sortie (« jamais rien pendant la frappe ») ; un formulaire MODIFIÉ n'est pas touché :
//     note d'avertissement « … pendant votre saisie. » avec « Recharger », qui passe par la question du cadre (« Votre saisie sera perdue. ») ;
//   · à l'enregistrement : écriture CONDITIONNELLE (ctx.data.put avec expect : la copie gardée doit être celle qui a été lue) ; refusée, la question du cadre
//     « Enregistrer ma version » / « Annuler » (« Annuler » mis en avant) ; « Enregistrer ma version » remplace ET verse la version remplacée aux conflits (consultable, reprenable).
//
// API : heldDoc(ctx, path, { apply, dirty, text }) → { ready, value, save(next, { override }), reload(), stop() }
//   ctx      : le contexte du module (data, t, notify, ask, dismissNote) ; `path` est un chemin que son adaptateur peut lire et écrire.
//   apply(v) : le module redessine son formulaire avec la valeur v (null : le document n'existe plus) ; appelé seulement quand rien n'est en cours de saisie.
//   dirty()  : le formulaire a-t-il des modifications non enregistrées ? (absente : non)
//   text     : le document est un TEXTE (un fichier YAML) : la comparaison porte sur le texte ; sinon sur le updated_at (updatedAt) du JSON quand il en a un, sinon sur
//              le texte lu.
//   ready    : promesse résolue quand la version d'ouverture est lue. value : la version tenue (la dernière lue ou écrite).
//   since    : l'empreinte (doc.print) de la version sur laquelle une saisie reprise (un brouillon) a commencé ; si le document lu n'a plus cette empreinte, il a changé
//              depuis : l'avertissement « … pendant votre saisie » s'affiche tout de suite et save() pose la question du remplacement. Sans `since`, rien ne change.
//   print    : une empreinte courte (8 signes) de la version tenue — à ranger dans le brouillon, puis à redonner en `since` à la reprise.
//   save(next, { override }) → { ok, replaced?, stale?, cancelled? } : écrit `next` si le document est encore celui que le formulaire tient ; sinon pose la question ;
//     { override: true } saute la question (le module l'a déjà posée) et remplace. Un JSON dont la date n'a pas changé reçoit un updated_at neuf (sans lui, la
//     comparaison suivante serait aveugle).
//   reload() : relit le document, le tient, appelle apply ; stop() : fin du suivi (démontage de l'écran).
// Une couche de données qui ignore expect (un banc) écrit comme avant : la protection manque, rien d'autre. Banc : frame/store/test/index.html (A53).

const TX = Object.freeze({
  shown: ['Modifié sur un autre appareil : la version la plus récente est affichée.',
    'Changed on another device: the latest version is shown.',
    'Auf einem anderen Gerät geändert: Die neueste Version wird angezeigt.',
    'Modificado en otro dispositivo: se muestra la versión más reciente.'
  ],
  typing: ['Modifié sur un autre appareil pendant votre saisie.', 'Changed on another device while you were typing.',
    'Während Ihrer Eingabe auf einem anderen Gerät geändert.', 'Modificado en otro dispositivo mientras escribía.'
  ],
  typingGone: ['Supprimé sur un autre appareil pendant votre saisie. Enregistrer le recrée.',
    'Deleted on another device while you were typing. Saving creates it again.',
    'Während Ihrer Eingabe auf einem anderen Gerät gelöscht. Speichern legt es neu an.',
    'Eliminado en otro dispositivo mientras escribía. Guardar lo vuelve a crear.'
  ],
  reload: ['Recharger', 'Reload', 'Neu laden', 'Recargar'],
  lost: ['Votre saisie sera perdue.', 'Your input will be lost.', 'Ihre Eingabe geht verloren.', 'Se perderá lo que ha escrito.'],
  stale: ['Modifié sur un autre appareil depuis l’ouverture. Enregistrer remplace l’autre version ; elle reste consultable (conflits).',
    'Changed on another device since it was opened. Saving replaces the other version; it stays available (conflicts).',
    'Seit dem Öffnen auf einem anderen Gerät geändert. Beim Speichern wird die andere Version ersetzt; sie bleibt abrufbar (Konflikte).',
    'Modificado en otro dispositivo desde que se abrió. Guardar sustituye la otra versión; sigue disponible (conflictos).'
  ],
  gone: ['Supprimé sur un autre appareil depuis l’ouverture. Enregistrer le recrée.',
    'Deleted on another device since you opened it. Saving creates it again.',
    'Seit dem Öffnen auf einem anderen Gerät gelöscht. Speichern legt es neu an.',
    'Eliminado en otro dispositivo desde que lo abrió. Guardar lo vuelve a crear.'
  ],
  mine: ['Enregistrer ma version', 'Save my version', 'Meine Version speichern', 'Guardar mi versión'],
  cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar']
});

/** La date d'un enregistrement JSON (updated_at, updatedAt) ; '' sans date (la même règle que le magasin). */
const stampOf = rec => rec && typeof rec === 'object' ? String(rec.updated_at || rec.updatedAt || '') : '';
/** Un champ de saisie a-t-il le focus ? (une case, un curseur, un bouton ne sont pas une frappe) */
const typing = () => {
  const el = globalThis.document?.activeElement;
  return !!el && el.matches?.(
    'textarea, select, [contenteditable=""], [contenteditable="true"], input:not([type="checkbox"], [type="radio"], [type="range"], [type="button"], [type="submit"], [type="file"])'
  );
};

export function heldDoc(ctx, path, {
  apply = () => {},
  dirty = () => false,
  text = false,
  since
} = {}) {
  const key = `held:${path}`,
    tr = row => ctx.t(row);
  let held = null, // { value, text, stamp } : la version lue ou écrite en dernier
    warned = null, // le texte de la version dont l'avertissement est affiché
    behind =
    false, // une saisie reprise (since) commencée sur une version plus ancienne que celle tenue : l'enregistrement pose la question
    saving = false,
    again = false,
    waiting = null,
    stopped = false;
  const from = env => ({
      value: env ? env.value ?? null : null,
      text: env ? env.text ?? null : null,
      stamp: env && !text && typeof env.value === 'object' ? stampOf(env.value) : ''
    }),
    // la version a et la version b sont la même : le même texte, ou la même date quand les deux en ont une (une mise en forme différente n'est pas un changement)
    same = (a, b) => a.text === b.text || !!(a.stamp && a.stamp === b.stamp),
    // le même CONTENU, la date du document mise à part (updated_at / updatedAt de la racine) : une autre date sur les mêmes données n'est pas un changement qui vaille une question
    plain = v => JSON.stringify(v, (k, x) => x && typeof x === 'object' && !Array.isArray(x) ? Object.fromEntries(Object.entries(x).filter((
          [n]) => k !== '' || n !==
        'updated_at' && n !== 'updatedAt').sort(([a], [b]) => a < b ? -1 : 1)) :
      x), // la date du DOCUMENT (la racine) mise à part ; le tampon d'une ligne imbriquée est une donnée (une règle de fusion s'en sert)
    sameContent = (a, b) => a.text !== null && b.text !== null && (a.text === b.text || !text && a.value !== null && b.value !== null &&
      plain(a.value) === plain(b.value)),
    // la question de l'enregistrement sur une autre version : le document a-t-il été SUPPRIMÉ ailleurs (« Enregistrer le recrée ») ou changé (« remplace l'autre version »)
    askOver = async () => ctx.ask(tr((await read().catch(() => null))?.text === null ? TX.gone : TX.stale), {
        ok: tr(TX.mine),
        cancel: tr(TX.cancel),
        danger: true
      }),
      // ce que l'écriture conditionnelle attend de la copie gardée : sa date quand le document en a une, sinon son texte tel que lu (null : absent)
      expectOf = () => held.stamp ? held.stamp : {
        text: held.text
      },
      read = async () => from(await ctx.data.read(path)),
        // l'empreinte d'une version : sa date quand elle en a une, sinon son texte (la même règle que la comparaison) ; 8 signes hexadécimaux
        printOf = v => {
          let n = 5381;
          for (const c of String(v.stamp || v.text || '')) n = (n * 33 ^ c.charCodeAt(0)) >>> 0;
          return n.toString(16).padStart(8, '0');
        },
        /** L'avertissement « … pendant votre saisie. » avec « Recharger » (la question du cadre d'abord) ; document supprimé : la note seule (rien à recharger : le bouton
         *  ferait perdre la saisie pour afficher du vide ; le pilote enregistre, ce qui recrée, ou quitte par les sorties du formulaire ; l'ergonome, 30 déc. 2026). */
        warn = gone => ctx.notify(tr(gone ? TX.typingGone : TX.typing), 'warn', gone ? {
          key
        } : {
          key,
          action: {
            label: tr(TX.reload),
            run: async () => {
              if (!(await ctx.ask(tr(TX.lost), {
                  ok: tr(TX.reload),
                  cancel: tr(TX.cancel),
                  danger: true
                }))) return;
              await reload();
              ctx.dismissNote?.(key);
            }
          }
        });

  /** Le document a changé : relu, comparé à ce que le formulaire tient. */
  async function check() {
    if (stopped) return;
    if (saving) {
      again = true;
      return;
    }
    const cur = await read().catch(() => null);
    if (!cur || stopped || saving || same(cur, held)) return;
    if (sameContent(cur, held)) { // les mêmes données avec une autre date : la version tenue prend la date, rien n'est dit ni redessiné
      held = cur;
      return;
    }
    const gone = cur.text === null; // supprimé ailleurs : il n'y a pas de « version la plus récente » à afficher
    if (
      dirty()
    ) { // une saisie en cours : rien n'est écrasé ; l'avertissement dit où est la version la plus récente (ou que le document n'existe plus)
      // un document absent n'a pas de texte : sa marque propre (null est la marque de « aucun avertissement posé »)
      const mark = gone ? '\0gone' : cur.text;
      if (warned === mark) return;
      warned = mark;
      warn(gone);
      return;
    }
    if (typing()) return wait(); // jamais pendant la frappe d'un champ : à sa sortie
    held = cur;
    warned = null;
    behind = false;
    apply(cur.value);
    // supprimé : pas de note « la version la plus récente est affichée » (il n'y en a pas) — le module dit lui-même que le document n'existe plus
    if (!gone) ctx.notify(tr(TX.shown), 'info', {
      key
    });
  }
  /** Un champ a le focus : la relecture attend sa sortie (focusout), puis recommence. */
  function wait() {
    if (waiting || !globalThis.document) return;
    const out = () => setTimeout(() => {
      if (stopped || typing()) return; // le focus est passé dans un autre champ : on attend encore
      document.removeEventListener('focusout', out, true);
      waiting = null;
      check();
    }, 0);
    waiting = out;
    document.addEventListener('focusout', out, true);
  }
  /** Relit le document, le tient et redessine le formulaire (la saisie est abandonnée : l'appelant a posé la question). */
  async function reload() {
    held = await read();
    warned = null;
    behind = false;
    apply(held.value);
    return held.value;
  }
  const off = ctx.data.watch(path, () => {
    check();
  });
  const ready = read().then(v => {
    held = v;
    if (since !== undefined && since !== null && since !== printOf(
        v)) { // le brouillon repris a été commencé sur une autre version : dit tout de suite
      behind = true;
      warned = v.text === null ? '\0gone' : v.text;
      warn(v.text === null);
    }
    return api;
  });

  /** Enregistre `next` si le document est encore celui que le formulaire tient ; sinon la question du cadre, puis, sur « Enregistrer ma version », le remplace. */
  async function save(next, {
    override = false
  } = {}) {
    await ready;
    if (stopped) return {
      ok: false
    };
    saving = true;
    try {
      // une date qui n'a pas changé rendrait la comparaison suivante aveugle : le document écrit en prend une neuve
      const value = next && typeof next === 'object' && !Array.isArray(next) && held.stamp && stampOf(next) === held.stamp ? {
        ...next,
        updated_at: new Date().toISOString()
      } : next;
      // une saisie reprise sur une version plus récente que celle où elle a commencé : la même question que pour un refus ; remplacer garde la version arrivée
      if (behind && !override) {
        if (!(await askOver())) return {
          ok: false,
          stale: true,
          cancelled: true
        };
        override = true;
      }
      let r = await ctx.data.put(path, value, override ? {
        expect: expectOf(),
        override: true
      } : {
        expect: expectOf()
      });
      if (r?.stale) {
        // l'autre version a les mêmes données avec une autre date : rien à perdre, pas de question — l'écriture est refaite sur cette date
        const cur = await read().catch(() => null);
        if (cur && sameContent(cur, held)) {
          held = cur;
          r = await ctx.data.put(path, value, {
            expect: expectOf()
          });
        }
      }
      if (r?.stale) {
        if (!(await askOver())) return {
          ok: false,
          stale: true,
          cancelled: true
        };
        r = await ctx.data.put(path, value, {
          expect: expectOf(),
          override: true
        });
        if (r?.stale) return { // changé une troisième fois pendant la question : le module reprend (nouvelle question)
          ok: false,
          stale: true
        };
      }
      held = await read();
      warned = null;
      behind = false;
      ctx.dismissNote?.(key);
      return r?.replaced ? {
        ok: true,
        replaced: true
      } : {
        ok: true
      };
    } finally {
      saving = false;
      if (again) {
        again = false;
        check();
      }
    }
  }
  const api = {
    ready,
    get value() {
      return held ? held.value : null;
    },
    get print() {
      return behind ? since : held ? printOf(held) :
        ''; // un brouillon repris sur une version changée garde l'empreinte d'ORIGINE tant qu'il n'est ni rechargé ni enregistré
    },
    save,
    reload,
    stop() {
      stopped = true;
      off?.();
      if (waiting) document.removeEventListener('focusout', waiting, true);
      ctx.dismissNote?.(key);
    }
  };
  return api;
}
