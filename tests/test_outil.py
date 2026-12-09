"""
ÉTAPE 9 - TESTS AUTOMATIQUES
Vérifient que l'outil trouve EXACTEMENT les erreurs cachées dans les fichiers de test,
et qu'il respecte Bell-LaPadula (y compris dans ses messages).
Lancer (depuis la racine du projet) : python3 -m unittest discover -s tests -v
"""

import sys
import tempfile
import time
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from lxml import etree  # noqa: E402

from comparer import comparer  # noqa: E402
from niveaux import (NIVEAUX, PERSONNES, AccesRefuse, carte_des_niveaux,  # noqa: E402
                     fichiers_visibles, niveau_du_fichier, peut_ecrire, peut_lire)
from parser import verifier  # noqa: E402
from propager import generer_vue  # noqa: E402
from rapport import MESSAGE_NEUTRE, analyser  # noqa: E402

E = RACINE / "enclaves"
NC, S, TS = E / "non_classifie", E / "secret", E / "tres_secret"


def resume(problemes):
    """Transforme une liste de problèmes en ensemble (type, "element.attribut") facile à comparer."""
    return {(p["type"], f"{p['element']}.{p['attribut']}") for p in problemes if p["type"] != "FORME"}


class TestBellLaPadula(unittest.TestCase):
    def test_no_read_up(self):
        self.assertTrue(peut_lire(2, 0))   # très secret lit non classifié
        self.assertTrue(peut_lire(1, 1))   # même niveau
        self.assertFalse(peut_lire(0, 1))  # non classifié ne lit pas secret
        self.assertFalse(peut_lire(1, 2))  # secret ne lit pas très secret

    def test_no_write_down(self):
        self.assertTrue(peut_ecrire(0, 2))   # une info publique peut monter
        self.assertTrue(peut_ecrire(1, 1))
        self.assertFalse(peut_ecrire(1, 0))  # une info secrète ne descend pas
        self.assertFalse(peut_ecrire(2, 1))


class TestNiveaux(unittest.TestCase):
    def test_niveaux_calcules_depuis_les_moules(self):
        carte = carte_des_niveaux()
        self.assertEqual(carte[("radar", "conso_kw")], 0)
        self.assertEqual(carte[("moteur", "masse_kg")], 0)
        self.assertEqual(carte[("moteur", "poussee_kn")], 1)
        self.assertEqual(carte[("radar", "portee_km")], 2)
        self.assertNotIn(("moteur", "vitesse_max"), carte)

    def test_niveau_du_fichier_selon_son_enclave(self):
        self.assertEqual(niveau_du_fichier(NC / "v1_avion.xml"), 0)
        self.assertEqual(niveau_du_fichier(S / "v1_avion.xml"), 1)
        self.assertEqual(niveau_du_fichier(TS / "v1_avion.xml"), 2)

    def test_chacun_ne_voit_que_son_niveau_ou_en_dessous(self):
        for personne, niveau in PERSONNES.items():
            visibles = fichiers_visibles(niveau)
            self.assertTrue(visibles, personne)
            for f in visibles:
                self.assertLessEqual(niveau_du_fichier(f), niveau, f"{personne} voit {f}")
        self.assertEqual({f.parent.name for f in fichiers_visibles(0)}, {"non_classifie"})


class TestNoReadUp(unittest.TestCase):
    def test_acces_refuse_vers_le_haut(self):
        for lecteur, fichier in [(0, S / "v1_avion.xml"), (0, TS / "v1_avion.xml"), (1, TS / "v1_avion.xml")]:
            with self.assertRaises(AccesRefuse):
                verifier(fichier, lecteur)

    def test_comparaison_avec_une_reference_trop_haute_refusee(self):
        with self.assertRaises(AccesRefuse):
            comparer(NC / "v2_avion_ok.xml", S / "v1_avion.xml", 0)

    def test_rapport_acces_refuse_neutre(self):
        _, lignes = analyser("Sous-traitant", TS / "v1_avion.xml")
        self.assertEqual(len(lignes), 1)
        self.assertIn("ACCÈS REFUSÉ", lignes[0])
        self.assertNotIn("secret", lignes[0].lower())


class TestFuites(unittest.TestCase):
    ATTENDU = {
        NC / "v1_avion.xml": set(),
        NC / "v2_avion_ok.xml": set(),
        NC / "v2_avion_incoherent.xml": set(),
        NC / "v2_avion_fuite.xml": {("FUITE", "radar.portee_km"), ("FUITE", "moteur.poussee_kn")},
        NC / "v2_avion_mixte.xml": {("FUITE", "moteur.poussee_kn")},
        NC / "v2_avion_forme.xml": {("INCONNU", "moteur.vitesse_max")},
        S / "v1_avion.xml": set(),
        S / "v2_avion_ok.xml": set(),
        S / "v2_avion_incoherent.xml": set(),
        S / "v2_avion_fuite.xml": {("FUITE", "radar.portee_km")},
        TS / "v1_avion.xml": set(),
    }

    def test_fuites_et_inconnus_attendus(self):
        for fichier, attendu in self.ATTENDU.items():
            with self.subTest(fichier=fichier.name, enclave=fichier.parent.name):
                self.assertEqual(resume(verifier(fichier, 2)), attendu)

    def test_erreur_de_forme(self):
        formes = [p for p in verifier(NC / "v2_avion_forme.xml", 0) if p["type"] == "FORME"]
        self.assertEqual(len(formes), 1)
        self.assertIn("conso_kw", formes[0]["detail"])

    def test_aucune_erreur_de_forme_ailleurs(self):
        for fichier in self.ATTENDU:
            if fichier.name != "v2_avion_forme.xml":
                formes = [p for p in verifier(fichier, 2) if p["type"] == "FORME"]
                self.assertEqual(formes, [], fichier)


class TestIncoherences(unittest.TestCase):
    def nombre(self, fichier, reference):
        return len(comparer(fichier, reference, 2))

    def test_contre_la_reference_du_meme_niveau(self):
        attendu = {"v2_avion_ok.xml": 0, "v2_avion_incoherent.xml": 2, "v2_avion_fuite.xml": 0,
                   "v2_avion_mixte.xml": 1, "v2_avion_forme.xml": 1}
        for nom, n in attendu.items():
            with self.subTest(nom=nom):
                self.assertEqual(self.nombre(NC / nom, NC / "v1_avion.xml"), n)
        self.assertEqual(self.nombre(S / "v2_avion_incoherent.xml", S / "v1_avion.xml"), 1)
        self.assertEqual(self.nombre(S / "v2_avion_ok.xml", S / "v1_avion.xml"), 0)

    def test_contre_la_reference_tres_secrete(self):
        self.assertEqual(self.nombre(NC / "v2_avion_incoherent.xml", TS / "v1_avion.xml"), 2)
        self.assertEqual(self.nombre(S / "v2_avion_incoherent.xml", TS / "v1_avion.xml"), 1)

    def test_une_info_interdite_n_est_jamais_comparee(self):
        # poussee_kn est dans un fichier non classifié : on ne doit pas comparer (ni afficher) sa valeur
        lieux = {f"{p['element']}.{p['attribut']}" for p in comparer(NC / "v2_avion_mixte.xml", TS / "v1_avion.xml", 2)}
        self.assertNotIn("moteur.poussee_kn", lieux)


class TestRapportSansFuite(unittest.TestCase):
    def test_trois_personnes_trois_rapports(self):
        fichier = NC / "v2_avion_fuite.xml"
        _, st = analyser("Sous-traitant", fichier)
        _, ing = analyser("Ingénieur", fichier)
        _, chef = analyser("Chef défense", fichier)
        self.assertTrue(all(MESSAGE_NEUTRE in l for l in st))
        self.assertEqual(sum("FUITE" in l for l in ing), 1)    # il voit poussee_kn, pas portee_km
        self.assertEqual(sum("FUITE" in l for l in chef), 2)

    def test_aucun_niveau_ni_valeur_interdite_dans_le_rapport(self):
        for fichier in fichiers_visibles(2):
            for personne, niveau in PERSONNES.items():
                if niveau_du_fichier(fichier) > niveau:
                    continue
                _, lignes = analyser(personne, fichier, NC / "v1_avion.xml" if niveau_du_fichier(fichier) == 0 else None)
                rapport = "\n".join(lignes)
                with self.subTest(personne=personne, fichier=fichier.name):
                    if niveau < 2:
                        self.assertNotIn("Très secret", rapport)
                    if niveau < 1:
                        self.assertNotIn("FUITE", rapport)
                    # valeurs des infos secrètes de l'avion : jamais affichées
                    self.assertNotIn("400", rapport)
                    self.assertNotIn("120", rapport)

    def test_fuite_au_dessus_du_lecteur_identique_a_une_info_inventee(self):
        _, fuite = analyser("Sous-traitant", NC / "v2_avion_mixte.xml")
        _, invente = analyser("Sous-traitant", NC / "v2_avion_forme.xml")
        self.assertTrue(fuite[0].endswith(MESSAGE_NEUTRE))
        self.assertTrue(invente[0].endswith(MESSAGE_NEUTRE))


class TestPropagation(unittest.TestCase):
    def canonique(self, chemin):
        arbre = etree.parse(str(chemin))
        return etree.tostring(arbre.getroot(), method="c14n")

    def test_les_versions_generees_sont_les_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            for niveau in (1, 0):
                dossier = Path(tmp) / NIVEAUX[niveau]
                dossier.mkdir()
                sortie = generer_vue(TS / "v1_avion.xml", dossier / "v1_avion.xml", 2)
                with self.subTest(niveau=NIVEAUX[niveau]):
                    self.assertEqual(self.canonique(sortie),
                                     self.canonique(E / NIVEAUX[niveau] / "v1_avion.xml"))
                    self.assertEqual(verifier(sortie, 2), [])
                    self.assertNotIn(b"<!--", sortie.read_bytes())  # aucun commentaire recopié

    def test_on_ne_propage_pas_vers_le_haut(self):
        with tempfile.TemporaryDirectory() as tmp:
            dossier = Path(tmp) / "tres_secret"
            dossier.mkdir()
            with self.assertRaises(ValueError):
                generer_vue(NC / "v1_avion.xml", dossier / "x.xml", 2)

    def test_propager_exige_le_droit_de_lire_la_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            dossier = Path(tmp) / "non_classifie"
            dossier.mkdir()
            with self.assertRaises(AccesRefuse):
                generer_vue(TS / "v1_avion.xml", dossier / "v1_avion.xml", 1)


def ecran_disponible():
    try:
        import tkinter
        tkinter.Tk().destroy()
        return True
    except Exception:
        return False


@unittest.skipUnless(ecran_disponible(), "pas d'écran (ex : serveur GitHub)")
class TestIHM(unittest.TestCase):
    def setUp(self):
        from ihm import Application
        self.app = Application(visible=False)

    def tearDown(self):
        self.app.destroy()

    def test_liste_filtree_selon_la_personne(self):
        noms = self.app.liste.get(0, "end")
        self.assertTrue(noms and all(n.startswith("non_classifie/") for n in noms))
        self.app.personne.set("Chef défense")
        self.app.rafraichir()
        self.assertTrue(any(n.startswith("tres_secret/") for n in self.app.liste.get(0, "end")))

    def test_analyse_depuis_l_ecran(self):
        noms = list(self.app.liste.get(0, "end"))
        self.app.liste.selection_set(noms.index("non_classifie/v2_avion_fuite.xml"))
        self.app.analyser()
        self.assertIn(MESSAGE_NEUTRE, self.app.contenu())
        self.assertNotIn("FUITE", self.app.contenu())


class TestPerformance(unittest.TestCase):
    def test_analyse_rapide(self):
        """Objectif : moins de 50 ms en moyenne pour analyser un fichier avec comparaison."""
        debut = time.perf_counter()
        for _ in range(50):
            analyser("Chef défense", NC / "v2_avion_mixte.xml", TS / "v1_avion.xml")
        moyenne_ms = (time.perf_counter() - debut) / 50 * 1000
        self.assertLess(moyenne_ms, 50)


if __name__ == "__main__":
    unittest.main()
