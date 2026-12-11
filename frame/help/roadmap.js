(() => {
  'use strict';
  // V3 — la feuille de route de l'application (écran #roadmap du cadre ; frame/help/SPEC.md § 5), REFONDUE (12 déc. 2026, maquette validée par l'utilisateur) : le plan fonctionnel de
  // l'ergonome, plus un tableau de cartes. Source : frame/help/roadmap.json, bloc `plan` (tools/roadmap_build.py, depuis organisation/CAPACITES.json) : des blocs, des fonctions, des
  // capacités à identifiant figé (`id`, état `p` : done | doing | announced | ask | no, question `q`, marque `need`) et `attach` (fiche SOG-nnnn → capacité) ; les fiches elles-mêmes sont dans `lanes`.
  //   · Vue « Plan » (par défaut) : un total, l'encart des questions à cadrer (nommées au toucher), six blocs repliés (« n livrées sur m », « n à cadrer », « n pas prévues » à part), un bloc =
  //     ses fonctions, une fonction = 7 lignes au plus (en cours, annoncée, à cadrer, puis livrée ; le pli « n de plus » cache d'abord des livrées ; « n pas prévues » dans un pli à part) ;
  //   · une capacité qui a au moins une fiche ouverte a une TEMPÉRATURE (froid, tiède par défaut, chaud ; toujours un mot et un signe, jamais la couleur seule) : toucher sa ligne ouvre UN dépliage
  //     (trois boutons de 44 px, l'état marqué, puis le commentaire « pourquoi cette température ») ; 7 chaudes au plus, la huitième est ÉTEINTE avec sa cause écrite dessous ; aucune dans un bloc retardé ;
  //   · vue « Priorités » : les fiches ouvertes groupées par capacité, de la plus chaude à la plus froide (sans glisser-déposer), les bogues sous leur capacité, un groupe « Sans capacité » ;
  //     repliée par défaut sauf les capacités chaudes ; une fiche s'ouvre sur son amendement (même bloc que le commentaire d'un test de la recette) ;
  //   · écriture : le lanceur (roadmap/priorities, actions heat et amend → organisation/PRIORITES.json), sinon l'appareil la garde, « non envoyé » ; l'état est dit sous le champ (« Enregistré · 12 h 57 »).
  // Contexte donné par frame/app.js : { t, lang, own, root, notify, launcher }. Le fichier est une entrée du dépôt de code : tout est échappé.
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  const STORE = 'device/roadmap.json';
  const ID = /^SOG-\d{4}$/,
    CAP = /^[a-z]+\.[0-9]{1,3}$/;
  const COMMENT_MAX = 1000;
  const HEATS = ['froid', 'tiede', 'chaud'];
  const RANK = {
    doing: 0,
    announced: 1,
    ask: 2,
    done: 3
  };
  /** Le bouton « Signaler » de la barre d'en-tête (SOG-0316 : « pas trouvé le bug report »). */
  const reportBtn = t => `<a class="f-report" href="#signaler" data-report title="${esc(t(T.report))}">${esc(t(T.reportShort))}</a>`;
  const T = {
    report: ['Signaler un problème ou une demande', 'Report a problem or make a request', 'Ein Problem melden oder einen Wunsch äußern',
      'Informar de un problema o hacer una petición'
    ],
    reportShort: ['Signaler', 'Feedback', 'Melden', 'Informar'],
    title: ['Feuille de route', 'Roadmap', 'Fahrplan', 'Hoja de ruta'],
    updated: ['Mise à jour : {d}', 'Updated: {d}', 'Aktualisiert: {d}', 'Actualizado: {d}'],
    help: ['Aide', 'Help', 'Hilfe', 'Ayuda'],
    views: ['Vue de la feuille de route', 'Roadmap view', 'Ansicht des Fahrplans', 'Vista de la hoja de ruta'],
    vPlan: ['Plan', 'Plan', 'Plan', 'Plan'],
    vPrio: ['Priorités', 'Priorities', 'Prioritäten', 'Prioridades'],
    total: ['{n} capacités livrées sur {m}', '{n} capabilities delivered of {m}', '{n} von {m} Funktionen geliefert',
      '{n} capacidades entregadas de {m}'
    ],
    hot: ['Chaudes : {n} sur {max} au plus', 'Hot: {n} of {max} at most', 'Heiß: {n} von höchstens {max}',
      'Calientes: {n} de {max} como máximo'
    ],
    qOne: ['1 question à cadrer', '1 question to frame', '1 zu klärende Frage', '1 pregunta por definir'],
    qMany: ['{n} questions à cadrer', '{n} questions to frame', '{n} zu klärende Fragen', '{n} preguntas por definir'],
    qTail: ['à trancher avec vous', 'yours to decide', 'Sie entscheiden', 'para decidir con usted'],
    doneOne: ['{n} livrée sur {m}', '{n} delivered of {m}', '{n} von {m} geliefert', '{n} entregada de {m}'],
    doneMany: ['{n} livrées sur {m}', '{n} delivered of {m}', '{n} von {m} geliefert', '{n} entregadas de {m}'],
    askN: ['{n} à cadrer', '{n} to frame', '{n} zu klären', '{n} por definir'],
    noOne: ['{n} pas prévue', '{n} not planned', '{n} nicht geplant', '{n} no prevista'],
    noMany: ['{n} pas prévues', '{n} not planned', '{n} nicht geplant', '{n} no previstas'],
    delayed: ['Retardé par vous', 'Delayed by you', 'Von Ihnen verschoben', 'Aplazado por usted'],
    st: {
      done: ['Livrée', 'Delivered', 'Geliefert', 'Entregada'],
      doing: ['En cours', 'In progress', 'In Arbeit', 'En curso'],
      announced: ['Annoncée', 'Announced', 'Angekündigt', 'Anunciada'],
      ask: ['À cadrer', 'To frame', 'Zu klären', 'Por definir'],
      no: ['Pas prévue', 'Not planned', 'Nicht geplant', 'No prevista']
    },
    // ce que cache « n de plus » : un mot par état (un pluriel pour livrée et annoncée)
    mix: {
      done: [
        ['livrée', 'livrées'],
        ['delivered', 'delivered'],
        ['geliefert', 'geliefert'],
        ['entregada', 'entregadas']
      ],
      doing: [
        ['en cours', 'en cours'],
        ['in progress', 'in progress'],
        ['in Arbeit', 'in Arbeit'],
        ['en curso', 'en curso']
      ],
      announced: [
        ['annoncée', 'annoncées'],
        ['announced', 'announced'],
        ['angekündigt', 'angekündigt'],
        ['anunciada', 'anunciadas']
      ],
      ask: [
        ['à cadrer', 'à cadrer'],
        ['to frame', 'to frame'],
        ['zu klären', 'zu klären'],
        ['por definir', 'por definir']
      ]
    },
    more: ['{n} de plus ({what})', '{n} more ({what})', '{n} weitere ({what})', '{n} más ({what})'],
    heatGroup: ['Température', 'Temperature', 'Temperatur', 'Temperatura'],
    heat: {
      froid: ['Froid', 'Cold', 'Kalt', 'Frío'],
      tiede: ['Tiède', 'Warm', 'Lauwarm', 'Templado'],
      chaud: ['Chaud', 'Hot', 'Heiß', 'Caliente']
    },
    tooHot: ['{max} chaudes au plus : refroidissez-en une', 'At most {max} hot: cool one down',
      'Höchstens {max} heiße: kühlen Sie eine ab', 'Como máximo {max} calientes: enfríe una'
    ],
    commentLabel: ['Commentaire : pourquoi cette température, ce qu’il faut changer', 'Comment: why this temperature, what to change',
      'Kommentar: warum diese Temperatur, was zu ändern ist', 'Comentario: por qué esta temperatura, qué hay que cambiar'
    ],
    amendLabel: ['Amendement : ce qu’il faut changer à cette fiche', 'Amendment: what to change on this card',
      'Änderungswunsch: was an dieser Karte zu ändern ist',
      'Enmienda: qué cambiar en esta ficha'
    ],
    saved: ['Enregistré · {h}', 'Saved · {h}', 'Gespeichert · {h}', 'Guardado · {h}'],
    unsent: ['non envoyé', 'not sent', 'nicht gesendet', 'no enviado'],
    need: ['Sur besoin d’un pilote', 'On a pilot’s need', 'Auf Wunsch eines Piloten', 'A petición de un piloto'],
    prioNone: ['{n} fiches ouvertes · aucune capacité chaude ({max} au plus)', '{n} open cards · no hot capability ({max} at most)',
      '{n} offene Karten · keine heiße Funktion (höchstens {max})',
      '{n} fichas abiertas · ninguna capacidad caliente ({max} como máximo)'
    ],
    prioHotOne: ['{n} fiches ouvertes · 1 capacité chaude sur {max} au plus', '{n} open cards · 1 hot capability of {max} at most',
      '{n} offene Karten · 1 heiße Funktion von höchstens {max}', '{n} fichas abiertas · 1 capacidad caliente de {max} como máximo'
    ],
    prioHotMany: ['{n} fiches ouvertes · {h} capacités chaudes sur {max} au plus',
      '{n} open cards · {h} hot capabilities of {max} at most',
      '{n} offene Karten · {h} heiße Funktionen von höchstens {max}',
      '{n} fichas abiertas · {h} capacidades calientes de {max} como máximo'
    ],
    hotSec: ['Chaudes ({n})', 'Hot ({n})', 'Heiß ({n})', 'Calientes ({n})'],
    coldSec: ['Froides ({n})', 'Cold ({n})', 'Kalt ({n})', 'Frías ({n})'],
    noFiche: ['aucune fiche ouverte', 'no open card', 'keine offene Karte', 'ninguna ficha abierta'],
    capOne: ['{n} capacité', '{n} capability', '{n} Funktion', '{n} capacidad'],
    capMany: ['{n} capacités', '{n} capabilities', '{n} Funktionen', '{n} capacidades'],
    groupCount: ['{n} sur {m}', '{n} of {m}', '{n} von {m}', '{n} de {m}'],
    bug: ['Bogue', 'Bug', 'Fehler', 'Error'],
    noCap: ['Sans capacité', 'No capability', 'Ohne Funktion', 'Sin capacidad'],
    toLink: ['à rattacher', 'to be attached', 'zuzuordnen', 'por asignar'],
    cardOne: ['{n} fiche', '{n} card', '{n} Karte', '{n} ficha'],
    cardMany: ['{n} fiches', '{n} cards', '{n} Karten', '{n} fichas'],
    bugOne: ['{n} bogue', '{n} bug', '{n} Fehler', '{n} error'],
    bugMany: ['{n} bogues', '{n} bugs', '{n} Fehler', '{n} errores'],
    nothing: ['Aucune fiche ouverte.', 'No open card.', 'Keine offene Karte.', 'Ninguna ficha abierta.'],
    noOrg: ['Pas de dossier « organisation » sur ce poste : le choix reste sur cet appareil.',
      'No “organisation” folder on this computer: the choice stays on this device.',
      'Auf diesem Rechner gibt es keinen Ordner „organisation“: Die Wahl bleibt auf diesem Gerät.',
      'No hay carpeta «organisation» en este equipo: la elección se queda en este dispositivo.'
    ],
    noWrite: ['Le lanceur n’a pas pu l’écrire : le choix reste sur cet appareil.',
      'The launcher could not write it: the choice stays on this device.',
      'Der Launcher konnte es nicht schreiben: Die Wahl bleibt auf diesem Gerät.',
      'El lanzador no pudo escribirlo: la elección se queda en este dispositivo.'
    ],
    missing: ['La feuille de route n’est pas encore disponible sur cet appareil (hors ligne à la première visite ?).',
      'The roadmap is not available on this device yet (offline at the first visit?).',
      'Der Fahrplan ist auf diesem Gerät noch nicht verfügbar (beim ersten Besuch offline?).',
      'La hoja de ruta aún no está disponible en este dispositivo (¿sin conexión en la primera visita?).'
    ],
    note: ['Ce qui est « livré » doit marcher : un écart est un bug à signaler. Le reste n’en est pas un.',
      'What is “delivered” must work: a gap is a bug to report. The rest is not a bug.',
      'Was „geliefert“ ist, muss funktionieren: Eine Abweichung ist ein zu meldender Fehler. Der Rest ist keiner.',
      'Lo «entregado» debe funcionar: una diferencia es un error que informar. Lo demás no lo es.'
    ]
  };
  /** Un texte à une, deux ou quatre langues : { fr, en, de, es } → la ligne [fr, en, de, es] que le contexte `t` lit. */
  const row = o => {
    if (typeof o === 'string') return o;
    const en = o?.en || o?.fr || '';
    return [o?.fr || en, en, o?.de || en, o?.es || en];
  };
  let FO = null; // frame/lib/fold.js : LE pli de la suite (SOG-0719), chargé une fois
  let docP = null;
  /** Feuille de route (JSON) ; null si elle est introuvable. */
  const load = c => docP ||= fetch(new URL('frame/help/roadmap.json', c.root), {
    cache: 'no-cache'
  }).then(r => r.ok ? r.json() : null).catch(() => null).then(d => (d || (docP = null), d));

  // les signes qu'un commentaire ne garde pas : contrôles (sauf retour à la ligne et tabulation), moitiés de substitution, formats invisibles et bidirectionnels, sélecteurs de variation, « tags »
  // (la table de tools/regen/roadmap.py, reprise de frame/lib/untrusted.js : le liant U+200C-200D et l'espace fine insécable U+202F restent)
  const HIDDEN = [
    [0, 8],
    [0xb, 0xc],
    [0xe, 0x1f],
    [0x7f, 0x9f],
    [0xad, 0xad],
    [0x34f, 0x34f],
    [0x61c, 0x61c],
    [0x115f, 0x1160],
    [0x180b, 0x180e],
    [0x200b, 0x200b],
    [0x200e, 0x200f],
    [0x2028, 0x202e],
    [0x2060, 0x206f],
    [0x3164, 0x3164],
    [0xd800, 0xdfff],
    [0xfe00, 0xfe0f],
    [0xfeff, 0xfeff],
    [0xffa0, 0xffa0],
    [0xfff9, 0xfffb],
    [0xe0000, 0xe007f],
    [0xe0100, 0xe01ef]
  ];
  const hidden = n => HIDDEN.some(([a, b]) => n >= a && n <= b);
  const cleanText = v => typeof v === 'string' ? [...v].filter(ch => !hidden(ch.codePointAt(0))).join('').trim().slice(0, COMMENT_MAX) :
    '';
  const isoOk = v => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?Z$/.test(v) && !Number.isNaN(Date.parse(
    v)) ? v : '';
  /** Les températures lues d'ailleurs (le fichier du lanceur, le magasin de l'appareil) : { id: { heat, comment?, at?, unsent? } } aux règles seulement. */
  const cleanHeat = (m, ids) => {
    const out = {};
    if (!m || typeof m !== 'object' || Array.isArray(m)) return out;
    for (const k of Object.keys(m).slice(0, 1000)) {
      const v = m[k];
      if (!CAP.test(k) || !ids.has(k) || !v || typeof v !== 'object' || !HEATS.includes(v.heat)) continue;
      out[k] = {
        heat: v.heat,
        comment: cleanText(v.comment),
        at: isoOk(v.at),
        unsent: v.unsent === true
      };
    }
    return out;
  };
  /** Les amendements des fiches : { SOG-nnnn: { comment, at, unsent? } }. */
  const cleanAmend = (m, fromItems) => {
    const out = {};
    if (!m || typeof m !== 'object' || Array.isArray(m)) return out;
    for (const k of Object.keys(m).slice(0, 5000)) {
      const v = m[k];
      if (!ID.test(k) || !v || typeof v !== 'object') continue;
      const comment = cleanText(v.comment);
      if (!comment && !(v.unsent === true)) continue;
      out[k] = {
        comment,
        at: isoOk(v.at),
        unsent: !fromItems && v.unsent === true
      };
    }
    return out;
  };
  /** Le magasin de l'appareil (device/roadmap.json) : la vue choisie, les températures et amendements pas encore envoyés. */
  const readStore = async (c, ids) => {
    let s = null;
    try {
      s = await c.own?.get(STORE);
    } catch {
      s = null;
    }
    const heat = cleanHeat(s?.heat, ids),
      amend = cleanAmend(s?.amend, false);
    return {
      view: s?.view === 'prio' || s?.view === 'priorities' ? 'prio' : 'plan',
      heat: Object.fromEntries(Object.entries(heat).filter(([, v]) => v.unsent)),
      amend: Object.fromEntries(Object.entries(amend).filter(([, v]) => v.unsent))
    };
  };
  /** Mémorise une part du magasin de l'appareil (les autres parts sont gardées) ; sans effet si le magasin manque : le choix vaut pour cet affichage. */
  const saveStore = async (c, part) => {
    try {
      const s = (await c.own?.get(STORE).catch(() => null)) || {};
      await c.own?.put(STORE, {
        ...s,
        ...part
      });
    } catch {
      /* le choix vaut pour cet affichage seulement */
    }
  };
  const LOCALES = {
    fr: 'fr-FR',
    en: 'en-GB',
    de: 'de-DE',
    es: 'es-ES'
  };
  /** « 2026-12-11 » → « 11/12/2026 » (l'écriture de la langue de l'écran, jour UTC) ; le texte tel quel s'il n'est pas une date, « ? » sans date. */
  const dayText = (iso, lang) => {
    const d = /^\d{4}-\d{2}-\d{2}$/.test(iso || '') ? new Date(iso + 'T00:00:00Z') : null;
    return d && !Number.isNaN(d.getTime()) ? d.toLocaleDateString(LOCALES[lang] || LOCALES.fr, {
      timeZone: 'UTC',
      year: 'numeric',
      month: '2-digit',
      day: '2-digit'
    }) : String(iso || '?').slice(0, 40);
  };
  /** L'heure d'un enregistrement : « 12 h 57 » en français, « 12:57 » ailleurs (l'heure de l'appareil). */
  const hhmm = (iso, lang) => {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return '';
    const h = d.getHours(),
      m = String(d.getMinutes()).padStart(2, '0');
    return lang === 'fr' ? `${h} h ${m}` : `${String(h).padStart(2, '0')}:${m}`;
  };
  const GLYPH = {
    froid: '○',
    tiede: '◐',
    chaud: '●'
  };

  /** Dessine l'écran de la feuille de route dans view. */
  async function screen(view, c, query) {
    const {
      t
    } = c;
    FO ||= await import(new URL('frame/lib/fold.js', c.root).href).catch(() => null);
    const d = await load(c);
    const P = d?.plan;
    if (!FO || !P || !Array.isArray(P.caps) || !Array.isArray(P.blocs)) {
      view.innerHTML = `<div class="f-docbar"><h1>${esc(t(T.title))}</h1>${reportBtn(t)}</div><p class="f-card">${esc(t(T.missing))}</p>`;
      return;
    }
    const MAX_HOT = Number.isInteger(P.max_hot) && P.max_hot > 0 && P.max_hot < 50 ? P.max_hot : 7;
    const caps = P.caps.filter(x => x && CAP.test(x.id)),
      byId = new Map(caps.map(x => [x.id, x])),
      ids = new Set(byId.keys());
    const fns = new Map((P.fns || []).map(f => [f.id, f])),
      blocOf = id => (P.blocs.find(b => b.id === fns.get(byId.get(id)?.fn)?.bloc)) || null;
    const att = P.attach && typeof P.attach === 'object' ? P.attach : {};
    // les fiches ouvertes (le fichier ne garde que celles-là, sauf les livrées portant un jalon : une fiche livrée n'est pas ouverte)
    const fiches = [];
    for (const l of Array.isArray(d.lanes) ? d.lanes : []) {
      for (const it of l.items || []) {
        if (it && ID.test(it.id) && it.state !== 'done') fiches.push({
          id: it.id,
          kind: it.kind === 'bug' ? 'bug' : 'feature',
          title: row(it),
          cap: byId.has(att[it.id]) ? att[it.id] : ''
        });
      }
    }
    const saved = await readStore(c, ids);
    const ui = {
      view: saved.view,
      file: {
        caps: {},
        items: {}
      }, // ce que le lanceur a écrit (organisation/PRIORITES.json)
      local: {
        heat: saved.heat,
        amend: saved.amend
      }, // ce que l'appareil garde, pas encore envoyé
      drafts: {}, // le texte tapé d'un commentaire (une redessin ne le perd pas)
      blocs: new Set(),
      groups: new Set(),
      lines: new Set(),
      more: new Set(),
      nop: new Set(),
      ask: false,
      pgroups: new Map(), // vue Priorités : groupe → ouvert (vrai/faux) quand l'utilisateur a choisi
      pblocs: new Set(), // vue Priorités : les blocs ouverts
      psec: new Map(), // vue Priorités : « Chaudes » et « Froides » → ouvert (vrai/faux) quand l'utilisateur a choisi
      msg: {} // la cause écrite sous les boutons d'une capacité (refus du lanceur)
    };
    const entry = id => ui.local.heat[id] || ui.file.caps[id] || null;
    const heatOf = id => entry(id)?.heat || 'tiede';
    const hotN = () => caps.filter(x => heatOf(x.id) === 'chaud').length;
    const nOpen = id => fiches.filter(f => f.cap === id).length;
    const hasTemp = id => {
      const x = byId.get(id);
      return !!x && (x.p === 'doing' || x.p === 'announced' || x.p === 'ask' || (x.p === 'done' && nOpen(id) > 0));
    };
    const amendOf = id => ui.local.amend[id] || (ui.file.items[id]?.comment ? {
      comment: ui.file.items[id].comment,
      at: ui.file.items[id].at || '',
      unsent: false
    } : null);
    const launcher = () => {
      try {
        return c.launcher?.() || null;
      } catch {
        return null;
      }
    };
    /** Appel du verbe roadmap/priorities du lanceur : son résultat (même un refus : { ok: false, reason }), ou null (pas de lanceur, lanceur sans ce verbe, travail en échec). */
    const callPri = async args => {
      const L = launcher();
      if (!L) return null;
      const r = await L.job('regen/job', {
        set: 'roadmap',
        verb: 'priorities',
        args,
        why: 'other'
      }).catch(() => null);
      return r?.ok && r.result && typeof r.result === 'object' ? r.result : null;
    };
    const stateText = e => e ? (e.unsent || !e.at ? t(T.unsent) : t(T.saved, {
      h: hhmm(e.at, c.lang?.() || 'fr')
    })) : '';
    const countText = (one, many, n, m) => t(n === 1 ? one : many, {
      n,
      m
    });
    const mixText = list => {
      const k = {};
      for (const x of list) k[x.p] = (k[x.p] || 0) + 1;
      return ['doing', 'announced', 'ask', 'done'].filter(p => k[p]).map(p => `${k[p]} ${t(T.mix[p].map(w => w[k[p] === 1 ? 0 : 1]))}`).join(', ');
    };
    const pill = p => `<span class="f-pl-st" data-st="${p}">${esc(t(T.st[p]))}</span>`;
    const tempWord = id => `<span class="f-pl-temp" data-t="${heatOf(id)}"><span aria-hidden="true">${GLYPH[heatOf(id)]}</span> ${esc(t(T.heat[heatOf(id)]))}</span>`;

    /** Le dépliage d'une capacité : trois boutons de 44 px (l'état marqué), la cause écrite si « Chaud » est éteint, puis le commentaire et son état. */
    const panelHtml = id => {
      const cur = heatOf(id),
        full = hotN() >= MAX_HOT && cur !== 'chaud',
        why = full ? t(T.tooHot, {
          max: MAX_HOT
        }) : ui.msg[id] || '',
        e = entry(id),
        text = ui.drafts['h:' + id] ?? e?.comment ?? '';
      return `<div class="f-pl-panel" data-panel="${id}">
        <div class="f-row" role="group" aria-label="${esc(t(T.heatGroup))}">${HEATS.map(h => {
          const off = h === 'chaud' && full;
          return `<button type="button" data-heat="${h}" data-cap="${id}" aria-pressed="${h === cur}"${off ? ` disabled aria-describedby="why-${id}"` : ''}>${esc(t(T.heat[h]))}</button>`;
        }).join('')}</div>
        ${why ? `<p class="f-muted f-pl-why" id="why-${id}" data-why>${esc(why)}</p>` : ''}
        <label class="f-field"><span>${esc(t(T.commentLabel))}</span><textarea data-comment="${id}" rows="3" maxlength="${COMMENT_MAX}">${esc(text)}</textarea></label>
        <p class="f-muted f-pl-state" data-state-of="h:${id}">${esc(stateText(e))}</p></div>`;
    };
    const lineHtml = x => {
      const temp = hasTemp(x.id),
        open = temp && ui.lines.has(x.id),
        need = x.need ? `<span class="f-pl-need">${esc(t(T.need))}</span><span class="f-muted f-pl-src">${esc(x.need)}</span>` : '';
      return `<li class="f-pl-line" data-cap="${x.id}" data-st="${x.p}">
        <div class="f-pl-row"><div class="f-pl-ph">${temp ? `<button type="button" class="f-pl-open" data-line="${x.id}" aria-expanded="${open}">${esc(t(row(x)))}</button>` : `<span>${esc(t(row(x)))}</span>`}${need}</div>
        <div class="f-pl-rt">${pill(x.p)}${temp ? tempWord(x.id) : ''}</div></div>${open ? panelHtml(x.id) : ''}</li>`;
    };
    const groupHtml = f => {
      const all = caps.filter(x => x.fn === f.id),
        used = all.filter(x => x.p !== 'no'),
        nop = all.filter(x => x.p === 'no'),
        liv = used.filter(x => x.p === 'done').length,
        cad = used.filter(x => x.p === 'ask').length,
        sorted = used.map((x, i) => [x, i]).sort((a, b) => RANK[a[0].p] - RANK[b[0].p] || a[1] - b[1]).map(x => x[0]),
        all7 = ui.more.has(f.id),
        shown = all7 ? sorted : sorted.slice(0, 7),
        rest = sorted.slice(7);
      return FO.fold({
        cls: 'f-pl-grp',
        attrs: {
          'data-g': f.id
        },
        key: 'g:' + f.id,
        open: ui.groups.has(f.id),
        head: `<span class="f-pl-gt">${esc(t(row(f.t)))}</span><span class="f-pl-gn">${esc(countText(T.groupCount, T.groupCount, liv, used.length))}${cad ? ` · <b>${esc(t(T.askN, {
        n: cad
      }))}</b>` : ''}</span>`,
        body: `<ul class="f-pl-ls">${shown.map(lineHtml).join('')}${rest.length && !all7 ? `<li class="f-pl-more"><button type="button" class="f-linkbtn" data-more="${f.id}">${esc(t(T.more, {
        n: rest.length,
        what: mixText(rest)
      }))}</button></li>` : ''}${nop.length ? `<li class="f-pl-more"><button type="button" class="f-linkbtn" data-nop="${f.id}" aria-expanded="${ui.nop.has(f.id)}">${esc(t(nop.length === 1 ? T.noOne : T.noMany, {
        n: nop.length
      }))}</button></li>${ui.nop.has(f.id) ? nop.map(lineHtml).join('') : ''}` : ''}</ul>`
      });
    };
    const blocHtml = b => {
      const fs = (P.fns || []).filter(f => f.bloc === b.id),
        cs = caps.filter(x => fs.some(f => f.id === x.fn) && x.p !== 'no'),
        l = cs.filter(x => x.p === 'done').length,
        cad = cs.filter(x => x.p === 'ask').length,
        nop = caps.filter(x => fs.some(f => f.id === x.fn) && x.p === 'no').length,
        pct = cs.length ? Math.round(100 * l / cs.length) : 0,
        extra = [b.delayed ? `<b>${esc(t(T.delayed))}</b>` : '', cad ? `<b class="f-pl-cad">${esc(t(T.askN, {
          n: cad
        }))}</b>` : '', nop ? esc(t(nop === 1 ? T.noOne : T.noMany, {
          n: nop
        })) : ''].filter(Boolean).join(' · ');
      return FO.fold({
        cls: 'f-pl-blk',
        attrs: {
          'data-b': b.id
        },
        key: 'b:' + b.id,
        open: ui.blocs.has(b.id),
        head: `<span class="f-pl-bh"><span class="f-pl-bt">${esc(t(row(b.t)))}</span><span class="f-pl-bn">${esc(countText(T.doneOne, T.doneMany, l, cs.length))}</span><span class="f-pl-bs">${esc(t(row(b.s)))}</span><span class="f-pl-bx">${extra}</span><span class="f-pl-bar"><i style="width:${pct}%"></i></span></span>`,
        body: `<div class="f-pl-gs">${b.delayed && b.note ? `<p class="f-muted f-pl-note">${esc(b.note)}</p>` : ''}${fs.map(groupHtml).join('')}</div>`
      });
    };
    const planHtml = () => {
      const live = caps.filter(x => x.p !== 'no'),
        liv = live.filter(x => x.p === 'done').length,
        asks = caps.filter(x => x.p === 'ask');
      return `<div class="f-card f-pl-sum"><b>${esc(t(T.total, {
        n: liv,
        m: live.length
      }))}</b><span class="f-pl-bar"><i style="width:${live.length ? Math.round(100 * liv / live.length) : 0}%"></i></span><span class="f-muted" data-hot>${esc(t(T.hot, {
        n: hotN(),
        max: MAX_HOT
      }))}</span></div>
        ${asks.length ? FO.fold({
          cls: 'f-pl-ask',
          attrs: {
            'data-ask': true
          },
          key: 'ask',
          open: ui.ask,
          head: `<b>${esc(asks.length === 1 ? t(T.qOne) : t(T.qMany, {
          n: asks.length
        }))}</b>&nbsp;: ${esc(t(T.qTail))}`,
          body: `<ul>${asks.map(x => `<li>${esc(t(row(x.q || x)))} <span class="f-muted">(${esc(t(row(fns.get(x.fn)?.t || x.fn)))})</span></li>`).join('')}</ul>`
        }) : ''}
        ${P.blocs.map(blocHtml).join('')}`;
    };

    // ---- la vue « Priorités » : les fiches ouvertes par capacité, de la plus chaude à la plus froide
    const rankHeat = {
      chaud: 0,
      tiede: 1,
      froid: 2
    };
    const fichePanel = f => {
      const e = amendOf(f.id),
        text = ui.drafts['a:' + f.id] ?? e?.comment ?? '';
      return `<div class="f-pl-panel" data-panel="${f.id}"><label class="f-field"><span>${esc(t(T.amendLabel))}</span><textarea data-amend="${f.id}" rows="3" maxlength="${COMMENT_MAX}">${esc(text)}</textarea></label>
        <p class="f-muted f-pl-state" data-state-of="a:${f.id}">${esc(stateText(e))}</p></div>`;
    };
    const ficheHtml = f => {
      const open = ui.lines.has(f.id);
      return `<li class="f-pl-line f-pl-fiche" data-fiche="${f.id}"${f.id === query?.fiche ? ' data-target' : ''}><div class="f-pl-row"><div class="f-pl-ph"><button type="button" class="f-pl-open" data-line="${f.id}" aria-expanded="${open}"><span class="f-muted">${f.id}</span> ${esc(t(f.title))}</button></div>${f.kind === 'bug' ? `<span class="f-pl-bug">${esc(t(T.bug))}</span>` : '<span></span>'}</div>${open ? fichePanel(f) : ''}</li>`;
    };
    const prioGroup = (key, list = []) => {
      const x = key ? byId.get(key) : null,
        nb = list.filter(f => f.kind === 'bug').length,
        nf = list.length - nb,
        hot = x && heatOf(x.id) === 'chaud',
        open = ui.pgroups.has(key) ? ui.pgroups.get(key) : !!hot,
        what = list.length ? [countText(T.cardOne, T.cardMany, nf, 0), nb ? countText(T.bugOne, T.bugMany, nb, 0) : ''].filter(
          Boolean).join(' · ') : t(T.noFiche),
        sub = [x ? t(row(fns.get(x.fn)?.t || x.fn)) : t(T.toLink), what].join(' · ');
      const sorted = [...list].sort((a, b) => (a.kind === 'bug') - (b.kind === 'bug'));
      return FO.fold({
        cls: 'f-pl-pg',
        attrs: {
          'data-pg': key
        },
        key: 'p:' + key,
        open,
        head: `<span class="f-pl-pt">${esc(x ? t(row(x)) : t(T.noCap))}<small>${esc(sub)}</small></span>`,
        body: `${x ? panelHtml(x.id) : ''}<ul class="f-pl-ls">${sorted.map(ficheHtml).join('')}</ul>`
      });
    };
    const prioHtml = () => {
      const by = new Map();
      for (const f of fiches) by.set(f.cap, [...(by.get(f.cap) || []), f]);
      const heated = h => caps.filter(x => heatOf(x.id) === h && (by.has(x.id) || entry(x.id))); // dans l'ordre du plan
      const hotL = heated('chaud'),
        coldL = heated('froid');
      const section = (key, title, list, openNow) => FO.fold({
        cls: 'f-pl-blk',
        attrs: {
          'data-ps': key
        },
        key: 'ps:' + key,
        open: ui.psec.has(key) ? ui.psec.get(key) : openNow,
        head: `<span class="f-pl-bh"><span class="f-pl-bt">${esc(title)}</span></span>`,
        body: `<div class="f-pl-gs">${list.map(x => prioGroup(x.id, by.get(x.id))).join('')}</div>`
      });
      const blocP = b => {
        const own = caps.filter(x => blocOf(x.id)?.id === b.id && heatOf(x.id) === 'tiede' && by.has(x.id)),
          nf = own.reduce((n, x) => n + by.get(x.id).length, 0);
        if (!own.length) return '';
        return FO.fold({
          cls: 'f-pl-blk',
          attrs: {
            'data-pb': b.id
          },
          key: 'pb:' + b.id,
          open: ui.pblocs.has(b.id),
          head: `<span class="f-pl-bh"><span class="f-pl-bt">${esc(t(row(b.t)))}</span><span class="f-pl-bn">${esc(countText(T.capOne, T.capMany, own.length, 0))} · ${esc(countText(T.cardOne, T.cardMany, nf, 0))}</span><span class="f-pl-bs">${esc(t(row(b.s)))}</span></span>`,
          body: `<div class="f-pl-gs">${own.map(x => prioGroup(x.id, by.get(x.id))).join('')}</div>`
        });
      };
      const h = hotN();
      const head = t(h ? h === 1 ? T.prioHotOne : T.prioHotMany : T.prioNone, {
        n: fiches.length,
        h,
        max: MAX_HOT
      });
      return `<div class="f-card f-pl-sum"><b>${esc(head)}</b></div>${fiches.length ? '' : `<p class="f-card">${esc(t(T.nothing))}</p>`}${hotL.length ? section('hot', t(T.hotSec, {
        n: hotL.length
      }), hotL, true) : ''}${P.blocs.map(blocP).join('')}${by.has('') ? prioGroup('', by.get('')) : ''}${coldL.length ? section('cold', t(T.coldSec, {
        n: coldL.length
      }), coldL, false) : ''}`;
    };

    const draw = focus => {
      view.innerHTML = `<div class="f-docbar"><h1>${esc(t(T.title))}</h1>${reportBtn(t)}</div>
        <p class="f-muted">${esc(t(T.updated, { d: dayText(P.asof || d.updated, c.lang?.() || 'fr') }))} · <a href="#help">${esc(t(T.help))}</a></p>
        <div class="f-row f-pl-views" role="group" aria-label="${esc(t(T.views))}"><button type="button" data-view="plan" aria-pressed="${ui.view === 'plan'}">${esc(t(T.vPlan))}</button><button type="button" data-view="prio" aria-pressed="${ui.view === 'prio'}">${esc(t(T.vPrio))}</button></div>
        <div class="f-pl">${ui.view === 'plan' ? planHtml() : prioHtml()}</div>`;
      if (focus) view.querySelector(focus)?.focus();
    };

    // ---- écrire : le lanceur, sinon l'appareil la garde
    const persist = () => saveStore(c, {
      heat: ui.local.heat,
      amend: ui.local.amend
    });
    const stateLine = key => view.querySelector(`[data-state-of="${CSS.escape(key)}"]`);
    let sending = Promise.resolve(); // les envois se suivent : jamais deux à la fois
    const refused = (reason, id) => {
      if (reason === 'too-hot') {
        ui.msg[id] = t(T.tooHot, {
          max: MAX_HOT
        });
        return;
      }
      if (reason === 'no-organisation' || reason === 'no-capacities' || reason === 'failed' || reason === 'bad-comment' || reason ===
        'too-big' || reason === 'bad-file') c.notify?.(t(reason === 'no-organisation' ? T.noOrg : T.noWrite), 'warn');
    };
    /** Pose la température (et le commentaire) d'une capacité : l'appareil d'abord (« non envoyé »), puis le lanceur ; le refus du lanceur remet la valeur du fichier et dit sa cause. */
    const putHeat = (id, heat, comment) => sending = sending.then(async () => {
      const before = entry(id),
        e = {
          heat,
          comment,
          at: new Date().toISOString(),
          unsent: true
        };
      // seul le commentaire change (le champ quitté) : on ne redessine pas, un appui sur un bouton qui a fait quitter le champ ne doit pas perdre son bouton ; la ligne d'état suffit
      const stateOnly = heat === heatOf(id);
      const paint = () => {
        const line = stateLine('h:' + id);
        if (stateOnly && line && ui.msg[id] === undefined) line.textContent = stateText(entry(id));
        else draw(`[data-heat="${heatOf(id)}"][data-cap="${id}"]`);
      };
      ui.local.heat[id] = e;
      paint();
      await persist();
      const r = await callPri({
        action: 'heat',
        id,
        heat,
        ...(comment ? {
          comment
        } : {})
      });
      if (r?.ok) {
        delete ui.local.heat[id];
        ui.file.caps[id] = {
          heat,
          comment,
          at: isoOk(r.updated) || e.at,
          unsent: false
        };
        delete ui.msg[id];
      } else if (r && r.ok === false) { // le lanceur a refusé : ce qu'il tient fait foi
        delete ui.local.heat[id];
        if (before && !before.unsent) ui.file.caps[id] = before;
        refused(r.reason, id);
      } // sinon (pas de lanceur) : la valeur reste sur l'appareil, « non envoyé »
      await persist();
      paint();
    });
    const putAmend = (id, comment) => sending = sending.then(async () => {
      const e = {
        comment,
        at: new Date().toISOString(),
        unsent: true
      };
      ui.local.amend[id] = e;
      const line = stateLine('a:' + id);
      if (line) line.textContent = stateText(e);
      await persist();
      const r = await callPri({
        action: 'amend',
        id,
        comment
      });
      if (r?.ok) {
        delete ui.local.amend[id];
        ui.file.items[id] = comment ? {
          comment,
          at: isoOk(r.updated) || e.at
        } : undefined;
        if (!comment) delete ui.file.items[id];
      } else if (r && r.ok === false) {
        delete ui.local.amend[id];
        refused(r.reason, id);
      }
      await persist();
      const l2 = stateLine('a:' + id);
      if (l2) l2.textContent = stateText(amendOf(id));
    });
    const flush = async () => {
      for (const [id, e] of Object.entries(ui.local.heat)) await putHeat(id, e.heat, e.comment);
      for (const [id, e] of Object.entries(ui.local.amend)) await putAmend(id, e.comment);
    };

    // ---- gestes (un seul jeu d'écouteurs par élément : un nouveau dessin de l'écran remplace le précédent)
    view.__rm?.abort();
    const ac = view.__rm = new AbortController(),
      sig = {
        signal: ac.signal
      };
    view.__rmFold?.(); // un pli ouvert ou fermé à la main est retenu pour le prochain dessin (UN écouteur, celui de fold.js)
    view.__rmFold = FO.wireFolds(view, (k, open) => {
      const [kind, id] = [k.split(':')[0], k.slice(k.indexOf(':') + 1)];
      if (kind === 'b') open ? ui.blocs.add(id) : ui.blocs.delete(id);
      else if (kind === 'g') open ? ui.groups.add(id) : ui.groups.delete(id);
      else if (kind === 'p') ui.pgroups.set(id, open);
      else if (kind === 'pb') open ? ui.pblocs.add(id) : ui.pblocs.delete(id);
      else if (kind === 'ps') ui.psec.set(id, open);
      else if (k === 'ask') ui.ask = open;
    });
    view.addEventListener('click', e => {
      const q = s => e.target.closest?.(s);
      const bv = q('[data-view]');
      if (bv) {
        ui.view = bv.dataset.view === 'prio' ? 'prio' : 'plan';
        saveStore(c, {
          view: ui.view
        });
        return draw(`[data-view="${ui.view}"]`);
      }
      const bl = q('[data-line]');
      if (bl) {
        const k = bl.dataset.line;
        ui.lines.has(k) ? ui.lines.delete(k) : ui.lines.add(k);
        return draw(`[data-line="${CSS.escape(k)}"]`);
      }
      const bm = q('[data-more]');
      if (bm) {
        ui.more.add(bm.dataset.more);
        return draw(`[data-g="${CSS.escape(bm.dataset.more)}"] summary`);
      }
      const bn = q('[data-nop]');
      if (bn) {
        const k = bn.dataset.nop;
        ui.nop.has(k) ? ui.nop.delete(k) : ui.nop.add(k);
        return draw(`[data-nop="${CSS.escape(k)}"]`);
      }
      const bh = q('[data-heat]');
      if (bh && !bh.disabled) {
        const id = bh.dataset.cap;
        if (!CAP.test(id) || !HEATS.includes(bh.dataset.heat) || bh.dataset.heat === heatOf(id)) return;
        const ta = view.querySelector(`textarea[data-comment="${CSS.escape(id)}"]`);
        putHeat(id, bh.dataset.heat, cleanText(ta ? ta.value : entry(id)?.comment || ''));
      }
    }, sig);
    view.addEventListener('input', e => {
      const ta = e.target.closest?.('textarea[data-comment], textarea[data-amend]');
      if (!ta) return;
      if (ta.dataset.comment) ui.drafts['h:' + ta.dataset.comment] = ta.value;
      else ui.drafts['a:' + ta.dataset.amend] = ta.value;
    }, sig);
    view.addEventListener('change', e => { // le champ est écrit quand on le quitte
      const ta = e.target.closest?.('textarea[data-comment], textarea[data-amend]');
      if (!ta) return;
      const text = cleanText(ta.value);
      if (ta.dataset.comment) {
        const id = ta.dataset.comment;
        if (CAP.test(id) && ids.has(id) && text !== (entry(id)?.comment || '')) putHeat(id, heatOf(id), text);
      } else if (ID.test(ta.dataset.amend) && text !== (amendOf(ta.dataset.amend)?.comment || '')) putAmend(ta.dataset.amend, text);
    }, sig);

    // #roadmap?fiche=SOG-nnnn (SOG-0410, « Ouvrir dans la feuille de route » d'un signalement) : la fiche montrée là où elle est, dans la vue Priorités, son groupe et son dépliage ouverts
    const target = typeof query?.fiche === 'string' && ID.test(query.fiche) ? fiches.find(f => f.id === query.fiche) : null;
    if (target) {
      ui.view = 'prio';
      ui.pgroups.set(target.cap, true);
      if (heatOf(target.cap) === 'chaud') ui.psec.set('hot', true);
      else if (heatOf(target.cap) === 'froid') ui.psec.set('cold', true);
      else if (blocOf(target.cap)) ui.pblocs.add(blocOf(target.cap).id);
      ui.lines.add(target.id);
    }
    draw();
    if (target) view.querySelector(`[data-fiche="${CSS.escape(target.id)}"]`)?.scrollIntoView({
      block: 'center'
    });
    // ce que le lanceur tient déjà (organisation/PRIORITES.json), puis l'envoi de ce que l'appareil gardait
    const got = await callPri({
      action: 'get'
    });
    if (got?.ok) {
      ui.file.caps = cleanHeat(got.caps, ids);
      for (const [k, v] of Object.entries(cleanAmend(got.items, true))) ui.file.items[k] = v;
      const typing = view.querySelector('textarea:focus');
      if (!typing) draw();
      await flush();
    }
  }

  window.SogRoadmap = {
    screen,
    T
  };
})();
