<!-- Fichier produit par frame/help/build_help.py : ne pas le modifier, modifier les sources (modules/<id>/help/). -->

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
  lanceur, « Hors ligne » quand il n’y a pas de réseau, la part du quota météo de 24 h utilisée (prévisions
  Open-Meteo), la fin de cycle AIRAC quand la base aéronautique ou les procédures publiées sont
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

<!-- chapter: fuel -->
# Carburant et niveau

Préparer le carburant d’un vol et choisir son niveau : un aéronef, une route, un niveau, et le devis tombe — roulage,
délestage, réserve, carburant bloc, temps de vol et début de descente.

![Le devis de Carburant : le résultat à l’étape 4, avec le carburant bloc, le délestage, le temps et le début de descente](manual/img/fuel-quote.fr.png)

## Comment s’en servir

<a id="fuel-quote"></a>La préparation suit cinq étapes, dans l’ordre où on prépare un vol : **1 Vol, 2 Route, 3 Météo, 4 Résultat, 5 Départ**. Sur
un téléphone, la barre du haut montre une étape à la fois (touchez un numéro pour y aller, « Suivant » en bas de chaque
pas) ; sur un écran large, les cinq étapes sont les unes sous les autres. Tout se recalcule à chaque changement : corrigez
la route, la météo, le devis et le vent suivent, sans bouton à presser. Le résultat (carburant bloc, délestage, temps,
début de descente) reste visible en bas de l’écran à chaque étape, avec d’où vient le vent (« vent : METAR LFRS »,
« vent : prévision ICON FL060 », « vent saisi »). Sur un téléphone, cette barre tient en trois lignes : le contexte
(« FA50 · F-GXXX · Bloc · FL060→090→110→070 · vent ARPEGE FL060 » : l’aéronef du devis d’abord, « estimation du type » quand aucune fiche ne sert, et le toucher ouvre le choix de l’aéronef ; puis l’unité du carburant, « lb · lb/h » ; en entier si on touche la ligne), le carburant bloc, puis trois tuiles
« Délestage », « Temps » et « TOD » (début de descente). L’écran s’ouvre toujours sur l’onglet « Devis » ; les fiches
s’ouvrent par l’onglet « Fiches ». Un ✓ marque une étape remplie. Les niveaux s’écrivent partout de la même
façon : en FL à partir de 5 000 ft (FL060), en pieds en dessous (3 500 ft).

**La mission.** Un vol préparé depuis une mission affiche, en haut de l’écran, la puce « Mission <ID> » : elle ouvre la fiche de la mission par-dessus l’étape (les risques d’abord, puis le résumé, les objectifs, les équipes et les zones, chacune sur la carte), sans quitter l’étape ; la croix la referme.

**Points imposés par la mission.** Les rendez-vous, la cible et la source (écopage) d’une mission sont des points imposés de la route : dans la liste des points, ils sont marqués « imposé par la mission » et ne se montent, descendent ni retirent ; si le texte de la route en perd un, il y est remis à la sortie du champ. Les autres points (transit) sont les vôtres : ajoutez ou retirez librement les vôtres entre eux.

**Nouveau vol.** Le bouton « Nouveau vol », en haut de l’écran, efface le vol en préparation (départ, arrivée, route, procédures, niveau, OFP), après une question s’il contient déjà quelque chose ou s’il est démarré ; l’aéronef reste. Changer de terrain pour un autre à plus de 150 NM, ou changer le départ et l’arrivée, fait aussi un nouveau couple : la route, les procédures et l’OFP de l’ancien vol sont effacés, et l’écran le dit. Un terrain proche (une correction) remplace seulement l’ancien dans la route.

<a id="fuel-step-1"></a>**1 Vol.** L’aéronef vient en tête de l’étape : rien ne se calcule sans lui. Le départ, l’arrivée et le dégagement (codes OACI), la date du vol si vous voulez la prévision (TAF) plutôt
que l’observation, l’aéronef et le niveau de croisière (en FL) ; « Auto », à côté du niveau, prend celui qui brûle le moins de carburant sur la route parmi les niveaux de la règle semi-circulaire (jusqu’au plafond de la fiche), dit « auto » et le temps de vol sous le champ, et le suit quand la route, l’aéronef ou le vent changent — jusqu’à ce que vous saisissiez un niveau. Si « Auto » est éteint, la ligne sous le niveau dit pourquoi : sans fiche de l’aéronef (une estimation du type), « Créer la fiche » ouvre sa création ; si la fiche existe mais qu’il lui manque un champ (la vitesse vraie de croisière, le débit de croisière), la phrase nomme ce champ comme l’écran des fiches l’écrit et « Compléter la fiche » ouvre cette fiche sur lui. Le devis fait de même quand l’un d’eux manque. Aucune vitesse n’est inventée : sans vitesse vraie lue (fiche, table, catalogue, SimBrief, estimation), il n’y a ni devis ni temps de vol ; le plan de navigation garde les distances et les routes, ses temps « — », et le message OACI ne se copie pas tant que la vitesse manque. Sous chaque code, une ligne fixe donne le nom du terrain pour vérification (« LFPO — Paris-Orly » ; « inconnu » si le code ne correspond à rien). « ⇄ », entre le départ et l’arrivée, les inverse : c’est un nouveau couple de terrains, la route, les procédures et l’OFP de l’aller sont effacés. Dès deux caractères, un code, un début de nom, une ville ou un pays (« LFP », « orly », « stockholm », « suède », « usa »), le champ propose sept terrains au plus : ↑ ↓ pour choisir, Entrée pour valider, Échap pour fermer, ou un toucher ; la liste se ferme quand on quitte le champ, et taper le code en entier à la main marche toujours. Une hélistation se trouve aussi, par son code de liste (« LF418 ») ou son nom. Le nom peut se taper en entier (« toulouse ») : seul un code choisi ou tapé entre dans la route, et un champ quitté sans choix revient au terrain enregistré. La date du vol (saisie à l’heure locale de l’appareil) est une seule valeur, gardée dans le vol courant : la météo du devis (TAF des terrains, vents et températures en altitude) est lue à cette date, l’ETA de la Carte en part tant que le vol n’est pas démarré, et le curseur de Météo part d’elle ; vide, c’est maintenant. L’aéronef tient sur une ligne : l’aéronef retenu, son immatriculation, son indicatif et d’où il vient. Un nouveau vol reprend le dernier
aéronef choisi sur cet appareil ; sans choix, le devis attend. « Changer », juste après l’aéronef, ouvre la recherche (le dernier choisi en tête) : tapez une fiche, une immatriculation, un indicatif ou un type. Les résultats viennent dans
cet ordre : vos fiches de performances, les aéronefs de la compagnie (sa flotte, puis ceux connus par son journal),
les types publiés, et en dernier le code tapé tel quel. Un aéronef de la compagnie prend sa propre fiche s’il en a une,
sinon celle de son type, sinon une estimation du type — le devis le dit alors « approché ». L’immatriculation et
l’indicatif choisis suivent le vol jusqu’au compte rendu. La ligne « Croisière » dit d’où vient la consommation ; lue dans la table régime / débit de la fiche, elle dit les deux régimes et, quand la table a plusieurs altitudes, les deux courbes entre lesquelles le niveau est interpolé (« 2400 rpm entre 2300 et 2500 rpm, entre les courbes de 4000 et 8000 ft »). La table ne sert que si deux de ses lignes chiffrées encadrent le régime de croisière (ou si une ligne est à ce régime) : sinon, c’est le débit de croisière saisi dans la fiche qui compte, jamais la ligne la plus proche prolongée.

À côté de la date, l’horloge « +30 » pose le vol dans 30 min (arrondi aux 5 min ; chaque appui ajoute 30 min) et « Maintenant » revient à l’heure courante : la météo des terrains (le TAF s’il couvre cette heure) et les vents en altitude sont relus aussitôt.

<a id="fuel-theme"></a>**Famille et série.** Sous la date, « Famille » et « Série » disent ce que vous allez faire : un vol de fret, de passagers, d’essais, une mission SAR… Facultatives, elles sont remplies par la mission que vous préparez et ne proposent que les familles de votre compagnie (une compagnie commerciale : CAT · Transport aérien commercial). Le compte rendu les reprend et peut les changer : oubliées ici, elles se choisissent là.

<a id="fuel-step-2"></a>**2 Route.** Tapez la route dans le champ « Route » (Entrée la valide), Un tronçon direct se vole au compas : sa distance et son cap sont ceux de la loxodromie, la ligne droite de la carte. Quand un direct au compas dépasse de plus de 2 % le grand cercle (un long trajet en un seul tronçon), une ligne sous la route le dit : ajoutez des points intermédiaires, par exemple avec « Calculer A → B ». Chaque point de la liste peut recevoir un temps sur zone (⏱, en minutes) : le devis le compte, une ligne par point, au débit d’attente de la fiche (sinon à la croisière du niveau du point), et les heures des points suivants glissent d’autant. Préparé depuis une mission, le temps sur zone de ses points est repris ; une fourchette (« 5 à 40 min ») compte son maximum par défaut, et vous changez la valeur ; une durée que la mission écrit autrement est dite (« durée non lue »).
toujours visible : les points, les voies aériennes et les niveaux, comme dans un plan de vol (« LFBO/32L TOU UN460
NTS/F280 LFRN/28 »). Vous pouvez aussi y coller un plan de vol OACI ou la liste d’un OFP. Quand vous quittez le champ, la
route est remise au propre : en majuscules sur une ligne, sans DCT ni groupes vitesse-niveau, le départ et l’arrivée
aux bouts, un changement de niveau écrit « /F280 » après le point où il commence. Les voies aériennes restent écrites
(le devis suit les points). Les points inconnus restent à leur place et sont signalés juste dessous ; des coordonnées
s’écrivent à la façon OACI (« 4530N00030E »). La ligne suivante donne la distance et la route vraie, et d’où elles
viennent (la route, l’OFP SimBrief). Si la route ne se résout pas, « Saisir à la main » ouvre les deux champs. Avec
votre identifiant SimBrief réglé (⚙), « Dernier OFP SimBrief » reprend d’un coup la route, le niveau, le vent moyen et
l’aéronef de votre dernier plan.

<a id="fuel-fpl"></a>**Copier pour Eurocontrol.** À l’étape Route, « Copier pour Eurocontrol » copie le plan de vol du vol au format OACI, prêt à coller dans la validation d’Eurocontrol ; rien ne part sur le réseau, vous collez vous-même. Le pli « Plan de vol OACI (relecture) » le montre : la route y est convertie (sans les terrains, « DCT » entre deux points hors voie, « 54/50 » écrit « 54N050W », un groupe vitesse-niveau en tête et à chaque changement de niveau, jamais deux fois le même, son niveau de dix en dix (« F205 » écrit « F200 », et le pli le dit) ; une STAR suit son point d’entrée sans « DCT » ; jamais de tiret : un tronçon que la source nomme de deux voies jointes par un tiret, le même tracé, s’écrit sous le premier indicatif, et le pli le dit). Le texte sert à contrôler la route : l’identifiant est neutre par défaut (« CHECK01 », un champ le change, gardé le temps de la page seulement) et l’équipement est supposé (SDGRWY/S, PBN/B2D2, sans liaison de données : une erreur CPDLC peut rester). Le départ est l’heure du vol, sinon maintenant arrondi aux cinq minutes suivantes, dit. Aucune SID ni STAR n’est inventée : sans procédure, le pli dit que le raccord direct est jugé par Eurocontrol ; les routes NAT, les voies nord-américaines et les points de l’Atlantique Nord sont dits non contrôlés par Eurocontrol. Un message dont la forme échoue (terrain, niveau, vitesse, route vide, élément de route hors de la forme OACI, nommé…) n’est pas copié, et le pli dit pourquoi. L’immatriculation de la fiche de l’aéronef est écrite en case 18 (REG/) : Eurocontrol l’exige ; quand la fiche n’en donne pas, une immatriculation neutre (CHECK01) est écrite et le pli le dit. Une hélistation sans indicateur OACI (« LF418 ») s’écrit ZZZZ, et son lieu (position et nom donnés par la base) va en case 18 : DEP/, DEST/ ou ALTN/. Sur une route océanique, la radio HF est exigée et l’équipement supposé ne la comprend pas : la notification de la copie le dit, rien n’est inventé. Le champ « Traitement spécial (STS/) » du pli choisit un seul motif parmi ceux du Doc 4444 (chaque choix dit son code et un sens court, le sens complet étant dit sous le champ ; « Aucun » par défaut, rien n’est prérempli, même pour une mission sanitaire) : il est gardé avec le vol, écrit STS/ en tête de la case 18, et « Nouveau vol » le vide.

<a id="fuel-networks"></a>**Déposer sur IVAO ou VATSIM.** À l’étape Départ, sous « Démarrer », « Déposer sur IVAO ↗ » et « Déposer sur VATSIM ↗ » ouvrent la page de dépôt du réseau dans un nouvel onglet, le plan de vol prérempli (avec votre identifiant de ce réseau dans ⚙ Réglages › Identité) ; vous vous y connectez et validez vous-même : rien n’est déposé sans vous. Pour VATSIM, le plan est aussi copié : collez-le si la page ne l’a pas repris ; trop long pour l’adresse, la page s’ouvre vide et le plan reste copié. Un champ refusé par le contrôle éteint le bouton de VATSIM, avec sa cause ; une route périmée part telle quelle, et la ligne sous le bouton le dit.

**Calculer et contrôler la route.** Sur un poste dont le lanceur offre le calcul de route, deux boutons s’ajoutent sous le champ (si le lanceur s’est arrêté depuis, l’appui le dit, « Disponible avec le lanceur du poste (il ne répond pas) », avec « Réessayer ») : « Calculer A → B » propose des itinéraires d’un terrain à l’autre (les points que vous avez tapés sont des passages imposés), avec leur longueur, le FL tenu et le nombre d’écarts aux règles ; un appui sur un itinéraire le montre (surligné ici et sur la Carte, son détail déplié) sans le prendre ; « Choisir » écrit sa route, sa SID et sa STAR. « Contrôler » analyse la route tapée telle quelle : les segments fautifs passent en rouge dans la liste des points avec leur raison (RAD, FRA, plancher, plafond…), et leur nombre s’affiche dans la barre de résultat ; « N écarts aux règles » se déplie en une ligne par écart : le segment, la règle (l’identifiant RAD ou FRA) et la phrase du moteur. Un itinéraire dont le contrôle est incomplet faute de données est marqué « contrôle incomplet » : il n’est ni validé ni en écart. Chaque itinéraire dit aussi sa part contrôlée : « contrôlé 22 % · incomplet 65 % · repli 14 % » (« repli » : un tronçon que le moteur a relié sans pouvoir le contrôler), et un pli liste ses tronçons par couche (SID, FRA, voies, STAR). Quand aucun itinéraire ne peut être calculé, les pistes que le moteur a trouvées viennent à part, sous « Propositions non validées » : jamais dites contrôlées, à vérifier si vous en prenez une. La liste s’ouvre alors sur « Pas de route calculée » et la raison donnée par le moteur ; chaque proposition dit sa part contrôlée et se prend par « Prendre cette proposition ». Chaque tronçon dit sa nature avec le trait de la Carte : voie (trait plein), DCT (tirets), FRA (pointillé), SID, STAR, approche ; « Légende », sous la liste, les montre toutes. Les itinéraires se dessinent sur la Carte : à côté du Carburant sur un grand écran, ou par « Sur la carte » ; toucher un tracé le montre aussi, la liste reste. Votre saisie n’est jamais remplacée sans « Choisir ». Sans RAD importé sur le poste, un lien mène à sa ligne dans Données pour l’importer. C’est un précontrôle de simulation, pas une validation IFPS. « Choisir » prend l’itinéraire et modifie la route : les autres propositions disparaissent aussitôt, ici et sur la carte, et une ligne dit l’itinéraire pris. Dès l’appui, les deux boutons sont occupés et « Calcul en cours… » compte les secondes au-delà de deux ; un second appui ne relance rien. Un calcul de plus de 3 s le dit sous la liste, avec sa plus grande part (« Calculé en 7,4 s — dont 6,8 s chez le lanceur ») et « Copier le diagnostic » : les durées, en millisecondes, à joindre à un signalement. Sans niveau dans le vol, le moteur calcule à son niveau par défaut : une ligne le dit en tête de la route (« Niveau non donné : route calculée à FL180 par défaut ») avec « Donner le niveau », qui mène au champ Niveau de l’étape Vol ; le FL de la ligne de route est alors marqué « par défaut ». Le calcul se fait au niveau du vol, sinon à celui du devis ; un vol sans niveau prend celui que le calcul a pris (le niveau de référence de la fiche de l’avion, sinon FL180 par défaut), écrit dans le vol — le champ Niveau de l’étape Vol le montre — et dit, pour que le devis et le plan de vol prennent le niveau de la route. Un itinéraire pris garde le texte du moteur tel quel. Seuls les points que vous tapez (ou ajoutez à la main) et ceux que la mission verrouille sont des passages imposés au calcul : une route déjà dans le champ ou un itinéraire pris n’en impose aucun. Une ligne sous les boutons les nomme ; effacez-les du champ pour laisser le calcul libre. Le calcul et le contrôle reçoivent les vitesses de votre aéronef, tirées du devis : la TAS de croisière, et les varios moyens de montée jusqu’au niveau et de descente depuis lui ; ce sont eux qui disent à quel moment le niveau est atteint, donc quelles voies et quelles règles de niveau s’appliquent. Sans performance connue pour l’aéronef, la ligne « Vitesses par défaut du moteur » le dit : ses niveaux sont alors jugés comme ceux d’un avion rapide.

**La route de tête d’abord.** « Calculer » montre d’abord la route de tête (quelques secondes), avec « Variantes en recherche… » ; les variantes s’ajoutent dessous quand le poste les a trouvées, la route de tête ne bouge pas. Si la recherche échoue ou s’arrête, la route de tête reste et la ligne le dit ; « Pas d’autre variante trouvée » quand il n’y en a pas. Changer le départ, l’arrivée, le niveau ou les points pendant la recherche l’arrête et relance le calcul. Un résultat déjà calculé sur ce poste revient tout de suite : « Du cache, calculé à 14:32Z » (et « Variantes du cache » pour les variantes). Sans le lanceur du poste (le site publié), l’étape le dit : « Le calcul d’itinéraire demande le lanceur du poste. »

**Les propositions restent.** Les itinéraires proposés par « Calculer A → B », et celui dont le détail est ouvert, restent là quand vous passez à la Carte, changez d’écran ou rechargez la page, sans nouveau calcul ; leur heure est dite (« Calculé à 14:32Z »). Ils partent quand vous prenez un itinéraire, touchez « Fermer les propositions », lancez un nouveau calcul ou changez de départ, d’arrivée ou d’aéronef. Quand la base aéronautique a changé depuis, le lendemain pour une route par les NAT, ou au changement de cycle AIRAC, ils se disent « périmés » avec la cause qui a joué (« Périmé (calculé à 14:32Z) : nouvel AIRAC »), et « Recalculer » là où le moteur de route du lanceur répond, sans disparaître. Si le cycle en vigueur n’est pas encore publié, recalculer rendrait le même résultat : ils disent « Base d’un cycle passé : le cycle en vigueur n’est pas encore publié. », sans « Recalculer ». Le texte d’un itinéraire est celui du lanceur, voie par voie, y compris un nom de voie composé comme les routes nord-américaines (« LUGEN N12A-N34B NEPIX ») ; « Choisir » l’écrit tel quel dans le vol.

**Points NAT.** Un point des routes de l’Atlantique nord s’écrit comme dans le message du jour : « 51/20 » (51° N 020° W), « 5030/30 » (50° 30' N 030° W) ; il est lu comme une coordonnée et gardé tel qu’écrit. Hors de l’Atlantique nord, la barre garde son sens habituel (un point et son niveau ou sa piste). Un itinéraire proposé qui emprunte les routes NAT le dit sous sa part contrôlée (« via NAT A »), et en ambre « périmée : routes NAT du 13/11 » quand le calcul a pris les routes d’un autre jour : recalculez avec le message du jour. Quand le départ et l’arrivée sont de part et d’autre de l’Atlantique nord, une ligne au-dessus de « Calculer A → B » dit l’état des routes NAT (« Routes NAT du 14/11, valides jusqu’à 19:00Z », ou « pas lues aujourd’hui ») ; sur le poste, « Lire les routes NAT du jour » les fait lire par le lanceur : la ligne dit la lecture pendant qu’elle se fait, puis les routes lues, ou ce qui l’a empêchée (le poste occupé, un nouvel essai possible à une heure dite après un échec, un message sans routes plus récentes). Routes lues, la ligne dit les sens présents et leur fenêtre (« Routes NAT du 17/11 : vers l’ouest 11 h 30 – 19 h 00 Z ; aucune vers l’est ») et, sur le poste, « Relire les routes NAT » reste toujours là : la relecture dit ce qu’elle a apporté (« Relu à 14 h 05 Z : 8 routes ajoutées vers l’est. » ou « message du 17/11 inchangé »), une minute au moins entre deux relectures réussies (dit) ; jamais depuis un téléphone appairé. La ligne dit aussi l’heure de la dernière lecture, et à l’ouverture de l’écran les routes lues il y a plus d’une heure sont relues. Dès que des routes plus récentes sont lues, un itinéraire proposé par des routes NAT d’un message plus ancien (périmées, ou qui commencent avant le message lu) est retiré, avec « Recalculer » ; une route vers l’est de la nuit, valide le lendemain, est du message lu et reste. Dans le champ Route, le nom d’une route NAT entre deux points (« NATG ») et le nom de la SID ou de la STAR choisie dans Procédures (« PARCH4 ») sont gardés tels qu’écrits : jamais « inconnus ». Les points que le moteur a placés pour un itinéraire pris sont connus du champ, même quand la base lue par la page ne les a pas. Quand les routes NAT du jour sont lues et qu’une route écrite dans le champ n’y figure pas, une ligne le dit calmement (« Route NAT G : absente des routes du 16/11 »). Sans le lanceur (le site publié, un téléphone), la ligne dit la date de la copie publiée depuis le poste, sans geste : elle se rafraîchit depuis le poste.

**Traversée par une route NAT.** Une route NAT écrite entre son entrée et sa sortie (« MALOT NATG 54/50 ») suit, sur la Carte et dans la distance et le devis, les points de la route G du jour lue, entre ces deux points. Quand les routes du jour ne sont pas lues, ou que l’entrée ou la sortie n’est pas sur la route du jour, la traversée reste tracée en direct et une ligne le dit (« Route NAT G : routes du jour non lues, traversée tracée en direct »). Pour un vol qui traverse l’océan (un bout à l’ouest de 35° W, l’autre à l’est de 15° W), la recherche de « Calculer A → B » peut prendre jusqu’à 20 secondes : la ligne d’attente le dit. Une voie écrite que la base ne relie pas (une voie d’une zone non construite, par exemple) reste un tronçon direct, dit par une ligne fixe sous la route : « Voie N260B-N271B : non reliée dans la base, tronçon tracé en direct ». Pour ce vol, l’itinéraire calculé dit sous sa route d’où vient chacune de ses sections : « DOGAL–54/50 : publiée, route NAT E du 16/11 » pour la traversée prise telle que publiée, « EIDW–DOGAL : calculée » pour une section cherchée par le moteur. Quand aucune route NAT du jour ne convient, le moteur crée une route libre entre l’entrée et la sortie : la ligne dit « DOGAL–54/50 : route libre, créée », puis, dans un pli fermé (« 6 routes NAT du jour écartées »), chaque route NAT écartée et pourquoi ; sans heure de départ, une ligne dit « Heure de départ non donnée : validité horaire des routes NAT non vérifiée ». Une ligne en tête de la route, sans pli, dit alors pourquoi, d’après les routes NAT du sens du vol : l’heure (« Route libre : aucune route NAT valable à l’entrée de l’océan vers 09 h 21 Z (routes vers l’ouest : 11 h 30 – 19 h 00 Z) »), le niveau, ou les deux avec leur nombre ; pour un vol sans heure, elle finit par l’heure de départ prise, « Départ pris à 07 h 57 Z (maintenant). » Quand le niveau est en cause et qu’une route NAT écartée pour le niveau passe dans sa fenêtre horaire, « Recalculer à FL340 » (le niveau offert le plus proche de celui du calcul) change le niveau du vol et relance le calcul ; sinon, pas de bouton. Sous « Calculé à … », une ligne grise dit ce que le contrôle de simulation a vérifié et ce qu’il n’a pas vérifié (« Contrôle de simulation : 412 conditions RAD vérifiées, 37 non vérifiées, 2 espaces inconnus — ce n’est pas une validation ») et chaque itinéraire dit « 0 écart contrôlé » ; le pli « Ce que le contrôle ne couvre pas » liste, à son ouverture, les espaces inconnus de la base et les conditions laissées à examiner. Une route écartée pour l’heure à moins d’une heure près le dit, avec l’heure de départ limite (« à 9 min près : partir au plus tôt à 07 h 31 Z »). Les routes NAT sont jugées à leur passage au 30° ouest, comme le dit leur message : la ligne de route libre le dit alors (« au 30° ouest vers 13 h 10 Z »).

Le bouton « Auto » à côté du champ « Route » inscrit les voies aériennes entre les points : pour chaque paire de points
nommés qui se suivent sans voie entre eux, il cherche le plus court chemin sur les voies de la base publiée, ouvertes au
niveau prévu (plancher et plafond de chaque tronçon, à 100 ft près ; sans niveau prévu, 6 500 ft, et une notification le
dit), avec une entrée et une sortie directes à 60 NM au plus et sans détour de plus de 40 %. Le texte devient « LFRS
TSA01 UT460 TSA05 LFML » ; les points intermédiaires de la voie, que le texte n’écrit pas, sont gardés dans les points
(la distance, la carte et le profil les suivent). Une notification donne le résultat (« 3 voies inscrites, 254 NM »)
ou « aucune voie utile entre X et Y ». Limites : les voies sont prises dans les deux sens (la base ne donne pas encore le
sens unique), sans restriction fine de niveau ni SID / STAR ; la route reste à vérifier. « Auto » repart toujours des points posés — le départ, la sortie de la SID choisie, les points que vous avez tapés, l’entrée de la STAR, l’arrivée — et remplace ce qu’un « Auto » précédent avait écrit : deux « Auto » de suite donnent le même texte, jamais une route qui s’allonge en boucle. Un tronçon qui repasserait par un point, ou qui rallongerait trop l’ensemble, reste direct, et la notification dit pourquoi (« pas de voie près de LACOU », « détour de plus de 40 % »). Quand le nom de la SID est dans le texte, sa sortie s’écrit après lui (« LFBO LACOU7B LACOU … ») et le tronçon de la sortie au premier point est routé. Une voie que vous tapez entre deux points (« GILUX A3 MOTAL ») est toujours lue comme une voie, jamais comme un point du même nom pris ailleurs ; elle n’est suivie que si elle relie vraiment ces deux points, sinon le tronçon reste direct et une ligne le dit (« A3 ne relie pas GILUX à MOTAL : tronçon direct »). Le texte de la route suit vos procédures, en forme OACI : le nom de la SID puis sa sortie après le départ, l’entrée puis le nom de la STAR avant l’arrivée, « DCT » entre deux points sans voie (« LFRS NTS1A NT102 DCT LUGEN … MEN01 MEN1A LFML ») ; l’approche n’y figure jamais. Quand la sortie de la SID n’est pas sur votre route, une ligne dit la jonction par un direct (« NTS1A sort à NT102 : NT102 DCT LUGEN »). Dans l’autre sens, le texte se relit : taper le nom d’une SID du départ ou d’une STAR de l’arrivée la choisit, l’effacer retire le choix. Dans la liste « Points (N) », chaque procédure choisie est une seule ligne repliée, dans sa couleur de la carte (« SID NTS1A · 2 points », « STAR MEN1A via NEPIX · 4 points ») : ses repères s’affichent quand vous la touchez, jamais au rang des points que vous avez tapés ; le nombre compte vos points et ces lignes. Quand une voie relie bien deux points mais n’est pas ouverte au niveau du tronçon, la ligne la nomme avec sa plage ouverte, pour que vous décidiez (« A34 relie LACOU à LMG, fermée au FL260 (ouverte de 6 500 ft au FL195) : tronçon direct ») ; « Auto » ne la suit jamais quand même. En tapant dans le champ, dès deux caractères du mot sous le curseur, une liste propose (sept au plus) les SID du départ et les STAR de l’arrivée, les voies autour du point qui précède, les points et balises de la base : ↑ ↓ et Entrée, ou toucher le mot, l’écrivent au curseur ; Échap ferme la liste. Les listes de l’étape restent, pour le clavier et les lecteurs d’écran.

Le pli « Points » liste les points reconnus, du départ à l’arrivée. Les flèches montent ou
descendent un point intermédiaire dans la liste (le départ et l’arrivée ne bougent que par leurs champs), la croix le retire ; le champ du bas en ajoute un avant l’arrivée : un identifiant
(balise, point, terrain) ou « NOM latitude longitude ». Chaque point intermédiaire a un champ de niveau facultatif, en
FL : c’est le niveau tenu à partir de ce point, pour une montée ou une descente par paliers. Un point sans niveau
continue le précédent (affiché en grisé) ; le vol part au niveau du plan. Le devis compte chaque palier (sa montée ou
sa descente, puis la croisière à ce niveau), le résultat affiche la suite des niveaux (FL100 → FL120), et la descente
part du dernier niveau. Chaque changement réécrit le champ « Route » et est aussitôt transmis à la carte ; une voie
aérienne tapée reste écrite tant que les deux points qui l’encadrent restent voisins et à leur place.

« Afficher la carte » montre le vol sur la carte : sur un téléphone la Carte s’ouvre (le bouton de l’en-tête ramène
ici) ; sur un écran large elle s’ouvre à côté, et suit chaque changement. « Modifier la route » sur la carte ramène à
cette étape, le champ de la route prêt à la frappe. Sur un écran large, survoler un point de la liste de la route le surligne sur la carte avec ses deux tronçons, sans la recadrer.

**Piste, SID, STAR et approche.** En bas de l’étape Route, une carte « Procédures » comporte un côté Départ et un côté Arrivée, un seul ouvert à la fois. L’en-tête d’un côté dit le terrain (« Départ LFPO Paris-Orly ») et offre un seul geste, « Choisir sur la carte » (sous le nom sur un téléphone) : la Carte s’ouvre sur les procédures du terrain ; ce qui y est choisi — piste, procédure, approche — revient ici en une fois, appliqué comme un choix fait ici et dit en une seule ligne ; une famille que la Carte ne touche pas reste telle quelle. Replié, un côté se lit en une phrase et une marque : « ✓ piste 13R · MEN1A · ILS 13R » (complet), « ! » tant qu’une ligne attend son choix, « périmé » quand tout est choisi sur des procédures d’un cycle passé. Ouvert, il a trois lignes — Piste, Départ (SID) ou Arrivée (STAR), et Approche à l’arrivée —, chacune avec sa valeur en mots (« 13R — face 12 kt · travers 1 kt », jamais une flèche seule), sa source en petit (« METAR de 13 h 54 Z, 130° / 12 kt », le lien « Carte » de la procédure choisie quand la base connaît sa carte officielle) et un bouton « Changer » à droite, qui ouvre la liste de cette ligne seulement, à sa place (« Fermer » la referme). Sur la ligne d’une procédure, « Carte » ouvre sa carte dessinée et « Données » sa page de données (le tableau de l’AIP) quand la base la connaît ; une « carte » qui n’est que la page de données n’est pas dite « Carte ». L’approche se dit en mots (« ILS 13R », même quand la base la nomme « I13R »), avec l’indicatif et la fréquence de son moyen quand la base les donne (« TST 110,30 », la ligne complète — axe, DME — au survol). La liste des pistes met la mieux orientée en tête (« la mieux orientée »), puis les autres par vent de face décroissant, marque le vent arrière (« vent arrière ») et range en dernier une piste qu’aucun départ (aucune arrivée) publié ne sert (« aucun départ publié »). Quand la piste choisie a du vent arrière, sa ligne passe en avertissement (« 31L — arrière 12 kt ») avec « Prendre la 13R (vent de face) » ; une piste de vent de face qui n’est pas la mieux orientée garde une ligne calme, la mieux orientée proposée dessous. Une approche se lit en mots, RNAV et RNP comprises (« H01LZ » : « RNP AR 01L Z »). Au pied, replié, « Source et cartes » : la date de la lecture (« lu le 29/10 16:53Z ») et « Relire », les pages non lues, la lecture du sol, « Toutes les cartes du terrain » (la page du terrain dans l’AIP officiel de son État — eAIP du SIA, ENAIRE, AirNav Ireland — dans un nouvel onglet ; rien pour un État dont la base ne connaît pas l’AIP). Un terrain sans procédure lue montre sa ligne de lecture, toujours visible. La même carte une fois le vol démarré, à l’étape Départ. Chaque liste vient d’aerodb et montre toutes les procédures du terrain dans une seule liste classée par piste puis par nom (la piste n’est dans le libellé que si aucune piste n’est choisie et que la procédure n’en dessert qu’une : « OPALE 2E » quand la piste est choisie). Rien n’est interdit : une procédure en conflit avec votre choix est marquée ⚠ (une SID, une STAR ou une approche qui ne dessert pas la piste choisie ; sans piste choisie, une STAR qui ne dessert aucune piste de l’approche choisie ; la raison est dans l’infobulle — une STAR qui ne rejoint pas l’approche n’est pas un conflit : la Carte raccorde en tireté) et vous pouvez quand même la choisir — le ⚠ et l’infobulle suffisent, aucune notification ne le répète. « périmé » (gris) en fin de libellé veut dire lue sous un cycle passé, ⚠ (orange) en conflit. Dans chaque liste, ce qui est compatible avec votre choix vient en tête, les ⚠ ensuite ; dans la liste des pistes, celles de la SID ou de l’approche déjà choisie passent d’abord. Une procédure que la source n’a pas su lire correctement (sans nom, ou douteuse) n’est jamais proposée : la ligne discrète du côté dit combien ne sont pas lues (« 3 non lues » : les pages non lues et les procédures à vérifier du fichier lu). Si les données du terrain ne contiennent aucune fiche de piste, les pistes proposées sont celles que nomment ses procédures. Chaque piste affiche le vent du METAR connu du terrain (celui de l’étape Départ) : « 13R — ↓ 12 kt · ← 6 kt » : la flèche montre où souffle le vent, la piste vue vers le haut comme en finale (↓ de face, ↑ arrière, ← un vent de droite, → un vent de gauche). En vert un vent de face ; en orange un vent arrière jusqu’à 5 kt ou un travers de plus de 10 kt ; en rouge un vent arrière de plus de 5 kt ou un travers de plus de 20 kt (ou de la limite de la fiche de l’aéronef quand elle en a une) ; la raison en infobulle. Sans METAR, rien n’est affiché. Le titre de chaque côté se termine par le résumé du choix, le même texte que le volet de la Carte : « 13R · ↑ 12 kt », « MEN1A via NEPIX », « I13R » (« SID aucune » pour un départ sans SID). Choisir une STAR ou une approche qui ne dessert qu’une piste pose cette piste ; une STAR propose ses transitions, une approche ses transitions d’approche. Une approche se lit en court, son type et sa piste (« ILS 06 », « RNP 06 » ; le nom publié dans l’infobulle). Une approche ILS dit, sous la liste, l’aide que la base donne : « ILS 25 · DO 109.35 · axe 246° · DME » (indicatif, fréquence, axe) ; rien quand la base ne la donne pas ; le résumé replié de l’arrivée en garde l’indicatif et la fréquence (« I13R · TST 110.30 »). Les segments d’approche initiale que le SIA publie à part (« INA RNAV RWY 06 ») ne sont jamais des lignes : ce sont les transitions de toutes les finales de leur piste, « via ODILO 1A » (l’IAF puis le nom publié), et « — » reste le direct vers l’IF. Le premier choix, « — », veut dire « pas choisi » ; « aucune » est un vrai choix (un départ direct, sans SID). Une procédure du repli X-Plane du poste passe en dernier, marquée « X-Plane, local » ; une procédure lue sous un cycle antérieur finit par « périmé » (à relire). Sur un terrain sans procédure publiée, la ligne discrète le dit (« aucune procédure publiée · Lire les procédures de LFXX ») : un terrain par geste, jamais en silence. Si l’État ne publie pas ses procédures en tables (images, étiquettes seules…), la ligne le dit et propose Navigraph et ChartFox plutôt qu’une lecture vouée à l’échec ; un État lisible à la demande offre « Lire à la demande ». Quand c’est la zone de la base qui manque (non installée, à reconstruire, ou sans points ni voies), la même ligne le dit, offre « Ajouter » ou « Mettre à jour » dans Données, et cite les replis du poste : Little Navmap s’il y est, Navigraph, ChartFox. Un terrain qui a déjà des procédures montre, sur cette même ligne, la date de sa dernière lecture (« lu le 29/10 16:53Z », suivie de « périmé » si elle date d’un cycle passé) puis « Relire » : le même geste, qui remplace le fichier lu. La même ligne dit où en est le sol du terrain (voies de circulation et parkings, lus avec ses procédures, pour la Carte) : « Lecture du sol en cours… », « Sol lu », ou « Sol non lu » et pourquoi, avec « Réessayer », qui relit le sol seul ; ce sont les mots du panneau Sol de la Carte. Un terrain français se lit dans l’eAIP du SIA, sans compte ; un État dont l’AIP publie des tables de procédures, dans EAD Basic (identifiants réglés sur le poste) ; pour tout autre État, le message dit qu’aucune table n’est publiée. Sans lanceur, ou sur un appareil appairé au poste, la lecture se fait sur le poste — le message le dit — et l’OFP SimBrief reste la source du vol. Une fois la SID et la STAR choisies, le devis court sur le chemin « route + procédures » (la distance de la SID et de la STAR comprise) et la Carte les trace avec leurs altitudes et leurs vitesses ; leurs contraintes d’altitude n’entrent pas dans les paliers du devis, elles se lisent sur le profil vertical, qui garde la croisière jusqu’à ce que la descente doive commencer et ne remonte plus une fois commencée. « Dernier OFP SimBrief » propose sa SID et sa STAR pour les seuls côtés que vous n’avez pas encore choisis (« aucune » est un choix) : il ne remplace jamais votre choix, et dit ce qu’il a rempli, une ligne par côté (« Arrivée : STAR — → LERG1R »). Des choix faits à la suite sont écrits une seule fois, un instant après le dernier. La carte s’ouvre repliée, pour se lire sans défiler : une ligne de résumé par côté (« Départ LFRS · 03 · NTS1A », avec « Sur la carte ») ; touchez la ligne, ou ▸, pour déplier ses listes et sa ligne discrète (« Relire », « Cartes »), un côté à la fois. Un côté sans procédure reste déplié : sa ligne propose la lecture. Avec un METAR à vent dirigé (3 kt et plus), la piste du plus fort vent de face est dite en tête — « Piste probable : 31L (METAR 1230Z, vent 310/12) » — avec « Prendre la piste probable » ; elle n’est jamais posée d’office, et rien n’est dit par vent calme ou variable. Quand la compagnie vole sur IVAO ou VATSIM et que vous avez votre identifiant de ce réseau, l’ATIS du terrain est lue en ouvrant l’étape (et sur « Lire la météo des terrains ») : sa ligne dit tout, en tête : « ATIS F · VATSIM · piste 25 · QNH 1016 · 130° / 12 kt · 1655Z », avec « Prendre la piste de l’ATIS » quand sa piste n’est pas celle du vol ; c’est alors le seul geste proposé (le choix du contrôle) : la suggestion par le vent du METAR ne vient que sans piste d’ATIS. Seuls la piste, la lettre, le QNH, le vent et l’heure sont repris, et seulement d’une tournure reconnue (« ARR RWY 25 », « RWY IN USE 25 », « QNH 1016 », « ALTIMETER 2992 » converti en hPa, « WIND 130/12KT »…) ; une ATIS de plus de 90 min, ou qui se contredit, n’est pas dite. À l’arrivée, la ligne « Terrain » donne l’altitude du terrain (la base) et le QNH : celui de l’ATIS d’abord, celui du METAR avec son heure quand il diffère (« Altitude 69 ft · QNH 1016 (ATIS IVAO K) · QNH 1015 (METAR de 14 h 25 Z) ») ; sans METAR ni ATIS, « QNH inconnu ». Ces valeurs sont gardées dans le vol, avec leur heure et leur source, pour le suivi et le compte rendu — seulement quand vous lisez la météo des terrains, démarrez le vol ou relisez les procédures, jamais toutes seules ; l’écran peut entre-temps montrer plus frais. La route se colle aussi au format des plans de vol des outils, piste comprise : « LFPO/07 OPAL2E OPALE DCT … LFML/31R » pose la piste de départ, la SID, la STAR et la piste d’arrivée ; une piste choisie s’écrit de même après son terrain. Une piste que le terrain n’a pas est dite, et rien n’est choisi ; effacer « /07 » retire la piste, et c’est dit. Un groupe vitesse et niveau en tête (« N0450F350 ») est ignoré, et dit : le niveau reste celui de l’étape Vol.

**Procédures à vérifier.** Une SID, une STAR ou une approche dont la lecture est douteuse (lignes ou valeurs de la table de codage non lues, géométrie qui ne colle pas…) est quand même proposée, marquée « ⚑ à vérifier », sa raison dans l’infobulle : vous pouvez la choisir à la main, rien ne la choisit à votre place. Une fiche sans nom n’est jamais proposée. Les approches que l’AIP ne donne qu’en carte (sans table de codage) sont dites sous les listes, « Carte seulement dans l’AIP », chacune avec sa carte. Une procédure lue en partie le dit sur sa ligne : « lue en partie, non comptée dans la distance : voir la carte » quand rien de son tracé n’est lu (elle n’est ni tracée ni comptée), « lue en partie : le reste se lit sur la carte » quand son tracé est lu (tracée et comptée), « lue en partie, tronçon non lu compté en ligne droite : voir la carte » quand un tronçon n’en est pas lu (tiré sur la carte, compté en ligne droite). Choisie, une procédure à vérifier dit sa raison sur une ligne sous sa liste, et le résumé replié du côté affiche « ⚑ » après elle ; la carte la trace en pointillé. Après les approches codées, chaque approche que l’AIP ne donne qu’en carte a sa ligne (« NDB RWY 13L — carte seulement dans l’AIP · carte »), lue la liste ouverte, et elle se choisit : la ligne Approche dit alors « VOR 31R — par sa carte : ni tracé ni distance » avec sa carte, et pour un ILS ou un LOC l’indicatif et la fréquence lus dans la base à l’affichage (jamais gardés dans le vol). Choisir une approche codée la remplace, et l’inverse ; une carte qui n’est plus dans la base est dite (« sa carte n’est plus dans la base »), rien n’est effacé. Une approche dont la base n’a que la finale (FAF et seuil) est dite « — finale seule ». « Aucune approche publiée » n’est dit que lorsque l’AIP n’en publie vraiment aucune.

**Procédures lues de Little Navmap.** Une procédure lue dans la base de Little Navmap de ce poste est marquée « Little Navmap, lue sur ce poste » dans la liste ; choisie, une ligne d’avertissement le redit sous les listes (« ⚠ Lue de Little Navmap sur ce poste, pour votre usage personnel ») et la ligne de résumé du côté affiche « ⚠ Little Navmap », même repliée. Avant tout choix déjà, un côté dont les procédures viennent de Little Navmap le dit sous ses lignes, et les lignes Arrivée, Départ ou Approche affichent « Little Navmap, lue sur ce poste ». Tant que la piste est « à choisir », la ligne Piste dit le METAR dès qu’il est lu et propose la piste la mieux orientée : un METAR du terrain absent de la dernière lecture est redemandé de lui-même (toutes les 15 s au plus, quatre fois). Un terrain dont les procédures ne sont pas encore là le dit sur son côté : « Lecture des procédures de LFML… », puis, après quelques secondes, « pas encore lues ; elles se lisent depuis le poste », ou, quand GitLab limite les requêtes, la même phrase que le bandeau ; l’autre côté et ce qui a déjà été lu restent affichés. Elle reste sur ce poste : le vol n’en garde que le nom, aucun de ses points. Les fichiers pour X-Plane et MSFS, eux, la contiennent comme les autres procédures.

**Points lus dans X-Plane.** Un point que la base ne connaît pas peut être trouvé dans le dossier X-Plane de ce poste (« Ajouter un point », le champ Route, « Direct vers un point ») : il se place et compte dans la distance et le devis comme les autres, mais sa position reste sur ce poste. Le vol écrit pour le groupe n’en garde que le nom : sur un autre appareil, ce point n’a pas de position tant qu’aucune source officielle ne le donne.

**Lire depuis Little Navmap.** Pour un terrain dont la base n’a aucune procédure (KDEN, par exemple), sur un poste où le lanceur a trouvé une base de Little Navmap, « Lire depuis Little Navmap » lit ses procédures dans cette base, par le lanceur. Il faut d’abord avoir coché l’usage personnel dans Données › Sources sous licence personnelle ; sinon, une ligne le rappelle et rien n’est lu.

**Départs du Royaume-Uni.** Pour un départ d’un terrain du Royaume-Uni (EGLL, par exemple), sur le poste du lanceur, « Source et cartes » propose « Lire les départs dans le paquet du Royaume-Uni » : le lanceur lit le paquet eAIP de NATS que vous avez téléchargé et décompressé dans Téléchargements (usage personnel coché dans Données). La réponse se dit dans la ligne : le nombre de SID lues, l’usage personnel à cocher, le paquet introuvable, ou la raison d’un échec. Ce que l’appareil détient reste dit après un rechargement (« 2 SID lues en partie le 16/11 09:00Z »), et le geste devient « Relire les départs dans le paquet du Royaume-Uni ». Ces SID sont lues en partie (point de sortie, piste, niveaux) : elles se choisissent comme les autres, marquées « en partie », et leur ligne dit « tracé non lu, voir la carte ». Une autre procédure lue en partie (une STAR, une approche) se choisit de même, et sa ligne dit « lue en partie, non comptée dans la distance : voir la carte » : elle n’est pas tracée sur la Carte non plus ; une lecture dont le cycle n’a pas pu être daté dit « cycle inconnu ». Sous la ligne SID (au départ) et sous la ligne STAR (à l’arrivée), « Cartes SID de l’AIP » et « Cartes STAR de l’AIP » listent les cartes que l’AIP du terrain publie, chacune par son libellé (« AD 2.EGLL-7-1 ») et ouverte dans un nouvel onglet : elles ne se choisissent pas, rien n’en est lu. La piste et la SID choisies ont leur carte sur leur ligne, et la page du terrain apparaît dans « Source et cartes » une fois le paquet lu.

**Niveaux et points des procédures.** Quand les points de la route ont un niveau (« /F180 ») et le plan un autre, une ligne sous le niveau le dit avec la montée et la croisière qu’il en résulte (« Points à FL180, plan à FL320 : 0:36 de montée pour 0:09 de croisière ») ; « Aligner les points sur le plan » retire les niveaux des points. Dans la liste des points, chaque point d’une SID, d’une STAR ou d’une approche choisie a son champ de niveau : un niveau posé est suivi par le profil (et la Carte) ; au-dessus du plafond de la fiche, ou trop raide pour être rejoint, il est refusé et l’écran dit pourquoi. Un nom de la route qu’aucune base ne connaît mais que la procédure choisie contient (BEPAN de la BEPA4E) prend la position de la procédure ; s’il reste inconnu près d’un terrain dont la base n’a aucun point publié, la ligne le dit. Un nom porté par plusieurs points (homonymes) prend le plus proche du point précédent (un code de terrain reste le terrain), et la ligne sous la route le dit, comme un saut de plus de 1 000 NM d’un point au suivant. Un nom dont le seul lieu connu est très loin de la route (plus de deux fois la distance directe, plus 400 NM) n’est pas placé : la ligne le dit, et la base de sa zone est peut-être incomplète. Un point inconnu dit l’état de sa zone : base non installée (« Ajouter »), fichier du cycle absent (« Mettre à jour »), ou source sans points ni voies. Une STAR publiée une fois par piste suit la piste choisie.

**Un terrain n’est jamais un point de la route.** Si le texte de la route commence encore par l’ancien départ après un changement de terrain (ou finit par l’ancienne arrivée), ce terrain n’est ni listé, ni routé par « Auto », ni réécrit : le vol part toujours de son départ. Un autre terrain au milieu de la route reste (une route VFR peut en passer un). Dans la liste des points, un nom de la route qu’aucune base ne connaît reste à sa place, sans position, avec sa raison (« inconnu de la base », ou « aucun point publié autour de EIDW » quand la zone manque) : la liste montre toute la route, jamais moins.

<a id="fuel-step-3"></a>**3 Météo.** Le vent (direction et force) et l’écart ISA. Sans direction, ou sans vent du tout, le carburant bloc est
donné en fourchette. Le vent est compté tronçon par tronçon, au cap de chacun (le vent prévu à ses deux bouts quand il est lu, sinon celui du vol), avec la dérive : un fort vent de travers ralentit aussi ; la barre de résultat le dit « vent par tronçon ». « Lire la météo des terrains » affiche le départ, l’arrivée, le dégagement et
les terrains le long de la route : tous ceux à moins de 10 NM de part et d’autre de la route (rayon réglable dans les
réglages du devis) qui ont un METAR ou un TAF ; les autres sont ignorés. Chaque terrain dit sa distance depuis le
départ (le dégagement, depuis l’arrivée) ; au-delà de deux, les terrains intermédiaires sont repliés sous le départ,
l’arrivée et le dégagement. Pour chacun, ce qui compte pour le vol : la catégorie (VFR, MVFR, IFR, LIFR, en couleur), le vent et ses
composantes de face et de travers sur la piste principale du terrain (le sens le plus proche du vent), le plafond, la
visibilité, la température et le QNH, et un avertissement quand des CB ou des TCU sont annoncés ; le message brut est
replié. Avec une date de vol, c’est le TAF qui répond s’il couvre cette heure (et ses passages temporaires), sinon le
METAR. Cochez « Météo réelle » pour que le vent du devis devienne la moyenne des vents des terrains de la route
(départ, terrains intermédiaires, arrivée), tronçon par tronçon et pondérée par leur longueur — une approximation à
partir du vent au sol, dite sous les champs. Hors réseau, les dernières valeurs lues restent
affichées avec leur heure.

« ISA ± » est l’écart de température à l’atmosphère standard, en °C : il change la puissance disponible, la vitesse
vraie et le plafond. Une fois la météo lue, la ligne dessous le calcule d’après le METAR du départ — sa température
moins la température standard du terrain (15 − 1,98 × altitude du terrain en milliers de pieds) — et « Utiliser ISA … »
le reporte dans le champ. L’écart retenu est gardé dans vos réglages : le vol suivant part du même. Une fois la
prévision en altitude lue, une seconde ligne propose l’écart au niveau planifié, moyenné le long de la route
(« ISA −5 au FL060 d’après la prévision ARPEGE ») ; avec « Météo réelle », le devis prend celui-là, comme le vent.
« Lire la météo des terrains » dit « Lecture… » pendant les appels.

« Lire la météo des terrains » lit aussi la prévision en altitude (Open-Meteo, sans clé, avec ou sans lanceur) aux
points de la route : la carte « Vents et températures en altitude » donne, pour chaque point, le niveau planifié (ses
paliers compris), le vent, la température et l’écart ISA à ce niveau, avec le modèle (Météo-France AROME / ARPEGE sur
la France, ICON ailleurs en Europe, GFS au-delà), l’heure visée (la date du vol, sinon maintenant) et l’heure du run.
Avec « Météo réelle », le vent du devis devient la moyenne de ces vents au niveau planifié, le long de la route, à la
place du vent au sol des METAR ; la ligne sous les champs le dit. Les mêmes vents vont à la Carte, qui les dessine en
flèches. Hors réseau, la dernière prévision lue reste. Quand la route ou l’heure change, le vent en altitude d’avant
reste, marqué « prévision en cours… », jusqu’à la nouvelle prévision ; si elle ne vient pas, le vent au sol des METAR
prend le relais et c’est dit (« prévision en altitude indisponible »).

<a id="fuel-wx-hours"></a>**La météo à l’heure de passage.** Avec la météo réelle, le vent en altitude est lu, pour chaque point de la route, à l’heure où le vol y passe : le tableau des vents a une colonne « Heure ». Chaque terrain est lu à son heure : le départ à l’heure du vol, un terrain le long de la route à l’heure où le vol passe par son travers, l’arrivée à son heure prévue, le dégagement après elle ; sa ligne dit « pour » suivi de l’heure. Le vent de piste de l’arrivée suit la même lecture. La croisière prend aussi la température prévue de chaque tronçon : quand elle diffère de 3 °C ou plus entre le départ et l’arrivée, la ligne de croisière du détail le dit (« ISA … °C au départ, … °C à l’arrivée »). Le chiffre du devis change donc sur un vol long ou tardif : le vent et la température comptés sont ceux du moment où vous y serez, plus ceux de l’heure du départ. La montée, la descente et le dégagement gardent l’écart ISA moyen.

<a id="fuel-sigmet"></a>**Les SIGMET du vol.** Sous la météo des terrains, la carte « SIGMET » ne montre que ceux qui concernent votre vol : d’abord ceux dont la route traverse la zone, à votre niveau et à votre heure de passage, avec une marge de 30 minutes (« Sur votre route, à votre niveau et à votre heure. ») ; puis ceux qui sont proches, un peu au-dessus ou au-dessous de votre niveau, un peu avant ou après votre passage ; enfin, repliés, ceux dont la zone n’est pas tracée. Chaque ligne dit le phénomène, ses niveaux, la distance après le départ et l’heure où vous y passez. Les SIGMET ne sont jamais lus d’office : « Lire la météo des terrains » les lit, l’ouverture du brief aussi, au plus une fois par demi-heure. Tant que rien n’est lu, la carte dit « SIGMET : pas encore lus », jamais « Aucun SIGMET ». Ils se lisent dans les 12 heures avant le départ : plus tôt, la carte dit « trop tôt pour ce vol ». Un SIGMET sur la route devient un point d’attention du brief. Source : aviationweather.gov.

<a id="fuel-step-4"></a>**4 Résultat.** Le dessin montre, pour chaque niveau, le carburant du trajet (trait plein) et sa durée
(tirets). Le rond vert marque le niveau le plus économe, le carré orange le plus rapide ; la zone grisée, les niveaux
qu’on ne peut pas tenir sur ce trajet. Le rond et le carré ne descendent jamais sous le plancher d’« Auto » (FL030, la plus haute contrainte des procédures choisies, le relief de la route), tracé sur le dessin avec « Minimum : FL… » ; un niveau touché dessous est pris, et la même mention le dit sous le champ Niveau. Chaque niveau est chiffré comme le devis, avec le vent prévu à ce niveau quand
la météo réelle est retenue : au niveau choisi, la courbe et le devis disent le même chiffre. Sur une route à paliers, tous les points de la courbe sont un vol à plat à leur niveau, sans paliers : le losange noir marque le devis réel du plan (avec les paliers de la route et le vent du plan), détaillé sous le dessin (« Plan : FL160, 856 kg, 0:54 »), et l’écart avec la courbe est le coût des paliers. L’axe du carburant suit l’unité choisie (kg ou lb). Touchez la courbe pour choisir un niveau, ou utilisez les deux boutons. « Montée » choisit la façon de monter : économique,
meilleur vario, rapide, au badin de la fiche, ou manuelle (vous donnez badin et vario).

Le pli « Altitude-densité » montre, pour l’écart ISA en abscisse, l’altitude-densité de chaque altitude pression (une
droite par millier de pieds) : c’est l’altitude « ressentie » par le rotor, les hélices et le moteur. Le trait vertical
est l’écart du vol, le trait horizontal le plafond de la fiche ; leur croisement dit à quelle altitude pression l’aéronef
atteint son plafond ce jour-là (droite en gras). Un point marque le départ d’après le METAR (température et QNH).
Important pour les hélicoptères : par forte chaleur ou en altitude, le plafond réel peut tomber bien sous celui de la
fiche.

Sous l’abaque, « Atmosphère réelle au départ » montre la température prévue à chaque altitude au-dessus du départ
(trait plein) face à l’atmosphère type (tirets) : là où la courbe s’en écarte, l’écart ISA change avec l’altitude, et
les couches d’inversion (la température qui monte avec l’altitude) sont surlignées et dites dessous. La ligne de
lecture donne, au niveau planifié, la température, l’écart ISA et l’altitude-densité réelles.

Le titre de « Consignes de montée » dit le régime de montée de la fiche (« Montée : 8000 rpm »), quand elle en a un. Dépliez-les pour suivre la montée jusqu’au niveau : gaz, régime, badin, vario, débit,
Mach, temps et carburant cumulés aux paliers, avec le profil dessiné. Le résultat donne carburant bloc, délestage, temps de vol et distance du début
de descente avant l’arrivée. « Détail du devis » le décompose phase par phase.

« Ouvrir dans » prépare le même vol ailleurs, dans un nouvel onglet : SimBrief
(options du vol préremplies, connexion SimBrief requise), SkyVector (la route tracée, avec vitesse et niveau),
Navigraph et ChartFox (les cartes des terrains de départ et d’arrivée, connexion requise). Une entrée grisée dit ce
qui lui manque (terrain, type d’aéronef). Rien n’est envoyé qui ne soit déjà dans le vol. Les réglages du devis (roulage, réserve, marge, couloir météo, unités, débit de ce vol) sont le premier pli de l’étape Résultat, replié, son titre dit l’unité du carburant (« Réglages du devis · lb/h »).

<a id="fuel-alternate"></a>**Carburant de dégagement.** Le carburant bloc compte maintenant le dégagement : roulage + délestage + contingence + dégagement + réserve finale. Au « Détail du devis », le dégagement se lit en trois parts puis son total : la remise des gaz à la destination (un forfait de 5 min au débit de montée), le trajet en trait droit de l’arrivée au dégagement (sa distance, son niveau, sa nature — « moyenne de la fiche » ou « montée, croisière, descente calculées » — et le vent, celui de la route près de l’arrivée ou « vent inconnu »), puis l’approche au dégagement (un forfait de 10 min au débit d’attente). Une fiche peut régler les deux forfaits ; ils sont alors dits « forfait de la fiche ». Le total du devis d’un vol avec dégagement est donc plus élevé qu’avant ces deux forfaits. Sans dégagement saisi, ou sans sa position, la ligne le dit et rien n’est ajouté. Le bloc d’un vol avec dégagement est donc plus élevé qu’avant : c’est voulu.

<a id="fuel-altn-check"></a>**Vérifier le dégagement.** Sous les terrains de l’étape Vol, une ligne dit si le dégagement convient : un signe et une phrase, le détail dans le pli « Critères du dégagement ». Trois critères : la PISTE (la longueur de piste mini de la fiche de l’aéronef contre la plus longue piste du bon revêtement du terrain), les MOYENS (une approche aux instruments dans la base ; aucune : « à vue seulement ») et la MÉTÉO (la pire catégorie du TAF entre une heure avant et une heure après l’arrivée au dégagement, groupes TEMPO et PROB compris : VFR ou MVFR vert, IFR orange, LIFR rouge). Quatre états : vert, orange (utilisable, avec une réserve), rouge (ne convient pas) et gris « non vérifié » quand une donnée manque, avec laquelle — jamais une coche verte sur ce qui n’a pas pu être vérifié. La météo est un indicateur (catégories de la FAA), jamais une conformité aux minima du terrain ; elle vient de la météo des terrains déjà lue (étape Météo), sans autre appel au réseau, et demande la date du vol. « Proposer un dégagement » cherche les terrains entre 30 et 300 NM de l’arrivée dont la piste n’est pas trop courte, et montre les trois plus proches — ceux dont la piste et les moyens sont vérifiés d’abord ; un terrain dont la base ne donne pas la piste ou les procédures est proposé quand même, « piste non vérifiée » ou « moyens non vérifiés » avec leur distance et leur carburant de dégagement ; leur météo est lue pour eux seuls (un TAF LIFR : rouge, sans « Prendre »). Jusqu’à sept sont mis en avant sur la Carte ; un terrain touché sur la Carte revient « Proposé : … — Prendre ». Rien n’est écrit dans le champ Dégagement sans « Prendre ».

<a id="fuel-policy"></a>**Les règles du carburant.** Le détail du devis dit, sur chaque ligne, quelle règle a joué. La réserve de route est un pourcentage de l’étape (celui de la fiche s’il existe), mais jamais moins de 5 min d’attente : sur un vol court, la ligne dit « 5 min d’attente (minimum…) » et ce que le pourcentage aurait donné. La réserve finale vaut 45 min pour un moteur à pistons, 30 min pour une turbine, sauf votre réglage, qui l’emporte et se dit « votre réglage ». Le « Supplément » vient de la fiche ou se saisit pour ce vol ; sa ligne dit d’où il vient. Sous le détail, le bloc « Repères » donne trois quantités à garder en tête : le carburant minimum au décollage, le carburant attendu à l’atterrissage, et le carburant minimum du déroutement à destination. Le plan de navigation donne aussi le carburant de chaque tronçon. Le chiffre du devis change donc sur un vol court (la réserve de route monte au minimum) et pour un avion à pistons sans réglage de réserve (45 min).

<a id="fuel-load"></a>**Chargement : passagers et emport.** À l’étape Vol, deux curseurs disent ce que l’aéronef emporte : « Passagers » et « Emport de carburant », chacun avec une case pour taper la valeur exacte. L’emport suit le devis tant que vous n’y touchez pas ; « Revenir au devis » le lui rend. Un curseur passe au rouge, avec sa phrase, quand l’emport est sous le devis, quand les passagers font dépasser la masse maximale sans carburant, ou quand l’emport fait dépasser la masse maximale au décollage ou à l’atterrissage. La barre du résultat passe au rouge quand le devis dépasse la capacité : le plus petit du carburant maximal du type et du carburant utilisable de la fiche. Une valeur tapée au-delà de la borne reste affichée et marquée ; le devis, lui, ne retient que la capacité. Rien n’est bloqué : l’écran prévient, vous décidez. Un passager compte pour 100 kg, forfait.

<a id="fuel-mass"></a>**Masses.** Dès que la masse à vide du type est connue (SimBrief, EUROCONTROL ou Airframe DB : la source est dite), le détail du devis montre un bloc « Masses » : sans carburant, au décollage, à l’atterrissage, chacune en face de sa limite quand elle est connue, puis la charge. Le débit de croisière et celui de la réserve finale sont alors corrigés de la masse de l’aéronef, si ses masses limites et un modèle de performances existent : un aéronef léger consomme moins que sa fiche, un lourd davantage, et le chiffre du devis change en conséquence. La montée et la descente ne sont pas corrigées. Sans masse à vide connue, le bloc dit pourquoi les masses manquent et le devis reste celui de la fiche.

<a id="fuel-step-5"></a>**5 Départ.** Un récapitulatif d’une page : l’aéronef, la route telle qu’elle sera déposée, le niveau (et ses

**Direct vers un point.** Sur un vol démarré, quand le contrôle donne un direct, tapez le nom du point dans « Direct vers… » de l’étape Départ (ou touchez « Direct vers ce point » sur la Carte) puis « Préparer le direct ». Le panneau dit d’où part le direct (votre position de moins de deux minutes, sinon la position prévue, sinon le dernier point passé), les points sautés et l’écart (distance, temps et carburant estimés) ; rien n’est écrit avant « Appliquer le direct ». Un point hors de la route est inséré, la route reprend au point suivant (un autre se choisit). Un point imposé par la mission sauté est dit en rouge et demande une seconde confirmation ; son temps sur zone est retiré du devis, et le compte rendu dira « non survolé : direct du contrôle ». Un point de la route se demande par son nom ou par son nom de mission (« PT4 »). Un point hors de la route est permis, même loin : un avertissement dit sa distance à la route. Seul un point déjà passé est refusé. « Annuler le direct » remet la route d’avant tant que rien d’autre n’a changé.

**Envoyer ce vol à mes appareils.** Le vol en cours est enregistré tout de suite sur cet appareil, mais il ne part pas avec l’envoi groupé des données (toutes les cinq minutes au plus) : vos autres appareils (téléphone, tablette) ne le reçoivent qu’à son envoi. Tant qu’il attend, le résumé le dit et propose « Envoyer ce vol à mes appareils » ; il part aussitôt, et la ligne dit « Vol envoyé à vos appareils à 17:52 ». « Synchroniser » l’envoie aussi. S’il ne part pas (hors ligne), une note le dit : il reste sur cet appareil.

**Aides radio.** Sous le résumé, « Aides radio » donne d’un coup d’œil l’ILS de l’approche choisie (piste, indicatif, fréquence, axe, DME), puis, replié, les VOR / DME de la route dans l’ordre du vol, chacun avec sa fréquence et le tronçon où il sert. Rien n’est inventé : sans aide dans la base, la carte le dit.
paliers), le vent et sa source, le carburant bloc. « Démarrer le vol » lance le plan de vol (mise en route,
repoussage, roulage…). Il reste éteint, avec sa raison, tant que le départ, l’arrivée ou une route de deux points manque. La préparation peut dater de plusieurs jours : il commence donc par tout refaire à l’heure
réelle — la date du vol revient à maintenant, la météo des terrains et les vents en altitude sont relus, le devis
refait — et dit en une ligne ce qui a changé (« vent 273°/35 kt → 284°/44 kt · bloc 684 → 644 kg · arrivée prévue
15:03Z (17:03) ») ; hors ligne, il le dit et démarre avec le dernier devis. Il note ensuite l’heure de départ, qui devient la
mise en route du compte rendu. Sur un téléphone il ouvre la Carte, sur un grand écran il reste ici avec la Carte à
droite.
Changer le terrain de départ ensuite, c’est préparer un autre vol : l’heure de départ est effacée. Changer l’arrivée
après le départ est un déroutement : l’heure est gardée et le déroutement noté.

Plan de vol pour le simulateur : sous le récapitulatif, trois boutons — « .fms (XP 11/12) », « .fms (XP 10) » et « .pln (MSFS) » — téléchargent la route et les procédures choisies (piste, SID, STAR, approche et leurs transitions) pour X-Plane ou Microsoft Flight Simulator, dans un fichier nommé « LFPO-EIDW_2026-10-30.fms ». Il faut une route d’au moins deux points placés. Copiez ensuite le fichier dans le dossier « Output/FMS plans » de X-Plane (l’envoi direct viendra avec le lanceur).

Une fois le vol démarré, cette étape affiche une carte « Procédures » : rien n’est verrouillé : les côtés Départ et Arrivée restent modifiables à tout moment (un autre départ est un nouveau départ). Un changement ne refait pas le devis : le carburant bloc, le délestage et les réserves restent ceux du départ ; seuls les points horaires, le profil vertical et la distance restante suivent le nouveau chemin. Le bouton « Changer » de la Carte ouvre Carburant sur la ligne Arrivée (`#fuel?focus=arr`) : l’étape Route avant le départ, l’étape Départ après.

Une fois le vol démarré, le résultat en bas d’écran dit « Vol démarré à 11:14Z (13:14) · depuis 1 h 10 ». Les heures sont en UTC (« Z ») ;
l’heure de l’appareil s’ajoute entre parenthèses au départ, au décollage et à l’arrivée prévus. Un vol démarré se
termine en écrivant son compte rendu : à l’enregistrement, Carburant revient en préparation et Mes vols retire « en
cours ». Pour revenir en préparation sans compte rendu, « Annuler le départ » (après confirmation). La carte « Progression prévue » montre
où le vol devrait en être, en théorie : l’heure prévue de passage à chaque point (roulage, montée, croisière tronçon par
tronçon avec son vent, descente), le prochain point surligné, la distance parcourue et restante et le carburant restant
prévu. Elle suit l’heure, minute par minute, jusqu’au compte rendu ou à l’annulation, et part à la Carte avec le
vol. Le vol préparé ici — aéronef, route, niveau, profil de montée et de
descente — est partagé : Carte et Compte rendu l’ont déjà.

<a id="fuel-brief"></a>**Le brief du vol.** À l’étape Départ, le bouton « Brief » ouvre une page à lire avant de partir ; l’étape Résultat y mène aussi, par la ligne « Voir le brief du vol ». Les deux n’existent que lorsqu’un devis est calculé. Le brief ne calcule ni ne lit rien de neuf : il rassemble ce que l’écran sait déjà. En tête, « Non lus pour ce vol » nomme ce qu’il ne lit pas (NOTAM, SIGMET, activité réelle des zones), à vérifier ailleurs avant de partir. Viennent ensuite les « Points d’attention », le rouge avant l’orange, chacun avec sa source ; puis le devis, les masses, la météo de chaque terrain à son heure avec le METAR et le TAF bruts, la route, les heures et le plan de navigation. Un groupe PROB d’un TAF dit son chiffre (« probabilité 30 % »). Sous les heures, « Soleil à » donne pour le départ et pour l’arrivée l’aube, le lever, le coucher et la nuit (en UTC ; la nuit commence à la fin du crépuscule civil), et « Jour et nuit du vol » dit si le vol se fait de jour, de nuit, ou à quelle heure la nuit tombe en route et pendant combien de temps on vole de nuit. Ces heures sont calculées de la date et des positions : rien n’est téléchargé. « Imprimer » sort le brief seul, en A4 ; « Copier » met le même brief en texte dans le presse-papiers, pour le coller dans un message ou une note (si l’appareil refuse la copie, le texte est affiché pour être copié à la main) ; Échap ou « Fermer le brief » le referme.

## Les fiches de performances <a id="fuel-sheets"></a>

L’onglet « Fiches » commence par la même recherche d’aéronef que l’étape Vol (le champ « Fiche, immatriculation, indicatif ou type » : un résultat touché devient l’aéronef du vol). Il liste ensuite les fiches de la compagnie (celles des types de la flotte de la compagnie courante d’abord, les autres dans « Autres fiches », repliées ; la recherche donne aussi ses immatriculations d’abord), partagées avec tous ses aéronefs, **en lecture seule** : elles se
modifient dans Maintenance › Fiches. Elles sont rangées par catégorie (hélicoptères, turbopropulseurs,
réacteurs, pistons, autres) ; chaque type utilisé par la compagnie (flotte, référence) qui n’a pas encore de fiche y figure
aussi, « performances à renseigner », avec « Créer dans Maintenance ». Chaque fiche dit ce qui lui manque, par famille
(« À compléter : régimes, vitesses, croisière, roulage, piste ») ; « complète » quand rien ne manque ; celle du vol est marquée
« utilisée pour ce vol ».

- **Utiliser** : choisit cette fiche pour le vol et revient au devis.
- **Modifier dans Maintenance** : le nom de la fiche et ce bouton ouvrent son éditeur dans le même onglet. C’est là que
  se font l’import (fichier, texte collé, réponse de ChatGPT), les compléments EUROCONTROL, l’aperçu champ par champ avant
  toute écriture, l’origine et la date de chaque champ, les exports `.lnmperf` et JSON et la suppression.

## Réglages et unités

Dans « Réglages du devis » : minutes de roulage et de réserve, pourcentage de contingence, et un débit de croisière
propre à ce vol (il remplace celui de la fiche), saisi dans l’unité du devis que son libellé dit (« lb/h »). « Unités affichées » change le carburant (kg ou lb), la vitesse, les
altitudes et les distances à l’écran ; les niveaux restent des niveaux de vol, et rien ne change dans les fiches. Les unités affichées et le rayon de la météo sont des réglages de cet appareil : ils ne suivent pas sur vos autres appareils (un téléphone peut afficher des km, l’ordinateur des NM).

## Cas particuliers

- **Sans base aéronautique, ou avec une base périmée** : un bloc en tête du devis le dit, et propose ce que ce poste permet.
  - Sur le poste qui porte le lanceur, sans terrain habituel : « Indiquer mon terrain habituel », qui ouvre Réglages › Identité.
  - Avec un terrain habituel, ou une base d’un cycle dépassé : « Mettre à jour ma base », la même mise à jour que dans
    Maintenance › Données, pour le pays de ce terrain ; la ligne du dessous nomme les sites contactés. Si vous avez donné
    votre terrain habituel au premier démarrage, cette construction part seule quand vous cliquez sur « Préparer un vol ».
  - Pendant le travail, le bloc dit « Base aéronautique en construction… » et propose « Arrêter ». Après un échec, il
    en dit la cause et propose « Réessayer ».
  - Les sources qui se prennent à la main sont listées sous le bouton, avec la page où les prendre.
  - Sur un appareil sans lanceur (un téléphone appairé, par exemple), le bloc dit seulement « Aucune base aéronautique :
    elle se construit sur un poste avec le lanceur. »
  - Tant que la base manque, l’étape Route compte le vol en ligne droite, du départ à l’arrivée.
- Sur la version en ligne (ni lanceur ni accès réglé), l’écran dit « Version en ligne : le devis marche ici, en ligne droite. Pour calculer une route, avec les voies aériennes, les départs et les arrivées, installez la suite sur un ordinateur. » et propose « Comment installer la suite », la notice d’installation, dans un nouvel onglet.
- **Sans fiche** : le devis repose sur une estimation du type, marquée « approché » ; importez ou créez une fiche dès
  que possible.
- **Sans consommation connue** : le devis le dit plutôt que d’afficher un zéro trompeur.
- **Route inconnue** : les points non reconnus sont listés ; la distance et la route vraie se tapent à la main.
- **Hors ligne** : tout se calcule sur l’appareil, à partir des fiches déjà reçues. Seuls SimBrief et la météo attendent
  le réseau ; le dernier OFP et la dernière météo restent gardés sur l’appareil.
- **Météo sans lanceur** (un téléphone, une tablette) : les METAR viennent alors de metar.vatsim.net, sans rien à
  régler. Les TAF (utiles quand vous donnez une date de vol) viennent d’avwx.rest, avec votre clé météo personnelle,
  saisie une fois sur l’appareil dans Réglages, carte « Clé météo (TAF, avwx.rest) » ; sans clé, la carte le dit et le METAR répond à la place. La
  carte météo dit d’où viennent les messages. Sans réseau du tout, elle montre la dernière météo gardée, avec son
  heure.

<!-- chapter: maps -->
# Carte

Voir son vol sur une carte aéronautique et son profil vertical, ou les cartes d’une mission : espaces aériens,
terrains, balises, voies aériennes, altitudes minimales. La route du vol se modifie aussi sur la carte.

## Comment s’en servir

**Le vol prévu.** La carte montre le vol préparé dans Carburant : départ, points de la route, arrivée, et le terrain
de dégagement en tirets gris. La piste, la SID, la STAR et l’approche choisies dans Carburant sont tracées par-dessus la route (SID en vert, STAR en orange, approche en bleu), nommées comme dans Carburant (« ROYAN6P », « ILS 06 »). Son résumé (niveau, distance, vol prévu ou en cours) n’est pas écrit au-dessus du dessin (le dessin le montre) : l’infobulle de la poignée du bloc de données sous la carte le donne, avec départ et arrivée, dégagement et type d’aéronef. Quand le vol change dans Carburant, la carte suit d’elle-même.

**La carte et ce qu’elle montre.** Autour de la route : les espaces aériens qu’elle traverse ou frôle (zones
réglementées, dangereuses, interdites, espaces contrôlés), les voies aériennes basses ou hautes selon votre niveau,
les terrains et les balises, et dans chaque carré d’un degré l’altitude minimale de sécurité (le chiffre brun, en
milliers et centaines de pieds : « 3⁵ » veut dire 3 500 ft). Les petits chiffres violets le long de la route sont les
distances depuis le départ, en milles nautiques. Faites glisser la carte avec un doigt, écartez deux doigts pour
zoomer (pendant le geste, la carte se réduit à ses traits — espaces, voies, route avec la SID et la STAR choisies, terrains et balises en petits ronds, ceux-là mêmes qu’elle montre au repos — et ses
noms reviennent dès qu’elle s’arrête) ; « Recentrer » (la cible, en haut à droite de la carte) revient sur toute la route. La carte reste où vous l’avez mise, même quand la route change :
seul « Recentrer » (ou un autre vol) la recadre. En revenant sur la carte (depuis Carburant, ou après « Terminer »), vous retrouvez
votre cadrage tant que la route et les procédures choisies n’ont pas changé ; sinon le vol est recadré, procédures comprises. La carte de la mission que vous montriez (carte fournie, fenêtre en haut à gauche) se retrouve aussi, d’une Carte à côté de Carburant à la Carte entière et inversement, pour le même vol et la même mission, pendant 12 heures ; l’adresse d’une carte de mission passe avant. Tant que « Autour du vol seulement » est cochée (Couches),
les espaces et les voies ne sont lus que près du vol, de loin ; décochez-la ou rapprochez-vous pour tout voir.

**La route orthodromique.** Dès que le départ et l’arrivée sont connus, la carte trace le plus court chemin entre eux (le grand cercle) en pointillé fin, dans la teinte atténuée de la route et sous elle : l’écart avec votre route se lit d’un coup d’œil. Passez la souris ou touchez le pointillé : la bulle donne sa longueur en NM.

**Un direct du contrôle.** Après un « Direct vers… » (Carburant), la carte garde le trajet d’origine : la partie abandonnée reste en violet, en trait fin et pâle, et le direct est tracé d’un trait plein, en or foncé, avec l’étiquette « DCT » (jamais en pointillé : le pointillé est le grand cercle). Le profil suit le direct. Quand vous passez le pointeur sur le nom d’un point sous le profil (ou le touchez), la carte surligne ce point et ses deux tronçons, comme dans la liste de la route de Carburant.

**Les terrains de dégagement proposés.** Quand Carburant propose des terrains de dégagement pour l’arrivée du vol, la carte les met en avant : **sept au plus**, un anneau **vert** avec ✓ (adapté) ou **orange** avec ! (à vérifier), avec leur indicatif seul (le nom est dans la fiche), jamais rouge ni gris ; la vue garde l’arrivée et ces terrains. Toucher un terrain ouvre sa fiche (état, distance de l’arrivée, motifs, carburant de dégagement) et « Proposer à Carburant » le rend à Carburant, qui le **propose** : rien n’est pris d’office, c’est vous qui appuyez sur « Prendre » dans Carburant. Une case « Terrains de dégagement proposés » du panneau des couches les masque (décochée, elle le reste jusqu’à la proposition suivante). La liste vient de cet appareil seulement (jamais du dépôt) et ne se dessine que pour l’arrivée du vol montré.
**Un point dont la position est inconnue sur cet appareil.** Un point lu dans X-Plane du poste (le repli de recherche de points) n’a pas de position dans le vol déposé : elle ne quitte jamais ce poste. Sur ce poste, la carte la retrouve et le trace comme les autres (son infobulle dit « X-Plane, local ») ; sur un autre appareil, elle ne trace jamais comme certain ce qu’elle ne sait pas : le tronçon qui mène à ce point est en **pointillé gris**, une note dit « Position de ALLRY inconnue sur cet appareil », et le profil et la coupe météo sont « indisponibles sur cet appareil » (pas de dessin à travers le trou). Les marques NM reprennent après le trou à la distance du vol calculée par Carburant. Les heures de passage reprennent de même après le trou (sinon aucune : jamais une heure fausse).

**Les itinéraires proposés.** Quand Carburant calcule ou contrôle une route (« Calculer A → B », « Contrôler »), la carte dessine les itinéraires proposés : celui qui est pris en plein, les autres estompés, celui que vous survolez dans la liste épaissi, les tronçons fautifs en rouge. Sur une carte seule, la petite liste montre d’emblée le premier itinéraire (tracé surligné, ligne marquée) : touchez un autre tracé ou une autre ligne pour changer ce choix, puis « Choisir cet itinéraire » (toujours actif) le prend : Carburant le reprend comme son bouton « Prendre ». La carte d’un autre vol ne dessine rien. Quand le moteur dit ce qu’il a vérifié d’un tronçon, le tracé le montre : plein = contrôlé, tireté = incomplet, pointillé = repli, rouge = erreur ; la petite liste donne la clef. Le trait a l’épaisseur de la route du vol : le choisi en plein, les autres estompés. Il dit la nature du tronçon quand Carburant la donne : une voie en plein avec son nom le long du trait, un direct (DCT) en tirets, une route libre (FRA) en pointillé, une SID, une STAR ou une approche dans la teinte des procédures, une faute en rouge, et un trait plus fin quand le tronçon n’est pas contrôlé en entier. Les points de l’itinéraire choisi sont marqués et nommés (l’entrée, la sortie et les changements de voie toujours, les autres quand la place le permet). Une légende repliable est dans la liste, et dans la légende de la carte ; survoler un tracé sur la carte le surligne.

**Le détail et l’âge des propositions.** La fenêtre des itinéraires proposés est la même à côté de Carburant et sur la Carte seule : elle garde la ligne dont vous avez ouvert le détail (itinéraire, distance, niveau, écarts), quel que soit l’écran où vous la regardez, et dit l’heure du calcul (« Calculé à 14:32Z ») ; elle dit « Périmé » avec « Recalculer » (au lieu de disparaître) quand le cycle AIRAC a changé, que la base a changé ou, pour une route par les NAT, le lendemain. À côté de Carburant, c’est le bouton « Choisir » de Carburant qui prend l’itinéraire.

**Les routes NAT que le vol ne peut pas prendre.** Avec un vol, la carte met en retrait (plus pâle, sans les niveaux) les routes NAT du jour qu’il ne peut pas suivre : une route de l’autre sens (ses niveaux sont vers l’ouest, le vol va vers l’est, ou l’inverse), ou dont la fenêtre de validité ne contient pas l’heure à laquelle le vol arrive à son entrée (le bout ouest pour un vol vers l’est, le bout est vers l’ouest). Une route que le vol suit n’est jamais en retrait. Quand l’itinéraire affiché contient la liste des routes que le calcul a écartées, la carte met en retrait exactement celles-là (une seule vérité avec Carburant) ; sans cette liste, elle juge elle-même : l’heure est celle du départ que le calcul a pris (les itinéraires proposés), sinon celle du vol ; sans l’une ni l’autre, seul le sens compte ; une fenêtre qu’on ne sait pas lire n’écarte que le critère de l’heure ; sans vol, rien ne change.

<a id="maps-procs"></a>**La piste et les procédures choisies.** Ce que vous avez choisi dans Carburant (piste, SID, STAR, approche) se trace par-dessus la route, de sa couleur et de son épaisseur : la SID, la STAR et l’approche, depuis le seuil de la piste de départ jusqu’au premier point de la route, et du dernier point de la route jusqu’au seuil de la piste d’arrivée. Les transitions sont en tirets ; l’approche interrompue n’apparaît que de près, avec les noms des points de l’approche : en pointillé gris, son nom, « approche interrompue », écrit dessus ; quand la fin de la STAR et le début de l’approche ne se rejoignent pas (aucun point commun), aucun trait ne les relie et les notes de la feuille le disent (« Aucune liaison publiée entre … »), et ses deux bouts sont nommés à toute échelle ; une procédure dont l’ordre des points est inconnu n’est pas tracée, ses points sont dessinés seuls avec leur code ; un tronçon sans point (une montée sur un cap, par exemple) est un court trait le long de son cap, puis des tirets jusqu’au point suivant ; un virage à rayon constant est un arc. Quand la SID ne rejoint pas un point de la route, un tireté droit la raccorde à la route (de même pour la STAR). Une procédure lue en partie dont le tracé est connu se trace et compte dans la distance : ce qui n’a pas été lu, en particulier le tronçon jusqu’à la piste, est en tirets et compté en ligne droite ; ses points n’entrent pas dans le fichier du plan de vol écrit pour le simulateur. Lue en partie sans tracé, elle n’est pas dessinée. Une procédure que vous n’avez pas choisie n’est jamais dessinée, et la liste des couches n’a pas de case pour elle. Les noms des terrains et les cartouches des balises s’écrivent par-dessus ces tracés ; une étiquette ne se pose jamais là où le tracé la traverserait. Le nom de la procédure s’écrit seul sur son tracé, suivi, en gris, d’UN état au plus : « à vérifier » (une SID, une STAR ou une approche en doute, choisie à la main dans Carburant et tracée en pointillé) ou, à défaut, « périmé » (une donnée gardée après son cycle) ; l’origine de ses données (X-Plane, Little Navmap) se lit dans la fiche du terrain. Les points de la SID et de la STAR de votre vol sont nommés à toute échelle, comme ceux de la route, quand une place est libre : d’abord le point où la procédure rejoint la route (sauf si la route le nomme déjà), puis l’autre bout, puis les points intermédiaires dans l’ordre du tracé, jamais un nom du milieu seul ; aucun nom sur le terrain lui-même, qui porte déjà le sien ; ces noms laissent toujours lisibles le nom et l’anneau des terrains de votre vol, les points de la route, TOC et TOD, avec un écart visible, et glissent le long du trait jusqu’à une place libre (sans place, le nom se pose au bout du trait, côté jonction) ; l’approche garde la règle du zoom. Dès la vue régionale (réglable dans la page des seuils), chaque point affiche ses contraintes ; le nom de la procédure s’écrit à toutes les échelles, par-dessus le reste, comme sur les cartes de procédures : l’altitude **soulignée** veut dire « au moins », **surlignée** « au plus », les deux « exactement », « 5000–7000 » « entre les deux » ; « ≤ 220 kt » est la vitesse à ne pas dépasser. Sous le profil vertical, les points de la SID et de la STAR de votre vol sont nommés comme ceux de la route, après eux, là où il reste de la place (quand elle manque : d’abord un point qui porte une contrainte dessinée, puis la jonction avec la route, l’autre bout, les points intermédiaires) ; le nom de la procédure s’écrit sur son tronçon, comme celui d’une voie ; les points de l’approche n’y sont pas nommés. Le profil vertical suit le même chemin et montre ces contraintes comme des paliers (flèche vers le haut : au moins, vers le bas : au plus, point : exactement, barre : entre deux altitudes) ; leur texte prend une place libre ou se tait, jamais par-dessus le nom d’un espace, TOC / TOD ou un palier ; les distances, les heures estimées et le curseur sont mesurés sur ce chemin. La carte ne modifie jamais ce choix : touchez un terrain de la route, sa fiche donne la piste et les procédures choisies, avec un bouton « Changer » qui ouvre Carburant sur la ligne à modifier ; un lien « Source » ouvre dans un nouvel onglet la page publiée de la procédure (eAIP du SIA), un lien « Carte SID » (départ), « Carte STAR » et « Carte APP » (arrivée) ouvre la carte publiée de la procédure (PDF) pour vérifier le tracé, et pour une procédure lue ailleurs le nom de son document s’affiche au survol de la ligne.

<a id="maps-rwy"></a>**Les pistes.** De près, chaque piste de chaque terrain dessiné a son numéro derrière son seuil et une petite flèche au-delà, dans l’axe, pointée vers le seuil (jamais sur la piste ; si elle tombe sur le symbole d’une balise, elle recule le long de l’axe jusqu’à le laisser libre), et le terrain affiche son nom à côté de son code (« LFPO Paris-Orly ») ; en vue VFR, une piste dont la main du tour de piste est connue n’a que son numéro, la flèche de main le dit ; la piste choisie dans Carburant en gras dans la couleur de la route, au départ comme à l’arrivée, les autres fines. Elles n’apparaissent qu’à partir du zoom réglé par la compagnie (Réglages › Administration, « Zoom des seuils de piste », 11 sans réglage) ; en dessous, rien. Dans « Choisir sur la carte », toutes les pistes du terrain se dessinent ainsi, la choisie en gras ; les dessins du choix passent au-dessus des étiquettes du fond, estompées.

**Le sens d’une voie.** Un tronçon de voie aérienne à sens unique garde son cartouche avec une pointe dans le sens permis, à tout zoom : la pointe prolonge le cartouche et en est séparée par un trait blanc ; un tronçon à double sens, ou dont la source ne dit rien, n’en a pas. L’infobulle du nom de la voie dit « sens unique LMG → NEPIX » ou « double sens ».

<a id="maps-choose"></a>**Choisir sur la carte.** Le bouton « Sur la carte » d’un côté de Carburant (départ ou arrivée) ouvre la carte sur ce terrain — de même que « Choisir sur la carte » sur la fiche du terrain de départ ou d’arrivée (touchez sa pastille ; pleine largeur sur un téléphone) : la feuille s’ouvre dépliée (« Terminer » reste au pied, toujours visible), le fond de carte et les couches s’estompent, la vue se cale sur le terrain et ses procédures compatibles avec votre choix, à 40 NM autour de lui, le terrain au centre (les entrées lointaines restent hors cadre ; une procédure choisie qui sort de la vue l’élargit à elle seule) ; dès l’entrée, toutes les procédures (SID, ou STAR et approches) sont dessinées, chacune avec son **numéro** dans une pastille sur son tracé et sur sa ligne, et sa teinte (les huit teintes dans l’ordre, la neuvième reprend la première) : **un toucher choisit**, sur le tracé, la pastille ou la ligne. La procédure choisie prend la couleur de la route et sa ligne dit « choisie pour le vol » ; en toucher une autre de la famille la remplace ; on ne la retire que par « Aucune » (les autres restent dessinées, estompées). Pour les pistes, la première ligne est « Toutes » ; une piste choisie ne laisse que les procédures qui la desservent (les numéros ne changent pas), et en changer garde les choix qui desservent la nouvelle piste et retire les autres, avec une ligne pour chaque retrait ; choisir une procédure qui ne dessert qu’une piste choisit cette piste (« Piste 27 · celle de BRAVO 3A »). En tête du bloc de données, votre sélection en une ligne par famille (« Piste 31 · ↑ 12 kt », « OKRI5L », « I31 via IAF1 ») ; toucher le nom d’une famille (« Piste », « STAR », « Approche ») mène à son groupe et le déplie. Dessous, les trois familles à la fois — la piste, la SID (au départ) ou la STAR, l’approche (à l’arrivée) — en lignes serrées : trois touchers dans l’ordre qui vous convient. Chaque choix réduit les deux autres familles à ce qui lui est compatible ; le reste est replié sous une ligne fine « N autres · Toutes », qui le déplie marqué ⚠ (on peut toujours le choisir). Les SID qui sortent et les STAR qui entrent sur la route que vous avez tapée viennent d’abord, sous « Vers votre route » ; les autres suivent, marquées « sortie LACOU » ou « entrée OKRIX ». Sur une route directe (aucun point ni aucune voie entre les deux terrains), rien de tel : elles se classent par leur direction vers l’autre terrain, « Vers LFPO » au-dessus des mieux orientées (à moins de 60°), une petite flèche dans le sens du vol sur chaque ligne. « Aucune » est offerte sous chaque titre tant qu’elle n’est pas votre choix ; choisie, elle devient un état (« Aucune · choisie pour le vol », sans bouton) qu’une procédure choisie ensuite remplace. Les procédures qui ne diffèrent que par la piste (OKRI5L, OKRI5R) forment une seule ligne « OKRI5 » avec ses pistes en petites étiquettes : la toucher choisit la famille et réduit les pistes, toucher une piste choisit la procédure. Les approches se lisent par leur libellé court (« ILS 06 », « RNP 06 », sans étiquette de piste puisque le libellé la dit, le même sur la carte ; le nom publié au survol) ; sous l’approche choisie, « Sans transition » puis ses transitions, dont les segments d’approche initiale que le SIA publie pour toute la piste (« via ODILO 1A »), dans la teinte de leur finale ; une STAR choisie ne laisse que les transitions qui partent d’un de ses points (sinon la transition revient à « Aucune ») ; une transition qui ne rejoint pas la finale sur un point commun s’y raccorde en tireté. Quand l’approche choisie ne reprend pas la fin de la STAR choisie, la liste le dit sous elle, avec la phrase de la note sous le profil : « Aucune liaison publiée entre … et … » ; elle se tait quand l’une des deux n’entre pas dans le chemin (lue en partie, sans tracé). Chaque procédure écrit son nom près de sa pastille s’il y a la place. La procédure choisie prend la couleur et l’épaisseur de la route et garde son numéro ; sa ligne est un état (« choisie pour le vol »), sans bouton : on change d’avis en en choisissant une autre, ou « Aucune ». La procédure survolée ou touchée passe au-dessus de tout, avec son nom complet ; survoler une ligne de n’importe quelle famille surligne son tracé, survoler un tracé surligne sa ligne ; « périmé » (gris) : lue sous un cycle antérieur. Le code du terrain reste écrit par-dessus les procédures ; les numéros de piste prennent leur place avant les balises, qui leur cèdent ; un numéro qui tomberait sur un cartouche n’est pas écrit (la flèche reste). Chaque piste affiche le vent du METAR déjà connu, dit en mots : « face 12 kt · travers 6 kt », ou « arrière 12 kt » (souligné), en vert, en orange ou en rouge selon le vent arrière et le travers ; la piste la mieux orientée (le plus de vent de face, puis le moins de travers) est en tête, le vent arrière passe après ; l’infobulle donne le détail et le côté d’où vient le vent (← de droite, → de gauche) ; sans METAR, rien et l’ordre habituel. Un toucher sur une piste la pose (en gras) ; un toucher sur une procédure, sur sa ligne ou sur la carte (le tracé le plus proche dans la cible du doigt, même là où plusieurs tracés convergent), la choisit ; rien n’est encore écrit. Une procédure qui ne sert qu’une piste la choisit si aucune ne l’est ; sinon une ligne sous le groupe propose la correction, d’un toucher : « OPAL2E sert la 25 — Passer en 25 », ou « OKRIX5A ne sert pas la 07 — Choisir OKRIX5B ». « Terminer », la croix ✕ ou Échap vous ramènent à Carburant avec tout ce que vous avez choisi ; Carburant l’écrit et dit ce qui a changé ; la carte n’écrit rien. Pour renoncer sans rien rendre : « ← Carburant » en haut.

<a id="maps-consult"></a>**Voir les procédures d’un autre terrain.** Sur la fiche d’un terrain où rien ne s’écrit dans le vol — votre dégagement, ou tout autre terrain que le départ et l’arrivée —, la fiche offre « Voir sur la carte » ; une fois une procédure affichée, la ligne « Dégagement » ou « Consultation » la nomme ; jamais « Changer » ni « Choisir sur la carte ». Le bouton ouvre la même liste que « Choisir sur la carte », sur ce terrain : un toucher **affiche** une procédure, et une seule à la fois (en afficher une autre retire la précédente, tous terrains confondus) ; rien n’est écrit dans le vol, rien n’est rendu à Carburant. Après « Terminer », la procédure reste dessinée, dans la teinte de son numéro, sous un bandeau en haut de la carte : « Consultation : LFMT · ILS 30R — dégagement », ou « — hors de votre vol » pour un autre terrain. Elle n’entre dans aucun calcul (carburant, coupe, temps). La croix ✕ du bandeau la retire ; fermer ou désépingler la fiche du terrain aussi, ou en épingler un autre. Le bouton « Sol » est sur la fiche du dégagement, et sur celle d’un autre terrain dès que son sol est connu ; il ouvre la liste des voies, et la couche le dessine de près comme celui du départ.

**Le tour de piste.** Les tours de piste viennent de la carte VAC du terrain sur ce poste : ses tracés relus, sinon les tracés trouvés par le lecteur, dessinés sur les mêmes terrains que ses points de report et sous leur propre case « Tours de piste VFR » (décochée d’origine en vue IFR, comme celle des points), et les mains lues, en flèches ; un terrain sans tracé relu ni trouvé ne montre que ses mains. La Carte ne lit plus de fichier d’extraction. Les tracés suivent le zoom : les tours de piste, leurs pointes, les flèches de main et les étiquettes n’apparaissent qu’à partir du zoom des seuils de piste ; en dessous, les itinéraires restent en trait fin avec les points de report, et plus loin rien de VFR, sauf pour le terrain que vous avez épinglé ou que vous survolez : il garde ses points de report, leurs liens et ses itinéraires en trait fin. Les tracés passent sous les terrains, les pistes, les balises et la route ; tous les textes passent au-dessus, sur leur fond pâle ; l’étiquette du terrain n’est posée que si un élément VFR de ce terrain est dessiné dans la vue. Tout tracé est en trait plein : épais pour un tour de piste, fin pour un itinéraire ; noir pour les avions, vert pour les hélicoptères, violet pour un départ, quelle que soit la voilure. Quand une piste est choisie pour le vol, les tours de piste des autres pistes sont gris, sous ceux de la piste choisie (« tour d’une autre piste » dans la légende, après une pastille grise) ; « piste 05 » garde 05L et 05R. La flèche de main d’une autre piste est grise de même. Le DME d’un ILS dessiné n’a pas de boîte à lui : celle de l’ILS dit « (D) » et l’indicatif, l’infobulle du DME donne son canal. Quand le coin de l’ILS est pris (numéro de piste, flèche), sa boîte se pose plus loin le long de l’axe de la piste, vers l’extérieur. Il porte une étiquette, « rôle · cote » (« départ », « arrivée · 1100 ft (1000) ») ; le type d’aéronef est un signe (hélicoptère, avion, planeur, remorqueur, ULM) à l’encre du tracé, 22 px de haut, couché le long de son trait, le nez dans le sens du tour quand ce sens est connu (main lue ; un départ, nez vers son bout éloigné du terrain, une arrivée vers le terrain), sinon droit ; sans fond, posé à même le trait ; le tracé pour tous les types reste nu, posée là où elle se lit, au-dessus des traits, jamais sur un numéro de piste, une flèche, une bande de piste ni une autre étiquette ; celle d’un tour de piste se pose à cheval sur son propre trait, le signe sur le trait et le texte à côté (« départ » aussi), le long de sa vent arrière si possible ; sans place, elle glisse le long de son trait, puis le signe reste seul, sans le texte, et la fiche dit la cote ; s’il reste à vérifier, l’étiquette du terrain le dit (« VFR, à vérifier »), et la légende sous « Tours de piste VFR » nomme ce qui est dessiné (les encres en trois pastilles : noire, verte, violette). Un tracé trouvé porte sa cote quand le lecteur l’a lue (« 1100 ft (1000) » : l’altitude, puis la hauteur), et la fiche lui donne une ligne (« Tour de piste : main droite (tracé lu sur la VAC) · piste 23 · altitude 1100 ft · hauteur 1000 ft ») ; sans aucune cote connue, la fiche dit une fois « Altitude du tour de piste non lue. Consultez la VAC. » ; quand deux légendes d’un même tracé, pour des types d’aéronefs différents, portent des cotes différentes, aucun nombre n’est montré et la fiche dit « Altitude du tour de piste : plusieurs valeurs selon le type d’aéronef, lisez la carte. ». Dans le contenu du terrain : si sa carte VAC n’est pas sur ce poste, « Tour de piste non lu pour ce terrain. Consultez la VAC. », où « Consultez la VAC » ouvre la VAC : le lanceur la garde, la lit et la cale, et ses mains viennent avec la lecture, sans autre geste ; pendant la lecture, « Tour de piste non lu pour ce terrain : VAC gardée sur ce poste, calage en cours. » ; gardée et non lue, la ligne dit son état et sa cause, les mêmes que dans Maintenance › Cartes (« lecture échouée » et sa raison, « pas encore lue », ou la lecture des PDF absente du lanceur et ce qu’il faut faire) ; le geste est sur la ligne de la VAC dans « Cartes », et sur la ligne du tour de piste seulement quand la VAC n’y a pas de ligne ; lue sans aucune main trouvée (ou une mise en page du tour non reconnue), « Main du tour de piste non trouvée sur la VAC de ce terrain. Consultez la VAC. », avec le même lien ; lue, sans main ni tracé, « Tour de piste non lu pour ce terrain. Consultez la VAC. » : la Carte ne conclut pas d’elle-même à une main gauche . Sans lanceur, rien n’est dessiné. La Carte n’invente jamais un circuit. **Tracés relus de l’auteur (SOG-0889 (a)).** Quand la carte VAC du terrain a été relue par l’auteur sur ce poste (lanceur), la Carte dessine ses tracés tels qu’ils sont publiés : sous-chemins ouverts, jamais joints, fermés ni lissés, avec les flèches que l’auteur a posées (aucune n’est inventée), l’altitude sur le tour de piste quand elle est publiée ; la ligne du contenu du terrain dit « relu sur la VAC », la main (gauche ou droite, seulement quand la VAC la publie), la piste, l’altitude et la hauteur. Pour ce terrain, le tracé relu passe avant les tracés trouvés : jamais les deux. Une VAC qui a changé depuis la relecture ne rend aucun tracé relu. L’avertissement de la fiche et l’étiquette sur la carte parlent de ce qui est dessiné : si seuls des tracés relus sont montrés pour le terrain, « La carte VAC fait foi. » et « VFR, relu » ; si un élément extrait est montré aussi (séquence, point, tracé trouvé), la phrase entière « Extrait des cartes VAC, à vérifier… » et « VFR, à vérifier » restent (le plus prudent l’emporte) ; si rien n’est extrait ni relu, ni l’une ni l’autre. « Relu » ne veut pas dire « garanti » : la VAC fait foi dans tous les cas. **Terrain de Bosnie-Herzégovine :** le tour de piste ÉCRIT dans la fiche AD 4 que vous avez déposée est dit sur une ligne : le côté publié (« côté nord » : un côté n’est pas une main), l’interdiction de virage et la hauteur, dans l’unité publiée, puis « autres consignes dans le texte publié » quand tout n’est pas classé ; sous la ligne, la source avec l’amendement de la page lue, et le pli « Texte publié » qui porte la phrase telle qu’imprimée (en anglais, jamais traduite). Un texte sans fait lisible dit « consigne à lire dans le texte publié » et son pli est ouvert. Ce n’est pas une garantie de l’AIP : consultez-le. **Lecture de la VAC (en cours, à vérifier).** Quand la carte VAC du terrain est lue sur ce poste, la fiche dit la main de chaque piste : « Tour de piste : 32 main gauche · 28 main droite · 14 non lu (lecture en cours, à vérifier sur la VAC). Consultez la VAC. », la piste de votre vol en tête ; deux mains publiées : « main gauche de préférence, main droite possible », ou « main gauche et main droite ». Cette lecture ne dessine rien : la VAC ne donne pas de tracé. Sans aucune carte publiée pour le terrain, la fiche dit la main gauche réglementaire : « (réglementaire, rien de publié) ». Cette main vient de SERA.3225 c) (règlement d’exécution (UE) n° 923/2012, consolidé du 15/02/2024) : voir [Textes de référence](#references-air). Sur la carte, en vue VFR, une courte flèche courbe dessine le dernier virage de chaque piste lue : partie du côté de la main, elle finit pointée vers le seuil, dans l’axe, et n’apparaît que là où la piste est dessinée ; deux mains : deux flèches pleines, la préférence se lit sur la fiche. C’est un symbole, pas un tracé : sa taille ne change pas avec le zoom. Le lecteur des VAC a plusieurs versions : une version validée sur des terrains de référence donne la main sans réserve (« Tour de piste : 05 main gauche ») ; une version lisible mais pas encore validée la donne avec « (lecture en cours, à vérifier sur la VAC) » ; une VAC lue par un lecteur plus récent que la suite n’est pas montrée : « Tour de piste non affiché : la VAC est lue par un lecteur plus récent que la suite. Consultez la VAC. ». « Tour de piste non lu pour ce terrain. » ne se dit que d’une VAC vraiment pas lue. L’étiquette du terrain sur la carte parle de tout ce qui est dessiné en VFR (points, séquences, tracés, mains) : « VFR, à vérifier » dès qu’un élément vient d’une lecture automatique non validée ; « VFR, relu » quand tout a été relu par une personne ; aucune étiquette quand la main vient d’un lecteur validé, seule ou avec des tracés relus.

<a id="maps-ground"></a>**Le sol d’un terrain.** Le bouton « Sol » de la fiche du terrain, ou le bouton « Sol : chercher une voie de circulation, un poste, une attente » (une liste) de la colonne de boutons de la carte (elle apparaît quand la vue montre le départ ou l’arrivée du vol, à partir du zoom 11), ouvre la liste de ses voies de circulation, de ses postes de stationnement et de ses points d’attente : un champ filtre par nom (sans casse ni accent), des puces choisissent la nature, et survoler ou toucher une ligne la surligne sur la carte (le toucher la cadre). Sur la carte, un toucher sur une voie ou un poste ouvre sa ligne ; un toucher ailleurs dans le terrain (entre les pistes et les voies) ouvre la fiche du terrain, et le départ et l’arrivée du vol se touchent sans viser : la zone sensible fait 44 px de large à tout zoom et passe avant toute autre chose sous le doigt. La couche se dessine de près (voies et leurs noms, attentes (cartouche rouge à lettres blanches) à partir du zoom 13, postes à 16) ; un nom qui n’a pas trouvé de place est marqué « non dessiné » dans la liste. Le sol se lit avec les procédures du terrain : tant qu’elles ne sont pas lues, le panneau le dit et renvoie vers les procédures ; une fois lu, il indique la date de lecture. Données © contributeurs d’OpenStreetMap, ODbL. Si la lecture du sol a échoué, le panneau le dit avec sa raison et propose « Réessayer » (la lecture du sol seule, sans relire les procédures). La piste est l’élément le plus fort du terrain : une bande large et opaque d’un seuil à l’autre (noire le jour, blanche la nuit, au pointillé d’axe inversé), peinte au-dessus des voies et sous votre route et le nom du terrain ; les voies sont plus fines et plus pâles, et leur nom ne se pose jamais sur la bande ni sur le trait rouge d’un point d’attente (il se déplace le long de sa voie, et ne saute que faute de place : le point d’attente passe avant le nom).

**La loupe : chercher un lieu.** La loupe de la colonne de boutons ouvre un champ : tapez un code ou un début de nom (« LFMT », « toul »), et la carte propose des terrains, des hélistations, des balises, des points et des villes de la base. Un choix centre la carte sur le lieu et y pose un repère rouge ; « Fiche du terrain » ouvre la fiche d’un terrain, « Ajouter à la route » (avec un vol) l’insère là où il rallonge le moins la route ; un lieu déjà sur la route (son départ, son arrivée, un de ses points) laisse ce bouton éteint, la raison écrite dessous. Échap, ou la croix, ferme la loupe et retire le repère. Sans base aéronautique sur ce poste, la loupe le dit, avec le même geste que Carburant, au lieu de « Aucun lieu trouvé ». Les espaces (R, D, P) ne se cherchent pas encore.

<a id="maps-coverage"></a>**La couverture.** La couche « Couverture » (la liste des couches, éteinte au départ, allumée seulement par sa case) colore les terrains selon ce que cet appareil sait donner de leurs procédures : **vert**, elles sont détenues (publiées, saisies à la main ou lues sur ce poste) ; **orange**, elles sont détenues mais lues en partie (des pages non lues, des fiches à vérifier : la fiche du terrain dit combien) ou elles se lisent à la demande (la France par l’eAIP du SIA, un État dont les tables sont lisibles, un terrain de la base locale de Little Navmap) ; **rouge**, rien de lisible (images seules, texte en prose, rien sur ce poste). La légende (la pastille « i » du bloc de données) donne une ligne par couleur tant que la couche est montrée. Seuls les terrains visibles sont interrogés. Touchez un terrain : sa fiche ajoute une ligne avec la pastille, le niveau et la raison (« périmé » si les procédures détenues datent d’un cycle antérieur, puis le nombre de SID, de STAR et d’approches détenues). Quand l’appareil ne sait pas donner cette information, la couche n’est pas proposée.

<a id="maps-weather"></a>**Le profil et le curseur.** Dans le bloc de données sous la carte, le profil vertical coupe la route de bout en bout : le relief, les espaces
aériens où vous entrez à l’altitude prévue, et la trajectoire du vol en violet. Faites glisser le doigt sur le profil :
un curseur bleu le suit, et le même curseur se place sur la carte. Touchez la route sur la carte pour le placer là. La
ligne sous le profil dit ce qu’il y a sous le curseur : distance depuis le départ, altitude prévue et altitude du relief (toutes deux au-dessus de la mer, AMSL), hauteur au-dessus du sol (leur différence),
et l’espace aérien où vous êtes à ce moment-là. Sous la carte, ce bloc de données montre le profil ; la liste des
espaces d’un point ou les points de report d’un terrain s’y ouvrent à sa place quand vous les demandez, et le profil
revient à leur fermeture. La pastille en forme de nuage, (les trois pastilles — profil, nuage, « i » — sont toujours dans la ligne du haut, à droite ; celle qui n’a rien à montrer est seulement grisée) le remplace (la pastille du profil le ramène) par la coupe météo le long de la route
(vent, température, nuages, givrage) à l’altitude du vol ; la coupe suit le même curseur, et un toucher dessus le déplace. Le bouton « Météo de la route » est le seul geste : il montre la prévision déjà gardée, sinon il la lit, puis nomme le modèle choisi par le milieu de la route (« Météo de la route · AROME 12 h ») ; quand le run a plus de 12 h (prévision gardée sur l’appareil, hors connexion), son âge est dit en mots, en alerte (« AROME, run du 29/11 à 12 h UTC (il y a 28 h) ») ; ce nom s’écrit sur une ligne au-dessus de la coupe, pas seulement dans l’infobulle du bouton ; dès l’appui, la feuille dit « Lecture de la météo de la route… » avec les secondes écoulées et le bouton est occupé (dix appuis font une seule lecture) ; la lecture s’arrête au bout de 20 s ; la fin est toujours dite : la coupe, ou la raison (hors ligne, limite du jour, plus de 20 s, réponse HTTP, rien reçu, vol sans niveau) avec « Réessayer ». La dernière pastille, « i » (grisée tant que le dessin n’a pas de légende), ouvre par-dessus le profil sa légende (ce que sont chaque trait, bande et repère) ; glisser le doigt sur la coupe déplace le curseur comme sur le profil. Le profil et la coupe sont dessinés à la hauteur exacte du bloc, leur axe des distances toujours visible : sur un bloc bas ils suppriment des étiquettes de niveaux, jamais l’axe.

<a id="maps-profile-spaces"></a>**Les espaces du profil.** Le profil ne montre que les espaces où entre le chemin vertical prévu (à 500 ft près) ; des secteurs d’une même famille qui se recouvrent (les CTA de Dublin) n’y font qu’une enveloppe, nommée par la famille ; la route libre (FRA) et les zones W ou de recherche météo n’y paraissent que si la couche « Autres espaces » est allumée ; au plus sept espaces y sont nommés, les autres dans la liste du dessous. Les voies aériennes que la route suit y sont des blocs nommés (« UN460 », plancher – plafond) : là où un espace de classe plus haute (A à D) les recouvre, c’est lui qui est dessiné, pas la voie ; un espace de classe F ne recouvre rien. Les espaces de classe E, F et G sont dessinés en fond léger et nommés en dernier, pour ne pas cacher le reste.

**Les espaces selon le zoom et la complexité.** L’affichage ne dépend que du zoom et du cran de complexité : tous les espaces, grandes familles (FIR et UIR, TMA et CTA, CTR) comprises, se lisent dans le couloir du vol tant que « Autour du vol seulement » est cochée, sur toute la vue sinon (les notes le disent, et comment en voir plus) ; chaque famille apparaît à son seuil de zoom, qu’un cran de complexité décale d’un niveau. La taille de la feuille ne change rien. Les FIR n’existent dans les bases publiées que pour la France.

**La fiche d’un espace.** Touchez un espace — son bloc dans le profil, ou sa ligne dans la liste des espaces d’un point de la carte (pas de survol : un doigt n’en a pas, et des conditions tiennent sur plusieurs lignes) — et sa fiche s’ouvre : nom et type (un P dit « interdit »), limites, activation publiée (AZBA, NOTAM), horaires et conditions de l’AIP quand la base les contient, organisme et fréquence, source et date. Une ligne franche reste pour les zones R, D, TSA et TRA : « activité réelle non connue : horaires publiés seulement (ni NOTAM ni AZBA lus) ». Sept lignes, puis « n autres ». La base actuelle du SIA ne contient pas encore les horaires ni les remarques : la fiche le dit. Dans le profil, un premier appui sur un bloc le choisit (il est surligné, son nom et ses limites s’affichent sur le profil avec un bouton « Fiche ») ; un second appui sur ce bloc, ou le bouton, ouvre la fiche ; un appui ailleurs ne choisit rien : le profil n’est jamais remplacé sans geste explicite. La fiche garde la pile des espaces du point : des blocs plancher → plafond sur l’échelle des niveaux, cadrée sur leurs limites (jamais vide), le choisi surligné ; un appui sur un bloc change la fiche. Elle est à côté de la pile en vue large, dessous au téléphone, où la pile reste en haut pendant que la fiche défile.

**Dans la fiche d’une zone R, D ou P.** À côté du code, le nom usuel tel que publié (« R 12 — MONT SAINT MICHEL ») ; puis, quand la base les contient, la nature du danger et l’organisme avec les conditions de pénétration (ENR 5.1 du SIA : français puis anglais dans la même cellule, tels que publiés, jamais traduits), les horaires, les conditions et remarques de l’AIP, l’organisme et la fréquence, et la source avec le cycle du texte. Une zone d’openAIP est dite « communautaire ». Un champ que la source ne donne pas n’affiche rien : jamais d’horaire inventé.

<a id="maps-profile-zoom"></a>**Zoomer le profil.** Pour lire le profil avec précision, resserrez-le sur une partie du vol : pincez-le à deux doigts (le milieu des doigts reste en place) et glissez à deux doigts pour déplacer la fenêtre ; un seul doigt reste le curseur de lecture. L’échelle des altitudes se recale sur ce que la fenêtre montre (c’est là que vient la précision), les repères de distance (NM) se resserrent avec elle, et les points hors fenêtre ne sont pas posés. Un double toucher revient au vol entier, tout comme le bouton « Vol entier », qui apparaît dans la ligne du haut tant que le profil est zoomé. Sur un écran : la molette zoome autour du pointeur (avec Ctrl, toujours ; sans Ctrl, sauf si le profil défile avec la page ; le panneau latéral de Carburant reste en place, la molette y zoome aussi), la molette horizontale déplace la fenêtre resserrée, un glisser aussi (vol entier : le glisser est le curseur de lecture), Maj + glisser trace un rectangle sur les distances et le zoome, un double clic revient au vol entier. Le zoom se garde tant que la page reste ouverte et que la route ne change pas ; il n’est jamais enregistré. La coupe météo se zoome de la même façon (mêmes gestes, même bouton « Vol entier ») et la fenêtre est la même pour les deux : zoomez sur l’un, passez à l’autre avec la puce, vous retrouvez la même portion du vol ; la coupe recale aussi son échelle de hauteur sur ce qu’elle montre.

**La mission du vol.** Quand le vol a une mission, la puce « Mission <identifiant> » est sur la ligne de la feuille, à droite de « Couches » : un toucher ouvre la fiche de la mission dans Carburant (la même puce que dans l’en-tête de Carburant). Sans mission au vol, il n’y a pas de puce.

**Un écran fixe.** Rien entre l’en-tête et la carte : la carte et le bloc de données remplissent l’écran, et rien ne défile que le contenu du bloc. Les boutons sont posés sur la carte : à droite, de haut en bas, « Modifier la route » (le crayon), « Recentrer », le mode de carte, « Modifier sur la carte » (les quatre flèches) et, en dernier, le plein écran (Échap en sort). « Couches » est sur la ligne de la feuille, à gauche de sa poignée, à côté de ce qu’il ouvre ; sans rien à dessiner, la feuille se réduit à cette ligne. Le bloc est une feuille : tirez sa ligne du haut (la petite barre ; à sa hauteur normale la ligne n’a pas de titre au-dessus d’un profil ou d’une coupe, seulement les trois pastilles) vers le haut pour
l’agrandir, vers le bas pour la réduire à cette ligne, ce qui laisse toute la hauteur à la carte ; un toucher sur la
ligne la réduit ou la ramène à sa hauteur normale.

**Six modes de carte.** Le bouton du mode, à droite de la carte, montre le mode choisi ; touchez-le pour voir les six
modes. « IFR bas » : voies aériennes basses, espaces aériens, altitudes minimales et balises. « IFR haut » : voies
hautes (UN…, UM…), espaces au-dessus du FL195. « VFR » : fond topographique avec les villes, espaces utiles en VFR,
points de report et obstacles. « Topo » : le fond OpenTopoMap (relief et courbes de niveau dans ses tuiles ; « © OpenTopoMap, © OpenStreetMap » sous le « i »), avec seulement les terrains, les villes et les obstacles, ni hippodromes ni RTBA ; la case « Courbes de niveau » est grisée sur ce fond (il a les siennes) ; si ses tuiles ne viennent pas, la Carte le dit (« fond topographique indisponible : fond de repli ») et reprend l’ancien fond avec le relief ombré et nos courbes (tous les 500 ft ou 100 m selon votre unité, les maîtresses chiffrées), la case agit alors ; une coche « Courbes de niveau » qui ne montre rien dit qu’elles ne paraissent qu’à partir du zoom 9. La case « Relief ombré » coupe le relief des vues qui en ont (VFR d’une carte de mission, fond de repli), la case « cadre » des degrés de latitude et de longitude est cochée dans les vues VFR et topographique.
« CAM » : vol militaire, l’IFR de votre niveau plus les axes de ravitaillement, les tracks NAT du jour, les zones R, D, P,
TSA, TRA, CBA et le RTBA à tous les niveaux.
« Auto » choisit selon le niveau de votre vol (IFR haut à partir du FL195). Le mode est gardé sur cet appareil.

**Plus vous zoomez, plus elle en dit.** De loin, la carte ne montre que les grands terrains, les voies et leurs noms.
En vous rapprochant : les points des voies (triangles et balises), le niveau minimal de chaque voie (« F195 »), puis
la distance du tronçon, sa route (« 097° »), les points de report et les obstacles. De près, chaque obstacle affiche sa hauteur au-dessus du
sol, et l’altitude de son sommet entre parenthèses (« 434 AGL (771) »). Un terrain se dessine selon ce que la base en dit : un aérodrome en herbe est un aérodrome, un terrain dont le statut n’est pas publié se dessine comme les autres ; les plates-formes ULM et les terrains d’usage restreint apparaissent de près, et se touchent dès qu’ils sont dessinés. Quand la place manque, le code d’un terrain cède aux points de la route, aux points de report et aux balises : il n’est pas écrit à ce zoom, son symbole reste, et un toucher ouvre sa fiche.

<a id="maps-layers"></a>**Les couches.** Le bouton aux calques, à gauche de la carte, ouvre dans le bloc de données, à la place du profil, la liste de ce qu’elle dessine (la croix ✕ ramène le profil). En premier, sous le choix du vol, le curseur « Complexité » : il agit comme si le zoom était différent, d’un niveau de zoom par cran (de −4 à +4) — moins de détails vers la gauche, plus vers la droite. Ce que chaque zoom montre est réglé par l’administrateur (Réglages, carte « Administration »). Puis la ligne « Terrains », sans case : les terrains sont toujours affichés ; dessous, leurs cinq signes, chacun avec son mot : piste revêtue, sans piste revêtue connue, plan d’eau, militaire ou privé, hélistation. Puis les familles
d’espaces (TMA / CTR, D / R / P, FIR, autres), voies basses et hautes, balises, points des voies, points de report VFR,
obstacles, altitudes minimales, villes, canevas, dégagement, noms des espaces, noms des voies. Cochez ou décochez : la
carte suit, et votre choix est gardé pour ce réglage sur cet appareil. « Tout remettre » revient au choix d’origine. En
tête, « Autour du vol seulement (plus rapide) », cochée d’origine en IFR, limite tout ce qui se lit autour du vol (espaces, voies, terrains, balises, points de report, villes, altitudes minimales, obstacles) au voisinage
du vol : le titre du volet finit alors par « autour du vol », et la puce « i » dit que rien n’est lu hors du couloir ;
décochée (« sinon toute la vue »), toute la vue est lue, à la même densité partout, filtrée par la seule complexité —
sauf une vue de plus de 3 000 NM de large, lue autour du vol quand même (la case le dit, avec sa raison). Décocher la case baisse d’un coup la Complexité si la vue est large (une ligne le dit) ; vous la remontez si vous voulez, et recocher rend celle d’avant. Vue de près, tout est
dessiné de toute façon.
Chaque élément de la carte a sa plage de zoom : les points de report VFR n’apparaissent que tout près, les CTR de
près, les TMA en vue moyenne, les FIR de loin. La taille de la carte compte aussi : sur un petit cadre (téléphone, volet
de la vue double) elle montre moins d’éléments qu’un grand au même zoom, comme si vous étiez plus loin (le zoom est
corrigé par la moyenne de la hauteur et de la largeur du cadre, 900 px sans correction). Sous son seuil, une couche cochée le dit sur la ligne sous sa case : « Couche masquée à ce zoom : zoomez. » (les voies hautes ; les villes, sous le seuil des villes moyennes). La ligne suit le zoom ; sa place reste tenue tant que la couche est cochée.

<a id="maps-airspaces"></a>**Toucher ou survoler pour en savoir plus.** Touchez, cliquez ou survolez le nom d’une voie, le libellé d’un espace ou
une barbule de vent : une petite bulle donne l’essentiel en deux lignes — pour une voie, le tronçon (point → point), sa
distance, ses routes, son plancher et son plafond ; pour un espace, son nom et ses limites en notation SIA (« TMA 8
AQUITAINE 2000|FL145 D »). Touché ailleurs dans un espace, le bloc de données sous la carte montre les espaces sous le
doigt, un ou plusieurs, à la place du profil : un graphique de niveaux, comme le profil vertical (une colonne numérotée
par espace, de son plancher à son plafond), puis la liste numérotée avec leurs limites, lue comme l’axe vertical : le plus haut en haut (le numéro 1 est l’espace au plafond le plus haut, à gauche du graphique), le plus bas en bas. Les FIR, UIR, SIV et secteurs de contrôle sans limites, comme tout espace de la surface au plafond, ne sont ni dessinés ni comptés (on ne les traverse pas) : leurs noms se lisent sur une ligne repliée « Aussi ici (n) » sous la liste et sur une dernière ligne grisée de la bulle de survol (« Aussi ici : FIR PARIS · SIV POITIERS »), la FIR ou le SIV à appeler sans colonne. La croix ✕, Échap ou un toucher
sur un endroit vide de la carte le ferment et le profil revient, un autre toucher sur des espaces le remplace ; déplacer
la carte le laisse. La carte ne bouge pas ni ne change de taille. La bulle de survol suit le pointeur, reste 5 secondes,
laisse la place à la suivante, et se ferme par un toucher ailleurs ou un déplacement de la carte. Sur une balise, la
bulle donne son type, son indicatif et sa fréquence ; quand plusieurs balises sont au même endroit, la carte garde la
plus utile (VOR, TACAN ou DME, puis NDB, puis ILS) et la bulle nomme les autres (« aussi ici : ILS 25L BG 109.9 »). Sur
le profil, le doigt ou la souris donnent de même les espaces traversés.

<a id="maps-vfr"></a>**Les points de report VFR d’un terrain.** Passez la souris sur un terrain : ses points de report et les séquences
tirées de ses cartes VAC s’allument (cercles nommés, traits entre les points). Sur la carte, un point de report n’affiche
que son code court (« NA », « E », « SE »…), pour que la carte reste lisible ; le nom long est dans la bulle et dans la
liste. Touchez le terrain : la carte se rapproche de ses points s’ils sont serrés, et le bloc de données sous la carte,
à la place du profil, donne la liste des points (code, nom long, restrictions), les séquences (avec la page de la VAC)
puis les consignes de la VAC, repliées page par page ; il défile si le contenu est long. Il reste ouvert pendant que
vous déplacez la carte : la croix ✕ ou Échap le ferment et le profil revient, un autre terrain le remplace. Toucher un
point de report ouvre de même le contenu de son terrain, ce point en tête. En mode VFR, les points du terrain de départ
et de celui d’arrivée sont montrés d’office. Une séquence est un trait plein et fin, lue par l’analyse ou relue par l’auteur (l’itinéraire relu remplace alors les séquences lues du terrain) ; une simple droite entre deux points de report, quand aucun tracé n’est lu, est plus fine et pâle ; le tiret est réservé aux variantes. Ces données sont extraites automatiquement des VAC : elles sont marquées «
à vérifier », ne sont pas l’itinéraire publié ; la carte VAC fait foi. Quand le terrain a été analysé à la main, le bloc
le dit, les routes affichent leur nom, leurs pistes et leurs conditions, un tracé lu suit la carte VAC et
une flèche marque un sens unique. Les points de report de la base sont toujours là, en noir pour les avions et en vert
pour les hélicoptères ; les séquences et les consignes des VAC s’y ajoutent une fois importées par l’administrateur
(Paramètres › Maintenance). Un point de report est une seule ligne dans la liste et une seule étiquette sur la carte, même si la base et la
carte VAC le nomment toutes deux : la ligne garde la description de la base et sa position publiée, et dit « position VAC à 1,2 NM » quand la
carte VAC le place à plus d’un demi-mille de là.

<a id="maps-started"></a>**En vol.** Une fois le vol démarré dans Carburant, la carte montre où vous devriez être (avion creux, « prévu
14:32Z ») et où vous êtes (avion plein, orienté à votre route, avec la trace volée en pointillé, depuis le départ, gardée au changement d’onglet). Dans les notes du bloc de données, sous le profil, une ligne dit l’écart : en avance ou en retard (minutes et NM), à combien de NM de la route, et
votre altitude contre celle prévue ; le profil montre les deux altitudes. De près, chaque point affiche son heure
estimée (ETA) sous son nom, sans jamais couvrir un terrain, en UTC (« 14:52Z »), l’heure locale entre parenthèses au départ et à l’arrivée. « Suivre » garde la carte sur votre position ; un déplacement de la carte l’arrête. Il n’est montré que lorsque la position est connue, et il apparaît non enfoncé : la carte ne bouge jamais seule sous votre doigt (seule exception : vous arrivez par la ligne « Vol en cours › Carte » de l’état, il se pose alors dès que la position est connue, si vous n’avez pas déplacé la carte). Si la position se perd puis revient, il revient enfoncé seulement s’il l’était et que vous n’avez pas déplacé la carte entre-temps. « Suivre » ne change jamais le zoom : quand l’appareil et sa position prévue (l’avion creux « prévu 14:32Z ») tiennent ensemble dans la vue, la carte se centre sur leur milieu ; sinon sur l’appareil, qui a toujours la priorité. Sans position (GPS
ou réseau non activés), il n’y a pas de bouton « Suivre » (ni grisé : il ne paraît que lorsque la position est connue), une notification le dit une fois, la ligne reste dans les notes avec un bouton « Activer la position » ; une position de plus de 2 minutes est grisée.
La ligne finit par la source de la position : GPS, réseau, IVAO, VATSIM, X-Plane ou Little Navmap. Les heures estimées sont aussi montrées pour un vol daté dans Carburant, avant son départ. Vol arrivé : la note « Arrivé » remplace la ligne et « Suivre » disparaît ; un déroutement est dit dans les notes.

**Le suivi du vol.** Pendant un vol démarré, un suivi se pose SOUS la carte (jamais dessus : il ne cache ni l’avion ni la route) : au téléphone une ligne — « LUGEN 5 min → 124° », le prochain point, le temps pour l’atteindre et la route qui suit, celle du plan de navigation —, qu’on touche pour la déplier (il part replié ; déplié, il replie le volet du bas à sa poignée, et ouvrir le volet le replie à sa ligne : un seul panneau déplié à la fois, la carte garde au moins la moitié de la hauteur) ; sur un écran de 1 000 px et plus, une colonne de 340 px à droite de la carte, qui se rétrécit. Déplié : PROCHAIN POINT (le temps et la distance, « ensuite route … vers … »), puis trois cases : DESCENTE (le temps et la distance avant le début de descente, ou « en descente »), PRÉVU AU POINT (l’heure prévue et le carburant restant) et SÉCURITÉ. Sans position réelle, la ligne dit « D’après le plan — GPS ou réseau non activé ». Aucune vitesse n’est inventée : sans vitesse sol réelle ni vitesse vraie de la fiche, la ligne donne le point, sa distance et la route (« NEPIX 62 NM → 125° »), sans temps ; déplié, le suivi dit pourquoi, avec « Compléter la fiche », et l’avance ou le retard se dit en NM. Le plan de navigation garde alors ses tronçons, distances et routes, ses temps « — », et dit la cause une fois, en tête (pas quand le suivi déplié à côté la dit déjà) ; au téléphone, la route y prend la colonne du cap (sur un écran large, elle a sa propre colonne). « Prévu au point » ne donne de carburant que pour un vol qui a un devis. Quand le vol est démarré mais que le suivi n’a rien à dire, la ligne le dit à sa place, sans geste : « Suivi du vol indisponible : une carte de mission est affichée / le vol est arrivé / la route a moins de deux points / ni position, ni devis de Carburant / position inconnue. » ; et si le vol en cours est une autre route que celle de la Carte : « Vol en cours : A → B. La Carte affiche une autre route. » (dite seulement si le trajet diffère vraiment : si seul le démarrage ou la phase diffère, la Carte reprend d’elle-même le vol du cadre, hors de l’édition de la route, et le suivi revient sans phrase) **Le repère vivant.** Au sol, avec le simulateur, la Carte demande au cadre un relevé toutes les 2 s et dessine le repère de l’avion et sa trace entre deux écritures du vol, sans redessiner la carte ; il ne bouge que de 2 m au moins ou de 3° au moins, et à l’arrêt rien ne se redessine ; sans relevé depuis 20 s, le repère écrit dans le vol revient.

**Les vents en altitude.** Quand Carburant a la prévision du vent au niveau du vol, la carte la montre en barbules
le long de la route : à chaque point, et tous les 50 NM entre deux points. La hampe pointe d’où vient le vent ; un
fanion vaut 50 kt, une barbe 10 kt, une demi-barbe 5 kt. Touchez une barbule (ou passez dessus à la souris) : la bulle
donne la direction, la force, la température, le niveau et l’heure de la prévision. Les barbules ne sont jamais posées
sur le trait de la route : elles sont décalées, une à gauche du sens de vol, la suivante à droite, à 48 points d’écran au
moins l’une de l’autre. La couche « Vents en altitude » les cache.
Les barbules sont lues dans la même prévision que la coupe météo (rien de plus n’est demandé) : si la coupe a du vent, la carte en a. Là où le modèle choisi ne couvre pas la route (le milieu de la route le choisit), il n’y a pas de flèche : la bulle dit « Pas de vent ici (hors ARPEGE) » ; jamais la même flèche répétée. Le geste « Météo de la route » lit alors le modèle qui couvre (GFS) pour ces trous, et chaque barbule dit son modèle dans la bulle. Sur une vue de plus de 3 000 NM de large (une route vers un autre continent), les barbules sont masquées et les notes le disent : zoomez pour les voir.

**Les contrôleurs en ligne.** La couche « Contrôleurs en ligne (IVAO / VATSIM) » (éteinte d’origine) lit les flux publics des deux réseaux toutes les 90 s tant qu’elle est allumée. Chaque contrôleur est une petite pastille à son terrain, dans la teinte de son réseau (cyan IVAO, orange VATSIM), sa lettre et son liseré en blanc, de jour comme de nuit ; la toucher donne les positions, leurs fréquences et leur réseau. Le périmètre d’un contrôleur tenu est bordé, à l’intérieur, d’une bande de la teinte de son réseau, sur son contour extérieur seulement : pour une tour, la CTR qui contient son terrain ; pour une approche, toute la famille de TMA qui couvre son terrain ; pour un centre, la FIR de son code. Quand plusieurs familles sont au-dessus du terrain, la base ne dit pas laquelle : la pastille seule reste, et sa bulle dit « Périmètre non connu de la base. ». Pendant un vol démarré, le suivi dit « Dans : ZZEX_APP 120.500 (IVAO) » quand l’avion est dans le périmètre à son altitude, et « Bientôt : … · 2 min » quand il y entre dans les 2 minutes ou les 5 NM qui viennent (replié, sa ligne le dit en court : « ZZEX_APP 2 min ») ; chaque ligne est précédée de la pastille du réseau, celle de la carte, et « Bientôt » s’écrit à l’encre d’avertissement ; une note le dit une fois par contrôleur et se ferme seule après 8 s ; la toucher montre l’espace. Une altitude hors des limites de l’espace ne dit rien. L’avertissement d’entrée est donné quand la Carte est ouverte.

![Les pastilles des contrôleurs en ligne à un terrain, de nuit puis de jour : tour et ATIS d’IVAO en cyan, sol de VATSIM en orange, lettre et liseré blancs](manual/img/atc-pastilles.png)

**Les paliers.** Si la route fixe un niveau à certains points dans Carburant, le profil dessine les paliers : montée,
palier, nouvelle montée ou descente, avec la fin de montée et le début de descente recalculés. Les points tournants
de la route sont aussi repérés sur le profil.

**Montée et descente.** Les losanges violets marquent la fin de la montée (TOC) et le début de la descente (TOD),
sur la carte comme sur le profil. Ils viennent du calcul de Carburant ; sans lui, la carte les estime avec des taux
de montée et de descente courants, et écrivent alors « ≈ » avant TOC / TOD sur la carte (« ≈ TOC ») et après dans la coupe (« TOC ≈ 62 NM »). Quand la place manque, la carte écrit d’abord le nom du terrain, puis les numéros de
piste, les balises, les procédures, la route (noms, heures, TOC / TOD), enfin le reste ; une heure estimée ou le nom
de TOC / TOD glisse le long de la route avant de se taire (le losange reste).

**Un vol qui nomme une mission.** La carte reste celle du vol, avec tout ce qu’elle sait faire (météo, procédures, édition de la route, cases des Couches, itinéraires proposés) ; la mission est dessinée par-dessus : ses zones, ses points à rôle (départ, arrivée, cible…) et, en haut à gauche, une fenêtre qui donne son titre, son identifiant, sa famille et deux listes : « Carte fournie » (« Vol » d’abord, puis les cartes de la mission : en choisir une la montre sur place, Carburant reste à côté, « Vol » revient au vol) et « Vue ».

**Les cartes de mission.** Une mission s’ouvre depuis Missions (« Voir sur la Carte »), ou depuis la fenêtre d’un vol qui la nomme ; une fenêtre en haut à gauche de la carte est le seul endroit où choisir la mission, sa carte fournie (vue d’ensemble, cible, détail…) et sa vue ; l’onglet Couches ne règle que ce qui s’affiche.
Chaque carte est redessinée comme dans le studio : même cadre, même réglage d’affichage, avec les points de la
mission, ses zones hachurées et son cheminement. Le profil vertical montre alors celui de la mission.
Une carte fournie (choisie dans la fenêtre d’un vol, ou « Voir sur la Carte » depuis Missions) donne : un bandeau en haut donne son titre, son identifiant, sa famille, la carte fournie montrée et, s’il y en a plusieurs, leur choix (sept au plus). Les zones sont un aplat léger avec leur nom, les points affichent leur rôle (départ, arrivée, cible…), et la légende (« i ») les nomme. La liste des vues du bandeau dépend de la famille de la mission : civile, VFR, IFR et fond seul ; militaire, VFR, topographique, IFR et transit basse altitude (RTBA et ravitaillement) ; secours, recherche, douane, VFR, topographique, IFR bas et IFR haut. Le tiret « − » du bandeau le replie (rien n’est abandonné : un bouton de la colonne, à droite de la carte, le rouvre). La croix du bandeau d’une mission en préparation demande d’abord confirmation : « Abandonner la préparation de la mission ? » ; refusée, rien ne change ; acceptée, le bandeau, la carte choisie et les points que la mission impose partent (vos autres points restent) et l’on revient au vol et à toutes ses couches ; choisir une autre mission se fait dans la liste des couches. La carte s’ouvre dans la vue de son usage : le profil que contient le YAML de la carte l’emporte ; sinon les cartes cible, détail, rendez-vous et zone d’une mission opérationnelle (SAR, MEDEVAC, FIRE, LE, ISR, COMBAT, MARITIME, AAR, AIRLIFT, COMMAND : tout sauf le commercial) s’ouvrent en VFR topo (relief, obstacles, VRP, terrains VFR, espaces bas), la carte générale et une mission commerciale gardent la vue du vol. Le bandeau offre « Vue » : VFR topo, IFR ou Fond seul ; le choix est retenu pour cette carte sur l’appareil, et retirer le bandeau rend la vue du vol.

**Une mission à plusieurs parties.** La carte ne montre que ce que le pilote peut voir : ce qui appartient à une partie pas encore ouverte (un lieu, une zone, la cible) n’est ni dessiné ni nommé, rien n’en dit même l’existence ; quand la partie s’ouvre en vol, ses lieux paraissent. L’état des parties ouvertes est celui que « Affectation des missions » garde sur cet appareil : s’il manque, ou si la mission n’est pas la vôtre, la carte reste à la partie visible. Une mission sans partie cachée se dessine comme toujours.

<a id="maps-edit"></a>**Modifier la route sur la carte.** Touchez « Modifier sur la carte » (les quatre flèches, à droite de la carte ; un pli « Comment faire », en haut à gauche de la carte, donne l’aide du mode) : les points tournants
s’entourent d’un cercle. Faites glisser un point jusqu’à un fixe, une balise ou un terrain : il s’y pose (lâché
ailleurs, il devient un point libre, nommé par ses coordonnées, comme 4530N00030E). Pour ajouter un point, touchez « + » (dans la même colonne), puis touchez
l’endroit voulu (ou restez appuyé une demi-seconde) : sur un fixe, une balise ou un terrain il s’y pose, ailleurs c’est
un point libre ; il s’ajoute au tronçon le plus proche. Un simple toucher n’ajoute rien : il montre l’infobulle. Touchez un point de la route : sa carte donne son niveau et propose « Retirer ». Un point que la mission impose (rendez-vous, cible, source ; carré plein, « imposé par la mission » sur sa carte) ne se déplace ni ne se retire : le pilote garde ses autres points. Le départ et l’arrivée ne
bougent pas ici. Sur le profil, glissez un palier vers le haut ou le bas : le niveau change à partir du point qui
ouvre ce tronçon, par pas de FL10 (sur le premier tronçon, c’est le niveau du vol) ; dans la carte d’un point, « − »
et « + » font de même. « Annuler » reprend le dernier geste. Chaque changement est enregistré aussitôt dans le vol, et
Carburant refait le devis ; le profil suit. Retoucher le bouton (ou Échap) ferme le mode, et la carte se déplace de nouveau au doigt.
Pour taper la route en texte, le crayon en haut de la colonne de droite (« Modifier la route ») ouvre l’étape Route de Carburant. Pendant le mode, la colonne de droite ne garde que « Modifier sur la carte », « + », « Annuler », « Recentrer » et le plein écran.

**Superposer une carte.** Dans « Cartes du vol » et dans la section « Cartes » d’un terrain, une carte calée sur ce poste porte le bouton « Superposer » : elle se pose sur la carte, une seule à la fois, et la vue ne bouge pas : toucher le titre de son bandeau l’amène sur elle ; posée entièrement hors de l’écran, la note « Carte posée hors de l’écran. » le propose avec « Voir ». Le plan du terrain d’une page de VAC a sa propre ligne, juste sous celle de sa page : « … · plan du terrain ». Une VAC de plusieurs pages a une ligne par page calée, nommée par son numéro de page dans le PDF, celui de Maintenance › Cartes : « Approche à vue (VAC) · page 2 » ; ce nom ne change pas quand une autre page se cale. Sous ses feuilles calées, une ligne groupée dit les autres pages de la VAC pas encore calées, « 2 autres pages de cette VAC ne sont pas calées. », en lien vers cette VAC dans Maintenance › Cartes ; une page jugée « pas un plan » n’y est pas comptée, et la ligne se tait à zéro. Une carte calée automatiquement, VAC ou carte de procédure (approche, départ, arrivée) calée par ses graduations, porte « calage automatique, à vérifier » sur le bandeau de la carte posée ; une carte calée à la main ou publiée calée n’en porte pas. Le bandeau dit ce qu’est la carte, le terrain, le genre et son nom (pour une procédure, sa désignation, sans redire son genre : « LFXC · IAC · RNP RWY 05 », « LFXC · SID · RWY 21 — LUGEN 1A » ; un titre lu chez l’éditeur reste entier), puis quelle feuille : « LFXC · VAC · page 2 » (le nom d’une VAC qui ne fait que redire son genre est tu), « LFXC · VAC » pour une VAC d’une seule feuille. Quand les deux ne tiennent pas sur une ligne, la feuille passe entière à la ligne suivante : « LFXC · IAC · RNP RWY 05 », puis dessous « page 2 · plan du terrain » ; la ligne de la feuille dans la liste fait de même, avec le nom entier : « Approche RNP RWY 05 ». Seul ce que c’est se coupe, le terrain d’abord, la désignation en dernier, jamais la feuille. Une approche de plusieurs pages calées a une ligne par page. Une carte de procédure (approche, départ, arrivée) se superpose par sa carte : lue et calée sur ce poste, elle porte « Superposer », même quand aucune fiche de procédure ne la cite ; une carte qui porte plusieurs procédures n’a qu’une ligne et ne se pose qu’une fois. Une carte d’approche qui ne se superpose pas dit sur sa ligne sa cause, et ce qu’il faut faire : « Carte IAC pas encore sur ce poste : ouvrez-la, le lanceur la garde et la lit. » (pendant la lecture : « gardée sur ce poste, calage en cours », jusqu’à la fin de la lecture, même le terrain rouvert, jamais « pas encore sur ce poste » ; elle offre « Superposer » une fois lue ; dès que le lanceur a dit qu’il garde la carte, sa ligne dit « gardée sur ce poste », puis ce qu’il en a lu, sans rouvrir la fiche ; s’il refuse ou ne répond pas, l’original s’ouvre sur son site et la ligne garde « pas encore sur ce poste »)  ; pour une carte d’un cycle passé, quand ce poste est resté à l’ancien cycle, « Carte IAC d’un cycle passé : ce poste n’a pas le cycle en vigueur. Mettez la base à jour dans Données. », « Données » ouvrant la tête de la page, et, quand ce poste est à jour, « Carte IAC citée par le vol : elle n’est plus publiée dans le cycle en vigueur. » ; « IAC non superposable : son calage automatique a échoué. Caler à la main » (le calage à la main de cette carte dans Maintenance › Cartes ; éteint avec sa raison sous le niveau Courant ou loin du lanceur), le lien ouvrant Cartes sur sa page. Une carte de départ ou d’arrivée (SID, STAR) se cale comme une approche, par les graduations du cadre de son plan ; lue sur ce poste et pas calée, elle dit sa cause comme une approche : « SID non superposable : son calage automatique a échoué. », suivi de « Caler à la main » (le calage de cette carte dans Maintenance › Cartes ; éteint avec sa raison sous le niveau Courant ou loin du lanceur). Absente de ce poste, une carte de départ ou d’arrivée dit sa cause comme une approche : « Carte SID pas encore sur ce poste : ouvrez-la, le lanceur la garde et la lit. » (pendant la lecture : « gardée sur ce poste, lecture en cours »). Une carte gardée et non lue dit son état sous son titre, en gris (« lecture échouée » et sa raison, « pas encore lue ») ; quand chaque carte non lue du terrain le dit ainsi, « Cartes pas encore lues. » n’est plus écrit. Pendant que le lanceur lit les cartes, la ligne du terrain dit « Lecture des cartes de ce poste en cours. ». Quand plusieurs cartes d’un groupe ont la même cause, chaque ligne la dit en deux mots et la phrase n’est écrite qu’une fois, au pied du groupe. Si l’original de la carte manque sur ce poste quand vous la superposez, sa ligne le dit : « original absent de ce poste : rouvrez la carte » ; « rouvrez » ouvre la carte, le lanceur la garde de nouveau, et « Superposer » reste offert. Une carte que le lecteur de PDF ne dessine pas dit « Carte illisible : elle n’est pas superposée. ». Si le lanceur ne répond pas, la note du cadre le dit : « Le lanceur du poste ne répond pas : relancez-le, puis réessayez. », une seule fois même si plusieurs cartes échouent ; « Réessayer », le lanceur retrouvé, pose la dernière de ces cartes sans autre geste. Une carte dont la suite refuse les données de lecture le dit sur sa ligne, « lecture échouée, données refusées », avec « Réessayer » ; son lien reste, sans « Superposer », et les autres cartes du terrain restent servies.

**Ce que la carte posée couvre.** La carte posée se place au-dessus de ce que la base dessine (espaces, voies, balises, terrains et leurs pistes, points de report, tracés lus sur les VAC, le sol) et sous ce qui est au vol : la route et ses procédures, leurs noms, distances et caps, TOC et TOD, la piste choisie, le dégagement, les vents, les contrôleurs en ligne, la mission, la position de l’avion. Elle est posée à 100 % ; le curseur de sa pastille la rend transparente et laisse voir ce qui est dessous. Hors de son cadre, rien ne change. Un toucher sur la carte posée prend l’objet de la base qui est dessous, et l’infobulle ou la fiche dit son nom : si la carte est mal calée, ce n’est pas l’objet dessiné sur la carte à cet endroit.

**Route non enregistrée.** Si le stockage de l’appareil refuse l’écriture (plein, en panne), la Carte le dit une fois et garde votre édition en mémoire, même si vous quittez la Carte sans rien enregistrer, par exemple pour libérer de la place dans Réglages › Données hors ligne : à votre retour, la Carte la réécrit et la route modifiée est à l’écran. Elle retente aussi à chaque geste. Il en va de même de la croix de la fenêtre d’une mission.

## Sans réseau

**Ce qui marche sans réseau.** La carte, les espaces aériens, les terrains, les balises et le profil restent
disponibles hors ligne pour les zones déjà consultées, et pour celles gardées dans Réglages › Données hors ligne.
Gardez-y la zone de votre vol avant de partir : tout y sera, même sans réseau.

**Le fond de carte.** Le fond (routes, villes, relief en couleur) vient d’Internet. Sans réseau, la carte se dessine
sur un fond uni avec le contour des pays, et une ligne le signale ; tout le reste est là.

**Le relief du profil.** Le relief du profil vient aussi d’Internet. Sans réseau, le profil montre à la place
l’altitude minimale de sécurité de chaque carré traversé (en tirets bruns), et une ligne le signale.

## Cas particuliers

**Pas de vol.** Sans vol préparé, un bloc en haut de la carte propose « Ouvrir Carburant » (sauf si Carburant est déjà affiché à côté) et dit, dessous, l’état de la base aéronautique de ce poste. La carte s’ouvre sur votre terrain habituel (Réglages › Identité), au milieu de la partie visible ; le toucher ouvre sa fiche. Sans terrain habituel, le bloc propose « Indiquer mon terrain habituel ». Les cartes de mission restent accessibles par la liste des couches.

**Vol qui passe la ligne de changement de date.** Un vol qui franchit le méridien 180° (de la Sibérie à l’Alaska, par exemple) se dessine d’un seul tenant : la carte se prolonge de l’autre côté de la ligne, les marques de distance, le profil et la coupe météo suivent la route, qui reste enregistrée avec des longitudes entre −180° et 180°.

**Base aéronautique absente.** Si la base aéronautique n’a pas encore été publiée par un poste de la compagnie, la
carte ne montre que la route, et le dit une fois (notification, puis note du bloc de données).

**Zone non gardée.** Hors ligne, au-dessus d’une zone jamais consultée ni gardée, la carte n’a rien à montrer ; le
bouton « Données hors ligne » ouvre les réglages pour la garder la prochaine fois.

**Cycle différent.** Chaque carte de mission retient le cycle des données avec lequel elle a été faite. Si la base
actuelle est d’un autre cycle, une ligne le dit : les espaces aériens ont pu changer depuis.

**Mission ancienne.** Une mission enregistrée avant cette version ne contient pas son réglage d’affichage. La carte prend
alors le réglage habituel du type de carte (détaillé pour une cible ou un détail, simplifié sinon) et le signale.
Ouvrir la mission dans le studio et l’enregistrer suffit pour qu’elle garde ensuite le sien.

<!-- chapter: atmosphere -->
# Météo

L’atmosphère le long du vol préparé dans Carburant : une carte météo au niveau choisi, la coupe verticale de la route,
la tranche d’un point, à l’heure du départ ou plus tard.

## Comment s’en servir

<a id="atmosphere-flight"></a>**Le vol.** Météo montre toujours le vol préparé dans Carburant (route, niveau, date du vol). Sans vol prévu, la page le
dit et mène à Carburant ; « Voir l’exemple » montre un vol de démonstration, marqué comme tel dans la poignée.

<a id="atmosphere-load"></a>**Charger la prévision.** Le bouton de chargement (la flèche vers le bas, à droite de la carte) lit la prévision le long
de la route et autour d’elle. Rien n’est demandé à l’ouverture : la page montre ce que l’appareil a déjà gardé, et le bouton dit d’avance ce que
coûterait le chargement, en part du quota de 24 h (« Charger (≈ 5 % du quota de 24 h) » ; « Charger » seul sous 1 %, ou « déjà sur l’appareil »). Hors de la
zone du vol, la carte montre le synoptique mondial publié avec l’application, sans rien demander.

<a id="atmosphere-map"></a>**La carte météo.** Isobares, isothermes, nuages, vent, courant-jet et convection, au niveau choisi par la pastille du
niveau (« Sol », le niveau demandé, la trajectoire calculée ou une altitude fixe). La puce Couches, à gauche de la poignée de la
feuille, ouvre un volet posé sur la carte, juste au-dessus de la feuille : il choisit ce qui est dessiné sur la carte et dans le profil, et la coupe reste visible en
bas, redessinée à chaque case ; la croix ou Échap le ferme. Touchez un point déjà lu de la carte (un lieu de la route ou un point de la grille, avec ses barbules) pour ouvrir sa tranche : au doigt le point se prend dans un rayon de 22 px (le plus proche gagne), à la souris dans 8 px ; un toucher dans le vide ne lit rien.

<a id="atmosphere-zones"></a>**La zone du vol et le monde.** Un trait fin entoure la zone du vol : dedans, la prévision fine chargée pour le vol
(Météo-France AROME 1,3 km et ARPEGE 0,1° sur la France, ICON en Europe) ; dehors, le synoptique mondial (GFS de la
NOAA, publié avec une maille de 5°). Les deux modèles ne disent pas tout à fait la même chose : un saut des lignes au
passage du trait est normal. Le panneau des couches nomme les deux modèles et leur maille. Sans synoptique monde, ou avec un synoptique de plus de 12 h, la première ligne du volet du bas le dit et propose « Construire (2 min) » : le lanceur de ce poste le calcule (GFS de la NOAA, sans clé) et la couche arrive sur la carte ; sans lanceur, la ligne dit où le faire.

<a id="atmosphere-date"></a>**La date du vol.** Le curseur sous la poignée avance l’heure de 0 à 72 heures à partir du départ prévu : la carte, la
coupe et les tranches suivent. Quand une partie du curseur sort de la prévision lue (un départ prévu déjà passé, des
jours pas encore chargés), une bande sous le curseur montre les heures couvertes ; ailleurs, l’heure la plus proche est
montrée, ⚠ le dit sur la ligne du curseur et dans la poignée, et une alerte s’affiche.

<a id="atmosphere-cut"></a>**La coupe et les tranches.** Sous la carte, la coupe montre la route de bout en bout, du sol au-dessus du niveau du vol.
Touchez-la pour ouvrir la tranche du point le plus proche (le profil vertical de l’atmosphère à cet endroit) ; ◀ et ▶
passent à la tranche voisine, ✕ revient à la coupe. Le dessin tient toujours dans le bloc, son axe des distances visible ;
agrandissez le bloc pour plus de détails.

<a id="atmosphere-zoom"></a>**Zoomer la coupe.** Pincez la coupe à deux doigts (ou Ctrl + molette) pour n’en montrer qu’une partie, et faites-la
glisser à deux doigts ; les distances, les points, les vents et l’échelle des hauteurs suivent la partie montrée. Un doigt
seul garde son rôle (ouvrir une tranche, déplacer le bloc). « Vol entier », dans la ligne de la poignée, un double toucher
ou un double clic reviennent à la route entière ; un changement de route y revient aussi.

<a id="atmosphere-details"></a>**Les détails.** Le bouton de la liste, à droite de la carte, montre dans le bloc le résumé du vol
(distance, profil, montée, vent moyen et écart à l’atmosphère type en croisière, isotherme 0 °C), les terrains (METAR et
TAF) et le tableau le long de la trajectoire calculée ; touchez une ligne du tableau pour ouvrir la tranche de ce lieu.

<a id="atmosphere-settings"></a>**Vol et réglages.** Le bouton de l’avion, à droite de la carte, ouvre le vol montré : sa
source (le vol courant de Carburant, l’exemple, un fichier `current_flight.json` ou une route écrite), le départ (UTC), le
niveau demandé, la vitesse de croisière, les données (prévision Open-Meteo ou démonstration hors ligne) et la grille de la
carte. Un second toucher sur le bouton revient à la coupe.

<a id="atmosphere-legend"></a>**La légende.** La pastille « i », dans la ligne de la poignée à droite (après ◀ et ▶), montre la légende de ce qui est
dessiné ; un toucher sur la légende, la pastille ou Échap la ferme.

- Coupe : trajectoire calculée (trait plein : montée, croisière, descente), niveau planifié (tirets), niveau demandé
  (pointillés), fin de montée et début de descente (TOC, TOD), nuages (gris, plus sombre : plus couvert), isothermes
  tous les 5 °C (0 °C en bleu épais), inversions et givrage (hachures), vent (barbules : demi 5 kt, plume 10, fanion
  50), base des cumulus estimée (pointillés gris), relief, points de la route (traits verticaux) ; sur un bloc haut, les
  bandes du bas : nébulosité basse, moyenne, haute, précipitations, visibilité inférieure à 8 km.
- Tranche : température (rouge), point de rosée (vert), atmosphère type (tirets), les trois niveaux du vol à cet
  endroit, inversions, nuages (colonne à droite), vent, relief.

## Bon à savoir

- La prévision vient d’Open-Meteo (Météo-France AROME et ARPEGE sur la France, ICON en Europe, GFS ailleurs) ; le
  synoptique mondial vient de GFS (NOAA), toutes les 3 heures jusqu’à 72 heures.
- Ce qui est chargé reste sur l’appareil et sert hors ligne, dans la réserve météo partagée par Carburant, la Carte et
  Météo ; la Carte en reprend la coupe météo. La part du quota de 24 h d’Open-Meteo déjà utilisée sur cet appareil est dite dans la ligne
  d’état de Météo et dans le bloc d’état des Réglages ; quand il est atteint, l’écran donne l’heure à laquelle une
  nouvelle demande sera possible.

<!-- chapter: report -->
# Compte rendu

Écrire le compte rendu d’un vol en quelques touchers, avec ou sans mission : le module reprend ce qu’il sait déjà
de votre vol, vous complétez, vous enregistrez — et, si vous le voulez, le vol s’inscrit sur le site de la compagnie
dans le même geste.

## Comment s’en servir

<a id="report-steps"></a>**Trois pas.** Sous le titre, « Compte rendu pour … » dit la compagnie et son genre (sans compagnie nommée sur le poste, pas de ligne) ; tant que le compte rendu n’est pas enregistré, « Changer » à côté propose les compagnies et « Personnel » : le choix se fait sur place, le brouillon reste tel quel ; une fois enregistré il garde la sienne, et l’en-tête dit « AAA ≠ BBB » quand la compagnie courante n’est pas la sienne. Le compte rendu se remplit en trois pas : Vol, Mission, Résultat. Sur un téléphone, un pas à la fois
(« Suivant » en bas) ; sur un ordinateur, les trois côte à côte. Rien n’est obligatoire : ce qui manque est dit au
dernier pas, sans jamais bloquer l’enregistrement.

<a id="report-step-1"></a>**Le dernier vol.** Si votre identifiant IVAO (ou VATSIM) est réglé (⚙) et que l’appareil est en ligne, une carte
propose votre dernier vol sur le réseau : « Utiliser » remplit l’avion, l’indicatif, le trajet et les heures tirées
de la trace. Le vol préparé dans Carburant ou Carte est proposé de la même façon (« Vol en cours ») ; s’il a été
démarré dans Carburant (« Démarrer le vol »), il vient en premier, « Vol démarré à hh:mm ». La carte dit en une ligne
tout ce qui sera repris, même ce qu’un type de mission n’a pas de case pour montrer (distance, niveau). « Utiliser »
remplit aussi l’heure de mise en route (l’heure du départ dans Carburant) et le carburant au départ (le carburant
bloc du devis), le tout rappelé dans la ligne « Prérempli depuis : … » sous le titre de la carte. Enregistrer le compte rendu termine le vol démarré : Carburant revient en
préparation, Mes vols retire « en cours », et le vol n’est plus proposé.

**Le vol d’une autre compagnie.** Un vol préparé pour une compagnie et repris quand l’appareil est passé sur une autre garde la sienne : l’en-tête la dit, la liste des familles est la sienne, et le compte rendu est enregistré pour elle. Sa famille et sa série viennent de l’étape Vol de Carburant (remplies par la mission) ; si elles ont été oubliées au départ, choisissez-les ici : le compte rendu a le dernier mot.

**Les autres sources.** Dépliez « Autres sources » pour reprendre votre dernier vol IVAO ou VATSIM, votre plan de vol
SimBrief, ou un texte collé : un plan de vol OACI, la page d’un vol du tracker IVAO ou de StatSim, un METAR. Seuls les
champs vides sont remplis ; la ligne « Prérempli depuis : … » sous le titre de la carte dit d’où ils viennent. Si une source donne autre chose pour des champs déjà saisis,
un bouton propose de les remplacer.

<a id="report-step-2"></a>**La mission.** Au deuxième pas : la famille, dite par son sigle puis son nom (« SAR · Récupération de personnel », proposée d’après votre dernier compte rendu), la série, l’identifiant de
la mission si le vol en suit une, puis les blocs propres à la famille. Certains blocs n’apparaissent que pour une
série (par exemple VIP ou convoyage pour les missions spéciales). Tant que vous n’avez pas ouvert ce pas, il est
marqué « à voir » au lieu du ✓ : la famille et la série d’un compte rendu neuf sont reprises par défaut. La série par défaut est la première de la famille, sauf pour Commercial : « Passagers ». Une famille ajoutée par la compagnie numérote ses comptes rendus avec la lettre qu’elle a reçue dans Réglages.

<a id="report-step-3"></a>**Le résultat.** Au dernier pas : le résultat, vos observations, l’équipage (vous d’abord, comme commandant de bord) et
le carburant au départ et à l’atterrissage. Les incohérences — heures dans le désordre, date future, carburant qui
augmente — sont signalées. Le vol d’une mission repris par « Vol en cours » apporte ses posés de précision : le palier
(excellent, parfait, réussi, partiel) et la distance au point visé, recalculés du carnet de la mission sur la règle du fichier de la
mission, « Carnet de la mission » dit d’où ils viennent. Seuls les posés de ce vol comptent (depuis son départ). Une distance corrigée
rejuge le palier ; le palier reste modifiable, et rien n’est envoyé sans vous. Un carnet modifié à la main rejoue un palier, il ne le
prouve pas.

<a id="report-load"></a>**Charge.** « Utiliser » reprend la famille et la série du vol ; vous pouvez les changer, le compte rendu a le dernier mot. Une série qui transporte (Fret, Passagers, VIP) ajoute, au dernier pas, la carte « Charge » avec un seul champ : le fret embarqué en kg, ou le nombre de passagers. Une autre série n’ajoute rien.

<a id="report-measures"></a>**Mesures.** À la fin du dernier pas, « Mesures » lit les journaux du Fuel Phase Monitor (« Choisir des journaux », ou « Depuis le dossier Output » sur le poste) et propose le vol parti du terrain de départ et arrivé au terrain d’arrivée de ce compte rendu, à ses heures UTC à une heure près — jamais d’après l’immatriculation, celle d’une livrée X-Plane n’étant pas la vôtre ; plusieurs vols conviennent : ils sont listés, vous choisissez ; « Garder ce vol » met son carburant consommé, sa durée et ses phases dans le compte rendu, enregistrés avec lui. Rien d’autre du journal n’est gardé.

<a id="report-save"></a>**Enregistrer.** Le bouton en bas enregistre le compte rendu et lui donne son numéro au premier enregistrement. Tant
que vous n’avez pas enregistré, votre saisie est gardée sur l’appareil et reprise à la prochaine ouverture.

**Inscrire sur le site.** « Enregistrer et inscrire sur le site » enregistre et ouvre, dans le même geste, le
formulaire « Ajouter un vol » du site de la compagnie avec votre vol. Connectez-vous sur le site si besoin, lancez le
favori « → Vol » : il remplit le formulaire sans le valider ; relisez, puis validez sur le site. Le bouton est grisé
tant que l’adresse du site n’est pas réglée (module Site).

**Mes derniers CR.** Repliés à la fin du premier pas, une ligne par compte rendu : touchez-en un pour le rouvrir et le
modifier. « Nouveau CR » repart d’un compte rendu vierge ; si ce qui est saisi n’est pas enregistré (comme pour rouvrir un autre compte rendu), l’écran demande d’abord s’il faut abandonner la saisie.

## Le préremplissage en détail

- **IVAO et VATSIM** : les vols des sept derniers jours de votre identifiant. Un vol coupé par des déconnexions
  compte pour un seul vol. La mise en route et l’arrêt correspondent à la connexion et à la déconnexion quand la trace
  commence et finit au sol ; le décollage et l’atterrissage viennent de la trace.
- **Les heures** sont en UTC, notées « (Z) » sur les champs ; la reprise du vol démarré et celles du réseau les
  remplissent en UTC. Un compte rendu plus ancien, saisi à l’heure de l’appareil, est montré converti avec l’heure
  saisie dans la ligne sous le titre de la carte (« Décollage saisi 18:30 locale ») ; il n’est réécrit en UTC que si vous l’enregistrez.
- **SimBrief** : votre dernier plan (identifiant réglé dans ⚙) — aéronef, route, niveau, vitesse, carburant prévu,
  METAR et TAF.
- **Depuis Mes vols** : « Écrire le CR » d’un vol ouvre un compte rendu neuf, déjà rempli avec ce vol et sa date ;
  « Ouvrir le CR » rouvre celui qui existe.

## Les numéros de compte rendu

Avec un identifiant de mission, le numéro suit la mission et compte les essais (CRM-016-1, CRM-016-2…). Sans mission,
chaque famille a sa suite (CRM-A01-0, CRM-A02-0… pour HEMS). Les numéros déjà pris, y compris par les comptes rendus
de la suite complète, ne sont jamais réutilisés.

## Le favori « → Vol »

Dépliez « Sur le site de la compagnie » au dernier pas et glissez le lien « → Vol » dans la barre des favoris de
votre navigateur. Il ne sert que sur le site : sur la liste des aéronefs, il ouvre celui de votre vol ; sur sa page,
« Ajouter un vol » ; sur le formulaire, il remplit les champs et signale les écarts. Sur un téléphone, où les favoris
sont malcommodes, « Copier les champs » met la ligne du vol dans le presse-papiers.

## Cas particuliers

- **Hors ligne** : tout s’écrit et s’enregistre sur l’appareil ; le compte rendu part à la prochaine synchronisation.
  Seules les sources réseau (IVAO, VATSIM, SimBrief) attendent le réseau.
- **Sans lanceur** : IVAO et VATSIM ne sont joignables qu’à travers le lanceur d’un poste ; ailleurs, collez la page du
  vol (tracker IVAO, StatSim) dans « Autres sources ».
- **Sans trigramme** : le compte rendu s’écrit quand même ; réglez votre trigramme (⚙) pour qu’il soit à votre nom.

<!-- chapter: flightlog -->
# Mes vols

Tous vos vols passés au même endroit, une ligne par vol, du plus récent au plus ancien : vos comptes rendus, le
journal du site de la compagnie et vos connexions IVAO ou VATSIM, sans doublon.

## Comment s’en servir

<a id="flightlog-totals"></a>**Les totaux.** En haut, trois cases : le nombre de vols, les heures de bloc et les vols qui n’ont pas encore de
compte rendu, pour la période choisie. Juste dessous, les trois types d’aéronefs que vous avez le plus volés.

<a id="flightlog-filters"></a>**Les filtres.** Choisissez la période (7 jours, 31 jours, un an, tout), cherchez un indicatif, un type, une
immatriculation, un terrain, une mission ou un numéro de compte rendu, ou cochez « Sans CR » pour ne voir que les vols
qui en attendent un. Vos choix restent sur l’appareil : à la visite suivante, une puce les rappelle (« 1 an · LFRS ✕ »)
et les retire d’un appui. Un « — » à la place du bloc : compte rendu sans heures.

<a id="flightlog-list"></a>**La liste.** Une ligne par vol : la date, l’indicatif, la route et le temps de bloc ; quand vous volez pour plus d’une compagnie, la compagnie de chaque compte rendu. Un point orange marque un vol
sans compte rendu. Sur un ordinateur, la ligne montre aussi l’aéronef et le numéro du compte rendu.

<a id="flightlog-detail"></a>**Le détail d’un vol.** Touchez une ligne pour la déplier : d’où vient le vol (compte rendu, journal du site, réseau
IVAO ou VATSIM), son heure, l’aéronef, la mission et les remarques.

<a id="flightlog-report"></a>**Écrire ou ouvrir le compte rendu.** Sur un vol qui n’en a pas, « Écrire le CR » ouvre un compte rendu neuf, déjà
rempli avec ce vol — date, aéronef, indicatif, terrains — et une famille de mission proposée. Sur un vol qui en a un,
« Ouvrir le CR » le rouvre pour le modifier.

<a id="flightlog-current"></a>**Le vol en cours.** Un vol démarré dans Carburant (« Démarrer le vol ») et pas encore rapporté apparaît en tête, « En
cours — démarré à hh:mm » (déroutement signalé), avant même que le journal du site ne le connaisse. « Écrire le CR »
ouvre le compte rendu, qui propose ce vol en premier ; une fois le compte rendu enregistré, la ligne disparaît.

<a id="flightlog-more"></a>**Plus.** Dépliez « Plus » pour exporter la liste filtrée en CSV (tableur) ou relire vos connexions IVAO et VATSIM.

## D’où viennent les vols

- **Vos comptes rendus** : ceux que vous avez écrits, y compris ceux de la suite complète. Un compte rendu de la suite
  complète s’ouvre dans la suite complète.
- **Le journal du site** : vos lignes du « Log des vols » de la compagnie, reprises par le module Site (collage, ou
  lecture par le lanceur).
- **Le réseau** : vos connexions IVAO et VATSIM des sept derniers jours (identifiants réglés dans ⚙). Elles sont
  montrées, jamais enregistrées comme vols.
- **Sans doublon** : un même vol (même date, même indicatif, même immatriculation) n’apparaît qu’une fois. Le compte
  rendu passe avant le journal, le journal avant le réseau ; un compte rendu sans heures reprend le temps de bloc du
  journal. Deux vols du même jour avec le même aéronef (un aller-retour) restent deux lignes : un compte rendu ne couvre
  qu’une ligne du journal ou du réseau, dans l’ordre des vols du jour.

## Cas particuliers

- **Hors ligne** : les comptes rendus et le journal déjà reçus s’affichent ; le réseau attend la connexion.
- **Sans lanceur** : IVAO et VATSIM ne se relisent qu’à travers le lanceur d’un poste.
- **Sans trigramme** : réglez-le (⚙) ; c’est lui qui choisit vos comptes rendus et vos lignes du journal.

<!-- chapter: website -->
# Site de la compagnie

Le lien entre l’appli et le site de la compagnie, qui n’a pas d’interface pour les applications : son journal des
vols et sa flotte arrivent par copier-coller (ou par le lanceur d’un poste), et l’adresse du site se règle ici, une
fois pour toute la compagnie.

## Comment s’en servir

**Mon journal des vols.** Sur le site, ouvrez la page « Log des vols » (le lien « Ouvrir la page » y mène), tout
sélectionner, copier, puis collez dans la zone de la carte et « Lire ». Seules vos lignes, celles de votre trigramme,
sont gardées ; elles nourrissent Mes vols.

**La flotte de la compagnie.** Même geste avec la page « Flotte » du site : les aéronefs, leurs indicatifs, leur base
et leur emplacement. Le compte rendu et la carte s’en servent.

**Rien n’est écrit sans vous.** Après « Lire », un aperçu dit ce qui change : lignes ou aéronefs nouveaux, modifiés,
inchangés (et, pour le journal, les lignes des autres pilotes, ignorées). « Enregistrer » écrit, « Annuler » laisse
tout comme avant.

**Lire depuis le lanceur.** Sur un poste où l’appli est servie par le lanceur, « Lire depuis le lanceur » va chercher la
page du site pour vous, sans collage, puis montre le même aperçu, avec **l’hôte d’où viennent les données** (« Lu sur le
site : … »). Si cet hôte n’est plus celui du dernier import enregistré, l’aperçu le signale : l’adresse du site s’écrit dans
le réglage de la compagnie, que chaque pilote peut modifier. Là où le site n’est pas joignable (téléphone sans lanceur),
le bouton s’efface et le collage reste le seul moyen.

**La compagnie.** La carte Compagnie donne le nom, l’adresse du site et le chemin de ses pages (« Enregistrer mon vol »,
journal, flotte, page d’un aéronef). Elle se modifie sur un écran d’ordinateur et s’affiche en lecture sur un
téléphone. Ce réglage est commun à toute la compagnie ; c’est lui qui active « Enregistrer et inscrire sur le site »
dans le compte rendu.

## Bon à savoir

- **L’appli n’écrit jamais sur le site** et ne connaît jamais votre mot de passe : vous vous connectez sur le site
  vous-même, et le favori « → Vol » du compte rendu remplit le formulaire sans le valider.
- **Coller le HTML** : copier la page depuis le navigateur garde les liens des aéronefs ; « Coller depuis le
  presse-papiers » les lit directement quand le navigateur le permet.
- **Le journal se complète** : les lignes que la page du site ne montre plus (pages précédentes) restent gardées.
- **La flotte se fusionne** : un aéronef de la page remplace celui déjà connu (ses indicatifs en plus sont gardés) ;
  ceux qui ne sont pas sur la page restent.

## Cas particuliers

- **Sans trigramme** : le journal ne peut pas choisir vos lignes ; réglez-le (⚙).
- **Adresse non réglée** : les liens vers les pages et l’inscription du vol attendent la carte Compagnie.
- **Hors ligne** : le collage marche toujours ; ce qui est enregistré part à la prochaine synchronisation.

<!-- chapter: settings -->
# Réglages

Les réglages de cet appareil (⚙ en haut de l’écran) : votre identité, ce que l’appli vous montre, comment les données
sont échangées, et ce que l’appareil garde hors ligne. Ils restent sur l’appareil, jamais synchronisés.

## Comment s’en servir

**L’état.** L’écran s’ouvre sur le bloc « État », avec la même pastille que le bouton ⚙ de l’en-tête (verte : une nouvelle ;
orange : de l’attention). Une ligne par chose, touchez-la pour agir : le vol en cours (vers la Carte), les comptes rendus à
écrire (vers le compte rendu prérempli), le trigramme manquant (vers « Identité »), la base aéronautique tant qu’elle n’est
pas prête (vers « Accès aux données »), l’état des données et le moyen d’échange (vers « Synchronisation », ou les conflits),
le lanceur, « Hors ligne » et, sur un téléphone, la position pendant un vol.

**Un point a toujours sa phrase.** Quand un pli des Réglages affiche un point (jaune : de l’attention ; rouge : urgent), son résumé dit ce qui est en défaut à la place de sa fréquence (« Accès aux données : le jeton expire dans 4 jours ») et la carte fautive affiche le même point devant son titre ; le ⚙ de l’en-tête dit la même chose dans son titre. Un jeton n’alerte pas avant 5 jours de son expiration : jaune de 5 à 2 jours, rouge la veille ; une fois expiré, la phrase est rouge en tête des Réglages et sous l’en-tête, tant qu’il n’est pas renouvelé.

**Les groupes.** Au niveau Découverte, l’écran montre sept cartes au plus, l’une sous l’autre : Identité, Accès aux
données, Synchronisation (quand elle sert), Usages, les Données hors ligne, la Sauvegarde (quand aucun échange n’est coché : l’appareil tient alors la seule copie), Niveau, Design et À propos. La clé météo, les fiches Little Navmap et l’accès du poste arrivent au niveau Courant. Aux niveaux Courant et Complet, l’écran est rangé **par fréquence d’usage** : toujours visibles, le bloc « État », l’affichage (niveau d’usage, design) et la compagnie de l’appareil ; ce qui sert parfois est replié, avec sa fréquence à droite : Données (une fois par mois), Synchronisation (en cas de souci), Appareil ; Administration est une ligne « › » qui ouvre sa propre page (avec « ← Réglages » pour revenir) ; ce qui ne sert qu’une fois est tout en bas, replié, sous « Mise en route » (identité, accès, créer ou rejoindre une compagnie) ; « À propos » ferme l’écran. Touchez un titre replié pour l’ouvrir. Un groupe qui
demande de l’attention (un avertissement, une erreur, ou la carte visée par une ligne orange de l’état) s’ouvre seul,
avec une pastille orange ; une ligne du bloc « État » ouvre le groupe de sa carte. Un groupe ouvert à la main le reste
tant que la page est ouverte. Les cartes de circonstance (réglages de la V2 trouvés, configuration reçue, reprise de
l’adhésion) viennent en tête, à tous les niveaux, et disparaissent une fois traitées. Une carte ouverte par son adresse
(le bouton « Données hors ligne » de l’assistant « Rejoindre la compagnie », par exemple) s’affiche seule, quel que soit
le niveau ; « ← Réglages » ramène à la liste.

**Votre identité.** Dans « Identité », tapez votre trigramme et vos identifiants VID IVAO, CID VATSIM et SimBrief, puis
« Enregistrer ». Les outils s’en servent pour préremplir ; à plusieurs, le trigramme est nécessaire. Le « Terrain habituel » (le terrain d’où vous partez le plus souvent) reste sur cet appareil, jamais synchronisé : choisissez-le dans la liste, seul un terrain connu est gardé ; il n’a qu’un effet, préparer en fond les données de son pays (sans compte) ; le vider ne retire aucune donnée. La liste des aérodromes proposés est celle d’OurAirports (domaine public), livrée avec la suite ; un code qui n’est ni dans cette liste ni dans votre base n’est pas gardé ; le pays n’est jamais deviné d’après les premières lettres du code.

**Le niveau.** « Niveau » choisit ce que le menu montre : Découverte, Courant ou Complet. Trois lignes : celle du niveau choisi est ouverte avec sa phrase, les deux autres sont repliées avec la leur (touchez à côté du nom pour la lire sans choisir) ; la case ronde choisit. Au toucher sur la phrase du niveau choisi, l’infobulle « Menu : » dit quels outils il montre ; un outil caché reste joignable par son adresse.

**La langue.** « Langue » choisit la langue de toute la suite : Automatique (celle du navigateur), Français, English, Deutsch ou Español. Le choix s’applique à tous les écrans et l’écran se recharge aussitôt. Il est propre à CETTE adresse du navigateur : localhost et 127.0.0.1 sont deux espaces séparés, qui gardent chacun leur langue.

**Le design.** « Design » montre une vignette par habillage — Standard, Cabinet, Durci — et le ton : Automatique
(comme le système), Jour ou Nuit. Un toucher l’applique aussitôt, sur cet appareil seulement. Un design réservé à
l’ordinateur ne s’applique pas sur un téléphone : la carte dit lequel est montré à la place, et sa vignette est marquée ;
toucher une vignette remplace ce choix.

**L’espacement.** « Espacement » règle la densité : Confortable (la cible du doigt, 44 px) ou Compact (28 px, plus de lignes à l’écran ; le texte garde sa taille). C’est un choix de l’appareil, jamais une détection : il s’applique aussitôt, seulement sur un écran de 760 px de large ou plus ; en dessous, la ligne n’est pas dessinée et rien ne change. La carte d’accueil le propose une fois, après sa note.

**Les usages.** La phrase en tête de « Usages » dit comment les données sont échangées. Sans case cochée, vous êtes
« Seul sur cet appareil » : rien ne part ailleurs. Cochez « Seul, sur plusieurs appareils » ou « À plusieurs (dépôt git
des données) » pour échanger. Sur un poste servi par le lanceur, l’appli lit et écrit déjà le dossier `data/`
du lanceur, même sans case cochée ; un usage d’échange le partage en plus par git.

**L’accès aux données.** Sur un téléphone ou sur le site, réglez dans « Accès aux données » le dépôt (compte/dépôt), la
branche et votre jeton personnel, puis « Tester » et « Enregistrer ». Sur un poste servi par le lanceur, pas de jeton ;
tant que `data/` n’est pas un dépôt git, la carte ouvre l’accès pour le récupérer ou le reprendre ; son dépôt distant se
règle dans la carte « Administration » (voir « Un dépôt git pour data/ »). Sur le poste du lanceur, la carte « Accès aux données » commence par une ligne « Dépôt des données : » qui donne l’adresse et la branche du dépôt distant : l’écran ne l’attend pas (le lanceur peut mettre plusieurs secondes à la lire), la ligne affiche « … » puis sa valeur, sans bouger ; ce qui dépend du dépôt (le volet « Dépôt distant » de l’Administration, par exemple) apparaît à son arrivée. Une limite de requêtes qui dure peut venir du jeton : le dépôt compte les requêtes par utilisateur du jeton, et un jeton de projet sert souvent plusieurs appareils. Un jeton par appareil, ou un jeton renouvelé, la lève.

**L’expiration du jeton GitHub.** GitHub ne donne pas la date d’expiration à une page : une ligne du bloc « État » vous la demande, et le champ facultatif « Ce jeton expire le » de la carte « Accès » la garde. Elle reste sur cet appareil (jamais dans le dépôt) et vous êtes prévenu 5 jours avant, comme avec GitLab, la date étant dite « déclarée ». Un jeton sans expiration se dit avec la case « Ce jeton n’expire pas » : la ligne disparaît. « Couper l’accès » oublie la date.

**Sans accès ni lanceur, pas de bases.** Un appareil sans accès réglé et sans lanceur — le site ouvert sur un téléphone
pour la première fois, par exemple — n’a ni base aéronautique (espaces, terrains, balises) ni base des aéronefs :
« Données hors ligne » le dit. Deux portes : réglez l’accès au dépôt des données, même sans cocher d’échange (il sert
alors seulement à lire les bases) ; ou, sur un poste avec lanceur, indiquez votre terrain habituel (Réglages › Identité › « Terrain habituel ») : le pays de ce terrain se construit seul, sans bouton ; un autre pays se construit quand un vol le demande (le bouton « Ajouter », suivi du pays), et Maintenance › Données reste la commande complète (les autres appareils reçoivent ensuite les bases par la synchronisation). Trois états distincts quand la base manque : le bloc d’état dit « Base aéronautique en cours de chargement… » (la lecture n’est pas finie : patientez) et « Base aéronautique non publiée » (l’accès marche, rien n’est publié dans le dépôt) ; sans accès réglé, il ne dit rien (un appareil jamais réglé n’est pas en erreur) : c’est l’écran qui a besoin de la base, Carburant par exemple, qui dit qu’elle manque (réglez l’accès ci-dessus ; une appli ajoutée à l’écran d’accueil a son propre stockage, rien de ce que vous aviez réglé dans Safari n’y est).

**La synchronisation.** La carte « Synchronisation » est la synthèse de ce qui n’est pas encore parti : en tête, un compte par sorte (fiches d’aéronefs, missions, vols, flotte ; « Autres » seulement
s’il y en a), puis la dernière réussie, le réseau et la dernière erreur. Une liste repliée par sorte donne ce qui attend : le titre lisible (par exemple « Fiche A320 Navy », « Vol LFPO → LFBO du 3/11 »),
la date, ✕ pour une suppression et, s’il y en a une, l’erreur qui retient la file ; sept éléments visibles au plus, « … et n de plus » pour le reste. Avec le lanceur du poste, « modifié ici » (pas encore
enregistré dans les données) et « à envoyer » (enregistré, pas encore parti) s’y ajoutent. « Tout envoyer » envoie et reçoit tout de suite ; sinon la synchronisation se fait seule au démarrage, toutes les
10 minutes en ligne et au retour du réseau. La carte se montre dès qu’un échange est coché ou que quelque chose attend. Dessous, une ligne dit ce qui vient de partir (« Parti à 18:04 : Fiches d’aéronefs : 2 · Missions : 1 », avec « dont 1 refusé(s) » s’il y en a) ; dépliée, elle donne les fichiers un à un par leur titre lisible, les refus d’abord avec la raison que le transport a donnée, sept au plus. C’est la dernière synchronisation qui a envoyé quelque chose : un passage à vide la laisse telle quelle, et rien n’est dit avant le premier envoi. Sur un poste avec lanceur, deux lignes disent **combien de temps a pris la synchronisation** : la dernière et **la plus longue d’aujourd’hui** (gardée sur cet appareil), en secondes, étape par étape (mise au net, commit, réception, envoi…), avec le nombre de commandes git et ce qui est parti (« 8 s — commit 1 s · réception 2 s · envoi 4 s · 12 commandes git (1 s) · 38 Ko envoyés ») ; un passage plus court ne remplace pas la plus longue, un autre jour l’efface.

**L’envoi arrêté.** Quand des données d’usage personnel (une base dont la licence l’interdit) sont dans les modifications en attente, la garde de publication du lanceur arrête l’envoi de ce poste : rien n’est parti, vols et fiches compris. La carte « Synchronisation » le dit (« Envoi arrêté : des données d’usage personnel sont dans les modifications en attente. Rien n’a été envoyé. »), avec une note, et, sur ce poste seulement, offre « Retirer la base des modifications en attente ». Le bouton ne fait rien d’office : il lit le plan, ouvre une question qui nomme les zones concernées et dit que les fichiers restent sur ce poste, rien n’est supprimé, et que l’ancien état est gardé sur ce poste, jamais envoyé ; sur votre accord seulement il retire la base de l’envoi, et rien n’est envoyé par ce geste : l’envoi suit comme d’habitude, automatiquement si l’échange est coché, ou par « Tout envoyer ». Si la liste a changé entre-temps, il la relit et redemande ; si une synchronisation tourne, il dit de réessayer. Un appareil appairé n’a pas ce bouton : le geste se fait sur le poste du lanceur.

**La sauvegarde.** Seul sur cet appareil, « Exporter (un fichier) » garde toutes vos données dans un fichier : c’est la
seule copie. Elle est offerte à tous les niveaux quand aucun échange n’est coché, et au niveau Complet seulement quand il y en a un (les données sont alors aussi dans le dépôt). Au niveau Découverte elle n’a que « Exporter (un fichier) » et « Importer (fusion)… » (de quoi reprendre un appareil neuf) ; « Remplacer par un fichier… », le seul qui écrase, vient au niveau Courant. Sous les boutons, les archives d’avant remplacement (les 3 dernières) sont listées, une ligne chacune : date et heure, nombre de fichiers, et à droite le symbole d’export (son nom dit de quelle archive il s’agit) — pour qu’aucune ne se perde avec la note qui suivait le remplacement. « Importer (fusion)… » la reprend sans rien perdre d’ici ; « Remplacer par un fichier… » efface d’abord ce qui est sur l’appareil, sauf ce que la sauvegarde ne contient pas : sans identité, le trigramme et l’accès de l’appareil restent ; avec un autre trigramme, il remplace celui d’ici et la question le dit.

**Vider les copies du dépôt.** Quand quelque chose semble bizarre, « Vider les copies du dépôt » (groupe « Appareil », et une ligne du bloc « État » y mène) vide les copies des fichiers du dépôt que l’appareil sait relire, puis les relit. Il dit les chiffres avant, ne pose qu’une question, envoie d’abord ce qui attend. Jamais vos envois en attente, votre profil (trigramme, accès), vos réglages, vos brouillons ni vos documents. Sans réseau, ou si le dépôt ne répond pas, rien n’est vidé : l’appareil garderait ses bases jusqu’au retour du réseau.

**Tout réinitialiser sur cet appareil.** Pour revenir comme au premier démarrage : « Tout réinitialiser » (groupe « Appareil », sous « Vider les copies du dépôt ») efface le profil, les réglages, les documents et les copies gardés sur cet appareil, puis relance la page sur le tutoriel. La fenêtre dit ce qui part et ce qui ne bouge pas (les données du poste), s’ouvre sur « Annuler », et son bouton rouge n’agit que sous le doigt ou la souris de la personne. Hors ligne, ou avec des envois en attente, rien n’est effacé. Sur un appareil appairé, le poste est prié de l’oublier ; s’il ne répond pas, la fenêtre le dit et vous retirez l’appareil dans Maintenance › Appareils connectés. Sur une adresse partagée avec d’autres sites (github.io), seul ce que la suite y a écrit est effacé.

**Les données hors ligne.** Chaque zone publiée a sa ligne : son état sur cet appareil, son cycle et sa taille.
« Garder hors ligne » la télécharge entière (de préférence en Wi-Fi) ; « Libérer » rend la place. Avec le lanceur, une ligne « Sur le poste (lanceur) » dit ce que pèsent les données locales du poste, dont les cartes que le lanceur garde ; elle se lit seulement, et n’existe pas sans lanceur. Les tailles s’écrivent partout dans les mêmes unités (Kio, Mio, Gio).

**Les travaux du lanceur.** Sur le poste qui a un lanceur, une carte (dans « Appareil ») dit ce que le lanceur fait maintenant : chaque travail sur deux lignes — quoi et depuis combien de temps (« Base · Mettre à jour (fr) — 2 min »), puis qui l’a demandé, depuis quel écran et pourquoi (« Vous (ABC), Carburant · pour le niveau Auto »). Une troisième ligne n’apparaît que pour une anomalie (arrêt demandé, sans réponse ; en orange) ou une explication (« ne se coupe pas : … », « Mis de côté : … » ; en gris). La croix d’un travail propre ouvre une question qui dit ce que l’arrêt laisse ; celle d’un travail qu’on ne coupe qu’à une étape demande l’arrêt tout de suite ; un travail qui ne se coupe pas n’en a pas. « Tout annuler » apparaît à partir de deux travaux et dit ce qui reste. La ligne « Travaux du lanceur » de la carte « État » en donne le compte (« 4 en cours · 2 en attente »). La carte n’existe que sur le poste, jamais depuis un appareil appairé. Tant qu’un travail court, la pastille de l’en-tête le dit en une ligne avec son compte et un filet d’avancement (« Procédures · Construire — 117 sur 141 ») ; sur un téléphone, c’est la bande sous l’en-tête, qui cède à tout avertissement déjà là. La toucher ouvre la carte « État » des Réglages, qui dessine les travaux avec « Arrêter » ; « reprise » s’affiche quand un travail repart après un redémarrage du lanceur ou un geste, jusqu’à ce que son compte avance. Un travail qui échoue laisse la pastille orange jusqu’à ce qu’on ait ouvert le détail ; la fin d’un travail est notée une fois, avec le compte constaté (« Cartes · Lire : terminé — 2 062 cartes lues. » ; « non lues » ne s’ajoute que si le travail publie lui-même un compte de lectures échouées).

## La clé météo

Le METAR marche sans clé. Le TAF, sur un appareil sans lanceur (téléphone, site), demande une clé personnelle et
gratuite d’avwx.rest : « Créer une clé sur avwx.rest ↗ » ouvre la page du fournisseur. Collez-la dans « Clé météo (TAF,
avwx.rest) », puis « Enregistrer » ; « Tester » demande le TAF d’un terrain, « Effacer » la retire. La clé reste sur cet
appareil seulement (rangée avec votre identité : elle survit à la fermeture du navigateur), jamais dans le dépôt ni dans
une sauvegarde, et n’est jamais réaffichée. Sur un poste servi par le
lanceur, elle est inutile : le lanceur fournit le TAF.

## Les fiches Little Navmap

Sur un poste servi par le lanceur, la carte « Fiches Little Navmap (.lnmperf) » exporte vos fiches de performances
vers les fichiers .lnmperf d’un dossier. La fiche JSON est la seule source : choisissez le dossier (celui de Little
Navmap est proposé quand il est trouvé), « Enregistrer », puis « Exporter les fiches » quand vous le voulez ; rien ne se
fait en arrière-plan. Une fiche sans fichier en reçoit un, une fiche changée réécrit le sien ; un fichier changé dans
Little Navmap, ou venu de Little Navmap seul, n’est jamais repris en silence ni écrasé : la carte le liste, et il
s’importe par Aéronefs › « Importer un fichier », qui montre la fiche avant de l’écrire. Un fichier n’est jamais
effacé : celui d’une fiche retirée est rangé dans le sous-dossier `_removed`. « Arrêter » coupe le lien. Les fiches à
qui il manque une valeur demandée par Little Navmap sont listées et ne sont pas écrites. Sur un téléphone, Carburant
télécharge la fiche en .lnmperf.

## Les clés d’API de la compagnie

Sur un poste servi par le lanceur, au niveau Complet, le bouton « Clés d’API de la compagnie (IVAO, EAD Basic) » de la carte
« Administration » déplie le réglage de la clé de l’API IVAO : elle reste dans le dossier `secrets/` du lanceur, jamais
dans le navigateur ni dans les données. « Tester » vérifie qu’IVAO répond ; « Effacer » la retire.

Sous la clé IVAO, le bloc « EAD Basic (EUROCONTROL) » reçoit l’identifiant et le mot de passe de votre compte EAD Basic : vous les donnez une seule fois au lanceur de cet ordinateur (dossier `secrets/`), qui les garde ; la page ne les réaffiche jamais, elle dit seulement s’ils sont enregistrés et quand. C’est un compte personnel, à créer par vous sur le site d’EUROCONTROL, pas une clé de la compagnie. Ils servent à « Lire les procédures de … » (un terrain par geste) et, dans Données, à « Mettre à jour » et à « Lire avec l’EAD ». EAD Basic est un outil de démonstration, aux données non opérationnelles, à n’utiliser qu’en simulation (l’avertissement reste affiché). « Effacer » les retire du lanceur. Un identifiant ou un mot de passe refusé suspend l’accès EAD pendant 24 h : vérifiez-les avant d’enregistrer.

<a id="settings-ivao-app"></a>Sous le bloc EAD Basic, un lien mène à l’assistant « Application IVAO (connexion des pilotes) » (carte du même nom, groupe « Administration », ou `#settings?card=ivaoapp`). C’est lui qui permet aux pilotes de se connecter à IVAO par le relais de la compagnie ou par ce poste ; son secret reste dans le lanceur (dossier `secrets/`), jamais dans la page ni dans les données.

1. Ouvrez la page d’IVAO que l’assistant indique (`https://developers.ivao.aero/create` ; compte IVAO requis).
2. Remplissez le formulaire : Name = le nom de la compagnie ; App Type = Third Party ; Active = Enabled.
3. Cliquez « + Add Redirect URL » une fois par adresse de retour que l’assistant liste, et collez-la sans la modifier (« Copier » la donne exacte).
4. Cliquez Submit, puis recopiez dans l’assistant le Client ID et le Client Secret qu’IVAO affiche.

Le lanceur écrit le Client ID et le Client Secret dans `secrets/ivao_oauth.json` : vous n’éditez aucun fichier, et la page ne les réaffiche jamais (elle dit seulement si l’application est enregistrée, et quand). « Tester » joint le document de découverte OpenID d’IVAO ; « Effacer » retire l’application. La clé API de l’application (`secrets/ivao.json`) est un autre réglage : celle d’une nouvelle application se reporte dans « Clé IVAO ».

## La tablette à côté du simulateur

<a id="settings-lan-access"></a>Vous volez sur le poste (X-Plane) et voulez la carte sur une tablette ou un téléphone : sur le poste servi par le
lanceur, « Accès du poste » ouvre l’appli Pilote aux appareils du même réseau local (ou lancez `lancer.cmd --lan`).

1. **Ouvrir aux appareils du réseau local** : la carte montre l’adresse à ouvrir sur l’appareil, son code QR et un
   code d’appairage à 8 chiffres. Windows peut demander d’autoriser Python : acceptez pour les réseaux privés
   seulement.
2. Sur la tablette, scannez le code QR avec l’appareil photo (ou tapez l’adresse), puis saisissez le code. Il n’est
   demandé qu’**une fois par appareil**.
3. La tablette voit alors les données du poste, la position du simulateur dans la pastille du vol et la mention
   « Lanceur de <poste> » en haut.

- **Réseau de confiance seulement** : tout passe en http, sans chiffrement. À la maison, oui ; sur un wifi public
  ou d’hôtel, jamais.
- L’accès se ferme avec le lanceur, ou par « Fermer l’accès ». Un appareil appairé le reste ; « Oublier les
  appareils » leur redemande à tous un code (tablette perdue, par exemple).
- Sur la tablette, l’appli ne marche pas hors ligne et n’utilise pas son GPS : le navigateur ne les accorde qu’en
  https. La position vient du simulateur du poste.
- Un code sert une seule fois et dure 10 minutes : « Nouveau code » en donne un autre. 5 codes faux d’un même
  appareil : une minute d’attente ; 30 en une heure : l’appairage se ferme jusqu’au prochain « Nouveau code ».
  « Oublier », à côté d’un appareil (avec sa date d’appairage, en UTC), retire celui-là seulement.
- Seule l’adresse principale du poste est ouverte ; les autres (VPN, machines virtuelles) seulement par « Les ouvrir
  aussi ». Une adresse qui ne peut pas s’ouvrir est nommée dans la carte ; la fenêtre du lanceur dit pourquoi.

## Un dépôt git pour data/

**GitHub ou GitLab ?** Ce n’est pas un réglage : le fournisseur est lu de l’adresse du dépôt distant et s’affiche en tête de « Administration › Dépôt distant de data/ » ; la carte « Accès aux données » y mène.

Sur un poste servi par le lanceur, au niveau Complet, le bouton « Dépôt distant de data/ » de la carte
« Administration » montre le dépôt distant de `data/` : son adresse et sa branche. Pour le régler ou en changer, tapez l’adresse (`git@hôte:compte/dépôt.git` ou `https://…`, sans mot de passe
ni jeton dedans) : « Vérifier » dit si le dépôt répond, « Enregistrer » le règle. Vers une autre adresse que celle de la configuration, une fenêtre Oui / Non s’ouvre sur l’ordinateur, pas dans la page : la carte le dit avant le clic ; répondez-lui (elle peut être derrière les autres fenêtres), puis revenez. Refusée, fermée ou déjà ouverte : la carte en donne la raison et `data/` reste tel quel. C’est voulu : une page piégée ne doit pas pouvoir envoyer vos données ailleurs. Rien ne bloque : un dépôt qui ne répond pas est
seulement signalé.

- **L’accès au dépôt** se règle sur l’ordinateur : clé SSH pour une adresse `git@…`, identifiants enregistrés dans Git
  pour une adresse `https://…`.
- **Le fournisseur** d’une configuration se choisit (github ou gitlab), il ne se devine pas ; le volet ne fait que lire l’adresse du dépôt distant (GitHub, gitlab.com, framagit.org, ou un GitLab auto-hébergé que la configuration de l’appareil nomme avec le même hôte ; sinon « Fournisseur non reconnu »). En tête du volet, « Fournisseur : GitLab · projet groupe/projet » (le projet est un lien vers sa page) ; pour GitLab, le lien « Jetons des pilotes » mène à la création des jetons d’accueil ; pour GitHub, le volet propose de saisir l’adresse d’un projet GitLab, car l’accueil par jeton de projet le demande. La page ne fait que proposer : changer de dépôt passe, comme toujours, par la fenêtre Oui / Non du lanceur. La configuration exportée contient toujours le fournisseur (github ou gitlab ; un dépôt inconnu est refusé, jamais exporté comme « autre »), et le côté du pilote s’ouvre dessus. Une ancienne configuration sans fournisseur n’est acceptée que pour github.com. Sans lanceur, une configuration GitLab s’applique sur l’appareil comme une configuration GitHub.
- **À plusieurs par git**, ce dépôt distant est nécessaire : sans lui, la case « À plusieurs » ne mène nulle part, et
  la carte « Usages » le rappelle.
- **Données de ce poste absentes ou sans git** : la carte « Accès aux données » ouvre un accès, à tous les niveaux. Les données de ce poste ne font pas partie du dépôt du code ; elles deviennent leur propre dépôt git, relié au dépôt des données. Tapez l’adresse du dépôt des données,
  et au besoin un identifiant et un mot de passe ou jeton (jamais gardés par la page ; « Se souvenir » les confie à Git
  sur cet ordinateur). Sans données sur ce poste, « Récupérer les données » les clone ; avec des données qui ne sont pas dans un dépôt git, « Reprendre les données de ce poste dans ce dépôt » les relie au dépôt. La carte suit le travail et relit l’état à la fin ;
  un échec est expliqué, rien n’est perdu.
- **Historique du dépôt réécrit** (par exemple pour en purger de gros fichiers) : la synchronisation de ce poste refuse
  alors toute fusion et le dit ; rien n’est perdu. Ici, « Reprendre le nouvel historique » montre d’abord ce qui
  repartira (vos commits, les fichiers des données reportés), pose une question, garde l’ancien état dans une référence
  locale, reporte vos fichiers des données sur le nouvel historique, puis synchronise. Un fichier hors des données
  synchronisées n’est jamais renvoyé.

## Créer un compte et un jeton

<a id="settings-github-token"></a>**Compte et jeton GitHub (pilote).** Pas encore de compte GitHub ? Créez-le, puis créez votre jeton selon le dépôt des données.

1. Allez sur https://github.com/signup, vérifiez l’adresse e-mail, choisissez un nom d’utilisateur simple.
2. Donnez ce nom à l’administrateur : il vous invite sur le dépôt des données.
3. Acceptez l’invitation reçue par e-mail (https://github.com/<dépôt>/invitations).

**Dépôt d’un utilisateur** (GitHub n’y permet pas de jeton à grain fin limité à ce dépôt) : un jeton « classique ».

1. Connectez-vous à GitHub avec le compte invité sur le dépôt.
2. Ouvrez https://github.com/settings/tokens/new?scopes=repo&description=SOG%20Pilote (un jeton « classique », déjà prérempli ; ou : votre avatar › « Settings » › « Developer settings » › « Personal access tokens » › « Tokens (classic) » › « Generate new token (classic) »).
3. « Note » : SOG Pilote.
4. « Expiration » : « Custom », dans un an.
5. « Select scopes » : « repo » seulement (déjà cochée).
6. « Generate token », puis copiez-le tout de suite : GitHub ne le montre qu’une fois.
7. Collez-le dans « Jeton personnel ». Ne l’envoyez jamais dans un message.

Ce jeton classique ouvre tous les dépôts de votre compte : si ce compte en a d’autres, créez plutôt un compte GitHub dédié au vol.

**Dépôt d’une organisation** : un jeton à grain fin.

1. Connectez-vous à GitHub avec le compte qui a accès au dépôt.
2. Ouvrez https://github.com/settings/personal-access-tokens/new.
3. « Token name » : SOG Pilote.
4. « Expiration » : « Custom », dans un an.
5. « Resource owner » : l’organisation.
6. « Repository access » : « Only select repositories », puis le dépôt.
7. « Permissions » › « Repository permissions » › « Contents » : « Read and write » (« Metadata » en lecture vient seul).
8. « Generate token », puis copiez-le tout de suite : GitHub ne le montre qu’une fois.
9. Collez-le dans « Jeton personnel ». Ne l’envoyez jamais dans un message.

À son expiration, créez-en un autre de la même façon. L’organisation doit accepter les jetons à grain fin (réglages de l’organisation › Personal access tokens).

<a id="settings-gitlab-pilot-token"></a>**Jeton d’un pilote sur GitLab, à la main (administrateur).** Un jeton de projet par pilote ; avec le lanceur, « Créer son jeton » (écran « Jetons des pilotes ») le crée à votre place.

1. Ouvrez la page des jetons d’accès du projet (Settings › Access tokens).
2. « Token name » : le trigramme du pilote.
3. « Expiration date » : 90 jours conseillés, 365 au plus, jamais sans date.
4. « Role » : Developer.
5. « Scopes » : api, et rien d’autre.
6. Cliquez « Create project access token », puis copiez le jeton tout de suite : GitLab ne le montre qu’une fois.
7. Vérifiez que la branche des données autorise les Developers à pousser (Settings › Repository › Protected branches : « Allowed to push and merge » = « Developers + Maintainers », force push désactivé), sinon les écritures échouent avec une erreur 403.

Pour retirer l’accès d’un pilote : Settings › Access tokens › Revoke, sur la ligne de son trigramme.

## Configurer un pilote

**Préparer la configuration (administrateur).** Dans la carte « Administration » (niveau « Complet »), « Ajouter un pilote » prépare la configuration d’un pilote (voir « Ajouter un pilote (administrateur) » plus bas). Elle donne **trois formes de la même configuration** : le fichier sog-config-<TRI>.json, le lien et son code QR ; envoyez celle que vous voulez. Le pilote scanne le code QR avec l’appareil photo de son téléphone : il ouvre le lien, qui mène à l’assistant. Elles contiennent la compagnie, le dépôt des données, le trigramme et le mode d’emploi du jeton, jamais de jeton ni de secret ; le propriétaire du dépôt (utilisateur ou organisation) y est noté, il décide du jeton à créer. Pour un dépôt GitHub, invitez d’abord le nom GitHub du pilote sur le dépôt, avec le droit Write (le lien mène à la page des collaborateurs du dépôt).

**Rejoindre la compagnie (pilote).** Le code QR (scanné avec l’appareil photo du téléphone : il ouvre le lien), le lien, « Rejoindre la compagnie… » (carte « Accès aux données » : l’assistant sans configuration demande de coller le lien reçu, ou de choisir le fichier) et la troisième carte du tutoriel du premier démarrage ouvrent l’assistant « Rejoindre la
compagnie », un écran par pas : la configuration reçue ; le compte (le créer s’il n’existe pas, avec le lien
d’inscription) et le nom d’utilisateur ; l’invitation à accepter ; le jeton, pas à pas (classique pour le dépôt d’un
utilisateur, à grain fin pour celui d’une organisation) ; le jeton collé et testé ; les identifiants réseau ; enfin «
Terminer et synchroniser », puis les données hors ligne. Les cases cochées restent sur l’appareil : une carte des
réglages propose de reprendre là où vous en étiez. Le tutoriel « Rejoindre la compagnie » suit les mêmes pas.

**Rejoindre pour un projet GitLab (pilote).** Quand la configuration reçue est un projet GitLab, vous n’avez rien à créer : ni compte, ni invitation, ni jeton. L’assistant n’a que trois écrans : la configuration lue (compagnie, projet), puis « Coller le jeton » — collez le jeton que l’administrateur vous a envoyé à part (jamais dans le lien) ; votre trigramme est lu de la configuration, vous ne le tapez pas — puis « Terminer et synchroniser ». Vos identifiants VID, CID et SimBrief se renseignent plus tard dans Réglages › Identité. Avant d’accepter le jeton, l’appli demande à GitLab de quel jeton il s’agit. Un jeton personnel (qui vaut pour tous vos projets) donne une question : préférez le jeton de projet demandé à l’administrateur ; si vous répondez « Non », rien n’est enregistré. Un jeton sans date d’expiration (ou à plus d’un an), ou qui a plus de droits que nécessaire, est signalé par une ligne d’avertissement, sans vous bloquer. La carte « Accès aux données » dit la même chose d’un jeton personnel, sans question : seul avec votre propre dépôt, un jeton personnel est le bon.

**Rien de plus que le fichier.** Seul ce que contient la configuration est réglé, et l’accès n’est enregistré qu’une
fois le jeton testé ; « Tester » dit ce qui ne va pas : invitation pas encore acceptée, jeton mal copié ou expiré, jeton
sans droit sur le contenu. Un jeton classique ouvre tous les dépôts du compte : pour le dépôt d’un utilisateur, un
compte GitHub dédié au vol est conseillé. Un fichier d’un autre format est refusé avec un message. La compagnie n’est
écrite dans le dépôt que s’il n’en a pas encore. Sur un poste dont data/ suit déjà ce dépôt, l’assistant saute le compte
et le jeton. Sans lanceur, l’appli joint un dépôt GitHub ou un projet sur une instance GitLab (gitlab.com) :
collez l’adresse du projet (https://gitlab.com/groupe/projet) et le jeton d’accès de projet que l’administrateur vous a
donné ; le jeton n’est envoyé qu’à cette instance. Quand la configuration reçue ou l’accès de l’appareil est un projet GitLab, la carte « Accès aux données » attend l’adresse du projet et décrit le jeton de projet (rôle Developer, `write_repository`).

## Administration

**Les pages d’administration.** Au niveau « Complet » (carte « Niveau »), la carte « Administration », sous « À propos
», réunit les pages d’administration et d’essai, **un bouton par page**, chacun avec une phrase ; aux autres niveaux, elle
n’apparaît pas, et rien de l’administrateur n’est sur les autres cartes. Dans l’appli : le bouton « Réglage des seuils de la carte » (`#maps?tune=1`, en lecture seule sur un téléphone ; il ouvre la page de réglage : pour chaque élément de la carte et chaque mode, les zooms où il apparaît, enregistrés pour la compagnie, `airline/map_profiles.json` ; un mode que vous n’avez jamais enregistré reprend les seuils d’un mode réglé, la page le dit ; le curseur « Complexité » de la carte ne fait que décaler le zoom), retour par la flèche de retour ; le bouton « Limite de la zone du vol »,
qui déplie une case « Afficher le filet de la limite de la zone du vol » (enregistrée aussitôt pour la compagnie, avec les seuils, dans
`airline/map_profiles.json`, clé `edge` ; le filet est affiché tant que vous n’avez rien réglé) ; le bouton « Seuils de piste sur la carte », qui déplie une liste de 8 à 16 : le zoom à partir duquel la carte dessine les seuils de piste (enregistré aussitôt pour la compagnie, même fichier, clé `runwayZoom` ; 11 tant que vous n’avez rien réglé) ; le bouton « Ajouter un pilote » (voir plus bas) ; sur un poste servi par le lanceur, les boutons
« Dépôt distant de data/ » et « Clés d’API de la compagnie (IVAO, EAD Basic) », qui déplient leur réglage (voir « Un dépôt git pour
data/ » et « Les clés d’API de la compagnie ») ; la feuille de route (`#roadmap`, qui s’ouvre sur « Plan » : un total « n capacités livrées sur m », un encadré orange qui compte les questions à cadrer (chacune écrite en une ligne, au toucher), six blocs repliés (Vol, Base, Missions, Analyses, Équipe, Cadre) avec leur « n livrées sur m », au plus 7 lignes par fonction (en cours, annoncées, à cadrer, puis livrées) ; une capacité en cours, annoncée ou à cadrer, et une capacité livrée qui a une fiche ouverte, portent une température, Froid, Tiède ou Chaud : le toucher sur sa ligne l’ouvre en trois boutons de 44 px et un commentaire (« pourquoi cette température »), écrits par le lanceur dans `organisation/PRIORITES.json` ou, sans lanceur, gardés sur l’appareil (« non envoyé ») ; 7 capacités chaudes au plus, la huitième est éteinte avec sa cause écrite dessous ; « Priorités » montre en tête les capacités chaudes (dépliées), puis les six blocs repliés dans l’ordre du plan, puis les froides (repliées), les bogues sous leur capacité, un amendement sous chaque fiche) ; la recette (`#recette`) : un test fonctionnel par fiche livrée, avec « Validé », « Refusé » et un commentaire (obligatoire pour un refus), écrits par le lanceur dans `organisation/RECETTE.json` ; un défaut déjà connu est dit « en cours, ne pas retester » ; un second onglet « À trancher (n) » pose les points à décider en QCM avec un champ libre (réponses écrites par le lanceur dans `organisation/DECISIONS_REPONSES.json` ; sans lanceur, au téléphone, ou sur un poste dont le lanceur n’a pas de dossier `organisation/`, les réponses et les verdicts partent par le dépôt des données, et le poste qui a ce dossier les verse sans geste dans ses fichiers, la plus récente l’emportant (« du téléphone »), une entrée datée de plus de 5 min dans le futur étant ignorée et comptée ; une réponse ou un verdict qui ne part pas le dit par une note, avec sa raison) ; un onglet « Lecteurs à corriger (n) », présent quand il y a des remarques sur les lecteurs, les liste une ligne chacune (le fichier, la remarque, « Attendu : … » et, s’il y a lieu, « Bloque : … ») avec deux gestes, « Pris en compte » et « Relivré », écrits comme la réponse d’un point à trancher ; la ligne reste jusqu’à ce qu’elle soit résolue (fermée par le relais, une fois la livraison constatée), et le nombre de l’onglet compte celles qui ne sont pas encore relivrées ; chaque section dit en tête ce qu’elle demande : essayer, décider, corriger ; et le diagnostic de la carte « À propos ».

**L’assistant de l’administrateur.** Le bouton « Assistant de l’administrateur » (carte « Administration », ou l’adresse `#settings?card=assistant`) prend l’administrateur par la main : six étapes, dans l’ordre, chacune avec son état lu sur l’installation (fait, à faire, facultatif, inconnu), une phrase et un bouton vers la carte qui règle l’étape. La première étape à faire a le bouton coloré. Le dépôt des données (un dépôt distant pour data/ et, pour GitLab, votre jeton d’administrateur sur ce poste), la compagnie (son nom, dans le module Site ; votre trigramme est dans Réglages › Identité), la base aéronautique (au moins une zone publiée), le premier pilote (« Ajouter un pilote »), puis, facultatifs, les aéronefs et les clés (IVAO, EAD). L’état de l’installation, tel que le cadre le donne, est en bas. L’assistant n’écrit rien : chaque bouton ouvre la carte qui existe déjà.

**Ajouter un pilote (administrateur).** Au niveau « Complet », le bouton « Ajouter un pilote » de la carte « Administration » (là où l’export est possible) prépare tout pour un pilote qui n’a encore rien. Tapez son trigramme, son nom si vous voulez le saluer, la langue du message et l’adresse de l’appli publiée, puis « Préparer » : vous obtenez le fichier, le lien et le code QR (trois formes de la même configuration), vos gestes, et un message prêt à copier, dans la langue choisie. Pour un dépôt GitLab, vos gestes sont : créer le jeton de projet du pilote (un par pilote, nom = son trigramme, rôle Developer, portée `api`, date d’expiration à 90 jours conseillés et 365 au plus, jamais sans date), le copier tout de suite (GitLab ne le montre qu’une fois), vérifier que la branche des données laisse pousser les Developers, et savoir révoquer (Settings › Access tokens › Revoke). Avec le lanceur, « Créer son jeton » ouvre l’écran « Jetons des pilotes » avec le trigramme déjà tapé : le lanceur crée le jeton avec celui de l’administrateur ; les gestes à la main restent repliés dessous. Sans lanceur, ils sont ouverts. **Envoyez le jeton à part du message** (un autre canal, ou collez-le devant le pilote) : il ne figure jamais dans le lien ni dans le message. Pour un dépôt GitHub, les gestes sont ceux de l’export.

<a id="settings-sources"></a>**Sources des données.** Le bouton « Sources des données » (`#sources`, niveau Complet) liste les sources des données aéronautiques que la suite utilise, envisage ou a écartées : pour chacune, ce qu’elle donne, sa licence, son statut et un lien qui s’ouvre dans un nouvel onglet ; pour celles qui changent à chaque cycle AIRAC (SIA, VAC, eAIP, CIFP), le lien est celui du cycle en vigueur, écrit en haut de l’écran. L’écran ne télécharge rien. Sous le bouton de la carte Administration, l’adresse absolue de l’écran, à ouvrir ou à mettre en favori (« Copier le lien »). Il remplace le laboratoire des données, retiré le 28 octobre 2026.

**Les bancs, sur un poste.** Servis par le lanceur, ils ne s’ouvrent que sur un poste avec lanceur (ailleurs, ils sont
nommés sans lien) ; chemins relatifs à la racine de la suite : `frame/aerodb/bench.html` et `frame/aerodb/offline_bench.html` (base aéronautique, en ligne et hors ligne),
`frame/store/test/` (couche de données, contre le faux GitHub) et `modules/maps/test/render.html` (rendu de la carte).

**Les pages V2.** Plus aucun bouton dans cette carte : toutes les pages de l’ancienne version (Paramètres › Maintenance, Premier lancement, studio cartographique…) sont rangées dans l’écran « Anciennes pages (V2) » (`#legacy`), dernière entrée de la colonne de navigation de chaque application, au niveau Complet.

## Bon à savoir

- **Compte IVAO** : la carte « Compte IVAO » relie cet appareil à votre compte IVAO par le relais de la compagnie (ou
  le lanceur du poste) : « Se connecter à IVAO » ouvre la page d’IVAO, puis revient ici. Le relais garde le secret de
  l’application de la compagnie ; votre jeton reste sur cet appareil, renouvelé de lui-même, jamais dans une sauvegarde.
  « Délier » l’efface et demande à IVAO de retirer l’accès ; si IVAO ne le peut pas, la suite vous dit de le retirer
  dans votre compte IVAO. Sans application IVAO réglée, le bouton est éteint et la carte dit où elle manque : sur ce poste,
  Administration › « Application IVAO » la règle (elle donne l’adresse de retour à déclarer chez IVAO) ; sur le relais,
  l’administrateur la règle.
- **Appareils** : un seul écran, Maintenance › « Appareils connectés », pour tous les appareils des pilotes, qu’ils viennent du
  réseau local ou du relais de la compagnie (quand le lanceur tourne en relais, derrière le proxy inverse du NAS, en
  https). Un pilote appaire chaque appareil une fois avec un code à 8 chiffres que l’administrateur demande là pour son
  trigramme (une fois, 10 minutes, sur l’un ou l’autre canal) ; ses écritures sont signées de ce trigramme. Chaque ligne
  dit le canal de l’appareil ; celle d’un appareil appairé par le code de la console dit « code de console », et
  « Nommer » lui pose un trigramme. Un appareil perdu, ou tous ceux d’un pilote qui part, s’y révoquent.
- **Mise à jour de la suite** (Administration, avec le lanceur) : choisir un canal — stable, préversions, ou suivi du
  développement —, « Vérifier » dit ce qui changerait sans rien toucher, puis « Mettre à jour » (après une question). Jamais de
  retour en arrière ; refusé si des fichiers de la suite ont été modifiés sur ce poste, et pendant un travail du module
  Données ou une synchronisation (réessayez quand il est fini). Les données ne sont pas touchées. La version prise est celle
  que le dépôt de la suite annonce : ses étiquettes ne sont pas signées, la confiance est la même qu’une mise à jour faite à
  la main par git. C’est celle que « Vérifier » a montrée : si le canal a changé entre-temps, rien n’est écrit et le volet
  demande de vérifier à nouveau.
  Ensuite, fermez la fenêtre du lanceur et relancez lancer.cmd.
- **Dossiers du poste** (Administration, avec le lanceur) : où sont la suite, les données, les téléchargements, les
  bases et les fiches de Little Navmap sur ce poste, chemin en lecture seule et d’où il vient ; « Ouvrir » montre le
  dossier dans l’explorateur. Un chemin se change là où il est dit, jamais ici ; X-Plane est inconnu du lanceur.
- **Sites que la suite peut contacter** (Administration, avec le lanceur) : les sites que les pages de la suite ont le droit
  d’appeler, en lecture seule, rangés selon leur origine (le code, la configuration, chaque module, les pages d’outil, ceux
  que vous avez ajoutés), chacune dans un pli fermé qui dit son nombre de sites (seul « Ajoutés par vous » est ouvert), tous en https ; un site que le lanceur appelle à la place de la page porte la mention « passe par le lanceur ».
  Un site se retire dans Maintenance, jamais ici.
  Un dernier pli, « Lu par le lanceur », dit ce que le lanceur lit lui-même, à quoi sert chaque site et quand il est lu (sans geste, quand un vol en a besoin, à l’ouverture d’un écran que la ligne nomme, ou à votre demande).

<!-- generated:launcher-sites:begin (tools/help_sites.py --write ; do not edit by hand) -->
Lus par le lanceur, sans passer par une page (liste calculée à partir de ses tables fermées de sites ; pour chaque site, à quoi il sert, puis ce qui déclenche la lecture : « sans geste » : le lanceur la fait seul, dans la limite dite ; « quand un vol en a besoin » : un vol, ou le besoin d’un terrain ou d’un cycle, la demande, jamais d’office ; « à l’ouverture de … » : l’écran nommé la demande en s’ouvrant ; « à votre demande » : un bouton, un clic ou un import) :

- `aeronav.faa.gov` : base aéronautique d’un pays ; à votre demande.
- `aim-prod.avinor.no` : site d’un éditeur d’eAIP ; à votre demande.
- `aim.eans.ee` : site d’un éditeur d’eAIP ; à votre demande.
- `aip.dfs.de` : base aéronautique d’un pays ; à votre demande.
- `aip.enaire.es` : base aéronautique d’un pays ; à votre demande.
- `airframedb.com` : types d’aéronefs ; à votre demande.
- `ais.lgs.lv` : site d’un éditeur d’eAIP ; à votre demande.
- `ais.nav.pt` : site d’un éditeur d’eAIP ; à votre demande.
- `api.github.com` : secteurs des contrôleurs (VATSpy) ; à votre demande.
- `atc-bookings.vatsim.net` : réservations ATC de VATSIM ; à votre demande.
- `cfapps.icao.int` : types d’aéronefs ; à votre demande.
- `doc8643.icao.int` : types d’aéronefs ; à votre demande.
- `eaip.avians.is` : base aéronautique d’un pays ; à votre demande.
- `eaip.eans.ee` : site d’un éditeur d’eAIP ; à votre demande.
- `eaip.isavia.is` : base aéronautique d’un pays ; à votre demande.
- `eaip.lvnl.nl` : site d’un éditeur d’eAIP ; à votre demande.
- `en.wikipedia.org` : types d’aéronefs ; à votre demande.
- `files.pythonhosted.org` : bibliothèques Python facultatives ; à votre demande.
- `learningzone.eurocontrol.int` : types d’aéronefs ; à votre demande.
- `nfdc.faa.gov` : base aéronautique d’un pays ; à votre demande.
- `nms.aim.faa.gov` : routes NAT du jour (Atlantique Nord, FAA) ; à l’ouverture de la Carte.
- `nms.aim.faa.gov` : routes NAT du jour (Atlantique Nord, FAA) ; quand un vol en a besoin.
- `nomads.ncep.noaa.gov` : météo du monde (prévision mondiale) ; sans geste, au plus une fois toutes les 6 h.
- `overpass-api.de` : sol d’un terrain : pistes de circulation, postes, points d’attente (OpenStreetMap) ; quand un vol en a besoin, au plus une fois par cycle AIRAC pour chaque terrain ; après un échec, pas de nouvel essai avant 10 min ; avant 1 h après 3 échecs ; avant 6 h après 6 échecs.
- `pypi.org` : bibliothèques Python facultatives ; à votre demande.
- `raw.githubusercontent.com` : secteurs des contrôleurs (VATSpy) ; à votre demande.
- `s3.openaip.net` : base aéronautique d’un pays ; à votre demande.
- `services6.arcgis.com` : base aéronautique d’un pays ; à votre demande.
- `www.aidu.mod.uk` : base aéronautique d’un pays ; à votre demande.
- `www.airnav.ie` : base aéronautique d’un pays ; à votre demande.
- `www.ais.fi` : site d’un éditeur d’eAIP ; à votre demande.
- `www.aurora.nats.co.uk` : cartes ouvertes par la carte ; à votre demande.
- `www.aviationfanatic.com` : types d’aéronefs ; à votre demande.
- `www.ead.eurocontrol.int` : base aéronautique EAD, avec votre compte ; à votre demande.
- `www.faa.gov` : base aéronautique d’un pays ; à votre demande.
- `www.lvnl.nl` : site d’un éditeur d’eAIP ; à votre demande.
- `www.navcanada.ca` : base aéronautique d’un pays ; à votre demande.
- `www.nm.eurocontrol.int` : RAD d’EUROCONTROL (restrictions de route) ; à votre demande.
- `www.sia.aviation-civile.gouv.fr` : base aéronautique d’un pays ; à votre demande.
- `www.sia.aviation-civile.gouv.fr` : cartes ouvertes par la carte ; à votre demande.
- `www.sia.aviation-civile.gouv.fr` : procédures d’un terrain (SIA) ; quand un vol en a besoin, au plus une fois par cycle AIRAC pour chaque terrain ou archive lu.
- `www.simbrief.com` : types d’aéronefs ; à votre demande.
- `www.wikidata.org` : types d’aéronefs ; à votre demande.
<!-- generated:launcher-sites:end -->
- **Jetons des pilotes (GitLab)** : dans l’application Maintenance, sur le poste du lanceur, « Jetons des pilotes »
  crée un jeton d’accès de projet par pilote (à son trigramme, rôle Developer, un an au plus) et le révoque. Après
  « Créer le jeton », l’écran ne montre que lui, en haut : copiez-le aussitôt (il ne sera plus affiché), avec ce qu’il
  faut dire au pilote et le lien vers son message (« Ajouter un pilote ») ; la liste « Jetons existants » est repliée
  dessous, le nouveau y est « créé à l’instant ». Le lanceur s’y sert du jeton de l’administrateur, qu’il ne montre jamais : un jeton d’accès personnel
  de votre compte GitLab (Préférences › Jetons d’accès), portée api, avec une expiration (un an au plus), ce compte étant
  Maintainer ou Owner du projet. Collez-le dans « Jeton de l’administrateur », sous la liste ; « Tester le jeton de
  l’administrateur » dit le compte, son rôle, ses portées et son expiration ; le titre du bloc dit si un jeton est posé (sa date, l’instance, le
  projet, l’heure du dernier test), jamais sa valeur. Un refus de GitLab est dit par sa cause :
  jeton refusé (absent, expiré ou sans api), compte qui n’est pas Maintainer, projet introuvable. La branche des
  données doit être protégée, ouverte au rôle Developer et sans poussée forcée (sur gitlab.com, la branche par défaut
  est réservée aux Maintainers) :
  l’écran le vérifie, et « Ouvrir la branche aux Developers » le fait après une question, posée aussi avant le premier
  jeton. Un pilote dont le jeton est refusé à l’écriture lit « la branche main du projet n’est pas ouverte aux
  Developers ».
- **Expiration des jetons (GitLab)** : la liste « Jetons existants » dit pour chaque jeton « expire le … · dans 12 jours » (rien avant 5 jours, orange de 5 à 2 jours, rouge la veille, « a expiré le … » une fois la date passée) ; la date est relue chez GitLab à chaque ouverture, rien n’en est gardé. Sur le poste du lanceur, le bloc « État » des Réglages dit « 2 jetons de pilote expirent bientôt (le plus proche : …) » : le nombre et la date la plus proche, relus au plus une fois par jour, jamais un nom. Pour son propre jeton, l’appareil garde seulement la date d’expiration que GitLab donne (jamais le jeton), la relit au plus une fois par jour, la dit dans le bloc « État » et, sous 5 jours (rouge la veille ; une fois expiré, la phrase est en tête des Réglages et sous l’en-tête), une fois par jour dans une notification. Un jeton refusé ne se dit « expiré le … » que si cette date connue est passée : GitLab répond de la même façon à un jeton expiré, révoqué ou inconnu. Avec GitHub, aucune date n’est lue (le navigateur ne peut pas lire l’en-tête qui la donne).
- **Le jeton** : sur github.com, un jeton à grain fin, sur le seul dépôt des données, « Contents » en lecture et
  écriture, 90 jours au plus ; sur GitLab, un jeton d’accès de projet (un par pilote, à son trigramme), créé par
  l’administrateur. Il n’est jamais réaffiché ; ne le collez dans aucun message.
- **Vos réglages restent après la fermeture du navigateur** : l’identité, le jeton et la clé météo sont rangés au même
  endroit de l’appareil, jamais synchronisés ni dans une sauvegarde. Si Safari vous les a quand même fait perdre (il
  efface le stockage d’un site peu visité), ajoutez l’appli à l’écran d’accueil : elle y est mieux gardée. Le diagnostic
  (« Copier ») dit si le navigateur a promis de ne pas effacer (`storage.persisted`).
- **Couper l’accès** : efface le jeton de cet appareil ; vos écritures en attente restent et partiront quand l’accès
  sera de nouveau réglé. Téléphone perdu ou volé : supprimez aussi le jeton chez l’hébergeur (github.com, gitlab.com…).
- **Réglages de la V2** : si ce navigateur a déjà servi à la V2, la carte « Réglages de la V2 trouvés » propose une fois
  de reprendre votre identité et votre accès.
- **À propos** : liens vers cette aide et la feuille de route (ce qui est livré, en cours, prévu), puis le
  diagnostic, replié : transport, dernière synchro, erreurs, arbre du dépôt, bases de référence et base aéronautique,
  ligne par ligne ; « Copier » met le tout dans le presse-papiers, à coller dans votre message pour signaler un
  problème. Le
  jeton n’y figure jamais.

**La compagnie.** Au niveau Complet (ou par #settings?card=company), la carte « Compagnie » liste les compagnies de data/airline/index.json et « Personnel » : le nom, le code, les réseaux (IVAO, VATSIM, hors ligne) et le nombre d’aéronefs de la flotte. La carte s’appelle « Compagnie de cet appareil » : une liste à boutons radio, une ligne par compagnie (le nom, le code, le genre dit en toutes lettres — « Commerciale », « Escadrille SO » ou « Personnel » —, les réseaux et la flotte). Toucher une ligne en fait la compagnie courante de cet appareil (le choix est propre à l’appareil) : seuls les boutons radio changent, la liste ne se redessine pas. Tant que le cadre ne sait pas encore enregistrer ce choix, les boutons sont gris et la carte le dit. Dessous, la fiche de la compagnie choisie (les autres n’en ont pas), dépliée : le **genre** (deux boutons radio, une phrase chacun) puis les **familles de missions** (une case par famille : le sigle et le nom), cochés d’après le genre tant que rien n’a été coché ; cocher ou décocher écrit themes.json, une famille au moins reste cochée. **Ajouter une famille** (un sigle de 2 à 8 lettres ou chiffres, un nom de 1 à 40 caractères ; huit au plus ; une **lettre** libre est proposée pour numéroter les comptes rendus de la famille, refusée avec ses raisons si une famille de la table, M, D, X ou une autre famille ajoutée l’a déjà ; une famille ajoutée avant les lettres reçoit une lettre libre proposée, écrite seulement quand on la fixe) et **Ajouter une série** (une famille de la liste, un nom ; vingt par famille) : le nom saisi dans la langue de l’écran est recopié dans les quatre langues ; la famille ou la série s’enlève avec « Retirer ». Trois gestes suivent, dans cet ordre : « Créer une compagnie » ouvre un **assistant sur le même écran** : le pas **Identité** (le nom ; le code, proposé d’après le nom et modifiable, 2 à 8 lettres minuscules ou chiffres, jamais déjà pris ; le **genre**, Commerciale ou Escadrille SO, Commerciale préchoisie ; les réseaux), puis le pas **Familles de vols** (celles du genre, cochées d’avance : décochez ce que vous ne volez pas ; rien n’est écrit pour les familles si vous n’y touchez pas), puis le pas **Flotte** (« Flotte · 2 aéronefs » : cherchez un type dans la base des fiches, tapez l’immatriculation, « Ajouter l’aéronef » ; « Retirer » ; « Plus tard » si vous préférez ajouter les aéronefs depuis Aéronefs), puis le **Résumé** en mots (« Rennes Motoculture · Commerciale · IVAO · 1 famille · 2 aéronefs »). « Retour » garde tout ce qui est saisi. **Rien n’est écrit avant « Créer la compagnie »** : alors les réglages, la flotte (vide) puis, en dernier, l’inscription dans la liste (une compagnie n’est listée que complète) ; un fichier déjà là n’est jamais écrasé. Si la création est interrompue, le message dit ce qui est fait et « Reprendre » finit sans rien écraser. À la fin, « Voler pour cette compagnie » la choisit et ouvre Missions. Si le code saisi a déjà son dossier mais que la compagnie manque à la liste, l’assistant le dit et propose **« Reprendre cette compagnie »** : elle est remise dans la liste, rien d’autre n’est écrit. Vingt compagnies au plus ; tout ce qui est lu de data/airline/ est traité comme du texte non fiable. « Rejoindre une compagnie » ouvre un autre assistant : collez la page « Flotte » du site de la compagnie (ou « Lire le presse-papiers »), puis « Lire la page » ; l’écran montre **ce qui a été lu** (« 4 aéronefs · 3 opérateurs »), le nom et le code proposés, le genre (« Escadrille SO » par défaut), les réseaux et l’adresse du site (facultative, en https) **avant que rien ne soit écrit** ; « Rejoindre » écrit alors les réglages, la flotte lue et, en dernier, l’inscription dans la liste. Le pas « ce qui a été lu » dit aussi **combien de missions du registre sont déjà à ce code** (« Registre : 2 missions déjà à ce code »), et s’adapte au code que vous tapez. Une compagnie déjà dans la liste n’est pas rejointe de nouveau : sa flotte se met à jour par le collage de l’écran du site de la compagnie. Sur le poste du lanceur, tant que votre compagnie est encore à la racine de data/airline/, la carte propose de la **migrer** : un code facultatif (proposé d’après le nom), « Voir ce qui serait fait » (le nom, le dossier data/airline/<code>/, les fichiers et leur taille, la flotte qui y sera vide), puis « Migrer vers « <code> » ». Rien n’est supprimé ni écrasé : les fichiers actuels restent en place comme copie. Dans la fiche : sans genre, toutes les familles sont cochées d’avance et la fiche invite à choisir le genre ; une commerciale a la famille Commercial (fret, passagers, rapatriement à vide, VIP, entraînement, transit, essais en vol), une escadrille les seize familles militaires. « Personnel » (toutes les familles) n’a rien à régler.

<!-- chapter: references -->
# Textes de référence

## Les textes cités

<a id="references-intro"></a>Les textes dont la suite tire une règle, avec la version citée : à vous de vérifier qu’elle est encore la dernière. La suite ne les lit pas ; le lien ouvre le texte dans un nouvel onglet.

<a id="references-air"></a>**Règles de l’air.**

- **SERA**, règlement d’exécution (UE) n° 923/2012, art. SERA.3225 c). Ce qu’en tire la suite : la main gauche par défaut, quand rien n’est publié pour une piste. Phrase citée : « effectue tous les virages à gauche quand il exécute son approche en vue d’un atterrissage et après le décollage, sauf instructions ou indications contraires de l’ATC ». Version consolidée du 15/02/2024. [Texte consolidé sur EUR-Lex](https://eur-lex.europa.eu/legal-content/FR/TXT/HTML/?uri=CELEX:02012R0923-20240215)

<a id="references-fire"></a>**Feux de forêt et écopage.** Adresses relevées le 15/12/2026 ; elles peuvent changer.

- Ordre national d’opérations feux de forêt et d’espaces naturels (ONO FDF) 2024, ministère de l’Intérieur : zones d’écopage, missions feu. [ONO FDF 2024 (PDF, copie sur enasis.fr)](https://enasis.fr/pluginfile.php/106177/mod_resource/content/6/ONO%20FDF%202024.pdf).
- Préfecture maritime de la Méditerranée, arrêté n° 059/2021 du 01/04/2021 : axes d’écopage. [Arrêté (PDF)](https://www.premar-mediterranee.gouv.fr/uploads/mediterranee/arretes/4e33402666a06f854853da46481bbe5e.pdf).
- Préfecture maritime de l’Atlantique, arrêté n° 2024/031 du 15/03/2024 : écopage en Atlantique, texte en vigueur. [Arrêté (PDF)](https://www.premar-atlantique.gouv.fr/uploads/atlantique/arretes/a0a173662bf5cf5a136d6b02ffd7f72b.pdf).
- Préfecture maritime de l’Atlantique, arrêté n° 2023/092 du 14/06/2023 — abrogé par l’arrêté 2024/031. La suite y prend les axes d’écopage de l’Atlantique. [Arrêté (PDF)](https://www.premar-atlantique.gouv.fr/uploads/atlantique/arretes/16de290b4cdbe5cab8fb7067e60d78e8.pdf).
