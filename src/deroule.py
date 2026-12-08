"""Déroulé pas à pas d'une méthode sur une baie (pour l'animation de la démonstration).

Ce fichier ne contient pas d'algorithme : il réutilise ceux de methodes_avancees.py.

Un événement est :
    ("deplacer", conteneur, pile_depart, pile_arrivee)   un remaniement
    ("sortir", conteneur, pile)                          le conteneur part sur le camion
Les piles sont numérotées à partir de 0 (pile 0 = la première pile de la baie).

Exemple :
    from deroule import deroule
    evenements = deroule("3-8-14", "faisceau")
"""
import methodes_avancees as M

METHODES_DEROULE = ["naive", "minmax", "pilote", "faisceau"]

_REGLES = {
    "naive": M.choisir_pile_naive,
    "minmax": M.choisir_pile_minmax,
    "pilote": M.choisir_pile_pilote,
}


def mouvements(baie, H, methode, k=M.LARGEUR_FAISCEAU):
    """Liste des remaniements [(pile_depart, pile_arrivee), ...] choisis par la méthode."""
    if methode == "faisceau":
        return M.faisceau_mouvements(baie, H, k=k)
    if methode not in _REGLES:
        raise ValueError(f"méthode inconnue : {methode} (choix : {METHODES_DEROULE})")
    regle = _REGLES[methode]
    choix = []

    def regle_notee(b, i, c, H_):
        j = regle(b, i, c, H_)
        choix.append((i, j))
        return j

    # C'est resoudre de methodes_avancees.py qui fait le travail : on note seulement ses choix.
    M.resoudre(baie, H, regle_notee)
    return choix


def evenements(baie, mouvs):
    """Rejoue une liste de remaniements et intercale les sorties des conteneurs.

    Comme dans resoudre : dès que le prochain conteneur à sortir est en haut
    de sa pile, il sort ; sinon on fait le remaniement suivant.
    """
    b = [list(p) for p in baie]
    ev = []

    def sorties():
        while any(b):
            cible = min(x for p in b for x in p)
            k = next(k for k, p in enumerate(b) if cible in p)
            if b[k][-1] != cible:
                return
            b[k].pop()
            ev.append(("sortir", cible, k))

    sorties()
    for i, j in mouvs:
        c = b[i].pop()
        b[j].append(c)
        ev.append(("deplacer", c, i, j))
        sorties()
    if any(b):
        raise ValueError("les mouvements ne vident pas la baie")
    return ev


def deroule(instance, methode, k=M.LARGEUR_FAISCEAU):
    """Événements dans l'ordre pour une instance (nom comme '3-8-14') et une méthode."""
    baie, H = M.lire_instance(instance)
    return evenements(baie, mouvements(baie, H, methode, k=k))


def nb_remaniements(ev):
    return sum(1 for e in ev if e[0] == "deplacer")
