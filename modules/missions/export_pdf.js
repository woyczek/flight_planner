// V3 missions — « Télécharger la fiche » (couloir C du 23/12 ; l'ergonome, 23/12 au soir) : la fiche du pilote en PDF — les faits de la
// mission, l'aéronef, le résumé, la description, les risques, les équipes, les rendez-vous, les points tournants et les tiroirs
// OUVERTS — bâtie depuis LA VUE DE LA FICHE (pilotView du lecteur, drawers_run.js sees ; jamais le document lu : ce que la fiche ne
// montre pas ne peut pas y entrer, un champ ajouté plus tard non plus), dans un document jsPDF que l'APPELANT passe (la bibliothèque
// est celle du dépôt, apps/cpco/jspdf.umd.min.js 4.2.1, chargée par export_view.js : jamais un CDN). Pur au sens du module : ni DOM, ni
// stockage, ni réseau ; le document est rendu à l'appelant (il l'enregistre). Hors de cette passe : les cartes, l'exercice, la chronologie
// (V2 : mission_editor.html exportPdf, 2840-2932). Tout texte du fichier de mission est NON FIABLE : il va dans le PDF par doc.text (jamais
// une annotation, jamais de lien), après la même substitution typographique que la V2 (la police standard du PDF n'a ni œ, ni tirets longs).
//
// API : pdfOf(JsPDF, view, tt, { date }) → le document jsPDF (A4, portrait), pied numéroté « n / N » ; tt : (rangée de quatre mots) → le mot.
//   stemDocOf(view) → l'objet que export.js stemOf nomme (identifiant, type, titre, cible), tiré de la vue.

import {
  plain
} from '../../frame/lib/untrusted.js';
import {
  TX as X
} from './export.js';

export const TX = {
  // le libellé dit ce que fait le bouton : il rend un fichier (l'ergonome, 23/12 : ni flèche, ni nom de format seul)
  pdf: ['Télécharger la fiche', 'Download the sheet', 'Blatt herunterladen', 'Descargar la ficha'],
  pdfDone: ['Fiche téléchargée.', 'Sheet downloaded.', 'Blatt heruntergeladen.', 'Ficha descargada.'],
  facts: ['Faits de la mission', 'Mission facts', 'Einsatzdaten', 'Datos de la misión'],
  none: ['Non renseigné', 'Not set', 'Nicht angegeben', 'Sin indicar'],
  teamsN: ['Équipes impliquées', 'Teams involved', 'Beteiligte Teams', 'Equipos implicados'],
  acN: ['Aéronefs impliqués', 'Aircraft involved', 'Beteiligte Luftfahrzeuge', 'Aeronaves implicadas'],
  info: ['Information', 'Information', 'Information', 'Información'],
  value: ['Valeur', 'Value', 'Wert', 'Valor'],
  colPos: ['Position', 'Position', 'Position', 'Posición'],
  colDetails: ['Détails', 'Details', 'Details', 'Detalles'],
  // les mots de la section des tiroirs OUVERTS de la fiche (drawers_view.js, « Suite de la mission ») : la fiche et le PDF disent pareil
  suite: ['Suite de la mission', 'Rest of the mission', 'Fortsetzung der Mission', 'Continuación de la misión']
};

const LEFT = 20,
  WIDTH = 170,
  BOTTOM = 276;
const txt = v => String(v ?? '').trim();
const arr = v => Array.isArray(v) ? v : v ? [v] : [];
const obj = v => plain(v) || {};
/** La typographie que la police standard du PDF ne dessine pas (comme la V2 pdfSafe). */
export const safe = s => String(s ?? '').replace(/[’‘]/g, '\'').replace(/[“”«»]/g, '"').replace(/[—–]/g, ' - ').replace(/…/g, '...')
  .replace(/œ/g, 'oe')
  .replace(/Œ/g, 'OE').replace(/[\u202f\u00a0]/g, ' ').replace(/→/g, '->').replace(/[^\x09\x0a\x0d\x20-\x7e\u00a1-\u00ff]/g, '?');

/** Le nom de la fiche, depuis la vue (voir l'API). */
export const stemDocOf = v => ({
  mission: {
    id: obj(v).id,
    type: obj(v).type
  },
  title: obj(v).title,
  target: {
    name: obj(obj(v).target).name
  }
});

/** La fiche (voir l'en-tête). */
export function pdfOf(JsPDF, d, tt, {
  date = ''
} = {}) {
  const w = k => tt(X[k] || TX[k]),
    v = obj(d), // la vue de la fiche (readMission puis pilotView) : ses noms de champs, jamais ceux du fichier
    ac = arr(v.aircraft).filter(a => a && typeof a === 'object'),
    place = p => [txt(obj(p).name), txt(obj(p).icao)].filter(Boolean).join(' - '),
    pdf = new JsPDF({
      unit: 'mm',
      format: 'a4',
      orientation: 'portrait'
    });
  let y = 0;
  const page = () => {
      pdf.addPage('a4', 'portrait');
      y = 20;
    },
    room = h => {
      if (y + h > BOTTOM) page();
    },
    // un texte à la ligne, ligne à ligne (une page neuve quand la place manque)
    para = (s, size = 10.5, gap = 5.2) => {
      pdf.setFont('helvetica', 'normal');
      pdf.setFontSize(size);
      for (const line of pdf.splitTextToSize(safe(s), WIDTH)) {
        room(gap);
        pdf.text(line, LEFT, y);
        y += gap;
      }
      y += 2;
    },
    head = s => {
      room(18);
      pdf.setFont('helvetica', 'bold');
      pdf.setFontSize(14);
      pdf.text(safe(s), LEFT, y);
      y += 8;
    },
    // un tableau : une rangée de cellules par ligne, la largeur partagée, le texte à la ligne
    table = (heads, rows, widths) => {
      const total = widths.reduce((a, b) => a + b, 0),
        row = (cells, bold) => {
          pdf.setFont('helvetica', bold ? 'bold' : 'normal');
          pdf.setFontSize(8);
          const wrapped = cells.map((c, i) => pdf.splitTextToSize(safe(c), widths[i] - 3)),
            h = Math.max(8, ...wrapped.map(v => v.length * 4 + 3));
          room(h);
          if (bold) {
            pdf.setFillColor(224, 230, 234);
            pdf.rect(LEFT, y, total, h, 'F');
          }
          pdf.setDrawColor(150, 160, 166);
          pdf.rect(LEFT, y, total, h);
          let x = LEFT;
          wrapped.forEach((v, i) => {
            if (i) pdf.line(x, y, x, y + h);
            pdf.text(v, x + 1.5, y + 5);
            x += widths[i];
          });
          y += h;
        };
      row(heads, true);
      rows.forEach(r => row(r, false));
      y += 6;
    },
    num = v => Number.isFinite(+v) && v !== null && v !== '' ? (+v).toFixed(5) : '',
    none = w('none');
  pdf.setProperties({
    title: safe(txt(v.title) || txt(v.id) || 'Mission'),
    subject: 'Mission'
  });
  // le titre
  y = 22;
  pdf.setFont('helvetica', 'bold');
  pdf.setFontSize(20);
  const title = pdf.splitTextToSize(safe([txt(v.id), txt(v.title)].filter(Boolean).join(' - ') || 'Mission'), WIDTH);
  pdf.text(title, 105, y, {
    align: 'center'
  });
  y += title.length * 8 + 6;
  // les faits, l'aéronef
  head(w('facts'));
  table([w('info'), w('value')], [
    [w('lType'), txt(v.type) || none],
    [w('lSub'), txt(v.subtype) || none],
    [w('lFrom'), place(v.origin) || none],
    [w('lTo'), place(v.destination) || none],
    [w('teamsN'), String(arr(v.teams).filter(t => t && typeof t === 'object').length)],
    [w('acN'), String(ac.length)],
    [w('lAircraft'), ac.map(a => [txt(a.type) || none, txt(a.callsign)].filter(Boolean).join(' - ')).join(', ') || none]
  ], [60, 110]);
  // le résumé, la description
  if (txt(v.summary)) {
    head(w('secSummary'));
    para(v.summary);
  }
  const details = arr(v.details).map(txt).filter(Boolean);
  if (details.length) {
    head(w('secDetail'));
    details.forEach(p => para(p));
  }
  // les risques
  const risks = arr(v.risks).map(r => r && typeof r === 'object' ? [txt(r.hazard), r.consequence && `: ${txt(r.consequence)}`, r.mitigation &&
    `- ${txt(r.mitigation)}`
  ].filter(Boolean).join(' ') : '').filter(Boolean);
  if (risks.length) {
    head(w('secRisks'));
    risks.forEach(r => para('• ' + r));
  }
  // les équipes, les rendez-vous
  const teams = arr(v.teams).filter(t => t && typeof t === 'object');
  if (teams.length) {
    head(w('secTeams'));
    table([w('colName'), w('colService'), w('colRole')], teams.map(t => [txt(t.name), txt(t.service), txt(t.role)]), [60, 55, 55]);
  }
  const rdv = arr(v.rendezvous).filter(r => r && typeof r === 'object');
  if (rdv.length) {
    head(w('secRdv'));
    table(['ID', w('colName'), w('colPos'), w('colDetails')], rdv.map(r => [txt(r.id), txt(r.name), Number.isFinite(+r.lat) && Number
      .isFinite(+r.lon) ?
      `${num(r.lat)}, ${num(r.lon)}` : '', txt(r.role || arr(r.participants).map(txt).join(', '))
    ]), [18, 50, 44, 58]);
  }
  // les points tournants que la vue garde (ceux d'un tiroir fermé n'y sont pas, pilotView)
  const turns = arr(v.turns).filter(t => t && typeof t === 'object');
  if (turns.length) {
    head(w('secPoints'));
    table(['ID', w('colName'), w('colPos')], turns.map(t => [txt(t.id), txt(t.name), Number.isFinite(+t.lat) && Number.isFinite(+t.lon) ?
      `${num(t.lat)}, ${num(t.lon)}` : ''
    ]), [30, 80, 60]);
  }
  // les tiroirs OUVERTS que la fiche montre (Sécurisation, 23/12 : le PDF montre ce que la fiche montre) ; un fermé n'est pas dans la vue
  const open = arr(v.drawers).filter(d => d && typeof d === 'object');
  if (open.length) {
    head(w('suite'));
    for (const d of open) {
      if (txt(d.title)) para(d.title, 11.5);
      if (txt(d.message)) para(d.message);
      if (txt(d.brief)) para(d.brief);
    }
  }
  // le pied de chaque page : l'identifiant, la date, « n / N »
  const n = pdf.getNumberOfPages();
  for (let p = 1; p <= n; p++) {
    pdf.setPage(p);
    const pw = pdf.internal.pageSize.getWidth(),
      ph = pdf.internal.pageSize.getHeight();
    pdf.setDrawColor(190, 198, 203);
    pdf.line(12, ph - 11, pw - 12, ph - 11);
    pdf.setFont('helvetica', 'normal');
    pdf.setFontSize(7.5);
    pdf.setTextColor(70, 79, 84);
    pdf.text(safe([txt(v.id), date].filter(Boolean).join(' - ')), 12, ph - 6);
    pdf.text(`${p} / ${n}`, pw - 12, ph - 6, {
      align: 'right'
    });
    pdf.setTextColor(0, 0, 0);
  }
  return pdf;
}
