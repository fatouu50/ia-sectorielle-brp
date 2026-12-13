"""Audit de l'application Streamlit avec le mode test de Streamlit (sans navigateur).

On vérifie que les chiffres affichés sont ceux des algorithmes Python, qu'un
changement de méthode ou de durée met bien à jour la page, et que l'onglet
Résultats s'affiche sans erreur. L'animation (JavaScript) n'est PAS testée ici.
"""
import json
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))

import methodes_avancees as M  # noqa: E402

APP = str(RACINE / "app" / "app_brp.py")


def lancer():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    return at


def groupe(at, debut):
    """Le contrôle segmenté dont le libellé commence par `debut`."""
    return next(g for g in at.get("button_group") if g.proto.label.startswith(debut))


def cartes(at):
    """{nom de la carte : valeur affichée} lues dans le HTML de la page."""
    html = " ".join(m.value for m in at.markdown)
    return dict(re.findall(r'kpi-nom">([^<]+)</div></div><div class="kpi-val">([^<]+)</div>', html))


def pastilles(at):
    html = " ".join(m.value for m in at.markdown)
    return re.findall(r'class="pastille[^"]*">([^<]+)<', html)


def donnees_animation(at):
    """Les données envoyées à la page animée (le JSON inséré dans l'iframe)."""
    page = next(e.proto.srcdoc for e in at.get("iframe") if getattr(e.proto, "srcdoc", ""))
    debut = page.index('"nom"') - 1
    return json.JSONDecoder().raw_decode(page[debut:])[0]


def test_valeurs_par_defaut_sur_la_baie_du_tp():
    at = lancer()
    c = cartes(at)
    assert c["Règle naïve"] == "30" and c["Faisceau"] == "12"
    assert c["Borne inférieure"] == "9" and c["Référence Caserta"] == "12"
    baie, H = M.lire_instance("3-8-14")
    assert int(c["Borne inférieure"]) == M.borne_inferieure(baie)
    assert int(c["Faisceau"]) == M.faisceau(baie, H)
    assert int(c["Règle naïve"]) == M.resoudre(baie, H, M.choisir_pile_naive)


def test_les_donnees_de_l_animation_sont_celles_de_python():
    at = lancer()
    d = donnees_animation(at)
    assert d["nom"] == "3-8-14" and d["borne"] == 9 and d["ref"] == 12 and d["duree"] == 2
    assert sum(1 for e in d["evA"] if e["t"] == "m") == 30
    assert sum(1 for e in d["evB"] if e["t"] == "m") == 12
    assert d["evA"] != d["evB"], "les deux grues doivent avoir leur propre séquence"
    assert sum(1 for e in d["evA"] if e["t"] == "x") == sum(1 for e in d["evB"] if e["t"] == "x") == 24


@pytest.mark.parametrize("methode,attendu", [("pilote", None), ("minmax", None), ("faisceau", 12)])
def test_changer_de_methode_met_a_jour_la_page(methode, attendu):
    at = lancer()
    groupe(at, "Comparer").set_value(methode).run()
    assert not at.exception
    baie, H = M.lire_instance("3-8-14")
    voulu = {"pilote": M.pilote(baie, H),
             "minmax": M.resoudre(baie, H, M.choisir_pile_minmax),
             "faisceau": M.faisceau(baie, H)}[methode]
    if attendu:
        assert voulu == attendu
    c = cartes(at)
    assert c["Règle naïve"] == "30"
    noms = list(c)
    assert int(c[noms[noms.index("Règle naïve") + 1]]) == voulu    # la carte juste après la naïve
    d = donnees_animation(at)
    assert d["methode"] == methode
    assert sum(1 for e in d["evB"] if e["t"] == "m") == voulu


@pytest.mark.parametrize("duree", [1, 2, 3])
def test_changer_la_duree_change_les_minutes_pas_les_remaniements(duree):
    at = lancer()
    groupe(at, "Durée").set_value(duree).run()
    assert not at.exception
    assert cartes(at)["Faisceau"] == "12"
    assert any(f"−18 (−{18 * duree} min de grue)" in p for p in pastilles(at))
    assert donnees_animation(at)["duree"] == duree


def test_changer_de_baie_puis_revenir():
    at = lancer()
    at.selectbox[0].select("5-4-1").run()
    assert not at.exception
    autre = cartes(at)
    assert donnees_animation(at)["nom"] == "5-4-1"
    baie, H = M.lire_instance("5-4-1")
    assert int(autre["Borne inférieure"]) == M.borne_inferieure(baie)
    at.selectbox[0].select("3-8-14").run()
    assert cartes(at)["Règle naïve"] == "30" and cartes(at)["Faisceau"] == "12"


def test_onglet_resultats_sans_erreur_et_sans_export():
    at = lancer()
    assert not at.exception
    assert len(at.dataframe) >= 4      # totaux, référence, gain en temps de grue, largeur du faisceau
    # Aucun bouton de téléchargement (export PDF ou CSV) : il n'existe pas dans l'application.
    assert not at.get("download_button")


def test_tableaux_de_l_onglet_resultats_egaux_aux_csv():
    import pandas as pd
    res = pd.read_csv(RACINE / "results" / "resultats_finaux.csv")
    comp = pd.read_csv(RACINE / "results" / "comparaison_reference.csv")
    at = lancer()
    t1, t2, t3, t4 = (d.value for d in at.dataframe)
    # 1. Totaux par méthode et pourcentage de remaniements évités
    tot = res.groupby("methode")["remaniements"].sum()
    ordre = ["naive", "minmax", "randomisation", "pilote", "faisceau"]
    assert list(t1["Remaniements (total)"]) == [int(tot[m]) for m in ordre]
    evites = [round((1 - tot[m] / tot["naive"]) * 100, 1) for m in ordre]
    assert list(t1["Remaniements évités vs naïve (%)"]) == pytest.approx(evites)
    # 2. Borne inférieure, référence de Caserta et méthodes, classe par classe
    assert list(t2["Borne inférieure"]) == list(comp["borne_inf"])
    assert list(t2["Référence Caserta"]) == list(comp["reference"])
    assert list(t2["Faisceau"]) == list(comp["faisceau"]) and list(t2["Règle naïve"]) == list(comp["naive"])
    # 3. Minutes de grue selon 1, 2 et 3 minutes par mouvement
    evit = [int(tot["naive"] - tot[m]) for m in ordre[1:]]
    assert list(t3["Remaniements évités"]) == evit
    for d in (1, 2, 3):
        assert list(t3[f"Minutes gagnées ({d} min/mouvement)"]) == [e * d for e in evit]
    # 4. Largeur du faisceau : les sommes viennent de faisceau_largeur.csv
    larg = pd.read_csv(RACINE / "results" / "faisceau_largeur.csv")
    somme = larg.groupby(["classe", "k"])["remaniements"].sum()
    for _, r in t4.iterrows():
        assert r["Remaniements (10 instances)"] == somme[(r["Classe"], int(r["Largeur"].split("=")[1]))]
