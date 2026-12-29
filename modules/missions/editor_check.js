// V3 missions — « À vérifier par l'auteur » : une mission lue par « Ajouter des missions » porte cette marque jusqu'à ce que l'auteur dise,
// dans l'atelier, « Tout est vérifié ». L'écran ne peut pas savoir d'où vient un texte collé ou un fichier : toutes la portent.
//
// La marque est une clé du fichier, `author_check: pending`, au premier niveau : elle suit la mission d'un appareil à l'autre. Absente,
// la mission n'attend rien. « Tout est vérifié » la retire de la séance ; « Enregistrer » l'écrit, comme toute retouche.
//
// API (editor.js le rend sous le nom CHECK) :
//   pending(doc) → la mission attend son auteur ; bare(doc) → le document sans la marque ;
//   withMark(text, Y, doc) → le texte YAML avec la marque, ses commentaires et sa mise en page gardés (la forme de move.js) ; doc : la mission
//     déjà lue, dont le fichier est réécrit quand ce texte n'est pas UN document YAML — une mission ajoutée n'est jamais écrite sans la marque ;
//     une mission traduite reçoit aussi l'empreinte du français de chaque traduction (`translated_from`, sheet_lang.js) ;
//   settled(e, doc) → le document de la séance, sans la marque une fois levée ;
//   barHtml(s, doc) → l'encadré sous le titre ; rowHtml(doc, placed) → « position à vérifier » sur la ligne d'un lieu ;
//   badgeHtml(s) → la pastille « à vérifier » de la ligne et de la fiche du registre ;
//   KEY et DOES, act(s, b, h) : le geste, joué par la chaîne de l'atelier (VUES).
//
// La marque ne refuse aucun geste (enregistrer, affecter, publier) : elle se dit seulement.
//
// Dans l'atelier voilé, l'encadré dit la marque sans offrir le geste : on ne vérifie pas ce qu'on ne voit pas. Il ne dit jamais si la
// mission cache quelque chose — une mission existante s'ouvre toujours voilée.
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition
import {
  plain
} from '../../frame/lib/untrusted.js'; // un objet simple : la règle du cadre
import {
  STAMPS,
  stamps
} from './sheet_lang.js'; // l'empreinte du français dont vient chaque traduction

const esc = globalThis.FrameEsc,
  MARK = 'author_check',
  PENDING = 'pending';

const TX = {
  head: ['À vérifier par l’auteur.', 'To be checked by the author.', 'Vom Autor zu prüfen.', 'Por verificar por el autor.'],
  text: ['Mission lue par « Ajouter des missions » : relisez les textes, les lieux et les positions.',
    'Mission read by “Add missions”: read the texts, the places and the positions again.',
    'Mission über „Missionen hinzufügen“ gelesen: Prüfen Sie Texte, Orte und Positionen.',
    'Misión leída por «Añadir misiones»: revise los textos, los lugares y las posiciones.'
  ],
  veiled: ['Dévoilez la mission complète pour confirmer.', 'Reveal the whole mission to confirm.',
    'Decken Sie zum Bestätigen die ganze Mission auf.', 'Desvele la misión completa para confirmar.'
  ],
  done: ['Tout est vérifié', 'Everything is checked', 'Alles ist geprüft', 'Todo está verificado'],
  said: ['Marque levée. « Enregistrer » la retire du fichier.', 'Mark lifted. “Save” removes it from the file.',
    'Markierung aufgehoben. „Speichern“ entfernt sie aus der Datei.', 'Marca retirada. «Guardar» la quita del archivo.'
  ],
  undo: ['Annuler', 'Undo', 'Rückgängig', 'Deshacer'],
  badge: ['à vérifier', 'to check', 'zu prüfen', 'por verificar'],
  row: ['position à vérifier', 'position to check', 'Position zu prüfen', 'posición por verificar']
};

/** Voir l'en-tête. */
export const pending = doc => doc?.[MARK] === PENDING;

/** Voir l'en-tête. */
export function bare(doc) {
  if (!doc || typeof doc !== 'object' || !Object.hasOwn(doc, MARK)) return doc;
  const {
    [MARK]: gone, ...rest
  } = doc;
  return rest;
}

/** Voir l'en-tête : la clé d'un texte lu (non fiable) est retirée, la nôtre écrite au bout, le résultat relu ; une forme que cette retouche
 *  ne sait pas faire est réécrite entière. null : le texte n'est pas une mission lisible, et `doc` n'est pas donné. */
export function withMark(text, Y, known = null) {
  const read = t => Y.load(t, {
      schema: Y.CORE_SCHEMA
    }),
    src = String(text ?? ''),
    nl = /\r\n/.test(src) ? '\r\n' : '\n';
  let doc = null;
  try {
    doc = read(src);
  } catch {
    /* plusieurs documents, ou un texte illisible : la mission déjà lue, sinon rien */
  }
  if (!plain(doc)) doc = plain(known);
  if (!doc) return null;
  // l'empreinte se prend à la lecture, quand le français et ses traductions viennent d'arriver ensemble : une retouche du français dans
  // l'atelier, avant ou après « Tout est vérifié », se voit donc toujours
  const {
    [STAMPS]: had, ...rest
  } = bare(doc),
    from = stamps(doc),
    want = {
      ...rest,
      ...(from ? {
        [STAMPS]: from
      } : {}),
      [MARK]: PENDING
    },
    ours = l => l.startsWith(`${MARK}:`) || l.startsWith(`${STAMPS}:`),
    lines = src.replace(/\r\n/g, '\n').split('\n').filter(l => !ours(l)),
    out = `${lines.join('\n').replace(/\n*$/, '\n')}${from ? `${STAMPS}: ${JSON.stringify(from)}\n` : ''}${MARK}: ${PENDING}\n`;
  try {
    if (JSON.stringify(read(out)) === JSON.stringify(want)) return out.replace(/\n/g, nl);
  } catch {
    /* une forme du texte que l'ajout d'une ligne casse (un document écrit en accolades, plusieurs documents) : réécrite entière */
  }
  return Y.dump(want, {
    lineWidth: 160,
    noRefs: true
  });
}

/** Voir l'en-tête. */
export const settled = (e, doc) => e?.checked ? bare(doc) : doc;

/** Voir l'en-tête. */
export function barHtml(s, doc) {
  if (!pending(doc)) return '';
  const veil = !!s.ed?.veil;
  return `<div class="ms-check" role="status" data-edcheck><p><b>${esc(s.tt(TX.head))}</b> ${esc(s.tt(TX.text))}${veil ? ` ${esc(s.tt(TX.veiled))}` : ''}</p>${
    veil ? '' : `<button type="button" data-do="edchecked">${esc(s.tt(TX.done))}</button>`}</div>`;
}

/** Voir l'en-tête. `placed` : le lieu porte une position écrite (celle d'un code vient de la base, elle n'est pas à vérifier). */
export const rowHtml = (s, doc, placed) => placed && pending(doc) ? `<span class="ms-checkpos" data-edcheckpos>${esc(s.tt(TX.row))}</span>` :
  '';

/** Voir l'en-tête. */
export const badgeHtml = s => ` <span class="f-badge" data-kind="warn" data-rcheck title="${esc(s.tt(TX.head))}">${esc(s.tt(TX.badge))}</span>`;

/** Les règles de l'encadré et de la marque d'une ligne, posées dans le <style> de l'atelier. */
export const STYLE = `[data-module="missions"] .ms-check{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;justify-content:space-between;margin:0 0 12px;padding:10px 12px;border:1px solid var(--sog-warn);background:color-mix(in srgb,var(--sog-warn) 10%,var(--sog-surface))}
[data-module="missions"] .ms-check p{margin:0;flex:1 1 260px}
[data-module="missions"] .ms-checkpos{display:block;color:var(--sog-warn)}`;

/** Aucun champ (data-k) ; le geste (data-do) que l'atelier lui rend. */
export const KEY = null;
export const DOES = ['edchecked'];

/** « Tout est vérifié » : la marque part de la séance ; la note propose de la remettre. */
export function act(s, b, h) {
  const e = s.ed;
  if (!e || e.veil || !pending(h.doc(e))) return;
  e.checked = true;
  h.draw(s);
  s.ctx.notify(s.tt(TX.said), 'ok', {
    key: 'missions-author-check',
    ms: 10000,
    action: {
      label: s.tt(TX.undo),
      run: () => {
        if (h.state() !== s || s.ed !== e) return;
        e.checked = false;
        h.draw(s);
      }
    }
  });
}
