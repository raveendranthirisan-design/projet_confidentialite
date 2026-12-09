"""
ÉTAPE 6 - PROPAGER (report automatique des modifications)
Fabrique la version d'un niveau plus bas à partir d'un fichier plus haut,
en retirant tout ce qui est au-dessus du niveau cible.

Exemple : le chef défense modifie tres_secret/v1_avion.xml, puis lance la
propagation : secret/v1_avion.xml et non_classifie/v1_avion.xml sont refaits
automatiquement, sans jamais contenir d'info trop secrète.

C'est un "processus de confiance" : il écrit vers le bas, mais seulement
après avoir retiré tout ce qui est interdit, et il vérifie le résultat avec le moule.
Lancer : python3 propager.py
"""

import copy

from lxml import etree

from niveaux import NIVEAUX, carte_des_niveaux, niveau_du_fichier
from parser import charger_moule, charger_xml


def generer_vue(chemin_source, chemin_sortie, niveau_lecteur):
    """Écrit dans chemin_sortie la version de chemin_source au niveau de l'enclave de sortie."""
    niveau_source = niveau_du_fichier(chemin_source)
    niveau_cible = niveau_du_fichier(chemin_sortie)
    if niveau_cible > niveau_source:
        raise ValueError("On ne peut fabriquer qu'une version de niveau inférieur ou égal.")

    arbre = charger_xml(chemin_source, niveau_lecteur)   # no read up
    racine = copy.deepcopy(arbre.getroot())               # copie SANS les commentaires d'en-tête
    etree.strip_elements(racine, etree.Comment, with_tail=False)  # les commentaires peuvent fuiter
    carte = carte_des_niveaux()

    # Retirer tout ce qui est au-dessus du niveau cible
    for element in [e for e in racine.iter() if isinstance(e.tag, str)]:
        niveau_element = carte.get((element.tag, None))
        if niveau_element is None or niveau_element > niveau_cible:
            parent = element.getparent()
            if parent is not None:
                parent.remove(element)
            continue
        for nom in list(element.attrib):
            niveau_info = carte.get((element.tag, nom))
            if niveau_info is None or niveau_info > niveau_cible:
                del element.attrib[nom]

    racine.set("niveau", NIVEAUX[niveau_cible])
    vue = etree.ElementTree(racine)

    # Dernière sécurité : la version fabriquée doit respecter le moule du niveau cible
    moule = charger_moule(niveau_cible)
    if not moule.validate(vue):
        raise ValueError(f"La version générée ne respecte pas le moule : {moule.error_log.last_error}")

    vue.write(str(chemin_sortie), encoding="UTF-8", xml_declaration=True, pretty_print=True)
    return chemin_sortie


def propager_vers_le_bas(chemin_source, niveau_lecteur):
    """Refait la même version dans TOUTES les enclaves en dessous de la source."""
    from niveaux import DOSSIER_ENCLAVES
    from pathlib import Path

    nom = Path(chemin_source).name
    ecrits = []
    for niveau in range(niveau_du_fichier(chemin_source) - 1, -1, -1):
        sortie = DOSSIER_ENCLAVES / NIVEAUX[niveau] / nom
        ecrits.append(generer_vue(chemin_source, sortie, niveau_lecteur))
    return ecrits


if __name__ == "__main__":
    from niveaux import DOSSIER_ENCLAVES

    source = DOSSIER_ENCLAVES / "tres_secret" / "v1_avion.xml"
    for chemin in propager_vers_le_bas(source, niveau_lecteur=2):
        print(f"Généré : {chemin.parent.name}/{chemin.name}")
