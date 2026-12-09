"""
TESTS DE L'INTERFACE WEB
Vérifient que l'API respecte Bell-LaPadula : aucun nom de fichier, aucun contenu
et aucune info au-dessus de l'habilitation ne sort du serveur.
Lancer (depuis la racine du projet) : python3 -m unittest discover -s tests -v
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from web import app  # noqa: E402


class TestWeb(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def analyser(self, personne, fichier, reference=None):
        return self.client.post("/api/analyser", json={"personne": personne, "fichier": fichier, "reference": reference})

    def test_page_d_accueil(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Registre des enclaves", r.data)

    def test_enclaves_verrouillees_sans_nom_de_fichier(self):
        enclaves = self.client.get("/api/enclaves?personne=Sous-traitant").get_json()
        self.assertEqual([e["accessible"] for e in enclaves], [True, False, False])
        self.assertEqual(enclaves[1]["fichiers"], [])
        self.assertEqual(enclaves[2]["fichiers"], [])
        self.assertTrue(enclaves[0]["fichiers"])

    def test_no_read_up_sur_le_document(self):
        r = self.client.get("/api/document?personne=Sous-traitant&fichier=secret/v1_avion.xml")
        self.assertEqual(r.status_code, 403)
        r = self.client.get("/api/document?personne=Ingénieur&fichier=secret/v1_avion.xml")
        self.assertEqual(r.status_code, 200)

    def test_interdit_et_inexistant_donnent_la_meme_reponse(self):
        interdit = self.client.get("/api/document?personne=Sous-traitant&fichier=tres_secret/v1_avion.xml")
        inexistant = self.client.get("/api/document?personne=Sous-traitant&fichier=tres_secret/nexiste_pas.xml")
        self.assertEqual((interdit.status_code, interdit.get_json()), (inexistant.status_code, inexistant.get_json()))

    def test_chemin_detourne_refuse(self):
        for nom in ["../xsd/secret.xsd", "non_classifie/../../web.py", "/etc/passwd"]:
            r = self.client.get(f"/api/document?personne=Chef défense&fichier={nom}")
            self.assertEqual(r.status_code, 403, nom)

    def test_analyse_neutre_pour_le_sous_traitant(self):
        r = self.analyser("Sous-traitant", "non_classifie/v2_avion_fuite.xml")
        lignes = r.get_json()["lignes"]
        self.assertEqual({l["type"] for l in lignes}, {"NON AUTORISÉ"})
        self.assertNotIn("secret", r.get_data(as_text=True).lower())

    def test_analyse_complete_pour_le_chef(self):
        lignes = self.analyser("Chef défense", "non_classifie/v2_avion_mixte.xml", "tres_secret/v1_avion.xml").get_json()["lignes"]
        self.assertEqual(sorted(l["type"] for l in lignes), ["FUITE", "INCOHÉRENCE"])
        incoherence = next(l for l in lignes if l["type"] == "INCOHÉRENCE")
        self.assertEqual(incoherence["lieu"], "radar.conso_kw")
        self.assertEqual(incoherence["texte"], "valeur=2, référence=3")

    def test_reference_trop_haute_refusee(self):
        r = self.analyser("Sous-traitant", "non_classifie/v2_avion_ok.xml", "secret/v1_avion.xml")
        self.assertEqual(r.status_code, 403)

    def test_propager(self):
        self.assertEqual(self.client.post("/api/propager", json={"personne": "Ingénieur", "fichier": "tres_secret/v1_avion.xml"}).status_code, 403)
        self.assertEqual(self.client.post("/api/propager", json={"personne": "Chef défense", "fichier": "non_classifie/v1_avion.xml"}).status_code, 400)
        r = self.client.post("/api/propager", json={"personne": "Chef défense", "fichier": "tres_secret/v1_avion.xml"})
        self.assertEqual(r.get_json()["ecrits"], ["secret/v1_avion.xml", "non_classifie/v1_avion.xml"])

    def test_personne_inconnue(self):
        self.assertEqual(self.client.get("/api/enclaves?personne=Pirate").status_code, 400)
        self.assertEqual(self.analyser("Pirate", "non_classifie/v1_avion.xml").status_code, 403)


if __name__ == "__main__":
    unittest.main()
