"""Audit des algorithmes : comparaison avec une recherche exhaustive INDÉPENDANTE.

L'optimum est calculé ici, dans le test, par un parcours en largeur écrit sans
utiliser le code de src/. Les méthodes (naive, min-max, randomisation, pilote,
faisceau) et la borne inférieure sont ensuite comparées à cet optimum.

Deux optimums sont calculés :
  - optimum « restreint » : on ne déplace que les conteneurs situés au-dessus
    du prochain conteneur à sortir (c'est ce que font nos méthodes) ;
  - optimum « libre » : on peut aussi déplacer n'importe quel conteneur du haut.
La borne inférieure doit être <= optimum libre <= optimum restreint <= méthodes.
"""
import random
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))

import deroule as D  # noqa: E402
import methodes_avancees as M  # noqa: E402


# ------------------------------------------------ recherche exhaustive indépendante

def _sortir_tout(baie):
    """Sort (gratuitement) tous les conteneurs qui sont en haut et dans l'ordre."""
    b = [list(p) for p in baie]
    while any(b):
        cible = min(min(p) for p in b if p)
        pile = next(p for p in b if p and cible in p)
        if pile[-1] != cible:
            break
        pile.pop()
    return b


def optimum(baie, H, libre):
    """Nombre minimal de remaniements (parcours en largeur sur les états)."""
    depart = _sortir_tout(baie)
    cle = lambda b: tuple(sorted(tuple(p) for p in b))  # noqa: E731  (piles symétriques)
    if not any(depart):
        return 0
    vus = {cle(depart)}
    niveau = [depart]
    n = 0
    while niveau:
        n += 1
        suivant = []
        for b in niveau:
            cible = min(min(p) for p in b if p)
            if libre:
                sources = [i for i, p in enumerate(b) if p]
            else:
                sources = [next(i for i, p in enumerate(b) if p and cible in p)]
            for i in sources:
                for j in range(len(b)):
                    if j == i or len(b[j]) >= H:
                        continue
                    nb = [list(p) for p in b]
                    nb[j].append(nb[i].pop())
                    nb = _sortir_tout(nb)
                    if not any(nb):
                        return n
                    k = cle(nb)
                    if k not in vus:
                        vus.add(k)
                        suivant.append(nb)
        niveau = suivant
    raise AssertionError("aucune solution trouvée")


def baie_aleatoire(graine, W, h, n):
    """n conteneurs (numéros 1..n) répartis au hasard sur W piles, H = h + 2 niveaux."""
    rng = random.Random(graine)
    H = h + 2
    ordre = list(range(1, n + 1))
    rng.shuffle(ordre)
    baie = [[] for _ in range(W)]
    for c in ordre:
        j = rng.choice([j for j in range(W) if len(baie[j]) < h])
        baie[j].append(c)
    return baie, H


def rejouer(baie, H, ev):
    """Rejoue les événements : chaque déplacement est permis, les sorties sont dans l'ordre."""
    b = [list(p) for p in baie]
    sortis = []
    for e in ev:
        if e[0] == "deplacer":
            _, c, i, j = e
            assert i != j and b[i] and b[i][-1] == c and len(b[j]) < H
            b[j].append(b[i].pop())
        else:
            _, c, i = e
            assert b[i] and b[i][-1] == c
            b[i].pop()
            sortis.append(c)
        tous = [x for p in b for x in p] + sortis
        assert sorted(tous) == list(range(1, len(tous) + 1)), "conteneur perdu ou dupliqué"
    assert not any(b)
    assert sortis == sorted(sortis)
    return sum(1 for e in ev if e[0] == "deplacer")


# Petites baies : 3 piles de 3 niveaux max (7 conteneurs) à 4 piles (8 conteneurs).
PETITES = [(g, 3, 3, 7) for g in range(15)] + [(g, 4, 3, 8) for g in range(100, 112)]


@pytest.mark.parametrize("graine,W,h,n", PETITES)
def test_borne_et_methodes_encadrent_l_optimum(graine, W, h, n):
    baie, H = baie_aleatoire(graine, W, h, n)
    borne = M.borne_inferieure(baie)
    opt_libre = optimum(baie, H, libre=True)
    opt_restreint = optimum(baie, H, libre=False)
    assert borne <= opt_libre <= opt_restreint
    nombres = {
        "naive": M.resoudre(baie, H, M.choisir_pile_naive),
        "minmax": M.resoudre(baie, H, M.choisir_pile_minmax),
        "pilote": M.pilote(baie, H),
        "faisceau": M.faisceau(baie, H),
        "randomisation": M.randomisation(baie, H, K=20),
    }
    for nom, v in nombres.items():
        assert v >= opt_restreint, f"{nom} ({v}) fait mieux que l'optimum ({opt_restreint}) : impossible"


@pytest.mark.parametrize("methode", D.METHODES_DEROULE)
@pytest.mark.parametrize("graine,W,h,n", PETITES[:8])
def test_deroule_valide_sur_petites_baies(methode, graine, W, h, n):
    baie, H = baie_aleatoire(graine, W, h, n)
    ev = D.evenements(baie, D.mouvements(baie, H, methode))
    nb = rejouer(baie, H, ev)
    reference = {
        "naive": lambda: M.resoudre(baie, H, M.choisir_pile_naive),
        "minmax": lambda: M.resoudre(baie, H, M.choisir_pile_minmax),
        "pilote": lambda: M.pilote(baie, H),
        "faisceau": lambda: M.faisceau(baie, H),
    }[methode]()
    assert nb == reference


def test_la_recherche_exhaustive_est_juste_sur_un_cas_connu():
    # [2,1] puis [3] : le 1 est sous rien -> 0 remaniement ; [1,2] : le 2 gêne le 1 -> 1 remaniement.
    assert optimum([[2, 1], [3]], 4, libre=False) == 0
    assert optimum([[1, 2], [3]], 4, libre=False) == 1
    assert optimum([[1, 2], [3]], 4, libre=True) == 1
