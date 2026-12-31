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

**La sauvegarde.** Seul sur cet appareil, « Sauvegarder » met dans un fichier vos données, vos missions et vos brouillons, jamais un jeton ni un chemin du poste : c’est la
seule copie. La carte dit la dernière sauvegarde (la date, et ce que la V3 a écrit : les missions, les comptes rendus et les brouillons ; ce qui vient des anciennes pages se dit « Des anciennes pages ») et ce qui a changé depuis. Les missions de la base de l’index (même au-delà de 2 Mio) sont dans le fichier, sans le motif d’une indisponibilité ; une reprise ne fait qu’y AJOUTER ce qui manque, jamais d’écraser ni de supprimer, et ne crée pas une base de missions qui n’existe pas sur l’appareil. Les comptes rendus des anciennes pages (V2) sont aussi dans le fichier ; la reprise ne les remet pas (ils y restent : gardez le fichier). Les comptes rendus de la V3 sont des documents, repris avec les autres. Si la base des missions n’existe pas sur l’appareil, la question le dit : ces missions ne sont pas reprises, elles restent dans le fichier. Elle est offerte à tous les niveaux quand aucun échange n’est coché, et au niveau Complet seulement quand il y en a un (les données sont alors aussi dans le dépôt). Au niveau Découverte elle n’a que « Sauvegarder » et « Reprendre une sauvegarde… » (de quoi reprendre un appareil neuf) ; « Remplacer par un fichier… », le seul qui écrase, vient au niveau Courant. Sous les boutons, les archives d’avant remplacement (les 3 dernières) sont listées, une ligne chacune : date et heure, nombre de fichiers, et à droite le symbole d’export (son nom dit de quelle archive il s’agit) — pour qu’aucune ne se perde avec la note qui suivait le remplacement. « Reprendre une sauvegarde… » ajoute ce qui manque ici, sans rien écraser ; « Remplacer par un fichier… » efface d’abord ce qui est sur l’appareil, sauf ce que la sauvegarde ne contient pas : sans identité, le trigramme et l’accès de l’appareil restent ; avec un autre trigramme, il remplace celui d’ici et la question le dit.

**Vider les copies du dépôt.** Quand quelque chose semble bizarre, « Vider les copies du dépôt » (groupe « Appareil », et une ligne du bloc « État » y mène) vide les copies des fichiers du dépôt que l’appareil sait relire, puis les relit. Il dit les chiffres avant, ne pose qu’une question, envoie d’abord ce qui attend. Jamais vos envois en attente, votre profil (trigramme, accès), vos réglages, vos brouillons ni vos documents. Sans réseau, ou si le dépôt ne répond pas, rien n’est vidé : l’appareil garderait ses bases jusqu’au retour du réseau.

**Tout réinitialiser sur cet appareil.** Pour revenir comme au premier démarrage : « Tout réinitialiser » (groupe « Appareil », sous « Vider les copies du dépôt ») efface le profil, les réglages, les documents et les copies gardés sur cet appareil, puis relance la page sur le tutoriel. La fenêtre dit ce qui part et ce qui ne bouge pas (les données du poste), s’ouvre sur « Annuler », et son bouton rouge n’agit que sous le doigt ou la souris de la personne. Hors ligne, ou avec des envois en attente, rien n’est effacé. Sur un appareil appairé, le poste est prié de l’oublier ; s’il ne répond pas, la fenêtre le dit et vous retirez l’appareil dans Maintenance › Appareils connectés. Sur une adresse partagée avec d’autres sites (github.io), seul ce que la suite y a écrit est effacé.

**Les données hors ligne.** Chaque zone publiée a sa ligne : son état sur cet appareil, son cycle et sa taille.
« Garder hors ligne » la télécharge entière (de préférence en Wi-Fi) ; « Libérer » rend la place. Avec le lanceur, une ligne « Sur le poste (lanceur) » dit ce que pèsent les données locales du poste, dont les cartes que le lanceur garde ; elle se lit seulement, et n’existe pas sans lanceur. Les tailles s’écrivent partout dans les mêmes unités (Kio, Mio, Gio).

**Tenir ma base à jour d’office.** Une case de la carte « Données hors ligne », cochée au départ et propre à l’appareil (jamais synchronisée). Décochée : votre base n’est mise à jour qu’à votre geste et un cycle plus récent n’est plus signalé. Les données gardées restent utilisables. La météo et les routes NAT du jour ne dépendent pas de cette case.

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
`airline/map_profiles.json`, clé `edge` ; le filet est affiché tant que vous n’avez rien réglé) ; le bouton « Seuils de piste sur la carte », qui déplie une liste de 8 à 16 : le zoom à partir duquel la carte dessine les seuils de piste (enregistré aussitôt pour la compagnie, même fichier, clé `runwayZoom` ; 11 tant que vous n’avez rien réglé) ; le bouton « Coûts et maintenance », qui déplie les valeurs par défaut de la compagnie : l’intervalle de la révision rapide et celui de la grande révision (en heures), la monnaie (choisie dans une liste), le coût horaire, le prix du carburant (au litre ou au kilo) et la densité du kérosène et de l’essence avion ; chaque valeur s’enregistre en quittant son champ, pour toute la compagnie ; un champ vide n’a pas de valeur par défaut (pour une densité, la valeur grisée est celle que la suite emploie), la fiche du type passe toujours devant, et changer la monnaie ne convertit rien ; le bouton « Ajouter un pilote » (voir plus bas) ; sur un poste servi par le lanceur, les boutons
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
