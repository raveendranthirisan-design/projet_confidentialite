# Mi-parcours — Gestion de la confidentialité en conception système

## 1. Rappel du problème

Un même modèle d'avion est partagé par des personnes d'habilitations différentes.
À chaque itération, il faut éviter :
- les **fuites** : une info trop secrète dans un fichier de niveau plus bas ;
- les **incohérences** : une valeur différente entre deux niveaux.

## 2. Notre approche

- **Bell-LaPadula** : *no read up* (lecture) et *no write down* (écriture).
- **3 enclaves** : un dossier par niveau (non classifié, secret, très secret).
- **Moules XSD** : le niveau de chaque info est déduit des moules, sans étiquetage manuel.
- **Rapport adapté au lecteur** : une fuite au-dessus de l'habilitation du lecteur
  s'affiche comme une info inconnue, pour ne rien révéler.

## 3. Ce qui fonctionne

| Fonction | Fichier | État |
|---|---|---|
| Lecture + validation par moule | `parser.py` | ✅ |
| Détection des fuites (no write down) | `parser.py` | ✅ |
| Contrôle d'accès (no read up) | `parser.py`, `niveaux.py` | ✅ |
| Détection des incohérences | `comparer.py` | ✅ |
| Propagation vers les niveaux inférieurs | `propager.py` | ✅ |
| Rapport adapté au lecteur | `rapport.py` | ✅ |
| Interface graphique | `ihm.py` | ✅ |
| 23 tests automatiques + CI GitHub | `tests/` | ✅ |

## 4. Démo (4 commandes)

```bash
python3 niveaux.py      # le niveau de chaque info, déduit des moules
python3 rapport.py      # un même fichier vu par les 3 personnes : 3 rapports différents
python3 -m unittest discover -s tests
python3 ihm.py          # l'interface : choisir qui on est, analyser un fichier
```

## 5. Résultats sur les fichiers de test

Toutes les erreurs cachées sont trouvées, sans faux positif :
8 fichiers v2, 5 fuites ou infos inconnues, 1 erreur de forme, 5 incohérences.

## 6. Suite

- Rédaction de l'article (Overleaf).
- Présentation et démo pour la restitution.
- Pistes : catégories « besoin d'en connaître », modèles imbriqués (XMI de Capella),
  canaux d'inférence.
