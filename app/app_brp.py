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

STYLE_CSS = Path(__file__).resolve().parent / "style_app.css"

# Icônes en SVG (traits simples), pour des cartes et des boutons cohérents.
ICONES = {
    "conteneurs": '<svg viewBox="0 0 24 24"><rect x="3" y="12" width="8" height="6" rx="1"/><rect x="13" y="12" width="8" height="6" rx="1"/><rect x="8" y="5" width="8" height="6" rx="1"/></svg>',
    "github": '<svg viewBox="0 0 24 24"><path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"/></svg>',
    "camion": '<svg viewBox="0 0 24 24"><path d="M1 6h13v10H1zM14 10h4l3 3v3h-7"/><circle cx="6" cy="18" r="2"/><circle cx="17" cy="18" r="2"/></svg>',
    "melange": '<svg viewBox="0 0 24 24"><path d="M16 3h5v5M4 20 21 3M21 16v5h-5M15 15l6 6M4 4l5 5"/></svg>',
    "colonnes": '<svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M12 4v16"/></svg>',
    "eclair": '<svg viewBox="0 0 24 24"><path d="M13 2 4 14h7l-1 8 9-12h-7z"/></svg>',
    "borne": '<svg viewBox="0 0 24 24"><path d="M12 3v14M6 11l6 6 6-6M5 21h14"/></svg>',
    "livre": '<svg viewBox="0 0 24 24"><path d="M2 4h7a3 3 0 0 1 3 3v14a2 2 0 0 0-2-2H2zM22 4h-7a3 3 0 0 0-3 3v14a2 2 0 0 1 2-2h8z"/></svg>',
    "horloge": '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    "reglages": '<svg viewBox="0 0 24 24"><path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/></svg>',
}


def bloc(*lignes):
    """Assemble du HTML sur une seule ligne (sinon Markdown peut le prendre pour du code)."""
    return "".join(lignes)


def icone(nom):
    return f'<span class="ico">{ICONES[nom]}</span>'


@st.cache_data
def fond_en_base64(chemin, date_modif):
    """La photo de fond encodée pour une URL data: (date_modif sert seulement au cache)."""
    return base64.b64encode(Path(chemin).read_bytes()).decode("ascii")


@st.cache_data
def lire_texte(chemin, date_modif):
    return Path(chemin).read_text(encoding="utf-8")


# Feuille de style de l'application (app/style_app.css).
st.markdown(f"<style>{lire_texte(str(STYLE_CSS), STYLE_CSS.stat().st_mtime)}</style>", unsafe_allow_html=True)

# Photo de fond de toute l'application, avec un voile violet foncé par-dessus.
# Les panneaux (parcs, menus, tableaux, graphiques) gardent un fond presque plein.
st.markdown(f"""
<style>
.stApp {{
    background-image: linear-gradient({VOILE}, {VOILE}),
        url("data:image/jpeg;base64,{fond_en_base64(str(FOND), FOND.stat().st_mtime)}");
    background-size: cover; background-position: center; background-attachment: fixed;
}}
</style>
""", unsafe_allow_html=True)

# En-tête fixe : marque, groupe et lien GitHub (les onglets viennent se placer au centre, voir le CSS).
st.markdown(bloc(
    '<header class="topbar">',
    '<div class="brand">', f'<span class="logo">{ICONES["conteneurs"]}</span>',
    '<div class="brand-txt"><b>Problème de remaniement de conteneurs (BRP)</b>',
    '<small>Groupe 1 · M2 IAMD · Université de Djibouti</small></div></div>',
    '<div class="topbar-droite"><span class="membres">Mako · Fatouma · Kadiga · Madina</span>',
    f'<a class="gh" href="{DEPOT}" target="_blank" rel="noopener">{ICONES["github"]}<span>Dépôt GitHub</span></a></div>',
    '</header>'), unsafe_allow_html=True)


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

DESCRIPTIONS = {
    "naive": "Pose le conteneur déplacé sur la première pile libre.",
    "minmax": "Pose le conteneur sur la pile où il gênera le moins les sorties suivantes.",
    "pilote": "Essaie chaque pile possible, regarde la suite avec min-max, et garde la meilleure.",
    "faisceau": f"Garde les {M.LARGEUR_FAISCEAU} meilleures pistes à chaque étape et suit la plus courte.",
    "randomisation": "Refait min-max avec un peu de hasard dans les choix, et garde le meilleur essai.",
}


def pastille(texte, genre="ok"):
    """Petite pastille : « ok » (vert), « mauvais » (rose) ou « neutre » (gris-violet)."""
    classe = "" if genre == "ok" else f" {genre}"
    return f'<span class="pastille{classe}">{texte}</span>'


def carte_chiffre(nom, valeur, icone_nom, accent, pastilles=(), aide=None, vedette=False, unite="remaniements"):
    """Une carte : icône, nom, grand chiffre, unité en petit, pastilles de différence."""
    titre = f' title="{aide}"' if aide else ""
    pieds = f'<div class="kpi-pieds">{"".join(pastilles)}</div>' if pastilles else ""
    return bloc(
        f'<div class="kpi{" vedette" if vedette else ""}" style="--accent:{accent}"{titre}>',
        f'<div class="kpi-haut">{icone(icone_nom)}<div class="kpi-nom">{nom}</div></div>',
        f'<div class="kpi-val">{valeur}</div><div class="kpi-unite">{unite}</div>{pieds}</div>')


def page_demonstration():
    # Haut de page centré sur la même largeur que la page animée (comme demo/index.html).
    with st.container(key="entete_demo"):
        st.markdown(bloc(
            '<section class="hero"><div class="kicker">Simulation · parc à conteneurs</div>',
            '<h1>La grue du parc, <em>en direct</em></h1>',
            '<p class="lede">Un camion vient chercher les conteneurs <b>dans l\'ordre</b> : le 1, puis le 2, et ainsi de suite. ',
            'Quand un conteneur est coincé sous un autre, la grue doit le déplacer : c\'est un <b>remaniement</b>, ',
            'un mouvement qui ne livre rien. Notre code Python calcule les mouvements de la règle naïve et de la ',
            'méthode choisie ; l\'animation les rejoue côte à côte.</p>',
            '<div class="etapes">',
            f'<div class="etape">{icone("camion")}<div><b>1. Le camion appelle</b><span>Les conteneurs doivent sortir dans l\'ordre 1, 2, 3…</span></div></div>',
            f'<div class="etape">{icone("melange")}<div><b>2. Un conteneur bloque</b><span>La grue le déplace ailleurs : chaque déplacement est un remaniement.</span></div></div>',
            f'<div class="etape">{icone("colonnes")}<div><b>3. On compare</b><span>Même baie, deux stratégies : on compte les remaniements et les minutes de grue.</span></div></div>',
            '</div></section>'), unsafe_allow_html=True)

        with st.container(border=True, key="carte_config"):
            st.markdown(bloc(
                f'<div class="carte-titre">{icone("reglages")}Configuration de la simulation',
                '<small>3 réglages</small></div>'), unsafe_allow_html=True)
            c1, c2, c3 = st.columns([1.5, 1.5, 1.1], gap="large")
            with c1:
                st.markdown('<p class="champ">Baie de départ</p>', unsafe_allow_html=True)
                instance = st.selectbox("Baie de départ", liste_instances(), format_func=libelle,
                                        label_visibility="collapsed")
            baie, H = M.lire_instance(instance)
            nb_conteneurs = sum(len(p) for p in baie)
            with c1:
                st.markdown(f'<p class="aide"><b>{nb_conteneurs} conteneurs</b> · {H} niveaux × {len(baie)} piles. '
                            f'Une baie réelle de Caserta, Schwarze et Voß.</p>', unsafe_allow_html=True)
            with c2:
                st.markdown('<p class="champ">Comparer la règle naïve à</p>', unsafe_allow_html=True)
                methode = st.segmented_control("Comparer la règle naïve à", ["faisceau", "pilote", "minmax"],
                                               default="faisceau", format_func=lambda m: NOMS[m],
                                               selection_mode="single", key="methode_comparee",
                                               label_visibility="collapsed") or "faisceau"
                st.markdown(f'<p class="aide"><b>{NOMS[methode]}</b> : {DESCRIPTIONS[methode]}</p>',
                            unsafe_allow_html=True)
            with c3:
                st.markdown('<p class="champ">Durée d\'un mouvement</p>', unsafe_allow_html=True)
                duree = st.segmented_control("Durée d'un mouvement de grue (hypothèse)", [1, 2, 3], default=2,
                                             format_func=lambda d: f"{d} min", selection_mode="single",
                                             key="duree_mouvement",
                                             label_visibility="collapsed") or 2  # si on désélectionne : retour à 2 min
                st.markdown('<p class="aide"><b>Hypothèse</b>, pas une mesure : elle sert à traduire '
                            'les remaniements en minutes.</p>', unsafe_allow_html=True)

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
        pastilles_methode = [pastille(f"{signe}{abs(gain)} ({signe}{abs(gain) * duree} min de grue)", "ok" if gain > 0 else "mauvais")]
        if n_naive:
            pastilles_methode.append(pastille(f"{signe}{round(abs(gain) / n_naive * 100)} % vs règle naïve",
                                              "ok" if gain > 0 else "mauvais"))
        if ref is None:
            pastille_ref = pastille("Référence non disponible", "neutre")
        elif n_methode < ref:
            pastille_ref = pastille(f"Mieux de {ref - n_methode} que la référence")
        elif n_methode == ref:
            pastille_ref = pastille(f"{NOMS[methode]} = référence")
        else:
            pastille_ref = pastille(f"{NOMS[methode]} : +{n_methode - ref} vs référence", "neutre")
        st.markdown(
            '<div class="kpis">'
            + carte_chiffre("Règle naïve", n_naive, "melange", "#b3a3c6",
                            [pastille(f"+{n_naive - borne} au-dessus de la borne", "neutre")],
                            aide="Pose chaque conteneur déplacé sur la première pile libre.")
            + carte_chiffre(NOMS[methode], n_methode, "eclair", "#EC5C93", pastilles_methode, vedette=True,
                            aide=DESCRIPTIONS[methode])
            + carte_chiffre("Borne inférieure", borne, "borne", "#9a6ce0",
                            [pastille(f"{NOMS[methode]} : +{n_methode - borne}", "neutre")],
                            aide="Au moins ce nombre de remaniements est obligatoire.")
            + carte_chiffre("Référence Caserta", "—" if ref is None else ref, "livre", "#f4b24a", [pastille_ref],
                            aide="Meilleur résultat publié par Caserta (une heuristique, pas forcément l'optimum).")
            + "</div>",
            unsafe_allow_html=True)
        st.markdown(f'<p class="note-calcul">{ICONES["horloge"]}Temps de calcul Python : règle naïve {t_naive:.2f} s, '
                    f'{NOMS[methode].lower()} {t_methode:.2f} s (gardé en mémoire ensuite).</p>',
                    unsafe_allow_html=True)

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

def page_projet():
    res = lire_csv("resultats_finaux.csv")
    tot = res.groupby("methode").agg(rem=("remaniements", "sum"), temps=("temps_calcul_s", "sum"))
    evites = (1 - tot.loc["faisceau", "rem"] / tot.loc["naive", "rem"]) * 100
    with st.container(key="page_projet"):
        st.markdown(bloc(
            '<section class="hero"><div class="kicker">Projet · IA sectorielle · M2 IAMD</div>',
            '<h1>Problème de remaniement <em>de conteneurs</em></h1>',
            '<p class="lede">Dans un parc à conteneurs, les conteneurs sont empilés en piles et doivent sortir dans un ordre ',
            'précis. Quand le prochain à sortir est sous un autre, la grue doit déplacer celui qui bloque : c\'est un ',
            '<b>remaniement</b>. Notre projet cherche des méthodes qui en font le moins possible, donc qui font ',
            'travailler la grue le moins longtemps.</p></section>'), unsafe_allow_html=True)
        st.markdown(
            '<div class="kpis">'
            + carte_chiffre("Instances testées", res["instance"].nunique(), "conteneurs", "#9a6ce0", unite="baies de Caserta")
            + carte_chiffre("Classes de baies", res["instance"].str.rsplit("-", n=1).str[0].nunique(), "colonnes",
                            "#b3a3c6", unite="classes (niveaux - piles)")
            + carte_chiffre("Remaniements évités", f"{evites:.1f} %".replace(".", ","), "eclair", "#EC5C93",
                            [pastille("Faisceau, par rapport à la règle naïve")], vedette=True, unite="sur les 240 instances")
            + carte_chiffre("Temps de calcul du faisceau", f"{tot.loc['faisceau', 'temps']:.0f} s", "horloge", "#f4b24a",
                            unite="pour les 240 instances")
            + "</div>", unsafe_allow_html=True)
        st.markdown('<p class="sous-titre">Les méthodes comparées</p>', unsafe_allow_html=True)
        st.markdown('<div class="methodes">' + "".join(
            f'<div class="methode{" fin" if m == "faisceau" else ""}"><b>{NOMS[m]}</b><span>{DESCRIPTIONS[m]}</span></div>'
            for m in ORDRE_METHODES) + "</div>", unsafe_allow_html=True)
        st.markdown('<p class="sous-titre">L\'équipe · Groupe 1</p>', unsafe_allow_html=True)
        st.markdown('<div class="equipe">' + "".join(
            f'<div class="membre"><i>{n[0]}</i>{n}</div>' for n in ["Mako", "Fatouma", "Kadiga", "Madina"])
            + "</div>", unsafe_allow_html=True)
        st.caption("Les chiffres de cette page viennent de results/resultats_finaux.csv. "
                   "Pour voir la grue travailler, ouvre l'onglet « Démonstration ».")


ONGLETS = [":material/home: Projet BRP", ":material/precision_manufacturing: Démonstration",
           ":material/bar_chart: Résultats"]
onglet_projet, onglet_demo, onglet_resultats = st.tabs(ONGLETS, default=ONGLETS[1])
with onglet_projet:
    page_projet()
with onglet_demo:
    page_demonstration()
with onglet_resultats:
    with st.container(key="page_resultats"):
        page_resultats()

st.markdown(
    f"<p style='font-size:12px;color:#b3a3c6;text-align:center;margin-top:1.5rem'>"
    f"Photo : {CREDIT_PHOTO['auteur']} sur "
    f"<a href='{CREDIT_PHOTO['lien']}' target='_blank' style='color:#b3a3c6'>{CREDIT_PHOTO['site']}</a>"
    f" ({CREDIT_PHOTO['licence']})</p>",
    unsafe_allow_html=True)
