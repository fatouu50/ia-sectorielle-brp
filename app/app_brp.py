"""Application de démonstration du projet BRP (Block Relocation Problem).

Lancement, depuis la racine du dépôt :
    streamlit run app/app_brp.py

Page « Démonstration » : Python (src/deroule.py) calcule les mouvements de la grue,
puis la page animée app/demo_anime.html les rejoue sans rien recalculer.
Page « Résultats » : tableaux et graphiques lus dans results/.
"""
import base64
import json
import re
import sys
import time
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))

import deroule as D  # noqa: E402
import methodes_avancees as M  # noqa: E402

DATA = RACINE / "data"
RESULTS = RACINE / "results"
PAGE_ANIMEE = Path(__file__).resolve().parent / "demo_anime.html"
FOND = Path(__file__).resolve().parent / "fond_parc.jpg"

# Photo de fond : licence vérifiée sur la page de la photo (voir aussi le README).
CREDIT_PHOTO = {
    "auteur": "Martin Magnemyr",
    "site": "Pexels",
    "lien": "https://www.pexels.com/photo/cranes-in-the-harbour-during-night-time-5221699/",
    "licence": "licence Pexels",
}
VOILE = "rgba(21, 13, 34, 0.75)"  # voile violet foncé posé sur la photo, pour la lisibilité
DEPOT = "https://github.com/fatouu50/ia-sectorielle-brp"

INSTANCE_TP = "3-8-14"
MAX_CONTENEURS = 100  # au-delà, l'animation est trop lourde pour le navigateur

NOMS = {
    "naive": "Règle naïve",
    "minmax": "Min-max",
    "randomisation": "Min-max randomisé",
    "pilote": "Pilote",
    "faisceau": "Faisceau",
}
ORDRE_METHODES = ["naive", "minmax", "randomisation", "pilote", "faisceau"]
COULEURS = {
    "Règle naïve": "#b3a3c6",
    "Min-max": "#9a6ce0",
    "Min-max randomisé": "#f4b24a",
    "Pilote": "#4cd08a",
    "Faisceau": "#C2185B",
}
ORDRE_CLASSES = ["6-6", "5-8", "5-10", "6-10", "10-6", "10-10"]

st.set_page_config(page_title="BRP – la grue du parc", layout="wide", initial_sidebar_state="collapsed")

# Mise en page : pas de barre latérale, marges réduites, polices de demo/index.html
# (une seule police, Inter, chargée depuis Google Fonts ; titres en gras).
STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarNav"] {display: none !important;}
[data-testid="stHeader"] {display: none !important;}
[data-testid="stMainBlockContainer"], .block-container {
    padding-top: 0.8rem !important; padding-bottom: 1rem !important;
    padding-left: 1rem !important; padding-right: 1rem !important; max-width: 100% !important;
}
html, body, .stApp, .stMarkdown, .stCaption, label, input, textarea, button, table,
[data-testid="stMetricLabel"], [data-testid="stMetricDelta"], [data-baseweb="select"],
[data-baseweb="tab"], [data-testid="stWidgetLabel"] {font-family: 'Inter', system-ui, sans-serif;}
h1, h2, h3, h4 {font-family: 'Inter', system-ui, sans-serif !important; font-weight: 700 !important;}
[data-testid="stMetricValue"] {font-size: 2.1rem;}
[data-testid="stMetricLabel"] p {white-space: normal !important; overflow: visible !important; text-overflow: clip !important;}
.titre-demo {font-family: 'Inter', system-ui, sans-serif; font-weight: 700; font-size: 1.45rem; margin: 0 0 .1rem;}
.st-key-entete_demo {max-width: 1328px; margin: 0 auto;}
/* Chiffres : grand nombre, « remaniements » en petit dessous, rien n'est coupé. */
.kpis {display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px 18px; margin: .3rem 0 .2rem;}
.kpi-nom {font-size: .9rem; font-weight: 600; color: #f3ecfa;}
.kpi-val {font-size: 2.7rem; font-weight: 800; line-height: 1.05; font-variant-numeric: tabular-nums;}
.kpi-unite {font-size: .75rem; color: #b3a3c6; margin-top: 1px;}
.pastille {display: inline-block; margin-top: 6px; padding: 3px 10px; border-radius: 12px;
    background: rgba(76, 208, 138, .18); color: #4cd08a; font-size: .8rem; font-weight: 600; white-space: normal;}
.pastille.mauvais {background: rgba(194, 24, 91, .22); color: #f3a6c4;}
/* Boutons collés « 1 min | 2 min | 3 min » : le choisi est rempli en violet du projet. */
[data-testid="stButtonGroup"] button[aria-checked="true"] {
    background: #4A1060 !important; border-color: #C2185B !important; color: #ffffff !important; font-weight: 700;}
[data-testid="stButtonGroup"] button[aria-checked="true"] * {color: #ffffff !important;}
/* Onglets : le nom du projet à côté. */
[role="tablist"]::before {content: "Projet BRP"; align-self: center; margin-right: 18px;
    font-weight: 700; color: #f3ecfa; padding: 2px 10px; border-radius: 6px; background: #4A1060;}
.intro-demo {color: #b3a3c6; font-size: .92rem; margin: 0 0 .4rem; max-width: 900px;}
</style>
"""
st.markdown(STYLE, unsafe_allow_html=True)


@st.cache_data
def fond_en_base64(chemin, date_modif):
    """La photo de fond encodée pour une URL data: (date_modif sert seulement au cache)."""
    return base64.b64encode(Path(chemin).read_bytes()).decode("ascii")


# Photo de fond de toute l'application, avec un voile violet foncé par-dessus.
# Les panneaux (parcs, menus, tableaux, graphiques) gardent un fond plein.
st.markdown(f"""
<style>
.stApp {{
    background-image: linear-gradient({VOILE}, {VOILE}),
        url("data:image/jpeg;base64,{fond_en_base64(str(FOND), FOND.stat().st_mtime)}");
    background-size: cover; background-position: center; background-attachment: fixed;
}}
/* Même color-scheme que la page animée : sinon le navigateur rend son cadre opaque. */
iframe, iframe[data-testid="stIFrame"] {{color-scheme: dark !important; background: transparent !important;}}
[data-testid="stVegaLiteChart"] {{background: #1f1530; border-radius: 12px; padding: 10px;}}
[data-testid="stDataFrame"] {{background: #150d22; border-radius: 8px;}}
</style>
""", unsafe_allow_html=True)

# Barre fixe en haut de la page.
st.markdown(f"""
<style>
.barre-haut {{
    position: fixed; top: 0; left: 0; right: 0; z-index: 999990;
    display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 4px 18px;
    padding: 10px 20px; background: #4A1060; border-bottom: 2px solid #C2185B;
    font-family: 'Inter', system-ui, sans-serif; font-size: 13.5px; color: #f3ecfa;
}}
.barre-haut .gauche {{font-weight: 700; font-size: 15px;}}
.barre-haut .centre {{color: #e3d3ee; text-align: center;}}
.barre-haut .droite {{text-align: right;}}
.barre-haut a {{color: #f3ecfa; font-size: 12px; margin-left: 12px; padding: 2px 8px;
    border: 1px solid #C2185B; border-radius: 6px; text-decoration: none; white-space: nowrap;}}
.barre-haut a:hover {{background: #C2185B;}}
[data-testid="stMainBlockContainer"], .block-container {{padding-top: 0.6rem !important;}}
[data-testid="stMetricDelta"], [data-testid="stMetricDelta"] div, [data-testid="stMetricDelta"] p {{white-space: normal !important; overflow: visible !important; text-overflow: clip !important; max-width: none !important; height: auto !important;}}
@media (max-width: 800px) {{
    .barre-haut {{grid-template-columns: 1fr 1fr; padding: 8px 12px;}}
    .barre-haut .gauche {{grid-column: 1 / 3;}}
    .barre-haut .centre {{text-align: left;}}
    [data-testid="stMainBlockContainer"], .block-container {{padding-top: 2rem !important;}}
}}
@media (max-width: 520px) {{
    [data-testid="stMainBlockContainer"], .block-container {{padding-top: 3.6rem !important;}}
}}
</style>
<div class="barre-haut">
  <div class="gauche">Problème de remaniement de conteneurs (BRP)</div>
  <div class="centre">Groupe 1 · M2 IAMD · Université de Djibouti</div>
  <div class="droite">Mako · Fatouma · Kadiga · Madina<a href="{DEPOT}" target="_blank">Dépôt GitHub</a></div>
</div>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------- données

@st.cache_data
def liste_instances():
    """Noms des instances de data/caserta (au plus MAX_CONTENEURS conteneurs), 3-8-14 en premier."""
    cles = []
    for f in (DATA / "caserta").glob("data*-*-*.dat"):
        m = re.fullmatch(r"data(\d+)-(\d+)-(\d+)\.dat", f.name)
        if m:
            niveaux, piles, numero = map(int, m.groups())
            if niveaux * piles <= MAX_CONTENEURS:
                cles.append((niveaux * piles, niveaux, piles, numero))
    cles.sort()
    noms = [f"{n}-{p}-{k}" for _, n, p, k in cles]
    noms.remove(INSTANCE_TP)
    return [INSTANCE_TP] + noms


@st.cache_data
def reference_caserta(instance):
    """Meilleur résultat publié par Caserta (colonne min(moves)), ou None s'il n'existe pas."""
    classe, numero = instance.rsplit("-", 1)
    chemin = DATA / "reference" / f"raw-{classe}.csv"
    if not chemin.exists():
        return None
    ref = pd.read_csv(chemin)
    ligne = ref[ref["InstNr"] == int(numero)]
    return None if ligne.empty else int(ligne["min(moves)"].iloc[0])


@st.cache_data(show_spinner=False)
def calculer_deroule(instance, methode):
    """Événements calculés par src/deroule.py (gardés en cache) et temps de calcul."""
    debut = time.time()
    ev = D.deroule(instance, methode)
    return ev, time.time() - debut


def pour_la_page(ev):
    """Format attendu par la page animée : {t:'m', i, j, c} ou {t:'x', i, c}."""
    sortie = []
    for e in ev:
        if e[0] == "deplacer":
            sortie.append({"t": "m", "c": e[1], "i": e[2], "j": e[3]})
        else:
            sortie.append({"t": "x", "c": e[1], "i": e[2]})
    return sortie


def libelle(instance):
    niveaux, piles, _ = map(int, instance.split("-"))
    texte = f"{instance} · {niveaux * piles} conteneurs"
    return texte + " (la baie du TP)" if instance == INSTANCE_TP else texte


@st.cache_data
def lire_csv(nom):
    return pd.read_csv(RESULTS / nom)


# ---------------------------------------------------------------- page Démonstration

def carte_chiffre(nom, valeur, pastille=None, bon=True, aide=None):
    """Une carte : nom de la méthode, grand chiffre, « remaniements » en petit, pastille du gain."""
    titre = f' title="{aide}"' if aide else ""
    marque = " ⓘ" if aide else ""
    pastille_html = ""
    if pastille:
        pastille_html = f'<div class="pastille{"" if bon else " mauvais"}">{pastille}</div>'
    return (f'<div class="kpi"><div class="kpi-nom"{titre}>{nom}{marque}</div>'
            f'<div class="kpi-val">{valeur}</div><div class="kpi-unite">remaniements</div>'
            f'{pastille_html}</div>')


def page_demonstration():
    # Haut de page centré sur la même largeur que la page animée (comme demo/index.html).
    with st.container(key="entete_demo"):
        st.markdown(
            '<p class="titre-demo">La grue du parc, en direct</p>'
            "<p class='intro-demo'>Un camion vient chercher les conteneurs dans l'ordre : le 1, puis le 2, "
            "et ainsi de suite. Quand un conteneur est coincé sous un autre, la grue doit le déplacer : "
            "c'est un <b>remaniement</b>. Notre code Python calcule les mouvements de la règle naïve et de "
            "la méthode choisie ; l'animation les rejoue côte à côte.</p>",
            unsafe_allow_html=True)

        c1, c2, c3 = st.columns([2, 1.3, 1.3])
        instance = c1.selectbox("Baie de départ", liste_instances(), format_func=libelle)
        methode = c2.selectbox("Comparer la règle naïve à", ["faisceau", "pilote", "minmax"],
                               format_func=lambda m: NOMS[m])
        duree = c3.segmented_control("Durée d'un mouvement de grue (hypothèse)", [1, 2, 3], default=2,
                                     format_func=lambda d: f"{d} min", selection_mode="single",
                                     key="duree_mouvement") or 2  # si on désélectionne : retour à 2 min
        st.caption("La durée d'un mouvement de grue n'est pas une mesure : c'est une hypothèse, "
                   "pour traduire les remaniements en minutes.")

        baie, H = M.lire_instance(instance)
        nb_conteneurs = sum(len(p) for p in baie)
        message = "Calcul en cours…"
        if nb_conteneurs >= 60 and methode in ("pilote", "faisceau"):
            message = "Calcul en cours… (grande baie : cela peut prendre quelques secondes)"
        with st.spinner(message):
            ev_naive, t_naive = calculer_deroule(instance, "naive")
            ev_methode, t_methode = calculer_deroule(instance, methode)

        n_naive = D.nb_remaniements(ev_naive)
        n_methode = D.nb_remaniements(ev_methode)
        borne = M.borne_inferieure(baie)
        ref = reference_caserta(instance)

        gain = n_naive - n_methode
        signe = "−" if gain > 0 else ("+" if gain < 0 else "")
        pastille = f"{signe}{abs(gain)} ({signe}{abs(gain) * duree} min de grue)"
        st.markdown(
            '<div class="kpis">'
            + carte_chiffre("Règle naïve", n_naive)
            + carte_chiffre(NOMS[methode], n_methode, pastille=pastille, bon=gain > 0)
            + carte_chiffre("Borne inférieure", borne,
                            aide="Au moins ce nombre de remaniements est obligatoire.")
            + carte_chiffre("Réf. Caserta", "—" if ref is None else ref,
                            aide="Meilleur résultat publié par Caserta (une heuristique, pas forcément l'optimum).")
            + "</div>",
            unsafe_allow_html=True)
        st.caption(f"Temps de calcul Python : règle naïve {t_naive:.2f} s, "
                   f"{NOMS[methode].lower()} {t_methode:.2f} s (gardé en mémoire ensuite).")

    donnees = {
        "nom": instance,
        "libelle": libelle(instance),
        "piles": baie,
        "H": H,
        "borne": borne,
        "ref": ref,
        "methode": methode,
        "duree": duree,
        "k": M.LARGEUR_FAISCEAU,
        "evA": pour_la_page(ev_naive),
        "evB": pour_la_page(ev_methode),
    }
    html = PAGE_ANIMEE.read_text(encoding="utf-8")
    html = html.replace("/*DONNEES_PYTHON*/null", json.dumps(donnees, ensure_ascii=False))
    if hasattr(st, "iframe"):
        # Versions récentes de Streamlit : st.components.v1.html est remplacé par st.iframe.
        # height="content" : le cadre prend la hauteur de la page animée, sans barre de défilement.
        st.iframe(html, height="content")
    else:
        components.html(html, height=1250 + 30 * H, scrolling=False)


# ---------------------------------------------------------------- page Résultats

def barres(df, x, y, couleur, titre_x, titre_y, ordre_x=None, decalage=None, format_y=",d"):
    """Graphique en barres (groupées si `decalage` est donné), avec étiquettes lisibles."""
    noms_couleur = [n for n in COULEURS if n in set(df[couleur])]
    enc = {
        "x": alt.X(f"{x}:N", title=titre_x, sort=ordre_x, axis=alt.Axis(labelAngle=0, labelLimit=0)),
        "y": alt.Y(f"{y}:Q", title=titre_y, axis=alt.Axis(format=format_y)),
        "color": alt.Color(f"{couleur}:N", title="Méthode",
                           scale=alt.Scale(domain=noms_couleur, range=[COULEURS[n] for n in noms_couleur]),
                           legend=alt.Legend(orient="top")),
        "tooltip": [x, couleur, alt.Tooltip(f"{y}:Q", format=format_y)],
    }
    if decalage:
        enc["xOffset"] = alt.XOffset(f"{decalage}:N", sort=noms_couleur)
    return alt.Chart(df).mark_bar().encode(**enc).properties(height=340)


def page_resultats():
    st.title("Résultats sur les 240 instances")
    st.write("Tous les chiffres sont lus dans le dossier `results/` : rien n'est recalculé ici. "
             "Les 240 instances sont les 6 classes choisies (40 instances par classe, de 36 à 100 conteneurs).")

    # 1. Totaux par méthode
    st.header("1. Total des remaniements par méthode")
    res = lire_csv("resultats_finaux.csv")
    tot = res.groupby("methode").agg(remaniements=("remaniements", "sum"),
                                     temps=("temps_calcul_s", "sum")).loc[ORDRE_METHODES]
    tot["evites"] = ((1 - tot["remaniements"] / tot.loc["naive", "remaniements"]) * 100).round(1)
    tot = tot.reset_index()
    tot["Méthode"] = tot["methode"].map(NOMS)
    st.dataframe(
        tot[["Méthode", "remaniements", "evites", "temps"]].rename(columns={
            "remaniements": "Remaniements (total)",
            "evites": "Remaniements évités vs naïve (%)",
            "temps": "Temps de calcul total (s)"}),
        hide_index=True, width="stretch")
    st.altair_chart(barres(tot, "Méthode", "remaniements", "Méthode", "Méthode",
                           "Remaniements (total sur 240 instances)",
                           ordre_x=[NOMS[m] for m in ORDRE_METHODES]), width="stretch")
    st.caption("La recherche en faisceau fait le moins de remaniements, mais c'est aussi la plus lente à calculer.")

    # 2. Référence de Caserta
    st.header("2. Comparaison à la référence de Caserta")
    st.write("La référence de Caserta est le meilleur résultat obtenu par une **heuristique** : "
             "ce n'est **pas l'optimum**. La borne inférieure donne le minimum possible.")
    comp = lire_csv("comparaison_reference.csv")
    colonnes = {"classe": "Classe", "borne_inf": "Borne inférieure", "reference": "Référence Caserta"}
    colonnes.update({m: NOMS[m] for m in ORDRE_METHODES})
    st.dataframe(comp[list(colonnes)].rename(columns=colonnes), hide_index=True, width="stretch")
    ecarts = comp.melt(id_vars="classe",
                       value_vars=[f"ecart_{m}_%" for m in ["minmax", "randomisation", "pilote", "faisceau"]],
                       var_name="methode", value_name="ecart")
    ecarts["Méthode"] = ecarts["methode"].str[len("ecart_"):-2].map(NOMS)
    st.altair_chart(barres(ecarts, "classe", "ecart", "Méthode", "Classe (niveaux - piles)",
                           "Écart à la référence (%)", ordre_x=ORDRE_CLASSES, decalage="Méthode",
                           format_y=".1f"), width="stretch")
    st.caption("Plus la barre est basse, plus la méthode est proche de la référence. "
               "La règle naïve n'est pas tracée : elle est de 139 % à 220 % au-dessus.")

    # 3. Temps de grue
    st.header("3. Gain en temps de grue")
    st.write("Minutes de grue économisées par rapport à la règle naïve, sur les 240 instances, "
             "selon la durée supposée d'un mouvement (1, 2 ou 3 minutes : **hypothèses**).")
    gain = lire_csv("gain_temps_grue/gain_temps_grue.csv")
    gain = gain[gain["methode"] != "naive"].copy()
    gain["Méthode"] = gain["methode"].map(NOMS)
    tab_gain = gain[["Méthode", "evites_vs_ref", "minutes_gagnees_1min",
                     "minutes_gagnees_2min", "minutes_gagnees_3min"]].rename(columns={
                         "evites_vs_ref": "Remaniements évités",
                         "minutes_gagnees_1min": "Minutes gagnées (1 min/mouvement)",
                         "minutes_gagnees_2min": "Minutes gagnées (2 min/mouvement)",
                         "minutes_gagnees_3min": "Minutes gagnées (3 min/mouvement)"})
    st.dataframe(tab_gain, hide_index=True, width="stretch")
    long = gain.melt(id_vars="Méthode",
                     value_vars=["minutes_gagnees_1min", "minutes_gagnees_2min", "minutes_gagnees_3min"],
                     var_name="duree", value_name="minutes")
    # Pas d'apostrophe dans un nom de colonne : elle casse le graphique Altair.
    long["duree_mouvement"] = long["duree"].str.extract(r"(\d)min")[0] + " min"
    long["heures"] = long["minutes"] / 60
    st.altair_chart(barres(long, "duree_mouvement", "heures", "Méthode",
                           "Durée supposée d'un mouvement de grue", "Heures de grue gagnées (240 baies)",
                           decalage="Méthode", format_y=",.0f"), width="stretch")

    # 4. Largeur du faisceau
    st.header("4. Effet de la largeur du faisceau")
    st.write("Essai sur 10 instances de la classe 10-6 et 10 de la classe 10-10 : "
             "le faisceau garde k = 10 ou k = 30 états à chaque étape.")
    larg = lire_csv("faisceau_largeur.csv")
    comp_inst = pd.concat([pd.read_csv(DATA / "reference" / f"raw-{c}.csv").assign(classe=c)
                           for c in ["10-6", "10-10"]])
    comp_inst["instance"] = comp_inst["classe"] + "-" + comp_inst["InstNr"].astype(str)
    ref_map = comp_inst.set_index("instance")["min(moves)"]
    resume = larg.groupby(["classe", "k"]).agg(remaniements=("remaniements", "sum"),
                                               temps=("temps_calcul_s", "sum")).reset_index()
    refs = larg[larg["k"] == 10].assign(ref=lambda d: d["instance"].map(ref_map)).groupby("classe")["ref"].sum()
    resume["reference"] = resume["classe"].map(refs)
    resume["Largeur"] = "k = " + resume["k"].astype(str)
    st.dataframe(resume[["classe", "Largeur", "remaniements", "reference", "temps"]].rename(columns={
        "classe": "Classe", "remaniements": "Remaniements (10 instances)",
        "reference": "Référence Caserta", "temps": "Temps de calcul (s)"}),
        hide_index=True, width="stretch")
    graph = alt.Chart(resume).mark_bar(color=COULEURS["Faisceau"]).encode(
        x=alt.X("Largeur:N", title="Largeur du faisceau", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("temps:Q", title="Temps de calcul (s, 10 instances)"),
        column=alt.Column("classe:N", title="Classe", sort=["10-6", "10-10"]),
        tooltip=["classe", "Largeur", "temps", "remaniements"],
    ).properties(width=260, height=300)
    st.altair_chart(graph)
    st.caption("Passer de k = 10 à k = 30 coûte environ 3 fois plus de temps. "
               "Le gain en remaniements existe sur la classe 10-6, mais pas sur la classe 10-10.")


# ---------------------------------------------------------------- navigation

onglet_demo, onglet_resultats = st.tabs(["Démonstration", "Résultats"])
with onglet_demo:
    page_demonstration()
with onglet_resultats:
    page_resultats()

st.markdown(
    f"<p style='font-size:12px;color:#b3a3c6;text-align:center;margin-top:1.5rem'>"
    f"Photo : {CREDIT_PHOTO['auteur']} sur "
    f"<a href='{CREDIT_PHOTO['lien']}' target='_blank' style='color:#b3a3c6'>{CREDIT_PHOTO['site']}</a>"
    f" ({CREDIT_PHOTO['licence']})</p>",
    unsafe_allow_html=True)
