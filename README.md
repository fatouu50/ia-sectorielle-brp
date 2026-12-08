# Stockage et remaniement des conteneurs (BRP)

Projet du cours **IA sectorielle – Secteur portuaire**, Master 2 Intelligence Artificielle et Modélisation des Données (IAMD), Université de Djibouti.

## Contexte

Dans le parc d'un terminal à conteneurs, les conteneurs sont empilés et la grue ne peut prendre que celui du dessus. Quand le conteneur qui doit partir se trouve sous d'autres conteneurs, il faut d'abord déplacer ceux du dessus. Chacun de ces déplacements est un **remaniement** : un mouvement de grue improductif, qui coûte du temps et du carburant, et fait attendre les camions.

Le **Block Relocation Problem (BRP)**, aussi appelé Container Relocation Problem, consiste à sortir tous les conteneurs d'une baie dans un ordre imposé, en décidant où reposer chaque conteneur déplacé, avec **le moins de remaniements possible**. C'est un problème NP-difficile (Caserta, Schwarze et Voß, 2012).

## Objectifs

| Niveau | Contenu |
| --- | --- |
| 1. Socle | Heuristiques sur toutes les classes d'instances de référence, comparées à la référence publiée et à la borne inférieure |
| 2. Approfondissement | Méthode exacte sur les petites instances, borne inférieure améliorée, heuristiques de la littérature, métaheuristique |
| 3. Intelligence artificielle | Apprentissage d'une règle de remaniement à partir des décisions des meilleures méthodes |
| 4. Valorisation | Application de démonstration (Streamlit) et traduction des résultats en temps de grue |

## Équipe

| Membre | GitHub |
| --- | --- |
| Fatouma Soubere Mahamoud | [@fatouu50](https://github.com/fatouu50) |
| Kadiga Ali | [@Kadiga-ali](https://github.com/Kadiga-ali) |
| Madina Ali | [@madina-ali09](https://github.com/madina-ali09) |
| Mako Mohamed Aden | [@Mani26368](https://github.com/Mani26368) |

## Données

Instances de référence de Caserta, Schwarze et Voß, publiées sur [github.com/marcocaserta/BRP](https://github.com/marcocaserta/BRP). Ce sont les mêmes instances que celles du TP 4b.

- `data/caserta/` : 883 fichiers, soit 22 classes de 40 instances et 3 fichiers complémentaires.
- `data/reference/` : nombre de remaniements obtenu par Caserta pour chaque instance (méthode du corridor, résultats révisés en 2017).

Le fichier `dataN-W-k.dat` décrit l'instance n° k avec N niveaux remplis et W piles. La hauteur maximale d'une pile est H = N + 2.

Format : la première ligne donne `W n` (nombre de piles, nombre de conteneurs). Chaque ligne suivante décrit une pile : le nombre de conteneurs, puis leurs numéros du bas vers le haut. Le numéro donne l'ordre de sortie : 1 sort en premier.

## Structure du dépôt

```
ia-sectorielle-brp/
├── data/
│   ├── caserta/      instances de référence (ne pas modifier)
│   └── reference/    résultats publiés par Caserta
├── notebooks/        exploration, expériences, notebook final
├── src/              code des méthodes
├── tests/            tests automatiques (pytest)
├── app/              application Streamlit de démonstration
├── demo/             page animée autonome (sans installation)
├── results/          tableaux et figures produits par le code
├── rapport/          rapport et support de soutenance
├── requirements.txt
└── README.md
```

## Installation

```bash
git clone https://github.com/fatouu50/ia-sectorielle-brp.git
cd ia-sectorielle-brp
pip install -r requirements.txt
```

## Utilisation

```bash
# 1. Lancer les méthodes (min-max, randomisation, pilote, faisceau) sur les instances choisies
python src/methodes_avancees.py results/instances_choisies.csv resultats.csv

# 2. Calculer le gain en temps de grue à partir d'un tableau de résultats
python src/temps_grue.py results/resultats_finaux.csv results/gain_temps_grue

# 3. Lancer les tests
pytest -q
```

Format du tableau de résultats : `instance,methode,remaniements,temps_calcul_s`
(une ligne par instance et par méthode). Le fichier `results/resultats_finaux.csv`
contient les 240 instances choisies et les cinq méthodes (naïve, min-max,
randomisation, pilote, faisceau).

Notebooks (à lancer depuis le dossier `notebooks/`) :
- `grandes_instances_methodes_simples.ipynb` : choix des grandes instances, règles naïve et min-max ;
- `methodes_avancees.ipynb` : méthodes avancées (randomisation, pilote, faisceau), résultats sur les 240 instances et temps de calcul (lit `results/resultats_finaux.csv`, ne relance pas les 240 instances) ;
- `gain_temps_grue.ipynb` : traduction des remaniements évités en temps de grue.

La durée d'un mouvement de grue (2 minutes, avec 1 et 3 minutes pour comparer)
est une **hypothèse**, pas une mesure.

## Démonstration

Application de démonstration pour la soutenance :

```bash
pip install -r requirements.txt
streamlit run app/app_brp.py
```

- Page **Démonstration** : on choisit une baie (la baie du TP, 3-8-14, est proposée en premier), une méthode à comparer à la règle naïve, et la durée d'un mouvement de grue (1, 2 ou 3 minutes, une hypothèse). Les mouvements sont calculés par notre code Python (`src/deroule.py`), puis la grue les rejoue en animation, avec les deux parcs côte à côte, les compteurs, la courbe et le bilan.
- Page **Résultats** : tableaux et graphiques lus dans `results/` (totaux par méthode, comparaison à la référence de Caserta, gain en temps de grue, effet de la largeur du faisceau).

**Plan B, sans Python** : `demo/index.html` est la version animée autonome. On l'ouvre directement dans un navigateur, sans rien installer (utile si l'ordinateur de la classe n'a pas Python). Elle calcule elle-même les mouvements, en JavaScript, avec le même principe que notre code.

**Photo de fond de l'application** (`app/fond_parc.jpg`, redimensionnée à 1920 px) : « Cranes in the harbour during night time », par Martin Magnemyr sur Pexels — https://www.pexels.com/photo/cranes-in-the-harbour-during-night-time-5221699/ — licence Pexels (https://www.pexels.com/license/) : utilisation et modification libres, crédit non obligatoire mais indiqué en bas de l'application.

## Avancement

### Phase 0 – Mise en place
- [x] Dépôt GitHub et structure des dossiers
- [x] Instances de Caserta et résultats de référence
- [x] Accès au dépôt pour les quatre membres
- [ ] Environnement Python et dépendances
- [ ] Organisation du code en modules dans `src/`
- [ ] Tests automatiques (`pytest`)
- [ ] Issues GitHub pour toutes les phases

### Phase 1 – Documentation et état de l'art
- [x] Espace de documentation de l'équipe (sujet, problème, données, méthodes, littérature, plan)
- [x] Fiche de lecture de la thèse de N. Kassabian (2022)
- [ ] Fiches de lecture des articles prioritaires
- [ ] Synthèse de l'état de l'art (chapitre 2 du rapport)
- [ ] Questions de cadrage posées à l'enseignante

### Phase 2 – Données
- [ ] Lecture des fichiers d'instances
- [ ] Vérification de la cohérence des fichiers
- [ ] Statistiques par classe d'instances
- [ ] Visualisation d'une baie
- [ ] Rattachement des résultats de référence
- [ ] Choix des classes étudiées

### Phase 3 – Outils de base
- [ ] Simulateur (version restreinte)
- [ ] Vérificateur de solutions
- [ ] Borne inférieure simple et borne améliorée
- [ ] Mesure des temps de calcul
- [ ] Tableau de comparaison automatique
- [ ] Tests des outils

### Phase 4 – Heuristiques constructives
- [x] Règle naïve
- [x] Règle min-max
- [ ] Lowest Position
- [ ] Reshuffle Index
- [ ] ENAR (Kim et Hong, 2006)
- [ ] Étude des règles de départage
- [ ] Comparaison sur toutes les classes

### Phase 5 – Méthodes avancées
- [x] Min-max randomisé
- [x] Méthode pilote
- [x] Recherche en faisceau (beam search)
- [ ] Métaheuristique
- [ ] Méthode exacte sur les petites classes
- [ ] Écart des heuristiques à l'optimum

### Phase 6 – Intelligence artificielle
- [ ] Génération du jeu d'apprentissage
- [ ] Variables décrivant les piles candidates
- [ ] Entraînement du modèle
- [ ] Intégration du modèle comme règle de remaniement
- [ ] Comparaison et test de généralisation
- [ ] Interprétation du modèle

### Phase 7 – Expérimentation et analyse
- [ ] Protocole expérimental
- [ ] Exécution de toutes les méthodes
- [ ] Indicateurs : remaniements, écarts, temps
- [ ] Tests statistiques
- [ ] Analyse de sensibilité et passage à l'échelle
- [ ] Figures finales

### Phase 8 – Valorisation
- [x] Application Streamlit
- [x] Traduction des remaniements en temps de grue
- [ ] Lien avec le stockage à l'arrivée

### Phase 9 – Livrables
- [ ] Code nettoyé et notebook final reproductible
- [ ] Rapport
- [ ] Support de soutenance
- [ ] Répétitions de la soutenance

## Organisation du travail

- Chaque tâche fait l'objet d'une issue GitHub assignée à un membre.
- Chaque membre travaille sur sa propre branche et ouvre une pull request, relue par un autre membre avant fusion.
- Une tâche terminée est cochée dans ce README et son issue est fermée.
- Les fichiers de `data/` ne sont jamais modifiés.
- Tous les résultats sont produits par le code du dépôt.

## Références principales

- Caserta, M., Schwarze, S., & Voß, S. (2012). A mathematical formulation and complexity considerations for the blocks relocation problem. *European Journal of Operational Research*, 219(1), 96–104.
- Caserta, M., Voß, S., & Sniedovich, M. (2011). Applying the corridor method to a blocks relocation problem. *OR Spectrum*, 33(4), 915–929.
- Bacci, T., Mattia, S., & Ventura, P. (2019). The bounded beam search algorithm for the block relocation problem. *Computers & Operations Research*, 103, 252–264.
- Tricoire, F., Scagnetti, J., & Beham, A. (2018). New insights on the block relocation problem. *Computers & Operations Research*, 89, 127–139.
- Kassabian, N. (2022). *Optimisation du stockage des conteneurs dans un terminal portuaire*. Thèse de doctorat, Université de Haute-Alsace.
