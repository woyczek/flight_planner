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
rem Python manque : rien n'est telecharge sans que VOUS le demandiez (regle du 16 novembre) ; la question dit ce qui s'installe et d'ou, dans les quatre langues.
rem Seules les lettres o (fr), y (en), j (de), s (es) acceptent ; tout le reste (n, 120 s sans reponse, Ctrl+C, une erreur) refuse : rien n'est installe, le script s'arrete.
echo.
echo Python n'est pas installe sur ce poste. La suite en a besoin.
echo L'installer maintenant avec winget, l'outil de Windows (source : Microsoft) ?
echo Python is not installed on this computer. The suite needs it.
echo Install it now with winget, the Windows tool (source: Microsoft)?
echo Python ist auf diesem Rechner nicht installiert. Die Suite braucht es.
echo Jetzt mit winget installieren, dem Windows-Werkzeug (Quelle: Microsoft)?
echo Python no esta instalado en este equipo. La suite lo necesita.
echo Instalarlo ahora con winget, la herramienta de Windows (fuente: Microsoft)?
choice /c OYJSN /n /t 120 /d N /m "[o/N - y/N - j/N - s/N] "
set "ANS=%errorlevel%"
rem Acceptation POSITIVE : seuls 1 a 4 (O, Y, J, S) installent ; 5 (N, delai), 0 (Ctrl+C, Ctrl+Pause), 255 (erreur de choice) ou toute autre valeur refusent.
set "OK="
for %%A in (1 2 3 4) do if "%ANS%"=="%%A" set "OK=1"
if not defined OK set "DECLINED=1"
if not defined OK exit /b
where winget >nul 2>&1 || exit /b
winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
rem le PATH de cette fenetre n'est pas encore a jour : chemins d'installation habituels
for %%P in ("%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" "%ProgramFiles%\Python312\python.exe") do (
  if not defined PY if exist %%P set PY="%%~P"
)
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
