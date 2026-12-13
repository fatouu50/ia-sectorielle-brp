"""Audit de l'onglet Résultats : les tableaux de results/ sont-ils cohérents entre eux
et avec un recalcul fait à partir des instances de data/ ?

Les calculs rapides (règle naïve, min-max, borne inférieure) sont refaits sur les 240
instances. Pilote, randomisation et faisceau sont contrôlés sur quelques instances
(les recalculer toutes prend plusieurs minutes).
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))

import methodes_avancees as M  # noqa: E402

RES = RACINE / "results"
CLASSES = ["5-8", "5-10", "6-6", "6-10", "10-6", "10-10"]
METHODES = ["naive", "minmax", "randomisation", "pilote", "faisceau"]


@pytest.fixture(scope="module")
def finaux():
    df = pd.read_csv(RES / "resultats_finaux.csv")
    df["classe"] = df["instance"].str.rsplit("-", n=1).str[0]
    return df


@pytest.fixture(scope="module")
def reference():
    ref = {}
    for c in CLASSES:
        d = pd.read_csv(RACINE / "data" / "reference" / f"raw-{c}.csv")
        for _, r in d.iterrows():
            ref[f"{c}-{int(r['InstNr'])}"] = int(r["min(moves)"])
    return ref


def test_240_instances_5_methodes(finaux):
    assert finaux["instance"].nunique() == 240
    assert len(finaux) == 240 * 5
    assert sorted(finaux["methode"].unique()) == sorted(METHODES)
    assert (finaux.groupby("methode").size() == 240).all()
    assert finaux.groupby("classe")["instance"].nunique().to_dict() == {c: 40 for c in CLASSES}
    assert not finaux.duplicated(["instance", "methode"]).any()
    assert finaux[["remaniements", "temps_calcul_s"]].notna().all().all()


def test_les_instances_sont_celles_choisies(finaux):
    choisies = pd.read_csv(RES / "instances_choisies.csv")
    assert set(choisies["instance"]) == set(finaux["instance"])
    for _, r in choisies.iterrows():
        baie, _ = M.lire_instance(r["instance"])
        assert sum(len(p) for p in baie) == r["conteneurs"]


def test_naive_et_minmax_recalcules_sur_les_240(finaux):
    """Recalcul complet (rapide) : le CSV doit donner exactement les mêmes nombres."""
    att = finaux.set_index(["instance", "methode"])["remaniements"]
    for nom in sorted(finaux["instance"].unique()):
        baie, H = M.lire_instance(nom)
        assert M.resoudre(baie, H, M.choisir_pile_naive) == att[(nom, "naive")], nom
        assert M.resoudre(baie, H, M.choisir_pile_minmax) == att[(nom, "minmax")], nom


@pytest.mark.parametrize("nom", ["5-8-1", "6-6-7", "6-10-3", "10-6-2", "10-10-1"])
def test_pilote_randomisation_faisceau_recalcules_sur_un_echantillon(finaux, nom):
    att = finaux.set_index(["instance", "methode"])["remaniements"]
    baie, H = M.lire_instance(nom)
    assert M.pilote([list(p) for p in baie], H) == att[(nom, "pilote")]
    assert M.faisceau([list(p) for p in baie], H) == att[(nom, "faisceau")]
    if baie and len(baie) * len(baie[0]) <= 60:  # randomisation = 200 essais : on évite le plus gros
        assert M.randomisation([list(p) for p in baie], H) == att[(nom, "randomisation")]


def test_borne_inferieure_jamais_depassee(finaux, reference):
    """Chaque méthode fait au moins la borne ; la référence de Caserta aussi."""
    for nom, sous in finaux.groupby("instance"):
        baie, _ = M.lire_instance(nom)
        borne = M.borne_inferieure(baie)
        assert sous["remaniements"].min() >= borne, nom
        assert reference[nom] >= borne, f"référence sous la borne pour {nom}"


def test_comparaison_reference_recalculee(finaux, reference):
    comp = pd.read_csv(RES / "comparaison_reference.csv").set_index("classe")
    assert list(comp.index) == CLASSES
    for c in CLASSES:
        noms = sorted(finaux.loc[finaux["classe"] == c, "instance"].unique())
        borne = sum(M.borne_inferieure(M.lire_instance(n)[0]) for n in noms)
        ref = sum(reference[n] for n in noms)
        assert comp.loc[c, "borne_inf"] == borne
        assert comp.loc[c, "reference"] == ref
        for m in METHODES:
            tot = int(finaux[(finaux["classe"] == c) & (finaux["methode"] == m)]["remaniements"].sum())
            assert comp.loc[c, m] == tot, (c, m)
            assert comp.loc[c, f"ecart_{m}_%"] == pytest.approx(round((tot / ref - 1) * 100, 1), abs=0.051), (c, m)
        assert comp.loc[c, "ecart_borne_inf_%"] == pytest.approx(round((borne / ref - 1) * 100, 1), abs=0.051)


def test_gain_temps_de_grue_recalcule(finaux):
    gain = pd.read_csv(RES / "gain_temps_grue" / "gain_temps_grue.csv").set_index("methode")
    tot = finaux.groupby("methode")["remaniements"].sum()
    naive = tot["naive"]
    for m in METHODES:
        assert gain.loc[m, "remaniements"] == tot[m]
        assert gain.loc[m, "evites_vs_ref"] == naive - tot[m]
        assert gain.loc[m, "reduction_pct"] == pytest.approx(round((naive - tot[m]) / naive * 100, 1), abs=0.051)
        for d in (1, 2, 3):  # minutes gagnées = remaniements évités × durée d'un mouvement
            assert gain.loc[m, f"minutes_gagnees_{d}min"] == (naive - tot[m]) * d
        t = finaux.loc[finaux["methode"] == m, "temps_calcul_s"].sum()
        assert gain.loc[m, "temps_calcul_s"] == pytest.approx(t, abs=0.01)


def test_gain_par_classe_recalcule(finaux):
    g = pd.read_csv(RES / "gain_temps_grue" / "gain_par_classe.csv")
    assert set(g["classe"]) == set(CLASSES)
    for _, r in g.iterrows():
        sous = finaux[(finaux["classe"] == r["classe"]) & (finaux["methode"] == r["methode"])]
        naive = finaux[(finaux["classe"] == r["classe"]) & (finaux["methode"] == "naive")]["remaniements"].sum()
        assert r["instances"] == 40
        assert r["remaniements"] == sous["remaniements"].sum()
        assert r["evites_vs_ref"] == naive - r["remaniements"]
        assert r["minutes_gagnees_2min"] == 2 * (naive - r["remaniements"])


def test_largeur_du_faisceau_coherente(finaux):
    larg = pd.read_csv(RES / "faisceau_largeur.csv")
    assert sorted(larg["k"].unique()) == [10, 30]
    assert larg.groupby(["classe", "k"]).size().to_dict() == {
        ("10-10", 10): 10, ("10-10", 30): 10, ("10-6", 10): 10, ("10-6", 30): 10}
    att = finaux[finaux["methode"] == "faisceau"].set_index("instance")["remaniements"]
    k10 = larg[larg["k"] == 10]
    for _, r in k10.iterrows():  # le faisceau k = 10 de cet essai = celui des 240 instances
        assert r["remaniements"] == att[r["instance"]], r["instance"]


def test_phrases_ecrites_en_dur_dans_l_application(finaux):
    """L'application affiche « 139 % à 220 % » et « environ 3 fois plus de temps » : vrai ?"""
    comp = pd.read_csv(RES / "comparaison_reference.csv")
    assert round(comp["ecart_naive_%"].min()) == 139 and round(comp["ecart_naive_%"].max()) == 220
    larg = pd.read_csv(RES / "faisceau_largeur.csv")
    t = larg.groupby("k")["temps_calcul_s"].sum()
    assert 2.5 <= t[30] / t[10] <= 3.5
