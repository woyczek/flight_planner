# Installer la suite sous Mac ou Linux

*[English version](installation.mac-linux.en.md) · [Deutsch](installation.mac-linux.de.md) · [Español](installation.mac-linux.es.md) · [Windows](installation.fr.md) · [Linux, avec un paquet](installation.linux.fr.md) · [Mettre à jour](update.mac-linux.fr.md)*

> **Non confirmé.** Le lanceur pour Mac et Linux est fourni, mais aucun testeur n’a encore joué cette page sur un Mac
> ou sous Linux. Si quelque chose diffère de ce qui est écrit ici, dites-nous ce que vous voyez. Pour nous le dire : dans la suite, ouvrez **Réglages**, groupe **À propos**, « Signaler un problème » ; si la suite ne démarre pas, allez sur la page du projet sur GitHub (celle de la page de téléchargement), ouvrez l’onglet **Issues**, puis cliquez sur **New issue** : il faut un compte GitHub pour cela. Ce que vous écrivez là est public : n’y mettez ni mot de passe, ni clé, ni chemin de votre dossier personnel.
> La page Windows est celle qui est écrite pour être suivie mot à mot.

Sur un Mac, vous démarrez le lanceur par un double-clic, comme sous Windows. Sous Linux, vous le démarrez depuis un
**terminal** et vous tapez une seule ligne, écrite plus bas. Dès que le navigateur s’ouvre, le reste est identique à
Windows.

## Ce qu’il vous faut

- Un **Mac**, ou un ordinateur sous **Linux**.
- Un **navigateur** : le programme qui sert à visiter des sites web. Testé avec Chrome et Edge. Sous Linux, la suite
  retrouve Chrome, Chromium et Edge à leurs emplacements habituels (le paquet de votre distribution, `/opt`, snap) ; une
  version Flatpak n’est pas retrouvée.
- Une **connexion à Internet**.
- Aucun compte, aucun mot de passe pour la suite. Sous Linux, installer Python peut demander votre mot de passe
  d’administrateur (voir l’étape 4).

**Un seul compte à la fois.** L’application est faite pour un poste où un seul compte à la fois fait tourner la suite : tant qu’elle tourne, tout autre compte de la machine peut atteindre son adresse locale (127.0.0.1) et lire ou modifier ce qu’elle sert. Ce n’est pas une séparation entre comptes.

## Étape 1. Télécharger le fichier

Comme l’étape 1 de la [page Windows](installation.fr.md) : sur [la page de téléchargement du projet](https://github.com/woyczek/flight_planner/releases), où la version la plus récente est en haut, prenez le fichier `xplane-web-suite-….zip`, pas les deux qui
s’appellent « Source code ».

## Étape 2. Dézipper le fichier

- **Mac** : double-cliquez sur le fichier zip dans **Téléchargements**. Un dossier `xplane-web-suite-…`
  apparaît à côté.
- **Linux** : dans votre gestionnaire de fichiers, faites un clic droit sur le fichier zip et choisissez la ligne qui
  l’extrait (« Extraire ici » dans la plupart des gestionnaires).

**Vous devez voir** le nouveau dossier, avec des fichiers dedans.

## Étape 3. Démarrer le lanceur

Le **lanceur** est le petit programme qui démarre la suite à votre place.

- **Mac** : dans le dossier, **double-cliquez** sur le fichier `lancer.command` (deux clics rapides). Une fenêtre
  **Terminal** s’ouvre toute seule : un terminal est une fenêtre où l’ordinateur écrit ce qu’il fait, et où l’on peut
  taper une ligne de texte.
- **Linux** : ouvrez un terminal dans ce dossier : dans votre gestionnaire de fichiers, ouvrez le dossier, puis choisissez
  « Ouvrir dans un terminal » dans le menu du clic droit ou dans le menu de la fenêtre (si le vôtre n’en a pas, ouvrez
  un terminal et tapez `cd ` suivi du dossier). Un terminal est une fenêtre où l’on tape une ligne de texte et où
  l’ordinateur fait ce que dit la ligne. Tapez ensuite cette ligne unique et appuyez sur **Entrée** :

  ```
  sh lancer.sh
  ```

  C’est la seule commande que vous tapez dans toute la suite.

**Vous devez voir** des lignes de texte apparaître dans la fenêtre du Terminal (elles sont écrites en français). Sur un
Mac, vous pouvez d’abord voir une fenêtre de macOS : passez à l’étape 4.

## Étape 4. Répondre à ce que votre système demande, s’il demande

**Mac : le premier double-clic peut être refusé.** macOS retient tout fichier venu d’Internet, et dit que le fichier « ne
peut pas être ouvert, car Apple ne peut pas vérifier qu’il ne contient pas de logiciel malveillant ». Ouvrez
**Réglages Système › Confidentialité et sécurité**, descendez jusqu’au message sur `lancer.command`, cliquez sur
**Ouvrir quand même**, puis confirmez. Sous un macOS plus ancien : clic droit sur le fichier, **Ouvrir**, puis de
nouveau **Ouvrir**. Ne le faites que si vous avez pris le fichier zip au lien officiel, et seulement pour ce fichier. C’est
demandé une seule fois. Si le fichier ne s’ouvre toujours pas, dites-nous ce que vous voyez.

**Python.** Le lanceur cherche **Python**, le programme dans lequel la suite est écrite (version 3.11 à 3.14). S’il
manque :

- **Mac avec Homebrew** (un outil pour installer des programmes) : le lanceur écrit « Python manque sur ce poste, ou est trop ancien : la suite en a besoin. », puis demande « L’installer maintenant avec Homebrew ? [O/n]   (d : détails) ». Appuyez sur **Entrée** : il lance `brew install python@3.14`. Attendez. Si vous tapez `n` puis **Entrée**, rien n’est installé et le lanceur s’arrête.
- **Mac sans Homebrew** : la page python.org/downloads/macos s’ouvre. Téléchargez-y Python 3.14, ouvrez le fichier et
  suivez son installateur, puis double-cliquez de nouveau sur `lancer.command`.
- **Linux** : le lanceur écrit la même phrase, puis demande « L’installer maintenant avec le gestionnaire de paquets du système ? [O/n]   (d : détails) ». Appuyez sur **Entrée**, puis tapez votre **mot de passe d’administrateur** (rien ne s’affiche pendant que vous le tapez : c’est normal) et appuyez sur **Entrée**. Il installe Python avec le gestionnaire de paquets de votre distribution (apt, dnf, pacman ou zypper). Si vous tapez `n` puis **Entrée**, rien n’est installé et le lanceur s’arrête.
- **La touche Entrée seule veut dire oui** : c’est la lettre en capitale de `[O/n]`. Pour lire d’abord la commande exacte et d’où vient le paquet, tapez `d` puis **Entrée** : le lanceur le dit, puis repose la question. Python s’installe alors pour tout l’ordinateur, pas pour votre seul compte. La question est écrite dans la langue de votre système (français, anglais, allemand ou espagnol ; en français pour toute autre langue).
- **Lecture des PDF** : le lanceur peut ensuite écrire « Il manque des bibliothèques Python pour lire les cartes PDF (VAC, procédures). », puis demander « Les installer maintenant ? [O/n]   (d : détails) ». Ces bibliothèques servent à voir les cartes d’aérodromes sur la Carte : appuyez sur **Entrée** pour les installer, ou tapez `n` puis **Entrée** pour refuser. Si vous refusez, la fin de cette page dit comment les installer plus tard.
- **Python est là mais trop ancien** : le lanceur le dit, dit ce qu’il faut installer, puis s’arrête. Installez
  Python 3.11 à 3.14, puis démarrez de nouveau le lanceur.

Si rien n’est demandé, passez à l’étape 5.

## Étape 5. Attendre, et laisser la fenêtre du Terminal ouverte

Les lignes défilent. **Fermer la fenêtre du Terminal arrête la suite.** Vous pouvez la réduire. Autre façon de
l’arrêter, sans toucher à cette fenêtre : dans la suite, ouvrez **Réglages**, puis **Administration**, puis **Arrêter la
suite** ; cliquez sur le bouton **Arrêter la suite**, puis confirmez.

**Vous devez voir**, à la fin, « Suite servie sur http://127.0.0.1:8000/ » et « Laissez cette fenêtre ouverte pendant
l’utilisation ». La suite tourne, et votre navigateur s’ouvre tout seul.

## La suite

Continuez avec l’**étape 7** de la [page Windows](installation.fr.md) : de la première page de la suite à votre
première carte, c’est identique. Une seule différence, pour les cartes en PDF : au lieu de double-cliquer sur
`installer_bibliotheques.cmd`, sur un Mac, double-cliquez sur `installer_bibliotheques.command` (macOS peut poser la
même question qu’à l’étape 4 : répondez-y de la même façon) ; sous Linux, tapez `sh installer_bibliotheques.sh` dans le
terminal.

Quand une version plus récente sortira, suivez la page [Mettre à jour la suite sous Mac ou Linux](update.mac-linux.fr.md).
