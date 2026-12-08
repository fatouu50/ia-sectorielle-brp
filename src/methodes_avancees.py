"""Partie 5 - Méthodes avancées : randomisation, pilote, faisceau.

Lit des instances (data/caserta/data<H>-<W>-<k>.dat), lance les méthodes
avancées et écrit un CSV au format du groupe :
    instance,methode,remaniements,temps_calcul_s

Utilisation :
    python src/methodes_avancees.py results/instances_choisies.csv sortie.csv [max_par_classe] [largeur_faisceau]

largeur_faisceau : nombre d'états gardés à chaque étape par la recherche en
faisceau (10 par défaut). Plus elle est grande, plus le calcul est long.
"""
import csv
import random
import sys
import time
from functools import partial
from multiprocessing import Pool
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "caserta"
LARGEUR_FAISCEAU = 10


def lire_instance(nom):
    """Retourne (baie, H). baie = liste de piles, chaque pile du bas vers le haut."""
    v = list(map(int, (DATA / f"data{nom}.dat").read_text().split()))
    W = v[0]
    baie, k = [], 2
    for _ in range(W):
        n = v[k]; k += 1
        baie.append(v[k:k + n]); k += n
    return baie, int(nom.split("-")[0]) + 2


def borne_inferieure(baie):
    total = 0
    for pile in baie:
        m = float("inf")
        for c in pile:
            if c > m:
                total += 1
            else:
                m = c
    return total


def resoudre(baie, H, choisir_pile):
    b = [list(p) for p in baie]
    n = 0
    while any(b):
        cible = min(x for p in b for x in p)
        i = next(k for k, p in enumerate(b) if cible in p)
        while b[i][-1] != cible:
            j = choisir_pile(b, i, b[i][-1], H)
            b[j].append(b[i].pop())
            n += 1
        b[i].pop()
    return n


def _minimum(pile):
    return min(pile) if pile else float("inf")


def choisir_pile_naive(baie, i, c, H):
    """Règle naïve : la première pile (de gauche à droite) qui a de la place."""
    for j in range(len(baie)):
        if j != i and len(baie[j]) < H:
            return j


def choisir_pile_minmax(baie, i, c, H):
    cand = [j for j in range(len(baie)) if j != i and len(baie[j]) < H]
    sures = [j for j in cand if _minimum(baie[j]) > c]
    if sures:
        return min(sures, key=lambda j: _minimum(baie[j]))
    return max(cand, key=lambda j: _minimum(baie[j]))


def creer_choix_aleatoire(graine, p=0.2):
    rng = random.Random(graine)
    def choisir(baie, i, c, H):
        cand = [j for j in range(len(baie)) if j != i and len(baie[j]) < H]
        if rng.random() < p:
            return rng.choice(cand)
        return choisir_pile_minmax(baie, i, c, H)
    return choisir


def randomisation(baie, H, K=200):
    return min(resoudre(baie, H, creer_choix_aleatoire(g)) for g in range(K))


def choisir_pile_pilote(baie, i, c, H):
    cand = [j for j in range(len(baie)) if j != i and len(baie[j]) < H]
    def total_si(j):
        copie = [list(p) for p in baie]
        copie[j].append(copie[i].pop())
        return 1 + resoudre(copie, H, choisir_pile_minmax)
    return min(cand, key=total_si)


def pilote(baie, H):
    return resoudre(baie, H, choisir_pile_pilote)


def _sortir(b):
    while any(b):
        cible = min(x for p in b for x in p)
        k = next(k for k, p in enumerate(b) if cible in p)
        if b[k][-1] != cible:
            return k
        b[k].pop()
    return None


def faisceau_mouvements(baie, H, k=LARGEUR_FAISCEAU):
    """Recherche en faisceau : on garde les k meilleurs états à chaque étape.

    Renvoie la liste des remaniements de la meilleure solution trouvée,
    sous la forme [(pile_depart, pile_arrivee), ...] (piles numérotées à partir de 0).
    """
    b0 = [list(p) for p in baie]
    i0 = _sortir(b0)
    if i0 is None:
        return []
    front = [(b0, i0, ())]
    meilleure = None
    while front:
        enfants = {}
        for b, i, mv in front:
            for j in range(len(b)):
                if j == i or len(b[j]) >= H:
                    continue
                nb = [list(p) for p in b]
                nb[j].append(nb[i].pop())
                ni = _sortir(nb)
                nmv = mv + ((i, j),)
                ng = len(nmv)
                if ni is None:
                    if meilleure is None or ng < len(meilleure):
                        meilleure = nmv
                    continue
                if meilleure is not None and ng + borne_inferieure(nb) >= len(meilleure):
                    continue
                cle = tuple(map(tuple, nb))
                note = (ng + resoudre(nb, H, choisir_pile_minmax), borne_inferieure(nb))
                if cle not in enfants or note < enfants[cle][0]:
                    enfants[cle] = (note, nb, ni, nmv)
        best = sorted(enfants.values(), key=lambda e: e[0])[:k]
        front = [(nb, ni, nmv) for _, nb, ni, nmv in best]
    return list(meilleure)


def faisceau(baie, H, k=LARGEUR_FAISCEAU):
    """Recherche en faisceau : nombre de remaniements de la meilleure solution trouvée."""
    return len(faisceau_mouvements(baie, H, k=k))


METHODES = {
    "minmax": lambda b, H: resoudre(b, H, choisir_pile_minmax),
    "randomisation": randomisation,
    "pilote": pilote,
    "faisceau": faisceau,
}


def traiter(nom, k=LARGEUR_FAISCEAU):
    baie, H = lire_instance(nom)
    lignes = []
    for m, f in METHODES.items():
        t = time.time()
        if m == "faisceau":
            r = faisceau([list(p) for p in baie], H, k=k)
        else:
            r = f([list(p) for p in baie], H)
        lignes.append((nom, m, r, round(time.time() - t, 3)))
    return lignes


def main(chemin_instances, sortie, max_par_classe=None, largeur_faisceau=LARGEUR_FAISCEAU):
    par_classe, noms = {}, []
    with open(chemin_instances) as f:
        for r in csv.DictReader(f):
            par_classe.setdefault(r["classe"], []).append(r["instance"])
    for cl, l in par_classe.items():
        noms += l[:int(max_par_classe)] if max_par_classe else l
    with Pool() as pool:
        res = pool.map(partial(traiter, k=int(largeur_faisceau)), noms, chunksize=1)
    with open(sortie, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["instance", "methode", "remaniements", "temps_calcul_s"])
        for lignes in res:
            w.writerows(lignes)


if __name__ == "__main__":
    main(*sys.argv[1:5])
