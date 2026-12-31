# Installer la suite sous Windows avec l’installeur (.msi)

*[English version](installation.windows.en.md) · [Deutsch](installation.windows.de.md) · [Español](installation.windows.es.md) · [Windows, depuis le fichier .zip](installation.fr.md) · [Mac et Linux](installation.mac-linux.fr.md)*

> **Non confirmé.** L’installeur a été installé, démarré et retiré par des machines d’essai, sans personne devant l’écran, chez GitHub : un Windows 11 sur un processeur Arm, et un Windows Server 2025 sur un processeur Intel ou AMD, avec un compte administrateur. Aucun testeur n’a encore suivi cette page sur son propre ordinateur, personne n’a encore cliqué dans les fenêtres de l’installeur, et aucun Windows 11 sur un processeur Intel ou AMD n’a été essayé, ni aucun compte ordinaire sur ce processeur. Si quelque chose diffère de ce qui est écrit ici, dites-nous ce que vous voyez. Pour nous le dire : dans la suite, ouvrez **Réglages**, groupe **À propos**, « Signaler un problème » ; si la suite ne démarre pas, allez sur la page du projet sur GitHub (celle de la page de téléchargement), ouvrez l’onglet **Issues**, puis cliquez sur **New issue** : il faut un compte GitHub pour cela. Ce que vous écrivez là est public : n’y mettez ni mot de passe, ni clé, ni chemin de votre dossier personnel.

Un **installeur** est un fichier que Windows sait installer lui-même, comme il installe ses autres programmes. Vous ne
dézippez rien et vous ne tapez aucune commande : vous ouvrez le fichier, vous lisez une fenêtre, vous cliquez sur un
bouton, puis la suite apparaît dans le menu Démarrer.

## Ce que l’installeur installe, et où

- La suite, **pour votre compte seulement**, sans aucun droit d’administrateur, dans le dossier
  `AppData\Local\Programs\SOG Suite` de votre compte. Vous n’avez rien à y faire : la suite n’y écrit jamais.
- Trois entrées dans le menu Démarrer : **SOG Pilote**, **SOG Compagnie** et **SOG Maintenance**.
- **Ce qui est à vous** (vos données, vos réglages, vos clés) n’est pas dans ce dossier : la suite le range dans un
  autre dossier de votre compte, `AppData\Local\sog-suite`. Il y reste quand la suite est retirée.
- **Python n’est pas dans l’installeur.** La suite en a besoin (Python est le programme dans lequel elle est écrite),
  version 3.11 à 3.14. S’il manque, rien n’est téléchargé pendant l’installation : la question vous est posée au
  premier démarrage (étape 5).

**Un seul compte à la fois.** L’application est faite pour un poste où un seul compte à la fois fait tourner la suite : tant qu’elle tourne, tout autre compte de la machine peut atteindre son adresse locale (127.0.0.1) et lire ou modifier ce qu’elle sert. Ce n’est pas une séparation entre comptes.

**Si d’autres personnes ont un compte sur cet ordinateur.** Lors de l’essai, un autre compte ordinaire n’a pas pu retirer la suite installée pour le vôtre. Nous n’avons pas regardé ce que la liste des applications de Windows montre à un autre compte, ni essayé un compte administrateur. Par ailleurs, Windows note lui-même le chemin du dossier d’où vous avez ouvert l’installeur, et les autres comptes de l’ordinateur peuvent lire cette note ; ce chemin contient souvent le nom de votre compte Windows. Ouvrez l’installeur depuis un dossier de votre propre compte, jamais depuis un dossier que d’autres comptes peuvent modifier (étape 1).

**Vous utilisiez déjà la suite depuis un fichier `.zip` ?** La suite installée par l’installeur démarre vide, comme à
une première installation : elle ne reprend rien de votre dossier dézippé, et elle n’y touche pas. Votre dossier reste
utilisable tel qu’il est.

Les installeurs Windows et Linux contiennent un module compilé qui rend le calcul des routes plus rapide, pour les ordinateurs à processeur Intel ou AMD 64 bits. C’est un fichier compilé non signé : un antivirus peut le retenir. Sans lui, la suite calcule les mêmes routes, plus lentement. Sous macOS, les routes se calculent sans ce module.

## Ce qu’il vous faut

- Un ordinateur sous **Windows 11**. Seuls Windows 11 et Windows Server 2025 ont été essayés ; sous Windows 10, rien n’est prouvé.
- **Aucun mot de passe d’administrateur** : l’installeur n’en demande pas.
- Un **navigateur** : le programme qui sert à visiter des sites web. La suite s’y ouvre. Testé avec Chrome et Edge.
- Une **connexion à Internet** pour prendre le fichier, pour installer Python s’il manque, et ensuite pour les données
  que la suite télécharge au fil de vos vols. La suite elle-même démarre sans connexion.
- Aucun compte, aucun mot de passe pour la suite elle-même.

## Étape 1. Prendre le fichier, et le garder dans un dossier à vous

Prenez l’installeur à [la page de téléchargement du projet](https://github.com/woyczek/flight_planner/releases) : son nom commence par `sog-suite` et finit par `-windows.msi`. Ne le prenez nulle part ailleurs.

Windows note le chemin du dossier d’où l’installeur est ouvert, et les autres comptes de cet ordinateur peuvent lire
cette note (voir plus haut). Ce chemin contient souvent le nom de votre compte Windows : c’est le cas du dossier
**Téléchargements**. Ouvrez l’installeur depuis un dossier de votre propre compte, comme celui-là. Ne le mettez pas dans
un dossier que d’autres comptes peuvent modifier (le dossier que Windows partage entre tous les comptes, la racine d’un disque, un dossier partagé) :
l’installeur n’est pas signé, et quelqu’un d’autre pourrait y remplacer le fichier avant que vous l’ouvriez.

**Vous devez voir** le fichier dans un dossier de votre compte, le plus souvent **Téléchargements**.

*Capture à venir : le fichier de l’installeur dans son dossier.*

## Étape 2. Ouvrir le fichier, et lire ce que dit Windows

**Double-cliquez** sur le fichier (deux clics rapides avec le bouton gauche).

**L’installeur n’est pas signé.** Une signature prouverait qui a fait le fichier ; ici, rien ne le prouve à votre
place. Windows peut donc afficher un avertissement qui dit que l’**éditeur est inconnu**, et vous demander si vous
voulez continuer. Cet avertissement est juste : c’est Windows qui veille sur vous, et c’est vous qui décidez. Ne
continuez que si vous avez pris le fichier à la page de téléchargement du projet ; au moindre doute, refusez et
reprenez le fichier à cette page.

Le nom d’éditeur que l’installeur porte, « ASR – Aeronautics Software Resources », n’est pas une preuve non plus :
n’importe quel fichier peut porter ce nom.

Nous n’avons pas relevé les mots exacts de cet avertissement : personne n’a encore ouvert l’installeur à la main. Si
Windows dit autre chose, dites-nous ce qu’il dit (comment nous le dire : en haut de cette page).

**Vous devez voir**, après l’avertissement de Windows s’il y en a un, la fenêtre de l’installeur (étape 3).

*Capture à venir : l’avertissement de Windows sur l’éditeur inconnu.*

## Étape 3. Lire la fenêtre de l’installeur, puis cliquer sur « Installer »

Avant de copier quoi que ce soit, l’installeur ouvre **une** fenêtre qui dit ce qu’il va faire. Elle est écrite dans
la langue de votre compte Windows (français, anglais, allemand ou espagnol ; ce choix par Windows n’a pas encore été
vérifié, la fenêtre peut être en anglais). Vous y lisez :

- ce qui s’installe : « Ceci installe la suite SOG sur ce poste : le lanceur et les pages, avec trois entrées dans le
  menu Démarrer » ;
- où : « Elle s’installe pour votre compte seulement, sans aucun droit d’administrateur », avec le nom des deux
  dossiers ;
- si Windows connaît déjà un Python qui convient. S’il en connaît un : « Python : un Python 3.11 à 3.14 est enregistré
  sur ce poste. » S’il n’en connaît pas : « Rien n’est téléchargé maintenant. », et la question viendra au premier
  démarrage (étape 5) ;
- que le fichier n’est pas signé : « Cet installeur n’est pas signé : rien ne prouve d’où il vient, sinon l’endroit où
  vous l’avez pris. »

Cliquez sur **Installer**. Le bouton **Annuler** arrête tout : rien n’est alors modifié sur l’ordinateur.

**Vous devez voir** une fenêtre qui dit « Les fichiers de la suite sont copiés ou retirés. », puis la fenêtre de fin
(étape 4). Windows ne doit vous demander aucun mot de passe d’administrateur.

**Si la fenêtre dit** « Une version plus récente de SOG Suite est déjà installée pour ce compte. Rien n’est
modifié. » : vous avez déjà une suite plus récente que ce fichier. Il n’y a rien à faire.

*Capture à venir : la première fenêtre de l’installeur.*

## Étape 4. Cliquer sur « Terminer »

La fenêtre de fin dit « La suite est installée. », rappelle les trois entrées du menu Démarrer, comment arrêter la
suite et comment la retirer. Cliquez sur **Terminer**.

**Vous devez voir**, dans le menu Démarrer, en tapant « SOG », les trois entrées **SOG Pilote**, **SOG Compagnie** et
**SOG Maintenance**. Si la fenêtre de l’installeur était en anglais, elles s’appellent **SOG Pilot**, **SOG Company**
et **SOG Maintenance**.

**Si la fenêtre dit** « L’installation s’est arrêtée avant la fin. Ce qui avait été copié a été retiré : la suite
n’est pas installée. » : rien n’est resté sur l’ordinateur. Dites-nous ce que vous avez vu.

*Capture à venir : la fenêtre de fin, et les trois entrées dans le menu Démarrer.*

## Étape 5. Démarrer la suite depuis le menu Démarrer

Ouvrez le menu Démarrer, tapez « SOG », puis cliquez sur **SOG Pilote**.

Une fenêtre noire avec du texte blanc s’ouvre : le **lanceur**, le petit programme qui démarre la suite à votre place,
y écrit ce qu’il fait (en français, sauf la question sur Python, écrite dans les quatre langues à la fois : lisez celle de la vôtre). **Fermer cette fenêtre arrête la suite.** Vous pouvez la réduire. Autre façon de
l’arrêter, sans toucher à cette fenêtre : dans la suite, ouvrez **Réglages**, puis **Administration**, puis **Arrêter
la suite** ; cliquez sur le bouton **Arrêter la suite**, puis confirmez.

**Si la fenêtre noire pose une question**, elle la pose avant d’installer quoi que ce soit. On lui répond au clavier : la touche **Entrée** seule veut dire oui (c’est la lettre en capitale de `[O/n]`) ; **n** puis **Entrée** veut dire non ; **d** puis **Entrée** fait dire à la fenêtre ce qui serait installé et d’où, puis la question revient. Sans réponse dans les deux minutes, rien n’est installé.

- **Python manque** : la fenêtre écrit « Python manque sur ce poste, ou est trop ancien : la suite en a besoin. », puis « L'installer maintenant avec winget (Microsoft) ? [O/n]  (d : details) ». Si vous appuyez sur **Entrée**, Windows installe Python pour vous, pour votre compte seulement ; la commande accepte alors pour vous les accords de Microsoft et du paquet (tapez **d** pour la lire avant).
  Si vous répondez non, la fenêtre écrit « Rien n'a ete installe. » et dit où prendre Python
  vous-même (python.org ; cochez la case « Add python.exe to PATH » dans son installateur), puis recommencez cette
  étape.
- **Lecture des PDF** : l’étape 5 de la [page Windows](installation.fr.md) dit ce que la question propose et quoi
  répondre.

**Si votre Python est plus récent que la version 3.14**, la suite démarre quand même, et la fenêtre noire le dit
elle-même : « n'est pas encore pris en charge : la suite démarre, mais l'OCR des constructeurs de poste ne s'y installe
pas », après le numéro de votre version. L’OCR est la lecture du texte dans une image ; le reste de la suite fonctionne.

**Vous devez voir**, à la fin des lignes, « Suite servie sur http://127.0.0.1:8000/ » puis « Laissez cette fenêtre
ouverte pendant l’utilisation ». Votre navigateur s’ouvre tout seul sur une page de votre propre ordinateur.

Les deux autres entrées du menu ouvrent la même suite sur une autre application : **SOG Compagnie** (les missions, le
registre, la flotte) et **SOG Maintenance** (les données, les bases et les réglages de la suite sur ce poste).

*Capture à venir : la fenêtre noire du lanceur, à la fin de ses lignes.*

## La suite

Continuez avec l’**étape 7** de la [page Windows](installation.fr.md) : de la première page de la suite à votre premier
vol, c’est identique. La deuxième partie de cette page (voir vos cartes d’aérodromes, qui demande d’installer des
bibliothèques) n’est pas encore décrite pour une suite installée par l’installeur : demandez-nous (comment nous le
dire : en haut de cette page).

## Mettre à jour

Quand un installeur plus récent sera proposé : arrêtez la suite (étape 5), prenez le nouveau fichier, puis refaites les
étapes 1 à 4. Le nouvel installeur remplace l’ancienne version par la nouvelle. Ce qui est à vous n’est pas touché : il
est dans l’autre dossier de votre compte, pas dans celui de la suite.

Pour vérifier, démarrez la suite, ouvrez **Réglages**, puis le groupe **À propos**. **Vous devez voir** une ligne qui dit
**Version**, suivie du numéro de la nouvelle version et de sa date.

**Si vous ouvrez par erreur un installeur plus ancien** que la suite déjà installée, il refuse et ne change rien : l’étape 3
dit la phrase qu’il affiche.

*Essayé par la machine d’essai, sans personne devant l’écran : un installeur plus récent a remplacé l’ancien, ce qui est
à vous est resté inchangé et la suite a redémarré ; un installeur plus ancien a été refusé. La fenêtre que Windows
montre pendant le remplacement, et celle du refus, n’ont encore été vues par personne.*

## Retirer la suite

Arrêtez la suite (étape 5). Windows la range dans sa liste des applications, sous le
nom « SOG Suite » : c’est de là qu’elle se retire. Nous n’avons lu sur aucun écran le chemin exact qui mène à cette
liste, ni le mot du bouton : cette page les dira quand ils auront été lus.

**Vous devez voir** les trois entrées « SOG » disparaître du menu Démarrer, et le dossier de la suite disparaître.
Python, s’il a été installé pour la suite, reste : d’autres programmes peuvent s’en servir.

**Ce qui est à vous reste aussi**, dans le dossier `AppData\Local\sog-suite` de votre compte : retirer la suite ne
l’efface jamais. Si vous réinstallez la suite, elle le retrouve. Pour tout effacer, supprimez vous-même ce dossier.

*Pas encore essayé à la main : la machine d’essai retire la suite par une commande de Windows, sans passer par cette
liste.*
