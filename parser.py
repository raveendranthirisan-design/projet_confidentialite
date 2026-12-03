"""
ÉTAPE 4 - PARSER
Charge les moules (XSD) et les versions du projet (XML),
puis vérifie que chaque XML respecte son moule.
Lancer : python3 parser.py
"""

from lxml import etree


def charger_moule(chemin_xsd):
    """Lit un fichier XSD et le transforme en moule utilisable par Python."""
    arbre_xsd = etree.parse(chemin_xsd)   # 1. le parser lit le texte du XSD -> arbre
    return etree.XMLSchema(arbre_xsd)     # 2. on transforme cet arbre en "moule"


def charger_xml(chemin_xml):
    """Lit un fichier XML et le transforme en arbre."""
    return etree.parse(chemin_xml)


def verifier(moule, arbre_xml):
    """
    Vérifie qu'un arbre XML respecte un moule.
    Renvoie (True, []) si c'est bon, sinon (False, liste des erreurs).
    """
    if moule.validate(arbre_xml):
        return True, []
    # error_log = la liste des problèmes trouvés par le moule
    erreurs = []
    for e in moule.error_log:
        erreurs.append(f"ligne {e.line} : {e.message}")
    return False, erreurs


def afficher(nom_fichier, ok, erreurs):
    """Affiche le résultat d'une vérification."""
    if ok:
        print(f"[OK]     {nom_fichier}")
    else:
        print(f"[REFUSÉ] {nom_fichier}")
        for erreur in erreurs:
            print(f"         -> {erreur}")


# ---------- Programme principal ----------
if __name__ == "__main__":
    # 1. Charger les deux moules
    moule_secret = charger_moule("xsd/secret.xsd")
    moule_public = charger_moule("xsd/public.xsd")

    # 2. Vérifier la version secrète avec le moule secret
    print("=== Version secrète (moule secret) ===")
    arbre = charger_xml("xml/v1_secret.xml")
    ok, erreurs = verifier(moule_secret, arbre)
    afficher("v1_secret.xml", ok, erreurs)

    # 3. Vérifier chaque version publique avec le moule public
    print("\n=== Versions publiques (moule public) ===")
    fichiers_publics = [
        "v2_public_ok.xml",
        "v2_public_incoherent.xml",
        "v2_public_fuite.xml",
        "v2_public_mixte.xml",
    ]
    for nom in fichiers_publics:
        arbre = charger_xml("xml/" + nom)
        ok, erreurs = verifier(moule_public, arbre)
        afficher(nom, ok, erreurs)
