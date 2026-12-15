# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Informe de anonimización en PDF (registro de la operación, útil para el RGPD).
No incluye los datos personales: solo versiones enmascaradas."""
import hashlib
import html
import re
from datetime import datetime
from pathlib import Path

from . import __version__
from .detectores import CATEGORIAS, NO_REVERSIBLES

CSS = """
* { font-family: sans-serif; }
body { font-size: 9pt; color: #111827; }
h1 { font-size: 18pt; color: #1d4ed8; margin-bottom: 2pt; }
h2 { font-size: 12pt; color: #1e3a8a; margin-top: 14pt; margin-bottom: 4pt; border-bottom: 1px solid #cbd5e1; }
p { margin: 2pt 0; }
.sub { color: #64748b; font-size: 9pt; }
table { border-collapse: collapse; width: 100%; margin-top: 4pt; }
th { background-color: #e2e8f0; text-align: left; padding: 3pt; font-size: 8.5pt; }
td { border-bottom: 1px solid #e5e7eb; padding: 3pt; font-size: 8.5pt; }
.nota { background-color: #f1f5f9; padding: 6pt; font-size: 8pt; color: #334155; }
.ok { color: #15803d; font-weight: bold; }
"""


def sha256(ruta: Path) -> str:
    """Huella SHA-256 de un archivo (el informe la incluye para poder demostrar qué archivo se entregó)."""
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def enmascarar(texto: str, tipo: str) -> str:
    """'Juan García López' -> 'J*** G***** L****'; '12345678Z' -> '******78Z'."""
    if tipo in NO_REVERSIBLES:
        return "(imagen)"
    t = str(texto).strip()
    if tipo in ("PERSONA", "PERSONALIZADO", "DIRECCION"):
        return " ".join(p[0] + "*" * (len(p) - 1) if len(p) > 1 else p for p in t.split())
    if tipo == "EMAIL" and "@" in t:
        u, d = t.split("@", 1)
        return (u[:1] + "***@" + d.split(".")[0][:1] + "***." + d.rsplit(".", 1)[-1])
    visibles = 3 if len(t) > 6 else 1
    return re.sub(r"[A-Za-z0-9]", "*", t[:-visibles]) + t[-visibles:]


def _e(x):
    """Escapa un valor para insertarlo en el HTML del informe."""
    return html.escape(str(x))


def generar_informe(ruta_pdf: Path, an, originales: list, salidas: list, avisos: list, ajustes: dict):
    """Crea el informe de anonimización en PDF (para el registro de actividades del RGPD): fecha, ajustes,
    archivos con su huella SHA-256, cuántos datos de cada tipo se ocultaron (enmascarados, nunca completos) y avisos.
    """
    import fitz

    ahora = datetime.now()
    usados = [e for e in an.ocurrencias]
    excluidos = sorted({an.tabla[c] for c in an.excluidas_claves if c in an.tabla})
    por_tipo = {}
    for e in usados:
        t = an.tipo_de[e]
        d, n = por_tipo.get(t, (0, 0))
        por_tipo[t] = (d + 1, n + an.ocurrencias[e])

    filas_arch = []
    for o, s in zip(originales, salidas):
        try:
            n_datos = sum(1 for e in usados if o.name in an.archivos_de.get(e, ()))
            filas_arch.append(f"<tr><td>{_e(o.name)}</td><td>{_e(s.name)}</td><td>{n_datos}</td>"
                              f"<td>{sha256(o)[:16]}…</td><td>{sha256(s)[:16]}…</td></tr>")
        except OSError:
            continue

    filas_tipo = "".join(f"<tr><td>{_e(CATEGORIAS[t][1])}</td><td>{d}</td><td>{n}</td></tr>"
                         for t, (d, n) in sorted(por_tipo.items(), key=lambda x: -x[1][1]))
    orden = sorted(usados, key=lambda e: (list(CATEGORIAS).index(an.tipo_de[e]), int(re.findall(r"\d+", e)[-1])))
    filas_det = "".join(
        f"<tr><td>{_e(an.sustitucion(e) if an.modo != 'tachado' else '████')}</td><td>{_e(CATEGORIAS[an.tipo_de[e]][1])}</td>"
        f"<td>{_e(an.descripcion.get(e) or enmascarar(an.originales[e], an.tipo_de[e]))}</td>"
        f"<td>{an.ocurrencias[e]}</td><td>{_e(', '.join(sorted(an.archivos_de.get(e, ()))))}</td></tr>" for e in orden)
    filas_excl = "".join(f"<tr><td>{_e(CATEGORIAS[an.tipo_de[e]][1])}</td>"
                         f"<td>{_e(an.descripcion.get(e) or enmascarar(an.originales[e], an.tipo_de[e]))}</td></tr>"
                         for e in excluidos)
    categorias = ", ".join(CATEGORIAS[k][1] for k in CATEGORIAS if k in an.activas)
    modo = {"etiqueta": "Seudonimización con etiquetas coherentes ([PERSONA_1]…). La tabla de correspondencias se "
                        "conserva solo en este equipo.",
            "seudonimo": "Seudonimización con datos inventados realistas (nombres, DNI, correos…). La tabla de "
                         "correspondencias se conserva solo en este equipo."}.get(an.modo, "Supresión irreversible (tachado).")
    notas = "".join(f"<p>• {_e(a)}</p>" for a in dict.fromkeys(list(an.avisos_info) + list(avisos)))

    cuerpo = f"""
<h1>Informe de anonimización</h1>
<p class="sub">Generado el {ahora:%d/%m/%Y a las %H:%M:%S} · Anonimizador de documentos v{__version__} · Proceso 100 % local: el documento no ha salido del equipo</p>

<h2>Resumen</h2>
<p><b>{len(salidas)}</b> documento(s) procesados · <b>{len(usados)}</b> datos distintos ocultados ·
<b>{sum(an.ocurrencias.values())}</b> sustituciones · <b>{len(excluidos)}</b> detecciones descartadas por el usuario en la revisión.</p>
<p><b>Perfil:</b> {_e(ajustes.get('perfil', 'General'))} · <b>Método:</b> {_e(modo)}</p>
<p><b>OCR de páginas escaneadas:</b> {'sí' if an.opciones.get('ocr') else 'no'} ·
<b>Imágenes:</b> {_e({'auto': 'se ocultan las que tienen caras, firmas o datos', 'todas': 'se ocultan todas', 'no': 'no se modifican'}.get(an.opciones.get('imagenes'), '-'))}</p>
<p><b>Categorías buscadas:</b> {_e(categorias)}</p>

<h2>Documentos</h2>
<table><tr><th>Original</th><th>Anonimizado</th><th>Datos</th><th>SHA-256 original</th><th>SHA-256 resultado</th></tr>
{''.join(filas_arch)}</table>

<h2>Datos ocultados por categoría</h2>
<table><tr><th>Categoría</th><th>Datos distintos</th><th>Apariciones</th></tr>{filas_tipo}</table>

<h2>Detalle (valores enmascarados)</h2>
<table><tr><th>Sustituido por</th><th>Categoría</th><th>Dato (enmascarado)</th><th>Veces</th><th>Archivo(s)</th></tr>{filas_det}</table>
{f'<h2>Detecciones descartadas en la revisión</h2><table><tr><th>Categoría</th><th>Dato (enmascarado)</th></tr>{filas_excl}</table>' if filas_excl else ''}
{f'<h2>Observaciones</h2>{notas}' if notas else ''}

<h2>Nota</h2>
<p class="nota">Este informe deja constancia de la operación de anonimización realizada sobre los documentos indicados.
No contiene los datos personales originales: los valores aparecen enmascarados. Las huellas SHA-256 permiten comprobar
que los archivos no se han modificado después. {'Al usar etiquetas, los datos están seudonimizados (art. 4.5 del RGPD): quien tenga la tabla de correspondencias podría reidentificarlos, por lo que debe custodiarse en el equipo y no compartirse. ' if an.modo != 'tachado' else ''}
La detección es automática y fue revisada por el usuario antes de guardar; se recomienda revisar visualmente los documentos antes de compartirlos.</p>
"""
    story = fitz.Story(html=cuerpo, user_css=CSS)
    escritor = fitz.DocumentWriter(str(ruta_pdf))
    pagina = fitz.paper_rect("a4")
    zona = pagina + (40, 45, -40, -50)
    num = 0
    mas = True
    while mas:
        dispositivo = escritor.begin_page(pagina)
        mas, _ = story.place(zona)
        story.draw(dispositivo)
        escritor.end_page()
        num += 1
    escritor.close()
    # numeración de páginas
    with fitz.open(ruta_pdf) as d:
        for i, p in enumerate(d, 1):
            p.insert_text((40, p.rect.height - 25), f"Informe de anonimización · {ahora:%d/%m/%Y %H:%M} · página {i} de {len(d)}",
                          fontsize=7, color=(0.45, 0.5, 0.55))
        d.saveIncr()
    return ruta_pdf
