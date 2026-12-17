"""Windows, macOS y Linux: carpeta de datos, atajos de teclado e idioma del sistema."""
from pathlib import Path

from anonimizador import i18n, plataforma


def test_carpeta_datos_windows():
    r = plataforma.carpeta_datos_sistema({"APPDATA": r"C:\Users\ana\AppData\Roaming"}, "/casa", "win32")
    assert r == Path(r"C:\Users\ana\AppData\Roaming") / "Anonimizador"


def test_carpeta_datos_windows_sin_appdata():
    assert plataforma.carpeta_datos_sistema({}, "/casa", "win32") == Path("/casa/Anonimizador")


def test_carpeta_datos_mac():
    r = plataforma.carpeta_datos_sistema({}, "/Users/ana", "darwin")
    assert r == Path("/Users/ana/Library/Application Support/Anonimizador")


def test_carpeta_datos_linux():
    assert plataforma.carpeta_datos_sistema({}, "/home/ana", "linux") == Path("/home/ana/.local/share/Anonimizador")
    r = plataforma.carpeta_datos_sistema({"XDG_DATA_HOME": "/datos/ana"}, "/home/ana", "linux")
    assert r == Path("/datos/ana/Anonimizador")
    # Una ruta relativa en XDG_DATA_HOME no es válida según la especificación: se ignora
    r = plataforma.carpeta_datos_sistema({"XDG_DATA_HOME": "relativa"}, "/home/ana", "linux")
    assert r == Path("/home/ana/.local/share/Anonimizador")


def test_sin_portable_fuera_del_ejecutable():
    assert plataforma.carpeta_portable() is None


def test_atajos_en_mac(monkeypatch):
    monkeypatch.setattr(plataforma, "MAC", True)
    monkeypatch.setattr(plataforma, "NOMBRE_ATAJO", "⌘")
    assert plataforma.texto_atajos("Atajo: Ctrl+Intro.") == "Atajo: ⌘+Intro."
    monkeypatch.setattr(plataforma, "MAC", False)
    assert plataforma.texto_atajos("Atajo: Ctrl+Intro.") == "Atajo: Ctrl+Intro."


def test_idioma_del_entorno(monkeypatch):
    if plataforma.WINDOWS:
        return
    for var in ("LC_ALL", "LC_MESSAGES"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("LANG", "ca_ES.UTF-8")
    assert i18n.idioma_sistema() == "es"
    monkeypatch.setenv("LANG", "de_DE.UTF-8")
    assert i18n.idioma_sistema() == "en"


def test_idioma_mac_solo_en_mac():
    if not plataforma.MAC:
        assert plataforma.idioma_mac() == ""


def test_letra_de_la_interfaz():
    assert isinstance(plataforma.familia_letra(), str) and plataforma.familia_letra()
