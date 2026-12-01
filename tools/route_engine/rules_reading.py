"""SOG-0771 : le numéro de LECTURE des règles RAD et FRA du moteur.

`RULES_READING` est un entier que l'on INCRÉMENTE à chaque changement de LECTURE des règles RAD ou FRA qui peut changer un verdict (la logique des conditions, l'interprétation d'une règle ou d'un champ, ce qu'une règle décide ou laisse à examiner). Ne l'incrémentent PAS : un changement qui ne peut changer aucun verdict (une trace, une phrase, une borne de présentation), ni un changement des DONNÉES (un nouveau cycle du RAD) — celui-là a son édition.
Les réponses du calcul et du contrôle le portent dans `rad.reading` (view.rad_view) : une page qui a gardé un verdict avec une route sait ainsi si le moteur qui l'a donné lisait les règles comme celui d'aujourd'hui (1 : la logique à trois valeurs des conditions AND et EXC, SOG-0770 ; 2 : les séries, planchers et bandes publiés par sens que le moteur lit, SOG-0770 suite).
Aucun autre numéro ne le remplace : `results_cache.VERSION` est la forme du cache, `code_stamp()` dépend du poste et `suite_version()` bouge à chaque commit."""
RULES_READING = 2
