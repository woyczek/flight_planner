// « Mes missions affectées » en tête de la liste des Missions (SOG-0114 (A), SOG-0442) : les affectations de ce pilote et leurs marques de
// lecture, lues au montage avant le premier dessin des lignes (N315), et le groupe peint à sa place à chaque dessin de la liste. Sorti de
// module.js le 13/12/2026 (I65 : le fichier passait 3 000 lignes avec N315), tel quel ; le calcul pur reste dans assigned.js.
import * as AS from './assigned.js';
import * as DR from './drawers.js'; // SOG-0442 : mon carnet d'une mission (le « lu » de l'enveloppe), pour la marque de la liste
import * as MS from '../../frame/lib/mission.js';
import '../../frame/lib/esc.js'; // SOG-0927 : l'échappement HTML du cadre (FrameEsc), une seule définition

/** Les textes du groupe, en quatre langues (déplacés de module.js). */
export const TX = {
  // SOG-0114 (A) : les missions qu'une affectation de la compagnie donne à ce pilote
  assignedHead: ['Mes missions affectées', 'My assigned missions', 'Meine zugewiesenen Missionen', 'Mis misiones asignadas'],
  assignedOff: ['décollage {ad} {t}', 'take-off {ad} {t}', 'Start {ad} {t}', 'despegue {ad} {t}'],
  assignedFerry: ['convoyage', 'ferry', 'Überführung', 'traslado'],
  assignedRdv: ['rendez-vous {t}', 'rendezvous {t}', 'Treffen {t}', 'encuentro {t}'],
  // SOG-0442 (maquette v3 d'Affectation, validée par l'ergonome le 04/12) : l'astreinte, le convoyage que je vole avant ma mission, l'ordre
  // de convoyage, la marque de lecture — courte, jamais coupée ; la phrase entière « Ordre modifié depuis votre lecture. » est dans la fiche
  assignedStandby: ['Astreinte : {v}', 'Stand-by: {v}', 'Bereitschaft: {v}', 'Alerta: {v}'],
  standbyFromTo: ['du {a} au {b}', 'from {a} to {b}', 'von {a} bis {b}', 'del {a} al {b}'],
  standbyFrom: ['à partir du {a}', 'from {a}', 'ab {a}', 'desde el {a}'],
  standbyNotice: ['décollage sous {n} min', 'take-off within {n} min', 'Start binnen {n} min', 'despegue en menos de {n} min'],
  assignedFerryLeg: ['Convoyage avant la mission : {v}', 'Ferry flight before the mission: {v}', 'Überführung vor der Mission: {v}',
    'Traslado antes de la misión: {v}'
  ],
  // SOG-1020 (l'ergonome, 1er janv. 2027) : le convoyage d'avant la mission que personne ne vole ; « Affecter » le dit avec les mêmes mots
  ferryOpen: ['convoyage sans convoyeur', 'ferry flight without a ferry pilot', 'Überführung ohne Überführungspilot',
    'traslado sin piloto'
  ],
  // dit avant d'écrire, par « Affecter » et par « déplacer un vol » (Coordination) : un seul texte (l'ergonome, 1er janv. 2027)
  rdvLost: ['Le rendez-vous de {t} sera retiré de l’ordre de {p}.', 'The {t} rendezvous will be removed from the order of {p}.',
    'Das Treffen um {t} wird aus dem Auftrag von {p} entfernt.', 'El encuentro de las {t} se retirará de la orden de {p}.'
  ],
  orderTold: ['« {w} » sera signalé à {p}.', '“{w}” will be shown to {p}.', '„{w}“ wird {p} angezeigt.', 'Se indicará «{w}» a {p}.'],
  // « déplacer un vol » a la phrase sœur, mêmes mots d'attaque (`common`, modules/cpco/move_view.js)
  ferryShared: ['Convoyage commun : il reste à {t} pour {p} et {q} ; seul le décollage de {w} change.',
    'Shared ferry: it stays at {t} for {p} and {q}; only {w}’s take-off changes.',
    'Gemeinsame Überführung: Sie bleibt für {p} und {q} um {t}; nur der Start von {w} ändert sich.',
    'Traslado común: sigue a las {t} para {p} y {q}; solo cambia el despegue de {w}.'
  ],
  ferryOff: ['décollage {t}', 'take-off {t}', 'Start {t}', 'despegue {t}'],
  convoyFor: ['pour {p}', 'for {p}', 'für {p}', 'para {p}'],
  convoyTo: ['vers {ad}', 'to {ad}', 'nach {ad}', 'hacia {ad}'],
  orderUnread: ['ordre non lu', 'order not read', 'Auftrag ungelesen', 'orden no leída'],
  orderChanged: ['ordre modifié', 'order changed', 'Auftrag geändert', 'orden modificada'],
  meetOpen: ['Ouvrir', 'Open', 'Öffnen', 'Abrir'],
  meetCopy: ['Copier', 'Copy', 'Kopieren', 'Copiar']
};

/** Échappe un texte pour du HTML. */
const esc = globalThis.FrameEsc;

/** SOG-0114 (A) : les affectations de ce pilote et leurs marques de lecture, lues une fois au montage ; N315 : avant le premier dessin des
 *  lignes (le groupe est en tête de la liste, au-dessus d'elles). `live()` : le module est encore celui qui lit. */
export async function read(s, live) {
  const idx = await Promise.resolve().then(() => s.ctx.data.get('missions/affectations.json')).catch(() => null);
  if (!live()) return;
  s.assigned = AS.mine(idx, s.ctx.identity?.trigram);
  await marks(s, idx, live);
}
/** N395 : relues quand le fichier des affectations change. Une lecture encore en cours quand la liste se dessine (`drawn`) repeint le groupe
 *  UNE fois en finissant : sinon le pilote qui revient vite à la liste la voyait sans sa mission jusqu'au dessin suivant. Finie hors de ce
 *  retour, elle ne peint rien (N315 : rien n'arrive au-dessus des lignes sous le doigt). De deux lectures, la dernière partie compte seule. */
export async function reread(s, live) {
  const turn = s.assignedTurn = (s.assignedTurn || 0) + 1,
    last = () => live() && s.assignedTurn === turn;
  s.assignedReading = true; // assignedLate reste : la liste dessinée pendant la lecture d'avant attend celle-ci
  try {
    await read(s, last);
  } finally {
    if (last()) {
      const late = s.assignedLate;
      s.assignedReading = false;
      s.assignedLate = null;
      if (late) paint(s, late);
    }
  }
}
/** Le groupe peint au dessin de la liste ; une relecture en cours est notée, `reread` le repeindra (voir l'en-tête de `reread`). */
export function drawn(s, prepare) {
  if (s.assignedReading && s.el?.querySelector('[data-assigned]')) s.assignedLate = prepare;
  paint(s, prepare);
}
/** SOG-0442 : la marque de lecture de chaque mission affectée (AS.orderState) — mon carnet de la mission relu (pilot/<TRI>/missions/<id>.json,
 *  le « lu » de l'enveloppe de T3, dans la séance de cette affectation), lues avant le premier dessin des lignes. Une ligne de convoyage n'a pas
 *  d'enveloppe : pas de marque. Vingt missions au plus. */
async function marks(s, idx, live) {
  const me = MS.triOf(s.ctx.identity?.trigram),
    lines = Array.isArray(idx?.assignments) ? idx.assignments : [],
    mine = (s.assigned || []).filter(a => a.role === 'mission'),
    ids = [...new Set(mine.map(a => a.mission))].slice(0, 20),
    got = {};
  if (!me || !ids.length) return;
  await Promise.all(ids.map(async id => {
    const path = DR.bookPath(me, id),
      doc = path ? await Promise.resolve().then(() => s.ctx.data.get(path)).catch(() => null) : null,
      book = DR.bookFor(DR.readBook(doc, id), DR.seanceOf({
        mission: id,
        me,
        lines
      }));
    got[id] = AS.orderState(mine.find(a => a.mission === id), book?.readAt ?? null);
  }));
  if (!live()) return;
  s.assignedMarks = got; // peintes par le premier dessin des lignes, qui suit cette lecture (N315)
}
/** SOG-0114 (A) : « Mes missions affectées » en tête de la liste — dès qu'une affectation porte mon trigramme, et seulement alors
 *  (pas de drapeau d'usage) ; chaque ligne : la mission, le décollage (terrain, jour et heure Z), l'aéronef et l'indicatif, le rendez-vous et
 *  les canaux quand l'affectation les porte, « Préparer ce vol » en un geste. Jamais le tirage au sort. SOG-0442 (maquette v3 validée le
 *  04/12) : la marque « ordre non lu » / « ordre modifié » ; l'astreinte (sans « décollage » quand elle n'en a pas) ; le convoyage que je vole
 *  avant la mission, dit seulement (son geste est dans la liseuse) ; une ligne de convoyage dit pour qui et vers où, et son bouton prépare le
 *  convoyage. Les équipiers sont dans l'ordre de mission, jamais ici. Une immatriculation ne se coupe jamais. `prepare(s, id, kind)` : le bouton
 *  « Préparer ce vol » de module.js (la fiche le dessine aussi). */
export function paint(s, prepare) {
  const box = s.el?.querySelector('[data-assigned]');
  if (!box) return;
  const list = s.assigned || [],
    marks = s.assignedMarks || {},
    z = iso => iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)} ${iso.slice(11, 16)}Z` : '',
    nobr = t => t ? `<span class="ms-nobr">${esc(t)}</span>` : '',
    meet = m => `<span class="ms-meet" data-meet="${esc(m.kind)}">${esc(m.label)}${m.url ? ` <a class="f-linkbtn" href="${esc(m.url)}" target="_blank" rel="noopener noreferrer" data-meetopen>${esc(s.tt(TX.meetOpen))}</a>` : ''}${m.value ? ` <code>${esc(m.value)}</code> <button type="button" class="f-linkbtn" data-do="meetcopy" data-v="${esc(m.value)}">${esc(s.tt(TX.meetCopy))}</button>` : ''}</span>`,
    // la petite ligne de l'appareil : une astreinte sans décollage ne dit pas « décollage »
    off = a => a.takeoff || (a.departure && !a.standby) ? s.tt(TX.assignedOff, {
      ad: a.departure,
      t: z(a.takeoff)
    }).replace(/\s+/g, ' ').trim() : '',
    first = a => [a.ferry ? esc(s.tt(TX.assignedFerry)) : '', esc(off(a)), nobr([a.registration, a.type].filter(Boolean).join(' ')), esc(a
      .callsign)].filter(Boolean).join(' · '),
    // l'astreinte : son terrain quand la ligne n'a pas de décollage (« LFSO, du 07/12 22:00Z au 08/12 02:00Z, décollage sous 15 min »)
    standby = (sb, ad) => [ad, sb.endAt ? s.tt(TX.standbyFromTo, {
      a: z(sb.readyAt),
      b: z(sb.endAt)
    }) : s.tt(TX.standbyFrom, {
      a: z(sb.readyAt)
    }), sb.noticeMin != null ? s.tt(TX.standbyNotice, {
      n: sb.noticeMin
    }) : ''].filter(Boolean).join(', '),
    leg = f => [`${f.from} → ${f.to}`, f.takeoff ? s.tt(TX.ferryOff, {
      t: z(f.takeoff)
    }) : ''].filter(Boolean).join(', '),
    convoy = a => [a.forPilot ? s.tt(TX.convoyFor, {
      p: a.forPilot
    }) : '', a.destination ? s.tt(TX.convoyTo, {
      ad: a.destination
    }) : ''].filter(Boolean).join(', '),
    mark = a => a.role === 'mission' && marks[a.mission] ? ` <span class="ms-ordermark" data-order="${esc(marks[a.mission])}">${esc(s.tt(marks[a.mission] === 'changed' ? TX.orderChanged : TX.orderUnread))}</span>` : '',
    row = a => `<div class="f-item ms-assigned" data-assigned-id="${esc(a.mission)}" data-role="${esc(a.role)}"><span><b>${esc(a.mission)}</b>${mark(a)} ${esc(a.title)}<small class="f-muted">${first(a)}</small>${a.standby ? `<small data-standby>${esc(s.tt(TX.assignedStandby, { v: standby(a.standby, a.takeoff ? '' : a.departure) }))}</small>` : ''}${a.ferryLeg ? `<small data-ferryleg>${esc(s.tt(TX.assignedFerryLeg, { v: leg(a.ferryLeg) }))}</small>` : ''}${a.ferryOpen ? `<small data-ferryopen>${esc(s.tt(TX.ferryOpen))}</small>` : ''}${a.ferry && convoy(a) ? `<small data-convoy>${esc(convoy(a))}</small>` : ''}${a.rdv ? `<small data-rdv>${esc(s.tt(TX.assignedRdv, { t: a.rdv.startsWith('H') ? a.rdv : z(a.rdv) }))}</small>` : ''}${a.meet.length ? `<small class="ms-meets">${a.meet.map(meet).join('')}</small>` : ''}</span>${prepare(s, a.mission, a.role)}</div>`;
  box.hidden = !list.length;
  box.innerHTML = list.length ? `<h2 class="ms-asshead">${esc(s.tt(TX.assignedHead))}</h2><div class="f-list">${list.map(row).join('')}</div>` : '';
}
