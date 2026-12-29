// V3 cadre — « Terrain habituel » (alpha 7, décision de l'ergonome du 21 déc. 2026) : UN bloc, deux endroits (Réglages › Identité et la
// carte 3 du premier démarrage), jamais deux formulaires. Le champ est le champ de terrain commun du cadre (ad_field.js) ; le terrain est
// gardé sur l'appareil avec l'identité (device/identity.json, clé `home`), jamais synchronisé, effacé par « Tout réinitialiser ».
// Forme FINALE de l'ergonome (21 déc. 2026, après le mot de l'utilisateur) : SEUL un terrain CONNU s'enregistre (la liste livrée ou la base du poste : un
// choix dans la liste, ou un code entier tapé qui répond à UN terrain connu) ; son pays entre alors dans les pays du poste et se construit en fond
// (AeroDB.reference.add), sans bouton. Un texte qui n'est pas un terrain connu n'est JAMAIS enregistré et jamais refusé en silence : il reste dans le champ,
// et la ligne sous le champ dit « Terrain inconnu : choisissez-le dans la liste. » (la ligne `unknown` d'ad_field.js) ; le terrain enregistré avant reste,
// sans aucun effet. Base illisible : la phrase existante d'ad_field.js, rien n'est enregistré. Pays non construit sur ce poste (SOG-0983 : aerodb.lookup dit « indisponible », raison zone-not-built, base nue comprise) : le code est enregistré, rien n'est marqué, la ligne du champ le dit ; le champ ne garde aucune lecture locale de l'état. Liste illisible ET pas de base : le champ est éteint avec sa
// raison (le terrain habituel est facultatif). Aucun pays n'est déduit d'un préfixe. Le vider ne retire aucun pays. Sans AeroDB.reference, rien n'est promis.
//
//   homeHtml(t, esc, value)       le dessin du bloc (champ, liste, phrase) ; `t` : la traduction du cadre, `esc` : l'échappement
//   mountHome(root, o)            → { stop } ; o = { t, aerodb, value, save(code) → Promise, canBuild?() }
//                                 canBuild() : vrai quand un lanceur sert CET appareil (poste, pas un appareil appairé) : la phrase de sortie dit alors « se téléchargent depuis …, puis se préparent en fond »,
//                                 sinon « se préparent sur un poste avec le lanceur, pas sur cet appareil » : jamais une promesse que l'appareil ne tient pas
// UN geste, à la SORTIE du champ (24 déc. 2026, règle « jamais rien pendant la frappe », K3072) : à la frappe seule la liste locale suit ; à `change` (ou au choix dans la liste) commit() enregistre le terrain,
// demande son pays (`reference.add`) et dit ce qui SE PASSE d'après la réponse : se téléchargent, déjà sur ce poste, se prépare sur un poste avec le lanceur, un travail tourne (rien de demandé : « Réessayer » dans le bloc), pas démarré (une note, « Réessayer »). À l'ouverture du
// bloc, le terrain déjà enregistré ne dit qu'un FAIT (déjà sur ce poste, ou se prépare ailleurs) et ne lance rien.
//                                 save(code) écrit le terrain ('' pour le vider) ; refusé tant que le texte n'a pas la forme d'un code
import {
  createAdField
} from './ad_field.js';
import {
  isIcao
} from './adnames.js';

export const HOME_TX = {
  label: ['Terrain habituel', 'Home airfield', 'Heimatflugplatz', 'Aeródromo habitual'],
  hint: ['Le terrain d’où vous partez le plus souvent. Il reste sur cet appareil et ne sert qu’à préparer les données de son pays.',
    'The airfield you most often fly from. It stays on this device and only prepares the data of its country.',
    'Der Flugplatz, von dem Sie meistens starten. Er bleibt auf diesem Gerät und bereitet nur die Daten seines Landes vor.',
    'El aeródromo del que más sale. Se queda en este dispositivo y solo prepara los datos de su país.'
  ],
  // la ligne `unknown` du champ commun pour CE montage (ad_field.js, host.texts), et la même phrase pour un texte qui n'est pas encore un code entier
  unknown: ['Terrain inconnu : choisissez-le dans la liste.', 'Unknown airfield: choose it from the list.',
    'Unbekannter Flugplatz: Wählen Sie ihn aus der Liste.', 'Aeródromo desconocido: elíjalo en la lista.'
  ],
  // la liste livrée ET la base manquent : le champ est éteint, la raison écrite une fois
  unreadable: ['Liste des aérodromes illisible sur cette installation : renseignez-le plus tard dans Réglages › Identité.',
    'The list of airfields cannot be read on this installation: fill it in later in Settings › Identity.',
    'Die Liste der Flugplätze ist auf dieser Installation nicht lesbar: Tragen Sie ihn später unter Einstellungen › Identität ein.',
    'La lista de aeródromos no se puede leer en esta instalación: indíquelo más tarde en Ajustes › Identidad.'
  ],
  // le texte d'exemple du champ : un code OU un nom (on peut taper « Rennes »)
  example: ['Code OACI ou nom', 'ICAO code or name', 'ICAO-Code oder Name', 'Código OACI o nombre'],
  listLabel: ['Terrains proposés', 'Suggested airfields', 'Vorgeschlagene Flugplätze', 'Aeródromos propuestos'],
  // la phrase de SORTIE du champ (l'ergonome, 24 déc. 2026) : elle dit ce qui SE PASSE, d'après la réponse de `reference.add`, jamais ce qui va se passer ; {s} = « depuis {sites} » quand AeroDB les connaît, sinon rien
  building: ['Les données de {c} se téléchargent{s}, puis se préparent en fond, sans compte.',
    'The data of {c} is downloading{s}, then gets prepared in the background, with no account.',
    'Die Daten von {c} werden{s} heruntergeladen und dann im Hintergrund vorbereitet, ohne Konto.',
    'Los datos de {c} se están descargando{s} y luego se preparan en segundo plano, sin cuenta.'
  ],
  // un travail tourne déjà sur ce poste (`busy` ; le plafond `auto-limit` a sa phrase `limited`, `auto-refused` dit « n'a pas démarré » : même cause que dans la note de la veille) : le pays est en ATTENTE (l'ergonome, 24 déc. 2026) : le terrain habituel est une entrée de `need`
  // (rôle `home`), la veille du cadre (need_flight.js) le redemande d'elle-même quand le poste est libre ; aucun bouton, rien à faire
  waiting: ['Un autre travail est en cours sur ce poste. Les données de {c} se prépareront ensuite.',
    'Another job is running on this workstation. The data of {c} will be prepared afterwards.',
    'Auf diesem Rechner läuft ein anderer Auftrag. Die Daten von {c} werden danach vorbereitet.',
    'Hay otro trabajo en curso en este equipo. Los datos de {c} se prepararán después.'
  ],
  // le plafond des demandes automatiques (`auto-limit`, le lanceur) : ce n'est pas un autre travail, c'est SA cause (l'ergonome, 29 déc. 2026) ; sans bouton tant que le plafond tient
  limited: ['Trop de téléchargements demandés pour l’instant : réessayez plus tard.',
    'Too many downloads requested for now: try again later.',
    'Im Moment wurden zu viele Downloads angefordert: Versuchen Sie es später erneut.',
    'Demasiadas descargas solicitadas por ahora: inténtelo más tarde.'
  ],
  retry: ['Réessayer', 'Retry', 'Wiederholen', 'Reintentar'],
  // la demande n'est pas partie (erreur) : UNE note flottante avec « Réessayer », et dans le bloc la ligne neutre, sans cause, sans chemin, sans texte du lanceur
  notStarted: ['La préparation des données de {c} n’a pas démarré.', 'The preparation of the data of {c} has not started.',
    'Die Vorbereitung der Daten von {c} wurde nicht gestartet.', 'La preparación de los datos de {c} no se ha iniciado.'
  ],
  notYet: ['Les données de {c} ne sont pas encore sur ce poste.', 'The data of {c} is not yet on this workstation.',
    'Die Daten von {c} sind noch nicht auf diesem Rechner.', 'Los datos de {c} aún no están en este equipo.'
  ],
  from: [' depuis {s}', ' from {s}', ' von {s}', ' desde {s}'],
  already: ['Les données de {c} sont déjà sur ce poste.', 'The data of {c} is already on this workstation.',
    'Die Daten von {c} sind schon auf diesem Rechner.',
    'Los datos de {c} ya están en este equipo.'
  ],
  elsewhere: ['Les données de {c} se préparent sur un poste avec le lanceur, pas sur cet appareil.',
    'The data of {c} is prepared on a workstation with the launcher, not on this device.',
    'Die Daten von {c} werden auf einem Rechner mit Starter vorbereitet, nicht auf diesem Gerät.',
    'Los datos de {c} se preparan en un equipo con el lanzador, no en este dispositivo.'
  ]
};

/** Le dessin du bloc : le champ, sa liste (posée par-dessus la page), la phrase de sortie. */
export const homeHtml = (t, esc, value) => `<div class="f-home" data-home>
  <label class="f-field">${esc(t(HOME_TX.label))}<input data-k="home" value="${esc(value || '')}" maxlength="40" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="${esc(t(HOME_TX.example))}" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="home-adsug"><small data-adline="home"></small></label>
  <div class="f-home-sug" id="home-adsug" data-adsug role="listbox" aria-label="${esc(t(HOME_TX.listLabel))}" hidden></div>
  <p class="f-muted" data-home-hint>${esc(t(HOME_TX.hint))}</p>
  <p class="f-muted" data-home-says aria-live="polite"></p>
  <p data-home-personal hidden></p></div>`;

/** Ce que l'appareil SAIT d'un terrain connu, sans rien lancer (`reference.preview`, synchrone) : « déjà sur ce poste » ou « se prépare sur un poste avec le lanceur » ; '' sinon (AeroDB ne dit rien : pas de nom de pays,
 *  ou un pays sans zone au catalogue — `can` faux). Dite à l'ouverture du bloc pour le terrain déjà enregistré : un fait, jamais une promesse. */
function factFor(t, ref, code, build) {
  const p = typeof ref?.preview === 'function' ? ref.preview(code) : null;

  if (!p?.name || !p.can) return '';

  const c = t(p.name);

  return p.already ? t(HOME_TX.already, {
    c
  }) : build === false ? t(HOME_TX.elsewhere, {
    c
  }) : '';
}

/** Le montage en cours de chaque nœud : une vue dessinée deux fois remonte le bloc sur le même nœud (les écoutes sont sur lui), le premier montage est défait avant. */
const MOUNTED = new WeakMap();

/** Branche le bloc posé dans `root` (par homeHtml). Un seul montage par bloc ; stop() défait les écoutes. */
export function mountHome(root, o) {
  MOUNTED.get(root)?.stop();
  const t = (row, v) => o.t(row, v),
    ref = () => o.aerodb?.reference,
    input = () => root.querySelector('[data-k="home"]'),
    says = () => root.querySelector('[data-home-says]'),
    code = () => String(input()?.value || '').trim().toUpperCase();
  let last = String(o.value || '').toUpperCase(),
    gone = false,
    off = false; // la liste est illisible et la base manque : le champ est éteint, la phrase n'écrit plus par-dessus la raison
  /** La phrase sous le champ, écrite seulement si elle change (jamais pendant la frappe : à la sortie du champ, ou à l'ouverture du bloc). */
  const draw = text => {
    const el = says();
    if (el && !off && el.textContent !== text) el.textContent = text;
  };
  /** « Demande non admise » (`auto-invalid`) : la phrase d'échec des travaux (FrameJobsView.T.endFailed, lue à sa source, le nom du travail tel que la vue des travaux le compose), '' si elle manque. */
  const failedJob = zone => {
    const V = window.FrameJobsView,
      row = V?.T?.endFailed;
    if (!Array.isArray(row) || !zone) return '';
    const name = V.nameOf?.({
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
    return t(row, {
      name
    });
  };
  const build = () => typeof o.canBuild !== 'function' || o.canBuild() !== false;
  /** Un terrain de la liste livrée est CONNU même sans base sur cet appareil (ou quand la base du poste ne l'a pas) : le champ en demande d'abord la liste (`reference.preview`), puis
   *  la base. Sans cela, un appareil neuf (aucune base) ne pourrait choisir aucun terrain : « non vérifié : base indisponible ». */
  const lookup = async c => {
    const p = ref()?.preview?.(c);
    if (p?.airport) return {
      state: 'found',
      place: {
        ...p.airport,
        icao: c
      }
    };
    const A = o.aerodb,
      r = await Promise.resolve(typeof A?.lookup === 'function' ? A.lookup(c) : Promise.resolve(A?.coords?.(c)).then(place => place ? {
        state: 'found',
        place
      } : {
        state: 'absent'
      })).catch(() => null);

    // UNE seule lecture de l'état, celle du champ commun (SOG-0983, l'ergonome, 25 déc. 2026) : la réponse d'aerodb.lookup, telle quelle — trouvé, absent (un pays tenu ou un indicatif réservé),
    // indisponible pour « pays non construit » (le code est gardé) ou pour une autre raison (« non vérifié », rien n'est enregistré). Sans base, lookup applique la même règle d'après la liste livrée.
    return r || {
      state: 'down'
    };
  };
  const F = createAdField({
    ctx: {
      t,
      aerodb: o.aerodb ? new Proxy(o.aerodb, {
        get: (a, k) => k === 'lookup' ? lookup : a[k]
      }) : o.aerodb
    },
    body: () => gone || !root.isConnected ? null : root,
    gone: () => gone || !root.isConnected,
    keys: ['home'],
    idPrefix: 'home-sug',
    texts: {
      unknown: HOME_TX.unknown
    }
  });

  /** L'état de la ligne de nom du champ POUR le code tapé (un état gardé d'un autre code ne compte pas) : 'found', 'unknown', 'unavailable' ou ''. */
  const lineState = () => {
    const l = root.querySelector('[data-adline]');
    return l && l.dataset.code === code() ? l.dataset.state || '' : '';
  };

  /** SOG-0983 : la ligne du champ dit « ce pays n'est pas encore sur ce poste » pour le code tapé : le code est gardé et enregistré, sans marque ni avertissement. */
  const unbuilt = () => {
    const l = root.querySelector('[data-adline]');
    return !!l && l.dataset.code === code() && l.dataset.state === 'unavailable' && l.dataset.why === 'unbuilt';
  };

  /** Le geste du pilote : un terrain choisi dans la liste, ou le champ quitté ou validé. Seul un terrain CONNU s'enregistre ; le vider est permis (il ne retire aucun pays). */
  async function commit() {
    const el = input(),
      v = code();
    if (!el || v === last) return;
    if (v) {
      if (isIcao(v)) await F.known(v);
      if (code() !== v) return;
      if (lineState() !== 'found' && !unbuilt()) {
        // un texte qui n'est pas un terrain connu : jamais enregistré, jamais refusé en silence (aria-invalid, la phrase) ; l'ancien terrain reste
        el.setAttribute('aria-invalid', 'true');
        if (!isIcao(v) && says()) says().textContent = t(HOME_TX.unknown);
        return;
      }
    }
    el.removeAttribute('aria-invalid');
    last = v;
    await o.save(v);
    // UN seul geste, à la sortie du champ (ou au choix dans la liste ; l'ergonome, 24 déc. 2026, sur le mot de l'utilisateur « la construction de ce pays se fait dès que c'est renseigné ») :
    // le terrain s'enregistre, son pays entre dans les pays du poste et se construit en fond, sans bouton, et la ligne dit ce qui SE PASSE d'après la réponse d'AeroDB
    // un pays non construit n'est pas déduit du code (aucun pays par préfixe) : il se construit là où le vol le demande, pas ici ; la ligne du champ le dit
    if (unbuilt()) return void(draw(''), drawPersonal(''), window.SogFrame?.dismissNote?.('home-country-build'));
    await ask(v);
  }

  /** La phrase commune « {pays} : usage personnel non coché. » (`AeroDB.personalText()`, UNE constante d'AeroDB) sous la phrase du terrain, à l'encre ordinaire, quand une couche de son pays attend la coche
   *  (`need({ home })` la dit dans `skipped`, motif `not-personal`) : jamais une erreur, jamais un blocage ; écrite seulement si elle change. */
  const drawPersonal = text => {
    const el = root.querySelector('[data-home-personal]');
    if (el && !off && el.textContent !== text) el.textContent = text;
    if (el && el.hidden === !!text) el.hidden = !text;
  };
  async function personal(v, p, c) {
    const d = typeof ref()?.need === 'function' ? await Promise.resolve(ref().need({
        home: v
      })).catch(() => null) : null,
      waits = Array.isArray(d?.skipped) && d.skipped.some(s => s?.zone === p.zone && s?.why === 'not-personal'),
      PT = waits && typeof o.aerodb?.personalText === 'function' ? await Promise.resolve(o.aerodb.personalText()).catch(() => null) :
      null;
    if (gone || code() !== v) return;
    drawPersonal(PT?.line?.([c], t(['fr', 'en', 'de', 'es'])) || '');
  }

  /** La demande du pays du terrain `v` (`reference.add`) et ce que la ligne en dit : le même chemin pour la sortie du champ, « Réessayer » de la note (le démarrage manqué). */
  async function ask(v) {
    const p = v && typeof ref()?.add === 'function' ? ref().preview?.(v) : null;
    if (!p?.name || !p.can) return void(code() === v && (draw(''), drawPersonal('')));
    const c = t(p.name),
      sites = !p.already && build() && typeof ref().sites === 'function' ? await Promise.resolve(ref().sites(v)).catch(() => []) : [],
      r = await Promise.resolve(ref().add(v)).catch(() => null);
    if (gone || code() !== v) return;
    const state = r?.state,
      waits = ['busy', 'auto-running'].includes(state),
      // le même code de refus dit la même cause partout (need_say.js, l'ergonome 29 déc. 2026) : le plafond des demandes automatiques sa phrase, le refus d'office « n'a pas démarré » ; ni bouton ni note (un geste serait refusé aussitôt)
      limited = state === 'auto-limit',
      // les autres mots fermés du lanceur (AeroDB, 29 déc. 2026) : `auto-nothing` rien à prendre (ce n'est pas un refus : rien n'est dit) ; `auto-gave-up` « n'a pas démarré » SANS bouton ici (`reference.add` EST déjà un geste : le lanceur ne juge que les demandes d'office, ce mot ne sort pas de `add` ; branche neutre si jamais) ;
      // `auto-invalid` la phrase d'échec des travaux, sans bouton ; `auto-refused` : l'ancien mot, le neutre
      nothing = state === 'auto-nothing',
      refused = ['auto-gave-up', 'auto-refused'].includes(state),
      invalid = state === 'auto-invalid',
      known = ['launcher', 'already', 'started'].includes(state) || p.already;
    draw(state === 'launcher' ? t(HOME_TX.elsewhere, {
      c
    }) : state === 'already' || ref().preview?.(v)?.already ? t(HOME_TX.already, {
      c
    }) : waits ? t(HOME_TX.waiting, {
      c
    }) : limited ? t(HOME_TX.limited) : nothing ? '' : invalid ? failedJob(p.zone) || t(HOME_TX.notStarted, {
      c
    }) : refused ? t(HOME_TX.notStarted, {
      c
    }) : state === 'started' ? t(HOME_TX.building, {
      c,
      s: sites?.length ? t(HOME_TX.from, {
        s: sites.map(x => x.name).join(', ')
      }) : ''
    }) : t(HOME_TX.notYet, {
      c
    }));
    await personal(v, p, c);
    // la demande n'est pas partie : UNE note flottante (la même clé la remplace), avec « Réessayer » qui rappelle la même demande
    if (!waits && !limited && !refused && !nothing && !invalid && !known) window.SogFrame?.notify?.(t(HOME_TX.notStarted, {
      c
    }), 'warn', {
      key: 'home-country-build',
      action: {
        label: t(HOME_TX.retry),
        run: () => void ask(v)
      }
    });
    else window.SogFrame?.dismissNote?.('home-country-build');
  }

  const on = [
    // à la frappe, SEULE la liste locale suit (ad_field.js) ; l'enregistrement, la phrase et la construction du pays partent ensemble à la sortie du champ (`change`) ou au choix dans la liste
    ['input', ev => {
      F.onInput(ev);
      if (F.isPicking()) commit();
    }],
    ['change', ev => ev.target === input() && commit()],
    ['keydown', ev => F.onKey(ev)],
    ['focusout', ev => F.onFocusOut(ev)],
    ['pointerdown', ev => F.onPointerDown(ev)],
    ['click', ev => F.onClick(ev)]
  ];
  for (const [n, f] of on) root.addEventListener(n, f);
  F.paint();
  if (last) draw(factFor(t, ref(), last,
    build()
  )); // le terrain déjà enregistré : un fait (« déjà sur ce poste », « se prépare sur un poste avec le lanceur »), jamais une promesse
  if (last) {
    const p = ref()?.preview?.(last);
    if (p?.name && p.can) personal(last, p, t(p.name)); // la phrase commune de la coche d'usage personnel : un fait aussi
  }

  // liste illisible ET pas de base (connu une fois la lecture d'AeroDB faite, `reference.ready()`) : le champ est éteint avec sa raison, une fois ; la carte se passe (le terrain
  // habituel est facultatif)
  Promise.resolve(ref()?.ready?.()).catch(() => null).then(() => {
    if (gone || !root.isConnected || ref()?.unreadable?.() !== true) return;
    for (const [n, f] of on) root.removeEventListener(n, f);
    off = true;
    input().disabled = true;
    says().textContent = t(HOME_TX.unreadable);
  });

  const mounted = {
    stop() {
      gone = true;
      for (const [n, f] of on) root.removeEventListener(n, f);
      F.stop();
      if (MOUNTED.get(root) === mounted) MOUNTED.delete(root);
    }
  };

  MOUNTED.set(root, mounted);
  return mounted;
}
