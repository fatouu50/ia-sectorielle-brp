# Stockage et remaniement des conteneurs (BRP)

Projet IA sectorielle, M2 IAMD, Université de Djibouti
Auteure : Fatouma Soubere Mahamoud

## Sujet
Block Relocation Problem : on récupère des conteneurs empilés dans une baie dans un ordre imposé, et on cherche à faire le moins de remaniements possible (un remaniement = déplacer un conteneur qui bloque).

## Données
Instances benchmark de Caserta, Schwarze et Voß (2012), les mêmes que dans le TP 4b.
Source : https://github.com/marcocaserta/BRP

- `data/caserta/` : 883 instances. Le nom `dataN-W-k.dat` veut dire N niveaux remplis, W piles, instance n° k. Hauteur max H = N + 2.
- `data/reference/` : résultats publiés par Caserta, qui servent de référence pour comparer.

Format d'un fichier : la 1re ligne donne `W n` (nombre de piles, nombre de conteneurs), puis une ligne par pile : nombre de conteneurs, puis leurs numéros du bas vers le haut. Plus le numéro est petit, plus le conteneur sort tôt.

## Structure
- `data/` : instances et résultats de référence
- `notebooks/` : exploration et tests
- `src/` : code des méthodes
- `results/` : résultats et graphiques
- `rapport/` : rapport et support de soutenance

## Avancement

### Phase 0 – Mise en place
- [x] Création du dépôt GitHub et de la structure des dossiers
- [x] Téléchargement des instances Caserta et des résultats de référence
- [ ] Environnement Python (requirements.txt installé, notebook qui s'ouvre)

### Phase 1 – Comprendre les données
- [ ] Fonction de lecture d'une instance (fichier → baie + hauteur H)
- [ ] Inventaire des instances : nombre par groupe (niveaux × piles)
- [ ] Affichage graphique d'une baie (conteneurs bloquants en évidence)
- [ ] Lecture des résultats de référence de Caserta
- [ ] Choix des groupes d'instances étudiés dans le projet

### Phase 2 – Les outils de base
- [ ] Simulateur : sortir tous les conteneurs avec une règle de choix de pile
- [ ] Vérificateur : contrôler qu'une solution respecte les règles (pile pleine, bon conteneur, aucun oubli)
- [ ] Borne inférieure : nombre de conteneurs bloquants
- [ ] Tableau de comparaison automatique (méthode × instance)

### Phase 3 – Heuristiques simples
- [ ] Règle naïve (première pile libre), qui sert de point de départ
- [ ] Règle min-max (vue en séance 4a)
- [ ] Résultats et écart à la référence pour ces deux règles

### Phase 4 – Méthodes améliorées
- [ ] Piste 1 : min-max randomisé, meilleur de K essais
- [ ] Piste 2 : méthode pilote (anticipation avec min-max)
- [ ] Piste 3 : recherche en faisceau (beam search)
- [ ] Réglage des paramètres (K, probabilité p, largeur du faisceau k)

### Phase 5 – Évaluation
- [ ] Lancement de toutes les méthodes sur les groupes choisis
- [ ] Mesure du temps de calcul de chaque méthode
- [ ] Comparaison avec la borne inférieure et avec la référence de Caserta
- [ ] Graphiques (remaniements et temps par méthode et par taille d'instance)
- [ ] Lien avec le terminal : ce que ces gains représentent en mouvements de grue

### Phase 6 – Livrables
- [ ] Nettoyage du code (src/) et notebook final exécuté du début à la fin
- [ ] Rapport
- [ ] Support de soutenance
- [ ] Soutenance
