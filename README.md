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
- [x] Création du dépôt
- [x] Téléchargement des instances
- [ ] Lecture des instances
- [ ] Méthode de base (heuristique)
- [ ] Méthode améliorée
- [ ] Comparaison des résultats
- [ ] Rapport
- [ ] Soutenance
