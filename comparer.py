"""
ÉTAPE 5 - COMPARER
« Je donne 2 fichiers (secret + public). L'outil me rend la liste des
valeurs publiques qui ne sont pas égales aux valeurs secrètes. »
Lancer : python3 comparer.py
"""

from lxml import etree


def comparer(chemin_secret, chemin_public):
    """Compare un XML public avec le XML secret et renvoie la liste des incohérences."""
    incoherences = []

    # 5.2 - Charger les 2 fichiers et prendre leur racine (<avion>)
    racine_secret = etree.parse(chemin_secret).getroot()
    racine_public = etree.parse(chemin_public).getroot()

    # 5.3 - Parcourir chaque élément public : radar, moteur, reservoir
    for element in racine_public:

        # 5.4 - Trouver le "jumeau" : le même élément dans le secret
        jumeau = racine_secret.find(element.tag)
        if jumeau is None:
            continue  # l'élément n'existe pas dans le secret : rien à comparer

        # 5.5 - Parcourir chaque attribut public (nom + valeur)
        for nom, valeur_public in element.attrib.items():

            # 5.6 - Comparer avec la même valeur dans le secret
            valeur_secret = jumeau.get(nom)
            if valeur_secret is None:
                continue  # attribut absent du secret : ce n'est pas une incohérence

            # float() : pour que "3" et "3.0" soient vus comme le même nombre
            if float(valeur_public) != float(valeur_secret):
                incoherences.append(
                    f"INCOHÉRENCE {element.tag}.{nom} : public={valeur_public}, secret={valeur_secret}"
                )

    return incoherences


# ---------- 5.7 - Tester les 4 fichiers publics ----------
if __name__ == "__main__":
    fichiers_publics = [
        "v2_public_ok.xml",
        "v2_public_incoherent.xml",
        "v2_public_fuite.xml",
        "v2_public_mixte.xml",
    ]
    for nom in fichiers_publics:
        resultat = comparer("xml/v1_secret.xml", "xml/" + nom)
        print(f"=== {nom} : {len(resultat)} incohérence(s) ===")
        for ligne in resultat:
            print("   ", ligne)
