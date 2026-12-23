"""Lecture d'un fichier JSON NON FIABLE, bornée : un seul endroit pour la garde (SOG-0468, a).

Tout fichier du dépôt de données est écrit par n'importe quel pilote (§ 10.36) : il peut être énorme, imbriqué sur des dizaines de
milliers de niveaux (RecursionError), contenir NaN / Infinity (que `json` accepte par défaut et que la comparaison laisse passer en
silence), être un lien, un tube ou un fichier qui grossit pendant la lecture. Ce module lit un fichier en UN passage borné, sans
jamais lever : `read` dit POURQUOI il n'a rien rendu, `load` rend la valeur ou le repli.

API :
  read(path, max_bytes, *, encoding='utf-8-sig') -> (valeur, raison)   raison : '' (lu), 'missing' (absent ou pas un fichier),
      'size' (au-delà de max_bytes), 'unreadable' (JSON invalide, NaN / Infinity, trop imbriqué, mémoire, encodage, accès)
  load(path, max_bytes, default=None, *, encoding='utf-8-sig') -> la valeur, ou `default` quand `read` donne une raison
  loads(text) -> (valeur, raison)   le même contrôle sur un texte déjà lu ('unreadable' seulement)
  loads_strict(raw, limit, *, depth=64, refuse_text=None) -> (valeur, raison)   le lecteur STRICT (un fichier dont chaque champ est
      validé : le fichier par page des cartes…) : une raison DISTINCTE et stable par refus, voir sa docstring

Un site qui avait sa propre garde `except (OSError, ValueError, RecursionError, MemoryError)` autour de `json.load` s'en sert à la
place ; le cas K469 interdit d'en écrire une nouvelle ailleurs (hors la liste des sites encore à migrer, qui ne fait que diminuer).
"""
import json
import math
import os
from itertools import chain, compress, repeat
from operator import is_


def _refuse(name):
    """`parse_constant` : NaN, Infinity et -Infinity ne sont pas du JSON ; un fichier qui en porte est illisible."""
    raise ValueError(f'constante refusée : {name}')


def loads(text):
    """(valeur, raison) d'un texte JSON : jamais d'exception ; '' si lu, 'unreadable' sinon."""
    try:
        return json.loads(text, parse_constant=_refuse), ''
    except (ValueError, RecursionError, MemoryError, TypeError):
        return None, 'unreadable'


class _Refused(ValueError):
    """Un refus du lecteur strict, avec son code (interne : loads_strict ne lève jamais, il rend le code)."""
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _pairs(items):
    out = {}
    for k, v in items:
        if k in out:
            raise _Refused('duplicate-key')
        out[k] = v
    return out


def _constant(_name):
    raise _Refused('non-finite')


_INF = (math.inf, -math.inf)
_CONTAINERS = frozenset((list, dict))


def loads_strict(raw, limit, *, depth=64, refuse_text=None):
    """(valeur, raison) d'un JSON NON FIABLE lu strictement ; jamais d'exception. `raw` : des octets (UTF-8 strict, sans marque d'ordre) ou un
    texte (sa taille comptée en octets UTF-8). La raison est '' (lu) ou UN de ces codes, courts et stables (les appelants les gardent tels quels) :
      'too-large'    plus de `limit` octets, une borne qui n'est pas un entier positif, `raw` qui n'est ni octets ni texte, ou la mémoire manque ;
      'bad-encoding' des octets qui ne sont pas de l'UTF-8 (ou un texte qui ne s'y encode pas : une demi-paire isolée) ;
      'bad-json'     un JSON mal formé (tronqué, virgule de trop, marque d'ordre en tête…) ;
      'duplicate-key' une clé répétée dans un même objet (json garde la dernière en silence : deux lecteurs verraient deux fichiers) ;
      'non-finite'   NaN, Infinity, -Infinity, ou un nombre qui déborde en flottant infini (1e999) ;
      'too-deep'     plus de `depth` niveaux sous la racine (la racine est au niveau 0), y compris l'imbrication qui ferait tomber `json` (RecursionError) ;
      'bad-char'     `refuse_text(s)` vrai pour une clé ou une chaîne (les caractères de contrôle, bidi… que l'appelant refuse).
    Le prédicat `refuse_text` est le code de l'APPELANT : une exception qu'il lève n'est PAS attrapée et remonte telle quelle (Sécurisation, relecture de
    2ec3d78a9). Il doit donc être sûr pour toute clé et toute chaîne (une expression régulière compilée, `BAD.search`, l'est)."""
    try:
        if type(limit) is not int or limit < 0:
            return None, 'too-large'
        if isinstance(raw, str):
            try:
                raw = raw.encode('utf-8')
            except UnicodeEncodeError:
                return None, 'bad-encoding'
        if not isinstance(raw, (bytes, bytearray)) or len(raw) > limit:
            return None, 'too-large'
        try:
            text = bytes(raw).decode('utf-8')
        except UnicodeDecodeError:
            return None, 'bad-encoding'
        overflow = []      # un nombre qui déborde en flottant infini (1e999) : noté, jugé APRÈS la lecture, dans l'ordre de toujours (le parcours ci-dessous)

        def _float(s):
            v = float(s)
            if v in _INF:
                overflow.append(s)
            return v
        try:
            value = json.loads(text, object_pairs_hook=_pairs, parse_constant=_constant, parse_float=_float)      # json.loads d'abord : sa récursion C refuse seule l'imbrication absurde
        except _Refused as r:
            return None, r.code
        except RecursionError:
            return None, 'too-deep'
        except ValueError:
            return None, 'bad-json'
        if refuse_text is None and not overflow:
            return _depth_only(value, depth)
        stack = [(value, 0)]
        while stack:
            x, d = stack.pop()
            if d > depth:
                return None, 'too-deep'
            if isinstance(x, dict):
                for k, y in x.items():
                    if refuse_text is not None and refuse_text(k):
                        return None, 'bad-char'
                    stack.append((y, d + 1))
            elif isinstance(x, list):
                stack.extend((y, d + 1) for y in x)
            elif isinstance(x, str):
                if refuse_text is not None and refuse_text(x):
                    return None, 'bad-char'
            elif isinstance(x, float) and not math.isfinite(x):
                return None, 'non-finite'
        return value, ''
    except (MemoryError, RecursionError):
        return None, 'too-large'


def _depth_only(value, depth):
    """La voie rapide de loads_strict (Optimisation, 23/12/2026) : sans prédicat ni flottant infini, il ne reste à juger que la PROFONDEUR.
    Le même verdict que le parcours valeur par valeur (une valeur, simple ou non, à plus de `depth` niveaux sous la racine : 'too-deep'),
    mais niveau par niveau et à vitesse C : seuls les conteneurs descendent, une valeur simple n'est jamais regardée une à une. Au pire,
    `depth` + 1 niveaux, chacun en un passage (le cas hostile d'un fichier très imbriqué et large reste plus rapide que le parcours)."""
    if depth < 0:
        return None, 'too-deep'
    level, d = [value], 0
    while level:
        types = list(map(type, level))
        lists = compress(level, map(is_, types, repeat(list)))
        dicts = compress(level, map(is_, types, repeat(dict)))
        children = list(chain(chain.from_iterable(lists), chain.from_iterable(map(dict.values, dicts))))
        if children and d + 1 > depth:
            return None, 'too-deep'
        level = list(compress(children, map(_CONTAINERS.__contains__, map(type, children))))
        d += 1
    return value, ''


def read(path, max_bytes, *, encoding='utf-8-sig'):
    """(valeur, raison) du fichier `path` (voir l'en-tête). La taille est bornée deux fois : avant la lecture (`stat`) et pendant
    (on ne lit jamais plus de max_bytes + 1 octets : un fichier qui grossit, un tube, un périphérique n'échappent pas à la borne)."""
    try:
        limit = int(max_bytes)
        if limit < 0:
            return None, 'unreadable'
        st = os.stat(path)
        if not os.path.isfile(path):
            return None, 'missing'
        if st.st_size > limit:
            return None, 'size'
        with open(path, 'rb') as f:
            # la taille relevée + 1 octet, jamais la borne entière : f.read(n) réserve n octets d'emblée (mesuré le 18/12/2026 : 12 ms pour
            # lire 2 Ko sous une borne de 96 Mo, 0,1 ms ainsi) ; un fichier qui a grossi depuis stat est lu en plus, toujours jusqu'à la borne + 1
            raw = f.read(min(limit, st.st_size) + 1)
            if st.st_size < len(raw) <= limit:
                raw += f.read(limit + 1 - len(raw))
        if len(raw) > limit:
            return None, 'size'
        return loads(raw.decode(encoding))
    except FileNotFoundError:
        return None, 'missing'
    except (OSError, ValueError, MemoryError, RecursionError, TypeError):
        return None, 'unreadable'


def load(path, max_bytes, default=None, *, encoding='utf-8-sig'):
    """La valeur du fichier, ou `default` quand il manque, est trop gros ou illisible (voir `read`)."""
    value, why = read(path, max_bytes, encoding=encoding)
    return default if why else value
