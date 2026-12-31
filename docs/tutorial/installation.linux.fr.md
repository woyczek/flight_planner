# Installer la suite sous Linux avec un paquet (.deb ou .rpm)

*[English version](installation.linux.en.md) · [Deutsch](installation.linux.de.md) · [Español](installation.linux.es.md) · [Windows](installation.fr.md) · [Mac, ou Linux sans paquet](installation.mac-linux.fr.md)*

> **Non confirmé.** Les paquets ont été installés, démarrés et retirés par une machine d’essai, sur deux systèmes
> seulement : Ubuntu 24.04 pour le `.deb`, Fedora pour le `.rpm`. Aucun testeur n’a encore suivi cette page, et personne
> n’a encore cliqué sur une ligne du menu. Si quelque chose diffère de ce qui est écrit ici, dites-nous ce que vous voyez. Pour nous le dire : dans la suite, ouvrez **Réglages**, groupe **À propos**, « Signaler un problème » ; si la suite ne démarre pas, allez sur la page du projet sur GitHub (celle de la page de téléchargement), ouvrez l’onglet **Issues**, puis cliquez sur **New issue** : il faut un compte GitHub pour cela. Ce que vous écrivez là est public : n’y mettez ni mot de passe, ni clé, ni chemin de votre dossier personnel.

Un **paquet** est un fichier que votre système sait installer lui-même, comme il installe ses propres programmes. Vous
ne dézippez rien : vous tapez **une ligne** dans un terminal, puis la suite apparaît dans le menu de vos applications.

## Ce que le paquet installe, et où

- La suite, dans le dossier `/opt/sog-suite`, pour tout l’ordinateur. Vous n’avez rien à y faire : elle n’y écrit jamais.
- Trois lignes dans le menu de vos applications : **SOG Pilote**, **SOG Compagnie** et **SOG Maintenance**.
- **Ce qui est à vous** (vos données, vos réglages, vos clés, les appareils que vous avez appairés) n’est pas dans ce
  dossier : la suite le range dans votre dossier personnel, dans `~/.local/share/sog-suite`. Les copies des cartes d’aérodrome que vous avez ouvertes dans la Carte, que la suite sait reprendre seule, sont dans `~/.cache/sog-suite`.

**Un seul compte à la fois.** L’application est faite pour un poste où un seul compte à la fois fait tourner la suite : tant qu’elle tourne, tout autre compte de la machine peut atteindre son adresse locale (127.0.0.1) et lire ou modifier ce qu’elle sert. Ce n’est pas une séparation entre comptes.

**Vous utilisiez déjà la suite depuis un fichier `.zip` ?** La suite installée par le paquet démarre vide, comme à une
première installation : elle ne reprend rien de votre dossier dézippé, et elle n’y touche pas. Votre dossier reste
utilisable tel qu’il est.

Les installeurs Windows et Linux contiennent un module compilé qui rend le calcul des routes plus rapide, pour les ordinateurs à processeur Intel ou AMD 64 bits. C’est un fichier compilé non signé : un antivirus peut le retenir. Sans lui, la suite calcule les mêmes routes, plus lentement. Sous macOS, les routes se calculent sans ce module.

Les paquets sont faits pour un processeur Intel ou AMD 64 bits ; sur un autre processeur, prenez l’archive : [Installer la suite sous Mac ou Linux](installation.mac-linux.fr.md).

## Ce qu’il vous faut

- Un ordinateur sous **Linux**, et le paquet fait pour lui :
  - le fichier **`.deb`** pour Debian, Ubuntu, Linux Mint et les systèmes qui installent avec `apt` ;
  - le fichier **`.rpm`** pour Fedora et les systèmes qui installent avec `dnf`.

  Seuls Ubuntu 24.04 et Fedora ont été essayés. Sur un autre système (openSUSE, par exemple), rien n’est prouvé.
- **Votre mot de passe**, celui de votre session, sur un compte qui a le droit d’administrer l’ordinateur : installer un programme pour tout l’ordinateur le demande.
- Une **connexion à Internet** : votre système télécharge lui-même, chez son fournisseur habituel, ce que la suite
  demande et qui manquerait (**Python**, le programme dans lequel la suite est écrite, version 3.11 à 3.14, et **Git**).
- Un **navigateur** : le programme qui sert à visiter des sites web. Testé avec Chrome et Edge.
- Aucun compte, aucun mot de passe pour la suite elle-même.

## Étape 1. Prendre le fichier

Prenez le paquet de votre système à [la page de téléchargement du projet](https://github.com/woyczek/flight_planner/releases) : son nom commence par `sog-suite` et finit par `.deb` ou par `.rpm`. Ne le prenez nulle part ailleurs.

**Vous devez voir** le fichier dans la liste des téléchargements de votre navigateur, le plus souvent dans le dossier
**Téléchargements**.

## Étape 2. Ouvrir un terminal dans le dossier du fichier

Un **terminal** est une fenêtre où l’on tape une ligne de texte et où l’ordinateur fait ce que dit la ligne.

Dans votre gestionnaire de fichiers, ouvrez le dossier **Téléchargements**, puis choisissez « Ouvrir dans un terminal »
dans le menu du clic droit ou dans le menu de la fenêtre (si le vôtre n’en a pas, ouvrez un terminal et tapez `cd `
suivi du dossier).

**Vous devez voir** une fenêtre avec une ligne qui attend que vous tapiez.

## Étape 3. Taper la ligne d’installation

Tapez la ligne de votre système, telle quelle, puis appuyez sur **Entrée**.

Avec le fichier `.deb` :

```
sudo apt install ./sog-suite_*.deb
```

Avec le fichier `.rpm` :

```
sudo dnf install ./sog-suite-*.rpm
```

L’étoile remplace la fin du nom du fichier : vous n’avez pas à la recopier. S’il y a plusieurs fichiers `sog-suite`
dans le dossier, gardez-y seulement le plus récent avant de taper la ligne.

Puis répondez à ce que votre système demande :

- **Votre mot de passe**, celui de votre session. Tapez-le et appuyez sur **Entrée**. Rien ne s’affiche pendant que vous le
  tapez : c’est normal.
- **La liste de ce qui va être installé.** Votre système montre la suite et, s’ils manquaient, Python, Git et **pip** (l’outil de
  Python qui installe des bibliothèques, que le paquet recommande), parfois avec d’autres paquets que pip recommande
  lui-même, puis demande s’il continue. Acceptez.

Si votre système est réglé pour ne pas installer les paquets recommandés, pip n’arrive pas avec la suite. Elle démarre
sans lui : il ne sert qu’à installer les bibliothèques en option, pour la lecture des PDF. Pour l’avoir, installez le paquet `python3-pip` de votre système.

Le paquet recommande de la même façon le **module de fenêtres de Python** : `python3-tk` avec le fichier `.deb`, `python3-tkinter` avec le fichier `.rpm`. Il arrive avec la suite comme pip, et sert à un seul bouton, « Choisir le dossier… », qui ouvre une fenêtre pour désigner un dossier. S’il manque, la suite démarre quand même : ce bouton est éteint, il dit pourquoi (« Fenêtre de choix indisponible : le Python de ce poste n’a pas son module de fenêtres. Écrivez le chemin dans le champ. »), et le champ à côté marche toujours. Pour avoir la fenêtre, installez ce paquet.

**Le paquet n’est pas signé**, et pour un fichier pris dans un dossier, votre système ne vérifie en général aucune signature et ne s’en plaindra sans doute pas. Une signature prouverait qui a fait le fichier ; ici, rien ne le prouve à votre place. Ne continuez que si vous avez pris le fichier à la page de téléchargement du projet.

**Installez par cette ligne, pas par un double-clic sur le fichier ni par `dpkg -i`.** D’après ce que nous avons vérifié, cette ligne contrôle d’abord que
votre système peut fournir Python 3.11 ou plus récent, et ne pose aucun fichier s’il ne le peut pas.

**Vous devez voir** les lignes défiler, puis la ligne qui attend revenir, sans message d’erreur. Une note en anglais disant que le téléchargement se fait sans bac à sable (« unsandboxed ») est normale pour un fichier pris dans votre dossier ; ce n’est pas une erreur.

**Si votre système refuse et nomme Python** : il ne propose aucun Python assez récent. Rien n’a été installé. Dites-nous quel système vous avez (comment nous le dire : en haut de cette page).

## Étape 4. Démarrer la suite depuis le menu

Ouvrez le menu de vos applications et cherchez « SOG ». Cliquez sur **SOG Pilote**.

Une fenêtre de terminal s’ouvre toute seule : le **lanceur**, le petit programme qui démarre la suite à votre place, y
écrit ce qu’il fait (en français). **Fermer cette fenêtre arrête la suite.** Vous pouvez la réduire. Autre façon de
l’arrêter, sans toucher à cette fenêtre : dans la suite, ouvrez **Réglages**, puis **Administration**, puis **Arrêter la
suite** ; cliquez sur le bouton **Arrêter la suite**, puis confirmez.

**Vous devez voir**, à la fin des lignes, « Suite servie sur http://127.0.0.1:8000/ » puis « Laissez cette fenêtre
ouverte pendant l’utilisation ». Votre navigateur s’ouvre tout seul sur une page de votre propre ordinateur.

Les deux autres lignes du menu ouvrent la même suite sur une autre application : **SOG Compagnie** (les missions, le
registre, la flotte) et **SOG Maintenance** (les données, les bases et les réglages de la suite sur ce poste). Si la
suite tourne déjà, elles ouvrent seulement leur page.

## La suite

Continuez avec l’**étape 7** de la [page Windows](installation.fr.md) : de la première page de la suite à votre premier
vol, c’est identique. La deuxième partie de cette page (voir vos cartes d’aérodromes, qui demande d’installer des
bibliothèques) n’est pas encore décrite pour une suite installée par un paquet : demandez-nous (comment nous le dire : en haut de cette page).

## Mettre à jour

Quand un paquet plus récent sera proposé : arrêtez la suite (étape 4), prenez le nouveau fichier, puis
refaites les étapes 2 et 3, avec la même ligne. Votre système remplace l’ancienne version par la nouvelle. Ce qui est à
vous n’est pas touché : il est dans votre dossier personnel, pas dans le paquet.

Pour vérifier, démarrez la suite, ouvrez **Réglages**, puis le groupe **À propos**. **Vous devez voir** une ligne qui dit
**Version**, suivie du numéro de la nouvelle version et de sa date.

**Un paquet ne peut pas refuser lui-même un fichier plus ancien.** Si vous donnez par erreur un paquet plus ancien que la
suite installée, votre système l’annonce comme un retour en arrière et demande s’il continue. Répondez non : tapez
**n**, puis appuyez sur **Entrée**.

- `apt` écrit « The following packages will be DOWNGRADED », puis demande « Do you want to continue? [Y/n] ».
- `dnf` écrit « Downgrading », puis demande « Is this ok [y/N]: ».

La lettre en majuscule est la réponse que prend le système si vous appuyez seulement sur Entrée : pour `apt`, ce serait
oui. Tapez donc bien **n**.

**N’ajoutez pas l’option `-y` à la ligne.** Avec elle, `dnf` revient à l’ancienne version sans rien demander.

*Essayé par une machine d’essai, sans personne devant l’écran, sur Ubuntu 24.04 et Fedora 44 seulement : le paquet
suivant a remplacé le précédent, et ce qui est à vous est resté inchangé. Ni `dpkg -i`, ni `rpm -U`, ni un centre
logiciel n’ont été essayés.*

## Retirer la suite

Arrêtez la suite (étape 4), ouvrez un terminal, tapez la ligne de votre système, puis appuyez sur
**Entrée**.

Avec `apt` :

```
sudo apt remove sog-suite
```

Avec `dnf` :

```
sudo dnf remove sog-suite
```

**Vous devez voir** les trois lignes « SOG » disparaître du menu de vos applications.

**Avec `dnf`, lisez la liste avant d’accepter** : `dnf` retire avec la suite ce que son installation avait apporté et que
rien d’autre ne demande, Python et Git compris s’ils n’étaient pas là avant elle. Si un programme dont vous vous servez
y figure, refusez.

**Avec `apt`**, cette ligne ne retire que la suite : ce que son installation avait apporté reste sur l’ordinateur.

**Ce qui est à vous reste**, dans les deux dossiers `~/.local/share/sog-suite` et `~/.cache/sog-suite` de votre
dossier personnel : retirer le paquet ne les efface jamais. Si vous réinstallez la suite, elle les retrouve. Pour tout
effacer, supprimez vous-même ces deux dossiers.
