// V3 frame — ce que la veille d'un vol DIT de ce qu'elle a demandé (le lot « le périmètre du vol donne le type de téléchargement », 28 déc. 2026 ; le cahier de l'ergonome, points 3 à 5).
// `needSay({ aerodb, t, notify, dismissNote, root, memory })` → `said({ need, taken })` : la fonction que `runNeed` (need_flight.js) appelle APRÈS `take`, avec ce que `need` a décidé et ce que `take` a rendu.
//   · un pays qui PART (`taken.started`) : une note flottante « Les données de {pays} se téléchargent, puis se préparent en fond, sans compte. » : la phrase du terrain habituel, LUE à sa source
//     (frame/lib/home_field.js, HOME_TX.building), jamais recopiée ; le téléchargement a de plus sa ligne dans les travaux (le lanceur) ;
//   · un échec (`taken.skipped`, motif `failed`) : la phrase du terrain habituel quand la demande n'est pas partie, « La préparation des données de {pays} n'a pas démarré. » (HOME_TX.notStarted, lue à sa source : sans
//     cause, sans texte du lanceur) en note d'alerte, avec « Réessayer » (HOME_TX.retry) : le geste du pilote REJOUE exactement les besoins qui ont échoué (need_memory.js les garde avec l'échec), rien de plus : un échec
//     n'élargit jamais le périmètre ;
//   · tout le reste (un poste occupé, une liste qui se prend au geste (`manual`) ou attend la case d'usage personnel (`not-personal`) : le lanceur les tient, ce n'est pas un échec ; un plafond, un refus d'office, pas de lanceur sur cet appareil, déjà demandé) : RIEN, et jamais un refus : aucun geste du pilote n'est refusé, le calcul de la route part
//     avec ce qui est là, et l'écran dit déjà « pas encore sur ce poste » là où il le disait.
// Le pays est nommé par `aerodb.zoneNames(zone)` (les quatre noms) ; une note par pays (la clé la remplace), jamais deux pour le même.
// Aucun minuteur, aucune écriture de la page ; le texte est résolu par `t` au moment de la note, dans la langue de l'appareil.
import {
  failedNeeds,
  failedZones,
  settle,
  zoneOfNeed,
  zonesOf
} from './need_memory.js?v=0';

export function needSay({
  aerodb,
  t,
  notify,
  dismissNote,
  root,
  memory,
  sent
} = {}) {
  const names = zone => {
    const n = aerodb()?.zoneNames?.(zone);
    return Array.isArray(n) && n.length ? n : [String(zone).toUpperCase()];
  };
  let tx = null; // HOME_TX, lu une fois à sa source
  const words = () => (tx ||= import(new URL('frame/lib/home_field.js', root).href).then(H => H.HOME_TX, () => null));
  const zoneOf = c => aerodb()?.reference?.preview?.(c)?.zone;
  const say = (H, zone, text, kind, key, action) => notify(t(text, {
    c: t(names(zone)),
    s: ''
  }), kind, {
    key,
    ...(action ? {
      action
    } : {})
  });
  async function said({
    taken
  } = {}) {
    if (!taken || typeof taken !== 'object') return;
    const H = await words();
    if (!H) return;
    for (const zone of zonesOf(taken.started)) {
      dismissNote?.(`need-failed-${zone}`);
      say(H, zone, H.building, 'info', `need-building-${zone}`);
    }
    // un échec : par pays, la phrase « n'a pas démarré » ; « Réessayer » seulement quand les besoins qui ont échoué sont gardés
    const doc = await memory?.read(),
      kept = doc?.failed?.needs ?? [];
    for (const zone of failedZones(taken, zoneOf)) {
      const mine = kept.filter(x => zoneOfNeed(x, zoneOf) === zone),
        snap = {
          key: doc?.failed?.key ?? '',
          mine
        };
      if (mine.some(x => x.job)) { // un travail parti qui a échoué chez l'éditeur : la phrase des travaux, jamais « n'a pas démarré »
        await said.jobFailed({
          zone,
          cause: mine.find(x => x.job)?.cause
        });
        continue;
      }
      say(H, zone, H.notStarted, 'warn', `need-failed-${zone}`, mine.length && typeof aerodb()?.reference?.take === 'function' ? {
        label: t(H.retry),
        run: () => retry(H, zone, snap)
      } : null);
    }
  }
  // le geste du pilote : exactement ce qui a échoué dans ce pays (les mêmes besoins, la même demande), rien de plus ; il dit toujours ce qui s'est passé. Il part COMME UN GESTE (`take(besoins, { gesture: true })` : ni la
  // mémoire de session d'AeroDB (`tried`), ni la garde d'office du lanceur : un geste n'est jamais refusé)
  // `snap` : les besoins lus QUAND LA NOTE EST DESSINÉE (le clic appelle `take` sans attendre : l'activation transitoire du navigateur dure de une à quelques secondes, et `memory.read()` attend la file des écritures)
  const snapOf = async zone => {
    const doc = await memory?.read();
    return {
      key: doc?.failed?.key ?? '',
      mine: (doc?.failed?.needs ?? []).filter(x => zoneOfNeed(x, zoneOf) === zone)
    };
  };
  async function retry(H, zone, snap) {
    const {
      key,
      mine
    } = snap || await snapOf(zone);
    if (!mine.length) return;
    const taken = await Promise.resolve(aerodb()?.reference?.take?.(mine, {
      gesture: true
    })).catch(() => null);
    if (taken) await settle(memory, key, mine, taken, zoneOf);
    if (taken) sent?.note(key, mine, taken, zoneOf);
    if (taken && zonesOf(taken.started).includes(zone)) return said({
      taken
    });
    if (taken && failedNeeds(mine, taken, zoneOf).length) return said({
      taken
    });
    // pas partie, sans échec : chaque mot fermé du lanceur dit SA cause (AeroDB, 29 déc. 2026 : auto-running, auto-nothing, auto-gave-up, auto-invalid, auto-limit ; l'ergonome, même jour) : le poste occupé « Un autre travail… » ;
    // le plafond (`auto-limit`) sa phrase, sans bouton ; « tourne déjà » et « rien à prendre » : rien (la ligne des travaux le dit ; ce n'est pas un refus) ; « abandon d'office » : « n'a pas démarré » AVEC « Réessayer »
    // (le geste passe la garde) ; « demande non admise » : la phrase d'échec des travaux, sans bouton ; tout autre mot (`tried`, un mot inconnu) : « n'a pas démarré », sans bouton
    const why = (Array.isArray(taken?.skipped) ? taken.skipped : []).map(s => s?.why),
      has = w => why.includes(w),
      again = await snapOf(zone),
      button = {
        label: t(H.retry),
        run: () => retry(H, zone, again)
      };
    if (taken && (taken.waiting?.length || has('busy'))) return say(H, zone, H.waiting, 'info', `need-failed-${zone}`);
    if (taken && has('auto-limit')) return say(H, zone, H.limited, 'info', `need-failed-${zone}`);
    if (taken && has('auto-invalid')) return said.jobFailed({
      zone,
      retry: false
    });
    if (taken && has('auto-gave-up')) return say(H, zone, H.notStarted, 'warn', `need-failed-${zone}`, button);
    // `manual` (la liste ne se prend qu'au geste du pilote : hélistations, pages du SIA) et `not-personal` (la case « usage personnel » n'est pas cochée) : le lanceur les TIENT, ce ne sont pas des échecs (AeroDB 977e9834b0, `HELD`) ; la demande n'est jamais repartie d'office, l'écran de la base dit déjà ce qui attend. RIEN.
    if (taken && (has('auto-running') || has('auto-nothing') || has('manual') || has('not-personal'))) return dismissNote?.(`need-failed-${zone}`);
    say(H, zone, H.notStarted, 'warn', `need-failed-${zone}`, taken ? null : button);
  }
  // un travail ACCEPTÉ (`started`) qui échoue ensuite chez l'éditeur (refus du site, 429, source en panne) : la fin est celle que la pastille des travaux a lue (frame/lib/need_kit.js l'écoute) ; la phrase est celle des travaux
  // (celle de la CAUSE que le lanceur a posée, frame/lib/job_cause_words.js lue par FrameJobsView.failSay ; sans cause ou `internal` : FrameJobsView.T.endFailed, « {travail} : échec. Signalez-le. », le nom du travail tel que la pastille le dit),
  // le bouton le même « Réessayer » (sauf pour `unreadable`, et `input` ne dit rien) : il rejoue exactement les besoins de ce pays
  said.jobFailed = async ({
    zone,
    name,
    cause,
    retry: again = true
  } = {}) => {
    const H = await words(),
      V = window.FrameJobsView,
      fs = V?.failSay?.(cause), // la phrase de la CAUSE (frame/lib/job_cause_words.js) ; `internal` ou sans cause : la phrase d'avant
      row = fs?.row ?? V?.T?.endFailed;
    if (!H || !Array.isArray(row) || fs?.silent || !zonesOf([zone]).length)
      return; // `input` : le module qui a reçu le geste le dit déjà
    // le nom du travail : celui de la pastille quand elle l'a dit ; au redémarrage, le même nom composé par la vue des travaux
    name ||= V.nameOf?.({
      set: 'base',
      verb: 'update',
      args: {
        zones: [zone],
        icao: '',
        level: 0,
        levels: []
      }
    }, {
      t
    }) ?? '';
    again &&= fs?.again !==
      false; // « Réessayer » suit la cause : pas pour `unreadable` (le même fichier ne change rien et charge le site)
    const snap = again ? await snapOf(zone) : null;
    notify(t(row, {
      name
    }), 'err', {
      key: `need-failed-${zone}`,
      ...(again ? {
        action: {
          label: t(H.retry),
          run: () => retry(H, zone, snap)
        }
      } : {})
    });
  };
  return said;
}
