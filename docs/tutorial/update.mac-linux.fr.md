# Mettre à jour la suite sous Mac ou Linux

*[English version](update.mac-linux.en.md) · [Deutsch](update.mac-linux.de.md) · [Español](update.mac-linux.es.md) · [Windows](update.fr.md)*

> **Non confirmé.** Cette page est écrite d’après le code et la façon dont l’archive est faite : aucun testeur ne l’a
> encore suivie sur un Mac ou sous Linux. Si quelque chose diffère de ce qui est écrit ici, dites-nous ce que vous voyez. Pour nous le dire : dans la suite, ouvrez **Réglages**, groupe **À propos**, « Signaler un problème » ; si la suite ne démarre pas, allez sur la page du projet sur GitHub (celle de la page de téléchargement), ouvrez l’onglet **Issues**, puis cliquez sur **New issue** : il faut un compte GitHub pour cela. Ce que vous écrivez là est public : n’y mettez ni mot de passe, ni clé, ni chemin de votre dossier personnel.

Cette page est pour vous si vous avez installé la suite depuis un fichier `.zip` (la page
[Installer la suite sous Mac ou Linux](installation.mac-linux.fr.md)) et qu’un fichier plus récent est sorti. Il ne vous
faut **aucun compte**. Vous tapez **une seule ligne** dans un terminal, à l’étape 4. Sous Linux, si vous avez installé
la suite avec un paquet `.deb` ou `.rpm`, cette page n’est pas la vôtre : voyez « Mettre à jour » dans la page
[Installer la suite sous Linux avec un paquet](installation.linux.fr.md).

## Avant de commencer : deux règles

**Mettez à jour le dossier que vous utilisez déjà. Ne repartez jamais d’un nouveau dossier.** La suite garde ce qui est
à vous (vos clés, les appareils que vous avez appairés, votre identité, vos réglages) dans le dossier d’où vous l’avez
lancée, et pas seulement dans son dossier `data/`. Un lanceur démarré depuis un autre dossier n’en retrouve rien : il
démarre comme à une première installation, et il faudrait appairer vos appareils de nouveau.

**Sur un Mac, ne copiez jamais le nouveau dossier par-dessus l’ancien avec le Finder.** Le Finder ne réunit pas deux
dossiers : « Remplacer » efface le dossier de destination entier, avec ce qui est à vous dedans. L’étape 4 fait la
copie autrement.

**Si vous avez Git** et que la suite est un dossier Git, cette page ne vous est pas nécessaire : ouvrez **Réglages**, puis **Administration**, puis **Mise à jour de la suite**, choisissez le canal, cliquez sur **Vérifier**, puis sur
**Mettre à jour**.

## Étape 1. Fermer la fenêtre du Terminal

Si la fenêtre du Terminal où le lanceur écrit est ouverte, fermez-la. **Fermer cette fenêtre arrête la suite**, et c’est
ce qu’il faut ici : on ne remplace pas des fichiers pendant que la suite s’en sert. Autre façon de l’arrêter, sans
toucher à cette fenêtre : dans la suite, ouvrez **Réglages**, puis **Administration**, puis **Arrêter la suite** ;
cliquez sur le bouton **Arrêter la suite**, puis confirmez. Si la fenêtre est encore là ensuite, fermez-la.

**Vous devez voir** la fenêtre disparaître. Votre navigateur peut garder la page de la suite ouverte : laissez-la.

## Étape 2. Télécharger le nouveau fichier

Ouvrez [la page de téléchargement du projet](https://github.com/woyczek/flight_planner/releases) : la version la plus
récente est en haut de la page. Prenez le fichier dont le nom commence par `xplane-web-suite-` et finit par `.zip`,
comme à l’étape 1 de l’installation. **Prenez ce fichier, pas les deux appelés « Source code ».**

**Vous devez voir** le fichier dans la liste des téléchargements de votre navigateur, le plus souvent dans le dossier
**Téléchargements**.

## Étape 3. Le dézipper, dans un endroit qui ne sert qu’au passage

- **Mac** : double-cliquez sur le nouveau fichier zip dans **Téléchargements**.
- **Linux** : dans votre gestionnaire de fichiers, faites un clic droit sur le fichier zip et choisissez la ligne qui
  l’extrait (« Extraire ici » dans la plupart des gestionnaires).

**Vous devez voir** un nouveau dossier, nommé d’après la nouvelle version, avec des fichiers et des dossiers dedans (ou
un seul dossier du même nom : ouvrez-le, c’est dedans). Le bon dossier est celui où vous voyez le fichier `lancer.sh`.
**Ce nouveau dossier ne sert qu’au passage.** Ne lancez pas la suite depuis lui.

## Étape 4. Copier ce qu’il contient par-dessus votre dossier de la suite

Vous avez deux dossiers : le **nouveau** (celui de l’étape 3) et **le vôtre** (celui d’où vous démarrez la suite, nommé
d’après l’ancienne version). Dans les deux, vous devez voir le fichier `lancer.sh`.

**Mac.** Ouvrez l’application **Terminal** (dans **Applications**, dossier **Utilitaires**). Dans sa fenêtre :

1. tapez `ditto` puis une espace, sans appuyer sur Entrée ;
2. faites glisser le **nouveau** dossier depuis le Finder jusque dans la fenêtre du Terminal : son emplacement s’écrit
   tout seul ;
3. faites glisser **votre** dossier de la suite de la même façon ;
4. appuyez sur **Entrée**.

La ligne ressemble à ceci, avec vos deux emplacements à la place des mots :

```
ditto nouveau-dossier votre-dossier
```

`ditto` pose les nouveaux fichiers un par un dans votre dossier et remplace ceux qui portent le même nom. Il n’efface
rien d’autre : ce qui est à vous reste en place.

**Linux.** Ouvrez un terminal **dans le nouveau dossier** (« Ouvrir dans un terminal », comme à l’étape 3 de
l’installation). Tapez `cp -a . ` (un point entre deux espaces, et une espace à la fin), puis l’emplacement de **votre**
dossier de la suite (dans beaucoup de terminaux, vous pouvez le faire glisser depuis le gestionnaire de fichiers), puis
appuyez sur **Entrée**. La ligne ressemble à ceci :

```
cp -a . votre-dossier
```

**Respectez l’ordre : le nouveau d’abord, le vôtre ensuite.** Dans l’autre sens, vous copieriez l’ancienne version dans
le nouveau dossier : votre dossier n’a rien perdu, mais le nouveau n’est plus bon. Supprimez le nouveau dossier, refaites l’étape 3, puis l’étape 4 dans le bon ordre.

**Vous devez voir** la ligne qui attend revenir, sans aucun message. Si la copie s’arrête avant la fin, recommencez
l’étape 4 : copier deux fois les mêmes fichiers ne fait aucun mal.

## Étape 5. Démarrer le lanceur, depuis votre propre dossier

Dans **votre dossier de la suite** (pas dans le nouveau), démarrez le lanceur comme à l’étape 3 de l’installation :
double-clic sur `lancer.command` sur un Mac, `sh lancer.sh` dans un terminal sous Linux.

Sur un Mac, macOS peut de nouveau refuser le premier double-clic : le fichier `lancer.command` vient d’être remplacé par
un fichier venu d’Internet. Répondez comme à l’étape 4 de l’installation.

**Vous devez voir** les lignes du lanceur défiler, comme la première fois, puis votre navigateur ouvrir la suite.

## Étape 6. Vérifier la version

Dans la suite, ouvrez **Réglages**, puis le groupe **À propos**.

**Vous devez voir** une ligne qui dit **Version**, suivie du numéro de la nouvelle version et de sa date. C’est le
numéro du nom du fichier de l’étape 2. Si vous voyez l’ancien numéro, les fichiers n’ont pas été remplacés : reprenez à
l’étape 1, et à l’étape 4 vérifiez l’ordre des deux dossiers.

Si une note dit **« Nouvelle version de l’appli prête »**, cliquez sur **Recharger**. Votre vol en cours et ce qui
attend d’être écrit sont gardés.

## Ensuite

Vous pouvez supprimer le nouveau dossier et le fichier zip : vous n’en avez plus besoin. Vos données sont là où elles
étaient.
