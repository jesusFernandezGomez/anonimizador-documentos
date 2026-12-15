"""Privacidad: no quedan copias a medio hacer ni carpetas temporales viejas."""
import os
import time
from pathlib import Path

import pytest

from anonimizador import procesadores
from anonimizador.detectores import Anonimizador


def test_fallo_no_deja_archivo_a_medio_hacer(tmp_path, monkeypatch):
    original = tmp_path / "doc.txt"
    original.write_text("Juan García, DNI 12345678Z", encoding="utf-8")

    def falla(ruta_in, ruta_out, an, avisos):
        ruta_out.write_bytes(ruta_in.read_bytes())  # como hace Word: copia el original antes de limpiarlo
        raise RuntimeError("fallo a mitad")
    monkeypatch.setitem(procesadores.PROCESADORES, ".txt", falla)
    salida = tmp_path / "salida"
    with pytest.raises(RuntimeError):
        procesadores.anonimizar_archivo(original, salida, Anonimizador())
    assert list(salida.iterdir()) == []


def test_borra_temporales_viejos(tmp_path, monkeypatch):
    pytest.importorskip("customtkinter")
    import tempfile
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    from anonimizador import app
    vieja, nueva, autotest = (tmp_path / "anonimizador_viejo", tmp_path / "anonimizador_nuevo",
                              tmp_path / "anonimizador_autotest_x")
    for c in (vieja, nueva, autotest):
        c.mkdir()
        (c / "dato.pdf").write_bytes(b"x")
    hace_un_dia = time.time() - 24 * 3600
    for c in (vieja, autotest):
        os.utime(c, (hace_un_dia, hace_un_dia))
    otra = tmp_path / "otro_programa"
    otra.mkdir()
    os.utime(otra, (hace_un_dia, hace_un_dia))
    app.limpiar_temporales_antiguos()
    assert not vieja.exists()
    assert nueva.exists() and autotest.exists() and otra.exists()
