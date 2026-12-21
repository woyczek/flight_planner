"""Les textes des pages d'appairage du réseau local et du relais (quatre langues), sortis de tools/launch.py (plafond I65, déplacement seul).

Données seulement : { clé : { fr, en, de, es } } ; les phrases à « : » portent l'espace fine insécable NB avant le signe, comme en français. Bibliothèque standard seulement."""
NB = '\u202f'  # espace fine insécable avant : ; ! ? en français
RELAY_TEXT = {
    'title': {'fr': 'Appairer cet appareil', 'en': 'Pair this device', 'de': 'Dieses Gerät koppeln', 'es': 'Vincular este dispositivo'},
    'intro': {'fr': 'L’appli Pilote de la compagnie, par son relais. Saisissez le code à 8 chiffres que l’administrateur vous a donné'
                    + NB + ': une seule fois pour cet appareil.',
              'en': 'The airline’s Pilot application, through its relay. Enter the 8-digit code the administrator gave you: only once for this device.',
              'de': 'Die Pilot-App der Fluggesellschaft über ihr Relais. Geben Sie den 8-stelligen Code ein, den Ihnen der Administrator gegeben hat: nur einmal für dieses Gerät.',
              'es': 'La aplicación Piloto de la aerolínea, por su relé. Introduzca el código de 8 cifras que le dio el administrador: una sola vez para este dispositivo.'},
    'code': {'fr': 'Code d’appairage', 'en': 'Pairing code', 'de': 'Kopplungscode', 'es': 'Código de vinculación'},
    'pair': {'fr': 'Appairer', 'en': 'Pair', 'de': 'Koppeln', 'es': 'Vincular'},
    'bad': {'fr': 'Code incorrect.', 'en': 'Wrong code.', 'de': 'Falscher Code.', 'es': 'Código incorrecto.'},
    'expired': {'fr': 'Pas de code en cours (un code sert une fois et dure 10 minutes)' + NB + ': demandez-en un à l’administrateur.',
                'en': 'No code in progress (a code works once and lasts 10 minutes): ask the administrator for one.',
                'de': 'Kein Code aktiv (ein Code gilt einmal und 10 Minuten): Bitten Sie den Administrator um einen.',
                'es': 'Ningún código en curso (un código sirve una vez y dura 10 minutos): pida uno al administrador.'},
    'wait': {'fr': 'Trop d’essais' + NB + ': réessayez dans {s} s.', 'en': 'Too many tries: try again in {s} s.',
             'de': 'Zu viele Versuche: in {s} s erneut versuchen.', 'es': 'Demasiados intentos: vuelva a intentarlo en {s} s.'},
    'closed': {'fr': 'Appairage fermé après trop de codes faux' + NB + ': demandez un nouveau code à l’administrateur.',
               'en': 'Pairing closed after too many wrong codes: ask the administrator for a new code.',
               'de': 'Kopplung nach zu vielen falschen Codes geschlossen: Bitten Sie den Administrator um einen neuen Code.',
               'es': 'Vinculación cerrada tras demasiados códigos erróneos: pida un código nuevo al administrador.'},
    'origin': {'fr': 'Saisissez le code sur cette page.', 'en': 'Enter the code on this page.', 'de': 'Geben Sie den Code auf dieser Seite ein.',
               'es': 'Introduzca el código en esta página.'},
    'note': {'fr': 'Cet appareil reçoit un jeton gardé par le navigateur, révocable par l’administrateur ; vos écritures sont signées de votre trigramme.',
             'en': 'This device gets a token kept by the browser, revocable by the administrator; your writes are signed with your trigram.',
             'de': 'Dieses Gerät erhält ein vom Browser verwahrtes Token, das der Administrator widerrufen kann; Ihre Änderungen tragen Ihr Kürzel.',
             'es': 'Este dispositivo recibe un token guardado por el navegador, revocable por el administrador; sus escrituras llevan su trigrama.'},
}
LAN_TEXT = {
    'title': {'fr': 'Appairer cet appareil', 'en': 'Pair this device', 'de': 'Dieses Gerät koppeln', 'es': 'Vincular este dispositivo'},
    'intro': {'fr': 'L’appli Pilote du poste « {host} », sur le réseau local. Saisissez le code à 6 chiffres affiché sur le poste '
                    '(fenêtre du lanceur, ou Réglages › Accès du poste)' + NB + ': une seule fois pour cet appareil.',
              'en': 'The Pilot application of the computer “{host}”, on the local network. Enter the 6-digit code shown on the '
                    'computer (the launcher window, or Settings › Computer access): only once for this device.',
              'de': 'Die Pilot-App des Rechners „{host}“ im lokalen Netz. Geben Sie den 6-stelligen Code ein, der auf dem Rechner '
                    'angezeigt wird (Fenster des Starters oder Einstellungen › Zugang des Rechners): nur einmal für dieses Gerät.',
              'es': 'La aplicación Piloto del equipo «{host}», en la red local. Introduzca el código de 6 cifras que muestra el '
                    'equipo (ventana del lanzador, o Ajustes › Acceso del equipo): una sola vez para este dispositivo.'},
    'code': {'fr': 'Code d’appairage', 'en': 'Pairing code', 'de': 'Kopplungscode', 'es': 'Código de vinculación'},
    'pair': {'fr': 'Appairer', 'en': 'Pair', 'de': 'Koppeln', 'es': 'Vincular'},
    'bad': {'fr': 'Code incorrect.', 'en': 'Wrong code.', 'de': 'Falscher Code.', 'es': 'Código incorrecto.'},
    'expired': {'fr': 'Pas de code en cours (un code sert une fois et dure 10 minutes)' + NB + ': demandez-en un sur le poste, Réglages › Accès du poste, « Nouveau code ».',
                'en': 'No code in progress (a code works once and lasts 10 minutes): ask for one on the computer, Settings › Computer access, “New code”.',
                'de': 'Kein gültiger Code (ein Code gilt einmal und 10 Minuten): fordern Sie auf dem Rechner einen an, Einstellungen › Zugang des Rechners, „Neuer Code“.',
                'es': 'No hay código en curso (un código sirve una vez y dura 10 minutos): pida uno en el equipo, Ajustes › Acceso del equipo, «Código nuevo».'},
    'closed': {'fr': 'Appairage fermé après trop de codes faux' + NB + ': il se rouvre par « Nouveau code » sur le poste (Réglages › Accès du poste).',
               'en': 'Pairing closed after too many wrong codes: it reopens with “New code” on the computer (Settings › Computer access).',
               'de': 'Kopplung nach zu vielen falschen Codes geschlossen: Sie öffnet sich wieder mit „Neuer Code“ auf dem Rechner (Einstellungen › Zugang des Rechners).',
               'es': 'Vinculación cerrada tras demasiados códigos erróneos: se vuelve a abrir con «Código nuevo» en el equipo (Ajustes › Acceso del equipo).'},
    'wait': {'fr': 'Trop d’essais' + NB + ': réessayez dans {s} s.', 'en': 'Too many attempts: try again in {s} s.',
             'de': 'Zu viele Versuche: in {s} s erneut versuchen.', 'es': 'Demasiados intentos: vuelva a intentarlo en {s} s.'},
    'origin': {'fr': 'Saisissez le code sur cette page.', 'en': 'Enter the code on this page.', 'de': 'Geben Sie den Code auf dieser Seite ein.',
               'es': 'Introduzca el código en esta página.'},
    'note': {'fr': 'Réseau local en http' + NB + ': à n’utiliser que sur un réseau de confiance (à la maison), jamais sur un wifi public.',
             'en': 'Local network over http: use it only on a trusted network (at home), never on public wifi.',
             'de': 'Lokales Netz über http: nur in einem vertrauenswürdigen Netz (zu Hause) verwenden, nie in einem öffentlichen WLAN.',
             'es': 'Red local en http: úsela solo en una red de confianza (en casa), nunca en una wifi pública.'},
}
