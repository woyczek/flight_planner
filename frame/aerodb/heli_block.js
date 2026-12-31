// V3 aerodb — « le code d'une hélistation » (l'ergonome, 22 déc. 2026) : UN bloc commun, de la famille base_absent, que la fiche monte et qui n'écrit rien d'autre que ses phrases. Lu par AeroDB.heliportBlock().
// Une hélistation de la base SANS code (l'identifiant du SIA est son nom) : la liste des hélistations du SIA peut le donner (aerodb.heliportCode, heli.js). Les mots sont ceux de l'ergonome ; le geste est
// celui de la source à la main : le LIEN de la page de l'éditeur d'abord (le catalogue : `sia_helistations`), puis « Prendre le fichier téléchargé » (le verbe `helistations/import` du lanceur : le document le plus
// récent de Téléchargements, son plan puis sa prise). Ouvert à tous les niveaux d'un poste avec son lanceur : jamais de renvoi vers Données fermé. Sans lanceur : pas de bouton, une phrase.
(() => {
  'use strict';
  if (window.AeroDBHeliBlock) return;
  const NB = '\u202f'; // l'espace fine insécable du français avant les deux-points (écrite à la source)
  const W = {
    none: ['Pas de code pour cette hélistation' + NB +
      ': sa carte ne peut pas être cherchée. La liste des hélistations du SIA peut donner son code.',
      'No code for this heliport: its chart cannot be looked up. The SIA list of heliports can give its code.',
      'Kein Code für diesen Hubschrauberlandeplatz: seine Karte kann nicht gesucht werden. Die SIA-Liste der Hubschrauberlandeplätze kann den Code liefern.',
      'Sin código para este helipuerto: su carta no se puede buscar. La lista de helipuertos del SIA puede dar su código.'
    ],
    page: window.AeroDBWords.handPage, // les mots communs : words.js (une seule copie)
    pickup: ['Prendre le fichier téléchargé', 'Take the downloaded file', 'Heruntergeladene Datei übernehmen',
      'Tomar el archivo descargado'
    ],
    noFile: window.AeroDBWords.noFile,
    elsewhere: ['La liste se prend sur un poste avec le lanceur.', 'The list is taken on a computer with the launcher.',
      'Die Liste wird auf einem Rechner mit Starter übernommen.',
      'La lista se toma en un equipo con el lanzador.'
    ],
    // the ergonomist, 31 Dec 2026: no line bears this name (what is known), never « no code in the list » (an absence that is not known)
    notThere: ['Aucune ligne de la liste du SIA ne porte ce nom' + NB + ': pas de carte pour cette hélistation.',
      'No line of the SIA list bears this name: no chart for this heliport.',
      'Keine Zeile der SIA-Liste trägt diesen Namen: keine Karte für diesen Hubschrauberlandeplatz.',
      'Ninguna línea de la lista del SIA lleva este nombre: no hay carta para este helipuerto.'
    ],
    // SOG-1001 (l'ergonome, 31 déc. 2026) : des lignes PROCHES existent (au moins deux mots de tête communs) et aucune n'est retenue : jamais « pas de code dans la liste », qui serait faux
    near: ['Plusieurs noms proches dans la liste du SIA, aucun retenu' + NB + ': pas de carte pour cette hélistation.',
      'Several close names in the SIA list, none retained: no chart for this heliport.',
      'Mehrere ähnliche Namen in der SIA-Liste, keiner übernommen: keine Karte für diesen Hubschrauberlandeplatz.',
      'Varios nombres parecidos en la lista del SIA, ninguno retenido: no hay carta para este helipuerto.'
    ],
    // une phrase par RAISON du refus de lier (l'ergonome, 31 déc. 2026) : jamais « pas de code dans la liste » quand la liste a la ligne
    several: ['Plusieurs hélistations portent ce nom' + NB + ': le code ne peut pas être choisi.',
      'Several heliports carry this name: the code cannot be chosen.',
      'Mehrere Hubschrauberlandeplätze tragen diesen Namen: Der Code kann nicht gewählt werden.',
      'Varios helipuertos llevan este nombre: no se puede elegir el código.'
    ],
    notList: ['Ce fichier n’est pas la liste des hélistations du SIA.', 'This file is not the SIA list of heliports.',
      'Diese Datei ist nicht die SIA-Liste der Hubschrauberlandeplätze.',
      'Este archivo no es la lista de helipuertos del SIA.'
    ],
    failed: ['Le fichier n’a pas pu être pris.', 'The file could not be taken.', 'Die Datei konnte nicht übernommen werden.',
      'No se pudo tomar el archivo.'
    ],
    working: ['Lecture de la liste…', 'Reading the list…', 'Liste wird gelesen…', 'Leyendo la lista…'],
    // la lecture a échoué (une exception) : jamais dite « liste absente », qui enverrait chercher un fichier déjà là (l'ergonome, 31 déc. 2026)
    unreadable: ['La liste des hélistations du SIA n’a pas pu être lue.', 'The SIA list of heliports could not be read.',
      'Die SIA-Liste der Hubschrauberlandeplätze konnte nicht gelesen werden.', 'No se pudo leer la lista de helipuertos del SIA.'
    ],
    retry: window.AeroDBWords.retry // le mot commun : words.js (une seule copie)
  };
  /** Le code de la ligne est déjà celui d'UN AUTRE enregistrement (l'ergonome, 31 déc. 2026) : UNE phrase qui dit les faits et laisse juger, le code en est le GESTE (la fiche de l'autre). `name` : le nom de l'autre (texte tiers, borné,
   *  écrit échappé) ; `d` : la distance déjà écrite (m ou km), ou rien quand un des deux n'est pas placé. `{code}` reste dans le texte : le bloc y met le bouton (ou le texte du code). */
  W.taken = (name, d) => d ? [`Le code de ce nom dans la liste du SIA, {code}, est déjà celui de «${NB}${name}${NB}», à ${d} d’ici.`,
    `The code of this name in the SIA list, {code}, already belongs to \u201c${name}\u201d, ${d} from here.`,
    `Der Code dieses Namens in der SIA-Liste, {code}, gehört bereits zu \u201e${name}\u201c, ${d} von hier.`,
    `El código de este nombre en la lista del SIA, {code}, ya es el de «${name}», a ${d} de aquí.`
  ] : [`Le code de ce nom dans la liste du SIA, {code}, est déjà celui de «${NB}${name}${NB}».`,
    `The code of this name in the SIA list, {code}, already belongs to \u201c${name}\u201d.`,
    `Der Code dieses Namens in der SIA-Liste, {code}, gehört bereits zu \u201e${name}\u201c.`,
    `El código de este nombre en la lista del SIA, {code}, ya es el de «${name}».`
  ];
  /** La liaison par le DÉBUT du nom ne se fait jamais en silence : le code et le nom COMPLET de la ligne de la liste (texte tiers, borné par heli.js : écrit échappé, jamais en HTML). */
  W.prefix = (code, name) => [`Code ${code} dans la liste du SIA, sous le nom «${NB}${name}${NB}».`, `Code ${code} in the SIA list, under the name \u201c${name}\u201d.`,
    `Code ${code} in der SIA-Liste, unter dem Namen \u201e${name}\u201c.`, `Código ${code} en la lista del SIA, con el nombre «${name}».`
  ];
  /** ONE close line, not retained: it is NAMED (the third-party name, bounded, written escaped), so that the pilot judges. */
  W.nearOne = name => ['Un nom proche dans la liste du SIA, non retenu' + NB + `: «${NB}${name}${NB}». Pas de carte pour cette hélistation.`,
    `One close name in the SIA list, not retained: \u201c${name}\u201d. No chart for this heliport.`,
    `Ein ähnlicher Name in der SIA-Liste, nicht übernommen: \u201e${name}\u201c. Keine Karte für diesen Hubschrauberlandeplatz.`,
    `Un nombre parecido en la lista del SIA, no retenido: «${name}». No hay carta para este helipuerto.`
  ];
  const SOURCE = 'sia_helistations';
  const FILE = 'code_helistations_….pdf'; // le nom attendu, dit à l'écran : le motif du lanceur, jamais un chemin
  const httpsOf = u => typeof u === 'string' && /^https:\/\/[^\s"'<>]{1,400}$/.test(u) ? u : '';

  /** La prise de la liste par le lanceur de ce poste : le plan du job `helistations/import` (rien d'écrit : le document le plus récent de Téléchargements, copié, lu), puis la prise du fichier que le plan a montré (nom, taille,
   *  sha256). → { ok: true } | { ok: false, reason: 'no-file' | 'not-the-list' | 'failed' } ; jamais d'exception. Lu aussi par le bloc de base (« Il reste à prendre à la main »). */
  const take = async launcher => {
    try {
      const plan = await launcher.job('regen/job', {
        set: 'helistations',
        verb: 'import',
        args: {
          dry: true
        }
      }, {
        onProgress: () => {}
      });
      const p = plan?.state === 'done' ? plan.result : null;
      if (!p || p.ok === false || !p.file) return {
        ok: false,
        reason: p?.reason === 'no-file' || p?.reason === 'not-the-list' ? p.reason : 'failed'
      };
      const got = await launcher.job('regen/job', {
        set: 'helistations',
        verb: 'import',
        args: {
          dry: false,
          file: p.file
        }
      }, {
        onProgress: () => {}
      });
      const g = got?.state === 'done' ? got.result : null;
      return g && g.ok !== false ? {
        ok: true
      } : {
        ok: false,
        reason: 'failed'
      };
    } catch {
      return {
        ok: false,
        reason: 'failed'
      };
    }
  };

  /** Monte le bloc dans `box` pour l'hélistation `opts.heliport` ({ id, icao, name } d'un enregistrement de la base). `opts.tt(ligne [fr, en, de, es])` : la langue de l'appelant ; `opts.esc` : l'échappement ;
   *  `opts.onCode(réponse)` : appelé avec `{ state: 'coded' | 'linked', code, edition? }` quand l'hélistation a un code (le bloc ne dessine alors RIEN : la fiche se redessine avec son code et la ligne de sa VACH).
   *  → { state: 'coded' | 'linked' | 'no-list' | 'not-in-list' | 'unreadable', dispose() } ; jamais d'exception. */
  window.AeroDBHeliBlock = async (api, launcher, box, opts) => {
    const {
      tt,
      esc,
      heliport,
      onCode,
      onOpen
    } = opts || {};
    let stopped = false,
      busy = false;
    const draw = html => {
      if (!stopped && box.innerHTML !== html) box.innerHTML = html; // une écriture seulement si le texte change
    };
    const outline = (attr, label) => `<p><button type="button" class="f-btn" ${attr}>${esc(tt(label))}</button></p>`,
      full = (attr, label) => `<p><button type="button" class="f-btn primary" ${attr}>${esc(tt(label))}</button></p>`;
    const info = launcher?.info?.(),
      here = !!info && !info.lan && typeof launcher?.job === 'function';
    const can = async () => here && ((await Promise.resolve(launcher.request?.('regen/verbs')).catch(() => null))?.body?.verbs || [])
      .includes('helistations/import');
    let link = '',
      note = '';
    try {
      link = httpsOf((await Promise.resolve(api.sources?.()))?.stepsOf?.(SOURCE)?.page?.url);
    } catch {
      link = '';
    }
    const hasGesture = await can().catch(() => false);
    const asked = async () => {
      let r = null;
      try {
        r = await api.heliportCode(heliport);
      } catch {
        return {
          state: 'unreadable'
        }; // une exception n'est pas une absence : la liste peut être là
      }
      return r && typeof r === 'object' ? r : {
        state: 'no-list',
        reason: 'absent'
      };
    };
    /** La distance dite : des mètres arrondis à 10 sous 1 km, des kilomètres à une décimale au-delà (le nombre dans la langue de l'appelant) ; '' sans distance. */
    const distance = m => {
      if (!Number.isFinite(m) || m < 0) return '';
      const unit = '\u00a0';
      let lang = 'fr';
      try {
        lang = tt(['fr', 'en', 'de', 'es']) || 'fr';
      } catch {
        lang = 'fr';
      }
      const tens = Math.max(10, Math.round(m / 10) * 10);
      return tens < 1000 ? `${tens}${unit}m` : `${new Intl.NumberFormat(lang, {
        maximumFractionDigits: 1
      }).format(Math.round(m / 100) / 10)}${unit}km`;
    };
    let carrier = null; // l'autre enregistrement de la dernière réponse « code déjà pris » : ce que le geste ouvre
    const takenSentence = r => {
      const c = r.carrier && typeof r.carrier === 'object' ? r.carrier : {},
        code = typeof r.listCode === 'string' && /^[A-Z0-9]{3,8}$/.test(r.listCode) ? r.listCode : '',
        name = typeof c.name === 'string' && c.name ? c.name.slice(0, 120) : code,
        open = typeof onOpen === 'function' && code && Number.isFinite(c.lat) && Number.isFinite(c.lon);
      carrier = open ? {
        code,
        name,
        lat: c.lat,
        lon: c.lon
      } : null;
      const text = esc(tt(W.taken(name, distance(c.m)))),
        word = open ? `<button type="button" class="f-link" data-heli-open>${esc(code)}</button>` : esc(code);
      return text.replace('{code}', () =>
        word); // la première marque seulement : le nom, tiers, vient après le code dans chaque langue
    };
    const show = r => {
      if (r.state === 'linked' && r.how === 'prefix' && /^LF\d{3}$/.test(r.code) && typeof r.name === 'string') draw(
        `<div data-heli-block data-state="linked" data-how="prefix"><p data-heli="prefix">${esc(tt(W.prefix(r.code, r.name.slice(0, 120))))}</p></div>`);
      if (r.state === 'coded' || r.state === 'linked') {
        if (r.how !== 'prefix') draw('');
        return void(typeof onCode === 'function' && onCode(r));
      }
      if (r.state === 'unreadable') return draw(`<div data-heli-block data-state="unreadable"><p data-heli="unreadable">${esc(tt(W.unreadable))}</p>${outline('data-heli-retry', W.retry)}</div>`);
      if (r.state === 'not-in-list') {
        const why = r.why === 'code-taken' ? 'taken' : r.why === 'several-in-list' || r.why === 'several-in-base' ? 'several' : r
          .why === 'near' ? 'near' : r.why === 'near-one' && typeof r.name === 'string' ? 'near-one' :
          'none';
        return draw(`<div data-heli-block data-state="not-in-list" data-why="${why}"><p data-heli="${why}">${why === 'taken' ? takenSentence(r) : esc(tt(why === 'several' ? W.several : why === 'near' ? W.near : why === 'near-one' ? W.nearOne(r.name.slice(0, 120)) : W.notThere))}</p></div>`);
      }
      const sentence = `<p data-heli="none">${esc(tt(W.none))}</p>`;
      if (!hasGesture) return draw(`<div data-heli-block data-state="no-launcher">${sentence}<p class="f-muted" data-heli="elsewhere">${esc(tt(W.elsewhere))}</p></div>`);
      draw(`<div data-heli-block data-state="no-list">${sentence}${note}` + (link ? `<p><a class="f-btn" data-heli-link href="${esc(link)}" target="_blank" rel="noopener noreferrer">${esc(tt(W.page))}</a></p>` : '') +
        full('data-heli-pickup', W.pickup) + '</div>');
    };
    const end = async (reason, kind) => {
      note = kind === 'no-file' ? `<p class="f-muted" data-heli="no-file">${esc(tt(W.noFile(FILE)))}</p>` : `<p class="f-muted" data-heli="${kind}">${esc(tt(kind === 'not-the-list' ? W.notList : W.failed))}</p>`;
      show({
        state: 'no-list',
        reason
      });
    };
    /** « Prendre » : le plan, puis la prise (`take`) ; ensuite le code est relu : jamais deviné. */
    const pickup = async () => {
      if (busy) return;
      busy = true;
      note = '';
      draw(`<div data-heli-block data-state="working"><p data-heli="working">${esc(tt(W.working))}</p></div>`);
      try {
        const res = await take(launcher);
        if (!res.ok) return end(res.reason, res.reason === 'no-file' ? 'no-file' : res.reason === 'not-the-list' ?
          'not-the-list' : 'failed');
        api.refresh?.();
        show(await asked());
      } finally {
        busy = false;
      }
    };
    /** Relire : « Lecture de la liste… » sous la phrase, puis la réponse (jamais deux relectures à la fois). */
    const again = async () => {
      if (busy) return;
      busy = true;
      draw(`<div data-heli-block data-state="working"><p data-heli="working">${esc(tt(W.working))}</p></div>`);
      try {
        show(await asked());
      } finally {
        busy = false;
      }
    };
    box.onclick = e => {
      if (e.target.closest?.('[data-heli-pickup]')) pickup();
      else if (e.target.closest?.('[data-heli-retry]')) again();
      else if (e.target.closest?.('[data-heli-open]') && carrier) try {
        onOpen({
          ...carrier
        }); // le geste de l'hôte qui ouvre une fiche (la Carte) ; le bloc n'ouvre rien lui-même
      } catch {
        /* l'hôte en échec : la phrase reste */
      }
    };
    let first = await asked();
    if (first.state === 'unreadable') first =
      await asked(); // ce qui peut se relire d'office se relit seul : UNE relecture avant de demander un geste
    show(first);
    return {
      state: first.state,
      dispose: () => {
        stopped = true;
        if (box.onclick) box.onclick = null;
      }
    };
  };
  window.AeroDBHeliBlock.W = W;
  window.AeroDBHeliBlock.take = take;
})();
