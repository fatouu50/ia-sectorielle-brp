"""Tests de src/temps_grue.py (lancer : pytest)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import temps_grue as tg  # noqa: E402


def petit_df():
    """2 classes (3-8 et 5-6), 2 instances chacune, 3 méthodes, valeurs faciles à vérifier."""
    lignes = []
    donnees = {
        "3-8-1": (10, 6, 5), "3-8-2": (20, 10, 10),
        "5-6-1": (40, 20, 16), "5-6-2": (30, 20, 14),
    }
    temps = {"naive": 0.001, "minmax": 0.002, "pilote": 1.0}
    for inst, (n, m, p) in donnees.items():
        for meth, rem in zip(("naive", "minmax", "pilote"), (n, m, p)):
            lignes.append({"instance": inst, "methode": meth, "remaniements": rem,
                           "temps_calcul_s": temps[meth]})
    return pd.DataFrame(lignes)


def test_lire_classe():
    assert tg.lire_classe("5-6-12") == "5-6"
    assert tg.lire_classe("10-10-3") == "10-10"
    assert tg.lire_classe("TOTAL_TP4b_5_instances") is None


def test_tableau_gain_totaux():
    tab = tg.tableau_gain(petit_df())
    assert tab.loc["naive", "remaniements"] == 100
    assert tab.loc["minmax", "remaniements"] == 56
    assert tab.loc["minmax", "evites_vs_ref"] == 44
    assert tab.loc["minmax", "reduction_pct"] == 44.0
    assert tab.loc["minmax", "minutes_gagnees_2min"] == 88
    assert tab.loc["pilote", "evites_vs_ref"] == 55
    assert tab.loc["naive", "evites_vs_ref"] == 0


def test_par_classe():
    pc = tg.tableau_par_classe(petit_df())
    ligne = pc[(pc["classe"] == "3-8") & (pc["methode"] == "minmax")].iloc[0]
    assert ligne["remaniements"] == 16
    assert ligne["evites_vs_ref"] == 14          # 30 - 16
    assert ligne["reduction_pct"] == 46.7        # 14/30
    assert ligne["minutes_gagnees_2min"] == 28
    # la somme des classes redonne le total
    assert pc[pc["methode"] == "pilote"]["remaniements"].sum() == 45


def test_par_classe_ordre_par_taille_du_parc():
    pc = tg.tableau_par_classe(petit_df())
    assert list(pc["classe"].drop_duplicates()) == ["3-8", "5-6"]   # 24 cases puis 30


def test_par_classe_refuse_noms_inconnus():
    df = pd.DataFrame({"instance": ["a", "a"], "methode": ["naive", "minmax"], "remaniements": [5, 3]})
    with pytest.raises(ValueError):
        tg.tableau_par_classe(df)


def test_compromis():
    c = tg.tableau_compromis(petit_df())
    assert c.loc["pilote", "minutes_gagnees"] == 110
    assert c.loc["naive", "minutes_gagnees"] == 0
    assert pd.isna(c.loc["naive", "secondes_calcul_par_minute_gagnee"])   # pas de division par 0
    # 4 instances x 1 s = 4 s pour 110 min
    assert c.loc["pilote", "temps_calcul_s"] == 4.0
    assert c.loc["pilote", "secondes_calcul_par_minute_gagnee"] == pytest.approx(4 / 110, abs=1e-4)


def test_compromis_entre_methodes():
    c = tg.tableau_compromis(petit_df())
    r = tg.compromis_entre_methodes(c, "minmax", "pilote")
    assert r["minutes_en_plus"] == 22          # 110 - 88
    assert r["secondes_en_plus"] == pytest.approx(3.992, abs=1e-3)


def test_compromis_sans_temps_de_calcul():
    df = petit_df().drop(columns="temps_calcul_s")
    with pytest.raises(ValueError):
        tg.tableau_compromis(df)


def test_lire_resultats_erreurs(tmp_path):
    def ecrire(df, nom):
        chemin = tmp_path / nom
        df.to_csv(chemin, index=False)
        return chemin

    ok = petit_df()
    assert len(tg.lire_resultats(ecrire(ok, "ok.csv"))) == 12
    with pytest.raises(ValueError, match="Colonnes manquantes"):
        tg.lire_resultats(ecrire(ok.drop(columns="remaniements"), "a.csv"))
    with pytest.raises(ValueError, match="référence"):
        tg.lire_resultats(ecrire(ok[ok["methode"] != "naive"], "b.csv"))
    with pytest.raises(ValueError, match="mêmes instances"):
        tg.lire_resultats(ecrire(ok.drop(index=ok[(ok.methode == "minmax") & (ok.instance == "3-8-1")].index), "c.csv"))
    with pytest.raises(ValueError, match="deux fois"):
        tg.lire_resultats(ecrire(pd.concat([ok, ok.iloc[[0]]]), "d.csv"))


def test_main_produit_les_fichiers(tmp_path):
    csv = tmp_path / "r.csv"
    petit_df().to_csv(csv, index=False)
    tg.main(csv, tmp_path / "sortie")
    for nom in ("gain_temps_grue.csv", "gain_temps_grue.png", "gain_par_classe.csv",
                "gain_par_classe.png", "compromis_calcul_grue.csv", "compromis_calcul_grue.png"):
        assert (tmp_path / "sortie" / nom).stat().st_size > 0


def test_main_format_minimal_sans_classe_ni_temps(tmp_path):
    """Compatibilité avec la v1 : le CSV minimal marche toujours."""
    csv = tmp_path / "r.csv"
    pd.DataFrame({"instance": ["TOTAL"] * 2, "methode": ["naive", "minmax"],
                  "remaniements": [148, 68]}).to_csv(csv, index=False)
    tab = tg.main(csv, tmp_path / "s")
    assert tab.loc["minmax", "evites_vs_ref"] == 80
    assert (tmp_path / "s" / "gain_temps_grue.png").exists()
    assert not (tmp_path / "s" / "gain_par_classe.png").exists()
