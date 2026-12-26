// V3 frame/lib (propriétaire : frame) — la note « le lanceur ne répond pas » et les gestes qui attendent le lanceur (SOG-0208, SOG-0692 ; ctx.needLauncher, ctx.sayLauncher). Code sans
// stockage ; script classique (window.FrameLauncherNote), chargé avant app.js.
//
// API : create({ notify, dismissNote, text, recheck, state }) → { say(why, retry, together) }. `texts` : la table T.need du cadre (une ligne [fr, en, de, es] par raison none, down,
//   undeclared, lan (lue de busy.js, stLan, par `text`), stopped (l'arrêt voulu dans cet onglet, SOG-0984 : sans « Réessayer »), plus retry et back, déjà résolue en la langue par `notify`) ; `recheck()` cherche le lanceur de nouveau (vrai s'il répond) ; `state()` dit l'état connu du cadre.
//   say(why, retry, together) pose la note de la raison (la même pour tous les modules, UNE note : la clé « launcher-need ») ; « Réessayer » (none, down) cherche le lanceur : trouvé, il le dit
//   puis rappelle les gestes en attente, chacun une fois ; sinon la raison revient. Les gestes : le `retry` de needLauncher (il remplace le précédent) et ceux de ctx.sayLauncher
//   (`together` : tous gardés, plusieurs superpositions qui échouent ensemble). Une raison sans « Réessayer » (undeclared, lan, stopped) les oublie.
(function() {
  'use strict';
  window.FrameLauncherNote = {
    create({
      notify,
      dismissNote,
      text,
      recheck,
      state
    }) {
      let last = null;
      const together = new Set();
      const say = (why, retry, group = false) => {
        const again = why === 'none' || why === 'down';
        if (!again) {
          last = null;
          together.clear();
        } else if (typeof retry === 'function') {
          if (group) together.add(retry);
          else last = retry;
        }
        if (why === 'down') dismissNote(
          'launcher-gone'); // la raison, avec « Réessayer », dit déjà le départ : une seule note (SOG-0692)
        notify(text(why), 'warn', {
          key: 'launcher-need',
          ...(again ? {
            action: {
              label: text('retry'),
              run: async () => {
                if (!await recheck()) return say(why === 'down' || state() === 'down' ? 'down' : 'none');
                notify(text('back'), 'ok', {
                  key: 'launcher-need'
                });
                const all = [last, ...together].filter(Boolean);
                last = null;
                together.clear();
                for (const r of all) {
                  try {
                    await r();
                  } catch (e) {
                    console.error(e);
                  }
                }
              }
            }
          } : {})
        });
      };
      return {
        say
      };
    }
  };
})();
