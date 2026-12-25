"""Le PLAN et le CONSENTEMENT du paquet Windows « tout en un » (data.11, lot 2) : ce que la fabrication téléchargerait, dit AVANT tout réseau, et la question o/N.

Ce module ne fait QUE lire un verrou (tools/pkg_lock.py), dire ce qu'il contient et poser UNE question ; aucun réseau, aucun sous-processus ; bibliothèque standard seulement. Il n'est appelé par rien au démarrage
(lot 2 : du travail non branché). Conditions de Sécurisation (19/12/2026) : P4 (le consentement AVANT tout réseau, même de métadonnées), P12 (ce que dit l'écran), V1 (l'empreinte).

  · la liste est TIRÉE DU VERROU, jamais construite d'ailleurs : chaque adresse exacte avec le nom du fichier, sa taille, son sha256 et ses licences ; le total ; les deux seuls hôtes (www.python.org, files.pythonhosted.org) ;
  · la question est o/N, NON par défaut (Entrée, tout autre mot, une fin de saisie : NON) ; une entrée NON INTERACTIVE vaut refus (rien n'est lu, même si un « o » y était) ; AUCUN drapeau ne saute la question,
    aucune variable d'environnement non plus : l'essai d'un autre module passe par les paramètres de `decide`, jamais par l'environnement ;
  · le oui est gardé sous la forme de l'EMPREINTE du verrou (la forme canonique de pkg_lock.parse) et de rien d'autre : un fichier d'une ligne de 64 chiffres hexadécimaux, sans nom ni chemin personnel ; si le verrou
    change d'un octet, l'empreinte change et on REDEMANDE : le oui permet de refaire le même paquet, jamais d'en faire un autre ;
  · l'écran dit la date du verrou, que le paquet est GELÉ (les correctifs n'arrivent qu'avec la version suivante), les licences, et ne dit « accord » qu'après un oui (ou un oui gardé pour la même empreinte)."""
import argparse
import os
import re
import stat
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pkg_lock  # noqa: E402
import state_roots  # noqa: E402

DIR = state_roots.launcher(os.path.dirname(HERE))       # <suite>/.launcher/ : les données PROPRES au lanceur sur ce poste, hors de data/, ignoré par git, jamais publié
NAME = 'package_consent'
_FP = re.compile(r'[0-9a-f]{64}\n?')
LANGS = ('fr', 'en', 'de', 'es')
YES = {'fr': ('o', 'oui'), 'en': ('y', 'yes'), 'de': ('j', 'ja'), 'es': ('s', 'si', 'sí')}
_HOST = re.compile(r'https://([a-z.]+)/')
M = {      # [fr, en, de, es]
    'intro': ('Paquet Windows « tout en un » : verrou du {date} (empreinte {fp}). Ce paquet est GELÉ : les correctifs des bibliothèques n’arrivent qu’avec la version suivante de la suite.',
              'All-in-one Windows package: lock of {date} (fingerprint {fp}). This package is FROZEN: library fixes only arrive with the next version of the suite.',
              'Windows-Komplettpaket: Sperrdatei vom {date} (Fingerabdruck {fp}). Dieses Paket ist EINGEFROREN: Korrekturen der Bibliotheken kommen erst mit der nächsten Version der Suite.',
              'Paquete completo de Windows: bloqueo del {date} (huella {fp}). Este paquete está CONGELADO: las correcciones de las bibliotecas solo llegan con la versión siguiente de la suite.'),
    'head': ('À télécharger : {n} fichiers, {total}.', 'To download: {n} files, {total}.', 'Herunterzuladen: {n} Dateien, {total}.', 'Para descargar: {n} archivos, {total}.'),
    'row': ('  {file} — {size} — sha256 {sha} — licence {licence}', '  {file} — {size} — sha256 {sha} — licence {licence}', '  {file} — {size} — sha256 {sha} — Lizenz {licence}', '  {file} — {size} — sha256 {sha} — licencia {licence}'),
    'url': ('    adresse : {url}', '    address: {url}', '    Adresse: {url}', '    dirección: {url}'),
    'inside': ('    embarque : {embeds}', '    bundles: {embeds}', '    enthält: {embeds}', '    incluye: {embeds}'),
    'hosts': ('Sites contactés : {hosts}. Aucun autre.', 'Sites contacted: {hosts}. No other.', 'Kontaktierte Seiten: {hosts}. Keine anderen.', 'Sitios contactados: {hosts}. Ningún otro.'),
    'ask': ('Télécharger ces fichiers et fabriquer le paquet ? [o/N] ', 'Download these files and build the package? [y/N] ', 'Diese Dateien herunterladen und das Paket bauen? [j/N] ', '¿Descargar estos archivos y construir el paquete? [s/N] '),
    'kept': ('Accord déjà donné pour ce verrou (même empreinte) : la liste ci-dessus est celle que vous avez acceptée.', 'Agreement already given for this lock (same fingerprint): the list above is the one you accepted.',
             'Zustimmung für diese Sperrdatei bereits erteilt (gleicher Fingerabdruck): die obige Liste ist die, die Sie akzeptiert haben.', 'Acuerdo ya dado para este bloqueo (misma huella): la lista de arriba es la que aceptó.'),
    'accepted': ('Accord noté pour ce verrou : il vaut pour refaire ce même paquet, jamais un autre.', 'Agreement noted for this lock: it holds for making this same package again, never another.',
                 'Zustimmung für diese Sperrdatei vermerkt: sie gilt für dasselbe Paket, nie für ein anderes.', 'Acuerdo anotado para este bloqueo: vale para rehacer este mismo paquete, nunca otro.'),
    'not_kept': ('L’accord n’a pas pu être noté : il vaut pour cette fois seulement.', 'The agreement could not be noted: it holds for this time only.',
                 'Die Zustimmung konnte nicht vermerkt werden: sie gilt nur für dieses Mal.', 'No se pudo anotar el acuerdo: vale solo por esta vez.'),
    'declined': ('Refusé : rien n’est téléchargé, rien n’est écrit.', 'Declined: nothing is downloaded, nothing is written.', 'Abgelehnt: nichts wird heruntergeladen, nichts geschrieben.', 'Rechazado: no se descarga nada, no se escribe nada.'),
    'noninteractive': ('Pas de réponse possible (entrée non interactive) : c’est un refus. Rien n’est téléchargé, rien n’est écrit.', 'No answer is possible (non-interactive input): this is a refusal. Nothing is downloaded, nothing is written.',
                       'Keine Antwort möglich (nicht interaktive Eingabe): das gilt als Ablehnung. Nichts wird heruntergeladen, nichts geschrieben.', 'No es posible responder (entrada no interactiva): es un rechazo. No se descarga ni se escribe nada.'),
    'refused': ('Le verrou est refusé ({code}) : rien n’est téléchargé.', 'The lock is refused ({code}): nothing is downloaded.', 'Die Sperrdatei wird abgelehnt ({code}): nichts wird heruntergeladen.', 'El bloqueo se rechaza ({code}): no se descarga nada.'),
}


def size_text(n, lang='fr'):
    """Une taille en Mo, une décimale (le total et chaque fichier : les chiffres du verrou, jamais d'autres)."""
    tenths = -(-int(n) * 10 // (1024 * 1024))
    text = f'{tenths // 10}.{tenths % 10}'
    return text.replace('.', ',') + ' Mo' if lang == 'fr' else (text.replace('.', ',') if lang in ('de', 'es') else text) + ' MB'


def plan(lock):
    """Ce que la fabrication téléchargerait, tiré du verrou analysé : { items: [{ kind, name, file, url, size, sha256, licence, embeds }], total, hosts, date, fingerprint } ; Python d'abord, puis les roues par nom.
    Les hôtes sont lus dans les adresses ; un hôte hors de pkg_lock.HOSTS (impossible après l'analyse) ferait refuser le plan."""
    items = [{'kind': 'python', 'name': 'python', 'file': lock['python']['url'].rsplit('/', 1)[1], 'url': lock['python']['url'], 'size': lock['python']['size'],
              'sha256': lock['python']['sha256'], 'licence': list(lock['python']['licence']), 'embeds': []}]
    for name in sorted(lock['packages']):
        p = lock['packages'][name]
        items.append({'kind': 'wheel', 'name': name, 'file': p['url'].rsplit('/', 1)[1], 'url': p['url'], 'size': p['size'], 'sha256': p['sha256'], 'licence': list(p['licence']), 'embeds': list(p['embeds'])})
    hosts = sorted({_HOST.match(i['url']).group(1) for i in items})
    if set(hosts) - set(pkg_lock.HOSTS):
        raise pkg_lock.LockRefused('url')
    return {'items': items, 'total': sum(i['size'] for i in items), 'hosts': hosts, 'date': lock['date'], 'fingerprint': lock['fingerprint']}


def lines(lock, lang='fr'):
    """L'écran du plan, ligne à ligne, dans la langue : la date et le gel, la liste (adresse exacte, fichier, taille, sha256, licences), le total, les hôtes."""
    p = plan(lock)
    L = LANGS.index(lang)
    out = [M['intro'][L].format(date=p['date'], fp=p['fingerprint'][:12]), M['head'][L].format(n=len(p['items']), total=size_text(p['total'], lang))]
    for i in p['items']:
        out.append(M['row'][L].format(file=i['file'], size=size_text(i['size'], lang), sha=i['sha256'], licence='+'.join(i['licence'])))
        out.append(M['url'][L].format(url=i['url']))
        if i['embeds']:
            out.append(M['inside'][L].format(embeds='+'.join(i['embeds'])))
    out.append(M['hosts'][L].format(hosts=', '.join(p['hosts'])))
    return out


def kept(directory=None):
    """L'empreinte du verrou que le pilote a acceptée, ou None : un vrai fichier (ni lien, ni jonction), 65 octets au plus, exactement 64 chiffres hexadécimaux ; tout autre contenu : None (on redemande)."""
    path = os.path.join(directory or DIR, NAME)
    try:
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & 0x400 or not stat.S_ISREG(st.st_mode) or st.st_size > 65:
            return None
        with open(path, 'rb') as f:
            raw = f.read(66)
        text = raw.decode('ascii')
    except (OSError, UnicodeDecodeError):
        return None
    return text.strip() if _FP.fullmatch(text) else None


def keep(fingerprint, directory=None):
    """Garde le oui : l'empreinte seule, une ligne ; écrite dans un fichier voisin puis renommée. Vrai si c'est écrit."""
    if not _FP.fullmatch(fingerprint + '\n'):
        return False
    directory = directory or DIR
    tmp = os.path.join(directory, f'{NAME}.{os.getpid()}.tmp')      # un nom qui porte le pid, créé en EXCLUSIF : un lien posé là n'est jamais suivi
    try:
        os.makedirs(directory, exist_ok=True)
        try:
            os.remove(tmp)
        except OSError:
            pass
        fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0), 0o600)
        with os.fdopen(fd, 'wb') as f:
            f.write(fingerprint.encode('ascii') + b'\n')
        os.replace(tmp, os.path.join(directory, NAME))
        return True
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass
        return False


def decide(lock, directory=None, *, ask=input, out=print, interactive=None, lang='fr'):
    """Dit le plan, puis la question : { yes, why, kept } ; why : 'kept' (même empreinte déjà acceptée : pas de question), 'asked' (oui), 'declined' (non, Entrée, fin de saisie), 'noninteractive'.
    Rien n'est écrit tant qu'il n'y a pas de oui ; aucun réseau n'est touché ici (le téléchargement est un autre module, qui n'ose pas démarrer sans `yes`)."""
    L = LANGS.index(lang)
    for ln in lines(lock, lang):
        out(ln)
    fp = lock['fingerprint']
    if kept(directory) == fp:
        out(M['kept'][L])
        return {'yes': True, 'why': 'kept', 'kept': True}
    if interactive is None:
        interactive = bool(getattr(sys.stdin, 'isatty', lambda: False)())
    if not interactive:
        out(M['noninteractive'][L])
        return {'yes': False, 'why': 'noninteractive', 'kept': False}
    try:
        answer = str(ask(M['ask'][L])).strip().lower()
    except (EOFError, KeyboardInterrupt):
        answer = ''
    if answer not in YES[lang]:
        out(M['declined'][L])
        return {'yes': False, 'why': 'declined', 'kept': False}
    ok = keep(fp, directory)
    out(M['accepted'][L] if ok else M['not_kept'][L])
    return {'yes': True, 'why': 'asked', 'kept': ok}


def _language(forced=None):
    import install_libs      # la langue du système, par UNE fonction (importé ici seulement : ce module n'en dépend pas pour le reste)
    return install_libs.language(forced)


def main(argv=None, *, ask=input, out=print, interactive=None):
    """Le plan et la question, pour un verrou : code 0 (oui), 3 (non ou entrée non interactive), 1 (verrou refusé). Deux options seulement, --lock et --lang : AUCUNE n'évite la question."""
    ap = argparse.ArgumentParser(description='Plan and consent of the all-in-one Windows package (no network).')
    ap.add_argument('--lock')
    ap.add_argument('--lang', choices=LANGS)
    args = ap.parse_args(argv)
    if out is print and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')      # une console non UTF-8 (cp850, sortie redirigée) ne doit pas lever au milieu de l'écran, AVANT la question
    lang = _language(args.lang)
    try:
        lock = pkg_lock.read(args.lock)
    except pkg_lock.LockRefused as exc:
        out(M['refused'][LANGS.index(lang)].format(code=exc.code))
        return 1
    return 0 if decide(lock, None, ask=ask, out=out, interactive=interactive, lang=lang)['yes'] else 3


if __name__ == '__main__':
    sys.exit(main())
