"""El corpus generado es reproducible y mide de verdad a la IA (nombres que no están en las listas)."""
from anonimizador.detectores import APELLIDOS_SET, NOMBRES_SET, _sin_tildes
from precision.corpus import NOMBRES_RAROS, generar


def test_corpus_reproducible():
    assert generar()[:5] == generar()[:5]
    assert sum(len(o) for _, o in generar()) > 500


def test_nombres_raros_no_estan_en_las_listas():
    for n in NOMBRES_RAROS:
        palabras = [_sin_tildes(p.lower()) for p in n.split()]
        assert not all(p in NOMBRES_SET or p in APELLIDOS_SET for p in palabras), n
