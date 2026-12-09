"""
ÉTAPES 4 + 6 - PARSER (le lecteur)
Ouvre un fichier d'une enclave (en respectant no read up) et cherche :
  - FUITE   : une info d'un niveau plus haut que le fichier (violation no write down)
  - INCONNU : une info qui n'existe dans aucun moule
  - FORME   : une erreur de forme (type, champ obligatoire...) vue par le moule du niveau
Lancer : python3 parser.py
"""

import copy

from lxml import etree

from niveaux import (DOSSIER_XSD, NIVEAUX, AccesRefuse, carte_des_niveaux,
                     niveau_du_fichier, peut_ecrire, peut_lire)


def charger_moule(niveau):
    """Lit le moule XSD d'un niveau et le transforme en moule utilisable."""
    return etree.XMLSchema(etree.parse(str(DOSSIER_XSD / f"{NIVEAUX[niveau]}.xsd")))


def charger_xml(chemin, niveau_lecteur):
    """
    LA SEULE porte d'entrée pour ouvrir un fichier.
    No read up : on vérifie le droit AVANT de lire le fichier.
    Le message reste neutre : il ne dit pas le niveau du fichier.
    """
    if not peut_lire(niveau_lecteur, niveau_du_fichier(chemin)):
        raise AccesRefuse("Accès refusé.")
    return etree.parse(str(chemin))


def probleme(type_, element, attribut, niveau_info, niveau_fichier, detail=""):
    """Un problème trouvé, rangé dans un dictionnaire."""
    return {
        "type": type_,                  # FUITE, INCONNU, FORME ou INCOHERENCE
        "element": element,             # ex : "radar"
        "attribut": attribut,           # ex : "portee_km" (None si c'est l'élément entier)
        "niveau_info": niveau_info,     # niveau de l'info (None si inconnue)
        "niveau_fichier": niveau_fichier,
        "detail": detail,
    }


def _elements(arbre):
    """Tous les éléments de l'arbre (on saute les commentaires XML)."""
    return [e for e in arbre.getroot().iter() if isinstance(e.tag, str)]


def detecter_fuites(chemin, niveau_lecteur):
    """Cherche les infos interdites dans ce fichier (trop secrètes ou inconnues)."""
    arbre = charger_xml(chemin, niveau_lecteur)
    niveau_fichier = niveau_du_fichier(chemin)
    carte = carte_des_niveaux()
    problemes = []

    for element in _elements(arbre):
        # 1. L'élément lui-même a-t-il le droit d'être là ?
        niveau_element = carte.get((element.tag, None))
        if niveau_element is None:
            problemes.append(probleme("INCONNU", element.tag, None, None, niveau_fichier))
            continue
        if not peut_ecrire(niveau_element, niveau_fichier):
            problemes.append(probleme("FUITE", element.tag, None, niveau_element, niveau_fichier))
            continue

        # 2. Chacun de ses attributs a-t-il le droit d'être là ?
        for nom in element.attrib:
            niveau_info = carte.get((element.tag, nom))
            if niveau_info is None:
                problemes.append(probleme("INCONNU", element.tag, nom, None, niveau_fichier))
            elif not peut_ecrire(niveau_info, niveau_fichier):
                problemes.append(probleme("FUITE", element.tag, nom, niveau_info, niveau_fichier))

    return problemes


def verifier_forme(chemin, niveau_lecteur):
    """
    Vérifie la forme avec le moule du niveau du fichier.
    On retire d'abord, sur une COPIE, les infos interdites (déjà signalées par
    detecter_fuites) : ainsi les messages du moule ne citent jamais une info secrète.
    """
    arbre = charger_xml(chemin, niveau_lecteur)
    niveau_fichier = niveau_du_fichier(chemin)
    carte = carte_des_niveaux()
    copie = copy.deepcopy(arbre)

    for element in _elements(copie):
        niveau_element = carte.get((element.tag, None))
        if niveau_element is None or niveau_element > niveau_fichier:
            parent = element.getparent()
            if parent is not None:
                parent.remove(element)
            continue
        for nom in list(element.attrib):
            niveau_info = carte.get((element.tag, nom))
            if niveau_info is None or niveau_info > niveau_fichier:
                del element.attrib[nom]

    moule = charger_moule(niveau_fichier)
    if moule.validate(copie):
        return []
    return [probleme("FORME", None, None, None, niveau_fichier, f"ligne {e.line} : {e.message}")
            for e in moule.error_log]


def verifier(chemin, niveau_lecteur):
    """Fuites + inconnus + forme, pour un fichier."""
    return detecter_fuites(chemin, niveau_lecteur) + verifier_forme(chemin, niveau_lecteur)


# ---------- Démo : le chef défense (niveau 2) vérifie tous les fichiers ----------
if __name__ == "__main__":
    from niveaux import fichiers_visibles

    for fichier in fichiers_visibles(2):
        resultat = verifier(fichier, 2)
        print(f"=== {fichier.parent.name}/{fichier.name} : {len(resultat)} problème(s) ===")
        for p in resultat:
            lieu = f"{p['element']}.{p['attribut']}" if p["attribut"] else (p["element"] or "")
            print(f"    {p['type']:<8} {lieu} {p['detail']}")
