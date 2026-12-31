// V3 fuel — extrait de module.js (I65) : les flottes et le registre du champ d'aéronef de Carburant (frame/lib/aircraft_field.js,
// crochets host.fleet, host.personal, host.registry). La question au registre, ses mots et l'écriture de la flotte « Personnel » sont
// ceux de la Flotte (modules/aircraft/registry_ask.js) : rien n'est copié ici.
//
// API :
//   readCoFleet(ctx) → { code, name, aircraft, personal } : la flotte de la compagnie courante, et la flotte « Personnel » du pilote
//   registryHooks(ctx, tt) → { registry, registryRows } : le registre à la sortie du champ et en complétion, UNE mémoire des réponses
//   keepPicked(ctx, hit, tt) → Promise<bool> : une proposition du registre TOUCHÉE est gardée dans la flotte « Personnel » (jamais dans
//     celle d'une compagnie) ; sa flotte pas lue sur l'appareil : rien n'est écrit et le geste le dit (ctx.notify) ; toute autre ligne : rien
import * as REGA from '../aircraft/registry_ask.js';
import {
  KIND_NAMES
} from '../../frame/lib/airline.js';

/** La flotte de la compagnie courante (§ 10.38 étape 1, FrameData.airline()) : { code, name, aircraft: [{ registration, type, callsign }], personal }
 *  bornée et nettoyée (un fichier de data/ est une entrée non fiable, § 10.36 : immatriculation 2 à 10 signes, type 2 à 4, indicatif
 *  12, 200 appareils au plus) ; aircraft vide sans compagnie, sans flotte ou sans FrameData.airline. */
export async function readCoFleet(ctx) {
  let a = null;
  try {
    a = typeof window.FrameData?.airline === 'function' ? await window.FrameData.airline() : null;
  } catch {
    a = null;
  }
  const list = Array.isArray(a?.fleet?.aircraft) ? a.fleet.aircraft : [],
    up = (v, re) => {
      const x = String(v ?? '').trim().toUpperCase();
      return re.test(x) ? x : '';
    },
    seen = new Set(),
    aircraft = [];
  for (const e of list.slice(0, 200)) {
    const registration = up(e?.registration, /^[A-Z0-9-]{2,10}$/),
      type = up(e?.type, /^[A-Z0-9]{2,4}$/);
    if (!registration || seen.has(registration)) continue;
    seen.add(registration);
    aircraft.push({
      registration,
      type,
      callsign: up(e?.callsign, /^[A-Z0-9 -]{1,12}$/)
    });
  }
  const code = typeof a?.code === 'string' ? a.code : '';
  return {
    code,
    name: typeof a?.name === 'string' ? a.name.slice(0, 80) : '',
    aircraft,
    // la flotte « Personnel » du pilote quand la compagnie courante en est une autre (l'aéronef gardé depuis le registre se retrouve)
    personal: code === 'perso' ? [] : await REGA.personalFleet(ctx).catch(() => [])
  };
}
/** Les crochets host.registry (la sortie du champ) et host.registryRows (la complétion) du champ commun : une immatriculation complète tapée
 *  est demandée UNE fois, la complétion rendant la réponse de la sortie (registry_ask.createRegistryRowsHook, `exit`). */
export function registryHooks(ctx, tt) {
  const registry = REGA.createRegistryHook(ctx, {
    tt
  });
  return {
    registry,
    registryRows: REGA.createRegistryRowsHook(ctx, {
      tt,
      exit: registry
    })
  };
}
/** L'aéronef d'une proposition du registre touchée, gardé dans la flotte « Personnel » (immatriculation et type de la base) ; faux sinon. */
export const keepPicked = (ctx, hit, tt) => hit?.source === 'registry' ? REGA.keepPersonal(ctx, {
  registration: hit.registration,
  type: hit.type
}).catch(() => 'unread').then(ok => {
  if (ok === 'unread' && !ctx.signal?.aborted) ctx.notify?.(tt(REGA.REG_TX.keepUnread, {
    reg: REGA.frenchReg(hit.registration) || '',
    fleet: tt(KIND_NAMES.perso) // le nom de la flotte, au catalogue des genres
  }), 'warn');
  return ok === true;
}) : Promise.resolve(false);
