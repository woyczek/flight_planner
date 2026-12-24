# Pilote — manuel

L’appli Pilote rassemble les outils de préparation et de suivi d’un vol : carburant et niveau, carte, compte rendu,
mes vols, passage au site de la compagnie. Elle marche sur un téléphone comme sur un ordinateur, avec ou sans réseau.

## Premier démarrage

- **Les verbes.** Sur un téléphone, la barre du bas donne cinq entrées : Préparer, Carte, Météo, CR, Vols. Touchez de
  nouveau un onglet déjà choisi quand il groupe plusieurs écrans : une petite liste s’ouvre au-dessus de lui (Préparer :
  Carburant et Fiches de performances). Sur un écran, chaque outil est un verbe de la colonne de gauche. L’adresse d’un outil
  (`#fuel`, `#report`…) suffit à y revenir. Les Réglages sont le bouton ⚙ de l’en-tête. Le nom de l’application, en haut à gauche, ouvre la liste
  des applications : Pilote, Compagnie (les missions de la compagnie) et, au niveau Complet, Maintenance (le même
  avion en rouge) ; un toucher y passe.
- **Voir la démo.** Sur la première carte du tutoriel, « Voir la démo » pose un vol d’exemple (de Toulouse à Bordeaux) comme vol en cours de cet appareil et ouvre Carburant dessus : le devis, la carte et le profil, sans compte ni réglage. Ce vol reste sur cet appareil : il n’est jamais envoyé, et un vol qui arrive du dépôt le remplace. « Nouveau vol » l’efface. Le tutoriel n’est pas terminé : il revient au prochain démarrage.
- **Votre identité.** Dans ⚙ Réglages, réglez votre trigramme et vos identifiants IVAO, VATSIM et SimBrief : les
  outils s’en servent pour préremplir.
- **Le niveau.** Toujours dans les Réglages, « Niveau » choisit ce que le menu montre : Découverte, Courant ou Complet.
  Un outil caché reste joignable par son adresse.
- **L’aide.** Chaque outil a, sous son contenu, un volet replié « Comment s’en servir » ; le bouton ? de l’en-tête (sur un téléphone
  comme sur un écran) ouvre ce manuel au chapitre de l’écran où vous êtes.
- **L’état, sur le bouton ⚙.** Dans l’en-tête, le bouton ⚙ affiche une pastille : verte quand quelque chose vous attend (un
  vol démarré, un compte rendu à écrire), orange (sur un téléphone) quand il faut y prêter attention : pas de trigramme,
  écritures en attente, conflits, erreur de synchronisation, hors ligne. Les Réglages s’ouvrent sur le bloc « État », qui dit
  le détail : le vol en cours (touchez pour aller à la Carte), les comptes rendus à écrire pour vos vols passés (touchez pour
  ouvrir le compte rendu prérempli), le trigramme manquant (touchez pour le régler), l’état des données (dernière
  synchronisation, écritures en attente, moyen d’échange utilisé), la base aéronautique tant qu’elle n’est pas prête, le
  lanceur, « Hors ligne » quand il n’y a pas de réseau, le nombre d’appels météo du jour (prévisions
  Open-Meteo, 10 000 permis par jour), la fin de cycle AIRAC quand la base aéronautique ou les procédures publiées sont
  en retard sur le cycle en vigueur, et, sur un téléphone, la source de la position pendant un vol. Sur
  un téléphone, l’en-tête se réduit au nom, au bouton ? et au bouton ⚙. Si le lanceur du poste disparaît pendant que la page est ouverte, une notification le dit une fois (« Lanceur injoignable »), puis « Le lanceur répond de nouveau. » à son retour.
- **Plein écran.** Sur la carte (outils à vue fixe), un bouton rond en bas de la colonne de boutons, sur la carte, masque
  l’en-tête et la barre du bas pour laisser toute la place à la carte ; le même bouton ou Échap reviennent.
- **Téléphone en paysage.** Tourné sur le côté, le téléphone range la barre du bas en un rail d’icônes à gauche (les mêmes
  cinq entrées ; un second appui sur Préparer ouvre ses outils à droite du rail), garde l’en-tête, pose le bloc de données de la
  carte en colonne à droite (touchez sa première ligne, ou tirez-la vers la gauche, pour l’élargir ou la rétrécir) et donne à la
  carte toute la hauteur restante. En plein écran, la colonne reste.

## Données et synchronisation

- **Position et trace du vol.** Avec l’usage « à plusieurs », la position réelle et la trace de votre vol en cours
  (un point par mille nautique ou par minute, à environ 100 m près) sont partagées avec le groupe et restent dans l’historique
  du dépôt ; elles ne partent jamais vers un service extérieur sans un geste de votre part.
- **Hors ligne d’abord.** Tout ce que vous faites est gardé sur l’appareil et marche sans réseau.
- **Seul sur cet appareil.** Sans échange coché dans les Réglages, rien ne part ailleurs : exportez de temps en temps
  la sauvegarde de l’appareil (un fichier), c’est la seule copie.
- **Plusieurs appareils, ou à plusieurs.** Cochez l’usage dans les Réglages et réglez l’accès (dépôt GitHub et jeton
  personnel, ou le lanceur d’un poste). Vos écritures partent ensemble à la synchronisation : au démarrage, toutes les
  10 minutes en ligne, ou par le bouton d’état en haut de l’écran.
- **Conflits.** Un fichier changé ici et ailleurs en même temps garde sa version la plus récente ; l’autre reste
  consultable (bouton d’état, puis « Conflits ») et peut être reprise ; « Vu » écarte un conflit de la liste et du compte, « Tout
  marquer comme vu » le fait pour tous d’un coup.
- **Le lanceur demande avant d’envoyer ce qui supprime.** Sur le poste du lanceur, un passage qui enverrait la **suppression** d’un fichier suivi, ou **plus de vingt fichiers changés à la main**, s’arrête et vous demande : une fenêtre liste les fichiers, avec « Envoyer » (ils partent chez tous les pilotes, suppressions comprises), « Remettre comme dans le dépôt » (les fichiers suivis reprennent leur état du dépôt ; un fichier nouveau n’est jamais supprimé) ou « Plus tard » (rien ne part, la liste n’est pas redemandée tant qu’elle ne change pas). Les ajouts et les modifications partent seuls, comme avant. Sous les trois boutons, « Tout jeter et reprendre le dépôt » remet tous les fichiers suivis comme dans le dépôt, après vous avoir montré ce qui serait perdu ; il ne supprime ni n’écrase jamais un fichier non suivi, et l’ancien état reste gardé dans le dépôt local du poste. Un appareil appairé n’a jamais la question : la réponse appartient au poste. « Remettre comme dans le dépôt » garde d’abord vos modifications dans le dépôt local du poste. Au geste « Synchroniser », la reconstruction d’une zone entière de la base aéronautique (plus de vingt fichiers) déclenche aussi la question.

## Signaler un problème ou une demande

Dans l’Aide, « Signaler un problème ou une demande » : choisissez une sorte (bug, régression, ergonomie, performance, demande), écrivez un titre et ce qui s’est passé (5 000 signes) ; l’écran d’où vous veniez, la taille, le design, la langue et la version sont notés tout seuls (jamais de donnée de vol ni de clé), décochables. Sur le poste de l’ergonome, le signalement est écrit tout de suite dans le fichier des signalements de la suite, avec jusqu’à trois captures d’écran (qui restent sur ce poste, rien n’est publié) ; sur un autre appareil, il part dans le dépôt de la compagnie avec le prochain envoi groupé, sans courriel. Sur un appareil sans lanceur (téléphone, site publié), jusqu’à trois photos ou captures se choisissent ou se collent (Ctrl+V ; la phrase qui le dit n’est pas montrée au tactile) : chacune se voit en vignette avec son « × » avant l’envoi, une quatrième n’est pas jointe et une notification le dit, et chaque photo est réduite sur l’appareil (1 600 px, position GPS retirée) avant de partir dans le dépôt, lisible par les pilotes de la compagnie. Quand le lanceur d’un poste ne répond pas ou est trop ancien, le bouton « Choisir des fichiers… » reste affiché, éteint, avec sa cause. Un toucher ou un clic sur la vignette d’une capture jointe, ou sur le poste de la photo d’un pilote, l’ouvre en grand (jamais au-delà de sa taille réelle) ; « × », Échap ou un toucher à côté la referme. « Mes signalements », sous le formulaire, est la liste : un seul champ de recherche (accents et majuscules indifférents, chaque mot comme début d’un mot ; les mots trouvés sont surlignés), puis, sur le poste de l’ergonome, les groupes Maintenant, Ensuite, Plus tard et À classer, sept lignes chacun (« Voir les n suivants » pour la suite) ; la recherche y montre aussi les fiches de la Roadmap qui correspondent, avec le nombre de signalements liés. Une ligne dit la sorte, le titre, l’état en mots, teinté quand il dit quelque chose (« Fiche SOG-nnnn » en bleu, « Fait · SOG-nnnn » en vert, « Refusé » en rouge ; « envoyé », « lu par l’ergonome » ou « Sans fiche » restent neutres ; sur le poste, un signalement « non envoyé » est en jaune : il part à la prochaine ouverture de cet écran ; un signalement d’un pilote à reprendre dit « à vérifier » en jaune), la date, l’écran et la priorité. Une ligne ouvre la fiche du signalement dans le même écran (« ← Mes signalements » ou le retour du navigateur ramènent à la liste, le brouillon du formulaire est gardé) : le contexte noté, le texte, la fiche liée (« Ouvrir dans la feuille de route ») et la réponse de l’ergonome ; sur le poste, la priorité — la gravité (Bloquant, Gênant, Mineur) et la fréquence (Toujours, Souvent, Rare), votre choix, dont découle le groupe : Maintenant = Bloquant, ou Gênant et Toujours ; Ensuite = Gênant et Souvent, ou Mineur et Toujours ; Plus tard = le reste — et les commentaires (5 000 signes, « Ajouter »). Un pilote voit les dix derniers signalements de cet appareil, leur état, la fiche liée et la réponse, sans priorité ni commentaire. Sans accès, le signalement reste sur l’appareil (« non envoyé ») et part au retour.
