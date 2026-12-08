import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import methodes_avancees as M  # noqa: E402


def test_lecture_instance():
    baie, H = M.lire_instance("5-8-1")
    assert H == 7
    assert len(baie) == 8


def test_ordre_des_methodes():
    baie, H = M.lire_instance("5-8-1")
    b = M.borne_inferieure(baie)
    mm = M.METHODES["minmax"](baie, H)
    fa = M.faisceau(baie, H, k=5)
    assert b <= fa <= mm


def test_largeur_faisceau():
    baie, H = M.lire_instance("5-8-1")
    assert M.faisceau(baie, H) == M.faisceau(baie, H, k=M.LARGEUR_FAISCEAU)
    lignes = M.traiter("5-8-1", k=3)
    assert [m for _, m, _, _ in lignes] == list(M.METHODES)
