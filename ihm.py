"""
ÉTAPE 8 - ÉCRAN (IHM)
Une fenêtre simple (Tkinter, inclus dans Python) :
  1. on choisit QUI on est (sous-traitant, ingénieur, chef défense)
  2. on ne voit QUE les fichiers de son niveau ou en dessous (no read up)
  3. on choisit un fichier (et une référence pour la comparaison)
  4. on lit le rapport, adapté à son niveau
  5. bouton "Propager" : refaire les versions des niveaux inférieurs
Lancer : python3 ihm.py
"""

import tkinter as tk
from tkinter import messagebox, ttk

from niveaux import NOMS_LISIBLES, PERSONNES, fichiers_visibles, niveau_du_fichier
from propager import propager_vers_le_bas
from rapport import analyser

AUCUNE = "(aucune comparaison)"

# Couleur de chaque type de ligne du rapport
COULEURS = {
    "FUITE": "#c62828",
    "NON AUTORISÉ": "#ef6c00",
    "INCOHÉRENCE": "#1565c0",
    "FORME": "#6a1b9a",
    "ACCÈS REFUSÉ": "#c62828",
    "OK": "#2e7d32",
}


def nom_court(chemin):
    """enclaves/secret/v1_avion.xml -> secret/v1_avion.xml"""
    return f"{chemin.parent.name}/{chemin.name}"


class Application(tk.Tk):
    def __init__(self, visible=True):
        super().__init__()
        if not visible:
            self.withdraw()  # utilisé par les tests : la fenêtre ne s'affiche pas
        self.title("Contrôle de confidentialité — Bell-LaPadula")
        self.geometry("980x560")
        self.fichiers = []

        # --- Ligne du haut : qui êtes-vous ?
        haut = ttk.Frame(self, padding=10)
        haut.pack(fill="x")
        ttk.Label(haut, text="Qui êtes-vous ?", font=("Helvetica", 13, "bold")).pack(side="left")
        self.personne = tk.StringVar(value="Sous-traitant")
        choix = ttk.Combobox(haut, textvariable=self.personne, values=list(PERSONNES),
                             state="readonly", width=18)
        choix.pack(side="left", padx=8)
        choix.bind("<<ComboboxSelected>>", lambda _: self.rafraichir())
        self.etiquette_niveau = ttk.Label(haut, text="")
        self.etiquette_niveau.pack(side="left")

        # --- Colonne de gauche : fichiers + boutons
        corps = ttk.Frame(self, padding=(10, 0, 10, 10))
        corps.pack(fill="both", expand=True)
        gauche = ttk.Frame(corps)
        gauche.pack(side="left", fill="y")

        ttk.Label(gauche, text="Fichier à vérifier").pack(anchor="w")
        self.liste = tk.Listbox(gauche, width=36, height=14, exportselection=False)
        self.liste.pack(fill="y")

        ttk.Label(gauche, text="Comparer avec (référence)").pack(anchor="w", pady=(10, 0))
        self.reference = tk.StringVar(value=AUCUNE)
        self.choix_reference = ttk.Combobox(gauche, textvariable=self.reference,
                                            state="readonly", width=34)
        self.choix_reference.pack(fill="x")

        ttk.Button(gauche, text="Analyser", command=self.analyser).pack(fill="x", pady=(12, 4))
        ttk.Button(gauche, text="Propager vers les niveaux inférieurs",
                   command=self.propager).pack(fill="x")

        # --- Colonne de droite : le rapport
        droite = ttk.Frame(corps)
        droite.pack(side="left", fill="both", expand=True, padx=(10, 0))
        ttk.Label(droite, text="Rapport").pack(anchor="w")
        self.texte = tk.Text(droite, wrap="word", font=("Menlo", 12), state="disabled")
        self.texte.pack(fill="both", expand=True)
        for debut, couleur in COULEURS.items():
            self.texte.tag_configure(debut, foreground=couleur)

        self.rafraichir()

    # ----- Actions -----
    def niveau(self):
        return PERSONNES[self.personne.get()]

    def rafraichir(self):
        """Remplit la liste avec les SEULS fichiers visibles par la personne choisie."""
        self.etiquette_niveau.config(text=f"Habilitation : {NOMS_LISIBLES[self.niveau()]}")
        self.fichiers = fichiers_visibles(self.niveau())
        self.liste.delete(0, "end")
        for chemin in self.fichiers:
            self.liste.insert("end", nom_court(chemin))
        self.choix_reference.config(values=[AUCUNE] + [nom_court(c) for c in self.fichiers])
        self.reference.set(AUCUNE)
        self.ecrire([f"Sélectionnez un fichier puis cliquez sur « Analyser »."])

    def fichier_choisi(self):
        selection = self.liste.curselection()
        return self.fichiers[selection[0]] if selection else None

    def analyser(self):
        chemin = self.fichier_choisi()
        if chemin is None:
            self.ecrire(["Choisissez d'abord un fichier dans la liste."])
            return
        reference = None
        if self.reference.get() != AUCUNE:
            reference = next(c for c in self.fichiers if nom_court(c) == self.reference.get())
        _, lignes = analyser(self.personne.get(), chemin, reference)
        entete = [f"Personne  : {self.personne.get()} ({NOMS_LISIBLES[self.niveau()]})",
                  f"Fichier   : {nom_court(chemin)}"]
        if reference:
            entete.append(f"Référence : {nom_court(reference)}")
        self.ecrire(entete + [""] + lignes)

    def propager(self, demander=True):
        chemin = self.fichier_choisi()
        if chemin is None or niveau_du_fichier(chemin) == 0:
            self.ecrire(["Choisissez un fichier Secret ou Très secret à propager vers le bas."])
            return
        if demander and not messagebox.askyesno(
                "Propager", f"Refaire {chemin.name} dans les niveaux inférieurs ?"):
            return
        ecrits = propager_vers_le_bas(chemin, self.niveau())
        self.rafraichir()
        self.ecrire(["OK            versions générées sans info trop secrète :"]
                    + [f"              {nom_court(c)}" for c in ecrits])

    def ecrire(self, lignes):
        """Affiche des lignes dans la zone de rapport, en couleur selon leur type."""
        self.texte.config(state="normal")
        self.texte.delete("1.0", "end")
        for ligne in lignes:
            tag = next((t for t in COULEURS if ligne.startswith(t)), None)
            self.texte.insert("end", ligne + "\n", tag)
        self.texte.config(state="disabled")

    def contenu(self):
        """Le texte du rapport (utilisé par les tests)."""
        return self.texte.get("1.0", "end").strip()


if __name__ == "__main__":
    Application().mainloop()
