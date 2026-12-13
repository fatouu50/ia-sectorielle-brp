"""Audit : scénarios de baies, cas limites, changement de méthode / de durée, réinitialisation.

Une baie est une liste de piles, chaque pile écrite du bas vers le haut.
Le conteneur 1 doit sortir en premier : il doit donc être EN HAUT de sa pile.
"""
import copy
import sys
from pathlib import Path

import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))
sys.path.insert(0, str(RACINE / "tests"))

import deroule as D  # noqa: E402
import methodes_avancees as M  # noqa: E402
import temps_grue as tg  # noqa: E402
from test_audit_algorithmes import optimum, rejouer  # noqa: E402

NOMS = D.METHODES_DEROULE  # naive, minmax, pilote, faisceau


def tous_les_nombres(baie, H):
    return {
        "naive": M.resoudre(baie, H, M.choisir_pile_naive),
        "minmax": M.resoudre(baie, H, M.choisir_pile_minmax),
        "randomisation": M.randomisation(baie, H, K=10),
        "pilote": M.pilote(baie, H),
        "faisceau": M.faisceau(baie, H),
    }


# ------------------------------------------------------------ scénarios de baies

def test_baie_deja_ordonnee():
    baie, H = [[6, 5, 4], [3, 2, 1], []], 5
    assert M.borne_inferieure(baie) == 0
    assert set(tous_les_nombres(baie, H).values()) == {0}
    for nom in NOMS:
        ev = D.evenements(baie, D.mouvements(baie, H, nom))
        assert all(e[0] == "sortir" for e in ev) and len(ev) == 6
        assert rejouer(baie, H, ev) == 0


def test_plusieurs_conteneurs_bloquants_sur_une_pile():
    # Le 1 est tout en bas, sous 4, 3 et 2 : trois conteneurs bloquent, donc au moins 3 remaniements.
    # Mais il n'y a que 2 piles libres : le 4 doit finir sur le 2 ou le 3, ce qui coûte un 4e
    # remaniement. L'optimum (recherche exhaustive) est donc 4, strictement au-dessus de la borne.
    baie, H = [[1, 4, 3, 2], [], []], 5
    assert M.borne_inferieure(baie) == 3
    assert optimum(baie, H, libre=False) == 4
    assert optimum(baie, H, libre=True) == 4
    for nom, v in tous_les_nombres(baie, H).items():
        assert v >= 4, nom
    assert M.faisceau(baie, H) == 4 and M.pilote(baie, H) == 4


def test_bloquants_sur_plusieurs_piles():
    baie, H = [[1, 6], [2, 5], [3, 4]], 5   # le 1, le 2 et le 3 sont chacun sous un autre
    assert M.borne_inferieure(baie) == 3
    opt = optimum(baie, H, libre=False)
    assert opt >= 3
    for nom, v in tous_les_nombres(baie, H).items():
        assert v >= opt, nom
    for nom in NOMS:
        rejouer(baie, H, D.evenements(baie, D.mouvements(baie, H, nom)))


def test_baie_sans_remaniement_necessaire_mais_desordonnee():
    # Les piles ne sont pas « triées », mais chaque conteneur sort sans rien devoir déplacer.
    baie, H = [[5, 1], [4, 2], [6, 3]], 4
    assert M.borne_inferieure(baie) == 0
    assert set(tous_les_nombres(baie, H).values()) == {0}


def test_une_instance_complexe_de_caserta():
    baie, H = M.lire_instance("10-10-1")
    assert sum(len(p) for p in baie) == 100
    assert M.borne_inferieure(baie) == 71
    ev = D.evenements(baie, D.mouvements(baie, H, "pilote"))
    assert rejouer(baie, H, ev) == M.pilote(baie, H) == 122


@pytest.mark.parametrize("W,h,n,graine", [(2, 4, 7, 1), (3, 3, 8, 2), (4, 4, 12, 3), (5, 3, 13, 4), (6, 2, 11, 5)])
def test_plusieurs_configurations(W, h, n, graine):
    from test_audit_algorithmes import baie_aleatoire
    baie, H = baie_aleatoire(graine, W, h, n)
    assert sum(len(p) for p in baie) == n and all(len(p) <= h for p in baie)
    nombres = tous_les_nombres(baie, H)
    borne = M.borne_inferieure(baie)
    for nom, v in nombres.items():
        assert v >= borne, nom
    for nom in NOMS:
        assert rejouer(baie, H, D.evenements(baie, D.mouvements(baie, H, nom))) == nombres[nom]


# ------------------------------------------------------------ cas limites

def test_baie_vide_et_zero_pile():
    for baie in ([[], [], []], []):
        assert M.borne_inferieure(baie) == 0
        assert set(tous_les_nombres(baie, 4).values()) == {0}
        assert D.evenements(baie, D.mouvements(baie, 4, "faisceau")) == []


def test_un_seul_conteneur():
    baie, H = [[1], [], []], 4
    assert set(tous_les_nombres(baie, H).values()) == {0}
    assert D.evenements(baie, D.mouvements(baie, H, "faisceau")) == [("sortir", 1, 0)]


def test_une_seule_pile_ordonnee():
    baie, H = [[3, 2, 1]], 5
    assert set(tous_les_nombres(baie, H).values()) == {0}
    assert rejouer(baie, H, D.evenements(baie, D.mouvements(baie, H, "naive"))) == 0


@pytest.mark.parametrize("baie,H", [([[1, 2, 3]], 5),            # une seule pile désordonnée
                                    ([[1, 2], [3, 4]], 2)])      # toutes les piles pleines
def test_baie_impossible_leve_une_erreur_et_ne_boucle_pas(baie, H):
    """Aucune place pour déplacer le conteneur bloquant : pas de solution.

    Observation de l'audit : le code lève une erreur peu parlante (TypeError ou
    ValueError) au lieu d'un message clair. Il ne renvoie jamais un faux résultat.
    Ce cas n'arrive pas avec les instances de Caserta (H = h + 2 : il reste de la place).
    """
    erreurs = (TypeError, ValueError)
    with pytest.raises(erreurs):
        M.resoudre(baie, H, M.choisir_pile_naive)
    with pytest.raises(erreurs):
        M.resoudre(baie, H, M.choisir_pile_minmax)
    with pytest.raises(erreurs):
        M.pilote(baie, H)
    with pytest.raises(erreurs):
        M.faisceau(baie, H)


# ------------------------------------------------------------ changement de méthode

def test_changer_de_methode_ne_modifie_pas_la_baie_et_donne_des_deroules_independants():
    baie, H = M.lire_instance("5-8-1")
    copie = copy.deepcopy(baie)
    deroules = {}
    for nom in NOMS + NOMS:   # on enchaîne les méthodes, puis on recommence
        deroules[nom] = D.evenements(baie, D.mouvements(baie, H, nom))
        assert baie == copie, f"{nom} a modifié la baie d'origine"
        rejouer(baie, H, deroules[nom])
    assert deroules["naive"] != deroules["faisceau"]
    n = {nom: D.nb_remaniements(ev) for nom, ev in deroules.items()}
    assert n["naive"] > n["minmax"] >= n["pilote"] >= n["faisceau"]


# ------------------------------------------------------------ changement de durée

def petit_resultat():
    lignes = [("a-1", "naive", 30), ("a-1", "faisceau", 12), ("a-2", "naive", 20), ("a-2", "faisceau", 10)]
    return pd.DataFrame(lignes, columns=["instance", "methode", "remaniements"])


@pytest.mark.parametrize("duree", [1, 2, 3])
def test_changer_la_duree_change_seulement_les_minutes(duree):
    tab = tg.tableau_gain(petit_resultat())
    assert tab.loc["faisceau", "evites_vs_ref"] == 28            # 50 - 22, ne dépend pas de la durée
    assert tab.loc["faisceau", f"minutes_gagnees_{duree}min"] == 28 * duree
    assert tab.loc["naive", f"minutes_gagnees_{duree}min"] == 0


def test_durees_proportionnelles_dans_les_resultats_finaux():
    tab = tg.tableau_gain(pd.read_csv(RACINE / "results" / "resultats_finaux.csv"))
    for m in tab.index:
        assert tab.loc[m, "minutes_gagnees_2min"] == 2 * tab.loc[m, "minutes_gagnees_1min"]
        assert tab.loc[m, "minutes_gagnees_3min"] == 3 * tab.loc[m, "minutes_gagnees_1min"]


# ------------------------------------------------------------ réinitialisation

@pytest.mark.parametrize("nom", NOMS)
def test_recommencer_redonne_exactement_le_meme_deroule(nom):
    """« Recommencer » rejoue la même suite d'événements : le calcul est déterministe."""
    premier = D.deroule("3-8-14", nom)
    second = D.deroule("3-8-14", nom)
    assert premier == second


def test_rejouer_depuis_l_etat_initial_vide_la_baie_a_chaque_fois():
    baie, H = M.lire_instance("3-8-14")
    ev = D.deroule("3-8-14", "faisceau")
    for _ in range(3):
        assert rejouer(baie, H, ev) == 12      # toujours 12 remaniements, baie vide à la fin
    assert baie == M.lire_instance("3-8-14")[0]
