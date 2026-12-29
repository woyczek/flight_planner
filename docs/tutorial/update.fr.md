# Mettre à jour la suite sous Windows, pas à pas

*[English version](update.en.md) · [Deutsch](update.de.md) · [Español](update.es.md)*

Cette page est pour vous si vous avez installé la suite depuis un fichier `.zip` (la page [Installer la suite sous Windows](installation.fr.md)) et qu’un fichier plus récent est sorti. Il ne vous faut **aucun compte** et vous **ne tapez aucune commande**. Chaque étape est une seule chose à faire. Après elle, la page dit ce que vous devez voir.

## Avant de commencer : une règle

**Mettez à jour le dossier que vous utilisez déjà. Ne repartez jamais d’un nouveau dossier.** La suite garde ce qui est à vous (vos clés, les appareils que vous avez appairés, votre identité, vos réglages) dans le dossier d’où vous l’avez lancée, et pas seulement dans son dossier `data/`. Un lanceur démarré depuis un autre dossier n’en retrouve rien : il démarre comme à une première installation, et il faudrait appairer vos appareils de nouveau.

**Si vous avez Git** et que la suite est un dossier Git, cette page ne vous est pas nécessaire : ouvrez **Réglages**, puis **Administration**, puis **Mise à jour de la suite**, choisissez le canal, cliquez sur **Vérifier**, puis sur **Mettre à jour**.

*Pas encore rejoué par un testeur : cette page est écrite d’après le code et la façon dont l’archive est faite. Si une fenêtre de Windows dit autre chose que ce qui est décrit, dites-nous ce qu’elle dit.*

## Étape 1. Fermer la fenêtre noire

Si la fenêtre noire du lanceur est ouverte, fermez-la (la **×** en haut à droite). **Fermer cette fenêtre noire arrête la suite**, et c’est ce qu’il faut ici : on ne peut pas remplacer des fichiers pendant que la suite s’en sert. Autre façon de l’arrêter, sans toucher à cette fenêtre : dans la suite, ouvrez **Réglages**, puis **Administration**, puis **Arrêter la suite** ; cliquez sur le bouton **Arrêter la suite**, puis confirmez. Si la fenêtre est encore là ensuite, fermez-la.

**Vous devez voir** la fenêtre noire disparaître. Votre navigateur peut garder la page de la suite ouverte : laissez-la.

## Étape 2. Télécharger le nouveau fichier

Ouvrez [la page de téléchargement du projet](https://github.com/woyczek/flight_planner/releases) : la version la plus récente est en haut de la page. Cliquez sur le fichier dont le nom commence par `xplane-web-suite-` et finit par `.zip`, comme à l’étape 1 de l’installation. Son nom contient le numéro de la nouvelle version. **Prenez ce fichier, pas les deux appelés « Source code ».**

**Vous devez voir** le fichier dans la liste des téléchargements de votre navigateur, le plus souvent dans le dossier **Téléchargements**.

## Étape 3. Le dézipper, dans un endroit qui ne sert qu’au passage

Dans **Téléchargements**, faites un **clic droit** sur le nouveau fichier zip, choisissez **Extraire tout…**, puis cliquez sur **Extraire**, comme à l’étape 2 de l’installation.

**Vous devez voir** un nouveau dossier, nommé d’après la nouvelle version (`xplane-web-suite-` suivi de son numéro), s’ouvrir tout seul, avec des fichiers et des dossiers dedans (ou un seul dossier du même nom : c’est normal, l’étape 4 dit quoi en faire). **Ce nouveau dossier ne sert qu’au passage.** Ne lancez pas la suite depuis lui : vous repartiriez d’un nouveau dossier, ce que la règle ci-dessus interdit.

## Étape 4. Copier tout ce qu’il contient par-dessus votre dossier de la suite

Dans le nouveau dossier, **vous devez voir le fichier `lancer` dans cette fenêtre.** Si vous ne voyez qu’un seul dossier, ouvrez-le : c’est dedans. Puis appuyez sur **Ctrl + A** (cela sélectionne tout), puis sur **Ctrl + C** (cela copie).

Ouvrez ensuite le dossier de votre suite, celui où vous double-cliquez sur `lancer` pour la démarrer (le dossier de l’étape 3 de l’installation, nommé d’après l’ancienne version). **Vous devez voir `lancer` ici aussi.** Cliquez dans un endroit vide, puis appuyez sur **Ctrl + V** (cela colle). Si vous ne voyez pas `lancer` ici mais un seul dossier, ouvrez-le d’abord.

Windows dira probablement que des fichiers **existent déjà**. Choisissez le choix qui **remplace** les fichiers de la destination. Ne choisissez pas celui qui les ignore : vous garderiez l’ancienne version sans le savoir.

**Laissez la copie aller jusqu’au bout.** Si elle s’arrête avant la fin (une fenêtre fermée, l’ordinateur mis en veille), recommencez l’étape 4 depuis le début, dans le même dossier : copier deux fois les mêmes fichiers ne fait aucun mal.

**Vous devez voir** la fenêtre de copie se terminer et disparaître, et votre dossier de la suite contenir toujours ses fichiers et ses dossiers.

*Pas encore rejoué par un testeur : nous n’avons pas relevé les mots exacts de la fenêtre de Windows sur chaque version.*

## Étape 5. Démarrer le lanceur, depuis votre propre dossier

Dans **votre dossier de la suite** (pas dans le nouveau), **double-cliquez** sur le fichier appelé `lancer`, comme à l’étape 3 de l’installation.

**Vous devez voir** la fenêtre noire avec ses lignes blanches, comme la première fois, puis votre navigateur ouvrir la suite.

## Étape 6. Vérifier la version

Dans la suite, ouvrez **Réglages**, puis le groupe **À propos**.

**Vous devez voir** une ligne qui dit **Version**, suivie du numéro de la nouvelle version et de sa date. C’est le numéro du nom du fichier de l’étape 2. Si vous voyez l’ancien numéro, les fichiers n’ont pas été remplacés : reprenez à l’étape 1, et à l’étape 4 choisissez le choix qui remplace.

Si une note dit **« Nouvelle version de l’appli prête »**, cliquez sur **Recharger**. Votre vol en cours et ce qui attend d’être écrit sont gardés.

## Ensuite

Vous pouvez supprimer le nouveau dossier et le fichier zip : vous n’en avez plus besoin. Vos données sont là où elles étaient.

## Sur Mac ou Linux

Suivez la page [Mettre à jour la suite sous Mac ou Linux](update.mac-linux.fr.md). Sur un Mac, **ne copiez PAS les dossiers par-dessus avec le Finder** : il ne réunit pas les dossiers, « Remplacer » efface le dossier de destination entier, avec ce qui est à vous dedans.
