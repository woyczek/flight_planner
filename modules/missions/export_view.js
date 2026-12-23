// V3 missions — « Exporter » de la fiche (couloir C du 23/12) : l'écran. Trois boutons courts, « ↓ YAML », « ↓ Markdown » et « ↓ PDF », dans la place
// [data-actslot] de la rangée des actions de la fiche (comme « Affecter… »), au niveau Courant et au-delà, pour une mission SANS tiroir
// seulement (le fichier est la mission entière : une mission à tiroirs ne s'exporte pas depuis la fiche du pilote). Les fichiers sont
// bâtis par export.js (pur) ; le téléchargement est un Blob et une adresse blob: révoquée aussitôt — aucun réseau.
//
// Le PDF (export_pdf.js) charge jsPDF à la demande, depuis le dépôt (apps/cpco/jspdf.umd.min.js, 4.2.1 : la CSP du cadre n'autorise que 'self').
//
// API : show(host, { ctx, id, doc }) — à chaque dessin de la fiche (doc : le document de la mission tel que lu) ; stop() — la fiche se ferme.

import * as X from './export.js';
import * as PDF from './export_pdf.js';
import {
  drawerSlots
} from '../../frame/lib/mission.js'; // les tiroirs d'une mission (SOG-0440) : leur existence même est cachée au pilote

let B = null; // { yaml, md, slot, ctx, doc } : les deux boutons posés

/** Retire les boutons. */
export function stop() {
  B?.group.remove();
  B = null;
}

/** Télécharge un texte (un Blob, une adresse blob: de courte vie). */
function save(file) {
  const a = document.createElement('a'),
    url = URL.createObjectURL(file.text instanceof Blob ? file.text : new Blob([file.text], {
      type: file.type
    }));
  a.href = url;
  a.download = file.name;
  a.style.display = 'none';
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

/** Un bouton pressé : le fichier est bâti à CE moment (la mission lue à jour), puis téléchargé. */
async function onClick(kind) {
  const w = B;
  if (!w) return;
  try {
    if (!globalThis.jsyaml) await import(new URL('../../frame/lib/js-yaml.min.js', import.meta.url).href);
    const tt = row => w.ctx.t(row);
    if (kind === 'pdf') {
      if (!globalThis.jspdf) await import(new URL('../../apps/cpco/jspdf.umd.min.js', import.meta.url).href);
      const pdf = PDF.pdfOf(globalThis.jspdf.jsPDF, w.doc, tt, {
        date: new Date().toISOString().slice(0, 10)
      });
      save({
        name: `${X.stemOf(w.doc)}_dossier_mission.pdf`,
        text: pdf.output('blob'),
        type: 'application/pdf'
      });
    } else save(X.filesOf(w.doc, globalThis.jsyaml, tt)[kind]);
    w.ctx.notify?.(tt(kind === 'yaml' ? X.TX.yamlDone : kind === 'pdf' ? PDF.TX.pdfDone : X.TX.mdDone), 'ok');
  } catch (e) {
    // le texte de l'exception ne va jamais à l'écran (l'audit de Sécurisation, 23/12) : à la console seulement
    console.warn('[missions] export :', kind, e);
    w.ctx.notify?.(w.ctx.t(X.TX.fail), 'err');
  }
}

/** Vrai si la mission a des tiroirs (ou ne se lit pas) : rien n'est offert à l'export. */
function hasDrawers(doc) {
  try {
    return drawerSlots(doc).length > 0;
  } catch {
    return true;
  }
}

/** Pose les boutons dans la rangée de la fiche (voir l'en-tête). */
export function show(host, {
  ctx,
  id,
  doc
} = {}) {
  const slot = host?.closest?.('.ms-sheet')?.querySelector('.ms-actions [data-actslot]') || null;
  if (!ctx || !slot || !id || !doc || typeof doc !== 'object' || Number(ctx.level) < 2) return stop();
  // une mission à tiroirs n'est jamais exportée depuis la fiche : le fichier entier dirait les tiroirs fermés (leurs messages, leurs lieux)
  // au pilote qui la vole ; l'export de l'auteur reste à l'atelier (à cadrer). Échec fermé : une lecture qui lève vaut « à tiroirs »
  if (hasDrawers(doc)) return stop();
  if (B && B.group.parentNode !== slot) stop();
  if (!B) {
    const group = document.createElement('span');
    group.setAttribute('data-ex', '');
    group.setAttribute('role', 'group');
    group.style.display = 'inline-flex';
    group.style.gap = '4px';
    for (const kind of ['yaml', 'md', 'pdf']) {
      const b = document.createElement('button');
      b.type = 'button';
      b.setAttribute('data-ex-' + kind, '');
      b.style.minHeight = 'var(--sog-touch,44px)';
      b.style.whiteSpace = 'nowrap';
      b.onclick = () => onClick(kind);
      group.append(b);
    }
    B = {
      group,
      ctx,
      doc
    };
  }
  Object.assign(B, {
    ctx,
    doc
  });
  slot.append(B.group); // en queue de la place, après « Affecter… »
  B.group.setAttribute('aria-label', ctx.t(X.TX.head));
  for (const kind of ['yaml', 'md', 'pdf']) {
    const b = B.group.querySelector(`[data-ex-${kind}]`),
      name = kind === 'pdf' ? 'PDF' : ctx.t(X.TX[kind]);
    b.textContent = `↓ ${name}`;
    b.title = `${ctx.t(X.TX.head)} — ${name}`;
  }
}
