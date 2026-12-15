"""Interfaz en inglés: todos los textos de la interfaz tienen traducción."""
import ast
from pathlib import Path

from anonimizador import i18n
from anonimizador.detectores import CATEGORIAS, PERFILES

RAIZ = Path(__file__).resolve().parent.parent


def _literales(ruta):
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    for n in ast.walk(arbol):
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "_" and n.args
                and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)):
            yield n.args[0].value


def test_todos_los_textos_traducidos():
    faltan = [t for t in _literales(RAIZ / "anonimizador" / "app.py") if t not in i18n.EN]
    assert not faltan, faltan


def test_categorias_y_perfiles_traducidos():
    nombres = [v[1] for v in CATEGORIAS.values()] + list(PERFILES) + ["Personalizado"]
    assert [n for n in nombres if n not in i18n.EN] == []


def test_marcadores_iguales():
    import string
    f = string.Formatter()
    for es, en in i18n.EN.items():
        campos = sorted(c for _, c, _, _ in f.parse(es) if c is not None)
        assert campos == sorted(c for _, c, _, _ in f.parse(en) if c is not None), es


def test_traducciones_distintas_en_menus():
    """Los valores de un mismo menú no pueden coincidir en inglés (se usan para saber qué se eligió)."""
    for grupo in (["Etiquetas", "Seudónimos", "Tachado"], ["Sistema", "Claro", "Oscuro"],
                  ["Solo con datos", "Todas", "No tocar"], list(PERFILES) + ["Personalizado"]):
        assert len({i18n.EN[g] for g in grupo}) == len(grupo)


def test_cambio_de_idioma(monkeypatch):
    monkeypatch.delenv("ANONIMIZADOR_IDIOMA", raising=False)
    try:
        assert i18n.establecer("en") == "en"
        assert i18n._("Listo") == "Ready"
        assert i18n._("texto sin traducir") == "texto sin traducir"
        assert i18n.establecer("es") == "es"
        assert i18n._("Listo") == "Listo"
        assert i18n.establecer("xx") == "es"
    finally:
        i18n.establecer("es")


def test_nadie_tapa_la_funcion_de_traduccion():
    """Un parámetro o variable llamado «_» dentro de app.py dejaría sin traducción (o rota) esa función."""
    arbol = ast.parse((RAIZ / "anonimizador" / "app.py").read_text(encoding="utf-8"))
    tapan = [n.lineno for n in ast.walk(arbol)
             if (isinstance(n, ast.arg) and n.arg == "_")
             or (isinstance(n, ast.Name) and n.id == "_" and isinstance(n.ctx, (ast.Store, ast.Del)))]
    assert tapan == []
