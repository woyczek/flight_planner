// Module d'exemple d'une PAGE GARDÉE (SOG-0874, frame/INTEGRATION.md § 6.2) : hello (modules/hello/) plus meta.keepAlive, suspend() et resume(). Poste de développement seulement.
// Le module de départ, sans page gardée, est hello : celui-ci n'en change que ce qui sert la page gardée.
// (le reste de l'en-tête de hello vaut ici)
//   · meta : ce qu'il lit et écrit (préfixes du dépôt des données, règle de fusion), son application, son niveau ;
//   · mount(el, ctx) : dessine dans el ; ctx.data (sa part de la couche de données), ctx.t (textes [fr, en, de, es]),
//     ctx.notify, ctx.ask, ctx.identity (lecture seule), ctx.aerodb (service), ctx.net (appels sortants) ;
//   · ctx.consume(clés) : une demande d'un autre module ou d'un lien (#keepdemo?note=…) prise une fois, puis retirée de l'adresse ;
//   · unmount() : arrête ce qu'il a lancé (observateurs) ; le cadre vide el.
// Une note par pilote, pilot/<trigramme>/keepdemo.json (préfixe pilot/ partagé avec d'autres modules : fuel, maps), et
// une copie locale de l'appareil, jamais synchronisée (politique « cache ») : cache/keepdemo/last.json.
import {
  meta
} from './meta.js'; // SOG-0728 : la meta du module (littéraux, sans import), lue par le cadre sans ouvrir ce fichier
export {
  meta
};

const TX = {
  title: ['Essayer le cadre', 'Try the frame', 'Den Rahmen ausprobieren', 'Probar el marco'],
  hello: ['Bonjour {who}.', 'Hello {who}.', 'Hallo {who}.', 'Hola {who}.'],
  nobody: ['inconnu (trigramme à régler : ⚙)', 'stranger (set your trigram: ⚙)', 'Unbekannter (Trigramm einstellen: ⚙)',
    'desconocido (trigrama por ajustar: ⚙)'
  ],
  note: ['Note de vol (synchronisée)', 'Flight note (synchronised)', 'Flugnotiz (synchronisiert)', 'Nota de vuelo (sincronizada)'],
  save: ['Enregistrer', 'Save', 'Speichern', 'Guardar'],
  saved: ['Note enregistrée : elle partira à la prochaine synchronisation.', 'Note saved: it will leave at the next synchronisation.',
    'Notiz gespeichert: sie geht bei der nächsten Synchronisation hinaus.', 'Nota guardada: saldrá en la próxima sincronización.'
  ],
  // aucun dépôt rattaché (data.status().noRepo) : rien ne part, la note reste sur ce poste
  savedHere: ['Note enregistrée sur ce poste.', 'Note saved on this workstation.', 'Notiz auf diesem Rechner gespeichert.',
    'Nota guardada en este equipo.'
  ],
  local: ['Dernière ouverture de ce module sur cet appareil : {d}', 'Last time this module was opened on this device: {d}',
    'Letztes Öffnen dieses Moduls auf diesem Gerät: {d}', 'Última apertura de este módulo en este dispositivo: {d}'
  ],
  first: ['première fois', 'first time', 'erstes Mal', 'primera vez'],
  aero: ['Base aéronautique : {s}', 'Aeronautical database: {s}', 'Luftfahrtdatenbank: {s}', 'Base aeronáutica: {s}'],
  noAero: ['non chargée', 'not loaded', 'nicht geladen', 'no cargada'],
  asked: ['Texte proposé par le lien : {s}', 'Text offered by the link: {s}', 'Vom Link vorgeschlagener Text: {s}',
    'Texto propuesto por el enlace: {s}'
  ]
};

let stop = null,
  host = null, // la section du module (le cadre la garde en mémoire quand on la quitte)
  showNote = null; // relit la note dans la couche de données et la met en place (rempli par mount)

export async function mount(el, ctx) {
  const {
    data,
    t,
    notify
  } = ctx;
  const tri = ctx.identity.trigram || '';
  const path = `pilot/${tri || 'ANON'}/keepdemo.json`;
  const last = await data.get('cache/keepdemo/last.json');
  await data.put('cache/keepdemo/last.json', {
    at: new Date().toISOString()
  });
  const aero = ctx.aerodb?.status ? await Promise.resolve(ctx.aerodb.status()).catch(() => null) : null;
  // une demande portée par l'adresse (#keepdemo?note=…) : prise une fois, puis retirée de l'adresse par le cadre (un rechargement
  // ou un retour ne la rejoue pas) ; frame/INTEGRATION.md § 6.1
  const asked = ctx.consume?.('note').note || '';
  el.innerHTML = `<h1>${t(TX.title)}</h1>
    <div class="f-card"><p>${t(TX.hello, { who: tri || t(TX.nobody) })}</p>
    <p class="f-muted">${t(TX.local, { d: last?.at ? new Date(last.at).toLocaleString() : t(TX.first) })}</p>
    <p class="f-muted">${t(TX.aero, { s: aero ? JSON.stringify(aero).slice(0, 120) : t(TX.noAero) })}</p>
    ${asked ? `<p data-asked>${t(TX.asked, { s: asked.replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`) })}</p>` : ''}</div>
    <div class="f-card"><label class="f-field">${t(TX.note)}<textarea data-note rows="3"></textarea></label>
    <button type="button" class="primary" data-save>${t(TX.save)}</button></div>`;
  const area = el.querySelector('[data-note]');
  /** Note lue dans la couche de données (écrite ici, ou reçue d'un autre appareil). */
  let shown =
    null; // la dernière valeur de la couche de données mise dans le champ : un brouillon tapé depuis n'est écrasé que par une AUTRE valeur enregistrée
  const show = async () => {
    const v = (await data.get(path))?.note || '';
    if (v === shown) return;
    shown = v;
    if (document.activeElement !== area && area.value !== v) area.value = v;
  };
  await show();
  showNote = show;
  host = el;
  stop = data.watch(path, show);
  el.querySelector('[data-save]').onclick = async () => {
    await data.put(path, {
      pilote: tri,
      note: area.value,
      updated_at: new Date().toISOString()
    });
    notify(t((await data.status?.())?.noRepo ? TX.savedHere : TX.saved), 'ok');
  };
}

export function unmount() {
  stop?.();
  stop = null;
}

// Page gardée (meta.keepAlive, frame/INTEGRATION.md § 6.2) : quitter la page l'appelle au lieu de unmount() ; la vue reste en mémoire, intacte (le brouillon tapé dans le champ aussi).
// Suspendue, elle ne fait RIEN : ici il n'y a ni minuteur ni écouteur à arrêter, et le cadre retient les avis de data.watch (remis à la reprise).
export function suspend() {
  if (host) host.dataset.kept = 'suspended'; // visible pour qui regarde (les essais) : la page est en mémoire, endormie
}

/** Retour sur la page : relit la note COURANTE et la met en place (un brouillon en cours de saisie n'est pas écrasé : show() ne touche pas au champ actif ou déjà à jour). */
export async function resume() {
  if (host) host.dataset.kept = 'resumed';
  await showNote?.();
}
