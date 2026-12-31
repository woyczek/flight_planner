// V3 data — les mots de la ligne « Paquet eAIP du SIA » (sia_package.js), [fr, en, de, es] (CLAUDE.md : quatre langues, à l'écriture ; les mots de l'ergonome, 31 déc. 2026).
// {cycle} : le numéro AIRAC (« 2612 »). « Téléchargements » est dit comme partout ailleurs de l'écran : Downloads (en, de), Descargas (es).
export const TXS = {
  // l'état : quatre cas qui s'excluent
  none: [
    'Paquet eAIP du SIA : pas encore sur ce poste. Le SIA le livre par un panier, avec une licence à accepter : la suite ne peut pas le télécharger pour vous.',
    'SIA eAIP package: not on this workstation yet. The SIA delivers it through a basket, with a licence to accept: the suite cannot download it for you.',
    'eAIP-Paket des SIA: noch nicht auf diesem Rechner. Das SIA liefert es über einen Warenkorb, mit einer Lizenz, die zu akzeptieren ist: die Suite kann es nicht für Sie herunterladen.',
    'Paquete eAIP del SIA: aún no está en este puesto. El SIA lo entrega mediante una cesta, con una licencia que aceptar: la suite no puede descargarlo por usted.'
  ],
  found: [
    'Paquet eAIP du SIA : trouvé dans Téléchargements (cycle {cycle}).',
    'SIA eAIP package: found in Downloads (cycle {cycle}).',
    'eAIP-Paket des SIA: in Downloads gefunden (Zyklus {cycle}).',
    'Paquete eAIP del SIA: encontrado en Descargas (ciclo {cycle}).'
  ],
  past: [
    'Paquet eAIP du SIA : trouvé dans Téléchargements, d’un cycle passé ({cycle}).',
    'SIA eAIP package: found in Downloads, from a past cycle ({cycle}).',
    'eAIP-Paket des SIA: in Downloads gefunden, aus einem vergangenen Zyklus ({cycle}).',
    'Paquete eAIP del SIA: encontrado en Descargas, de un ciclo pasado ({cycle}).'
  ],
  // le paquet trouvé est plus ANCIEN que les cartes du poste (le registre ne sert qu'UN cycle par lieu : la phrase dit la conséquence vraie ; le geste reste libre) — {cycle} : celui du paquet, {held} : celui des cartes du poste
  older: [
    'Paquet eAIP du SIA : trouvé dans Téléchargements (cycle {cycle}), plus ancien que les cartes les plus récentes de ce poste (cycle {held}). Il ne servira qu’aux terrains sans carte plus récente.',
    'SIA eAIP package: found in Downloads (cycle {cycle}), older than the most recent charts of this device (cycle {held}). It will only serve airfields with no more recent chart.',
    'eAIP-Paket des SIA: in Downloads gefunden (Zyklus {cycle}), älter als die neuesten Karten dieses Geräts (Zyklus {held}). Es dient nur Flugplätzen ohne neuere Karte.',
    'Paquete eAIP del SIA: encontrado en Descargas (ciclo {cycle}), más antiguo que las cartas más recientes de este dispositivo (ciclo {held}). Solo servirá a los aeródromos sin carta más reciente.'
  ],
  taken: [
    'Paquet eAIP du SIA : cartes prises (cycle {cycle}).',
    'SIA eAIP package: charts taken (cycle {cycle}).',
    'eAIP-Paket des SIA: Karten übernommen (Zyklus {cycle}).',
    'Paquete eAIP del SIA: cartas tomadas (ciclo {cycle}).'
  ],
  // la fin d'un geste qui n'a rien pris : dite, jamais un silence
  nothing: [
    'Le paquet n’a livré aucune carte : rien n’a été pris.',
    'The package delivered no chart: nothing was taken.',
    'Das Paket hat keine Karte geliefert: nichts wurde übernommen.',
    'El paquete no ha entregado ninguna carta: no se ha tomado nada.'
  ]
};
