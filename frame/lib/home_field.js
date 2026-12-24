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
//                                 canBuild() : vrai quand un lanceur sert CET appareil (poste, pas un appareil appairé) : la phrase d'avant dit alors « téléchargées depuis … »,
//                                 sinon « se préparent sur un poste avec le lanceur, pas sur cet appareil » : jamais une promesse que l'appareil ne tient pas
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
  // la phrase « avant » : ce qui va se passer, dite avant de le faire (seulement pour un terrain vérifié)
  // dit qu'on TÉLÉCHARGE (l'ergonome, 21 déc. 2026) ; {s} = « depuis {sites} » quand AeroDB les connaît, sinon rien
  willBuild: ['Les données de {c} seront téléchargées{s} puis préparées en fond, sans compte.',
    'The data of {c} will be downloaded{s} then prepared in the background, with no account.',
    'Die Daten von {c} werden{s} heruntergeladen und dann im Hintergrund vorbereitet, ohne Konto.',
    'Los datos de {c} se descargarán{s} y luego se prepararán en segundo plano, sin cuenta.'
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

/** Le dessin du bloc : le champ, sa liste (posée par-dessus la page), la phrase d'avant. */
export const homeHtml = (t, esc, value) => `<div class="f-home" data-home>
  <label class="f-field">${esc(t(HOME_TX.label))}<input data-k="home" value="${esc(value || '')}" maxlength="40" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="${esc(t(HOME_TX.example))}" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="home-adsug"><small data-adline="home"></small></label>
  <div class="f-home-sug" id="home-adsug" data-adsug role="listbox" aria-label="${esc(t(HOME_TX.listLabel))}" hidden></div>
  <p class="f-muted" data-home-hint>${esc(t(HOME_TX.hint))}</p>
  <p class="f-muted" data-home-says aria-live="polite"></p></div>`;

/** La phrase « avant » d'un terrain connu, d'après AeroDB.reference.preview (synchrone ; null pour un terrain inconnu) ; '' quand AeroDB ne dit rien (le champ ne promet rien) :
 *  pas de nom de pays, ou un pays sans zone au catalogue (`can` faux). `build` : cet appareil peut construire (un lanceur le sert) ; sinon la phrase dit OÙ cela se fait, avant tout geste
 *  (l'ergonome, 21 déc. 2026 : on ne promet pas « téléchargées » pour se dédire après l'enregistrement). */
function saysFor(t, ref, code, sites, build) {
  const p = typeof ref?.preview === 'function' ? ref.preview(code) : null;

  if (!p?.name || !p.can) return '';

  const c = t(p.name),
    from = sites?.length ? t(HOME_TX.from, {
      s: sites.map(x => x.name).join(', ')
    }) : '';

  return p.already ? t(HOME_TX.already, {
    c
  }) : build === false ? t(HOME_TX.elsewhere, {
    c
  }) : t(HOME_TX.willBuild, {
    c,
    s: from
  });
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
    off = false, // la liste est illisible et la base manque : le champ est éteint, la phrase d'avant n'écrit plus par-dessus la raison
    said = '', // le terrain dont parle la phrase d'avant à l'écran ('' : aucune)
    turn = 0; // le rang de la dernière demande de phrase : seule la dernière dessine (deux demandes en vol ne se croisent pas)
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

  /** La phrase sous le champ : ce qui va se passer (terrain connu), ou « Terrain inconnu » pour un texte qui n'est pas encore un code entier (la ligne du champ dit les
   *  autres cas) ; les sites (asynchrones) la complètent. Une fois la réponse de la base connue. */
  async function say() {
    const c0 = code(),
      el = says(),
      mine = ++turn;
    const draw = (text, forCode) => {
      if (forCode !== undefined) said = forCode;
      if (!off && el.textContent !== text) el.textContent = text;
    };
    if (!el) return;
    if (!isIcao(c0)) return draw('', '');
    await F.known(c0);
    if (gone || mine !== turn || code() !== c0) return;
    const ls = lineState();

    // la ligne du champ n'est pas encore dessinée pour ce code ('') : la phrase déjà dite pour lui reste (elle ne clignote pas) ; un état connu autre que « trouvé » l'efface
    if (ls !== 'found') return ls === '' && said === c0 ? undefined : draw('', '');

    const p = ref()?.preview?.(c0);

    // déjà sur ce poste, ou un appareil que le lanceur ne sert pas : la phrase est complète tout de suite
    if (p?.already || !build()) return void draw(saysFor(t, ref(), c0, null, build()), c0);
    // un lanceur sert cet appareil : la phrase NOMME les sites (base/hosts) et n'est dessinée qu'UNE fois, quand ils sont connus ; sans réponse, la forme sans « depuis » (repli)
    if (said !== c0) draw('', '');

    const sites = typeof ref()?.sites === 'function' ? await Promise.resolve(ref().sites(c0)).catch(() => []) : [];

    if (!gone && mine === turn && code() === c0) draw(saysFor(t, ref(), c0, sites, true), c0);
  }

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
    // un terrain connu ajoute son pays aux pays du poste et le construit en fond, sans bouton ; sans lanceur sur cet appareil, la phrase dit où cela se fait
    // un pays non construit n'est pas déduit du code (aucun pays par préfixe) : il se construit là où le vol le demande, pas ici
    const r = v && !unbuilt() && typeof ref()?.add === 'function' ? await Promise.resolve(ref().add(v)).catch(() => null) : null,
      p = r?.state === 'launcher' ? ref().preview?.(v) : null;

    if (p?.name && says() && code() === v) {
      const text = t(HOME_TX.elsewhere, {
        c: t(p.name)
      });

      if (says().textContent !== text) says().textContent = text;
    }
  }

  const on = [
    ['input', ev => {
      F.onInput(ev);
      // ENCORE à la frappe, en attendant le mot de l'ergonome (24 déc. 2026) : ce bloc dit « avant » ce qui va se passer (la phrase, le nom du terrain) ; la règle
      // « jamais rien pendant la frappe » (K3055) veut cela à la sortie du champ, avec la construction du pays : la phrase d'avant et son départ se confondent
      // alors. ad_field.js ne dessine plus la ligne à la frappe : ce bloc la demande lui-même, le temps de la décision.
      F.paint();
      say();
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
  say();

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
