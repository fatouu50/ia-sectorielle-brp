"""Test de Wilcoxon apparié entre les méthodes, sur les mêmes instances.

Usage : python src/wilcoxon.py [results/resultats_finaux.csv]
"""
import sys
from pathlib import Path

import pandas as pd
from scipy.stats import wilcoxon

CSV_PAR_DEFAUT = Path(__file__).resolve().parents[1] / "results" / "resultats_finaux.csv"

# (méthode de départ, méthode censée faire mieux)
COMPARAISONS = [
    ("minmax", "randomisation"),
    ("randomisation", "pilote"),
    ("pilote", "faisceau"),
    ("minmax", "faisceau"),
]


def comparer(chemin=CSV_PAR_DEFAUT):
    """Renvoie une ligne par comparaison : gain moyen, instances mieux/égales/moins bien, p."""
    table = pd.read_csv(chemin).pivot(index="instance", columns="methode",
                                      values="remaniements")
    lignes = []
    for avant, apres in COMPARAISONS:
        paire = table[[avant, apres]].dropna()
        gain = paire[avant] - paire[apres]  # positif : la seconde méthode fait mieux
        lignes.append({
            "comparaison": f"{avant} -> {apres}",
            "instances": len(gain),
            "gain_moyen": gain.mean(),
            "mieux": int((gain > 0).sum()),
            "egal": int((gain == 0).sum()),
            "moins_bien": int((gain < 0).sum()),
            "p": wilcoxon(paire[avant], paire[apres]).pvalue,
        })
    return pd.DataFrame(lignes)


if __name__ == "__main__":
    resultats = comparer(sys.argv[1] if len(sys.argv) > 1 else CSV_PAR_DEFAUT)
    print(resultats.to_string(index=False, formatters={
        "gain_moyen": "{:.2f}".format,
        "p": "{:.1e}".format,
    }))
