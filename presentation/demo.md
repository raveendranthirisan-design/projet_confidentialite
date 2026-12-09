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

## 3. L'interface (1 min 30)

```bash
python3 ihm.py
```

1. « Qui êtes-vous ? » → **Sous-traitant** : seuls les fichiers `non_classifie/` apparaissent.
2. Choisir `non_classifie/v2_avion_mixte.xml`, référence `non_classifie/v1_avion.xml` → **Analyser**.
   → 1 info non autorisée + 1 incohérence (conso 2 au lieu de 3).
3. Passer en **Chef défense** : les fichiers secrets et très secrets apparaissent.
   Même analyse : la fuite est maintenant nommée.
4. Choisir `tres_secret/v1_avion.xml` → **Propager vers les niveaux inférieurs**.
   → les versions secret et non classifié sont refaites, sans info trop secrète.

## 4. Les tests (30 s)

```bash
python3 -m unittest discover -s tests
```

**À dire :** « 23 tests vérifient tout ça à chaque envoi sur GitHub. Si on désactive la
règle no read up, 4 tests échouent : les tests protègent vraiment les règles. »

## Questions probables du jury

| Question | Réponse |
|---|---|
| Pourquoi des dossiers (enclaves) ? | Pour connaître le niveau d'un fichier **sans l'ouvrir**, sinon ouvrir pour vérifier serait déjà lire vers le haut. |
| La propagation n'écrit-elle pas vers le bas ? | Si : c'est un **sujet de confiance**. Il retire tout ce qui dépasse le niveau cible, supprime les commentaires, puis valide avec le moule avant d'écrire. |
| Une limite importante ? | Les **canaux d'inférence** : la conso du radar (publique) dépend de sa portée (très secrète). |
| Et Biba ? | Biba protège l'intégrité (règles inverses). C'est une perspective : empêcher qu'une donnée peu fiable modifie une donnée de référence. |
