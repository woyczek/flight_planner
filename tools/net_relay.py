"""Le corps d'une réponse relayée par le lanceur (POST /__setup/net, SOG-0381) : plafond, gzip, journal.

Jamais un corps coupé rendu comme entier. Plafond dur NET_HARD (12 Mio : la whazzup d'IVAO fait 350 534 octets pour 254 clients, ~4,3 Mio
extrapolés à un très gros événement), compté DEUX fois : sur les octets lus de la socket (compressés) et sur les octets après décompression.
Au-delà : 413, X-SOG-Reason: toobig, X-SOG-Cap (le plafond en octets, que la page dit tel quel), SANS corps (jamais 200, jamais un corps coupé,
jamais X-SOG-Offline). De NET_BIG (8 Mio) au plafond : le corps entier, X-SOG-Big: 1. Accept-Encoding: gzip est posé par le lanceur seul ;
seuls « aucun », « identity » et exactement « gzip » sont acceptés (autre : 502, X-SOG-Reason: encoding). La page ne reçoit ni Content-Encoding
ni Content-Length du serveur distant ; la taille lue va à la console du lanceur, jamais à la page. Bibliothèque standard seulement.
"""
import json
import socket
import time
import zlib

import console_log
import data_sync

NET_BIG = 8 * 1048576
NET_HARD = 12 * 1048576
CHUNK = 65536


class TooBig(OSError):
    """Corps qui dépasse le plafond dur : jamais rendu, même coupé (413 toobig, sans corps)."""


class BadEncoding(OSError):
    """Codage refusé ou flux gzip invalide (autre codage, flux non fini, octets après la fin, plusieurs membres, pas du gzip) : 502 encoding."""


def encoding_of(r):
    """Le codage du corps : « » (aucun ou identity) ou « gzip » (exactement) ; tout autre est refusé (BadEncoding). Le lanceur ne demande que gzip."""
    enc = str((getattr(r, 'headers', None) or {}).get('Content-Encoding') or '').strip().lower()
    if enc in ('', 'identity'):
        return ''
    if enc == 'gzip':
        return 'gzip'
    raise BadEncoding('codage non pris en charge')


def read_capped(r, cap, deadline, stat=None):
    """Le corps d'une réponse, ENTIER, avant `deadline` (time.monotonic) : un serveur qui goutte-à-goutte ne tient pas le relais au-delà.
    `cap` s'applique deux fois : aux octets lus (compressés) et aux octets décompressés ; au-delà : TooBig, on arrête de lire dès n > cap.
    Un gzip est décompressé par morceaux (jamais en entier d'un coup : une bombe s'arrête dès cap octets décompressés) ; un flux non fini,
    des octets après sa fin ou un autre flux : BadEncoding. `stat` reçoit les octets lus (raw) et décompressés (size), pour le journal."""
    stat = stat if stat is not None else {}
    stat['raw'] = stat['size'] = 0
    gz = encoding_of(r) == 'gzip'
    try:
        announced = int(r.headers.get('Content-Length') or 0)
    except (AttributeError, ValueError):
        announced = 0
    if announced > cap:
        stat['raw'] = announced             # annoncé au-dessus du plafond : refusé sans rien lire (une valeur plus petite n'autorise jamais rien)
        raise TooBig(announced)
    z = zlib.decompressobj(16 + zlib.MAX_WBITS) if gz else None
    parts = []
    pull = getattr(r, 'read1', None) or r.read       # read1 : UNE lecture de la socket (read(n) en attend n, ou la fin : un goutte-à-goutte passerait sous l'échéance)
    while True:
        if time.monotonic() > deadline:
            raise TimeoutError('timeout')
        chunk = pull(CHUNK)
        if not chunk:
            break
        stat['raw'] += len(chunk)
        if stat['raw'] > cap:
            raise TooBig(stat['raw'])
        if gz:
            try:
                data = z.decompress(chunk, cap - stat['size'] + 1)      # au plus ce qu'il reste + 1 : la sortie ne dépasse jamais cap + 1
            except zlib.error:
                raise BadEncoding('gzip invalide')
            if z.unused_data:
                raise BadEncoding('octets après la fin du gzip')       # plusieurs membres ou autre chose après le flux
            chunk = data
        stat['size'] += len(chunk)
        if stat['size'] > cap:
            raise TooBig(stat['size'])
        parts.append(chunk)
    if gz and not z.eof:
        raise BadEncoding('gzip incomplet')
    return b''.join(parts)


def journal(host, status, stat, t0):
    """Une ligne de la console du lanceur par réponse d'un hôte relayé : l'hôte, le statut, les octets reçus, les octets décompressés, la durée.
    Jamais l'adresse entière (SimBrief y porte l'identifiant du pilote), ni un en-tête, ni une clé, ni un corps ; le même clean_text que les autres lignes."""
    try:
        ms = int((time.monotonic() - t0) * 1000)
        console_log.emit(data_sync.clean_text(f'[relais] {host} : {int(status)} · {int(stat.get("raw", 0))} octets reçus · {int(stat.get("size", 0))} décompressés · {ms} ms'))
    except Exception:
        pass       # le journal ne fait jamais échouer le relais


def answer(r, status, ctype, deadline, host, reason=None):
    """(statut, en-têtes, corps) d'une réponse du site relayé. reason : la réponse est une ERREUR (http-<code>) : son corps est lu sous le même plafond ;
    illisible, trop grand, dans un codage refusé ou coupé à l'échéance, il est vide et le STATUT RÉEL est gardé (un 429 en gzip tronqué reste un 429, un 404 de 13 Mio reste un 404).
    Sur une réponse qui devait réussir : trop grand = 413 toobig sans corps ; codage refusé = 502 encoding."""
    stat, t0 = {'raw': 0, 'size': 0}, time.monotonic()
    try:
        body = read_capped(r, NET_HARD, deadline, stat)
    except (TooBig, BadEncoding) as e:
        if reason is None:       # une réponse qui devait réussir : 413 (trop gros) ou 502 (codage refusé), jamais un corps coupé
            toobig = isinstance(e, TooBig)
            journal(host, 413 if toobig else 502, stat, t0)
            return (413, {'X-SOG-Reason': 'toobig', 'X-SOG-Cap': str(NET_HARD)}, b'') if toobig else (502, {'X-SOG-Reason': 'encoding'}, b'')
        body = b''               # une réponse en ERREUR garde son statut réel (un 429 de limitation n'est pas un flux cassé) : corps vide, http-<code>
    except (OSError, ValueError):
        if reason is None:
            raise
        body = b''
    hdrs = {'Content-Type': ctype}
    if reason:
        hdrs['X-SOG-Reason'] = reason
    if len(body) > NET_BIG:
        hdrs['X-SOG-Big'] = '1'                     # entier, mais gros : la page le dit ; la taille est à la console
    journal(host, status, stat, t0)
    return status, hdrs, body
