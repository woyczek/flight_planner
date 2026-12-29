// V3 fuel — le brief du vol en texte (SPEC § 9.11) : le même brief, sans mise en page, pour le coller ailleurs (un message, une note, le
// bloc-notes du simulateur). Calcul pur (ni page, ni stockage, ni réseau) : il ne lit que le MODÈLE de buildBrief (brief.js), celui que le
// panneau dessine — mêmes parties, même ordre, mêmes phrases ; rien n'est recalculé, rien n'est ajouté.
//
// API :
//   textOf(m, tt) → le texte, une ligne par fait, les parties séparées par une ligne vide, leur titre en capitales. Une ligne est
//     « libellé : valeur » : aucune colonne alignée par des espaces (le texte se colle dans des polices à chasse variable). Les liens des
//     cartes n'y sont pas (des adresses du poste, sans usage ailleurs) ; les aides de la route y sont.
import {
  TX
} from './brief_view.js';

const clean = s => String(s ?? '').replace(/<[^>]*>/g, ' ').replace(/[ \t\u00a0]+/g, ' ')
  .trim(), // une ligne déjà en HTML sûr (l'ILS) : ses mots seuls
  line = (k, v, note) => v ? `${k}${note ? ` (${note})` : ''} : ${v}` : `${k}${note ? ` (${note})` : ''}`;

/** Le brief en texte, d'après le modèle de buildBrief (voir l'en-tête). */
export function textOf(m, tt) {
  const out = [],
    part = (title, side, lines) => {
      const L = lines.map(clean).filter(Boolean);
      if (L.length) out.push([`${tt(title).toUpperCase()}${side ? ` (${clean(side)})` : ''}`, ...L].join('\n'));
    };
  out.push([`${tt(TX.title).toUpperCase()} — ${clean(m.head.title)}`, clean(m.head.line), clean(m.unread.text), clean(m.unread.later)].filter(Boolean).join('\n'));
  part(TX.points, '', m.points.length ? m.points.map(p => `- ${tt(p.level === 'red' ? TX.lvRed : TX.lvAmber)} : ${p.text}${p.source ? ` (${p.source})` : ''}`) : [tt(TX.pointsNone)]);
  if (m.fuel) {
    const f = m.fuel;
    part(TX.fuel, f.unit, [...f.rows.map(r => line(r.label, r.value, r.note)), line(f.total.label, f.total.value, f.total.note),
      f.carried.value ? line(f.carried.label, f.carried.value) : '', f.carried.say, ...f.reperes.map(r => line(r.label, r.value, r.why))
    ]);
  }
  if (m.mass) part(TX.mass, m.mass.side, m.mass.absent ? [m.mass.absent] : [...m.mass.rows.map(r => line(r.label, r.value, r.note)), ...m
    .mass.notes
  ]);
  const wx = m.wx;
  part(TX.wx, wx.side, [wx.none, ...wx.stations.flatMap(s => [
    [`${s.id} ${s.role}`, s.cat, s.forText].filter(Boolean).join(' · '), ...s.lines.map(l => `${l.label} ${l.raw}`), ...(s.says || []), s.say
  ]), ...(wx.enroute ? [`${tt(TX.enroute)} ${wx.enroute.head}`, ...wx.enroute.lines] : [])]);
  part(TX.route, m.route.side, [m.route.text, ...m.route.rows.map(r => line(r.k, r.html ? clean(r.html) : r.v))]);
  if (m.hours) part(TX.hours, tt(TX.utc), m.hours.rows.map(r => line(r.k, r.v)));
  if (m.nav) part(TX.nav, '', [TX.navCols.map(c => tt(c)).join(' | '), ...m.nav.rows.map(r => [r.to, ...r.cells].join(' | '))]);
  if (m.charts.aids) part(TX.charts, '', [m.charts.aids]);
  out.push(clean(m.foot));
  return out.join('\n\n');
}
