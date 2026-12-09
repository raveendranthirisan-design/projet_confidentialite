# Gestion de la confidentialité en conception système

Projet ESIEE-IT, 5e année, cours **Initiation à la recherche**, problématique n°1.

## Le problème

Dans un grand projet (ici, un avion), tout le monde travaille sur le même modèle,
mais **personne n'a le droit de tout voir**. À chaque nouvelle version, deux risques :

| Risque | Exemple |
|---|---|
| **Fuite** | la portée du radar (très secret) se retrouve dans le fichier du sous-traitant |
| **Incohérence** | la consommation du radar vaut 3 kW côté secret mais 2 kW côté public |

## La solution

Un outil qui applique le modèle de sécurité **Bell-LaPadula** sur des fichiers XML :

- **3 niveaux** : non classifié (0), secret (1), très secret (2)
- **3 enclaves** : un dossier par niveau dans `enclaves/` ; le niveau d'un fichier est connu sans l'ouvrir
- **3 moules XSD** : ce qui est autorisé à chaque niveau ; le niveau de chaque info en est **déduit automatiquement** (aucun étiquetage manuel)
- **No read up** : l'outil n'ouvre que les fichiers du niveau de la personne ou en dessous
- **No write down** : une info d'un niveau plus haut que son fichier est une **fuite**
- **Rapport sans fuite** : une personne ne voit jamais le niveau ni la valeur d'une info au-dessus de son habilitation
- **Propagation** : à partir de la version très secrète, l'outil refait automatiquement les versions des niveaux inférieurs

| Personne | Habilitation | Voit |
|---|---|---|
| Sous-traitant | Non classifié | conso du radar, masse du moteur, capacité du réservoir |
| Ingénieur | Secret | + poussée du moteur |
| Chef défense | Très secret | + portée du radar |

## Structure

```
├── xsd/                 les moules (non_classifie, secret, tres_secret)
├── enclaves/            les fichiers XML, un dossier par niveau
│   ├── non_classifie/
│   ├── secret/
│   └── tres_secret/
├── niveaux.py           niveaux, personnes, règles Bell-LaPadula
├── parser.py            lecture + fuites, infos inconnues, erreurs de forme
├── comparer.py          incohérences entre un fichier et sa référence
├── propager.py          fabrique les versions des niveaux inférieurs
├── rapport.py           rapport adapté au niveau de la personne
├── ihm.py               interface graphique (Tkinter)
├── web.py               interface web (Flask) — utilisée pour la démo
├── web/                 page web : index.html, style.css, app.js
├── tests/               tests automatiques
├── docs/                support de mi-parcours
├── article/             article de recherche (LaTeX / Overleaf)
└── presentation/        diapositives + script de démo
```

## Installation

```bash
pip install -r requirements.txt
```

## Utilisation

```bash
python3 web.py                     # l'interface web → ouvrir http://127.0.0.1:5050
python3 ihm.py                     # l'interface graphique (fenêtre)
python3 rapport.py                 # démo : un même fichier vu par les 3 personnes
python3 rapport.py "Sous-traitant" enclaves/non_classifie/v2_avion_mixte.xml enclaves/non_classifie/v1_avion.xml
python3 parser.py                  # fuites et erreurs de forme de tous les fichiers
python3 comparer.py                # incohérences par rapport à la référence très secrète
python3 propager.py                # refait les versions secret et non classifié
python3 niveaux.py                 # niveau de chaque info, déduit des moules
```

## Fichiers de test et résultats attendus

| Fichier | Fuites / inconnus | Incohérences (vs v1 du même niveau) |
|---|---|---|
| `non_classifie/v2_avion_ok.xml` | 0 | 0 |
| `non_classifie/v2_avion_incoherent.xml` | 0 | 2 (conso, capacité) |
| `non_classifie/v2_avion_fuite.xml` | 2 fuites (portée, poussée) | 0 |
| `non_classifie/v2_avion_mixte.xml` | 1 fuite (poussée) | 1 (conso) |
| `non_classifie/v2_avion_forme.xml` | 1 inconnu (vitesse_max) + 1 erreur de forme | 1 (conso) |
| `secret/v2_avion_ok.xml` | 0 | 0 |
| `secret/v2_avion_incoherent.xml` | 0 | 1 (poussée) |
| `secret/v2_avion_fuite.xml` | 1 fuite (portée) | 0 |

## Tests

```bash
python3 -m unittest discover -s tests -v
```

33 tests : règles Bell-LaPadula, fuites, incohérences, absence de fuite dans le rapport,
propagation, interface graphique, API web (fichier interdit et fichier inexistant
donnent la même réponse, chemins détournés refusés), performance (objectif < 50 ms par analyse).
Ils sont relancés automatiquement par GitHub à chaque envoi (onglet *Actions*).
