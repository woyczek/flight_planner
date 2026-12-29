// V3 missions — « Demander des missions à un assistant » (dans « Ajouter des missions ») : l'auteur règle quelques listes, copie une
// demande toute faite, la colle dans l'assistant de son choix, puis colle la réponse dans le champ de dessous (paste.js la lit).
// Rien ne part sur le réseau : un texte copié, rien d'autre. Aucun assistant n'est nommé.
//
// D'où viennent les listes : rien n'est retapé ici.
//   la demande  : mission_prompt.js, construit depuis docs/technique/PROMPT_GENERATEUR_MISSIONS.md (la seule source du texte) ;
//   les familles : les thèmes de la suite (frame/lib/mission_themes.js), dites par la fonction du module, réduites à celles que la
//                  demande connaît (son § 2) ;
//   les théâtres : ceux de l'atelier (editor.js, THEATRES), puis ceux que le registre de la compagnie porte déjà ;
//   le numéro    : celui de l'atelier (editor.js, numbering), d'après le registre lu.
//
// API :
//   load() → Promise<boolean> : la demande est chargée (une fois) ;
//   familiesOf(text) → les codes de famille du § 2 de la demande ;
//   requestText(text, v, numbers) → la demande, ses paramètres réglés ; numbers : la valeur de PROCHAINS_NUMEROS ;
//   html(s, h) → le bloc ; fill(s, h) : le peint sur place quand la demande est arrivée (le texte déjà collé dessous reste) ;
//   input(s, el, h) → un réglage changé (data-k="ask") ; copy(s, h) → « Copier la demande ».
//   h, donné par module.js : { families(lang) → [{ code, label }], number(code) → { id, series }, theatres() → [texte] }.
//
// L'état de la séance (s.ask) : les réglages, gardés tant que le module est monté ; jamais écrits.
import {
  copyAndTell
} from '../../frame/lib/clipboard.js';
import {
  fold
} from '../../frame/lib/fold.js';
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition

const esc = globalThis.FrameEsc;

/** Le mot de la demande pour « au choix de l'assistant » : TYPE et THÉÂTRE disent « aléatoire », les autres « libre ». */
const ANY = 'aléatoire',
  FREE = 'libre';

/** Les réglages au départ : une opération (plus courte à relire), deux équipes, l'anglais en plus du français. */
const START = Object.freeze({
  family: ANY,
  theatre: ANY,
  count: '1',
  teams: '2',
  duration: FREE,
  rdv: FREE,
  aar: FREE,
  exercise: FREE,
  ground: FREE,
  langs: 'en'
});

/** Le paramètre de la demande que chaque réglage pose. */
const PARAM = Object.freeze({
  family: 'TYPE',
  theatre: 'THÉÂTRE',
  count: 'NOMBRE_MISSIONS',
  teams: 'ÉQUIPES_SOG',
  duration: 'DURÉE',
  rdv: 'RENDEZ_VOUS',
  aar: 'RAVITAILLEMENT',
  exercise: 'EXERCICE',
  ground: 'ÉQUIPES_SOL',
  langs: 'TRADUCTIONS'
});

export const TX = {
  title: ['Demander des missions à un assistant', 'Ask an assistant for missions', 'Einen Assistenten um Missionen bitten',
    'Pedir misiones a un asistente'
  ],
  hint: ['Copiez la demande et collez-la dans votre assistant. Rien n’est envoyé d’ici.',
    'Copy the request and paste it into your assistant. Nothing is sent from here.',
    'Kopieren Sie die Anfrage und fügen Sie sie in Ihren Assistenten ein. Von hier wird nichts gesendet.',
    'Copie la solicitud y péguela en su asistente. Desde aquí no se envía nada.'
  ],
  family: ['Famille', 'Family', 'Familie', 'Familia'],
  theatre: ['Théâtre', 'Theatre', 'Schauplatz', 'Teatro'],
  count: ['Nombre d’opérations', 'Number of operations', 'Anzahl der Operationen', 'Número de operaciones'],
  teams: ['Équipes en vol', 'Flying teams', 'Fliegende Teams', 'Equipos en vuelo'],
  more: ['Autres réglages', 'Other settings', 'Weitere Einstellungen', 'Otros ajustes'],
  duration: ['Durée', 'Duration', 'Dauer', 'Duración'],
  rdv: ['Rendez-vous', 'Rendezvous', 'Treffpunkt', 'Encuentro'],
  aar: ['Ravitaillement en vol', 'Air refuelling', 'Luftbetankung', 'Reabastecimiento en vuelo'],
  exercise: ['Exercice', 'Exercise', 'Übung', 'Ejercicio'],
  ground: ['Équipes au sol', 'Ground teams', 'Bodenteams', 'Equipos en tierra'],
  langs: ['Traductions', 'Translations', 'Übersetzungen', 'Traducciones'],
  any: ['Au choix de l’assistant', 'The assistant chooses', 'Der Assistent wählt', 'A elección del asistente'],
  with: ['Avec', 'With', 'Mit', 'Con'],
  without: ['Sans', 'Without', 'Ohne', 'Sin'],
  yes: ['Oui', 'Yes', 'Ja', 'Sí'],
  no: ['Non', 'No', 'Nein', 'No'],
  d_XS: ['30 à 45 min', '30 to 45 min', '30 bis 45 min', 'De 30 a 45 min'],
  d_S: ['45 min à 1 h 30', '45 min to 1 h 30', '45 min bis 1 h 30', 'De 45 min a 1 h 30'],
  d_M: ['1 h 30 à 3 h', '1 h 30 to 3 h', '1 h 30 bis 3 h', 'De 1 h 30 a 3 h'],
  d_L: ['3 à 5 h', '3 to 5 h', '3 bis 5 h', 'De 3 a 5 h'],
  d_XL: ['5 à 8 h', '5 to 8 h', '5 bis 8 h', 'De 5 a 8 h'],
  l_en: ['Anglais', 'English', 'Englisch', 'Inglés'],
  l_all: ['Anglais, allemand et espagnol', 'English, German and Spanish', 'Englisch, Deutsch und Spanisch', 'Inglés, alemán y español'],
  l_none: ['Français seul', 'French only', 'Nur Französisch', 'Solo francés'],
  number: ['Prochain numéro d’après votre registre : {id}.', 'Next number, from your registry: {id}.',
    'Nächste Nummer nach Ihrem Register: {id}.', 'Próximo número según su registro: {id}.'
  ],
  numbers: ['Les numéros suivront votre registre, famille par famille.', 'The numbers will follow your registry, family by family.',
    'Die Nummern folgen Ihrem Register, Familie für Familie.', 'Los números seguirán su registro, familia por familia.'
  ],
  copy: ['Copier la demande', 'Copy the request', 'Anfrage kopieren', 'Copiar la solicitud'],
  copied: ['Demande copiée. Collez-la dans votre assistant.', 'Request copied. Paste it into your assistant.',
    'Anfrage kopiert. Fügen Sie sie in Ihren Assistenten ein.', 'Solicitud copiada. Péguela en su asistente.'
  ],
  manual: ['La copie est refusée ici : copiez le texte affiché sous le bouton.',
    'Copying is refused here: copy the text shown under the button.',
    'Das Kopieren wird hier verweigert: Kopieren Sie den Text unter der Schaltfläche.',
    'Aquí se rechaza la copia: copie el texto que aparece bajo el botón.'
  ],
  box: ['Le texte de la demande', 'The text of the request', 'Der Text der Anfrage', 'El texto de la solicitud'],
  then: [
    'Collez ensuite sa réponse entière ci-dessous. Chaque mission ajoutée reste « à vérifier par l’auteur », lieux et positions compris.',
    'Then paste its whole answer below. Every mission added stays “to be checked by the author”, places and positions included.',
    'Fügen Sie danach die ganze Antwort unten ein. Jede hinzugefügte Mission bleibt „vom Autor zu prüfen“, Orte und Positionen eingeschlossen.',
    'Pegue después su respuesta entera abajo. Cada misión añadida queda «por verificar por el autor», lugares y posiciones incluidos.'
  ],
  failed: ['La demande n’a pas pu être lue sur cet appareil.', 'The request could not be read on this device.',
    'Die Anfrage konnte auf diesem Gerät nicht gelesen werden.', 'No se pudo leer la solicitud en este dispositivo.'
  ]
};

let LOADING = null; // la lecture de la demande, une seule pour la page

/** Le texte de la demande, '' tant qu'il n'est pas chargé. */
const promptText = () => typeof globalThis.MISSION_PROMPT === 'string' ? globalThis.MISSION_PROMPT : '';

/** Voir l'en-tête ; un échec se retente à l'ouverture suivante. */
export function load() {
  if (promptText()) return Promise.resolve(true);
  LOADING ||= import(new URL('./mission_prompt.js?v=0', import.meta.url).href).then(() => !!promptText()).catch(() => false).then(ok => {
    if (!ok) LOADING = null;
    return ok;
  });
  return LOADING;
}

/** Voir l'en-tête : une ligne de la table du § 2 commence par le code, puis son nom entre parenthèses. */
export function familiesOf(text) {
  const t = String(text || ''),
    a = t.indexOf('\n2. FAMILLES'),
    b = t.indexOf('\n3. ', a + 1);
  return a < 0 ? [] : [...t.slice(a, b < 0 ? undefined : b).matchAll(/^([A-Z]{2,24}) +\(/gm)].map(m => m[1]);
}

/** Voir l'en-tête. Un paramètre est « NOM = valeur » en tête de la demande ; sa valeur de départ est un seul mot. */
export function requestText(text, v, numbers) {
  const values = Object.entries(PARAM).map(([k, name]) => [name, String(v?.[k] ?? START[k])]);
  let out = String(text || '');
  for (const [name, value] of [...values, ['PROCHAINS_NUMEROS', String(numbers || 'auto')]])
    out = out.replace(new RegExp(`^( *${name} *= *)\\S+`, 'm'), (_, head) => head + value);
  return out;
}

/** Les réglages de la séance. */
const settings = s => s.ask ||= {
  ...START
};

/** Les familles offertes : celles de la suite que la demande connaît. */
function families(s, h) {
  const known = new Set(familiesOf(promptText()));
  return h.families(s.ctx.lang?.() || 'fr').filter(f => known.has(f.code));
}

/** La valeur de PROCHAINS_NUMEROS : la famille choisie, sinon toutes. */
function numbersOf(s, h) {
  const v = settings(s),
    say = code => {
      const n = h.number(code);
      return n.id ? `${code} ${n.id} série ${n.series}` : '';
    };
  return (v.family === ANY ? families(s, h).map(f => say(f.code)) : [say(v.family)]).filter(Boolean).join(' · ');
}

/** « Prochain numéro d'après votre registre : S-004. » */
function numberLine(s, h) {
  const v = settings(s),
    id = v.family === ANY ? '' : h.number(v.family).id;
  return id ? s.tt(TX.number, {
    id
  }) : s.tt(TX.numbers);
}

/** Le contenu du pli, une fois la demande chargée. */
function bodyHtml(s, h) {
  const v = settings(s),
    tt = k => s.tt(TX[k]),
    field = (k, list) => `<label class="f-field"><span>${esc(tt(k))}</span><select data-k="ask" data-f="${k}">${list.map(([value, label]) =>
      `<option value="${esc(value)}"${value === v[k] ? ' selected' : ''}>${esc(label)}</option>`).join('')}</select></label>`,
    upTo = (from, to) => Array.from({
      length: to - from + 1
    }, (_, i) => [String(from + i), String(from + i)]),
    free = [FREE, tt('any')],
    any = [ANY, tt('any')];
  const more = `<div class="f-grid ms-askgrid">
      ${field('duration', [free, ...['XS', 'S', 'M', 'L', 'XL'].map(d => [d, tt(`d_${d}`)])])}
      ${field('rdv', [free, ['avec', tt('with')], ['sans', tt('without')]])}
      ${field('aar', [free, ['oui', tt('yes')], ['non', tt('no')]])}
      ${field('exercise', [free, ['oui', tt('yes')], ['non', tt('no')]])}
      ${field('ground', [free, ...upTo(0, 3)])}
      ${field('langs', [['en', tt('l_en')], ['en, de, es', tt('l_all')], ['aucune', tt('l_none')]])}
    </div>`;
  return `<p class="f-muted">${esc(tt('hint'))}</p>
    <div class="f-grid ms-askgrid">
      ${field('family', [any, ...families(s, h).map(f => [f.code, f.label])])}
      ${field('theatre', [any, ...h.theatres().map(t => [t, t])])}
    </div>
    <div class="ms-askpair">${field('count', upTo(1, 9))}${field('teams', upTo(1, 5))}</div>
    ${fold({
      key: 'askmore',
      title: tt('more'),
      body: more
    })}
    <p class="f-muted" data-asknumber>${esc(numberLine(s, h))}</p>
    <div class="f-row"><button type="button" data-do="askcopy">${esc(tt('copy'))}</button></div>
    <textarea class="ms-askbox" data-askbox rows="6" readonly hidden aria-label="${esc(tt('box'))}"></textarea>
    <p class="f-muted">${esc(tt('then'))}</p>`;
}

/** Les règles du bloc : deux listes larges, deux nombres sur UNE ligne même au téléphone. */
const STYLE = `[data-module="missions"] .ms-promptstep .ms-askgrid{--f-min:min(100%,300px)}
[data-module="missions"] .ms-promptstep .ms-askpair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 12px;align-items:end;max-width:620px}
[data-module="missions"] .ms-promptstep .ms-askbox{width:100%;box-sizing:border-box;margin-top:8px}`;

/** Voir l'en-tête : le pli, fermé à l'arrivée. */
export function html(s, h) {
  return `<style>${STYLE}</style><section class="ms-promptstep" data-promptstep>${fold({
    key: 'ask',
    title: s.tt(TX.title),
    body: `<div data-askbody>${promptText() ? bodyHtml(s, h) : ''}</div>`
  })}</section>`;
}

/** Voir l'en-tête. */
export async function fill(s, h) {
  const ok = await load(),
    body = s.add ? s.el.querySelector('[data-askbody]') : null;
  if (!body || body.childElementCount) return;
  body.innerHTML = ok ? bodyHtml(s, h) : `<p data-askfailed>${esc(s.tt(TX.failed))}</p>`;
}

/** Voir l'en-tête : le réglage retenu, la ligne du numéro suivie ; rien d'autre n'est redessiné. */
export function input(s, el, h) {
  const k = el.dataset.f;
  if (!Object.hasOwn(START, k) || el.tagName !== 'SELECT') return;
  settings(s)[k] = el.value;
  const line = s.el.querySelector('[data-asknumber]');
  if (line) line.textContent = numberLine(s, h);
}

/** Voir l'en-tête : le texte copié, ou montré sous le bouton quand la copie est refusée (le repli du cadre). */
export function copy(s, h) {
  return copyAndTell(s.ctx, requestText(promptText(), settings(s), numbersOf(s, h)), {
    ok: s.tt(TX.copied),
    manual: s.tt(TX.manual),
    box: s.el.querySelector('[data-askbox]')
  });
}
