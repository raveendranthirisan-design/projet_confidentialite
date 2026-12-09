"""
ÉTAPE 6 - NIVEAUX D'HABILITATION + RÈGLES BELL-LAPADULA

- 3 niveaux : 0 = non classifié, 1 = secret, 2 = très secret
- 3 enclaves : un dossier par niveau dans enclaves/
  -> le niveau d'un fichier = le nom de son dossier (on le connaît SANS l'ouvrir)
- no read up    : on ne lit que son niveau ou en dessous
- no write down : une info ne va que dans un fichier de son niveau ou au-dessus
- le niveau de chaque info est calculé à partir des moules XSD
  (pas d'étiquetage à la main)
"""

from functools import lru_cache
from pathlib import Path

from lxml import etree

DOSSIER = Path(__file__).resolve().parent
DOSSIER_XSD = DOSSIER / "xsd"
DOSSIER_ENCLAVES = DOSSIER / "enclaves"

# Les 3 niveaux, du plus bas (0) au plus haut (2)
NIVEAUX = ["non_classifie", "secret", "tres_secret"]
NOMS_LISIBLES = ["Non classifié", "Secret", "Très secret"]

# Qui est habilité à quel niveau
PERSONNES = {
    "Sous-traitant": 0,
    "Ingénieur": 1,
    "Chef défense": 2,
}


class AccesRefuse(Exception):
    """Levée quand quelqu'un essaie d'ouvrir un fichier trop secret pour lui."""


def peut_lire(niveau_sujet, niveau_objet):
    """No read up : un sujet lit seulement un objet de son niveau ou en dessous."""
    return niveau_sujet >= niveau_objet


def peut_ecrire(niveau_sujet, niveau_objet):
    """
    No write down : un sujet (ou une info) ne peut aller que dans un objet
    de son niveau ou au-dessus. Ex : une info secrète (1) dans un fichier
    non classifié (0) -> interdit.
    """
    return niveau_sujet <= niveau_objet


def niveau_du_fichier(chemin):
    """Le niveau d'un fichier = le nom de son enclave (dossier parent). Pas besoin de l'ouvrir."""
    nom_enclave = Path(chemin).resolve().parent.name
    if nom_enclave not in NIVEAUX:
        raise ValueError(f"{chemin} n'est dans aucune enclave connue")
    return NIVEAUX.index(nom_enclave)


def fichiers_visibles(niveau_lecteur):
    """Les fichiers qu'une personne a le droit de voir : son enclave et celles en dessous."""
    fichiers = []
    for niveau in range(niveau_lecteur + 1):
        fichiers += sorted((DOSSIER_ENCLAVES / NIVEAUX[niveau]).glob("*.xml"))
    return fichiers


XS = "{http://www.w3.org/2001/XMLSchema}"


@lru_cache(maxsize=1)
def carte_des_niveaux():
    """
    Calcule le niveau de chaque info à partir des moules XSD.
    Le niveau d'une info = le plus bas niveau dont le moule l'autorise.

    Renvoie un dictionnaire, par exemple :
      ("radar", "conso_kw")  -> 0   (dans le moule non classifié)
      ("moteur", "poussee_kn") -> 1 (apparaît seulement à partir du moule secret)
      ("radar", "portee_km") -> 2   (seulement dans le moule très secret)
      ("radar", None)        -> 0   (l'élément radar lui-même)
    Une info absente de la carte n'existe dans aucun moule.
    """
    carte = {}
    for niveau, nom in enumerate(NIVEAUX):  # du plus bas au plus haut
        xsd = etree.parse(str(DOSSIER_XSD / f"{nom}.xsd"))
        for element in xsd.iter(XS + "element"):
            nom_element = element.get("name")
            # setdefault : on garde le PREMIER niveau trouvé, donc le plus bas
            carte.setdefault((nom_element, None), niveau)
            for attribut in element.iterfind(f"{XS}complexType/{XS}attribute"):
                carte.setdefault((nom_element, attribut.get("name")), niveau)
    return carte


if __name__ == "__main__":
    print("Niveau de chaque info (calculé depuis les moules XSD) :")
    for (element, attribut), niveau in carte_des_niveaux().items():
        if attribut:
            print(f"  {element + '.' + attribut:<22} -> {NOMS_LISIBLES[niveau]}")
    print("\nFichiers visibles par personne (no read up) :")
    for personne, niveau in PERSONNES.items():
        noms = [f"{f.parent.name}/{f.name}" for f in fichiers_visibles(niveau)]
        print(f"  {personne:<14} ({NOMS_LISIBLES[niveau]}) : {len(noms)} fichier(s)")
