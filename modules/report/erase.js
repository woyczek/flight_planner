// V3 report — « Supprimer ce CR » (report.8, l'ergonome, 30 déc. 2026) : la carte « Ce compte rendu » au pied d'un CR enregistré, la
// question du cadre avant la suppression, la note « Annuler » après. Décisions (modules/report/DECISIONS.md, 30 Dec 2026) :
//   · le vol reste dans Mes vols et redevient « sans compte rendu » (Mes vols lit cr/reports/ : le fichier parti, la ligne du CR part) ;
//   · un CR déjà envoyé : sa suppression part au dépôt à la synchronisation suivante, pour tous — la question le dit ;
//   · le CR d'un autre pilote (champ `by`) : le bouton éteint, sa raison dessous — le trigramme est un garde-fou contre l'erreur, pas une
//     protection (chacun règle le sien) ;
//   · « Annuler » dans la note réécrit le même fichier, au même chemin, avec le même contenu ; pas de corbeille.
// Module pur de son état : le module lui passe ses outils (ctx, tt, esc) et ses gestes (reset : le formulaire neuf de « Nouveau CR »).
import * as V from './vocab.js';

const L = V.L;
export const TX = {
  card: L('Ce compte rendu', 'This report', 'Dieser Bericht', 'Este informe'),
  button: L('Supprimer ce CR', 'Delete this report', 'Diesen Bericht löschen', 'Eliminar este informe'),
  keeps: L('Le vol reste dans Mes vols.', 'The flight stays in My flights.', 'Der Flug bleibt in Meine Flüge.',
    'El vuelo sigue en Mis vuelos.'),
  other: L('CR de {t} : seul son auteur le supprime.', 'Report by {t}: only its author deletes it.',
    'Bericht von {t}: nur sein Verfasser löscht ihn.',
    'Informe de {t}: solo su autor lo elimina.'),
  ask: L('Supprimer le CR {n} du {d} ?', 'Delete report {n} of {d}?', 'Bericht {n} vom {d} löschen?',
    '¿Eliminar el informe {n} del {d}?'),
  askNoDate: L('Supprimer le CR {n} ?', 'Delete report {n}?', 'Bericht {n} löschen?', '¿Eliminar el informe {n}?'),
  local: L('Il n’a pas encore quitté cet appareil.', 'It has not left this device yet.', 'Er hat dieses Gerät noch nicht verlassen.',
    'Aún no ha salido de este dispositivo.'),
  sent: L('Il a déjà été envoyé : sa suppression partira à la prochaine synchronisation et le retirera du dépôt, pour tous.',
    'It has already been sent: its deletion will leave at the next synchronisation and remove it from the repository, for everyone.',
    'Er wurde bereits gesendet: seine Löschung geht bei der nächsten Synchronisation hinaus und entfernt ihn aus dem Repository, für alle.',
    'Ya se ha enviado: su eliminación saldrá en la próxima sincronización y lo retirará del repositorio, para todos.'),
  flight: L('Le vol {r} reste dans Mes vols, de nouveau « sans compte rendu ».',
    'The flight {r} stays in My flights, “without report” again.',
    'Der Flug {r} bleibt in Meine Flüge, wieder „ohne Bericht“.', 'El vuelo {r} sigue en Mis vuelos, de nuevo «sin informe».'),
  flightNoRoute: L('Le vol reste dans Mes vols, de nouveau « sans compte rendu ».',
    'The flight stays in My flights, “without report” again.',
    'Der Flug bleibt in Meine Flüge, wieder „ohne Bericht“.', 'El vuelo sigue en Mis vuelos, de nuevo «sin informe».'),
  ok: L('Supprimer', 'Delete', 'Löschen', 'Eliminar'),
  cancel: L('Annuler', 'Cancel', 'Abbrechen', 'Cancelar'),
  done: L('CR {n} supprimé.', 'Report {n} deleted.', 'Bericht {n} gelöscht.', 'Informe {n} eliminado.'),
  undo: L('Annuler', 'Undo', 'Rückgängig', 'Deshacer'),
  restored: L('CR {n} rétabli.', 'Report {n} restored.', 'Bericht {n} wiederhergestellt.', 'Informe {n} restablecido.'),
  failed: L('CR non supprimé', 'Report not deleted', 'Bericht nicht gelöscht', 'Informe no eliminado')
};

const NOTE = 'report-erase'; // une seule note de suppression à la fois : la suivante remplace la précédente
const up = v => String(v || '').trim().toUpperCase();

/** Le CR ouvert est-il d'un autre pilote ? Son auteur noté (`by`) n'est pas mon trigramme ; sans trigramme ou sans auteur : non. */
export const otherAuthor = (by, tri) => !!up(by) && !!up(tri) && up(by) !== up(tri);

/** La carte « Ce compte rendu » d'un CR enregistré (chemin `path`), '' pour un formulaire neuf ; `by` : l'auteur du CR ouvert. */
export function cardHtml({
  path,
  by,
  tri,
  tt,
  esc
}) {
  if (!path) return '';
  const other = otherAuthor(by, tri);
  return `<div class="f-card" data-erasecard><h2>${esc(tt(TX.card))}</h2>
    <div class="f-row"><button type="button" class="f-danger" data-do="erase" data-erase${other ? ' disabled aria-describedby="rpEraseWhy"' : ''}>${esc(tt(TX.button))}</button></div>
    <p class="f-muted"${other ? ' id="rpEraseWhy"' : ''}>${esc(other ? tt(TX.other, { t: up(by) }) : tt(TX.keeps))}</p></div>`;
}

/** Le CR a-t-il quitté l'appareil ? Sans dépôt (cet appareil seul, ou l'accès non réglé) : jamais. Avec un dépôt : une copie reçue ou
 *  envoyée (pas d'écriture en attente, ou la révision d'une version déjà partie) ; l'état illisible se dit comme envoyé (la phrase la
 *  plus prudente). */
async function sentOf(ctx, path) {
  const [st, s] = await Promise.all([Promise.resolve(ctx.data.read?.(path)).catch(() => null), Promise.resolve(ctx.data.status?.()).catch(
    () => null)]);
  if (s && ['local', 'none'].includes(s.transport)) return false;
  return !st || !st.pending || !!st.rev;
}

/** « Supprimer ce CR » : la question, puis le fichier retiré par la couche de données, le formulaire neuf (`reset`) et la note
 *  « Annuler », qui réécrit le texte gardé. `alive()` : le module est toujours monté. */
export async function erase({
  ctx,
  tt,
  path,
  by,
  m,
  dateText,
  reset,
  alive
}) {
  if (!path || otherAuthor(by, ctx.identity?.trigram)) return;
  const kept = await ctx.data.get(path);
  if (!kept || !alive()) return;
  const n = String(m?.metadata?.missionId || path.split('/').pop().replace(/\.json$/, '')),
    dep = up(m?.navigation?.dep),
    arr = up(m?.navigation?.arr),
    sent = await sentOf(ctx, path);
  if (!alive()) return;
  const yes = await ctx.ask([dateText ? tt(TX.ask, {
    n,
    d: dateText
  }) : tt(TX.askNoDate, {
    n
  }), tt(sent ? TX.sent : TX.local), dep && arr ? tt(TX.flight, {
    r: `${dep} → ${arr}`
  }) : tt(TX.flightNoRoute)], {
    ok: tt(TX.ok),
    cancel: tt(TX.cancel),
    danger: true
  });
  if (!yes || !alive()) return;
  try {
    await ctx.data.remove(path);
  } catch (e) {
    return ctx.notify(ctx.writeFailText?.(e, tt(TX.failed), path) || tt(TX.failed), 'err');
  }
  await reset();
  ctx.notify(tt(TX.done, {
    n
  }), 'ok', {
    key: NOTE,
    at: 'gesture',
    action: {
      label: tt(TX.undo),
      // le même fichier, le même contenu (son updated_at compris) : rien de neuf n'est inventé
      run: () => Promise.resolve(ctx.data.put(path, kept)).then(() => ctx.notify(tt(TX.restored, {
        n
      }), 'ok', {
        key: NOTE
      }), e => ctx.notify(ctx.writeFailText?.(e, tt(TX.failed), path) || tt(TX.failed), 'err'))
    }
  });
}
