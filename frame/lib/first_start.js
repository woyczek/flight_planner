/* Premier démarrage d'un appareil (alpha 7, décisions de l'utilisateur et de l'ergonome du 21 déc. 2026) : un appareil NEUF démarre au niveau Découverte et
 * porte la marque « premier démarrage » (device/tutorial.json) ; un appareil DÉJÀ UTILISÉ garde le niveau qu'il avait.
 *
 * Pourquoi un fichier à part : jusqu'ici un appareil qui n'avait jamais choisi son niveau (pas de device/level.json) était au défaut, Courant. Passer ce défaut à
 * Découverte pour les appareils neufs ferait redescendre tous les autres en silence : leur niveau d'avant est donc ÉCRIT, une fois, avant que le défaut change.
 *
 * Ordre, qui ne bouge pas : (1) tout est LU d'abord, (2) la décision « neuf ou déjà passé » est prise sur ces lectures, (3) seulement alors, les écritures. Une
 * lecture qui échoue ne décide rien : un appareil utilisé ne doit jamais être pris pour un appareil neuf parce qu'IndexedDB a répondu une erreur.
 *
 * device/tutorial.json = { shown, done?, legacy? } : `shown` à la première ouverture d'un appareil neuf ; `done` quand le tutoriel est fini ou passé ; `legacy: true`
 * pour un appareil qui existait avant ce lot (marqué fait d'office). Dès que le fichier est là, l'appareil n'est plus jamais décidé de nouveau : un trigramme
 * réglé après le premier démarrage n'en fait pas un appareil « d'avant ».
 *
 * Preuves qu'un appareil a servi : une identité, la carte d'accueil de l'aide vue (`welcomed` dans device/help.json), un niveau choisi.
 * Script classique : window.FrameFirstStart. */
(() => {
  'use strict';

  const TUTORIAL = 'device/tutorial.json',
    LEVEL = 'device/level.json',
    IDENTITY = 'device/identity.json',
    HELP = 'device/help.json',
    NEW_LEVEL = 1, // Découverte, pour un appareil neuf
    USED_LEVEL = 2; // Courant : le défaut d'avant, gardé par les appareils qui servaient déjà

  const filled = doc => !!doc && typeof doc === 'object' && Object.keys(doc).length > 0;

  let settled = null; // la décision d'une page : prise une fois

  /** Lit les trois preuves puis décide ; écrit ensuite ce qu'il faut. Rend { fresh } : vrai tant que le tutoriel d'un appareil neuf n'est pas fait. */
  async function decide(own) {
    const mark = await own.get(TUTORIAL);

    if (filled(mark)) return {
      fresh: !mark.done
    };

    const [identity, help, level] = await Promise.all([own.get(IDENTITY), own.get(HELP), own.get(LEVEL)]),
      used = filled(identity) || !!help?.welcomed || filled(level);

    const stamp = new Date().toISOString();

    if (!used) {
      await own.put(TUTORIAL, {
        shown: stamp
      }); // une écriture refusée lève : la décision est retentie, rien n'est supposé

      return {
        fresh: true
      };
    }

    // le niveau d'avant d'abord : si l'écriture de la marque échoue ensuite, l'appareil reste décidable et le niveau écrit est déjà le bon
    if (!filled(level)) await own.put(LEVEL, {
      level: USED_LEVEL,
      updated_at: stamp
    });

    await own.put(TUTORIAL, {
      shown: stamp,
      done: stamp,
      legacy: true
    });

    return {
      fresh: false
    };
  }

  /** La décision de cette page (prise une fois) ; une erreur de lecture ou d'écriture ne décide rien et sera retentie au prochain chargement des documents. */
  function settle(own) {
    settled ||= decide(own).catch(error => {
      settled = null;
      console.error(error);

      return {
        fresh: false,
        unknown: true
      };
    });

    return settled;
  }

  /** Le tutoriel est fait (fini ou passé) : `done` est écrit dans device/tutorial.json, et la décision de la page n'attend plus de tutoriel. Une écriture refusée lève. */
  async function finish(own) {
    settled = Promise.resolve({
      fresh: false
    }); // d'abord : une page qui relit ses documents pendant l'écriture ne rouvre pas le tutoriel
    const mark = (await own.get(TUTORIAL)) || {};

    if (!mark.done) await own.put(TUTORIAL, {
      ...mark,
      done: new Date().toISOString()
    });
  }

  /** Le niveau de l'appareil : celui qu'il a (choisi, ou écrit par la décision), sinon Découverte. `valid` : la fonction du cadre qui garde un niveau de 1 à 3. */
  async function level(own, valid) {
    await settle(own);

    const doc = await own.get(LEVEL);

    return doc ? valid(doc.level) : NEW_LEVEL;
  }

  window.FrameFirstStart = Object.freeze({
    NEW_LEVEL,
    USED_LEVEL,
    settle,
    finish,
    level
  });
})();
