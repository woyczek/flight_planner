"""Le DERNIER REFUS de lecture d'un dépôt, par source (SOG-0766, décision de l'ergonome du 1er déc. 2026) — bibliothèque standard seulement.

Un dépôt à la main (un paquet, un PDF, un jeu pris par l'EAD) que le lecteur REFUSE n'était dit qu'une fois, dans la réponse du dépôt : la fiche d'un pays ne pouvait pas le redire après un rechargement. Ce module note le dernier refus de lecture d'une source dans UN petit fichier
`data/local/refusals/<source>.json` (le POSTE seulement : jamais dans le dépôt des données, jamais synchronisé ; le téléphone n'en dit rien), de TROIS clés fermées :

    { "code": "unread-direction", "edition": "2026-11-04" | null, "at": "2026-12-01" }

  · `code` : un code de la table close `aip.common.REFUSAL_FAMILY` (les refus des lecteurs et celui de l'écrivain commun) ; la FAMILLE (le paquet n'est pas le bon / le lecteur ne sait pas encore) vient de cette table, JAMAIS du fichier ;
  · `edition` : l'édition de l'ÉDITEUR du paquet refusé quand le lecteur l'a lue (un jour ISO), sinon null — jamais le jour du dépôt ;
  · `at` : le JOUR du refus (UTC), jamais l'heure.
Ni message, ni chemin, ni empreinte, ni nombre d'octets, ni compte (« 5 sur 21 »), ni nom de fichier. Au plus 1 Kio.

ÉCRIT au refus de lecture (`note`), EFFACÉ seulement au dépôt qui ABOUTIT pour la même source (`clear`) : ni par le temps, ni par un nettoyage, ni par un geste de la page. LU comme NON FIABLE (`read`) : le fichier est sous data/ ; borné (1 Kio), jamais un lien, chaque clé revérifiée contre sa forme close ; tout le reste → rien. Rien ne lève jamais :
un refus qui ne peut pas être noté ne change pas la réponse du dépôt. `<source>` est un identifiant de profil (`[a-z0-9_]{2,24}`), jamais un texte de la page."""
import json
import os
import re
import time

import safe_json

FOLDER = ('local', 'refusals')
SOURCE = re.compile(r'[a-z0-9_]{2,24}\Z')
DAY = re.compile(r'20[0-9]{2}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])\Z')
MAX_BYTES = 1024
KEYS = ('code', 'edition', 'at')


def _codes():
    from aip.common import REFUSAL_FAMILY
    return REFUSAL_FAMILY


def _path(data, source):
    """Le chemin du fichier d'une source, ou None : un identifiant qui n'est pas celui d'un profil, un dossier hors de data/ ou un lien ne donnent rien."""
    if not isinstance(source, str) or not SOURCE.match(source) or not data:
        return None
    root = os.path.realpath(str(data))
    folder = os.path.join(root, *FOLDER)
    return folder, os.path.join(folder, source + '.json'), root


def note(data, source, code, edition=None, today=None):
    """Note le dernier refus de lecture de `source` (écriture atomique) ; True si noté. Un code hors de la table close, un identifiant qui n'est pas un profil, un dossier hors de data/ ou un lien : rien n'est écrit, rien ne se lève."""
    try:
        where = _path(data, source)
        if where is None or code not in _codes():
            return False
        folder, path, root = where
        if os.path.islink(os.path.join(root, FOLDER[0])) or os.path.islink(folder):
            return False
        os.makedirs(folder, exist_ok=True)
        if os.path.commonpath([os.path.realpath(folder), root]) != root:
            return False
        body = json.dumps({'code': code, 'edition': edition if isinstance(edition, str) and DAY.match(edition) else None,
                           'at': today if isinstance(today, str) and DAY.match(today) else time.strftime('%Y-%m-%d', time.gmtime())}, sort_keys=True)
        part = path + '.part'
        if os.path.islink(part):      # un lien posé là suivrait l'écriture (relecture de Sécurisation)
            return False
        with open(part, 'w', encoding='utf-8', newline='\n') as f:
            f.write(body + '\n')
        os.replace(part, path)
        return True
    except Exception:
        return False


def clear(data, source):
    """Efface le dernier refus de `source` (le dépôt a abouti) ; ne lève jamais."""
    try:
        where = _path(data, source)
        if where is not None and not os.path.islink(where[1]):
            os.unlink(where[1])
    except OSError:
        pass
    except Exception:
        pass


def read(data, source):
    """Le dernier refus noté de `source`, `{ code, family, edition, at }`, ou None. Le fichier est NON FIABLE : borné, jamais un lien, chaque clé revérifiée ; la famille vient de la table du code, jamais du fichier."""
    try:
        where = _path(data, source)
        if where is None or os.path.islink(where[1]):
            return None
        folder, path, root = where
        if os.path.commonpath([os.path.realpath(path), root]) != root:
            return None
        v, why = safe_json.read(path, MAX_BYTES)
        table = _codes()
        if why or not isinstance(v, dict) or set(v) != set(KEYS):
            return None
        code, edition, at = v['code'], v['edition'], v['at']
        if code not in table or not (edition is None or isinstance(edition, str) and DAY.match(edition)) or not (isinstance(at, str) and DAY.match(at)):
            return None
        return {'code': code, 'family': table[code], 'edition': edition, 'at': at}
    except Exception:
        return None
