# Installer la suite sous Windows, pas à pas

*[English version](installation.en.md) · [Mac et Linux](installation.mac-linux.fr.md)*

Cette page vous mène de rien à votre premier vol tracé sur la carte. Il ne vous faut **aucun compte**, **aucun mot de
passe**, et vous **ne tapez aucune commande** : au plus, vous appuyez sur la touche **Entrée**, parfois après une **lettre**, quand une fenêtre noire vous pose une question. Ces questions finissent par deux lettres entre crochets, comme `[O/n]` : **la lettre en capitale est la réponse que donne la touche Entrée seule**. Chaque étape est une seule chose à faire. Après elle, la page
dit ce que vous devez voir, et quoi faire si vous ne le voyez pas.

Certaines étapes font attendre. La page dit ce que vous verrez pendant l'attente. Elle ne donne aucune durée : le temps
dépend de votre ordinateur et de votre connexion à Internet, et personne ne l'a encore mesuré.

## Ce qu'il vous faut

- Un ordinateur sous **Windows 10 ou Windows 11**. (Sous Mac ou Linux, lisez plutôt
  [cette page](installation.mac-linux.fr.md).)
- Un **navigateur**. Un navigateur est le programme qui sert à visiter des sites web : Chrome, Edge, Firefox… La suite
  s'y ouvre. Testé avec Chrome et Edge.
- Une **connexion à Internet**.
- Vous pouvez vous arrêter après n'importe quelle étape et revenir plus tard, sauf au milieu d'une attente.

**Un seul compte à la fois.** L'application est faite pour un poste où un seul compte à la fois fait tourner la suite : tant qu'elle tourne, tout autre compte de la machine peut atteindre son adresse locale (127.0.0.1) et lire ou modifier ce qu'elle sert. Ce n'est pas une séparation entre comptes.

## Étape 1. Télécharger le fichier

Ouvrez [la page de téléchargement du projet](https://github.com/woyczek/flight_planner/releases) : la version la plus récente est en haut de
la page. Repérez-y le fichier dont le nom commence par `xplane-web-suite-` et finit par `.zip` (entre les deux, le numéro de
la version). Cliquez dessus. Votre
navigateur l'enregistre, le plus souvent dans le dossier **Téléchargements** (un dossier est un endroit où des fichiers
sont rangés ensemble).

Un fichier `.zip` est un dossier écrasé dans un seul fichier, comme des habits pressés dans un sac.

**Prenez ce fichier, pas les deux qui s'appellent « Source code ».** La page liste aussi « Source code (zip) » et
« Source code (tar.gz) » : ce ne sont pas la suite et elles ne démarreront pas.
Le bon fichier finit par `.zip`, sans rien après : les autres fichiers de la page (ceux qui finissent par `.sha256` ou
par `.txt`, et celui dont le nom commence par `dispos-module-`) ne vous servent pas. Si la liste des fichiers est repliée,
cliquez sur **Assets**.

**Vous devez voir** le fichier dans la liste des téléchargements de votre navigateur. Si votre navigateur demande s'il
faut le conserver, conservez-le. Si vous ne le trouvez pas : ouvrez l'**Explorateur de fichiers** (l'icône de dossier
dans la barre en bas de l'écran), puis **Téléchargements** dans la colonne de gauche.

## Étape 2. Dézipper le fichier

« Dézipper » veut dire sortir le dossier de son sac. Dans **Téléchargements**, faites un **clic droit** sur le fichier
zip (un clic avec le bouton droit de la souris), choisissez **Extraire tout…**, puis cliquez sur **Extraire**.

**Vous devez voir** un nouveau dossier nommé `xplane-web-suite-…` s'ouvrir tout seul, avec des fichiers et
des dossiers dedans. **Vous devez voir le fichier `lancer` dans cette fenêtre.** Si vous ne voyez qu'un seul dossier
(du même nom), ouvrez-le : c'est dedans.

Si vous ne voyez que le fichier zip et une fenêtre qui ressemble à un dossier mais s'appelle encore « Dossier
compressé », vous avez ouvert le sac sans rien en sortir : revenez en arrière et choisissez **Extraire tout…**.
Ne lancez rien depuis l'intérieur du sac : le lanceur de l'étape suivante ne trouverait pas ses autres fichiers.

## Étape 3. Démarrer le lanceur

Le **lanceur** est le petit programme qui démarre la suite à votre place. Dans le dossier que vous venez d'ouvrir,
repérez le fichier nommé `lancer` (Windows peut cacher sa fin `.cmd` ; son type dit « Script de commande Windows »).
**Double-cliquez** dessus (deux clics rapides avec le bouton gauche).

**Vous devez voir** soit une fenêtre noire avec du texte blanc (passez à l'étape 5), soit une fenêtre de Windows qui
pose une question (passez à l'étape 4).

Si rien ne se passe au bout de quelques secondes, double-cliquez une seule fois de plus : deux fenêtres noires se
gêneraient.

## Étape 4. Répondre à Windows, s'il pose une question

Votre fichier vient d'Internet : Windows peut donc demander si vous lui faites confiance. C'est Windows qui veille sur
vous. Le fichier est celui que vous avez téléchargé à l'étape 1.

- Si une fenêtre dit que Windows **a protégé votre ordinateur** : cliquez sur **Informations complémentaires**, puis
  sur **Exécuter quand même**.
- Si une fenêtre demande si vous voulez ouvrir ou exécuter ce fichier : cliquez sur **Ouvrir** ou **Exécuter**.
- Si aucune fenêtre ne demande rien, passez à l'étape 5.

Nous n'avons pas relevé les mots exacts sur chaque version de Windows. Si votre fenêtre dit autre chose, dites-nous ce
qu'elle dit.

## Étape 5. Répondre à la fenêtre noire, si elle pose une question

La fenêtre noire affiche des lignes de texte blanc : c'est le lanceur au travail. Dans deux cas, **elle s'arrête et vous
pose une question**, avant d'installer quoi que ce soit. Si elle n'en pose aucune, passez à l'étape 6. Voici quoi
répondre :

- **Python** (la question parle de Python et de winget) : appuyez sur **Entrée**. La suite en a besoin.
- **Lecture des PDF** (la question parle des cartes PDF) : appuyez sur **Entrée** si vous voulez voir les cartes
  d'aérodromes sur la Carte. Sinon, tapez **n**, puis appuyez sur Entrée.

Une fenêtre noire ne se clique pas : on lui répond au clavier. La question finit par `[O/n]` : la touche **Entrée** seule veut dire **oui**. Pour refuser, tapez **n**, puis appuyez sur Entrée. Pour lire d'abord ce qui serait installé et d'où cela viendrait, tapez **d**, puis appuyez sur Entrée : la fenêtre le dit, puis repose la question. Si vous ne répondez pas dans les deux minutes, rien n'est installé.

**Si votre ordinateur n'a pas Python.** La suite a besoin d'un programme appelé Python (c'est le langage dans lequel la suite est écrite). S'il manque, la fenêtre écrit « Python manque sur ce poste, ou est trop ancien : la suite en a besoin. », puis la question « L'installer maintenant avec winget (Microsoft) ? [O/n]  (d : details) ». Elle écrit la phrase et la question quatre fois, une par langue : lisez celles de votre langue. Si vous appuyez sur Entrée, Windows installe Python pour vous, pour votre compte seulement. La commande accepte alors pour vous les accords de Microsoft et du paquet : tapez **d** pour la lire avant de répondre.

**Pour la lecture des PDF.** Si les petits programmes qui lisent les fichiers PDF manquent, la fenêtre écrit « Il manque des bibliothèques Python pour lire les cartes PDF (VAC, procédures). » (une carte VAC est la carte d'approche à vue d'un aérodrome, un fichier PDF), puis pose la question « Les installer maintenant ? [O/n]   (d : détails) ». Si vous appuyez sur Entrée, elle dit ce qu'elle installe et d'où cela vient (PyPI, le magasin public des programmes Python), puis l'installe. Si vous répondez **n**, elle écrit « Rien n’est installé. Plus tard : lancez installer_bibliotheques. » ; si vous ne répondez pas, « Pas de réponse : rien n’est installé. ». Dans les deux cas, la proposition n'est pas refaite : la deuxième partie de cette page vous permet d'installer la lecture des PDF plus tard.

**Vous devez voir**, après votre réponse, des lignes qui défilent. Si la fenêtre se termine
par une erreur au lieu de continuer, recopiez ce qu'elle dit et dites-le-nous.

> **Si vous avez répondu non pour Python.** La fenêtre écrit « Rien n'a ete installe. », puis où prendre Python
> vous-même (python.org). Sur cette page, cliquez sur **Download Python**, ouvrez le fichier qui se télécharge,
> **cochez la case « Add python.exe to PATH »** en bas de la première fenêtre de son installateur, cliquez sur
> **Install Now**, puis reprenez à l'étape 3.

## Étape 6. Attendre, et laisser la fenêtre noire ouverte

Ne faites rien. Laissez défiler les lignes : elles sont écrites en français, et la page que vous allez utiliser suit
la langue de votre navigateur. Si Python vient d'être installé, beaucoup de lignes défilent pendant un moment : c'est
normal. Le lanceur ne demande aucun mot de passe.

**Fermer cette fenêtre noire arrête la suite.** Vous pouvez cliquer sur une autre fenêtre, ou réduire celle-ci (le
bouton « – » en haut à droite), mais ne la fermez pas pendant que vous utilisez la suite. Autre façon de l'arrêter, sans
toucher à cette fenêtre : dans la suite, ouvrez **Réglages**, puis **Administration**, puis **Arrêter la suite** ;
cliquez sur le bouton **Arrêter la suite**, puis confirmez.

**Vous devez voir**, à la fin des lignes, « Suite servie sur http://127.0.0.1:8000/ » puis « Laissez cette fenêtre
ouverte pendant l'utilisation ». La suite tourne.

## Étape 7. Trouver la première page

Votre navigateur s'ouvre tout seul sur une page de votre propre ordinateur, dont l'adresse commence par
`http://127.0.0.1:8000/frame/`. Rien ne sort de votre ordinateur pour l'afficher.

**Vous devez voir** une petite carte posée sur la page, qui dit « Bienvenue dans Pilote » et, en haut à droite, « Carte 1
sur 3 ». Elle a un menu « Langue » (celle de votre navigateur est déjà choisie), trois courtes phrases, et deux boutons :
**Passer** et **Suivant**. Pour changer de langue, choisissez-la dans le menu : la page se recharge dans cette langue, sur
la même carte. Quand la langue vous convient, cliquez sur **Suivant**.

![La première carte du premier démarrage : la langue, trois lignes, deux boutons](img/install_07_card1.fr.png)

Si aucun navigateur ne s'est ouvert : prenez l'adresse écrite après « Suite servie sur » dans la fenêtre noire, tapez-la
dans la barre en haut de votre navigateur et ajoutez `frame/` à la fin. Le nombre après les deux-points peut ne pas être
8000 : si un autre programme l'utilise déjà, le lanceur prend le numéro libre suivant (8001, 8002…) et l'écrit dans la
fenêtre noire.

Si vous cliquez sur **Passer**, la carte part et la page est libre : le bouton « ? » en haut de la page la rouvre plus
tard (« Revoir le tutoriel »).

## Étape 8. Donner votre trigramme

La carte « Votre trigramme » (« Carte 2 sur 3 ») apparaît. Un **trigramme** est le petit code de
trois lettres qui vous représente (le vôtre, ou celui qu'on vous a donné, par exemple `ABC`). Tapez-le dans le champ
« Trigramme », puis cliquez sur **Suivant**.

**Vous devez voir** sous le champ : « Trois lettres qui signent vos documents. Sans lui, ils restent sur cet appareil.
Vous pouvez le régler plus tard : ⚙ Réglages › Identité. » Vous n'avez pas encore de trigramme ? Laissez le champ vide et
cliquez sur **Suivant** : rien n'est perdu. Si la carte dit « Deux à cinq lettres ou chiffres. », ce que vous avez tapé
n'a pas la bonne forme : tapez-le de nouveau.

![La deuxième carte : le champ du trigramme, rempli avec ABC](img/install_08_card2.fr.png)

## Étape 9. Choisir votre terrain habituel, puis « Préparer un vol »

La carte « Votre terrain habituel » (« Carte 3 sur 3 ») dit : « Les aérodromes et une liste d'aéronefs sont déjà là, sans
compte : tapez un code ou un nom, choisissez dans la liste. » Dans le champ « Terrain habituel », tapez le **code OACI**
de l'aérodrome d'où vous partez le plus souvent (quatre lettres, par exemple `LFRN`), puis appuyez sur la touche **Tab** pour quitter le champ. Vous pouvez aussi taper son nom (`Rennes`), puis **cliquer sur la ligne** qui l'accompagne dans la liste.

**Vous devez voir** sous le champ le nom de l'aérodrome que vous avez choisi, puis une phrase qui dit ce qui se
passe : « Les données de … se téléchargent depuis …, puis se préparent en fond, sans compte. » Elle dit
où la suite va chercher les données de ce pays (ses aérodromes, ses espaces aériens, ses balises) : sur des sites
publics, sans compte. La préparation démarre toute seule, dès que le terrain est choisi : vous n'avez rien d'autre à lancer. Pour ce tutoriel,
donnez un terrain : c'est lui qui dit quel pays préparer.

![La troisième carte : le terrain LFRN choisi, avec la phrase sur les données de son pays](img/install_09_card3.fr.png)

Cliquez sur **Préparer un vol**. La carte part, et la page s'ouvre sur **Pilote › Carburant**.

Si la ligne sous le champ dit « Terrain inconnu : choisissez-le dans la liste. », ce que vous avez tapé n'est pas un
aérodrome de la liste : cliquez sur une des lignes proposées.

> **Point d'étape : la suite est ouverte.** Si vous vous arrêtez ici, rien n'est perdu : vous êtes sur la page
> « Carburant et niveau », prête à recevoir un vol.

## Étape 10. Choisir votre aéronef

**Vous n'avez rien à construire avant de préparer un vol.** Les aérodromes du monde, une liste d'aéronefs et des fiches
d'exemple sont livrés avec la suite, et le plan de carburant marche tout de suite. La **base aéronautique** (les espaces
aériens, les voies et les balises) se complète ensuite au fil de vos vols : plus vous utilisez la suite, plus elle est
complète.

En tête de la page Carburant, le bloc de la base aéronautique dit « Base aéronautique en construction… », avec un bouton
**Arrêter** : c'est la préparation que vous venez de lancer ; vous n'avez rien à faire, ne cliquez pas sur **Arrêter**.
Le bloc dit ensuite « Base aéronautique en construction : … pays sur … » (le premier nombre est celui des pays déjà
faits). La suite prépare les données de votre pays **en fond** : continuez, les étapes 10 à 15 n'ont pas besoin d'elle.

Si vous avez passé la carte 3, le bloc dit « Base aéronautique pas encore construite sur ce poste. » et propose
**Indiquer mon terrain habituel** : cliquez dessus, choisissez votre terrain, puis revenez ici. Si votre terrain est donné
mais que la préparation n'a pas pu partir, le bloc propose **Mettre à jour ma base** : cliquez dessus. S'il dit « La base
n’a pas été construite : pas de réseau. » ou « La mise à jour de la base n’a pas abouti. », c'est souvent faute de
connexion à Internet : cliquez sur **Réessayer** quand elle est revenue ; le reste de cette page se suit sans la base.

Sous « Vol », la ligne sous le champ **Aéronef** dit « Aucun aéronef : cherchez-le. » Cliquez dans le champ (il dit
« Fiche, immatriculation, indicatif ou type »), tapez `C172`, et cliquez sur la ligne « C172 — Cessna 172S Skyhawk SP ·
exemple ». C'est une **fiche d'exemple** : elle est livrée avec la suite, vous n'avez rien à télécharger ni à construire.

**Vous devez voir** la ligne « Aucun aéronef : cherchez-le. » remplacée par le mot « exemple » sous votre aéronef. La
liste propose aussi « C172 — Cessna 172 Skyhawk · type publié » : c'est une estimation, pas une fiche ; prenez la ligne
« exemple ». D'autres fiches d'exemple sont livrées avec la suite (un Airbus A319, un Robin DR400, un hélicoptère H145…).

![Le champ Aéronef avec la fiche d’exemple C172 choisie](img/install_10_aircraft.fr.png)

## Étape 11. Taper les deux aérodromes

Dans **Départ**, tapez les quatre lettres de l'aérodrome que vous quittez, par exemple `LFRN`. Dans **Arrivée**, tapez
celui où vous allez, par exemple `LFRS`.

**Vous devez voir** les deux champs garder vos lettres quand vous cliquez ailleurs. Si un aérodrome est inconnu de la
suite, l'étape suivante ne peut pas mesurer la route : vérifiez les lettres.

## Étape 12. Taper un niveau, puis cliquer sur « Suivant · Route »

Dans **Niveau (FL)**, tapez un niveau de vol : la hauteur à laquelle vous volez, en centaines de pieds. Pour un avion
léger, `060` est un bon premier essai. Cliquez ensuite sur **Suivant · Route**.

Si votre fenêtre est très large, les cinq parties du vol s'affichent sur une seule page et il n'y a pas de bouton
**Suivant** : remplissez-les de haut en bas, et sautez les clics sur « Suivant » des étapes 12 à 15.

**Vous devez voir** l'étape **Route** : un champ nommé « Route (points, voies, niveaux : LFBO/32L TOU UN460 NTS/F280
LFRN/28) », déjà rempli par la suite avec `LFRN LFRS` (dès que le départ et l'arrivée sont connus), et trois boutons
**grisés** : **Auto**, **Calculer A → B** et **Contrôler**. Ils sont éteints tant que la base aéronautique n'est pas
construite (le bloc en tête de page le dit) et s'allument seuls ensuite : ne cherchez pas à les cliquer. Une route calculée
se prend plus tard (voir « Pour aller plus loin »).

## Étape 13. Lire la route directe, puis cliquer sur « Suivant · Météo »

Il n'y a rien à taper. Sans route calculée, la suite compte le vol en ligne droite d'un aérodrome à l'autre : sous **Auto**,
la page dit « Sans base, le vol est compté en ligne droite de LFRN à LFRS. » C'est une route **directe**.

**Vous devez voir** sous le champ la ligne « 55 NM · route vraie 175° · d'après la route » (ces chiffres sont ceux de LFRN
vers LFRS ; les vôtres dépendent de vos aérodromes) et le pli **Points (2)**. Cliquez ensuite sur **Suivant · Météo**.

## Étape 14. Cocher la météo réelle, puis cliquer sur « Suivant · Résultat »

Sur l'étape **Météo**, avec votre connexion à Internet, cochez **Météo réelle : vent le long de la route** : les champs du
vent prennent le vent prévu à votre niveau. Cliquez ensuite sur **Suivant · Résultat**.

**Vous devez voir** les champs du vent remplis et, dessous, une ligne par aérodrome du trajet (son vent sur la piste, son
plafond, sa visibilité). Si rien ne se remplit, vous n'avez pas de connexion à Internet : tapez vous-même un vent dans les
champs, ou continuez. Sans connexion, la ligne de chaque aérodrome dit « pas de METAR ni de TAF ».

## Étape 15. Lire votre résultat, puis cliquer sur « Suivant · Départ »

L'étape **Résultat** est votre plan de carburant : le carburant à embarquer, la durée du vol, et l'endroit où commencer la
descente.

**Vous devez voir** un dessin (le carburant en trait plein et le temps en tirets, pour chaque niveau, un point vert marquant
le plus économique) et, en bas de l'écran, une barre avec le carburant au bloc, le carburant du trajet, la durée du vol et
l'endroit où commence la descente. Lisez-la, puis cliquez sur **Suivant · Départ**.

## Étape 16. Cliquer sur « Démarrer le vol »

La dernière étape donne un résumé sur une seule fiche. Cliquez sur **Démarrer le vol**.

**Vous devez voir la Carte s'ouvrir sur votre route directe.** Ce que la Carte montre autour dépend de la construction
des données de votre pays (étape 9), qui a pu finir ou non :

- **Si elle est finie** (le bloc dit « Base aéronautique à jour… »), la Carte montre les espaces aériens, les terrains et
  les balises : c'est votre première carte.
- **Si elle n'est pas finie**, la Carte ne montre que votre route. Son bloc de données dit « Base aéronautique en
  construction… » (ou « Base aéronautique pas encore construite sur ce poste. » si vous avez passé la carte 3) et, dessous : « La carte ne montre que la route. » Attendez la fin de la construction ; vous
  n'avez rien à refaire pour votre vol.

La première partie est finie ; la deuxième, plus bas, ajoute les cartes d'aérodromes, et « Pour aller plus loin » parle
des routes calculées.

## Deuxième partie : voir vos cartes d'aérodromes

Pour voir sur la Carte les **cartes** des aérodromes (la VAC, carte d'approche à vue, qui est un fichier PDF), la suite a
besoin des petits programmes qui lisent les PDF. Si vous avez accepté à l'étape 5, ils sont déjà là : passez à
l'étape 21. Sinon, cette partie les installe.

## Étape 17. Ouvrir le dossier de la suite et double-cliquer sur « installer_bibliotheques »

Dans l'**Explorateur de fichiers**, ouvrez le dossier de la suite (celui de l'étape 3), puis double-cliquez sur le fichier
**`installer_bibliotheques.cmd`**.

**Vous devez voir** une fenêtre noire s'ouvrir. Windows ne demande pas le mot de passe de l'administrateur. La fenêtre écrit où se trouve Python, puis pose une question : c'est l'étape 18. Si la fenêtre dit que
Python est introuvable, double-cliquez d'abord sur `lancer.cmd` (il propose de l'installer), puis revenez à cette étape.

## Étape 18. Répondre à la question : la touche Entrée

La fenêtre noire écrit « Il manque des bibliothèques Python pour lire les cartes PDF (VAC, procédures). », puis pose la question « Les installer maintenant ? [O/n]   (d : détails) » : la même qu'à l'étape 5. Cette question est **votre accord** pour le téléchargement : rien n'est téléchargé avant que vous disiez oui. Appuyez sur **Entrée**.

Pour lire d'abord la liste des paquets et d'où ils viennent, tapez **d**, puis appuyez sur Entrée : la fenêtre le dit, puis repose la question. Pour refuser, tapez **n**, puis appuyez sur Entrée.

**Vous devez voir**, quand vous avez appuyé sur Entrée, la ligne « Groupe « lecture des PDF » » suivie de la liste des paquets, une ligne disant que les paquets viennent de `https://pypi.org/simple` (PyPI, le magasin public des programmes Python), puis des lignes qui défilent.

## Étape 19. Attendre « prêt »

La fenêtre montre maintenant le travail de l'installateur, avec des lignes comme « Downloading… » puis « Successfully
installed… ». **Attendez que la fenêtre écrive que le groupe « lecture des PDF » est prêt.** Elle liste ensuite les
versions qu'elle voit.

Si, sous Python 3.11 ou 3.12, la fenêtre pose une **seconde question**, sur le groupe « OCR », elle ne sert pas à voir les cartes, et elle finit par `[o/N]` : appuyez sur **Entrée** seule, ce qui répond non.

**Vous devez voir** la ligne « Groupe « lecture des PDF » : prêt. », puis la phrase « Si le lanceur tourne déjà, fermez sa
fenêtre puis relancez-le (lancer.cmd sous Windows, lancer.command sous macOS) : il lit les versions au démarrage de la
page. » Ce que la fenêtre dit de l'OCR ne compte pas pour ce tutoriel. Si la fenêtre se termine plutôt par une erreur,
recopiez ce qu'elle dit et dites-le-nous.

## Étape 20. Appuyer sur une touche, puis relancer la suite

En bas de la fenêtre noire, « Appuyez sur une touche » : appuyez sur une touche, la fenêtre se ferme. Fermez maintenant la
**première** fenêtre noire, celle de la suite (celle que vous avez laissée ouverte depuis l'étape 6). Double-cliquez
ensuite de nouveau sur **`lancer.cmd`**.

**Vous devez voir** la suite s'ouvrir de nouveau dans votre navigateur, sur la page que vous aviez laissée.

## Étape 21. Ouvrir la carte de votre aérodrome de départ

Sur la Carte, dans le panneau de votre vol, trouvez **Cartes du vol**. Ouvrez le pli **Départ** : la carte VAC de
l'aérodrome est la première ligne. Cliquez sur son titre.

**Vous devez voir** la carte s'ouvrir dans un nouvel onglet de votre navigateur. Si le panneau dit « Cartes VAC pas
encore sur ce poste : ouvrez-en une, le lanceur la garde. », c'est ce que vous venez de faire : la suite garde la carte
pour la prochaine fois. Revenez à l'onglet de la suite.

S'il n'y a aucune ligne de cartes pour votre aérodrome, la suite n'a pas de carte pour lui : dites-nous lequel.

## Étape 22. Cliquer sur « Superposer »

Après un moment, le lanceur a lu la carte et trouvé où elle se pose sur la Terre. La ligne de la carte montre alors un
bouton **Superposer** (deux carrés, l'un sur l'autre). Cliquez dessus.

**Vous devez voir** la carte posée sur la carte du monde, au bon endroit, avec un curseur pour son opacité. Une carte
calée par la suite elle-même porte les mots « calage automatique, à vérifier » : vérifiez que la piste de la carte est sur
la piste de la Carte. **C'est votre carte sur la Carte.** Vous avez terminé.

![Une carte posée sur la Carte. Le dessin jaune est une carte d’exemple inventée : chez vous, ce sera la vraie carte de votre aérodrome.](img/install_22_laid.fr.png)

Si le bouton **Superposer** ne vient pas, la ligne en dit la raison avec des mots : suivez ce qu'elle dit.

## Pour aller plus loin

- **Des routes calculées** (une route qui suit les routes aériennes publiées, au lieu d'une ligne droite) : elles
  demandent des données de plus, que la suite ne prend pas seule. À la fin de la construction des données de votre
  pays, le bloc de la base (en tête de **Carburant**, et sur la **Carte**) les liste sous « Il reste à prendre à la
  main » : chaque ligne dit lesquelles et comment les prendre. Sans elles, les parties précédentes de cette page restent
  telles quelles.
- **Une fiche à la main pour un aéronef**, avec les chiffres de votre manuel de vol : elle se crée dans Maintenance ›
  Fiches, au niveau Courant (⚙ Réglages).
- **Des types d'aéronefs de plus**, pour un aéronef absent de la liste livrée : Maintenance › Données, groupe « Aéronefs »,
  au niveau Complet (⚙ Réglages). La suite télécharge alors leur description depuis ces sites, et eux seuls :
  doc8643.icao.int, cfapps.icao.int, learningzone.eurocontrol.int, www.wikidata.org, en.wikipedia.org, www.simbrief.com, airframedb.com, www.aviationfanatic.com.
  Elle se présente sous son vrai nom et n'envoie que le type d'aéronef cherché.
- **Les cartes en PDF** (cartes VAC et eAIP, plans au sol, procédures), **rattacher un dépôt**, **signaler un défaut**,
  **les sites que la suite contacte** et **couper la météo au démarrage** : le § 9 du fichier `INSTALL.md`, dans le dossier de la suite (en anglais).
- **Votre nom et votre langue** : la roue dentée en haut de la page (**Réglages**) contient votre trigramme et la langue
  (la suite suit votre navigateur) ; le bouton « ? » rouvre le tutoriel de la première page (« Revoir le tutoriel »).
- **Vous rejoignez une compagnie ?** Le lien « Vous rejoignez une compagnie ? Commencez ici » est sur la carte « Votre
  terrain habituel » de la première page et, tant que la base n'est pas là, sous le bloc de la base en tête de
  **Carburant**.
- **Vos prochains vols** : le bouton « ? » en haut de la page ouvre le manuel et les courts tutoriels, dont
  « Préparer un vol ».
