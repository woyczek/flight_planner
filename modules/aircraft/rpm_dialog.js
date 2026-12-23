// La boîte d'une ligne de la table régime / débit au téléphone (l'ergonome, 23 déc. 2026 ; le bloc désigné par Frame) : la boîte du
// cadre (.f-modal, frame/frame.css), posée dans document.body comme celle des briques de Missions (modules/missions/editor_view.js),
// un voile puis un dialogue `role="dialog" aria-modal="true"` à la hauteur de son contenu, qui défile en lui-même. Elle ne sait rien de
// la fiche : les champs (des <input data-rpm data-rk>, ceux du lecteur de l'éditeur) et les mots viennent de l'appelant ; « Fermer »,
// Échap, le voile et « Supprimer cette ligne » rendent la boîte à l'appelant (onClose, onRemove) AVANT de la retirer, pour qu'il lise ses champs.
// Le focus va au premier champ à l'ouverture ; à la fermeture, l'appelant le rend au geste qui l'a ouverte (il redessine l'éditeur).
import '../../frame/lib/esc.js'; // FrameEsc, l'échappement HTML du cadre

const esc = globalThis.FrameEsc;

/**
 * openRpmDialog({ title, fields, close, remove, onClose, onRemove }) → { drop }
 * - title : la ligne de tête (« 4000 ft · 2400 RPM ») ; fields : le HTML des champs (des label.f-field) ;
 * - close, remove : les mots de « Fermer » et de « Supprimer cette ligne » ;
 * - onClose(el), onRemove(el) : appelés une fois, la boîte encore dans la page (ses champs lisibles) ;
 * drop() la retire sans rien rendre (le module démonté).
 */
export function openRpmDialog({
  title,
  fields,
  close,
  remove,
  onClose,
  onRemove
}) {
  const el = document.createElement('div');
  el.className = 'f-modal ac-rpmdlg';
  el.innerHTML = `<div role="dialog" aria-modal="true" aria-labelledby="ac-rpmdlg-t"><b id="ac-rpmdlg-t">${esc(title)}</b><div class="f-grid ac-g3">${fields}</div><div class="f-row"><button type="button" data-rpmdlg="close">${esc(close)}</button><button type="button" data-rpmdlg="remove">${esc(remove)}</button></div></div>`;
  let done = false;
  const off = () => {
      done = true;
      el.removeEventListener('click', click);
      document.removeEventListener('keydown', key);
      el.remove();
    },
    end = how => {
      if (done) return;
      done = true;
      try {
        (how === 'remove' ? onRemove : onClose)?.(el);
      } finally {
        off();
      }
    },
    // un toucher sur le voile (hors du dialogue) ferme comme « Fermer », sans perte : la ligne est écrite dans le brouillon, rien n'est
    // enregistré (l'ergonome, 23 déc. 2026 : la condition de la boîte avant f-form, avec Échap et le défilement dans la boîte)
    click = e => {
      if (e.target === el) return end('close');
      const b = e.target.closest?.('[data-rpmdlg]');
      if (b && el.contains(b)) end(b.dataset.rpmdlg);
    },
    // Échap ferme la boîte, comme « Fermer » (avant l'Échap du cadre et des modules : la touche est prise)
    key = e => {
      if (e.defaultPrevented || e.key !== 'Escape') return;
      e.preventDefault();
      end('close');
    };
  el.addEventListener('click', click);
  document.addEventListener('keydown', key);
  document.body.append(el);
  el.querySelector('input')?.focus();
  return {
    drop: () => done || off()
  };
}
