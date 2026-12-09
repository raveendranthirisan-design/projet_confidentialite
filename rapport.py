"""
ÉTAPE 7 - RAPPORT
Transforme les problèmes trouvés en phrases, SELON CE QUE LE LECTEUR A LE DROIT DE SAVOIR.

- Le chef défense voit : "FUITE radar.portee_km : info Très secret dans un fichier Non classifié"
- Le sous-traitant voit : "NON AUTORISÉ radar.portee_km : cette information n'a pas sa place ici"
  -> exactement le même message que pour une info inventée (ex : vitesse_max).
     Il ne peut donc PAS deviner qu'une balise secrète existe.
- Le rapport n'affiche jamais la valeur d'une info interdite.

Lancer :
  python3 rapport.py                                   (démo : 1 fichier vu par les 3 personnes)
  python3 rapport.py "Sous-traitant" enclaves/non_classifie/v2_avion_mixte.xml [référence]
"""

import sys

from comparer import comparer
from niveaux import NOMS_LISIBLES, PERSONNES, AccesRefuse
from parser import verifier

MESSAGE_NEUTRE = "cette information n'a pas sa place dans ce fichier"


def formuler(p, niveau_lecteur):
    """Transforme UN problème en phrase, en fonction du niveau du lecteur."""
    lieu = f"{p['element']}.{p['attribut']}" if p["attribut"] else (p["element"] or "")

    if p["type"] == "FUITE":
        if niveau_lecteur >= p["niveau_info"]:
            return (f"FUITE         {lieu} : info {NOMS_LISIBLES[p['niveau_info']]} dans un fichier "
                    f"{NOMS_LISIBLES[p['niveau_fichier']]} (violation no write down)")
        return f"NON AUTORISÉ  {lieu} : {MESSAGE_NEUTRE}"   # même message qu'INCONNU

    if p["type"] == "INCONNU":
        return f"NON AUTORISÉ  {lieu} : {MESSAGE_NEUTRE}"

    if p["type"] == "INCOHERENCE":
        return f"INCOHÉRENCE   {lieu} : {p['detail']}"

    return f"FORME         {p['detail']}"


def analyser(personne, chemin, chemin_reference=None):
    """
    Analyse complète d'un fichier pour une personne.
    Renvoie (liste des problèmes, liste des lignes du rapport).
    """
    niveau = PERSONNES[personne]
    try:
        problemes = verifier(chemin, niveau)
        if chemin_reference:
            problemes += comparer(chemin, chemin_reference, niveau)
    except AccesRefuse:
        return [], ["ACCÈS REFUSÉ  vous n'avez pas l'habilitation pour ouvrir ce fichier"]

    lignes = [formuler(p, niveau) for p in problemes]
    if not lignes:
        lignes = ["OK            aucun problème trouvé"]
    return problemes, lignes


def afficher(personne, chemin, chemin_reference=None):
    """Affiche le rapport dans le terminal."""
    _, lignes = analyser(personne, chemin, chemin_reference)
    print(f"--- Rapport pour : {personne} ({NOMS_LISIBLES[PERSONNES[personne]]})")
    print(f"    Fichier   : {chemin}")
    if chemin_reference:
        print(f"    Référence : {chemin_reference}")
    for ligne in lignes:
        print(f"    {ligne}")
    print()


if __name__ == "__main__":
    if len(sys.argv) >= 3:
        afficher(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    else:
        # Démo : le MÊME fichier vu par les 3 personnes
        fichier = "enclaves/non_classifie/v2_avion_fuite.xml"
        for personne in PERSONNES:
            afficher(personne, fichier)
        # Et no read up : le sous-traitant essaie d'ouvrir un fichier secret
        afficher("Sous-traitant", "enclaves/secret/v1_avion.xml")
