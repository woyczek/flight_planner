// La boîte d'une ligne de la table régime / débit au téléphone (l'ergonome, 23 déc. 2026 ; le bloc désigné par Frame) : la boîte du
// cadre (.f-modal, frame/frame.css), posée dans document.body comme celle des briques de Missions (modules/missions/editor_view.js),
// un voile puis un dialogue `role="dialog" aria-modal="true"` à la hauteur de son contenu, qui défile en lui-même. Elle ne sait rien de
// la fiche : les champs (des <input data-rpm data-rk>, ceux du lecteur de l'éditeur) et les mots viennent de l'appelant ; « Fermer »,
// Échap, le voile et « Supprimer cette ligne » rendent la boîte à l'appelant (onClose, onRemove) AVANT de la retirer, pour qu'il lise ses champs.
// Le focus va au premier champ à l'ouverture ; à la fermeture, l'appelant le rend au geste qui l'a ouverte (il redessine l'éditeur).
import '../../frame/lib/esc.js'; // FrameEsc, l'échappement HTML du cadre

const esc = globalThis.FrameEsc;

/**
 * La règle d'une plage de débit (l'ergonome, 23 déc. 2026 : les bornes font la fourchette du devis de Fuel, une plage incohérente le
 * fausse) : min ≤ nominal ≤ max, chaque borne comparée au nominal quand les deux sont données (null : non donnée) ; et au moins un des
 * trois débits (l'ergonome, 23 déc. 2026, K2856 : une borne seule, « min » seul comme dans la fiche S210, est un débit ; le nominal
 * n'est pas exigé). flowFaults({ min, nom, max }) → [{ k, why }] : le champ en faute (fuelFlowMin, fuelFlowMax, fuelFlowPerHour) et
 * 'above' (un min au-dessus du nominal), 'below' (un max au-dessous) ou 'empty' (aucun débit : les trois champs, K2856) ; [] : la ligne tient.
 */
export function flowFaults({
  min,
  nom,
  max
}) {
  const out = [];
  if (nom === null && min === null && max === null) out.push(...['fuelFlowMin', 'fuelFlowPerHour', 'fuelFlowMax'].map(k => ({
    k,
    why: 'empty'
  })));
  if (nom !== null && min !== null && min > nom) out.push({
    k: 'fuelFlowMin',
    why: 'above'
  });
  if (nom !== null && max !== null && max < nom) out.push({
    k: 'fuelFlowMax',
    why: 'below'
  });
  return out;
}

/**
 * markFaults(inputs, faults, idOf) : les champs en faute (faults : [{ k, text, ref }], k le data-rk du champ) marqués aria-invalid, leur
 * phrase posée juste sous eux (<small data-rpmfault>, d'identifiant idOf(k), reliée par aria-describedby) ; les autres rendus nets.
 * ref : l'identifiant d'une phrase déjà dans la page (la ligne d'aide « Au moins une des trois valeurs. », K2856), reliée sans rien poser.
 * La phrase est en encre ordinaire : seul le champ porte la marque, son contour (l'ergonome, 23 déc. 2026 : pas de texte rouge dans la page).
 * Le même marquage pour la boîte du téléphone et pour la table en champs de l'ordinateur (K2795, K2819).
 */
export function markFaults(inputs, faults, idOf) {
  const bad = new Map(faults.map(f => [f.k, f.text]));
  for (const i of inputs) {
    const k = i.dataset.rk,
      id = idOf(k),
      next = i.nextElementSibling;
    if (next?.hasAttribute('data-rpmfault')) next.remove();
    if (!bad.has(k)) {
      i.removeAttribute('aria-invalid');
      i.removeAttribute('aria-describedby');
      continue;
    }
    i.setAttribute('aria-invalid', 'true');
    const ref = faults.find(f => f.k === k).ref;
    i.setAttribute('aria-describedby', ref || id);
    if (!ref) i.insertAdjacentHTML('afterend', `<small id="${id}" data-rpmfault="${esc(k)}">${esc(bad.get(k))}</small>`);
  }
}

/**
 * openRpmDialog({ title, fields, close, remove, faults, onClose, onRemove }) → { drop }
 * - title : la ligne de tête (« 4000 ft · 2400 RPM ») ; fields : le HTML des champs (des label.f-field) ;
 * - help : la ligne d'aide permanente sous les champs (<small id="ac-rpmdlg-help" data-rpmhelp>, l'encre ordinaire), absente sans elle ;
 * - close, remove : les mots de « Fermer » et de « Supprimer cette ligne » ;
 * - faults(el) → [{ k, text }] : les champs en faute (data-rk) et la phrase dite sous chacun ; relu à l'ouverture et à chaque frappe,
 *   le champ marqué aria-invalid ; la boîte garde ce qui est tapé ;
 * - onClose(el), onRemove(el) : appelés une fois, la boîte encore dans la page (ses champs lisibles) ;
 * drop() la retire sans rien rendre (le module démonté).
 */
export function openRpmDialog({
  title,
  fields,
  help,
  close,
  remove,
  faults,
  onClose,
  onRemove
}) {
  const el = document.createElement('div');
  el.className = 'f-modal ac-rpmdlg';
  el.innerHTML = `<div role="dialog" aria-modal="true" aria-labelledby="ac-rpmdlg-t"><b id="ac-rpmdlg-t">${esc(title)}</b><div class="f-grid ac-g3">${fields}</div>${help ? `<small id="ac-rpmdlg-help" data-rpmhelp>${esc(help)}</small>` : ''}<div class="f-row"><button type="button" data-rpmdlg="close">${esc(close)}</button><button type="button" data-rpmdlg="remove">${esc(remove)}</button></div></div>`;
  let done = false;
  const off = () => {
      done = true;
      el.removeEventListener('click', click);
      el.removeEventListener('input', mark);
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
    },
    // les champs en faute : marqués (aria-invalid), leur phrase sous eux (aria-describedby) ; les autres rendus nets
    mark = () => markFaults(el.querySelectorAll('input[data-rk]'), faults?.(el) || [], k => `ac-rpmdlg-e-${k}`);
  el.addEventListener('click', click);
  el.addEventListener('input', mark);
  document.addEventListener('keydown', key);
  document.body.append(el);
  mark();
  el.querySelector('input')?.focus();
  return {
    drop: () => done || off()
  };
}
