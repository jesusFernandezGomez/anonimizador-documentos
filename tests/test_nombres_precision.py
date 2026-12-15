"""La detección de nombres no debe marcar lugares, fiestas, cargos o celdas como personas
(medido sobre los corpus inventados de tests/datos)."""
import pytest

from anonimizador.detectores import Anonimizador, _detecta_nombres, crear_detector_nombres
from evaluar_nombres import cargar, medir


@pytest.fixture(scope="module")
def ia():
    d = crear_detector_nombres()
    if not d.disponible:
        pytest.skip("IA de nombres no instalada")
    return d


@pytest.mark.parametrize("archivo", ["nombres_eval.txt", "nombres_control.txt"])
def test_precision_y_cobertura_completo(ia, archivo):
    def completo(t):
        an = Anonimizador({"PERSONA"}, ia=ia)
        return [h for h in an.hallazgos(t) if h.tipo == "PERSONA"]
    precision, cobertura = medir(completo, cargar(archivo))
    assert precision >= 0.95 and cobertura >= 0.95, (precision, cobertura)


def test_reglas_sin_ia():
    precision, cobertura = medir(_detecta_nombres, cargar("nombres_eval.txt") + cargar("nombres_control.txt"))
    assert precision >= 0.9 and cobertura >= 0.85, (precision, cobertura)
