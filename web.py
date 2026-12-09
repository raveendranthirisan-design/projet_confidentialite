"""
INTERFACE WEB (pour la démo)
Un petit serveur Flask qui réutilise le moteur (niveaux, parser, comparer, rapport, propager).

Sécurité :
- chaque requête dit QUI demande ; le serveur ne sert que les fichiers visibles
  par cette personne (no read up) ;
- un fichier interdit et un fichier qui n'existe pas donnent EXACTEMENT la même
  réponse (403) : impossible de deviner qu'un fichier secret existe ;
- le serveur n'écoute que sur cet ordinateur (127.0.0.1).
Limite (démo) : il n'y a pas de mot de passe, la personne est choisie dans la page.

Lancer : python3 web.py   puis ouvrir http://127.0.0.1:5050
"""

from flask import Flask, jsonify, request, send_from_directory

from niveaux import (NIVEAUX, NOMS_LISIBLES, PERSONNES, DOSSIER, AccesRefuse,
                     fichiers_visibles, niveau_du_fichier)
from propager import propager_vers_le_bas
from rapport import analyser, formuler
from parser import charger_xml

app = Flask(__name__, static_folder=str(DOSSIER / "web"), static_url_path="/static")

REFUS = ({"erreur": "Accès refusé."}, 403)


def nom_court(chemin):
    """enclaves/secret/v1_avion.xml -> secret/v1_avion.xml"""
    return f"{chemin.parent.name}/{chemin.name}"


def niveau_de(personne):
    """Niveau d'une personne, ou None si elle n'existe pas."""
    return PERSONNES.get(personne)


def trouver(niveau, nom):
    """
    Retrouve un fichier à partir de son nom court, SEULEMENT s'il est visible.
    On cherche dans la liste des fichiers visibles : un nom inventé ou un chemin
    du type "../xsd/secret.xsd" ne correspond à rien et renvoie None.
    """
    for chemin in fichiers_visibles(niveau):
        if nom_court(chemin) == nom:
            return chemin
    return None


@app.get("/")
def accueil():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/personnes")
def personnes():
    return jsonify([{"nom": nom, "niveau": n, "niveau_nom": NOMS_LISIBLES[n]}
                    for nom, n in PERSONNES.items()])


@app.get("/api/enclaves")
def enclaves():
    """Les 3 enclaves : contenu pour celles autorisées, juste « verrouillée » pour les autres."""
    niveau = niveau_de(request.args.get("personne", ""))
    if niveau is None:
        return {"erreur": "Personne inconnue."}, 400
    visibles = fichiers_visibles(niveau)
    resultat = []
    for n, nom in enumerate(NIVEAUX):
        accessible = n <= niveau
        resultat.append({
            "niveau": n,
            "nom": NOMS_LISIBLES[n],
            "accessible": accessible,
            # aucun nom de fichier n'est envoyé pour une enclave verrouillée
            "fichiers": [nom_court(c) for c in visibles if c.parent.name == nom] if accessible else [],
        })
    return jsonify(resultat)


@app.get("/api/document")
def document():
    """Le contenu d'un fichier, pour l'afficher (no read up)."""
    niveau = niveau_de(request.args.get("personne", ""))
    chemin = trouver(niveau, request.args.get("fichier", "")) if niveau is not None else None
    if chemin is None:
        return REFUS
    charger_xml(chemin, niveau)  # double contrôle par la porte d'entrée du moteur
    return jsonify({"fichier": nom_court(chemin),
                    "niveau": niveau_du_fichier(chemin),
                    "lignes": chemin.read_text(encoding="utf-8").splitlines()})


@app.post("/api/analyser")
def api_analyser():
    donnees = request.get_json(silent=True) or {}
    personne = donnees.get("personne", "")
    niveau = niveau_de(personne)
    chemin = trouver(niveau, donnees.get("fichier", "")) if niveau is not None else None
    reference = None
    if donnees.get("reference"):
        reference = trouver(niveau, donnees["reference"]) if niveau is not None else None
        if reference is None:
            return REFUS
    if chemin is None:
        return REFUS

    problemes, _ = analyser(personne, chemin, reference)
    lignes = []
    for p in problemes:
        phrase = formuler(p, niveau)               # ex : "FUITE         radar.portee_km : info ..."
        type_ = phrase.split("  ")[0].strip()      # FUITE, NON AUTORISÉ, INCOHÉRENCE, FORME
        lieu = f"{p['element']}.{p['attribut']}" if p["attribut"] else (p["element"] or "")
        texte = phrase[len(type_):].strip()
        if lieu and texte.startswith(lieu):
            texte = texte[len(lieu):].lstrip(" :")  # le lieu est déjà affiché à part
        lignes.append({"type": type_, "lieu": lieu, "texte": texte})
    return jsonify({"fichier": nom_court(chemin),
                    "reference": nom_court(reference) if reference else None,
                    "lignes": lignes})


@app.post("/api/propager")
def api_propager():
    donnees = request.get_json(silent=True) or {}
    niveau = niveau_de(donnees.get("personne", ""))
    chemin = trouver(niveau, donnees.get("fichier", "")) if niveau is not None else None
    if chemin is None:
        return REFUS
    if niveau_du_fichier(chemin) == 0:
        return {"erreur": "Rien à propager sous le niveau Non classifié."}, 400
    try:
        ecrits = propager_vers_le_bas(chemin, niveau)
    except AccesRefuse:
        return REFUS
    return jsonify({"ecrits": [nom_court(c) for c in ecrits]})


if __name__ == "__main__":
    print("Interface : http://127.0.0.1:5050")
    app.run(host="127.0.0.1", port=5050, debug=False)
