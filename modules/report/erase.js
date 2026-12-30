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
  sent: L('Il a déjà été envoyé : sa suppression partira à la prochaine synchronisation, pour tous.',
    'It has already been sent: its deletion will leave at the next synchronisation, for everyone.',
    'Er wurde bereits gesendet: seine Löschung geht bei der nächsten Synchronisation hinaus, für alle.',
    'Ya se ha enviado: su eliminación saldrá en la próxima sincronización, para todos.'),
  site: L('S’il a été inscrit sur le site de la compagnie, cette inscription n’est pas retirée.',
    'If it was entered on the company website, that entry is not removed.',
    'Wurde er auf der Website der Gesellschaft eingetragen, bleibt dieser Eintrag bestehen.',
    'Si se registró en el sitio web de la compañía, ese registro no se retira.'),
  launcher: L('Ce CR se supprime depuis le poste où tourne le lanceur.',
    'This report is deleted from the workstation where the launcher runs.',
    'Dieser Bericht wird an dem Arbeitsplatz gelöscht, auf dem der Starter läuft.',
    'Este informe se elimina desde el puesto donde funciona el lanzador.'),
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

/** Le chemin d'un compte rendu, ou '' : cr/reports/, des segments ASCII, un nom .json, sans « .. », 200 signes au plus — la MÊME expression que
 *  missions (follow.js crPath) ; le module rouvre et supprime par elle seule (un passage d'un autre module, un brouillon venu d'une sauvegarde :
 *  des entrées non fiables, Sécurisation, 11 et 30 déc.). */
export const crPath = p => typeof p === 'string' && p.length <= 200 && /^cr\/reports\/(?:[\w-]+\/)*[\w.-]+\.json$/.test(p) && !p.includes(
  '..') ? p : '';

const NOTE = 'report-erase'; // une seule note de suppression à la fois : la suivante remplace la précédente
const up = v => String(v || '').trim().toUpperCase();

/** Le CR ouvert est-il d'un autre pilote ? Son auteur noté (`by`) n'est pas mon trigramme ; sans trigramme ou sans auteur : non. */
export const otherAuthor = (by, tri) => !!up(by) && !!up(tri) && up(by) !== up(tri);

/** La carte « Ce compte rendu » d'un CR enregistré (chemin `path`), '' pour un formulaire neuf ; `by` : l'auteur du CR ouvert ;
 *  `atLauncher` : ce CR se supprime depuis le poste du lanceur (gate() l'a dit). */
export function cardHtml({
  path,
  by,
  tri,
  atLauncher,
  tt,
  esc
}) {
  if (!path) return '';
  const other = otherAuthor(by, tri),
    off = other || atLauncher,
    why = other ? tt(TX.other, {
      t: up(by)
    }) : atLauncher ? tt(TX.launcher) : tt(TX.keeps);
  return `<div class="f-card" data-erasecard><h2>${esc(tt(TX.card))}</h2>
    <div class="f-row"><button type="button" class="f-danger" data-do="erase" data-erase${off ? ' disabled aria-describedby="rpEraseWhy"' : ''}>${esc(tt(TX.button))}</button></div>
    <p class="f-muted"${off ? ' id="rpEraseWhy"' : ''}>${esc(why)}</p></div>`;
}

const escRe = v => String(v).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
/** Ce CR se supprime-t-il depuis le poste du lanceur ? Oui sur un appareil qui joint le dépôt sans lanceur (GitHub, GitLab) quand le
 *  registre V2 cr/missions.yaml CONTIENT déjà son numéro : un lanceur en a fait la copie, et lui seul retire cette copie avec le fichier
 *  (tools/report_bridge.py). Sinon (lanceur, appareil sans dépôt, registre sans ce numéro) : non, la suppression est offerte. Limite
 *  (SPEC § 3 ter) : un registre que l'appareil n'a pas encore relu laisse une entrée orpheline. */
export async function gate(ctx, id) {
  const st = await Promise.resolve(ctx.data.status?.()).catch(() => null);
  if (!st || !['github', 'gitlab'].includes(st.transport) || !id) return false;
  const yaml = await Promise.resolve(ctx.data.get('cr/missions.yaml')).catch(() => null);
  return typeof yaml === 'string' && new RegExp(`^\\s*missionId:\\s*['"]?${escRe(id)}['"]?\\s*$`, 'm').test(yaml);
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
 *  « Annuler », qui réécrit le texte gardé. `alive()` : le module est toujours monté ; `dateOf(aaaa-mm-jj)` : la date dite à l'écran.
 *  Le chemin passe par crPath quel que soit l'appelant ; la question nomme le CR d'après le FICHIER qui sera supprimé (son numéro, sa date,
 *  son trajet, son auteur), jamais d'après le formulaire (Sécurisation, 30 déc.). */
export async function erase({
  ctx,
  tt,
  path,
  dateOf,
  site,
  reset,
  alive
}) {
  if (!crPath(path)) return;
  const kept = await ctx.data.get(path);
  if (!kept || typeof kept !== 'object' || !alive()) return;
  const md = kept.metadata && typeof kept.metadata === 'object' ? kept.metadata : {},
    author = (typeof kept.by === 'string' && kept.by) || (typeof md.reportedBy === 'string' && md.reportedBy) || '',
    n = String(md.missionId || path.split('/').pop().replace(/\.json$/, ''));
  if (otherAuthor(author, ctx.identity?.trigram) || await gate(ctx, n) || !alive()) return; // bouton éteint : un clic forcé ne fait rien
  const dep = up(kept.navigation?.dep),
    arr = up(kept.navigation?.arr),
    dateText = typeof md.date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(md.date) ? dateOf(md.date) : '',
    sent = await sentOf(ctx, path);
  if (!alive()) return;
  const yes = await ctx.ask([dateText ? tt(TX.ask, {
    n,
    d: dateText
  }) : tt(TX.askNoDate, {
    n
  }), tt(sent ? TX.sent : TX.local), dep && arr ? tt(TX.flight, {
    r: `${dep} → ${arr}`
  }) : tt(TX.flightNoRoute), ...(site ? [tt(TX.site)] : [])], {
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
