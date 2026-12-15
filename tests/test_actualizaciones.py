import json
from unittest import mock

from anonimizador import actualizaciones as act


def test_comparar_versiones():
    assert act.version_tupla("v4.3.1") == (4, 3, 1)
    assert act.version_tupla("5") == (5, 0, 0)
    assert act.version_tupla("hola") is None
    assert act.es_mas_nueva("v4.10.0", "4.9.9")
    assert not act.es_mas_nueva("v4.3.1", "4.3.1")
    assert not act.es_mas_nueva("v4.2.0", "4.3.1")


class _Resp:
    def __init__(self, datos):
        self.b = json.dumps(datos).encode()

    def read(self, n=-1):
        return self.b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_hay_actualizacion_y_omitir(monkeypatch):
    monkeypatch.delenv("ANONIMIZADOR_SIN_ACTUALIZACIONES", raising=False)
    datos = {"tag_name": "v99.0.0", "html_url": "https://github.com/jesusFernandezGomez/anonimizador-documentos/releases/tag/v99.0.0"}
    with mock.patch("urllib.request.urlopen", return_value=_Resp(datos)) as u:
        info = act.hay_actualizacion()
        assert info["version"] == "99.0.0" and info["url"].endswith("v99.0.0")
        req = u.call_args[0][0]
        assert req.full_url == act.API and req.data is None   # solo lectura, sin datos enviados
        assert act.hay_actualizacion(omitir="99.0.0") is None
    with mock.patch("urllib.request.urlopen", return_value=_Resp({**datos, "html_url": "https://malo.example/x"})):
        assert act.hay_actualizacion()["url"] == act.DESCARGAS


def test_sin_conexion_o_desactivada(monkeypatch):
    with mock.patch("urllib.request.urlopen", side_effect=OSError("sin red")):
        assert act.hay_actualizacion() is None
    monkeypatch.setenv("ANONIMIZADOR_SIN_ACTUALIZACIONES", "1")
    with mock.patch("urllib.request.urlopen") as u:
        assert act.hay_actualizacion() is None
        u.assert_not_called()
