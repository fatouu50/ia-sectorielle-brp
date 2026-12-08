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

Ce que le script produit dans le dossier de sortie :
    gain_temps_grue.csv / .png      gain total par méthode (toujours)
    gain_par_classe.csv / .png      gain selon la taille du parc (si les noms
                                    d'instances sont du type N-W-k)
    compromis_calcul_grue.csv / .png  temps de calcul contre minutes de grue
                                    gagnées (si la colonne temps_calcul_s existe)

Utilisation :
    python temps_grue.py resultats.csv dossier_de_sortie [note]

IMPORTANT : la durée d'un mouvement de grue n'est pas connue avec certitude.
Les valeurs de DUREES_MIN sont des HYPOTHÈSES, à annoncer comme telles.
"""
import re
import sys
from pathlib import Path

import matplotlib
import matplotlib.ticker
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

DUREES_MIN = (1, 2, 3)   # hypothèses : minutes par mouvement de grue
DUREE_CENTRALE = 2       # hypothèse centrale, utilisée pour la barre du graphique
METHODE_REF = "naive"    # méthode de comparaison
ROUGE = "#c8203c"        # couleur principale du projet (rouge)
VIOLET = "#6d3fb8"       # couleur secondaire (violet)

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
    bleu, encre, gris = ROUGE, "#191919", "#666666"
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


def lire_classe(nom_instance):
    """'5-6-12' -> '5-6' (N niveaux au départ, W piles). Autre nom -> None."""
    m = re.fullmatch(r"(\d+)-(\d+)-\d+", str(nom_instance).strip())
    return f"{m.group(1)}-{m.group(2)}" if m else None


def ajouter_classe(df):
    """Ajoute les colonnes classe, niveaux, piles. Lève une erreur si aucun nom n'est de la forme N-W-k."""
    df = df.copy()
    df["classe"] = df["instance"].map(lire_classe)
    if df["classe"].isna().all():
        raise ValueError("Aucun nom d'instance de la forme N-W-k : analyse par classe impossible")
    df = df.dropna(subset=["classe"])
    df["niveaux"] = df["classe"].str.split("-").str[0].astype(int)
    df["piles"] = df["classe"].str.split("-").str[1].astype(int)
    return df


def _ordre_classes(classes):
    """Classes triées par taille du parc (niveaux x piles), puis par nom."""
    def cle(c):
        n, w = map(int, c.split("-"))
        return (n * w, n, w)
    return sorted(classes, key=cle)


def tableau_par_classe(df, methode_ref=METHODE_REF, duree=DUREE_CENTRALE):
    """Une ligne par (classe, méthode) : remaniements, gain contre la référence, minutes de grue."""
    df = ajouter_classe(df)
    g = df.groupby(["classe", "methode"]).agg(
        instances=("instance", "nunique"),
        remaniements=("remaniements", "sum"),
    ).reset_index()
    ref = g[g["methode"] == methode_ref].set_index("classe")["remaniements"]
    g["remaniements_par_instance"] = (g["remaniements"] / g["instances"]).round(2)
    g["evites_vs_ref"] = g["classe"].map(ref) - g["remaniements"]
    g["reduction_pct"] = (g["evites_vs_ref"] / g["classe"].map(ref) * 100).round(1)
    g[f"minutes_gagnees_{duree}min"] = g["evites_vs_ref"] * duree
    ordre = {c: i for i, c in enumerate(_ordre_classes(g["classe"].unique()))}
    g["_o"] = g["classe"].map(ordre)
    return g.sort_values(["_o", "remaniements"], ascending=[True, False]).drop(columns="_o").reset_index(drop=True)


def tableau_compromis(df, methode_ref=METHODE_REF, duree=DUREE_CENTRALE):
    """Par méthode : temps de calcul total contre minutes de grue gagnées.

    Le temps de calcul est en secondes (mesuré par les autres), les minutes de
    grue sont celles de l'hypothèse `duree`. Le rapport est le nombre de secondes
    de calcul payées pour chaque minute de grue gagnée.
    """
    if "temps_calcul_s" not in df.columns:
        raise ValueError("Colonne temps_calcul_s absente : compromis impossible")
    total = df.groupby("methode").agg(
        remaniements=("remaniements", "sum"),
        temps_calcul_s=("temps_calcul_s", "sum"),
    )
    ref = total.loc[methode_ref]
    tab = total.copy()
    tab["evites_vs_ref"] = ref["remaniements"] - tab["remaniements"]
    tab["minutes_gagnees"] = tab["evites_vs_ref"] * duree
    gagne = tab["minutes_gagnees"].where(tab["minutes_gagnees"] > 0)
    tab["secondes_calcul_par_minute_gagnee"] = (tab["temps_calcul_s"] / gagne).round(4)
    tab["temps_calcul_s"] = tab["temps_calcul_s"].round(3)
    return tab.sort_values("temps_calcul_s")


def compromis_entre_methodes(tab_compromis, rapide, precise):
    """Ce que coûte de passer de la méthode `rapide` à la méthode `precise`.

    Retourne un dict : minutes de grue en plus, secondes de calcul en plus.
    """
    a, b = tab_compromis.loc[rapide], tab_compromis.loc[precise]
    return {
        "minutes_en_plus": float(b["minutes_gagnees"] - a["minutes_gagnees"]),
        "secondes_en_plus": round(float(b["temps_calcul_s"] - a["temps_calcul_s"]), 3),
    }


def _style_axes(ax, gris):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#cccccc")
    ax.tick_params(axis="y", colors=gris, length=0)
    ax.tick_params(axis="x", length=0)
    ax.yaxis.grid(True, color="#eeeeee", linewidth=1)
    ax.set_axisbelow(True)


def tracer_par_classe(par_classe, chemin_png, note_source=""):
    """Barres groupées : % de remaniements évités selon la taille du parc."""
    encre, gris = "#191919", "#666666"
    couleurs = [VIOLET, ROUGE]   # 2 méthodes max ; la meilleure (moins de remaniements) en rouge
    t = par_classe[par_classe["methode"] != METHODE_REF]
    classes = _ordre_classes(t["classe"].unique())
    methodes = sorted(t["methode"].unique(), key=lambda m: t[t["methode"] == m]["remaniements"].sum(), reverse=True)
    if len(methodes) > len(couleurs):
        methodes = methodes[-len(couleurs):]   # triées de la pire à la meilleure : on garde les 2 meilleures (moins de remaniements)

    fig, ax = plt.subplots(figsize=(9, 4.8))
    fig.patch.set_facecolor("white")
    largeur = 0.36
    for j, m in enumerate(methodes):
        sous = t[t["methode"] == m].set_index("classe")
        xs = [i + (j - (len(methodes) - 1) / 2) * (largeur + 0.04) for i in range(len(classes))]
        vals = [sous.loc[c, "reduction_pct"] for c in classes]
        ax.bar(xs, vals, width=largeur, color=couleurs[j], label=m)
        for x, v in zip(xs, vals):
            ax.text(x, v + 1, f"{v:.0f}%", ha="center", va="bottom", fontsize=9, color=encre)
    ax.set_xticks(range(len(classes)))
    ax.set_xticklabels([c.replace("-", " niv. x ") + " piles" for c in classes], fontsize=10, color=encre)
    ax.set_ylabel("Remaniements évités (%)", fontsize=10, color=gris)
    ax.set_ylim(0, min(100, t["reduction_pct"].max() * 1.35))
    _style_axes(ax, gris)
    ax.legend(frameon=False, fontsize=10, loc="upper left", ncol=len(methodes))
    fig.text(0.01, 0.96, "Remaniements évités selon la taille du parc",
             ha="left", va="top", fontsize=13, color=encre, fontweight="bold")
    fig.text(0.01, 0.895, f"Part des remaniements évités par rapport à la règle {METHODE_REF}, par taille de parc. {note_source}",
             ha="left", va="top", fontsize=9, color=gris)
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    fig.savefig(chemin_png, dpi=200)
    plt.close(fig)


def tracer_compromis(tab, chemin_png, note_source=""):
    """Points : une méthode = un point (temps de calcul en abscisse, minutes de grue gagnées en ordonnée)."""
    bleu, encre, gris = ROUGE, "#191919", "#666666"
    fig, ax = plt.subplots(figsize=(8, 4.8))
    fig.patch.set_facecolor("white")
    ax.scatter(tab["temps_calcul_s"], tab["minutes_gagnees"], s=90, color=bleu,
               edgecolor="white", linewidth=2, zorder=3)
    for m, r in tab.iterrows():
        # randomisation et pilote sont proches : l'un est écrit à gauche-dessous, l'autre à droite-dessus
        dx, dy, ha = {"randomisation": (-10, -16, "right"), "pilote": (10, 6, "left")}.get(m, (8, 8, "left"))
        ax.annotate(m, (r["temps_calcul_s"], r["minutes_gagnees"]), textcoords="offset points",
                    xytext=(dx, dy), ha=ha, fontsize=11, color=encre)
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g} s".replace(".", ",")))
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlabel("Temps de calcul total (secondes, échelle logarithmique)", fontsize=10, color=gris)
    ax.set_ylabel("Minutes de grue gagnées", fontsize=10, color=gris)
    ymax = max(tab["minutes_gagnees"].max(), 1)
    ax.set_ylim(min(0, tab["minutes_gagnees"].min() * 1.1), ymax * 1.18)
    _style_axes(ax, gris)
    ax.xaxis.grid(True, color="#eeeeee", linewidth=1)
    fig.text(0.01, 0.96, "Temps de calcul contre minutes de grue gagnées",
             ha="left", va="top", fontsize=13, color=encre, fontweight="bold")
    fig.text(0.01, 0.895,
             f"Minutes gagnées contre la règle {METHODE_REF}, à {DUREE_CENTRALE} min par mouvement (hypothèse). {note_source}",
             ha="left", va="top", fontsize=9, color=gris)
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    fig.savefig(chemin_png, dpi=200)
    plt.close(fig)


def main(csv, sortie, note_source=""):
    sortie = Path(sortie)
    sortie.mkdir(parents=True, exist_ok=True)
    df = lire_resultats(csv)
    tab = tableau_gain(df)
    tab.to_csv(sortie / "gain_temps_grue.csv")
    tracer(tab, sortie / "gain_temps_grue.png", note_source)
    # analyses en plus : seulement si le fichier le permet
    try:
        par_classe = tableau_par_classe(df)
        par_classe.to_csv(sortie / "gain_par_classe.csv", index=False)
        tracer_par_classe(par_classe, sortie / "gain_par_classe.png", note_source)
    except ValueError as e:
        print(f"[info] analyse par classe ignorée : {e}")
    if "temps_calcul_s" in df.columns:
        comp = tableau_compromis(df)
        comp.to_csv(sortie / "compromis_calcul_grue.csv")
        tracer_compromis(comp, sortie / "compromis_calcul_grue.png", note_source)
    return tab


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("Utilisation : python temps_grue.py resultats.csv dossier_de_sortie [note]")
    note = sys.argv[3] if len(sys.argv) > 3 else ""
    print(main(sys.argv[1], sys.argv[2], note).to_string())
