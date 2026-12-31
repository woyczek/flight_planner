@echo off
rem Lanceur de la suite DEFA (Windows) : double-cliquer.
rem Trouve Python (propose de l'installer au besoin : une question d'abord), recupere les donnees (data/), demarre le serveur local et ouvre la page
rem des parametres. Tout le reste est dans tools\launch.py.
rem Moteur de route : Python. Le coeur Rust, plus rapide, se compile dans le depot de developpement (dossier tools\route_core, absent de
rem cette archive) : rien a faire ici, le moteur Python sert sans lui.
setlocal
rem programmes (py, python, git) cherches dans le PATH seulement, jamais dans ce dossier : un py.cmd ou un git.exe
rem depose ici ne serait pas lance
set "NoDefaultCurrentDirectoryInExePath=1"
cd /d "%~dp0"
chcp 65001 >nul

set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python --version >nul 2>&1 && set "PY=python"
if not defined PY python3 --version >nul 2>&1 && set "PY=python3"
if not defined PY call :installpython
if not defined PY if defined DECLINED goto :declined
if not defined PY goto :nopython

rem Lecture des PDF (bibliotheques Python facultatives) : UNE proposition, dans CETTE fenetre, avec un terminal seulement ; la reponse "o" est la votre
rem (tools\install_libs.py : la question, la liste, les deux origines). Aucun argument n'est transmis (jamais %*). -I : ni le dossier courant ni PYTHON* ne sont lus.
rem Elle n'empeche jamais le demarrage (elle ne le retient que le temps de la question, 120 s au plus, et de pip si vous acceptez) : son code de sortie n'est pas lu.
%PY% -I tools\install_libs.py --propose

rem Le nom de ce script, dit a la page (GET /__setup/status, SOG-0984) : une liste fermee de trois noms, jamais un chemin.
set SOG_START=lancer.cmd
%PY% tools\launch.py %*
if errorlevel 1 pause
exit /b

:installpython
rem Python manque : rien n'est telecharge sans que VOUS le demandiez (regle du 16 novembre). UNE phrase, puis la question SEULE, dans les quatre langues, avec O/Y/J/S pour defaut
rem (31 dec. 2026, SOG-0997) : une VRAIE touche Entree, la lettre ou le mot entier acceptent ; n ou tout autre mot refuse ; d dit la commande exacte et la source, puis la question revient.
rem La ligne est lue par PowerShell (Console.In.ReadLine : une ligne vide n'est une touche Entree QUE si une console la lit ; sans console, fin de saisie, 120 s sans touche, Ctrl+C ou une
rem erreur : RIEN n'est installe). Acceptation POSITIVE : seul le code 10 installe ; 11 = details ; tout le reste refuse. PowerShell est cherche dans System32, jamais dans le PATH.
echo.
echo Python manque sur ce poste, ou est trop ancien : la suite en a besoin.
echo Python is missing on this computer, or too old: the suite needs it.
echo Python fehlt auf diesem Rechner oder ist zu alt: Die Suite braucht es.
echo Falta Python en este equipo, o es demasiado antiguo: la suite lo necesita.
:pyask
echo.
echo L'installer maintenant avec winget (Microsoft) ? [O/n]  (d : details)
echo Install it now with winget (Microsoft)? [Y/n]  (d: details)
echo Jetzt mit winget (Microsoft) installieren? [J/n]  (d: Details)
echo Instalarlo ahora con winget (Microsoft)? [S/n]  (d: detalles)
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -Command "if([Console]::IsInputRedirected){exit 9}; while([Console]::KeyAvailable){$null=[Console]::ReadKey($true)}; $n=0; while(-not [Console]::KeyAvailable -and $n -lt 1200){Start-Sleep -Milliseconds 100; $n++}; if(-not [Console]::KeyAvailable){exit 4}; $l=[Console]::In.ReadLine(); if($null -eq $l){exit 9}; if($l -eq ''){exit 10}; $w=$l.Trim().ToLower(); if(@('o','oui','y','yes','j','ja','s','si').Contains($w)){exit 10}; if($w -eq 'd'){exit 11}; exit 1"
set "ANS=%errorlevel%"
if "%ANS%"=="11" call :pydetails
if "%ANS%"=="11" call :pyalone
if "%ANS%"=="11" goto :pyask
set "OK="
if "%ANS%"=="10" set "OK=1"
if not defined OK if not "%ANS%"=="1" call :pysilence
if not defined OK set "DECLINED=1"
if not defined OK exit /b
call :pydetails
where winget >nul 2>&1 || exit /b
winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
rem le PATH de cette fenetre n'est pas encore a jour : chemins d'installation habituels
for %%P in ("%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" "%ProgramFiles%\Python312\python.exe") do (
  if not defined PY if exist %%P set PY="%%~P"
)
exit /b

:pydetails
rem les details : a la demande (d) AVANT, et toujours PENDANT l'installation (31 dec. 2026) : ce qui s'installe, d'ou, ou.
echo Commande : winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements  (Command / Befehl / Comando)
echo Source : winget, l'outil de Windows (Microsoft) ; paquet Python.Python.3.12 de la Python Software Foundation ; pour votre compte seulement, sans droits d'administrateur. Cette commande ACCEPTE pour vous les accords de Microsoft (source winget) et du paquet.
echo Source: winget, the Windows tool (Microsoft); package Python.Python.3.12 of the Python Software Foundation; for your account only, no administrator rights. This command ACCEPTS for you the agreements of Microsoft (winget source) and of the package.
echo Quelle: winget, das Windows-Werkzeug (Microsoft); Paket Python.Python.3.12 der Python Software Foundation; nur fuer Ihr Konto, ohne Administratorrechte. Dieser Befehl AKZEPTIERT fuer Sie die Vereinbarungen von Microsoft (winget-Quelle) und des Pakets.
echo Fuente: winget, la herramienta de Windows (Microsoft); paquete Python.Python.3.12 de la Python Software Foundation; solo para su cuenta, sin derechos de administrador. Este comando ACEPTA por usted los acuerdos de Microsoft (fuente winget) y del paquete.
exit /b

:pyalone
echo Vous seul repondez, dans cette fenetre : Entree, o ou oui installent ; n ou tout autre mot refuse. / Only you answer, in this window: Enter, y or yes install; n or any other word refuses.
exit /b

:pysilence
echo Pas de reponse : rien n'est installe. / No answer: nothing is installed. / Keine Antwort: Es wird nichts installiert. / Sin respuesta: no se instala nada.
exit /b

:declined
echo.
echo Rien n'a ete installe. Installez Python 3 vous-meme (https://www.python.org/downloads/ : cocher "Add python.exe to PATH"), puis relancez lancer.cmd.
echo Nothing was installed. Install Python 3 yourself (https://www.python.org/downloads/ : tick "Add python.exe to PATH"), then run lancer.cmd again.
echo Es wurde nichts installiert. Installieren Sie Python 3 selbst (https://www.python.org/downloads/ : "Add python.exe to PATH" ankreuzen), dann starten Sie lancer.cmd erneut.
echo No se instalo nada. Instale Python 3 usted mismo (https://www.python.org/downloads/ : marque "Add python.exe to PATH"), y vuelva a lanzar lancer.cmd.
pause
exit /b 1

:nopython
echo.
echo Python n'a pas pu etre installe automatiquement.
echo La page de telechargement s'ouvre : installez Python 3 (cocher "Add python.exe to PATH"), puis relancez lancer.cmd.
start "" https://www.python.org/downloads/
pause
exit /b 1
