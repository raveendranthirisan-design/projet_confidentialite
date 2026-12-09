# Script de démo (environ 5 minutes)

Avant de commencer, dans le terminal :

```bash
cd ~/Développeur/projet1-confidentialite
```

## 1. Le niveau de chaque info (1 min)

```bash
python3 niveaux.py
```

**À dire :** « Personne n'a étiqueté ces infos à la main. L'outil lit les 3 moules XSD :
une info appartient au plus bas niveau dont le moule l'autorise. Exemple : la portée du
radar n'existe que dans le moule très secret. »

## 2. Un même fichier, trois rapports (1 min 30)

```bash
python3 rapport.py
```

**À montrer :** le fichier `non_classifie/v2_avion_fuite.xml` contient la portée (très secret)
et la poussée (secret).

- Le **sous-traitant** voit deux messages neutres : il ne sait même pas que ces infos sont secrètes.
- L'**ingénieur** voit la fuite de la poussée, mais pas le niveau de la portée.
- Le **chef défense** voit les deux fuites.
- Dernier bloc : le sous-traitant essaie d'ouvrir un fichier secret, et l'accès lui est refusé (no read up).

## 3. L'interface web (2 min)

Dans un **deuxième terminal** (le serveur doit rester allumé) :

```bash
cd ~/Développeur/projet1-confidentialite
python3 web.py
```

Puis ouvrir **http://127.0.0.1:5050** dans le navigateur.

1. **Sous-traitant** (bandeau vert) : seul le tiroir Non classifié est ouvert, les deux autres
   affichent « Hors habilitation », **sans aucun nom de fichier**.
2. Cliquer `v2_avion_fuite.xml` → **Analyser la pièce** : deux lignes surlignées dans le document,
   deux constats « Non autorisé » neutres.
3. **Les trois regards** : la même pièce vue par les 3 personnes, côte à côte.
   → le sous-traitant ne sait rien, l'ingénieur voit la fuite secrète, le chef voit tout.
4. Cliquer **Chef défense** (bandeau rouge) : les trois tiroirs s'ouvrent.
   Ouvrir `non_classifie/v2_avion_mixte.xml`, comparer avec `tres_secret/v1_avion.xml` → **Analyser** :
   1 fuite + 1 incohérence (conso 2 au lieu de 3).
5. Ouvrir `tres_secret/v1_avion.xml` → **Propager vers le bas** :
   les versions secret et non classifié sont régénérées, sans info trop secrète.

À la fin : `Ctrl + C` dans le terminal pour arrêter le serveur.

*(Sans navigateur : `python3 ihm.py` ouvre la même chose dans une fenêtre.)*

## 4. Les tests (30 s)

```bash
python3 -m unittest discover -s tests
```

**À dire :** « 33 tests vérifient tout ça à chaque envoi sur GitHub. Si on désactive la
règle no read up dans le moteur, 4 tests échouent : les tests protègent vraiment les règles.
Et l'interface web filtre aussi de son côté : c'est une double protection. »

## Questions probables du jury

| Question | Réponse |
|---|---|
| Pourquoi des dossiers (enclaves) ? | Pour connaître le niveau d'un fichier **sans l'ouvrir**, sinon ouvrir pour vérifier serait déjà lire vers le haut. |
| La propagation n'écrit-elle pas vers le bas ? | Si : c'est un **sujet de confiance**. Il retire tout ce qui dépasse le niveau cible, supprime les commentaires, puis valide avec le moule avant d'écrire. |
| Une limite importante ? | Les **canaux d'inférence** : la conso du radar (publique) dépend de sa portée (très secrète). |
| Le site web peut-il révéler qu'un fichier secret existe ? | Non : un fichier interdit et un fichier qui n'existe pas donnent **la même réponse** (403), et les tiroirs verrouillés n'envoient aucun nom de fichier. |
| Qui vérifie l'identité sur le site ? | Personne : c'est une limite de la démo. En vrai, il faudrait une authentification (mot de passe, carte). |
| Et Biba ? | Biba protège l'intégrité (règles inverses). C'est une perspective : empêcher qu'une donnée peu fiable modifie une donnée de référence. |
