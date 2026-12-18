@echo off
rem Le moteur de route de ce poste (developpeurs) : double-clic ou tools\route_core\choisir_moteur.cmd dit l'etat ;
rem "choisir_moteur.cmd python" ou "choisir_moteur.cmd rust" le change (au prochain demarrage du lanceur). Jamais lance par le
rem lanceur ni par une page ; ne compile rien (pour le coeur Rust : compiler_coeur.cmd). Tout est dans tools\route_core\choose_engine.py.
rem Python est cherche COMME dans lancer.cmd (meme ordre : py -3, python, python3).
setlocal
rem programmes cherches dans le PATH seulement, jamais dans ce dossier
set "NoDefaultCurrentDirectoryInExePath=1"
cd /d "%~dp0\..\.."
chcp 65001 >nul

set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python --version >nul 2>&1 && set "PY=python"
if not defined PY python3 --version >nul 2>&1 && set "PY=python3"
if not defined PY goto :nopython

%PY% tools\route_core\choose_engine.py %*
set "RC=%ERRORLEVEL%"
pause
exit /b %RC%

:nopython
echo.
echo Python est introuvable : lancez d'abord lancer.cmd (il l'installe), puis relancez ce script.
pause
exit /b 1
