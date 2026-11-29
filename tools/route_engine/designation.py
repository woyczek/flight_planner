"""SOG-0735 (d) : la désignation d'un tronçon dans le texte de route que le moteur écrit. Fonctions pures, sans E/S (sorties de `engine.py`, qui ne peut plus grandir : plafond I65). Bibliothèque standard seulement."""
from __future__ import annotations
import re

COMPOUND_AIRWAY=re.compile(r'[A-Z]{1,2}\d{1,4}[A-Z]?(?:-[A-Z]{1,2}\d{1,4}[A-Z]?)+')      # SOG-0735 (d) : « H400-M372 », le nom publié par la base d'un tronçon à double désignation

def single_names(names):
    """SOG-0735 (d) : UNE désignation par mot de route (un plan OACI n'en porte qu'une : l'IFPS ne connaît pas « H400-M372 ») : celle que porte le mot qui PRÉCÈDE, sinon celle du mot qui SUIT, sinon la première ; un nom simple, `DCT` ou autre est rendu tel quel. La liste de noms rendue est de même longueur : `Nav.format_path` et `written_route` l'emploient tous deux (ils doivent écrire le même texte : le test d'égalité des niveaux)."""
    out=[]
    for i,name in enumerate(names):
        if not isinstance(name,str) or not COMPOUND_AIRWAY.fullmatch(name):out.append(name);continue
        parts=name.split('-'); following=names[i+1] if i+1<len(names) and isinstance(names[i+1],str) else ''
        out.append(out[-1] if out and out[-1] in parts else next((p for p in following.split('-') if p in parts),parts[0]))
    return out
