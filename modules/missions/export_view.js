// V3 missions — « Exporter » de la fiche : l'écran (couloir C du 23/12, puis les décisions de l'ergonome du 23/12 au soir). Dans la place
// [data-actslot] de la rangée des actions (comme « Affecter… ») :
//   · « Télécharger la fiche » (le PDF), au niveau Courant et au-delà : un fichier que personne ne relit, son contenu est EXACTEMENT ce
//     que la fiche montre à cet instant — la vue de la fiche (drawers_run.js sees : pilotView du lecteur), jamais le document lu ;
//   · « Exporter le fichier de mission (YAML) », « Exporter le texte de la mission (Markdown) », au niveau 3 seulement : des fichiers
//     que l'atelier RELIT ; ils donnent le fichier COMPLET (un fichier amputé qui a l'air d'une mission est un piège).
// Une mission qui porte un champ découvert en vol (export.js IN_FLIGHT : les tiroirs) n'offre aucun fichier ; au niveau 3 c'est DIT
// (« Cette mission à tiroirs n'est pas exportée : son contenu se découvre en vol. ») ; au niveau Courant rien n'est dit, la phrase
// nommerait les tiroirs (SOG-0440). Échec fermé : une mission qui ne se lit pas compte « à tiroirs ». Les fichiers sont bâtis par
// export.js et export_pdf.js (purs) ; le téléchargement est un Blob, son adresse blob: révoquée deux secondes après le clic — aucun réseau.
//
// Le PDF charge jsPDF à la demande, depuis le dépôt (apps/cpco/jspdf.umd.min.js, 4.2.1 : la CSP du cadre n'autorise que 'self').
//
// API : show(host, { ctx, id, mission, doc }) — à chaque dessin de la fiche (mission : la mission lue, doc : son document) ; stop().

import * as X from './export.js';
import * as PDF from './export_pdf.js';
import {
  drawerSlots
} from '../../frame/lib/mission.js'; // les tiroirs d'une mission (SOG-0440) : leur existence même est cachée au pilote
import {
  sees
} from './drawers_run.js'; // LA vue de la fiche (SOG-0448) : ce que le pilote a le droit de voir, à cet instant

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
      // la vue de la fiche, relue au clic (un tiroir ouvert depuis le dessin y est) : jamais w.doc
      const v = sees(w.id, w.mission);
      if (!v) throw new Error('no view');
      const pdf = PDF.pdfOf(globalThis.jspdf.jsPDF, v, tt, {
        date: new Date().toISOString().slice(0, 10)
      });
      save({
        name: `${X.stemOf(PDF.stemDocOf(v))}_fiche.pdf`,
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

/** Vrai si la mission porte un champ découvert en vol (export.js IN_FLIGHT), ou des tiroirs, ou ne se lit pas : aucun fichier. */
function inFlight(doc) {
  try {
    return X.inFlightOf(doc).length > 0 || drawerSlots(doc).length > 0;
  } catch {
    return true;
  }
}

/** Pose les actions dans la rangée de la fiche (voir l'en-tête). */
export function show(host, {
  ctx,
  id,
  mission,
  doc
} = {}) {
  const slot = host?.closest?.('.ms-sheet')?.querySelector('.ms-actions [data-actslot]') || null,
    level = Number(ctx?.level);
  if (!ctx || !slot || !id || !mission || !doc || typeof doc !== 'object' || !(level >= 2)) return stop();
  const refused = inFlight(doc);
  // au niveau Courant, le refus n'est pas dit : la phrase nommerait les tiroirs, dont l'existence même est cachée au pilote (SOG-0440)
  if (refused && level < 3) return stop();
  const kinds = refused ? [] : level >= 3 ? ['pdf', 'yaml', 'md'] : ['pdf'],
    sig = `${id}|${kinds.join(',')}|${ctx.lang?.() || ''}`;
  if (B && (B.group.parentNode !== slot || B.sig !== sig)) stop();
  if (!B) {
    const group = document.createElement('span');
    group.setAttribute('data-ex', '');
    group.setAttribute('role', 'group');
    group.style.display = 'inline-flex';
    group.style.flexWrap = 'wrap';
    group.style.gap = '4px';
    if (!kinds.length) {
      // une mission à tiroirs : le refus est DIT (l'ergonome, 23/12), jamais un bouton qui manque en silence
      const p = document.createElement('span');
      p.className = 'f-muted';
      p.setAttribute('data-ex-refused', '');
      p.textContent = ctx.t(X.TX.drawersRefused);
      group.append(p);
    }
    for (const kind of kinds) {
      const b = document.createElement('button');
      b.type = 'button';
      b.setAttribute('data-ex-' + kind, '');
      b.style.minHeight = 'var(--sog-touch,44px)';
      b.textContent = ctx.t(kind === 'pdf' ? PDF.TX.pdf : X.TX[kind]);
      b.onclick = () => onClick(kind);
      group.append(b);
    }
    B = {
      group,
      sig
    };
  }
  Object.assign(B, {
    ctx,
    id,
    mission,
    doc
  });
  slot.append(B.group); // en queue de la place, après « Affecter… »
  B.group.setAttribute('aria-label', ctx.t(X.TX.head));
}
