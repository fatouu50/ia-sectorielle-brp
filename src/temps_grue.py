"""Partie 6 - Gain en temps de grue.

Ce que fait ce fichier :
    lit un tableau de résultats (nombre de remaniements par méthode),
    puis calcule combien de remaniements et de minutes de grue chaque méthode
    fait gagner par rapport à la règle naïve.

Format du tableau de résultats (fichier CSV) - c'est le "contrat" avec les autres :
    instance,methode,remaniements[,temps_calcul_s]
    3-8-14,naive,31
    3-8-14,minmax,12
    ...
    - une ligne par instance ET par méthode
    - toutes les méthodes doivent avoir les MÊMES instances
    - temps_calcul_s est facultatif (en secondes)

Utilisation :
    python temps_grue.py resultats.csv dossier_de_sortie

IMPORTANT : la durée d'un mouvement de grue n'est pas connue avec certitude.
Les valeurs de DUREES_MIN sont des HYPOTHÈSES, à annoncer comme telles.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

DUREES_MIN = (1, 2, 3)   # hypothèses : minutes par mouvement de grue
DUREE_CENTRALE = 2       # hypothèse centrale, utilisée pour la barre du graphique
METHODE_REF = "naive"    # méthode de comparaison

COLONNES = {"instance", "methode", "remaniements"}


def lire_resultats(chemin):
    """Lit le CSV et vérifie qu'il est utilisable."""
    df = pd.read_csv(chemin)
    manquantes = COLONNES - set(df.columns)
    if manquantes:
        raise ValueError(f"Colonnes manquantes dans {chemin} : {sorted(manquantes)}")
    if METHODE_REF not in set(df["methode"]):
        raise ValueError(f"La méthode de référence '{METHODE_REF}' est absente du fichier")
    # toutes les méthodes doivent avoir exactement les mêmes instances
    instances = df.groupby("methode")["instance"].apply(frozenset)
    if instances.nunique() != 1:
        raise ValueError("Les méthodes n'ont pas toutes les mêmes instances : comparaison impossible")
    if df.duplicated(["instance", "methode"]).any():
        raise ValueError("Une même instance apparaît deux fois pour une méthode")
    return df


def tableau_gain(df, methode_ref=METHODE_REF, durees=DUREES_MIN):
    """Un tableau avec une ligne par méthode : remaniements, gain, minutes de grue."""
    total = df.groupby("methode")["remaniements"].sum()
    ref = total[methode_ref]
    tab = pd.DataFrame({"remaniements": total})
    tab["evites_vs_ref"] = ref - tab["remaniements"]
    tab["reduction_pct"] = (tab["evites_vs_ref"] / ref * 100).round(1)
    for d in durees:
        tab[f"minutes_gagnees_{d}min"] = tab["evites_vs_ref"] * d
    if "temps_calcul_s" in df.columns:
        tab["temps_calcul_s"] = df.groupby("methode")["temps_calcul_s"].sum().round(2)
    return tab.sort_values("remaniements", ascending=False)


def tracer(tab, chemin_png, note_source=""):
    """Barres : minutes gagnées (hypothèse centrale), trait : de la durée min à la durée max."""
    bleu, encre, gris = "#257de0", "#191919", "#666666"
    t = tab.drop(index=METHODE_REF)
    c = f"minutes_gagnees_{DUREE_CENTRALE}min"
    bas = t[f"minutes_gagnees_{min(DUREES_MIN)}min"]
    haut = t[f"minutes_gagnees_{max(DUREES_MIN)}min"]
    t = t.sort_values(c)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    fig.patch.set_facecolor("white")
    x = range(len(t))
    ax.bar(x, t[c], width=0.5, color=bleu)
    ax.vlines(x, bas[t.index], haut[t.index], color=encre, linewidth=1.5)
    for i, (m, v) in enumerate(t[c].items()):
        ax.text(i, haut[m] + 0.02 * haut.max(), f"{int(v)} min", ha="center",
                va="bottom", fontsize=11, color=encre)
    ax.set_xticks(list(x))
    ax.set_xticklabels(t.index, fontsize=11, color=encre)
    ax.set_ylabel("Minutes de grue gagnées", fontsize=10, color=gris)
    ax.set_ylim(0, haut.max() * 1.15)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#cccccc")
    ax.tick_params(axis="y", colors=gris, length=0)
    ax.tick_params(axis="x", length=0)
    ax.yaxis.grid(True, color="#eeeeee", linewidth=1)
    ax.set_axisbelow(True)

    mini, maxi = int(t[c].min()), int(t[c].max())
    gain = f"{mini}" if mini == maxi else f"{mini} à {maxi}"
    fig.text(0.01, 0.96, f"Par rapport à la règle {METHODE_REF}, on évite {gain} minutes de grue",
             ha="left", va="top", fontsize=13, color=encre, fontweight="bold")
    fig.text(0.01, 0.895,
             f"Barre : {DUREE_CENTRALE} min par mouvement (hypothèse). "
             f"Trait : de {min(DUREES_MIN)} à {max(DUREES_MIN)} min. {note_source}",
             ha="left", va="top", fontsize=9, color=gris)
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    fig.savefig(chemin_png, dpi=200)
    plt.close(fig)


def main(csv, sortie, note_source=""):
    sortie = Path(sortie)
    sortie.mkdir(parents=True, exist_ok=True)
    tab = tableau_gain(lire_resultats(csv))
    tab.to_csv(sortie / "gain_temps_grue.csv")
    tracer(tab, sortie / "gain_temps_grue.png", note_source)
    return tab


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("Utilisation : python temps_grue.py resultats.csv dossier_de_sortie [note]")
    note = sys.argv[3] if len(sys.argv) > 3 else ""
    print(main(sys.argv[1], sys.argv[2], note).to_string())
