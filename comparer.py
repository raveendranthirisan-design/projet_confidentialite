"""
ÉTAPES 5 + 6 - COMPARER
Compare un fichier avec une référence (ex : la version 1 d'un niveau plus haut)
et renvoie les INCOHÉRENCES (valeurs différentes).

Règle de sécurité : on ne compare QUE les infos autorisées au niveau du fichier.
Les deux valeurs affichées sont donc de ce niveau : aucune fuite dans le rapport.
Lancer : python3 comparer.py
"""

from niveaux import carte_des_niveaux, niveau_du_fichier
from parser import charger_xml, probleme


def valeurs_egales(a, b):
    """Compare deux valeurs : comme des nombres si possible ("3" == "3.0"), sinon comme du texte."""
    try:
        return float(a) == float(b)
    except ValueError:
        return a == b


def comparer(chemin_fichier, chemin_reference, niveau_lecteur):
    """Renvoie la liste des incohérences entre un fichier et sa référence."""
    # charger_xml applique no read up sur LES DEUX fichiers
    racine = charger_xml(chemin_fichier, niveau_lecteur).getroot()
    racine_reference = charger_xml(chemin_reference, niveau_lecteur).getroot()
    niveau_fichier = niveau_du_fichier(chemin_fichier)
    carte = carte_des_niveaux()
    incoherences = []

    # Parcourir chaque élément du fichier : radar, moteur, reservoir
    for element in racine:
        if not isinstance(element.tag, str):
            continue  # commentaire XML

        # Trouver le "jumeau" dans la référence
        jumeau = racine_reference.find(element.tag)
        if jumeau is None:
            continue

        # Parcourir chaque attribut (nom + valeur)
        for nom, valeur in element.attrib.items():
            niveau_info = carte.get((element.tag, nom))
            if niveau_info is None or niveau_info > niveau_fichier:
                continue  # info interdite : signalée par le parser, et jamais affichée ici

            valeur_reference = jumeau.get(nom)
            if valeur_reference is None:
                continue

            if not valeurs_egales(valeur, valeur_reference):
                incoherences.append(probleme(
                    "INCOHERENCE", element.tag, nom, niveau_info, niveau_fichier,
                    f"valeur={valeur}, référence={valeur_reference}",
                ))

    return incoherences


# ---------- Démo : chaque fichier v2 comparé à la référence très secrète ----------
if __name__ == "__main__":
    from niveaux import DOSSIER_ENCLAVES, fichiers_visibles

    reference = DOSSIER_ENCLAVES / "tres_secret" / "v1_avion.xml"
    for fichier in fichiers_visibles(2):
        if fichier.name.startswith("v1"):
            continue
        resultat = comparer(fichier, reference, 2)
        print(f"=== {fichier.parent.name}/{fichier.name} : {len(resultat)} incohérence(s) ===")
        for p in resultat:
            print(f"    {p['element']}.{p['attribut']} : {p['detail']}")
