"""SOG-0782 (c) : le REGISTRE des lecteurs d'espaces OFFICIELS, pour le calque « Lecteurs » (les deux types « Espaces » et « Zones P R D »).

Par lecteur et par État, les SORTES que le lecteur est PROUVÉ lire : une sorte n'y est que si un cas du dépôt la prouve sur des données inventées (`proofs` : sorte → identifiant du cas). Dans les mots de l'ergonome :
une sorte « due » est une CAPACITÉ du lecteur, prouvée par un cas sur des données inventées, pas l'affirmation que l'État publie une telle zone. Les lecteurs OFFICIELS seuls (openAIP et X-Plane, replis, n'y sont
jamais). Pur : des données, aucune entrée-sortie. Le dérivé est `tools/aip/progress.py` › `derive_spaces` ; le cas K1248 vérifie que chaque cas cité existe."""

# les cas du chemin « AIXM 5.1 quelconque » (nats, enaire : le même lecteur de la page) : la FRA seulement pour NATS (le cas K393 en a la forme)
_AIXM5 = {'FIR': 'K130', 'UIR': 'K393', 'CTA': 'K113', 'CTR': 'K113', 'TMA': 'K1226', 'P': 'K113', 'R': 'K113', 'A': 'K113', 'D': 'K1227', 'TRA': 'K1228', 'TSA': 'K1229'}

READERS = (
    {'id': 'sia', 'zones': ('fr',), 'reader': 'sia', 'publisher': 'SIA',
     'proofs': {'FIR': 'K730', 'UIR': 'K730', 'FRA': 'K730', 'CTA': 'K1224', 'TMA': 'K1223', 'CTR': 'K1222', 'P': 'K124', 'R': 'K124', 'D': 'K124', 'TRA': 'K1225'}},
    {'id': 'nats', 'zones': ('gb',), 'reader': 'aixm5', 'publisher': 'NATS', 'proofs': dict(_AIXM5, FRA='K393')},
    {'id': 'enaire', 'zones': ('es',), 'reader': 'aixm5', 'publisher': 'ENAIRE', 'proofs': dict(_AIXM5)},
    {'id': 'dfs', 'zones': ('de',), 'reader': 'aixm5', 'publisher': 'DFS', 'proofs': {'CTR': 'K113', 'TMA': 'K113', 'R': 'K113', 'D': 'K113'}},
    {'id': 'faa', 'zones': ('us',), 'reader': 'geojson', 'publisher': 'FAA',
     'proofs': {'CTR': 'K1236', 'CTA': 'K1237', 'R': 'K350', 'D': 'K1231', 'P': 'K1232', 'W': 'K1233', 'A': 'K1234', 'MOA': 'K1235'}},
    {'id': 'ukmil', 'zones': ('gb',), 'reader': 'ukmil_aip', 'publisher': 'UK Mil AIP', 'proofs': {'MOA': 'K1243', 'TRA': 'K1244', 'R': 'K1245'}},
    {'id': 'navcan', 'zones': ('ca',), 'reader': 'navcan_dah', 'publisher': 'NAV CANADA', 'proofs': {'D': 'K1239', 'R': 'K1240', 'MOA': 'K1241', 'A': 'K1242'}},
)
