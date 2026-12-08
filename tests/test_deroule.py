import csv
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))

import deroule as D  # noqa: E402
import methodes_avancees as M  # noqa: E402

# Une instance par classe, dont une 10-10.
INSTANCES = ["5-8-1", "5-10-2", "6-6-3", "6-10-4", "10-6-5", "10-10-1"]


def _resultats():
    with open(RACINE / "results" / "resultats_finaux.csv") as f:
        return {(r["instance"], r["methode"]): int(r["remaniements"]) for r in csv.DictReader(f)}


RESULTATS = _resultats()


def _verifier_deroule(baie, H, ev):
    """Rejoue les événements : mouvements permis, et sorties dans l'ordre 1, 2, 3..."""
    b = [list(p) for p in baie]
    sortis = []
    for e in ev:
        if e[0] == "deplacer":
            _, c, i, j = e
            assert i != j
            assert b[i][-1] == c, "on ne déplace que le conteneur du haut"
            assert len(b[j]) < H, "pile d'arrivée pleine"
            b[j].append(b[i].pop())
        else:
            _, c, i = e
            assert b[i][-1] == c, "on ne sort que le conteneur du haut"
            b[i].pop()
            sortis.append(c)
    assert not any(b)
    n = sum(len(p) for p in baie)
    assert sortis == list(range(1, n + 1))


@pytest.mark.parametrize("instance", INSTANCES)
@pytest.mark.parametrize("methode", D.METHODES_DEROULE)
def test_deroule_comme_les_resultats(instance, methode):
    baie, H = M.lire_instance(instance)
    ev = D.deroule(instance, methode)
    assert D.nb_remaniements(ev) == RESULTATS[(instance, methode)]
    _verifier_deroule(baie, H, ev)


@pytest.mark.parametrize("methode", ["naive", "minmax", "pilote"])
def test_meme_nombre_que_resoudre(methode):
    baie, H = M.lire_instance("3-8-14")
    regle = {"naive": M.choisir_pile_naive, "minmax": M.choisir_pile_minmax,
             "pilote": M.choisir_pile_pilote}[methode]
    ev = D.deroule("3-8-14", methode)
    assert D.nb_remaniements(ev) == M.resoudre(baie, H, regle)
    _verifier_deroule(baie, H, ev)


def test_baie_du_tp():
    baie, H = M.lire_instance("3-8-14")
    ev = D.deroule("3-8-14", "faisceau")
    assert D.nb_remaniements(ev) == M.faisceau(baie, H)
    _verifier_deroule(baie, H, ev)


def test_methode_inconnue():
    with pytest.raises(ValueError):
        D.deroule("3-8-14", "inconnue")
